# n8n Connector Spec

**Provider ID:** `n8n`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowConnectServer`
**Mission-fit (V/E/M):** 5/5/5 = 15 (workflow meta-connector)
**Status:** Spec draft — 2026-05-29

## Summary

Talk to a user's n8n instance (cloud or self-hosted). Lets an agent list / activate / execute / inspect workflows and read execution history — turns n8n into a meta-connector for anything n8n already integrates with. Uses `FlowConnectServer` because the instance URL is per-user.

## Provider config

```go
"n8n": {
    ID:          "n8n",
    DisplayName: "n8n",
    Description: "Manage and execute workflows on your n8n instance",
    Category:    CategoryDevTools,
    AuthFlow:    FlowConnectServer,
    APIKeyFields: []FieldSpec{
        {Name: "instance_url", Label: "Instance URL", HelpText: "Base URL of your n8n instance (e.g. https://acme.app.n8n.cloud for n8n Cloud, or https://n8n.example.com for self-hosted). No trailing slash, no /api/v1 path."},
        {Name: "api_key", Label: "API Key", HelpText: "Settings → API → Create API Key. Requires an n8n license tier that exposes the public API (Cloud or self-hosted with Enterprise / Community Edition with the public API enabled).", DocURL: "https://docs.n8n.io/api/authentication/"},
    },
},
```

API path: `{instance_url}/api/v1/`. Auth: `X-N8N-API-KEY: <api_key>` header.

`workflow_id` is per-instance and surfaced via `n8n.list_workflows`.

## Auth setup (operator notes)

Nothing — user-supplied URL + token. Adapter prepends `/api/v1/` to all paths and validates `instance_url` is a well-formed `https://` URL with no trailing slash before issuing calls.

## Capabilities

n8n API keys can be limited to a set of scopes in **Settings → API**. The
"Key scope" column names the n8n scope each call needs. Constellation does not
see the key's scopes, so `required_scopes` stays empty; a key without the
scope gets a 403, which surfaces as `INVALID_TOKEN`. Endpoints marked
"license" need a paid n8n plan and return 403 on Community Edition.

POST endpoints whose n8n spec declares the `Idempotency-Key` header take
an optional `idempotency_key`, sent as that header. The OTel test trace,
log streaming test and promotion checkout disconnect endpoints do not
declare it, so those capabilities do not offer it.

n8n replaces LDAP, SAML, OIDC, OpenTelemetry and log-streaming settings
as a whole object. The matching `update_*` capabilities take only the
fields to change: the adapter reads the stored object, applies the change
and sends the full object back, so the key also needs the read scope.
Secrets are never returned: bind passwords, client secrets, signing keys,
OTel exporter header values, destination header and query values, and URL
userinfo are dropped from responses. When an update moves the settings to
a new address, the adapter refuses to send the stored secret along:
changing LDAP `connectionUrl` needs `bindingAdminPassword`, OIDC
`discoveryEndpoint` needs `clientSecret`, OTel `exporterEndpoint` needs
`exporterHeaders` (also for `test_otel_trace`), and a log streaming
`url`, `host` or `dsn` needs any stored `headerParameters`,
`queryParameters`, `jsonHeaders` or `jsonQuery` passed again. Pass an
empty value to send none. Otherwise the call fails with `BAD_REQUEST`.
Node and credential type policies are a preview API in n8n.

The Promotions capabilities (`*_promotion_*`, `promote_package`,
`apply_package`, `continue_apply_package`) target the
`/promotions/connections` routes of n8n 2.45.x, the current stable line.
n8n 2.46 and 3.0 (pre-release as of 2.45.6) replace those routes with
`/promotions/environments/{id}` and drop the per-direction configs and
`clone`. On those versions the connection capabilities return 404 and
need migrating; providers and project selections keep their routes.

| Capability | HTTP | Destructive | Key scope |
|---|---|---|---|
| `n8n.list_workflows` | `GET /workflows` | | `workflow:list` |
| `n8n.get_workflow` | `GET /workflows/{id}` | | `workflow:read` |
| `n8n.create_workflow` | `POST /workflows` | | `workflow:create` |
| `n8n.update_workflow` | `PUT /workflows/{id}` | | `workflow:update` |
| `n8n.delete_workflow` | `DELETE /workflows/{id}` | yes | `workflow:delete` |
| `n8n.activate_workflow` | `POST /workflows/{id}/activate` (deprecated alias of publish) | yes | `workflow:activate` |
| `n8n.deactivate_workflow` | `POST /workflows/{id}/deactivate` (deprecated alias of unpublish) | yes | `workflow:deactivate` |
| `n8n.archive_workflow` | `POST /workflows/{id}/archive` | yes | `workflow:delete` |
| `n8n.unarchive_workflow` | `POST /workflows/{id}/unarchive` | yes | `workflow:delete` |
| `n8n.publish_workflow` | `POST /workflows/{id}/publish` | yes | `workflow:activate` |
| `n8n.unpublish_workflow` | `POST /workflows/{id}/unpublish` | yes | `workflow:deactivate` |
| `n8n.transfer_workflow` | `PUT /workflows/{id}/transfer` | yes | `workflow:move` |
| `n8n.list_workflow_versions` | `GET /workflows/{id}/history` | | `workflow:read` |
| `n8n.get_workflow_version` | `GET /workflows/{id}/versions/{versionId}` | | `workflow:read` |
| `n8n.get_workflow_tags` | `GET /workflows/{id}/tags` | | `workflowTags:list` |
| `n8n.update_workflow_tags` | `PUT /workflows/{id}/tags` | | `workflowTags:update` |
| `n8n.list_executions` | `GET /executions` | | `execution:list` |
| `n8n.get_execution` | `GET /executions/{id}` | | `execution:read` |
| `n8n.delete_execution` | `DELETE /executions/{id}` | yes | `execution:delete` |
| `n8n.list_tags` | `GET /tags` | | `tag:list` |
| `n8n.create_tag` | `POST /tags` | | `tag:create` |
| `n8n.list_credentials_schemas` | `GET /credentials/schema/{type}` | | none |
| `n8n.create_credential` | `POST /credentials` | | `credential:create` |
| `n8n.delete_credential` | `DELETE /credentials/{id}` | yes | `credential:delete` |
| `n8n.list_users` | `GET /users` | | `user:list` |
| `n8n.list_projects` | `GET /projects` (license) | | `project:list` |
| `n8n.create_project` | `POST /projects` (license) | yes | `project:create` |
| `n8n.update_project` | `PUT /projects/{id}` (license) | yes | `project:update` |
| `n8n.delete_project` | `DELETE /projects/{id}` (license) | yes | `project:delete` |
| `n8n.list_project_users` | `GET /projects/{id}/users` (license) | | `user:list` |
| `n8n.add_project_users` | `POST /projects/{id}/users` (license) | yes | `project:manageMembers` |
| `n8n.change_project_user_role` | `PATCH /projects/{id}/users/{userId}` (license) | yes | `project:manageMembers` |
| `n8n.remove_project_user` | `DELETE /projects/{id}/users/{userId}` (license) | yes | `project:manageMembers` |
| `n8n.retry_execution` | `POST /executions/{id}/retry` | yes | `execution:retry` |
| `n8n.stop_execution` | `POST /executions/{id}/stop` | yes | `execution:stop` |
| `n8n.stop_executions` | `POST /executions/stop` | yes | `execution:stop` |
| `n8n.get_execution_tags` | `GET /executions/{id}/tags` | | `executionTags:list` |
| `n8n.update_execution_tags` | `PUT /executions/{id}/tags` | yes | `executionTags:update` |
| `n8n.get_tag` | `GET /tags/{id}` | | `tag:read` |
| `n8n.update_tag` | `PUT /tags/{id}` | yes | `tag:update` |
| `n8n.delete_tag` | `DELETE /tags/{id}` | yes | `tag:delete` |
| `n8n.list_credentials` | `GET /credentials` | | `credential:list` |
| `n8n.get_credential` | `GET /credentials/{id}` | | `credential:read` |
| `n8n.update_credential` | `PATCH /credentials/{id}` | yes | `credential:update` |
| `n8n.transfer_credential` | `PUT /credentials/{id}/transfer` | yes | `credential:move` |
| `n8n.test_credential` | `POST /credentials/{id}/test` | | `credential:read` |
| `n8n.get_user` | `GET /users/{id or email}` | | `user:read` |
| `n8n.create_users` | `POST /users` | yes | `user:create` |
| `n8n.delete_user` | `DELETE /users/{id}` | yes | `user:delete` |
| `n8n.change_user_role` | `PATCH /users/{id}/role` (license) | yes | `user:changeRole` |
| `n8n.list_variables` | `GET /variables` (license) | | `variable:list` |
| `n8n.create_variable` | `POST /variables` (license) | yes | `variable:create` |
| `n8n.update_variable` | `PUT /variables/{id}` (license) | yes | `variable:update` |
| `n8n.delete_variable` | `DELETE /variables/{id}` (license) | yes | `variable:delete` |
| `n8n.list_folders` | `GET /projects/{id}/folders` (license) | | `folder:list` |
| `n8n.create_folder` | `POST /projects/{id}/folders` (license) | yes | `folder:create` |
| `n8n.get_folder` | `GET /projects/{id}/folders/{folderId}` (license) | | `folder:read` |
| `n8n.update_folder` | `PATCH /projects/{id}/folders/{folderId}` (license) | yes | `folder:update` |
| `n8n.delete_folder` | `DELETE /projects/{id}/folders/{folderId}` (license) | yes | `folder:delete` |
| `n8n.list_data_tables` | `GET /data-tables` | | `dataTable:list` |
| `n8n.create_data_table` | `POST /data-tables` | yes | `dataTable:create` |
| `n8n.get_data_table` | `GET /data-tables/{id}` | | `dataTable:read` |
| `n8n.update_data_table` | `PATCH /data-tables/{id}` | yes | `dataTable:update` |
| `n8n.delete_data_table` | `DELETE /data-tables/{id}` | yes | `dataTable:delete` |
| `n8n.list_data_table_columns` | `GET /data-tables/{id}/columns` | | `dataTableColumn:read` |
| `n8n.create_data_table_column` | `POST /data-tables/{id}/columns` | yes | `dataTableColumn:create` |
| `n8n.update_data_table_column` | `PATCH /data-tables/{id}/columns/{columnId}` | yes | `dataTableColumn:update` |
| `n8n.delete_data_table_column` | `DELETE /data-tables/{id}/columns/{columnId}` | yes | `dataTableColumn:delete` |
| `n8n.list_data_table_rows` | `GET /data-tables/{id}/rows` | | `dataTableRow:read` |
| `n8n.insert_data_table_rows` | `POST /data-tables/{id}/rows` | yes | `dataTableRow:create` |
| `n8n.upsert_data_table_row` | `POST /data-tables/{id}/rows/upsert` | yes | `dataTableRow:upsert` |
| `n8n.update_data_table_rows` | `PATCH /data-tables/{id}/rows/update` | yes | `dataTableRow:update` |
| `n8n.clear_data_table_rows` | `DELETE /data-tables/{id}/rows/clear` | yes | `dataTableRow:delete` |
| `n8n.delete_data_table_rows` | `DELETE /data-tables/{id}/rows/delete` | yes | `dataTableRow:delete` |
| `n8n.list_roles` | `GET /roles` | | `role:list` |
| `n8n.get_role` | `GET /roles/{slug}` | | `role:read` |
| `n8n.create_role` | `POST /roles` (license) | yes | `role:manage` or `role:manageProject` |
| `n8n.update_role` | `PUT /roles/{slug}` (license) | yes | `role:manage` or `role:manageProject` |
| `n8n.delete_role` | `DELETE /roles/{slug}` (license) | yes | `role:manage` or `role:manageProject` |
| `n8n.get_source_control_status` | `GET /source-control/status` (license) | | `sourceControl:read` |
| `n8n.push_source_control` | `POST /source-control/push` (license) | yes | `sourceControl:push` |
| `n8n.pull_source_control` | `POST /source-control/pull` (license) | yes | `sourceControl:pull` |
| `n8n.list_community_packages` | `GET /community-packages` | | `communityPackage:list` |
| `n8n.install_community_package` | `POST /community-packages` | yes | `communityPackage:install` |
| `n8n.update_community_package` | `PATCH /community-packages/{name}` | yes | `communityPackage:update` |
| `n8n.uninstall_community_package` | `DELETE /community-packages/{name}` | yes | `communityPackage:uninstall` |
| `n8n.list_test_runs` | `GET /workflows/{id}/test-runs` | | `testRun:list` |
| `n8n.start_test_run` | `POST /workflows/{id}/test-runs` | yes | `testRun:create` (plus `workflow:execute` in the project) |
| `n8n.get_test_run` | `GET /workflows/{id}/test-runs/{runId}` | | `testRun:read` |
| `n8n.list_test_cases` | `GET /workflows/{id}/test-runs/{runId}/test-cases` | | `testRun:read` |
| `n8n.cancel_test_run` | `POST /workflows/{id}/test-runs/{runId}/cancel` | yes | `testRun:cancel` (plus `workflow:execute` in the project) |
| `n8n.get_insights_summary` | `GET /insights/summary` | | `insights:read` |
| `n8n.generate_audit` | `POST /audit` | | `securityAudit:generate` |
| `n8n.discover_api` | `GET /discover` | | none |
| `n8n.get_security_policy` | `GET /settings/security-policy` (license) | | `securitySettings:manage` |
| `n8n.update_security_policy` | `PUT /settings/security-policy` (license) | yes | `securitySettings:manage` |
| `n8n.list_role_mapping_rules` | `GET /role-mapping-rules` | | `roleMappingRule:list` |
| `n8n.create_role_mapping_rule` | `POST /role-mapping-rules` | yes | `roleMappingRule:create` |
| `n8n.move_role_mapping_rule` | `POST /role-mapping-rules/{id}/move` | yes | `roleMappingRule:update` |
| `n8n.update_role_mapping_rule` | `PATCH /role-mapping-rules/{id}` | yes | `roleMappingRule:update` |
| `n8n.delete_role_mapping_rule` | `DELETE /role-mapping-rules/{id}` | yes | `roleMappingRule:delete` |
| `n8n.get_ldap_config` | `GET /settings/ldap` (license) | | `ldap:manage` |
| `n8n.update_ldap_config` | `PUT /settings/ldap` (license) | yes | `ldap:manage` |
| `n8n.list_ldap_syncs` | `GET /settings/ldap/sync` (license) | | `ldap:sync` |
| `n8n.run_ldap_sync` | `POST /settings/ldap/sync` (license) | yes | `ldap:sync` |
| `n8n.get_saml_config` | `GET /settings/sso/saml` (license) | | `saml:manage` |
| `n8n.update_saml_config` | `PUT /settings/sso/saml` (license) | yes | `saml:manage` |
| `n8n.get_oidc_config` | `GET /settings/sso/oidc` (license) | | `oidc:manage` |
| `n8n.update_oidc_config` | `PUT /settings/sso/oidc` (license) | yes | `oidc:manage` |
| `n8n.get_otel_settings` | `GET /settings/otel` | | `otel:manage` |
| `n8n.update_otel_settings` | `PUT /settings/otel` | yes | `otel:manage` |
| `n8n.test_otel_trace` | `POST /settings/otel/test-trace` | yes | `otel:manage` |
| `n8n.list_log_streaming_event_types` | `GET /settings/log-streaming/event-types` (license) | | `eventBusDestination:list` |
| `n8n.list_log_streaming_destinations` | `GET /settings/log-streaming/destinations` (license) | | `eventBusDestination:list` |
| `n8n.get_log_streaming_destination` | `GET /settings/log-streaming/destinations/{id}` (license) | | `eventBusDestination:read` |
| `n8n.create_log_streaming_destination` | `POST /settings/log-streaming/destinations` (license) | yes | `eventBusDestination:create` |
| `n8n.update_log_streaming_destination` | `PUT /settings/log-streaming/destinations/{id}` (license) | yes | `eventBusDestination:read`, `eventBusDestination:update` |
| `n8n.delete_log_streaming_destination` | `DELETE /settings/log-streaming/destinations/{id}` (license) | yes | `eventBusDestination:delete` |
| `n8n.test_log_streaming_destination` | `POST /settings/log-streaming/destinations/{id}/test` (license) | yes | `eventBusDestination:test` |
| `n8n.get_node_type_instance_policy` | `GET /node-type-policies/instance` (license) | | `nodeTypePolicy:manage` |
| `n8n.update_node_type_instance_policy` | `PUT /node-type-policies/instance` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.get_node_type_project_policy` | `GET /node-type-policies/projects/{projectId}` (license) | | `nodeTypePolicy:manage` |
| `n8n.update_node_type_project_policy` | `PUT /node-type-policies/projects/{projectId}` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.list_node_type_policies` | `GET /node-type-policies/policies` (license) | | `nodeTypePolicy:manage` |
| `n8n.create_node_type_policy` | `POST /node-type-policies/policies` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.get_node_type_policy` | `GET /node-type-policies/policies/{id}` (license) | | `nodeTypePolicy:manage` |
| `n8n.update_node_type_policy` | `PUT /node-type-policies/policies/{id}` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.delete_node_type_policy` | `DELETE /node-type-policies/policies/{id}` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.get_node_type_policy_attachments` | `GET /node-type-policies/scopes/{scopeId}/attachments` (license) | | `nodeTypePolicy:manage` |
| `n8n.replace_node_type_policy_attachments` | `PUT /node-type-policies/scopes/{scopeId}/attachments` (license) | yes | `nodeTypePolicy:manage` |
| `n8n.get_credential_type_instance_policy` | `GET /credential-type-policies/instance` (license) | | `credentialTypePolicy:manage` |
| `n8n.update_credential_type_instance_policy` | `PUT /credential-type-policies/instance` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.get_credential_type_project_policy` | `GET /credential-type-policies/projects/{projectId}` (license) | | `credentialTypePolicy:manage` |
| `n8n.update_credential_type_project_policy` | `PUT /credential-type-policies/projects/{projectId}` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.list_credential_type_policies` | `GET /credential-type-policies/policies` (license) | | `credentialTypePolicy:manage` |
| `n8n.create_credential_type_policy` | `POST /credential-type-policies/policies` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.get_credential_type_policy` | `GET /credential-type-policies/policies/{id}` (license) | | `credentialTypePolicy:manage` |
| `n8n.update_credential_type_policy` | `PUT /credential-type-policies/policies/{id}` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.delete_credential_type_policy` | `DELETE /credential-type-policies/policies/{id}` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.get_credential_type_policy_attachments` | `GET /credential-type-policies/scopes/{scopeId}/attachments` (license) | | `credentialTypePolicy:manage` |
| `n8n.replace_credential_type_policy_attachments` | `PUT /credential-type-policies/scopes/{scopeId}/attachments` (license) | yes | `credentialTypePolicy:manage` |
| `n8n.list_promotion_providers` | `GET /promotions/providers` (license) | | `gitConnection:list` |
| `n8n.create_promotion_provider` | `POST /promotions/providers` (license) | yes | `gitConnection:create` |
| `n8n.get_promotion_provider` | `GET /promotions/providers/{id}` (license) | | `gitConnection:read` |
| `n8n.update_promotion_provider` | `PUT /promotions/providers/{id}` (license) | yes | `gitConnection:update` |
| `n8n.delete_promotion_provider` | `DELETE /promotions/providers/{id}` (license) | yes | `gitConnection:delete` |
| `n8n.list_promotion_repositories` | `GET /promotions/providers/{id}/repositories` (license) | | `gitConnection:discover` |
| `n8n.list_promotion_branches` | `GET /promotions/providers/{id}/repositories/{repoId}/branches` (license) | | `gitConnection:discover` |
| `n8n.list_promotion_connections` | `GET /promotions/connections` (license) | | `gitConnection:list` |
| `n8n.create_promotion_connection` | `POST /promotions/connections` (license) | yes | `gitConnection:create` |
| `n8n.get_promotion_connection` | `GET /promotions/connections/{id}` (license) | | `gitConnection:read` |
| `n8n.update_promotion_connection` | `PUT /promotions/connections/{id}` (license) | yes | `gitConnection:update` |
| `n8n.delete_promotion_connection` | `DELETE /promotions/connections/{id}` (license) | yes | `gitConnection:delete` |
| `n8n.set_promotion_apply_config` | `PUT /promotions/connections/{id}/configs/apply` (license) | yes | `gitConnection:update` |
| `n8n.set_promotion_promote_config` | `PUT /promotions/connections/{id}/configs/promote` (license) | yes | `gitConnection:update` |
| `n8n.delete_promotion_config` | `DELETE /promotions/connections/{id}/configs/{direction}` (license) | yes | `gitConnection:update` |
| `n8n.clone_promotion_checkout` | `POST /promotions/connections/{id}/{direction}/clone` (license) | yes | `gitConnection:clone` |
| `n8n.disconnect_promotion_checkout` | `POST /promotions/connections/{id}/{direction}/disconnect` (license) | yes | `gitConnection:clone` |
| `n8n.list_promotion_connection_projects` | `GET /promotions/connections/{id}/projects` (license) | | `gitConnection:read` |
| `n8n.link_promotion_project` | `POST /promotions/connections/{id}/projects/{projectId}` (license) | yes | `gitConnection:manageProjects` |
| `n8n.unlink_promotion_project` | `DELETE /promotions/connections/{id}/projects/{projectId}` (license) | yes | `gitConnection:manageProjects` |
| `n8n.promote_package` | `POST /promotions/connections/{id}/promote` (license) | yes | `gitConnection:push` |
| `n8n.apply_package` | `POST /promotions/connections/{id}/apply` (license) | yes | `gitConnection:pull` |
| `n8n.continue_apply_package` | `POST /promotions/connections/{id}/apply/continue` (license) | yes | `gitConnection:pull` |
| `n8n.list_promotion_changes` | `GET /promotions/projects/{projectId}/changes/{direction}` (license) | | `gitConnection:push` or `gitConnection:pull` |
| `n8n.promote_project_selection` | `POST /promotions/projects/{projectId}/promote` (license) | yes | `gitConnection:push` |
| `n8n.apply_project_selection` | `POST /promotions/projects/{projectId}/apply` (license) | yes | `gitConnection:pull` |
| `n8n.continue_apply_project_selection` | `POST /promotions/projects/{projectId}/apply/continue` (license) | yes | `gitConnection:pull` |

The sections below give full schemas for the original capabilities. Newer
capabilities are documented by the table above and their `parameter_schema`
in `connector-n8n/capabilities.py`.

### `n8n.list_workflows`
- **Description:** Workflows on the instance. Resolver source for `workflow_id`.
- **HTTP:** `GET /api/v1/workflows`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {
    "active": {"type": "boolean", "description": "Filter by active state"},
    "tags": {"type": "string", "description": "Comma-separated tag names"},
    "name": {"type": "string", "description": "Substring filter on name"},
    "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
    "cursor": {"type": "string"}
  }}
  ```
- **Returns:** `{data: [{id, name, active, createdAt, updatedAt, tags}], nextCursor}`.

### `n8n.get_workflow`
- **Description:** Full workflow definition (nodes + connections).
- **HTTP:** `GET /api/v1/workflows/{workflow_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"}
  }}
  ```
- **Returns:** `{id, name, active, nodes, connections, settings, staticData, tags}`.

### `n8n.create_workflow`
- **Description:** Create a workflow from a JSON definition.
- **HTTP:** `POST /api/v1/workflows`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["name", "nodes", "connections"], "properties": {
    "name": {"type": "string", "minLength": 1, "maxLength": 128},
    "nodes": {"type": "array", "description": "n8n node definitions", "items": {"type": "object"}},
    "connections": {"type": "object", "description": "Node connection graph"},
    "settings": {"type": "object"},
    "staticData": {"type": "object"},
    "idempotency_key": {"type": "string", "description": "Optional retry key"}
  }}
  ```
- **Returns:** Created workflow object.

### `n8n.update_workflow`
- **Description:** Replace a workflow definition (full PUT).
- **HTTP:** `PUT /api/v1/workflows/{workflow_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id", "name", "nodes", "connections"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"},
    "name": {"type": "string"},
    "nodes": {"type": "array", "items": {"type": "object"}},
    "connections": {"type": "object"},
    "settings": {"type": "object"},
    "staticData": {"type": "object"}
  }}
  ```
- **Returns:** Updated workflow.

### `n8n.delete_workflow`
- **Description:** Delete a workflow. Destructive.
- **HTTP:** `DELETE /api/v1/workflows/{workflow_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"}
  }}
  ```
- **Returns:** `{id}`.

### `n8n.activate_workflow`
- **Description:** Activate a workflow (start its trigger).
- **HTTP:** `POST /api/v1/workflows/{workflow_id}/activate`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"}
  }}
  ```
- **Returns:** Updated workflow.

### `n8n.deactivate_workflow`
- **Description:** Deactivate a workflow.
- **HTTP:** `POST /api/v1/workflows/{workflow_id}/deactivate`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"}
  }}
  ```
- **Returns:** Updated workflow.

### `n8n.list_executions`
- **Description:** Past execution history, optionally filtered by workflow.
- **HTTP:** `GET /api/v1/executions`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {
    "workflowId": {"type": "string",
                   "x-enum-from": "n8n.list_workflows",
                   "x-enum-value-path": "$.data[*].id",
                   "x-enum-label-path": "$.data[*].name"},
    "status": {"type": "string", "enum": ["error", "success", "waiting"]},
    "includeData": {"type": "boolean", "default": false, "description": "Include node execution data (verbose)"},
    "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
    "cursor": {"type": "string"}
  }}
  ```
- **Returns:** `{data: [{id, finished, mode, startedAt, stoppedAt, status, workflowId, retryOf}], nextCursor}`.

### `n8n.get_execution`
- **Description:** Execution detail including per-node outputs (if `includeData=true`).
- **HTTP:** `GET /api/v1/executions/{execution_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["execution_id"], "properties": {
    "execution_id": {"type": "string"},
    "includeData": {"type": "boolean", "default": true}
  }}
  ```
- **Returns:** Execution object with `data.resultData.runData`.

### `n8n.delete_execution`
- **Description:** Delete an execution record.
- **HTTP:** `DELETE /api/v1/executions/{execution_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["execution_id"], "properties": {
    "execution_id": {"type": "string"}
  }}
  ```
- **Returns:** `{id}`.

### `n8n.list_tags`
- **Description:** Tags on the instance.
- **HTTP:** `GET /api/v1/tags`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {
    "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
    "cursor": {"type": "string"}
  }}
  ```
- **Returns:** `{data: [{id, name, createdAt, updatedAt}]}`.

### `n8n.create_tag`
- **Description:** Create a tag.
- **HTTP:** `POST /api/v1/tags`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["name"], "properties": {
    "name": {"type": "string", "minLength": 1, "maxLength": 50},
    "idempotency_key": {"type": "string", "description": "Optional retry key"}
  }}
  ```
- **Returns:** Tag object.

### `n8n.update_workflow_tags`
- **Description:** Replace the set of tags on a workflow.
- **HTTP:** `PUT /api/v1/workflows/{workflow_id}/tags`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["workflow_id", "tag_ids"], "properties": {
    "workflow_id": {"type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name"},
    "tag_ids": {"type": "array", "items": {"type": "string",
                "x-enum-from": "n8n.list_tags",
                "x-enum-value-path": "$.data[*].id",
                "x-enum-label-path": "$.data[*].name"}}
  }}
  ```
- **Returns:** Updated tag list.

### `n8n.list_credentials_schemas`
- **Description:** List credential schema types (e.g. `slackApi`, `httpHeaderAuth`). Used to author workflows that need credentials.
- **HTTP:** `GET /api/v1/credentials/schema/{credentialTypeName}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["credentialTypeName"], "properties": {
    "credentialTypeName": {"type": "string", "description": "Credential type slug (e.g. slackApi)"}
  }}
  ```
- **Returns:** JSON Schema of the credential's required fields.

### `n8n.create_credential`
- **Description:** Store a credential on the instance. Sensitive; spec includes for completeness — operators can forbid via policy.
- **HTTP:** `POST /api/v1/credentials`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["name", "type", "data"], "properties": {
    "name": {"type": "string", "minLength": 1, "maxLength": 128},
    "type": {"type": "string", "description": "Credential type slug"},
    "data": {"type": "object", "description": "Credential field values (shape varies by type)"},
    "idempotency_key": {"type": "string", "description": "Optional retry key"}
  }}
  ```
- **Returns:** `{id, name, type, createdAt}` (no `data` echoed back).

### `n8n.delete_credential`
- **Description:** Delete a stored credential.
- **HTTP:** `DELETE /api/v1/credentials/{credential_id}`
- **Parameter schema:**
  ```json
  {"type": "object", "required": ["credential_id"], "properties": {
    "credential_id": {"type": "string"}
  }}
  ```
- **Returns:** `{id}`.

### `n8n.list_users`
- **Description:** Users on the instance (Enterprise feature).
- **HTTP:** `GET /api/v1/users`
- **Parameter schema:**
  ```json
  {"type": "object", "properties": {
    "limit": {"type": "integer", "minimum": 1, "maximum": 250, "default": 100},
    "cursor": {"type": "string"}
  }}
  ```
- **Returns:** `{data: [{id, email, firstName, lastName, isPending}]}`.

## Verify method

**Probe:** `n8n.list_workflows` with `limit=1` (`GET {instance_url}/api/v1/workflows?limit=1`), called once via `probe_verify`. No other capability is tried. Works against any instance regardless of contents.

**Credentials exercised:** the stored `X-N8N-API-KEY` (note the dashes and casing — not `Authorization`) AND the stored `instance_url` (verify is the single canonical check that the URL is reachable and the API path is enabled).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN`. If the response body mentions "public API disabled" the operator needs to set `N8N_PUBLIC_API_DISABLED=false` on their Community Edition instance — surface that hint verbatim in the error.
- 429 → `RATE_LIMITED` (transient; n8n Cloud limits depend on tier, self-hosted is unlimited so this rarely fires).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused / timeout / 404-with-non-JSON-body → `NETWORK_ERROR` with the `instance_url` surfaced (mistyped URL or instance unreachable).

SSRF defense (HTTPS-only, deny-list for 127/8, link-local, metadata hosts) is implemented in the adapter; see `_platform-changes.md` §4 for the shared pattern.

## Provider notes

- Auth header is `X-N8N-API-KEY` — note the dashes and casing.
- Instance URL handling: adapter strips trailing `/`, rejects `http://` for non-localhost, prepends `/api/v1/` for every call. Validation lives in the adapter, not the schema, because the URL is a credential field.
- n8n Public API is not enabled by default on every install. On Community Edition it requires `N8N_PUBLIC_API_DISABLED=false`; on Cloud it's always on. 401 with "public API disabled" message → return `INVALID_TOKEN` with the upstream text.
- `nodes` / `connections` shapes are large and recursive. Spec leaves them as open objects — n8n will validate.
- Webhook-triggered workflows can be invoked by hitting their webhook URL, not by an API call to "execute" — the public API has no general "run workflow" endpoint. To trigger, agents must hit the workflow's webhook URL directly (which isn't surfaced via this API). Add `n8n.get_workflow_webhook_url` if/when n8n exposes it.
- Rate limit: n8n Cloud limits depend on tier; self-hosted unlimited. 429 → `RATE_LIMITED`.

