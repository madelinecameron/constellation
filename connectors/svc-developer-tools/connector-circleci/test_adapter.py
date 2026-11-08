"""Tests for the CircleCI adapter. Uses unittest.mock to mock requests."""

import pytest
from unittest.mock import patch

from adapter import CircleCIAdapter
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)


CREDS = {"personal_api_token": "test-token"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data if json_data is not None else {}
        self.text = text
        self.headers = headers or {}
        self.content = b"x" if json_data is not None else b""

    def json(self):
        return self._json


def _make_adapter() -> CircleCIAdapter:
    a = CircleCIAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# ------------------------------------------------------------ Identity --


class TestGetMe:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_user_and_sends_circle_token_header(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "u1", "login": "alice", "name": "Alice"}
        )
        result = self.adapter.execute("circleci.get_me", {}, CREDS)
        assert result["user"] == {"id": "u1", "login": "alice", "name": "Alice"}

        _, kwargs = mock_request.call_args
        # CircleCI uses Circle-Token, NOT Authorization
        assert kwargs["headers"]["Circle-Token"] == "test-token"
        assert "Authorization" not in kwargs["headers"]


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_calls_me_once(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "u1", "login": "alice"})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "circleci.get_me"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://circleci.com/api/v2/me"

    @patch("adapter.requests.Session.request")
    def test_verify_401_has_no_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"message": "Unauthorized"})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "circleci.get_me")
        assert not cap.get("destructive")


class TestListFollowedProjects:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_orgs_with_slug(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            [
                {
                    "id": "org-1",
                    "vcs-type": "github",
                    "name": "acme",
                    "slug": "gh/acme",
                    "avatar_url": "https://...",
                }
            ],
        )
        result = self.adapter.execute("circleci.list_followed_projects", {}, CREDS)
        assert result["projects"][0]["slug"] == "gh/acme"
        assert result["projects"][0]["vcs_type"] == "github"


class TestGetProject:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_project(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "p1", "slug": "gh/acme/api", "name": "api"}
        )
        result = self.adapter.execute(
            "circleci.get_project", {"project_slug": "gh/acme/api"}, CREDS
        )
        assert result["project"]["slug"] == "gh/acme/api"

    def test_missing_project_slug(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------ Pipelines --


class TestListPipelines:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_items_and_translates_page_token(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "pl-1",
                        "number": 42,
                        "state": "created",
                        "created_at": "2026-05-01T00:00:00Z",
                        "trigger": {"type": "webhook"},
                        "vcs": {"branch": "main"},
                    }
                ],
                "next_page_token": "tok-2",
            },
        )
        result = self.adapter.execute(
            "circleci.list_pipelines",
            {"project_slug": "gh/acme/api", "branch": "main", "page_token": "tok-1"},
            CREDS,
        )
        assert result["items"][0]["number"] == 42
        assert result["next_page_token"] == "tok-2"

        _, kwargs = mock_request.call_args
        # Hyphenated query key per CircleCI convention
        assert kwargs["params"]["page-token"] == "tok-1"
        assert kwargs["params"]["branch"] == "main"

    def test_missing_project_slug(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.list_pipelines", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetPipeline:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_by_pipeline_id(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "pl-1", "state": "created"}
        )
        result = self.adapter.execute(
            "circleci.get_pipeline", {"pipeline_id": "pl-1"}, CREDS
        )
        assert result["pipeline"]["id"] == "pl-1"

    @patch("adapter.requests.Session.request")
    def test_by_project_and_number(self, mock_request):
        mock_request.return_value = MockResponse(200, {"number": 7})
        self.adapter.execute(
            "circleci.get_pipeline",
            {"project_slug": "gh/acme/api", "pipeline_number": 7},
            CREDS,
        )
        args, _ = mock_request.call_args
        # path includes the project + number
        assert "/project/gh/acme/api/pipeline/7" in args[1]

    def test_neither_provided(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_pipeline", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListPipelineWorkflows:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_workflows(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "wf-1",
                        "name": "build",
                        "status": "running",
                        "created_at": "2026-05-01",
                        "stopped_at": None,
                        "errors": [],
                    }
                ],
                "next_page_token": None,
            },
        )
        result = self.adapter.execute(
            "circleci.list_pipeline_workflows", {"pipeline_id": "pl-1"}, CREDS
        )
        assert result["items"][0]["status"] == "running"


# ------------------------------------------------------------- Workflows --


class TestGetWorkflow:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_workflow(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "wf-1", "status": "success", "pipeline_id": "pl-1"}
        )
        result = self.adapter.execute(
            "circleci.get_workflow", {"workflow_id": "wf-1"}, CREDS
        )
        assert result["workflow"]["pipeline_id"] == "pl-1"


class TestListWorkflowJobs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_jobs_with_approval_request_id(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "j1",
                        "job_number": 100,
                        "name": "deploy",
                        "status": "on_hold",
                        "type": "approval",
                        "dependencies": [],
                        "approval_request_id": "ar-1",
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "circleci.list_workflow_jobs", {"workflow_id": "wf-1"}, CREDS
        )
        assert result["items"][0]["approval_request_id"] == "ar-1"


# ----------------------------------------------------------------- Jobs --


class TestGetJob:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_job(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"number": 100, "name": "test", "status": "failed"}
        )
        result = self.adapter.execute(
            "circleci.get_job",
            {"project_slug": "gh/acme/api", "job_number": 100},
            CREDS,
        )
        assert result["job"]["status"] == "failed"


class TestListJobArtifacts:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_artifacts(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"items": [{"path": "out.txt", "url": "https://...", "node_index": 0}]},
        )
        result = self.adapter.execute(
            "circleci.list_job_artifacts",
            {"project_slug": "gh/acme/api", "job_number": 100},
            CREDS,
        )
        assert result["items"][0]["path"] == "out.txt"


class TestGetJobTests:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_tests(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "name": "test_ok",
                        "classname": "Foo",
                        "file": "test_foo.py",
                        "result": "success",
                        "message": "",
                        "run_time": 0.1,
                    }
                ]
            },
        )
        result = self.adapter.execute(
            "circleci.get_job_tests",
            {"project_slug": "gh/acme/api", "job_number": 100},
            CREDS,
        )
        assert result["items"][0]["result"] == "success"


# ------------------------------------------------------ Triggers / writes --


class TestTriggerPipeline:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_triggers_with_branch(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "id": "pl-2",
                "state": "created",
                "number": 43,
                "created_at": "2026-05-02",
            },
        )
        result = self.adapter.execute(
            "circleci.trigger_pipeline",
            {
                "project_slug": "gh/acme/api",
                "branch": "main",
                "parameters": {"deploy": True},
            },
            CREDS,
        )
        assert result["number"] == 43
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"branch": "main", "parameters": {"deploy": True}}

    def test_branch_and_tag_mutually_exclusive(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "circleci.trigger_pipeline",
                {"project_slug": "gh/acme/api", "branch": "main", "tag": "v1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCancelWorkflow:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cancels_with_confirm_true(self, mock_request):
        mock_request.return_value = MockResponse(202, {"message": "cancelled"})
        result = self.adapter.execute(
            "circleci.cancel_workflow",
            {"workflow_id": "wf-1"},
            CREDS,
        )
        assert result["message"] == "cancelled"
        assert result["workflow_id"] == "wf-1"


class TestRerunWorkflow:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_reruns_from_failed(self, mock_request):
        mock_request.return_value = MockResponse(202, {"workflow_id": "wf-2"})
        result = self.adapter.execute(
            "circleci.rerun_workflow",
            {"workflow_id": "wf-1", "from_failed": True},
            CREDS,
        )
        assert result["workflow_id"] == "wf-2"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["from_failed"] is True


class TestApproveJob:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_approves(self, mock_request):
        mock_request.return_value = MockResponse(202, {"message": "approved"})
        result = self.adapter.execute(
            "circleci.approve_job",
            {"workflow_id": "wf-1", "approval_request_id": "ar-1"},
            CREDS,
        )
        assert result["message"] == "approved"


class TestCancelJob:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_cancels_with_confirm(self, mock_request):
        mock_request.return_value = MockResponse(202, {"message": "cancelled"})
        result = self.adapter.execute(
            "circleci.cancel_job",
            {
                "project_slug": "gh/acme/api",
                "job_number": 100,
            },
            CREDS,
        )
        assert result["message"] == "cancelled"


# ---------------------------------------------- Env vars (scrub.drop) ----


class TestListProjectEnvVars:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_drops_value_field(self, mock_request):
        # CircleCI masks values to last four chars, but the tail can still
        # confirm a guess. Adapter scrubs them entirely.
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {"name": "AWS_SECRET_ACCESS_KEY", "value": "xxxxXYZ9"},
                    {"name": "STRIPE_KEY", "value": "xxxxabcd"},
                ]
            },
        )
        result = self.adapter.execute(
            "circleci.list_project_env_vars",
            {"project_slug": "gh/acme/api"},
            CREDS,
        )
        assert result["items"][0]["name"] == "AWS_SECRET_ACCESS_KEY"
        for item in result["items"]:
            assert "value" not in item


# ----------------------------------------------------------- Error mapping --


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_me", {}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_me", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "circleci.get_project", {"project_slug": "gh/x/y"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_me", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_me", {}, CREDS)
        assert exc.value.retryable is True


# ---------------------------------------------------------------------------
# Phase-2 net-new capabilities
# ---------------------------------------------------------------------------


class TestSetProjectEnvVar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_sets_env_var(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"name": "FOO", "value": "xxxxBAR"}
        )

        result = self.adapter.execute(
            "circleci.set_project_env_var",
            {
                "project_slug": "gh/acme/api",
                "name": "FOO",
                "value": "bar-secret",
            },
            CREDS,
        )

        assert result["name"] == "FOO"
        assert "value" not in result
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"name": "FOO", "value": "bar-secret"}


class TestDeleteProjectEnvVar:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes(self, mock_request):
        mock_request.return_value = MockResponse(200, {"message": "ok"})

        result = self.adapter.execute(
            "circleci.delete_project_env_var",
            {"project_slug": "gh/acme/api", "name": "FOO"},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["name"] == "FOO"


class TestSchedules:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_schedules(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "sched-1",
                        "name": "nightly",
                        "description": "Nightly build",
                        "timetable": {"per-hour": 1},
                        "attribution-actor": "current",
                        "parameters": {"branch": "main"},
                        "created-at": "2026-01-01T00:00:00Z",
                        "updated-at": "2026-02-01T00:00:00Z",
                    }
                ],
                "next_page_token": None,
            },
        )

        result = self.adapter.execute(
            "circleci.list_schedules", {"project_slug": "gh/a/b"}, CREDS
        )

        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "nightly"
        assert result["items"][0]["attribution_actor"] == "current"

    @patch("adapter.requests.Session.request")
    def test_get_schedule(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "sched-1", "name": "nightly"}
        )

        result = self.adapter.execute(
            "circleci.get_schedule", {"schedule_id": "sched-1"}, CREDS
        )

        assert result["schedule"]["id"] == "sched-1"

    @patch("adapter.requests.Session.request")
    def test_create_schedule(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": "sched-2", "name": "hourly"}
        )

        result = self.adapter.execute(
            "circleci.create_schedule",
            {
                "project_slug": "gh/a/b",
                "name": "hourly",
                "attribution_actor": "current",
                "timetable": {"per-hour": 1},
            },
            CREDS,
        )

        assert result["schedule"]["id"] == "sched-2"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["attribution-actor"] == "current"

    @patch("adapter.requests.Session.request")
    def test_delete_schedule(self, mock_request):
        mock_request.return_value = MockResponse(200, {"message": "deleted"})

        result = self.adapter.execute(
            "circleci.delete_schedule",
            {"schedule_id": "sched-1"},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["schedule_id"] == "sched-1"


class TestWebhooks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list_webhooks(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "items": [
                    {
                        "id": "wh-1",
                        "name": "deploy hook",
                        "url": "https://example.com/wh",
                        "events": ["workflow-completed"],
                        "signing-secret": "shhh",
                        "verify-tls": True,
                    }
                ]
            },
        )

        result = self.adapter.execute(
            "circleci.list_webhooks",
            {"project_id": "11111111-2222-3333-4444-555555555555"},
            CREDS,
        )

        assert len(result["items"]) == 1
        assert "signing-secret" not in result["items"][0]
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["scope-type"] == "project"

    @patch("adapter.requests.Session.request")
    def test_create_webhook(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": "wh-2",
                "name": "deploy hook",
                "url": "https://example.com/wh",
                "events": ["workflow-completed"],
                "signing-secret": "shhh",
            },
        )

        result = self.adapter.execute(
            "circleci.create_webhook",
            {
                "project_id": "11111111-2222-3333-4444-555555555555",
                "name": "deploy hook",
                "events": ["workflow-completed"],
                "url": "https://example.com/wh",
                "verify_tls": True,
                "signing_secret": "shhh",
            },
            CREDS,
        )

        assert result["webhook"]["id"] == "wh-2"
        assert "signing-secret" not in result["webhook"]
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["scope"]["type"] == "project"
        assert kwargs["json"]["verify-tls"] is True
        assert kwargs["json"]["signing-secret"] == "shhh"

    @patch("adapter.requests.Session.request")
    def test_create_webhook_requires_signing_secret(self, mock_request):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "circleci.create_webhook",
                {
                    "project_id": "p-1",
                    "name": "n",
                    "events": ["job-completed"],
                    "url": "https://x",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "signing_secret" in exc.value.message
        mock_request.assert_not_called()

    @patch("adapter.requests.Session.request")
    def test_delete_webhook(self, mock_request):
        mock_request.return_value = MockResponse(200, {"message": "deleted"})

        result = self.adapter.execute(
            "circleci.delete_webhook",
            {"webhook_id": "wh-1"},
            CREDS,
        )

        assert result["deleted"] is True
        assert result["webhook_id"] == "wh-1"


class TestPathEscaping:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_ids_are_percent_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute("circleci.get_workflow", {"workflow_id": "a/b?c"}, CREDS)
        args, _ = mock_request.call_args
        assert args[1].endswith("/workflow/a%2Fb%3Fc")

    @patch("adapter.requests.Session.request")
    def test_slug_parts_encoded_separately(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "x"})
        self.adapter.execute(
            "circleci.get_project", {"project_slug": "gh/acme/a?b"}, CREDS
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/project/gh/acme/a%3Fb")

    @pytest.mark.parametrize("slug", ["gh/acme", "gh/acme/api/extra", "gh/../api"])
    def test_bad_slug_rejected(self, slug):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_project", {"project_slug": slug}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("circleci.get_schedule", {"schedule_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ------------------------------------------------------------ Catalog --


def _subset(expected, actual):
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            k in actual and _subset(v, actual[k]) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(expected) == len(actual)
            and all(_subset(e, a) for e, a in zip(expected, actual))
        )
    return expected == actual


def _run_case(case):
    with patch("adapter.requests.Session.request") as mock_request:
        mock_request.return_value = MockResponse(
            case.get("status", 200), case.get("response", {})
        )
        result = _make_adapter().execute(case["cap"], case["params"], CREDS)
    args, kwargs = mock_request.call_args
    assert args[0] == case["method"]
    assert args[1] == "https://circleci.com/api/v2" + case["path"]
    if "body" in case:
        assert kwargs.get("json") == case["body"]
    if "query" in case:
        assert kwargs.get("params") == case["query"]
    assert _subset(case["result"], result), result
    for key in case.get("absent", ()):
        assert key not in str(result), key
    return result


class TestCatalog:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _make_adapter()
        for cap in CAPABILITIES:
            with patch("adapter.requests.Session.request") as mock_request:
                mock_request.return_value = MockResponse(200, {})
                try:
                    adapter.execute(cap["capability_id"], {}, CREDS)
                except ExecutionError as exc:
                    assert "unknown capability" not in exc.message

    def test_ids_are_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_enum_sources_exist_and_return_the_referenced_key(self):
        import re

        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                source = prop.get("x-enum-from")
                if not source:
                    continue
                assert source in by_id, (cap["capability_id"], name)
                for dep in prop.get("x-enum-depends-on", []):
                    assert dep in cap["parameter_schema"]["properties"], dep
                key = re.match(r"^\$\.(\w+)\[\*\]", prop["x-enum-value-path"]).group(1)
                source_schema = by_id[source]["parameter_schema"]
                missing = set(source_schema.get("required", [])) - set(
                    prop.get("x-enum-from-args", {})
                )
                assert not missing, (cap["capability_id"], name, missing)
                args = {
                    r: "gh/acme/api" if r == "project_slug" else "x"
                    for r in source_schema.get("required", [])
                }
                with patch("adapter.requests.Session.request") as mock_request:
                    mock_request.return_value = MockResponse(200, {"items": []})
                    result = _make_adapter().execute(source, args, CREDS)
                assert key in result, (source, key)

    def test_write_capabilities_are_destructive(self):
        from capabilities import CAPABILITIES

        prefixes = (
            "create_",
            "update_",
            "delete_",
            "set_",
            "cancel_",
            "approve_",
            "run_",
            "rollback_",
        )
        for cap in CAPABILITIES:
            action = cap["capability_id"].split(".", 1)[1]
            if action.startswith(prefixes):
                assert cap.get("destructive") is True, cap["capability_id"]

    def test_new_param_descriptions_are_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                text = prop.get("description")
                if text is None:
                    continue
                assert len(text) <= 100, (cap["capability_id"], name)
                assert "—" not in text and "–" not in text, name


ORG_CASES = [
    {
        "cap": "circleci.get_user",
        "params": {"user_id": "u-1"},
        "response": {"id": "u-1", "login": "alice"},
        "method": "GET",
        "path": "/user/u-1",
        "result": {"user": {"login": "alice"}},
    },
    {
        "cap": "circleci.get_organization",
        "params": {"org_slug": "gh/acme"},
        "response": {"id": "o-1", "slug": "gh/acme"},
        "method": "GET",
        "path": "/organization/gh/acme",
        "result": {"organization": {"id": "o-1"}},
    },
    {
        "cap": "circleci.create_organization",
        "params": {"name": "acme", "vcs_type": "circleci"},
        "status": 201,
        "response": {"id": "o-1", "name": "acme"},
        "method": "POST",
        "path": "/organization",
        "body": {"name": "acme", "vcs_type": "circleci"},
        "result": {"organization": {"id": "o-1"}},
    },
    {
        "cap": "circleci.delete_organization",
        "params": {"org_slug": "o-1"},
        "status": 202,
        "response": {"message": "Accepted"},
        "method": "DELETE",
        "path": "/organization/o-1",
        "result": {"deleted": True, "message": "Accepted"},
    },
    {
        "cap": "circleci.list_url_orb_allow_list",
        "params": {"org_slug": "gh/acme"},
        "response": {"items": [{"id": "e-1", "prefix": "https://x/"}]},
        "method": "GET",
        "path": "/organization/gh/acme/url-orb-allow-list",
        "result": {"items": [{"id": "e-1", "prefix": "https://x/"}]},
    },
    {
        "cap": "circleci.create_url_orb_allow_list_entry",
        "params": {
            "org_slug": "gh/acme",
            "name": "ours",
            "prefix": "https://x/",
            "auth": "none",
        },
        "response": {"id": "e-1", "message": "ok"},
        "method": "POST",
        "path": "/organization/gh/acme/url-orb-allow-list",
        "body": {"name": "ours", "prefix": "https://x/", "auth": "none"},
        "result": {"id": "e-1"},
    },
    {
        "cap": "circleci.delete_url_orb_allow_list_entry",
        "params": {"org_slug": "gh/acme", "entry_id": "e-1"},
        "response": {"id": "e-1", "message": "removed"},
        "method": "DELETE",
        "path": "/organization/gh/acme/url-orb-allow-list/e-1",
        "result": {"deleted": True, "entry_id": "e-1"},
    },
    {
        "cap": "circleci.create_project",
        "params": {"org_slug": "circleci/o-1", "name": "api"},
        "response": {"slug": "circleci/o-1/p-1", "name": "api"},
        "method": "POST",
        "path": "/organization/circleci/o-1/project",
        "body": {"name": "api"},
        "result": {"project": {"name": "api"}},
    },
    {
        "cap": "circleci.delete_project",
        "params": {"project_slug": "gh/acme/api"},
        "response": {"message": "ok"},
        "method": "DELETE",
        "path": "/project/gh/acme/api",
        "result": {"deleted": True, "project_slug": "gh/acme/api"},
    },
    {
        "cap": "circleci.get_project_settings",
        "params": {"project_slug": "gh/acme/api"},
        "response": {"advanced": {"oss": False}},
        "method": "GET",
        "path": "/project/gh/acme/api/settings",
        "result": {"settings": {"advanced": {"oss": False}}},
    },
    {
        "cap": "circleci.update_project_settings",
        "params": {"project_slug": "gh/acme/api", "advanced": {"oss": True}},
        "response": {"advanced": {"oss": True}},
        "method": "PATCH",
        "path": "/project/gh/acme/api/settings",
        "body": {"advanced": {"oss": True}},
        "result": {"settings": {"advanced": {"oss": True}}},
    },
    {
        "cap": "circleci.get_project_env_var",
        "params": {"project_slug": "gh/acme/api", "name": "API_KEY"},
        "response": {"name": "API_KEY", "value": "xxxx9f2a", "created-at": "t"},
        "method": "GET",
        "path": "/project/gh/acme/api/envvar/API_KEY",
        "result": {"env_var": {"name": "API_KEY"}},
        "absent": ("9f2a",),
    },
    {
        "cap": "circleci.list_checkout_keys",
        "params": {
            "project_slug": "gh/acme/api",
            "digest": "sha256",
            "page_token": "t1",
        },
        "response": {
            "items": [{"fingerprint": "SHA256:ab", "public-key": "ssh-rsa A"}],
            "next_page_token": "t2",
        },
        "method": "GET",
        "path": "/project/gh/acme/api/checkout-key",
        "query": {"page-token": "t1", "digest": "sha256"},
        "result": {"next_page_token": "t2"},
    },
    {
        "cap": "circleci.get_checkout_key",
        "params": {"project_slug": "gh/acme/api", "fingerprint": "SHA256:a/b"},
        "response": {"fingerprint": "SHA256:a/b"},
        "method": "GET",
        "path": "/project/gh/acme/api/checkout-key/SHA256%3Aa%2Fb",
        "result": {"checkout_key": {"fingerprint": "SHA256:a/b"}},
    },
    {
        "cap": "circleci.create_checkout_key",
        "params": {"project_slug": "gh/acme/api", "type": "deploy-key"},
        "status": 201,
        "response": {"fingerprint": "f", "type": "deploy-key"},
        "method": "POST",
        "path": "/project/gh/acme/api/checkout-key",
        "body": {"type": "deploy-key"},
        "result": {"checkout_key": {"fingerprint": "f"}},
    },
    {
        "cap": "circleci.delete_checkout_key",
        "params": {"project_slug": "gh/acme/api", "fingerprint": "f"},
        "response": {"message": "ok"},
        "method": "DELETE",
        "path": "/project/gh/acme/api/checkout-key/f",
        "result": {"deleted": True, "fingerprint": "f"},
    },
]


@pytest.mark.parametrize("case", ORG_CASES, ids=[c["cap"] for c in ORG_CASES])
def test_org_and_project_capabilities(case):
    _run_case(case)


PIPELINE_CASES = [
    {
        "cap": "circleci.list_org_pipelines",
        "params": {"org_slug": "gh/acme", "mine": True, "page_token": "t1"},
        "response": {"items": [{"id": "pl-1"}], "next_page_token": "t2"},
        "method": "GET",
        "path": "/pipeline",
        "query": {"page-token": "t1", "org-slug": "gh/acme", "mine": "true"},
        "result": {"items": [{"id": "pl-1"}], "next_page_token": "t2"},
    },
    {
        "cap": "circleci.list_my_pipelines",
        "params": {"project_slug": "gh/acme/api"},
        "response": {"items": [{"id": "pl-1"}], "next_page_token": None},
        "method": "GET",
        "path": "/project/gh/acme/api/pipeline/mine",
        "query": None,
        "result": {"items": [{"id": "pl-1"}]},
    },
    {
        "cap": "circleci.get_pipeline_config",
        "params": {"pipeline_id": "pl-1"},
        "response": {"source": "version: 2.1", "compiled": "version: 2"},
        "method": "GET",
        "path": "/pipeline/pl-1/config",
        "result": {"config": {"source": "version: 2.1"}},
    },
    {
        "cap": "circleci.get_pipeline_values",
        "params": {"pipeline_id": "pl-1"},
        "response": {"pipeline.git.branch": "main"},
        "method": "GET",
        "path": "/pipeline/pl-1/values",
        "result": {"values": {"pipeline.git.branch": "main"}},
    },
    {
        "cap": "circleci.run_pipeline",
        "params": {
            "project_slug": "circleci/o-1/p-1",
            "definition_id": "d-1",
            "config": {"branch": "main"},
            "checkout": {"tag": "v1"},
            "parameters": {"deploy": True},
        },
        "status": 201,
        "response": {"id": "pl-9", "number": 9, "state": "created"},
        "method": "POST",
        "path": "/project/circleci/o-1/p-1/pipeline/run",
        "body": {
            "definition_id": "d-1",
            "config": {"branch": "main"},
            "checkout": {"tag": "v1"},
            "parameters": {"deploy": True},
        },
        "result": {"id": "pl-9", "number": 9},
    },
    {
        "cap": "circleci.get_job_by_id",
        "params": {"job_id": "j-1"},
        "response": {"id": "j-1", "status": "success"},
        "method": "GET",
        "path": "/jobs/j-1",
        "result": {"job": {"status": "success"}},
    },
    {
        "cap": "circleci.cancel_job_by_id",
        "params": {"job_id": "j-1"},
        "response": {"message": "Accepted."},
        "method": "POST",
        "path": "/jobs/j-1/cancel",
        "result": {"message": "Accepted.", "job_id": "j-1"},
    },
    {
        "cap": "circleci.update_schedule",
        "params": {
            "schedule_id": "s-1",
            "name": "nightly",
            "attribution_actor": "system",
        },
        "response": {"id": "s-1", "name": "nightly"},
        "method": "PATCH",
        "path": "/schedule/s-1",
        "body": {"name": "nightly", "attribution-actor": "system"},
        "result": {"schedule": {"name": "nightly"}},
    },
    {
        "cap": "circleci.get_webhook",
        "params": {"webhook_id": "w-1"},
        "response": {"id": "w-1", "signing_secret": "****cret", "url": "https://x"},
        "method": "GET",
        "path": "/webhook/w-1",
        "result": {"webhook": {"id": "w-1"}},
        "absent": ("signing_secret",),
    },
    {
        "cap": "circleci.update_webhook",
        "params": {
            "webhook_id": "w-1",
            "is_enabled": False,
            "signing_secret": "new",
            "events": ["job-completed"],
        },
        "response": {"id": "w-1", "signing_secret": "****new", "is_enabled": False},
        "method": "PUT",
        "path": "/webhook/w-1",
        "body": {
            "events": ["job-completed"],
            "signing-secret": "new",
            "is-enabled": False,
        },
        "result": {"webhook": {"is_enabled": False}},
        "absent": ("signing_secret",),
    },
]


@pytest.mark.parametrize("case", PIPELINE_CASES, ids=[c["cap"] for c in PIPELINE_CASES])
def test_pipeline_job_schedule_webhook_capabilities(case):
    _run_case(case)


class TestExtendedPipelineErrors:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_run_pipeline_rejects_branch_and_tag(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "circleci.run_pipeline",
                {"project_slug": "gh/acme/api", "config": {"branch": "a", "tag": "b"}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,key",
        [
            ("circleci.update_schedule", "schedule_id"),
            ("circleci.update_webhook", "webhook_id"),
        ],
    )
    def test_update_without_fields_rejected(self, cap, key):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(cap, {key: "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_list_webhooks_passes_is_enabled(self, mock_request):
        mock_request.return_value = MockResponse(200, {"items": []})
        self.adapter.execute(
            "circleci.list_webhooks", {"project_id": "p-1", "is_enabled": False}, CREDS
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["is-enabled"] == "false"

    @patch("adapter.requests.Session.request")
    def test_create_webhook_passes_is_enabled(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": "w-1"})
        self.adapter.execute(
            "circleci.create_webhook",
            {
                "project_id": "p-1",
                "name": "n",
                "events": ["job-completed"],
                "url": "https://x",
                "signing_secret": "s",
                "is_enabled": False,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["is-enabled"] is False


CONTEXT_CASES = [
    {
        "cap": "circleci.list_contexts",
        "params": {"owner_slug": "gh/acme", "page_token": "t1"},
        "response": {"items": [{"id": "c-1", "name": "prod"}], "next_page_token": None},
        "method": "GET",
        "path": "/context",
        "query": {"page-token": "t1", "owner-slug": "gh/acme"},
        "result": {"items": [{"id": "c-1"}]},
    },
    {
        "cap": "circleci.get_context",
        "params": {"context_id": "c-1"},
        "response": {"id": "c-1", "name": "prod"},
        "method": "GET",
        "path": "/context/c-1",
        "result": {"context": {"name": "prod"}},
    },
    {
        "cap": "circleci.create_context",
        "params": {"name": "prod", "owner_id": "o-1"},
        "response": {"id": "c-1", "name": "prod"},
        "method": "POST",
        "path": "/context",
        "body": {"name": "prod", "owner": {"id": "o-1", "type": "organization"}},
        "result": {"context": {"id": "c-1"}},
    },
    {
        "cap": "circleci.delete_context",
        "params": {"context_id": "c-1"},
        "response": {"message": "Context deleted."},
        "method": "DELETE",
        "path": "/context/c-1",
        "result": {"deleted": True, "context_id": "c-1"},
    },
    {
        "cap": "circleci.list_context_env_vars",
        "params": {"context_id": "c-1"},
        "response": {"items": [{"variable": "AWS_KEY"}], "next_page_token": "t2"},
        "method": "GET",
        "path": "/context/c-1/environment-variable",
        "result": {"items": [{"variable": "AWS_KEY"}], "next_page_token": "t2"},
    },
    {
        "cap": "circleci.set_context_env_var",
        "params": {"context_id": "c-1", "name": "AWS_KEY", "value": "s3cr3t-val"},
        "response": {"variable": "AWS_KEY", "value": "s3cr3t-val"},
        "method": "PUT",
        "path": "/context/c-1/environment-variable/AWS_KEY",
        "body": {"value": "s3cr3t-val"},
        "result": {"env_var": {"variable": "AWS_KEY"}},
        "absent": ("s3cr3t-val",),
    },
    {
        "cap": "circleci.delete_context_env_var",
        "params": {"context_id": "c-1", "name": "AWS_KEY"},
        "response": {"message": "Environment variable deleted."},
        "method": "DELETE",
        "path": "/context/c-1/environment-variable/AWS_KEY",
        "result": {"deleted": True, "name": "AWS_KEY"},
    },
    {
        "cap": "circleci.list_context_restrictions",
        "params": {"context_id": "c-1"},
        "response": {"items": [{"id": "r-1", "restriction_type": "project"}]},
        "method": "GET",
        "path": "/context/c-1/restrictions",
        "result": {"items": [{"id": "r-1"}]},
    },
    {
        "cap": "circleci.create_context_restriction",
        "params": {
            "context_id": "c-1",
            "restriction_type": "project",
            "restriction_value": "p-1",
        },
        "status": 201,
        "response": {"id": "r-1", "project_id": "p-1"},
        "method": "POST",
        "path": "/context/c-1/restrictions",
        "body": {"restriction_type": "project", "restriction_value": "p-1"},
        "result": {"restriction": {"id": "r-1"}},
    },
    {
        "cap": "circleci.delete_context_restriction",
        "params": {"context_id": "c-1", "restriction_id": "r-1"},
        "response": {"message": "Context restriction deleted."},
        "method": "DELETE",
        "path": "/context/c-1/restrictions/r-1",
        "result": {"deleted": True, "restriction_id": "r-1"},
    },
]


@pytest.mark.parametrize("case", CONTEXT_CASES, ids=[c["cap"] for c in CONTEXT_CASES])
def test_context_capabilities(case):
    _run_case(case)


@pytest.mark.parametrize(
    "params", [{}, {"owner_id": "o-1", "owner_slug": "gh/acme"}], ids=["none", "both"]
)
def test_list_contexts_needs_exactly_one_owner(params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute("circleci.list_contexts", params, CREDS)
    assert exc.value.code == BAD_REQUEST


@patch("adapter.requests.Session.request")
def test_create_context_account_owner_needs_owner_id(mock_request):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "circleci.create_context",
            {"name": "prod", "owner_slug": "gh/acme", "owner_type": "account"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST
    mock_request.assert_not_called()


@patch("adapter.requests.Session.request")
def test_org_insights_summary_rejects_org_uuid(mock_request):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "circleci.get_org_insights_summary",
            {"org_slug": "11111111-2222-3333-4444-555555555555"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST
    mock_request.assert_not_called()


INSIGHTS_CASES = [
    {
        "cap": "circleci.get_project_insights_summary",
        "params": {
            "project_slug": "gh/acme/api",
            "reporting_window": "last-7-days",
            "branches": ["main", "dev"],
        },
        "response": {"project_data": {"metrics": {"total_runs": 3}}},
        "method": "GET",
        "path": "/insights/pages/gh/acme/api/summary",
        "query": {"reporting-window": "last-7-days", "branches": ["main", "dev"]},
        "result": {"summary": {"project_data": {"metrics": {"total_runs": 3}}}},
    },
    {
        "cap": "circleci.get_job_timeseries",
        "params": {
            "project_slug": "gh/acme/api",
            "workflow_name": "build test",
            "granularity": "daily",
            "start_date": "2026-10-01T00:00:00Z",
        },
        "response": {"items": [{"name": "unit"}], "next_page_token": None},
        "method": "GET",
        "path": "/insights/time-series/gh/acme/api/workflows/build%20test/jobs",
        "query": {"granularity": "daily", "start-date": "2026-10-01T00:00:00Z"},
        "result": {"items": [{"name": "unit"}]},
    },
    {
        "cap": "circleci.get_org_insights_summary",
        "params": {"org_slug": "gh/acme", "project_names": ["api"]},
        "response": {"org_data": {"metrics": {"total_runs": 9}}},
        "method": "GET",
        "path": "/insights/gh/acme/summary",
        "query": {"project-names": ["api"]},
        "result": {"summary": {"org_data": {"metrics": {"total_runs": 9}}}},
    },
    {
        "cap": "circleci.list_insights_branches",
        "params": {"project_slug": "gh/acme/api", "workflow_name": "build"},
        "response": {"branches": ["main"]},
        "method": "GET",
        "path": "/insights/gh/acme/api/branches",
        "query": {"workflow-name": "build"},
        "result": {"branches": ["main"]},
    },
    {
        "cap": "circleci.list_flaky_tests",
        "params": {"project_slug": "gh/acme/api"},
        "response": {"flaky-tests": [{"test-name": "t1"}], "total-flaky-tests": 1},
        "method": "GET",
        "path": "/insights/gh/acme/api/flaky-tests",
        "result": {"flaky_tests": [{"test-name": "t1"}], "total_flaky_tests": 1},
    },
    {
        "cap": "circleci.list_workflow_metrics",
        "params": {"project_slug": "gh/acme/api", "all_branches": True},
        "response": {"items": [{"name": "build"}], "next_page_token": "t2"},
        "method": "GET",
        "path": "/insights/gh/acme/api/workflows",
        "query": {"all-branches": "true"},
        "result": {"items": [{"name": "build"}], "next_page_token": "t2"},
    },
    {
        "cap": "circleci.list_workflow_runs",
        "params": {
            "project_slug": "gh/acme/api",
            "workflow_name": "build",
            "branch": "main",
            "page_token": "t1",
        },
        "response": {"items": [{"id": "wf-1", "status": "success"}]},
        "method": "GET",
        "path": "/insights/gh/acme/api/workflows/build",
        "query": {"page-token": "t1", "branch": "main"},
        "result": {"items": [{"id": "wf-1"}]},
    },
    {
        "cap": "circleci.list_workflow_job_metrics",
        "params": {
            "project_slug": "gh/acme/api",
            "workflow_name": "build",
            "job_name": "unit",
        },
        "response": {"items": [{"name": "unit"}]},
        "method": "GET",
        "path": "/insights/gh/acme/api/workflows/build/jobs",
        "query": {"job-name": "unit"},
        "result": {"items": [{"name": "unit"}]},
    },
    {
        "cap": "circleci.get_workflow_summary",
        "params": {"project_slug": "gh/acme/api", "workflow_name": "build"},
        "response": {"metrics": {"total_runs": 4}},
        "method": "GET",
        "path": "/insights/gh/acme/api/workflows/build/summary",
        "query": None,
        "result": {"summary": {"metrics": {"total_runs": 4}}},
    },
    {
        "cap": "circleci.get_workflow_test_metrics",
        "params": {"project_slug": "gh/acme/api", "workflow_name": "build"},
        "response": {"average_test_count": 12},
        "method": "GET",
        "path": "/insights/gh/acme/api/workflows/build/test-metrics",
        "result": {"test_metrics": {"average_test_count": 12}},
    },
]


@pytest.mark.parametrize("case", INSIGHTS_CASES, ids=[c["cap"] for c in INSIGHTS_CASES])
def test_insights_capabilities(case):
    _run_case(case)


def test_insights_branch_and_all_branches_exclusive():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "circleci.list_workflow_metrics",
            {"project_slug": "gh/acme/api", "branch": "main", "all_branches": True},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


POLICY_BASE = "/owner/o-1/context/config"

GOVERNANCE_CASES = [
    {
        "cap": "circleci.get_org_oidc_claims",
        "params": {"org_id": "o-1"},
        "response": {"org_id": "o-1", "ttl": "1h"},
        "method": "GET",
        "path": "/org/o-1/oidc-custom-claims",
        "result": {"claims": {"ttl": "1h"}},
    },
    {
        "cap": "circleci.update_org_oidc_claims",
        "params": {"org_id": "o-1", "audience": ["sts.amazonaws.com"]},
        "response": {"org_id": "o-1", "audience": ["sts.amazonaws.com"]},
        "method": "PATCH",
        "path": "/org/o-1/oidc-custom-claims",
        "body": {"audience": ["sts.amazonaws.com"]},
        "result": {"claims": {"audience": ["sts.amazonaws.com"]}},
    },
    {
        "cap": "circleci.delete_org_oidc_claims",
        "params": {"org_id": "o-1", "claims": ["audience", "ttl"]},
        "response": {"org_id": "o-1"},
        "method": "DELETE",
        "path": "/org/o-1/oidc-custom-claims",
        "query": {"claims": "audience,ttl"},
        "result": {"claims": {"org_id": "o-1"}},
    },
    {
        "cap": "circleci.get_project_oidc_claims",
        "params": {"org_id": "o-1", "project_id": "p-1"},
        "response": {"project_id": "p-1"},
        "method": "GET",
        "path": "/org/o-1/project/p-1/oidc-custom-claims",
        "result": {"claims": {"project_id": "p-1"}},
    },
    {
        "cap": "circleci.update_project_oidc_claims",
        "params": {"org_id": "o-1", "project_id": "p-1", "ttl": "30m"},
        "response": {"ttl": "30m"},
        "method": "PATCH",
        "path": "/org/o-1/project/p-1/oidc-custom-claims",
        "body": {"ttl": "30m"},
        "result": {"claims": {"ttl": "30m"}},
    },
    {
        "cap": "circleci.delete_project_oidc_claims",
        "params": {"org_id": "o-1", "project_id": "p-1", "claims": ["ttl"]},
        "response": {"project_id": "p-1"},
        "method": "DELETE",
        "path": "/org/o-1/project/p-1/oidc-custom-claims",
        "query": {"claims": "ttl"},
        "result": {"claims": {"project_id": "p-1"}},
    },
    {
        "cap": "circleci.list_policy_decisions",
        "params": {"owner_id": "o-1", "status": "HARD_FAIL", "offset": 20},
        "response": [{"id": "d-1", "decision": {"status": "HARD_FAIL"}}],
        "method": "GET",
        "path": POLICY_BASE + "/decision",
        "query": {"status": "HARD_FAIL", "offset": 20},
        "result": {"decisions": [{"id": "d-1"}]},
    },
    {
        "cap": "circleci.get_policy_decision",
        "params": {"owner_id": "o-1", "decision_id": "d-1"},
        "response": {"id": "d-1"},
        "method": "GET",
        "path": POLICY_BASE + "/decision/d-1",
        "result": {"decision": {"id": "d-1"}},
    },
    {
        "cap": "circleci.get_policy_decision_bundle",
        "params": {"owner_id": "o-1", "decision_id": "d-1"},
        "response": {"a.rego": {"content": "package org"}},
        "method": "GET",
        "path": POLICY_BASE + "/decision/d-1/policy-bundle",
        "result": {"policy_bundle": {"a.rego": {"content": "package org"}}},
    },
    {
        "cap": "circleci.make_policy_decision",
        "params": {"owner_id": "o-1", "input": "version: 2.1"},
        "response": {"status": "PASS"},
        "method": "POST",
        "path": POLICY_BASE + "/decision",
        "body": {"input": "version: 2.1"},
        "result": {"decision": {"status": "PASS"}},
    },
    {
        "cap": "circleci.get_policy_decision_settings",
        "params": {"owner_id": "o-1"},
        "response": {"enabled": True},
        "method": "GET",
        "path": POLICY_BASE + "/decision/settings",
        "result": {"settings": {"enabled": True}},
    },
    {
        "cap": "circleci.update_policy_decision_settings",
        "params": {"owner_id": "o-1", "enabled": False},
        "response": {"enabled": False},
        "method": "PATCH",
        "path": POLICY_BASE + "/decision/settings",
        "body": {"enabled": False},
        "result": {"settings": {"enabled": False}},
    },
    {
        "cap": "circleci.get_policy_bundle",
        "params": {"owner_id": "o-1"},
        "response": {"a.rego": {"content": "package org"}},
        "method": "GET",
        "path": POLICY_BASE + "/policy-bundle",
        "result": {"policy_bundle": {"a.rego": {"content": "package org"}}},
    },
    {
        "cap": "circleci.create_policy_bundle",
        "params": {
            "owner_id": "o-1",
            "policies": {"a.rego": "package org"},
            "dry": True,
        },
        "response": {"created": ["a"], "modified": [], "deleted": ["b"]},
        "method": "POST",
        "path": POLICY_BASE + "/policy-bundle",
        "query": {"dry": "true"},
        "body": {"policies": {"a.rego": "package org"}},
        "result": {"created": ["a"], "deleted": ["b"]},
    },
    {
        "cap": "circleci.get_policy_document",
        "params": {"owner_id": "o-1", "policy_name": "a"},
        "response": {"name": "a", "content": "package org"},
        "method": "GET",
        "path": POLICY_BASE + "/policy-bundle/a",
        "result": {"policy": {"name": "a"}},
    },
]


@pytest.mark.parametrize(
    "case", GOVERNANCE_CASES, ids=[c["cap"] for c in GOVERNANCE_CASES]
)
def test_oidc_and_policy_capabilities(case):
    _run_case(case)


@pytest.mark.parametrize(
    "cap,params",
    [
        ("circleci.update_org_oidc_claims", {"org_id": "o-1"}),
        ("circleci.delete_org_oidc_claims", {"org_id": "o-1"}),
        ("circleci.update_policy_decision_settings", {"owner_id": "o-1"}),
        ("circleci.create_policy_bundle", {"owner_id": "o-1"}),
    ],
)
def test_governance_writes_need_a_change(cap, params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(cap, params, CREDS)
    assert exc.value.code == BAD_REQUEST


ORG_ADMIN_CASES = [
    {
        "cap": "circleci.list_groups",
        "params": {"org_id": "o-1", "limit": 50},
        "response": {"items": [{"id": "g-1", "name": "ops"}], "next_page_token": ""},
        "method": "GET",
        "path": "/organizations/o-1/groups",
        "query": {"limit": 50},
        "result": {"items": [{"id": "g-1"}]},
    },
    {
        "cap": "circleci.get_group",
        "params": {"org_id": "o-1", "group_id": "g-1"},
        "response": {"id": "g-1", "name": "ops"},
        "method": "GET",
        "path": "/organizations/o-1/groups/g-1",
        "result": {"group": {"name": "ops"}},
    },
    {
        "cap": "circleci.create_group",
        "params": {"org_id": "o-1", "name": "ops", "description": "on call"},
        "status": 201,
        "response": {"id": "g-1", "name": "ops"},
        "method": "POST",
        "path": "/organizations/o-1/groups",
        "body": {"name": "ops", "description": "on call"},
        "result": {"group": {"id": "g-1"}},
    },
    {
        "cap": "circleci.delete_group",
        "params": {"org_id": "o-1", "group_id": "g-1"},
        "response": {"message": "ok"},
        "method": "DELETE",
        "path": "/organizations/o-1/groups/g-1",
        "result": {"deleted": True, "group_id": "g-1"},
    },
    {
        "cap": "circleci.create_usage_export",
        "params": {
            "org_id": "o-1",
            "start": "2026-10-01T00:00:00Z",
            "end": "2026-10-20T00:00:00Z",
        },
        "status": 201,
        "response": {"usage_export_job_id": "u-1", "state": "created"},
        "method": "POST",
        "path": "/organizations/o-1/usage_export_job",
        "body": {"start": "2026-10-01T00:00:00Z", "end": "2026-10-20T00:00:00Z"},
        "result": {"usage_export": {"usage_export_job_id": "u-1"}},
    },
    {
        "cap": "circleci.get_usage_export",
        "params": {"org_id": "o-1", "usage_export_job_id": "u-1"},
        "response": {"state": "completed", "download_urls": ["https://dl/1"]},
        "method": "GET",
        "path": "/organizations/o-1/usage_export_job/u-1",
        "result": {"usage_export": {"state": "completed"}},
    },
    {
        "cap": "circleci.list_otel_exporters",
        "params": {"org_id": "o-1"},
        "response": [
            {"id": "x-1", "endpoint": "otel:4317", "headers": {"api-key": "k3y-val"}}
        ],
        "method": "GET",
        "path": "/otel/exporters",
        "query": {"org-id": "o-1"},
        "result": {"items": [{"id": "x-1", "endpoint": "otel:4317"}]},
        "absent": ("k3y-val", "headers"),
    },
    {
        "cap": "circleci.create_otel_exporter",
        "params": {
            "org_id": "o-1",
            "endpoint": "otel:4317",
            "protocol": "grpc",
            "headers": {"api-key": "k3y-val"},
        },
        "status": 201,
        "response": {"id": "x-1", "headers": {"api-key": "k3y-val"}},
        "method": "POST",
        "path": "/otel/exporters",
        "body": {
            "org_id": "o-1",
            "endpoint": "otel:4317",
            "protocol": "grpc",
            "headers": {"api-key": "k3y-val"},
        },
        "result": {"exporter": {"id": "x-1"}},
        "absent": ("k3y-val",),
    },
    {
        "cap": "circleci.delete_otel_exporter",
        "params": {"otel_exporter_id": "x-1"},
        "status": 204,
        "response": None,
        "method": "DELETE",
        "path": "/otel/exporters/x-1",
        "result": {"deleted": True, "otel_exporter_id": "x-1"},
    },
]


@pytest.mark.parametrize(
    "case", ORG_ADMIN_CASES, ids=[c["cap"] for c in ORG_ADMIN_CASES]
)
def test_group_usage_and_otel_capabilities(case):
    _run_case(case)


DEF_BASE = "/projects/p-1/pipeline-definitions"

DEFINITION_CASES = [
    {
        "cap": "circleci.list_pipeline_definitions",
        "params": {"project_id": "p-1"},
        "response": {"items": [{"id": "d-1", "name": "main"}]},
        "method": "GET",
        "path": DEF_BASE,
        "result": {"items": [{"id": "d-1"}]},
    },
    {
        "cap": "circleci.get_pipeline_definition",
        "params": {"project_id": "p-1", "pipeline_definition_id": "d-1"},
        "response": {"id": "d-1", "name": "main"},
        "method": "GET",
        "path": DEF_BASE + "/d-1",
        "result": {"pipeline_definition": {"name": "main"}},
    },
    {
        "cap": "circleci.create_pipeline_definition",
        "params": {
            "project_id": "p-1",
            "name": "main",
            "config_source": {
                "provider": "github_app",
                "repo": {"external_id": "123"},
                "file_path": ".circleci/config.yml",
            },
            "checkout_source": {
                "provider": "github_app",
                "repo": {"external_id": "123"},
            },
        },
        "response": {"id": "d-1"},
        "method": "POST",
        "path": DEF_BASE,
        "body": {
            "name": "main",
            "config_source": {
                "provider": "github_app",
                "repo": {"external_id": "123"},
                "file_path": ".circleci/config.yml",
            },
            "checkout_source": {
                "provider": "github_app",
                "repo": {"external_id": "123"},
            },
        },
        "result": {"pipeline_definition": {"id": "d-1"}},
    },
    {
        "cap": "circleci.update_pipeline_definition",
        "params": {"project_id": "p-1", "pipeline_definition_id": "d-1", "name": "new"},
        "response": {"id": "d-1", "name": "new"},
        "method": "PATCH",
        "path": DEF_BASE + "/d-1",
        "body": {"name": "new"},
        "result": {"pipeline_definition": {"name": "new"}},
    },
    {
        "cap": "circleci.delete_pipeline_definition",
        "params": {"project_id": "p-1", "pipeline_definition_id": "d-1"},
        "response": {"message": "deleted"},
        "method": "DELETE",
        "path": DEF_BASE + "/d-1",
        "result": {"deleted": True, "pipeline_definition_id": "d-1"},
    },
    {
        "cap": "circleci.list_triggers",
        "params": {"project_id": "p-1", "pipeline_definition_id": "d-1"},
        "response": {
            "items": [
                {
                    "id": "t-1",
                    "event_source": {
                        "provider": "webhook",
                        "webhook": {
                            "url": "https://internal.circleci.com/e/1?secret=hush",
                            "sender": "ci",
                        },
                    },
                }
            ]
        },
        "method": "GET",
        "path": DEF_BASE + "/d-1/triggers",
        "result": {
            "items": [{"id": "t-1", "event_source": {"webhook": {"sender": "ci"}}}]
        },
        "absent": ("hush",),
    },
    {
        "cap": "circleci.get_trigger",
        "params": {"project_id": "p-1", "trigger_id": "t-1"},
        "response": {
            "id": "t-1",
            "event_source": {"webhook": {"url": "https://x/?secret=hush"}},
        },
        "method": "GET",
        "path": "/projects/p-1/triggers/t-1",
        "result": {"trigger": {"id": "t-1"}},
        "absent": ("hush",),
    },
    {
        "cap": "circleci.create_trigger",
        "params": {
            "project_id": "p-1",
            "pipeline_definition_id": "d-1",
            "event_source": {
                "provider": "schedule",
                "schedule": {
                    "cron_expression": "0 3 * * *",
                    "attribution_actor": "system",
                },
            },
            "checkout_ref": "main",
            "config_ref": "main",
        },
        "response": {"id": "t-2", "event_source": {"provider": "schedule"}},
        "method": "POST",
        "path": DEF_BASE + "/d-1/triggers",
        "body": {
            "event_source": {
                "provider": "schedule",
                "schedule": {
                    "cron_expression": "0 3 * * *",
                    "attribution_actor": "system",
                },
            },
            "checkout_ref": "main",
            "config_ref": "main",
        },
        "result": {"trigger": {"id": "t-2"}},
    },
    {
        "cap": "circleci.update_trigger",
        "params": {"project_id": "p-1", "trigger_id": "t-1", "disabled": True},
        "response": {"id": "t-1", "disabled": True},
        "method": "PATCH",
        "path": "/projects/p-1/triggers/t-1",
        "body": {"disabled": True},
        "result": {"trigger": {"disabled": True}},
    },
    {
        "cap": "circleci.delete_trigger",
        "params": {"project_id": "p-1", "trigger_id": "t-1"},
        "response": {"message": "deleted"},
        "method": "DELETE",
        "path": "/projects/p-1/triggers/t-1",
        "result": {"deleted": True, "trigger_id": "t-1"},
    },
]


@pytest.mark.parametrize(
    "case", DEFINITION_CASES, ids=[c["cap"] for c in DEFINITION_CASES]
)
def test_pipeline_definition_and_trigger_capabilities(case):
    _run_case(case)


@pytest.mark.parametrize(
    "cap,params",
    [
        (
            "circleci.update_pipeline_definition",
            {"project_id": "p-1", "pipeline_definition_id": "d-1"},
        ),
        ("circleci.update_trigger", {"project_id": "p-1", "trigger_id": "t-1"}),
    ],
)
def test_definition_updates_need_a_field(cap, params):
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(cap, params, CREDS)
    assert exc.value.code == BAD_REQUEST


DEPLOY_CASES = [
    {
        "cap": "circleci.list_deploy_environments",
        "params": {"org_id": "o-1"},
        "response": {"items": [{"id": "e-1", "name": "prod"}], "next_page_token": "t2"},
        "method": "GET",
        "path": "/deploy/environments",
        "query": {"org-id": "o-1", "page-size": 50},
        "result": {"items": [{"id": "e-1"}], "next_page_token": "t2"},
    },
    {
        "cap": "circleci.get_deploy_environment",
        "params": {"environment_id": "e-1"},
        "response": {"id": "e-1", "name": "prod"},
        "method": "GET",
        "path": "/deploy/environments/e-1",
        "result": {"environment": {"name": "prod"}},
    },
    {
        "cap": "circleci.list_deploy_components",
        "params": {
            "org_id": "o-1",
            "project_id": "p-1",
            "page_size": 10,
            "page_token": "t1",
        },
        "response": {"items": [{"id": "c-1", "name": "api"}]},
        "method": "GET",
        "path": "/deploy/components",
        "query": {
            "page-token": "t1",
            "org-id": "o-1",
            "page-size": 10,
            "project-id": "p-1",
        },
        "result": {"items": [{"id": "c-1"}]},
    },
    {
        "cap": "circleci.get_deploy_component",
        "params": {"component_id": "c-1"},
        "response": {"id": "c-1", "release_count": 4},
        "method": "GET",
        "path": "/deploy/components/c-1",
        "result": {"component": {"release_count": 4}},
    },
    {
        "cap": "circleci.list_deploy_component_versions",
        "params": {"component_id": "c-1", "environment_id": "e-1"},
        "response": {"items": [{"name": "v1.2.0", "is_live": True}]},
        "method": "GET",
        "path": "/deploy/components/c-1/versions",
        "query": {"environment-id": "e-1"},
        "result": {"items": [{"name": "v1.2.0"}]},
    },
    {
        "cap": "circleci.rollback_project",
        "params": {
            "project_id": "p-1",
            "component_name": "api",
            "environment_name": "prod",
            "current_version": "v1.2.0",
            "target_version": "v1.1.0",
            "reason": "error spike",
        },
        "status": 202,
        "response": {"id": "r-1", "rollback_type": "PIPELINE"},
        "method": "POST",
        "path": "/projects/p-1/rollback",
        "body": {
            "component_name": "api",
            "environment_name": "prod",
            "current_version": "v1.2.0",
            "target_version": "v1.1.0",
            "reason": "error spike",
        },
        "result": {"id": "r-1", "rollback_type": "PIPELINE"},
    },
]


@pytest.mark.parametrize("case", DEPLOY_CASES, ids=[c["cap"] for c in DEPLOY_CASES])
def test_deploy_capabilities(case):
    _run_case(case)


def test_rollback_requires_versions():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "circleci.rollback_project",
            {"project_id": "p-1", "component_name": "api", "environment_name": "prod"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


V1 = "https://circleci.com/api/v1.1"


def _run_v1_case(case):
    with patch("adapter.requests.Session.request") as mock_request:
        mock_request.return_value = MockResponse(
            case.get("status", 200), case.get("response", {})
        )
        result = _make_adapter().execute(case["cap"], case["params"], CREDS)
    args, kwargs = mock_request.call_args
    assert args[0] == case["method"]
    assert args[1] == V1 + case["path"]
    assert kwargs["headers"]["Circle-Token"] == "test-token"
    if "body" in case:
        assert kwargs.get("json") == case["body"]
    if "query" in case:
        assert kwargs.get("params") == case["query"]
    assert _subset(case["result"], result), result
    for key in case.get("absent", ()):
        assert key not in str(result), key
    return result


V1_CASES = [
    {
        "cap": "circleci.list_projects",
        "params": {},
        "response": [
            {
                "vcs_url": "https://github.com/acme/api",
                "username": "acme",
                "reponame": "api",
                "followed": True,
                "default_branch": "main",
                "branches": {"main": {}, "feature/x": {"recent_builds": []}},
            },
            {
                "vcs_url": "https://bitbucket.org/acme/web",
                "username": "acme",
                "reponame": "web",
            },
            {"vcs_url": "https://example.com/acme/odd", "username": "acme"},
        ],
        "method": "GET",
        "path": "/projects",
        "result": {
            "projects": [
                {
                    "slug": "gh/acme/api",
                    "name": "api",
                    "org": "acme",
                    "followed": True,
                    "default_branch": "main",
                    "branches": ["feature/x", "main"],
                },
                {"slug": "bb/acme/web", "branches": []},
                {"slug": None},
            ]
        },
        "absent": ("recent_builds",),
    },
    {
        "cap": "circleci.follow_project",
        "params": {"project_slug": "gh/acme/api"},
        "response": {"followed": True, "first_build": {"build_num": 1}},
        "method": "POST",
        "path": "/project/gh/acme/api/follow",
        "result": {"followed": True, "first_job_number": 1},
    },
    {
        "cap": "circleci.list_recent_jobs",
        "params": {"limit": 5, "offset": 10},
        "response": [
            {
                "build_num": 22,
                "vcs_url": "https://github.com/acme/api",
                "username": "acme",
                "reponame": "api",
                "status": "failed",
                "branch": "main",
                "workflows": {"job_name": "test", "workflow_id": "wf-1"},
            }
        ],
        "method": "GET",
        "path": "/recent-builds",
        "query": {"limit": 5, "offset": 10, "shallow": "true"},
        "result": {
            "jobs": [
                {
                    "job_number": 22,
                    "slug": "gh/acme/api",
                    "job_name": "test",
                    "workflow_id": "wf-1",
                    "status": "failed",
                }
            ]
        },
    },
    {
        "cap": "circleci.list_project_jobs",
        "params": {"project_slug": "gh/acme/api", "filter": "failed", "limit": 2},
        "response": [{"build_num": 9, "build_parameters": {"CIRCLE_JOB": "lint"}}],
        "method": "GET",
        "path": "/project/gh/acme/api",
        "query": {"limit": 2, "filter": "failed", "shallow": "true"},
        "result": {"jobs": [{"job_number": 9, "job_name": "lint"}]},
    },
    {
        "cap": "circleci.list_project_jobs",
        "params": {"project_slug": "gh/acme/api", "branch": "feature/x"},
        "response": [],
        "method": "GET",
        "path": "/project/gh/acme/api/tree/feature%2Fx",
        "query": {"shallow": "true"},
        "result": {"jobs": []},
    },
    {
        "cap": "circleci.get_job_steps",
        "params": {"project_slug": "gh/acme/api", "job_number": 22},
        "response": {
            "build_num": 22,
            "status": "failed",
            "steps": [
                {
                    "name": "run tests",
                    "actions": [
                        {
                            "step": 101,
                            "index": 0,
                            "name": "run tests",
                            "status": "failed",
                            "exit_code": 1,
                            "has_output": True,
                            "output_url": "https://logs.example/presigned?sig=abc",
                        }
                    ],
                }
            ],
        },
        "method": "GET",
        "path": "/project/gh/acme/api/22",
        "result": {
            "job": {"job_number": 22, "status": "failed"},
            "steps": [
                {
                    "name": "run tests",
                    "actions": [{"step": 101, "exit_code": 1, "has_output": True}],
                }
            ],
        },
        "absent": ("output_url", "sig=abc"),
    },
    {
        "cap": "circleci.list_latest_artifacts",
        "params": {
            "project_slug": "gh/acme/api",
            "branch": "main",
            "filter": "successful",
        },
        "response": [
            {"path": "report.xml", "url": "https://a/report.xml", "node_index": 0}
        ],
        "method": "GET",
        "path": "/project/gh/acme/api/latest/artifacts",
        "query": {"branch": "main", "filter": "successful"},
        "result": {"items": [{"path": "report.xml", "url": "https://a/report.xml"}]},
    },
    {
        "cap": "circleci.create_ssh_key",
        "params": {
            "project_slug": "gh/acme/api",
            "hostname": "deploy.example.com",
            "private_key": "-----BEGIN KEY-----",
        },
        "method": "POST",
        "path": "/project/gh/acme/api/ssh-key",
        "body": {
            "hostname": "deploy.example.com",
            "private_key": "-----BEGIN KEY-----",
        },
        "result": {"created": True, "hostname": "deploy.example.com"},
        "absent": ("BEGIN KEY",),
    },
    {
        "cap": "circleci.delete_ssh_key",
        "params": {
            "project_slug": "gh/acme/api",
            "fingerprint": "aa:bb",
            "hostname": "deploy.example.com",
        },
        "method": "DELETE",
        "path": "/project/gh/acme/api/ssh-key",
        "body": {"fingerprint": "aa:bb", "hostname": "deploy.example.com"},
        "result": {"deleted": True, "fingerprint": "aa:bb"},
    },
]


@pytest.mark.parametrize(
    "case", V1_CASES, ids=[f"{c['cap']}-{i}" for i, c in enumerate(V1_CASES)]
)
def test_v1_capabilities(case):
    _run_v1_case(case)


_STEP_DETAIL = {
    "build_num": 22,
    "steps": [
        {
            "name": "run tests",
            "actions": [
                {
                    "step": 101,
                    "index": 1,
                    "name": "run tests",
                    "status": "failed",
                    "output_url": "https://logs.example/out?sig=abc",
                }
            ],
        }
    ],
}


class TestGetJobStepOutput:
    @patch("adapter.requests.Session.request")
    def test_fetches_presigned_log_without_token_and_keeps_the_tail(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, _STEP_DETAIL),
            MockResponse(
                200,
                [
                    {"message": "start\n", "type": "out"},
                    {"message": "FAIL: boom\n", "type": "err"},
                ],
            ),
        ]
        result = _make_adapter().execute(
            "circleci.get_job_step_output",
            {
                "project_slug": "gh/acme/api",
                "job_number": 22,
                "step": 101,
                "index": 1,
                "max_chars": 11,
            },
            CREDS,
        )
        first, second = mock_request.call_args_list
        assert first.args == ("GET", V1 + "/project/gh/acme/api/22")
        assert second.args == ("GET", "https://logs.example/out?sig=abc")
        assert "Circle-Token" not in second.kwargs["headers"]
        assert result["output"] == "FAIL: boom\n"
        assert result["truncated"] is True
        assert result["action"]["status"] == "failed"
        assert "sig=abc" not in str(result)

    @patch("adapter.requests.Session.request")
    def test_expired_output_url_is_retryable_upstream_error(self, mock_request):
        mock_request.side_effect = [
            MockResponse(200, _STEP_DETAIL),
            MockResponse(403, text="<Error><Code>AccessDenied</Code></Error>"),
        ]
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "circleci.get_job_step_output",
                {
                    "project_slug": "gh/acme/api",
                    "job_number": 22,
                    "step": 101,
                    "index": 1,
                },
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert "expired" in exc.value.message

    @patch("adapter.requests.Session.request")
    def test_unknown_step_is_not_found(self, mock_request):
        mock_request.return_value = MockResponse(200, _STEP_DETAIL)
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "circleci.get_job_step_output",
                {"project_slug": "gh/acme/api", "job_number": 22, "step": 101},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert mock_request.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_non_https_output_url_is_refused(self, mock_request):
        detail = {
            "steps": [
                {"actions": [{"step": 1, "index": 0, "output_url": "http://x/log"}]}
            ]
        }
        mock_request.return_value = MockResponse(200, detail)
        with pytest.raises(ExecutionError):
            _make_adapter().execute(
                "circleci.get_job_step_output",
                {"project_slug": "gh/acme/api", "job_number": 1, "step": 1},
                CREDS,
            )
        assert mock_request.call_count == 1

    @patch("adapter.requests.Session.request")
    def test_action_without_output_returns_empty(self, mock_request):
        detail = {"steps": [{"actions": [{"step": 0, "index": 0, "name": "spin up"}]}]}
        mock_request.return_value = MockResponse(200, detail)
        result = _make_adapter().execute(
            "circleci.get_job_step_output",
            {"project_slug": "gh/acme/api", "job_number": 1, "step": 0},
            CREDS,
        )
        assert result["output"] == ""
        assert result["truncated"] is False


@patch("adapter.requests.Session.request")
def test_v1_host_follows_base_url(mock_request):
    mock_request.return_value = MockResponse(200, [])
    adapter = CircleCIAdapter(base_url="https://ci.example.com/api/v2")
    adapter.execute("circleci.list_projects", {}, CREDS)
    assert mock_request.call_args.args[1] == "https://ci.example.com/api/v1.1/projects"


def test_v1_project_slug_must_have_three_parts():
    with pytest.raises(ExecutionError) as exc:
        _make_adapter().execute(
            "circleci.follow_project", {"project_slug": "gh/acme"}, CREDS
        )
    assert exc.value.code == BAD_REQUEST
