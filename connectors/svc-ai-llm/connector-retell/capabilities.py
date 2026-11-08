"""Retell AI connector capability declarations.

Retell authenticates with a static account-wide API key (``Authorization:
Bearer <api_key>``). There are no OAuth scopes — the key holder has full
account power. Cost containment (per-call ceilings, allowed agents/numbers)
lives at the permissioning layer; see ``docs/agent-permissioning/retell.md``.
"""

_AGENT_REF = {
    "type": "string",
    "x-enum-from": "retell.list_agents",
    "x-enum-value-path": "$.agents[*].agent_id",
    "x-enum-label-path": "$.agents[*].agent_name",
}


_VOICE_REF = {
    "type": "string",
    "x-enum-from": "retell.list_voices",
    "x-enum-value-path": "$.voices[*].voice_id",
    "x-enum-label-path": "$.voices[*].voice_name",
}


_LLM_REF = {
    "type": "string",
    "x-enum-from": "retell.list_llms",
    "x-enum-value-path": "$.llms[*].llm_id",
    "x-enum-label-path": "$.llms[*].model",
}


_PHONE_NUMBER_REF = {
    "type": "string",
    "x-enum-from": "retell.list_phone_numbers",
    "x-enum-value-path": "$.phone_numbers[*].phone_number",
    "x-enum-label-path": "$.phone_numbers[*].nickname",
}


_CALL_REF = {
    "type": "string",
    "x-enum-from": "retell.list_calls",
    "x-enum-value-path": "$.calls[*].call_id",
    "x-enum-label-path": "$.calls[*].to_number",
}


_CONVERSATION_FLOW_REF = {
    "type": "string",
    "x-enum-from": "retell.list_conversation_flows",
    "x-enum-value-path": "$.conversation_flows[*].conversation_flow_id",
    "x-enum-label-path": "$.conversation_flows[*].conversation_flow_id",
}


_COMPONENT_REF = {
    "type": "string",
    "x-enum-from": "retell.list_conversation_flow_components",
    "x-enum-value-path": "$.conversation_flow_components[*].conversation_flow_component_id",
    "x-enum-label-path": "$.conversation_flow_components[*].name",
}


_CHAT_AGENT_REF = {
    "type": "string",
    "x-enum-from": "retell.list_chat_agents",
    "x-enum-value-path": "$.chat_agents[*].agent_id",
    "x-enum-label-path": "$.chat_agents[*].agent_name",
}


_KNOWLEDGE_BASE_REF = {
    "type": "string",
    "x-enum-from": "retell.list_knowledge_bases",
    "x-enum-value-path": "$.knowledge_bases[*].knowledge_base_id",
    "x-enum-label-path": "$.knowledge_bases[*].knowledge_base_name",
}


_CHAT_REF = {
    "type": "string",
    "x-enum-from": "retell.list_chats",
    "x-enum-value-path": "$.chats[*].chat_id",
    "x-enum-label-path": "$.chats[*].chat_id",
}


_CONTACT_REF = {
    "type": "string",
    "x-enum-from": "retell.list_contacts",
    "x-enum-value-path": "$.contacts[*].contact_id",
    "x-enum-label-path": "$.contacts[*].phone_number",
}


_APP_REF = {
    "type": "string",
    "x-enum-from": "retell.list_apps",
    "x-enum-value-path": "$.apps[*].app_id",
    "x-enum-label-path": "$.apps[*].name",
}


_RESPONSE_ENGINE_PROP = {
    "type": "object",
    "description": (
        "Engine that drives replies: retell-llm, conversation-flow or custom-llm"
    ),
    "properties": {
        "type": {
            "type": "string",
            "enum": ["retell-llm", "custom-llm", "conversation-flow"],
        },
        "llm_id": {**_LLM_REF, "description": "Required when type=retell-llm"},
        "llm_websocket_url": {
            "type": "string",
            "format": "uri",
            "description": "Required when type=custom-llm",
        },
        "conversation_flow_id": {
            **_CONVERSATION_FLOW_REF,
            "description": "Required when type=conversation-flow",
        },
        "version": {
            "type": "integer",
            "description": "Pinned LLM or flow version; omit for the latest",
        },
    },
    "required": ["type"],
}


_TEST_RESPONSE_ENGINE_PROP = {
    "type": "object",
    "description": "Engine under test: a Retell LLM or a conversation flow",
    "properties": {
        "type": {"type": "string", "enum": ["retell-llm", "conversation-flow"]},
        "llm_id": {**_LLM_REF, "description": "Required when type=retell-llm"},
        "conversation_flow_id": {
            **_CONVERSATION_FLOW_REF,
            "description": "Required when type=conversation-flow",
        },
        "version": {"type": "integer", "description": "Engine version to test"},
    },
    "required": ["type"],
}


_LLM_MODEL_ENUM = [
    "gpt-4.1",
    "gpt-4.1-mini",
    "gpt-5",
    "gpt-5-mini",
    "gpt-5-nano",
    "gpt-5.1",
    "gpt-5.2",
    "gpt-5.4",
    "gpt-5.4-mini",
    "gpt-5.4-nano",
    "gpt-5.5",
    "gpt-5.6-terra",
    "gpt-5.6-luna",
    "gpt-6-astra",
    "gpt-6-sol",
    "gpt-6.1-sol",
    "gpt-6.1-terra",
    "gpt-6-luna",
    "claude-4.6-sonnet",
    "claude-5-opus",
    "claude-5.5-opus",
    "claude-5-sonnet",
    "claude-5.5-sonnet",
    "claude-5.5-haiku",
    "claude-4.5-haiku",
    "gemini-3.0-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-4-argon",
]


_VOICE_PROVIDER_ENUM = ["elevenlabs", "cartesia", "minimax", "fish_audio", "inworld"]


_DATA_STORAGE_SETTING_PROP = {
    "type": "string",
    "enum": ["everything", "everything_except_pii", "basic_attributes_only"],
    "description": "How much call or chat data Retell stores",
}


_CHAT_DATA_STORAGE_SETTING_PROP = {
    "type": "string",
    "enum": ["everything", "basic_attributes_only"],
    "description": "How much chat data Retell stores",
}


_PAGINATION_PROPS = {
    "limit": {
        "type": "integer",
        "minimum": 1,
        "maximum": 1000,
        "description": "Page size",
    },
    "pagination_key": {
        "type": "string",
        "description": "pagination_key from the previous page",
    },
    "sort_order": {
        "type": "string",
        "enum": ["ascending", "descending"],
        "description": "ascending for oldest first, descending for newest first",
    },
}


_DYNAMIC_VARIABLES_PROP = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Values substituted into {{placeholders}} in the agent prompt",
}


_AGENT_EXTRA_PROPS = {
    "voice_model": {
        "type": "string",
        "description": "Provider voice model, e.g. eleven_turbo_v2; omit for the default",
    },
    "fallback_voice_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Voice ids from list_voices used if the primary voice fails",
    },
    "volume": {
        "type": "number",
        "minimum": 0,
        "maximum": 2,
        "description": "Agent speech volume; 1 is normal, 0 is silent, 2 is twice as loud",
    },
    "ambient_sound": {
        "type": "string",
        "description": "Background sound preset, e.g. coffee-shop or call-center",
    },
    "ambient_sound_volume": {
        "type": "number",
        "minimum": 0,
        "maximum": 2,
        "description": "Background sound volume; 1 is normal, 0 is silent",
    },
    "backchannel_frequency": {
        "type": "number",
        "minimum": 0,
        "maximum": 1,
        "description": "How often the agent backchannels when enabled",
    },
    "backchannel_words": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Words the agent uses to backchannel",
    },
    "begin_message_delay_ms": {
        "type": "integer",
        "minimum": 0,
        "description": "Delay before the agent speaks its first message",
    },
    "reminder_trigger_ms": {
        "type": "integer",
        "description": "Silence in ms before the agent nudges the user",
    },
    "reminder_max_count": {
        "type": "integer",
        "description": "Maximum number of silence reminders per call",
    },
    "ring_duration_ms": {
        "type": "integer",
        "description": "How long outbound calls ring before giving up",
    },
    "allow_user_dtmf": {
        "type": "boolean",
        "description": "Let callers send keypad digits to the agent",
    },
    "stt_mode": {
        "type": "string",
        "enum": ["fast", "accurate", "custom"],
        "description": "Speech to text mode",
    },
    "denoising_mode": {
        "type": "string",
        "description": "Noise cancellation mode, e.g. noise-cancellation",
    },
    "voicemail_option": {
        "type": "object",
        "description": "What to do when voicemail is detected, e.g. {action: {type: 'hangup'}}",
    },
    "post_call_analysis_data": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Fields to extract from each call after it ends",
    },
    "post_call_analysis_model": {
        "type": "string",
        "description": "Model used for post call analysis, e.g. gpt-4.1-mini",
    },
    "pronunciation_dictionary": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Word pronunciation overrides: {word, alphabet, phoneme}",
    },
    "webhook_events": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Event names sent to webhook_url, e.g. call_ended",
    },
    "webhook_timeout_ms": {
        "type": "integer",
        "description": "Timeout for webhook deliveries in ms",
    },
    "timezone": {
        "type": "string",
        "description": "IANA timezone for time aware prompts, e.g. America/New_York",
    },
    "data_storage_setting": _DATA_STORAGE_SETTING_PROP,
    "data_storage_retention_days": {
        "type": "integer",
        "description": "Days to keep call data before deletion",
    },
    "pii_config": {
        "type": "object",
        "description": "PII redaction config: {mode, categories}",
    },
    "version_title": {
        "type": "string",
        "description": "Label shown in the dashboard version history, e.g. v4 holiday hours",
    },
    "version_description": {
        "type": "string",
        "description": "Notes for the draft version being edited",
    },
}


_LLM_EXTRA_PROPS = {
    "starting_state": {
        "type": "string",
        "description": "Name of the state the call starts in when states are used",
    },
    "start_speaker": {
        "type": "string",
        "enum": ["user", "agent"],
        "description": "Who speaks first",
    },
    "begin_after_user_silence_ms": {
        "type": "integer",
        "description": "Agent speaks first after this much user silence",
    },
    "default_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
    "knowledge_base_ids": {
        "type": "array",
        "items": _KNOWLEDGE_BASE_REF,
        "description": "Knowledge base ids from list_knowledge_bases",
    },
    "kb_config": {
        "type": "object",
        "description": "Knowledge base retrieval config: {top_k, filter_score}",
    },
    "model_high_priority": {
        "type": "boolean",
        "description": "Use the dedicated low latency model pool (higher cost)",
    },
    "tool_call_strict_mode": {
        "type": "boolean",
        "description": "Enforce strict JSON schema on tool call arguments",
    },
    "s2s_model": {
        "type": "string",
        "description": "Speech to speech model, e.g. gpt-realtime; replaces model",
    },
    "mcps": {
        "type": "array",
        "items": {"type": "object"},
        "description": "MCP server configs: {id, name, url, headers}",
    },
}


_LANGUAGE_ENUM = [
    "en-US",
    "en-IN",
    "en-GB",
    "en-AU",
    "en-NZ",
    "de-DE",
    "es-ES",
    "es-419",
    "hi-IN",
    "fr-FR",
    "fr-CA",
    "ja-JP",
    "pt-PT",
    "pt-BR",
    "zh-CN",
    "ru-RU",
    "it-IT",
    "ko-KR",
    "nl-NL",
    "nl-BE",
    "pl-PL",
    "tr-TR",
    "vi-VN",
    "ro-RO",
    "bg-BG",
    "ca-ES",
    "th-TH",
    "da-DK",
    "fi-FI",
    "el-GR",
    "hu-HU",
    "id-ID",
    "no-NO",
    "sk-SK",
    "sv-SE",
    "lt-LT",
    "lv-LV",
    "cs-CZ",
    "ms-MY",
    "af-ZA",
    "ar-SA",
    "az-AZ",
    "bs-BA",
    "cy-GB",
    "fa-IR",
    "fil-PH",
    "gl-ES",
    "he-IL",
    "hr-HR",
    "hy-AM",
    "is-IS",
    "kk-KZ",
    "kn-IN",
    "mk-MK",
    "mr-IN",
    "ne-NP",
    "sl-SI",
    "sr-RS",
    "sw-KE",
    "ta-IN",
    "ur-IN",
    "yue-CN",
    "uk-UA",
]


_LANGUAGE_PROP = {
    "oneOf": [
        {"type": "string", "enum": _LANGUAGE_ENUM},
        {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "enum": _LANGUAGE_ENUM},
        },
    ],
    "description": "Locale such as en-US, or a list of locales for a multilingual agent",
}


_WEIGHTED_AGENTS_PROP = {
    "type": "array",
    "description": "Agents picked at random by weight; weights must sum to 1",
    "items": {
        "type": "object",
        "properties": {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "weight": {"type": "number", "minimum": 0, "maximum": 1},
            "agent_version": {
                "type": "integer",
                "description": "Agent version; omit for the latest",
            },
        },
        "required": ["agent_id", "weight"],
    },
}


_COUNTRY_LIST_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "ISO 3166 alpha-2 country codes, e.g. US, CA",
}


_CODECS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "SIP codecs for imported numbers, in order of preference, e.g. PCMU",
}


_PHONE_ROUTING_PROPS = {
    "inbound_agents": _WEIGHTED_AGENTS_PROP,
    "outbound_agents": _WEIGHTED_AGENTS_PROP,
    "inbound_webhook_url": {
        "type": "string",
        "format": "uri",
        "description": "Webhook called on inbound calls to override agent or reject",
    },
    "allowed_inbound_country_list": _COUNTRY_LIST_PROP,
    "allowed_outbound_country_list": _COUNTRY_LIST_PROP,
}


_CHAT_AGENT_PROPS = {
    "agent_name": {"type": "string", "description": "Name for your own reference"},
    "language": _LANGUAGE_PROP,
    "webhook_url": {
        "type": "string",
        "format": "uri",
        "description": "Receives chat lifecycle events",
    },
    "webhook_events": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Event names sent to webhook_url, e.g. chat_ended",
    },
    "webhook_timeout_ms": {
        "type": "integer",
        "description": "Timeout for webhook deliveries in ms",
    },
    "auto_close_message": {
        "type": "string",
        "description": "Message sent when the chat closes for inactivity",
    },
    "end_chat_after_silence_ms": {
        "type": "integer",
        "description": "Close the chat after this much user inactivity in ms",
    },
    "post_chat_analysis_data": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Fields to extract from each chat after it ends",
    },
    "post_chat_analysis_model": {
        "type": "string",
        "description": "Model used for post chat analysis, e.g. gpt-4.1-mini",
    },
    "timezone": {
        "type": "string",
        "description": "IANA timezone for time aware prompts, e.g. America/New_York",
    },
    "data_storage_setting": _DATA_STORAGE_SETTING_PROP,
    "data_storage_retention_days": {
        "type": "integer",
        "description": "Days to keep chat data before deletion",
    },
    "pii_config": {
        "type": "object",
        "description": "PII redaction config: {mode, categories}",
    },
    "version_title": {
        "type": "string",
        "description": "Label shown in the dashboard version history, e.g. v4 holiday hours",
    },
}


_FLOW_NODES_PROP = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Flow nodes: {id, type, instruction, edges}; see Retell flow docs",
}


_CONVERSATION_FLOW_PROPS = {
    "global_prompt": {
        "type": "string",
        "description": "Prompt applied to every node in the flow",
    },
    "start_node_id": {"type": "string", "description": "id of the first node"},
    "tools": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Tool definitions nodes can call",
    },
    "model_choice": {
        "type": "object",
        "description": "Model for the flow: {type: 'cascading', model: 'gpt-4.1'}",
    },
    "model_temperature": {"type": "number", "minimum": 0, "maximum": 1},
    "knowledge_base_ids": _LLM_EXTRA_PROPS["knowledge_base_ids"],
    "kb_config": _LLM_EXTRA_PROPS["kb_config"],
    "default_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
    "components": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Subflows embedded in this flow",
    },
    "mcps": _LLM_EXTRA_PROPS["mcps"],
    "begin_after_user_silence_ms": _LLM_EXTRA_PROPS["begin_after_user_silence_ms"],
    "flex_mode": {
        "type": "boolean",
        "description": "Let the agent move between nodes more freely",
    },
    "notes": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Canvas notes shown in the flow editor",
    },
    "tool_call_strict_mode": _LLM_EXTRA_PROPS["tool_call_strict_mode"],
}


_COMPONENT_PROPS = {
    "start_node_id": {"type": "string", "description": "id of the first node"},
    "tools": _CONVERSATION_FLOW_PROPS["tools"],
    "mcps": _LLM_EXTRA_PROPS["mcps"],
    "notes": _CONVERSATION_FLOW_PROPS["notes"],
    "flex_mode": _CONVERSATION_FLOW_PROPS["flex_mode"],
    "begin_tag_display_position": {
        "type": "object",
        "description": "Editor canvas position of the begin tag: {x, y}",
    },
}


_KB_TEXTS_PROP = {
    "type": "array",
    "description": "Text snippets to index",
    "items": {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Snippet title"},
            "text": {"type": "string", "description": "Snippet body"},
        },
        "required": ["title", "text"],
    },
}


_KB_URLS_PROP = {
    "type": "array",
    "items": {"type": "string", "format": "uri"},
    "description": "Web page URLs to crawl and index",
}


_CONTACT_PROPS = {
    "first_name": {
        "type": "string",
        "description": "First name the agent can use to greet the contact",
    },
    "last_name": {
        "type": "string",
        "description": "Last name stored on the contact record",
    },
    "custom_fields": {
        "type": "object",
        "description": "Values for custom fields defined in the CRM config",
    },
    "contact_tag_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Tag ids from get_crm_config",
    },
    "do_not_call": {
        "type": "boolean",
        "description": "Block outbound calls and SMS to this contact",
    },
    "contact_memory": {
        "type": "string",
        "description": "Notes the agent remembers about this contact",
    },
}


_APP_TYPE_PROP = {
    "type": "string",
    "enum": ["crm", "calendar", "knowledge_base", "support", "communication"],
    "description": "App category",
}


_APP_PROPS = {
    "name": {"type": "string", "description": "Name for your own reference"},
    "auth_config": {
        "type": "object",
        "description": "Credentials: {type: 'api_key', api_key} or oauth2, basic and so on",
    },
    "crm_config": {
        "type": "object",
        "description": "CRM sync mappings: {inbound_sync_mappings, outbound_sync_mappings}",
    },
    "tenant_id": {
        "type": "string",
        "description": "Tenant or account id at the provider, if it needs one",
    },
    "tenant_url": {
        "type": "string",
        "format": "uri",
        "description": "Instance URL at the provider, if it needs one",
    },
}


_TEST_ENGINE_TYPE_PROP = {
    "type": "string",
    "enum": ["retell-llm", "conversation-flow"],
    "description": "Kind of engine the tests target",
}


_TEST_CASE_PROPS = {
    "user_prompt": {
        "type": "string",
        "description": "Instructions for the simulated user",
    },
    "metrics": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Pass criteria, each a plain language statement",
    },
    "dynamic_variables": _DYNAMIC_VARIABLES_PROP,
    "llm_model": {
        "type": "string",
        "enum": _LLM_MODEL_ENUM,
        "description": "Model that plays the simulated user",
    },
    "tool_mocks": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Canned tool outputs: {tool_name, input_match_rule, output}",
    },
}


def _cap(
    capability_id,
    description,
    properties,
    required=None,
    scope="retell:read",
    destructive=False,
    scope_option=None,
):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "retell",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    if scope_option:
        cap["scope_options"] = [scope_option]
    return cap


CAPABILITIES = [
    # -- Agent resolver feeds + management ------------------------------------
    {
        "capability_id": "retell.list_agents",
        "provider": "retell",
        "description": "List configured agents (resolver feed for agent_id selectors)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_PAGINATION_PROPS,
                "filter_criteria": {
                    "type": "object",
                    "description": "Filters, e.g. {query: 'sales'} to match agent name or id",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Substring match on agent name or id",
                        },
                    },
                },
            },
        },
        "required_scopes": ["retell:read"],
        "scope_options": [
            {
                "scope": "retell:read",
                "label": "Read agents, calls, chats, contacts, numbers, apps, tests, exports and account info",
                "capabilities": [
                    "retell.list_agents",
                    "retell.get_agent",
                    "retell.list_voices",
                    "retell.list_llms",
                    "retell.list_phone_numbers",
                    "retell.list_calls",
                    "retell.get_call",
                    "retell.list_agent_versions",
                    "retell.list_chat_agents",
                    "retell.get_chat_agent",
                    "retell.get_voice",
                    "retell.search_voices",
                    "retell.get_llm",
                    "retell.list_conversation_flows",
                    "retell.get_conversation_flow",
                    "retell.list_conversation_flow_components",
                    "retell.get_conversation_flow_component",
                    "retell.get_mcp_tools",
                    "retell.list_knowledge_bases",
                    "retell.get_knowledge_base",
                    "retell.list_chats",
                    "retell.get_chat",
                    "retell.get_phone_number",
                    "retell.list_contacts",
                    "retell.get_contact",
                    "retell.get_contact_by_phone",
                    "retell.list_contact_conversations",
                    "retell.get_contact_backfill_status",
                    "retell.get_contact_import",
                    "retell.list_apps",
                    "retell.get_app",
                    "retell.list_app_usages",
                    "retell.get_app_tool_schema",
                    "retell.get_crm_config",
                    "retell.get_crm_schema",
                    "retell.get_crm_sync_job_status",
                    "retell.list_test_case_definitions",
                    "retell.get_test_case_definition",
                    "retell.get_batch_test",
                    "retell.list_batch_tests",
                    "retell.get_test_run",
                    "retell.list_test_runs",
                    "retell.get_concurrency",
                    "retell.get_api_key_info",
                    "retell.list_export_requests",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "retell.get_agent",
        "provider": "retell",
        "description": "Read full config of one agent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": {**_AGENT_REF, "description": "Agent id"},
                "version": {
                    "type": "integer",
                    "description": "Version from list_agent_versions; omit for the latest",
                },
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.create_agent",
        "provider": "retell",
        "description": (
            "Provision a new voice agent. Cost: no direct charge to create, "
            "but the agent becomes callable and bills per-minute on every call."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_name": {"type": "string"},
                "voice_id": {**_VOICE_REF, "description": "Voice id from list_voices"},
                "response_engine": _RESPONSE_ENGINE_PROP,
                "language": {**_LANGUAGE_PROP, "default": "en-US"},
                "webhook_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Receives call_started/call_ended/call_analyzed events",
                },
                "voice_temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "default": 1,
                },
                "voice_speed": {
                    "type": "number",
                    "minimum": 0.5,
                    "maximum": 2,
                    "default": 1,
                },
                "interruption_sensitivity": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "default": 1,
                },
                "responsiveness": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "default": 1,
                },
                "enable_backchannel": {
                    "type": "boolean",
                    "default": False,
                    "description": "Agent says 'mm-hmm' while user talks",
                },
                "boosted_keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Words STT should bias toward",
                },
                "end_call_after_silence_ms": {"type": "integer", "default": 600000},
                "max_call_duration_ms": {"type": "integer", "default": 3600000},
                **_AGENT_EXTRA_PROPS,
                "is_transfer_agent": {
                    "type": "boolean",
                    "description": "Create as a warm transfer agent; cannot be changed later",
                },
            },
            "required": ["voice_id", "response_engine"],
        },
        "required_scopes": ["retell:manage_agents"],
        "scope_options": [
            {
                "scope": "retell:manage_agents",
                "label": "Create, update, and delete agents and LLM configs",
                "capabilities": [
                    "retell.create_agent",
                    "retell.update_agent",
                    "retell.delete_agent",
                    "retell.create_llm",
                    "retell.create_agent_version",
                    "retell.publish_agent",
                    "retell.delete_agent_version",
                    "retell.repair_agent",
                    "retell.create_chat_agent",
                    "retell.update_chat_agent",
                    "retell.delete_chat_agent",
                    "retell.create_chat_agent_version",
                    "retell.publish_chat_agent",
                    "retell.delete_chat_agent_version",
                    "retell.update_llm",
                    "retell.delete_llm",
                    "retell.create_conversation_flow",
                    "retell.update_conversation_flow",
                    "retell.delete_conversation_flow",
                    "retell.create_conversation_flow_component",
                    "retell.update_conversation_flow_component",
                    "retell.delete_conversation_flow_component",
                    "retell.agent_playground_completion",
                    "retell.create_test_case_definition",
                    "retell.update_test_case_definition",
                    "retell.delete_test_case_definition",
                    "retell.create_batch_test",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "retell.update_agent",
        "provider": "retell",
        "description": "Patch agent config; pass only the fields to change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": {**_AGENT_REF, "description": "Agent id"},
                "agent_name": {"type": "string"},
                "voice_id": {**_VOICE_REF, "description": "Voice id from list_voices"},
                "webhook_url": {"type": "string", "format": "uri"},
                "voice_temperature": {"type": "number", "minimum": 0, "maximum": 2},
                "voice_speed": {"type": "number", "minimum": 0.5, "maximum": 2},
                "responsiveness": {"type": "number", "minimum": 0, "maximum": 1},
                "interruption_sensitivity": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                },
                "enable_backchannel": {"type": "boolean"},
                "boosted_keywords": {"type": "array", "items": {"type": "string"}},
                "language": _LANGUAGE_PROP,
                "response_engine": _RESPONSE_ENGINE_PROP,
                "end_call_after_silence_ms": {
                    "type": "integer",
                    "description": "Hang up after this much silence in ms",
                },
                "max_call_duration_ms": {
                    "type": "integer",
                    "description": "Hard cap on call length in ms",
                },
                "version": {
                    "type": "integer",
                    "description": "Draft version to edit; omit for the latest draft",
                },
                **_AGENT_EXTRA_PROPS,
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["retell:manage_agents"],
    },
    {
        "capability_id": "retell.delete_agent",
        "provider": "retell",
        "description": "Permanently delete an agent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": {**_AGENT_REF, "description": "Agent id"},
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["retell:manage_agents"],
    },
    # -- Voices / LLMs --------------------------------------------------------
    {
        "capability_id": "retell.list_voices",
        "provider": "retell",
        "description": "List available voices (Retell-managed + cloned)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.list_llms",
        "provider": "retell",
        "description": "List configured Retell-managed LLMs (reusable prompt + tools + model)",
        "parameter_schema": {"type": "object", "properties": {**_PAGINATION_PROPS}},
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.create_llm",
        "provider": "retell",
        "description": (
            "Create a Retell-managed LLM (a reusable prompt + tool config "
            "attached to one or more agents)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": {
                    "type": "string",
                    "enum": _LLM_MODEL_ENUM,
                    "description": "Model that writes the agent replies; omit for Retell's default",
                },
                "general_prompt": {
                    "type": "string",
                    "description": "System prompt the agent follows on every call",
                },
                "begin_message": {
                    "type": "string",
                    "description": "First utterance from the agent when call connects",
                },
                "general_tools": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": (
                        "Function-calling tool definitions. Shape is "
                        "provider-specific JSON Schema; passed through opaquely."
                    ),
                },
                "model_temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "default": 0.7,
                },
                "states": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Optional state machine for multi-stage call flows",
                },
                **_LLM_EXTRA_PROPS,
            },
            "required": ["general_prompt"],
        },
        "required_scopes": ["retell:manage_agents"],
    },
    # -- Calls ----------------------------------------------------------------
    {
        "capability_id": "retell.create_phone_call",
        "provider": "retell",
        "description": (
            "Place an outbound phone call. Bills per-minute (typically "
            "$0.07-$0.31/min) against the Retell prepaid balance. Per-call "
            "ceilings must be set at the permissioning layer."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_number": {
                    **_PHONE_NUMBER_REF,
                    "description": "E.164 phone number on your Retell account",
                },
                "to_number": {
                    "type": "string",
                    "description": "E.164 destination, e.g. +14155551234",
                },
                "override_agent_id": {
                    **_AGENT_REF,
                    "description": (
                        "Use this agent for the call instead of the default "
                        "attached to from_number"
                    ),
                },
                "metadata": {
                    "type": "object",
                    "description": "Free-form key/value; echoed back in call_ended webhook",
                },
                "retell_llm_dynamic_variables": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": (
                        "Template substitutions in the LLM's prompt, e.g. "
                        "{customer_name: 'Mads'}"
                    ),
                },
                "override_agent_version": {
                    "type": "integer",
                    "description": "Agent version from list_agent_versions to use",
                },
                "custom_sip_headers": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Extra SIP headers sent on the outbound INVITE",
                },
                "honor_internal_dnc": {
                    "type": "boolean",
                    "description": "Refuse the call if to_number is on your do not call list",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Unique key you choose so a retried request places one call",
                },
            },
            "required": ["from_number", "to_number"],
        },
        "required_scopes": ["retell:place_calls"],
        "scope_options": [
            {
                "scope": "retell:place_calls",
                "label": (
                    "Place outbound phone calls and batch campaigns "
                    "(per-minute cost; deny by default)"
                ),
                "capabilities": [
                    "retell.create_phone_call",
                    "retell.create_batch_call",
                    "retell.create_web_call",
                    "retell.end_call",
                    "retell.register_phone_call",
                    "retell.update_live_call",
                    "retell.create_chat",
                    "retell.create_sms_chat",
                    "retell.create_chat_completion",
                    "retell.end_chat",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "retell.create_web_call",
        "provider": "retell",
        "description": (
            "Create a web call (browser-based). Returns an access_token the "
            "frontend feeds into Retell's client SDK. Bills per-minute once "
            "the browser connects."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": {**_AGENT_REF, "description": "Agent id to drive the call"},
                "agent_version": {
                    "type": "integer",
                    "description": "Agent version from list_agent_versions to use",
                },
                "metadata": {"type": "object"},
                "retell_llm_dynamic_variables": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["retell:place_calls"],
    },
    {
        "capability_id": "retell.get_call",
        "provider": "retell",
        "description": (
            "Inspect a call's state. Returns transcript + recording URL once "
            "call_status=ended. Recording URLs are presigned and expire."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": {**_CALL_REF, "description": "Call id"},
            },
            "required": ["call_id"],
        },
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.list_calls",
        "provider": "retell",
        "description": "List recent calls (cursor-paginated). Resolver feed for call selectors.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_criteria": {
                    "type": "object",
                    "properties": {
                        "agent_id": {"type": "array", "items": {"type": "string"}},
                        "call_status": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["registered", "ongoing", "ended", "error"],
                            },
                        },
                        "from_number": {"type": "array", "items": {"type": "string"}},
                        "to_number": {"type": "array", "items": {"type": "string"}},
                        "start_timestamp": {
                            "type": "object",
                            "description": "Unix millis range",
                            "properties": {
                                "lower_threshold": {"type": "integer"},
                                "upper_threshold": {"type": "integer"},
                            },
                        },
                    },
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["ascending", "descending"],
                    "default": "descending",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 50,
                },
                "pagination_key": {
                    "type": "string",
                    "description": "call_id of last item in previous page",
                },
                "include_total": {
                    "type": "boolean",
                    "description": "Also return the total count of matching calls",
                },
                "skip": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of matching calls to skip",
                },
            },
        },
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.end_call",
        "provider": "retell",
        "description": "Hang up an ongoing call",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "call_id": {"type": "string", "description": "Call id"},
            },
            "required": ["call_id"],
        },
        "required_scopes": ["retell:place_calls"],
    },
    # -- Phone numbers --------------------------------------------------------
    {
        "capability_id": "retell.list_phone_numbers",
        "provider": "retell",
        "description": "List phone numbers attached to the account (Retell-managed + BYO)",
        "parameter_schema": {"type": "object", "properties": {**_PAGINATION_PROPS}},
        "required_scopes": ["retell:read"],
    },
    {
        "capability_id": "retell.buy_phone_number",
        "provider": "retell",
        "description": (
            "Buy a new Retell-managed phone number. Charges immediately "
            "($2/mo + per-minute usage)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "area_code": {
                    "type": "integer",
                    "description": "US/CA area code, e.g. 415",
                },
                "nickname": {"type": "string"},
                "inbound_agent_id": {
                    **_AGENT_REF,
                    "description": "Agent that answers inbound calls",
                },
                "outbound_agent_id": {
                    **_AGENT_REF,
                    "description": "Default agent for outbound calls",
                },
                **_PHONE_ROUTING_PROPS,
                "fallback_number": {
                    "type": "string",
                    "description": "E.164 number inbound calls forward to when at capacity",
                },
                "country_code": {
                    "type": "string",
                    "enum": ["US", "CA"],
                    "description": "Country to buy the number in",
                },
                "toll_free": {
                    "type": "boolean",
                    "description": "Buy a toll free number instead of a local one",
                },
                "number_provider": {
                    "type": "string",
                    "enum": ["twilio", "telnyx"],
                    "description": "Carrier that provisions the number",
                },
                "phone_number": {
                    "type": "string",
                    "description": "Exact E.164 number to buy, if you found an available one",
                },
            },
            "required": [],
        },
        "required_scopes": ["retell:manage_phone_numbers"],
        "scope_options": [
            {
                "scope": "retell:manage_phone_numbers",
                "label": (
                    "Buy, update, and release phone numbers (recurring + "
                    "per-minute charges; deny by default)"
                ),
                "capabilities": [
                    "retell.buy_phone_number",
                    "retell.update_phone_number",
                    "retell.delete_phone_number",
                    "retell.import_phone_number",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "retell.update_phone_number",
        "provider": "retell",
        "description": "Attach a different inbound/outbound agent to an existing number",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "phone_number": {
                    **_PHONE_NUMBER_REF,
                    "description": "E.164 phone number",
                },
                "nickname": {"type": "string"},
                "inbound_agent_id": _AGENT_REF,
                "outbound_agent_id": _AGENT_REF,
                **_PHONE_ROUTING_PROPS,
                "fallback_number": {
                    "type": "string",
                    "description": "E.164 number inbound calls forward to when at capacity",
                },
                "inbound_sms_agents": _WEIGHTED_AGENTS_PROP,
                "outbound_sms_agents": _WEIGHTED_AGENTS_PROP,
                "inbound_sms_webhook_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Webhook called on inbound SMS",
                },
                "termination_uri": {
                    "type": "string",
                    "description": "SIP trunk termination URI for imported numbers",
                },
                "auth_username": {
                    "type": "string",
                    "description": "SIP trunk username for imported numbers",
                },
                "auth_password": {
                    "type": "string",
                    "description": "SIP trunk password for imported numbers",
                },
                "transport": {
                    "type": "string",
                    "enum": ["TCP", "UDP", "TLS"],
                    "description": "SIP transport for imported numbers",
                },
                "codecs": _CODECS_PROP,
            },
            "required": ["phone_number"],
        },
        "required_scopes": ["retell:manage_phone_numbers"],
    },
    {
        "capability_id": "retell.delete_phone_number",
        "provider": "retell",
        "description": "Release a Retell-managed number (stops billing).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "phone_number": {
                    **_PHONE_NUMBER_REF,
                    "description": "E.164 phone number",
                },
            },
            "required": ["phone_number"],
        },
        "required_scopes": ["retell:manage_phone_numbers"],
    },
    # -- Batch calls ----------------------------------------------------------
    {
        "capability_id": "retell.create_batch_call",
        "provider": "retell",
        "description": (
            "Schedule outbound calls to a list of recipients in one request "
            "(campaign dialer). Bills per-minute per task; total cost scales "
            "linearly with task count."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_number": {
                    **_PHONE_NUMBER_REF,
                    "description": "E.164 phone number on your Retell account",
                },
                "name": {"type": "string", "description": "Batch label"},
                "tasks": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 1000,
                    "items": {
                        "type": "object",
                        "properties": {
                            "to_number": {"type": "string"},
                            "retell_llm_dynamic_variables": {
                                "type": "object",
                                "additionalProperties": {"type": "string"},
                            },
                        },
                        "required": ["to_number"],
                    },
                },
                "trigger_timestamp": {
                    "type": "integer",
                    "description": "Unix millis; schedule for later (omit to start immediately)",
                },
                "call_time_window": {
                    "type": "object",
                    "description": "Calling hours: {timezone, windows: [{start, end}]} in minutes from midnight",
                },
                "reserved_concurrency": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Concurrency kept free for other calls while the batch runs",
                },
            },
            "required": ["from_number", "tasks"],
        },
        "required_scopes": ["retell:place_calls"],
    },
    # -- Agent versions -------------------------------------------------------
    _cap(
        "retell.list_agent_versions",
        "List versions of a voice or chat agent, newest first",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            **_PAGINATION_PROPS,
        },
        required=["agent_id"],
    ),
    _cap(
        "retell.create_agent_version",
        "Create a new draft version of a voice agent, copied from an existing version",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "base_version": {
                "type": "integer",
                "description": "Version from list_agent_versions to copy",
            },
        },
        required=["agent_id", "base_version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.publish_agent",
        "Publish a draft voice agent version so calls can use it",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "version": {
                "type": "integer",
                "description": "Draft version from list_agent_versions to publish",
            },
            "version_title": {
                "type": "string",
                "description": "Label shown in the dashboard version history, e.g. v4 holiday hours",
            },
            "version_description": {
                "type": "string",
                "description": "Release notes for the version",
            },
        },
        required=["agent_id", "version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_agent_version",
        "Delete one unpublished version of a voice agent",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "version": {
                "type": "integer",
                "description": "Version from list_agent_versions to delete",
            },
        },
        required=["agent_id", "version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.repair_agent",
        "Strip references to deleted tools, knowledge bases and subflows from an agent draft",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "version": {
                "type": "integer",
                "description": "Draft version to repair; omit for the latest",
            },
        },
        required=["agent_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    # -- Chat agents ----------------------------------------------------------
    _cap(
        "retell.list_chat_agents",
        "List chat agents (resolver feed for chat agent selectors)",
        {
            **_PAGINATION_PROPS,
            "query": {
                "type": "string",
                "description": "Substring match on chat agent name or id",
            },
        },
    ),
    _cap(
        "retell.get_chat_agent",
        "Read full config of one chat agent",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "version": {
                "type": "integer",
                "description": "Version from list_agent_versions; omit for the latest",
            },
        },
        required=["agent_id"],
    ),
    _cap(
        "retell.create_chat_agent",
        "Create a chat agent for web chat and SMS conversations",
        {
            "response_engine": _RESPONSE_ENGINE_PROP,
            **_CHAT_AGENT_PROPS,
        },
        required=["response_engine"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.update_chat_agent",
        "Patch chat agent config; pass only the fields to change",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "version": {
                "type": "integer",
                "description": "Draft version to edit; omit for the latest draft",
            },
            "response_engine": _RESPONSE_ENGINE_PROP,
            **_CHAT_AGENT_PROPS,
        },
        required=["agent_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_chat_agent",
        "Permanently delete a chat agent and all its versions",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            }
        },
        required=["agent_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.create_chat_agent_version",
        "Create a new draft version of a chat agent, copied from an existing version",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "base_version": {
                "type": "integer",
                "description": "Version from list_agent_versions to copy",
            },
        },
        required=["agent_id", "base_version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.publish_chat_agent",
        "Publish a draft chat agent version so chats can use it",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "version": {
                "type": "integer",
                "description": "Draft version from list_agent_versions to publish",
            },
            "version_title": {
                "type": "string",
                "description": "Label shown in the dashboard version history, e.g. v4 holiday hours",
            },
            "version_description": {
                "type": "string",
                "description": "Release notes for the version",
            },
        },
        required=["agent_id", "version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_chat_agent_version",
        "Delete one unpublished version of a chat agent",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "version": {
                "type": "integer",
                "description": "Version from list_agent_versions to delete",
            },
        },
        required=["agent_id", "version"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    # -- Voices ---------------------------------------------------------------
    _cap(
        "retell.get_voice",
        "Read details and preview URL of one voice",
        {"voice_id": {**_VOICE_REF, "description": "Voice id from list_voices"}},
        required=["voice_id"],
    ),
    _cap(
        "retell.search_voices",
        "Search a voice provider's community library for voices to add",
        {
            "search_query": {
                "type": "string",
                "description": "Words to match in voice name or description",
            },
            "voice_provider": {
                "type": "string",
                "enum": _VOICE_PROVIDER_ENUM,
                "description": "Provider library to search; defaults to elevenlabs",
            },
        },
        required=["search_query"],
    ),
    _cap(
        "retell.add_voice",
        "Add a community voice from a provider library to your account's voices",
        {
            "provider_voice_id": {
                "type": "string",
                "description": "provider_voice_id from search_voices",
            },
            "voice_name": {
                "type": "string",
                "description": "Name the voice will have in list_voices",
            },
            "voice_provider": {
                "type": "string",
                "enum": _VOICE_PROVIDER_ENUM,
                "description": "Provider the voice comes from; defaults to elevenlabs",
            },
            "public_user_id": {
                "type": "string",
                "description": "public_user_id from search_voices, needed for some providers",
            },
        },
        required=["provider_voice_id", "voice_name"],
        scope="retell:manage_voices",
        destructive=True,
        scope_option={
            "scope": "retell:manage_voices",
            "label": "Add community voices to the account",
            "capabilities": ["retell.add_voice"],
            "default": False,
        },
    ),
    # -- LLMs -----------------------------------------------------------------
    _cap(
        "retell.get_llm",
        "Read the prompt, tools and model of one Retell LLM",
        {
            "llm_id": {**_LLM_REF, "description": "LLM id from list_llms"},
            "version": {
                "type": "integer",
                "description": "LLM version; omit for the latest",
            },
        },
        required=["llm_id"],
    ),
    _cap(
        "retell.update_llm",
        "Patch a Retell LLM; pass only the fields to change",
        {
            "llm_id": {**_LLM_REF, "description": "LLM id from list_llms"},
            "version": {
                "type": "integer",
                "description": "Draft version to edit; omit for the latest draft",
            },
            "model": {"type": "string", "enum": _LLM_MODEL_ENUM},
            "general_prompt": {
                "type": "string",
                "description": "System prompt the agent follows on every call",
            },
            "begin_message": {
                "type": "string",
                "description": "First utterance from the agent when call connects",
            },
            "general_tools": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Function calling tool definitions",
            },
            "model_temperature": {"type": "number", "minimum": 0, "maximum": 1},
            "states": {
                "type": "array",
                "items": {"type": "object"},
                "description": "State machine for multi stage call flows",
            },
            **_LLM_EXTRA_PROPS,
        },
        required=["llm_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_llm",
        "Permanently delete a Retell LLM",
        {
            "llm_id": {**_LLM_REF, "description": "LLM id from list_llms"},
            "force_delete": {
                "type": "boolean",
                "description": "Delete even if agents still use this LLM",
            },
        },
        required=["llm_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    # -- Conversation flows ---------------------------------------------------
    _cap(
        "retell.list_conversation_flows",
        "List conversation flows (resolver feed for flow selectors)",
        {**_PAGINATION_PROPS},
    ),
    _cap(
        "retell.get_conversation_flow",
        "Read the nodes, tools and model config of one conversation flow",
        {
            "conversation_flow_id": {
                **_CONVERSATION_FLOW_REF,
                "description": "Flow id from list_conversation_flows",
            },
            "version": {
                "type": "integer",
                "description": "Flow version; omit for the latest",
            },
        },
        required=["conversation_flow_id"],
    ),
    _cap(
        "retell.create_conversation_flow",
        "Create a node based conversation flow usable as an agent response engine",
        {
            "nodes": _FLOW_NODES_PROP,
            "start_speaker": {
                "type": "string",
                "enum": ["user", "agent"],
                "description": "Who speaks first",
            },
            **_CONVERSATION_FLOW_PROPS,
        },
        required=["nodes", "start_speaker"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.update_conversation_flow",
        "Patch a conversation flow; pass only the fields to change",
        {
            "conversation_flow_id": {
                **_CONVERSATION_FLOW_REF,
                "description": "Flow id from list_conversation_flows",
            },
            "version": {
                "type": "integer",
                "description": "Draft version to edit; omit for the latest draft",
            },
            "nodes": _FLOW_NODES_PROP,
            "start_speaker": {
                "type": "string",
                "enum": ["user", "agent"],
                "description": "Who speaks first",
            },
            **_CONVERSATION_FLOW_PROPS,
        },
        required=["conversation_flow_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_conversation_flow",
        "Permanently delete a conversation flow",
        {
            "conversation_flow_id": {
                **_CONVERSATION_FLOW_REF,
                "description": "Flow id from list_conversation_flows",
            },
            "force_delete": {
                "type": "boolean",
                "description": "Delete even if agents still use this flow",
            },
        },
        required=["conversation_flow_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.list_conversation_flow_components",
        "List shared conversation flow subflows (components)",
        {**_PAGINATION_PROPS},
    ),
    _cap(
        "retell.get_conversation_flow_component",
        "Read one shared conversation flow subflow",
        {
            "conversation_flow_component_id": {
                **_COMPONENT_REF,
                "description": "Subflow id from list_conversation_flow_components",
            },
        },
        required=["conversation_flow_component_id"],
    ),
    _cap(
        "retell.create_conversation_flow_component",
        "Create a shared subflow that conversation flows can reuse",
        {
            "name": {
                "type": "string",
                "description": "Name shown in the flow editor component library",
            },
            "nodes": _FLOW_NODES_PROP,
            **_COMPONENT_PROPS,
        },
        required=["name", "nodes"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.update_conversation_flow_component",
        "Patch a shared subflow; changes apply to every flow linking it",
        {
            "conversation_flow_component_id": {
                **_COMPONENT_REF,
                "description": "Subflow id from list_conversation_flow_components",
            },
            "name": {
                "type": "string",
                "description": "Name shown in the flow editor component library",
            },
            "nodes": _FLOW_NODES_PROP,
            **_COMPONENT_PROPS,
        },
        required=["conversation_flow_component_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_conversation_flow_component",
        "Permanently delete a shared subflow",
        {
            "conversation_flow_component_id": {
                **_COMPONENT_REF,
                "description": "Subflow id from list_conversation_flow_components",
            },
        },
        required=["conversation_flow_component_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.get_mcp_tools",
        "List the tools an MCP server configured on an agent exposes",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "mcp_id": {
                "type": "string",
                "description": "MCP id from the agent's LLM or flow mcps config",
            },
            "component_id": {
                "type": "string",
                "description": "Subflow id when the MCP is configured on a subflow",
            },
            "version": {
                "type": "integer",
                "description": "Agent version; omit for the latest",
            },
        },
        required=["agent_id", "mcp_id"],
    ),
    # -- Knowledge bases ------------------------------------------------------
    _cap(
        "retell.list_knowledge_bases",
        "List knowledge bases (resolver feed for knowledge base selectors)",
        {},
    ),
    _cap(
        "retell.get_knowledge_base",
        "Read one knowledge base and its sources",
        {
            "knowledge_base_id": {
                **_KNOWLEDGE_BASE_REF,
                "description": "Knowledge base id from list_knowledge_bases",
            },
        },
        required=["knowledge_base_id"],
    ),
    _cap(
        "retell.create_knowledge_base",
        "Create a knowledge base from text snippets and web pages for agents to ground on",
        {
            "knowledge_base_name": {
                "type": "string",
                "maxLength": 40,
                "description": "Name for the knowledge base",
            },
            "knowledge_base_texts": _KB_TEXTS_PROP,
            "knowledge_base_urls": _KB_URLS_PROP,
            "enable_auto_refresh": {
                "type": "boolean",
                "description": "Re-crawl URL sources daily",
            },
            "max_chunk_size": {
                "type": "integer",
                "description": "Maximum chunk size in characters; fixed after creation",
            },
            "min_chunk_size": {
                "type": "integer",
                "description": "Chunks smaller than this merge with neighbours",
            },
        },
        required=["knowledge_base_name"],
        scope="retell:manage_knowledge_bases",
        destructive=True,
        scope_option={
            "scope": "retell:manage_knowledge_bases",
            "label": "Create, edit, and delete knowledge bases",
            "capabilities": [
                "retell.create_knowledge_base",
                "retell.delete_knowledge_base",
                "retell.add_knowledge_base_sources",
                "retell.delete_knowledge_base_source",
            ],
            "default": False,
        },
    ),
    _cap(
        "retell.delete_knowledge_base",
        "Permanently delete a knowledge base",
        {
            "knowledge_base_id": {
                **_KNOWLEDGE_BASE_REF,
                "description": "Knowledge base id from list_knowledge_bases",
            },
        },
        required=["knowledge_base_id"],
        scope="retell:manage_knowledge_bases",
        destructive=True,
    ),
    _cap(
        "retell.add_knowledge_base_sources",
        "Add text snippets or web pages to an existing knowledge base",
        {
            "knowledge_base_id": {
                **_KNOWLEDGE_BASE_REF,
                "description": "Knowledge base id from list_knowledge_bases",
            },
            "knowledge_base_texts": _KB_TEXTS_PROP,
            "knowledge_base_urls": _KB_URLS_PROP,
        },
        required=["knowledge_base_id"],
        scope="retell:manage_knowledge_bases",
        destructive=True,
    ),
    _cap(
        "retell.delete_knowledge_base_source",
        "Remove one source from a knowledge base",
        {
            "knowledge_base_id": {
                **_KNOWLEDGE_BASE_REF,
                "description": "Knowledge base id from list_knowledge_bases",
            },
            "source_id": {
                "type": "string",
                "description": "source_id from get_knowledge_base",
            },
        },
        required=["knowledge_base_id", "source_id"],
        scope="retell:manage_knowledge_bases",
        destructive=True,
    ),
    # -- Calls ----------------------------------------------------------------
    _cap(
        "retell.register_phone_call",
        "Register a call your own telephony connects to Retell over SIP. Bills per minute.",
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "agent_version": {
                "type": "integer",
                "description": "Agent version; omit for the latest published",
            },
            "direction": {
                "type": "string",
                "enum": ["inbound", "outbound"],
                "description": "Call direction, used for analytics",
            },
            "from_number": {"type": "string", "description": "E.164 caller number"},
            "to_number": {"type": "string", "description": "E.164 callee number"},
            "metadata": {
                "type": "object",
                "description": "Free form key/value stored on the call",
            },
            "retell_llm_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
        },
        required=["agent_id"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.update_live_call",
        "Inject context into, or override variables on, an ongoing call",
        {
            "call_id": {"type": "string", "description": "call_id of an ongoing call"},
            "call_control": {
                "type": "object",
                "description": "{additional_context, trigger_response} to steer the agent now",
                "properties": {
                    "additional_context": {
                        "type": "string",
                        "description": "Text added to the transcript for the next response",
                    },
                    "trigger_response": {
                        "type": "boolean",
                        "description": "Make the agent respond right away",
                    },
                },
            },
            "fields_to_override": {
                "type": "object",
                "description": "{metadata, override_dynamic_variables, data_storage_setting}",
                "properties": {
                    "metadata": {"type": "object"},
                    "override_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
                    "data_storage_setting": _DATA_STORAGE_SETTING_PROP,
                },
            },
        },
        required=["call_id"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.update_call",
        "Update metadata or storage settings on a call record",
        {
            "call_id": {**_CALL_REF, "description": "Call id from list_calls"},
            "metadata": {
                "type": "object",
                "description": "Replaces the call's free form metadata",
            },
            "custom_attributes": {
                "type": "object",
                "description": "Custom attribute values keyed by attribute name",
            },
            "data_storage_setting": _DATA_STORAGE_SETTING_PROP,
        },
        required=["call_id"],
        scope="retell:manage_call_records",
        destructive=True,
        scope_option={
            "scope": "retell:manage_call_records",
            "label": "Edit, re-analyse, and delete call and chat records",
            "capabilities": [
                "retell.update_call",
                "retell.delete_call",
                "retell.rerun_call_analysis",
                "retell.update_chat",
                "retell.delete_chat",
                "retell.rerun_chat_analysis",
            ],
            "default": False,
        },
    ),
    _cap(
        "retell.delete_call",
        "Permanently delete a call with its transcript and recording",
        {"call_id": {**_CALL_REF, "description": "Call id from list_calls"}},
        required=["call_id"],
        scope="retell:manage_call_records",
        destructive=True,
    ),
    _cap(
        "retell.rerun_call_analysis",
        "Re-run post call analysis on an ended call using the agent's current settings",
        {"call_id": {**_CALL_REF, "description": "Call id from list_calls"}},
        required=["call_id"],
        scope="retell:manage_call_records",
        destructive=True,
    ),
    # -- Chats ----------------------------------------------------------------
    _cap(
        "retell.create_chat",
        "Start a chat session with a chat agent. Bills per message.",
        {
            "agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent id from list_chat_agents",
            },
            "agent_version": {
                "type": "integer",
                "description": "Chat agent version; omit for the latest published",
            },
            "metadata": {
                "type": "object",
                "description": "Free form key/value stored on the chat",
            },
            "retell_llm_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
        },
        required=["agent_id"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.create_sms_chat",
        "Start an outbound SMS conversation from one of your numbers. Bills per message.",
        {
            "from_number": {
                **_PHONE_NUMBER_REF,
                "description": "E.164 SMS enabled number on your Retell account",
            },
            "to_number": {
                "type": "string",
                "description": "E.164 destination, e.g. +14155551234",
            },
            "override_agent_id": {
                **_CHAT_AGENT_REF,
                "description": "Chat agent to use instead of the number's default",
            },
            "override_agent_version": {
                "type": "integer",
                "description": "Chat agent version to use",
            },
            "metadata": {
                "type": "object",
                "description": "Free form key/value stored on the chat",
            },
            "retell_llm_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
            "honor_internal_dnc": {
                "type": "boolean",
                "description": "Refuse if to_number is on your do not call list",
            },
        },
        required=["from_number", "to_number"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.create_chat_completion",
        "Send a user message to an ongoing chat and get the agent's reply",
        {
            "chat_id": {**_CHAT_REF, "description": "Chat id from create_chat"},
            "content": {"type": "string", "description": "User message text"},
        },
        required=["chat_id", "content"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.get_chat",
        "Read a chat with its transcript and analysis",
        {"chat_id": {**_CHAT_REF, "description": "Chat id from list_chats"}},
        required=["chat_id"],
    ),
    _cap(
        "retell.list_chats",
        "List chats, newest first (resolver feed for chat selectors)",
        {
            "filter_criteria": {
                "type": "object",
                "description": "Filters such as agent_id, chat_status, start_timestamp",
            },
            **_PAGINATION_PROPS,
            "include_total": {
                "type": "boolean",
                "description": "Also return the total count of matching chats",
            },
            "skip": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of matching chats to skip",
            },
        },
    ),
    _cap(
        "retell.update_chat",
        "Update metadata, variables or storage settings on a chat",
        {
            "chat_id": {**_CHAT_REF, "description": "Chat id from list_chats"},
            "metadata": {
                "type": "object",
                "description": "Replaces the chat's free form metadata",
            },
            "custom_attributes": {
                "type": "object",
                "description": "Custom attribute values keyed by attribute name",
            },
            "data_storage_setting": _CHAT_DATA_STORAGE_SETTING_PROP,
            "override_dynamic_variables": _DYNAMIC_VARIABLES_PROP,
        },
        required=["chat_id"],
        scope="retell:manage_call_records",
        destructive=True,
    ),
    _cap(
        "retell.end_chat",
        "End an ongoing chat",
        {"chat_id": {**_CHAT_REF, "description": "Chat id from list_chats"}},
        required=["chat_id"],
        scope="retell:place_calls",
        destructive=True,
    ),
    _cap(
        "retell.delete_chat",
        "Permanently delete a chat and its transcript",
        {"chat_id": {**_CHAT_REF, "description": "Chat id from list_chats"}},
        required=["chat_id"],
        scope="retell:manage_call_records",
        destructive=True,
    ),
    _cap(
        "retell.rerun_chat_analysis",
        "Re-run post chat analysis on an ended chat",
        {"chat_id": {**_CHAT_REF, "description": "Chat id from list_chats"}},
        required=["chat_id"],
        scope="retell:manage_call_records",
        destructive=True,
    ),
    _cap(
        "retell.agent_playground_completion",
        (
            "Get the agent's next reply for a scripted conversation without "
            "placing a call. Bills LLM usage."
        ),
        {
            "agent_id": {**_AGENT_REF, "description": "Agent id from list_agents"},
            "messages": {
                "type": "array",
                "description": "Conversation so far, e.g. [{role: 'user', content: 'Hi'}]",
                "items": {
                    "type": "object",
                    "properties": {
                        "role": {
                            "type": "string",
                            "description": "user, agent, tool_call_result and so on",
                        },
                        "content": {"type": "string"},
                    },
                    "required": ["role"],
                },
            },
            "version": {
                "type": "integer",
                "description": "Agent version; omit for the latest",
            },
            "component_id": {
                "type": "string",
                "description": "Subflow id to run instead of the whole flow",
            },
            "current_node_id": {
                "type": "string",
                "description": "Flow node to continue from",
            },
            "current_state": {
                "type": "string",
                "description": "LLM state to continue from",
            },
            "dynamic_variables": _DYNAMIC_VARIABLES_PROP,
            "tool_mocks": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Canned tool outputs: {tool_name, input_match_rule, output}",
            },
        },
        required=["agent_id", "messages"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    # -- Phone numbers --------------------------------------------------------
    _cap(
        "retell.get_phone_number",
        "Read routing and SIP settings for one phone number",
        {
            "phone_number": {
                **_PHONE_NUMBER_REF,
                "description": "E.164 phone number from list_phone_numbers",
            },
        },
        required=["phone_number"],
    ),
    _cap(
        "retell.import_phone_number",
        "Import a number you own from your SIP trunk provider (BYO telephony)",
        {
            "phone_number": {
                "type": "string",
                "description": "E.164 number you own, e.g. +14155551234",
            },
            "termination_uri": {
                "type": "string",
                "description": "SIP trunk termination URI, e.g. someuri.pstn.twilio.com",
            },
            "nickname": {"type": "string", "description": "Label for the number"},
            **_PHONE_ROUTING_PROPS,
            "sip_trunk_auth_username": {
                "type": "string",
                "description": "SIP trunk username, if the trunk uses credentials",
            },
            "sip_trunk_auth_password": {
                "type": "string",
                "description": "SIP trunk password, if the trunk uses credentials",
            },
            "transport": {
                "type": "string",
                "enum": ["TCP", "UDP", "TLS"],
                "description": "Outbound SIP transport; defaults to TCP",
            },
            "codecs": _CODECS_PROP,
        },
        required=["phone_number", "termination_uri"],
        scope="retell:manage_phone_numbers",
        destructive=True,
    ),
    # -- Contacts -------------------------------------------------------------
    _cap(
        "retell.list_contacts",
        "List or search contacts (resolver feed for contact selectors)",
        {
            "search_query": {
                "type": "string",
                "description": "Substring match on phone, name, external id or custom fields",
            },
            "filter_criteria": {
                "type": "object",
                "description": "Filters such as do_not_call, contact_tag_ids, phone_number",
            },
            "limit": _PAGINATION_PROPS["limit"],
            "pagination_key": _PAGINATION_PROPS["pagination_key"],
            "sort_order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort by creation time; newest first by default",
            },
            "skip": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of matching contacts to skip",
            },
            "excluded_contact_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Contact ids to leave out of the results",
            },
        },
    ),
    _cap(
        "retell.get_contact",
        "Read one contact with memory and custom fields",
        {
            "contact_id": {
                **_CONTACT_REF,
                "description": "Contact id from list_contacts",
            }
        },
        required=["contact_id"],
    ),
    _cap(
        "retell.get_contact_by_phone",
        "Look up a contact by phone number",
        {
            "phone_number": {
                "type": "string",
                "description": "E.164 phone number, e.g. +14155551234",
            },
        },
        required=["phone_number"],
    ),
    _cap(
        "retell.create_contact",
        "Create a contact that agents can recognise and remember across conversations",
        {
            "phone_number": {
                "type": "string",
                "description": "E.164 phone number, e.g. +14155551234",
            },
            **_CONTACT_PROPS,
        },
        required=["phone_number"],
        scope="retell:manage_contacts",
        destructive=True,
        scope_option={
            "scope": "retell:manage_contacts",
            "label": "Create, edit, delete, and backfill contacts",
            "capabilities": [
                "retell.create_contact",
                "retell.update_contact",
                "retell.delete_contact",
                "retell.backfill_contact_analysis_data",
            ],
            "default": False,
        },
    ),
    _cap(
        "retell.update_contact",
        "Patch a contact; pass only the fields to change",
        {
            "contact_id": {
                **_CONTACT_REF,
                "description": "Contact id from list_contacts",
            },
            **_CONTACT_PROPS,
        },
        required=["contact_id"],
        scope="retell:manage_contacts",
        destructive=True,
    ),
    _cap(
        "retell.delete_contact",
        "Permanently delete a contact",
        {
            "contact_id": {
                **_CONTACT_REF,
                "description": "Contact id from list_contacts",
            }
        },
        required=["contact_id"],
        scope="retell:manage_contacts",
        destructive=True,
    ),
    _cap(
        "retell.list_contact_conversations",
        "List calls and chats with one contact, newest first",
        {
            "contact_id": {
                **_CONTACT_REF,
                "description": "Contact id from list_contacts",
            },
            "limit": _PAGINATION_PROPS["limit"],
            "pagination_key": _PAGINATION_PROPS["pagination_key"],
        },
        required=["contact_id"],
    ),
    _cap(
        "retell.backfill_contact_analysis_data",
        "Start a job that fills contact fields from past call analysis",
        {
            "backfill_attributes": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string"},
                "description": "Contact fields to fill, as named in the CRM config",
            },
            "backfill_call_filter": {
                "type": "object",
                "description": "Which calls to read: {agent_id, start_timestamp}",
            },
        },
        required=["backfill_attributes"],
        scope="retell:manage_contacts",
        destructive=True,
    ),
    _cap(
        "retell.get_contact_backfill_status",
        "Read the status of the latest contact backfill job",
        {},
    ),
    _cap(
        "retell.get_contact_import",
        "Read the status of the latest contact CSV import",
        {},
    ),
    # -- Apps / CRM -----------------------------------------------------------
    _cap(
        "retell.list_apps",
        "List connected third party apps (resolver feed for app selectors)",
        {
            **_PAGINATION_PROPS,
            "privacy_scope": {
                "type": "string",
                "enum": ["standard", "pci"],
                "description": "Only list apps in this privacy scope",
            },
        },
    ),
    _cap(
        "retell.get_app",
        "Read one connected app's settings and connection status",
        {"app_id": {**_APP_REF, "description": "App id from list_apps"}},
        required=["app_id"],
    ),
    _cap(
        "retell.create_app",
        "Connect a CRM, calendar or support app for agent tools. Stores the credentials you pass.",
        {
            "provider": {
                "type": "string",
                "description": "Provider name, e.g. hubspot or salesforce",
            },
            "type": _APP_TYPE_PROP,
            **_APP_PROPS,
        },
        required=["provider", "type"],
        scope="retell:manage_integrations",
        destructive=True,
        scope_option={
            "scope": "retell:manage_integrations",
            "label": "Connect apps, manage CRM sync, and test app credentials",
            "capabilities": [
                "retell.create_app",
                "retell.update_app",
                "retell.delete_app",
                "retell.test_app_auth",
                "retell.update_crm_config",
                "retell.run_crm_sync_job",
            ],
            "default": False,
        },
    ),
    _cap(
        "retell.update_app",
        "Patch a connected app; pass only the fields to change",
        {"app_id": {**_APP_REF, "description": "App id from list_apps"}, **_APP_PROPS},
        required=["app_id"],
        scope="retell:manage_integrations",
        destructive=True,
    ),
    _cap(
        "retell.delete_app",
        "Disconnect and delete a connected app",
        {
            "app_id": {**_APP_REF, "description": "App id from list_apps"},
            "force_delete": {
                "type": "boolean",
                "description": "Delete even if agents or knowledge bases still use it",
            },
        },
        required=["app_id"],
        scope="retell:manage_integrations",
        destructive=True,
    ),
    _cap(
        "retell.list_app_usages",
        "List the agents and knowledge bases that use a connected app",
        {
            "app_id": {**_APP_REF, "description": "App id from list_apps"},
            **_PAGINATION_PROPS,
        },
        required=["app_id"],
    ),
    _cap(
        "retell.test_app_auth",
        "Check that a connected app's stored credentials still work",
        {"app_id": {**_APP_REF, "description": "App id from list_apps"}},
        required=["app_id"],
        scope="retell:manage_integrations",
    ),
    _cap(
        "retell.get_app_tool_schema",
        "Get the tool definition an agent would use for one of an app's tool templates",
        {
            "app_id": {**_APP_REF, "description": "App id from list_apps"},
            "app_tool_template_name": {
                "type": "string",
                "description": "Tool template name offered by the app's provider",
            },
            "parameters": {
                "type": "object",
                "description": "Template parameters, e.g. {calendar_id: '...'}",
            },
        },
        required=["app_id", "app_tool_template_name"],
    ),
    _cap("retell.get_crm_config", "Read the account's contact CRM configuration", {}),
    _cap(
        "retell.update_crm_config",
        "Update contact CRM settings: custom fields, tags, analysis mappings and sync app",
        {
            "app_id": {
                **_APP_REF,
                "description": "CRM app id from list_apps to sync with",
            },
            "custom_fields": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Contact custom field definitions: {name, type}",
            },
            "contact_tags": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Contact tag definitions: {id, label}",
            },
            "crm_analysis_data_mappings": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Map call analysis fields to contact fields",
            },
            "contact_columns_order": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Column order shown in the dashboard contact table",
            },
            "contact_memory_update_prompt": {
                "type": "string",
                "description": "Prompt used to update contact memory after conversations",
            },
        },
        scope="retell:manage_integrations",
        destructive=True,
    ),
    _cap(
        "retell.get_crm_schema",
        "Read the contact fields available on the connected CRM",
        {"app_id": {**_APP_REF, "description": "CRM app id from list_apps"}},
    ),
    _cap(
        "retell.run_crm_sync_job",
        "Start a sync between Retell contacts and the connected CRM",
        {},
        scope="retell:manage_integrations",
        destructive=True,
    ),
    _cap(
        "retell.get_crm_sync_job_status",
        "Read the status of the latest CRM sync job",
        {},
    ),
    # -- Tests ----------------------------------------------------------------
    _cap(
        "retell.list_test_case_definitions",
        "List simulated test cases for a Retell LLM or conversation flow",
        {
            "type": _TEST_ENGINE_TYPE_PROP,
            "llm_id": {**_LLM_REF, "description": "Required when type=retell-llm"},
            "conversation_flow_id": {
                **_CONVERSATION_FLOW_REF,
                "description": "Required when type=conversation-flow",
            },
            "limit": _PAGINATION_PROPS["limit"],
            "pagination_key": _PAGINATION_PROPS["pagination_key"],
        },
        required=["type"],
    ),
    _cap(
        "retell.get_test_case_definition",
        "Read one simulated test case",
        {
            "test_case_definition_id": {
                "type": "string",
                "description": "Test case id from list_test_case_definitions",
            },
        },
        required=["test_case_definition_id"],
    ),
    _cap(
        "retell.create_test_case_definition",
        "Create a simulated user test case with pass/fail metrics",
        {
            "name": {
                "type": "string",
                "description": "Name shown in the test list, e.g. caller asks for a refund",
            },
            "response_engine": _TEST_RESPONSE_ENGINE_PROP,
            **_TEST_CASE_PROPS,
        },
        required=["name", "response_engine", "user_prompt", "metrics"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.update_test_case_definition",
        "Patch a simulated test case; pass only the fields to change",
        {
            "test_case_definition_id": {
                "type": "string",
                "description": "Test case id from list_test_case_definitions",
            },
            "name": {
                "type": "string",
                "description": "Name shown in the test list, e.g. caller asks for a refund",
            },
            "response_engine": _TEST_RESPONSE_ENGINE_PROP,
            **_TEST_CASE_PROPS,
        },
        required=["test_case_definition_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.delete_test_case_definition",
        "Permanently delete a simulated test case",
        {
            "test_case_definition_id": {
                "type": "string",
                "description": "Test case id from list_test_case_definitions",
            },
        },
        required=["test_case_definition_id"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.create_batch_test",
        "Run a set of test cases against an LLM or flow. Bills LLM usage per test.",
        {
            "response_engine": _TEST_RESPONSE_ENGINE_PROP,
            "test_case_definition_ids": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "string"},
                "description": "Test case ids from list_test_case_definitions",
            },
        },
        required=["response_engine", "test_case_definition_ids"],
        scope="retell:manage_agents",
        destructive=True,
    ),
    _cap(
        "retell.get_batch_test",
        "Read pass/fail counts and status of one batch test",
        {
            "test_case_batch_job_id": {
                "type": "string",
                "description": "Batch test id from list_batch_tests or create_batch_test",
            },
        },
        required=["test_case_batch_job_id"],
    ),
    _cap(
        "retell.list_batch_tests",
        "List batch test runs for a Retell LLM or conversation flow",
        {
            "type": _TEST_ENGINE_TYPE_PROP,
            "llm_id": {**_LLM_REF, "description": "Required when type=retell-llm"},
            "conversation_flow_id": {
                **_CONVERSATION_FLOW_REF,
                "description": "Required when type=conversation-flow",
            },
            "version": {
                "type": "integer",
                "description": "Only list runs against this engine version",
            },
            "limit": _PAGINATION_PROPS["limit"],
            "pagination_key": _PAGINATION_PROPS["pagination_key"],
        },
        required=["type"],
    ),
    _cap(
        "retell.get_test_run",
        "Read one test case run with its transcript and metric results",
        {
            "test_case_job_id": {
                "type": "string",
                "description": "Test run id from list_test_runs",
            },
        },
        required=["test_case_job_id"],
    ),
    _cap(
        "retell.list_test_runs",
        "List the individual test case runs inside a batch test",
        {
            "test_case_batch_job_id": {
                "type": "string",
                "description": "Batch test id from list_batch_tests or create_batch_test",
            },
            "limit": _PAGINATION_PROPS["limit"],
            "pagination_key": _PAGINATION_PROPS["pagination_key"],
        },
        required=["test_case_batch_job_id"],
    ),
    # -- Account --------------------------------------------------------------
    _cap(
        "retell.get_concurrency",
        "Read the account's call concurrency limit and current usage",
        {},
    ),
    _cap(
        "retell.get_api_key_info",
        "Read the org name and key name for the connected API key",
        {},
    ),
    _cap(
        "retell.list_export_requests",
        "List call and chat data export requests with download URLs",
        {**_PAGINATION_PROPS},
    ),
]
