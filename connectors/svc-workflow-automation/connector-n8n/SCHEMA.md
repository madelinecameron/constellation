# n8n Connector — Schema Spec

Target `parameter_schema` for every n8n capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`../docs/n8n.md`](../docs/n8n.md)
- Provider docs: <https://docs.n8n.io/api/>
- Platform SSRF rule: [`_platform-changes.md` §4](../../clawband/specs/connectors/_platform-changes.md)

## Design decisions (settled)

1. **`instance_url` and `api_key` are credentials, not parameters.** Operators
   bind one connection per n8n instance; the URL is per-user because n8n is
   self-hosted. Adapter strips trailing `/`, validates `https://`, blocks
   loopback/metadata hosts, and re-resolves the host at request time to
   defeat DNS rebinding.
2. **`workflow_id` resolver-binds to `n8n.list_workflows`** with
   `x-enum-value-path: $.data[*].id` and `x-enum-label-path: $.data[*].name`.
   `tag_id` binds similarly to `n8n.list_tags`.
3. **Destructive operations require `confirm: {type: boolean, enum: [true, false]}`.**
   `delete_workflow`, `delete_execution`, `delete_credential`. Adapter
   enforces `confirm == true` before the upstream call. Both enum values
   are valid; operators set policy.
4. **`execution_id` is a runtime ID.** No resolver binding (volume too high,
   returned via `list_executions`). Newer credential capabilities bind
   `credential_id` to `n8n.list_credentials`; the original
   `delete_credential` keeps its unbound schema.
5. **`nodes` / `connections` / `settings` / `staticData` are open objects.**
   n8n's node graph schema is large, recursive, and version-dependent.
   The provider validates; we don't.
6. **`limit` clamps to `[1, 250]` in the adapter** (matches n8n's documented
   max). Out-of-range values get clamped, not rejected.
7. **Pagination shape is `{data: [...], nextCursor: <string|null>}`.** Matches
   n8n's API verbatim. Resolvers consume `$.data[*].id`.
8. **Path segments are percent-encoded.** Every ID taken from params goes
   through `_seg`, which escapes `/`, `?`, `#` and rejects `.`/`..`, so a
   param can never change the request path or host.
9. **JSON-in-query filters are typed objects.** Data table and folder
    filters are declared as objects; the adapter JSON-encodes them for the
    query string.
10. **Idempotency keys.** POST capabilities whose n8n operation declares
    the `Idempotency-Key` header accept an optional `idempotency_key`,
    including `create_workflow`, `create_tag` and `create_credential`.
    `test_otel_trace`, `test_log_streaming_destination` and
    `disconnect_promotion_checkout` do not, because n8n ignores the header
    there.
11. **Full-replacement settings are merged in the adapter.** n8n's LDAP,
    SAML, OIDC, OTel and log-streaming PUTs replace the whole object. The
    `update_*` capabilities take only the fields to change, read the stored
    object, overlay the changes (nested objects such as SAML `mapping` merge
    one level) and send the result. Secrets the agent never sees (redacted
    placeholders, stored exporter headers, destination header values) go
    back unchanged. Agents need the matching read scope on the n8n key.
    A stored secret never follows a changed address: if the update changes
    LDAP `connectionUrl`, OIDC `discoveryEndpoint`, OTel
    `exporterEndpoint` (also in `test_otel_trace`), or a destination's
    `url`, `host` or `dsn`, the caller must pass the matching secret
    (`bindingAdminPassword`, `clientSecret`, `exporterHeaders`, or the
    destination's header/query fields) or the call fails with
    `BAD_REQUEST`. SAML is exempt: its `signingPrivateKey` signs requests
    and is never sent to the metadata URL.
12. **Type policies share one implementation.** Node and credential type
    policies have the same routes under different prefixes; the adapter
    builds both handler sets from one method family.
13. **Auth credentials shape:** `{"instance_url": "https://...", "api_key": "n8n_..."}`.
   Header: `X-N8N-API-KEY: <api_key>`. No OAuth path; n8n public API is
   API-key-only.

## Per-capability target schemas

### `n8n.list_workflows`

```python
{
    "type": "object",
    "properties": {
        "active": {"type": "boolean"},
        "tags": {"type": "string", "description": "Comma-separated tag names"},
        "name": {"type": "string", "description": "Substring filter"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
        "cursor": {"type": "string"},
    },
}
```

Source for the `workflow_id` binding everywhere else.

### `n8n.get_workflow` / `n8n.activate_workflow` / `n8n.deactivate_workflow`

```python
{
    "type": "object",
    "properties": {"workflow_id": _workflow_id_prop()},
    "required": ["workflow_id"],
}
```

### `n8n.create_workflow`

```python
{
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 128},
        "nodes": {"type": "array", "items": {"type": "object"}},
        "connections": {"type": "object"},
        "settings": {"type": "object"},
        "staticData": {"type": "object"},
    },
    "required": ["name", "nodes", "connections"],
}
```

### `n8n.update_workflow`

Adds `workflow_id` (resolver-bound) to the create shape and requires it.

### `n8n.delete_workflow` / `n8n.delete_execution` / `n8n.delete_credential`

Each carries `confirm: {type: boolean, enum: [true, false]}` alongside the
target ID. Adapter raises `BAD_REQUEST` if `confirm` is not exactly `true`.

### `n8n.list_executions`

```python
{
    "type": "object",
    "properties": {
        "workflowId": _workflow_id_runtime_prop(),
        "status": {"type": "string", "enum": ["error", "success", "waiting"]},
        "includeData": {"type": "boolean", "default": False},
        "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
        "cursor": {"type": "string"},
    },
}
```

### `n8n.get_execution`

```python
{
    "type": "object",
    "properties": {
        "execution_id": {"type": "string"},
        "includeData": {"type": "boolean", "default": True},
    },
    "required": ["execution_id"],
}
```

### `n8n.list_tags` / `n8n.list_users`

```python
{
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
        "cursor": {"type": "string"},
    },
}
```

### `n8n.create_tag`

```python
{
    "type": "object",
    "properties": {"name": {"type": "string", "minLength": 1, "maxLength": 50}},
    "required": ["name"],
}
```

### `n8n.update_workflow_tags`

```python
{
    "type": "object",
    "properties": {
        "workflow_id": _workflow_id_prop(),
        "tag_ids": {"type": "array", "items": _tag_id_prop()},
    },
    "required": ["workflow_id", "tag_ids"],
}
```

Adapter wraps `tag_ids` into `[{"id": "..."}, ...]` per n8n's PUT body shape.

### `n8n.list_credentials_schemas`

```python
{
    "type": "object",
    "properties": {
        "credentialTypeName": {
            "type": "string",
            "description": "Credential type slug (e.g. slackApi)",
        },
    },
    "required": ["credentialTypeName"],
}
```

Spec name is plural for consistency with the other `list_*` capabilities, but
the endpoint returns a single JSON Schema per call (n8n exposes lookup, not
enumeration).

### `n8n.create_credential`

```python
{
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 128},
        "type": {"type": "string"},
        "data": {"type": "object", "description": "Credential field values"},
    },
    "required": ["name", "type", "data"],
}
```

Adapter calls `scrub.drop(response, ["data"])` on the response. n8n does not
echo `data` back today, but the scrub is defensive: any future regression
that started echoing the submitted credential material would let a narrow
agent extract secrets via this capability.

## Response scrubbing matrix

| Capability | Scrubbed fields | Why |
|---|---|---|
| `n8n.create_credential` | `data` | Defensive — n8n shouldn't echo credential material, but if it ever does the agent can't extract it. |
| `n8n.update_credential` | `data` | Same reason as create. |
| `n8n.create_users` | `user.inviteAcceptUrl` (per item) | The invite link lets whoever holds it claim the new account. |
| `n8n.get_credential` / `n8n.list_credentials` | `data` (per item for list) | n8n documents that secrets are omitted; dropped in case a version returns them. |
| `n8n.get_ldap_config` / `n8n.update_ldap_config` | `bindingAdminPassword` | Directory bind secret. n8n redacts it; dropped anyway. |
| `n8n.get_saml_config` / `n8n.update_saml_config` | `signingPrivateKey` | Service provider signing key. |
| `n8n.get_oidc_config` / `n8n.update_oidc_config` | `clientSecret` | OIDC client secret. |
| `n8n.get_otel_settings` / `n8n.update_otel_settings` | `exporterHeaders` (replaced by `exporterHeaderNames`) | n8n returns collector headers in plaintext, often `authorization=Bearer ...`. |
| Log streaming destination reads and writes | `jsonHeaders`, `jsonQuery`, `headerParameters.parameters[].value`, `queryParameters.parameters[].value`, userinfo in `url` and `dsn` | Header and query values carry tokens for the receiving endpoint; a Sentry DSN embeds its ingest key as userinfo. |
| `n8n.list_promotion_providers` / `create_` / `get_` / `update_` | `auth` (on each provider) | Git token or SSH key material. n8n omits it; dropped anyway. |
| All others | — | Workflow `nodes.*.credentials` carries `{id, name}` references (not secrets); leave them. Execution `runData` may include node I/O — that's the agent's intended view. |

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] Destructive capabilities require `confirm`.
- [x] `instance_url` validated (`https://`, deny-list of loopback / link-local
      / cloud metadata hosts, DNS resolved at request time).
- [x] `X-N8N-API-KEY` header set per call.
- [x] `pytest -x` clean.

## Known follow-ups

1. **No "run workflow" capability.** n8n's public API has no synchronous
   execute endpoint; webhook-triggered workflows must be invoked by hitting
   their webhook URL directly (out of scope for this connector). Add
   `n8n.get_workflow_webhook_url` if/when n8n exposes it.
2. **SSRF defense is local.** The shared HTTPClient does not yet enforce the
   IP deny-list; this adapter implements it inline. Migrate to the shared
   wrapper when `_platform-changes.md` §4 lands.
3. **`delete_credential` is not resolver-bound.** Binding it now would
   change an existing schema; new credential capabilities use the binding.
4. **Enterprise-only endpoints.** `list_users` and source-control endpoints
   return 403/404 on Community Edition; we surface those as `NOT_FOUND` /
   `INVALID_TOKEN` via HTTPClient's standard mapping rather than guarding.
5. **Preview endpoints.** Node and credential type policies are marked
   preview by n8n and may change without a major version bump.
6. **Package import/export excluded.** `/n8n-packages/*` moves binary
   archives, which the JSON contract cannot carry.
7. **Promotions target n8n 2.45.x.** The connection capabilities use
   `/promotions/connections/{id}`. n8n 2.46 and 3.0 (pre-release) rename
   these to `/promotions/environments/{id}` with `connect`/`disconnect`
   instead of per-direction `clone`/`disconnect` and no `configs/*`. When
   that line is stable, add `*_promotion_environment` capabilities and
   retire the connection ones.
