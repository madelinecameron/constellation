# Mailchimp Marketing — Agent Permissioning Field Catalog

- **Connector path:** `svc-marketing/connector-mailchimp`
- **Provider docs reviewed:**
  - https://mailchimp.com/developer/marketing/api/
  - https://mailchimp.com/developer/marketing/api/lists/
  - https://mailchimp.com/developer/marketing/api/list-members/
  - https://mailchimp.com/developer/marketing/api/campaigns/
- **Capabilities covered:** 10

## Summary

Mailchimp Marketing v3.0 is a REST API. Auth is HTTP Basic with the API key as
the password (the username is ignored — adapter sends `anystring`); OAuth 2.0
is also supported but the API-key path is the default. The data center suffix
embedded in the key (`<key>-<dc>`, e.g. `us17`) determines the base host
`https://{dc}.api.mailchimp.com/3.0`. The permissioning hinges are uniformly
**`list_id`** (audience) and **`campaign_id`** — a typical Mailchimp account
contains a small handful of audiences and a growing list of campaigns; agents
should be pinned to specific ones. `email` is runtime input; the adapter
MD5-hashes (lowercased) before calling the per-member endpoints. The keystone
write surfaces are `add_or_update_member` (status-bypassing — can mark a
contact `subscribed` without double opt-in) and `send_campaign` (irreversible
real-world send).

## Capabilities

### `mailchimp.list_audiences` — List audiences

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `count`, `offset` | Pagination, bounded. | range |

Source for the `list_id` resolver binding everywhere else.

---

### `mailchimp.get_audience` — Get audience details

**Should-be-enum (currently free-text)**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-account allowlist via `mailchimp.list_audiences` | — | Mailchimp Lists API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Connector-wide allowlist root. | `allowlist` |

---

### `mailchimp.list_members` — List members of an audience

Same shape as `get_audience` plus optional `status` and pagination.

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Pin which audiences may be read. | `allowlist` |
| `status` | Enumerated. | enum |

---

### `mailchimp.get_member` — Get a single member

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Pin audience. | `allowlist` |
| `email` | Runtime input. Adapter MD5-hashes before lookup. | none |

---

### `mailchimp.add_or_update_member` — Upsert member (PUT)

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-account allowlist via `mailchimp.list_audiences` | — | Mailchimp Lists API |
| `status` | `string` | `subscribed` / `unsubscribed` / `cleaned` / `pending` / `transactional` | enum | Mailchimp Members API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | High-risk write — pin which audiences. | `allowlist` |
| `email` | Runtime input. | none (or external CRM allowlist) |
| `status` | `subscribed` bypasses double opt-in. Operators may want to force `pending` for compliance. | `allowlist` (e.g. `[pending]` only) |
| `merge_fields` | Per-audience `{tag: value}` object (e.g. `FNAME`, `LNAME`, custom). Schema cannot encode per-audience merge field shapes — documented inline. | capability-level deny if free-form is unacceptable |
| `tags` | Free-form tag names. | `max-items` |

**Format hints needed**

_None._

**Plumbing / excluded**

_None._

---

### `mailchimp.archive_member` — Soft-archive a member (DELETE)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Pin audience. | `allowlist` |
| `email` | Runtime input. | none |

Soft archive — the contact remains in the audience as `archived` and can be
re-added. Mailchimp's hard-delete (`/actions/delete-permanent`) is intentionally
not exposed here.

---

### `mailchimp.list_campaigns` — List campaigns

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-account allowlist via `mailchimp.list_audiences` | — | Mailchimp Lists API |
| `status` | `string` | `save` / `paused` / `schedule` / `sending` / `sent` | enum | Mailchimp Campaigns API |

Source for the `campaign_id` resolver binding on `get_campaign` and
`send_campaign`.

---

### `mailchimp.get_campaign` — Get campaign details

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `campaign_id` | `string` | per-account allowlist via `mailchimp.list_campaigns` | — | Mailchimp Campaigns API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `campaign_id` | Pin which campaigns may be read. | `allowlist` |

---

### `mailchimp.create_campaign` — Create draft campaign

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `list_id` | `string` | per-account allowlist via `mailchimp.list_audiences` | — | Mailchimp Lists API |
| `type` | `string` | `regular` / `plaintext` / `absplit` / `rss` / `variate` | enum | Mailchimp Campaigns API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `list_id` | Pin which audiences may be targeted. | `allowlist` |
| `subject_line`, `preview_text`, `title` | Free-text. | `max-length` |
| `from_name` | Free-text — appears in recipient inboxes. | `allowlist` |
| `reply_to` | Email — should be a known sender. | `allowlist` |

Draft only; does not send.

---

### `mailchimp.send_campaign` — Send a campaign immediately

**Should-be-enum**

| Field | Current type | Proposed values | Suggested format | Source |
|-------|--------------|-----------------|------------------|--------|
| `campaign_id` | `string` | per-account allowlist via `mailchimp.list_campaigns` | — | Mailchimp Campaigns API |

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `campaign_id` | Irreversible — mails real recipients. Strongly recommend capability-level deny for unattended agents, or `allowlist` to a vetted test campaign. | `allowlist` / capability-level deny |

---

## Cross-capability themes

- `list_id` appears on `get_audience`, `list_members`, `get_member`,
  `add_or_update_member`, `archive_member`, `list_campaigns`, `create_campaign`
  — connector-wide allowlist root. Bind to `mailchimp.list_audiences`.
- `campaign_id` appears on `get_campaign` and `send_campaign`. Bind to
  `mailchimp.list_campaigns`. Per-account enum.
- `email` is runtime input everywhere. Adapter MD5-hashes (lowercased) before
  hitting the per-member endpoints.
- `merge_fields` cannot be schema-constrained — per-audience tag shapes vary.
  Granting `add_or_update_member` is equivalent to full per-row write access on
  the audience.
- `send_campaign` is the only capability with irreversible real-world side
  effects (real email to real recipients). Treat as capability-level deny by
  default; allowlist a single rehearsal campaign for staging.
- Auth: API key suffix encodes the data center. If the operator rotates
  through OAuth 2.0, the adapter falls back to the `dc` credential key to
  derive the base URL.
