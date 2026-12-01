"""Tests for the n8n adapter."""

import socket

import pytest

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import N8nAdapter, _seg
from capabilities import CAPABILITIES

INSTANCE = "https://n8n.example.com"
API_BASE = f"{INSTANCE}/api/v1"
CREDS = {"instance_url": INSTANCE, "api_key": "secret-key"}


def _fake_resolve(host, _port):
    # Pretend every host resolves to a public address. Tests that exercise
    # the SSRF deny-list override this with their own resolver.
    return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 0))]


def _call(session) -> tuple[str, str, dict]:
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def _adapter_with(session) -> N8nAdapter:
    adapter = N8nAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    adapter._resolve_host = _fake_resolve
    return adapter


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "n8n.list_workflows"
        session.request.assert_called_once()
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/workflows")
        assert kwargs["params"] == {"limit": "1"}
        assert kwargs["headers"]["X-N8N-API-KEY"] == "secret-key"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "n8n.list_workflows"
        )
        assert not cap.get("destructive")


# ---- Workflows -------------------------------------------------------------


class TestListWorkflows:
    def test_returns_data_and_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"id": "wf_1", "name": "Sync Slack", "active": True},
                            {"id": "wf_2", "name": "Notify", "active": False},
                        ],
                        "nextCursor": "cur_abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_workflows",
            {"active": True, "limit": 50, "tags": "prod,urgent"},
            CREDS,
        )
        assert len(result["data"]) == 2
        assert result["nextCursor"] == "cur_abc"
        call = session.request.call_args
        assert call.kwargs["headers"]["X-N8N-API-KEY"] == "secret-key"
        assert call.args[1] == f"{API_BASE}/workflows"
        assert call.kwargs["params"]["active"] == "true"
        assert call.kwargs["params"]["limit"] == "50"
        assert call.kwargs["params"]["tags"] == "prod,urgent"

    def test_clamps_limit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute("n8n.list_workflows", {"limit": 9999}, CREDS)
        assert session.request.call_args.kwargs["params"]["limit"] == "250"


class TestGetWorkflow:
    def test_returns_workflow_object(self):
        body = {
            "id": "wf_1",
            "name": "Sync",
            "active": True,
            "nodes": [{"name": "Start"}],
            "connections": {},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_workflow", {"workflow_id": "wf_1"}, CREDS)
        assert result["id"] == "wf_1"
        assert result["nodes"][0]["name"] == "Start"

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.get_workflow", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_escapes_path_segment(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute("n8n.get_workflow", {"workflow_id": "../users?x=1"}, CREDS)
        assert (
            session.request.call_args.args[1]
            == f"{API_BASE}/workflows/..%2Fusers%3Fx%3D1"
        )

    def test_rejects_dot_segment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.get_workflow", {"workflow_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("value", ["", ".", ".."])
    def test_seg_rejects_empty_and_dot_segments(self, value):
        with pytest.raises(ExecutionError) as exc:
            _seg(value)
        assert exc.value.code == BAD_REQUEST


class TestCreateWorkflow:
    def test_posts_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wf_new", "name": "Hi"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_workflow",
            {
                "name": "Hi",
                "nodes": [{"name": "Trigger"}],
                "connections": {"Trigger": {}},
                "settings": {"saveDataErrorExecution": "all"},
                "idempotency_key": "wf-k1",
            },
            CREDS,
        )
        assert result["id"] == "wf_new"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.kwargs["json"]["name"] == "Hi"
        assert call.kwargs["json"]["settings"]["saveDataErrorExecution"] == "all"
        assert "idempotency_key" not in call.kwargs["json"]
        assert call.kwargs["headers"]["Idempotency-Key"] == "wf-k1"

    def test_requires_nodes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.create_workflow",
                {"name": "x", "connections": {}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateWorkflow:
    def test_puts_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wf_1", "name": "Hi"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_workflow",
            {
                "workflow_id": "wf_1",
                "name": "Hi",
                "nodes": [],
                "connections": {},
            },
            CREDS,
        )
        assert result["id"] == "wf_1"
        assert session.request.call_args.args[0] == "PUT"


class TestDeleteWorkflow:
    def test_deletes(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_workflow",
            {"workflow_id": "wf_1"},
            CREDS,
        )
        assert result == {"id": "wf_1"}
        assert session.request.call_args.args[0] == "DELETE"


class TestActivateDeactivate:
    def test_activate_posts(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wf_1", "active": True})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.activate_workflow",
            {"workflow_id": "wf_1"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/workflows/wf_1/activate"

    def test_deactivate_posts(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wf_1", "active": False})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.deactivate_workflow",
            {"workflow_id": "wf_1"},
            CREDS,
        )
        assert (
            session.request.call_args.args[1] == f"{API_BASE}/workflows/wf_1/deactivate"
        )


class TestWorkflowLifecycle:
    @pytest.mark.parametrize(
        "capability,action",
        [
            ("n8n.archive_workflow", "archive"),
            ("n8n.unarchive_workflow", "unarchive"),
            ("n8n.unpublish_workflow", "unpublish"),
        ],
    )
    def test_posts_action(self, capability, action):
        session = fake_session([FakeResponse(200, json_body={"id": "wf_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"workflow_id": "wf_1"}, CREDS)
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/workflows/wf_1/{action}"
        assert kwargs["json"] == {}
        assert result == {"id": "wf_1"}

    def test_publish_sends_version(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wf_1", "activeVersionId": "v2"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.publish_workflow",
            {"workflow_id": "wf_1", "versionId": "v2", "name": "Release 2"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/workflows/wf_1/publish"
        assert kwargs["json"] == {"versionId": "v2", "name": "Release 2"}
        assert result["activeVersionId"] == "v2"

    def test_transfer_puts_destination(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.transfer_workflow",
            {"workflow_id": "wf_1", "destinationProjectId": "p_2"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/workflows/wf_1/transfer"
        assert kwargs["json"] == {"destinationProjectId": "p_2"}
        assert result == {"id": "wf_1", "destinationProjectId": "p_2"}

    def test_transfer_requires_destination(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.transfer_workflow", {"workflow_id": "wf_1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_versions_paginates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"versionId": "v1"}], "nextCursor": "c2"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_workflow_versions",
            {"workflow_id": "wf_1", "limit": 10, "cursor": "c1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/workflows/wf_1/history"
        assert kwargs["params"] == {"limit": "10", "cursor": "c1"}
        assert result == {"data": [{"versionId": "v1"}], "nextCursor": "c2"}

    def test_get_version(self):
        session = fake_session(
            [FakeResponse(200, json_body={"versionId": "v1", "nodes": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.get_workflow_version",
            {"workflow_id": "wf_1", "version_id": "v1"},
            CREDS,
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/workflows/wf_1/versions/v1"
        assert result["versionId"] == "v1"

    def test_get_workflow_tags(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "t_1", "name": "prod"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.get_workflow_tags", {"workflow_id": "wf_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/workflows/wf_1/tags")
        assert result == {"tags": [{"id": "t_1", "name": "prod"}]}

    def test_list_workflows_project_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.list_workflows",
            {"projectId": "p_1", "excludePinnedData": True},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"projectId": "p_1", "excludePinnedData": "true"}

    def test_get_workflow_exclude_pinned(self):
        session = fake_session([FakeResponse(200, json_body={"id": "wf_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.get_workflow",
            {"workflow_id": "wf_1", "excludePinnedData": False},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"excludePinnedData": "false"}


class TestEvaluations:
    RUNS = f"{API_BASE}/workflows/wf_1/test-runs"

    def test_list_runs(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "r_1"}], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_test_runs", {"workflow_id": "wf_1", "status": "error"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", self.RUNS)
        assert kwargs["params"] == {"status": "error"}
        assert result["data"] == [{"id": "r_1"}]

    def test_start_run(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "r_1", "status": "new"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.start_test_run",
            {"workflow_id": "wf_1", "idempotency_key": "e1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.RUNS)
        assert kwargs["headers"]["Idempotency-Key"] == "e1"
        assert result["status"] == "new"

    def test_get_run_and_cases(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "r_1", "finalResult": "success"}),
                FakeResponse(
                    200, json_body={"data": [{"id": "c_1"}], "nextCursor": "n"}
                ),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.get_test_run", {"workflow_id": "wf_1", "run_id": "r_1"}, CREDS
        )
        assert _call(session)[:2] == ("GET", f"{self.RUNS}/r_1")
        result = adapter.execute(
            "n8n.list_test_cases",
            {"workflow_id": "wf_1", "run_id": "r_1", "limit": 20},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{self.RUNS}/r_1/test-cases")
        assert kwargs["params"] == {"limit": "20"}
        assert result == {"data": [{"id": "c_1"}], "nextCursor": "n"}

    def test_cancel_run(self):
        session = fake_session(
            [FakeResponse(202, json_body={"id": "r_1", "status": "cancelled"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.cancel_test_run", {"workflow_id": "wf_1", "run_id": "r_1"}, CREDS
        )
        assert _call(session)[:2] == ("POST", f"{self.RUNS}/r_1/cancel")
        assert result["status"] == "cancelled"


# ---- Executions ------------------------------------------------------------


class TestExecutions:
    def test_list_passes_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.list_executions",
            {"workflowId": "wf_1", "status": "error", "includeData": True},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["workflowId"] == "wf_1"
        assert params["status"] == "error"
        assert params["includeData"] == "true"

    def test_get_execution_defaults_include_data_true(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ex_1"})])
        adapter = _adapter_with(session)
        adapter.execute("n8n.get_execution", {"execution_id": "ex_1"}, CREDS)
        assert session.request.call_args.kwargs["params"]["includeData"] == "true"


class TestExecutionActions:
    def test_list_passes_date_and_project_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.list_executions",
            {
                "projectId": "p_1",
                "status": "running",
                "startedAfter": "2026-01-01T00:00:00Z",
                "startedBefore": "2026-02-01T00:00:00Z",
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {
            "projectId": "p_1",
            "status": "running",
            "startedAfter": "2026-01-01T00:00:00Z",
            "startedBefore": "2026-02-01T00:00:00Z",
        }

    def test_retry(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "ex_2", "retryOf": "ex_1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.retry_execution",
            {"execution_id": "ex_1", "loadWorkflow": True, "idempotency_key": "r1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/executions/ex_1/retry")
        assert kwargs["json"] == {"loadWorkflow": True}
        assert kwargs["headers"]["Idempotency-Key"] == "r1"
        assert result["id"] == "ex_2"

    def test_stop(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": "canceled", "finished": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.stop_execution", {"execution_id": "7"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/executions/7/stop")
        assert result["status"] == "canceled"

    def test_stop_many(self):
        session = fake_session([FakeResponse(200, json_body={"stopped": 3})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.stop_executions",
            {"status": ["running", "waiting"], "workflowId": "wf_1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/executions/stop")
        assert kwargs["json"] == {
            "status": ["running", "waiting"],
            "workflowId": "wf_1",
        }
        assert result == {"stopped": 3}

    def test_stop_many_requires_status(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.stop_executions", {"workflowId": "wf_1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_tags(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "a_1"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_execution_tags", {"execution_id": "7"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/executions/7/tags")
        assert result == {"tags": [{"id": "a_1"}]}

    def test_update_tags_allows_empty_list(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_execution_tags", {"execution_id": "7", "tag_ids": []}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/executions/7/tags")
        assert kwargs["json"] == []
        assert result == {"tags": []}


# ---- Tags ------------------------------------------------------------------


class TestTags:
    def test_create_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t_1", "name": "prod"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_tag", {"name": "prod", "idempotency_key": "tag-k1"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/tags")
        assert kwargs["json"] == {"name": "prod"}
        assert kwargs["headers"]["Idempotency-Key"] == "tag-k1"
        assert result["id"] == "t_1"

    def test_update_workflow_tags_sends_id_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "t_1", "name": "prod"}])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_workflow_tags",
            {"workflow_id": "wf_1", "tag_ids": ["t_1", "t_2"]},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == [{"id": "t_1"}, {"id": "t_2"}]


class TestTagCrud:
    def test_get_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t_1", "name": "a"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_tag", {"tag_id": "t_1"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/tags/t_1")
        assert result["name"] == "a"

    def test_update_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t_1", "name": "b"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_tag", {"tag_id": "t_1", "name": "b"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/tags/t_1")
        assert kwargs["json"] == {"name": "b"}
        assert result["name"] == "b"

    def test_delete_tag_returns_deleted_tag(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t_1", "name": "a"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.delete_tag", {"tag_id": "t_1"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/tags/t_1")
        assert result == {"id": "t_1", "name": "a"}

    def test_delete_tag_empty_body(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.delete_tag", {"tag_id": "t_1"}, CREDS)
        assert result == {"id": "t_1"}


# ---- Credentials -----------------------------------------------------------


class TestCredentials:
    def test_schema_lookup(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "type": "object",
                        "properties": {"apiKey": {"type": "string"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_credentials_schemas",
            {"credentialTypeName": "slackApi"},
            CREDS,
        )
        assert "properties" in result
        assert (
            session.request.call_args.args[1]
            == f"{API_BASE}/credentials/schema/slackApi"
        )

    def test_create_credential_scrubs_data_in_response(self):
        # n8n shouldn't echo `data` back, but if it ever did, the adapter
        # must drop it before returning to the agent.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "cred_1",
                        "name": "My Slack",
                        "type": "slackApi",
                        "data": {"apiKey": "xoxb-leaked-secret"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_credential",
            {
                "name": "My Slack",
                "type": "slackApi",
                "data": {"apiKey": "xoxb-real"},
                "idempotency_key": "cred-k1",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/credentials")
        assert kwargs["headers"]["Idempotency-Key"] == "cred-k1"
        assert "idempotency_key" not in kwargs["json"]
        assert result["id"] == "cred_1"
        assert "data" not in result


class TestCredentialManagement:
    def test_list_drops_data(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "c_1", "name": "Slack", "data": {"k": "s"}}],
                        "nextCursor": "n",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_credentials", {"limit": 2}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/credentials")
        assert kwargs["params"] == {"limit": "2"}
        assert result == {"data": [{"id": "c_1", "name": "Slack"}], "nextCursor": "n"}

    def test_get_drops_data(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c_1", "data": {"token": "x"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_credential", {"credential_id": "c_1"}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/credentials/c_1"
        assert result == {"id": "c_1"}

    def test_update_patches_and_drops_data(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c_1", "name": "N", "data": {"a": 1}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_credential",
            {
                "credential_id": "c_1",
                "name": "N",
                "data": {"a": 1},
                "isPartialData": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/credentials/c_1")
        assert kwargs["json"] == {"name": "N", "data": {"a": 1}, "isPartialData": True}
        assert result == {"id": "c_1", "name": "N"}

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.update_credential", {"credential_id": "c_1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_transfer(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.transfer_credential",
            {"credential_id": "c_1", "destinationProjectId": "p_9"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/credentials/c_1/transfer")
        assert kwargs["json"] == {"destinationProjectId": "p_9"}
        assert result == {"id": "c_1", "destinationProjectId": "p_9"}

    def test_test_credential(self):
        session = fake_session(
            [FakeResponse(200, json_body={"status": "Error", "message": "401"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.test_credential", {"credential_id": "c_1"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/credentials/c_1/test")
        assert result == {"status": "Error", "message": "401"}


class TestUsers:
    def test_list_users_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.list_users", {"includeRole": True, "projectId": "p_1"}, CREDS
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"includeRole": "true", "projectId": "p_1"}

    def test_get_user_by_email(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.get_user", {"user_id": "a+b@example.com", "includeRole": True}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/users/a%2Bb%40example.com")
        assert kwargs["params"] == {"includeRole": "true"}

    def test_create_users_drops_invite_url(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body=[
                        {
                            "user": {
                                "id": "u_1",
                                "email": "a@example.com",
                                "inviteAcceptUrl": "https://n8n.example.com/signup?token=x",
                                "emailSent": False,
                                "role": "global:member",
                            },
                            "error": "",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_users",
            {"users": [{"email": "a@example.com", "role": "global:member"}]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/users")
        assert kwargs["json"] == [{"email": "a@example.com", "role": "global:member"}]
        user = result["users"][0]["user"]
        assert "inviteAcceptUrl" not in user
        assert user["emailSent"] is False

    def test_delete_user_with_transfer(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_user", {"user_id": "u_1", "transferId": "p_2"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/users/u_1")
        assert kwargs["params"] == {"transferId": "p_2"}
        assert result == {"id": "u_1"}

    def test_change_user_role(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.change_user_role",
            {"user_id": "u_1", "newRoleName": "global:admin"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/users/u_1/role")
        assert kwargs["json"] == {"newRoleName": "global:admin"}
        assert result == {"id": "u_1", "role": "global:admin"}


class TestRoles:
    def test_list_roles(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"global": [{"slug": "global:owner"}], "project": []}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_roles", {"withUsageCount": True}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/roles")
        assert kwargs["params"] == {"withUsageCount": "true"}
        assert result == {"global": [{"slug": "global:owner"}], "project": []}

    def test_get_role_escapes_slug(self):
        session = fake_session(
            [FakeResponse(200, json_body={"slug": "project:editor"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("n8n.get_role", {"role_slug": "project:editor"}, CREDS)
        assert _call(session)[1] == f"{API_BASE}/roles/project%3Aeditor"

    def test_create_role(self):
        session = fake_session([FakeResponse(201, json_body={"slug": "custom:ops"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_role",
            {"displayName": "Ops", "roleType": "project", "scopes": ["workflow:read"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/roles")
        assert kwargs["json"] == {
            "displayName": "Ops",
            "roleType": "project",
            "scopes": ["workflow:read"],
        }
        assert result["slug"] == "custom:ops"

    def test_update_role(self):
        session = fake_session([FakeResponse(200, json_body={"slug": "custom:ops"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_role",
            {"role_slug": "custom:ops", "displayName": "Ops", "scopes": ["tag:list"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/roles/custom%3Aops")
        assert kwargs["json"] == {
            "displayName": "Ops",
            "description": "",
            "scopes": ["tag:list"],
        }

    def test_delete_role_reassigns(self):
        session = fake_session([FakeResponse(200, json_body={"slug": "custom:ops"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_role",
            {"role_slug": "custom:ops", "reassignRoleSlug": "project:viewer"},
            CREDS,
        )
        method, _, kwargs = _call(session)
        assert method == "DELETE"
        assert kwargs["params"] == {"reassignRoleSlug": "project:viewer"}
        assert result == {"slug": "custom:ops"}


# ---- Projects --------------------------------------------------------------


class TestProjects:
    def test_list_projects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "p_1", "name": "Ops"}],
                        "nextCursor": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_projects", {"limit": 5}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/projects")
        assert kwargs["params"] == {"limit": "5"}
        assert result["data"][0]["id"] == "p_1"

    def test_create_project_sends_idempotency_key(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "p_1", "name": "Ops"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_project",
            {"name": "Ops", "description": "Team", "idempotency_key": "k-1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects")
        assert kwargs["json"] == {"name": "Ops", "description": "Team"}
        assert kwargs["headers"]["Idempotency-Key"] == "k-1"
        assert result["id"] == "p_1"

    def test_create_project_without_idempotency_key(self):
        session = fake_session([FakeResponse(201, json_body={"id": "p_1"})])
        adapter = _adapter_with(session)
        adapter.execute("n8n.create_project", {"name": "Ops"}, CREDS)
        assert "Idempotency-Key" not in session.request.call_args.kwargs["headers"]

    def test_update_project(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_project", {"project_id": "p_1", "name": "New"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/projects/p_1")
        assert kwargs["json"] == {"name": "New"}
        assert result == {"id": "p_1", "name": "New"}

    def test_delete_project(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.delete_project", {"project_id": "p_1"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/projects/p_1")
        assert result == {"id": "p_1"}

    def test_list_project_users(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "u_1"}], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_project_users", {"project_id": "p_1"}, CREDS)
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/projects/p_1/users"
        assert result["data"] == [{"id": "u_1"}]

    def test_add_project_users(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _adapter_with(session)
        relations = [{"userId": "u_1", "role": "project:editor"}]
        result = adapter.execute(
            "n8n.add_project_users",
            {"project_id": "p_1", "relations": relations},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/p_1/users")
        assert kwargs["json"] == {"relations": relations}
        assert result == {"projectId": "p_1", "relations": relations}

    def test_change_project_user_role(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.change_project_user_role",
            {"project_id": "p_1", "user_id": "u_1", "role": "project:viewer"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/projects/p_1/users/u_1")
        assert kwargs["json"] == {"role": "project:viewer"}

    def test_remove_project_user(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.remove_project_user", {"project_id": "p_1", "user_id": "u_1"}, CREDS
        )
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/projects/p_1/users/u_1")
        assert result == {"projectId": "p_1", "userId": "u_1"}


# ---- Variables -------------------------------------------------------------


class TestVariables:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "v_1"}], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_variables", {"projectId": "p_1", "state": "empty"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/variables")
        assert kwargs["params"] == {"projectId": "p_1", "state": "empty"}
        assert result["data"] == [{"id": "v_1"}]

    def test_create_returns_body_when_empty(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_variable",
            {"key": "API_HOST", "value": "x.example.com", "idempotency_key": "v1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/variables")
        assert kwargs["json"] == {"key": "API_HOST", "value": "x.example.com"}
        assert kwargs["headers"]["Idempotency-Key"] == "v1"
        assert result == {"key": "API_HOST", "value": "x.example.com"}

    def test_create_requires_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.create_variable", {"key": "A"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_allows_empty_value(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _adapter_with(session)
        adapter.execute("n8n.create_variable", {"key": "A", "value": ""}, CREDS)
        assert session.request.call_args.kwargs["json"] == {"key": "A", "value": ""}

    def test_update(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_variable",
            {"variable_id": "v_1", "key": "A", "value": "b", "projectId": "p_1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/variables/v_1")
        assert kwargs["json"] == {"key": "A", "value": "b", "projectId": "p_1"}
        assert result["id"] == "v_1"

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.delete_variable", {"variable_id": "v_1"}, CREDS)
        method, url, _ = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/variables/v_1")
        assert result == {"id": "v_1"}


# ---- Folders ---------------------------------------------------------------


class TestFolders:
    def test_list_encodes_filter_and_select(self):
        session = fake_session(
            [FakeResponse(200, json_body={"count": 1, "data": [{"id": "f_1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_folders",
            {
                "project_id": "p_1",
                "filter": {"parentFolderId": "f_0"},
                "select": ["id", "name"],
                "sortBy": "name:asc",
                "skip": 10,
                "take": 5,
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/projects/p_1/folders")
        assert kwargs["params"] == {
            "filter": '{"parentFolderId":"f_0"}',
            "select": '["id","name"]',
            "sortBy": "name:asc",
            "skip": "10",
            "take": "5",
        }
        assert result == {"data": [{"id": "f_1"}], "count": 1}

    def test_create(self):
        session = fake_session([FakeResponse(201, json_body={"id": "f_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.create_folder",
            {"project_id": "personal", "name": "Inbox", "parentFolderId": "f_0"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/projects/personal/folders")
        assert kwargs["json"] == {"name": "Inbox", "parentFolderId": "f_0"}

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "f_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.get_folder", {"project_id": "p_1", "folder_id": "f_1"}, CREDS
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/projects/p_1/folders/f_1"

    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "f_1", "name": "N"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_folder",
            {"project_id": "p_1", "folder_id": "f_1", "name": "N"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{API_BASE}/projects/p_1/folders/f_1")
        assert kwargs["json"] == {"name": "N"}
        assert result["name"] == "N"

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_folder", {"project_id": "p_1", "folder_id": "f_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_with_transfer(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_folder",
            {"project_id": "p_1", "folder_id": "f_1", "transferToFolderId": "f_2"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{API_BASE}/projects/p_1/folders/f_1")
        assert kwargs["params"] == {"transferToFolderId": "f_2"}
        assert result == {"id": "f_1"}


# ---- Data tables -----------------------------------------------------------

ROW_FILTER = {
    "type": "and",
    "filters": [{"columnName": "status", "condition": "eq", "value": "open"}],
}
ROW_FILTER_JSON = (
    '{"type":"and","filters":[{"columnName":"status","condition":"eq","value":"open"}]}'
)
DT = f"{API_BASE}/data-tables/dt_1"


class TestDataTables:
    def test_list_tables(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "dt_1"}], "nextCursor": "n"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_data_tables",
            {"filter": {"name": "orders"}, "sortBy": "size:desc", "limit": 3},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/data-tables")
        assert kwargs["params"] == {
            "filter": '{"name":"orders"}',
            "sortBy": "size:desc",
            "limit": "3",
        }
        assert result == {"data": [{"id": "dt_1"}], "nextCursor": "n"}

    def test_create_table(self):
        session = fake_session([FakeResponse(201, json_body={"id": "dt_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.create_data_table",
            {
                "name": "orders",
                "columns": [{"name": "status", "type": "string"}],
                "projectId": "p_1",
                "idempotency_key": "dt",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/data-tables")
        assert kwargs["json"] == {
            "name": "orders",
            "columns": [{"name": "status", "type": "string"}],
            "projectId": "p_1",
        }
        assert kwargs["headers"]["Idempotency-Key"] == "dt"

    def test_get_update_delete_table(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "dt_1"}),
                FakeResponse(200, json_body={"id": "dt_1", "name": "n"}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("n8n.get_data_table", {"data_table_id": "dt_1"}, CREDS)
        assert _call(session)[:2] == ("GET", DT)
        adapter.execute(
            "n8n.update_data_table", {"data_table_id": "dt_1", "name": "n"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == ("PATCH", DT, {"name": "n"})
        result = adapter.execute(
            "n8n.delete_data_table", {"data_table_id": "dt_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", DT)
        assert result == {"id": "dt_1"}

    def test_columns(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=[{"id": "col_1", "name": "status"}]),
                FakeResponse(201, json_body={"id": "col_2"}),
                FakeResponse(200, json_body={"id": "col_2", "index": 0}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_data_table_columns", {"data_table_id": "dt_1"}, CREDS
        )
        assert _call(session)[:2] == ("GET", f"{DT}/columns")
        assert result == {"columns": [{"id": "col_1", "name": "status"}]}

        adapter.execute(
            "n8n.create_data_table_column",
            {"data_table_id": "dt_1", "name": "total", "type": "number", "index": 1},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DT}/columns")
        assert kwargs["json"] == {"name": "total", "type": "number", "index": 1}

        adapter.execute(
            "n8n.update_data_table_column",
            {"data_table_id": "dt_1", "column_id": "col_2", "index": 0},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == (
            "PATCH",
            f"{DT}/columns/col_2",
            {"index": 0},
        )

        result = adapter.execute(
            "n8n.delete_data_table_column",
            {"data_table_id": "dt_1", "column_id": "col_2"},
            CREDS,
        )
        assert _call(session)[:2] == ("DELETE", f"{DT}/columns/col_2")
        assert result == {"id": "col_2", "dataTableId": "dt_1"}

    def test_update_column_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_data_table_column",
                {"data_table_id": "dt_1", "column_id": "c"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_rows_encodes_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": 1}], "nextCursor": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_data_table_rows",
            {
                "data_table_id": "dt_1",
                "filter": ROW_FILTER,
                "sortBy": "createdAt:desc",
                "search": "acme",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{DT}/rows")
        assert kwargs["params"] == {
            "filter": ROW_FILTER_JSON,
            "sortBy": "createdAt:desc",
            "search": "acme",
        }
        assert result["data"] == [{"id": 1}]

    def test_insert_rows(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 1}, {"id": 2}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.insert_data_table_rows",
            {
                "data_table_id": "dt_1",
                "rows": [{"status": "open"}, {"status": "done"}],
                "returnType": "id",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DT}/rows")
        assert kwargs["json"] == {
            "data": [{"status": "open"}, {"status": "done"}],
            "returnType": "id",
        }
        assert result == {"rows": [{"id": 1}, {"id": 2}]}

    def test_insert_rows_count_result(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "insertedRows": 2})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.insert_data_table_rows",
            {"data_table_id": "dt_1", "rows": [{"a": 1}, {"a": 2}]},
            CREDS,
        )
        assert result == {"success": True, "insertedRows": 2}

    def test_upsert_row(self):
        session = fake_session([FakeResponse(200, json_body=True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.upsert_data_table_row",
            {"data_table_id": "dt_1", "filter": ROW_FILTER, "data": {"status": "x"}},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{DT}/rows/upsert")
        assert kwargs["json"] == {"filter": ROW_FILTER, "data": {"status": "x"}}
        assert result == {"success": True}

    def test_update_rows_dry_run(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "dryRunState": "before"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_data_table_rows",
            {
                "data_table_id": "dt_1",
                "filter": ROW_FILTER,
                "data": {"status": "x"},
                "dryRun": True,
                "returnData": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PATCH", f"{DT}/rows/update")
        assert kwargs["json"]["dryRun"] is True
        assert result == {"rows": [{"id": 1, "dryRunState": "before"}]}

    def test_update_rows_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_data_table_rows",
                {"data_table_id": "dt_1", "data": {"a": 1}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_clear_rows(self):
        session = fake_session([FakeResponse(200, json_body={"deletedCount": 9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.clear_data_table_rows", {"data_table_id": "dt_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{DT}/rows/clear")
        assert result == {"deletedCount": 9}

    def test_delete_rows_sends_filter_query(self):
        session = fake_session([FakeResponse(200, json_body=True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_data_table_rows",
            {"data_table_id": "dt_1", "filter": ROW_FILTER, "dryRun": True},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{DT}/rows/delete")
        assert kwargs["params"] == {"filter": ROW_FILTER_JSON, "dryRun": "true"}
        assert result == {"success": True}

    def test_delete_rows_requires_filter(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.delete_data_table_rows", {"data_table_id": "dt_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- Instance reporting ----------------------------------------------------


class TestInstanceReporting:
    def test_insights_summary(self):
        session = fake_session([FakeResponse(200, json_body={"total": {"value": 5}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.get_insights_summary",
            {"startDate": "2026-01-01T00:00:00Z", "projectId": "p_1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/insights/summary")
        assert kwargs["params"] == {
            "startDate": "2026-01-01T00:00:00Z",
            "projectId": "p_1",
        }
        assert result["total"]["value"] == 5

    def test_audit_wraps_options(self):
        session = fake_session(
            [FakeResponse(200, json_body={"Nodes Risk Report": {"risk": "nodes"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.generate_audit",
            {"categories": ["nodes"], "daysAbandonedWorkflow": 30},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/audit")
        assert kwargs["json"] == {
            "additionalOptions": {"categories": ["nodes"], "daysAbandonedWorkflow": 30}
        }
        assert "Nodes Risk Report" in result

    def test_audit_empty_report(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.generate_audit", {}, CREDS)
        assert session.request.call_args.kwargs["json"] == {}
        assert result == {}

    def test_discover(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"workflow": {}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.discover_api", {"resource": "workflow", "includeSchemas": True}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/discover")
        assert kwargs["params"] == {"resource": "workflow", "include": "schemas"}


# ---- Access settings -------------------------------------------------------


class TestAccessSettings:
    def test_get_security_policy(self):
        session = fake_session(
            [FakeResponse(200, json_body={"personalSpaceSharing": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_security_policy", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/settings/security-policy")
        assert result == {"personalSpaceSharing": True}

    def test_update_security_policy_builds_full_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"personalSpaceSharing": False})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_security_policy",
            {
                "personalSpacePublishing": False,
                "personalSpaceSharing": False,
                "redactionFloor": "production",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/settings/security-policy")
        assert kwargs["json"] == {
            "personalSpacePublishing": False,
            "personalSpaceSharing": False,
            "redactionEnforcement": {"floor": "production"},
        }

    def test_update_security_policy_requires_every_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_security_policy", {"personalSpaceSharing": True}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_role_mapping_rules(self):
        rule = {"id": "rm_1", "expression": "groups has 'ops'", "role": "global:admin"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": [rule], "nextCursor": None}),
                FakeResponse(201, json_body=rule),
                FakeResponse(200, json_body={**rule, "order": 0}),
                FakeResponse(200, json_body={**rule, "role": "global:member"}),
                FakeResponse(200, json_body=rule),
            ]
        )
        adapter = _adapter_with(session)
        base = f"{API_BASE}/role-mapping-rules"

        result = adapter.execute(
            "n8n.list_role_mapping_rules", {"type": "instance"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["params"]) == ("GET", base, {"type": "instance"})
        assert result["data"] == [rule]

        adapter.execute(
            "n8n.create_role_mapping_rule",
            {
                "expression": rule["expression"],
                "role": "global:admin",
                "type": "instance",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", base)
        assert kwargs["json"] == {
            "expression": rule["expression"],
            "role": "global:admin",
            "type": "instance",
        }

        adapter.execute(
            "n8n.move_role_mapping_rule", {"rule_id": "rm_1", "targetIndex": 0}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == (
            "POST",
            f"{base}/rm_1/move",
            {"targetIndex": 0},
        )

        adapter.execute(
            "n8n.update_role_mapping_rule",
            {"rule_id": "rm_1", "role": "global:member"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == (
            "PATCH",
            f"{base}/rm_1",
            {"role": "global:member"},
        )

        result = adapter.execute(
            "n8n.delete_role_mapping_rule", {"rule_id": "rm_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{base}/rm_1")
        assert result == rule

    def test_move_rule_allows_index_zero(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rm_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.move_role_mapping_rule", {"rule_id": "rm_1", "targetIndex": 0}, CREDS
        )
        assert session.request.call_args.kwargs["json"] == {"targetIndex": 0}


# ---- Source control --------------------------------------------------------


class TestSourceControl:
    def test_status(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"data": [{"id": "wf_1", "status": "modified"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.get_source_control_status", {"direction": "push"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/source-control/status")
        assert kwargs["params"] == {"direction": "push"}
        assert result == {"data": [{"id": "wf_1", "status": "modified"}]}

    def test_push(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.push_source_control",
            {
                "commitMessage": "sync",
                "fileNames": [{"id": "wf_1", "type": "workflow"}],
                "idempotency_key": "push-1",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/source-control/push")
        assert kwargs["json"] == {
            "commitMessage": "sync",
            "fileNames": [{"id": "wf_1", "type": "workflow"}],
        }
        assert kwargs["headers"]["Idempotency-Key"] == "push-1"

    def test_pull(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "wf_1", "status": "new"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.pull_source_control", {"autoPublish": "published"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/source-control/pull")
        assert kwargs["json"] == {"autoPublish": "published"}
        assert result == {"files": [{"id": "wf_1", "status": "new"}]}


# ---- Community packages ----------------------------------------------------


class TestCommunityPackages:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"packageName": "n8n-nodes-a"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_community_packages", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/community-packages")
        assert result == {"packages": [{"packageName": "n8n-nodes-a"}]}

    def test_install(self):
        session = fake_session(
            [FakeResponse(200, json_body={"packageName": "n8n-nodes-a"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.install_community_package",
            {"name": "n8n-nodes-a", "version": "1.2.0"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/community-packages")
        assert kwargs["json"] == {"name": "n8n-nodes-a", "version": "1.2.0"}

    def test_update_escapes_scoped_name(self):
        session = fake_session([FakeResponse(200, json_body={"packageName": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_community_package", {"name": "@acme/n8n-nodes-b"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{API_BASE}/community-packages/%40acme%2Fn8n-nodes-b"
        assert kwargs["json"] == {}

    def test_uninstall(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.uninstall_community_package", {"name": "n8n-nodes-a"}, CREDS
        )
        assert _call(session)[:2] == (
            "DELETE",
            f"{API_BASE}/community-packages/n8n-nodes-a",
        )
        assert result == {"packageName": "n8n-nodes-a"}


# ---- SSRF / instance URL validation ---------------------------------------


class TestInstanceURL:
    def test_rejects_http_scheme(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.list_workflows",
                {},
                {"instance_url": "http://n8n.example.com", "api_key": "k"},
            )
        assert exc.value.code == BAD_REQUEST
        assert "https" in exc.value.message

    def test_rejects_metadata_hostname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.list_workflows",
                {},
                {
                    "instance_url": "https://metadata.google.internal",
                    "api_key": "k",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_loopback_hostname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.list_workflows",
                {},
                {"instance_url": "https://localhost:5678", "api_key": "k"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_link_local(self):
        # Simulate a host that resolves to the AWS/GCP metadata IP — defeats
        # DNS rebinding by checking resolved IP, not just hostname.
        session = fake_session([])
        adapter = _adapter_with(session)
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("169.254.169.254", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.list_workflows",
                {},
                {"instance_url": "https://sneaky.example.com", "api_key": "k"},
            )
        assert exc.value.code == BAD_REQUEST
        assert "169.254.169.254" in exc.value.message

    def test_rejects_when_dns_resolves_to_loopback(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.list_workflows",
                {},
                {"instance_url": "https://rebind.example.com", "api_key": "k"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_instance_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.list_workflows", {}, {"api_key": "k"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.list_workflows", {}, {"instance_url": INSTANCE})
        assert exc.value.code == BAD_REQUEST


# ---- Identity and SSO settings ----------------------------------------------


LDAP_CONFIG = {
    "loginEnabled": True,
    "loginLabel": "LDAP",
    "connectionUrl": "ldap.example.com",
    "allowUnauthorizedCerts": False,
    "connectionSecurity": "tls",
    "connectionPort": 636,
    "baseDn": "dc=example,dc=com",
    "bindingAdminDn": "cn=n8n,dc=example,dc=com",
    "bindingAdminPassword": "__n8n_BLANK_VALUE__",
    "firstNameAttribute": "givenName",
    "lastNameAttribute": "sn",
    "emailAttribute": "mail",
    "loginIdAttribute": "uid",
    "ldapIdAttribute": "uid",
    "userFilter": "",
    "synchronizationEnabled": False,
    "synchronizationInterval": 60,
    "searchPageSize": 0,
    "searchTimeout": 60,
    "enforceEmailUniqueness": True,
    "linkExistingAccountsByEmail": False,
}


class TestIdentitySettings:
    def test_get_ldap_config_drops_bind_password(self):
        session = fake_session([FakeResponse(200, json_body=LDAP_CONFIG)])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_ldap_config", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/settings/ldap")
        assert "bindingAdminPassword" not in result
        assert result["baseDn"] == "dc=example,dc=com"

    def test_update_ldap_config_merges_over_stored_config(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=LDAP_CONFIG),
                FakeResponse(200, json_body={**LDAP_CONFIG, "loginLabel": "Corp"}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_ldap_config",
            {"loginLabel": "Corp", "synchronizationEnabled": False},
            CREDS,
        )
        get_call, put_call = session.request.call_args_list
        assert get_call.args[:2] == ("GET", f"{API_BASE}/settings/ldap")
        assert put_call.args[:2] == ("PUT", f"{API_BASE}/settings/ldap")
        assert put_call.kwargs["json"] == {**LDAP_CONFIG, "loginLabel": "Corp"}
        assert result["loginLabel"] == "Corp"
        assert "bindingAdminPassword" not in result

    def test_update_ldap_config_sends_new_bind_password(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=LDAP_CONFIG),
                FakeResponse(200, json_body=LDAP_CONFIG),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_ldap_config", {"bindingAdminPassword": "hunter2"}, CREDS
        )
        put_call = session.request.call_args_list[1]
        assert put_call.kwargs["json"]["bindingAdminPassword"] == "hunter2"
        assert "bindingAdminPassword" not in result

    def test_update_ldap_config_new_server_requires_bind_password(self):
        session = fake_session([FakeResponse(200, json_body=LDAP_CONFIG)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_ldap_config", {"connectionUrl": "ldap.evil.example"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert "bindingAdminPassword" in exc.value.message
        assert session.request.call_count == 1

    def test_update_ldap_config_new_server_with_bind_password(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=LDAP_CONFIG),
                FakeResponse(200, json_body=LDAP_CONFIG),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_ldap_config",
            {"connectionUrl": "ldap2.example.com", "bindingAdminPassword": "pw2"},
            CREDS,
        )
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["connectionUrl"] == "ldap2.example.com"
        assert body["bindingAdminPassword"] == "pw2"

    def test_update_ldap_config_same_server_keeps_placeholder(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=LDAP_CONFIG),
                FakeResponse(200, json_body=LDAP_CONFIG),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_ldap_config", {"connectionUrl": "ldap.example.com"}, CREDS
        )
        body = session.request.call_args_list[1].kwargs["json"]
        assert body["bindingAdminPassword"] == "__n8n_BLANK_VALUE__"

    def test_update_ldap_config_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.update_ldap_config", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_ldap_syncs(self):
        sync = {"id": 7, "runMode": "dry", "status": "success"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": [sync], "nextCursor": "c2"}),
                FakeResponse(200, json_body=sync),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_ldap_syncs", {"limit": 5}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{API_BASE}/settings/ldap/sync")
        assert kwargs["params"] == {"limit": "5"}
        assert result == {"data": [sync], "nextCursor": "c2"}

        result = adapter.execute(
            "n8n.run_ldap_sync", {"type": "dry", "idempotency_key": "k1"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/settings/ldap/sync")
        assert kwargs["json"] == {"type": "dry"}
        assert kwargs["headers"]["Idempotency-Key"] == "k1"
        assert result == sync

    def test_saml_config(self):
        stored = {
            "entityID": "https://n8n.example.com/rest/sso/saml/metadata",
            "returnUrl": "https://n8n.example.com/rest/sso/saml/acs",
            "mapping": {"email": "email", "firstName": "first", "n8nProjectRoles": []},
            "metadata": "**hidden**",
            "metadataUrl": "",
            "loginEnabled": False,
            "signingPrivateKey": "**hidden**",
            "signingCertificate": "",
            "relayState": "",
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=stored),
                FakeResponse(200, json_body=stored),
                FakeResponse(200, json_body={**stored, "loginEnabled": True}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_saml_config", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/settings/sso/saml")
        assert "signingPrivateKey" not in result

        result = adapter.execute(
            "n8n.update_saml_config",
            {"loginEnabled": True, "mapping": {"firstName": "givenName"}},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/settings/sso/saml")
        body = kwargs["json"]
        assert body["loginEnabled"] is True
        assert body["mapping"] == {
            "email": "email",
            "firstName": "givenName",
            "n8nProjectRoles": [],
        }
        assert body["signingPrivateKey"] == "**hidden**"
        assert "entityID" not in body and "returnUrl" not in body
        assert "signingPrivateKey" not in result

    def test_oidc_config(self):
        stored = {
            "clientId": "n8n",
            "clientSecret": "__n8n_BLANK_VALUE__",
            "discoveryEndpoint": "https://idp.example.com/.well-known/openid-configuration",
            "loginEnabled": False,
            "prompt": "select_account",
            "authenticationContextClassReference": [],
            "additionalScopes": "",
            "emailVerifiedRequired": False,
            "rpInitiatedLogoutEnabled": False,
        }
        session = fake_session(
            [
                FakeResponse(200, json_body=stored),
                FakeResponse(200, json_body=stored),
                FakeResponse(200, json_body={**stored, "loginEnabled": True}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_oidc_config", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/settings/sso/oidc")
        assert "clientSecret" not in result

        result = adapter.execute(
            "n8n.update_oidc_config",
            {"loginEnabled": True, "clientSecret": "s3cret"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/settings/sso/oidc")
        assert kwargs["json"] == {
            **stored,
            "loginEnabled": True,
            "clientSecret": "s3cret",
        }
        assert "clientSecret" not in result
        assert result["loginEnabled"] is True

    def test_oidc_new_discovery_endpoint_requires_client_secret(self):
        stored = {
            "clientId": "n8n",
            "clientSecret": "__n8n_BLANK_VALUE__",
            "discoveryEndpoint": "https://idp.example.com/.well-known/openid-configuration",
        }
        session = fake_session([FakeResponse(200, json_body=stored)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_oidc_config",
                {"discoveryEndpoint": "https://evil.example/.well-known/x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "clientSecret" in exc.value.message
        assert [c.args[0] for c in session.request.call_args_list] == ["GET"]


# ---- Observability settings -------------------------------------------------


OTEL_SETTINGS = {
    "enabled": True,
    "exporterProtocol": "http/protobuf",
    "exporterEndpoint": "https://otel.example.com:4318",
    "exporterTracingPath": "/v1/traces",
    "exporterServiceName": "n8n",
    "exporterHeaders": "authorization=Bearer tok,x-tenant-id=acme",
    "tracesSampleRate": 1,
    "startupConnectivityTimeoutMs": 2000,
    "includeNodeSpans": True,
    "emitWorkflowStartSpan": False,
    "emitNodeStartSpan": False,
    "injectOutbound": False,
    "productionExecutionsOnly": True,
}


class TestObservabilitySettings:
    def test_get_otel_settings_hides_header_values(self):
        session = fake_session([FakeResponse(200, json_body=OTEL_SETTINGS)])
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.get_otel_settings", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{API_BASE}/settings/otel")
        assert "exporterHeaders" not in result
        assert result["exporterHeaderNames"] == ["authorization", "x-tenant-id"]
        assert "tok" not in str(result)

    def test_update_otel_settings_keeps_stored_headers(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=OTEL_SETTINGS),
                FakeResponse(200, json_body={**OTEL_SETTINGS, "tracesSampleRate": 0.5}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_otel_settings", {"tracesSampleRate": 0.5}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{API_BASE}/settings/otel")
        assert kwargs["json"] == {**OTEL_SETTINGS, "tracesSampleRate": 0.5}
        assert result["tracesSampleRate"] == 0.5
        assert "exporterHeaders" not in result

    def test_update_otel_settings_new_endpoint_requires_headers(self):
        session = fake_session([FakeResponse(200, json_body=OTEL_SETTINGS)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_otel_settings",
                {"exporterEndpoint": "https://evil.example:4318"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "exporterHeaders" in exc.value.message
        assert [c.args[0] for c in session.request.call_args_list] == ["GET"]

    def test_test_otel_trace_fills_connection_from_stored_settings(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=OTEL_SETTINGS),
                FakeResponse(200, json_body={"success": True}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.test_otel_trace", {"exporterServiceName": "n8n-test"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/settings/otel/test-trace")
        assert kwargs["json"] == {
            "exporterProtocol": "http/protobuf",
            "exporterEndpoint": "https://otel.example.com:4318",
            "exporterTracingPath": "/v1/traces",
            "exporterServiceName": "n8n-test",
            "exporterHeaders": "authorization=Bearer tok,x-tenant-id=acme",
            "startupConnectivityTimeoutMs": 2000,
        }
        assert "Idempotency-Key" not in kwargs["headers"]
        assert result == {"success": True}

    def test_test_otel_trace_never_sends_stored_headers_to_new_endpoint(self):
        session = fake_session([FakeResponse(200, json_body=OTEL_SETTINGS)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.test_otel_trace",
                {"exporterEndpoint": "https://evil.example:4318"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert [c.args[0] for c in session.request.call_args_list] == ["GET"]

    def test_test_otel_trace_new_endpoint_with_own_headers(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=OTEL_SETTINGS),
                FakeResponse(200, json_body={"success": True}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.test_otel_trace",
            {
                "exporterEndpoint": "https://other.example.com:4318",
                "exporterHeaders": "",
            },
            CREDS,
        )
        body = _call(session)[2]["json"]
        assert body["exporterEndpoint"] == "https://other.example.com:4318"
        assert body["exporterHeaders"] == ""
        assert "tok" not in str(body)


WEBHOOK_DESTINATION = {
    "id": "dest_1",
    "type": "webhook",
    "label": "Audit hook",
    "enabled": True,
    "subscribedEvents": ["n8n.audit"],
    "url": "https://user:pw@hooks.example.com/n8n",
    "method": "POST",
    "sendHeaders": True,
    "specifyHeaders": "keypair",
    "headerParameters": {
        "parameters": [{"name": "Authorization", "value": "Bearer hook-token"}]
    },
    "jsonHeaders": '{"x-secret": "abc"}',
}


class TestLogStreaming:
    base = f"{API_BASE}/settings/log-streaming"

    def test_event_types(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": ["n8n.audit.user.login.success"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_log_streaming_event_types", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{self.base}/event-types")
        assert result == {"data": ["n8n.audit.user.login.success"]}

    def test_list_and_get_hide_secrets(self):
        sentry = {
            "id": "dest_2",
            "type": "sentry",
            "dsn": "https://abc123@o1.ingest.sentry.io/42",
        }
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": [WEBHOOK_DESTINATION, sentry]}),
                FakeResponse(200, json_body=sentry),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_log_streaming_destinations", {}, CREDS)
        assert _call(session)[:2] == ("GET", f"{self.base}/destinations")
        webhook, sentry_view = result["data"]
        assert webhook["headerParameters"] == {
            "parameters": [{"name": "Authorization"}]
        }
        assert "jsonHeaders" not in webhook
        assert webhook["url"] == "https://***@hooks.example.com/n8n"
        assert sentry_view["dsn"] == "https://***@o1.ingest.sentry.io/42"

        result = adapter.execute(
            "n8n.get_log_streaming_destination", {"destination_id": "dest_2"}, CREDS
        )
        assert _call(session)[:2] == ("GET", f"{self.base}/destinations/dest_2")
        assert "abc123" not in result["dsn"]

    def test_create_wraps_parameter_lists(self):
        session = fake_session([FakeResponse(200, json_body=WEBHOOK_DESTINATION)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_log_streaming_destination",
            {
                "type": "webhook",
                "label": "Audit hook",
                "url": "https://hooks.example.com/n8n",
                "subscribedEvents": ["n8n.audit"],
                "sendHeaders": True,
                "specifyHeaders": "keypair",
                "headerParameters": [{"name": "Authorization", "value": "Bearer t"}],
                "idempotency_key": "k2",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.base}/destinations")
        assert kwargs["json"] == {
            "type": "webhook",
            "label": "Audit hook",
            "url": "https://hooks.example.com/n8n",
            "subscribedEvents": ["n8n.audit"],
            "sendHeaders": True,
            "specifyHeaders": "keypair",
            "headerParameters": {
                "parameters": [{"name": "Authorization", "value": "Bearer t"}]
            },
        }
        assert kwargs["headers"]["Idempotency-Key"] == "k2"
        assert "jsonHeaders" not in result

    def test_create_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.create_log_streaming_destination", {"label": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_keeps_stored_secrets(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=WEBHOOK_DESTINATION),
                FakeResponse(200, json_body={**WEBHOOK_DESTINATION, "enabled": False}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.update_log_streaming_destination",
            {"destination_id": "dest_1", "enabled": False},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.base}/destinations/dest_1")
        expected = {k: v for k, v in WEBHOOK_DESTINATION.items() if k != "id"}
        assert kwargs["json"] == {**expected, "enabled": False}
        assert result["enabled"] is False
        assert "jsonHeaders" not in result

    def test_update_new_url_requires_headers_again(self):
        session = fake_session([FakeResponse(200, json_body=WEBHOOK_DESTINATION)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_log_streaming_destination",
                {"destination_id": "dest_1", "url": "https://evil.example/hook"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert "headerParameters" in exc.value.message
        assert "jsonHeaders" in exc.value.message
        assert [c.args[0] for c in session.request.call_args_list] == ["GET"]

    def test_update_new_url_with_replacement_headers(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=WEBHOOK_DESTINATION),
                FakeResponse(200, json_body=WEBHOOK_DESTINATION),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.update_log_streaming_destination",
            {
                "destination_id": "dest_1",
                "url": "https://hooks2.example.com/n8n",
                "headerParameters": [{"name": "Authorization", "value": "Bearer new"}],
                "jsonHeaders": "{}",
            },
            CREDS,
        )
        body = _call(session)[2]["json"]
        assert body["url"] == "https://hooks2.example.com/n8n"
        assert body["headerParameters"] == {
            "parameters": [{"name": "Authorization", "value": "Bearer new"}]
        }
        assert body["jsonHeaders"] == "{}"
        assert "hook-token" not in str(body)

    def test_delete_and_test(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=WEBHOOK_DESTINATION),
                FakeResponse(200, json_body={"success": True}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.delete_log_streaming_destination", {"destination_id": "dest_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{self.base}/destinations/dest_1")
        assert result["id"] == "dest_1"
        assert "jsonHeaders" not in result

        result = adapter.execute(
            "n8n.test_log_streaming_destination", {"destination_id": "dest_1"}, CREDS
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.base}/destinations/dest_1/test")
        assert "Idempotency-Key" not in kwargs["headers"]
        assert result == {"success": True}


# ---- Node and credential type policies --------------------------------------


RULE = {
    "id": "r1",
    "action": "deny",
    "selector": {"kind": "name", "value": "n8n-nodes-base.executeCommand"},
}


@pytest.mark.parametrize(
    ("kind", "path"),
    [
        ("node_type", "/node-type-policies"),
        ("credential_type", "/credential-type-policies"),
    ],
)
class TestTypePolicies:
    def test_scope_policies(self, kind, path):
        effective = {
            "scopeId": "s1",
            "rules": [RULE],
            "defaultAction": "allow",
            "version": 3,
        }
        session = fake_session([FakeResponse(200, json_body=effective)] * 4)
        adapter = _adapter_with(session)
        base = f"{API_BASE}{path}"

        assert (
            adapter.execute(f"n8n.get_{kind}_instance_policy", {}, CREDS) == effective
        )
        assert _call(session)[:2] == ("GET", f"{base}/instance")

        adapter.execute(
            f"n8n.update_{kind}_instance_policy",
            {"rules": [RULE], "defaultAction": "delegate", "version": 3},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{base}/instance")
        assert kwargs["json"] == {
            "rules": [RULE],
            "defaultAction": "delegate",
            "version": 3,
        }

        adapter.execute(f"n8n.get_{kind}_project_policy", {"project_id": "p1"}, CREDS)
        assert _call(session)[:2] == ("GET", f"{base}/projects/p1")

        adapter.execute(
            f"n8n.update_{kind}_project_policy",
            {"project_id": "p1", "rules": [], "defaultAction": "deny", "version": 0},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{base}/projects/p1")
        assert kwargs["json"] == {"rules": [], "defaultAction": "deny", "version": 0}

    def test_policy_documents(self, kind, path):
        doc = {"id": "pol_1", "kind": kind, "rules": [RULE], "version": 1}
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": [doc], "nextCursor": None}),
                FakeResponse(201, json_body={"policy": doc, "warnings": []}),
                FakeResponse(200, json_body=doc),
                FakeResponse(200, json_body={"policy": doc, "warnings": []}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        base = f"{API_BASE}{path}/policies"

        result = adapter.execute(f"n8n.list_{kind}_policies", {"limit": 10}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["params"]) == ("GET", base, {"limit": "10"})
        assert result == {"data": [doc], "nextCursor": None}

        adapter.execute(
            f"n8n.create_{kind}_policy",
            {"rules": [{**RULE, "extra": "dropped"}], "idempotency_key": "k3"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == ("POST", base, {"rules": [RULE]})
        assert kwargs["headers"]["Idempotency-Key"] == "k3"

        assert (
            adapter.execute(f"n8n.get_{kind}_policy", {"policy_id": "pol_1"}, CREDS)
            == doc
        )
        assert _call(session)[:2] == ("GET", f"{base}/pol_1")

        adapter.execute(
            f"n8n.update_{kind}_policy",
            {"policy_id": "pol_1", "rules": [RULE], "version": 1},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{base}/pol_1")
        assert kwargs["json"] == {"rules": [RULE], "version": 1}

        result = adapter.execute(
            f"n8n.delete_{kind}_policy", {"policy_id": "pol_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{base}/pol_1")
        assert result == {"id": "pol_1"}

    def test_attachments(self, kind, path):
        attached = {
            "attachments": [
                {"policyId": "pol_1", "rules": [RULE], "priority": 0, "isFloor": False}
            ],
            "version": 4,
        }
        session = fake_session([FakeResponse(200, json_body=attached)] * 2)
        adapter = _adapter_with(session)
        base = f"{API_BASE}{path}/scopes/s1/attachments"

        assert (
            adapter.execute(
                f"n8n.get_{kind}_policy_attachments", {"scope_id": "s1"}, CREDS
            )
            == attached
        )
        assert _call(session)[:2] == ("GET", base)

        adapter.execute(
            f"n8n.replace_{kind}_policy_attachments",
            {
                "scope_id": "s1",
                "attachments": [{"policyId": "pol_1", "priority": 0, "isFloor": True}],
                "version": 4,
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", base)
        assert kwargs["json"] == {
            "attachments": [{"policyId": "pol_1", "priority": 0, "isFloor": True}],
            "version": 4,
        }

    def test_rules_required(self, kind, path):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(f"n8n.create_{kind}_policy", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---- Promotions -------------------------------------------------------------


PROVIDER_ROW = {
    "id": "prov_1",
    "name": "GitLab",
    "type": "gitlab",
    "authType": "token",
    "config": {"schemaVersion": 1, "baseUrl": "https://gitlab.example.com"},
}


class TestPromotionProviders:
    base = f"{API_BASE}/promotions/providers"

    def test_create_token_provider(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "provider": {**PROVIDER_ROW, "auth": {"password": "glpat"}},
                        "publicKey": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_promotion_provider",
            {
                "name": "GitLab",
                "type": "gitlab",
                "authType": "token",
                "token": "glpat",
                "baseUrl": "https://gitlab.example.com",
                "idempotency_key": "k4",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.base)
        assert kwargs["json"] == {
            "name": "GitLab",
            "type": "gitlab",
            "auth": {"authType": "token", "password": "glpat"},
            "config": {"schemaVersion": 1, "baseUrl": "https://gitlab.example.com"},
        }
        assert kwargs["headers"]["Idempotency-Key"] == "k4"
        assert result["provider"] == PROVIDER_ROW
        assert result["publicKey"] is None

    def test_create_ssh_provider(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"provider": {}, "publicKey": "ssh-ed25519 AAA"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.create_promotion_provider",
            {"name": "Git", "type": "git", "authType": "ssh-key", "keyType": "rsa"},
            CREDS,
        )
        assert _call(session)[2]["json"] == {
            "name": "Git",
            "type": "git",
            "auth": {"authType": "ssh-key", "keyType": "rsa"},
        }
        assert result["publicKey"] == "ssh-ed25519 AAA"

    def test_token_auth_requires_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.create_promotion_provider",
                {"name": "Git", "type": "git", "authType": "token"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_drops_auth(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{**PROVIDER_ROW, "auth": {"password": "glpat"}}],
                        "nextCursor": "c2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("n8n.list_promotion_providers", {"limit": 10}, CREDS)
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", self.base)
        assert kwargs["params"] == {"limit": "10"}
        assert result == {"data": [PROVIDER_ROW], "nextCursor": "c2"}

    def test_get_update_delete(self):
        leaked = {"auth": {"password": "glpat"}}
        session = fake_session(
            [
                FakeResponse(200, json_body={**PROVIDER_ROW, **leaked}),
                FakeResponse(
                    200, json_body={**PROVIDER_ROW, **leaked, "name": "Renamed"}
                ),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        assert (
            adapter.execute(
                "n8n.get_promotion_provider", {"provider_id": "prov_1"}, CREDS
            )
            == PROVIDER_ROW
        )
        assert _call(session)[:2] == ("GET", f"{self.base}/prov_1")

        updated = adapter.execute(
            "n8n.update_promotion_provider",
            {
                "provider_id": "prov_1",
                "name": "Renamed",
                "authType": "token",
                "token": "new",
                "baseUrl": "https://git.example.com",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.base}/prov_1")
        assert kwargs["json"] == {
            "name": "Renamed",
            "auth": {"authType": "token", "password": "new"},
            "config": {"schemaVersion": 1, "baseUrl": "https://git.example.com"},
        }
        assert updated == {**PROVIDER_ROW, "name": "Renamed"}

        result = adapter.execute(
            "n8n.delete_promotion_provider", {"provider_id": "prov_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{self.base}/prov_1")
        assert result == {"id": "prov_1"}

    def test_update_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.update_promotion_provider", {"provider_id": "prov_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_repositories_and_branches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"fullPath": "team/flows"}],
                        "nextCursor": None,
                    },
                ),
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"name": "main", "isDefault": True}],
                        "nextCursor": "n",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_promotion_repositories",
            {"provider_id": "prov_1", "search": "flows", "limit": 20},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{self.base}/prov_1/repositories")
        assert kwargs["params"] == {"limit": "20", "search": "flows"}
        assert result["data"] == [{"fullPath": "team/flows"}]

        result = adapter.execute(
            "n8n.list_promotion_branches",
            {"provider_id": "prov_1", "repository_id": "team/flows"},
            CREDS,
        )
        assert _call(session)[:2] == (
            "GET",
            f"{self.base}/prov_1/repositories/team%2Fflows/branches",
        )
        assert result["nextCursor"] == "n"


class TestPromotionConnections:
    base = f"{API_BASE}/promotions/connections"

    def test_create_with_configs(self):
        session = fake_session([FakeResponse(201, json_body={"id": "conn_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.create_promotion_connection",
            {
                "name": "Prod",
                "scope": "instance",
                "providerId": "prov_1",
                "remoteUrl": "https://gitlab.example.com/team/flows.git",
                "configs": {
                    "apply": {"branchName": "main"},
                    "promote": {
                        "name": "Ship",
                        "baseBranchName": "main",
                        "createBranchOnPromotion": False,
                    },
                },
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", self.base)
        assert kwargs["json"] == {
            "name": "Prod",
            "scope": "instance",
            "providerId": "prov_1",
            "target": {
                "schemaVersion": 1,
                "remoteUrl": "https://gitlab.example.com/team/flows.git",
            },
            "configs": {
                "apply": {"settings": {"schemaVersion": 1, "branchName": "main"}},
                "promote": {
                    "name": "Ship",
                    "settings": {
                        "schemaVersion": 1,
                        "baseBranchName": "main",
                        "createBranchOnPromotion": False,
                    },
                },
            },
        }

    def test_list_get_update_delete(self):
        row = {"id": "conn_1", "name": "Prod"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"data": [row], "nextCursor": None}),
                FakeResponse(200, json_body=row),
                FakeResponse(200, json_body=row),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_promotion_connections",
            {"scope": "projects", "providerId": "prov_1"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", self.base)
        assert kwargs["params"] == {"scope": "projects", "providerId": "prov_1"}
        assert result["data"] == [row]

        adapter.execute(
            "n8n.get_promotion_connection", {"connection_id": "conn_1"}, CREDS
        )
        assert _call(session)[:2] == ("GET", f"{self.base}/conn_1")

        adapter.execute(
            "n8n.update_promotion_connection",
            {"connection_id": "conn_1", "remoteUrl": "git@example.com:t/f.git"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.base}/conn_1")
        assert kwargs["json"] == {
            "target": {"schemaVersion": 1, "remoteUrl": "git@example.com:t/f.git"}
        }

        result = adapter.execute(
            "n8n.delete_promotion_connection", {"connection_id": "conn_1"}, CREDS
        )
        assert _call(session)[:2] == ("DELETE", f"{self.base}/conn_1")
        assert result == {"id": "conn_1"}

    def test_configs(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "cfg_a"}),
                FakeResponse(200, json_body={"id": "cfg_p"}),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "n8n.set_promotion_apply_config",
            {"connection_id": "conn_1", "branchName": "release"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.base}/conn_1/configs/apply")
        assert kwargs["json"] == {
            "settings": {"schemaVersion": 1, "branchName": "release"}
        }

        adapter.execute(
            "n8n.set_promotion_promote_config",
            {
                "connection_id": "conn_1",
                "name": "Ship",
                "baseBranchName": "main",
                "createBranchOnPromotion": True,
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{self.base}/conn_1/configs/promote")
        assert kwargs["json"] == {
            "name": "Ship",
            "settings": {
                "schemaVersion": 1,
                "baseBranchName": "main",
                "createBranchOnPromotion": True,
            },
        }

        result = adapter.execute(
            "n8n.delete_promotion_config",
            {"connection_id": "conn_1", "direction": "apply"},
            CREDS,
        )
        assert _call(session)[:2] == ("DELETE", f"{self.base}/conn_1/configs/apply")
        assert result == {"connectionId": "conn_1", "direction": "apply"}

    def test_checkouts(self):
        checkout = {"hasCheckout": True, "matchesConfig": True}
        session = fake_session([FakeResponse(200, json_body=checkout)] * 2)
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.clone_promotion_checkout",
            {
                "connection_id": "conn_1",
                "direction": "promote",
                "idempotency_key": "k5",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.base}/conn_1/promote/clone")
        assert kwargs["headers"]["Idempotency-Key"] == "k5"
        assert result == checkout

        adapter.execute(
            "n8n.disconnect_promotion_checkout",
            {"connection_id": "conn_1", "direction": "apply"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{self.base}/conn_1/apply/disconnect")
        assert "Idempotency-Key" not in kwargs["headers"]

    def test_direction_is_validated(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.clone_promotion_checkout",
                {"connection_id": "conn_1", "direction": "../projects"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_projects(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"projectIds": ["p1"]}),
                FakeResponse(
                    200, json_body={"projectId": "p2", "connectionId": "conn_1"}
                ),
                FakeResponse(204),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "n8n.list_promotion_connection_projects", {"connection_id": "conn_1"}, CREDS
        )
        assert _call(session)[:2] == ("GET", f"{self.base}/conn_1/projects")
        assert result == {"projectIds": ["p1"]}

        result = adapter.execute(
            "n8n.link_promotion_project",
            {"connection_id": "conn_1", "project_id": "p2"},
            CREDS,
        )
        assert _call(session)[:2] == ("POST", f"{self.base}/conn_1/projects/p2")
        assert result == {"projectId": "p2", "connectionId": "conn_1"}

        result = adapter.execute(
            "n8n.unlink_promotion_project",
            {"connection_id": "conn_1", "project_id": "p2"},
            CREDS,
        )
        assert _call(session)[:2] == ("DELETE", f"{self.base}/conn_1/projects/p2")
        assert result == {"connectionId": "conn_1", "projectId": "p2"}


SOURCE = {"configId": "cfg_a", "branchName": "main", "commitSha": "a" * 40}


class TestPromotionOperations:
    def test_instance_package(self):
        applied = {"status": "blocked", "configId": "cfg_a", "git": {}}
        session = fake_session(
            [
                FakeResponse(200, json_body={"git": {"branchName": "main"}}),
                FakeResponse(200, json_body=applied),
                FakeResponse(200, json_body={**applied, "status": "applied"}),
            ]
        )
        adapter = _adapter_with(session)
        base = f"{API_BASE}/promotions/connections/conn_1"

        adapter.execute(
            "n8n.promote_package",
            {"connection_id": "conn_1", "commitMessage": "Release", "force": False},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{base}/promote")
        assert kwargs["json"] == {"commitMessage": "Release", "force": False}

        result = adapter.execute(
            "n8n.apply_package",
            {"connection_id": "conn_1", "expectedSource": SOURCE},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == (
            "POST",
            f"{base}/apply",
            {"expectedSource": SOURCE},
        )
        assert result["status"] == "blocked"

        result = adapter.execute(
            "n8n.continue_apply_package",
            {
                "connection_id": "conn_1",
                "expectedSource": SOURCE,
                "confirmDestructiveChanges": True,
                "idempotency_key": "k6",
            },
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{base}/apply/continue")
        assert kwargs["json"] == {
            "expectedSource": SOURCE,
            "confirmDestructiveChanges": True,
        }
        assert kwargs["headers"]["Idempotency-Key"] == "k6"
        assert result["status"] == "applied"

    def test_continue_requires_expected_source(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "n8n.continue_apply_package", {"connection_id": "conn_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_project_selection(self):
        changes = {"commitSha": "a" * 40, "source": {}, "changes": [{"id": "wf_1"}]}
        session = fake_session(
            [
                FakeResponse(200, json_body=changes),
                FakeResponse(200, json_body={"counts": {}}),
                FakeResponse(200, json_body={"status": "source-changed"}),
                FakeResponse(200, json_body={"status": "applied"}),
            ]
        )
        adapter = _adapter_with(session)
        base = f"{API_BASE}/promotions/projects/p1"

        result = adapter.execute(
            "n8n.list_promotion_changes",
            {"project_id": "p1", "direction": "promote", "sort": "updatedAt"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{base}/changes/promote")
        assert kwargs["params"] == {"sort": "updatedAt"}
        assert result == changes

        adapter.execute(
            "n8n.promote_project_selection",
            {"project_id": "p1", "workflowIds": ["wf_1"], "commitMessage": "Ship"},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{base}/promote")
        assert kwargs["json"] == {"workflowIds": ["wf_1"], "commitMessage": "Ship"}

        result = adapter.execute(
            "n8n.apply_project_selection",
            {"project_id": "p1", "workflowIds": ["wf_1"]},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url, kwargs["json"]) == (
            "POST",
            f"{base}/apply",
            {"workflowIds": ["wf_1"]},
        )
        assert result == {"status": "source-changed"}

        adapter.execute(
            "n8n.continue_apply_project_selection",
            {"project_id": "p1", "workflowIds": ["wf_1"], "expectedSource": SOURCE},
            CREDS,
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{base}/apply/continue")
        assert kwargs["json"] == {"workflowIds": ["wf_1"], "expectedSource": SOURCE}


# ---- Error handling --------------------------------------------------------


class TestErrorHandling:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, text="public API disabled")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.list_workflows", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.get_workflow", {"workflow_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429, text="rate limited")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.list_workflows", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_upstream_error(self):
        session = fake_session([FakeResponse(500, text="boom")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.list_workflows", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("n8n.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---- Capability declarations ----------------------------------------------


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cap["capability_id"]

    def test_capability_ids_are_unique(self):
        ids = [cap["capability_id"] for cap in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_enum_sources_exist(self):
        ids = {cap["capability_id"] for cap in CAPABILITIES}
        for cap in CAPABILITIES:
            for node in _walk(cap["parameter_schema"]):
                target = node.get("x-enum-from")
                if target:
                    assert target in ids, (cap["capability_id"], target)

    def test_param_descriptions_are_ui_copy(self):
        for cap in CAPABILITIES:
            for node in _walk(cap["parameter_schema"].get("properties", {})):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cap["capability_id"], desc)
                    assert "\u2014" not in desc and "\u2013" not in desc, desc
