# Okta — Agent Permissioning Field Catalog

- **Connector path:** `svc-auth-sso/connector-okta`
- **Provider docs reviewed:**
  - https://developer.okta.com/docs/reference/core-okta-api/
  - https://developer.okta.com/docs/reference/api/users/
  - https://developer.okta.com/docs/reference/api/groups/
  - https://developer.okta.com/docs/reference/api/apps/
  - https://developer.okta.com/docs/reference/rate-limits/
- **Capabilities covered:** 10

## Summary

Okta is a tenant-rooted identity provider. The keystone permissioning hinge is
**`domain`** — the Okta tenant hostname. It is fixed by credentials, not
exposed as a runtime parameter, so agents cannot pivot across orgs without an
operator-initiated credential rotation.

The connector supports two auth modes:

- **SSWS API token** — `Authorization: SSWS <api_token>`. Admin-scoped; the
  token inherits whatever role the issuing admin holds. Operators MUST rotate
  these on a defined cadence and revoke on personnel change. There is no scope
  granularity on SSWS — granting any capability that mutates state with an
  SSWS token effectively grants org-admin capability.
- **OAuth 2.0 bearer** — `Authorization: Bearer <access_token>`. Scope-based
  (e.g. `okta.users.read`, `okta.users.manage`, `okta.groups.read`,
  `okta.groups.manage`). **OAuth mode is preferred** wherever the operator
  has provisioned an OAuth service app.

Inside the tenant, the secondary hinges are `user_id` and `group_id` (both
opaque, both sourced from list capabilities via `x-enum-from`). `application_id`
is listed but inert — no per-app mutating capability is exposed yet.

High blast-radius capabilities (`create_user`, `deactivate_user`,
`add_user_to_group`, `remove_user_from_group`) are flagged `default: False` in
the scope options so operators must opt in. Granting them is broadly
equivalent to granting org-wide identity lifecycle control under SSWS.

## Capabilities

### `okta.list_users` — List users

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `filter` | SCIM filter expression — arbitrarily expressive. Cannot be constrained at schema level. | capability-level deny if user enumeration is sensitive |
| `q` | Free-text search across firstName/lastName/email. Broad read surface. | none |
| `search` | SCIM search — even richer than `filter`. | capability-level deny if filter is too permissive |
| `limit` | Bounded (1-200). | range |
| `after` | Opaque pagination cursor extracted from `Link` header. | none |

Source for the `user_id` resolver binding everywhere else.

---

### `okta.get_user` — Get user by ID

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `user_id` | `string` | per-tenant allowlist via `okta.list_users` | — | Okta API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Opaque tenant-scoped ID. | `allowlist` |

---

### `okta.create_user` — Create a user (HIGH BLAST RADIUS)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `profile` | Free-form object. Per-tenant Universal Directory schema extensions make the full property set unknowable to the connector. Granting this is equivalent to full identity provisioning. | capability-level deny by default |
| `credentials` | Free-form. Can carry passwords, recovery questions, IdP federation hints. | capability-level deny by default |
| `groupIds` | Adds the new user to the listed groups at creation time. Bypasses any per-group binding check on `add_user_to_group`. | capability-level deny by default |
| `activate` | If true, the user is immediately able to authenticate. | none (semantics are captured by capability grant) |

**Format hints needed**

- `profile.email` carries `format: email` in the schema.

**Plumbing / excluded**

_None._

---

### `okta.deactivate_user` — Deactivate a user (HIGH BLAST RADIUS)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Tenant-opaque. Deactivation cuts SSO and revokes sessions immediately; second invocation is required to fully delete. | `allowlist`; capability-level deny by default |
| `sendEmail` | Whether Okta sends a deactivation notification. | none |

Operators wanting a "tombstone but recoverable" stance should grant this but
deny any future `delete_user` capability.

---

### `okta.list_groups` — List groups

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `filter` / `q` / `search` | Same SCIM concerns as `list_users`. | none |
| `limit` | Bounded (1-200). | range |
| `after` | Opaque cursor. | none |

Source for the `group_id` resolver binding.

---

### `okta.list_group_members` — List users in a group

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `group_id` | Tenant-opaque. Reveals group composition (potentially sensitive: "members of EXEC group"). | `allowlist` |
| `limit` / `after` | Bounded paging. | range / none |

---

### `okta.add_user_to_group` — Grant group membership (HIGH BLAST RADIUS)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `group_id` | `string` | per-tenant allowlist via `okta.list_groups` | — | Okta API ref |
| `user_id` | `string` | per-tenant allowlist via `okta.list_users` | — | Okta API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `group_id` | Group membership typically maps to app entitlements (e.g. "Salesforce-Admins"). Adding the wrong user to the wrong group can grant entitlements the operator did not intend. | `allowlist`; capability-level deny by default |
| `user_id` | Identifies who receives the entitlement. | `allowlist` |

---

### `okta.remove_user_from_group` — Revoke group membership (HIGH BLAST RADIUS)

Same shape as `add_user_to_group`. Removing a user from the wrong group can
revoke access mid-task. Capability-level deny by default; pair with allowlists
on both IDs when granted.

---

### `okta.list_applications` — List Okta-registered applications

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `filter` / `q` | Free-form. | none |
| `limit` / `after` | Bounded paging. | range / none |

No `application_id` binding declared anywhere yet — no consumer capability.

---

### `okta.list_user_applications` — List a user's assigned apps (appLinks)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | Reveals which apps a user can launch. | `allowlist` |

## Cross-capability themes

- **`domain` is credential-bound, never a parameter.** Tenant-level fence
  cannot be bypassed by an agent. Operator-rotated credentials are the only
  way to change tenant.
- **`user_id` and `group_id` are tenant-opaque** — bind via `okta.list_users`
  and `okta.list_groups`. No cross-tenant collision risk because the tenant
  itself is fixed.
- **`application_id` is currently inert** — `list_applications` lists, but no
  capability consumes it. Future `assign_user_to_app` / `assign_group_to_app`
  capabilities would unlock a binding to `okta.list_applications`.
- **`profile` and `credentials` (create_user) cannot be schema-constrained.**
  Universal Directory schema extensions and the polymorphic `credentials`
  block make these free-form. Granting `create_user` is equivalent to full
  user-provisioning rights.
- **`filter`/`q`/`search` on every list endpoint is unconstrainable.** SCIM
  filter syntax is too expressive to express as a JSON schema constraint.
  Treat list endpoints as broad read surfaces; deny entirely if user
  enumeration is sensitive.
- **SSWS tokens are admin-scoped — operator must rotate.** There is no
  per-capability scope when using SSWS; the connector cannot reduce the
  blast radius of a stolen SSWS token. Prefer OAuth mode where possible and
  treat SSWS rotation as an operator responsibility (not the connector's).
- **High blast-radius mutations** (`create_user`, `deactivate_user`,
  `add_user_to_group`, `remove_user_from_group`) are grouped in a single
  `default: False` scope option so operators must explicitly opt in.
