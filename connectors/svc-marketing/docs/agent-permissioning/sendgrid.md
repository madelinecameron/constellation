# SendGrid — Agent Permissioning Field Catalog

- **Connector path:** `svc-marketing/connector-sendgrid`
- **Provider docs reviewed:**
  - https://www.twilio.com/docs/sendgrid/api-reference
  - https://www.twilio.com/docs/sendgrid/api-reference/mail-send/mail-send
  - https://www.twilio.com/docs/sendgrid/api-reference/transactional-templates/
  - https://www.twilio.com/docs/sendgrid/api-reference/contacts/
  - https://www.twilio.com/docs/sendgrid/api-reference/lists/
  - https://www.twilio.com/docs/sendgrid/api-reference/suppressions-global-suppressions/
  - https://www.twilio.com/docs/sendgrid/api-reference/stats/
  - https://www.twilio.com/docs/sendgrid/api-reference/senders/
- **Capabilities covered:** 10

## Summary

SendGrid is a REST v3 API. Auth is a static API key sent as
`Authorization: Bearer SG.xxxx`; there is no OAuth refresh flow, so credential
rotation is a key swap. The base host is `https://api.sendgrid.com/v3`.

The keystone permissioning lever is **`from_email`** on `send_mail` — it is
the sender identity that lands in recipient inboxes and the only piece of the
send payload SendGrid validates against the account's verified senders.
Operators should pin `from_email` to a per-credential allowlist resolved from
`sendgrid.list_senders`. Granting `send_mail` without an allowlist effectively
hands the agent the full set of verified senders on the account.

Secondary hinges:

- **`template_id`** — resolver-binds to `sendgrid.list_templates` (dynamic
  templates only). Allowlisting here pins the agent to vetted message bodies
  and shifts free-text risk from `content` to `dynamic_template_data`.
- **`list_id`** — resolver-binds to `sendgrid.list_lists`. Used by
  `get_list` and `add_contacts`.

Unbounded read-surfaces: `send_mail.subject`, `send_mail.content`, and
`send_mail.personalizations.to` (recipient list). The connector does not
clamp these; the permissioning layer should impose `max-length` and a
per-tenant recipient cap.

The only mutations are `send_mail` (irreversible — real email to real
recipients) and `add_contacts` (audience-growth surface). Treat both as
deny-by-default in low-trust contexts.

## Capabilities

### `sendgrid.send_mail` — Send transactional email

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `from_email` | `string` (email) | per-credential allowlist via `sendgrid.list_senders` | — | SendGrid verified senders |
| `template_id` | `string` | per-account allowlist via `sendgrid.list_templates` | — | SendGrid dynamic templates |
| `content_type` | `string` | `text/plain` / `text/html` | enum | SendGrid Mail Send API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `from_email` | Keystone lever. Determines sender identity in recipient inbox. | `allowlist` (resolver-bound) |
| `to` | Unbounded recipient list. SendGrid permits up to 1,000 per personalization; the connector does not clamp. | `max-items` per-tenant cap |
| `subject` | Free-text — appears in recipient inboxes. | `max-length` |
| `content` | Free-text email body; full template-bypass surface. | `max-length`, or deny in favor of `template_id` |
| `template_id` | Pinning here forces messages through vetted templates. | `allowlist` (resolver-bound) |
| `dynamic_template_data` | Free-form handlebars data — per-template variable shapes vary. Schema cannot encode the union. | capability-level deny if free-form is unacceptable |
| `reply_to`, `from_name` | Inbox-visible. | `allowlist` |

Irreversible. Recommend capability-level deny for unattended agents, or
allowlist `from_email` + `template_id` to a single vetted rehearsal pair.

---

### `sendgrid.list_templates` — List dynamic templates

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `generations`, `page_size` | Enumerated / bounded. | enum / range |

Source for the `template_id` resolver binding on `send_mail` and `get_template`.

---

### `sendgrid.get_template` — Get template details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `template_id` | `string` | per-account allowlist via `sendgrid.list_templates` | — | SendGrid templates API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `template_id` | Pin which templates may be inspected. | `allowlist` |

---

### `sendgrid.list_contacts` — List marketing contacts

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _none_ | Read-only enumeration of the marketing contact database. PII exposure. | capability-level scope |

---

### `sendgrid.add_contacts` — Upsert marketing contacts (PUT)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_ids[]` | `string` | per-account allowlist via `sendgrid.list_lists` | — | SendGrid lists API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `contacts` | Bulk upsert (up to 30,000 per call). Grows the marketing audience quickly. | `max-items` per-tenant cap |
| `contacts[].email` | Runtime input. PII write surface. | none (or external CRM allowlist) |
| `contacts[].custom_fields` | Free-form `{field_id: value}` object. Schema cannot encode per-account custom field shapes. | capability-level deny if free-form is unacceptable |
| `list_ids` | Pin which marketing lists may grow. | `allowlist` |

Recommend deny-by-default in low-trust; allowlist a single staging list when enabled.

---

### `sendgrid.list_lists` — List marketing lists

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `page_size` | Bounded. | range |

Source for the `list_id` resolver binding on `get_list` and `add_contacts`.

---

### `sendgrid.get_list` — Get list details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-account allowlist via `sendgrid.list_lists` | — | SendGrid lists API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Pin which lists may be read. | `allowlist` |
| `contact_sample` | Boolean — enables PII leakage when true. | force `false` for unattended agents |

---

### `sendgrid.list_suppressions` — Global unsubscribes

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `start_time`, `end_time` | Unix timestamps; bounded by SendGrid. | range |
| `limit`, `offset` | Pagination, bounded. | range |

Compliance-critical read — addresses on this list will not receive mail
regardless of `send_mail` calls. Useful as a pre-send gate.

---

### `sendgrid.get_email_stats` — Aggregated stats

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `aggregated_by` | `string` | `day` / `week` / `month` | enum | SendGrid stats API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `start_date`, `end_date` | Date range. Long ranges trigger large responses. | range / max-span |

---

### `sendgrid.list_senders` — Verified senders

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| _none_ | Read-only enumeration. | capability-level scope |

Source for the `from_email` resolver binding on `send_mail`. This is the
single most important enumeration capability — every other permissioning
decision around outbound mail depends on it.

---

## Cross-capability themes

- `from_email` is the keystone permissioning lever for `send_mail`. Bind to
  `sendgrid.list_senders`. Without an allowlist here, an agent with
  `send_mail` can spoof any verified sender on the account.
- `template_id` appears on `send_mail` and `get_template`. Bind to
  `sendgrid.list_templates`. Pinning `template_id` is the most effective way
  to neutralize the free-text `subject` / `content` surfaces.
- `list_id` appears on `get_list` and `add_contacts.list_ids[]`. Bind to
  `sendgrid.list_lists`.
- `send_mail` is the only capability with irreversible real-world side
  effects (real email to real recipients). Treat as capability-level deny by
  default; allowlist a single rehearsal `from_email` + `template_id` pair for
  staging.
- `add_contacts` grows the marketing audience and writes PII; deny-by-default
  in low-trust. `dynamic_template_data` and `contacts[].custom_fields` are
  the only free-form objects the schema cannot constrain.
- Auth: static API key, no OAuth refresh. Rotation = key swap. Credentials
  accept `api_key` (preferred) or `access_token` (compat with OAuth providers).
