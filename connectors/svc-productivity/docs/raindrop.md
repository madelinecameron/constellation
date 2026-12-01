# Raindrop.io Connector Spec

**Provider ID:** `raindrop`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2`
**Mission-fit (V/E/M):** U=5 A=5 S=5 (M=15) — bookmarks; agent can save/recall across the web
**Status:** Spec draft — 2026-05-29

## Summary
Save and recall bookmarks across the user's Raindrop.io collections — search, tag, organize into nested collections, and capture new links. Gives the agent a durable, user-curated reading list and reference index.

## Provider config

```go
"raindrop": {
    ID:              "raindrop",
    DisplayName:     "Raindrop.io",
    Description:     "Save and recall bookmarks; manage collections, tags, and search across your Raindrops",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://raindrop.io/oauth/authorize",
    TokenURL:        "https://raindrop.io/oauth/access_token",
    ClientIDEnv:     "RAINDROP_CLIENT_ID",
    ClientSecretEnv: "RAINDROP_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Register an app at https://app.raindrop.io/settings/integrations (click "Create new app").
2. Set redirect URI to `https://<constellation-host>/v1/integrations/raindrop/connect/callback`.
3. Populate `RAINDROP_CLIENT_ID` and `RAINDROP_CLIENT_SECRET`.
4. Raindrop's OAuth has no fine-grained scopes — all-or-nothing token. Scope-string is empty in the authorize URL.
5. Access tokens are bearer; refresh tokens issued by default. Access token TTL: 14 days; refresh token: never expires until revoked.

## Capabilities

Base URL: `https://api.raindrop.io/rest/v1`. All responses are `{result: bool, ...}` plus the specific payload. The adapter should unwrap `result: false` into `BAD_REQUEST` (with the `errorMessage` field surfaced).

### `raindrop.get_user`
- **Description:** Identity of the signed-in Raindrop user.
- **HTTP:** `GET /user`
- **Parameter schema:** `{"type": "object"}`
- **Returns:** `{ _id, email, fullName, pro, registered, groups: [...] }`

### `raindrop.list_collections`
- **Description:** All collections (top-level + nested). Resolver for `collection_id`.
- **HTTP:** `GET /collections` (root level) and `GET /collections/childrens` (nested)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"include_nested": {"type": "boolean", "default": true}}}
  ```
- **Returns:** `{ items: [{_id, title, count, parent_id, public, view, sort, created, lastUpdate}] }` (the adapter merges root + childrens into one list)

### `raindrop.get_collection`
- **Description:** Fetch one collection's metadata.
- **HTTP:** `GET /collection/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "collection_id": {
        "type": "integer",
        "x-enum-from": "raindrop.list_collections",
        "x-enum-value-path": "$.items[*]._id",
        "x-enum-label-path": "$.items[*].title"
      }
    },
    "required": ["collection_id"]
  }
  ```
- **Returns:** `{ _id, title, count, parent, view, public }`

### `raindrop.create_collection` (destructive)
- **Description:** Create a new collection.
- **HTTP:** `POST /collection`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"title": {"type": "string"}, "parent_id": {"type": "integer"}, "view": {"type": "string", "enum": ["list", "simple", "grid", "masonry"], "default": "list"}, "public": {"type": "boolean", "default": false}, "cover": {"type": "array", "items": {"type": "string", "format": "uri"}}, "sort": {"type": "integer"}}, "required": ["title"]}
  ```
- **Returns:** `{ _id, title, ... }`

### `raindrop.update_collection` (destructive)
- **Description:** Rename, move, or reconfigure a collection.
- **HTTP:** `PUT /collection/{id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "integer", "x-enum-from": "raindrop.list_collections", "x-enum-value-path": "$.items[*]._id", "x-enum-label-path": "$.items[*].title"}, "title": {"type": "string"}, "parent_id": {"type": "integer"}, "view": {"type": "string", "enum": ["list", "simple", "grid", "masonry"]}, "public": {"type": "boolean"}, "expanded": {"type": "boolean"}}, "required": ["collection_id"]}
  ```
- **Returns:** updated collection

### `raindrop.delete_collection`
- **Description:** Delete a collection. Items move to Trash; pass `permanent=true` to skip Trash.
- **HTTP:** `DELETE /collection/{id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "integer", "x-enum-from": "raindrop.list_collections", "x-enum-value-path": "$.items[*]._id", "x-enum-label-path": "$.items[*].title"}, "permanent": {"type": "boolean", "default": false}}, "required": ["collection_id"]}
  ```
- **Returns:** `{ ok: true }`

### `raindrop.list_raindrops`
- **Description:** List bookmarks in a collection (special IDs: `0`=all, `-1`=unsorted, `-99`=trash).
- **HTTP:** `GET /raindrops/{collection_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "collection_id": {
        "type": "integer",
        "default": 0,
        "x-enum-from": "raindrop.list_collections",
        "x-enum-value-path": "$.items[*]._id",
        "x-enum-label-path": "$.items[*].title",
        "x-enum-extra-values": [{"value": 0, "label": "All bookmarks"}, {"value": -1, "label": "Unsorted"}, {"value": -99, "label": "Trash"}]
      },
      "search": {"type": "string", "description": "Raindrop search syntax — supports #tag, type:, created:, domain:, match:exact"},
      "sort": {"type": "string", "enum": ["-created", "created", "-sort", "-last_update", "last_update", "domain", "-domain", "title", "-title"], "default": "-created"},
      "page": {"type": "integer", "minimum": 0, "default": 0},
      "perpage": {"type": "integer", "minimum": 1, "maximum": 50, "default": 25},
      "nested": {"type": "boolean", "description": "Include sub-collections", "default": false}
    },
    "required": ["collection_id"]
  }
  ```
- **Returns:** `{ items: [{_id, title, link, excerpt, note, tags, domain, type, cover, created, lastUpdate, collection: {$id}}], count, collectionId }`

### `raindrop.get_raindrop`
- **Description:** Fetch one bookmark by ID.
- **HTTP:** `GET /raindrop/{id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"raindrop_id": {"type": "integer"}}, "required": ["raindrop_id"]}
  ```
- **Returns:** `{ _id, title, link, excerpt, note, tags, type, media, cache: {status, size, created}, ... }`

### `raindrop.create_raindrop` (destructive)
- **Description:** Save a new bookmark.
- **HTTP:** `POST /raindrop`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "link": {"type": "string", "format": "uri"},
      "collection_id": {"type": "integer", "x-enum-from": "raindrop.list_collections", "x-enum-value-path": "$.items[*]._id", "x-enum-label-path": "$.items[*].title", "x-enum-extra-values": [{"value": -1, "label": "Unsorted"}]},
      "title": {"type": "string"},
      "excerpt": {"type": "string", "description": "Short summary; auto-extracted if omitted"},
      "note": {"type": "string", "description": "Personal note"},
      "tags": {"type": "array", "items": {"type": "string"}},
      "important": {"type": "boolean", "default": false},
      "cover": {"type": "string", "format": "uri"},
      "type": {"type": "string", "enum": ["link", "article", "image", "video", "document", "audio"]},
      "pleaseParse": {"type": "boolean", "default": true, "description": "Ask Raindrop to fetch title/excerpt/cover from the URL"}
    },
    "required": ["link"]
  }
  ```
- **Returns:** `{ _id, title, link, ... }`

### `raindrop.create_raindrops_bulk` (destructive)
- **Description:** Create up to 100 bookmarks in one call.
- **HTTP:** `POST /raindrops`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"items": {"type": "array", "minItems": 1, "maxItems": 100, "items": {"type": "object", "properties": {"link": {"type": "string", "format": "uri"}, "title": {"type": "string"}, "excerpt": {"type": "string"}, "note": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}, "collection": {"type": "object", "properties": {"$id": {"type": "integer"}}}, "important": {"type": "boolean"}}, "required": ["link"]}}}, "required": ["items"]}
  ```
- **Returns:** `{ items: [...] }`

### `raindrop.update_raindrop` (destructive)
- **Description:** Edit title, tags, collection, note, or excerpt.
- **HTTP:** `PUT /raindrop/{id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"raindrop_id": {"type": "integer"}, "title": {"type": "string"}, "link": {"type": "string", "format": "uri"}, "excerpt": {"type": "string"}, "note": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}, "collection_id": {"type": "integer"}, "important": {"type": "boolean"}, "cover": {"type": "string", "format": "uri"}}, "required": ["raindrop_id"]}
  ```
- **Returns:** updated bookmark

### `raindrop.update_raindrops_bulk` (destructive)
- **Description:** Update many bookmarks at once via a search filter.
- **HTTP:** `PUT /raindrops/{collection_id}`. Raindrop does not accept `0` here; the adapter rejects it with `BAD_REQUEST`. Use `-1`, `-99` or a real collection ID.
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "integer", "x-enum-extra-values": [{"value": -1, "label": "Unsorted"}, {"value": -99, "label": "Trash"}]}, "ids": {"type": "array", "items": {"type": "integer"}, "description": "Filter — only update these IDs"}, "search": {"type": "string", "description": "Or filter by search"}, "important": {"type": "boolean"}, "tags": {"type": "array", "items": {"type": "string"}}, "media": {"type": "array"}, "cover": {"type": "string"}, "collection": {"type": "object", "properties": {"$id": {"type": "integer"}}}, "nested": {"type": "boolean"}}, "required": ["collection_id"]}
  ```
- **Returns:** `{ modified: <count> }`

### `raindrop.delete_raindrop`
- **Description:** Delete a bookmark (move to Trash, or permanent if already there).
- **HTTP:** `DELETE /raindrop/{id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"raindrop_id": {"type": "integer"}}, "required": ["raindrop_id"]}
  ```
- **Returns:** `{ ok: true }`

### `raindrop.search`
- **Description:** Search bookmarks across all collections.
- **HTTP:** `GET /raindrops/0?search={q}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"query": {"type": "string"}, "tag": {"type": "string"}, "domain": {"type": "string"}, "type": {"type": "string", "enum": ["link", "article", "image", "video", "document", "audio"]}, "important": {"type": "boolean"}, "sort": {"type": "string", "enum": ["-created", "created", "-last_update", "last_update", "domain", "title", "score"]}, "page": {"type": "integer", "default": 0}, "perpage": {"type": "integer", "default": 25, "maximum": 50}}}
  ```
- **Returns:** same as `list_raindrops`

### `raindrop.list_tags`
- **Description:** All tags in the user's library (or in one collection). Resolver for tag-typed params.
- **HTTP:** `GET /tags` (or `/tags/{collection_id}`)
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"collection_id": {"type": "integer", "description": "Scope to one collection"}}}
  ```
- **Returns:** `{ items: [{_id: <tag-name>, count}] }`

### `raindrop.rename_tag` (destructive)
- **Description:** Rename a tag everywhere it's used.
- **HTTP:** `PUT /tags`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"old": {"type": "string"}, "new": {"type": "string"}}, "required": ["old", "new"]}
  ```
- **Returns:** `{ ok: true }`

### `raindrop.delete_tag`
- **Description:** Remove a tag from all bookmarks.
- **HTTP:** `DELETE /tags`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"tags": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, "required": ["tags"]}
  ```
- **Returns:** `{ ok: true }`

### `raindrop.list_highlights`
- **Description:** Pro-tier: text highlights on saved articles.
- **HTTP:** `GET /highlights`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"page": {"type": "integer", "default": 0}, "perpage": {"type": "integer", "default": 50, "maximum": 50}}}
  ```
- **Returns:** `{ items: [{_id, text, note, color, raindropRef, title, link, created, tags}] }`

### `raindrop.get_public_user`
- **Description:** Public profile of a Raindrop user by username.
- **HTTP:** `GET /user/{name}`
- **Parameters:** `name` (required)
- **Returns:** `{ user: {_id, email_MD5, fullName, pro, registered} }`

### `raindrop.update_user` (destructive)
- **Description:** Update account name, email, app settings, or sidebar groups.
- **HTTP:** `PUT /user`
- **Parameters:** `full_name`, `email`, `config`, `groups`
- **Returns:** `{ user } with apiKey/token/password fields dropped`

### `raindrop.get_user_stats`
- **Description:** Bookmark counts per system collection plus broken and duplicate totals.
- **HTTP:** `GET /user/stats`
- **Parameters:** none
- **Returns:** `{ items: [{_id, count}], meta: {pro, duplicates, broken, ...} }`

### `raindrop.disconnect_social_account` (destructive)
- **Description:** Unlink a social sign-in or cloud storage account from Raindrop.
- **HTTP:** `GET /user/connect/{provider}/revoke`
- **Parameters:** `provider` (required)
- **Returns:** `{ ok: true, provider }`

### `raindrop.delete_collections_bulk` (destructive)
- **Description:** Delete several collections at once. Their bookmarks move to Trash.
- **HTTP:** `DELETE /collections`
- **Parameters:** `ids` (required)
- **Returns:** `{ ok: true, ids }`

### `raindrop.sort_collections` (destructive)
- **Description:** Reorder all root collections by title or bookmark count.
- **HTTP:** `PUT /collections`
- **Parameters:** `sort` (required)
- **Returns:** `{ ok: true, sort }`

### `raindrop.expand_collections` (destructive)
- **Description:** Expand or collapse every collection in the sidebar.
- **HTTP:** `PUT /collections`
- **Parameters:** `expanded` (required)
- **Returns:** `{ ok: true, expanded }`

### `raindrop.merge_collections` (destructive)
- **Description:** Move all bookmarks from several collections into one and remove the sources.
- **HTTP:** `PUT /collections/merge`
- **Parameters:** `to` (required), `ids` (required)
- **Returns:** `{ ok: true, to, ids }`

### `raindrop.delete_empty_collections` (destructive)
- **Description:** Remove every collection that has no bookmarks.
- **HTTP:** `PUT /collections/clean`
- **Parameters:** none
- **Returns:** `{ ok: true, count }`

### `raindrop.empty_trash` (destructive)
- **Description:** Permanently delete every bookmark in Trash. Cannot be undone.
- **HTTP:** `DELETE /collection/-99`
- **Parameters:** none
- **Returns:** `{ ok: true }`

### `raindrop.search_collection_covers`
- **Description:** Search Raindrop's icon library for collection cover images.
- **HTTP:** `GET /collections/covers/{text}`
- **Parameters:** `text` (required)
- **Returns:** `{ items: [{title, icons: [{png, svg}]}] }`

### `raindrop.list_featured_covers`
- **Description:** Featured icon sets usable as collection covers.
- **HTTP:** `GET /collections/covers`
- **Parameters:** none
- **Returns:** `{ items: [{title, icons: [{png}]}] }`

### `raindrop.share_collection` (destructive)
- **Description:** Invite people by email to collaborate on a collection.
- **HTTP:** `POST /collection/{id}/sharing`
- **Parameters:** `collection_id` (required), `role` (required), `emails` (required)
- **Returns:** `{ emails }`

### `raindrop.list_collaborators`
- **Description:** People who have access to a shared collection, with their roles.
- **HTTP:** `GET /collection/{id}/sharing`
- **Parameters:** `collection_id` (required)
- **Returns:** `{ items: [{_id, email, email_MD5, fullName, registered, role}] }`

### `raindrop.unshare_collection` (destructive)
- **Description:** As owner, remove all collaborators. As collaborator, leave the collection.
- **HTTP:** `DELETE /collection/{id}/sharing`
- **Parameters:** `collection_id` (required)
- **Returns:** `{ ok: true, collection_id }`

### `raindrop.update_collaborator` (destructive)
- **Description:** Change a collaborator's access level on a shared collection.
- **HTTP:** `PUT /collection/{id}/sharing/{userId}`
- **Parameters:** `collection_id` (required), `user_id` (required), `role` (required)
- **Returns:** `{ ok: true, user_id, role }`

### `raindrop.remove_collaborator` (destructive)
- **Description:** Remove one collaborator from a shared collection.
- **HTTP:** `DELETE /collection/{id}/sharing/{userId}`
- **Parameters:** `collection_id` (required), `user_id` (required)
- **Returns:** `{ ok: true, user_id }`

### `raindrop.accept_collection_invite` (destructive)
- **Description:** Join a shared collection using the token from an invitation email.
- **HTTP:** `POST /collection/{id}/join`
- **Parameters:** `collection_id` (required), `token` (required)
- **Returns:** `{ ok: true, role }`

### `raindrop.delete_raindrops_bulk` (destructive)
- **Description:** Delete bookmarks in a collection by ID list or search. Permanent when run on Trash.
- **HTTP:** `DELETE /raindrops/{collectionId}`
- **Parameters:** `collection_id` (required; `-1`, `-99` or a real ID, `0` is rejected because Raindrop does not support it), `ids`, `search`, `nested`
- **Returns:** `{ modified }`

### `raindrop.suggest_for_link`
- **Description:** Suggested collections and tags for a URL before saving it.
- **HTTP:** `POST /raindrop/suggest`
- **Parameters:** `link` (required)
- **Returns:** `{ collections: [{$id}], tags }`

### `raindrop.suggest_for_raindrop`
- **Description:** Suggested collections and tags for an existing bookmark.
- **HTTP:** `GET /raindrop/{id}/suggest`
- **Parameters:** `raindrop_id` (required)
- **Returns:** `{ collections: [{$id}], tags }`

### `raindrop.get_raindrop_cache`
- **Description:** Pro-tier: URL of the permanent copy Raindrop stored for a bookmark.
- **HTTP:** `GET /raindrop/{id}/cache (307, not followed)`
- **Parameters:** `raindrop_id` (required)
- **Returns:** `{ raindrop_id, url }`

### `raindrop.export_raindrops`
- **Description:** Export bookmarks in a collection as CSV or HTML text.
- **HTTP:** `GET /raindrops/{collectionId}/export.{csv|html}`
- **Parameters:** `collection_id`, `format` (required), `search`, `sort` (`-created`, `created`, `-sort`, `title`, `-title`, `domain`, `-domain`)
- **Returns:** `{ format, content }`

### `raindrop.merge_tags` (destructive)
- **Description:** Merge several tags into one name across bookmarks.
- **HTTP:** `PUT /tags[/{collectionId}]`
- **Parameters:** `tags` (required), `replace` (required), `collection_id`
- **Returns:** `{ ok: true }`

### `raindrop.get_filters`
- **Description:** Tag, type, favorite, untagged, broken, and duplicate counts for a collection.
- **HTTP:** `GET /filters/{collectionId}`
- **Parameters:** `collection_id`, `tags_sort`, `search`
- **Returns:** `{ broken, duplicates, important, notag, tags, types }`

### `raindrop.list_raindrop_highlights`
- **Description:** Highlights saved on one bookmark.
- **HTTP:** `GET /raindrop/{id}`
- **Parameters:** `raindrop_id` (required)
- **Returns:** `{ raindrop_id, items: [{_id, text, note, color, created, lastUpdate}] }`

### `raindrop.add_highlight` (destructive)
- **Description:** Add a text highlight to a bookmark.
- **HTTP:** `PUT /raindrop/{id} with highlights: [{text, note, color}]`
- **Parameters:** `raindrop_id` (required), `text` (required), `note`, `color`
- **Returns:** `{ raindrop_id, highlights }`

### `raindrop.update_highlight` (destructive)
- **Description:** Change the note or color of an existing highlight.
- **HTTP:** `PUT /raindrop/{id} with highlights: [{_id, note, color}]`
- **Parameters:** `raindrop_id` (required), `highlight_id` (required), `note`, `color`
- **Returns:** `{ raindrop_id, highlights }`

### `raindrop.delete_highlight` (destructive)
- **Description:** Remove a highlight from a bookmark.
- **HTTP:** `PUT /raindrop/{id} with highlights: [{_id, text: ""}]`
- **Parameters:** `raindrop_id` (required), `highlight_id` (required)
- **Returns:** `{ raindrop_id, highlights }`

### `raindrop.parse_url`
- **Description:** Title, excerpt, type, and media Raindrop detects for a URL.
- **HTTP:** `GET /import/url/parse?url=`
- **Parameters:** `url` (required)
- **Returns:** `{ item: {title, excerpt, type, media, meta} }`

### `raindrop.check_urls_exist`
- **Description:** Find which URLs are already saved, returning matching bookmark IDs.
- **HTTP:** `POST /import/url/exists`
- **Parameters:** `urls` (required)
- **Returns:** `{ ids }`

### `raindrop.list_backups`
- **Description:** Backups Raindrop has generated for this account.
- **HTTP:** `GET /backups`
- **Parameters:** none
- **Returns:** `{ items: [{_id, created}] }`

### `raindrop.create_backup` (destructive)
- **Description:** Start a new backup. Raindrop emails the user when it is ready.
- **HTTP:** `GET /backup`
- **Parameters:** none
- **Returns:** `{ ok: true, message } (provider replies in plain text)`

### `raindrop.download_backup`
- **Description:** Download a backup as CSV or HTML text.
- **HTTP:** `GET /backup/{id}.{csv|html}`
- **Parameters:** `backup_id` (required), `format` (required)
- **Returns:** `{ backup_id, format, content }`

### Optional parameters on existing capabilities

- `raindrop.create_raindrop`, `raindrop.update_raindrop`: `order`, `created`, `reminder_date` (sent as `reminder: {date}`; the API reference says `reminder.data`, but Raindrop's own web app sends `reminder.date`).
- `raindrop.update_collection`: `sort`, `cover`.
- `raindrop.rename_tag`, `raindrop.delete_tag`: `collection_id` (uses `/tags/{collectionId}`).
- `raindrop.list_highlights`: `collection_id` (uses `/highlights/{collectionId}`).

### Not covered

| Endpoint | Reason |
|---|---|
| `PUT /collection/{id}/cover`, `PUT /raindrop/file`, `PUT /raindrop/{id}/cover`, `POST /import/file` | Multipart file uploads; the JSON capability contract carries no files |
| `GET /raindrops/{collectionId}/export.zip` | Binary archive |
| `PUT /user` with `newpassword` / `oldpassword` | Password change is account credential handling |
| `GET /user/connect/{provider}` | Interactive browser redirect sign-in flow |

## Scope options (OAuth only)

Raindrop has no scope dimension — the token is all-or-nothing. Declare a single virtual scope for the proto `ScopeOption`:

| Scope | Label | Enables |
|---|---|---|
| `raindrop:full` | Full access (Raindrop does not offer scopes) | all `raindrop.*` capabilities |

Policy gating is per-capability at allowlist time.

## Verify method

**Probe:** `raindrop.get_user` (`GET https://api.raindrop.io/rest/v1/user`). `verify()` runs this one capability; no other capability is tried.

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify.

**Status mapping:**
- 200 with `{result: true, user: …}` → `verified=true`.
- 200 with `{result: false}` → `BAD_REQUEST` (rare on verify; the adapter checks the envelope on every response).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Response envelope.** Every response is `{result: bool, ...}`. The adapter should check `result === false` and translate to `BAD_REQUEST` with `errorMessage` as the message.
- **Special collection IDs:**
  - `0` = All bookmarks (search across everything). Not accepted by bulk update or bulk delete.
  - `-1` = Unsorted (the inbox)
  - `-99` = Trash
- **Rate limit:** 120 requests / minute per token. `X-RateLimit-Remaining` and `Retry-After` headers.
- **Refresh tokens** are issued and *do* rotate on each refresh. Persist the new value.
- **`pleaseParse`** triggers Raindrop's URL-fetching pipeline for title/excerpt/cover/cache. If the caller has already pre-extracted these, set false to save a few seconds.
- **Caching:** Raindrop stores a permanent cached HTML copy of each article. `cache.status` shows whether the cache is ready (`ready`, `retry`, `failed`, `invalid-origin`, `invalid-timeout`, `invalid-size`). Surface this — agents that want article text rely on it.
- **Search syntax** is documented (https://help.raindrop.io/using-search) — supports `#tag`, `domain:`, `type:`, `created:>2024-01-01`, `match:exact`, etc. The `search` parameter is a free-form string; agents should learn the syntax.
- **Bulk update by filter** is uniquely powerful: re-tag everything matching a search in one call.
- **No webhooks.** Polling only.

