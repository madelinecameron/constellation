# Outlook Mail Connector Spec

**Provider ID:** `outlook`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowMicrosoftOAuth`
**Status:** Spec draft — 2026-05-29

## Summary
Read and send Outlook mail via Microsoft Graph — list/get messages, send/reply, move/delete, list folders, and incrementally sync via Graph delta queries. Shares the Microsoft Entra app registration with Teams / OneDrive / Outlook Calendar (`MS_CLIENT_ID` / `MS_CLIENT_SECRET`).

## Provider config

```go
"outlook": {
    ID:              "outlook",
    DisplayName:     "Outlook Mail",
    Description:     "Send and read Outlook mail",
    Category:        CategoryCommunication,
    AuthFlow:        FlowMicrosoftOAuth,
    ClientIDEnv:     "MS_CLIENT_ID",
    ClientSecretEnv: "MS_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

Redirect URI: `{host}/v1/integrations/outlook/connect/callback`.

1. Register an application in Microsoft Entra (Azure AD) at https://portal.azure.com.
2. Add the redirect URI under **Authentication → Web platform**.
3. Under **API permissions**, grant the delegated Microsoft Graph permissions matching the chosen scope options below.
4. Set `MS_CLIENT_ID`, `MS_CLIENT_SECRET`, and optionally `MS_TENANT` (`common` by default; pin to a specific tenant ID for single-tenant deployments) on the host.

`offline_access` is requested automatically to get a refresh token.

## Capabilities

Microsoft Graph v1.0 — `https://graph.microsoft.com/v1.0`. The shared `GraphClient` always sends `Prefer: IdType="ImmutableId"` so message IDs survive move/copy.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `outlook.list_messages` | List messages in a folder; supports `$search`, `$filter`, `$orderby`, `$select`, `$top` | `Mail.Read` | folder_id, all_folders, search, filter, orderby, top, skip, next_link | no |
| `outlook.get_message` | Get a single message | `Mail.Read` | id*, body_type | no |
| `outlook.send_message` | Send a message immediately (no draft) | `Mail.Send` | to*, subject*, body*, body_type, cc, bcc | yes |
| `outlook.reply_message` | Reply or reply-all to a message | `Mail.Send` | id*, comment, reply_all | yes |
| `outlook.delete_message` | Soft-delete (moves to Deleted Items) | `Mail.ReadWrite` | id* | yes |
| `outlook.move_message` | Move message to a folder | `Mail.ReadWrite` | id*, destination_folder_id* | yes |
| `outlook.copy_message` | Copy message to a folder | `Mail.ReadWrite` | id*, destination_folder_id* | no |
| `outlook.forward_message` | Forward a message | `Mail.Send` | id*, to*, comment | yes |
| `outlook.create_draft` | Create a draft message, in Drafts or in `folder_id` | `Mail.ReadWrite` | to, subject, body, body_type, cc, bcc, folder_id | yes |
| `outlook.update_message` | Patch flag/isRead/categories/body on an existing message | `Mail.ReadWrite` | id*, isRead, flag, categories, body | yes |
| `outlook.send_draft` | Send an existing draft | `Mail.Send` | id* | yes |
| `outlook.list_folders` | List mail folders | `Mail.Read` | top, include_hidden, next_link | no |
| `outlook.create_folder` | Create a child mail folder | `Mail.ReadWrite` | displayName*, parent_folder_id | yes |
| `outlook.delete_folder` | Delete a mail folder | `Mail.ReadWrite` | folder_id* | yes |
| `outlook.list_attachments` | List attachments on a message | `Mail.Read` | id*, next_link | no |
| `outlook.get_attachment` | Get one attachment (file/item/reference) | `Mail.Read` | id*, attachment_id* | no |
| `outlook.add_attachment` | Add an attachment to a draft | `Mail.ReadWrite` | id*, name*, content_bytes*, content_type | yes |
| `outlook.delete_message_permanent` | Hard-delete an item already in Deleted Items | `Mail.ReadWrite` | id* | yes |
| `outlook.delta_messages` | Incremental sync of a folder's messages | `Mail.Read` | folder_id, delta_link | no |
| `outlook.get_me` | Get the signed-in user's profile | `User.Read` | | no |
| `outlook.get_message_mime` | Raw MIME source (`GET /me/messages/{id}/$value`) | `Mail.Read` | message_id* | no |
| `outlook.create_reply_draft` | Create a reply or reply-all draft (`createReply` / `createReplyAll`) | `Mail.ReadWrite` | message_id*, comment, reply_all | yes |
| `outlook.create_forward_draft` | Create a forward draft (`createForward`) | `Mail.ReadWrite` | message_id*, to, comment | yes |
| `outlook.purge_message` | Permanently delete from any folder (`permanentDelete`); kept in Recoverable Items/purges until retention ends | `Mail.ReadWrite` | message_id* | yes |
| `outlook.delete_attachment` | Remove an attachment from a message | `Mail.ReadWrite` | message_id*, attachment_id* | yes |
| `outlook.get_folder` | Get one mail folder | `Mail.Read` | folder_id* | no |
| `outlook.list_child_folders` | List subfolders of a folder | `Mail.Read` | folder_id*, top, include_hidden, next_link | no |
| `outlook.update_folder` | Rename a folder | `Mail.ReadWrite` | folder_id*, display_name* | yes |
| `outlook.move_folder` | Move a folder under another folder | `Mail.ReadWrite` | folder_id*, destination_folder_id* | yes |
| `outlook.copy_folder` | Copy a folder under another folder | `Mail.ReadWrite` | folder_id*, destination_folder_id* | yes |
| `outlook.delta_folders` | Incremental sync of the top-level folder list | `Mail.Read` | delta_link | no |
| `outlook.create_search_folder` | Create a `mailSearchFolder` | `Mail.ReadWrite` | display_name*, filter_query*, source_folder_ids*, include_nested_folders, parent_folder_id | yes |
| `outlook.list_rules` | Inbox rules with their conditions, actions, and run order | `MailboxSettings.Read` | | no |
| `outlook.get_rule` | Get one Inbox rule | `MailboxSettings.Read` | rule_id* | no |
| `outlook.create_rule` | Create an Inbox rule | `MailboxSettings.ReadWrite` | display_name*, actions*, conditions, exceptions, sequence, is_enabled | yes |
| `outlook.update_rule` | Patch an Inbox rule | `MailboxSettings.ReadWrite` | rule_id*, display_name, actions, conditions, exceptions, sequence, is_enabled | yes |
| `outlook.delete_rule` | Permanently remove a rule so it stops acting on new mail | `MailboxSettings.ReadWrite` | rule_id* | yes |
| `outlook.list_categories` | List master categories | `MailboxSettings.Read` | | no |
| `outlook.get_category` | A category's name and preset color | `MailboxSettings.Read` | category_id* | no |
| `outlook.create_category` | Add a category | `MailboxSettings.ReadWrite` | display_name*, color | yes |
| `outlook.update_category` | Change a category's color | `MailboxSettings.ReadWrite` | category_id*, color* | yes |
| `outlook.delete_category` | Delete a category | `MailboxSettings.ReadWrite` | category_id* | yes |
| `outlook.list_focused_overrides` | List Focused Inbox sender overrides | `Mail.Read` | | no |
| `outlook.create_focused_override` | Always sort a sender into Focused or Other | `Mail.ReadWrite` | sender_email*, classify_as*, sender_name | yes |
| `outlook.update_focused_override` | Change an override's classification | `Mail.ReadWrite` | override_id*, classify_as* | yes |
| `outlook.delete_focused_override` | Remove an override | `Mail.ReadWrite` | override_id* | yes |
| `outlook.get_mailbox_settings` | Automatic replies, time zone, language, working hours | `MailboxSettings.Read` | | no |
| `outlook.update_mailbox_settings` | Patch automatic replies, time zone, language, formats, working hours | `MailboxSettings.ReadWrite` | automatic_replies_*, time_zone, language_locale, date_format, time_format, delegate_meeting_message_delivery_options, working_* | yes |
| `outlook.list_supported_languages` | Locales the mailbox supports | `User.Read` | | no |
| `outlook.list_supported_time_zones` | Time zones the mailbox supports | `User.Read` | time_zone_standard | no |
| `outlook.get_mail_tips` | MailTips (out of office, mailbox full, etc.) for recipients | `Mail.Read` | email_addresses*, options | no |
| `outlook.send_mime_message` | Send a full MIME message (`POST /me/sendMail`, `Content-Type: text/plain`, base64 body) | `Mail.Send` | mime or mime_base64 | yes |
| `outlook.create_mime_draft` | Create a draft from a full MIME message (`POST /me/messages`, text/plain) | `Mail.ReadWrite` | mime or mime_base64 | yes |
| `outlook.add_item_attachment` | Embed a message, event, or contact in a draft (`itemAttachment`) | `Mail.ReadWrite` | message_id*, name*, item_type*, subject, body, body_type, to, start, end, time_zone, given_name, surname, email_addresses | yes |
| `outlook.update_search_folder` | Patch a `mailSearchFolder` | `Mail.ReadWrite` | folder_id*, display_name, filter_query, source_folder_ids, include_nested_folders | yes |
| `outlook.get_message_extension` | Get one open extension on a message by name (`GET /me/messages/{id}/extensions/{name}`) | `Mail.Read` | message_id*, extension_name* | no |
| `outlook.create_message_extension` | Add an `openTypeExtension` with custom data | `Mail.ReadWrite` | message_id*, extension_name*, data* | yes |
| `outlook.update_message_extension` | Add or change fields in an open extension; fields not sent are kept (Graph merges) | `Mail.ReadWrite` | message_id*, extension_name*, data* | yes |
| `outlook.delete_message_extension` | Delete an open extension | `Mail.ReadWrite` | message_id*, extension_name* | yes |
| `outlook.get_message_extended_properties` | Read single- or multi-value MAPI extended properties | `Mail.Read` | message_id*, property_ids*, multi_value | no |
| `outlook.set_message_extended_property` | Create or change one MAPI extended property | `Mail.ReadWrite` | message_id*, property_id*, value or values | yes |
| `outlook.purge_folder` | Permanently delete a folder and its contents (`permanentDelete`) | `Mail.ReadWrite` | folder_id* | yes |
| `outlook.get_folder_extended_properties` | Read single- or multi-value MAPI extended properties on a folder | `Mail.Read` | folder_id*, property_ids*, multi_value | no |
| `outlook.set_folder_extended_property` | Create or change one MAPI extended property on a folder | `Mail.ReadWrite` | folder_id*, property_id*, value or values | yes |
| `outlook.list_shared_folders` | List top-level folders in a shared mailbox | `Mail.Read.Shared` | mailbox*, top, include_hidden, next_link | no |
| `outlook.list_shared_child_folders` | List child folders in a shared mailbox | `Mail.Read.Shared` | mailbox*, folder_id*, top, include_hidden, next_link | no |
| `outlook.list_shared_messages` | List messages in a shared mailbox folder, or across all folders | `Mail.Read.Shared` | mailbox*, folder_id, all_folders, search, filter, orderby, top, skip, next_link | no |
| `outlook.get_shared_message` | Get one message with body from a shared mailbox | `Mail.Read.Shared` | mailbox*, message_id*, select, body_format | no |
| `outlook.delta_shared_messages` | Incremental sync of a shared mailbox folder | `Mail.Read.Shared` | mailbox*, folder_id, delta_link | no |
| `outlook.list_shared_attachments` | List attachments on a shared mailbox message | `Mail.Read.Shared` | mailbox*, message_id*, next_link | no |
| `outlook.get_shared_attachment` | Get one attachment with content from a shared mailbox | `Mail.Read.Shared` | mailbox*, message_id*, attachment_id* | no |
| `outlook.create_shared_draft` | Create a draft in a shared mailbox | `Mail.ReadWrite.Shared` | mailbox*, to, subject, body, body_type, cc, bcc, folder_id | yes |
| `outlook.update_shared_message` | Patch read state, flag, categories, importance, body | `Mail.ReadWrite.Shared` | mailbox*, message_id*, is_read, categories, importance, flag, body, body_type | yes |
| `outlook.move_shared_message` | Move a message within a shared mailbox | `Mail.ReadWrite.Shared` | mailbox*, message_id*, destination_folder_id* | yes |
| `outlook.copy_shared_message` | Copy a message within a shared mailbox | `Mail.ReadWrite.Shared` | mailbox*, message_id*, destination_folder_id* | yes |
| `outlook.delete_shared_message` | Move a shared mailbox message to Deleted Items | `Mail.ReadWrite.Shared` | mailbox*, message_id* | yes |
| `outlook.create_shared_folder` | Create a folder in a shared mailbox | `Mail.ReadWrite.Shared` | mailbox*, display_name*, parent_folder_id | yes |
| `outlook.add_shared_attachment` | Attach a small file to a shared mailbox draft | `Mail.ReadWrite.Shared` | mailbox*, message_id*, name*, content_bytes*, content_type | yes |
| `outlook.send_shared_message` | Send mail from a shared mailbox (`POST /users/{mailbox}/sendMail`) | `Mail.Send.Shared` | mailbox*, to*, subject*, body*, body_type, cc, bcc, save_to_sent_items | yes |
| `outlook.reply_shared_message` | Reply or reply-all from a shared mailbox | `Mail.Send.Shared` | mailbox*, message_id*, comment, reply_all | yes |
| `outlook.forward_shared_message` | Forward a message from a shared mailbox | `Mail.Send.Shared` | mailbox*, message_id*, to*, comment | yes |
| `outlook.send_shared_draft` | Send a draft from a shared mailbox | `Mail.Send.Shared` | mailbox*, message_id* | yes |
| `outlook.list_notes` | List notes in the Notes folder (`GET /me/notes`) | `ShortNotes.Read` | top, filter, orderby, next_link | no |
| `outlook.get_note` | Get one note with body | `ShortNotes.Read` | note_id* | no |
| `outlook.create_note` | Create a note | `ShortNotes.ReadWrite` | body*, subject, body_type, categories | yes |
| `outlook.update_note` | Patch a note; `change_key` is sent as `If-Match` | `ShortNotes.ReadWrite` | note_id*, subject, body, body_type, categories, change_key | yes |
| `outlook.delete_note` | Remove a note from the Notes folder | `ShortNotes.ReadWrite` | note_id* | yes |
| `outlook.delta_notes` | Incremental sync of notes (`/me/notes/delta`) | `ShortNotes.Read` | delta_link | no |
| `outlook.list_note_attachments` | List a note's inline images | `ShortNotes.Read` | note_id* | no |
| `outlook.add_note_attachment` | Add an inline image (png, jpeg, gif, bmp; up to 3 MB) | `ShortNotes.ReadWrite` | note_id*, name*, content_type*, content_bytes*, content_id* | yes |
| `outlook.delete_note_attachment` | Remove an inline image from a note | `ShortNotes.ReadWrite` | note_id*, attachment_id* | yes |

`folder_id` defaults to `inbox` (Graph well-known name) and also accepts `sentitems`, `drafts`, `deleteditems`, `junkemail`, `archive`, or a real folder ID. `list_messages` supports `$search` (mutually exclusive with `$filter`) and `$orderby` (defaults `receivedDateTime DESC`). `send_message` `body_type` is `Text` (default) or `HTML`.

\* required

## Scope options

| Scope | Default | Covers |
|---|---|---|
| `https://graph.microsoft.com/Mail.Read` | yes | `list_messages`, `get_message`, `list_folders`, `list_attachments`, `get_attachment`, `delta_messages`, `get_message_mime`, `get_folder`, `list_child_folders`, `delta_folders`, `list_focused_overrides`, `get_mail_tips`, `get_message_extension`, `get_message_extended_properties`, `get_folder_extended_properties` |
| `https://graph.microsoft.com/Mail.ReadWrite` | no | `delete_message`, `move_message`, `copy_message`, `create_draft`, `update_message`, `create_folder`, `delete_folder`, `add_attachment`, `delete_message_permanent`, `create_reply_draft`, `create_forward_draft`, `purge_message`, `delete_attachment`, `update_folder`, `move_folder`, `copy_folder`, `create_search_folder`, `create_focused_override`, `update_focused_override`, `delete_focused_override`, `create_mime_draft`, `add_item_attachment`, `update_search_folder`, `create_message_extension`, `update_message_extension`, `delete_message_extension`, `set_message_extended_property`, `purge_folder`, `set_folder_extended_property` |
| `https://graph.microsoft.com/Mail.Send` | no | `send_message`, `reply_message`, `forward_message`, `send_draft`, `send_mime_message` |
| `https://graph.microsoft.com/MailboxSettings.Read` | no | `get_mailbox_settings`, `list_rules`, `get_rule`, `list_categories`, `get_category` |
| `https://graph.microsoft.com/MailboxSettings.ReadWrite` | no | `update_mailbox_settings`, `create_rule`, `update_rule`, `delete_rule`, `create_category`, `update_category`, `delete_category` |
| `https://graph.microsoft.com/User.Read` | yes | `get_me`, `list_supported_languages`, `list_supported_time_zones` |
| `https://graph.microsoft.com/ShortNotes.Read` | no | `list_notes`, `get_note`, `delta_notes`, `list_note_attachments` |
| `https://graph.microsoft.com/ShortNotes.ReadWrite` | no | `create_note`, `update_note`, `delete_note`, `add_note_attachment`, `delete_note_attachment` |
| `https://graph.microsoft.com/Mail.Read.Shared` | no | `list_shared_folders`, `list_shared_child_folders`, `list_shared_messages`, `get_shared_message`, `delta_shared_messages`, `list_shared_attachments`, `get_shared_attachment` |
| `https://graph.microsoft.com/Mail.ReadWrite.Shared` | no | `create_shared_draft`, `update_shared_message`, `move_shared_message`, `copy_shared_message`, `delete_shared_message`, `create_shared_folder`, `add_shared_attachment` |
| `https://graph.microsoft.com/Mail.Send.Shared` | no | `send_shared_message`, `reply_shared_message`, `forward_shared_message`, `send_shared_draft` |
| `offline_access` | always | Refresh-token issuance |

## Verify method

**Probe:** `outlook.get_me` (`GET https://graph.microsoft.com/v1.0/me`). One request, no fallback. It needs only `User.Read`, which is granted by default.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowMicrosoftOAuth` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (admin consent revoked or `User.Read` removed — rare since it's default-granted).
- 429 → `RATE_LIMITED` (transient; Graph returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Immutable IDs.** `Prefer: IdType="ImmutableId"` is set globally; without it, Graph rotates message IDs on move/copy and breaks delta sync state.
- **`$search` and `$filter` are mutually exclusive.** Adapter prefers `$search` when both are supplied.
- **`/me/sendMail` returns 202 + empty body.** Adapter surfaces `{sent: true}` without a message ID; if the caller needs the ID, use `delta_messages` against Sent Items.
- **Reply vs. ReplyAll.** Pass `reply_all: true` to flip the action. `comment` is prepended to the original body.
- **Delete moves to Deleted Items.** `delete_message_permanent` issues `DELETE` on a message already in Deleted Items. `purge_message` and `purge_folder` call `permanentDelete`, which works from any folder. A purged message goes to the Recoverable Items purges folder: users cannot get it back, but it is kept until the retention period ends or a hold lifts. A purged folder is removed outright.
- **Delta sync state cursor.** `delta_messages` returns `next_delta_link`; persist it for the next call. Omitting it starts a fresh sync. Items Graph reports as deleted or moved out (`@removed`) come back with `removed: true` and `removed_reason`; only `id` is set on them. This applies to `delta_messages`, `delta_shared_messages`, `delta_folders` and `delta_notes`.
- **Pagination via `@odata.nextLink`.** Surfaced as `next_link`; pass it back as the `next_link` param to get the next page. `next_link` and `delta_link` must be `https://graph.microsoft.com/v1.0/` links for the same collection the capability reads (same mailbox, same resource path). A link to another path or mailbox, or one with `..` segments, is rejected. This keeps the token on Graph and stops a link from reaching data outside the capability's grant.
- **Path segments.** IDs are percent-encoded before they go into a URL path; `.` and `..` are rejected.
- **Inbox rules.** `conditions`, `exceptions` and `actions` use snake_case keys that map one to one to Graph `messageRulePredicates` / `messageRuleActions`. Address lists take plain email strings. `min_size_kb` / `max_size_kb` map to `withinSizeRange` in `conditions` and `exceptions` only; they are rejected in `actions`.
- **Categories cannot be renamed.** Graph only allows changing `color` after creation.
- **Not covered.** Large attachment upload sessions (3 to 150 MB chunked `PUT`), raw attachment `$value`, creating `referenceAttachment` (beta only), change-notification subscriptions (need a public webhook endpoint), message trace (admin/app permission), schema extensions (app registration owned), open extensions on folders (Graph does not support them), listing every open extension on a message (v1.0 only documents reading one by name), and beta-only APIs such as `userConfiguration`, mentions, `exportItems` and message `unsubscribe`.
- **Throttling.** Mailbox-level: ~10,000 requests per 10 minutes per mailbox, with `Retry-After` on 429s.
- **MIME.** `send_mime_message` and `create_mime_draft` take raw RFC 822 text in `mime` (the adapter base64 encodes it) or pre-encoded `mime_base64`. Use these for S/MIME signed or encrypted mail.
- **Open extensions vs. extended properties.** Open extensions hold app data as JSON keyed by `extension_name`; `id`, `extensionName` and `@`-prefixed keys are reserved. Values must be text, numbers, booleans or lists of those; Graph rejects `null`, so a field cannot be cleared by update. To drop fields, delete the extension and create it again. Extended properties are raw MAPI properties addressed by IDs like `String {guid} Name Color`.
- **Notes.** `/me/notes` is Outlook's simple Notes folder, gated by the `ShortNotes.*` delegated permissions. Note attachments are inline images only; reference them in an HTML body with `<img src="cid:{content_id}">`. A stale `change_key` on `update_note` returns 412, surfaced as `BAD_REQUEST`.
- **Shared and delegated mailboxes.** The `*_shared_*` capabilities run the same calls under `/users/{mailbox}` with the delegated `Mail.*.Shared` permissions. `mailbox` must be an email address or a user object ID; anything else is rejected before a request is made. The signed-in user also needs Exchange access to that mailbox (Full Access, Send As or Send on Behalf), otherwise Graph returns 403 or 404. A 403 `ErrorAccessDenied` on a shared call is surfaced as `BAD_REQUEST` naming the mailbox, not `INVALID_TOKEN`, so a missing delegation does not trigger a reconnect. Whether a send shows as "on behalf of" depends on which Exchange permission was granted.
- **Body format preference.** `get_message` sends `Prefer: outlook.body-content-type="<text|html>"` to force the desired body shape.

