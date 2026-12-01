"""Tests for the Supabase adapter."""

import base64
import json

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import SupabaseAdapter


PROJECT_URL = "https://abcdefghij.supabase.co"
SERVICE_KEY = "eyJhbGciOi.eyJpYXQiOjE.signature"


def _credentials() -> dict:
    return {"project_url": PROJECT_URL, "service_role_key": SERVICE_KEY}


def _adapter_with(session) -> SupabaseAdapter:
    adapter = SupabaseAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _last_call(session):
    return session.request.call_args


def _last_headers(session):
    return _last_call(session).kwargs.get("headers") or {}


def _last_url(session):
    return _last_call(session).args[1]


def _last_method(session):
    return _last_call(session).args[0]


# ---- credentials & plumbing -----------------------------------------------


class TestPlumbing:
    def test_missing_project_url_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.list_buckets", {}, {"service_role_key": SERVICE_KEY}
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_service_role_key_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.list_buckets", {}, {"project_url": PROJECT_URL})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_sets_both_apikey_and_authorization_headers(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("supabase.list_buckets", {}, _credentials())
        headers = _last_headers(session)
        assert headers["apikey"] == SERVICE_KEY
        assert headers["Authorization"] == f"Bearer {SERVICE_KEY}"

    def test_401_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, text="bad jwt")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.list_buckets", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- data (PostgREST) ------------------------------------------------------


class TestQueryTable:
    def test_requires_table(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.query_table", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_serializes_filter_to_query_params(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.query_table",
            {
                "table": "users",
                "select": "id,email",
                "filter": {"id": "eq.42", "status": "in.(a,b)"},
                "order": "created_at.desc",
                "limit": 25,
            },
            _credentials(),
        )
        assert out["rows"] == [{"id": 1}]
        call = _last_call(session)
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/rest/v1/users")
        raw = call.kwargs["params"]
        keys = [k for k, _ in raw]
        assert "select" in keys
        assert "id" in keys
        assert "status" in keys
        assert "order" in keys
        assert "limit" in keys

    def test_accept_profile_header_for_non_public_schema(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.query_table",
            {"table": "users", "schema": "secure"},
            _credentials(),
        )
        assert _last_headers(session)["Accept-Profile"] == "secure"


class TestInsertRows:
    def test_requires_table_and_rows(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.insert_rows", {"table": "users"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_rejects_empty_rows_array(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.insert_rows",
                {"table": "users", "rows": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_happy_path_sends_prefer_representation(self):
        session = fake_session(
            [FakeResponse(201, json_body=[{"id": 1, "email": "u@x"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.insert_rows",
            {"table": "users", "rows": [{"email": "u@x"}]},
            _credentials(),
        )
        assert out["rows"][0]["email"] == "u@x"
        headers = _last_headers(session)
        assert "return=representation" in headers["Prefer"]
        assert _last_method(session) == "POST"
        assert json.loads(_last_call(session).kwargs["data"]) == [{"email": "u@x"}]

    def test_upsert_adds_merge_duplicates_and_on_conflict(self):
        session = fake_session([FakeResponse(201, json_body=[{"id": 1}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.insert_rows",
            {
                "table": "users",
                "rows": [{"email": "u@x"}],
                "upsert": True,
                "on_conflict": "email",
            },
            _credentials(),
        )
        headers = _last_headers(session)
        assert "resolution=merge-duplicates" in headers["Prefer"]
        params = _last_call(session).kwargs["params"]
        assert ("on_conflict", "email") in params


class TestUpdateRows:
    def test_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.update_rows",
                {"table": "users", "patch": {"x": 1}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_empty_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.update_rows",
                {"table": "users", "patch": {"x": 1}, "filter": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_happy_path(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1, "x": 2}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.update_rows",
            {
                "table": "users",
                "filter": {"id": "eq.1"},
                "patch": {"x": 2},
            },
            _credentials(),
        )
        assert out["rows"][0]["x"] == 2
        assert _last_method(session) == "PATCH"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {"x": 2}


class TestDeleteRows:
    def test_rejects_empty_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.delete_rows",
                {"table": "users", "filter": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_happy_path(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_rows",
            {
                "table": "users",
                "filter": {"id": "eq.1"},
            },
            _credentials(),
        )
        assert out["rows"][0]["id"] == 1
        assert _last_method(session) == "DELETE"


class TestCallRPC:
    def test_requires_function_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.call_rpc", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_posts_json_args(self):
        session = fake_session([FakeResponse(200, json_body=[{"out": 7}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.call_rpc",
            {"function_name": "compute", "args": {"a": 3, "b": 4}},
            _credentials(),
        )
        assert out["result"] == [{"out": 7}]
        assert _last_url(session).endswith("/rest/v1/rpc/compute")
        assert json.loads(_last_call(session).kwargs["data"]) == {"a": 3, "b": 4}


class TestIntrospection:
    def test_list_tables_parses_definitions(self):
        swagger = {
            "swagger": "2.0",
            "definitions": {
                "users": {"type": "object"},
                "user_emails": {"type": "view"},
            },
        }
        session = fake_session([FakeResponse(200, json_body=swagger)])
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_tables", {}, _credentials())
        names = sorted(t["name"] for t in out["tables"])
        assert names == ["user_emails", "users"]
        kinds = {t["name"]: t["kind"] for t in out["tables"]}
        assert kinds["user_emails"] == "view"

    def test_list_functions_parses_rpc_paths(self):
        swagger = {
            "swagger": "2.0",
            "paths": {
                "/users": {"get": {}},
                "/rpc/compute_total": {
                    "post": {
                        "parameters": [
                            {
                                "in": "body",
                                "schema": {"properties": {"x": {"type": "integer"}}},
                            }
                        ]
                    }
                },
            },
        }
        session = fake_session([FakeResponse(200, json_body=swagger)])
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_functions", {}, _credentials())
        assert len(out["functions"]) == 1
        assert out["functions"][0]["name"] == "compute_total"
        assert "x" in out["functions"][0]["args"]


# ---- auth (GoTrue) ---------------------------------------------------------


class TestAuthUsers:
    def test_list_users_uses_snake_case_paging(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "users": [{"id": "u1", "email": "a@b"}],
                        "aud": "authenticated",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_auth_users",
            {"page": 2, "per_page": 10},
            _credentials(),
        )
        assert out["users"][0]["id"] == "u1"
        params = _last_call(session).kwargs["params"]
        assert params["page"] == 2
        assert params["per_page"] == 10

    def test_list_users_scrubs_password_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "users": [
                            {
                                "id": "u1",
                                "email": "a@b",
                                "password": "should-be-scrubbed",
                                "service_role_key": "leak",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_auth_users", {}, _credentials())
        user = out["users"][0]
        assert "password" not in user
        assert "service_role_key" not in user
        assert user["email"] == "a@b"

    def test_get_user_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.get_auth_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_user_requires_email_or_phone(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.create_auth_user",
                {"password": "secret123"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_user_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "email": "a@b"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.create_auth_user",
            {"email": "a@b", "password": "s3cret", "email_confirm": True},
            _credentials(),
        )
        assert out["user"]["id"] == "u1"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["email"] == "a@b"
        assert body["email_confirm"] is True

    def test_update_user_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.update_auth_user",
                {"password": "new"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_user_uses_put(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "email": "a@b"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_auth_user",
            {"user_id": "u1", "ban_duration": "24h"},
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert _last_url(session).endswith("/auth/v1/admin/users/u1")

    def test_delete_user_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_auth_user",
            {"user_id": "u1"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_method(session) == "DELETE"

    def test_invite_requires_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.invite_user_by_email", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_generate_link_requires_type_and_email(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.generate_link", {"email": "a@b"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_generate_link_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"action_link": "https://x"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.generate_link",
            {"type": "magiclink", "email": "a@b"},
            _credentials(),
        )
        assert out["link"]["action_link"] == "https://x"


# ---- storage ---------------------------------------------------------------


class TestStorage:
    def test_list_buckets(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "b1", "name": "avatars"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_buckets", {}, _credentials())
        assert out["buckets"][0]["name"] == "avatars"

    def test_create_bucket_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.create_bucket", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_objects_uses_post_with_body_paging(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "a.txt"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_storage_objects",
            {"bucket": "avatars", "prefix": "users/", "limit": 10},
            _credentials(),
        )
        assert out["objects"][0]["name"] == "a.txt"
        assert _last_method(session) == "POST"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["prefix"] == "users/"
        assert body["limit"] == 10

    def test_upload_text_object(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "avatars/a.txt"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.upload_storage_object",
            {
                "bucket": "avatars",
                "path": "a.txt",
                "content": "hello",
                "content_type": "text/plain",
            },
            _credentials(),
        )
        assert out["Key"] == "avatars/a.txt"
        assert _last_call(session).kwargs["data"] == b"hello"
        assert _last_headers(session)["Content-Type"] == "text/plain"

    def test_upload_base64_object_decodes(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "k"})])
        adapter = _adapter_with(session)
        payload = base64.b64encode(b"\x00\x01\x02").decode("ascii")
        adapter.execute(
            "supabase.upload_storage_object",
            {
                "bucket": "b",
                "path": "p",
                "content": payload,
                "content_encoding": "base64",
            },
            _credentials(),
        )
        assert _last_call(session).kwargs["data"] == b"\x00\x01\x02"

    def test_upload_upsert_sets_header(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "k"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.upload_storage_object",
            {"bucket": "b", "path": "p", "content": "x", "upsert": True},
            _credentials(),
        )
        assert _last_headers(session)["x-upsert"] == "true"

    def test_download_text_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="hello world",
                    headers={"Content-Type": "text/plain"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.download_storage_object",
            {"bucket": "b", "path": "a.txt"},
            _credentials(),
        )
        assert out["content"] == "hello world"
        assert out["content_type"] == "text/plain"
        assert out["size"] == len(b"hello world")
        assert out["encoding"] == "text"

    def test_download_binary_falls_back_to_base64(self):
        raw = b"\x89PNG\r\n\x1a\n\xff"
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=raw,
                    headers={"Content-Type": "image/png"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.download_storage_object",
            {"bucket": "b", "path": "logo.png"},
            _credentials(),
        )
        assert out["encoding"] == "base64"
        assert base64.b64decode(out["content"]) == raw

    def test_delete_object_happy_path(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "a.txt"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_storage_object",
            {"bucket": "b", "paths": ["a.txt"]},
            _credentials(),
        )
        assert out["deleted"][0]["name"] == "a.txt"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {"prefixes": ["a.txt"]}

    def test_sign_url(self):
        session = fake_session(
            [FakeResponse(200, json_body={"signedURL": "/sign/x?token=abc"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.sign_storage_url",
            {"bucket": "b", "path": "p", "expires_in": 60},
            _credentials(),
        )
        assert out["signedURL"].startswith("/sign/")
        assert out["signed_url"] == f"{PROJECT_URL}/storage/v1/sign/x?token=abc"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {"expiresIn": 60}

    def test_sign_url_download_goes_on_returned_url(self):
        session = fake_session(
            [FakeResponse(200, json_body={"signedURL": "/object/sign/b/p?token=abc"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.sign_storage_url",
            {"bucket": "b", "path": "p", "expires_in": 60, "download": True},
            _credentials(),
        )
        assert out["signedURL"] == "/object/sign/b/p?token=abc&download="
        assert out["signed_url"] == (
            f"{PROJECT_URL}/storage/v1/object/sign/b/p?token=abc&download="
        )
        assert "download" not in json.loads(_last_call(session).kwargs["data"])


# ---- edge functions --------------------------------------------------------


class TestEdgeFunctions:
    def test_requires_function_slug(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.invoke_edge_function", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_json_response_parsed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"ok": True},
                    headers={"Content-Type": "application/json"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.invoke_edge_function",
            {"function_slug": "hello", "body": {"name": "world"}},
            _credentials(),
        )
        assert out["status"] == 200
        assert out["body"] == {"ok": True}
        sent = json.loads(_last_call(session).kwargs["data"])
        assert sent == {"name": "world"}

    def test_text_response_passes_through(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="pong",
                    headers={"Content-Type": "text/plain"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.invoke_edge_function",
            {"function_slug": "ping"},
            _credentials(),
        )
        assert out["body"] == "pong"
        assert _last_call(session).kwargs["params"] is None

    def test_slug_sub_path_and_query_reach_function(self):
        session = fake_session([FakeResponse(200, text="ok")])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.invoke_edge_function",
            {"function_slug": "api/users?id=1&full", "method": "GET"},
            _credentials(),
        )
        assert _last_url(session).endswith("/functions/v1/api/users")
        assert _last_call(session).kwargs["params"] == [("id", "1"), ("full", "")]

    def test_slug_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.invoke_edge_function",
                {"function_slug": "api/../admin"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_probes_admin_users(self):
        session = fake_session(
            [FakeResponse(200, json_body={"users": [{"id": "u1"}], "aud": ""})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out == {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": "supabase.list_auth_users",
            "error_code": "",
        }
        assert session.request.call_count == 1
        call = _last_call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == f"{PROJECT_URL}/auth/v1/admin/users"
        assert call.kwargs["params"]["per_page"] == 1

    def test_verify_invalid_token(self):
        session = fake_session([FakeResponse(401, text="bad jwt")])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_unknown_project_is_not_verified(self):
        session = fake_session([FakeResponse(404, text="nope")])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR
        assert "check project_url" in out["upstream_error"]

    def test_verify_missing_credentials_is_not_verified(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({"project_url": PROJECT_URL})
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR
        session.request.assert_not_called()

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "supabase.list_auth_users"
        )
        assert not cap.get("destructive")


# ---- path safety -----------------------------------------------------------


class TestPathSafety:
    def test_table_name_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("supabase.query_table", {"table": "a/b?x"}, _credentials())
        assert _last_url(session).endswith("/rest/v1/a%2Fb%3Fx")

    def test_object_path_keeps_slashes_and_escapes_rest(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "k"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.upload_storage_object",
            {"bucket": "b", "path": "dir/my file#1.txt", "content": "x"},
            _credentials(),
        )
        assert _last_url(session).endswith("/storage/v1/object/b/dir/my%20file%231.txt")

    def test_object_path_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.download_storage_object",
                {"bucket": "b", "path": "../other/secret"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_user_id_dot_dot_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.get_auth_user", {"user_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestInvite:
    def test_invite_posts_to_invite_route_with_redirect_query(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.invite_user_by_email",
            {"email": "a@b", "data": {"plan": "pro"}, "redirect_to": "https://app"},
            _credentials(),
        )
        assert out["user"]["id"] == "u1"
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/auth/v1/invite")
        assert _last_call(session).kwargs["params"] == {"redirect_to": "https://app"}
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {"email": "a@b", "data": {"plan": "pro"}}


# ---- capability declarations -----------------------------------------------


def _walk_descriptions(node):
    if isinstance(node, dict):
        if isinstance(node.get("description"), str):
            yield node["description"]
        for value in node.values():
            yield from _walk_descriptions(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_descriptions(value)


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

    def test_parameter_descriptions_are_short_and_dash_free(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            texts = [cap["description"], *_walk_descriptions(cap["parameter_schema"])]
            for text in texts:
                assert len(text) <= 100, text
                assert "—" not in text and "–" not in text, text

    def test_vector_list_page_limits_match_storage(self):
        from capabilities import CAPABILITIES

        caps = {c["capability_id"]: c for c in CAPABILITIES}
        limits = {
            name: caps[name]["parameter_schema"]["properties"]["max_results"]["maximum"]
            for name in (
                "supabase.list_vector_buckets",
                "supabase.list_vector_indexes",
                "supabase.list_vectors",
            )
        }
        assert limits == {
            "supabase.list_vector_buckets": 500,
            "supabase.list_vector_indexes": 500,
            "supabase.list_vectors": 1000,
        }


# ---- auth admin extras -----------------------------------------------------


USER = "11111111-1111-1111-1111-111111111111"
FACTOR = "22222222-2222-2222-2222-222222222222"


class TestAuthAdminExtras:
    def test_list_users_forwards_filter(self):
        session = fake_session([FakeResponse(200, json_body={"users": []})])
        adapter = _adapter_with(session)
        adapter.execute("supabase.list_auth_users", {"filter": "acme"}, _credentials())
        assert _last_call(session).kwargs["params"]["filter"] == "acme"

    def test_soft_delete_sends_body(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.delete_auth_user",
            {"user_id": USER, "should_soft_delete": True},
            _credentials(),
        )
        assert _last_method(session) == "DELETE"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "should_soft_delete": True
        }

    def test_hard_delete_sends_no_body(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("supabase.delete_auth_user", {"user_id": USER}, _credentials())
        assert "data" not in _last_call(session).kwargs

    def test_list_factors(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": FACTOR, "factor_type": "totp"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_auth_user_factors", {"user_id": USER}, _credentials()
        )
        assert out["factors"][0]["id"] == FACTOR
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith(f"/auth/v1/admin/users/{USER}/factors")

    def test_update_factor(self):
        session = fake_session([FakeResponse(200, json_body={"id": FACTOR})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.update_auth_user_factor",
            {"user_id": USER, "factor_id": FACTOR, "friendly_name": "Phone"},
            _credentials(),
        )
        assert out["factor"]["id"] == FACTOR
        assert _last_method(session) == "PUT"
        assert _last_url(session).endswith(
            f"/auth/v1/admin/users/{USER}/factors/{FACTOR}"
        )
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "friendly_name": "Phone"
        }

    def test_update_factor_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.update_auth_user_factor",
                {"user_id": USER, "factor_id": FACTOR},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_factor(self):
        session = fake_session([FakeResponse(200, json_body={"id": FACTOR})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_auth_user_factor",
            {"user_id": USER, "factor_id": FACTOR},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith(f"/admin/users/{USER}/factors/{FACTOR}")

    def test_list_passkeys_accepts_list_or_wrapped(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "p1"}]),
                FakeResponse(200, json_body={"passkeys": [{"id": "p2"}]}),
            ]
        )
        adapter = _adapter_with(session)
        first = adapter.execute(
            "supabase.list_auth_user_passkeys", {"user_id": USER}, _credentials()
        )
        second = adapter.execute(
            "supabase.list_auth_user_passkeys", {"user_id": USER}, _credentials()
        )
        assert first["passkeys"][0]["id"] == "p1"
        assert second["passkeys"][0]["id"] == "p2"
        assert _last_url(session).endswith(f"/auth/v1/admin/users/{USER}/passkeys")

    def test_delete_passkey(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_auth_user_passkey",
            {"user_id": USER, "passkey_id": "p1"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith(f"/admin/users/{USER}/passkeys/p1")

    def test_audit_logs(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "e1"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_auth_audit_logs",
            {"page": 2, "per_page": 5, "query": "action:login"},
            _credentials(),
        )
        assert out["logs"] == [{"id": "e1"}]
        assert _last_url(session).endswith("/auth/v1/admin/audit")
        assert _last_call(session).kwargs["params"] == {
            "page": 2,
            "per_page": 5,
            "query": "action:login",
        }


class TestSSOProviders:
    def test_list_unwraps_items(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "sso1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_sso_providers", {}, _credentials())
        assert out["providers"] == [{"id": "sso1"}]
        assert _last_url(session).endswith("/auth/v1/admin/sso/providers")

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sso1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_sso_provider", {"provider_id": "sso1"}, _credentials()
        )
        assert out["provider"]["id"] == "sso1"
        assert _last_url(session).endswith("/admin/sso/providers/sso1")

    def test_create_forces_saml_type(self):
        session = fake_session([FakeResponse(201, json_body={"id": "sso1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_sso_provider",
            {"metadata_url": "https://idp/meta", "domains": ["acme.com"]},
            _credentials(),
        )
        assert _last_method(session) == "POST"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {
            "type": "saml",
            "metadata_url": "https://idp/meta",
            "domains": ["acme.com"],
        }

    def test_create_requires_metadata(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.create_sso_provider", {"domains": ["a.com"]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "sso1", "saml": {}}),
                FakeResponse(200, json_body={"id": "sso1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_sso_provider",
            {"provider_id": "sso1", "disabled": True},
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert json.loads(_last_call(session).kwargs["data"]) == {"disabled": True}

    def test_create_sends_name_id_format_urn(self):
        session = fake_session([FakeResponse(201, json_body={"id": "sso1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_sso_provider",
            {"metadata_url": "https://idp/meta", "name_id_format": "emailAddress"},
            _credentials(),
        )
        body = json.loads(_last_call(session).kwargs["data"])
        assert (
            body["name_id_format"]
            == "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"
        )

    def test_update_keeps_stored_name_id_format(self):
        urn = "urn:oasis:names:tc:SAML:2.0:nameid-format:persistent"
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "sso1", "saml": {"name_id_format": urn}}
                ),
                FakeResponse(200, json_body={"id": "sso1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_sso_provider",
            {"provider_id": "sso1", "domains": ["acme.com"]},
            _credentials(),
        )
        get_call, put_call = session.request.call_args_list
        assert get_call.args[0] == "GET"
        assert get_call.args[1].endswith("/admin/sso/providers/sso1")
        assert put_call.args[0] == "PUT"
        assert json.loads(put_call.kwargs["data"]) == {
            "domains": ["acme.com"],
            "name_id_format": urn,
        }

    def test_update_with_name_id_format_skips_lookup(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sso1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_sso_provider",
            {"provider_id": "sso1", "name_id_format": "transient"},
            _credentials(),
        )
        assert session.request.call_count == 1
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "name_id_format": "urn:oasis:names:tc:SAML:2.0:nameid-format:transient"
        }

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sso1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_sso_provider", {"provider_id": "sso1"}, _credentials()
        )
        assert out["provider"]["id"] == "sso1"
        assert _last_method(session) == "DELETE"


class TestOAuthClients:
    def test_list_scrubs_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "clients": [{"client_id": "c1", "client_secret": "s"}],
                        "aud": "",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("supabase.list_oauth_clients", {}, _credentials())
        assert out["clients"] == [{"client_id": "c1"}]
        assert _last_url(session).endswith("/auth/v1/admin/oauth/clients")
        assert "params" not in _last_call(session).kwargs

    def test_create_scrubs_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"client_id": "c1", "client_secret": "shh"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.create_oauth_client",
            {"client_name": "App", "redirect_uris": ["https://app/cb"]},
            _credentials(),
        )
        assert out["client"] == {"client_id": "c1"}
        assert _last_method(session) == "POST"
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {"client_name": "App", "redirect_uris": ["https://app/cb"]}

    def test_create_sends_client_type_and_drops_unknown_fields(self):
        session = fake_session([FakeResponse(201, json_body={"client_id": "c1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_oauth_client",
            {
                "redirect_uris": ["https://app/cb"],
                "client_type": "confidential",
                "scope": "openid",
                "response_types": ["code"],
            },
            _credentials(),
        )
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {
            "client_type": "confidential",
            "redirect_uris": ["https://app/cb"],
        }

    def test_create_requires_redirect_uris(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.create_oauth_client", {"client_name": "App"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_update_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"client_id": "c1", "client_secret": "s"}),
                FakeResponse(200, json_body={"client_id": "c1", "client_name": "B"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        got = adapter.execute(
            "supabase.get_oauth_client", {"client_id": "c1"}, _credentials()
        )
        assert got["client"] == {"client_id": "c1"}
        updated = adapter.execute(
            "supabase.update_oauth_client",
            {"client_id": "c1", "client_name": "B"},
            _credentials(),
        )
        assert updated["client"]["client_name"] == "B"
        assert json.loads(session.request.call_args_list[1].kwargs["data"]) == {
            "client_name": "B"
        }
        assert session.request.call_args_list[1].args[0] == "PUT"
        deleted = adapter.execute(
            "supabase.delete_oauth_client", {"client_id": "c1"}, _credentials()
        )
        assert deleted == {"deleted": True}
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/auth/v1/admin/oauth/clients/c1")


class TestCustomOAuthProviders:
    def test_list_filters_by_type_and_scrubs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "providers": [
                            {"identifier": "custom:acme", "client_secret": "s"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_custom_oauth_providers",
            {"provider_type": "oidc"},
            _credentials(),
        )
        assert out["providers"] == [{"identifier": "custom:acme"}]
        assert _last_url(session).endswith("/auth/v1/admin/custom-providers")
        assert _last_call(session).kwargs["params"] == {"type": "oidc"}

    def test_create_sends_secret_and_scrubs_echo(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"identifier": "custom:acme", "client_secret": "s"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.create_custom_oauth_provider",
            {
                "provider_type": "oidc",
                "identifier": "custom:acme",
                "name": "Acme",
                "client_id": "cid",
                "client_secret": "s",
                "issuer": "https://idp.acme.com",
            },
            _credentials(),
        )
        assert out["provider"] == {"identifier": "custom:acme"}
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["client_secret"] == "s"
        assert body["provider_type"] == "oidc"
        assert body["issuer"] == "https://idp.acme.com"

    def test_create_requires_secret(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.create_custom_oauth_provider",
                {
                    "provider_type": "oidc",
                    "identifier": "custom:acme",
                    "name": "Acme",
                    "client_id": "cid",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_identifier_colon_is_kept(self):
        session = fake_session([FakeResponse(200, json_body={"identifier": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.get_custom_oauth_provider",
            {"identifier": "custom:acme"},
            _credentials(),
        )
        assert _last_url(session).endswith("/admin/custom-providers/custom:acme")

    def test_identifier_slash_is_escaped(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.delete_custom_oauth_provider",
            {"identifier": "custom:a/b"},
            _credentials(),
        )
        assert _last_url(session).endswith("/admin/custom-providers/custom:a%2Fb")

    def test_identifier_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.get_custom_oauth_provider",
                {"identifier": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_never_sends_identifier_in_body(self):
        session = fake_session([FakeResponse(200, json_body={"identifier": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_custom_oauth_provider",
            {"identifier": "custom:acme", "enabled": False},
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert json.loads(_last_call(session).kwargs["data"]) == {"enabled": False}

    def test_delete(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_custom_oauth_provider",
            {"identifier": "custom:acme"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_method(session) == "DELETE"


class TestAuthPublicEndpoints:
    def test_settings_and_health(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"disable_signup": False}),
                FakeResponse(200, json_body={"version": "v2.170.0"}),
            ]
        )
        adapter = _adapter_with(session)
        settings = adapter.execute("supabase.get_auth_settings", {}, _credentials())
        assert settings["settings"]["disable_signup"] is False
        assert session.request.call_args_list[0].args[1].endswith("/auth/v1/settings")
        health = adapter.execute("supabase.get_auth_health", {}, _credentials())
        assert health["health"]["version"] == "v2.170.0"
        assert _last_url(session).endswith("/auth/v1/health")

    def test_send_magic_link(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.send_magic_link",
            {"email": "a@b", "redirect_to": "https://app"},
            _credentials(),
        )
        assert out == {"sent": True}
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/auth/v1/otp")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "email": "a@b",
            "create_user": False,
        }
        assert _last_call(session).kwargs["params"] == {"redirect_to": "https://app"}

    def test_send_password_recovery(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.send_password_recovery", {"email": "a@b"}, _credentials()
        )
        assert _last_url(session).endswith("/auth/v1/recover")
        assert json.loads(_last_call(session).kwargs["data"]) == {"email": "a@b"}
        assert "params" not in _last_call(session).kwargs

    def test_resend_signup(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.resend_auth_email",
            {"type": "signup", "email": "a@b"},
            _credentials(),
        )
        assert _last_url(session).endswith("/auth/v1/resend")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "type": "signup",
            "email": "a@b",
        }

    def test_resend_sms_requires_phone(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.resend_auth_email",
                {"type": "sms", "email": "a@b"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- storage extras --------------------------------------------------------


class TestStorageBuckets:
    def test_list_buckets_maps_paging_params(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.list_buckets",
            {"limit": 5, "search": "av", "sort_column": "name", "sort_order": "desc"},
            _credentials(),
        )
        assert _last_call(session).kwargs["params"] == {
            "limit": 5,
            "search": "av",
            "sortColumn": "name",
            "sortOrder": "desc",
        }

    def test_list_buckets_without_params_sends_none(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("supabase.list_buckets", {}, _credentials())
        assert _last_call(session).kwargs["params"] is None

    def test_get_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"id": "avatars"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_bucket", {"bucket": "avatars"}, _credentials()
        )
        assert out["bucket"]["id"] == "avatars"
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith("/storage/v1/bucket/avatars")

    def test_update_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.update_bucket",
            {"bucket": "avatars", "public": True, "file_size_limit": 1024},
            _credentials(),
        )
        assert out["result"]["message"] == "ok"
        assert _last_method(session) == "PUT"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "id": "avatars",
            "name": "avatars",
            "public": True,
            "file_size_limit": 1024,
        }

    def test_empty_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute("supabase.empty_bucket", {"bucket": "avatars"}, _credentials())
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/storage/v1/bucket/avatars/empty")

    def test_delete_bucket(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute("supabase.delete_bucket", {"bucket": "avatars"}, _credentials())
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/bucket/avatars")


class TestStorageObjectsExtras:
    def test_list_v2_shapes_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "objects": [{"name": "a.txt"}],
                        "folders": [{"name": "sub"}],
                        "hasNext": True,
                        "nextCursor": "abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_storage_objects_v2",
            {"bucket": "b", "prefix": "dir/", "cursor": "prev"},
            _credentials(),
        )
        assert out == {
            "objects": [{"name": "a.txt"}],
            "folders": [{"name": "sub"}],
            "has_next": True,
            "next_cursor": "abc",
        }
        assert _last_url(session).endswith("/storage/v1/object/list-v2/b")
        body = json.loads(_last_call(session).kwargs["data"])
        assert body == {
            "prefix": "dir/",
            "limit": 100,
            "with_delimiter": True,
            "cursor": "prev",
        }

    def test_update_object_uses_put_without_upsert(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "b/a.txt"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_storage_object",
            {
                "bucket": "b",
                "path": "a.txt",
                "content": "new",
                "upsert": True,
                "cache_control": 60,
            },
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert _last_url(session).endswith("/storage/v1/object/b/a.txt")
        headers = _last_headers(session)
        assert "x-upsert" not in headers
        assert headers["cache-control"] == "max-age=60"
        assert _last_call(session).kwargs["data"] == b"new"

    def test_upload_cache_control_zero_is_sent(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "b/a.txt"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.upload_storage_object",
            {"bucket": "b", "path": "a.txt", "content": "x", "cache_control": 0},
            _credentials(),
        )
        assert _last_headers(session)["cache-control"] == "max-age=0"

    def test_upload_cache_control_not_numeric_is_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.upload_storage_object",
                {"bucket": "b", "path": "a", "content": "x", "cache_control": "1h"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_download_with_transform_uses_render_route(self):
        session = fake_session(
            [FakeResponse(200, content=b"\xff", headers={"Content-Type": "image/webp"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.download_storage_object",
            {
                "bucket": "b",
                "path": "logo.png",
                "as": "base64",
                "transform": {"width": 100, "resize": "cover", "bogus": 1},
            },
            _credentials(),
        )
        assert _last_url(session).endswith(
            "/storage/v1/render/image/authenticated/b/logo.png"
        )
        assert _last_call(session).kwargs["params"] == {"width": 100, "resize": "cover"}

    def test_object_info(self):
        session = fake_session([FakeResponse(200, json_body={"size": 3})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_storage_object_info",
            {"bucket": "b", "path": "dir/a.txt"},
            _credentials(),
        )
        assert out["object"]["size"] == 3
        assert _last_url(session).endswith("/storage/v1/object/info/b/dir/a.txt")

    def test_move_object(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.move_storage_object",
            {
                "bucket": "b",
                "source_path": "a.txt",
                "destination_path": "old/a.txt",
                "destination_bucket": "archive",
            },
            _credentials(),
        )
        assert out["result"]["message"] == "ok"
        assert _last_url(session).endswith("/storage/v1/object/move")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "bucketId": "b",
            "sourceKey": "a.txt",
            "destinationKey": "old/a.txt",
            "destinationBucket": "archive",
        }

    def test_move_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.move_storage_object",
                {"bucket": "b", "source_path": "a", "destination_path": "../x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_copy_object(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "b/c.txt"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.copy_storage_object",
            {
                "bucket": "b",
                "source_path": "a.txt",
                "destination_path": "c.txt",
                "copy_metadata": False,
            },
            _credentials(),
        )
        assert out["result"]["Key"] == "b/c.txt"
        assert _last_url(session).endswith("/storage/v1/object/copy")
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["copyMetadata"] is False
        assert "destinationBucket" not in body

    def test_sign_urls_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"path": "a", "signedURL": "/sign/a"},
                        {"path": "z", "signedURL": None, "error": "Not found"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.sign_storage_urls",
            {"bucket": "b", "paths": ["a", "z"], "expires_in": 60},
            _credentials(),
        )
        assert out["urls"][0]["signedURL"] == "/sign/a"
        assert out["urls"][0]["signed_url"] == f"{PROJECT_URL}/storage/v1/sign/a"
        assert out["urls"][1] == {"path": "z", "signedURL": None, "error": "Not found"}
        assert _last_url(session).endswith("/storage/v1/object/sign/b")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "expiresIn": 60,
            "paths": ["a", "z"],
        }

    def test_sign_urls_requires_paths(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.sign_storage_urls",
                {"bucket": "b", "paths": [], "expires_in": 60},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_signed_upload_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"url": "/object/upload/sign/b/a?token=t", "token": "t"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.create_signed_upload_url",
            {"bucket": "b", "path": "a", "upsert": True},
            _credentials(),
        )
        assert out == {
            "url": f"{PROJECT_URL}/storage/v1/object/upload/sign/b/a?token=t",
            "token": "t",
            "path": "a",
            "bucket": "b",
        }
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/storage/v1/object/upload/sign/b/a")
        assert _last_headers(session)["x-upsert"] == "true"


# ---- counts, realtime, edge methods ----------------------------------------


class TestCountRows:
    def test_head_with_prefer_count(self):
        session = fake_session(
            [FakeResponse(200, headers={"Content-Range": "0-24/3573"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.count_rows",
            {"table": "users", "filter": {"status": "eq.active"}, "schema": "app"},
            _credentials(),
        )
        assert out == {"count": 3573, "mode": "exact"}
        assert _last_method(session) == "HEAD"
        assert _last_url(session).endswith("/rest/v1/users")
        headers = _last_headers(session)
        assert headers["Prefer"] == "count=exact"
        assert headers["Accept-Profile"] == "app"
        assert _last_call(session).kwargs["params"] == [("status", "eq.active")]

    def test_empty_table(self):
        session = fake_session([FakeResponse(200, headers={"Content-Range": "*/0"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.count_rows", {"table": "t", "count": "planned"}, _credentials()
        )
        assert out == {"count": 0, "mode": "planned"}
        assert _last_headers(session)["Prefer"] == "count=planned"

    def test_missing_content_range_is_upstream_error(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("supabase.count_rows", {"table": "t"}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_rejects_unknown_mode(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.count_rows", {"table": "t", "count": "all"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestRealtimeBroadcast:
    def test_posts_messages(self):
        session = fake_session([FakeResponse(202)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.broadcast_realtime_message",
            {
                "messages": [
                    {"topic": "room:1", "event": "ping", "payload": {"a": 1}},
                    {"topic": "room:2", "event": "ping", "private": True},
                ]
            },
            _credentials(),
        )
        assert out == {"sent": 2}
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/realtime/v1/api/broadcast")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "messages": [
                {"topic": "room:1", "event": "ping", "payload": {"a": 1}},
                {"topic": "room:2", "event": "ping", "payload": {}, "private": True},
            ]
        }

    def test_requires_topic_and_event(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.broadcast_realtime_message",
                {"messages": [{"topic": "room:1"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestEdgeFunctionMethods:
    def test_get_method(self):
        session = fake_session(
            [FakeResponse(200, text="ok", headers={"Content-Type": "text/plain"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.invoke_edge_function",
            {"function_slug": "status", "method": "get"},
            _credentials(),
        )
        assert out["body"] == "ok"
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith("/functions/v1/status")

    def test_get_with_body_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.invoke_edge_function",
                {"function_slug": "s", "method": "GET", "body": {"a": 1}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_default_is_post(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.invoke_edge_function", {"function_slug": "s"}, _credentials()
        )
        assert _last_method(session) == "POST"


# ---- auth user fields ------------------------------------------------------


class TestAuthUserExtraFields:
    def test_create_forwards_id_role_hash_and_ban(self):
        session = fake_session([FakeResponse(200, json_body={"id": USER})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_auth_user",
            {
                "email": "a@b.co",
                "id": USER,
                "role": "service_worker",
                "password_hash": "$2a$10$abc",
                "ban_duration": "24h",
            },
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "id": USER,
            "email": "a@b.co",
            "password_hash": "$2a$10$abc",
            "role": "service_worker",
            "ban_duration": "24h",
        }

    def test_update_forwards_confirm_flags_and_role(self):
        session = fake_session([FakeResponse(200, json_body={"id": USER})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_auth_user",
            {"user_id": USER, "email_confirm": True, "role": "admin"},
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "email_confirm": True,
            "role": "admin",
        }

    def test_update_never_sends_password_hash(self):
        session = fake_session([FakeResponse(200, json_body={"id": USER})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_auth_user",
            {"user_id": USER, "password_hash": "$2a$10$abc", "role": "admin"},
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"]) == {"role": "admin"}


# ---- storage versioning, lifecycle, cache ----------------------------------


class TestStorageVersioning:
    def test_create_bucket_sends_versioning_status(self):
        session = fake_session([FakeResponse(200, json_body={"name": "docs"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_bucket",
            {"name": "docs", "versioning_status": "ENABLED"},
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"])["versioning_status"] == (
            "ENABLED"
        )

    def test_update_bucket_sends_versioning_status(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_bucket",
            {"bucket": "docs", "versioning_status": "SUSPENDED"},
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "id": "docs",
            "name": "docs",
            "versioning_status": "SUSPENDED",
        }

    def test_list_objects_forwards_search_and_version_filters(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.list_storage_objects",
            {
                "bucket": "docs",
                "search": "rep",
                "exact_match": True,
                "noncurrent_versions": "include",
                "delete_markers": "only",
            },
            _credentials(),
        )
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["search"] == "rep"
        assert body["exactMatch"] is True
        assert body["noncurrentVersions"] == "include"
        assert body["deleteMarkers"] == "only"

    def test_list_v2_forwards_version_filters(self):
        session = fake_session([FakeResponse(200, json_body={"objects": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.list_storage_objects_v2",
            {"bucket": "docs", "noncurrent_versions": "only"},
            _credentials(),
        )
        body = json.loads(_last_call(session).kwargs["data"])
        assert body["noncurrentVersions"] == "only"
        assert "deleteMarkers" not in body

    def test_download_passes_version_id(self):
        session = fake_session([FakeResponse(200, content=b"hi")])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.download_storage_object",
            {"bucket": "docs", "path": "a.txt", "version_id": "v1"},
            _credentials(),
        )
        assert _last_url(session).endswith("/storage/v1/object/docs/a.txt")
        assert _last_call(session).kwargs["params"] == {"versionId": "v1"}

    def test_object_info_passes_version_id(self):
        session = fake_session([FakeResponse(200, json_body={"size": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.get_storage_object_info",
            {"bucket": "docs", "path": "a.txt", "version_id": "v1"},
            _credentials(),
        )
        assert _last_call(session).kwargs["params"] == {"versionId": "v1"}

    def test_sign_url_sends_transform_and_version(self):
        session = fake_session([FakeResponse(200, json_body={"signedURL": "/x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.sign_storage_url",
            {
                "bucket": "docs",
                "path": "logo.png",
                "expires_in": 60,
                "transform": {"width": 50, "nope": 1},
                "version_id": "v2",
            },
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "expiresIn": 60,
            "transform": {"width": 50},
            "versionId": "v2",
        }

    def test_copy_sends_source_version(self):
        session = fake_session([FakeResponse(200, json_body={"Key": "b/c"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.copy_storage_object",
            {
                "bucket": "b",
                "source_path": "a",
                "destination_path": "c",
                "source_version_id": "v3",
            },
            _credentials(),
        )
        assert json.loads(_last_call(session).kwargs["data"])["sourceVersionId"] == "v3"

    def test_delete_versions(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "a.txt"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_storage_object_versions",
            {"bucket": "docs", "versions": [{"path": "a.txt", "version_id": "v1"}]},
            _credentials(),
        )
        assert out["deleted"] == [{"name": "a.txt"}]
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/object/docs")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "prefixes": [{"path": "a.txt", "versionId": "v1"}]
        }

    def test_delete_versions_requires_version_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.delete_storage_object_versions",
                {"bucket": "docs", "versions": [{"path": "a.txt"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_versions_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.delete_storage_object_versions",
                {"bucket": "docs", "versions": [{"path": "../x", "version_id": "v"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBucketLifecycleAndCache:
    def test_get_lifecycle(self):
        rules = [{"id": "r", "status": "Enabled"}]
        session = fake_session([FakeResponse(200, json_body={"rules": rules})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_bucket_lifecycle", {"bucket": "docs"}, _credentials()
        )
        assert out["rules"] == rules
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith("/storage/v1/bucket/docs/lifecycle")

    def test_update_lifecycle_maps_rules(self):
        session = fake_session([FakeResponse(200, json_body={"rules": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.update_bucket_lifecycle",
            {
                "bucket": "docs",
                "rules": [
                    {"id": "r1", "noncurrent_days": 30, "newer_noncurrent_versions": 2},
                    {"noncurrent_days": 7, "status": "Disabled"},
                ],
            },
            _credentials(),
        )
        assert _last_method(session) == "PUT"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "rules": [
                {
                    "id": "r1",
                    "status": "Enabled",
                    "filter": {},
                    "noncurrentVersionExpiration": {
                        "noncurrentDays": 30,
                        "newerNoncurrentVersions": 2,
                    },
                },
                {
                    "status": "Disabled",
                    "filter": {},
                    "noncurrentVersionExpiration": {"noncurrentDays": 7},
                },
            ]
        }

    def test_update_lifecycle_requires_days(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.update_bucket_lifecycle",
                {"bucket": "docs", "rules": [{"id": "x"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_lifecycle(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.delete_bucket_lifecycle", {"bucket": "docs"}, _credentials()
        )
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/bucket/docs/lifecycle")

    def test_purge_bucket_cache_transformations_only(self):
        session = fake_session([FakeResponse(200, json_body={"message": "success"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.purge_bucket_cache",
            {"bucket": "docs", "transformations_only": True},
            _credentials(),
        )
        assert out["result"]["message"] == "success"
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/cdn/docs")
        assert _last_call(session).kwargs["params"] == {"transformations": "true"}

    def test_purge_object_cache(self):
        session = fake_session([FakeResponse(200, json_body={"message": "success"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.purge_storage_object_cache",
            {"bucket": "docs", "path": "img/a b.png"},
            _credentials(),
        )
        assert _last_url(session).endswith("/storage/v1/cdn/docs/img/a%20b.png")
        assert "params" not in _last_call(session).kwargs


# ---- analytics buckets / iceberg -------------------------------------------


class TestAnalyticsBuckets:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "wh"}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_analytics_buckets",
            {"limit": 10, "sort_column": "name"},
            _credentials(),
        )
        assert out["buckets"] == [{"name": "wh"}]
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith("/storage/v1/iceberg/bucket")
        assert _last_call(session).kwargs["params"] == {
            "limit": 10,
            "sortColumn": "name",
        }

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"name": "wh"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.create_analytics_bucket", {"name": "wh"}, _credentials()
        )
        assert out["bucket"]["name"] == "wh"
        assert _last_method(session) == "POST"
        assert json.loads(_last_call(session).kwargs["data"]) == {"name": "wh"}

    def test_delete_sends_no_body(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.delete_analytics_bucket", {"bucket": "wh"}, _credentials()
        )
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/iceberg/bucket/wh")
        assert "data" not in _last_call(session).kwargs

    def test_catalog_config_drops_secret_keys(self):
        body = {
            "defaults": {"prefix": "wh", "s3.secret-access-key": "x"},
            "overrides": {"s3.session-token": "t", "warehouse": "wh"},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_iceberg_catalog_config", {"bucket": "wh"}, _credentials()
        )
        assert out["config"] == {
            "defaults": {"prefix": "wh"},
            "overrides": {"warehouse": "wh"},
        }
        assert _last_url(session).endswith("/storage/v1/iceberg/v1/config")
        assert _last_call(session).kwargs["params"] == {"warehouse": "wh"}


class TestIcebergCatalog:
    def test_list_namespaces_flattens_levels(self):
        body = {"namespaces": [["default"], ["a", "b"]], "next-page-token": "n2"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_iceberg_namespaces",
            {"bucket": "wh", "page_size": 5, "page_token": "n1"},
            _credentials(),
        )
        assert out == {
            "namespaces": [
                {"name": "default", "label": "default"},
                {"name": "a\x1fb", "label": "a.b"},
            ],
            "next_page_token": "n2",
        }
        assert _last_url(session).endswith("/storage/v1/iceberg/v1/wh/namespaces")
        assert _last_call(session).kwargs["params"] == {
            "pageSize": 5,
            "pageToken": "n1",
        }

    def test_nested_namespace_round_trips(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"namespaces": [["a", "b"]]}),
                FakeResponse(200, json_body={"namespace": ["a", "b"]}),
                FakeResponse(200, json_body={"namespaces": []}),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "supabase.list_iceberg_namespaces", {"bucket": "wh"}, _credentials()
        )
        name = listed["namespaces"][0]["name"]
        adapter.execute(
            "supabase.get_iceberg_namespace",
            {"bucket": "wh", "namespace": name},
            _credentials(),
        )
        assert (
            session.request.call_args_list[1]
            .args[1]
            .endswith("/iceberg/v1/wh/namespaces/a%1Fb")
        )
        adapter.execute(
            "supabase.list_iceberg_namespaces",
            {"bucket": "wh", "parent": name},
            _credentials(),
        )
        assert _last_call(session).kwargs["params"] == {"parent": "a\x1fb"}

    def test_create_namespace_sends_idempotency_key(self):
        session = fake_session([FakeResponse(200, json_body={"namespace": ["d"]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_iceberg_namespace",
            {
                "bucket": "wh",
                "namespace": "d",
                "properties": {"owner": "x"},
                "idempotency_key": "k1",
            },
            _credentials(),
        )
        assert _last_method(session) == "POST"
        assert _last_headers(session)["Idempotency-Key"] == "k1"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "namespace": ["d"],
            "properties": {"owner": "x"},
        }

    def test_drop_namespace_generates_idempotency_key(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.drop_iceberg_namespace",
            {"bucket": "wh", "namespace": "d"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _last_method(session) == "DELETE"
        assert _last_url(session).endswith("/storage/v1/iceberg/v1/wh/namespaces/d")
        assert len(_last_headers(session)["Idempotency-Key"]) == 36

    def test_get_namespace_escapes_segment(self):
        session = fake_session([FakeResponse(200, json_body={"namespace": ["a/b"]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.get_iceberg_namespace",
            {"bucket": "wh", "namespace": "a/b"},
            _credentials(),
        )
        assert _last_url(session).endswith("/iceberg/v1/wh/namespaces/a%2Fb")

    def test_list_tables(self):
        body = {"identifiers": [{"namespace": ["d"], "name": "events"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_iceberg_tables",
            {"bucket": "wh", "namespace": "d"},
            _credentials(),
        )
        assert out == {
            "tables": [{"namespace": "d", "name": "events"}],
            "next_page_token": "",
        }
        assert _last_url(session).endswith("/iceberg/v1/wh/namespaces/d/tables")

    def test_create_table_maps_fields_and_scrubs_credentials(self):
        resp = {
            "metadata-location": "s3://x/m.json",
            "metadata": {"format-version": 2},
            "config": {"s3.access-key-id": "AK", "s3.endpoint": "https://s3"},
            "storage-credentials": [{"prefix": "s3://x", "config": {"k": "v"}}],
        }
        session = fake_session([FakeResponse(200, json_body=resp)])
        adapter = _adapter_with(session)
        schema = {
            "type": "struct",
            "fields": [{"id": 1, "name": "id", "type": "long", "required": True}],
        }
        out = adapter.execute(
            "supabase.create_iceberg_table",
            {
                "bucket": "wh",
                "namespace": "d",
                "name": "events",
                "schema": schema,
                "partition_spec": {"spec-id": 0, "fields": []},
                "stage_create": False,
            },
            _credentials(),
        )
        assert out["table"] == {
            "metadata-location": "s3://x/m.json",
            "metadata": {"format-version": 2},
            "config": {"s3.endpoint": "https://s3"},
        }
        assert _last_method(session) == "POST"
        assert "Idempotency-Key" in _last_headers(session)
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "name": "events",
            "schema": schema,
            "partition-spec": {"spec-id": 0, "fields": []},
            "stage-create": False,
        }

    def test_get_table_scrubs_and_forwards_snapshots(self):
        resp = {"metadata": {}, "storage-credentials": [{"config": {}}]}
        session = fake_session([FakeResponse(200, json_body=resp)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_iceberg_table",
            {"bucket": "wh", "namespace": "d", "table": "events", "snapshots": "refs"},
            _credentials(),
        )
        assert out["table"] == {"metadata": {}}
        assert _last_method(session) == "GET"
        assert _last_url(session).endswith("/namespaces/d/tables/events")
        assert _last_call(session).kwargs["params"] == {"snapshots": "refs"}

    def test_commit_table(self):
        resp = {"metadata-location": "s3://x/2.json", "metadata": {}}
        session = fake_session([FakeResponse(200, json_body=resp)])
        adapter = _adapter_with(session)
        updates = [{"action": "set-properties", "updates": {"a": "b"}}]
        out = adapter.execute(
            "supabase.commit_iceberg_table",
            {
                "bucket": "wh",
                "namespace": "d",
                "table": "events",
                "updates": updates,
                "idempotency_key": "c1",
            },
            _credentials(),
        )
        assert out["table"]["metadata-location"] == "s3://x/2.json"
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/namespaces/d/tables/events")
        assert _last_headers(session)["Idempotency-Key"] == "c1"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "requirements": [],
            "updates": updates,
        }

    def test_commit_requires_updates(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.commit_iceberg_table",
                {"bucket": "wh", "namespace": "d", "table": "t", "updates": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_drop_table_with_purge(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.drop_iceberg_table",
            {"bucket": "wh", "namespace": "d", "table": "events", "purge": True},
            _credentials(),
        )
        assert _last_method(session) == "DELETE"
        assert _last_call(session).kwargs["params"] == {"purgeRequested": "true"}
        assert "data" not in _last_call(session).kwargs

    def test_table_name_traversal_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.get_iceberg_table",
                {"bucket": "wh", "namespace": "d", "table": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- vector buckets ----------------------------------------------------------


class TestVectorBuckets:
    def test_list_buckets(self):
        body = {"vectorBuckets": [{"vectorBucketName": "emb"}], "nextToken": "t2"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_vector_buckets",
            {"prefix": "e", "max_results": 10, "next_token": "t1"},
            _credentials(),
        )
        assert out == {"buckets": [{"vectorBucketName": "emb"}], "next_token": "t2"}
        assert _last_method(session) == "POST"
        assert _last_url(session).endswith("/storage/v1/vector/ListVectorBuckets")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "maxResults": 10,
            "nextToken": "t1",
            "prefix": "e",
        }

    def test_create_get_delete_bucket(self):
        session = fake_session(
            [
                FakeResponse(200),
                FakeResponse(
                    200, json_body={"vectorBucket": {"vectorBucketName": "e"}}
                ),
                FakeResponse(200),
            ]
        )
        adapter = _adapter_with(session)
        assert adapter.execute(
            "supabase.create_vector_bucket", {"name": "e"}, _credentials()
        ) == {"created": True}
        out = adapter.execute(
            "supabase.get_vector_bucket", {"bucket": "e"}, _credentials()
        )
        assert out["bucket"]["vectorBucketName"] == "e"
        adapter.execute(
            "supabase.delete_vector_bucket", {"bucket": "e"}, _credentials()
        )
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls[0].endswith("/vector/CreateVectorBucket")
        assert urls[1].endswith("/vector/GetVectorBucket")
        assert urls[2].endswith("/vector/DeleteVectorBucket")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "vectorBucketName": "e"
        }


class TestVectorIndexes:
    def test_list_indexes(self):
        body = {"indexes": [{"indexName": "docs"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_vector_indexes", {"bucket": "e"}, _credentials()
        )
        assert out == {"indexes": [{"indexName": "docs"}], "next_token": ""}
        assert _last_url(session).endswith("/vector/ListIndexes")

    def test_create_index(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "supabase.create_vector_index",
            {
                "bucket": "e",
                "index": "docs",
                "dimension": 3,
                "distance_metric": "cosine",
                "non_filterable_metadata_keys": ["raw"],
            },
            _credentials(),
        )
        assert _last_url(session).endswith("/vector/CreateIndex")
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "vectorBucketName": "e",
            "indexName": "docs",
            "dataType": "float32",
            "dimension": 3,
            "distanceMetric": "cosine",
            "metadataConfiguration": {"nonFilterableMetadataKeys": ["raw"]},
        }

    def test_get_and_delete_index(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"index": {"dimension": 3}}),
                FakeResponse(200),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_vector_index",
            {"bucket": "e", "index": "docs"},
            _credentials(),
        )
        assert out["index"]["dimension"] == 3
        adapter.execute(
            "supabase.delete_vector_index",
            {"bucket": "e", "index": "docs"},
            _credentials(),
        )
        assert _last_url(session).endswith("/vector/DeleteIndex")


class TestVectorData:
    def test_put_vectors_wraps_float32(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.put_vectors",
            {
                "bucket": "e",
                "index": "docs",
                "vectors": [{"key": "d1", "data": [0.1, 0.2], "metadata": {"t": "a"}}],
            },
            _credentials(),
        )
        assert out == {"written": 1}
        assert _last_url(session).endswith("/vector/PutVectors")
        assert json.loads(_last_call(session).kwargs["data"])["vectors"] == [
            {"key": "d1", "data": {"float32": [0.1, 0.2]}, "metadata": {"t": "a"}}
        ]

    def test_put_vectors_requires_data(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.put_vectors",
                {"bucket": "e", "index": "docs", "vectors": [{"key": "d1"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_vectors(self):
        session = fake_session(
            [FakeResponse(200, json_body={"vectors": [{"key": "a"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.get_vectors",
            {"bucket": "e", "index": "docs", "keys": ["a"], "return_metadata": True},
            _credentials(),
        )
        assert out["vectors"] == [{"key": "a"}]
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "vectorBucketName": "e",
            "indexName": "docs",
            "keys": ["a"],
            "returnMetadata": True,
        }

    def test_list_vectors_segments(self):
        body = {"vectors": [{"key": "a"}], "nextToken": "n"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.list_vectors",
            {"bucket": "e", "index": "docs", "segment_count": 4, "segment_index": 1},
            _credentials(),
        )
        assert out == {"vectors": [{"key": "a"}], "next_token": "n"}
        sent = json.loads(_last_call(session).kwargs["data"])
        assert sent["segmentCount"] == 4 and sent["segmentIndex"] == 1
        assert _last_url(session).endswith("/vector/ListVectors")

    def test_query_vectors(self):
        body = {"vectors": [{"key": "a", "distance": 0.1}], "distanceMetric": "cosine"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.query_vectors",
            {
                "bucket": "e",
                "index": "docs",
                "query_vector": [0.1, 0.2],
                "top_k": 5,
                "filter": {"t": {"$eq": "a"}},
                "return_distance": True,
            },
            _credentials(),
        )
        assert out["distance_metric"] == "cosine"
        assert out["vectors"][0]["key"] == "a"
        assert json.loads(_last_call(session).kwargs["data"]) == {
            "vectorBucketName": "e",
            "indexName": "docs",
            "queryVector": {"float32": [0.1, 0.2]},
            "topK": 5,
            "filter": {"t": {"$eq": "a"}},
            "returnDistance": True,
        }

    def test_delete_vectors(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "supabase.delete_vectors",
            {"bucket": "e", "index": "docs", "keys": ["a", "b"]},
            _credentials(),
        )
        assert out == {"deleted": 2}
        assert _last_url(session).endswith("/vector/DeleteVectors")

    def test_delete_vectors_requires_keys(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "supabase.delete_vectors",
                {"bucket": "e", "index": "docs", "keys": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
