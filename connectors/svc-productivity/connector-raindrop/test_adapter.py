"""Tests for the Raindrop.io adapter."""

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

from adapter import API_BASE, RaindropAdapter


def _adapter_with(session) -> RaindropAdapter:
    adapter = RaindropAdapter(client_id="cid", client_secret="csec")
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "ACC", "token_type": "Bearer"}


# ---------- Auth / dispatch -------------------------------------------------


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.get_user", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bearer_header(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": True, "user": {"_id": 1}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("raindrop.get_user", {}, _credentials())
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Authorization"] == "Bearer ACC"


# ---------- Error mapping ---------------------------------------------------


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.get_user", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"result": False, "errorMessage": "x"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.get_raindrop", {"raindrop_id": 99}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.list_tags", {}, _credentials())
        assert exc.value.code == RATE_LIMITED

    def test_result_false_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": False,
                        "errorMessage": "Collection not found",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.get_collection",
                {"collection_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "Collection not found" in exc.value.message


# ---------- User ------------------------------------------------------------


class TestGetUser:
    def test_get_user_drops_credential_like_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "user": {
                            "_id": 7,
                            "email": "u@x",
                            "fullName": "U",
                            "apiKey": "SECRET",
                            "token": "tok",
                            "password": "pw",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.get_user", {}, _credentials())
        assert result["user"]["_id"] == 7
        assert result["user"]["email"] == "u@x"
        assert "apiKey" not in result["user"]
        assert "token" not in result["user"]
        assert "password" not in result["user"]


# ---------- Collections -----------------------------------------------------


class TestCollections:
    def test_list_collections_merges_root_and_nested(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": 1, "title": "Root"}],
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": 2, "title": "Child"}],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.list_collections", {}, _credentials())
        assert [i["_id"] for i in result["items"]] == [1, 2]

    def test_list_collections_skips_nested_when_flag_false(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": 1}],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.list_collections", {"include_nested": False}, _credentials()
        )
        assert result["items"] == [{"_id": 1}]
        assert session.request.call_count == 1

    def test_create_collection_sends_parent_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"result": True, "item": {"_id": 10, "title": "New"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.create_collection",
            {"title": "New", "parent_id": 5, "view": "grid"},
            _credentials(),
        )
        assert result["item"]["_id"] == 10
        body = session.request.call_args.kwargs["json"]
        assert body["title"] == "New"
        assert body["parent"] == {"$id": 5}
        assert body["view"] == "grid"

    def test_create_collection_rejects_bad_view(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.create_collection",
                {"title": "x", "view": "table"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_collection_requires_at_least_one_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.update_collection",
                {"collection_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_collection_ok(self):
        session = fake_session([FakeResponse(200, json_body={"result": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_collection",
            {"collection_id": 5},
            _credentials(),
        )
        assert result["ok"] is True


# ---------- Raindrops -------------------------------------------------------


class TestRaindrops:
    def test_list_raindrops_passes_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": 1}],
                        "count": 1,
                        "collectionId": 0,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.list_raindrops",
            {
                "collection_id": 0,
                "search": "#focus",
                "sort": "-created",
                "page": 1,
                "perpage": 25,
                "nested": True,
            },
            _credentials(),
        )
        assert result["count"] == 1
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["search"] == "#focus"
        assert kwargs["params"]["sort"] == "-created"
        assert kwargs["params"]["page"] == "1"
        assert kwargs["params"]["perpage"] == "25"
        assert kwargs["params"]["nested"] == "true"

    def test_list_raindrops_perpage_clamped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": True, "items": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.list_raindrops",
            {"collection_id": 0, "perpage": 999},
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["perpage"] == "50"

    def test_create_raindrop_sends_collection_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"result": True, "item": {"_id": 50, "link": "u"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.create_raindrop",
            {
                "link": "https://example.com",
                "collection_id": -1,
                "title": "T",
                "tags": ["a", "b"],
                "pleaseParse": True,
            },
            _credentials(),
        )
        assert result["item"]["_id"] == 50
        body = session.request.call_args.kwargs["json"]
        assert body["link"] == "https://example.com"
        assert body["collection"] == {"$id": -1}
        assert body["tags"] == ["a", "b"]
        assert body["pleaseParse"] == {}

    def test_create_raindrops_bulk_cap(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.create_raindrops_bulk",
                {"items": [{"link": "u"}] * 101},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_raindrop_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.update_raindrop",
                {"raindrop_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_raindrop_ok(self):
        session = fake_session([FakeResponse(200, json_body={"result": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_raindrop",
            {"raindrop_id": 7},
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args[0] == "DELETE"


# ---------- Search ----------------------------------------------------------


class TestSearch:
    def test_search_composes_terms(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": True, "items": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.search",
            {
                "query": "kafka",
                "tag": "focus",
                "domain": "ycombinator.com",
                "type": "article",
                "important": True,
            },
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        search = kwargs["params"]["search"]
        assert "kafka" in search
        assert "#focus" in search
        assert "domain:ycombinator.com" in search
        assert "type:article" in search
        assert "important:true" in search


# ---------- Tags ------------------------------------------------------------


class TestTags:
    def test_list_tags_root(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": "focus", "count": 5}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.list_tags", {}, _credentials())
        assert result["items"][0]["_id"] == "focus"
        assert session.request.call_args.args[1].endswith("/tags")

    def test_list_tags_scoped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": True, "items": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute("raindrop.list_tags", {"collection_id": 42}, _credentials())
        assert session.request.call_args.args[1].endswith("/tags/42")

    def test_rename_tag_body(self):
        session = fake_session([FakeResponse(200, json_body={"result": True})])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.rename_tag",
            {"old": "old", "new": "new"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"replace": "new", "tags": ["old"]}

    def test_delete_tag_ok(self):
        session = fake_session([FakeResponse(200, json_body={"result": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_tag",
            {"tags": ["x"]},
            _credentials(),
        )
        assert result["ok"] is True
        body = session.request.call_args.kwargs["json"]
        assert body == {"tags": ["x"]}


# ---------- Highlights ------------------------------------------------------


class TestHighlights:
    def test_list_highlights(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": True,
                        "items": [{"_id": "h1", "text": "t"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.list_highlights",
            {"page": 0, "perpage": 50},
            _credentials(),
        )
        assert result["items"][0]["_id"] == "h1"


def _ok(**body) -> FakeResponse:
    return FakeResponse(200, json_body={"result": True, **body})


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


# ---------- User (extended) -------------------------------------------------


class TestUserExtended:
    def test_get_public_user_escapes_name(self):
        session = fake_session([_ok(user={"_id": 3, "fullName": "A"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.get_public_user", {"name": "a/b c"}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/user/a%2Fb%20c"
        assert result["user"]["_id"] == 3

    @pytest.mark.parametrize("name", [".", "..", "..."])
    def test_get_public_user_rejects_dot_segments(self, name):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.get_public_user", {"name": name}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_update_user_maps_fields_and_scrubs(self):
        session = fake_session(
            [_ok(user={"_id": 1, "fullName": "New", "apiKey": "S", "password": "p"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.update_user",
            {
                "full_name": "New",
                "config": {"raindrops_view": "grid"},
                "groups": [{"title": "Home", "collections": [1, 2]}],
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/user"
        assert kwargs["json"] == {
            "fullName": "New",
            "config": {"raindrops_view": "grid"},
            "groups": [{"title": "Home", "collections": [1, 2]}],
        }
        assert result["user"] == {"_id": 1, "fullName": "New"}

    def test_update_user_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("raindrop.update_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_user_stats(self):
        session = fake_session(
            [_ok(items=[{"_id": -1, "count": 4}], meta={"duplicates": {"count": 2}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.get_user_stats", {}, _credentials())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/user/stats"
        assert result["items"][0]["count"] == 4
        assert result["meta"]["duplicates"]["count"] == 2

    def test_disconnect_social_account(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.disconnect_social_account",
            {"provider": "dropbox"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/user/connect/dropbox/revoke"
        assert result == {"ok": True, "provider": "dropbox"}

    def test_disconnect_social_account_rejects_unknown_provider(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.disconnect_social_account",
                {"provider": "../x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---------- Collections (extended) ------------------------------------------


class TestCollectionsExtended:
    def test_update_collection_sends_sort_and_cover(self):
        session = fake_session([_ok(item={"_id": 5})])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.update_collection",
            {"collection_id": 5, "sort": 3, "cover": ["https://x/c.png"]},
            _credentials(),
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"] == {"sort": 3, "cover": ["https://x/c.png"]}

    def test_delete_collections_bulk(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_collections_bulk", {"ids": [1, "2"]}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/collections"
        assert kwargs["json"] == {"ids": [1, 2]}
        assert result == {"ok": True, "ids": [1, 2]}

    def test_delete_collections_bulk_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.delete_collections_bulk", {"ids": []}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_sort_collections(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute("raindrop.sort_collections", {"sort": "-count"}, _credentials())
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/collections"
        assert kwargs["json"] == {"sort": "-count"}

    def test_sort_collections_rejects_bad_sort(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.sort_collections", {"sort": "created"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_expand_collections(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.expand_collections", {"expanded": False}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/collections"
        assert kwargs["json"] == {"expanded": False}
        assert result["expanded"] is False

    def test_expand_collections_requires_flag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("raindrop.expand_collections", {}, _credentials())

    def test_merge_collections(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.merge_collections", {"to": 9, "ids": [1, 2]}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/collections/merge"
        assert kwargs["json"] == {"to": 9, "ids": [1, 2]}

    def test_delete_empty_collections_returns_count(self):
        session = fake_session([_ok(count=3)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_empty_collections", {}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/collections/clean"
        assert result == {"ok": True, "count": 3}

    def test_empty_trash(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.empty_trash", {}, _credentials())
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/collection/-99"
        assert result == {"ok": True}

    def test_search_collection_covers_escapes_text(self):
        session = fake_session([_ok(items=[{"title": "t", "icons": []}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.search_collection_covers", {"text": "a/b"}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/collections/covers/a%2Fb"
        assert result["items"][0]["title"] == "t"

    @pytest.mark.parametrize("text", [".", ".."])
    def test_search_collection_covers_rejects_dot_segments(self, text):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.search_collection_covers", {"text": text}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_list_featured_covers_without_result_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"title": "Featured"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.list_featured_covers", {}, _credentials())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/collections/covers"
        assert result["items"] == [{"title": "Featured"}]


# ---------- Sharing ---------------------------------------------------------


class TestSharing:
    def test_share_collection(self):
        session = fake_session([_ok(emails=["a@x"])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.share_collection",
            {"collection_id": 4, "role": "viewer", "emails": ["a@x"]},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/collection/4/sharing"
        assert kwargs["json"] == {"role": "viewer", "emails": ["a@x"]}
        assert result == {"emails": ["a@x"]}

    def test_share_collection_caps_emails(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.share_collection",
                {"collection_id": 4, "role": "member", "emails": ["a@x"] * 11},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_share_collection_rejects_bad_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "raindrop.share_collection",
                {"collection_id": 4, "role": "owner", "emails": ["a@x"]},
                _credentials(),
            )

    def test_list_collaborators(self):
        session = fake_session([_ok(items=[{"_id": 8, "role": "member"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.list_collaborators", {"collection_id": 4}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/collection/4/sharing"
        assert result["items"][0]["_id"] == 8

    def test_unshare_collection(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.unshare_collection", {"collection_id": 4}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/collection/4/sharing"
        assert result["ok"] is True

    def test_update_collaborator(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.update_collaborator",
            {"collection_id": 4, "user_id": 8, "role": "member"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/collection/4/sharing/8"
        assert kwargs["json"] == {"role": "member"}

    def test_update_collaborator_rejects_non_integer_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.update_collaborator",
                {"collection_id": 4, "user_id": "8/../x", "role": "member"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "user_id" in exc.value.message

    def test_remove_collaborator(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.remove_collaborator",
            {"collection_id": 4, "user_id": 8},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/collection/4/sharing/8"

    def test_accept_collection_invite(self):
        session = fake_session([_ok(role="member")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.accept_collection_invite",
            {"collection_id": 4, "token": "tok"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/collection/4/join"
        assert kwargs["json"] == {"token": "tok"}
        assert result == {"ok": True, "role": "member"}

    def test_accept_collection_invite_bad_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "result": False,
                        "error": "CollaboratorsIncorrectToken",
                        "errorMessage": "Incorrect token",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.accept_collection_invite",
                {"collection_id": 4, "token": "bad"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "Incorrect token" in exc.value.message


# ---------- Raindrops (extended) --------------------------------------------


class TestRaindropsExtended:
    def test_create_raindrop_sends_reminder_order_created(self):
        session = fake_session([_ok(item={"_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.create_raindrop",
            {
                "link": "https://e.com",
                "order": 2,
                "created": "2026-01-01T00:00:00Z",
                "reminder_date": "2026-02-01T09:00:00Z",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["order"] == 2
        assert body["created"] == "2026-01-01T00:00:00Z"
        assert body["reminder"] == {"date": "2026-02-01T09:00:00Z"}

    def test_delete_raindrops_bulk_by_ids_and_search(self):
        session = fake_session([_ok(modified=2)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_raindrops_bulk",
            {"collection_id": -1, "ids": [1, 2], "search": "#old", "nested": True},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/raindrops/-1"
        assert kwargs["json"] == {"ids": [1, 2]}
        assert kwargs["params"] == {"search": "#old", "nested": "true"}
        assert result == {"modified": 2}

    def test_delete_raindrops_bulk_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.delete_raindrops_bulk",
                {"collection_id": -1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_raindrops_bulk(self):
        session = fake_session([_ok(modified=3)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.update_raindrops_bulk",
            {"collection_id": -1, "search": "#old", "tags": ["new"]},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/raindrops/-1"
        assert kwargs["json"] == {"search": "#old", "tags": ["new"]}
        assert result == {"modified": 3}

    @pytest.mark.parametrize(
        "capability, params",
        [
            ("raindrop.delete_raindrops_bulk", {"collection_id": 0, "ids": [1]}),
            ("raindrop.update_raindrops_bulk", {"collection_id": 0, "important": True}),
        ],
    )
    def test_bulk_rejects_all_bookmarks_collection(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_suggest_for_link(self):
        session = fake_session(
            [_ok(item={"collections": [{"$id": 3}], "tags": ["ai"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.suggest_for_link", {"link": "https://e.com"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/raindrop/suggest"
        assert kwargs["json"] == {"link": "https://e.com"}
        assert result == {"collections": [{"$id": 3}], "tags": ["ai"]}

    def test_suggest_for_raindrop(self):
        session = fake_session([_ok(item={"tags": ["x"]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.suggest_for_raindrop", {"raindrop_id": 12}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/raindrop/12/suggest"
        assert result == {"collections": [], "tags": ["x"]}

    def test_get_raindrop_cache_returns_location_without_following(self):
        session = fake_session(
            [FakeResponse(307, headers={"Location": "https://cache.example/c.html"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.get_raindrop_cache", {"raindrop_id": 12}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/raindrop/12/cache"
        assert kwargs["allow_redirects"] is False
        assert result == {"raindrop_id": 12, "url": "https://cache.example/c.html"}

    def test_get_raindrop_cache_missing_location(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.get_raindrop_cache", {"raindrop_id": 12}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_export_raindrops_csv(self):
        session = fake_session([FakeResponse(200, text="id,title\n1,A\n")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.export_raindrops",
            {"collection_id": 7, "format": "csv", "search": "#a", "sort": "title"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/raindrops/7/export.csv"
        assert kwargs["params"] == {"search": "#a", "sort": "title"}
        assert result == {"format": "csv", "content": "id,title\n1,A\n"}

    def test_export_raindrops_passes_manual_sort(self):
        session = fake_session([FakeResponse(200, text="<html></html>")])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.export_raindrops",
            {"format": "html", "sort": "-sort"},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/raindrops/0/export.html"
        assert kwargs["params"] == {"sort": "-sort"}

    def test_export_raindrops_rejects_undocumented_sort(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.export_raindrops",
                {"format": "csv", "sort": "last_update"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_export_raindrops_rejects_zip(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.export_raindrops", {"format": "zip"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# ---------- Tags and filters (extended) -------------------------------------


class TestTagsExtended:
    def test_rename_tag_scoped_to_collection(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.rename_tag",
            {"old": "a", "new": "b", "collection_id": 3},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/tags/3"

    def test_delete_tag_scoped_to_collection(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.delete_tag", {"tags": ["a"], "collection_id": 3}, _credentials()
        )
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/tags/3"

    def test_merge_tags(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.merge_tags",
            {"tags": ["js", "javascript"], "replace": "JavaScript"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/tags"
        assert kwargs["json"] == {
            "replace": "JavaScript",
            "tags": ["js", "javascript"],
        }
        assert result == {"ok": True}

    def test_get_filters(self):
        session = fake_session(
            [_ok(broken={"count": 1}, tags=[{"_id": "a", "count": 2}], types=[])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.get_filters",
            {"collection_id": 5, "tags_sort": "_id", "search": "type:article"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/filters/5"
        assert kwargs["params"] == {"tagsSort": "_id", "search": "type:article"}
        assert "result" not in result
        assert result["broken"] == {"count": 1}

    def test_get_filters_defaults_to_all(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute("raindrop.get_filters", {}, _credentials())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/filters/0"


# ---------- Highlights (extended) -------------------------------------------


class TestHighlightsExtended:
    def test_list_highlights_in_collection(self):
        session = fake_session([_ok(items=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.list_highlights", {"collection_id": 6}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/highlights/6"

    def test_list_raindrop_highlights(self):
        session = fake_session(
            [_ok(item={"_id": 12, "highlights": [{"_id": "h1", "text": "t"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.list_raindrop_highlights", {"raindrop_id": 12}, _credentials()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/raindrop/12"
        assert result == {"raindrop_id": 12, "items": [{"_id": "h1", "text": "t"}]}

    def test_add_highlight(self):
        session = fake_session([_ok(item={"highlights": [{"_id": "h1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.add_highlight",
            {"raindrop_id": 12, "text": "quote", "color": "red", "note": "n"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/raindrop/12"
        assert kwargs["json"] == {
            "highlights": [{"text": "quote", "note": "n", "color": "red"}]
        }
        assert result["highlights"] == [{"_id": "h1"}]

    def test_add_highlight_rejects_bad_color(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.add_highlight",
                {"raindrop_id": 12, "text": "q", "color": "magenta"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_highlight(self):
        session = fake_session([_ok(item={"highlights": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "raindrop.update_highlight",
            {"raindrop_id": 12, "highlight_id": "h1", "note": "new"},
            _credentials(),
        )
        _, _, kwargs = _call(session)
        assert kwargs["json"] == {"highlights": [{"_id": "h1", "note": "new"}]}

    def test_update_highlight_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.update_highlight",
                {"raindrop_id": 12, "highlight_id": "h1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_highlight_sends_empty_text(self):
        session = fake_session([_ok(item={"highlights": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.delete_highlight",
            {"raindrop_id": 12, "highlight_id": "h1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/raindrop/12"
        assert kwargs["json"] == {"highlights": [{"_id": "h1", "text": ""}]}
        assert result == {"raindrop_id": 12, "highlights": []}


# ---------- Import ----------------------------------------------------------


class TestImport:
    def test_parse_url(self):
        session = fake_session([_ok(item={"title": "T", "type": "article"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.parse_url", {"url": "https://e.com/a"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/import/url/parse"
        assert kwargs["params"] == {"url": "https://e.com/a"}
        assert result["item"]["title"] == "T"

    def test_check_urls_exist(self):
        session = fake_session([_ok(ids=[42])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.check_urls_exist",
            {"urls": ["https://e.com", "https://f.com"]},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/import/url/exists"
        assert kwargs["json"] == {"urls": ["https://e.com", "https://f.com"]}
        assert result == {"ids": [42]}

    def test_check_urls_exist_requires_urls(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("raindrop.check_urls_exist", {"urls": []}, _credentials())


# ---------- Backups ---------------------------------------------------------


class TestBackups:
    def test_list_backups(self):
        session = fake_session(
            [_ok(items=[{"_id": "659d42a35ffbb2eb5ae1cb86", "created": "x"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.list_backups", {}, _credentials())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/backups"
        assert result["items"][0]["_id"] == "659d42a35ffbb2eb5ae1cb86"

    def test_create_backup_returns_plain_text_message(self):
        session = fake_session(
            [FakeResponse(200, text="We will send you email when it be ready!\n")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("raindrop.create_backup", {}, _credentials())
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/backup"
        assert result == {
            "ok": True,
            "message": "We will send you email when it be ready!",
        }

    def test_download_backup(self):
        session = fake_session([FakeResponse(200, text="<html></html>")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "raindrop.download_backup",
            {"backup_id": "659d42a35ffbb2eb5ae1cb86", "format": "html"},
            _credentials(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/backup/659d42a35ffbb2eb5ae1cb86.html"
        assert result["content"] == "<html></html>"

    def test_download_backup_rejects_path_in_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "raindrop.download_backup",
                {"backup_id": "../user", "format": "csv"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_fetches_user_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": True, "user": {"_id": 1}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "raindrop.get_user"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/user")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"result": False})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "raindrop.get_user" in by_id
        assert not by_id["raindrop.get_user"].get("destructive")
