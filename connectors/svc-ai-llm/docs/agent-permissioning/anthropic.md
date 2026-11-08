# Anthropic — Agent Permissioning Field Catalog

- **Connector path:** `svc-ai-llm/connector-anthropic`
- **Provider docs reviewed:**
  - https://docs.anthropic.com/en/api/messages
  - https://docs.anthropic.com/en/docs/about-claude/models
  - https://docs.anthropic.com/en/api/messages-batch
  - https://docs.anthropic.com/en/api/rate-limits
- **Capabilities covered:** 6 (`create_message`, `count_tokens`,
  `list_models`, `get_model`, `create_message_batch`, `get_message_batch`)

## Summary

Anthropic authenticates with a static API key sent as `x-api-key`, plus a
pinned `anthropic-version: 2023-06-01` header. There are no OAuth scopes;
the key holder can hit every endpoint the plan allows, so **cost containment
lives entirely at the permissioning layer**.

Two hinges dominate, mirroring OpenAI:

1. **`model`** — the runtime enum (sourced via `anthropic.list_models`)
   returns every Claude model the key can reach. The operator MUST narrow
   this to an approved subset. The cost delta between
   `claude-haiku-4-5-20251001` and `claude-opus-4-7` is roughly 12-15x on
   input tokens and >5x on output tokens — picking the wrong default
   silently inflates spend.
2. **`max_tokens`** — direct multiplier on output cost, **required by
   Anthropic on every `/messages` call** (unlike OpenAI where it is
   optional). The connector schema leaves it unbounded intentionally; the
   permissioning layer must set a per-tenant ceiling.

Capability-level controls:

- `create_message_batch` is declared `default: false` in its scope option.
  The batch API gives a 50% discount and a 24h SLA, but the blast-radius is
  harder to predict — the per-batch ceiling is the sum of per-entry
  `max_tokens`, and the cost lands hours after submission. Operators must
  opt in.

`messages.content` and `system` are unbounded free text or structured
content blocks — read-surfaces, not constrainable.

## Capabilities

### `anthropic.list_models` — List accessible models

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `limit` | Page size, 1-1000. Not a cost lever. | none |
| `before_id` / `after_id` | Pagination cursors. | none |

Source for the `model` resolver binding on every other capability.

---

### `anthropic.get_model` — Get model metadata

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model_id` | Free-text id lookup. Read-only. | none |

---

### `anthropic.create_message` — Generate a message

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `model` | `string` | operator-approved subset of `anthropic.list_models` results (e.g. `claude-haiku-4-5-20251001` only) | — | Anthropic models docs |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Per-token cost varies by ~5-15x across the Claude catalog. **Primary cost knob.** `claude-opus-4-7` is the expensive one; `claude-haiku-4-5-20251001` the cheap one. | `allowlist` (narrow enum) |
| `max_tokens` | Direct multiplier on output cost. **Required by Anthropic** — every call carries one. Unbounded in the schema; the permissioning layer MUST cap it per tenant. | `max` (upper bound) |
| `temperature` | Behaviour control. Not a cost lever, but operators may want to pin for determinism. | `range` (optional) |
| `messages` | Array of `{role, content, ...}`. `content` is unbounded free text or a multimodal/tool-block array — schema cannot encode shape. **Read-surface, not constrainable.** | none |
| `system` | System prompt — string or content blocks. Free text. **Read-surface.** | none |
| `tools` | Caller-defined tool declarations. Per-tool shape varies. Granting this capability hands the model arbitrary tool-call authority within the agent. Tool execution happens upstream of this connector. | capability-level deny if tool calling not desired |
| `tool_choice` | Forces / restricts tool selection (`{type: 'auto'\|'any'\|'tool'}`). | none |
| `stop_sequences` | Halt-on-token list. Slight cost-reduction lever (early stop). | none |
| `metadata` | Free-form metadata bag (e.g. `user_id`). May leak PII — operator-aware. | redact at the permissioning layer if PII is a concern |
| `speed` | `fast` runs at premium per-token pricing. **Cost lever.** | pin to `standard` unless fast mode is approved |
| `service_tier` | `auto` lets the request use Priority Tier capacity when the org has it, which is billed under the Priority Tier commitment. **Cost lever.** | pin to `standard_only` if Priority Tier spend is not wanted |
| `inference_geo` | Chooses the inference region, which decides where data is processed and can change the price. **Cost and data-residency lever.** | allowlist of approved regions |
| `thinking` | Extended or adaptive thinking. Thinking tokens bill as output tokens. **Cost lever.** | deny `enabled` or cap `budget_tokens` |
| `output_config` | `effort` (`low` to `max`) changes how many tokens the model spends. **Cost lever.** | allowlist of effort values |
| `cache_control` | Prompt cache writes cost more than plain input tokens; 1h TTL costs more than 5m. | none, or pin the TTL |
| `container` | Reuses a code-execution container or loads skills into one. Container runtime is billed, and loaded skills run code. | capability-level deny unless code execution is approved |
| `mcp_servers` | Makes Anthropic connect to any URL with the conversation and call its tools. **Exfiltration lever.** | deny, or allowlist server URLs |
| `context_management` | Server-side context editing. Changes what the model sees; not a direct cost lever. | none |
| `diagnostics` | Returns prompt-cache miss reasons. Read-only. | none |
| `betas` | Joined into the `anthropic-beta` header. Unlocks beta features with their own pricing, e.g. `context-1m-2025-08-07` (long-context pricing) and `fast-mode-2026-02-01`. **Cost lever.** | allowlist of approved beta values |
| `user_profile_id` | Sent as `anthropic-user-profile-id` to attribute the request to an end-user profile. | none |

**Plumbing / excluded**

- `stream` is forced to `false`; streaming will be a separate capability
  wiring the unary response port to the streaming port on the shared shell.
- `betas` is the only way to set `anthropic-beta` on this capability. Each
  value must match `<name>-YYYY-MM-DD`; the adapter joins them with commas.
- `user_profile_id` is validated as a path-safe id and sent as the
  `anthropic-user-profile-id` header, not in the body.

---

### `anthropic.count_tokens` — Count tokens without generating

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Tokeniser varies by model — same enum as `create_message`. | `allowlist` (mirror create_message) |
| `messages`, `system`, `tools`, `tool_choice` | Same free-text/opaque shape as `create_message`. | none |
| `mcp_servers` | Anthropic may connect to these URLs to read their tool lists, even though nothing is generated. **Exfiltration lever** under the default-on `anthropic:read` scope. | deny, or allowlist server URLs |
| `betas` | Same `anthropic-beta` plumbing as `create_message`. | allowlist (mirror create_message) |
| `thinking`, `output_config`, `cache_control`, `context_management`, `speed` | Change the counted shape only; no generation cost. | none |

Cheap endpoint — no generation cost. Useful for budget previews; safe to
leave broadly enabled.

---

### `anthropic.create_message_batch` — Submit a batch of messages

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `requests` | Array of `{custom_id, params}` entries. Each `params` carries a full `create_message` body. **Per-batch ceiling is the sum of per-entry `max_tokens`** — far harder to predict than a single call. | capability-level deny by default; if enabled, cap array length and per-entry `max_tokens` at the permissioning layer |

**Recommended:** `default: false` at the scope-options layer. Cost lands
24h after submission, blast-radius is the sum of all entries, and the 50%
discount does NOT compensate for losing per-call visibility. Operators
must opt in.

---

### `anthropic.get_message_batch` — Get batch status / results

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `batch_id` | Read-only lookup. | none |

Grouped with `create_message_batch` under the `anthropic:batch` scope —
allowing reads alone is fine, but the scope's `default: false` means the
batch surface is opt-in as a whole.

---

## Cross-capability themes

- **`model` is the universal cost hinge.** Every paid capability accepts a
  `model` parameter resolver-bound to `anthropic.list_models`. The runtime
  enum is necessary but not sufficient — operators MUST narrow to an
  approved subset to prevent the agent from selecting a 15x-priced model.
- **`max_tokens` is unbounded by design AND required.** Anthropic mandates
  it on every `/messages` call. The schema leaves the upper bound open so
  the permissioning layer can apply a per-tenant ceiling. The connector
  does NOT silently inject a default cap.
- **`messages.content`, `system`** are unbounded free text or content
  blocks. These are read-surfaces — the agent's job is to construct them.
  Schema cannot constrain them; defence is downstream (`max_tokens`,
  `model`, rate limiting).
- **Default-deny on `create_message_batch`.** Encoded in
  `scope_options.default: false`. Batch jobs defer cost out of the
  observation window; opt-in only.
- **OAuth scopes are synthetic.** Anthropic has no real scope mechanism —
  the `anthropic:read`, `anthropic:messages`, `anthropic:batch` strings
  used in capability declarations are connector-internal grouping for the
  permissioning UI only. The actual API key sees them all.
- **Header pinning.** `anthropic-version: 2023-06-01` is fixed in the
  adapter. `create_message` and `count_tokens` forward caller `betas` as
  `anthropic-beta`; every other capability sets a fixed beta value.
- **Hidden cost levers on `create_message`.** `speed`, `service_tier`,
  `inference_geo`, `thinking`, `output_config.effort`, `container` and
  `betas` all change the price of a call without changing `model` or
  `max_tokens`. `mcp_servers` sends the conversation to an arbitrary URL.
  The `anthropic:messages` scope is default-on, so operators should
  constrain these fields at the permissioning layer.

## Omitted v1 surface

- **Streaming** (`stream: true`) — needs the streaming-port wiring; tracked
  for a follow-up.

## Added surface

Batch list/results/cancel/delete, Files, Skills, the Managed Agents beta
(agents, environments, work items, sessions, events, threads, resources,
deployments, vaults, credentials, memory stores), dreams, MCP tunnels and
user profiles are declared in `capabilities.py`. See `docs/anthropic.md`
for the endpoint and scope table. All writes are `destructive`; every new
scope is default-off. File and skill reads sit under `anthropic:files_read`,
not `anthropic:read`, because downloads expose file contents.
