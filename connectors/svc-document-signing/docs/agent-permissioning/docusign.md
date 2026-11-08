# DocuSign eSignature — Agent Permissioning Field Catalog

- **Connector path:** `svc-document-signing/connector-docusign`
- **Provider docs reviewed:**
  - https://developers.docusign.com/docs/esign-rest-api/reference/
  - https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/
  - https://developers.docusign.com/docs/esign-rest-api/reference/templates/
  - https://developers.docusign.com/platform/auth/
- **Capabilities covered:** the 10 original capabilities field by field, plus the high-risk
  families of the extended set in [Extended capability families](#extended-capability-families).
  The connector declares 382 capabilities; the full list is in `docs/docusign.md`.

## Summary

DocuSign eSignature is REST + JSON, OAuth 2.0 (Authorization Code default, JWT
Grant for system-to-system). The permissioning hinge is uniformly
**`account_id`** — every API path is prefixed with `/accounts/{account_id}` and a
single OAuth user may belong to multiple DocuSign accounts (personal, employer,
consulting clients). The connector cannot infer one — agents should be pinned.
Secondary hinges are **`template_id`** (per-account allowlist via
`list_templates`) and **`envelope_id`** (runtime opaque). The keystone risk
surface is `create_envelope` with `status="sent"` — granting it is functionally
equivalent to authorizing outbound, legally-binding signing requests on the
operator's behalf.

The exception to the `account_id` hinge is the notary, request log and service
information capabilities. They call `/current_user`, `/diagnostics` or
`/service_information`, take no `account_id`, and act across every account the
connected user belongs to. See [Outside the account_id hinge](#outside-the-account_id-hinge).

`base_uri` (the per-user account host, e.g. `https://na3.docusign.net`) is NOT a
parameter — it is discovered from DocuSign's userinfo endpoint at OAuth time and
stored on the credential record. The adapter receives it via
`credentials.base_uri` and falls back to the demo environment if absent.

## Capabilities

### `docusign.list_envelopes` — List envelopes for an account

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Connector-wide allowlist root. | `allowlist` |
| `status` | Enum-bounded. | `enum` |
| `from_date`, `to_date` | Bounded by ISO 8601 dates. | `format: date-time` |
| `count` | Bounded (1-100). | `range` |

Source for envelope-status visibility scoping.

---

### `docusign.get_envelope` — Get envelope details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account read. | `allowlist` |
| `envelope_id` | Runtime opaque. Note: this capability does NOT take a folder/template filter — operators wanting envelope-scoped read need to enforce via `list_envelopes` allowlist or rely on capability-level controls. | none |

---

### `docusign.create_envelope` — Create envelope from template or documents

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `template_id` | `string` | per-account allowlist via `docusign.list_templates` | — | DocuSign API ref |
| `status` | `string` | `created`, `sent` | enum | DocuSign API ref |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | High-risk write — pin which accounts. | `allowlist` |
| `template_id` | Per-account allowlist; pins which templates may be instantiated. | `allowlist` |
| `status` | **Keystone.** `status="sent"` triggers an outbound, legally-binding signing email. Operators should generally lock this to `"created"` and require a separate `send_envelope` call (which can be denied/gated). | `enum`, capability-level deny on `sent` |
| `email_subject`, `email_blurb` | Free-text content delivered to signers. | `max-length` |
| `template_roles` | Array of role assignments — embeds external email addresses. **Operator must consider this an outbound-PII surface.** Schema cannot constrain shape. | capability-level review |
| `documents` | Inline base64 documents — arbitrary file content sent for signing. Per-document shape (DocuSign-defined) cannot be constrained by schema. | capability-level review |
| `recipients` | Per-envelope recipient definitions — embeds external email addresses. Same PII concerns as `template_roles`. | capability-level review |

**Plumbing / excluded**

_None._

---

### `docusign.send_envelope` — Transition draft envelope to sent

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `envelope_id` | Runtime opaque. By design, this is the gate operators set when they want agents to draft envelopes but require human review before sending. | none (capability-level gate) |

---

### `docusign.void_envelope` — Void an in-flight envelope

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `envelope_id` | Runtime opaque. Voiding cannot be undone. Operators should consider capability-level deny for agents handling third-party signing flows. | none |
| `voided_reason` | Free-text, surfaced to all signers via DocuSign's notification email. | `max-length` |

---

### `docusign.list_recipients` — List recipients for an envelope

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `envelope_id` | Runtime opaque. | none |
| `include_tabs` | Boolean. Including tabs exposes field-level signing data (signatures, dates, custom field values) — material for sensitive envelopes. | capability-level review |

---

### `docusign.list_templates` — List templates

Source for the `template_id` resolver binding everywhere else.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `count` | Bounded (1-100). | `range` |
| `search_text` | Free-text. | `max-length` |

---

### `docusign.get_template` — Get template details

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `template_id` | Per-account allowlist via `list_templates`. | `allowlist` |

---

### `docusign.download_document` — Download signed PDF (base64)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `envelope_id` | Runtime opaque. Downloading completed envelopes exposes legally-binding signed contracts. | capability-level review |
| `document_id` | Includes `"combined"` (full envelope + certificate of completion), `"certificate"`, `"portfolio"`, `"archive"`, or a specific document number. `"certificate"` exposes audit trail including IP addresses, timestamps, geolocation. | none |

---

### `docusign.get_envelope_status` — Lightweight status poll

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Pin per-account. | `allowlist` |
| `envelope_id` | Runtime opaque. | none |

---

## Extended capability families

Every capability below also takes `account_id` (pin it with an `allowlist`)
unless noted. All writes are `destructive: True`.

### Users, groups and permission profiles

`create_users`, `update_users`, `update_user`, `close_users`, `add_group_users`,
`remove_group_users`, `create_groups`, `update_groups`, `delete_groups`,
`create_permission_profile`, `update_permission_profile`, `delete_permission_profile`,
`update_user_settings`.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `new_users` | Each entry carries an email and optional `permissionProfileId`. Creating a user with an admin profile grants account administration. | capability-level review |
| `users`, `user_ids` | Which members are changed or closed. `close_users` ends a member's access. | `allowlist` via `list_users` |
| `group_id` | Group membership controls template sharing and signing group routing. | `allowlist` via `list_groups` |
| `permission_profile_id`, `settings` | Profile settings decide what every member of the profile may do, including account admin rights. | capability-level deny for agents |

### Shared access authorizations

`create_user_authorization`, `create_user_authorizations`, `update_user_authorization`,
`delete_user_authorization`, `delete_user_authorizations`.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `user_id` | The user whose envelopes become reachable. | `allowlist` via `list_users` |
| `agent_user_id` | The user who receives access. | `allowlist` via `list_users` |
| `permission` | `Send`, `Sign`, `Manage` or `Edit`. `Sign` lets the agent user sign on the principal's behalf. | `enum`, deny `Sign` and `Manage` |
| `end_date` | Omitted means the access never ends. | require a value |

### Connect (webhooks)

`create_connect_configuration`, `update_connect_configuration`,
`republish_connect_envelopes`, `create_connect_oauth_config`,
`update_connect_oauth_config`, `create_connect_secret`.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `configuration.urlToPublishTo` | Every matching envelope event, and with `includeDocuments` the signed PDFs, is posted to this URL. Pointing it at an outside host exfiltrates envelope data. | host `allowlist` |
| `configuration.allUsers`, `configuration.envelopeEvents` | Widen which envelopes are published. | capability-level review |
| `envelope_ids` (republish) | Sends past envelopes to the configured listener again. | capability-level review |

### Embedded UI views

`create_sender_view`, `create_correct_view`, `create_edit_view`,
`create_console_view`, `create_template_edit_view`,
`create_identity_manual_review_view` are destructive. The URL they return is a
signed-in DocuSign browser session. Whoever opens it can send, correct, void or
edit envelopes, or approve an identity check, outside the gateway. Grant them only
where a human opens the URL. `create_recipient_preview_view`,
`create_template_recipient_preview_view` and `create_shared_view` are read-only.

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `return_url` | The browser is sent here when the view closes. | host `allowlist` |

### Account settings and billing

`update_account_settings`, `update_password_rules` and
`update_permission_profile` change account-wide security. Billing reads
(`get_billing_plan`, `list_billing_invoices`, `list_billing_payments` and the
rest) are read-only and need an account administrator. `get_billing_plan` drops
card, bank account and payment processor details.

### Outside the account_id hinge

`get_notary`, `create_notary`, `update_notary`, `list_notary_journals`,
`list_notary_jurisdictions`, `get_notary_jurisdiction`, `create_notary_jurisdiction`,
`update_notary_jurisdiction`, `delete_notary_jurisdiction`,
`get_current_user_password_rules`, `list_request_logs`, `get_request_log`,
`delete_request_logs`, `get_request_log_settings`, `update_request_log_settings`,
`get_service_information`, `list_api_resources`.

These take no `account_id`, so an `account_id` allowlist does not limit them.
API request logs are per user and record calls made against every account the
user belongs to, so an agent pinned to one account can read another account's
envelope traffic through `list_request_logs` and `get_request_log`. Notary
settings apply to the user, not one account. Grant these capabilities
separately from envelope access, and deny the request log family to agents
that are pinned to one account. `get_request_log` masks auth headers and known
secret fields, but the log still holds full request and response bodies.

## Cross-capability themes

- **`account_id` is the allowlist root.** Every account-scoped capability
  requires it and the DocuSign URL path is account-scoped. The notary, request
  log and service information capabilities are the exception (see above). A single OAuth user may have
  access to multiple accounts; the connector cannot pick one. Operators should
  pin agents to a single `account_id` (or a small allowlist).
- **`template_id` is per-account.** Bind to `docusign.list_templates` with
  `x-enum-depends-on: [account_id]`. Pinning templates is the cleanest way to
  bound what an agent can send: a template encodes recipient roles, document
  content, and field placement.
- **`envelope_id` is runtime opaque.** No resolver binding. Agents must
  discover envelopes via `list_envelopes` or `create_envelope`.
- **`create_envelope` is the keystone risk.** Granting it with
  `status="sent"` is functionally equivalent to authorizing the agent to send
  legally-binding signing requests under the operator's name. The default in
  schema is `status="created"` — operators should generally keep agents on the
  two-step flow (create draft → human review → `send_envelope`).
- **`download_document` exposes signed PDFs and audit trails** (IP, timestamps,
  geolocation via the certificate of completion). Treat as a sensitive read.
- **`voided_reason` is recipient-visible.** Free-text content surfaced via
  DocuSign's notification email to every signer on the envelope.
- **`base_uri` is per-user, not per-account.** It lives on the credential
  record (populated from DocuSign's userinfo endpoint at OAuth time) and is
  invisible to agents — they cannot redirect API calls to a different DocuSign
  region.
- **Auth modes — same permissioning surface.** Whether the backend used
  Authorization Code Grant (8h access tokens + refresh) or JWT Grant
  (system-to-system, no user context), the adapter receives the same
  `{access_token, base_uri}` and the permissioning model is identical.
