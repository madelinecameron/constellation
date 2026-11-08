# Doppler Connector — Schema & Design Notes

Companion to [`specs/connectors/doppler.md`](../../clawband/specs/connectors/doppler.md).
Captures resolver bindings, auth shape, scrubbing decisions, and conventions
the adapter applies on top of the published spec.

## References

- Spec: [`doppler.md`](../../clawband/specs/connectors/doppler.md)
- Provider docs: <https://docs.doppler.com/reference/api>
- Scrubbing rules: [`connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Platform conventions: [`_platform-changes.md`](../../clawband/specs/connectors/_platform-changes.md)

## Design decisions (settled)

1. **Single API token.** Credentials shape is
   `{"service_account_token": "dp.sa.*"}`. The field name reflects the
   recommended token type, but the adapter accepts any Doppler token
   prefix (`dp.sa.*`, `dp.pt.*`, `dp.st.*`) — Doppler distinguishes them
   server-side via the same `Authorization: Bearer` header.
2. **Workplace is implicit in the token.** No tenant/account-id parameter
   anywhere; the token carries scope.
3. **`project` and `config` resolver-bind to `list_projects` /
   `list_configs`.** `config` is `x-enum-depends-on: ["project"]` so the
   frontend re-fetches when the project changes. `name` on `get_secret`
   resolver-binds to `list_secret_names` and depends on both.
4. **`project` / `config` query-vs-body placement.** GETs and DELETEs use
   query-string params (`?project=X&config=Y`); POSTs put them in the
   JSON body. This matches Doppler's wire shape — see the adapter's
   `_get_json` / `_post_json` / `_delete_json` helpers.
5. **Write capabilities carry `"destructive": True`.** Anything that
   creates, changes, deletes, rolls back, applies, revokes or shares is
   flagged. `update_secrets` counts because `null` values delete keys.
6. **Two secret-write shapes.** `update_secrets` is the simple bulk upsert
   (`secrets` map; missing keys untouched; `null` deletes).
   `change_secrets` sends Doppler's `change_requests` array, which adds
   renames, visibility, promote/converge and optimistic `original*` checks.
   `update_secrets` rejects a `change_requests` param; reviewed changes go
   through `create_change_request`.
9. **Boolean query params are sent as `"true"` / `"false"`.** This covers
   `include_dynamic_secrets`, `include_managed_secrets`,
   `delete_from_target` and `reveal`.
7. **Path segments are escaped.** IDs that go into URL paths (roles, tags,
   groups, users, service accounts, tokens, identities, webhooks, change
   requests, units, policies, member type/slug) are percent-encoded with
   `quote(safe="")`, and `.` / `..` are rejected.
8. **Credential minting is not exposed.** Creating service tokens, service
   account API tokens, OIDC token exchange and dynamic secret lease issuing
   all return fresh credentials; see the excluded list below.

## Auth setup (operator notes)

Nothing to register with Doppler. The user creates a token at
`dashboard.doppler.com` → Workplace Settings → Service Accounts → "Create
Token" (preferred), or Personal → API tokens. Workplace scope is implicit
in service-account tokens.

## Scrubbed fields

Doppler is a secrets store, so some capabilities legitimately return secret
values (that's the product). The decision is per capability:

| Capability | Field | Action | Why |
|---|---|---|---|
| `list_secrets` / `get_secret` / `download_secrets` | secret values | **passthrough** | Explicit "give me the values" capabilities. Capability-level deny is the gate. |
| `update_secrets` / `change_secrets` | response `secrets.*` | **passthrough** | Write result echoes the resulting state. |
| `get_change_request` / `get_change_request_unit` | proposed values with `reveal` | **passthrough** | Only when the caller sets `reveal`. |
| `share_secret` | `url`, `authenticated_url`, `password` | **passthrough** | The share link is the product; the input secret is not echoed. |
| `list_service_tokens` | `key` / `token` / `access_token` | `scrub.drop` | Defensive; Doppler returns token values only at creation. |
| `list_service_account_tokens` / `get_service_account_token` | `api_key` / `key` / `token` | `scrub.drop` | Defensive; token plaintext is only returned at creation. |
| `get_me` | `token` / `key` | `scrub.drop` | Defensive; only `token_preview` is expected. |
| `*_webhook(s)` | `secret`, `authentication.token`, `authentication.password` | `scrub.drop` | Signing secret and outbound auth credentials. |
| `*_integration(s)` | `data`, `credentials` | `scrub.drop` | Third-party credentials supplied when connecting. |
| `get_config_log` / `rollback_config_log` | `diff[].added` / `diff[].removed` values | projected to names | Each diff entry keeps `name` plus `added` / `removed` booleans. |

All other capabilities return metadata, IDs and names only.

## Capability summary

Every capability ID is prefixed with `doppler.`.

| Area | Capability | Method | Notes |
|---|---|---|---|
| Workplace | `list_workplace` | `GET /v3/workplace` |  |
| Workplace | `update_workplace` | `POST /v3/workplace` | Destructive |
| Workplace | `get_me` | `GET /v3/me` | Token info; full token dropped; verify probe |
| Workplace | `revoke_token` | `POST /v3/auth/revoke` | Destructive |
| Workplace | `list_activity_logs` | `GET /v3/logs` | Paginated |
| Workplace | `get_activity_log` | `GET /v3/logs/log` |  |
| Projects | `list_projects` | `GET /v3/projects` | Paginated, `tags` filter, resolver source |
| Projects | `get_project` | `GET /v3/projects/project` | `?project=` query |
| Projects | `create_project` | `POST /v3/projects` | Destructive |
| Projects | `update_project` | `POST /v3/projects/project` | Destructive |
| Projects | `delete_project` | `DELETE /v3/projects/project` | Destructive |
| Project members | `list_project_members` | `GET /v3/projects/project/members` |  |
| Project members | `get_project_member` | `GET /v3/projects/project/members/member/{type}/{slug}` |  |
| Project members | `add_project_member` | `POST /v3/projects/project/members` | Destructive |
| Project members | `update_project_member` | `PATCH /v3/projects/project/members/member/{type}/{slug}` | Destructive |
| Project members | `remove_project_member` | `DELETE /v3/projects/project/members/member/{type}/{slug}` | Destructive |
| Project roles | `list_project_roles` | `GET /v3/projects/roles` | Resolver source |
| Project roles | `list_project_permissions` | `GET /v3/projects/permissions` |  |
| Project roles | `get_project_role` | `GET /v3/projects/roles/role/{role}` |  |
| Project roles | `create_project_role` | `POST /v3/projects/roles` | Destructive |
| Project roles | `update_project_role` | `PATCH /v3/projects/roles/role/{role}` | Destructive |
| Project roles | `delete_project_role` | `DELETE /v3/projects/roles/role/{role}` | Destructive |
| Tags | `list_project_tags` | `GET /v3/projects/project/tags` |  |
| Tags | `assign_project_tag` | `POST /v3/projects/project/tags` | Destructive |
| Tags | `unassign_project_tag` | `DELETE /v3/projects/project/tags/tag/{tag}` | Destructive |
| Tags | `list_tags` | `GET /v3/workplace/tags` | Resolver source |
| Tags | `get_tag` | `GET /v3/workplace/tags/tag/{tag}` |  |
| Tags | `create_tag` | `POST /v3/workplace/tags` | Destructive |
| Tags | `update_tag` | `PATCH /v3/workplace/tags/tag/{tag}` | Destructive |
| Tags | `delete_tag` | `DELETE /v3/workplace/tags/tag/{tag}` | Destructive |
| Environments | `list_environments` | `GET /v3/environments` | Resolver source |
| Environments | `get_environment` | `GET /v3/environments/environment` |  |
| Environments | `create_environment` | `POST /v3/environments` | Destructive |
| Environments | `update_environment` | `PUT /v3/environments/environment` | Destructive (rename) |
| Environments | `delete_environment` | `DELETE /v3/environments/environment` | Destructive |
| Configs | `list_configs` | `GET /v3/configs` | Resolver source |
| Configs | `get_config` | `GET /v3/configs/config` |  |
| Configs | `create_config` | `POST /v3/configs` | Destructive |
| Configs | `update_config` | `POST /v3/configs/config` | Destructive (rename) |
| Configs | `clone_config` | `POST /v3/configs/config/clone` | Destructive |
| Configs | `delete_config` | `DELETE /v3/configs/config` | Destructive |
| Configs | `lock_config` | `POST /v3/configs/config/lock` | Destructive |
| Configs | `unlock_config` | `POST /v3/configs/config/unlock` | Destructive |
| Configs | `set_config_inheritable` | `POST /v3/configs/config/inheritable` | Destructive |
| Configs | `set_config_inherits` | `POST /v3/configs/config/inherits` | Destructive |
| Configs | `list_trusted_ips` | `GET /v3/configs/config/trusted_ips` |  |
| Configs | `add_trusted_ip` | `POST /v3/configs/config/trusted_ips` | Destructive |
| Configs | `delete_trusted_ip` | `DELETE /v3/configs/config/trusted_ips` | Destructive |
| Config logs | `list_secret_logs` | `GET /v3/configs/config/logs` | Audit trail |
| Config logs | `get_config_log` | `GET /v3/configs/config/logs/log` | Diff names only, values dropped |
| Config logs | `rollback_config_log` | `POST /v3/configs/config/logs/log/rollback` | Destructive |
| Secrets | `list_secret_names` | `GET /v3/configs/config/secrets/names` | Names only |
| Secrets | `list_secrets` | `GET /v3/configs/config/secrets` | **Returns values (passthrough)** |
| Secrets | `get_secret` | `GET /v3/configs/config/secret` | **Returns value (passthrough)** |
| Secrets | `download_secrets` | `GET /v3/configs/config/secrets/download` | **Returns values (passthrough)** |
| Secrets | `update_secrets` | `POST /v3/configs/config/secrets` | Bulk upsert; `null` deletes; destructive |
| Secrets | `change_secrets` | `POST /v3/configs/config/secrets` | `change_requests` form; destructive |
| Secrets | `delete_secret` | `DELETE /v3/configs/config/secret` | Destructive |
| Secrets | `update_secret_note` | `POST /v3/projects/project/note` | Destructive |
| Secrets | `share_secret` | `POST /v1/share/secrets/plain` | Destructive; returns share link |
| Secrets | `revoke_dynamic_secret_lease` | `DELETE /v3/configs/config/dynamic_secrets/dynamic_secret/leases/lease` | Destructive |
| Service tokens | `list_service_tokens` | `GET /v3/configs/config/tokens` | `key` scrubbed |
| Service tokens | `delete_service_token` | `DELETE /v3/configs/config/tokens/token` | Destructive |
| Webhooks | `list_webhooks` | `GET /v3/webhooks` | Secret and auth creds scrubbed |
| Webhooks | `get_webhook` | `GET /v3/webhooks/webhook/{slug}` | Secret and auth creds scrubbed |
| Webhooks | `create_webhook` | `POST /v3/webhooks` | Destructive |
| Webhooks | `update_webhook` | `PATCH /v3/webhooks/webhook/{slug}` | Destructive |
| Webhooks | `delete_webhook` | `DELETE /v3/webhooks/webhook/{slug}` | Destructive |
| Webhooks | `enable_webhook` | `POST /v3/webhooks/webhook/{slug}/enable` | Destructive |
| Webhooks | `disable_webhook` | `POST /v3/webhooks/webhook/{slug}/disable` | Destructive |
| Integrations | `list_integrations` | `GET /v3/integrations` | `data` scrubbed |
| Integrations | `get_integration` | `GET /v3/integrations/integration` | `data` scrubbed |
| Integrations | `get_integration_options` | `GET /v3/integrations/integration/options` |  |
| Integrations | `create_integration` | `POST /v3/integrations` | Destructive |
| Integrations | `update_integration` | `PUT /v3/integrations/integration` | Destructive |
| Integrations | `delete_integration` | `DELETE /v3/integrations/integration` | Destructive |
| Integrations | `list_integration_members` | `GET /v3/integrations/integration/members` |  |
| Integrations | `get_integration_member` | `GET /v3/workplace/integrations/integration/members/{type}/{slug}` |  |
| Integrations | `add_integration_member` | `POST /v3/integrations/integration/members` | Destructive |
| Integrations | `update_integration_member` | `PATCH /v3/integrations/integration/members/{type}/{slug}` | Destructive |
| Integrations | `remove_integration_member` | `DELETE /v3/workplace/integrations/integration/members/{type}/{slug}` | Destructive |
| Syncs | `get_sync` | `GET /v3/configs/config/syncs/sync` |  |
| Syncs | `create_sync` | `POST /v3/configs/config/syncs` | Destructive |
| Syncs | `delete_sync` | `DELETE /v3/configs/config/syncs/sync` | Destructive |
| Users | `list_users` | `GET /v3/workplace/users` | Resolver source |
| Users | `get_user` | `GET /v3/workplace/users/{slug}` |  |
| Users | `update_user` | `PATCH /v3/workplace/users/{slug}` | Destructive |
| Users | `list_invites` | `GET /v3/workplace/invites` |  |
| Groups | `list_groups` | `GET /v3/workplace/groups` | Resolver source |
| Groups | `get_group` | `GET /v3/workplace/groups/group/{slug}` |  |
| Groups | `create_group` | `POST /v3/workplace/groups` | Destructive |
| Groups | `update_group` | `PATCH /v3/workplace/groups/group/{slug}` | Destructive |
| Groups | `delete_group` | `DELETE /v3/workplace/groups/group/{slug}` | Destructive |
| Groups | `get_group_member` | `GET /v3/workplace/groups/group/{slug}/members/workplace_user/{user}` | 404 when not a member |
| Groups | `add_group_member` | `POST /v3/workplace/groups/group/{slug}/members` | Destructive |
| Groups | `remove_group_member` | `DELETE /v3/workplace/groups/group/{slug}/members/workplace_user/{user}` | Destructive |
| Workplace roles | `list_workplace_roles` | `GET /v3/workplace/roles` | Resolver source |
| Workplace roles | `list_workplace_permissions` | `GET /v3/workplace/permissions` |  |
| Workplace roles | `get_workplace_role` | `GET /v3/workplace/roles/role/{role}` |  |
| Workplace roles | `create_workplace_role` | `POST /v3/workplace/roles` | Destructive |
| Workplace roles | `update_workplace_role` | `PATCH /v3/workplace/roles/role/{role}` | Destructive |
| Workplace roles | `delete_workplace_role` | `DELETE /v3/workplace/roles/role/{role}` | Destructive |
| Service accounts | `list_service_accounts` | `GET /v3/workplace/service_accounts` | Resolver source |
| Service accounts | `get_service_account` | `GET .../service_account/{slug}` |  |
| Service accounts | `create_service_account` | `POST /v3/workplace/service_accounts` | Destructive |
| Service accounts | `update_service_account` | `PATCH .../service_account/{slug}` | Destructive |
| Service accounts | `delete_service_account` | `DELETE .../service_account/{slug}` | Destructive |
| Service accounts | `list_service_account_tokens` | `GET .../service_account/{slug}/tokens` | `api_key` scrubbed |
| Service accounts | `get_service_account_token` | `GET .../tokens/token/{api_token}` | `api_key` scrubbed |
| Service accounts | `delete_service_account_token` | `DELETE .../tokens/token/{api_token}` | Destructive |
| Service accounts | `list_service_account_identities` | `GET .../service_account/{slug}/identities` |  |
| Service accounts | `get_service_account_identity` | `GET .../identities/identity/{identity}` |  |
| Service accounts | `create_service_account_identity` | `POST .../service_account/{slug}/identities` | Destructive; OIDC only |
| Service accounts | `update_service_account_identity` | `PUT .../identities/identity/{identity}` | Destructive |
| Service accounts | `delete_service_account_identity` | `DELETE .../identities/identity/{identity}` | Destructive |
| Change requests | `list_change_requests` | `GET /v3/workplace/change_requests` | Resolver source |
| Change requests | `get_change_request` | `GET .../change_request/{id}` | `reveal` returns values |
| Change requests | `create_change_request` | `POST /v3/workplace/change_requests` | Destructive |
| Change requests | `update_change_request` | `POST .../change_request/{id}` | Destructive |
| Change requests | `close_change_request` | `POST .../change_request/{id}/close` | Destructive |
| Change requests | `update_change_request_assignees` | `PUT .../change_request/{id}/assignees` | Destructive |
| Change requests | `get_change_request_unit` | `GET .../units/unit/{unit}` | `reveal` returns values |
| Change requests | `review_change_request_unit` | `POST .../units/unit/{unit}/review` | Destructive |
| Change requests | `rescind_change_request_review` | `DELETE .../units/unit/{unit}/review` | Destructive |
| Change requests | `update_change_request_unit_status` | `PUT .../units/unit/{unit}/status` | Destructive |
| Change requests | `apply_change_request_unit` | `POST .../units/unit/{unit}/apply` | Destructive |
| Change request policies | `list_change_request_policies` | `GET /v3/workplace/change_request_policies` | Unwrapped from `policy` |
| Change request policies | `get_change_request_policy` | `GET .../change_request_policy/{slug}` |  |
| Change request policies | `create_change_request_policy` | `POST /v3/workplace/change_request_policies` | Destructive |
| Change request policies | `update_change_request_policy` | `POST .../change_request_policy/{slug}` | Destructive |
| Change request policies | `delete_change_request_policy` | `DELETE .../change_request_policy/{slug}` | Destructive |

## Excluded API surface

| Endpoint | Reason |
|---|---|
| `POST /v3/configs/config/tokens` (create service token) | Mints a credential; the one-time token value would have to be returned. |
| `POST .../service_account/{sa}/tokens` (create SA API token) | Mints a credential; the one-time `api_key` would have to be returned. |
| `POST /v3/auth/oidc` | OIDC token exchange; different auth flow that mints a Doppler token. |
| `POST .../dynamic_secrets/dynamic_secret/leases` (issue lease) | Mints cloud provider credentials. `revoke_dynamic_secret_lease` is exposed. |
| `POST /v1/share/secrets/encrypted` | Needs client-side encryption and KDF that the JSON contract does not perform. `share_secret` covers the plain variant. |
| Audit API (`GET /v3/workplace?settings`, `/v3/workplace/users[/{id}]` with audit token) | Requires a separate Audit API token type. The same user data is covered by `list_users` / `get_user`. |

## Validation checklist

- [x] Every write capability carries `"destructive": True`.
- [x] Secret-returning capabilities are documented passthroughs.
- [x] Token, webhook and integration credential echo is scrubbed.
- [x] Path segments are percent-encoded; `.` / `..` rejected.
- [x] `pytest` clean; one test per capability asserting method, path, key params and shaping.

## Known follow-ups / open questions

1. **Rate limit (240 req/min/workplace).** Honored by the shared
   `HTTPClient` via Retry-After + 429 → `RATE_LIMITED`.
2. **No list endpoint for syncs.** Sync slugs come from the `syncs` array
   on `list_integrations`.
