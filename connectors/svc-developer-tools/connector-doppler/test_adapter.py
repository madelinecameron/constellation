"""Tests for the Doppler adapter. Uses unittest.mock to mock requests."""

import pytest
import requests
from unittest.mock import patch
from urllib.parse import urlsplit

from adapter import DopplerAdapter
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)


CREDS = {"service_account_token": "dp.sa.testtoken"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.text = text
        self.headers = headers or {}
        self.content = b"content" if json_data is not None else b""

    def json(self):
        return self._json


def _make_adapter() -> DopplerAdapter:
    a = DopplerAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# --- Workplace / verify ---


class TestListWorkplace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_workplace(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "workplace": {
                    "id": "wp_123",
                    "name": "Acme",
                    "slug": "acme",
                    "billing_email": "billing@acme.example",
                }
            },
        )
        result = self.adapter.execute("doppler.list_workplace", {}, CREDS)
        assert result["workplace"]["slug"] == "acme"
        # Authorization header is set on every call.
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer dp.sa.testtoken"

    def test_missing_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.list_workplace", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_success_issues_one_request(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"slug": "t1", "type": "service_account"}
        )
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "doppler.get_me"
        assert mock_request.call_count == 1
        method, url = mock_request.call_args.args[:2]
        assert method == "GET"
        assert url == "https://api.doppler.com/v3/me"

    @patch("adapter.requests.Session.request")
    def test_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(
            401, {"messages": ["Invalid auth token"]}
        )
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "doppler.get_me")
        assert not cap.get("destructive", False)


# --- Projects ---


class TestProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_projects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projects": [
                    {
                        "id": "p1",
                        "slug": "backend",
                        "name": "Backend",
                        "description": "API",
                        "created_at": "2026-01-01T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute("doppler.list_projects", {}, CREDS)
        assert result["projects"][0]["slug"] == "backend"

    @patch("adapter.requests.Session.request")
    def test_get_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"project": {"slug": "backend", "name": "Backend"}}
        )
        result = self.adapter.execute(
            "doppler.get_project", {"project": "backend"}, CREDS
        )
        assert result["project"]["slug"] == "backend"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["project"] == "backend"

    def test_get_project_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"project": {"slug": "new-proj", "name": "new-proj"}}
        )
        result = self.adapter.execute(
            "doppler.create_project",
            {"name": "new-proj", "description": "test"},
            CREDS,
        )
        assert result["project"]["slug"] == "new-proj"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["name"] == "new-proj"
        assert kwargs["json"]["description"] == "test"

    def test_create_project_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.create_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_project_confirmed(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "doppler.delete_project",
            {"project": "backend"},
            CREDS,
        )
        assert result["success"] is True


# --- Configs ---


class TestConfigs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_configs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "configs": [
                    {
                        "name": "prd",
                        "project": "backend",
                        "environment": "prd",
                        "root": True,
                        "locked": False,
                        "created_at": "2026-01-01T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "doppler.list_configs", {"project": "backend"}, CREDS
        )
        assert result["configs"][0]["name"] == "prd"

    def test_list_configs_missing_project(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.list_configs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"config": {"name": "prd", "project": "backend"}}
        )
        result = self.adapter.execute(
            "doppler.get_config", {"project": "backend", "config": "prd"}, CREDS
        )
        assert result["config"]["name"] == "prd"

    @patch("adapter.requests.Session.request")
    def test_create_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"config": {"name": "prd_feat", "environment": "prd"}}
        )
        result = self.adapter.execute(
            "doppler.create_config",
            {"project": "backend", "environment": "prd", "name": "feat"},
            CREDS,
        )
        assert result["config"]["name"] == "prd_feat"

    @patch("adapter.requests.Session.request")
    def test_clone_config(self, mock_request):
        mock_request.return_value = MockResponse(200, {"config": {"name": "prd_clone"}})
        result = self.adapter.execute(
            "doppler.clone_config",
            {"project": "backend", "config": "prd", "name": "clone"},
            CREDS,
        )
        assert result["config"]["name"] == "prd_clone"

    @patch("adapter.requests.Session.request")
    def test_delete_config_confirmed(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "doppler.delete_config",
            {"project": "backend", "config": "prd_feat"},
            CREDS,
        )
        assert result["success"] is True
        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1] == "https://api.doppler.com/v3/configs/config"
        assert kwargs["params"] == {"project": "backend", "config": "prd_feat"}
        assert "json" not in kwargs


# --- Secrets ---


class TestSecrets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_secret_names(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"names": ["DATABASE_URL", "API_KEY"]}
        )
        result = self.adapter.execute(
            "doppler.list_secret_names",
            {"project": "backend", "config": "prd"},
            CREDS,
        )
        assert result["names"] == ["DATABASE_URL", "API_KEY"]

    @patch("adapter.requests.Session.request")
    def test_list_secret_names_falls_back_to_secrets_map(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"secrets": {"DATABASE_URL": {}, "API_KEY": {}}}
        )
        result = self.adapter.execute(
            "doppler.list_secret_names",
            {"project": "backend", "config": "prd"},
            CREDS,
        )
        assert set(result["names"]) == {"DATABASE_URL", "API_KEY"}

    @patch("adapter.requests.Session.request")
    def test_list_secrets_returns_values(self, mock_request):
        # list_secrets is an explicit "values returned" capability — these
        # are the product, not credential echo. No scrubbing.
        mock_request.return_value = MockResponse(
            200,
            {
                "secrets": {
                    "DATABASE_URL": {
                        "raw": "postgres://...",
                        "computed": "postgres://...",
                        "note": "",
                        "type": "string",
                    }
                }
            },
        )
        result = self.adapter.execute(
            "doppler.list_secrets",
            {"project": "backend", "config": "prd"},
            CREDS,
        )
        assert result["secrets"]["DATABASE_URL"]["raw"] == "postgres://..."

    @patch("adapter.requests.Session.request")
    def test_get_secret_returns_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "API_KEY",
                "value": {"raw": "abc123", "computed": "abc123"},
            },
        )
        result = self.adapter.execute(
            "doppler.get_secret",
            {"project": "backend", "config": "prd", "name": "API_KEY"},
            CREDS,
        )
        assert result["value"]["raw"] == "abc123"

    @patch("adapter.requests.Session.request")
    def test_update_secrets_confirmed(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"secrets": {"NEW": {"raw": "v", "computed": "v"}}}
        )
        result = self.adapter.execute(
            "doppler.update_secrets",
            {
                "project": "backend",
                "config": "prd",
                "secrets": {"NEW": "v", "OLD": None},
            },
            CREDS,
        )
        assert "NEW" in result["secrets"]
        _, kwargs = mock_request.call_args
        # null-delete semantics propagate to the wire.
        assert kwargs["json"]["secrets"] == {"NEW": "v", "OLD": None}

    def test_update_secrets_rejects_change_requests_flag(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.update_secrets",
                {
                    "project": "backend",
                    "config": "prd",
                    "secrets": {"A": "1"},
                    "change_requests": True,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_secrets_invalid_secrets_shape(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.update_secrets",
                {
                    "project": "backend",
                    "config": "prd",
                    "secrets": "not-an-object",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_secret_logs(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "logs": [
                    {
                        "id": "log1",
                        "text": "Updated DATABASE_URL",
                        "user": {"email": "u@x"},
                        "config": "prd",
                        "created_at": "2026-01-01T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "doppler.list_secret_logs",
            {"project": "backend", "config": "prd"},
            CREDS,
        )
        assert result["logs"][0]["id"] == "log1"


# --- Environments ---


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
                        "id": "env_1",
                        "slug": "prd",
                        "name": "Production",
                        "created_at": "2026-01-01T00:00:00Z",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "doppler.list_environments", {"project": "backend"}, CREDS
        )
        assert result["environments"][0]["slug"] == "prd"


# --- Service tokens (scrubbing) ---


class TestServiceTokens:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_service_tokens_scrubs_key(self, mock_request):
        # Doppler nominally doesn't return ``key`` here, but we drop it
        # defensively. Confirm slug/name pass through.
        mock_request.return_value = MockResponse(
            200,
            {
                "tokens": [
                    {
                        "slug": "tok_abc",
                        "name": "CI",
                        "created_at": "2026-01-01",
                        "last_seen_at": None,
                        "expires_at": None,
                        "access": "read",
                        "key": "dp.st.SHOULD_NOT_LEAK",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "doppler.list_service_tokens",
            {"project": "backend", "config": "prd"},
            CREDS,
        )
        token = result["tokens"][0]
        assert token["slug"] == "tok_abc"
        assert token["name"] == "CI"
        assert "key" not in token
        assert "token" not in token


# --- Error handling ---


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401, text="unauthorized")
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.list_workplace", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, text="not found")
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.get_project", {"project": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429, text="slow down")
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.list_workplace", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_is_retryable_upstream(self, mock_request):
        mock_request.return_value = MockResponse(500, text="boom")
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.list_workplace", {}, CREDS)
        assert exc.value.retryable is True


# --- Extended API coverage ---

PC = {"project": "backend", "config": "prd"}
SA = "/v3/workplace/service_accounts/service_account/sa_1"
CR = "/v3/workplace/change_requests/change_request/cr_1"
POLICY = "/v3/workplace/change_request_policies/change_request_policy/pol_1"
MEMBER = {"member_type": "workplace_user", "member_slug": "u_1"}
OIDC = {
    "discovery_url": "https://token.actions.githubusercontent.com",
    "claims_type": "exact",
    "claims": {"aud": ["doppler"], "sub": ["repo:acme/api"]},
}
RULES = [{"type": "RequiredReviewer", "count": 1}]
TARGETS = {"allProjects": True}
ASSIGNED = [{"type": "WorkplaceUser", "slug": "u_1"}]
UNITS = [{"action": "create", "target": PC, "status": "open", "updates": []}]

# (capability, params, upstream json, method, path, query subset, body subset,
#  result key, expected result value at that key)
CASES = [
    (
        "doppler.update_workplace",
        {"name": "Acme", "security_email": "sec@acme.example"},
        {"workplace": {"name": "Acme"}},
        "POST",
        "/v3/workplace",
        None,
        {"name": "Acme", "security_email": "sec@acme.example"},
        "workplace",
        {"name": "Acme"},
    ),
    (
        "doppler.revoke_token",
        {"token": "dp.pt.old"},
        {},
        "POST",
        "/v3/auth/revoke",
        None,
        {"token": "dp.pt.old"},
        "success",
        True,
    ),
    (
        "doppler.list_activity_logs",
        {"page": 2, "per_page": 10},
        {"page": 2, "logs": [{"id": "l1"}]},
        "GET",
        "/v3/logs",
        {"page": 2, "per_page": 10},
        None,
        "logs",
        [{"id": "l1"}],
    ),
    (
        "doppler.get_activity_log",
        {"log": "l1"},
        {"log": {"id": "l1"}},
        "GET",
        "/v3/logs/log",
        {"log": "l1"},
        None,
        "log",
        {"id": "l1"},
    ),
    (
        "doppler.update_project",
        {"project": "backend", "name": "api", "description": "API"},
        {"project": {"name": "api"}},
        "POST",
        "/v3/projects/project",
        None,
        {"project": "backend", "name": "api", "description": "API"},
        "project",
        {"name": "api"},
    ),
    (
        "doppler.list_project_members",
        {"project": "backend", "page": 1},
        {"members": [{"slug": "u_1"}]},
        "GET",
        "/v3/projects/project/members",
        {"project": "backend", "page": 1},
        None,
        "members",
        [{"slug": "u_1"}],
    ),
    (
        "doppler.get_project_member",
        {"project": "backend", **MEMBER},
        {"member": {"slug": "u_1"}},
        "GET",
        "/v3/projects/project/members/member/workplace_user/u_1",
        {"project": "backend"},
        None,
        "member",
        {"slug": "u_1"},
    ),
    (
        "doppler.add_project_member",
        {"project": "backend", **MEMBER, "role": "viewer", "environments": ["dev"]},
        {"member": {"slug": "u_1"}},
        "POST",
        "/v3/projects/project/members",
        {"project": "backend"},
        {
            "type": "workplace_user",
            "slug": "u_1",
            "role": "viewer",
            "environments": ["dev"],
        },
        "member",
        {"slug": "u_1"},
    ),
    (
        "doppler.update_project_member",
        {"project": "backend", **MEMBER, "role": "admin"},
        {"member": {"role": {"identifier": "admin"}}},
        "PATCH",
        "/v3/projects/project/members/member/workplace_user/u_1",
        {"project": "backend"},
        {"role": "admin"},
        "member",
        {"role": {"identifier": "admin"}},
    ),
    (
        "doppler.remove_project_member",
        {"project": "backend", **MEMBER},
        None,
        "DELETE",
        "/v3/projects/project/members/member/workplace_user/u_1",
        {"project": "backend"},
        None,
        "success",
        True,
    ),
    (
        "doppler.list_project_roles",
        {},
        {"roles": [{"identifier": "viewer"}]},
        "GET",
        "/v3/projects/roles",
        None,
        None,
        "roles",
        [{"identifier": "viewer"}],
    ),
    (
        "doppler.list_project_permissions",
        {},
        {"permissions": ["enclave_config_logs"]},
        "GET",
        "/v3/projects/permissions",
        None,
        None,
        "permissions",
        ["enclave_config_logs"],
    ),
    (
        "doppler.get_project_role",
        {"role": "viewer"},
        {"role": {"identifier": "viewer"}},
        "GET",
        "/v3/projects/roles/role/viewer",
        None,
        None,
        "role",
        {"identifier": "viewer"},
    ),
    (
        "doppler.create_project_role",
        {"name": "ops", "permissions": ["enclave_config_logs"]},
        {"role": {"identifier": "ops"}},
        "POST",
        "/v3/projects/roles",
        None,
        {"name": "ops", "permissions": ["enclave_config_logs"]},
        "role",
        {"identifier": "ops"},
    ),
    (
        "doppler.update_project_role",
        {"role": "ops", "name": "operators"},
        {"role": {"name": "operators"}},
        "PATCH",
        "/v3/projects/roles/role/ops",
        None,
        {"name": "operators"},
        "role",
        {"name": "operators"},
    ),
    (
        "doppler.delete_project_role",
        {"role": "ops"},
        None,
        "DELETE",
        "/v3/projects/roles/role/ops",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.list_project_tags",
        {"project": "backend"},
        {"tags": [{"slug": "pci"}]},
        "GET",
        "/v3/projects/project/tags",
        {"project": "backend"},
        None,
        "tags",
        [{"slug": "pci"}],
    ),
    (
        "doppler.assign_project_tag",
        {"project": "backend", "tag": "pci"},
        {"tag": {"slug": "pci"}},
        "POST",
        "/v3/projects/project/tags",
        {"project": "backend"},
        {"tag": "pci"},
        "tag",
        {"slug": "pci"},
    ),
    (
        "doppler.unassign_project_tag",
        {"project": "backend", "tag": "pci"},
        None,
        "DELETE",
        "/v3/projects/project/tags/tag/pci",
        {"project": "backend"},
        None,
        "success",
        True,
    ),
    (
        "doppler.list_tags",
        {},
        {"tags": [{"slug": "pci"}]},
        "GET",
        "/v3/workplace/tags",
        None,
        None,
        "tags",
        [{"slug": "pci"}],
    ),
    (
        "doppler.get_tag",
        {"tag": "pci"},
        {"tag": {"slug": "pci"}},
        "GET",
        "/v3/workplace/tags/tag/pci",
        None,
        None,
        "tag",
        {"slug": "pci"},
    ),
    (
        "doppler.create_tag",
        {"name": "PCI", "color": "red"},
        {"tag": {"slug": "pci"}},
        "POST",
        "/v3/workplace/tags",
        None,
        {"name": "PCI", "color": "red"},
        "tag",
        {"slug": "pci"},
    ),
    (
        "doppler.update_tag",
        {"tag": "pci", "color": "blue"},
        {"tag": {"color": "blue"}},
        "PATCH",
        "/v3/workplace/tags/tag/pci",
        None,
        {"color": "blue"},
        "tag",
        {"color": "blue"},
    ),
    (
        "doppler.delete_tag",
        {"tag": "pci"},
        None,
        "DELETE",
        "/v3/workplace/tags/tag/pci",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.get_environment",
        {"project": "backend", "environment": "dev"},
        {"environment": {"id": "dev"}},
        "GET",
        "/v3/environments/environment",
        {"project": "backend", "environment": "dev"},
        None,
        "environment",
        {"id": "dev"},
    ),
    (
        "doppler.create_environment",
        {"project": "backend", "name": "QA", "slug": "qa", "personal_configs": True},
        {"environment": {"id": "qa"}},
        "POST",
        "/v3/environments",
        {"project": "backend"},
        {"name": "QA", "slug": "qa", "personal_configs": True},
        "environment",
        {"id": "qa"},
    ),
    (
        "doppler.update_environment",
        {"project": "backend", "environment": "qa", "name": "Quality"},
        {"environment": {"name": "Quality"}},
        "PUT",
        "/v3/environments/environment",
        {"project": "backend", "environment": "qa"},
        {"name": "Quality"},
        "environment",
        {"name": "Quality"},
    ),
    (
        "doppler.delete_environment",
        {"project": "backend", "environment": "qa"},
        {},
        "DELETE",
        "/v3/environments/environment",
        {"project": "backend", "environment": "qa"},
        None,
        "success",
        True,
    ),
    (
        "doppler.update_config",
        {**PC, "name": "prd_new"},
        {"config": {"name": "prd_new"}},
        "POST",
        "/v3/configs/config",
        None,
        {**PC, "name": "prd_new"},
        "config",
        {"name": "prd_new"},
    ),
    (
        "doppler.lock_config",
        PC,
        {"config": {"locked": True}},
        "POST",
        "/v3/configs/config/lock",
        None,
        PC,
        "config",
        {"locked": True},
    ),
    (
        "doppler.unlock_config",
        PC,
        {"config": {"locked": False}},
        "POST",
        "/v3/configs/config/unlock",
        None,
        PC,
        "config",
        {"locked": False},
    ),
    (
        "doppler.set_config_inheritable",
        {**PC, "inheritable": True},
        {"config": {"inheritable": True}},
        "POST",
        "/v3/configs/config/inheritable",
        None,
        {**PC, "inheritable": True},
        "config",
        {"inheritable": True},
    ),
    (
        "doppler.set_config_inherits",
        {**PC, "inherits": [{"project": "shared", "config": "prd"}]},
        {"config": {"name": "prd"}},
        "POST",
        "/v3/configs/config/inherits",
        None,
        {**PC, "inherits": [{"project": "shared", "config": "prd"}]},
        "config",
        {"name": "prd"},
    ),
    (
        "doppler.list_trusted_ips",
        PC,
        {"ips": ["0.0.0.0/0"]},
        "GET",
        "/v3/configs/config/trusted_ips",
        PC,
        None,
        "ips",
        ["0.0.0.0/0"],
    ),
    (
        "doppler.add_trusted_ip",
        {**PC, "ip": "203.0.113.0/24"},
        None,
        "POST",
        "/v3/configs/config/trusted_ips",
        PC,
        {"ip": "203.0.113.0/24"},
        "success",
        True,
    ),
    (
        "doppler.delete_trusted_ip",
        {**PC, "ip": "203.0.113.0/24"},
        None,
        "DELETE",
        "/v3/configs/config/trusted_ips",
        PC,
        {"ip": "203.0.113.0/24"},
        "success",
        True,
    ),
    (
        "doppler.get_config_log",
        {**PC, "log": "log1"},
        {"log": {"id": "log1", "text": "Updated", "diff": []}},
        "GET",
        "/v3/configs/config/logs/log",
        {**PC, "log": "log1"},
        None,
        "log",
        {
            "id": "log1",
            "text": "Updated",
            "rollback": None,
            "user": None,
            "project": None,
            "environment": None,
            "config": None,
            "created_at": None,
            "diff": [],
        },
    ),
    (
        "doppler.rollback_config_log",
        {**PC, "log": "log1"},
        {"log": {"id": "log2", "rollback": True}},
        "POST",
        "/v3/configs/config/logs/log/rollback",
        {**PC, "log": "log1"},
        None,
        "log",
        {
            "id": "log2",
            "text": None,
            "rollback": True,
            "user": None,
            "project": None,
            "environment": None,
            "config": None,
            "created_at": None,
            "diff": [],
        },
    ),
    (
        "doppler.delete_secret",
        {**PC, "name": "API_KEY"},
        None,
        "DELETE",
        "/v3/configs/config/secret",
        {**PC, "name": "API_KEY"},
        None,
        "success",
        True,
    ),
    (
        "doppler.update_secret_note",
        {"project": "backend", "secret": "API_KEY", "note": "rotated monthly"},
        {"secret": "API_KEY", "note": "rotated monthly"},
        "POST",
        "/v3/projects/project/note",
        {"project": "backend"},
        {"secret": "API_KEY", "note": "rotated monthly"},
        "note",
        "rotated monthly",
    ),
    (
        "doppler.change_secrets",
        {
            **PC,
            "changes": [
                {"name": "NEW_KEY", "originalName": "OLD_KEY", "value": None},
                {"name": "GONE", "shouldDelete": True},
            ],
        },
        {"secrets": {"NEW_KEY": {"raw": "v"}}},
        "POST",
        "/v3/configs/config/secrets",
        None,
        {
            **PC,
            "change_requests": [
                {"name": "NEW_KEY", "originalName": "OLD_KEY", "value": None},
                {"name": "GONE", "shouldDelete": True},
            ],
        },
        "secrets",
        {"NEW_KEY": {"raw": "v"}},
    ),
    (
        "doppler.download_secrets",
        {**PC, "secrets": ["A", "B"], "name_transformer": "camel"},
        {"A": "1", "B": "2"},
        "GET",
        "/v3/configs/config/secrets/download",
        {**PC, "format": "json", "secrets": "A,B", "name_transformer": "camel"},
        None,
        "secrets",
        {"A": "1", "B": "2"},
    ),
    (
        "doppler.revoke_dynamic_secret_lease",
        {**PC, "dynamic_secret": "AWS_DB", "lease": "lease_1"},
        {"success": True},
        "DELETE",
        "/v3/configs/config/dynamic_secrets/dynamic_secret/leases/lease",
        None,
        {**PC, "dynamic_secret": "AWS_DB", "slug": "lease_1"},
        "success",
        True,
    ),
    (
        "doppler.delete_service_token",
        {**PC, "slug": "tok_1"},
        {"success": True},
        "DELETE",
        "/v3/configs/config/tokens/token",
        None,
        {**PC, "slug": "tok_1"},
        "success",
        True,
    ),
    (
        "doppler.delete_webhook",
        {"project": "backend", "webhook": "wh_1"},
        {},
        "DELETE",
        "/v3/webhooks/webhook/wh_1",
        {"project": "backend"},
        None,
        "success",
        True,
    ),
    (
        "doppler.enable_webhook",
        {"project": "backend", "webhook": "wh_1"},
        {"webhook": {"slug": "wh_1", "enabled": True}},
        "POST",
        "/v3/webhooks/webhook/wh_1/enable",
        {"project": "backend"},
        None,
        "webhook",
        {"slug": "wh_1", "enabled": True},
    ),
    (
        "doppler.disable_webhook",
        {"project": "backend", "webhook": "wh_1"},
        {"webhook": {"slug": "wh_1", "enabled": False}},
        "POST",
        "/v3/webhooks/webhook/wh_1/disable",
        {"project": "backend"},
        None,
        "webhook",
        {"slug": "wh_1", "enabled": False},
    ),
    (
        "doppler.get_integration_options",
        {"integration": "int_1"},
        {"options": [{"name": "repo"}]},
        "GET",
        "/v3/integrations/integration/options",
        {"integration": "int_1"},
        None,
        "options",
        {"options": [{"name": "repo"}]},
    ),
    (
        "doppler.delete_integration",
        {"integration": "int_1"},
        {},
        "DELETE",
        "/v3/integrations/integration",
        {"integration": "int_1"},
        None,
        "success",
        True,
    ),
    (
        "doppler.list_integration_members",
        {"integration": "int_1", "per_page": 20},
        {"members": [{"slug": "u_1"}]},
        "GET",
        "/v3/integrations/integration/members",
        {"integration": "int_1", "per_page": 20},
        None,
        "members",
        [{"slug": "u_1"}],
    ),
    (
        "doppler.get_integration_member",
        {"integration": "int_1", **MEMBER},
        {"member": {"slug": "u_1"}},
        "GET",
        "/v3/workplace/integrations/integration/members/workplace_user/u_1",
        {"integration": "int_1"},
        None,
        "member",
        {"slug": "u_1"},
    ),
    (
        "doppler.add_integration_member",
        {"integration": "int_1", **MEMBER, "role": "viewer"},
        {"member": {"slug": "u_1"}},
        "POST",
        "/v3/integrations/integration/members",
        {"integration": "int_1"},
        {"type": "workplace_user", "slug": "u_1", "role": "viewer"},
        "member",
        {"slug": "u_1"},
    ),
    (
        "doppler.update_integration_member",
        {"integration": "int_1", **MEMBER, "role": "admin"},
        {"member": {"role": "admin"}},
        "PATCH",
        "/v3/integrations/integration/members/workplace_user/u_1",
        {"integration": "int_1"},
        {"role": "admin"},
        "member",
        {"role": "admin"},
    ),
    (
        "doppler.remove_integration_member",
        {"integration": "int_1", **MEMBER},
        None,
        "DELETE",
        "/v3/workplace/integrations/integration/members/workplace_user/u_1",
        {"integration": "int_1"},
        None,
        "success",
        True,
    ),
    (
        "doppler.get_sync",
        {**PC, "sync": "sync_1"},
        {"sync": {"slug": "sync_1"}},
        "GET",
        "/v3/configs/config/syncs/sync",
        {**PC, "sync": "sync_1"},
        None,
        "sync",
        {"slug": "sync_1"},
    ),
    (
        "doppler.create_sync",
        {
            **PC,
            "integration": "int_1",
            "data": {"repo_name": "acme/api"},
            "import_option": "none",
        },
        {"sync": {"slug": "sync_1"}},
        "POST",
        "/v3/configs/config/syncs",
        PC,
        {
            "integration": "int_1",
            "data": {"repo_name": "acme/api"},
            "import_option": "none",
        },
        "sync",
        {"slug": "sync_1"},
    ),
    (
        "doppler.delete_sync",
        {**PC, "sync": "sync_1", "delete_from_target": True},
        {},
        "DELETE",
        "/v3/configs/config/syncs/sync",
        {**PC, "sync": "sync_1", "delete_from_target": "true"},
        None,
        "success",
        True,
    ),
    (
        "doppler.list_users",
        {"email": "u@acme.example"},
        {"workplace_users": [{"id": "u_1"}], "page": 1, "success": True},
        "GET",
        "/v3/workplace/users",
        {"email": "u@acme.example"},
        None,
        "users",
        [{"id": "u_1"}],
    ),
    (
        "doppler.get_user",
        {"user": "u_1"},
        {"workplace_user": {"id": "u_1"}, "success": True},
        "GET",
        "/v3/workplace/users/u_1",
        None,
        None,
        "user",
        {"id": "u_1"},
    ),
    (
        "doppler.update_user",
        {"user": "u_1", "access": "collaborator"},
        {"workplace_user": {"id": "u_1", "access": "collaborator"}},
        "PATCH",
        "/v3/workplace/users/u_1",
        None,
        {"access": "collaborator"},
        "user",
        {"id": "u_1", "access": "collaborator"},
    ),
    (
        "doppler.list_invites",
        {"page": 1},
        {"invites": [{"slug": "inv_1"}]},
        "GET",
        "/v3/workplace/invites",
        {"page": 1},
        None,
        "invites",
        [{"slug": "inv_1"}],
    ),
    (
        "doppler.list_groups",
        {},
        {"groups": [{"slug": "g_1"}]},
        "GET",
        "/v3/workplace/groups",
        None,
        None,
        "groups",
        [{"slug": "g_1"}],
    ),
    (
        "doppler.get_group",
        {"group": "g_1"},
        {"group": {"slug": "g_1"}},
        "GET",
        "/v3/workplace/groups/group/g_1",
        None,
        None,
        "group",
        {"slug": "g_1"},
    ),
    (
        "doppler.create_group",
        {"name": "Eng", "default_project_role": "viewer"},
        {"group": {"slug": "g_1"}},
        "POST",
        "/v3/workplace/groups",
        None,
        {"name": "Eng", "default_project_role": "viewer"},
        "group",
        {"slug": "g_1"},
    ),
    (
        "doppler.update_group",
        {"group": "g_1", "name": "Engineering"},
        {"group": {"name": "Engineering"}},
        "PATCH",
        "/v3/workplace/groups/group/g_1",
        None,
        {"name": "Engineering"},
        "group",
        {"name": "Engineering"},
    ),
    (
        "doppler.delete_group",
        {"group": "g_1"},
        None,
        "DELETE",
        "/v3/workplace/groups/group/g_1",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.get_group_member",
        {"group": "g_1", "user": "u_1"},
        None,
        "GET",
        "/v3/workplace/groups/group/g_1/members/workplace_user/u_1",
        None,
        None,
        "is_member",
        True,
    ),
    (
        "doppler.add_group_member",
        {"group": "g_1", "user": "u_1"},
        None,
        "POST",
        "/v3/workplace/groups/group/g_1/members",
        None,
        {"type": "workplace_user", "slug": "u_1"},
        "success",
        True,
    ),
    (
        "doppler.remove_group_member",
        {"group": "g_1", "user": "u_1"},
        None,
        "DELETE",
        "/v3/workplace/groups/group/g_1/members/workplace_user/u_1",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.list_workplace_roles",
        {},
        {"roles": [{"identifier": "owner"}]},
        "GET",
        "/v3/workplace/roles",
        None,
        None,
        "roles",
        [{"identifier": "owner"}],
    ),
    (
        "doppler.list_workplace_permissions",
        {},
        {"permissions": ["billing"]},
        "GET",
        "/v3/workplace/permissions",
        None,
        None,
        "permissions",
        ["billing"],
    ),
    (
        "doppler.get_workplace_role",
        {"role": "owner"},
        {"role": {"identifier": "owner"}},
        "GET",
        "/v3/workplace/roles/role/owner",
        None,
        None,
        "role",
        {"identifier": "owner"},
    ),
    (
        "doppler.create_workplace_role",
        {"name": "Auditor", "permissions": ["logs"]},
        {"role": {"identifier": "auditor"}},
        "POST",
        "/v3/workplace/roles",
        None,
        {"name": "Auditor", "permissions": ["logs"]},
        "role",
        {"identifier": "auditor"},
    ),
    (
        "doppler.update_workplace_role",
        {"role": "auditor", "permissions": ["logs", "team"]},
        {"role": {"identifier": "auditor"}},
        "PATCH",
        "/v3/workplace/roles/role/auditor",
        None,
        {"permissions": ["logs", "team"]},
        "role",
        {"identifier": "auditor"},
    ),
    (
        "doppler.delete_workplace_role",
        {"role": "auditor"},
        None,
        "DELETE",
        "/v3/workplace/roles/role/auditor",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.list_service_accounts",
        {"per_page": 5},
        {"service_accounts": [{"slug": "sa_1"}]},
        "GET",
        "/v3/workplace/service_accounts",
        {"per_page": 5},
        None,
        "service_accounts",
        [{"slug": "sa_1"}],
    ),
    (
        "doppler.get_service_account",
        {"service_account": "sa_1"},
        {"service_account": {"slug": "sa_1"}},
        "GET",
        SA,
        None,
        None,
        "service_account",
        {"slug": "sa_1"},
    ),
    (
        "doppler.create_service_account",
        {"name": "ci", "workplace_role": "collaborator"},
        {"service_account": {"slug": "sa_1"}},
        "POST",
        "/v3/workplace/service_accounts",
        None,
        {"name": "ci", "workplace_role": {"identifier": "collaborator"}},
        "service_account",
        {"slug": "sa_1"},
    ),
    (
        "doppler.update_service_account",
        {"service_account": "sa_1", "permissions": ["team"]},
        {"service_account": {"slug": "sa_1"}},
        "PATCH",
        SA,
        None,
        {"workplace_role": {"permissions": ["team"]}},
        "service_account",
        {"slug": "sa_1"},
    ),
    (
        "doppler.delete_service_account",
        {"service_account": "sa_1"},
        None,
        "DELETE",
        SA,
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.delete_service_account_token",
        {"service_account": "sa_1", "api_token": "tok_1"},
        None,
        "DELETE",
        SA + "/tokens/token/tok_1",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.list_service_account_identities",
        {"service_account": "sa_1"},
        {"identities": [{"slug": "id_1"}], "success": True},
        "GET",
        SA + "/identities",
        None,
        None,
        "identities",
        [{"slug": "id_1"}],
    ),
    (
        "doppler.get_service_account_identity",
        {"service_account": "sa_1", "identity": "id_1"},
        {"identity": {"slug": "id_1"}},
        "GET",
        SA + "/identities/identity/id_1",
        None,
        None,
        "identity",
        {"slug": "id_1"},
    ),
    (
        "doppler.create_service_account_identity",
        {"service_account": "sa_1", "name": "gha", "oidc": OIDC, "ttl_seconds": 600},
        {"identity": {"slug": "id_1"}},
        "POST",
        SA + "/identities",
        None,
        {"name": "gha", "method": "oidc", "config": OIDC, "ttl_seconds": 600},
        "identity",
        {"slug": "id_1"},
    ),
    (
        "doppler.update_service_account_identity",
        {
            "service_account": "sa_1",
            "identity": "id_1",
            "name": "gha",
            "oidc": OIDC,
            "ttl_seconds": 300,
        },
        {"identity": {"slug": "id_1"}},
        "PUT",
        SA + "/identities/identity/id_1",
        None,
        {"name": "gha", "method": "oidc", "config": OIDC, "ttl_seconds": 300},
        "identity",
        {"slug": "id_1"},
    ),
    (
        "doppler.delete_service_account_identity",
        {"service_account": "sa_1", "identity": "id_1"},
        None,
        "DELETE",
        SA + "/identities/identity/id_1",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.get_change_request",
        {"change_request": "cr_1", "reveal": True},
        {"changeRequest": {"id": "cr_1"}},
        "GET",
        CR,
        {"reveal": "true"},
        None,
        "change_request",
        {"id": "cr_1"},
    ),
    (
        "doppler.create_change_request",
        {"title": "Rotate", "assigned": ASSIGNED, "units": UNITS},
        {"changeRequest": {"id": "cr_1"}},
        "POST",
        "/v3/workplace/change_requests",
        None,
        {"title": "Rotate", "assigned": ASSIGNED, "units": UNITS},
        "change_request",
        {"id": "cr_1"},
    ),
    (
        "doppler.update_change_request",
        {"change_request": "cr_1", "title": "Rotate keys"},
        {"changeRequest": {"id": "cr_1", "title": "Rotate keys"}},
        "POST",
        CR,
        None,
        {"title": "Rotate keys"},
        "change_request",
        {"id": "cr_1", "title": "Rotate keys"},
    ),
    (
        "doppler.close_change_request",
        {"change_request": "cr_1"},
        {"success": True},
        "POST",
        CR + "/close",
        None,
        None,
        "success",
        True,
    ),
    (
        "doppler.update_change_request_assignees",
        {"change_request": "cr_1", "assigned": ASSIGNED},
        {"assigned": ASSIGNED},
        "PUT",
        CR + "/assignees",
        None,
        {"assigned": ASSIGNED},
        "assigned",
        ASSIGNED,
    ),
    (
        "doppler.get_change_request_unit",
        {"change_request": "cr_1", "unit": "u1"},
        {"unit": {"id": "u1"}},
        "GET",
        CR + "/units/unit/u1",
        None,
        None,
        "unit",
        {"id": "u1"},
    ),
    (
        "doppler.review_change_request_unit",
        {"change_request": "cr_1", "unit": "u1"},
        {"unit": {"id": "u1"}},
        "POST",
        CR + "/units/unit/u1/review",
        None,
        None,
        "unit",
        {"id": "u1"},
    ),
    (
        "doppler.rescind_change_request_review",
        {"change_request": "cr_1", "unit": "u1"},
        {"unit": {"id": "u1"}},
        "DELETE",
        CR + "/units/unit/u1/review",
        None,
        None,
        "unit",
        {"id": "u1"},
    ),
    (
        "doppler.update_change_request_unit_status",
        {"change_request": "cr_1", "unit": "u1", "status": "canceled"},
        {"unit": {"id": "u1", "status": "canceled"}},
        "PUT",
        CR + "/units/unit/u1/status",
        None,
        {"status": "canceled"},
        "unit",
        {"id": "u1", "status": "canceled"},
    ),
    (
        "doppler.apply_change_request_unit",
        {"change_request": "cr_1", "unit": "u1"},
        {"unit": {"id": "u1", "applied": True}},
        "POST",
        CR + "/units/unit/u1/apply",
        None,
        None,
        "unit",
        {"id": "u1", "applied": True},
    ),
    (
        "doppler.list_change_request_policies",
        {},
        {"policies": [{"policy": {"id": "pol_1", "name": "Two eyes"}}]},
        "GET",
        "/v3/workplace/change_request_policies",
        None,
        None,
        "policies",
        [{"id": "pol_1", "name": "Two eyes"}],
    ),
    (
        "doppler.get_change_request_policy",
        {"policy": "pol_1"},
        {"policy": {"id": "pol_1"}, "success": True},
        "GET",
        POLICY,
        None,
        None,
        "policy",
        {"id": "pol_1"},
    ),
    (
        "doppler.create_change_request_policy",
        {"name": "Two eyes", "rules": RULES, "targets": TARGETS},
        {"policy": {"id": "pol_1"}},
        "POST",
        "/v3/workplace/change_request_policies",
        None,
        {"name": "Two eyes", "rules": RULES, "targets": TARGETS},
        "policy",
        {"id": "pol_1"},
    ),
    (
        "doppler.update_change_request_policy",
        {"policy": "pol_1", "name": "Two eyes", "rules": RULES, "targets": TARGETS},
        {"policy": {"id": "pol_1"}},
        "POST",
        POLICY,
        None,
        {"name": "Two eyes", "rules": RULES, "targets": TARGETS},
        "policy",
        {"id": "pol_1"},
    ),
    (
        "doppler.delete_change_request_policy",
        {"policy": "pol_1"},
        {"success": True},
        "DELETE",
        POLICY,
        None,
        None,
        "success",
        True,
    ),
]


@pytest.mark.parametrize(
    "capability,params,upstream,method,path,query,body,key,expected",
    CASES,
    ids=[c[0] for c in CASES],
)
@patch("adapter.requests.Session.request")
def test_extended_capability(
    mock_request, capability, params, upstream, method, path, query, body, key, expected
):
    mock_request.return_value = MockResponse(
        200 if upstream is not None else 204, upstream
    )
    result = _make_adapter().execute(capability, params, CREDS)
    args, kwargs = mock_request.call_args
    assert args[0] == method
    assert args[1] == f"https://api.doppler.com{path}"
    for k, v in (query or {}).items():
        assert kwargs["params"][k] == v
    for k, v in (body or {}).items():
        assert kwargs["json"][k] == v
    assert result[key] == expected


class TestExtendedSpecifics:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_projects_tags_filter(self, mock_request):
        mock_request.return_value = MockResponse(200, {"projects": []})
        self.adapter.execute(
            "doppler.list_projects", {"tags": ["backend", "pci"]}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["tags"] == "backend,pci"

    @patch("adapter.requests.Session.request")
    def test_get_me_drops_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "slug": "t1",
                "type": "personal",
                "token_preview": "dp.pt.ab...",
                "token": "dp.pt.FULL",
            },
        )
        result = self.adapter.execute("doppler.get_me", {}, CREDS)
        assert result["me"]["token_preview"] == "dp.pt.ab..."
        assert "token" not in result["me"]

    @patch("adapter.requests.Session.request")
    def test_webhooks_scrub_signing_secret_and_auth(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "webhooks": [
                    {
                        "slug": "wh_1",
                        "url": "https://hooks.example/doppler",
                        "secret": "whsec_LEAK",
                        "authentication": {"type": "Bearer", "token": "LEAK"},
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "doppler.list_webhooks", {"project": "backend"}, CREDS
        )
        hook = result["webhooks"][0]
        assert hook["slug"] == "wh_1"
        assert "secret" not in hook
        assert hook["authentication"] == {"type": "Bearer"}
        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.doppler.com/v3/webhooks"
        assert kwargs["params"] == {"project": "backend"}

    @patch("adapter.requests.Session.request")
    def test_get_webhook_scrubs(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"webhook": {"slug": "wh_1", "secret": "whsec_LEAK"}}
        )
        result = self.adapter.execute(
            "doppler.get_webhook", {"project": "backend", "webhook": "wh_1"}, CREDS
        )
        assert result["webhook"] == {"slug": "wh_1"}

    @patch("adapter.requests.Session.request")
    def test_create_webhook_body_and_scrub(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"webhook": {"slug": "wh_1", "secret": "whsec_LEAK"}}
        )
        result = self.adapter.execute(
            "doppler.create_webhook",
            {
                "project": "backend",
                "url": "https://hooks.example/doppler",
                "secret": "whsec_in",
                "authentication": {"type": "Basic", "username": "u", "password": "p"},
                "enable_configs": ["prd"],
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.doppler.com/v3/webhooks"
        assert kwargs["params"] == {"project": "backend"}
        assert kwargs["json"]["enableConfigs"] == ["prd"]
        assert kwargs["json"]["secret"] == "whsec_in"
        assert kwargs["json"]["authentication"]["type"] == "Basic"
        assert result["webhook"] == {"slug": "wh_1"}

    @patch("adapter.requests.Session.request")
    def test_update_webhook_disable_configs(self, mock_request):
        mock_request.return_value = MockResponse(200, {"webhook": {"slug": "wh_1"}})
        self.adapter.execute(
            "doppler.update_webhook",
            {"project": "backend", "webhook": "wh_1", "disable_configs": ["dev"]},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert args[1] == "https://api.doppler.com/v3/webhooks/webhook/wh_1"
        assert kwargs["json"] == {"disableConfigs": ["dev"]}

    def test_update_webhook_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.update_webhook",
                {"project": "backend", "webhook": "wh_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_integrations_scrub_credentials(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "integrations": [
                    {"slug": "int_1", "name": "AWS", "data": {"secret": "LEAK"}}
                ]
            },
        )
        result = self.adapter.execute("doppler.list_integrations", {}, CREDS)
        assert result["integrations"] == [{"slug": "int_1", "name": "AWS"}]

    @patch("adapter.requests.Session.request")
    def test_get_integration(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"integration": {"slug": "int_1", "federation": None, "data": {"k": "v"}}},
        )
        result = self.adapter.execute(
            "doppler.get_integration", {"integration": "int_1"}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"integration": "int_1"}
        assert result["integration"] == {"slug": "int_1", "federation": None}

    @patch("adapter.requests.Session.request")
    def test_create_integration_scrubs_echo(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"integration": {"slug": "int_1", "data": {"token": "LEAK"}}}
        )
        result = self.adapter.execute(
            "doppler.create_integration",
            {"type": "github", "name": "GH", "data": {"token": "ghp_x"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.doppler.com/v3/integrations"
        assert kwargs["json"] == {
            "type": "github",
            "name": "GH",
            "data": {"token": "ghp_x"},
        }
        assert result["integration"] == {"slug": "int_1"}

    @patch("adapter.requests.Session.request")
    def test_update_integration(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "doppler.update_integration", {"integration": "int_1", "name": "New"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1] == "https://api.doppler.com/v3/integrations/integration"
        assert kwargs["params"] == {"integration": "int_1"}
        assert kwargs["json"] == {"name": "New"}
        assert result["integration"] == {}

    @patch("adapter.requests.Session.request")
    def test_service_account_tokens_scrub_key(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"api_tokens": [{"slug": "tok_1", "name": "ci", "api_key": "dp.sa.LEAK"}]},
        )
        result = self.adapter.execute(
            "doppler.list_service_account_tokens",
            {"service_account": "sa_1", "page": 2},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == f"https://api.doppler.com{SA}/tokens"
        assert kwargs["params"] == {"page": 2}
        assert result["api_tokens"] == [{"slug": "tok_1", "name": "ci"}]

    @patch("adapter.requests.Session.request")
    def test_get_service_account_token_scrubs_key(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"api_token": {"slug": "tok_1", "api_key": "dp.sa.LEAK"}}
        )
        result = self.adapter.execute(
            "doppler.get_service_account_token",
            {"service_account": "sa_1", "api_token": "tok_1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == f"https://api.doppler.com{SA}/tokens/token/tok_1"
        assert result["api_token"] == {"slug": "tok_1"}

    @patch("adapter.requests.Session.request")
    def test_download_secrets_env_format_returns_text(self, mock_request):
        resp = MockResponse(200)
        resp.text = 'API_KEY="abc"\n'
        resp.content = resp.text.encode()
        mock_request.return_value = resp
        result = self.adapter.execute(
            "doppler.download_secrets",
            {**PC, "format": "env", "include_dynamic_secrets": True},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["format"] == "env"
        assert kwargs["params"]["include_dynamic_secrets"] == "true"
        assert result == {"format": "env", "content": 'API_KEY="abc"\n'}

    @patch("adapter.requests.Session.request")
    def test_share_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "url": "https://share.doppler.com/s/abc",
                "authenticated_url": "https://share.doppler.com/s/abc#pw",
                "password": "pw",
                "success": True,
            },
        )
        result = self.adapter.execute(
            "doppler.share_secret",
            {"secret": "hunter2", "expire_views": 1, "expire_days": 1},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.doppler.com/v1/share/secrets/plain"
        assert kwargs["json"] == {
            "secret": "hunter2",
            "expire_views": 1,
            "expire_days": 1,
        }
        assert result["url"] == "https://share.doppler.com/s/abc"
        assert "secret" not in result

    @patch("adapter.requests.Session.request")
    def test_list_change_requests_array_response(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "cr_1", "title": "Rotate"}]
        )
        result = self.adapter.execute(
            "doppler.list_change_requests", {"status": ["open"], "title": "Rot"}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.doppler.com/v3/workplace/change_requests"
        assert kwargs["params"] == {"status": ["open"], "title": "Rot"}
        assert result["change_requests"] == [{"id": "cr_1", "title": "Rotate"}]

    def test_change_secrets_requires_changes(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.change_secrets", {**PC, "changes": []}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_service_account_role_and_permissions_conflict(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.create_service_account",
                {"name": "ci", "workplace_role": "owner", "permissions": ["team"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_identity_requires_integer_ttl(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.create_service_account_identity",
                {
                    "service_account": "sa_1",
                    "name": "gha",
                    "oidc": OIDC,
                    "ttl_seconds": "600",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_policy_requires_rules_and_targets(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.create_change_request_policy",
                {"name": "p", "rules": RULES},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_workplace_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.update_workplace", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_set_inheritable_requires_bool(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.set_config_inheritable", {**PC, "inheritable": "yes"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_path_segments_are_escaped(self, mock_request):
        mock_request.return_value = MockResponse(200, {"role": {}})
        self.adapter.execute(
            "doppler.get_workplace_role", {"role": "../billing?x=1"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1] == (
            "https://api.doppler.com/v3/workplace/roles/role/..%2Fbilling%3Fx%3D1"
        )

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.get_group", {"group": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_path_param(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("doppler.get_service_account", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_group_member_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, text="not a member")
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.get_group_member", {"group": "g_1", "user": "u_9"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


def test_every_capability_has_a_handler_and_flags():
    from capabilities import CAPABILITIES

    adapter = _make_adapter()
    for cap in CAPABILITIES:
        with patch("adapter.requests.Session.request") as mock_request:
            mock_request.return_value = MockResponse(200, {})
            try:
                adapter.execute(cap["capability_id"], {}, CREDS)
            except ExecutionError as e:
                assert "unknown capability" not in e.message
        verb = cap["capability_id"].split(".", 1)[1].split("_", 1)[0]
        readonly = verb in ("list", "get", "download")
        assert cap.get("destructive", False) is (not readonly), cap["capability_id"]


def _prepared_query(mock_request) -> str:
    args, kwargs = mock_request.call_args
    req = requests.Request(args[0], args[1], params=kwargs.get("params")).prepare()
    return urlsplit(req.url).query


class TestWireFormat:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize("flag,wire", [(False, "false"), (True, "true")])
    @patch("adapter.requests.Session.request")
    def test_delete_sync_delete_from_target_lowercase(self, mock_request, flag, wire):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "doppler.delete_sync",
            {**PC, "sync": "sync_1", "delete_from_target": flag},
            CREDS,
        )
        assert f"delete_from_target={wire}" in _prepared_query(mock_request).split("&")

    @patch("adapter.requests.Session.request")
    def test_delete_sync_defaults_to_false(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute("doppler.delete_sync", {**PC, "sync": "sync_1"}, CREDS)
        assert "delete_from_target=false" in _prepared_query(mock_request).split("&")

    @patch("adapter.requests.Session.request")
    def test_list_secrets_flags_and_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, {"secrets": {}})
        self.adapter.execute(
            "doppler.list_secrets",
            {
                **PC,
                "include_dynamic_secrets": True,
                "include_managed_secrets": False,
                "dynamic_secrets_ttl_sec": 600,
                "secrets": ["A", "B"],
            },
            CREDS,
        )
        query = _prepared_query(mock_request).split("&")
        assert "include_dynamic_secrets=true" in query
        assert "include_managed_secrets=false" in query
        assert "dynamic_secrets_ttl_sec=600" in query
        assert "secrets=A%2CB" in query

    @patch("adapter.requests.Session.request")
    def test_list_secret_names_flags(self, mock_request):
        mock_request.return_value = MockResponse(200, {"names": []})
        self.adapter.execute(
            "doppler.list_secret_names",
            {**PC, "include_dynamic_secrets": False, "include_managed_secrets": False},
            CREDS,
        )
        query = _prepared_query(mock_request).split("&")
        assert "include_dynamic_secrets=false" in query
        assert "include_managed_secrets=false" in query

    @patch("adapter.requests.Session.request")
    def test_download_secrets_dynamic_flag(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        self.adapter.execute(
            "doppler.download_secrets",
            {**PC, "include_dynamic_secrets": True},
            CREDS,
        )
        assert "include_dynamic_secrets=true" in _prepared_query(mock_request).split(
            "&"
        )


class TestConfigLogValues:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability", ["doppler.get_config_log", "doppler.rollback_config_log"]
    )
    @patch("adapter.requests.Session.request")
    def test_diff_values_dropped(self, mock_request, capability):
        mock_request.return_value = MockResponse(
            200,
            {
                "log": {
                    "id": "log1",
                    "html": "<b>changed</b>",
                    "diff": [
                        {"name": "STRIPE", "added": "sk_live_LEAK"},
                        {"name": "ALGOLIA", "removed": "OLD_LEAK"},
                        {"name": "DB", "added": "new", "removed": "old"},
                    ],
                }
            },
        )
        result = self.adapter.execute(capability, {**PC, "log": "log1"}, CREDS)
        assert result["log"]["diff"] == [
            {"name": "STRIPE", "added": True, "removed": False},
            {"name": "ALGOLIA", "added": False, "removed": True},
            {"name": "DB", "added": True, "removed": True},
        ]
        assert "LEAK" not in repr(result)
        assert "html" not in result["log"]


class TestValidation:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "capability", ["doppler.create_project_role", "doppler.create_workplace_role"]
    )
    def test_create_role_requires_permissions(self, capability):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(capability, {"name": "ops"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_create_role_allows_empty_permissions(self, mock_request):
        mock_request.return_value = MockResponse(200, {"role": {"identifier": "ops"}})
        self.adapter.execute(
            "doppler.create_workplace_role", {"name": "ops", "permissions": []}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"name": "ops", "permissions": []}

    def test_share_secret_rejects_zero_views(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "doppler.share_secret", {"secret": "s", "expire_views": 0}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_change_request_unit_schema_matches_doppler(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        create_unit = by_id["doppler.create_change_request"]["parameter_schema"][
            "properties"
        ]["units"]["items"]
        assert create_unit["properties"]["action"]["enum"] == ["create"]
        assert create_unit["required"] == ["action", "target", "updates"]
        assert create_unit["properties"]["target"]["required"] == ["project", "config"]
        assert create_unit["properties"]["updates"]["items"]["required"] == ["name"]
        edit_unit = by_id["doppler.update_change_request"]["parameter_schema"][
            "properties"
        ]["units"]["items"]
        assert edit_unit["properties"]["action"]["enum"] == ["create", "update"]
        assert edit_unit["required"] == ["action", "updates"]
