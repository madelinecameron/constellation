"""Retell AI connector adapter — pure business logic, no gRPC/proto.

Uses the official ``retell-sdk`` Python SDK rather than hand-rolling URLs.
Retell's REST surface mixes ``/v2/...``, unversioned, and underscore-vs-dash
naming across resource families; the SDK encodes the correct paths and
tracks them as the provider's API evolves.

Auth: ``api_key`` — a single account-wide secret created in the Retell
dashboard. Passed to ``Retell(api_key=...)`` per invocation.

Docs: https://docs.retellai.com/api-references
"""

from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    probe_verify,
)
from retell import Retell
from retell import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    RetellError,
    UnprocessableEntityError,
)


_PAGE_KEYS = ("limit", "pagination_key", "sort_order")

_AGENT_OPTIONAL_FIELDS = (
    "agent_name",
    "language",
    "webhook_url",
    "voice_temperature",
    "voice_speed",
    "interruption_sensitivity",
    "responsiveness",
    "enable_backchannel",
    "boosted_keywords",
    "end_call_after_silence_ms",
    "max_call_duration_ms",
    "voice_model",
    "fallback_voice_ids",
    "volume",
    "ambient_sound",
    "ambient_sound_volume",
    "backchannel_frequency",
    "backchannel_words",
    "begin_message_delay_ms",
    "reminder_trigger_ms",
    "reminder_max_count",
    "ring_duration_ms",
    "allow_user_dtmf",
    "stt_mode",
    "denoising_mode",
    "voicemail_option",
    "post_call_analysis_data",
    "post_call_analysis_model",
    "pronunciation_dictionary",
    "webhook_events",
    "webhook_timeout_ms",
    "timezone",
    "data_storage_setting",
    "data_storage_retention_days",
    "pii_config",
    "version_title",
    "version_description",
)

_CHAT_AGENT_OPTIONAL_FIELDS = (
    "agent_name",
    "language",
    "webhook_url",
    "webhook_events",
    "webhook_timeout_ms",
    "auto_close_message",
    "end_chat_after_silence_ms",
    "post_chat_analysis_data",
    "post_chat_analysis_model",
    "timezone",
    "data_storage_setting",
    "data_storage_retention_days",
    "pii_config",
    "version_title",
)

_LLM_OPTIONAL_FIELDS = (
    "model",
    "general_prompt",
    "begin_message",
    "general_tools",
    "model_temperature",
    "states",
    "starting_state",
    "start_speaker",
    "begin_after_user_silence_ms",
    "default_dynamic_variables",
    "knowledge_base_ids",
    "kb_config",
    "model_high_priority",
    "tool_call_strict_mode",
    "s2s_model",
    "mcps",
)

_CONVERSATION_FLOW_OPTIONAL_FIELDS = (
    "global_prompt",
    "start_node_id",
    "tools",
    "model_choice",
    "model_temperature",
    "knowledge_base_ids",
    "kb_config",
    "default_dynamic_variables",
    "components",
    "mcps",
    "begin_after_user_silence_ms",
    "flex_mode",
    "notes",
    "tool_call_strict_mode",
)

_COMPONENT_OPTIONAL_FIELDS = (
    "start_node_id",
    "tools",
    "mcps",
    "notes",
    "flex_mode",
    "begin_tag_display_position",
)

_PHONE_NUMBER_ROUTING_FIELDS = (
    "nickname",
    "inbound_agents",
    "outbound_agents",
    "inbound_webhook_url",
    "allowed_inbound_country_list",
    "allowed_outbound_country_list",
)

_CONTACT_FIELDS = (
    "first_name",
    "last_name",
    "custom_fields",
    "contact_tag_ids",
    "do_not_call",
    "contact_memory",
)

_APP_FIELDS = ("name", "auth_config", "crm_config", "tenant_id", "tenant_url")

_APP_AUTH_CONFIG_SAFE_KEYS = ("type", "client_id", "username")


class RetellAdapter:
    def __init__(self) -> None:
        # Injected for tests — production passes nothing and a real Retell
        # client is built per-call from credentials.
        self._client_factory = lambda api_key: Retell(api_key=api_key)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "retell.list_agents": self._list_agents,
            "retell.get_agent": self._get_agent,
            "retell.create_agent": self._create_agent,
            "retell.update_agent": self._update_agent,
            "retell.delete_agent": self._delete_agent,
            "retell.list_agent_versions": self._list_agent_versions,
            "retell.create_agent_version": self._create_agent_version,
            "retell.publish_agent": self._publish_agent,
            "retell.delete_agent_version": self._delete_agent_version,
            "retell.repair_agent": self._repair_agent,
            "retell.list_chat_agents": self._list_chat_agents,
            "retell.get_chat_agent": self._get_chat_agent,
            "retell.create_chat_agent": self._create_chat_agent,
            "retell.update_chat_agent": self._update_chat_agent,
            "retell.delete_chat_agent": self._delete_chat_agent,
            "retell.create_chat_agent_version": self._create_chat_agent_version,
            "retell.publish_chat_agent": self._publish_chat_agent,
            "retell.delete_chat_agent_version": self._delete_chat_agent_version,
            "retell.list_voices": self._list_voices,
            "retell.get_voice": self._get_voice,
            "retell.search_voices": self._search_voices,
            "retell.add_voice": self._add_voice,
            "retell.list_llms": self._list_llms,
            "retell.get_llm": self._get_llm,
            "retell.create_llm": self._create_llm,
            "retell.update_llm": self._update_llm,
            "retell.delete_llm": self._delete_llm,
            "retell.list_conversation_flows": self._list_conversation_flows,
            "retell.get_conversation_flow": self._get_conversation_flow,
            "retell.create_conversation_flow": self._create_conversation_flow,
            "retell.update_conversation_flow": self._update_conversation_flow,
            "retell.delete_conversation_flow": self._delete_conversation_flow,
            "retell.list_conversation_flow_components": (
                self._list_conversation_flow_components
            ),
            "retell.get_conversation_flow_component": (
                self._get_conversation_flow_component
            ),
            "retell.create_conversation_flow_component": (
                self._create_conversation_flow_component
            ),
            "retell.update_conversation_flow_component": (
                self._update_conversation_flow_component
            ),
            "retell.delete_conversation_flow_component": (
                self._delete_conversation_flow_component
            ),
            "retell.get_mcp_tools": self._get_mcp_tools,
            "retell.list_knowledge_bases": self._list_knowledge_bases,
            "retell.get_knowledge_base": self._get_knowledge_base,
            "retell.create_knowledge_base": self._create_knowledge_base,
            "retell.delete_knowledge_base": self._delete_knowledge_base,
            "retell.add_knowledge_base_sources": self._add_knowledge_base_sources,
            "retell.delete_knowledge_base_source": self._delete_knowledge_base_source,
            "retell.create_phone_call": self._create_phone_call,
            "retell.create_web_call": self._create_web_call,
            "retell.register_phone_call": self._register_phone_call,
            "retell.get_call": self._get_call,
            "retell.list_calls": self._list_calls,
            "retell.end_call": self._end_call,
            "retell.update_call": self._update_call,
            "retell.update_live_call": self._update_live_call,
            "retell.delete_call": self._delete_call,
            "retell.rerun_call_analysis": self._rerun_call_analysis,
            "retell.create_chat": self._create_chat,
            "retell.create_sms_chat": self._create_sms_chat,
            "retell.create_chat_completion": self._create_chat_completion,
            "retell.get_chat": self._get_chat,
            "retell.list_chats": self._list_chats,
            "retell.update_chat": self._update_chat,
            "retell.end_chat": self._end_chat,
            "retell.delete_chat": self._delete_chat,
            "retell.rerun_chat_analysis": self._rerun_chat_analysis,
            "retell.agent_playground_completion": self._agent_playground_completion,
            "retell.list_phone_numbers": self._list_phone_numbers,
            "retell.get_phone_number": self._get_phone_number,
            "retell.buy_phone_number": self._buy_phone_number,
            "retell.import_phone_number": self._import_phone_number,
            "retell.update_phone_number": self._update_phone_number,
            "retell.delete_phone_number": self._delete_phone_number,
            "retell.create_batch_call": self._create_batch_call,
            "retell.list_contacts": self._list_contacts,
            "retell.get_contact": self._get_contact,
            "retell.get_contact_by_phone": self._get_contact_by_phone,
            "retell.create_contact": self._create_contact,
            "retell.update_contact": self._update_contact,
            "retell.delete_contact": self._delete_contact,
            "retell.list_contact_conversations": self._list_contact_conversations,
            "retell.backfill_contact_analysis_data": (
                self._backfill_contact_analysis_data
            ),
            "retell.get_contact_backfill_status": self._get_contact_backfill_status,
            "retell.get_contact_import": self._get_contact_import,
            "retell.list_apps": self._list_apps,
            "retell.get_app": self._get_app,
            "retell.create_app": self._create_app,
            "retell.update_app": self._update_app,
            "retell.delete_app": self._delete_app,
            "retell.list_app_usages": self._list_app_usages,
            "retell.test_app_auth": self._test_app_auth,
            "retell.get_app_tool_schema": self._get_app_tool_schema,
            "retell.get_crm_config": self._get_crm_config,
            "retell.update_crm_config": self._update_crm_config,
            "retell.get_crm_schema": self._get_crm_schema,
            "retell.run_crm_sync_job": self._run_crm_sync_job,
            "retell.get_crm_sync_job_status": self._get_crm_sync_job_status,
            "retell.list_test_case_definitions": self._list_test_case_definitions,
            "retell.get_test_case_definition": self._get_test_case_definition,
            "retell.create_test_case_definition": self._create_test_case_definition,
            "retell.update_test_case_definition": self._update_test_case_definition,
            "retell.delete_test_case_definition": self._delete_test_case_definition,
            "retell.create_batch_test": self._create_batch_test,
            "retell.get_batch_test": self._get_batch_test,
            "retell.list_batch_tests": self._list_batch_tests,
            "retell.get_test_run": self._get_test_run,
            "retell.list_test_runs": self._list_test_runs,
            "retell.get_concurrency": self._get_concurrency,
            "retell.get_api_key_info": self._get_api_key_info,
            "retell.list_export_requests": self._list_export_requests,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        client = self._build_client(credentials)
        with _sdk_errors_as_execution_errors():
            return handler(params, client)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "retell.get_api_key_info", credentials)

    def _build_client(self, credentials: dict) -> Retell:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(INVALID_TOKEN, "api_key is required in credentials")
        return self._client_factory(api_key)

    # -- Agents --------------------------------------------------------------

    def _list_agents(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS + ("filter_criteria",))
        _clamp_limit(kwargs, 1000)
        return _page(client.agent.list(**kwargs), "agents")

    def _get_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, ("version",))
        return _dump(client.agent.retrieve(agent_id, **kwargs))

    def _create_agent(self, params: dict, client: Retell) -> dict:
        voice_id = _required(params, "voice_id")
        response_engine = _required(params, "response_engine")
        kwargs: dict[str, Any] = {
            "voice_id": voice_id,
            "response_engine": response_engine,
        }
        kwargs.update(_pick(params, _AGENT_OPTIONAL_FIELDS + ("is_transfer_agent",)))
        return _dump(client.agent.create(**kwargs))

    def _update_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, _AGENT_OPTIONAL_FIELDS + ("voice_id", "response_engine"))
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        kwargs.update(_pick(params, ("version",)))
        return _dump(client.agent.update(agent_id, **kwargs))

    def _delete_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        client.agent.delete(agent_id)
        return {"ok": True}

    def _list_agent_versions(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.agent.list_versions(agent_id, **kwargs), "versions")

    def _create_agent_version(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        base_version = _required(params, "base_version")
        return _dump(client.agent.create_version(agent_id, base_version=base_version))

    def _publish_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        version = _required(params, "version")
        kwargs = _pick(params, ("version_title", "version_description"))
        result = client.agent.publish(agent_id, version=version, **kwargs)
        return _ok_or_dump(result)

    def _delete_agent_version(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        version = _required(params, "version")
        client.agent.delete_version(agent_id, version=version)
        return {"ok": True}

    def _repair_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, ("version",))
        return _dump(client.agent.repair(agent_id, **kwargs))

    # -- Chat agents ---------------------------------------------------------

    def _list_chat_agents(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        criteria: dict[str, Any] = {
            "channel": {"op": "eq", "type": "string", "value": "chat"}
        }
        if params.get("query"):
            criteria["query"] = params["query"]
        kwargs["filter_criteria"] = criteria
        return _page(client.chat_agent.list(**kwargs), "chat_agents")

    def _get_chat_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, ("version",))
        return _dump(client.chat_agent.retrieve(agent_id, **kwargs))

    def _create_chat_agent(self, params: dict, client: Retell) -> dict:
        response_engine = _required(params, "response_engine")
        kwargs: dict[str, Any] = {"response_engine": response_engine}
        kwargs.update(_pick(params, _CHAT_AGENT_OPTIONAL_FIELDS))
        return _dump(client.chat_agent.create(**kwargs))

    def _update_chat_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        kwargs = _pick(params, _CHAT_AGENT_OPTIONAL_FIELDS + ("response_engine",))
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        kwargs.update(_pick(params, ("version",)))
        return _dump(client.chat_agent.update(agent_id, **kwargs))

    def _delete_chat_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        client.chat_agent.delete(agent_id)
        return {"ok": True}

    def _create_chat_agent_version(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        base_version = _required(params, "base_version")
        return _dump(
            client.chat_agent.create_version(agent_id, base_version=base_version)
        )

    def _publish_chat_agent(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        version = _required(params, "version")
        kwargs = _pick(params, ("version_title", "version_description"))
        result = client.chat_agent.publish(agent_id, version=version, **kwargs)
        return _ok_or_dump(result)

    def _delete_chat_agent_version(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        version = _required(params, "version")
        client.chat_agent.delete_version(agent_id, version=version)
        return {"ok": True}

    # -- Voices --------------------------------------------------------------

    def _list_voices(self, params: dict, client: Retell) -> dict:
        voices = client.voice.list()
        return {"voices": [_dump(v) for v in voices]}

    def _get_voice(self, params: dict, client: Retell) -> dict:
        voice_id = _segment(params, "voice_id")
        return _dump(client.voice.retrieve(voice_id))

    def _search_voices(self, params: dict, client: Retell) -> dict:
        search_query = _required(params, "search_query")
        kwargs = _pick(params, ("voice_provider",))
        return _dump(client.voice.search(search_query=search_query, **kwargs))

    def _add_voice(self, params: dict, client: Retell) -> dict:
        provider_voice_id = _required(params, "provider_voice_id")
        voice_name = _required(params, "voice_name")
        kwargs = _pick(params, ("voice_provider", "public_user_id"))
        return _dump(
            client.voice.add_resource(
                provider_voice_id=provider_voice_id, voice_name=voice_name, **kwargs
            )
        )

    # -- LLMs ----------------------------------------------------------------

    def _list_llms(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.llm.list(**kwargs), "llms")

    def _get_llm(self, params: dict, client: Retell) -> dict:
        llm_id = _segment(params, "llm_id")
        kwargs = _pick(params, ("version",))
        return _dump(client.llm.retrieve(llm_id, **kwargs))

    def _create_llm(self, params: dict, client: Retell) -> dict:
        general_prompt = _required(params, "general_prompt")
        kwargs: dict[str, Any] = {"general_prompt": general_prompt}
        kwargs.update(_pick(params, _LLM_OPTIONAL_FIELDS))
        return _dump(client.llm.create(**kwargs))

    def _update_llm(self, params: dict, client: Retell) -> dict:
        llm_id = _segment(params, "llm_id")
        kwargs = _pick(params, _LLM_OPTIONAL_FIELDS)
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        kwargs.update(_pick(params, ("version",)))
        return _dump(client.llm.update(llm_id, **kwargs))

    def _delete_llm(self, params: dict, client: Retell) -> dict:
        llm_id = _segment(params, "llm_id")
        kwargs = _pick(params, ("force_delete",))
        client.llm.delete(llm_id, **kwargs)
        return {"ok": True}

    # -- Conversation flows --------------------------------------------------

    def _list_conversation_flows(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.conversation_flow.list(**kwargs), "conversation_flows")

    def _get_conversation_flow(self, params: dict, client: Retell) -> dict:
        flow_id = _segment(params, "conversation_flow_id")
        kwargs = _pick(params, ("version",))
        return _dump(client.conversation_flow.retrieve(flow_id, **kwargs))

    def _create_conversation_flow(self, params: dict, client: Retell) -> dict:
        nodes = _required(params, "nodes")
        start_speaker = _required(params, "start_speaker")
        kwargs: dict[str, Any] = {"nodes": nodes, "start_speaker": start_speaker}
        kwargs.update(_pick(params, _CONVERSATION_FLOW_OPTIONAL_FIELDS))
        return _dump(client.conversation_flow.create(**kwargs))

    def _update_conversation_flow(self, params: dict, client: Retell) -> dict:
        flow_id = _segment(params, "conversation_flow_id")
        kwargs = _pick(
            params, _CONVERSATION_FLOW_OPTIONAL_FIELDS + ("nodes", "start_speaker")
        )
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        kwargs.update(_pick(params, ("version",)))
        return _dump(client.conversation_flow.update(flow_id, **kwargs))

    def _delete_conversation_flow(self, params: dict, client: Retell) -> dict:
        flow_id = _segment(params, "conversation_flow_id")
        kwargs = _pick(params, ("force_delete",))
        client.conversation_flow.delete(flow_id, **kwargs)
        return {"ok": True}

    def _list_conversation_flow_components(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(
            client.conversation_flow_component.list(**kwargs),
            "conversation_flow_components",
        )

    def _get_conversation_flow_component(self, params: dict, client: Retell) -> dict:
        component_id = _segment(params, "conversation_flow_component_id")
        return _dump(client.conversation_flow_component.retrieve(component_id))

    def _create_conversation_flow_component(self, params: dict, client: Retell) -> dict:
        name = _required(params, "name")
        nodes = _required(params, "nodes")
        kwargs: dict[str, Any] = {"name": name, "nodes": nodes}
        kwargs.update(_pick(params, _COMPONENT_OPTIONAL_FIELDS))
        return _dump(client.conversation_flow_component.create(**kwargs))

    def _update_conversation_flow_component(self, params: dict, client: Retell) -> dict:
        component_id = _segment(params, "conversation_flow_component_id")
        kwargs = _pick(params, _COMPONENT_OPTIONAL_FIELDS + ("name", "nodes"))
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.conversation_flow_component.update(component_id, **kwargs))

    def _delete_conversation_flow_component(self, params: dict, client: Retell) -> dict:
        component_id = _segment(params, "conversation_flow_component_id")
        client.conversation_flow_component.delete(component_id)
        return {"ok": True}

    def _get_mcp_tools(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        mcp_id = _required(params, "mcp_id")
        kwargs = _pick(params, ("component_id", "version"))
        result = _dump(client.mcp_tool.get_mcp_tools(agent_id, mcp_id=mcp_id, **kwargs))
        if isinstance(result, list):
            return {"tools": result}
        return result

    # -- Knowledge bases -----------------------------------------------------

    def _list_knowledge_bases(self, params: dict, client: Retell) -> dict:
        return _page(client.knowledge_base.list(), "knowledge_bases")

    def _get_knowledge_base(self, params: dict, client: Retell) -> dict:
        kb_id = _segment(params, "knowledge_base_id")
        return _dump(client.knowledge_base.retrieve(kb_id))

    def _create_knowledge_base(self, params: dict, client: Retell) -> dict:
        name = _required(params, "knowledge_base_name")
        kwargs: dict[str, Any] = {"knowledge_base_name": name}
        kwargs.update(
            _pick(
                params,
                (
                    "knowledge_base_texts",
                    "knowledge_base_urls",
                    "enable_auto_refresh",
                    "max_chunk_size",
                    "min_chunk_size",
                ),
            )
        )
        return _dump(client.knowledge_base.create(**kwargs))

    def _delete_knowledge_base(self, params: dict, client: Retell) -> dict:
        kb_id = _segment(params, "knowledge_base_id")
        client.knowledge_base.delete(kb_id)
        return {"ok": True}

    def _add_knowledge_base_sources(self, params: dict, client: Retell) -> dict:
        kb_id = _segment(params, "knowledge_base_id")
        kwargs = _pick(params, ("knowledge_base_texts", "knowledge_base_urls"))
        if not kwargs:
            raise ExecutionError(
                BAD_REQUEST,
                "provide knowledge_base_texts or knowledge_base_urls",
            )
        return _dump(client.knowledge_base.add_sources(kb_id, **kwargs))

    def _delete_knowledge_base_source(self, params: dict, client: Retell) -> dict:
        kb_id = _segment(params, "knowledge_base_id")
        source_id = _segment(params, "source_id")
        return _ok_or_dump(
            client.knowledge_base.delete_source(source_id, knowledge_base_id=kb_id)
        )

    # -- Calls ---------------------------------------------------------------

    def _create_phone_call(self, params: dict, client: Retell) -> dict:
        from_number = _required(params, "from_number")
        to_number = _required(params, "to_number")
        _validate_e164(from_number, "from_number")
        _validate_e164(to_number, "to_number")
        kwargs: dict[str, Any] = {"from_number": from_number, "to_number": to_number}
        kwargs.update(
            _pick(
                params,
                (
                    "override_agent_id",
                    "override_agent_version",
                    "metadata",
                    "retell_llm_dynamic_variables",
                    "custom_sip_headers",
                    "honor_internal_dnc",
                    "idempotency_key",
                ),
            )
        )
        return _dump(client.call.create_phone_call(**kwargs))

    def _create_web_call(self, params: dict, client: Retell) -> dict:
        agent_id = _required(params, "agent_id")
        kwargs: dict[str, Any] = {"agent_id": agent_id}
        kwargs.update(
            _pick(params, ("agent_version", "metadata", "retell_llm_dynamic_variables"))
        )
        return _dump(client.call.create_web_call(**kwargs))

    def _register_phone_call(self, params: dict, client: Retell) -> dict:
        agent_id = _required(params, "agent_id")
        for field in ("from_number", "to_number"):
            if params.get(field) is not None:
                _validate_e164(params[field], field)
        kwargs: dict[str, Any] = {"agent_id": agent_id}
        kwargs.update(
            _pick(
                params,
                (
                    "agent_version",
                    "direction",
                    "from_number",
                    "to_number",
                    "metadata",
                    "retell_llm_dynamic_variables",
                ),
            )
        )
        return _dump(client.call.register_phone_call(**kwargs))

    def _get_call(self, params: dict, client: Retell) -> dict:
        call_id = _segment(params, "call_id")
        return _dump(client.call.retrieve(call_id))

    def _list_calls(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(
            params, _PAGE_KEYS + ("filter_criteria", "include_total", "skip")
        )
        _clamp_limit(kwargs, 1000)
        return _page(client.call.list(**kwargs), "calls")

    def _end_call(self, params: dict, client: Retell) -> dict:
        # Retell's REST endpoint is /end-call but the SDK method is .stop —
        # the latter is authoritative; the docs lag the SDK on a few names.
        call_id = _segment(params, "call_id")
        client.call.stop(call_id)
        return {"ok": True}

    def _update_call(self, params: dict, client: Retell) -> dict:
        call_id = _segment(params, "call_id")
        kwargs = _pick(
            params, ("metadata", "custom_attributes", "data_storage_setting")
        )
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.call.update(call_id, **kwargs))

    def _update_live_call(self, params: dict, client: Retell) -> dict:
        call_id = _segment(params, "call_id")
        kwargs = _pick(params, ("call_control", "fields_to_override"))
        if not kwargs:
            raise ExecutionError(
                BAD_REQUEST, "provide call_control or fields_to_override"
            )
        return _dump(client.call.update_live(call_id, **kwargs))

    def _delete_call(self, params: dict, client: Retell) -> dict:
        call_id = _segment(params, "call_id")
        client.call.delete(call_id)
        return {"ok": True}

    def _rerun_call_analysis(self, params: dict, client: Retell) -> dict:
        call_id = _segment(params, "call_id")
        return _ok_or_dump(client.call.rerun_analysis(call_id))

    # -- Chats ---------------------------------------------------------------

    def _create_chat(self, params: dict, client: Retell) -> dict:
        agent_id = _required(params, "agent_id")
        kwargs: dict[str, Any] = {"agent_id": agent_id}
        kwargs.update(
            _pick(params, ("agent_version", "metadata", "retell_llm_dynamic_variables"))
        )
        return _dump(client.chat.create(**kwargs))

    def _create_sms_chat(self, params: dict, client: Retell) -> dict:
        from_number = _required(params, "from_number")
        to_number = _required(params, "to_number")
        _validate_e164(from_number, "from_number")
        _validate_e164(to_number, "to_number")
        kwargs: dict[str, Any] = {"from_number": from_number, "to_number": to_number}
        kwargs.update(
            _pick(
                params,
                (
                    "override_agent_id",
                    "override_agent_version",
                    "metadata",
                    "retell_llm_dynamic_variables",
                    "honor_internal_dnc",
                ),
            )
        )
        return _dump(client.chat.create_sms_chat(**kwargs))

    def _create_chat_completion(self, params: dict, client: Retell) -> dict:
        chat_id = _required(params, "chat_id")
        content = _required(params, "content")
        return _dump(
            client.chat.create_chat_completion(chat_id=chat_id, content=content)
        )

    def _get_chat(self, params: dict, client: Retell) -> dict:
        chat_id = _segment(params, "chat_id")
        return _dump(client.chat.retrieve(chat_id))

    def _list_chats(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(
            params, _PAGE_KEYS + ("filter_criteria", "include_total", "skip")
        )
        _clamp_limit(kwargs, 1000)
        return _page(client.chat.list(**kwargs), "chats")

    def _update_chat(self, params: dict, client: Retell) -> dict:
        chat_id = _segment(params, "chat_id")
        kwargs = _pick(
            params,
            (
                "metadata",
                "custom_attributes",
                "data_storage_setting",
                "override_dynamic_variables",
            ),
        )
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.chat.update(chat_id, **kwargs))

    def _end_chat(self, params: dict, client: Retell) -> dict:
        chat_id = _segment(params, "chat_id")
        client.chat.end(chat_id)
        return {"ok": True}

    def _delete_chat(self, params: dict, client: Retell) -> dict:
        chat_id = _segment(params, "chat_id")
        client.chat.delete(chat_id)
        return {"ok": True}

    def _rerun_chat_analysis(self, params: dict, client: Retell) -> dict:
        chat_id = _segment(params, "chat_id")
        return _ok_or_dump(client.chat.rerun_analysis(chat_id))

    def _agent_playground_completion(self, params: dict, client: Retell) -> dict:
        agent_id = _segment(params, "agent_id")
        messages = params.get("messages")
        if not isinstance(messages, list):
            raise ExecutionError(BAD_REQUEST, "messages must be an array")
        kwargs = _pick(
            params,
            (
                "version",
                "component_id",
                "current_node_id",
                "current_state",
                "dynamic_variables",
                "tool_mocks",
            ),
        )
        return _dump(
            client.playground.completion(agent_id, messages=messages, **kwargs)
        )

    # -- Phone numbers -------------------------------------------------------

    def _list_phone_numbers(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.phone_number.list(**kwargs), "phone_numbers")

    def _get_phone_number(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        return _dump(client.phone_number.retrieve(phone_number))

    def _buy_phone_number(self, params: dict, client: Retell) -> dict:
        # Capability id retained for backward compatibility with stored
        # grants; the SDK method is phone_number.create (Retell purchases
        # a new number rather than "buying" an existing one).
        if params.get("phone_number") is not None:
            _validate_e164(params["phone_number"], "phone_number")
        kwargs = _pick(
            params,
            _PHONE_NUMBER_ROUTING_FIELDS
            + ("fallback_number", "area_code", "country_code", "toll_free")
            + ("number_provider", "phone_number"),
        )
        kwargs.update(_legacy_agent_weights(params))
        return _dump(client.phone_number.create(**kwargs))

    def _import_phone_number(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        termination_uri = _required(params, "termination_uri")
        kwargs: dict[str, Any] = {
            "phone_number": phone_number,
            "termination_uri": termination_uri,
        }
        kwargs.update(
            _pick(
                params,
                _PHONE_NUMBER_ROUTING_FIELDS
                + (
                    "sip_trunk_auth_username",
                    "sip_trunk_auth_password",
                    "transport",
                    "codecs",
                ),
            )
        )
        return _dump(client.phone_number.import_(**kwargs))

    def _update_phone_number(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        kwargs = _pick(
            params,
            _PHONE_NUMBER_ROUTING_FIELDS
            + (
                "fallback_number",
                "inbound_sms_agents",
                "outbound_sms_agents",
                "inbound_sms_webhook_url",
                "termination_uri",
                "auth_username",
                "auth_password",
                "transport",
                "codecs",
            ),
        )
        kwargs.update(_legacy_agent_weights(params))
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.phone_number.update(phone_number, **kwargs))

    def _delete_phone_number(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        client.phone_number.delete(phone_number)
        return {"ok": True}

    def _create_batch_call(self, params: dict, client: Retell) -> dict:
        from_number = _required(params, "from_number")
        _validate_e164(from_number, "from_number")
        tasks = params.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            raise ExecutionError(BAD_REQUEST, "tasks must be a non-empty array")
        if len(tasks) > 1000:
            raise ExecutionError(BAD_REQUEST, "tasks may contain at most 1000 entries")
        for i, task in enumerate(tasks):
            if not isinstance(task, dict) or not task.get("to_number"):
                raise ExecutionError(BAD_REQUEST, f"tasks[{i}].to_number is required")
            _validate_e164(task["to_number"], f"tasks[{i}].to_number")
        kwargs: dict[str, Any] = {"from_number": from_number, "tasks": tasks}
        kwargs.update(
            _pick(
                params,
                (
                    "name",
                    "trigger_timestamp",
                    "call_time_window",
                    "reserved_concurrency",
                ),
            )
        )
        return _dump(client.batch_call.create_batch_call(**kwargs))

    # -- Contacts ------------------------------------------------------------

    def _list_contacts(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(
            params,
            _PAGE_KEYS
            + ("filter_criteria", "search_query", "skip", "excluded_contact_ids"),
        )
        _clamp_limit(kwargs, 1000)
        return _page(client.contact.list(**kwargs), "contacts")

    def _get_contact(self, params: dict, client: Retell) -> dict:
        contact_id = _segment(params, "contact_id")
        return _dump(client.contact.get(contact_id))

    def _get_contact_by_phone(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        return _dump(client.contact.get_by_phone(phone_number))

    def _create_contact(self, params: dict, client: Retell) -> dict:
        phone_number = _required(params, "phone_number")
        _validate_e164(phone_number, "phone_number")
        kwargs: dict[str, Any] = {"phone_number": phone_number}
        kwargs.update(_pick(params, _CONTACT_FIELDS))
        return _dump(client.contact.create(**kwargs))

    def _update_contact(self, params: dict, client: Retell) -> dict:
        contact_id = _segment(params, "contact_id")
        kwargs = _pick(params, _CONTACT_FIELDS)
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.contact.update(contact_id, **kwargs))

    def _delete_contact(self, params: dict, client: Retell) -> dict:
        contact_id = _segment(params, "contact_id")
        client.contact.delete(contact_id)
        return {"ok": True}

    def _list_contact_conversations(self, params: dict, client: Retell) -> dict:
        contact_id = _segment(params, "contact_id")
        kwargs = _pick(params, ("limit", "pagination_key"))
        _clamp_limit(kwargs, 1000)
        return _page(
            client.contact.list_conversations(contact_id, **kwargs), "conversations"
        )

    def _backfill_contact_analysis_data(self, params: dict, client: Retell) -> dict:
        attributes = params.get("backfill_attributes")
        if not isinstance(attributes, list) or not attributes:
            raise ExecutionError(
                BAD_REQUEST, "backfill_attributes must be a non-empty array"
            )
        kwargs = _pick(params, ("backfill_call_filter",))
        return _dump(
            client.contact.backfill_analysis_data(
                backfill_attributes=attributes, **kwargs
            )
        )

    def _get_contact_backfill_status(self, params: dict, client: Retell) -> dict:
        return _dump(client.contact.get_backfill_job_status())

    def _get_contact_import(self, params: dict, client: Retell) -> dict:
        return _dump(client.contact.get_import())

    # -- Apps / CRM ----------------------------------------------------------

    def _list_apps(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS + ("privacy_scope",))
        _clamp_limit(kwargs, 1000)
        page = _page(client.app.list(**kwargs), "apps")
        page["apps"] = [_scrub_app(a) for a in page["apps"]]
        return page

    def _get_app(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        return _scrub_app(_dump(client.app.get(app_id)))

    def _create_app(self, params: dict, client: Retell) -> dict:
        provider = _required(params, "provider")
        app_type = _required(params, "type")
        kwargs: dict[str, Any] = {"provider": provider, "type": app_type}
        kwargs.update(_pick(params, _APP_FIELDS))
        return _scrub_app(_dump(client.app.create(**kwargs)))

    def _update_app(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        kwargs = _pick(params, _APP_FIELDS)
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _scrub_app(_dump(client.app.update(app_id, **kwargs)))

    def _delete_app(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        kwargs = _pick(params, ("force_delete",))
        client.app.delete(app_id, **kwargs)
        return {"ok": True}

    def _list_app_usages(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.app.list_usages(app_id, **kwargs), "usages")

    def _test_app_auth(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        return _dump(client.app.test_auth(app_id))

    def _get_app_tool_schema(self, params: dict, client: Retell) -> dict:
        app_id = _segment(params, "app_id")
        template = _required(params, "app_tool_template_name")
        kwargs = _pick(params, ("parameters",))
        return _dump(
            client.app.get_tool_schema(
                app_id, app_tool_template_name=template, **kwargs
            )
        )

    def _get_crm_config(self, params: dict, client: Retell) -> dict:
        return _dump(client.crm.get_config())

    def _update_crm_config(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(
            params,
            (
                "app_id",
                "contact_columns_order",
                "contact_memory_update_prompt",
                "contact_tags",
                "crm_analysis_data_mappings",
                "custom_fields",
            ),
        )
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.crm.update_config(**kwargs))

    def _get_crm_schema(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, ("app_id",))
        return _dump(client.crm.get_schema(**kwargs))

    def _run_crm_sync_job(self, params: dict, client: Retell) -> dict:
        return _dump(client.crm.run_sync_job())

    def _get_crm_sync_job_status(self, params: dict, client: Retell) -> dict:
        return _dump(client.crm.get_sync_job_status())

    # -- Tests ---------------------------------------------------------------

    def _list_test_case_definitions(self, params: dict, client: Retell) -> dict:
        engine_type = _required(params, "type")
        kwargs = _pick(
            params, ("llm_id", "conversation_flow_id", "limit", "pagination_key")
        )
        _clamp_limit(kwargs, 1000)
        return _page(
            client.tests.list_test_case_definitions(type=engine_type, **kwargs),
            "test_case_definitions",
        )

    def _get_test_case_definition(self, params: dict, client: Retell) -> dict:
        definition_id = _segment(params, "test_case_definition_id")
        return _dump(client.tests.get_test_case_definition(definition_id))

    def _create_test_case_definition(self, params: dict, client: Retell) -> dict:
        kwargs: dict[str, Any] = {
            key: _required(params, key)
            for key in ("name", "response_engine", "user_prompt", "metrics")
        }
        kwargs.update(_pick(params, ("dynamic_variables", "llm_model", "tool_mocks")))
        return _dump(client.tests.create_test_case_definition(**kwargs))

    def _update_test_case_definition(self, params: dict, client: Retell) -> dict:
        definition_id = _segment(params, "test_case_definition_id")
        kwargs = _pick(
            params,
            (
                "name",
                "response_engine",
                "user_prompt",
                "metrics",
                "dynamic_variables",
                "llm_model",
                "tool_mocks",
            ),
        )
        if not kwargs:
            raise ExecutionError(BAD_REQUEST, "no updatable fields provided")
        return _dump(client.tests.update_test_case_definition(definition_id, **kwargs))

    def _delete_test_case_definition(self, params: dict, client: Retell) -> dict:
        definition_id = _segment(params, "test_case_definition_id")
        client.tests.delete_test_case_definition(definition_id)
        return {"ok": True}

    def _create_batch_test(self, params: dict, client: Retell) -> dict:
        response_engine = _required(params, "response_engine")
        ids = params.get("test_case_definition_ids")
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(
                BAD_REQUEST, "test_case_definition_ids must be a non-empty array"
            )
        return _dump(
            client.tests.create_batch_test(
                response_engine=response_engine, test_case_definition_ids=ids
            )
        )

    def _get_batch_test(self, params: dict, client: Retell) -> dict:
        job_id = _segment(params, "test_case_batch_job_id")
        return _dump(client.tests.get_batch_test(job_id))

    def _list_batch_tests(self, params: dict, client: Retell) -> dict:
        engine_type = _required(params, "type")
        kwargs = _pick(
            params,
            ("llm_id", "conversation_flow_id", "version", "limit", "pagination_key"),
        )
        _clamp_limit(kwargs, 1000)
        return _page(
            client.tests.list_batch_tests(type=engine_type, **kwargs), "batch_tests"
        )

    def _get_test_run(self, params: dict, client: Retell) -> dict:
        job_id = _segment(params, "test_case_job_id")
        return _dump(client.tests.get_test_run(job_id))

    def _list_test_runs(self, params: dict, client: Retell) -> dict:
        job_id = _segment(params, "test_case_batch_job_id")
        kwargs = _pick(params, ("limit", "pagination_key"))
        _clamp_limit(kwargs, 1000)
        return _page(client.tests.list_test_runs(job_id, **kwargs), "test_runs")

    # -- Account -------------------------------------------------------------

    def _get_concurrency(self, params: dict, client: Retell) -> dict:
        return _dump(client.concurrency.retrieve())

    def _get_api_key_info(self, params: dict, client: Retell) -> dict:
        return _dump(client.identity.retrieve())

    def _list_export_requests(self, params: dict, client: Retell) -> dict:
        kwargs = _pick(params, _PAGE_KEYS)
        _clamp_limit(kwargs, 1000)
        return _page(client.export_request.list(**kwargs), "export_requests")


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(params: dict, name: str) -> str:
    """Required id used as a URL path segment; rejects values that could
    escape the segment (slashes, dot-segments, non-strings)."""
    value = _required(params, name)
    if not isinstance(value, str) or "/" in value or value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid id")
    return value


def _pick(params: dict, keys: tuple) -> dict:
    return {key: params[key] for key in keys if params.get(key) is not None}


def _validate_e164(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.startswith("+") or len(value) < 8:
        raise ExecutionError(
            BAD_REQUEST,
            f"{field} must be E.164 format (e.g. +14155551234)",
        )


def _clamp(value, low: int, high: int) -> int:
    try:
        n = int(value) if value is not None else low
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, "limit must be an integer") from None
    return max(low, min(n, high))


def _clamp_limit(kwargs: dict, high: int) -> None:
    if "limit" in kwargs:
        kwargs["limit"] = _clamp(kwargs["limit"], 1, high)


def _legacy_agent_weights(params: dict) -> dict:
    """Maps the original single-agent params onto the SDK's weighted agent
    lists, unless the caller already passed the list form."""
    out: dict[str, Any] = {}
    for legacy, field in (
        ("inbound_agent_id", "inbound_agents"),
        ("outbound_agent_id", "outbound_agents"),
    ):
        if params.get(legacy) and params.get(field) is None:
            out[field] = [{"agent_id": params[legacy], "weight": 1}]
    return out


def _page(result: Any, key: str) -> dict:
    dumped = _dump(result)
    if isinstance(dumped, list):
        return {key: dumped, "pagination_key": None, "has_more": False}
    if not isinstance(dumped, dict):
        return {key: [], "pagination_key": None, "has_more": False}
    out = {
        key: dumped.get("items", dumped.get(key, dumped.get("data", []))),
        "pagination_key": dumped.get("pagination_key"),
        "has_more": bool(dumped.get("has_more", False)),
    }
    if dumped.get("total") is not None:
        out["total"] = dumped["total"]
    return out


def _ok_or_dump(result: Any) -> dict:
    dumped = _dump(result)
    if isinstance(dumped, dict):
        return dumped
    return {"ok": True}


def _scrub_app(app: Any) -> Any:
    if not isinstance(app, dict):
        return app
    auth = app.get("auth_config")
    if isinstance(auth, dict):
        # auth_config: keep only non-secret descriptors; drop any client_secret,
        # api_key, password, access_token or refresh_token echoed back.
        app["auth_config"] = {
            k: v for k, v in auth.items() if k in _APP_AUTH_CONFIG_SAFE_KEYS
        }
    return app


def _dump(obj: Any) -> Any:
    """Coerce SDK Pydantic models (and lists of them) to plain JSON-friendly
    structures so the connector shell can serialize them across gRPC."""
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if isinstance(obj, list):
        return [_dump(item) for item in obj]
    if isinstance(obj, dict):
        return obj
    return obj


class _sdk_errors_as_execution_errors:
    """Translates retell-sdk exceptions to canonical ExecutionError codes.

    Mapping aligns with how the SDK's HTTPClient classifies REST statuses,
    so the rewrite is observable-equivalent to the old hand-rolled adapter
    on the error path: 401/403 -> INVALID_TOKEN drives backend refresh,
    429 -> RATE_LIMITED drives backoff, etc.
    """

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc is None:
            return False
        if isinstance(exc, ExecutionError):
            return False  # pass through adapter-raised errors unchanged
        if isinstance(exc, (AuthenticationError, PermissionDeniedError)):
            raise ExecutionError(INVALID_TOKEN, str(exc)) from exc
        if isinstance(exc, NotFoundError):
            raise ExecutionError(NOT_FOUND, str(exc)) from exc
        if isinstance(exc, RateLimitError):
            raise ExecutionError(RATE_LIMITED, str(exc), retryable=True) from exc
        if isinstance(exc, (BadRequestError, UnprocessableEntityError)):
            raise ExecutionError(BAD_REQUEST, str(exc)) from exc
        if isinstance(exc, (APIConnectionError, APITimeoutError, InternalServerError)):
            raise ExecutionError(UPSTREAM_ERROR, str(exc), retryable=True) from exc
        if isinstance(exc, RetellError):
            raise ExecutionError(UPSTREAM_ERROR, str(exc)) from exc
        return False
