# Auth0 — Agent Permissioning Field Catalog

- **Connector path:** `svc-auth-sso/connector-auth0`
- **Provider docs reviewed:**
  - https://auth0.com/docs/api/management/v2
  - https://auth0.com/docs/api/management/v2/users
  - https://auth0.com/docs/api/management/v2/connections
  - https://auth0.com/docs/api/management/v2/clients
  - https://auth0.com/docs/api/management/v2/roles
  - https://auth0.com/docs/api/management/v2/logs
  - https://auth0.com/docs/secure/tokens/access-tokens/management-api-access-tokens
- **Capabilities covered:** 10

## Summary

Auth0 Management API v2 is the admin surface for an Auth0 tenant. Auth is
OAuth 2.0 **Client Credentials** (M2M) against `https://{tenant}/oauth/token`
with `audience` pinned to `https://{tenant}/api/v2/`. The connector stores
`tenant_domain`, `client_id`, and `client_secret`. Tokens are admin-level —
the M2M application's authorized Management API scopes determine the actual
ceiling. **Client secret rotation is the operator's responsibility.**

The permissioning hinges are:

- **`tenant_domain`** (outermost, credential-only) — the keystone fence. Pin
  via credentials; never accept as a parameter. An operator's account may
  span multiple tenants (dev / staging / prod, multi-region).
- **`user_id`** — runtime opaque, sourced from `list_users`. Format varies
  by strategy: `auth0|...`, `google-oauth2|...`, `samlp|conn|...`.
- **`connection`** (per-tenant) — connection name; source from
  `list_connections`. Required for `create_user`; the connection's strategy
  decides which user fields are accepted/required.
- **`role_id`** (per-tenant) — `rol_*`; source from `list_roles`.

Three capabilities are **HIGH BLAST RADIUS** — capability-level deny by
default:

- `create_user` — writes to tenant identity store (and `app_metadata` is
  often consulted in authorization decisions).
- `delete_user` — irreversible.
- `assign_roles_to_user` — direct authorization grant.

Two read capabilities (`list_logs`, `get_user_logs`) return tenant audit
events including IPs, user-agents, email addresses, MFA challenges, and
failed-login reasons — **flag for redaction in low-trust grants**.

The `q` parameter on `list_users` and `list_logs` is a Lucene-like query
passed verbatim to Auth0 (`search_engine=v3`). Schema cannot constrain it;
granting either capability is equivalent to allowing arbitrary filter over
that surface.

## Capabilities

### `auth0.list_users` — Search users in the tenant

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `q` | Lucene-like filter reaches Auth0 verbatim. Cannot be schema-constrained. Granting this capability is equivalent to full read of the user directory. | capability-level only |
| `search_engine` | Pinned to `v3`. | enum |
| `connection` | Optional per-connection scope. Not a security fence — operator may pass any value. | none |
| `per_page` | Bounded (1-100). | range |
| `page` | Zero-based. | range |
| `fields` | Response-shape projection. Not a security boundary. | none |

Source for the `user_id` resolver binding everywhere else.

---

### `auth0.get_user` — Fetch a single user

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Runtime opaque; sourced from `list_users`. No tenant cross-talk because the tenant is fenced via credentials. | none |
| `fields` | Projection. | none |

---

### `auth0.create_user` — Create a new user in a connection

**HIGH BLAST RADIUS** — capability-level deny by default.

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `connection` | `string` | per-tenant allowlist via `auth0.list_connections` | — | Auth0 API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `connection` | The connection's strategy determines which fields are accepted. Pin to one or a few. | `allowlist` |
| `email` | PII; format-checked. | `format: email` |
| `password` | Plaintext initial password (DB connections only). Subject to connection password policy. | capability-level only |
| `email_verified` / `phone_verified` | Bypassing verification is an account-takeover vector. | deny in low-trust grants |
| `user_metadata` | Per-tenant free-form JSON. Schema cannot encode. User-editable shape. | capability-level only |
| `app_metadata` | Per-tenant free-form JSON, **often used in authorization decisions** (roles/plan/tenancy). Writing here can escalate privilege without touching the roles API. | deny in low-trust grants |

**Format hints needed**

`email` carries `format: email`. `picture` carries `format: uri`.

**Plumbing / excluded**

_None._

---

### `auth0.delete_user` — Delete a user

**HIGH BLAST RADIUS** — irreversible. Capability-level deny by default.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Runtime opaque. No additional scoping — the tenant fence is the only boundary. | none (capability-level deny) |

---

### `auth0.list_connections` — List tenant connections

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `strategy` | Optional filter (`auth0`, `google-oauth2`, `samlp`, etc.). | none |
| `name` | Exact-name filter. | none |
| `per_page` | Bounded (1-100). | range |

Source for the `connection` binding on `create_user` and the optional filter
on `list_users`.

---

### `auth0.list_clients` — List Auth0 applications

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `app_type` | Filter by app type (`native`, `spa`, `regular_web`, `non_interactive`). | enum |
| `is_global` | Filter the special global client. | none |
| `is_first_party` | Filter first-party apps. | none |
| `per_page` | Bounded (1-100). | range |

Read-only. Client objects include `client_id` but not `client_secret` unless
the M2M token has `read:client_keys`.

---

### `auth0.list_roles` — List RBAC roles

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `name_filter` | Prefix filter (case-insensitive). | none |
| `per_page` | Bounded (1-100). | range |

Source for the `role_id` binding on `assign_roles_to_user`.

---

### `auth0.assign_roles_to_user` — Grant roles to a user

**HIGH BLAST RADIUS** — direct authorization grant. Capability-level deny by
default.

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `roles[*]` | `string` | per-tenant allowlist via `auth0.list_roles` | — | Auth0 API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Runtime opaque. | none |
| `roles` | Non-empty list of `rol_*`. Any role can be assigned — including admin-equivalents — depending on what the tenant defines. Pair with a role allowlist. | `allowlist` |

---

### `auth0.list_logs` — Read tenant audit logs

**Sensitive PII / security events** — flag for redaction in low-trust grants.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `q` | Lucene-like log filter passed verbatim. Cannot be schema-constrained. | capability-level only |
| `from` | Log ID cursor. Opaque. | none |
| `take` | Bounded (1-100). | range |
| `per_page` / `page` | Bounded. | range |
| `fields` | Projection. | none |

Logs contain: `ip`, `user_agent`, `user_name`, `user_id`, `client_id`,
`details` (which may include failure reasons, MFA challenges, scopes
requested). Redact PII before surfacing in low-trust contexts.

---

### `auth0.get_user_logs` — Read audit logs for one user

Same PII sensitivity as `list_logs`.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Runtime opaque. | none |
| `per_page` / `page` | Bounded. | range |

## Cross-capability themes

- **`tenant_domain` is the only true fence.** It lives in credentials, never in
  parameters. A grant rooted in the wrong tenant cannot be saved by anything in
  the parameter schema. Treat credential provisioning as the primary gate.
- **`client_secret` rotation is the operator's responsibility.** Management
  API tokens minted from a leaked secret are admin-level. Constellation does not
  rotate; the operator should rotate quarterly (or on incident).
- **`connection`, `role_id` are per-tenant allowlist roots.** Bind via
  `list_connections` / `list_roles`. There is no `list_role_permissions`
  capability in v1 — operators inspect role contents in the Auth0 dashboard.
- **`user_id`** carries strategy prefix and is runtime opaque. Cross-strategy
  collisions are not possible (Auth0 namespaces by strategy).
- **`q` on `list_users` and `list_logs`, and `user_metadata`/`app_metadata`
  on `create_user`** are runtime-opaque surfaces. Schema cannot encode shape.
  Granting either capability is effectively unconstrainable inside the tenant
  fence.
- **Three capabilities are deny-by-default** at the capability layer:
  `create_user`, `delete_user`, `assign_roles_to_user`. The connector
  separates them into a `write` scope so operators can grant the safe read
  surface without thinking through each individually.
- **Two read capabilities (`list_logs`, `get_user_logs`) are PII surfaces.**
  Flag for redaction in low-trust grants even though they are read-only.
- **No transitive tenant lock-down gap.** Unlike Monday's `delete_item` or
  Asana's `get_task`, every Auth0 capability is implicitly scoped by the
  tenant credentials — there is no path to leak across tenants via the
  Management API.
