# Postman Connector — Target Schema Spec

Target `parameter_schema` for every Postman capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Provider spec: [`../../clawband/specs/connectors/postman.md`](../../clawband/specs/connectors/postman.md)
- Postman API reference: <https://learning.postman.com/docs/developer/postman-api/>
- API auth docs: <https://learning.postman.com/docs/developer/postman-api/authentication/>

## Design decisions (settled)

1. **API-key auth, no OAuth.** Postman exposes only `X-Api-Key`-style auth
   (`PMAK-...`). The credential field validates the format with the regex
   from the provider spec.
2. **No granular OAuth scopes — use role buckets.** Postman has no
   capability-scoped auth; an API key inherits whatever the operator can do.
   We surface three buckets to the permissioning layer:
   - `read` — every list/get capability plus `get_me`. Default scope.
   - `write` — create, update, fork, merge, transfer, comment, publish, run.
   - `admin` — deletes and access-role changes (`update_workspace_roles`,
     `update_collection_roles`, `transfer_workspace_to_team`).
   `capabilities._sync_scope_options` adds every capability to the scope
   option named by its `required_scopes`, so new capabilities can't be
   left out of the grant picker.
3. **Resolver-bound id selectors throughout.** `workspace_id`,
   `collection_uid`, `environment_uid`, `monitor_uid` all bind to their list
   capability via `x-enum-from`. `get_collection` additionally narrows the
   collection picker by the currently-picked `workspace_id` via
   `x-enum-from-args` and `x-enum-depends-on`.
4. **id vs uid distinction is honored.** Postman exposes UUIDs (`id`) and
   owner-prefixed UIDs (`uid`) on collections / environments / monitors. The
   Postman API expects `uid` on resource paths, so all post-list resolvers
   surface `uid` as the wire value while still showing `name` as the label.
5. **`workspace_id` vs `workspaceId` on the wire is normalized in the
   adapter.** Spec callers always use `workspace_id`; for `list_apis` the
   Postman API insists on `workspaceId`, so the schema exposes that exact
   name there. For `list_collections`, the schema accepts either
   `workspace` or `workspace_id` and the adapter forwards as the wire
   `workspace=` query param.
6. **Mutating capabilities set `destructive: True`.** The SDK prefixes
   their descriptions with the stop-and-confirm marker. Every non-read
   capability carries the flag.
7. **Collection v2.1 documents pass through as opaque objects.** The schema
   for `create_collection` / `update_collection` requires only the
   top-level `collection.info` shape; the rest of the recursive Postman
   Collection v2.1 schema is open. Malformed documents surface as
   `UPSTREAM_ERROR` carrying Postman's validator message.
8. **`get_environment` strips `value` from secret-typed entries.** Postman
   masks `type: "secret"` values on read for most plans, but the adapter
   applies `scrub.drop(v, ["value"])` defensively so a plan that returns
   the raw value can't escalate. The `key`, `type`, and `enabled` fields
   pass through.
9. **`get_me` filters to identity fields only.** The endpoint can return
   account-level flags (e.g. `teamId`, `roles`) that aren't load-bearing
   for the verify path; we project to `{id, username, email, fullName}`.
   Postman's `/me` does not echo the API key, so no `scrub.drop` is
   needed for the credential itself.
10. **Scrubbed fields.** Secret-typed variable `value`s are dropped from
    environment and workspace-global responses. Collection access key
    `token`s are masked with `scrub.mask` because they grant read access
    to a collection without an API key. `search_detected_secrets` masks
    `obfuscatedSecret` to its last 4 characters. `list_mock_call_logs` masks
    the values of `Authorization`, `Proxy-Authorization`, `X-Api-Key`,
    `Cookie` and `Set-Cookie` headers in logged requests and responses.
    `get_api` returns the full provider object unchanged because its shape
    varies by `include`.
11. **Request headers per product area.** API Builder calls send
    `Accept: application/vnd.api.v10+json`, which those endpoints require.
    This includes `list_apis`, `get_api` and API-level comment calls.
    Team, custom function, governance group, ruleset, and package updates
    send `Content-Type: application/merge-patch+json`. Team calls take
    `use_scim_ids` and send `identifierType: scim` when it is true.
12. **Async tasks are polled, not awaited.** API version publishing,
    schema sync, spec generation and sync, and Context Graph asks return a
    task or ask ID. Poll with `get_api_task`, `get_spec_task`, or
    `get_context_graph_ask`.

## Capability inventory (262 total)

Path segments built from params are percent-encoded and `.`/`..` are
rejected. Cursor-paginated lists take `cursor` and `limit` and return the
provider's `meta` (with `nextCursor`) when present.

### Identity, users, groups
- `postman.get_me` — `{}` — verify path
- `postman.list_users` — `{group_id?}` — resolver feed
- `postman.get_user` — `{user_id}`
- `postman.list_groups` — `{}` — resolver feed
- `postman.get_group` — `{group_id}`

### Workspaces
- `postman.list_workspaces` — `{type?, created_by?, include?, element_type?, element_id?, cursor?, limit?}`
- `postman.get_workspace` — `{workspace_id, include?}` (`include` is comma-separated: `scim`, `team`, `mocks:deactivated`)
- `postman.create_workspace` — `{name, type, description?}`
- `postman.update_workspace` — `{workspace_id, name?, type?, description?, about?}`
- `postman.delete_workspace` — `{workspace_id}` (admin)
- `postman.list_workspace_role_types` — `{}`
- `postman.get_workspace_roles` — `{workspace_id, include?}`
- `postman.update_workspace_roles` — `{workspace_id, roles, use_scim_ids?}` (admin, JSON Patch)
- `postman.list_workspace_activities` — `{workspace_id, user_id?, element_type?, cursor?, limit?}`
- `postman.get_workspace_global_variables` — `{workspace_id}` (secret values stripped)
- `postman.update_workspace_global_variables` — `{workspace_id, values}` (full replace, echo stripped)
- `postman.list_workspace_updates` / `get_workspace_update` / `create_workspace_update` / `update_workspace_update` / `delete_workspace_update`
- `postman.transfer_workspace_element` — `{workspace_id, element_id, element_type, target_workspace_id}`
- `postman.transfer_workspace_to_team` — `{workspace_id, source_team_id, destination_team_id}` (admin)
- `postman.get_workspace_tags` / `update_workspace_tags` — `{workspace_id, tags}`

### Collections
- `postman.list_collections` — `{workspace?, name?, limit?, offset?}`
- `postman.get_collection` — `{collection_uid, workspace_id?, model?}`
- `postman.create_collection` / `update_collection` (full PUT) / `patch_collection` (partial)
- `postman.delete_collection` — `{collection_uid}` (admin)
- `postman.fork_collection`, `list_collection_forks`, `list_forked_collections`
- `postman.merge_collection_fork` — async; poll `get_collection_merge_task`
- `postman.pull_collection_changes`, `get_collection_source_status`
- `postman.duplicate_collection` — async; poll `get_collection_duplicate_task`
- `postman.get_collection_update_task`
- `postman.get_collection_roles` / `update_collection_roles` (admin)
- `postman.get_collection_tags` / `update_collection_tags`
- `postman.list_collection_pull_requests`, `create_collection_pull_request`
- `postman.transfer_collection_folders` / `_requests` / `_responses` — copy or move items

### Collection items
- `postman.{create,get,update,delete}_collection_folder`
- `postman.{create,get,update,delete}_collection_request`
- `postman.{create,get,update,delete}_collection_response`

### Comments
- `postman.{list,create,update,delete}_{collection,folder,request,response}_comment(s)`
- `postman.resolve_comment_thread` — `{thread_id}`

### Environments
- `postman.list_environments`, `get_environment` (secret values stripped)
- `postman.create_environment`, `update_environment` (full PUT), `patch_environment` (JSON Patch)
- `postman.delete_environment` (admin)
- `postman.list_environment_forks`, `fork_environment`, `merge_environment_fork`, `pull_environment`

### APIs (API Builder)
- `postman.list_apis` — `{workspaceId, created_by?, description?, cursor?, limit?}` — note camelCase `workspaceId`
- `postman.get_api` — `{api_id, include?}`
- `postman.create_api`, `update_api`, `delete_api` (admin)
- `postman.{list,get,create,update,delete}_api_version(s)` — `create_api_version` is async
- `postman.create_api_schema`, `get_api_schema` — `{api_id, schema_id, version_id?, bundled?}`
- `postman.list_api_schema_files`, `get_api_schema_file`, `put_api_schema_file`, `delete_api_schema_file` (admin) — `file_path` is percent-encoded, so `dir/a.json` stays one segment
- `postman.add_api_collection` — `{api_id, operation_type, collection_uid? | collection? | name?, options?}`
- `postman.get_api_collection`, `sync_api_collection_with_schema` (async)
- `postman.get_api_task` — `{api_id, task_id}`
- `postman.{list,create,update,delete}_api_comment(s)` and `_api_collection_comment(s)`
- `postman.get_api_tags` / `update_api_tags`
- `postman.migrate_api_to_spec_hub` — exactly one of `workspace_id` or `new_workspace_name` (+ `git_path`)
- `postman.get_api_spec_migration`

### Spec Hub
- `postman.list_specs` — `{workspace_id, cursor?, limit?}`
- `postman.create_spec`, `get_spec`, `update_spec` (rename), `delete_spec` (admin)
- `postman.get_spec_definition`
- `postman.list_spec_files`, `get_spec_file`, `create_spec_file`, `delete_spec_file` (admin)
- `postman.update_spec_file` — exactly one of `name`, `type`, `content`
- `postman.list_spec_version_tags`, `create_spec_version_tag`, `get_spec_version_tag`
- `postman.list_spec_generated_collections`, `update_spec_sync_options`
- `postman.sync_spec_with_collection`, `sync_collection_with_spec` (async)
- `postman.generate_spec_from_collection` (async), `list_collection_generated_specs`
- `postman.generate_collection_from_spec` — `{spec_id, name, options?}` (async)
- `postman.get_spec_task` — `{element_type: collections|specs, element_id, task_id}`

### Collection documentation
- `postman.publish_collection_documentation` — `{collection_uid, custom_color, customization, environment_uid?, documentation_layout?}`
- `postman.unpublish_collection_documentation`

### Teams (organizations)
- `postman.list_teams`, `get_team`, `get_team_settings`, `list_team_access_requests`
- `postman.create_team`, `update_team`, `update_team_settings` (admin)
- `postman.create_team_access_request`, `respond_team_access_request` (admin)
- `postman.update_team_member_roles` — `{team_id, add?, remove?}` (admin)
- `postman.remove_team_members` — `{team_id, entities}` (admin)

### Billing
- `postman.list_billing_accounts`, `list_account_invoices` — `{account_id, status?}`

### Secret scanner
- `postman.search_detected_secrets` — filters in the body; `obfuscatedSecret` masked
- `postman.list_detected_secret_locations`, `list_secret_types`
- `postman.update_detected_secret_resolution` — `{secret_id, workspace_id, resolution}`

### API Catalog
- `postman.list_catalog_services`, `get_catalog_service` — need `system_environment_id`
- `postman.list_catalog_service_{ci_runs,monitor_runs,endpoints,spec_lints}`
- `postman.list_discovered_services`, `get_discovered_service`, `add_discovered_services` (max 20)
- `postman.{list,get,create,update}_system_environment(s)`
- `postman.{list,add,remove}_system_environment_associations` — `environment_uids` (remove is admin)

### API governance
- `postman.{list,get,create,update,delete}_custom_function(s)`
- `postman.{list,create,update,delete}_governance_group(s)`
- `postman.list_governance_group_workspaces`, `update_governance_group_workspaces`, `list_governance_group_assignments`
- `postman.{list,get,create,update,delete}_ruleset(s)`, `list_ruleset_assignments`
- `postman.assign_ruleset`, `unassign_ruleset` — `{ruleset_id, governance_group_id}`

### Components
- `postman.list_components`, `get_component`, `create_component`, `update_component`
- `postman.get_component_draft`, `update_component_draft`
- `postman.list_component_versions`, `get_component_version`, `create_component_version` (publishes the draft)

### Packages
- `postman.{list,get,create,update,delete}_package(s)`

### SDKs
- `postman.list_sdks`, `get_sdk`, `create_sdk` (async), `delete_sdk` (admin)
- `postman.get_sdk_download_url` — short-lived signed zip URL
- `postman.{list,get,create,update}_sdk_git_connection(s)`, `list_sdk_git_connection_pull_requests`

### Private API Network
- `postman.list_private_network_workspaces` — name, summary, creator and date filters; offset paging
- `postman.add_private_network_workspace` — `{workspace_id}` (admin)
- `postman.list_private_network_requests` — `{type?, status?, ...}`
- `postman.respond_private_network_request`, `remove_private_network_workspace` (admin)

### Context Graph, audit, search, analytics
- `postman.ask_context_graph` (async), `get_context_graph_ask`
- `postman.list_audit_actions`
- `postman.list_audit_logs` — `{user_id?, action?, since?, until?, limit?, cursor?, order_by?}`; `nextCursor` returned as `meta.nextCursor`
- `postman.search_resources` — `{element_type, q?, ownership?, filters?}`; `filters` is wrapped in `$and`
- `postman.get_analytics` — `{resource, metrics, ...filters}`, `get_analytics_metadata`

### Monitors
- `postman.list_monitors` — `{workspace?, owner?, active?, collection_uid?, environment_uid?, cursor?, limit?}`
- `postman.get_monitor`, `create_monitor`, `update_monitor`, `delete_monitor` (admin)
- `postman.run_monitor` — `{monitor_uid, async?}`
- `postman.list_runner_instances`, `get_runner_metrics` — private runners

### Mocks
- `postman.list_mocks` — `{workspace?, team_id?}`
- `postman.get_mock`, `create_mock`, `update_mock`, `delete_mock` (admin)
- `postman.publish_mock`, `unpublish_mock`
- `postman.list_mock_call_logs` — filters for time, status, method, path; credential header values masked
- `postman.{list,get,create,update,delete}_mock_server_response(s)`

### Pull requests
- `postman.get_pull_request`, `update_pull_request`, `review_pull_request`

### Webhooks
- `postman.create_webhook` — `{workspace_id, name, collection_uid, environment_uid?}`

### Collection access keys
- `postman.list_collection_access_keys` — token masked to its last 4 characters
- `postman.delete_collection_access_key` (admin)

### Tags
- `postman.list_tagged_entities` — `{slug, entity_type?, cursor?, limit?}` (Enterprise)

## Error mapping

The default `HTTPClient` status-code mapping applies (401/403 →
`INVALID_TOKEN`, 404 → `NOT_FOUND`, 429 → `RATE_LIMITED`, 4xx → `BAD_REQUEST`,
5xx/network → `UPSTREAM_ERROR` retryable). Postman returns plain-text
validator messages for malformed Collection v2.1 documents; those surface
as `BAD_REQUEST` via the shared client's 4xx handling.

## Open gaps left in the connector

- **Excluded:** SCIM endpoints (need a separate SCIM API key), OAuth 2.0
  token endpoints (a different auth flow), partner workspace invitations
  (`POST /invitations`, Partner programme only), and deprecated endpoints
  (`/collections/merge`, collection transformations, `/import/openapi`,
  `/security/api-validation`, Postbot tool generation, and
  `PUT /network/private/workspace/{workspaceId}`).
- **Plan-gated endpoints are included.** Enterprise or organization-only
  endpoints (teams, API Catalog, governance, tagged entities, SDK Git
  connections) use the same API key and return 403 on plans without them.
- **Secret-value behavior on `get_environment` is paid-plan-dependent.**
  The adapter scrubs defensively; if a plan returns raw secret values for
  some reason, the connector still won't surface them.
