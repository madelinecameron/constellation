# Google Drive Connector Spec

**Provider ID:** `google_drive`
**Category:** `CategoryStorage`
**Auth flow:** `FlowGoogleOAuth`
**Status:** Spec draft — 2026-05-29

## Summary

Browse and manage files in the user's Google Drive: list/filter via Drive's query language, fetch metadata, upload (multipart for ≤5 MiB, resumable for larger), download (including native Workspace files via export), move/rename, delete, share, and run incremental change syncs. The adapter handles Google's mixed Workspace/binary file model by inspecting `mimeType` on download and routing native Docs/Sheets/Slides through `files.export`.

## Provider config

```go
"google_drive": {
    ID:              "google_drive",
    DisplayName:     "Google Drive",
    Description:     "Browse and manage Google Drive files",
    Category:        CategoryStorage,
    AuthFlow:        FlowGoogleOAuth,
    ClientIDEnv:     "GOOGLE_CLIENT_ID",
    ClientSecretEnv: "GOOGLE_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. In Google Cloud Console, create (or reuse) an OAuth 2.0 Client of type **Web application** under the project that hosts Constellation's Google integrations. The same client backs all Google providers (`google_drive`, `google_docs`, `gmail`, `google_calendar`, etc.) — env `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`.
2. Enable the **Google Drive API** for the project.
3. Add the OAuth redirect URI: `{host}/v1/integrations/google_drive/connect/callback`.
4. On the OAuth consent screen, declare the Drive scopes the connector requests (see [Scope options](#scope-options)). `drive` and `drive.file` are restricted scopes — Google requires verification (CASA + brand review) before unrestricted users can grant them in production.
5. While unverified, the consent screen will show an "unverified app" warning and cap testers at 100 users.

## Capabilities

Two API surfaces:

- **Drive API v3:** `https://www.googleapis.com/drive/v3/...` — metadata, queries, change feed, sharing.
- **Upload API v3:** `https://www.googleapis.com/upload/drive/v3/...` — multipart (`uploadType=multipart`) and resumable (`uploadType=resumable`) uploads.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `google_drive.list_files` | List files; supports Drive query `q` | `drive.readonly` | q, page_size, order_by, fields, page_token, drive_id, corpora, include_items_from_all_drives, spaces, include_labels | no |
| `google_drive.get_file` | Get file metadata | `drive.readonly` | file_id*, fields, include_labels | no |
| `google_drive.create_folder` | Create a folder | `drive.file` | name*, parent_id, description, folder_color_rgb, reserved_id, properties, app_properties | yes |
| `google_drive.upload_small` | Multipart upload <=5 MiB | `drive.file` | name*, content_b64*, mime_type, parent_id, upload options (see below) | yes |
| `google_drive.create_upload_session` | Open a resumable upload session | `drive.file` | name*, mime_type, parent_id, total_size, upload options (see below) | yes |
| `google_drive.upload_chunk` | PUT a chunk to a resumable session URL | n/a (pre-auth) | upload_url*, content_b64*, start_offset*, total_size* | yes |
| `google_drive.download` | Download bytes; Workspace files routed through `files.export` | `drive.readonly` | file_id*, export_mime_type, acknowledge_abuse | no |
| `google_drive.delete_file` | Permanent delete (skips trash) | `drive.file` | file_id* | yes |
| `google_drive.move_file` | Rename and/or reparent | `drive.file` | file_id*, new_name, parent_id | yes |
| `google_drive.share` | Create a permission (user/group/domain/anyone) | `drive.file` | file_id*, type*, role*, email_address, domain, allow_file_discovery, expiration_time, send_notification_email, email_message, transfer_ownership, move_to_new_owners_root, use_domain_admin_access | yes |
| `google_drive.start_changes` | Get the starting cursor for change feed | `drive.readonly` | drive_id | no |
| `google_drive.list_changes` | List changes since a page token | `drive.readonly` | page_token*, page_size, drive_id, include_items_from_all_drives, spaces, include_removed, include_corpus_removals, restrict_to_my_drive, include_labels | no |
| `google_drive.create_file` | Create a metadata-only file (e.g. empty Doc/Sheet) | `drive.file` | name*, mime_type, parent_id, description, starred, reserved_id, properties, app_properties, ignore_default_visibility | yes |
| `google_drive.create_shortcut` | Create a shortcut to another file | `drive.file` | name*, target_id*, parent_id, description, reserved_id | yes |
| `google_drive.copy_file` | Copy a file | `drive.file` | file_id*, name, parent_id, description, convert_to_mime_type, starred, reserved_id, properties, app_properties, ocr_language, keep_revision_forever, ignore_default_visibility, copy_comments | yes |
| `google_drive.update_file` | Update metadata (name, description, star, sharing rules, properties) | `drive.file` | file_id*, name, description, starred, folder_color_rgb, writers_can_share, copy_requires_writer_permission, properties, app_properties, content_read_only, content_restriction_reason, inherited_permissions_disabled, download_restricted_for_readers, download_restricted_for_writers | yes |
| `google_drive.update_file_content` | Replace file bytes, multipart <=5 MiB | `drive.file` | file_id*, content_b64*, mime_type, keep_revision_forever, ocr_language, use_content_as_indexable_text | yes |
| `google_drive.trash_file` | Move a file to the trash | `drive.file` | file_id* | yes |
| `google_drive.untrash_file` | Restore a file from the trash | `drive.file` | file_id* | yes |
| `google_drive.empty_trash` | Permanently delete all trashed files | `drive` | drive_id | yes |
| `google_drive.generate_ids` | Reserve file IDs for later creates | `drive.file` | count, space, type | no |
| `google_drive.list_labels` | List Drive labels on a file | `drive.readonly` | file_id*, page_size, page_token | no |
| `google_drive.modify_labels` | Apply, change or remove labels on a file | `drive.file` | file_id*, label_modifications* | yes |
| `google_drive.start_download` | Start a `files.download` long-running operation | `drive.readonly` | file_id*, mime_type, revision_id | no |
| `google_drive.get_operation` | Poll a download operation for its `download_uri` | `drive.readonly` | name* | no |
| `google_drive.list_drives` | List shared drives | `drive.readonly` | q, page_size, page_token, use_domain_admin_access | no |
| `google_drive.get_drive` | Get one shared drive | `drive.readonly` | drive_id*, use_domain_admin_access | no |
| `google_drive.create_drive` | Create a shared drive (idempotent on `request_id`) | `drive` | name*, request_id*, theme_id (set a color later with `update_drive`) | yes |
| `google_drive.update_drive` | Rename / restyle / restrict a shared drive | `drive` | drive_id*, name, color_rgb or theme_id (not both), restriction flags (incl. download_restricted_for_readers/writers), use_domain_admin_access | yes |
| `google_drive.delete_drive` | Permanently delete a shared drive | `drive` | drive_id*, allow_item_deletion (needs use_domain_admin_access), use_domain_admin_access | yes |
| `google_drive.hide_drive` | Hide a shared drive from the default view | `drive` | drive_id* | yes |
| `google_drive.unhide_drive` | Unhide a shared drive | `drive` | drive_id* | yes |
| `google_drive.get_about` | User, storage quota, import/export formats, drive themes | `drive.readonly` | none | no |
| `google_drive.list_apps` | List installed Drive apps | `drive.apps.readonly` | file_extensions, mime_types, language_code | no |
| `google_drive.get_app` | Get one installed Drive app | `drive.apps.readonly` | app_id* | no |
| `google_drive.list_permissions` | List a file's sharing permissions | `drive.readonly` | file_id*, page_size, page_token, include_published_view, use_domain_admin_access | no |
| `google_drive.get_permission` | Get one permission | `drive.readonly` | file_id*, permission_id*, use_domain_admin_access | no |
| `google_drive.update_permission` | Change role or expiry | `drive.file` | file_id*, permission_id*, role, expiration_time, remove_expiration, transfer_ownership, use_domain_admin_access | yes |
| `google_drive.delete_permission` | Revoke a permission | `drive.file` | file_id*, permission_id*, use_domain_admin_access | yes |
| `google_drive.list_access_proposals` | List pending access requests (approvers only) | `drive.readonly` | file_id*, page_size, page_token | no |
| `google_drive.get_access_proposal` | Get one access request | `drive.readonly` | file_id*, proposal_id* | no |
| `google_drive.resolve_access_proposal` | Accept or deny an access request | `drive.file` | file_id*, proposal_id*, action*, roles, view, send_notification | yes |
| `google_drive.list_approvals` | List approvals on a file | `drive.readonly` | file_id*, page_size, page_token | no |
| `google_drive.get_approval` | Get one approval | `drive.readonly` | file_id*, approval_id* | no |
| `google_drive.start_approval` | Request approval from reviewers | `drive.file` | file_id*, reviewer_emails*, due_time, lock_file, message, file_content_change_behavior | yes |
| `google_drive.approve_approval` | Approve as a reviewer | `drive.file` | file_id*, approval_id*, message | yes |
| `google_drive.decline_approval` | Decline as a reviewer | `drive.file` | file_id*, approval_id*, message | yes |
| `google_drive.cancel_approval` | Cancel an approval you started | `drive.file` | file_id*, approval_id*, message | yes |
| `google_drive.comment_on_approval` | Comment on an approval | `drive.file` | file_id*, approval_id*, message* | yes |
| `google_drive.reassign_approval` | Add or replace reviewers | `drive.file` | file_id*, approval_id*, add_reviewer_emails, replace_reviewers, message | yes |
| `google_drive.list_comments` | List comments (with replies) on a file | `drive.readonly` | file_id*, page_size, page_token, include_deleted, start_modified_time | no |
| `google_drive.get_comment` | Get one comment | `drive.readonly` | file_id*, comment_id*, include_deleted | no |
| `google_drive.create_comment` | Add a comment | `drive.file` | file_id*, content*, quoted_text, anchor | yes |
| `google_drive.update_comment` | Edit a comment | `drive.file` | file_id*, comment_id*, content* | yes |
| `google_drive.delete_comment` | Delete a comment | `drive.file` | file_id*, comment_id* | yes |
| `google_drive.list_replies` | List replies to a comment | `drive.readonly` | file_id*, comment_id*, page_size, page_token, include_deleted | no |
| `google_drive.get_reply` | Get one reply | `drive.readonly` | file_id*, comment_id*, reply_id*, include_deleted | no |
| `google_drive.create_reply` | Reply, or resolve/reopen the thread | `drive.file` | file_id*, comment_id*, content, action | yes |
| `google_drive.update_reply` | Edit a reply | `drive.file` | file_id*, comment_id*, reply_id*, content* | yes |
| `google_drive.delete_reply` | Delete a reply | `drive.file` | file_id*, comment_id*, reply_id* | yes |
| `google_drive.list_revisions` | List a file's revisions | `drive.readonly` | file_id*, page_size, page_token | no |
| `google_drive.get_revision` | Get revision metadata | `drive.readonly` | file_id*, revision_id* | no |
| `google_drive.update_revision` | Keep forever / publish settings | `drive.file` | file_id*, revision_id*, keep_forever, published, publish_auto, published_outside_domain | yes |
| `google_drive.delete_revision` | Delete a binary file revision | `drive.file` | file_id*, revision_id* | yes |
| `google_drive.download_revision` | Download a binary revision's bytes (base64) | `drive.readonly` | file_id*, revision_id*, acknowledge_abuse | no |
| `google_drive.watch_changes` | Open a push channel for the change feed to an https webhook | `drive.readonly` | page_token*, address*, channel_id, token, expiration_ms, drive_id, include_items_from_all_drives, spaces, include_removed, include_corpus_removals, restrict_to_my_drive, include_labels | yes |
| `google_drive.watch_file` | Open a push channel for one file | `drive.readonly` | file_id*, address*, channel_id, token, expiration_ms | yes |
| `google_drive.stop_channel` | Stop a push channel | `drive.readonly` | channel_id*, resource_id* | yes |
| `google_drive.create_update_session` | Open a resumable session that overwrites an existing file's bytes | `drive.file` | file_id*, total_size*, mime_type, keep_revision_forever, ocr_language, use_content_as_indexable_text | yes |

All file payloads are normalized via `_strip_file` to `{id, name, mime_type, parents, size, created_at, modified_at, view_url, download_url, owners, shared, trashed, md5_checksum, icon_url, thumbnail_url, is_folder}`.

Optional file keys appear only when Drive returns them: `labels` (when `include_labels` is set), and on `update_file` responses `description`, `starred`, `content_restrictions`, `download_restrictions` and `inherited_permissions_disabled`.

Upload options on `upload_small` and `create_upload_session`: `description`, `convert_to_mime_type` (import into a Google Doc, Sheet or Slides; `mime_type` stays the type of the bytes), `reserved_id` (an ID from `generate_ids`), `properties`, `app_properties`, `ocr_language`, `keep_revision_forever`, `use_content_as_indexable_text`, `ignore_default_visibility`.

File-level calls (`get_file`, `download`, `delete_file`, `move_file`, `share`, uploads and the newer file capabilities) send `supportsAllDrives=true`, so they work on shared drive items. `share` sends `sendNotificationEmail` only for user and group grants, because Drive only allows it for those grant types.

\* required

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://www.googleapis.com/auth/drive.readonly` | yes | `list_files`, `get_file`, `download`, `start_changes`, `list_changes`, `list_labels`, `start_download`, `get_operation`, `list_drives`, `get_drive`, `get_about`, `list_permissions`, `get_permission`, `list_access_proposals`, `get_access_proposal`, `list_approvals`, `get_approval`, `list_comments`, `get_comment`, `list_replies`, `get_reply`, `list_revisions`, `get_revision`, `download_revision`, `watch_changes`, `watch_file`, `stop_channel` |
| `https://www.googleapis.com/auth/drive.file` | no | `create_folder`, `upload_small`, `create_upload_session`, `upload_chunk`, `move_file`, `delete_file`, `share`, `create_file`, `create_shortcut`, `copy_file`, `update_file`, `update_file_content`, `trash_file`, `untrash_file`, `generate_ids`, `modify_labels`, `update_permission`, `delete_permission`, `resolve_access_proposal`, `start_approval`, `approve_approval`, `decline_approval`, `cancel_approval`, `comment_on_approval`, `reassign_approval`, `create_comment`, `update_comment`, `delete_comment`, `create_reply`, `update_reply`, `delete_reply`, `update_revision`, `delete_revision`, `create_update_session` |
| `https://www.googleapis.com/auth/drive` | no | Superset of `drive.file`; full access to all Drive files. Granted in lieu of `drive.file` when users want the agent to manage existing files it didn't create. Required by: `empty_trash`, `create_drive`, `update_drive`, `delete_drive`, `hide_drive`, `unhide_drive` |
| `https://www.googleapis.com/auth/drive.apps.readonly` | no | `list_apps`, `get_app` |

`drive.file` is the preferred write scope — it limits the connector to files it created or that the user opens via a Google Picker. `drive` is the escape hatch for "agent manages my whole Drive" and should be presented with a warning.

## Verify method

**Probe:** `google_drive.get_about` (`GET /drive/v3/about`), run once through `probe_verify`. No other capability is tried. An expired access token is refreshed first.

**Credentials exercised:** the stored Google OAuth token. Any Drive read scope is enough.

**Status mapping:**
- 200 → `verified=true`.
- 401 / 403, or `invalid_grant` on refresh → `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- Anything else → `UPSTREAM_ERROR`.

## Provider notes

- **Workspace files have no bytes.** Native Docs/Sheets/Slides return zero-byte content on `alt=media`. `download` inspects `mimeType` for `application/vnd.google-apps.*` and switches to `files.export`. Default export MIMEs: Doc→PDF, Sheet→PDF, Slides→PDF, Drawing→PNG; override via `export_mime_type`.
- **Export size limit: 10 MB.** Google's export endpoint caps at 10 MB; larger Workspace files need partial export hacks (`fields=exportLinks` + chunked GET on the link). Not yet handled.
- **Upload chunk alignment: 256 KiB.** Non-final chunks must be multiples of 262144 bytes; the adapter validates and returns `BAD_REQUEST` on misalignment.
- **Resumable URL is pre-authorized.** Chunk PUTs to the `Location` URL must NOT send `Authorization` — Google rejects duplicate bearer headers on some paths. The adapter strips auth on chunk requests.
- **`drive.file` scope caveat.** Without `drive` or `drive.readonly`, the agent only sees files it created or that the user explicitly opened. `list_files` returns an empty list for files the agent didn't author — surface this in user-facing copy.
- **Sharing notifications default off.** `share` sets `sendNotificationEmail=false` unless the caller opts in. Ownership transfer needs `role=owner` and `transfer_ownership=true`. Drive does not allow a silent transfer, so the adapter always sends `sendNotificationEmail=true` for it.
- **Change feed.** `changes.list` is paginated and returns either `nextPageToken` (more pages) or `newStartPageToken` (caught up — persist for next sync). Both are surfaced.
- **Shared drives.** `list_files` and `list_changes` take `drive_id` (sets `corpora=drive`, `includeItemsFromAllDrives=true`, `supportsAllDrives=true`). Every newer file call sends `supportsAllDrives=true`.
- **Push channels.** `watch_changes` / `watch_file` register a `web_hook` channel; Google POSTs notifications to the caller's `address` (must be https). The connector never calls that address itself. The channel `token` is not echoed back in responses. Stop with `stop_channel` using the returned `id` + `resource_id`.
- **Long-running downloads.** Google Vids files can only be downloaded via `start_download`, then `get_operation` until `done`; the result carries a `download_uri`. Operations expire after 24 hours and must be polled by the same user.
- **Rate limits.** Drive applies per-user (1000 req / 100 s / user) and per-project quotas. The shared OAuth client is per-Google-project; many providers share the same `GOOGLE_CLIENT_ID`, so the project's daily quota is shared too — watch in production.
- **Trash vs. permanent delete.** `delete_file` always deletes permanently. Use `trash_file` / `untrash_file` to move a file to the trash and restore it.
- **Single-parent model.** Agent-facing model treats `parent_id` as singular (matches Drive UI). The underlying `parents[]` is exposed in responses but writes accept one parent.

