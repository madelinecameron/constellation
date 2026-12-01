"""Tests for the Twitch adapter."""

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

from adapter import HELIX_BASE, TwitchAdapter


def _adapter_with(session) -> TwitchAdapter:
    adapter = TwitchAdapter(client_id="CID", client_secret="CSEC")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=HELIX_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _creds() -> dict:
    return {"access_token": "TOK"}


def _me_resp() -> FakeResponse:
    return FakeResponse(200, json_body={"data": [{"id": "ME", "login": "me"}]})


class TestAuth:
    def test_missing_access_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_client_id(self):
        adapter = TwitchAdapter(client_id="", client_secret="CSEC")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_me", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.nonexistent", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_sends_bearer_and_client_id_headers(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("twitch.get_me", {}, _creds())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        assert headers["Client-Id"] == "CID"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad token"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_me", {}, _creds())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "no"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.get_channel_info", {"broadcaster_id": "x"}, _creds()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_me", {}, _creds())
        assert exc.value.code == RATE_LIMITED


class TestGetMe:
    def test_returns_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "123",
                                "login": "mads",
                                "display_name": "Mads",
                                "broadcaster_type": "affiliate",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_me", {}, _creds())
        assert result["user"]["id"] == "123"
        assert result["user"]["login"] == "mads"

    def test_empty(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_me", {}, _creds())
        assert result["user"] is None


class TestVerify:
    def test_verify_runs_get_me_once(self):
        session = fake_session([_me_resp()])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "twitch.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{HELIX_BASE}/users"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad"})])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "twitch.get_me")
        assert not cap.get("destructive")


class TestSearchChannels:
    def test_requires_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.search_channels", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "c1",
                                "broadcaster_login": "shroud",
                                "display_name": "shroud",
                                "is_live": True,
                                "game_id": "g1",
                                "game_name": "VALORANT",
                            }
                        ],
                        "pagination": {"cursor": "NXT"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.search_channels",
            {"query": "shroud", "live_only": True, "first": 10},
            _creds(),
        )
        assert result["channels"][0]["id"] == "c1"
        assert result["channels"][0]["is_live"] is True
        assert result["cursor"] == "NXT"
        params = session.request.call_args.kwargs["params"]
        assert params["query"] == "shroud"
        assert params["live_only"] == "true"
        assert params["first"] == "10"


class TestSearchCategories:
    def test_search(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "33214", "name": "Fortnite"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.search_categories", {"query": "fortnite"}, _creds()
        )
        assert result["categories"][0]["id"] == "33214"


class TestFollows:
    def test_list_followed_channels(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "broadcaster_id": "b1",
                                "broadcaster_login": "x",
                                "broadcaster_name": "X",
                                "followed_at": "2024-01-01T00:00:00Z",
                            }
                        ],
                        "total": 1,
                        "pagination": {"cursor": "C"},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.list_followed_channels", {"first": 5}, _creds()
        )
        assert result["follows"][0]["broadcaster_id"] == "b1"
        assert result["total"] == 1
        assert result["cursor"] == "C"
        # Second call should use the resolved me id.
        second = session.request.call_args_list[1].kwargs["params"]
        assert second["user_id"] == "ME"
        assert second["first"] == "5"

    def test_list_followed_streams(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "s1",
                                "user_id": "b1",
                                "user_login": "x",
                                "game_name": "VALORANT",
                                "viewer_count": 1000,
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.list_followed_streams", {}, _creds())
        assert result["streams"][0]["id"] == "s1"
        second = session.request.call_args_list[1].kwargs["params"]
        assert second["user_id"] == "ME"


class TestChannelInfo:
    def test_get_requires_broadcaster_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_channel_info", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "broadcaster_id": "b1",
                                "broadcaster_name": "X",
                                "title": "Live!",
                                "game_id": "g1",
                                "game_name": "VALORANT",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_channel_info", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["channel"]["title"] == "Live!"
        params = session.request.call_args.kwargs["params"]
        assert params["broadcaster_id"] == "b1"

    def test_update_requires_at_least_one_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_channel_info", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(204, json_body=None),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.update_channel_info",
            {"title": "New Title", "tags": ["valorant", "english"]},
            _creds(),
        )
        assert result == {"ok": True}
        patch_call = session.request.call_args_list[1]
        assert patch_call.args[0] == "PATCH"
        assert patch_call.kwargs["params"]["broadcaster_id"] == "ME"
        body = patch_call.kwargs["json"]
        assert body["title"] == "New Title"
        assert body["tags"] == ["valorant", "english"]

    def test_update_labels_branded_and_delay(self):
        labels = [
            {"id": "Gambling", "is_enabled": True},
            {"id": "DrugsIntoxication", "is_enabled": False},
        ]
        _, call = _run_as_me(
            "twitch.update_channel_info",
            {
                "content_classification_labels": labels,
                "is_branded_content": False,
                "delay": 30,
            },
            status=204,
            body=None,
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert call.kwargs["json"] == {
            "content_classification_labels": labels,
            "is_branded_content": False,
            "delay": 30,
        }


class TestGetStream:
    def test_requires_user_id_or_login(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_stream", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_by_user_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "s1",
                                "user_id": "b1",
                                "title": "Hi",
                                "viewer_count": 42,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_stream", {"user_id": "b1"}, _creds())
        assert result["stream"]["viewer_count"] == 42

    def test_offline_returns_none(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_stream", {"user_login": "x"}, _creds())
        assert result["stream"] is None


class TestChat:
    def test_send(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "message_id": "M1",
                                "is_sent": True,
                                "drop_reason": None,
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.send_chat_message",
            {"broadcaster_id": "b1", "message": "hello"},
            _creds(),
        )
        assert result["message_id"] == "M1"
        assert result["is_sent"] is True
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["broadcaster_id"] == "b1"
        assert body["sender_id"] == "ME"
        assert body["message"] == "hello"

    def test_send_drop_reason_surfaces(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "message_id": "",
                                "is_sent": False,
                                "drop_reason": {"code": "followers_only"},
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.send_chat_message",
            {"broadcaster_id": "b1", "message": "hi"},
            _creds(),
        )
        assert result["is_sent"] is False
        assert result["drop_reason"] == {"code": "followers_only"}

    def test_get_chatters_uses_me_as_moderator(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"user_id": "u1", "user_login": "fan"}],
                        "total": 1,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_chatters", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["total"] == 1
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["broadcaster_id"] == "b1"
        assert params["moderator_id"] == "ME"


class TestClips:
    def test_list_requires_broadcaster_or_game(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.list_clips", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_list_by_broadcaster(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "cl1", "title": "epic"}],
                        "pagination": {"cursor": "NXT"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.list_clips", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["clips"][0]["id"] == "cl1"
        assert result["cursor"] == "NXT"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "newclip",
                                "edit_url": "https://clips.twitch.tv/edit/newclip",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.create_clip",
            {"broadcaster_id": "b1", "has_delay": True},
            _creds(),
        )
        assert result["id"] == "newclip"
        assert result["edit_url"] == "https://clips.twitch.tv/edit/newclip"
        params = session.request.call_args.kwargs["params"]
        assert params == {"broadcaster_id": "b1"}


class TestVideos:
    def test_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.list_videos", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "v1", "title": "vod"}],
                        "pagination": {"cursor": "C"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.list_videos",
            {"user_id": "b1", "type": "highlight", "sort": "views"},
            _creds(),
        )
        assert result["videos"][0]["id"] == "v1"
        params = session.request.call_args.kwargs["params"]
        assert params["type"] == "highlight"
        assert params["sort"] == "views"


class TestPolls:
    def test_create(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "p1",
                                "status": "ACTIVE",
                                "started_at": "2024-01-01T00:00:00Z",
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.create_poll",
            {
                "title": "Best?",
                "choices": [{"title": "A"}, {"title": "B"}],
                "duration": 60,
            },
            _creds(),
        )
        assert result["id"] == "p1"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["broadcaster_id"] == "ME"
        assert body["choices"] == [{"title": "A"}, {"title": "B"}]
        assert body["duration"] == 60

    def test_end(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "p1", "status": "TERMINATED", "choices": []}]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.end_poll",
            {"id": "p1", "status": "TERMINATED"},
            _creds(),
        )
        assert result["status"] == "TERMINATED"


class TestPredictions:
    def test_create(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "pr1",
                                "status": "ACTIVE",
                                "outcomes": [
                                    {"id": "o1", "title": "X"},
                                    {"id": "o2", "title": "Y"},
                                ],
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.create_prediction",
            {
                "title": "Who wins?",
                "outcomes": [{"title": "X"}, {"title": "Y"}],
                "prediction_window": 120,
            },
            _creds(),
        )
        assert result["id"] == "pr1"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["prediction_window"] == 120

    def test_end_resolved_requires_winning_outcome(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.end_prediction",
                {"id": "pr1", "status": "RESOLVED"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_end_canceled(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "pr1", "status": "CANCELED"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.end_prediction",
            {"id": "pr1", "status": "CANCELED"},
            _creds(),
        )
        assert result["status"] == "CANCELED"

    def test_end_resolved_with_outcome(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "pr1", "status": "RESOLVED"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.end_prediction",
            {
                "id": "pr1",
                "status": "RESOLVED",
                "winning_outcome_id": "o1",
            },
            _creds(),
        )
        assert result["status"] == "RESOLVED"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["winning_outcome_id"] == "o1"


class TestSubscribers:
    def test_list(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "user_id": "u1",
                                "user_login": "fan",
                                "tier": "1000",
                                "is_gift": False,
                            }
                        ],
                        "total": 10,
                        "points": 12,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.list_subscribers", {}, _creds())
        assert result["subscribers"][0]["user_id"] == "u1"
        assert result["total"] == 10
        assert result["points"] == 12
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["broadcaster_id"] == "ME"


class TestShoutout:
    def test_send(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(204, json_body=None),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.send_shoutout", {"to_broadcaster_id": "TARGET"}, _creds()
        )
        assert result == {"ok": True}
        params = session.request.call_args_list[1].kwargs["params"]
        assert params["from_broadcaster_id"] == "ME"
        assert params["to_broadcaster_id"] == "TARGET"
        assert params["moderator_id"] == "ME"


class TestUsersGamesVideos:
    def test_get_users_bulk(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "u1"}, {"id": "u2"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_users",
            {"ids": ["u1", "u2"], "logins": ["fan"]},
            _creds(),
        )
        assert len(result["users"]) == 2
        sent = session.request.call_args.kwargs["params"]
        assert ("id", "u1") in sent
        assert ("id", "u2") in sent
        assert ("login", "fan") in sent

    def test_list_top_streams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "s1"}],
                        "pagination": {"cursor": "C"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.list_top_streams",
            {"game_id": "g1", "language": ["en", "fr"]},
            _creds(),
        )
        assert result["streams"][0]["id"] == "s1"
        assert result["cursor"] == "C"
        sent = session.request.call_args.kwargs["params"]
        assert ("language", "en") in sent
        assert ("language", "fr") in sent

    def test_list_top_games(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "g1", "name": "VALORANT"}],
                        "pagination": {"cursor": "X"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.list_top_games", {"first": 5}, _creds())
        assert result["games"][0]["id"] == "g1"
        assert result["cursor"] == "X"

    def test_get_games_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_games", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_games(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "g1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_games", {"ids": ["g1"], "names": ["VALORANT"]}, _creds()
        )
        assert result["games"][0]["id"] == "g1"
        sent = session.request.call_args.kwargs["params"]
        assert ("id", "g1") in sent
        assert ("name", "VALORANT") in sent

    def test_get_videos_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_videos", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_videos(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "v1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_videos", {"ids": ["v1", "v2"]}, _creds())
        assert result["videos"][0]["id"] == "v1"
        sent = session.request.call_args.kwargs["params"]
        assert ("id", "v1") in sent
        assert ("id", "v2") in sent


class TestEmotesBadgesCheermotes:
    def test_get_channel_emotes_requires_broadcaster(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_channel_emotes", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_channel_emotes(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "e1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_channel_emotes", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["emotes"][0]["id"] == "e1"

    def test_get_global_emotes(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "ge"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_global_emotes", {}, _creds())
        assert result["emotes"][0]["id"] == "ge"
        path = session.request.call_args.args[1]
        assert path.endswith("/chat/emotes/global")

    def test_get_chat_badges_global(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"set_id": "subscriber"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_chat_badges", {}, _creds())
        assert result["badge_sets"][0]["set_id"] == "subscriber"
        path = session.request.call_args.args[1]
        assert path.endswith("/chat/badges/global")

    def test_get_chat_badges_channel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"set_id": "founder"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_chat_badges", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["badge_sets"][0]["set_id"] == "founder"
        path = session.request.call_args.args[1]
        assert path.endswith("/chat/badges")

    def test_get_cheermotes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"prefix": "Cheer"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_cheermotes", {"broadcaster_id": "b1"}, _creds()
        )
        assert result["cheermotes"][0]["prefix"] == "Cheer"


class TestBitsFollowersSchedule:
    def test_get_bits_leaderboard(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"user_id": "u1", "score": 100}],
                        "total": 1,
                        "date_range": {"started_at": "x", "ended_at": "y"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_bits_leaderboard",
            {"count": 5, "period": "week"},
            _creds(),
        )
        assert result["leaders"][0]["user_id"] == "u1"
        assert result["total"] == 1
        sent = session.request.call_args.kwargs["params"]
        assert sent["count"] == "5"
        assert sent["period"] == "week"

    def test_list_channel_followers(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"user_id": "f1"}],
                        "total": 1,
                        "pagination": {"cursor": "C"},
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.list_channel_followers", {}, _creds())
        assert result["followers"][0]["user_id"] == "f1"
        assert result["total"] == 1
        sent = session.request.call_args_list[1].kwargs["params"]
        assert sent["broadcaster_id"] == "ME"

    def test_get_stream_schedule_requires_broadcaster(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_stream_schedule", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_stream_schedule(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {"segments": []},
                        "pagination": {"cursor": "C"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.get_stream_schedule", {"broadcaster_id": "b1"}, _creds()
        )
        assert "segments" in result["schedule"]
        assert result["cursor"] == "C"

    def test_update_stream_schedule_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_stream_schedule", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_update_stream_schedule(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(204, json_body=None),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.update_stream_schedule",
            {"is_vacation_enabled": False, "timezone": "America/Los_Angeles"},
            _creds(),
        )
        assert result == {"ok": True}
        patch_call = session.request.call_args_list[1]
        assert patch_call.args[0] == "PATCH"
        assert patch_call.kwargs["params"]["broadcaster_id"] == "ME"
        body = patch_call.kwargs["json"]
        assert body["timezone"] == "America/Los_Angeles"

    def test_get_channel_goals(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(200, json_body={"data": [{"id": "goal1"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_channel_goals", {}, _creds())
        assert result["goals"][0]["id"] == "goal1"

    def test_get_hype_train_events(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(200, json_body={"data": [{"id": "ht1"}]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.get_hype_train_events", {"first": 3}, _creds())
        assert result["events"][0]["id"] == "ht1"
        sent = session.request.call_args_list[1].kwargs["params"]
        assert sent["broadcaster_id"] == "ME"
        assert sent["first"] == "3"


class TestRaids:
    def test_start(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"created_at": "2024-01-01T00:00:00Z", "is_mature": False}
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.start_raid",
            {"to_broadcaster_id": "TARGET"},
            _creds(),
        )
        assert result["created_at"] == "2024-01-01T00:00:00Z"
        assert result["is_mature"] is False
        sent = session.request.call_args_list[1].kwargs["params"]
        assert sent["from_broadcaster_id"] == "ME"
        assert sent["to_broadcaster_id"] == "TARGET"

    def test_cancel(self):
        session = fake_session([_me_resp(), FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute("twitch.cancel_raid", {}, _creds())
        assert result == {"ok": True}


class TestModeration:
    def test_ban(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "broadcaster_id": "b1",
                                "moderator_id": "ME",
                                "user_id": "u1",
                                "created_at": "2024-01-01T00:00:00Z",
                                "end_time": None,
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.ban_user",
            {
                "broadcaster_id": "b1",
                "user_id": "u1",
                "duration": 600,
                "reason": "spam",
            },
            _creds(),
        )
        assert result["user_id"] == "u1"
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["data"]["user_id"] == "u1"
        assert body["data"]["duration"] == 600
        assert body["data"]["reason"] == "spam"

    def test_unban(self):
        session = fake_session([_me_resp(), FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.unban_user",
            {"broadcaster_id": "b1", "user_id": "u1"},
            _creds(),
        )
        assert result == {"ok": True}
        sent = session.request.call_args_list[1].kwargs["params"]
        assert sent["broadcaster_id"] == "b1"
        assert sent["moderator_id"] == "ME"
        assert sent["user_id"] == "u1"

    def test_delete_chat_message_single(self):
        session = fake_session([_me_resp(), FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.delete_chat_message",
            {"broadcaster_id": "b1", "message_id": "msg1"},
            _creds(),
        )
        assert result == {"ok": True}
        sent = session.request.call_args_list[1].kwargs["params"]
        assert sent["message_id"] == "msg1"

    def test_delete_chat_message_clear_all(self):
        session = fake_session([_me_resp(), FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.delete_chat_message",
            {"broadcaster_id": "b1"},
            _creds(),
        )
        assert result == {"ok": True}
        sent = session.request.call_args_list[1].kwargs["params"]
        assert "message_id" not in sent

    def test_update_chat_settings(self):
        session = fake_session(
            [
                _me_resp(),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"slow_mode": True, "slow_mode_wait_time": 30}]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "twitch.update_chat_settings",
            {
                "broadcaster_id": "b1",
                "slow_mode": True,
                "slow_mode_wait_time": 30,
            },
            _creds(),
        )
        assert result["settings"]["slow_mode"] is True
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["slow_mode"] is True
        assert body["slow_mode_wait_time"] == 30


def _run_as_me(capability: str, params: dict, status: int = 200, body=None):
    """Execute a capability that resolves the signed-in user first.

    Returns ``(result, call)`` where ``call`` is the provider request made
    after the ``GET /users`` lookup.
    """
    session = fake_session([_me_resp(), FakeResponse(status, json_body=body)])
    result = _adapter_with(session).execute(capability, params, _creds())
    return result, session.request.call_args_list[1]


def _run(capability: str, params: dict, status: int = 200, body=None):
    session = fake_session([FakeResponse(status, json_body=body)])
    result = _adapter_with(session).execute(capability, params, _creds())
    return result, session.request.call_args


def _path(call) -> str:
    return call.args[1]


class TestAutoMod:
    def test_check_automod_status(self):
        result, call = _run_as_me(
            "twitch.check_automod_status",
            {"messages": [{"msg_id": "1", "msg_text": "hello"}]},
            body={"data": [{"msg_id": "1", "is_permitted": True}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/moderation/enforcements/status")
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert call.kwargs["json"] == {"data": [{"msg_id": "1", "msg_text": "hello"}]}
        assert result["results"][0]["is_permitted"] is True

    def test_manage_held_message(self):
        result, call = _run_as_me(
            "twitch.manage_held_automod_message",
            {"msg_id": "m1", "action": "ALLOW"},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == "POST"
        assert _path(call).endswith("/moderation/automod/message")
        assert call.kwargs["json"] == {
            "user_id": "ME",
            "msg_id": "m1",
            "action": "ALLOW",
        }

    def test_get_settings(self):
        result, call = _run_as_me(
            "twitch.get_automod_settings",
            {"broadcaster_id": "b1"},
            body={"data": [{"overall_level": 2}]},
        )
        assert _path(call).endswith("/moderation/automod/settings")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "moderator_id": "ME"}
        assert result["settings"]["overall_level"] == 2

    def test_update_overall_level(self):
        result, call = _run_as_me(
            "twitch.update_automod_settings",
            {"broadcaster_id": "b1", "overall_level": 3},
            body={"data": [{"overall_level": 3}]},
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"overall_level": 3}
        assert result["settings"]["overall_level"] == 3

    def test_update_individual_levels(self):
        _, call = _run_as_me(
            "twitch.update_automod_settings",
            {"broadcaster_id": "b1", "swearing": 4, "bullying": 1},
            body={"data": [{}]},
        )
        assert call.kwargs["json"] == {"swearing": 4, "bullying": 1}

    def test_update_rejects_mixed(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.update_automod_settings",
                {"broadcaster_id": "b1", "overall_level": 1, "swearing": 2},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_a_level(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.update_automod_settings", {"broadcaster_id": "b1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


class TestBansAndTerms:
    def test_list_banned_users(self):
        result, call = _run_as_me(
            "twitch.list_banned_users",
            {"user_ids": ["u1", "u2"], "first": 5, "after": "C0"},
            body={"data": [{"user_id": "u1"}], "pagination": {"cursor": "C1"}},
        )
        assert _path(call).endswith("/moderation/banned")
        assert call.kwargs["params"] == [
            ("broadcaster_id", "ME"),
            ("first", "5"),
            ("user_id", "u1"),
            ("user_id", "u2"),
            ("after", "C0"),
        ]
        assert result == {"banned_users": [{"user_id": "u1"}], "cursor": "C1"}

    def test_list_unban_requests(self):
        result, call = _run_as_me(
            "twitch.list_unban_requests",
            {"broadcaster_id": "b1", "status": "pending", "user_id": "u1"},
            body={"data": [{"id": "r1"}], "pagination": {}},
        )
        assert _path(call).endswith("/moderation/unban_requests")
        params = call.kwargs["params"]
        assert params["moderator_id"] == "ME"
        assert params["status"] == "pending"
        assert params["user_id"] == "u1"
        assert result == {"unban_requests": [{"id": "r1"}], "cursor": None}

    def test_list_unban_requests_requires_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.list_unban_requests", {"broadcaster_id": "b1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_resolve_unban_request(self):
        result, call = _run_as_me(
            "twitch.resolve_unban_request",
            {
                "broadcaster_id": "b1",
                "unban_request_id": "r1",
                "status": "approved",
                "resolution_text": "ok",
            },
            body={"data": [{"id": "r1", "status": "approved"}]},
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "moderator_id": "ME",
            "unban_request_id": "r1",
            "status": "approved",
            "resolution_text": "ok",
        }
        assert result["unban_request"]["status"] == "approved"

    def test_list_blocked_terms(self):
        result, call = _run_as_me(
            "twitch.list_blocked_terms",
            {"broadcaster_id": "b1"},
            body={"data": [{"id": "t1", "text": "bad"}], "pagination": {"cursor": "N"}},
        )
        assert call.kwargs["params"]["moderator_id"] == "ME"
        assert result["blocked_terms"][0]["text"] == "bad"
        assert result["cursor"] == "N"

    def test_add_blocked_term(self):
        result, call = _run_as_me(
            "twitch.add_blocked_term",
            {"broadcaster_id": "b1", "text": "bad*"},
            body={"data": [{"id": "t1", "text": "bad*"}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/moderation/blocked_terms")
        assert call.kwargs["json"] == {"text": "bad*"}
        assert result["blocked_term"]["id"] == "t1"

    def test_remove_blocked_term(self):
        result, call = _run_as_me(
            "twitch.remove_blocked_term",
            {"broadcaster_id": "b1", "id": "t1"},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "moderator_id": "ME",
            "id": "t1",
        }


class TestChannelRoles:
    def test_list_moderated_channels(self):
        result, call = _run_as_me(
            "twitch.list_moderated_channels",
            {"first": 50},
            body={"data": [{"broadcaster_id": "b9"}], "pagination": {"cursor": "X"}},
        )
        assert _path(call).endswith("/moderation/channels")
        assert call.kwargs["params"] == {"user_id": "ME", "first": "50"}
        assert result == {"channels": [{"broadcaster_id": "b9"}], "cursor": "X"}

    def test_list_moderators(self):
        result, call = _run_as_me(
            "twitch.list_moderators",
            {"user_ids": ["u1"]},
            body={"data": [{"user_id": "u1"}]},
        )
        assert _path(call).endswith("/moderation/moderators")
        assert ("broadcaster_id", "ME") in call.kwargs["params"]
        assert ("user_id", "u1") in call.kwargs["params"]
        assert result["moderators"] == [{"user_id": "u1"}]

    def test_list_vips(self):
        result, call = _run_as_me(
            "twitch.list_vips", {}, body={"data": [{"user_id": "v1"}]}
        )
        assert _path(call).endswith("/channels/vips")
        assert result["vips"] == [{"user_id": "v1"}]

    @pytest.mark.parametrize(
        "capability,method,path",
        [
            ("twitch.add_moderator", "POST", "/moderation/moderators"),
            ("twitch.remove_moderator", "DELETE", "/moderation/moderators"),
            ("twitch.add_vip", "POST", "/channels/vips"),
            ("twitch.remove_vip", "DELETE", "/channels/vips"),
        ],
    )
    def test_role_changes(self, capability, method, path):
        result, call = _run_as_me(capability, {"user_id": "u1"}, status=204)
        assert result == {"ok": True}
        assert call.args[0] == method
        assert _path(call).endswith(path)
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "user_id": "u1"}

    def test_role_change_requires_user_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.add_vip", {}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestShieldWarningsSuspicious:
    def test_get_shield_mode(self):
        result, call = _run_as_me(
            "twitch.get_shield_mode_status",
            {"broadcaster_id": "b1"},
            body={"data": [{"is_active": False}]},
        )
        assert _path(call).endswith("/moderation/shield_mode")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "moderator_id": "ME"}
        assert result["shield_mode"]["is_active"] is False

    def test_update_shield_mode(self):
        result, call = _run_as_me(
            "twitch.update_shield_mode_status",
            {"broadcaster_id": "b1", "is_active": True},
            body={"data": [{"is_active": True}]},
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"is_active": True}
        assert result["shield_mode"]["is_active"] is True

    def test_update_shield_mode_requires_is_active(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.update_shield_mode_status", {"broadcaster_id": "b1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_warn_chat_user(self):
        result, call = _run_as_me(
            "twitch.warn_chat_user",
            {"broadcaster_id": "b1", "user_id": "u1", "reason": "spam"},
            body={"data": [{"user_id": "u1", "reason": "spam"}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/moderation/warnings")
        assert call.kwargs["json"] == {"data": {"user_id": "u1", "reason": "spam"}}
        assert result["warning"]["user_id"] == "u1"

    def test_add_suspicious_user(self):
        result, call = _run_as_me(
            "twitch.add_suspicious_user",
            {"broadcaster_id": "b1", "user_id": "u1", "status": "RESTRICTED"},
            body={"data": [{"user_id": "u1", "status": "RESTRICTED"}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/moderation/suspicious_users")
        assert call.kwargs["json"] == {"user_id": "u1", "status": "RESTRICTED"}
        assert result["suspicious_user"]["status"] == "RESTRICTED"

    def test_remove_suspicious_user(self):
        result, call = _run_as_me(
            "twitch.remove_suspicious_user",
            {"broadcaster_id": "b1", "user_id": "u1"},
            body={"data": [{"user_id": "u1", "status": "NO_TREATMENT"}]},
        )
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"]["user_id"] == "u1"
        assert result["suspicious_user"]["status"] == "NO_TREATMENT"


class TestChatExtras:
    def test_get_emote_sets(self):
        result, call = _run(
            "twitch.get_emote_sets",
            {"emote_set_ids": ["s1", "s2"]},
            body={"data": [{"id": "e1"}], "template": "T"},
        )
        assert _path(call).endswith("/chat/emotes/set")
        assert call.kwargs["params"] == [("emote_set_id", "s1"), ("emote_set_id", "s2")]
        assert result == {"emotes": [{"id": "e1"}], "template": "T"}

    def test_get_emote_sets_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.get_emote_sets", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_list_user_emotes(self):
        result, call = _run_as_me(
            "twitch.list_user_emotes",
            {"broadcaster_id": "b1", "after": "A"},
            body={
                "data": [{"id": "e1"}],
                "template": "T",
                "pagination": {"cursor": "N"},
            },
        )
        assert _path(call).endswith("/chat/emotes/user")
        assert call.kwargs["params"] == {
            "user_id": "ME",
            "broadcaster_id": "b1",
            "after": "A",
        }
        assert result["cursor"] == "N"

    def test_get_chat_settings_public(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"slow_mode": False}]})]
        )
        result = _adapter_with(session).execute(
            "twitch.get_chat_settings", {"broadcaster_id": "b1"}, _creds()
        )
        assert session.request.call_count == 1
        assert session.request.call_args.kwargs["params"] == {"broadcaster_id": "b1"}
        assert result["settings"]["slow_mode"] is False

    def test_get_chat_settings_as_moderator(self):
        _, call = _run_as_me(
            "twitch.get_chat_settings",
            {"broadcaster_id": "b1", "as_moderator": True},
            body={"data": [{}]},
        )
        assert call.kwargs["params"]["moderator_id"] == "ME"

    def test_get_shared_chat_session(self):
        result, call = _run(
            "twitch.get_shared_chat_session",
            {"broadcaster_id": "b1"},
            body={"data": [{"session_id": "S", "participants": []}]},
        )
        assert _path(call).endswith("/shared_chat/session")
        assert result["session"]["session_id"] == "S"

    def test_shared_chat_none(self):
        result, _ = _run(
            "twitch.get_shared_chat_session",
            {"broadcaster_id": "b1"},
            body={"data": []},
        )
        assert result["session"] is None

    def test_send_chat_announcement(self):
        result, call = _run_as_me(
            "twitch.send_chat_announcement",
            {"broadcaster_id": "b1", "message": "hi all", "color": "purple"},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == "POST"
        assert _path(call).endswith("/chat/announcements")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "moderator_id": "ME"}
        assert call.kwargs["json"] == {"message": "hi all", "color": "purple"}

    def test_get_pinned_message(self):
        result, call = _run_as_me(
            "twitch.get_pinned_chat_message",
            {"broadcaster_id": "b1"},
            body={"data": [{"message_id": "m1"}]},
        )
        assert call.args[0] == "GET"
        assert _path(call).endswith("/chat/pins")
        assert result["pinned_message"]["message_id"] == "m1"

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("twitch.pin_chat_message", "PUT"),
            ("twitch.update_pinned_chat_message", "PATCH"),
        ],
    )
    def test_pin_and_update(self, capability, method):
        result, call = _run_as_me(
            capability,
            {"broadcaster_id": "b1", "message_id": "m1", "duration_seconds": 120},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == method
        assert _path(call).endswith("/chat/pins")
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "moderator_id": "ME",
            "message_id": "m1",
            "duration_seconds": "120",
        }

    def test_unpin_ignores_duration(self):
        _, call = _run_as_me(
            "twitch.unpin_chat_message",
            {"broadcaster_id": "b1", "message_id": "m1", "duration_seconds": 60},
            status=204,
        )
        assert call.args[0] == "DELETE"
        assert "duration_seconds" not in call.kwargs["params"]

    def test_get_user_chat_colors(self):
        result, call = _run(
            "twitch.get_user_chat_colors",
            {"user_ids": ["u1", "u2"]},
            body={"data": [{"user_id": "u1", "color": "#FF0000"}]},
        )
        assert _path(call).endswith("/chat/color")
        assert call.kwargs["params"] == [("user_id", "u1"), ("user_id", "u2")]
        assert result["colors"][0]["color"] == "#FF0000"

    def test_update_chat_color(self):
        result, call = _run_as_me(
            "twitch.update_chat_color", {"color": "#9146FF"}, status=204
        )
        assert result == {"ok": True}
        assert call.args[0] == "PUT"
        assert call.kwargs["params"] == {"user_id": "ME", "color": "#9146FF"}

    def test_update_chat_settings_non_moderator_delay(self):
        _, call = _run_as_me(
            "twitch.update_chat_settings",
            {
                "broadcaster_id": "b1",
                "non_moderator_chat_delay": True,
                "non_moderator_chat_delay_duration": 4,
            },
            body={"data": [{}]},
        )
        assert call.kwargs["json"] == {
            "non_moderator_chat_delay": True,
            "non_moderator_chat_delay_duration": 4,
        }


class TestChannelPoints:
    def test_list_custom_rewards(self):
        result, call = _run_as_me(
            "twitch.list_custom_rewards",
            {"ids": ["r1"], "only_manageable_rewards": True},
            body={"data": [{"id": "r1", "title": "Hydrate"}]},
        )
        assert _path(call).endswith("/channel_points/custom_rewards")
        assert call.kwargs["params"] == [
            ("broadcaster_id", "ME"),
            ("id", "r1"),
            ("only_manageable_rewards", "true"),
        ]
        assert result["rewards"][0]["title"] == "Hydrate"

    def test_create_custom_reward(self):
        result, call = _run_as_me(
            "twitch.create_custom_reward",
            {
                "title": "Hydrate",
                "cost": 500,
                "is_global_cooldown_enabled": True,
                "global_cooldown_seconds": 120,
            },
            body={"data": [{"id": "r1"}]},
        )
        assert call.args[0] == "POST"
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert call.kwargs["json"] == {
            "title": "Hydrate",
            "cost": 500,
            "is_global_cooldown_enabled": True,
            "global_cooldown_seconds": 120,
        }
        assert result["reward"]["id"] == "r1"

    def test_update_custom_reward(self):
        result, call = _run_as_me(
            "twitch.update_custom_reward",
            {"id": "r1", "is_paused": True, "cost": 10},
            body={"data": [{"id": "r1", "is_paused": True}]},
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "id": "r1"}
        assert call.kwargs["json"] == {"cost": 10, "is_paused": True}
        assert result["reward"]["is_paused"] is True

    def test_update_custom_reward_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_custom_reward", {"id": "r1"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_delete_custom_reward(self):
        result, call = _run_as_me(
            "twitch.delete_custom_reward", {"id": "r1"}, status=204
        )
        assert result == {"ok": True}
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "id": "r1"}

    def test_list_redemptions(self):
        result, call = _run_as_me(
            "twitch.list_custom_reward_redemptions",
            {"reward_id": "r1", "status": "UNFULFILLED", "sort": "NEWEST", "first": 99},
            body={"data": [{"id": "x1"}], "pagination": {"cursor": "N"}},
        )
        assert _path(call).endswith("/channel_points/custom_rewards/redemptions")
        assert call.kwargs["params"] == [
            ("broadcaster_id", "ME"),
            ("reward_id", "r1"),
            ("first", "50"),
            ("status", "UNFULFILLED"),
            ("sort", "NEWEST"),
        ]
        assert result == {"redemptions": [{"id": "x1"}], "cursor": "N"}

    def test_list_redemptions_requires_status_or_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.list_custom_reward_redemptions", {"reward_id": "r1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_redemption_status(self):
        result, call = _run_as_me(
            "twitch.update_redemption_status",
            {"reward_id": "r1", "ids": ["x1", "x2"], "status": "CANCELED"},
            body={"data": [{"id": "x1", "status": "CANCELED"}]},
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["params"] == [
            ("broadcaster_id", "ME"),
            ("reward_id", "r1"),
            ("id", "x1"),
            ("id", "x2"),
        ]
        assert call.kwargs["json"] == {"status": "CANCELED"}
        assert result["redemptions"][0]["status"] == "CANCELED"


class TestChannelBusiness:
    def test_list_channel_editors(self):
        result, call = _run_as_me(
            "twitch.list_channel_editors", {}, body={"data": [{"user_id": "e1"}]}
        )
        assert _path(call).endswith("/channels/editors")
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert result["editors"] == [{"user_id": "e1"}]

    def test_get_ad_schedule(self):
        result, call = _run_as_me(
            "twitch.get_ad_schedule", {}, body={"data": [{"snooze_count": 2}]}
        )
        assert _path(call).endswith("/channels/ads")
        assert result["ad_schedule"]["snooze_count"] == 2

    def test_start_commercial(self):
        result, call = _run_as_me(
            "twitch.start_commercial",
            {"length": 600},
            body={"data": [{"length": 180, "message": "", "retry_after": 480}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/channels/commercial")
        assert call.kwargs["json"] == {"broadcaster_id": "ME", "length": 180}
        assert result == {"length": 180, "message": "", "retry_after": 480}

    def test_snooze_next_ad(self):
        result, call = _run_as_me(
            "twitch.snooze_next_ad",
            {},
            body={"data": [{"snooze_count": 1, "next_ad_at": "2026-01-01T00:05:00Z"}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/channels/ads/schedule/snooze")
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert result["snooze_count"] == 1

    def test_game_analytics(self):
        result, call = _run(
            "twitch.get_game_analytics",
            {
                "game_id": "g1",
                "started_at": "2026-01-01T00:00:00Z",
                "ended_at": "2026-02-01T00:00:00Z",
            },
            body={"data": [{"game_id": "g1", "URL": "https://x"}], "pagination": {}},
        )
        assert _path(call).endswith("/analytics/games")
        assert call.kwargs["params"] == {
            "first": "20",
            "game_id": "g1",
            "started_at": "2026-01-01T00:00:00Z",
            "ended_at": "2026-02-01T00:00:00Z",
        }
        assert result["reports"][0]["game_id"] == "g1"

    def test_extension_analytics(self):
        _, call = _run(
            "twitch.get_extension_analytics",
            {"extension_id": "x1", "type": "overview_v2"},
            body={"data": []},
        )
        assert _path(call).endswith("/analytics/extensions")
        assert call.kwargs["params"]["extension_id"] == "x1"
        assert call.kwargs["params"]["type"] == "overview_v2"

    def test_analytics_requires_both_dates(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.get_game_analytics",
                {"started_at": "2026-01-01T00:00:00Z"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_charity_campaign(self):
        result, call = _run_as_me(
            "twitch.get_charity_campaign", {}, body={"data": [{"id": "c1"}]}
        )
        assert _path(call).endswith("/charity/campaigns")
        assert result["campaign"]["id"] == "c1"

    def test_no_charity_campaign(self):
        result, _ = _run_as_me("twitch.get_charity_campaign", {}, body={"data": []})
        assert result["campaign"] is None

    def test_list_charity_donations(self):
        result, call = _run_as_me(
            "twitch.list_charity_donations",
            {"first": 10},
            body={"data": [{"id": "d1"}], "pagination": {"cursor": "N"}},
        )
        assert _path(call).endswith("/charity/donations")
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "first": "10"}
        assert result == {"donations": [{"id": "d1"}], "cursor": "N"}

    def test_list_custom_power_ups(self):
        result, call = _run_as_me(
            "twitch.list_custom_power_ups",
            {"ids": ["p1"]},
            body={"data": [{"id": "p1", "bits": 100}]},
        )
        assert _path(call).endswith("/bits/custom_power_ups")
        assert call.kwargs["params"] == [("broadcaster_id", "ME"), ("id", "p1")]
        assert result["power_ups"][0]["bits"] == 100

    def test_get_hype_train_status(self):
        result, call = _run_as_me(
            "twitch.get_hype_train_status",
            {},
            body={
                "data": [
                    {
                        "current": {"level": 3},
                        "all_time_high": {"level": 5},
                        "shared_all_time_high": None,
                    }
                ]
            },
        )
        assert _path(call).endswith("/hypetrain/status")
        assert result == {
            "current": {"level": 3},
            "all_time_high": {"level": 5},
            "shared_all_time_high": None,
        }


class TestClipsVideosMarkers:
    def test_create_clip_title_and_duration(self):
        _, call = _run(
            "twitch.create_clip",
            {"broadcaster_id": "b1", "title": "nice", "duration": 15},
            body={
                "data": [{"id": "c1", "edit_url": "https://clips.twitch.tv/c1/edit"}]
            },
        )
        assert call.kwargs["params"]["title"] == "nice"
        assert call.kwargs["params"]["duration"] == "15.0"

    def test_list_clips_is_featured(self):
        _, call = _run(
            "twitch.list_clips",
            {"broadcaster_id": "b1", "is_featured": False},
            body={"data": []},
        )
        assert call.kwargs["params"]["is_featured"] == "false"

    def test_get_clips(self):
        result, call = _run(
            "twitch.get_clips", {"ids": ["c1", "c2"]}, body={"data": [{"id": "c1"}]}
        )
        assert call.args[0] == "GET"
        assert _path(call).endswith("/clips")
        assert call.kwargs["params"] == [("id", "c1"), ("id", "c2")]
        assert result["clips"] == [{"id": "c1"}]

    def test_create_clip_from_vod(self):
        result, call = _run_as_me(
            "twitch.create_clip_from_vod",
            {"broadcaster_id": "b1", "vod_id": "v1", "vod_offset": 120, "title": "gg"},
            status=202,
            body={"data": [{"id": "c9", "edit_url": "https://e"}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/videos/clips")
        assert call.kwargs["params"] == {
            "editor_id": "ME",
            "broadcaster_id": "b1",
            "vod_id": "v1",
            "vod_offset": "120",
            "duration": "30.0",
            "title": "gg",
        }
        assert result == {"id": "c9", "edit_url": "https://e"}

    def test_create_clip_from_vod_offset_too_small(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.create_clip_from_vod",
                {
                    "broadcaster_id": "b1",
                    "vod_id": "v1",
                    "vod_offset": 10,
                    "duration": 20,
                    "title": "x",
                },
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_clip_downloads(self):
        result, call = _run_as_me(
            "twitch.get_clip_downloads",
            {"broadcaster_id": "b1", "clip_ids": ["c1"]},
            body={"data": [{"clip_id": "c1", "landscape_download_url": "https://d"}]},
        )
        assert _path(call).endswith("/clips/downloads")
        assert call.kwargs["params"] == [
            ("editor_id", "ME"),
            ("broadcaster_id", "b1"),
            ("clip_id", "c1"),
        ]
        assert result["downloads"][0]["clip_id"] == "c1"

    def test_delete_videos(self):
        result, call = _run(
            "twitch.delete_videos", {"ids": ["v1", "v2"]}, body={"data": ["v1", "v2"]}
        )
        assert call.args[0] == "DELETE"
        assert _path(call).endswith("/videos")
        assert call.kwargs["params"] == [("id", "v1"), ("id", "v2")]
        assert result == {"deleted_ids": ["v1", "v2"]}

    def test_delete_videos_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.delete_videos", {"ids": []}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_create_stream_marker(self):
        result, call = _run_as_me(
            "twitch.create_stream_marker",
            {"description": "boss fight"},
            body={"data": [{"id": "m1", "position_seconds": 244}]},
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/streams/markers")
        assert call.kwargs["json"] == {"user_id": "ME", "description": "boss fight"}
        assert result["marker"]["position_seconds"] == 244

    def test_list_stream_markers_own(self):
        result, call = _run_as_me(
            "twitch.list_stream_markers",
            {},
            body={"data": [{"user_id": "ME", "videos": []}], "pagination": {}},
        )
        assert call.kwargs["params"] == {"first": "20", "user_id": "ME"}
        assert result["markers"][0]["user_id"] == "ME"

    def test_list_stream_markers_by_video(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        _adapter_with(session).execute(
            "twitch.list_stream_markers", {"video_id": "v1"}, _creds()
        )
        assert session.request.call_count == 1
        assert session.request.call_args.kwargs["params"]["video_id"] == "v1"

    def test_list_top_streams_by_users(self):
        _, call = _run(
            "twitch.list_top_streams",
            {"user_ids": ["u1"], "user_logins": ["x"]},
            body={"data": []},
        )
        assert ("user_id", "u1") in call.kwargs["params"]
        assert ("user_login", "x") in call.kwargs["params"]


class TestScheduleSegments:
    def test_icalendar(self):
        session = fake_session(
            [FakeResponse(200, text="BEGIN:VCALENDAR\nEND:VCALENDAR")]
        )
        result = _adapter_with(session).execute(
            "twitch.get_schedule_icalendar", {"broadcaster_id": "b1"}, _creds()
        )
        call = session.request.call_args
        assert _path(call).endswith("/schedule/icalendar")
        assert call.kwargs["headers"]["Accept"] == "text/calendar"
        assert result["icalendar"].startswith("BEGIN:VCALENDAR")

    def test_create_segment(self):
        result, call = _run_as_me(
            "twitch.create_schedule_segment",
            {
                "start_time": "2026-11-01T18:00:00Z",
                "timezone": "Europe/Copenhagen",
                "duration": 120,
                "is_recurring": True,
                "title": "Weekly",
            },
            body={"data": {"segments": [{"id": "s1"}]}},
        )
        assert call.args[0] == "POST"
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert call.kwargs["json"] == {
            "start_time": "2026-11-01T18:00:00Z",
            "timezone": "Europe/Copenhagen",
            "duration": "120",
            "title": "Weekly",
            "is_recurring": True,
        }
        assert result["schedule"]["segments"][0]["id"] == "s1"

    def test_update_segment(self):
        _, call = _run_as_me(
            "twitch.update_schedule_segment",
            {"id": "s1", "is_canceled": True},
            body={"data": {"segments": []}},
        )
        assert call.args[0] == "PATCH"
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "id": "s1"}
        assert call.kwargs["json"] == {"is_canceled": True}

    def test_update_segment_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_schedule_segment", {"id": "s1"}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_delete_segment(self):
        result, call = _run_as_me(
            "twitch.delete_schedule_segment", {"id": "s1"}, status=204
        )
        assert result == {"ok": True}
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "id": "s1"}


class TestPollsPredictionsSubscription:
    def test_list_polls(self):
        result, call = _run_as_me(
            "twitch.list_polls",
            {"ids": ["p1"], "first": 99},
            body={"data": [{"id": "p1"}], "pagination": {"cursor": "N"}},
        )
        assert _path(call).endswith("/polls")
        assert call.kwargs["params"] == [
            ("broadcaster_id", "ME"),
            ("first", "20"),
            ("id", "p1"),
        ]
        assert result == {"polls": [{"id": "p1"}], "cursor": "N"}

    def test_list_predictions(self):
        result, call = _run_as_me(
            "twitch.list_predictions",
            {"first": 25},
            body={"data": [{"id": "x1"}]},
        )
        assert _path(call).endswith("/predictions")
        assert ("first", "25") in call.kwargs["params"]
        assert result["predictions"] == [{"id": "x1"}]

    def test_check_user_subscription(self):
        result, call = _run_as_me(
            "twitch.check_user_subscription",
            {"broadcaster_id": "b1"},
            body={"data": [{"broadcaster_id": "b1", "tier": "1000"}]},
        )
        assert _path(call).endswith("/subscriptions/user")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "user_id": "ME"}
        assert result["subscribed"] is True
        assert result["subscription"]["tier"] == "1000"

    def test_check_user_subscription_not_subscribed(self):
        result, _ = _run_as_me(
            "twitch.check_user_subscription",
            {"broadcaster_id": "b1"},
            status=404,
            body={"message": "user has no subscription"},
        )
        assert result == {"subscribed": False, "subscription": None}


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in exc.value.message

    def test_capability_ids_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_parameter_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        def walk(props):
            for name, spec in props.items():
                desc = spec.get("description")
                if desc:
                    assert len(desc) <= 100, name
                    assert "—" not in desc and "–" not in desc, name
                walk(spec.get("properties") or {})
                items = spec.get("items")
                if isinstance(items, dict):
                    walk(items.get("properties") or {})

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"].get("properties") or {})


class TestUsersExtras:
    def test_update_user_description(self):
        result, call = _run(
            "twitch.update_user_description",
            {"description": "Hi there"},
            body={"data": [{"id": "ME", "description": "Hi there"}]},
        )
        assert call.args[0] == "PUT"
        assert _path(call).endswith("/users")
        assert call.kwargs["params"] == {"description": "Hi there"}
        assert result["user"]["description"] == "Hi there"

    def test_update_user_description_allows_empty(self):
        _, call = _run(
            "twitch.update_user_description", {"description": ""}, body={"data": [{}]}
        )
        assert call.kwargs["params"] == {"description": ""}

    def test_list_blocked_users(self):
        result, call = _run_as_me(
            "twitch.list_blocked_users",
            {},
            body={"data": [{"user_id": "u1"}], "pagination": {"cursor": "N"}},
        )
        assert _path(call).endswith("/users/blocks")
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "first": "20"}
        assert result == {"blocked_users": [{"user_id": "u1"}], "cursor": "N"}

    def test_block_user(self):
        result, call = _run(
            "twitch.block_user",
            {"target_user_id": "u1", "source_context": "chat", "reason": "spam"},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == "PUT"
        assert call.kwargs["params"] == {
            "target_user_id": "u1",
            "source_context": "chat",
            "reason": "spam",
        }

    def test_unblock_user(self):
        _, call = _run("twitch.unblock_user", {"target_user_id": "u1"}, status=204)
        assert call.args[0] == "DELETE"
        assert call.kwargs["params"] == {"target_user_id": "u1"}

    def test_list_user_extensions(self):
        result, call = _run(
            "twitch.list_user_extensions", {}, body={"data": [{"id": "x1"}]}
        )
        assert _path(call).endswith("/users/extensions/list")
        assert result["extensions"] == [{"id": "x1"}]

    def test_get_user_active_extensions(self):
        result, call = _run(
            "twitch.get_user_active_extensions",
            {"user_id": "u1"},
            body={"data": {"panel": {"1": {"active": True}}}},
        )
        assert _path(call).endswith("/users/extensions")
        assert call.kwargs["params"] == {"user_id": "u1"}
        assert result["active_extensions"]["panel"]["1"]["active"] is True

    def test_update_user_extensions(self):
        panel = {"1": {"active": True, "id": "x1", "version": "1.0"}}
        result, call = _run(
            "twitch.update_user_extensions",
            {"panel": panel},
            body={"data": {"panel": panel}},
        )
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"data": {"panel": panel}}
        assert result["active_extensions"]["panel"] == panel

    def test_update_user_extensions_requires_slots(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_user_extensions", {}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestWhispersTeamsLabelsExtensions:
    def test_send_whisper(self):
        result, call = _run_as_me(
            "twitch.send_whisper", {"to_user_id": "u1", "message": "psst"}, status=204
        )
        assert result == {"ok": True}
        assert call.args[0] == "POST"
        assert _path(call).endswith("/whispers")
        assert call.kwargs["params"] == {"from_user_id": "ME", "to_user_id": "u1"}
        assert call.kwargs["json"] == {"message": "psst"}

    def test_list_channel_teams(self):
        result, call = _run(
            "twitch.list_channel_teams",
            {"broadcaster_id": "b1"},
            body={"data": [{"id": "t1"}]},
        )
        assert _path(call).endswith("/teams/channel")
        assert result["teams"] == [{"id": "t1"}]

    def test_get_team_by_name(self):
        result, call = _run(
            "twitch.get_team", {"name": "squad"}, body={"data": [{"id": "t1"}]}
        )
        assert _path(call).endswith("/teams")
        assert call.kwargs["params"] == {"name": "squad"}
        assert result["team"]["id"] == "t1"

    def test_get_team_requires_exactly_one(self):
        adapter = _adapter_with(fake_session([]))
        for params in ({}, {"name": "a", "id": "b"}):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute("twitch.get_team", params, _creds())
            assert exc.value.code == BAD_REQUEST

    def test_list_content_classification_labels(self):
        result, call = _run(
            "twitch.list_content_classification_labels",
            {"locale": "de-DE"},
            body={"data": [{"id": "Gambling"}]},
        )
        assert _path(call).endswith("/content_classification_labels")
        assert call.kwargs["params"] == {"locale": "de-DE"}
        assert result["labels"] == [{"id": "Gambling"}]

    def test_list_extension_live_channels(self):
        result, call = _run(
            "twitch.list_extension_live_channels",
            {"extension_id": "x1"},
            body={"data": [{"broadcaster_id": "b1"}], "pagination": "CUR"},
        )
        assert _path(call).endswith("/extensions/live")
        assert call.kwargs["params"] == {"extension_id": "x1", "first": "20"}
        assert result["channels"] == [{"broadcaster_id": "b1"}]
        assert result["cursor"] == "CUR"

    def test_get_released_extension(self):
        result, call = _run(
            "twitch.get_released_extension",
            {"extension_id": "x1", "extension_version": "1.2"},
            body={"data": [{"id": "x1", "version": "1.2"}]},
        )
        assert _path(call).endswith("/extensions/released")
        assert call.kwargs["params"] == {
            "extension_id": "x1",
            "extension_version": "1.2",
        }
        assert result["extension"]["version"] == "1.2"


class TestPaginationAndChatPin:
    @pytest.mark.parametrize(
        ("capability", "params", "as_me"),
        [
            ("twitch.list_top_games", {}, False),
            ("twitch.list_top_streams", {}, False),
            ("twitch.list_clips", {"broadcaster_id": "b1"}, False),
            ("twitch.list_videos", {"user_id": "b1"}, False),
            ("twitch.list_subscribers", {}, True),
            ("twitch.list_banned_users", {}, True),
            ("twitch.list_stream_markers", {}, True),
        ],
    )
    def test_before_cursor_forwarded(self, capability, params, as_me):
        run = _run_as_me if as_me else _run
        _, call = run(capability, {**params, "before": "PREV"}, body={"data": []})
        sent = call.kwargs["params"]
        pairs = sent.items() if isinstance(sent, dict) else sent
        assert ("before", "PREV") in list(pairs)

    def test_search_categories_paginates(self):
        result, call = _run(
            "twitch.search_categories",
            {"query": "chess", "after": "C1"},
            body={"data": [{"id": "g1"}], "pagination": {"cursor": "C2"}},
        )
        assert _path(call).endswith("/search/categories")
        assert call.kwargs["params"] == {"query": "chess", "first": "20", "after": "C1"}
        assert result == {"categories": [{"id": "g1"}], "cursor": "C2"}

    def test_list_game_videos(self):
        result, call = _run(
            "twitch.list_game_videos",
            {
                "game_id": "g1",
                "language": "en",
                "sort": "views",
                "first": 5,
                "after": "C1",
            },
            body={"data": [{"id": "v1"}], "pagination": {"cursor": "C2"}},
        )
        assert call.args[0] == "GET"
        assert _path(call).endswith("/videos")
        assert call.kwargs["params"] == {
            "game_id": "g1",
            "first": "5",
            "language": "en",
            "sort": "views",
            "after": "C1",
        }
        assert result == {"videos": [{"id": "v1"}], "cursor": "C2"}

    def test_list_game_videos_requires_game_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.list_game_videos", {}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestGuestStar:
    def test_get_settings_scrubs_browser_source_token(self):
        result, call = _run_as_me(
            "twitch.get_guest_star_settings",
            {"broadcaster_id": "b1"},
            body={
                "data": [
                    {
                        "slot_count": 4,
                        "group_layout": "TILED_LAYOUT",
                        "browser_source_token": "SECRET",
                    }
                ]
            },
        )
        assert call.args[0] == "GET"
        assert _path(call).endswith("/guest_star/channel_settings")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "moderator_id": "ME"}
        assert result == {"settings": {"slot_count": 4, "group_layout": "TILED_LAYOUT"}}

    def test_update_settings(self):
        result, call = _run_as_me(
            "twitch.update_guest_star_settings",
            {"slot_count": 6, "regenerate_browser_sources": False},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == "PUT"
        assert _path(call).endswith("/guest_star/channel_settings")
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert call.kwargs["json"] == {
            "slot_count": 6,
            "regenerate_browser_sources": False,
        }

    def test_update_settings_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("twitch.update_guest_star_settings", {}, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_get_session(self):
        result, call = _run_as_me(
            "twitch.get_guest_star_session",
            {"broadcaster_id": "b1"},
            body={"data": [{"id": "S1", "guests": [{"slot_id": "0"}]}]},
        )
        assert _path(call).endswith("/guest_star/session")
        assert call.kwargs["params"] == {"broadcaster_id": "b1", "moderator_id": "ME"}
        assert result["session"]["id"] == "S1"

    def test_get_session_none_active(self):
        result, _ = _run_as_me(
            "twitch.get_guest_star_session", {"broadcaster_id": "b1"}, body={"data": []}
        )
        assert result == {"session": None}

    def test_create_session(self):
        result, call = _run_as_me(
            "twitch.create_guest_star_session", {}, body={"data": [{"id": "S1"}]}
        )
        assert call.args[0] == "POST"
        assert _path(call).endswith("/guest_star/session")
        assert call.kwargs["params"] == {"broadcaster_id": "ME"}
        assert result["session"]["id"] == "S1"

    def test_end_session(self):
        result, call = _run_as_me(
            "twitch.end_guest_star_session",
            {"session_id": "S1"},
            body={"data": [{"id": "S1", "guests": []}]},
        )
        assert call.args[0] == "DELETE"
        assert _path(call).endswith("/guest_star/session")
        assert call.kwargs["params"] == {"broadcaster_id": "ME", "session_id": "S1"}
        assert result["session"]["id"] == "S1"

    def test_list_invites(self):
        result, call = _run_as_me(
            "twitch.list_guest_star_invites",
            {"broadcaster_id": "b1", "session_id": "S1"},
            body={"data": [{"user_id": "u1", "status": "READY"}]},
        )
        assert call.args[0] == "GET"
        assert _path(call).endswith("/guest_star/invites")
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "moderator_id": "ME",
            "session_id": "S1",
        }
        assert result == {"invites": [{"user_id": "u1", "status": "READY"}]}

    @pytest.mark.parametrize(
        ("capability", "method", "path", "params"),
        [
            (
                "twitch.send_guest_star_invite",
                "POST",
                "/guest_star/invites",
                {"guest_id": "u1"},
            ),
            (
                "twitch.delete_guest_star_invite",
                "DELETE",
                "/guest_star/invites",
                {"guest_id": "u1"},
            ),
            (
                "twitch.assign_guest_star_slot",
                "POST",
                "/guest_star/slot",
                {"guest_id": "u1", "slot_id": "2"},
            ),
            (
                "twitch.update_guest_star_slot",
                "PATCH",
                "/guest_star/slot",
                {"source_slot_id": "1", "destination_slot_id": "2"},
            ),
        ],
    )
    def test_session_calls(self, capability, method, path, params):
        result, call = _run_as_me(
            capability,
            {"broadcaster_id": "b1", "session_id": "S1", **params},
            status=204,
        )
        assert result == {"ok": True}
        assert call.args[0] == method
        assert _path(call).endswith(path)
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "session_id": "S1",
            "moderator_id": "ME",
            **params,
        }

    def test_delete_slot_with_reinvite(self):
        _, call = _run_as_me(
            "twitch.delete_guest_star_slot",
            {
                "broadcaster_id": "b1",
                "session_id": "S1",
                "guest_id": "u1",
                "slot_id": "1",
                "should_reinvite_guest": True,
            },
            status=204,
        )
        assert call.args[0] == "DELETE"
        assert _path(call).endswith("/guest_star/slot")
        assert call.kwargs["params"]["should_reinvite_guest"] == "true"
        assert call.kwargs["params"]["guest_id"] == "u1"

    def test_update_slot_settings(self):
        _, call = _run_as_me(
            "twitch.update_guest_star_slot_settings",
            {
                "broadcaster_id": "b1",
                "session_id": "S1",
                "slot_id": "1",
                "is_audio_enabled": False,
                "volume": 0,
            },
            status=204,
        )
        assert call.args[0] == "PATCH"
        assert _path(call).endswith("/guest_star/slot_settings")
        assert call.kwargs["params"] == {
            "broadcaster_id": "b1",
            "session_id": "S1",
            "slot_id": "1",
            "moderator_id": "ME",
            "is_audio_enabled": "false",
            "volume": "0",
        }

    def test_update_slot_settings_requires_a_setting(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.update_guest_star_slot_settings",
                {"broadcaster_id": "b1", "session_id": "S1", "slot_id": "1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_assign_slot_requires_slot_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "twitch.assign_guest_star_slot",
                {"broadcaster_id": "b1", "session_id": "S1", "guest_id": "u1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
