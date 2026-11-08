# Resend Connector — Target Schema Spec

Implementation of [`../docs/resend.md`](../docs/resend.md)
applying the conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
and [`specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md).

## References

- Connector spec: [`resend.md`](../docs/resend.md)
- Scrubbing rule: [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://resend.com/docs/api-reference/introduction>

## Design decisions

1. **API-key auth, no OAuth.** Resend keys (`re_…`) are minted at
   <https://resend.com/api-keys>. The connector treats
   `credentials.api_key` as a static Bearer token; there is no refresh
   dance. (`access_token` is accepted as a synonym for transport-layer
   compatibility with credential mappers that use the OAuth name.)
2. **Permission scoping is per-key on Resend's side.** "Sending access"
   vs "Full access" is chosen when the operator creates the key. The
   connector exposes `scope_options` purely as a UI summary of what
   each capability touches — these are not negotiated per call.
3. **Destructive operations gate on a `confirm` boolean.** Applied to
   `cancel_scheduled_email`, `delete_contact`, and `send_broadcast`
   (broadcasts go out to entire audiences — irreversible).
4. **Resolvers wired:**
   - `domain_id` → `resend.list_domains`
   - `audience_id` → `resend.list_audiences`
   - `broadcast_id` → `resend.list_broadcasts`
   - Runtime-only IDs (`email_id`, `contact_id`) carry no `x-enum-from`.
5. **`from` is free-text with the verified-domain warning in the
   description.** Resend doesn't expose a per-key allowlist of sender
   addresses; the verification gate lives on the domain.
6. **`resend.list_api_keys` scrubs `token` / `secret` per item.** Resend
   typically returns IDs and names only, but freshly-created keys can
   echo their token. `scrub.drop` runs unconditionally so the response
   shape can't change under us.
7. **`send_email` accepts `idempotency_key` in the body for ergonomics
   and forwards it as the `Idempotency-Key` header** — Resend's
   officially supported mechanism.
8. **`send_email` and `create_broadcast` require at least one of
   `html` / `text`.** Resend will silently send an empty body otherwise.
9. **USD only.** Not applicable here — Resend is flat-rate plans, no
   per-call monetary parameters.

## Per-capability target schemas

(See `capabilities.py` for the implementation.)

### Domains
- `resend.list_domains` — no params; resolver feed for `domain_id`.
- `resend.get_domain` — `domain_id` (required).
- `resend.create_domain` — `name` (required), optional `region` enum.
- `resend.verify_domain` — `domain_id` (required).

### Emails
- `resend.send_email` — `from`, `to`, `subject` (required); `cc`, `bcc`,
  `reply_to`, `html`, `text`, `headers`, `tags`, `attachments`,
  `scheduled_at`, `idempotency_key` (optional). Requires `html` or
  `text` at the adapter level.
- `resend.send_batch` — `emails` array (1–100); each item must have
  `from`, `to`, `subject`.
- `resend.get_email` — `email_id` (runtime).
- `resend.cancel_scheduled_email` — `email_id`, `confirm: true`.

### Audiences / contacts
- `resend.list_audiences` — no params; resolver feed.
- `resend.create_audience` — `name` (required).
- `resend.list_contacts` — `audience_id` (required).
- `resend.create_contact` — `audience_id`, `email` (required);
  `first_name`, `last_name`, `unsubscribed` (optional).
- `resend.update_contact` — `audience_id`, `contact_id` (required);
  any of `first_name`, `last_name`, `unsubscribed`.
- `resend.delete_contact` — `audience_id`, `contact_id`, `confirm: true`.

### Broadcasts
- `resend.list_broadcasts` — no params; resolver feed.
- `resend.create_broadcast` — `audience_id`, `from`, `subject`
  (required); `html`, `text`, `name`, `reply_to` (optional). Requires
  `html` or `text` at the adapter level.
- `resend.send_broadcast` — `broadcast_id`, `confirm: true`; optional
  `scheduled_at`.

### API keys
- `resend.list_api_keys` — pagination only; per-item `token` / `secret`
  scrubbed before returning.
- `resend.update_api_key` — `api_key_id`, `name`.
- `resend.delete_api_key` — `api_key_id`.
- `resend.list_oauth_grants` / `resend.revoke_oauth_grant` — `grant_id`.

### Wider API surface
All other capabilities follow one shape: path IDs are required params
escaped with `_seg()` (rejects `.` / `..`, keeps `@` for email-address
IDs), list capabilities take `limit` / `after` / `before`, and update
capabilities reject an empty body. See `capabilities.py` for schemas.

- Emails: `update_email` (reschedule) stays in the default `resend_send`
  scope. `list_emails`, `list_email_attachments`, `get_email_attachment`
  sit in the non-default `resend_sent_read` scope, since they expose
  every email the account sent. `share_email` has its own non-default
  `resend_email_share` scope, because it makes a public link to any sent
  or received email. `get_email_metrics` joins array params into
  Resend's comma-separated query values.
- `send_email` / `send_batch` items: with `template`, `from` and
  `subject` are optional (template defaults apply) and `html` / `text`
  are rejected; without it, `from`, `subject`, and `html` or `text` are
  required.
- Receiving: `list_received_emails`, `get_received_email`,
  `list_received_email_attachments`, `get_received_email_attachment`.
- Domains: `update_domain`, `delete_domain`, `claim_domain`,
  `get_domain_claim`, `verify_domain_claim`.
- Contacts: `get_contact`, segment membership
  (`list_contact_segments`, `add_contact_to_segment`,
  `remove_contact_from_segment`), topic subscriptions
  (`list_contact_topics`, `update_contact_topics`), imports
  (`create_contact_import` multipart CSV, `list_contact_imports`,
  `get_contact_import`). Existing contact capabilities now take an
  optional `audience_id`; without it they use the global `/contacts`
  routes.
- Contact properties, segments, topics, templates: full CRUD plus
  `list_segment_contacts`, `publish_template`, `duplicate_template`.
- Broadcasts: `get`, `update`, `delete`, `cancel`, `duplicate`,
  `list_broadcast_recipients`, `list_broadcast_clicked_links`.
  `create_broadcast` accepts `segment_id` or legacy `audience_id`.
- Webhooks: CRUD, `rotate_webhook_signing_secret`, event inspection and
  replay. `signing_secret` is scrubbed from every response.
- Suppressions: single and batch add/remove, list, get.
- Logs and usage: `list_logs`, `get_log` (request and response bodies
  scrubbed of `token` / `secret` / `signing_secret` at any depth), `get_usage`.
- Automations and events: automation CRUD, `duplicate`, `stop`, runs;
  custom event CRUD and `send_event` (exactly one of `contact_id` /
  `email`).
- Segment metrics: `get_segment_metrics` (private beta upstream).
- Inboxes: inbox CRUD, agent settings, labels, threads (list, search,
  get, update, delete, add/set/remove labels), thread emails (list, get,
  reply, forward), and drafts (CRUD, send). `reply_inbox_thread_email`,
  `forward_inbox_thread_email`, and `send_inbox_draft` require
  `idempotency_key` (sent as `Idempotency-Key`); `create_inbox_draft`
  accepts it optionally. Update capabilities for the agent and drafts
  forward explicit `null` values so fields can be cleared. Inbox IDs
  accept the inbox address (`@` kept unescaped).

## Validation checklist

- [x] `domain_id` binds to `resend.list_domains`.
- [x] `audience_id` binds to `resend.list_audiences`.
- [x] `broadcast_id` binds to `resend.list_broadcasts`.
- [x] No runtime-only ID (`email_id`, `contact_id`) carries `x-enum-from`.
- [x] Destructive ops carry `confirm: {type: boolean, enum: [true, false]}`.
- [x] Recipient fields carry `format: email`.
- [x] `list_api_keys` response scrubbed for secret-shaped keys.
- [x] `region` enum matches Resend's published regions.
- [x] `send_email.idempotency_key` documented and forwarded as header.

## Known follow-ups

1. **Multi-key rotation.** A `create_api_key` capability is intentionally
   omitted — minting new keys from inside the connector creates a
   privilege-escalation footgun (the new key bypasses the gateway).
