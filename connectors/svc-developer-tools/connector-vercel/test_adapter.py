"""Tests for the Vercel adapter. Uses unittest.mock to mock the requests library."""

import pytest
from unittest.mock import patch
from adapter import VercelAdapter
from constellation_connector import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
)


CREDS = {"access_token": "test-token"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text
        self.headers = headers or {}
        self.content = b"x" if json_data else b""

    def json(self):
        return self._json


def _make_adapter() -> VercelAdapter:
    a = VercelAdapter()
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
                "user": {
                    "id": "user_123",
                    "email": "alice@example.com",
                    "name": "Alice",
                    "username": "alice",
                    "avatar": "abcd",
                }
            },
        )

        result = self.adapter.execute("vercel.get_user", {}, CREDS)

        assert result["user"]["id"] == "user_123"
        assert result["user"]["email"] == "alice@example.com"
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/v2/user")
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.get_user", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_probes_user_once(self, mock_request):
        mock_request.return_value = MockResponse(200, {"user": {"id": "user_123"}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "vercel.get_user"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1].endswith("/v2/user")

    @patch("adapter.requests.Session.request")
    def test_verify_401_no_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"error": {"code": "forbidden"}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "vercel.get_user")
        assert not cap.get("destructive")


class TestListDeployments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_deployments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "deployments": [
                    {
                        "uid": "dpl_abc123",
                        "name": "my-app",
                        "url": "my-app-abc123.vercel.app",
                        "state": "READY",
                        "target": "production",
                        "created": 1700000000000,
                        "ready": 1700000060000,
                        "source": "git",
                        "meta": {"githubCommitRef": "main"},
                    }
                ]
            },
        )

        result = self.adapter.execute("vercel.deployments.list", {}, CREDS)

        assert len(result["deployments"]) == 1
        assert result["deployments"][0]["name"] == "my-app"
        assert result["deployments"][0]["state"] == "READY"
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    @patch("adapter.requests.Session.request")
    def test_filters_by_project(self, mock_request):
        mock_request.return_value = MockResponse(200, {"deployments": []})

        self.adapter.execute(
            "vercel.deployments.list", {"project_id": "prj_123"}, CREDS
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["projectId"] == "prj_123"

    @patch("adapter.requests.Session.request")
    def test_filters_by_state(self, mock_request):
        mock_request.return_value = MockResponse(200, {"deployments": []})

        self.adapter.execute("vercel.deployments.list", {"state": "BUILDING"}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["state"] == "BUILDING"


class TestGetDeployment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_deployment(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "dpl_abc123",
                "name": "my-app",
                "url": "my-app-abc123.vercel.app",
                "readyState": "READY",
                "target": "production",
                "createdAt": 1700000000000,
                "ready": 1700000060000,
                "source": "git",
                "meta": {},
                "alias": ["my-app.vercel.app"],
                "regions": ["iad1"],
                "creator": {"uid": "user_123"},
            },
        )

        result = self.adapter.execute(
            "vercel.deployments.get", {"deployment_id": "dpl_abc123"}, CREDS
        )

        dep = result["deployment"]
        assert dep["uid"] == "dpl_abc123"
        assert dep["state"] == "READY"
        assert dep["alias"] == ["my-app.vercel.app"]

    def test_missing_deployment_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.deployments.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCancelDeployment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cancels_deployment(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "dpl_abc123",
                "readyState": "CANCELED",
            },
        )

        result = self.adapter.execute(
            "vercel.deployments.cancel", {"deployment_id": "dpl_abc123"}, CREDS
        )

        assert result["state"] == "CANCELED"
        assert mock_request.call_args[0][0] == "PATCH"

    def test_missing_deployment_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.deployments.cancel", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_projects(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projects": [
                    {
                        "id": "prj_123",
                        "name": "my-app",
                        "framework": "nextjs",
                        "updatedAt": 1700000000000,
                        "createdAt": 1699000000000,
                    }
                ]
            },
        )

        result = self.adapter.execute("vercel.projects.list", {}, CREDS)

        assert len(result["projects"]) == 1
        assert result["projects"][0]["name"] == "my-app"
        assert result["projects"][0]["framework"] == "nextjs"

    @patch("adapter.requests.Session.request")
    def test_search_filter(self, mock_request):
        mock_request.return_value = MockResponse(200, {"projects": []})

        self.adapter.execute("vercel.projects.list", {"search": "my-app"}, CREDS)

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["search"] == "my-app"


class TestGetProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "prj_123",
                "name": "my-app",
                "framework": "nextjs",
                "nodeVersion": "18.x",
                "buildCommand": "next build",
                "outputDirectory": ".next",
                "rootDirectory": None,
                "updatedAt": 1700000000000,
                "createdAt": 1699000000000,
                "link": {"type": "github", "repo": "user/my-app"},
            },
        )

        result = self.adapter.execute(
            "vercel.projects.get", {"project_id": "prj_123"}, CREDS
        )

        proj = result["project"]
        assert proj["name"] == "my-app"
        assert proj["framework"] == "nextjs"
        assert proj["node_version"] == "18.x"
        assert proj["link"]["repo"] == "user/my-app"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "prj_new",
                "name": "new-app",
                "framework": "nextjs",
            },
        )

        result = self.adapter.execute(
            "vercel.projects.create",
            {
                "name": "new-app",
                "framework": "nextjs",
            },
            CREDS,
        )

        assert result["project"]["id"] == "prj_new"
        assert result["project"]["name"] == "new-app"
        assert mock_request.call_args[0][0] == "POST"

    def test_missing_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_project(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "vercel.projects.delete", {"project_id": "prj_123"}, CREDS
        )

        assert result["deleted"] is True
        assert result["project_id"] == "prj_123"
        assert mock_request.call_args[0][0] == "DELETE"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListDomains:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_domains(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "domains": [
                    {
                        "name": "example.com",
                        "redirect": None,
                        "redirectStatusCode": None,
                        "gitBranch": None,
                        "createdAt": 1700000000000,
                        "updatedAt": 1700000000000,
                    }
                ],
                "pagination": {"count": 1, "next": 1690000000000, "prev": None},
            },
        )

        result = self.adapter.execute(
            "vercel.domains.list",
            {"project_id": "prj_123", "limit": 10, "until": 1700000000001},
            CREDS,
        )

        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v9/projects/prj_123/domains")
        assert kwargs["params"] == {"limit": 10, "until": 1700000000001}
        assert len(result["domains"]) == 1
        assert result["domains"][0]["name"] == "example.com"
        assert result["pagination"]["next"] == 1690000000000

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.domains.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAddDomain:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_adds_domain(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "name": "example.com",
                "createdAt": 1700000000000,
                "updatedAt": 1700000000000,
            },
        )

        result = self.adapter.execute(
            "vercel.domains.add",
            {
                "project_id": "prj_123",
                "domain": "example.com",
            },
            CREDS,
        )

        assert result["domain"]["name"] == "example.com"
        assert mock_request.call_args[0][0] == "POST"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.domains.add", {"domain": "example.com"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_domain(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.domains.add", {"project_id": "prj_123"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRemoveDomain:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_removes_domain(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "vercel.domains.remove",
            {
                "project_id": "prj_123",
                "domain": "example.com",
            },
            CREDS,
        )

        assert result["deleted"] is True
        assert result["domain"] == "example.com"
        assert mock_request.call_args[0][0] == "DELETE"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.domains.remove", {"domain": "example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_domain(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.domains.remove", {"project_id": "prj_123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestListEnvvars:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_envvars(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "envs": [
                    {
                        "id": "env_abc",
                        "key": "DATABASE_URL",
                        "value": "postgres://...",
                        "target": ["production"],
                        "type": "encrypted",
                        "createdAt": 1700000000000,
                        "updatedAt": 1700000000000,
                    }
                ]
            },
        )

        result = self.adapter.execute(
            "vercel.envvars.list", {"project_id": "prj_123"}, CREDS
        )

        assert len(result["envvars"]) == 1
        assert result["envvars"][0]["key"] == "DATABASE_URL"
        assert result["envvars"][0]["target"] == ["production"]

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.envvars.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateEnvvar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_envvar(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "env_new",
                "key": "API_KEY",
                "target": ["production", "preview", "development"],
                "type": "encrypted",
            },
        )

        result = self.adapter.execute(
            "vercel.envvars.create",
            {
                "project_id": "prj_123",
                "key": "API_KEY",
                "value": "secret-value",
            },
            CREDS,
        )

        assert result["envvar"]["id"] == "env_new"
        assert result["envvar"]["key"] == "API_KEY"
        assert mock_request.call_args[0][0] == "POST"

    @patch("adapter.requests.Session.request")
    def test_creates_envvar_with_specific_targets(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "env_new",
                "key": "API_KEY",
                "target": ["production"],
                "type": "plain",
            },
        )

        result = self.adapter.execute(
            "vercel.envvars.create",
            {
                "project_id": "prj_123",
                "key": "API_KEY",
                "value": "secret-value",
                "target": ["production"],
                "type": "plain",
            },
            CREDS,
        )

        assert result["envvar"]["target"] == ["production"]
        assert mock_request.call_args[0][0] == "POST"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.envvars.create", {"key": "K", "value": "V"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_key(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.envvars.create", {"project_id": "prj_123", "value": "V"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_value(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.envvars.create", {"project_id": "prj_123", "key": "K"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteEnvvar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_envvar(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "vercel.envvars.delete",
            {
                "project_id": "prj_123",
                "envvar_id": "env_abc",
            },
            CREDS,
        )

        assert result["deleted"] is True
        assert result["envvar_id"] == "env_abc"
        assert mock_request.call_args[0][0] == "DELETE"

    def test_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.envvars.delete", {"envvar_id": "env_abc"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_envvar_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.envvars.delete", {"project_id": "prj_123"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestTeamId:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_includes_team_id(self, mock_request):
        mock_request.return_value = MockResponse(200, {"projects": []})
        creds = {**CREDS, "team_id": "team_abc"}

        self.adapter.execute("vercel.projects.list", {}, creds)

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["teamId"] == "team_abc"

    @patch("adapter.requests.Session.request")
    def test_no_team_id(self, mock_request):
        mock_request.return_value = MockResponse(200, {"projects": []})

        self.adapter.execute("vercel.projects.list", {}, CREDS)

        _, kwargs = mock_request.call_args
        assert "teamId" not in kwargs["params"]


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_access_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.get", {"project_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, CREDS)
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_400_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(400, text="Bad request body")

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Spec-audit additions ---


class TestTeams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "teams": [
                    {"id": "team_1", "slug": "acme", "name": "Acme", "createdAt": 1}
                ],
                "pagination": {"count": 1, "next": 5, "prev": None},
            },
        )
        result = self.adapter.execute("vercel.teams.list", {"until": 9}, CREDS)
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v2/teams")
        assert kwargs["params"] == {"until": 9}
        assert result["teams"][0]["slug"] == "acme"
        assert result["pagination"]["next"] == 5

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "team_1", "slug": "acme", "name": "Acme", "createdAt": 1}
        )
        result = self.adapter.execute("vercel.teams.get", {"team_id": "team_1"}, CREDS)
        assert result["team"]["name"] == "Acme"

    def test_get_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.teams.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteDeployment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.deployments.delete", {"deployment_id": "dpl_x"}, CREDS
        )
        assert result["deleted"] is True
        assert mock_request.call_args[0][0] == "DELETE"

    def test_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.deployments.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeploymentEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_events(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {"type": "stdout", "created": 1, "payload": {"text": "hello"}},
            ],
        )
        result = self.adapter.execute(
            "vercel.deployments.get_events",
            {"deployment_id": "dpl_x", "follow": False, "types": ["stdout"]},
            CREDS,
        )
        assert result["events"][0]["type"] == "stdout"
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["types"] == "stdout"

    def test_missing_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.deployments.get_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestProjectsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_patches(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "p1", "name": "renamed", "framework": "nextjs"}
        )
        result = self.adapter.execute(
            "vercel.projects.update",
            {"project_id": "p1", "patch": {"name": "renamed"}},
            CREDS,
        )
        assert result["project"]["name"] == "renamed"
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"name": "renamed"}
        assert mock_request.call_args[0][0] == "PATCH"

    def test_missing_patch(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.update", {"project_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestProjectsPauseUnpause:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_pause(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "vercel.projects.pause", {"project_id": "p1"}, CREDS
        )
        assert result["paused"] is True
        assert mock_request.call_args[0][0] == "POST"

    @patch("adapter.requests.Session.request")
    def test_unpause(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "vercel.projects.unpause", {"project_id": "p1"}, CREDS
        )
        assert result["paused"] is False
        assert mock_request.call_args[0][0] == "POST"

    def test_pause_missing_project_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.pause", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDomainsVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verifies(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "example.com", "verified": True, "verification": []}
        )
        result = self.adapter.execute(
            "vercel.domains.verify",
            {"project_id": "p1", "domain": "example.com"},
            CREDS,
        )
        assert result["domain"]["verified"] is True

    def test_missing_domain(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.domains.verify", {"project_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEnvvarsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_updates(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "ev1",
                "key": "API_URL",
                "target": ["production"],
                "type": "encrypted",
                "updatedAt": 2,
            },
        )
        result = self.adapter.execute(
            "vercel.envvars.update",
            {
                "project_id": "p1",
                "envvar_id": "ev1",
                "value": "https://api",
                "target": ["production"],
            },
            CREDS,
        )
        assert result["envvar"]["target"] == ["production"]
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["value"] == "https://api"
        assert mock_request.call_args[0][0] == "PATCH"

    def test_missing_envvar_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.envvars.update", {"project_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAliases:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "aliases": [
                    {
                        "uid": "al1",
                        "alias": "www.example.com",
                        "deploymentId": "dpl_x",
                        "projectId": "p1",
                    }
                ],
                "pagination": {"count": 1, "next": 7, "prev": None},
            },
        )
        result = self.adapter.execute(
            "vercel.aliases.list", {"since": 1, "until": 9}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v4/aliases")
        assert kwargs["params"] == {"since": 1, "until": 9}
        assert result["aliases"][0]["alias"] == "www.example.com"
        assert result["pagination"]["next"] == 7

    @patch("adapter.requests.Session.request")
    def test_assign(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"uid": "al1", "alias": "www.example.com"}
        )
        result = self.adapter.execute(
            "vercel.aliases.assign",
            {"alias": "www.example.com", "deployment_id": "dpl_x"},
            CREDS,
        )
        assert result["alias"]["alias"] == "www.example.com"
        assert mock_request.call_args[0][0] == "POST"

    def test_assign_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.aliases.assign", {"alias": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.aliases.delete", {"alias_id": "al1"}, CREDS
        )
        assert result["deleted"] is True
        assert mock_request.call_args[0][0] == "DELETE"

    def test_delete_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.aliases.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestLogDrains:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_array(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "d1",
                    "name": "datadog",
                    "type": "json",
                    "url": "https://logs.example",
                    "createdAt": 1,
                }
            ],
        )
        result = self.adapter.execute(
            "vercel.log_drains.list", {"project_id": "p1"}, CREDS
        )
        assert result["log_drains"][0]["name"] == "datadog"


def _call(mock_request):
    args, kwargs = mock_request.call_args
    return args[0], args[1], kwargs


class TestPathSegments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_segment_is_escaped(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute("vercel.projects.get", {"project_id": "a/../b?x=1"}, CREDS)
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v9/projects/a%2F..%2Fb%3Fx%3D1"

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.get", {"project_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_team_id_added_to_query(self, mock_request):
        mock_request.return_value = MockResponse(200, {"domains": []})
        self.adapter.execute(
            "vercel.apex_domains.list", {}, {**CREDS, "team_id": "team_1"}
        )
        method, _, kwargs = _call(mock_request)
        assert method == "GET"
        assert kwargs["params"]["teamId"] == "team_1"


class TestDeploymentsExtra:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_from_git(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "dpl_1",
                "name": "app",
                "url": "app-1.vercel.app",
                "readyState": "QUEUED",
                "target": "production",
                "createdAt": 1,
                "alias": [],
                "inspectorUrl": "https://vercel.com/i",
                "projectId": "prj_1",
            },
        )
        result = self.adapter.execute(
            "vercel.deployments.create",
            {
                "name": "app",
                "project": "prj_1",
                "target": "production",
                "git_source": {
                    "type": "github",
                    "org": "acme",
                    "repo": "app",
                    "ref": "main",
                },
                "force_new": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v13/deployments")
        assert kwargs["params"]["forceNew"] == "1"
        assert kwargs["json"]["gitSource"]["org"] == "acme"
        assert kwargs["json"]["project"] == "prj_1"
        assert result["deployment"]["uid"] == "dpl_1"
        assert result["deployment"]["state"] == "QUEUED"

    @patch("adapter.requests.Session.request")
    def test_create_redeploy(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "dpl_2"})
        self.adapter.execute(
            "vercel.deployments.create",
            {"name": "app", "deployment_id": "dpl_1", "with_latest_commit": True},
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"]["deploymentId"] == "dpl_1"
        assert kwargs["json"]["withLatestCommit"] is True

    def test_create_rejects_git_and_files(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.deployments.create",
                {
                    "name": "app",
                    "git_source": {"type": "github"},
                    "files": [{"file": "a", "data": "b"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_files(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "name": "src",
                    "type": "directory",
                    "mode": 1,
                    "children": [
                        {"name": "a.js", "type": "file", "uid": "f1", "mode": 2}
                    ],
                }
            ],
        )
        result = self.adapter.execute(
            "vercel.deployments.list_files", {"deployment_id": "dpl_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v6/deployments/dpl_1/files")
        assert result["files"][0]["children"][0]["uid"] == "f1"

    @patch("adapter.requests.Session.request")
    def test_get_file(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": "aGVsbG8="})
        result = self.adapter.execute(
            "vercel.deployments.get_file",
            {"deployment_id": "dpl_1", "file_id": "f1", "path": "src/a.js"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v8/deployments/dpl_1/files/f1")
        assert kwargs["params"]["path"] == "src/a.js"
        assert result["data"] == "aGVsbG8="
        assert result["encoding"] == "base64"

    @patch("adapter.requests.Session.request")
    def test_list_deployment_aliases(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"aliases": [{"uid": "al1", "alias": "x.vercel.app"}]}
        )
        result = self.adapter.execute(
            "vercel.deployments.list_aliases", {"deployment_id": "dpl_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v2/deployments/dpl_1/aliases")
        assert result["aliases"][0]["alias"] == "x.vercel.app"

    @patch("adapter.requests.Session.request")
    def test_get_alias(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uid": "al1",
                "alias": "www.example.com",
                "deploymentId": "dpl_1",
                "projectId": "prj_1",
                "createdAt": 5,
            },
        )
        result = self.adapter.execute(
            "vercel.aliases.get",
            {"alias": "www.example.com", "project_id": "prj_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v4/aliases/www.example.com")
        assert kwargs["params"]["projectId"] == "prj_1"
        assert result["alias"]["deployment_id"] == "dpl_1"
        assert result["alias"]["created_at"] == 5


class TestPromoteRollback:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_promote(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "vercel.projects.promote",
            {"project_id": "prj_1", "deployment_id": "dpl_1"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v10/projects/prj_1/promote/dpl_1")
        assert result["promoted"] is True

    @patch("adapter.requests.Session.request")
    def test_list_promote_aliases(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "aliases": [{"alias": "a.com", "id": "1", "status": "SUCCEEDED"}],
                "pagination": {"next": 9},
            },
        )
        result = self.adapter.execute(
            "vercel.projects.list_promote_aliases",
            {"project_id": "prj_1", "failed_only": True, "limit": 10},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/projects/prj_1/promote/aliases")
        assert kwargs["params"]["failedOnly"] == "true"
        assert kwargs["params"]["limit"] == 10
        assert result["aliases"][0]["status"] == "SUCCEEDED"
        assert result["pagination"] == {"next": 9}

    @patch("adapter.requests.Session.request")
    def test_rollback(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "vercel.projects.rollback",
            {"project_id": "prj_1", "deployment_id": "dpl_0", "description": "bad"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/projects/prj_1/rollback/dpl_0")
        assert kwargs["params"]["description"] == "bad"
        assert result["rolled_back"] is True

    @patch("adapter.requests.Session.request")
    def test_update_rollback_description(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "vercel.projects.update_rollback_description",
            {"project_id": "prj_1", "deployment_id": "dpl_0", "description": "x"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v1/projects/prj_1/rollback/dpl_0/update-description")
        assert kwargs["json"] == {"description": "x"}

    def test_rollback_missing_deployment(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.projects.rollback", {"project_id": "prj_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestProjectTransfer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create_transfer_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"code": "abc"})
        result = self.adapter.execute(
            "vercel.projects.create_transfer_request",
            {"project_id": "prj_1", "callback_url": "https://cb"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/projects/prj_1/transfer-request")
        assert kwargs["json"] == {"callbackUrl": "https://cb"}
        assert result["code"] == "abc"

    @patch("adapter.requests.Session.request")
    def test_accept_transfer_request(self, mock_request):
        mock_request.return_value = MockResponse(
            202,
            {
                "projectName": "moved",
                "partnerCalls": [],
                "resourceTransferErrors": [],
                "transferredStoreIds": ["s1"],
            },
        )
        result = self.adapter.execute(
            "vercel.projects.accept_transfer_request",
            {"code": "abc", "new_project_name": "moved"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url.endswith("/projects/transfer-request/abc")
        assert kwargs["json"] == {"newProjectName": "moved"}
        assert result["project_name"] == "moved"
        assert result["transferred_store_ids"] == ["s1"]


class TestProjectDomainsExtra:
    def setup_method(self):
        self.adapter = _make_adapter()

    PD = {
        "name": "www.example.com",
        "apexName": "example.com",
        "projectId": "prj_1",
        "verified": True,
        "gitBranch": "main",
    }

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, self.PD)
        result = self.adapter.execute(
            "vercel.domains.get",
            {"project_id": "prj_1", "domain": "www.example.com"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v9/projects/prj_1/domains/www.example.com")
        assert result["domain"]["apex_name"] == "example.com"
        assert result["domain"]["verified"] is True

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(200, self.PD)
        self.adapter.execute(
            "vercel.domains.update",
            {
                "project_id": "prj_1",
                "domain": "www.example.com",
                "redirect": "example.com",
                "redirect_status_code": 308,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v9/projects/prj_1/domains/www.example.com")
        assert kwargs["json"] == {
            "redirect": "example.com",
            "redirectStatusCode": 308,
        }

    @patch("adapter.requests.Session.request")
    def test_move(self, mock_request):
        mock_request.return_value = MockResponse(200, {**self.PD, "projectId": "prj_2"})
        result = self.adapter.execute(
            "vercel.domains.move",
            {
                "project_id": "prj_1",
                "domain": "www.example.com",
                "target_project_id": "prj_2",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/projects/prj_1/domains/www.example.com/move")
        assert kwargs["json"] == {"projectId": "prj_2"}
        assert result["domain"]["project_id"] == "prj_2"


class TestEnvVarsExtra:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_get_plain_returns_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"id": "e1", "key": "API_URL", "type": "plain", "value": "https://x"},
        )
        result = self.adapter.execute(
            "vercel.envvars.get", {"project_id": "prj_1", "envvar_id": "e1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/projects/prj_1/env/e1")
        assert result["envvar"]["value"] == "https://x"

    @patch("adapter.requests.Session.request")
    def test_get_encrypted_scrubs_value(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "e1",
                "key": "DB_PASSWORD",
                "type": "encrypted",
                "value": "hunter2",
                "decrypted": True,
            },
        )
        result = self.adapter.execute(
            "vercel.envvars.get", {"project_id": "prj_1", "envvar_id": "e1"}, CREDS
        )
        assert "value" not in result["envvar"]
        assert result["envvar"]["key"] == "DB_PASSWORD"

    @patch("adapter.requests.Session.request")
    def test_delete_batch(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"deleted": 2, "ids": ["e1", "e2"]}
        )
        result = self.adapter.execute(
            "vercel.envvars.delete_batch",
            {"project_id": "prj_1", "envvar_ids": ["e1", "e2"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/projects/prj_1/env")
        assert kwargs["json"] == {"ids": ["e1", "e2"]}
        assert result["deleted"] == 2

    @patch("adapter.requests.Session.request")
    def test_create_with_upsert_and_wrapped_response(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "created": {
                    "id": "e9",
                    "key": "K",
                    "target": ["preview"],
                    "type": "plain",
                },
                "failed": [],
            },
        )
        result = self.adapter.execute(
            "vercel.envvars.create",
            {
                "project_id": "prj_1",
                "key": "K",
                "value": "v",
                "target": ["preview"],
                "git_branch": "feat",
                "upsert": True,
            },
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["params"]["upsert"] == "true"
        assert kwargs["json"]["gitBranch"] == "feat"
        assert result["envvar"]["id"] == "e9"


class TestProjectMembers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "members": [
                    {
                        "uid": "u1",
                        "username": "alice",
                        "email": "a@example.com",
                        "role": "ADMIN",
                    }
                ],
                "pagination": {"hasNext": False},
            },
        )
        result = self.adapter.execute(
            "vercel.project_members.list",
            {"project_id": "prj_1", "search": "ali"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/projects/prj_1/members")
        assert kwargs["params"]["search"] == "ali"
        assert result["members"][0]["role"] == "ADMIN"

    @patch("adapter.requests.Session.request")
    def test_add(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "prj_1"})
        result = self.adapter.execute(
            "vercel.project_members.add",
            {"project_id": "prj_1", "email": "a@example.com", "role": "PROJECT_VIEWER"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"] == {"email": "a@example.com", "role": "PROJECT_VIEWER"}
        assert result["added"] is True

    def test_add_requires_single_identity(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.project_members.add",
                {"project_id": "prj_1", "role": "ADMIN", "uid": "u", "email": "e"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_remove(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "prj_1"})
        result = self.adapter.execute(
            "vercel.project_members.remove",
            {"project_id": "prj_1", "uid": "u1"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/projects/prj_1/members/u1")
        assert result["removed"] is True


class TestCustomEnvironments:
    def setup_method(self):
        self.adapter = _make_adapter()

    ENV = {
        "id": "env_1",
        "slug": "staging",
        "type": "preview",
        "branchMatcher": {"type": "startsWith", "pattern": "release/"},
        "domains": [{"name": "staging.example.com"}],
        "createdAt": 1,
        "updatedAt": 2,
    }

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"accountLimit": {"total": 3}, "environments": [self.ENV]}
        )
        result = self.adapter.execute(
            "vercel.custom_environments.list", {"project_id": "prj_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v9/projects/prj_1/custom-environments")
        assert result["environments"][0]["domains"] == ["staging.example.com"]

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, self.ENV)
        result = self.adapter.execute(
            "vercel.custom_environments.get",
            {"project_id": "prj_1", "environment": "staging"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v9/projects/prj_1/custom-environments/staging")
        assert result["environment"]["id"] == "env_1"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(201, self.ENV)
        self.adapter.execute(
            "vercel.custom_environments.create",
            {
                "project_id": "prj_1",
                "slug": "staging",
                "branch_matcher": {"type": "startsWith", "pattern": "release/"},
            },
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"]["branchMatcher"]["pattern"] == "release/"

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(200, self.ENV)
        self.adapter.execute(
            "vercel.custom_environments.update",
            {"project_id": "prj_1", "environment": "env_1", "description": "d"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/custom-environments/env_1")
        assert kwargs["json"] == {"description": "d"}

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, self.ENV)
        result = self.adapter.execute(
            "vercel.custom_environments.delete",
            {
                "project_id": "prj_1",
                "environment": "env_1",
                "delete_unassigned_env_vars": True,
            },
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert kwargs["json"] == {"deleteUnassignedEnvironmentVariables": True}
        assert result["deleted"] is True


class TestSharedEnvVars:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_scrubs_secret_values(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {"id": "s1", "key": "TOKEN", "type": "encrypted", "value": "enc"},
                    {"id": "s2", "key": "URL", "type": "plain", "value": "https://x"},
                ],
                "pagination": {"next": None},
            },
        )
        result = self.adapter.execute(
            "vercel.shared_envvars.list",
            {"project_id": "prj_1", "ids": ["s1", "s2"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/env")
        assert kwargs["params"]["projectId"] == "prj_1"
        assert kwargs["params"]["ids"] == "s1,s2"
        assert "value" not in result["envvars"][0]
        assert result["envvars"][1]["value"] == "https://x"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "s1", "key": "TOKEN", "type": "sensitive", "value": "x"}
        )
        result = self.adapter.execute(
            "vercel.shared_envvars.get", {"envvar_id": "s1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/env/s1")
        assert "value" not in result["envvar"]

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {"created": [{"id": "s1", "key": "K", "type": "encrypted"}], "failed": []},
        )
        result = self.adapter.execute(
            "vercel.shared_envvars.create",
            {
                "key": "K",
                "value": "v",
                "target": ["production"],
                "type": "encrypted",
                "project_ids": ["prj_1"],
            },
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"] == {
            "evs": [{"key": "K", "value": "v"}],
            "target": ["production"],
            "type": "encrypted",
            "projectId": ["prj_1"],
        }
        assert result["created"][0]["id"] == "s1"

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"updated": [{"id": "s1", "key": "K"}], "failed": []}
        )
        self.adapter.execute(
            "vercel.shared_envvars.update",
            {"envvar_id": "s1", "value": "new"},
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert kwargs["json"] == {"updates": {"s1": {"value": "new"}}}

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.shared_envvars.update", {"envvar_id": "s1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {"deleted": ["s1"], "failed": []})
        result = self.adapter.execute(
            "vercel.shared_envvars.delete", {"envvar_ids": ["s1"]}, CREDS
        )
        method, _, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert kwargs["json"] == {"ids": ["s1"]}
        assert result["deleted"] == ["s1"]

    @patch("adapter.requests.Session.request")
    def test_disconnect_from_project(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "s1"})
        result = self.adapter.execute(
            "vercel.shared_envvars.unlink",
            {"envvar_id": "s1", "project_id": "prj_1"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v1/env/s1/unlink/prj_1")
        assert result["project_id"] == "prj_1"


class TestApexDomains:
    def setup_method(self):
        self.adapter = _make_adapter()

    DOMAIN = {
        "id": "d1",
        "name": "example.com",
        "serviceType": "zeit.world",
        "verified": True,
        "nameservers": ["ns1.vercel-dns.com"],
        "createdAt": 1,
    }

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"domains": [self.DOMAIN], "pagination": {"next": 1}}
        )
        result = self.adapter.execute("vercel.apex_domains.list", {"limit": 5}, CREDS)
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v5/domains")
        assert kwargs["params"]["limit"] == 5
        assert result["domains"][0]["service_type"] == "zeit.world"
        assert result["pagination"] == {"next": 1}

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, {"domain": self.DOMAIN})
        result = self.adapter.execute(
            "vercel.apex_domains.get", {"domain": "example.com"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v5/domains/example.com")
        assert result["domain"]["id"] == "d1"

    @patch("adapter.requests.Session.request")
    def test_get_config(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "configuredBy": "A",
                "misconfigured": False,
                "acceptedChallenges": ["http-01"],
                "recommendedCNAME": [],
                "recommendedIPv4": [{"rank": 1, "value": ["76.76.21.21"]}],
            },
        )
        result = self.adapter.execute(
            "vercel.apex_domains.get_config",
            {"domain": "example.com", "project_id": "prj_1", "strict": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v6/domains/example.com/config")
        assert kwargs["params"]["projectIdOrName"] == "prj_1"
        assert kwargs["params"]["strict"] == "true"
        assert result["config"]["misconfigured"] is False

    @patch("adapter.requests.Session.request")
    def test_add(self, mock_request):
        mock_request.return_value = MockResponse(200, {"domain": self.DOMAIN})
        self.adapter.execute(
            "vercel.apex_domains.add", {"domain": "example.com", "zone": True}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v7/domains")
        assert kwargs["json"] == {"name": "example.com", "method": "add", "zone": True}

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"echMode": "disabled", "zone": True}
        )
        result = self.adapter.execute(
            "vercel.apex_domains.update",
            {"domain": "example.com", "ech_mode": "disabled", "renew": False},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v3/domains/example.com")
        assert kwargs["json"] == {"op": "update", "echMode": "disabled"}
        assert result["ech_mode"] == "disabled"
        assert result["zone"] is True

    def test_update_requires_field(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.apex_domains.update", {"domain": "example.com"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_move_out(self, mock_request):
        mock_request.return_value = MockResponse(200, {"moved": True})
        result = self.adapter.execute(
            "vercel.apex_domains.move_out",
            {"domain": "example.com", "destination": "team_2"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v3/domains/example.com")
        assert kwargs["json"] == {"op": "move-out", "destination": "team_2"}
        assert result["moved"] is True

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {"uid": "d1"})
        result = self.adapter.execute(
            "vercel.apex_domains.delete", {"domain": "example.com"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v6/domains/example.com")
        assert result["uid"] == "d1"

    @patch("adapter.requests.Session.request")
    def test_get_verification(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"txtRecord": "vc-domain-verify=abc", "verificationDomain": "_vercel"}
        )
        result = self.adapter.execute(
            "vercel.apex_domains.get_verification", {"domain": "example.com"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v9/domains/example.com/verification")
        assert result["txt_record"] == "vc-domain-verify=abc"

    @patch("adapter.requests.Session.request")
    def test_list_project_domains(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projectDomains": [{"name": "www.example.com", "projectId": "prj_1"}],
                "pagination": {},
            },
        )
        result = self.adapter.execute(
            "vercel.apex_domains.list_project_domains",
            {"domain": "example.com"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/domains/example.com/project-domains")
        assert result["project_domains"][0]["project_id"] == "prj_1"


class TestDnsRecords:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "records": [
                    {"id": "rec_1", "name": "www", "type": "CNAME", "value": "x"}
                ],
                "pagination": {"next": None},
            },
        )
        result = self.adapter.execute(
            "vercel.dns_records.list", {"domain": "example.com", "limit": 20}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v5/domains/example.com/records")
        assert kwargs["params"]["limit"] == 20
        assert result["records"][0]["type"] == "CNAME"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(200, {"uid": "rec_2"})
        result = self.adapter.execute(
            "vercel.dns_records.create",
            {
                "domain": "example.com",
                "name": "",
                "type": "MX",
                "value": "mail.example.com",
                "mx_priority": 10,
                "ttl": 60,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v2/domains/example.com/records")
        assert kwargs["json"] == {
            "name": "",
            "type": "MX",
            "value": "mail.example.com",
            "ttl": 60,
            "mxPriority": 10,
        }
        assert result["record_id"] == "rec_2"

    def test_create_requires_name(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.dns_records.create",
                {"domain": "example.com", "type": "A"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "rec_1",
                "name": "www",
                "recordType": "A",
                "type": "record",
                "value": "1.2.3.4",
            },
        )
        result = self.adapter.execute(
            "vercel.dns_records.update",
            {"record_id": "rec_1", "value": "1.2.3.4"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v1/domains/records/rec_1")
        assert kwargs["json"] == {"value": "1.2.3.4"}
        assert result["record"]["value"] == "1.2.3.4"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "vercel.dns_records.delete",
            {"domain": "example.com", "record_id": "rec_1"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v2/domains/example.com/records/rec_1")
        assert result["deleted"] is True

    @patch("adapter.requests.Session.request")
    def test_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404, {"error": {"message": "no"}})
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.dns_records.list", {"domain": "missing.com"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestCerts:
    def setup_method(self):
        self.adapter = _make_adapter()

    CERT = {
        "id": "cert_1",
        "cns": ["example.com"],
        "autoRenew": True,
        "createdAt": 1,
        "expiresAt": 2,
    }

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"certs": [self.CERT], "pagination": {}}
        )
        result = self.adapter.execute("vercel.certs.list", {"limit": 5}, CREDS)
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v8/certs")
        assert "limit" not in (kwargs.get("params") or {})
        assert result["certs"][0]["auto_renew"] is True

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, self.CERT)
        result = self.adapter.execute("vercel.certs.get", {"cert_id": "cert_1"}, CREDS)
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v8/certs/cert_1")
        assert result["cert"]["cns"] == ["example.com"]

    @patch("adapter.requests.Session.request")
    def test_issue(self, mock_request):
        mock_request.return_value = MockResponse(200, self.CERT)
        self.adapter.execute("vercel.certs.issue", {"cns": ["example.com"]}, CREDS)
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"] == {"cns": ["example.com"]}

    @patch("adapter.requests.Session.request")
    def test_upload(self, mock_request):
        mock_request.return_value = MockResponse(200, self.CERT)
        result = self.adapter.execute(
            "vercel.certs.upload",
            {"cert": "C", "key": "K", "ca": "A", "skip_validation": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url.endswith("/v8/certs")
        assert kwargs["json"] == {
            "cert": "C",
            "key": "K",
            "ca": "A",
            "skipValidation": True,
        }
        assert "key" not in result["cert"]

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {})
        result = self.adapter.execute(
            "vercel.certs.delete", {"cert_id": "cert_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v8/certs/cert_1")
        assert result["deleted"] is True


class TestTeamsExtra:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "team_1", "slug": "acme"})
        result = self.adapter.execute(
            "vercel.teams.create", {"slug": "acme", "name": "Acme"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/teams")
        assert kwargs["json"] == {"slug": "acme", "name": "Acme"}
        assert result["team"]["id"] == "team_1"

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "team_1",
                "slug": "acme",
                "name": "Acme Inc",
                "inviteCode": "secret-invite",
            },
        )
        result = self.adapter.execute(
            "vercel.teams.update", {"team_id": "team_1", "name": "Acme Inc"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v2/teams/team_1")
        assert kwargs["json"] == {"name": "Acme Inc"}
        assert result["team"]["name"] == "Acme Inc"
        assert "inviteCode" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "team_1"})
        self.adapter.execute(
            "vercel.teams.delete",
            {"team_id": "team_1", "reason": "done", "new_default_team_id": "team_2"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/teams/team_1")
        assert kwargs["params"]["newDefaultTeamId"] == "team_2"
        assert kwargs["json"]["reasons"][0]["description"] == "done"

    @patch("adapter.requests.Session.request")
    def test_list_members(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "members": [{"uid": "u1", "role": "OWNER", "confirmed": True}],
                "pagination": {"next": 3},
            },
        )
        result = self.adapter.execute(
            "vercel.team_members.list", {"team_id": "team_1", "role": "OWNER"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v3/teams/team_1/members")
        assert kwargs["params"]["role"] == "OWNER"
        assert result["members"][0]["uid"] == "u1"
        assert result["pagination"] == {"next": 3}

    @patch("adapter.requests.Session.request")
    def test_invite(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"uid": "u2", "email": "b@example.com", "role": "MEMBER"}
        )
        result = self.adapter.execute(
            "vercel.team_members.invite",
            {
                "team_id": "team_1",
                "email": "b@example.com",
                "role": "MEMBER",
                "projects": [{"project_id": "prj_1", "role": "PROJECT_VIEWER"}],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v2/teams/team_1/members")
        assert kwargs["json"] == [
            {
                "email": "b@example.com",
                "role": "MEMBER",
                "projects": [{"projectId": "prj_1", "role": "PROJECT_VIEWER"}],
            }
        ]
        assert result["member"]["uid"] == "u2"

    @patch("adapter.requests.Session.request")
    def test_update_member(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "u2"})
        self.adapter.execute(
            "vercel.team_members.update",
            {"team_id": "team_1", "uid": "u2", "role": "VIEWER"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v1/teams/team_1/members/u2")
        assert kwargs["json"] == {"role": "VIEWER"}

    @patch("adapter.requests.Session.request")
    def test_remove_member(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "u2"})
        result = self.adapter.execute(
            "vercel.team_members.remove", {"team_id": "team_1", "uid": "u2"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/teams/team_1/members/u2")
        assert result["removed"] is True

    @patch("adapter.requests.Session.request")
    def test_request_access(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"teamSlug": "acme", "teamName": "Acme", "confirmed": False}
        )
        result = self.adapter.execute(
            "vercel.teams.request_access",
            {"team_id": "team_1", "origin": "github", "repo_id": "r1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/teams/team_1/request")
        assert kwargs["json"] == {"joinedFrom": {"origin": "github", "repoId": "r1"}}
        assert result["access_request"]["confirmed"] is False

    @patch("adapter.requests.Session.request")
    def test_get_access_request(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"teamSlug": "acme", "confirmed": True, "accessRequestedAt": 1}
        )
        result = self.adapter.execute(
            "vercel.teams.get_access_request",
            {"team_id": "team_1", "user_id": "u3"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/teams/team_1/request/u3")
        assert result["access_request"]["confirmed"] is True

    @patch("adapter.requests.Session.request")
    def test_join(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"teamId": "team_1", "slug": "acme", "name": "Acme", "from": "email"}
        )
        result = self.adapter.execute(
            "vercel.teams.join", {"team_id": "team_1", "invite_code": "abc"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/teams/team_1/members/teams/join")
        assert kwargs["json"] == {"inviteCode": "abc"}
        assert result["team"]["id"] == "team_1"

    @patch("adapter.requests.Session.request")
    def test_delete_invite_code(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "inv_1"})
        result = self.adapter.execute(
            "vercel.teams.delete_invite_code",
            {"team_id": "team_1", "invite_id": "inv_1"},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/teams/team_1/invites/inv_1")
        assert result["deleted"] is True


class TestWebhooks:
    def setup_method(self):
        self.adapter = _make_adapter()

    HOOK = {
        "id": "hook_1",
        "url": "https://example.com/hook",
        "events": ["deployment.created"],
        "projectIds": ["prj_1"],
        "createdAt": 1,
        "updatedAt": 2,
    }

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(200, [self.HOOK])
        result = self.adapter.execute(
            "vercel.webhooks.list", {"project_id": "prj_1"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/webhooks")
        assert kwargs["params"]["projectId"] == "prj_1"
        assert result["webhooks"][0]["id"] == "hook_1"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, self.HOOK)
        result = self.adapter.execute(
            "vercel.webhooks.get", {"webhook_id": "hook_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/webhooks/hook_1")
        assert result["webhook"]["events"] == ["deployment.created"]

    @patch("adapter.requests.Session.request")
    def test_create_scrubs_secret(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {**self.HOOK, "secret": "whsec_supersecret"}
        )
        result = self.adapter.execute(
            "vercel.webhooks.create",
            {
                "url": "https://example.com/hook",
                "events": ["deployment.created"],
                "project_ids": ["prj_1"],
            },
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["json"] == {
            "url": "https://example.com/hook",
            "events": ["deployment.created"],
            "projectIds": ["prj_1"],
        }
        assert "whsec_supersecret" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.webhooks.delete", {"webhook_id": "hook_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/webhooks/hook_1")
        assert result["deleted"] is True


class TestDrains:
    def setup_method(self):
        self.adapter = _make_adapter()

    DRAIN = {
        "id": "drn_1",
        "name": "logs",
        "status": "enabled",
        "projectIds": ["prj_1"],
        "schemas": {"log": {"version": "v1"}},
        "delivery": {
            "type": "http",
            "endpoint": "https://logs.example.com",
            "encoding": "json",
            "headers": {"Authorization": "Bearer drain-secret"},
            "secret": "sig-secret",
        },
        "createdAt": 1,
        "updatedAt": 2,
    }

    @patch("adapter.requests.Session.request")
    def test_list_scrubs_delivery_auth(self, mock_request):
        mock_request.return_value = MockResponse(200, {"drains": [self.DRAIN]})
        result = self.adapter.execute(
            "vercel.drains.list", {"include_delivery_stats": True}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/drains")
        assert kwargs["params"]["includeDeliveryStats"] == "true"
        drain = result["drains"][0]
        assert drain["delivery"]["endpoint"] == "https://logs.example.com"
        assert "drain-secret" not in str(result)
        assert "sig-secret" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(200, self.DRAIN)
        result = self.adapter.execute("vercel.drains.get", {"drain_id": "drn_1"}, CREDS)
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/drains/drn_1")
        assert result["drain"]["status"] == "enabled"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(200, self.DRAIN)
        delivery = {
            "type": "http",
            "endpoint": "https://logs.example.com",
            "encoding": "json",
            "headers": {},
        }
        self.adapter.execute(
            "vercel.drains.create",
            {
                "name": "logs",
                "projects": "some",
                "project_ids": ["prj_1"],
                "schemas": {"log": {"version": "v1"}},
                "delivery": delivery,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/drains")
        assert kwargs["json"]["projectIds"] == ["prj_1"]
        assert kwargs["json"]["delivery"] == delivery

    @patch("adapter.requests.Session.request")
    def test_update(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {**self.DRAIN, "status": "disabled"}
        )
        result = self.adapter.execute(
            "vercel.drains.update", {"drain_id": "drn_1", "status": "disabled"}, CREDS
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url.endswith("/v1/drains/drn_1")
        assert kwargs["json"] == {"status": "disabled"}
        assert result["drain"]["status"] == "disabled"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.drains.delete", {"drain_id": "drn_1"}, CREDS
        )
        method, url, _ = _call(mock_request)
        assert method == "DELETE"
        assert url.endswith("/v1/drains/drn_1")
        assert result["deleted"] is True

    @patch("adapter.requests.Session.request")
    def test_test(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"status": "error", "endpoint": "https://x", "error": "timeout"}
        )
        result = self.adapter.execute(
            "vercel.drains.test",
            {"schemas": {"log": {"version": "v1"}}, "delivery": {"type": "http"}},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/drains/test")
        assert result["error"] == "timeout"


class TestEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "events": [
                    {
                        "id": "ev_1",
                        "type": "deployment",
                        "text": "deployed",
                        "createdAt": 1,
                        "principalId": "u1",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "vercel.events.list",
            {"types": ["deployment", "login"], "project_ids": ["p1"], "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v3/events")
        assert kwargs["params"]["types"] == "deployment,login"
        assert kwargs["params"]["projectIds"] == "p1"
        assert result["events"][0]["principal_id"] == "u1"

    @patch("adapter.requests.Session.request")
    def test_list_types(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"types": [{"name": "deployment"}], "categories": [{"id": "c"}]}
        )
        result = self.adapter.execute("vercel.events.list_types", {}, CREDS)
        method, url, _ = _call(mock_request)
        assert method == "GET"
        assert url.endswith("/v1/events/types")
        assert result["types"][0]["name"] == "deployment"


class TestEdgeCache:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_invalidate_by_tags(self, mock_request):
        mock_request.return_value = MockResponse(200)
        result = self.adapter.execute(
            "vercel.edge_cache.invalidate_by_tags",
            {"project_id": "prj_1", "tags": ["blog"], "target": "production"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/edge-cache/invalidate-by-tags")
        assert kwargs["params"]["projectIdOrName"] == "prj_1"
        assert kwargs["json"] == {"tags": ["blog"], "target": "production"}
        assert result["ok"] is True

    @patch("adapter.requests.Session.request")
    def test_delete_by_tags(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "vercel.edge_cache.delete_by_tags",
            {
                "project_id": "prj_1",
                "tags": ["blog"],
                "revalidation_deadline_seconds": 30,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/edge-cache/dangerously-delete-by-tags")
        assert kwargs["json"]["revalidationDeadlineSeconds"] == 30

    @patch("adapter.requests.Session.request")
    def test_invalidate_by_src_images(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "vercel.edge_cache.invalidate_by_src_images",
            {"project_id": "prj_1", "src_images": ["/hero.png"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/edge-cache/invalidate-by-src-images")
        assert kwargs["json"] == {"srcImages": ["/hero.png"]}

    @patch("adapter.requests.Session.request")
    def test_delete_by_src_images(self, mock_request):
        mock_request.return_value = MockResponse(200)
        self.adapter.execute(
            "vercel.edge_cache.delete_by_src_images",
            {"project_id": "prj_1", "src_images": ["/hero.png"]},
            CREDS,
        )
        method, url, _ = _call(mock_request)
        assert method == "POST"
        assert url.endswith("/v1/edge-cache/dangerously-delete-by-src-images")

    def test_missing_project(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.edge_cache.invalidate_by_tags", {"tags": ["a"]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"accessGroups": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.access_groups.list",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/access-groups"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["access_groups"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestAccessGroupsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.get",
            {"access_group_id": "access_group_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/access-groups/access_group_id_1"
        assert result["access_group"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.create",
            {"name": "v_name", "projects": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/access-groups"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["projects"] == [{"k": "v"}]
        assert result["access_group"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.update",
            {"access_group_id": "access_group_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/access-groups/access_group_id_1"
        assert kwargs["json"]["name"] == "v_name"
        assert result["access_group"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.access_groups.delete",
            {"access_group_id": "access_group_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/access-groups/access_group_id_1"
        assert result["deleted"] is True
        assert result["access_group_id"] == "access_group_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsListMembers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"members": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.access_groups.list_members",
            {"access_group_id": "access_group_id_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/access-groups/access_group_id_1/members"
        )
        assert kwargs["params"]["limit"] == 5
        assert result["members"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.list_members", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsListProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"projects": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.access_groups.list_projects",
            {"access_group_id": "access_group_id_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/access-groups/access_group_id_1/projects"
        )
        assert kwargs["params"]["limit"] == 5
        assert result["projects"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.list_projects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsAddProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.add_project",
            {
                "access_group_id": "access_group_id_1",
                "project_id": "v_project_id",
                "role": "ADMIN",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url == "https://api.vercel.com/v1/access-groups/access_group_id_1/projects"
        )
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["role"] == "ADMIN"
        assert result["access_group_project"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.add_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsGetProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.get_project",
            {"access_group_id": "access_group_id_1", "project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/access-groups/access_group_id_1/projects/project_id_1"
        )
        assert result["access_group_project"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsUpdateProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.access_groups.update_project",
            {
                "access_group_id": "access_group_id_1",
                "project_id": "project_id_1",
                "role": "ADMIN",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/access-groups/access_group_id_1/projects/project_id_1"
        )
        assert kwargs["json"]["role"] == "ADMIN"
        assert result["access_group_project"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.update_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAccessGroupsRemoveProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.access_groups.remove_project",
            {"access_group_id": "access_group_id_1", "project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/access-groups/access_group_id_1/projects/project_id_1"
        )
        assert result["removed"] is True
        assert result["project_id"] == "project_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.access_groups.remove_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayListBudgets:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"budgets": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.ai_gateway.list_budgets",
            {"scope_type": "team"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/budgets/list"
        assert kwargs["params"]["scopeType"] == "team"
        assert result["budgets"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}


class TestAiGatewayUpsertBudget:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.upsert_budget",
            {"scope_type": "team", "limit_amount": 5, "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/ai-gateway/budgets"
        assert kwargs["json"]["scopeType"] == "team"
        assert kwargs["json"]["limitAmount"] == 5
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert result["budget"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.upsert_budget", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayArchiveBudget:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.archive_budget",
            {"scope_type": "team", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/ai-gateway/budgets"
        assert kwargs["params"]["scopeType"] == "team"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["budget"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.archive_budget", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayListBudgetDefaults:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"defaults": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ai_gateway.list_budget_defaults",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/budgets/defaults/list"
        assert result["defaults"][0]["id"] == "i1"


class TestAiGatewayUpsertBudgetDefault:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.upsert_budget_default",
            {"scope_type": "team", "limit_amount": 5, "refresh_period": "daily"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/ai-gateway/budgets/defaults"
        assert kwargs["json"]["scopeType"] == "team"
        assert kwargs["json"]["limitAmount"] == 5
        assert kwargs["json"]["refreshPeriod"] == "daily"
        assert result["default"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.upsert_budget_default", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayArchiveBudgetDefault:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.ai_gateway.archive_budget_default",
            {"scope_type": "team"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/ai-gateway/budgets/defaults"
        assert kwargs["params"]["scopeType"] == "team"
        assert result["archived"] is True
        assert result["scope_type"] == "team"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.archive_budget_default", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayListByokCredentials:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"credentials": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ai_gateway.list_byok_credentials",
            {"owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/byok-credentials/list"
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["credentials"][0]["id"] == "i1"


class TestAiGatewayGetByokCredential:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.get_byok_credential",
            {"credential_id": "credential_id_1", "owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/ai-gateway/byok-credentials/credential_id_1"
        )
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["credential"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.get_byok_credential", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayCreateByokCredential:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.create_byok_credential",
            {
                "provider_slug": "v_provider_slug",
                "name": "v_name",
                "credential": {"k": "v"},
                "active": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/ai-gateway/byok-credentials"
        assert kwargs["json"]["providerSlug"] == "v_provider_slug"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["credential"] == {"k": "v"}
        assert kwargs["json"]["active"] is True
        assert result["credential"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.create_byok_credential", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayUpdateByokCredential:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.update_byok_credential",
            {
                "credential_id": "credential_id_1",
                "owner_id": "v_owner_id",
                "name": "v_name",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url == "https://api.vercel.com/ai-gateway/byok-credentials/credential_id_1"
        )
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert kwargs["json"]["name"] == "v_name"
        assert result["credential"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.update_byok_credential", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayDeleteByokCredential:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.ai_gateway.delete_byok_credential",
            {"credential_id": "credential_id_1", "owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url == "https://api.vercel.com/ai-gateway/byok-credentials/credential_id_1"
        )
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["deleted"] is True
        assert result["credential_id"] == "credential_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.delete_byok_credential", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayListVirtualModelConfigs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"virtualModelConfigs": [{"id": "i1"}], "cursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.ai_gateway.list_virtual_model_configs",
            {"owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/virtual-model-configs/list"
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["virtual_model_configs"][0]["id"] == "i1"
        assert result["cursor"] == {"next": 2}


class TestAiGatewayGetVirtualModelConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.get_virtual_model_config",
            {"slug": "slug_1", "owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/virtual-model-configs/slug_1"
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["virtual_model_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.ai_gateway.get_virtual_model_config", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayCreateVirtualModelConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.create_virtual_model_config",
            {"config": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/ai-gateway/virtual-model-configs"
        assert kwargs["json"] == {"k": "v"}
        assert result["virtual_model_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.ai_gateway.create_virtual_model_config", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayUpdateVirtualModelConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.update_virtual_model_config",
            {"slug": "slug_1", "config": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/ai-gateway/virtual-model-configs/slug_1"
        assert kwargs["json"] == {"k": "v"}
        assert result["virtual_model_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.ai_gateway.update_virtual_model_config", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayDeleteVirtualModelConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.ai_gateway.delete_virtual_model_config",
            {"slug": "slug_1", "owner_id": "v_owner_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/ai-gateway/virtual-model-configs/slug_1"
        assert kwargs["params"]["ownerId"] == "v_owner_id"
        assert result["deleted"] is True
        assert result["slug"] == "slug_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.ai_gateway.delete_virtual_model_config", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayListRouters:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"routers": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ai_gateway.list_routers",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/ai-gateway/routers"
        assert result["routers"][0]["id"] == "i1"


class TestAiGatewayListRules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"rules": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.ai_gateway.list_rules",
            {"include_disabled": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/ai-gateway/rules"
        assert kwargs["params"]["includeDisabled"] == "true"
        assert result["rules"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}


class TestAiGatewayCreateRule:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.create_rule",
            {"rule": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/ai-gateway/rules"
        assert kwargs["json"] == {"k": "v"}
        assert result["rule"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.create_rule", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayUpdateRule:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.update_rule",
            {"rule": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/ai-gateway/rules"
        assert kwargs["json"] == {"k": "v"}
        assert result["rule"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.update_rule", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayDeleteRule:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.ai_gateway.delete_rule",
            {"rule_id": "v_rule_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/ai-gateway/rules"
        assert kwargs["params"]["ruleId"] == "v_rule_id"
        assert result["deleted"] is True
        assert result["rule_id"] == "v_rule_id"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.delete_rule", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAiGatewayUpdateApiKeyQuota:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ai_gateway.update_api_key_quota",
            {"api_key_id": "api_key_id_1", "limit_amount": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/api-keys/api_key_id_1/quota"
        assert kwargs["json"]["limitAmount"] == 5
        assert result["quota"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ai_gateway.update_api_key_quota", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRemoteCacheGetStatus:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.remote_cache.get_status",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v8/artifacts/status"
        assert result["status"]["id"] == "i1"


class TestRemoteCacheQueryArtifacts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.remote_cache.query_artifacts",
            {"hashes": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v8/artifacts"
        assert kwargs["json"]["hashes"] == ["a1"]
        assert result["artifacts"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.remote_cache.query_artifacts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRemoteCacheRecordEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.remote_cache.record_events",
            {"events": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v8/artifacts/events"
        assert kwargs["json"] == [{"k": "v"}]
        assert result["recorded"] is True

    @patch("adapter.requests.Session.request")
    def test_client_headers(self, mock_request):
        mock_request.return_value = MockResponse(204)
        self.adapter.execute(
            "vercel.remote_cache.record_events",
            {"events": [{"k": "v"}], "ci": "github-actions", "interactive": 0},
            CREDS,
        )
        method, _, kwargs = _call(mock_request)
        assert method == "POST"
        assert kwargs["headers"]["x-artifact-client-ci"] == "github-actions"
        assert kwargs["headers"]["x-artifact-client-interactive"] == "0"
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.remote_cache.record_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRemoteCacheDeleteAll:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.remote_cache.delete_all",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v8/artifacts"
        assert result["result"]["id"] == "i1"


class TestAuthTokensList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "tokens": [{"id": "i1", "token": "secret-value"}],
                "pagination": {"next": 2},
            },
        )
        result = self.adapter.execute(
            "vercel.auth_tokens.list",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v6/user/tokens"
        assert result["tokens"][0]["id"] == "i1"
        assert "token" not in result["tokens"][0]
        assert result["pagination"] == {"next": 2}


class TestAuthTokensGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"token": {"id": "i1", "token": "secret-value"}}
        )
        result = self.adapter.execute(
            "vercel.auth_tokens.get",
            {"token_id": "token_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v5/user/tokens/token_id_1"
        assert result["token"]["id"] == "i1"
        assert "token" not in result["token"]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.auth_tokens.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAuthTokensDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.auth_tokens.delete",
            {"token_id": "token_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v3/user/tokens/token_id_1"
        assert result["deleted"] is True
        assert result["token_id"] == "token_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.auth_tokens.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBillingListCharges:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.billing.list_charges",
            {"from": "v_from", "to": "v_to"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/billing/charges"
        assert kwargs["params"]["from"] == "v_from"
        assert kwargs["params"]["to"] == "v_to"
        assert result["charges"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.billing.list_charges", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBillingListContractCommitments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.billing.list_contract_commitments",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/billing/contract-commitments"
        assert result["commitments"]["id"] == "i1"


class TestBillingBuyCredits:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.billing.buy_credits",
            {"credit_type": "gateway", "amount": 50},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/billing/buy"
        assert kwargs["json"] == {
            "item": {"type": "credits", "creditType": "gateway", "amount": 50}
        }
        assert result["purchase"]["id"] == "i1"

    def test_missing_amount(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.billing.buy_credits", {"credit_type": "v0"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.billing.buy_credits", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"redirects": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.bulk_redirects.list",
            {"project_id": "v_project_id", "version_id": "v_version_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/bulk-redirects"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["versionId"] == "v_version_id"
        assert result["redirects"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsStage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.bulk_redirects.stage",
            {
                "project_id": "v_project_id",
                "team_id": "v_team_id",
                "redirects": [{"k": "v"}],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/v1/bulk-redirects"
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["teamId"] == "v_team_id"
        assert kwargs["json"]["redirects"] == [{"k": "v"}]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.stage", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsEdit:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.bulk_redirects.edit",
            {"project_id": "v_project_id", "redirect": {"k": "v"}, "restore": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/bulk-redirects"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["redirect"] == {"k": "v"}
        assert kwargs["json"]["restore"] is True
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.edit", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.bulk_redirects.delete",
            {"project_id": "v_project_id", "redirects": ["a1"], "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/bulk-redirects"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["redirects"] == ["a1"]
        assert kwargs["json"]["name"] == "v_name"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsRestore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.bulk_redirects.restore",
            {"project_id": "v_project_id", "redirects": ["a1"], "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/bulk-redirects/restore"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["redirects"] == ["a1"]
        assert kwargs["json"]["name"] == "v_name"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.restore", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsListVersions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"versions": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.bulk_redirects.list_versions",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/bulk-redirects/versions"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["versions"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.list_versions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestBulkRedirectsUpdateVersion:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"version": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.bulk_redirects.update_version",
            {
                "project_id": "v_project_id",
                "version_id": "v_version_id",
                "action": "promote",
                "name": "v_name",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/bulk-redirects/versions"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["id"] == "v_version_id"
        assert kwargs["json"]["action"] == "promote"
        assert kwargs["json"]["name"] == "v_name"
        assert result["version"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.bulk_redirects.update_version", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"checks": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.checks.list",
            {"project_id": "project_id_1", "blocks": "build-start"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/projects/project_id_1/checks"
        assert kwargs["params"]["blocks"] == "build-start"
        assert result["checks"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.get",
            {"project_id": "project_id_1", "check_id": "check_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v2/projects/project_id_1/checks/check_id_1"
        )
        assert result["check"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.create",
            {
                "project_id": "project_id_1",
                "name": "v_name",
                "requires": "build-ready",
                "blocks": "build-start",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v2/projects/project_id_1/checks"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["requires"] == "build-ready"
        assert kwargs["json"]["blocks"] == "build-start"
        assert result["check"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.update",
            {"project_id": "project_id_1", "check_id": "check_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url == "https://api.vercel.com/v2/projects/project_id_1/checks/check_id_1"
        )
        assert kwargs["json"]["name"] == "v_name"
        assert result["check"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.checks.delete",
            {"project_id": "project_id_1", "check_id": "check_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url == "https://api.vercel.com/v2/projects/project_id_1/checks/check_id_1"
        )
        assert result["deleted"] is True
        assert result["check_id"] == "check_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksListRuns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"runs": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.checks.list_runs",
            {"project_id": "project_id_1", "check_id": "check_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v2/projects/project_id_1/checks/check_id_1/runs"
        )
        assert result["runs"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.list_runs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksListDeploymentRuns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"runs": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.checks.list_deployment_runs",
            {"deployment_id": "deployment_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/deployments/deployment_id_1/check-runs"
        assert result["runs"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.list_deployment_runs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksGetDeploymentRun:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.get_deployment_run",
            {"deployment_id": "deployment_id_1", "check_run_id": "check_run_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v2/deployments/deployment_id_1/check-runs/check_run_id_1"
        )
        assert result["run"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.get_deployment_run", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksCreateDeploymentRun:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.create_deployment_run",
            {"deployment_id": "deployment_id_1", "check_id": "v_check_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v2/deployments/deployment_id_1/check-runs"
        assert kwargs["json"]["checkId"] == "v_check_id"
        assert result["run"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.create_deployment_run", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestChecksUpdateDeploymentRun:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.checks.update_deployment_run",
            {
                "deployment_id": "deployment_id_1",
                "check_run_id": "check_run_id_1",
                "status": "queued",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v2/deployments/deployment_id_1/check-runs/check_run_id_1"
        )
        assert kwargs["json"]["status"] == "queued"
        assert result["run"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.checks.update_deployment_run", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "connectors": [{"id": "i1", "appTokens": {"scopes": ["chat:write"]}}],
                "pagination": {"next": 2},
            },
        )
        result = self.adapter.execute(
            "vercel.connectors.list",
            {"limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/connect/connectors"
        assert kwargs["params"]["limit"] == 5
        assert result["connectors"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestConnectorsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "appTokens": {"scopes": ["chat:write"]}}
        )
        result = self.adapter.execute(
            "vercel.connectors.get",
            {"connector": "connector_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/connect/connectors/connector_1"
        assert result["connector"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "appTokens": {"scopes": ["chat:write"]}}
        )
        result = self.adapter.execute(
            "vercel.connectors.create",
            {"data": {"k": "v"}, "type": "v_type"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/connect/connectors"
        assert kwargs["json"]["data"] == {"k": "v"}
        assert kwargs["json"]["type"] == "v_type"
        assert result["connector"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "connector": {"id": "i1", "name": "slack"},
                "reconsentNeeded": True,
                "reinstallNeeded": False,
                "serviceSync": {},
            },
        )
        result = self.adapter.execute(
            "vercel.connectors.update",
            {"connector": "connector_1", "name": "slack"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v2/connect/connectors/connector_1"
        assert kwargs["json"] == {"name": "slack"}
        assert result == {
            "connector": {"id": "i1", "name": "slack"},
            "reconsent_needed": True,
            "reinstall_needed": False,
        }

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.connectors.delete",
            {"connector": "connector_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/connect/connectors/connector_1"
        assert result["deleted"] is True
        assert result["connector"] == "connector_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsSetTriggerDestinations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "appTokens": {"scopes": ["chat:write"]}}
        )
        result = self.adapter.execute(
            "vercel.connectors.set_trigger_destinations",
            {"connector": "connector_1", "destinations": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/connect/connectors/connector_1/trigger-destinations"
        )
        assert kwargs["json"]["destinations"] == [{"k": "v"}]
        assert result["connector"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.connectors.set_trigger_destinations", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestConnectorsEject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "appTokens": {"scopes": ["chat:write"]}}
        )
        result = self.adapter.execute(
            "vercel.connectors.eject",
            {"connector": "connector_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/connect/connectors/connector_1/managed/eject"
        )
        assert result["connector"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.eject", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsListProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"projects": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.connectors.list_projects",
            {"connector": "connector_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v2/connect/connectors/connector_1/projects"
        )
        assert kwargs["params"]["limit"] == 5
        assert result["projects"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.list_projects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsGetProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.connectors.get_project",
            {"connector": "connector_1", "project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/connect/connectors/connector_1/projects/project_id_1"
        )
        assert result["connection"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsConnectProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.connectors.connect_project",
            {
                "connector": "connector_1",
                "project_id": "project_id_1",
                "environments": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/connect/connectors/connector_1/projects/project_id_1"
        )
        assert kwargs["json"]["environments"] == ["a1"]
        assert result["connection"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.connect_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsDisconnectProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.connectors.disconnect_project",
            {"connector": "connector_1", "project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/connect/connectors/connector_1/projects/project_id_1"
        )
        assert result["disconnected"] is True
        assert result["project_id"] == "project_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.disconnect_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestConnectorsListForProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "connectors": [{"id": "i1", "appTokens": {"scopes": ["chat:write"]}}],
                "pagination": {"next": 2},
            },
        )
        result = self.adapter.execute(
            "vercel.connectors.list_for_project",
            {"project_id": "project_id_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v2/connect/projects/project_id_1/connectors"
        )
        assert kwargs["params"]["limit"] == 5
        assert result["connectors"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.connectors.list_for_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDaemonsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"daemons": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.daemons.list",
            {"project_id": "project_id_1", "limit": "v_limit"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/daemons"
        assert kwargs["params"]["limit"] == "v_limit"
        assert result["daemons"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.daemons.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDaemonsSetInstances:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.daemons.set_instances",
            {
                "project_id": "project_id_1",
                "daemon_name": "daemon_name_1",
                "instances": {"k": "v"},
                "target": "production",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/daemons/daemon_name_1/instances"
        )
        assert kwargs["params"]["target"] == "production"
        assert kwargs["json"] == {"k": "v"}
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.daemons.set_instances", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDaemonsRestartInstance:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.daemons.restart_instance",
            {
                "project_id": "project_id_1",
                "daemon_name": "daemon_name_1",
                "instance_id": "instance_id_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/daemons/daemon_name_1/instances/instance_id_1/restart"
        )
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.daemons.restart_instance", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDnsRecordsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.dns_records.get",
            {"record_id": "record_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/domains/records/record_id_1"
        assert result["record"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.dns_records.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDnsRecordsReplace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.dns_records.replace",
            {"domain": "domain_1", "records": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/domains/domain_1/records"
        assert kwargs["json"]["records"] == [{"k": "v"}]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.dns_records.replace", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestApexDomainsClaim:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"domain": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.apex_domains.claim",
            {"domain": "domain_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v9/domains/domain_1/claim"
        assert result["domain"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.apex_domains.claim", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarSearch:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"results": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.registrar.search",
            {"domains": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/search"
        assert kwargs["json"]["domains"] == ["a1"]
        assert result["results"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.search", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarListSupportedTlds:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.list_supported_tlds",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/tlds/supported"
        assert result["tlds"]["id"] == "i1"


class TestRegistrarGetTld:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_tld",
            {"tld": "tld_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/tlds/tld_1"
        assert result["tld"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_tld", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetTldPrice:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_tld_price",
            {"tld": "tld_1", "years": "v_years"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/tlds/tld_1/price"
        assert kwargs["params"]["years"] == "v_years"
        assert result["price"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_tld_price", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetAvailability:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_availability",
            {"domain": "domain_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/registrar/domains/domain_1/availability"
        )
        assert result["availability"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_availability", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetPrice:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_price",
            {"domain": "domain_1", "years": "v_years"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/price"
        assert kwargs["params"]["years"] == "v_years"
        assert result["price"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_price", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetBulkPrice:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"results": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.registrar.get_bulk_price",
            {"domains": ["a1"], "years": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/price"
        assert kwargs["json"]["domains"] == ["a1"]
        assert kwargs["json"]["years"] == 5
        assert result["results"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_bulk_price", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetBulkAvailability:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"results": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.registrar.get_bulk_availability",
            {"domains": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/availability"
        assert kwargs["json"]["domains"] == ["a1"]
        assert result["results"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_bulk_availability", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetContactInfoSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_contact_info_schema",
            {"domain": "domain_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/registrar/domains/domain_1/contact-info/schema"
        )
        assert result["schema"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_contact_info_schema", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarBuy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.buy",
            {
                "domain": "domain_1",
                "years": 5,
                "expected_price": 5,
                "auto_renew": True,
                "contact_information": {"k": "v"},
                "language_code": "v_language_code",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/buy"
        assert kwargs["json"]["years"] == 5
        assert kwargs["json"]["expectedPrice"] == 5
        assert kwargs["json"]["autoRenew"] is True
        assert kwargs["json"]["contactInformation"] == {"k": "v"}
        assert kwargs["json"]["languageCode"] == "v_language_code"
        assert result["order"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.buy", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarBuyMany:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        contact = {"firstName": "Ada", "email": "ada@example.com"}
        result = self.adapter.execute(
            "vercel.registrar.buy_many",
            {
                "domains": [
                    {
                        "domain_name": "example.com",
                        "years": 1,
                        "expected_price": 12.5,
                        "auto_renew": True,
                    },
                    {
                        "domain_name": "xn--bcher-kva.com",
                        "years": 2,
                        "expected_price": 30,
                        "auto_renew": False,
                        "language_code": "de",
                    },
                ],
                "contact_information": contact,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/buy"
        assert kwargs["json"]["domains"] == [
            {
                "domainName": "example.com",
                "years": 1,
                "expectedPrice": 12.5,
                "autoRenew": True,
            },
            {
                "domainName": "xn--bcher-kva.com",
                "years": 2,
                "expectedPrice": 30,
                "autoRenew": False,
                "languageCode": "de",
            },
        ]
        assert kwargs["json"]["contactInformation"] == contact
        assert result["order"]["id"] == "i1"

    @patch("adapter.requests.Session.request")
    def test_item_missing_expected_price(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.registrar.buy_many",
                {
                    "domains": [
                        {"domain_name": "example.com", "years": 1, "auto_renew": True}
                    ],
                    "contact_information": {"email": "ada@example.com"},
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        mock_request.assert_not_called()

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.buy_many", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarTransferIn:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.transfer_in",
            {
                "domain": "domain_1",
                "auth_code": "v_auth_code",
                "years": 5,
                "expected_price": 5,
                "auto_renew": True,
                "contact_information": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/transfer"
        assert kwargs["json"]["authCode"] == "v_auth_code"
        assert kwargs["json"]["years"] == 5
        assert kwargs["json"]["expectedPrice"] == 5
        assert kwargs["json"]["autoRenew"] is True
        assert kwargs["json"]["contactInformation"] == {"k": "v"}
        assert result["order"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.transfer_in", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetTransfer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_transfer",
            {"domain": "domain_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/transfer"
        assert result["transfer"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_transfer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarRenew:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.renew",
            {
                "domain": "domain_1",
                "years": 5,
                "expected_price": 5,
                "contact_information": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/renew"
        assert kwargs["json"]["years"] == 5
        assert kwargs["json"]["expectedPrice"] == 5
        assert kwargs["json"]["contactInformation"] == {"k": "v"}
        assert result["order"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.renew", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarUpdateAutoRenew:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.registrar.update_auto_renew",
            {"domain": "domain_1", "auto_renew": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/auto-renew"
        assert kwargs["json"]["autoRenew"] is True
        assert result["updated"] is True
        assert result["domain"] == "domain_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.update_auto_renew", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarUpdateNameservers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.registrar.update_nameservers",
            {"domain": "domain_1", "nameservers": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/registrar/domains/domain_1/nameservers"
        assert kwargs["json"]["nameservers"] == ["a1"]
        assert result["updated"] is True
        assert result["domain"] == "domain_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.update_nameservers", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetContactVerification:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_contact_verification",
            {"domain": "domain_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/registrar/domains/domain_1/contact-verification"
        )
        assert result["verification"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_contact_verification", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRegistrarGetOrder:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.registrar.get_order",
            {"order_id": "order_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/registrar/orders/order_id_1"
        assert result["order"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.registrar.get_order", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list",
            {"project_id": "project_id_1", "state": "active"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v2/projects/project_id_1/feature-flags/flags"
        )
        assert kwargs["params"]["state"] == "active"
        assert result["flags"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListTeam:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_team",
            {"team_id": "team_id_1", "state": "active"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/teams/team_id_1/feature-flags/flags"
        assert kwargs["params"]["state"] == "active"
        assert result["flags"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_team", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.get",
            {"project_id": "project_id_1", "flag": "flag_1", "with_metadata": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/flags/flag_1"
        )
        assert kwargs["params"]["withMetadata"] == "true"
        assert result["flag"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.create",
            {
                "project_id": "project_id_1",
                "slug": "v_slug",
                "kind": "boolean",
                "environments": {"k": "v"},
                "variants": [{"k": "v"}],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert (
            url == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/flags"
        )
        assert kwargs["json"]["slug"] == "v_slug"
        assert kwargs["json"]["kind"] == "boolean"
        assert kwargs["json"]["environments"] == {"k": "v"}
        assert kwargs["json"]["variants"] == [{"k": "v"}]
        assert result["flag"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.update",
            {
                "project_id": "project_id_1",
                "flag": "flag_1",
                "if_match": "v_if_match",
                "environments": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/flags/flag_1"
        )
        assert kwargs["params"]["ifMatch"] == "v_if_match"
        assert kwargs["json"]["environments"] == {"k": "v"}
        assert result["flag"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.feature_flags.delete",
            {"project_id": "project_id_1", "flag": "flag_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/flags/flag_1"
        )
        assert result["deleted"] is True
        assert result["flag"] == "flag_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListVersions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"versions": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_versions",
            {"project_id": "project_id_1", "flag": "flag_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/flags/flag_1/versions"
        )
        assert kwargs["params"]["limit"] == 5
        assert result["versions"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_versions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsGetSettings:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.get_settings",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/settings"
        )
        assert result["settings"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.get_settings", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsUpdateSettings:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.update_settings",
            {"project_id": "project_id_1", "enabled": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/settings"
        )
        assert kwargs["json"]["enabled"] is True
        assert result["settings"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.update_settings", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListTeamSettings:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_team_settings",
            {"team_id": "team_id_1", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/teams/team_id_1/feature-flags/settings"
        assert kwargs["params"]["limit"] == 5
        assert result["settings"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_team_settings", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListLabels:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_labels",
            {
                "project_id": "project_id_1",
                "entity_kind": "v_entity_kind",
                "attribute_key": "v_attribute_key",
                "search": "v_search",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/labels"
        )
        assert kwargs["params"]["entityKind"] == "v_entity_kind"
        assert kwargs["params"]["attributeKey"] == "v_attribute_key"
        assert kwargs["params"]["search"] == "v_search"
        assert result["labels"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_labels", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListLabelCounts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"data": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_label_counts",
            {"project_id": "project_id_1", "entity_kind": "v_entity_kind"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/labels/counts"
        )
        assert kwargs["params"]["entityKind"] == "v_entity_kind"
        assert result["counts"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_label_counts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsLookupLabels:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.lookup_labels",
            {"project_id": "project_id_1", "items": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/labels/lookup"
        )
        assert kwargs["json"]["items"] == [{"k": "v"}]
        assert result["labels"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.lookup_labels", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListSegments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"data": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.feature_flags.list_segments",
            {"project_id": "project_id_1", "with_metadata": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/segments"
        )
        assert kwargs["params"]["withMetadata"] == "true"
        assert result["segments"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_segments", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsGetSegment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.get_segment",
            {
                "project_id": "project_id_1",
                "segment": "segment_1",
                "with_metadata": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/segments/segment_1"
        )
        assert kwargs["params"]["withMetadata"] == "true"
        assert result["segment"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.get_segment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsCreateSegment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.create_segment",
            {
                "project_id": "project_id_1",
                "slug": "v_slug",
                "label": "v_label",
                "data": {"k": "v"},
                "hint": "v_hint",
                "description": "v_description",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/segments"
        )
        assert kwargs["json"]["slug"] == "v_slug"
        assert kwargs["json"]["label"] == "v_label"
        assert kwargs["json"]["data"] == {"k": "v"}
        assert kwargs["json"]["hint"] == "v_hint"
        assert kwargs["json"]["description"] == "v_description"
        assert result["segment"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.create_segment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsUpdateSegment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.update_segment",
            {"project_id": "project_id_1", "segment": "segment_1", "label": "v_label"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/segments/segment_1"
        )
        assert kwargs["json"]["label"] == "v_label"
        assert result["segment"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.update_segment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsDeleteSegment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.feature_flags.delete_segment",
            {"project_id": "project_id_1", "segment": "segment_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/segments/segment_1"
        )
        assert result["deleted"] is True
        assert result["segment"] == "segment_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.delete_segment", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsGetDeploymentFlags:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.feature_flags.get_deployment_flags",
            {"deployment_id": "deployment_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/deployments/deployment_id_1/feature-flags"
        )
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.get_deployment_flags", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsListSdkKeys:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "data": [
                    {
                        "id": "i1",
                        "keyValue": "secret-value",
                        "tokenValue": "secret-value",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "vercel.feature_flags.list_sdk_keys",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/sdk-keys"
        )
        assert result["sdk_keys"][0]["id"] == "i1"
        assert "keyValue" not in result["sdk_keys"][0]
        assert "tokenValue" not in result["sdk_keys"][0]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.list_sdk_keys", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFeatureFlagsDeleteSdkKey:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.feature_flags.delete_sdk_key",
            {"project_id": "project_id_1", "hash_key": "hash_key_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/feature-flags/sdk-keys/hash_key_1"
        )
        assert result["deleted"] is True
        assert result["hash_key"] == "hash_key_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.feature_flags.delete_sdk_key", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.edge_configs.list",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config"
        assert result["edge_configs"][0]["id"] == "i1"


class TestEdgeConfigsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.get",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1"
        assert result["edge_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.create",
            {"slug": "v_slug", "items": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/global-config"
        assert kwargs["json"]["slug"] == "v_slug"
        assert kwargs["json"]["items"] == {"k": "v"}
        assert result["edge_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.update",
            {"edge_config_id": "edge_config_id_1", "slug": "v_slug"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1"
        assert kwargs["json"]["slug"] == "v_slug"
        assert result["edge_config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.edge_configs.delete",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1"
        assert result["deleted"] is True
        assert result["edge_config_id"] == "edge_config_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsListItems:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.edge_configs.list_items",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/items"
        assert result["items"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.list_items", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsGetItem:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.get_item",
            {"edge_config_id": "edge_config_id_1", "key": "key_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/global-config/edge_config_id_1/item/key_1"
        )
        assert result["item"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.get_item", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsUpdateItems:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.update_items",
            {"edge_config_id": "edge_config_id_1", "items": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/items"
        assert kwargs["json"]["items"] == [{"k": "v"}]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.update_items", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsGetSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.get_schema",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/schema"
        assert result["schema"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.get_schema", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsUpdateSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.update_schema",
            {
                "edge_config_id": "edge_config_id_1",
                "definition": {"k": "v"},
                "dry_run": "v_dry_run",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/schema"
        assert kwargs["json"]["definition"] == {"k": "v"}
        assert kwargs["params"]["dryRun"] == "v_dry_run"
        assert result["schema"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.update_schema", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsDeleteSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.edge_configs.delete_schema",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/schema"
        assert result["deleted"] is True
        assert result["edge_config_id"] == "edge_config_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.delete_schema", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsListTokens:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, [{"id": "i1", "token": "secret-value"}]
        )
        result = self.adapter.execute(
            "vercel.edge_configs.list_tokens",
            {"edge_config_id": "edge_config_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/tokens"
        assert result["tokens"][0]["id"] == "i1"
        assert "token" not in result["tokens"][0]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.list_tokens", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsGetToken:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "i1", "token": "secret-value"}
        )
        result = self.adapter.execute(
            "vercel.edge_configs.get_token",
            {"edge_config_id": "edge_config_id_1", "token": "token_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/global-config/edge_config_id_1/token/token_1"
        )
        assert result["token"]["id"] == "i1"
        assert "token" not in result["token"]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.get_token", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsDeleteTokens:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.edge_configs.delete_tokens",
            {"edge_config_id": "edge_config_id_1", "ids": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/tokens"
        assert kwargs["json"]["ids"] == ["a1"]
        assert result["deleted"] is True
        assert result["edge_config_id"] == "edge_config_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.delete_tokens", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsListBackups:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"backups": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.edge_configs.list_backups",
            {"edge_config_id": "edge_config_id_1", "next": "v_next"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/global-config/edge_config_id_1/backups"
        assert kwargs["params"]["next"] == "v_next"
        assert result["backups"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.list_backups", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsGetBackup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.get_backup",
            {"edge_config_id": "edge_config_id_1", "backup_id": "backup_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/global-config/edge_config_id_1/backups/backup_id_1"
        )
        assert result["backup"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.get_backup", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestEdgeConfigsRestoreBackup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.edge_configs.restore_backup",
            {"edge_config_id": "edge_config_id_1", "backup_id": "backup_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/global-config/edge_config_id_1/backups/backup_id_1/restore"
        )
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.edge_configs.restore_backup", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsListConfigurations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.integrations.list_configurations",
            {"view": "account"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/integrations/configurations"
        assert kwargs["params"]["view"] == "account"
        assert result["configurations"][0]["id"] == "i1"

    def test_missing_view(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.list_configurations", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsGetConfiguration:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.integrations.get_configuration",
            {"configuration_id": "configuration_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/integrations/configuration/configuration_id_1"
        )
        assert result["configuration"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.get_configuration", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsDeleteConfiguration:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.integrations.delete_configuration",
            {"configuration_id": "configuration_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/integrations/configuration/configuration_id_1"
        )
        assert result["deleted"] is True
        assert result["configuration_id"] == "configuration_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.delete_configuration", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsListConfigurationProducts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"products": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.integrations.list_configuration_products",
            {"configuration_id": "configuration_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/integrations/configuration/configuration_id_1/products"
        )
        assert result["products"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.integrations.list_configuration_products", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsListBillingPlans:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"plans": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.integrations.list_billing_plans",
            {
                "integration": "integration_1",
                "product": "product_1",
                "configuration_id": "v_configuration_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/integrations/integration/integration_1/products/product_1/plans"
        )
        assert kwargs["params"]["integrationConfigurationId"] == "v_configuration_id"
        assert result["plans"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.list_billing_plans", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsListGitNamespaces:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.integrations.list_git_namespaces",
            {"provider": "github"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/integrations/git-namespaces"
        assert kwargs["params"]["provider"] == "github"
        assert result["namespaces"][0]["id"] == "i1"


class TestIntegrationsSearchRepos:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"repos": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.integrations.search_repos",
            {"query": "v_query"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/integrations/search-repo"
        assert kwargs["params"]["query"] == "v_query"
        assert result["repos"][0]["id"] == "i1"


class TestIntegrationsConnectResource:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.integrations.connect_resource",
            {
                "configuration_id": "configuration_id_1",
                "resource_id": "resource_id_1",
                "project_id": "v_project_id",
                "env_var_environments": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/integrations/installations/configuration_id_1/resources/resource_id_1/connections"
        )
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["envVarEnvironments"] == ["a1"]
        assert result["connected"] is True
        assert result["resource_id"] == "resource_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.connect_resource", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestIntegrationsCreateStore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"store": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.integrations.create_store",
            {
                "name": "v_name",
                "configuration_id": "v_configuration_id",
                "product": "v_product",
                "billing_plan_id": "v_billing_plan_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/storage/stores/integration/direct"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["integrationConfigurationId"] == "v_configuration_id"
        assert kwargs["json"]["integrationProductIdOrSlug"] == "v_product"
        assert kwargs["json"]["billingPlanId"] == "v_billing_plan_id"
        assert result["store"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.integrations.create_store", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsListIssuers:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"issuers": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.kms.list_issuers",
            {"limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/kms/issuers"
        assert kwargs["params"]["limit"] == 5
        assert result["issuers"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestKmsGetIssuer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.get_issuer",
            {"issuer_id": "issuer_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1"
        assert result["issuer"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.get_issuer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsCreateIssuer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.create_issuer",
            {"name": "v_name", "algorithm": "RS256"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/kms/issuers"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["algorithm"] == "RS256"
        assert result["issuer"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.create_issuer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsUpdateIssuer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.update_issuer",
            {"issuer_id": "issuer_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1"
        assert kwargs["json"]["name"] == "v_name"
        assert result["issuer"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.update_issuer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsDeleteIssuer:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.kms.delete_issuer",
            {"issuer_id": "issuer_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1"
        assert result["deleted"] is True
        assert result["issuer_id"] == "issuer_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.delete_issuer", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsCreateSigningKey:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.create_signing_key",
            {"issuer_id": "issuer_id_1", "activation": "automatic"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/keys"
        assert kwargs["json"]["activation"] == "automatic"
        assert result["signing_key"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.create_signing_key", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsActivateSigningKey:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.activate_signing_key",
            {
                "issuer_id": "issuer_id_1",
                "key_id": "key_id_1",
                "revoke_previous_after_hours": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/keys/key_id_1/activate"
        )
        assert kwargs["json"]["revokePreviousAfterHours"] == 5
        assert result["signing_key"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.activate_signing_key", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsRevokeSigningKey:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.revoke_signing_key",
            {"issuer_id": "issuer_id_1", "key_id": "key_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/keys/key_id_1/revoke"
        )
        assert result["issuer"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.revoke_signing_key", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsCreatePolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.create_policy",
            {
                "issuer_id": "issuer_id_1",
                "kind": "project-grant",
                "project_id": "v_project_id",
                "environments": ["a1"],
                "token_claims": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/policies"
        assert kwargs["json"]["kind"] == "project-grant"
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["environments"] == ["a1"]
        assert kwargs["json"]["tokenClaims"] == {"k": "v"}
        assert result["policy"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.create_policy", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsUpdatePolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.update_policy",
            {
                "issuer_id": "issuer_id_1",
                "kind": "project-grant",
                "policy_key": "policy_key_1",
                "environments": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/policies/project-grant/policy_key_1"
        )
        assert kwargs["json"]["environments"] == ["a1"]
        assert result["policy"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.update_policy", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsDeletePolicy:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.kms.delete_policy",
            {
                "issuer_id": "issuer_id_1",
                "kind": "project-grant",
                "policy_key": "policy_key_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/policies/project-grant/policy_key_1"
        )
        assert result["deleted"] is True
        assert result["policy_key"] == "policy_key_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.delete_policy", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestKmsSignMessage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.kms.sign_message",
            {"issuer_id": "issuer_id_1", "message": "v_message"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/kms/issuers/issuer_id_1/sign/message"
        assert kwargs["json"]["message"] == "v_message"
        assert result["signature"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.kms.sign_message", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsListGroups:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.microfrontends.list_groups",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/microfrontends/groups"
        assert result["groups"]["id"] == "i1"


class TestMicrofrontendsListGroupProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "projects": [
                    {
                        "id": "i1",
                        "name": "web",
                        "microfrontends": {"enabled": True, "groupIds": ["g1"]},
                        "protectionBypass": {"bypass-secret": {"scope": "x"}},
                        "env": [{"key": "K", "value": "secret", "decrypted": True}],
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "vercel.microfrontends.list_group_projects",
            {"group_id": "group_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/microfrontends/groups/group_id_1/projects"
        )
        project = result["projects"][0]
        assert project["id"] == "i1"
        assert project["microfrontends"]["enabled"] is True
        assert "protectionBypass" not in project
        assert "env" not in project
        assert "bypass-secret" not in str(result)

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.list_group_projects", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsGetDeploymentConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"config": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.microfrontends.get_deployment_config",
            {"deployment_id": "deployment_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/microfrontends/deployment_id_1/config"
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.microfrontends.get_deployment_config", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsGetProjectConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"config": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.microfrontends.get_project_config",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/microfrontends/projects/project_id_1/production-mfe-config"
        )
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.get_project_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsCreateGroup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"newMicrofrontendsGroup": {"id": "i1"}}
        )
        result = self.adapter.execute(
            "vercel.microfrontends.create_group",
            {
                "group_name": "v_group_name",
                "default_app": {"k": "v"},
                "other_applications": [{"k": "v"}],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/microfrontends/group"
        assert kwargs["json"]["groupName"] == "v_group_name"
        assert kwargs["json"]["defaultApp"] == {"k": "v"}
        assert kwargs["json"]["otherApplications"] == [{"k": "v"}]
        assert result["group"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.create_group", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsUpdateGroup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"updatedMicrofrontendsGroup": {"id": "i1"}}
        )
        result = self.adapter.execute(
            "vercel.microfrontends.update_group",
            {"team_id": "team_id_1", "group_id": "group_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url == "https://api.vercel.com/v1/teams/team_id_1/microfrontends/group_id_1"
        )
        assert kwargs["json"]["name"] == "v_name"
        assert result["group"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.update_group", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsDeleteGroup:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.microfrontends.delete_group",
            {"team_id": "team_id_1", "group_id": "group_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url == "https://api.vercel.com/v1/teams/team_id_1/microfrontends/group_id_1"
        )
        assert result["deleted"] is True
        assert result["group_id"] == "group_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.delete_group", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMicrofrontendsUpdateProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.microfrontends.update_project",
            {"project_id": "project_id_1", "group_id": "v_group_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/microfrontends"
        assert kwargs["json"]["microfrontendsGroupId"] == "v_group_id"
        assert result["updated"] is True
        assert result["project_id"] == "project_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.microfrontends.update_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNetworkingListNetworks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.networking.list_networks",
            {"include_hosted_zones": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/connect/networks"
        assert kwargs["params"]["includeHostedZones"] == "true"
        assert result["networks"][0]["id"] == "i1"


class TestNetworkingGetNetwork:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.get_network",
            {"network_id": "network_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/connect/networks/network_id_1"
        assert result["network"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.networking.get_network", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNetworkingCreateNetwork:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.create_network",
            {
                "name": "v_name",
                "cidr": "v_cidr",
                "region": "v_region",
                "aws_availability_zone_ids": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/connect/networks"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["cidr"] == "v_cidr"
        assert kwargs["json"]["region"] == "v_region"
        assert kwargs["json"]["awsAvailabilityZoneIds"] == ["a1"]
        assert result["network"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.networking.create_network", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNetworkingUpdateNetwork:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.update_network",
            {"network_id": "network_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/connect/networks/network_id_1"
        assert kwargs["json"]["name"] == "v_name"
        assert result["network"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.networking.update_network", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNetworkingDeleteNetwork:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.networking.delete_network",
            {"network_id": "network_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/connect/networks/network_id_1"
        assert result["deleted"] is True
        assert result["network_id"] == "network_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.networking.delete_network", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestNetworkingListPrivatelinkEndpoints:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, [{"id": "i1"}])
        result = self.adapter.execute(
            "vercel.networking.list_privatelink_endpoints",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/networking/privatelink/endpoints"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["endpoints"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.networking.list_privatelink_endpoints", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkingGetPrivatelinkEndpoint:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.get_privatelink_endpoint",
            {"endpoint_id": "endpoint_id_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/networking/privatelink/endpoints/endpoint_id_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["endpoint"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.networking.get_privatelink_endpoint", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkingCreatePrivatelinkEndpoint:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.create_privatelink_endpoint",
            {
                "project_id": "v_project_id",
                "name": "v_name",
                "vercel_region": "v_vercel_region",
                "aws_service_name": "v_aws_service_name",
                "enable_private_dns": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/networking/privatelink/endpoints"
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["vercelRegion"] == "v_vercel_region"
        assert kwargs["json"]["awsServiceName"] == "v_aws_service_name"
        assert kwargs["json"]["enablePrivateDns"] is True
        assert result["endpoint"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.networking.create_privatelink_endpoint", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkingUpdatePrivatelinkEndpoint:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.update_privatelink_endpoint",
            {
                "endpoint_id": "endpoint_id_1",
                "project_id": "v_project_id",
                "name": "v_name",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/networking/privatelink/endpoints/endpoint_id_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["name"] == "v_name"
        assert result["endpoint"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.networking.update_privatelink_endpoint", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkingDeletePrivatelinkEndpoint:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.networking.delete_privatelink_endpoint",
            {"endpoint_id": "endpoint_id_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/networking/privatelink/endpoints/endpoint_id_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["deleted"] is True
        assert result["endpoint_id"] == "endpoint_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.networking.delete_privatelink_endpoint", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestNetworkingUpdateStaticIps:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.networking.update_static_ips",
            {"project_id": "project_id_1", "builds": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/shared-connect-links"
        )
        assert kwargs["json"]["builds"] is True
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.networking.update_static_ips", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestObservabilityGetSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"metrics": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.observability.get_schema",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/observability/schema"
        assert result["metrics"][0]["id"] == "i1"


class TestObservabilityGetMetricSchema:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.observability.get_metric_schema",
            {"metric_id": "metric_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/observability/schema/metric_id_1"
        assert result["metric"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.observability.get_metric_schema", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestObservabilityQuery:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.observability.query",
            {"metric": "v_metric", "scope": {"k": "v"}, "aggregation": "v_aggregation"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v2/observability/query"
        assert kwargs["json"]["metric"] == "v_metric"
        assert kwargs["json"]["scope"] == {"k": "v"}
        assert kwargs["json"]["aggregation"] == "v_aggregation"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.observability.query", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestObservabilityListDisabledProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"disabledProjects": [{"id": "i1"}]}
        )
        result = self.adapter.execute(
            "vercel.observability.list_disabled_projects",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/observability/manage/configuration/projects"
        )
        assert result["disabled_projects"][0]["id"] == "i1"


class TestObservabilitySetProjectDisabled:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.observability.set_project_disabled",
            {"project_id": "project_id_1", "disabled": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert (
            url
            == "https://api.vercel.com/v1/observability/manage/configuration/projects/project_id_1"
        )
        assert kwargs["json"]["disabled"] is True
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.observability.set_project_disabled", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"organizations": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.organizations.list",
            {},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/organizations"
        assert result["organizations"][0]["id"] == "i1"


class TestOrganizationsGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.organizations.get",
            {"organization_id": "organization_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/organizations/organization_id_1"
        assert result["organization"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsCreate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.organizations.create",
            {"slug": "v_slug", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/organizations"
        assert kwargs["json"]["slug"] == "v_slug"
        assert kwargs["json"]["name"] == "v_name"
        assert result["organization"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.create", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsUpdate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.organizations.update",
            {"organization_id": "organization_id_1", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/organizations/organization_id_1"
        assert kwargs["json"]["name"] == "v_name"
        assert result["organization"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.update", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsListTeams:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"teams": [{"id": "i1"}], "cursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.organizations.list_teams",
            {"organization_id": "organization_id_1", "cursor": "v_cursor"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/organizations/organization_id_1/teams"
        assert kwargs["params"]["cursor"] == "v_cursor"
        assert result["teams"][0]["id"] == "i1"
        assert result["cursor"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.list_teams", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsAddTeam:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.organizations.add_team",
            {
                "organization_id": "organization_id_1",
                "mode": "create",
                "team_id": "v_team_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/organizations/organization_id_1/teams"
        assert kwargs["json"]["mode"] == "create"
        assert kwargs["json"]["teamId"] == "v_team_id"
        assert result["team"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.add_team", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestOrganizationsRemoveTeam:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.organizations.remove_team",
            {"organization_id": "organization_id_1", "team_id": "team_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/organizations/organization_id_1/teams/team_id_1"
        )
        assert result["removed"] is True
        assert result["team_id"] == "team_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.organizations.remove_team", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.list",
            {"project_id": "project_id_1", "version_id": "v_version_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes"
        assert kwargs["params"]["versionId"] == "v_version_id"
        assert result["routes"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesStage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.stage",
            {"project_id": "project_id_1", "routes": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes"
        assert kwargs["json"]["routes"] == [{"k": "v"}]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.stage", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesAdd:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.add",
            {"project_id": "project_id_1", "route": {"k": "v"}, "position": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes"
        assert kwargs["json"]["route"] == {"k": "v"}
        assert kwargs["json"]["position"] == {"k": "v"}
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.add", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesEdit:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.edit",
            {
                "project_id": "project_id_1",
                "route_id": "route_id_1",
                "route": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url == "https://api.vercel.com/v1/projects/project_id_1/routes/route_id_1"
        )
        assert kwargs["json"]["route"] == {"k": "v"}
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.edit", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.delete",
            {"project_id": "project_id_1", "route_ids": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes"
        assert kwargs["json"]["routeIds"] == ["a1"]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesGenerate:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.routes.generate",
            {
                "project_id": "project_id_1",
                "prompt": "v_prompt",
                "current_route": {"k": "v"},
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes/generate"
        assert kwargs["json"]["prompt"] == "v_prompt"
        assert kwargs["json"]["currentRoute"] == {"k": "v"}
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.generate", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesListVersions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"versions": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.routes.list_versions",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes/versions"
        assert result["versions"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.list_versions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRoutesUpdateVersion:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"version": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.routes.update_version",
            {
                "project_id": "project_id_1",
                "version_id": "v_version_id",
                "action": "promote",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/routes/versions"
        assert kwargs["json"]["id"] == "v_version_id"
        assert kwargs["json"]["action"] == "promote"
        assert result["version"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.routes.update_version", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestProjectsDeleteAvatar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.projects.delete_avatar",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/avatar"
        assert result["deleted"] is True
        assert result["project_id"] == "project_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.delete_avatar", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestProjectsGetTrace:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"trace": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.projects.get_trace",
            {"project_id": "v_project_id", "request_id": "v_request_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/projects/traces"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["requestId"] == "v_request_id"
        assert result["trace"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.projects.get_trace", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestTeamsUpdateDsyncRoles:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.teams.update_dsync_roles",
            {"team_id": "team_id_1", "roles": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/teams/team_id_1/dsync-roles"
        assert kwargs["json"]["roles"] == {"k": "v"}
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.teams.update_dsync_roles", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.get",
            {"project_id": "project_id_1", "state": "ACTIVE"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/projects/project_id_1/rolling-release"
        assert kwargs["params"]["state"] == "ACTIVE"
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseGetBillingStatus:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.rolling_release.get_billing_status",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/billing"
        )
        assert result["billing"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.get_billing_status", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseGetConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.get_config",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/config"
        )
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.get_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseUpdateConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.update_config",
            {"project_id": "project_id_1", "config": {"k": "v"}},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/config"
        )
        assert kwargs["json"] == {"k": "v"}
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.update_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseDeleteConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.delete_config",
            {"project_id": "project_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/config"
        )
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.delete_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseStart:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.start",
            {
                "project_id": "project_id_1",
                "canary_deployment_id": "v_canary_deployment_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/start"
        )
        assert kwargs["json"]["canaryDeploymentId"] == "v_canary_deployment_id"
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.start", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseApproveStage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.approve_stage",
            {
                "project_id": "project_id_1",
                "next_stage_index": 5,
                "canary_deployment_id": "v_canary_deployment_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/approve-stage"
        )
        assert kwargs["json"]["nextStageIndex"] == 5
        assert kwargs["json"]["canaryDeploymentId"] == "v_canary_deployment_id"
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.approve_stage", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestRollingReleaseComplete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"rollingRelease": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.rolling_release.complete",
            {
                "project_id": "project_id_1",
                "canary_deployment_id": "v_canary_deployment_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/projects/project_id_1/rolling-release/complete"
        )
        assert kwargs["json"]["canaryDeploymentId"] == "v_canary_deployment_id"
        assert result["rolling_release"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.rolling_release.complete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGetActiveConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.get_active_config",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/config"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.get_active_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGetConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.get_config",
            {"project_id": "v_project_id", "config_version": "config_version_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/security/firewall/config/config_version_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.get_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallPutConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.put_config",
            {
                "project_id": "v_project_id",
                "firewall_enabled": True,
                "rules": [{"k": "v"}],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PUT"
        assert url == "https://api.vercel.com/v1/security/firewall/config"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["firewallEnabled"] is True
        assert kwargs["json"]["rules"] == [{"k": "v"}]
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.put_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallUpdateConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.update_config",
            {"project_id": "v_project_id", "action": "v_action", "id": "v_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/security/firewall/config"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["action"] == "v_action"
        assert kwargs["json"]["id"] == "v_id"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.update_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallDeleteConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.firewall.delete_config",
            {"project_id": "v_project_id", "config_version": "config_version_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url == "https://api.vercel.com/v1/security/firewall/config/config_version_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["deleted"] is True
        assert result["config_version"] == "config_version_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.delete_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallActivateConfig:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.activate_config",
            {"project_id": "v_project_id", "config_version": "config_version_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/security/firewall/config/config_version_1/activate"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["config"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.activate_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGenerateRule:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.generate_rule",
            {"project_id": "v_project_id", "prompt": "v_prompt"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/security/firewall/config/generate-rule"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["prompt"] == "v_prompt"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.generate_rule", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallUpdateAttackMode:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.update_attack_mode",
            {
                "project_id": "v_project_id",
                "attack_mode_enabled": True,
                "attack_mode_active_until": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/security/attack-mode"
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["attackModeEnabled"] is True
        assert kwargs["json"]["attackModeActiveUntil"] == 5
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.update_attack_mode", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGetAttackStatus:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"anomalies": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.firewall.get_attack_status",
            {"project_id": "v_project_id", "since": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/attack-status"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["since"] == 5
        assert result["anomalies"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.get_attack_status", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallListBypasses:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"result": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.firewall.list_bypasses",
            {"project_id": "v_project_id", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["limit"] == 5
        assert result["bypasses"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.list_bypasses", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallAddBypass:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.add_bypass",
            {"project_id": "v_project_id", "source_ip": "v_source_ip"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["sourceIp"] == "v_source_ip"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.add_bypass", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallRemoveBypass:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.firewall.remove_bypass",
            {"project_id": "v_project_id", "source_ip": "v_source_ip"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["sourceIp"] == "v_source_ip"
        assert result["removed"] is True
        assert result["project_id"] == "v_project_id"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.remove_bypass", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGetConditionalBypass:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.get_conditional_bypass",
            {"project_id": "v_project_id", "domain": "v_domain"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass/rules"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["domain"] == "v_domain"
        assert result["bypass"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.get_conditional_bypass", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallCreateConditionalBypass:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.create_conditional_bypass",
            {
                "project_id": "v_project_id",
                "domain": "v_domain",
                "condition_group": [{"k": "v"}],
                "note": "v_note",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass/rules"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["domain"] == "v_domain"
        assert kwargs["json"]["conditionGroup"] == [{"k": "v"}]
        assert kwargs["json"]["note"] == "v_note"
        assert result["bypass"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.create_conditional_bypass", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallDeleteConditionalBypass:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.firewall.delete_conditional_bypass",
            {"project_id": "v_project_id", "domain": "v_domain"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/security/firewall/bypass/rules"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["domain"] == "v_domain"
        assert result["deleted"] is True
        assert result["domain"] == "v_domain"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.delete_conditional_bypass", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallListEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"actions": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.firewall.list_events",
            {"project_id": "v_project_id", "sort": "startTime:desc"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/events"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["sort"] == "startTime:desc"
        assert result["actions"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.list_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFirewallGetEventsSummary:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.firewall.get_events_summary",
            {"project_id": "v_project_id", "start_timestamp": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/security/firewall/events/summary"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["startTimestamp"] == 5
        assert result["summary"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.firewall.get_events_summary", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsAggregatePageviews:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.aggregate_pageviews",
            {
                "project_id": "v_project_id",
                "by": ["a1"],
                "since": "v_since",
                "until": "v_until",
                "limit": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/query/web-analytics/visits/aggregate"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["by"] == ["a1"]
        assert kwargs["params"]["since"] == "v_since"
        assert kwargs["params"]["until"] == "v_until"
        assert kwargs["params"]["limit"] == 5
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.aggregate_pageviews", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsAggregateEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.aggregate_events",
            {
                "project_id": "v_project_id",
                "by": ["a1"],
                "since": "v_since",
                "until": "v_until",
                "limit": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/query/web-analytics/events/aggregate"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["by"] == ["a1"]
        assert kwargs["params"]["since"] == "v_since"
        assert kwargs["params"]["until"] == "v_until"
        assert kwargs["params"]["limit"] == 5
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.aggregate_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsCountPageviews:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.count_pageviews",
            {"project_id": "v_project_id", "since": "v_since"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/query/web-analytics/visits/count"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["since"] == "v_since"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.count_pageviews", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsCountEvents:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.count_events",
            {"project_id": "v_project_id", "since": "v_since"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/query/web-analytics/events/count"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["since"] == "v_since"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.count_events", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsToggleWebAnalytics:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.toggle_web_analytics",
            {"project_id": "v_project_id", "value": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/web/insights/toggle"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["value"] is True
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.toggle_web_analytics", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAnalyticsToggleSpeedInsights:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.analytics.toggle_speed_insights",
            {"project_id": "v_project_id", "value": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/speed-insights/toggle"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["value"] is True
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.analytics.toggle_speed_insights", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestStorageGetStore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"store": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.storage.get_store",
            {"store_id": "store_id_1", "skip_metadata": True},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/storage/stores/store_id_1"
        assert kwargs["params"]["skip-metadata"] == "true"
        assert result["store"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.storage.get_store", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestStorageCreateBlobStore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"store": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.storage.create_blob_store",
            {"name": "v_name", "region": "arn1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/storage/stores/blob"
        assert kwargs["json"]["name"] == "v_name"
        assert kwargs["json"]["region"] == "arn1"
        assert result["store"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.storage.create_blob_store", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestStorageDeleteBlobStore:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.storage.delete_blob_store",
            {"store_id": "store_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/storage/stores/blob/store_id_1"
        assert result["deleted"] is True
        assert result["store_id"] == "store_id_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.storage.delete_blob_store", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListInvocations:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"invocations": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.ci.list_invocations",
            {"provider": "github"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/vercel-ci/invocations"
        assert kwargs["params"]["provider"] == "github"
        assert result["invocations"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestCiListBranches:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"branches": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.list_branches",
            {"query": "v_query"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/vercel-ci/branches"
        assert kwargs["params"]["query"] == "v_query"
        assert result["branches"][0]["id"] == "i1"


class TestCiListAttempts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"attempts": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.list_attempts",
            {"invocation_id": "invocation_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts"
        )
        assert result["attempts"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_attempts", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetTree:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.get_tree",
            {"invocation_id": "invocation_id_1", "attempt": "v_attempt"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/tree"
        )
        assert kwargs["params"]["attempt"] == "v_attempt"
        assert result["tree"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_tree", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetAttempt:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.get_attempt",
            {"invocation_id": "invocation_id_1", "attempt": "attempt_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1"
        )
        assert result["invocation"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_attempt", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiRetryAttempt:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.retry_attempt",
            {"invocation_id": "invocation_id_1", "attempt": "attempt_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/retry"
        )
        assert result["retry"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.retry_attempt", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetAttemptLogs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"lines": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.get_attempt_logs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "level": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/logs"
        )
        assert kwargs["params"]["level"] == ["a1"]
        assert result["lines"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_attempt_logs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetTaskLogs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.get_task_logs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "task": ["a1"],
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/task-logs"
        )
        assert kwargs["params"]["task"] == ["a1"]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_task_logs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiSearchLogs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.search_logs",
            {"invocations": ["a1"], "search": "v_search", "level": ["a1"]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vercel-ci/log-search"
        assert kwargs["params"]["invocation"] == ["a1"]
        assert kwargs["params"]["search"] == "v_search"
        assert kwargs["params"]["level"] == ["a1"]
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.search_logs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListJobDefinitions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"jobDefinitions": [{"id": "i1"}]}
        )
        result = self.adapter.execute(
            "vercel.ci.list_job_definitions",
            {"invocation_id": "invocation_id_1", "attempt": "attempt_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions"
        )
        assert result["job_definitions"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_job_definitions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetJobDefinition:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"jobDefinition": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.ci.get_job_definition",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1"
        )
        assert result["job_definition"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_job_definition", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListJobRuns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"jobRuns": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.list_job_runs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs"
        )
        assert result["job_runs"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_job_runs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetJobRun:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"jobRun": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.ci.get_job_run",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
                "run_attempt": "run_attempt_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs/run_attempt_1"
        )
        assert result["job_run"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_job_run", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetJobRunLogs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"lines": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.get_job_run_logs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
                "run_attempt": "run_attempt_1",
                "since": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs/run_attempt_1/logs"
        )
        assert kwargs["params"]["since"] == 5
        assert result["lines"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_job_run_logs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListTaskDefinitions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"taskDefinitions": [{"id": "i1"}]}
        )
        result = self.adapter.execute(
            "vercel.ci.list_task_definitions",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
                "run_attempt": "run_attempt_1",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs/run_attempt_1/task-definitions"
        )
        assert result["task_definitions"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_task_definitions", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListTaskRuns:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"taskRuns": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.list_task_runs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
                "run_attempt": "run_attempt_1",
                "task_run_attempt": "v_task_run_attempt",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs/run_attempt_1/task-runs"
        )
        assert kwargs["params"]["taskRunAttempt"] == "v_task_run_attempt"
        assert result["task_runs"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_task_runs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetTaskRunLogs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"lines": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.ci.get_task_run_logs",
            {
                "invocation_id": "invocation_id_1",
                "attempt": "attempt_1",
                "job_definition_id": "job_definition_id_1",
                "run_attempt": "run_attempt_1",
                "task_definition_id": "task_definition_id_1",
                "task_run_attempt": "task_run_attempt_1",
                "since": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/invocations/invocation_id_1/attempts/attempt_1/job-definitions/job_definition_id_1/runs/run_attempt_1/task-definitions/task_definition_id_1/runs/task_run_attempt_1/logs"
        )
        assert kwargs["params"]["since"] == 5
        assert result["lines"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_task_run_logs", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetRepositorySettings:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.get_repository_settings",
            {
                "provider": "bitbucket",
                "organization_id": "v_organization_id",
                "repository": "v_repository",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vercel-ci/repository-settings"
        assert kwargs["params"]["provider"] == "bitbucket"
        assert kwargs["params"]["organizationId"] == "v_organization_id"
        assert kwargs["params"]["repository"] == "v_repository"
        assert result["settings"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_repository_settings", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiUpdateRepositorySettings:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.update_repository_settings",
            {
                "provider": "bitbucket",
                "organization_id": "v_organization_id",
                "repository": "v_repository",
                "ci_enabled": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "PATCH"
        assert url == "https://api.vercel.com/v1/vercel-ci/repository-settings"
        assert kwargs["params"]["provider"] == "bitbucket"
        assert kwargs["params"]["organizationId"] == "v_organization_id"
        assert kwargs["params"]["repository"] == "v_repository"
        assert kwargs["json"]["ciEnabled"] is True
        assert result["settings"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.update_repository_settings", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiCreateTaskAnalysis:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.create_task_analysis",
            {"owner": "v_owner", "repo": "v_repo"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/vercel-ci/task-analyses"
        assert kwargs["json"]["owner"] == "v_owner"
        assert kwargs["json"]["repo"] == "v_repo"
        assert result["analysis"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.create_task_analysis", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiGetTaskAnalysis:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.get_task_analysis",
            {"analysis_id": "analysis_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vercel-ci/task-analyses/analysis_id_1"
        assert result["analysis"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.get_task_analysis", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiListTaskAnalysisTasks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"tasks": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.ci.list_task_analysis_tasks",
            {"analysis_id": "analysis_id_1", "cursor": "v_cursor"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/task-analyses/analysis_id_1/tasks"
        )
        assert kwargs["params"]["cursor"] == "v_cursor"
        assert result["tasks"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.list_task_analysis_tasks", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCiCreateTaskPullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.ci.create_task_pull_request",
            {"analysis_id": "analysis_id_1", "tasks": [{"k": "v"}]},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v1/vercel-ci/task-analyses/analysis_id_1/pull-request"
        )
        assert kwargs["json"]["tasks"] == [{"k": "v"}]
        assert result["pull_request"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.ci.create_task_pull_request", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesList:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"sandboxes": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.list",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes"
        assert kwargs["params"]["project"] == "v_project_id"
        assert result["sandboxes"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestSandboxesGet:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        route = {"port": 3000, "subdomain": "sb-1", "url": "https://sb-1.vercel.run"}
        mock_request.return_value = MockResponse(
            200, {"sandbox": {"name": "name_1", "status": "running"}, "routes": [route]}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.get",
            {"name": "name_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/name_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert "resume" not in kwargs["params"]
        assert result["sandbox"]["status"] == "running"
        assert result["routes"] == [route]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.get", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesDelete:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"sandbox": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.delete",
            {"name": "name_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v2/sandboxes/name_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["sandbox"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.delete", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesListSessions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"sessions": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.list_sessions",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/sessions"
        assert kwargs["params"]["project"] == "v_project_id"
        assert result["sessions"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestSandboxesGetSession:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"session": {"id": "i1", "status": "running"}, "routes": []}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.get_session",
            {"session_id": "session_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1"
        assert result["session"]["id"] == "i1"
        assert result["routes"] == []

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.get_session", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesStopSession:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "i1"})
        result = self.adapter.execute(
            "vercel.sandboxes.stop_session",
            {"session_id": "session_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1/stop"
        assert result["result"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.stop_session", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesExtendSessionTimeout:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"session": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.extend_session_timeout",
            {"session_id": "session_id_1", "duration_ms": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1/extend-timeout"
        )
        assert kwargs["json"]["duration"] == 5
        assert result["session"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.extend_session_timeout", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesListCommands:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"commands": [{"id": "i1"}]})
        result = self.adapter.execute(
            "vercel.sandboxes.list_commands",
            {"session_id": "session_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1/cmd"
        assert result["commands"][0]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.list_commands", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesGetCommand:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"command": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.get_command",
            {"session_id": "session_id_1", "command_id": "command_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1/cmd/command_id_1"
        )
        assert result["command"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.get_command", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesKillCommand:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"command": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.kill_command",
            {"session_id": "session_id_1", "command_id": "command_id_1", "signal": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url
            == "https://api.vercel.com/v2/sandboxes/sessions/session_id_1/cmd/command_id_1/kill"
        )
        assert kwargs["json"]["signal"] == 5
        assert result["command"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.kill_command", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesListSnapshots:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"snapshots": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.list_snapshots",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/snapshots"
        assert kwargs["params"]["project"] == "v_project_id"
        assert result["snapshots"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestSandboxesGetSnapshot:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"snapshot": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.get_snapshot",
            {"snapshot_id": "snapshot_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/snapshots/snapshot_id_1"
        assert result["snapshot"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.get_snapshot", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesDeleteSnapshot:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"snapshot": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.delete_snapshot",
            {"snapshot_id": "snapshot_id_1"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v2/sandboxes/snapshots/snapshot_id_1"
        assert result["snapshot"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.delete_snapshot", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesListDrives:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"drives": [{"id": "i1"}], "pagination": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.sandboxes.list_drives",
            {"project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/drives"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["drives"][0]["id"] == "i1"
        assert result["pagination"] == {"next": 2}


class TestSandboxesGetDrive:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"drive": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.get_drive",
            {"drive": "drive_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v2/sandboxes/drives/drive_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["drive"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.get_drive", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSandboxesDeleteDrive:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"drive": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.sandboxes.delete_drive",
            {"drive": "drive_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v2/sandboxes/drives/drive_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["drive"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.sandboxes.delete_drive", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryListRepositories:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"repositories": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.container_registry.list_repositories",
            {"project_id": "v_project_id", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vcr/repository"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["limit"] == 5
        assert result["repositories"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.list_repositories", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryGetRepository:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"repository": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.container_registry.get_repository",
            {"repository": "repository_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vcr/repository/repository_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["repository"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.get_repository", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryCreateRepository:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"repository": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.container_registry.create_repository",
            {"project_id": "v_project_id", "name": "v_name"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert url == "https://api.vercel.com/v1/vcr/repository"
        assert kwargs["json"]["projectId"] == "v_project_id"
        assert kwargs["json"]["name"] == "v_name"
        assert result["repository"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.create_repository", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryDeleteRepository:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.container_registry.delete_repository",
            {"repository": "repository_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert url == "https://api.vercel.com/v1/vcr/repository/repository_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["deleted"] is True
        assert result["repository"] == "repository_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.delete_repository", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryListImages:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"images": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.container_registry.list_images",
            {
                "repository": "repository_1",
                "project_id": "v_project_id",
                "untagged": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vcr/repository/repository_1/images"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["untagged"] == "true"
        assert result["images"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.list_images", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryGetImage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"image": {"id": "i1", "layers": "secret-value"}}
        )
        result = self.adapter.execute(
            "vercel.container_registry.get_image",
            {
                "repository": "repository_1",
                "image": "image_1",
                "project_id": "v_project_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url
            == "https://api.vercel.com/v1/vcr/repository/repository_1/images/image_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["image"]["id"] == "i1"
        assert "layers" not in result["image"]

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.get_image", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryDeleteImage:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.container_registry.delete_image",
            {
                "repository": "repository_1",
                "image": "image_1",
                "project_id": "v_project_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/vcr/repository/repository_1/images/image_1"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["deleted"] is True
        assert result["image"] == "image_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.delete_image", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryListTags:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"tags": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.container_registry.list_tags",
            {
                "repository": "repository_1",
                "project_id": "v_project_id",
                "sort_by": "updatedAt",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vcr/repository/repository_1/tags"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["sortBy"] == "updatedAt"
        assert result["tags"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.list_tags", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryGetTag:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"tag": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.container_registry.get_tag",
            {
                "repository": "repository_1",
                "tag": "tag_1",
                "project_id": "v_project_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert url == "https://api.vercel.com/v1/vcr/repository/repository_1/tags/tag_1"
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["tag"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.get_tag", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryListPermissions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"permissions": [{"id": "i1"}], "nextCursor": {"next": 2}}
        )
        result = self.adapter.execute(
            "vercel.container_registry.list_permissions",
            {"repository": "repository_1", "project_id": "v_project_id", "limit": 5},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "GET"
        assert (
            url == "https://api.vercel.com/v1/vcr/repository/repository_1/permissions"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["params"]["limit"] == 5
        assert result["permissions"][0]["id"] == "i1"
        assert result["next_cursor"] == {"next": 2}

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.list_permissions", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryAddPermission:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(200, {"permission": {"id": "i1"}})
        result = self.adapter.execute(
            "vercel.container_registry.add_permission",
            {
                "repository": "repository_1",
                "project_id": "v_project_id",
                "team_id": "v_team_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "POST"
        assert (
            url == "https://api.vercel.com/v1/vcr/repository/repository_1/permissions"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["teamId"] == "v_team_id"
        assert result["permission"]["id"] == "i1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("vercel.container_registry.add_permission", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryPermissionTeam:
    def setup_method(self):
        self.adapter = _make_adapter()

    @pytest.mark.parametrize(
        "cap",
        [
            "vercel.container_registry.add_permission",
            "vercel.container_registry.remove_permission",
        ],
    )
    @patch("adapter.requests.Session.request")
    def test_requires_team(self, mock_request, cap):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                cap, {"repository": "web", "project_id": "prj_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "team_id or team_slug" in str(exc.value)
        mock_request.assert_not_called()


class TestContainerRegistryRemovePermission:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.container_registry.remove_permission",
            {
                "repository": "repository_1",
                "project_id": "v_project_id",
                "team_id": "v_team_id",
            },
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url == "https://api.vercel.com/v1/vcr/repository/repository_1/permissions"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert kwargs["json"]["teamId"] == "v_team_id"
        assert result["removed"] is True
        assert result["repository"] == "repository_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.remove_permission", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestContainerRegistryClearPermissions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_request_and_shape(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "vercel.container_registry.clear_permissions",
            {"repository": "repository_1", "project_id": "v_project_id"},
            CREDS,
        )
        method, url, kwargs = _call(mock_request)
        assert method == "DELETE"
        assert (
            url
            == "https://api.vercel.com/v1/vcr/repository/repository_1/permissions/all"
        )
        assert kwargs["params"]["projectId"] == "v_project_id"
        assert result["cleared"] is True
        assert result["repository"] == "repository_1"

    def test_missing_required(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "vercel.container_registry.clear_permissions", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_every_capability_has_handler(self):
        from capabilities import CAPABILITIES

        adapter = _make_adapter()
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cap["capability_id"]

    def test_every_scoped_capability_is_in_a_scope_option(self):
        from capabilities import CAPABILITIES

        listed = {
            cid
            for cap in CAPABILITIES
            for so in cap.get("scope_options", [])
            for cid in so["capabilities"]
        }
        for cap in CAPABILITIES:
            if cap["required_scopes"]:
                assert cap["capability_id"] in listed, cap["capability_id"]
