# Anthropic Connector Spec

**Provider ID:** `anthropic`
**Category:** `CategoryAI`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary

Claude Messages API as a Constellation connector. Generates non-streaming message completions, counts tokens before generation (cheap prospective costing), enumerates the models the key can reach, and submits async message batches for 24h-SLA / 50%-discount workloads. There are no OAuth scopes — the key holder can hit every endpoint their plan enables, so cost containment lives at the permissioning layer (model allowlist + `max_tokens` ceiling + batch deny-by-default).

## Provider config

```go
"anthropic": {
    ID:          "anthropic",
    DisplayName: "Anthropic",
    Description: "Claude messages, token counting, and batch processing via the Anthropic API",
    Category:    CategoryAI,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "api_key",
            DocURL:      "https://console.anthropic.com/settings/keys",
            FormatRegex: `^sk-ant-[A-Za-z0-9_-]{20,}$`,
        },
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in at https://console.anthropic.com/.
2. Create an API key under **Settings → API Keys**. Format: `sk-ant-...`. Keys are workspace-scoped on the Anthropic side; switching workspaces means rotating the key.
3. Paste the key into the Connect modal.

The adapter pins `anthropic-version: 2023-06-01`. API version `2026-10-21` removes sampling parameters and changes request shapes, so the pin stays until a separate migration. Managed Agents, dream and tunnel capabilities set their `anthropic-beta` value per capability. `create_message` and `count_tokens` accept an optional `betas` array; each value must match `<name>-YYYY-MM-DD` and the values are joined into one `anthropic-beta` header.

## Capabilities

API base: `https://api.anthropic.com/v1`. Auth: `x-api-key: <key>` plus `anthropic-version: 2023-06-01`.

| Capability | HTTP | Required scope | Notes |
|---|---|---|---|
| `anthropic.list_models` | `GET /models` | `anthropic:read` | Returns `{models: [{id, ...}]}`. Resolver feed for `model`. |
| `anthropic.get_model` | `GET /models/{model_id}` | `anthropic:read` | Per-model metadata. |
| `anthropic.create_message` | `POST /messages` | `anthropic:messages` | Non-streaming. Requires `model`, `messages`, `max_tokens`. Forwards `system`, `temperature`, `top_p`, `top_k`, `tools`, `tool_choice`, `stop_sequences`, `metadata`, `thinking`, `output_config`, `cache_control`, `container`, `context_management`, `mcp_servers`, `diagnostics`, `inference_geo`, `service_tier`, `speed`. `betas` becomes the `anthropic-beta` header and `user_profile_id` the `anthropic-user-profile-id` header. `stream` pinned to `false`. |
| `anthropic.count_tokens` | `POST /messages/count_tokens` | `anthropic:read` | Cheap counter — no generation cost. Forwards `system`, `tools`, `tool_choice`, `thinking`, `output_config`, `cache_control`, `context_management`, `mcp_servers`, `speed`; same `betas` and `user_profile_id` headers. |
| `anthropic.create_message_batch` | `POST /messages/batches` | `anthropic:batch` | Submit `{requests: [{custom_id, params}]}`. 24h SLA, 50% discount. Default-deny scope. |
| `anthropic.get_message_batch` | `GET /messages/batches/{batch_id}` | `anthropic:batch` | Status + result URL polling. |
| `anthropic.list_message_batches` | `GET /messages/batches` | `anthropic:batch` | `before_id`/`after_id` cursors. Returns `{batches, has_more, first_id, last_id}`. |
| `anthropic.get_message_batch_results` | `GET /messages/batches/{batch_id}/results` | `anthropic:batch` | Parses the JSONL results into `{results, truncated}`; `limit` caps lines (default 1000) and output stops at 10 MB. |
| `anthropic.cancel_message_batch` | `POST /messages/batches/{batch_id}/cancel` | `anthropic:batch` | Destructive. |
| `anthropic.delete_message_batch` | `DELETE /messages/batches/{batch_id}` | `anthropic:batch` | Destructive. Batch must have ended. |
| `anthropic.list_files` | `GET /files` | `anthropic:files_read` | `limit`/`page` cursor; `ids`, `scope_id` filters. |
| `anthropic.get_file` | `GET /files/{file_id}` | `anthropic:files_read` | Metadata only. |
| `anthropic.download_file` | `GET /files/{file_id}/content` | `anthropic:files_read` | Returns `content_base64`; refuses files over 10 MB. Only `downloadable` files. |
| `anthropic.upload_file` | `POST /files` (multipart) | `anthropic:files` | Destructive. `file_base64` + `filename`, optional `mime_type`, `expires_in_seconds`. |
| `anthropic.delete_file` | `DELETE /files/{file_id}` | `anthropic:files` | Destructive. |
| `anthropic.list_skills` / `get_skill` | `GET /skills[/{skill_id}]` | `anthropic:files_read` | `source` filter (`custom`/`anthropic`). |
| `anthropic.list_skill_versions` / `get_skill_version` | `GET /skills/{skill_id}/versions[/{version}]` | `anthropic:files_read` | |
| `anthropic.download_skill_version` | `GET /skills/{skill_id}/versions/{version}/content` | `anthropic:files_read` | Zip archive as `content_base64`; refuses archives over 10 MB. |
| `anthropic.create_skill` | `POST /skills` (multipart `files[]`) | `anthropic:skills` | Destructive. `files: [{path, content_base64}]`, optional `display_name`. |
| `anthropic.create_skill_version` | `POST /skills/{skill_id}/versions` | `anthropic:skills` | Destructive. Full snapshot of all files. |
| `anthropic.delete_skill` / `delete_skill_version` | `DELETE /skills/{skill_id}[/versions/{version}]` | `anthropic:skills` | Destructive. |

### Managed Agents (beta)

Every call below sends `anthropic-beta: managed-agents-2026-04-01`, except memory store calls, which send `agent-memory-2026-07-22` instead (the API rejects both together). Lists use `limit`/`page` and return `{<items>, next_page}` (sessions also `prev_page`). Every write is `destructive`.

| Capabilities | HTTP | Required scope |
|---|---|---|
| `list_agents`, `get_agent`, `list_agent_versions` | `GET /agents`, `/agents/{id}`, `/agents/{id}/versions` | `anthropic:agents_read` |
| `create_agent`, `update_agent`, `archive_agent` | `POST /agents`, `/agents/{id}`, `/agents/{id}/archive` | `anthropic:agents` |
| `list_environments`, `get_environment`, `get_environment_work_stats` | `GET /environments`, `/environments/{id}`, `/environments/{id}/work/stats` | `anthropic:agents_read` |
| `list_environment_work`, `get_environment_work` | `GET /environments/{id}/work[/{work_id}]` | `anthropic:agents_read` |
| `create_environment`, `update_environment`, `archive_environment`, `delete_environment`, `stop_environment_work`, `update_environment_work` | `POST /environments[/{id}[/archive]]`, `DELETE /environments/{id}`, `POST /environments/{id}/work/{work_id}[/stop]` | `anthropic:agents` |
| `list_sessions`, `get_session`, `list_session_events`, `list_session_threads`, `get_session_thread`, `list_session_thread_events`, `list_session_resources`, `get_session_resource` | `GET /sessions...` | `anthropic:agents_read` |
| `create_session`, `update_session`, `archive_session`, `delete_session`, `send_session_events`, `archive_session_thread`, `add_session_resource`, `update_session_resource`, `delete_session_resource` | `POST`/`DELETE /sessions...` | `anthropic:sessions` |
| `list_deployments`, `get_deployment` | `GET /deployments[/{id}]` | `anthropic:agents_read` |
| `list_deployment_runs`, `get_deployment_run` | `GET /deployment_runs[/{id}]` | `anthropic:agents_read` |
| `create_deployment`, `update_deployment`, `pause_deployment`, `unpause_deployment`, `run_deployment`, `archive_deployment` | `POST /deployments[/{id}[/pause\|unpause\|run\|archive]]` | `anthropic:agents` |
| `list_vaults`, `get_vault`, `list_vault_credentials`, `get_vault_credential` | `GET /vaults...` | `anthropic:agents_read` |
| `create_vault`, `update_vault`, `archive_vault`, `delete_vault`, `create_vault_credential`, `update_vault_credential`, `validate_vault_credential`, `archive_vault_credential`, `delete_vault_credential` | `POST`/`DELETE /vaults...` | `anthropic:agents` |
| `list_memory_stores`, `get_memory_store`, `list_memories`, `get_memory`, `list_memory_versions`, `get_memory_version` | `GET /memory_stores...` | `anthropic:agents_read` |
| `create_memory_store`, `update_memory_store`, `archive_memory_store`, `delete_memory_store`, `create_memory`, `update_memory`, `delete_memory`, `redact_memory_version` | `POST`/`DELETE /memory_stores...` | `anthropic:agents` |
| `list_dreams`, `get_dream` | `GET /dreams[/{id}]` | `anthropic:agents_read` |
| `create_dream` | `POST /dreams` | `anthropic:sessions` |
| `cancel_dream`, `archive_dream` | `POST /dreams/{id}/cancel\|archive` | `anthropic:agents` |
| `list_tunnels`, `get_tunnel`, `list_tunnel_certificates`, `get_tunnel_certificate` | `GET /tunnels...` | `anthropic:agents_read` |
| `create_tunnel`, `archive_tunnel`, `rotate_tunnel_token`, `create_tunnel_certificate`, `archive_tunnel_certificate` | `POST /tunnels...` | `anthropic:tunnels` |

Dreams send `anthropic-beta: dreaming-2026-04-21`; tunnels send `mcp-tunnels-2026-06-22`.

### User profiles

GA, no beta header. Profiles record the end-users or resold companies a platform serves; `create_message` can attribute a request to one with `user_profile_id`.

| Capabilities | HTTP | Required scope |
|---|---|---|
| `list_user_profiles`, `get_user_profile` | `GET /user_profiles[/{id}]` | `anthropic:user_profiles` |
| `create_user_profile`, `update_user_profile`, `delete_user_profile` | `POST /user_profiles[/{id}]`, `DELETE /user_profiles/{id}` | `anthropic:user_profiles` |
| `create_user_profile_action_url` | `POST /user_profiles/{id}/action_urls` | `anthropic:user_profiles` |

Scrubbing: vault credential responses drop `token`, `access_token`, `refresh_token`, `client_secret`, `secret_value` at any depth; session, resource and deployment responses drop `authorization_token`; self-hosted work items drop `secret`; `rotate_tunnel_token` drops `tunnel_token` (read it in the Console). Path ids are validated against `^[A-Za-z0-9][A-Za-z0-9_.:@-]{0,255}$` and URL-encoded.

`model` is resolver-bound to `anthropic.list_models` (`x-enum-value-path: $.models[*].id`). Operators MUST narrow the runtime enum to an approved subset (e.g. `claude-haiku-4-5-20251001` only) at the permissioning layer — `list_models` returns every model the key can access.

## Scope options (OAuth only)

N/A — `FlowAPIKey`. The connector still partitions capabilities into local "scopes" for the permissioning UI:

| Local scope | Default | Capabilities | Cost profile |
|---|---|---|---|
| `anthropic:read` | on | `list_models`, `get_model`, `count_tokens` | Free / negligible. `count_tokens` with `mcp_servers` makes Anthropic call those URLs |
| `anthropic:messages` | on | `create_message` | Per-token in/out billing |
| `anthropic:batch` | **off** | `create_message_batch`, `get_message_batch`, `list_message_batches`, `get_message_batch_results`, `cancel_message_batch`, `delete_message_batch` | 50% discount but blast-radius is the sum of per-entry `max_tokens` × 24h-later realisation; default-deny |
| `anthropic:files_read` | off | `list_files`, `get_file`, `download_file`, `list_skills`, `get_skill`, `list_skill_versions`, `get_skill_version`, `download_skill_version` | Free; exposes file contents, including files written by agent sessions |
| `anthropic:files` | off | `upload_file`, `delete_file` | Free; storage counts against the 100 GB org quota |
| `anthropic:skills` | off | `create_skill`, `create_skill_version`, `delete_skill`, `delete_skill_version` | Free; changes what agents can run |
| `anthropic:agents_read` | off | All Managed Agents reads | Free; exposes session transcripts and memory content |
| `anthropic:agents` | off | Agent, environment, deployment, vault and memory writes | Deployments start billed sessions on a schedule |
| `anthropic:sessions` | off | Session create/update/delete, events, resources, `create_dream` | Token + session runtime billing |
| `anthropic:tunnels` | off | Tunnel and tunnel certificate writes | Free; opens a network path to private MCP servers |
| `anthropic:user_profiles` | off | All user profile reads and writes | Free; holds end-user details and enrollment links |

These are local labels — Anthropic itself has no scope concept.

## Verify method

**Probe:** `anthropic.list_models` constrained to `limit=1` (`GET https://api.anthropic.com/v1/models?limit=1`). Cheapest authenticated read; no model inference cost.

**Credentials exercised:** the stored API key in the `x-api-key` header (NOT `Authorization: Bearer` — Anthropic uses a custom scheme) plus the static `anthropic-version` header.

**Status mapping:**
- 200 → `verified=true`.
- 401 (`invalid_api_key`) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (key disabled or org suspended).
- 429 → `RATE_LIMITED` (transient; Anthropic returns `retry-after`).
- 5xx → `UPSTREAM_ERROR` (transient).

`verify()` runs this one probe via `probe_verify`. A failure is the result; no other capability is tried.

## Provider notes

- **`max_tokens` is required** on every `/messages` call (unlike OpenAI). The schema sets only `minimum: 1` — the ceiling is per-tenant configurable at the permissioning layer. Schema-declaring an arbitrary cap would be misleading.
- **Rate limits are tier-based.** Free tier: ~5 RPM / 25K input tokens/min on Claude 4-class models. Build tiers raise both. 429 returns `retry-after` (seconds) — adapter should surface as `ErrRateLimited`.
- **Model availability is plan-dependent.** A key with no Claude Opus 4.7 access still sees the model on the public docs but `list_models` will omit it. Operators must verify via `list_models`, not assume.
- **Tool use is opaque pass-through.** `tools`/`tool_choice` shapes vary per tool; tool execution happens upstream of this connector.
- **Streaming is not supported in v1.** `stream` is pinned to `false`. SSE will land in a follow-up that wires the unary response port to a streaming port on the shared shell.
- **Batches are async.** `create_message_batch` returns `{id, processing_status: "in_progress"}`. Results arrive at the `results_url` once `processing_status: "ended"`. Poll with `get_message_batch`, then download with `get_message_batch_results`, which parses the JSONL and stops at `limit` lines or 10 MB, setting `truncated`.
- **No usage endpoint on a standard key.** Anthropic returns token usage in each `/messages` response (`usage.input_tokens`, `usage.output_tokens`, plus cache-read/write counters when caching is enabled). Surface unchanged so the agent can show cost.
- **Region.** Single global endpoint at `api.anthropic.com`; no per-region routing. AWS Bedrock / GCP Vertex variants are out of scope.

## Roadmap

- **Defer (Constellation-tier):** Fine-tuning. Anthropic offers fine-tuning via Bedrock; treat as its own paid surface and add when that mission lands.
- **Not covered (by design).** SSE streaming (`stream: true`, `/sessions/{id}/events/stream`, thread streams); the Admin API, Enterprise Analytics API and Compliance API (need an Admin API key or Enterprise scoped key, not a standard key); `POST /tunnels/{id}/reveal_token` (its only output is the tunnel credential); the self-hosted worker protocol (`work/poll`, `work/{id}/ack`, `work/{id}/heartbeat`), which the SDK worker drives and which would claim work away from real workers; the beta `user_profiles/{id}/enrollment_url`, replaced by `action_urls`; Claude Code routine triggers (routine token, not an API key); legacy Text Completions.
