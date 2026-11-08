# Dropbox Connector Spec

**Provider ID:** `dropbox`
**Category:** `CategoryStorage`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary

Browse and manage the user's personal Dropbox: list/search folders, fetch metadata, create folders, upload (small) and download files, plus move/copy/delete. The adapter is split across two hosts — `api.dropboxapi.com` for RPC-style metadata calls and `content.dropboxapi.com` for octet-stream content transfers — but presents them as a single connector. Dropbox's quirk of returning 409 (not 404) for "path not found" is normalized in the adapter so callers see `NOT_FOUND` consistently.

## Provider config

```go
"dropbox": {
    ID:              "dropbox",
    DisplayName:     "Dropbox",
    Description:     "Browse and manage Dropbox files and folders",
    Category:        CategoryStorage,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://www.dropbox.com/oauth2/authorize",
    TokenURL:        "https://api.dropboxapi.com/oauth2/token",
    ClientIDEnv:     "DROPBOX_CLIENT_ID",
    ClientSecretEnv: "DROPBOX_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Create a Dropbox app at https://www.dropbox.com/developers/apps. Pick "Scoped access" and either "Full Dropbox" or "App folder" — the latter sandboxes the connector to a single namespaced folder, which most users will prefer.
2. In the app's **Permissions** tab, enable `files.metadata.read`, `files.content.read`, and `files.content.write`. Saving permissions invalidates existing user tokens — do this before launching.
3. Add the OAuth redirect URI: `{host}/v1/integrations/dropbox/connect/callback`.
4. Copy the app key/secret into `DROPBOX_CLIENT_ID` / `DROPBOX_CLIENT_SECRET`.
5. Dropbox's short-lived access tokens expire in 4 hours; the connector must request `token_access_type=offline` at authorize time to receive a refresh token. This is set on the authorize request, not in provider config.

## Capabilities

Two API surfaces:

- **RPC API:** `https://api.dropboxapi.com/2/...` — JSON in/out for metadata and folder operations.
- **Content API:** `https://content.dropboxapi.com/2/...` — octet-stream body for uploads/downloads, with the JSON arg passed via `Dropbox-API-Arg` header.

### Files

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `dropbox.list_folder` | List a folder; root is `""`, paginated via `cursor` -> `list_folder/continue` | `files.metadata.read` | path, cursor, recursive, include_media_info, limit | no |
| `dropbox.get_metadata` | Get metadata for a single file/folder | `files.metadata.read` | path*, include_media_info | no |
| `dropbox.search` | `search_v2` query + optional path scope; `cursor` continues via `search/continue_v2` | `files.metadata.read` | query, path, max_results, cursor | no |
| `dropbox.create_folder` | Create a folder (`create_folder_v2`) | `files.content.write` | path*, autorename | yes |
| `dropbox.upload` | Single-shot upload, <=150 MB; `content_encoding` is `utf-8` (default) or `base64` | `files.content.write` | path*, content*, content_encoding, mode, autorename | yes |
| `dropbox.download` | Download file bytes; metadata via `Dropbox-API-Result` header | `files.content.read` | path* | no |
| `dropbox.download_zip` | Download a folder as a zip, returned inline as base64; best for small folders | `files.content.read` | path* | no |
| `dropbox.delete` | Soft-delete (30-day undelete window) | `files.content.write` | path* | yes |
| `dropbox.move` | Move/rename a file or folder (`move_v2`) | `files.content.write` | from_path*, to_path*, autorename | yes |
| `dropbox.copy` | Copy a file or folder (`copy_v2`) | `files.content.write` | from_path*, to_path*, autorename | no |
| `dropbox.get_latest_cursor` | Get a folder cursor to pass to list_folder later to see only new changes | `files.metadata.read` | path, recursive, include_deleted | no |
| `dropbox.list_folder_longpoll` | Block until a cursor has changes (`notify.dropboxapi.com`, no auth header); returns `changes` and optional `backoff` | `files.metadata.read` | cursor*, timeout | no |
| `dropbox.list_revisions` | List previous revisions of a file | `files.metadata.read` | path*, mode, limit, before_rev | no |
| `dropbox.restore` | Restore a file to a previous revision | `files.content.write` | path*, rev* | yes |
| `dropbox.permanently_delete` | Permanently delete a file or folder. This cannot be undone | `files.permanent_delete` | path*, parent_rev | yes |
| `dropbox.create_folder_batch` | Create several folders at once; may return a job ID to poll | `files.content.write` | paths*, autorename, force_async | yes |
| `dropbox.check_create_folder_batch` | Check the status of a create_folder_batch job | `files.content.write` | async_job_id* | no |
| `dropbox.delete_batch` | Delete several files or folders at once (30-day undelete window) | `files.content.write` | paths* | yes |
| `dropbox.check_delete_batch` | Check the status of a delete_batch job | `files.content.write` | async_job_id* | no |
| `dropbox.copy_batch` | Copy several files or folders at once; may return a job ID to poll | `files.content.write` | entries*, autorename | yes |
| `dropbox.check_copy_batch` | Check the status of a copy_batch job | `files.content.write` | async_job_id* | no |
| `dropbox.move_batch` | Move several files or folders at once; may return a job ID to poll | `files.content.write` | entries*, autorename, allow_ownership_transfer | yes |
| `dropbox.check_move_batch` | Check the status of a move_batch job | `files.content.write` | async_job_id* | no |
| `dropbox.get_copy_reference` | Get a copy reference that lets another Dropbox account copy this file | `files.content.write` | path* | no |
| `dropbox.save_copy_reference` | Save a copy reference from another account into this Dropbox | `files.content.write` | copy_reference*, path* | yes |
| `dropbox.get_temporary_link` | Get a 4-hour direct download link for a file | `files.content.read` | path* | no |
| `dropbox.get_temporary_upload_link` | Get a one-time link that lets anyone upload a file to a set path | `files.content.write` | path*, mode, autorename, duration | yes |
| `dropbox.save_url` | Have Dropbox download a public URL into a file; returns a job ID | `files.content.write` | path*, url* | yes |
| `dropbox.check_save_url_job` | Check the status of a save_url job | `files.content.write` | async_job_id* | no |
| `dropbox.get_thumbnail` | Get a thumbnail image for a photo or document, base64 encoded | `files.content.read` | path*, format, size, mode | no |
| `dropbox.get_thumbnail_batch` | Get thumbnails for up to 25 images at once, base64 encoded | `files.content.read` | paths*, format, size, mode | no |
| `dropbox.get_preview` | Get a PDF or HTML preview of a document, base64 encoded | `files.content.read` | path*, rev | no |
| `dropbox.export` | Export a non-downloadable file (such as a Paper doc or gsheet), base64 encoded | `files.content.read` | path*, export_format | no |
| `dropbox.lock_files` | Lock files so other users cannot edit them | `files.content.write` | paths* | yes |
| `dropbox.unlock_files` | Release edit locks on files | `files.content.write` | paths* | yes |
| `dropbox.get_file_locks` | Get the edit lock status of files | `files.content.read` | paths* | no |
| `dropbox.get_tags` | Get the tags on files and folders | `files.metadata.read` | paths* | no |
| `dropbox.add_tag` | Add a tag to a file or folder | `files.metadata.write` | path*, tag_text* | yes |
| `dropbox.remove_tag` | Remove a tag from a file or folder | `files.metadata.write` | path*, tag_text* | yes |
| `dropbox.create_paper_doc` | Create a Paper document from HTML, Markdown, or plain text | `files.content.write` | path*, content*, import_format* | yes |
| `dropbox.update_paper_doc` | Replace, append to, or prepend to an existing Paper document | `files.content.write` | path*, content*, import_format*, doc_update_policy, paper_revision | yes |
| `dropbox.get_paper_doc_metadata` | Get the title, owner, status, and revision of a Paper doc | `files.metadata.read` | doc_id or file_id (exactly one) | no |
| `dropbox.upload_session_start` | Start a chunked upload session for files over 150 MB | `files.content.write` | content, close, session_type | yes |
| `dropbox.upload_session_append` | Append a chunk to an upload session | `files.content.write` | session_id*, offset*, content*, close | yes |
| `dropbox.upload_session_append_batch` | Append chunks to several upload sessions in one request | `files.content.write` | entries* (session_id*, offset*, content*, close) | yes |
| `dropbox.upload_session_finish` | Finish an upload session and save the file at a path | `files.content.write` | session_id*, offset*, path*, content, mode, autorename, mute | yes |
| `dropbox.upload_session_start_batch` | Start several empty upload sessions to finish together later | `files.content.write` | num_sessions*, session_type | yes |
| `dropbox.upload_session_finish_batch` | Finish several closed upload sessions and save each file; returns per-entry results directly (`finish_batch_v2`) | `files.content.write` | entries* | yes |

### Account and contacts

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `dropbox.get_current_account` | Get the connected user's Dropbox account profile | `account_info.read` | none | no |
| `dropbox.get_space_usage` | Get the connected user's used and allocated storage space | `account_info.read` | none | no |
| `dropbox.get_features` | Check which optional Dropbox features are enabled for the account | `account_info.read` | features | no |
| `dropbox.get_account` | Get the public profile of another Dropbox account | `sharing.read` | account_id* | no |
| `dropbox.get_account_batch` | Get public profiles for several Dropbox accounts at once | `sharing.read` | account_ids* | no |
| `dropbox.set_profile_photo` | Set the connected user's profile photo (max 10 MB, at least 128x128) | `account_info.write` | photo_base64* | yes |
| `dropbox.delete_profile_photo` | Remove the connected user's profile photo | `account_info.write` | none | yes |
| `dropbox.delete_manual_contacts` | Delete every contact the user added by hand to Dropbox | `contacts.write` | none | yes |
| `dropbox.delete_manual_contacts_batch` | Delete specific manually added contacts by email address | `contacts.write` | email_addresses* | yes |

### File requests

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `dropbox.list_file_requests` | List the user's file requests | `file_requests.read` | limit, cursor | no |
| `dropbox.get_file_request` | Get a file request by ID | `file_requests.read` | id* | no |
| `dropbox.count_file_requests` | Count the user's file requests | `file_requests.read` | none | no |
| `dropbox.create_file_request` | Create a file request so others can upload files into a folder | `file_requests.write` | title*, destination*, description, open, deadline, allow_late_uploads (needs deadline) | yes |
| `dropbox.update_file_request` | Edit a file request's title, folder, deadline, or open state | `file_requests.write` | id*, title, destination, description, open, deadline, allow_late_uploads (needs deadline), clear_deadline | yes |
| `dropbox.delete_file_requests` | Delete closed file requests by ID | `file_requests.write` | ids* | yes |
| `dropbox.delete_all_closed_file_requests` | Delete every closed file request the user owns | `file_requests.write` | none | yes |

### File properties (custom metadata templates)

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `dropbox.list_property_templates` | List the user's custom file property templates | `files.metadata.read` | none | no |
| `dropbox.get_property_template` | Get the name and fields of a file property template | `files.metadata.read` | template_id* | no |
| `dropbox.add_property_template` | Create a custom file property template with string fields | `files.metadata.write` | name*, description*, fields* | yes |
| `dropbox.update_property_template` | Rename a property template or add fields to it | `files.metadata.write` | template_id*, name, description, add_fields | yes |
| `dropbox.remove_property_template` | Delete a property template and its properties from all files | `files.metadata.write` | template_id* | yes |
| `dropbox.add_properties` | Attach custom property values to a file or folder | `files.metadata.write` | path*, property_groups* | yes |
| `dropbox.overwrite_properties` | Replace all custom property values for the given templates on a file | `files.metadata.write` | path*, property_groups* | yes |
| `dropbox.update_properties` | Add, change, or remove individual custom property fields on a file | `files.metadata.write` | path*, update_property_groups* | yes |
| `dropbox.remove_properties` | Remove all custom property values for templates from a file | `files.metadata.write` | path*, property_template_ids* | yes |
| `dropbox.search_properties` | Find files whose custom property fields contain a value | `files.metadata.read` | queries, template_ids, cursor | no |

### Sharing

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `dropbox.list_shared_links` | List shared links the user created, optionally for one path | `sharing.read` | path, direct_only, cursor | no |
| `dropbox.get_shared_link_metadata` | Get the file or folder behind a shared link | `sharing.read` | url*, path, link_password | no |
| `dropbox.download_shared_link_file` | Download a file through a shared link, base64 encoded | `sharing.read` | url*, path, link_password | no |
| `dropbox.list_shared_folders` | List shared folders the user can access | `sharing.read` | limit, cursor | no |
| `dropbox.list_mountable_folders` | List shared folders the user can add to their Dropbox | `sharing.read` | limit, cursor | no |
| `dropbox.get_shared_folder` | Get the settings and policies of a shared folder | `sharing.read` | shared_folder_id* | no |
| `dropbox.list_shared_folder_members` | List users, groups, and invitees of a shared folder | `sharing.read` | shared_folder_id*, limit, cursor | no |
| `dropbox.get_shared_file` | Get sharing details for a file shared with or by the user | `sharing.read` | file* | no |
| `dropbox.get_shared_file_batch` | Get sharing details for up to 100 files at once | `sharing.read` | files* | no |
| `dropbox.list_shared_file_members` | List who a file is shared with | `sharing.read` | file*, include_inherited, limit, cursor | no |
| `dropbox.list_shared_file_members_batch` | List who each of up to 100 files is shared with | `sharing.read` | files*, limit | no |
| `dropbox.list_received_files` | List files other people have shared with the user | `sharing.read` | limit, cursor | no |
| `dropbox.create_shared_link` | Create a shared link to a file or folder | `sharing.write` | path*, audience, access, allow_download, expires, link_password | yes |
| `dropbox.modify_shared_link` | Change who can open a shared link, its expiry, or password | `sharing.write` | url*, audience, access, allow_download, expires, link_password, remove_expiration | yes |
| `dropbox.revoke_shared_link` | Disable a shared link so it no longer works | `sharing.write` | url* | yes |
| `dropbox.share_folder` | Turn a folder into a shared folder; may return a job ID to poll | `sharing.write` | path*, member_policy, acl_update_policy, shared_link_policy, viewer_info_policy, access_inheritance, force_async | yes |
| `dropbox.check_share_job` | Check the status of a share_folder job | `sharing.write` | async_job_id* | no |
| `dropbox.add_folder_member` | Invite people to a shared folder | `sharing.write` | shared_folder_id*, members*, access_level, quiet, custom_message | yes |
| `dropbox.remove_folder_member` | Remove a member from a shared folder; returns a job ID to poll | `sharing.write` | shared_folder_id*, member*, leave_a_copy | yes |
| `dropbox.update_folder_member` | Change a shared folder member's access level; `member` must be a `dbid:` account ID | `sharing.write` | shared_folder_id*, member*, access_level* | yes |
| `dropbox.update_folder_policy` | Change who can join, manage, or link to a shared folder | `sharing.write` | shared_folder_id*, member_policy, acl_update_policy, shared_link_policy, viewer_info_policy | yes |
| `dropbox.set_access_inheritance` | Set whether a shared folder inherits members from its parent | `sharing.write` | shared_folder_id*, access_inheritance* | yes |
| `dropbox.mount_folder` | Add a shared folder the user was invited to into their Dropbox | `sharing.write` | shared_folder_id* | yes |
| `dropbox.unmount_folder` | Remove a shared folder from the user's Dropbox without leaving it | `sharing.write` | shared_folder_id* | yes |
| `dropbox.relinquish_folder_membership` | Leave a shared folder; may return a job ID to poll | `sharing.write` | shared_folder_id*, leave_a_copy | yes |
| `dropbox.transfer_folder` | Transfer ownership of a shared folder to another member | `sharing.write` | shared_folder_id*, to_dropbox_id* | yes |
| `dropbox.unshare_folder` | Stop sharing a folder and remove all members; returns a job ID | `sharing.write` | shared_folder_id*, leave_a_copy | yes |
| `dropbox.check_sharing_job` | Check the status of an unshare_folder or relinquish job | `sharing.write` | async_job_id* | no |
| `dropbox.check_remove_member_job` | Check the status of a remove_folder_member job | `sharing.write` | async_job_id* | no |
| `dropbox.add_file_member` | Share a single file with people | `sharing.write` | file*, members*, access_level, quiet, custom_message, add_message_as_comment | yes |
| `dropbox.remove_file_member` | Stop sharing a file with one member | `sharing.write` | file*, member* | yes |
| `dropbox.update_file_member` | Change a file member's access level | `sharing.write` | file*, member*, access_level* | yes |
| `dropbox.update_file_policy` | Change whether members of a shared file see who viewed it | `sharing.write` | file*, viewer_info_policy* | yes |
| `dropbox.unshare_file` | Stop sharing a file with everyone | `sharing.write` | file* | yes |
| `dropbox.relinquish_file_membership` | Remove the user's own access to a file shared with them | `sharing.write` | file* | yes |

Every entry is normalized to `{type, name, path, id, size?, rev?, content_hash?, server_modified?, client_modified?}` via `_format_entry`.

\* required

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `files.metadata.read` | yes | `list_folder`, `get_metadata`, `search`, `get_latest_cursor`, `list_folder_longpoll`, `list_revisions`, `get_tags`, `get_paper_doc_metadata`, `list_property_templates`, `get_property_template`, `search_properties` |
| `files.content.write` | yes | `create_folder`, `upload`, `delete`, `move`, `copy`, `restore`, `create_folder_batch`, `check_create_folder_batch`, `delete_batch`, `check_delete_batch`, `copy_batch`, `check_copy_batch`, `move_batch`, `check_move_batch`, `get_copy_reference`, `save_copy_reference`, `get_temporary_upload_link`, `save_url`, `check_save_url_job`, `lock_files`, `unlock_files`, `create_paper_doc`, `update_paper_doc`, `upload_session_start`, `upload_session_append`, `upload_session_append_batch`, `upload_session_finish`, `upload_session_start_batch`, `upload_session_finish_batch` |
| `files.content.read` | yes | `download`, `download_zip`, `get_temporary_link`, `get_thumbnail`, `get_thumbnail_batch`, `get_preview`, `export`, `get_file_locks` |
| `account_info.read` | yes | `get_current_account`, `get_space_usage`, `get_features` |
| `account_info.write` | no | `set_profile_photo`, `delete_profile_photo` |
| `contacts.write` | no | `delete_manual_contacts`, `delete_manual_contacts_batch` |
| `files.permanent_delete` | no | `permanently_delete` |
| `files.metadata.write` | no | `add_tag`, `remove_tag`, `add_property_template`, `update_property_template`, `remove_property_template`, `add_properties`, `overwrite_properties`, `update_properties`, `remove_properties` |
| `file_requests.read` | no | `list_file_requests`, `get_file_request`, `count_file_requests` |
| `file_requests.write` | no | `create_file_request`, `update_file_request`, `delete_file_requests`, `delete_all_closed_file_requests` |
| `sharing.read` | no | `list_shared_links`, `get_shared_link_metadata`, `download_shared_link_file`, `list_shared_folders`, `list_mountable_folders`, `get_shared_folder`, `list_shared_folder_members`, `get_shared_file`, `get_shared_file_batch`, `list_shared_file_members`, `list_shared_file_members_batch`, `list_received_files`, `get_account`, `get_account_batch` |
| `sharing.write` | no | `create_shared_link`, `modify_shared_link`, `revoke_shared_link`, `share_folder`, `check_share_job`, `add_folder_member`, `remove_folder_member`, `update_folder_member`, `update_folder_policy`, `set_access_inheritance`, `mount_folder`, `unmount_folder`, `relinquish_folder_membership`, `transfer_folder`, `unshare_folder`, `check_sharing_job`, `check_remove_member_job`, `add_file_member`, `remove_file_member`, `update_file_member`, `update_file_policy`, `unshare_file`, `relinquish_file_membership` |

Scopes are declared on the Dropbox app side (Permissions tab) and granted by the user during OAuth consent. The four default scopes cover the original file capabilities plus account info. The other scopes are opt-in: enable them in the app's Permissions tab before users connect, or users must reconnect to grant them. Operators wanting read-only deployments should drop `files.content.write` and `files.content.read` from the app's permission list and re-prompt users.

## Verify method

**Probe:** `dropbox.get_current_account` (`POST https://api.dropboxapi.com/2/users/get_current_account`). One read-only call with no params that returns `{account_id, name, email}`. No other capability is tried if it fails.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (Dropbox short-lived tokens last ~4h, so verify-during-sweep refreshes frequently).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account disabled, or scope missing — the call needs `account_info.read` which is implicit).
- 429 → `RATE_LIMITED` (transient; Dropbox returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **409 means "path error", not "conflict".** Dropbox returns 409 for not-found, conflict, malformed-path, and most write failures. The adapter's `_DropboxHTTPClient._classify_response` inspects `error_summary` and maps `*not_found*` to `NOT_FOUND`, everything else to `UPSTREAM_ERROR`.
- **Root path is `""`.** Calling `list_folder` with `"/"` is silently coerced to `""` to avoid Dropbox's `path/malformed_path` error.
- **Cursor wins.** When `list_folder` is called with a `cursor`, all other listing params are ignored and the request hits `list_folder/continue` instead.
- **Upload size limit: 150 MB** per single PUT. Larger uploads use `upload_session_start`, `upload_session_append` and `upload_session_finish` with base64 chunks. Each response returns the next `offset`; Dropbox rejects a wrong offset with `incorrect_offset` (surfaces as `UPSTREAM_ERROR`). Dropbox has no idempotency keys; the offset check is what prevents a retried chunk being written twice. `upload_session_append_batch` sends one chunk per session in a single request (max 500 sessions, 150 MiB total) and reports success or failure per session; a failed entry does not fail the call.
- **Content encoding.** `dropbox.upload` takes `content_encoding`: `utf-8` (default, for text) or `base64` (for binary). Upload session chunks are always base64.
- **Void routes.** Routes whose argument type is Void (`get_current_account`, `get_space_usage`, `file_requests/count`, ...) are sent a `null` JSON body.
- **Async jobs.** Batch copy/move/delete/create-folder, `save_url`, `share_folder` and member removal can return `{status: in_progress, async_job_id}`. Poll the matching `check_*` capability until `status` is `complete` or `failed`.
- **Member selectors.** Sharing params named `member`/`members` take an email address or a `dbid:` account ID; anything containing `@` is sent as an email. `update_folder_member` is the exception: Dropbox only accepts a `dbid:` ID there, so an email is rejected with `BAD_REQUEST`.
- **Longpoll.** `list_folder_longpoll` holds the request open for `timeout` seconds plus up to 90 s of Dropbox jitter. When it returns `changes: true`, call `list_folder` with the same cursor. Honor `backoff` before polling again.
- **Not covered.** `account/get_photo` (not in the public HTTP reference; `profile_photo_url` from `get_current_account`/`get_account` covers it), `sharing/relinquish_access` (private scope), team-auth routes, Paper `paper/docs/*` and `paper/folders/*` (deprecated; only `paper/docs/get_metadata` is still live and is covered) and every deprecated v1 route.
- **Download response shape.** The adapter returns `{metadata, content_base64, size_bytes}` but `content_base64` is actually `bytes.hex()` (hex, not base64). Either the field is misnamed or the encoding is wrong — flag for fix.
- **Mode flags.** `upload.mode` is `add` (fail on conflict) or `overwrite`; `add` plus `autorename: true` is the safest default and what the adapter ships.
- **Rate limits.** Dropbox returns 429 with a `Retry-After` header per endpoint family; the shared HTTPClient honors it.
- **Search.** `files/search_v2` is eventually consistent — newly-uploaded files may take a minute to be indexed. Surface in capability help text once it becomes user-facing.
- **Binary content encoding.** Upload `content` and download bodies are base64-encoded (matches Drive/OneDrive). The legacy `bytes.hex()` shape on download is a bug to fix; field is `content_base64`.
