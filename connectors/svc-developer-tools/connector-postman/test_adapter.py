"""Tests for the Postman adapter. Mocks requests.Session.request."""

import pytest
from unittest.mock import patch

from adapter import PostmanAdapter
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)


CREDS = {"api_key": "PMAK-aaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.text = text
        self.content = b"content" if json_data else b""
        self.headers = headers or {}

    def json(self):
        return self._json


def _make_adapter() -> PostmanAdapter:
    a = PostmanAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


class TestAuthHeader:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sends_x_api_key_header(self, mock_request):
        mock_request.return_value = MockResponse(200, {"user": {"id": 1}})
        self.adapter.execute("postman.get_me", {}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["X-Api-Key"] == CREDS["api_key"]

    def test_missing_api_key_credential(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestGetMe:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_user(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "user": {
                    "id": 42,
                    "username": "alice",
                    "email": "alice@example.com",
                    "fullName": "Alice Q.",
                    "teamId": 7,  # should be dropped
                }
            },
        )
        result = self.adapter.execute("postman.get_me", {}, CREDS)
        assert result["user"]["username"] == "alice"
        assert result["user"]["email"] == "alice@example.com"
        assert "teamId" not in result["user"]


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_probes_me_once(self, mock_request):
        mock_request.return_value = MockResponse(200, {"user": {"id": 1}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "postman.get_me"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.getpostman.com/me"

    @patch("adapter.requests.Session.request")
    def test_verify_401_no_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"error": {"name": "AuthError"}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "postman.get_me")
        assert not cap.get("destructive")


class TestListWorkspaces:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_workspaces(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "workspaces": [
                    {
                        "id": "ws-1",
                        "name": "Team Workspace",
                        "type": "team",
                        "visibility": "private",
                    }
                ]
            },
        )
        result = self.adapter.execute("postman.list_workspaces", {}, CREDS)
        assert len(result["workspaces"]) == 1
        assert result["workspaces"][0]["name"] == "Team Workspace"

    @patch("adapter.requests.Session.request")
    def test_filters_by_type(self, mock_request):
        mock_request.return_value = MockResponse(200, {"workspaces": []})
        self.adapter.execute("postman.list_workspaces", {"type": "team"}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"type": "team"}


class TestGetWorkspace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_workspace(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"workspace": {"id": "ws-1", "name": "Team", "collections": []}},
        )
        result = self.adapter.execute(
            "postman.get_workspace", {"workspace_id": "ws-1"}, CREDS
        )
        assert result["workspace"]["id"] == "ws-1"

    def test_missing_workspace_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.get_workspace", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateWorkspace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_workspace(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"workspace": {"id": "ws-2", "name": "New"}}
        )
        result = self.adapter.execute(
            "postman.create_workspace",
            {"name": "New", "type": "personal", "description": "desc"},
            CREDS,
        )
        assert result["workspace"]["id"] == "ws-2"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["workspace"]["name"] == "New"
        assert kwargs["json"]["workspace"]["description"] == "desc"

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.create_workspace", {"type": "team"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteWorkspace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_workspace(self, mock_request):
        mock_request.return_value = MockResponse(200, {"workspace": {"id": "ws-1"}})
        result = self.adapter.execute(
            "postman.delete_workspace",
            {"workspace_id": "ws-1"},
            CREDS,
        )
        assert result["workspace"]["id"] == "ws-1"


class TestCollections:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_collections(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "collections": [
                    {
                        "id": "c-1",
                        "uid": "1234-c-1",
                        "name": "Users API",
                        "owner": "1234",
                        "createdAt": "2026-01-01",
                        "updatedAt": "2026-01-02",
                        "fork": None,
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "postman.list_collections", {"workspace": "ws-1"}, CREDS
        )
        assert result["collections"][0]["uid"] == "1234-c-1"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["workspace"] == "ws-1"

    @patch("adapter.requests.Session.request")
    def test_list_collections_accepts_workspace_id_alias(self, mock_request):
        mock_request.return_value = MockResponse(200, {"collections": []})
        self.adapter.execute(
            "postman.list_collections", {"workspace_id": "ws-1"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["workspace"] == "ws-1"

    @patch("adapter.requests.Session.request")
    def test_get_collection(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"collection": {"info": {"name": "X"}, "item": []}}
        )
        result = self.adapter.execute(
            "postman.get_collection", {"collection_uid": "1234-c-1"}, CREDS
        )
        assert result["collection"]["info"]["name"] == "X"

    @patch("adapter.requests.Session.request")
    def test_create_collection(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"collection": {"id": "c-2", "uid": "1234-c-2", "name": "New"}},
        )
        coll = {
            "info": {
                "name": "New",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            },
            "item": [],
        }
        result = self.adapter.execute(
            "postman.create_collection",
            {"workspace_id": "ws-1", "collection": coll},
            CREDS,
        )
        assert result["collection"]["uid"] == "1234-c-2"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["workspace"] == "ws-1"
        assert kwargs["json"]["collection"]["info"]["name"] == "New"

    def test_create_collection_rejects_non_object(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.create_collection",
                {"workspace_id": "ws-1", "collection": "not an object"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_collection(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"collection": {"id": "c-1", "uid": "1234-c-1", "name": "X"}}
        )
        result = self.adapter.execute(
            "postman.update_collection",
            {"collection_uid": "1234-c-1", "collection": {"info": {"name": "X"}}},
            CREDS,
        )
        assert result["collection"]["uid"] == "1234-c-1"

    @patch("adapter.requests.Session.request")
    def test_delete_collection_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"collection": {"id": "c-1", "uid": "1234-c-1"}}
        )
        result = self.adapter.execute(
            "postman.delete_collection",
            {"collection_uid": "1234-c-1"},
            CREDS,
        )
        assert result["collection"]["uid"] == "1234-c-1"

    @patch("adapter.requests.Session.request")
    def test_fork_collection(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "collection": {
                    "id": "c-2",
                    "uid": "1234-c-2",
                    "name": "Forked",
                    "fork": {"label": "v2"},
                }
            },
        )
        result = self.adapter.execute(
            "postman.fork_collection",
            {
                "collection_uid": "1234-c-1",
                "workspace_id": "ws-1",
                "label": "v2",
            },
            CREDS,
        )
        assert result["collection"]["fork"]["label"] == "v2"


class TestEnvironments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_environments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "environments": [
                    {
                        "id": "e-1",
                        "uid": "1234-e-1",
                        "name": "prod",
                        "owner": "1234",
                        "createdAt": "2026-01-01",
                    }
                ]
            },
        )
        result = self.adapter.execute("postman.list_environments", {}, CREDS)
        assert result["environments"][0]["uid"] == "1234-e-1"

    @patch("adapter.requests.Session.request")
    def test_get_environment_strips_secret_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "environment": {
                    "name": "prod",
                    "values": [
                        {
                            "key": "host",
                            "value": "https://api.example.com",
                            "type": "default",
                            "enabled": True,
                        },
                        {
                            "key": "token",
                            "value": "super-secret",
                            "type": "secret",
                            "enabled": True,
                        },
                    ],
                }
            },
        )
        result = self.adapter.execute(
            "postman.get_environment", {"environment_uid": "1234-e-1"}, CREDS
        )
        values = result["environment"]["values"]
        assert values[0]["value"] == "https://api.example.com"
        # secret entries must have `value` stripped
        assert "value" not in values[1]
        assert values[1]["key"] == "token"
        assert values[1]["type"] == "secret"

    @patch("adapter.requests.Session.request")
    def test_update_environment(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"environment": {"id": "e-1", "uid": "1234-e-1", "name": "prod"}},
        )
        result = self.adapter.execute(
            "postman.update_environment",
            {
                "environment_uid": "1234-e-1",
                "environment": {
                    "name": "prod",
                    "values": [{"key": "x", "value": "y"}],
                },
            },
            CREDS,
        )
        assert result["environment"]["uid"] == "1234-e-1"

    def test_update_environment_requires_name_and_values(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.update_environment",
                {"environment_uid": "1234-e-1", "environment": {"name": "x"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestApis:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_apis(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"apis": [{"id": "a-1", "name": "Users"}]}
        )
        result = self.adapter.execute(
            "postman.list_apis", {"workspaceId": "ws-1"}, CREDS
        )
        assert result["apis"][0]["id"] == "a-1"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["workspaceId"] == "ws-1"

    def test_list_apis_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.list_apis", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_api_with_include_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"api": {"id": "a-1", "versions": []}}
        )
        self.adapter.execute(
            "postman.get_api",
            {"api_id": "a-1", "include": ["versions", "schemas"]},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["include"] == "versions,schemas"


class TestMonitorsAndMocks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_monitors(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "monitors": [
                    {
                        "id": "m-1",
                        "uid": "1234-m-1",
                        "name": "nightly",
                        "owner": "1234",
                        "collectionUid": "1234-c-1",
                        "environmentUid": "1234-e-1",
                    }
                ]
            },
        )
        result = self.adapter.execute("postman.list_monitors", {}, CREDS)
        assert result["monitors"][0]["uid"] == "1234-m-1"

    @patch("adapter.requests.Session.request")
    def test_run_monitor(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"run": {"id": "run-1", "status": "initialized", "info": "ok"}}
        )
        result = self.adapter.execute(
            "postman.run_monitor", {"monitor_uid": "1234-m-1"}, CREDS
        )
        assert result["run"]["id"] == "run-1"

    @patch("adapter.requests.Session.request")
    def test_list_mocks(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "mocks": [
                    {
                        "id": "mk-1",
                        "uid": "1234-mk-1",
                        "name": "users-mock",
                        "collection": "1234-c-1",
                        "environment": "1234-e-1",
                        "mockUrl": "https://mock.example.com",
                    }
                ]
            },
        )
        result = self.adapter.execute("postman.list_mocks", {}, CREDS)
        assert result["mocks"][0]["mockUrl"] == "https://mock.example.com"


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.list_workspaces", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.list_workspaces", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.get_workspace", {"workspace_id": "missing"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.list_workspaces", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_retryable_upstream(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.list_workspaces", {}, CREDS)
        assert exc.value.retryable is True


BASE = "https://api.getpostman.com"
COL = "1234-c-1"
ENV = "1234-e-1"
MOCK = "1234-mk-1"
MON = "1234-m-1"

# (capability, params, upstream json, method, path, query, body, result key, value)
ROUTES = [
    # Workspaces
    (
        "postman.update_workspace",
        {"workspace_id": "ws-1", "name": "Renamed", "about": "Short"},
        {"workspace": {"id": "ws-1"}},
        "PUT",
        "/workspaces/ws-1",
        None,
        {"workspace": {"name": "Renamed", "about": "Short"}},
        "workspace",
        {"id": "ws-1"},
    ),
    (
        "postman.list_workspace_role_types",
        {},
        {"roles": {"workspace": [{"id": "1"}]}},
        "GET",
        "/workspaces-roles",
        None,
        None,
        "roles",
        {"workspace": [{"id": "1"}]},
    ),
    (
        "postman.get_workspace_roles",
        {"workspace_id": "ws-1", "include": "scim"},
        {"roles": [{"id": "3"}]},
        "GET",
        "/workspaces/ws-1/roles",
        {"include": "scim"},
        None,
        "roles",
        [{"id": "3"}],
    ),
    (
        "postman.list_workspace_activities",
        {"workspace_id": "ws-1", "user_id": 7, "limit": 5, "cursor": "abc"},
        {"data": [{"action": "update"}], "meta": {"nextCursor": "n"}},
        "GET",
        "/workspaces/ws-1/activities",
        {"userId": 7, "limit": 5, "cursor": "abc"},
        None,
        "activities",
        [{"action": "update"}],
    ),
    (
        "postman.list_workspace_updates",
        {"workspace_id": "ws-1", "category": "bug_fix"},
        {"data": [{"id": 1}]},
        "GET",
        "/workspaces/ws-1/updates",
        {"category": "bug_fix"},
        None,
        "updates",
        [{"id": 1}],
    ),
    (
        "postman.get_workspace_update",
        {"workspace_id": "ws-1", "update_id": 9},
        {"id": 9, "topic": "T"},
        "GET",
        "/workspaces/ws-1/updates/9",
        None,
        None,
        "update",
        {"id": 9, "topic": "T"},
    ),
    (
        "postman.create_workspace_update",
        {
            "workspace_id": "ws-1",
            "topic": "T",
            "description": "D",
            "category": "announcement",
        },
        {"id": 9},
        "POST",
        "/workspaces/ws-1/updates",
        None,
        {"topic": "T", "description": "D", "category": "announcement"},
        "update",
        {"id": 9},
    ),
    (
        "postman.update_workspace_update",
        {
            "workspace_id": "ws-1",
            "update_id": 9,
            "topic": "T",
            "description": "D",
            "category": "bug_fix",
            "is_pinned": True,
        },
        {"id": 9},
        "PATCH",
        "/workspaces/ws-1/updates/9",
        None,
        {"topic": "T", "isPinned": True},
        "update",
        {"id": 9},
    ),
    (
        "postman.delete_workspace_update",
        {"workspace_id": "ws-1", "update_id": 9},
        None,
        "DELETE",
        "/workspaces/ws-1/updates/9",
        None,
        None,
        "deleted",
        True,
    ),
    (
        "postman.transfer_workspace_element",
        {
            "workspace_id": "ws-1",
            "element_id": COL,
            "element_type": "collection",
            "target_workspace_id": "ws-2",
        },
        {"workspace": {"id": "ws-2"}},
        "POST",
        "/workspaces/ws-1/element-transfers",
        None,
        {"id": COL, "type": "collection", "to": "ws-2"},
        "workspace",
        {"id": "ws-2"},
    ),
    (
        "postman.transfer_workspace_to_team",
        {"workspace_id": "ws-1", "source_team_id": 1, "destination_team_id": 2},
        {"workspace": {"id": "ws-1"}},
        "PATCH",
        "/workspaces/ws-1/transfers",
        None,
        {"source": "1", "destination": "2"},
        "workspace",
        {"id": "ws-1"},
    ),
    (
        "postman.get_workspace_tags",
        {"workspace_id": "ws-1"},
        {"tags": [{"slug": "a"}]},
        "GET",
        "/workspaces/ws-1/tags",
        None,
        None,
        "tags",
        [{"slug": "a"}],
    ),
    (
        "postman.update_workspace_tags",
        {"workspace_id": "ws-1", "tags": ["a", "b"]},
        {"tags": [{"slug": "a"}, {"slug": "b"}]},
        "PUT",
        "/workspaces/ws-1/tags",
        None,
        {"tags": [{"slug": "a"}, {"slug": "b"}]},
        "tags",
        [{"slug": "a"}, {"slug": "b"}],
    ),
    # Collections
    (
        "postman.patch_collection",
        {"collection_uid": COL, "collection": {"info": {"name": "N"}}},
        {"collection": {"id": "c-1", "name": "N"}},
        "PATCH",
        f"/collections/{COL}",
        None,
        {"collection": {"info": {"name": "N"}}},
        "collection",
        {"id": "c-1", "name": "N"},
    ),
    (
        "postman.duplicate_collection",
        {"collection_uid": COL, "workspace_id": "ws-2", "suffix": "Copy"},
        {"task": {"id": "t-1", "status": "in-progress"}},
        "POST",
        f"/collections/{COL}/duplicates",
        None,
        {"workspace": "ws-2", "suffix": "Copy"},
        "task",
        {"id": "t-1", "status": "in-progress"},
    ),
    (
        "postman.get_collection_duplicate_task",
        {"task_id": "t-1"},
        {"task": {"id": "t-1", "status": "completed"}},
        "GET",
        "/collection-duplicate-tasks/t-1",
        None,
        None,
        "task",
        {"id": "t-1", "status": "completed"},
    ),
    (
        "postman.list_collection_forks",
        {"collection_uid": COL, "limit": 5, "direction": "asc"},
        {"data": [{"forkId": "f-1"}], "meta": {"total": 1}},
        "GET",
        f"/collections/{COL}/forks",
        {"limit": 5, "direction": "asc"},
        None,
        "forks",
        [{"forkId": "f-1"}],
    ),
    (
        "postman.list_forked_collections",
        {"cursor": "x"},
        {"data": [{"forkId": "f-1"}]},
        "GET",
        "/collections/collection-forks",
        {"cursor": "x"},
        None,
        "forks",
        [{"forkId": "f-1"}],
    ),
    (
        "postman.merge_collection_fork",
        {
            "source_collection_uid": "1234-fork",
            "destination_collection_uid": COL,
            "strategy": "deleteSource",
        },
        {"task": {"id": "t-2"}},
        "PUT",
        "/collection-merges",
        None,
        {"source": "1234-fork", "destination": COL, "strategy": "deleteSource"},
        "task",
        {"id": "t-2"},
    ),
    (
        "postman.get_collection_merge_task",
        {"task_id": "t-2"},
        {"id": "t-2", "status": "successful"},
        "GET",
        "/collection-merges-tasks/t-2",
        None,
        None,
        "task",
        {"id": "t-2", "status": "successful"},
    ),
    (
        "postman.pull_collection_changes",
        {"collection_uid": COL},
        {"collection": {"id": "c-1"}},
        "PUT",
        f"/collections/{COL}/pulls",
        None,
        None,
        "collection",
        {"id": "c-1"},
    ),
    (
        "postman.get_collection_source_status",
        {"collection_uid": COL},
        {"collection": {"isSourceAhead": True}},
        "GET",
        f"/collections/{COL}/source-status",
        None,
        None,
        "collection",
        {"isSourceAhead": True},
    ),
    (
        "postman.get_collection_update_task",
        {"task_id": "t-3"},
        {"id": "t-3", "status": "failed"},
        "GET",
        "/collection-updates-tasks/t-3",
        None,
        None,
        "task",
        {"id": "t-3", "status": "failed"},
    ),
    (
        "postman.get_collection_roles",
        {"collection_uid": COL},
        {"user": [{"id": 1, "role": "EDITOR"}]},
        "GET",
        f"/collections/{COL}/roles",
        None,
        None,
        "roles",
        {"user": [{"id": 1, "role": "EDITOR"}], "group": [], "team": []},
    ),
    (
        "postman.update_collection_roles",
        {
            "collection_uid": COL,
            "roles": [
                {
                    "op": "update",
                    "path": "/user",
                    "value": [{"id": 1, "role": "VIEWER"}],
                }
            ],
        },
        None,
        "PATCH",
        f"/collections/{COL}/roles",
        None,
        {
            "roles": [
                {
                    "op": "update",
                    "path": "/user",
                    "value": [{"id": 1, "role": "VIEWER"}],
                }
            ]
        },
        "updated",
        True,
    ),
    (
        "postman.get_collection_tags",
        {"collection_uid": COL},
        {"tags": [{"slug": "x"}]},
        "GET",
        f"/collections/{COL}/tags",
        None,
        None,
        "tags",
        [{"slug": "x"}],
    ),
    (
        "postman.update_collection_tags",
        {"collection_uid": COL, "tags": ["x"]},
        {"tags": [{"slug": "x"}]},
        "PUT",
        f"/collections/{COL}/tags",
        None,
        {"tags": [{"slug": "x"}]},
        "tags",
        [{"slug": "x"}],
    ),
    (
        "postman.list_collection_pull_requests",
        {"collection_uid": COL},
        {"data": [{"id": "pr-1"}]},
        "GET",
        f"/collections/{COL}/pull-requests",
        None,
        None,
        "pull_requests",
        [{"id": "pr-1"}],
    ),
    (
        "postman.create_collection_pull_request",
        {
            "collection_uid": "1234-fork",
            "destination_collection_uid": COL,
            "title": "Add users",
            "reviewers": [12],
        },
        {"id": "pr-1", "status": "open"},
        "POST",
        "/collections/1234-fork/pull-requests",
        None,
        {"title": "Add users", "destinationId": COL, "reviewers": ["12"]},
        "pull_request",
        {"id": "pr-1", "status": "open"},
    ),
    (
        "postman.transfer_collection_folders",
        {
            "ids": ["1234-f-1"],
            "mode": "copy",
            "target_id": COL,
            "target_model": "collection",
        },
        {"ids": ["1234-f-1"]},
        "POST",
        "/collection-folders-transfers",
        None,
        {
            "ids": ["1234-f-1"],
            "mode": "copy",
            "target": {"id": COL, "model": "collection"},
            "location": {"position": "end"},
        },
        "ids",
        ["1234-f-1"],
    ),
    (
        "postman.transfer_collection_requests",
        {
            "ids": ["1234-r-1"],
            "mode": "move",
            "target_id": "1234-f-1",
            "target_model": "folder",
            "position": "before",
            "position_id": "1234-r-2",
            "position_model": "request",
        },
        {"ids": ["1234-r-1"]},
        "POST",
        "/collection-requests-transfers",
        None,
        {
            "mode": "move",
            "location": {
                "position": "before",
                "id": "1234-r-2",
                "model": "request",
            },
        },
        "ids",
        ["1234-r-1"],
    ),
    (
        "postman.transfer_collection_responses",
        {
            "ids": ["1234-s-1"],
            "mode": "copy",
            "target_id": "1234-r-1",
            "target_model": "request",
        },
        {"ids": ["1234-s-1"]},
        "POST",
        "/collection-responses-transfers",
        None,
        {"target": {"id": "1234-r-1", "model": "request"}},
        "ids",
        ["1234-s-1"],
    ),
    # Collection items
    (
        "postman.create_collection_folder",
        {"collection_uid": COL, "name": "Users", "parent_folder_id": "f-0"},
        {"data": {"id": "f-1", "name": "Users"}},
        "POST",
        f"/collections/{COL}/folders",
        None,
        {"name": "Users", "folder": "f-0"},
        "folder",
        {"id": "f-1", "name": "Users"},
    ),
    (
        "postman.get_collection_folder",
        {"collection_uid": COL, "folder_id": "f-1", "populate": True},
        {"data": {"id": "f-1"}},
        "GET",
        f"/collections/{COL}/folders/f-1",
        {"populate": "true"},
        None,
        "folder",
        {"id": "f-1"},
    ),
    (
        "postman.update_collection_folder",
        {"collection_uid": COL, "folder_id": "f-1", "name": "Renamed"},
        {"data": {"id": "f-1", "name": "Renamed"}},
        "PUT",
        f"/collections/{COL}/folders/f-1",
        None,
        {"name": "Renamed"},
        "folder",
        {"id": "f-1", "name": "Renamed"},
    ),
    (
        "postman.delete_collection_folder",
        {"collection_uid": COL, "folder_id": "f-1"},
        {"data": {"id": "f-1"}},
        "DELETE",
        f"/collections/{COL}/folders/f-1",
        None,
        None,
        "folder",
        {"id": "f-1"},
    ),
    (
        "postman.create_collection_request",
        {
            "collection_uid": COL,
            "folder_id": "f-1",
            "request": {"name": "Get user", "method": "GET", "url": "{{base}}/u"},
        },
        {"data": {"id": "r-1"}},
        "POST",
        f"/collections/{COL}/requests",
        {"folder": "f-1"},
        {"name": "Get user", "method": "GET", "url": "{{base}}/u"},
        "request",
        {"id": "r-1"},
    ),
    (
        "postman.get_collection_request",
        {"collection_uid": COL, "request_id": "r-1", "uid": True},
        {"data": {"id": "r-1"}},
        "GET",
        f"/collections/{COL}/requests/r-1",
        {"uid": "true"},
        None,
        "request",
        {"id": "r-1"},
    ),
    (
        "postman.update_collection_request",
        {"collection_uid": COL, "request_id": "r-1", "request": {"method": "POST"}},
        {"data": {"id": "r-1", "method": "POST"}},
        "PUT",
        f"/collections/{COL}/requests/r-1",
        None,
        {"method": "POST"},
        "request",
        {"id": "r-1", "method": "POST"},
    ),
    (
        "postman.delete_collection_request",
        {"collection_uid": COL, "request_id": "r-1"},
        {"data": {"id": "r-1"}},
        "DELETE",
        f"/collections/{COL}/requests/r-1",
        None,
        None,
        "request",
        {"id": "r-1"},
    ),
    (
        "postman.create_collection_response",
        {"collection_uid": COL, "request_id": "r-1", "response": {"name": "200 OK"}},
        {"data": {"id": "s-1"}},
        "POST",
        f"/collections/{COL}/responses",
        {"request": "r-1"},
        {"name": "200 OK"},
        "response",
        {"id": "s-1"},
    ),
    (
        "postman.get_collection_response",
        {"collection_uid": COL, "response_id": "s-1"},
        {"data": {"id": "s-1"}},
        "GET",
        f"/collections/{COL}/responses/s-1",
        None,
        None,
        "response",
        {"id": "s-1"},
    ),
    (
        "postman.update_collection_response",
        {"collection_uid": COL, "response_id": "s-1", "response": {"name": "404"}},
        {"data": {"id": "s-1", "name": "404"}},
        "PUT",
        f"/collections/{COL}/responses/s-1",
        None,
        {"name": "404"},
        "response",
        {"id": "s-1", "name": "404"},
    ),
    (
        "postman.delete_collection_response",
        {"collection_uid": COL, "response_id": "s-1"},
        {"data": {"id": "s-1"}},
        "DELETE",
        f"/collections/{COL}/responses/s-1",
        None,
        None,
        "response",
        {"id": "s-1"},
    ),
    (
        "postman.resolve_comment_thread",
        {"thread_id": 44},
        None,
        "POST",
        "/comments-resolutions/44",
        None,
        None,
        "resolved",
        True,
    ),
    # Environments
    (
        "postman.create_environment",
        {
            "workspace_id": "ws-1",
            "name": "staging",
            "values": [{"key": "host", "value": "h"}],
        },
        {"environment": {"id": "e-2", "uid": "1234-e-2", "name": "staging"}},
        "POST",
        "/environments",
        {"workspace": "ws-1"},
        {"environment": {"name": "staging", "values": [{"key": "host", "value": "h"}]}},
        "environment",
        {"id": "e-2", "uid": "1234-e-2", "name": "staging"},
    ),
    (
        "postman.delete_environment",
        {"environment_uid": ENV},
        {"environment": {"id": "e-1", "uid": ENV}},
        "DELETE",
        f"/environments/{ENV}",
        None,
        None,
        "environment",
        {"id": "e-1", "uid": ENV},
    ),
    (
        "postman.list_environment_forks",
        {"environment_uid": ENV, "sort": "createdAt", "direction": "desc"},
        {"data": [{"forkName": "mine"}]},
        "GET",
        f"/environments/{ENV}/forks",
        {"sort": "createdAt", "direction": "desc"},
        None,
        "forks",
        [{"forkName": "mine"}],
    ),
    (
        "postman.fork_environment",
        {"environment_uid": ENV, "workspace_id": "ws-2", "fork_name": "mine"},
        {"environment": {"uid": "1234-e-9"}},
        "POST",
        f"/environments/{ENV}/forks",
        {"workspaceId": "ws-2"},
        {"forkName": "mine"},
        "environment",
        {"uid": "1234-e-9"},
    ),
    (
        "postman.merge_environment_fork",
        {
            "environment_uid": ENV,
            "source_environment_uid": "1234-e-9",
            "delete_source": True,
        },
        {"environment": {"uid": ENV}},
        "POST",
        f"/environments/{ENV}/merges",
        None,
        {"source": "1234-e-9", "deleteSource": True},
        "environment",
        {"uid": ENV},
    ),
    (
        "postman.pull_environment",
        {"environment_uid": "1234-e-9", "source_environment_uid": ENV},
        {"environment": {"uid": "1234-e-9"}},
        "POST",
        "/environments/1234-e-9/pulls",
        None,
        {"source": ENV},
        "environment",
        {"uid": "1234-e-9"},
    ),
    # Mocks
    (
        "postman.create_mock",
        {
            "workspace_id": "ws-1",
            "collection_uid": COL,
            "environment_uid": ENV,
            "private": True,
        },
        {"mock": {"uid": MOCK, "mockUrl": "https://x.mock.pstmn.io"}},
        "POST",
        "/mocks",
        {"workspace": "ws-1"},
        {"mock": {"collection": COL, "environment": ENV, "private": True}},
        "mock",
        {"uid": MOCK, "mockUrl": "https://x.mock.pstmn.io"},
    ),
    (
        "postman.get_mock",
        {"mock_uid": MOCK},
        {"mock": {"uid": MOCK}},
        "GET",
        f"/mocks/{MOCK}",
        None,
        None,
        "mock",
        {"uid": MOCK},
    ),
    (
        "postman.update_mock",
        {"mock_uid": MOCK, "name": "renamed", "config": {"delay": {"type": "fixed"}}},
        {"mock": {"uid": MOCK, "name": "renamed"}},
        "PUT",
        f"/mocks/{MOCK}",
        None,
        {"mock": {"name": "renamed", "config": {"delay": {"type": "fixed"}}}},
        "mock",
        {"uid": MOCK, "name": "renamed"},
    ),
    (
        "postman.delete_mock",
        {"mock_uid": MOCK},
        {"mock": {"id": "mk-1", "uid": MOCK}},
        "DELETE",
        f"/mocks/{MOCK}",
        None,
        None,
        "mock",
        {"id": "mk-1", "uid": MOCK},
    ),
    (
        "postman.list_mock_call_logs",
        {
            "mock_uid": MOCK,
            "since": "2026-01-01T00:00:00Z",
            "response_status_code": 404,
            "request_method": "GET",
        },
        {"call-logs": [{"id": "l-1"}], "meta": {"nextCursor": None}},
        "GET",
        f"/mocks/{MOCK}/call-logs",
        {
            "since": "2026-01-01T00:00:00Z",
            "responseStatusCode": 404,
            "requestMethod": "GET",
        },
        None,
        "call_logs",
        [{"id": "l-1"}],
    ),
    (
        "postman.publish_mock",
        {"mock_uid": MOCK},
        {"mock": {"id": "mk-1"}},
        "POST",
        f"/mocks/{MOCK}/publish",
        None,
        None,
        "mock",
        {"id": "mk-1"},
    ),
    (
        "postman.unpublish_mock",
        {"mock_uid": MOCK},
        {"mock": {"id": "mk-1"}},
        "DELETE",
        f"/mocks/{MOCK}/unpublish",
        None,
        None,
        "mock",
        {"id": "mk-1"},
    ),
    (
        "postman.list_mock_server_responses",
        {"mock_uid": MOCK},
        [{"id": "sr-1", "name": "Down"}],
        "GET",
        f"/mocks/{MOCK}/server-responses",
        None,
        None,
        "server_responses",
        [{"id": "sr-1", "name": "Down"}],
    ),
    (
        "postman.get_mock_server_response",
        {"mock_uid": MOCK, "server_response_id": "sr-1"},
        {"id": "sr-1", "statusCode": 503},
        "GET",
        f"/mocks/{MOCK}/server-responses/sr-1",
        None,
        None,
        "server_response",
        {"id": "sr-1", "statusCode": 503},
    ),
    (
        "postman.create_mock_server_response",
        {"mock_uid": MOCK, "name": "Down", "status_code": 503, "language": "json"},
        {"id": "sr-1"},
        "POST",
        f"/mocks/{MOCK}/server-responses",
        None,
        {"serverResponse": {"name": "Down", "statusCode": 503, "language": "json"}},
        "server_response",
        {"id": "sr-1"},
    ),
    (
        "postman.update_mock_server_response",
        {"mock_uid": MOCK, "server_response_id": "sr-1", "body": "{}"},
        {"id": "sr-1", "body": "{}"},
        "PUT",
        f"/mocks/{MOCK}/server-responses/sr-1",
        None,
        {"serverResponse": {"body": "{}"}},
        "server_response",
        {"id": "sr-1", "body": "{}"},
    ),
    (
        "postman.delete_mock_server_response",
        {"mock_uid": MOCK, "server_response_id": "sr-1"},
        {"id": "sr-1"},
        "DELETE",
        f"/mocks/{MOCK}/server-responses/sr-1",
        None,
        None,
        "server_response",
        {"id": "sr-1"},
    ),
    # Monitors
    (
        "postman.create_monitor",
        {
            "workspace_id": "ws-1",
            "name": "nightly",
            "collection_uid": COL,
            "environment_uid": ENV,
            "schedule": {"cron": "0 2 * * *", "timezone": "UTC"},
            "notification_limit": 3,
        },
        {"monitor": {"uid": MON, "name": "nightly"}},
        "POST",
        "/monitors",
        {"workspace": "ws-1"},
        {
            "monitor": {
                "name": "nightly",
                "collection": COL,
                "environment": ENV,
                "schedule": {"cron": "0 2 * * *", "timezone": "UTC"},
                "notificationLimit": 3,
            }
        },
        "monitor",
        {"uid": MON, "name": "nightly"},
    ),
    (
        "postman.get_monitor",
        {"monitor_uid": MON},
        {"monitor": {"uid": MON, "lastRun": {}}},
        "GET",
        f"/monitors/{MON}",
        None,
        None,
        "monitor",
        {"uid": MON, "lastRun": {}},
    ),
    (
        "postman.update_monitor",
        {"monitor_uid": MON, "active": False},
        {"monitor": {"uid": MON, "active": False}},
        "PUT",
        f"/monitors/{MON}",
        None,
        {"monitor": {"active": False}},
        "monitor",
        {"uid": MON, "active": False},
    ),
    (
        "postman.delete_monitor",
        {"monitor_uid": MON},
        {"monitor": {"id": "m-1", "uid": MON}},
        "DELETE",
        f"/monitors/{MON}",
        None,
        None,
        "monitor",
        {"id": "m-1", "uid": MON},
    ),
    (
        "postman.list_runner_instances",
        {"runner_id": "run-1", "limit": 10},
        {"data": [{"id": "i-1"}], "meta": {"nextCursor": "c"}},
        "GET",
        "/runners/run-1/instances",
        {"limit": 10},
        None,
        "instances",
        [{"id": "i-1"}],
    ),
    (
        "postman.get_runner_metrics",
        {"runner_id": "run-1"},
        {"queueDepth": 2},
        "GET",
        "/runners/run-1/metrics",
        None,
        None,
        "metrics",
        {"queueDepth": 2},
    ),
    # Users and groups
    (
        "postman.list_users",
        {"group_id": 5},
        {"data": [{"id": 1, "name": "A"}]},
        "GET",
        "/users",
        {"groupId": 5},
        None,
        "users",
        [{"id": 1, "name": "A"}],
    ),
    (
        "postman.get_user",
        {"user_id": 1},
        {"id": 1, "name": "A"},
        "GET",
        "/users/1",
        None,
        None,
        "user",
        {"id": 1, "name": "A"},
    ),
    (
        "postman.list_groups",
        {},
        {"data": [{"id": 5, "name": "QA"}]},
        "GET",
        "/groups",
        None,
        None,
        "groups",
        [{"id": 5, "name": "QA"}],
    ),
    (
        "postman.get_group",
        {"group_id": 5},
        {"id": 5, "members": [1]},
        "GET",
        "/groups/5",
        None,
        None,
        "group",
        {"id": 5, "members": [1]},
    ),
    # Pull requests
    (
        "postman.get_pull_request",
        {"pull_request_id": "pr-1"},
        {"id": "pr-1", "status": "open"},
        "GET",
        "/pull-requests/pr-1",
        None,
        None,
        "pull_request",
        {"id": "pr-1", "status": "open"},
    ),
    (
        "postman.update_pull_request",
        {"pull_request_id": "pr-1", "title": "T2", "reviewers": ["3"]},
        {"id": "pr-1", "title": "T2"},
        "PUT",
        "/pull-requests/pr-1",
        None,
        {"title": "T2", "reviewers": ["3"]},
        "pull_request",
        {"id": "pr-1", "title": "T2"},
    ),
    (
        "postman.review_pull_request",
        {"pull_request_id": "pr-1", "action": "decline", "comment": "No"},
        {"id": "pr-1", "status": "declined"},
        "POST",
        "/pull-requests/pr-1/tasks",
        None,
        {"action": "decline", "comment": "No"},
        "pull_request",
        {"id": "pr-1", "status": "declined"},
    ),
    # Webhooks
    (
        "postman.create_webhook",
        {"workspace_id": "ws-1", "name": "ci", "collection_uid": COL},
        {
            "webhook": {
                "id": "w-1",
                "webhookUrl": "https://newman-api.getpostman.com/run/1",
            }
        },
        "POST",
        "/webhooks",
        {"workspace": "ws-1"},
        {"webhook": {"name": "ci", "collection": COL}},
        "webhook",
        {"id": "w-1", "webhookUrl": "https://newman-api.getpostman.com/run/1"},
    ),
    # Collection access keys
    (
        "postman.delete_collection_access_key",
        {"key_id": "k-1"},
        None,
        "DELETE",
        "/collection-access-keys/k-1",
        None,
        None,
        "deleted",
        True,
    ),
    # Tags
    (
        "postman.list_tagged_entities",
        {"slug": "needs-review", "entity_type": "collection"},
        {"data": {"entities": [{"entityId": COL}]}, "meta": {"count": 1}},
        "GET",
        "/tags/needs-review/entities",
        {"entityType": "collection"},
        None,
        "entities",
        [{"entityId": COL}],
    ),
]

COMMENT_OWNERS = {
    "collection": ({}, f"/collections/{COL}/comments"),
    "folder": ({"folder_id": "f-1"}, f"/collections/{COL}/folders/f-1/comments"),
    "request": ({"request_id": "r-1"}, f"/collections/{COL}/requests/r-1/comments"),
    "response": (
        {"response_id": "s-1"},
        f"/collections/{COL}/responses/s-1/comments",
    ),
}

for _kind, (_extra, _path) in COMMENT_OWNERS.items():
    _owner = {"collection_uid": COL, **_extra}
    ROUTES += [
        (
            f"postman.list_{_kind}_comments",
            _owner,
            {"data": [{"id": 1, "body": "hi"}]},
            "GET",
            _path,
            None,
            None,
            "comments",
            [{"id": 1, "body": "hi"}],
        ),
        (
            f"postman.create_{_kind}_comment",
            {**_owner, "body": "hi", "thread_id": 7},
            {"data": {"id": 2, "threadId": 7}},
            "POST",
            _path,
            None,
            {"body": "hi", "threadId": 7},
            "comment",
            {"id": 2, "threadId": 7},
        ),
        (
            f"postman.update_{_kind}_comment",
            {**_owner, "comment_id": 2, "body": "edited"},
            {"data": {"id": 2, "body": "edited"}},
            "PUT",
            f"{_path}/2",
            None,
            {"body": "edited"},
            "comment",
            {"id": 2, "body": "edited"},
        ),
        (
            f"postman.delete_{_kind}_comment",
            {**_owner, "comment_id": 2},
            None,
            "DELETE",
            f"{_path}/2",
            None,
            None,
            "deleted",
            True,
        ),
    ]


API = "api-1"
SPEC = "spec-1"
TEAM = 42


def _r(
    cap, params, upstream, method, path, query=None, body=None, key=None, value=None
):
    return (f"postman.{cap}", params, upstream, method, path, query, body, key, value)


_A = {"api_id": API}
_S = {"spec_id": SPEC}
_SE = {"system_environment_id": "se-1"}

ROUTES += [
    # API Builder
    _r(
        "create_api",
        {"workspace_id": "ws-1", "name": "Pets", "summary": "s"},
        {"id": API, "name": "Pets"},
        "POST",
        "/apis",
        {"workspaceId": "ws-1"},
        {"name": "Pets", "summary": "s"},
        "api",
        {"id": API, "name": "Pets"},
    ),
    _r(
        "update_api",
        {**_A, "name": "Pets 2"},
        {"id": API},
        "PUT",
        f"/apis/{API}",
        None,
        {"name": "Pets 2"},
        "api",
        {"id": API},
    ),
    _r("delete_api", _A, None, "DELETE", f"/apis/{API}", key="deleted", value=True),
    _r(
        "list_api_versions",
        {**_A, "limit": 5},
        {"versions": [{"id": "v1"}], "meta": {"nextCursor": "n"}},
        "GET",
        f"/apis/{API}/versions",
        {"limit": 5},
        None,
        "versions",
        [{"id": "v1"}],
    ),
    _r(
        "get_api_version",
        {**_A, "version_id": "v1"},
        {"version": {"id": "v1"}},
        "GET",
        f"/apis/{API}/versions/v1",
        key="version",
        value={"id": "v1"},
    ),
    _r(
        "create_api_version",
        {
            **_A,
            "name": "v1",
            "schemas": [{"id": "s1"}],
            "collections": [{"id": "c1"}],
            "release_notes": "first",
        },
        {"id": "v1"},
        "POST",
        f"/apis/{API}/versions",
        None,
        {
            "name": "v1",
            "schemas": [{"id": "s1"}],
            "collections": [{"id": "c1"}],
            "releaseNotes": "first",
        },
        "version",
        {"id": "v1"},
    ),
    _r(
        "update_api_version",
        {**_A, "version_id": "v1", "name": "v1.1", "release_notes": "n"},
        {"id": "v1"},
        "PUT",
        f"/apis/{API}/versions/v1",
        None,
        {"name": "v1.1", "releaseNotes": "n"},
        "version",
        {"id": "v1"},
    ),
    _r(
        "delete_api_version",
        {**_A, "version_id": "v1"},
        None,
        "DELETE",
        f"/apis/{API}/versions/v1",
        key="deleted",
        value=True,
    ),
    _r(
        "create_api_schema",
        {**_A, "type": "openapi:3", "files": [{"path": "index.json", "content": "{}"}]},
        {"id": "s1"},
        "POST",
        f"/apis/{API}/schemas",
        None,
        {"type": "openapi:3", "files": [{"path": "index.json", "content": "{}"}]},
        "schema",
        {"id": "s1"},
    ),
    _r(
        "get_api_schema",
        {**_A, "schema_id": "s1", "bundled": True, "version_id": "v1"},
        {"id": "s1"},
        "GET",
        f"/apis/{API}/schemas/s1",
        {"bundled": "true", "versionId": "v1"},
        None,
        "schema",
        {"id": "s1"},
    ),
    _r(
        "list_api_schema_files",
        {**_A, "schema_id": "s1", "cursor": "c"},
        {"files": [{"path": "index.json"}]},
        "GET",
        f"/apis/{API}/schemas/s1/files",
        {"cursor": "c"},
        None,
        "files",
        [{"path": "index.json"}],
    ),
    _r(
        "get_api_schema_file",
        {**_A, "schema_id": "s1", "file_path": "dir/a.json"},
        {"content": "{}"},
        "GET",
        f"/apis/{API}/schemas/s1/files/dir%2Fa.json",
        key="file",
        value={"content": "{}"},
    ),
    _r(
        "put_api_schema_file",
        {**_A, "schema_id": "s1", "file_path": "a.proto", "content": "x", "root": True},
        {"id": "f1"},
        "PUT",
        f"/apis/{API}/schemas/s1/files/a.proto",
        None,
        {"content": "x", "root": {"enabled": True}},
        "file",
        {"id": "f1"},
    ),
    _r(
        "delete_api_schema_file",
        {**_A, "schema_id": "s1", "file_path": "a.json"},
        None,
        "DELETE",
        f"/apis/{API}/schemas/s1/files/a.json",
        key="deleted",
        value=True,
    ),
    _r(
        "add_api_collection",
        {**_A, "operation_type": "COPY_COLLECTION", "collection_uid": COL},
        {"id": "c2"},
        "POST",
        f"/apis/{API}/collections",
        None,
        {"operationType": "COPY_COLLECTION", "data": {"collectionId": COL}},
        "collection",
        {"id": "c2"},
    ),
    _r(
        "get_api_collection",
        {**_A, "collection_id": "c2", "version_id": "v1"},
        {"info": {"name": "C"}},
        "GET",
        f"/apis/{API}/collections/c2",
        {"versionId": "v1"},
        None,
        "collection",
        {"info": {"name": "C"}},
    ),
    _r(
        "sync_api_collection_with_schema",
        {**_A, "collection_id": "c2"},
        {"taskId": "t1"},
        "PUT",
        f"/apis/{API}/collections/c2/sync-with-schema-tasks",
        key="task",
        value={"taskId": "t1"},
    ),
    _r(
        "get_api_task",
        {**_A, "task_id": "t1"},
        {"id": "t1", "status": "completed"},
        "GET",
        f"/apis/{API}/tasks/t1",
        key="task",
        value={"id": "t1", "status": "completed"},
    ),
    _r(
        "get_api_tags",
        _A,
        {"tags": [{"slug": "a"}]},
        "GET",
        f"/apis/{API}/tags",
        key="tags",
        value=[{"slug": "a"}],
    ),
    _r(
        "update_api_tags",
        {**_A, "tags": ["a"]},
        {"tags": [{"slug": "a"}]},
        "PUT",
        f"/apis/{API}/tags",
        None,
        {"tags": [{"slug": "a"}]},
        "tags",
        [{"slug": "a"}],
    ),
    _r(
        "migrate_api_to_spec_hub",
        {**_A, "workspace_id": "ws-1"},
        {"success": True},
        "POST",
        f"/apis/{API}/spec-migrations",
        None,
        {"workspaceId": "ws-1"},
        "migration",
        {"success": True},
    ),
    _r(
        "get_api_spec_migration",
        _A,
        {"status": "completed"},
        "GET",
        f"/apis/{API}/spec-migrations",
        key="migration",
        value={"status": "completed"},
    ),
    # Spec Hub
    _r(
        "list_specs",
        {"workspace_id": "ws-1", "limit": 3},
        {"specs": [{"id": SPEC}]},
        "GET",
        "/specs",
        {"workspaceId": "ws-1", "limit": 3},
        None,
        "specs",
        [{"id": SPEC}],
    ),
    _r(
        "create_spec",
        {
            "workspace_id": "ws-1",
            "name": "Pets",
            "type": "OPENAPI:3.0",
            "files": [{"path": "index.yaml", "content": "openapi: 3.0.0"}],
        },
        {"id": SPEC},
        "POST",
        "/specs",
        {"workspaceId": "ws-1"},
        {"name": "Pets", "type": "OPENAPI:3.0"},
        "spec",
        {"id": SPEC},
    ),
    _r(
        "get_spec",
        _S,
        {"id": SPEC},
        "GET",
        f"/specs/{SPEC}",
        key="spec",
        value={"id": SPEC},
    ),
    _r(
        "update_spec",
        {**_S, "name": "New"},
        {"id": SPEC, "name": "New"},
        "PATCH",
        f"/specs/{SPEC}",
        None,
        {"name": "New"},
        "spec",
        {"id": SPEC, "name": "New"},
    ),
    _r("delete_spec", _S, None, "DELETE", f"/specs/{SPEC}", key="deleted", value=True),
    _r(
        "get_spec_definition",
        _S,
        {"openapi": "3.0.0"},
        "GET",
        f"/specs/{SPEC}/definitions",
        key="definition",
        value={"openapi": "3.0.0"},
    ),
    _r(
        "list_spec_files",
        _S,
        {"files": [{"path": "index.yaml"}]},
        "GET",
        f"/specs/{SPEC}/files",
        key="files",
        value=[{"path": "index.yaml"}],
    ),
    _r(
        "get_spec_file",
        {**_S, "file_path": "components/a.yaml"},
        {"content": "x"},
        "GET",
        f"/specs/{SPEC}/files/components%2Fa.yaml",
        key="file",
        value={"content": "x"},
    ),
    _r(
        "create_spec_file",
        {**_S, "file_path": "b.yaml", "content": "x"},
        {"id": "f2"},
        "POST",
        f"/specs/{SPEC}/files",
        None,
        {"path": "b.yaml", "content": "x"},
        "file",
        {"id": "f2"},
    ),
    _r(
        "update_spec_file",
        {**_S, "file_path": "b.yaml", "type": "ROOT"},
        {"id": "f2"},
        "PATCH",
        f"/specs/{SPEC}/files/b.yaml",
        None,
        {"type": "ROOT"},
        "file",
        {"id": "f2"},
    ),
    _r(
        "delete_spec_file",
        {**_S, "file_path": "b.yaml"},
        None,
        "DELETE",
        f"/specs/{SPEC}/files/b.yaml",
        key="deleted",
        value=True,
    ),
    _r(
        "list_spec_version_tags",
        {**_S, "limit": 2},
        {"data": [{"id": "tag1"}]},
        "GET",
        f"/specs/{SPEC}/version-tags",
        {"limit": 2},
        None,
        "version_tags",
        [{"id": "tag1"}],
    ),
    _r(
        "create_spec_version_tag",
        {**_S, "name": "v1"},
        {"data": {"id": "tag1"}},
        "POST",
        f"/specs/{SPEC}/version-tags",
        None,
        {"name": "v1"},
        "version_tag",
        {"id": "tag1"},
    ),
    _r(
        "get_spec_version_tag",
        {**_S, "tag_id": "tag1"},
        {"data": [{"path": "index.yaml"}]},
        "GET",
        f"/specs/{SPEC}/version-tags/tag1/files",
        key="files",
        value=[{"path": "index.yaml"}],
    ),
    _r(
        "list_spec_generated_collections",
        _S,
        {"collections": [{"id": "c9"}]},
        "GET",
        f"/specs/{SPEC}/generations/collection",
        key="collections",
        value=[{"id": "c9"}],
    ),
    _r(
        "update_spec_sync_options",
        {**_S, "collection_id": "c9", "sync_examples": False},
        {"syncOptions": {"syncExamples": False}},
        "PATCH",
        f"/specs/{SPEC}/collections/c9/sync-options",
        None,
        {"syncOptions": {"syncExamples": False}},
        "sync_options",
        {"syncExamples": False},
    ),
    _r(
        "sync_spec_with_collection",
        {**_S, "collection_uid": COL},
        {"taskId": "t2"},
        "PUT",
        f"/specs/{SPEC}/synchronizations",
        {"collectionUid": COL},
        None,
        "task",
        {"taskId": "t2"},
    ),
    _r(
        "sync_collection_with_spec",
        {"collection_uid": COL, "spec_id": SPEC},
        {"taskId": "t3"},
        "PUT",
        f"/collections/{COL}/synchronizations",
        {"specId": SPEC},
        None,
        "task",
        {"taskId": "t3"},
    ),
    _r(
        "generate_spec_from_collection",
        {"collection_uid": COL, "name": "Gen", "type": "OPENAPI:3.1", "format": "YAML"},
        {"taskId": "t4"},
        "POST",
        f"/collections/{COL}/generations/spec",
        None,
        {"name": "Gen", "type": "OPENAPI:3.1", "format": "YAML"},
        "task",
        {"taskId": "t4"},
    ),
    _r(
        "generate_collection_from_spec",
        {**_S, "name": "Pets", "options": {"folderStrategy": "Tags"}},
        {"taskId": "t5", "url": f"/specs/{SPEC}/tasks/t5"},
        "POST",
        f"/specs/{SPEC}/generations/collection",
        None,
        {"name": "Pets", "options": {"folderStrategy": "Tags"}},
        "task",
        {"taskId": "t5", "url": f"/specs/{SPEC}/tasks/t5"},
    ),
    _r(
        "list_collection_generated_specs",
        {"collection_uid": COL},
        {"specs": [{"id": SPEC}]},
        "GET",
        f"/collections/{COL}/generations/spec",
        key="specs",
        value=[{"id": SPEC}],
    ),
    _r(
        "get_spec_task",
        {"element_type": "specs", "element_id": SPEC, "task_id": "t2"},
        {"status": "completed"},
        "GET",
        f"/specs/{SPEC}/tasks/t2",
        key="task",
        value={"status": "completed"},
    ),
    # Collection documentation
    _r(
        "publish_collection_documentation",
        {
            "collection_uid": COL,
            "custom_color": {"highlight": "FF6C37"},
            "customization": {"metaTags": []},
            "documentation_layout": "classic-double-column",
        },
        {"published": True},
        "PUT",
        f"/collections/{COL}/public-documentations",
        None,
        {
            "customColor": {"highlight": "FF6C37"},
            "customization": {"metaTags": []},
            "documentationLayout": "classic-double-column",
        },
        "documentation",
        {"published": True},
    ),
    _r(
        "unpublish_collection_documentation",
        {"collection_uid": COL},
        None,
        "DELETE",
        f"/collections/{COL}/public-documentations",
        key="unpublished",
        value=True,
    ),
    # Teams
    _r(
        "list_teams",
        {"settings": True, "user_roles": True},
        {"data": [{"id": TEAM}], "metadata": {"nextCursor": "n"}},
        "GET",
        "/teams",
        {"settings": "true", "userRoles": "true"},
        None,
        "teams",
        [{"id": TEAM}],
    ),
    _r(
        "create_team",
        {"name": "Platform", "description": "d"},
        {"team": {"id": TEAM}},
        "POST",
        "/teams",
        None,
        {"name": "Platform", "description": "d"},
        "team",
        {"id": TEAM},
    ),
    _r(
        "get_team",
        {"team_id": TEAM, "include": "members"},
        {"team": {"id": TEAM}},
        "GET",
        f"/teams/{TEAM}",
        {"include": "members"},
        None,
        "team",
        {"id": TEAM},
    ),
    _r(
        "update_team",
        {"team_id": TEAM, "name": "Renamed"},
        {"team": {"id": TEAM, "name": "Renamed"}},
        "PATCH",
        f"/teams/{TEAM}",
        None,
        {"name": "Renamed"},
        "team",
        {"id": TEAM, "name": "Renamed"},
    ),
    _r(
        "get_team_settings",
        {"team_id": TEAM},
        {"settings": {"rfa_for_add_member": "enabled"}},
        "GET",
        f"/teams/{TEAM}/settings",
        key="settings",
        value={"rfa_for_add_member": "enabled"},
    ),
    _r(
        "update_team_settings",
        {"team_id": TEAM, "approve_new_members": "disabled"},
        {"settings": {"rfa_for_add_member": "disabled"}},
        "PUT",
        f"/teams/{TEAM}/settings",
        None,
        {"settings": {"rfa_for_add_member": "disabled"}},
        "settings",
        {"rfa_for_add_member": "disabled"},
    ),
    _r(
        "list_team_access_requests",
        {"team_id": TEAM, "limit": 10},
        {"data": [{"id": 5}]},
        "GET",
        f"/teams/{TEAM}/access-requests",
        {"limit": 10},
        None,
        "access_requests",
        [{"id": 5}],
    ),
    _r(
        "create_team_access_request",
        {
            "team_id": TEAM,
            "entities": [{"entityType": "user", "entityId": 9}],
            "role": "TEAM_DEVELOPER",
            "reason": "onboarding",
            "request_type": "REQUEST_TO_ADD_MEMBERS",
        },
        {"result": [{"id": 6}]},
        "POST",
        f"/teams/{TEAM}/access-requests",
        None,
        {
            "entityList": [{"entityType": "user", "entityId": 9}],
            "role": "TEAM_DEVELOPER",
            "reason": "onboarding",
            "requestType": "REQUEST_TO_ADD_MEMBERS",
        },
        "access_requests",
        [{"id": 6}],
    ),
    _r(
        "respond_team_access_request",
        {"team_id": TEAM, "request_id": 6, "action": "approve"},
        {"result": {"id": 6, "status": "approved"}},
        "POST",
        f"/teams/{TEAM}/access-requests/6",
        None,
        {"action": "approve"},
        "access_request",
        {"id": 6, "status": "approved"},
    ),
    _r(
        "update_team_member_roles",
        {"team_id": TEAM, "add": {"users": {"9": ["TEAM_DEVELOPER"]}}},
        {"result": [{"entityType": "user"}]},
        "POST",
        f"/teams/{TEAM}/bulk-members",
        None,
        {"add": {"users": {"9": ["TEAM_DEVELOPER"]}}},
        "changes",
        [{"entityType": "user"}],
    ),
    _r(
        "remove_team_members",
        {"team_id": TEAM, "entities": [{"entityType": "user", "entityId": 9}]},
        None,
        "DELETE",
        f"/teams/{TEAM}/bulk-members",
        None,
        {"entities": [{"entityType": "user", "entityId": 9}]},
        "removed",
        True,
    ),
    # Billing
    _r(
        "list_billing_accounts",
        {},
        {"id": 77, "state": "PAID"},
        "GET",
        "/accounts",
        key="account",
        value={"id": 77, "state": "PAID"},
    ),
    _r(
        "list_account_invoices",
        {"account_id": "77"},
        {"data": [{"id": "inv-1"}]},
        "GET",
        "/accounts/77/invoices",
        {"status": "PAID"},
        None,
        "invoices",
        [{"id": "inv-1"}],
    ),
    # Secret scanner
    _r(
        "list_detected_secret_locations",
        {"secret_id": "sec-1", "workspace_id": "ws-1", "resource_type": "collection"},
        {"data": [{"resourceId": COL}]},
        "GET",
        "/detected-secrets/sec-1/locations",
        {"workspaceId": "ws-1", "resourceType": "collection"},
        None,
        "locations",
        [{"resourceId": COL}],
    ),
    _r(
        "list_secret_types",
        {},
        {"data": [{"id": "t1", "name": "AWS key"}]},
        "GET",
        "/secret-types",
        key="secret_types",
        value=[{"id": "t1", "name": "AWS key"}],
    ),
    _r(
        "update_detected_secret_resolution",
        {"secret_id": "sec-1", "workspace_id": "ws-1", "resolution": "REVOKED"},
        {"resolution": "REVOKED"},
        "PUT",
        "/detected-secrets/sec-1",
        None,
        {"resolution": "REVOKED", "workspaceId": "ws-1"},
        "secret",
        {"resolution": "REVOKED"},
    ),
    # API Catalog
    _r(
        "list_catalog_services",
        {**_SE, "name": "pets"},
        {"data": [{"id": "svc-1"}]},
        "GET",
        "/api-catalog/services",
        {"systemEnvironmentId": "se-1", "name": "pets"},
        None,
        "services",
        [{"id": "svc-1"}],
    ),
    _r(
        "get_catalog_service",
        {**_SE, "service_id": "svc-1"},
        {"data": {"id": "svc-1"}},
        "GET",
        "/api-catalog/services/svc-1",
        {"systemEnvironmentId": "se-1"},
        None,
        "service",
        {"id": "svc-1"},
    ),
    _r(
        "list_catalog_service_ci_runs",
        {**_SE, "service_id": "svc-1", "branch": "main", "status": "failed"},
        {"data": [{"id": "run-1"}]},
        "GET",
        "/api-catalog/services/svc-1/ci-runs",
        {"systemEnvironmentId": "se-1", "branch": "main", "status": "failed"},
        None,
        "runs",
        [{"id": "run-1"}],
    ),
    _r(
        "list_catalog_service_monitor_runs",
        {**_SE, "service_id": "svc-1", "sort": "duration:desc"},
        {"data": [{"id": "run-2"}]},
        "GET",
        "/api-catalog/services/svc-1/monitor-runs",
        {"systemEnvironmentId": "se-1", "sort": "duration:desc"},
        None,
        "runs",
        [{"id": "run-2"}],
    ),
    _r(
        "list_catalog_service_endpoints",
        {**_SE, "service_id": "svc-1", "http_methods": "GET,POST"},
        {"data": [{"endpoint": "/pets"}]},
        "GET",
        "/api-catalog/services/svc-1/endpoints",
        {"systemEnvironmentId": "se-1", "httpMethods": "GET,POST"},
        None,
        "endpoints",
        [{"endpoint": "/pets"}],
    ),
    _r(
        "list_catalog_service_spec_lints",
        {"service_id": "svc-1", "severity": "error"},
        {"data": [{"errorCount": 2}]},
        "GET",
        "/api-catalog/services/svc-1/spec-lints",
        {"severity": "error"},
        None,
        "lints",
        [{"errorCount": 2}],
    ),
    _r(
        "list_discovered_services",
        {"discovery_source": "public_api", "search": "pet"},
        {"data": [{"id": "d1"}]},
        "GET",
        "/api-catalog/discovery-services",
        {"discoverySource": "public_api", "search": "pet"},
        None,
        "services",
        [{"id": "d1"}],
    ),
    _r(
        "get_discovered_service",
        {"service_id": "d1"},
        {"id": "d1", "name": "Pets"},
        "GET",
        "/api-catalog/discovery-services/d1",
        key="service",
        value={"id": "d1", "name": "Pets"},
    ),
    _r(
        "add_discovered_services",
        {"services": [{"name": "Pets", "version": "1"}]},
        {"data": [{"id": "d2"}]},
        "POST",
        "/api-catalog/discovery-services",
        None,
        {"discoveredServices": [{"name": "Pets", "version": "1"}]},
        "services",
        [{"id": "d2"}],
    ),
    _r(
        "list_system_environments",
        {"is_production": True},
        {"data": [{"id": "se-1"}]},
        "GET",
        "/api-catalog/system-environments",
        {"isProduction": "true"},
        None,
        "system_environments",
        [{"id": "se-1"}],
    ),
    _r(
        "get_system_environment",
        _SE,
        {"data": {"id": "se-1"}},
        "GET",
        "/api-catalog/system-environments/se-1",
        key="system_environment",
        value={"id": "se-1"},
    ),
    _r(
        "create_system_environment",
        {"name": "prod", "color": "#FF0000", "is_production": True},
        {"data": {"id": "se-2"}},
        "POST",
        "/api-catalog/system-environments",
        None,
        {"name": "prod", "color": "#FF0000", "isProduction": True},
        "system_environment",
        {"id": "se-2"},
    ),
    _r(
        "update_system_environment",
        {**_SE, "description": ""},
        {"data": {"id": "se-1"}},
        "PATCH",
        "/api-catalog/system-environments/se-1",
        None,
        {"description": ""},
        "system_environment",
        {"id": "se-1"},
    ),
    _r(
        "list_system_environment_associations",
        {**_SE, "workspace_id": "ws-1"},
        {"data": [{"workspaceId": "ws-1"}]},
        "GET",
        "/api-catalog/system-environments/se-1/associations",
        {"workspaceId": "ws-1"},
        None,
        "associations",
        [{"workspaceId": "ws-1"}],
    ),
    _r(
        "add_system_environment_associations",
        {**_SE, "environment_uids": [ENV], "allow_partial": True},
        {"data": [{"id": ENV}]},
        "POST",
        "/api-catalog/system-environments/se-1/associations",
        {"allowPartial": "true"},
        {"workspaceEnvironmentIds": [ENV]},
        "associations",
        [{"id": ENV}],
    ),
    _r(
        "remove_system_environment_associations",
        {**_SE, "environment_uids": [ENV]},
        {"data": [{"id": ENV}]},
        "DELETE",
        "/api-catalog/system-environments/se-1/associations",
        None,
        {"workspaceEnvironmentIds": [ENV]},
        "associations",
        [{"id": ENV}],
    ),
    # API governance
    _r(
        "list_custom_functions",
        {"limit": 5},
        {"data": [{"id": "fn-1"}]},
        "GET",
        "/custom-functions",
        {"limit": 5},
        None,
        "custom_functions",
        [{"id": "fn-1"}],
    ),
    _r(
        "get_custom_function",
        {"custom_function_id": "fn-1", "include_content": True},
        {"id": "fn-1", "content": "x"},
        "GET",
        "/custom-functions/fn-1",
        {"include": "content"},
        None,
        "custom_function",
        {"id": "fn-1", "content": "x"},
    ),
    _r(
        "create_custom_function",
        {"path": "functions/isUpper.js", "content": "export default () => {}"},
        {"id": "fn-2"},
        "POST",
        "/custom-functions",
        None,
        {"path": "functions/isUpper.js", "content": "export default () => {}"},
        "custom_function",
        {"id": "fn-2"},
    ),
    _r(
        "update_custom_function",
        {"custom_function_id": "fn-1", "description": "d"},
        {"id": "fn-1"},
        "PATCH",
        "/custom-functions/fn-1",
        None,
        {"description": "d"},
        "custom_function",
        {"id": "fn-1"},
    ),
    _r(
        "delete_custom_function",
        {"custom_function_id": "fn-1"},
        None,
        "DELETE",
        "/custom-functions/fn-1",
        key="deleted",
        value=True,
    ),
    _r(
        "list_governance_groups",
        {},
        {"data": [{"id": "gg-1"}]},
        "GET",
        "/governance-groups",
        key="governance_groups",
        value=[{"id": "gg-1"}],
    ),
    _r(
        "create_governance_group",
        {"name": "Public APIs"},
        {"id": "gg-2"},
        "POST",
        "/governance-groups",
        None,
        {"name": "Public APIs"},
        "governance_group",
        {"id": "gg-2"},
    ),
    _r(
        "update_governance_group",
        {"governance_group_id": "gg-1", "name": "Renamed"},
        {"id": "gg-1"},
        "PATCH",
        "/governance-groups/gg-1",
        None,
        {"name": "Renamed"},
        "governance_group",
        {"id": "gg-1"},
    ),
    _r(
        "delete_governance_group",
        {"governance_group_id": "gg-1"},
        None,
        "DELETE",
        "/governance-groups/gg-1",
        key="deleted",
        value=True,
    ),
    _r(
        "list_governance_group_workspaces",
        {"governance_group_id": "gg-1"},
        {"data": [{"workspaceId": "ws-1"}]},
        "GET",
        "/governance-groups/gg-1/workspaces",
        key="workspaces",
        value=[{"workspaceId": "ws-1"}],
    ),
    _r(
        "update_governance_group_workspaces",
        {
            "governance_group_id": "gg-1",
            "add_workspace_ids": ["ws-1"],
            "remove_workspace_ids": ["ws-2"],
        },
        None,
        "POST",
        "/governance-groups/gg-1/bulk-workspaces",
        None,
        {"create": ["ws-1"], "delete": ["ws-2"]},
        "updated",
        True,
    ),
    _r(
        "list_governance_group_assignments",
        {"governance_group_id": "gg-1"},
        {"data": [{"rulesetId": "rs-1"}]},
        "GET",
        "/governance-groups/gg-1/assignments",
        key="assignments",
        value=[{"rulesetId": "rs-1"}],
    ),
    _r(
        "list_rulesets",
        {"cursor": "c"},
        {"data": [{"id": "rs-1"}]},
        "GET",
        "/rulesets",
        {"cursor": "c"},
        None,
        "rulesets",
        [{"id": "rs-1"}],
    ),
    _r(
        "get_ruleset",
        {"ruleset_id": "rs-1"},
        {"id": "rs-1"},
        "GET",
        "/rulesets/rs-1",
        key="ruleset",
        value={"id": "rs-1"},
    ),
    _r(
        "create_ruleset",
        {
            "name": "naming",
            "description": "d",
            "format": "spectral",
            "content": "rules: {}",
        },
        {"id": "rs-2"},
        "POST",
        "/rulesets",
        None,
        {
            "name": "naming",
            "description": "d",
            "engine": "spectral",
            "format": "spectral",
            "content": "rules: {}",
        },
        "ruleset",
        {"id": "rs-2"},
    ),
    _r(
        "update_ruleset",
        {"ruleset_id": "rs-1", "content": "rules: {}"},
        {"id": "rs-1"},
        "PATCH",
        "/rulesets/rs-1",
        None,
        {"content": "rules: {}"},
        "ruleset",
        {"id": "rs-1"},
    ),
    _r(
        "delete_ruleset",
        {"ruleset_id": "rs-1"},
        None,
        "DELETE",
        "/rulesets/rs-1",
        key="deleted",
        value=True,
    ),
    _r(
        "list_ruleset_assignments",
        {"ruleset_id": "rs-1"},
        {"data": [{"targetId": "gg-1"}]},
        "GET",
        "/rulesets/rs-1/assignments",
        key="assignments",
        value=[{"targetId": "gg-1"}],
    ),
    _r(
        "assign_ruleset",
        {"ruleset_id": "rs-1", "governance_group_id": "gg-1"},
        {"rulesetId": "rs-1", "targetId": "gg-1"},
        "POST",
        "/rulesets/rs-1/assignments",
        None,
        {"targetType": "governance_group", "targetId": "gg-1"},
        "assignment",
        {"rulesetId": "rs-1", "targetId": "gg-1"},
    ),
    _r(
        "unassign_ruleset",
        {"ruleset_id": "rs-1", "governance_group_id": "gg-1"},
        None,
        "DELETE",
        "/rulesets/rs-1/assignments",
        {"targetType": "governance_group", "targetId": "gg-1"},
        None,
        "unassigned",
        True,
    ),
    # Components
    _r(
        "list_components",
        {"type": "OAS3", "has_versions": True},
        {"data": [{"id": "cmp-1"}]},
        "GET",
        "/components",
        {"type": "OAS3", "hasVersions": "true"},
        None,
        "components",
        [{"id": "cmp-1"}],
    ),
    _r(
        "get_component",
        {"component_id": "cmp-1", "expand": "latestVersion"},
        {"data": {"id": "cmp-1"}},
        "GET",
        "/components/cmp-1",
        {"expand": "latestVersion"},
        None,
        "component",
        {"id": "cmp-1"},
    ),
    _r(
        "create_component",
        {"name": "Pet", "type": "OAS3", "content": "type: object", "format": "YAML"},
        {"id": "cmp-2"},
        "POST",
        "/components",
        None,
        {"name": "Pet", "type": "OAS3", "content": "type: object", "format": "YAML"},
        "component",
        {"id": "cmp-2"},
    ),
    _r(
        "update_component",
        {"component_id": "cmp-1", "status": "archive"},
        {"id": "cmp-1", "status": "archive"},
        "PATCH",
        "/components/cmp-1",
        None,
        {"status": "archive"},
        "component",
        {"id": "cmp-1", "status": "archive"},
    ),
    _r(
        "get_component_draft",
        {"component_id": "cmp-1"},
        {"content": "x", "format": "YAML"},
        "GET",
        "/components/cmp-1/drafts",
        key="draft",
        value={"content": "x", "format": "YAML"},
    ),
    _r(
        "update_component_draft",
        {"component_id": "cmp-1", "content": "y"},
        {"id": "d1"},
        "PATCH",
        "/components/cmp-1/drafts",
        None,
        {"content": "y"},
        "draft",
        {"id": "d1"},
    ),
    _r(
        "list_component_versions",
        {"component_id": "cmp-1", "include_content": True},
        {"data": [{"id": "cv-1"}]},
        "GET",
        "/components/cmp-1/versions",
        {"include": "content"},
        None,
        "versions",
        [{"id": "cv-1"}],
    ),
    _r(
        "get_component_version",
        {"component_id": "cmp-1", "version_id": "cv-1"},
        {"id": "cv-1"},
        "GET",
        "/components/cmp-1/versions/cv-1",
        key="version",
        value={"id": "cv-1"},
    ),
    _r(
        "create_component_version",
        {"component_id": "cmp-1", "label": "1.0.0"},
        {"id": "cv-2"},
        "POST",
        "/components/cmp-1/versions",
        None,
        {"label": "1.0.0", "source": {"type": "draft"}},
        "version",
        {"id": "cv-2"},
    ),
    # Packages
    _r(
        "list_packages",
        {"limit": 10},
        {"data": [{"id": "pkg-1"}], "meta": {"nextCursor": None}},
        "GET",
        "/packages",
        {"limit": 10},
        None,
        "packages",
        [{"id": "pkg-1"}],
    ),
    _r(
        "get_package",
        {"package_id": "pkg-1"},
        {"data": {"id": "pkg-1", "script": "x"}},
        "GET",
        "/packages/pkg-1",
        key="package",
        value={"id": "pkg-1", "script": "x"},
    ),
    _r(
        "create_package",
        {"workspace_id": "ws-1", "name": "utils", "script": "module.exports = {}"},
        {"id": "pkg-2"},
        "POST",
        "/packages",
        {"workspace": "ws-1"},
        {"name": "utils", "script": "module.exports = {}"},
        "package",
        {"id": "pkg-2"},
    ),
    _r(
        "update_package",
        {"package_id": "pkg-1", "script": ""},
        {"id": "pkg-1"},
        "PATCH",
        "/packages/pkg-1",
        None,
        {"script": ""},
        "package",
        {"id": "pkg-1"},
    ),
    _r(
        "delete_package",
        {"package_id": "pkg-1"},
        None,
        "DELETE",
        "/packages/pkg-1",
        key="deleted",
        value=True,
    ),
    # SDKs
    _r(
        "list_sdks",
        {"workspace_id": "ws-1", "sdk_ids": ["a", "b"], "language": "go"},
        {"data": [{"id": "a"}]},
        "GET",
        "/sdks",
        {"workspaceId": "ws-1", "sdkIds": "a,b", "language": "go"},
        None,
        "sdks",
        [{"id": "a"}],
    ),
    _r(
        "get_sdk",
        {"sdk_id": "a"},
        {"id": "a", "buildStatus": "succeeded"},
        "GET",
        "/sdks/a",
        key="sdk",
        value={"id": "a", "buildStatus": "succeeded"},
    ),
    _r(
        "create_sdk",
        {
            "source_type": "collection",
            "source_id": COL,
            "language": "python",
            "language_options": {"packageName": "pets"},
        },
        {"id": "sdk-new"},
        "POST",
        "/sdks",
        None,
        {
            "source": {"type": "collection", "id": COL},
            "language": "python",
            "pythonOptions": {"packageName": "pets"},
        },
        "sdk",
        {"id": "sdk-new"},
    ),
    _r(
        "delete_sdk",
        {"sdk_id": "a"},
        None,
        "DELETE",
        "/sdks/a",
        key="deleted",
        value=True,
    ),
    _r(
        "get_sdk_download_url",
        {"sdk_id": "a"},
        {"id": "a", "url": "https://dl.example/a.zip"},
        "GET",
        "/sdks/a/downloads",
        key="download",
        value={"id": "a", "url": "https://dl.example/a.zip"},
    ),
    _r(
        "list_sdk_git_connections",
        {"workspace_id": "ws-1", "status": "active"},
        {"data": [{"sdkGitConnectionId": "g1"}]},
        "GET",
        "/sdk-git-connections",
        {"workspaceId": "ws-1", "status": "active"},
        None,
        "git_connections",
        [{"sdkGitConnectionId": "g1"}],
    ),
    _r(
        "get_sdk_git_connection",
        {"git_connection_id": "g1"},
        {"sdkGitConnectionId": "g1"},
        "GET",
        "/sdk-git-connections/g1",
        key="git_connection",
        value={"sdkGitConnectionId": "g1"},
    ),
    _r(
        "create_sdk_git_connection",
        {
            "source_type": "spec",
            "source_id": SPEC,
            "language": "typescript",
            "repository_url": "https://github.com/acme/sdk",
            "auto_update_pull_requests": True,
        },
        {"sdkGitConnectionId": "g2"},
        "POST",
        "/sdk-git-connections",
        None,
        {
            "source": {"type": "spec", "id": SPEC},
            "language": "typescript",
            "repositoryUrl": "https://github.com/acme/sdk",
            "autoUpdatePullRequestsEnabled": True,
        },
        "git_connection",
        {"sdkGitConnectionId": "g2"},
    ),
    _r(
        "update_sdk_git_connection",
        {"git_connection_id": "g1", "status": "disconnected"},
        {"sdkGitConnectionId": "g1"},
        "PUT",
        "/sdk-git-connections/g1",
        None,
        {"status": "disconnected"},
        "git_connection",
        {"sdkGitConnectionId": "g1"},
    ),
    _r(
        "list_sdk_git_connection_pull_requests",
        {"git_connection_id": "g1", "status": "open"},
        {"data": [{"number": 3}]},
        "GET",
        "/sdk-git-connections/g1/pull-requests",
        {"status": "open"},
        None,
        "pull_requests",
        [{"number": 3}],
    ),
    # Private API Network
    _r(
        "list_private_network_workspaces",
        {"name": "pay", "added_by": 9, "sort": "updatedAt", "direction": "asc"},
        {
            "elements": [{"id": "ws-1", "type": "workspace"}],
            "meta": {"limit": 1000, "offset": 0, "totalCount": 1},
        },
        "GET",
        "/network/private",
        {"name": "pay", "addedBy": 9, "sort": "updatedAt", "direction": "asc"},
        None,
        "workspaces",
        [{"id": "ws-1", "type": "workspace"}],
    ),
    _r(
        "add_private_network_workspace",
        {"workspace_id": "ws-1"},
        {"id": "ws-1", "type": "workspace", "addedBy": 9},
        "POST",
        "/network/private",
        None,
        {"workspace": {"id": "ws-1"}},
        "workspace",
        {"id": "ws-1", "type": "workspace", "addedBy": 9},
    ),
    _r(
        "list_private_network_requests",
        {
            "type": "workspace",
            "status": "pending",
            "sort": "createdAt",
            "direction": "desc",
        },
        {"requests": [{"id": 1}]},
        "GET",
        "/network/private/network-entity/request/all",
        {
            "type": "workspace",
            "status": "pending",
            "sort": "createdAt",
            "direction": "desc",
        },
        None,
        "requests",
        [{"id": 1}],
    ),
    _r(
        "respond_private_network_request",
        {"request_id": 1, "status": "denied", "message": "duplicate"},
        {"request": [{"id": 1}]},
        "PUT",
        "/network/private/network-entity/request/1",
        None,
        {"status": "denied", "response": {"message": "duplicate"}},
        "request",
        {"request": [{"id": 1}]},
    ),
    _r(
        "remove_private_network_workspace",
        {"workspace_id": "ws-1"},
        {"workspace": {"id": "ws-1"}},
        "DELETE",
        "/network/private/workspace/ws-1",
        key="workspace",
        value={"id": "ws-1"},
    ),
    # Context Graph, audit, search, analytics
    _r(
        "ask_context_graph",
        {"query": "Which APIs use OAuth?", "include_answer": False},
        {"askId": "ask-1", "status": "pending"},
        "POST",
        "/context-graph/asks",
        None,
        {"query": "Which APIs use OAuth?", "includeAnswer": False},
        "ask",
        {"askId": "ask-1", "status": "pending"},
    ),
    _r(
        "get_context_graph_ask",
        {"ask_id": "ask-1"},
        {"askId": "ask-1", "status": "completed"},
        "GET",
        "/context-graph/asks/ask-1",
        key="ask",
        value={"askId": "ask-1", "status": "completed"},
    ),
    _r(
        "list_audit_actions",
        {},
        {"data": [{"action": "user.login"}]},
        "GET",
        "/audit-actions",
        key="actions",
        value=[{"action": "user.login"}],
    ),
    _r(
        "list_audit_logs",
        {
            "user_id": 9,
            "action": "user.login_password_success",
            "since": "2026-01-01",
            "until": "2026-02-01",
            "limit": 10,
            "cursor": "c",
            "order_by": "asc",
        },
        {"trails": [{"id": 12, "action": "user.login"}], "nextCursor": 95427049},
        "GET",
        "/audit/logs",
        {
            "userId": 9,
            "action": "user.login_password_success",
            "since": "2026-01-01",
            "until": "2026-02-01",
            "limit": 10,
            "cursor": "c",
            "orderBy": "asc",
        },
        None,
        "trails",
        [{"id": 12, "action": "user.login"}],
    ),
    _r(
        "search_resources",
        {
            "element_type": "collections",
            "q": "payments",
            "filters": [{"visibility": {"$eq": "public"}}],
            "limit": 5,
        },
        {"data": [{"id": COL}], "meta": {"nextCursor": "n"}},
        "POST",
        "/search",
        {"limit": 5},
        {
            "elementType": "collections",
            "q": "payments",
            "filters": {"$and": [{"visibility": {"$eq": "public"}}]},
        },
        "results",
        [{"id": COL}],
    ),
    _r(
        "get_analytics",
        {"resource": "workspace", "metrics": "active_users", "duration": "last_7_days"},
        {"data": {"active_users": 3}},
        "GET",
        "/analytics",
        {"resource": "workspace", "metrics": "active_users", "duration": "last_7_days"},
        None,
        "analytics",
        {"active_users": 3},
    ),
    _r(
        "get_analytics_metadata",
        {"resources": "user,team"},
        {"data": {"metrics": []}},
        "GET",
        "/analytics-metadata",
        {"resources": "user,team"},
        None,
        "metadata",
        {"metrics": []},
    ),
]

for _on_collection in (False, True):
    _prefix = "api_collection" if _on_collection else "api"
    _owner = (
        {"api_id": API, "collection_id": "c2"} if _on_collection else {"api_id": API}
    )
    _path = (
        f"/apis/{API}/collections/c2/comments"
        if _on_collection
        else f"/apis/{API}/comments"
    )
    ROUTES += [
        _r(
            f"list_{_prefix}_comments",
            _owner,
            {"data": [{"id": 1}]},
            "GET",
            _path,
            key="comments",
            value=[{"id": 1}],
        ),
        _r(
            f"create_{_prefix}_comment",
            {**_owner, "body": "hi", "thread_id": 7},
            {"data": {"id": 2}},
            "POST",
            _path,
            None,
            {"body": "hi", "threadId": 7},
            "comment",
            {"id": 2},
        ),
        _r(
            f"update_{_prefix}_comment",
            {**_owner, "comment_id": 2, "body": "edited"},
            {"data": {"id": 2}},
            "PUT",
            f"{_path}/2",
            None,
            {"body": "edited"},
            "comment",
            {"id": 2},
        ),
        _r(
            f"delete_{_prefix}_comment",
            {**_owner, "comment_id": 2},
            None,
            "DELETE",
            f"{_path}/2",
            key="deleted",
            value=True,
        ),
    ]


class TestRoutes:
    @pytest.mark.parametrize(
        "capability,params,upstream,method,path,query,body,key,expected",
        ROUTES,
        ids=[r[0] for r in ROUTES],
    )
    @patch("adapter.requests.Session.request")
    def test_route(
        self,
        mock_request,
        capability,
        params,
        upstream,
        method,
        path,
        query,
        body,
        key,
        expected,
    ):
        mock_request.return_value = MockResponse(200, upstream)
        result = _make_adapter().execute(capability, params, CREDS)
        args, kwargs = mock_request.call_args
        assert args[0] == method
        assert args[1] == BASE + path
        if query is not None:
            for k, v in query.items():
                assert kwargs["params"][k] == v
        if body is not None:
            sent = kwargs["json"]
            for k, v in body.items():
                assert sent[k] == v
        assert result[key] == expected

    def test_every_capability_has_a_route_test(self):
        from capabilities import CAPABILITIES

        tested = {r[0] for r in ROUTES}
        covered_elsewhere = {
            "postman.get_me",
            "postman.list_workspaces",
            "postman.get_workspace",
            "postman.create_workspace",
            "postman.delete_workspace",
            "postman.list_collections",
            "postman.get_collection",
            "postman.create_collection",
            "postman.update_collection",
            "postman.delete_collection",
            "postman.fork_collection",
            "postman.list_environments",
            "postman.get_environment",
            "postman.update_environment",
            "postman.list_apis",
            "postman.get_api",
            "postman.list_monitors",
            "postman.run_monitor",
            "postman.list_mocks",
            "postman.update_workspace_roles",
            "postman.get_workspace_global_variables",
            "postman.update_workspace_global_variables",
            "postman.patch_environment",
            "postman.list_collection_access_keys",
            "postman.search_detected_secrets",
        }
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared - tested - covered_elsewhere == set()


class TestNewCapabilityBehaviour:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_update_workspace_roles_uses_json_patch_and_scim_header(self, mock_request):
        mock_request.return_value = MockResponse(200, {"roles": [{"id": "2"}]})
        ops = [{"op": "add", "path": "/user", "value": [{"id": "9", "role": "2"}]}]
        result = self.adapter.execute(
            "postman.update_workspace_roles",
            {"workspace_id": "ws-1", "roles": ops, "use_scim_ids": True},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert args[1] == f"{BASE}/workspaces/ws-1/roles"
        assert kwargs["headers"]["Content-Type"] == "application/json-patch+json"
        assert kwargs["headers"]["identifierType"] == "scim"
        assert kwargs["json"] == {"roles": ops}
        assert result["roles"] == [{"id": "2"}]

    @patch("adapter.requests.Session.request")
    def test_global_variables_strip_secret_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {"key": "host", "value": "h", "type": "default"},
                    {"key": "token", "value": "s3cr3t", "type": "secret"},
                ]
            },
        )
        result = self.adapter.execute(
            "postman.get_workspace_global_variables", {"workspace_id": "ws-1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == f"{BASE}/workspaces/ws-1/global-variables"
        assert result["values"][0]["value"] == "h"
        assert "value" not in result["values"][1]
        assert result["values"][1]["key"] == "token"

    @patch("adapter.requests.Session.request")
    def test_update_global_variables_strips_secret_echo(self, mock_request):
        values = [{"key": "token", "value": "s3cr3t", "type": "secret"}]
        mock_request.return_value = MockResponse(200, {"values": values})
        result = self.adapter.execute(
            "postman.update_workspace_global_variables",
            {"workspace_id": "ws-1", "values": values},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"values": values}
        assert "value" not in result["values"][0]

    @patch("adapter.requests.Session.request")
    def test_patch_environment_sends_operation_array(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "environment": {
                    "uid": ENV,
                    "values": [{"key": "token", "value": "x", "type": "secret"}],
                }
            },
        )
        ops = [{"op": "replace", "path": "/name", "value": "prod-2"}]
        result = self.adapter.execute(
            "postman.patch_environment",
            {"environment_uid": ENV, "operations": ops},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert args[1] == f"{BASE}/environments/{ENV}"
        assert kwargs["json"] == ops
        assert "value" not in result["environment"]["values"][0]

    @patch("adapter.requests.Session.request")
    def test_collection_access_key_tokens_are_masked(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [{"id": "k-1", "token": "PMAT-abcdefgh1234"}],
                "meta": {"nextCursor": "n"},
            },
        )
        result = self.adapter.execute(
            "postman.list_collection_access_keys", {"collection_uid": COL}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"collectionId": COL}
        assert result["access_keys"][0]["token"] == "***1234"
        assert result["meta"] == {"nextCursor": "n"}

    @patch("adapter.requests.Session.request")
    def test_path_segments_are_escaped(self, mock_request):
        mock_request.return_value = MockResponse(200, {"mock": {}})
        self.adapter.execute("postman.get_mock", {"mock_uid": "a/b?c"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1] == f"{BASE}/mocks/a%2Fb%3Fc"

    def test_dot_segments_are_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.get_mock", {"mock_uid": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_transfer_before_requires_sibling(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.transfer_collection_requests",
                {
                    "ids": ["1234-r-1"],
                    "mode": "move",
                    "target_id": COL,
                    "target_model": "collection",
                    "position": "after",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("postman.update_workspace", {"workspace_id": "ws-1"}),
            ("postman.update_mock", {"mock_uid": MOCK}),
            ("postman.update_monitor", {"monitor_uid": MON}),
            (
                "postman.update_collection_folder",
                {"collection_uid": COL, "folder_id": "f-1"},
            ),
            (
                "postman.update_mock_server_response",
                {"mock_uid": MOCK, "server_response_id": "sr-1"},
            ),
        ],
    )
    def test_updates_without_fields_are_rejected(self, capability, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_monitor_requires_schedule_object(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.create_monitor",
                {
                    "workspace_id": "ws-1",
                    "name": "n",
                    "collection_uid": COL,
                    "schedule": "daily",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_tags_must_be_a_list(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.update_collection_tags",
                {"collection_uid": COL, "tags": "a"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_workspaces_pagination_and_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"workspaces": [], "meta": {"nextCursor": "n"}}
        )
        result = self.adapter.execute(
            "postman.list_workspaces",
            {
                "limit": 10,
                "cursor": "c",
                "element_type": "collection",
                "element_id": COL,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {
            "limit": 10,
            "cursor": "c",
            "elementType": "collection",
            "elementId": COL,
        }
        assert result["meta"] == {"nextCursor": "n"}

    @patch("adapter.requests.Session.request")
    def test_list_monitors_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, {"monitors": []})
        self.adapter.execute(
            "postman.list_monitors", {"active": True, "collection_uid": COL}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"active": "true", "collectionUid": COL}

    @patch("adapter.requests.Session.request")
    def test_run_monitor_async(self, mock_request):
        mock_request.return_value = MockResponse(200, {"run": {"id": "r"}})
        self.adapter.execute(
            "postman.run_monitor", {"monitor_uid": MON, "async": True}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"async": "true"}

    @patch("adapter.requests.Session.request")
    def test_list_collections_limit_offset(self, mock_request):
        mock_request.return_value = MockResponse(200, {"collections": []})
        self.adapter.execute(
            "postman.list_collections", {"limit": 5, "offset": 10}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"limit": 5, "offset": 10}


V10_ROUTES = [r for r in ROUTES if r[4].startswith("/apis")] + [
    ("postman.list_apis", {"workspaceId": "ws-1"}, {"apis": []}),
    ("postman.get_api", {"api_id": API}, {"api": {"id": API}}),
]


class TestExpandedCoverageBehaviour:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "route", V10_ROUTES, ids=[f"{r[0]}-{i}" for i, r in enumerate(V10_ROUTES)]
    )
    @patch("adapter.requests.Session.request")
    def test_every_api_builder_call_sends_v10_accept_header(self, mock_request, route):
        capability, params, upstream = route[:3]
        mock_request.return_value = MockResponse(200, upstream)
        self.adapter.execute(capability, params, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Accept"] == "application/vnd.api.v10+json"

    @patch("adapter.requests.Session.request")
    def test_mock_call_logs_mask_credential_headers(self, mock_request):
        token = "Bearer sk-live-abcdef123456"
        mock_request.return_value = MockResponse(
            200,
            {
                "call-logs": [
                    {
                        "id": "l-1",
                        "request": {
                            "method": "GET",
                            "headers": [
                                {"key": "Authorization", "value": token},
                                {"key": "x-api-key", "value": "PMAK-secret-9876"},
                                {"key": "Cookie", "value": "session=abc12345"},
                                {"key": "Accept", "value": "application/json"},
                            ],
                            "body": {"mode": "raw", "data": "{}"},
                        },
                        "response": {
                            "statusCode": 200,
                            "headers": [{"key": "Set-Cookie", "value": "sid=zzzz9999"}],
                        },
                    },
                    {"id": "l-2", "request": {"method": "GET", "path": "/"}},
                ]
            },
        )
        result = self.adapter.execute(
            "postman.list_mock_call_logs",
            {"mock_uid": MOCK, "include": "request.headers,response.headers"},
            CREDS,
        )
        first = result["call_logs"][0]
        req_headers = {h["key"]: h["value"] for h in first["request"]["headers"]}
        assert req_headers["Authorization"] == "***3456"
        assert req_headers["x-api-key"] == "***9876"
        assert req_headers["Cookie"] == "***2345"
        assert req_headers["Accept"] == "application/json"
        assert first["request"]["body"] == {"mode": "raw", "data": "{}"}
        assert first["response"]["headers"][0]["value"] == "***9999"
        assert result["call_logs"][1] == {
            "id": "l-2",
            "request": {"method": "GET", "path": "/"},
        }

    @patch("adapter.requests.Session.request")
    def test_list_audit_logs_moves_next_cursor_into_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"trails": [{"id": 1}], "nextCursor": 95427049}
        )
        result = self.adapter.execute("postman.list_audit_logs", {}, CREDS)
        assert result == {"trails": [{"id": 1}], "meta": {"nextCursor": 95427049}}

    @patch("adapter.requests.Session.request")
    def test_generate_collection_from_spec_sends_empty_options_by_default(
        self, mock_request
    ):
        mock_request.return_value = MockResponse(200, {"taskId": "t"})
        self.adapter.execute(
            "postman.generate_collection_from_spec",
            {"spec_id": SPEC, "name": "Pets"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"name": "Pets", "options": {}}

    @patch("adapter.requests.Session.request")
    def test_list_monitors_forwards_owner(self, mock_request):
        mock_request.return_value = MockResponse(200, {"monitors": []})
        self.adapter.execute("postman.list_monitors", {"owner": 12345}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"owner": 12345}

    def test_get_workspace_include_accepts_comma_separated_values(self):
        import re

        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "postman.get_workspace"
        )
        pattern = cap["parameter_schema"]["properties"]["include"]["pattern"]
        for ok in ("scim", "team", "mocks:deactivated", "scim,team"):
            assert re.fullmatch(pattern, ok)
        assert not re.fullmatch(pattern, "everything")

    @patch("adapter.requests.Session.request")
    def test_api_builder_calls_send_v10_accept_header(self, mock_request):
        mock_request.return_value = MockResponse(200, {"versions": []})
        self.adapter.execute("postman.list_api_versions", {"api_id": API}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Accept"] == "application/vnd.api.v10+json"
        assert kwargs["headers"]["X-Api-Key"] == CREDS["api_key"]

    @patch("adapter.requests.Session.request")
    def test_list_apis_forwards_filters_and_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"apis": [{"id": API, "name": "Pets"}], "meta": {"nextCursor": "n"}}
        )
        result = self.adapter.execute(
            "postman.list_apis",
            {"workspaceId": "ws-1", "created_by": 9, "limit": 2, "cursor": "c"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {
            "workspaceId": "ws-1",
            "createdBy": 9,
            "limit": 2,
            "cursor": "c",
        }
        assert result["meta"] == {"nextCursor": "n"}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("postman.update_team", {"team_id": TEAM, "name": "x"}),
            (
                "postman.update_custom_function",
                {"custom_function_id": "f", "path": "p"},
            ),
            (
                "postman.update_governance_group",
                {"governance_group_id": "g", "name": "x"},
            ),
            ("postman.update_ruleset", {"ruleset_id": "r", "name": "x"}),
            ("postman.update_package", {"package_id": "p", "description": "x"}),
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_merge_patch_content_type(self, mock_request, capability, params):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute(capability, params, CREDS)
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert kwargs["headers"]["Content-Type"] == "application/merge-patch+json"

    @patch("adapter.requests.Session.request")
    def test_team_calls_send_scim_identifier_header(self, mock_request):
        mock_request.return_value = MockResponse(200, {"team": {"id": TEAM}})
        self.adapter.execute(
            "postman.get_team", {"team_id": TEAM, "use_scim_ids": True}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["identifierType"] == "scim"

    @patch("adapter.requests.Session.request")
    def test_list_teams_maps_metadata_to_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [], "metadata": {"nextCursor": "n"}}
        )
        result = self.adapter.execute("postman.list_teams", {}, CREDS)
        _, kwargs = mock_request.call_args
        assert "identifierType" not in kwargs["headers"]
        assert result["meta"] == {"nextCursor": "n"}

    @patch("adapter.requests.Session.request")
    def test_search_detected_secrets_masks_obfuscated_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {"secretId": "s1", "obfuscatedSecret": "PMAK-65a6****abcd1234"}
                ],
                "meta": {"nextCursor": None},
            },
        )
        result = self.adapter.execute(
            "postman.search_detected_secrets",
            {"statuses": ["ACTIVE"], "workspace_ids": ["ws-1"], "limit": 5},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == BASE + "/detected-secrets-queries"
        assert kwargs["params"] == {"limit": 5}
        assert kwargs["json"] == {"statuses": ["ACTIVE"], "workspaceIds": ["ws-1"]}
        masked = result["secrets"][0]["obfuscatedSecret"]
        assert masked.endswith("1234")
        assert "PMAK-65a6" not in masked

    def test_search_detected_secrets_rejects_resources_with_workspaces(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.search_detected_secrets",
                {"resources": [{"type": "collection"}], "workspace_ids": ["ws-1"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "params",
        [
            {"api_id": API},
            {"api_id": API, "workspace_id": "w", "new_workspace_name": "n"},
        ],
    )
    def test_migrate_requires_exactly_one_target(self, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("postman.migrate_api_to_spec_hub", params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_migrate_to_new_git_workspace(self, mock_request):
        mock_request.return_value = MockResponse(200, {"success": True})
        self.adapter.execute(
            "postman.migrate_api_to_spec_hub",
            {"api_id": API, "new_workspace_name": "Pets", "git_path": "/apis/pets"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "workspaceInfo": {"name": "Pets"},
            "gitInfo": {"path": "/apis/pets"},
        }

    @patch("adapter.requests.Session.request")
    def test_add_api_collection_generate_from_schema(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "c3"})
        self.adapter.execute(
            "postman.add_api_collection",
            {
                "api_id": API,
                "operation_type": "GENERATE_FROM_SCHEMA",
                "name": "Gen",
                "options": {"folderStrategy": "Tags"},
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "operationType": "GENERATE_FROM_SCHEMA",
            "name": "Gen",
            "options": {"folderStrategy": "Tags"},
        }

    def test_add_api_collection_rejects_unknown_operation(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.add_api_collection",
                {"api_id": API, "operation_type": "MOVE"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_spec_file_requires_exactly_one_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.update_spec_file",
                {"spec_id": SPEC, "file_path": "a", "name": "b", "content": "c"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("element_type", ["apis", "..", "https:"])
    def test_spec_task_rejects_other_element_types(self, element_type):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.get_spec_task",
                {"element_type": element_type, "element_id": "x", "task_id": "t"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_discovered_services_caps_batch_size(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.add_discovered_services",
                {"services": [{"name": f"s{i}"} for i in range(21)]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("postman.update_team_member_roles", {"team_id": TEAM}),
            ("postman.update_team_settings", {"team_id": TEAM}),
            (
                "postman.update_governance_group_workspaces",
                {"governance_group_id": "g"},
            ),
            ("postman.update_system_environment", {"system_environment_id": "se"}),
            ("postman.update_component", {"component_id": "c"}),
            (
                "postman.update_spec_sync_options",
                {"spec_id": SPEC, "collection_id": "c"},
            ),
            (
                "postman.put_api_schema_file",
                {"api_id": API, "schema_id": "s", "file_path": "f"},
            ),
        ],
    )
    def test_updates_without_fields_are_rejected(self, capability, params):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_schema_file_path_cannot_traverse(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "postman.get_spec_file", {"spec_id": SPEC, "file_path": ".."}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
