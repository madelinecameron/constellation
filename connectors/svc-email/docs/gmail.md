# Gmail Connector Spec

**Provider ID:** `gmail`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and send Gmail messages, manage labels, move messages to/from trash, and incrementally sync via the `historyId` cursor. Google OAuth with the granular Gmail scopes (`gmail.readonly`, `gmail.send`, `gmail.modify`, `gmail.labels`); shares the `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` app with the other Google connectors.

## Provider config

```go
"gmail": {
    ID:              "gmail",
    DisplayName:     "Gmail",
    Description:     "Send and read emails through Gmail",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

Redirect URI: `{host}/v1/integrations/gmail/connect/callback`.

1. In Google Cloud Console, create or reuse an OAuth client (Web application).
2. Add the redirect URI above to **Authorized redirect URIs**.
3. In **OAuth consent screen**, add the Gmail scopes you intend to expose (`gmail.readonly`, `gmail.send`, `gmail.modify`, `gmail.labels`). Restricted-scope verification is required before publishing.
4. Set `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` on the host. `offline_access` is implicit via `access_type=offline` / `prompt=consent` for refresh tokens.

## Capabilities

Gmail API v1 — `https://gmail.googleapis.com/gmail/v1`.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `gmail.list_messages` | List messages; supports Gmail UI search syntax via `q` | `gmail.readonly` | q, label_ids, max_results, page_token, include_spam_trash | no |
| `gmail.get_message` | Get a message (full or metadata); output lists `attachments` | `gmail.readonly` | message_id*, format, metadata_headers | no |
| `gmail.read_subjects` | List + batch metadata fetch for Subject/From/To/Date | `gmail.readonly` | q, query, max_results | no |
| `gmail.read_body` | Fetch full message and decode body | `gmail.readonly` | message_id* | no |
| `gmail.send` | Send message (RFC 2822 -> base64url) | `gmail.send` | to*, subject*, body*, content_type, from, cc, bcc, thread_id, in_reply_to, references | yes |
| `gmail.trash_message` | Move message to Trash | `gmail.modify` | message_id* | yes |
| `gmail.untrash_message` | Restore message from Trash | `gmail.modify` | message_id* | yes |
| `gmail.delete_message` | Permanently delete a message (skips Trash) | `mail.google.com` | message_id* | yes |
| `gmail.modify_labels` | Add/remove label IDs on a message | `gmail.modify` | message_id*, add_labels, remove_labels | yes |
| `gmail.list_labels` | List labels in the mailbox | `gmail.readonly` | — | no |
| `gmail.create_label` | Create a custom label | `gmail.labels` | name*, label_list_visibility, message_list_visibility, text_color, background_color | yes |
| `gmail.delete_label` | Delete a label | `gmail.labels` | id* | yes |
| `gmail.get_label` | Get a label with message/thread counts and color | `gmail.readonly` | label_id* | no |
| `gmail.update_label` | Rename a label, change visibility or color (PATCH) | `gmail.labels` | label_id*, name, message_list_visibility, label_list_visibility, text_color, background_color | yes |
| `gmail.history` | List mailbox history since a cursor | `gmail.readonly` | start_history_id*, labelId, historyTypes | no |
| `gmail.list_threads` | List conversation threads | `gmail.readonly` | q, label_ids, max_results, page_token, include_spam_trash | no |
| `gmail.get_thread` | Get a thread with all its messages | `gmail.readonly` | thread_id*, format, metadata_headers | no |
| `gmail.modify_thread_labels` | Add/remove labels on every message in a thread | `gmail.modify` | thread_id*, add_labels, remove_labels | yes |
| `gmail.trash_thread` | Move a thread to Trash | `gmail.modify` | thread_id* | yes |
| `gmail.untrash_thread` | Restore a thread from Trash | `gmail.modify` | thread_id* | yes |
| `gmail.delete_thread` | Permanently delete a thread (skips Trash) | `mail.google.com` | thread_id* | yes |
| `gmail.batch_modify_messages` | Add/remove labels on up to 1000 messages | `gmail.modify` | message_ids*, add_labels, remove_labels | yes |
| `gmail.batch_delete_messages` | Permanently delete up to 1000 messages | `mail.google.com` | message_ids* | yes |
| `gmail.insert_message` | Insert a message into the mailbox (no scanning, no send) | `gmail.insert` | raw_message*, label_ids, thread_id, internal_date_source, deleted | yes |
| `gmail.import_message` | Import a message with delivery scanning | `gmail.insert` | raw_message*, label_ids, thread_id, internal_date_source, deleted, never_mark_spam, process_for_calendar | yes |
| `gmail.get_attachment` | Download an attachment as base64url | `gmail.readonly` | message_id*, attachment_id* | no |
| `gmail.get_auto_forwarding` | Get the auto-forwarding setting | `gmail.readonly` | — | no |
| `gmail.get_imap` | Whether IMAP is on, expunge behavior, and folder size limit | `gmail.readonly` | — | no |
| `gmail.update_imap` | Change IMAP settings (read, merge, PUT) | `gmail.settings.basic` | enabled, auto_expunge, expunge_behavior, max_folder_size | yes |
| `gmail.get_pop` | Which mail POP clients can fetch and what Gmail does after | `gmail.readonly` | — | no |
| `gmail.update_pop` | Change POP settings (read, merge, PUT) | `gmail.settings.basic` | access_window, disposition | yes |
| `gmail.get_language` | Get the language code Gmail uses for its interface | `gmail.readonly` | — | no |
| `gmail.update_language` | Change the display language | `gmail.settings.basic` | display_language* | yes |
| `gmail.get_vacation` | Get the vacation auto-reply | `gmail.readonly` | — | no |
| `gmail.update_vacation` | Change the vacation auto-reply (read, merge, PUT) | `gmail.settings.basic` | enable_auto_reply, response_subject, response_body_plain_text, response_body_html, restrict_to_contacts, restrict_to_domain, start_time, end_time | yes |
| `gmail.list_filters` | List message filters | `gmail.readonly` | — | no |
| `gmail.get_filter` | Get a filter's match criteria and actions | `gmail.readonly` | filter_id* | no |
| `gmail.create_filter` | Create a filter | `gmail.settings.basic` | criteria*, action* | yes |
| `gmail.delete_filter` | Delete a filter; mail it already acted on is unchanged | `gmail.settings.basic` | filter_id* | yes |
| `gmail.list_forwarding_addresses` | List forwarding addresses | `gmail.readonly` | — | no |
| `gmail.get_forwarding_address` | Get a forwarding address and its verification status | `gmail.readonly` | forwarding_email* | no |
| `gmail.list_send_as` | List send-as addresses and signatures | `gmail.readonly` | — | no |
| `gmail.get_send_as` | Get a send-as address | `gmail.readonly` | send_as_email* | no |
| `gmail.update_send_as` | Change display name, reply-to, signature, default (PATCH) | `gmail.settings.basic` | send_as_email*, display_name, reply_to_address, signature, is_default, treat_as_alias | yes |
| `gmail.list_smime_info` | List S/MIME certificates for an address | `gmail.readonly` | send_as_email* | no |
| `gmail.get_smime_info` | Get an S/MIME certificate | `gmail.readonly` | send_as_email*, smime_id* | no |
| `gmail.insert_smime_info` | Upload an S/MIME key and certificate | `gmail.settings.basic` | send_as_email*, pkcs12*, encrypted_key_password | yes |
| `gmail.delete_smime_info` | Delete an S/MIME certificate | `gmail.settings.basic` | send_as_email*, smime_id* | yes |
| `gmail.set_default_smime_info` | Make an S/MIME certificate the default | `gmail.settings.basic` | send_as_email*, smime_id* | yes |
| `gmail.get_profile` | Mailbox address, totals, current historyId | `gmail.readonly` | — | no |
| `gmail.watch_mailbox` | Start Pub/Sub push notifications | `gmail.readonly` | topic_name*, label_ids, label_filter_behavior | yes |
| `gmail.stop_watch` | Stop push notifications | `gmail.readonly` | — | yes |
| `gmail.list_drafts` | List drafts | `gmail.readonly` | q, max_results, page_token, include_spam_trash | no |
| `gmail.get_draft` | Get a draft and its message | `gmail.readonly` | draft_id*, format | no |
| `gmail.create_draft` | Create a draft (RFC 2822 -> base64url) | `gmail.compose` | to, subject, body, content_type, from, cc, bcc, thread_id, in_reply_to, references | yes |
| `gmail.update_draft` | Replace a draft's message; omitted fields are cleared | `gmail.compose` | draft_id*, same fields as create_draft (one content field required) | yes |
| `gmail.send_draft` | Send an existing draft | `gmail.compose` | draft_id* | yes |
| `gmail.delete_draft` | Permanently delete a draft | `gmail.compose` | draft_id* | yes |

`list_messages` supports the Gmail UI search syntax via `q`; `read_subjects` is a convenience that fans out to per-message metadata fetches for `Subject` / `From` / `To` / `Date`. `send` content type can be `text/plain` or `text/html`.

\* required

## Scope options

| Scope | Default | Covers |
|---|---|---|
| `https://www.googleapis.com/auth/gmail.readonly` | yes | All read capabilities, history sync |
| `https://www.googleapis.com/auth/gmail.send` | no | `gmail.send` |
| `https://www.googleapis.com/auth/gmail.compose` | no | Create/update/send/delete drafts |
| `https://www.googleapis.com/auth/gmail.modify` | no | Trash/untrash/modify labels on messages and threads, batch modify |
| `https://www.googleapis.com/auth/gmail.labels` | no | Create/update/delete labels |
| `https://www.googleapis.com/auth/gmail.settings.basic` | no | Settings, filters, send-as, S/MIME writes |
| `https://mail.google.com/` | no | Permanent message, thread, and batch delete |
| `https://www.googleapis.com/auth/gmail.insert` | no | Insert/import messages |

Scope separator: space. Refresh-token request includes `offline_access` implicitly via `access_type=offline`.

## Not covered

| API area | Reason |
|---|---|
| `settings.updateAutoForwarding` | Domain-wide delegation (`gmail.settings.sharing`) only |
| `settings.forwardingAddresses.create` / `delete` | Domain-wide delegation only |
| `settings.sendAs.create` / `delete` / `verify` | Domain-wide delegation only |
| `settings.delegates.*` | Domain-wide delegation only, including list/get |
| `settings.cse.identities.*`, `settings.cse.keypairs.*` | Workspace client-side encryption; admin and DWD only |
| `labels.update`, `sendAs.update` (PUT) | Covered by the PATCH capabilities |
| `/upload/...` media endpoints | Multipart/resumable media upload; the JSON `raw` endpoints are used instead |

## Verify method

**Probe:** `gmail.get_profile` (`GET /gmail/v1/users/me/profile`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the stored Google OAuth token. If the access token is expired it is refreshed first; a revoked refresh token gives `INVALID_TOKEN` before any Gmail call. Needs `gmail.readonly` (granted by default) or a broader read scope.

**Status mapping:**
- 200 gives `verified=true`.
- 401 / 403, or `invalid_grant` on refresh, give `INVALID_TOKEN`.
- 429 gives `RATE_LIMITED`.
- 5xx gives `UPSTREAM_ERROR`.

## Provider notes

- **Restricted scopes need verification.** `gmail.readonly`, `gmail.send`, `gmail.modify` are restricted scopes; OAuth consent must be verified by Google before the app moves out of testing (100-user cap).
- **Bodies are base64url, no padding.** `_decode_body` pads back to 4-byte alignment before decoding.
- **`format=metadata` requires `metadataHeaders[]`.** Pass repeated query params; `read_subjects` uses `Subject / From / To / Cc / Date / Message-ID` by default.
- **`gmail.delete_message` skips Trash.** Permanent delete, no recovery. Google requires the full `https://mail.google.com/` scope; `gmail.modify` returns 403.
- **Attachments.** `get_message` returns `attachments[]` (`attachment_id`, `filename`, `mime_type`, `size`); `get_attachment` returns the base64url `data` as-is. Large attachments make large responses; check `size` first.
- **`insert_message` / `import_message` use the JSON `raw` endpoint**, not `/upload`. Pass the full RFC 2822 text in `raw_message`; the adapter base64url-encodes it. Keep messages small (the media upload path is not exposed).
- **Watch needs a Pub/Sub topic** that grants `gmail-api-push@system.gserviceaccount.com` publish rights. A watch expires after 7 days; call `watch_mailbox` again to renew. Marked destructive because it starts sending mailbox change data to an external topic.
- **Settings updates read, merge, then PUT.** Gmail's settings endpoints are PUT-only; the adapter fetches the current value and overlays the fields you pass so omitted fields are not reset.
- **Scrubbed fields.** `send_as[].smtp_msa.password` (SMTP relay credential) and S/MIME `pkcs12` / `encrypted_key_password` (private key material) are dropped from responses.
- **`update_send_as` only works on the primary address** for user OAuth; Google requires domain-wide delegation to edit other aliases.
- **`labelIds` repeats**, not comma-joined. Adapter expands `label_ids` into repeated query params.
- **`history` requires `start_history_id`.** Returns null `history` when the mailbox hasn't changed; tail `historyId` for cursor.
- **Throttling.** Per-user quota of 250 quota units/sec; `send` is 100 quota units. Exceeding returns 429 with `retryAfter`.
- **Legacy Go adapter coexistence.** A subset of capabilities (`gmail.read_subjects`, `gmail.read_body`) exists in the older Go connector under the same names; this Python connector supersedes it.

