"""Tests for BlueskyAdapter — HTTP mocks via constellation_connector.testing."""

import base64

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import BlueskyAdapter, _parse_at_uri, _parse_facets

CREDS = {
    "identifier": "alice.bsky.social",
    "app_password": "abcd-efgh-ijkl-mnop",
}
CREDS_CUSTOM_PDS = {**CREDS, "pds_host": "pds.example.com"}

PDS_BASE = "https://bsky.social"
CHAT_BASE = PDS_BASE
CHAT_PROXY = "did:web:api.bsky.chat#bsky_chat"

DID = "did:plc:abcdef123456"

CREATE_SESSION_BODY = {
    "accessJwt": "ACCESS-JWT-1",
    "refreshJwt": "REFRESH-JWT-1",
    "did": DID,
    "handle": "alice.bsky.social",
}

SAMPLE_POST_RECORD = {
    "uri": f"at://{DID}/app.bsky.feed.post/abc123",
    "cid": "bafy-cid-abc123",
    "author": {"did": DID, "handle": "alice.bsky.social"},
    "record": {"text": "hello", "createdAt": "2026-05-29T12:00:00.000Z"},
    "indexedAt": "2026-05-29T12:00:01.000Z",
}


def _adapter_with(session) -> BlueskyAdapter:
    """Build an adapter whose HTTPClient is bound to ``session`` and whose DNS
    resolver returns a benign public IP (1.1.1.1) so the SSRF check passes."""
    adapter = BlueskyAdapter()
    adapter._http_factory = lambda base_url, _s=session: HTTPClient(
        base_url=base_url, session=_s, backoff_base=0, backoff_max=0
    )
    adapter._resolve_host = lambda host, port: [
        (None, None, None, None, ("1.1.1.1", 0))
    ]
    # Deterministic clock for createdAt assertions.
    adapter._now = lambda: 1748520000.0  # 2025-05-29T12:00:00Z
    return adapter


def _seed_session(adapter, *, pds_host: str = "bsky.social"):
    """Skip the createSession HTTP call by pre-populating the cache."""
    from adapter import _Session

    sess = _Session(
        access_jwt="ACCESS-JWT-1",
        refresh_jwt="REFRESH-JWT-1",
        did=DID,
        handle="alice.bsky.social",
        pds=pds_host,
    )
    key = (pds_host, CREDS["identifier"], CREDS["app_password"])
    adapter._sessions[key] = sess
    return sess


class TestCredsAndSSRF:
    def test_missing_identifier(self):
        adapter = BlueskyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.read_timeline", {}, {"app_password": "x"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_app_password(self):
        adapter = BlueskyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.read_timeline", {}, {"identifier": "alice.bsky.social"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_ssrf_blocks_localhost_host(self):
        adapter = BlueskyAdapter()
        # No DNS call should be reached because the host name itself is denied.
        adapter._resolve_host = lambda *_a, **_k: pytest.fail(
            "DNS should not be consulted for denied host"
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.read_timeline",
                {},
                {**CREDS, "pds_host": "localhost"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_ssrf_blocks_metadata_ip(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda host, port: [
            (None, None, None, None, ("169.254.169.254", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.read_timeline",
                {},
                {**CREDS, "pds_host": "evil.example.com"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_pds_host_accepts_url_form(self):
        # createSession + getTimeline mocked so we exercise the URL-stripping path.
        session = fake_session(
            [
                FakeResponse(200, json_body=CREATE_SESSION_BODY),
                FakeResponse(200, json_body={"feed": [], "cursor": None}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "bluesky.read_timeline",
            {},
            {**CREDS, "pds_host": "https://bsky.social/"},
        )
        # createSession was hit against bsky.social, not the URL string.
        first_url = session.request.call_args_list[0].args[1]
        assert first_url == f"{PDS_BASE}/xrpc/com.atproto.server.createSession"


class TestSessionLifecycle:
    def test_createSession_called_on_first_use(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=CREATE_SESSION_BODY),
                FakeResponse(200, json_body={"feed": [], "cursor": None}),
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute("bluesky.read_timeline", {}, CREDS)

        first_call = session.request.call_args_list[0]
        assert first_call.args[0] == "POST"
        assert first_call.args[1].endswith("/xrpc/com.atproto.server.createSession")
        assert first_call.kwargs["json"] == {
            "identifier": CREDS["identifier"],
            "password": CREDS["app_password"],
        }
        # The follow-on getTimeline call carries the new Bearer.
        second_call = session.request.call_args_list[1]
        assert second_call.kwargs["headers"]["Authorization"] == "Bearer ACCESS-JWT-1"

    def test_createSession_caches_across_calls(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=CREATE_SESSION_BODY),
                FakeResponse(200, json_body={"feed": [], "cursor": None}),
                FakeResponse(200, json_body={"feed": [], "cursor": None}),
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute("bluesky.read_timeline", {}, CREDS)
        adapter.execute("bluesky.read_timeline", {}, CREDS)

        # Only one createSession call — second timeline reuses the cached JWT.
        urls = [c.args[1] for c in session.request.call_args_list]
        assert sum("createSession" in u for u in urls) == 1

    def test_createSession_failure_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.read_timeline", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_expired_access_jwt_refreshes_and_retries(self):
        # Pre-seed a session, then have the first XRPC call return 401 → the
        # adapter calls refreshSession, retries the original call, and succeeds.
        session = fake_session(
            [
                FakeResponse(401, json_body={}),  # first getTimeline
                FakeResponse(
                    200,
                    json_body={
                        "accessJwt": "ACCESS-JWT-2",
                        "refreshJwt": "REFRESH-JWT-2",
                        "did": DID,
                        "handle": "alice.bsky.social",
                    },
                ),  # refreshSession
                FakeResponse(200, json_body={"feed": [], "cursor": None}),  # retry
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute("bluesky.read_timeline", {}, CREDS)

        assert result == {"feed": [], "cursor": None}
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[1].endswith("/xrpc/com.atproto.server.refreshSession")
        # Retry carried the new bearer.
        assert (
            session.request.call_args_list[2].kwargs["headers"]["Authorization"]
            == "Bearer ACCESS-JWT-2"
        )

    def test_dead_refresh_jwt_falls_back_to_create_session(self):
        # 1st call 401 → refreshSession 401 → fallback createSession ok → retry ok.
        session = fake_session(
            [
                FakeResponse(401, json_body={}),  # initial getTimeline
                FakeResponse(401, json_body={}),  # refreshSession
                FakeResponse(
                    200,
                    json_body={
                        "accessJwt": "ACCESS-JWT-3",
                        "refreshJwt": "REFRESH-JWT-3",
                        "did": DID,
                        "handle": "alice.bsky.social",
                    },
                ),  # fallback createSession
                FakeResponse(200, json_body={"feed": [], "cursor": None}),  # retry
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute("bluesky.read_timeline", {}, CREDS)

        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[1].endswith("/xrpc/com.atproto.server.refreshSession")
        assert urls[2].endswith("/xrpc/com.atproto.server.createSession")


class TestReads:
    def test_get_profile_defaults_to_self(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "did": DID,
                        "handle": "alice.bsky.social",
                        "displayName": "Alice",
                        "description": "bio",
                        "followsCount": 10,
                        "followersCount": 20,
                        "postsCount": 30,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute("bluesky.get_profile", {}, CREDS)

        assert result["did"] == DID
        assert result["displayName"] == "Alice"
        assert result["followersCount"] == 20
        called = session.request.call_args_list[0]
        assert called.kwargs["params"]["actor"] == DID

    def test_read_timeline_clamps_limit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"feed": [], "cursor": None})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute("bluesky.read_timeline", {"limit": 500}, CREDS)

        called = session.request.call_args_list[0]
        assert called.kwargs["params"]["limit"] == 100

    def test_read_author_feed_requires_actor(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.read_author_feed", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_thread_passes_params(self):
        session = fake_session([FakeResponse(200, json_body={"thread": {}})])
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.get_thread",
            {"uri": f"at://{DID}/app.bsky.feed.post/abc", "depth": 3},
            CREDS,
        )

        called = session.request.call_args_list[0]
        assert called.kwargs["params"]["depth"] == 3
        assert called.kwargs["params"]["uri"].startswith("at://")

    def test_search_posts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"posts": [SAMPLE_POST_RECORD], "cursor": "next-cursor"},
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute("bluesky.search_posts", {"q": "constellation"}, CREDS)

        assert result["cursor"] == "next-cursor"
        assert len(result["posts"]) == 1

    def test_read_notifications(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "notifications": [
                            {
                                "uri": "at://x/y/z",
                                "reason": "like",
                                "isRead": False,
                            }
                        ],
                        "cursor": None,
                        "seenAt": "2026-05-29T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute("bluesky.read_notifications", {}, CREDS)

        assert result["notifications"][0]["reason"] == "like"
        assert result["seenAt"] == "2026-05-29T00:00:00Z"


class TestCreatePost:
    def test_create_post_minimal(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uri": f"at://{DID}/app.bsky.feed.post/aaa",
                        "cid": "bafy-aaa",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute("bluesky.create_post", {"text": "hello world"}, CREDS)

        assert result["uri"].endswith("/app.bsky.feed.post/aaa")
        called = session.request.call_args_list[0]
        body = called.kwargs["json"]
        assert body["repo"] == DID
        assert body["collection"] == "app.bsky.feed.post"
        record = body["record"]
        assert record["text"] == "hello world"
        assert record["langs"] == ["en"]
        assert record["createdAt"].endswith("Z")
        assert "reply" not in record

    def test_create_post_text_too_long_rejected(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.create_post", {"text": "x" * 301}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_post_resolves_reply_root_and_parent(self):
        parent_uri = f"at://{DID}/app.bsky.feed.post/parent"
        root_uri = f"at://{DID}/app.bsky.feed.post/root"
        # getPostThread returns a 2-deep chain; root walk should pick root_uri.
        thread = {
            "thread": {
                "post": {"uri": parent_uri, "cid": "cid-parent"},
                "parent": {
                    "post": {"uri": root_uri, "cid": "cid-root"},
                },
            }
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=thread),
                FakeResponse(
                    200,
                    json_body={
                        "uri": f"at://{DID}/app.bsky.feed.post/new",
                        "cid": "cid-new",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.create_post",
            {"text": "thanks!", "reply_to_uri": parent_uri},
            CREDS,
        )

        create_call = session.request.call_args_list[1]
        record = create_call.kwargs["json"]["record"]
        assert record["reply"]["parent"]["uri"] == parent_uri
        assert record["reply"]["parent"]["cid"] == "cid-parent"
        assert record["reply"]["root"]["uri"] == root_uri
        assert record["reply"]["root"]["cid"] == "cid-root"

    def test_create_post_top_level_parent_becomes_root(self):
        parent_uri = f"at://{DID}/app.bsky.feed.post/parent"
        thread = {
            "thread": {
                "post": {"uri": parent_uri, "cid": "cid-parent"},
                # No `parent` key — chain terminates at this node.
            }
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=thread),
                FakeResponse(200, json_body={"uri": "at://x/y/z", "cid": "c"}),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.create_post",
            {"text": "first reply", "reply_to_uri": parent_uri},
            CREDS,
        )

        record = session.request.call_args_list[1].kwargs["json"]["record"]
        assert record["reply"]["parent"]["uri"] == parent_uri
        assert record["reply"]["root"]["uri"] == parent_uri

    def test_create_post_auto_facets_links(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://x/y/z", "cid": "c"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.create_post",
            {"text": "look at https://example.com please"},
            CREDS,
        )

        record = session.request.call_args_list[0].kwargs["json"]["record"]
        facets = record["facets"]
        assert len(facets) == 1
        assert facets[0]["features"][0]["uri"] == "https://example.com"
        assert facets[0]["features"][0]["$type"] == "app.bsky.richtext.facet#link"

    def test_create_post_caller_facets_override(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://x/y/z", "cid": "c"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        custom_facets = [{"index": {"byteStart": 0, "byteEnd": 5}, "features": []}]
        adapter.execute(
            "bluesky.create_post",
            {"text": "hello https://example.com", "facets": custom_facets},
            CREDS,
        )

        record = session.request.call_args_list[0].kwargs["json"]["record"]
        assert record["facets"] == custom_facets

    def test_create_post_external_embed(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://x/y/z", "cid": "c"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.create_post",
            {
                "text": "shared",
                "embed_external": {
                    "uri": "https://example.com",
                    "title": "Example",
                    "description": "An example site",
                },
            },
            CREDS,
        )

        record = session.request.call_args_list[0].kwargs["json"]["record"]
        assert record["embed"]["$type"] == "app.bsky.embed.external"
        assert record["embed"]["external"]["uri"] == "https://example.com"


class TestDeletePost:
    def test_delete_rejects_foreign_repo(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.delete_post",
                {
                    "uri": "at://did:plc:other/app.bsky.feed.post/abc",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        _seed_session(adapter)

        uri = f"at://{DID}/app.bsky.feed.post/abc"
        result = adapter.execute("bluesky.delete_post", {"uri": uri}, CREDS)

        assert result == {"ok": True, "uri": uri}
        called = session.request.call_args_list[0]
        assert called.kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.feed.post",
            "rkey": "abc",
        }


class TestLikeRepostFollow:
    def test_like_sends_uri_and_cid(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://like/uri", "cid": "lc"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute(
            "bluesky.like",
            {"uri": "at://target", "cid": "target-cid"},
            CREDS,
        )

        record = session.request.call_args_list[0].kwargs["json"]["record"]
        assert record["subject"]["uri"] == "at://target"
        assert record["subject"]["cid"] == "target-cid"
        assert result["uri"] == "at://like/uri"

    def test_repost_sends_uri_and_cid(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://rp/uri", "cid": "rc"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute(
            "bluesky.repost",
            {"uri": "at://target", "cid": "target-cid"},
            CREDS,
        )
        call = session.request.call_args_list[0]
        assert call.kwargs["json"]["collection"] == "app.bsky.feed.repost"

    def test_follow_resolves_handle_to_did(self):
        # Handle → getProfile → createRecord(follow)
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"did": "did:plc:target", "handle": "bob.bsky.social"},
                ),
                FakeResponse(200, json_body={"uri": "at://follow/uri", "cid": "fc"}),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute("bluesky.follow", {"actor": "bob.bsky.social"}, CREDS)

        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith("/xrpc/app.bsky.actor.getProfile")
        follow_record = session.request.call_args_list[1].kwargs["json"]["record"]
        assert follow_record["subject"] == "did:plc:target"

    def test_follow_with_did_skips_resolution(self):
        session = fake_session(
            [FakeResponse(200, json_body={"uri": "at://x", "cid": "c"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute("bluesky.follow", {"actor": "did:plc:bob"}, CREDS)

        assert len(session.request.call_args_list) == 1
        record = session.request.call_args_list[0].kwargs["json"]["record"]
        assert record["subject"] == "did:plc:bob"

    def test_unfollow_rejects_foreign_repo(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.unfollow",
                {"follow_uri": "at://did:plc:other/app.bsky.graph.follow/abc"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUploadBlob:
    def test_upload_blob_decodes_base64_and_posts(self):
        body = b"fake-image-bytes"
        encoded = base64.b64encode(body).decode()
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "blob": {
                            "$type": "blob",
                            "ref": {"$link": "bafy-blob"},
                            "mimeType": "image/png",
                            "size": len(body),
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute(
            "bluesky.upload_blob",
            {"content_base64": encoded, "mime_type": "image/png"},
            CREDS,
        )

        assert result["blob"]["mimeType"] == "image/png"
        called = session.request.call_args_list[0]
        assert called.kwargs["data"] == body
        assert called.kwargs["headers"]["Content-Type"] == "image/png"

    def test_upload_blob_rejects_garbage_base64(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.upload_blob",
                {"content_base64": "@@@not-base64@@@", "mime_type": "image/png"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDMs:
    def test_list_convos_proxies_through_pds(self):
        session = fake_session(
            [FakeResponse(200, json_body={"convos": [], "cursor": None})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        adapter.execute("bluesky.list_convos", {}, CREDS)

        call = session.request.call_args_list[0]
        assert call.args[1] == f"{PDS_BASE}/xrpc/chat.bsky.convo.listConvos"
        assert call.kwargs["headers"]["atproto-proxy"] == CHAT_PROXY
        assert call.kwargs["headers"]["Authorization"] == "Bearer ACCESS-JWT-1"

    def test_chat_post_uses_custom_pds_and_proxy(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "sentAt": "t"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter, pds_host="pds.example.com")

        adapter.execute(
            "bluesky.send_message",
            {"convoId": "conv1", "text": "hi"},
            CREDS_CUSTOM_PDS,
        )

        call = session.request.call_args_list[0]
        assert call.args[1] == (
            "https://pds.example.com/xrpc/chat.bsky.convo.sendMessage"
        )
        assert call.kwargs["headers"]["atproto-proxy"] == CHAT_PROXY

    def test_non_chat_call_has_no_proxy_header(self):
        _, calls = _run("bluesky.read_timeline", {}, {"feed": []})
        assert "atproto-proxy" not in calls[0].kwargs["headers"]

    def test_send_message_payload_shape(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "m1", "sentAt": "2026-05-29T12:00:00Z"},
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)

        result = adapter.execute(
            "bluesky.send_message",
            {"convoId": "conv1", "text": "hello"},
            CREDS,
        )

        assert result["id"] == "m1"
        body = session.request.call_args_list[0].kwargs["json"]
        assert body == {"convoId": "conv1", "message": {"text": "hello"}}

    def test_send_message_text_too_long(self):
        adapter = BlueskyAdapter()
        adapter._resolve_host = lambda *_a: [(None, None, None, None, ("1.1.1.1", 0))]
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.send_message",
                {"convoId": "c", "text": "x" * 1001},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUnknownCapability:
    def test_unknown(self):
        adapter = BlueskyAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestHelpers:
    def test_parse_at_uri(self):
        assert _parse_at_uri("at://did:plc:abc/app.bsky.feed.post/3kxyz") == (
            "did:plc:abc",
            "app.bsky.feed.post",
            "3kxyz",
        )

    def test_parse_at_uri_invalid(self):
        with pytest.raises(ExecutionError):
            _parse_at_uri("https://example.com")

    def test_parse_facets_link_and_tag(self):
        text = "hello https://example.com #constellation"
        facets = _parse_facets(text)
        # one link + one tag
        kinds = sorted(f["features"][0]["$type"] for f in facets)
        assert kinds == [
            "app.bsky.richtext.facet#link",
            "app.bsky.richtext.facet#tag",
        ]
        # Byte offsets for ASCII text equal char offsets.
        link_facet = next(
            f for f in facets if f["features"][0]["$type"].endswith("#link")
        )
        assert link_facet["index"]["byteStart"] == text.index("https://")
        assert link_facet["index"]["byteEnd"] == text.index("https://") + len(
            "https://example.com"
        )

    def test_parse_facets_byte_offsets_for_multibyte_text(self):
        # Each emoji is 4 UTF-8 bytes; verify link offsets are byte-accurate.
        text = "🦋🦋 https://bsky.app yay"
        facets = _parse_facets(text)
        link = next(f for f in facets if f["features"][0]["$type"].endswith("#link"))
        # Two 4-byte emojis + one space = 9 bytes before the URL.
        assert link["index"]["byteStart"] == 9
        assert link["index"]["byteEnd"] == 9 + len("https://bsky.app")


# --- New caps: get_profiles, get_likes, get_reposted_by, get_actor_likes, get_feed,
# list_lists, get_list, resolve_handle, mute_actor, unmute_actor, block, unblock ---


class TestGetProfiles:
    def test_requires_actors(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.get_profiles", {"actors": []}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_too_many(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.get_profiles", {"actors": [f"u{i}" for i in range(26)]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_success(self):
        session = fake_session(
            [FakeResponse(200, json_body={"profiles": [{"did": DID}]})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute(
            "bluesky.get_profiles", {"actors": ["alice", "bob"]}, CREDS
        )
        assert result["profiles"][0]["did"] == DID
        sent = session.request.call_args.kwargs["params"]
        assert ("actors", "alice") in sent
        assert ("actors", "bob") in sent


class TestGetLikes:
    def test_requires_uri(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.get_likes", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "likes": [{"actor": {"did": DID}}],
                        "cursor": "C",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.get_likes", {"uri": f"at://{DID}/x/y"}, CREDS)
        assert result["cursor"] == "C"
        assert result["likes"][0]["actor"]["did"] == DID


class TestGetRepostedBy:
    def test_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"repostedBy": [{"did": DID}], "cursor": "C"},
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute(
            "bluesky.get_reposted_by", {"uri": f"at://{DID}/x/y"}, CREDS
        )
        assert result["repostedBy"][0]["did"] == DID


class TestGetActorLikes:
    def test_success(self):
        session = fake_session(
            [FakeResponse(200, json_body={"feed": [SAMPLE_POST_RECORD], "cursor": "C"})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.get_actor_likes", {"actor": "alice"}, CREDS)
        assert result["cursor"] == "C"
        assert len(result["feed"]) == 1


class TestGetFeed:
    def test_success(self):
        session = fake_session(
            [FakeResponse(200, json_body={"feed": [SAMPLE_POST_RECORD]})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.get_feed", {"feed": "at://feeds/x"}, CREDS)
        assert len(result["feed"]) == 1


class TestLists:
    def test_list_lists(self):
        session = fake_session(
            [FakeResponse(200, json_body={"lists": [{"name": "Hobbies"}]})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.list_lists", {"actor": "alice"}, CREDS)
        assert result["lists"][0]["name"] == "Hobbies"

    def test_get_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "list": {"name": "Hobbies"},
                        "items": [{"subject": {"did": DID}}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.get_list", {"list": "at://list/x"}, CREDS)
        assert result["list"]["name"] == "Hobbies"
        assert result["items"][0]["subject"]["did"] == DID


class TestResolveHandle:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={"did": DID})])
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute(
            "bluesky.resolve_handle", {"handle": "alice.bsky.social"}, CREDS
        )
        assert result["did"] == DID


class TestMuteActor:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.mute_actor", {"actor": "alice"}, CREDS)
        assert result == {"ok": True}
        sent_json = session.request.call_args.kwargs["json"]
        assert sent_json == {"actor": "alice"}


class TestUnmuteActor:
    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.unmute_actor", {"actor": "alice"}, CREDS)
        assert result == {"ok": True}


class TestBlock:
    def test_success_with_did(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "uri": f"at://{DID}/app.bsky.graph.block/abc",
                        "cid": "bafy-block",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute("bluesky.block", {"actor": DID}, CREDS)
        assert result["uri"].startswith("at://")
        assert result["cid"] == "bafy-block"
        sent = session.request.call_args.kwargs["json"]
        assert sent["collection"] == "app.bsky.graph.block"
        assert sent["record"]["subject"] == DID


class TestUnblock:
    def test_requires_owned(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.unblock",
                {"block_uri": "at://did:plc:other/app.bsky.graph.block/x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute(
            "bluesky.unblock",
            {"block_uri": f"at://{DID}/app.bsky.graph.block/abc"},
            CREDS,
        )
        assert result == {"ok": True}


def _run(capability, params, *bodies):
    """Execute ``capability`` against canned responses; return (result, calls)."""
    session = fake_session([FakeResponse(200, json_body=b) for b in bodies])
    adapter = _adapter_with(session)
    _seed_session(adapter)
    result = adapter.execute(capability, params, CREDS)
    return result, session.request.call_args_list


class TestActorExtras:
    def test_search_actors_typeahead(self):
        result, calls = _run(
            "bluesky.search_actors_typeahead",
            {"q": "ali", "limit": 500},
            {"actors": [{"did": DID}]},
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == (
            f"{PDS_BASE}/xrpc/app.bsky.actor.searchActorsTypeahead"
        )
        assert calls[0].kwargs["params"] == {"q": "ali", "limit": 100}
        assert result == {"actors": [{"did": DID}]}

    def test_get_suggested_actors(self):
        result, calls = _run(
            "bluesky.get_suggested_actors",
            {"cursor": "c1"},
            {"actors": [{"did": DID}], "cursor": "c2"},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.actor.getSuggestions")
        assert calls[0].kwargs["params"] == {"limit": 50, "cursor": "c1"}
        assert result["cursor"] == "c2"

    def test_get_preferences(self):
        prefs = [{"$type": "app.bsky.actor.defs#adultContentPref", "enabled": False}]
        result, calls = _run("bluesky.get_preferences", {}, {"preferences": prefs})
        assert calls[0].args[1].endswith("/xrpc/app.bsky.actor.getPreferences")
        assert result == {"preferences": prefs}

    def test_put_preferences(self):
        prefs = [{"$type": "app.bsky.actor.defs#adultContentPref", "enabled": True}]
        result, calls = _run("bluesky.put_preferences", {"preferences": prefs}, {})
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1].endswith("/xrpc/app.bsky.actor.putPreferences")
        assert calls[0].kwargs["json"] == {"preferences": prefs}
        assert result == {"ok": True}

    def test_put_preferences_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.put_preferences", {"preferences": [{"enabled": 1}]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_profile_merges_existing_record(self):
        existing = {
            "uri": f"at://{DID}/app.bsky.actor.profile/self",
            "cid": "bafy-old",
            "value": {
                "$type": "app.bsky.actor.profile",
                "displayName": "Old",
                "description": "keep me",
                "website": "https://old.example",
            },
        }
        result, calls = _run(
            "bluesky.update_profile",
            {"displayName": "New", "website": ""},
            existing,
            {"uri": existing["uri"], "cid": "bafy-new"},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.getRecord")
        assert calls[0].kwargs["params"] == {
            "repo": DID,
            "collection": "app.bsky.actor.profile",
            "rkey": "self",
        }
        put = calls[1]
        assert put.args[1].endswith("/xrpc/com.atproto.repo.putRecord")
        assert put.kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.actor.profile",
            "rkey": "self",
            "record": {
                "$type": "app.bsky.actor.profile",
                "displayName": "New",
                "description": "keep me",
            },
            "swapRecord": "bafy-old",
        }
        assert result == {"uri": existing["uri"], "cid": "bafy-new"}

    def test_update_profile_creates_when_missing(self):
        session = fake_session(
            [
                FakeResponse(400, json_body={"error": "RecordNotFound"}),
                FakeResponse(200, json_body={"uri": "at://x", "cid": "c"}),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        adapter.execute("bluesky.update_profile", {"displayName": "Hi"}, CREDS)
        put = session.request.call_args_list[1].kwargs["json"]
        assert put["record"] == {
            "$type": "app.bsky.actor.profile",
            "displayName": "Hi",
        }
        assert "swapRecord" not in put

    def test_update_profile_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.update_profile", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeedExtras:
    def test_get_posts(self):
        uris = [f"at://{DID}/app.bsky.feed.post/a", f"at://{DID}/app.bsky.feed.post/b"]
        result, calls = _run(
            "bluesky.get_posts", {"uris": uris}, {"posts": [SAMPLE_POST_RECORD]}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getPosts")
        assert calls[0].kwargs["params"] == [("uris", uris[0]), ("uris", uris[1])]
        assert result == {"posts": [SAMPLE_POST_RECORD]}

    def test_get_posts_rejects_too_many(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.get_posts", {"uris": [f"at://x/{i}" for i in range(26)]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_quotes(self):
        result, calls = _run(
            "bluesky.get_quotes",
            {"uri": "at://p", "cid": "c", "limit": 10},
            {"posts": [SAMPLE_POST_RECORD], "cursor": "n", "uri": "at://p"},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getQuotes")
        assert calls[0].kwargs["params"] == {"uri": "at://p", "cid": "c", "limit": 10}
        assert result == {"posts": [SAMPLE_POST_RECORD], "cursor": "n"}

    def test_get_quotes_sort_top(self):
        _, calls = _run(
            "bluesky.get_quotes", {"uri": "at://p", "sort": "top"}, {"posts": []}
        )
        assert calls[0].kwargs["params"] == {
            "uri": "at://p",
            "limit": 50,
            "sort": "top",
        }

    def test_get_list_feed(self):
        result, calls = _run(
            "bluesky.get_list_feed", {"list": "at://l"}, {"feed": [], "cursor": "n"}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getListFeed")
        assert calls[0].kwargs["params"] == {"list": "at://l", "limit": 50}
        assert result == {"feed": [], "cursor": "n"}

    def test_get_actor_feeds(self):
        result, calls = _run(
            "bluesky.get_actor_feeds", {"actor": "alice"}, {"feeds": [{"uri": "f"}]}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getActorFeeds")
        assert calls[0].kwargs["params"]["actor"] == "alice"
        assert result == {"feeds": [{"uri": "f"}], "cursor": None}

    def test_get_feed_generator(self):
        result, calls = _run(
            "bluesky.get_feed_generator",
            {"feed": "at://g"},
            {"view": {"uri": "at://g"}, "isOnline": True, "isValid": True},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getFeedGenerator")
        assert calls[0].kwargs["params"] == {"feed": "at://g"}
        assert result == {"view": {"uri": "at://g"}, "isOnline": True, "isValid": True}

    def test_get_feed_generators(self):
        result, calls = _run(
            "bluesky.get_feed_generators",
            {"feeds": ["at://a", "at://b"]},
            {"feeds": [{"uri": "at://a"}]},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getFeedGenerators")
        assert calls[0].kwargs["params"] == [("feeds", "at://a"), ("feeds", "at://b")]
        assert result == {"feeds": [{"uri": "at://a"}]}

    def test_get_suggested_feeds(self):
        result, calls = _run(
            "bluesky.get_suggested_feeds", {"limit": 5}, {"feeds": [], "cursor": "z"}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.feed.getSuggestedFeeds")
        assert calls[0].kwargs["params"] == {"limit": 5}
        assert result == {"feeds": [], "cursor": "z"}

    def test_unrepost(self):
        uri = f"at://{DID}/app.bsky.feed.repost/r1"
        result, calls = _run("bluesky.unrepost", {"repost_uri": uri}, {})
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.deleteRecord")
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.feed.repost",
            "rkey": "r1",
        }
        assert result == {"ok": True, "repost_uri": uri}

    def test_unrepost_rejects_wrong_collection(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.unrepost",
                {"repost_uri": f"at://{DID}/app.bsky.feed.post/r1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_unrepost_rejects_foreign_repo(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.unrepost",
                {"repost_uri": "at://did:plc:other/app.bsky.feed.repost/r1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBookmarks:
    def test_list_bookmarks(self):
        result, calls = _run(
            "bluesky.list_bookmarks", {}, {"bookmarks": [{"item": {}}], "cursor": "n"}
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1].endswith("/xrpc/app.bsky.bookmark.getBookmarks")
        assert result == {"bookmarks": [{"item": {}}], "cursor": "n"}

    def test_create_bookmark(self):
        result, calls = _run(
            "bluesky.create_bookmark", {"uri": "at://p", "cid": "c"}, {}
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1].endswith("/xrpc/app.bsky.bookmark.createBookmark")
        assert calls[0].kwargs["json"] == {"uri": "at://p", "cid": "c"}
        assert result == {"ok": True, "uri": "at://p"}

    def test_delete_bookmark(self):
        result, calls = _run("bluesky.delete_bookmark", {"uri": "at://p"}, {})
        assert calls[0].args[1].endswith("/xrpc/app.bsky.bookmark.deleteBookmark")
        assert calls[0].kwargs["json"] == {"uri": "at://p"}
        assert result == {"ok": True, "uri": "at://p"}


class TestGraphReads:
    @pytest.mark.parametrize(
        "capability,path,key",
        [
            ("bluesky.list_blocks", "app.bsky.graph.getBlocks", "blocks"),
            ("bluesky.list_mutes", "app.bsky.graph.getMutes", "mutes"),
            ("bluesky.list_muted_lists", "app.bsky.graph.getListMutes", "lists"),
            ("bluesky.list_blocked_lists", "app.bsky.graph.getListBlocks", "lists"),
        ],
    )
    def test_paged_self_lists(self, capability, path, key):
        result, calls = _run(
            capability, {"limit": 7, "cursor": "c"}, {key: [{"x": 1}], "cursor": "n"}
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/{path}"
        assert calls[0].kwargs["params"] == {"limit": 7, "cursor": "c"}
        assert result == {key: [{"x": 1}], "cursor": "n"}

    def test_list_known_followers(self):
        result, calls = _run(
            "bluesky.list_known_followers",
            {"actor": "bob"},
            {"subject": {"did": "d"}, "followers": [{"did": DID}]},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getKnownFollowers")
        assert calls[0].kwargs["params"] == {"actor": "bob", "limit": 50}
        assert result["followers"] == [{"did": DID}]
        assert result["subject"] == {"did": "d"}

    def test_get_relationships(self):
        result, calls = _run(
            "bluesky.get_relationships",
            {"actor": DID, "others": ["bob", "carol"]},
            {"actor": DID, "relationships": [{"did": "b"}]},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getRelationships")
        assert calls[0].kwargs["params"] == [
            ("actor", DID),
            ("others", "bob"),
            ("others", "carol"),
        ]
        assert result == {"actor": DID, "relationships": [{"did": "b"}]}

    def test_get_suggested_follows(self):
        result, calls = _run(
            "bluesky.get_suggested_follows",
            {"actor": "bob"},
            {"suggestions": [{"did": "x"}], "isFallback": True},
        )
        assert (
            calls[0].args[1].endswith("/xrpc/app.bsky.graph.getSuggestedFollowsByActor")
        )
        assert result == {"suggestions": [{"did": "x"}], "isFallback": True}

    def test_list_lists_with_membership(self):
        result, calls = _run(
            "bluesky.list_lists_with_membership",
            {"actor": "bob", "purposes": ["modlist"]},
            {"listsWithMembership": [{"list": {}}], "cursor": None},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getListsWithMembership")
        assert calls[0].kwargs["params"] == [
            ("actor", "bob"),
            ("limit", 50),
            ("purposes", "modlist"),
        ]
        assert result["listsWithMembership"] == [{"list": {}}]

    def test_list_lists_with_membership_rejects_bad_purpose(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.list_lists_with_membership",
                {"actor": "bob", "purposes": ["nope"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestStarterPacks:
    def test_get_starter_pack(self):
        result, calls = _run(
            "bluesky.get_starter_pack",
            {"starterPack": "at://sp"},
            {"starterPack": {"uri": "at://sp"}},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getStarterPack")
        assert calls[0].kwargs["params"] == {"starterPack": "at://sp"}
        assert result == {"starterPack": {"uri": "at://sp"}}

    def test_get_starter_packs(self):
        result, calls = _run(
            "bluesky.get_starter_packs",
            {"uris": ["at://a"]},
            {"starterPacks": [{"uri": "at://a"}]},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getStarterPacks")
        assert calls[0].kwargs["params"] == [("uris", "at://a")]
        assert result == {"starterPacks": [{"uri": "at://a"}]}

    def test_list_actor_starter_packs(self):
        result, calls = _run(
            "bluesky.list_actor_starter_packs",
            {"actor": "bob"},
            {"starterPacks": [], "cursor": "n"},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.getActorStarterPacks")
        assert calls[0].kwargs["params"] == {"actor": "bob", "limit": 50}
        assert result == {"starterPacks": [], "cursor": "n"}

    def test_search_starter_packs(self):
        result, calls = _run(
            "bluesky.search_starter_packs", {"q": "art"}, {"starterPacks": [{}]}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.searchStarterPacks")
        assert calls[0].kwargs["params"] == {"q": "art", "limit": 25}
        assert result == {"starterPacks": [{}], "cursor": None}


class TestGraphWrites:
    @pytest.mark.parametrize(
        "capability,path,params",
        [
            ("bluesky.mute_list", "app.bsky.graph.muteActorList", {"list": "at://l"}),
            (
                "bluesky.unmute_list",
                "app.bsky.graph.unmuteActorList",
                {"list": "at://l"},
            ),
            ("bluesky.mute_thread", "app.bsky.graph.muteThread", {"root": "at://r"}),
            (
                "bluesky.unmute_thread",
                "app.bsky.graph.unmuteThread",
                {"root": "at://r"},
            ),
        ],
    )
    def test_mute_procedures(self, capability, path, params):
        result, calls = _run(capability, params, {})
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/{path}"
        assert calls[0].kwargs["json"] == params
        assert result == {"ok": True}

    def test_block_list_creates_listblock(self):
        list_uri = "at://did:plc:mod/app.bsky.graph.list/l1"
        result, calls = _run(
            "bluesky.block_list", {"list": list_uri}, {"uri": "at://b", "cid": "c"}
        )
        sent = calls[0].kwargs["json"]
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.createRecord")
        assert sent["repo"] == DID
        assert sent["collection"] == "app.bsky.graph.listblock"
        assert sent["record"] == {
            "$type": "app.bsky.graph.listblock",
            "subject": list_uri,
            "createdAt": "2025-05-29T12:00:00.000000Z",
        }
        assert result == {"uri": "at://b", "cid": "c"}

    def test_unblock_list(self):
        uri = f"at://{DID}/app.bsky.graph.listblock/k"
        result, calls = _run("bluesky.unblock_list", {"listblock_uri": uri}, {})
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.graph.listblock",
            "rkey": "k",
        }
        assert result == {"ok": True, "listblock_uri": uri}

    def test_create_list(self):
        result, calls = _run(
            "bluesky.create_list",
            {"name": "Friends", "purpose": "modlist", "description": "d"},
            {"uri": "at://l", "cid": "c"},
        )
        record = calls[0].kwargs["json"]["record"]
        assert calls[0].kwargs["json"]["collection"] == "app.bsky.graph.list"
        assert record["name"] == "Friends"
        assert record["purpose"] == "app.bsky.graph.defs#modlist"
        assert record["description"] == "d"
        assert result == {"uri": "at://l", "cid": "c"}

    def test_create_list_rejects_bad_purpose(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.create_list", {"name": "x", "purpose": "other"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_list(self):
        list_uri = f"at://{DID}/app.bsky.graph.list/l1"
        existing = {
            "uri": list_uri,
            "cid": "old",
            "value": {
                "$type": "app.bsky.graph.list",
                "name": "Old",
                "purpose": "app.bsky.graph.defs#curatelist",
                "description": "gone",
                "createdAt": "2025-01-01T00:00:00Z",
            },
        }
        result, calls = _run(
            "bluesky.update_list",
            {"list": list_uri, "name": "New", "description": ""},
            existing,
            {"uri": list_uri, "cid": "new"},
        )
        assert calls[0].kwargs["params"]["rkey"] == "l1"
        put = calls[1].kwargs["json"]
        assert calls[1].args[1].endswith("/xrpc/com.atproto.repo.putRecord")
        assert put["swapRecord"] == "old"
        assert put["rkey"] == "l1"
        assert put["record"] == {
            "$type": "app.bsky.graph.list",
            "name": "New",
            "purpose": "app.bsky.graph.defs#curatelist",
            "createdAt": "2025-01-01T00:00:00Z",
        }
        assert result == {"uri": list_uri, "cid": "new"}

    def test_update_list_rejects_foreign_list(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.update_list",
                {"list": "at://did:plc:x/app.bsky.graph.list/l", "name": "n"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_list(self):
        list_uri = f"at://{DID}/app.bsky.graph.list/l1"
        result, calls = _run("bluesky.delete_list", {"list": list_uri}, {})
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.graph.list",
            "rkey": "l1",
        }
        assert result == {"ok": True, "list": list_uri}

    def test_add_list_member_resolves_handle(self):
        list_uri = f"at://{DID}/app.bsky.graph.list/l1"
        result, calls = _run(
            "bluesky.add_list_member",
            {"list": list_uri, "actor": "bob.bsky.social"},
            {"did": "did:plc:bob"},
            {"uri": "at://li", "cid": "c"},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.actor.getProfile")
        record = calls[1].kwargs["json"]["record"]
        assert calls[1].kwargs["json"]["collection"] == "app.bsky.graph.listitem"
        assert record["subject"] == "did:plc:bob"
        assert record["list"] == list_uri
        assert result == {"uri": "at://li", "cid": "c"}

    def test_remove_list_member(self):
        uri = f"at://{DID}/app.bsky.graph.listitem/i1"
        result, calls = _run("bluesky.remove_list_member", {"listitem_uri": uri}, {})
        assert calls[0].kwargs["json"]["collection"] == "app.bsky.graph.listitem"
        assert result == {"ok": True, "listitem_uri": uri}


class TestNotificationExtras:
    def test_get_unread_notification_count(self):
        result, calls = _run(
            "bluesky.get_unread_notification_count", {"priority": True}, {"count": 4}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.notification.getUnreadCount")
        assert calls[0].kwargs["params"] == {"priority": "true"}
        assert result == {"count": 4}

    def test_get_notification_preferences(self):
        prefs = {"like": {"include": "all", "list": True, "push": False}}
        result, calls = _run(
            "bluesky.get_notification_preferences", {}, {"preferences": prefs}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.notification.getPreferences")
        assert result == {"preferences": prefs}

    def test_put_notification_preferences_sends_only_known_keys(self):
        like = {"include": "follows", "list": True, "push": False}
        result, calls = _run(
            "bluesky.put_notification_preferences",
            {"like": like, "bogus": 1},
            {"preferences": {"like": like}},
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1].endswith("/xrpc/app.bsky.notification.putPreferencesV2")
        assert calls[0].kwargs["json"] == {"like": like}
        assert result == {"preferences": {"like": like}}

    def test_put_notification_preferences_requires_a_key(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.put_notification_preferences", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_activity_subscriptions(self):
        result, calls = _run(
            "bluesky.list_activity_subscriptions",
            {},
            {"subscriptions": [{"did": "x"}], "cursor": "n"},
        )
        assert (
            calls[0]
            .args[1]
            .endswith("/xrpc/app.bsky.notification.listActivitySubscriptions")
        )
        assert result == {"subscriptions": [{"did": "x"}], "cursor": "n"}

    def test_put_activity_subscription(self):
        sub = {"post": True, "reply": False}
        result, calls = _run(
            "bluesky.put_activity_subscription",
            {"actor": "did:plc:bob", "post": True},
            {"subject": "did:plc:bob", "activitySubscription": sub},
        )
        assert (
            calls[0]
            .args[1]
            .endswith("/xrpc/app.bsky.notification.putActivitySubscription")
        )
        assert calls[0].kwargs["json"] == {
            "subject": "did:plc:bob",
            "activitySubscription": sub,
        }
        assert result == {"subject": "did:plc:bob", "activitySubscription": sub}


class TestLabelsAndReports:
    def test_get_labeler_services(self):
        result, calls = _run(
            "bluesky.get_labeler_services",
            {"dids": ["did:plc:mod"], "detailed": True},
            {"views": [{"uri": "at://mod"}]},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.labeler.getServices")
        assert calls[0].kwargs["params"] == [
            ("dids", "did:plc:mod"),
            ("detailed", "true"),
        ]
        assert result == {"views": [{"uri": "at://mod"}]}

    def test_query_labels(self):
        result, calls = _run(
            "bluesky.query_labels",
            {"uriPatterns": ["at://did:plc:x/*"], "sources": ["did:plc:mod"]},
            {"labels": [{"val": "spam"}], "cursor": "n"},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.label.queryLabels")
        assert calls[0].kwargs["params"] == [
            ("uriPatterns", "at://did:plc:x/*"),
            ("sources", "did:plc:mod"),
            ("limit", 50),
        ]
        assert result == {"labels": [{"val": "spam"}], "cursor": "n"}

    def test_create_report_for_post(self):
        result, calls = _run(
            "bluesky.create_report",
            {
                "reasonType": "reasonSpam",
                "reason": "bot",
                "subject_uri": "at://p",
                "subject_cid": "c",
            },
            {"id": 9, "createdAt": "2026-01-01T00:00:00Z"},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.moderation.createReport")
        assert calls[0].kwargs["json"] == {
            "reasonType": "com.atproto.moderation.defs#reasonSpam",
            "subject": {
                "$type": "com.atproto.repo.strongRef",
                "uri": "at://p",
                "cid": "c",
            },
            "reason": "bot",
        }
        assert result["id"] == 9
        assert result["reasonType"] == "com.atproto.moderation.defs#reasonSpam"

    def test_create_report_for_account(self):
        _, calls = _run(
            "bluesky.create_report",
            {"reasonType": "reasonRude", "subject_did": "did:plc:bad"},
            {"id": 1},
        )
        assert calls[0].kwargs["json"]["subject"] == {
            "$type": "com.atproto.admin.defs#repoRef",
            "did": "did:plc:bad",
        }

    def test_create_report_needs_subject(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.create_report", {"reasonType": "reasonSpam"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_report_rejects_unknown_reason(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.create_report",
                {"reasonType": "nope", "subject_did": "did:plc:x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestRepoAndIdentity:
    def test_get_record(self):
        result, calls = _run(
            "bluesky.get_record",
            {"repo": DID, "collection": "app.bsky.feed.post", "rkey": "k"},
            {"uri": "at://r", "cid": "c", "value": {"text": "hi"}},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.getRecord")
        assert calls[0].kwargs["params"] == {
            "repo": DID,
            "collection": "app.bsky.feed.post",
            "rkey": "k",
        }
        assert result == {"uri": "at://r", "cid": "c", "value": {"text": "hi"}}

    def test_get_record_rejects_bad_collection(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.get_record",
                {"repo": DID, "collection": "../evil", "rkey": "k"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_records(self):
        result, calls = _run(
            "bluesky.list_records",
            {"repo": DID, "collection": "app.bsky.graph.follow", "reverse": True},
            {"records": [{"uri": "at://f"}], "cursor": "n"},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.listRecords")
        assert calls[0].kwargs["params"] == {
            "repo": DID,
            "collection": "app.bsky.graph.follow",
            "limit": 50,
            "reverse": "true",
        }
        assert result == {"records": [{"uri": "at://f"}], "cursor": "n"}

    def test_describe_repo_defaults_to_self(self):
        result, calls = _run(
            "bluesky.describe_repo",
            {},
            {"did": DID, "handle": "alice", "collections": ["app.bsky.feed.post"]},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.describeRepo")
        assert calls[0].kwargs["params"] == {"repo": DID}
        assert result["collections"] == ["app.bsky.feed.post"]

    def test_get_session_scrubs_tokens(self):
        result, calls = _run(
            "bluesky.get_session",
            {},
            {
                "did": DID,
                "handle": "alice",
                "accessJwt": "LEAK",
                "refreshJwt": "LEAK2",
            },
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.server.getSession")
        assert result == {"did": DID, "handle": "alice"}

    def test_describe_server(self):
        result, calls = _run(
            "bluesky.describe_server",
            {},
            {"did": "did:web:bsky.social", "availableUserDomains": [".bsky.social"]},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.server.describeServer")
        assert result["availableUserDomains"] == [".bsky.social"]

    def test_resolve_did(self):
        result, calls = _run(
            "bluesky.resolve_did", {"did": DID}, {"didDoc": {"id": DID}}
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.identity.resolveDid")
        assert calls[0].kwargs["params"] == {"did": DID}
        assert result == {"didDoc": {"id": DID}}

    def test_resolve_did_rejects_handle(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("bluesky.resolve_did", {"did": "alice"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_resolve_identity(self):
        result, calls = _run(
            "bluesky.resolve_identity",
            {"identifier": "alice.bsky.social"},
            {"did": DID, "handle": "alice.bsky.social", "didDoc": {}},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.identity.resolveIdentity")
        assert calls[0].kwargs["params"] == {"identifier": "alice.bsky.social"}
        assert result == {"did": DID, "handle": "alice.bsky.social", "didDoc": {}}


class TestDMExtras:
    def test_list_convos_passes_filters(self):
        _, calls = _run(
            "bluesky.list_convos",
            {"readState": "unread", "status": "request"},
            {"convos": []},
        )
        assert calls[0].kwargs["params"] == {
            "limit": 50,
            "readState": "unread",
            "status": "request",
        }

    def test_list_convos_passes_kind_and_lock_status(self):
        _, calls = _run(
            "bluesky.list_convos",
            {"kind": "group", "lockStatus": "locked"},
            {"convos": [{"id": "g1"}]},
        )
        assert calls[0].kwargs["params"] == {
            "limit": 50,
            "kind": "group",
            "lockStatus": "locked",
        }

    def test_get_convo(self):
        result, calls = _run(
            "bluesky.get_convo", {"convoId": "c1"}, {"convo": {"id": "c1"}}
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.getConvo"
        assert calls[0].kwargs["params"] == {"convoId": "c1"}
        assert result == {"convo": {"id": "c1"}}

    def test_get_convo_for_members_resolves_handles(self):
        result, calls = _run(
            "bluesky.get_convo_for_members",
            {"members": ["bob.bsky.social", "did:plc:carol"]},
            {"did": "did:plc:bob"},
            {"convo": {"id": "c9"}},
        )
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/app.bsky.actor.getProfile"
        assert calls[1].args[1] == (
            f"{CHAT_BASE}/xrpc/chat.bsky.convo.getConvoForMembers"
        )
        assert calls[1].kwargs["params"] == [
            ("members", "did:plc:bob"),
            ("members", "did:plc:carol"),
        ]
        assert result == {"convo": {"id": "c9"}}

    def test_get_convo_availability(self):
        result, calls = _run(
            "bluesky.get_convo_availability",
            {"members": ["did:plc:bob"]},
            {"canChat": True},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.getConvoAvailability")
        assert result == {"canChat": True, "convo": None}

    def test_list_convo_requests(self):
        result, calls = _run(
            "bluesky.list_convo_requests", {}, {"requests": [{"id": "r"}]}
        )
        assert calls[0].args[1] == (
            f"{CHAT_BASE}/xrpc/chat.bsky.convo.listConvoRequests"
        )
        assert result == {"requests": [{"id": "r"}], "cursor": None}

    def test_get_chat_unread_counts(self):
        result, calls = _run(
            "bluesky.get_chat_unread_counts",
            {},
            {"unreadAcceptedConvos": 2, "unreadRequestConvos": 1},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.getUnreadCounts")
        assert result == {"unreadAcceptedConvos": 2, "unreadRequestConvos": 1}

    def test_get_chat_log(self):
        result, calls = _run(
            "bluesky.get_chat_log", {"cursor": "r1"}, {"logs": [{}], "cursor": "r2"}
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.getLog")
        assert calls[0].kwargs["params"] == {"cursor": "r1"}
        assert result == {"logs": [{}], "cursor": "r2"}

    def test_send_message_batch(self):
        result, calls = _run(
            "bluesky.send_message_batch",
            {"items": [{"convoId": "a", "text": "hi"}, {"convoId": "b", "text": "yo"}]},
            {"items": [{"id": "m1"}, {"id": "m2"}]},
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.sendMessageBatch"
        assert calls[0].kwargs["json"] == {
            "items": [
                {"convoId": "a", "message": {"text": "hi"}},
                {"convoId": "b", "message": {"text": "yo"}},
            ]
        }
        assert result == {"items": [{"id": "m1"}, {"id": "m2"}]}

    def test_send_message_batch_rejects_long_text(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.send_message_batch",
                {"items": [{"convoId": "a", "text": "x" * 1001}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_message_for_self(self):
        result, calls = _run(
            "bluesky.delete_message_for_self",
            {"convoId": "c", "messageId": "m"},
            {"id": "m"},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.deleteMessageForSelf")
        assert calls[0].kwargs["json"] == {"convoId": "c", "messageId": "m"}
        assert result == {"id": "m", "ok": True}

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("bluesky.add_reaction", "addReaction"),
            ("bluesky.remove_reaction", "removeReaction"),
        ],
    )
    def test_reactions(self, capability, method):
        params = {"convoId": "c", "messageId": "m", "value": "👍"}
        result, calls = _run(capability, params, {"message": {"id": "m"}})
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.{method}"
        assert calls[0].kwargs["json"] == params
        assert result == {"message": {"id": "m"}}

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("bluesky.mute_convo", "muteConvo"),
            ("bluesky.unmute_convo", "unmuteConvo"),
        ],
    )
    def test_mute_toggles(self, capability, method):
        result, calls = _run(capability, {"convoId": "c"}, {"convo": {"id": "c"}})
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.{method}"
        assert calls[0].kwargs["json"] == {"convoId": "c"}
        assert result == {"convo": {"id": "c"}}

    def test_mark_convo_read(self):
        result, calls = _run(
            "bluesky.mark_convo_read",
            {"convoId": "c", "messageId": "m"},
            {"convo": {"id": "c", "unreadCount": 0}},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.updateRead")
        assert calls[0].kwargs["json"] == {"convoId": "c", "messageId": "m"}
        assert result["convo"]["unreadCount"] == 0

    def test_mark_all_convos_read(self):
        result, calls = _run(
            "bluesky.mark_all_convos_read", {"status": "accepted"}, {"updatedCount": 3}
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.updateAllRead")
        assert calls[0].kwargs["json"] == {"status": "accepted"}
        assert result == {"updatedCount": 3}

    def test_accept_convo(self):
        result, calls = _run("bluesky.accept_convo", {"convoId": "c"}, {"rev": "r"})
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.acceptConvo")
        assert result == {"ok": True, "rev": "r"}

    def test_leave_convo(self):
        result, calls = _run(
            "bluesky.leave_convo", {"convoId": "c"}, {"convoId": "c", "rev": "r"}
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.convo.leaveConvo")
        assert calls[0].kwargs["json"] == {"convoId": "c"}
        assert result == {"convoId": "c", "rev": "r"}


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        scoped = {
            cap_id
            for c in CAPABILITIES
            for option in c["scope_options"]
            for cap_id in option["capabilities"]
        }
        assert scoped == set(ids)
        adapter = BlueskyAdapter()
        for cap_id in ids:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap_id, {}, {})
            assert "unknown capability" not in str(exc.value)

    def test_scope_option_matches_required_scope(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for c in CAPABILITIES:
            for option in c["scope_options"]:
                for cap_id in option["capabilities"]:
                    assert by_id[cap_id]["required_scopes"] == [option["scope"]]

    def test_writes_are_not_read(self):
        from capabilities import CAPABILITIES, WRITE

        for c in CAPABILITIES:
            if c["required_scopes"] == [WRITE]:
                assert c["effect"] in ("write", "destructive"), c["capability_id"]

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)


class TestGates:
    POST = f"at://{DID}/app.bsky.feed.post/p1"

    def _not_found(self):
        return FakeResponse(400, json_body={"error": "RecordNotFound"})

    def test_set_threadgate_new(self):
        session = fake_session(
            [
                self._not_found(),
                FakeResponse(200, json_body={"uri": "at://tg", "cid": "c"}),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.execute(
            "bluesky.set_threadgate",
            {
                "post_uri": self.POST,
                "allow": ["mention", "following"],
                "allow_lists": [f"at://{DID}/app.bsky.graph.list/l"],
                "hidden_replies": ["at://reply"],
            },
            CREDS,
        )
        calls = session.request.call_args_list
        assert calls[0].kwargs["params"] == {
            "repo": DID,
            "collection": "app.bsky.feed.threadgate",
            "rkey": "p1",
        }
        put = calls[1].kwargs["json"]
        assert calls[1].args[1].endswith("/xrpc/com.atproto.repo.putRecord")
        assert put["rkey"] == "p1"
        assert put["collection"] == "app.bsky.feed.threadgate"
        assert "swapRecord" not in put
        assert put["record"] == {
            "$type": "app.bsky.feed.threadgate",
            "post": self.POST,
            "allow": [
                {"$type": "app.bsky.feed.threadgate#mentionRule"},
                {"$type": "app.bsky.feed.threadgate#followingRule"},
                {
                    "$type": "app.bsky.feed.threadgate#listRule",
                    "list": f"at://{DID}/app.bsky.graph.list/l",
                },
            ],
            "hiddenReplies": ["at://reply"],
            "createdAt": "2025-05-29T12:00:00.000000Z",
        }
        assert result == {"uri": "at://tg", "cid": "c"}

    def test_set_threadgate_nobody_and_keeps_created_at(self):
        existing = {
            "uri": "at://tg",
            "cid": "old",
            "value": {"post": self.POST, "createdAt": "2024-01-01T00:00:00Z"},
        }
        _, calls = _run(
            "bluesky.set_threadgate",
            {"post_uri": self.POST, "allow": []},
            existing,
            {"uri": "at://tg", "cid": "new"},
        )
        put = calls[1].kwargs["json"]
        assert put["swapRecord"] == "old"
        assert put["record"]["allow"] == []
        assert put["record"]["createdAt"] == "2024-01-01T00:00:00Z"

    def test_set_threadgate_hide_on_open_post_adds_no_allow(self):
        _, calls = _run(
            "bluesky.set_threadgate",
            {"post_uri": self.POST, "hidden_replies": ["at://r1"]},
            {"value": {"post": self.POST, "createdAt": "2024-01-01T00:00:00Z"}},
            {"uri": "at://tg", "cid": "c"},
        )
        record = calls[1].kwargs["json"]["record"]
        assert "allow" not in record
        assert record["hiddenReplies"] == ["at://r1"]

    def test_set_threadgate_rule_change_keeps_hidden_replies(self):
        existing = {
            "cid": "old",
            "value": {
                "post": self.POST,
                "allow": [],
                "hiddenReplies": ["at://r1"],
                "createdAt": "2024-01-01T00:00:00Z",
            },
        }
        _, calls = _run(
            "bluesky.set_threadgate",
            {"post_uri": self.POST, "allow": ["follower"]},
            existing,
            {"uri": "at://tg", "cid": "c"},
        )
        record = calls[1].kwargs["json"]["record"]
        assert record["allow"] == [{"$type": "app.bsky.feed.threadgate#followerRule"}]
        assert record["hiddenReplies"] == ["at://r1"]

    def test_set_threadgate_hide_keeps_existing_rules(self):
        rules = [{"$type": "app.bsky.feed.threadgate#mentionRule"}]
        _, calls = _run(
            "bluesky.set_threadgate",
            {"post_uri": self.POST, "hidden_replies": []},
            {"value": {"post": self.POST, "allow": rules, "hiddenReplies": ["x"]}},
            {"uri": "at://tg", "cid": "c"},
        )
        record = calls[1].kwargs["json"]["record"]
        assert record["allow"] == rules
        assert "hiddenReplies" not in record

    def test_set_threadgate_everyone_omits_allow(self):
        _, calls = _run(
            "bluesky.set_threadgate",
            {"post_uri": self.POST, "everyone": True, "allow": ["mention"]},
            {"value": {}},
            {"uri": "u", "cid": "c"},
        )
        assert "allow" not in calls[1].kwargs["json"]["record"]

    def test_set_threadgate_rejects_foreign_post(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.set_threadgate",
                {"post_uri": "at://did:plc:x/app.bsky.feed.post/p"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_threadgate_rejects_unknown_rule(self):
        adapter = _adapter_with(fake_session([]))
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.set_threadgate",
                {"post_uri": self.POST, "allow": ["everyone"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_postgate(self):
        _, calls = _run(
            "bluesky.set_postgate",
            {
                "post_uri": self.POST,
                "disable_quotes": True,
                "detached_quote_uris": ["at://q"],
            },
            {"value": {}},
            {"uri": "at://pg", "cid": "c"},
        )
        put = calls[1].kwargs["json"]
        assert put["collection"] == "app.bsky.feed.postgate"
        assert put["rkey"] == "p1"
        assert put["record"]["embeddingRules"] == [
            {"$type": "app.bsky.feed.postgate#disableRule"}
        ]
        assert put["record"]["detachedEmbeddingUris"] == ["at://q"]

    def test_set_postgate_detach_keeps_disable_rule(self):
        rule = [{"$type": "app.bsky.feed.postgate#disableRule"}]
        _, calls = _run(
            "bluesky.set_postgate",
            {"post_uri": self.POST, "detached_quote_uris": ["at://q1", "at://q2"]},
            {"value": {"post": self.POST, "embeddingRules": rule}},
            {"uri": "at://pg", "cid": "c"},
        )
        record = calls[1].kwargs["json"]["record"]
        assert record["embeddingRules"] == rule
        assert record["detachedEmbeddingUris"] == ["at://q1", "at://q2"]

    def test_set_postgate_toggle_quotes_keeps_detached(self):
        existing = {
            "value": {
                "post": self.POST,
                "embeddingRules": [{"$type": "app.bsky.feed.postgate#disableRule"}],
                "detachedEmbeddingUris": ["at://q1"],
            }
        }
        _, calls = _run(
            "bluesky.set_postgate",
            {"post_uri": self.POST, "disable_quotes": False},
            existing,
            {"uri": "at://pg", "cid": "c"},
        )
        record = calls[1].kwargs["json"]["record"]
        assert "embeddingRules" not in record
        assert record["detachedEmbeddingUris"] == ["at://q1"]

    @pytest.mark.parametrize(
        "capability,collection",
        [
            ("bluesky.delete_threadgate", "app.bsky.feed.threadgate"),
            ("bluesky.delete_postgate", "app.bsky.feed.postgate"),
        ],
    )
    def test_delete_gates(self, capability, collection):
        result, calls = _run(capability, {"post_uri": self.POST}, {})
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.deleteRecord")
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": collection,
            "rkey": "p1",
        }
        assert result == {"ok": True, "post_uri": self.POST}


def _expect_bad_request(capability, params):
    adapter = _adapter_with(fake_session([]))
    _seed_session(adapter)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, params, CREDS)
    assert exc.value.code == BAD_REQUEST
    return exc.value


class TestActorStatusAndLinks:
    def test_set_status_with_link(self):
        result, calls = _run(
            "bluesky.set_status",
            {
                "durationMinutes": 90,
                "link_url": "https://stream.example/live",
                "link_title": "Live",
            },
            {"uri": f"at://{DID}/app.bsky.actor.status/self", "cid": "c"},
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/com.atproto.repo.putRecord"
        put = calls[0].kwargs["json"]
        assert put["collection"] == "app.bsky.actor.status"
        assert put["rkey"] == "self"
        assert "swapRecord" not in put
        record = put["record"]
        assert record["status"] == "app.bsky.actor.status#live"
        assert record["durationMinutes"] == 90
        assert record["embed"] == {
            "$type": "app.bsky.embed.external",
            "external": {
                "uri": "https://stream.example/live",
                "title": "Live",
                "description": "",
            },
        }
        assert record["createdAt"].startswith("2025-05-29T12:00:00")
        assert result == {"uri": f"at://{DID}/app.bsky.actor.status/self", "cid": "c"}

    def test_set_status_rejects_plain_http_link(self):
        _expect_bad_request("bluesky.set_status", {"link_url": "http://x.example"})

    def test_clear_status(self):
        result, calls = _run("bluesky.clear_status", {}, {})
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.deleteRecord")
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.actor.status",
            "rkey": "self",
        }
        assert result == {"ok": True}

    def test_set_content_visibility(self):
        result, calls = _run(
            "bluesky.set_content_visibility",
            {"hideFromAlgorithmicRecommendations": True},
            {"uri": "at://cv", "cid": "c"},
        )
        put = calls[0].kwargs["json"]
        assert put["collection"] == "app.bsky.actor.contentVisibilityDeclaration"
        assert put["rkey"] == "self"
        assert put["record"] == {
            "$type": "app.bsky.actor.contentVisibilityDeclaration",
            "hideFromAlgorithmicRecommendations": True,
        }
        assert result == {"uri": "at://cv", "cid": "c"}

    def test_create_profile_link_appends_to_profile(self):
        old = {"uri": f"at://{DID}/app.bsky.actor.link/a", "cid": "ca"}
        profile = {
            "uri": f"at://{DID}/app.bsky.actor.profile/self",
            "cid": "p-old",
            "value": {
                "$type": "app.bsky.actor.profile",
                "displayName": "A",
                "links": [old],
            },
        }
        link = {"uri": f"at://{DID}/app.bsky.actor.link/b", "cid": "cb"}
        result, calls = _run(
            "bluesky.create_profile_link",
            {"url": "https://alice.example", "title": "Site"},
            profile,
            link,
            {"uri": profile["uri"], "cid": "p-new"},
        )
        assert calls[0].kwargs["params"]["collection"] == "app.bsky.actor.profile"
        create = calls[1].kwargs["json"]
        assert calls[1].args[1].endswith("/xrpc/com.atproto.repo.createRecord")
        assert create["collection"] == "app.bsky.actor.link"
        assert create["record"]["url"] == "https://alice.example"
        assert create["record"]["title"] == "Site"
        put = calls[2].kwargs["json"]
        assert put["swapRecord"] == "p-old"
        assert put["record"]["links"] == [old, link]
        assert put["record"]["displayName"] == "A"
        assert result == link

    def test_create_profile_link_without_profile_update(self):
        result, calls = _run(
            "bluesky.create_profile_link",
            {"url": "https://alice.example", "show_on_profile": False},
            {"uri": "at://l", "cid": "c"},
        )
        assert len(calls) == 1
        assert calls[0].kwargs["json"]["collection"] == "app.bsky.actor.link"
        assert result == {"uri": "at://l", "cid": "c"}

    def test_create_profile_link_rejects_full_profile(self):
        profile = {
            "cid": "p",
            "value": {
                "links": [{"uri": f"at://x/l/{i}", "cid": "c"} for i in range(10)]
            },
        }
        session = fake_session([FakeResponse(200, json_body=profile)])
        adapter = _adapter_with(session)
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.create_profile_link", {"url": "https://a.example"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1

    def test_delete_profile_link_removes_from_profile(self):
        uri = f"at://{DID}/app.bsky.actor.link/b"
        profile = {
            "cid": "p-old",
            "value": {
                "$type": "app.bsky.actor.profile",
                "links": [{"uri": uri, "cid": "cb"}],
            },
        }
        result, calls = _run(
            "bluesky.delete_profile_link",
            {"link_uri": uri},
            profile,
            {"uri": "at://p", "cid": "p-new"},
            {},
        )
        put = calls[1].kwargs["json"]
        assert calls[1].args[1].endswith("/xrpc/com.atproto.repo.putRecord")
        assert "links" not in put["record"]
        assert calls[2].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.actor.link",
            "rkey": "b",
        }
        assert result == {"ok": True, "link_uri": uri}

    def test_delete_profile_link_rejects_foreign_link(self):
        _expect_bad_request(
            "bluesky.delete_profile_link",
            {"link_uri": "at://did:plc:other/app.bsky.actor.link/b"},
        )


class TestFeedInteractionsAndSearchV2:
    def test_send_interactions_with_proxy(self):
        result, calls = _run(
            "bluesky.send_interactions",
            {
                "feed": "at://did:plc:fg/app.bsky.feed.generator/f",
                "feed_service_did": "did:web:feed.example",
                "interactions": [
                    {"item": "at://p1", "event": "requestLess", "feedContext": "ctx"},
                    {"item": "at://p2", "event": "interactionSeen"},
                ],
            },
            {"view": {"did": "did:web:feed.example"}},
            {},
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/app.bsky.feed.getFeedGenerator"
        assert calls[0].kwargs["params"] == {
            "feed": "at://did:plc:fg/app.bsky.feed.generator/f"
        }
        assert calls[1].args[0] == "POST"
        assert calls[1].args[1] == f"{PDS_BASE}/xrpc/app.bsky.feed.sendInteractions"
        assert calls[1].kwargs["headers"]["atproto-proxy"] == (
            "did:web:feed.example#bsky_fg"
        )
        assert calls[1].kwargs["json"] == {
            "feed": "at://did:plc:fg/app.bsky.feed.generator/f",
            "interactions": [
                {
                    "item": "at://p1",
                    "event": "app.bsky.feed.defs#requestLess",
                    "feedContext": "ctx",
                },
                {"item": "at://p2", "event": "app.bsky.feed.defs#interactionSeen"},
            ],
        }
        assert result == {"ok": True, "sent": 2}

    def test_send_interactions_without_proxy(self):
        _, calls = _run(
            "bluesky.send_interactions",
            {"interactions": [{"item": "at://p", "event": "interactionLike"}]},
            {},
        )
        assert "atproto-proxy" not in calls[0].kwargs["headers"]

    def test_send_interactions_rejects_unknown_event(self):
        _expect_bad_request(
            "bluesky.send_interactions",
            {"interactions": [{"item": "at://p", "event": "boost"}]},
        )

    def test_send_interactions_rejects_bad_service_did(self):
        _expect_bad_request(
            "bluesky.send_interactions",
            {
                "feed_service_did": "https://evil.example",
                "interactions": [{"item": "at://p", "event": "interactionLike"}],
            },
        )

    def test_send_interactions_rejects_service_did_not_matching_feed(self):
        session = fake_session(
            [FakeResponse(200, json_body={"view": {"did": "did:web:feed.example"}})]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bluesky.send_interactions",
                {
                    "feed": "at://did:plc:fg/app.bsky.feed.generator/f",
                    "feed_service_did": "did:web:evil.example",
                    "interactions": [{"item": "at://p", "event": "interactionLike"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1

    def test_send_interactions_service_did_requires_feed(self):
        _expect_bad_request(
            "bluesky.send_interactions",
            {
                "feed_service_did": "did:web:feed.example",
                "interactions": [{"item": "at://p", "event": "interactionLike"}],
            },
        )

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "bluesky.send_interactions",
                {
                    "feed": "at://did:plc:fg/app.bsky.feed.generator/f",
                    "feed_service_did": "did:web:feed.example\n",
                    "interactions": [{"item": "at://p", "event": "interactionLike"}],
                },
            ),
            ("bluesky.list_blobs", {"did": "did:plc:abc\n"}),
        ],
    )
    def test_did_with_trailing_newline_is_rejected(self, capability, params):
        _expect_bad_request(capability, params)

    def test_search_posts_v2(self):
        result, calls = _run(
            "bluesky.search_posts_v2",
            {
                "query": "rust",
                "sort": "top",
                "authors": ["alice.bsky.social", DID],
                "hashtags": ["dev"],
                "hasMedia": True,
                "excludeReplies": False,
                "limit": 10,
            },
            {"posts": [SAMPLE_POST_RECORD], "cursor": "n", "hitsTotal": 7},
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/app.bsky.feed.searchPostsV2"
        assert calls[0].kwargs["params"] == [
            ("limit", 10),
            ("query", "rust"),
            ("sort", "top"),
            ("authors", "alice.bsky.social"),
            ("authors", DID),
            ("hashtags", "dev"),
            ("hasMedia", "true"),
            ("excludeReplies", "false"),
        ]
        assert result == {
            "posts": [SAMPLE_POST_RECORD],
            "cursor": "n",
            "hitsTotal": 7,
            "detectedQueryLanguages": [],
        }

    def test_search_posts_v2_filter_only(self):
        _, calls = _run(
            "bluesky.search_posts_v2", {"domains": ["example.com"]}, {"posts": []}
        )
        assert ("domains", "example.com") in calls[0].kwargs["params"]

    def test_search_posts_v2_needs_query_or_filter(self):
        _expect_bad_request("bluesky.search_posts_v2", {"sort": "recent"})


class TestDrafts:
    def test_list_drafts(self):
        result, calls = _run(
            "bluesky.list_drafts",
            {"limit": 5, "cursor": "c"},
            {"drafts": [{"id": "d1"}], "cursor": "c2"},
        )
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/app.bsky.draft.getDrafts"
        assert calls[0].kwargs["params"] == {"limit": 5, "cursor": "c"}
        assert result == {"drafts": [{"id": "d1"}], "cursor": "c2"}

    def test_create_draft(self):
        result, calls = _run(
            "bluesky.create_draft",
            {
                "posts": [
                    {"text": "one", "link_url": "https://a.example"},
                    {
                        "text": "two",
                        "quote_uri": "at://did:plc:x/app.bsky.feed.post/q",
                        "quote_cid": "qc",
                    },
                ],
                "langs": ["en"],
                "deviceName": "agent",
                "reply_rules": ["following"],
                "disable_quotes": True,
            },
            {"id": "3k"},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.draft.createDraft")
        assert calls[0].kwargs["json"] == {
            "draft": {
                "posts": [
                    {"text": "one", "embedExternals": [{"uri": "https://a.example"}]},
                    {
                        "text": "two",
                        "embedRecords": [
                            {
                                "record": {
                                    "uri": "at://did:plc:x/app.bsky.feed.post/q",
                                    "cid": "qc",
                                }
                            }
                        ],
                    },
                ],
                "langs": ["en"],
                "deviceName": "agent",
                "threadgateAllow": [
                    {"$type": "app.bsky.feed.threadgate#followingRule"}
                ],
                "postgateEmbeddingRules": [
                    {"$type": "app.bsky.feed.postgate#disableRule"}
                ],
            }
        }
        assert result == {"id": "3k"}

    def test_create_draft_requires_posts(self):
        _expect_bad_request("bluesky.create_draft", {"posts": []})

    def test_update_draft(self):
        result, calls = _run(
            "bluesky.update_draft", {"id": "3k", "posts": [{"text": "x"}]}, {}
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.draft.updateDraft")
        assert calls[0].kwargs["json"] == {
            "draft": {"id": "3k", "draft": {"posts": [{"text": "x"}]}}
        }
        assert result == {"ok": True, "id": "3k"}

    def test_delete_draft(self):
        result, calls = _run("bluesky.delete_draft", {"id": "3k"}, {})
        assert calls[0].args[1].endswith("/xrpc/app.bsky.draft.deleteDraft")
        assert calls[0].kwargs["json"] == {"id": "3k"}
        assert result == {"ok": True, "id": "3k"}


class TestStarterPackWrites:
    LIST = f"at://{DID}/app.bsky.graph.list/l1"
    PACK = f"at://{DID}/app.bsky.graph.starterpack/s1"

    def test_create_starter_pack(self):
        result, calls = _run(
            "bluesky.create_starter_pack",
            {
                "name": "Rustaceans",
                "description": "d",
                "list": self.LIST,
                "feeds": ["at://did:plc:f/app.bsky.feed.generator/a"],
            },
            {"uri": self.PACK, "cid": "c"},
        )
        create = calls[0].kwargs["json"]
        assert calls[0].args[1].endswith("/xrpc/com.atproto.repo.createRecord")
        assert create["collection"] == "app.bsky.graph.starterpack"
        assert create["record"]["name"] == "Rustaceans"
        assert create["record"]["list"] == self.LIST
        assert create["record"]["feeds"] == [
            {"uri": "at://did:plc:f/app.bsky.feed.generator/a"}
        ]
        assert result == {"uri": self.PACK, "cid": "c"}

    def test_create_starter_pack_rejects_foreign_list(self):
        _expect_bad_request(
            "bluesky.create_starter_pack",
            {"name": "x", "list": "at://did:plc:other/app.bsky.graph.list/l"},
        )

    def test_update_starter_pack(self):
        existing = {
            "uri": self.PACK,
            "cid": "old",
            "value": {
                "$type": "app.bsky.graph.starterpack",
                "name": "Old",
                "list": self.LIST,
                "feeds": [{"uri": "at://f"}],
                "createdAt": "2025-01-01T00:00:00Z",
            },
        }
        result, calls = _run(
            "bluesky.update_starter_pack",
            {"starter_pack": self.PACK, "name": "New", "feeds": []},
            existing,
            {"uri": self.PACK, "cid": "new"},
        )
        assert calls[0].kwargs["params"]["rkey"] == "s1"
        put = calls[1].kwargs["json"]
        assert put["swapRecord"] == "old"
        assert put["record"] == {
            "$type": "app.bsky.graph.starterpack",
            "name": "New",
            "list": self.LIST,
            "createdAt": "2025-01-01T00:00:00Z",
        }
        assert result == {"uri": self.PACK, "cid": "new"}

    def test_delete_starter_pack(self):
        result, calls = _run(
            "bluesky.delete_starter_pack", {"starter_pack": self.PACK}, {}
        )
        assert calls[0].kwargs["json"] == {
            "repo": DID,
            "collection": "app.bsky.graph.starterpack",
            "rkey": "s1",
        }
        assert result == {"ok": True, "starter_pack": self.PACK}

    def test_list_starter_packs_with_membership(self):
        result, calls = _run(
            "bluesky.list_starter_packs_with_membership",
            {"actor": "bob.bsky.social"},
            {"starterPacksWithMembership": [{"starterPack": {}}], "cursor": "c"},
        )
        assert (
            calls[0]
            .args[1]
            .endswith("/xrpc/app.bsky.graph.getStarterPacksWithMembership")
        )
        assert calls[0].kwargs["params"] == {"actor": "bob.bsky.social", "limit": 50}
        assert result["starterPacksWithMembership"] == [{"starterPack": {}}]

    def test_search_starter_packs_v2(self):
        result, calls = _run(
            "bluesky.search_starter_packs_v2",
            {"q": "rust"},
            {"starterPacks": [], "hitsTotal": 3},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.graph.searchStarterPacksV2")
        assert calls[0].kwargs["params"] == {"q": "rust", "limit": 25}
        assert result == {"starterPacks": [], "cursor": None, "hitsTotal": 3}

    def test_opt_out_of_list(self):
        foreign = "at://did:plc:other/app.bsky.graph.list/r"
        result, calls = _run(
            "bluesky.opt_out_of_list", {"list": foreign}, {"uri": "at://o", "cid": "c"}
        )
        create = calls[0].kwargs["json"]
        assert create["collection"] == "app.bsky.graph.referencelistoptout"
        assert create["record"]["subject"] == foreign
        assert result == {"uri": "at://o", "cid": "c"}

    def test_undo_list_opt_out(self):
        uri = f"at://{DID}/app.bsky.graph.referencelistoptout/o1"
        result, calls = _run("bluesky.undo_list_opt_out", {"optout_uri": uri}, {})
        assert calls[0].kwargs["json"]["collection"] == (
            "app.bsky.graph.referencelistoptout"
        )
        assert result == {"ok": True, "optout_uri": uri}

    def test_set_activity_subscription_policy(self):
        result, calls = _run(
            "bluesky.set_activity_subscription_policy",
            {"allowSubscriptions": "mutuals"},
            {"uri": "at://d", "cid": "c"},
        )
        put = calls[0].kwargs["json"]
        assert put["collection"] == "app.bsky.notification.declaration"
        assert put["rkey"] == "self"
        assert put["record"]["allowSubscriptions"] == "mutuals"
        assert result == {"uri": "at://d", "cid": "c"}

    def test_set_activity_subscription_policy_rejects_unknown(self):
        _expect_bad_request(
            "bluesky.set_activity_subscription_policy", {"allowSubscriptions": "x"}
        )


class TestChatSettingsAndGroups:
    def test_list_convo_members(self):
        result, calls = _run(
            "bluesky.list_convo_members",
            {"convoId": "c1", "limit": 20},
            {"members": [{"did": DID}], "cursor": "n"},
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.getConvoMembers"
        assert calls[0].kwargs["params"] == {"convoId": "c1", "limit": 20}
        assert result == {"members": [{"did": DID}], "cursor": "n"}

    @pytest.mark.parametrize(
        "capability,method",
        [("bluesky.lock_convo", "lockConvo"), ("bluesky.unlock_convo", "unlockConvo")],
    )
    def test_lock_and_unlock(self, capability, method):
        result, calls = _run(capability, {"convoId": "c1"}, {"convo": {"id": "c1"}})
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.convo.{method}"
        assert calls[0].kwargs["json"] == {"convoId": "c1"}
        assert result == {"convo": {"id": "c1"}}

    def test_get_chat_status(self):
        result, calls = _run(
            "bluesky.get_chat_status",
            {},
            {"chatDisabled": False, "canCreateGroups": True, "groupMemberLimit": 50},
        )
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.actor.getStatus"
        assert result == {
            "chatDisabled": False,
            "canCreateGroups": True,
            "groupMemberLimit": 50,
        }

    def test_set_chat_declaration(self):
        result, calls = _run(
            "bluesky.set_chat_declaration",
            {"allowIncoming": "following", "allowGroupInvites": "none"},
            {"uri": "at://cd", "cid": "c"},
        )
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/com.atproto.repo.putRecord"
        put = calls[0].kwargs["json"]
        assert put["collection"] == "chat.bsky.actor.declaration"
        assert put["rkey"] == "self"
        assert put["record"] == {
            "$type": "chat.bsky.actor.declaration",
            "allowIncoming": "following",
            "allowGroupInvites": "none",
        }
        assert result == {"uri": "at://cd", "cid": "c"}

    def test_set_chat_declaration_requires_allow_incoming(self):
        _expect_bad_request(
            "bluesky.set_chat_declaration", {"allowGroupInvites": "all"}
        )

    def test_get_chat_notification_preferences(self):
        prefs = {"chat": {"include": "all", "push": True}}
        result, calls = _run(
            "bluesky.get_chat_notification_preferences", {}, {"preferences": prefs}
        )
        assert calls[0].args[1] == (
            f"{CHAT_BASE}/xrpc/chat.bsky.notification.getPreferences"
        )
        assert result == {"preferences": prefs}

    def test_put_chat_notification_preferences(self):
        result, calls = _run(
            "bluesky.put_chat_notification_preferences",
            {"chatRequest": {"include": "follows", "push": False}},
            {"preferences": {"chatRequest": {"include": "follows", "push": False}}},
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1] == (
            f"{CHAT_BASE}/xrpc/chat.bsky.notification.putPreferences"
        )
        assert calls[0].kwargs["json"] == {
            "chatRequest": {"include": "follows", "push": False}
        }
        assert result["preferences"]["chatRequest"]["include"] == "follows"

    def test_put_chat_notification_preferences_rejects_empty(self):
        _expect_bad_request("bluesky.put_chat_notification_preferences", {})

    def test_create_group_chat_resolves_handles(self):
        result, calls = _run(
            "bluesky.create_group_chat",
            {"name": "Team", "members": ["bob.bsky.social", "did:plc:carol"]},
            {"did": "did:plc:bob"},
            {"convo": {"id": "g1", "kind": "group"}},
        )
        assert calls[0].args[1].endswith("/xrpc/app.bsky.actor.getProfile")
        assert calls[1].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.group.createGroup"
        assert calls[1].kwargs["json"] == {
            "name": "Team",
            "members": ["did:plc:bob", "did:plc:carol"],
        }
        assert result == {"convo": {"id": "g1", "kind": "group"}}

    def test_create_group_chat_rejects_long_name(self):
        _expect_bad_request(
            "bluesky.create_group_chat", {"name": "x" * 51, "members": [DID]}
        )

    def test_edit_group_chat(self):
        result, calls = _run(
            "bluesky.edit_group_chat", {"convoId": "g1", "name": "New"}, {"convo": {}}
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.editGroup")
        assert calls[0].kwargs["json"] == {"convoId": "g1", "name": "New"}
        assert result == {"convo": {}}

    def test_add_group_members(self):
        result, calls = _run(
            "bluesky.add_group_members",
            {"convoId": "g1", "members": ["did:plc:dave"]},
            {"convo": {"id": "g1"}, "addedMembers": [{"did": "did:plc:dave"}]},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.addMembers")
        assert calls[0].kwargs["json"] == {"convoId": "g1", "members": ["did:plc:dave"]}
        assert result["addedMembers"] == [{"did": "did:plc:dave"}]

    def test_remove_group_members(self):
        _, calls = _run(
            "bluesky.remove_group_members",
            {"convoId": "g1", "members": ["did:plc:dave"]},
            {"convo": {}},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.removeMembers")
        assert calls[0].kwargs["json"]["members"] == ["did:plc:dave"]

    def test_create_group_join_link_defaults_rule(self):
        result, calls = _run(
            "bluesky.create_group_join_link",
            {"convoId": "g1", "requireApproval": True},
            {"joinLink": {"code": "abc"}},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.createJoinLink")
        assert calls[0].kwargs["json"] == {
            "convoId": "g1",
            "joinRule": "anyone",
            "requireApproval": True,
        }
        assert result == {"joinLink": {"code": "abc"}}

    def test_edit_group_join_link(self):
        _, calls = _run(
            "bluesky.edit_group_join_link",
            {"convoId": "g1", "joinRule": "followedByOwner"},
            {"joinLink": {}},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.editJoinLink")
        assert calls[0].kwargs["json"] == {
            "convoId": "g1",
            "joinRule": "followedByOwner",
        }

    def test_edit_group_join_link_rejects_unknown_rule(self):
        _expect_bad_request(
            "bluesky.edit_group_join_link", {"convoId": "g1", "joinRule": "friends"}
        )

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("bluesky.enable_group_join_link", "enableJoinLink"),
            ("bluesky.disable_group_join_link", "disableJoinLink"),
        ],
    )
    def test_toggle_join_link(self, capability, method):
        result, calls = _run(capability, {"convoId": "g1"}, {"joinLink": {"code": "x"}})
        assert calls[0].args[1] == f"{CHAT_BASE}/xrpc/chat.bsky.group.{method}"
        assert calls[0].kwargs["json"] == {"convoId": "g1"}
        assert result == {"joinLink": {"code": "x"}}

    def test_get_join_link_previews(self):
        result, calls = _run(
            "bluesky.get_join_link_previews",
            {"codes": ["a", "b"]},
            {"joinLinkPreviews": [{"code": "a"}, {"code": "b"}]},
        )
        assert calls[0].args[0] == "GET"
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.getJoinLinkPreviews")
        assert calls[0].kwargs["params"] == [("codes", "a"), ("codes", "b")]
        assert len(result["joinLinkPreviews"]) == 2

    def test_list_join_requests(self):
        result, calls = _run(
            "bluesky.list_join_requests",
            {"convoId": "g1"},
            {"requests": [{"convoId": "g1"}], "cursor": None},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.listJoinRequests")
        assert calls[0].kwargs["params"] == {"convoId": "g1", "limit": 50}
        assert result == {"requests": [{"convoId": "g1"}], "cursor": None}

    def test_approve_join_request(self):
        result, calls = _run(
            "bluesky.approve_join_request",
            {"convoId": "g1", "member": "did:plc:erin"},
            {"convo": {"id": "g1"}},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.approveJoinRequest")
        assert calls[0].kwargs["json"] == {"convoId": "g1", "member": "did:plc:erin"}
        assert result == {"convo": {"id": "g1"}}

    def test_reject_join_request(self):
        result, calls = _run(
            "bluesky.reject_join_request",
            {"convoId": "g1", "member": "did:plc:erin"},
            {},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.rejectJoinRequest")
        assert result == {"ok": True, "convoId": "g1", "member": "did:plc:erin"}

    def test_request_join_group(self):
        result, calls = _run(
            "bluesky.request_join_group", {"code": "abc"}, {"status": "pending"}
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.requestJoin")
        assert calls[0].kwargs["json"] == {"code": "abc"}
        assert result == {"status": "pending", "convo": None}

    def test_withdraw_join_request(self):
        result, calls = _run("bluesky.withdraw_join_request", {"convoId": "g1"}, {})
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.withdrawJoinRequest")
        assert result == {"ok": True, "convoId": "g1"}

    def test_mark_join_requests_read(self):
        result, calls = _run("bluesky.mark_join_requests_read", {"convoId": "g1"}, {})
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.updateJoinRequestsRead")
        assert calls[0].kwargs["json"] == {"convoId": "g1"}
        assert result == {"ok": True, "convoId": "g1"}

    def test_list_mutual_groups(self):
        result, calls = _run(
            "bluesky.list_mutual_groups",
            {"actor": "did:plc:bob", "cursor": "c"},
            {"convos": [{"id": "g1"}], "cursor": "n"},
        )
        assert calls[0].args[1].endswith("/xrpc/chat.bsky.group.listMutualGroups")
        assert calls[0].kwargs["params"] == {
            "subject": "did:plc:bob",
            "limit": 50,
            "cursor": "c",
        }
        assert result == {"convos": [{"id": "g1"}], "cursor": "n"}


class TestRepoSync:
    def test_list_missing_blobs(self):
        result, calls = _run(
            "bluesky.list_missing_blobs",
            {"limit": 5000},
            {"blobs": [{"cid": "b", "recordUri": "at://r"}], "cursor": None},
        )
        assert calls[0].args[1] == f"{PDS_BASE}/xrpc/com.atproto.repo.listMissingBlobs"
        assert calls[0].kwargs["params"] == {"limit": 1000}
        assert result["blobs"] == [{"cid": "b", "recordUri": "at://r"}]

    def test_list_blobs_defaults_to_self(self):
        result, calls = _run(
            "bluesky.list_blobs", {"since": "3k"}, {"cids": ["b1"], "cursor": "n"}
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.sync.listBlobs")
        assert calls[0].kwargs["params"] == {"did": DID, "limit": 500, "since": "3k"}
        assert result == {"cids": ["b1"], "cursor": "n"}

    def test_list_blobs_rejects_bad_did(self):
        _expect_bad_request("bluesky.list_blobs", {"did": "alice.bsky.social"})

    def test_get_latest_commit(self):
        result, calls = _run(
            "bluesky.get_latest_commit",
            {"did": "did:plc:other"},
            {"cid": "bafy", "rev": "3k"},
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.sync.getLatestCommit")
        assert calls[0].kwargs["params"] == {"did": "did:plc:other"}
        assert result == {"cid": "bafy", "rev": "3k"}

    def test_get_repo_status(self):
        result, calls = _run(
            "bluesky.get_repo_status", {}, {"did": DID, "active": True, "rev": "3k"}
        )
        assert calls[0].args[1].endswith("/xrpc/com.atproto.sync.getRepoStatus")
        assert calls[0].kwargs["params"] == {"did": DID}
        assert result == {"did": DID, "active": True, "status": None, "rev": "3k"}

    def test_check_account_status(self):
        body = {"activated": True, "validDid": True, "repoBlocks": 10}
        result, calls = _run("bluesky.check_account_status", {}, body)
        assert calls[0].args[1].endswith("/xrpc/com.atproto.server.checkAccountStatus")
        assert result == body

    def test_refresh_identity(self):
        result, calls = _run(
            "bluesky.refresh_identity",
            {},
            {"did": DID, "handle": "alice.bsky.social", "didDoc": {"id": DID}},
        )
        assert calls[0].args[0] == "POST"
        assert calls[0].args[1].endswith("/xrpc/com.atproto.identity.refreshIdentity")
        assert calls[0].kwargs["json"] == {"identifier": DID}
        assert result == {
            "did": DID,
            "handle": "alice.bsky.social",
            "didDoc": {"id": DID},
        }


class TestVerify:
    def test_verify_logs_in_then_fetches_own_profile(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=CREATE_SESSION_BODY),
                FakeResponse(200, json_body={"did": DID, "handle": "alice"}),
            ]
        )
        adapter = _adapter_with(session)
        _seed_session(adapter)
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "bluesky.get_profile"
        calls = session.request.call_args_list
        assert [c.args[:2] for c in calls] == [
            ("POST", f"{PDS_BASE}/xrpc/com.atproto.server.createSession"),
            ("GET", f"{PDS_BASE}/xrpc/app.bsky.actor.getProfile"),
        ]
        assert calls[1].kwargs["params"] == {"actor": DID}

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": "AuthenticationRequired"})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "bluesky.get_profile" in by_id
        assert not by_id["bluesky.get_profile"].get("destructive")
