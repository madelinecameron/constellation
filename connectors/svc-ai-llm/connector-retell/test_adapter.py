"""Tests for the Retell AI adapter.

Tests assert against the official retell-sdk's client surface via
autospecced mocks. Unlike the old fake_session tests, these verify that each
capability calls the right SDK method with the right kwargs — which
catches the prefix-drift class of bugs that previously slipped through
because the old tests asserted only on canned response bodies.
"""

import json
from unittest.mock import create_autospec

import httpx
import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)
from retell import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
    Retell,
)

from adapter import RetellAdapter
from capabilities import CAPABILITIES


CREDS = {"api_key": "key_test"}


class _Model:
    """Stand-in for SDK Pydantic models — exposes model_dump for _dump."""

    def __init__(self, data):
        self._data = data

    def model_dump(self, mode="json"):
        return self._data


def _adapter_with_client():
    """Returns (adapter, mock_client). Adapter is wired so every execute()
    yields the same mock client — tests can assert on its method calls.
    The mock is autospecced from a real client so kwargs the SDK methods
    don't accept raise TypeError, as they would in production."""
    adapter = RetellAdapter()
    client = create_autospec(Retell(api_key="x"), instance=True)
    adapter._client_factory = lambda api_key: client
    return adapter, client


def _http_status_error(status_code):
    """Construct a httpx response with a status code so SDK exception
    classes can be instantiated the way the SDK itself raises them."""
    request = httpx.Request("POST", "https://api.retellai.com/x")
    response = httpx.Response(status_code, request=request)
    return response


class TestCredentialValidation:
    def test_missing_api_key_raises_invalid_token(self):
        adapter = RetellAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.list_agents", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_access_token_field_accepted_as_api_key(self):
        adapter, client = _adapter_with_client()
        client.agent.list.return_value = []
        adapter.execute("retell.list_agents", {}, {"access_token": "alt"})
        client.agent.list.assert_called_once()


class TestUnknownCapability:
    def test_raises_bad_request(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.does_not_exist", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAgents:
    def test_list_agents_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.agent.list.return_value = _Model(
            {"items": [{"agent_id": "a1"}], "has_more": True, "pagination_key": "k"}
        )
        result = adapter.execute("retell.list_agents", {}, CREDS)
        client.agent.list.assert_called_once_with()
        assert result == {
            "agents": [{"agent_id": "a1"}],
            "pagination_key": "k",
            "has_more": True,
        }

    def test_list_agents_passes_pagination(self):
        adapter, client = _adapter_with_client()
        client.agent.list.return_value = _Model({"items": [], "has_more": False})
        adapter.execute(
            "retell.list_agents",
            {"limit": 5000, "pagination_key": "k", "sort_order": "ascending"},
            CREDS,
        )
        client.agent.list.assert_called_once_with(
            limit=1000, pagination_key="k", sort_order="ascending"
        )

    def test_get_agent_requires_agent_id(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.get_agent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_agent_calls_retrieve(self):
        adapter, client = _adapter_with_client()
        client.agent.retrieve.return_value = _Model({"agent_id": "a1"})
        result = adapter.execute("retell.get_agent", {"agent_id": "a1"}, CREDS)
        client.agent.retrieve.assert_called_once_with("a1")
        assert result == {"agent_id": "a1"}

    def test_create_agent_requires_voice_and_engine(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.create_agent", {"voice_id": "v1"}, CREDS)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.create_agent",
                {"response_engine": {"type": "retell-llm", "llm_id": "l"}},
                CREDS,
            )

    def test_create_agent_passes_optional_fields(self):
        adapter, client = _adapter_with_client()
        client.agent.create.return_value = _Model({"agent_id": "a1"})
        adapter.execute(
            "retell.create_agent",
            {
                "voice_id": "v1",
                "response_engine": {"type": "retell-llm", "llm_id": "l1"},
                "agent_name": "Bot",
                "voice_speed": 1.0,
            },
            CREDS,
        )
        client.agent.create.assert_called_once_with(
            voice_id="v1",
            response_engine={"type": "retell-llm", "llm_id": "l1"},
            agent_name="Bot",
            voice_speed=1.0,
        )

    def test_update_agent_requires_at_least_one_field(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.update_agent", {"agent_id": "a1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_agent_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.agent.update.return_value = _Model({"agent_id": "a1"})
        adapter.execute(
            "retell.update_agent",
            {"agent_id": "a1", "agent_name": "Renamed"},
            CREDS,
        )
        client.agent.update.assert_called_once_with("a1", agent_name="Renamed")

    def test_delete_agent_calls_sdk(self):
        adapter, client = _adapter_with_client()
        result = adapter.execute("retell.delete_agent", {"agent_id": "a1"}, CREDS)
        client.agent.delete.assert_called_once_with("a1")
        assert result == {"ok": True}


class TestVoicesAndLLMs:
    def test_list_voices_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.voice.list.return_value = [_Model({"voice_id": "v1"})]
        result = adapter.execute("retell.list_voices", {}, CREDS)
        client.voice.list.assert_called_once_with()
        assert result == {"voices": [{"voice_id": "v1"}]}

    def test_list_llms_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.llm.list.return_value = _Model(
            {"items": [{"llm_id": "l1"}], "has_more": False}
        )
        result = adapter.execute("retell.list_llms", {}, CREDS)
        client.llm.list.assert_called_once_with()
        assert result == {
            "llms": [{"llm_id": "l1"}],
            "pagination_key": None,
            "has_more": False,
        }

    def test_create_llm_requires_prompt(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.create_llm", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_llm_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.llm.create.return_value = _Model({"llm_id": "l1"})
        adapter.execute(
            "retell.create_llm",
            {"general_prompt": "Be helpful", "model": "gpt-4.1"},
            CREDS,
        )
        client.llm.create.assert_called_once_with(
            general_prompt="Be helpful", model="gpt-4.1"
        )


class TestCalls:
    def test_create_phone_call_validates_e164(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "retell.create_phone_call",
                {"from_number": "4155551234", "to_number": "+14155550000"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_phone_call_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.call.create_phone_call.return_value = _Model({"call_id": "c1"})
        adapter.execute(
            "retell.create_phone_call",
            {"from_number": "+14155551234", "to_number": "+14155550000"},
            CREDS,
        )
        client.call.create_phone_call.assert_called_once_with(
            from_number="+14155551234", to_number="+14155550000"
        )

    def test_create_web_call_requires_agent(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.create_web_call", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_web_call_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.call.create_web_call.return_value = _Model({"call_id": "c1"})
        adapter.execute(
            "retell.create_web_call",
            {"agent_id": "a1", "metadata": {"x": 1}},
            CREDS,
        )
        client.call.create_web_call.assert_called_once_with(
            agent_id="a1", metadata={"x": 1}
        )

    def test_get_call_calls_retrieve(self):
        adapter, client = _adapter_with_client()
        client.call.retrieve.return_value = _Model({"call_id": "c1"})
        adapter.execute("retell.get_call", {"call_id": "c1"}, CREDS)
        client.call.retrieve.assert_called_once_with("c1")

    def test_list_calls_clamps_limit_and_passes_filters(self):
        adapter, client = _adapter_with_client()
        client.call.list.return_value = _Model({"calls": [], "pagination_key": None})
        adapter.execute(
            "retell.list_calls",
            {"limit": 99999, "filter_criteria": {"agent_id": "a1"}},
            CREDS,
        )
        client.call.list.assert_called_once_with(
            filter_criteria={"agent_id": "a1"}, limit=1000
        )

    def test_end_call_uses_stop_not_end(self):
        adapter, client = _adapter_with_client()
        result = adapter.execute("retell.end_call", {"call_id": "c1"}, CREDS)
        # Critical: verifies we're using the SDK's .stop() method —
        # the docs' /end-call REST name lags behind the SDK's method name.
        client.call.stop.assert_called_once_with("c1")
        assert not hasattr(client.call, "end")
        assert result == {"ok": True}


class TestPhoneNumbers:
    def test_list_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.phone_number.list.return_value = _Model(
            {"items": [{"phone_number": "+1415"}], "has_more": False}
        )
        result = adapter.execute("retell.list_phone_numbers", {}, CREDS)
        client.phone_number.list.assert_called_once_with()
        assert result == {
            "phone_numbers": [{"phone_number": "+1415"}],
            "pagination_key": None,
            "has_more": False,
        }

    def test_buy_uses_phone_number_create(self):
        adapter, client = _adapter_with_client()
        client.phone_number.create.return_value = _Model({"phone_number": "+1415"})
        adapter.execute(
            "retell.buy_phone_number",
            {"area_code": 415, "nickname": "sales"},
            CREDS,
        )
        # The original adapter called /buy-phone-number which doesn't exist
        # on Retell's API — the real action is .create() (purchasing a new
        # number). This assertion locks that mapping in.
        client.phone_number.create.assert_called_once_with(
            area_code=415, nickname="sales"
        )

    def test_update_requires_field_and_e164(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.update_phone_number",
                {"phone_number": "+14155550000"},
                CREDS,
            )
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.update_phone_number",
                {"phone_number": "4155550000", "nickname": "x"},
                CREDS,
            )

    def test_update_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.phone_number.update.return_value = _Model({"phone_number": "+1415"})
        adapter.execute(
            "retell.update_phone_number",
            {"phone_number": "+14155550000", "nickname": "renamed"},
            CREDS,
        )
        client.phone_number.update.assert_called_once_with(
            "+14155550000", nickname="renamed"
        )

    def test_delete_calls_sdk(self):
        adapter, client = _adapter_with_client()
        result = adapter.execute(
            "retell.delete_phone_number",
            {"phone_number": "+14155550000"},
            CREDS,
        )
        client.phone_number.delete.assert_called_once_with("+14155550000")
        assert result == {"ok": True}


class TestBatchCall:
    def test_requires_from_and_tasks(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.create_batch_call", {}, CREDS)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.create_batch_call",
                {"from_number": "+14155550000", "tasks": []},
                CREDS,
            )

    def test_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.batch_call.create_batch_call.return_value = _Model(
            {"batch_call_id": "b1"}
        )
        adapter.execute(
            "retell.create_batch_call",
            {
                "from_number": "+14155550000",
                "tasks": [{"to_number": "+14155551111"}],
                "name": "campaign",
            },
            CREDS,
        )
        client.batch_call.create_batch_call.assert_called_once_with(
            from_number="+14155550000",
            tasks=[{"to_number": "+14155551111"}],
            name="campaign",
        )


class TestSDKErrorMapping:
    def test_auth_error_maps_to_invalid_token(self):
        adapter, client = _adapter_with_client()
        client.agent.list.side_effect = AuthenticationError(
            "bad key", response=_http_status_error(401), body=None
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.list_agents", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_not_found_maps(self):
        adapter, client = _adapter_with_client()
        client.agent.retrieve.side_effect = NotFoundError(
            "no such agent", response=_http_status_error(404), body=None
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.get_agent", {"agent_id": "a"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_rate_limit_maps(self):
        adapter, client = _adapter_with_client()
        client.agent.list.side_effect = RateLimitError(
            "slow down", response=_http_status_error(429), body=None
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.list_agents", {}, CREDS)
        assert exc.value.code == RATE_LIMITED

    def test_bad_request_maps(self):
        adapter, client = _adapter_with_client()
        client.agent.create.side_effect = BadRequestError(
            "bad params", response=_http_status_error(400), body=None
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "retell.create_agent",
                {
                    "voice_id": "v1",
                    "response_engine": {"type": "retell-llm", "llm_id": "l1"},
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_connection_error_maps_to_upstream(self):
        adapter, client = _adapter_with_client()
        client.agent.list.side_effect = APIConnectionError(
            request=httpx.Request("GET", "https://api.retellai.com/x"),
        )
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.list_agents", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


class TestVerify:
    @staticmethod
    def _adapter(status, body):
        seen = []

        def handler(request):
            seen.append(request)
            return httpx.Response(status, json=body)

        adapter = RetellAdapter()
        adapter._client_factory = lambda api_key: Retell(
            api_key=api_key,
            max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
        return adapter, seen

    def test_verify_success_issues_one_request(self):
        adapter, seen = self._adapter(200, {"org_name": "o", "key_name": "k"})
        result = adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "retell.get_api_key_info"
        assert len(seen) == 1
        assert seen[0].method == "GET"
        assert seen[0].url.path == "/get-api-key-info"

    def test_verify_401_is_invalid_token_without_fallback(self):
        adapter, seen = self._adapter(401, {"message": "bad key"})
        result = adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert len(seen) == 1

    def test_verify_missing_credentials(self):
        result = RetellAdapter().verify({})
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN

    def test_verify_probe_is_read_only_capability(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "retell.get_api_key_info"
        )
        assert not cap.get("destructive")


def _http_adapter(response_body):
    """Adapter backed by the real SDK over an httpx mock transport, so tests
    can assert the exact HTTP method and path each capability hits."""
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=response_body)

    adapter = RetellAdapter()
    adapter._client_factory = lambda api_key: Retell(
        api_key=api_key,
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return adapter, seen


_PAGE = {"items": [], "has_more": False}

# (capability, params, http method, path, canned response body)
HTTP_CASES = [
    (
        "retell.list_agent_versions",
        {"agent_id": "a1"},
        "GET",
        "/list-agent-versions/a1",
        _PAGE,
    ),
    (
        "retell.create_agent_version",
        {"agent_id": "a1", "base_version": 2},
        "POST",
        "/create-agent-version/a1",
        {},
    ),
    (
        "retell.publish_agent",
        {"agent_id": "a1", "version": 3},
        "POST",
        "/publish-agent-version/a1",
        None,
    ),
    (
        "retell.delete_agent_version",
        {"agent_id": "a1", "version": 3},
        "DELETE",
        "/delete-agent-version/a1",
        None,
    ),
    ("retell.repair_agent", {"agent_id": "a1"}, "POST", "/repair-agent/a1", {}),
    ("retell.list_chat_agents", {}, "POST", "/v2/list-agents", _PAGE),
    ("retell.get_chat_agent", {"agent_id": "ca1"}, "GET", "/get-chat-agent/ca1", {}),
    (
        "retell.create_chat_agent",
        {"response_engine": {"type": "retell-llm", "llm_id": "l1"}},
        "POST",
        "/create-chat-agent",
        {},
    ),
    (
        "retell.update_chat_agent",
        {"agent_id": "ca1", "agent_name": "x"},
        "PATCH",
        "/update-chat-agent/ca1",
        {},
    ),
    (
        "retell.delete_chat_agent",
        {"agent_id": "ca1"},
        "DELETE",
        "/delete-chat-agent/ca1",
        None,
    ),
    (
        "retell.create_chat_agent_version",
        {"agent_id": "ca1", "base_version": 1},
        "POST",
        "/create-agent-version/ca1",
        {},
    ),
    (
        "retell.publish_chat_agent",
        {"agent_id": "ca1", "version": 1},
        "POST",
        "/publish-agent-version/ca1",
        None,
    ),
    (
        "retell.delete_chat_agent_version",
        {"agent_id": "ca1", "version": 1},
        "DELETE",
        "/delete-agent-version/ca1",
        None,
    ),
    ("retell.get_voice", {"voice_id": "v1"}, "GET", "/get-voice/v1", {}),
    (
        "retell.search_voices",
        {"search_query": "warm"},
        "POST",
        "/search-community-voice",
        {},
    ),
    (
        "retell.add_voice",
        {"provider_voice_id": "p1", "voice_name": "Ava"},
        "POST",
        "/add-community-voice",
        {},
    ),
    ("retell.get_llm", {"llm_id": "l1"}, "GET", "/get-retell-llm/l1", {}),
    (
        "retell.update_llm",
        {"llm_id": "l1", "general_prompt": "x"},
        "PATCH",
        "/update-retell-llm/l1",
        {},
    ),
    ("retell.delete_llm", {"llm_id": "l1"}, "DELETE", "/delete-retell-llm/l1", None),
    ("retell.list_conversation_flows", {}, "GET", "/v2/list-conversation-flows", _PAGE),
    (
        "retell.get_conversation_flow",
        {"conversation_flow_id": "f1"},
        "GET",
        "/get-conversation-flow/f1",
        {},
    ),
    (
        "retell.create_conversation_flow",
        {"nodes": [], "start_speaker": "agent"},
        "POST",
        "/create-conversation-flow",
        {},
    ),
    (
        "retell.update_conversation_flow",
        {"conversation_flow_id": "f1", "global_prompt": "x"},
        "PATCH",
        "/update-conversation-flow/f1",
        {},
    ),
    (
        "retell.delete_conversation_flow",
        {"conversation_flow_id": "f1"},
        "DELETE",
        "/delete-conversation-flow/f1",
        None,
    ),
    (
        "retell.list_conversation_flow_components",
        {},
        "GET",
        "/v2/list-conversation-flow-components",
        _PAGE,
    ),
    (
        "retell.get_conversation_flow_component",
        {"conversation_flow_component_id": "c1"},
        "GET",
        "/get-conversation-flow-component/c1",
        {},
    ),
    (
        "retell.create_conversation_flow_component",
        {"name": "n", "nodes": []},
        "POST",
        "/create-conversation-flow-component",
        {},
    ),
    (
        "retell.update_conversation_flow_component",
        {"conversation_flow_component_id": "c1", "name": "n"},
        "PATCH",
        "/update-conversation-flow-component/c1",
        {},
    ),
    (
        "retell.delete_conversation_flow_component",
        {"conversation_flow_component_id": "c1"},
        "DELETE",
        "/delete-conversation-flow-component/c1",
        None,
    ),
    (
        "retell.get_mcp_tools",
        {"agent_id": "a1", "mcp_id": "m1"},
        "GET",
        "/get-mcp-tools/a1",
        [],
    ),
    ("retell.list_knowledge_bases", {}, "GET", "/list-knowledge-bases", []),
    (
        "retell.get_knowledge_base",
        {"knowledge_base_id": "kb1"},
        "GET",
        "/get-knowledge-base/kb1",
        {},
    ),
    (
        "retell.create_knowledge_base",
        {"knowledge_base_name": "Docs", "knowledge_base_urls": ["https://x.test"]},
        "POST",
        "/create-knowledge-base",
        {},
    ),
    (
        "retell.delete_knowledge_base",
        {"knowledge_base_id": "kb1"},
        "DELETE",
        "/delete-knowledge-base/kb1",
        None,
    ),
    (
        "retell.add_knowledge_base_sources",
        {"knowledge_base_id": "kb1", "knowledge_base_urls": ["https://x.test"]},
        "POST",
        "/add-knowledge-base-sources/kb1",
        {},
    ),
    (
        "retell.delete_knowledge_base_source",
        {"knowledge_base_id": "kb1", "source_id": "s1"},
        "DELETE",
        "/delete-knowledge-base-source/kb1/source/s1",
        {},
    ),
    (
        "retell.register_phone_call",
        {"agent_id": "a1"},
        "POST",
        "/v2/register-phone-call",
        {},
    ),
    (
        "retell.update_live_call",
        {"call_id": "c1", "call_control": {"trigger_response": True}},
        "PATCH",
        "/v2/update-live-call/c1",
        {},
    ),
    (
        "retell.update_call",
        {"call_id": "c1", "metadata": {"k": "v"}},
        "PATCH",
        "/v2/update-call/c1",
        {},
    ),
    ("retell.delete_call", {"call_id": "c1"}, "DELETE", "/v2/delete-call/c1", None),
    (
        "retell.rerun_call_analysis",
        {"call_id": "c1"},
        "PUT",
        "/rerun-call-analysis/c1",
        {},
    ),
    ("retell.create_chat", {"agent_id": "ca1"}, "POST", "/create-chat", {}),
    (
        "retell.create_sms_chat",
        {"from_number": "+14155550000", "to_number": "+14155551111"},
        "POST",
        "/create-sms-chat",
        {},
    ),
    (
        "retell.create_chat_completion",
        {"chat_id": "ch1", "content": "hi"},
        "POST",
        "/create-chat-completion",
        {},
    ),
    ("retell.get_chat", {"chat_id": "ch1"}, "GET", "/get-chat/ch1", {}),
    ("retell.list_chats", {}, "POST", "/v3/list-chats", _PAGE),
    (
        "retell.update_chat",
        {"chat_id": "ch1", "metadata": {"k": "v"}},
        "PATCH",
        "/update-chat/ch1",
        {},
    ),
    ("retell.end_chat", {"chat_id": "ch1"}, "PATCH", "/end-chat/ch1", None),
    ("retell.delete_chat", {"chat_id": "ch1"}, "DELETE", "/delete-chat/ch1", None),
    (
        "retell.rerun_chat_analysis",
        {"chat_id": "ch1"},
        "PUT",
        "/rerun-chat-analysis/ch1",
        {},
    ),
    (
        "retell.agent_playground_completion",
        {"agent_id": "a1", "messages": [{"role": "user", "content": "hi"}]},
        "POST",
        "/agent-playground-completion/a1",
        {},
    ),
    (
        "retell.get_phone_number",
        {"phone_number": "+14155550000"},
        "GET",
        "/get-phone-number/+14155550000",
        {},
    ),
    (
        "retell.import_phone_number",
        {"phone_number": "+14155550000", "termination_uri": "t.pstn.twilio.com"},
        "POST",
        "/import-phone-number",
        {},
    ),
    ("retell.list_contacts", {}, "POST", "/list-contacts", _PAGE),
    ("retell.get_contact", {"contact_id": "ct1"}, "GET", "/get-contact/ct1", {}),
    (
        "retell.get_contact_by_phone",
        {"phone_number": "+14155550000"},
        "GET",
        "/get-contact-by-phone/+14155550000",
        {},
    ),
    (
        "retell.create_contact",
        {"phone_number": "+14155550000"},
        "POST",
        "/create-contact",
        {},
    ),
    (
        "retell.update_contact",
        {"contact_id": "ct1", "first_name": "A"},
        "PATCH",
        "/update-contact/ct1",
        {},
    ),
    (
        "retell.delete_contact",
        {"contact_id": "ct1"},
        "DELETE",
        "/delete-contact/ct1",
        None,
    ),
    (
        "retell.list_contact_conversations",
        {"contact_id": "ct1"},
        "GET",
        "/list-contact-conversations/ct1",
        _PAGE,
    ),
    (
        "retell.backfill_contact_analysis_data",
        {"backfill_attributes": ["tier"]},
        "POST",
        "/backfill-contact-analysis-data",
        {},
    ),
    (
        "retell.get_contact_backfill_status",
        {},
        "GET",
        "/get-backfill-contact-job-status",
        {},
    ),
    ("retell.get_contact_import", {}, "GET", "/get-contact-import", {}),
    ("retell.list_apps", {}, "GET", "/list-apps", _PAGE),
    ("retell.get_app", {"app_id": "ap1"}, "GET", "/get-app/ap1", {}),
    (
        "retell.create_app",
        {"provider": "hubspot", "type": "crm"},
        "POST",
        "/create-app",
        {},
    ),
    (
        "retell.update_app",
        {"app_id": "ap1", "name": "CRM"},
        "PATCH",
        "/update-app/ap1",
        {},
    ),
    ("retell.delete_app", {"app_id": "ap1"}, "DELETE", "/delete-app/ap1", None),
    ("retell.list_app_usages", {"app_id": "ap1"}, "GET", "/list-app-usages/ap1", _PAGE),
    ("retell.test_app_auth", {"app_id": "ap1"}, "POST", "/test-app-auth/ap1", {}),
    (
        "retell.get_app_tool_schema",
        {"app_id": "ap1", "app_tool_template_name": "t"},
        "POST",
        "/get-app-tool-schema/ap1",
        {},
    ),
    ("retell.get_crm_config", {}, "GET", "/get-crm-config", {}),
    ("retell.update_crm_config", {"app_id": "ap1"}, "POST", "/update-crm-config", {}),
    ("retell.get_crm_schema", {}, "GET", "/get-crm-schema", {}),
    ("retell.run_crm_sync_job", {}, "POST", "/run-sync-job", {}),
    ("retell.get_crm_sync_job_status", {}, "GET", "/get-sync-job-status", {}),
    (
        "retell.list_test_case_definitions",
        {"type": "retell-llm", "llm_id": "l1"},
        "GET",
        "/v2/list-test-case-definitions",
        _PAGE,
    ),
    (
        "retell.get_test_case_definition",
        {"test_case_definition_id": "t1"},
        "GET",
        "/get-test-case-definition/t1",
        {},
    ),
    (
        "retell.create_test_case_definition",
        {
            "name": "n",
            "response_engine": {"type": "retell-llm", "llm_id": "l1"},
            "user_prompt": "p",
            "metrics": ["m"],
        },
        "POST",
        "/create-test-case-definition",
        {},
    ),
    (
        "retell.update_test_case_definition",
        {"test_case_definition_id": "t1", "name": "n"},
        "PUT",
        "/update-test-case-definition/t1",
        {},
    ),
    (
        "retell.delete_test_case_definition",
        {"test_case_definition_id": "t1"},
        "DELETE",
        "/delete-test-case-definition/t1",
        None,
    ),
    (
        "retell.create_batch_test",
        {
            "response_engine": {"type": "retell-llm", "llm_id": "l1"},
            "test_case_definition_ids": ["t1"],
        },
        "POST",
        "/create-batch-test",
        {},
    ),
    (
        "retell.get_batch_test",
        {"test_case_batch_job_id": "b1"},
        "GET",
        "/get-batch-test/b1",
        {},
    ),
    (
        "retell.list_batch_tests",
        {"type": "retell-llm", "llm_id": "l1"},
        "GET",
        "/v2/list-batch-tests",
        _PAGE,
    ),
    ("retell.get_test_run", {"test_case_job_id": "r1"}, "GET", "/get-test-run/r1", {}),
    (
        "retell.list_test_runs",
        {"test_case_batch_job_id": "b1"},
        "GET",
        "/v2/list-test-runs/b1",
        _PAGE,
    ),
    ("retell.get_concurrency", {}, "GET", "/get-concurrency", {}),
    ("retell.get_api_key_info", {}, "GET", "/get-api-key-info", {}),
    ("retell.list_export_requests", {}, "GET", "/v2/list-export-requests", _PAGE),
    ("retell.list_agents", {}, "POST", "/v2/list-agents", _PAGE),
    ("retell.list_llms", {}, "GET", "/v2/list-retell-llms", _PAGE),
    ("retell.list_phone_numbers", {}, "GET", "/v2/list-phone-numbers", _PAGE),
    ("retell.list_calls", {}, "POST", "/v3/list-calls", _PAGE),
]


class TestHTTPRouting:
    @pytest.mark.parametrize(
        "capability,params,method,path,body",
        HTTP_CASES,
        ids=[c[0] for c in HTTP_CASES],
    )
    def test_capability_hits_expected_endpoint(
        self, capability, params, method, path, body
    ):
        adapter, seen = _http_adapter(body)
        adapter.execute(capability, params, CREDS)
        assert len(seen) == 1
        request = seen[0]
        assert request.method == method
        assert request.url.host == "api.retellai.com"
        assert request.url.path == path
        assert request.headers["authorization"] == "Bearer key_test"

    def test_every_capability_is_routed(self):
        covered = {c[0] for c in HTTP_CASES}
        legacy = {
            "retell.get_agent",
            "retell.create_agent",
            "retell.update_agent",
            "retell.delete_agent",
            "retell.list_voices",
            "retell.create_llm",
            "retell.create_phone_call",
            "retell.create_web_call",
            "retell.get_call",
            "retell.end_call",
            "retell.buy_phone_number",
            "retell.update_phone_number",
            "retell.delete_phone_number",
            "retell.create_batch_call",
        }
        ids = {c["capability_id"] for c in CAPABILITIES}
        assert ids - legacy == covered

    def test_list_chat_agents_filters_to_chat_channel(self):
        adapter, seen = _http_adapter(
            {"items": [{"agent_id": "ca1"}], "has_more": False}
        )
        result = adapter.execute("retell.list_chat_agents", {"query": "sup"}, CREDS)
        body = json.loads(seen[0].content)
        assert body["filter_criteria"] == {
            "channel": {"op": "eq", "type": "string", "value": "chat"},
            "query": "sup",
        }
        assert result["chat_agents"][0]["agent_id"] == "ca1"

    def test_list_test_case_definitions_sends_query(self):
        adapter, seen = _http_adapter(_PAGE)
        adapter.execute(
            "retell.list_test_case_definitions",
            {"type": "retell-llm", "llm_id": "l1", "limit": 5},
            CREDS,
        )
        query = dict(seen[0].url.params)
        assert query == {"type": "retell-llm", "llm_id": "l1", "limit": "5"}

    def test_create_phone_call_sends_idempotency_key(self):
        adapter, seen = _http_adapter({"call_id": "c1"})
        adapter.execute(
            "retell.create_phone_call",
            {
                "from_number": "+14155550000",
                "to_number": "+14155551111",
                "idempotency_key": "idem-1",
            },
            CREDS,
        )
        assert seen[0].url.path == "/v2/create-phone-call"
        assert json.loads(seen[0].content)["idempotency_key"] == "idem-1"


class TestAgentVersions:
    def test_publish_passes_version_and_title(self):
        adapter, client = _adapter_with_client()
        client.agent.publish.return_value = None
        result = adapter.execute(
            "retell.publish_agent",
            {"agent_id": "a1", "version": 4, "version_title": "v4"},
            CREDS,
        )
        client.agent.publish.assert_called_once_with(
            "a1", version=4, version_title="v4"
        )
        assert result == {"ok": True}

    def test_list_versions_shapes_page(self):
        adapter, client = _adapter_with_client()
        client.agent.list_versions.return_value = _Model(
            {"items": [{"version": 1}], "has_more": False}
        )
        result = adapter.execute(
            "retell.list_agent_versions", {"agent_id": "a1", "limit": 10}, CREDS
        )
        client.agent.list_versions.assert_called_once_with("a1", limit=10)
        assert result["versions"] == [{"version": 1}]

    def test_create_version_requires_base(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.create_agent_version", {"agent_id": "a1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_agent_passes_version(self):
        adapter, client = _adapter_with_client()
        client.agent.retrieve.return_value = _Model({"agent_id": "a1"})
        adapter.execute("retell.get_agent", {"agent_id": "a1", "version": 2}, CREDS)
        client.agent.retrieve.assert_called_once_with("a1", version=2)

    def test_update_agent_accepts_response_engine_and_version(self):
        adapter, client = _adapter_with_client()
        client.agent.update.return_value = _Model({"agent_id": "a1"})
        engine = {"type": "conversation-flow", "conversation_flow_id": "f1"}
        adapter.execute(
            "retell.update_agent",
            {"agent_id": "a1", "response_engine": engine, "version": 3},
            CREDS,
        )
        client.agent.update.assert_called_once_with(
            "a1", response_engine=engine, version=3
        )

    def test_version_alone_is_not_an_update(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "retell.update_agent", {"agent_id": "a1", "version": 3}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["../delete-agent/x", "a/b", "..", "."])
    def test_rejects_ids_that_escape_the_segment(self, bad):
        adapter, client = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.get_agent", {"agent_id": bad}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert not client.agent.retrieve.called

    def test_rejects_non_string_ids(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.get_chat", {"chat_id": {"x": 1}}, CREDS)


class TestLLMsAndFlows:
    def test_update_llm_requires_field(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.update_llm", {"llm_id": "l1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_llm_forwards_force(self):
        adapter, client = _adapter_with_client()
        result = adapter.execute(
            "retell.delete_llm", {"llm_id": "l1", "force_delete": True}, CREDS
        )
        client.llm.delete.assert_called_once_with("l1", force_delete=True)
        assert result == {"ok": True}

    def test_create_flow_requires_nodes_and_speaker(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.create_conversation_flow", {"nodes": []}, CREDS)

    def test_create_flow_passes_optional_fields(self):
        adapter, client = _adapter_with_client()
        client.conversation_flow.create.return_value = _Model(
            {"conversation_flow_id": "f1"}
        )
        result = adapter.execute(
            "retell.create_conversation_flow",
            {"nodes": [{"id": "n"}], "start_speaker": "agent", "global_prompt": "g"},
            CREDS,
        )
        client.conversation_flow.create.assert_called_once_with(
            nodes=[{"id": "n"}], start_speaker="agent", global_prompt="g"
        )
        assert result == {"conversation_flow_id": "f1"}

    def test_get_mcp_tools_wraps_list(self):
        adapter, client = _adapter_with_client()
        client.mcp_tool.get_mcp_tools.return_value = [_Model({"name": "lookup"})]
        result = adapter.execute(
            "retell.get_mcp_tools", {"agent_id": "a1", "mcp_id": "m1"}, CREDS
        )
        client.mcp_tool.get_mcp_tools.assert_called_once_with("a1", mcp_id="m1")
        assert result == {"tools": [{"name": "lookup"}]}


class TestKnowledgeBases:
    def test_list_wraps_plain_list(self):
        adapter, client = _adapter_with_client()
        client.knowledge_base.list.return_value = [_Model({"knowledge_base_id": "kb1"})]
        result = adapter.execute("retell.list_knowledge_bases", {}, CREDS)
        assert result == {
            "knowledge_bases": [{"knowledge_base_id": "kb1"}],
            "pagination_key": None,
            "has_more": False,
        }

    def test_add_sources_requires_a_source(self):
        adapter, client = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "retell.add_knowledge_base_sources", {"knowledge_base_id": "kb1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert not client.knowledge_base.add_sources.called

    def test_create_passes_texts(self):
        adapter, client = _adapter_with_client()
        client.knowledge_base.create.return_value = _Model({"knowledge_base_id": "k"})
        texts = [{"title": "FAQ", "text": "Open 9-5"}]
        adapter.execute(
            "retell.create_knowledge_base",
            {"knowledge_base_name": "Docs", "knowledge_base_texts": texts},
            CREDS,
        )
        client.knowledge_base.create.assert_called_once_with(
            knowledge_base_name="Docs", knowledge_base_texts=texts
        )

    def test_delete_source_passes_both_ids(self):
        adapter, client = _adapter_with_client()
        client.knowledge_base.delete_source.return_value = _Model(
            {"knowledge_base_id": "kb1"}
        )
        adapter.execute(
            "retell.delete_knowledge_base_source",
            {"knowledge_base_id": "kb1", "source_id": "s1"},
            CREDS,
        )
        client.knowledge_base.delete_source.assert_called_once_with(
            "s1", knowledge_base_id="kb1"
        )


class TestCallManagement:
    def test_update_call_requires_field(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.update_call", {"call_id": "c1"}, CREDS)

    def test_update_live_call_requires_control_or_override(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.update_live_call", {"call_id": "c1"}, CREDS)

    def test_update_live_call_forwards_control(self):
        adapter, client = _adapter_with_client()
        client.call.update_live.return_value = _Model({"call_id": "c1"})
        control = {"additional_context": "VIP", "trigger_response": True}
        adapter.execute(
            "retell.update_live_call", {"call_id": "c1", "call_control": control}, CREDS
        )
        client.call.update_live.assert_called_once_with("c1", call_control=control)

    def test_register_phone_call_validates_numbers(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.register_phone_call",
                {"agent_id": "a1", "from_number": "415"},
                CREDS,
            )

    def test_list_calls_returns_items_and_total(self):
        adapter, client = _adapter_with_client()
        client.call.list.return_value = _Model(
            {
                "items": [{"call_id": "c1"}],
                "has_more": True,
                "pagination_key": "c1",
                "total": 7,
            }
        )
        result = adapter.execute("retell.list_calls", {"include_total": True}, CREDS)
        client.call.list.assert_called_once_with(include_total=True)
        assert result == {
            "calls": [{"call_id": "c1"}],
            "pagination_key": "c1",
            "has_more": True,
            "total": 7,
        }


class TestChats:
    def test_sms_chat_validates_e164(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.create_sms_chat",
                {"from_number": "+14155550000", "to_number": "4155551111"},
                CREDS,
            )

    def test_chat_completion_calls_sdk(self):
        adapter, client = _adapter_with_client()
        client.chat.create_chat_completion.return_value = _Model(
            {"messages": [{"role": "agent", "content": "Hello"}]}
        )
        result = adapter.execute(
            "retell.create_chat_completion", {"chat_id": "ch1", "content": "hi"}, CREDS
        )
        client.chat.create_chat_completion.assert_called_once_with(
            chat_id="ch1", content="hi"
        )
        assert result["messages"][0]["content"] == "Hello"

    def test_end_chat_returns_ok(self):
        adapter, client = _adapter_with_client()
        result = adapter.execute("retell.end_chat", {"chat_id": "ch1"}, CREDS)
        client.chat.end.assert_called_once_with("ch1")
        assert result == {"ok": True}

    def test_playground_requires_messages_array(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.agent_playground_completion",
                {"agent_id": "a1", "messages": "hi"},
                CREDS,
            )


class TestPhoneNumberRouting:
    def test_buy_maps_legacy_agent_ids_to_weighted_lists(self):
        adapter, client = _adapter_with_client()
        client.phone_number.create.return_value = _Model({"phone_number": "+1415"})
        adapter.execute(
            "retell.buy_phone_number",
            {"area_code": 415, "inbound_agent_id": "a1", "outbound_agent_id": "a2"},
            CREDS,
        )
        client.phone_number.create.assert_called_once_with(
            area_code=415,
            inbound_agents=[{"agent_id": "a1", "weight": 1}],
            outbound_agents=[{"agent_id": "a2", "weight": 1}],
        )

    def test_update_prefers_explicit_weighted_list(self):
        adapter, client = _adapter_with_client()
        client.phone_number.update.return_value = _Model({"phone_number": "+1415"})
        agents = [{"agent_id": "a1", "weight": 0.5}, {"agent_id": "a2", "weight": 0.5}]
        adapter.execute(
            "retell.update_phone_number",
            {
                "phone_number": "+14155550000",
                "inbound_agent_id": "ignored",
                "inbound_agents": agents,
            },
            CREDS,
        )
        client.phone_number.update.assert_called_once_with(
            "+14155550000", inbound_agents=agents
        )

    def test_import_requires_termination_uri(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.import_phone_number", {"phone_number": "+14155550000"}, CREDS
            )

    def test_import_forwards_sip_credentials(self):
        adapter, client = _adapter_with_client()
        client.phone_number.import_.return_value = _Model({"phone_number": "+1415"})
        adapter.execute(
            "retell.import_phone_number",
            {
                "phone_number": "+14155550000",
                "termination_uri": "t.pstn.twilio.com",
                "sip_trunk_auth_username": "u",
                "sip_trunk_auth_password": "p",
            },
            CREDS,
        )
        client.phone_number.import_.assert_called_once_with(
            phone_number="+14155550000",
            termination_uri="t.pstn.twilio.com",
            sip_trunk_auth_username="u",
            sip_trunk_auth_password="p",
        )

    def test_batch_call_forwards_time_window(self):
        adapter, client = _adapter_with_client()
        client.batch_call.create_batch_call.return_value = _Model(
            {"batch_call_id": "b"}
        )
        window = {
            "timezone": "America/New_York",
            "windows": [{"start": 540, "end": 1020}],
        }
        adapter.execute(
            "retell.create_batch_call",
            {
                "from_number": "+14155550000",
                "tasks": [{"to_number": "+14155551111"}],
                "call_time_window": window,
            },
            CREDS,
        )
        client.batch_call.create_batch_call.assert_called_once_with(
            from_number="+14155550000",
            tasks=[{"to_number": "+14155551111"}],
            call_time_window=window,
        )


class TestContacts:
    def test_create_validates_e164(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.create_contact", {"phone_number": "415"}, CREDS)

    def test_list_shapes_page_and_clamps(self):
        adapter, client = _adapter_with_client()
        client.contact.list.return_value = _Model(
            {"items": [{"contact_id": "ct1"}], "has_more": False, "total": 1}
        )
        result = adapter.execute(
            "retell.list_contacts", {"search_query": "ann", "limit": 9999}, CREDS
        )
        client.contact.list.assert_called_once_with(limit=1000, search_query="ann")
        assert result["contacts"] == [{"contact_id": "ct1"}]
        assert result["total"] == 1

    def test_backfill_requires_attributes(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.backfill_contact_analysis_data",
                {"backfill_attributes": []},
                CREDS,
            )

    def test_update_requires_field(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.update_contact", {"contact_id": "ct1"}, CREDS)


class TestAppsAndCRM:
    def test_app_auth_config_secrets_are_scrubbed(self):
        adapter, seen = _http_adapter(
            {
                "app_id": "ap1",
                "auth_config": {
                    "type": "oauth2",
                    "client_id": "cid",
                    "client_secret": "shh",
                    "access_token": "tok",
                },
            }
        )
        result = adapter.execute("retell.get_app", {"app_id": "ap1"}, CREDS)
        assert result["auth_config"] == {"type": "oauth2", "client_id": "cid"}

    def test_list_apps_scrubs_each_app(self):
        adapter, client = _adapter_with_client()
        client.app.list.return_value = _Model(
            {
                "items": [
                    {
                        "app_id": "ap1",
                        "auth_config": {"type": "api_key", "api_key": "k"},
                    }
                ],
                "has_more": False,
            }
        )
        result = adapter.execute("retell.list_apps", {}, CREDS)
        assert result["apps"] == [{"app_id": "ap1", "auth_config": {"type": "api_key"}}]

    def test_create_app_forwards_fields(self):
        adapter, client = _adapter_with_client()
        client.app.create.return_value = _Model({"app_id": "ap1"})
        auth = {"type": "api_key", "api_key": "k"}
        adapter.execute(
            "retell.create_app",
            {"provider": "hubspot", "type": "crm", "auth_config": auth},
            CREDS,
        )
        client.app.create.assert_called_once_with(
            provider="hubspot", type="crm", auth_config=auth
        )

    def test_update_crm_config_requires_field(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.update_crm_config", {}, CREDS)


class TestTests:
    def test_list_test_definitions_requires_type(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute("retell.list_test_case_definitions", {}, CREDS)

    def test_create_definition_requires_all_fields(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.create_test_case_definition",
                {"name": "n", "user_prompt": "p", "metrics": ["m"]},
                CREDS,
            )

    def test_batch_test_requires_ids(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError):
            adapter.execute(
                "retell.create_batch_test",
                {
                    "response_engine": {"type": "retell-llm", "llm_id": "l1"},
                    "test_case_definition_ids": [],
                },
                CREDS,
            )

    def test_list_test_runs_shapes_page(self):
        adapter, client = _adapter_with_client()
        client.tests.list_test_runs.return_value = _Model(
            {"items": [{"test_case_job_id": "r1"}], "has_more": False}
        )
        result = adapter.execute(
            "retell.list_test_runs", {"test_case_batch_job_id": "b1"}, CREDS
        )
        client.tests.list_test_runs.assert_called_once_with("b1")
        assert result["test_runs"] == [{"test_case_job_id": "r1"}]


class TestAccount:
    def test_concurrency(self):
        adapter, client = _adapter_with_client()
        client.concurrency.retrieve.return_value = _Model({"concurrency_limit": 20})
        assert adapter.execute("retell.get_concurrency", {}, CREDS) == {
            "concurrency_limit": 20
        }

    def test_api_key_info(self):
        adapter, client = _adapter_with_client()
        client.identity.retrieve.return_value = _Model(
            {"org_id": "o", "org_name": "Org"}
        )
        result = adapter.execute("retell.get_api_key_info", {}, CREDS)
        assert result == {"org_id": "o", "org_name": "Org"}

    def test_export_requests_page(self):
        adapter, client = _adapter_with_client()
        client.export_request.list.return_value = _Model(
            {"items": [{"export_request_id": "e1"}], "has_more": False}
        )
        result = adapter.execute("retell.list_export_requests", {}, CREDS)
        assert result["export_requests"] == [{"export_request_id": "e1"}]


def _sample(schema, name):
    if "oneOf" in schema:
        return _sample(schema["oneOf"][0], name)
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "array":
        return [_sample(schema.get("items", {"type": "string"}), name)]
    if kind == "object":
        props = schema.get("properties", {})
        return {key: _sample(sub, key) for key, sub in props.items()} or {"k": "v"}
    if kind == "integer":
        return schema.get("minimum", 1) or 1
    if kind == "number":
        return schema.get("minimum", 0.5)
    if kind == "boolean":
        return True
    if "number" in name or name in ("fallback_number",):
        return "+14155551234"
    return "x1"


def _full_params(capability):
    props = capability["parameter_schema"].get("properties", {})
    params = {key: _sample(sub, key) for key, sub in props.items()}
    if capability["capability_id"] == "retell.create_batch_call":
        params["tasks"] = [{"to_number": "+14155551234"}]
    return params


class TestSDKSignatures:
    @pytest.mark.parametrize(
        "capability",
        [pytest.param(c, id=c["capability_id"]) for c in CAPABILITIES],
    )
    def test_every_schema_property_fits_the_sdk(self, capability):
        adapter, _ = _adapter_with_client()
        try:
            adapter.execute(
                capability["capability_id"], _full_params(capability), CREDS
            )
        except ExecutionError as e:
            pytest.fail(f"{e.code}: {e.message}")


class TestAgentTransferFlag:
    def test_update_agent_does_not_forward_is_transfer_agent(self):
        adapter, client = _adapter_with_client()
        client.agent.update.return_value = _Model({"agent_id": "a1"})
        adapter.execute(
            "retell.update_agent",
            {"agent_id": "a1", "agent_name": "n", "is_transfer_agent": True},
            CREDS,
        )
        client.agent.update.assert_called_once_with("a1", agent_name="n")

    def test_create_agent_forwards_is_transfer_agent(self):
        adapter, client = _adapter_with_client()
        client.agent.create.return_value = _Model({"agent_id": "a1"})
        adapter.execute(
            "retell.create_agent",
            {
                "voice_id": "v",
                "response_engine": {"type": "retell-llm", "llm_id": "l"},
                "is_transfer_agent": True,
            },
            CREDS,
        )
        assert client.agent.create.call_args.kwargs["is_transfer_agent"] is True

    def test_transfer_flag_only_in_create_schema(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        create = by_id["retell.create_agent"]["parameter_schema"]["properties"]
        update = by_id["retell.update_agent"]["parameter_schema"]["properties"]
        assert "is_transfer_agent" in create
        assert "is_transfer_agent" not in update


class TestSchemaFidelity:
    def test_language_accepts_locale_list_and_no_multi(self):
        adapter, client = _adapter_with_client()
        client.agent.update.return_value = _Model({"agent_id": "a1"})
        adapter.execute(
            "retell.update_agent",
            {"agent_id": "a1", "language": ["en-US", "es-ES"]},
            CREDS,
        )
        client.agent.update.assert_called_once_with("a1", language=["en-US", "es-ES"])
        from capabilities import _LANGUAGE_ENUM, _LANGUAGE_PROP

        assert "multi" not in _LANGUAGE_ENUM
        assert {"pl-PL", "sv-SE", "en-IN"} <= set(_LANGUAGE_ENUM)
        assert [b["type"] for b in _LANGUAGE_PROP["oneOf"]] == ["string", "array"]

    def test_llm_model_enum_has_no_retired_models(self):
        from capabilities import _LLM_MODEL_ENUM

        assert not {"gpt-4o", "gpt-4o-mini", "claude-3.5-sonnet"} & set(_LLM_MODEL_ENUM)

    def test_update_chat_storage_setting_excludes_pii_mode(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "retell.update_chat"
        )
        enum = cap["parameter_schema"]["properties"]["data_storage_setting"]["enum"]
        assert enum == ["everything", "basic_attributes_only"]

    @pytest.mark.parametrize(
        "capability", ["retell.import_phone_number", "retell.update_phone_number"]
    )
    def test_codecs_declared_and_forwarded(self, capability):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        assert "codecs" in cap["parameter_schema"]["properties"]
        adapter, client = _adapter_with_client()
        params = {
            "phone_number": "+14155551234",
            "termination_uri": "t.pstn.twilio.com",
            "codecs": ["PCMU"],
        }
        adapter.execute(capability, params, CREDS)
        method = (
            client.phone_number.import_
            if capability == "retell.import_phone_number"
            else client.phone_number.update
        )
        assert method.call_args.kwargs["codecs"] == ["PCMU"]


class TestListLimits:
    def test_non_numeric_limit_is_bad_request(self):
        adapter, _ = _adapter_with_client()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("retell.list_agents", {"limit": "ten"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_calls_passes_page_keys(self):
        adapter, client = _adapter_with_client()
        client.call.list.return_value = _Model({"items": [], "has_more": False})
        adapter.execute(
            "retell.list_calls",
            {"limit": "50", "pagination_key": "k", "sort_order": "ascending"},
            CREDS,
        )
        client.call.list.assert_called_once_with(
            limit=50, pagination_key="k", sort_order="ascending"
        )
