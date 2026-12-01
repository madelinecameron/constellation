"""Tests for the Trakt adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, TraktAdapter


def _adapter_with(session) -> TraktAdapter:
    adapter = TraktAdapter(client_id="CID", client_secret="CSEC")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _creds() -> dict:
    return {"access_token": "TOK"}


def _pagination_headers() -> dict:
    return {
        "X-Pagination-Page": "1",
        "X-Pagination-Limit": "100",
        "X-Pagination-Page-Count": "3",
        "X-Pagination-Item-Count": "250",
    }


class TestAuth:
    def test_missing_access_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_client_id(self):
        adapter = TraktAdapter(client_id="", client_secret="CSEC")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.get_me", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.nonexistent", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_sends_all_three_headers(self):
        session = fake_session([FakeResponse(200, json_body={"username": "u"})])
        adapter = _adapter_with(session)
        adapter.execute("trakt.get_me", {}, _creds())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        assert headers["trakt-api-key"] == "CID"
        assert headers["trakt-api-version"] == "2"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.get_me", {}, _creds())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": "no"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.get_me", {}, _creds())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.get_me", {}, _creds())
        assert exc.value.code == RATE_LIMITED


class TestGetMe:
    def test_returns_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "username": "mads",
                        "name": "Mads",
                        "vip": False,
                        "joined_at": "2020-01-01T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.get_me", {}, _creds())
        assert result["user"]["username"] == "mads"
        params = session.request.call_args.kwargs["params"]
        assert params["extended"] == "full"


class TestGetWatching:
    def test_returns_object_when_playing(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "expires_at": "2024-01-01T01:00:00Z",
                        "type": "episode",
                        "episode": {"title": "Pilot"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.get_watching", {}, _creds())
        assert result["watching"]["type"] == "episode"

    def test_204_returns_null(self):
        session = fake_session([FakeResponse(204, content=b"")])
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.get_watching", {}, _creds())
        assert result["watching"] is None


class TestHistory:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": 1, "type": "movie"}],
                    headers=_pagination_headers(),
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.list_history",
            {"type": "movies", "page": 1, "limit": 50},
            _creds(),
        )
        assert result["items"][0]["id"] == 1
        assert result["page"] == 1
        assert result["page_count"] == 3
        assert result["item_count"] == 250
        # URL path uses the type segment.
        url = session.request.call_args.args[1]
        assert "/users/me/history/movies" in url
        q = session.request.call_args.kwargs["params"]
        assert q["limit"] == "50"

    def test_list_with_id_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_history", {"type": "shows", "id": "breaking-bad"}, _creds()
        )
        url = session.request.call_args.args[1]
        assert "/users/me/history/shows/breaking-bad" in url

    def test_list_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.list_history", {"type": "bogus"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_add(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"added": {"movies": 1}, "not_found": {"movies": []}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.add_to_history",
            {"movies": [{"ids": {"imdb": "tt0111161"}}]},
            _creds(),
        )
        assert result["added"]["movies"] == 1
        body = session.request.call_args.kwargs["json"]
        assert body["movies"] == [{"ids": {"imdb": "tt0111161"}}]

    def test_remove_by_ids(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deleted": {"movies": 1}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.remove_from_history",
            {"ids": {"trakt": [123, 456]}},
            _creds(),
        )
        assert result["deleted"]["movies"] == 1
        body = session.request.call_args.kwargs["json"]
        assert body["ids"]["trakt"] == [123, 456]

    def test_add_requires_items(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.add_to_history", {}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestWatchlist:
    def test_list_with_type_and_sort(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_watchlist",
            {"type": "movies", "sort": "added"},
            _creds(),
        )
        url = session.request.call_args.args[1]
        assert "/users/me/watchlist/movies/added" in url

    def test_add(self):
        session = fake_session([FakeResponse(201, json_body={"added": {"shows": 1}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.add_to_watchlist",
            {"shows": [{"ids": {"slug": "breaking-bad"}}]},
            _creds(),
        )
        assert result["added"]["shows"] == 1


class TestLists:
    def test_list_user_lists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"ids": {"slug": "favs", "trakt": 1}, "name": "Favs"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.list_user_lists", {}, _creds())
        assert result["lists"][0]["name"] == "Favs"

    def test_get_list_items(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.get_list_items",
            {"list_id": "favs", "type": "movie"},
            _creds(),
        )
        url = session.request.call_args.args[1]
        assert "/users/me/lists/favs/items/movie" in url

    def test_create_list(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "ids": {"slug": "new", "trakt": 99},
                        "name": "New",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.create_list",
            {"name": "New", "privacy": "public"},
            _creds(),
        )
        assert result["ids"]["slug"] == "new"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "New"
        assert body["privacy"] == "public"

    def test_list_privacy_accepts_link(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id in ("trakt.create_list", "trakt.update_list"):
            props = by_id[cap_id]["parameter_schema"]["properties"]
            assert "link" in props["privacy"]["enum"]
        note_props = by_id["trakt.create_note"]["parameter_schema"]["properties"]
        assert "link" not in note_props["privacy"]["enum"]

    def test_update_list_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.update_list", {"list_id": "favs"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_update_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"ids": {"slug": "favs"}, "name": "Renamed"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.update_list",
            {"list_id": "favs", "name": "Renamed"},
            _creds(),
        )
        assert result["name"] == "Renamed"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert "/users/me/lists/favs" in call.args[1]

    def test_delete_list(self):
        session = fake_session([FakeResponse(204, content=b"")])
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.delete_list", {"list_id": "favs"}, _creds())
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args[0] == "DELETE"

    def test_add_to_list_ignores_people(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.add_to_list",
                {"list_id": "favs", "people": [{"ids": {"slug": "bryan-cranston"}}]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_items_reject_person_type(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_public_list_items",
                {"list_id": "top", "type": "person"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRatings:
    def test_list_with_rating_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_ratings",
            {"type": "movies", "rating": 10},
            _creds(),
        )
        url = session.request.call_args.args[1]
        assert "/users/me/ratings/movies/10" in url

    def test_list_default_all(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_ratings", {}, _creds())
        url = session.request.call_args.args[1]
        assert "/users/me/ratings/all" in url

    def test_list_rating_out_of_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.list_ratings", {"rating": 11}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_add(self):
        session = fake_session([FakeResponse(201, json_body={"added": {"movies": 1}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.add_rating",
            {"movies": [{"rating": 9, "ids": {"imdb": "tt0111161"}}]},
            _creds(),
        )
        assert result["added"]["movies"] == 1


class TestCheckinScrobble:
    def test_checkin_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.checkin", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_checkin(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 1,
                        "watched_at": "2024-01-01T00:00:00Z",
                        "movie": {"title": "X"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.checkin",
            {"movie": {"ids": {"imdb": "tt1"}}, "message": "hi"},
            _creds(),
        )
        assert result["id"] == 1
        body = session.request.call_args.kwargs["json"]
        assert body["movie"]["ids"]["imdb"] == "tt1"
        assert body["message"] == "hi"

    def test_checkin_409_maps_to_bad_request(self):
        session = fake_session([FakeResponse(409, json_body={"error": "exists"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trakt.checkin",
                {"movie": {"ids": {"imdb": "tt1"}}},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_checkin(self):
        session = fake_session([FakeResponse(204, content=b"")])
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.delete_checkin", {}, _creds())
        assert result == {"ok": True}

    def test_scrobble_required_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.scrobble", {"action": "start"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_scrobble_bad_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trakt.scrobble",
                {"action": "boom", "progress": 10, "movie": {"ids": {"imdb": "x"}}},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_scrobble_start(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 1,
                        "action": "start",
                        "progress": 10,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.scrobble",
            {
                "action": "start",
                "progress": 10,
                "movie": {"ids": {"imdb": "tt1"}},
            },
            _creds(),
        )
        assert result["action"] == "start"
        url = session.request.call_args.args[1]
        assert "/scrobble/start" in url
        body = session.request.call_args.kwargs["json"]
        assert body["progress"] == 10.0

    def test_scrobble_409_maps_to_bad_request(self):
        session = fake_session([FakeResponse(409, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "trakt.scrobble",
                {
                    "action": "stop",
                    "progress": 100,
                    "episode": {"ids": {"trakt": 1}},
                },
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSearch:
    def test_text_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "type": "movie",
                            "score": 100.0,
                            "movie": {"title": "X"},
                        }
                    ],
                    headers=_pagination_headers(),
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.search",
            {"type": "movie", "query": "shawshank"},
            _creds(),
        )
        assert result["results"][0]["movie"]["title"] == "X"
        assert result["page"] == 1
        url = session.request.call_args.args[1]
        assert "/search/movie" in url
        q = session.request.call_args.kwargs["params"]
        assert q["query"] == "shawshank"

    def test_id_lookup(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.search",
            {"type": "movie", "query": "tt0111161", "id_type": "imdb"},
            _creds(),
        )
        url = session.request.call_args.args[1]
        assert "/search/imdb/tt0111161" in url


class TestRecommendations:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=[{"title": "X"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.list_recommendations",
            {"type": "movies", "ignore_collected": False, "limit": 5},
            _creds(),
        )
        assert result["items"][0]["title"] == "X"
        q = session.request.call_args.kwargs["params"]
        assert q["ignore_collected"] == "false"
        assert q["limit"] == "5"

    def test_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.list_recommendations", {"type": "people"}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestCalendar:
    def test_default(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_calendar", {}, _creds())
        url = session.request.call_args.args[1]
        assert "/calendars/my/shows" in url

    def test_with_start_and_days(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_calendar",
            {"kind": "movies", "start_date": "2024-06-01", "days": 14},
            _creds(),
        )
        url = session.request.call_args.args[1]
        assert "/calendars/my/movies/2024-06-01/14" in url

    def test_days_out_of_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("trakt.list_calendar", {"days": 50}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestProgress:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "show": {"title": "X"},
                            "last_watched_at": "2024-01-01T00:00:00Z",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.list_progress", {"sort": "watched"}, _creds())
        assert result["shows"][0]["show"]["title"] == "X"
        q = session.request.call_args.kwargs["params"]
        assert q["extended"] == "noseasons"
        assert q["sort"] == "watched"


class TestCollection:
    def test_add(self):
        session = fake_session([FakeResponse(201, json_body={"added": {"movies": 1}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.add_to_collection",
            {"movies": [{"ids": {"imdb": "tt1"}}]},
            _creds(),
        )
        assert result["added"]["movies"] == 1

    def test_remove(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deleted": {"movies": 1}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.remove_from_collection",
            {
                "movies": [{"ids": {"imdb": "tt1"}}],
            },
            _creds(),
        )
        assert result["deleted"]["movies"] == 1


def _call(session) -> tuple:
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        for cap_id in ids:
            try:
                adapter.execute(cap_id, {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                desc = prop.get("description")
                if desc is None:
                    continue
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc


class TestCatalog:
    def test_get_movie(self):
        session = fake_session([FakeResponse(200, json_body={"title": "Heat"})])
        result = _adapter_with(session).execute(
            "trakt.get_movie", {"movie_id": "heat-1995", "extended": "full"}, _creds()
        )
        assert result["movie"]["title"] == "Heat"
        method, url, kw = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/movies/heat-1995"
        assert kw["params"] == {"extended": "full"}

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "trakt.get_show", {"show_id": "../users/me"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/shows/..%2Fusers%2Fme"

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.get_show", {"show_id": ".."}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_seasons(self):
        session = fake_session([FakeResponse(200, json_body=[{"number": 1}])])
        result = _adapter_with(session).execute(
            "trakt.list_seasons", {"show_id": "bb"}, _creds()
        )
        assert result["items"] == [{"number": 1}]
        assert _call(session)[1].endswith("/shows/bb/seasons")

    def test_get_season_info(self):
        session = fake_session([FakeResponse(200, json_body={"number": 2})])
        result = _adapter_with(session).execute(
            "trakt.get_season", {"show_id": "bb", "season": 2}, _creds()
        )
        assert result["season"]["number"] == 2
        assert _call(session)[1].endswith("/shows/bb/seasons/2/info")

    def test_list_season_episodes(self):
        session = fake_session([FakeResponse(200, json_body=[{"number": 1}])])
        _adapter_with(session).execute(
            "trakt.list_season_episodes", {"show_id": "bb", "season": 0}, _creds()
        )
        assert _call(session)[1].endswith("/shows/bb/seasons/0")

    def test_get_episode(self):
        session = fake_session([FakeResponse(200, json_body={"title": "Pilot"})])
        result = _adapter_with(session).execute(
            "trakt.get_episode",
            {"show_id": "bb", "season": 1, "episode": 1},
            _creds(),
        )
        assert result["episode"]["title"] == "Pilot"
        assert _call(session)[1].endswith("/shows/bb/seasons/1/episodes/1")

    def test_season_must_be_integer(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.get_season", {"show_id": "bb", "season": "x"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_person_and_credits(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"name": "Bryan"}),
                FakeResponse(200, json_body={"cast": [{"character": "Walt"}]}),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute(
                "trakt.get_person", {"person_id": "bryan-cranston"}, _creds()
            )["person"]["name"]
            == "Bryan"
        )
        result = adapter.execute(
            "trakt.list_person_credits",
            {"person_id": "bryan-cranston", "media_type": "shows"},
            _creds(),
        )
        assert result["credits"]["cast"][0]["character"] == "Walt"
        assert _call(session)[1].endswith("/people/bryan-cranston/shows")

    def test_media_ratings_for_episode(self):
        session = fake_session([FakeResponse(200, json_body={"rating": 9.1})])
        result = _adapter_with(session).execute(
            "trakt.get_media_ratings",
            {
                "target": "episode",
                "id": "bb",
                "season": 5,
                "episode": 14,
                "include_external": True,
            },
            _creds(),
        )
        assert result["ratings"]["rating"] == 9.1
        _, url, kw = _call(session)
        assert url.endswith("/shows/bb/seasons/5/episodes/14/ratings")
        assert kw["params"] == {"extended": "all"}

    def test_media_target_requires_season(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.get_media_stats", {"target": "season", "id": "bb"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_media_stats_movie(self):
        session = fake_session([FakeResponse(200, json_body={"watchers": 5})])
        result = _adapter_with(session).execute(
            "trakt.get_media_stats", {"target": "movie", "id": "heat"}, _creds()
        )
        assert result["stats"]["watchers"] == 5
        assert _call(session)[1].endswith("/movies/heat/stats")

    def test_media_watchers_and_people(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"username": "a"}]),
                FakeResponse(200, json_body={"cast": []}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.list_media_watchers", {"target": "show", "id": "bb"}, _creds()
        )
        assert result["items"][0]["username"] == "a"
        assert session.request.call_args_list[0].args[1].endswith("/shows/bb/watching")
        result = adapter.execute(
            "trakt.list_media_people",
            {"target": "season", "id": "bb", "season": 1},
            _creds(),
        )
        assert result["people"] == {"cast": []}
        assert _call(session)[1].endswith("/shows/bb/seasons/1/people")

    def test_media_comments(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1}], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_media_comments",
            {"target": "movie", "id": "heat", "sort": "likes", "language": "en"},
            _creds(),
        )
        assert result["items"][0]["id"] == 1
        assert result["item_count"] == 250
        _, url, kw = _call(session)
        assert url.endswith("/movies/heat/comments/likes")
        assert kw["params"]["language"] == "en"
        assert kw["params"]["limit"] == "10"

    def test_media_lists(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_media_lists",
            {"target": "show", "id": "bb", "type": "official", "sort": "likes"},
            _creds(),
        )
        assert _call(session)[1].endswith("/shows/bb/lists/official/likes")

    def test_media_lists_rejects_bad_sort(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_media_lists",
                {"target": "show", "id": "bb", "sort": "x"},
                _creds(),
            )

    def test_translations_videos_aliases_studios_sentiments(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"language": "de"}]),
                FakeResponse(200, json_body=[{"site": "youtube"}]),
                FakeResponse(200, json_body=[{"title": "X"}]),
                FakeResponse(200, json_body=[{"name": "A24"}]),
                FakeResponse(200, json_body={"good": 1}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_media_translations",
            {"target": "movie", "id": "heat", "language": "de"},
            _creds(),
        )
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/movies/heat/translations")
        assert calls[0].kwargs["params"] == {"language": "de"}
        adapter.execute(
            "trakt.list_media_videos", {"target": "show", "id": "bb"}, _creds()
        )
        assert calls[1].args[1].endswith("/shows/bb/videos")
        adapter.execute(
            "trakt.list_media_aliases", {"target": "show", "id": "bb"}, _creds()
        )
        assert calls[2].args[1].endswith("/shows/bb/aliases")
        adapter.execute(
            "trakt.list_media_studios", {"target": "movie", "id": "heat"}, _creds()
        )
        assert calls[3].args[1].endswith("/movies/heat/studios")
        result = adapter.execute(
            "trakt.get_media_sentiments", {"target": "movie", "id": "heat"}, _creds()
        )
        assert result["sentiments"] == {"good": 1}

    def test_aliases_reject_episode_target(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_media_aliases",
                {"target": "episode", "id": "bb", "season": 1, "episode": 1},
                _creds(),
            )

    def test_related(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_related", {"target": "movie", "id": "heat"}, _creds()
        )
        assert _call(session)[1].endswith("/movies/heat/related")

    def test_movie_releases_with_country(self):
        session = fake_session([FakeResponse(200, json_body=[{"country": "us"}])])
        _adapter_with(session).execute(
            "trakt.list_movie_releases", {"movie_id": "heat", "country": "US"}, _creds()
        )
        assert _call(session)[1].endswith("/movies/heat/releases/us")

    def test_movie_releases_bad_country(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_movie_releases",
                {"movie_id": "heat", "country": "usa"},
                _creds(),
            )

    def test_show_certifications(self):
        session = fake_session([FakeResponse(200, json_body=[{"country": "us"}])])
        result = _adapter_with(session).execute(
            "trakt.list_show_certifications", {"show_id": "bb"}, _creds()
        )
        assert result["items"][0]["country"] == "us"
        assert _call(session)[1].endswith("/shows/bb/certifications")

    def test_next_episode_204_is_null(self):
        session = fake_session([FakeResponse(204, content=b"")])
        result = _adapter_with(session).execute(
            "trakt.get_next_episode", {"show_id": "bb"}, _creds()
        )
        assert result == {"episode": None}
        assert _call(session)[1].endswith("/shows/bb/next_episode")

    def test_last_episode(self):
        session = fake_session([FakeResponse(200, json_body={"number": 16})])
        result = _adapter_with(session).execute(
            "trakt.get_last_episode", {"show_id": "bb"}, _creds()
        )
        assert result["episode"]["number"] == 16
        assert _call(session)[1].endswith("/shows/bb/last_episode")


class TestDiscovery:
    def test_trending_chart_with_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body=[{"watchers": 3}], headers=_pagination_headers()
                )
            ]
        )
        result = _adapter_with(session).execute(
            "trakt.list_chart",
            {
                "chart": "trending",
                "media_type": "shows",
                "genres": "drama",
                "ignore_watched": True,
                "limit": 25,
            },
            _creds(),
        )
        assert result["items"][0]["watchers"] == 3
        _, url, kw = _call(session)
        assert url.endswith("/shows/trending")
        assert kw["params"]["genres"] == "drama"
        assert kw["params"]["ignore_watched"] == "true"
        assert kw["params"]["limit"] == "25"

    def test_period_chart_defaults_weekly(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_chart", {"chart": "played"}, _creds()
        )
        assert _call(session)[1].endswith("/movies/played/weekly")

    def test_streaming_rejects_yearly(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_chart",
                {"chart": "streaming", "period": "yearly"},
                _creds(),
            )

    def test_media_only_for_some_charts(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_chart",
                {"chart": "hot", "media_type": "media"},
                _creds(),
            )

    def test_box_office(self):
        session = fake_session([FakeResponse(200, json_body=[{"revenue": 1}])])
        result = _adapter_with(session).execute("trakt.list_box_office", {}, _creds())
        assert result["items"][0]["revenue"] == 1
        assert _call(session)[1].endswith("/movies/boxoffice")

    def test_updates_ids_only(self):
        session = fake_session(
            [FakeResponse(200, json_body=[1, 2], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_updates",
            {"media_type": "people", "start_date": "2026-01-01", "ids_only": True},
            _creds(),
        )
        assert result["items"] == [1, 2]
        assert _call(session)[1].endswith("/people/updates/id/2026-01-01")

    def test_reference_lists(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"slug": "drama"}]),
                FakeResponse(200, json_body=[{"code": "us"}]),
                FakeResponse(200, json_body=[{"code": "en"}]),
                FakeResponse(200, json_body={"us": []}),
                FakeResponse(200, json_body=[{"name": "HBO"}]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_genres", {"media_type": "shows"}, _creds())
        adapter.execute("trakt.list_countries", {}, _creds())
        adapter.execute("trakt.list_languages", {}, _creds())
        certs = adapter.execute("trakt.list_certifications", {}, _creds())
        nets = adapter.execute("trakt.list_networks", {}, _creds())
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith("/genres/shows")
        assert urls[1].endswith("/countries/movies")
        assert urls[2].endswith("/languages/movies")
        assert urls[3].endswith("/certifications/movies")
        assert certs["certifications"] == {"us": []}
        assert nets["items"][0]["name"] == "HBO"

    def test_trending_searches(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_trending_searches", {"type": "people"}, _creds()
        )
        assert _call(session)[1].endswith("/search/recent_by_id/global/people")

    def test_add_recent_search(self):
        session = fake_session([FakeResponse(201, json_body={"id": 1})])
        result = _adapter_with(session).execute(
            "trakt.add_recent_search",
            {"query": "heat", "id": 1234, "type": "movies"},
            _creds(),
        )
        assert result == {"id": 1}
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/search/recent")
        assert kw["json"] == {"query": "heat", "id": 1234, "type": "movies"}

    def test_exact_search(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.search",
            {"type": "show", "query": "Lost", "exact": True, "extended": "full"},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/search/show/exact")
        assert kw["params"]["query"] == "Lost"
        assert kw["params"]["extended"] == "full"

    def test_exact_search_rejects_people(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.search",
                {"type": "person", "query": "x", "exact": True},
                _creds(),
            )


class TestUserParamOnExistingReads:
    def test_history_for_other_user(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_history",
            {"type": "episodes", "user": "sean", "extended": "full"},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/users/sean/history/episodes")
        assert kw["params"]["extended"] == "full"

    def test_watchlist_sort_how(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_watchlist",
            {"type": "shows", "sort": "added", "sort_how": "desc"},
            _creds(),
        )
        assert _call(session)[1].endswith("/users/me/watchlist/shows/added/desc")

    def test_ratings_for_other_user(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_ratings", {"user": "sean", "type": "movies"}, _creds()
        )
        assert _call(session)[1].endswith("/users/sean/ratings/movies")


class TestLibrary:
    def test_last_activities(self):
        session = fake_session([FakeResponse(200, json_body={"all": "2026-01-01"})])
        result = _adapter_with(session).execute(
            "trakt.get_last_activities", {}, _creds()
        )
        assert result["activities"]["all"] == "2026-01-01"
        assert _call(session)[1].endswith("/sync/last_activities")

    def test_playback(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 13}], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_playback",
            {"type": "episodes", "start_at": "2026-01-01"},
            _creds(),
        )
        assert result["items"][0]["id"] == 13
        _, url, kw = _call(session)
        assert url.endswith("/sync/playback/episodes")
        assert kw["params"]["start_at"] == "2026-01-01"

    def test_remove_playback(self):
        session = fake_session([FakeResponse(204, content=b"")])
        result = _adapter_with(session).execute(
            "trakt.remove_playback", {"playback_id": 13}, _creds()
        )
        assert result == {"ok": True}
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/sync/playback/13")

    def test_watched(self):
        session = fake_session([FakeResponse(200, json_body=[{"plays": 2}])])
        result = _adapter_with(session).execute(
            "trakt.list_watched",
            {"type": "shows", "specials": True, "hidden": True, "user": "sean"},
            _creds(),
        )
        assert result == {"items": [{"plays": 2}]}
        _, url, kw = _call(session)
        assert url.endswith("/users/sean/watched/shows")
        assert kw["params"] == {"specials": "true", "hidden": "true"}

    def test_watched_min_is_paginated(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"plays": 2}], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_watched",
            {
                "type": "shows",
                "extended": "min",
                "season_numbers": True,
                "hidden": True,
                "page": 2,
                "limit": 50,
            },
            _creds(),
        )
        assert result["items"][0]["plays"] == 2
        assert result["page_count"] == 3
        _, url, kw = _call(session)
        assert url.endswith("/users/me/watched/shows")
        assert kw["params"] == {
            "page": "2",
            "limit": "50",
            "extended": "min",
            "season_numbers": "true",
        }

    def test_watched_rejects_episodes(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_watched", {"type": "episodes"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_collection_me_minimal(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_collection",
            {"type": "episodes", "minimal": True, "available_on": "netflix"},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/sync/collection/minimal/episodes")
        assert kw["params"] == {"available_on": "netflix"}

    def test_collection_me_is_paginated(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1}], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_collection",
            {"type": "media", "available_on": "netflix", "page": 2},
            _creds(),
        )
        assert result["items"] == [{"id": 1}]
        assert result["item_count"] == 250
        _, url, kw = _call(session)
        assert url.endswith("/sync/collection/media")
        assert kw["params"] == {"page": "2", "limit": "100", "available_on": "netflix"}

    def test_collection_me_shows_is_not_paginated(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_collection", {"type": "shows"}, _creds()
        )
        _, url, kw = _call(session)
        assert url.endswith("/sync/collection/shows")
        assert kw["params"] is None

    def test_collection_other_user(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_collection",
            {
                "type": "shows",
                "user": "sean",
                "genres": "drama",
                "available_on": "netflix",
            },
            _creds(),
        )
        assert result["page"] == 1
        _, url, kw = _call(session)
        assert url.endswith("/users/sean/collection/shows")
        assert kw["params"] == {"page": "1", "limit": "100", "genres": "drama"}

    def test_collection_other_user_rejects_media(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_collection", {"type": "media", "user": "sean"}, _creds()
            )

    def test_up_next_standard_and_nitro(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_up_next",
            {"include_stats": True, "sort_how": "asc", "extended": "full"},
            _creds(),
        )
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/sync/progress/up_next")
        assert first.kwargs["params"]["include_stats"] == "true"
        assert first.kwargs["params"]["extended"] == "full"
        adapter.execute(
            "trakt.list_up_next",
            {"intent": "continue", "genres": "drama", "extended": "full"},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/sync/progress/up_next_nitro")
        assert kw["params"] == {
            "page": "1",
            "limit": "10",
            "intent": "continue",
            "genres": "drama",
        }

    def test_up_next_rejects_stats_with_intent(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_up_next",
                {"intent": "start", "include_stats": True},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_up_next_rejects_filters_without_intent(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_up_next", {"watchnow": "any"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_watched_progress(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_watched_progress", {"hide_completed": True}, _creds()
        )
        _, url, kw = _call(session)
        assert url.endswith("/sync/progress/watched")
        assert kw["params"]["hide_completed"] == "true"

    def test_show_progress_collection(self):
        session = fake_session([FakeResponse(200, json_body={"aired": 10})])
        result = _adapter_with(session).execute(
            "trakt.get_show_progress",
            {"show_id": "bb", "kind": "collection", "last_activity": "collected"},
            _creds(),
        )
        assert result["progress"]["aired"] == 10
        _, url, kw = _call(session)
        assert url.endswith("/shows/bb/progress/collection")
        assert kw["params"] == {"last_activity": "collected"}

    def test_reset_and_undo_show_progress(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"reset_at": "2026-01-01T00:00:00Z"}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.reset_show_progress",
            {"show_id": "bb", "reset_at": "2026-01-01T00:00:00Z"},
            _creds(),
        )
        assert result["reset_at"] == "2026-01-01T00:00:00Z"
        first = session.request.call_args_list[0]
        assert first.args[0] == "POST"
        assert first.args[1].endswith("/shows/bb/progress/watched/reset")
        assert first.kwargs["json"] == {"reset_at": "2026-01-01T00:00:00Z"}
        assert adapter.execute(
            "trakt.undo_show_progress_reset", {"show_id": "bb"}, _creds()
        ) == {"ok": True}
        assert _call(session)[0] == "DELETE"


class TestFavoritesAndOrdering:
    def test_list_favorites(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 7}], headers=_pagination_headers())]
        )
        result = _adapter_with(session).execute(
            "trakt.list_favorites",
            {"type": "movies", "sort_by": "added", "sort_how": "desc"},
            _creds(),
        )
        assert result["items"][0]["id"] == 7
        assert _call(session)[1].endswith("/users/me/favorites/movies/added/desc")

    def test_add_and_remove_favorites(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"added": {"movies": 1}}),
                FakeResponse(200, json_body={"deleted": {"movies": 1}}),
            ]
        )
        adapter = _adapter_with(session)
        items = {"movies": [{"ids": {"trakt": 1}, "notes": "classic"}]}
        assert adapter.execute("trakt.add_to_favorites", items, _creds())["added"]
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/sync/favorites")
        assert first.kwargs["json"] == items
        adapter.execute("trakt.remove_from_favorites", items, _creds())
        assert _call(session)[1].endswith("/sync/favorites/remove")

    def test_reorder_favorites_requires_int_list(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.reorder_favorites", {"rank": ["a"]}, _creds()
            )

    def test_reorder_watchlist(self):
        session = fake_session([FakeResponse(200, json_body={"updated": 3})])
        _adapter_with(session).execute(
            "trakt.reorder_watchlist", {"rank": [3, 1, 2]}, _creds()
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/sync/watchlist/reorder")
        assert kw["json"] == {"rank": [3, 1, 2]}

    def test_update_watchlist_item(self):
        session = fake_session([FakeResponse(204, content=b"")])
        result = _adapter_with(session).execute(
            "trakt.update_watchlist_item",
            {"list_item_id": 55, "notes": "watch with Sam"},
            _creds(),
        )
        assert result == {"ok": True}
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/sync/watchlist/55")
        assert kw["json"] == {"notes": "watch with Sam"}

    def test_update_item_needs_a_field(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.update_favorite_item", {"list_item_id": 1}, _creds()
            )

    def test_update_favorite_item(self):
        session = fake_session([FakeResponse(204, content=b"")])
        _adapter_with(session).execute(
            "trakt.update_favorite_item", {"list_item_id": 9, "rank": 1}, _creds()
        )
        assert _call(session)[1].endswith("/sync/favorites/9")

    def test_update_watchlist_items(self):
        session = fake_session([FakeResponse(200, json_body={"updated": 1})])
        _adapter_with(session).execute(
            "trakt.update_watchlist_items",
            {"movies": [{"ids": {"trakt": 1}, "notes": "x"}]},
            _creds(),
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/sync/watchlist")

    def test_hide_recommendation(self):
        session = fake_session([FakeResponse(204, content=b"")])
        _adapter_with(session).execute(
            "trakt.hide_recommendation", {"type": "shows", "id": "bb"}, _creds()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url.endswith("/recommendations/shows/bb")

    def test_hidden_items(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(201, json_body={"added": {"shows": 1}}),
                FakeResponse(200, json_body={"deleted": {"shows": 1}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_hidden_items",
            {"section": "progress_watched", "type": "show"},
            _creds(),
        )
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/users/hidden/progress_watched")
        assert first.kwargs["params"]["type"] == "show"
        shows = {"shows": [{"ids": {"slug": "bb"}}]}
        adapter.execute("trakt.hide_items", {"section": "dropped", **shows}, _creds())
        second = session.request.call_args_list[1]
        assert second.args[1].endswith("/users/hidden/dropped")
        assert second.kwargs["json"] == shows
        adapter.execute("trakt.unhide_items", {"section": "dropped", **shows}, _creds())
        assert _call(session)[1].endswith("/users/hidden/dropped/remove")

    def test_hidden_bad_section(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.hide_items",
                {"section": "x", "shows": [{"ids": {"trakt": 1}}]},
                _creds(),
            )


class TestUsers:
    def test_get_user_profile(self):
        session = fake_session([FakeResponse(200, json_body={"username": "sean"})])
        result = _adapter_with(session).execute(
            "trakt.get_user", {"user": "sean", "extended": "full"}, _creds()
        )
        assert result["user"]["username"] == "sean"
        _, url, kw = _call(session)
        assert url.endswith("/users/sean")
        assert kw["params"] == {"extended": "full"}

    def test_stats_defaults_to_me(self):
        session = fake_session([FakeResponse(200, json_body={"movies": {}})])
        _adapter_with(session).execute("trakt.get_user_stats", {}, _creds())
        assert _call(session)[1].endswith("/users/me/stats")

    def test_user_watching_204(self):
        session = fake_session([FakeResponse(204, content=b"")])
        result = _adapter_with(session).execute(
            "trakt.get_user_watching", {"user": "sean"}, _creds()
        )
        assert result == {"watching": None}
        assert _call(session)[1].endswith("/users/sean/watching")

    def test_network_lists(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"user": {"username": "a"}}])
                for _ in range(3)
            ]
        )
        adapter = _adapter_with(session)
        for cap, suffix in (
            ("trakt.list_followers", "/users/sean/followers"),
            ("trakt.list_following", "/users/sean/following"),
            ("trakt.list_friends", "/users/sean/friends"),
        ):
            result = adapter.execute(cap, {"user": "sean"}, _creds())
            assert result["items"][0]["user"]["username"] == "a"
            assert _call(session)[1].endswith(suffix)

    def test_follow_and_unfollow(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"approved_at": None}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("trakt.follow_user", {"user": "sean"}, _creds())
        assert result == {"approved_at": None}
        first = session.request.call_args_list[0]
        assert first.args[0] == "POST"
        assert first.args[1].endswith("/users/sean/follow")
        assert adapter.execute("trakt.unfollow_user", {"user": "sean"}, _creds()) == {
            "ok": True
        }
        assert _call(session)[0] == "DELETE"

    def test_follow_self_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.follow_user", {"user": "me"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_block_unblock_and_list(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={}),
                FakeResponse(204, content=b""),
                FakeResponse(200, json_body=[{"user": {"username": "x"}}]),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.block_user", {"user": "x"}, _creds())
        assert session.request.call_args_list[0].args[1].endswith("/users/x/block")
        adapter.execute("trakt.unblock_user", {"user": "x"}, _creds())
        assert session.request.call_args_list[1].args[0] == "DELETE"
        result = adapter.execute("trakt.list_blocked_users", {}, _creds())
        assert result["items"][0]["user"]["username"] == "x"
        assert _call(session)[1].endswith("/users/blocked")

    def test_follow_requests(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": 3}]),
                FakeResponse(200, json_body=[]),
                FakeResponse(200, json_body={"followed_at": "x"}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_follow_requests", {}, _creds())
        assert session.request.call_args_list[0].args[1].endswith("/users/requests")
        adapter.execute(
            "trakt.list_follow_requests", {"direction": "outgoing"}, _creds()
        )
        assert (
            session.request.call_args_list[1]
            .args[1]
            .endswith("/users/requests/following")
        )
        adapter.execute("trakt.approve_follow_request", {"request_id": 3}, _creds())
        third = session.request.call_args_list[2]
        assert third.args[0] == "POST"
        assert third.args[1].endswith("/users/requests/3")
        adapter.execute("trakt.deny_follow_request", {"request_id": 3}, _creds())
        assert _call(session)[0] == "DELETE"

    def test_likes_and_comments(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_user_likes", {"type": "lists"}, _creds())
        assert (
            session.request.call_args_list[0].args[1].endswith("/users/me/likes/lists")
        )
        adapter.execute(
            "trakt.list_user_comments",
            {
                "user": "sean",
                "comment_type": "reviews",
                "type": "movies",
                "include_replies": "only",
            },
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/users/sean/comments/reviews/movies")
        assert kw["params"]["include_replies"] == "only"

    def test_reviews(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"plays": 10}),
                FakeResponse(200, json_body={"persona": "binger"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.get_month_in_review", {"year": 2026, "month": 3}, _creds()
        )
        assert result["review"]["plays"] == 10
        assert (
            session.request.call_args_list[0].args[1].endswith("/users/me/mir/2026/3")
        )
        adapter.execute(
            "trakt.get_year_in_review", {"year": 2026, "persona": True}, _creds()
        )
        assert _call(session)[1].endswith("/users/me/yir/2026/persona")

    def test_month_out_of_range(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.get_month_in_review", {"year": 2026, "month": 13}, _creds()
            )

    def test_year_persona_needs_2026(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.get_year_in_review", {"year": 2025, "persona": True}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_settings_scrubs_account_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {"username": "mads"},
                        "account": {"timezone": "UTC", "token": "SECRET"},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute("trakt.get_settings", {}, _creds())
        assert result["settings"]["account"] == {"timezone": "UTC"}
        assert _call(session)[1].endswith("/users/settings")
        assert "SECRET" not in str(result)

    def test_update_settings(self):
        session = fake_session([FakeResponse(204, content=b"")])
        result = _adapter_with(session).execute(
            "trakt.update_settings",
            {"user": {"location": "Oslo"}, "ignored": 1},
            _creds(),
        )
        assert result == {"ok": True}
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/users/settings")
        assert kw["json"] == {"user": {"location": "Oslo"}}

    def test_update_settings_scrubs_account_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {"location": "Oslo"},
                        "account": {"timezone": "UTC", "token": "SECRET"},
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "trakt.update_settings", {"user": {"location": "Oslo"}}, _creds()
        )
        assert result["account"] == {"timezone": "UTC"}
        assert "SECRET" not in str(result)
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url.endswith("/users/settings")

    def test_update_settings_requires_body(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.update_settings", {}, _creds()
            )

    def test_saved_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_saved_filters", {"section": "shows"}, _creds()
        )
        assert _call(session)[1].endswith("/users/saved_filters/shows")


class TestComments:
    def test_get_comment_and_item(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 8, "comment": "hi"}),
                FakeResponse(200, json_body={"type": "movie"}),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.get_comment", {"comment_id": 8}, _creds())[
                "comment"
            ]["id"]
            == 8
        )
        assert session.request.call_args_list[0].args[1].endswith("/comments/8")
        result = adapter.execute("trakt.get_comment_item", {"comment_id": 8}, _creds())
        assert result["item"]["type"] == "movie"
        assert _call(session)[1].endswith("/comments/8/item")

    def test_comment_id_must_be_positive_int(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.get_comment", {"comment_id": "../x"}, _creds()
            )

    def test_replies_and_likes(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": 9}], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.list_comment_replies", {"comment_id": 8}, _creds()
        )
        assert result["items"][0]["id"] == 9
        assert session.request.call_args_list[0].args[1].endswith("/comments/8/replies")
        adapter.execute("trakt.list_comment_likes", {"comment_id": 8}, _creds())
        assert _call(session)[1].endswith("/comments/8/likes")

    def test_post_comment_on_episode(self):
        session = fake_session([FakeResponse(201, json_body={"id": 10})])
        result = _adapter_with(session).execute(
            "trakt.post_comment",
            {
                "target": "episode",
                "ids": {"trakt": 73640},
                "comment": "What a finale",
                "spoiler": True,
                "sharing": {"mastodon": False},
            },
            _creds(),
        )
        assert result["id"] == 10
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/comments")
        assert kw["json"] == {
            "episode": {"ids": {"trakt": 73640}},
            "comment": "What a finale",
            "spoiler": True,
            "sharing": {"mastodon": False},
        }

    def test_reply_with_gif_only(self):
        session = fake_session([FakeResponse(201, json_body={"id": 12})])
        gif = {"url": "https://klipy.com/gifs/wow"}
        result = _adapter_with(session).execute(
            "trakt.reply_to_comment", {"comment_id": 8, "gif": gif}, _creds()
        )
        assert result["id"] == 12
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/comments/8/replies")
        assert kw["json"] == {"spoiler": False, "gif": gif}

    def test_comment_needs_text_or_gif(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.post_comment",
                {"target": "movie", "ids": {"trakt": 1}, "gif": None},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_post_comment_requires_ids_object(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.post_comment",
                {"target": "movie", "ids": "heat", "comment": "x"},
                _creds(),
            )

    def test_reply_update_delete(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"id": 11}),
                FakeResponse(200, json_body={"id": 11, "comment": "edited"}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.reply_to_comment", {"comment_id": 8, "comment": "agree"}, _creds()
        )
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/comments/8/replies")
        assert first.kwargs["json"] == {"comment": "agree", "spoiler": False}
        adapter.execute(
            "trakt.update_comment",
            {"comment_id": 11, "comment": "edited", "spoiler": False},
            _creds(),
        )
        second = session.request.call_args_list[1]
        assert second.args[0] == "PUT"
        assert second.args[1].endswith("/comments/11")
        assert adapter.execute(
            "trakt.delete_comment", {"comment_id": 11}, _creds()
        ) == {"ok": True}
        assert _call(session)[0] == "DELETE"

    def test_update_comment_requires_explicit_spoiler(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.update_comment", {"comment_id": 1, "comment": "x"}, _creds()
            )

    def test_like_unlike(self):
        session = fake_session(
            [FakeResponse(204, content=b""), FakeResponse(204, content=b"")]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.like_comment", {"comment_id": 8}, _creds())
        first = session.request.call_args_list[0]
        assert (first.args[0], first.args[1].endswith("/comments/8/like")) == (
            "POST",
            True,
        )
        adapter.execute("trakt.unlike_comment", {"comment_id": 8}, _creds())
        assert _call(session)[0] == "DELETE"

    def test_reactions(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"like": 3}),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(201, json_body={}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "trakt.get_comment_reaction_summary", {"comment_id": 8}, _creds()
        )
        assert result["summary"]["like"] == 3
        adapter.execute("trakt.list_comment_reactions", {"comment_id": 8}, _creds())
        assert (
            session.request.call_args_list[1].args[1].endswith("/comments/8/reactions")
        )
        adapter.execute(
            "trakt.add_comment_reaction",
            {"comment_id": 8, "reaction": "bravo"},
            _creds(),
        )
        third = session.request.call_args_list[2]
        assert third.args[0] == "POST"
        assert third.args[1].endswith("/comments/8/reactions/bravo")
        adapter.execute(
            "trakt.remove_comment_reaction",
            {"comment_id": 8, "reaction": "bravo"},
            _creds(),
        )
        assert _call(session)[0] == "DELETE"

    def test_bad_reaction(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.add_comment_reaction",
                {"comment_id": 8, "reaction": "meh"},
                _creds(),
            )

    def test_comments_feed(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_comments_feed",
            {
                "feed": "recent",
                "comment_type": "reviews",
                "type": "shows",
                "include_replies": False,
            },
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/comments/recent/reviews/shows")
        assert kw["params"]["include_replies"] == "false"

    def test_my_comment_reactions(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute("trakt.list_my_comment_reactions", {}, _creds())
        assert _call(session)[1].endswith("/users/reactions/comments")

    def test_report_comment(self):
        session = fake_session([FakeResponse(201, json_body={"ok": True})])
        _adapter_with(session).execute(
            "trakt.report_comment",
            {"comment_id": 8, "reason": "spoilers", "message": "untagged"},
            _creds(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/comments/8/report")
        assert kw["json"] == {"reason": "spoilers", "message": "untagged"}


class TestListsExtras:
    def test_user_lists_for_other_user_sorted(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_user_lists", {"user": "sean", "sort_by": "updated"}, _creds()
        )
        _, url, kw = _call(session)
        assert url.endswith("/users/sean/lists")
        assert kw["params"] == {"sort_by": "updated"}

    def test_list_items_sorted(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.get_list_items",
            {
                "list_id": "favs",
                "type": "movie",
                "sort_by": "added",
                "sort_how": "desc",
            },
            _creds(),
        )
        assert _call(session)[1].endswith("/users/me/lists/favs/items/movie/added/desc")

    def test_list_items_sort_needs_type(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.get_list_items",
                {"list_id": "favs", "sort_by": "added"},
                _creds(),
            )

    def test_get_own_list_and_collaborations(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"name": "Favs"}),
                FakeResponse(200, json_body=[{"name": "Shared"}]),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.get_list", {"list_id": "favs"}, _creds())["list"][
                "name"
            ]
            == "Favs"
        )
        assert (
            session.request.call_args_list[0].args[1].endswith("/users/me/lists/favs")
        )
        result = adapter.execute("trakt.list_list_collaborations", {}, _creds())
        assert result["lists"][0]["name"] == "Shared"
        assert _call(session)[1].endswith("/users/me/lists/collaborations")

    def test_reorder_and_update_items(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"updated": 2}),
                FakeResponse(200, json_body={"updated": 2}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.reorder_lists", {"rank": [2, 1]}, _creds())
        assert (
            session.request.call_args_list[0]
            .args[1]
            .endswith("/users/me/lists/reorder")
        )
        adapter.execute(
            "trakt.reorder_list_items", {"list_id": "favs", "rank": [5, 4]}, _creds()
        )
        second = session.request.call_args_list[1]
        assert second.args[1].endswith("/users/me/lists/favs/items/reorder")
        assert second.kwargs["json"] == {"rank": [5, 4]}
        adapter.execute(
            "trakt.update_list_item",
            {"list_id": "favs", "list_item_id": 5, "notes": "best"},
            _creds(),
        )
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/users/me/lists/favs/items/5")
        assert kw["json"] == {"notes": "best"}

    def test_popular_lists(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_popular_lists",
            {"chart": "popular", "type": "official"},
            _creds(),
        )
        assert _call(session)[1].endswith("/lists/popular/official")

    def test_public_list_reads(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"name": "Top"}),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.get_public_list", {"list_id": 42}, _creds())["list"][
                "name"
            ]
            == "Top"
        )
        adapter.execute(
            "trakt.list_public_list_items", {"list_id": 42, "type": "show"}, _creds()
        )
        adapter.execute(
            "trakt.list_list_comments", {"list_id": 42, "sort": "likes"}, _creds()
        )
        adapter.execute("trakt.list_list_likes", {"list_id": 42}, _creds())
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith("/lists/42")
        assert urls[1].endswith("/lists/42/items/show")
        assert urls[2].endswith("/lists/42/comments/likes")
        assert urls[3].endswith("/lists/42/likes")

    def test_list_comments_rejects_rating_sort(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_list_comments", {"list_id": 42, "sort": "highest"}, _creds()
            )

    def test_like_unlike_report_list(self):
        session = fake_session(
            [
                FakeResponse(204, content=b""),
                FakeResponse(204, content=b""),
                FakeResponse(201, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.like_list", {"list_id": 42}, _creds())
        assert session.request.call_args_list[0].args[:2] == (
            "POST",
            f"{API_BASE}/lists/42/like",
        )
        adapter.execute("trakt.unlike_list", {"list_id": 42}, _creds())
        assert session.request.call_args_list[1].args[0] == "DELETE"
        adapter.execute(
            "trakt.report_list", {"list_id": 42, "reason": "spam"}, _creds()
        )
        _, url, kw = _call(session)
        assert url.endswith("/lists/42/report")
        assert kw["json"] == {"reason": "spam"}


class TestCalendarPaths:
    def test_new_shows_maps_to_real_path(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_calendar",
            {"kind": "new-shows", "start_date": "2026-02-01", "days": 7},
            _creds(),
        )
        assert _call(session)[1].endswith("/calendars/my/shows/new/2026-02-01/7")

    def test_global_finales_with_filters(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_calendar",
            {
                "target": "all",
                "kind": "finales",
                "start_date": "2026-02-01",
                "days": 3,
                "genres": "drama",
                "group": "day",
            },
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/calendars/all/shows/finales/2026-02-01/3")
        assert kw["params"] == {"genres": "drama", "group": "day"}

    def test_hot_releases(self):
        session = fake_session([FakeResponse(200, json_body=[{"title": "X"}])])
        result = _adapter_with(session).execute(
            "trakt.list_hot_releases",
            {"kind": "premieres", "start_date": "2026-02-01", "days": 14},
            _creds(),
        )
        assert result["items"][0]["title"] == "X"
        assert _call(session)[1].endswith(
            "/calendars/releases/hot/premieres/2026-02-01/14"
        )

    def test_hot_releases_all(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_hot_releases", {"start_date": "2026-02-01"}, _creds()
        )
        assert _call(session)[1].endswith("/calendars/releases/hot/2026-02-01/7")


class TestNotes:
    def test_list_notes(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_notes", {"type": "history"}, _creds()
        )
        assert _call(session)[1].endswith("/users/me/notes/history")

    def test_create_note_attached_to_history(self):
        session = fake_session([FakeResponse(201, json_body={"id": 190})])
        result = _adapter_with(session).execute(
            "trakt.create_note",
            {
                "target": "movie",
                "ids": {"trakt": 28},
                "notes": "Saw this in IMAX",
                "privacy": "public",
                "attached_to": {"type": "history", "id": 43453489},
            },
            _creds(),
        )
        assert result["id"] == 190
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/notes")
        assert kw["json"] == {
            "movie": {"ids": {"trakt": 28}},
            "notes": "Saw this in IMAX",
            "privacy": "public",
            "attached_to": {"type": "history", "id": 43453489},
        }

    def test_create_note_too_long(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.create_note",
                {"target": "movie", "ids": {"trakt": 1}, "notes": "x" * 501},
                _creds(),
            )

    def test_note_crud(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": 5}),
                FakeResponse(200, json_body={"type": "movie"}),
                FakeResponse(200, json_body={"id": 5, "spoiler": True}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.get_note", {"note_id": 5}, _creds())["note"]["id"]
            == 5
        )
        assert adapter.execute("trakt.get_note_item", {"note_id": 5}, _creds())["item"]
        adapter.execute("trakt.update_note", {"note_id": 5, "spoiler": True}, _creds())
        third = session.request.call_args_list[2]
        assert third.args[0] == "PUT"
        assert third.args[1].endswith("/notes/5")
        assert third.kwargs["json"] == {"spoiler": True}
        assert adapter.execute("trakt.delete_note", {"note_id": 5}, _creds()) == {
            "ok": True
        }
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[1].endswith("/notes/5/item")
        assert session.request.call_args_list[3].args[0] == "DELETE"

    def test_update_note_needs_field(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.update_note", {"note_id": 5}, _creds()
            )


class TestReports:
    def test_report_episode(self):
        session = fake_session([FakeResponse(201, json_body={})])
        _adapter_with(session).execute(
            "trakt.report_item",
            {
                "target": "episode",
                "id": "bb",
                "season": 1,
                "episode": 2,
                "reason": "runtime",
                "message": "wrong",
            },
            _creds(),
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/shows/bb/seasons/1/episodes/2/report")
        assert kw["json"] == {"reason": "runtime", "message": "wrong"}

    def test_report_person_and_user(self):
        session = fake_session(
            [FakeResponse(201, json_body={}), FakeResponse(201, json_body={})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.report_item",
            {"target": "person", "id": "bryan-cranston", "reason": "duplicate"},
            _creds(),
        )
        assert (
            session.request.call_args_list[0]
            .args[1]
            .endswith("/people/bryan-cranston/report")
        )
        adapter.execute(
            "trakt.report_item",
            {"target": "user", "id": "spammer", "reason": "spam"},
            _creds(),
        )
        assert _call(session)[1].endswith("/users/spammer/report")

    def test_user_report_rejects_media_reason(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.report_item",
                {"target": "user", "id": "x", "reason": "runtime"},
                _creds(),
            )

    def test_refresh_justwatch(self):
        session = fake_session([FakeResponse(202, json_body={"queued": True})])
        result = _adapter_with(session).execute(
            "trakt.refresh_justwatch_links", {"target": "show", "id": "bb"}, _creds()
        )
        assert result == {"queued": True}
        method, url, _ = _call(session)
        assert method == "POST"
        assert url.endswith("/shows/bb/refresh/justwatch")


class TestSmartLists:
    def test_reads(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"name": "Sci-fi"}]),
                FakeResponse(200, json_body={"name": "Sci-fi"}),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[{"name": "Tpl"}]),
                FakeResponse(200, json_body=[{"list": {}}]),
                FakeResponse(200, json_body={"confidence": 0.9}),
            ]
        )
        adapter = _adapter_with(session)
        assert adapter.execute("trakt.list_smart_lists", {}, _creds())["lists"]
        adapter.execute("trakt.get_smart_list", {"list_id": "sci-fi"}, _creds())
        adapter.execute(
            "trakt.list_smart_list_items",
            {
                "list_id": "sci-fi",
                "type": "movies",
                "sort_by": "votes",
                "genres": "science-fiction",
            },
            _creds(),
        )
        adapter.execute("trakt.list_smart_list_templates", {}, _creds())
        assert adapter.execute("trakt.list_smart_list_drafts", {}, _creds())["drafts"]
        draft = adapter.execute(
            "trakt.get_list_smart_draft", {"list_id": "old"}, _creds()
        )
        assert draft["draft"]["confidence"] == 0.9
        calls = session.request.call_args_list
        urls = [c.args[1] for c in calls]
        assert urls[0].endswith("/users/me/smart-lists")
        assert urls[1].endswith("/smart-lists/sci-fi")
        assert urls[2].endswith("/smart-lists/sci-fi/items/movies/votes/desc")
        assert calls[2].kwargs["params"]["genres"] == "science-fiction"
        assert urls[3].endswith("/smart-lists/templates")
        assert urls[4].endswith("/users/me/smart-list-drafts")
        assert urls[5].endswith("/users/me/lists/old/smart-list-draft")

    def test_create_requires_core_fields(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.create_smart_list", {"name": "x", "source": "trending"}, _creds()
            )

    def test_create_update_delete_convert(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"ids": {"slug": "sf"}}),
                FakeResponse(200, json_body={"ids": {"slug": "sf"}}),
                FakeResponse(204, content=b""),
                FakeResponse(201, json_body={"ids": {"slug": "old"}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.create_smart_list",
            {
                "name": "SF",
                "source": "popular",
                "media_type": "movies",
                "filters": {"genres": ["science-fiction"]},
            },
            _creds(),
        )
        first = session.request.call_args_list[0]
        assert first.args[1].endswith("/users/me/smart-lists")
        assert first.kwargs["json"]["filters"] == {"genres": ["science-fiction"]}
        adapter.execute(
            "trakt.update_smart_list", {"list_id": "sf", "privacy": "public"}, _creds()
        )
        second = session.request.call_args_list[1]
        assert second.args[0] == "PUT"
        assert second.kwargs["json"] == {"privacy": "public"}
        adapter.execute("trakt.delete_smart_list", {"list_id": "sf"}, _creds())
        assert session.request.call_args_list[2].args[0] == "DELETE"
        adapter.execute(
            "trakt.convert_list_to_smart_list", {"list_id": "old"}, _creds()
        )
        method, url, kw = _call(session)
        assert method == "POST"
        assert url.endswith("/users/me/lists/old/smart-list-draft/convert")
        assert kw["json"] == {}

    def test_bad_source(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.create_smart_list",
                {"name": "x", "source": "bogus", "media_type": "movies"},
                _creds(),
            )


class TestIntegrations:
    def test_user_list_comments(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_user_list_comments",
            {"user": "sean", "list": "favorites", "sort": "likes"},
            _creds(),
        )
        assert _call(session)[1].endswith("/users/sean/favorites/comments/likes")

    def test_data_syncs(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": 4}], headers=_pagination_headers()),
                FakeResponse(200, json_body={"id": 4}),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("trakt.list_data_syncs", {"type": "plex"}, _creds())
        assert (
            adapter.execute("trakt.get_data_sync", {"sync_id": 4}, _creds())["sync"][
                "id"
            ]
            == 4
        )
        adapter.execute(
            "trakt.list_data_sync_items", {"sync_id": 4, "status": "skipped"}, _creds()
        )
        assert adapter.execute("trakt.undo_data_sync", {"sync_id": 4}, _creds()) == {
            "ok": True
        }
        calls = session.request.call_args_list
        assert calls[0].args[1].endswith("/users/syncs/plex")
        assert calls[1].args[1].endswith("/users/syncs/4")
        assert calls[2].args[1].endswith("/users/syncs/4/skipped")
        assert (calls[3].args[0], calls[3].args[1].endswith("/users/syncs/4")) == (
            "DELETE",
            True,
        )

    def test_plex_settings_scrubs_webhook_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "connection": {"connected": True},
                        "webhook": {
                            "url": "https://x/plex?token=SECRET",
                            "event_count": 3,
                        },
                    },
                )
            ]
        )
        result = _adapter_with(session).execute("trakt.get_plex_settings", {}, _creds())
        assert result["plex"]["webhook"] == {"event_count": 3}
        assert "SECRET" not in str(result)

    def test_update_plex_settings(self):
        session = fake_session(
            [FakeResponse(200, json_body={"webhook": {"url": "u?token=SECRET"}})]
        )
        result = _adapter_with(session).execute(
            "trakt.update_plex_settings",
            {"scrobbler": {"toggles": {"watched": True}}},
            _creds(),
        )
        assert "SECRET" not in str(result)
        method, url, kw = _call(session)
        assert method == "PUT"
        assert url.endswith("/users/settings/plex")
        assert kw["json"] == {"scrobbler": {"toggles": {"watched": True}}}

    def test_plex_servers_and_sync(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"servers": [{"id": "abc", "name": "Home"}]}
                ),
                FakeResponse(200, json_body={"accounts": [], "libraries": []}),
                FakeResponse(202, json_body={"queued": True}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.list_plex_servers", {}, _creds())["servers"][0]["id"]
            == "abc"
        )
        adapter.execute("trakt.get_plex_server", {"server_id": "abc"}, _creds())
        adapter.execute(
            "trakt.sync_plex", {"server_id": "abc", "all_data": True}, _creds()
        )
        adapter.execute("trakt.disconnect_plex", {}, _creds())
        calls = session.request.call_args_list
        assert calls[1].args[1].endswith("/users/settings/plex/servers/abc")
        assert calls[2].kwargs["json"] == {"server_id": "abc", "all_data": True}
        assert calls[3].args[0] == "DELETE"
        assert calls[3].args[1].endswith("/users/settings/plex/connect")

    def test_streaming_services(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "netflix", "connected": True}]),
                FakeResponse(202, json_body={}),
                FakeResponse(204, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("trakt.list_streaming_connections", {}, _creds())["items"][
                0
            ]["id"]
            == "netflix"
        )
        adapter.execute(
            "trakt.refresh_streaming_service",
            {"service_id": "netflix", "all_data": True},
            _creds(),
        )
        adapter.execute(
            "trakt.disconnect_streaming_service", {"service_id": "netflix"}, _creds()
        )
        calls = session.request.call_args_list
        assert calls[1].args[1].endswith("/younify/users/refresh/netflix/all_data")
        assert calls[2].args[0] == "DELETE"
        assert calls[2].args[1].endswith("/younify/users/services/netflix")

    def test_team(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "Sean"}])])
        result = _adapter_with(session).execute("trakt.list_team_members", {}, _creds())
        assert result["items"][0]["name"] == "Sean"
        assert _call(session)[1].endswith("/team")


def test_every_write_capability_is_not_read():
    from capabilities import CAPABILITIES

    reads = ("trakt.get_", "trakt.list_", "trakt.search")
    for cap in CAPABILITIES:
        if not cap["capability_id"].startswith(reads):
            assert cap["effect"] != "read", cap["capability_id"]


class TestFiltersOnExistingReads:
    def test_recommendation_filters(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_recommendations",
            {
                "type": "shows",
                "watch_window": 30,
                "ignore_watchlisted": True,
                "parental_violence": "0-1",
                "extended": "full",
            },
            _creds(),
        )
        q = _call(session)[2]["params"]
        assert q["watch_window"] == "30"
        assert q["ignore_watchlisted"] == "true"
        assert q["parental_violence"] == "0-1"
        assert q["extended"] == "full"

    def test_watchlist_hide_and_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_watchlist",
            {"hide": "unreleased", "watchnow": "subscriptions"},
            _creds(),
        )
        q = _call(session)[2]["params"]
        assert q["hide"] == "unreleased"
        assert q["watchnow"] == "subscriptions"

    def test_watchlist_bad_hide(self):
        with pytest.raises(ExecutionError):
            _adapter_with(fake_session([])).execute(
                "trakt.list_watchlist", {"hide": "x"}, _creds()
            )

    def test_list_items_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_public_list_items",
            {"list_id": 42, "ignore_watched": True},
            _creds(),
        )
        assert _call(session)[2]["params"]["ignore_watched"] == "true"


class TestEndpointSpecificFilters:
    def test_history_by_item_drops_parental_filters(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
                FakeResponse(200, json_body=[], headers=_pagination_headers()),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "trakt.list_history",
            {"type": "movies", "id": "heat", "parental_nudity": "0-1"},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/users/me/history/movies/heat")
        assert "parental_nudity" not in kw["params"]
        adapter.execute(
            "trakt.list_history",
            {"type": "movies", "parental_nudity": "0-1"},
            _creds(),
        )
        assert _call(session)[2]["params"]["parental_nudity"] == "0-1"

    def test_hot_releases_type_and_no_ignore_filters(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "trakt.list_hot_releases",
            {
                "start_date": "2026-02-01",
                "type": "movie",
                "group": "day",
                "ignore_watched": True,
            },
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/calendars/releases/hot/2026-02-01/7")
        assert kw["params"] == {"group": "day", "type": "movie"}

    def test_hot_releases_bad_type(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_hot_releases",
                {"start_date": "2026-02-01", "type": "episode"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_popular_lists_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_popular_lists",
            {"genres": "drama", "theme": "halloween", "ignore_watched": True},
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/lists/trending")
        assert kw["params"] == {"page": "1", "limit": "10", "genres": "drama"}

    def test_smart_list_item_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers=_pagination_headers())]
        )
        _adapter_with(session).execute(
            "trakt.list_smart_list_items",
            {
                "list_id": "sci-fi",
                "people": "steven-spielberg",
                "people_operator": "and",
                "people_role": "directing",
                "released_within_days": 30,
                "studios": "pixar",
                "start_date": "2026-01-01",
                "ignore_collected": True,
                "theme": "halloween",
            },
            _creds(),
        )
        _, url, kw = _call(session)
        assert url.endswith("/smart-lists/sci-fi/items")
        assert kw["params"] == {
            "page": "1",
            "limit": "10",
            "released_within_days": "30",
            "studios": "pixar",
            "people": "steven-spielberg",
            "people_operator": "and",
            "people_role": "directing",
        }

    def test_smart_list_bad_people_role(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "trakt.list_smart_list_items",
                {"list_id": "sci-fi", "people_role": "acting"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_fetches_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"username": "u"})])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "trakt.get_me"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/users/me")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": "invalid"})])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "trakt.get_me" in by_id
        assert not by_id["trakt.get_me"].get("destructive")
