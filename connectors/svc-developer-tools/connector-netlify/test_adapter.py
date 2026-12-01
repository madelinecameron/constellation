"""Tests for the Netlify adapter. Uses unittest.mock to mock the requests library."""

import pytest
import requests
from unittest.mock import patch
from adapter import NetlifyAdapter
from constellation_connector import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
)


CREDS = {"access_token": "test-token", "token_type": "Bearer"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data
        self.text = text
        self.headers = headers or {}
        self.content = b"x" if json_data else b""

    def json(self):
        return self._json


def _make_adapter() -> NetlifyAdapter:
    a = NetlifyAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


class TestGetUser:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_user(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "user-1",
                "email": "alice@example.com",
                "full_name": "Alice",
                "avatar_url": "https://avatar.example.com/a.png",
                "created_at": "2025-01-01T00:00:00Z",
                "last_login": "2026-01-01T00:00:00Z",
            },
        )

        result = self.adapter.execute("netlify.get_user", {}, CREDS)

        assert result["user"]["id"] == "user-1"
        assert result["user"]["email"] == "alice@example.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/user")

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.get_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_success_issues_one_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "user-1"})

        result = self.adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "netlify.get_user"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.netlify.com/api/v1/user"

    @patch("adapter.requests.Session.request")
    def test_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401)

        result = self.adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "netlify.get_user")
        assert not cap.get("destructive")


class TestListSites:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_sites(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "site1",
                    "name": "my-site",
                    "url": "https://my-site.netlify.app",
                    "ssl_url": "https://my-site.netlify.app",
                    "custom_domain": None,
                    "state": "current",
                    "created_at": "2026-01-01",
                    "updated_at": "2026-01-02",
                },
            ],
        )

        result = self.adapter.execute("netlify.sites.list", {}, CREDS)

        assert len(result["sites"]) == 1
        assert result["sites"][0]["name"] == "my-site"
        assert result["sites"][0]["state"] == "current"

    @patch("adapter.requests.Session.request")
    def test_passes_filter_param(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute("netlify.sites.list", {"filter": "owner"}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["filter"] == "owner"


class TestGetSite:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_site_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "site1",
                "name": "my-site",
                "url": "https://my-site.netlify.app",
                "ssl_url": "https://my-site.netlify.app",
                "custom_domain": "example.com",
                "state": "current",
                "created_at": "2026-01-01",
                "updated_at": "2026-01-02",
                "build_settings": {
                    "repo_url": "https://github.com/user/repo",
                    "cmd": "npm run build",
                    "dir": "dist",
                },
            },
        )

        result = self.adapter.execute("netlify.sites.get", {"site_id": "site1"}, CREDS)

        assert result["site"]["name"] == "my-site"
        assert result["site"]["build_command"] == "npm run build"
        assert result["site"]["repo_url"] == "https://github.com/user/repo"

    def test_missing_site_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListDeploys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_deploys(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "dep1",
                    "state": "ready",
                    "branch": "main",
                    "deploy_url": "https://dep1--my-site.netlify.app",
                    "created_at": "2026-01-01",
                    "published_at": "2026-01-01",
                    "title": "deploy 1",
                    "context": "production",
                    "locked": False,
                },
            ],
        )

        result = self.adapter.execute(
            "netlify.deploys.list", {"site_id": "site1"}, CREDS
        )

        assert len(result["deploys"]) == 1
        assert result["deploys"][0]["state"] == "ready"
        assert result["deploys"][0]["context"] == "production"

    def test_missing_site_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.deploys.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_deploy_details(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "dep1",
                "state": "ready",
                "branch": "main",
                "deploy_url": "https://dep1--my-site.netlify.app",
                "created_at": "2026-01-01",
                "published_at": "2026-01-01",
                "title": "deploy 1",
                "context": "production",
                "locked": False,
                "error_message": None,
            },
        )

        result = self.adapter.execute(
            "netlify.deploys.get", {"site_id": "site1", "deploy_id": "dep1"}, CREDS
        )

        assert result["deploy"]["id"] == "dep1"
        assert result["deploy"]["state"] == "ready"

    def test_missing_deploy_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.deploys.get", {"site_id": "site1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollbackDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_rollback(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "dep1",
                "state": "ready",
                "deploy_url": "https://dep1--my-site.netlify.app",
                "published_at": "2026-01-01",
            },
        )

        result = self.adapter.execute(
            "netlify.deploys.rollback", {"site_id": "site1", "deploy_id": "dep1"}, CREDS
        )

        assert result["deploy"]["id"] == "dep1"
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/site1/deploys/dep1/restore")

    def test_missing_params(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.deploys.rollback", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestLockUnlockDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_lock_deploy(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "dep1", "locked": True})

        result = self.adapter.execute(
            "netlify.deploys.lock", {"deploy_id": "dep1"}, CREDS
        )

        assert result["deploy"]["locked"] is True

    @patch("adapter.requests.Session.request")
    def test_unlock_deploy(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "dep1", "locked": False})

        result = self.adapter.execute(
            "netlify.deploys.unlock", {"deploy_id": "dep1"}, CREDS
        )

        assert result["deploy"]["locked"] is False

    def test_lock_missing_deploy_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.deploys.lock", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_unlock_missing_deploy_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.deploys.unlock", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListForms:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_forms(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "form1",
                    "name": "contact",
                    "paths": ["/contact"],
                    "submission_count": 42,
                    "created_at": "2026-01-01",
                },
            ],
        )

        result = self.adapter.execute("netlify.forms.list", {"site_id": "site1"}, CREDS)

        assert len(result["forms"]) == 1
        assert result["forms"][0]["name"] == "contact"
        assert result["forms"][0]["submission_count"] == 42

    def test_missing_site_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.forms.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListFormSubmissions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_submissions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "sub1",
                    "number": 1,
                    "data": {"email": "test@example.com", "message": "hello"},
                    "created_at": "2026-01-01",
                },
            ],
        )

        result = self.adapter.execute(
            "netlify.forms.list_submissions", {"form_id": "form1"}, CREDS
        )

        assert len(result["submissions"]) == 1
        assert result["submissions"][0]["data"]["email"] == "test@example.com"

    def test_missing_form_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.forms.list_submissions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListEnvVars:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_env_vars(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "site1",
                "build_settings": {
                    "env": {"NODE_ENV": "production", "API_KEY": "secret"}
                },
            },
        )

        result = self.adapter.execute("netlify.env.list", {"site_id": "site1"}, CREDS)

        assert len(result["variables"]) == 2
        keys = {v["key"] for v in result["variables"]}
        assert "NODE_ENV" in keys
        assert "API_KEY" in keys

    @patch("adapter.requests.Session.request")
    def test_empty_env(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "site1", "build_settings": {"env": {}}}
        )

        result = self.adapter.execute("netlify.env.list", {"site_id": "site1"}, CREDS)

        assert result["variables"] == []


class TestSetEnvVar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sets_env_var(self, mock_request):
        # First call: GET site to read existing env
        # Second call: PATCH to update env
        mock_request.side_effect = [
            MockResponse(
                200, {"id": "site1", "build_settings": {"env": {"EXISTING": "val"}}}
            ),
            MockResponse(200, {"id": "site1"}),
        ]

        result = self.adapter.execute(
            "netlify.env.set",
            {
                "site_id": "site1",
                "key": "NEW_VAR",
                "value": "new_val",
            },
            CREDS,
        )

        assert result["key"] == "NEW_VAR"
        assert result["set"] is True

        # Verify the PATCH call included both existing and new env vars
        _, kwargs = mock_request.call_args
        env = kwargs["json"]["build_settings"]["env"]
        assert env["EXISTING"] == "val"
        assert env["NEW_VAR"] == "new_val"

    def test_missing_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.env.set", {"site_id": "site1", "value": "v"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_value(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.env.set", {"site_id": "site1", "key": "k"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteEnvVar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_env_var(self, mock_request):
        mock_request.side_effect = [
            MockResponse(
                200,
                {
                    "id": "site1",
                    "build_settings": {"env": {"KEY1": "v1", "KEY2": "v2"}},
                },
            ),
            MockResponse(200, {"id": "site1"}),
        ]

        result = self.adapter.execute(
            "netlify.env.delete", {"site_id": "site1", "key": "KEY1"}, CREDS
        )

        assert result["key"] == "KEY1"
        assert result["deleted"] is True

        _, kwargs = mock_request.call_args
        env = kwargs["json"]["build_settings"]["env"]
        assert "KEY1" not in env
        assert env["KEY2"] == "v2"


class TestListBuildHooks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_build_hooks(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "hook1",
                    "title": "CI trigger",
                    "branch": "main",
                    "url": "https://api.netlify.com/build_hooks/hook1",
                    "created_at": "2026-01-01",
                },
            ],
        )

        result = self.adapter.execute(
            "netlify.hooks.list_build_hooks", {"site_id": "site1"}, CREDS
        )

        assert len(result["build_hooks"]) == 1
        assert result["build_hooks"][0]["title"] == "CI trigger"

    def test_missing_site_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.hooks.list_build_hooks", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateBuildHook:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_build_hook(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "hook2",
                "title": "Deploy hook",
                "branch": "staging",
                "url": "https://api.netlify.com/build_hooks/hook2",
            },
        )

        result = self.adapter.execute(
            "netlify.hooks.create_build_hook",
            {
                "site_id": "site1",
                "title": "Deploy hook",
                "branch": "staging",
            },
            CREDS,
        )

        assert result["build_hook"]["id"] == "hook2"
        assert result["build_hook"]["branch"] == "staging"

    def test_missing_title(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.hooks.create_build_hook", {"site_id": "site1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestTriggerBuild:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_triggers_build(self, mock_request):
        mock_request.return_value = MockResponse(200, {})

        result = self.adapter.execute(
            "netlify.hooks.trigger_build",
            {
                "build_hook_url": "https://api.netlify.com/build_hooks/hook1",
            },
            CREDS,
        )

        assert result["triggered"] is True
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == "https://api.netlify.com/build_hooks/hook1"

    def test_missing_url(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.hooks.trigger_build", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_trigger_failure(self, mock_request):
        mock_request.return_value = MockResponse(500, text="Internal Server Error")

        with pytest.raises(ExecutionError):
            self.adapter.execute(
                "netlify.hooks.trigger_build",
                {
                    "build_hook_url": "https://api.netlify.com/build_hooks/hook1",
                },
                CREDS,
            )


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.list", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.list", {}, CREDS)
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_204_returns_empty_dict(self, mock_request):
        mock_request.return_value = MockResponse(204)

        adapter = NetlifyAdapter()
        result = adapter._do_request("DELETE", "/test", CREDS)
        assert result == {}


class TestUpdateSite:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_updates_site(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "site1",
                "name": "renamed",
                "url": "https://renamed.netlify.app",
                "custom_domain": "example.com",
                "state": "current",
                "updated_at": "2026-02-01",
            },
        )

        result = self.adapter.execute(
            "netlify.sites.update",
            {
                "site_id": "site1",
                "patch": {"name": "renamed"},
            },
            CREDS,
        )

        assert result["site"]["name"] == "renamed"
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert kwargs["json"] == {"name": "renamed"}


class TestDeleteSite:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_site(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.sites.delete",
            {"site_id": "site1"},
            CREDS,
        )

        assert result == {"deleted": True, "site_id": "site1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestRestoreDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_restores_deploy(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"id": "dep1", "state": "ready", "deploy_url": "u", "published_at": "p"},
        )

        result = self.adapter.execute(
            "netlify.deploys.restore",
            {"site_id": "site1", "deploy_id": "dep1"},
            CREDS,
        )

        assert result["deploy"]["id"] == "dep1"
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/site1/deploys/dep1/restore")


class TestCancelDeploy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cancels_deploy(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "dep1", "state": "error"})

        result = self.adapter.execute(
            "netlify.deploys.cancel",
            {"deploy_id": "dep1"},
            CREDS,
        )

        assert result["deploy"]["state"] == "error"
        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/deploys/dep1/cancel")


class TestDeleteSubmission:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_submission(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.forms.delete_submission",
            {"submission_id": "sub1"},
            CREDS,
        )

        assert result == {"deleted": True, "submission_id": "sub1"}


class TestDeleteBuildHook:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_build_hook(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.hooks.delete_build_hook",
            {"site_id": "site1", "hook_id": "hook1"},
            CREDS,
        )

        assert result == {"deleted": True, "hook_id": "hook1"}


class TestListFunctions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_functions(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "fs1",
                    "branch": "main",
                    "provider": "aws",
                    "functions": [
                        {"id": "f1", "n": "api", "runtime": "nodejs18.x"},
                        {"id": "f2", "n": "cron", "runtime": "nodejs18.x"},
                    ],
                },
                {"id": "fs2", "branch": "dev", "functions": [{"id": "f3", "n": "x"}]},
            ],
        )

        result = self.adapter.execute(
            "netlify.functions.list", {"site_id": "site1"}, CREDS
        )

        assert [f["id"] for f in result["functions"]] == ["f1", "f2", "f3"]
        assert result["functions"][0]["name"] == "api"
        assert result["functions"][0]["runtime"] == "nodejs18.x"
        assert result["functions"][2]["branch"] == "dev"
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/sites/site1/functions")

    def test_missing_site_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.functions.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDnsZones:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_zones(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "z1", "name": "example.com"}]
        )

        result = self.adapter.execute("netlify.dns_zones.list", {}, CREDS)

        assert len(result["zones"]) == 1
        assert result["zones"][0]["name"] == "example.com"

    @patch("adapter.requests.Session.request")
    def test_list_records(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "r1",
                    "hostname": "www.example.com",
                    "type": "A",
                    "value": "1.2.3.4",
                }
            ],
        )

        result = self.adapter.execute(
            "netlify.dns_zones.list_records", {"zone_id": "z1"}, CREDS
        )

        assert len(result["records"]) == 1
        assert result["records"][0]["type"] == "A"

    @patch("adapter.requests.Session.request")
    def test_create_record(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "r2",
                "hostname": "api.example.com",
                "type": "A",
                "value": "1.2.3.4",
                "ttl": 300,
            },
        )

        result = self.adapter.execute(
            "netlify.dns_zones.create_record",
            {
                "zone_id": "z1",
                "type": "A",
                "hostname": "api.example.com",
                "value": "1.2.3.4",
                "ttl": 300,
            },
            CREDS,
        )

        assert result["record"]["id"] == "r2"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["type"] == "A"

    @patch("adapter.requests.Session.request")
    def test_delete_record(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.dns_zones.delete_record",
            {"zone_id": "z1", "record_id": "r1"},
            CREDS,
        )

        assert result == {"deleted": True, "record_id": "r1"}


class TestNotifications:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_notifications(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "h1",
                    "site_id": "site1",
                    "type": "url",
                    "event": "deploy_succeeded",
                    "data": {"url": "https://example.com/hook"},
                },
            ],
        )

        result = self.adapter.execute(
            "netlify.notifications.list", {"site_id": "site1"}, CREDS
        )

        assert len(result["notifications"]) == 1
        assert result["notifications"][0]["event"] == "deploy_succeeded"

    @patch("adapter.requests.Session.request")
    def test_create_notification(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "h2",
                "site_id": "site1",
                "type": "email",
                "event": "submission_created",
            },
        )

        result = self.adapter.execute(
            "netlify.notifications.create",
            {
                "site_id": "site1",
                "event": "submission_created",
                "type": "email",
                "data": {"email": "alerts@example.com"},
            },
            CREDS,
        )

        assert result["notification"]["id"] == "h2"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["event"] == "submission_created"

    @patch("adapter.requests.Session.request")
    def test_delete_notification(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.notifications.delete",
            {"hook_id": "h1"},
            CREDS,
        )

        assert result == {"deleted": True, "hook_id": "h1"}


class TestAccounts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_accounts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [{"id": "acc1", "name": "Team", "slug": "team", "billing_details": "x"}],
        )

        result = self.adapter.execute("netlify.accounts.list", {"minimal": True}, CREDS)

        assert result["accounts"][0]["slug"] == "team"
        assert "billing_details" not in result["accounts"][0]
        args, kwargs = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/accounts")
        assert kwargs["params"] == {"minimal": True}

    @patch("adapter.requests.Session.request")
    def test_get_account_encodes_id(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "a/b"})

        self.adapter.execute("netlify.accounts.get", {"account_id": "a/b"}, CREDS)

        args, _ = mock_request.call_args
        assert args[1].endswith("/accounts/a%2Fb")

    @patch("adapter.requests.Session.request")
    def test_create_account(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "acc2", "name": "New"})

        result = self.adapter.execute(
            "netlify.accounts.create",
            {"name": "New", "type_id": "pro", "period": "monthly"},
            CREDS,
        )

        assert result["account"]["id"] == "acc2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"name": "New", "type_id": "pro", "period": "monthly"}

    @patch("adapter.requests.Session.request")
    def test_billed_creates_are_not_retried(self, mock_request):
        mock_request.return_value = MockResponse(503, text="unavailable")
        calls = [
            ("netlify.accounts.create", {"name": "New", "type_id": "pro"}),
            ("netlify.agent_runners.create", {"site_id": "s1", "prompt": "Fix"}),
            (
                "netlify.agent_runners.create_session",
                {"agent_runner_id": "ar1", "prompt": "More"},
            ),
        ]

        for capability, params in calls:
            mock_request.reset_mock()
            with pytest.raises(ExecutionError) as exc:
                self.adapter.execute(capability, params, CREDS)
            assert exc.value.code == "UPSTREAM_ERROR"
            assert exc.value.retryable is True
            assert mock_request.call_count == 1

    def test_create_account_requires_type(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.accounts.create", {"name": "New"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_account(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "acc1", "name": "Renamed"})

        result = self.adapter.execute(
            "netlify.accounts.update", {"account_id": "acc1", "name": "Renamed"}, CREDS
        )

        assert result["account"]["name"] == "Renamed"
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/accounts/acc1")
        assert kwargs["json"] == {"name": "Renamed"}

    def test_update_account_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.accounts.update", {"account_id": "a"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_cancel_account(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.accounts.cancel", {"account_id": "acc1"}, CREDS
        )

        assert result == {"cancelled": True, "account_id": "acc1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_list_types(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "pro", "name": "Pro", "monthly_dollar_price": 19}]
        )

        result = self.adapter.execute("netlify.accounts.list_types", {}, CREDS)

        assert result["account_types"][0]["monthly_dollar_price"] == 19
        args, _ = mock_request.call_args
        assert args[1].endswith("/accounts/types")

    @patch("adapter.requests.Session.request")
    def test_list_audit_events(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "ev1", "account_id": "acc1", "payload": {"action": "x"}}]
        )

        result = self.adapter.execute(
            "netlify.accounts.list_audit_events",
            {"account_id": "acc1", "log_type": "user", "page": 2},
            CREDS,
        )

        assert result["events"][0]["payload"] == {"action": "x"}
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/accounts/acc1/audit")
        assert kwargs["params"] == {"log_type": "user", "page": 2}

    @patch("adapter.requests.Session.request")
    def test_list_payment_methods(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "pm1", "method_name": "card", "state": "valid"}]
        )

        result = self.adapter.execute(
            "netlify.accounts.list_payment_methods", {}, CREDS
        )

        assert result["payment_methods"][0]["id"] == "pm1"
        args, _ = mock_request.call_args
        assert args[1].endswith("/billing/payment_methods")


class TestMembers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_members(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "m1", "email": "a@example.com", "role": "Owner"}]
        )

        result = self.adapter.execute(
            "netlify.members.list", {"account_slug": "team"}, CREDS
        )

        assert result["members"][0]["role"] == "Owner"
        args, _ = mock_request.call_args
        assert args[1].endswith("/team/members")

    @patch("adapter.requests.Session.request")
    def test_get_member(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "m1", "role": "Developer"})

        result = self.adapter.execute(
            "netlify.members.get", {"account_slug": "team", "member_id": "m1"}, CREDS
        )

        assert result["member"]["role"] == "Developer"
        args, _ = mock_request.call_args
        assert args[1].endswith("/team/members/m1")

    @patch("adapter.requests.Session.request")
    def test_add_member(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "m2", "email": "b@example.com"}]
        )

        result = self.adapter.execute(
            "netlify.members.add",
            {"account_slug": "team", "email": "b@example.com", "role": "Developer"},
            CREDS,
        )

        assert result["members"][0]["id"] == "m2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"email": "b@example.com", "role": "Developer"}

    @patch("adapter.requests.Session.request")
    def test_update_member(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "m1", "role": "Reviewer"})

        self.adapter.execute(
            "netlify.members.update",
            {
                "account_slug": "team",
                "member_id": "m1",
                "site_access": "selected",
                "site_ids": ["s1"],
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"site_access": "selected", "site_ids": ["s1"]}

    @patch("adapter.requests.Session.request")
    def test_remove_member(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.members.remove", {"account_slug": "team", "member_id": "m1"}, CREDS
        )

        assert result == {"removed": True, "member_id": "m1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestSiteLifecycle:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_sites_passes_name(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute("netlify.sites.list", {"name": "blog"}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"name": "blog"}

    @patch("adapter.requests.Session.request")
    def test_create_site_in_team(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "s1", "name": "blog", "password": "hunter2"}
        )

        result = self.adapter.execute(
            "netlify.sites.create",
            {"name": "blog", "account_slug": "team", "configure_dns": True},
            CREDS,
        )

        assert result["site"]["id"] == "s1"
        assert "password" not in result["site"]
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/api/v1/team/sites")
        assert kwargs["json"] == {"name": "blog"}
        assert kwargs["params"] == {"configure_dns": True}

    @patch("adapter.requests.Session.request")
    def test_create_site_personal(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "s1"})

        self.adapter.execute("netlify.sites.create", {"name": "blog"}, CREDS)

        args, _ = mock_request.call_args
        assert args[1].endswith("/api/v1/sites")

    @patch("adapter.requests.Session.request")
    def test_list_team_sites(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "s1", "name": "blog"}])

        result = self.adapter.execute(
            "netlify.sites.list_for_team", {"account_slug": "team", "page": 2}, CREDS
        )

        assert result["sites"][0]["name"] == "blog"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/team/sites")
        assert kwargs["params"] == {"page": 2}

    @patch("adapter.requests.Session.request")
    def test_enable_site(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute("netlify.sites.enable", {"site_id": "s1"}, CREDS)

        assert result == {"enabled": True, "site_id": "s1"}
        args, _ = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/sites/s1/enable")

    @patch("adapter.requests.Session.request")
    def test_disable_site(self, mock_request):
        mock_request.return_value = MockResponse(204)

        self.adapter.execute(
            "netlify.sites.disable", {"site_id": "s1", "reason": "abuse"}, CREDS
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/disable")
        assert kwargs["params"] == {"reason": "abuse"}

    def test_disable_site_requires_reason(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.disable", {"site_id": "s1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_unlink_repo(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "s1", "name": "blog"})

        result = self.adapter.execute(
            "netlify.sites.unlink_repo", {"site_id": "s1"}, CREDS
        )

        assert result["site"]["id"] == "s1"
        args, _ = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/sites/s1/unlink_repo")

    @patch("adapter.requests.Session.request")
    def test_rollback_site(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.sites.rollback", {"site_id": "s1"}, CREDS
        )

        assert result["rolled_back"] is True
        args, _ = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/sites/s1/rollback")

    @patch("adapter.requests.Session.request")
    def test_purge_cache(self, mock_request):
        mock_request.return_value = MockResponse(202)

        self.adapter.execute(
            "netlify.sites.purge_cache",
            {"site_id": "s1", "cache_tags": ["product"]},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/purge")
        assert kwargs["json"] == {"site_id": "s1", "cache_tags": ["product"]}

    @patch("adapter.requests.Session.request")
    def test_site_path_is_encoded(self, mock_request):
        mock_request.return_value = MockResponse(204)

        self.adapter.execute("netlify.sites.enable", {"site_id": "../user"}, CREDS)

        args, _ = mock_request.call_args
        assert args[1] == "https://api.netlify.com/api/v1/sites/..%2Fuser/enable"


class TestSiteMetadataAndFiles:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_metadata(self, mock_request):
        mock_request.return_value = MockResponse(200, {"owner": "web"})

        result = self.adapter.execute(
            "netlify.sites.get_metadata", {"site_id": "s1"}, CREDS
        )

        assert result == {"metadata": {"owner": "web"}}
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/metadata")

    @patch("adapter.requests.Session.request")
    def test_update_metadata(self, mock_request):
        mock_request.return_value = MockResponse(204)

        self.adapter.execute(
            "netlify.sites.update_metadata",
            {"site_id": "s1", "metadata": {"owner": "web"}},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"owner": "web"}

    def test_update_metadata_requires_object(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.sites.update_metadata", {"site_id": "s1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_deployed_branches(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "b1", "name": "main", "deploy_id": "d1"}]
        )

        result = self.adapter.execute(
            "netlify.sites.list_deployed_branches", {"site_id": "s1"}, CREDS
        )

        assert result["branches"][0]["name"] == "main"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/deployed-branches")

    @patch("adapter.requests.Session.request")
    def test_list_files(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "/index.html", "path": "/index.html", "sha": "abc"}]
        )

        result = self.adapter.execute(
            "netlify.sites.list_files", {"site_id": "s1"}, CREDS
        )

        assert result["files"][0]["sha"] == "abc"
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/sites/s1/files")

    @patch("adapter.requests.Session.request")
    def test_get_file(self, mock_request):
        mock_request.return_value = MockResponse(200, {"path": "/a b/index.html"})

        self.adapter.execute(
            "netlify.sites.get_file",
            {"site_id": "s1", "file_path": "/a b/index.html"},
            CREDS,
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/files/a%20b/index.html")

    def test_get_file_rejects_traversal(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.sites.get_file",
                {"site_id": "s1", "file_path": "../../user"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestSiteDnsAndTls:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_dns(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "z1", "name": "example.com"}]
        )

        result = self.adapter.execute("netlify.sites.get_dns", {"site_id": "s1"}, CREDS)

        assert result["zones"][0]["name"] == "example.com"
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/sites/s1/dns")

    @patch("adapter.requests.Session.request")
    def test_configure_dns(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "z1"}])

        self.adapter.execute("netlify.sites.configure_dns", {"site_id": "s1"}, CREDS)

        args, _ = mock_request.call_args
        assert args[0] == "PUT"

    @patch("adapter.requests.Session.request")
    def test_get_ssl(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"state": "issued", "domains": ["example.com"]}
        )

        result = self.adapter.execute("netlify.sites.get_ssl", {"site_id": "s1"}, CREDS)

        assert result["certificate"]["state"] == "issued"
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/sites/s1/ssl")

    @patch("adapter.requests.Session.request")
    def test_provision_ssl_custom_cert(self, mock_request):
        mock_request.return_value = MockResponse(200, {"state": "custom"})

        self.adapter.execute(
            "netlify.sites.provision_ssl",
            {"site_id": "s1", "certificate": "CERT", "key": "KEY"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/s1/ssl")
        assert kwargs["params"] == {"certificate": "CERT", "key": "KEY"}

    @patch("adapter.requests.Session.request")
    def test_provision_ssl_network_error_hides_key(self, mock_request):
        mock_request.side_effect = requests.ConnectionError(
            "Max retries exceeded with url: /api/v1/sites/s1/ssl?key=SECRET-KEY"
        )
        self.adapter.http.max_retries = 0

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.sites.provision_ssl",
                {"site_id": "s1", "certificate": "CERT", "key": "SECRET-KEY"},
                CREDS,
            )

        assert exc.value.code == "UPSTREAM_ERROR"
        assert exc.value.retryable is True
        assert "SECRET-KEY" not in str(exc.value)
        assert "SECRET-KEY" not in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_list_certificates(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"state": "issued"}])

        result = self.adapter.execute(
            "netlify.sites.list_certificates",
            {"site_id": "s1", "domain": "example.com"},
            CREDS,
        )

        assert len(result["certificates"]) == 1
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"domain": "example.com"}


class TestDeploysById:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_deploys_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute(
            "netlify.deploys.list",
            {
                "site_id": "s1",
                "production": True,
                "state": "ready",
                "branch": "main",
                "deploy_previews": False,
                "latest_published": True,
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {
            "production": True,
            "state": "ready",
            "branch": "main",
            "deploy-previews": False,
            "latest-published": True,
        }

    @patch("adapter.requests.Session.request")
    def test_get_deploy_by_id_drops_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "d1", "state": "ready", "skew_protection_token": "secret"}
        )

        result = self.adapter.execute(
            "netlify.deploys.get_by_id", {"deploy_id": "d1"}, CREDS
        )

        assert result["deploy"]["state"] == "ready"
        assert "skew_protection_token" not in result["deploy"]
        args, _ = mock_request.call_args
        assert args[1].endswith("/deploys/d1")

    @patch("adapter.requests.Session.request")
    def test_delete_deploy(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.deploys.delete", {"deploy_id": "d1"}, CREDS
        )

        assert result == {"deleted": True, "deploy_id": "d1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestBuilds:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_builds(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "b1", "deploy_id": "d1", "done": True}]
        )

        result = self.adapter.execute(
            "netlify.builds.list", {"site_id": "s1", "per_page": 5}, CREDS
        )

        assert result["builds"][0]["done"] is True
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/builds")
        assert kwargs["params"] == {"per_page": 5}

    @patch("adapter.requests.Session.request")
    def test_start_build(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "b2", "done": False})

        result = self.adapter.execute(
            "netlify.builds.start",
            {"site_id": "s1", "branch": "main", "clear_cache": True},
            CREDS,
        )

        assert result["build"]["id"] == "b2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["params"] == {"branch": "main", "clear_cache": True}

    @patch("adapter.requests.Session.request")
    def test_get_build(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "b1", "error": None})

        self.adapter.execute("netlify.builds.get", {"build_id": "b1"}, CREDS)

        args, _ = mock_request.call_args
        assert args[1].endswith("/builds/b1")

    @patch("adapter.requests.Session.request")
    def test_get_team_status(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"active": 1, "enqueued": 2}])

        result = self.adapter.execute(
            "netlify.builds.get_team_status", {"account_id": "acc1"}, CREDS
        )

        assert result["status"][0]["enqueued"] == 2
        args, _ = mock_request.call_args
        assert args[1].endswith("/api/v1/acc1/builds/status")


class TestBuildHookDetails:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_build_hook(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "h1", "title": "CI"})

        result = self.adapter.execute(
            "netlify.hooks.get_build_hook", {"site_id": "s1", "hook_id": "h1"}, CREDS
        )

        assert result["build_hook"]["title"] == "CI"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/build_hooks/h1")

    @patch("adapter.requests.Session.request")
    def test_update_build_hook(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.hooks.update_build_hook",
            {"site_id": "s1", "hook_id": "h1", "branch": "dev"},
            CREDS,
        )

        assert result == {"updated": True, "hook_id": "h1"}
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"branch": "dev"}

    def test_update_build_hook_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.hooks.update_build_hook",
                {"site_id": "s1", "hook_id": "h1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestSiteForms:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_delete_form(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.forms.delete", {"site_id": "s1", "form_id": "f1"}, CREDS
        )

        assert result == {"deleted": True, "form_id": "f1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/sites/s1/forms/f1")

    @patch("adapter.requests.Session.request")
    def test_delete_form_rejects_dot_segment(self, mock_request):
        for form_id in ("..", "."):
            with pytest.raises(ExecutionError) as exc:
                self.adapter.execute(
                    "netlify.forms.delete", {"site_id": "s1", "form_id": form_id}, CREDS
                )
            assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_list_site_submissions(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "sub1", "email": "a@example.com", "data": {"x": 1}}]
        )

        result = self.adapter.execute(
            "netlify.forms.list_site_submissions", {"site_id": "s1", "page": 3}, CREDS
        )

        assert result["submissions"][0]["email"] == "a@example.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/submissions")
        assert kwargs["params"] == {"page": 3}

    @patch("adapter.requests.Session.request")
    def test_get_submission_unwraps_list(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "sub1", "number": 7}])

        result = self.adapter.execute(
            "netlify.forms.get_submission", {"submission_id": "sub1"}, CREDS
        )

        assert result["submission"]["number"] == 7
        args, _ = mock_request.call_args
        assert args[1].endswith("/submissions/sub1")


class TestNotificationDetails:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_notifications_filters(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute(
            "netlify.notifications.list",
            {"site_id": "s&1", "form_id": "f1", "event": "submission_created"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/hooks")
        assert kwargs["params"] == {
            "site_id": "s&1",
            "form_id": "f1",
            "event": "submission_created",
        }

    @patch("adapter.requests.Session.request")
    def test_get_notification(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "h1", "event": "deploy_failed"}
        )

        result = self.adapter.execute(
            "netlify.notifications.get", {"hook_id": "h1"}, CREDS
        )

        assert result["notification"]["event"] == "deploy_failed"
        args, _ = mock_request.call_args
        assert args[1].endswith("/hooks/h1")

    @patch("adapter.requests.Session.request")
    def test_hook_signing_secret_is_scrubbed(self, mock_request):
        hook = {
            "id": "h1",
            "type": "url",
            "data": {"url": "https://example.com/hook", "signature_secret": "jws"},
        }
        mock_request.return_value = MockResponse(200, hook)

        got = self.adapter.execute(
            "netlify.notifications.get", {"hook_id": "h1"}, CREDS
        )

        assert got["notification"]["data"] == {"url": "https://example.com/hook"}

        mock_request.return_value = MockResponse(200, [hook])
        listed = self.adapter.execute(
            "netlify.notifications.list", {"site_id": "s1"}, CREDS
        )

        assert listed["notifications"][0]["data"] == {"url": "https://example.com/hook"}

    @patch("adapter.requests.Session.request")
    def test_update_notification(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "h1", "disabled": True})

        result = self.adapter.execute(
            "netlify.notifications.update", {"hook_id": "h1", "disabled": True}, CREDS
        )

        assert result["notification"]["disabled"] is True
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"disabled": True}

    def test_update_notification_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.notifications.update", {"hook_id": "h1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_enable_notification(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "h1", "disabled": False})

        self.adapter.execute("netlify.notifications.enable", {"hook_id": "h1"}, CREDS)

        args, _ = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/hooks/h1/enable")

    @patch("adapter.requests.Session.request")
    def test_list_types(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"name": "url", "events": ["deploy_created"], "fields": []}]
        )

        result = self.adapter.execute(
            "netlify.notifications.list_types", {"site_id": "s1"}, CREDS
        )

        assert result["types"][0]["name"] == "url"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/hooks/types")
        assert kwargs["params"] == {"site_id": "s1"}


class TestTeamEnvVars:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_vars(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "key": "API_URL",
                    "scopes": ["builds"],
                    "is_secret": False,
                    "values": [{"id": "v1", "value": "https://x", "context": "all"}],
                    "updated_by": {"id": "u1"},
                }
            ],
        )

        result = self.adapter.execute(
            "netlify.env.list_vars",
            {"account_id": "acc1", "site_id": "s1", "context_name": "production"},
            CREDS,
        )

        var = result["variables"][0]
        assert var["key"] == "API_URL"
        assert var["values"][0]["context"] == "all"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/accounts/acc1/env")
        assert kwargs["params"] == {"context_name": "production", "site_id": "s1"}

    @patch("adapter.requests.Session.request")
    def test_get_var_encodes_key(self, mock_request):
        mock_request.return_value = MockResponse(200, {"key": "A/B", "values": []})

        self.adapter.execute(
            "netlify.env.get_var", {"account_id": "acc1", "key": "A/B"}, CREDS
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/accounts/acc1/env/A%2FB")

    @patch("adapter.requests.Session.request")
    def test_create_vars(self, mock_request):
        mock_request.return_value = MockResponse(201, [{"key": "TOKEN", "values": []}])
        env_vars = [{"key": "TOKEN", "values": [{"value": "x", "context": "all"}]}]

        result = self.adapter.execute(
            "netlify.env.create_vars",
            {"account_id": "acc1", "site_id": "s1", "env_vars": env_vars},
            CREDS,
        )

        assert result["variables"][0]["key"] == "TOKEN"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == env_vars
        assert kwargs["params"] == {"site_id": "s1"}

    def test_create_vars_requires_list(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.env.create_vars", {"account_id": "acc1", "env_vars": []}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_var_renames(self, mock_request):
        mock_request.return_value = MockResponse(200, {"key": "NEW"})

        values = [{"value": "v", "context": "all"}]
        self.adapter.execute(
            "netlify.env.update_var",
            {
                "account_id": "acc1",
                "key": "OLD",
                "new_key": "NEW",
                "values": values,
                "is_secret": True,
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/accounts/acc1/env/OLD")
        assert kwargs["json"] == {"key": "NEW", "values": values, "is_secret": True}

    @patch("adapter.requests.Session.request")
    def test_update_var_requires_values(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.env.update_var",
                {"account_id": "acc1", "key": "OLD", "new_key": "NEW"},
                CREDS,
            )

        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_set_var_value(self, mock_request):
        mock_request.return_value = MockResponse(201, {"key": "A"})

        self.adapter.execute(
            "netlify.env.set_var_value",
            {"account_id": "acc1", "key": "A", "value": "1", "context": "production"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert kwargs["json"] == {"value": "1", "context": "production"}

    def test_set_var_value_requires_value(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.env.set_var_value", {"account_id": "acc1", "key": "A"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_var(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.env.delete_var", {"account_id": "acc1", "key": "A"}, CREDS
        )

        assert result == {"deleted": True, "key": "A"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_delete_var_value(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.env.delete_var_value",
            {"account_id": "acc1", "key": "A", "value_id": "v1"},
            CREDS,
        )

        assert result["value_id"] == "v1"
        args, _ = mock_request.call_args
        assert args[1].endswith("/accounts/acc1/env/A/value/v1")


class TestDnsZoneManagement:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_zones_by_team(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute("netlify.dns_zones.list", {"account_slug": "team"}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"account_slug": "team"}

    @patch("adapter.requests.Session.request")
    def test_create_record_srv_fields(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "r1", "type": "SRV"})

        self.adapter.execute(
            "netlify.dns_zones.create_record",
            {
                "zone_id": "z1",
                "type": "SRV",
                "hostname": "_sip._tcp",
                "value": "sip.example.com",
                "priority": 10,
                "weight": 5,
                "port": 5060,
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["json"]["weight"] == 5
        assert kwargs["json"]["port"] == 5060

    @patch("adapter.requests.Session.request")
    def test_create_zone(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "z1", "name": "example.com", "dns_servers": ["dns1"]}
        )

        result = self.adapter.execute(
            "netlify.dns_zones.create",
            {"name": "example.com", "account_slug": "team"},
            CREDS,
        )

        assert result["zone"]["dns_servers"] == ["dns1"]
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/dns_zones")
        assert kwargs["json"] == {"name": "example.com", "account_slug": "team"}

    @patch("adapter.requests.Session.request")
    def test_get_zone_includes_records(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"id": "z1", "name": "example.com", "records": [{"id": "r1", "type": "A"}]},
        )

        result = self.adapter.execute("netlify.dns_zones.get", {"zone_id": "z1"}, CREDS)

        assert result["zone"]["records"][0]["type"] == "A"
        args, _ = mock_request.call_args
        assert args[1].endswith("/dns_zones/z1")

    @patch("adapter.requests.Session.request")
    def test_delete_zone(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.dns_zones.delete", {"zone_id": "z1"}, CREDS
        )

        assert result == {"deleted": True, "zone_id": "z1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_transfer_zone(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "z1", "account_id": "acc2"}
        )

        result = self.adapter.execute(
            "netlify.dns_zones.transfer",
            {
                "zone_id": "z1",
                "account_id": "acc1",
                "transfer_account_id": "acc2",
                "transfer_user_id": "u2",
            },
            CREDS,
        )

        assert result["zone"]["account_id"] == "acc2"
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/dns_zones/z1/transfer")
        assert kwargs["params"]["transfer_user_id"] == "u2"

    def test_transfer_zone_requires_target(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.dns_zones.transfer",
                {"zone_id": "z1", "account_id": "acc1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_get_record(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "r1", "hostname": "www.example.com", "type": "CNAME"}
        )

        result = self.adapter.execute(
            "netlify.dns_zones.get_record", {"zone_id": "z1", "record_id": "r1"}, CREDS
        )

        assert result["record"]["type"] == "CNAME"
        args, _ = mock_request.call_args
        assert args[1].endswith("/dns_zones/z1/dns_records/r1")


class TestSnippets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_snippets(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": 1, "title": "Analytics"}])

        result = self.adapter.execute("netlify.snippets.list", {"site_id": "s1"}, CREDS)

        assert result["snippets"][0]["title"] == "Analytics"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/snippets")

    @patch("adapter.requests.Session.request")
    def test_get_snippet(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 1, "general": "<script>"})

        result = self.adapter.execute(
            "netlify.snippets.get", {"site_id": "s1", "snippet_id": "1"}, CREDS
        )

        assert result["snippet"]["general"] == "<script>"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/snippets/1")

    @patch("adapter.requests.Session.request")
    def test_create_snippet(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 2, "title": "Chat"})

        self.adapter.execute(
            "netlify.snippets.create",
            {
                "site_id": "s1",
                "title": "Chat",
                "general": "<script></script>",
                "general_position": "footer",
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {
            "title": "Chat",
            "general": "<script></script>",
            "general_position": "footer",
        }

    def test_create_snippet_requires_title(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.snippets.create", {"site_id": "s1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_snippet(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.snippets.update",
            {"site_id": "s1", "snippet_id": "2", "title": "Chat v2"},
            CREDS,
        )

        assert result == {"updated": True, "snippet_id": "2"}
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"title": "Chat v2"}

    @patch("adapter.requests.Session.request")
    def test_delete_snippet(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.snippets.delete", {"site_id": "s1", "snippet_id": "2"}, CREDS
        )

        assert result == {"deleted": True, "snippet_id": "2"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestDeployKeys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_deploy_keys(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "k1", "public_key": "ssh-rsa AAA", "created_at": "2026-01-01"}]
        )

        result = self.adapter.execute("netlify.deploy_keys.list", {}, CREDS)

        assert result["deploy_keys"][0]["public_key"] == "ssh-rsa AAA"
        args, _ = mock_request.call_args
        assert args[1].endswith("/deploy_keys")

    @patch("adapter.requests.Session.request")
    def test_get_deploy_key(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "k1"})

        self.adapter.execute("netlify.deploy_keys.get", {"key_id": "k1"}, CREDS)

        args, _ = mock_request.call_args
        assert args[1].endswith("/deploy_keys/k1")

    @patch("adapter.requests.Session.request")
    def test_create_deploy_key(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "k2", "public_key": "ssh"})

        result = self.adapter.execute("netlify.deploy_keys.create", {}, CREDS)

        assert result["deploy_key"]["id"] == "k2"
        args, _ = mock_request.call_args
        assert args[0] == "POST"

    @patch("adapter.requests.Session.request")
    def test_delete_deploy_key(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.deploy_keys.delete", {"key_id": "k1"}, CREDS
        )

        assert result == {"deleted": True, "key_id": "k1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestSplitTests:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_split_tests(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "t1", "active": True}])

        result = self.adapter.execute(
            "netlify.split_tests.list", {"site_id": "s1"}, CREDS
        )

        assert result["split_tests"][0]["active"] is True
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/traffic_splits")

    @patch("adapter.requests.Session.request")
    def test_get_split_test(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "t1", "path": "/"})

        self.adapter.execute(
            "netlify.split_tests.get", {"site_id": "s1", "split_test_id": "t1"}, CREDS
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/traffic_splits/t1")

    @patch("adapter.requests.Session.request")
    def test_create_split_test(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "t2"})

        result = self.adapter.execute(
            "netlify.split_tests.create",
            {"site_id": "s1", "branch_tests": {"main": 80, "beta": 20}},
            CREDS,
        )

        assert result["split_test"]["id"] == "t2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"branch_tests": {"main": 80, "beta": 20}}

    def test_create_split_test_requires_branches(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.split_tests.create", {"site_id": "s1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update_split_test(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "t1"})

        self.adapter.execute(
            "netlify.split_tests.update",
            {"site_id": "s1", "split_test_id": "t1", "branch_tests": {"main": 50}},
            CREDS,
        )

        args, _ = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/sites/s1/traffic_splits/t1")

    @patch("adapter.requests.Session.request")
    def test_publish_and_unpublish(self, mock_request):
        mock_request.return_value = MockResponse(204)

        published = self.adapter.execute(
            "netlify.split_tests.publish",
            {"site_id": "s1", "split_test_id": "t1"},
            CREDS,
        )
        assert mock_request.call_args[0][1].endswith("/traffic_splits/t1/publish")
        unpublished = self.adapter.execute(
            "netlify.split_tests.unpublish",
            {"site_id": "s1", "split_test_id": "t1"},
            CREDS,
        )
        assert mock_request.call_args[0][1].endswith("/traffic_splits/t1/unpublish")

        assert published["published"] is True
        assert unpublished["published"] is False


class TestFunctionsFilter:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_functions_filter(self, mock_request):
        mock_request.return_value = MockResponse(200, [])

        self.adapter.execute(
            "netlify.functions.list", {"site_id": "s1", "filter": "api"}, CREDS
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"filter": "api"}


class TestAssets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_assets(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "a1", "name": "logo.png", "size": 10, "key": "internal"}]
        )

        result = self.adapter.execute("netlify.assets.list", {"site_id": "s1"}, CREDS)

        assert result["assets"][0]["name"] == "logo.png"
        assert "key" not in result["assets"][0]
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/assets")

    @patch("adapter.requests.Session.request")
    def test_get_asset(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "a1", "state": "uploaded"})

        result = self.adapter.execute(
            "netlify.assets.get", {"site_id": "s1", "asset_id": "a1"}, CREDS
        )

        assert result["asset"]["state"] == "uploaded"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/assets/a1")

    @patch("adapter.requests.Session.request")
    def test_delete_asset(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.assets.delete", {"site_id": "s1", "asset_id": "a1"}, CREDS
        )

        assert result == {"deleted": True, "asset_id": "a1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_get_public_url(self, mock_request):
        mock_request.return_value = MockResponse(200, {"url": "https://signed"})

        result = self.adapter.execute(
            "netlify.assets.get_public_url", {"site_id": "s1", "asset_id": "a1"}, CREDS
        )

        assert result == {"url": "https://signed"}
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/assets/a1/public_signature")


class TestAddOns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_services(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "sv1", "slug": "fauna"}])

        result = self.adapter.execute("netlify.services.list", {"search": "db"}, CREDS)

        assert result["services"][0]["slug"] == "fauna"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/services/")
        assert kwargs["params"] == {"search": "db"}

    @patch("adapter.requests.Session.request")
    def test_get_service(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "sv1", "name": "Fauna"})

        result = self.adapter.execute("netlify.services.get", {"addon": "fauna"}, CREDS)

        assert result["service"]["name"] == "Fauna"
        args, _ = mock_request.call_args
        assert args[1].endswith("/services/fauna")

    @patch("adapter.requests.Session.request")
    def test_get_manifest(self, mock_request):
        mock_request.return_value = MockResponse(201, {"config": {"region": {}}})

        result = self.adapter.execute(
            "netlify.services.get_manifest", {"addon": "fauna"}, CREDS
        )

        assert result["manifest"] == {"config": {"region": {}}}
        args, _ = mock_request.call_args
        assert args[1].endswith("/services/fauna/manifest")

    @patch("adapter.requests.Session.request")
    def test_list_instances_drops_credentials(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "i1",
                    "service_slug": "fauna",
                    "env": {"FAUNA_SECRET": "s3cret"},
                    "auth_url": "https://x?token=t",
                }
            ],
        )

        result = self.adapter.execute(
            "netlify.service_instances.list", {"site_id": "s1"}, CREDS
        )

        instance = result["instances"][0]
        assert instance["service_slug"] == "fauna"
        assert "env" not in instance
        assert "auth_url" not in instance
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/service-instances")

    @patch("adapter.requests.Session.request")
    def test_get_instance(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1", "env": {"K": "V"}})

        result = self.adapter.execute(
            "netlify.service_instances.get",
            {"site_id": "s1", "addon": "fauna", "instance_id": "i1"},
            CREDS,
        )

        assert "env" not in result["instance"]
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/services/fauna/instances/i1")

    @patch("adapter.requests.Session.request")
    def test_create_instance(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "i2"})

        result = self.adapter.execute(
            "netlify.service_instances.create",
            {"site_id": "s1", "addon": "fauna", "config": {"region": "eu"}},
            CREDS,
        )

        assert result["instance"]["id"] == "i2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/s1/services/fauna/instances")
        assert kwargs["json"] == {"region": "eu"}

    @patch("adapter.requests.Session.request")
    def test_update_instance(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.service_instances.update",
            {
                "site_id": "s1",
                "addon": "fauna",
                "instance_id": "i1",
                "config": {"a": 1},
            },
            CREDS,
        )

        assert result == {"updated": True, "instance_id": "i1"}
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"a": 1}

    def test_update_instance_requires_config(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.service_instances.update",
                {"site_id": "s1", "addon": "fauna", "instance_id": "i1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_instance(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.service_instances.delete",
            {"site_id": "s1", "addon": "fauna", "instance_id": "i1"},
            CREDS,
        )

        assert result == {"deleted": True, "instance_id": "i1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"


class TestDevServers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_dev_servers(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "ds1", "state": "live"}])

        result = self.adapter.execute(
            "netlify.dev_servers.list", {"site_id": "s1", "page": 1}, CREDS
        )

        assert result["dev_servers"][0]["state"] == "live"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/dev_servers")
        assert kwargs["params"] == {"page": 1}

    @patch("adapter.requests.Session.request")
    def test_get_dev_server(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "ds1", "url": "https://d"})

        result = self.adapter.execute(
            "netlify.dev_servers.get", {"site_id": "s1", "dev_server_id": "ds1"}, CREDS
        )

        assert result["dev_server"]["url"] == "https://d"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/dev_servers/ds1")

    @patch("adapter.requests.Session.request")
    def test_start_dev_server(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "ds2", "state": "starting"}]
        )

        result = self.adapter.execute(
            "netlify.dev_servers.start", {"site_id": "s1", "branch": "feat"}, CREDS
        )

        assert result["dev_servers"][0]["id"] == "ds2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["params"] == {"branch": "feat"}

    @patch("adapter.requests.Session.request")
    def test_stop_branch(self, mock_request):
        mock_request.return_value = MockResponse(202)

        result = self.adapter.execute(
            "netlify.dev_servers.stop_branch",
            {"site_id": "s1", "branch": "feat"},
            CREDS,
        )

        assert result == {"stopping": True, "site_id": "s1"}
        args, kwargs = mock_request.call_args
        assert args[0] == "DELETE"
        assert kwargs["params"] == {"branch": "feat"}


class TestDevServerHooks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_hooks(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "dh1", "type": "content_refresh"}]
        )

        result = self.adapter.execute(
            "netlify.dev_server_hooks.list", {"site_id": "s1"}, CREDS
        )

        assert result["hooks"][0]["type"] == "content_refresh"
        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/dev_server_hooks")

    @patch("adapter.requests.Session.request")
    def test_get_hook(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "dh1"})

        self.adapter.execute(
            "netlify.dev_server_hooks.get", {"site_id": "s1", "hook_id": "dh1"}, CREDS
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/dev_server_hooks/dh1")

    @patch("adapter.requests.Session.request")
    def test_create_hook(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "dh2", "url": "https://h"})

        result = self.adapter.execute(
            "netlify.dev_server_hooks.create",
            {"site_id": "s1", "title": "CMS", "type": "content_refresh"},
            CREDS,
        )

        assert result["hook"]["url"] == "https://h"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"title": "CMS", "type": "content_refresh"}

    @patch("adapter.requests.Session.request")
    def test_update_hook(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.dev_server_hooks.update",
            {"site_id": "s1", "hook_id": "dh1", "branch": "main"},
            CREDS,
        )

        assert result == {"updated": True, "hook_id": "dh1"}
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"branch": "main"}

    @patch("adapter.requests.Session.request")
    def test_delete_hook(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.dev_server_hooks.delete",
            {"site_id": "s1", "hook_id": "dh1"},
            CREDS,
        )

        assert result == {"deleted": True, "hook_id": "dh1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/sites/s1/dev_server_hooks/dh1")


class TestAgentRunners:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_runs(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "ar1", "state": "done", "result_diff": "huge"}]
        )

        result = self.adapter.execute(
            "netlify.agent_runners.list",
            {"site_id": "s1", "account_id": "acc1", "state": "done", "from": 100},
            CREDS,
        )

        assert result["agent_runners"][0]["state"] == "done"
        assert "result_diff" not in result["agent_runners"][0]
        args, kwargs = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/agent_runners")
        assert kwargs["params"] == {
            "site_id": "s1",
            "account_id": "acc1",
            "state": "done",
            "from": 100,
        }

    @patch("adapter.requests.Session.request")
    def test_list_runs_requires_site_and_team(self, mock_request):
        for params in ({"site_id": "s1"}, {"account_id": "acc1"}):
            with pytest.raises(ExecutionError) as exc:
                self.adapter.execute("netlify.agent_runners.list", params, CREDS)
            assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_get_run(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "ar1", "pr_url": "https://pr"}
        )

        result = self.adapter.execute(
            "netlify.agent_runners.get", {"agent_runner_id": "ar1"}, CREDS
        )

        assert result["agent_runner"]["pr_url"] == "https://pr"
        args, _ = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1")

    @patch("adapter.requests.Session.request")
    def test_create_run(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "ar2", "state": "new"})

        result = self.adapter.execute(
            "netlify.agent_runners.create",
            {"site_id": "s1", "prompt": "Fix the header", "effort": "low"},
            CREDS,
        )

        assert result["agent_runner"]["id"] == "ar2"
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/s1/agent_runners")
        assert kwargs["json"] == {"prompt": "Fix the header", "effort": "low"}

    def test_create_run_requires_prompt(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.agent_runners.create", {"site_id": "s1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_stop_and_archive(self, mock_request):
        mock_request.return_value = MockResponse(202)

        stop = self.adapter.execute(
            "netlify.agent_runners.stop", {"agent_runner_id": "ar1"}, CREDS
        )
        assert mock_request.call_args[0][1].endswith("/agent_runners/ar1/stop")
        archive = self.adapter.execute(
            "netlify.agent_runners.archive", {"agent_runner_id": "ar1"}, CREDS
        )
        assert mock_request.call_args[0][1].endswith("/agent_runners/ar1/archive")

        assert stop["stopping"] is True
        assert archive["archived"] is True

    @patch("adapter.requests.Session.request")
    def test_get_diff_returns_text(self, mock_request):
        mock_request.return_value = MockResponse(200, text="diff --git a b")

        result = self.adapter.execute(
            "netlify.agent_runners.get_diff",
            {"agent_runner_id": "ar1", "strip_binary": True},
            CREDS,
        )

        assert result == {"diff": "diff --git a b"}
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1/diff")
        assert kwargs["params"] == {"strip_binary": True}
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"


class TestAgentRunnerSessions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_sessions(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "se1", "state": "done"}])

        result = self.adapter.execute(
            "netlify.agent_runners.list_sessions",
            {"agent_runner_id": "ar1", "order_by": "desc"},
            CREDS,
        )

        assert result["sessions"][0]["id"] == "se1"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1/sessions")
        assert kwargs["params"] == {"order_by": "desc"}

    @patch("adapter.requests.Session.request")
    def test_get_session(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "se1", "usage": {"total_tokens": 10}}
        )

        result = self.adapter.execute(
            "netlify.agent_runners.get_session",
            {"agent_runner_id": "ar1", "session_id": "se1"},
            CREDS,
        )

        assert result["session"]["usage"] == {"total_tokens": 10}
        args, _ = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1/sessions/se1")

    @patch("adapter.requests.Session.request")
    def test_create_session(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "se2"})

        self.adapter.execute(
            "netlify.agent_runners.create_session",
            {"agent_runner_id": "ar1", "prompt": "Also fix footer", "mode": "normal"},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"prompt": "Also fix footer", "mode": "normal"}

    @patch("adapter.requests.Session.request")
    def test_update_session(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "se1", "is_published": True}
        )

        result = self.adapter.execute(
            "netlify.agent_runners.update_session",
            {"agent_runner_id": "ar1", "session_id": "se1", "is_published": True},
            CREDS,
        )

        assert result["session"]["is_published"] is True
        args, kwargs = mock_request.call_args
        assert args[0] == "PATCH"
        assert kwargs["params"] == {"is_published": True}

    def test_update_session_requires_flag(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.agent_runners.update_session",
                {"agent_runner_id": "ar1", "session_id": "se1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_stop_session(self, mock_request):
        mock_request.return_value = MockResponse(202)

        result = self.adapter.execute(
            "netlify.agent_runners.stop_session",
            {"agent_runner_id": "ar1", "session_id": "se1"},
            CREDS,
        )

        assert result == {"stopping": True, "session_id": "se1"}
        args, _ = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1/sessions/se1/stop")

    @patch("adapter.requests.Session.request")
    def test_answer_session(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "se1", "state": "running"})

        self.adapter.execute(
            "netlify.agent_runners.answer_session",
            {
                "agent_runner_id": "ar1",
                "session_id": "se1",
                "ref_id": "q1",
                "response": ["yes"],
            },
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[1].endswith("/agent_runners/ar1/sessions/se1/answers")
        assert kwargs["json"] == {"refId": "q1", "response": ["yes"]}


class TestAiGateway:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_providers(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "providers": {
                    "anthropic": {
                        "token_env_var": "ANTHROPIC_API_KEY",
                        "url_env_var": "ANTHROPIC_BASE_URL",
                        "models": ["claude"],
                    }
                }
            },
        )

        result = self.adapter.execute("netlify.ai_gateway.list_providers", {}, CREDS)

        assert result["providers"]["anthropic"]["models"] == ["claude"]
        args, _ = mock_request.call_args
        assert args[1].endswith("/ai-gateway/providers")


class TestDatabase:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_database_hides_connection_string(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"connection_string": "postgres://u:pw@host/db"}
        )

        result = self.adapter.execute(
            "netlify.database.create", {"site_id": "s1", "region": "us-east-1"}, CREDS
        )

        assert result == {"created": True, "site_id": "s1"}
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/s1/database")
        assert kwargs["json"] == {"region": "us-east-1"}

    @patch("adapter.requests.Session.request")
    def test_delete_database(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.database.delete", {"site_id": "s1"}, CREDS
        )

        assert result == {"deleted": True, "site_id": "s1"}
        assert mock_request.call_args[0][0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_list_branches_drops_connection_string(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "branches": [
                    {
                        "branch_id": "main",
                        "state": "ready",
                        "connection_string": "postgres://u:pw@host/db",
                    }
                ]
            },
        )

        result = self.adapter.execute(
            "netlify.database.list_branches", {"site_id": "s1"}, CREDS
        )

        assert result["branches"][0]["state"] == "ready"
        assert "connection_string" not in result["branches"][0]
        assert mock_request.call_args[0][1].endswith("/sites/s1/database/branches")

    @patch("adapter.requests.Session.request")
    def test_get_branch(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"connection_string": "postgres://x", "metadata": {"pr": 1}}
        )

        result = self.adapter.execute(
            "netlify.database.get_branch", {"site_id": "s1", "branch_id": "dev"}, CREDS
        )

        assert result == {"branch": {"branch_id": "dev", "metadata": {"pr": 1}}}
        assert mock_request.call_args[0][1].endswith("/sites/s1/database/branch/dev")

    @patch("adapter.requests.Session.request")
    def test_create_branch(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"connection_string": "postgres://x", "metadata": {}}
        )

        result = self.adapter.execute(
            "netlify.database.create_branch",
            {"site_id": "s1", "branch_id": "feat", "parent_branch_id": "main"},
            CREDS,
        )

        assert "connection_string" not in str(result)
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/database/branch")
        assert kwargs["json"] == {"branch_id": "feat", "parent_branch_id": "main"}

    def test_create_branch_requires_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.database.create_branch", {"site_id": "s1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete_branch(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.database.delete_branch",
            {"site_id": "s1", "branch_id": "feat"},
            CREDS,
        )

        assert result == {"deleted": True, "branch_id": "feat"}
        assert mock_request.call_args[0][0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_reset_branch(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"reset": True, "connection_string": "postgres://x", "metadata": {}}
        )

        result = self.adapter.execute(
            "netlify.database.reset_branch",
            {"site_id": "s1", "branch_id": "feat", "force": True},
            CREDS,
        )

        assert result == {"reset": True, "metadata": {}}
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/database/branch/feat/reset")
        assert kwargs["params"] == {"force": True}


class TestDatabaseCompute:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_compute(self, mock_request):
        mock_request.return_value = MockResponse(200, {"min_cu": 0.25, "max_cu": 2})

        result = self.adapter.execute(
            "netlify.database.get_compute_settings", {"site_id": "s1"}, CREDS
        )

        assert result["compute_settings"]["max_cu"] == 2
        assert mock_request.call_args[0][1].endswith(
            "/sites/s1/database/compute/settings"
        )

    @patch("adapter.requests.Session.request")
    def test_set_compute(self, mock_request):
        mock_request.return_value = MockResponse(200, {"max_cu": 4})

        self.adapter.execute(
            "netlify.database.set_compute_settings",
            {"site_id": "s1", "max_cu": 4},
            CREDS,
        )

        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"max_cu": 4}

    def test_set_compute_requires_value(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.database.set_compute_settings", {"site_id": "s1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_reset_compute(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.database.reset_compute_settings", {"site_id": "s1"}, CREDS
        )

        assert result == {"reset": True, "site_id": "s1"}
        assert mock_request.call_args[0][0] == "DELETE"

    @patch("adapter.requests.Session.request")
    def test_set_branch_compute(self, mock_request):
        mock_request.return_value = MockResponse(200, {"sleep_timeout_seconds": 300})

        self.adapter.execute(
            "netlify.database.set_branch_compute_settings",
            {"site_id": "s1", "branch_id": "feat", "sleep_timeout_seconds": 300},
            CREDS,
        )

        args, _ = mock_request.call_args
        assert args[1].endswith("/sites/s1/database/branch/feat/compute/settings")


class TestDatabaseMigrationsAndSnapshots:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_migrations(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"migrations": [{"version": 1, "name": "init", "applied": True}]}
        )

        result = self.adapter.execute(
            "netlify.database.list_migrations",
            {"site_id": "s1", "branch": "dev"},
            CREDS,
        )

        assert result["migrations"][0]["applied"] is True
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"branch": "dev"}

    @patch("adapter.requests.Session.request")
    def test_get_migration(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"version": 1, "name": "init", "content": "CREATE TABLE t();"}
        )

        result = self.adapter.execute(
            "netlify.database.get_migration",
            {"site_id": "s1", "name": "001_init"},
            CREDS,
        )

        assert result["migration"]["content"] == "CREATE TABLE t();"
        assert mock_request.call_args[0][1].endswith(
            "/sites/s1/database/migrations/001_init"
        )

    @patch("adapter.requests.Session.request")
    def test_run_migrations(self, mock_request):
        mock_request.return_value = MockResponse(200)

        result = self.adapter.execute(
            "netlify.database.run_migrations",
            {"site_id": "s1", "deploy_id": "d1", "dry_run": True},
            CREDS,
        )

        assert result["ran"] is True
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/sites/s1/database/migrations/d1")
        assert kwargs["json"] == {"dry_run": True}

    @patch("adapter.requests.Session.request")
    def test_list_snapshots(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"snapshots": [{"id": "sn1", "manual": True}]}
        )

        result = self.adapter.execute(
            "netlify.database.list_snapshots", {"site_id": "s1"}, CREDS
        )

        assert result["snapshots"][0]["id"] == "sn1"
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/sites/s1/database/snapshots")

    @patch("adapter.requests.Session.request")
    def test_create_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "sn2", "manual": True})

        result = self.adapter.execute(
            "netlify.database.create_snapshot",
            {"site_id": "s1", "name": "before-migrate"},
            CREDS,
        )

        assert result["snapshot"]["id"] == "sn2"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/database/snapshot")
        assert kwargs["json"] == {"name": "before-migrate"}

    @patch("adapter.requests.Session.request")
    def test_delete_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "netlify.database.delete_snapshot",
            {"site_id": "s1", "snapshot_id": "sn1"},
            CREDS,
        )

        assert result == {"deleted": True, "snapshot_id": "sn1"}
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert args[1].endswith("/sites/s1/database/snapshot/sn1")

    @patch("adapter.requests.Session.request")
    def test_restore_snapshot(self, mock_request):
        mock_request.return_value = MockResponse(200)

        result = self.adapter.execute(
            "netlify.database.restore_snapshot",
            {"site_id": "s1", "snapshot_id": "sn1", "branch_id": "main"},
            CREDS,
        )

        assert result == {"restored": True, "snapshot_id": "sn1"}
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/sites/s1/database/snapshot/sn1/restore")
        assert kwargs["json"] == {"branch_id": "main"}


class TestPathSegmentEscaping:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_site_id_traversal_stays_in_one_segment(self, mock_request):
        mock_request.return_value = MockResponse(204)

        self.adapter.execute(
            "netlify.sites.delete",
            {"site_id": "site1/../../sites/victim"},
            CREDS,
        )

        url = mock_request.call_args[0][1]
        assert url.endswith("/sites/site1%2F..%2F..%2Fsites%2Fvictim")

    def test_dot_dot_site_id_is_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("netlify.sites.delete", {"site_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "url",
        [
            "https://evil.example/build_hooks/abc",
            "https://api.netlify.com.evil.example/build_hooks/abc",
            "https://api.netlify.com/build_hooks/abc/../../api/v1/sites",
            "http://169.254.169.254/latest/meta-data",
            "https://api.netlify.com/build_hooks/abc\n",
        ],
    )
    def test_trigger_build_rejects_foreign_url(self, url):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "netlify.hooks.trigger_build", {"build_hook_url": url}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
