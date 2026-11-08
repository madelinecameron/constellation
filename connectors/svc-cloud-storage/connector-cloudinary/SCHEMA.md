# Cloudinary Connector — Schema & Design Notes

Companion to [`../docs/cloudinary.md`](../docs/cloudinary.md).
Captures the resolver bindings, signing/auth handshake, scrub decisions, and
per-capability quirks that the adapter applies on top of the published spec.

## References

- Spec: [`cloudinary.md`](../docs/cloudinary.md)
- Provider docs:
  - Admin API: <https://cloudinary.com/documentation/admin_api>
  - Upload API: <https://cloudinary.com/documentation/image_upload_api_reference>
  - Delivery URLs: <https://cloudinary.com/documentation/image_transformations>
- Scrubbing rules: [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Platform-changes status board:
  [`_platform-changes.md`](../../clawband/specs/connectors/_platform-changes.md)

## Design decisions (settled)

1. **Two API surfaces, one adapter.** Cloudinary splits its surface into the
   Admin API (read/list/delete on `/resources`, `/folders`, `/tags`,
   `/usage`, `/ping`) and the Upload API (`/{resource_type}/upload`,
   `/rename`, `/tags`, `/context`, `/generate_archive`). The adapter targets
   `api.cloudinary.com/v1_1/{cloud_name}/...` for both.
2. **Admin API uses HTTP Basic.** `(api_key, api_secret)` per request — no
   signed payload required, no `timestamp` field, no `signature` field. The
   spec calls this out as the simpler option for read-only endpoints and we
   take it for every Admin call.
3. **Upload API uses request signing.** Per Cloudinary's
   [authentication signature docs](https://cloudinary.com/documentation/upload_images#generating_authentication_signatures):
   sort non-excluded params alphabetically as `k=v&k=v`, append `api_secret`,
   SHA-1 hex-digest. The excluded keys are `file`, `cloud_name`,
   `resource_type`, `api_key`, and `signature` itself. Values are signed as
   lists comma-joined, dicts `k=v|k=v`, booleans lowercased. In the form
   body, array params (`public_ids`, `urls`, archive sources) go out as one
   `key[]` field per item, as the SDKs send them; `tags` on upload, explicit
   and create_slideshow is a comma-joined string.
   `timestamp` (unix seconds) is always added before signing.
4. **Credentials shape.** `{"cloud_name", "api_key", "api_secret"}` (all
   three required, all strings). Missing any field → `BAD_REQUEST`.
5. **Resource-type defaults.** `auto` for `upload` (Cloudinary infers from
   bytes); `image` for every read path. Same `public_id` may exist in each
   namespace.
6. **`public_id` slashes are real folders.** The adapter URL-encodes with
   `safe='/'` so `folder/sub/asset` reaches the right endpoint unchanged.
7. **Destructive ops require `confirm: true`** under strict `is not True`
   enforcement (`_platform-changes.md §3`). Currently:
   `delete_asset`, `delete_by_tag`. `rename` is not treated as destructive
   (Cloudinary returns 409 if the destination exists unless `overwrite:true`).
8. **`transform_url` is pure construction.** No HTTP call —
   `res.cloudinary.com/{cloud}/{rt}/upload/[s--SIG--/][transformation/][v{ver}/]{public_id}[.{ext}]`.
   When `sign_url:true`, the signature is `sha1(transformation/public_id + api_secret)`,
   base64url-encoded, trimmed to 8 chars. Bad transformations surface as 4xx
   at fetch time, not at construction.
9. **`tags` resolver-binds to `list_tags`** in capabilities that take a `tag`
   string. (Not implemented in v1 — reserve for follow-up; current `tag` /
   `tags` fields are free-text since search expressions and ad-hoc tagging
   exceed any enumerated list.)
10. **No webhook surface in v1.** Cloudinary's upload/moderation completion
    webhooks aren't covered — transactional upload is sufficient per spec.
11. **Path and enum validation on every capability.** `resource_type`,
    `type`, moderation kind/status, metadata field type and trigger event
    type are checked against fixed lists before they reach the URL. Single
    segments go through `_seg` (percent-encoded, no `.`/`..`); public_ids and
    folder paths go through `_path_id` (slashes kept, no empty or dot
    segments). Existing transformations are addressed by the
    `transformation` query or body param, never the path.
12. **Destructive flag on extended capabilities.** Every new capability that
    creates, updates, deletes, restores or sends is `destructive: True`.
    `test_trigger` only evaluates the stored filter, so it is not. The original v1 write capabilities (`upload`,
    `rename`, `update_tags`, `update_context`, `create_folder`,
    `generate_archive`) keep their existing flag so grants are unchanged.
13. **Caller-supplied URLs.** `notification_url` is still not exposed. Trigger
    URIs and upload mapping templates are accepted only as `https://` URLs;
    Cloudinary, not the connector, calls them, so the connector host never
    fetches them.
14. **Structured metadata wire format.** `metadata` maps render as
    `external_id=value|...`; list values are JSON arrays and `=`, `|`, `"`
    and `\` in scalar values are backslash-escaped.
15. **v2 product APIs.** Analyze, Image Generation and Live Streaming live
    under `api.cloudinary.com/v2/{product}/{cloud_name}` and take the same
    HTTP Basic credentials. The product segment is fixed per capability.
16. **Signed download URLs are local.** The four `*_url` download builders
    sign their params like an Upload API call and return the URL without
    calling Cloudinary.

## Auth setup (operator notes)

1. Sign in at <https://console.cloudinary.com> → **Settings → API Keys**.
2. Copy `Cloud name` (top of dashboard), `API Key`, and `API Secret`.
3. Optional: on paid plans, click **Generate New Key** to scope a key to
   specific permissions; otherwise the master pair works.
4. Free-tier limits to surface via `get_usage`: 25 GB storage, 25 credits/mo,
   500 req/hour rate cap.

## Scrubbed fields

Reviewed every capability per [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md):

| Capability | Field | Action | Why |
|---|---|---|---|
| `upload` | `api_secret`, `api_key` | `scrub.drop` (defensive) | Cloudinary doesn't currently echo credential material in upload responses, but drop on the off chance a future API surface ever does. |
| `get_asset` | `api_secret`, `api_key` | `scrub.drop` (defensive) | Same reasoning. |
| `get_asset_by_asset_id`, `update_asset`, `update_asset_by_asset_id`, `explicit` | `api_secret`, `api_key` | `scrub.drop` (defensive) | Same asset payload shape as `get_asset`. |
| `upload` | `signature` (per-asset) | **passthrough** | This is a SHA-1 of upload params signed with `api_secret`. It's the documented integrity check and only proves "this asset was produced by a holder of the secret" — it does not let the agent call the provider outside the gateway. |
| `transform_url` | `secure_url` w/ `s--SIG--` segment | **passthrough** | The signed delivery URL is the legitimate product. Signature is asset-scoped, computed only over `transformation/public_id`, and grants no API-level access. |
| `get_download_authorization` equivalent | — | n/a | Not exposed in v1 — Cloudinary's signed delivery URLs are constructed locally rather than fetched from the provider. |
| `private_download_url`, `download_by_asset_id_url`, `download_backup_url`, `download_archive_url` | `signature`, `api_key` in URL | **passthrough** | The URL is the product. `api_key` is the public key id and the signature covers only that URL's params and expiry; neither lets the agent sign other requests. |
| Live stream outputs (`list_live_streams`, `get_live_stream`, `*_live_stream_output`) | `stream_key` on each output | `scrub.drop` | The simulcast destination's publishing secret (for example a YouTube stream key). |
| `create_live_stream`, `get_live_stream` | `input.stream_key` | **passthrough** | Cloudinary's ingest key for that one stream; the agent needs it to send video, and it grants no API access. |

Everything else (asset metadata, folder names, tag lists, usage counters)
is the data the agent is being granted access to.

## Capability summary

| Capability | Method | Notes |
|---|---|---|
| `upload` | `POST /{rt}/upload` | Signed Upload API; `file` excluded from signature |
| `get_asset` | `GET /resources/{rt}/upload/{public_id}` | Basic auth; optional metadata flags |
| `list_resources` | `GET /resources/{rt}` | Admin; `max_results` clamped 1-500 |
| `search` | `POST /resources/search` | Admin JSON; Lucene-like expression |
| `delete_asset` | `DELETE /resources/{rt}/upload` | Destructive; `confirm:true`; `public_ids[]=` repeated |
| `delete_by_tag` | `DELETE /resources/{rt}/tags/{tag}` | Destructive; `confirm:true`; tag URL-encoded |
| `rename` | `POST /{rt}/rename` | Signed; cross-folder via prefix change |
| `update_tags` | `POST /{rt}/tags` | Signed; `tags` array → `tag` comma-string on wire |
| `update_context` | `POST /{rt}/context` | Signed; dict → `k=v\|k=v` |
| `list_folders` | `GET /folders[/{path}]` | Admin; empty path = root |
| `create_folder` | `POST /folders/{path}` | Admin; idempotent |
| `transform_url` | n/a (URL builder) | Pure construction; signs when `sign_url:true` |
| `list_tags` | `GET /tags/{rt}` | Admin |
| `generate_archive` | `POST /{rt}/generate_archive` | Signed; `mode=download` returns transient URL |
| `get_usage` | `GET /usage` | Admin |
| `ping` | `GET /ping` | Admin; verify method |
| `get_config` | `GET /config` | Admin |
| `list_resources_by_asset_folder` | `GET /resources/by_asset_folder` | Admin; Dynamic folder mode only |
| `list_resources_by_asset_ids` | `GET /resources/by_asset_ids` | Admin; `asset_ids[]` repeated |
| `list_resources_by_tag` | `GET /resources/{rt}/tags/{tag}` | Admin; Tag percent-encoded |
| `list_resources_by_context` | `GET /resources/{rt}/context` | Admin; `key`, optional `value` |
| `list_resources_in_moderation` | `GET /resources/{rt}/moderations/{kind}/{status}` | Admin; Kind and status enum-checked |
| `get_asset_by_asset_id` | `GET /resources/{asset_id}` | Admin; Defensive credential scrub |
| `visual_search` | `GET /resources/visual_search` | Admin; Exactly one of image_url, image_asset_id, text |
| `update_asset` | `POST /resources/{rt}/{type}/{public_id}` | Destructive; Tags comma-joined, context and metadata pipe-joined |
| `update_asset_by_asset_id` | `PUT /resources/{asset_id}` | Destructive; Same body as update_asset |
| `restore_assets` | `POST /resources/{rt}/{type}/restore` | Destructive; Needs backups enabled |
| `restore_assets_by_asset_id` | `POST /resources/restore` | Destructive; Needs backups enabled |
| `add_related_assets` | `POST /resources/related_assets/{rt}/{type}/{public_id}` | Destructive; Up to 10 |
| `delete_related_assets` | `DELETE /resources/related_assets/{rt}/{type}/{public_id}` | Destructive; JSON body |
| `add_related_assets_by_asset_id` | `POST /resources/related_assets/{asset_id}` | Destructive; Up to 10 |
| `delete_related_assets_by_asset_id` | `DELETE /resources/related_assets/{asset_id}` | Destructive; JSON body |
| `delete_assets_by_asset_id` | `DELETE /resources` | Destructive; `asset_ids[]` repeated |
| `delete_by_prefix` | `DELETE /resources/{rt}/{type}?prefix=` | Destructive; Up to 1000 per call |
| `delete_derived_resources` | `DELETE /derived_resources` | Destructive; `derived_resource_ids[]` |
| `delete_backed_up_versions` | `DELETE /resources/backup/{asset_id}` | Destructive; `version_ids[]` |
| `search_folders` | `POST /folders/search` | Admin; JSON body like search |
| `rename_folder` | `PUT /folders/{path}` | Destructive; Dynamic folder mode only |
| `delete_folder` | `DELETE /folders/{path}` | Destructive; Folder must be empty |
| `list_metadata_fields` | `GET /metadata_fields` | Admin |
| `get_metadata_field` | `GET /metadata_fields/{external_id}` | Admin |
| `create_metadata_field` | `POST /metadata_fields` | Destructive; Flat field JSON |
| `update_metadata_field` | `PUT /metadata_fields/{external_id}` | Destructive; Partial update |
| `delete_metadata_field` | `DELETE /metadata_fields/{external_id}` | Destructive |
| `update_metadata_datasource` | `PUT /metadata_fields/{external_id}/datasource` | Destructive; Upsert list options |
| `delete_metadata_datasource_entries` | `DELETE /metadata_fields/{external_id}/datasource` | Destructive; Soft delete |
| `restore_metadata_datasource_entries` | `POST /metadata_fields/{external_id}/datasource_restore` | Destructive |
| `reorder_metadata_datasource` | `POST /metadata_fields/{external_id}/datasource/order` | Destructive; `order_by=value` |
| `search_metadata_datasource` | `POST /metadata_fields/datasource/search` | Admin |
| `list_metadata_rules` | `GET /metadata_rules` | Admin |
| `create_metadata_rule` | `POST /metadata_rules` | Destructive |
| `update_metadata_rule` | `PUT /metadata_rules/{external_id}` | Destructive |
| `delete_metadata_rule` | `DELETE /metadata_rules/{external_id}` | Destructive |
| `list_upload_presets` | `GET /upload_presets` | Admin |
| `get_upload_preset` | `GET /upload_presets/{name}` | Admin |
| `create_upload_preset` | `POST /upload_presets` | Destructive; No `notification_url` |
| `update_upload_preset` | `PUT /upload_presets/{name}` | Destructive; No `notification_url` |
| `delete_upload_preset` | `DELETE /upload_presets/{name}` | Destructive |
| `list_upload_mappings` | `GET /upload_mappings` | Admin |
| `get_upload_mapping` | `GET /upload_mappings?folder=` | Admin |
| `create_upload_mapping` | `POST /upload_mappings` | Destructive; `template` must be https |
| `update_upload_mapping` | `PUT /upload_mappings` | Destructive; `template` must be https |
| `delete_upload_mapping` | `DELETE /upload_mappings?folder=` | Destructive |
| `list_transformations` | `GET /transformations` | Admin |
| `get_transformation` | `GET /transformations?transformation=` | Admin; Chained strings with `/` allowed |
| `create_transformation` | `POST /transformations/{name}` | Destructive |
| `update_transformation` | `PUT /transformations` | Destructive; `transformation` and `unsafe_update` in body |
| `delete_transformation` | `DELETE /transformations?transformation=` | Destructive |
| `list_streaming_profiles` | `GET /streaming_profiles` | Admin |
| `get_streaming_profile` | `GET /streaming_profiles/{name}` | Admin |
| `create_streaming_profile` | `POST /streaming_profiles` | Destructive; `representations` JSON-encoded |
| `update_streaming_profile` | `PUT /streaming_profiles/{name}` | Destructive; Replaces all renditions |
| `delete_streaming_profile` | `DELETE /streaming_profiles/{name}` | Destructive |
| `list_triggers` | `GET /triggers` | Admin |
| `create_trigger` | `POST /triggers` | Destructive; `uri` must be https |
| `update_trigger` | `PUT /triggers/{id}` | Destructive; `new_uri` must be https |
| `delete_trigger` | `DELETE /triggers/{id}` | Destructive |
| `test_trigger` | `POST /triggers/{id}/test` | Admin; Checks the filter against `sample_data`, sends nothing |
| `destroy_asset` | `POST /{rt}/destroy` | Destructive; signed Upload API |
| `explicit` | `POST /{rt}/explicit` | Destructive; signed Upload API |
| `explode` | `POST /image/explode` | Destructive; signed Upload API |
| `create_multi` | `POST /image/multi` | Destructive; signed Upload API |
| `create_text_image` | `POST /image/text` | Destructive; signed Upload API |
| `update_metadata` | `POST /{rt}/metadata` | Destructive; signed Upload API |
| `delete_all_resources` | `DELETE /resources/{rt}/{type}?all=true` | Destructive; up to 1000 per call |
| `create_last_access_report` | `POST /resources_last_access_reports` | Destructive; Enterprise plan, on request; dates are yyyy-mm-dd |
| `list_last_access_reports` | `GET /resources_last_access_reports` | Admin; Enterprise plan, on request |
| `get_last_access_report` | `GET /resources_last_access_reports/{report_id}` | Admin; status only, no rows |
| `list_last_access_report_resources` | `GET /resources/last_access_report/{report_id}` | Admin; report rows |
| `destroy_asset_by_asset_id` | `POST /{rt}/destroy` | Destructive; signed Upload API |
| `create_slideshow` | `POST /video/create_slideshow` | Destructive; signed Upload API |
| `private_download_url` | n/a (URL builder) | Signed `/{rt}/download` URL |
| `download_by_asset_id_url` | n/a (URL builder) | Signed `/asset/download` URL |
| `download_backup_url` | n/a (URL builder) | Signed `/download_backup` URL |
| `download_archive_url` | n/a (URL builder) | Signed `/{rt}/generate_archive?mode=download` URL |
| `list_people` | `GET /people` | Admin |
| `get_person` | `GET /people/{id}` | Admin |
| `list_person_assets` | `GET /people/{id}/assets` | Admin |
| `update_person` | `PUT /people/{id}` | Destructive |
| `list_folder_roles` | `GET /folder_operations/invite/{external_id}` | Admin |
| `update_folder_roles` | `POST /folder_operations/invite/{external_id}` | Destructive; changes access |
| `analyze_asset` | `POST v2/analysis/{cloud}/analyze/{type}` | Destructive; uses add-on quota |
| `get_analysis_task` | `GET v2/analysis/{cloud}/tasks/{id}` | Basic auth |
| `generate_image` | `POST v2/generate/{cloud}/text_to_image` | Destructive; creates an asset |
| `generate_image_from_references` | `POST v2/generate/{cloud}/image_to_image` | Destructive; creates an asset |
| `get_generation_task` | `GET v2/generate/{cloud}/tasks/{id}` | Basic auth |
| `list_live_streams` / `get_live_stream` | `GET v2/video/{cloud}/live_streams[/{id}]` | Output `stream_key` dropped |
| `create_live_stream` / `update_live_stream` / `delete_live_stream` | `POST`/`PATCH`/`DELETE v2/video/{cloud}/live_streams[/{id}]` | Destructive |
| `activate_live_stream` / `idle_live_stream` | `POST v2/video/{cloud}/live_streams/{id}/activate\|idle` | Destructive |
| `list_live_stream_outputs` / `get_live_stream_output` | `GET .../live_streams/{id}/outputs[/{output_id}]` | `stream_key` dropped |
| `create_live_stream_output` / `update_live_stream_output` / `delete_live_stream_output` | `POST`/`PATCH`/`DELETE .../outputs[/{output_id}]` | Destructive |

## Validation checklist

- [x] Credentials shape (`cloud_name`, `api_key`, `api_secret`) validated;
      missing any field → `BAD_REQUEST`.
- [x] Upload API signature computed: sorted non-excluded params + secret,
      SHA-1 hex. `timestamp` injected before signing.
- [x] Admin API uses HTTP Basic `(api_key, api_secret)`.
- [x] `delete_asset` and `delete_by_tag` require `confirm: true` under
      strict `is not True` enforcement.
- [x] `transform_url` produces unsigned and `s--SIG--`-prefixed signed URLs
      without an HTTP call.
- [x] Defensive `scrub.drop` of `api_secret` / `api_key` on `upload` and
      `get_asset`.
- [x] HTTP status mapping: 401 → `INVALID_TOKEN`, 404 → `NOT_FOUND`,
      429 → `RATE_LIMITED` (after retries), 5xx → `UPSTREAM_ERROR`.
- [x] `pytest -x` clean.

## Known follow-ups / spec gaps

1. **Async upload + webhooks.** Cloudinary's upload/moderation completion
   webhooks are not covered. Transactional upload + polling via
   `get_asset` is sufficient for v1, but agents kicking off long-running
   `aws_rek` / `google_video_moderation` would benefit from event delivery.
2. **Large file / chunked upload.** Cloudinary's
   [chunked upload](https://cloudinary.com/documentation/upload_images#chunked_asset_upload)
   path (`X-Unique-Upload-Id` + `Content-Range`) is not exposed. Inline
   uploads via remote URL handle most cases; binary upload above the
   single-request limit (~100 MB) needs the chunked flow.
3. **Resolver bindings.** `public_id` does not bind to a resolver in v1
   because `list_resources` / `search` results are too broad to be useful
   pickers. The spec's open question about resolver semantics for media
   libraries is deferred.
4. **Eager transformations on upload.** `transformation` is currently a
   single eager string; Cloudinary accepts an array of eager transformations
   with `eager_async` to defer. Not exposed in v1 — agents can re-upload or
   call `transform_url` instead.
5. **Account-scoped API keys.** Documented in the spec's "Auth setup" notes;
   the connector code works unchanged against either master or scoped keys.
   No additional schema field needed.
6. **Media Library collections.** Cloudinary's collections/sets concepts
   live on a separate Admin API path family not covered here. Defer to a
   follow-up if any operator needs collection management.
7. **Cloudinary "Notifications" / `notification_url` upload param.** Used
   to push completion events to a caller-supplied webhook. Not exposed in
   v1 — would require SSRF defense (see `_platform-changes.md §4`, NOT
   landed) before accepting a user-supplied URL.
