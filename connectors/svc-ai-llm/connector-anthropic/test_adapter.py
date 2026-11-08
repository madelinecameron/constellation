"""Tests for the Anthropic adapter."""

import base64
import json

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import ANTHROPIC_VERSION, API_BASE, AnthropicAdapter


CREDS = {"api_key": "sk-ant-test"}


def _adapter_with(session) -> AnthropicAdapter:
    adapter = AnthropicAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


# ---- HTTP error mapping ----------------------------------------------------


class TestHTTPErrorMapping:
    def test_401_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad key"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(403, json_body={"error": {"message": "denied"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "missing"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_model", {"model_id": "claude-nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429 by default (max_retries=3); supply 4 responses.
        session = fake_session(
            [FakeResponse(429, json_body={"error": {"message": "slow"}})] * 4
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        session = fake_session(
            [FakeResponse(500, json_body={"error": {"message": "boom"}})] * 4
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_400_raises_bad_request(self):
        session = fake_session(
            [FakeResponse(400, json_body={"error": {"message": "bad model"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_api_key_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.list_models", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---- Auth headers ----------------------------------------------------------


class TestAuthHeaders:
    def test_sends_x_api_key_and_version(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("anthropic.list_models", {}, CREDS)

        headers = session.request.call_args.kwargs["headers"]
        assert headers["x-api-key"] == "sk-ant-test"
        assert headers["anthropic-version"] == ANTHROPIC_VERSION
        assert headers["content-type"] == "application/json"
        # Must NOT use Bearer auth.
        assert "Authorization" not in headers

    def test_accepts_access_token_alias(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("anthropic.list_models", {}, {"access_token": "alt-key"})

        headers = session.request.call_args.kwargs["headers"]
        assert headers["x-api-key"] == "alt-key"

    def test_version_is_pinned(self):
        assert ANTHROPIC_VERSION == "2023-06-01"


# ---- list_models / get_model ----------------------------------------------


class TestListModels:
    def test_returns_models(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"id": "claude-opus-4-7", "type": "model"},
                            {"id": "claude-sonnet-4-6", "type": "model"},
                            {"id": "claude-haiku-4-5-20251001", "type": "model"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("anthropic.list_models", {}, CREDS)
        assert len(result["models"]) == 3
        assert result["models"][0]["id"] == "claude-opus-4-7"

    def test_forwards_pagination_params(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "anthropic.list_models",
            {"limit": 50, "after_id": "claude-x"},
            CREDS,
        )
        params = session.request.call_args.kwargs.get("params")
        assert params == {"limit": 50, "after_id": "claude-x"}


class TestGetModel:
    def test_returns_model(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "claude-opus-4-7", "type": "model"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "anthropic.get_model", {"model_id": "claude-opus-4-7"}, CREDS
        )
        assert result["id"] == "claude-opus-4-7"

    def test_missing_model_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_model", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---- create_message --------------------------------------------------------


class TestCreateMessage:
    def test_creates_message(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "msg_1",
                        "role": "assistant",
                        "content": [{"type": "text", "text": "hi"}],
                        "model": "claude-haiku-4-5-20251001",
                        "stop_reason": "end_turn",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "anthropic.create_message",
            {
                "model": "claude-haiku-4-5-20251001",
                "messages": [{"role": "user", "content": "say hi"}],
                "max_tokens": 64,
                "temperature": 0.5,
                "system": "be terse",
            },
            CREDS,
        )

        assert result["id"] == "msg_1"
        body = session.request.call_args.kwargs["json"]
        assert body["model"] == "claude-haiku-4-5-20251001"
        assert body["max_tokens"] == 64
        assert body["temperature"] == 0.5
        assert body["system"] == "be terse"
        # Streaming is forced off in v1.
        assert body["stream"] is False

    def test_forwards_tools_and_stop_sequences(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x", "content": []})]
        )
        adapter = _adapter_with(session)
        tools = [{"name": "lookup", "input_schema": {"type": "object"}}]
        adapter.execute(
            "anthropic.create_message",
            {
                "model": "claude-opus-4-7",
                "messages": [{"role": "user", "content": "x"}],
                "max_tokens": 32,
                "tools": tools,
                "tool_choice": {"type": "auto"},
                "stop_sequences": ["STOP"],
                "metadata": {"user_id": "u1"},
            },
            CREDS,
        )

        body = session.request.call_args.kwargs["json"]
        assert body["tools"] == tools
        assert body["tool_choice"] == {"type": "auto"}
        assert body["stop_sequences"] == ["STOP"]
        assert body["metadata"] == {"user_id": "u1"}

    def test_forwards_thinking_output_and_tier(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        _adapter_with(session).execute(
            "anthropic.create_message",
            {
                "model": "claude-opus-5-5",
                "messages": [{"role": "user", "content": "x"}],
                "max_tokens": 2048,
                "thinking": {"type": "adaptive"},
                "output_config": {"effort": "high"},
                "service_tier": "standard_only",
                "inference_geo": "us",
                "container": "container_1",
                "cache_control": {"type": "ephemeral"},
                "speed": "fast",
                "diagnostics": {"previous_message_id": "msg_0"},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/messages"
        body = call.kwargs["json"]
        assert body["thinking"] == {"type": "adaptive"}
        assert body["output_config"] == {"effort": "high"}
        assert body["service_tier"] == "standard_only"
        assert body["inference_geo"] == "us"
        assert body["container"] == "container_1"
        assert body["cache_control"] == {"type": "ephemeral"}
        assert body["speed"] == "fast"
        assert body["diagnostics"] == {"previous_message_id": "msg_0"}
        assert "anthropic-beta" not in call.kwargs["headers"]

    def test_betas_and_user_profile_headers(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        servers = [{"type": "url", "name": "crm", "url": "https://mcp.example.com"}]
        _adapter_with(session).execute(
            "anthropic.create_message",
            {
                "model": "claude-opus-5-5",
                "messages": [{"role": "user", "content": "x"}],
                "max_tokens": 16,
                "mcp_servers": servers,
                "betas": ["mcp-client-2025-11-20", "context-1m-2025-08-07"],
                "user_profile_id": "uprof_1",
            },
            CREDS,
        )
        call = session.request.call_args
        headers = call.kwargs["headers"]
        assert (
            headers["anthropic-beta"] == "mcp-client-2025-11-20,context-1m-2025-08-07"
        )
        assert headers["anthropic-user-profile-id"] == "uprof_1"
        assert call.kwargs["json"]["mcp_servers"] == servers
        assert "betas" not in call.kwargs["json"]
        assert "user_profile_id" not in call.kwargs["json"]

    @pytest.mark.parametrize(
        "betas", [["bad\r\nx-evil: 1"], ["files-api"], "context-1m-2025-08-07", [7]]
    )
    def test_rejects_bad_betas(self, betas):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_message",
                {
                    "model": "claude-opus-5-5",
                    "messages": [{"role": "user", "content": "x"}],
                    "max_tokens": 16,
                    "betas": betas,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bad_user_profile_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_message",
                {
                    "model": "claude-opus-5-5",
                    "messages": [{"role": "user", "content": "x"}],
                    "max_tokens": 16,
                    "user_profile_id": "uprof_1\r\nx: y",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_max_tokens(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_message",
                {
                    "model": "claude-opus-4-7",
                    "messages": [{"role": "user", "content": "x"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_messages(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_message",
                {"model": "claude-opus-4-7", "max_tokens": 16},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ---- count_tokens ----------------------------------------------------------


class TestCountTokens:
    def test_counts_tokens(self):
        session = fake_session([FakeResponse(200, json_body={"input_tokens": 42})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "anthropic.count_tokens",
            {
                "model": "claude-opus-4-7",
                "messages": [{"role": "user", "content": "hello"}],
                "system": "be helpful",
            },
            CREDS,
        )
        assert result["input_tokens"] == 42

        body = session.request.call_args.kwargs["json"]
        assert "max_tokens" not in body
        assert "stream" not in body
        assert body["system"] == "be helpful"

    def test_forwards_thinking_and_betas(self):
        session = fake_session([FakeResponse(200, json_body={"input_tokens": 9})])
        _adapter_with(session).execute(
            "anthropic.count_tokens",
            {
                "model": "claude-opus-5-5",
                "messages": [{"role": "user", "content": "hello"}],
                "thinking": {"type": "enabled", "budget_tokens": 2048},
                "output_config": {"effort": "low"},
                "betas": ["context-management-2025-06-27"],
                "context_management": {"edits": []},
                "service_tier": "auto",
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/messages/count_tokens"
        body = call.kwargs["json"]
        assert body["thinking"] == {"type": "enabled", "budget_tokens": 2048}
        assert body["output_config"] == {"effort": "low"}
        assert body["context_management"] == {"edits": []}
        assert "service_tier" not in body
        assert call.kwargs["headers"]["anthropic-beta"] == (
            "context-management-2025-06-27"
        )

    def test_missing_messages(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.count_tokens", {"model": "claude-opus-4-7"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- message batches -------------------------------------------------------


class TestMessageBatch:
    def test_creates_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "msgbatch_01",
                        "processing_status": "in_progress",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        requests_list = [
            {
                "custom_id": "req-1",
                "params": {
                    "model": "claude-haiku-4-5-20251001",
                    "messages": [{"role": "user", "content": "hi"}],
                    "max_tokens": 8,
                },
            }
        ]
        result = adapter.execute(
            "anthropic.create_message_batch", {"requests": requests_list}, CREDS
        )
        assert result["id"] == "msgbatch_01"
        body = session.request.call_args.kwargs["json"]
        assert body == {"requests": requests_list}

    def test_create_batch_requires_non_empty_requests(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.create_message_batch", {"requests": []}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_batch(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "msgbatch_01", "processing_status": "ended"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "anthropic.get_message_batch", {"batch_id": "msgbatch_01"}, CREDS
        )
        assert result["processing_status"] == "ended"

    def test_get_batch_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_message_batch", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# ---- route-table capabilities ----------------------------------------------

MA = "managed-agents-2026-04-01"
MEM = "agent-memory-2026-07-22"
DREAM = "dreaming-2026-04-21"
TUNNELS = "mcp-tunnels-2026-06-22"

# (capability, params, expected method, expected path, expected query, expected body, beta)
ROUTE_CASES = [
    (
        "anthropic.list_message_batches",
        {"limit": 5, "after_id": "msgbatch_0"},
        "GET",
        "/messages/batches",
        {"limit": 5, "after_id": "msgbatch_0"},
        None,
        None,
    ),
    (
        "anthropic.cancel_message_batch",
        {"batch_id": "msgbatch_1"},
        "POST",
        "/messages/batches/msgbatch_1/cancel",
        None,
        {},
        None,
    ),
    (
        "anthropic.delete_message_batch",
        {"batch_id": "msgbatch_1"},
        "DELETE",
        "/messages/batches/msgbatch_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.list_files",
        {"limit": 10, "page": "page_x", "scope_id": "sesn_1"},
        "GET",
        "/files",
        {"limit": 10, "page": "page_x", "scope_id": "sesn_1"},
        None,
        None,
    ),
    (
        "anthropic.get_file",
        {"file_id": "file_1"},
        "GET",
        "/files/file_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.delete_file",
        {"file_id": "file_1"},
        "DELETE",
        "/files/file_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.list_skills",
        {"source": "custom"},
        "GET",
        "/skills",
        {"source": "custom"},
        None,
        None,
    ),
    (
        "anthropic.get_skill",
        {"skill_id": "skill_1"},
        "GET",
        "/skills/skill_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.delete_skill",
        {"skill_id": "skill_1"},
        "DELETE",
        "/skills/skill_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.list_skill_versions",
        {"skill_id": "skill_1", "limit": 3},
        "GET",
        "/skills/skill_1/versions",
        {"limit": 3},
        None,
        None,
    ),
    (
        "anthropic.get_skill_version",
        {"skill_id": "skill_1", "version": "skver_2"},
        "GET",
        "/skills/skill_1/versions/skver_2",
        None,
        None,
        None,
    ),
    (
        "anthropic.delete_skill_version",
        {"skill_id": "skill_1", "version": "skver_2"},
        "DELETE",
        "/skills/skill_1/versions/skver_2",
        None,
        None,
        None,
    ),
    (
        "anthropic.list_agents",
        {"include_archived": True, "created_at_gte": "2026-01-01T00:00:00Z"},
        "GET",
        "/agents",
        {"include_archived": "true", "created_at[gte]": "2026-01-01T00:00:00Z"},
        None,
        MA,
    ),
    (
        "anthropic.get_agent",
        {"agent_id": "agent_1", "version": 3},
        "GET",
        "/agents/agent_1",
        {"version": 3},
        None,
        MA,
    ),
    (
        "anthropic.create_agent",
        {"name": "Helper", "model": "claude-opus-5-5", "system": "be brief"},
        "POST",
        "/agents",
        None,
        {"name": "Helper", "model": "claude-opus-5-5", "system": "be brief"},
        MA,
    ),
    (
        "anthropic.update_agent",
        {"agent_id": "agent_1", "version": 2, "description": "new"},
        "POST",
        "/agents/agent_1",
        None,
        {"version": 2, "description": "new"},
        MA,
    ),
    (
        "anthropic.archive_agent",
        {"agent_id": "agent_1"},
        "POST",
        "/agents/agent_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_agent_versions",
        {"agent_id": "agent_1"},
        "GET",
        "/agents/agent_1/versions",
        None,
        None,
        MA,
    ),
    ("anthropic.list_environments", {}, "GET", "/environments", None, None, MA),
    (
        "anthropic.get_environment",
        {"environment_id": "env_1"},
        "GET",
        "/environments/env_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.create_environment",
        {"name": "sandbox", "config": {"type": "cloud"}},
        "POST",
        "/environments",
        None,
        {"name": "sandbox", "config": {"type": "cloud"}},
        MA,
    ),
    (
        "anthropic.update_environment",
        {"environment_id": "env_1", "description": "d"},
        "POST",
        "/environments/env_1",
        None,
        {"description": "d"},
        MA,
    ),
    (
        "anthropic.delete_environment",
        {"environment_id": "env_1"},
        "DELETE",
        "/environments/env_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.archive_environment",
        {"environment_id": "env_1"},
        "POST",
        "/environments/env_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.get_environment_work_stats",
        {"environment_id": "env_1"},
        "GET",
        "/environments/env_1/work/stats",
        None,
        None,
        MA,
    ),
    (
        "anthropic.stop_environment_work",
        {"environment_id": "env_1", "work_id": "work_9"},
        "POST",
        "/environments/env_1/work/work_9/stop",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_environment_work",
        {"environment_id": "env_1", "limit": 10},
        "GET",
        "/environments/env_1/work",
        {"limit": 10},
        None,
        MA,
    ),
    (
        "anthropic.get_environment_work",
        {"environment_id": "env_1", "work_id": "work_9"},
        "GET",
        "/environments/env_1/work/work_9",
        None,
        None,
        MA,
    ),
    (
        "anthropic.update_environment_work",
        {"environment_id": "env_1", "work_id": "work_9", "metadata": {"k": None}},
        "POST",
        "/environments/env_1/work/work_9",
        None,
        {"metadata": {"k": None}},
        MA,
    ),
    (
        "anthropic.list_sessions",
        {"agent_id": "agent_1", "statuses": ["idle", "running"], "order": "asc"},
        "GET",
        "/sessions",
        {"agent_id": "agent_1", "statuses": ["idle", "running"], "order": "asc"},
        None,
        MA,
    ),
    (
        "anthropic.get_session",
        {"session_id": "sesn_1"},
        "GET",
        "/sessions/sesn_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.create_session",
        {"agent": "agent_1", "environment_id": "env_1", "title": "t"},
        "POST",
        "/sessions",
        None,
        {"agent": "agent_1", "environment_id": "env_1", "title": "t"},
        MA,
    ),
    (
        "anthropic.update_session",
        {"session_id": "sesn_1", "title": "renamed", "vault_ids": ["vlt_1"]},
        "POST",
        "/sessions/sesn_1",
        None,
        {"title": "renamed", "vault_ids": ["vlt_1"]},
        MA,
    ),
    (
        "anthropic.delete_session",
        {"session_id": "sesn_1"},
        "DELETE",
        "/sessions/sesn_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.archive_session",
        {"session_id": "sesn_1"},
        "POST",
        "/sessions/sesn_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_session_events",
        {
            "session_id": "sesn_1",
            "limit": 50,
            "types": ["agent.message"],
            "created_at_gt": "2026-10-01T00:00:00Z",
        },
        "GET",
        "/sessions/sesn_1/events",
        {
            "limit": 50,
            "types": ["agent.message"],
            "created_at[gt]": "2026-10-01T00:00:00Z",
        },
        None,
        MA,
    ),
    (
        "anthropic.send_session_events",
        {
            "session_id": "sesn_1",
            "events": [
                {"type": "user.message", "content": [{"type": "text", "text": "hi"}]}
            ],
        },
        "POST",
        "/sessions/sesn_1/events",
        None,
        {
            "events": [
                {"type": "user.message", "content": [{"type": "text", "text": "hi"}]}
            ]
        },
        MA,
    ),
    (
        "anthropic.list_session_threads",
        {"session_id": "sesn_1", "statuses": ["idle"]},
        "GET",
        "/sessions/sesn_1/threads",
        {"statuses": ["idle"]},
        None,
        MA,
    ),
    (
        "anthropic.get_session_thread",
        {"session_id": "sesn_1", "thread_id": "sthr_1"},
        "GET",
        "/sessions/sesn_1/threads/sthr_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.archive_session_thread",
        {"session_id": "sesn_1", "thread_id": "sthr_1"},
        "POST",
        "/sessions/sesn_1/threads/sthr_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_session_thread_events",
        {"session_id": "sesn_1", "thread_id": "sthr_1"},
        "GET",
        "/sessions/sesn_1/threads/sthr_1/events",
        None,
        None,
        MA,
    ),
    (
        "anthropic.list_session_resources",
        {"session_id": "sesn_1"},
        "GET",
        "/sessions/sesn_1/resources",
        None,
        None,
        MA,
    ),
    (
        "anthropic.get_session_resource",
        {"session_id": "sesn_1", "resource_id": "sesrsc_1"},
        "GET",
        "/sessions/sesn_1/resources/sesrsc_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.add_session_resource",
        {"session_id": "sesn_1", "type": "file", "file_id": "file_1"},
        "POST",
        "/sessions/sesn_1/resources",
        None,
        {"type": "file", "file_id": "file_1"},
        MA,
    ),
    (
        "anthropic.update_session_resource",
        {
            "session_id": "sesn_1",
            "resource_id": "sesrsc_1",
            "authorization_token": "ghp_x",
        },
        "POST",
        "/sessions/sesn_1/resources/sesrsc_1",
        None,
        {"authorization_token": "ghp_x"},
        MA,
    ),
    (
        "anthropic.delete_session_resource",
        {"session_id": "sesn_1", "resource_id": "sesrsc_1"},
        "DELETE",
        "/sessions/sesn_1/resources/sesrsc_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.create_deployment",
        {
            "name": "nightly",
            "agent": "agent_1",
            "environment_id": "env_1",
            "schedule": {"type": "cron", "expression": "0 2 * * *", "timezone": "UTC"},
            "initial_events": [{"type": "user.message", "content": "go"}],
        },
        "POST",
        "/deployments",
        None,
        {
            "name": "nightly",
            "agent": "agent_1",
            "environment_id": "env_1",
            "schedule": {"type": "cron", "expression": "0 2 * * *", "timezone": "UTC"},
            "initial_events": [{"type": "user.message", "content": "go"}],
        },
        MA,
    ),
    (
        "anthropic.update_deployment",
        {"deployment_id": "depl_1", "name": "weekly"},
        "POST",
        "/deployments/depl_1",
        None,
        {"name": "weekly"},
        MA,
    ),
    (
        "anthropic.pause_deployment",
        {"deployment_id": "depl_1"},
        "POST",
        "/deployments/depl_1/pause",
        None,
        {},
        MA,
    ),
    (
        "anthropic.unpause_deployment",
        {"deployment_id": "depl_1"},
        "POST",
        "/deployments/depl_1/unpause",
        None,
        {},
        MA,
    ),
    (
        "anthropic.archive_deployment",
        {"deployment_id": "depl_1"},
        "POST",
        "/deployments/depl_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.run_deployment",
        {"deployment_id": "depl_1"},
        "POST",
        "/deployments/depl_1/run",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_deployment_runs",
        {
            "deployment_id": "depl_1",
            "has_error": False,
            "trigger_type": "manual",
            "created_at_gte": "2026-10-01T00:00:00Z",
        },
        "GET",
        "/deployment_runs",
        {
            "deployment_id": "depl_1",
            "has_error": "false",
            "trigger_type": "manual",
            "created_at[gte]": "2026-10-01T00:00:00Z",
        },
        None,
        MA,
    ),
    (
        "anthropic.get_deployment_run",
        {"deployment_run_id": "drun_1"},
        "GET",
        "/deployment_runs/drun_1",
        None,
        None,
        MA,
    ),
    ("anthropic.list_vaults", {}, "GET", "/vaults", None, None, MA),
    (
        "anthropic.get_vault",
        {"vault_id": "vlt_1"},
        "GET",
        "/vaults/vlt_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.create_vault",
        {"display_name": "tenant-a"},
        "POST",
        "/vaults",
        None,
        {"display_name": "tenant-a"},
        MA,
    ),
    (
        "anthropic.update_vault",
        {"vault_id": "vlt_1", "metadata": {"k": "v"}},
        "POST",
        "/vaults/vlt_1",
        None,
        {"metadata": {"k": "v"}},
        MA,
    ),
    (
        "anthropic.delete_vault",
        {"vault_id": "vlt_1"},
        "DELETE",
        "/vaults/vlt_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.archive_vault",
        {"vault_id": "vlt_1"},
        "POST",
        "/vaults/vlt_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_vault_credentials",
        {"vault_id": "vlt_1"},
        "GET",
        "/vaults/vlt_1/credentials",
        None,
        None,
        MA,
    ),
    (
        "anthropic.get_vault_credential",
        {"vault_id": "vlt_1", "credential_id": "vcrd_1"},
        "GET",
        "/vaults/vlt_1/credentials/vcrd_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.create_vault_credential",
        {"vault_id": "vlt_1", "auth": {"type": "static_bearer", "token": "t"}},
        "POST",
        "/vaults/vlt_1/credentials",
        None,
        {"auth": {"type": "static_bearer", "token": "t"}},
        MA,
    ),
    (
        "anthropic.update_vault_credential",
        {"vault_id": "vlt_1", "credential_id": "vcrd_1", "display_name": "n"},
        "POST",
        "/vaults/vlt_1/credentials/vcrd_1",
        None,
        {"display_name": "n"},
        MA,
    ),
    (
        "anthropic.delete_vault_credential",
        {"vault_id": "vlt_1", "credential_id": "vcrd_1"},
        "DELETE",
        "/vaults/vlt_1/credentials/vcrd_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.archive_vault_credential",
        {"vault_id": "vlt_1", "credential_id": "vcrd_1"},
        "POST",
        "/vaults/vlt_1/credentials/vcrd_1/archive",
        None,
        {},
        MA,
    ),
    (
        "anthropic.validate_vault_credential",
        {"vault_id": "vlt_1", "credential_id": "vcrd_1"},
        "POST",
        "/vaults/vlt_1/credentials/vcrd_1/mcp_oauth_validate",
        None,
        {},
        MA,
    ),
    (
        "anthropic.list_memory_stores",
        {"include_archived": False},
        "GET",
        "/memory_stores",
        {"include_archived": "false"},
        None,
        MEM,
    ),
    (
        "anthropic.get_memory_store",
        {"memory_store_id": "memstore_1"},
        "GET",
        "/memory_stores/memstore_1",
        None,
        None,
        MEM,
    ),
    (
        "anthropic.create_memory_store",
        {"name": "prefs", "description": "user prefs"},
        "POST",
        "/memory_stores",
        None,
        {"name": "prefs", "description": "user prefs"},
        MEM,
    ),
    (
        "anthropic.update_memory_store",
        {"memory_store_id": "memstore_1", "name": "prefs2"},
        "POST",
        "/memory_stores/memstore_1",
        None,
        {"name": "prefs2"},
        MEM,
    ),
    (
        "anthropic.delete_memory_store",
        {"memory_store_id": "memstore_1"},
        "DELETE",
        "/memory_stores/memstore_1",
        None,
        None,
        MEM,
    ),
    (
        "anthropic.archive_memory_store",
        {"memory_store_id": "memstore_1"},
        "POST",
        "/memory_stores/memstore_1/archive",
        None,
        {},
        MEM,
    ),
    (
        "anthropic.list_memories",
        {"memory_store_id": "memstore_1", "path_prefix": "/notes/", "depth": 1},
        "GET",
        "/memory_stores/memstore_1/memories",
        {"path_prefix": "/notes/", "depth": 1},
        None,
        MEM,
    ),
    (
        "anthropic.get_memory",
        {"memory_store_id": "memstore_1", "memory_id": "mem_1", "view": "basic"},
        "GET",
        "/memory_stores/memstore_1/memories/mem_1",
        {"view": "basic"},
        None,
        MEM,
    ),
    (
        "anthropic.create_memory",
        {
            "memory_store_id": "memstore_1",
            "path": "/a.md",
            "content": "x",
            "view": "basic",
        },
        "POST",
        "/memory_stores/memstore_1/memories",
        {"view": "basic"},
        {"path": "/a.md", "content": "x"},
        MEM,
    ),
    (
        "anthropic.update_memory",
        {
            "memory_store_id": "memstore_1",
            "memory_id": "mem_1",
            "content": "y",
            "view": "full",
        },
        "POST",
        "/memory_stores/memstore_1/memories/mem_1",
        {"view": "full"},
        {"content": "y"},
        MEM,
    ),
    (
        "anthropic.delete_memory",
        {
            "memory_store_id": "memstore_1",
            "memory_id": "mem_1",
            "expected_content_sha256": "abc",
        },
        "DELETE",
        "/memory_stores/memstore_1/memories/mem_1",
        {"expected_content_sha256": "abc"},
        None,
        MEM,
    ),
    (
        "anthropic.list_memory_versions",
        {
            "memory_store_id": "memstore_1",
            "operation": "deleted",
            "api_key_id": "apikey_1",
            "created_at_lte": "2026-10-01T00:00:00Z",
            "view": "full",
        },
        "GET",
        "/memory_stores/memstore_1/memory_versions",
        {
            "operation": "deleted",
            "api_key_id": "apikey_1",
            "created_at[lte]": "2026-10-01T00:00:00Z",
            "view": "full",
        },
        None,
        MEM,
    ),
    (
        "anthropic.get_memory_version",
        {"memory_store_id": "memstore_1", "version_id": "memver_1"},
        "GET",
        "/memory_stores/memstore_1/memory_versions/memver_1",
        None,
        None,
        MEM,
    ),
    (
        "anthropic.redact_memory_version",
        {"memory_store_id": "memstore_1", "version_id": "memver_1"},
        "POST",
        "/memory_stores/memstore_1/memory_versions/memver_1/redact",
        None,
        {},
        MEM,
    ),
    (
        "anthropic.list_deployments",
        {"agent_id": "agent_1", "status": "paused", "created_at_gte": "2026-01-01"},
        "GET",
        "/deployments",
        {"agent_id": "agent_1", "status": "paused", "created_at[gte]": "2026-01-01"},
        None,
        MA,
    ),
    (
        "anthropic.get_deployment",
        {"deployment_id": "depl_1"},
        "GET",
        "/deployments/depl_1",
        None,
        None,
        MA,
    ),
    (
        "anthropic.list_dreams",
        {
            "statuses": ["running"],
            "include_archived": True,
            "created_at_lt": "2026-10-01T00:00:00Z",
        },
        "GET",
        "/dreams",
        {
            "statuses": ["running"],
            "include_archived": "true",
            "created_at[lt]": "2026-10-01T00:00:00Z",
        },
        None,
        DREAM,
    ),
    (
        "anthropic.get_dream",
        {"dream_id": "drm_1"},
        "GET",
        "/dreams/drm_1",
        None,
        None,
        DREAM,
    ),
    (
        "anthropic.create_dream",
        {
            "inputs": [{"type": "memory_store", "memory_store_id": "memstore_1"}],
            "model": "claude-opus-5-5",
            "instructions": "group by customer",
        },
        "POST",
        "/dreams",
        None,
        {
            "inputs": [{"type": "memory_store", "memory_store_id": "memstore_1"}],
            "model": "claude-opus-5-5",
            "instructions": "group by customer",
        },
        DREAM,
    ),
    (
        "anthropic.cancel_dream",
        {"dream_id": "drm_1"},
        "POST",
        "/dreams/drm_1/cancel",
        None,
        {},
        DREAM,
    ),
    (
        "anthropic.archive_dream",
        {"dream_id": "drm_1"},
        "POST",
        "/dreams/drm_1/archive",
        None,
        {},
        DREAM,
    ),
    (
        "anthropic.list_tunnels",
        {"limit": 50},
        "GET",
        "/tunnels",
        {"limit": 50},
        None,
        TUNNELS,
    ),
    (
        "anthropic.get_tunnel",
        {"tunnel_id": "tnl_1"},
        "GET",
        "/tunnels/tnl_1",
        None,
        None,
        TUNNELS,
    ),
    (
        "anthropic.create_tunnel",
        {"display_name": "warehouse"},
        "POST",
        "/tunnels",
        None,
        {"display_name": "warehouse"},
        TUNNELS,
    ),
    (
        "anthropic.archive_tunnel",
        {"tunnel_id": "tnl_1"},
        "POST",
        "/tunnels/tnl_1/archive",
        None,
        {},
        TUNNELS,
    ),
    (
        "anthropic.rotate_tunnel_token",
        {"tunnel_id": "tnl_1", "reason": "leaked"},
        "POST",
        "/tunnels/tnl_1/rotate_token",
        None,
        {"reason": "leaked"},
        TUNNELS,
    ),
    (
        "anthropic.list_tunnel_certificates",
        {"tunnel_id": "tnl_1", "include_archived": False},
        "GET",
        "/tunnels/tnl_1/certificates",
        {"include_archived": "false"},
        None,
        TUNNELS,
    ),
    (
        "anthropic.get_tunnel_certificate",
        {"tunnel_id": "tnl_1", "certificate_id": "tcrt_1"},
        "GET",
        "/tunnels/tnl_1/certificates/tcrt_1",
        None,
        None,
        TUNNELS,
    ),
    (
        "anthropic.create_tunnel_certificate",
        {"tunnel_id": "tnl_1", "ca_certificate_pem": "-----BEGIN CERTIFICATE-----"},
        "POST",
        "/tunnels/tnl_1/certificates",
        None,
        {"ca_certificate_pem": "-----BEGIN CERTIFICATE-----"},
        TUNNELS,
    ),
    (
        "anthropic.archive_tunnel_certificate",
        {"tunnel_id": "tnl_1", "certificate_id": "tcrt_1"},
        "POST",
        "/tunnels/tnl_1/certificates/tcrt_1/archive",
        None,
        {},
        TUNNELS,
    ),
    (
        "anthropic.list_user_profiles",
        {"order_by": "name", "enforcement_status": ["banned"]},
        "GET",
        "/user_profiles",
        {"order_by": "name", "enforcement_status": ["banned"]},
        None,
        None,
    ),
    (
        "anthropic.get_user_profile",
        {"user_profile_id": "uprof_1"},
        "GET",
        "/user_profiles/uprof_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.create_user_profile",
        {"name": "Acme", "access_type": "passthrough", "metadata": {"tier": "gold"}},
        "POST",
        "/user_profiles",
        None,
        {"name": "Acme", "access_type": "passthrough", "metadata": {"tier": "gold"}},
        None,
    ),
    (
        "anthropic.update_user_profile",
        {"user_profile_id": "uprof_1", "external_user_details": {"country": "DK"}},
        "POST",
        "/user_profiles/uprof_1",
        None,
        {"external_user_details": {"country": "DK"}},
        None,
    ),
    (
        "anthropic.delete_user_profile",
        {"user_profile_id": "uprof_1"},
        "DELETE",
        "/user_profiles/uprof_1",
        None,
        None,
        None,
    ),
    (
        "anthropic.create_user_profile_action_url",
        {"user_profile_id": "uprof_1", "action": {"type": "enroll_end_user"}},
        "POST",
        "/user_profiles/uprof_1/action_urls",
        None,
        {"action": {"type": "enroll_end_user"}},
        None,
    ),
]


class TestRoutes:
    @pytest.mark.parametrize(
        "capability,params,method,path,query,body,beta",
        ROUTE_CASES,
        ids=[case[0] for case in ROUTE_CASES],
    )
    def test_request_shape(self, capability, params, method, path, query, body, beta):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        _adapter_with(session).execute(capability, params, CREDS)

        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs.get("params") == query
        assert call.kwargs.get("json") == body
        headers = call.kwargs["headers"]
        assert headers["x-api-key"] == "sk-ant-test"
        assert headers.get("anthropic-beta") == beta

    def test_every_route_has_a_case(self):
        from adapter import ROUTES

        assert {case[0] for case in ROUTE_CASES} == set(ROUTES)

    def test_list_shapes_data_and_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "agent_1"}], "next_page": "page_2"},
                )
            ]
        )
        result = _adapter_with(session).execute("anthropic.list_agents", {}, CREDS)
        assert result == {"agents": [{"id": "agent_1"}], "next_page": "page_2"}

    def test_batch_list_keeps_id_cursors(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"id": "msgbatch_1"}],
                        "has_more": True,
                        "first_id": "msgbatch_1",
                        "last_id": "msgbatch_1",
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.list_message_batches", {}, CREDS
        )
        assert result["batches"] == [{"id": "msgbatch_1"}]
        assert result["has_more"] is True
        assert result["last_id"] == "msgbatch_1"

    def test_empty_delete_response(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "anthropic.delete_environment", {"environment_id": "env_1"}, CREDS
        )
        assert result == {"id": "env_1", "deleted": True}

    def test_empty_post_response_is_not_deleted(self):
        session = fake_session([FakeResponse(200)])
        result = _adapter_with(session).execute(
            "anthropic.pause_deployment", {"deployment_id": "depl_1"}, CREDS
        )
        assert result == {"id": "depl_1"}

    def test_empty_create_response(self):
        session = fake_session([FakeResponse(200)])
        result = _adapter_with(session).execute(
            "anthropic.create_tunnel", {"display_name": "t"}, CREDS
        )
        assert result == {}

    def test_missing_path_param(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_session_thread", {"session_id": "s"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_required_body_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.create_agent", {"name": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_add_session_resource_requires_file_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.add_session_resource",
                {"session_id": "sesn_1", "type": "file"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_session_resource_drops_repo_fields(self):
        session = fake_session([FakeResponse(200, json_body={"id": "sesrsc_1"})])
        _adapter_with(session).execute(
            "anthropic.add_session_resource",
            {
                "session_id": "sesn_1",
                "type": "file",
                "file_id": "file_1",
                "url": "https://github.com/o/r",
                "authorization_token": "ghp_x",
            },
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "type": "file",
            "file_id": "file_1",
        }

    def test_create_deployment_requires_initial_events(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_deployment",
                {"name": "n", "agent": "agent_1", "environment_id": "env_1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_deployment_runs_without_deployment(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        result = _adapter_with(session).execute(
            "anthropic.list_deployment_runs", {}, CREDS
        )
        assert session.request.call_args.kwargs.get("params") is None
        assert result == {"deployment_runs": []}

    @pytest.mark.parametrize("bad", ["../models", "a/b", "x?y=1", ".hidden", ""])
    def test_rejects_unsafe_path_segments(self, bad):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_agent", {"agent_id": bad}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_model_rejects_path_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.get_model", {"model_id": "../files"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": {}})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "anthropic.get_session", {"session_id": "sesn_x"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# ---- credential scrubbing --------------------------------------------------


class TestScrubbing:
    def test_vault_credential_secrets_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "vcrd_1",
                        "auth": {
                            "type": "mcp_oauth",
                            "mcp_server_url": "https://mcp.example.com",
                            "access_token": "secret-a",
                            "refresh": {
                                "refresh_token": "secret-r",
                                "token_endpoint_auth": {
                                    "type": "client_secret_post",
                                    "client_secret": "secret-c",
                                },
                            },
                        },
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.create_vault_credential",
            {"vault_id": "vlt_1", "auth": {"type": "mcp_oauth"}},
            CREDS,
        )
        for leaked in ("secret-a", "secret-r", "secret-c"):
            assert leaked not in str(result)
        assert result["auth"]["mcp_server_url"] == "https://mcp.example.com"

    def test_list_credentials_scrubbed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "vcrd_1",
                                "auth": {
                                    "type": "environment_variable",
                                    "secret_name": "API_KEY",
                                    "secret_value": "secret-v",
                                },
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.list_vault_credentials", {"vault_id": "vlt_1"}, CREDS
        )
        auth = result["credentials"][0]["auth"]
        assert "secret_value" not in auth
        assert auth["secret_name"] == "API_KEY"

    def test_work_item_secret_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {"id": "work_1", "secret": "s3cr3t", "state": "active"}
                        ],
                        "next_page": None,
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.list_environment_work", {"environment_id": "env_1"}, CREDS
        )
        assert result["work"] == [{"id": "work_1", "state": "active"}]
        assert "s3cr3t" not in json.dumps(result)

    def test_stop_work_secret_dropped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "work_1", "secret": "s3cr3t"})]
        )
        result = _adapter_with(session).execute(
            "anthropic.stop_environment_work",
            {"environment_id": "env_1", "work_id": "work_1", "force": True},
            CREDS,
        )
        assert result == {"id": "work_1"}
        assert session.request.call_args.kwargs["json"] == {"force": True}

    def test_rotated_tunnel_token_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "type": "tunnel_token",
                        "id": "ttok_2",
                        "tunnel_token": "tnltok-secret",
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.rotate_tunnel_token", {"tunnel_id": "tnl_1"}, CREDS
        )
        assert result == {"type": "tunnel_token", "id": "ttok_2"}

    def test_deployment_repo_token_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "depl_1",
                                "resources": [
                                    {
                                        "type": "github_repository",
                                        "authorization_token": "ghp_x",
                                    }
                                ],
                            }
                        ]
                    },
                )
            ]
        )
        result = _adapter_with(session).execute("anthropic.list_deployments", {}, CREDS)
        assert result["deployments"][0]["resources"] == [{"type": "github_repository"}]

    @pytest.mark.parametrize(
        "capability", ["pause", "unpause", "archive", "run"], ids=lambda a: a
    )
    def test_deployment_action_repo_token_dropped(self, capability):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "depl_1",
                        "resources": [
                            {
                                "type": "github_repository",
                                "authorization_token": "ghp_x",
                            }
                        ],
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            f"anthropic.{capability}_deployment", {"deployment_id": "depl_1"}, CREDS
        )
        assert result["resources"] == [{"type": "github_repository"}]

    def test_session_repo_token_dropped(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "sesn_1",
                        "resources": [
                            {
                                "type": "github_repository",
                                "url": "https://github.com/o/r",
                                "authorization_token": "ghp_secret",
                            }
                        ],
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.get_session", {"session_id": "sesn_1"}, CREDS
        )
        assert "authorization_token" not in result["resources"][0]
        assert result["resources"][0]["url"] == "https://github.com/o/r"


# ---- batch results ---------------------------------------------------------


class TestBatchResults:
    def _jsonl(self, n):
        lines = [
            json.dumps({"custom_id": f"r{i}", "result": {"type": "succeeded"}})
            for i in range(n)
        ]
        return FakeResponse(200, text="\n".join(lines) + "\n")

    def test_parses_jsonl(self):
        session = fake_session([self._jsonl(3)])
        result = _adapter_with(session).execute(
            "anthropic.get_message_batch_results", {"batch_id": "msgbatch_1"}, CREDS
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/messages/batches/msgbatch_1/results"
        assert [r["custom_id"] for r in result["results"]] == ["r0", "r1", "r2"]
        assert result["truncated"] is False

    def test_limit_truncates(self):
        session = fake_session([self._jsonl(5)])
        result = _adapter_with(session).execute(
            "anthropic.get_message_batch_results",
            {"batch_id": "msgbatch_1", "limit": 2},
            CREDS,
        )
        assert len(result["results"]) == 2
        assert result["truncated"] is True

    def test_byte_cap_truncates(self, monkeypatch):
        import adapter as adapter_module

        line_bytes = len(
            json.dumps({"custom_id": "r0", "result": {"type": "succeeded"}})
        )
        monkeypatch.setattr(adapter_module, "MAX_DOWNLOAD_BYTES", line_bytes * 2)
        session = fake_session([self._jsonl(5)])
        result = _adapter_with(session).execute(
            "anthropic.get_message_batch_results", {"batch_id": "msgbatch_1"}, CREDS
        )
        assert len(result["results"]) == 2
        assert result["truncated"] is True

    @pytest.mark.parametrize("limit", ["ten", 0, True, 1.5])
    def test_rejects_bad_limit(self, limit):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.get_message_batch_results",
                {"batch_id": "msgbatch_1", "limit": limit},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_invalid_line(self):
        session = fake_session([FakeResponse(200, text="not-json\n")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "anthropic.get_message_batch_results", {"batch_id": "b1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- files -----------------------------------------------------------------


class TestFiles:
    def test_upload_file_multipart(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "file_1", "filename": "a.txt"})]
        )
        result = _adapter_with(session).execute(
            "anthropic.upload_file",
            {
                "filename": "a.txt",
                "file_base64": base64.b64encode(b"hello").decode(),
                "mime_type": "text/plain",
                "expires_in_seconds": 3600,
            },
            CREDS,
        )
        assert result["id"] == "file_1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/files"
        assert call.kwargs["files"] == {"file": ("a.txt", b"hello", "text/plain")}
        assert call.kwargs["data"] == {"expires_in_seconds": "3600"}
        assert "content-type" not in call.kwargs["headers"]
        assert "anthropic-beta" not in call.kwargs["headers"]

    def test_upload_rejects_bad_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.upload_file",
                {"filename": "a.txt", "file_base64": "%%%"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_download_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200, content=b"\x00\x01data", headers={"content-type": "image/png"}
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.download_file", {"file_id": "file_1"}, CREDS
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/files/file_1/content"
        assert base64.b64decode(result["content_base64"]) == b"\x00\x01data"
        assert result["size_bytes"] == 6
        assert result["content_type"] == "image/png"

    def test_download_over_cap(self, monkeypatch):
        import adapter as adapter_module

        monkeypatch.setattr(adapter_module, "MAX_DOWNLOAD_BYTES", 4)
        session = fake_session([FakeResponse(200, content=b"12345")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "anthropic.download_file", {"file_id": "file_1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- skills ----------------------------------------------------------------


class TestSkills:
    FILES = [
        {
            "path": "my_skill/SKILL.md",
            "content_base64": base64.b64encode(b"---\nname: my-skill\n---").decode(),
        },
        {
            "path": "my_skill/run.py",
            "content_base64": base64.b64encode(b"print(1)").decode(),
        },
    ]

    def test_create_skill(self):
        session = fake_session([FakeResponse(200, json_body={"id": "skill_1"})])
        result = _adapter_with(session).execute(
            "anthropic.create_skill",
            {"files": self.FILES, "display_name": "My Skill"},
            CREDS,
        )
        assert result["id"] == "skill_1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/skills"
        assert call.kwargs["files"] == [
            ("files[]", ("my_skill/SKILL.md", b"---\nname: my-skill\n---")),
            ("files[]", ("my_skill/run.py", b"print(1)")),
        ]
        assert call.kwargs["data"] == {"display_name": "My Skill"}

    def test_create_skill_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "skver_1"})])
        _adapter_with(session).execute(
            "anthropic.create_skill_version",
            {"skill_id": "skill_1", "files": self.FILES},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/skills/skill_1/versions"
        assert len(call.kwargs["files"]) == 2

    def test_download_skill_version(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"PK\x03\x04zip",
                    headers={"content-type": "application/zip"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "anthropic.download_skill_version",
            {"skill_id": "skill_1", "version": "skver_2"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/skills/skill_1/versions/skver_2/content"
        assert "anthropic-beta" not in call.kwargs["headers"]
        assert result["skill_id"] == "skill_1"
        assert result["version"] == "skver_2"
        assert result["content_type"] == "application/zip"
        assert base64.b64decode(result["content_base64"]) == b"PK\x03\x04zip"

    def test_download_skill_version_over_cap(self, monkeypatch):
        import adapter as adapter_module

        monkeypatch.setattr(adapter_module, "MAX_DOWNLOAD_BYTES", 2)
        session = fake_session([FakeResponse(200, content=b"PK\x03")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "anthropic.download_skill_version",
                {"skill_id": "skill_1", "version": "skver_2"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_skill_requires_files(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("anthropic.create_skill", {"files": []}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_skill_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "anthropic.create_skill", {"files": [{"path": "s/SKILL.md"}]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- capability declarations -----------------------------------------------


class TestCapabilityDeclarations:
    def test_every_capability_is_in_its_scope_option(self):
        from capabilities import CAPABILITIES

        listed = {}
        for cap in CAPABILITIES:
            for option in cap.get("scope_options", []):
                for cid in option["capabilities"]:
                    listed.setdefault(cid, set()).add(option["scope"])
        for cap in CAPABILITIES:
            assert set(cap["required_scopes"]) <= listed.get(
                cap["capability_id"], set()
            )

    def test_enum_references_resolve(self):
        from capabilities import CAPABILITIES
        from clawband_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_mutating_capabilities_are_destructive(self):
        from capabilities import CAPABILITIES

        verbs = (
            "create_",
            "update_",
            "delete_",
            "archive_",
            "cancel_",
            "upload_",
            "send_",
            "add_",
            "pause_",
            "unpause_",
            "run_",
            "stop_",
            "redact_",
            "validate_",
            "rotate_",
        )
        legacy = {"anthropic.create_message", "anthropic.create_message_batch"}
        for cap in CAPABILITIES:
            name = cap["capability_id"].split(".", 1)[1]
            if cap["capability_id"] in legacy:
                continue
            assert cap.get("destructive", False) == name.startswith(verbs), name

    def test_existing_capabilities_unchanged(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert by_id["anthropic.create_message"]["required_scopes"] == [
            "anthropic:messages"
        ]
        read = by_id["anthropic.list_models"]["scope_options"][0]
        assert {"anthropic.list_models", "anthropic.get_model"} <= set(
            read["capabilities"]
        )
        batch = by_id["anthropic.create_message_batch"]["scope_options"][0]
        assert {
            "anthropic.create_message_batch",
            "anthropic.get_message_batch",
        } <= set(batch["capabilities"])

    def test_read_scope_covers_only_models_and_token_counting(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        read = by_id["anthropic.list_models"]["scope_options"][0]
        assert set(read["capabilities"]) == {
            "anthropic.list_models",
            "anthropic.get_model",
            "anthropic.count_tokens",
        }
        files_read = by_id["anthropic.list_files"]["scope_options"][0]
        assert files_read["scope"] == "anthropic:files_read"
        assert files_read["default"] is False
        assert "anthropic.download_file" in files_read["capabilities"]
        assert "anthropic.download_skill_version" in files_read["capabilities"]


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_probes_list_models_once(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "anthropic.list_models"
        assert session.request.call_count == 1
        args = session.request.call_args
        assert args.args[0] == "GET"
        assert args.args[1] == f"{API_BASE}/models"
        assert args.kwargs["params"] == {"limit": 1}

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad key"}})]
        )
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "anthropic.list_models" in by_id
        assert not by_id["anthropic.list_models"].get("destructive")
