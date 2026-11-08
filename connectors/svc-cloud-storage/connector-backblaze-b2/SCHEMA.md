# Backblaze B2 Connector — Schema & Design Notes

Companion to [`../docs/backblaze_b2.md`](../docs/backblaze_b2.md).
Captures the resolver bindings, auth handshake details, and conventions that
the adapter applies on top of the published spec.

## References

- Spec: [`backblaze_b2.md`](../docs/backblaze_b2.md)
- Provider docs: <https://www.backblaze.com/apidocs/>
- Scrubbing rules: [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)

## Design decisions (settled)

1. **Two-step authorize handshake.** The adapter calls
   `https://api.backblazeb2.com/b2api/v3/b2_authorize_account` with HTTP Basic
   (`keyID:applicationKey`) once per credentials pair and caches the response
   (`authorizationToken`, `accountId`, `apiUrl`, `downloadUrl`,
   `s3ApiUrl`, `recommendedPartSize`, `absoluteMinimumPartSize`). On
   `INVALID_TOKEN` from any subsequent call, the cache entry is dropped and a
   single re-authorize + retry runs before the error surfaces.
2. **Credentials shape.** `{"key_id": "<keyID>", "application_key": "<key>"}`.
   No alternate auth mode supported. Missing either field → `BAD_REQUEST`.
3. **`accountId` is sourced from the authorize response**, never from
   parameters. B2 endpoints that take an `accountId` (`b2_list_buckets`,
   `b2_create_bucket`, `b2_list_keys`, `b2_create_key`) get it injected by
   the adapter.
4. **`bucket_id` resolver-binds to `backblaze_b2.list_buckets`** with
   `x-enum-value-path: $.buckets[*].bucketId` /
   `x-enum-label-path: $.buckets[*].bucketName` everywhere a bucket is
   addressed by ID. Used by 11 capabilities — keep the resolver wide.
5. **`bucket_name` resolver-binds to `backblaze_b2.list_buckets`** for the
   one capability (`download_file_by_name`) that addresses by name; uses
   `bucketName` for both value and label paths.
6. **`application_key_id` resolver-binds to
   `backblaze_b2.list_application_keys`** with
   `x-enum-label-path: $.keys[*].keyName`. Source is itself a list capability
   in the same connector.
7. **`file_id` / `file_name` are runtime inputs.** No resolver bindings —
   they flow from `list_file_names` / `list_file_versions` /
   `get_file_info` / `upload_file` outputs.
8. **camelCase translation lives in the adapter.** Schemas use snake_case
   (`bucket_id`, `file_name`, `if_revision_is`); the adapter rewrites to
   the B2 wire shape (`bucketId`, `fileName`, `ifRevisionIs`). The one
   field that needs special care is `file_retention.retain_until_timestamp`
   → `fileRetention.retainUntilTimestamp`.
9. **Every write carries `"destructive": true`.** The SDK prefixes the
   description with a confirm-with-user hint. That covers bucket, file,
   key, File Lock, large-file and notification-rule writes, including
   `hide_file` (it changes what downloads by name return).
10. **`copy_file` `range_bytes` maps to B2's `range` field**, not `Range`
    header — B2's copy endpoint reads it from the body.
11. **Inline body cap of 100 MiB.** `upload_file` rejects larger payloads
    with `BAD_REQUEST` (large-file flow not exposed in v1).
    `download_file_by_name` / `download_file_by_id` reject downloads above
    the cap; callers must chunk via `range_bytes`.
12. **Download response shape.** Body is returned as `content` (UTF-8 text
    when decodable, base64 otherwise) plus headers normalized into
    `content_type`, `size`, `sha1`, `file_id`, `file_name`. The
    `content_encoding` field tells the agent which form it received.
13. **Upload SHA-1.** Adapter sends `X-Bz-Content-Sha1: do_not_verify`
    rather than computing the digest in-process. Callers that need
    integrity verification supply it via the upload-file flow's
    documented header — not yet exposed in the schema (open question
    below).
14. **`upload_file` `file_name` is URL-encoded in the
    `X-Bz-File-Name` header** (`urllib.parse.quote(..., safe="")`) but sent
    literally in JSON bodies for `list_file_names` / `hide_file` etc.,
    per B2 docs.

## Scrubbed fields

Reviewed every capability for credential-echo risk per
[`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md):

| Capability | Field | Action | Why |
|---|---|---|---|
| `list_application_keys` | `keys[*].applicationKey` | `scrub.drop` | B2 documents that the secret is only returned at creation, but scrub defensively in case of upstream regression. |
| `delete_application_key` | `applicationKey` | `scrub.drop` | Same — defensive. |
| `create_application_key` | `applicationKey` | **passthrough** | Documented exception. Secret is returned exactly once so the operator can capture it. |
| `get_account_info` | `authorizationToken` | omitted | Session credential; never copied into the response. |
| `get_bucket_notification_rules` | `eventNotificationRules[*].targetConfiguration.hmacSha256SigningSecret`, `.customHeaders` | `scrub.drop` per rule, replaced by `hasSigningSecret` and `customHeaderNames` | Webhook signing secret and receiver auth headers. `set_bucket_notification_rules` carries omitted values over from the stored rule with the same name. |
| `set_bucket_notification_rules` | same as above | `scrub.drop` per rule | B2 echoes the rules it stored. |
| `upload_part` | part `authorizationToken` | never returned | Adapter fetches the part URL itself; the token stays internal. |
| `get_download_authorization` | `authorizationToken` | **passthrough** | This token is the legitimate product of the capability — the agent needs it to construct signed URLs. Scoped to a prefix and time-limited, so it's not equivalent to the account credential. |

Everything else (bucket metadata, file metadata, lifecycle/CORS objects,
File Lock state) is the data the agent is being granted access to and
flows through unchanged.

## Capability summary

| Capability | Method | Notes |
|---|---|---|
| `list_buckets` | `POST /b2_list_buckets` | Account scope |
| `create_bucket` | `POST /b2_create_bucket` | `file_lock_enabled` is one-way |
| `update_bucket` | `POST /b2_update_bucket` | Optimistic concurrency via `if_revision_is` |
| `delete_bucket` | `POST /b2_delete_bucket` | Destructive; `confirm:true` required |
| `list_file_names` | `POST /b2_list_file_names` | Current versions only |
| `list_file_versions` | `POST /b2_list_file_versions` | All versions |
| `get_file_info` | `POST /b2_get_file_info` | |
| `get_file_info_by_name` | `HEAD {downloadUrl}/file/{bucket}/{name}` | Header-derived metadata; no body |
| `upload_file` | `POST /b2_get_upload_url` → `POST {uploadUrl}` | Two-step; ≤100 MiB inline |
| `download_file_by_name` | `GET {downloadUrl}/file/{bucket}/{name}` | Text or base64 |
| `download_file_by_id` | `GET {downloadUrl}/.../b2_download_file_by_id?fileId=…` | Supports historical versions |
| `delete_file_version` | `POST /b2_delete_file_version` | Destructive; `confirm:true` |
| `hide_file` | `POST /b2_hide_file` | Soft delete (marker file) |
| `copy_file` | `POST /b2_copy_file` | Server-side, optional cross-bucket |
| `get_download_authorization` | `POST /b2_get_download_authorization` | Signed-URL equivalent |
| `list_application_keys` | `POST /b2_list_keys` (v4 by default; v3 when `include_multi_bucket_keys` is false) | `applicationKey` scrubbed |
| `create_application_key` | `POST /b2_create_key` (v4 with `bucket_ids`) | `applicationKey` returned once |
| `delete_application_key` | `POST /b2_delete_key` (v3, retried on v4 after a 400; v4 directly with `multi_bucket_key`) | `applicationKey` scrubbed |
| `update_file_legal_hold` | `POST /b2_update_file_legal_hold` | File Lock required on bucket |
| `update_file_retention` | `POST /b2_update_file_retention` | File Lock required on bucket |
| `get_account_info` | cached authorize response | No network call; token omitted |
| `start_large_file` | `POST /b2_start_large_file` | Destructive |
| `upload_part` | `POST /b2_get_upload_part_url` → `POST {uploadUrl}` | Destructive; real SHA-1; ≤100 MiB per part |
| `copy_part` | `POST /b2_copy_part` | Destructive |
| `finish_large_file` | `POST /b2_finish_large_file` | Destructive |
| `cancel_large_file` | `POST /b2_cancel_large_file` | Destructive |
| `list_parts` | `POST /b2_list_parts` | `nextPartNumber` integer cursor, `null` on last page |
| `list_unfinished_large_files` | `POST /b2_list_unfinished_large_files` | `nextFileId` cursor |
| `get_bucket_notification_rules` | `GET /b2_get_bucket_notification_rules` | Secrets scrubbed |
| `set_bucket_notification_rules` | `GET /b2_get_bucket_notification_rules` (only when a rule omits secrets) → `POST /b2_set_bucket_notification_rules` | Destructive; replaces all rules; https only; omitted secrets/headers carried over by rule name |

## Validation checklist

- [x] Two-step authorize + cache + 401-refresh-once implemented.
- [x] Every write capability declares `"destructive": true`.
- [x] `applicationKey` scrubbed on `list_application_keys` and
      `delete_application_key`; passed through on `create_application_key`.
- [x] snake_case schema fields normalize to B2 camelCase in the adapter.
- [x] `accountId` injected from session, never from params.
- [x] Inline upload/download body cap enforced.
- [x] `pytest -x` clean.

## Known follow-ups

1. **Native API v4 authorize.** Key management calls switch to v4 when
   multi-bucket keys are involved, but the session handshake stays on v3,
   so a multi-bucket key cannot be this connector's own credential.
2. **CORS / lifecycle JSON sub-field schemas** — currently
   `{"type": "object"}`; agents pass through whole rule objects. Worth
   enumerating in v2 for usability.
3. **`X-Bz-Content-Sha1` from caller-supplied digest** — currently we
   send `do_not_verify`. A `content_sha1` parameter on `upload_file`
   would let callers opt in to integrity verification.
4. **Operator confirmation for `compliance` retention mode.** B2's
   compliance mode is irreversible during the retention window. The
   spec's open question suggests an extra `confirm_compliance: true`
   flag; deferring until Atlas wires the broader confirmation surface.
5. **`bucket_name` resolver on `copy_file`** for destination by name —
   currently destination is addressed by ID only.
