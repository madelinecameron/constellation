# Retell AI Connector Spec

**Provider ID:** `retell`
**Category:** `CategoryAI`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** V=3 E=5 M=4 (Σ=12) — primary capability route: phone-call voice agents (bundled telephony + STT + TTS + orchestration)
**Status:** Spec draft — 2026-05-29

## Summary
Place and receive real phone calls through Retell AI's bundled voice-agent stack (STT + TTS + LLM orchestration + carrier). The agent uses it to make outbound calls (sales follow-ups, appointment reminders, callbacks), manage the conversational agents it deploys, list call transcripts and recordings, and provision phone numbers. Retell is the turnkey alternative to gluing Twilio + Deepgram + ElevenLabs + Vapi together — operators trade flexibility for "agent on a phone call in one connector."

## Provider config

```go
"retell": {
    ID:          "retell",
    DisplayName: "Retell AI",
    Description: "Place and receive phone calls via AI voice agents; manage agents, voices, calls, and phone numbers",
    Category:    CategoryAI,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "api_key",
            Label:    "API key",
            Secret:   true,
            HelpText: "Create under Dashboard → API Keys. The key has full access to your Retell account.",
            DocURL:   "https://dashboard.retellai.com/apiKeys",
        },
    },
},
```

## Auth setup (operator notes)

1. Sign up at https://dashboard.retellai.com.
2. Top up account balance (calls bill per-minute against prepaid credits — usually $0.07-$0.31/min depending on voice and model).
3. **Dashboard → API Keys → Create New Key**. Copy the key once.
4. Paste it when `sat auth` asks for it.
5. **Provision a phone number** before placing outbound calls: either buy a Retell-managed number (`buy_phone_number`) or BYO a Twilio number (out of scope for this connector; configured in the Retell dashboard). Outbound calls without a `from_number` are rejected.
6. **Create at least one agent** (`create_agent`) — Retell calls are always tied to an agent, which bundles the LLM prompt, voice, and behavior.
7. **Webhooks** for call lifecycle events (started/ended/transcript) are configured at agent-create time. They're outside the scope of this connector — see Provider notes.

## Capability index

All capabilities go through the official `retell-sdk` (pinned `>=6.2.14,<7`),
which owns the REST paths. Base URL `https://api.retellai.com`. Paged lists
return `{<items_key>: [...], pagination_key, has_more}` (plus `total` when the
provider sends it); pass `pagination_key` back to get the next page.

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `retell.list_agents` | `POST /v2/list-agents` | `retell:read` | no |
| `retell.get_agent` | `GET /get-agent/{agent_id}` | `retell:read` | no |
| `retell.create_agent` | `POST /create-agent` | `retell:manage_agents` | yes |
| `retell.update_agent` | `PATCH /update-agent/{agent_id}` | `retell:manage_agents` | yes |
| `retell.delete_agent` | `DELETE /delete-agent/{agent_id}` | `retell:manage_agents` | yes |
| `retell.list_voices` | `GET /list-voices` | `retell:read` | no |
| `retell.list_llms` | `GET /v2/list-retell-llms` | `retell:read` | no |
| `retell.create_llm` | `POST /create-retell-llm` | `retell:manage_agents` | yes |
| `retell.create_phone_call` | `POST /v2/create-phone-call` | `retell:place_calls` | yes |
| `retell.create_web_call` | `POST /v3/create-web-call` | `retell:place_calls` | yes |
| `retell.get_call` | `GET /v2/get-call/{call_id}` | `retell:read` | no |
| `retell.list_calls` | `POST /v3/list-calls` | `retell:read` | no |
| `retell.end_call` | `POST /v2/stop-call/{call_id}` | `retell:place_calls` | yes |
| `retell.list_phone_numbers` | `GET /v2/list-phone-numbers` | `retell:read` | no |
| `retell.buy_phone_number` | `POST /create-phone-number` | `retell:manage_phone_numbers` | yes |
| `retell.update_phone_number` | `PATCH /update-phone-number/{phone_number}` | `retell:manage_phone_numbers` | yes |
| `retell.delete_phone_number` | `DELETE /delete-phone-number/{phone_number}` | `retell:manage_phone_numbers` | yes |
| `retell.create_batch_call` | `POST /create-batch-call` | `retell:place_calls` | yes |
| `retell.list_agent_versions` | `GET /list-agent-versions/{agent_id}` | `retell:read` | no |
| `retell.create_agent_version` | `POST /create-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.publish_agent` | `POST /publish-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.delete_agent_version` | `DELETE /delete-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.repair_agent` | `POST /repair-agent/{agent_id}` | `retell:manage_agents` | yes |
| `retell.list_chat_agents` | `POST /v2/list-agents` | `retell:read` | no |
| `retell.get_chat_agent` | `GET /get-chat-agent/{agent_id}` | `retell:read` | no |
| `retell.create_chat_agent` | `POST /create-chat-agent` | `retell:manage_agents` | yes |
| `retell.update_chat_agent` | `PATCH /update-chat-agent/{agent_id}` | `retell:manage_agents` | yes |
| `retell.delete_chat_agent` | `DELETE /delete-chat-agent/{agent_id}` | `retell:manage_agents` | yes |
| `retell.create_chat_agent_version` | `POST /create-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.publish_chat_agent` | `POST /publish-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.delete_chat_agent_version` | `DELETE /delete-agent-version/{agent_id}` | `retell:manage_agents` | yes |
| `retell.get_voice` | `GET /get-voice/{voice_id}` | `retell:read` | no |
| `retell.search_voices` | `POST /search-community-voice` | `retell:read` | no |
| `retell.add_voice` | `POST /add-community-voice` | `retell:manage_voices` | yes |
| `retell.get_llm` | `GET /get-retell-llm/{llm_id}` | `retell:read` | no |
| `retell.update_llm` | `PATCH /update-retell-llm/{llm_id}` | `retell:manage_agents` | yes |
| `retell.delete_llm` | `DELETE /delete-retell-llm/{llm_id}` | `retell:manage_agents` | yes |
| `retell.list_conversation_flows` | `GET /v2/list-conversation-flows` | `retell:read` | no |
| `retell.get_conversation_flow` | `GET /get-conversation-flow/{conversation_flow_id}` | `retell:read` | no |
| `retell.create_conversation_flow` | `POST /create-conversation-flow` | `retell:manage_agents` | yes |
| `retell.update_conversation_flow` | `PATCH /update-conversation-flow/{conversation_flow_id}` | `retell:manage_agents` | yes |
| `retell.delete_conversation_flow` | `DELETE /delete-conversation-flow/{conversation_flow_id}` | `retell:manage_agents` | yes |
| `retell.list_conversation_flow_components` | `GET /v2/list-conversation-flow-components` | `retell:read` | no |
| `retell.get_conversation_flow_component` | `GET /get-conversation-flow-component/{conversation_flow_component_id}` | `retell:read` | no |
| `retell.create_conversation_flow_component` | `POST /create-conversation-flow-component` | `retell:manage_agents` | yes |
| `retell.update_conversation_flow_component` | `PATCH /update-conversation-flow-component/{conversation_flow_component_id}` | `retell:manage_agents` | yes |
| `retell.delete_conversation_flow_component` | `DELETE /delete-conversation-flow-component/{conversation_flow_component_id}` | `retell:manage_agents` | yes |
| `retell.get_mcp_tools` | `GET /get-mcp-tools/{agent_id}` | `retell:read` | no |
| `retell.list_knowledge_bases` | `GET /list-knowledge-bases` | `retell:read` | no |
| `retell.get_knowledge_base` | `GET /get-knowledge-base/{knowledge_base_id}` | `retell:read` | no |
| `retell.create_knowledge_base` | `POST /create-knowledge-base` | `retell:manage_knowledge_bases` | yes |
| `retell.delete_knowledge_base` | `DELETE /delete-knowledge-base/{knowledge_base_id}` | `retell:manage_knowledge_bases` | yes |
| `retell.add_knowledge_base_sources` | `POST /add-knowledge-base-sources/{knowledge_base_id}` | `retell:manage_knowledge_bases` | yes |
| `retell.delete_knowledge_base_source` | `DELETE /delete-knowledge-base-source/{knowledge_base_id}/source/{source_id}` | `retell:manage_knowledge_bases` | yes |
| `retell.register_phone_call` | `POST /v2/register-phone-call` | `retell:place_calls` | yes |
| `retell.update_live_call` | `PATCH /v2/update-live-call/{call_id}` | `retell:place_calls` | yes |
| `retell.update_call` | `PATCH /v2/update-call/{call_id}` | `retell:manage_call_records` | yes |
| `retell.delete_call` | `DELETE /v2/delete-call/{call_id}` | `retell:manage_call_records` | yes |
| `retell.rerun_call_analysis` | `PUT /rerun-call-analysis/{call_id}` | `retell:manage_call_records` | yes |
| `retell.create_chat` | `POST /create-chat` | `retell:place_calls` | yes |
| `retell.create_sms_chat` | `POST /create-sms-chat` | `retell:place_calls` | yes |
| `retell.create_chat_completion` | `POST /create-chat-completion` | `retell:place_calls` | yes |
| `retell.get_chat` | `GET /get-chat/{chat_id}` | `retell:read` | no |
| `retell.list_chats` | `POST /v3/list-chats` | `retell:read` | no |
| `retell.update_chat` | `PATCH /update-chat/{chat_id}` | `retell:manage_call_records` | yes |
| `retell.end_chat` | `PATCH /end-chat/{chat_id}` | `retell:place_calls` | yes |
| `retell.delete_chat` | `DELETE /delete-chat/{chat_id}` | `retell:manage_call_records` | yes |
| `retell.rerun_chat_analysis` | `PUT /rerun-chat-analysis/{chat_id}` | `retell:manage_call_records` | yes |
| `retell.agent_playground_completion` | `POST /agent-playground-completion/{agent_id}` | `retell:manage_agents` | yes |
| `retell.get_phone_number` | `GET /get-phone-number/{phone_number}` | `retell:read` | no |
| `retell.import_phone_number` | `POST /import-phone-number` | `retell:manage_phone_numbers` | yes |
| `retell.list_contacts` | `POST /list-contacts` | `retell:read` | no |
| `retell.get_contact` | `GET /get-contact/{contact_id}` | `retell:read` | no |
| `retell.get_contact_by_phone` | `GET /get-contact-by-phone/{phone_number}` | `retell:read` | no |
| `retell.create_contact` | `POST /create-contact` | `retell:manage_contacts` | yes |
| `retell.update_contact` | `PATCH /update-contact/{contact_id}` | `retell:manage_contacts` | yes |
| `retell.delete_contact` | `DELETE /delete-contact/{contact_id}` | `retell:manage_contacts` | yes |
| `retell.list_contact_conversations` | `GET /list-contact-conversations/{contact_id}` | `retell:read` | no |
| `retell.backfill_contact_analysis_data` | `POST /backfill-contact-analysis-data` | `retell:manage_contacts` | yes |
| `retell.get_contact_backfill_status` | `GET /get-backfill-contact-job-status` | `retell:read` | no |
| `retell.get_contact_import` | `GET /get-contact-import` | `retell:read` | no |
| `retell.list_apps` | `GET /list-apps` | `retell:read` | no |
| `retell.get_app` | `GET /get-app/{app_id}` | `retell:read` | no |
| `retell.create_app` | `POST /create-app` | `retell:manage_integrations` | yes |
| `retell.update_app` | `PATCH /update-app/{app_id}` | `retell:manage_integrations` | yes |
| `retell.delete_app` | `DELETE /delete-app/{app_id}` | `retell:manage_integrations` | yes |
| `retell.list_app_usages` | `GET /list-app-usages/{app_id}` | `retell:read` | no |
| `retell.test_app_auth` | `POST /test-app-auth/{app_id}` | `retell:manage_integrations` | no |
| `retell.get_app_tool_schema` | `POST /get-app-tool-schema/{app_id}` | `retell:read` | no |
| `retell.get_crm_config` | `GET /get-crm-config` | `retell:read` | no |
| `retell.update_crm_config` | `POST /update-crm-config` | `retell:manage_integrations` | yes |
| `retell.get_crm_schema` | `GET /get-crm-schema` | `retell:read` | no |
| `retell.run_crm_sync_job` | `POST /run-sync-job` | `retell:manage_integrations` | yes |
| `retell.get_crm_sync_job_status` | `GET /get-sync-job-status` | `retell:read` | no |
| `retell.list_test_case_definitions` | `GET /v2/list-test-case-definitions` | `retell:read` | no |
| `retell.get_test_case_definition` | `GET /get-test-case-definition/{test_case_definition_id}` | `retell:read` | no |
| `retell.create_test_case_definition` | `POST /create-test-case-definition` | `retell:manage_agents` | yes |
| `retell.update_test_case_definition` | `PUT /update-test-case-definition/{test_case_definition_id}` | `retell:manage_agents` | yes |
| `retell.delete_test_case_definition` | `DELETE /delete-test-case-definition/{test_case_definition_id}` | `retell:manage_agents` | yes |
| `retell.create_batch_test` | `POST /create-batch-test` | `retell:manage_agents` | yes |
| `retell.get_batch_test` | `GET /get-batch-test/{test_case_batch_job_id}` | `retell:read` | no |
| `retell.list_batch_tests` | `GET /v2/list-batch-tests` | `retell:read` | no |
| `retell.get_test_run` | `GET /get-test-run/{test_case_job_id}` | `retell:read` | no |
| `retell.list_test_runs` | `GET /v2/list-test-runs/{test_case_batch_job_id}` | `retell:read` | no |
| `retell.get_concurrency` | `GET /get-concurrency` | `retell:read` | no |
| `retell.get_api_key_info` | `GET /get-api-key-info` | `retell:read` | no |
| `retell.list_export_requests` | `GET /v2/list-export-requests` | `retell:read` | no |

### Excluded endpoints

| Endpoint | Reason |
|---|---|
| `POST /clone-voice` | Multipart audio file upload; the JSON contract cannot carry it |
| `POST /create-asset` | Multipart binary upload |
| `POST /upload-contact-import-file`, `POST /create-contact-import` | Multipart CSV upload; the import needs the upload's id |
| `POST /v2/listen-live-call/{call_id}`, `POST /v2/take-over-live-call/{call_id}` | Return a realtime media (WebRTC/LiveKit) session token; useless without a streaming client |
| Monitor Call WebSocket, LLM WebSocket | WebSocket protocols, not request/response |
| Knowledge base `knowledge_base_files` | Multipart file upload; texts and URLs are supported |

## Capability details

The sections below document the original capabilities in depth.


### `retell.list_agents`
- **Description:** Resolver feed for configured agents.
- **HTTP:** `POST https://api.retellai.com/v2/list-agents`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ agents: [{agent_id, agent_name, voice_id, language, response_engine, last_modification_timestamp}] }`

### `retell.get_agent`
- **Description:** Read full config of one agent.
- **HTTP:** `GET https://api.retellai.com/get-agent/{agent_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      }
    },
    "required": ["agent_id"]
  }
  ```
- **Returns:** `{ agent_id, agent_name, voice_id, response_engine, language, webhook_url, boosted_keywords, voice_temperature, voice_speed, interruption_sensitivity, responsiveness, enable_backchannel, end_call_after_silence_ms, max_call_duration_ms }`

### `retell.create_agent`
- **Description:** Provision a new agent.
- **HTTP:** `POST https://api.retellai.com/create-agent`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "agent_name": {"type": "string"},
      "voice_id": {
        "type": "string",
        "x-enum-from": "retell.list_voices",
        "x-enum-value-path": "$.voices[*].voice_id",
        "x-enum-label-path": "$.voices[*].voice_name"
      },
      "response_engine": {
        "type": "object",
        "description": "{type: 'retell-llm', llm_id: '...'} or {type: 'custom-llm', llm_websocket_url: '...'}",
        "properties": {
          "type": {"type": "string", "enum": ["retell-llm", "custom-llm"]},
          "llm_id": {
            "type": "string",
            "x-enum-from": "retell.list_llms",
            "x-enum-value-path": "$.llms[*].llm_id",
            "x-enum-label-path": "$.llms[*].model"
          },
          "llm_websocket_url": {"type": "string", "format": "uri"}
        }
      },
      "language": {"oneOf": [{"type": "string", "enum": ["en-US", "en-IN", "en-GB", "...63 locales, see capabilities.py _LANGUAGE_ENUM"]}, {"type": "array", "items": {"type": "string", "enum": ["...same locales"]}}], "default": "en-US"},
      "webhook_url": {"type": "string", "format": "uri", "description": "Receives call_started/call_ended/call_analyzed events"},
      "voice_temperature": {"type": "number", "minimum": 0, "maximum": 2, "default": 1},
      "voice_speed": {"type": "number", "minimum": 0.5, "maximum": 2, "default": 1},
      "interruption_sensitivity": {"type": "number", "minimum": 0, "maximum": 1, "default": 1},
      "responsiveness": {"type": "number", "minimum": 0, "maximum": 1, "default": 1},
      "enable_backchannel": {"type": "boolean", "default": false, "description": "Agent says 'mm-hmm' while user talks"},
      "boosted_keywords": {"type": "array", "items": {"type": "string"}, "description": "Words STT should bias toward"},
      "end_call_after_silence_ms": {"type": "integer", "default": 600000},
      "max_call_duration_ms": {"type": "integer", "default": 3600000}
    },
    "required": ["voice_id", "response_engine"]
  }
  ```
- **Returns:** `{ agent_id }`

### `retell.update_agent`
- **Description:** Patch agent config; pass only the fields to change.
- **HTTP:** `PATCH https://api.retellai.com/update-agent/{agent_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "agent_name": {"type": "string"},
      "voice_id": {
        "type": "string",
        "x-enum-from": "retell.list_voices",
        "x-enum-value-path": "$.voices[*].voice_id",
        "x-enum-label-path": "$.voices[*].voice_name"
      },
      "webhook_url": {"type": "string", "format": "uri"},
      "voice_temperature": {"type": "number"},
      "voice_speed": {"type": "number"},
      "responsiveness": {"type": "number"},
      "interruption_sensitivity": {"type": "number"},
      "enable_backchannel": {"type": "boolean"},
      "boosted_keywords": {"type": "array", "items": {"type": "string"}},
      "language": {"type": "string"}
    },
    "required": ["agent_id"]
  }
  ```
- **Returns:** `{ agent_id, last_modification_timestamp }`

### `retell.delete_agent`
- **Description:** Permanently delete an agent. Destructive — requires `confirm: true`.
- **HTTP:** `DELETE https://api.retellai.com/delete-agent/{agent_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "confirm": {"type": "boolean"}
    },
    "required": ["agent_id", "confirm"]
  }
  ```
- **Returns:** `{ ok: true }`

### `retell.list_voices`
- **Description:** Resolver feed for available voices (Retell-managed + cloned).
- **HTTP:** `GET https://api.retellai.com/list-voices`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ voices: [{voice_id, voice_name, provider, gender, accent, age, preview_audio_url}] }`

### `retell.list_llms`
- **Description:** Resolver feed for configured Retell-managed LLMs (each holds a prompt + tools + model).
- **HTTP:** `GET https://api.retellai.com/v2/list-retell-llms`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ llms: [{llm_id, model, general_prompt, general_tools, states, last_modification_timestamp}] }`

### `retell.create_llm`
- **Description:** Create a Retell-managed LLM (a reusable prompt + tool config attached to one or more agents).
- **HTTP:** `POST https://api.retellai.com/create-retell-llm`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "model": {"type": "string", "enum": ["gpt-4.1", "gpt-4.1-mini", "gpt-5", "...see capabilities.py _LLM_MODEL_ENUM"], "description": "Model that writes the agent replies; omit for Retell's default"},
      "general_prompt": {"type": "string", "description": "System prompt the agent follows on every call"},
      "begin_message": {"type": "string", "description": "First utterance from the agent when call connects"},
      "general_tools": {"type": "array", "items": {"type": "object"}, "description": "Function-calling tool definitions"},
      "model_temperature": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.7},
      "states": {"type": "array", "items": {"type": "object"}, "description": "Optional state machine for multi-stage call flows"}
    },
    "required": ["general_prompt"]
  }
  ```
- **Returns:** `{ llm_id }`

### `retell.create_phone_call`
- **Description:** Place an outbound phone call. The agent's `voice_id` and LLM drive the conversation; the caller is the `from_number`.
- **HTTP:** `POST https://api.retellai.com/v2/create-phone-call`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "from_number": {
        "type": "string",
        "description": "E.164 phone number on your Retell account",
        "x-enum-from": "retell.list_phone_numbers",
        "x-enum-value-path": "$.phone_numbers[*].phone_number",
        "x-enum-label-path": "$.phone_numbers[*].nickname"
      },
      "to_number": {"type": "string", "description": "E.164 destination, e.g. +14155551234"},
      "override_agent_id": {
        "type": "string",
        "description": "Use this agent for the call instead of the default attached to from_number",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "metadata": {"type": "object", "description": "Free-form key/value; echoed back in call_ended webhook"},
      "retell_llm_dynamic_variables": {"type": "object", "additionalProperties": {"type": "string"}, "description": "Template substitutions in the LLM's prompt, e.g. {customer_name: 'Mads'}"}
    },
    "required": ["from_number", "to_number"]
  }
  ```
- **Returns:** `{ call_id, call_type: 'phone_call', from_number, to_number, agent_id, call_status: 'registered' }`

### `retell.create_web_call`
- **Description:** Create a web call (browser-based; returns an access token the frontend can use with the Retell client SDK).
- **HTTP:** `POST https://api.retellai.com/v3/create-web-call`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "metadata": {"type": "object"},
      "retell_llm_dynamic_variables": {"type": "object", "additionalProperties": {"type": "string"}}
    },
    "required": ["agent_id"]
  }
  ```
- **Returns:** `{ call_id, access_token, call_type: 'web_call', agent_id, call_status: 'registered' }`

### `retell.get_call`
- **Description:** Inspect a call's state (also transcript + recording once `call_status=ended`).
- **HTTP:** `GET https://api.retellai.com/v2/get-call/{call_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "call_id": {
        "type": "string",
        "x-enum-from": "retell.list_calls",
        "x-enum-value-path": "$.calls[*].call_id",
        "x-enum-label-path": "$.calls[*].to_number"
      }
    },
    "required": ["call_id"]
  }
  ```
- **Returns:** `{ call_id, agent_id, call_status, call_type, start_timestamp, end_timestamp, transcript, transcript_object, recording_url, public_log_url, call_analysis: {call_summary, user_sentiment, call_successful}, metadata, retell_llm_dynamic_variables, disconnection_reason, latency_metrics }`

### `retell.list_calls`
- **Description:** Resolver feed for recent calls (cursor-paginated).
- **HTTP:** `POST https://api.retellai.com/v3/list-calls`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "filter_criteria": {
        "type": "object",
        "properties": {
          "agent_id": {"type": "array", "items": {"type": "string"}},
          "call_status": {"type": "array", "items": {"type": "string", "enum": ["registered", "ongoing", "ended", "error"]}},
          "from_number": {"type": "array", "items": {"type": "string"}},
          "to_number": {"type": "array", "items": {"type": "string"}},
          "start_timestamp": {"type": "object", "properties": {"lower_threshold": {"type": "integer"}, "upper_threshold": {"type": "integer"}}, "description": "Unix millis"}
        }
      },
      "sort_order": {"type": "string", "enum": ["ascending", "descending"], "default": "descending"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 50},
      "pagination_key": {"type": "string", "description": "call_id of last item in previous page"}
    }
  }
  ```
- **Returns:** `{ calls: [{call_id, call_status, agent_id, from_number, to_number, start_timestamp, end_timestamp, duration_ms, call_analysis}], pagination_key }`

### `retell.end_call`
- **Description:** Hang up an ongoing call.
- **HTTP:** `POST https://api.retellai.com/v2/stop-call/{call_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "call_id": {"type": "string"}
    },
    "required": ["call_id"]
  }
  ```
- **Returns:** `{ ok: true }`

### `retell.list_phone_numbers`
- **Description:** Resolver feed for phone numbers attached to the account (Retell-managed + BYO).
- **HTTP:** `GET https://api.retellai.com/v2/list-phone-numbers`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ phone_numbers: [{phone_number, nickname, inbound_agent_id, outbound_agent_id, area_code, last_modification_timestamp}] }`

### `retell.buy_phone_number`
- **Description:** Buy a new Retell-managed phone number. Charges immediately ($2/mo + per-minute usage).
- **HTTP:** `POST https://api.retellai.com/create-phone-number`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "area_code": {"type": "integer", "description": "US/CA area code, e.g. 415"},
      "nickname": {"type": "string"},
      "inbound_agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "outbound_agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      }
    }
  }
  ```
- **Returns:** `{ phone_number, area_code, nickname }`

### `retell.update_phone_number`
- **Description:** Attach a different inbound/outbound agent to an existing number.
- **HTTP:** `PATCH https://api.retellai.com/update-phone-number/{phone_number}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "phone_number": {
        "type": "string",
        "x-enum-from": "retell.list_phone_numbers",
        "x-enum-value-path": "$.phone_numbers[*].phone_number",
        "x-enum-label-path": "$.phone_numbers[*].nickname"
      },
      "nickname": {"type": "string"},
      "inbound_agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      },
      "outbound_agent_id": {
        "type": "string",
        "x-enum-from": "retell.list_agents",
        "x-enum-value-path": "$.agents[*].agent_id",
        "x-enum-label-path": "$.agents[*].agent_name"
      }
    },
    "required": ["phone_number"]
  }
  ```
- **Returns:** `{ phone_number, nickname, inbound_agent_id, outbound_agent_id }`

### `retell.delete_phone_number`
- **Description:** Release a Retell-managed number (stops billing). Destructive — requires `confirm: true`.
- **HTTP:** `DELETE https://api.retellai.com/delete-phone-number/{phone_number}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "phone_number": {
        "type": "string",
        "x-enum-from": "retell.list_phone_numbers",
        "x-enum-value-path": "$.phone_numbers[*].phone_number",
        "x-enum-label-path": "$.phone_numbers[*].nickname"
      },
      "confirm": {"type": "boolean"}
    },
    "required": ["phone_number", "confirm"]
  }
  ```
- **Returns:** `{ ok: true }`

### `retell.create_batch_call`
- **Description:** Schedule outbound calls to a list of recipients in one request (campaign dialer).
- **HTTP:** `POST https://api.retellai.com/create-batch-call`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "from_number": {
        "type": "string",
        "x-enum-from": "retell.list_phone_numbers",
        "x-enum-value-path": "$.phone_numbers[*].phone_number",
        "x-enum-label-path": "$.phone_numbers[*].nickname"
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
            "retell_llm_dynamic_variables": {"type": "object", "additionalProperties": {"type": "string"}}
          },
          "required": ["to_number"]
        }
      },
      "trigger_timestamp": {"type": "integer", "format": "unix-millis", "description": "Schedule for later; omit to start immediately"}
    },
    "required": ["from_number", "tasks"]
  }
  ```
- **Returns:** `{ batch_call_id, name, scheduled_timestamp, total_task_count }`

## Scope options

Retell uses a single account-wide API key, so these are Constellation permission
groupings, not provider scopes. Only `retell:read` is granted by default.

| Scope | Covers |
|---|---|
| `retell:read` | Every list/get/search capability |
| `retell:manage_agents` | Voice and chat agents, versions, LLMs, conversation flows and subflows, playground, simulated tests |
| `retell:manage_knowledge_bases` | Create/delete knowledge bases and their sources |
| `retell:place_calls` | Phone, web and registered calls, live call control, chats and SMS (all billed) |
| `retell:manage_call_records` | Edit, re-analyse and delete call and chat records |
| `retell:manage_phone_numbers` | Buy, import, update and release numbers |
| `retell:manage_voices` | Add community voices |
| `retell:manage_contacts` | Create, edit, delete and backfill contacts |
| `retell:manage_integrations` | Connected apps, CRM config and sync jobs |

## Verify method

**Probe:** `retell.get_api_key_info` (`GET https://api.retellai.com/get-api-key-info`). One read-only call that returns the org and key name for the stored key. No other capability is tried if it fails.

**Credentials exercised:** the stored Retell API key in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect". Retell also returns 401 with a reason field if the account is suspended (billing failure); the adapter surfaces the reason in the error message.
- 403 → `INVALID_TOKEN`.
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **No OAuth.** A single API key per account; no per-user or per-scope distinction. Document this clearly so operators understand the agent has full account power.
- **Agents bundle voice + LLM + behavior.** An "agent" in Retell is a config blob — voice_id, LLM (Retell-managed or custom WebSocket), prompts, sensitivity knobs. A call is always tied to one agent.
- **Two call modes.** Phone calls (PSTN) require a `from_number`. Web calls return an `access_token` the operator's frontend feeds into Retell's browser SDK (`retell-client-js-sdk`). They share the same `call_id` namespace and transcript/recording surface.
- **Webhooks are the canonical observability path.** Call lifecycle events (`call_started`, `call_ended`, `call_analyzed`) deliver to the agent's `webhook_url`. The connector exposes `get_call` for polling, which is sufficient for "did this call complete and what was said", but agents that need real-time signals should set up webhooks on the Retell side (out of scope for this connector). Document in agent-facing copy.
- **Dynamic variables.** `retell_llm_dynamic_variables` substitute into the LLM's prompt at call time (Mustache-style `{{customer_name}}`). Cheap personalization without modifying the agent config.
- **E.164 only.** Numbers must include the `+` and country code. Reject anything else as `ErrBadRequest`.
- **Call cost.** Each minute bills per agent's voice + LLM choice. Surface `latency_metrics` and call analysis in `get_call` so the agent can audit cost-per-call.
- **Custom LLM (`type: custom-llm`).** The operator hosts a WebSocket endpoint that Retell calls per-turn for LLM completions. Powerful but out of scope for the agent to wire — assume `retell-llm` for the common path.
- **No transcript streaming on read.** `get_call` returns the full transcript only after `call_status=ended`. For real-time transcription, webhooks (or the Retell Realtime API) are required.
- **Rate limits.** 100 req/min on the management surface; 60 outbound calls/min on the dialer. 429 returns retryable.
- **Recording URLs expire.** Retell-hosted recording URLs are presigned; the agent should download promptly if persistence matters.

## Response scrubbing

`auth_config` on app responses keeps only `type`, `client_id` and `username`;
any echoed secret (client secret, API key, password, tokens) is dropped.

## Roadmap

- Batch call status polling, once Retell exposes list/get batch call endpoints.
