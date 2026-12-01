"""Tests for the 1Password Connect adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import MAX_FILE_CONTENT_BYTES, OnePasswordAdapter
from capabilities import CAPABILITIES


CONNECT_URL = "http://op-connect.test:8080"
INLINE_QUERY = {"inline_files": "true", "inline_content": "true"}


def _adapter_with(session) -> OnePasswordAdapter:
    adapter = OnePasswordAdapter(connect_url=CONNECT_URL)
    bound = session
    adapter._http_factory = lambda base_url: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK"}
    base.update(overrides)
    return base


# ---- health -----------------------------------------------------------------


class TestHealth:
    def test_health(self):
        session = fake_session([FakeResponse(200, text=".")])
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.health", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/heartbeat"
        assert "Authorization" not in (call.kwargs.get("headers") or {})
        assert result == {"ok": True}


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "v1"}])])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "one_password.list_vaults"
        session.request.assert_called_once()
        call = session.request.call_args
        assert call.args == ("GET", f"{CONNECT_URL}/v1/vaults")
        assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "one_password.list_vaults"
        )
        assert not cap.get("destructive")


class TestServerMonitoring:
    def test_server_health(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "1Password Connect API",
                        "version": "1.7.2",
                        "dependencies": [
                            {"service": "sync", "status": "TOKEN_NEEDED"},
                            {
                                "service": "sqlite",
                                "status": "ACTIVE",
                                "message": "Connected to ~/1password.sqlite",
                            },
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.get_server_health", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/health"
        assert "Authorization" not in (call.kwargs.get("headers") or {})
        assert result["version"] == "1.7.2"
        assert result["dependencies"][0] == {
            "service": "sync",
            "status": "TOKEN_NEEDED",
            "message": None,
        }
        assert result["dependencies"][1]["status"] == "ACTIVE"

    def test_metrics_returns_text(self):
        text = "# HELP go_goroutines Goroutines.\ngo_goroutines 12\n"
        session = fake_session([FakeResponse(200, text=text)])
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.get_metrics", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/metrics"
        assert "Authorization" not in (call.kwargs.get("headers") or {})
        assert result == {"metrics": text}


class TestActivity:
    def _request(self, n: int) -> dict:
        return {
            "requestId": f"r{n}",
            "timestamp": "2026-10-01T12:00:00Z",
            "action": "READ",
            "result": "SUCCESS",
            "actor": {
                "id": "act1",
                "account": "acc1",
                "jti": "tok1",
                "userAgent": "constellation",
                "requestIp": "10.0.0.5",
            },
            "resource": {
                "type": "ITEM",
                "vault": {"id": "v1"},
                "item": {"id": "i1"},
                "itemVersion": 3,
            },
        }

    def test_list_activity_defaults(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[self._request(1)],
                    headers={"Content-Range": "1-1/1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.list_activity", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/v1/activity"
        assert call.kwargs["params"] == {"limit": 50, "offset": 0}
        assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"
        entry = result["requests"][0]
        assert entry["request_id"] == "r1"
        assert entry["actor"]["token_id"] == "tok1"
        assert entry["actor"]["request_ip"] == "10.0.0.5"
        assert entry["resource"] == {
            "type": "ITEM",
            "vault_id": "v1",
            "item_id": "i1",
            "item_version": 3,
        }
        assert result["content_range"] == "1-1/1"
        assert "next_offset" not in result

    def test_list_activity_full_page_sets_next_offset(self):
        session = fake_session(
            [FakeResponse(200, json_body=[self._request(1), self._request(2)])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_activity", {"limit": 2, "offset": 4}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {"limit": 2, "offset": 4}
        assert result["next_offset"] == 6

    def test_list_activity_reads_actor_ip_alias(self):
        req = self._request(1)
        req["actor"].pop("requestIp")
        req["actor"]["ip"] = "10.0.0.9"
        session = fake_session([FakeResponse(200, json_body=[req])])
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.list_activity", {}, _credentials())
        assert result["requests"][0]["actor"]["request_ip"] == "10.0.0.9"

    @pytest.mark.parametrize(
        "params", [{"limit": 0}, {"offset": -1}, {"limit": "many"}]
    )
    def test_list_activity_rejects_bad_paging(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("one_password.list_activity", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- list / get vaults -----------------------------------------------------


class TestVaults:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "v1",
                            "name": "Personal",
                            "description": "",
                            "type": "PERSONAL",
                            "items": 42,
                            "createdAt": "2024-01-01T00:00:00Z",
                            "updatedAt": "2026-04-23T12:00:00Z",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("one_password.list_vaults", {}, _credentials())
        assert result["vaults"][0]["name"] == "Personal"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_list_max_results_caps_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": f"v{i}", "name": f"Vault {i}"} for i in range(5)],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_vaults", {"max_results": 2}, _credentials()
        )
        assert len(result["vaults"]) == 2
        assert result["total_available"] == 5
        assert result["truncated"] is True

    def test_list_filter_passed(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.list_vaults", {"filter": 'name eq "Work"'}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1] == f"{CONNECT_URL}/v1/vaults"
        assert call.kwargs["params"] == {"filter": 'name eq "Work"'}

    def test_get_vault(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "v1", "name": "Work", "items": 17},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.get_vault", {"vault_id": "v1"}, _credentials()
        )
        assert result["vault"]["name"] == "Work"


# ---- list / get items ------------------------------------------------------


class TestItems:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "i1",
                            "title": "GitHub",
                            "category": "LOGIN",
                            "vault": {"id": "v1"},
                            "tags": ["dev"],
                            "version": 3,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_items", {"vault_id": "v1"}, _credentials()
        )
        assert result["items"][0]["title"] == "GitHub"
        assert result["items"][0]["vault_id"] == "v1"
        # list view should NOT include fields.
        assert "fields" not in result["items"][0]

    def test_list_max_results_caps_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": f"i{i}", "title": f"Item {i}", "vault": {"id": "v1"}}
                        for i in range(4)
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_items",
            {"vault_id": "v1", "max_results": 2},
            _credentials(),
        )
        assert len(result["items"]) == 2
        assert result["total_available"] == 4
        assert result["truncated"] is True

    def test_filter_passed(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.list_items",
            {"vault_id": "v1", "filter": 'title eq "X"'},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"]["filter"] == 'title eq "X"'

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "i1",
                        "title": "GitHub",
                        "category": "LOGIN",
                        "vault": {"id": "v1"},
                        "version": 3,
                        "fields": [
                            {
                                "id": "username",
                                "label": "username",
                                "type": "STRING",
                                "purpose": "USERNAME",
                                "value": "alice",
                            },
                            {
                                "id": "password",
                                "label": "password",
                                "type": "CONCEALED",
                                "purpose": "PASSWORD",
                                "value": "s3cret",
                            },
                        ],
                        "urls": [{"href": "https://github.com", "primary": True}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.get_item",
            {"vault_id": "v1", "item_id": "i1"},
            _credentials(),
        )
        # full view includes fields.
        assert len(result["item"]["fields"]) == 2
        assert result["item"]["fields"][1]["purpose"] == "PASSWORD"


# ---- create / update / delete ----------------------------------------------


class TestCreate:
    def test_minimal(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "newid",
                        "title": "GitHub",
                        "category": "LOGIN",
                        "vault": {"id": "v1"},
                        "version": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.create_item",
            {
                "vault_id": "v1",
                "title": "GitHub",
                "category": "LOGIN",
            },
            _credentials(),
        )
        assert result["item"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["title"] == "GitHub"
        assert body["category"] == "LOGIN"

    def test_with_fields_and_urls(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "x", "vault": {"id": "v1"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.create_item",
            {
                "vault_id": "v1",
                "title": "GH",
                "category": "LOGIN",
                "tags": ["dev"],
                "urls": [
                    "https://github.com",
                    {"href": "https://api.github.com", "label": "API"},
                ],
                "fields": [
                    {
                        "label": "username",
                        "type": "STRING",
                        "purpose": "USERNAME",
                        "value": "alice",
                    },
                    {
                        "label": "password",
                        "type": "CONCEALED",
                        "purpose": "PASSWORD",
                        "value": "s3cret",
                    },
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["tags"] == ["dev"]
        assert body["urls"][0]["primary"] is True
        assert body["urls"][1]["label"] == "API"
        assert body["fields"][0]["purpose"] == "USERNAME"


class TestUpdate:
    def test_full_replace(self):
        # First call: GET existing. Second call: PUT.
        existing = {
            "id": "i1",
            "title": "Old",
            "category": "LOGIN",
            "vault": {"id": "v1"},
            "version": 5,
            "fields": [{"label": "username", "type": "STRING", "value": "a"}],
        }
        updated = {**existing, "title": "New", "version": 6}
        session = fake_session(
            [
                FakeResponse(200, json_body=existing),
                FakeResponse(200, json_body=updated),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.update_item",
            {
                "vault_id": "v1",
                "item_id": "i1",
                "title": "New",
            },
            _credentials(),
        )
        assert result["item"]["title"] == "New"
        # PUT body should preserve version + replace title.
        put_body = session.request.call_args.kwargs["json"]
        assert put_body["title"] == "New"
        assert put_body["version"] == 5  # original version sent for OCC


class TestDelete:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.delete_item",
            {"vault_id": "v1", "item_id": "i1"},
            _credentials(),
        )
        assert result == {"deleted": True, "item_id": "i1"}


class TestPatch:
    def test_patch_sends_json_patch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "i1",
                        "title": "Renamed",
                        "vault": {"id": "v1"},
                        "fields": [{"id": "password", "type": "CONCEALED"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.patch_item",
            {
                "vault_id": "v1",
                "item_id": "i1",
                "operations": [
                    {"op": "replace", "path": "/title", "value": "Renamed"},
                    {"op": "remove", "path": "/fields/old", "value": "ignored"},
                ],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{CONNECT_URL}/v1/vaults/v1/items/i1"
        assert call.kwargs["json"] == [
            {"op": "replace", "path": "/title", "value": "Renamed"},
            {"op": "remove", "path": "/fields/old"},
        ]
        assert result["item"]["title"] == "Renamed"
        assert result["item"]["fields"][0]["id"] == "password"

    @pytest.mark.parametrize(
        "operations",
        [
            [],
            "replace",
            [{"op": "move", "path": "/title", "value": "x"}],
            [{"op": "replace", "path": "title", "value": "x"}],
            [{"op": "add", "path": "/tags"}],
        ],
    )
    def test_invalid_operations_rejected(self, operations):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.patch_item",
                {"vault_id": "v1", "item_id": "i1", "operations": operations},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_ids_are_escaped_into_one_segment(self):
        session = fake_session([FakeResponse(200, json_body={"id": "i1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.patch_item",
            {
                "vault_id": "../v2",
                "item_id": "i1?x=1",
                "operations": [{"op": "replace", "path": "/title", "value": "x"}],
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{CONNECT_URL}/v1/vaults/..%2Fv2/items/i1%3Fx%3D1"


class TestFiles:
    def test_list_files(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "f1",
                            "name": "key.pem",
                            "size": 1024,
                            "section": {"id": "s1"},
                            "content_path": "/v1/vaults/v1/items/i1/files/f1/content",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_item_files",
            {"vault_id": "v1", "item_id": "i1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/v1/vaults/v1/items/i1/files"
        assert call.kwargs["params"] == {}
        assert result == {
            "files": [
                {
                    "id": "f1",
                    "name": "key.pem",
                    "size": 1024,
                    "section_id": "s1",
                    "content_path": "/v1/vaults/v1/items/i1/files/f1/content",
                }
            ]
        }

    def test_list_files_inline_content(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body=[{"id": "f1", "name": "a.txt", "content": "aGk="}]
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.list_item_files",
            {"vault_id": "v1", "item_id": "i1", "inline_content": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == INLINE_QUERY
        assert result["files"][0]["content"] == "aGk="

    def test_get_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "f1",
                        "name": "a.txt",
                        "size": 2,
                        "content": "aGk=",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.get_item_file",
            {
                "vault_id": "v1",
                "item_id": "i1",
                "file_id": "f1",
                "inline_content": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{CONNECT_URL}/v1/vaults/v1/items/i1/files/f1"
        assert call.kwargs["params"] == INLINE_QUERY
        assert result["file"]["content"] == "aGk="
        assert result["file"]["size"] == 2

    def test_get_file_too_large_to_inline(self):
        session = fake_session([FakeResponse(413, text="file too large")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.get_item_file",
                {
                    "vault_id": "v1",
                    "item_id": "i1",
                    "file_id": "f1",
                    "inline_content": True,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_file_content(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"\x00secret",
                    headers={
                        "Content-Type": "application/octet-stream",
                        "Content-Length": "7",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "one_password.get_item_file_content",
            {"vault_id": "v1", "item_id": "i1", "file_id": "f/1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert (
            call.args[1] == f"{CONNECT_URL}/v1/vaults/v1/items/i1/files/f%2F1/content"
        )
        assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"
        assert result == {
            "file_id": "f/1",
            "size": 7,
            "content_type": "application/octet-stream",
            "content": "AHNlY3JldA==",
        }

    @pytest.mark.parametrize(
        "headers,content",
        [
            ({"Content-Length": str(MAX_FILE_CONTENT_BYTES + 1)}, b""),
            ({}, b"x" * (MAX_FILE_CONTENT_BYTES + 1)),
        ],
    )
    def test_get_file_content_over_cap(self, headers, content):
        session = fake_session([FakeResponse(200, content=content, headers=headers)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.get_item_file_content",
                {"vault_id": "v1", "item_id": "i1", "file_id": "f1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_file_content_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"status": 404, "message": "file not found"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.get_item_file_content",
                {"vault_id": "v1", "item_id": "i1", "file_id": "f1"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_get_file_requires_file_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.get_item_file",
                {"vault_id": "v1", "item_id": "i1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestPathEscaping:
    @pytest.mark.parametrize(
        "capability,params,suffix",
        [
            ("one_password.get_vault", {"vault_id": "../x"}, "/v1/vaults/..%2Fx"),
            (
                "one_password.list_items",
                {"vault_id": "v1/../x"},
                "/v1/vaults/v1%2F..%2Fx/items",
            ),
            (
                "one_password.get_item",
                {"vault_id": "v1", "item_id": "../../activity"},
                "/v1/vaults/v1/items/..%2F..%2Factivity",
            ),
            (
                "one_password.delete_item",
                {"vault_id": "v1", "item_id": "i1?x=1"},
                "/v1/vaults/v1/items/i1%3Fx%3D1",
            ),
            (
                "one_password.list_item_files",
                {"vault_id": "v1", "item_id": "i1#x"},
                "/v1/vaults/v1/items/i1%23x/files",
            ),
            (
                "one_password.get_item_file",
                {"vault_id": "v1", "item_id": "i1", "file_id": "../x"},
                "/v1/vaults/v1/items/i1/files/..%2Fx",
            ),
        ],
    )
    def test_ids_stay_one_segment(self, capability, params, suffix):
        body = [] if capability.startswith("one_password.list") else {"id": "x"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        adapter.execute(capability, params, _credentials())
        call = session.request.call_args
        assert call.args[1] == f"{CONNECT_URL}{suffix}"
        assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"

    @pytest.mark.parametrize(
        "params",
        [
            {"vault_id": "v1", "item_id": ".."},
            {"vault_id": "..", "item_id": "i1"},
            {"vault_id": ".", "item_id": "i1"},
        ],
    )
    def test_delete_rejects_dot_segments(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("one_password.delete_item", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_escapes_path_but_keeps_body_vault_id(self):
        session = fake_session([FakeResponse(200, json_body={"id": "i1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.create_item",
            {"vault_id": "../x", "title": "t", "category": "LOGIN"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{CONNECT_URL}/v1/vaults/..%2Fx/items"
        assert call.kwargs["json"]["vault"] == {"id": "../x"}

    def test_update_escapes_both_requests(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "i/1", "version": 1}),
                FakeResponse(200, json_body={"id": "i/1"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.update_item",
            {"vault_id": "v1", "item_id": "i/1", "title": "t"},
            _credentials(),
        )
        urls = [c.args[1] for c in session.request.call_args_list]
        assert urls == [f"{CONNECT_URL}/v1/vaults/v1/items/i%2F1"] * 2


# ---- Auth / config ---------------------------------------------------------


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "one_password.list_vaults", {}, {"connect_url": CONNECT_URL}
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_connect_url(self):
        adapter = OnePasswordAdapter()  # no env var, no override
        adapter._http_factory = lambda base_url: HTTPClient(base_url=base_url)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("one_password.list_vaults", {}, {"access_token": "X"})
        assert exc.value.code == BAD_REQUEST

    def test_credentials_url_overrides_default(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "one_password.list_vaults",
            {},
            {"access_token": "TOK", "connect_url": "http://other.test:9999"},
        )
        url = session.request.call_args.args[1]
        assert url.startswith("http://other.test:9999/")
