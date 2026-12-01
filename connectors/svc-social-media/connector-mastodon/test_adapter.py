"""Tests for MastodonAdapter — HTTP mocks via constellation_connector.testing."""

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

from adapter import MastodonAdapter


CREDS = {
    "access_token": "test-token",
    "token_type": "Bearer",
    "instance_url": "https://mastodon.social",
}

API_BASE = "https://mastodon.social/api"


SAMPLE_STATUS = {
    "id": "12345",
    "content": "<p>Hello world</p>",
    "created_at": "2026-03-28T12:00:00.000Z",
    "visibility": "public",
    "url": "https://mastodon.social/@user/12345",
    "reblogs_count": 3,
    "favourites_count": 5,
    "replies_count": 1,
    "spoiler_text": "",
    "account": {
        "id": "1",
        "username": "user",
        "display_name": "Test User",
        "acct": "user",
    },
    "media_attachments": [],
}


def _adapter_with(session, *, backoff: bool = False) -> MastodonAdapter:
    """Build an adapter whose HTTPClient is bound to the given fake session."""
    adapter = MastodonAdapter()
    kwargs = {} if backoff else {"backoff_base": 0, "backoff_max": 0}
    adapter._http_factory = lambda base_url, _s=session: HTTPClient(
        base_url=base_url, session=_s, **kwargs
    )
    return adapter


class TestPostStatus:
    def test_post_status_success(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "mastodon.post_status", {"status": "Hello world"}, CREDS
        )

        assert result["id"] == "12345"
        assert result["content"] == "<p>Hello world</p>"
        method, url = session.request.call_args.args[:2]
        assert method == "POST"
        assert url == f"{API_BASE}/v1/statuses"
        kwargs = session.request.call_args.kwargs
        assert kwargs["data"] == {"status": "Hello world"}
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    def test_post_status_with_visibility(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)

        adapter.execute(
            "mastodon.post_status",
            {"status": "Secret", "visibility": "direct"},
            CREDS,
        )

        kwargs = session.request.call_args.kwargs
        assert kwargs["data"]["visibility"] == "direct"


class TestGetStatus:
    def test_get_status_success(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_status", {"status_id": "12345"}, CREDS)

        assert result["id"] == "12345"

    def test_get_status_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_status", {"status_id": "99999"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestDeleteStatus:
    def test_delete_status_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "mastodon.delete_status", {"status_id": "12345"}, CREDS
        )

        assert result["deleted"] is True
        assert result["status_id"] == "12345"


class TestBoostStatus:
    def test_boost_success(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.boost_status", {"status_id": "12345"}, CREDS)

        assert result["id"] == "12345"
        method, url = session.request.call_args.args[:2]
        assert method == "POST"
        assert url == f"{API_BASE}/v1/statuses/12345/reblog"


class TestFavouriteStatus:
    def test_favourite_success(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)

        result = adapter.execute(
            "mastodon.favourite_status", {"status_id": "12345"}, CREDS
        )

        assert result["id"] == "12345"


class TestGetHomeTimeline:
    def test_timeline_success(self):
        session = fake_session(
            [FakeResponse(200, json_body=[SAMPLE_STATUS, SAMPLE_STATUS])]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_home_timeline", {}, CREDS)

        assert len(result["items"]) == 2
        assert result["items"][0]["id"] == "12345"
        # No Link header in the fake response, so fall back to the oldest id.
        assert result["next_max_id"] == "12345"

    def test_timeline_with_limit(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)

        adapter.execute("mastodon.get_home_timeline", {"limit": 5}, CREDS)

        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["limit"] == 5

    def test_timeline_limit_clamped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)

        adapter.execute("mastodon.get_home_timeline", {"limit": 500}, CREDS)

        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["limit"] == 40

    def test_timeline_uses_link_header_for_next_max_id(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[SAMPLE_STATUS],
                    headers={
                        "Link": (
                            "<https://mastodon.social/api/v1/timelines/home"
                            '?max_id=900>; rel="next", '
                            "<https://mastodon.social/api/v1/timelines/home"
                            '?since_id=999>; rel="prev"'
                        )
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_home_timeline", {}, CREDS)

        assert result["next_max_id"] == "900"

    def test_timeline_empty_returns_none_cursor(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_home_timeline", {}, CREDS)

        assert result["items"] == []
        assert result["next_max_id"] is None


class TestGetAccount:
    def test_get_self_account(self):
        account_data = {
            "id": "1",
            "username": "user",
            "display_name": "Test User",
            "acct": "user",
            "url": "https://mastodon.social/@user",
            "followers_count": 100,
            "following_count": 50,
            "statuses_count": 200,
            "note": "Hello",
            "avatar": "https://mastodon.social/avatar.png",
        }
        session = fake_session([FakeResponse(200, json_body=account_data)])
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_account", {}, CREDS)

        assert result["username"] == "user"
        assert result["followers_count"] == 100
        url = session.request.call_args.args[1]
        assert url.endswith("/v1/accounts/verify_credentials")

    def test_get_account_by_id(self):
        account_data = {
            "id": "42",
            "username": "other",
            "display_name": "Other User",
            "acct": "other@remote.social",
            "url": "https://remote.social/@other",
            "followers_count": 10,
            "following_count": 5,
            "statuses_count": 20,
            "note": "",
            "avatar": "",
        }
        session = fake_session([FakeResponse(200, json_body=account_data)])
        adapter = _adapter_with(session)

        result = adapter.execute("mastodon.get_account", {"account_id": "42"}, CREDS)

        assert result["id"] == "42"
        assert result["acct"] == "other@remote.social"


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        # HTTPClient does not retry 401, so a single response is enough.
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_home_timeline", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429 up to max_retries (default 3) before raising.
        # Provide enough 429s to exhaust retries.
        session = fake_session([FakeResponse(429, json_body={})] * 4)
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_home_timeline", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_unknown_capability(self):
        adapter = MastodonAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.unknown", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_instance_url(self):
        creds = {"access_token": "test", "token_type": "Bearer"}
        adapter = MastodonAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_home_timeline", {}, creds)
        assert exc.value.code == BAD_REQUEST


# --- New caps (identity, timelines, follows, mutes, bookmarks, polls, lists, trending) ---


SAMPLE_ACCOUNT = {
    "id": "1",
    "username": "user",
    "acct": "user@mastodon.social",
    "display_name": "U",
    "url": "https://mastodon.social/@user",
}


class TestVerifyAndLookup:
    def test_verify_credentials(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_ACCOUNT)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.verify_credentials", {}, CREDS)
        assert result["id"] == "1"

    def test_lookup_account(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_ACCOUNT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.lookup_account", {"acct": "user@mastodon.social"}, CREDS
        )
        assert result["id"] == "1"
        assert (
            session.request.call_args.kwargs["params"]["acct"] == "user@mastodon.social"
        )

    def test_search_accounts(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_ACCOUNT])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.search_accounts", {"q": "user"}, CREDS)
        assert result["accounts"][0]["id"] == "1"

    def test_search(self):
        body = {"accounts": [SAMPLE_ACCOUNT], "statuses": [], "hashtags": []}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.search", {"q": "test"}, CREDS)
        assert result["accounts"][0]["id"] == "1"
        url = session.request.call_args.args[1]
        assert "/v2/search" in url


class TestVerify:
    def test_verify_runs_verify_credentials_once(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_ACCOUNT)])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "mastodon.verify_credentials"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/v1/accounts/verify_credentials"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": "The access token is invalid"})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "mastodon.verify_credentials"
        )
        assert not cap.get("destructive")


class TestTimelinesAndContext:
    def test_read_home_timeline(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.read_home_timeline", {}, CREDS)
        assert result["items"][0]["id"] == "12345"

    def test_read_public_timeline(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_public_timeline", {"local": True}, CREDS
        )
        assert result["items"][0]["id"] == "12345"
        assert session.request.call_args.kwargs["params"]["local"] == "true"

    def test_read_hashtag_timeline(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_hashtag_timeline", {"hashtag": "rust"}, CREDS
        )
        assert result["items"][0]["id"] == "12345"
        assert "/v1/timelines/tag/rust" in session.request.call_args.args[1]

    def test_read_list_timeline_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.read_list_timeline", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_context(self):
        ctx = {"ancestors": [], "descendants": [SAMPLE_STATUS]}
        session = fake_session([FakeResponse(200, json_body=ctx)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.get_context", {"status_id": "12345"}, CREDS)
        assert result["descendants"][0]["id"] == "12345"


class TestStatusActions:
    def test_unreblog(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.unreblog", {"status_id": "12345"}, CREDS)
        assert result["id"] == "12345"
        assert "/v1/statuses/12345/unreblog" in session.request.call_args.args[1]

    def test_unfavourite(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.unfavourite", {"status_id": "12345"}, CREDS)
        assert result["id"] == "12345"

    def test_bookmark(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.bookmark",
            {"status_id": "12345"},
            CREDS,
        )
        assert result["id"] == "12345"

    def test_unbookmark(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.unbookmark", {"status_id": "12345"}, CREDS)
        assert result["id"] == "12345"

    def test_list_bookmarks(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_bookmarks", {}, CREDS)
        assert result["items"][0]["id"] == "12345"

    def test_list_favourites(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_favourites", {}, CREDS)
        assert result["items"][0]["id"] == "12345"

    def test_vote_poll_requires_choices(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mastodon.vote_poll",
                {"poll_id": "p1", "choices": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_vote_poll(self):
        session = fake_session([FakeResponse(200, json_body={"id": "p1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.vote_poll",
            {"poll_id": "p1", "choices": [0, 1]},
            CREDS,
        )
        assert result["id"] == "p1"


class TestFollowsAndMutes:
    def test_follow(self):
        session = fake_session([FakeResponse(200, json_body={"following": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.follow",
            {"account_id": "1", "reblogs": True},
            CREDS,
        )
        assert result["following"] is True

    def test_unfollow(self):
        session = fake_session([FakeResponse(200, json_body={"following": False})])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.unfollow", {"account_id": "1"}, CREDS)
        assert result["following"] is False

    def test_mute(self):
        session = fake_session([FakeResponse(200, json_body={"muting": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.mute",
            {"account_id": "1", "duration": 3600},
            CREDS,
        )
        assert result["muting"] is True

    def test_unmute(self):
        session = fake_session([FakeResponse(200, json_body={"muting": False})])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.unmute", {"account_id": "1"}, CREDS)

    def test_list_follow_requests(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_ACCOUNT])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_follow_requests", {}, CREDS)
        assert result["accounts"][0]["id"] == "1"

    def test_authorize_follow_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": "1"})])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.authorize_follow_request", {"account_id": "1"}, CREDS)

    def test_reject_follow_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": "1"})])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.reject_follow_request", {"account_id": "1"}, CREDS)


class TestNotificationsConversationsLists:
    def test_read_notifications(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "n1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_notifications",
            {"types": ["mention"], "limit": 10},
            CREDS,
        )
        assert result["notifications"][0]["id"] == "n1"

    def test_dismiss_notification(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.dismiss_notification", {"notification_id": "n1"}, CREDS
        )
        assert result == {"ok": True}

    def test_list_conversations(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "c1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_conversations", {}, CREDS)
        assert result["conversations"][0]["id"] == "c1"

    def test_list_lists(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "l1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_lists", {}, CREDS)
        assert result["lists"][0]["id"] == "l1"

    def test_create_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "l1", "title": "X"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.create_list", {"title": "X"}, CREDS)
        assert result["id"] == "l1"

    def test_update_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "l1", "title": "Y"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.update_list", {"list_id": "l1", "title": "Y"}, CREDS
        )
        assert result["title"] == "Y"

    def test_delete_list(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.delete_list", {"list_id": "l1"}, CREDS)
        assert result == {"ok": True, "list_id": "l1"}


class TestTrending:
    def test_tags(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "rust"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.trending_tags", {}, CREDS)
        assert result["tags"][0]["name"] == "rust"

    def test_statuses(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.trending_statuses", {}, CREDS)
        assert result["statuses"][0]["id"] == "12345"

    def test_links(self):
        session = fake_session([FakeResponse(200, json_body=[{"url": "https://x"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.trending_links", {}, CREDS)
        assert result["links"][0]["url"] == "https://x"


# --- Extended coverage: statuses, accounts, filters, notifications, instance ---


ACCT = {"id": "7", "acct": "alice@example.social", "username": "alice"}
LINK_NEXT = {"Link": '<https://mastodon.social/api/v1/x?max_id=55>; rel="next"'}


def _call(session):
    method, url = session.request.call_args.args[:2]
    return method, url[len(API_BASE) :], session.request.call_args.kwargs


# (capability, params, response body, method, path, query subset, form subset, result check)
ROUTES = [
    # Status reads and edits
    (
        "get_statuses",
        {"status_ids": ["1", "2"]},
        [SAMPLE_STATUS],
        "GET",
        "/v1/statuses",
        {"id[]": ["1", "2"]},
        None,
        lambda r: r["statuses"][0]["id"] == "12345",
    ),
    (
        "get_status_history",
        {"status_id": "9"},
        [{"content": "a"}],
        "GET",
        "/v1/statuses/9/history",
        None,
        None,
        lambda r: r["edits"][0]["content"] == "a",
    ),
    (
        "get_status_source",
        {"status_id": "9"},
        {"id": "9", "text": "src"},
        "GET",
        "/v1/statuses/9/source",
        None,
        None,
        lambda r: r["text"] == "src",
    ),
    (
        "translate_status",
        {"status_id": "9", "lang": "de"},
        {"content": "hallo"},
        "POST",
        "/v1/statuses/9/translate",
        None,
        {"lang": "de"},
        lambda r: r["content"] == "hallo",
    ),
    (
        "list_reblogged_by",
        {"status_id": "9", "limit": 500},
        [ACCT],
        "GET",
        "/v1/statuses/9/reblogged_by",
        {"limit": 80},
        None,
        lambda r: r["accounts"][0]["id"] == "7" and r["next_max_id"] is None,
    ),
    (
        "list_favourited_by",
        {"status_id": "9"},
        [ACCT],
        "GET",
        "/v1/statuses/9/favourited_by",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_quotes",
        {"status_id": "9", "max_id": "100"},
        [SAMPLE_STATUS],
        "GET",
        "/v1/statuses/9/quotes",
        {"limit": 20, "max_id": "100"},
        None,
        lambda r: r["statuses"][0]["id"] == "12345" and r["next_max_id"] is None,
    ),
    (
        "edit_status",
        {
            "status_id": "9",
            "status": "edited",
            "sensitive": True,
            "media_ids": ["m1"],
            "media_attributes": [{"id": "m1", "description": "alt"}],
        },
        SAMPLE_STATUS,
        "PUT",
        "/v1/statuses/9",
        None,
        {
            "status": "edited",
            "sensitive": "true",
            "media_ids[]": ["m1"],
            "media_attributes[0][id]": "m1",
            "media_attributes[0][description]": "alt",
        },
        lambda r: r["id"] == "12345",
    ),
    (
        "update_interaction_policy",
        {"status_id": "9", "quote_approval_policy": "followers"},
        SAMPLE_STATUS,
        "PUT",
        "/v1/statuses/9/interaction_policy",
        None,
        {"quote_approval_policy": "followers"},
        lambda r: r["id"] == "12345",
    ),
    (
        "revoke_quote",
        {"status_id": "9", "quoting_status_id": "10"},
        SAMPLE_STATUS,
        "POST",
        "/v1/statuses/9/quotes/10/revoke",
        None,
        None,
        lambda r: r["id"] == "12345",
    ),
    (
        "mute_conversation",
        {"status_id": "9"},
        SAMPLE_STATUS,
        "POST",
        "/v1/statuses/9/mute",
        None,
        None,
        lambda r: r["id"] == "12345",
    ),
    (
        "unmute_conversation",
        {"status_id": "9"},
        SAMPLE_STATUS,
        "POST",
        "/v1/statuses/9/unmute",
        None,
        None,
        lambda r: r["id"] == "12345",
    ),
    (
        "pin_status",
        {"status_id": "9"},
        SAMPLE_STATUS,
        "POST",
        "/v1/statuses/9/pin",
        None,
        None,
        lambda r: r["id"] == "12345",
    ),
    (
        "unpin_status",
        {"status_id": "9"},
        SAMPLE_STATUS,
        "POST",
        "/v1/statuses/9/unpin",
        None,
        None,
        lambda r: r["id"] == "12345",
    ),
    # Scheduled statuses
    (
        "list_scheduled_statuses",
        {},
        [{"id": "s1"}],
        "GET",
        "/v1/scheduled_statuses",
        {"limit": 20},
        None,
        lambda r: r["scheduled_statuses"][0]["id"] == "s1",
    ),
    (
        "get_scheduled_status",
        {"scheduled_status_id": "s1"},
        {"id": "s1"},
        "GET",
        "/v1/scheduled_statuses/s1",
        None,
        None,
        lambda r: r["id"] == "s1",
    ),
    (
        "update_scheduled_status",
        {"scheduled_status_id": "s1", "scheduled_at": "2030-01-01T00:00:00Z"},
        {"id": "s1"},
        "PUT",
        "/v1/scheduled_statuses/s1",
        None,
        {"scheduled_at": "2030-01-01T00:00:00Z"},
        lambda r: r["id"] == "s1",
    ),
    (
        "cancel_scheduled_status",
        {"scheduled_status_id": "s1"},
        None,
        "DELETE",
        "/v1/scheduled_statuses/s1",
        None,
        None,
        lambda r: r == {"ok": True, "scheduled_status_id": "s1"},
    ),
    # Media and polls
    (
        "get_media",
        {"media_id": "m1"},
        {"id": "m1", "url": "u"},
        "GET",
        "/v1/media/m1",
        None,
        None,
        lambda r: r["url"] == "u",
    ),
    (
        "update_media",
        {"media_id": "m1", "description": "alt", "focus": "0.1,0.2"},
        {"id": "m1"},
        "PUT",
        "/v1/media/m1",
        None,
        {"description": "alt", "focus": "0.1,0.2"},
        lambda r: r["id"] == "m1",
    ),
    (
        "delete_media",
        {"media_id": "m1"},
        None,
        "DELETE",
        "/v1/media/m1",
        None,
        None,
        lambda r: r == {"ok": True, "media_id": "m1"},
    ),
    (
        "get_poll",
        {"poll_id": "p1"},
        {"id": "p1", "votes_count": 3},
        "GET",
        "/v1/polls/p1",
        None,
        None,
        lambda r: r["votes_count"] == 3,
    ),
    # Accounts and profile
    (
        "get_accounts",
        {"account_ids": ["7", "8"]},
        [ACCT],
        "GET",
        "/v1/accounts",
        {"id[]": ["7", "8"]},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_account_statuses",
        {"account_id": "7", "exclude_replies": True, "tagged": "rust"},
        [SAMPLE_STATUS],
        "GET",
        "/v1/accounts/7/statuses",
        {"exclude_replies": "true", "tagged": "rust", "limit": 20},
        None,
        lambda r: r["items"][0]["id"] == "12345" and r["next_max_id"] == "12345",
    ),
    (
        "list_followers",
        {"account_id": "7"},
        [ACCT],
        "GET",
        "/v1/accounts/7/followers",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_following",
        {"account_id": "7"},
        [ACCT],
        "GET",
        "/v1/accounts/7/following",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_account_featured_tags",
        {"account_id": "7"},
        [{"id": "f1"}],
        "GET",
        "/v1/accounts/7/featured_tags",
        None,
        None,
        lambda r: r["featured_tags"][0]["id"] == "f1",
    ),
    (
        "list_account_lists",
        {"account_id": "7"},
        [{"id": "l1"}],
        "GET",
        "/v1/accounts/7/lists",
        None,
        None,
        lambda r: r["lists"][0]["id"] == "l1",
    ),
    (
        "list_account_endorsements",
        {"account_id": "7"},
        [ACCT],
        "GET",
        "/v1/accounts/7/endorsements",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "remove_from_followers",
        {"account_id": "7"},
        {"followed_by": False},
        "POST",
        "/v1/accounts/7/remove_from_followers",
        None,
        None,
        lambda r: r["followed_by"] is False,
    ),
    (
        "block",
        {"account_id": "7"},
        {"blocking": True},
        "POST",
        "/v1/accounts/7/block",
        None,
        None,
        lambda r: r["blocking"] is True,
    ),
    (
        "unblock",
        {"account_id": "7"},
        {"blocking": False},
        "POST",
        "/v1/accounts/7/unblock",
        None,
        None,
        lambda r: r["blocking"] is False,
    ),
    (
        "endorse",
        {"account_id": "7"},
        {"endorsed": True},
        "POST",
        "/v1/accounts/7/endorse",
        None,
        None,
        lambda r: r["endorsed"] is True,
    ),
    (
        "unendorse",
        {"account_id": "7"},
        {"endorsed": False},
        "POST",
        "/v1/accounts/7/unendorse",
        None,
        None,
        lambda r: r["endorsed"] is False,
    ),
    (
        "set_account_note",
        {"account_id": "7", "comment": "met at conf"},
        {"note": "met at conf"},
        "POST",
        "/v1/accounts/7/note",
        None,
        {"comment": "met at conf"},
        lambda r: r["note"] == "met at conf",
    ),
    (
        "get_relationships",
        {"account_ids": ["7"], "with_suspended": True},
        [{"id": "7", "following": True}],
        "GET",
        "/v1/accounts/relationships",
        {"id[]": ["7"], "with_suspended": "true"},
        None,
        lambda r: r["relationships"][0]["following"] is True,
    ),
    (
        "get_familiar_followers",
        {"account_ids": ["7"]},
        [{"id": "7", "accounts": [ACCT]}],
        "GET",
        "/v1/accounts/familiar_followers",
        {"id[]": ["7"]},
        None,
        lambda r: r["familiar_followers"][0]["id"] == "7",
    ),
    (
        "update_credentials",
        {
            "display_name": "Alice",
            "locked": True,
            "fields": [{"name": "site", "value": "https://a.example"}],
            "source": {
                "privacy": "unlisted",
                "sensitive": False,
                "spoiler_field": True,
            },
            "attribution_domains": ["a.example"],
        },
        ACCT,
        "PATCH",
        "/v1/accounts/update_credentials",
        None,
        {
            "display_name": "Alice",
            "locked": "true",
            "fields_attributes[0][name]": "site",
            "fields_attributes[0][value]": "https://a.example",
            "source[privacy]": "unlisted",
            "source[sensitive]": "false",
            "source[spoiler_field]": "true",
            "attribution_domains[]": ["a.example"],
        },
        lambda r: r["id"] == "7",
    ),
    (
        "get_profile",
        {},
        {"id": "7", "display_name": "Alice"},
        "GET",
        "/v1/profile",
        None,
        None,
        lambda r: r["display_name"] == "Alice",
    ),
    (
        "update_profile",
        {
            "note": "Bio",
            "bot": False,
            "show_media": True,
            "show_media_replies": False,
            "show_featured": True,
            "fields": [{"name": "site", "value": "https://a.example"}],
        },
        {"id": "7", "note": "Bio"},
        "PATCH",
        "/v1/profile",
        None,
        {
            "note": "Bio",
            "bot": "false",
            "show_media": "true",
            "show_media_replies": "false",
            "show_featured": "true",
            "fields_attributes[0][name]": "site",
            "fields_attributes[0][value]": "https://a.example",
        },
        lambda r: r["note"] == "Bio",
    ),
    (
        "delete_avatar",
        {},
        {"id": "7", "avatar": ""},
        "DELETE",
        "/v1/profile/avatar",
        None,
        None,
        lambda r: r["avatar"] == "",
    ),
    (
        "delete_header",
        {},
        {"id": "7", "header": ""},
        "DELETE",
        "/v1/profile/header",
        None,
        None,
        lambda r: r["header"] == "",
    ),
    (
        "get_preferences",
        {},
        {"posting:default:visibility": "public"},
        "GET",
        "/v1/preferences",
        None,
        None,
        lambda r: r["posting:default:visibility"] == "public",
    ),
    # Blocks, mutes, endorsements
    (
        "list_blocks",
        {},
        [ACCT],
        "GET",
        "/v1/blocks",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_mutes",
        {"max_id": "3"},
        [ACCT],
        "GET",
        "/v1/mutes",
        {"max_id": "3"},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_endorsements",
        {},
        [ACCT],
        "GET",
        "/v1/endorsements",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_domain_blocks",
        {},
        ["spam.example"],
        "GET",
        "/v1/domain_blocks",
        {"limit": 100},
        None,
        lambda r: r["domains"] == ["spam.example"],
    ),
    (
        "block_domain",
        {"domain": "spam.example"},
        {},
        "POST",
        "/v1/domain_blocks",
        None,
        {"domain": "spam.example"},
        lambda r: r == {"ok": True, "domain": "spam.example"},
    ),
    (
        "unblock_domain",
        {"domain": "spam.example"},
        {},
        "DELETE",
        "/v1/domain_blocks",
        None,
        {"domain": "spam.example"},
        lambda r: r == {"ok": True, "domain": "spam.example"},
    ),
    # Hashtags, featured tags, suggestions
    (
        "list_followed_tags",
        {},
        [{"name": "rust"}],
        "GET",
        "/v1/followed_tags",
        {"limit": 100},
        None,
        lambda r: r["tags"][0]["name"] == "rust",
    ),
    (
        "get_tag",
        {"tag": "rust"},
        {"name": "rust", "following": False},
        "GET",
        "/v1/tags/rust",
        None,
        None,
        lambda r: r["following"] is False,
    ),
    (
        "follow_tag",
        {"tag": "rust"},
        {"name": "rust", "following": True},
        "POST",
        "/v1/tags/rust/follow",
        None,
        None,
        lambda r: r["following"] is True,
    ),
    (
        "unfollow_tag",
        {"tag": "rust"},
        {"name": "rust", "following": False},
        "POST",
        "/v1/tags/rust/unfollow",
        None,
        None,
        lambda r: r["following"] is False,
    ),
    (
        "feature_tag",
        {"tag": "rust"},
        {"name": "rust", "featuring": True},
        "POST",
        "/v1/tags/rust/feature",
        None,
        None,
        lambda r: r["featuring"] is True,
    ),
    (
        "unfeature_tag",
        {"tag": "rust"},
        {"name": "rust", "featuring": False},
        "POST",
        "/v1/tags/rust/unfeature",
        None,
        None,
        lambda r: r["featuring"] is False,
    ),
    (
        "list_featured_tags",
        {},
        [{"id": "f1"}],
        "GET",
        "/v1/featured_tags",
        None,
        None,
        lambda r: r["featured_tags"][0]["id"] == "f1",
    ),
    (
        "create_featured_tag",
        {"name": "rust"},
        {"id": "f1", "name": "rust"},
        "POST",
        "/v1/featured_tags",
        None,
        {"name": "rust"},
        lambda r: r["id"] == "f1",
    ),
    (
        "delete_featured_tag",
        {"featured_tag_id": "f1"},
        {},
        "DELETE",
        "/v1/featured_tags/f1",
        None,
        None,
        lambda r: r == {"ok": True, "featured_tag_id": "f1"},
    ),
    (
        "list_featured_tag_suggestions",
        {},
        [{"name": "rust"}],
        "GET",
        "/v1/featured_tags/suggestions",
        None,
        None,
        lambda r: r["tags"][0]["name"] == "rust",
    ),
    (
        "list_suggestions",
        {"limit": 5},
        [{"source": "staff", "account": ACCT}],
        "GET",
        "/v2/suggestions",
        {"limit": 5},
        None,
        lambda r: r["suggestions"][0]["source"] == "staff",
    ),
    (
        "remove_suggestion",
        {"account_id": "7"},
        {},
        "DELETE",
        "/v1/suggestions/7",
        None,
        None,
        lambda r: r == {"ok": True, "account_id": "7"},
    ),
    # Reports
    (
        "create_report",
        {
            "account_id": "7",
            "status_ids": ["9"],
            "category": "violation",
            "rule_ids": [1],
            "forward": True,
        },
        {"id": "r1"},
        "POST",
        "/v1/reports",
        None,
        {
            "account_id": "7",
            "status_ids[]": ["9"],
            "category": "violation",
            "rule_ids[]": [1],
            "forward": "true",
        },
        lambda r: r["id"] == "r1",
    ),
    # Notification management
    (
        "get_notification",
        {"notification_id": "n1"},
        {"id": "n1"},
        "GET",
        "/v1/notifications/n1",
        None,
        None,
        lambda r: r["id"] == "n1",
    ),
    (
        "clear_notifications",
        {},
        {},
        "POST",
        "/v1/notifications/clear",
        None,
        None,
        lambda r: r == {"ok": True},
    ),
    (
        "get_unread_notification_count",
        {"types": ["mention"], "limit": 5000},
        {"count": 4},
        "GET",
        "/v1/notifications/unread_count",
        {"types[]": ["mention"], "limit": 1000},
        None,
        lambda r: r["count"] == 4,
    ),
    (
        "get_notification_policy",
        {},
        {"for_not_following": "filter"},
        "GET",
        "/v2/notifications/policy",
        None,
        None,
        lambda r: r["for_not_following"] == "filter",
    ),
    (
        "update_notification_policy",
        {"for_new_accounts": "drop"},
        {"for_new_accounts": "drop"},
        "PATCH",
        "/v2/notifications/policy",
        None,
        {"for_new_accounts": "drop"},
        lambda r: r["for_new_accounts"] == "drop",
    ),
    (
        "list_notification_requests",
        {},
        [{"id": "q1"}],
        "GET",
        "/v1/notifications/requests",
        {"limit": 40},
        None,
        lambda r: r["requests"][0]["id"] == "q1",
    ),
    (
        "get_notification_request",
        {"request_id": "q1"},
        {"id": "q1"},
        "GET",
        "/v1/notifications/requests/q1",
        None,
        None,
        lambda r: r["id"] == "q1",
    ),
    (
        "accept_notification_request",
        {"request_id": "q1"},
        {},
        "POST",
        "/v1/notifications/requests/q1/accept",
        None,
        None,
        lambda r: r == {"ok": True, "request_id": "q1"},
    ),
    (
        "dismiss_notification_request",
        {"request_id": "q1"},
        {},
        "POST",
        "/v1/notifications/requests/q1/dismiss",
        None,
        None,
        lambda r: r == {"ok": True, "request_id": "q1"},
    ),
    (
        "accept_notification_requests",
        {"request_ids": ["q1", "q2"]},
        {},
        "POST",
        "/v1/notifications/requests/accept",
        None,
        {"id[]": ["q1", "q2"]},
        lambda r: r["request_ids"] == ["q1", "q2"],
    ),
    (
        "dismiss_notification_requests",
        {"request_ids": ["q1"]},
        {},
        "POST",
        "/v1/notifications/requests/dismiss",
        None,
        {"id[]": ["q1"]},
        lambda r: r["request_ids"] == ["q1"],
    ),
    (
        "get_notification_requests_merged",
        {},
        {"merged": True},
        "GET",
        "/v1/notifications/requests/merged",
        None,
        None,
        lambda r: r["merged"] is True,
    ),
    # Grouped notifications
    (
        "get_notification_group",
        {"group_key": "favourite-9", "supported_types": ["quote"]},
        {"notification_groups": []},
        "GET",
        "/v2/notifications/favourite-9",
        {"supported_types[]": ["quote"]},
        None,
        lambda r: r["notification_groups"] == [],
    ),
    (
        "dismiss_notification_group",
        {"group_key": "favourite-9"},
        {},
        "POST",
        "/v2/notifications/favourite-9/dismiss",
        None,
        None,
        lambda r: r == {"ok": True, "group_key": "favourite-9"},
    ),
    (
        "list_notification_group_accounts",
        {"group_key": "favourite-9"},
        [ACCT],
        "GET",
        "/v2/notifications/favourite-9/accounts",
        None,
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "get_grouped_unread_count",
        {"grouped_types": ["favourite"]},
        {"count": 2},
        "GET",
        "/v2/notifications/unread_count",
        {"grouped_types[]": ["favourite"], "limit": 100},
        None,
        lambda r: r["count"] == 2,
    ),
    # Conversations, lists, markers
    (
        "delete_conversation",
        {"conversation_id": "c1"},
        {},
        "DELETE",
        "/v1/conversations/c1",
        None,
        None,
        lambda r: r == {"ok": True, "conversation_id": "c1"},
    ),
    (
        "mark_conversation_read",
        {"conversation_id": "c1"},
        {"id": "c1", "unread": False},
        "POST",
        "/v1/conversations/c1/read",
        None,
        None,
        lambda r: r["unread"] is False,
    ),
    (
        "get_list",
        {"list_id": "l1"},
        {"id": "l1", "title": "T"},
        "GET",
        "/v1/lists/l1",
        None,
        None,
        lambda r: r["title"] == "T",
    ),
    (
        "list_list_accounts",
        {"list_id": "l1"},
        [ACCT],
        "GET",
        "/v1/lists/l1/accounts",
        {"limit": 40},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "add_list_accounts",
        {"list_id": "l1", "account_ids": ["7"]},
        {},
        "POST",
        "/v1/lists/l1/accounts",
        None,
        {"account_ids[]": ["7"]},
        lambda r: r["account_ids"] == ["7"],
    ),
    (
        "remove_list_accounts",
        {"list_id": "l1", "account_ids": ["7"]},
        {},
        "DELETE",
        "/v1/lists/l1/accounts",
        None,
        {"account_ids[]": ["7"]},
        lambda r: r["list_id"] == "l1",
    ),
    (
        "get_markers",
        {"timelines": ["home"]},
        {"home": {"last_read_id": "5"}},
        "GET",
        "/v1/markers",
        {"timeline[]": ["home"]},
        None,
        lambda r: r["home"]["last_read_id"] == "5",
    ),
    (
        "save_markers",
        {"home_last_read_id": "5"},
        {"home": {"last_read_id": "5"}},
        "POST",
        "/v1/markers",
        None,
        {"home[last_read_id]": "5"},
        lambda r: r["home"]["last_read_id"] == "5",
    ),
    (
        "read_link_timeline",
        {"url": "https://news.example/a"},
        [SAMPLE_STATUS],
        "GET",
        "/v1/timelines/link",
        {"url": "https://news.example/a", "limit": 20},
        None,
        lambda r: r["items"][0]["id"] == "12345",
    ),
    # Filters
    (
        "list_filters",
        {},
        [{"id": "f1", "title": "T"}],
        "GET",
        "/v2/filters",
        None,
        None,
        lambda r: r["filters"][0]["id"] == "f1",
    ),
    (
        "get_filter",
        {"filter_id": "f1"},
        {"id": "f1"},
        "GET",
        "/v2/filters/f1",
        None,
        None,
        lambda r: r["id"] == "f1",
    ),
    (
        "create_filter",
        {
            "title": "Spoilers",
            "context": ["home", "public"],
            "filter_action": "blur",
            "expires_in": 3600,
            "keywords": [{"keyword": "finale", "whole_word": True}],
        },
        {"id": "f1"},
        "POST",
        "/v2/filters",
        None,
        {
            "title": "Spoilers",
            "context[]": ["home", "public"],
            "filter_action": "blur",
            "expires_in": 3600,
            "keywords_attributes[0][keyword]": "finale",
            "keywords_attributes[0][whole_word]": "true",
        },
        lambda r: r["id"] == "f1",
    ),
    (
        "update_filter",
        {"filter_id": "f1", "keywords": [{"id": "k1", "destroy": True}]},
        {"id": "f1"},
        "PUT",
        "/v2/filters/f1",
        None,
        {
            "keywords_attributes[0][id]": "k1",
            "keywords_attributes[0][_destroy]": "true",
        },
        lambda r: r["id"] == "f1",
    ),
    (
        "delete_filter",
        {"filter_id": "f1"},
        {},
        "DELETE",
        "/v2/filters/f1",
        None,
        None,
        lambda r: r == {"ok": True, "filter_id": "f1"},
    ),
    (
        "list_filter_keywords",
        {"filter_id": "f1"},
        [{"id": "k1"}],
        "GET",
        "/v2/filters/f1/keywords",
        None,
        None,
        lambda r: r["keywords"][0]["id"] == "k1",
    ),
    (
        "add_filter_keyword",
        {"filter_id": "f1", "keyword": "finale", "whole_word": False},
        {"id": "k1"},
        "POST",
        "/v2/filters/f1/keywords",
        None,
        {"keyword": "finale", "whole_word": "false"},
        lambda r: r["id"] == "k1",
    ),
    (
        "get_filter_keyword",
        {"keyword_id": "k1"},
        {"id": "k1"},
        "GET",
        "/v2/filters/keywords/k1",
        None,
        None,
        lambda r: r["id"] == "k1",
    ),
    (
        "update_filter_keyword",
        {"keyword_id": "k1", "keyword": "ending"},
        {"id": "k1", "keyword": "ending"},
        "PUT",
        "/v2/filters/keywords/k1",
        None,
        {"keyword": "ending"},
        lambda r: r["keyword"] == "ending",
    ),
    (
        "delete_filter_keyword",
        {"keyword_id": "k1"},
        {},
        "DELETE",
        "/v2/filters/keywords/k1",
        None,
        None,
        lambda r: r == {"ok": True, "keyword_id": "k1"},
    ),
    (
        "list_filter_statuses",
        {"filter_id": "f1"},
        [{"id": "fs1", "status_id": "9"}],
        "GET",
        "/v2/filters/f1/statuses",
        None,
        None,
        lambda r: r["filter_statuses"][0]["status_id"] == "9",
    ),
    (
        "add_filter_status",
        {"filter_id": "f1", "status_id": "9"},
        {"id": "fs1"},
        "POST",
        "/v2/filters/f1/statuses",
        None,
        {"status_id": "9"},
        lambda r: r["id"] == "fs1",
    ),
    (
        "get_filter_status",
        {"filter_status_id": "fs1"},
        {"id": "fs1"},
        "GET",
        "/v2/filters/statuses/fs1",
        None,
        None,
        lambda r: r["id"] == "fs1",
    ),
    (
        "delete_filter_status",
        {"filter_status_id": "fs1"},
        {},
        "DELETE",
        "/v2/filters/statuses/fs1",
        None,
        None,
        lambda r: r == {"ok": True, "filter_status_id": "fs1"},
    ),
    # Instance information
    (
        "get_instance",
        {},
        {"domain": "mastodon.social"},
        "GET",
        "/v2/instance",
        None,
        None,
        lambda r: r["domain"] == "mastodon.social",
    ),
    (
        "list_instance_peers",
        {},
        ["a.example"],
        "GET",
        "/v1/instance/peers",
        None,
        None,
        lambda r: r["peers"] == ["a.example"],
    ),
    (
        "get_instance_activity",
        {},
        [{"week": "1", "statuses": "5"}],
        "GET",
        "/v1/instance/activity",
        None,
        None,
        lambda r: r["weeks"][0]["statuses"] == "5",
    ),
    (
        "list_instance_rules",
        {},
        [{"id": "1", "text": "Be kind"}],
        "GET",
        "/v1/instance/rules",
        None,
        None,
        lambda r: r["rules"][0]["text"] == "Be kind",
    ),
    (
        "list_instance_domain_blocks",
        {},
        [{"domain": "bad.example"}],
        "GET",
        "/v1/instance/domain_blocks",
        None,
        None,
        lambda r: r["domain_blocks"][0]["domain"] == "bad.example",
    ),
    (
        "get_extended_description",
        {},
        {"content": "<p>hi</p>"},
        "GET",
        "/v1/instance/extended_description",
        None,
        None,
        lambda r: r["content"] == "<p>hi</p>",
    ),
    (
        "get_privacy_policy",
        {},
        {"content": "<p>pp</p>"},
        "GET",
        "/v1/instance/privacy_policy",
        None,
        None,
        lambda r: r["content"] == "<p>pp</p>",
    ),
    (
        "get_terms_of_service",
        {"date": "2025-01-01"},
        {"content": "<p>tos</p>"},
        "GET",
        "/v1/instance/terms_of_service/2025-01-01",
        None,
        None,
        lambda r: r["content"] == "<p>tos</p>",
    ),
    (
        "list_translation_languages",
        {},
        {"en": ["de"]},
        "GET",
        "/v1/instance/translation_languages",
        None,
        None,
        lambda r: r["languages"] == {"en": ["de"]},
    ),
    (
        "list_instance_languages",
        {},
        [{"code": "en", "name": "English"}],
        "GET",
        "/v1/instance/languages",
        None,
        None,
        lambda r: r["languages"][0]["code"] == "en",
    ),
    (
        "list_custom_emojis",
        {},
        [{"shortcode": "blobcat"}],
        "GET",
        "/v1/custom_emojis",
        None,
        None,
        lambda r: r["emojis"][0]["shortcode"] == "blobcat",
    ),
    (
        "list_directory",
        {"offset": 40, "order": "new", "local": True},
        [ACCT],
        "GET",
        "/v1/directory",
        {"offset": 40, "limit": 40, "order": "new", "local": "true"},
        None,
        lambda r: r["accounts"][0]["id"] == "7",
    ),
    (
        "list_announcements",
        {"with_dismissed": True},
        [{"id": "a1"}],
        "GET",
        "/v1/announcements",
        {"with_dismissed": "true"},
        None,
        lambda r: r["announcements"][0]["id"] == "a1",
    ),
    (
        "get_oembed",
        {"url": "https://mastodon.social/@user/12345", "maxwidth": 500},
        {"type": "rich", "html": "<iframe></iframe>", "width": 500},
        "GET",
        "/oembed",
        {"url": "https://mastodon.social/@user/12345", "maxwidth": 500},
        None,
        lambda r: r["html"] == "<iframe></iframe>",
    ),
    (
        "dismiss_announcement",
        {"announcement_id": "a1"},
        {},
        "POST",
        "/v1/announcements/a1/dismiss",
        None,
        None,
        lambda r: r == {"ok": True, "announcement_id": "a1"},
    ),
    (
        "add_announcement_reaction",
        {"announcement_id": "a1", "name": "blobcat"},
        {},
        "PUT",
        "/v1/announcements/a1/reactions/blobcat",
        None,
        None,
        lambda r: r["name"] == "blobcat",
    ),
    (
        "remove_announcement_reaction",
        {"announcement_id": "a1", "name": "blobcat"},
        {},
        "DELETE",
        "/v1/announcements/a1/reactions/blobcat",
        None,
        None,
        lambda r: r["ok"] is True,
    ),
    # Collections
    (
        "create_collection",
        {"name": "Artists", "sensitive": False, "account_ids": ["7"]},
        {"id": "col1"},
        "POST",
        "/v1/collections",
        None,
        {"name": "Artists", "sensitive": "false", "account_ids[]": ["7"]},
        lambda r: r["id"] == "col1",
    ),
    (
        "get_collection",
        {"collection_id": "col1"},
        {"collection": {"id": "col1"}},
        "GET",
        "/v1/collections/col1",
        None,
        None,
        lambda r: r["collection"]["id"] == "col1",
    ),
    (
        "list_account_collections",
        {"account_id": "7", "offset": 10},
        {"collections": [{"id": "col1"}]},
        "GET",
        "/v1/accounts/7/collections",
        {"offset": 10, "limit": 40},
        None,
        lambda r: r["collections"][0]["id"] == "col1",
    ),
    (
        "list_featured_in_collections",
        {"account_id": "7"},
        {"collections": []},
        "GET",
        "/v1/accounts/7/in_collections",
        {"offset": 0},
        None,
        lambda r: r["collections"] == [],
    ),
    (
        "update_collection",
        {"collection_id": "col1", "description": "New"},
        {"id": "col1"},
        "PATCH",
        "/v1/collections/col1",
        None,
        {"description": "New"},
        lambda r: r["id"] == "col1",
    ),
    (
        "delete_collection",
        {"collection_id": "col1"},
        {},
        "DELETE",
        "/v1/collections/col1",
        None,
        None,
        lambda r: r == {"ok": True, "collection_id": "col1"},
    ),
    (
        "add_collection_account",
        {"collection_id": "col1", "account_id": "7"},
        {"id": "i1"},
        "POST",
        "/v1/collections/col1/items",
        None,
        {"account_id": "7"},
        lambda r: r["id"] == "i1",
    ),
    (
        "remove_collection_item",
        {"collection_id": "col1", "item_id": "i1"},
        {},
        "DELETE",
        "/v1/collections/col1/items/i1",
        None,
        None,
        lambda r: r["item_id"] == "i1",
    ),
    (
        "revoke_collection_inclusion",
        {"collection_id": "col1", "item_id": "i1"},
        {},
        "POST",
        "/v1/collections/col1/items/i1/revoke",
        None,
        None,
        lambda r: r["collection_id"] == "col1",
    ),
    # Annual reports
    (
        "list_annual_reports",
        {},
        {"annual_reports": [{"year": 2025}], "accounts": [], "statuses": []},
        "GET",
        "/v1/annual_reports",
        None,
        None,
        lambda r: r["annual_reports"][0]["year"] == 2025,
    ),
    (
        "get_annual_report",
        {"year": 2025},
        {"annual_reports": [{"year": 2025, "data": {"archetype": "lurker"}}]},
        "GET",
        "/v1/annual_reports/2025",
        None,
        None,
        lambda r: r["annual_reports"][0]["data"]["archetype"] == "lurker",
    ),
    (
        "get_annual_report_state",
        {"year": 2025},
        {"state": "generating"},
        "GET",
        "/v1/annual_reports/2025/state",
        None,
        None,
        lambda r: r == {"year": 2025, "state": "generating"},
    ),
    (
        "mark_annual_report_read",
        {"year": 2025},
        {},
        "POST",
        "/v1/annual_reports/2025/read",
        None,
        None,
        lambda r: r == {"ok": True, "year": 2025},
    ),
    (
        "generate_annual_report",
        {"year": 2025},
        {},
        "POST",
        "/v1/annual_reports/2025/generate",
        None,
        None,
        lambda r: r == {"year": 2025, "generating": False},
    ),
]


@pytest.mark.parametrize(
    "cap,params,body,method,path,query,form,check",
    ROUTES,
    ids=[r[0] for r in ROUTES],
)
def test_capability_request_and_shape(
    cap, params, body, method, path, query, form, check
):
    session = fake_session([FakeResponse(200, json_body=body)])
    adapter = _adapter_with(session)

    result = adapter.execute(f"mastodon.{cap}", params, CREDS)

    sent_method, sent_path, kwargs = _call(session)
    assert sent_method == method
    assert sent_path == path
    assert kwargs["headers"]["Authorization"] == "Bearer test-token"
    for key, value in (query or {}).items():
        assert kwargs["params"][key] == value
    for key, value in (form or {}).items():
        assert kwargs["data"][key] == value
    assert check(result)


class TestExtendedBehaviour:
    def test_post_status_poll_quote_and_idempotency(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.post_status",
            {
                "status": "Vote",
                "language": "en",
                "quoted_status_id": "77",
                "quote_approval_policy": "nobody",
                "poll": {"options": ["a", "b"], "expires_in": 600, "multiple": True},
                "idempotency_key": "key-1",
            },
            CREDS,
        )
        _, _, kwargs = _call(session)
        assert kwargs["headers"]["Idempotency-Key"] == "key-1"
        assert kwargs["data"]["poll[options][]"] == ["a", "b"]
        assert kwargs["data"]["poll[expires_in]"] == 600
        assert kwargs["data"]["poll[multiple]"] == "true"
        assert kwargs["data"]["quoted_status_id"] == "77"
        assert kwargs["data"]["quote_approval_policy"] == "nobody"
        assert kwargs["data"]["language"] == "en"

    def test_post_status_generates_idempotency_key(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.post_status", {"status": "hi"}, CREDS)
        assert session.request.call_args.kwargs["headers"]["Idempotency-Key"]

    def test_post_status_scheduled_returns_scheduled_status(self):
        scheduled = {"id": "s1", "scheduled_at": "2030-01-01T00:00:00Z"}
        session = fake_session([FakeResponse(200, json_body=scheduled)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.post_status",
            {"status": "later", "scheduled_at": "2030-01-01T00:00:00Z"},
            CREDS,
        )
        assert result == scheduled

    def test_post_status_poll_needs_two_options(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "mastodon.post_status",
                {"status": "x", "poll": {"options": ["a"], "expires_in": 60}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_status_delete_media(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.delete_status", {"status_id": "9", "delete_media": True}, CREDS
        )
        assert session.request.call_args.kwargs["params"] == {"delete_media": "true"}

    def test_boost_with_visibility(self):
        session = fake_session([FakeResponse(200, json_body=SAMPLE_STATUS)])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.boost_status", {"status_id": "9", "visibility": "unlisted"}, CREDS
        )
        assert session.request.call_args.kwargs["data"] == {"visibility": "unlisted"}

    def test_follow_languages_and_list_exclusive(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"following": True}),
                FakeResponse(200, json_body={"id": "l1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.follow", {"account_id": "7", "languages": ["en"]}, CREDS
        )
        assert session.request.call_args.kwargs["data"]["languages[]"] == ["en"]
        adapter.execute(
            "mastodon.create_list", {"title": "T", "exclusive": True}, CREDS
        )
        assert session.request.call_args.kwargs["data"]["exclusive"] == "true"

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.read_hashtag_timeline", {"hashtag": "../accounts"}, CREDS
        )
        _, path, _ = _call(session)
        assert path == "/v1/timelines/tag/..%2Faccounts"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_tag", {"tag": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_read_list_timeline_escapes_id_once(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.read_list_timeline", {"list_id": "a b/c"}, CREDS)
        _, path, _ = _call(session)
        assert path == "/v1/timelines/list/a%20b%2Fc"

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("mastodon.list_bookmarks", {}),
            ("mastodon.list_favourites", {}),
            ("mastodon.list_quotes", {"status_id": "9"}),
        ],
    )
    def test_internal_id_lists_have_no_cursor_on_last_page(self, cap, params):
        prev_only = {"Link": '<https://mastodon.social/api/v1/x?min_id=3>; rel="prev"'}
        session = fake_session(
            [FakeResponse(200, json_body=[SAMPLE_STATUS], headers=prev_only)]
        )
        adapter = _adapter_with(session)
        assert adapter.execute(cap, params, CREDS)["next_max_id"] is None

    def test_internal_id_lists_use_link_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body=[SAMPLE_STATUS], headers=LINK_NEXT)]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute("mastodon.list_bookmarks", {}, CREDS)["next_max_id"] == "55"
        )

    def test_set_account_note_empty_string_clears(self):
        session = fake_session([FakeResponse(200, json_body={"note": ""})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.set_account_note", {"account_id": "7", "comment": ""}, CREDS
        )
        assert session.request.call_args.kwargs["data"] == {"comment": ""}

    def test_follow_lists_use_link_header_only(self):
        session = fake_session([FakeResponse(200, json_body=[ACCT], headers=LINK_NEXT)])
        adapter = _adapter_with(session)
        result = adapter.execute("mastodon.list_followers", {"account_id": "7"}, CREDS)
        assert result["next_max_id"] == "55"

    def test_read_grouped_notifications(self):
        body = {
            "accounts": [ACCT],
            "statuses": [],
            "notification_groups": [{"group_key": "g"}],
        }
        session = fake_session([FakeResponse(200, json_body=body, headers=LINK_NEXT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_grouped_notifications",
            {
                "grouped_types": ["favourite"],
                "include_filtered": False,
                "limit": 10,
                "supported_types": ["quote"],
            },
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v2/notifications")
        assert kwargs["params"]["grouped_types[]"] == ["favourite"]
        assert kwargs["params"]["supported_types[]"] == ["quote"]
        assert kwargs["params"]["include_filtered"] == "false"
        assert kwargs["params"]["limit"] == 10
        assert result["notification_groups"][0]["group_key"] == "g"
        assert result["next_max_id"] == "55"

    def test_get_markers_defaults_to_both_timelines(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("mastodon.get_markers", {}, CREDS)
        params = session.request.call_args.kwargs["params"]
        assert params["timeline[]"] == ["home", "notifications"]

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("mastodon.update_credentials", {}),
            ("mastodon.update_profile", {}),
            ("mastodon.set_account_note", {"account_id": "7"}),
            ("mastodon.update_notification_policy", {}),
            ("mastodon.save_markers", {}),
            ("mastodon.update_collection", {"collection_id": "c"}),
            ("mastodon.get_accounts", {"account_ids": []}),
            ("mastodon.create_filter", {"title": "T", "context": []}),
            ("mastodon.add_list_accounts", {"list_id": "l1"}),
            ("mastodon.get_oembed", {}),
        ],
    )
    def test_missing_input_is_bad_request(self, cap, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_generate_annual_report_accepted(self):
        session = fake_session([FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.generate_annual_report", {"year": 2025}, CREDS
        )
        assert _call(session)[:2] == ("POST", "/v1/annual_reports/2025/generate")
        assert result == {"year": 2025, "generating": True}

    def test_get_annual_report_missing_year_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.get_annual_report", {"year": 1999}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_search_filters_and_paging(self):
        session = fake_session([FakeResponse(200, json_body={"hashtags": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.search",
            {
                "q": "rust",
                "type": "hashtags",
                "following": True,
                "exclude_unreviewed": True,
                "offset": 20,
                "max_id": "90",
                "min_id": "10",
            },
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v2/search")
        assert kwargs["params"] == {
            "q": "rust",
            "limit": 20,
            "type": "hashtags",
            "max_id": "90",
            "min_id": "10",
            "following": "true",
            "exclude_unreviewed": "true",
            "offset": 20,
        }

    def test_search_accounts_following_and_offset(self):
        session = fake_session([FakeResponse(200, json_body=[ACCT])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.search_accounts",
            {"q": "al", "following": True, "offset": 5, "limit": 80},
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/accounts/search")
        assert kwargs["params"] == {
            "q": "al",
            "limit": 80,
            "following": "true",
            "offset": 5,
        }
        assert result["accounts"][0]["id"] == "7"

    def test_verify_credentials_allow_nonfunctional(self):
        session = fake_session([FakeResponse(200, json_body=ACCT)])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.verify_credentials", {"allow_nonfunctional": True}, CREDS
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/accounts/verify_credentials")
        assert kwargs["params"] == {"allow_nonfunctional": "true"}

    def test_read_home_timeline_excludes(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_home_timeline",
            {"exclude_reblogs": True, "exclude_replies": False, "exclude_quotes": True},
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/timelines/home")
        assert kwargs["params"] == {
            "limit": 20,
            "exclude_reblogs": "true",
            "exclude_quotes": "true",
            "exclude_replies": "false",
        }
        assert result["items"][0]["id"] == "12345"

    def test_read_hashtag_timeline_tag_filters(self):
        session = fake_session([FakeResponse(200, json_body=[SAMPLE_STATUS])])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.read_hashtag_timeline",
            {
                "hashtag": "rust",
                "any": ["go"],
                "all": ["wasm"],
                "none": ["crypto"],
                "remote": True,
                "min_id": "100",
            },
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/timelines/tag/rust")
        assert kwargs["params"]["any[]"] == ["go"]
        assert kwargs["params"]["all[]"] == ["wasm"]
        assert kwargs["params"]["none[]"] == ["crypto"]
        assert kwargs["params"]["remote"] == "true"
        assert kwargs["params"]["min_id"] == "100"

    def test_read_public_timeline_since_and_min_id(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.read_public_timeline", {"since_id": "5", "min_id": "6"}, CREDS
        )
        params = session.request.call_args.kwargs["params"]
        assert (params["since_id"], params["min_id"]) == ("5", "6")

    @pytest.mark.parametrize(
        "cap,path,limit",
        [
            ("mastodon.trending_tags", "/v1/trends/tags", 10),
            ("mastodon.trending_statuses", "/v1/trends/statuses", 20),
            ("mastodon.trending_links", "/v1/trends/links", 10),
        ],
    )
    def test_trending_offset(self, cap, path, limit):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(cap, {"offset": 10}, CREDS)
        method, sent_path, kwargs = _call(session)
        assert (method, sent_path) == ("GET", path)
        assert kwargs["params"] == {"limit": limit, "offset": 10}

    def test_read_notifications_filters_and_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "n9"}], headers=LINK_NEXT)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.read_notifications",
            {
                "types": ["mention"],
                "account_id": "7",
                "include_filtered": True,
                "supported_types": ["quote"],
                "since_id": "1",
                "min_id": "2",
                "limit": 80,
            },
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/notifications")
        assert kwargs["params"] == {
            "limit": 80,
            "since_id": "1",
            "min_id": "2",
            "types[]": ["mention"],
            "account_id": "7",
            "supported_types[]": ["quote"],
            "include_filtered": "true",
        }
        assert result == {"notifications": [{"id": "n9"}], "next_max_id": "55"}

    def test_get_notification_supported_types(self):
        session = fake_session([FakeResponse(200, json_body={"id": "n1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "mastodon.get_notification",
            {"notification_id": "n1", "supported_types": ["quote"]},
            CREDS,
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/notifications/n1")
        assert kwargs["params"] == {"supported_types[]": ["quote"]}

    def test_list_conversations_link_cursor_only(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "c1"}], headers=LINK_NEXT),
                FakeResponse(200, json_body=[{"id": "c2"}]),
            ]
        )
        adapter = _adapter_with(session)
        first = adapter.execute(
            "mastodon.list_conversations", {"since_id": "3", "min_id": "4"}, CREDS
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/conversations")
        assert kwargs["params"] == {"limit": 20, "since_id": "3", "min_id": "4"}
        assert first["next_max_id"] == "55"
        second = adapter.execute("mastodon.list_conversations", {}, CREDS)
        assert second["next_max_id"] is None

    def test_list_follow_requests_paging(self):
        session = fake_session([FakeResponse(200, json_body=[ACCT], headers=LINK_NEXT)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "mastodon.list_follow_requests", {"max_id": "60", "limit": 10}, CREDS
        )
        method, path, kwargs = _call(session)
        assert (method, path) == ("GET", "/v1/follow_requests")
        assert kwargs["params"] == {"limit": 10, "max_id": "60"}
        assert result == {"accounts": [ACCT], "next_max_id": "55"}

    def test_update_media_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("mastodon.update_media", {"media_id": "m9"}, CREDS)
        assert exc.value.code == NOT_FOUND


class TestCatalog:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cap["capability_id"]

    def test_every_capability_is_under_its_scope_option(self):
        from capabilities import CAPABILITIES

        options: dict = {}
        for cap in CAPABILITIES:
            for so in cap["scope_options"]:
                options.setdefault(so["scope"], set()).update(so["capabilities"])
        for cap in CAPABILITIES:
            if not cap["required_scopes"]:
                continue
            scope = cap["required_scopes"][0]
            assert cap["capability_id"] in options.get(scope, set()), cap[
                "capability_id"
            ]

    def test_umbrella_read_scope_is_opt_in_and_narrow(self):
        from capabilities import CAPABILITIES

        read_opts = [
            so
            for cap in CAPABILITIES
            for so in cap["scope_options"]
            if so["scope"] == "read"
        ]
        assert len(read_opts) == 1
        assert read_opts[0]["default"] is False
        assert set(read_opts[0]["capabilities"]) == {
            "mastodon.list_suggestions",
            "mastodon.remove_suggestion",
        }

    def test_public_endpoints_need_no_scope(self):
        from capabilities import CAPABILITIES

        scopes = {c["capability_id"]: c["required_scopes"] for c in CAPABILITIES}
        for cid in (
            "mastodon.trending_tags",
            "mastodon.get_instance",
            "mastodon.list_directory",
            "mastodon.get_oembed",
            "mastodon.list_announcements",
        ):
            assert scopes[cid] == [], cid
        assert scopes["mastodon.read_list_timeline"] == ["read:lists"]
        assert scopes["mastodon.boost_status"] == ["write:statuses"]

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    assert node["x-enum-from"] in ids
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_param_descriptions_follow_ui_copy_rules(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                desc = prop.get("description")
                if desc is None:
                    continue
                assert len(desc) <= 100, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc

    def test_writes_are_not_annotated_read(self):
        from capabilities import CAPABILITIES

        read_prefixes = ("get_", "list_", "read_", "search", "lookup_", "verify_")
        read_extra = {"mastodon.translate_status", "mastodon.trending_tags"}
        for cap in CAPABILITIES:
            name = cap["capability_id"].split(".", 1)[1]
            is_read = name.startswith(read_prefixes) or name.startswith("trending_")
            if is_read or cap["capability_id"] in read_extra:
                assert cap["effect"] == "read", cap["capability_id"]
            else:
                assert cap["effect"] in ("write", "destructive"), cap["capability_id"]
            assert cap.get("destructive", False) == (cap["effect"] == "destructive")
