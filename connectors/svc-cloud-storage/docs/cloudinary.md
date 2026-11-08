# Cloudinary Connector Spec

**Provider ID:** `cloudinary`
**Category:** `CategoryStorage`
**Auth flow:** `FlowAPIKey` (3 fields: cloud_name + api_key + api_secret)
**Mission-fit (V/E/M):** V=5 E=5 M=4 (Σ=14) — user-owned media library; the agent uploads, transforms, searches, and serves images/video
**Status:** Spec draft — 2026-05-29

## Summary
Upload, transform, organize, and search assets in the operator's Cloudinary account. Distinct from Google Drive (general files) and Dropbox (sync) — Cloudinary's primary value is the transformation URL grammar (resize, crop, format, optimize on-the-fly). The agent can ingest media (URL or base64), tag and folder it, generate transformation URLs, search with Cloudinary's expression syntax, and apply moderation/AI tagging.

## Provider config

```go
"cloudinary": {
    ID:          "cloudinary",
    DisplayName: "Cloudinary",
    Description: "Upload, transform, organize, and search assets in your Cloudinary cloud",
    Category:    CategoryStorage,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "cloud_name",
            Label:       "Cloud name",
            HelpText:    "Found at the top of your Cloudinary dashboard. Becomes the subdomain on res.cloudinary.com/{cloud_name}/...",
            DocURL:      "https://console.cloudinary.com/settings/api-keys",
            FormatRegex: `^[a-z0-9_-]+$`,
        },
        {
            Name:        "api_key",
            Label:       "API key",
            HelpText:    "Numeric, on the same Settings → API Keys page. Public — used in signed-URL hashes.",
            DocURL:      "https://console.cloudinary.com/settings/api-keys",
            FormatRegex: `^[0-9]+$`,
        },
        {
            Name:        "api_secret",
            Label:       "API secret",
            Secret:      true,
            HelpText:    "Treat as a password. Used to sign all API requests (HMAC-SHA1 of sorted params + secret).",
            DocURL:      "https://console.cloudinary.com/settings/api-keys",
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at https://console.cloudinary.com → **Settings → API Keys**.
2. Either use the master key pair, or click **Generate New Key** to create a scoped one (paid plans only). Scoped keys can restrict to specific permissions.
3. Copy `Cloud name`, `API Key`, and `API Secret` into the Clawband connect modal.
4. **Signing model.** Cloudinary's API uses request signing rather than bearer tokens: for each call the adapter sorts the params alphabetically, concatenates them as `k1=v1&k2=v2`, appends the `api_secret`, and computes the SHA-1 hex digest as `signature`. The `api_key`, `timestamp`, and computed `signature` go on every signed request. (Read-only Admin API calls use HTTP Basic with `api_key:api_secret` instead — simpler, but only works for Admin endpoints, not Upload.)
5. **Free-tier limits.** 25 GB storage and 25 credits/month. Heavy use blows past quickly; surface usage via `get_usage`.

## Capabilities

### `cloudinary.upload`
- **Description:** Upload an asset by remote URL or base64 inline; Cloudinary fetches/stores and returns the canonical metadata + delivery URLs.
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/{resource_type}/upload`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "file": {"type": "string", "description": "Public URL, data: URI, or base64 string. Cloudinary fetches if URL; ingests if base64."},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw", "auto"], "default": "auto"},
      "public_id": {"type": "string", "description": "Optional; Cloudinary auto-generates if absent"},
      "folder": {"type": "string", "description": "Path-style folder prefix; created on demand"},
      "tags": {"type": "array", "items": {"type": "string"}, "description": "Comma-joined on the wire"},
      "context": {"type": "object", "description": "Key/value metadata pairs"},
      "overwrite": {"type": "boolean", "default": false},
      "unique_filename": {"type": "boolean", "default": true},
      "use_filename": {"type": "boolean", "default": false},
      "transformation": {"type": "string", "description": "Eager transformation string applied at upload, e.g. 'c_fill,h_500,w_500'"},
      "moderation": {"type": "string", "enum": ["manual", "metascan", "webpurify", "aws_rek", "google_video_moderation", "duplicate"]},
      "categorization": {"type": "string", "description": "AI tagging add-on, e.g. 'google_tagging' or 'aws_rek_tagging'"},
      "auto_tagging": {"type": "number", "minimum": 0, "maximum": 1, "description": "Confidence threshold (0-1) for auto-applying AI-detected tags"}
    },
    "required": ["file"]
  }
  ```
- **Returns:** `{ public_id, version, signature, width, height, format, resource_type, bytes, url, secure_url, tags, context, folder }`

### `cloudinary.get_asset`
- **Description:** Read full metadata for one asset by public_id.
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/resources/{resource_type}/{type}/{public_id}` (`type` defaults to `upload`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "public_id": {"type": "string"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "include_colors": {"type": "boolean", "default": false},
      "include_image_metadata": {"type": "boolean", "default": false},
      "include_faces": {"type": "boolean", "default": false}
    },
    "required": ["public_id"]
  }
  ```
- **Returns:** `{ public_id, format, bytes, width, height, tags, context, secure_url, derived: [...], colors, image_metadata, faces }`

### `cloudinary.list_resources`
- **Description:** List assets, optionally filtered by tag, prefix, or context. Paginates with `next_cursor`.
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/resources/{resource_type}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "type": {"type": "string", "enum": ["upload", "private", "authenticated"], "default": "upload"},
      "prefix": {"type": "string", "description": "Public_id prefix filter, e.g. 'avatars/'"},
      "tags": {"type": "boolean", "default": false, "description": "Include tags in results"},
      "context": {"type": "boolean", "default": false, "description": "Include context metadata"},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 500, "default": 50},
      "next_cursor": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ resources: [{public_id, format, bytes, width, height, secure_url, tags, context}], next_cursor }`

### `cloudinary.search`
- **Description:** Search using Cloudinary's expression syntax (Lucene-like; `tags:hero AND uploaded_at>2026-01-01`).
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/resources/search`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "expression": {"type": "string", "description": "Search expression; empty = match all"},
      "sort_by": {"type": "array", "items": {"type": "object", "additionalProperties": {"type": "string", "enum": ["asc", "desc"]}}, "description": "e.g. [{uploaded_at: 'desc'}]"},
      "max_results": {"type": "integer", "minimum": 1, "maximum": 500, "default": 50},
      "next_cursor": {"type": "string"},
      "with_field": {"type": "array", "items": {"type": "string", "enum": ["context", "tags", "image_metadata", "image_analysis"]}, "description": "Include these expensive fields in results"},
      "aggregate": {"type": "array", "items": {"type": "string", "enum": ["resource_type", "type", "pixels", "duration", "format", "bytes"]}}
    },
    "required": ["expression"]
  }
  ```
- **Returns:** `{ total_count, resources: [...], next_cursor, aggregations }`

### `cloudinary.delete_asset`
- **Description:** Delete one or more assets by public_id.
- **HTTP:** `DELETE https://api.cloudinary.com/v1_1/{cloud_name}/resources/{resource_type}/upload` (with body of public_ids)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "public_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 100},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "invalidate": {"type": "boolean", "default": false, "description": "Invalidate CDN cache (counts against your invalidation quota)"},
      "confirm": {"type": "boolean", "description": "Destructive — must be true"}
    },
    "required": ["public_ids", "confirm"]
  }
  ```
- **Returns:** `{ deleted: {"<public_id>": "deleted"}, partial: false }`

### `cloudinary.delete_by_tag`
- **Description:** Bulk delete all assets with a given tag.
- **HTTP:** `DELETE https://api.cloudinary.com/v1_1/{cloud_name}/resources/{resource_type}/tags/{tag}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "tag": {"type": "string"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "confirm": {"type": "boolean", "description": "Destructive — must be true"}
    },
    "required": ["tag", "confirm"]
  }
  ```
- **Returns:** `{ deleted_counts: {<public_id>: n}, partial: false }`

### `cloudinary.rename`
- **Description:** Rename an asset's public_id (also moves between folders by changing the prefix).
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/{resource_type}/rename`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "from_public_id": {"type": "string"},
      "to_public_id": {"type": "string"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "overwrite": {"type": "boolean", "default": false},
      "invalidate": {"type": "boolean", "default": false}
    },
    "required": ["from_public_id", "to_public_id"]
  }
  ```
- **Returns:** `{ public_id, format, bytes, secure_url }`

### `cloudinary.update_tags`
- **Description:** Add, remove, or replace tags on one or many assets.
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/{resource_type}/tags`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "tag": {"type": "string", "description": "Single tag (use 'tags' for multiple via comma)"},
      "tags": {"type": "array", "items": {"type": "string"}, "description": "Joined comma-separated on the wire"},
      "public_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 1000},
      "command": {"type": "string", "enum": ["add", "remove", "replace", "remove_all", "set_exclusive"], "default": "add"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"}
    },
    "required": ["public_ids", "command"]
  }
  ```
- **Returns:** `{ public_ids: [...] }`

### `cloudinary.update_context`
- **Description:** Add or remove context (key/value metadata) on assets.
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/{resource_type}/context`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "context": {"type": "object", "additionalProperties": {"type": "string"}, "description": "Wire format: 'k1=v1|k2=v2'"},
      "public_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 1000},
      "command": {"type": "string", "enum": ["add", "remove_all"], "default": "add"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"}
    },
    "required": ["public_ids", "command"]
  }
  ```
- **Returns:** `{ public_ids: [...] }`

### `cloudinary.list_folders`
- **Description:** List folders (root or under a parent).
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/folders/{path?}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "path": {"type": "string", "description": "Empty = root; otherwise a folder path like 'avatars/users'"},
      "max_results": {"type": "integer", "maximum": 500, "default": 50},
      "next_cursor": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ folders: [{name, path}], next_cursor, total_count }`

### `cloudinary.create_folder`
- **Description:** Create an empty folder (folders auto-exist when an asset is uploaded into them; this is for declaring empty paths).
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/folders/{path}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "path": {"type": "string", "description": "Folder path to create"}
    },
    "required": ["path"]
  }
  ```
- **Returns:** `{ success: true, path }`

### `cloudinary.transform_url`
- **Description:** Generate a delivery URL for an asset with the requested transformation. No HTTP call — pure URL builder; useful as an agent primitive to hand off to humans/clients without re-uploading.
- **HTTP:** No request — returns `https://res.cloudinary.com/{cloud_name}/{resource_type}/upload/{transformation}/{public_id}.{format}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "public_id": {"type": "string"},
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "transformation": {"type": "string", "description": "Cloudinary transform string, e.g. 'c_fill,w_500,h_500,f_auto,q_auto'"},
      "format": {"type": "string", "description": "Output extension override, e.g. 'webp'"},
      "version": {"type": "integer", "description": "Optional asset version for cache busting"},
      "sign_url": {"type": "boolean", "default": false, "description": "Generate a signed URL for private/authenticated assets"}
    },
    "required": ["public_id"]
  }
  ```
- **Returns:** `{ url, secure_url }`

### `cloudinary.list_tags`
- **Description:** Enumerate tags currently in use on the account.
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/tags/{resource_type}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "prefix": {"type": "string"},
      "max_results": {"type": "integer", "maximum": 500, "default": 100},
      "next_cursor": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ tags: [...], next_cursor }`

### `cloudinary.list_transformations`
- **Description:** List named transformations and derived transformations defined on the account.
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/transformations`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "named": {"type": "boolean", "description": "true for named only, false for unnamed only; omit for all"},
      "max_results": {"type": "integer", "maximum": 500, "default": 100},
      "next_cursor": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ transformations: [{name, allowed_for_strict, used, named, info: [...]}], next_cursor }`

### `cloudinary.generate_archive`
- **Description:** Generate a ZIP of assets selected by public_ids/tags/prefix; useful for bulk export.
- **HTTP:** `POST https://api.cloudinary.com/v1_1/{cloud_name}/{resource_type}/generate_archive`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "resource_type": {"type": "string", "enum": ["image", "video", "raw"], "default": "image"},
      "mode": {"type": "string", "enum": ["create", "download"], "default": "download", "description": "create stores in account; download returns a transient URL"},
      "tags": {"type": "array", "items": {"type": "string"}},
      "public_ids": {"type": "array", "items": {"type": "string"}, "maxItems": 1000},
      "prefixes": {"type": "array", "items": {"type": "string"}},
      "expires_at": {"type": "integer", "format": "unix-seconds", "description": "For mode=download; URL TTL"},
      "target_format": {"type": "string", "enum": ["zip", "tgz"], "default": "zip"}
    }
  }
  ```
- **Returns:** `{ url, secure_url, expires_at, bytes, resource_count } | { public_id, ... } depending on mode`

### `cloudinary.get_usage`
- **Description:** Account-level quota and usage (credits, storage, bandwidth, transformations).
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/usage`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ plan, credits: {usage, limit}, objects: {usage, limit}, bandwidth: {usage, limit}, storage: {usage, limit}, transformations: {usage, limit} }`

### `cloudinary.ping`
- **Description:** Health check; verifies signature is computed correctly.
- **HTTP:** `GET https://api.cloudinary.com/v1_1/{cloud_name}/ping`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ status: "ok" }`

## Extended Admin and Upload API capabilities

All paths are relative to `https://api.cloudinary.com/v1_1/{cloud_name}`. Admin calls use HTTP Basic; Upload API calls are signed like `upload`. Full parameter schemas live in `connector-cloudinary/capabilities.py`.

Shared rules:

- `resource_type` must be `image`, `video`, or `raw`; `type` must be `upload`, `private`, or `authenticated`. Anything else is `BAD_REQUEST` before a request is sent.
- Single path segments (asset_id, tag, preset name, field id, trigger id) are percent-encoded; `public_id` and folder paths keep `/` but reject empty, `.` and `..` segments.
- URLs Cloudinary will call or fetch (`create_trigger.uri`, `update_trigger.new_uri`, upload mapping `template`) must be `https://`.
- Listing capabilities paginate with `max_results` (clamped 1-500) and `next_cursor`, like `list_resources`.

| Area | Capability | HTTP | Destructive | Notes |
|---|---|---|---|---|
| Account | `cloudinary.get_config` | `GET /config` | no |  |
| Resources | `cloudinary.list_resources_by_asset_folder` | `GET /resources/by_asset_folder` | no | Dynamic folder mode only |
| Resources | `cloudinary.list_resources_by_asset_ids` | `GET /resources/by_asset_ids` | no | `asset_ids[]` repeated |
| Resources | `cloudinary.list_resources_by_tag` | `GET /resources/{rt}/tags/{tag}` | no | Tag percent-encoded |
| Resources | `cloudinary.list_resources_by_context` | `GET /resources/{rt}/context` | no | `key`, optional `value` |
| Resources | `cloudinary.list_resources_in_moderation` | `GET /resources/{rt}/moderations/{kind}/{status}` | no | Kind and status enum-checked |
| Resources | `cloudinary.get_asset_by_asset_id` | `GET /resources/{asset_id}` | no | Defensive credential scrub |
| Resources | `cloudinary.visual_search` | `GET /resources/visual_search` | no | Exactly one of image_url, image_asset_id, text |
| Resources | `cloudinary.update_asset` | `POST /resources/{rt}/{type}/{public_id}` | yes | Tags comma-joined, context and metadata pipe-joined |
| Resources | `cloudinary.update_asset_by_asset_id` | `PUT /resources/{asset_id}` | yes | Same body as update_asset |
| Resources | `cloudinary.restore_assets` | `POST /resources/{rt}/{type}/restore` | yes | Needs backups enabled |
| Resources | `cloudinary.restore_assets_by_asset_id` | `POST /resources/restore` | yes | Needs backups enabled |
| Resources | `cloudinary.add_related_assets` | `POST /resources/related_assets/{rt}/{type}/{public_id}` | yes | Up to 10 |
| Resources | `cloudinary.delete_related_assets` | `DELETE /resources/related_assets/{rt}/{type}/{public_id}` | yes | JSON body |
| Resources | `cloudinary.add_related_assets_by_asset_id` | `POST /resources/related_assets/{asset_id}` | yes | Up to 10 |
| Resources | `cloudinary.delete_related_assets_by_asset_id` | `DELETE /resources/related_assets/{asset_id}` | yes | JSON body |
| Resources | `cloudinary.delete_assets_by_asset_id` | `DELETE /resources` | yes | `asset_ids[]` repeated |
| Resources | `cloudinary.delete_by_prefix` | `DELETE /resources/{rt}/{type}?prefix=` | yes | Up to 1000 per call |
| Resources | `cloudinary.delete_derived_resources` | `DELETE /derived_resources` | yes | `derived_resource_ids[]` |
| Resources | `cloudinary.delete_backed_up_versions` | `DELETE /resources/backup/{asset_id}` | yes | `version_ids[]` |
| Folders | `cloudinary.search_folders` | `POST /folders/search` | no | JSON body like search |
| Folders | `cloudinary.rename_folder` | `PUT /folders/{path}` | yes | Dynamic folder mode only |
| Folders | `cloudinary.delete_folder` | `DELETE /folders/{path}` | yes | Folder must be empty |
| Metadata | `cloudinary.list_metadata_fields` | `GET /metadata_fields` | no |  |
| Metadata | `cloudinary.get_metadata_field` | `GET /metadata_fields/{external_id}` | no |  |
| Metadata | `cloudinary.create_metadata_field` | `POST /metadata_fields` | yes | Flat field JSON |
| Metadata | `cloudinary.update_metadata_field` | `PUT /metadata_fields/{external_id}` | yes | Partial update |
| Metadata | `cloudinary.delete_metadata_field` | `DELETE /metadata_fields/{external_id}` | yes |  |
| Metadata | `cloudinary.update_metadata_datasource` | `PUT /metadata_fields/{external_id}/datasource` | yes | Upsert list options |
| Metadata | `cloudinary.delete_metadata_datasource_entries` | `DELETE /metadata_fields/{external_id}/datasource` | yes | Soft delete |
| Metadata | `cloudinary.restore_metadata_datasource_entries` | `POST /metadata_fields/{external_id}/datasource_restore` | yes |  |
| Metadata | `cloudinary.reorder_metadata_datasource` | `POST /metadata_fields/{external_id}/datasource/order` | yes | `order_by=value` |
| Metadata | `cloudinary.search_metadata_datasource` | `POST /metadata_fields/datasource/search` | no |  |
| Metadata | `cloudinary.list_metadata_rules` | `GET /metadata_rules` | no |  |
| Metadata | `cloudinary.create_metadata_rule` | `POST /metadata_rules` | yes |  |
| Metadata | `cloudinary.update_metadata_rule` | `PUT /metadata_rules/{external_id}` | yes |  |
| Metadata | `cloudinary.delete_metadata_rule` | `DELETE /metadata_rules/{external_id}` | yes |  |
| Upload presets | `cloudinary.list_upload_presets` | `GET /upload_presets` | no |  |
| Upload presets | `cloudinary.get_upload_preset` | `GET /upload_presets/{name}` | no |  |
| Upload presets | `cloudinary.create_upload_preset` | `POST /upload_presets` | yes | No `notification_url` |
| Upload presets | `cloudinary.update_upload_preset` | `PUT /upload_presets/{name}` | yes | No `notification_url` |
| Upload presets | `cloudinary.delete_upload_preset` | `DELETE /upload_presets/{name}` | yes |  |
| Upload mappings | `cloudinary.list_upload_mappings` | `GET /upload_mappings` | no |  |
| Upload mappings | `cloudinary.get_upload_mapping` | `GET /upload_mappings?folder=` | no |  |
| Upload mappings | `cloudinary.create_upload_mapping` | `POST /upload_mappings` | yes | `template` must be https |
| Upload mappings | `cloudinary.update_upload_mapping` | `PUT /upload_mappings` | yes | `template` must be https |
| Upload mappings | `cloudinary.delete_upload_mapping` | `DELETE /upload_mappings?folder=` | yes |  |
| Transformations | `cloudinary.list_transformations` | `GET /transformations` | no |  |
| Transformations | `cloudinary.get_transformation` | `GET /transformations?transformation=` | no | Chained strings with `/` allowed |
| Transformations | `cloudinary.create_transformation` | `POST /transformations/{name}` | yes |  |
| Transformations | `cloudinary.update_transformation` | `PUT /transformations` | yes | `transformation` and `unsafe_update` in body |
| Transformations | `cloudinary.delete_transformation` | `DELETE /transformations?transformation=` | yes |  |
| Streaming profiles | `cloudinary.list_streaming_profiles` | `GET /streaming_profiles` | no |  |
| Streaming profiles | `cloudinary.get_streaming_profile` | `GET /streaming_profiles/{name}` | no |  |
| Streaming profiles | `cloudinary.create_streaming_profile` | `POST /streaming_profiles` | yes | `representations` JSON-encoded |
| Streaming profiles | `cloudinary.update_streaming_profile` | `PUT /streaming_profiles/{name}` | yes | Replaces all renditions |
| Streaming profiles | `cloudinary.delete_streaming_profile` | `DELETE /streaming_profiles/{name}` | yes |  |
| Triggers | `cloudinary.list_triggers` | `GET /triggers` | no |  |
| Triggers | `cloudinary.create_trigger` | `POST /triggers` | yes | `uri` must be https |
| Triggers | `cloudinary.update_trigger` | `PUT /triggers/{id}` | yes | `new_uri` must be https |
| Triggers | `cloudinary.delete_trigger` | `DELETE /triggers/{id}` | yes |  |
| Triggers | `cloudinary.test_trigger` | `POST /triggers/{id}/test` | no | Checks the filter against `sample_data`; sends nothing |
| Upload API | `cloudinary.destroy_asset` | `POST /{rt}/destroy` | yes | Signed |
| Upload API | `cloudinary.explicit` | `POST /{rt}/explicit` | yes | Signed; eager joined with `|` |
| Upload API | `cloudinary.explode` | `POST /image/explode` | yes | Signed; transformation must include `pg_all` |
| Upload API | `cloudinary.create_multi` | `POST /image/multi` | yes | Signed; exactly one of tag or urls |
| Upload API | `cloudinary.create_text_image` | `POST /image/text` | yes | Signed |
| Upload API | `cloudinary.update_metadata` | `POST /{rt}/metadata` | yes | Signed; metadata pipe-joined and escaped |
| Resources | `cloudinary.delete_all_resources` | `DELETE /resources/{rt}/{type}?all=true` | yes | Up to 1000 per call; repeat with `next_cursor` while `partial` |
| Last access reports | `cloudinary.create_last_access_report` | `POST /resources_last_access_reports` | yes | Enterprise plan, on request; needs `from_date` or `to_date` |
| Last access reports | `cloudinary.list_last_access_reports` | `GET /resources_last_access_reports` | no | Enterprise plan, on request |
| Last access reports | `cloudinary.get_last_access_report` | `GET /resources_last_access_reports/{report_id}` | no | Status and filters only, no rows |
| Last access reports | `cloudinary.list_last_access_report_resources` | `GET /resources/last_access_report/{report_id}` | no | Report rows with `last_access` |
| Upload API | `cloudinary.destroy_asset_by_asset_id` | `POST /{rt}/destroy` | yes | Signed; `asset_id` instead of `public_id` |
| Upload API | `cloudinary.create_slideshow` | `POST /video/create_slideshow` | yes | Signed; exactly one of `manifest_transformation` or `manifest_json` |
| Download URLs | `cloudinary.private_download_url` | `GET /{rt}/download` (URL only) | no | Signed URL, no request sent; `type` defaults to `private` |
| Download URLs | `cloudinary.download_by_asset_id_url` | `GET /asset/download` (URL only) | no | Signed URL, no request sent |
| Download URLs | `cloudinary.download_backup_url` | `GET /download_backup` (URL only) | no | Signed URL, no request sent; link valid for one hour |
| Download URLs | `cloudinary.download_archive_url` | `GET /{rt}/generate_archive?mode=download` (URL only) | no | Signed URL; arrays sent as `key[]=`, signed comma-joined |
| People | `cloudinary.list_people` | `GET /people` | no | People Search (Assets Enterprise add-on) |
| People | `cloudinary.get_person` | `GET /people/{person_id}` | no |  |
| People | `cloudinary.list_person_assets` | `GET /people/{person_id}/assets` | no | Optional search `expression` |
| People | `cloudinary.update_person` | `PUT /people/{person_id}` | yes | `name`, `status`, `thumbnail_asset_id` |
| Folder roles | `cloudinary.list_folder_roles` | `GET /folder_operations/invite/{folder_external_id}` | no | Roles and Permissions accounts |
| Folder roles | `cloudinary.update_folder_roles` | `POST /folder_operations/invite/{folder_external_id}` | yes | Grants or revokes roles for a user, group, or API key |

`get_asset` also accepts `type` and the detail flags `include_media_metadata`, `include_quality_analysis`, `include_accessibility_analysis`, `include_pages`, `include_phash`, `include_coordinates`, `include_versions`, `include_related`, plus `max_derived`, `related_next_cursor` and `derived_next_cursor`.

## v2 API capabilities

These use the same `api_key:api_secret` HTTP Basic auth against product-specific bases:

- Analyze API (Beta): `https://api.cloudinary.com/v2/analysis/{cloud_name}`
- Image Generation API (early access add-on): `https://api.cloudinary.com/v2/generate/{cloud_name}`
- Live Streaming API (Beta): `https://api.cloudinary.com/v2/video/{cloud_name}`

`notification_url` is not exposed; async requests return a `task_id` to poll. `uri` and reference image URLs must be `https://`. Simulcast output `uri` must be `rtmp://`, `rtmps://` or `srt://`.

| Area | Capability | HTTP | Destructive | Notes |
|---|---|---|---|---|
| Analyze | `cloudinary.analyze_asset` | `POST /analyze/{analysis_type}` | yes | Uses add-on quota; source is `asset_id` or `uri`; type-specific `prompts`, `rejection_questions`, `tag_definitions` |
| Analyze | `cloudinary.get_analysis_task` | `GET /tasks/{task_id}` | no |  |
| Image generation | `cloudinary.generate_image` | `POST /text_to_image` | yes | Creates an asset; uses add-on quota |
| Image generation | `cloudinary.generate_image_from_references` | `POST /image_to_image` | yes | Up to 4 references by `url` or `asset_id` |
| Image generation | `cloudinary.get_generation_task` | `GET /tasks/{task_id}` | no |  |
| Live streaming | `cloudinary.list_live_streams` | `GET /live_streams` | no | Output `stream_key` dropped |
| Live streaming | `cloudinary.get_live_stream` | `GET /live_streams/{id}` | no | Output `stream_key` dropped |
| Live streaming | `cloudinary.create_live_stream` | `POST /live_streams` | yes | Returns ingest `input.uri` and `input.stream_key` |
| Live streaming | `cloudinary.update_live_stream` | `PATCH /live_streams/{id}` | yes |  |
| Live streaming | `cloudinary.delete_live_stream` | `DELETE /live_streams/{id}` | yes |  |
| Live streaming | `cloudinary.activate_live_stream` | `POST /live_streams/{id}/activate` | yes |  |
| Live streaming | `cloudinary.idle_live_stream` | `POST /live_streams/{id}/idle` | yes |  |
| Live streaming | `cloudinary.list_live_stream_outputs` | `GET /live_streams/{id}/outputs` | no | `stream_key` dropped |
| Live streaming | `cloudinary.get_live_stream_output` | `GET /live_streams/{id}/outputs/{output_id}` | no | `stream_key` dropped |
| Live streaming | `cloudinary.create_live_stream_output` | `POST /live_streams/{id}/outputs` | yes | `hls`, `archive` or `simulcast` |
| Live streaming | `cloudinary.update_live_stream_output` | `PATCH /live_streams/{id}/outputs/{output_id}` | yes |  |
| Live streaming | `cloudinary.delete_live_stream_output` | `DELETE /live_streams/{id}/outputs/{output_id}` | yes |  |

### Not covered

- Update access mode: documented as no longer supported.
- Chunked upload: large binary transfer the JSON contract can't carry.
- Sprite generation: no longer in the Upload API reference.
- `create_video` (2023 Beta video generation): not in the current Upload API reference.
- Provisioning (account) API: needs an account-level provisioning key, not a cloud API key.
- `notification_url` on any call: SSRF review pending.

## Scope options (OAuth only)

Not applicable. Cloudinary scopes are at the API-key level (master vs scoped, paid plans only). Document in connect-modal hint.

## Verify method

**Probe:** `cloudinary.ping` (`GET https://api.cloudinary.com/v1_1/{cloud_name}/ping`). Exposed as a tool capability and reused as the verify hook. Cheapest endpoint Cloudinary publishes, returns `{status: "ok"}`.

**Credentials exercised:** the stored `cloud_name` + `api_key` + `api_secret` triple, sent as HTTP Basic (`Authorization: Basic base64(api_key:api_secret)`). Cloud name is path-baked so a wrong value surfaces as a clean 404.

**Status mapping:**
- 200 with `{status: "ok"}` → `verified=true`.
- 401 → `INVALID_TOKEN` (bad signature / wrong api_key+api_secret pair) — mark the integration "needs reconnect".
- 404 → `BAD_REQUEST` with hint "check `cloud_name`" (operator typo at connect time).
- 429 → `RATE_LIMITED` (transient; Cloudinary returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Request signing.** Every API call (except `ping` and unsigned uploads) requires: `api_key`, `timestamp` (current unix seconds), and `signature = sha1_hex(sortedParams + api_secret)` where `sortedParams` is the alphabetically-sorted `k=v&k=v` of all non-file params. The adapter MUST compute this on every call. Read-only Admin API also accepts HTTP Basic auth (`api_key:api_secret`) for convenience; either works.
- **Upload API vs Admin API.** Two separate API surfaces with different signing rules. Upload endpoints (`/{resource_type}/upload`, etc.) take params as multipart/form-data with the signature. Admin endpoints (`/resources`, `/folders`, etc.) take params as query string or JSON. Treat them as distinct in the adapter.
- **Resource type matters.** `image`, `video`, and `raw` are separate namespaces — the same `public_id` can exist in each. The adapter defaults to `image` for most reads and `auto` for uploads (Cloudinary infers).
- **public_id semantics.** A path-like string (`folder/sub/asset`). Slashes are real folders. Renaming an asset across folders is just a rename.
- **Transformation strings.** Documented grammar (`c_fill,w_500,h_500,f_auto,q_auto,g_face`). `transform_url` doesn't validate — bad transforms surface as Cloudinary 400s when the URL is fetched, not at construction time. Document the grammar in the description rather than enumerating.
- **Signed delivery URLs.** For `type=authenticated` or `type=private` assets, the URL itself must include a signature. `transform_url` with `sign_url=true` handles that.
- **CDN invalidation costs.** `invalidate=true` on delete/rename triggers Cloudinary's CDN purge which counts against monthly quota (usually 1000/month). Make agents opt in.
- **Search expression syntax.** Lucene-ish; supports `tags:`, `context.key:`, `uploaded_at:[2026-01-01 TO 2026-06-01]`, `format:jpg`, etc. The full grammar is documented; pass through verbatim.
- **AI tagging add-ons.** `categorization=google_tagging` or `aws_rek_tagging` requires the operator to enable the add-on on their account. The Upload call returns `403 add_on_required` otherwise. Surface that as `ErrBadRequest`.
- **Rate limits.** 500 req/hour per cloud on free tier, ~5000/hour on paid. 429 returns `Retry-After`. Return `ErrRateLimited` retryable.

