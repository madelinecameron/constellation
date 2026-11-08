# Fastmail Connector — Target Schema Spec

Target `parameter_schema` for every Fastmail capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

**Status:** spec. Once approved the implementation is a transcription.

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/fastmail.md`](../docs/agent-permissioning/fastmail.md)
- Provider docs:
  - RFC 8620 — JMAP core <https://www.rfc-editor.org/rfc/rfc8620>
  - RFC 8621 — JMAP for Mail <https://www.rfc-editor.org/rfc/rfc8621>
  - Fastmail JMAP overview <https://www.fastmail.com/dev/>

## Design decisions

1. **Bearer-token auth, no OAuth.** Fastmail API tokens are minted in the
   Fastmail web UI; the connector treats `credentials.access_token` as a
   static bearer and skips the OAuth refresh dance entirely.
2. **JMAP session is cached per access_token** inside `JMAPClient`. The
   `/.well-known/jmap` discovery is run once and reused for `apiUrl`,
   `primaryAccounts`, and capability lookup.
3. **`accountId` is resolved from the session by default** but exposed as
   a parameter on every capability so operators can pin a connector grant
   to one account (and so policy can lock it down).
4. **`mailbox_id` / `mailbox_ids` / `*_mailbox_id` bind to
   `fastmail.list_mailboxes`** (per-account scoping; no `depends-on` needed
   for v1 — one account per grant is the expected operator posture).
5. **`identity_id` binds to `fastmail.list_identities`.** Operators should
   allowlist allowed identities to bound impersonation.
6. **`Email/query` `filter` is a recursive condition tree.** We expose flat
   permissioning-relevant keys (`from`, `to`, `subject`, `text`, `after`,
   `before`, `has_attachment`, `mailbox_id`, `has_keyword`) AND'd together,
   PLUS a passthrough `filter` object for power-users. Operators policy on
   the read surface is the flat keys; the passthrough should be locked off
   in low-trust grants.
7. **`text` (and `from`/`to`/`subject`) on Email/query are server-side
   substring search.** These are the read-surface keys to lock down.
8. **`send_email` is a composite call.** `Email/set` creates the draft and
   `EmailSubmission/set` submits it with `onSuccessUpdateEmail` moving the
   message from drafts to sent in a single round trip. The sent and drafts
   mailbox IDs are resolved from the `role=sent` / `role=drafts` mailboxes
   unless overridden.
9. **`trash_email` is a thin convenience over `move_email`** targeting the
   `role=trash` mailbox. Operators can still call `move_email` directly.

## Per-capability target schemas

(See `capabilities.py` for the implementation. Each capability declares the
`account_id` permissioning hinge plus resource-specific properties.)

### `fastmail.list_mailboxes`

`account_id`, optional `ids` array. Source for every `mailbox_id` resolver.

### `fastmail.list_emails`

Flat AND'd filter keys (`mailbox_id`, `from`, `to`, `subject`, `text`,
`after`, `before`, `has_attachment`, `has_keyword`, `not_keyword`,
`not_in_mailbox_id`) plus passthrough `filter`, `sort`, `limit`, `position`,
`calculate_total`, `properties` override.

### `fastmail.get_email`

`email_id` (runtime), optional `properties` override and body-fetch flags.

### `fastmail.send_email`

KEYSTONE. Required: `to`, `subject`, `body`, `identity_id`. Optional:
`cc`, `bcc`, `reply_to`, `from`, `content_type` (enum), `in_reply_to`,
`references`, mailbox overrides, envelope overrides.

### `fastmail.move_email`

`email_id`, `mailbox_ids` (array). Setting REPLACES mailbox membership.

### `fastmail.trash_email`

`email_id`, optional `trash_mailbox_id` override.

### `fastmail.list_identities`

`account_id`. Source for `send_email.identity_id`.

### `fastmail.list_changes`

`since_state` (runtime cursor), optional `max_changes`.

### `fastmail.search`

Convenience over list_emails with required `text` and optional `mailbox_id`.

### `fastmail.flag_email`

`email_id` plus any of `flagged`, `seen`, `answered` booleans (mapped to
JMAP keywords `$flagged`, `$seen`, `$answered`).

### Extended surface

Mailbox CRUD and deltas, threads, query deltas, search snippets, drafts,
keyword and mailbox patches, copy/import/parse, identity CRUD, submission
tracking, scheduled send and cancel, vacation response, Masked Email,
contacts, address book deltas, and cross-account blob and contact copies. See
`docs/fastmail.md` for the full table. New ID resolvers:
`address_book_id` binds to `fastmail.list_address_books`,
`masked_email_id` binds to `fastmail.list_masked_emails`, and
`identity_ids[]` binds to `fastmail.list_identities`. `thread_id`,
`submission_id`, `contact_id`, and `blob_id` are runtime IDs with no resolver.

## Diff vs. current `capabilities.py`

| Change | Capabilities affected | Why |
|---|---|---|
| `mailbox_id` / `*_mailbox_id` / `mailbox_ids[]` bind to `fastmail.list_mailboxes` | most | Real dropdown |
| `identity_id` binds to `fastmail.list_identities` | `send_email` | Real dropdown |
| Recipient fields carry `format: email` | `send_email` | UI hint |
| `filter` passthrough flagged as read-surface | `list_emails` | Permissioning anchor |
| Runtime-only IDs (`email_id`, `since_state`) documented | several | Closes off review |

No adapter changes needed.

## Validation checklist

- [ ] `mailbox_id`, `mailbox_ids[]`, `*_mailbox_id` all bind to `fastmail.list_mailboxes`.
- [ ] `identity_id` binds to `fastmail.list_identities`.
- [ ] `content_type` enum is `text/plain` | `text/html`.
- [ ] Recipient fields carry `format: email`.
- [ ] No runtime-only ID (`email_id`, `since_state`) carries `x-enum-from`.
- [ ] `filter` passthrough is documented as a read-surface so policy can lock it.

## Known follow-ups

1. **Push notifications.** Fastmail supports EventSource (SSE) and Web Push
   for change notifications; v1 of the connector exposes `list_changes` for
   pull-based delta and defers push.
2. **Vacation responder.** Covered by `get_vacation_response` and
   `update_vacation_response`.
3. **Attachments.** `upload_blob` / `download_blob` move base64 content
   (10 MB cap) and `create_draft` / `send_email` take `attachments` by blob ID.
4. **Multi-account.** v1 resolves `accountId` from the session primary;
   multi-account support (with `account_id` as a depended-on resolver) is
   deferred until the operator UI grows the concept.
