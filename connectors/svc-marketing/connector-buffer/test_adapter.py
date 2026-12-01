"""Tests for the Buffer adapter."""

import pytest

from adapter import BUFFER_GRAPHQL_URL, BufferAdapter
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"access_token": "buffer-test-token"}


def _gql(data=None, errors=None):
    body = {"data": data}
    if errors is not None:
        body["errors"] = errors
    return FakeResponse(200, json_body=body)


def _sent(session):
    call = session.request.call_args
    assert call[0][0] == "POST"
    assert call[0][1] == BUFFER_GRAPHQL_URL
    return call.kwargs["json"]


def _adapter(responses):
    session = fake_session(responses)
    http = HTTPClient(base_url=BUFFER_GRAPHQL_URL, session=session, max_retries=0)
    return BufferAdapter(http=http), session


class TestAuth:
    def test_missing_access_token_raises_invalid_token(self):
        adapter, _ = _adapter([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_account", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_bearer_header_set(self):
        adapter, session = _adapter([FakeResponse(200, json_body={})])
        adapter.execute("buffer.get_account", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer buffer-test-token"
        assert headers["Content-Type"] == "application/json"

    def test_expired_token_is_never_refreshed_by_the_adapter(self, monkeypatch):
        import requests

        refreshes = []
        monkeypatch.setattr(requests, "post", lambda *a, **kw: refreshes.append(a))
        adapter, session = _adapter(
            [
                _gql({"channel": {"id": "a", "service": "linkedin"}}),
                _gql({"channel": {"id": "b", "service": "linkedin"}}),
                _post_action("createPost", {"id": "p1"}),
                _post_action("createPost", {"id": "p2"}),
            ]
        )
        expired = {
            "access_token": "old",
            "refresh_token": "rt0",
            "expires_at": 1,
            "token_type": "bearer",
        }
        adapter.execute(
            "buffer.create_post",
            {"channel_ids": ["a", "b"], "text": "x", "link": "https://l.test"},
            expired,
        )
        assert refreshes == []
        sent = [
            c.kwargs["headers"]["Authorization"] for c in session.request.call_args_list
        ]
        assert sent == ["bearer old"] * 4
        assert expired["refresh_token"] == "rt0"


class TestErrors:
    def test_unknown_capability(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_401_invalid_token(self):
        adapter, _ = _adapter([FakeResponse(401)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_account", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        adapter, _ = _adapter([FakeResponse(404)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_channel", {"channel_id": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        adapter, _ = _adapter([FakeResponse(429)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_channels", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_upstream_error(self):
        adapter, _ = _adapter([FakeResponse(500)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_channels", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


def _sent_all(session):
    calls = session.request.call_args_list
    for call in calls:
        assert call[0][0] == "POST"
        assert call[0][1] == BUFFER_GRAPHQL_URL
    return [call.kwargs["json"] for call in calls]


def _post_action(root, post):
    return _gql({root: {"__typename": "PostActionSuccess", "post": post}})


ORGS = [{"id": "o1", "name": "Acme"}, {"id": "o2", "name": "Side"}]


class TestAccount:
    def test_get_account(self):
        account = {"id": "u1", "email": "a@b.com", "organizations": ORGS}
        adapter, session = _adapter([_gql({"account": account})])
        result = adapter.execute("buffer.get_account", {}, CREDS)
        assert result == {"account": account}
        query = _sent(session)["query"]
        assert query.startswith("query Account")
        assert "organizations {" in query

    def test_get_account_never_selects_connected_app_credentials(self):
        adapter, session = _adapter([_gql({"account": {"id": "u1"}})])
        adapter.execute("buffer.get_account", {}, CREDS)
        query = _sent(session)["query"]
        assert "connectedApps" not in query
        assert "clientId" not in query


class TestVerify:
    def test_success_issues_one_request(self):
        adapter, session = _adapter([_gql({"account": {"id": "a1"}})])
        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "buffer.get_account"
        assert session.request.call_count == 1
        assert "account" in _sent(session)["query"]

    def test_401_is_invalid_token_without_fallback(self):
        adapter, session = _adapter([FakeResponse(401, text="unauthorized")])
        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "buffer.get_account"
        )
        assert not cap.get("destructive")


class TestOrganizations:
    def test_list_organizations(self):
        adapter, session = _adapter([_gql({"account": {"organizations": ORGS}})])
        result = adapter.execute("buffer.list_organizations", {}, CREDS)
        assert result == {"organizations": ORGS}
        assert _sent(session)["query"].startswith("query Organizations")


class TestChannels:
    CHANNEL = {"id": "c1", "name": "acme", "service": "twitter"}

    def test_list_channels_with_org(self):
        adapter, session = _adapter([_gql({"channels": [self.CHANNEL]})])
        result = adapter.execute(
            "buffer.list_channels",
            {"organization_id": "o2", "is_locked": False},
            CREDS,
        )
        assert result == {"channels": [self.CHANNEL]}
        body = _sent(session)
        assert body["query"].startswith("query Channels")
        assert body["variables"] == {
            "input": {"organizationId": "o2", "filter": {"isLocked": False}}
        }

    def test_list_channels_defaults_to_first_org(self):
        adapter, session = _adapter(
            [
                _gql({"account": {"organizations": ORGS}}),
                _gql({"channels": [self.CHANNEL]}),
            ]
        )
        adapter.execute("buffer.list_channels", {}, CREDS)
        bodies = _sent_all(session)
        assert bodies[0]["query"].startswith("query Organizations")
        assert bodies[1]["variables"] == {"input": {"organizationId": "o1"}}

    def test_list_channels_without_org_raises(self):
        adapter, _ = _adapter([_gql({"account": {"organizations": []}})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_channels", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_channel_requires_id(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_channel", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_channel(self):
        adapter, session = _adapter([_gql({"channel": self.CHANNEL})])
        result = adapter.execute("buffer.get_channel", {"channel_id": "c1"}, CREDS)
        assert result == {"channel": self.CHANNEL}
        body = _sent(session)
        assert body["query"].startswith("query Channel(")
        assert body["variables"] == {"input": {"id": "c1"}}


class TestPosts:
    POST = {"id": "p1", "channelId": "c1", "status": "scheduled", "text": "hi"}

    def _page(self, posts, end=None):
        return _gql(
            {
                "posts": {
                    "edges": [{"node": p} for p in posts],
                    "pageInfo": {"hasNextPage": end is not None, "endCursor": end},
                }
            }
        )

    def test_list_posts_looks_up_org_and_defaults_to_scheduled(self):
        adapter, session = _adapter(
            [
                _gql({"channel": {"id": "c1", "organizationId": "o1"}}),
                self._page([self.POST], end="cur2"),
            ]
        )
        result = adapter.execute("buffer.list_posts", {"channel_id": "c1"}, CREDS)
        assert result == {"posts": [self.POST], "cursor": "cur2"}
        lookup, page = _sent_all(session)
        assert lookup["query"].startswith("query ChannelService")
        assert page["query"].startswith("query Posts(")
        assert page["variables"] == {
            "input": {
                "organizationId": "o1",
                "filter": {"channelIds": ["c1"], "status": ["scheduled"]},
                "sort": [{"field": "dueAt", "direction": "asc"}],
            },
            "first": 25,
        }

    def test_list_posts_sent_with_org_cursor_and_clamped_limit(self):
        adapter, session = _adapter([self._page([])])
        result = adapter.execute(
            "buffer.list_posts",
            {
                "channel_id": "c1",
                "organization_id": "o1",
                "status": "sent",
                "limit": 500,
                "cursor": "abc",
            },
            CREDS,
        )
        assert result == {"posts": [], "cursor": None}
        variables = _sent(session)["variables"]
        assert variables["first"] == 100
        assert variables["after"] == "abc"
        assert variables["input"]["sort"] == [
            {"field": "createdAt", "direction": "desc"}
        ]

    def test_list_posts_unknown_channel(self):
        adapter, _ = _adapter([_gql({"channel": {}})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_posts", {"channel_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_post(self):
        adapter, session = _adapter([_gql({"post": self.POST})])
        result = adapter.execute("buffer.get_post", {"post_id": "p1"}, CREDS)
        assert result == {"post": self.POST}
        body = _sent(session)
        assert body["query"].startswith("query Post(")
        assert body["variables"] == {"input": {"id": "p1"}}

    def test_create_post_requires_channel_ids(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.create_post", {"text": "hi"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_post_requires_text(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.create_post", {"channel_ids": ["c1"]}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_post_fans_out_one_mutation_per_channel(self):
        adapter, session = _adapter(
            [
                _post_action("createPost", {"id": "p1"}),
                _post_action("createPost", {"id": "p2"}),
            ]
        )
        result = adapter.execute(
            "buffer.create_post",
            {
                "channel_ids": ["c1", "c2"],
                "text": "Hello",
                "scheduled_at": "2026-11-01T10:00:00Z",
                "media": [
                    {"url": "https://x/img.png", "alt_text": "logo"},
                    {"url": "https://x/clip.mp4?sig=1"},
                ],
                "tags": ["t1"],
            },
            CREDS,
        )
        assert result == {"posts": [{"id": "p1"}, {"id": "p2"}]}
        first, second = _sent_all(session)
        assert first["query"].startswith("mutation CreatePost")
        assert first["variables"]["input"] == {
            "channelId": "c1",
            "mode": "customScheduled",
            "schedulingType": "automatic",
            "text": "Hello",
            "dueAt": "2026-11-01T10:00:00Z",
            "assets": [
                {
                    "image": {
                        "url": "https://x/img.png",
                        "metadata": {"altText": "logo"},
                    }
                },
                {"video": {"url": "https://x/clip.mp4?sig=1"}},
            ],
            "tagIds": ["t1"],
        }
        assert second["variables"]["input"]["channelId"] == "c2"

    def test_create_post_modes(self):
        adapter, session = _adapter(
            [
                _post_action("createPost", {"id": "p1"}),
                _post_action("createPost", {"id": "p2"}),
                _post_action("createPost", {"id": "p3"}),
            ]
        )
        for params in (
            {"now": True},
            {},
            {"mode": "shareNext", "save_to_draft": True, "needs_approval": True},
        ):
            adapter.execute(
                "buffer.create_post",
                {"channel_ids": ["c1"], "text": "x", **params},
                CREDS,
            )
        inputs = [body["variables"]["input"] for body in _sent_all(session)]
        assert [i["mode"] for i in inputs] == ["shareNow", "addToQueue", "shareNext"]
        assert inputs[2]["saveToDraft"] is True
        assert inputs[2]["needsApproval"] is True

    def test_create_post_custom_mode_needs_time(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_post",
                {"channel_ids": ["c1"], "text": "x", "mode": "customScheduled"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_post_per_network_text_link_and_thread(self):
        adapter, session = _adapter(
            [
                _gql({"channel": {"id": "c1", "service": "linkedin"}}),
                _gql({"channel": {"id": "c2", "service": "twitter"}}),
                _post_action("createPost", {"id": "p1"}),
                _post_action("createPost", {"id": "p2"}),
            ]
        )
        adapter.execute(
            "buffer.create_post",
            {
                "channel_ids": ["c1", "c2"],
                "text": "Base",
                "linkedin_text": "Long LinkedIn body",
                "link": "https://acme.test/launch",
                "twitter_thread": [{"text": "Reply 1"}],
            },
            CREDS,
        )
        bodies = _sent_all(session)
        assert bodies[0]["query"].startswith("query ChannelService")
        linkedin = bodies[2]["variables"]["input"]
        twitter = bodies[3]["variables"]["input"]
        assert linkedin["text"] == "Long LinkedIn body"
        assert linkedin["metadata"] == {
            "linkedin": {"linkAttachment": {"url": "https://acme.test/launch"}}
        }
        assert twitter["text"] == "Base\n\nhttps://acme.test/launch"
        assert twitter["metadata"] == {
            "twitter": {
                "thread": [
                    {"text": "Base\n\nhttps://acme.test/launch", "assets": []},
                    {"text": "Reply 1", "assets": []},
                ]
            }
        }

    def test_create_post_facebook_link_card_sets_post_type(self):
        adapter, session = _adapter(
            [
                _gql({"channel": {"id": "c1", "service": "facebook"}}),
                _post_action("createPost", {"id": "p1"}),
            ]
        )
        adapter.execute(
            "buffer.create_post",
            {"channel_ids": ["c1"], "text": "hi", "link": "https://l.test"},
            CREDS,
        )
        post_input = _sent_all(session)[1]["variables"]["input"]
        assert post_input["text"] == "hi"
        assert post_input["metadata"] == {
            "facebook": {"linkAttachment": {"url": "https://l.test"}, "type": "post"}
        }

    def test_create_post_link_with_media_goes_in_text(self):
        adapter, session = _adapter(
            [
                _gql({"channel": {"id": "c1", "service": "facebook"}}),
                _post_action("createPost", {"id": "p1"}),
            ]
        )
        adapter.execute(
            "buffer.create_post",
            {
                "channel_ids": ["c1"],
                "text": "hi",
                "link": "https://l.test",
                "media": [{"url": "https://cdn.test/a.png"}],
            },
            CREDS,
        )
        post_input = _sent_all(session)[1]["variables"]["input"]
        assert post_input["text"] == "hi\n\nhttps://l.test"
        assert "metadata" not in post_input

    def test_create_post_partial_failure_names_created_posts(self):
        adapter, _ = _adapter(
            [
                _post_action("createPost", {"id": "p1"}),
                _gql(
                    {
                        "createPost": {
                            "__typename": "LimitReachedError",
                            "message": "Queue is full",
                        }
                    }
                ),
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_post", {"channel_ids": ["c1", "c2"], "text": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "Queue is full" in exc.value.message
        assert "already created: p1" in exc.value.message
        assert exc.value.retryable is False

    def test_update_post_requires_at_least_one_field(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.update_post", {"post_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_post(self):
        adapter, session = _adapter([_post_action("editPost", self.POST)])
        result = adapter.execute(
            "buffer.update_post",
            {
                "post_id": "p1",
                "text": "new",
                "scheduled_at": "2026-11-02T09:00:00Z",
                "media": [],
            },
            CREDS,
        )
        assert result == {"post": self.POST}
        body = _sent(session)
        assert body["query"].startswith("mutation EditPost")
        assert body["variables"]["input"] == {
            "id": "p1",
            "text": "new",
            "mode": "customScheduled",
            "dueAt": "2026-11-02T09:00:00Z",
            "assets": [],
        }

    def test_update_post_link_appends_to_current_text(self):
        adapter, session = _adapter(
            [
                _gql(
                    {"post": {"id": "p1", "channelService": "twitter", "text": "Old"}}
                ),
                _post_action("editPost", self.POST),
            ]
        )
        adapter.execute(
            "buffer.update_post", {"post_id": "p1", "link": "https://a.test"}, CREDS
        )
        lookup, edit = _sent_all(session)
        assert lookup["query"].startswith("query PostService")
        assert edit["variables"]["input"] == {
            "id": "p1",
            "text": "Old\n\nhttps://a.test",
        }

    def test_update_post_link_on_post_with_media_goes_in_text(self):
        current = {
            "id": "p1",
            "channelService": "linkedin",
            "text": "Old",
            "assets": [{"type": "image"}],
        }
        adapter, session = _adapter(
            [_gql({"post": current}), _post_action("editPost", self.POST)]
        )
        adapter.execute(
            "buffer.update_post", {"post_id": "p1", "link": "https://a.test"}, CREDS
        )
        lookup, edit = _sent_all(session)
        assert "assets { type }" in lookup["query"]
        assert edit["variables"]["input"] == {
            "id": "p1",
            "text": "Old\n\nhttps://a.test",
        }

    def test_update_post_link_card_when_media_is_cleared(self):
        current = {
            "id": "p1",
            "channelService": "linkedin",
            "text": "Old",
            "assets": [{"type": "image"}],
        }
        adapter, session = _adapter(
            [_gql({"post": current}), _post_action("editPost", self.POST)]
        )
        adapter.execute(
            "buffer.update_post",
            {"post_id": "p1", "link": "https://a.test", "media": []},
            CREDS,
        )
        edit = _sent_all(session)[1]["variables"]["input"]
        assert edit["assets"] == []
        assert edit["metadata"] == {
            "linkedin": {"linkAttachment": {"url": "https://a.test"}}
        }

    def test_delete_post(self):
        adapter, session = _adapter(
            [_gql({"deletePost": {"__typename": "DeletePostSuccess", "id": "p1"}})]
        )
        result = adapter.execute("buffer.delete_post", {"post_id": "p1"}, CREDS)
        assert result == {"ok": True, "post_id": "p1"}
        body = _sent(session)
        assert body["query"].startswith("mutation DeletePost")
        assert body["variables"] == {"input": {"id": "p1"}}

    def test_delete_post_error(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "deletePost": {
                            "__typename": "VoidMutationError",
                            "message": "Sent posts cannot be deleted",
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.delete_post", {"post_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "Sent posts cannot be deleted"


class TestShareAndApprovals:
    def test_share_now(self):
        post = {"id": "p1", "sentAt": None, "status": "sending"}
        adapter, session = _adapter([_post_action("editPost", post)])
        result = adapter.execute("buffer.share_now", {"post_id": "p1"}, CREDS)
        assert result == {"ok": True, "post_id": "p1", "sent_at": None, "post": post}
        assert _sent(session)["variables"]["input"] == {"id": "p1", "mode": "shareNow"}

    def test_move_to_top(self):
        adapter, session = _adapter(
            [
                _post_action(
                    "movePostInQueue", {"id": "p1", "dueAt": "2026-11-01T08:00Z"}
                )
            ]
        )
        result = adapter.execute("buffer.move_to_top", {"post_id": "p1"}, CREDS)
        assert result == {
            "ok": True,
            "post_id": "p1",
            "scheduled_at": "2026-11-01T08:00Z",
        }
        body = _sent(session)
        assert body["query"].startswith("mutation MovePostInQueue")
        assert body["variables"]["input"] == {"id": "p1", "position": "top"}

    def test_move_to_bottom(self):
        adapter, session = _adapter(
            [
                _post_action(
                    "movePostInQueue", {"id": "p1", "dueAt": "2026-11-09T08:00Z"}
                )
            ]
        )
        result = adapter.execute("buffer.move_to_bottom", {"post_id": "p1"}, CREDS)
        assert result["scheduled_at"] == "2026-11-09T08:00Z"
        assert _sent(session)["variables"]["input"] == {
            "id": "p1",
            "position": "bottom",
        }

    def test_approve_post_is_unsupported_without_a_request(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.approve_post", {"post_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "cannot approve" in exc.value.message
        session.request.assert_not_called()

    def test_request_approval(self):
        adapter, session = _adapter(
            [_post_action("editPost", {"id": "p1", "status": "needs_approval"})]
        )
        result = adapter.execute("buffer.request_approval", {"post_id": "p1"}, CREDS)
        assert result == {"ok": True, "post_id": "p1", "status": "needs_approval"}
        assert _sent(session)["variables"]["input"] == {
            "id": "p1",
            "approvalChange": "request",
        }

    def test_revert_approval_request(self):
        adapter, session = _adapter(
            [_post_action("editPost", {"id": "p1", "status": "draft"})]
        )
        result = adapter.execute(
            "buffer.revert_approval_request", {"post_id": "p1"}, CREDS
        )
        assert result["status"] == "draft"
        assert _sent(session)["variables"]["input"] == {
            "id": "p1",
            "approvalChange": "revert",
        }


class TestPostingSchedule:
    def test_get_posting_schedule(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "channel": {
                            "id": "c1",
                            "timezone": "Europe/Oslo",
                            "postingSchedule": [
                                {"day": "mon", "times": ["09:00"], "paused": False},
                                {"day": "sun", "times": [], "paused": True},
                            ],
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.get_posting_schedule", {"channel_id": "c1"}, CREDS
        )
        assert result == {
            "timezone": "Europe/Oslo",
            "schedules": [
                {"days": ["mon"], "times": ["09:00"], "paused": False},
                {"days": ["sun"], "times": [], "paused": True},
            ],
        }
        body = _sent(session)
        assert body["query"].startswith("query PostingSchedule")
        assert body["variables"] == {"input": {"id": "c1"}}

    def test_update_posting_schedule_is_unsupported(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.update_posting_schedule",
                {"channel_id": "c1", "schedules": [{"days": ["mon"], "times": []}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestTagsAnalyticsIdeas:
    def test_list_tags_requires_org(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_tags", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_tags(self):
        tag = {"id": "t1", "name": "Launch", "color": "#F523F1"}
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "tagsV2": {
                            "totalCount": 1,
                            "edges": [{"node": tag}],
                            "pageInfo": {"hasNextPage": False, "endCursor": "x"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_tags", {"organization_id": "o1", "is_locked": False}, CREDS
        )
        assert result == {"tags": [tag], "cursor": None, "total_count": 1}
        body = _sent(session)
        assert body["query"].startswith("query Tags")
        assert body["variables"] == {
            "input": {"organizationId": "o1", "filter": {"isLocked": False}},
            "first": 100,
        }

    def test_list_post_analytics(self):
        post = {"id": "p1", "metrics": [{"type": "reactions", "value": 3.0}]}
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "posts": {
                            "edges": [{"node": post}],
                            "pageInfo": {"hasNextPage": True, "endCursor": "n"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_post_analytics",
            {
                "channel_id": "c1",
                "organization_id": "o1",
                "sent_after": "2026-01-01T00:00:00Z",
                "sent_before": "2026-02-01T00:00:00Z",
                "limit": 10,
            },
            CREDS,
        )
        assert result == {"posts": [post], "cursor": "n"}
        body = _sent(session)
        assert body["query"].startswith("query PostsWithMetrics")
        assert "metrics { type name unit value }" in body["query"]
        assert body["variables"] == {
            "input": {
                "organizationId": "o1",
                "filter": {
                    "channelIds": ["c1"],
                    "status": ["sent"],
                    "dueAt": {
                        "start": "2026-01-01T00:00:00Z",
                        "end": "2026-02-01T00:00:00Z",
                    },
                },
                "sort": [{"field": "dueAt", "direction": "desc"}],
            },
            "first": 10,
        }

    def test_list_post_analytics_keeps_posts_when_metrics_denied(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "posts": {
                            "edges": [{"node": {"id": "p1", "metrics": None}}],
                            "pageInfo": {"hasNextPage": False},
                        }
                    },
                    [{"message": "insightsRead required"}],
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_post_analytics",
            {"channel_id": "c1", "organization_id": "o1"},
            CREDS,
        )
        assert result["posts"] == [{"id": "p1", "metrics": None}]

    def test_list_ideas(self):
        idea = {"id": "i1", "content": {"text": "Blog idea"}}
        adapter, session = _adapter(
            [
                _gql({"account": {"organizations": ORGS}}),
                _gql(
                    {
                        "ideas": {
                            "edges": [{"node": idea}],
                            "pageInfo": {"hasNextPage": False},
                        }
                    }
                ),
            ]
        )
        result = adapter.execute(
            "buffer.list_ideas",
            {"group_ids": ["g1"], "tag_ids": ["t1"], "cursor": "c"},
            CREDS,
        )
        assert result == {"ideas": [idea], "cursor": None}
        page = _sent_all(session)[1]
        assert page["query"].startswith("query Ideas")
        assert page["variables"] == {
            "input": {
                "organizationId": "o1",
                "groupFilter": {"groups": ["g1"]},
                "tagsFilter": {"in": ["t1"]},
            },
            "first": 25,
            "after": "c",
        }

    def test_create_idea_requires_fields(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.create_idea", {"organization_id": "o1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_idea_resolves_tags(self):
        idea = {"id": "i1", "content": {"text": "Draft"}}
        adapter, session = _adapter(
            [
                _gql({"tag": {"id": "t1", "name": "Launch", "color": "#F523F1"}}),
                _gql({"createIdea": {"__typename": "Idea", **idea}}),
            ]
        )
        result = adapter.execute(
            "buffer.create_idea",
            {
                "organization_id": "o1",
                "content": "Draft",
                "title": "T",
                "media_urls": ["https://x/a.png", "https://x/b.GIF"],
                "tags": ["t1"],
                "group_id": "g1",
            },
            CREDS,
        )
        assert result == {"idea": idea}
        tag_lookup, create = _sent_all(session)
        assert tag_lookup["query"].startswith("query Tag(")
        assert create["query"].startswith("mutation CreateIdea")
        assert create["variables"]["input"] == {
            "organizationId": "o1",
            "content": {
                "text": "Draft",
                "title": "T",
                "media": [
                    {"url": "https://x/a.png", "type": "image"},
                    {"url": "https://x/b.GIF", "type": "gif"},
                ],
                "tags": [{"id": "t1", "name": "Launch", "color": "#F523F1"}],
            },
            "group": {"groupId": "g1"},
        }

    def test_create_idea_response_wrapper_and_error(self):
        idea = {"id": "i2"}
        adapter, _ = _adapter(
            [
                _gql({"createIdea": {"__typename": "IdeaResponse", "idea": idea}}),
                _gql(
                    {
                        "createIdea": {
                            "__typename": "LimitReachedError",
                            "message": "Idea limit reached",
                        }
                    }
                ),
            ]
        )
        params = {"organization_id": "o1", "content": "x"}
        assert adapter.execute("buffer.create_idea", params, CREDS) == {"idea": idea}
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.create_idea", params, CREDS)
        assert exc.value.message == "Idea limit reached"


class TestInstagramAudio:
    AUDIO = {"id": "a1", "title": "Song", "type": "music", "duration": 30000}

    def test_get_instagram_audio(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "instagramAudio": {
                            "__typename": "InstagramAudioSuccess",
                            "audio": self.AUDIO,
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.get_instagram_audio",
            {"channel_id": "c1", "audio_id": "a1"},
            CREDS,
        )
        assert result == {"audio": self.AUDIO}
        body = _sent(session)
        assert body["query"].startswith("query InstagramAudio(")
        assert body["variables"] == {"input": {"channelId": "c1", "audioId": "a1"}}

    def test_list_instagram_audio_catalog(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "instagramAudioCatalog": {
                            "__typename": "InstagramAudioCatalogSuccess",
                            "audio": [self.AUDIO],
                            "failedAudioTypes": ["originalSound"],
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_instagram_audio_catalog", {"channel_id": "c1"}, CREDS
        )
        assert result == {
            "audio": [self.AUDIO],
            "failed_audio_types": ["originalSound"],
        }
        body = _sent(session)
        assert body["query"].startswith("query InstagramAudioCatalog")
        assert body["variables"] == {"input": {"channelId": "c1"}}

    def test_search_instagram_audio_catalog(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "searchInstagramAudioCatalog": {
                            "__typename": "InstagramAudioCatalogSuccess",
                            "audio": [],
                            "failedAudioTypes": [],
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.search_instagram_audio_catalog",
            {"channel_id": "c1", "query": "lofi"},
            CREDS,
        )
        assert result == {"audio": [], "failed_audio_types": []}
        body = _sent(session)
        assert body["query"].startswith("query SearchInstagramAudioCatalog")
        assert body["variables"] == {"input": {"channelId": "c1", "query": "lofi"}}

    def test_search_instagram_audio(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "searchInstagramAudio": {
                            "__typename": "SearchInstagramAudioSuccess",
                            "audio": [self.AUDIO],
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.search_instagram_audio",
            {"channel_id": "c1", "audio_type": "music", "query": "song"},
            CREDS,
        )
        assert result == {"audio": [self.AUDIO]}
        body = _sent(session)
        assert body["query"].startswith("query SearchInstagramAudio(")
        assert body["variables"] == {
            "input": {"channelId": "c1", "audioType": "music", "query": "song"}
        }

    def test_list_trending_instagram_audio(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "trendingInstagramAudio": {
                            "__typename": "SearchInstagramAudioSuccess",
                            "audio": [self.AUDIO],
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_trending_instagram_audio",
            {"channel_id": "c1", "audio_type": "originalSound"},
            CREDS,
        )
        assert result == {"audio": [self.AUDIO]}
        body = _sent(session)
        assert body["query"].startswith("query TrendingInstagramAudio")
        assert body["variables"] == {
            "input": {"channelId": "c1", "audioType": "originalSound"}
        }

    def test_channel_refresh_required(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "instagramAudioCatalog": {
                            "__typename": "ChannelRefreshRequired",
                            "message": "Reconnect with Facebook Login",
                            "channelIds": ["c1"],
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.list_instagram_audio_catalog", {"channel_id": "c1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "Reconnect with Facebook Login"


class TestGraphQLTransport:
    def test_bearer_header_and_endpoint(self):
        adapter, session = _adapter([_gql({"ideaGroups": []})])
        adapter.execute("buffer.list_idea_groups", {"organization_id": "o1"}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer buffer-test-token"
        assert _sent(session)["query"].startswith("query IdeaGroups")

    def test_errors_with_null_root_map_to_not_found(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {"tag": None},
                    [{"message": "Tag not found", "extensions": {"code": "NOT_FOUND"}}],
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_tag", {"tag_id": "t9"}, CREDS)
        assert exc.value.code == NOT_FOUND
        assert "Tag not found" in exc.value.message

    def test_unauthorized_maps_to_invalid_token(self):
        adapter, _ = _adapter(
            [_gql(None, [{"message": "no", "extensions": {"code": "UNAUTHORIZED"}}])]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_idea_groups", {"organization_id": "o1"}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_forbidden_maps_to_bad_request(self):
        adapter, _ = _adapter(
            [_gql(None, [{"message": "no", "extensions": {"code": "FORBIDDEN"}}])]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_idea_groups", {"organization_id": "o1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_unauthorized_tag_lookup_maps_to_not_found(self):
        denied = [{"message": "no access", "extensions": {"code": "UNAUTHORIZED"}}]
        adapter, _ = _adapter([_gql({"tag": None}, denied)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_tag", {"tag_id": "foreign"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_unauthorized_tag_in_create_idea_maps_to_not_found(self):
        denied = [{"message": "no access", "extensions": {"code": "UNAUTHORIZED"}}]
        adapter, session = _adapter([_gql({"tag": None}, denied)])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_idea",
                {"organization_id": "o1", "content": "x", "tags": ["foreign"]},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_rate_limit_is_retryable(self):
        adapter, _ = _adapter(
            [
                _gql(
                    None,
                    [
                        {
                            "message": "slow",
                            "extensions": {"code": "RATE_LIMIT_EXCEEDED"},
                        }
                    ],
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.list_idea_groups", {"organization_id": "o1"}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_warnings_ignored_when_data_present(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "ideaGroups": [
                            {"id": "g1", "name": "Backlog", "isLocked": False}
                        ]
                    },
                    [{"message": "deprecated field"}],
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_idea_groups", {"organization_id": "o1"}, CREDS
        )
        assert result["idea_groups"][0]["id"] == "g1"


class TestConfigurationAndLimits:
    def test_get_configuration(self):
        channels = [
            {
                "channelId": "c1",
                "service": "linkedin",
                "channelType": "page",
                "authorizationStatus": [{"feature": "posting", "status": "ok"}],
            }
        ]
        adapter, session = _adapter([_gql({"configuration": {"channels": channels}})])
        result = adapter.execute(
            "buffer.get_configuration", {"organization_id": "o1"}, CREDS
        )
        assert result["channels"] == channels
        sent = _sent(session)
        assert "configuration(input: $input)" in sent["query"]
        assert sent["variables"] == {"input": {"organizationId": "o1"}}

    def test_get_daily_posting_limits(self):
        limits = [
            {
                "channelId": "c1",
                "isAtLimit": False,
                "limit": 50,
                "scheduled": 2,
                "sent": 1,
            }
        ]
        adapter, session = _adapter([_gql({"dailyPostingLimits": limits})])
        result = adapter.execute(
            "buffer.get_daily_posting_limits",
            {"channel_ids": ["c1"], "date": "2026-11-01T09:00:00Z"},
            CREDS,
        )
        assert result["limits"] == limits
        assert _sent(session)["variables"]["input"] == {
            "channelIds": ["c1"],
            "date": "2026-11-01T09:00:00Z",
        }

    def test_get_daily_posting_limits_requires_channels(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_daily_posting_limits", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_daily_posting_limits_rejects_empty_channel_list(self):
        adapter, session = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.get_daily_posting_limits", {"channel_ids": []}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestTagsGraphQL:
    TAG = {
        "id": "t1",
        "name": "Launch",
        "color": "#F523F1",
        "colorName": None,
        "isLocked": False,
    }

    def test_get_tag(self):
        adapter, session = _adapter([_gql({"tag": self.TAG})])
        result = adapter.execute("buffer.get_tag", {"tag_id": "t1"}, CREDS)
        assert result["tag"]["name"] == "Launch"
        assert _sent(session)["variables"] == {"input": {"id": "t1"}}

    def test_create_tag(self):
        adapter, session = _adapter(
            [_gql({"createTag": {"__typename": "TagActionSuccess", "tag": self.TAG}})]
        )
        result = adapter.execute(
            "buffer.create_tag",
            {"organization_id": "o1", "name": "Launch", "color": "#F523F1"},
            CREDS,
        )
        assert result["tag"]["id"] == "t1"
        sent = _sent(session)
        assert sent["query"].startswith("mutation CreateTag")
        assert sent["variables"]["input"] == {
            "organizationId": "o1",
            "tag": {"name": "Launch", "color": "#F523F1"},
        }

    def test_create_tag_duplicate_is_bad_request(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "createTag": {
                            "__typename": "DuplicateError",
                            "message": "Tag name already exists",
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_tag",
                {"organization_id": "o1", "name": "Launch", "color": "#F523F1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "already exists" in exc.value.message

    def test_update_tag(self):
        adapter, session = _adapter(
            [_gql({"updateTag": {"__typename": "TagActionSuccess", "tag": self.TAG}})]
        )
        adapter.execute(
            "buffer.update_tag",
            {"tag_id": "t1", "name": "Launch", "color": "#000000"},
            CREDS,
        )
        assert _sent(session)["variables"]["input"] == {
            "id": "t1",
            "tag": {"name": "Launch", "color": "#000000"},
        }

    def test_update_tag_requires_color(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.update_tag", {"tag_id": "t1", "name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_tag(self):
        adapter, session = _adapter(
            [_gql({"deleteTag": {"__typename": "DeleteTagActionSuccess", "id": "t1"}})]
        )
        result = adapter.execute("buffer.delete_tag", {"tag_id": "t1"}, CREDS)
        assert result == {"ok": True, "tag_id": "t1"}
        assert _sent(session)["query"].startswith("mutation DeleteTag")


class TestSnippets:
    SNIPPET = {"id": "s1", "name": "Launch", "text": "#launch #saas"}

    def test_list_snippets_flattens_connection(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "snippets": {
                            "edges": [{"node": self.SNIPPET}],
                            "pageInfo": {"hasNextPage": True, "endCursor": "abc"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_snippets",
            {"organization_id": "o1", "limit": 500, "cursor": "prev"},
            CREDS,
        )
        assert result == {"snippets": [self.SNIPPET], "cursor": "abc"}
        assert _sent(session)["variables"] == {
            "input": {"organizationId": "o1"},
            "first": 100,
            "after": "prev",
        }

    def test_list_snippets_last_page_has_no_cursor(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "snippets": {
                            "edges": [],
                            "pageInfo": {"hasNextPage": False, "endCursor": "zzz"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_snippets", {"organization_id": "o1"}, CREDS
        )
        assert result["cursor"] is None

    def test_create_snippet(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "createSnippet": {
                            "__typename": "CreateSnippetSuccess",
                            "snippet": self.SNIPPET,
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.create_snippet",
            {"organization_id": "o1", "name": "Launch", "text": "#launch #saas"},
            CREDS,
        )
        assert result["snippet"]["id"] == "s1"
        assert _sent(session)["variables"]["input"] == {
            "organizationId": "o1",
            "name": "Launch",
            "text": "#launch #saas",
        }

    def test_create_snippet_void_error(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "createSnippet": {
                            "__typename": "VoidMutationError",
                            "message": "Name is too long",
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_snippet",
                {"organization_id": "o1", "name": "x" * 500, "text": "#a"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == "Name is too long"

    def test_update_snippet(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "updateSnippet": {
                            "__typename": "UpdateSnippetSuccess",
                            "snippet": self.SNIPPET,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.update_snippet",
            {"organization_id": "o1", "snippet_id": "s1", "name": "N", "text": "#t"},
            CREDS,
        )
        assert _sent(session)["variables"]["input"] == {
            "id": "s1",
            "organizationId": "o1",
            "name": "N",
            "text": "#t",
        }

    def test_delete_snippet(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "deleteSnippet": {
                            "__typename": "DeleteSnippetSuccess",
                            "id": "s1",
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.delete_snippet",
            {"organization_id": "o1", "snippet_id": "s1"},
            CREDS,
        )
        assert result == {"ok": True, "snippet_id": "s1"}
        assert _sent(session)["variables"]["input"] == {
            "id": "s1",
            "organizationId": "o1",
        }


class TestContentItems:
    ITEM = {
        "id": "ci1",
        "organizationId": "o1",
        "title": "Launch",
        "body": {"__typename": "PostContent", "posts": [{"id": "p1"}]},
    }

    def test_get_content_item(self):
        adapter, session = _adapter([_gql({"contentItem": self.ITEM})])
        result = adapter.execute(
            "buffer.get_content_item", {"content_item_id": "ci1"}, CREDS
        )
        assert result["content_item"]["id"] == "ci1"
        assert _sent(session)["variables"] == {"input": {"id": "ci1"}}

    def test_list_content_items_filters_and_sort(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "contentItems": {
                            "totalCount": 1,
                            "edges": [{"node": self.ITEM}],
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_content_items",
            {
                "organization_id": "o1",
                "status": "postContent",
                "tag_ids": ["t1"],
                "target_after": "2026-11-01T00:00:00Z",
                "sort_by": "targetDate",
                "sort_direction": "asc",
                "limit": 10,
            },
            CREDS,
        )
        assert result == {
            "content_items": [self.ITEM],
            "cursor": None,
            "total_count": 1,
        }
        variables = _sent(session)["variables"]
        assert variables["first"] == 10
        assert variables["input"] == {
            "organizationId": "o1",
            "filter": {
                "contentStatus": "postContent",
                "tags": {"in": ["t1"]},
                "targetDate": {"range": {"start": "2026-11-01T00:00:00Z"}},
            },
            "sort": [{"field": "targetDate", "direction": "asc"}],
        }

    def test_create_content_item_maps_posts(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "createContentItem": {
                            "__typename": "CreateContentItemSuccess",
                            "content": self.ITEM,
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.create_content_item",
            {
                "organization_id": "o1",
                "title": "Launch",
                "tag_ids": ["t1"],
                "target_date": "2026-11-02T09:00:00Z",
                "posts": [
                    {"channel_id": "c1", "text": "Long version"},
                    {
                        "channel_id": "c2",
                        "text": "Short",
                        "mode": "customScheduled",
                        "due_at": "2026-11-02T09:00:00Z",
                        "assets": [
                            {
                                "type": "image",
                                "url": "https://example.com/a.png",
                                "alt_text": "Logo",
                            }
                        ],
                    },
                ],
            },
            CREDS,
        )
        assert result["content_item"]["id"] == "ci1"
        item_input = _sent(session)["variables"]["input"]
        assert item_input["organizationId"] == "o1"
        assert item_input["title"] == "Launch"
        assert item_input["tagIds"] == ["t1"]
        assert item_input["targetDate"] == "2026-11-02T09:00:00Z"
        assert item_input["posts"][0] == {
            "channelId": "c1",
            "mode": "addToQueue",
            "schedulingType": "automatic",
            "assets": [],
            "text": "Long version",
        }
        assert item_input["posts"][1]["dueAt"] == "2026-11-02T09:00:00Z"
        assert item_input["posts"][1]["assets"] == [
            {
                "image": {
                    "url": "https://example.com/a.png",
                    "metadata": {"altText": "Logo"},
                }
            }
        ]

    def test_create_content_item_custom_schedule_needs_due_at(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_content_item",
                {
                    "organization_id": "o1",
                    "posts": [{"channel_id": "c1", "mode": "customScheduled"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_content_item_failure_lists_channel_errors(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "createContentItem": {
                            "__typename": "CreateContentItemFailure",
                            "message": "Validation failed",
                            "errors": [
                                {"channelId": "c2", "message": "Text too long"},
                                {"message": "Tag not found"},
                            ],
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_content_item",
                {"organization_id": "o1", "posts": [{"channel_id": "c2"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.message == (
            "Validation failed (c2: Text too long; Tag not found)"
        )

    def test_create_content_item_draft_sets_correlation_id(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "createContentItemDraft": {
                            "__typename": "CreateContentItemDraftSuccess",
                            "contentItem": self.ITEM,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.create_content_item_draft",
            {
                "organization_id": "o1",
                "text": "Idea",
                "assets": [
                    {
                        "type": "document",
                        "url": "https://example.com/deck.pdf",
                        "title": "Deck",
                        "thumbnail_url": "https://example.com/deck.png",
                    }
                ],
            },
            CREDS,
        )
        item_input = _sent(session)["variables"]["input"]
        assert len(item_input["correlationId"]) == 36
        assert item_input["draft"] == {
            "text": "Idea",
            "aiAssisted": False,
            "assets": [
                {
                    "document": {
                        "url": "https://example.com/deck.pdf",
                        "title": "Deck",
                        "thumbnailUrl": "https://example.com/deck.png",
                    }
                }
            ],
        }

    def test_create_content_item_draft_keeps_given_correlation_id(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "createContentItemDraft": {
                            "__typename": "CreateContentItemDraftSuccess",
                            "contentItem": self.ITEM,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.create_content_item_draft",
            {"organization_id": "o1", "text": "Idea", "correlation_id": "fixed-id"},
            CREDS,
        )
        assert _sent(session)["variables"]["input"]["correlationId"] == "fixed-id"

    def test_create_content_item_draft_needs_text_or_assets(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_content_item_draft", {"organization_id": "o1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_draft_rejects_unknown_asset_type(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_content_item_draft",
                {
                    "organization_id": "o1",
                    "assets": [{"type": "gif", "url": "https://example.com/a.gif"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_content_item(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "updateContentItem": {
                            "__typename": "UpdateContentItemSuccess",
                            "contentItem": self.ITEM,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.update_content_item",
            {"content_item_id": "ci1", "title": "New"},
            CREDS,
        )
        assert _sent(session)["variables"]["input"] == {"id": "ci1", "title": "New"}

    def test_update_content_item_requires_a_field(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.update_content_item", {"content_item_id": "ci1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_content_item_draft(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "updateContentItemDraft": {
                            "__typename": "UpdateContentItemDraftSuccess",
                            "contentItem": self.ITEM,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.update_content_item_draft",
            {
                "content_item_id": "ci1",
                "text": "Rewrite",
                "ai_assisted": True,
                "target_date": "2026-11-03T09:00:00Z",
            },
            CREDS,
        )
        assert _sent(session)["variables"]["input"] == {
            "id": "ci1",
            "draft": {"text": "Rewrite", "aiAssisted": True, "assets": []},
            "targetDate": "2026-11-03T09:00:00Z",
        }

    def test_update_content_item_draft_state_error(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "updateContentItemDraft": {
                            "__typename": "UpdateContentItemDraftFailure",
                            "message": "Not a draft",
                            "errors": [{"message": "Item already holds posts"}],
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.update_content_item_draft",
                {"content_item_id": "ci1", "text": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "Item already holds posts" in exc.value.message

    def test_promote_content_item_draft(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "promoteContentItemDraftToPosts": {
                            "__typename": "PromoteContentItemDraftToPostsSuccess",
                            "contentItem": self.ITEM,
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.promote_content_item_draft",
            {
                "content_item_id": "ci1",
                "posts": [
                    {
                        "channel_id": "c1",
                        "text": "Go",
                        "scheduling_type": "notification",
                    }
                ],
            },
            CREDS,
        )
        assert result["content_item"]["id"] == "ci1"
        item_input = _sent(session)["variables"]["input"]
        assert item_input["id"] == "ci1"
        assert item_input["posts"][0]["schedulingType"] == "notification"

    def test_promote_requires_posts(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.promote_content_item_draft",
                {"content_item_id": "ci1", "posts": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_post_to_content_item(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "addPostToContentItem": {
                            "__typename": "AddPostToContentItemSuccess",
                            "contentItem": {"id": "ci1", "title": "Launch"},
                            "post": {"id": "p1", "contentItemId": "ci1"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.add_post_to_content_item",
            {"content_item_id": "ci1", "post_id": "p1"},
            CREDS,
        )
        assert result["post"]["contentItemId"] == "ci1"
        assert _sent(session)["variables"]["input"] == {"id": "ci1", "postId": "p1"}

    def test_remove_post_from_content_item(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "removePostFromContentItem": {
                            "__typename": "RemovePostFromContentItemSuccess",
                            "contentItem": {"id": "ci1", "title": "Launch"},
                            "post": {"id": "p1", "contentItemId": None},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.remove_post_from_content_item",
            {"content_item_id": "ci1", "post_id": "p1"},
            CREDS,
        )
        assert result["post"]["contentItemId"] is None
        assert _sent(session)["query"].startswith("mutation RemovePostFromContentItem")

    def test_delete_content_item(self):
        adapter, session = _adapter(
            [_gql({"deleteContentItem": {"__typename": "EmptySuccess"}})]
        )
        result = adapter.execute(
            "buffer.delete_content_item", {"content_item_id": "ci1"}, CREDS
        )
        assert result == {"ok": True, "content_item_id": "ci1"}
        assert _sent(session)["variables"] == {"input": {"id": "ci1"}}

    def test_delete_content_item_blocked(self):
        adapter, _ = _adapter(
            [
                _gql(
                    {
                        "deleteContentItem": {
                            "__typename": "DeleteContentItemFailure",
                            "message": "Some posts cannot be deleted",
                            "errors": [{"message": "Post p1 is already published"}],
                        }
                    }
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.delete_content_item", {"content_item_id": "ci1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "already published" in exc.value.message


class TestPostTemplates:
    TEMPLATE = {"id": "pt1", "title": "Weekly tip", "body": "Tip: {{tip}}"}

    def test_get_post_template(self):
        adapter, session = _adapter([_gql({"postTemplate": self.TEMPLATE})])
        result = adapter.execute(
            "buffer.get_post_template", {"template_id": "pt1"}, CREDS
        )
        assert result["template"]["id"] == "pt1"
        assert _sent(session)["variables"] == {"input": {"id": "pt1"}}

    def test_get_post_template_null_is_not_found(self):
        adapter, _ = _adapter([_gql({"postTemplate": None})])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("buffer.get_post_template", {"template_id": "pt9"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_list_post_templates(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "postTemplates": {
                            "totalCount": 3,
                            "edges": [{"node": self.TEMPLATE}],
                            "pageInfo": {"hasNextPage": True, "endCursor": "n1"},
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.list_post_templates",
            {"organization_id": "o1", "visibility": "internal"},
            CREDS,
        )
        assert result == {
            "templates": [self.TEMPLATE],
            "cursor": "n1",
            "total_count": 3,
        }
        assert _sent(session)["variables"] == {
            "input": {"organizationId": "o1", "filter": {"visibility": "internal"}},
            "first": 25,
        }

    def test_create_post_template(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "createPostTemplate": {
                            "__typename": "CreatePostTemplateSuccess",
                            "postTemplate": self.TEMPLATE,
                        }
                    }
                )
            ]
        )
        result = adapter.execute(
            "buffer.create_post_template",
            {
                "organization_id": "o1",
                "title": "Weekly tip",
                "body": "Tip: {{tip}}",
                "description": "A weekly tip",
                "visibility": "internal",
            },
            CREDS,
        )
        assert result["template"]["id"] == "pt1"
        assert _sent(session)["variables"]["input"] == {
            "organizationId": "o1",
            "title": "Weekly tip",
            "body": "Tip: {{tip}}",
            "description": "A weekly tip",
            "visibility": "internal",
        }

    def test_create_post_template_requires_description(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.create_post_template",
                {"organization_id": "o1", "title": "T", "body": "B"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_post_template(self):
        adapter, session = _adapter(
            [
                _gql(
                    {
                        "updatePostTemplate": {
                            "__typename": "UpdatePostTemplateSuccess",
                            "postTemplate": self.TEMPLATE,
                        }
                    }
                )
            ]
        )
        adapter.execute(
            "buffer.update_post_template",
            {"template_id": "pt1", "emoji": "bulb"},
            CREDS,
        )
        assert _sent(session)["variables"]["input"] == {"id": "pt1", "emoji": "bulb"}

    def test_update_post_template_requires_a_field(self):
        adapter, _ = _adapter([])
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "buffer.update_post_template", {"template_id": "pt1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_post_template(self):
        adapter, session = _adapter(
            [_gql({"deletePostTemplate": {"__typename": "EmptySuccess"}})]
        )
        result = adapter.execute(
            "buffer.delete_post_template", {"template_id": "pt1"}, CREDS
        )
        assert result == {"ok": True, "template_id": "pt1"}
        assert _sent(session)["query"].startswith("mutation DeletePostTemplate")


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES

        adapter, _ = _adapter([])
        listed = {
            cap_id
            for option in CAPABILITIES[0]["scope_options"]
            for cap_id in option["capabilities"]
        }
        for cap in CAPABILITIES:
            assert cap["capability_id"] in listed
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in exc.value.message

    def test_descriptions_fit_ui_limit(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            assert len(cap["description"]) <= 100, cap["capability_id"]

    def test_ignored_shorten_links_has_no_default(self):
        from capabilities import CAPABILITIES

        create = next(
            c for c in CAPABILITIES if c["capability_id"] == "buffer.create_post"
        )
        assert (
            "default" not in create["parameter_schema"]["properties"]["shorten_links"]
        )

    def test_offline_access_is_requested_by_default(self):
        from capabilities import CAPABILITIES

        options = {o["scope"]: o for o in CAPABILITIES[0]["scope_options"]}
        offline = options["offline_access"]
        assert offline["default"] is True
        assert set(offline["capabilities"]) == {
            cap["capability_id"] for cap in CAPABILITIES
        }

    def test_scopes_are_real_buffer_scopes(self):
        from capabilities import CAPABILITIES

        real = {
            "account:read",
            "account:write",
            "posts:read",
            "posts:write",
            "ideas:read",
            "ideas:write",
            "snippets:read",
            "snippets:write",
        }
        for cap in CAPABILITIES:
            assert set(cap["required_scopes"]) <= real, cap["capability_id"]
