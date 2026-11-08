# Backblaze B2 Connector Spec

**Provider ID:** `backblaze_b2`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** U=5 / A=5 / S=4 / M=14 (Dev infra, Tier 1)
**Status:** Spec draft — 2026-05-29

## Summary

Backblaze B2 has two compatible APIs: the **native B2 JSON API** (`b2_*` endpoints) and an **S3-compatible API** (same wire format as AWS S3). This connector targets the native API because (a) buckets, application keys, and lifecycle rules surface fields the S3 API hides, and (b) the agent uses the AWS connector for raw S3 ops. Auth is a two-step handshake: POST to `b2_authorize_account` with HTTP Basic (keyID:applicationKey) to get a short-lived `authorizationToken` + per-account `apiUrl`/`downloadUrl`. The adapter caches the session.

## Provider config

```go
"backblaze_b2": {
    ID:          "backblaze_b2",
    DisplayName: "Backblaze B2",
    Description: "Manage Backblaze B2 buckets, files, application keys, and lifecycle rules via the native API",
    Category:    CategoryDevTools,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "key_id", Label: "keyID", HelpText: "Application Key ID from App Keys panel. The master key works but a scoped key is preferred — restrict to a single bucket if possible.", DocURL: "https://secure.backblaze.com/app_keys.htm", FormatRegex: `^[A-Za-z0-9]{12,32}$`},
        {Name: "application_key", Label: "applicationKey", HelpText: "Secret part. Shown ONCE at key creation.", DocURL: "https://secure.backblaze.com/app_keys.htm", Secret: true, FormatRegex: `^K[0-9]{3}[A-Za-z0-9+/=]{20,}$`},
    },
},
```

## Auth setup (operator notes)

- Backblaze portal → **App Keys** → "Add a New Application Key."
- Optionally pin to a single bucket and/or set read-only / list-only restrictions there.
- The pair `(keyID, applicationKey)` is fed by the adapter to `b2_authorize_account` which returns a session token (24h TTL) plus `apiUrl`, `downloadUrl`, `s3ApiUrl`, `recommendedPartSize`, and `absoluteMinimumPartSize`. Adapter refreshes on 401.

## Capabilities

All requests target the `apiUrl` returned by `b2_authorize_account` (typically `https://api{cluster}.backblazeb2.com/b2api/v3/...`). Downloads use `downloadUrl`.

### `backblaze_b2.list_buckets`
- **Description:** List buckets in the account (or those the key can see).
- **HTTP:** `POST /b2_list_buckets`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "bucket_id": {"type": "string", "description": "Filter to a single bucket"},
      "bucket_name": {"type": "string"},
      "bucket_types": {"type": "array", "items": {"type": "string", "enum": ["allPublic", "allPrivate", "snapshot", "restricted", "shared", "all"]}}
    }
  }
  ```
- **Notes:** Without `bucket_types`, B2 returns only `allPublic`, `allPrivate` and `snapshot` buckets. `["all"]` returns every type and cannot be combined with other values.
- **Returns:** `{"buckets": [...]}`.

### `backblaze_b2.create_bucket`
- **Description:** Create a bucket.
- **HTTP:** `POST /b2_create_bucket`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_name", "bucket_type"],
    "properties": {
      "bucket_name": {"type": "string", "description": "Globally unique across all B2"},
      "bucket_type": {"type": "string", "enum": ["allPublic", "allPrivate"]},
      "bucket_info": {"type": "object", "additionalProperties": {"type": "string"}, "description": "Up to 10 custom KV pairs"},
      "cors_rules": {"type": "array", "items": {"type": "object"}},
      "lifecycle_rules": {"type": "array", "items": {"type": "object"}},
      "file_lock_enabled": {"type": "boolean", "default": false},
      "default_server_side_encryption": {"type": "object", "properties": {"mode": {"type": "string", "enum": ["SSE-B2", "none"]}, "algorithm": {"type": "string", "enum": ["AES256"]}}}
    }
  }
  ```
- **Returns:** Bucket object.

### `backblaze_b2.update_bucket`
- **Description:** Update bucket type/info/CORS/lifecycle/encryption.
- **HTTP:** `POST /b2_update_bucket`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id"],
    "properties": {
      "bucket_id": {
        "type": "string",
        "x-enum-from": "backblaze_b2.list_buckets",
        "x-enum-value-path": "$.buckets[*].bucketId",
        "x-enum-label-path": "$.buckets[*].bucketName"
      },
      "bucket_type": {"type": "string", "enum": ["allPublic", "allPrivate"]},
      "bucket_info": {"type": "object", "additionalProperties": {"type": "string"}},
      "cors_rules": {"type": "array", "items": {"type": "object"}},
      "lifecycle_rules": {"type": "array", "items": {"type": "object"}},
      "default_server_side_encryption": {"type": "object"},
      "if_revision_is": {"type": "integer", "description": "Optimistic concurrency"}
    }
  }
  ```
- **Returns:** Updated bucket.

### `backblaze_b2.delete_bucket`
- **Description:** Delete an empty bucket.
- **HTTP:** `POST /b2_delete_bucket`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id", "confirm"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "confirm": {"type": "boolean", "enum": [true, false]}
    }
  }
  ```
- **Returns:** Deleted bucket.

### `backblaze_b2.list_file_names`
- **Description:** List file names in a bucket (current versions only, alphabetical).
- **HTTP:** `POST /b2_list_file_names`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "start_file_name": {"type": "string"},
      "max_file_count": {"type": "integer", "minimum": 1, "maximum": 10000, "default": 100},
      "prefix": {"type": "string"},
      "delimiter": {"type": "string", "description": "Single character"}
    }
  }
  ```
- **Returns:** `{"files": [...], "nextFileName": "..."}`.

### `backblaze_b2.list_file_versions`
- **Description:** List all versions of files (current + historical).
- **HTTP:** `POST /b2_list_file_versions`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "start_file_name": {"type": "string"},
      "start_file_id": {"type": "string"},
      "max_file_count": {"type": "integer", "minimum": 1, "maximum": 10000, "default": 100},
      "prefix": {"type": "string"},
      "delimiter": {"type": "string"}
    }
  }
  ```
- **Returns:** `{"files": [...], "nextFileName": "...", "nextFileId": "..."}`.

### `backblaze_b2.get_file_info`
- **Description:** Get metadata for a file by ID.
- **HTTP:** `POST /b2_get_file_info`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["file_id"],
    "properties": {"file_id": {"type": "string"}}
  }
  ```
- **Returns:** File info.

### `backblaze_b2.upload_file`
- **Description:** Upload a file. Adapter performs the two-step `b2_get_upload_url` → `POST {uploadUrl}` dance.
- **HTTP:** `POST /b2_get_upload_url` → `POST {uploadUrl}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id", "file_name", "content"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "file_name": {"type": "string", "description": "Object key, URL-encoded path"},
      "content": {"type": "string", "description": "Body; base64-encoded if content_encoding=base64"},
      "content_encoding": {"type": "string", "enum": ["utf8", "base64"], "default": "utf8"},
      "content_type": {"type": "string", "default": "b2/x-auto"},
      "file_info": {"type": "object", "additionalProperties": {"type": "string"}, "description": "Custom X-Bz-Info-* headers"},
      "server_side_encryption": {"type": "object", "properties": {"mode": {"type": "string", "enum": ["SSE-B2"]}, "algorithm": {"type": "string", "enum": ["AES256"]}}}
    }
  }
  ```
- **Returns:** Upload response (fileId, contentSha1, size).

### `backblaze_b2.download_file_by_name`
- **Description:** Download a file by bucket name + file name. Adapter caps body size and base64-encodes if non-text.
- **HTTP:** `GET {downloadUrl}/file/{bucket_name}/{file_name}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_name", "file_name"],
    "properties": {
      "bucket_name": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketName", "x-enum-label-path": "$.buckets[*].bucketName"},
      "file_name": {"type": "string"},
      "as": {"type": "string", "enum": ["text", "base64"], "default": "text"},
      "range_bytes": {"type": "string", "description": "HTTP Range header value, e.g. 'bytes=0-1023'"}
    }
  }
  ```
- **Returns:** `{"content": "...", "content_type": "...", "size": 1234, "sha1": "..."}`.

### `backblaze_b2.download_file_by_id`
- **Description:** Download by file ID (allows non-current versions).
- **HTTP:** `GET {downloadUrl}/b2api/v3/b2_download_file_by_id?fileId={file_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["file_id"],
    "properties": {
      "file_id": {"type": "string"},
      "as": {"type": "string", "enum": ["text", "base64"], "default": "text"},
      "range_bytes": {"type": "string"}
    }
  }
  ```
- **Returns:** Same as `download_file_by_name`.

### `backblaze_b2.delete_file_version`
- **Description:** Delete one version of a file.
- **HTTP:** `POST /b2_delete_file_version`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["file_id", "file_name", "confirm"],
    "properties": {
      "file_id": {"type": "string"},
      "file_name": {"type": "string"},
      "bypass_governance": {"type": "boolean", "default": false, "description": "File Lock governance bypass"},
      "confirm": {"type": "boolean", "enum": [true, false]}
    }
  }
  ```
- **Returns:** `{"fileId": "...", "fileName": "..."}`.

### `backblaze_b2.hide_file`
- **Description:** Hide a file (writes a 'hide' marker; current GETs by name 404).
- **HTTP:** `POST /b2_hide_file`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id", "file_name"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "file_name": {"type": "string"}
    }
  }
  ```
- **Returns:** Hide-marker file object.

### `backblaze_b2.copy_file`
- **Description:** Server-side copy a file (optionally to a different bucket).
- **HTTP:** `POST /b2_copy_file`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["source_file_id", "file_name"],
    "properties": {
      "source_file_id": {"type": "string"},
      "destination_bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "file_name": {"type": "string"},
      "range_bytes": {"type": "string"},
      "metadata_directive": {"type": "string", "enum": ["COPY", "REPLACE"], "default": "COPY"},
      "content_type": {"type": "string"},
      "file_info": {"type": "object", "additionalProperties": {"type": "string"}}
    }
  }
  ```
- **Returns:** Copied file object.

### `backblaze_b2.get_download_authorization`
- **Description:** Generate a time-limited download token for files matching a prefix (signed URL equivalent).
- **HTTP:** `POST /b2_get_download_authorization`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["bucket_id", "file_name_prefix", "valid_duration_in_seconds"],
    "properties": {
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "file_name_prefix": {"type": "string"},
      "valid_duration_in_seconds": {"type": "integer", "minimum": 1, "maximum": 604800},
      "b2_content_disposition": {"type": "string"},
      "b2_content_language": {"type": "string"}
    }
  }
  ```
- **Returns:** `{"bucketId": "...", "fileNamePrefix": "...", "authorizationToken": "..."}`.

### `backblaze_b2.list_application_keys`
- **Description:** List application keys on the account.
- **HTTP:** `POST /b2_list_keys`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "max_key_count": {"type": "integer", "minimum": 1, "maximum": 10000, "default": 100},
      "start_application_key_id": {"type": "string"}
    }
  }
  ```
- **Returns:** `{"keys": [...], "nextApplicationKeyId": "..."}`.

### `backblaze_b2.create_application_key`
- **Description:** Create a new application key, optionally scoped to a bucket/prefix.
- **HTTP:** `POST /b2_create_key`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["key_name", "capabilities"],
    "properties": {
      "key_name": {"type": "string"},
      "capabilities": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": ["listKeys", "writeKeys", "deleteKeys", "listAllBucketNames", "listBuckets", "readBuckets", "writeBuckets", "deleteBuckets", "readBucketRetentions", "writeBucketRetentions", "readBucketEncryption", "writeBucketEncryption", "listFiles", "readFiles", "shareFiles", "writeFiles", "deleteFiles", "readFileLegalHolds", "writeFileLegalHolds", "readFileRetentions", "writeFileRetentions", "bypassGovernance", "readBucketReplications", "writeBucketReplications"]}},
      "valid_duration_in_seconds": {"type": "integer", "minimum": 1, "maximum": 1000 * 24 * 3600},
      "bucket_id": {"type": "string", "x-enum-from": "backblaze_b2.list_buckets", "x-enum-value-path": "$.buckets[*].bucketId", "x-enum-label-path": "$.buckets[*].bucketName"},
      "name_prefix": {"type": "string"}
    }
  }
  ```
- **Returns:** `{"applicationKeyId": "...", "applicationKey": "...", ...}` (applicationKey shown once).

### `backblaze_b2.delete_application_key`
- **Description:** Delete an application key.
- **HTTP:** `POST /b2_delete_key`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["application_key_id"],
    "properties": {
      "application_key_id": {"type": "string", "x-enum-from": "backblaze_b2.list_application_keys", "x-enum-value-path": "$.keys[*].applicationKeyId", "x-enum-label-path": "$.keys[*].keyName"}
    }
  }
  ```
- **Returns:** Deleted key object.

### `backblaze_b2.update_file_legal_hold`
- **Description:** Set/remove legal hold on a file (File Lock).
- **HTTP:** `POST /b2_update_file_legal_hold`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["file_id", "file_name", "legal_hold"],
    "properties": {
      "file_id": {"type": "string"},
      "file_name": {"type": "string"},
      "legal_hold": {"type": "string", "enum": ["on", "off"]}
    }
  }
  ```
- **Returns:** Updated state.

### `backblaze_b2.update_file_retention`
- **Description:** Set/remove File Lock retention.
- **HTTP:** `POST /b2_update_file_retention`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["file_id", "file_name", "file_retention"],
    "properties": {
      "file_id": {"type": "string"},
      "file_name": {"type": "string"},
      "file_retention": {"type": "object", "properties": {"mode": {"type": "string", "enum": ["governance", "compliance", "none"]}, "retain_until_timestamp": {"type": "integer", "description": "Epoch milliseconds"}}},
      "bypass_governance": {"type": "boolean", "default": false},
      "confirm_compliance": {"type": "boolean", "description": "Required when file_retention.mode=compliance (irreversible during retention period)"}
    }
  }
  ```
- **Returns:** Updated retention.

### `backblaze_b2.get_account_info`
- **Description:** Show the connected key's account ID, `allowed` block (capabilities, bucket restriction, name prefix), API/download/S3 URLs and part sizes.
- **HTTP:** none; served from the cached `b2_authorize_account` response.
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{"accountId", "allowed", "apiUrl", "downloadUrl", "s3ApiUrl", "recommendedPartSize", "absoluteMinimumPartSize"}`. The session `authorizationToken` is never returned.

### `backblaze_b2.start_large_file`
- **Description:** Start a multipart large file upload. Destructive.
- **HTTP:** `POST /b2_start_large_file`
- **Parameters:** `bucket_id` (required), `file_name` (required), `content_type` (default `b2/x-auto`), `file_info`, `file_retention` `{mode, retain_until_timestamp}`, `legal_hold` (`on`/`off`), `server_side_encryption` `{mode, algorithm, customer_key, customer_key_md5}`.
- **Returns:** Large file object (`fileId` used by the part calls).

### `backblaze_b2.upload_part`
- **Description:** Upload one part. The adapter calls `b2_get_upload_part_url` itself, so the upload host always comes from B2 and the part token never reaches the caller. Sends the real SHA-1 of the part. Destructive.
- **HTTP:** `POST /b2_get_upload_part_url` → `POST {uploadUrl}`
- **Parameters:** `file_id`, `part_number` (1-10000; out-of-range values are rejected, not clamped), `content` (base64 by default; `content_encoding: utf8` for text), `server_side_encryption` (SSE-C only: the same key given to `start_large_file`; SSE-B2 parts inherit encryption and need nothing). Max 100 MiB per call.
- **Returns:** `{"fileId", "partNumber", "contentLength", "contentSha1", ...}`.

### `backblaze_b2.copy_part`
- **Description:** Server-side copy a byte range of an existing file into a large file part. Destructive.
- **HTTP:** `POST /b2_copy_part`
- **Parameters:** `source_file_id`, `large_file_id`, `part_number` (required, 1-10000, rejected when out of range), `range_bytes`, `source_server_side_encryption`, `destination_server_side_encryption`.

### `backblaze_b2.finish_large_file`
- **Description:** Assemble the uploaded parts. Destructive.
- **HTTP:** `POST /b2_finish_large_file`
- **Parameters:** `file_id`, `part_sha1_array` (non-empty, in part order).

### `backblaze_b2.cancel_large_file`
- **Description:** Cancel an unfinished large file and delete its parts. Destructive.
- **HTTP:** `POST /b2_cancel_large_file`
- **Parameters:** `file_id`.

### `backblaze_b2.list_parts`
- **Description:** List uploaded parts of an unfinished large file.
- **HTTP:** `POST /b2_list_parts`
- **Parameters:** `file_id` (required), `start_part_number`, `max_part_count` (1-1000, default 100).
- **Returns:** `{"parts": [...], "nextPartNumber": n|null}`. `nextPartNumber` is an integer cursor and is `null` on the last page; the string cursors (`nextFileName`, `nextFileId`, `nextApplicationKeyId`) are `""` on the last page.

### `backblaze_b2.list_unfinished_large_files`
- **Description:** List started but unfinished large files in a bucket.
- **HTTP:** `POST /b2_list_unfinished_large_files`
- **Parameters:** `bucket_id` (required), `name_prefix`, `start_file_id`, `max_file_count` (1-100, default 100).
- **Returns:** `{"files": [...], "nextFileId": "..."}`.

### `backblaze_b2.get_bucket_notification_rules`
- **Description:** List a bucket's event notification rules.
- **HTTP:** `GET /b2_get_bucket_notification_rules?bucketId=...`
- **Parameters:** `bucket_id`.
- **Returns:** `{"bucketId", "eventNotificationRules": [...]}` with `targetConfiguration.hmacSha256SigningSecret` and `targetConfiguration.customHeaders` scrubbed. Each target instead carries `hasSigningSecret` (bool) and `customHeaderNames` (header names only).

### `backblaze_b2.set_bucket_notification_rules`
- **Description:** Replace every event notification rule on a bucket (empty list removes all). Destructive.
- **HTTP:** `POST /b2_set_bucket_notification_rules`
- **Parameters:** `bucket_id`, `event_notification_rules[]` with `name`, `event_types`, `object_name_prefix`, `is_enabled`, `target_configuration` `{url (https only), custom_headers, hmac_sha256_signing_secret, max_events_per_batch}`. Up to 25 rules.
- **Secrets on read-modify-write:** B2 replaces every rule with what is sent, and `get_bucket_notification_rules` never returns secrets. When a rule omits `hmac_sha256_signing_secret` or `custom_headers`, the adapter first reads the current rules (`GET /b2_get_bucket_notification_rules`, needs `readBucketNotifications`) and copies those fields from the current rule with the same `name`. Pass `""` / `[]` to remove them. A renamed rule does not inherit anything.
- **Returns:** Same shape as `get_bucket_notification_rules`, scrubbed the same way.

### `backblaze_b2.get_file_info_by_name`
- **Description:** Get metadata for the current version of a file by bucket name and file name.
- **HTTP:** `HEAD {downloadUrl}/file/{bucket}/{name}` (no body is transferred).
- **Parameters:** `bucket_name` (required, resolver-bound to `list_buckets`), `file_name` (required), `server_side_encryption` (SSE-C key for files encrypted with a customer key).
- **Returns:** `{"fileId", "fileName", "contentType", "contentLength", "contentSha1", "uploadTimestamp", "fileInfo": {...}}` plus `legalHold`, `fileRetention` `{mode, retainUntilTimestamp}` and `serverSideEncryption` when B2 sends them. `fileName` and `fileInfo` values are URL-decoded.

### Additive parameters on existing capabilities
- `create_bucket`: `replication_configuration` (B2 wire format).
- `update_bucket`: `file_lock_enabled` (one-way), `default_retention` `{mode, period: {duration, unit}}` (`mode: none` clears it), `replication_configuration`.
- `create_application_key.capabilities`: adds `readBucketNotifications`, `writeBucketNotifications`, `readBucketLogging`, `writeBucketLogging`.
- `create_application_key`: `bucket_ids` (list) creates a Multi-Bucket Application Key through `POST /b2api/v4/b2_create_key`. Cannot be combined with `bucket_id`. Multi-bucket keys only authorize against v4, so they cannot be used as this connector's own credentials.
- `list_application_keys`: calls `POST /b2api/v4/b2_list_keys` by default, which returns every key (including multi-bucket keys) with `bucketIds` instead of `bucketId`. `include_multi_bucket_keys: false` uses the v3 listing, which omits multi-bucket keys.
- `delete_application_key`: tries `POST /b2api/v3/b2_delete_key` and, if B2 answers 400 (its response for multi-bucket keys), retries `POST /b2api/v4/b2_delete_key`. If both fail, the v3 error is returned. `multi_bucket_key: true` goes straight to v4.
- `upload_file`: `file_retention` `{mode, retain_until_timestamp}` and `legal_hold` (`X-Bz-File-Retention-*` / `X-Bz-File-Legal-Hold` headers); `server_side_encryption` now accepts `SSE-C` with `customer_key` / `customer_key_md5`.
- `copy_file`: `file_retention`, `legal_hold`, `source_server_side_encryption`, `destination_server_side_encryption`.
- `download_file_by_name`, `download_file_by_id`: `server_side_encryption` (SSE-C key headers).

### Destructive flags
Every capability that creates, changes or deletes data or keys carries `"destructive": true`: `create_bucket`, `update_bucket`, `delete_bucket`, `upload_file`, `hide_file`, `copy_file`, `delete_file_version`, `create_application_key`, `delete_application_key`, `update_file_legal_hold`, `update_file_retention`, the large-file write calls and `set_bucket_notification_rules`.

## Scope options (OAuth only)

N/A.

## Verify method

**Probe:** `backblaze_b2.get_account_info`. `verify()` drops the cached session first, so the probe issues one `GET https://api.backblazeb2.com/b2api/v3/b2_authorize_account` with `Authorization: Basic base64(keyID:applicationKey)`. No other capability is tried.

**Credentials exercised:** the stored `keyID` + `applicationKey` pair (the long-lived credentials the operator pasted in, not the derived session token).

**Status mapping:**
- 200 with `authorizationToken` → `verified=true`; the session-token cache is also primed.
- 401 → `INVALID_TOKEN` — bad key pair; mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

Verify deliberately uses the long-lived credentials, not the in-memory session token, so an expired session never masks a revoked key.

## Provider notes

- **Two-step auth.** The adapter MUST call `b2_authorize_account` first; the response contains the `apiUrl` for subsequent calls (varies per cluster) and the session token. Cache `authorizationToken`, `apiUrl`, `downloadUrl`, `s3ApiUrl`, and recommended part sizes. On 401, refresh and retry once.
- **Session token expires after 24h.** Adapter handles transparently. Returns `ErrInvalidToken` only if refresh itself fails (bad credentials).
- **File names are URL-encoded path segments.** Spaces, slashes, unicode — must be `%xx` escaped in the URL but sent literally in JSON bodies.
- **Two-step uploads.** `b2_get_upload_url` returns a `uploadUrl` + `uploadAuthorizationToken`. Each URL/token is single-bucket-bound; reuse across uploads to amortize the cost.
- **Large file uploads.** Payloads over 100 MiB go through `start_large_file` → `upload_part` (one call per part, each at most 100 MiB, at least 5 MB except the last) → `finish_large_file`. `upload_file` still enforces the inline cap.
- **Bucket-level CORS rules and lifecycle rules** are full JSON sub-objects; the spec doesn't enumerate every field, but the adapter passes them through.
- **File Lock & retention** require bucket-level `file_lock_enabled=true` at bucket creation; can't be turned on later.
- **Rate limits.** B2 publishes burst tolerance; 429 → `ErrRateLimited`.
- **bucket_type values.** Only `allPublic` and `allPrivate` are user-settable; `snapshot` is read-only.
- **B2's S3-compatible endpoint** is `s3.{cluster}.backblazeb2.com` with keyID/applicationKey as AWS access key ID/secret. If the user prefers S3 semantics, they can connect via the `aws` connector and override the endpoint — out of scope here.


## Excluded endpoints

| Endpoint | Reason |
|---|---|
| `b2_get_upload_url`, `b2_get_upload_part_url` (standalone) | Return a bearer upload token. Called internally by `upload_file` / `upload_part` so the token and host never leave the adapter. |
| Partner API (`b2_create_group_member`, `b2_list_groups`, `b2_list_group_members`, `b2_eject_group_member`) | Needs a Backblaze Group admin / partner account; a normal application key cannot call it. |
| `b2_authorize_account` (direct) | Used for the session handshake; `get_account_info` exposes its non-secret fields. |
| Download response overrides (`b2ContentDisposition`, `b2CacheControl`, ... query params on downloads) | Only change the HTTP headers B2 sets on the download; the JSON contract returns the body inline, so they have no effect. `get_download_authorization` still accepts the disposition and language overrides for signed URLs. |
| `X-Bz-Custom-Upload-Timestamp` on uploads | Needs Backblaze support to enable it on the account. |
| v4 `b2_authorize_account` | Session handshake stays on v3. Multi-bucket keys created through `create_application_key` cannot be pasted in as this connector's credentials. |
