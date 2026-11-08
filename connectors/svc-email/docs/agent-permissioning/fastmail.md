# Fastmail — Agent Permissioning Field Catalog

- **Connector path:** `svc-email/connector-fastmail`
- **Provider docs reviewed:**
  - RFC 8620 — JMAP core <https://www.rfc-editor.org/rfc/rfc8620>
  - RFC 8621 — JMAP for Mail <https://www.rfc-editor.org/rfc/rfc8621>
  - Fastmail JMAP overview <https://www.fastmail.com/dev/>
- **Capabilities covered:** 10

## Summary

Fastmail uses JMAP — JSON-over-HTTP with **multiplexed method calls** at a
single `apiUrl`. Every method takes an `accountId`, so the permissioning
hinges are different from Gmail/Outlook: there is no "scope" the user
consents to. Instead, a Fastmail **API token** (static Bearer, generated in
the Fastmail UI) is presented per call; the token's owner is the account.
The connector resolves `accountId` from the JMAP session by default and
exposes it as a parameter so operators can pin the connector grant to a
specific account.

The two permissioning anchors are:

1. **`accountId`** — usually one per credential, but exposed as a param so
   policy can lock it and so operators can scope multi-account grants.
2. **`mailboxId`** — every Email/query, move, and send call references a
   mailbox; operators bound the connector's read/write surface by
   allowlisting which mailboxes the agent can touch.

The keystone capability is `fastmail.send_email` (recipient allowlist).
The high-risk read knob is `fastmail.list_emails.filter` — JMAP's
`Email/query` `filter` is a **recursive condition tree** (FilterCondition vs
FilterOperator); the connector also exposes flat keys like `text` and `from`
that are the easier-to-policy read surface.

## Capabilities

### `fastmail.list_mailboxes` — list mailboxes

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Resolver to the JMAP account. Lock to a single account per grant. | `allowlist` |
| `ids` | Optional restrict to specific mailbox IDs. | `allowlist` |

**Plumbing / excluded**

None — `state` and IDs are returned to callers.

---

### `fastmail.list_emails` — Email/query + Email/get (back-reference)

**Permissioning-relevant — read surface**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Account scoping. | `allowlist` |
| `mailbox_id` | Restrict to one mailbox (e.g. `Inbox/AgentInbox`). | `allowlist` |
| `not_in_mailbox_id` | Exclude a mailbox — useful but cosmetic. | `allowlist` |
| `from` | Substring search on From — read knob. | `regex` |
| `to` | Substring search on To — read knob. | `regex` |
| `subject` | Substring search on Subject. | `regex` |
| `text` | **Full-text search** across body + headers. Strongest read knob. | `regex` / `max-length` |
| `after` / `before` | Time bounds; usually fine. | `range` |
| `has_attachment` | Boolean toggle. | `bool-toggle` |
| `has_keyword` / `not_keyword` | Filter by JMAP keyword. | `allowlist` |
| `filter` | **READ-SURFACE — recursive FilterCondition/Operator tree.** Bypasses every flat key above. Lock off in low-trust grants. | `forbid` (low-trust) / `passthrough` (high-trust) |
| `limit` | Page size cap. | `range` (1–500) |
| `properties` | Override Email/get property list. Could expose richer fields than the operator expects. | `allowlist` |

**Plumbing / excluded**

`position`, `calculate_total`, `sort`.

> **JMAP gotcha:** `Email/query` `filter` accepts either a `FilterCondition`
> (the flat keys) OR a `FilterOperator` wrapping more `filter`s with
> `AND` / `OR` / `NOT`. An agent could submit an arbitrarily-deep filter
> tree that ORs around an operator's allowlist. Treat the `filter` object
> itself as a read-surface and prefer the flat-key path under policy.

---

### `fastmail.get_email` — single-message fetch

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Account scoping. | `allowlist` |
| `properties` | Override Email/get properties — privacy lever (similar to Gmail's `format`). Pinning to a metadata-only set avoids leaking bodies/headers. | `allowlist` |
| `fetch_text_bodies` / `fetch_html_bodies` | Body inclusion. Low-trust = both false. | `bool-toggle` |
| `max_body_value_bytes` | Cap body size. | `range` |

**Plumbing / excluded**

`email_id` — runtime-only opaque ID from list/search.

---

### `fastmail.send_email` — send (HIGHEST-RISK, KEYSTONE)

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `to` | **THE keystone field.** Unbounded recipient list = phishing/exfil. | `allowlist` / `regex` |
| `cc` | Same. | `allowlist` / `regex` |
| `bcc` | Stealth-exfil channel. | `allowlist` / `regex` |
| `reply_to` | Lets the agent route replies off-account. | `allowlist` |
| `from` | Manual From override; usually let `identity_id` decide. | `allowlist` |
| `identity_id` | Which identity (Send-As address) to send as. Allowlist to bound impersonation. | `allowlist` |
| `subject` | Visible. | `regex` / `max-length` |
| `body` | Content. | `regex` / `max-length` |
| `content_type` | `text/html` enables phishing surfaces. | `allowlist` (pin `text/plain` in low-trust) |
| `sent_mailbox_id` / `drafts_mailbox_id` | Mailbox routing override. Usually leave at role-resolved defaults. | `allowlist` |
| `envelope_from` / `envelope_rcpt_to` | SMTP-level envelope override. Lets the agent diverge envelope from headers — a hint-the-MTA channel. | `forbid` (low-trust) |
| `in_reply_to` / `references` | Threading metadata. Cosmetic. | none |

> Recipients are accepted either as a comma-delimited string (RFC 5322
> form) or an array of `{name, email}`. `format: email` is a UI hint —
> strict validation requires operator-side regex on the full value.

---

### `fastmail.move_email` — replace mailboxIds

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Account scoping. | `allowlist` |
| `mailbox_ids` | **REPLACES** existing membership. An agent could move messages out of `Archive` into `Spam` or `Trash`. | `allowlist` |

**Plumbing / excluded**

`email_id` — runtime-only.

---

### `fastmail.trash_email` — convenience over move_email

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `account_id` | Account scoping. | `allowlist` |
| `trash_mailbox_id` | Override the auto-resolved trash. Usually leave default. | `allowlist` |

Trashing is reversible (until Fastmail expires Trash), but capability-level
toggles are the right control.

---

### `fastmail.list_identities` — source for send_email.identity_id

No permissioning-relevant input fields beyond `account_id`. Source for the
`identity_id` resolver on `send_email`.

---

### `fastmail.list_changes` — incremental delta

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `max_changes` | Page size. | `range` |

**Plumbing / excluded**

`since_state` (cursor), `account_id`.

---

### `fastmail.search` — Email/query with text filter

**Permissioning-relevant — read surface**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `text` | **Full-text search** — read knob. | `regex` / `max-length` |
| `mailbox_id` | Restrict to one mailbox. | `allowlist` |
| `limit` | Page size cap. | `range` |

Convenience over `list_emails` with `text` required.

---

### `fastmail.flag_email` — set/clear JMAP keywords

**Permissioning-relevant**

| Field | Why it matters | Suggested constraint |
|-------|---------------|---------------------|
| `flagged` / `seen` / `answered` | Boolean keyword toggles. Mostly low-risk; `seen=false` could be used to hide read activity. | `bool-toggle` |

**Plumbing / excluded**

`email_id` — runtime-only.

---

## Cross-capability themes

- **`accountId` is the JMAP equivalent of "which mailbox"** — every call
  carries it. Per-credential one account is the common case, but exposing
  it as a parameter is the right move so policy can lock it.
- **`mailboxId` is per-account.** Resolver binds to `fastmail.list_mailboxes`;
  no `depends-on` needed for v1 (one account per grant).
- **Recipient allowlists on `fastmail.send_email` are the keystone move.**
  Domain-regex (e.g. `^.*@yourcompany\.com$`) is the operator's first move.
- **`Email/query` `filter` is a recursive tree** — the strongest read
  knob. Lock off the passthrough `filter` object in low-trust grants and
  rely on the flat keys (`text`, `from`, `subject`, `mailbox_id`) for
  policy. This is a JMAP-specific gotcha vs. Gmail/Outlook's flat query.
- **`identity_id` is a JMAP-specific impersonation lever** — Fastmail's
  Identity object is per-account (Send-As / aliases / external SMTP), so
  allowlist which identities the agent can use.
- **JMAP keywords (`$flagged`, `$seen`, `$answered`, `$draft`)** are the
  RFC 5788/IANA keyword set; they're cross-cutting state. `$draft` is
  managed by the connector during `send_email` and should not be exposed
  to policy directly.
- **Plumbing fields** (`email_id`, `since_state`, `position`) are runtime
  cursors / opaque IDs and not policy surfaces.
