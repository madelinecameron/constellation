# ngrok Connector — Target Schema Spec

Target `parameter_schema` for every ngrok capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
and the connector spec at
[`../docs/ngrok.md`](../docs/ngrok.md).

## References

- Conventions: `capability-schema-conventions.md`
- Spec: `../docs/ngrok.md`
- Provider docs: <https://ngrok.com/docs/api>

## Design decisions (settled)

1. **API key is the only credential.** Operators mint the key at
   `dashboard.ngrok.com/api` (NOT the agent authtoken from the same page,
   which is for the `ngrok` client process). The adapter sends
   `Authorization: Bearer <api_key>` plus a mandatory `Ngrok-Version: 2`
   header on every request — omitting that header returns 426 with no body.
2. **Pagination is cursor-based.** ngrok pages via `before_id`. All list
   capabilities accept `{limit, before_id}` and surface the upstream
   `next_page_uri` for callers to parse, plus the parsed items.
3. **`limit` is clamped to 100** (ngrok's documented maximum). Values
   above 100 are silently clamped rather than rejected, matching ngrok's
   own behavior.
4. **Both legacy tunnels and modern endpoints are exposed.** ngrok renamed
   the abstraction mid-flight; the API still surfaces both. `list_tunnels`
   shows live agent connections, `list_endpoints` shows the modern
   abstract terminations (ephemeral, edge, cloud). Open question in the
   spec about which is canonical today; we expose both until we know.
5. **Every write is flagged `destructive`.** Any capability that is not a
   `list_` or `get_` read sets `destructive: true`, and the platform's
   destructive gate is the confirmation step. No capability takes a
   `confirm` parameter and the adapter does no local confirm check.
   `create_api_key` and `create_authtoken` are in this set because they
   mint long-lived credentials, and with `owner_id` an admin key can mint
   them for another user.
6. **`restart_agent` is destructive too.** It is a graceful reconnect,
   but it briefly drops the agent's live tunnels.
7. **`create_api_key` and `create_authtoken` surface the one-time
   `token` secret to the caller.** Spec is explicit: redaction is the
   backend audit log's job, not the adapter's. The compensating control
   is that `list_api_keys` and `list_authtokens` defensively
   `scrub.drop(..., ["token"])` per-item in case a future API version
   ever leaks the secret from a list endpoint.
8. **Region enum is fixed.** `us`, `us-cal-1`, `eu`, `ap`, `au`, `sa`,
   `jp`, `in`. The adapter rejects other values with `BAD_REQUEST`.
9. **`get_edge` uses dependent enums.** `edge_id` resolver-binds to
   `list_edges` parameterized by the caller-chosen `edge_type` via
   `x-enum-from-args`. This lets the UI/agent pick the family first and
   only then enumerate edges of that family.
10. **`list_ip_policy_rules` filters client-side.** ngrok's endpoint is
    account-wide; we accept an optional `ip_policy_id` parameter and
    filter the response by `ip_policy.id` matching. If upstream ever
    adds native filtering, the same parameter passes through.
11. **Auth credentials shape:** `{"api_key": "<ngrok-api-...>"}`. No
    tenant / account scoping is needed — ngrok keys are account-bound.

## Auth setup (operator notes)

1. Sign in at <https://dashboard.ngrok.com> → **API** → **API Keys** →
   **New API Key**.
2. Name it and save. The key is shown once; copy it.
3. Paste into the Clawband Connect form. The adapter sends
   `Authorization: Bearer <api_key>` and `Ngrok-Version: 2` on every
   call.
4. **Distinct from the agent authtoken.** ngrok exposes two credentials
   in the same dashboard: (a) **API key** — used here, for the
   management API; (b) **authtoken** / **tunnel credential** — used by
   the `ngrok` agent process to register tunnels. The connector lets you
   manage authtokens via the API (`list_authtokens` / `create_authtoken`
   / `delete_authtoken`), but the API itself is authenticated with an
   API key.

There is no refresh flow. Re-mint and rotate via Clawband when needed;
expired keys surface as `INVALID_TOKEN` from the verify sweep.

## Shared property builders

```python
_LIMIT_PROP = {"type": "integer", "minimum": 1, "maximum": 100, "default": 50}
_BEFORE_ID_PROP = {"type": "string"}
_REGION_PROP = {
    "type": "string",
    "enum": ["us", "us-cal-1", "eu", "ap", "au", "sa", "jp", "in"],
}
_EDGE_TYPE_PROP = {
    "type": "string",
    "enum": ["https", "tcp", "tls"],
    "default": "https",
}
_FILTER_PROP = {"type": "string"}  # CEL expression ngrok applies server side
_DM_PROPS = {"description": {"type": "string"}, "metadata": {"type": "string"}}
```

- `_ref(description, list_cap, list_key, label)` builds a string id prop with
  `x-enum-from`, value path and label path pointing at `list_cap`.
- `_cap(capability_id, description, properties, required=(), destructive=False)`
  builds a full capability declaration. The routed capabilities use it.

## Per-capability target schemas

See `capabilities.py` for the concrete declarations. Summary:

| Capability                       | Required params                          | Notes                                          |
|----------------------------------|------------------------------------------|------------------------------------------------|
| `ngrok.list_tunnels`             | —                                        | cursor pagination                              |
| `ngrok.get_tunnel`               | `tunnel_id`                              |                                                |
| `ngrok.stop_tunnel`              | `tunnel_id`                              | not in the ngrok API; returns `BAD_REQUEST`    |
| `ngrok.list_endpoints`           | —                                        | modern resource                                |
| `ngrok.get_endpoint`             | `endpoint_id`                            |                                                |
| `ngrok.list_reserved_domains`    | —                                        |                                                |
| `ngrok.create_reserved_domain`   | `domain`                                 | destructive; optional region/description/metadata |
| `ngrok.delete_reserved_domain`   | `domain_id`                              | destructive                                    |
| `ngrok.list_reserved_addrs`      | —                                        |                                                |
| `ngrok.create_reserved_addr`     | —                                        | destructive; all fields optional               |
| `ngrok.delete_reserved_addr`     | `addr_id`                                | destructive                                    |
| `ngrok.list_api_keys`            | —                                        | defensively scrubs `token` per-item            |
| `ngrok.create_api_key`           | `description`                            | destructive; returns one-time secret `token`   |
| `ngrok.delete_api_key`           | `key_id`                                 | destructive                                    |
| `ngrok.list_authtokens`          | —                                        | defensively scrubs `token` per-item            |
| `ngrok.create_authtoken`         | `description`                            | destructive; one-time `token`; optional ACL    |
| `ngrok.delete_authtoken`         | `cred_id`                                | destructive                                    |
| `ngrok.list_agents`              | —                                        | tunnel_sessions; naming gap in spec            |
| `ngrok.restart_agent`            | `session_id`                             | destructive (briefly drops live tunnels)       |
| `ngrok.stop_agent`               | `session_id`                             | destructive (drops live tunnels)               |
| `ngrok.list_edges`               | —                                        | `edge_type` (https/tcp/tls)                     |
| `ngrok.get_edge`                 | `edge_type`, `edge_id`                   | dependent enum on `edge_type`                  |
| `ngrok.list_ip_policies`         | —                                        |                                                |
| `ngrok.list_ip_policy_rules`     | —                                        | optional `ip_policy_id` client-filter          |
| `ngrok.add_ip_policy_rule`       | `ip_policy_id`, `cidr`, `action`         | destructive                                    |
| `ngrok.delete_ip_policy_rule`    | `rule_id`                                | destructive                                    |

Capabilities added for full API coverage (IP restrictions, agent ingresses,
TLS and SSH certificates, event streaming, vaults and secrets, service and bot
users, application sessions and users, AI gateway keys, plus get/update for
the resources above) are listed with their HTTP routes and required params in
[`../docs/ngrok.md`](../docs/ngrok.md#full-api-coverage). They are declared with
the `_cap` and `_ref` builders in `capabilities.py` and dispatched through the
`_ROUTES` table in `adapter.py`.

## Response scrubbing

Per [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md):

- **`list_api_keys`** — `scrub.drop(item, ["token"])` per-item. Defensive
  — the metadata endpoint shouldn't include the secret, but if a future
  API version ever does, a narrow `list_api_keys` capability must not
  become a credential-extraction primitive.
- **`list_authtokens`** — same defensive `scrub.drop(item, ["token"])`.
- **`create_api_key`** — surface the `token` secret. Spec explicitly
  requires it; audit log redacts downstream.
- **`create_authtoken`** — same — surface the secret.
- **`get/update_api_key`, `get/update_authtoken`, `list/get/update_ai_gateway_api_key(s)`**
  drop `token`. `create_ai_gateway_api_key` surfaces it once, like
  `create_api_key`.
- **Vault secrets and AI gateway provider keys** drop the write-only `value`
  from every response.
- **Event destinations** drop `auth.creds.aws_secret_access_key`,
  `datadog.api_key` and `azure_logs_ingestion.client_secret` from `target`.
- All other endpoints return resource metadata that is the product, not
  credential material.

## Validation checklist

- [x] Required `Ngrok-Version: 2` header set on every request.
- [x] Every non-read capability is flagged `destructive`.
- [x] List capabilities accept and surface cursor pagination.
- [x] `limit` clamped to ngrok's max of 100.
- [x] Region values validated against documented enum.
- [x] One-time secrets returned by create endpoints, defensively scrubbed
      on list endpoints.
- [x] Dependent enum on `get_edge` (`edge_id` filters by `edge_type`).
- [x] `pytest -x` clean.

## Known follow-ups / open spec questions

1. **Endpoints vs tunnels — which view is canonical today?** Spec
   explicitly flags this. We expose both; once we confirm which the API
   returns for a paid v2 account in 2026, deprecate the other.
2. **Tunnel-session naming.** ngrok docs renamed `tunnel_sessions` →
   `agents` in places but the API path is still `/tunnel_sessions`.
   Adapter uses the path; capability ids use `agent` for readability.
3. **Edges (paid tier).** Free accounts get empty lists, paid accounts
   get edges. The adapter does not gate; upstream `402` will surface as
   `BAD_REQUEST` via the HTTPClient's default mapping.
4. **TLS termination / OIDC / OAuth modules on edges.** Out of scope for
   v0.1.0 — adds significant per-edge surface.
5. **Endpoint configurations (per-endpoint IP policies).** Out of scope;
   IP policies surfaced here are account-scoped.
6. **Soft-deleted resources** can briefly appear in list reads after
   delete returns 204. Callers must re-poll if they need strong-read
   semantics.
