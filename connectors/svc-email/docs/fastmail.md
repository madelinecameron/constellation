# Fastmail Connector Spec

**Provider ID:** `fastmail`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Read, send, and manage Fastmail email via JMAP (RFC 8620/8621). Capabilities cover mailbox listing, message query/get, send (composite draft + submission), move/trash/flag, identities, and incremental change deltas. Static Bearer-token API token from Fastmail settings; no OAuth.

## Provider config

```go
"fastmail": {
    ID:          "fastmail",
    DisplayName: "Fastmail",
    Description: "Read, send, and manage Fastmail email and mailboxes via JMAP",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "Create a Fastmail API token under Settings → Privacy & Security → Connected apps & API tokens; your account password won't work.", DocURL: "https://app.fastmail.com/settings/security/tokens"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in at https://app.fastmail.com, go to **Settings → Privacy & Security → Connected apps & API tokens**, and create a new token with the access groups matching the chosen scope options (Mail read / Mail write / Submission).
2. Paste the token into the Connect modal as `access_token`.

The adapter discovers `apiUrl` and `accountId` from `https://api.fastmail.com/.well-known/jmap` once per token and caches the session.

## Capabilities

JMAP method-call envelope POSTed to `apiUrl`. Each capability multiplexes one or more methods through `methodCalls`, using `#clientId` result-references to chain (e.g. `Email/query` → `Email/get`).

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `fastmail.list_mailboxes` | List mailboxes via `Mailbox/get` | `fastmail_read` | account_id | no |
| `fastmail.list_emails` | `Email/query` + `Email/get` with flat AND'd filter keys | `fastmail_read` | from, to, subject, text, after, before, has_attachment, mailbox_id, not_in_mailbox_id, has_keyword, not_keyword, filter, limit, position | no |
| `fastmail.get_email` | Fetch one email (`Email/get` with body values) | `fastmail_read` | email_id*, properties | no |
| `fastmail.search` | Text search across mail (`Email/query`+`Email/get`, `text` filter) | `fastmail_read` | text*, mailbox_id, limit | no |
| `fastmail.send_email` | Create draft + submit via `EmailSubmission/set` (atomic draft->sent) | `fastmail_send` | to*, subject*, body*, identity_id*, content_type, cc, bcc, reply_to, from, in_reply_to, references, sent_mailbox_id, drafts_mailbox_id, envelope_from, envelope_rcpt_to, attachments, send_at | yes |
| `fastmail.move_email` | Update `mailboxIds` on an email | `fastmail_modify` | email_id*, mailbox_ids* | yes |
| `fastmail.trash_email` | Move to the `role=trash` mailbox | `fastmail_modify` | email_id* | yes |
| `fastmail.flag_email` | Set/clear keywords (`$flagged`, `$seen`, `$answered`) | `fastmail_modify` | email_id*, flagged, seen, answered | yes |
| `fastmail.list_identities` | List sender identities (`Identity/get`) | `fastmail_read` | account_id | no |
| `fastmail.list_changes` | Pull deltas since a `sinceState` (`Email/changes`) | `fastmail_read` | since_state* | no |
| `fastmail.get_session` | Show the JMAP session: accounts, enabled capabilities, and server limits. | `fastmail_read` | none | no |
| `fastmail.upload_blob` | Upload a file (base64, up to 10 MB) and get a blob ID for attachments or import. | `fastmail_modify` | content_base64*, content_type | yes |
| `fastmail.download_blob` | Download a blob (attachment, raw message) as base64. | `fastmail_read` | blob_id*, name, content_type, max_bytes | no |
| `fastmail.query_mailboxes` | Find mailboxes by name, role, parent, or subscription (Mailbox/query). | `fastmail_read` | parent_id, top_level_only, name, role, has_any_role, is_subscribed, sort_as_tree, filter_as_tree | no |
| `fastmail.list_mailbox_changes` | List mailboxes created, updated, or deleted since a state (Mailbox/changes). | `fastmail_read` | since_state*, max_changes | no |
| `fastmail.create_mailbox` | Create a mailbox (folder), at the top level or under a parent mailbox. | `fastmail_modify` | name*, parent_id, sort_order, is_subscribed | yes |
| `fastmail.update_mailbox` | Rename, move, reorder, or (un)subscribe a mailbox. | `fastmail_modify` | mailbox_id*, name, parent_id, move_to_top_level, sort_order, is_subscribed | yes |
| `fastmail.get_thread` | Get a conversation thread and, by default, its emails. | `fastmail_read` | thread_id*, include_emails | no |
| `fastmail.list_thread_changes` | List threads changed since a state (Thread/changes). | `fastmail_read` | since_state*, max_changes | no |
| `fastmail.list_email_query_changes` | Diff a saved email search since its query state (Email/queryChanges). | `fastmail_read` | since_query_state*, mailbox_id, not_in_mailbox_id, from, to, subject, text, after, before, has_attachment, has_keyword, not_keyword, filter, sort, max_changes, up_to_id, calculate_total | no |
| `fastmail.get_search_snippets` | Get highlighted subject and preview snippets for emails matching a search. | `fastmail_read` | email_ids*, mailbox_id, not_in_mailbox_id, from, to, subject, text, after, before, has_attachment, has_keyword, not_keyword, filter | no |
| `fastmail.create_draft` | Save a draft email in the Drafts mailbox without sending it. | `fastmail_modify` | to, cc, bcc, reply_to, from, subject, body, content_type, in_reply_to, references, attachments, drafts_mailbox_id | yes |
| `fastmail.update_keywords` | Add or remove any keywords (tags such as $flagged or custom labels) on an email. | `fastmail_modify` | email_id*, add_keywords, remove_keywords | yes |
| `fastmail.update_email_mailboxes` | Add an email to, or remove it from, mailboxes without replacing the others. | `fastmail_modify` | email_id*, add_mailbox_ids, remove_mailbox_ids | yes |
| `fastmail.delete_email` | Permanently delete an email. This cannot be undone. | `fastmail_modify` | email_id* | yes |
| `fastmail.copy_email` | Copy an email from another account (e.g. a shared account) into this one. | `fastmail_modify` | from_account_id*, email_id*, mailbox_ids*, keywords, destroy_original | yes |
| `fastmail.import_email` | Import a raw RFC 5322 message (uploaded with upload_blob) into mailboxes. | `fastmail_modify` | blob_id*, mailbox_ids*, keywords, received_at | yes |
| `fastmail.parse_email` | Parse a message blob (e.g. an attached .eml) into email fields without importing it. | `fastmail_read` | blob_id*, properties, fetch_text_bodies, fetch_html_bodies, max_body_value_bytes | no |
| `fastmail.list_identity_changes` | List identities changed since a state (Identity/changes). | `fastmail_read` | since_state*, max_changes | no |
| `fastmail.create_identity` | Create a sending identity for an address or alias you own. | `fastmail_send` | email*, name, reply_to, bcc, text_signature, html_signature | yes |
| `fastmail.update_identity` | Change an identity's name, Reply-To, Bcc, or signatures. | `fastmail_send` | identity_id*, name, reply_to, bcc, text_signature, html_signature | yes |
| `fastmail.send_draft` | Send an existing draft and move it from Drafts to Sent. | `fastmail_send` | email_id*, identity_id*, sent_mailbox_id, drafts_mailbox_id, envelope_from, envelope_rcpt_to, send_at | yes |
| `fastmail.list_submissions` | List sent or scheduled submissions with delivery status (EmailSubmission/query). | `fastmail_read` | identity_ids, email_ids, thread_ids, undo_status, after, before, limit, position, calculate_total | no |
| `fastmail.get_submission` | Get one submission's envelope, send time, undo status, and delivery status. | `fastmail_read` | submission_id* | no |
| `fastmail.list_submission_changes` | List submissions changed since a state (EmailSubmission/changes). | `fastmail_read` | since_state*, max_changes | no |
| `fastmail.cancel_submission` | Cancel a pending (scheduled or undo-window) send. | `fastmail_send` | submission_id* | yes |
| `fastmail.delete_submission` | Delete a submission record. The sent email itself is kept. | `fastmail_send` | submission_id* | yes |
| `fastmail.get_vacation_response` | Get the vacation auto-reply settings. | `fastmail_vacation` | account_id | no |
| `fastmail.update_vacation_response` | Turn the vacation auto-reply on or off and set its dates and message. | `fastmail_vacation` | is_enabled, from_date, to_date, subject, text_body, html_body | yes |
| `fastmail.list_masked_emails` | List Masked Email addresses with their state, domain, and last message time. | `fastmail_masked_email` | ids, state | no |
| `fastmail.create_masked_email` | Generate a new Masked Email address that forwards to this account. | `fastmail_masked_email` | for_domain, description, url, email_prefix, state | yes |
| `fastmail.update_masked_email` | Enable, disable, delete, or relabel a Masked Email address. | `fastmail_masked_email` | masked_email_id*, state, for_domain, description, url | yes |
| `fastmail.list_address_books` | List contact address books (AddressBook/get). | `fastmail_contacts_read` | account_id | no |
| `fastmail.create_address_book` | Create an empty address book to hold contact cards. | `fastmail_contacts_write` | name*, description, sort_order, is_subscribed | yes |
| `fastmail.update_address_book` | Rename, describe, reorder, or make an address book the default. | `fastmail_contacts_write` | address_book_id*, name, description, sort_order, is_subscribed, make_default | yes |
| `fastmail.list_contacts` | Search contacts (ContactCard/query + get). Filters AND together. | `fastmail_contacts_read` | address_book_id, text, name, email, phone, organization, uid, limit, position, calculate_total | no |
| `fastmail.get_contact` | Get a contact card's names, emails, phones, organization, and notes. | `fastmail_contacts_read` | contact_id* | no |
| `fastmail.list_contact_changes` | List contacts changed since a state (ContactCard/changes). | `fastmail_contacts_read` | since_state*, max_changes | no |
| `fastmail.create_contact` | Create a contact in one or more address books. | `fastmail_contacts_write` | address_book_ids*, full_name, given_name, surname, emails, phones, organization, title, notes, kind | yes |
| `fastmail.update_contact` | Update a contact. Each field given replaces that part of the card. | `fastmail_contacts_write` | contact_id*, address_book_ids, full_name, given_name, surname, emails, phones, organization, title, notes, kind | yes |
| `fastmail.delete_contact` | Permanently remove a contact card from all address books. | `fastmail_contacts_write` | contact_id* | yes |
| `fastmail.copy_blob` | Copy blobs from another account (e.g. a shared account) into this one (Blob/copy). | `fastmail_modify` | from_account_id*, blob_ids* | yes |
| `fastmail.list_address_book_changes` | List address books changed since a state (AddressBook/changes). | `fastmail_contacts_read` | since_state*, max_changes | no |
| `fastmail.copy_contact` | Copy a contact from another account (e.g. a shared account) into this one. | `fastmail_contacts_write` | from_account_id*, contact_id*, address_book_ids*, destroy_original | yes |

\* required

Resolver bindings: `mailbox_id` / `*_mailbox_id` / `mailbox_ids[]` → `fastmail.list_mailboxes`; `identity_id` / `identity_ids[]` → `fastmail.list_identities`; `address_book_id` / `address_book_ids[]` → `fastmail.list_address_books`; `masked_email_id` → `fastmail.list_masked_emails`. `account_id` is optional everywhere — defaults to the session's `primaryAccounts[capability]`.

`list_emails` exposes flat AND'd filter keys (`from`, `to`, `subject`, `text`, `after`, `before`, `has_attachment`, `mailbox_id`, `not_in_mailbox_id`, `has_keyword`, `not_keyword`) plus a passthrough `filter` object for advanced JMAP filter trees.

## Scope options

Fastmail tokens are scoped at issue time by access group, not OAuth scope. Connector-local groupings reflect the JMAP capability URIs the adapter uses:

| Scope | Default | Covers |
|---|---|---|
| `fastmail_read` | yes | `list_mailboxes`, `list_emails`, `get_email`, `list_identities`, `list_changes`, `search`, `get_session`, `download_blob`, `query_mailboxes`, `list_mailbox_changes`, `get_thread`, `list_thread_changes`, `list_email_query_changes`, `get_search_snippets`, `parse_email`, `list_identity_changes`, `list_submissions`, `get_submission`, `list_submission_changes` |
| `fastmail_modify` | no | `move_email`, `trash_email`, `flag_email`, `upload_blob`, `create_mailbox`, `update_mailbox`, `create_draft`, `update_keywords`, `update_email_mailboxes`, `delete_email`, `copy_email`, `import_email`, `copy_blob` |
| `fastmail_send` | no | `send_email`, `send_draft`, `cancel_submission`, `delete_submission`, `create_identity`, `update_identity` |
| `fastmail_vacation` | no | `get_vacation_response`, `update_vacation_response` |
| `fastmail_masked_email` | no | `list_masked_emails`, `create_masked_email`, `update_masked_email` |
| `fastmail_contacts_read` | no | `list_address_books`, `list_contacts`, `get_contact`, `list_contact_changes`, `list_address_book_changes` |
| `fastmail_contacts_write` | no | `create_address_book`, `update_address_book`, `create_contact`, `update_contact`, `delete_contact`, `copy_contact` |

Underlying JMAP capability URIs: `urn:ietf:params:jmap:core` (always), `urn:ietf:params:jmap:mail` (read/modify), `urn:ietf:params:jmap:submission` (send, identities, submissions), `urn:ietf:params:jmap:vacationresponse` (vacation), `urn:ietf:params:jmap:contacts` (address books, contacts), `https://www.fastmail.com/dev/maskedemail` (Masked Email). The Fastmail API token must be issued with the matching access.

## Verify method

**Probe:** `fastmail.list_mailboxes` (JMAP `Mailbox/get`), called once via `probe_verify`. No other capability is tried. The first call also fetches `GET https://api.fastmail.com/.well-known/jmap`, which the adapter caches per token, so later verifies still reach the API with one POST.

**Credentials exercised:** the stored API token in `Authorization: Bearer`.

**Status mapping:**
- 200 from `Mailbox/get` → `verified=true`.
- Session without a mail account → `UPSTREAM_ERROR` (token lacks the mail scope).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `fastmail.get_session` is not used as the probe because the session is cached per token, so a repeat verify would not reach Fastmail.

## Provider notes

- **JMAP is multiplexed RPC.** A single POST carries a `methodCalls` array; results are correlated by `clientId`. The adapter uses this for `Email/query` → `Email/get` and for `Email/set` → `EmailSubmission/set` in `send_email`.
- **`send_email` is atomic.** `EmailSubmission/set` carries `onSuccessUpdateEmail` so the draft is moved from drafts→sent in the same round trip.
- **Role-based mailbox resolution.** `send_email` and `trash_email` auto-resolve the `role=sent` / `role=drafts` / `role=trash` mailboxes; explicit override params are available.
- **Recipients accept multiple shapes.** Strings (comma-delimited), `[{name, email}, ...]`, or single strings — normalised to JMAP's `[{name, email}]`.
- **`filter` passthrough is a read-surface anchor.** Permissioning should default-deny the raw `filter` object in low-trust grants; rely on the flat AND'd keys.
- **No OAuth dance.** Tokens are static; rotation is a token swap.
- **State cursors are server-issued.** `list_changes` requires a prior `state` from `list_emails`/`get_email`; treat as opaque.
- **Multi-account.** The session may expose multiple accounts; v1 resolves the primary account per capability. Operators can pin `account_id` explicitly.
- **Blobs are base64 and capped.** `upload_blob` and `download_blob` move files through the session `uploadUrl` / `downloadUrl` templates (values are URL-escaped; the host always comes from the session). Both cap at 10 MB; `download_blob` defaults to 5 MB via `max_bytes`.
- **Patch paths are escaped.** Keyword and mailbox IDs used in JMAP patch keys are JSON-Pointer escaped (`/` → `~1`, `~` → `~0`) so a value cannot address a different property.
- **Envelope overrides are completed.** JMAP needs both `mailFrom` and `rcptTo` in an envelope. When `envelope_from`, `envelope_rcpt_to`, or `send_at` is given, the adapter sends a full envelope: MAIL FROM defaults to the identity's address and RCPT TO to the message's To, Cc, and Bcc. That costs one extra `Identity/get` (and `Email/get` for drafts) for whichever part is missing. With none of them, the server derives the envelope.
- **Scheduled send.** `send_email` and `send_draft` take an optional `send_at`, sent as the SMTP FUTURERELEASE `HOLDUNTIL` MAIL FROM parameter (normalized to UTC). Cancel with `cancel_submission` before `send_at`.
- **Cross-account copies.** `copy_email`, `copy_blob`, and `copy_contact` copy from another account in the session (e.g. a shared account). `copy_blob` reports per-blob failures in `not_copied` and fails only when nothing was copied. With `destroy_original`, `copy_email` and `copy_contact` also check the server's follow-up `/set` destroy and fail if the original was not deleted (the error names the new copy's ID).
- **SetError mapping.** `notFound` maps to `NOT_FOUND`, `rateLimit` to `RATE_LIMITED`, and every other SetError to `BAD_REQUEST`.
- **Masked Email has no destroy.** Delete an address with `update_masked_email` `state=deleted` (mail then bounces). `pending` addresses are removed by Fastmail after 24h without mail, so `create_masked_email` defaults to `enabled`.
- **Contacts use JSContact (RFC 9553).** `create_contact` / `update_contact` take flat fields and build the Card; each field given on update replaces that whole property. Responses include the raw `card`.
- **Excluded:** calendars (CalDAV only at Fastmail), files (WebDAV), push (`EventSource`, `PushSubscription`), `Core/echo`, and `*/queryChanges` for mailboxes, submissions, and contacts (the `*/changes` capabilities cover deltas).
- **No mailbox, identity or address book deletes.** `Mailbox/set`, `Identity/set` and `AddressBook/set` destroy are not exposed. One call can wipe a whole folder of mail, a sending address or a contact list. Delete those in the Fastmail UI.
- **Discovery URL.** `FASTMAIL_SESSION_URL` env var overrides the default `https://api.fastmail.com/.well-known/jmap` (useful for testing).

