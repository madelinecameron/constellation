# OpenAI — Agent Permissioning Field Catalog

- **Connector path:** `svc-ai-llm/connector-openai`
- **Provider docs reviewed:**
  - https://platform.openai.com/docs/api-reference
  - https://platform.openai.com/docs/models
  - https://platform.openai.com/docs/guides/rate-limits
- **Capabilities covered:** 9 (billing/usage omitted — see end of doc)

## Summary

OpenAI authenticates with a static API key (`sk-...` or `sk-proj-...`); there
are no OAuth scopes. The key holder can hit every endpoint the billing plan
allows, so **cost containment lives entirely at the permissioning layer**.

Two hinges dominate:

1. **`model`** — the runtime enum (sourced via `openai.list_models`) returns
   every model the key can reach. The operator MUST narrow this to an approved
   subset. The cost delta between `gpt-4o-mini` and `gpt-4o` is roughly 30x;
   between `gpt-4o-mini` and `o1` it can exceed 100x.
2. **`max_tokens`** — direct multiplier on output cost. The connector schema
   leaves it unbounded intentionally; the permissioning layer must set a
   per-tenant ceiling. This is the primary lever for runaway-cost defense.

Capability-level controls:

- `create_image` and `create_speech` are declared `default: false` in their
  scope options. Per-call costs are high enough that operator opt-in is the
  right default.
- `upload_file` is also `default: false` — uploaded files incur storage cost
  and may be referenced by other capabilities (fine-tune, batch, assistants).

`messages.content` is unbounded free text — a read-surface, not constrainable.

## Capabilities

### `openai.list_models` — List accessible models

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _(no params)_ | Source for the `model` resolver binding everywhere else. | — |

---

### `openai.chat_completion` — Generate a chat completion

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `model` | `string` | operator-approved subset of `openai.list_models` results (e.g. `gpt-4o-mini` only) | — | OpenAI models docs |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Per-token cost varies by ~100x across the model catalog. **Primary cost knob.** | `allowlist` (narrow enum) |
| `max_tokens` | Direct multiplier on output cost. Unbounded in the schema. **MUST be capped at the permissioning layer.** | `max` (upper bound) |
| `temperature` | Behaviour control. Not a cost lever, but operators may want to pin for determinism. | `range` (optional) |
| `messages` | Array of `{role, content, ...}`. `content` is unbounded free text or a multimodal array — schema cannot encode shape. **Read-surface, not constrainable.** | none |
| `tools` | Caller-defined function declarations. Per-tool shape varies. Granting this capability hands the model arbitrary tool-call authority within the agent. | capability-level deny if tool calling not desired |
| `tool_choice` | Forces / restricts tool selection. | none |
| `response_format` | `{type: 'json_object'}` or JSON-schema-constrained structured output. | none |

**Plumbing / excluded**

- `stream` is forced to `false`; streaming will be a separate capability.

---

### `openai.create_embedding` — Generate an embedding

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `model` | `string` | operator-approved subset (e.g. `text-embedding-3-small`) | — | OpenAI models docs |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Per-token cost varies. | `allowlist` |
| `input` | String or array of strings — token-priced. Unbounded length. | `max-items` / `max-length` (optional) |
| `dimensions` | Truncation hint. Not a cost lever. | none |

---

### `openai.create_image` — Generate an image (DALL-E / gpt-image-1)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `model` | `string` | operator-approved subset (e.g. `dall-e-3`) | — | OpenAI models docs |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Per-image cost varies significantly. | `allowlist` |
| `n` | Number of images. **Linear cost multiplier**, 1-10. | `max` |
| `size` | `1024x1024`, `1792x1024`, `1024x1792` — pricing varies per size. | `allowlist` |
| `quality` | `standard` vs `hd` — roughly 2x cost. | `allowlist` |
| `prompt` | Free text. Not a cost lever. | none |

**Recommended:** `default: false` at the scope-options layer. High per-call cost.

---

### `openai.create_speech` — Text-to-speech (TTS)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `model` | `string` | operator-approved subset (`tts-1` cheap, `tts-1-hd` ~2x) | — | OpenAI models docs |
| `voice` | `string` | allowlist of approved voices | — | OpenAI TTS docs |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | `tts-1-hd` is roughly 2x `tts-1`. | `allowlist` |
| `input` | Per-character priced. Unbounded length. | `max-length` |
| `response_format` | Codec choice — minor cost/quality tradeoff. | `allowlist` (optional) |
| `speed` | Bounded 0.25-4.0. | `range` |

**Recommended:** `default: false` at the scope-options layer. Per-character cost.

---

### `openai.create_transcription` — Speech-to-text (Whisper)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `model` | Currently a single tier (`whisper-1`), but enum-bind for future-proofing. | `allowlist` |
| `file_base64` | Per-minute priced. Audio length cannot be inferred from base64 length cleanly. | none in schema; rate-limit at runtime |
| `language` | ISO-639-1 hint — not a cost lever. | none |
| `response_format` | Output format only. | none |

**Recommended:** `default: false` at the scope-options layer. Per-minute cost.

---

### `openai.moderation` — Content moderation classifier

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `input` | Free text. | none |
| `model` | Free endpoint — no cost lever. | none |

Endpoint is free at time of writing. Safe to leave broadly enabled.

---

### `openai.list_files` — List uploaded files

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `purpose` | Optional filter. | `allowlist` (optional) |

Read-only, no cost. Pairs with `upload_file` for fine-tuning / batch / assistants workflows.

---

### `openai.upload_file` — Upload a file

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `purpose` | Determines downstream cost path. `fine-tune` files unlock training cost; `batch` and `assistants` files unlock their respective workflows. | `allowlist` |
| `filename` | Free text label. | none |
| `file_base64` | Storage cost applies. File size cannot be reliably constrained in the schema. | `max-size` at the permissioning layer |

**Recommended:** `default: false` at the scope-options layer. Storage cost + unlocks downstream paid capabilities.

---

## Cross-capability themes

- **`model` is the universal cost hinge.** Every paid capability accepts a
  `model` parameter resolver-bound to `openai.list_models`. The runtime enum
  is necessary but not sufficient — operators MUST narrow to an approved
  subset to prevent the agent from selecting a 100x-priced model.
- **`max_tokens` is unbounded by design.** The schema leaves it open so the
  permissioning layer can apply a per-tenant ceiling. The connector does NOT
  silently inject a default cap.
- **`messages.content`, `prompt`, `input`** are all unbounded free text.
  These are read-surfaces — the agent's job is to construct them. Schema
  cannot constrain them; defence is downstream (`max_tokens`, `n`, `model`,
  rate limiting).
- **Default-deny on `create_image`, `create_speech`, `upload_file`.**
  Encoded in `scope_options.default: false`. Operators must opt in. Document
  this at onboarding.
- **OAuth scopes are synthetic.** OpenAI has no real scope mechanism — the
  `openai:chat`, `openai:embeddings`, `openai:images`, etc. scope strings
  used in capability declarations are connector-internal grouping for the
  permissioning UI only. The actual API key sees them all.
- **Org / project headers.** Credentials may include `organization` and
  `project` to scope usage to a sub-organisation. This is the only
  credential-level lever — useful for cost accounting but does not constrain
  what the agent can do within that project.

## Omitted: usage / billing

There is no public, API-key-accessible usage or billing endpoint.
`/v1/dashboard/billing/*` and `/organization/billing/*` require a session
key from the OpenAI web dashboard; standard API keys return 401.

Workarounds to investigate later:

- Track usage in the connector by counting tokens from chat completion
  responses (`usage.total_tokens` is returned on every chat call).
- Surface organisation-level usage via the dashboard manually.

Ship 9 capabilities; revisit if OpenAI exposes a stable API-key-accessible
usage endpoint.
