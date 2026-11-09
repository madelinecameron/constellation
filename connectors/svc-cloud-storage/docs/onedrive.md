# OneDrive Connector Spec

**Provider ID:** `onedrive`
**Category:** `CategoryStorage`
**Auth flow:** `FlowMicrosoftOAuth`
**Status:** Spec draft — 2026-05-29

## Summary

Browse and manage the user's OneDrive via Microsoft Graph: list children, fetch items by ID or path, search, upload (PUT for ≤4 MiB, resumable upload sessions for larger), download bytes, create folders, move/rename, delete, create share links, and run incremental delta syncs. Item-scoped capabilities accept either a stable `item_id` or a human-readable `path` like `/Documents/notes.md` — the adapter picks the right Graph URL form for each.

## Provider config

```go
"onedrive": {
    ID:              "onedrive",
    DisplayName:     "OneDrive",
    Description:     "Browse and manage OneDrive files",
    Category:        CategoryStorage,
    AuthFlow:        FlowMicrosoftOAuth,
    ClientIDEnv:     "MS_CLIENT_ID",
    ClientSecretEnv: "MS_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an app in Entra ID (Azure portal → App registrations). The same registration backs all Microsoft providers (`onedrive`, `outlook`, `outlook_calendar`, `outlook_contacts`, `teams`) — env `MS_CLIENT_ID` / `MS_CLIENT_SECRET`.
2. Choose **Accounts in any organizational directory and personal Microsoft accounts** (multi-tenant + MSA) so the connector works for both consumer OneDrive and OneDrive for Business. The connector targets the `common` tenant by default (`MS_TENANT`, defaults to `common`).
3. Add Web platform redirect URI: `{host}/v1/integrations/onedrive/connect/callback`.
4. Grant delegated permissions: `Files.Read`, `Files.ReadWrite`, `offline_access`, plus the optional `Files.ReadWrite.All` (for `restore_item`) and `Files.Read.All` (for work or school webhooks and reading drives the user does not own). `offline_access` is what gives the connector a refresh token — without it, the user gets logged out every hour.
5. Create a client secret under **Certificates & secrets** and stash it in `MS_CLIENT_SECRET`.

## Capabilities

Single API surface: Microsoft Graph v1.0 at `https://graph.microsoft.com/v1.0/...`. Item-scoped calls choose between `/me/drive/items/{id}` (when `item_id` is supplied) and `/me/drive/root:/{path}:` (when `path` is supplied).

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `onedrive.list_children` | List children of a folder (root or by id) | `Files.Read` | item_id, path, drive_id, top, select, orderby, next_link | no |
| `onedrive.get_item` | Get a single item by id or path | `Files.Read` | item_id, path, drive_id | no |
| `onedrive.search` | Search the drive or one folder (`search(q='...')`) | `Files.Read` | query*, item_id, path, drive_id, top, next_link | no |
| `onedrive.search_all` | Search files in every drive the user can access, including shared ones (`POST /search/query`, entityTypes `driveItem`, work or school only) | `Files.Read.All` | query*, top, offset | no |
| `onedrive.create_folder` | Create a child folder | `Files.ReadWrite` | parent_id, parent_path, drive_id, name*, conflict_behavior | yes |
| `onedrive.upload_small` | PUT single-shot upload <=4 MiB | `Files.ReadWrite` | parent_id, parent_path, drive_id, name*, content_b64*, conflict_behavior | yes |
| `onedrive.create_upload_session` | Open a resumable upload session | `Files.ReadWrite` | parent_id, parent_path, drive_id, name*, conflict_behavior, description, file_system_info, defer_commit | yes |
| `onedrive.upload_chunk` | PUT a chunk to a session URL | n/a (pre-auth) | upload_url*, content_b64*, start_offset*, total_size* | yes |
| `onedrive.cancel_upload_session` | Abort an upload session | `Files.ReadWrite` | upload_url* | yes |
| `onedrive.download` | Stream file bytes (302 -> CDN), optionally converted | `Files.Read` | item_id, path, drive_id, name, format | no |
| `onedrive.delete_item` | Soft-delete to recycle bin, or `permanentDelete` | `Files.ReadWrite` | item_id, path, drive_id, permanent | yes |
| `onedrive.move_item` | Rename and/or reparent | `Files.ReadWrite` | item_id, path, drive_id, new_name, parent_id, parent_path | yes |
| `onedrive.create_share_link` | Create a sharing link (view/edit/embed) | `Files.ReadWrite` | item_id, path, drive_id, type, scope, password, expiration_datetime, recipients, retain_inherited_permissions | yes |
| `onedrive.delta` | Incremental sync of the drive or one folder (folder: personal only) | `Files.Read` | delta_link, token, drive_id, item_id, path | no |
| `onedrive.get_drive` | Drive metadata, owner and quota (`/me/drive` or `/drives/{id}`) | `Files.Read` | drive_id | no |
| `onedrive.list_drives` | Drives available to the user (`/me/drives`) | `Files.Read` | next_link | no |
| `onedrive.get_special_folder` | Special folder by name (`/drive/special/{name}`) | `Files.Read` | name*, drive_id | no |
| `onedrive.list_followed` | Items the user follows (work or school only) | `Files.Read` | drive_id, top, next_link | no |
| `onedrive.list_activities` | Recent activity on the drive or an item (work or school only) | `Files.Read` | item_id, path, drive_id, next_link | no |
| `onedrive.copy_item` | Async copy (`POST /copy`), returns the monitor URL | `Files.ReadWrite` | item_id, path, drive_id, parent_id, parent_drive_id, name, conflict_behavior, children_only, include_all_version_history | yes |
| `onedrive.get_copy_status` | Poll a copy monitor URL (pre-authorized, host allowlisted) | `Files.ReadWrite` | monitor_url* | no |
| `onedrive.upload_from_url` | OneDrive fetches a file from a URL (`@microsoft.graph.sourceUrl`, personal only, async) | `Files.ReadWrite` | source_url*, name*, parent_id, parent_path, drive_id | yes |
| `onedrive.update_item` | PATCH name, description, fileSystemInfo timestamps | `Files.ReadWrite` | item_id, path, drive_id, name, description, created_at, modified_at, if_match | yes |
| `onedrive.update_content` | Replace an existing file's bytes (<=4 MiB) | `Files.ReadWrite` | item_id, path, drive_id, content_b64*, if_match | yes |
| `onedrive.restore_item` | Restore from recycle bin (personal only) | `Files.ReadWrite.All` | item_id*, parent_id, name | yes |
| `onedrive.preview_item` | Short-lived embeddable preview URLs (work or school only) | `Files.Read` | item_id, path, drive_id, page, zoom | no |
| `onedrive.list_thumbnails` | Thumbnail sets for an item | `Files.Read` | item_id, path, drive_id | no |
| `onedrive.follow_item` | Follow an item (work or school only) | `Files.Read` | item_id, path, drive_id | yes |
| `onedrive.unfollow_item` | Unfollow an item (work or school only) | `Files.Read` | item_id, path, drive_id | yes |
| `onedrive.checkout_item` | Check out a file (work or school only) | `Files.ReadWrite` | item_id, path, drive_id | yes |
| `onedrive.checkin_item` | Check in a file (work or school only) | `Files.ReadWrite` | item_id, path, drive_id, comment, check_in_as | yes |
| `onedrive.discard_checkout` | Discard a checkout (work or school only) | `Files.ReadWrite` | item_id, path, drive_id | yes |
| `onedrive.get_item_analytics` | View counts, all time or last 7 days (work or school only) | `Files.Read` | item_id, path, drive_id, period | no |
| `onedrive.get_activities_by_interval` | Activity counts per day/week/month (work or school only) | `Files.Read` | item_id, path, drive_id, start*, end*, interval, next_link | no |
| `onedrive.list_versions` | Previous versions of a file | `Files.Read` | item_id, path, drive_id, next_link | no |
| `onedrive.get_version` | One file version | `Files.Read` | item_id, path, drive_id, version_id* | no |
| `onedrive.download_version` | Bytes of a previous version (base64) | `Files.Read` | item_id, path, drive_id, version_id* | no |
| `onedrive.restore_version` | Make a previous version current (`restoreVersion`) | `Files.ReadWrite` | item_id, path, drive_id, version_id* | yes |
| `onedrive.list_permissions` | Permissions and links on an item | `Files.Read` | item_id, path, drive_id, next_link | no |
| `onedrive.get_permission` | One permission on an item | `Files.Read` | item_id, path, drive_id, permission_id* | no |
| `onedrive.update_permission` | Change the roles of a permission (`read`, `write`, `owner`; Graph lets PATCH change only roles) | `Files.ReadWrite` | item_id, path, drive_id, permission_id*, roles* | yes |
| `onedrive.delete_permission` | Remove a permission or link | `Files.ReadWrite` | item_id, path, drive_id, permission_id* | yes |
| `onedrive.revoke_grants` | Remove people from a users-scoped sharing link (work or school only; anonymous and organization links return 400) | `Files.ReadWrite` | item_id, path, drive_id, permission_id*, emails* | yes |
| `onedrive.invite` | Share with people by email (`POST /invite`) | `Files.ReadWrite` | item_id, path, drive_id, emails*, roles, message, require_sign_in, send_invitation, expiration_datetime, password, retain_inherited_permissions | yes |
| `onedrive.get_shared_item` | Open an item from a sharing URL or share ID (`/shares/{id}/driveItem`) | `Files.ReadWrite` | share_url, share_id, redeem | no |
| `onedrive.grant_share_access` | Grant people access via an existing link (`/shares/{id}/permission/grant`) | `Files.ReadWrite` | share_url, share_id, emails*, roles | yes |
| `onedrive.list_bundles` | Bundles and photo albums (personal only) | `Files.Read` | albums_only, top, next_link | no |
| `onedrive.get_bundle` | One bundle, optionally with children (personal only) | `Files.Read` | bundle_id*, include_children | no |
| `onedrive.create_bundle` | Create a bundle or album from items (personal only) | `Files.ReadWrite` | name*, item_ids*, album, conflict_behavior | yes |
| `onedrive.add_to_bundle` | Add an item to a bundle (personal only) | `Files.ReadWrite` | bundle_id*, item_id* | yes |
| `onedrive.remove_from_bundle` | Remove an item from a bundle (personal only) | `Files.ReadWrite` | bundle_id*, item_id* | yes |
| `onedrive.update_bundle` | Rename a bundle (personal only) | `Files.ReadWrite` | bundle_id*, name* | yes |
| `onedrive.delete_bundle` | Delete a bundle, keeping its items (personal only) | `Files.ReadWrite` | bundle_id* | yes |
| `onedrive.create_subscription` | Webhook on drive root or a folder (`POST /subscriptions`, changeType `updated`) | `Files.Read` | notification_url*, expiration_datetime*, item_id, drive_id, client_state, include_security_webhooks | yes |
| `onedrive.list_subscriptions` | Active subscriptions on drive resources | `Files.Read` | next_link | no |
| `onedrive.get_subscription` | One subscription | `Files.Read` | subscription_id* | no |
| `onedrive.renew_subscription` | Extend a subscription's expiry | `Files.Read` | subscription_id*, expiration_datetime* | yes |
| `onedrive.delete_subscription` | Delete a subscription | `Files.Read` | subscription_id* | yes |

Items normalized via `_strip_item` (drive item shape: id, name, size, folder, file, parentReference, webUrl, timestamps, eTag, `@microsoft.graph.downloadUrl`).

\* required

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `https://graph.microsoft.com/Files.Read` + `offline_access` | yes | `list_children`, `get_item`, `download`, `search`, `delta`, `get_drive`, `list_drives`, `get_special_folder`, `list_followed`, `list_activities`, `preview_item`, `list_thumbnails`, `follow_item`, `unfollow_item`, `get_item_analytics`, `get_activities_by_interval`, `list_versions`, `get_version`, `download_version`, `list_permissions`, `get_permission`, `list_bundles`, `get_bundle`, `create_subscription`, `list_subscriptions`, `get_subscription`, `renew_subscription`, `delete_subscription` |
| `https://graph.microsoft.com/Files.ReadWrite.All` + `offline_access` | no | `restore_item` |
| `https://graph.microsoft.com/Files.ReadWrite` + `offline_access` | no | `create_folder`, `upload_small`, `create_upload_session`, `upload_chunk`, `cancel_upload_session`, `delete_item`, `move_item`, `create_share_link`, `copy_item`, `get_copy_status`, `upload_from_url`, `update_item`, `update_content`, `checkout_item`, `checkin_item`, `discard_checkout`, `restore_version`, `update_permission`, `delete_permission`, `revoke_grants`, `invite`, `get_shared_item`, `grant_share_access`, `create_bundle`, `add_to_bundle`, `remove_from_bundle`, `update_bundle`, `delete_bundle` |
| `https://graph.microsoft.com/Files.Read.All` + `offline_access` | no | `search_all`, `create_subscription`, `list_subscriptions`, `get_subscription`, `renew_subscription`, `delete_subscription` |

`offline_access` is included with every scope bundle so refresh tokens are issued. Graph access tokens have a 1-hour TTL.

## Verify method

**Probe:** `onedrive.get_drive` with no params (`GET https://graph.microsoft.com/v1.0/me/drive`). One call, no fallback.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowMicrosoftOAuth` refresh runs before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN`. Mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (consent revoked).
- 429 → `RATE_LIMITED` (transient; Graph returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).
- Connection error or timeout → `NETWORK_ERROR`.

## Provider notes

- **ID vs. path addressing.** Every item-scoped capability accepts `item_id` (stable) or `path` (human). The adapter's `_item_path` picks the right URL form. Path lookups percent-encode segments; IDs are opaque base64.
- **Pagination links stay on Graph.** `next_link` and `delta_link` must be `https://graph.microsoft.com` URLs. Anything else is rejected with `BAD_REQUEST` before a request is sent, since `GraphClient.get` attaches the bearer token to whatever URL it is given.
- **Path segments are escaped.** IDs are percent-encoded as one segment; paths are encoded segment by segment and `.`/`..` segments are rejected.
- **Small upload ceiling: 4 MiB.** PUT-to-content caps at 4 MiB. Larger needs `createUploadSession` → `PUT {upload_url}` chunks → final commit.
- **Chunk alignment: 320 KiB.** Non-final chunks must be multiples of 327680 bytes. The adapter validates and returns `BAD_REQUEST` on misalignment.
- **Resumable URL is pre-authorized.** Chunk PUTs and DELETE on the `uploadUrl` don't take bearer auth — the URL is a short-lived signed link. The adapter uses raw `graph.http` (no auth header) for these, and only sends to https:443 on `*.up.1drv.com`, `api.onedrive.com`, `*.sharepoint.com` or `graph.microsoft.com`, with no userinfo.
- **Download via CDN.** `GET /content` 302-redirects to a CDN host; `requests` follows automatically. The shared HTTPClient gets the bytes, not auto-decoded JSON.
- **Search quoting.** `q` is passed inline into the OData function: `root/search(q='{query}')`. Single quotes inside the query are doubled (`'` → `''`) and the result is percent-encoded, so `#`, `?` and `/` stay inside the literal.
- **Delta semantics.** First call returns the full drive contents (potentially huge); subsequent calls take the `next_delta_link` from prior responses. Deleted items have a `deleted` facet. Cache the delta link, not a timestamp.
- **Other drives.** Item-scoped capabilities take an optional `drive_id` (from `list_drives`, or `parentReference.driveId` of a shared item). Without it they address `/me/drive`. Reading drives you do not own needs the `Files.Read.All` scope option on the grant.
- **Tenant flexibility.** Adapter defaults to `common` (works for personal MSA + work). Operators wanting work-only can set `MS_TENANT` to a specific tenant ID.
- **Drive quota.** Personal OneDrive: 5 GB free, 1–6 TB paid. Business: per-license quota (1 TB+). Quota errors surface as Graph 507 `insufficientFreeSpace`.
- **Conflict behavior default `fail`.** Both `create_folder` and `create_upload_session` default to fail-on-conflict so the agent never silently overwrites; `rename` is the safest alternative when retrying.
- **OneNote files.** `.one` notebooks exist as drive items but their content is opaque without the OneNote API. Surface as a file but warn callers attempting to download.
- **Permanent delete.** `delete_item` accepts optional `permanent: true` to skip the recycle bin (calls `permanentDelete` action); default is soft delete.
- **Sharing URLs.** `get_shared_item` and `grant_share_access` take a raw `share_url` and encode it as `u!` + unpadded base64url, per the Graph shares API. `get_shared_item` returns the item with its `drive_id`, so follow-up calls can pass `drive_id` + `item_id`. `get_shared_item` needs `Files.ReadWrite`, the least privilege Graph accepts for `/shares`.
- **Search across drives.** `search_all` calls the Microsoft Search API with `entityTypes: ["driveItem"]`. It needs `Files.Read.All` and works only for work or school accounts. Pages use `from`/`size`: pass `next_offset` back as `offset`. `summary` carries Search hit highlights (`<c0>...</c0>`).
- **Webhooks.** Graph only supports `changeType: updated` on drive items. Personal drives can watch any folder with `Files.Read`. Work or school drives can watch only the root, and Graph requires `Files.Read.All` to create or manage those subscriptions, so the subscription capabilities are listed under both the `Files.Read` and `Files.Read.All` scope options. `clientState` is never echoed back; responses carry `has_client_state` instead. `list_subscriptions` drops subscriptions on non-drive resources, since the app registration is shared with the other Microsoft connectors.
- **Upload from URL.** `upload_from_url` posts `@microsoft.graph.sourceUrl` with `Prefer: respond-async`. Microsoft's servers fetch the URL, not the connector. It returns a monitor URL to poll with `get_copy_status`.
- **Copy is async.** `copy_item` sends `parentReference` with both `id` and `driveId`; `driveId` is `parent_drive_id`, or the source `drive_id` when only `parent_id` is given. Pass `parent_drive_id` to copy into another drive. It returns the `Location` monitor URL. `get_copy_status` polls it without bearer auth, only on `graph.microsoft.com`, `api.onedrive.com`, `*.sharepoint.com` or `*.microsoftpersonalcontent.com` over https:443. A 303 from the monitor means the copy finished.
- **Account-type limits.** `restore_item` and bundles are personal OneDrive only. `preview_item`, follow, checkout/checkin, analytics and activities are OneDrive for work or school only; Graph returns an error on the other account type.
- **Move conflicts surface verbatim.** No auto-rename on `move_item` — 409s are surfaced so the agent decides whether to retry under a different name.

## Not covered

- **Upload session status and deferred commit** (`GET` / `POST` on `uploadUrl`).
- **Create permission** (`POST /items/{id}/permissions`). Application permission only (`FileStorageContainer.Selected`); delegated tokens are rejected.
- **Subscription reauthorize.** It only applies to subscriptions with a `lifecycleNotificationUrl`, which `create_subscription` does not set; use `renew_subscription`.
- **`recent` and `sharedWithMe`.** Deprecated; Graph stops returning data in November 2026. Use `search_all` to find files shared with the user (work or school accounts; the Search API does not support personal accounts).
- **Sensitivity and retention labels, workbook, listItem.** Purview, Excel and SharePoint list APIs need other licensing or `Sites.*` scopes.
- **`subscriptions/socketIo`.** Websocket only.
- **Other users', groups' and sites' drives by owner** (`/users/{id}/drive`, `/groups/{id}/drive`, `/sites/{id}/drive`). These need directory or `Sites.*` scopes; pass `drive_id` to reach a known drive.
