# Airtable Connector Spec

**Provider ID:** `airtable`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** U=5 A=5 S=5 (M=15) — user database, uniquely valuable surface
**Status:** Spec draft — 2026-05-29

## Summary
Read and write records across the user's Airtable bases — list bases and tables, inspect schemas, filter/sort records, create/update/delete rows, and use Airtable's per-record formulas. Effectively a user-curated structured-data store the agent can both query and extend.

## Provider config

```go
"airtable": {
    ID:          "airtable",
    DisplayName: "Airtable",
    Description: "Read and write records across your Airtable bases and tables",
    Category:    CategoryProductivity,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "personal_access_token",
            Label:       "Personal access token",
            HelpText:    "Create a PAT at airtable.com/create/tokens with scopes data.records:read, data.records:write, schema.bases:read. Grant access to the bases you want the agent to touch.",
            DocURL:      "https://airtable.com/create/tokens",
            Secret:      true,
            FormatRegex: `^pat[A-Za-z0-9_]{14,}\.[A-Za-z0-9]{64}$`,
        },
    },
},
```

## Auth setup (operator notes)

No platform setup. PATs are user-issued. The user must:

1. Generate a PAT at https://airtable.com/create/tokens.
2. Select the scopes the connector capabilities require: `data.records:read`, `data.records:write`, `schema.bases:read`, and optionally `data.recordComments:read` / `:write` and `webhook:manage`.
3. Grant the token access to specific bases (Airtable PATs are base-scoped at issue time).
4. Paste the `pat...` token into the Connect modal.

OAuth2 also exists (multi-user, multi-base discovery without per-PAT plumbing) — defer to a separate flow once the connector proves out.

## Capabilities

Two API surfaces:

- **Records API:** `https://api.airtable.com/v0/{base_id}/{table_id_or_name}` (5 req/sec per base; data CRUD)
- **Metadata API:** `https://api.airtable.com/v0/meta/...` (bases, schemas, webhooks)

### `airtable.list_bases`
- **Description:** List bases the PAT can access. Resolver feed for `base_id`.
- **HTTP:** `GET https://api.airtable.com/v0/meta/bases`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"offset": {"type": "string"}}}
  ```
- **Returns:** `{ bases: [{id, name, permissionLevel}], offset }`

### `airtable.list_tables`
- **Description:** Tables in a base. Resolver for `table_id`.
- **HTTP:** `GET https://api.airtable.com/v0/meta/bases/{base_id}/tables`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {
        "type": "string",
        "x-enum-from": "airtable.list_bases",
        "x-enum-value-path": "$.bases[*].id",
        "x-enum-label-path": "$.bases[*].name",
        "x-enum-has-more-path": "$.offset"
      },
      "include_fields": {"type": "boolean", "default": true}
    },
    "required": ["base_id"]
  }
  ```
- **Returns:** `{ tables: [{id, name, primaryFieldId, fields: [{id, name, type, options}], views: [{id, name, type}]}] }`

### `airtable.list_records`
- **Description:** List records from a table with filtering, sorting, and view scoping.
- **HTTP:** `GET https://api.airtable.com/v0/{base_id}/{table_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"},
      "table_id": {
        "type": "string",
        "x-enum-from": "airtable.list_tables",
        "x-enum-from-args": {"base_id": "$param:base_id"},
        "x-enum-value-path": "$.tables[*].id",
        "x-enum-label-path": "$.tables[*].name",
        "x-enum-depends-on": ["base_id"]
      },
      "view": {"type": "string", "description": "View name or ID — scopes filters/sorts to that view's settings"},
      "fields": {"type": "array", "items": {"type": "string"}, "description": "Field names or IDs to return"},
      "filter_by_formula": {"type": "string", "description": "Airtable formula, e.g. {Status}='Active'"},
      "sort": {"type": "array", "items": {"type": "object", "properties": {"field": {"type": "string"}, "direction": {"type": "string", "enum": ["asc", "desc"]}}}},
      "max_records": {"type": "integer", "minimum": 1, "maximum": 100000},
      "page_size": {"type": "integer", "minimum": 1, "maximum": 100, "default": 100},
      "offset": {"type": "string"},
      "return_fields_by_field_id": {"type": "boolean", "default": false},
      "cell_format": {"type": "string", "enum": ["json", "string"], "default": "json"},
      "time_zone": {"type": "string"},
      "user_locale": {"type": "string"}
    },
    "required": ["base_id", "table_id"]
  }
  ```
- **Returns:** `{ records: [{id, createdTime, fields: {...}}], offset }`

### `airtable.get_record`
- **Description:** Fetch one record by ID.
- **HTTP:** `GET https://api.airtable.com/v0/{base_id}/{table_id}/{record_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"},
      "table_id": {"type": "string", "x-enum-from": "airtable.list_tables", "x-enum-from-args": {"base_id": "$param:base_id"}, "x-enum-value-path": "$.tables[*].id", "x-enum-label-path": "$.tables[*].name", "x-enum-depends-on": ["base_id"]},
      "record_id": {"type": "string", "description": "rec... ID"},
      "return_fields_by_field_id": {"type": "boolean", "default": false}
    },
    "required": ["base_id", "table_id", "record_id"]
  }
  ```
- **Returns:** `{ id, createdTime, fields }`

### `airtable.create_records`
- **Description:** Create up to 10 records in a single call.
- **HTTP:** `POST https://api.airtable.com/v0/{base_id}/{table_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"},
      "table_id": {"type": "string", "x-enum-from": "airtable.list_tables", "x-enum-from-args": {"base_id": "$param:base_id"}, "x-enum-value-path": "$.tables[*].id", "x-enum-label-path": "$.tables[*].name", "x-enum-depends-on": ["base_id"]},
      "records": {"type": "array", "minItems": 1, "maxItems": 10, "items": {"type": "object", "properties": {"fields": {"type": "object", "additionalProperties": true}}, "required": ["fields"]}},
      "typecast": {"type": "boolean", "default": false, "description": "Allow Airtable to coerce values (e.g. create new select options)"},
      "return_fields_by_field_id": {"type": "boolean", "default": false}
    },
    "required": ["base_id", "table_id", "records"]
  }
  ```
- **Returns:** `{ records: [{id, createdTime, fields}] }`

### `airtable.update_records`
- **Description:** Partial update (PATCH) of up to 10 records.
- **HTTP:** `PATCH https://api.airtable.com/v0/{base_id}/{table_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"},
      "table_id": {"type": "string", "x-enum-from": "airtable.list_tables", "x-enum-from-args": {"base_id": "$param:base_id"}, "x-enum-value-path": "$.tables[*].id", "x-enum-label-path": "$.tables[*].name", "x-enum-depends-on": ["base_id"]},
      "records": {"type": "array", "minItems": 1, "maxItems": 10, "items": {"type": "object", "properties": {"id": {"type": "string"}, "fields": {"type": "object"}}, "required": ["id", "fields"]}},
      "typecast": {"type": "boolean", "default": false},
      "perform_upsert": {"type": "object", "description": "When set, Airtable upserts by matching the listed merge field IDs", "properties": {"fields_to_merge_on": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 3}}}
    },
    "required": ["base_id", "table_id", "records"]
  }
  ```
- **Returns:** `{ records: [...], createdRecords: [string], updatedRecords: [string] }`

### `airtable.replace_records`
- **Description:** Full replace (PUT) of up to 10 records.
- **HTTP:** `PUT https://api.airtable.com/v0/{base_id}/{table_id}`
- **Parameter schema:** same as `update_records` minus `perform_upsert`.
- **Returns:** `{ records: [...] }`

### `airtable.delete_records`
- **Description:** Delete up to 10 records.
- **HTTP:** `DELETE https://api.airtable.com/v0/{base_id}/{table_id}?records[]={id}&records[]={id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "table_id": {"type": "string"}, "record_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 10}}, "required": ["base_id", "table_id", "record_ids"]}
  ```
- **Returns:** `{ records: [{id, deleted: true}] }`

### `airtable.search_records`
- **Description:** Convenience wrapper around `list_records` with a substring search on a chosen field, using `FIND()` in a formula.
- **HTTP:** same as `list_records`; adapter composes the formula.
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string"},
      "table_id": {"type": "string"},
      "field": {"type": "string", "description": "Field name to search"},
      "query": {"type": "string"},
      "case_sensitive": {"type": "boolean", "default": false},
      "max_records": {"type": "integer", "default": 50, "maximum": 100}
    },
    "required": ["base_id", "table_id", "field", "query"]
  }
  ```
- **Returns:** same shape as `list_records`.

### `airtable.create_table`
- **Description:** Create a new table inside a base.
- **HTTP:** `POST https://api.airtable.com/v0/meta/bases/{base_id}/tables`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"},
      "name": {"type": "string"},
      "description": {"type": "string"},
      "fields": {"type": "array", "minItems": 1, "items": {"type": "object", "properties": {"name": {"type": "string"}, "type": {"type": "string", "enum": ["singleLineText", "multilineText", "richText", "email", "url", "number", "percent", "currency", "singleSelect", "multipleSelects", "singleCollaborator", "multipleCollaborators", "date", "dateTime", "checkbox", "rating", "duration", "phoneNumber", "multipleAttachments", "multipleRecordLinks", "barcode"]}, "options": {"type": "object"}}, "required": ["name", "type"]}}
    },
    "required": ["base_id", "name", "fields"]
  }
  ```
- **Returns:** `{ id, name, primaryFieldId, fields }`
- **Field types:** only types Airtable can create. Computed types (formula, rollup, count, multipleLookupValues, createdTime, lastModifiedTime, createdBy, lastModifiedBy, autoNumber, button, aiText) and externalSyncSource are read only. `create_field` and `create_base` use the same list.

### `airtable.create_field`
- **Description:** Add a field to an existing table.
- **HTTP:** `POST https://api.airtable.com/v0/meta/bases/{base_id}/tables/{table_id}/fields`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "table_id": {"type": "string"}, "name": {"type": "string"}, "type": {"type": "string"}, "options": {"type": "object"}, "description": {"type": "string"}}, "required": ["base_id", "table_id", "name", "type"]}
  ```
- **Returns:** `{ id, name, type, options }`

### `airtable.update_field`
- **Description:** Rename or describe a field (Airtable disallows type changes via API except for select options).
- **HTTP:** `PATCH https://api.airtable.com/v0/meta/bases/{base_id}/tables/{table_id}/fields/{field_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "table_id": {"type": "string"}, "field_id": {"type": "string"}, "name": {"type": "string"}, "description": {"type": "string"}, "options": {"type": "object"}}, "required": ["base_id", "table_id", "field_id"]}
  ```
- **Returns:** `{ id, name, type, options }`

### `airtable.list_record_comments`
- **Description:** Read comments on a record.
- **HTTP:** `GET https://api.airtable.com/v0/{base_id}/{table_id}/{record_id}/comments`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "table_id": {"type": "string"}, "record_id": {"type": "string"}, "page_size": {"type": "integer", "default": 100, "maximum": 100}, "offset": {"type": "string"}}, "required": ["base_id", "table_id", "record_id"]}
  ```
- **Returns:** `{ comments: [{id, text, createdTime, author: {id, email, name}}], offset }`

### `airtable.create_record_comment`
- **Description:** Add a comment to a record.
- **HTTP:** `POST https://api.airtable.com/v0/{base_id}/{table_id}/{record_id}/comments`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "table_id": {"type": "string"}, "record_id": {"type": "string"}, "text": {"type": "string", "description": "Use @[usr...] to mention a user"}}, "required": ["base_id", "table_id", "record_id", "text"]}
  ```
- **Returns:** `{ id, text, createdTime, author }`

### `airtable.list_webhooks`
- **Description:** List webhooks registered for a base.
- **HTTP:** `GET https://api.airtable.com/v0/bases/{base_id}/webhooks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string", "x-enum-from": "airtable.list_bases", "x-enum-value-path": "$.bases[*].id", "x-enum-label-path": "$.bases[*].name"}}, "required": ["base_id"]}
  ```
- **Returns:** `{ webhooks: [{id, notificationUrl, expirationTime, specification, isHookEnabled, lastNotificationResult}] }`

### `airtable.create_webhook`
- **Description:** Subscribe to record/field/table changes in a base.
- **HTTP:** `POST https://api.airtable.com/v0/bases/{base_id}/webhooks`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "notification_url": {"type": "string", "format": "uri"}, "specification": {"type": "object", "description": "Airtable webhook spec — filters, fromSources, etc."}}, "required": ["base_id", "notification_url", "specification"]}
  ```
- **Returns:** `{ id, macSecretBase64, expirationTime }`

### `airtable.delete_webhook`
- **Description:** Remove a webhook subscription.
- **HTTP:** `DELETE https://api.airtable.com/v0/bases/{base_id}/webhooks/{webhook_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {"base_id": {"type": "string"}, "webhook_id": {"type": "string", "x-enum-from": "airtable.list_webhooks"}}, "required": ["base_id", "webhook_id"]}
  ```
- **Returns:** `{ ok: true }`

### `airtable.refresh_webhook`
- **Description:** Extend a webhook's 7-day expiration window.
- **HTTP:** `POST https://api.airtable.com/v0/bases/{base_id}/webhooks/{webhook_id}/refresh`
- **Returns:** `{ webhook_id, expiration_time }`

### Additional capabilities

All paths are relative to `https://api.airtable.com/v0`. Path values are percent-encoded by the adapter. Destructive is reserved for calls that delete data or overwrite it in full (PUT, sync); PATCH updates and creates are not flagged. `get_base`, `get_interface` and `get_workspace` do not accept `include=inviteLinks`: an invite link ID is enough to join the base or workspace.

| Capability | HTTP | PAT scope | Destructive | Returns |
|---|---|---|---|---|
| `airtable.update_record` | `PATCH /{base_id}/{table_id}/{record_id}` | `data.records:write` | no | `{ id, createdTime, fields }` |
| `airtable.replace_record` | `PUT /{base_id}/{table_id}/{record_id}` | `data.records:write` | yes | `{ id, createdTime, fields }` |
| `airtable.delete_record` | `DELETE /{base_id}/{table_id}/{record_id}` | `data.records:write` | yes | `{ id, deleted }` |
| `airtable.sync_csv` | `POST /{base_id}/{table_id}/sync/{api_endpoint_sync_id}` (`text/csv`, 2 MB max) | `data.records:write` + `schema.bases:write` | yes | `{ ok, response }` |
| `airtable.update_record_comment` | `PATCH /{base_id}/{table_id}/{record_id}/comments/{comment_id}` | `data.recordComments:write` | no | comment object |
| `airtable.delete_record_comment` | `DELETE /{base_id}/{table_id}/{record_id}/comments/{comment_id}` | `data.recordComments:write` | yes | `{ id, deleted }` |
| `airtable.get_current_user` | `GET /meta/whoami` | none (`user.email:read` adds `email`) | no | `{ id, email?, scopes? }` |
| `airtable.create_base` | `POST /meta/bases` | `schema.bases:write` | no | `{ id, tables }` |
| `airtable.get_base` | `GET /meta/bases/{base_id}?include[]=...` | `schema.bases:read` + `workspacesAndBases:read` | no | `{ id, name, workspaceId, permissionLevel, ... }` |
| `airtable.update_table` | `PATCH /meta/bases/{base_id}/tables/{table_id}` | `schema.bases:write` | no | table object |
| `airtable.list_views` | `GET /meta/bases/{base_id}/views` | `workspacesAndBases:read` | no | `{ views }` |
| `airtable.get_view` | `GET /meta/bases/{base_id}/views/{view_id}` | `workspacesAndBases:read` | no | view object |
| `airtable.get_interface` | `GET /meta/bases/{base_id}/interfaces/{page_bundle_id}` | `workspacesAndBases:read` | no | interface object |
| `airtable.list_block_installations` | `GET /meta/bases/{base_id}/blockInstallations` | `workspacesAndBases:read` | no | `{ block_installations }` |
| `airtable.get_workspace` | `GET /meta/workspaces/{workspace_id}` | `workspacesAndBases:read` | no | workspace object |
| `airtable.list_webhook_payloads` | `GET /bases/{base_id}/webhooks/{webhook_id}/payloads` | scopes matching the webhook's data types | no | `{ payloads, cursor, mightHaveMore }` |
| `airtable.enable_webhook_notifications` | `POST /bases/{base_id}/webhooks/{webhook_id}/enableNotifications` | `webhook:manage` | no | `{ webhook_id, enabled }` |

Additive optional params on existing capabilities:

- `list_records`: `record_metadata` (`["commentCount"]`), `include_date_dependency_metadata`. When the encoded query passes 15,000 characters the adapter sends the same parameters to `POST /{base_id}/{table_id}/listRecords`.
- `get_record`: `cell_format`, `time_zone`, `user_locale`, `include_date_dependency_metadata`.
- `list_tables`: `include_visible_field_ids`.
- `update_records`, `replace_records`: `return_fields_by_field_id`.
- `create_record_comment`: `parent_comment_id` for threaded replies.

### Not covered

| Endpoint group | Reason |
|---|---|
| Upload attachment (`content.airtable.com/.../uploadAttachment`) | Base64 binary upload on a separate host. Attach files by URL through record fields instead. |
| Delete view; base, interface and workspace collaborator and invite management; block installation management; workspace restrictions | Needs `workspacesAndBases:write`, an Enterprise-only scope. |
| Shares, user groups | Enterprise-only scopes. |
| SCIM, audit logs, change events, eDiscovery, enterprise users and account, delete base, create/move/delete workspace, move base, HyperDB | Enterprise admin scopes. |
| OAuth endpoints | Different auth flow; this connector uses a PAT. |

## Scope options (OAuth only)

N/A — `FlowAPIKey`. PAT scopes are set when the user creates the token.

PAT scope reference for the user-facing setup helper text:

| PAT scope | Required for |
|---|---|
| `data.records:read` | list/get/search records |
| `data.records:write` | create/update/replace/delete records, single-record variants, sync_csv |
| `schema.bases:read` | list_bases, list_tables, get_base |
| `schema.bases:write` | create_base, create_table, update_table, create_field, update_field, sync_csv |
| `data.recordComments:read` | list_record_comments |
| `data.recordComments:write` | create/update/delete record comments |
| `webhook:manage` | list/create/delete/refresh webhooks, enable_webhook_notifications |
| `workspacesAndBases:read` | get_base, list_views, get_view, get_interface, list_block_installations, get_workspace |
| `user.email:read` | email in get_current_user |

## Verify method

**Probe:** `airtable.get_current_user` (`GET https://api.airtable.com/v0/meta/whoami`). The adapter's `verify()` runs this one capability once with no params. Any error is the verify result; nothing else is tried.

**Credentials exercised:** the stored Personal Access Token.

**Status mapping:**
- 200 → `verified=true` (capture the scope set for diagnostics).
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; retry on next sweep).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Rate limit: 5 requests/second per base.** Adapter MUST serialize record operations per `base_id`; 429 returns a 30-second cooldown that affects the *entire* PAT for that base.
- **Batch size 10.** All create/update/delete endpoints cap at 10 records. For larger batches the adapter should auto-chunk and aggregate but expose `max_per_call` as informational.
- **`filter_by_formula` is Airtable's formula language**, not SQL. The agent must use Airtable syntax (`{Field Name}='value'`, `AND(...)`, `OR(...)`, `FIND()`, etc.). Surface this in capability help text.
- **Field names with quotes/colons.** Wrap in `{}` always; let the agent quote field names.
- **Typecast.** Without `typecast: true`, sending a string to a select field whose option doesn't exist returns a 422. With `typecast: true`, Airtable auto-creates the option. Default false for safety.
- **Upsert is opt-in.** Use `perform_upsert.fields_to_merge_on` (≤3 fields) to dedupe on natural keys; otherwise PATCH creates duplicates if `id` is missing.
- **`return_fields_by_field_id: true`** uses opaque field IDs in payloads instead of (renameable) field names. Pass through; some agents will want it.
- **Pagination via `offset`** (opaque token). Stop when missing from the response.
- **Attachments.** Field type `multipleAttachments` accepts a list of `{url, filename}` on write; Airtable downloads the URL. No multipart upload endpoint.
- **Webhook signatures.** `X-Airtable-Content-MAC` header is HMAC-SHA256 of body using the `macSecretBase64` returned at creation time.
- **Per-call costs.** Metadata API (schemas, tables, webhooks) is rate-limited separately at 5 req/sec but is cached for ~5 min server-side.

## Roadmap

- **OAuth2 flow.** Multi-user grants and base discovery without manual PAT scoping. Follow-up after the PAT flow ships.
