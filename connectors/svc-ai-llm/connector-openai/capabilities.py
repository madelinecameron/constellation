"""OpenAI connector capability declarations.

OpenAI authenticates with a static API key (`Authorization: Bearer sk-...`).
There are no OAuth scopes — the API key holder has access to every endpoint
their billing plan enables. Cost containment lives entirely at the
permissioning layer; see `docs/agent-permissioning/openai.md`.
"""


def _model_prop(description: str):
    """Model selector.

    Resolver-bound to `openai.list_models` so the operator sees a per-account
    list. Operators MUST narrow the enum to an approved subset (e.g. only
    `gpt-4o-mini` for cost control) at the permissioning layer — the runtime
    enum returned by `list_models` includes every model the key can access.
    """
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "openai.list_models",
        "x-enum-value-path": "$.models[*].id",
        "x-enum-label-path": "$.models[*].id",
    }


def _id_prop(description: str, enum_from: str = "", value_path: str = "", label=""):
    prop = {"type": "string", "description": description}
    if enum_from:
        prop["x-enum-from"] = enum_from
        prop["x-enum-value-path"] = value_path
        prop["x-enum-label-path"] = label or value_path
    return prop


def _limit_prop(maximum: int = 100):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "description": f"Page size (1-{maximum}).",
    }


def _after_prop(noun: str):
    return {
        "type": "string",
        "description": f"Cursor: last {noun} id from the previous page.",
    }


_ORDER_PROP = {
    "type": "string",
    "enum": ["asc", "desc"],
    "description": "Sort order by created_at.",
}

_METADATA_PROP = {
    "type": "object",
    "description": "Up to 16 string key/value pairs to attach to the object.",
}

_INCLUDE_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Extra output fields to include (e.g. message.output_text.logprobs).",
}


def _response_id_prop():
    return _id_prop("Response id (resp_...) returned by openai.create_response.")


def _chat_completion_id_prop():
    return _id_prop(
        "Stored chat completion id from openai.list_chat_completions.",
        "openai.list_chat_completions",
        "$.chat_completions[*].id",
    )


def _upload_id_prop():
    return _id_prop("Upload id (upload_...) returned by openai.create_upload.")


def _conversation_id_prop():
    return _id_prop("Conversation id (conv_...) from openai.create_conversation.")


_RESPONSE_INPUT_PROPS = {
    "model": _model_prop("Model id from openai.list_models (e.g. gpt-4.1)."),
    "input": {
        "description": "Text string or array of input items (messages, images, files).",
    },
    "instructions": {
        "type": "string",
        "description": "System or developer instructions inserted ahead of the input.",
    },
    "previous_response_id": _id_prop(
        "Prior response id to continue a multi-turn exchange."
    ),
    "conversation": {
        "description": "Conversation id or {id} object to read from and append to.",
    },
    "tools": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Tool definitions (function, web_search, file_search, mcp, ...).",
    },
    "tool_choice": {
        "description": "Tool selection: 'auto', 'none', 'required', or an object.",
    },
    "parallel_tool_calls": {
        "type": "boolean",
        "description": "Allow the model to call several tools in parallel.",
    },
    "text": {
        "type": "object",
        "description": "Text output config, e.g. {format: {type: 'json_schema', ...}}.",
    },
    "reasoning": {
        "type": "object",
        "description": "Reasoning config for reasoning models, e.g. {effort: 'low'}.",
    },
    "truncation": {
        "type": "string",
        "enum": ["auto", "disabled"],
        "description": "How to handle input that exceeds the context window.",
    },
}


def _before_prop(noun: str):
    return {
        "type": "string",
        "description": f"Cursor: first {noun} id of the next page, to page backwards.",
    }


def _vector_store_id_prop():
    return _id_prop(
        "Vector store id from openai.list_vector_stores.",
        "openai.list_vector_stores",
        "$.vector_stores[*].id",
        "$.vector_stores[*].name",
    )


def _vs_file_id_prop():
    return _id_prop("File id from openai.list_vector_store_files.")


def _vs_batch_id_prop():
    return _id_prop(
        "File batch id (vsfb_...) from openai.create_vector_store_file_batch."
    )


_VS_EXPIRES_PROP = {
    "type": "object",
    "description": "Expiry policy {anchor: 'last_active_at', days}.",
}

_CHUNKING_PROP = {
    "type": "object",
    "description": "Chunking config: {type: 'auto'} or {type: 'static', static: {...}}.",
}

_VS_ATTRIBUTES_PROP = {
    "type": "object",
    "description": "Up to 16 filterable key/value attributes (string, number, or bool).",
}

_VS_FILE_FILTER_PROP = {
    "type": "string",
    "enum": ["in_progress", "completed", "failed", "cancelled"],
    "description": "Only return files with this indexing status.",
}


def _ft_job_id_prop():
    return _id_prop(
        "Fine-tuning job id (ftjob-...) from openai.list_fine_tuning_jobs.",
        "openai.list_fine_tuning_jobs",
        "$.jobs[*].id",
    )


_GRADER_PROP = {
    "type": "object",
    "description": "Grader config, e.g. {type: 'string_check', name, input, reference, ...}.",
}


def _eval_id_prop():
    return _id_prop(
        "Eval id from openai.list_evals.",
        "openai.list_evals",
        "$.evals[*].id",
        "$.evals[*].name",
    )


def _eval_run_id_prop():
    return _id_prop("Eval run id from openai.list_eval_runs.")


def _container_id_prop():
    return _id_prop(
        "Container id (cntr_...) from openai.list_containers.",
        "openai.list_containers",
        "$.containers[*].id",
        "$.containers[*].name",
    )


def _container_file_id_prop():
    return _id_prop("Container file id (cfile_...) from openai.list_container_files.")


def _skill_id_prop():
    return _id_prop(
        "Skill id from openai.list_skills.",
        "openai.list_skills",
        "$.skills[*].id",
        "$.skills[*].name",
    )


def _skill_version_prop():
    return {
        "type": "string",
        "description": "Skill version number from openai.list_skill_versions.",
    }


_SKILL_UPLOAD_PROPS = {
    "zip_base64": {
        "type": "string",
        "description": "Base64-encoded zip of the skill folder. Use this or files.",
    },
    "filename": {
        "type": "string",
        "description": "Filename for zip_base64 uploads (default skill.zip).",
    },
    "files": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Skill files as [{path, content_base64}], used when zip_base64 is not set.",
    },
}


def _chatkit_thread_id_prop():
    return _id_prop(
        "ChatKit thread id (cthr_...) from openai.list_chatkit_threads.",
        "openai.list_chatkit_threads",
        "$.threads[*].id",
        "$.threads[*].title",
    )


_WEBHOOK_EVENT_TYPES = [
    "batch.completed",
    "batch.failed",
    "batch.expired",
    "batch.cancelled",
    "response.completed",
    "response.failed",
    "response.cancelled",
    "response.incomplete",
    "eval.run.succeeded",
    "eval.run.failed",
    "eval.run.canceled",
    "fine_tuning.job.succeeded",
    "fine_tuning.job.failed",
    "fine_tuning.job.cancelled",
    "realtime.call.incoming",
    "video.completed",
    "video.failed",
    "agent.environment.ready",
    "agent.environment.failed",
    "agent.environment.suspended",
    "agent.environment.expired",
    "agent.session.created",
    "agent.session.action_required",
    "agent.session.in_progress",
    "agent.session.idle",
    "agent.session.failed",
    "safety.alert.created",
]


def _webhook_endpoint_id_prop():
    return _id_prop(
        "Webhook endpoint id from openai.list_webhook_endpoints.",
        "openai.list_webhook_endpoints",
        "$.webhook_endpoints[*].id",
        "$.webhook_endpoints[*].name",
    )


def _webhook_event_types_prop(description: str):
    return {
        "type": "array",
        "items": {"type": "string", "enum": _WEBHOOK_EVENT_TYPES},
        "description": description,
    }


def _voice_consent_id_prop():
    return _id_prop(
        "Voice consent id (cons_...) from openai.list_voice_consents.",
        "openai.list_voice_consents",
        "$.voice_consents[*].id",
        "$.voice_consents[*].name",
    )


def _vault_id_prop():
    return _id_prop(
        "Vault id from openai.list_vaults.",
        "openai.list_vaults",
        "$.vaults[*].id",
        "$.vaults[*].name",
    )


def _vault_credential_id_prop():
    return _id_prop("Vault credential id from openai.list_vault_credentials.")


_VAULT_STATUS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Only return resources with these statuses (e.g. active, archived).",
}

_METADATA_FILTER_PROP = {
    "type": "object",
    "description": "Exact-match metadata filters as {key: value}.",
}


def _agent_id_prop():
    return _id_prop(
        "Agent id from openai.list_agents.",
        "openai.list_agents",
        "$.agents[*].id",
        "$.agents[*].name",
    )


def _agent_session_id_prop():
    return _id_prop(
        "Agent session id from openai.list_agent_sessions.",
        "openai.list_agent_sessions",
        "$.sessions[*].id",
    )


def _agent_turn_id_prop():
    return _id_prop("Turn id from openai.list_agent_session_turns.")


def _subagent_id_prop():
    return _id_prop("Subagent id from openai.list_agent_session_subagents.")


def _artifact_id_prop():
    return _id_prop("Session artifact id from openai.list_agent_session_artifacts.")


def _agent_environment_id_prop():
    return _id_prop(
        "Environment id from openai.list_agent_environments.",
        "openai.list_agent_environments",
        "$.environments[*].id",
    )


def _environment_template_id_prop():
    return _id_prop(
        "Environment template id from openai.list_agent_environment_templates.",
        "openai.list_agent_environment_templates",
        "$.templates[*].id",
        "$.templates[*].name",
    )


def _automation_id_prop():
    return _id_prop(
        "Automation id from openai.list_agent_automations.",
        "openai.list_agent_automations",
        "$.automations[*].id",
        "$.automations[*].name",
    )


_IDEMPOTENCY_PROP = {
    "type": "string",
    "description": "Key that dedupes retries for 24 hours. Generated when omitted.",
}

_AGENT_CONFIG_PROPS = {
    "name": {"type": "string", "description": "Display name for the agent."},
    "instructions": {
        "type": "string",
        "description": "Instructions appended to the agent's base instructions.",
    },
    "tools": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Tool definitions (function, mcp, web_search, ...). Replaces the list.",
    },
    "reasoning": {
        "type": "object",
        "description": "Reasoning config, e.g. {effort: 'medium'}.",
    },
    "text": {
        "type": "object",
        "description": "Text output config, e.g. {verbosity: 'low'}.",
    },
    "service_tier": {
        "type": "string",
        "description": "Service tier: auto, default, flex, priority, fast, or ultrafast.",
    },
    "multi_agent": {
        "type": "object",
        "description": "Subagent config. Subagent tools are off by default.",
    },
    "compaction": {
        "type": "object",
        "description": "Context compaction settings. Background compaction is on by default.",
    },
    "metadata": _METADATA_PROP,
}

_TEMPLATE_PROPS = {
    "name": {"type": "string", "description": "Display name for the template."},
    "packages": {
        "type": "object",
        "description": "Packages to install, e.g. {pip: [...], npm: [...]}.",
    },
    "setup_commands": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Ordered setup commands. Kept confidential and never returned.",
    },
    "network": {
        "type": "object",
        "description": "Network access policy applied after setup completes.",
    },
    "desktop": {"type": "object", "description": "Desktop provisioning config."},
    "env": {
        "type": "object",
        "description": "Environment variables for the agent. Kept confidential.",
    },
    "capability_directories": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Directories that expose capabilities to the agent.",
    },
    "skills": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Skills by id from openai.list_skills, or inline zip archives.",
    },
    "plugins": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Plugins provided as inline zip archives.",
    },
    "files": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Files placed in the workspace before the agent starts.",
    },
}

_AUTOMATION_TARGET_PROP = {
    "type": "object",
    "description": "{type: 'new_session', ...} or {type: 'existing_session', session_id, ...}.",
}


CAPABILITIES = [
    {
        "capability_id": "openai.list_models",
        "provider": "openai",
        "description": "List the models the API key can access",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["openai:read"],
        "scope_options": [
            {
                "scope": "openai:read",
                "label": "Read metadata: models, files, batches, jobs, stores (no stored content)",
                "capabilities": [
                    "openai.list_skills",
                    "openai.get_skill",
                    "openai.list_skill_versions",
                    "openai.get_skill_version",
                    "openai.list_webhook_endpoints",
                    "openai.get_webhook_endpoint",
                    "openai.list_webhook_event_types",
                    "openai.list_voice_consents",
                    "openai.get_voice_consent",
                    "openai.list_containers",
                    "openai.get_container",
                    "openai.list_container_files",
                    "openai.get_container_file",
                    "openai.list_evals",
                    "openai.get_eval",
                    "openai.list_eval_runs",
                    "openai.get_eval_run",
                    "openai.list_fine_tuning_jobs",
                    "openai.get_fine_tuning_job",
                    "openai.list_fine_tuning_events",
                    "openai.list_fine_tuning_checkpoints",
                    "openai.validate_grader",
                    "openai.list_vector_stores",
                    "openai.get_vector_store",
                    "openai.list_vector_store_files",
                    "openai.get_vector_store_file",
                    "openai.get_vector_store_file_batch",
                    "openai.list_vector_store_file_batch_files",
                    "openai.get_model",
                    "openai.list_models",
                    "openai.list_files",
                    "openai.moderation",
                    "openai.get_file",
                    "openai.get_batch",
                    "openai.list_batches",
                    "openai.count_input_tokens",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.chat_completion",
        "provider": "openai",
        "description": (
            "Generate a chat completion (non-streaming). Supports tool calling "
            "and structured outputs via response_format."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Chat model id (e.g. gpt-4o, gpt-4o-mini)"),
                "messages": {
                    "type": "array",
                    "description": (
                        "Chat messages as [{role, content, ...}]. `content` is "
                        "free text or a multimodal array."
                    ),
                    "items": {"type": "object"},
                },
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "description": "Sampling temperature (0-2).",
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum tokens to generate. Primary cost lever.",
                },
                "top_p": {"type": "number", "minimum": 0, "maximum": 1},
                "tools": {
                    "type": "array",
                    "description": (
                        "Tool definitions for function calling, e.g. "
                        "[{type: 'function', function: {...}}]."
                    ),
                    "items": {"type": "object"},
                },
                "tool_choice": {
                    "description": (
                        "Tool selection: 'auto', 'none', 'required', or an "
                        "object naming one tool."
                    ),
                },
                "response_format": {
                    "type": "object",
                    "description": (
                        "Structured output spec (e.g. {type: 'json_object'} or "
                        "{type: 'json_schema', json_schema: ...})."
                    ),
                },
                "max_completion_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Cap on generated tokens incl. reasoning. Use for o-series models.",
                },
                "reasoning_effort": {
                    "type": "string",
                    "enum": [
                        "none",
                        "minimal",
                        "low",
                        "medium",
                        "high",
                        "xhigh",
                        "max",
                    ],
                    "description": "Reasoning effort for reasoning models.",
                },
                "verbosity": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "How verbose the answer should be.",
                },
                "n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 128,
                    "description": "Choices to generate. Linear cost multiplier.",
                },
                "stop": {"description": "Up to 4 stop sequences (string or array)."},
                "seed": {
                    "type": "integer",
                    "description": "Seed for best-effort deterministic sampling.",
                },
                "presence_penalty": {
                    "type": "number",
                    "minimum": -2,
                    "maximum": 2,
                    "description": "Penalty for tokens already present (-2 to 2).",
                },
                "frequency_penalty": {
                    "type": "number",
                    "minimum": -2,
                    "maximum": 2,
                    "description": "Penalty scaled by token frequency (-2 to 2).",
                },
                "logprobs": {
                    "type": "boolean",
                    "description": "Return log probabilities of output tokens.",
                },
                "top_logprobs": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 20,
                    "description": "Most likely tokens to return per position (needs logprobs).",
                },
                "logit_bias": {
                    "type": "object",
                    "description": "Map of token id to bias (-100 to 100).",
                },
                "parallel_tool_calls": {
                    "type": "boolean",
                    "description": "Allow the model to call several tools in parallel.",
                },
                "store": {
                    "type": "boolean",
                    "description": "Store the completion for openai.list_chat_completions.",
                },
                "metadata": _METADATA_PROP,
                "service_tier": {
                    "type": "string",
                    "enum": ["auto", "default", "flex", "scale", "priority", "fast"],
                    "description": "Processing tier. Affects price and latency.",
                },
                "safety_identifier": {
                    "type": "string",
                    "description": "Stable hashed id for your end user, used for abuse checks.",
                },
                "prompt_cache_key": {
                    "type": "string",
                    "description": "Key that groups similar requests for prompt caching.",
                },
                "prompt_cache_retention": {
                    "type": "string",
                    "enum": ["in_memory", "24h"],
                    "description": "How long cached prompt prefixes are kept.",
                },
                "modalities": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["text", "audio"]},
                    "description": "Output modalities, e.g. ['text', 'audio'].",
                },
                "audio": {
                    "type": "object",
                    "description": "Audio output config {voice, format}. Needed for audio output.",
                },
                "prediction": {
                    "type": "object",
                    "description": "Predicted output content to speed up regeneration.",
                },
                "web_search_options": {
                    "type": "object",
                    "description": "Web search config for search-enabled chat models.",
                },
            },
            "required": ["model", "messages"],
        },
        "required_scopes": ["openai:chat"],
        "scope_options": [
            {
                "scope": "openai:chat",
                "label": "Generate text via chat completions (token costs apply)",
                "capabilities": [
                    "openai.create_completion",
                    "openai.chat_completion",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.create_embedding",
        "provider": "openai",
        "description": "Generate an embedding vector for one or more inputs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Embedding model id (e.g. text-embedding-3-small)"
                ),
                "input": {
                    "description": "String or array of strings to embed.",
                },
                "encoding_format": {
                    "type": "string",
                    "enum": ["float", "base64"],
                    "default": "float",
                },
                "dimensions": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Optional output dimension truncation.",
                },
            },
            "required": ["model", "input"],
        },
        "required_scopes": ["openai:embeddings"],
        "scope_options": [
            {
                "scope": "openai:embeddings",
                "label": "Generate embedding vectors (token costs apply)",
                "capabilities": ["openai.create_embedding"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.create_image",
        "provider": "openai",
        "description": (
            "Generate an image from a text prompt (DALL-E). High per-call cost."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Image model id (e.g. dall-e-3, gpt-image-1)"),
                "prompt": {
                    "type": "string",
                    "description": "Image prompt.",
                },
                "n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 1,
                    "description": "Number of images. Linear cost multiplier.",
                },
                "size": {
                    "type": "string",
                    "description": "Image dimensions (e.g. 1024x1024, 1792x1024).",
                },
                "quality": {"type": "string", "enum": ["standard", "hd"]},
                "style": {"type": "string", "enum": ["vivid", "natural"]},
                "response_format": {
                    "type": "string",
                    "enum": ["url", "b64_json"],
                    "default": "url",
                },
            },
            "required": ["prompt"],
        },
        "required_scopes": ["openai:images"],
        "scope_options": [
            {
                "scope": "openai:images",
                "label": "Generate images (high per-call cost; deny by default)",
                "capabilities": ["openai.edit_image", "openai.create_image"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.create_speech",
        "provider": "openai",
        "description": (
            "Synthesize speech from text (TTS). Returns base64-encoded audio. "
            "Per-character cost."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("TTS model id (e.g. tts-1, tts-1-hd)"),
                "input": {
                    "type": "string",
                    "description": "Text to synthesize.",
                },
                "voice": {
                    "type": "string",
                    "description": "Voice id (e.g. alloy, echo, fable, onyx, nova, shimmer).",
                },
                "response_format": {
                    "type": "string",
                    "enum": ["mp3", "opus", "aac", "flac", "wav", "pcm"],
                    "default": "mp3",
                },
                "speed": {"type": "number", "minimum": 0.25, "maximum": 4.0},
            },
            "required": ["model", "input", "voice"],
        },
        "required_scopes": ["openai:speech"],
        "scope_options": [
            {
                "scope": "openai:speech",
                "label": "Synthesize speech (per-character cost; deny by default)",
                "capabilities": ["openai.create_speech"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.create_transcription",
        "provider": "openai",
        "description": (
            "Transcribe audio to text (Whisper). Accepts base64-encoded audio "
            "uploaded via multipart."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Transcription model id (e.g. whisper-1)"),
                "file_base64": {
                    "type": "string",
                    "description": "Base64-encoded audio file bytes.",
                },
                "filename": {
                    "type": "string",
                    "default": "audio.mp3",
                    "description": "Filename hint for upstream (drives codec sniffing).",
                },
                "language": {
                    "type": "string",
                    "description": "Optional ISO-639-1 language hint.",
                },
                "prompt": {"type": "string"},
                "response_format": {
                    "type": "string",
                    "enum": ["json", "text", "srt", "verbose_json", "vtt"],
                    "default": "json",
                },
                "temperature": {"type": "number", "minimum": 0, "maximum": 1},
            },
            "required": ["model", "file_base64"],
        },
        "required_scopes": ["openai:transcription"],
        "scope_options": [
            {
                "scope": "openai:transcription",
                "label": "Transcribe audio (per-minute cost applies)",
                "capabilities": ["openai.create_transcription"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.moderation",
        "provider": "openai",
        "description": "Classify content against OpenAI's moderation taxonomy (free endpoint)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "input": {
                    "description": "String or array of strings to classify.",
                },
                "model": {
                    "type": "string",
                    "description": "Moderation model id (e.g. omni-moderation-latest).",
                },
            },
            "required": ["input"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.list_files",
        "provider": "openai",
        "description": "List files uploaded to the org (used for fine-tuning, batch, assistants)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "purpose": {
                    "type": "string",
                    "description": (
                        "Filter by purpose (fine-tune, assistants, batch, vision, etc.)."
                    ),
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                    "description": "Page size (1-10000). Bounds caller-side iteration.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor: file id to paginate after.",
                },
                "order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort order by created_at.",
                },
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.upload_file",
        "provider": "openai",
        "description": (
            "Upload a file to the org (for fine-tuning, batch, or assistants). "
            "Storage cost applies."
        ),
        "parameter_schema": {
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
                    "description": "Intended use of the file.",
                },
                "filename": {
                    "type": "string",
                    "description": "Filename. Free text.",
                },
                "file_base64": {
                    "type": "string",
                    "description": "Base64-encoded file bytes.",
                },
                "expires_after": {
                    "type": "object",
                    "description": "Expiry policy {anchor: 'created_at', seconds}.",
                },
            },
            "required": ["purpose", "file_base64", "filename"],
        },
        "required_scopes": ["openai:files"],
        "scope_options": [
            {
                "scope": "openai:files",
                "label": "Upload and manage files (storage cost applies)",
                "capabilities": [
                    "openai.create_upload",
                    "openai.add_upload_part",
                    "openai.complete_upload",
                    "openai.cancel_upload",
                    "openai.upload_file",
                    "openai.delete_file",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_file",
        "provider": "openai",
        "description": "Get metadata for a single uploaded file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": "File id (e.g. file-abc123).",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
            },
            "required": ["file_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.delete_file",
        "provider": "openai",
        "description": ("Delete a stored file."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": "File id (e.g. file-abc123).",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
            },
            "required": ["file_id"],
        },
        "required_scopes": ["openai:files"],
    },
    {
        "capability_id": "openai.create_batch",
        "provider": "openai",
        "description": (
            "Submit a batch job for async processing (24h SLA, 50% discount). "
            "input_file_id must reference an uploaded JSONL file with purpose=batch."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "input_file_id": {
                    "type": "string",
                    "description": "Uploaded file id (purpose=batch).",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "endpoint": {
                    "type": "string",
                    "enum": [
                        "/v1/chat/completions",
                        "/v1/embeddings",
                        "/v1/completions",
                        "/v1/responses",
                    ],
                    "description": "Endpoint that each line in the input file targets.",
                },
                "completion_window": {
                    "type": "string",
                    "enum": ["24h"],
                    "default": "24h",
                    "description": "How long the batch may take to complete.",
                },
                "metadata": {
                    "type": "object",
                    "description": "Free-form key/value metadata.",
                },
            },
            "required": ["input_file_id", "endpoint"],
        },
        "required_scopes": ["openai:batch"],
        "scope_options": [
            {
                "scope": "openai:batch",
                "label": (
                    "Submit and cancel batch jobs (async 24h SLA, 50% discount; "
                    "deny by default)"
                ),
                "capabilities": ["openai.create_batch", "openai.cancel_batch"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_batch",
        "provider": "openai",
        "description": "Get status and output_file_id for a batch job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "batch_id": {
                    "type": "string",
                    "description": "Batch id (e.g. batch_abc123).",
                },
            },
            "required": ["batch_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.list_batches",
        "provider": "openai",
        "description": "List historical batches (cursor-paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Page size (1-100).",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor: batch id to paginate after.",
                },
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.cancel_batch",
        "provider": "openai",
        "description": ("Cancel an in-flight batch."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "batch_id": {
                    "type": "string",
                    "description": "Batch id to cancel.",
                },
            },
            "required": ["batch_id"],
        },
        "required_scopes": ["openai:batch"],
    },
    {
        "capability_id": "openai.create_response",
        "provider": "openai",
        "description": (
            "Generate a model response via the Responses API (non-streaming). "
            "Supports tools and state."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_RESPONSE_INPUT_PROPS,
                "prompt": {
                    "type": "object",
                    "description": "Stored prompt template reference {id, version, variables}.",
                },
                "max_output_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Upper bound on generated tokens. Primary cost lever.",
                },
                "max_tool_calls": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum built-in tool calls in this response.",
                },
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "description": "Sampling temperature (0-2).",
                },
                "top_p": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Nucleus sampling probability mass (0-1).",
                },
                "top_logprobs": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 20,
                    "description": "Number of most likely tokens to return per position.",
                },
                "include": _INCLUDE_PROP,
                "store": {
                    "type": "boolean",
                    "description": "Store the response so it can be retrieved later.",
                },
                "metadata": _METADATA_PROP,
                "background": {
                    "type": "boolean",
                    "description": "Run asynchronously; poll openai.get_response for status.",
                },
                "service_tier": {
                    "type": "string",
                    "enum": [
                        "auto",
                        "default",
                        "flex",
                        "scale",
                        "priority",
                        "fast",
                        "ultrafast",
                    ],
                    "description": "Processing tier. Affects price and latency.",
                },
                "safety_identifier": {
                    "type": "string",
                    "description": "Stable hashed id for your end user, used for abuse checks.",
                },
                "prompt_cache_key": {
                    "type": "string",
                    "description": "Key that groups similar requests for prompt caching.",
                },
                "prompt_cache_retention": {
                    "type": "string",
                    "enum": ["in_memory", "24h"],
                    "description": "How long cached prompt prefixes are kept.",
                },
            },
        },
        "required_scopes": ["openai:responses"],
        "scope_options": [
            {
                "scope": "openai:responses",
                "label": "Generate and manage Responses API outputs (token costs apply)",
                "capabilities": [
                    "openai.create_response",
                    "openai.delete_response",
                    "openai.cancel_response",
                    "openai.compact_response",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.get_response",
        "provider": "openai",
        "description": "Get a stored model response by id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "response_id": _response_id_prop(),
                "include": _INCLUDE_PROP,
            },
            "required": ["response_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.delete_response",
        "provider": "openai",
        "description": "Delete a stored model response",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"response_id": _response_id_prop()},
            "required": ["response_id"],
        },
        "required_scopes": ["openai:responses"],
    },
    {
        "capability_id": "openai.cancel_response",
        "provider": "openai",
        "description": "Cancel a background response that is still in progress",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"response_id": _response_id_prop()},
            "required": ["response_id"],
        },
        "required_scopes": ["openai:responses"],
    },
    {
        "capability_id": "openai.list_response_input_items",
        "provider": "openai",
        "description": "List the input items that produced a stored response",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "response_id": _response_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
                "include": _INCLUDE_PROP,
            },
            "required": ["response_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.count_input_tokens",
        "provider": "openai",
        "description": "Count the input tokens a Responses API request would use (no generation)",
        "parameter_schema": {
            "type": "object",
            "properties": dict(_RESPONSE_INPUT_PROPS),
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.compact_response",
        "provider": "openai",
        "description": (
            "Compact a long conversation into a shorter context for later turns. "
            "Token costs apply."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Model id from openai.list_models."),
                "input": _RESPONSE_INPUT_PROPS["input"],
                "previous_response_id": _RESPONSE_INPUT_PROPS["previous_response_id"],
                "instructions": _RESPONSE_INPUT_PROPS["instructions"],
                "prompt_cache_key": {
                    "type": "string",
                    "description": "Key that groups similar requests for prompt caching.",
                },
                "prompt_cache_retention": {
                    "type": "string",
                    "enum": ["in_memory", "24h"],
                    "description": "How long cached prompt prefixes are kept.",
                },
                "service_tier": {
                    "type": "string",
                    "enum": ["auto", "default", "fast", "flex", "priority"],
                    "description": "Processing tier. Affects price and latency.",
                },
            },
            "required": ["model"],
        },
        "required_scopes": ["openai:responses"],
    },
    {
        "capability_id": "openai.create_conversation",
        "provider": "openai",
        "description": "Create a conversation to hold state across Responses API calls",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Up to 20 initial items (messages) for the conversation.",
                },
                "metadata": _METADATA_PROP,
            },
        },
        "required_scopes": ["openai:conversations"],
        "scope_options": [
            {
                "scope": "openai:conversations",
                "label": "Create, edit, and delete stored conversations",
                "capabilities": [
                    "openai.create_conversation",
                    "openai.update_conversation",
                    "openai.delete_conversation",
                    "openai.create_conversation_items",
                    "openai.delete_conversation_item",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.get_conversation",
        "provider": "openai",
        "description": "Get a conversation's metadata by id",
        "parameter_schema": {
            "type": "object",
            "properties": {"conversation_id": _conversation_id_prop()},
            "required": ["conversation_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_conversation",
        "provider": "openai",
        "description": "Replace a conversation's metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _conversation_id_prop(),
                "metadata": _METADATA_PROP,
            },
            "required": ["conversation_id", "metadata"],
        },
        "required_scopes": ["openai:conversations"],
    },
    {
        "capability_id": "openai.delete_conversation",
        "provider": "openai",
        "description": "Delete a conversation (its items are kept)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"conversation_id": _conversation_id_prop()},
            "required": ["conversation_id"],
        },
        "required_scopes": ["openai:conversations"],
    },
    {
        "capability_id": "openai.create_conversation_items",
        "provider": "openai",
        "description": "Append up to 20 items to a conversation",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _conversation_id_prop(),
                "items": {
                    "type": "array",
                    "items": {"type": "object"},
                    "maxItems": 20,
                    "description": "Items to add, e.g. [{type: 'message', role, content}].",
                },
                "include": _INCLUDE_PROP,
            },
            "required": ["conversation_id", "items"],
        },
        "required_scopes": ["openai:conversations"],
    },
    {
        "capability_id": "openai.list_conversation_items",
        "provider": "openai",
        "description": "List the items in a conversation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _conversation_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
                "include": _INCLUDE_PROP,
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_conversation_item",
        "provider": "openai",
        "description": "Get a single item from a conversation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _conversation_id_prop(),
                "item_id": _id_prop("Item id from openai.list_conversation_items."),
                "include": _INCLUDE_PROP,
            },
            "required": ["conversation_id", "item_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.delete_conversation_item",
        "provider": "openai",
        "description": "Delete a single item from a conversation",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _conversation_id_prop(),
                "item_id": _id_prop("Item id from openai.list_conversation_items."),
            },
            "required": ["conversation_id", "item_id"],
        },
        "required_scopes": ["openai:conversations"],
    },
    {
        "capability_id": "openai.list_chat_completions",
        "provider": "openai",
        "description": "List chat completions stored with store=true",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Only return completions from this model id."),
                "metadata": {
                    "type": "object",
                    "description": "Only return completions whose metadata matches these pairs.",
                },
                "limit": _limit_prop(100),
                "after": _after_prop("chat completion"),
                "order": _ORDER_PROP,
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_chat_completion",
        "provider": "openai",
        "description": "Get a stored chat completion by id",
        "parameter_schema": {
            "type": "object",
            "properties": {"completion_id": _chat_completion_id_prop()},
            "required": ["completion_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_chat_completion",
        "provider": "openai",
        "description": "Replace the metadata on a stored chat completion",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "completion_id": _chat_completion_id_prop(),
                "metadata": _METADATA_PROP,
            },
            "required": ["completion_id", "metadata"],
        },
        "required_scopes": ["openai:stored_completions"],
        "scope_options": [
            {
                "scope": "openai:stored_completions",
                "label": "Edit and delete stored chat completions",
                "capabilities": [
                    "openai.update_chat_completion",
                    "openai.delete_chat_completion",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.delete_chat_completion",
        "provider": "openai",
        "description": "Delete a stored chat completion",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"completion_id": _chat_completion_id_prop()},
            "required": ["completion_id"],
        },
        "required_scopes": ["openai:stored_completions"],
    },
    {
        "capability_id": "openai.list_chat_completion_messages",
        "provider": "openai",
        "description": "List the messages of a stored chat completion",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "completion_id": _chat_completion_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("message"),
                "order": _ORDER_PROP,
            },
            "required": ["completion_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_completion",
        "provider": "openai",
        "description": "Generate a legacy text completion from a prompt (non-streaming)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Completions model id from openai.list_models (e.g. gpt-3.5-turbo-instruct)."
                ),
                "prompt": {
                    "description": "Prompt string or array of strings to complete.",
                },
                "suffix": {
                    "type": "string",
                    "description": "Text that follows the inserted completion.",
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum tokens to generate. Primary cost lever.",
                },
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 2,
                    "description": "Sampling temperature (0-2).",
                },
                "top_p": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Nucleus sampling probability mass (0-1).",
                },
                "n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 128,
                    "description": "Completions per prompt. Linear cost multiplier.",
                },
                "stop": {"description": "Up to 4 stop sequences (string or array)."},
                "presence_penalty": {
                    "type": "number",
                    "minimum": -2,
                    "maximum": 2,
                    "description": "Penalty for tokens already present (-2 to 2).",
                },
                "frequency_penalty": {
                    "type": "number",
                    "minimum": -2,
                    "maximum": 2,
                    "description": "Penalty scaled by token frequency (-2 to 2).",
                },
                "logprobs": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 5,
                    "description": "Return log probabilities for this many top tokens.",
                },
                "echo": {
                    "type": "boolean",
                    "description": "Echo the prompt back in the completion.",
                },
                "best_of": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Server-side candidates to pick from. Multiplies cost.",
                },
                "seed": {
                    "type": "integer",
                    "description": "Seed for best-effort deterministic sampling.",
                },
                "logit_bias": {
                    "type": "object",
                    "description": "Map of token id to bias (-100 to 100).",
                },
                "user": {
                    "type": "string",
                    "description": "Stable id for your end user, used for abuse checks.",
                },
            },
            "required": ["model", "prompt"],
        },
        "required_scopes": ["openai:chat"],
    },
    {
        "capability_id": "openai.get_model",
        "provider": "openai",
        "description": "Get details for one model (owner, created time)",
        "parameter_schema": {
            "type": "object",
            "properties": {"model": _model_prop("Model id from openai.list_models.")},
            "required": ["model"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.delete_model",
        "provider": "openai",
        "description": "Delete a fine-tuned model owned by your organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Fine-tuned model id (ft:...) from openai.list_models."
                )
            },
            "required": ["model"],
        },
        "required_scopes": ["openai:fine_tuning"],
        "scope_options": [
            {
                "scope": "openai:fine_tuning",
                "label": "Run and manage fine-tuning jobs and models (training costs apply)",
                "capabilities": [
                    "openai.create_fine_tuning_job",
                    "openai.cancel_fine_tuning_job",
                    "openai.pause_fine_tuning_job",
                    "openai.resume_fine_tuning_job",
                    "openai.run_grader",
                    "openai.delete_model",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.download_file_content",
        "provider": "openai",
        "description": "Download an uploaded file's bytes as base64 (e.g. batch output JSONL)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": "File id from openai.list_files or a batch output_file_id.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
            },
            "required": ["file_id"],
        },
        "required_scopes": ["openai:content"],
        "scope_options": [
            {
                "scope": "openai:content",
                "label": "Read stored content: file bytes, conversations, agent sessions, vaults",
                "capabilities": [
                    "openai.download_file_content",
                    "openai.get_vector_store_file_content",
                    "openai.search_vector_store",
                    "openai.download_container_file_content",
                    "openai.list_eval_run_output_items",
                    "openai.get_eval_run_output_item",
                    "openai.download_skill_content",
                    "openai.download_skill_version_content",
                    "openai.list_chat_completions",
                    "openai.get_chat_completion",
                    "openai.list_chat_completion_messages",
                    "openai.get_response",
                    "openai.list_response_input_items",
                    "openai.get_conversation",
                    "openai.list_conversation_items",
                    "openai.get_conversation_item",
                    "openai.list_chatkit_threads",
                    "openai.get_chatkit_thread",
                    "openai.list_chatkit_thread_items",
                    "openai.get_safety_case",
                    "openai.get_safety_alert",
                    "openai.check_content_provenance",
                    "openai.list_vaults",
                    "openai.get_vault",
                    "openai.list_vault_credentials",
                    "openai.get_vault_credential",
                    "openai.list_agents",
                    "openai.get_agent",
                    "openai.list_agent_sessions",
                    "openai.get_agent_session",
                    "openai.list_agent_session_items",
                    "openai.list_agent_session_traces",
                    "openai.list_agent_session_turns",
                    "openai.get_agent_session_turn",
                    "openai.list_agent_session_turn_items",
                    "openai.list_agent_session_artifacts",
                    "openai.get_agent_session_artifact",
                    "openai.download_agent_session_artifact_content",
                    "openai.list_agent_session_subagents",
                    "openai.get_agent_session_subagent",
                    "openai.list_agent_subagent_items",
                    "openai.list_agent_subagent_turns",
                    "openai.get_agent_subagent_turn",
                    "openai.list_agent_subagent_turn_items",
                    "openai.list_agent_environments",
                    "openai.get_agent_environment",
                    "openai.list_agent_environment_files",
                    "openai.list_agent_environment_templates",
                    "openai.get_agent_environment_template",
                    "openai.list_agent_automations",
                    "openai.get_agent_automation",
                    "openai.list_agent_automation_invocations",
                    "openai.get_agent_automation_invocation",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.create_upload",
        "provider": "openai",
        "description": (
            "Start a multipart upload for files over 512 MB; add parts, then complete it"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Name of the file being uploaded.",
                },
                "purpose": {
                    "type": "string",
                    "enum": [
                        "assistants",
                        "batch",
                        "fine-tune",
                        "vision",
                        "user_data",
                        "evals",
                    ],
                    "description": "Intended use of the resulting file.",
                },
                "bytes": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Total size of the file in bytes.",
                },
                "mime_type": {
                    "type": "string",
                    "description": "MIME type of the file (e.g. application/jsonl).",
                },
                "expires_after": {
                    "type": "object",
                    "description": "Expiry policy {anchor: 'created_at', seconds}.",
                },
            },
            "required": ["filename", "purpose", "bytes", "mime_type"],
        },
        "required_scopes": ["openai:files"],
    },
    {
        "capability_id": "openai.add_upload_part",
        "provider": "openai",
        "description": "Add one part (up to 64 MB) to an in-progress upload",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "upload_id": _upload_id_prop(),
                "data_base64": {
                    "type": "string",
                    "description": "Base64-encoded bytes for this part.",
                },
            },
            "required": ["upload_id", "data_base64"],
        },
        "required_scopes": ["openai:files"],
    },
    {
        "capability_id": "openai.complete_upload",
        "provider": "openai",
        "description": "Finish an upload and turn its parts into a usable file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "upload_id": _upload_id_prop(),
                "part_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Ordered part ids returned by openai.add_upload_part.",
                },
                "md5": {
                    "type": "string",
                    "description": "Optional md5 checksum of the full file contents.",
                },
            },
            "required": ["upload_id", "part_ids"],
        },
        "required_scopes": ["openai:files"],
    },
    {
        "capability_id": "openai.cancel_upload",
        "provider": "openai",
        "description": "Cancel an upload; no further parts can be added",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"upload_id": _upload_id_prop()},
            "required": ["upload_id"],
        },
        "required_scopes": ["openai:files"],
    },
    {
        "capability_id": "openai.edit_image",
        "provider": "openai",
        "description": (
            "Edit or extend images from a prompt (GPT image models). High per-call cost."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Image model id from openai.list_models (e.g. gpt-image-1)."
                ),
                "prompt": {
                    "type": "string",
                    "description": "Text description of the desired edit.",
                },
                "images": {
                    "type": "array",
                    "items": {"type": "object"},
                    "minItems": 1,
                    "maxItems": 16,
                    "description": "Input images as [{image_url}] (URL or data URL) or [{file_id}].",
                },
                "mask": {
                    "type": "object",
                    "description": "Mask image {image_url} or {file_id}; transparent areas get edited.",
                },
                "n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Number of images. Linear cost multiplier.",
                },
                "size": {
                    "type": "string",
                    "description": "Output size (e.g. 1024x1024, 1536x1024, auto).",
                },
                "quality": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "xhigh", "max", "auto"],
                    "description": "Output quality. Higher quality costs more.",
                },
                "background": {
                    "type": "string",
                    "enum": ["transparent", "opaque", "auto"],
                    "description": "Background of the generated image.",
                },
                "input_fidelity": {
                    "type": "string",
                    "enum": ["low", "high"],
                    "description": "How closely to match faces and style of the input.",
                },
                "output_format": {
                    "type": "string",
                    "enum": ["png", "jpeg", "webp"],
                    "description": "Format of the returned base64 image.",
                },
                "output_compression": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Compression level (0-100) for jpeg or webp output.",
                },
                "moderation": {
                    "type": "string",
                    "enum": ["low", "auto"],
                    "description": "Content moderation strictness.",
                },
                "safety_identifier": {
                    "type": "string",
                    "description": "Stable hashed id for your end user, used for abuse checks.",
                },
            },
            "required": ["prompt", "images"],
        },
        "required_scopes": ["openai:images"],
    },
    {
        "capability_id": "openai.list_vector_stores",
        "provider": "openai",
        "description": "List vector stores used for file search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("vector store"),
                "before": _before_prop("vector store"),
                "order": _ORDER_PROP,
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_vector_store",
        "provider": "openai",
        "description": "Create a vector store, optionally seeded with files. Storage cost applies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the vector store."},
                "description": {
                    "type": "string",
                    "description": "What the vector store is for.",
                },
                "file_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "File ids from openai.list_files to index.",
                },
                "expires_after": _VS_EXPIRES_PROP,
                "chunking_strategy": _CHUNKING_PROP,
                "metadata": _METADATA_PROP,
            },
        },
        "required_scopes": ["openai:vector_stores"],
        "scope_options": [
            {
                "scope": "openai:vector_stores",
                "label": "Create and manage vector stores (storage cost applies)",
                "capabilities": [
                    "openai.create_vector_store",
                    "openai.update_vector_store",
                    "openai.delete_vector_store",
                    "openai.create_vector_store_file",
                    "openai.update_vector_store_file",
                    "openai.delete_vector_store_file",
                    "openai.create_vector_store_file_batch",
                    "openai.cancel_vector_store_file_batch",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_vector_store",
        "provider": "openai",
        "description": "Get a vector store's status, size, and file counts",
        "parameter_schema": {
            "type": "object",
            "properties": {"vector_store_id": _vector_store_id_prop()},
            "required": ["vector_store_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_vector_store",
        "provider": "openai",
        "description": "Rename a vector store or change its expiry or metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "name": {"type": "string", "description": "New name."},
                "expires_after": _VS_EXPIRES_PROP,
                "metadata": _METADATA_PROP,
            },
            "required": ["vector_store_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.delete_vector_store",
        "provider": "openai",
        "description": "Delete a vector store (the underlying files are kept)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"vector_store_id": _vector_store_id_prop()},
            "required": ["vector_store_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.search_vector_store",
        "provider": "openai",
        "description": "Search a vector store for chunks relevant to a query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "query": {
                    "description": "Search query string or array of strings.",
                },
                "max_num_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum results to return (1-50).",
                },
                "filters": {
                    "type": "object",
                    "description": "Attribute filter, e.g. {type: 'eq', key: 'lang', value: 'en'}.",
                },
                "ranking_options": {
                    "type": "object",
                    "description": "Ranking config {ranker, score_threshold}.",
                },
                "rewrite_query": {
                    "type": "boolean",
                    "description": "Let OpenAI rewrite the query for vector search.",
                },
            },
            "required": ["vector_store_id", "query"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_vector_store_files",
        "provider": "openai",
        "description": "List files attached to a vector store",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("file"),
                "before": _before_prop("file"),
                "order": _ORDER_PROP,
                "filter": _VS_FILE_FILTER_PROP,
            },
            "required": ["vector_store_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_vector_store_file",
        "provider": "openai",
        "description": "Attach an uploaded file to a vector store and index it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_id": {
                    "type": "string",
                    "description": "File id from openai.list_files.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "chunking_strategy": _CHUNKING_PROP,
                "attributes": _VS_ATTRIBUTES_PROP,
            },
            "required": ["vector_store_id", "file_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.get_vector_store_file",
        "provider": "openai",
        "description": "Get the indexing status of a file in a vector store",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_id": _vs_file_id_prop(),
            },
            "required": ["vector_store_id", "file_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_vector_store_file",
        "provider": "openai",
        "description": "Replace the filterable attributes on a vector store file",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_id": _vs_file_id_prop(),
                "attributes": _VS_ATTRIBUTES_PROP,
            },
            "required": ["vector_store_id", "file_id", "attributes"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.delete_vector_store_file",
        "provider": "openai",
        "description": "Remove a file from a vector store (the file itself is kept)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_id": _vs_file_id_prop(),
            },
            "required": ["vector_store_id", "file_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.get_vector_store_file_content",
        "provider": "openai",
        "description": "Get the parsed text content of a file in a vector store",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_id": _vs_file_id_prop(),
            },
            "required": ["vector_store_id", "file_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_vector_store_file_batch",
        "provider": "openai",
        "description": "Attach several uploaded files to a vector store in one batch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "file_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "File ids from openai.list_files. Use this or files.",
                },
                "files": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Per-file entries [{file_id, attributes, chunking_strategy}].",
                },
                "chunking_strategy": _CHUNKING_PROP,
                "attributes": _VS_ATTRIBUTES_PROP,
            },
            "required": ["vector_store_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.get_vector_store_file_batch",
        "provider": "openai",
        "description": "Get the status of a vector store file batch",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "batch_id": _vs_batch_id_prop(),
            },
            "required": ["vector_store_id", "batch_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.cancel_vector_store_file_batch",
        "provider": "openai",
        "description": "Cancel a vector store file batch that is still processing",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "batch_id": _vs_batch_id_prop(),
            },
            "required": ["vector_store_id", "batch_id"],
        },
        "required_scopes": ["openai:vector_stores"],
    },
    {
        "capability_id": "openai.list_vector_store_file_batch_files",
        "provider": "openai",
        "description": "List the files in a vector store file batch",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vector_store_id": _vector_store_id_prop(),
                "batch_id": _vs_batch_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("file"),
                "before": _before_prop("file"),
                "order": _ORDER_PROP,
                "filter": _VS_FILE_FILTER_PROP,
            },
            "required": ["vector_store_id", "batch_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_fine_tuning_job",
        "provider": "openai",
        "description": "Start a fine-tuning job from an uploaded training file. Training costs apply.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Base model id to fine-tune (e.g. gpt-4.1-mini)."),
                "training_file": {
                    "type": "string",
                    "description": "Training JSONL file id (purpose=fine-tune) from openai.list_files.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "validation_file": {
                    "type": "string",
                    "description": "Optional validation JSONL file id from openai.list_files.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "suffix": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Up to 64 characters added to the fine-tuned model name.",
                },
                "seed": {
                    "type": "integer",
                    "description": "Seed for reproducible training runs.",
                },
                "method": {
                    "type": "object",
                    "description": "Method config: {type: 'supervised'|'dpo'|'reinforcement', ...}.",
                },
                "hyperparameters": {
                    "type": "object",
                    "description": "Legacy hyperparameters {n_epochs, batch_size, ...}. Prefer method.",
                },
                "integrations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Integrations to enable, e.g. [{type: 'wandb', wandb: {...}}].",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["model", "training_file"],
        },
        "required_scopes": ["openai:fine_tuning"],
    },
    {
        "capability_id": "openai.list_fine_tuning_jobs",
        "provider": "openai",
        "description": "List fine-tuning jobs for the organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("fine-tuning job"),
                "metadata": {
                    "type": "object",
                    "description": "Only return jobs whose metadata matches these pairs.",
                },
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.get_fine_tuning_job",
        "provider": "openai",
        "description": "Get a fine-tuning job's status and resulting model",
        "parameter_schema": {
            "type": "object",
            "properties": {"fine_tuning_job_id": _ft_job_id_prop()},
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.cancel_fine_tuning_job",
        "provider": "openai",
        "description": "Cancel a running fine-tuning job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"fine_tuning_job_id": _ft_job_id_prop()},
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:fine_tuning"],
    },
    {
        "capability_id": "openai.pause_fine_tuning_job",
        "provider": "openai",
        "description": "Pause a running fine-tuning job",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"fine_tuning_job_id": _ft_job_id_prop()},
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:fine_tuning"],
    },
    {
        "capability_id": "openai.resume_fine_tuning_job",
        "provider": "openai",
        "description": "Resume a paused fine-tuning job. Training costs resume.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"fine_tuning_job_id": _ft_job_id_prop()},
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:fine_tuning"],
    },
    {
        "capability_id": "openai.list_fine_tuning_events",
        "provider": "openai",
        "description": "List status and metric events for a fine-tuning job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fine_tuning_job_id": _ft_job_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("event"),
            },
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.list_fine_tuning_checkpoints",
        "provider": "openai",
        "description": "List model checkpoints saved during a fine-tuning job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fine_tuning_job_id": _ft_job_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("checkpoint"),
            },
            "required": ["fine_tuning_job_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.run_grader",
        "provider": "openai",
        "description": "Score a model sample with a grader config. Model graders incur token costs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "grader": _GRADER_PROP,
                "model_sample": {
                    "type": "string",
                    "description": "Model output to grade; fills the sample namespace.",
                },
                "item": {
                    "type": "object",
                    "description": "Dataset item that fills the item namespace of the grader.",
                },
            },
            "required": ["grader", "model_sample"],
        },
        "required_scopes": ["openai:fine_tuning"],
    },
    {
        "capability_id": "openai.validate_grader",
        "provider": "openai",
        "description": "Check that a grader config is valid without running it",
        "parameter_schema": {
            "type": "object",
            "properties": {"grader": _GRADER_PROP},
            "required": ["grader"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.list_evals",
        "provider": "openai",
        "description": "List evaluations defined in the project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("eval"),
                "order": _ORDER_PROP,
                "order_by": {
                    "type": "string",
                    "enum": ["created_at", "updated_at"],
                    "description": "Field to sort by.",
                },
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_eval",
        "provider": "openai",
        "description": "Define an evaluation: a data source schema plus testing criteria",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the eval."},
                "data_source_config": {
                    "type": "object",
                    "description": "Data schema, e.g. {type: 'custom', item_schema: {...}}.",
                },
                "testing_criteria": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Graders applied to every run, e.g. [{type: 'string_check', ...}].",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["data_source_config", "testing_criteria"],
        },
        "required_scopes": ["openai:evals"],
        "scope_options": [
            {
                "scope": "openai:evals",
                "label": "Create and run evals (runs incur model token costs)",
                "capabilities": [
                    "openai.create_eval",
                    "openai.update_eval",
                    "openai.delete_eval",
                    "openai.create_eval_run",
                    "openai.cancel_eval_run",
                    "openai.delete_eval_run",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_eval",
        "provider": "openai",
        "description": "Evaluation name, data source config, and testing criteria",
        "parameter_schema": {
            "type": "object",
            "properties": {"eval_id": _eval_id_prop()},
            "required": ["eval_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_eval",
        "provider": "openai",
        "description": "Rename an evaluation or replace its metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "eval_id": _eval_id_prop(),
                "name": {"type": "string", "description": "New name."},
                "metadata": _METADATA_PROP,
            },
            "required": ["eval_id"],
        },
        "required_scopes": ["openai:evals"],
    },
    {
        "capability_id": "openai.delete_eval",
        "provider": "openai",
        "description": "Permanently delete an evaluation definition",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"eval_id": _eval_id_prop()},
            "required": ["eval_id"],
        },
        "required_scopes": ["openai:evals"],
    },
    {
        "capability_id": "openai.list_eval_runs",
        "provider": "openai",
        "description": "List runs of an evaluation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "eval_id": _eval_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("run"),
                "order": _ORDER_PROP,
                "status": {
                    "type": "string",
                    "enum": [
                        "queued",
                        "in_progress",
                        "completed",
                        "canceled",
                        "failed",
                    ],
                    "description": "Only return runs with this status.",
                },
            },
            "required": ["eval_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_eval_run",
        "provider": "openai",
        "description": "Start a run of an evaluation against a data source. Token costs apply.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "eval_id": _eval_id_prop(),
                "name": {"type": "string", "description": "Name of the run."},
                "data_source": {
                    "type": "object",
                    "description": "Run data source, e.g. {type: 'jsonl', source: {...}}.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["eval_id", "data_source"],
        },
        "required_scopes": ["openai:evals"],
    },
    {
        "capability_id": "openai.get_eval_run",
        "provider": "openai",
        "description": "Get an eval run's status and result counts",
        "parameter_schema": {
            "type": "object",
            "properties": {"eval_id": _eval_id_prop(), "run_id": _eval_run_id_prop()},
            "required": ["eval_id", "run_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.cancel_eval_run",
        "provider": "openai",
        "description": "Cancel an eval run that is still in progress",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"eval_id": _eval_id_prop(), "run_id": _eval_run_id_prop()},
            "required": ["eval_id", "run_id"],
        },
        "required_scopes": ["openai:evals"],
    },
    {
        "capability_id": "openai.delete_eval_run",
        "provider": "openai",
        "description": "Permanently delete one eval run and its results",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"eval_id": _eval_id_prop(), "run_id": _eval_run_id_prop()},
            "required": ["eval_id", "run_id"],
        },
        "required_scopes": ["openai:evals"],
    },
    {
        "capability_id": "openai.list_eval_run_output_items",
        "provider": "openai",
        "description": "List graded output items of an eval run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "eval_id": _eval_id_prop(),
                "run_id": _eval_run_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("output item"),
                "order": _ORDER_PROP,
                "status": {
                    "type": "string",
                    "enum": ["pass", "fail"],
                    "description": "Only return items that passed or failed.",
                },
            },
            "required": ["eval_id", "run_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_eval_run_output_item",
        "provider": "openai",
        "description": "Get one graded output item of an eval run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "eval_id": _eval_id_prop(),
                "run_id": _eval_run_id_prop(),
                "output_item_id": _id_prop(
                    "Output item id from openai.list_eval_run_output_items."
                ),
            },
            "required": ["eval_id", "run_id", "output_item_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_containers",
        "provider": "openai",
        "description": "List code interpreter containers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("container"),
                "order": _ORDER_PROP,
                "name": {
                    "type": "string",
                    "description": "Only return containers with this exact name.",
                },
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_container",
        "provider": "openai",
        "description": "Create a code interpreter container. Billed per session while active.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the container."},
                "file_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "File ids from openai.list_files to copy into the container.",
                },
                "expires_after": {
                    "type": "object",
                    "description": "Idle expiry {anchor: 'last_active_at', minutes}.",
                },
                "memory_limit": {
                    "type": "string",
                    "enum": ["1g", "4g", "16g", "64g"],
                    "description": "Memory limit. Larger sizes cost more.",
                },
                "skills": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Skills to load, referenced by id or inline.",
                },
                "network_policy": {
                    "type": "object",
                    "description": "Network access policy for the container.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["openai:containers"],
        "scope_options": [
            {
                "scope": "openai:containers",
                "label": "Create and manage code interpreter containers (session cost applies)",
                "capabilities": [
                    "openai.create_container",
                    "openai.delete_container",
                    "openai.create_container_file",
                    "openai.delete_container_file",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_container",
        "provider": "openai",
        "description": "Get a container's status and expiry",
        "parameter_schema": {
            "type": "object",
            "properties": {"container_id": _container_id_prop()},
            "required": ["container_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.delete_container",
        "provider": "openai",
        "description": "Delete a container and its files",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"container_id": _container_id_prop()},
            "required": ["container_id"],
        },
        "required_scopes": ["openai:containers"],
    },
    {
        "capability_id": "openai.list_container_files",
        "provider": "openai",
        "description": "List files inside a container",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "container_id": _container_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("file"),
                "order": _ORDER_PROP,
            },
            "required": ["container_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_container_file",
        "provider": "openai",
        "description": "Add a file to a container from an uploaded file id or base64 bytes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "container_id": _container_id_prop(),
                "file_id": {
                    "type": "string",
                    "description": "File id from openai.list_files. Use this or file_base64.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "file_base64": {
                    "type": "string",
                    "description": "Base64-encoded file bytes, used when file_id is not set.",
                },
                "filename": {
                    "type": "string",
                    "description": "Filename for file_base64 uploads.",
                },
            },
            "required": ["container_id"],
        },
        "required_scopes": ["openai:containers"],
    },
    {
        "capability_id": "openai.get_container_file",
        "provider": "openai",
        "description": "Get metadata for a file inside a container",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "container_id": _container_id_prop(),
                "file_id": _container_file_id_prop(),
            },
            "required": ["container_id", "file_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.delete_container_file",
        "provider": "openai",
        "description": "Delete a file from a container",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "container_id": _container_id_prop(),
                "file_id": _container_file_id_prop(),
            },
            "required": ["container_id", "file_id"],
        },
        "required_scopes": ["openai:containers"],
    },
    {
        "capability_id": "openai.download_container_file_content",
        "provider": "openai",
        "description": "Download a container file's bytes as base64 (e.g. generated charts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "container_id": _container_id_prop(),
                "file_id": _container_file_id_prop(),
            },
            "required": ["container_id", "file_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_skills",
        "provider": "openai",
        "description": "List skills with names, descriptions, and default and latest versions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("skill"),
                "order": _ORDER_PROP,
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_skill",
        "provider": "openai",
        "description": "Upload a new skill from a zip or a set of files",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SKILL_UPLOAD_PROPS,
            },
        },
        "required_scopes": ["openai:skills"],
        "scope_options": [
            {
                "scope": "openai:skills",
                "label": "Upload and manage skills",
                "capabilities": [
                    "openai.create_skill",
                    "openai.update_skill",
                    "openai.delete_skill",
                    "openai.create_skill_version",
                    "openai.delete_skill_version",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_skill",
        "provider": "openai",
        "description": "Get a skill and its default and latest versions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
            },
            "required": ["skill_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_skill",
        "provider": "openai",
        "description": "Set which version of a skill is the default",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                "default_version": _skill_version_prop(),
            },
            "required": ["skill_id", "default_version"],
        },
        "required_scopes": ["openai:skills"],
    },
    {
        "capability_id": "openai.delete_skill",
        "provider": "openai",
        "description": "Delete a skill and all its versions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
            },
            "required": ["skill_id"],
        },
        "required_scopes": ["openai:skills"],
    },
    {
        "capability_id": "openai.download_skill_content",
        "provider": "openai",
        "description": "Download a skill's default version as a base64 zip",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
            },
            "required": ["skill_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_skill_version",
        "provider": "openai",
        "description": "Upload a new immutable version of a skill",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                **_SKILL_UPLOAD_PROPS,
                "default": {
                    "type": "boolean",
                    "description": "Make this version the default.",
                },
            },
            "required": ["skill_id"],
        },
        "required_scopes": ["openai:skills"],
    },
    {
        "capability_id": "openai.list_skill_versions",
        "provider": "openai",
        "description": "List a skill's versions with version numbers and creation times",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("version"),
                "order": _ORDER_PROP,
            },
            "required": ["skill_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.get_skill_version",
        "provider": "openai",
        "description": "One skill version's number, name, description, and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                "version": _skill_version_prop(),
            },
            "required": ["skill_id", "version"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.delete_skill_version",
        "provider": "openai",
        "description": "Permanently delete one version of a skill",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                "version": _skill_version_prop(),
            },
            "required": ["skill_id", "version"],
        },
        "required_scopes": ["openai:skills"],
    },
    {
        "capability_id": "openai.download_skill_version_content",
        "provider": "openai",
        "description": "Download one skill version as a base64 zip",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": _skill_id_prop(),
                "version": _skill_version_prop(),
            },
            "required": ["skill_id", "version"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_chatkit_threads",
        "provider": "openai",
        "description": "List ChatKit threads, optionally for one end user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("thread"),
                "order": _ORDER_PROP,
                "before": _before_prop("thread"),
                "user": {
                    "type": "string",
                    "description": "End-user identifier the threads were created for.",
                },
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_chatkit_thread",
        "provider": "openai",
        "description": "ChatKit thread title, status, owner user, and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _chatkit_thread_id_prop(),
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.delete_chatkit_thread",
        "provider": "openai",
        "description": "Delete a ChatKit thread with its items and attachments",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _chatkit_thread_id_prop(),
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["openai:chatkit"],
        "scope_options": [
            {
                "scope": "openai:chatkit",
                "label": "Delete ChatKit threads and cancel sessions",
                "capabilities": [
                    "openai.delete_chatkit_thread",
                    "openai.cancel_chatkit_session",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.list_chatkit_thread_items",
        "provider": "openai",
        "description": "List the items in a ChatKit thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _chatkit_thread_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
                "before": _before_prop("item"),
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.cancel_chatkit_session",
        "provider": "openai",
        "description": "Cancel a ChatKit session so its client secret stops working",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "ChatKit session id (cksess_...) from your ChatKit server.",
                },
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:chatkit"],
    },
    {
        "capability_id": "openai.list_webhook_endpoints",
        "provider": "openai",
        "description": "List the project's webhook endpoints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("webhook endpoint"),
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_webhook_endpoint",
        "provider": "openai",
        "description": "Register an HTTPS webhook endpoint (signing secret is not returned)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Display name for the endpoint.",
                },
                "url": {
                    "type": "string",
                    "description": "HTTPS URL that receives webhook deliveries.",
                },
                "event_types": _webhook_event_types_prop(
                    "Event types that trigger a delivery."
                ),
            },
            "required": ["name", "url", "event_types"],
        },
        "required_scopes": ["openai:webhooks"],
        "scope_options": [
            {
                "scope": "openai:webhooks",
                "label": "Manage webhook endpoints and send test events",
                "capabilities": [
                    "openai.create_webhook_endpoint",
                    "openai.update_webhook_endpoint",
                    "openai.delete_webhook_endpoint",
                    "openai.rotate_webhook_endpoint_secret",
                    "openai.test_webhook_endpoint",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_webhook_endpoint",
        "provider": "openai",
        "description": "Webhook endpoint name, URL, subscribed event types, and signing secret hint",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_endpoint_id": _webhook_endpoint_id_prop(),
            },
            "required": ["webhook_endpoint_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_webhook_endpoint",
        "provider": "openai",
        "description": "Change a webhook endpoint's name, URL, or event types",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_endpoint_id": _webhook_endpoint_id_prop(),
                "name": {"type": "string", "description": "New display name."},
                "url": {"type": "string", "description": "New HTTPS delivery URL."},
                "event_types": _webhook_event_types_prop(
                    "Full replacement set of event types."
                ),
            },
            "required": ["webhook_endpoint_id"],
        },
        "required_scopes": ["openai:webhooks"],
    },
    {
        "capability_id": "openai.delete_webhook_endpoint",
        "provider": "openai",
        "description": "Delete a webhook endpoint so no further events are delivered to its URL",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_endpoint_id": _webhook_endpoint_id_prop(),
            },
            "required": ["webhook_endpoint_id"],
        },
        "required_scopes": ["openai:webhooks"],
    },
    {
        "capability_id": "openai.rotate_webhook_endpoint_secret",
        "provider": "openai",
        "description": "Rotate a webhook endpoint's signing secret (new secret is not returned)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_endpoint_id": _webhook_endpoint_id_prop(),
                "keep_old_secret_active_for_24_hours": {
                    "type": "boolean",
                    "description": "Keep the old secret valid for 24 hours.",
                },
            },
            "required": ["webhook_endpoint_id"],
        },
        "required_scopes": ["openai:webhooks"],
    },
    {
        "capability_id": "openai.test_webhook_endpoint",
        "provider": "openai",
        "description": "Send a sample event to a webhook endpoint",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_endpoint_id": _webhook_endpoint_id_prop(),
                "event_type": {
                    "type": "string",
                    "enum": _WEBHOOK_EVENT_TYPES,
                    "description": "Event type to send as the sample delivery.",
                },
            },
            "required": ["webhook_endpoint_id", "event_type"],
        },
        "required_scopes": ["openai:webhooks"],
    },
    {
        "capability_id": "openai.list_webhook_event_types",
        "provider": "openai",
        "description": "List the webhook event types the project can subscribe to",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.list_voice_consents",
        "provider": "openai",
        "description": "List voice consent recordings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("consent"),
            },
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.create_voice_consent",
        "provider": "openai",
        "description": "Upload a speaker's consent recording for a custom voice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Label for the consent recording.",
                },
                "language": {
                    "type": "string",
                    "description": "BCP 47 language tag of the consent phrase (e.g. en-US).",
                },
                "recording_base64": {
                    "type": "string",
                    "description": "Base64-encoded consent audio (mp3, wav, ...), up to 10 MiB.",
                },
                "filename": {
                    "type": "string",
                    "description": "Filename for the recording, e.g. consent.wav.",
                },
            },
            "required": ["name", "language", "recording_base64", "filename"],
        },
        "required_scopes": ["openai:voices"],
        "scope_options": [
            {
                "scope": "openai:voices",
                "label": "Create custom voices and consent recordings",
                "capabilities": [
                    "openai.create_voice_consent",
                    "openai.update_voice_consent",
                    "openai.delete_voice_consent",
                    "openai.create_voice",
                    "openai.delete_voice",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_voice_consent",
        "provider": "openai",
        "description": "Get a voice consent recording's metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "consent_id": _voice_consent_id_prop(),
            },
            "required": ["consent_id"],
        },
        "required_scopes": ["openai:read"],
    },
    {
        "capability_id": "openai.update_voice_consent",
        "provider": "openai",
        "description": "Rename a voice consent recording",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "consent_id": _voice_consent_id_prop(),
                "name": {
                    "type": "string",
                    "description": "New label for the consent recording.",
                },
            },
            "required": ["consent_id", "name"],
        },
        "required_scopes": ["openai:voices"],
    },
    {
        "capability_id": "openai.delete_voice_consent",
        "provider": "openai",
        "description": "Delete a voice consent recording",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "consent_id": _voice_consent_id_prop(),
            },
            "required": ["consent_id"],
        },
        "required_scopes": ["openai:voices"],
    },
    {
        "capability_id": "openai.create_voice",
        "provider": "openai",
        "description": "Create a custom voice from a text prompt or a consented audio sample",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the new voice."},
                "prompt": {
                    "type": "string",
                    "description": "Text description of the voice. Required unless audio_sample_base64 is set.",
                },
                "script_hint": {
                    "type": "string",
                    "description": "Optional text for the voice to speak during creation.",
                },
                "model": {
                    "type": "string",
                    "description": "Voice creation model. Defaults to auto.",
                },
                "audio_sample_base64": {
                    "type": "string",
                    "description": "Base64-encoded voice sample audio, up to 10 MiB.",
                },
                "filename": {
                    "type": "string",
                    "description": "Filename for audio_sample_base64, e.g. sample.wav.",
                },
                "consent": _id_prop(
                    "Consent id from openai.list_voice_consents, needed with an audio sample.",
                    "openai.list_voice_consents",
                    "$.voice_consents[*].id",
                    "$.voice_consents[*].name",
                ),
            },
            "required": ["name"],
        },
        "required_scopes": ["openai:voices"],
    },
    {
        "capability_id": "openai.delete_voice",
        "provider": "openai",
        "description": "Permanently delete a custom voice made from a prompt or audio sample",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "string",
                    "description": "Custom voice id (voice_...) returned by openai.create_voice.",
                },
            },
            "required": ["voice_id"],
        },
        "required_scopes": ["openai:voices"],
    },
    {
        "capability_id": "openai.create_decision",
        "provider": "openai",
        "description": "Answer predicate, choice, or score questions about an input in one call",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Decision model id from openai.list_models (e.g. gpt-6-luna)."
                ),
                "input": {
                    "description": "Text string or ordered array of messages to evaluate."
                },
                "questions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "1 to 400 questions: {type: predicate|choice|score, name, instructions, ...}.",
                },
                "safety_identifier": {
                    "type": "string",
                    "description": "Stable hashed id for the end user, used for abuse detection.",
                },
                "prompt_cache_key": {
                    "type": "string",
                    "description": "Key that groups requests for prompt cache reuse.",
                },
                "prompt_cache_options": {
                    "type": "object",
                    "description": "Prompt caching options.",
                },
            },
            "required": ["model", "input", "questions"],
        },
        "required_scopes": ["openai:decisions"],
        "scope_options": [
            {
                "scope": "openai:decisions",
                "label": "Run Decisions API classification and scoring (per-token cost)",
                "capabilities": [
                    "openai.create_decision",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "openai.check_content_provenance",
        "provider": "openai",
        "description": "Check an image or audio file for OpenAI provenance signals",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_base64": {
                    "type": "string",
                    "description": "Base64-encoded image or audio file to check.",
                },
                "filename": {
                    "type": "string",
                    "description": "Filename with extension, e.g. photo.png.",
                },
            },
            "required": ["file_base64", "filename"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_safety_case",
        "provider": "openai",
        "description": "Get a safety case raised against the organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "case_id": {
                    "type": "string",
                    "description": "Safety case id from an OpenAI safety notice.",
                },
            },
            "required": ["case_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_safety_alert",
        "provider": "openai",
        "description": "Get a safety alert raised on a project request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "description": "Safety alert id from a safety.alert.created webhook event.",
                },
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_vaults",
        "provider": "openai",
        "description": "List credential vaults with names, metadata, and creation times",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("vault"),
                "order": _ORDER_PROP,
                "status": _VAULT_STATUS_PROP,
                "metadata": _METADATA_FILTER_PROP,
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_vault",
        "provider": "openai",
        "description": "Create a vault to hold agent credentials",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Vault name, 1 to 256 bytes.",
                },
                "metadata": _METADATA_PROP,
            },
        },
        "required_scopes": ["openai:vaults"],
        "scope_options": [
            {
                "scope": "openai:vaults",
                "label": "Store and rotate agent credentials in vaults",
                "capabilities": [
                    "openai.create_vault",
                    "openai.update_vault",
                    "openai.delete_vault",
                    "openai.create_vault_credential",
                    "openai.update_vault_credential",
                    "openai.delete_vault_credential",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_vault",
        "provider": "openai",
        "description": "Vault name, metadata, and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
            },
            "required": ["vault_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_vault",
        "provider": "openai",
        "description": "Rename a vault or replace its metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "name": {"type": "string", "description": "New vault name."},
                "metadata": _METADATA_PROP,
            },
            "required": ["vault_id"],
        },
        "required_scopes": ["openai:vaults"],
    },
    {
        "capability_id": "openai.delete_vault",
        "provider": "openai",
        "description": "Delete a vault and all its credentials",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
            },
            "required": ["vault_id"],
        },
        "required_scopes": ["openai:vaults"],
    },
    {
        "capability_id": "openai.list_vault_credentials",
        "provider": "openai",
        "description": "List a vault's credentials (secret values are never returned)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("credential"),
                "order": _ORDER_PROP,
                "status": _VAULT_STATUS_PROP,
                "metadata": _METADATA_FILTER_PROP,
            },
            "required": ["vault_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_vault_credential",
        "provider": "openai",
        "description": "Store a write-only credential (MCP OAuth, bearer, or env var) in a vault",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Credential name, 1 to 256 bytes.",
                },
                "auth": {
                    "type": "object",
                    "description": "{type: mcp_oauth|static_bearer|environment_variable, ...} with secret values.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["vault_id", "name", "auth"],
        },
        "required_scopes": ["openai:vaults"],
    },
    {
        "capability_id": "openai.get_vault_credential",
        "provider": "openai",
        "description": "Vault credential name, auth type, and metadata. Secret values are never returned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "credential_id": _vault_credential_id_prop(),
            },
            "required": ["vault_id", "credential_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_vault_credential",
        "provider": "openai",
        "description": "Rotate a vault credential's secret or replace its metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "credential_id": _vault_credential_id_prop(),
                "auth": {
                    "type": "object",
                    "description": "Replacement values for the same auth type, e.g. {type, token}.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["vault_id", "credential_id"],
        },
        "required_scopes": ["openai:vaults"],
    },
    {
        "capability_id": "openai.delete_vault_credential",
        "provider": "openai",
        "description": "Permanently delete a stored credential from a vault",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _vault_id_prop(),
                "credential_id": _vault_credential_id_prop(),
            },
            "required": ["vault_id", "credential_id"],
        },
        "required_scopes": ["openai:vaults"],
    },
    {
        "capability_id": "openai.list_agents",
        "provider": "openai",
        "description": "List saved agents with model and tool settings (MCP secrets removed)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("agent"),
                "order": _ORDER_PROP,
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent",
        "provider": "openai",
        "description": "Create a reusable agent configuration",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Model id from openai.list_models."),
                **_AGENT_CONFIG_PROPS,
            },
            "required": ["model"],
        },
        "required_scopes": ["openai:agents"],
        "scope_options": [
            {
                "scope": "openai:agents",
                "label": "Run and manage agents, sessions, environments, and automations (usage cost)",
                "capabilities": [
                    "openai.create_agent",
                    "openai.update_agent",
                    "openai.delete_agent",
                    "openai.create_agent_session",
                    "openai.update_agent_session",
                    "openai.delete_agent_session",
                    "openai.create_agent_session_events",
                    "openai.delete_agent_session_artifact",
                    "openai.create_agent_environment",
                    "openai.create_agent_environment_file",
                    "openai.create_agent_environment_template",
                    "openai.update_agent_environment_template",
                    "openai.delete_agent_environment_template",
                    "openai.create_agent_automation",
                    "openai.update_agent_automation",
                    "openai.delete_agent_automation",
                    "openai.pause_agent_automation",
                    "openai.resume_agent_automation",
                    "openai.invoke_agent_automation",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "openai.get_agent",
        "provider": "openai",
        "description": "Agent name, model, instructions, tools, and reasoning settings (MCP secrets removed)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_agent",
        "provider": "openai",
        "description": "Update a reusable agent's model, tools, or instructions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
                "model": _model_prop("Model id from openai.list_models."),
                **_AGENT_CONFIG_PROPS,
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.delete_agent",
        "provider": "openai",
        "description": "Permanently delete a saved agent configuration",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.list_agent_sessions",
        "provider": "openai",
        "description": "List agent sessions with status, agent config, environment, and usage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("session"),
                "order": _ORDER_PROP,
                "agent_id": _agent_id_prop(),
                "metadata": _METADATA_FILTER_PROP,
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent_session",
        "provider": "openai",
        "description": "Start a managed agent session, optionally with initial input. Usage costs apply",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
                "agent": {
                    "type": "object",
                    "description": "Inline agent config, or overrides for agent_id.",
                },
                "environment": {
                    "type": "object",
                    "description": "{type: none|openai_hosted|self_hosted, ...} execution environment.",
                },
                "vault_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Vault ids from openai.list_vaults to expose to the session.",
                },
                "input": {
                    "description": "Initial input: a string or an array of input items."
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["environment"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.get_agent_session",
        "provider": "openai",
        "description": "Get an agent session's status and required actions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_agent_session",
        "provider": "openai",
        "description": "Change an agent session's model settings or metadata",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "agent": {
                    "type": "object",
                    "description": "Model settings for later turns, e.g. {model, reasoning}.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.delete_agent_session",
        "provider": "openai",
        "description": "Delete an agent session. Running execution must be cancelled first",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.create_agent_session_events",
        "provider": "openai",
        "description": "Send messages, tool results, approvals, or a cancel to an agent session",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "events": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Input events, e.g. [{type: 'message', ...}].",
                },
                "idempotency_key": _IDEMPOTENCY_PROP,
            },
            "required": ["session_id", "events"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.list_agent_session_items",
        "provider": "openai",
        "description": "List items produced by an agent session's root agent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_session_traces",
        "provider": "openai",
        "description": "List an agent session's published turn traces (OTLP JSON)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("trace"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_session_turns",
        "provider": "openai",
        "description": "List the turns of an agent session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("turn"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_agent_session_turn",
        "provider": "openai",
        "description": "Get an agent session turn's status, usage, and error",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "turn_id": _agent_turn_id_prop(),
            },
            "required": ["session_id", "turn_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_session_turn_items",
        "provider": "openai",
        "description": "List the items of one agent session turn",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "turn_id": _agent_turn_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id", "turn_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_session_artifacts",
        "provider": "openai",
        "description": "List files published by an agent session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("artifact"),
                "order": _ORDER_PROP,
                "environment_id": _agent_environment_id_prop(),
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_agent_session_artifact",
        "provider": "openai",
        "description": "Get a session artifact's path and size",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "artifact_id": _artifact_id_prop(),
            },
            "required": ["session_id", "artifact_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.delete_agent_session_artifact",
        "provider": "openai",
        "description": "Delete one file artifact produced by an agent session",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "artifact_id": _artifact_id_prop(),
            },
            "required": ["session_id", "artifact_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.download_agent_session_artifact_content",
        "provider": "openai",
        "description": "Download a session artifact's bytes as base64",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "artifact_id": _artifact_id_prop(),
            },
            "required": ["session_id", "artifact_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_session_subagents",
        "provider": "openai",
        "description": "List the subagents in an agent session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("subagent"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_agent_session_subagent",
        "provider": "openai",
        "description": "Get a subagent in an agent session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "subagent_id": _subagent_id_prop(),
            },
            "required": ["session_id", "subagent_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_subagent_items",
        "provider": "openai",
        "description": "List a subagent's items across all its turns",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "subagent_id": _subagent_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id", "subagent_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_subagent_turns",
        "provider": "openai",
        "description": "List a subagent's turns with status, timing, and token usage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "subagent_id": _subagent_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("turn"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id", "subagent_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_agent_subagent_turn",
        "provider": "openai",
        "description": "One subagent turn's status, timing, and token usage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "subagent_id": _subagent_id_prop(),
                "turn_id": {
                    "type": "string",
                    "description": "Turn id from openai.list_agent_subagent_turns.",
                },
            },
            "required": ["session_id", "subagent_id", "turn_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_subagent_turn_items",
        "provider": "openai",
        "description": "List the items of one subagent turn",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _agent_session_id_prop(),
                "subagent_id": _subagent_id_prop(),
                "turn_id": {
                    "type": "string",
                    "description": "Turn id from openai.list_agent_subagent_turns.",
                },
                "limit": _limit_prop(100),
                "after": _after_prop("item"),
                "order": _ORDER_PROP,
            },
            "required": ["session_id", "subagent_id", "turn_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_environments",
        "provider": "openai",
        "description": "List prewarmed OpenAI-hosted agent environments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("environment"),
                "order": _ORDER_PROP,
                "type": {
                    "type": "string",
                    "enum": ["openai_hosted"],
                    "description": "Hosting type to list.",
                },
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent_environment",
        "provider": "openai",
        "description": "Prewarm an OpenAI-hosted environment for later sessions. Usage costs apply",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment": {
                    "type": "object",
                    "description": "{type: 'openai_hosted', packages, files, skills, environment_template_id, ...}.",
                },
                "vault_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 10 vault ids from openai.list_vaults.",
                },
                "idempotency_key": _IDEMPOTENCY_PROP,
            },
            "required": ["environment"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.get_agent_environment",
        "provider": "openai",
        "description": "Get an agent environment's status and installed setup",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_id": _agent_environment_id_prop(),
            },
            "required": ["environment_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.list_agent_environment_files",
        "provider": "openai",
        "description": "List live files in a connected agent environment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_id": _agent_environment_id_prop(),
                "path": {
                    "type": "string",
                    "description": "Absolute workspace directory to list, e.g. /workspace/out.",
                },
                "limit": _limit_prop(100),
                "order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort order by path.",
                },
                "page": {
                    "type": "string",
                    "description": "Opaque next token from the previous page.",
                },
            },
            "required": ["environment_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent_environment_file",
        "provider": "openai",
        "description": "Write a file into a connected agent environment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_id": _agent_environment_id_prop(),
                "path": {
                    "type": "string",
                    "description": "Absolute destination path inside /workspace.",
                },
                "file_id": {
                    "type": "string",
                    "description": "File id from openai.list_files. Use this or data_base64.",
                    "x-enum-from": "openai.list_files",
                    "x-enum-value-path": "$.files[*].id",
                    "x-enum-label-path": "$.files[*].filename",
                },
                "data_base64": {
                    "type": "string",
                    "description": "Base64-encoded file bytes, used when file_id is not set.",
                },
            },
            "required": ["environment_id", "path"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.list_agent_environment_templates",
        "provider": "openai",
        "description": "List reusable agent environment templates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("template"),
                "order": _ORDER_PROP,
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent_environment_template",
        "provider": "openai",
        "description": "Save packages, setup commands, network policy, and files as a template",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_TEMPLATE_PROPS,
            },
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.get_agent_environment_template",
        "provider": "openai",
        "description": "Get an agent environment template (confidential values hidden)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_template_id": _environment_template_id_prop(),
            },
            "required": ["environment_template_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_agent_environment_template",
        "provider": "openai",
        "description": "Change an environment template's packages, setup, network, or files",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_template_id": _environment_template_id_prop(),
                **_TEMPLATE_PROPS,
            },
            "required": ["environment_template_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.delete_agent_environment_template",
        "provider": "openai",
        "description": "Delete an environment template and its confidential setup inputs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "environment_template_id": _environment_template_id_prop(),
            },
            "required": ["environment_template_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.list_agent_automations",
        "provider": "openai",
        "description": "List scheduled agent automations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(100),
                "after": _after_prop("automation"),
                "order": _ORDER_PROP,
                "session_id": _agent_session_id_prop(),
            },
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.create_agent_automation",
        "provider": "openai",
        "description": "Schedule an agent automation (cron or one-time)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["periodic", "once"],
                    "description": "periodic runs on a cron expression; once runs at run_at.",
                },
                "name": {
                    "type": "string",
                    "description": "Display name for the automation.",
                },
                "target": _AUTOMATION_TARGET_PROP,
                "expression": {
                    "type": "string",
                    "description": "Five-field cron expression. Required for periodic.",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone for the cron expression, e.g. Europe/Copenhagen.",
                },
                "run_at": {
                    "type": "integer",
                    "description": "Future Unix time in seconds. Required for once.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["type", "name", "target"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.get_agent_automation",
        "provider": "openai",
        "description": "Get an agent automation and its schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.update_agent_automation",
        "provider": "openai",
        "description": "Update an agent automation's name, target, or schedule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
                "name": {"type": "string", "description": "New display name."},
                "target": _AUTOMATION_TARGET_PROP,
                "expression": {
                    "type": "string",
                    "description": "New cron expression. Periodic automations only.",
                },
                "timezone": {
                    "type": "string",
                    "description": "New IANA timezone. Periodic automations only.",
                },
                "run_at": {
                    "type": "integer",
                    "description": "New future Unix time in seconds. One-time automations only.",
                },
                "metadata": _METADATA_PROP,
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.delete_agent_automation",
        "provider": "openai",
        "description": "Delete an agent automation (its target session is kept)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.pause_agent_automation",
        "provider": "openai",
        "description": "Pause an agent automation's scheduled runs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.resume_agent_automation",
        "provider": "openai",
        "description": "Resume an agent automation's scheduled runs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.invoke_agent_automation",
        "provider": "openai",
        "description": "Run an agent automation now without changing its schedule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:agents"],
    },
    {
        "capability_id": "openai.list_agent_automation_invocations",
        "provider": "openai",
        "description": "List runs of an agent automation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
                "limit": _limit_prop(100),
                "after": _after_prop("invocation"),
                "order": _ORDER_PROP,
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["openai:content"],
    },
    {
        "capability_id": "openai.get_agent_automation_invocation",
        "provider": "openai",
        "description": "Get one run of an agent automation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _automation_id_prop(),
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation id from openai.list_agent_automation_invocations.",
                },
            },
            "required": ["automation_id", "invocation_id"],
        },
        "required_scopes": ["openai:content"],
    },
]
