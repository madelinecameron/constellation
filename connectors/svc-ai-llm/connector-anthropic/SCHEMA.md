# Anthropic Connector — Target Schema Spec

Target `parameter_schema` for every Anthropic capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Audit findings: [`../docs/agent-permissioning/anthropic.md`](../docs/agent-permissioning/anthropic.md)
- Provider docs: <https://docs.anthropic.com/en/api/messages>

## Design decisions (settled)

1. **No OAuth.** Auth is a static API key sent as `x-api-key`. The
   `anthropic-version` header is pinned to `2023-06-01`. Messages accept an
   optional `betas` array, validated as `<name>-YYYY-MM-DD` values and sent
   as one `anthropic-beta` header.
2. **`model` resolver-binds to `anthropic.list_models`.** The runtime enum
   returns every model the key can access; operators MUST narrow to an
   approved subset (e.g. `claude-haiku-4-5-20251001` only) at the
   permissioning layer.
3. **`max_tokens` has no schema upper bound.** It is the primary cost lever
   and the ceiling is applied at the permissioning layer, where it can be
   per-tenant configured. Schema declaring an arbitrary cap would be
   misleading. Note: Anthropic *requires* `max_tokens` on every
   `/messages` call, unlike OpenAI.
4. **`messages.content` and `system` are unbounded free text** (or
   multimodal / tool-block arrays). Schema cannot constrain shape — they are
   read-surfaces, not permissioning hinges.
5. **`tools` and `tool_choice` shapes are forwarded opaquely.** Tool
   execution happens upstream of this connector.
6. **Streaming is NOT supported in v1.** `stream` is always set to `false`
   on create_message. SSE will be added in a follow-up that wires the unary
   response port to the streaming port on the shared shell.
7. **Batch is a default-deny capability.** `anthropic.create_message_batch`
   defers cost to 24h-later results — blast-radius is harder to predict and
   the ceiling is the sum of per-entry `max_tokens`. Scope `anthropic:batch`
   is `default: false`.
8. **Message options are forwarded opaquely.** `thinking`,
   `output_config`, `cache_control`, `container`, `context_management`,
   `mcp_servers` and `diagnostics` are objects whose shape the API validates.
   `service_tier` and `speed` are enums.

## Shared property builder

```python
def _model_prop(description: str):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "anthropic.list_models",
        "x-enum-value-path": "$.models[*].id",
        "x-enum-label-path": "$.models[*].id",
    }
```

## Per-capability target schemas

### `anthropic.list_models`

```python
{
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 1000},
        "before_id": {"type": "string"},
        "after_id": {"type": "string"},
    },
}
```

---

### `anthropic.get_model`

```python
{
    "type": "object",
    "properties": {
        "model_id": {"type": "string"},
    },
    "required": ["model_id"],
}
```

---

### `anthropic.create_message`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Claude model id"),
        "messages": {"type": "array", "items": {"type": "object"}},
        "max_tokens": {"type": "integer", "minimum": 1},
        "system": {},
        "temperature": {"type": "number", "minimum": 0, "maximum": 1},
        "top_p": {"type": "number", "minimum": 0, "maximum": 1},
        "top_k": {"type": "integer", "minimum": 0},
        "tools": {"type": "array", "items": {"type": "object"}},
        "tool_choice": {"type": "object"},
        "stop_sequences": {"type": "array", "items": {"type": "string"}},
        "metadata": {"type": "object"},
        "thinking": {"type": "object"},
        "output_config": {"type": "object"},
        "cache_control": {"type": "object"},
        "container": {},
        "context_management": {"type": "object"},
        "mcp_servers": {"type": "array", "items": {"type": "object"}},
        "diagnostics": {"type": "object"},
        "inference_geo": {"type": "string"},
        "service_tier": {"type": "string", "enum": ["auto", "standard_only"]},
        "speed": {"type": "string", "enum": ["standard", "fast"]},
        "betas": {"type": "array", "items": {"type": "string"}},
        "user_profile_id": {"type": "string"},
    },
    "required": ["model", "messages", "max_tokens"],
}
```

Cost levers: `model`, `max_tokens`, `speed`, `service_tier`,
`inference_geo`, `thinking`, `output_config.effort`, `container`, `betas`.
Exfiltration lever: `mcp_servers`. Read-surface unconstrained:
`messages.content`, `system`.

---

### `anthropic.count_tokens`

```python
{
    "type": "object",
    "properties": {
        "model": _model_prop("Claude model id"),
        "messages": {"type": "array", "items": {"type": "object"}},
        "system": {},
        "tools": {"type": "array", "items": {"type": "object"}},
        "tool_choice": {"type": "object"},
        "thinking": {"type": "object"},
        "output_config": {"type": "object"},
        "cache_control": {"type": "object"},
        "context_management": {"type": "object"},
        "mcp_servers": {"type": "array", "items": {"type": "object"}},
        "speed": {"type": "string", "enum": ["standard", "fast"]},
        "betas": {"type": "array", "items": {"type": "string"}},
        "user_profile_id": {"type": "string"},
    },
    "required": ["model", "messages"],
}
```

Cheap counter endpoint — no generation cost.

---

### `anthropic.create_message_batch`

```python
{
    "type": "object",
    "properties": {
        "requests": {"type": "array", "items": {"type": "object"}},
    },
    "required": ["requests"],
}
```

Default-deny at the scope-options layer. Per-entry `max_tokens` and `model`
apply per request — the per-batch ceiling is their sum.

---

### `anthropic.get_message_batch`

```python
{
    "type": "object",
    "properties": {
        "batch_id": {"type": "string"},
    },
    "required": ["batch_id"],
}
```

## Omitted v1 surface

- **Streaming** (`stream: true`) — needs the streaming-port wiring; tracked
  for a follow-up.

## Added surface

Batch list/results/cancel/delete, Files, Skills, the Managed Agents beta
(agents, environments, work items, sessions, events, threads, resources,
deployments, vaults, credentials, memory stores), dreams, MCP tunnels and
user profiles are declared in `capabilities.py`. See
`docs/anthropic.md` for the endpoint and scope table. All writes are
`destructive`; every new scope is default-off.
