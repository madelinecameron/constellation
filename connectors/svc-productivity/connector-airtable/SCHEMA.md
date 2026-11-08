# Airtable Connector — Target Schema Spec

Target `parameter_schema` for every Airtable capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Capability spec: [`../docs/airtable.md`](../docs/airtable.md)
- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://airtable.com/developers/web/api/introduction>

## Design decisions (settled)

1. **`base_id` resolver-binds to `airtable.list_bases`.** Top of the
   permissioning tree — operators pin specific bases via allowlist. The PAT
   is already base-scoped at issue time, so an over-broad PAT can be tightened
   here.
2. **`table_id` resolver-binds to `airtable.list_tables`** with
   `x-enum-depends-on: [base_id]` and
   `x-enum-from-args: {base_id: $param:base_id}`. Per-base enum.
3. **`record_id`, `field_id`, `comment_id`, `workspace_id`, `page_bundle_id`
   are runtime.** No resolver binding; these come from list/get capabilities
   or from the agent. `view_id` binds to `airtable.list_views` and `webhook_id` binds to
   `airtable.list_webhooks`.
4. **`destructive` is reserved for deletes and full overwrites.** It is
   advisory: the SDK prefixes the description with a confirm-with-user hint.
   Capabilities: `replace_records`, `replace_record`, `delete_records`,
   `delete_record`, `delete_record_comment`, `delete_webhook`, `sync_csv`.
   Creates and PATCH updates (`create_*`, `update_*`,
   `enable_webhook_notifications`) are not flagged.
5. **`scope_options` is empty.** Airtable PATs use FlowAPIKey; scopes are
   chosen by the user at PAT-creation time. The platform does not present a
   scope picker. Operator-level deny + the PAT's intrinsic scopes are the
   levers.
6. **`required_scopes` is empty for all capabilities.** Same reasoning — the
   PAT either has the scope or returns 403. We surface that as `UPSTREAM_ERROR`
   at execution time rather than gate at capability declaration.
7. **`cell_format=string` defaults `time_zone`/`user_locale` rather than
   400ing** (per spec open-question recommendation): UTC + en-us.
8. **`search_records` is adapter-side syntactic sugar** over `list_records`
   using `FIND()` (case-sensitive) or `FIND(LOWER(...), LOWER(...))`. Field
   names are wrapped in `{}`; single quotes in the query are escaped.
9. **`record[]` query params and `sort[N][field]`** for `list_records` are
   passed as a list-of-tuples through to `requests` so order and repeats are
   preserved. Same for the `records[]=rec...` query on `delete_records`.
10. **Auth credentials shape:** `{"personal_access_token": "pat..."}`.
    The legacy key `api_token` is also accepted for forward-compat with
    earlier in-flight config rows.
11. **Webhook lifecycle is adapter-side.** Airtable webhooks expire 7 days
    after the last refresh or payload fetch. `airtable.refresh_webhook`
    exposes `POST /bases/{base_id}/webhooks/{webhook_id}/refresh` so an
    operator-controlled external cron can keep subscriptions alive.
    Recommended cadence: every **6 days** per webhook (50% safety margin
    against the 7-day window). Polling consumers that call `list_payloads`
    are implicitly refreshed by Airtable and do not need this; push-only
    consumers do.
12. **Path values are percent-encoded** (`quote(value, safe="")`) and `.` /
    `..` are rejected, so a table name with `/` or `?` cannot change the path.
13. **Long `list_records` queries switch to `POST /listRecords`** with the
    same parameters as a JSON body once the encoded query passes 15,000
    characters (Airtable's URL limit is 16,000).

## Scrubbing surface

Two response paths leak credential material:

| Capability | Field | Why |
|---|---|---|
| `airtable.list_webhooks` | `webhooks[*].macSecretBase64` | Defensive — Airtable normally only returns this on create, but some account states echo it on list. Dropped per-item. |
| `airtable.create_webhook` | `macSecretBase64` | This is the HMAC-SHA256 signing secret for inbound webhook deliveries. An agent that holds this can forge `X-Airtable-Content-MAC` headers on synthetic bodies. Capture the secret operator-side; do not let the agent see it. |

Invite links are blocked at the request side. `get_base`, `get_interface`
and `get_workspace` reject `include=inviteLinks`, because an invite link ID
(`inv...`) is enough to join the base, interface or workspace.

The PAT itself never appears in any response — Airtable's `/meta/whoami`
returns only `{id, scopes}`, not the token — so no token-scrubbing is needed
on the read path. (Contrast: Toggl `/me` echoes `api_token`.)

## Shared property builders

```python
def _base_id_prop():
    return {
        "type": "string",
        "x-enum-from": "airtable.list_bases",
        "x-enum-value-path": "$.bases[*].id",
        "x-enum-label-path": "$.bases[*].name",
        "x-enum-has-more-path": "$.offset",
    }


def _table_id_prop():
    return {
        "type": "string",
        "x-enum-from": "airtable.list_tables",
        "x-enum-from-args": {"base_id": "$param:base_id"},
        "x-enum-value-path": "$.tables[*].id",
        "x-enum-label-path": "$.tables[*].name",
        "x-enum-depends-on": ["base_id"],
    }
```

## PAT scope mapping (operator helper text)

| PAT scope | Required for |
|---|---|
| `data.records:read` | `list_records`, `get_record`, `search_records` |
| `data.records:write` | `create_records`, `update_records`, `replace_records`, `delete_records`, `update_record`, `replace_record`, `delete_record`, `sync_csv` |
| `schema.bases:read` | `list_bases`, `list_tables`, `get_base` |
| `schema.bases:write` | `create_base`, `create_table`, `update_table`, `create_field`, `update_field`, `sync_csv` |
| `data.recordComments:read` | `list_record_comments` |
| `data.recordComments:write` | `create_record_comment`, `update_record_comment`, `delete_record_comment` |
| `webhook:manage` | `list_webhooks`, `create_webhook`, `delete_webhook`, `refresh_webhook`, `enable_webhook_notifications` |
| webhook data-type scopes | `list_webhook_payloads` |
| `workspacesAndBases:read` | `get_base`, `list_views`, `get_view`, `get_interface`, `list_block_installations`, `get_workspace` |
| none (`user.email:read` adds email) | `get_current_user` |

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] Runtime-only `record_id` / `field_id` / `comment_id` carry no `x-enum-from`.
- [x] `destructive: True` is set on exactly the capabilities listed in decision 4.
- [x] `macSecretBase64` is scrubbed from `create_webhook` and `list_webhooks`.
- [x] `pytest -x` clean.

## Known follow-ups

1. **OAuth2 path.** Airtable supports OAuth for multi-user grants and
   automatic base discovery. Deferred — would arrive as a parallel
   `FlowOAuth2` provider variant. PAT proves the surface first.
2. **Enterprise endpoints** (collaborator management, shares, SCIM, audit
   logs, eDiscovery, HyperDB) need Enterprise-only scopes and are out of scope.
3. **Auto-chunked batches.** Spec proposes exposing `max_per_call` as
   informational and auto-chunking client-side beyond 10. v0.1.0 hard-caps at
   10 and surfaces the BAD_REQUEST; chunking belongs in a later revision.
4. **Attachments by upload.** Airtable only accepts attachment URLs, not
   multipart uploads, so file ingress requires a sibling object-storage
   connector. Out of scope here.
