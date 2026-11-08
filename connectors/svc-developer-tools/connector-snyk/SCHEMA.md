# Snyk Connector — Target Schema Spec

Target `parameter_schema` and operational decisions for the Snyk
connector, applying the conventions in
[`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Spec: [`clawband/specs/connectors/snyk.md`](../../clawband/specs/connectors/snyk.md)
- Response scrubbing: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://docs.snyk.io/snyk-api>

## Design decisions (settled)

1. **Auth shape:** `{"api_token": "<token>"}`. Sent as `Authorization:
   token <api_token>` — **literal "token", not "Bearer"**. This is the
   single most common Snyk integration pitfall.
2. **REST + v1 dual-surface.** Snyk REST (`/rest/...`) covers orgs,
   groups, tenants, memberships, projects, issues, targets, collections,
   policies, audit logs, exports, service accounts and settings. v1
   (`/v1/...`) is still the only surface for aggregated issues, dep
   graphs, ignores, integrations and imports, project tags and
   settings, snapshots, Jira, dependencies, licenses, entitlements,
   test and monitor, the Reporting API and webhooks. Both use the same
   token.
3. **Pinned REST version.** Every REST call sends
   `version=2024-10-15`. Adapter constant `REST_VERSION`; bump
   deliberately when surfacing new fields. Beta-only (Early Access)
   capabilities, including `snyk.list_groups` and `snyk.get_group`,
   send `REST_BETA_VERSION` (`2024-10-15~beta`). Group assets and
   repository aliases send `ASSETS_BETA_VERSION` (`2025-09-28~beta`),
   the first beta that has them. Container registry import policy calls send
   `CONTAINER_IMPORT_VERSION` (`2025-09-17`), the first GA version of
   that area. v1 endpoints have no version param.
4. **`org_id` resolver-binds to `snyk.list_orgs`** with
   `x-enum-value-path: $.data[*].id` and
   `x-enum-label-path: $.data[*].attributes.name`. `project_id` and the
   `scan_item.id` filter on `list_issues` resolver-bind to
   `snyk.list_projects` with `x-enum-depends-on: ["org_id"]`.
5. **`issue_id` is runtime.** Surfaced by `snyk.list_issues` /
   `snyk.list_project_issues`. No resolver binding — the cross-org
   issue surface isn't policy-meaningful.
6. **Pagination is cursor-based.** REST returns `links.next` with a
   `starting_after` query string. The adapter parses the URL, extracts
   the cursor, and exposes it as `next_cursor`. Callers paginate via
   the `starting_after` parameter. Page size follows each endpoint's
   rule: most REST lists take `limit` 10 to 100 in steps of 10, the
   inventory, asset and repository alias lists take 10 to 100, and
   Broker, rule extension, target and test finding lists take 1 to 100.
   The adapter rounds `limit` up to the nearest allowed value, so the
   older `snyk.list_orgs`, `snyk.list_projects` and `snyk.list_issues`
   schemas still accept 1 to 100.
   List query parameters go out comma separated, except where the API
   expects the key repeated: audit log `events` and `exclude_events`,
   `snyk.list_projects` `target_id` and SBOM `exclude`.
7. **Destructive ops carry `destructive: True`.** Anything that
   creates, changes, deletes, sends or imports is flagged; the shared
   servicer prefixes the description with the confirm-with-user
   marker. Bulk calls take explicit ID lists capped at 100
   (`snyk.bulk_delete_projects`, collection project edits).
8. **Path segments are escaped.** Every ID that lands in a URL path
   goes through `_seg()`, which percent-encodes `/`, `?`, `#` and
   rejects empty, `.` and `..`. `:` and `@` stay literal so v1 issue
   IDs like `npm:qs:20140806-1` keep working. Package URLs (`purl`)
   and public package coordinates are fully encoded. The host is
   fixed to `BASE_URL`.
9. **`group_id` resolver-binds to `snyk.list_groups`**, `tenant_id`
   to `snyk.list_tenants`. Org-scoped IDs (targets, collections,
   policies, memberships, invites, service accounts, images) bind to
   their list capability with `x-enum-depends-on: ["org_id"]`.
10. **`list_issues` filter normalization.** When the caller supplies
   `scan_item.id` without `scan_item.type`, the adapter defaults
   `scan_item.type` to `"project"` to match the spec. `ignored` is
   stringified to `"true"`/`"false"` for the query string.

## Capability surface

171 capabilities. REST paths send `version=2024-10-15`; rows marked (beta) send `2024-10-15~beta`.

### Identity / verify

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_groups` | `GET /rest/groups (beta)` |  |  |
| `snyk.list_tenants` | `GET /rest/tenants` |  |  |
| `snyk.list_project_snapshots` | `POST /v1/org/{orgId}/project/{projectId}/history` |  |  |
| `snyk.list_webhooks` | `GET /v1/org/{orgId}/webhooks` |  | Drops `secret`. |
| `snyk.get_self` | `GET /rest/self` |  | Identity for verify. |

### Orgs

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_orgs` | `GET /rest/orgs` |  | Resolver source for `org_id`. |
| `snyk.get_org` | `GET /rest/orgs/{org_id}` |  |  |

### Projects

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_projects` | `GET /rest/orgs/{org_id}/projects` |  | Resolver source for `project_id`. |
| `snyk.get_project` | `GET /rest/orgs/{org_id}/projects/{project_id}` |  |  |
| `snyk.delete_project` | `DELETE /rest/orgs/{org_id}/projects/{project_id}` | yes |  |

### Issues

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_issues` | `GET /rest/orgs/{org_id}/issues` |  | Core capability; supports type/severity/status filters. |
| `snyk.get_issue` | `GET /rest/orgs/{org_id}/issues/{issue_id}` |  |  |
| `snyk.list_project_issues` | `POST /v1/org/{org_id}/project/{project_id}/aggregated-issues` |  | v1 aggregate view. |
| `snyk.list_dep_graph` | `GET /v1/org/{org_id}/project/{project_id}/dep-graph` |  | v1 only. |

### Ignores

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_ignores` | `GET /v1/org/{org_id}/project/{project_id}/ignores` |  | v1 only. |
| `snyk.add_ignore` | `POST /v1/org/{org_id}/project/{project_id}/ignore/{issue_id}` | yes | Self-service ignores may be restricted by org settings; 403 surfaces as `BAD_REQUEST`. |
| `snyk.delete_ignore` | `DELETE /v1/org/{org_id}/project/{project_id}/ignore/{issue_id}` | yes | Re-surfaces an issue. |

### Targets

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_targets` | `GET /rest/orgs/{org_id}/targets` |  | SCM repos attached to an org. |
| `snyk.get_target` | `GET /rest/orgs/{org_id}/targets/{target_id}` |  |  |
| `snyk.delete_target` | `DELETE /rest/orgs/{org_id}/targets/{target_id}` | yes |  |

### Orgs, groups, tenants

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.update_org` | `PATCH /rest/orgs/{org_id}` | yes |  |
| `snyk.get_group` | `GET /rest/groups/{group_id} (beta)` |  |  |
| `snyk.list_group_orgs` | `GET /rest/groups/{group_id}/orgs` |  |  |
| `snyk.get_tenant` | `GET /rest/tenants/{tenant_id}` |  |  |
| `snyk.update_tenant` | `PATCH /rest/tenants/{tenant_id}` | yes |  |

### Memberships and invites

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_org_memberships` | `GET /rest/orgs/{org_id}/memberships` |  |  |
| `snyk.create_org_membership` | `POST /rest/orgs/{org_id}/memberships` | yes |  |
| `snyk.update_org_membership` | `PATCH /rest/orgs/{org_id}/memberships/{membership_id}` | yes |  |
| `snyk.delete_org_membership` | `DELETE /rest/orgs/{org_id}/memberships/{membership_id}` | yes |  |
| `snyk.list_group_memberships` | `GET /rest/groups/{group_id}/memberships` |  |  |
| `snyk.create_group_membership` | `POST /rest/groups/{group_id}/memberships` | yes |  |
| `snyk.update_group_membership` | `PATCH /rest/groups/{group_id}/memberships/{membership_id}` | yes |  |
| `snyk.delete_group_membership` | `DELETE /rest/groups/{group_id}/memberships/{membership_id}` | yes |  |
| `snyk.list_group_user_org_memberships` | `GET /rest/groups/{group_id}/org_memberships` |  |  |
| `snyk.list_org_invites` | `GET /rest/orgs/{org_id}/invites` |  |  |
| `snyk.create_org_invite` | `POST /rest/orgs/{org_id}/invites` | yes |  |
| `snyk.delete_org_invite` | `DELETE /rest/orgs/{org_id}/invites/{invite_id}` | yes |  |

### Projects

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.update_project` | `PATCH /rest/orgs/{org_id}/projects/{project_id}` | yes |  |
| `snyk.bulk_delete_projects` | `POST /rest/orgs/{org_id}/projects/bulk-delete` | yes |  |
| `snyk.get_project_sbom` | `GET /rest/orgs/{org_id}/projects/{project_id}/sbom` |  |  |

### Issues (group and package)

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_group_issues` | `GET /rest/groups/{group_id}/issues` |  |  |
| `snyk.get_group_issue` | `GET /rest/groups/{group_id}/issues/{issue_id}` |  |  |
| `snyk.list_package_issues` | `GET /rest/orgs/{org_id}/packages/{purl}/issues` |  |  |
| `snyk.list_issues_for_packages` | `POST /rest/orgs/{org_id}/packages/issues` |  |  |

### Collections

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_collections` | `GET /rest/orgs/{org_id}/collections` |  |  |
| `snyk.get_collection` | `GET /rest/orgs/{org_id}/collections/{collection_id}` |  |  |
| `snyk.create_collection` | `POST /rest/orgs/{org_id}/collections` | yes |  |
| `snyk.update_collection` | `PATCH /rest/orgs/{org_id}/collections/{collection_id}` | yes |  |
| `snyk.delete_collection` | `DELETE /rest/orgs/{org_id}/collections/{collection_id}` | yes |  |
| `snyk.list_collection_projects` | `GET /rest/orgs/{org_id}/collections/{collection_id}/relationships/projects` |  |  |
| `snyk.add_collection_projects` | `POST /rest/orgs/{org_id}/collections/{collection_id}/relationships/projects` | yes |  |
| `snyk.remove_collection_projects` | `DELETE /rest/orgs/{org_id}/collections/{collection_id}/relationships/projects` | yes |  |

### Container images

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_container_images` | `GET /rest/orgs/{org_id}/container_images` |  |  |
| `snyk.get_container_image` | `GET /rest/orgs/{org_id}/container_images/{image_id}` |  |  |
| `snyk.list_container_image_target_refs` | `GET /rest/orgs/{org_id}/container_images/{image_id}/relationships/image_target_refs` |  |  |

### Policies

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_policies` | `GET /rest/orgs/{org_id}/policies` |  |  |
| `snyk.get_policy` | `GET /rest/orgs/{org_id}/policies/{policy_id}` |  |  |
| `snyk.create_policy` | `POST /rest/orgs/{org_id}/policies` | yes |  |
| `snyk.update_policy` | `PATCH /rest/orgs/{org_id}/policies/{policy_id}` | yes |  |
| `snyk.delete_policy` | `DELETE /rest/orgs/{org_id}/policies/{policy_id}` | yes |  |

### Audit logs

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_org_audit_logs` | `GET /rest/orgs/{org_id}/audit_logs/search` |  |  |
| `snyk.list_group_audit_logs` | `GET /rest/groups/{group_id}/audit_logs/search` |  |  |

### Exports

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.create_org_export` | `POST /rest/orgs/{org_id}/export` | yes | Rejects `filters.orgs`. |
| `snyk.get_org_export_status` | `GET /rest/orgs/{org_id}/jobs/export/{export_id}` |  |  |
| `snyk.get_org_export` | `GET /rest/orgs/{org_id}/export/{export_id}` |  |  |
| `snyk.create_group_export` | `POST /rest/groups/{group_id}/export` | yes | `filters.orgs` limits the export to some orgs. |
| `snyk.get_group_export_status` | `GET /rest/groups/{group_id}/jobs/export/{export_id}` |  |  |
| `snyk.get_group_export` | `GET /rest/groups/{group_id}/export/{export_id}` |  |  |

### Service accounts

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_org_service_accounts` | `GET /rest/orgs/{org_id}/service_accounts` |  | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.get_org_service_account` | `GET /rest/orgs/{org_id}/service_accounts/{id}` |  | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.create_org_service_account` | `POST /rest/orgs/{org_id}/service_accounts` | yes | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.update_org_service_account` | `PATCH /rest/orgs/{org_id}/service_accounts/{id}` | yes | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.delete_org_service_account` | `DELETE /rest/orgs/{org_id}/service_accounts/{id}` | yes |  |
| `snyk.list_group_service_accounts` | `GET /rest/groups/{group_id}/service_accounts` |  | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.get_group_service_account` | `GET /rest/groups/{group_id}/service_accounts/{id}` |  | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.create_group_service_account` | `POST /rest/groups/{group_id}/service_accounts` | yes | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.update_group_service_account` | `PATCH /rest/groups/{group_id}/service_accounts/{id}` | yes | Drops `api_key`, `client_secret`, `access_token`. |
| `snyk.delete_group_service_account` | `DELETE /rest/groups/{group_id}/service_accounts/{id}` | yes |  |

### Settings

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_org_iac_settings` | `GET /rest/orgs/{org_id}/settings/iac` |  |  |
| `snyk.update_org_iac_settings` | `PATCH /rest/orgs/{org_id}/settings/iac` | yes |  |
| `snyk.get_group_iac_settings` | `GET /rest/groups/{group_id}/settings/iac` |  |  |
| `snyk.update_group_iac_settings` | `PATCH /rest/groups/{group_id}/settings/iac` | yes |  |
| `snyk.get_org_sast_settings` | `GET /rest/orgs/{org_id}/settings/sast` |  |  |
| `snyk.update_org_sast_settings` | `PATCH /rest/orgs/{org_id}/settings/sast` | yes |  |
| `snyk.get_pr_template` | `GET /rest/groups/{group_id}/settings/pull_request_template` |  |  |
| `snyk.set_pr_template` | `POST /rest/groups/{group_id}/settings/pull_request_template` | yes |  |
| `snyk.delete_pr_template` | `DELETE /rest/groups/{group_id}/settings/pull_request_template` | yes |  |

### Custom base images

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_custom_base_images` | `GET /rest/custom_base_images` |  |  |
| `snyk.get_custom_base_image` | `GET /rest/custom_base_images/{id}` |  |  |
| `snyk.create_custom_base_image` | `POST /rest/custom_base_images` | yes |  |
| `snyk.update_custom_base_image` | `PATCH /rest/custom_base_images/{id}` | yes |  |
| `snyk.delete_custom_base_image` | `DELETE /rest/custom_base_images/{id}` | yes |  |

### Self: tokens and app authorizations

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_personal_access_tokens` | `GET /rest/self/personal_access_tokens` |  |  |
| `snyk.delete_personal_access_token` | `DELETE /rest/self/personal_access_tokens/{id}` | yes |  |
| `snyk.list_self_apps` | `GET /rest/self/apps` |  |  |
| `snyk.revoke_self_app` | `DELETE /rest/self/apps/{app_id}` | yes |  |
| `snyk.list_self_app_sessions` | `GET /rest/self/apps/{app_id}/sessions` |  |  |
| `snyk.revoke_self_app_session` | `DELETE /rest/self/apps/{app_id}/sessions/{session_id}` | yes |  |
| `snyk.list_self_app_installs` | `GET /rest/self/apps/installs` |  |  |
| `snyk.delete_self_app_install` | `DELETE /rest/self/apps/installs/{install_id}` | yes |  |

### Slack notifications

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_slack_settings` | `GET /rest/orgs/{org_id}/slack_app/{bot_id}` |  |  |
| `snyk.create_slack_settings` | `POST /rest/orgs/{org_id}/slack_app/{bot_id}` | yes |  |
| `snyk.delete_slack_settings` | `DELETE /rest/orgs/{org_id}/slack_app/{bot_id}` | yes |  |
| `snyk.list_slack_project_settings` | `GET /rest/orgs/{org_id}/slack_app/{bot_id}/projects` |  |  |
| `snyk.create_slack_project_settings` | `POST /rest/orgs/{org_id}/slack_app/{bot_id}/projects/{project_id}` | yes |  |
| `snyk.update_slack_project_settings` | `PATCH /rest/orgs/{org_id}/slack_app/{bot_id}/projects/{project_id}` | yes |  |
| `snyk.delete_slack_project_settings` | `DELETE /rest/orgs/{org_id}/slack_app/{bot_id}/projects/{project_id}` | yes |  |
| `snyk.list_slack_channels` | `GET /rest/orgs/{org_id}/slack_app/{tenant_id}/channels` |  |  |
| `snyk.get_slack_channel` | `GET /rest/orgs/{org_id}/slack_app/{tenant_id}/channels/{channel_id}` |  |  |

### v1: users and notification settings

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_user` | `GET /v1/user/{userId}` |  |  |
| `snyk.get_user_notification_settings` | `GET /v1/user/me/notification-settings/org/{orgId}[/project/{projectId}]` |  |  |
| `snyk.update_user_notification_settings` | `PUT /v1/user/me/notification-settings/org/{orgId}[/project/{projectId}]` | yes | With `project_id`, only `new-issues-remediations` is accepted. |
| `snyk.get_org_notification_settings` | `GET /v1/org/{orgId}/notification-settings` |  |  |
| `snyk.update_org_notification_settings` | `PUT /v1/org/{orgId}/notification-settings` | yes |  |

### v1: groups

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_group_settings` | `GET /v1/group/{groupId}/settings` |  |  |
| `snyk.update_group_settings` | `PUT /v1/group/{groupId}/settings` | yes |  |
| `snyk.list_group_members` | `GET /v1/group/{groupId}/members` |  |  |
| `snyk.add_group_org_member` | `POST /v1/group/{groupId}/org/{orgId}/members` | yes |  |
| `snyk.list_group_tags` | `GET /v1/group/{groupId}/tags` |  |  |
| `snyk.delete_group_tag` | `POST /v1/group/{groupId}/tags/delete` | yes |  |
| `snyk.list_group_roles` | `GET /v1/group/{groupId}/roles` |  |  |

### v1: orgs

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.create_org` | `POST /v1/org` | yes |  |
| `snyk.delete_org` | `DELETE /v1/org/{orgId}` | yes |  |
| `snyk.list_org_members` | `GET /v1/org/{orgId}/members` |  |  |
| `snyk.get_org_settings` | `GET /v1/org/{orgId}/settings` |  |  |
| `snyk.update_org_settings` | `PUT /v1/org/{orgId}/settings` | yes |  |
| `snyk.update_org_member_role` | `PUT /v1/org/{orgId}/members/update/{userId}` | yes |  |
| `snyk.remove_org_member` | `DELETE /v1/org/{orgId}/members/{userId}` | yes |  |
| `snyk.provision_org_user` | `POST /v1/org/{orgId}/provision` | yes |  |
| `snyk.list_org_provisions` | `GET /v1/org/{orgId}/provision` |  |  |
| `snyk.delete_org_provision` | `DELETE /v1/org/{orgId}/provision` | yes |  |
| `snyk.list_entitlements` | `GET /v1/org/{orgId}/entitlements` |  |  |
| `snyk.get_entitlement` | `GET /v1/org/{orgId}/entitlement/{key}` |  |  |

### v1: integrations and imports

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_integrations` | `GET /v1/org/{orgId}/integrations` |  |  |
| `snyk.get_integration_by_type` | `GET /v1/org/{orgId}/integrations/{type}` |  |  |
| `snyk.get_integration_settings` | `GET /v1/org/{orgId}/integrations/{integrationId}/settings` |  |  |
| `snyk.update_integration_settings` | `PUT /v1/org/{orgId}/integrations/{integrationId}/settings` | yes |  |
| `snyk.import_targets` | `POST /v1/org/{orgId}/integrations/{integrationId}/import` | yes | Returns `job_id` parsed from the `Location` header. |
| `snyk.get_import_job` | `GET /v1/org/{orgId}/integrations/{integrationId}/import/{jobId}` |  |  |

### v1: project lifecycle, tags, settings

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.activate_project` | `POST /v1/org/{orgId}/project/{projectId}/activate` | yes |  |
| `snyk.deactivate_project` | `POST /v1/org/{orgId}/project/{projectId}/deactivate` | yes |  |
| `snyk.move_project` | `PUT /v1/org/{orgId}/project/{projectId}/move` | yes |  |
| `snyk.add_project_tag` | `POST /v1/org/{orgId}/project/{projectId}/tags` | yes |  |
| `snyk.remove_project_tag` | `POST /v1/org/{orgId}/project/{projectId}/tags/remove` | yes |  |
| `snyk.apply_project_attributes` | `POST /v1/org/{orgId}/project/{projectId}/attributes` | yes |  |
| `snyk.get_project_settings` | `GET /v1/org/{orgId}/project/{projectId}/settings` |  |  |
| `snyk.update_project_settings` | `PUT /v1/org/{orgId}/project/{projectId}/settings` | yes |  |
| `snyk.delete_project_settings` | `DELETE /v1/org/{orgId}/project/{projectId}/settings` | yes |  |

### v1: project history, paths, ignores, jira

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_snapshot_issues` | `POST /v1/org/{orgId}/project/{projectId}/history/{snapshotId}/aggregated-issues` |  |  |
| `snyk.list_issue_paths` | `GET /v1/org/{orgId}/project/{projectId}[/history/{snapshotId}]/issue/{issueId}/paths` |  |  |
| `snyk.get_ignore` | `GET /v1/org/{orgId}/project/{projectId}/ignore/{issueId}` |  |  |
| `snyk.replace_ignores` | `PUT /v1/org/{orgId}/project/{projectId}/ignore/{issueId}` | yes |  |
| `snyk.list_jira_issues` | `GET /v1/org/{orgId}/project/{projectId}/jira-issues` |  |  |
| `snyk.create_jira_issue` | `POST /v1/org/{orgId}/project/{projectId}/issue/{issueId}/jira-issue` | yes |  |

### v1: dependencies and licenses

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_dependencies` | `POST /v1/org/{orgId}/dependencies` |  |  |
| `snyk.list_licenses` | `POST /v1/org/{orgId}/licenses` |  |  |

### v1: test and monitor

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.test_public_package` | `GET /v1/test/{npm,pip,rubygems,maven,gradle,sbt}/...` |  |  |
| `snyk.test_manifest` | `POST /v1/test/{package_manager}` |  |  |
| `snyk.test_dep_graph` | `POST /v1/test/dep-graph` |  |  |
| `snyk.monitor_dep_graph` | `POST /v1/monitor/dep-graph` | yes |  |

### v1: reporting

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_reporting_latest_issues` | `POST /v1/reporting/issues/latest` |  |  |
| `snyk.list_reporting_issues` | `POST /v1/reporting/issues` |  |  |
| `snyk.get_reporting_latest_issue_counts` | `POST /v1/reporting/counts/issues/latest` |  |  |
| `snyk.get_reporting_issue_counts` | `POST /v1/reporting/counts/issues` |  |  |
| `snyk.get_reporting_latest_project_counts` | `POST /v1/reporting/counts/projects/latest` |  | Filters: orgs, languages, projects. |
| `snyk.get_reporting_project_counts` | `POST /v1/reporting/counts/projects` |  | Filters: orgs, languages, projects. |
| `snyk.get_reporting_test_counts` | `POST /v1/reporting/counts/tests` |  | Filters: orgs, projects, isPrivate, issuesPrevented. |

### v1: webhooks

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_webhook` | `GET /v1/org/{orgId}/webhooks/{webhookId}` |  | Drops `secret`. |
| `snyk.create_webhook` | `POST /v1/org/{orgId}/webhooks` | yes | Drops `secret`. |
| `snyk.delete_webhook` | `DELETE /v1/org/{orgId}/webhooks/{webhookId}` | yes |  |
| `snyk.ping_webhook` | `POST /v1/org/{orgId}/webhooks/{webhookId}/ping` | yes |  |

### SAST and secrets rule extensions

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_sast_rule_extensions` | `GET /rest/groups/{group_id}/sast/rule_extensions` |  |  |
| `snyk.get_sast_rule_extension` | `GET /rest/groups/{group_id}/sast/rule_extensions/{id}` |  |  |
| `snyk.create_sast_rule_extension` | `POST /rest/groups/{group_id}/sast/rule_extensions` | yes |  |
| `snyk.update_sast_rule_extension` | `PATCH /rest/groups/{group_id}/sast/rule_extensions/{id}` | yes |  |
| `snyk.delete_sast_rule_extension` | `DELETE /rest/groups/{group_id}/sast/rule_extensions/{id}` | yes |  |
| `snyk.create_sast_rule_extension_test` | `POST /rest/groups/{group_id}/sast/rule_extensions/tests` |  |  |
| `snyk.get_sast_rule_extension_test` | `GET /rest/groups/{group_id}/sast/rule_extensions/tests/{id}` |  |  |
| `snyk.get_sast_rule_extension_test_results` | `GET /rest/groups/{group_id}/sast/rule_extensions/tests/{id}/results` |  |  |
| `snyk.list_secrets_rule_extensions` | `GET /rest/groups/{group_id}/secrets/rule_extensions` |  |  |
| `snyk.get_secrets_rule_extension` | `GET /rest/groups/{group_id}/secrets/rule_extensions/{id}` |  |  |
| `snyk.create_secrets_rule_extension` | `POST /rest/groups/{group_id}/secrets/rule_extensions` | yes |  |
| `snyk.update_secrets_rule_extension` | `PATCH /rest/groups/{group_id}/secrets/rule_extensions/{id}` | yes |  |
| `snyk.delete_secrets_rule_extension` | `DELETE /rest/groups/{group_id}/secrets/rule_extensions/{id}` | yes |  |
| `snyk.list_rule_extension_assignments` | `GET /rest/groups/{group_id}/rule_extensions/assignments` |  |  |
| `snyk.create_rule_extension_assignments` | `POST /rest/groups/{group_id}/rule_extensions/assignments` | yes |  |
| `snyk.delete_rule_extension_assignments` | `DELETE /rest/groups/{group_id}/rule_extensions/assignments` | yes |  |

### Snyk Apps: org creations and installs

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_org_apps` | `GET /rest/orgs/{org_id}/apps/creations` |  | Drops `client_secret`. |
| `snyk.get_org_app` | `GET /rest/orgs/{org_id}/apps/creations/{id}` |  | Drops `client_secret`. |
| `snyk.create_org_app` | `POST /rest/orgs/{org_id}/apps/creations` | yes | Drops `client_secret`. |
| `snyk.update_org_app` | `PATCH /rest/orgs/{org_id}/apps/creations/{id}` | yes | Drops `client_secret`. |
| `snyk.delete_org_app` | `DELETE /rest/orgs/{org_id}/apps/creations/{id}` | yes |  |
| `snyk.list_org_app_installs` | `GET /rest/orgs/{org_id}/apps/installs` |  | Drops `client_secret`. |
| `snyk.install_org_app` | `POST /rest/orgs/{org_id}/apps/installs` | yes | Drops `client_secret`. |
| `snyk.delete_org_app_install` | `DELETE /rest/orgs/{org_id}/apps/installs/{install_id}` | yes |  |
| `snyk.list_group_app_installs` | `GET /rest/groups/{group_id}/apps/installs` |  | Drops `client_secret`. |
| `snyk.install_group_app` | `POST /rest/groups/{group_id}/apps/installs` | yes | Drops `client_secret`. |
| `snyk.delete_group_app_install` | `DELETE /rest/groups/{group_id}/apps/installs/{install_id}` | yes |  |

### Open source broker and private registry settings

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_org_opensource_broker` | `GET /rest/orgs/{org_id}/settings/opensource/broker` |  |  |
| `snyk.enable_org_opensource_broker` | `POST /rest/orgs/{org_id}/settings/opensource/broker` | yes |  |
| `snyk.delete_org_opensource_broker` | `DELETE /rest/orgs/{org_id}/settings/opensource/broker` | yes |  |
| `snyk.get_group_opensource_broker` | `GET /rest/groups/{group_id}/settings/opensource/broker` |  |  |
| `snyk.enable_group_opensource_broker` | `POST /rest/groups/{group_id}/settings/opensource/broker` | yes |  |
| `snyk.delete_group_opensource_broker` | `DELETE /rest/groups/{group_id}/settings/opensource/broker` | yes |  |
| `snyk.get_org_ecosystem_broker_settings` | `GET /rest/orgs/{org_id}/settings/opensource/Golang/broker` |  |  |
| `snyk.update_org_ecosystem_broker_settings` | `PATCH /rest/orgs/{org_id}/settings/opensource/Golang/broker` | yes |  |
| `snyk.get_org_private_registry_settings` | `GET /rest/orgs/{org_id}/settings/opensource/Dotnet/private-registries` |  |  |
| `snyk.update_org_private_registry_settings` | `PATCH /rest/orgs/{org_id}/settings/opensource/Dotnet/private-registries` | yes |  |

### Universal Broker

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_broker_deployments` | `GET /rest/tenants/{tenant_id}/brokers/deployments` |  |  |
| `snyk.list_install_broker_deployments` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments` |  |  |
| `snyk.create_broker_deployment` | `POST /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments` | yes |  |
| `snyk.update_broker_deployment` | `PATCH /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}` | yes |  |
| `snyk.delete_broker_deployment` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}` | yes |  |
| `snyk.list_broker_connections` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections` |  | Drops `secrets`. |
| `snyk.get_broker_connection` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections/{connection_id}` |  | Drops `secrets`. |
| `snyk.create_broker_connection` | `POST /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections` | yes | Drops `secrets`. |
| `snyk.update_broker_connection` | `PATCH /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections/{connection_id}` | yes | Drops `secrets`. |
| `snyk.delete_broker_connection` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections/{connection_id}` | yes |  |
| `snyk.delete_broker_connections` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections` | yes |  |
| `snyk.list_org_broker_connections` | `GET /rest/orgs/{org_id}/brokers/connections` |  |  |
| `snyk.list_broker_connection_integrations` | `GET /rest/tenants/{tenant_id}/brokers/connections/{connection_id}/integrations` |  |  |
| `snyk.create_broker_connection_integration` | `POST /rest/tenants/{tenant_id}/brokers/connections/{connection_id}/orgs/{org_id}/integration` | yes |  |
| `snyk.delete_broker_connection_integration` | `DELETE /rest/tenants/{tenant_id}/brokers/connections/{connection_id}/orgs/{org_id}/integrations/{id}` | yes |  |
| `snyk.list_broker_bulk_migration_orgs` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections/{connection_id}/bulk_migration` |  |  |
| `snyk.start_broker_bulk_migration` | `POST /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/connections/{connection_id}/bulk_migration` | yes |  |
| `snyk.list_deployment_broker_contexts` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/contexts` |  |  |
| `snyk.list_connection_broker_contexts` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/connections/{connection_id}/contexts` |  |  |
| `snyk.get_broker_context` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/contexts/{id}` |  |  |
| `snyk.create_broker_context` | `POST /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/contexts` | yes |  |
| `snyk.update_broker_context` | `PATCH /rest/tenants/{tenant_id}/brokers/installs/{install_id}/contexts/{id}` | yes |  |
| `snyk.delete_broker_context` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/contexts/{id}` | yes |  |
| `snyk.update_broker_context_integration` | `PATCH /rest/tenants/{tenant_id}/brokers/installs/{install_id}/contexts/{id}/integration` | yes |  |
| `snyk.delete_broker_context_integration` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/contexts/{id}/integrations/{id}` | yes |  |
| `snyk.list_broker_credentials` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/credentials` |  |  |
| `snyk.get_broker_credential` | `GET /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/credentials/{id}` |  |  |
| `snyk.create_broker_credentials` | `POST /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/credentials` | yes |  |
| `snyk.update_broker_credential` | `PATCH /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/credentials/{id}` | yes |  |
| `snyk.delete_broker_credential` | `DELETE /rest/tenants/{tenant_id}/brokers/installs/{install_id}/deployments/{deployment_id}/credentials/{id}` | yes |  |

### Container registry import policy

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_container_import_policy` | `GET /rest/orgs/{org_id}/container_import/{id}/policy` |  | Sends `version=2025-09-17`. |
| `snyk.create_container_import_policy` | `POST /rest/orgs/{org_id}/container_import/{id}/policy` | yes | Sends `version=2025-09-17`. |
| `snyk.update_container_import_policy` | `PATCH /rest/orgs/{org_id}/container_import/{id}/policy` | yes | Sends `version=2025-09-17`. |
| `snyk.delete_container_import_policy` | `DELETE /rest/orgs/{org_id}/container_import/{id}/policy` | yes | Sends `version=2025-09-17`. |
| `snyk.create_container_import_dry_run` | `POST /rest/orgs/{org_id}/container_import/{id}/policy/dry_run` |  | Sends `version=2025-09-17`. |
| `snyk.get_container_import_dry_run` | `GET /rest/orgs/{org_id}/container_import/{id}/policy/dry_run/{id}` |  | Sends `version=2025-09-17`. |

### v1: integration credentials

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.add_integration` | `POST /v1/org/{orgId}/integrations` | yes | Drops `brokerToken`. |
| `snyk.update_integration` | `PUT /v1/org/{orgId}/integrations/{id}` | yes | Drops `brokerToken`. |
| `snyk.delete_integration_credentials` | `DELETE /v1/org/{orgId}/integrations/{id}/authentication` | yes |  |
| `snyk.switch_integration_broker_token` | `POST /v1/org/{orgId}/integrations/{id}/authentication/switch-token` | yes |  |
| `snyk.clone_integration` | `POST /v1/org/{orgId}/integrations/{id}/clone` | yes |  |

Beta capabilities send `version=2024-10-15~beta` unless the notes say
otherwise. Snyk marks these endpoints Early Access, so their shape can
change before GA.

### Beta: access requests, users, SSO

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_self_access_requests` | `GET /rest/self/access_requests` |  |  |
| `snyk.get_org_user` | `GET /rest/orgs/{org_id}/users/{id}` |  |  |
| `snyk.update_group_user_role` | `PATCH /rest/groups/{group_id}/users/{id}` | yes |  |
| `snyk.list_group_sso_connections` | `GET /rest/groups/{group_id}/sso_connections` |  |  |
| `snyk.list_group_sso_connection_users` | `GET /rest/groups/{group_id}/sso_connections/{id}/users` |  |  |
| `snyk.delete_group_sso_connection_user` | `DELETE /rest/groups/{group_id}/sso_connections/{id}/users/{id}` | yes |  |

### Beta: tenant roles and memberships

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_tenant_roles` | `GET /rest/tenants/{tenant_id}/roles` |  |  |
| `snyk.get_tenant_role` | `GET /rest/tenants/{tenant_id}/roles/{id}` |  |  |
| `snyk.create_tenant_role` | `POST /rest/tenants/{tenant_id}/roles` | yes |  |
| `snyk.update_tenant_role` | `PATCH /rest/tenants/{tenant_id}/roles/{id}` | yes |  |
| `snyk.delete_tenant_role` | `DELETE /rest/tenants/{tenant_id}/roles/{id}` | yes |  |
| `snyk.list_tenant_memberships` | `GET /rest/tenants/{tenant_id}/memberships` |  |  |
| `snyk.update_tenant_membership` | `PATCH /rest/tenants/{tenant_id}/memberships/{id}` | yes |  |
| `snyk.delete_tenant_membership` | `DELETE /rest/tenants/{tenant_id}/memberships/{id}` | yes |  |

### Beta: group policies and policy events

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_group_policies` | `GET /rest/groups/{group_id}/policies` |  |  |
| `snyk.create_group_policy` | `POST /rest/groups/{group_id}/policies` | yes |  |
| `snyk.update_group_policy` | `PATCH /rest/groups/{group_id}/policies/{id}` | yes |  |
| `snyk.delete_group_policy` | `DELETE /rest/groups/{group_id}/policies/{id}` | yes |  |
| `snyk.list_policy_events` | `GET /rest/orgs/{org_id}/policies/{id}/events` |  |  |

### Beta: packages, language and open source settings

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.get_package` | `GET /rest/orgs/{org_id}/ecosystems/npm/packages/%40acme%2Fui` |  |  |
| `snyk.get_package_version` | `GET /rest/orgs/{org_id}/ecosystems/maven/packages/org.acme%3Acore/versions/1.0.0` |  |  |
| `snyk.list_org_language_settings` | `GET /rest/orgs/{org_id}/settings/open_source/languages` |  |  |
| `snyk.update_org_language_settings` | `PATCH /rest/orgs/{org_id}/settings/open_source/languages/python` | yes |  |
| `snyk.get_org_opensource_settings` | `GET /rest/orgs/{org_id}/settings/opensource` |  |  |
| `snyk.get_org_secrets_settings` | `GET /rest/orgs/{org_id}/settings/secrets` |  |  |
| `snyk.update_org_secrets_settings` | `PATCH /rest/orgs/{org_id}/settings/secrets` | yes |  |
| `snyk.list_risk_db_models` | `GET /rest/tenants/{tenant_id}/risk_db/models` |  |  |
| `snyk.get_risk_db_model` | `GET /rest/tenants/{tenant_id}/risk_db/models/{id}` |  |  |

### Beta: AI-BOM

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.create_ai_bom` | `POST /rest/orgs/{org_id}/ai_boms` | yes |  |
| `snyk.upload_ai_bom` | `POST /rest/orgs/{org_id}/ai_boms/upload` | yes |  |
| `snyk.get_ai_bom_job` | `GET /rest/orgs/{org_id}/ai_bom_jobs/{id}` |  |  |
| `snyk.get_ai_bom` | `GET /rest/orgs/{org_id}/ai_boms/{id}` |  |  |

### Beta: cloud

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_cloud_environments` | `GET /rest/orgs/{org_id}/cloud/environments` |  |  |
| `snyk.create_cloud_environment` | `POST /rest/orgs/{org_id}/cloud/environments` | yes |  |
| `snyk.update_cloud_environment` | `PATCH /rest/orgs/{org_id}/cloud/environments/{id}` | yes |  |
| `snyk.delete_cloud_environment` | `DELETE /rest/orgs/{org_id}/cloud/environments/{id}` | yes |  |
| `snyk.generate_cloud_permissions` | `POST /rest/orgs/{org_id}/cloud/permissions` |  |  |
| `snyk.list_cloud_resources` | `GET /rest/orgs/{org_id}/cloud/resources` |  |  |
| `snyk.list_cloud_scans` | `GET /rest/orgs/{org_id}/cloud/scans` |  |  |
| `snyk.create_cloud_scan` | `POST /rest/orgs/{org_id}/cloud/scans` | yes |  |
| `snyk.get_cloud_scan` | `GET /rest/orgs/{org_id}/cloud/scans/{id}` |  |  |

### Beta: tests, findings and SBOM tests

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.create_test` | `POST /rest/orgs/{org_id}/tests` | yes |  |
| `snyk.get_test_job` | `GET /rest/orgs/{org_id}/test_jobs/{id}` |  |  |
| `snyk.get_test` | `GET /rest/orgs/{org_id}/tests/{id}` |  |  |
| `snyk.list_test_findings` | `GET /rest/orgs/{org_id}/tests/{id}/findings` |  |  |
| `snyk.list_test_component_findings` | `GET /rest/orgs/{org_id}/tests/{id}/components/pkg%2Fa/findings` |  |  |
| `snyk.create_findings_document` | `POST /rest/orgs/{org_id}/findings/documents` | yes |  |
| `snyk.get_findings_document_job` | `GET /rest/orgs/{org_id}/document_jobs/{id}` |  |  |
| `snyk.create_sbom_test` | `POST /rest/orgs/{org_id}/sbom_tests` |  |  |
| `snyk.get_sbom_test` | `GET /rest/orgs/{org_id}/sbom_tests/{id}` |  |  |
| `snyk.get_sbom_test_results` | `GET /rest/orgs/{org_id}/sbom_tests/{id}/results` |  |  |

### Beta: group assets and repository aliases

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.search_group_assets` | `POST /rest/groups/{group_id}/assets/search` |  | Sends `version=2025-09-28~beta` and a plain JSON body. No paging. |
| `snyk.get_group_asset` | `GET /rest/groups/{group_id}/assets/{id}` |  | Sends `version=2025-09-28~beta`. |
| `snyk.update_group_asset` | `PATCH /rest/groups/{group_id}/assets/{id}` | yes | Sends `version=2025-09-28~beta`. |
| `snyk.list_group_asset_related_assets` | `GET /rest/groups/{group_id}/assets/{id}/relationships/assets` |  | Sends `version=2025-09-28~beta`. |
| `snyk.list_group_asset_projects` | `GET /rest/groups/{group_id}/assets/{id}/relationships/projects` |  | Sends `version=2025-09-28~beta`. |
| `snyk.list_org_repository_aliases` | `GET /rest/orgs/{org_id}/assets/repository/aliases` |  | Sends `version=2025-09-28~beta`. |
| `snyk.add_org_repository_aliases` | `POST /rest/orgs/{org_id}/assets/repository/aliases` | yes | Sends `version=2025-09-28~beta`. |
| `snyk.remove_org_repository_aliases` | `DELETE /rest/orgs/{org_id}/assets/repository/aliases` | yes | Sends `version=2025-09-28~beta`. |
| `snyk.list_group_repository_aliases` | `GET /rest/groups/{group_id}/assets/repository/aliases` |  | Sends `version=2025-09-28~beta`. |
| `snyk.add_group_repository_aliases` | `POST /rest/groups/{group_id}/assets/repository/aliases` | yes | Sends `version=2025-09-28~beta`. |
| `snyk.remove_group_repository_aliases` | `DELETE /rest/groups/{group_id}/assets/repository/aliases` | yes | Sends `version=2025-09-28~beta`. |

### Beta: asset inventory

| Capability | HTTP | Destructive | Notes |
|---|---|---|---|
| `snyk.list_org_inventory_assets` | `GET /rest/orgs/{org_id}/inventory/assets` |  |  |
| `snyk.update_org_inventory_assets` | `PATCH /rest/orgs/{org_id}/inventory/assets` | yes |  |
| `snyk.list_org_inventory_filters` | `GET /rest/orgs/{org_id}/inventory/assets/filters` |  |  |
| `snyk.list_org_inventory_filter_values` | `GET /rest/orgs/{org_id}/inventory/assets/filters/{id}/values` |  |  |
| `snyk.list_org_inventory_group_fields` | `GET /rest/orgs/{org_id}/inventory/assets/groups` |  |  |
| `snyk.list_org_inventory_group_values` | `GET /rest/orgs/{org_id}/inventory/assets/groups/{id}/values` |  |  |
| `snyk.lookup_org_inventory_asset` | `GET /rest/orgs/{org_id}/inventory/assets/lookup` |  |  |
| `snyk.get_org_inventory_asset` | `GET /rest/orgs/{org_id}/inventory/assets/{id}` |  |  |
| `snyk.update_org_inventory_asset` | `PATCH /rest/orgs/{org_id}/inventory/assets/{id}` | yes |  |
| `snyk.list_org_inventory_asset_projects` | `GET /rest/orgs/{org_id}/inventory/assets/{id}/relationships/projects` |  |  |
| `snyk.list_org_inventory_asset_targets` | `GET /rest/orgs/{org_id}/inventory/assets/{id}/relationships/targets` |  |  |
| `snyk.list_group_inventory_assets` | `GET /rest/groups/{group_id}/inventory/assets` |  |  |
| `snyk.update_group_inventory_assets` | `PATCH /rest/groups/{group_id}/inventory/assets` | yes |  |
| `snyk.list_group_inventory_filters` | `GET /rest/groups/{group_id}/inventory/assets/filters` |  |  |
| `snyk.list_group_inventory_filter_values` | `GET /rest/groups/{group_id}/inventory/assets/filters/{id}/values` |  |  |
| `snyk.list_group_inventory_group_fields` | `GET /rest/groups/{group_id}/inventory/assets/groups` |  |  |
| `snyk.list_group_inventory_group_values` | `GET /rest/groups/{group_id}/inventory/assets/groups/{id}/values` |  |  |
| `snyk.lookup_group_inventory_asset` | `GET /rest/groups/{group_id}/inventory/assets/lookup` |  |  |
| `snyk.get_group_inventory_asset` | `GET /rest/groups/{group_id}/inventory/assets/{id}` |  |  |
| `snyk.update_group_inventory_asset` | `PATCH /rest/groups/{group_id}/inventory/assets/{id}` | yes |  |
| `snyk.list_group_inventory_asset_projects` | `GET /rest/groups/{group_id}/inventory/assets/{id}/relationships/projects` |  |  |
| `snyk.list_group_inventory_asset_targets` | `GET /rest/groups/{group_id}/inventory/assets/{id}/relationships/targets` |  |  |
| `snyk.list_tenant_inventory_assets` | `GET /rest/tenants/{tenant_id}/inventory/assets` |  |  |
| `snyk.update_tenant_inventory_assets` | `PATCH /rest/tenants/{tenant_id}/inventory/assets` | yes |  |
| `snyk.list_tenant_inventory_filters` | `GET /rest/tenants/{tenant_id}/inventory/assets/filters` |  |  |
| `snyk.list_tenant_inventory_filter_values` | `GET /rest/tenants/{tenant_id}/inventory/assets/filters/{id}/values` |  |  |
| `snyk.list_tenant_inventory_group_fields` | `GET /rest/tenants/{tenant_id}/inventory/assets/groups` |  |  |
| `snyk.list_tenant_inventory_group_values` | `GET /rest/tenants/{tenant_id}/inventory/assets/groups/{id}/values` |  |  |
| `snyk.lookup_tenant_inventory_asset` | `GET /rest/tenants/{tenant_id}/inventory/assets/lookup` |  |  |
| `snyk.get_tenant_inventory_asset` | `GET /rest/tenants/{tenant_id}/inventory/assets/{id}` |  |  |
| `snyk.update_tenant_inventory_asset` | `PATCH /rest/tenants/{tenant_id}/inventory/assets/{id}` | yes |  |
| `snyk.list_tenant_inventory_asset_projects` | `GET /rest/tenants/{tenant_id}/inventory/assets/{id}/relationships/projects` |  |  |
| `snyk.list_tenant_inventory_asset_targets` | `GET /rest/tenants/{tenant_id}/inventory/assets/{id}/relationships/targets` |  |  |
| `snyk.create_org_inventory_search` | `POST /rest/orgs/{org_id}/inventory/assets/searches` |  |  |
| `snyk.get_org_inventory_search_results` | `GET /rest/orgs/{org_id}/inventory/assets/searches/{id}/results` |  |  |
| `snyk.create_group_inventory_search` | `POST /rest/groups/{group_id}/inventory/assets/searches` |  |  |
| `snyk.get_group_inventory_search_results` | `GET /rest/groups/{group_id}/inventory/assets/searches/{id}/results` |  |  |
| `snyk.create_tenant_inventory_search` | `POST /rest/tenants/{tenant_id}/inventory/assets/searches` |  |  |
| `snyk.get_tenant_inventory_search_results` | `GET /rest/tenants/{tenant_id}/inventory/assets/searches/{id}/results` |  |  |

## Response scrubbing

Walked the REST 2024-10-15 spec and the v1 spec for response fields
that carry credential material.

- **Service accounts** (org and group list/get/create/update):
  `attributes.api_key`, `attributes.client_secret` and
  `attributes.access_token` are dropped. Creating an `api_key` or
  `oauth_client_secret` service account therefore does not hand the
  generated credential to the agent; the operator retrieves it in the
  Snyk UI or uses `oauth_private_key_jwt` with their own key.
- **Webhooks** (list/get/create): `secret` is dropped. The caller
  supplies the secret on create, so it never needs to be read back.
- **Snyk Apps** (org app list/get/create/update, org and group install
  list/create): `attributes.client_secret` is dropped. The operator
  reads the generated secret in the Snyk UI.
- **Universal Broker connections** (list/get/create/update):
  `attributes.secrets` (encrypted primary and secondary credentials)
  is dropped. Connection configuration refers to deployment credential
  UUIDs, not raw tokens.
- **v1 add and update integration**: `brokerToken` is dropped.
- `/rest/self` and `/rest/self/personal_access_tokens` do not return
  token values. Nothing to scrub.

Endpoints whose only purpose is to mint or return a secret are not
exposed (see Exclusions).

## Exclusions

| Area | Endpoints | Reason |
|---|---|---|
| Credential minting | `POST .../service_accounts/{id}/secrets`, `POST .../apps/creations/{id}/secrets`, `POST .../apps/installs/{id}/secrets`, `POST /v1/org/{orgId}/integrations/{id}/authentication/provision-token` | The response is a live secret that scrubbing would have to remove, which leaves the call with no purpose. |
| Deprecated | `/orgs/{org_id}/apps*` (legacy client_id paths), `/orgs/{org_id}/app_bots*`, Snyk Learn (`/learn/*`, `/orgs/{org_id}/learn/*`) | Marked deprecated in the REST spec. |
| Superseded | `POST /v1/org/{orgId}/invite`, `PUT /v1/org/{orgId}/members/{userId}`, `GET /v1/orgs`, `GET /v1/group/{groupId}/orgs`, `GET/PUT/DELETE /v1/org/{orgId}/project/{projectId}` | Covered by the REST equivalents (`create_org_invite`, `update_org_member_role`, `list_orgs`, `list_group_orgs`, project capabilities). |
| Meta | `GET /rest/openapi`, `GET /rest/openapi/{version}` | API description, not account data. |
| Binary download | `GET /rest/orgs/{org_id}/documents/{document_id}` | Returns the rendered findings document as a binary stream. `snyk.get_findings_document_job` reports when it is ready. |

## Per-capability target schemas

See `capabilities.py` for the executable definitions. Highlights:

### `snyk.list_orgs`

```python
{
    "type": "object",
    "properties": {
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 100},
        "starting_after": {"type": "string"},
    },
}
```

### `snyk.list_issues`

```python
{
    "type": "object",
    "properties": {
        "org_id": _org_id_prop(),
        "scan_item.id": _project_id_prop("Filter to a single project"),
        "scan_item.type": {"type": "string", "enum": ["project"], "default": "project"},
        "type": {
            "type": "string",
            "enum": ["package_vulnerability", "license", "cloud", "code"],
        },
        "effective_severity_level": {
            "type": "string",
            "enum": ["critical", "high", "medium", "low", "info"],
        },
        "status": {"type": "string", "enum": ["open", "resolved"]},
        "ignored": {"type": "boolean"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 100},
        "starting_after": {"type": "string"},
    },
    "required": ["org_id"],
}
```

### `snyk.delete_project` / `snyk.delete_ignore`

Both carry `destructive: True`.

## Validation checklist

- [ ] `org_id` carries `x-enum-from: snyk.list_orgs` wherever it appears.
- [ ] `project_id` carries `x-enum-from: snyk.list_projects` with
      `x-enum-depends-on: ["org_id"]`.
- [ ] `scan_item.id` resolver-binds to `snyk.list_projects` the same
      way (it IS a project id, just under a different name).
- [ ] Auth header uses `token`, not `Bearer`.
- [ ] Every REST call sends `version=2024-10-15`.
- [ ] Every create, update, delete, send or import capability carries
      `destructive: True`.
- [ ] Service account and webhook responses never carry credentials.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Snyk Code (SAST), IaC, Container.** Per the spec open question,
   `list_issues` treats these as `type` filters. If product feedback
   shows operators want them as first-class capabilities, split.
2. **Beta areas may move.** Every Early Access area is exposed with
   the version that matches the documented shape. When Snyk promotes
   one to GA, switch it to `REST_VERSION` and re-check the schema.
3. **Fix-PR flow.** Snyk's "fix PR" capability is dashboard-only, not
   exposed via the public API. Out of scope.
4. **403 mapping on `add_ignore`.** Org policy can forbid self-service
   ignores. The shared `HTTPClient` maps 403 → `INVALID_TOKEN` today;
   if operators report confusing errors, consider a per-adapter
   override that surfaces 403 as `BAD_REQUEST` for the ignore CRUD
   endpoints with the upstream message.
