# Sentry Connector — Target Schema Spec

Target `parameter_schema` for every Sentry capability, applying the
conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`clawband/specs/connectors/sentry.md`](../../clawband/specs/connectors/sentry.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://docs.sentry.io/api/>

## Design decisions (settled)

1. **Auth shape:** `{"auth_token": "<token>", "organization_slug": "<slug>"}`.
   Both fields are `APIKeyFields` in the provider config — neither is a
   per-call parameter. `auth_token` is sent as
   `Authorization: Bearer <auth_token>`. `organization_slug` is interpolated
   into every URL path. Sentry SaaS only (v1); self-hosted requires an
   additional `base_url` field deferred to v2.
2. **`project_slug` resolver-binds to `sentry.list_projects`** with
   `x-enum-value-path: $.projects[*].slug` and
   `x-enum-label-path: $.projects[*].name`. Pinned via allowlist where
   operators want to scope an agent to a single project.
3. **`issue_id` is runtime.** Comes from `sentry.list_issues` /
   `sentry.search_events`. No resolver binding — Sentry has no "list all
   issues across org" endpoint that's policy-meaningful.
4. **`event_id` is runtime.** Surfaced by `sentry.list_issue_events`.
5. **Search syntax is opaque.** `query` parameters on `list_issues`,
   `list_releases`, and `search_events` accept Sentry's native search
   string (`is:unresolved level:error project:web-frontend`). We pass it
   through unparsed; capability descriptions point operators at Sentry's
   docs.
6. **`update_issue` is the single write surface for issue status.**
   Per the spec's open question, we keep `resolve` / `ignore` / `archive`
   / reassign as one capability and let operators allowlist via the
   `status` enum and `assignedTo` constraints. Splitting can come later
   without breaking compat.
7. **Destructive ops require `confirm: true`.** `sentry.delete_issue`
   takes a required `confirm` boolean (`enum: [true, false]`). The
   adapter raises `BAD_REQUEST` if `confirm` is not literally `True`.
8. **Pagination is cursor-based.** Sentry returns RFC 5988 `Link`
   headers (`rel="next"; results="true|false"`). The adapter parses
   `Link`, surfaces `next_cursor`, and accepts `cursor` on every paged
   capability. Callers don't see the header.
9. **`sentry.search_events` is the only capability whose payload is the
   raw provider envelope** (`{"data": [...], "meta": {...}}`). Discover
   results are arbitrary user-chosen fields — there's nothing meaningful
   to project. Other capabilities project to a stable subset.

10. **Path segments are percent-encoded.** Every value interpolated into
    a URL path goes through `_seg`, which encodes `/`, `?`, `#` and other
    reserved characters and rejects empty, `.` and `..` segments. Params
    can never change the host or escape the `/api/0` prefix.
11. **Scopes stay advisory.** `required_scopes` stays empty because the
    platform does not mint Sentry tokens; the token owner picks scopes
    when creating the User Auth Token. The catalog below lists the least
    privileged Sentry scope each capability needs so operators can create
    a token that matches the capabilities they grant.
12. **Bulk mutations need explicit IDs.** `bulk_update_issues`,
    `bulk_delete_issues`, `bulk_update_detectors`, `bulk_delete_detectors`,
    `bulk_update_workflows` and `bulk_delete_workflows` require a list of
    1 to 100 IDs. The query-driven form of these endpoints, which can
    touch every matching row in the organization, is not exposed.
13. **Pagination on newer endpoints.** List capabilities return
    `{<items>: [...], "next_cursor": ...}`. Endpoints that wrap rows in
    a `{"data": [...]}` envelope (replays, flag logs, deletion jobs) are
    unwrapped to the same shape.
14. **Custom integrations are pinned to the organization.**
    `/sentry-apps/{slug}/` is not organization scoped, so
    `get_sentry_app`, `update_sentry_app` and `delete_sentry_app` first
    read the app and return `NOT_FOUND` unless its `owner` slug or ID
    matches `organization_slug`. A token that belongs to several
    organizations cannot reach another organization's apps.
15. **Boolean query flags are sent as the strings Sentry checks.**
    `get_release` sends `health=1` and `adoptionStages=1`, and
    `list_detectors` sends `enabled=true|false`. Python booleans are never
    put in a query string.
16. **`update_issue` and `add_issue_comment` are destructive.** Both
    change issue state that other people see, so they carry
    `destructive: true` like every other write. Grants made before this
    flag existed are now gated as destructive writes.

## Response scrubbing

| Capability | Scrub | Why |
|---|---|---|
| `sentry.list_alert_rules` | drop `actions` | Issue-alert rule action configs can contain provider integration tokens (Slack webhook URLs, PagerDuty integration keys in legacy installs). The rule name + trigger conditions are the actionable signal for an agent; the wire credentials are not. |
| `sentry.get_project`, `create_project`, `update_project`, `add_project_team`, `remove_project_team` | drop `securityToken`, `plugins` | The security token authenticates inbound CSP and security reports; legacy plugin options can hold third-party credentials. |
| `sentry.list_project_keys`, `get_project_key`, `create_project_key`, `update_project_key`, `list_organization_project_keys` | drop `secret`, `dsn.secret` | The secret half of a DSN is a credential. The public DSN is what SDKs need and is kept. |
| `sentry.list_service_hooks`, `get_service_hook`, `create_service_hook`, `update_service_hook` | drop `secret` | The hook's HMAC signing secret. |
| `sentry.list_integrations`, `get_integration`, `get_issue_integration_config` | drop `configData`, `configOrganization` | Saved integration settings, which include API keys or webhook secrets for some providers. |
| `sentry.list_sentry_apps`, `get_sentry_app`, `update_sentry_app` | drop `clientSecret`, `webhookHeaders` | OAuth client secret of the custom integration and any auth headers sent with its webhooks. |
| `sentry.list_symbol_sources`, `create_symbol_source`, `update_symbol_source` | drop `password`, `secret_key`, `private_key`, `client_secret` | Storage credentials for symbol servers. Sentry masks them, and the connector drops the fields anyway. |
| `sentry.list_data_forwarders`, `create_data_forwarder`, `update_data_forwarder` | drop `write_key`, `secret_key`, `token` from `config` and from each `projectConfigs[]` `overrides` and `effectiveConfig` | Destination credentials for Segment, SQS and Splunk. |

All other capabilities return resource metadata (project slugs, issue
titles, event payloads, release versions) — the data the agent is being
granted access to. Sentry does not echo the caller's auth token in any
documented response shape, so the canonical Toggl-style `/me` scrub does
not apply here.

## Per-capability target schemas

### `sentry.list_projects`

```python
{
    "type": "object",
    "properties": {
        "query": {"type": "string"},
    },
}
```

Source for `project_slug`.

### `sentry.list_teams`

```python
{"type": "object", "properties": {}}
```

### `sentry.list_organization_members`

```python
{
    "type": "object",
    "properties": {
        "query": {"type": "string"},
    },
}
```

### `sentry.list_issues`

```python
{
    "type": "object",
    "properties": {
        "project_slug": _project_slug_prop(),
        "query": {"type": "string", "default": "is:unresolved"},
        "statsPeriod": {"type": "string", "enum": _STATS_PERIOD_ENUM, "default": "24h"},
        "sort": {"type": "string", "enum": [...], "default": "date"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
        "cursor": {"type": "string"},
    },
    "required": ["project_slug"],
}
```

### `sentry.get_issue` / `sentry.list_issue_events` / `sentry.update_issue` / `sentry.add_issue_comment`

All keyed on `issue_id` (runtime). `update_issue` accepts any subset of
`status`, `assignedTo`, `isBookmarked`, `isSubscribed`, `isPublic`;
adapter requires at least one.

### `sentry.delete_issue`

```python
{
    "type": "object",
    "properties": {
        "issue_id": {"type": "string"},
        "confirm": _CONFIRM_PROP,
    },
    "required": ["issue_id", "confirm"],
}
```

### `sentry.get_event`

```python
{
    "type": "object",
    "properties": {
        "project_slug": _project_slug_prop(),
        "event_id": {"type": "string"},
    },
    "required": ["project_slug", "event_id"],
}
```

### `sentry.list_releases` / `sentry.get_release`

`list_releases` optionally filters by `project` (slug). `get_release`
requires `version`.

### `sentry.list_alert_rules` / `sentry.list_environments`

Both require `project_slug`. `list_alert_rules` drops the `actions`
array from each rule (see scrubbing table above).

### `sentry.search_events`

```python
{
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "field": {"type": "array", "items": {"type": "string"}},
        "project": {"type": "array", "items": {"type": "string"}},
        "statsPeriod": {"type": "string", "enum": _STATS_PERIOD_ENUM, "default": "24h"},
        "sort": {"type": "string"},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
    },
}
```

## Capability catalog

Generated from the adapter: method and path are what each capability
sends (`{...}` marks a parameter). Token scope is the least privileged
Sentry scope that the API reference documents for that endpoint.

| Capability | Method | Path | Destructive | Token scope |
|---|---|---|---|---|
| `sentry.list_projects` | GET | `/organizations/{org}/projects/` |  | `org:read` |
| `sentry.list_teams` | GET | `/organizations/{org}/teams/` |  | `org:read` |
| `sentry.list_organization_members` | GET | `/organizations/{org}/members/` |  | `member:read` |
| `sentry.list_issues` | GET | `/projects/{org}/{project_slug}/issues/` |  | `event:read` |
| `sentry.get_issue` | GET | `/organizations/{org}/issues/{issue_id}/` |  | `event:read` |
| `sentry.list_issue_events` | GET | `/organizations/{org}/issues/{issue_id}/events/` |  | `event:read` |
| `sentry.get_event` | GET | `/projects/{org}/{project_slug}/events/{event_id}/` |  | `project:read` |
| `sentry.update_issue` | PUT | `/organizations/{org}/issues/{issue_id}/` | yes | `event:write` |
| `sentry.delete_issue` | DELETE | `/organizations/{org}/issues/{issue_id}/` | yes | `event:admin` |
| `sentry.add_issue_comment` | POST | `/organizations/{org}/issues/{issue_id}/comments/` | yes | `event:write` |
| `sentry.list_releases` | GET | `/organizations/{org}/releases/` |  | `project:read` |
| `sentry.get_release` | GET | `/organizations/{org}/releases/{version}/` |  | `project:read` |
| `sentry.list_alert_rules` | GET | `/projects/{org}/{project_slug}/rules/` |  | `project:read` |
| `sentry.list_environments` | GET | `/projects/{org}/{project_slug}/environments/` |  | `project:read` |
| `sentry.list_release_deploys` | GET | `/organizations/{org}/releases/{version}/deploys/` |  | `project:read` |
| `sentry.list_monitors` | GET | `/organizations/{org}/monitors/` |  | `alerts:read` |
| `sentry.list_dashboards` | GET | `/organizations/{org}/dashboards/` |  | `org:read` |
| `sentry.search_events` | GET | `/organizations/{org}/events/` |  | `org:read` |
| `sentry.list_organizations` | GET | `/organizations/` |  | `org:read` |
| `sentry.get_organization` | GET | `/organizations/{org}/` |  | `org:read` |
| `sentry.update_organization` | PUT | `/organizations/{org}/` | yes | `org:write` |
| `sentry.resolve_short_id` | GET | `/organizations/{org}/shortids/{short_id}/` |  | `event:read` |
| `sentry.resolve_event_id` | GET | `/organizations/{org}/eventids/{event_id}/` |  | `org:read` |
| `sentry.get_organization_stats` | GET | `/organizations/{org}/stats_v2/` |  | `org:read` |
| `sentry.get_organization_stats_summary` | GET | `/organizations/{org}/stats-summary/` |  | `org:read` |
| `sentry.list_repositories` | GET | `/organizations/{org}/repos/` |  | `org:read` |
| `sentry.list_repository_commits` | GET | `/organizations/{org}/repos/{repo_id}/commits/` |  | `org:read` |
| `sentry.list_organization_project_keys` | GET | `/organizations/{org}/project-keys/` |  | `org:read` |
| `sentry.list_organization_environments` | GET | `/organizations/{org}/environments/` |  | `org:read` |
| `sentry.list_relay_usage` | GET | `/organizations/{org}/relay_usage/` |  | `org:read` |
| `sentry.get_organization_member` | GET | `/organizations/{org}/members/{member_id}/` |  | `member:read` |
| `sentry.add_organization_member` | POST | `/organizations/{org}/members/` | yes | `member:write` |
| `sentry.update_organization_member` | PUT | `/organizations/{org}/members/{member_id}/` | yes | `member:write` |
| `sentry.delete_organization_member` | DELETE | `/organizations/{org}/members/{member_id}/` | yes | `member:read` |
| `sentry.add_member_to_team` | POST | `/organizations/{org}/members/{member_id}/teams/{team_slug}/` | yes | `org:read` |
| `sentry.update_member_team_role` | PUT | `/organizations/{org}/members/{member_id}/teams/{team_slug}/` | yes | `member:read` |
| `sentry.remove_member_from_team` | DELETE | `/organizations/{org}/members/{member_id}/teams/{team_slug}/` | yes | `org:read` |
| `sentry.get_team` | GET | `/teams/{org}/{team_slug}/` |  | `team:read` |
| `sentry.create_team` | POST | `/organizations/{org}/teams/` | yes | `org:write` |
| `sentry.update_team` | PUT | `/teams/{org}/{team_slug}/` | yes | `team:write` |
| `sentry.delete_team` | DELETE | `/teams/{org}/{team_slug}/` | yes | `team:admin` |
| `sentry.list_team_members` | GET | `/teams/{org}/{team_slug}/members/` |  | `team:read` |
| `sentry.list_team_projects` | GET | `/teams/{org}/{team_slug}/projects/` |  | `project:read` |
| `sentry.list_user_teams` | GET | `/organizations/{org}/user-teams/` |  | `org:read` |
| `sentry.get_project` | GET | `/projects/{org}/{project_slug}/` |  | `project:read` |
| `sentry.create_project` | POST | `/organizations/{org}/projects/`; `/teams/{org}/{team_slug}/projects/` when `team_slug` is set | yes | `project:read` without a team, `project:write` with `team_slug`; `org:write` when member project creation is disabled |
| `sentry.update_project` | PUT | `/projects/{org}/{project_slug}/` | yes | `project:read` |
| `sentry.delete_project` | DELETE | `/projects/{org}/{project_slug}/` | yes | `project:admin` |
| `sentry.list_project_keys` | GET | `/projects/{org}/{project_slug}/keys/` |  | `project:read` |
| `sentry.get_project_key` | GET | `/projects/{org}/{project_slug}/keys/{key_id}/` |  | `project:read` |
| `sentry.create_project_key` | POST | `/projects/{org}/{project_slug}/keys/` | yes | `project:write` |
| `sentry.update_project_key` | PUT | `/projects/{org}/{project_slug}/keys/{key_id}/` | yes | `project:write` |
| `sentry.delete_project_key` | DELETE | `/projects/{org}/{project_slug}/keys/{key_id}/` | yes | `project:admin` |
| `sentry.list_project_members` | GET | `/projects/{org}/{project_slug}/members/` |  | `project:read` |
| `sentry.list_project_users` | GET | `/projects/{org}/{project_slug}/users/` |  | `project:read` |
| `sentry.list_project_teams` | GET | `/projects/{org}/{project_slug}/teams/` |  | `project:read` |
| `sentry.add_project_team` | POST | `/projects/{org}/{project_slug}/teams/{team_slug}/` | yes | `project:write` |
| `sentry.remove_project_team` | DELETE | `/projects/{org}/{project_slug}/teams/{team_slug}/` | yes | `project:write` |
| `sentry.list_service_hooks` | GET | `/projects/{org}/{project_slug}/hooks/` |  | `project:read` |
| `sentry.get_service_hook` | GET | `/projects/{org}/{project_slug}/hooks/{hook_id}/` |  | `project:read` |
| `sentry.create_service_hook` | POST | `/projects/{org}/{project_slug}/hooks/` | yes | `project:write` |
| `sentry.update_service_hook` | PUT | `/projects/{org}/{project_slug}/hooks/{hook_id}/` | yes | `project:write` |
| `sentry.delete_service_hook` | DELETE | `/projects/{org}/{project_slug}/hooks/{hook_id}/` | yes | `project:admin` |
| `sentry.list_project_filters` | GET | `/projects/{org}/{project_slug}/filters/` |  | `project:read` |
| `sentry.update_project_filter` | PUT | `/projects/{org}/{project_slug}/filters/browser-extensions/` | yes | `project:write` |
| `sentry.get_project_ownership` | GET | `/projects/{org}/{project_slug}/ownership/` |  | `project:read` |
| `sentry.update_project_ownership` | PUT | `/projects/{org}/{project_slug}/ownership/` | yes | `project:read` |
| `sentry.get_project_environment` | GET | `/projects/{org}/{project_slug}/environments/{environment}/` |  | `project:read` |
| `sentry.update_project_environment` | PUT | `/projects/{org}/{project_slug}/environments/{environment}/` | yes | `project:write` |
| `sentry.list_user_feedback` | GET | `/projects/{org}/{project_slug}/user-feedback/` |  | `project:read` |
| `sentry.list_project_tag_values` | GET | `/projects/{org}/{project_slug}/tags/{key}/values/` |  | `project:read` |
| `sentry.list_project_debug_files` | GET | `/projects/{org}/{project_slug}/files/dsyms/` |  | `project:read` |
| `sentry.list_project_repositories` | GET | `/projects/{org}/{project_slug}/repo/` |  | `project:read` |
| `sentry.list_project_releases` | GET | `/projects/{org}/{project_slug}/releases/` |  | `project:read` |
| `sentry.get_project_stats` | GET | `/projects/{org}/{project_slug}/stats/` |  | `project:read` |
| `sentry.list_organization_issues` | GET | `/organizations/{org}/issues/` |  | `event:read` |
| `sentry.bulk_update_issues` | PUT | `/organizations/{org}/issues/` | yes | `event:write` |
| `sentry.bulk_delete_issues` | DELETE | `/organizations/{org}/issues/` | yes | `event:admin` |
| `sentry.get_issue_event` | GET | `/organizations/{org}/issues/{issue_id}/events/latest/` |  | `event:read` |
| `sentry.list_issue_hashes` | GET | `/organizations/{org}/issues/{issue_id}/hashes/` |  | `event:read` |
| `sentry.get_issue_tag` | GET | `/organizations/{org}/issues/{issue_id}/tags/{key}/` |  | `event:read` |
| `sentry.list_issue_tag_values` | GET | `/organizations/{org}/issues/{issue_id}/tags/{key}/values/` |  | `event:read` |
| `sentry.list_issue_external_issues` | GET | `/organizations/{org}/issues/{issue_id}/external-issues/` |  | `event:read` |
| `sentry.get_issue_autofix` | GET | `/organizations/{org}/issues/{issue_id}/autofix/` |  | `event:read` |
| `sentry.start_issue_autofix` | POST | `/organizations/{org}/issues/{issue_id}/autofix/` | yes | `event:write` |
| `sentry.list_project_events` | GET | `/projects/{org}/{project_slug}/events/` |  | `project:read` |
| `sentry.list_event_attachments` | GET | `/projects/{org}/{project_slug}/events/{event_id}/attachments/` |  | `project:read` |
| `sentry.get_event_attachment` | GET | `/projects/{org}/{project_slug}/events/{event_id}/attachments/{attachment_id}/` |  | `project:read` |
| `sentry.get_event_source_map_debug` | GET | `/projects/{org}/{project_slug}/events/{event_id}/source-map-debug/` |  | `project:read` |
| `sentry.create_release` | POST | `/organizations/{org}/releases/` | yes | `org:ci` |
| `sentry.update_release` | PUT | `/organizations/{org}/releases/{version}/` | yes | `org:ci` |
| `sentry.delete_release` | DELETE | `/organizations/{org}/releases/{version}/` | yes | `project:releases` |
| `sentry.create_release_deploy` | POST | `/organizations/{org}/releases/{version}/deploys/` | yes | `org:ci` |
| `sentry.list_release_commits` | GET | `/organizations/{org}/releases/{version}/commits/` |  | `project:read` |
| `sentry.list_release_commit_files` | GET | `/organizations/{org}/releases/{version}/commitfiles/` |  | `project:releases` |
| `sentry.list_release_files` | GET | `/organizations/{org}/releases/{version}/files/` |  | `project:read` |
| `sentry.get_release_file` | GET | `/organizations/{org}/releases/{version}/files/{file_id}/` |  | `project:read` |
| `sentry.update_release_file` | PUT | `/organizations/{org}/releases/{version}/files/{file_id}/` | yes | `org:ci` |
| `sentry.delete_release_file` | DELETE | `/organizations/{org}/releases/{version}/files/{file_id}/` | yes | `project:releases` |
| `sentry.list_release_threshold_statuses` | GET | `/organizations/{org}/release-threshold-statuses/` |  | `project:read` |
| `sentry.get_sessions` | GET | `/organizations/{org}/sessions/` |  | `org:read` |
| `sentry.get_release_setup_completion` | GET | `/projects/{org}/{project_slug}/releases/completion/` |  | `project:read` |
| `sentry.get_monitor` | GET | `/organizations/{org}/monitors/{monitor_slug}/` |  | `alerts:read` |
| `sentry.create_monitor` | POST | `/organizations/{org}/monitors/` | yes | `org:read` |
| `sentry.update_monitor` | PUT | `/organizations/{org}/monitors/{monitor_slug}/` | yes | `alerts:write` |
| `sentry.delete_monitor` | DELETE | `/organizations/{org}/monitors/{monitor_slug}/` | yes | `alerts:write` |
| `sentry.list_monitor_checkins` | GET | `/organizations/{org}/monitors/{monitor_slug}/checkins/` |  | `alerts:read` |
| `sentry.get_dashboard` | GET | `/organizations/{org}/dashboards/{dashboard_id}/` |  | `org:read` |
| `sentry.create_dashboard` | POST | `/organizations/{org}/dashboards/` | yes | `org:read` |
| `sentry.update_dashboard` | PUT | `/organizations/{org}/dashboards/{dashboard_id}/` | yes | `org:read` |
| `sentry.delete_dashboard` | DELETE | `/organizations/{org}/dashboards/{dashboard_id}/` | yes | `org:read` |
| `sentry.list_saved_queries` | GET | `/organizations/{org}/discover/saved/` |  | `org:read` |
| `sentry.get_saved_query` | GET | `/organizations/{org}/discover/saved/{query_id}/` |  | `org:read` |
| `sentry.create_saved_query` | POST | `/organizations/{org}/discover/saved/` | yes | `org:read` |
| `sentry.update_saved_query` | PUT | `/organizations/{org}/discover/saved/{query_id}/` | yes | `org:read` |
| `sentry.delete_saved_query` | DELETE | `/organizations/{org}/discover/saved/{query_id}/` | yes | `org:read` |
| `sentry.list_organization_tags` | GET | `/organizations/{org}/tags/` |  | `org:read` |
| `sentry.get_trace` | GET | `/organizations/{org}/trace/{trace_id}/` |  | `org:read` |
| `sentry.get_trace_meta` | GET | `/organizations/{org}/trace-meta/{trace_id}/` |  | `org:read` |
| `sentry.get_events_timeseries` | GET | `/organizations/{org}/events-timeseries/` |  | `org:read` |
| `sentry.list_trace_item_attributes` | GET | `/organizations/{org}/trace-items/attributes/` |  | `org:read` |
| `sentry.list_replays` | GET | `/organizations/{org}/replays/` |  | `org:read` |
| `sentry.get_replay` | GET | `/organizations/{org}/replays/{replay_id}/` |  | `org:read` |
| `sentry.get_replay_count` | GET | `/organizations/{org}/replay-count/` |  | `org:read` |
| `sentry.list_replay_selectors` | GET | `/organizations/{org}/replay-selectors/` |  | `org:read` |
| `sentry.list_replay_clicks` | GET | `/projects/{org}/{project_slug}/replays/{replay_id}/clicks/` |  | `project:read` |
| `sentry.list_replay_viewers` | GET | `/projects/{org}/{project_slug}/replays/{replay_id}/viewed-by/` |  | `event:read` |
| `sentry.delete_replay` | DELETE | `/projects/{org}/{project_slug}/replays/{replay_id}/` | yes | `project:write` |
| `sentry.list_replay_deletion_jobs` | GET | `/projects/{org}/{project_slug}/replays/jobs/delete/` |  | `project:write` |
| `sentry.get_replay_deletion_job` | GET | `/projects/{org}/{project_slug}/replays/jobs/delete/{job_id}/` |  | `project:write` |
| `sentry.create_replay_deletion_job` | POST | `/projects/{org}/{project_slug}/replays/jobs/delete/` | yes | `project:write` |
| `sentry.list_integrations` | GET | `/organizations/{org}/integrations/` |  | `org:read` |
| `sentry.get_integration` | GET | `/organizations/{org}/integrations/{integration_id}/` |  | `org:read` |
| `sentry.delete_integration` | DELETE | `/organizations/{org}/integrations/{integration_id}/` | yes | `org:admin` |
| `sentry.list_integration_repositories` | GET | `/organizations/{org}/integrations/{integration_id}/repos/` |  | `org:read` |
| `sentry.list_integration_channels` | GET | `/organizations/{org}/integrations/{integration_id}/channels/` |  | `org:read` |
| `sentry.validate_integration_channel` | GET | `/organizations/{org}/integrations/{integration_id}/channel-validate/` |  | `org:read` |
| `sentry.list_integration_providers` | GET | `/organizations/{org}/config/integrations/` |  | `org:read` |
| `sentry.list_sentry_apps` | GET | `/organizations/{org}/sentry-apps/` |  | `org:read` |
| `sentry.list_sentry_app_installations` | GET | `/organizations/{org}/sentry-app-installations/` |  | `org:read` |
| `sentry.list_sentry_app_components` | GET | `/organizations/{org}/sentry-app-components/` |  | `org:read` |
| `sentry.list_code_mappings` | GET | `/organizations/{org}/code-mappings/` |  | `org:read` |
| `sentry.create_code_mapping` | POST | `/organizations/{org}/code-mappings/` | yes | `org:read` |
| `sentry.update_code_mapping` | PUT | `/organizations/{org}/code-mappings/{config_id}/` | yes | `org:read` |
| `sentry.delete_code_mapping` | DELETE | `/organizations/{org}/code-mappings/{config_id}/` | yes | `org:admin` |
| `sentry.list_codeowners_associations` | GET | `/organizations/{org}/codeowners-associations/` |  | `org:read` |
| `sentry.create_external_user` | POST | `/organizations/{org}/external-users/` | yes | `org:write` |
| `sentry.update_external_user` | PUT | `/organizations/{org}/external-users/7/` | yes | `org:write` |
| `sentry.delete_external_user` | DELETE | `/organizations/{org}/external-users/7/` | yes | `org:write` |
| `sentry.create_external_team` | POST | `/teams/{org}/{team_slug}/external-teams/` | yes | `team:write` |
| `sentry.update_external_team` | PUT | `/teams/{org}/{team_slug}/external-teams/{external_team_id}/` | yes | `team:write` |
| `sentry.delete_external_team` | DELETE | `/teams/{org}/{team_slug}/external-teams/{external_team_id}/` | yes | `team:admin` |
| `sentry.link_project_repository` | POST | `/projects/{org}/{project_slug}/repo/` | yes | `project:write` |
| `sentry.get_stacktrace_link` | GET | `/projects/{org}/{project_slug}/stacktrace-link/` |  | `project:read` |
| `sentry.list_issue_integrations` | GET | `/organizations/{org}/issues/{issue_id}/integrations/` |  | `event:read` |
| `sentry.get_issue_integration_config` | GET | `/organizations/{org}/issues/{issue_id}/integrations/{integration_id}/` |  | `event:read` |
| `sentry.create_external_issue` | POST | `/organizations/{org}/issues/{issue_id}/integrations/{integration_id}/` | yes | `event:write` |
| `sentry.link_external_issue` | PUT | `/organizations/{org}/issues/{issue_id}/integrations/{integration_id}/` | yes | `event:write` |
| `sentry.unlink_external_issue` | DELETE | `/organizations/{org}/issues/{issue_id}/integrations/{integration_id}/` | yes | `event:write` |
| `sentry.list_detectors` | GET | `/organizations/{org}/detectors/` |  | `alerts:read` |
| `sentry.get_detector` | GET | `/organizations/{org}/detectors/{detector_id}/` |  | `alerts:read` |
| `sentry.create_detector` | POST | `/organizations/{org}/projects/{project_slug}/detectors/` | yes | `alerts:write` |
| `sentry.update_detector` | PUT | `/organizations/{org}/detectors/{detector_id}/` | yes | `org:read` |
| `sentry.delete_detector` | DELETE | `/organizations/{org}/detectors/{detector_id}/` | yes | `org:read` |
| `sentry.bulk_update_detectors` | PUT | `/organizations/{org}/detectors/` | yes | `org:read` |
| `sentry.bulk_delete_detectors` | DELETE | `/organizations/{org}/detectors/` | yes | `org:read` |
| `sentry.list_workflows` | GET | `/organizations/{org}/workflows/` |  | `alerts:read` |
| `sentry.get_workflow` | GET | `/organizations/{org}/workflows/{workflow_id}/` |  | `alerts:read` |
| `sentry.create_workflow` | POST | `/organizations/{org}/workflows/` | yes | `org:read` |
| `sentry.update_workflow` | PUT | `/organizations/{org}/workflows/{workflow_id}/` | yes | `org:read` |
| `sentry.delete_workflow` | DELETE | `/organizations/{org}/workflows/{workflow_id}/` | yes | `org:read` |
| `sentry.bulk_update_workflows` | PUT | `/organizations/{org}/workflows/` | yes | `org:read` |
| `sentry.bulk_delete_workflows` | DELETE | `/organizations/{org}/workflows/` | yes | `org:read` |
| `sentry.list_notification_actions` | GET | `/organizations/{org}/notifications/actions/` |  | `org:read` |
| `sentry.get_notification_action` | GET | `/organizations/{org}/notifications/actions/{action_id}/` |  | `org:read` |
| `sentry.create_notification_action` | POST | `/organizations/{org}/notifications/actions/` | yes | `org:read` |
| `sentry.update_notification_action` | PUT | `/organizations/{org}/notifications/actions/{action_id}/` | yes | `org:read` |
| `sentry.delete_notification_action` | DELETE | `/organizations/{org}/notifications/actions/{action_id}/` | yes | `org:read` |
| `sentry.enable_spike_protection` | POST | `/organizations/{org}/spike-protections/` | yes | `project:read` |
| `sentry.disable_spike_protection` | DELETE | `/organizations/{org}/spike-protections/` | yes | `project:read` |
| `sentry.list_flag_logs` | GET | `/organizations/{org}/flags/logs/` |  | `org:read` |
| `sentry.get_flag_log` | GET | `/organizations/{org}/flags/logs/{flag_log_id}/` |  | `org:read` |
| `sentry.list_project_codeowners` | GET | `/projects/{org}/{project_slug}/codeowners/` |  | `project:read` |
| `sentry.get_project_codeowners` | GET | `/projects/{org}/{project_slug}/codeowners/{codeowners_id}/` |  | `project:read` |
| `sentry.create_project_codeowners` | POST | `/projects/{org}/{project_slug}/codeowners/` | yes | `project:write` |
| `sentry.update_project_codeowners` | PUT | `/projects/{org}/{project_slug}/codeowners/{codeowners_id}/` | yes | `project:write` |
| `sentry.delete_project_codeowners` | DELETE | `/projects/{org}/{project_slug}/codeowners/{codeowners_id}/` | yes | `project:admin` |
| `sentry.list_custom_inbound_filters` | GET | `/projects/{org}/{project_slug}/custom-inbound-filters/` |  | `project:read` |
| `sentry.get_custom_inbound_filter` | GET | `/projects/{org}/{project_slug}/custom-inbound-filters/{filter_id}/` |  | `project:read` |
| `sentry.create_custom_inbound_filter` | POST | `/projects/{org}/{project_slug}/custom-inbound-filters/` | yes | `project:write` |
| `sentry.update_custom_inbound_filter` | PUT | `/projects/{org}/{project_slug}/custom-inbound-filters/{filter_id}/` | yes | `project:write` |
| `sentry.delete_custom_inbound_filter` | DELETE | `/projects/{org}/{project_slug}/custom-inbound-filters/{filter_id}/` | yes | `project:write` |
| `sentry.list_symbol_sources` | GET | `/projects/{org}/{project_slug}/symbol-sources/` |  | `project:read` |
| `sentry.create_symbol_source` | POST | `/projects/{org}/{project_slug}/symbol-sources/` | yes | `project:write` |
| `sentry.update_symbol_source` | PUT | `/projects/{org}/{project_slug}/symbol-sources/` | yes | `project:write` |
| `sentry.delete_symbol_source` | DELETE | `/projects/{org}/{project_slug}/symbol-sources/` | yes | `project:admin` |
| `sentry.bulk_update_project_environments` | PUT | `/projects/{org}/{project_slug}/environments/` | yes | `project:write` |
| `sentry.bulk_upsert_code_mappings` | POST | `/organizations/{org}/code-mappings/bulk/` | yes | `org:read` |
| `sentry.list_code_mapping_prefixes` | GET | `/projects/{org}/{project_slug}/code-mapping-prefixes/stack/` |  | `project:read` |
| `sentry.list_issue_views` | GET | `/organizations/{org}/group-search-views/` |  | `member:read` |
| `sentry.create_issue_view` | POST | `/organizations/{org}/group-search-views/` | yes | `member:read` |
| `sentry.star_service_span` | POST | `/organizations/{org}/starred-service-spans/` | yes | `member:read` |
| `sentry.unstar_service_span` | DELETE | `/organizations/{org}/starred-service-spans/?project_id=...&service_span=...` | yes | `member:read` |
| `sentry.get_dropped_events` | GET | `/organizations/{org}/events-dropped/` |  | `org:read` |
| `sentry.list_trace_metrics` | GET | `/organizations/{org}/trace-items/metrics/` |  | `org:read` |
| `sentry.get_trace_item_stats` | GET | `/organizations/{org}/trace-items/stats/` |  | `org:read` |
| `sentry.list_ai_conversations` | GET | `/organizations/{org}/agents/conversations/` |  | `org:read` |
| `sentry.get_ai_conversation` | GET | `/organizations/{org}/agents/conversations/{conversation_id}/` |  | `org:read` |
| `sentry.get_profiling_flamegraph` | GET | `/organizations/{org}/profiling/flamegraph/` |  | `org:read` |
| `sentry.get_profiling_chunks` | GET | `/organizations/{org}/profiling/chunks/` |  | `org:read` |
| `sentry.get_profile` | GET | `/projects/{org}/{project_slug}/profiling/profiles/{profile_id}/` |  | `project:read` |
| `sentry.list_seer_models` | GET | `/seer/models/` |  | `none` |
| `sentry.list_data_forwarders` | GET | `/organizations/{org}/forwarding/` |  | `org:read` |
| `sentry.create_data_forwarder` | POST | `/organizations/{org}/forwarding/` | yes | `org:write` |
| `sentry.update_data_forwarder` | PUT | `/organizations/{org}/forwarding/{data_forwarder_id}/` | yes | `org:write` |
| `sentry.delete_data_forwarder` | DELETE | `/organizations/{org}/forwarding/{data_forwarder_id}/` | yes | `org:write` |
| `sentry.get_sentry_app` | GET | `/sentry-apps/{sentry_app_slug}/` (must be owned by `{org}`) |  | `event:read` |
| `sentry.update_sentry_app` | GET then PUT | `/sentry-apps/{sentry_app_slug}/` (must be owned by `{org}`) | yes | `org:write` |
| `sentry.delete_sentry_app` | GET then DELETE | `/sentry-apps/{sentry_app_slug}/` (must be owned by `{org}`) | yes | `org:admin` |
| `sentry.update_repository_settings` | PUT | `/organizations/{org}/repos/settings/` | yes | `org:write` |
| `sentry.delete_issue_external_issue` | DELETE | `/organizations/{org}/issues/{issue_id}/external-issues/{external_issue_id}/` | yes | `event:write` |
| `sentry.get_build_install_details` | GET | `/organizations/{org}/preprodartifacts/{artifact_id}/install-details/` |  | `org:read` |
| `sentry.get_build_size_analysis` | GET | `/organizations/{org}/preprodartifacts/{artifact_id}/size-analysis/` |  | `org:read` |
| `sentry.get_latest_installable_build` | GET | `/projects/{org}/{project_slug}/preprodartifacts/build-distribution/latest/` |  | `project:read` |
| `sentry.get_size_status_check_rules` | GET | `/projects/{org}/{project_slug}/preprod/size-analysis/status-check-rules/` |  | `project:read` |
| `sentry.skip_size_status_check` | POST | `/projects/{org}/{project_slug}/preprod/size-analysis/status-checks/skip/` | yes | `org:ci` |
| `sentry.get_snapshot` | GET | `/organizations/{org}/preprodartifacts/snapshots/{snapshot_id}/` |  | `project:read` |
| `sentry.get_latest_base_snapshot` | GET | `/organizations/{org}/preprodartifacts/snapshots/latest-base/` |  | `project:read` |
| `sentry.delete_snapshot` | DELETE | `/organizations/{org}/preprodartifacts/snapshots/{snapshot_id}/` | yes | `project:releases` |
| `sentry.get_snapshot_status_check_rules` | GET | `/projects/{org}/{project_slug}/preprod/snapshots/status-check-rules/` |  | `project:read` |
| `sentry.skip_snapshot_status_check` | POST | `/projects/{org}/{project_slug}/preprod/snapshots/status-checks/skip/` | yes | `org:ci` |

## Excluded API areas

| Area | Reason |
|---|---|
| SCIM (`/scim/v2/...`) | Needs the SCIM bearer token from SAML provisioning, not a User Auth Token. |
| `/sentry-app-installations/{uuid}/...` | Needs the installation's integration token, which this connector cannot hold. |
| Release file and debug file uploads | Multipart binary uploads that the JSON contract cannot carry. |
| Attachment, release file and debug file downloads | Binary downloads; metadata capabilities are offered instead. |
| Replay recording segments | Large rrweb payloads meant for the replay player. |
| Snapshot images | Binary image downloads. |
| `POST /projects/.../user-feedback/` | Deprecated by Sentry. |
| `GET /projects/.../issues/` | Deprecated; `sentry.list_issues` keeps its existing path and `sentry.list_organization_issues` covers the current endpoint. |
| `PUT`/`DELETE /projects/.../issues/` | Same operations as the org-level bulk endpoints, which are exposed. |
| `/projects/.../monitors/{slug}/...` | Same operations as the org-level cron monitor endpoints, which are exposed. |
| Issue comment list, edit and delete | Not part of Sentry's documented public API; only `add_issue_comment` is kept. |
| Legacy metric alert rules (`/alert-rules/`) | Replaced by monitors (detectors) and alerts (workflows), which are exposed. |
| Snapshot uploads (`POST /preprodartifacts/snapshots/`) | Binary image upload. |

## Validation checklist

- [ ] `project_slug` carries `x-enum-from: sentry.list_projects`
      wherever it appears.
- [ ] Runtime-only `issue_id` and `event_id` carry no `x-enum-from`.
- [ ] `sentry.delete_issue` requires `confirm: true`.
- [ ] `sentry.list_alert_rules` drops `actions` from each rule.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Self-hosted Sentry** — add a third `APIKeyField` for `base_url`
   and have the adapter use it instead of `https://sentry.io/api/0`.
   Deferred to v2 per spec.
2. **Split `update_issue` into `resolve_issue` / `ignore_issue` /
   `assign_issue`** — only if operators ask for it. Current single
   capability mirrors the upstream endpoint.
3. **Legacy alert rules:** `sentry.list_alert_rules` still reads the
   legacy `/projects/{org}/{project}/rules/` endpoint. New alerting work
   uses `sentry.list_workflows` and `sentry.list_detectors`.
