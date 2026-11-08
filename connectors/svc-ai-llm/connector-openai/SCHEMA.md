# OpenAI Connector — Target Schema Spec

Target `parameter_schema` for every OpenAI capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Audit findings: [`../docs/agent-permissioning/openai.md`](../docs/agent-permissioning/openai.md)
- Provider docs: <https://platform.openai.com/docs/api-reference>

## Design decisions (settled)

1. **No OAuth.** Auth is a static API key (`sk-...` or `sk-proj-...`). Optional
   `OpenAI-Organization` and `OpenAI-Project` headers carry org/project scoping.
2. **`model` resolver-binds to `openai.list_models`.** The runtime enum returns
   every model the key can access; operators MUST narrow to an approved subset
   (e.g. `gpt-4o-mini` only) at the permissioning layer.
3. **`max_tokens` has no schema upper bound.** It is the primary cost lever and
   the ceiling is applied at the permissioning layer, where it can be
   per-tenant configured. Schema declaring an arbitrary cap would be misleading.
4. **`messages.content` is unbounded free text** (or a multimodal array). Schema
   cannot constrain shape — it is a read-surface, not a permissioning hinge.
5. **`tools` and `tool_choice` shapes vary** with the function set the caller
   defines. Documented as opaque arrays/objects.
6. **Image / speech capabilities default to `default: false`** in their scope
   options. Per-call cost is high enough that operator opt-in is the
   appropriate default.
7. **Streaming is NOT supported in v1.** `stream` is always set to `false` on
   chat completions. SSE will be added in a follow-up that wires the unary
   response port to the streaming port on the shared shell.
8. **Billing endpoint omitted.** `/v1/dashboard/billing/*` and
   `/organization/billing/*` are not accessible with standard API keys (they
   require session keys from the OpenAI dashboard). 9 capabilities ship.
9. **File uploads use base64.** The proto contract is JSON-shaped; binary file
   bytes round-trip through base64. Adapter decodes and forwards via
   `multipart/form-data` to OpenAI.

## Shared property builder

```python
def _model_prop(description: str):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "openai.list_models",
        "x-enum-value-path": "$.models[*].id",
        "x-enum-label-path": "$.models[*].id",
    }
```

## Per-capability target schemas

### `openai.list_models`

```python
{"type": "object", "properties": {}}
```

---

### `openai.chat_completion`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Chat model id"),
        "messages": {"type": "array", "items": {"type": "object"}},
        "temperature": {"type": "number", "minimum": 0, "maximum": 2},
        "max_tokens": {"type": "integer", "minimum": 1},
        "top_p": {"type": "number", "minimum": 0, "maximum": 1},
        "tools": {"type": "array", "items": {"type": "object"}},
        "tool_choice": {},
        "response_format": {"type": "object"},
    },
    "required": ["model", "messages"],
}
```

Cost levers: `model`, `max_tokens`. Read-surface unconstrained: `messages.content`.

---

### `openai.create_embedding`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Embedding model id"),
        "input": {},
        "encoding_format": {"type": "string", "enum": ["float", "base64"]},
        "dimensions": {"type": "integer", "minimum": 1},
    },
    "required": ["model", "input"],
}
```

---

### `openai.create_image`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Image model id"),
        "prompt": {"type": "string"},
        "n": {"type": "integer", "minimum": 1, "maximum": 10, "default": 1},
        "size": {"type": "string"},
        "quality": {"type": "string", "enum": ["standard", "hd"]},
        "style": {"type": "string", "enum": ["vivid", "natural"]},
        "response_format": {"type": "string", "enum": ["url", "b64_json"]},
    },
    "required": ["prompt"],
}
```

Default deny at the scope-options layer.

---

### `openai.create_speech`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("TTS model id"),
        "input": {"type": "string"},
        "voice": {"type": "string"},
        "response_format": {
            "type": "string",
            "enum": ["mp3", "opus", "aac", "flac", "wav", "pcm"],
        },
        "speed": {"type": "number", "minimum": 0.25, "maximum": 4.0},
    },
    "required": ["model", "input", "voice"],
}
```

Default deny at the scope-options layer.

---

### `openai.create_transcription`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Transcription model id"),
        "file_base64": {"type": "string"},
        "filename": {"type": "string", "default": "audio.mp3"},
        "language": {"type": "string"},
        "prompt": {"type": "string"},
        "response_format": {
            "type": "string",
            "enum": ["json", "text", "srt", "verbose_json", "vtt"],
        },
        "temperature": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["model", "file_base64"],
}
```

---

### `openai.moderation`

```python
{
    "type": "object",
    "properties": {
        "input": {},
        "model": {"type": "string"},
    },
    "required": ["input"],
}
```

Free endpoint — no cost lever.

---

### `openai.list_files`

```python
{
    "type": "object",
    "properties": {
        "purpose": {"type": "string"},
    },
}
```

---

### `openai.upload_file`

```python
{
    "type": "object",
    "properties": {
        "purpose": {
            "type": "string",
            "enum": [
                "fine-tune",
                "assistants",
                "batch",
                "vision",
                "user_data",
                "evals",
            ],
        },
        "filename": {"type": "string"},
        "file_base64": {"type": "string"},
    },
    "required": ["purpose", "file_base64", "filename"],
}
```

## Omitted: `openai.get_usage_or_billing`

The dashboard billing endpoints (`/v1/dashboard/billing/subscription`,
`/v1/dashboard/billing/usage`, `/organization/billing/*`) require a session
key from the OpenAI web dashboard. Standard API keys (`sk-...`/`sk-proj-...`)
return 401 against these paths. There is no public, API-key-accessible usage
endpoint at time of writing — ship 9 capabilities; reconsider if/when OpenAI
exposes one.

## Extended coverage

The schemas below follow the shared builders in `capabilities.py`
(`_id_prop`, `_limit_prop`, `_after_prop`, `_before_prop`, `_ORDER_PROP`,
`_METADATA_PROP`, `_INCLUDE_PROP`). `capabilities.py` is the source of truth;
this section records the design decisions.

| Area | Capabilities | Notes |
|---|---|---|
| Responses | `create_response`, `get_response`, `delete_response`, `cancel_response`, `list_response_input_items`, `count_input_tokens`, `compact_response` | `stream` pinned to `false`. Requires `model` or a stored `prompt`. |
| Conversations | `create_conversation`, `get_conversation`, `update_conversation`, `delete_conversation`, `create_conversation_items`, `list_conversation_items`, `get_conversation_item`, `delete_conversation_item` | `include` is sent as `include[]` query params. |
| Chat (stored) | `list_chat_completions`, `get_chat_completion`, `update_chat_completion`, `delete_chat_completion`, `list_chat_completion_messages` | `completion_id` resolver-binds to `list_chat_completions`. `metadata` filter becomes `metadata[key]` query params. |
| Legacy completions | `create_completion` | `stream` pinned to `false`. |
| Models | `get_model`, `delete_model` | `delete_model` only works on fine-tuned models the org owns. |
| Files | `download_file_content`, `create_upload`, `add_upload_part`, `complete_upload`, `cancel_upload` | Binary content round-trips as base64. `upload_file` gained optional `expires_after`. |
| Images | `edit_image` | JSON body form: `images` are `{image_url}` or `{file_id}` refs. |
| Vector stores | 16 capabilities: store CRUD, `search_vector_store`, file attach/list/get/update/delete/content, file batches | `vector_store_id` resolver-binds to `list_vector_stores`. |
| Fine-tuning | `create_fine_tuning_job`, `list_fine_tuning_jobs`, `get_fine_tuning_job`, `cancel_/pause_/resume_fine_tuning_job`, `list_fine_tuning_events`, `list_fine_tuning_checkpoints`, `run_grader`, `validate_grader` | `fine_tuning_job_id` resolver-binds to `list_fine_tuning_jobs`; `training_file` to `list_files`. |
| Evals | 12 capabilities: eval CRUD, runs create/list/get/cancel/delete, output items list/get | `eval_id` resolver-binds to `list_evals`. |
| Containers | `list_containers`, `create_container`, `get_container`, `delete_container`, `list_container_files`, `create_container_file`, `get_container_file`, `delete_container_file`, `download_container_file_content` | `create_container_file` takes `file_id` or `file_base64` + `filename`. |
| Skills | 11 capabilities: skill CRUD, versions create/list/get/delete, zip content downloads | Upload is `zip_base64` or `files: [{path, content_base64}]`. `skill_id` resolver-binds to `list_skills`. |
| ChatKit | `list_chatkit_threads`, `get_chatkit_thread`, `delete_chatkit_thread`, `list_chatkit_thread_items`, `cancel_chatkit_session` | Sends `OpenAI-Beta: chatkit_beta=v1`. `client_secret` is dropped. Session creation is excluded. |
| Webhooks | webhook endpoint CRUD, `rotate_webhook_endpoint_secret`, `test_webhook_endpoint`, `list_webhook_event_types` | `signing_secret` is dropped from create and rotate results. Event types are an enum. |
| Custom voices | voice consent CRUD, `create_voice`, `delete_voice` | Consent recordings and audio samples are base64 multipart uploads. |
| Decisions | `create_decision` | `model` resolver-binds to `list_models`. |
| Provenance and safety | `check_content_provenance`, `get_safety_case`, `get_safety_alert` | Need the default-off `openai:content` scope. Provenance checks upload the media to OpenAI. |
| Vaults | vault CRUD, vault credential CRUD | Sends `OpenAI-Beta: agents=v1`. Secret values are write-only; any echoed secret under `auth` is dropped. |
| Agents | 26 capabilities: agents, sessions, session events, items, traces, turns, artifacts, subagents | Sends `OpenAI-Beta: agents=v1`. MCP tool secrets stripped. `stream` pinned to `false`. Events carry an `Idempotency-Key`. |
| Agent environments | environments list/create/get, environment files list/write, templates CRUD | `create_agent_environment` carries an `Idempotency-Key`. |
| Agent automations | automation CRUD, pause, resume, invoke, invocations list/get | `create_agent_automation` validates `expression`/`timezone` for `periodic` and `run_at` for `once`. MCP tool secrets stripped from `target.agent`. |

All ids used in URL paths are checked against `^[A-Za-z0-9][A-Za-z0-9_.:-]*$`
and may not contain `..`, so parameters can never add path segments or a query.
