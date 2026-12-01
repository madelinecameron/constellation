"""Tests for the Zapier NLA adapter."""

import pytest

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, NLAHTTPClient, ZapierNLAAdapter
from capabilities import CAPABILITIES


CREDS = {"api_key": "test-api-key"}


def _adapter_with(session) -> ZapierNLAAdapter:
    adapter = ZapierNLAAdapter()
    bound = session
    adapter._http_factory = lambda session=None: NLAHTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


class TestListActions:
    def test_returns_actions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "id": "action_1",
                                "description": "Send Gmail Email",
                                "params": {
                                    "to": "string",
                                    "subject": "string",
                                    "body": "string",
                                },
                            },
                            {
                                "id": "action_2",
                                "description": "Send Slack Message",
                                "params": {"channel": "string", "text": "string"},
                            },
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute("zapier_nla.list_actions", {}, CREDS)

        assert len(result["actions"]) == 2
        assert result["actions"][0]["id"] == "action_1"
        assert result["actions"][0]["description"] == "Send Gmail Email"
        assert result["actions"][1]["id"] == "action_2"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["X-API-Key"] == "test-api-key"

    def test_empty_actions(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)

        result = adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert result["actions"] == []


class TestExecuteAction:
    def test_execute_action_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "status": "success",
                        "result": {"message_id": "msg123"},
                        "action_used": "Gmail: Send Email",
                        "input_params": {"to": "bob@example.com", "subject": "Hello"},
                        "review_url": "https://nla.zapier.com/review/abc",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "zapier_nla.execute_action",
            {"action_id": "action_1", "instructions": "Send an email to bob"},
            CREDS,
        )

        assert result["status"] == "success"
        assert result["action_id"] == "action_1"
        assert result["result"]["message_id"] == "msg123"
        assert result["action_used"] == "Gmail: Send Email"

    def test_execute_missing_action_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zapier_nla.execute_action",
                {"instructions": "do something"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_execute_action_id_cannot_traverse(self):
        session = fake_session([FakeResponse(200, json_body={"status": "success"})])
        _adapter_with(session).execute(
            "zapier_nla.execute_action",
            {"action_id": "allowed/../other", "instructions": "go"},
            CREDS,
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/exposed/allowed%2F..%2Fother/execute/"

    @pytest.mark.parametrize("action_id", ["..", "."])
    def test_execute_action_rejects_dot_segment(self, action_id):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "zapier_nla.execute_action",
                {"action_id": action_id, "instructions": "go"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_execute_missing_instructions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zapier_nla.execute_action",
                {"action_id": "action_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestPreviewAction:
    def test_preview_action_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "input_params": {"to": "bob@example.com", "subject": "Hello"},
                        "review_url": "https://nla.zapier.com/review/abc",
                        "action_used": "Gmail: Send Email",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "zapier_nla.preview_action",
            {"action_id": "action_1", "instructions": "Send an email to bob"},
            CREDS,
        )

        assert result["status"] == "preview"
        assert result["action_id"] == "action_1"
        assert result["input_params"]["to"] == "bob@example.com"

    def test_preview_sends_preview_only_flag(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "input_params": {},
                        "review_url": "",
                        "action_used": "",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        adapter.execute(
            "zapier_nla.preview_action",
            {"action_id": "action_1", "instructions": "test"},
            CREDS,
        )

        call_kwargs = session.request.call_args.kwargs
        assert call_kwargs["json"]["preview_only"] is True


class TestGetExecutionLog:
    def test_get_execution_log_success(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "log_123",
                        "action_used": "Gmail: Send Email",
                        "input_params": {"to": "bob@example.com"},
                        "result": {"message_id": "msg123"},
                        "status": "success",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)

        result = adapter.execute(
            "zapier_nla.get_execution_log",
            {"execution_log_id": "log_123"},
            CREDS,
        )

        assert result["id"] == "log_123"
        assert result["status"] == "success"

    def test_missing_execution_log_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zapier_nla.get_execution_log",
                {},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestErrorHandling:
    def test_401_raises_invalid_token(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        session = fake_session([FakeResponse(403, text="forbidden")])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404, text="not found")])
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429; supply enough responses to exhaust retries.
        session = fake_session([FakeResponse(429, text="rate limited")] * 4)
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream_error(self):
        session = fake_session([FakeResponse(500, text="server error")] * 4)
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_redirect_to_mcp_is_terminal_and_not_followed(self):
        session = fake_session(
            [
                FakeResponse(
                    301,
                    text="",
                    headers={"Location": "https://mcp.zapier.com/"},
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert "shut down" in exc.value.message
        assert "https://mcp.zapier.com/" in exc.value.message
        assert session.request.call_count == 1
        assert session.request.call_args.kwargs["allow_redirects"] is False

    def test_execute_redirect_is_not_followed(self):
        session = fake_session(
            [
                FakeResponse(
                    301,
                    text="",
                    headers={"Location": "https://mcp.zapier.com/"},
                )
            ]
        )
        adapter = _adapter_with(session)

        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "zapier_nla.execute_action",
                {"action_id": "action_1", "instructions": "Send an email"},
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1
        method, url = session.request.call_args.args
        assert method == "POST"
        assert url == f"{API_BASE}/exposed/action_1/execute/"
        assert session.request.call_args.kwargs["allow_redirects"] is False

    def test_missing_api_key(self):
        adapter = ZapierNLAAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.list_actions", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_unknown_capability(self):
        adapter = ZapierNLAAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("zapier_nla.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_issues_one_list_actions_request(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "zapier_nla.list_actions"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url == f"{API_BASE}/exposed/"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "zapier_nla.list_actions"
        )
        assert not cap.get("destructive", False)
