"""Tests for the YouTube adapter."""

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

from adapter import API_BASE, YouTubeAdapter


def _adapter_with(session) -> YouTubeAdapter:
    adapter = YouTubeAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _oauth_creds() -> dict:
    return {"access_token": "TOK"}


def _api_key_creds() -> dict:
    return {"api_key": "KEY123"}


class TestAuth:
    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.search", {"q": "cats"}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.nonexistent", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_oauth_sends_bearer_header(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute("youtube.search", {"q": "cats"}, _oauth_creds())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        params = session.request.call_args.kwargs["params"]
        assert "key" not in params

    def test_api_key_sends_query_param(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute("youtube.search", {"q": "cats"}, _api_key_creds())
        headers = session.request.call_args.kwargs["headers"]
        assert "Authorization" not in headers
        params = session.request.call_args.kwargs["params"]
        assert params["key"] == "KEY123"

    def test_oauth_preferred_over_api_key(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.search",
            {"q": "cats"},
            {"access_token": "TOK", "api_key": "KEY"},
        )
        headers = session.request.call_args.kwargs["headers"]
        params = session.request.call_args.kwargs["params"]
        assert headers["Authorization"] == "Bearer TOK"
        assert "key" not in params

    def test_api_key_rejected_for_mine_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.get_my_channel", {}, _api_key_creds())
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    @pytest.mark.parametrize("creds", [_oauth_creds(), _api_key_creds()])
    def test_verify_success_issues_one_request(self, creds):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        result = _adapter_with(session).verify(creds)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "youtube.list_video_categories"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/videoCategories"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad"}})]
        )
        result = _adapter_with(session).verify(_oauth_creds())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "youtube.list_video_categories"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.search", {"q": "x"}, _oauth_creds())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "missing"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.get_video", {"video_id": "abc"}, _oauth_creds())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.search", {"q": "x"}, _oauth_creds())
        assert exc.value.code == RATE_LIMITED


class TestSearch:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {"id": {"videoId": "v1"}, "snippet": {"title": "cat"}}
                        ],
                        "nextPageToken": "tok2",
                        "pageInfo": {"totalResults": 1, "resultsPerPage": 1},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.search",
            {
                "q": "cats",
                "type": ["video"],
                "order": "viewCount",
                "max_results": 10,
            },
            _oauth_creds(),
        )
        assert result["results"][0]["id"]["videoId"] == "v1"
        assert result["next_page_token"] == "tok2"
        params = session.request.call_args.kwargs["params"]
        assert params["q"] == "cats"
        assert params["type"] == "video"
        assert params["order"] == "viewCount"
        assert params["maxResults"] == "10"
        assert params["part"] == "snippet"


class TestVideos:
    def test_list_requires_ids_or_chart(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_videos", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list_by_ids(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "v1"}, {"id": "v2"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_videos",
            {"video_ids": ["v1", "v2"]},
            _oauth_creds(),
        )
        assert len(result["videos"]) == 2
        params = session.request.call_args.kwargs["params"]
        assert params["id"] == "v1,v2"

    def test_list_by_chart(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "v1"}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_videos",
            {"chart": "mostPopular", "region_code": "US", "video_category_id": "10"},
            _api_key_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["chart"] == "mostPopular"
        assert params["regionCode"] == "US"
        assert params["videoCategoryId"] == "10"
        assert params["key"] == "KEY123"

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "v1", "snippet": {"title": "hi"}}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.get_video", {"video_id": "v1"}, _api_key_creds()
        )
        assert result["video"]["id"] == "v1"

    def test_get_empty(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.get_video", {"video_id": "missing"}, _api_key_creds()
        )
        assert result["video"] is None


class TestChannels:
    def test_requires_selector(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_channels", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_ids(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "c1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_channels",
            {"channel_ids": ["c1", "c2"]},
            _api_key_creds(),
        )
        assert result["channels"][0]["id"] == "c1"
        params = session.request.call_args.kwargs["params"]
        assert params["id"] == "c1,c2"

    def test_by_handle(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "c1"}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_channels",
            {"for_handle": "@example"},
            _api_key_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["forHandle"] == "@example"

    def test_mine_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_channels", {"mine": True}, _api_key_creds())
        assert exc.value.code == BAD_REQUEST

    def test_mine_with_oauth(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "me"}]})])
        adapter = _adapter_with(session)
        adapter.execute("youtube.list_channels", {"mine": True}, _oauth_creds())
        params = session.request.call_args.kwargs["params"]
        assert params["mine"] == "true"

    def test_get_my_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "me", "snippet": {"title": "Me"}}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.get_my_channel", {}, _oauth_creds())
        assert result["channel"]["id"] == "me"
        params = session.request.call_args.kwargs["params"]
        assert params["mine"] == "true"


class TestPlaylists:
    def test_requires_selector(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_playlists", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_channel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "pl1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_playlists",
            {"channel_id": "c1"},
            _api_key_creds(),
        )
        assert result["playlists"][0]["id"] == "pl1"
        params = session.request.call_args.kwargs["params"]
        assert params["channelId"] == "c1"


class TestPlaylistItems:
    def test_requires_playlist_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_playlist_items", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "pi1"}],
                        "nextPageToken": "next",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_playlist_items",
            {"playlist_id": "PL1", "max_results": 5},
            _api_key_creds(),
        )
        assert result["playlist_items"][0]["id"] == "pi1"
        assert result["next_page_token"] == "next"
        params = session.request.call_args.kwargs["params"]
        assert params["playlistId"] == "PL1"
        assert params["maxResults"] == "5"


class TestSubscriptions:
    def test_requires_selector(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_subscriptions", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_mine_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_subscriptions", {"mine": True}, _api_key_creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_mine_with_oauth(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "s1"}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_subscriptions",
            {"mine": True, "order": "alphabetical"},
            _oauth_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["mine"] == "true"
        assert params["order"] == "alphabetical"

    def test_by_channel(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_subscriptions",
            {"channel_id": "c1"},
            _api_key_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["channelId"] == "c1"


class TestCommentThreads:
    def test_requires_video_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_comment_threads", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "ct1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_comment_threads",
            {"video_id": "v1", "order": "relevance", "text_format": "plainText"},
            _api_key_creds(),
        )
        assert result["comment_threads"][0]["id"] == "ct1"
        params = session.request.call_args.kwargs["params"]
        assert params["videoId"] == "v1"
        assert params["order"] == "relevance"
        assert params["textFormat"] == "plainText"


class TestMyUploads:
    def test_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_my_uploads", {}, _api_key_creds())
        assert exc.value.code == BAD_REQUEST

    def test_two_step_flow(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "me",
                                "contentDetails": {
                                    "relatedPlaylists": {"uploads": "UU_uploads"}
                                },
                            }
                        ]
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "pi1", "snippet": {"title": "upload"}}],
                        "nextPageToken": "tok",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_my_uploads", {}, _oauth_creds())
        assert result["uploads_playlist_id"] == "UU_uploads"
        assert result["playlist_items"][0]["id"] == "pi1"
        assert result["next_page_token"] == "tok"
        assert session.request.call_count == 2
        second_call_params = session.request.call_args_list[1].kwargs["params"]
        assert second_call_params["playlistId"] == "UU_uploads"

    def test_no_channel(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_my_uploads", {}, _oauth_creds())
        assert result["uploads_playlist_id"] is None
        assert result["playlist_items"] == []


class TestListComments:
    def test_requires_parent_or_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_comments", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_parent(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "c1"}],
                        "nextPageToken": "T",
                        "pageInfo": {"totalResults": 1},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_comments",
            {"parent_id": "p1", "text_format": "plainText", "max_results": 50},
            _oauth_creds(),
        )
        assert result["comments"][0]["id"] == "c1"
        assert result["next_page_token"] == "T"
        params = session.request.call_args.kwargs["params"]
        assert params["parentId"] == "p1"
        assert params["maxResults"] == "50"
        assert params["textFormat"] == "plainText"

    def test_by_ids(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "c2"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_comments", {"comment_ids": ["c2", "c3"]}, _api_key_creds()
        )
        assert result["comments"][0]["id"] == "c2"
        params = session.request.call_args.kwargs["params"]
        assert params["id"] == "c2,c3"


class TestListChannelSections:
    def test_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_channel_sections", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_mine_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_channel_sections", {"mine": True}, _api_key_creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_by_channel(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "s1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_channel_sections", {"channel_id": "UC123"}, _oauth_creds()
        )
        assert result["sections"][0]["id"] == "s1"
        params = session.request.call_args.kwargs["params"]
        assert params["channelId"] == "UC123"

    def test_mine(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "s2"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_channel_sections", {"mine": True}, _oauth_creds()
        )
        assert result["sections"][0]["id"] == "s2"
        params = session.request.call_args.kwargs["params"]
        assert params["mine"] == "true"


class TestListCaptions:
    def test_requires_video_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_captions", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_captions", {"video_id": "v1"}, _api_key_creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "cap1", "snippet": {"language": "en"}}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_captions", {"video_id": "v1"}, _oauth_creds()
        )
        assert result["captions"][0]["id"] == "cap1"
        params = session.request.call_args.kwargs["params"]
        assert params["videoId"] == "v1"


class TestListVideoCategories:
    def test_default_region(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"items": [{"id": "10", "snippet": {"title": "Music"}}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_video_categories", {}, _api_key_creds())
        assert result["categories"][0]["id"] == "10"
        params = session.request.call_args.kwargs["params"]
        assert params["regionCode"] == "US"
        assert params["part"] == "snippet"

    def test_by_ids(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "10"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_video_categories",
            {"category_ids": ["10", "20"]},
            _api_key_creds(),
        )
        assert result["categories"][0]["id"] == "10"
        params = session.request.call_args.kwargs["params"]
        assert params["id"] == "10,20"
        assert "regionCode" not in params


class TestListActivities:
    def test_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_activities", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_mine_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_activities", {"mine": True}, _api_key_creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "a1", "snippet": {"type": "upload"}}],
                        "nextPageToken": "P",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_activities",
            {
                "channel_id": "UC123",
                "published_after": "2024-01-01T00:00:00Z",
                "region_code": "US",
            },
            _api_key_creds(),
        )
        assert result["activities"][0]["id"] == "a1"
        assert result["next_page_token"] == "P"
        params = session.request.call_args.kwargs["params"]
        assert params["channelId"] == "UC123"
        assert params["publishedAfter"] == "2024-01-01T00:00:00Z"
        assert params["regionCode"] == "US"


def _call(session, index: int = -1):
    call = session.request.call_args_list[index]
    return call.args[0], call.args[1], call.kwargs


class TestSearchFilters:
    def test_extra_filters(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.search",
            {
                "q": "live",
                "type": ["video"],
                "event_type": "live",
                "video_caption": "closedCaption",
                "location": "37.4,-122.0",
                "location_radius": "10km",
                "topic_id": "/m/04rlf",
            },
            _api_key_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["eventType"] == "live"
        assert params["videoCaption"] == "closedCaption"
        assert params["location"] == "37.4,-122.0"
        assert params["locationRadius"] == "10km"
        assert params["topicId"] == "/m/04rlf"
        assert "forMine" not in params

    def test_for_mine_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.search",
                {"for_mine": True, "type": ["video"]},
                _api_key_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_for_mine(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.search", {"for_mine": True, "type": ["video"]}, _oauth_creds()
        )
        assert session.request.call_args.kwargs["params"]["forMine"] == "true"


class TestVideosMyRating:
    def test_my_rating_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_videos", {"my_rating": "like"}, _api_key_creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_my_rating(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "v1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_videos", {"my_rating": "like"}, _oauth_creds()
        )
        assert result["videos"][0]["id"] == "v1"
        params = session.request.call_args.kwargs["params"]
        assert params["myRating"] == "like"
        assert "id" not in params and "chart" not in params


class TestSubscriptionSelectors:
    def test_my_subscribers(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_subscriptions",
            {"my_subscribers": True, "for_channel_ids": ["UC1", "UC2"]},
            _oauth_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["mySubscribers"] == "true"
        assert params["forChannelId"] == "UC1,UC2"

    def test_my_recent_subscribers_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_subscriptions",
                {"my_recent_subscribers": True},
                _api_key_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_by_ids(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_subscriptions",
            {"subscription_ids": ["s1", "s2"]},
            _api_key_creds(),
        )
        assert session.request.call_args.kwargs["params"]["id"] == "s1,s2"


class TestWritesRequireOAuth:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("youtube.update_video", {"video_id": "v1", "title": "t"}),
            ("youtube.rate_video", {"video_id": "v1", "rating": "like"}),
            ("youtube.delete_video", {"video_id": "v1"}),
            ("youtube.create_playlist", {"title": "t"}),
            ("youtube.subscribe", {"channel_id": "UC1"}),
            ("youtube.create_comment_thread", {"video_id": "v1", "text": "hi"}),
            ("youtube.update_channel", {"description": "d"}),
            ("youtube.download_caption", {"caption_id": "cap1"}),
        ],
    )
    def test_api_key_rejected(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _api_key_creds())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestUpdateVideo:
    def test_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.update_video", {"video_id": "v1"}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_read_modify_write(self):
        current = {
            "id": "v1",
            "snippet": {
                "title": "Old",
                "description": "Keep me",
                "tags": ["a"],
                "categoryId": "22",
                "channelId": "UC1",
                "thumbnails": {},
            },
        }
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": [current]}),
                FakeResponse(200, json_body={"id": "v1", "snippet": {"title": "New"}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.update_video", {"video_id": "v1", "title": "New"}, _oauth_creds()
        )
        assert result["video"]["snippet"]["title"] == "New"
        method, url, kwargs = _call(session, 0)
        assert method == "GET" and url == f"{API_BASE}/videos"
        assert kwargs["params"]["part"] == "snippet"
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/videos"
        assert kwargs["params"]["part"] == "snippet"
        body = kwargs["json"]
        assert body["id"] == "v1"
        assert body["snippet"] == {
            "title": "New",
            "description": "Keep me",
            "tags": ["a"],
            "categoryId": "22",
        }
        assert "status" not in body

    def test_status_change(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "v1",
                                "status": {
                                    "privacyStatus": "public",
                                    "embeddable": True,
                                    "uploadStatus": "processed",
                                },
                            }
                        ]
                    },
                ),
                FakeResponse(200, json_body={"id": "v1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_video",
            {"video_id": "v1", "privacy_status": "private"},
            _oauth_creds(),
        )
        _, _, kwargs = _call(session, 1)
        assert kwargs["params"]["part"] == "status"
        assert kwargs["json"]["status"] == {
            "privacyStatus": "private",
            "embeddable": True,
        }

    def test_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.update_video", {"video_id": "v1", "title": "x"}, _oauth_creds()
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1


class TestVideoActions:
    def test_rate(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.rate_video", {"video_id": "v1", "rating": "like"}, _oauth_creds()
        )
        assert result == {"ok": True, "video_id": "v1", "rating": "like"}
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/videos/rate"
        assert kwargs["params"] == {"id": "v1", "rating": "like"}

    def test_get_ratings(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"videoId": "v1", "rating": "like"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.get_video_ratings", {"video_ids": ["v1", "v2"]}, _oauth_creds()
        )
        assert result["ratings"][0]["rating"] == "like"
        method, url, kwargs = _call(session)
        assert method == "GET" and url == f"{API_BASE}/videos/getRating"
        assert kwargs["params"]["id"] == "v1,v2"

    def test_report_abuse(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.report_video_abuse",
            {"video_id": "v1", "reason_id": "S", "comments": "spam link"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/videos/reportAbuse"
        assert kwargs["json"] == {
            "videoId": "v1",
            "reasonId": "S",
            "comments": "spam link",
        }

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.delete_video", {"video_id": "v1"}, _oauth_creds()
        )
        assert result == {"ok": True, "id": "v1"}
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/videos"
        assert kwargs["params"]["id"] == "v1"

    def test_abuse_reasons(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "S", "snippet": {}}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_video_abuse_report_reasons", {"hl": "fr"}, _api_key_creds()
        )
        assert result["reasons"][0]["id"] == "S"
        method, url, kwargs = _call(session)
        assert url == f"{API_BASE}/videoAbuseReportReasons"
        assert kwargs["params"]["hl"] == "fr"
        assert kwargs["params"]["part"] == "id,snippet"

    def test_batch_stats(self):
        summary = {
            "requestedVideoCount": 2,
            "succeededVideoCount": 1,
            "failedVideoCount": 1,
            "failedVideoIds": ["v2"],
        }
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "v1", "statistics": {}}],
                        "summary": summary,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.batch_get_video_stats", {"video_ids": ["v1", "v2"]}, _oauth_creds()
        )
        assert result["stats"][0]["id"] == "v1"
        assert result["summary"]["failedVideoIds"] == ["v2"]
        method, url, kwargs = _call(session)
        assert method == "GET" and url == f"{API_BASE}/videos:batchGetStats"
        assert kwargs["params"]["id"] == "v1,v2"
        assert kwargs["params"]["part"] == "statistics"

    def test_batch_stats_cap(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.batch_get_video_stats",
                {"video_ids": [f"v{i}" for i in range(51)]},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_trainability(self):
        session = fake_session(
            [FakeResponse(200, json_body={"videoId": "v1", "permitted": ["all"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.get_video_trainability", {"video_id": "v1"}, _api_key_creds()
        )
        assert result["trainability"]["permitted"] == ["all"]
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/videoTrainability"
        assert kwargs["params"]["id"] == "v1"


class TestPlaylistWrites:
    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "PL1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.create_playlist",
            {"title": "Mix", "description": "d", "privacy_status": "unlisted"},
            _oauth_creds(),
        )
        assert result["playlist"]["id"] == "PL1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/playlists"
        assert kwargs["params"]["part"] == "snippet,status"
        assert kwargs["json"] == {
            "snippet": {"title": "Mix", "description": "d"},
            "status": {"privacyStatus": "unlisted"},
        }

    def test_create_requires_title(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.create_playlist", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_update_keeps_existing_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "PL1",
                                "snippet": {"title": "Old", "description": "keep"},
                                "status": {"privacyStatus": "public"},
                            }
                        ]
                    },
                ),
                FakeResponse(200, json_body={"id": "PL1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_playlist",
            {"playlist_id": "PL1", "title": "New"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/playlists"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["json"] == {
            "id": "PL1",
            "snippet": {"title": "New", "description": "keep"},
        }

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_playlist", {"playlist_id": "PL1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/playlists"
        assert kwargs["params"]["id"] == "PL1"

    def test_add_item(self):
        session = fake_session([FakeResponse(200, json_body={"id": "PI1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.add_playlist_item",
            {"playlist_id": "PL1", "video_id": "v1", "position": 0, "note": "n"},
            _oauth_creds(),
        )
        assert result["playlist_item"]["id"] == "PI1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/playlistItems"
        assert kwargs["params"]["part"] == "snippet,contentDetails"
        assert kwargs["json"] == {
            "snippet": {
                "playlistId": "PL1",
                "resourceId": {"kind": "youtube#video", "videoId": "v1"},
                "position": 0,
            },
            "contentDetails": {"note": "n"},
        }

    def test_update_item_position(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "PI1",
                                "snippet": {
                                    "playlistId": "PL1",
                                    "resourceId": {
                                        "kind": "youtube#video",
                                        "videoId": "v1",
                                    },
                                    "position": 4,
                                    "title": "x",
                                },
                            }
                        ]
                    },
                ),
                FakeResponse(200, json_body={"id": "PI1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_playlist_item",
            {"playlist_item_id": "PI1", "position": 1},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/playlistItems"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["json"] == {
            "id": "PI1",
            "snippet": {
                "playlistId": "PL1",
                "resourceId": {"kind": "youtube#video", "videoId": "v1"},
                "position": 1,
            },
        }

    def test_update_item_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.update_playlist_item",
                {"playlist_item_id": "PI1"},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_item(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_playlist_item", {"playlist_item_id": "PI1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/playlistItems"
        assert kwargs["params"]["id"] == "PI1"

    def test_list_images(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "img1"}], "nextPageToken": "N"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_playlist_images", {"playlist_id": "PL1"}, _oauth_creds()
        )
        assert result["playlist_images"][0]["id"] == "img1"
        assert result["next_page_token"] == "N"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/playlistImages"
        assert kwargs["params"]["parent"] == "PL1"

    def test_list_images_requires_oauth(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_playlist_images", {"playlist_id": "PL1"}, _api_key_creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_delete_image(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_playlist_image",
            {"playlist_image_id": "img1"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/playlistImages"
        assert kwargs["params"]["id"] == "img1"


class TestSubscriptionWrites:
    def test_subscribe(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sub1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.subscribe", {"channel_id": "UC1"}, _oauth_creds()
        )
        assert result["subscription"]["id"] == "sub1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/subscriptions"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["json"] == {
            "snippet": {"resourceId": {"kind": "youtube#channel", "channelId": "UC1"}}
        }

    def test_unsubscribe(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.unsubscribe", {"subscription_id": "sub1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/subscriptions"
        assert kwargs["params"]["id"] == "sub1"


class TestCommentWrites:
    def test_create_thread(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ct1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.create_comment_thread",
            {"video_id": "v1", "text": "Nice"},
            _oauth_creds(),
        )
        assert result["comment_thread"]["id"] == "ct1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/commentThreads"
        assert kwargs["json"] == {
            "snippet": {
                "videoId": "v1",
                "topLevelComment": {"snippet": {"textOriginal": "Nice"}},
            }
        }

    def test_reply(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.reply_to_comment",
            {"parent_id": "c1", "text": "Thanks"},
            _oauth_creds(),
        )
        assert result["comment"]["id"] == "c2"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/comments"
        assert kwargs["json"] == {
            "snippet": {"parentId": "c1", "textOriginal": "Thanks"}
        }

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_comment",
            {"comment_id": "c1", "text": "Edited"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT" and url == f"{API_BASE}/comments"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["json"] == {"id": "c1", "snippet": {"textOriginal": "Edited"}}

    def test_moderate(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.set_comment_moderation_status",
            {
                "comment_ids": ["c1", "c2"],
                "moderation_status": "rejected",
                "ban_author": True,
            },
            _oauth_creds(),
        )
        assert result["comment_ids"] == ["c1", "c2"]
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/comments/setModerationStatus"
        assert kwargs["params"] == {
            "id": "c1,c2",
            "moderationStatus": "rejected",
            "banAuthor": "true",
        }

    def test_ban_requires_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.set_comment_moderation_status",
                {
                    "comment_ids": ["c1"],
                    "moderation_status": "published",
                    "ban_author": True,
                },
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute("youtube.delete_comment", {"comment_id": "c1"}, _oauth_creds())
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/comments"
        assert kwargs["params"]["id"] == "c1"


class TestChannelWrites:
    def test_update_channel_merges_branding(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "UC1",
                                "brandingSettings": {
                                    "channel": {"title": "Me", "keywords": "old"},
                                    "image": {"bannerExternalUrl": "https://x"},
                                },
                            }
                        ]
                    },
                ),
                FakeResponse(200, json_body={"id": "UC1"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.update_channel",
            {"description": "Hello", "country": "DK"},
            _oauth_creds(),
        )
        assert result["channel"]["id"] == "UC1"
        _, _, kwargs = _call(session, 0)
        assert kwargs["params"]["mine"] == "true"
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/channels"
        assert kwargs["params"]["part"] == "brandingSettings"
        assert kwargs["json"] == {
            "id": "UC1",
            "brandingSettings": {
                "channel": {
                    "title": "Me",
                    "keywords": "old",
                    "description": "Hello",
                    "country": "DK",
                },
                "image": {"bannerExternalUrl": "https://x"},
            },
        }

    def test_update_channel_no_channel(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.update_channel", {"keywords": "k"}, _oauth_creds())
        assert exc.value.code == NOT_FOUND

    def test_create_section(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sec1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.create_channel_section",
            {"type": "singlePlaylist", "position": 0, "playlist_ids": ["PL1"]},
            _oauth_creds(),
        )
        assert result["section"]["id"] == "sec1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/channelSections"
        assert kwargs["params"]["part"] == "snippet,contentDetails"
        assert kwargs["json"] == {
            "snippet": {"type": "singlePlaylist", "position": 0},
            "contentDetails": {"playlists": ["PL1"]},
        }

    def test_update_section(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "id": "sec1",
                                "snippet": {
                                    "type": "multiplePlaylists",
                                    "title": "Old",
                                    "position": 2,
                                    "channelId": "UC1",
                                },
                                "contentDetails": {"playlists": ["PL1"]},
                            }
                        ]
                    },
                ),
                FakeResponse(200, json_body={"id": "sec1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_channel_section",
            {"section_id": "sec1", "title": "New"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/channelSections"
        assert kwargs["json"] == {
            "id": "sec1",
            "snippet": {"type": "multiplePlaylists", "title": "New", "position": 2},
            "contentDetails": {"playlists": ["PL1"]},
        }

    def test_delete_section(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_channel_section", {"section_id": "sec1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/channelSections"
        assert kwargs["params"]["id"] == "sec1"

    def test_unset_watermark(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.unset_watermark", {"channel_id": "UC1"}, _oauth_creds()
        )
        assert result["ok"] is True
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/watermarks/unset"
        assert kwargs["params"]["channelId"] == "UC1"


class TestI18n:
    def test_languages(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"snippet": {"hl": "en"}}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_i18n_languages", {"hl": "de"}, _api_key_creds()
        )
        assert result["languages"][0]["snippet"]["hl"] == "en"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/i18nLanguages"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["params"]["hl"] == "de"

    def test_regions(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"snippet": {"gl": "DK"}}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_i18n_regions", {}, _api_key_creds())
        assert result["regions"][0]["snippet"]["gl"] == "DK"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/i18nRegions"
        assert "hl" not in kwargs["params"]


class TestCaptionWrites:
    def test_download(self):
        session = fake_session([FakeResponse(200, text="1\n00:00:00,000 --> hi\n")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.download_caption",
            {"caption_id": "cap1", "format": "srt", "translate_to": "fr"},
            _oauth_creds(),
        )
        assert result["content"].startswith("1\n")
        assert result["format"] == "srt"
        method, url, kwargs = _call(session)
        assert method == "GET" and url == f"{API_BASE}/captions/cap1"
        assert kwargs["params"] == {"tfmt": "srt", "tlang": "fr"}

    def test_download_rejects_path_injection(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.download_caption",
                {"caption_id": "../channels?x=1"},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize("caption_id", ["..", ".", "abc\n"])
    def test_download_rejects_dot_segment(self, caption_id):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.download_caption", {"caption_id": caption_id}, _oauth_creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_update_draft(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cap1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.update_caption",
            {"caption_id": "cap1", "is_draft": False},
            _oauth_creds(),
        )
        assert result["caption"]["id"] == "cap1"
        method, url, kwargs = _call(session)
        assert method == "PUT" and url == f"{API_BASE}/captions"
        assert kwargs["json"] == {"id": "cap1", "snippet": {"isDraft": False}}

    def test_update_requires_is_draft(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.update_caption", {"caption_id": "cap1"}, _oauth_creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_caption", {"caption_id": "cap1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/captions"
        assert kwargs["params"]["id"] == "cap1"


class TestLiveBroadcasts:
    def test_list_defaults_to_mine(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "b1"}], "nextPageToken": "N"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_live_broadcasts", {}, _oauth_creds())
        assert result["broadcasts"][0]["id"] == "b1"
        assert result["next_page_token"] == "N"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/liveBroadcasts"
        assert kwargs["params"]["mine"] == "true"

    def test_list_by_status(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_live_broadcasts",
            {"broadcast_status": "upcoming", "broadcast_type": "event"},
            _oauth_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["broadcastStatus"] == "upcoming"
        assert params["broadcastType"] == "event"
        assert "mine" not in params

    def test_list_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_live_broadcasts", {}, _api_key_creds())
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "b1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.create_live_broadcast",
            {
                "title": "Launch",
                "scheduled_start_time": "2026-11-01T18:00:00Z",
                "privacy_status": "unlisted",
                "enable_auto_start": True,
                "enable_monitor_stream": False,
            },
            _oauth_creds(),
        )
        assert result["broadcast"]["id"] == "b1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveBroadcasts"
        assert kwargs["params"]["part"] == "snippet,status,contentDetails"
        assert kwargs["json"] == {
            "snippet": {
                "title": "Launch",
                "scheduledStartTime": "2026-11-01T18:00:00Z",
            },
            "status": {"privacyStatus": "unlisted"},
            "contentDetails": {
                "enableAutoStart": True,
                "monitorStream": {"enableMonitorStream": False},
            },
        }

    def test_create_requires_privacy(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.create_live_broadcast",
                {"title": "t", "scheduled_start_time": "2026-11-01T18:00:00Z"},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_merges(self):
        current = {
            "id": "b1",
            "snippet": {
                "title": "Old",
                "scheduledStartTime": "2026-11-01T18:00:00Z",
                "liveChatId": "chat",
            },
            "status": {"privacyStatus": "private", "lifeCycleStatus": "ready"},
            "contentDetails": {
                "enableDvr": True,
                "boundStreamId": "s1",
                "monitorStream": {
                    "enableMonitorStream": True,
                    "broadcastStreamDelayMs": 0,
                    "embedHtml": "<iframe>",
                },
            },
        }
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": [current]}),
                FakeResponse(200, json_body={"id": "b1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_live_broadcast",
            {"broadcast_id": "b1", "title": "New", "enable_embed": False},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/liveBroadcasts"
        assert kwargs["params"]["part"] == "snippet,contentDetails"
        assert kwargs["json"] == {
            "id": "b1",
            "snippet": {"title": "New", "scheduledStartTime": "2026-11-01T18:00:00Z"},
            "contentDetails": {
                "enableDvr": True,
                "enableEmbed": False,
                "monitorStream": {
                    "enableMonitorStream": True,
                    "broadcastStreamDelayMs": 0,
                },
            },
        }

    def test_update_keeps_other_content_settings(self):
        availability = {"availabilityType": "regionRestricted"}
        current = {
            "id": "b1",
            "snippet": {"title": "Old"},
            "contentDetails": {
                "enableDvr": True,
                "enableClosedCaptions": True,
                "projection": "360",
                "enableLowLatency": True,
                "startWithSlate": False,
                "availabilityConfig": availability,
                "boundStreamId": "s1",
                "boundStreamLastUpdateTimeMs": "2026-11-01T18:00:00Z",
                "monitorStream": {"enableMonitorStream": False},
            },
        }
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": [current]}),
                FakeResponse(200, json_body={"id": "b1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.update_live_broadcast",
            {"broadcast_id": "b1", "enable_dvr": False},
            _oauth_creds(),
        )
        content = _call(session, 1)[2]["json"]["contentDetails"]
        assert content == {
            "enableDvr": False,
            "enableClosedCaptions": True,
            "projection": "360",
            "enableLowLatency": True,
            "startWithSlate": False,
            "availabilityConfig": availability,
            "monitorStream": {"enableMonitorStream": False},
        }

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_live_broadcast", {"broadcast_id": "b1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/liveBroadcasts"
        assert kwargs["params"]["id"] == "b1"

    def test_bind(self):
        session = fake_session([FakeResponse(200, json_body={"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.bind_live_broadcast",
            {"broadcast_id": "b1", "stream_id": "s1"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveBroadcasts/bind"
        assert kwargs["params"]["id"] == "b1"
        assert kwargs["params"]["streamId"] == "s1"

    def test_unbind(self):
        session = fake_session([FakeResponse(200, json_body={"id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.bind_live_broadcast", {"broadcast_id": "b1"}, _oauth_creds()
        )
        assert "streamId" not in session.request.call_args.kwargs["params"]

    def test_transition(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "b1", "status": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.transition_live_broadcast",
            {"broadcast_id": "b1", "status": "live"},
            _oauth_creds(),
        )
        assert result["broadcast"]["id"] == "b1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveBroadcasts/transition"
        assert kwargs["params"]["broadcastStatus"] == "live"

    def test_cuepoint(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cue1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.insert_live_cuepoint",
            {"broadcast_id": "b1", "duration_secs": 60, "walltime_ms": 1700000000000},
            _oauth_creds(),
        )
        assert result["cuepoint"]["id"] == "cue1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveBroadcasts/cuepoint"
        assert kwargs["params"]["id"] == "b1"
        assert kwargs["json"] == {
            "cueType": "cueTypeAd",
            "durationSecs": 60,
            "walltimeMs": "1700000000000",
        }

    def test_cuepoint_rejects_both_times(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.insert_live_cuepoint",
                {"broadcast_id": "b1", "walltime_ms": 1, "insertion_offset_time_ms": 1},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST


def _stream_body(stream_id: str = "s1") -> dict:
    return {
        "id": stream_id,
        "snippet": {"title": "Main"},
        "cdn": {
            "ingestionType": "rtmp",
            "resolution": "variable",
            "frameRate": "variable",
            "ingestionInfo": {
                "streamName": "abcd-efgh-ijkl-mnop",
                "ingestionAddress": "rtmp://a.rtmp.youtube.com/live2",
            },
        },
        "contentDetails": {
            "isReusable": True,
            "closedCaptionsIngestionUrl": "http://upload.youtube.com/closedcaption?cid=SECRET",
        },
    }


class TestLiveStreams:
    def test_list_masks_stream_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [_stream_body()]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("youtube.list_live_streams", {}, _oauth_creds())
        stream = result["streams"][0]
        info = stream["cdn"]["ingestionInfo"]
        assert info["streamName"] == "***mnop"
        assert info["ingestionAddress"] == "rtmp://a.rtmp.youtube.com/live2"
        assert "closedCaptionsIngestionUrl" not in stream["contentDetails"]
        assert stream["contentDetails"]["isReusable"] is True
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/liveStreams"
        assert kwargs["params"]["mine"] == "true"

    def test_create_masks_stream_key(self):
        session = fake_session([FakeResponse(200, json_body=_stream_body())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.create_live_stream",
            {"title": "Main", "resolution": "1080p", "frame_rate": "60fps"},
            _oauth_creds(),
        )
        assert result["stream"]["cdn"]["ingestionInfo"]["streamName"] == "***mnop"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveStreams"
        assert kwargs["params"]["part"] == "snippet,cdn"
        assert kwargs["json"] == {
            "snippet": {"title": "Main"},
            "cdn": {
                "ingestionType": "rtmp",
                "resolution": "1080p",
                "frameRate": "60fps",
            },
        }

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": [_stream_body()]}),
                FakeResponse(200, json_body=_stream_body()),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.update_live_stream",
            {"stream_id": "s1", "title": "Backup"},
            _oauth_creds(),
        )
        assert result["stream"]["cdn"]["ingestionInfo"]["streamName"] == "***mnop"
        method, url, kwargs = _call(session, 1)
        assert method == "PUT" and url == f"{API_BASE}/liveStreams"
        assert kwargs["json"] == {
            "id": "s1",
            "snippet": {"title": "Backup"},
            "cdn": {
                "ingestionType": "rtmp",
                "resolution": "variable",
                "frameRate": "variable",
            },
        }

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_live_stream", {"stream_id": "s1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/liveStreams"
        assert kwargs["params"]["id"] == "s1"


class TestLiveChat:
    def test_list_messages(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [{"id": "m1"}],
                        "nextPageToken": "N",
                        "pollingIntervalMillis": 3000,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_live_chat_messages",
            {"live_chat_id": "chat1", "max_results": 50},
            _oauth_creds(),
        )
        assert result["messages"][0]["id"] == "m1"
        assert result["polling_interval_millis"] == 3000
        assert result["next_page_token"] == "N"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/liveChat/messages"
        assert kwargs["params"]["liveChatId"] == "chat1"
        assert kwargs["params"]["maxResults"] == "200"

    def test_send_message(self):
        session = fake_session([FakeResponse(200, json_body={"id": "m2"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.send_live_chat_message",
            {"live_chat_id": "chat1", "text": "hello"},
            _oauth_creds(),
        )
        assert result["message"]["id"] == "m2"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveChat/messages"
        assert kwargs["json"] == {
            "snippet": {
                "liveChatId": "chat1",
                "type": "textMessageEvent",
                "textMessageDetails": {"messageText": "hello"},
            }
        }

    def test_create_poll(self):
        session = fake_session([FakeResponse(200, json_body={"id": "poll1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.create_live_chat_poll",
            {"live_chat_id": "chat1", "question": "Next?", "options": ["A", "B"]},
            _oauth_creds(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["snippet"]["type"] == "pollEvent"
        assert body["snippet"]["pollDetails"]["metadata"] == {
            "questionText": "Next?",
            "options": [{"optionText": "A"}, {"optionText": "B"}],
        }

    def test_create_poll_option_count(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.create_live_chat_poll",
                {"live_chat_id": "chat1", "question": "Q", "options": ["A"]},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_close_poll(self):
        session = fake_session([FakeResponse(200, json_body={"id": "poll1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.close_live_chat_poll", {"poll_id": "poll1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveChat/messages/transition"
        assert kwargs["params"]["id"] == "poll1"
        assert kwargs["params"]["status"] == "closed"

    def test_delete_message(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.delete_live_chat_message", {"message_id": "m1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/liveChat/messages"
        assert kwargs["params"]["id"] == "m1"

    def test_moderators(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"items": [{"id": "mod1"}]}),
                FakeResponse(200, json_body={"id": "mod2"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "youtube.list_live_chat_moderators",
            {"live_chat_id": "chat1"},
            _oauth_creds(),
        )
        assert listed["moderators"][0]["id"] == "mod1"
        _, url, kwargs = _call(session, 0)
        assert url == f"{API_BASE}/liveChat/moderators"
        assert kwargs["params"]["liveChatId"] == "chat1"
        added = adapter.execute(
            "youtube.add_live_chat_moderator",
            {"live_chat_id": "chat1", "channel_id": "UC9"},
            _oauth_creds(),
        )
        assert added["moderator"]["id"] == "mod2"
        method, _, kwargs = _call(session, 1)
        assert method == "POST"
        assert kwargs["json"] == {
            "snippet": {"liveChatId": "chat1", "moderatorDetails": {"channelId": "UC9"}}
        }
        adapter.execute(
            "youtube.remove_live_chat_moderator",
            {"moderator_id": "mod2"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session, 2)
        assert method == "DELETE" and url == f"{API_BASE}/liveChat/moderators"
        assert kwargs["params"]["id"] == "mod2"

    def test_temporary_ban(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ban1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.ban_live_chat_user",
            {
                "live_chat_id": "chat1",
                "channel_id": "UC9",
                "type": "temporary",
                "ban_duration_seconds": 300,
            },
            _oauth_creds(),
        )
        assert result["ban"]["id"] == "ban1"
        method, url, kwargs = _call(session)
        assert method == "POST" and url == f"{API_BASE}/liveChat/bans"
        assert kwargs["json"] == {
            "snippet": {
                "liveChatId": "chat1",
                "type": "temporary",
                "bannedUserDetails": {"channelId": "UC9"},
                "banDurationSeconds": "300",
            }
        }

    def test_temporary_ban_requires_duration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.ban_live_chat_user",
                {"live_chat_id": "chat1", "channel_id": "UC9", "type": "temporary"},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_unban(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.unban_live_chat_user", {"ban_id": "ban1"}, _oauth_creds()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE" and url == f"{API_BASE}/liveChat/bans"
        assert kwargs["params"]["id"] == "ban1"

    def test_super_chat_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "sc1"}], "nextPageToken": "N"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_super_chat_events", {"hl": "en"}, _oauth_creds()
        )
        assert result["super_chat_events"][0]["id"] == "sc1"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/superChatEvents"
        assert kwargs["params"]["part"] == "snippet"
        assert kwargs["params"]["hl"] == "en"


class TestCaptionUpload:
    def test_upload_multipart(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cap9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.upload_caption",
            {
                "video_id": "v1",
                "language": "en",
                "name": "English",
                "content": "WEBVTT\n\n00:00.000 --> 00:01.000\nHi\n",
            },
            _oauth_creds(),
        )
        assert result["caption"]["id"] == "cap9"
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == "https://www.googleapis.com/upload/youtube/v3/captions"
        assert kwargs["params"]["uploadType"] == "multipart"
        assert kwargs["params"]["part"] == "snippet"
        content_type = kwargs["headers"]["Content-Type"]
        assert content_type.startswith("multipart/related; boundary=")
        boundary = content_type.split("boundary=")[1]
        body = kwargs["data"].decode("utf-8")
        assert body.startswith(f"--{boundary}\r\n")
        assert body.endswith(f"--{boundary}--\r\n")
        assert '"videoId": "v1"' in body
        assert '"language": "en"' in body
        assert "00:00.000 --> 00:01.000\nHi" in body
        assert kwargs["headers"]["Authorization"] == "Bearer TOK"

    def test_upload_size_cap(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.upload_caption",
                {"video_id": "v1", "language": "en", "content": "x" * 1_000_001},
                _oauth_creds(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_replace(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cap1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.replace_caption",
            {"caption_id": "cap1", "content": "00:00.000 --> 00:01.000\nHi"},
            _oauth_creds(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == "https://www.googleapis.com/upload/youtube/v3/captions"
        assert kwargs["params"]["part"] == "id"
        assert "sync" not in kwargs["params"]
        assert '"id": "cap1"' in kwargs["data"].decode("utf-8")


class TestChannelCommentThreads:
    def test_by_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"id": "t1"}], "nextPageToken": "N"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "youtube.list_channel_comment_threads",
            {"channel_id": "UC1", "order": "time", "max_results": 100},
            _api_key_creds(),
        )
        assert result["comment_threads"][0]["id"] == "t1"
        assert result["next_page_token"] == "N"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/commentThreads"
        assert kwargs["params"]["allThreadsRelatedToChannelId"] == "UC1"
        assert kwargs["params"]["maxResults"] == "100"
        assert kwargs["params"]["order"] == "time"

    def test_held_for_review_requires_oauth(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "youtube.list_channel_comment_threads",
                {"channel_id": "UC1", "moderation_status": "heldForReview"},
                _api_key_creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_selector(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("youtube.list_channel_comment_threads", {}, _oauth_creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_ids(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.list_channel_comment_threads",
            {"thread_ids": ["t1", "t2"]},
            _oauth_creds(),
        )
        assert session.request.call_args.kwargs["params"]["id"] == "t1,t2"


class TestLocalization:
    def test_video_hl_and_embed_size(self):
        session = fake_session([FakeResponse(200, json_body={"items": [{"id": "v1"}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "youtube.get_video",
            {"video_id": "v1", "hl": "fr", "max_width": 640, "max_height": 360},
            _api_key_creds(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["hl"] == "fr"
        assert params["maxWidth"] == "640"
        assert params["maxHeight"] == "360"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("youtube.list_videos", {"chart": "mostPopular"}),
            ("youtube.list_channels", {"channel_ids": ["UC1"]}),
            ("youtube.list_playlists", {"channel_id": "UC1"}),
            ("youtube.list_channel_sections", {"channel_id": "UC1"}),
        ],
    )
    def test_hl_passed(self, capability, params):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(capability, {**params, "hl": "de"}, _api_key_creds())
        sent = session.request.call_args.kwargs["params"]
        assert sent["hl"] == "de"
        assert "maxWidth" not in sent
