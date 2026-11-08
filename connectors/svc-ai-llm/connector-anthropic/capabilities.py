"""Anthropic connector capability declarations.

Anthropic authenticates with a static API key (``x-api-key`` header) plus a
pinned ``anthropic-version`` header. There are no OAuth scopes — the API key
holder can hit every endpoint their plan enables. Cost containment lives
entirely at the permissioning layer; see ``docs/agent-permissioning/anthropic.md``.
"""


def _model_prop(description: str):
    """Model selector.

    Resolver-bound to ``anthropic.list_models`` so the operator sees a
    per-account list. Operators MUST narrow the enum to an approved subset
    (e.g. only ``claude-haiku-4-5-20251001`` for cost control) at the
    permissioning layer — the runtime enum returned by ``list_models`` includes
    every model the key can access.
    """
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "anthropic.list_models",
        "x-enum-value-path": "$.models[*].id",
        "x-enum-label-path": "$.models[*].id",
    }


CAPABILITIES = [
    {
        "capability_id": "anthropic.list_models",
        "provider": "anthropic",
        "description": "List the models the API key can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Page size (1-1000).",
                },
                "before_id": {
                    "type": "string",
                    "description": "Pagination cursor. Return ids before this one.",
                },
                "after_id": {
                    "type": "string",
                    "description": "Pagination cursor. Return ids after this one.",
                },
            },
        },
        "required_scopes": ["anthropic:read"],
        "scope_options": [
            {
                "scope": "anthropic:read",
                "label": "Read-only access (models and token counting)",
                "default": True,
            },
        ],
    },
    {
        "capability_id": "anthropic.get_model",
        "provider": "anthropic",
        "description": "Get metadata for a specific model id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model_id": {
                    "type": "string",
                    "description": "Model id (e.g. claude-opus-4-7).",
                },
            },
            "required": ["model_id"],
        },
        "required_scopes": ["anthropic:read"],
    },
    {
        "capability_id": "anthropic.create_message",
        "provider": "anthropic",
        "description": (
            "Generate a message completion (non-streaming). Supports tool use, "
            "system prompts, and stop sequences."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop(
                    "Claude model id (e.g. claude-opus-4-7, claude-sonnet-4-6, "
                    "claude-haiku-4-5-20251001)."
                ),
                "messages": {
                    "type": "array",
                    "description": (
                        "Messages as [{role, content, ...}]. ``content`` is "
                        "free text or a multimodal/tool-block array."
                    ),
                    "items": {"type": "object"},
                },
                "max_tokens": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum tokens to generate. Primary cost lever. Required by Anthropic.",
                },
                "system": {
                    "description": "System prompt. String or array of content blocks.",
                },
                "temperature": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Sampling temperature (0-1).",
                },
                "top_p": {"type": "number", "minimum": 0, "maximum": 1},
                "top_k": {"type": "integer", "minimum": 0},
                "tools": {
                    "type": "array",
                    "description": (
                        "Tool definitions for tool use. Each tool is a "
                        "schema-shaped object; per-tool shape varies and is "
                        "not encoded here. Tool execution happens upstream of "
                        "this connector."
                    ),
                    "items": {"type": "object"},
                },
                "tool_choice": {
                    "type": "object",
                    "description": (
                        "How the model selects tools. Object form, e.g. "
                        "{type: 'auto'} | {type: 'any'} | {type: 'tool', name: '...'}."
                    ),
                },
                "stop_sequences": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Sequences that halt generation.",
                },
                "metadata": {
                    "type": "object",
                    "description": "Free-form metadata (e.g. {user_id}).",
                },
            },
            "required": ["model", "messages", "max_tokens"],
        },
        "required_scopes": ["anthropic:messages"],
        "scope_options": [
            {
                "scope": "anthropic:messages",
                "label": "Generate messages (token costs apply)",
                "default": True,
            },
        ],
    },
    {
        "capability_id": "anthropic.count_tokens",
        "provider": "anthropic",
        "description": (
            "Count tokens for a prospective message without generating. Same "
            "shape as create_message but returns only the token count."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "model": _model_prop("Claude model id (tokeniser varies by model)."),
                "messages": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Messages array (same shape as create_message).",
                },
                "system": {
                    "description": "System prompt. String or content blocks.",
                },
                "tools": {"type": "array", "items": {"type": "object"}},
                "tool_choice": {"type": "object"},
            },
            "required": ["model", "messages"],
        },
        "required_scopes": ["anthropic:read"],
    },
    {
        "capability_id": "anthropic.create_message_batch",
        "provider": "anthropic",
        "description": (
            "Submit a batch of message requests for async processing (24h SLA, "
            "50% discount). Each batch entry is a full create_message body."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "requests": {
                    "type": "array",
                    "description": (
                        "Array of {custom_id, params} entries. ``params`` carries "
                        "the same shape as create_message (model, messages, max_tokens, ...)."
                    ),
                    "items": {"type": "object"},
                },
            },
            "required": ["requests"],
        },
        "required_scopes": ["anthropic:batch"],
        "scope_options": [
            {
                "scope": "anthropic:batch",
                "label": "Submit batch messages (24h async; deny by default)",
                "default": False,
            },
        ],
    },
    {
        "capability_id": "anthropic.get_message_batch",
        "provider": "anthropic",
        "description": "Get status / results for a previously submitted batch",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "batch_id": {
                    "type": "string",
                    "description": "Batch id returned by create_message_batch.",
                    "x-enum-from": "anthropic.list_message_batches",
                    "x-enum-value-path": "$.batches[*].id",
                    "x-enum-label-path": "$.batches[*].id",
                },
            },
            "required": ["batch_id"],
        },
        "required_scopes": ["anthropic:batch"],
    },
]


def _ref(description: str, source: str, list_key: str, label: str = "id"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": f"anthropic.{source}",
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
    }


def _str(description: str):
    return {"type": "string", "description": description}


def _obj(description: str):
    return {"type": "object", "description": description}


def _arr(description: str):
    return {"type": "array", "items": {"type": "object"}, "description": description}


def _bool(description: str):
    return {"type": "boolean", "description": description}


def _limit(maximum: int):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "description": f"Page size (1-{maximum}).",
    }


_PAGE_CURSOR = _str("Pagination cursor from next_page in a previous list response.")
_INCLUDE_ARCHIVED = _bool("Include archived items. Defaults to false.")
_METADATA = _obj("Free-form string key/value metadata.")
_CREATED_GTE = _str("Only items created at or after this RFC 3339 time.")
_CREATED_LTE = _str("Only items created at or before this RFC 3339 time.")
_CREATED_GT = _str("Only items created after this RFC 3339 time.")
_CREATED_LT = _str("Only items created before this RFC 3339 time.")


def _paged(maximum: int = 100, **extra):
    return {"limit": _limit(maximum), "page": _PAGE_CURSOR, **extra}


_BATCH_ID = _ref(
    "Batch id from list_message_batches.", "list_message_batches", "batches"
)
_FILE_ID = _ref("File id from list_files.", "list_files", "files", "filename")
_SKILL_ID = _ref("Skill id from list_skills.", "list_skills", "skills", "display_name")
_SKILL_VERSION = _str("Skill version id from list_skill_versions, or latest.")
_AGENT_ID = _ref("Agent id from list_agents.", "list_agents", "agents", "name")
_ENVIRONMENT_ID = _ref(
    "Environment id from list_environments.",
    "list_environments",
    "environments",
    "name",
)
_SESSION_ID = _ref(
    "Session id from list_sessions.", "list_sessions", "sessions", "title"
)
_THREAD_ID = _str("Thread id from list_session_threads.")
_RESOURCE_ID = _str("Resource id from list_session_resources.")
_DEPLOYMENT_ID = _ref(
    "Deployment id from list_deployments.", "list_deployments", "deployments", "name"
)
_WORK_ID = _str("Work item id from list_environment_work.")
_DREAM_ID = _ref("Dream id from list_dreams.", "list_dreams", "dreams")
_TUNNEL_ID = _ref(
    "Tunnel id from list_tunnels.", "list_tunnels", "tunnels", "display_name"
)
_CERTIFICATE_ID = _str("Certificate id (tcrt_...) from list_tunnel_certificates.")
_USER_PROFILE_ID = _ref(
    "User profile id from list_user_profiles.",
    "list_user_profiles",
    "user_profiles",
    "name",
)
_VAULT_ID = _ref("Vault id from list_vaults.", "list_vaults", "vaults", "display_name")
_CREDENTIAL_ID = _str("Credential id from list_vault_credentials.")
_MEMORY_STORE_ID = _ref(
    "Memory store id from list_memory_stores.",
    "list_memory_stores",
    "memory_stores",
    "name",
)
_MEMORY_ID = _str("Memory id (mem_...) from list_memories.")
_MEMORY_VERSION_ID = _str("Memory version id (memver_...) from list_memory_versions.")
_VIEW = {
    "type": "string",
    "enum": ["basic", "full"],
    "description": "basic omits memory content; full includes it.",
}


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    scope: str,
    required: tuple = (),
    destructive: bool = False,
):
    cap = {
        "capability_id": f"anthropic.{capability_id}",
        "provider": "anthropic",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties},
        "required_scopes": [scope],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


_READ = "anthropic:read"
_BATCH = "anthropic:batch"
_FILES = "anthropic:files"
_FILES_READ = "anthropic:files_read"
_SKILLS = "anthropic:skills"
_AGENTS_READ = "anthropic:agents_read"
_AGENTS = "anthropic:agents"
_SESSIONS = "anthropic:sessions"
_TUNNELS = "anthropic:tunnels"
_USER_PROFILES = "anthropic:user_profiles"


def _str_array(description: str, enum: tuple = ()):
    items: dict = {"type": "string"}
    if enum:
        items["enum"] = list(enum)
    return {"type": "array", "items": items, "description": description}


_COUNT_TOKENS_EXTRA_PROPS = {
    "thinking": _obj(
        "Thinking config, e.g. {type: adaptive} or {type: enabled, budget_tokens}."
    ),
    "output_config": _obj(
        "Output config as {effort, format: {type: json_schema, schema}}."
    ),
    "cache_control": _obj(
        "Top-level prompt cache marker, e.g. {type: ephemeral, ttl: 1h}."
    ),
    "context_management": _obj(
        "Context editing config. Needs the context-management beta."
    ),
    "mcp_servers": _arr(
        "Remote MCP servers as [{type: url, name, url}]. Needs an MCP client beta."
    ),
    "speed": {
        "type": "string",
        "enum": ["standard", "fast"],
        "description": "Inference speed mode. Some models need the fast-mode beta.",
    },
    "betas": _str_array("Beta header values to send, e.g. context-1m-2025-08-07."),
    "user_profile_id": _str(
        "User profile id from list_user_profiles to attribute the request to."
    ),
}
_MESSAGE_EXTRA_PROPS = {
    **_COUNT_TOKENS_EXTRA_PROPS,
    "container": {
        "description": "Container id to reuse, or {id, skills} to load skills."
    },
    "diagnostics": _obj(
        "Cache diagnostics as {previous_message_id} from an earlier response."
    ),
    "inference_geo": _str(
        "Inference region. Defaults to the workspace default_inference_geo."
    ),
    "service_tier": {
        "type": "string",
        "enum": ["auto", "standard_only"],
        "description": "auto uses priority capacity when available; standard_only never does.",
    },
}

_AGENT_PROPS = {
    "name": _str("Agent name, 1-256 characters."),
    "model": {
        "description": "Model id string, or {id, speed, effort, inference_geo} object.",
    },
    "description": _str("Agent description, up to 2048 characters."),
    "system": _str("System prompt for the agent."),
    "tools": _arr("Toolsets and custom tools, e.g. [{type: agent_toolset_20260401}]."),
    "skills": _arr("Skills as [{type: anthropic|custom, skill_id, version}]."),
    "mcp_servers": _arr("MCP servers as [{type: url, name, url}]."),
    "multiagent": _obj("Multiagent config, e.g. {type: multiagent_20261001, ...}."),
    "execution_identity": _obj(
        "Run principal: {type: service_account} or {type: aws_role, role_arn}."
    ),
    "metadata": _METADATA,
}
_ENVIRONMENT_PROPS = {
    "name": _str("Shown in the Console and list_environments; 1-256 characters."),
    "description": _str("What the environment is for; up to 1024 characters."),
    "config": _obj("Config as {type: cloud|self_hosted, networking, packages}."),
    "scope": {
        "type": "string",
        "enum": ["organization", "account"],
        "description": "Visibility. API organizations accept only organization.",
    },
    "metadata": _METADATA,
}
_DEPLOYMENT_PROPS = {
    "name": _str("Shown in the Console and list_deployments; 1-256 characters."),
    "description": _str("What the deployment does; up to 2048 characters."),
    "agent": {
        "description": "Agent id from list_agents, or an {type: agent, id, version} object.",
    },
    "environment_id": _ENVIRONMENT_ID,
    "schedule": _obj(
        "Cron schedule as {type: cron, expression, timezone}. Omit for manual-only runs."
    ),
    "initial_events": _arr("Events sent to each fired session, e.g. user.message."),
    "resources": _arr("Resources attached to each fired session."),
    "vault_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Vault ids from list_vaults attached to each fired session.",
    },
    "budget": _obj("Per-session spend cap as {type: limit, max_list_cost}."),
    "metadata": _METADATA,
}
_VAULT_PROPS = {
    "display_name": _str("Human-readable vault name."),
    "metadata": _METADATA,
}
_CREDENTIAL_PROPS = {
    "display_name": _str("Human-readable credential name."),
    "auth": _obj("Auth block: mcp_oauth, static_bearer, or environment_variable."),
    "metadata": _METADATA,
}
_MEMORY_STORE_PROPS = {
    "name": _str("Sets the /mnt/memory/ folder name in sessions; 1-255 characters."),
    "description": _str(
        "Added to the agent system prompt when attached; up to 1024 characters."
    ),
    "metadata": _METADATA,
}

CAPABILITIES += [
    # ── Message Batches ───────────────────────────────────────────
    _cap(
        "list_message_batches",
        "List message batches in the workspace, newest first",
        {
            "limit": _limit(1000),
            "before_id": _str(
                "Cursor: first_id of the current page, for the previous page."
            ),
            "after_id": _str("Cursor: last_id of the current page, for the next page."),
        },
        _BATCH,
    ),
    _cap(
        "get_message_batch_results",
        "Get per-request results of an ended batch",
        {
            "batch_id": _BATCH_ID,
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10000,
                "description": "Max result lines to return (default 1000). Output also stops at 10 MB.",
            },
        },
        _BATCH,
        required=("batch_id",),
    ),
    _cap(
        "cancel_message_batch",
        "Cancel a batch that is still processing",
        {"batch_id": _BATCH_ID},
        _BATCH,
        required=("batch_id",),
        destructive=True,
    ),
    _cap(
        "delete_message_batch",
        "Delete an ended batch and its results",
        {"batch_id": _BATCH_ID},
        _BATCH,
        required=("batch_id",),
        destructive=True,
    ),
    # ── Files ─────────────────────────────────────────────────────
    _cap(
        "list_files",
        "List files uploaded to the workspace",
        {
            "limit": _limit(1000),
            "page": _PAGE_CURSOR,
            "ids": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 100,
                "description": "Only return these file ids. Cannot be combined with page or limit.",
            },
            "scope_id": _str(
                "Only files written by this session id, from list_sessions."
            ),
        },
        _FILES_READ,
    ),
    _cap(
        "get_file",
        "Get metadata for one file",
        {"file_id": _FILE_ID},
        _FILES_READ,
        required=("file_id",),
    ),
    _cap(
        "download_file",
        "Download a downloadable file as base64 (10 MB cap)",
        {"file_id": _FILE_ID},
        _FILES_READ,
        required=("file_id",),
    ),
    _cap(
        "upload_file",
        "Upload a file for use in messages, skills, or sessions",
        {
            "filename": _str("File name stored with the upload."),
            "file_base64": _str("Base64-encoded file bytes."),
            "mime_type": _str("MIME type of the file, e.g. application/pdf."),
            "expires_in_seconds": {
                "type": "integer",
                "minimum": 3600,
                "maximum": 7776000,
                "description": "Seconds until the file expires (3600-7776000).",
            },
        },
        _FILES,
        required=("filename", "file_base64"),
        destructive=True,
    ),
    _cap(
        "delete_file",
        "Delete an uploaded file",
        {"file_id": _FILE_ID},
        _FILES,
        required=("file_id",),
        destructive=True,
    ),
    # ── Skills ────────────────────────────────────────────────────
    _cap(
        "list_skills",
        "List custom and Anthropic skills",
        _paged(
            1000,
            source={
                "type": "string",
                "enum": ["custom", "anthropic"],
                "description": "Only skills from this source.",
            },
        ),
        _FILES_READ,
    ),
    _cap(
        "get_skill",
        "Get one skill",
        {"skill_id": _SKILL_ID},
        _FILES_READ,
        required=("skill_id",),
    ),
    _cap(
        "list_skill_versions",
        "List versions of a skill",
        _paged(1000, skill_id=_SKILL_ID),
        _FILES_READ,
        required=("skill_id",),
    ),
    _cap(
        "get_skill_version",
        "Get one version of a skill",
        {"skill_id": _SKILL_ID, "version": _SKILL_VERSION},
        _FILES_READ,
        required=("skill_id", "version"),
    ),
    _cap(
        "download_skill_version",
        "Download a skill version as a base64 zip archive (up to 10 MB)",
        {
            "skill_id": _SKILL_ID,
            "version": _str("Skill version id from list_skill_versions."),
        },
        _FILES_READ,
        required=("skill_id", "version"),
    ),
    _cap(
        "create_skill",
        "Create a custom skill from uploaded files including SKILL.md",
        {
            "files": {
                "type": "array",
                "description": "Files as [{path, content_base64}]; paths share one top folder.",
                "items": {
                    "type": "object",
                    "properties": {
                        "path": _str("Path inside the skill, e.g. my_skill/SKILL.md."),
                        "content_base64": _str("Base64-encoded file bytes."),
                    },
                    "required": ["path", "content_base64"],
                },
            },
            "display_name": _str(
                "Skill label, up to 255 characters. Defaults to SKILL.md name."
            ),
        },
        _SKILLS,
        required=("files",),
        destructive=True,
    ),
    _cap(
        "create_skill_version",
        "Upload a full new version of a custom skill",
        {
            "skill_id": _SKILL_ID,
            "files": {
                "type": "array",
                "description": "All files of the version as [{path, content_base64}].",
                "items": {
                    "type": "object",
                    "properties": {
                        "path": _str("Path inside the skill, e.g. my_skill/SKILL.md."),
                        "content_base64": _str("Base64-encoded file bytes."),
                    },
                    "required": ["path", "content_base64"],
                },
            },
        },
        _SKILLS,
        required=("skill_id", "files"),
        destructive=True,
    ),
    _cap(
        "delete_skill",
        "Delete a custom skill and all its versions",
        {"skill_id": _SKILL_ID},
        _SKILLS,
        required=("skill_id",),
        destructive=True,
    ),
    _cap(
        "delete_skill_version",
        "Delete one version of a custom skill",
        {"skill_id": _SKILL_ID, "version": _SKILL_VERSION},
        _SKILLS,
        required=("skill_id", "version"),
        destructive=True,
    ),
    # ── Managed Agents: agents ────────────────────────────────────
    _cap(
        "list_agents",
        "List managed agents",
        _paged(
            100,
            include_archived=_INCLUDE_ARCHIVED,
            created_at_gte=_CREATED_GTE,
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_agent",
        "Get a managed agent configuration",
        {
            "agent_id": _AGENT_ID,
            "version": {
                "type": "integer",
                "minimum": 1,
                "description": "Agent version from list_agent_versions. Omit for the latest.",
            },
        },
        _AGENTS_READ,
        required=("agent_id",),
    ),
    _cap(
        "list_agent_versions",
        "List saved versions of a managed agent",
        _paged(100, agent_id=_AGENT_ID),
        _AGENTS_READ,
        required=("agent_id",),
    ),
    _cap(
        "create_agent",
        "Create a saved managed agent configuration",
        _AGENT_PROPS,
        _AGENTS,
        required=("name", "model"),
        destructive=True,
    ),
    _cap(
        "update_agent",
        "Update a managed agent, creating a new version",
        {
            "agent_id": _AGENT_ID,
            "version": {
                "type": "integer",
                "minimum": 1,
                "description": "Current version from get_agent; a mismatch fails with 409.",
            },
            **_AGENT_PROPS,
        },
        _AGENTS,
        required=("agent_id",),
        destructive=True,
    ),
    _cap(
        "archive_agent",
        "Archive a managed agent permanently",
        {"agent_id": _AGENT_ID},
        _AGENTS,
        required=("agent_id",),
        destructive=True,
    ),
    # ── Managed Agents: environments ──────────────────────────────
    _cap(
        "list_environments",
        "List managed agent environments",
        _paged(1000, include_archived=_INCLUDE_ARCHIVED),
        _AGENTS_READ,
    ),
    _cap(
        "get_environment",
        "Get one environment",
        {"environment_id": _ENVIRONMENT_ID},
        _AGENTS_READ,
        required=("environment_id",),
    ),
    _cap(
        "get_environment_work_stats",
        "Get work queue stats for a self-hosted environment",
        {"environment_id": _ENVIRONMENT_ID},
        _AGENTS_READ,
        required=("environment_id",),
    ),
    _cap(
        "create_environment",
        "Create an environment that hosts agent sessions",
        _ENVIRONMENT_PROPS,
        _AGENTS,
        required=("name",),
        destructive=True,
    ),
    _cap(
        "update_environment",
        "Update an environment",
        {"environment_id": _ENVIRONMENT_ID, **_ENVIRONMENT_PROPS},
        _AGENTS,
        required=("environment_id",),
        destructive=True,
    ),
    _cap(
        "delete_environment",
        "Delete an environment",
        {"environment_id": _ENVIRONMENT_ID},
        _AGENTS,
        required=("environment_id",),
        destructive=True,
    ),
    _cap(
        "archive_environment",
        "Archive an environment permanently",
        {"environment_id": _ENVIRONMENT_ID},
        _AGENTS,
        required=("environment_id",),
        destructive=True,
    ),
    _cap(
        "stop_environment_work",
        "Stop a claimed work item in a self-hosted environment",
        {
            "environment_id": _ENVIRONMENT_ID,
            "work_id": _str("Work item id claimed by the self-hosted worker."),
            "force": _bool("Stop at once without a graceful shutdown."),
        },
        _AGENTS,
        required=("environment_id", "work_id"),
        destructive=True,
    ),
    _cap(
        "list_environment_work",
        "List work items queued in a self-hosted environment",
        _paged(1000, environment_id=_ENVIRONMENT_ID),
        _AGENTS_READ,
        required=("environment_id",),
    ),
    _cap(
        "get_environment_work",
        "Get one work item of a self-hosted environment",
        {"environment_id": _ENVIRONMENT_ID, "work_id": _WORK_ID},
        _AGENTS_READ,
        required=("environment_id", "work_id"),
    ),
    _cap(
        "update_environment_work",
        "Update the metadata of a self-hosted work item",
        {
            "environment_id": _ENVIRONMENT_ID,
            "work_id": _WORK_ID,
            "metadata": _obj("Metadata patch. A null value deletes that key."),
        },
        _AGENTS,
        required=("environment_id", "work_id", "metadata"),
        destructive=True,
    ),
    # ── Managed Agents: sessions ──────────────────────────────────
    _cap(
        "list_sessions",
        "List managed agent sessions",
        _paged(
            100,
            order={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort by created_at. Defaults to desc.",
            },
            agent_id=_AGENT_ID,
            agent_version={
                "type": "integer",
                "minimum": 1,
                "description": "Only sessions on this agent version. Needs agent_id.",
            },
            deployment_id=_DEPLOYMENT_ID,
            memory_store_id=_MEMORY_STORE_ID,
            include_archived=_INCLUDE_ARCHIVED,
            statuses={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["rescheduling", "running", "idle", "terminated"],
                },
                "description": "Only sessions in any of these statuses.",
            },
            created_at_gt=_str("Only sessions created after this RFC 3339 time."),
            created_at_gte=_CREATED_GTE,
            created_at_lt=_str("Only sessions created before this RFC 3339 time."),
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_session",
        "Get a session with status, usage, and resources",
        {"session_id": _SESSION_ID},
        _AGENTS_READ,
        required=("session_id",),
    ),
    _cap(
        "list_session_events",
        "List past events of a session",
        _paged(
            100,
            session_id=_SESSION_ID,
            order={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction of events.",
            },
            types=_str_array(
                "Only events of these types, e.g. user.message, agent.tool_use."
            ),
            created_at_gt=_CREATED_GT,
            created_at_gte=_CREATED_GTE,
            created_at_lt=_CREATED_LT,
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
        required=("session_id",),
    ),
    _cap(
        "list_session_threads",
        "List threads of a multiagent session",
        _paged(
            1000,
            session_id=_SESSION_ID,
            statuses=_str_array(
                "Only threads in any of these statuses.",
                ("running", "idle", "rescheduling", "terminated"),
            ),
        ),
        _AGENTS_READ,
        required=("session_id",),
    ),
    _cap(
        "get_session_thread",
        "Get one session thread",
        {"session_id": _SESSION_ID, "thread_id": _THREAD_ID},
        _AGENTS_READ,
        required=("session_id", "thread_id"),
    ),
    _cap(
        "list_session_thread_events",
        "List past events of one session thread",
        _paged(100, session_id=_SESSION_ID, thread_id=_THREAD_ID),
        _AGENTS_READ,
        required=("session_id", "thread_id"),
    ),
    _cap(
        "list_session_resources",
        "List files and repositories attached to a session",
        _paged(1000, session_id=_SESSION_ID),
        _AGENTS_READ,
        required=("session_id",),
    ),
    _cap(
        "get_session_resource",
        "Get one resource attached to a session",
        {"session_id": _SESSION_ID, "resource_id": _RESOURCE_ID},
        _AGENTS_READ,
        required=("session_id", "resource_id"),
    ),
    _cap(
        "create_session",
        "Start a managed agent session (model and runtime costs apply)",
        {
            "agent": {
                "description": "Agent id from list_agents, or an {type: agent, id, version} object.",
            },
            "environment_id": _ENVIRONMENT_ID,
            "title": _str(
                "Shown in the Console and list_sessions; up to 500 characters."
            ),
            "resources": _arr(
                "Resources to mount: file, github_repository, or memory_store."
            ),
            "initial_events": _arr(
                "Up to 50 user.message or user.define_outcome events."
            ),
            "vault_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Vault ids from list_vaults whose credentials the session uses.",
            },
            "budget": _obj(
                "Spend cap as {type: limit, max_list_cost: {amount, currency}}."
            ),
            "metadata": _METADATA,
        },
        _SESSIONS,
        required=("agent", "environment_id"),
        destructive=True,
    ),
    _cap(
        "update_session",
        "Update a session title, metadata, agent tools, or budget",
        {
            "session_id": _SESSION_ID,
            "title": _str(
                "Replaces the title shown in list_sessions; 1-500 characters."
            ),
            "metadata": _METADATA,
            "agent": _obj(
                "Session-local tools or mcp_servers override. Session must be idle."
            ),
            "budget": _obj("New spend cap as {type: limit, max_list_cost}."),
            "vault_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Vault ids from list_vaults that replace the session vaults.",
            },
        },
        _SESSIONS,
        required=("session_id",),
        destructive=True,
    ),
    _cap(
        "send_session_events",
        "Send user messages, tool results, or interrupts to a session",
        {
            "session_id": _SESSION_ID,
            "events": _arr("Events, e.g. [{type: user.message, content: [...]}]."),
        },
        _SESSIONS,
        required=("session_id", "events"),
        destructive=True,
    ),
    _cap(
        "archive_session",
        "Archive a session",
        {"session_id": _SESSION_ID},
        _SESSIONS,
        required=("session_id",),
        destructive=True,
    ),
    _cap(
        "delete_session",
        "Delete a session",
        {"session_id": _SESSION_ID},
        _SESSIONS,
        required=("session_id",),
        destructive=True,
    ),
    _cap(
        "archive_session_thread",
        "Archive a thread in a multiagent session",
        {"session_id": _SESSION_ID, "thread_id": _THREAD_ID},
        _SESSIONS,
        required=("session_id", "thread_id"),
        destructive=True,
    ),
    _cap(
        "add_session_resource",
        "Attach a file to a session",
        {
            "session_id": _SESSION_ID,
            "type": {
                "type": "string",
                "enum": ["file"],
                "description": "Kind of resource to attach. Only file is accepted here.",
            },
            "file_id": _FILE_ID,
            "mount_path": _str("Path in the session container to mount at."),
        },
        _SESSIONS,
        required=("session_id", "type", "file_id"),
        destructive=True,
    ),
    _cap(
        "update_session_resource",
        "Rotate the token of a session repository resource",
        {
            "session_id": _SESSION_ID,
            "resource_id": _RESOURCE_ID,
            "authorization_token": _str(
                "New GitHub token for the repository. Never returned."
            ),
        },
        _SESSIONS,
        required=("session_id", "resource_id", "authorization_token"),
        destructive=True,
    ),
    _cap(
        "delete_session_resource",
        "Remove a resource from a session",
        {"session_id": _SESSION_ID, "resource_id": _RESOURCE_ID},
        _SESSIONS,
        required=("session_id", "resource_id"),
        destructive=True,
    ),
    # ── Managed Agents: deployments ───────────────────────────────
    _cap(
        "list_deployments",
        "List scheduled deployments",
        _paged(
            100,
            agent_id=_AGENT_ID,
            status={
                "type": "string",
                "enum": ["active", "paused"],
                "description": "Only deployments in this status. Cannot combine with include_archived.",
            },
            include_archived=_INCLUDE_ARCHIVED,
            created_at_gte=_CREATED_GTE,
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_deployment",
        "Get one scheduled deployment with its upcoming run times",
        {"deployment_id": _DEPLOYMENT_ID},
        _AGENTS_READ,
        required=("deployment_id",),
    ),
    _cap(
        "list_deployment_runs",
        "List deployment runs, for one deployment or across all of them",
        _paged(
            1000,
            deployment_id=_DEPLOYMENT_ID,
            has_error=_bool(
                "true for runs that failed to start a session, false for ones that started."
            ),
            trigger_type={
                "type": "string",
                "enum": ["schedule", "manual"],
                "description": "Only runs fired by the cron schedule or started manually.",
            },
            created_at_gt=_CREATED_GT,
            created_at_gte=_CREATED_GTE,
            created_at_lt=_CREATED_LT,
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_deployment_run",
        "Get one deployment run",
        {
            "deployment_run_id": _str(
                "Deployment run id (drun_...) from list_deployment_runs."
            )
        },
        _AGENTS_READ,
        required=("deployment_run_id",),
    ),
    _cap(
        "create_deployment",
        "Create a deployment that starts agent sessions on a schedule or on demand",
        _DEPLOYMENT_PROPS,
        _AGENTS,
        required=("name", "agent", "environment_id", "initial_events"),
        destructive=True,
    ),
    _cap(
        "update_deployment",
        "Update a scheduled deployment",
        {"deployment_id": _DEPLOYMENT_ID, **_DEPLOYMENT_PROPS},
        _AGENTS,
        required=("deployment_id",),
        destructive=True,
    ),
    _cap(
        "pause_deployment",
        "Pause scheduled runs of a deployment",
        {"deployment_id": _DEPLOYMENT_ID},
        _AGENTS,
        required=("deployment_id",),
        destructive=True,
    ),
    _cap(
        "unpause_deployment",
        "Resume scheduled runs of a deployment",
        {"deployment_id": _DEPLOYMENT_ID},
        _AGENTS,
        required=("deployment_id",),
        destructive=True,
    ),
    _cap(
        "run_deployment",
        "Trigger a deployment run now (starts a session)",
        {"deployment_id": _DEPLOYMENT_ID},
        _AGENTS,
        required=("deployment_id",),
        destructive=True,
    ),
    _cap(
        "archive_deployment",
        "Archive a deployment permanently",
        {"deployment_id": _DEPLOYMENT_ID},
        _AGENTS,
        required=("deployment_id",),
        destructive=True,
    ),
    # ── Managed Agents: vaults ────────────────────────────────────
    _cap(
        "list_vaults",
        "List credential vaults",
        _paged(100, include_archived=_INCLUDE_ARCHIVED),
        _AGENTS_READ,
    ),
    _cap(
        "get_vault",
        "Get one vault",
        {"vault_id": _VAULT_ID},
        _AGENTS_READ,
        required=("vault_id",),
    ),
    _cap(
        "list_vault_credentials",
        "List credential metadata in a vault (secrets are never returned)",
        _paged(100, vault_id=_VAULT_ID, include_archived=_INCLUDE_ARCHIVED),
        _AGENTS_READ,
        required=("vault_id",),
    ),
    _cap(
        "get_vault_credential",
        "Get credential metadata (secrets are never returned)",
        {"vault_id": _VAULT_ID, "credential_id": _CREDENTIAL_ID},
        _AGENTS_READ,
        required=("vault_id", "credential_id"),
    ),
    _cap(
        "create_vault",
        "Create a credential vault",
        _VAULT_PROPS,
        _AGENTS,
        required=("display_name",),
        destructive=True,
    ),
    _cap(
        "update_vault",
        "Update a vault",
        {"vault_id": _VAULT_ID, **_VAULT_PROPS},
        _AGENTS,
        required=("vault_id",),
        destructive=True,
    ),
    _cap(
        "archive_vault",
        "Archive a vault",
        {"vault_id": _VAULT_ID},
        _AGENTS,
        required=("vault_id",),
        destructive=True,
    ),
    _cap(
        "delete_vault",
        "Delete a vault",
        {"vault_id": _VAULT_ID},
        _AGENTS,
        required=("vault_id",),
        destructive=True,
    ),
    _cap(
        "create_vault_credential",
        "Store a credential in a vault",
        {"vault_id": _VAULT_ID, **_CREDENTIAL_PROPS},
        _AGENTS,
        required=("vault_id", "auth"),
        destructive=True,
    ),
    _cap(
        "update_vault_credential",
        "Update a credential secret or name",
        {"vault_id": _VAULT_ID, "credential_id": _CREDENTIAL_ID, **_CREDENTIAL_PROPS},
        _AGENTS,
        required=("vault_id", "credential_id"),
        destructive=True,
    ),
    _cap(
        "validate_vault_credential",
        "Check that an MCP OAuth credential can reach its server",
        {"vault_id": _VAULT_ID, "credential_id": _CREDENTIAL_ID},
        _AGENTS,
        required=("vault_id", "credential_id"),
        destructive=True,
    ),
    _cap(
        "archive_vault_credential",
        "Archive a credential and purge its secret",
        {"vault_id": _VAULT_ID, "credential_id": _CREDENTIAL_ID},
        _AGENTS,
        required=("vault_id", "credential_id"),
        destructive=True,
    ),
    _cap(
        "delete_vault_credential",
        "Delete a credential",
        {"vault_id": _VAULT_ID, "credential_id": _CREDENTIAL_ID},
        _AGENTS,
        required=("vault_id", "credential_id"),
        destructive=True,
    ),
    # ── Managed Agents: memory stores ─────────────────────────────
    _cap(
        "list_memory_stores",
        "List agent memory stores",
        _paged(
            100,
            include_archived=_INCLUDE_ARCHIVED,
            created_at_gte=_CREATED_GTE,
            created_at_lte=_CREATED_LTE,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_memory_store",
        "Get one memory store",
        {"memory_store_id": _MEMORY_STORE_ID},
        _AGENTS_READ,
        required=("memory_store_id",),
    ),
    _cap(
        "list_memories",
        "List memories and path prefixes in a memory store",
        _paged(
            100,
            memory_store_id=_MEMORY_STORE_ID,
            path_prefix=_str("Only memories under this path, e.g. /notes/."),
            depth={
                "type": "integer",
                "minimum": 0,
                "description": "How many path levels below path_prefix to list.",
            },
            view=_VIEW,
        ),
        _AGENTS_READ,
        required=("memory_store_id",),
    ),
    _cap(
        "get_memory",
        "Read one memory",
        {"memory_store_id": _MEMORY_STORE_ID, "memory_id": _MEMORY_ID, "view": _VIEW},
        _AGENTS_READ,
        required=("memory_store_id", "memory_id"),
    ),
    _cap(
        "list_memory_versions",
        "List the change history of a memory store, newest first",
        _paged(
            100,
            memory_store_id=_MEMORY_STORE_ID,
            memory_id=_MEMORY_ID,
            operation={
                "type": "string",
                "enum": ["created", "modified", "deleted"],
                "description": "Only versions from this kind of change.",
            },
            session_id=_SESSION_ID,
            api_key_id=_str("Only versions written with this API key id."),
            service_account_id=_str(
                "Only versions written by this service account id (svac_...)."
            ),
            created_at_gte=_CREATED_GTE,
            created_at_lte=_CREATED_LTE,
            view={
                **_VIEW,
                "description": "full includes content and caps limit at 20.",
            },
        ),
        _AGENTS_READ,
        required=("memory_store_id",),
    ),
    _cap(
        "get_memory_version",
        "Get one memory version with its content",
        {"memory_store_id": _MEMORY_STORE_ID, "version_id": _MEMORY_VERSION_ID},
        _AGENTS_READ,
        required=("memory_store_id", "version_id"),
    ),
    _cap(
        "create_memory_store",
        "Create a memory store that persists across sessions",
        _MEMORY_STORE_PROPS,
        _AGENTS,
        required=("name",),
        destructive=True,
    ),
    _cap(
        "update_memory_store",
        "Update a memory store",
        {"memory_store_id": _MEMORY_STORE_ID, **_MEMORY_STORE_PROPS},
        _AGENTS,
        required=("memory_store_id",),
        destructive=True,
    ),
    _cap(
        "archive_memory_store",
        "Archive a memory store permanently",
        {"memory_store_id": _MEMORY_STORE_ID},
        _AGENTS,
        required=("memory_store_id",),
        destructive=True,
    ),
    _cap(
        "delete_memory_store",
        "Delete a memory store",
        {"memory_store_id": _MEMORY_STORE_ID},
        _AGENTS,
        required=("memory_store_id",),
        destructive=True,
    ),
    _cap(
        "create_memory",
        "Create a memory at a path in a memory store",
        {
            "memory_store_id": _MEMORY_STORE_ID,
            "path": _str("Memory path, e.g. /notes/customer.md. Must be unused."),
            "content": _str("Memory text, up to 100 KB."),
            "view": _VIEW,
        },
        _AGENTS,
        required=("memory_store_id", "path", "content"),
        destructive=True,
    ),
    _cap(
        "update_memory",
        "Change the content or path of a memory",
        {
            "memory_store_id": _MEMORY_STORE_ID,
            "memory_id": _MEMORY_ID,
            "content": _str("New memory text, up to 100 KB."),
            "path": _str(
                "Renames the memory, e.g. /notes/new.md. Omit to keep the path."
            ),
            "precondition": _obj("Guard as {type: content_sha256, content_sha256}."),
            "view": _VIEW,
        },
        _AGENTS,
        required=("memory_store_id", "memory_id"),
        destructive=True,
    ),
    _cap(
        "delete_memory",
        "Delete a memory",
        {
            "memory_store_id": _MEMORY_STORE_ID,
            "memory_id": _MEMORY_ID,
            "expected_content_sha256": _str(
                "Only delete if content still has this SHA-256 hash."
            ),
        },
        _AGENTS,
        required=("memory_store_id", "memory_id"),
        destructive=True,
    ),
    _cap(
        "redact_memory_version",
        "Clear the content of a memory version, keeping its audit fields",
        {"memory_store_id": _MEMORY_STORE_ID, "version_id": _MEMORY_VERSION_ID},
        _AGENTS,
        required=("memory_store_id", "version_id"),
        destructive=True,
    ),
]

_DREAM_STATUSES = ("pending", "running", "completed", "failed", "canceled")
_USER_PROFILE_PROPS = {
    "name": _str("Real-world name of the company or person the profile represents."),
    "access_type": {
        "type": "string",
        "enum": ["application", "passthrough"],
        "description": "application is an end-user of your product; passthrough is a resold company.",
    },
    "external_user_details": _obj(
        "Details as {account_status, country, email_hash, entity_type, ...}."
    ),
    "metadata": _obj(
        "Up to 16 string key/value pairs. A null value removes a key on update."
    ),
}

CAPABILITIES += [
    # ── Dreams ────────────────────────────────────────────────────
    _cap(
        "list_dreams",
        "List memory store dreams, newest first",
        _paged(
            100,
            include_archived=_INCLUDE_ARCHIVED,
            statuses=_str_array(
                "Only dreams in any of these statuses.", _DREAM_STATUSES
            ),
            created_at_gt=_CREATED_GT,
            created_at_lt=_CREATED_LT,
        ),
        _AGENTS_READ,
    ),
    _cap(
        "get_dream",
        "Get a dream with its status, outputs, and usage",
        {"dream_id": _DREAM_ID},
        _AGENTS_READ,
        required=("dream_id",),
    ),
    _cap(
        "create_dream",
        "Start a dream that reorganizes a memory store from past sessions (model costs apply)",
        {
            "inputs": _arr(
                "One memory_store entry {type, memory_store_id} and one sessions entry."
            ),
            "model": {"description": "Model id string, or {id, speed} object."},
            "instructions": _str(
                "Guidance for how to organize the output, 1-4096 characters."
            ),
            "output_behavior": _obj(
                "{type: create_new} (default) or {type: update_existing}."
            ),
        },
        _SESSIONS,
        required=("inputs", "model"),
        destructive=True,
    ),
    _cap(
        "cancel_dream",
        "Cancel a pending or running dream",
        {"dream_id": _DREAM_ID},
        _AGENTS,
        required=("dream_id",),
        destructive=True,
    ),
    _cap(
        "archive_dream",
        "Archive a finished dream",
        {"dream_id": _DREAM_ID},
        _AGENTS,
        required=("dream_id",),
        destructive=True,
    ),
    # ── MCP tunnels ───────────────────────────────────────────────
    _cap(
        "list_tunnels",
        "List MCP tunnels, newest first",
        _paged(1000, include_archived=_INCLUDE_ARCHIVED),
        _AGENTS_READ,
    ),
    _cap(
        "get_tunnel",
        "Get one MCP tunnel",
        {"tunnel_id": _TUNNEL_ID},
        _AGENTS_READ,
        required=("tunnel_id",),
    ),
    _cap(
        "list_tunnel_certificates",
        "List CA certificates attached to a tunnel",
        _paged(1000, tunnel_id=_TUNNEL_ID, include_archived=_INCLUDE_ARCHIVED),
        _AGENTS_READ,
        required=("tunnel_id",),
    ),
    _cap(
        "get_tunnel_certificate",
        "Get one CA certificate of a tunnel",
        {"tunnel_id": _TUNNEL_ID, "certificate_id": _CERTIFICATE_ID},
        _AGENTS_READ,
        required=("tunnel_id", "certificate_id"),
    ),
    _cap(
        "create_tunnel",
        "Create an MCP tunnel that exposes private MCP servers to agents",
        {"display_name": _str("Tunnel name, 1-255 characters.")},
        _TUNNELS,
        destructive=True,
    ),
    _cap(
        "archive_tunnel",
        "Archive a tunnel permanently and invalidate its token",
        {"tunnel_id": _TUNNEL_ID},
        _TUNNELS,
        required=("tunnel_id",),
        destructive=True,
    ),
    _cap(
        "rotate_tunnel_token",
        "Rotate a tunnel's connector token. The new token is not returned",
        {
            "tunnel_id": _TUNNEL_ID,
            "reason": _str("Reason for the rotation, recorded for audit."),
        },
        _TUNNELS,
        required=("tunnel_id",),
        destructive=True,
    ),
    _cap(
        "create_tunnel_certificate",
        "Attach a CA certificate to a tunnel",
        {
            "tunnel_id": _TUNNEL_ID,
            "ca_certificate_pem": _str(
                "PEM CA certificate with no private key, up to 8 KB."
            ),
        },
        _TUNNELS,
        required=("tunnel_id", "ca_certificate_pem"),
        destructive=True,
    ),
    _cap(
        "archive_tunnel_certificate",
        "Archive a CA certificate of a tunnel",
        {"tunnel_id": _TUNNEL_ID, "certificate_id": _CERTIFICATE_ID},
        _TUNNELS,
        required=("tunnel_id", "certificate_id"),
        destructive=True,
    ),
    # ── User profiles ─────────────────────────────────────────────
    _cap(
        "list_user_profiles",
        "List user profiles for the people and companies your platform serves",
        _paged(
            100,
            order={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort direction. Defaults to desc.",
            },
            order_by={
                "type": "string",
                "enum": ["created_at", "name"],
                "description": "Sort field. Defaults to created_at.",
            },
            enforcement_status=_str_array(
                "Only profiles with any of these enforcement statuses.",
                ("unrestricted", "pending", "restricted", "banned"),
            ),
        ),
        _USER_PROFILES,
    ),
    _cap(
        "get_user_profile",
        "Get one user profile",
        {"user_profile_id": _USER_PROFILE_ID},
        _USER_PROFILES,
        required=("user_profile_id",),
    ),
    _cap(
        "create_user_profile",
        "Create a user profile for an end-user or resold company",
        _USER_PROFILE_PROPS,
        _USER_PROFILES,
        destructive=True,
    ),
    _cap(
        "update_user_profile",
        "Update a user profile",
        {"user_profile_id": _USER_PROFILE_ID, **_USER_PROFILE_PROPS},
        _USER_PROFILES,
        required=("user_profile_id",),
        destructive=True,
    ),
    _cap(
        "delete_user_profile",
        "Delete a user profile",
        {"user_profile_id": _USER_PROFILE_ID},
        _USER_PROFILES,
        required=("user_profile_id",),
        destructive=True,
    ),
    _cap(
        "create_user_profile_action_url",
        "Create a time-limited URL the profile's end-user opens to enroll",
        {
            "user_profile_id": _USER_PROFILE_ID,
            "action": _obj("Action the URL performs, e.g. {type: enroll_end_user}."),
        },
        _USER_PROFILES,
        required=("user_profile_id", "action"),
        destructive=True,
    ),
]


def _extend_message_props(capabilities):
    by_id = {cap["capability_id"]: cap for cap in capabilities}
    by_id["anthropic.create_message"]["parameter_schema"]["properties"].update(
        _MESSAGE_EXTRA_PROPS
    )
    by_id["anthropic.count_tokens"]["parameter_schema"]["properties"].update(
        _COUNT_TOKENS_EXTRA_PROPS
    )


_extend_message_props(CAPABILITIES)


_NEW_SCOPE_OPTIONS = {
    "anthropic.list_files": {
        "scope": _FILES_READ,
        "label": "Read and download files and skills",
        "default": False,
    },
    "anthropic.upload_file": {
        "scope": _FILES,
        "label": "Upload and delete files",
        "default": False,
    },
    "anthropic.create_skill": {
        "scope": _SKILLS,
        "label": "Create and delete custom skills",
        "default": False,
    },
    "anthropic.list_agents": {
        "scope": _AGENTS_READ,
        "label": "Read managed agents, sessions, vaults, memories, dreams, and tunnels",
        "default": False,
    },
    "anthropic.create_agent": {
        "scope": _AGENTS,
        "label": "Manage agents, environments, deployments, vaults, and memory stores",
        "default": False,
    },
    "anthropic.create_session": {
        "scope": _SESSIONS,
        "label": "Run managed agent sessions and dreams (model and runtime costs apply)",
        "default": False,
    },
    "anthropic.create_tunnel": {
        "scope": _TUNNELS,
        "label": "Create, rotate, and archive MCP tunnels",
        "default": False,
    },
    "anthropic.list_user_profiles": {
        "scope": _USER_PROFILES,
        "label": "Read and manage user profiles of your platform's end-users",
        "default": False,
    },
}


def _assign_scope_options(capabilities):
    by_id = {cap["capability_id"]: cap for cap in capabilities}
    for anchor, option in _NEW_SCOPE_OPTIONS.items():
        by_id[anchor].setdefault("scope_options", []).append(dict(option))
    for cap in capabilities:
        for option in cap.get("scope_options", []):
            option["capabilities"] = [
                other["capability_id"]
                for other in capabilities
                if option["scope"] in other["required_scopes"]
            ]


_assign_scope_options(CAPABILITIES)
