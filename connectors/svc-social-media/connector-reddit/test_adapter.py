"""Tests for RedditAdapter — HTTP mocks via constellation_connector.testing."""

import json

import pytest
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

from adapter import RedditAdapter, API_BASE


CREDS = {
    "access_token": "test-token",
    "token_type": "Bearer",
    "refresh_token": "refresh-test",
}


def _adapter_with(session) -> RedditAdapter:
    adapter = RedditAdapter(
        client_id="client-id",
        client_secret="client-secret",
        user_agent="constellation-test/0.1",
    )
    adapter._http_factory = lambda _s=session: HTTPClient(
        base_url=API_BASE, session=_s, backoff_base=0, backoff_max=0
    )
    return adapter


# --- Sample upstream payloads -----------------------------------------------

POST_T3 = {
    "kind": "t3",
    "data": {
        "id": "abc123",
        "name": "t3_abc123",
        "title": "Hello",
        "author": "alice",
        "subreddit": "test",
        "permalink": "/r/test/comments/abc123/hello/",
        "url": "https://reddit.com/r/test/comments/abc123/hello/",
        "score": 42,
        "num_comments": 3,
        "selftext": "body",
        "is_self": True,
        "over_18": False,
    },
}

COMMENT_T1 = {
    "kind": "t1",
    "data": {
        "id": "c001",
        "name": "t1_c001",
        "author": "bob",
        "body": "nice post",
        "score": 5,
        "parent_id": "t3_abc123",
        "permalink": "/r/test/comments/abc123/hello/c001/",
    },
}

LISTING_POSTS = {
    "kind": "Listing",
    "data": {"children": [POST_T3], "after": "t3_xyz"},
}


# --- list_subscribed_subs ---------------------------------------------------


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"name": "me"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "reddit.get_me"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/api/v1/me"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": 401})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "reddit.get_me")
        assert not cap.get("destructive")


class TestListSubs:
    def test_success(self):
        body = {
            "data": {
                "children": [
                    {
                        "data": {
                            "display_name": "test",
                            "title": "r/test",
                            "subscribers": 1000,
                            "over18": False,
                            "url": "/r/test/",
                        }
                    }
                ],
                "after": "t5_cursor",
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.list_subscribed_subs", {}, CREDS)

        assert result["subs"][0]["name"] == "test"
        assert result["after"] == "t5_cursor"
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/subreddits/mine/subscriber"
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["limit"] == 100
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"
        assert kwargs["headers"]["User-Agent"] == "constellation-test/0.1"

    def test_limit_clamped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"children": []}})]
        )
        adapter = _adapter_with(session)

        adapter.execute("reddit.list_subscribed_subs", {"limit": 9999}, CREDS)

        assert session.request.call_args.kwargs["params"]["limit"] == 100


# --- read_home_feed ---------------------------------------------------------


class TestHomeFeed:
    def test_best_routes_to_root(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.read_home_feed", {}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/"
        assert result["posts"][0]["title"] == "Hello"
        assert result["after"] == "t3_xyz"

    def test_sort_top_routes_to_top(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        adapter.execute("reddit.read_home_feed", {"sort": "top", "time": "week"}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/top"
        assert session.request.call_args.kwargs["params"]["t"] == "week"

    def test_invalid_sort(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.read_home_feed", {"sort": "bogus"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- read_subreddit ---------------------------------------------------------


class TestReadSubreddit:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        adapter.execute(
            "reddit.read_subreddit", {"subreddit": "python", "sort": "new"}, CREDS
        )

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/r/python/new"

    def test_missing_subreddit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.read_subreddit", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestReadPathParams:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("reddit.read_subreddit", {"subreddit": "python/../../api/v1/me"}),
            ("reddit.read_post", {"post_id": "abc/../../api/v1/me"}),
            ("reddit.search", {"q": "x", "subreddit": ".."}),
            ("reddit.list_user_posts", {"username": "../me"}),
            ("reddit.get_subreddit_about", {"subreddit": ".."}),
            ("reddit.get_subreddit_rules", {"subreddit": "a/../b"}),
            ("reddit.get_subreddit_about", {"subreddit": "python\n"}),
        ],
    )
    def test_traversal_is_rejected(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_multi_subreddit_listing_still_works(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)
        adapter.execute("reddit.read_subreddit", {"subreddit": "python+rust"}, CREDS)
        assert session.request.call_args.args[1] == f"{API_BASE}/r/python+rust/hot"


# --- read_post --------------------------------------------------------------


class TestReadPost:
    def test_success_with_more_placeholder(self):
        comment_listing = {
            "data": {
                "children": [
                    COMMENT_T1,
                    {
                        "kind": "more",
                        "data": {
                            "id": "more1",
                            "count": 12,
                            "children": ["c002", "c003"],
                        },
                    },
                ]
            }
        }
        post_listing = {"data": {"children": [POST_T3]}}
        session = fake_session(
            [FakeResponse(200, json_body=[post_listing, comment_listing])]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.read_post", {"post_id": "abc123"}, CREDS)

        assert result["post"]["id"] == "abc123"
        assert result["comments"][0]["kind"] == "comment"
        assert result["comments"][0]["body"] == "nice post"
        assert result["comments"][1]["kind"] == "more"
        assert result["comments"][1]["count"] == 12

    def test_recursive_replies(self):
        nested = {
            "kind": "t1",
            "data": {
                "id": "c100",
                "name": "t1_c100",
                "body": "parent",
                "replies": {
                    "data": {
                        "children": [COMMENT_T1],
                    }
                },
            },
        }
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"data": {"children": [POST_T3]}},
                        {"data": {"children": [nested]}},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.read_post", {"post_id": "abc123"}, CREDS)

        assert result["comments"][0]["replies"][0]["id"] == "c001"


# --- search -----------------------------------------------------------------


class TestSearch:
    def test_global(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        adapter.execute("reddit.search", {"q": "python"}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/search"
        assert session.request.call_args.kwargs["params"]["q"] == "python"

    def test_restricted_to_subreddit(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        adapter.execute("reddit.search", {"q": "asyncio", "subreddit": "python"}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/r/python/search"
        assert session.request.call_args.kwargs["params"]["restrict_sr"] == "true"


# --- submit_post / comment / vote / save ------------------------------------


class TestSubmit:
    def test_self_post(self):
        body = {
            "json": {
                "errors": [],
                "data": {
                    "id": "newid",
                    "name": "t3_newid",
                    "url": "https://reddit.com/r/test/comments/newid/",
                    "permalink": "/r/test/comments/newid/",
                },
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "reddit.submit_post",
            {
                "subreddit": "test",
                "kind": "self",
                "title": "hi",
                "text": "hello body",
            },
            CREDS,
        )

        assert result["id"] == "newid"
        assert result["permalink"].startswith("https://www.reddit.com/")
        kwargs = session.request.call_args.kwargs
        assert kwargs["data"]["sr"] == "test"
        assert kwargs["data"]["text"] == "hello body"
        assert kwargs["data"]["api_type"] == "json"

    def test_link_post_requires_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.submit_post",
                {"subreddit": "test", "kind": "link", "title": "hi"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_reddit_validation_errors_surface(self):
        body = {"json": {"errors": [["NO_TEXT", "must contain text"]], "data": {}}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.submit_post",
                {"subreddit": "test", "kind": "self", "title": "hi"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestComment:
    def test_success(self):
        body = {
            "json": {
                "errors": [],
                "data": {
                    "things": [
                        {
                            "data": {
                                "id": "c999",
                                "name": "t1_c999",
                                "body": "thanks",
                            }
                        }
                    ]
                },
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "reddit.comment", {"parent": "t3_abc", "text": "thanks"}, CREDS
        )

        assert result["id"] == "c999"
        assert session.request.call_args.kwargs["data"]["thing_id"] == "t3_abc"


class TestVote:
    @pytest.mark.parametrize("direction", [-1, 0, 1])
    def test_valid_dirs(self, direction):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "reddit.vote", {"thing": "t3_abc", "dir": direction}, CREDS
        )

        assert result == {"ok": True}
        assert session.request.call_args.kwargs["data"]["dir"] == str(direction)

    def test_invalid_dir(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.vote", {"thing": "t3_abc", "dir": 2}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSave:
    def test_save(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("reddit.save", {"thing": "t3_abc"}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/api/save"

    def test_unsave(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("reddit.save", {"thing": "t3_abc", "unsave": True}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/api/unsave"


# --- list_saved / inbox / messaging -----------------------------------------


class TestListSaved:
    def test_routes_through_me(self):
        me_body = {"name": "alice", "id": "u1", "modhash": "secret"}
        saved_body = {
            "data": {
                "children": [POST_T3, COMMENT_T1],
                "after": None,
            }
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=me_body),
                FakeResponse(200, json_body=saved_body),
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.list_saved", {}, CREDS)

        assert len(result["items"]) == 2
        assert result["items"][0]["title"] == "Hello"
        # Second request must hit /user/<name>/saved.
        second_url = session.request.call_args_list[1].args[1]
        assert second_url == f"{API_BASE}/user/alice/saved"


class TestInbox:
    def test_read_unread(self):
        body = {
            "data": {
                "children": [
                    {
                        "data": {
                            "id": "m1",
                            "name": "t4_m1",
                            "author": "bob",
                            "subject": "hi",
                            "body": "hello",
                            "new": True,
                        }
                    }
                ],
                "after": None,
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.read_inbox", {}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/message/unread"
        assert result["items"][0]["subject"] == "hi"

    def test_invalid_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.read_inbox", {"filter": "garbage"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSendMessage:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={"json": {"errors": []}})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "reddit.send_message",
            {"to": "bob", "subject": "hi", "text": "hello"},
            CREDS,
        )

        assert result == {"ok": True}

    def test_errors_surface(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"json": {"errors": [["USER_DOESNT_EXIST", "x"]]}}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.send_message",
                {"to": "ghost", "subject": "hi", "text": "hello"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestMarkRead:
    def test_specific_ids(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("reddit.mark_read", {"ids": ["t4_a", "t4_b"]}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/api/read_message"
        assert session.request.call_args.kwargs["data"]["id"] == "t4_a,t4_b"

    def test_all(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("reddit.mark_read", {"all": True}, CREDS)

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/api/read_all_messages"

    def test_neither(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.mark_read", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- get_me / list_user_posts / subscribe -----------------------------------


class TestGetMe:
    def test_strips_modhash(self):
        body = {
            "name": "alice",
            "id": "u1",
            "link_karma": 100,
            "comment_karma": 50,
            "has_mail": True,
            "created_utc": 1700000000,
            "modhash": "DO-NOT-LEAK",
            "features": {"some_flag": True},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.get_me", {}, CREDS)

        assert result["name"] == "alice"
        assert result["link_karma"] == 100
        assert "modhash" not in result
        assert "features" not in result


class TestListUserPosts:
    def test_routes_with_filter(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)

        adapter.execute(
            "reddit.list_user_posts",
            {"username": "alice", "filter": "submitted"},
            CREDS,
        )

        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/user/alice/submitted"


class TestSubscribe:
    def test_sub(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.execute("reddit.subscribe", {"subreddit": "python"}, CREDS)

        assert result == {"ok": True}
        assert session.request.call_args.kwargs["data"]["action"] == "sub"
        assert session.request.call_args.kwargs["data"]["sr_name"] == "python"

    def test_unsub(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute(
            "reddit.subscribe",
            {"subreddit": "python", "action": "unsub"},
            CREDS,
        )

        assert session.request.call_args.kwargs["data"]["action"] == "unsub"


# --- Error handling ---------------------------------------------------------


class TestErrorHandling:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.get_me", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.read_subreddit", {"subreddit": "ghost"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429, json_body={})] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.read_home_feed", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = RedditAdapter(client_id="c", client_secret="s")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.bogus", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_access_token(self):
        adapter = RedditAdapter(client_id="c", client_secret="s")
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST


# --- User-Agent enforced on every call --------------------------------------


class TestUserAgent:
    def test_user_agent_on_post(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        adapter.execute("reddit.vote", {"thing": "t3_abc", "dir": 1}, CREDS)

        headers = session.request.call_args.kwargs["headers"]
        assert headers["User-Agent"] == "constellation-test/0.1"


# --- edit / delete / hide / morechildren / info / about / rules / karma / trophies / search_subreddits / multis / block_user ---


class TestEdit:
    def test_success(self):
        body = {
            "json": {
                "errors": [],
                "data": {"things": [{"data": {"name": "t1_x"}}]},
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "reddit.edit",
            {"thing_id": "t1_x", "text": "new"},
            CREDS,
        )
        assert result == {"ok": True, "name": "t1_x"}
        data = session.request.call_args.kwargs["data"]
        assert data["thing_id"] == "t1_x"
        assert data["text"] == "new"


class TestDelete:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.delete", {"id": "t3_a"}, CREDS)
        assert result == {"ok": True}
        assert session.request.call_args.kwargs["data"] == {"id": "t3_a"}


class TestHide:
    def test_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.hide", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_hide(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.hide", {"ids": ["t3_a", "t3_b"]}, CREDS)
        assert result == {"ok": True}
        method, url = session.request.call_args.args[:2]
        assert url == f"{API_BASE}/api/hide"
        assert session.request.call_args.kwargs["data"]["id"] == "t3_a,t3_b"

    def test_unhide(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "reddit.hide",
            {"ids": ["t3_a"], "unhide": True},
            CREDS,
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/api/unhide"


class TestMoreChildren:
    def test_requires_children(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.morechildren", {"link_id": "t3_x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_success(self):
        body = {"json": {"data": {"things": [{"kind": "t1", "data": {"id": "y"}}]}}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "reddit.morechildren",
            {"link_id": "t3_x", "children": ["c1", "c2"], "sort": "top"},
            CREDS,
        )
        assert result["things"][0]["data"]["id"] == "y"
        sent = session.request.call_args.kwargs["params"]
        assert sent["link_id"] == "t3_x"
        assert sent["children"] == "c1,c2"
        assert sent["sort"] == "top"


class TestInfo:
    def test_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.info", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_by_id(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.info", {"id": "t3_abc123"}, CREDS)
        assert result["items"][0]["id"] == "abc123"


class TestSubredditAboutRules:
    def test_about(self):
        body = {
            "data": {
                "display_name": "test",
                "subscribers": 100,
                "over18": False,
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "reddit.get_subreddit_about", {"subreddit": "test"}, CREDS
        )
        assert result["data"]["display_name"] == "test"

    def test_rules(self):
        body = {
            "rules": [{"short_name": "Be nice", "description": "no", "kind": "all"}],
            "site_rules": ["sitewide"],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "reddit.get_subreddit_rules", {"subreddit": "test"}, CREDS
        )
        assert result["rules"][0]["short_name"] == "Be nice"
        assert result["site_rules"] == ["sitewide"]


class TestKarmaTrophies:
    def test_karma(self):
        body = {"data": [{"sr": "test", "link_karma": 10, "comment_karma": 5}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.get_karma", {}, CREDS)
        assert result["data"][0]["sr"] == "test"

    def test_trophies(self):
        body = {
            "data": {"trophies": [{"kind": "t6", "data": {"name": "Verified Email"}}]}
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.get_trophies", {}, CREDS)
        assert result["trophies"][0]["data"]["name"] == "Verified Email"


class TestSearchSubreddits:
    def test_requires_q(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.search_subreddits", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_success(self):
        body = {
            "data": {
                "children": [
                    {
                        "data": {
                            "display_name": "rust",
                            "title": "r/rust",
                            "subscribers": 100,
                            "over18": False,
                            "url": "/r/rust/",
                        }
                    }
                ],
                "after": "t5_x",
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.search_subreddits", {"q": "rust"}, CREDS)
        assert result["subs"][0]["name"] == "rust"
        assert result["after"] == "t5_x"


class TestListMultis:
    def test_success(self):
        body = [
            {
                "data": {
                    "display_name": "Hobbies",
                    "path": "/user/me/m/hobbies",
                    "subreddits": [{"name": "rust"}, {"name": "diy"}],
                }
            }
        ]
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.list_multis", {}, CREDS)
        assert result["multis"][0]["display_name"] == "Hobbies"
        assert result["multis"][0]["subreddits"] == ["rust", "diy"]


class TestBlockUser:
    def test_requires_identifier(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.block_user", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_by_name(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute("reddit.block_user", {"name": "bob"}, CREDS)
        assert result == {"ok": True}
        assert session.request.call_args.kwargs["data"] == {"name": "bob"}


def _call(session, index=-1):
    call = session.request.call_args_list[index]
    method, url = call.args[:2]
    return method, url, call.kwargs


ME = {"name": "alice", "id": "u1", "modhash": "secret"}


# --- capability declarations ------------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_has_handler(self):
        from capabilities import CAPABILITIES

        adapter = RedditAdapter(client_id="c", client_secret="s")
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_every_required_scope_has_scope_option(self):
        from capabilities import CAPABILITIES

        options: dict[str, set] = {}
        for cap in CAPABILITIES:
            for opt in cap["scope_options"]:
                options.setdefault(opt["scope"], set()).update(opt["capabilities"])
        for cap in CAPABILITIES:
            for scope in cap["required_scopes"]:
                assert cap["capability_id"] in options.get(scope, set()), (
                    cap["capability_id"],
                    scope,
                )

    def test_enum_targets_exist(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for prop in cap["parameter_schema"].get("properties", {}).values():
                if "x-enum-from" in prop:
                    assert prop["x-enum-from"] in ids


# --- account / social graph -------------------------------------------------


class TestAccount:
    def test_get_prefs(self):
        session = fake_session([FakeResponse(200, json_body={"over_18": True})])
        result = _adapter_with(session).execute("reddit.get_prefs", {}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/v1/me/prefs")
        assert result == {"prefs": {"over_18": True}}

    @pytest.mark.parametrize(
        "cap,path",
        [
            ("reddit.list_friends", "/api/v1/me/friends"),
            ("reddit.list_blocked", "/api/v1/me/blocked"),
            ("reddit.list_trusted", "/prefs/trusted"),
        ],
    )
    def test_user_lists(self, cap, path):
        body = {
            "kind": "UserList",
            "data": {
                "children": [{"name": "bob", "id": "t2_b", "date": 1.0, "rel_id": "r"}]
            },
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(cap, {}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}{path}")
        assert result == {
            "users": [{"name": "bob", "id": "t2_b", "date": 1.0, "note": None}]
        }

    def test_user_list_accepts_list_wrapper(self):
        body = [{"kind": "UserList", "data": {"children": [{"name": "bob"}]}}]
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute("reddit.list_friends", {}, CREDS)
        assert result["users"][0]["name"] == "bob"

    def test_get_friend(self):
        session = fake_session([FakeResponse(200, json_body={"name": "bob"})])
        result = _adapter_with(session).execute(
            "reddit.get_friend", {"username": "bob"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/me/friends/bob"
        assert result["friend"]["name"] == "bob"

    def test_add_friend(self):
        session = fake_session([FakeResponse(200, json_body={"name": "bob"})])
        _adapter_with(session).execute(
            "reddit.add_friend", {"username": "bob", "note": "met at meetup"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/api/v1/me/friends/bob")
        assert kwargs["json"] == {"name": "bob", "note": "met at meetup"}

    def test_remove_friend(self):
        session = fake_session([FakeResponse(204, text="")])
        result = _adapter_with(session).execute(
            "reddit.remove_friend", {"username": "bob"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/api/v1/me/friends/bob")
        assert result == {"ok": True}

    def test_username_cannot_escape_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.get_friend", {"username": "../../api/x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- browse subreddits and users -------------------------------------------

SUB_LISTING = {
    "data": {
        "children": [{"kind": "t5", "data": {"display_name": "rust", "title": "Rust"}}],
        "after": "t5_n",
    }
}

ACCOUNT_LISTING = {
    "data": {
        "children": [
            {"kind": "t2", "data": {"name": "bob", "id": "b1", "link_karma": 3}}
        ],
        "after": "t2_n",
    }
}


class TestBrowse:
    def test_list_subreddits(self):
        session = fake_session([FakeResponse(200, json_body=SUB_LISTING)])
        result = _adapter_with(session).execute(
            "reddit.list_subreddits", {"where": "new", "limit": 5}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/subreddits/new")
        assert kwargs["params"]["limit"] == 5
        assert result["subs"][0]["name"] == "rust"
        assert result["after"] == "t5_n"

    def test_list_subreddits_invalid_where(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.list_subreddits", {"where": "mine"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_my_subreddits(self):
        session = fake_session([FakeResponse(200, json_body=SUB_LISTING)])
        _adapter_with(session).execute(
            "reddit.list_my_subreddits", {"after": "t5_a"}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/subreddits/mine/moderator"
        assert kwargs["params"]["after"] == "t5_a"

    def test_search_subreddit_names(self):
        session = fake_session([FakeResponse(200, json_body={"names": ["rust"]})])
        result = _adapter_with(session).execute(
            "reddit.search_subreddit_names", {"q": "ru", "exact": True}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/search_reddit_names")
        assert kwargs["data"]["query"] == "ru"
        assert kwargs["data"]["exact"] == "true"
        assert result == {"names": ["rust"]}

    def test_get_post_requirements(self):
        body = {"title_text_max_length": 300, "is_flair_required": True}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_post_requirements", {"subreddit": "rust"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/rust/post_requirements"
        assert result == {"requirements": body}

    def test_list_users(self):
        session = fake_session([FakeResponse(200, json_body=ACCOUNT_LISTING)])
        result = _adapter_with(session).execute("reddit.list_users", {}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/users/popular"
        assert result["users"][0]["name"] == "bob"
        assert result["users"][0]["link_karma"] == 3
        assert result["after"] == "t2_n"

    def test_search_users(self):
        session = fake_session([FakeResponse(200, json_body=ACCOUNT_LISTING)])
        _adapter_with(session).execute("reddit.search_users", {"q": "bo"}, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users/search"
        assert kwargs["params"]["q"] == "bo"

    def test_get_user_about(self):
        body = {"kind": "t2", "data": {"name": "bob", "total_karma": 9, "is_mod": 1}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_user_about", {"username": "bob"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/user/bob/about"
        assert result["user"]["total_karma"] == 9
        assert result["user"]["is_mod"] is True

    @pytest.mark.parametrize("body,available", [(True, True), (False, False)])
    def test_check_username_available(self, body, available):
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.check_username_available", {"username": "newbie"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/username_available")
        assert kwargs["params"] == {"user": "newbie"}
        assert result == {"username": "newbie", "available": available}

    def test_get_user_trophies(self):
        body = {"data": {"trophies": [{"kind": "t6", "data": {"name": "Verified"}}]}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_user_trophies", {"username": "bob"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/user/bob/trophies"
        assert result == {"trophies": [{"name": "Verified"}]}

    def test_list_duplicates(self):
        dup = {"data": {"children": [POST_T3], "after": None}}
        body = [{"data": {"children": [POST_T3]}}, dup]
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_duplicates",
            {"post_id": "abc123", "crossposts_only": True},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/duplicates/abc123"
        assert kwargs["params"]["crossposts_only"] == "true"
        assert result["post"]["id"] == "abc123"
        assert result["duplicates"][0]["name"] == "t3_abc123"

    def test_list_duplicates_rejects_fullname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.list_duplicates", {"post_id": "t3_abc"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- post management --------------------------------------------------------


class TestPostManagement:
    def test_crosspost(self):
        body = {
            "json": {
                "errors": [],
                "data": {"id": "x1", "name": "t3_x1", "permalink": "/r/b/x1/"},
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.crosspost",
            {"subreddit": "b", "crosspost_fullname": "t3_abc", "title": "Look"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/submit")
        assert kwargs["data"]["kind"] == "crosspost"
        assert kwargs["data"]["crosspost_fullname"] == "t3_abc"
        assert kwargs["data"]["sr"] == "b"
        assert result["permalink"] == "https://www.reddit.com/r/b/x1/"

    def test_crosspost_errors_surface(self):
        body = {"json": {"errors": [["NO_CROSSPOSTS", "not allowed", "sr"]]}}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.crosspost",
                {"subreddit": "b", "crosspost_fullname": "t3_abc", "title": "t"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "NO_CROSSPOSTS" in exc.value.message

    def test_report(self):
        session = fake_session([FakeResponse(200, json_body={"json": {"errors": []}})])
        result = _adapter_with(session).execute(
            "reddit.report", {"thing_id": "t1_c", "rule_reason": "No spam"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/report")
        assert kwargs["data"] == {
            "thing_id": "t1_c",
            "rule_reason": "No spam",
            "api_type": "json",
        }
        assert result == {"ok": True}

    def test_report_requires_reason(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.report", {"thing_id": "t1_c"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_set_send_replies(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.set_send_replies", {"thing_id": "t3_a", "enabled": False}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/sendreplies"
        assert kwargs["data"] == {"id": "t3_a", "state": "false"}

    @pytest.mark.parametrize(
        "cap,flag,value,path",
        [
            ("reddit.set_nsfw", "nsfw", True, "/api/marknsfw"),
            ("reddit.set_nsfw", "nsfw", False, "/api/unmarknsfw"),
            ("reddit.set_spoiler", "spoiler", True, "/api/spoiler"),
            ("reddit.set_spoiler", "spoiler", False, "/api/unspoiler"),
        ],
    )
    def test_toggles(self, cap, flag, value, path):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(cap, {"thing_id": "t3_a", flag: value}, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}{path}"
        assert kwargs["data"] == {"id": "t3_a"}

    def test_toggle_requires_flag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.set_nsfw", {"thing_id": "t3_a"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- private message management ---------------------------------------------


class TestMessageManagement:
    def test_read_inbox_sent(self):
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        _adapter_with(session).execute("reddit.read_inbox", {"filter": "sent"}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/message/sent"

    def test_mark_unread(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.mark_unread", {"ids": ["t4_a", "t1_b"]}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/unread_message"
        assert kwargs["data"] == {"id": "t4_a,t1_b"}

    def test_mark_unread_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.mark_unread", {}, CREDS)

    def test_delete_message(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute("reddit.delete_message", {"id": "t4_a"}, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/del_msg"
        assert kwargs["data"] == {"id": "t4_a"}

    @pytest.mark.parametrize(
        "uncollapse,path",
        [(False, "/api/collapse_message"), (True, "/api/uncollapse_message")],
    )
    def test_collapse(self, uncollapse, path):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.collapse_message",
            {"ids": ["t4_a"], "uncollapse": uncollapse},
            CREDS,
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}{path}"

    def test_block_author(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute("reddit.block_author", {"id": "t4_a"}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/block")
        assert kwargs["data"] == {"id": "t4_a"}


# --- flair ------------------------------------------------------------------

FLAIR = [{"id": "f1", "text": "Help", "text_editable": True, "type": "text"}]


class TestFlair:
    @pytest.mark.parametrize(
        "cap,path",
        [
            ("reddit.list_link_flair", "/r/rust/api/link_flair_v2"),
            ("reddit.list_user_flair", "/r/rust/api/user_flair_v2"),
        ],
    )
    def test_list(self, cap, path):
        session = fake_session([FakeResponse(200, json_body=FLAIR)])
        result = _adapter_with(session).execute(cap, {"subreddit": "rust"}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}{path}"
        assert result["templates"][0]["id"] == "f1"
        assert result["templates"][0]["text_editable"] is True

    def test_select_flair_on_link(self):
        session = fake_session([FakeResponse(200, json_body={"json": {"errors": []}})])
        _adapter_with(session).execute(
            "reddit.select_flair",
            {"subreddit": "rust", "link": "t3_a", "flair_template_id": "f1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/rust/api/selectflair")
        assert kwargs["data"] == {
            "api_type": "json",
            "link": "t3_a",
            "flair_template_id": "f1",
        }

    def test_select_flair_requires_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.select_flair",
                {"subreddit": "rust", "link": "t3_a", "name": "alice"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_flair_enabled(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.set_flair_enabled", {"subreddit": "rust", "enabled": True}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/setflairenabled"
        assert kwargs["data"]["flair_enabled"] == "true"

    def test_subreddit_cannot_escape_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.list_link_flair", {"subreddit": "a/../b"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- multireddits -----------------------------------------------------------

MULTI = {
    "kind": "LabeledMulti",
    "data": {
        "name": "hobbies",
        "display_name": "Hobbies",
        "path": "/user/alice/m/hobbies/",
        "visibility": "private",
        "subreddits": [{"name": "rust"}],
    },
}


class TestMultis:
    def test_list_user_multis(self):
        session = fake_session([FakeResponse(200, json_body=[MULTI])])
        result = _adapter_with(session).execute(
            "reddit.list_user_multis", {"username": "alice"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/multi/user/alice"
        assert result["multis"][0]["subreddits"] == ["rust"]

    def test_get_multi_accepts_listed_path(self):
        session = fake_session([FakeResponse(200, json_body=MULTI)])
        result = _adapter_with(session).execute(
            "reddit.get_multi", {"multipath": "/user/alice/m/hobbies/"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/multi/user/alice/m/hobbies"
        assert result["multi"]["visibility"] == "private"

    def test_invalid_multipath(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("reddit.get_multi", {"multipath": "r/all"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_read_multi(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        result = _adapter_with(session).execute(
            "reddit.read_multi",
            {"multipath": "user/alice/m/hobbies", "sort": "top", "time": "day"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/user/alice/m/hobbies/top"
        assert kwargs["params"]["t"] == "day"
        assert result["posts"][0]["id"] == "abc123"

    def test_create_multi(self):
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(201, json_body=MULTI)]
        )
        result = _adapter_with(session).execute(
            "reddit.create_multi",
            {"name": "hobbies", "subreddits": ["rust"], "visibility": "public"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/multi/user/alice/m/hobbies")
        assert json.loads(kwargs["data"]["model"]) == {
            "visibility": "public",
            "subreddits": [{"name": "rust"}],
            "display_name": "hobbies",
        }
        assert result["multi"]["name"] == "hobbies"

    def test_update_multi(self):
        session = fake_session([FakeResponse(200, json_body=MULTI)])
        _adapter_with(session).execute(
            "reddit.update_multi",
            {"multipath": "user/alice/m/hobbies", "description_md": "fun"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/api/multi/user/alice/m/hobbies")
        assert json.loads(kwargs["data"]["model"]) == {"description_md": "fun"}

    def test_update_multi_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.update_multi", {"multipath": "user/alice/m/hobbies"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_multi(self):
        session = fake_session([FakeResponse(200, text="")])
        result = _adapter_with(session).execute(
            "reddit.delete_multi", {"multipath": "user/alice/m/hobbies"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/api/multi/user/alice/m/hobbies")
        assert result == {"ok": True}

    def test_add_and_remove_subreddit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "go"}), FakeResponse(200, text="")]
        )
        adapter = _adapter_with(session)
        params = {"multipath": "user/alice/m/hobbies", "subreddit": "go"}
        adapter.execute("reddit.add_multi_subreddit", params, CREDS)
        adapter.execute("reddit.remove_multi_subreddit", params, CREDS)
        put_method, put_url, put_kwargs = _call(session, 0)
        del_method, del_url, _ = _call(session, 1)
        path = f"{API_BASE}/api/multi/user/alice/m/hobbies/r/go"
        assert (put_method, put_url) == ("PUT", path)
        assert json.loads(put_kwargs["data"]["model"]) == {"name": "go"}
        assert (del_method, del_url) == ("DELETE", path)

    def test_copy_multi(self):
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(200, json_body=MULTI)]
        )
        _adapter_with(session).execute(
            "reddit.copy_multi",
            {"multipath": "user/bob/m/tech", "name": "tech_copy"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/multi/copy")
        assert kwargs["data"] == {
            "from": "user/bob/m/tech",
            "to": "user/alice/m/tech_copy",
            "display_name": "tech_copy",
        }


# --- wiki -------------------------------------------------------------------


class TestWiki:
    def test_list_pages(self):
        body = {"kind": "wikipagelisting", "data": ["index", "faq/rules"]}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_wiki_pages", {"subreddit": "rust"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/pages"
        assert result == {"pages": ["index", "faq/rules"]}

    def test_read_page(self):
        body = {
            "kind": "wikipage",
            "data": {
                "content_md": "# Hi",
                "content_html": "<h1>Hi</h1>",
                "revision_id": "rev1",
                "revision_date": 1700000000,
                "revision_by": {"kind": "t2", "data": {"name": "mod"}},
                "may_revise": True,
            },
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.read_wiki_page",
            {"subreddit": "rust", "page": "faq/rules", "revision": "rev0"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/faq/rules"
        assert kwargs["params"] == {"v": "rev0"}
        assert result["content_md"] == "# Hi"
        assert result["revision_by"] == "mod"
        assert "content_html" not in result

    def test_page_cannot_escape_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.read_wiki_page",
                {"subreddit": "rust", "page": "../../api/v1/me"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_revisions_for_page(self):
        body = {
            "data": {
                "children": [
                    {
                        "id": "rev1",
                        "page": "index",
                        "timestamp": 1.0,
                        "reason": "typo",
                        "author": {"data": {"name": "mod"}},
                    }
                ],
                "after": "WikiRevision_rev1",
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_wiki_revisions", {"subreddit": "rust", "page": "index"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/revisions/index"
        assert result["revisions"][0]["author"] == "mod"
        assert result["after"] == "WikiRevision_rev1"

    def test_revisions_for_subreddit(self):
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        _adapter_with(session).execute(
            "reddit.list_wiki_revisions", {"subreddit": "rust"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/revisions"

    def test_edit_page(self):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(
            "reddit.edit_wiki_page",
            {
                "subreddit": "rust",
                "page": "index",
                "content": "new",
                "reason": "update",
                "previous": "rev1",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/rust/api/wiki/edit")
        assert kwargs["data"] == {
            "page": "index",
            "content": "new",
            "reason": "update",
            "previous": "rev1",
        }
        assert result == {"ok": True}


# --- moderation and pass 2 coverage -----------------------------------------

T3 = "t3_abc123"
SR = {"subreddit": "rust"}
SR_USER = {"subreddit": "rust", "username": "bob"}
CONV = {"conversation_id": "2gmz"}

SIMPLE_WRITES = [
    ("reddit.approve", {"thing_id": T3}, "POST", "/api/approve", {"id": T3}),
    (
        "reddit.remove",
        {"thing_id": T3, "spam": True},
        "POST",
        "/api/remove",
        {"id": T3, "spam": "true"},
    ),
    (
        "reddit.set_ignore_reports",
        {"thing_id": T3, "ignore": True},
        "POST",
        "/api/ignore_reports",
        {"id": T3},
    ),
    (
        "reddit.set_ignore_reports",
        {"thing_id": T3, "ignore": False},
        "POST",
        "/api/unignore_reports",
        {"id": T3},
    ),
    (
        "reddit.set_locked",
        {"thing_id": T3, "locked": True},
        "POST",
        "/api/lock",
        {"id": T3},
    ),
    (
        "reddit.set_locked",
        {"thing_id": T3, "locked": False},
        "POST",
        "/api/unlock",
        {"id": T3},
    ),
    (
        "reddit.distinguish",
        {"thing_id": "t1_c001", "how": "yes", "sticky": True},
        "POST",
        "/api/distinguish",
        {"id": "t1_c001", "how": "yes", "sticky": "true"},
    ),
    (
        "reddit.set_contest_mode",
        {"thing_id": T3, "enabled": True},
        "POST",
        "/api/set_contest_mode",
        {"id": T3, "state": "true"},
    ),
    (
        "reddit.set_sticky",
        {"thing_id": T3, "sticky": True, "slot": 1, "to_profile": True},
        "POST",
        "/api/set_subreddit_sticky",
        {"id": T3, "state": "true", "num": 1, "to_profile": "true"},
    ),
    (
        "reddit.set_suggested_sort",
        {"thing_id": T3},
        "POST",
        "/api/set_suggested_sort",
        {"id": T3, "sort": "blank"},
    ),
    (
        "reddit.show_comment",
        {"thing_id": "t1_c001"},
        "POST",
        "/api/show_comment",
        {"id": "t1_c001"},
    ),
    (
        "reddit.set_crowd_control_level",
        {"thing_id": T3, "level": 2},
        "POST",
        "/api/update_crowd_control_level",
        {"id": T3, "level": 2},
    ),
    (
        "reddit.ban_user",
        {**SR_USER, "duration": 7, "ban_reason": "spam", "ban_message": "bye"},
        "POST",
        "/r/rust/api/friend",
        {
            "name": "bob",
            "type": "banned",
            "duration": 7,
            "ban_reason": "spam",
            "ban_message": "bye",
        },
    ),
    (
        "reddit.unban_user",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"name": "bob", "type": "banned"},
    ),
    (
        "reddit.mute_user",
        {**SR_USER, "note": "rude"},
        "POST",
        "/r/rust/api/friend",
        {"name": "bob", "type": "muted", "note": "rude"},
    ),
    (
        "reddit.unmute_user",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "muted"},
    ),
    (
        "reddit.add_contributor",
        SR_USER,
        "POST",
        "/r/rust/api/friend",
        {"type": "contributor"},
    ),
    (
        "reddit.remove_contributor",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "contributor"},
    ),
    (
        "reddit.ban_wiki_user",
        {**SR_USER, "duration": 3},
        "POST",
        "/r/rust/api/friend",
        {"type": "wikibanned", "duration": 3},
    ),
    (
        "reddit.unban_wiki_user",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "wikibanned"},
    ),
    (
        "reddit.add_wiki_contributor",
        SR_USER,
        "POST",
        "/r/rust/api/friend",
        {"type": "wikicontributor"},
    ),
    (
        "reddit.remove_wiki_contributor",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "wikicontributor"},
    ),
    (
        "reddit.invite_moderator",
        {**SR_USER, "permissions": ["posts", "mail"]},
        "POST",
        "/r/rust/api/friend",
        {"type": "moderator_invite", "permissions": "-all,+posts,+mail"},
    ),
    (
        "reddit.revoke_moderator_invite",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "moderator_invite"},
    ),
    (
        "reddit.remove_moderator",
        SR_USER,
        "POST",
        "/r/rust/api/unfriend",
        {"type": "moderator"},
    ),
    (
        "reddit.set_moderator_permissions",
        {**SR_USER, "invite": True},
        "POST",
        "/r/rust/api/setpermissions",
        {"name": "bob", "type": "moderator_invite", "permissions": "+all"},
    ),
    (
        "reddit.accept_moderator_invite",
        SR,
        "POST",
        "/r/rust/api/accept_moderator_invite",
        {"api_type": "json"},
    ),
    (
        "reddit.mute_message_author",
        {"id": "t4_m1", "unmute": True},
        "POST",
        "/api/unmute_message_author",
        {"id": "t4_m1"},
    ),
    (
        "reddit.set_quarantine_optin",
        {"subreddit": "q", "opt_in": False},
        "POST",
        "/api/quarantine_optout",
        {"sr_name": "q"},
    ),
    (
        "reddit.add_subreddit_rule",
        {**SR, "short_name": "Be nice", "kind": "comment", "description": "d"},
        "POST",
        "/api/add_subreddit_rule",
        {"r": "rust", "short_name": "Be nice", "kind": "comment", "description": "d"},
    ),
    (
        "reddit.remove_subreddit_rule",
        {**SR, "short_name": "Be nice"},
        "POST",
        "/api/remove_subreddit_rule",
        {"r": "rust", "short_name": "Be nice"},
    ),
    (
        "reddit.reorder_subreddit_rules",
        {**SR, "short_names": ["b", "a"]},
        "POST",
        "/api/reorder_subreddit_rules",
        {"r": "rust", "new_rule_order": "b,a"},
    ),
    (
        "reddit.update_removal_reason",
        {**SR, "reason_id": "r1", "title": "t", "message": "m"},
        "PUT",
        "/api/v1/rust/removal_reasons/r1",
        {"title": "t", "message": "m"},
    ),
    (
        "reddit.update_stylesheet",
        {**SR, "stylesheet": "a{}", "reason": "tweak"},
        "POST",
        "/r/rust/api/subreddit_stylesheet",
        {"op": "save", "stylesheet_contents": "a{}", "reason": "tweak"},
    ),
    (
        "reddit.assign_flair",
        {**SR_USER, "text": "Pro", "css_class": "pro"},
        "POST",
        "/r/rust/api/flair",
        {"name": "bob", "text": "Pro", "css_class": "pro"},
    ),
    (
        "reddit.unassign_flair",
        SR_USER,
        "POST",
        "/r/rust/api/deleteflair",
        {"name": "bob"},
    ),
    (
        "reddit.delete_flair_template",
        {**SR, "flair_template_id": "abc-123"},
        "POST",
        "/r/rust/api/deleteflairtemplate",
        {"flair_template_id": "abc-123"},
    ),
    (
        "reddit.clear_flair_templates",
        {**SR, "flair_type": "USER_FLAIR"},
        "POST",
        "/r/rust/api/clearflairtemplates",
        {"flair_type": "USER_FLAIR"},
    ),
    (
        "reddit.configure_flair",
        {**SR, "user_self_assign": True},
        "POST",
        "/r/rust/api/flairconfig",
        {
            "flair_enabled": "true",
            "flair_position": "right",
            "flair_self_assign_enabled": "true",
            "link_flair_position": "left",
            "link_flair_self_assign_enabled": "false",
        },
    ),
    (
        "reddit.revert_wiki_page",
        {**SR, "page": "index", "revision": "rev-1"},
        "POST",
        "/r/rust/api/wiki/revert",
        {"page": "index", "revision": "rev-1"},
    ),
    (
        "reddit.add_wiki_editor",
        {**SR_USER, "page": "faq/rules"},
        "POST",
        "/r/rust/api/wiki/alloweditor/add",
        {"page": "faq/rules", "username": "bob"},
    ),
    (
        "reddit.remove_wiki_editor",
        {**SR_USER, "page": "index"},
        "POST",
        "/r/rust/api/wiki/alloweditor/del",
        {"page": "index", "username": "bob"},
    ),
    (
        "reddit.archive_modmail",
        CONV,
        "POST",
        "/api/mod/conversations/2gmz/archive",
        None,
    ),
    (
        "reddit.archive_modmail",
        {**CONV, "unarchive": True},
        "POST",
        "/api/mod/conversations/2gmz/unarchive",
        None,
    ),
    (
        "reddit.highlight_modmail",
        {**CONV, "remove": True},
        "DELETE",
        "/api/mod/conversations/2gmz/highlight",
        None,
    ),
    (
        "reddit.unmute_modmail_user",
        CONV,
        "POST",
        "/api/mod/conversations/2gmz/unmute",
        None,
    ),
    (
        "reddit.temp_ban_modmail_user",
        {**CONV, "days": 10},
        "POST",
        "/api/mod/conversations/2gmz/temp_ban",
        {"duration": 10},
    ),
    (
        "reddit.unban_modmail_user",
        CONV,
        "POST",
        "/api/mod/conversations/2gmz/unban",
        None,
    ),
    (
        "reddit.approve_modmail_user",
        {**CONV, "disapprove": True},
        "POST",
        "/api/mod/conversations/2gmz/disapprove",
        None,
    ),
    (
        "reddit.mark_modmail_read",
        {"conversation_ids": ["a1", "b2"], "unread": True},
        "POST",
        "/api/mod/conversations/unread",
        {"conversationIds": "a1,b2"},
    ),
]


class TestSimpleWrites:
    @pytest.mark.parametrize("cap,params,method,path,data", SIMPLE_WRITES)
    def test_request(self, cap, params, method, path, data):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(cap, params, CREDS)
        got_method, url, kwargs = _call(session)
        assert (got_method, url) == (method, f"{API_BASE}{path}")
        for key, value in (data or {}).items():
            assert kwargs["data"][key] == value, key
        assert result == {"ok": True}

    def test_json_errors_raise(self):
        body = {"json": {"errors": [["USER_DOESNT_EXIST", "no user", "name"]]}}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("reddit.ban_user", SR_USER, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "USER_DOESNT_EXIST" in exc.value.message

    def test_empty_response_body_ok(self):
        session = fake_session([FakeResponse(200, text="")])
        result = _adapter_with(session).execute(
            "reddit.approve", {"thing_id": T3}, CREDS
        )
        assert result == {"ok": True}

    def test_username_cannot_escape_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "reddit.ban_user", {"subreddit": "../api", "username": "bob"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_permission(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.invite_moderator", {**SR_USER, "permissions": ["root"]}, CREDS
            )

    def test_mute_days_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.mute_modmail_user", {**CONV, "days": 5}, CREDS)

    def test_mute_modmail_sends_hours(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.mute_modmail_user", {**CONV, "days": 7}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/2gmz/mute"
        assert kwargs["params"] == {"num_hours": 168}

    def test_highlight_post(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute("reddit.highlight_modmail", CONV, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/api/mod/conversations/2gmz/highlight",
        )

    def test_crowd_control_level_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.set_crowd_control_level", {"thing_id": T3, "level": 9}, CREDS
            )


class TestModActions:
    def test_add_removal_reason(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.add_removal_reason",
            {"item_ids": [T3], "reason_id": "r1", "mod_note": "dup"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/api/v1/modactions/removal_reasons",
        )
        assert json.loads(kwargs["data"]["json"]) == {
            "item_ids": [T3],
            "reason_id": "r1",
            "mod_note": "dup",
        }

    def test_add_removal_reason_requires_reason(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.add_removal_reason", {"item_ids": [T3]}, CREDS)

    def test_send_removal_message_comment(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.send_removal_message",
            {"thing_id": "t1_c001", "message": "Rule 1", "type": "private"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/v1/modactions/removal_comment_message"
        assert json.loads(kwargs["data"]["json"]) == {
            "item_id": ["t1_c001"],
            "message": "Rule 1",
            "title": "ignored",
            "type": "private",
        }

    def test_send_removal_message_post(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.send_removal_message", {"thing_id": T3, "message": "x"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/modactions/removal_link_message"

    def test_send_removal_message_rejects_message_fullname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.send_removal_message",
                {"thing_id": "t4_m1", "message": "x"},
                CREDS,
            )


class TestModQueueAndLog:
    def test_mod_queue(self):
        reported = {
            **POST_T3,
            "data": {
                **POST_T3["data"],
                "num_reports": 2,
                "user_reports": [["spam", 2]],
            },
        }
        body = {"data": {"children": [reported, COMMENT_T1], "after": "t1_c001"}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_mod_queue",
            {"subreddit": "mod", "where": "reports", "only": "links"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/mod/about/reports"
        assert kwargs["params"]["only"] == "links"
        assert result["items"][0]["num_reports"] == 2
        assert result["items"][0]["kind"] == "t3"
        assert result["items"][1]["body"] == "nice post"
        assert result["after"] == "t1_c001"

    def test_mod_queue_rejects_bad_where(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.list_mod_queue", {"subreddit": "rust", "where": "x"}, CREDS
            )

    def test_mod_log(self):
        body = {
            "data": {
                "children": [
                    {
                        "kind": "modaction",
                        "data": {
                            "id": "ModAction_1",
                            "action": "removelink",
                            "mod": "alice",
                            "target_fullname": T3,
                        },
                    }
                ],
                "after": "ModAction_1",
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_mod_log",
            {"subreddit": "rust", "type": "removelink", "limit": 1000},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/about/log"
        assert kwargs["params"] == {"limit": 500, "type": "removelink"}
        assert result["actions"][0]["action"] == "removelink"
        assert result["after"] == "ModAction_1"


class TestMembers:
    def test_list_members(self):
        body = {
            "kind": "UserList",
            "data": {
                "children": [
                    {"name": "bob", "id": "t2_b", "date": 1.0, "days_left": 3}
                ],
                "after": None,
            },
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_subreddit_members",
            {"subreddit": "rust", "where": "banned", "username": "bob"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/about/banned"
        assert kwargs["params"]["user"] == "bob"
        assert result["members"][0]["days_left"] == 3

    def test_list_moderator_invites(self):
        body = {
            "moderators": [
                {"username": "bob", "id": "t2_b", "moderatorPermissions": {"all": True}}
            ]
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_moderator_invites", SR, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/rust/moderators_invited"
        assert result["invites"][0]["name"] == "bob"

    def test_leave_moderator_resolves_fullname(self):
        about = {"data": {"name": "t5_rust"}}
        session = fake_session(
            [FakeResponse(200, json_body=about), FakeResponse(200, json_body={})]
        )
        result = _adapter_with(session).execute("reddit.leave_moderator", SR, CREDS)
        assert _call(session, 0)[1] == f"{API_BASE}/r/rust/about"
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/leavemoderator")
        assert kwargs["data"] == {"id": "t5_rust"}
        assert result == {"ok": True}

    def test_leave_contributor_resolves_fullname(self):
        about = {"data": {"name": "t5_rust"}}
        session = fake_session(
            [FakeResponse(200, json_body=about), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute("reddit.leave_contributor", SR, CREDS)
        _, about_url, _ = _call(session, 0)
        method, url, kwargs = _call(session)
        assert about_url == f"{API_BASE}/r/rust/about"
        assert (method, url) == ("POST", f"{API_BASE}/api/leavecontributor")
        assert kwargs["data"] == {"id": "t5_rust"}

    def test_leave_contributor_unknown_subreddit(self):
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("reddit.leave_contributor", SR, CREDS)
        assert exc.value.code == NOT_FOUND


class TestSubredditSettings:
    def test_get_settings(self):
        body = {"kind": "subreddit_settings", "data": {"title": "Rust"}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_subreddit_settings", SR, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/about/edit"
        assert result == {"settings": {"title": "Rust"}}

    def test_update_settings_merges_current(self):
        current = {
            "data": {
                "subreddit_id": "t5_rust",
                "title": "Rust",
                "subreddit_type": "public",
                "over_18": False,
                "language": "en",
                "domain": None,
                "content_options": "any",
            }
        }
        session = fake_session(
            [FakeResponse(200, json_body=current), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_subreddit_settings",
            {**SR, "title": "Rustaceans", "over_18": True},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/site_admin")
        assert kwargs["data"] == {
            "sr": "t5_rust",
            "api_type": "json",
            "title": "Rustaceans",
            "type": "public",
            "over_18": "true",
            "lang": "en",
            "link_type": "any",
        }

    def test_update_settings_maps_wiki_edit_mode(self):
        current = {"data": {"subreddit_id": "t5_rust", "wikimode": "modonly"}}
        session = fake_session(
            [FakeResponse(200, json_body=current), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_subreddit_settings",
            {**SR, "wiki_edit_mode": "anyone"},
            CREDS,
        )
        _, _, kwargs = _call(session)
        assert kwargs["data"]["wikimode"] == "anyone"
        assert "wiki_edit_mode" not in kwargs["data"]

    def test_update_settings_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.update_subreddit_settings", SR, CREDS)

    def test_update_rule_merges_existing(self):
        rules = {
            "rules": [
                {
                    "short_name": "Be nice",
                    "kind": "all",
                    "description": "old",
                    "violation_reason": "Not nice",
                }
            ]
        }
        session = fake_session(
            [FakeResponse(200, json_body=rules), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_subreddit_rule",
            {**SR, "old_short_name": "Be nice", "description": "new"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/update_subreddit_rule"
        assert kwargs["data"]["description"] == "new"
        assert kwargs["data"]["violation_reason"] == "Not nice"
        assert kwargs["data"]["short_name"] == "Be nice"

    def test_update_rule_missing(self):
        session = fake_session([FakeResponse(200, json_body={"rules": []})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.update_subreddit_rule",
                {**SR, "old_short_name": "nope"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_list_removal_reasons_in_order(self):
        body = {
            "data": {
                "a": {"id": "a", "title": "A", "message": "ma"},
                "b": {"id": "b", "title": "B", "message": "mb"},
            },
            "order": ["b", "a"],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_removal_reasons", SR, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/rust/removal_reasons"
        assert [r["id"] for r in result["reasons"]] == ["b", "a"]

    def test_create_removal_reason(self):
        session = fake_session([FakeResponse(200, json_body={"id": "r9"})])
        result = _adapter_with(session).execute(
            "reddit.create_removal_reason",
            {**SR, "title": "Spam", "message": "No spam"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/rust/removal_reasons")
        assert kwargs["data"] == {"title": "Spam", "message": "No spam"}
        assert result == {"id": "r9"}

    def test_delete_removal_reason(self):
        session = fake_session([FakeResponse(204, text="")])
        _adapter_with(session).execute(
            "reddit.delete_removal_reason", {**SR, "reason_id": "r9"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "DELETE",
            f"{API_BASE}/api/v1/rust/removal_reasons/r9",
        )

    def test_traffic(self):
        body = {"day": [[1, 2, 3, 4]], "hour": [], "month": [[1, 2, 3]]}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute("reddit.get_traffic", SR, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/about/traffic"
        assert result == {"hour": [], "day": [[1, 2, 3, 4]], "month": [[1, 2, 3]]}

    def test_stylesheet(self):
        body = {
            "data": {
                "stylesheet": "a{}",
                "images": [{"name": "logo", "url": "u", "link": "url(%%logo%%)"}],
                "subreddit_id": "t5_rust",
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute("reddit.get_stylesheet", SR, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/about/stylesheet"
        assert result["stylesheet"] == "a{}"
        assert result["images"][0]["name"] == "logo"


class TestModFlair:
    def test_flair_choices(self):
        body = {"current": {"flair_text": "x"}, "choices": [{"flair_text": "y"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_flair_choices", {**SR, "link": T3}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/rust/api/flairselector")
        assert kwargs["data"] == {"link": T3}
        assert result["choices"] == [{"flair_text": "y"}]

    def test_list_assignments(self):
        body = {
            "users": [{"user": "bob", "flair_text": "Pro", "flair_css_class": None}],
            "next": "t2_b",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_flair_assignments", {**SR, "limit": 5000}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/flairlist"
        assert kwargs["params"]["limit"] == 1000
        assert result["users"][0]["user"] == "bob"
        assert result["after"] == "t2_b"

    def test_assign_requires_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.assign_flair", SR, CREDS)

    def test_bulk_assign_escapes_csv(self):
        reply = [{"ok": True, "status": "added flair for user bob"}]
        session = fake_session([FakeResponse(200, json_body=reply)])
        result = _adapter_with(session).execute(
            "reddit.bulk_assign_flair",
            {
                **SR,
                "assignments": [
                    {"username": "bob", "text": "Hi, there"},
                    {"username": "eve"},
                ],
            },
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/flaircsv"
        assert kwargs["data"]["flair_csv"] == 'bob,"Hi, there",\neve,,\n'
        assert result["results"] == reply

    def test_bulk_assign_limit(self):
        adapter = _adapter_with(fake_session([]))
        rows = [{"username": f"u{i}"} for i in range(101)]
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.bulk_assign_flair", {**SR, "assignments": rows}, CREDS
            )

    def test_create_template(self):
        reply = {"id": "tpl-1", "text": "News", "type": "text", "mod_only": True}
        session = fake_session([FakeResponse(200, json_body=reply)])
        result = _adapter_with(session).execute(
            "reddit.create_flair_template",
            {
                **SR,
                "flair_type": "LINK_FLAIR",
                "text": "News",
                "mod_only": True,
                "text_color": "light",
            },
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/flairtemplate_v2"
        assert kwargs["data"]["flair_type"] == "LINK_FLAIR"
        assert kwargs["data"]["mod_only"] == "true"
        assert kwargs["data"]["text_editable"] == "false"
        assert result["template"]["id"] == "tpl-1"

    def test_update_template_merges_current(self):
        templates = [
            {
                "id": "tpl-1",
                "text": "News",
                "text_editable": True,
                "background_color": "#fff",
                "text_color": "dark",
            }
        ]
        session = fake_session(
            [
                FakeResponse(200, json_body=templates),
                FakeResponse(200, json_body={"id": "tpl-1", "text": "Updates"}),
            ]
        )
        _adapter_with(session).execute(
            "reddit.update_flair_template",
            {
                **SR,
                "flair_type": "USER_FLAIR",
                "flair_template_id": "tpl-1",
                "text": "Updates",
            },
            CREDS,
        )
        _, list_url, _ = _call(session, 0)
        _, url, kwargs = _call(session)
        assert list_url == f"{API_BASE}/r/rust/api/user_flair_v2"
        assert url == f"{API_BASE}/r/rust/api/flairtemplate_v2"
        assert kwargs["data"]["text"] == "Updates"
        assert kwargs["data"]["background_color"] == "#fff"
        assert kwargs["data"]["text_editable"] == "true"
        assert kwargs["data"]["flair_template_id"] == "tpl-1"

    def test_update_template_missing(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.update_flair_template",
                {**SR, "flair_type": "LINK_FLAIR", "flair_template_id": "nope"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_reorder_templates(self):
        session = fake_session([FakeResponse(200, text="")])
        _adapter_with(session).execute(
            "reddit.reorder_flair_templates",
            {**SR, "flair_type": "LINK_FLAIR", "template_ids": ["b-2", "a-1"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/r/rust/api/flair_template_order")
        assert kwargs["params"] == {"flair_type": "LINK_FLAIR", "subreddit": "rust"}
        assert kwargs["json"] == ["b-2", "a-1"]


class TestModWiki:
    def test_discussions(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        result = _adapter_with(session).execute(
            "reddit.list_wiki_discussions", {**SR, "page": "index"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/discussions/index"
        assert result["posts"][0]["id"] == "abc123"

    def test_hide_revision(self):
        session = fake_session([FakeResponse(200, json_body={"status": True})])
        result = _adapter_with(session).execute(
            "reddit.hide_wiki_revision",
            {**SR, "page": "index", "revision": "rev-1"},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/wiki/hide"
        assert kwargs["data"] == {"page": "index", "revision": "rev-1"}
        assert result == {"hidden": True}

    def test_settings(self):
        body = {
            "data": {
                "permlevel": 1,
                "listed": True,
                "editors": [{"kind": "t2", "data": {"name": "bob"}}],
            }
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_wiki_page_settings", {**SR, "page": "index"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/wiki/settings/index"
        assert result == {
            "page": "index",
            "permlevel": 1,
            "listed": True,
            "editors": ["bob"],
        }

    def test_update_settings_keeps_listed(self):
        current = {"data": {"permlevel": 0, "listed": False, "editors": []}}
        reply = {"data": {"permlevel": 2, "listed": False, "editors": []}}
        session = fake_session(
            [FakeResponse(200, json_body=current), FakeResponse(200, json_body=reply)]
        )
        result = _adapter_with(session).execute(
            "reddit.update_wiki_page_settings",
            {**SR, "page": "index", "permlevel": 2},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/rust/wiki/settings/index")
        assert kwargs["data"] == {"permlevel": 2, "listed": "false"}
        assert result["permlevel"] == 2


MODMAIL_THREAD = {
    "conversation": {
        "id": "2gmz",
        "subject": "Ban appeal",
        "state": 1,
        "owner": {"displayName": "rust"},
        "participant": {"name": "bob"},
        "authors": [{"name": "bob"}, {"name": "alice"}],
        "numMessages": 2,
        "objIds": [{"id": "m1", "key": "messages"}, {"id": "m2", "key": "messages"}],
    },
    "messages": {
        "m2": {
            "id": "m2",
            "bodyMarkdown": "no",
            "author": {"name": "alice", "isMod": True},
        },
        "m1": {"id": "m1", "bodyMarkdown": "please", "author": {"name": "bob"}},
    },
}


class TestModmail:
    def test_list(self):
        body = {
            "conversations": {"2gmz": MODMAIL_THREAD["conversation"]},
            "conversationIds": ["2gmz"],
            "messages": {},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_modmail",
            {"subreddits": ["rust", "golang"], "state": "appeals", "limit": 1},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations"
        assert kwargs["params"]["entity"] == "rust,golang"
        assert kwargs["params"]["state"] == "appeals"
        conv = result["conversations"][0]
        assert conv["subreddit"] == "rust"
        assert conv["participant"] == "bob"
        assert result["after"] == "2gmz"

    def test_get_thread_in_order(self):
        session = fake_session([FakeResponse(200, json_body=MODMAIL_THREAD)])
        result = _adapter_with(session).execute(
            "reddit.get_modmail", {**CONV, "mark_read": True}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/2gmz"
        assert kwargs["params"] == {"markRead": "true"}
        assert [m["id"] for m in result["messages"]] == ["m1", "m2"]
        assert result["messages"][1]["is_mod"] is True

    def test_conversation_id_validated(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.get_modmail", {"conversation_id": "../x"}, CREDS)

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body=MODMAIL_THREAD)])
        result = _adapter_with(session).execute(
            "reddit.create_modmail",
            {**SR, "to": "bob", "subject": "Hi", "body": "Hello", "hide_author": True},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/mod/conversations")
        assert kwargs["data"] == {
            "srName": "rust",
            "subject": "Hi",
            "body": "Hello",
            "to": "bob",
            "isAuthorHidden": "true",
        }
        assert result["conversation"]["id"] == "2gmz"

    def test_reply(self):
        session = fake_session([FakeResponse(200, json_body=MODMAIL_THREAD)])
        _adapter_with(session).execute(
            "reddit.reply_modmail", {**CONV, "body": "ok", "internal": True}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/mod/conversations/2gmz")
        assert kwargs["data"]["isInternal"] == "true"

    def test_bulk_read(self):
        reply = {"conversation_ids": ["a1"]}
        session = fake_session([FakeResponse(200, json_body=reply)])
        result = _adapter_with(session).execute(
            "reddit.bulk_read_modmail", {"subreddits": ["rust"], "state": "new"}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/bulk/read"
        assert kwargs["data"] == {"entity": "rust", "state": "new"}
        assert result == {"conversation_ids": ["a1"]}

    def test_bulk_read_admin_state(self):
        session = fake_session([FakeResponse(200, json_body={"conversation_ids": []})])
        _adapter_with(session).execute(
            "reddit.bulk_read_modmail",
            {"subreddits": ["rust"], "state": "admin"},
            CREDS,
        )
        _, _, kwargs = _call(session)
        assert kwargs["data"]["state"] == "admin"

    def test_unread_count(self):
        session = fake_session([FakeResponse(200, json_body={"new": 2})])
        result = _adapter_with(session).execute(
            "reddit.get_modmail_unread_count", {}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/unread/count"
        assert result == {"counts": {"new": 2}}

    def test_subreddits(self):
        body = {"subreddits": {"t5_r": {"display_name": "rust", "id": "t5_r"}}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_modmail_subreddits", {}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/subreddits"
        assert result["subs"][0]["name"] == "rust"

    def test_user(self):
        session = fake_session([FakeResponse(200, json_body={"name": "bob"})])
        result = _adapter_with(session).execute("reddit.get_modmail_user", CONV, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/mod/conversations/2gmz/user"
        assert result == {"user": {"name": "bob"}}


MOD_NOTE = {
    "id": "ModNote_1",
    "type": "NOTE",
    "subreddit": "rust",
    "user": "bob",
    "operator": "alice",
    "user_note_data": {"note": "watch", "label": "SPAM_WATCH"},
    "mod_action_data": {},
}


class TestModNotes:
    def test_list(self):
        body = {"mod_notes": [MOD_NOTE], "end_cursor": "c1", "has_next_page": True}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_mod_notes", {**SR_USER, "filter": "NOTE"}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/notes"
        assert kwargs["params"] == {
            "subreddit": "rust",
            "user": "bob",
            "limit": 25,
            "filter": "NOTE",
        }
        assert result["notes"][0]["label"] == "SPAM_WATCH"
        assert result["before"] == "c1"

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"created": MOD_NOTE})])
        result = _adapter_with(session).execute(
            "reddit.create_mod_note",
            {**SR_USER, "note": "watch", "label": "SPAM_WATCH", "reddit_id": T3},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/mod/notes")
        assert kwargs["data"] == {
            "subreddit": "rust",
            "user": "bob",
            "note": "watch",
            "label": "SPAM_WATCH",
            "reddit_id": T3,
        }
        assert result["note"]["id"] == "ModNote_1"

    def test_create_user_summary_label(self):
        session = fake_session([FakeResponse(200, json_body={"created": MOD_NOTE})])
        _adapter_with(session).execute(
            "reddit.create_mod_note",
            {**SR_USER, "note": "regular", "label": "USER_SUMMARY"},
            CREDS,
        )
        _, _, kwargs = _call(session)
        assert kwargs["data"]["label"] == "USER_SUMMARY"

    def test_create_bad_label(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.create_mod_note", {**SR_USER, "note": "x", "label": "X"}, CREDS
            )

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.delete_mod_note", {**SR_USER, "note_id": "ModNote_1"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/api/mod/notes")
        assert kwargs["params"]["note_id"] == "ModNote_1"

    def test_recent(self):
        session = fake_session(
            [FakeResponse(200, json_body={"mod_notes": [MOD_NOTE, None]})]
        )
        result = _adapter_with(session).execute(
            "reddit.list_recent_mod_notes",
            {
                "pairs": [
                    {"subreddit": "rust", "username": "bob"},
                    {"subreddit": "go", "username": "eve"},
                ]
            },
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/mod/notes/recent"
        assert kwargs["params"] == {"subreddits": "rust,go", "users": "bob,eve"}
        assert result["notes"][1] is None


class TestPass2Misc:
    def test_set_prefs(self):
        session = fake_session([FakeResponse(200, json_body={"nightmode": True})])
        result = _adapter_with(session).execute(
            "reddit.set_prefs", {"nightmode": True, "bogus": 1}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/api/v1/me/prefs")
        assert kwargs["json"] == {"nightmode": True}
        assert result == {"prefs": {"nightmode": True}}

    def test_set_prefs_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.set_prefs", {}, CREDS)

    def test_unblock_user(self):
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.unblock_user", {"username": "bob"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/all/api/unfriend")
        assert kwargs["data"]["container"] == "t2_u1"
        assert kwargs["data"]["type"] == "enemy"

    def test_unblock_user_requires_account_id(self):
        session = fake_session([FakeResponse(200, json_body={"name": "alice"})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.unblock_user", {"username": "bob"}, CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_unblock_subreddit(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": {"name": "t5_rust"}}),
                FakeResponse(200, json_body={}),
            ]
        )
        _adapter_with(session).execute("reddit.unblock_subreddit", SR, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/unblock_subreddit"
        assert kwargs["data"] == {"id": "t5_rust"}

    def test_saved_categories(self):
        body = {"categories": [{"category": "recipes"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_saved_categories", {}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/saved_categories"
        assert result == {"categories": ["recipes"]}

    def test_domain(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        result = _adapter_with(session).execute(
            "reddit.list_domain", {"domain": "example.com", "sort": "new"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/domain/example.com/new"
        assert result["posts"][0]["id"] == "abc123"

    def test_domain_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        for bad in ("a..b", "../x", "a/b"):
            with pytest.raises(ExecutionError):
                adapter.execute("reddit.list_domain", {"domain": bad}, CREDS)

    def test_user_moderated_subreddits(self):
        body = {"data": [{"sr": "rust", "title": "Rust", "subscribers": 5}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_user_moderated_subreddits", {"username": "bob"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/user/bob/moderated_subreddits"
        assert result["subs"][0] == {
            "name": "rust",
            "display_name": "Rust",
            "subscribers": 5,
            "over18": False,
            "url": None,
        }

    def test_sticky_from_redirect(self):
        resp = FakeResponse(
            302,
            text="",
            headers={"Location": "https://oauth.reddit.com/comments/abc123/title/"},
        )
        session = fake_session([resp])
        result = _adapter_with(session).execute(
            "reddit.get_sticky", {**SR, "slot": 2}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/about/sticky"
        assert kwargs["params"] == {"num": 2}
        assert kwargs["allow_redirects"] is False
        assert result == {"post_id": "abc123", "name": "t3_abc123"}

    def test_sticky_followed_listing(self):
        session = fake_session([FakeResponse(200, json_body=[LISTING_POSTS, {}])])
        result = _adapter_with(session).execute("reddit.get_sticky", SR, CREDS)
        assert result == {"post_id": "abc123", "name": "t3_abc123"}

    def test_sticky_none(self):
        session = fake_session([FakeResponse(302, text="", headers={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("reddit.get_sticky", SR, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_list_user_posts_gilded(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        _adapter_with(session).execute(
            "reddit.list_user_posts", {"username": "bob", "filter": "gilded"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/user/bob/gilded"


# --- pass 3: widgets, emoji, collections, live, announcements, filters --------

LIVE_ID = "ukaeu1ik4sw5"
UPD = "ff87068e-a126-11e3-9f93-12313b0b3603"
COLL_ID = "c7e4a1b2-0000-4000-8000-000000000001"
LIVE = {"thread_id": LIVE_ID}

PASS3_WRITES = [
    (
        "reddit.set_reports_snoozed",
        {"thing_id": T3, "reason": "spam", "snoozed": True},
        "POST",
        "/api/snooze_reports",
        {"id": T3, "reason": "spam"},
    ),
    (
        "reddit.set_reports_snoozed",
        {"thing_id": T3, "reason": "spam", "snoozed": False},
        "POST",
        "/api/unsnooze_reports",
        {"id": T3, "reason": "spam"},
    ),
    (
        "reddit.report_user",
        {"username": "bob", "reason": "harassment"},
        "POST",
        "/api/report_user",
        {"user": "bob", "reason": "harassment"},
    ),
    (
        "reddit.follow_post",
        {"thing_id": T3, "follow": False},
        "POST",
        "/api/follow_post",
        {"fullname": T3, "follow": "false"},
    ),
    (
        "reddit.mark_visited",
        {"post_ids": [T3, "t3_def456"]},
        "POST",
        "/api/store_visits",
        {"links": "t3_abc123,t3_def456"},
    ),
    (
        "reddit.delete_subreddit_image",
        {**SR, "image": "banner"},
        "POST",
        "/r/rust/api/delete_sr_banner",
        {"api_type": "json"},
    ),
    (
        "reddit.delete_subreddit_image",
        {**SR, "image": "stylesheet_image", "img_name": "logo"},
        "POST",
        "/r/rust/api/delete_sr_img",
        {"img_name": "logo"},
    ),
    (
        "reddit.mark_announcements_read",
        {"ids": ["ann_4sc833"]},
        "POST",
        "/api/announcements/v1/read",
        {"ids": "ann_4sc833"},
    ),
    (
        "reddit.mark_announcements_read",
        {"all": True},
        "POST",
        "/api/announcements/v1/read_all",
        None,
    ),
    (
        "reddit.hide_announcements",
        {"ids": ["ann_1", "ann_2"]},
        "POST",
        "/api/announcements/v1/hide",
        {"ids": "ann_1,ann_2"},
    ),
    (
        "reddit.delete_emoji",
        {**SR, "name": "party_parrot"},
        "DELETE",
        "/api/v1/rust/emoji/party_parrot",
        None,
    ),
    (
        "reddit.set_emoji_size",
        {**SR, "height": 32, "width": 32},
        "POST",
        "/api/v1/rust/emoji_custom_size",
        {"height": 32, "width": 32},
    ),
    (
        "reddit.delete_widget",
        {**SR, "widget_id": "widget_abc"},
        "DELETE",
        "/r/rust/api/widget/widget_abc",
        None,
    ),
    (
        "reddit.follow_collection",
        {"collection_id": COLL_ID},
        "POST",
        "/api/v1/collections/follow_collection",
        {"collection_id": COLL_ID, "follow": "true"},
    ),
    (
        "reddit.delete_collection",
        {"collection_id": COLL_ID},
        "POST",
        "/api/v1/collections/delete_collection",
        {"collection_id": COLL_ID},
    ),
    (
        "reddit.add_collection_post",
        {"collection_id": COLL_ID, "post_id": T3},
        "POST",
        "/api/v1/collections/add_post_to_collection",
        {"collection_id": COLL_ID, "link_fullname": T3},
    ),
    (
        "reddit.remove_collection_post",
        {"collection_id": COLL_ID, "post_id": T3},
        "POST",
        "/api/v1/collections/remove_post_in_collection",
        {"link_fullname": T3},
    ),
    (
        "reddit.reorder_collection",
        {"collection_id": COLL_ID, "post_ids": ["t3_b", "t3_a"]},
        "POST",
        "/api/v1/collections/reorder_collection",
        {"link_ids": "t3_b,t3_a"},
    ),
    (
        "reddit.post_live_update",
        {**LIVE, "body": "Update one"},
        "POST",
        f"/api/live/{LIVE_ID}/update",
        {"body": "Update one", "api_type": "json"},
    ),
    (
        "reddit.close_live_thread",
        LIVE,
        "POST",
        f"/api/live/{LIVE_ID}/close_thread",
        {"api_type": "json"},
    ),
    (
        "reddit.delete_live_update",
        {**LIVE, "update_id": f"LiveUpdate_{UPD}"},
        "POST",
        f"/api/live/{LIVE_ID}/delete_update",
        {"id": f"LiveUpdate_{UPD}"},
    ),
    (
        "reddit.strike_live_update",
        {**LIVE, "update_id": UPD},
        "POST",
        f"/api/live/{LIVE_ID}/strike_update",
        {"id": f"LiveUpdate_{UPD}"},
    ),
    (
        "reddit.invite_live_contributor",
        {**LIVE, "username": "bob", "permissions": ["update", "edit"]},
        "POST",
        f"/api/live/{LIVE_ID}/invite_contributor",
        {
            "name": "bob",
            "type": "liveupdate_contributor_invite",
            "permissions": "-all,+update,+edit",
        },
    ),
    (
        "reddit.accept_live_invite",
        LIVE,
        "POST",
        f"/api/live/{LIVE_ID}/accept_contributor_invite",
        None,
    ),
    (
        "reddit.leave_live_thread",
        LIVE,
        "POST",
        f"/api/live/{LIVE_ID}/leave_contributor",
        None,
    ),
    (
        "reddit.set_live_contributor_permissions",
        {**LIVE, "username": "bob", "invite": True},
        "POST",
        f"/api/live/{LIVE_ID}/set_contributor_permissions",
        {"type": "liveupdate_contributor_invite", "permissions": "+all"},
    ),
    (
        "reddit.report_live_thread",
        {**LIVE, "reason": "spam"},
        "POST",
        f"/api/live/{LIVE_ID}/report",
        {"type": "spam"},
    ),
    (
        "reddit.set_live_discussion_hidden",
        {**LIVE, "post_id": "abc123", "hidden": True},
        "POST",
        f"/api/live/{LIVE_ID}/hide_discussion",
        {"link": "abc123"},
    ),
    (
        "reddit.set_live_discussion_hidden",
        {**LIVE, "post_id": "abc123", "hidden": False},
        "POST",
        f"/api/live/{LIVE_ID}/unhide_discussion",
        {"link": "abc123"},
    ),
]


class TestPass3Writes:
    @pytest.mark.parametrize("cap,params,method,path,data", PASS3_WRITES)
    def test_request(self, cap, params, method, path, data):
        session = fake_session([FakeResponse(200, json_body={})])
        result = _adapter_with(session).execute(cap, params, CREDS)
        got_method, url, kwargs = _call(session)
        assert (got_method, url) == (method, f"{API_BASE}{path}")
        for key, value in (data or {}).items():
            assert kwargs["data"][key] == value, key
        assert result == {"ok": True}

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("reddit.follow_post", {"thing_id": "t1_c001"}),
            ("reddit.mark_visited", {"post_ids": []}),
            ("reddit.hide_announcements", {"ids": ["t3_x"]}),
            ("reddit.delete_emoji", {**SR, "name": "../x"}),
            ("reddit.delete_widget", {**SR, "widget_id": "../widget"}),
            ("reddit.add_collection_post", {"collection_id": "a/b", "post_id": T3}),
            ("reddit.close_live_thread", {"thread_id": "../api"}),
            ("reddit.delete_live_update", {**LIVE, "update_id": "nope"}),
            (
                "reddit.invite_live_contributor",
                {**LIVE, "username": "bob", "permissions": ["root"]},
            ),
            ("reddit.report_live_thread", {**LIVE, "reason": "boring"}),
            ("reddit.delete_subreddit_image", {**SR, "image": "stylesheet_image"}),
            ("reddit.set_emoji_size", {**SR, "height": 10}),
            ("reddit.set_reports_snoozed", {"thing_id": T3, "reason": "spam"}),
        ],
    )
    def test_rejects_bad_input(self, cap, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_live_json_errors_raise(self):
        body = {"json": {"errors": [["LIVEUPDATE_NO_INVITE_FOUND", "no", "id"]]}}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("reddit.accept_live_invite", LIVE, CREDS)
        assert "LIVEUPDATE_NO_INVITE_FOUND" in exc.value.message


class TestPass3Reads:
    def test_users_by_id(self):
        body = {"t2_u1": {"name": "bob", "link_karma": 3, "created_utc": 1.0}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.get_users_by_id", {"account_ids": ["t2_u1", "t2_u2"]}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/api/user_data_by_account_ids")
        assert kwargs["params"] == {"ids": "t2_u1,t2_u2"}
        assert result["users"] == [
            {
                "id": "t2_u1",
                "name": "bob",
                "created_utc": 1.0,
                "link_karma": 3,
                "comment_karma": 0,
                "profile_img": None,
                "profile_over_18": False,
            }
        ]

    def test_submit_text(self):
        body = {"submit_text": "Be nice", "submit_text_html": "<p>Be nice</p>"}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute("reddit.get_submit_text", SR, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/r/rust/api/submit_text"
        assert result == body

    def test_autocomplete(self):
        listing = {
            "data": {
                "children": [
                    {"kind": "t5", "data": {"display_name": "rust", "subscribers": 9}},
                    {"kind": "t2", "data": {"name": "rustacean", "id": "u9"}},
                ]
            }
        }
        session = fake_session([FakeResponse(200, json_body=listing)])
        result = _adapter_with(session).execute(
            "reddit.autocomplete_subreddits",
            {"query": "rus", "limit": 50, "include_profiles": True},
            CREDS,
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/subreddit_autocomplete_v2"
        assert kwargs["params"] == {
            "query": "rus",
            "limit": 10,
            "include_over_18": "false",
            "include_profiles": "true",
        }
        assert result["subs"][0]["name"] == "rust"
        assert result["users"][0]["name"] == "rustacean"

    def test_autocomplete_query_too_long(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.autocomplete_subreddits", {"query": "x" * 26}, CREDS
            )

    def test_announcements(self):
        body = {
            "after": "ann_2",
            "before": None,
            "data": [{"id": "ann_1", "subject": "Hi", "body": "b", "read_at": None}],
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_announcements", {"limit": 5, "after": "ann_0"}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/announcements/v1"
        assert kwargs["params"] == {"limit": 5, "after": "ann_0"}
        assert result["announcements"][0]["id"] == "ann_1"
        assert result["after"] == "ann_2"

    def test_feed_filters(self):
        multi = {"kind": "LabeledMulti", "data": {"subreddits": [{"name": "memes"}]}}
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(200, json_body=multi)]
        )
        result = _adapter_with(session).execute(
            "reddit.list_feed_filters", {"feed": "popular"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/filter/user/alice/f/popular"
        assert result == {"subreddits": ["memes"]}

    def test_add_feed_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.add_feed_filter", {"subreddit": "memes"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "PUT",
            f"{API_BASE}/api/filter/user/alice/f/all/r/memes",
        )
        assert json.loads(kwargs["data"]["model"]) == {"name": "memes"}

    def test_remove_feed_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body=ME), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.remove_feed_filter", {"subreddit": "memes", "feed": "all"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == (
            "DELETE",
            f"{API_BASE}/api/filter/user/alice/f/all/r/memes",
        )

    def test_feed_filter_bad_feed(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.list_feed_filters", {"feed": "home"}, CREDS)


EMOJIS = {
    "snoomojis": {"cake": {"url": "https://e/cake.png", "created_by": "reddit"}},
    "t5_rust": {
        "ferris": {
            "url": "https://e/ferris.png",
            "created_by": "t2_u1",
            "mod_flair_only": False,
            "post_flair_allowed": True,
            "user_flair_allowed": False,
        }
    },
}


class TestEmoji:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=EMOJIS)])
        result = _adapter_with(session).execute("reddit.list_emojis", SR, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/v1/rust/emojis/all"
        by_name = {e["name"]: e for e in result["emojis"]}
        assert by_name["cake"]["source"] == "snoomoji"
        assert by_name["ferris"] == {
            "name": "ferris",
            "url": "https://e/ferris.png",
            "source": "subreddit",
            "created_by": "t2_u1",
            "mod_flair_only": False,
            "post_flair_allowed": True,
            "user_flair_allowed": False,
        }

    def test_update_merges_current_flags(self):
        session = fake_session(
            [FakeResponse(200, json_body=EMOJIS), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_emoji",
            {**SR, "name": "ferris", "mod_flair_only": True},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/v1/rust/emoji_permissions")
        assert kwargs["data"] == {
            "name": "ferris",
            "mod_flair_only": "true",
            "post_flair_allowed": "true",
            "user_flair_allowed": "false",
        }

    def test_update_unknown_emoji(self):
        session = fake_session([FakeResponse(200, json_body=EMOJIS)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.update_emoji",
                {**SR, "name": "cake", "mod_flair_only": True},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_update_requires_flag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.update_emoji", {**SR, "name": "ferris"}, CREDS)

    def test_size_disable(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute("reddit.set_emoji_size", SR, CREDS)
        _, _, kwargs = _call(session)
        assert kwargs["data"] == {}


WIDGETS = {
    "items": {
        "widget_text": {
            "id": "widget_text",
            "kind": "textarea",
            "shortName": "About",
            "text": "Hello",
            "textHtml": "<p>Hello</p>",
            "styles": {"backgroundColor": "#FFFFFF", "headerColor": ""},
        },
        "widget_comm": {
            "id": "widget_comm",
            "kind": "community-list",
            "shortName": "Friends",
            "data": [{"name": "golang", "subscribers": 5}],
            "styles": {"backgroundColor": "", "headerColor": ""},
        },
    },
    "layout": {
        "idCardWidget": "widget_id-card",
        "moderatorWidget": "widget_mods",
        "sidebar": {"order": ["widget_text", "widget_comm"]},
        "topbar": {"order": []},
    },
}


class TestWidgets:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=WIDGETS)])
        result = _adapter_with(session).execute("reddit.list_widgets", SR, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/widgets"
        assert kwargs["params"] == {"progressive_images": "false"}
        assert result["layout"] == {
            "sidebar": ["widget_text", "widget_comm"],
            "topbar": [],
            "id_card": "widget_id-card",
            "moderators": "widget_mods",
        }
        widgets = {w["id"]: w for w in result["widgets"]}
        assert widgets["widget_text"]["text"] == "Hello"
        assert "textHtml" not in widgets["widget_text"]
        assert widgets["widget_comm"]["data"] == ["golang"]

    def test_create_text(self):
        created = {**WIDGETS["items"]["widget_text"], "id": "widget_new"}
        session = fake_session([FakeResponse(200, json_body=created)])
        result = _adapter_with(session).execute(
            "reddit.create_text_widget",
            {**SR, "short_name": "About", "text": "Hello", "header_color": "#AABBCC"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/r/rust/api/widget")
        assert json.loads(kwargs["data"]["json"]) == {
            "kind": "textarea",
            "text": "Hello",
            "shortName": "About",
            "styles": {"backgroundColor": "", "headerColor": "#AABBCC"},
        }
        assert result["widget"]["id"] == "widget_new"

    @pytest.mark.parametrize(
        "cap,params,expected",
        [
            (
                "reddit.create_community_list_widget",
                {"short_name": "Friends", "subreddits": ["golang", "python"]},
                {"kind": "community-list", "data": ["golang", "python"]},
            ),
            (
                "reddit.create_post_flair_widget",
                {
                    "short_name": "Flair",
                    "flair_template_ids": ["f1-a"],
                    "display": "cloud",
                },
                {"kind": "post-flair", "order": ["f1-a"], "display": "cloud"},
            ),
            (
                "reddit.create_calendar_widget",
                {
                    "short_name": "Events",
                    "google_calendar_id": "cal@group.calendar.google.com",
                    "num_events": 5,
                    "show_time": False,
                },
                {
                    "kind": "calendar",
                    "googleCalendarId": "cal@group.calendar.google.com",
                    "requiresSync": False,
                    "configuration": {
                        "numEvents": 5,
                        "showDate": True,
                        "showDescription": True,
                        "showLocation": True,
                        "showTime": False,
                        "showTitle": True,
                    },
                },
            ),
            (
                "reddit.create_button_widget",
                {
                    "short_name": "Links",
                    "buttons": [
                        {"text": "Docs", "url": "https://d", "color": "#112233"}
                    ],
                },
                {
                    "kind": "button",
                    "description": "",
                    "buttons": [
                        {
                            "kind": "text",
                            "text": "Docs",
                            "url": "https://d",
                            "color": "#112233",
                        }
                    ],
                },
            ),
        ],
    )
    def test_create_kinds(self, cap, params, expected):
        session = fake_session([FakeResponse(200, json_body={"id": "widget_x"})])
        _adapter_with(session).execute(cap, {**SR, **params}, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/r/rust/api/widget"
        sent = json.loads(kwargs["data"]["json"])
        assert sent["shortName"] == params["short_name"]
        sent.pop("shortName")
        sent.pop("styles")
        assert sent == expected

    def test_create_menu(self):
        session = fake_session([FakeResponse(200, json_body={"id": "widget_m"})])
        _adapter_with(session).execute(
            "reddit.create_menu_widget",
            {
                **SR,
                "show_wiki": True,
                "links": [
                    {"text": "Home", "url": "https://h"},
                    {"text": "More", "children": [{"text": "FAQ", "url": "https://f"}]},
                ],
            },
            CREDS,
        )
        _, _, kwargs = _call(session)
        assert json.loads(kwargs["data"]["json"]) == {
            "kind": "menu",
            "showWiki": True,
            "data": [
                {"text": "Home", "url": "https://h"},
                {"text": "More", "children": [{"text": "FAQ", "url": "https://f"}]},
            ],
        }

    def test_create_rejects_bad_color(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.create_text_widget",
                {**SR, "short_name": "A", "text": "t", "background_color": "red"},
                CREDS,
            )

    def test_update_merges(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=WIDGETS),
                FakeResponse(
                    200, json_body={"id": "widget_comm", "kind": "community-list"}
                ),
            ]
        )
        result = _adapter_with(session).execute(
            "reddit.update_widget",
            {**SR, "widget_id": "widget_comm", "short_name": "Pals"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/r/rust/api/widget/widget_comm")
        assert json.loads(kwargs["data"]["json"]) == {
            "kind": "community-list",
            "shortName": "Pals",
            "data": ["golang"],
            "styles": {"backgroundColor": "", "headerColor": ""},
        }
        assert result["widget"]["id"] == "widget_comm"

    def test_update_unknown(self):
        session = fake_session([FakeResponse(200, json_body=WIDGETS)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.update_widget", {**SR, "widget_id": "widget_gone"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_reorder(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "reddit.reorder_widgets",
            {**SR, "widget_ids": ["widget_comm", "widget_text"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/r/rust/api/widget_order/sidebar")
        assert json.loads(kwargs["data"]["json"]) == ["widget_comm", "widget_text"]
        assert kwargs["data"]["section"] == "sidebar"


COLLECTION = {
    "collection_id": COLL_ID,
    "title": "Launch week",
    "description": "All posts",
    "author_name": "alice",
    "subreddit_id": "t5_rust",
    "display_layout": "TIMELINE",
    "link_ids": [T3],
    "permalink": "https://www.reddit.com/r/rust/collection/x",
    "created_at_utc": 1.0,
    "last_update_utc": 2.0,
    "sorted_links": LISTING_POSTS,
}


class TestCollections:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": {"name": "t5_rust"}}),
                FakeResponse(200, json_body=[COLLECTION]),
            ]
        )
        result = _adapter_with(session).execute("reddit.list_collections", SR, CREDS)
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/v1/collections/subreddit_collections"
        assert kwargs["params"] == {"sr_fullname": "t5_rust"}
        assert result["collections"][0]["id"] == COLL_ID
        assert result["collections"][0]["post_ids"] == [T3]

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=COLLECTION)])
        result = _adapter_with(session).execute(
            "reddit.get_collection", {"collection_id": COLL_ID}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/v1/collections/collection"
        assert kwargs["params"] == {"collection_id": COLL_ID, "include_links": "true"}
        assert result["collection"]["title"] == "Launch week"
        assert result["posts"][0]["id"] == "abc123"

    def test_get_missing(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.get_collection", {"collection_id": COLL_ID}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": {"name": "t5_rust"}}),
                FakeResponse(200, json_body=COLLECTION),
            ]
        )
        result = _adapter_with(session).execute(
            "reddit.create_collection",
            {**SR, "title": "Launch week", "display_layout": "GALLERY"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{API_BASE}/api/v1/collections/create_collection",
        )
        assert kwargs["data"] == {
            "title": "Launch week",
            "description": "",
            "display_layout": "GALLERY",
            "sr_fullname": "t5_rust",
        }
        assert result["collection"]["id"] == COLL_ID

    def test_update_calls_each_field(self):
        session = fake_session(
            [FakeResponse(200, json_body={}), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_collection",
            {"collection_id": COLL_ID, "title": "New", "display_layout": "GALLERY"},
            CREDS,
        )
        calls = [_call(session, i) for i in range(2)]
        assert [c[1] for c in calls] == [
            f"{API_BASE}/api/v1/collections/update_collection_title",
            f"{API_BASE}/api/v1/collections/update_collection_display_layout",
        ]
        assert calls[0][2]["data"] == {"collection_id": COLL_ID, "title": "New"}
        assert calls[1][2]["data"]["display_layout"] == "GALLERY"

    def test_update_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "reddit.update_collection", {"collection_id": COLL_ID}, CREDS
            )


LIVE_ABOUT = {
    "kind": "LiveUpdateEvent",
    "data": {
        "id": LIVE_ID,
        "name": f"LiveUpdateEvent_{LIVE_ID}",
        "title": "Launch",
        "description": "desc",
        "resources": "res",
        "state": "live",
        "nsfw": False,
        "viewer_count": 10,
        "websocket_url": "wss://ws.example/live?m=secret",
    },
}

LIVE_UPDATES = {
    "kind": "Listing",
    "data": {
        "children": [
            {
                "kind": "LiveUpdate",
                "data": {
                    "id": UPD,
                    "name": f"LiveUpdate_{UPD}",
                    "author": "alice",
                    "body": "hi",
                },
            }
        ],
        "after": f"LiveUpdate_{UPD}",
    },
}


class TestLive:
    def test_about_drops_websocket(self):
        session = fake_session([FakeResponse(200, json_body=LIVE_ABOUT)])
        result = _adapter_with(session).execute("reddit.get_live_thread", LIVE, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/live/{LIVE_ID}/about"
        assert result["thread"]["title"] == "Launch"
        assert "websocket_url" not in result["thread"]

    def test_happening_now_empty(self):
        session = fake_session([FakeResponse(204, text="")])
        result = _adapter_with(session).execute("reddit.get_live_now", {}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/api/live/happening_now"
        assert result == {"thread": None}

    def test_happening_now(self):
        session = fake_session([FakeResponse(200, json_body=LIVE_ABOUT)])
        result = _adapter_with(session).execute("reddit.get_live_now", {}, CREDS)
        assert result["thread"]["id"] == LIVE_ID

    def test_by_id(self):
        listing = {"data": {"children": [LIVE_ABOUT]}}
        session = fake_session([FakeResponse(200, json_body=listing)])
        result = _adapter_with(session).execute(
            "reddit.get_live_threads",
            {"thread_ids": [LIVE_ID, "LiveUpdateEvent_abc"]},
            CREDS,
        )
        _, url, _ = _call(session)
        assert url == (
            f"{API_BASE}/api/live/by_id/LiveUpdateEvent_{LIVE_ID},LiveUpdateEvent_abc"
        )
        assert result["threads"][0]["id"] == LIVE_ID

    def test_updates(self):
        session = fake_session([FakeResponse(200, json_body=LIVE_UPDATES)])
        result = _adapter_with(session).execute(
            "reddit.list_live_updates", {**LIVE, "limit": 10, "after": UPD}, CREDS
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/live/{LIVE_ID}"
        assert kwargs["params"] == {"limit": 10, "after": f"LiveUpdate_{UPD}"}
        assert result["updates"][0]["body"] == "hi"
        assert result["after"] == f"LiveUpdate_{UPD}"

    def test_single_update(self):
        session = fake_session([FakeResponse(200, json_body=LIVE_UPDATES)])
        result = _adapter_with(session).execute(
            "reddit.get_live_update", {**LIVE, "update_id": f"LiveUpdate_{UPD}"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/live/{LIVE_ID}/updates/{UPD}"
        assert result["update"]["author"] == "alice"

    def test_contributors(self):
        body = [
            {
                "kind": "UserList",
                "data": {
                    "children": [
                        {"name": "alice", "id": "t2_a", "permissions": ["all"]}
                    ]
                },
            },
            {
                "kind": "UserList",
                "data": {
                    "children": [
                        {"name": "bob", "id": "t2_b", "permissions": ["update"]}
                    ]
                },
            },
        ]
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.list_live_contributors", LIVE, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/live/{LIVE_ID}/contributors"
        assert result["contributors"][0]["name"] == "alice"
        assert result["invites"][0]["permissions"] == ["update"]

    def test_discussions(self):
        session = fake_session([FakeResponse(200, json_body=LISTING_POSTS)])
        result = _adapter_with(session).execute(
            "reddit.list_live_discussions", LIVE, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/live/{LIVE_ID}/discussions"
        assert result["posts"][0]["id"] == "abc123"

    def test_create(self):
        body = {"json": {"errors": [], "data": {"id": LIVE_ID}}}
        session = fake_session([FakeResponse(200, json_body=body)])
        result = _adapter_with(session).execute(
            "reddit.create_live_thread", {"title": "Launch", "nsfw": False}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/live/create")
        assert kwargs["data"] == {
            "api_type": "json",
            "title": "Launch",
            "nsfw": "false",
        }
        assert result == {"thread_id": LIVE_ID}

    def test_update_merges_settings(self):
        session = fake_session(
            [FakeResponse(200, json_body=LIVE_ABOUT), FakeResponse(200, json_body={})]
        )
        _adapter_with(session).execute(
            "reddit.update_live_thread", {**LIVE, "title": "Renamed"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/api/live/{LIVE_ID}/edit")
        assert kwargs["data"] == {
            "api_type": "json",
            "title": "Renamed",
            "description": "desc",
            "resources": "res",
            "nsfw": "false",
        }

    def test_update_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("reddit.update_live_thread", LIVE, CREDS)

    def test_remove_contributor_resolves_account(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": {"id": "u9"}}),
                FakeResponse(200, json_body={}),
            ]
        )
        _adapter_with(session).execute(
            "reddit.remove_live_contributor",
            {**LIVE, "username": "bob", "invite": True},
            CREDS,
        )
        first = _call(session, 0)
        assert first[1] == f"{API_BASE}/user/bob/about"
        method, url, kwargs = _call(session)
        assert url == f"{API_BASE}/api/live/{LIVE_ID}/rm_contributor_invite"
        assert kwargs["data"] == {"id": "t2_u9", "api_type": "json"}

    def test_remove_contributor_unknown_user(self):
        session = fake_session([FakeResponse(200, json_body={})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "reddit.remove_live_contributor", {**LIVE, "username": "bob"}, CREDS
            )
        assert exc.value.code == NOT_FOUND
