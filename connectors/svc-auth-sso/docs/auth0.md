# Auth0 Connector Spec

**Provider ID:** `auth0`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowAPIKey` (Auth0 Machine-to-Machine — OAuth 2.0 Client Credentials grant performed inside the adapter)
**Status:** Spec draft — 2026-05-29

## Summary
Manage an Auth0 tenant via the Management API v2: users and their MFA, sessions and effective access; groups and roles; organizations; applications, client grants and APIs; connection keys, SCIM and directory provisioning; Actions and Actions modules; Forms, flows and Flows Vault connections; event streams; signing, encryption and network ACL keys; network ACLs; rate limit policies; log streams; custom domains; branding, themes and phone notification providers and templates; email provider and templates; client, connection, user attribute, token exchange and self-service SSO profiles; CIMD clients; AI agents; portals; experiments and feature flags; verifiable credential templates; tenant, prompt, Guardian MFA, risk, supplemental signal and attack protection settings; and tenant audit logs. The connector pins the tenant via `tenant_domain` in credentials, so a single grant can never pivot across orgs. Read scope covers the full identity inventory and audit trail; write scope adds user lifecycle and authorization-grant operations.

## Provider config

```go
"auth0": {
    ID:          "auth0",
    DisplayName: "Auth0",
    Description: "Manage Auth0 users, connections, clients, roles, and audit logs",
    Category:    CategoryDevTools,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "tenant_domain", Label: "Tenant Domain", HelpText: "Your Auth0 tenant domain, e.g. yourtenant.us.auth0.com (no https:// prefix)."},
        {Name: "client_id", Label: "M2M Client ID", HelpText: "Use credentials from a Machine-to-Machine application authorized for the Auth0 Management API. The adapter exchanges these for a short-lived management token via OAuth2 Client Credentials.", DocURL: "https://auth0.com/docs/get-started/applications/application-credentials"},
        {Name: "client_secret", Label: "M2M Client Secret", DocURL: "https://auth0.com/docs/get-started/applications/application-credentials"},
    },
},
```

## Auth setup (operator notes)

Auth0 Management API access uses the OAuth 2.0 Client Credentials grant against the *tenant's own* `/oauth/token` endpoint. There is no platform-level Auth0 application in Constellation's Auth0 — credentials are wholly tenant-owned.

User steps:

1. Sign in to the Auth0 dashboard for the target tenant (`https://manage.auth0.com`).
2. **Applications → Applications → Create Application**, type `Machine to Machine Applications`. Authorize it against the **Auth0 Management API**.
3. On the **APIs → Auth0 Management API → Machine to Machine Applications** tab, expand the new app and grant the permissions the connector needs. Recommended minimum for the read scope: `read:users`, `read:users_app_metadata`, `read:connections`, `read:clients`, `read:roles`, `read:logs`, `read:logs_users`. For write scope, additionally grant `create:users`, `delete:users`, `update:users_app_metadata`, and `create:role_members`.
4. Copy the application's **Domain** (e.g. `acme.us.auth0.com`), **Client ID**, and **Client Secret** into the Connect modal. Domain must be the bare hostname — the adapter rejects URLs.

The adapter caches the M2M access token per `(client_id, tenant_domain)` for 24 h with a 60 s refresh skew; on 401 it evicts and retries once.

## Capabilities

Adapter file: [`svc-auth-sso/connector-auth0/adapter.py`](../../../svc-auth-sso/connector-auth0/adapter.py). Schema reference: [`svc-auth-sso/connector-auth0/SCHEMA.md`](../../../svc-auth-sso/connector-auth0/SCHEMA.md).

| Capability | HTTP | Scope | Notes |
|---|---|---|---|
| `auth0.list_users` | `GET /api/v2/users` | `read` | `q` is a Lucene-like search expression — unconstrainable read surface. |
| `auth0.get_user` | `GET /api/v2/users/{user_id}` | `read` | `user_id` carries the strategy prefix (`auth0|...`, `google-oauth2|...`). |
| `auth0.create_user` | `POST /api/v2/users` | `write` | Destructive (identity provisioning); requires `confirm: true`. `connection` required. `user_metadata`/`app_metadata` are free-form objects; `app_metadata` is authorization-relevant. |
| `auth0.delete_user` | `DELETE /api/v2/users/{user_id}` | `write` | Destructive (irreversible); requires `confirm: true`. |
| `auth0.list_connections` | `GET /api/v2/connections` | `read` | Filter by `strategy[]` / `name`. |
| `auth0.list_clients` | `GET /api/v2/clients` | `read` | Filter by `app_type[]`, `is_global`, `is_first_party`. |
| `auth0.list_roles` | `GET /api/v2/roles` | `read` | Resolver feed for `assign_roles_to_user.roles`. |
| `auth0.assign_roles_to_user` | `POST /api/v2/users/{user_id}/roles` | `write` | Destructive (authorization-grant surface); requires `confirm: true`. Role IDs match `^rol_[A-Za-z0-9]+$`. |
| `auth0.list_logs` | `GET /api/v2/logs` | `read` | Logs contain PII and security events. `q` is a Lucene-like log filter. |
| `auth0.get_user_logs` | `GET /api/v2/users/{user_id}/logs` | `read` | Same PII sensitivity. |
| `auth0.list_user_roles` | `GET /api/v2/users/{user_id}/roles` | `read` | Audit-friendly view of a user's role assignments. |
| `auth0.list_user_permissions` | `GET /api/v2/users/{user_id}/permissions` | `read` | Direct (non-role) permission grants on a user. |
| `auth0.list_role_users` | `GET /api/v2/roles/{role_id}/users` | `read` | Reverse lookup — who holds a given role. |
| `auth0.list_role_permissions` | `GET /api/v2/roles/{role_id}/permissions` | `read` | Permissions baked into a role. |
| `auth0.list_organizations` | `GET /api/v2/organizations` | `read` | Auth0 Organizations (multi-tenant feature) — list orgs in the tenant. |
| `auth0.list_user_organizations` | `GET /api/v2/users/{user_id}/organizations` | `read` | Orgs a user is a member of. |
| `auth0.list_actions` | `GET /api/v2/actions/actions` | `read` | List Actions (tenant-side rules engine). Read-only. |
| `auth0.list_resource_servers` | `GET /api/v2/resource-servers` | `read` | List APIs (resource servers) and their scopes. |
| `auth0.update_user` | `PATCH /api/v2/users/{user_id}` | `write` | Destructive (mutates identity); requires `confirm: true`. `app_metadata` writes are authorization-relevant. |
| `auth0.remove_user_roles` | `DELETE /api/v2/users/{user_id}/roles` | `write` | Destructive (revokes role grants); requires `confirm: true`. Pairs with `assign_roles_to_user`. |
| `auth0.get_users_by_email` | `GET /api/v2/users-by-email` | `read` | Needs `read:users`. Exact, case-insensitive email match. |
| `auth0.assign_user_permissions` | `POST /api/v2/users/{user_id}/permissions` | `write` | Needs `update:users`. Destructive (direct authorization grant). |
| `auth0.remove_user_permissions` | `DELETE /api/v2/users/{user_id}/permissions` | `write` | Needs `update:users`. Destructive. |
| `auth0.list_user_enrollments` | `GET /api/v2/users/{user_id}/enrollments` | `read` | Needs `read:users`. Guardian MFA enrollments. |
| `auth0.list_user_authentication_methods` | `GET /api/v2/users/{user_id}/authentication-methods` | `read` | Needs `read:authentication_methods`. Envelope key renamed to `authentication_methods`. `totp_secret` is dropped. |
| `auth0.get_user_authentication_method` | `GET /api/v2/users/{user_id}/authentication-methods/{authentication_method_id}` | `read` | Needs `read:authentication_methods`. `totp_secret` is dropped. |
| `auth0.delete_user_authentication_method` | `DELETE /api/v2/users/{user_id}/authentication-methods/{authentication_method_id}` | `write` | Needs `delete:authentication_methods`. Destructive. |
| `auth0.delete_user_authentication_methods` | `DELETE /api/v2/users/{user_id}/authentication-methods` | `write` | Needs `delete:authentication_methods`. Destructive (all factors). |
| `auth0.delete_user_authenticators` | `DELETE /api/v2/users/{user_id}/authenticators` | `write` | Needs `delete:guardian_enrollments`. Destructive (all MFA plus recovery codes). |
| `auth0.delete_user_multifactor_provider` | `DELETE /api/v2/users/{user_id}/multifactor/{provider}` | `write` | Needs `update:users`. `provider` is `duo` or `google-authenticator`. |
| `auth0.invalidate_user_remember_browser` | `POST /api/v2/users/{user_id}/multifactor/actions/invalidate-remember-browser` | `write` | Needs `update:users`. |
| `auth0.list_user_sessions` | `GET /api/v2/users/{user_id}/sessions` | `read` | Needs `read:sessions`. Checkpoint pagination (`from` + `take`, returns `next`). |
| `auth0.delete_user_sessions` | `DELETE /api/v2/users/{user_id}/sessions` | `write` | Needs `delete:sessions`. Destructive (logs the user out everywhere). |
| `auth0.list_user_refresh_tokens` | `GET /api/v2/users/{user_id}/refresh-tokens` | `read` | Needs `read:refresh_tokens`. Metadata only; Auth0 never returns token values. Key renamed to `refresh_tokens`. |
| `auth0.delete_user_refresh_tokens` | `DELETE /api/v2/users/{user_id}/refresh-tokens` | `write` | Needs `delete:refresh_tokens`. Destructive. |
| `auth0.revoke_user_access` | `POST /api/v2/users/{user_id}/revoke-access` | `write` | Needs `delete:sessions, delete:refresh_tokens`. Optional `session_id`, `preserve_refresh_tokens`. |
| `auth0.clear_user_risk_assessments` | `POST /api/v2/users/{user_id}/risk-assessments/clear` | `write` | Needs `update:users`. |
| `auth0.get_user_blocks` | `GET /api/v2/user-blocks/{user_id}` | `read` | Needs `read:users`. Brute force blocks. |
| `auth0.unblock_user` | `DELETE /api/v2/user-blocks/{user_id}` | `write` | Needs `update:users`. |
| `auth0.get_user_blocks_by_identifier` | `GET /api/v2/user-blocks?identifier=` | `read` | Needs `read:users`. |
| `auth0.unblock_user_by_identifier` | `DELETE /api/v2/user-blocks?identifier=` | `write` | Needs `update:users`. |
| `auth0.check_ip_blocked` | `GET /api/v2/anomaly/blocks/ips/{ip}` | `read` | Needs `read:anomaly_blocks`. A 404 maps to `blocked: false`. `ip` is parsed as an IP address before use. |
| `auth0.unblock_ip` | `DELETE /api/v2/anomaly/blocks/ips/{ip}` | `write` | Needs `delete:anomaly_blocks`. |
| `auth0.get_role` | `GET /api/v2/roles/{role_id}` | `read` | Needs `read:roles`. |
| `auth0.create_role` | `POST /api/v2/roles` | `write` | Needs `create:roles`. |
| `auth0.update_role` | `PATCH /api/v2/roles/{role_id}` | `write` | Needs `update:roles`. |
| `auth0.delete_role` | `DELETE /api/v2/roles/{role_id}` | `write` | Needs `delete:roles`. Destructive (holders lose its permissions). |
| `auth0.add_role_permissions` | `POST /api/v2/roles/{role_id}/permissions` | `write` | Needs `update:roles`. Authorization grant to every holder. |
| `auth0.remove_role_permissions` | `DELETE /api/v2/roles/{role_id}/permissions` | `write` | Needs `update:roles`. |
| `auth0.assign_role_users` | `POST /api/v2/roles/{role_id}/users` | `write` | Needs `create:role_members`. Authorization grant. |
| `auth0.get_organization` | `GET /api/v2/organizations/{organization_id}` | `read` | Needs `read:organizations`. |
| `auth0.get_organization_by_name` | `GET /api/v2/organizations/name/{name}` | `read` | Needs `read:organizations`. |
| `auth0.create_organization` | `POST /api/v2/organizations` | `write` | Needs `create:organizations`. `enabled_connections` also needs `create:organization_connections`. |
| `auth0.update_organization` | `PATCH /api/v2/organizations/{organization_id}` | `write` | Needs `update:organizations`. |
| `auth0.delete_organization` | `DELETE /api/v2/organizations/{organization_id}` | `write` | Needs `delete:organizations`. Destructive (irreversible). |
| `auth0.list_organization_members` | `GET /api/v2/organizations/{organization_id}/members` | `read` | Needs `read:organization_members`. Offset or checkpoint pagination. |
| `auth0.add_organization_members` | `POST /api/v2/organizations/{organization_id}/members` | `write` | Needs `create:organization_members`. |
| `auth0.remove_organization_members` | `DELETE /api/v2/organizations/{organization_id}/members` | `write` | Needs `delete:organization_members`. |
| `auth0.list_organization_member_roles` | `GET /api/v2/organizations/{organization_id}/members/{user_id}/roles` | `read` | Needs `read:organization_member_roles`. |
| `auth0.assign_organization_member_roles` | `POST /api/v2/organizations/{organization_id}/members/{user_id}/roles` | `write` | Needs `create:organization_member_roles`. Authorization grant. |
| `auth0.remove_organization_member_roles` | `DELETE /api/v2/organizations/{organization_id}/members/{user_id}/roles` | `write` | Needs `delete:organization_member_roles`. |
| `auth0.list_organization_invitations` | `GET /api/v2/organizations/{organization_id}/invitations` | `read` | Needs `read:organization_invitations`. `invitation_url` is dropped (it carries the invite ticket). |
| `auth0.get_organization_invitation` | `GET /api/v2/organizations/{organization_id}/invitations/{invitation_id}` | `read` | Needs `read:organization_invitations`. `invitation_url` is dropped. |
| `auth0.create_organization_invitation` | `POST /api/v2/organizations/{organization_id}/invitations` | `write` | Needs `create:organization_invitations`. Sends the invite email by default; `invitation_url` is dropped. |
| `auth0.delete_organization_invitation` | `DELETE /api/v2/organizations/{organization_id}/invitations/{invitation_id}` | `write` | Needs `delete:organization_invitations`. |
| `auth0.list_organization_connections` | `GET /api/v2/organizations/{organization_id}/enabled_connections` | `read` | Needs `read:organization_connections`. |
| `auth0.get_organization_connection` | `GET /api/v2/organizations/{organization_id}/enabled_connections/{connection_id}` | `read` | Needs `read:organization_connections`. |
| `auth0.add_organization_connection` | `POST /api/v2/organizations/{organization_id}/enabled_connections` | `write` | Needs `create:organization_connections`. |
| `auth0.update_organization_connection` | `PATCH /api/v2/organizations/{organization_id}/enabled_connections/{connection_id}` | `write` | Needs `update:organization_connections`. |
| `auth0.remove_organization_connection` | `DELETE /api/v2/organizations/{organization_id}/enabled_connections/{connection_id}` | `write` | Needs `delete:organization_connections`. |
| `auth0.get_client` | `GET /api/v2/clients/{client_id}` | `read` | Needs `read:clients`. Drops `client_secret`, `signing_keys`, `addons` (addons hold third-party keys). |
| `auth0.create_client` | `POST /api/v2/clients` | `write` | Needs `create:clients`. Same scrub; the new secret is read in the dashboard. Typed subset of settings only. `agent_id` links an AI agent. |
| `auth0.update_client` | `PATCH /api/v2/clients/{client_id}` | `write` | Needs `update:clients`. Same scrub. Cannot set `client_secret` or addons. `agent_id` links an AI agent; null unlinks it. |
| `auth0.delete_client` | `DELETE /api/v2/clients/{client_id}` | `write` | Needs `delete:clients`. Destructive (irreversible). |
| `auth0.rotate_client_secret` | `POST /api/v2/clients/{client_id}/rotate-secret` | `write` | Needs `update:client_keys`. Destructive. The new secret is scrubbed; use for incident response. |
| `auth0.list_client_credentials` | `GET /api/v2/clients/{client_id}/credentials` | `read` | Needs `read:client_credentials`. Public keys and certificates only. |
| `auth0.get_client_credential` | `GET /api/v2/clients/{client_id}/credentials/{credential_id}` | `read` | Needs `read:client_credentials`. |
| `auth0.create_client_credential` | `POST /api/v2/clients/{client_id}/credentials` | `write` | Needs `create:client_credentials`. Public material (`pem`) only. |
| `auth0.update_client_credential` | `PATCH /api/v2/clients/{client_id}/credentials/{credential_id}` | `write` | Needs `update:client_credentials`. `expires_at` required; null clears it. |
| `auth0.delete_client_credential` | `DELETE /api/v2/clients/{client_id}/credentials/{credential_id}` | `write` | Needs `delete:client_credentials`. |
| `auth0.list_client_grants` | `GET /api/v2/client-grants` | `read` | Needs `read:client_grants`. Offset or checkpoint pagination. |
| `auth0.get_client_grant` | `GET /api/v2/client-grants/{client_grant_id}` | `read` | Needs `read:client_grants`. |
| `auth0.create_client_grant` | `POST /api/v2/client-grants` | `write` | Needs `create:client_grants`. Authorization grant (app to API). |
| `auth0.update_client_grant` | `PATCH /api/v2/client-grants/{client_grant_id}` | `write` | Needs `update:client_grants`. |
| `auth0.delete_client_grant` | `DELETE /api/v2/client-grants/{client_grant_id}` | `write` | Needs `delete:client_grants`. |
| `auth0.list_client_grant_organizations` | `GET /api/v2/client-grants/{client_grant_id}/organizations` | `read` | Needs `read:organization_client_grants`. |
| `auth0.get_resource_server` | `GET /api/v2/resource-servers/{resource_server_id}` | `read` | Needs `read:resource_servers`. Drops `signing_secret`. |
| `auth0.create_resource_server` | `POST /api/v2/resource-servers` | `write` | Needs `create:resource_servers`. Drops `signing_secret`; cannot set one. |
| `auth0.update_resource_server` | `PATCH /api/v2/resource-servers/{resource_server_id}` | `write` | Needs `update:resource_servers`. `scopes` replaces the whole list. |
| `auth0.delete_resource_server` | `DELETE /api/v2/resource-servers/{resource_server_id}` | `write` | Needs `delete:resource_servers`. Destructive (irreversible). |
| `auth0.get_log` | `GET /api/v2/logs/{log_id}` | `read` | Needs `read:logs`. PII. |
| `auth0.get_active_users_count` | `GET /api/v2/stats/active-users` | `read` | Needs `read:stats`. Last 30 days. |
| `auth0.get_daily_stats` | `GET /api/v2/stats/daily` | `read` | Needs `read:stats`. `from`/`to` are `YYYYMMDD`. |
| `auth0.list_grants` | `GET /api/v2/grants` | `read` | Needs `read:grants`. User consent grants. |
| `auth0.delete_grant` | `DELETE /api/v2/grants/{grant_id}` | `write` | Needs `delete:grants`. |
| `auth0.delete_user_grants` | `DELETE /api/v2/grants?user_id=` | `write` | Needs `delete:grants`. All grants of one user. |
| `auth0.list_device_credentials` | `GET /api/v2/device-credentials` | `read` | Needs `read:device_credentials`. No credential values are returned. |
| `auth0.delete_device_credential` | `DELETE /api/v2/device-credentials/{device_credential_id}` | `write` | Needs `delete:device_credentials`. |
| `auth0.get_session` | `GET /api/v2/sessions/{session_id}` | `read` | Needs `read:sessions`. |
| `auth0.delete_session` | `DELETE /api/v2/sessions/{session_id}` | `write` | Needs `delete:sessions`. |
| `auth0.revoke_session` | `POST /api/v2/sessions/{session_id}/revoke` | `write` | Needs `delete:sessions, delete:refresh_tokens`. Also revokes linked refresh tokens. |
| `auth0.list_refresh_tokens` | `GET /api/v2/refresh-tokens` | `read` | Needs `read:refresh_tokens`. Metadata only. Checkpoint pagination. |
| `auth0.get_refresh_token` | `GET /api/v2/refresh-tokens/{refresh_token_id}` | `read` | Needs `read:refresh_tokens`. Metadata only. |
| `auth0.delete_refresh_token` | `DELETE /api/v2/refresh-tokens/{refresh_token_id}` | `write` | Needs `delete:refresh_tokens`. |
| `auth0.revoke_refresh_tokens` | `POST /api/v2/refresh-tokens/revoke` | `write` | Needs `delete:refresh_tokens`. Needs at least one of `ids`, `user_id`, `client_id`, `audience`. |
| `auth0.get_job` | `GET /api/v2/jobs/{job_id}` | `read` | Needs `read:users`. Export jobs carry a signed `location` download URL when done. |
| `auth0.list_job_errors` | `GET /api/v2/jobs/{job_id}/errors` | `read` | Needs `read:users`. A 204 returns `errors: []`. |
| `auth0.create_users_export` | `POST /api/v2/jobs/users-exports` | `write` | Needs `read:users`. Destructive flag set: bulk-moves user PII into a downloadable file. |
| `auth0.send_verification_email` | `POST /api/v2/jobs/verification-email` | `write` | Needs `update:users`. Sends email. |
| `auth0.get_action` | `GET /api/v2/actions/actions/{action_id}` | `read` | Needs `read:actions`. Secrets reduced to `name`/`updated_at`. |
| `auth0.create_action` | `POST /api/v2/actions/actions` | `write` | Needs `create:actions`. Secret values are write-only. |
| `auth0.update_action` | `PATCH /api/v2/actions/actions/{action_id}` | `write` | Needs `update:actions`. Changes the draft only. |
| `auth0.delete_action` | `DELETE /api/v2/actions/actions/{action_id}` | `write` | Needs `delete:actions`. `force` also unbinds it. |
| `auth0.deploy_action` | `POST /api/v2/actions/actions/{action_id}/deploy` | `write` | Needs `create:actions`. Makes the draft live. |
| `auth0.test_action` | `POST /api/v2/actions/actions/{action_id}/test` | `write` | Needs `create:actions`. Runs tenant code; flagged destructive since it may have side effects. |
| `auth0.list_action_versions` | `GET /api/v2/actions/actions/{action_id}/versions` | `read` | Needs `read:actions`. |
| `auth0.get_action_version` | `GET /api/v2/actions/actions/{action_id}/versions/{version_id}` | `read` | Needs `read:actions`. |
| `auth0.deploy_action_version` | `POST /api/v2/actions/actions/{action_id}/versions/{version_id}/deploy` | `write` | Needs `create:actions`. Rollback. |
| `auth0.get_action_execution` | `GET /api/v2/actions/executions/{execution_id}` | `read` | Needs `read:actions`. |
| `auth0.list_action_triggers` | `GET /api/v2/actions/triggers` | `read` | Needs `read:actions`. |
| `auth0.list_trigger_bindings` | `GET /api/v2/actions/triggers/{trigger_id}/bindings` | `read` | Needs `read:actions`. |
| `auth0.update_trigger_bindings` | `PATCH /api/v2/actions/triggers/{trigger_id}/bindings` | `write` | Needs `update:actions`. Replaces the whole ordered list. |
| `auth0.get_attack_protection_setting` | `GET /api/v2/attack-protection/{feature}` | `read` | Needs `read:attack_protection`. `feature` is an enum of the four features below. |
| `auth0.update_brute_force_protection` | `PATCH /api/v2/attack-protection/brute-force-protection` | `write` | Needs `update:attack_protection`. |
| `auth0.update_suspicious_ip_throttling` | `PATCH /api/v2/attack-protection/suspicious-ip-throttling` | `write` | Needs `update:attack_protection`. |
| `auth0.update_breached_password_detection` | `PATCH /api/v2/attack-protection/breached-password-detection` | `write` | Needs `update:attack_protection`. |
| `auth0.update_bot_detection` | `PATCH /api/v2/attack-protection/bot-detection` | `write` | Needs `update:attack_protection`. |
| `auth0.list_groups` | `GET /api/v2/groups` | `read` | Needs `read:groups`. Offset or checkpoint pagination. |
| `auth0.get_group` | `GET /api/v2/groups/{group_id}` | `read` | Needs `read:groups`. |
| `auth0.delete_group` | `DELETE /api/v2/groups/{group_id}` | `write` | Needs `delete:groups`. |
| `auth0.list_group_members` | `GET /api/v2/groups/{group_id}/members` | `read` | Needs `read:group_members`. |
| `auth0.list_group_roles` | `GET /api/v2/groups/{group_id}/roles` | `read` | Needs `read:group_roles`. |
| `auth0.assign_group_roles` | `POST /api/v2/groups/{group_id}/roles` | `write` | Needs `create:group_roles`. Authorization grant. |
| `auth0.remove_group_roles` | `DELETE /api/v2/groups/{group_id}/roles` | `write` | Needs `delete:group_roles`. |
| `auth0.list_role_groups` | `GET /api/v2/roles/{role_id}/groups` | `read` | Needs `read:group_roles`. |
| `auth0.assign_role_groups` | `POST /api/v2/roles/{role_id}/groups` | `write` | Needs `create:group_roles`. Authorization grant. |
| `auth0.remove_role_groups` | `DELETE /api/v2/roles/{role_id}/groups` | `write` | Needs `delete:group_roles`. |
| `auth0.list_user_groups` | `GET /api/v2/users/{user_id}/groups` | `read` | Needs `read:groups`. |
| `auth0.list_user_effective_roles` | `GET /api/v2/users/{user_id}/effective-roles` | `read` | Needs `read:user_effective_roles`. |
| `auth0.list_user_role_source_groups` | `GET /api/v2/users/{user_id}/effective-roles/sources/groups` | `read` | Needs `read:user_role_source_groups`. |
| `auth0.list_user_effective_permissions` | `GET /api/v2/users/{user_id}/effective-permissions` | `read` | Needs `read:user_effective_permissions`. |
| `auth0.list_user_permission_source_roles` | `GET /api/v2/users/{user_id}/effective-permissions/sources/effective-roles` | `read` | Needs `read:user_permission_source_roles`. |
| `auth0.list_user_connected_accounts` | `GET /api/v2/users/{user_id}/connected-accounts` | `read` | Needs `read:users`. |
| `auth0.list_user_consent_signing_keys` | `GET /api/v2/users/{user_id}/consent-signing-keys` | `read` | Needs `read:users`. |
| `auth0.get_user_consent_signing_key` | `GET /api/v2/users/{user_id}/consent-signing-keys/{kid}` | `read` | Needs `read:users`. |
| `auth0.delete_user_consent_signing_key` | `DELETE /api/v2/users/{user_id}/consent-signing-keys/{kid}` | `write` | Needs `update:users`. |
| `auth0.create_user_authentication_method` | `POST /api/v2/users/{user_id}/authentication-methods` | `write` | Needs `create:authentication_methods`. `totp_secret` is dropped from the response. |
| `auth0.update_user_authentication_method` | `PATCH /api/v2/users/{user_id}/authentication-methods/{authentication_method_id}` | `write` | Needs `update:authentication_methods`. |
| `auth0.replace_user_authentication_methods` | `PUT /api/v2/users/{user_id}/authentication-methods` | `write` | Needs `update:authentication_methods`. Replaces the whole set; `totp_secret` is dropped from the response. |
| `auth0.update_session` | `PATCH /api/v2/sessions/{session_id}` | `write` | Needs `update:sessions`. |
| `auth0.update_refresh_token` | `PATCH /api/v2/refresh-tokens/{refresh_token_id}` | `write` | Needs `update:refresh_tokens`. |
| `auth0.search_clients` | `GET /api/v2/clients/search` | `read` | Needs `read:clients`. Same scrub as `get_client`. |
| `auth0.search_client_grants` | `GET /api/v2/client-grants/search` | `read` | Needs `read:client_grants`. |
| `auth0.search_resource_servers` | `GET /api/v2/resource-servers/search` | `read` | Needs `read:resource_servers`. |
| `auth0.search_organizations` | `GET /api/v2/organizations/search` | `read` | Needs `read:organizations`. |
| `auth0.list_organization_client_grants` | `GET /api/v2/organizations/{organization_id}/client-grants` | `read` | Needs `read:organization_client_grants`. |
| `auth0.add_organization_client_grant` | `POST /api/v2/organizations/{organization_id}/client-grants` | `write` | Needs `create:organization_client_grants`. Authorization grant. |
| `auth0.remove_organization_client_grant` | `DELETE /api/v2/organizations/{organization_id}/client-grants/{client_grant_id}` | `write` | Needs `delete:organization_client_grants`. |
| `auth0.list_organization_clients` | `GET /api/v2/organizations/{organization_id}/clients` | `read` | Needs `read:organization_clients`. |
| `auth0.get_organization_client` | `GET /api/v2/organizations/{organization_id}/clients/{client_id}` | `read` | Needs `read:organization_clients`. |
| `auth0.add_organization_clients` | `POST /api/v2/organizations/{organization_id}/clients` | `write` | Needs `create:organization_clients`. |
| `auth0.update_organization_client` | `PATCH /api/v2/organizations/{organization_id}/clients/{client_id}` | `write` | Needs `update:organization_clients`. |
| `auth0.remove_organization_clients` | `DELETE /api/v2/organizations/{organization_id}/clients` | `write` | Needs `delete:organization_clients`. |
| `auth0.list_organization_connection_configs` | `GET /api/v2/organizations/{organization_id}/connections` | `read` | Needs `read:organization_connections`. Newer view of `list_organization_connections`. |
| `auth0.get_organization_connection_config` | `GET /api/v2/organizations/{organization_id}/connections/{connection_id}` | `read` | Needs `read:organization_connections`. |
| `auth0.add_organization_connection_config` | `POST /api/v2/organizations/{organization_id}/connections` | `write` | Needs `create:organization_connections`. |
| `auth0.update_organization_connection_config` | `PATCH /api/v2/organizations/{organization_id}/connections/{connection_id}` | `write` | Needs `update:organization_connections`. |
| `auth0.delete_organization_connection_config` | `DELETE /api/v2/organizations/{organization_id}/connections/{connection_id}` | `write` | Needs `delete:organization_connections`. |
| `auth0.list_organization_discovery_domains` | `GET /api/v2/organizations/{organization_id}/discovery-domains` | `read` | Needs `read:organization_discovery_domains`. |
| `auth0.get_organization_discovery_domain` | `GET /api/v2/organizations/{organization_id}/discovery-domains/{discovery_domain_id}` | `read` | Needs `read:organization_discovery_domains`. |
| `auth0.get_organization_discovery_domain_by_name` | `GET /api/v2/organizations/{organization_id}/discovery-domains/name/{domain}` | `read` | Needs `read:organization_discovery_domains`. |
| `auth0.create_organization_discovery_domain` | `POST /api/v2/organizations/{organization_id}/discovery-domains` | `write` | Needs `create:organization_discovery_domains`. |
| `auth0.update_organization_discovery_domain` | `PATCH /api/v2/organizations/{organization_id}/discovery-domains/{discovery_domain_id}` | `write` | Needs `update:organization_discovery_domains`. |
| `auth0.delete_organization_discovery_domain` | `DELETE /api/v2/organizations/{organization_id}/discovery-domains/{discovery_domain_id}` | `write` | Needs `delete:organization_discovery_domains`. |
| `auth0.list_organization_member_effective_roles` | `GET /api/v2/organizations/{organization_id}/members/{user_id}/effective-roles` | `read` | Needs `read:organization_member_effective_roles`. |
| `auth0.list_organization_member_role_source_groups` | `GET /api/v2/organizations/{organization_id}/members/{user_id}/effective-roles/sources/groups` | `read` | Needs `read:organization_member_role_source_groups`. |
| `auth0.list_organization_role_members` | `GET /api/v2/organizations/{organization_id}/roles/{role_id}/members` | `read` | Needs `read:roles, read:organization_members`. |
| `auth0.list_organization_groups` | `GET /api/v2/organizations/{organization_id}/groups` | `read` | Needs `read:organization_groups`. |
| `auth0.list_organization_group_roles` | `GET /api/v2/organizations/{organization_id}/groups/{group_id}/roles` | `read` | Needs `read:organization_group_roles`. |
| `auth0.assign_organization_group_roles` | `POST /api/v2/organizations/{organization_id}/groups/{group_id}/roles` | `write` | Needs `create:organization_group_roles`. Authorization grant. |
| `auth0.remove_organization_group_roles` | `DELETE /api/v2/organizations/{organization_id}/groups/{group_id}/roles` | `write` | Needs `delete:organization_group_roles`. |
| `auth0.list_organization_role_groups` | `GET /api/v2/organizations/{organization_id}/roles/{role_id}/groups` | `read` | Needs `read:roles, read:organization_groups`. |
| `auth0.delete_connection` | `DELETE /api/v2/connections/{connection_id}` | `write` | Needs `delete:connections`. Destructive (irreversible). |
| `auth0.get_connection_status` | `GET /api/v2/connections/{connection_id}/status` | `read` | Needs `read:connections`. A 404 maps to `online: false` with the message. |
| `auth0.list_connection_clients` | `GET /api/v2/connections/{connection_id}/clients` | `read` | Needs `read:connections`. |
| `auth0.update_connection_clients` | `PATCH /api/v2/connections/{connection_id}/clients` | `write` | Needs `update:connections`. |
| `auth0.delete_connection_user_by_email` | `DELETE /api/v2/connections/{connection_id}/users?email=` | `write` | Needs `delete:users`. Database connections only. Destructive. |
| `auth0.list_connection_keys` | `GET /api/v2/connections/{connection_id}/keys` | `read` | Needs `read:connections_keys`. |
| `auth0.create_connection_keys` | `POST /api/v2/connections/{connection_id}/keys` | `write` | Needs `create:connections_keys`. |
| `auth0.rotate_connection_keys` | `POST /api/v2/connections/{connection_id}/keys/rotate` | `write` | Needs `create:connections_keys, update:connections_keys`. |
| `auth0.list_scim_configurations` | `GET /api/v2/connections-scim-configurations` | `read` | Needs `read:scim_config`. |
| `auth0.get_scim_configuration` | `GET /api/v2/connections/{connection_id}/scim-configuration` | `read` | Needs `read:scim_config`. |
| `auth0.create_scim_configuration` | `POST /api/v2/connections/{connection_id}/scim-configuration` | `write` | Needs `create:scim_config`. |
| `auth0.update_scim_configuration` | `PATCH /api/v2/connections/{connection_id}/scim-configuration` | `write` | Needs `update:scim_config`. |
| `auth0.delete_scim_configuration` | `DELETE /api/v2/connections/{connection_id}/scim-configuration` | `write` | Needs `delete:scim_config`. |
| `auth0.get_scim_default_mapping` | `GET /api/v2/connections/{connection_id}/scim-configuration/default-mapping` | `read` | Needs `read:scim_config`. |
| `auth0.list_scim_tokens` | `GET /api/v2/connections/{connection_id}/scim-configuration/tokens` | `read` | Needs `read:scim_token`. `token` is dropped if present. |
| `auth0.delete_scim_token` | `DELETE /api/v2/connections/{connection_id}/scim-configuration/tokens/{token_id}` | `write` | Needs `delete:scim_token`. |
| `auth0.list_directory_provisionings` | `GET /api/v2/connections-directory-provisionings` | `read` | Needs `read:directory_provisionings`. |
| `auth0.get_directory_provisioning` | `GET /api/v2/connections/{connection_id}/directory-provisioning` | `read` | Needs `read:directory_provisionings`. |
| `auth0.create_directory_provisioning` | `POST /api/v2/connections/{connection_id}/directory-provisioning` | `write` | Needs `create:directory_provisionings`. |
| `auth0.update_directory_provisioning` | `PATCH /api/v2/connections/{connection_id}/directory-provisioning` | `write` | Needs `update:directory_provisionings`. |
| `auth0.delete_directory_provisioning` | `DELETE /api/v2/connections/{connection_id}/directory-provisioning` | `write` | Needs `delete:directory_provisionings`. |
| `auth0.get_directory_provisioning_default_mapping` | `GET /api/v2/connections/{connection_id}/directory-provisioning/default-mapping` | `read` | Needs `read:directory_provisionings`. |
| `auth0.list_synchronized_groups` | `GET /api/v2/connections/{connection_id}/directory-provisioning/synchronized-groups` | `read` | Needs `read:directory_provisionings`. |
| `auth0.add_synchronized_groups` | `POST /api/v2/connections/{connection_id}/directory-provisioning/synchronized-groups` | `write` | Needs `update:directory_provisionings`. |
| `auth0.replace_synchronized_groups` | `PUT /api/v2/connections/{connection_id}/directory-provisioning/synchronized-groups` | `write` | Needs `update:directory_provisionings`. |
| `auth0.remove_synchronized_groups` | `DELETE /api/v2/connections/{connection_id}/directory-provisioning/synchronized-groups` | `write` | Needs `update:directory_provisionings`. |
| `auth0.start_directory_synchronization` | `POST /api/v2/connections/{connection_id}/directory-provisioning/synchronizations` | `write` | Needs `create:directory_provisionings`. |
| `auth0.list_signing_keys` | `GET /api/v2/keys/signing` | `read` | Needs `read:signing_keys`. Public certificates; no private key material. |
| `auth0.get_signing_key` | `GET /api/v2/keys/signing/{kid}` | `read` | Needs `read:signing_keys`. |
| `auth0.rotate_signing_key` | `POST /api/v2/keys/signing/rotate` | `write` | Needs `create:signing_keys, update:signing_keys`. |
| `auth0.revoke_signing_key` | `PUT /api/v2/keys/signing/{kid}/revoke` | `write` | Needs `update:signing_keys`. Irreversible. |
| `auth0.get_custom_signing_keys` | `GET /api/v2/keys/custom-signing` | `read` | Needs `read:custom_signing_keys`. |
| `auth0.set_custom_signing_keys` | `PUT /api/v2/keys/custom-signing` | `write` | Needs `create:custom_signing_keys, update:custom_signing_keys`. Rejects JWKs carrying private parameters (`d`, `p`, `q`, ...). |
| `auth0.delete_custom_signing_keys` | `DELETE /api/v2/keys/custom-signing` | `write` | Needs `delete:custom_signing_keys`. |
| `auth0.list_encryption_keys` | `GET /api/v2/keys/encryption` | `read` | Needs `read:encryption_keys`. |
| `auth0.get_encryption_key` | `GET /api/v2/keys/encryption/{kid}` | `read` | Needs `read:encryption_keys`. |
| `auth0.create_encryption_key` | `POST /api/v2/keys/encryption` | `write` | Needs `create:encryption_keys`. |
| `auth0.import_encryption_key` | `POST /api/v2/keys/encryption/{kid}` | `write` | Needs `update:encryption_keys`. |
| `auth0.delete_encryption_key` | `DELETE /api/v2/keys/encryption/{kid}` | `write` | Needs `delete:encryption_keys`. Irreversible. |
| `auth0.create_encryption_wrapping_key` | `POST /api/v2/keys/encryption/{kid}/wrapping-key` | `write` | Needs `create:encryption_keys`. Returns a public key only. |
| `auth0.rekey_encryption_keys` | `POST /api/v2/keys/encryption/rekey` | `write` | Needs `create:encryption_keys, update:encryption_keys`. |
| `auth0.list_network_acl_keys` | `GET /api/v2/keys/network-acls` | `read` | Needs `read:network_acl_keys`. Metadata and fingerprints only. |
| `auth0.get_network_acl_key` | `GET /api/v2/keys/network-acls/{network_acl_key_id}` | `read` | Needs `read:network_acl_keys`. |
| `auth0.create_network_acl_key` | `POST /api/v2/keys/network-acls` | `write` | Needs `create:network_acl_keys`. `value` is never returned. |
| `auth0.delete_network_acl_key` | `DELETE /api/v2/keys/network-acls/{network_acl_key_id}` | `write` | Needs `delete:network_acl_keys`. |
| `auth0.list_network_acls` | `GET /api/v2/network-acls` | `read` | Needs `read:network_acls`. |
| `auth0.get_network_acl` | `GET /api/v2/network-acls/{network_acl_id}` | `read` | Needs `read:network_acls`. |
| `auth0.create_network_acl` | `POST /api/v2/network-acls` | `write` | Needs `create:network_acls`. A bad rule can lock users or admins out. |
| `auth0.replace_network_acl` | `PUT /api/v2/network-acls/{network_acl_id}` | `write` | Needs `update:network_acls`. |
| `auth0.update_network_acl` | `PATCH /api/v2/network-acls/{network_acl_id}` | `write` | Needs `update:network_acls`. |
| `auth0.delete_network_acl` | `DELETE /api/v2/network-acls/{network_acl_id}` | `write` | Needs `delete:network_acls`. |
| `auth0.list_log_streams` | `GET /api/v2/log-streams` | `read` | Needs `read:log_streams`. Sink settings are allowlisted to routing metadata. |
| `auth0.get_log_stream` | `GET /api/v2/log-streams/{log_stream_id}` | `read` | Needs `read:log_streams`. |
| `auth0.create_log_stream` | `POST /api/v2/log-streams` | `write` | Needs `create:log_streams`. Moves log data (PII) off-tenant. |
| `auth0.update_log_stream` | `PATCH /api/v2/log-streams/{log_stream_id}` | `write` | Needs `update:log_streams`. |
| `auth0.delete_log_stream` | `DELETE /api/v2/log-streams/{log_stream_id}` | `write` | Needs `delete:log_streams`. |
| `auth0.list_custom_domains` | `GET /api/v2/custom-domains` | `read` | Needs `read:custom_domains`. `cname_api_key` is dropped. |
| `auth0.get_custom_domain` | `GET /api/v2/custom-domains/{custom_domain_id}` | `read` | Needs `read:custom_domains`. |
| `auth0.get_default_custom_domain` | `GET /api/v2/custom-domains/default` | `read` | Needs `read:custom_domains`. |
| `auth0.create_custom_domain` | `POST /api/v2/custom-domains` | `write` | Needs `create:custom_domains`. |
| `auth0.update_custom_domain` | `PATCH /api/v2/custom-domains/{custom_domain_id}` | `write` | Needs `update:custom_domains`. Null `relying_party_identifier` clears it. |
| `auth0.set_default_custom_domain` | `PATCH /api/v2/custom-domains/default` | `write` | Needs `update:custom_domains`. |
| `auth0.delete_custom_domain` | `DELETE /api/v2/custom-domains/{custom_domain_id}` | `write` | Needs `delete:custom_domains`. |
| `auth0.test_custom_domain` | `POST /api/v2/custom-domains/{custom_domain_id}/test` | `read` | Needs `read:custom_domains`. Read-only check despite the POST. |
| `auth0.verify_custom_domain` | `POST /api/v2/custom-domains/{custom_domain_id}/verify` | `write` | Needs `create:custom_domains`. `cname_api_key` is dropped. |
| `auth0.get_email_provider` | `GET /api/v2/emails/provider` | `read` | Needs `read:email_provider`. `credentials` is dropped. |
| `auth0.configure_email_provider` | `POST /api/v2/emails/provider` | `write` | Needs `create:email_provider`. `credentials` is write-only. |
| `auth0.update_email_provider` | `PATCH /api/v2/emails/provider` | `write` | Needs `update:email_provider`. |
| `auth0.delete_email_provider` | `DELETE /api/v2/emails/provider` | `write` | Needs `delete:email_provider`. |
| `auth0.get_email_template` | `GET /api/v2/email-templates/{template_name}` | `read` | Needs `read:email_templates`. |
| `auth0.create_email_template` | `POST /api/v2/email-templates` | `write` | Needs `create:email_templates`. Sends email to users once enabled. |
| `auth0.update_email_template` | `PATCH /api/v2/email-templates/{template_name}` | `write` | Needs `update:email_templates`. |
| `auth0.replace_email_template` | `PUT /api/v2/email-templates/{template_name}` | `write` | Needs `update:email_templates`. |
| `auth0.get_tenant_settings` | `GET /api/v2/tenants/settings` | `read` | Needs `read:tenant_settings`. |
| `auth0.update_tenant_settings` | `PATCH /api/v2/tenants/settings` | `write` | Needs `update:tenant_settings`. Typed subset; object settings pass through as given. |
| `auth0.get_prompt_settings` | `GET /api/v2/prompts` | `read` | Needs `read:prompts`. |
| `auth0.update_prompt_settings` | `PATCH /api/v2/prompts` | `write` | Needs `update:prompts`. |
| `auth0.get_prompt_custom_text` | `GET /api/v2/prompts/{prompt}/custom-text/{language}` | `read` | Needs `read:prompts`. |
| `auth0.set_prompt_custom_text` | `PUT /api/v2/prompts/{prompt}/custom-text/{language}` | `write` | Needs `update:prompts`. Replaces all text for that language. |
| `auth0.get_prompt_partials` | `GET /api/v2/prompts/{prompt}/partials` | `read` | Needs `read:prompts`. |
| `auth0.set_prompt_partials` | `PUT /api/v2/prompts/{prompt}/partials` | `write` | Needs `update:prompts`. Injects HTML into login pages. |
| `auth0.list_prompt_renderings` | `GET /api/v2/prompts/rendering` | `read` | Needs `read:prompts`. |
| `auth0.update_prompt_renderings` | `PATCH /api/v2/prompts/rendering` | `write` | Needs `update:prompts`. Can load custom JavaScript on login pages. |
| `auth0.get_prompt_screen_rendering` | `GET /api/v2/prompts/{prompt}/screen/{screen}/rendering` | `read` | Needs `read:prompts`. |
| `auth0.update_prompt_screen_rendering` | `PATCH /api/v2/prompts/{prompt}/screen/{screen}/rendering` | `write` | Needs `update:prompts`. Can load custom JavaScript on login pages. |
| `auth0.get_risk_assessment_settings` | `GET /api/v2/risk-assessments/settings` | `read` | Needs `read:attack_protection`. |
| `auth0.update_risk_assessment_settings` | `PATCH /api/v2/risk-assessments/settings` | `write` | Needs `update:attack_protection`. |
| `auth0.get_new_device_assessment` | `GET /api/v2/risk-assessments/settings/new-device` | `read` | Needs `read:attack_protection`. |
| `auth0.update_new_device_assessment` | `PATCH /api/v2/risk-assessments/settings/new-device` | `write` | Needs `update:attack_protection`. |
| `auth0.get_captcha_settings` | `GET /api/v2/attack-protection/captcha` | `read` | Needs `read:attack_protection`. `secret` / `api_key` dropped per provider. |
| `auth0.update_captcha_settings` | `PATCH /api/v2/attack-protection/captcha` | `write` | Needs `update:attack_protection`. |
| `auth0.get_phone_provider_protection` | `GET /api/v2/attack-protection/phone-provider-protection` | `read` | Needs `read:attack_protection`. |
| `auth0.update_phone_provider_protection` | `PATCH /api/v2/attack-protection/phone-provider-protection` | `write` | Needs `update:attack_protection`. |
| `auth0.get_guardian_enrollment` | `GET /api/v2/guardian/enrollments/{enrollment_id}` | `read` | Needs `read:guardian_enrollments`. |
| `auth0.delete_guardian_enrollment` | `DELETE /api/v2/guardian/enrollments/{enrollment_id}` | `write` | Needs `delete:guardian_enrollments`. |
| `auth0.create_guardian_enrollment_ticket` | `POST /api/v2/guardian/enrollments/ticket` | `write` | Needs `create:guardian_enrollment_tickets`. Sends email. `ticket_url` is dropped (it enrolls as the user). |
| `auth0.list_guardian_factors` | `GET /api/v2/guardian/factors` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_guardian_factor` | `PUT /api/v2/guardian/factors/{factor}` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_mfa_policies` | `GET /api/v2/guardian/policies` | `read` | Needs `read:mfa_policies`. |
| `auth0.set_mfa_policies` | `PUT /api/v2/guardian/policies` | `write` | Needs `update:mfa_policies`. Weakening lowers account security. |
| `auth0.get_guardian_settings` | `GET /api/v2/guardian/settings` | `read` | Needs `read:tenant_settings`. |
| `auth0.set_guardian_settings` | `PUT /api/v2/guardian/settings` | `write` | Needs `update:tenant_settings`. |
| `auth0.get_duo_settings` | `GET /api/v2/guardian/factors/duo/settings` | `read` | Needs `read:guardian_factors`. `skey` is dropped. |
| `auth0.set_duo_settings` | `PUT /api/v2/guardian/factors/duo/settings` | `write` | Needs `update:guardian_factors`. |
| `auth0.update_duo_settings` | `PATCH /api/v2/guardian/factors/duo/settings` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_email_factor_settings` | `GET /api/v2/guardian/factors/email/settings` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_email_factor_settings` | `PUT /api/v2/guardian/factors/email/settings` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_phone_factor_settings` | `GET /api/v2/guardian/factors/phone/settings` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_phone_factor_settings` | `PUT /api/v2/guardian/factors/phone/settings` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_phone_message_types` | `GET /api/v2/guardian/factors/phone/message-types` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_phone_message_types` | `PUT /api/v2/guardian/factors/phone/message-types` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_phone_selected_provider` | `GET /api/v2/guardian/factors/phone/selected-provider` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_phone_selected_provider` | `PUT /api/v2/guardian/factors/phone/selected-provider` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_phone_templates` | `GET /api/v2/guardian/factors/phone/templates` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_phone_templates` | `PUT /api/v2/guardian/factors/phone/templates` | `write` | Needs `update:guardian_factors`. Message text reaches users. |
| `auth0.get_phone_twilio_provider` | `GET /api/v2/guardian/factors/phone/providers/twilio` | `read` | Needs `read:guardian_factors`. `auth_token` is dropped. |
| `auth0.set_phone_twilio_provider` | `PUT /api/v2/guardian/factors/phone/providers/twilio` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_push_selected_provider` | `GET /api/v2/guardian/factors/push-notification/selected-provider` | `read` | Needs `read:guardian_factors`. |
| `auth0.set_push_selected_provider` | `PUT /api/v2/guardian/factors/push-notification/selected-provider` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_push_apns_provider` | `GET /api/v2/guardian/factors/push-notification/providers/apns` | `read` | Needs `read:guardian_factors`. `p12` is dropped. |
| `auth0.set_push_apns_provider` | `PUT /api/v2/guardian/factors/push-notification/providers/apns` | `write` | Needs `update:guardian_factors`. |
| `auth0.update_push_apns_provider` | `PATCH /api/v2/guardian/factors/push-notification/providers/apns` | `write` | Needs `update:guardian_factors`. |
| `auth0.get_push_sns_provider` | `GET /api/v2/guardian/factors/push-notification/providers/sns` | `read` | Needs `read:guardian_factors`. `aws_secret_access_key` is dropped. |
| `auth0.set_push_sns_provider` | `PUT /api/v2/guardian/factors/push-notification/providers/sns` | `write` | Needs `update:guardian_factors`. |
| `auth0.update_push_sns_provider` | `PATCH /api/v2/guardian/factors/push-notification/providers/sns` | `write` | Needs `update:guardian_factors`. |
| `auth0.set_push_fcm_provider` | `PUT /api/v2/guardian/factors/push-notification/providers/fcm` | `write` | Needs `update:guardian_factors`. |
| `auth0.update_push_fcm_provider` | `PATCH /api/v2/guardian/factors/push-notification/providers/fcm` | `write` | Needs `update:guardian_factors`. |
| `auth0.set_push_fcmv1_provider` | `PUT /api/v2/guardian/factors/push-notification/providers/fcmv1` | `write` | Needs `update:guardian_factors`. |
| `auth0.update_push_fcmv1_provider` | `PATCH /api/v2/guardian/factors/push-notification/providers/fcmv1` | `write` | Needs `update:guardian_factors`. |
| `auth0.list_action_modules` | `GET /api/v2/actions/modules` | `read` | Needs `read:actions`. Secret values are never returned. |
| `auth0.get_action_module` | `GET /api/v2/actions/modules/{module_id}` | `read` | Needs `read:actions`. |
| `auth0.create_action_module` | `POST /api/v2/actions/modules` | `write` | Needs `create:actions`. |
| `auth0.update_action_module` | `PATCH /api/v2/actions/modules/{module_id}` | `write` | Needs `update:actions`. Actions keep using the published version until a new one is created. |
| `auth0.delete_action_module` | `DELETE /api/v2/actions/modules/{module_id}` | `write` | Needs `delete:actions`. |
| `auth0.list_action_module_actions` | `GET /api/v2/actions/modules/{module_id}/actions` | `read` | Needs `read:actions`. |
| `auth0.list_action_module_versions` | `GET /api/v2/actions/modules/{module_id}/versions` | `read` | Needs `read:actions`. |
| `auth0.get_action_module_version` | `GET /api/v2/actions/modules/{module_id}/versions/{module_version_id}` | `read` | Needs `read:actions`. |
| `auth0.publish_action_module` | `POST /api/v2/actions/modules/{module_id}/versions` | `write` | Needs `update:actions`. |
| `auth0.rollback_action_module` | `POST /api/v2/actions/modules/{module_id}/rollback` | `write` | Needs `update:actions`. |
| `auth0.list_event_streams` | `GET /api/v2/event-streams` | `read` | Needs `read:event_streams`. Webhook credentials are never returned. |
| `auth0.get_event_stream` | `GET /api/v2/event-streams/{event_stream_id}` | `read` | Needs `read:event_streams`. |
| `auth0.create_event_stream` | `POST /api/v2/event-streams` | `write` | Needs `create:event_streams`. |
| `auth0.update_event_stream` | `PATCH /api/v2/event-streams/{event_stream_id}` | `write` | Needs `update:event_streams`. |
| `auth0.delete_event_stream` | `DELETE /api/v2/event-streams/{event_stream_id}` | `write` | Needs `delete:event_streams`. |
| `auth0.list_event_deliveries` | `GET /api/v2/event-streams/{event_stream_id}/deliveries` | `read` | Needs `read:event_streams, read:event_deliveries`. |
| `auth0.get_event_delivery` | `GET /api/v2/event-streams/{event_stream_id}/deliveries/{event_id}` | `read` | Needs `read:event_deliveries`. |
| `auth0.redeliver_events` | `POST /api/v2/event-streams/{event_stream_id}/redeliver` | `write` | Needs `update:event_deliveries`. Sends events again. |
| `auth0.redeliver_event` | `POST /api/v2/event-streams/{event_stream_id}/redeliver/{event_id}` | `write` | Needs `update:event_deliveries`. Sends the event again. |
| `auth0.test_event_stream` | `POST /api/v2/event-streams/{event_stream_id}/test` | `write` | Needs `update:event_streams`. Delivers a real request to the destination. |
| `auth0.get_branding_settings` | `GET /api/v2/branding` | `read` | Needs `read:branding`. |
| `auth0.update_branding_settings` | `PATCH /api/v2/branding` | `write` | Needs `update:branding`. |
| `auth0.get_universal_login_template` | `GET /api/v2/branding/templates/universal-login` | `read` | Needs `read:branding`. Needs a custom domain. |
| `auth0.set_universal_login_template` | `PUT /api/v2/branding/templates/universal-login` | `write` | Needs `update:branding`. Needs a custom domain. |
| `auth0.delete_universal_login_template` | `DELETE /api/v2/branding/templates/universal-login` | `write` | Needs `delete:branding`. |
| `auth0.get_default_branding_theme` | `GET /api/v2/branding/themes/default` | `read` | Needs `read:branding`. |
| `auth0.get_branding_theme` | `GET /api/v2/branding/themes/{theme_id}` | `read` | Needs `read:branding`. |
| `auth0.create_branding_theme` | `POST /api/v2/branding/themes` | `write` | Needs `update:branding`. |
| `auth0.update_branding_theme` | `PATCH /api/v2/branding/themes/{theme_id}` | `write` | Needs `update:branding`. |
| `auth0.delete_branding_theme` | `DELETE /api/v2/branding/themes/{theme_id}` | `write` | Needs `delete:branding`. |
| `auth0.list_branding_phone_providers` | `GET /api/v2/branding/phone/providers` | `read` | Needs `read:phone_providers`. `credentials` is dropped. |
| `auth0.get_branding_phone_provider` | `GET /api/v2/branding/phone/providers/{provider_id}` | `read` | Needs `read:phone_providers`. |
| `auth0.create_branding_phone_provider` | `POST /api/v2/branding/phone/providers` | `write` | Needs `create:phone_providers`. |
| `auth0.update_branding_phone_provider` | `PATCH /api/v2/branding/phone/providers/{provider_id}` | `write` | Needs `update:phone_providers`. |
| `auth0.delete_branding_phone_provider` | `DELETE /api/v2/branding/phone/providers/{provider_id}` | `write` | Needs `delete:phone_providers`. |
| `auth0.test_branding_phone_provider` | `POST /api/v2/branding/phone/providers/{provider_id}/try` | `write` | Needs `create:phone_providers`. Sends a real SMS or call. |
| `auth0.list_branding_phone_templates` | `GET /api/v2/branding/phone/templates` | `read` | Needs `read:phone_templates`. |
| `auth0.get_branding_phone_template` | `GET /api/v2/branding/phone/templates/{template_id}` | `read` | Needs `read:phone_templates`. |
| `auth0.create_branding_phone_template` | `POST /api/v2/branding/phone/templates` | `write` | Needs `create:phone_templates`. |
| `auth0.update_branding_phone_template` | `PATCH /api/v2/branding/phone/templates/{template_id}` | `write` | Needs `update:phone_templates`. |
| `auth0.reset_branding_phone_template` | `PATCH /api/v2/branding/phone/templates/{template_id}/reset` | `write` | Needs `update:phone_templates`. |
| `auth0.delete_branding_phone_template` | `DELETE /api/v2/branding/phone/templates/{template_id}` | `write` | Needs `delete:phone_templates`. |
| `auth0.test_branding_phone_template` | `POST /api/v2/branding/phone/templates/{template_id}/try` | `write` | Needs `create:phone_templates`. Sends a real SMS or call. |
| `auth0.list_flows` | `GET /api/v2/flows` | `read` | Needs `read:flows`. Basic auth passwords and Authorization headers in HTTP steps are dropped. |
| `auth0.get_flow` | `GET /api/v2/flows/{flow_id}` | `read` | Needs `read:flows`. |
| `auth0.create_flow` | `POST /api/v2/flows` | `write` | Needs `create:flows`. |
| `auth0.update_flow` | `PATCH /api/v2/flows/{flow_id}` | `write` | Needs `update:flows`. |
| `auth0.delete_flow` | `DELETE /api/v2/flows/{flow_id}` | `write` | Needs `delete:flows`. |
| `auth0.list_flow_executions` | `GET /api/v2/flows/{flow_id}/executions` | `read` | Needs `read:flows_executions`. |
| `auth0.get_flow_execution` | `GET /api/v2/flows/{flow_id}/executions/{execution_id}` | `read` | Needs `read:flows_executions`. `debug` can contain user data the flow handled. |
| `auth0.delete_flow_execution` | `DELETE /api/v2/flows/{flow_id}/executions/{execution_id}` | `write` | Needs `delete:flows_executions`. |
| `auth0.list_flow_vault_connections` | `GET /api/v2/flows/vault/connections` | `read` | Needs `read:flows_vault_connections`. `setup` is dropped. |
| `auth0.get_flow_vault_connection` | `GET /api/v2/flows/vault/connections/{vault_connection_id}` | `read` | Needs `read:flows_vault_connections`. |
| `auth0.create_flow_vault_connection` | `POST /api/v2/flows/vault/connections` | `write` | Needs `create:flows_vault_connections`. Without `setup` the connection waits for OAuth in the dashboard. |
| `auth0.update_flow_vault_connection` | `PATCH /api/v2/flows/vault/connections/{vault_connection_id}` | `write` | Needs `update:flows_vault_connections`. |
| `auth0.delete_flow_vault_connection` | `DELETE /api/v2/flows/vault/connections/{vault_connection_id}` | `write` | Needs `delete:flows_vault_connections`. |
| `auth0.list_forms` | `GET /api/v2/forms` | `read` | Needs `read:forms`. |
| `auth0.get_form` | `GET /api/v2/forms/{form_id}` | `read` | Needs `read:forms`. |
| `auth0.create_form` | `POST /api/v2/forms` | `write` | Needs `create:forms`. |
| `auth0.update_form` | `PATCH /api/v2/forms/{form_id}` | `write` | Needs `update:forms`. |
| `auth0.delete_form` | `DELETE /api/v2/forms/{form_id}` | `write` | Needs `delete:forms`. |
| `auth0.list_client_profiles` | `GET /api/v2/client-profiles` | `read` | Needs `read:client_profiles`. |
| `auth0.get_client_profile` | `GET /api/v2/client-profiles/{client_profile_id}` | `read` | Needs `read:client_profiles`. |
| `auth0.create_client_profile` | `POST /api/v2/client-profiles` | `write` | Needs `create:client_profiles`. |
| `auth0.update_client_profile` | `PATCH /api/v2/client-profiles/{client_profile_id}` | `write` | Needs `update:client_profiles`. |
| `auth0.delete_client_profile` | `DELETE /api/v2/client-profiles/{client_profile_id}` | `write` | Needs `delete:client_profiles`. |
| `auth0.preview_cimd_client` | `POST /api/v2/clients/cimd/preview` | `read` | Needs `read:clients`. Auth0 fetches the URL. |
| `auth0.register_cimd_client` | `POST /api/v2/clients/cimd/register` | `write` | Needs `create:clients, update:clients`. `client_secret` is dropped if present. |
| `auth0.list_connection_profiles` | `GET /api/v2/connection-profiles` | `read` | Needs `read:connection_profiles`. |
| `auth0.get_connection_profile` | `GET /api/v2/connection-profiles/{connection_profile_id}` | `read` | Needs `read:connection_profiles`. |
| `auth0.create_connection_profile` | `POST /api/v2/connection-profiles` | `write` | Needs `create:connection_profiles`. |
| `auth0.update_connection_profile` | `PATCH /api/v2/connection-profiles/{connection_profile_id}` | `write` | Needs `update:connection_profiles`. |
| `auth0.delete_connection_profile` | `DELETE /api/v2/connection-profiles/{connection_profile_id}` | `write` | Needs `delete:connection_profiles`. |
| `auth0.list_connection_profile_templates` | `GET /api/v2/connection-profiles/templates` | `read` | Needs `read:connection_profiles`. |
| `auth0.get_connection_profile_template` | `GET /api/v2/connection-profiles/templates/{template_id}` | `read` | Needs `read:connection_profiles`. |
| `auth0.list_user_attribute_profiles` | `GET /api/v2/user-attribute-profiles` | `read` | Needs `read:user_attribute_profiles`. |
| `auth0.get_user_attribute_profile` | `GET /api/v2/user-attribute-profiles/{user_attribute_profile_id}` | `read` | Needs `read:user_attribute_profiles`. |
| `auth0.create_user_attribute_profile` | `POST /api/v2/user-attribute-profiles` | `write` | Needs `create:user_attribute_profiles`. |
| `auth0.update_user_attribute_profile` | `PATCH /api/v2/user-attribute-profiles/{user_attribute_profile_id}` | `write` | Needs `update:user_attribute_profiles`. |
| `auth0.delete_user_attribute_profile` | `DELETE /api/v2/user-attribute-profiles/{user_attribute_profile_id}` | `write` | Needs `delete:user_attribute_profiles`. |
| `auth0.list_user_attribute_profile_templates` | `GET /api/v2/user-attribute-profiles/templates` | `read` | Needs `read:user_attribute_profiles`. |
| `auth0.get_user_attribute_profile_template` | `GET /api/v2/user-attribute-profiles/templates/{template_id}` | `read` | Needs `read:user_attribute_profiles`. |
| `auth0.list_token_exchange_profiles` | `GET /api/v2/token-exchange-profiles` | `read` | Needs `read:token_exchange_profiles`. |
| `auth0.get_token_exchange_profile` | `GET /api/v2/token-exchange-profiles/{token_exchange_profile_id}` | `read` | Needs `read:token_exchange_profiles`. |
| `auth0.create_token_exchange_profile` | `POST /api/v2/token-exchange-profiles` | `write` | Needs `create:token_exchange_profiles`. Lets the action mint tokens for any user it accepts. |
| `auth0.update_token_exchange_profile` | `PATCH /api/v2/token-exchange-profiles/{token_exchange_profile_id}` | `write` | Needs `update:token_exchange_profiles`. |
| `auth0.delete_token_exchange_profile` | `DELETE /api/v2/token-exchange-profiles/{token_exchange_profile_id}` | `write` | Needs `delete:token_exchange_profiles`. |
| `auth0.list_self_service_profiles` | `GET /api/v2/self-service-profiles` | `read` | Needs `read:self_service_profiles`. |
| `auth0.get_self_service_profile` | `GET /api/v2/self-service-profiles/{profile_id}` | `read` | Needs `read:self_service_profiles`. |
| `auth0.create_self_service_profile` | `POST /api/v2/self-service-profiles` | `write` | Needs `create:self_service_profiles`. |
| `auth0.update_self_service_profile` | `PATCH /api/v2/self-service-profiles/{profile_id}` | `write` | Needs `update:self_service_profiles`. |
| `auth0.delete_self_service_profile` | `DELETE /api/v2/self-service-profiles/{profile_id}` | `write` | Needs `delete:self_service_profiles`. |
| `auth0.get_self_service_custom_text` | `GET /api/v2/self-service-profiles/{profile_id}/custom-text/{language}/{page}` | `read` | Needs `read:self_service_profile_custom_texts`. |
| `auth0.set_self_service_custom_text` | `PUT /api/v2/self-service-profiles/{profile_id}/custom-text/{language}/{page}` | `write` | Needs `update:self_service_profile_custom_texts`. |
| `auth0.revoke_sso_ticket` | `POST /api/v2/self-service-profiles/{profile_id}/sso-ticket/{ticket_id}/revoke` | `write` | Needs `delete:sso_access_tickets`. |
| `auth0.list_experiments` | `GET /api/v2/experimentation/experiments` | `read` | Needs `read:experimentation`. |
| `auth0.get_experiment` | `GET /api/v2/experimentation/experiments/{experiment_id}` | `read` | Needs `read:experimentation`. |
| `auth0.create_experiment` | `POST /api/v2/experimentation/experiments` | `write` | Needs `create:experimentation`. |
| `auth0.update_experiment` | `PATCH /api/v2/experimentation/experiments/{experiment_id}` | `write` | Needs `update:experimentation`. Setting `active` exposes real logins to the variations. |
| `auth0.delete_experiment` | `DELETE /api/v2/experimentation/experiments/{experiment_id}` | `write` | Needs `delete:experimentation`. |
| `auth0.advance_experiment_ramp` | `POST /api/v2/experimentation/experiments/{experiment_id}/advance-ramp` | `write` | Needs `update:experimentation`. |
| `auth0.validate_experiment` | `POST /api/v2/experimentation/experiments/{experiment_id}/validate` | `read` | Needs `read:experimentation`. |
| `auth0.list_feature_flags` | `GET /api/v2/experimentation/feature-flags` | `read` | Needs `read:experimentation`. |
| `auth0.get_feature_flag` | `GET /api/v2/experimentation/feature-flags/{feature_flag_id}` | `read` | Needs `read:experimentation`. |
| `auth0.create_feature_flag` | `POST /api/v2/experimentation/feature-flags` | `write` | Needs `create:experimentation`. |
| `auth0.update_feature_flag` | `PATCH /api/v2/experimentation/feature-flags/{feature_flag_id}` | `write` | Needs `update:experimentation`. |
| `auth0.delete_feature_flag` | `DELETE /api/v2/experimentation/feature-flags/{feature_flag_id}` | `write` | Needs `delete:experimentation`. |
| `auth0.list_feature_flag_variations` | `GET /api/v2/experimentation/feature-flags/{feature_flag_id}/variations` | `read` | Needs `read:experimentation`. |
| `auth0.get_feature_flag_variation` | `GET /api/v2/experimentation/feature-flags/{feature_flag_id}/variations/{variation_id}` | `read` | Needs `read:experimentation`. |
| `auth0.create_feature_flag_variation` | `POST /api/v2/experimentation/feature-flags/{feature_flag_id}/variations` | `write` | Needs `create:experimentation`. |
| `auth0.update_feature_flag_variation` | `PATCH /api/v2/experimentation/feature-flags/{feature_flag_id}/variations/{variation_id}` | `write` | Needs `update:experimentation`. |
| `auth0.delete_feature_flag_variation` | `DELETE /api/v2/experimentation/feature-flags/{feature_flag_id}/variations/{variation_id}` | `write` | Needs `delete:experimentation`. |
| `auth0.list_experiment_segments` | `GET /api/v2/experimentation/segments` | `read` | Needs `read:experimentation`. |
| `auth0.get_experiment_segment` | `GET /api/v2/experimentation/segments/{segment_id}` | `read` | Needs `read:experimentation`. |
| `auth0.create_experiment_segment` | `POST /api/v2/experimentation/segments` | `write` | Needs `create:experimentation`. |
| `auth0.update_experiment_segment` | `PATCH /api/v2/experimentation/segments/{segment_id}` | `write` | Needs `update:experimentation`. |
| `auth0.delete_experiment_segment` | `DELETE /api/v2/experimentation/segments/{segment_id}` | `write` | Needs `delete:experimentation`. |
| `auth0.list_agents` | `GET /api/v2/agents` | `read` | Needs `read:agents`. |
| `auth0.get_agent` | `GET /api/v2/agents/{agent_id}` | `read` | Needs `read:agents`. |
| `auth0.create_agent` | `POST /api/v2/agents` | `write` | Needs `create:agents`. |
| `auth0.update_agent` | `PATCH /api/v2/agents/{agent_id}` | `write` | Needs `update:agents`. |
| `auth0.delete_agent` | `DELETE /api/v2/agents/{agent_id}` | `write` | Needs `delete:agents`. |
| `auth0.list_portals` | `GET /api/v2/portals` | `read` | Needs `read:portals`. |
| `auth0.get_portal` | `GET /api/v2/portals/{portal_id}` | `read` | Needs `read:portals`. `client.client_secret` is dropped. |
| `auth0.create_portal` | `POST /api/v2/portals` | `write` | Needs `create:portals`. |
| `auth0.update_portal` | `PATCH /api/v2/portals/{portal_id}` | `write` | Needs `update:portals`. |
| `auth0.delete_portal` | `DELETE /api/v2/portals/{portal_id}` | `write` | Needs `delete:portals`. |
| `auth0.list_rate_limit_policies` | `GET /api/v2/rate-limit-policies` | `read` | Needs `read:rate_limit_policies`. |
| `auth0.get_rate_limit_policy` | `GET /api/v2/rate-limit-policies/{rate_limit_policy_id}` | `read` | Needs `read:rate_limit_policies`. |
| `auth0.create_rate_limit_policy` | `POST /api/v2/rate-limit-policies` | `write` | Needs `create:rate_limit_policies`. A low limit with block can stop logins. |
| `auth0.update_rate_limit_policy` | `PATCH /api/v2/rate-limit-policies/{rate_limit_policy_id}` | `write` | Needs `update:rate_limit_policies`. |
| `auth0.delete_rate_limit_policy` | `DELETE /api/v2/rate-limit-policies/{rate_limit_policy_id}` | `write` | Needs `delete:rate_limit_policies`. |
| `auth0.get_supplemental_signals` | `GET /api/v2/supplemental-signals` | `read` | Needs `read:attack_protection`. |
| `auth0.update_supplemental_signals` | `PATCH /api/v2/supplemental-signals` | `write` | Needs `update:attack_protection`. |
| `auth0.list_vc_templates` | `GET /api/v2/verifiable-credentials/verification/templates` | `read` | Needs `read:vdcs_templates`. |
| `auth0.get_vc_template` | `GET /api/v2/verifiable-credentials/verification/templates/{template_id}` | `read` | Needs `read:vdcs_templates`. |
| `auth0.create_vc_template` | `POST /api/v2/verifiable-credentials/verification/templates` | `write` | Needs `create:vdcs_templates`. |
| `auth0.update_vc_template` | `PATCH /api/v2/verifiable-credentials/verification/templates/{template_id}` | `write` | Needs `update:vdcs_templates`. |
| `auth0.delete_vc_template` | `DELETE /api/v2/verifiable-credentials/verification/templates/{template_id}` | `write` | Needs `delete:vdcs_templates`. |

Common parameters: `page` (zero-based), `per_page` (1–100, Auth0's hard cap), `include_totals` (envelope vs bare array), `sort` (e.g. `created_at:-1`), `fields` (projection only — not a security boundary). Cursor pagination on `list_logs` uses `from` + `take` (1–100).

## Scope options

`FlowAPIKey` — Auth0 grants permissions to the M2M app, not per-token. The two Constellation scopes are a deny-by-default layer on top:

| Scope | Capabilities | Default | Auth0 M2M permissions implied |
|---|---|---|---|
| `read` | every non-destructive capability (`list_*`, `get_*`, `check_ip_blocked`) | yes | the `read:*` permission named per row in the capability table |
| `write` | adds every destructive capability (create, update, delete, assign, revoke, deploy, test) | no | the `create:*` / `update:*` / `delete:*` permission named per row |

Every capability in `write` is flagged `destructive`. The M2M app only needs the Management API permissions for the capabilities an operator actually grants; a missing permission surfaces as `INVALID_TOKEN` (Auth0 returns 403 `insufficient_scope`). Granting `write` should be reserved for trusted operator roles.

### Response scrubbing

- Users: `password`. Each `identities` entry keeps only `connection`, `provider`, `user_id`, `isSocial` and `profileData`; upstream IdP `access_token`, `refresh_token` and `access_token_secret` are dropped.
- Clients: `client_secret`, `signing_keys`, `addons`.
- Resource servers: `signing_secret`.
- Organization invitations: `invitation_url` (carries the invite ticket).
- Actions and action versions: `secrets` reduced to `name` and `updated_at`.
- SCIM tokens: `token` (the bearer credential; Auth0 only returns it at creation, which this connector does not expose).
- Network ACL keys: `value` (the HMAC secret) if it is ever echoed.
- Custom signing keys: JWKs with private parameters are rejected before the call.
- Log streams: `sink` is allowlisted to routing fields; API keys, tokens, passwords, auth headers and Sumo source URLs are dropped.
- Custom domains: `cname_api_key`.
- Email provider: `credentials` (API keys, SMTP password, client secret).
- CAPTCHA settings: `secret` and `api_key` in each provider block.
- User authentication methods (list, get, create, update, replace): `totp_secret`.
- Guardian: enrollment `ticket_url`; Duo `skey`; Twilio `auth_token`; APNs `p12`; SNS `aws_secret_access_key`; FCM `server_key` / `server_credentials`.
- Actions modules and module versions: `secrets` reduced to `name` and `updated_at`, including the nested `latest_version`.
- Event streams: `destination.configuration.webhook_authorization` keeps only `method`, `username` and `header_key`; passwords, bearer tokens and header values are dropped.
- Branding phone providers: `credentials` (the Twilio auth token) if it is ever echoed.
- Flows: in each step's `params`, `basic.password` and any `Authorization` header are dropped. Flows Vault connections: `setup` (third-party credentials).
- CIMD client registration: `client_secret`, `signing_keys` and `addons` via the client scrubber.
- Portals: `client.client_secret` if it is ever echoed.

## Verify method

**Probe:** `auth0.list_clients` with `per_page=1`, run once through `probe_verify`. No other capability is tried.
1. `POST https://{tenant_domain}/oauth/token` (client credentials grant) validates `client_id`, `client_secret` and the tenant, and mints a Management API bearer.
2. `GET https://{tenant_domain}/api/v2/clients?per_page=1` confirms the M2M app is authorized for the Management API.

**Credentials exercised:** the stored `client_id`, `client_secret`, and `tenant_domain`. The cached Management bearer is an *output* of verify.

**Status mapping:**
- 200 from both → `verified=true`.
- 401 on token call (`access_denied` / `invalid_client`) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 on `/api/v2/clients` (`insufficient_scope`) → `INVALID_TOKEN` (M2M app lost Management API authorization).
- 404 on token call → `UPSTREAM_ERROR`. Usually a `tenant_domain` typo.
- 429 → `RATE_LIMITED` (transient; Auth0 returns `X-RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** the probe needs the `read:clients` grant on the M2M app.

## Provider notes

- **Heavy scrubbing expected.** `client_secret` is the highest-sensitivity credential here (full Management API access for the tenant). Persist encrypted; never log the value or the M2M access token; do not return tokens in API responses; redact the `Authorization: Bearer` header from any captured traces.
- **`tenant_domain` is also a security identifier.** Treat it as configuration metadata, not a public field — listing tenant domains across customers leaks tenancy structure. Allow operators to display it back but do not expose via cross-tenant lookups.
- **Token cache key is `(client_id, tenant_domain)`.** Per-pid, not shared across replicas; Auth0 allows multiple concurrent tokens so this is safe.
- **Rate limits.** Free-tier Management API is ~50 req/sec per tenant; enterprise tiers are higher but still bounded. Surface 429 responses with the `X-RateLimit-Reset` header to callers.
- **`q` / `search_engine=v3`** is a Lucene-like full-text query. Granting `list_users` or `list_logs` is equivalent to authorizing arbitrary filter over the user directory / audit log.
- **`app_metadata` writes are high-risk.** Many tenants use `app_metadata` for roles/permissions/plan flags consumed by Rules/Actions in authorization decisions. Treat the field as opaque but flag in operator UI.
- **Role IDs use the `rol_` prefix**, client IDs use `cl_`. User IDs vary by connection strategy.
- **Pagination ceiling.** `page * per_page` above 1000 requires switching `list_logs` to cursor pagination (`from` + `take`).

