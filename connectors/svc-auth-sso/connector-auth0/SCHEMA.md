# Auth0 Connector — Target Schema Spec

Target `parameter_schema` for every Auth0 capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/auth0.md`](../docs/agent-permissioning/auth0.md)
- Provider docs: <https://auth0.com/docs/api/management/v2>

## Design decisions (settled)

1. **OAuth 2.0 Client Credentials grant.** Machine-to-machine (M2M). The
   operator provisions an Auth0 application of type `non_interactive` and
   authorizes it against the Management API; ClawBand stores `client_id` and
   `client_secret`.
2. **`tenant_domain` is a credential, not a parameter.** It is the keystone
   fence — every API call is scoped to that tenant. Format is the bare
   hostname (e.g. `acme.us.auth0.com`), not a URL. The adapter rejects URLs.
3. **Tokens are cached in-memory per `(client_id, tenant_domain)` tuple** with
   a 60-second refresh skew. Auth0 tokens default to 24 hours. On 401, evict
   and retry exactly once; further 401s surface to the caller. Per-pid cache —
   no cross-replica sharing (acceptable: Auth0 allows multiple concurrent tokens).
4. **No resolver bindings on `tenant_domain`.** It is a credential, never a
   parameter. `user_id` is runtime opaque (sourced from `list_users`).
   `connection`, `role_id` are operator-supplied or sourced from list
   capabilities.
5. **`q` on `list_users` and `list_logs` is unconstrainable.** It is a
   Lucene-like query string passed verbatim to Auth0 (`search_engine=v3`).
   Granting these capabilities is equivalent to allowing arbitrary filter
   over the user/audit-log surface.
6. **`user_metadata` and `app_metadata` on `create_user` are runtime opaque.**
   Per-tenant shape; Auth0 treats them as free-form JSON. `app_metadata` is
   often used in authorization decisions, so writes there are HIGH RISK.
7. **Role IDs carry `pattern: ^rol_[A-Za-z0-9]+$`.** Auth0 role IDs use the
   `rol_` prefix; clients use `cl_` (omitted because clients aren't passed in
   as parameters here). User IDs are not patterned — strategy prefixes vary
   (`auth0|`, `google-oauth2|`, `samlp|conn|`, etc.).
8. **`per_page` clamped 1-100** (Auth0's API max). `take` on `list_logs`
   likewise.
9. **Two scopes:** `read` (default — all list/get + logs) and `write` (adds
   `create_user`, `delete_user`, `assign_roles_to_user`). The three write
   capabilities are individually deny-by-default at the capability layer; the
   `write` scope is for trusted grants only.

## Per-capability target schemas

### `auth0.list_users`

```python
{
    "type": "object",
    "properties": {
        "q": {"type": "string"},  # unconstrainable read surface
        "search_engine": {"type": "string", "enum": ["v3"], "default": "v3"},
        "connection": {"type": "string"},
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
        "sort": {"type": "string"},
        "fields": {"type": "array", "items": {"type": "string"}},
    },
}
```

---

### `auth0.get_user`

```python
{
    "type": "object",
    "properties": {
        "user_id": _AUTH0_USER_ID,
        "fields": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["user_id"],
}
```

---

### `auth0.create_user`

```python
{
    "type": "object",
    "properties": {
        "connection": _AUTH0_CONNECTION_NAME,
        "email": {"type": "string", "format": "email"},
        "phone_number": {"type": "string"},
        "username": {"type": "string"},
        "password": {"type": "string"},
        "user_id": {"type": "string"},
        "given_name": {"type": "string"},
        "family_name": {"type": "string"},
        "name": {"type": "string"},
        "nickname": {"type": "string"},
        "picture": {"type": "string", "format": "uri"},
        "email_verified": {"type": "boolean"},
        "phone_verified": {"type": "boolean"},
        "verify_email": {"type": "boolean"},
        "blocked": {"type": "boolean"},
        "user_metadata": {"type": "object"},  # runtime opaque
        "app_metadata": {"type": "object"},  # runtime opaque + authz-relevant
    },
    "required": ["connection"],
}
```

`user_metadata` / `app_metadata` are passed through as-is.

---

### `auth0.delete_user`

```python
{
    "type": "object",
    "properties": {"user_id": _AUTH0_USER_ID},
    "required": ["user_id"],
}
```

Irreversible. Capability-level deny by default.

---

### `auth0.list_connections`

```python
{
    "type": "object",
    "properties": {
        "strategy": {"type": "array", "items": {"type": "string"}},
        "name": {"type": "string"},
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
        "fields": {"type": "array", "items": {"type": "string"}},
    },
}
```

---

### `auth0.list_clients`

```python
{
    "type": "object",
    "properties": {
        "app_type": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["native", "spa", "regular_web", "non_interactive"],
            },
        },
        "is_global": {"type": "boolean"},
        "is_first_party": {"type": "boolean"},
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
        "fields": {"type": "array", "items": {"type": "string"}},
    },
}
```

---

### `auth0.list_roles`

```python
{
    "type": "object",
    "properties": {
        "name_filter": {"type": "string"},
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
    },
}
```

Source for the `role_id` binding on `assign_roles_to_user`.

---

### `auth0.assign_roles_to_user`

```python
{
    "type": "object",
    "properties": {
        "user_id": _AUTH0_USER_ID,
        "roles": {"type": "array", "minItems": 1, "items": _AUTH0_ROLE_ID},
    },
    "required": ["user_id", "roles"],
}
```

Authorization-grant surface. Capability-level deny by default.

---

### `auth0.list_logs`

```python
{
    "type": "object",
    "properties": {
        "q": {"type": "string"},  # unconstrainable
        "from": {"type": "string"},  # cursor
        "take": {"type": "integer", "minimum": 1, "maximum": 100},
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
        "sort": {"type": "string"},
        "fields": {"type": "array", "items": {"type": "string"}},
    },
}
```

Logs contain PII and security events — flag for redaction in low-trust grants.

---

### `auth0.get_user_logs`

```python
{
    "type": "object",
    "properties": {
        "user_id": _AUTH0_USER_ID,
        "page": {"type": "integer", "minimum": 0},
        "per_page": {"type": "integer", "minimum": 1, "maximum": 100},
        "include_totals": {"type": "boolean"},
        "sort": {"type": "string"},
    },
    "required": ["user_id"],
}
```

## Extended capabilities

Capabilities added after v1. Full schemas live in `capabilities.py`; this lists the required parameters and the scope each needs.

### Users, MFA, sessions, blocks

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_users_by_email` | `email` | `read` |
| `auth0.assign_user_permissions` | `user_id`, `permissions` | `write` |
| `auth0.remove_user_permissions` | `user_id`, `permissions` | `write` |
| `auth0.list_user_enrollments` | `user_id` | `read` |
| `auth0.list_user_authentication_methods` | `user_id` | `read` |
| `auth0.get_user_authentication_method` | `user_id`, `authentication_method_id` | `read` |
| `auth0.delete_user_authentication_method` | `user_id`, `authentication_method_id` | `write` |
| `auth0.delete_user_authentication_methods` | `user_id` | `write` |
| `auth0.delete_user_authenticators` | `user_id` | `write` |
| `auth0.delete_user_multifactor_provider` | `user_id`, `provider` | `write` |
| `auth0.invalidate_user_remember_browser` | `user_id` | `write` |
| `auth0.list_user_sessions` | `user_id` | `read` |
| `auth0.delete_user_sessions` | `user_id` | `write` |
| `auth0.list_user_refresh_tokens` | `user_id` | `read` |
| `auth0.delete_user_refresh_tokens` | `user_id` | `write` |
| `auth0.revoke_user_access` | `user_id` | `write` |
| `auth0.clear_user_risk_assessments` | `user_id`, `connection`, `assessors` | `write` |
| `auth0.get_user_blocks` | `user_id` | `read` |
| `auth0.unblock_user` | `user_id` | `write` |
| `auth0.get_user_blocks_by_identifier` | `identifier` | `read` |
| `auth0.unblock_user_by_identifier` | `identifier` | `write` |
| `auth0.check_ip_blocked` | `ip` | `read` |
| `auth0.unblock_ip` | `ip` | `write` |

### Roles

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_role` | `role_id` | `read` |
| `auth0.create_role` | `name` | `write` |
| `auth0.update_role` | `role_id` | `write` |
| `auth0.delete_role` | `role_id` | `write` |
| `auth0.add_role_permissions` | `role_id`, `permissions` | `write` |
| `auth0.remove_role_permissions` | `role_id`, `permissions` | `write` |
| `auth0.assign_role_users` | `role_id`, `users` | `write` |

### Organizations

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_organization` | `organization_id` | `read` |
| `auth0.get_organization_by_name` | `name` | `read` |
| `auth0.create_organization` | `name` | `write` |
| `auth0.update_organization` | `organization_id` | `write` |
| `auth0.delete_organization` | `organization_id` | `write` |
| `auth0.list_organization_members` | `organization_id` | `read` |
| `auth0.add_organization_members` | `organization_id`, `members` | `write` |
| `auth0.remove_organization_members` | `organization_id`, `members` | `write` |
| `auth0.list_organization_member_roles` | `organization_id`, `user_id` | `read` |
| `auth0.assign_organization_member_roles` | `organization_id`, `user_id`, `roles` | `write` |
| `auth0.remove_organization_member_roles` | `organization_id`, `user_id`, `roles` | `write` |
| `auth0.list_organization_invitations` | `organization_id` | `read` |
| `auth0.get_organization_invitation` | `organization_id`, `invitation_id` | `read` |
| `auth0.create_organization_invitation` | `organization_id`, `inviter_name`, `invitee_email`, `client_id` | `write` |
| `auth0.delete_organization_invitation` | `organization_id`, `invitation_id` | `write` |
| `auth0.list_organization_connections` | `organization_id` | `read` |
| `auth0.get_organization_connection` | `organization_id`, `connection_id` | `read` |
| `auth0.add_organization_connection` | `organization_id`, `connection_id` | `write` |
| `auth0.update_organization_connection` | `organization_id`, `connection_id` | `write` |
| `auth0.remove_organization_connection` | `organization_id`, `connection_id` | `write` |

### Clients (applications)

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_client` | `client_id` | `read` |
| `auth0.create_client` | `name` | `write` |
| `auth0.update_client` | `client_id` | `write` |
| `auth0.delete_client` | `client_id` | `write` |
| `auth0.rotate_client_secret` | `client_id` | `write` |
| `auth0.list_client_credentials` | `client_id` | `read` |
| `auth0.get_client_credential` | `client_id`, `credential_id` | `read` |
| `auth0.create_client_credential` | `client_id`, `credential_type` | `write` |
| `auth0.update_client_credential` | `client_id`, `credential_id`, `expires_at` | `write` |
| `auth0.delete_client_credential` | `client_id`, `credential_id` | `write` |

### Client grants

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_client_grants` | _none_ | `read` |
| `auth0.get_client_grant` | `client_grant_id` | `read` |
| `auth0.create_client_grant` | `client_id`, `audience` | `write` |
| `auth0.update_client_grant` | `client_grant_id` | `write` |
| `auth0.delete_client_grant` | `client_grant_id` | `write` |
| `auth0.list_client_grant_organizations` | `client_grant_id` | `read` |

### Resource servers (APIs)

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_resource_server` | `resource_server_id` | `read` |
| `auth0.create_resource_server` | `identifier` | `write` |
| `auth0.update_resource_server` | `resource_server_id` | `write` |
| `auth0.delete_resource_server` | `resource_server_id` | `write` |

### Logs, stats, grants, sessions, refresh tokens, jobs

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_log` | `log_id` | `read` |
| `auth0.get_active_users_count` | _none_ | `read` |
| `auth0.get_daily_stats` | _none_ | `read` |
| `auth0.list_grants` | _none_ | `read` |
| `auth0.delete_grant` | `grant_id` | `write` |
| `auth0.delete_user_grants` | `user_id` | `write` |
| `auth0.list_device_credentials` | _none_ | `read` |
| `auth0.delete_device_credential` | `device_credential_id` | `write` |
| `auth0.get_session` | `session_id` | `read` |
| `auth0.delete_session` | `session_id` | `write` |
| `auth0.revoke_session` | `session_id` | `write` |
| `auth0.list_refresh_tokens` | `user_id` | `read` |
| `auth0.get_refresh_token` | `refresh_token_id` | `read` |
| `auth0.delete_refresh_token` | `refresh_token_id` | `write` |
| `auth0.revoke_refresh_tokens` | _none_ | `write` |
| `auth0.get_job` | `job_id` | `read` |
| `auth0.list_job_errors` | `job_id` | `read` |
| `auth0.create_users_export` | _none_ | `write` |
| `auth0.send_verification_email` | `user_id` | `write` |

### Actions

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_action` | `action_id` | `read` |
| `auth0.create_action` | `name`, `supported_triggers` | `write` |
| `auth0.update_action` | `action_id` | `write` |
| `auth0.delete_action` | `action_id` | `write` |
| `auth0.deploy_action` | `action_id` | `write` |
| `auth0.test_action` | `action_id`, `payload` | `write` |
| `auth0.list_action_versions` | `action_id` | `read` |
| `auth0.get_action_version` | `action_id`, `version_id` | `read` |
| `auth0.deploy_action_version` | `action_id`, `version_id` | `write` |
| `auth0.get_action_execution` | `execution_id` | `read` |
| `auth0.list_action_triggers` | _none_ | `read` |
| `auth0.list_trigger_bindings` | `trigger_id` | `read` |
| `auth0.update_trigger_bindings` | `trigger_id`, `bindings` | `write` |

### Attack protection

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_attack_protection_setting` | `feature` | `read` |
| `auth0.update_brute_force_protection` | _none_ | `write` |
| `auth0.update_suspicious_ip_throttling` | _none_ | `write` |
| `auth0.update_breached_password_detection` | _none_ | `write` |
| `auth0.update_bot_detection` | _none_ | `write` |

### Groups, effective access, metadata and search

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_groups` | _none_ | `read` |
| `auth0.get_group` | `group_id` | `read` |
| `auth0.delete_group` | `group_id` | `write` |
| `auth0.list_group_members` | `group_id` | `read` |
| `auth0.list_group_roles` | `group_id` | `read` |
| `auth0.assign_group_roles` | `group_id`, `roles` | `write` |
| `auth0.remove_group_roles` | `group_id`, `roles` | `write` |
| `auth0.list_role_groups` | `role_id` | `read` |
| `auth0.assign_role_groups` | `role_id`, `groups` | `write` |
| `auth0.remove_role_groups` | `role_id`, `groups` | `write` |
| `auth0.list_user_groups` | `user_id` | `read` |
| `auth0.list_user_effective_roles` | `user_id` | `read` |
| `auth0.list_user_role_source_groups` | `user_id`, `role_id` | `read` |
| `auth0.list_user_effective_permissions` | `user_id`, `resource_server_identifier` | `read` |
| `auth0.list_user_permission_source_roles` | `user_id`, `resource_server_identifier`, `permission_name` | `read` |
| `auth0.list_user_connected_accounts` | `user_id` | `read` |
| `auth0.list_user_consent_signing_keys` | `user_id` | `read` |
| `auth0.get_user_consent_signing_key` | `user_id`, `kid` | `read` |
| `auth0.delete_user_consent_signing_key` | `user_id`, `kid` | `write` |
| `auth0.create_user_authentication_method` | `user_id`, `type` | `write` |
| `auth0.update_user_authentication_method` | `user_id`, `authentication_method_id` | `write` |
| `auth0.replace_user_authentication_methods` | `user_id`, `authentication_methods` | `write` |
| `auth0.update_session` | `session_id`, `session_metadata` | `write` |
| `auth0.update_refresh_token` | `refresh_token_id`, `refresh_token_metadata` | `write` |
| `auth0.search_clients` | _none_ | `read` |
| `auth0.search_client_grants` | _none_ | `read` |
| `auth0.search_resource_servers` | _none_ | `read` |

### Organization clients, connection configs, domains and groups

| Capability | Required params | Scope |
|---|---|---|
| `auth0.search_organizations` | _none_ | `read` |
| `auth0.list_organization_client_grants` | `organization_id` | `read` |
| `auth0.add_organization_client_grant` | `organization_id`, `client_grant_id` | `write` |
| `auth0.remove_organization_client_grant` | `organization_id`, `client_grant_id` | `write` |
| `auth0.list_organization_clients` | `organization_id` | `read` |
| `auth0.get_organization_client` | `organization_id`, `client_id` | `read` |
| `auth0.add_organization_clients` | `organization_id`, `clients` | `write` |
| `auth0.update_organization_client` | `organization_id`, `client_id`, `use_for_member_access` | `write` |
| `auth0.remove_organization_clients` | `organization_id`, `clients` | `write` |
| `auth0.list_organization_connection_configs` | `organization_id` | `read` |
| `auth0.get_organization_connection_config` | `organization_id`, `connection_id` | `read` |
| `auth0.add_organization_connection_config` | `organization_id`, `connection_id` | `write` |
| `auth0.update_organization_connection_config` | `organization_id`, `connection_id` | `write` |
| `auth0.delete_organization_connection_config` | `organization_id`, `connection_id` | `write` |
| `auth0.list_organization_discovery_domains` | `organization_id` | `read` |
| `auth0.get_organization_discovery_domain` | `organization_id`, `discovery_domain_id` | `read` |
| `auth0.get_organization_discovery_domain_by_name` | `organization_id`, `domain` | `read` |
| `auth0.create_organization_discovery_domain` | `organization_id`, `domain` | `write` |
| `auth0.update_organization_discovery_domain` | `organization_id`, `discovery_domain_id` | `write` |
| `auth0.delete_organization_discovery_domain` | `organization_id`, `discovery_domain_id` | `write` |
| `auth0.list_organization_member_effective_roles` | `organization_id`, `user_id` | `read` |
| `auth0.list_organization_member_role_source_groups` | `organization_id`, `user_id`, `role_id` | `read` |
| `auth0.list_organization_role_members` | `organization_id`, `role_id` | `read` |
| `auth0.list_organization_groups` | `organization_id` | `read` |
| `auth0.list_organization_group_roles` | `organization_id`, `group_id` | `read` |
| `auth0.assign_organization_group_roles` | `organization_id`, `group_id`, `roles` | `write` |
| `auth0.remove_organization_group_roles` | `organization_id`, `group_id`, `roles` | `write` |
| `auth0.list_organization_role_groups` | `organization_id`, `role_id` | `read` |

### Connection lifecycle, keys, SCIM and directory provisioning

| Capability | Required params | Scope |
|---|---|---|
| `auth0.delete_connection` | `connection_id` | `write` |
| `auth0.get_connection_status` | `connection_id` | `read` |
| `auth0.list_connection_clients` | `connection_id` | `read` |
| `auth0.update_connection_clients` | `connection_id`, `clients` | `write` |
| `auth0.delete_connection_user_by_email` | `connection_id`, `email` | `write` |
| `auth0.list_connection_keys` | `connection_id` | `read` |
| `auth0.create_connection_keys` | `connection_id` | `write` |
| `auth0.rotate_connection_keys` | `connection_id` | `write` |
| `auth0.list_scim_configurations` | _none_ | `read` |
| `auth0.get_scim_configuration` | `connection_id` | `read` |
| `auth0.create_scim_configuration` | `connection_id` | `write` |
| `auth0.update_scim_configuration` | `connection_id`, `user_id_attribute`, `mapping` | `write` |
| `auth0.delete_scim_configuration` | `connection_id` | `write` |
| `auth0.get_scim_default_mapping` | `connection_id` | `read` |
| `auth0.list_scim_tokens` | `connection_id` | `read` |
| `auth0.delete_scim_token` | `connection_id`, `token_id` | `write` |
| `auth0.list_directory_provisionings` | _none_ | `read` |
| `auth0.get_directory_provisioning` | `connection_id` | `read` |
| `auth0.create_directory_provisioning` | `connection_id` | `write` |
| `auth0.update_directory_provisioning` | `connection_id` | `write` |
| `auth0.delete_directory_provisioning` | `connection_id` | `write` |
| `auth0.get_directory_provisioning_default_mapping` | `connection_id` | `read` |
| `auth0.list_synchronized_groups` | `connection_id` | `read` |
| `auth0.add_synchronized_groups` | `connection_id`, `groups` | `write` |
| `auth0.replace_synchronized_groups` | `connection_id`, `groups` | `write` |
| `auth0.remove_synchronized_groups` | `connection_id`, `groups` | `write` |
| `auth0.start_directory_synchronization` | `connection_id` | `write` |

### Keys and network ACLs

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_signing_keys` | _none_ | `read` |
| `auth0.get_signing_key` | `kid` | `read` |
| `auth0.rotate_signing_key` | _none_ | `write` |
| `auth0.revoke_signing_key` | `kid` | `write` |
| `auth0.get_custom_signing_keys` | _none_ | `read` |
| `auth0.set_custom_signing_keys` | `keys` | `write` |
| `auth0.delete_custom_signing_keys` | _none_ | `write` |
| `auth0.list_encryption_keys` | _none_ | `read` |
| `auth0.get_encryption_key` | `kid` | `read` |
| `auth0.create_encryption_key` | `type` | `write` |
| `auth0.import_encryption_key` | `kid`, `wrapped_key` | `write` |
| `auth0.delete_encryption_key` | `kid` | `write` |
| `auth0.create_encryption_wrapping_key` | `kid` | `write` |
| `auth0.rekey_encryption_keys` | _none_ | `write` |
| `auth0.list_network_acl_keys` | _none_ | `read` |
| `auth0.get_network_acl_key` | `network_acl_key_id` | `read` |
| `auth0.create_network_acl_key` | `name`, `value` | `write` |
| `auth0.delete_network_acl_key` | `network_acl_key_id` | `write` |
| `auth0.list_network_acls` | _none_ | `read` |
| `auth0.get_network_acl` | `network_acl_id` | `read` |
| `auth0.create_network_acl` | `description`, `active`, `rule` | `write` |
| `auth0.replace_network_acl` | `network_acl_id`, `description`, `active`, `rule` | `write` |
| `auth0.update_network_acl` | `network_acl_id` | `write` |
| `auth0.delete_network_acl` | `network_acl_id` | `write` |

### Log streams and custom domains

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_log_streams` | _none_ | `read` |
| `auth0.get_log_stream` | `log_stream_id` | `read` |
| `auth0.create_log_stream` | `type`, `sink` | `write` |
| `auth0.update_log_stream` | `log_stream_id` | `write` |
| `auth0.delete_log_stream` | `log_stream_id` | `write` |
| `auth0.list_custom_domains` | _none_ | `read` |
| `auth0.get_custom_domain` | `custom_domain_id` | `read` |
| `auth0.get_default_custom_domain` | _none_ | `read` |
| `auth0.create_custom_domain` | `domain`, `type` | `write` |
| `auth0.update_custom_domain` | `custom_domain_id` | `write` |
| `auth0.set_default_custom_domain` | `domain` | `write` |
| `auth0.delete_custom_domain` | `custom_domain_id` | `write` |
| `auth0.test_custom_domain` | `custom_domain_id` | `read` |
| `auth0.verify_custom_domain` | `custom_domain_id` | `write` |

### Email, tenant, prompts and risk settings

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_email_provider` | _none_ | `read` |
| `auth0.configure_email_provider` | `name`, `credentials` | `write` |
| `auth0.update_email_provider` | _none_ | `write` |
| `auth0.delete_email_provider` | _none_ | `write` |
| `auth0.get_email_template` | `template_name` | `read` |
| `auth0.create_email_template` | `template_name`, `body`, `from`, `subject`, `syntax`, `enabled` | `write` |
| `auth0.update_email_template` | `template_name` | `write` |
| `auth0.replace_email_template` | `template_name`, `body`, `from`, `subject`, `syntax`, `enabled` | `write` |
| `auth0.get_tenant_settings` | _none_ | `read` |
| `auth0.update_tenant_settings` | _none_ | `write` |
| `auth0.get_prompt_settings` | _none_ | `read` |
| `auth0.update_prompt_settings` | _none_ | `write` |
| `auth0.get_prompt_custom_text` | `prompt`, `language` | `read` |
| `auth0.set_prompt_custom_text` | `prompt`, `language`, `custom_text` | `write` |
| `auth0.get_prompt_partials` | `prompt` | `read` |
| `auth0.set_prompt_partials` | `prompt`, `partials` | `write` |
| `auth0.list_prompt_renderings` | _none_ | `read` |
| `auth0.update_prompt_renderings` | `configs` | `write` |
| `auth0.get_prompt_screen_rendering` | `prompt`, `screen` | `read` |
| `auth0.update_prompt_screen_rendering` | `prompt`, `screen` | `write` |
| `auth0.get_risk_assessment_settings` | _none_ | `read` |
| `auth0.update_risk_assessment_settings` | `enabled` | `write` |
| `auth0.get_new_device_assessment` | _none_ | `read` |
| `auth0.update_new_device_assessment` | `remember_for` | `write` |
| `auth0.get_captcha_settings` | _none_ | `read` |
| `auth0.update_captcha_settings` | _none_ | `write` |
| `auth0.get_phone_provider_protection` | _none_ | `read` |
| `auth0.update_phone_provider_protection` | `type` | `write` |

### Guardian MFA

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_guardian_enrollment` | `enrollment_id` | `read` |
| `auth0.delete_guardian_enrollment` | `enrollment_id` | `write` |
| `auth0.create_guardian_enrollment_ticket` | `user_id` | `write` |
| `auth0.list_guardian_factors` | _none_ | `read` |
| `auth0.set_guardian_factor` | `factor`, `enabled` | `write` |
| `auth0.get_mfa_policies` | _none_ | `read` |
| `auth0.set_mfa_policies` | `policies` | `write` |
| `auth0.get_guardian_settings` | _none_ | `read` |
| `auth0.set_guardian_settings` | `display_remember_me_checkbox`, `remember_me_default_value`, `mfa_session_inactivity_timeout`, `mfa_session_overall_timeout` | `write` |
| `auth0.get_duo_settings` | _none_ | `read` |
| `auth0.set_duo_settings` | _none_ | `write` |
| `auth0.update_duo_settings` | _none_ | `write` |
| `auth0.get_email_factor_settings` | _none_ | `read` |
| `auth0.set_email_factor_settings` | `otp_length`, `otp_expiration_time` | `write` |
| `auth0.get_phone_factor_settings` | _none_ | `read` |
| `auth0.set_phone_factor_settings` | `otp_length`, `otp_expiration_time` | `write` |
| `auth0.get_phone_message_types` | _none_ | `read` |
| `auth0.set_phone_message_types` | `message_types` | `write` |
| `auth0.get_phone_selected_provider` | _none_ | `read` |
| `auth0.set_phone_selected_provider` | `provider` | `write` |
| `auth0.get_phone_templates` | _none_ | `read` |
| `auth0.set_phone_templates` | `enrollment_message`, `verification_message` | `write` |
| `auth0.get_phone_twilio_provider` | _none_ | `read` |
| `auth0.set_phone_twilio_provider` | _none_ | `write` |
| `auth0.get_push_selected_provider` | _none_ | `read` |
| `auth0.set_push_selected_provider` | `provider` | `write` |
| `auth0.get_push_apns_provider` | _none_ | `read` |
| `auth0.set_push_apns_provider` | _none_ | `write` |
| `auth0.update_push_apns_provider` | _none_ | `write` |
| `auth0.get_push_sns_provider` | _none_ | `read` |
| `auth0.set_push_sns_provider` | _none_ | `write` |
| `auth0.update_push_sns_provider` | _none_ | `write` |
| `auth0.set_push_fcm_provider` | `server_key` | `write` |
| `auth0.update_push_fcm_provider` | `server_key` | `write` |
| `auth0.set_push_fcmv1_provider` | `server_credentials` | `write` |
| `auth0.update_push_fcmv1_provider` | `server_credentials` | `write` |

### Actions modules

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_action_modules` | _none_ | `read` |
| `auth0.get_action_module` | `module_id` | `read` |
| `auth0.create_action_module` | `name`, `code` | `write` |
| `auth0.update_action_module` | `module_id` | `write` |
| `auth0.delete_action_module` | `module_id` | `write` |
| `auth0.list_action_module_actions` | `module_id` | `read` |
| `auth0.list_action_module_versions` | `module_id` | `read` |
| `auth0.get_action_module_version` | `module_id`, `module_version_id` | `read` |
| `auth0.publish_action_module` | `module_id` | `write` |
| `auth0.rollback_action_module` | `module_id`, `module_version_id` | `write` |

### Event streams

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_event_streams` | _none_ | `read` |
| `auth0.get_event_stream` | `event_stream_id` | `read` |
| `auth0.create_event_stream` | `destination` | `write` |
| `auth0.update_event_stream` | `event_stream_id` | `write` |
| `auth0.delete_event_stream` | `event_stream_id` | `write` |
| `auth0.list_event_deliveries` | `event_stream_id` | `read` |
| `auth0.get_event_delivery` | `event_stream_id`, `event_id` | `read` |
| `auth0.redeliver_events` | `event_stream_id` | `write` |
| `auth0.redeliver_event` | `event_stream_id`, `event_id` | `write` |
| `auth0.test_event_stream` | `event_stream_id`, `event_type` | `write` |

### Branding

| Capability | Required params | Scope |
|---|---|---|
| `auth0.get_branding_settings` | _none_ | `read` |
| `auth0.update_branding_settings` | _none_ | `write` |
| `auth0.get_universal_login_template` | _none_ | `read` |
| `auth0.set_universal_login_template` | `template` | `write` |
| `auth0.delete_universal_login_template` | _none_ | `write` |
| `auth0.get_default_branding_theme` | _none_ | `read` |
| `auth0.get_branding_theme` | `theme_id` | `read` |
| `auth0.create_branding_theme` | `borders`, `colors`, `fonts`, `page_background`, `widget` | `write` |
| `auth0.update_branding_theme` | `theme_id`, `borders`, `colors`, `fonts`, `page_background`, `widget` | `write` |
| `auth0.delete_branding_theme` | `theme_id` | `write` |
| `auth0.list_branding_phone_providers` | _none_ | `read` |
| `auth0.get_branding_phone_provider` | `provider_id` | `read` |
| `auth0.create_branding_phone_provider` | `name`, `credentials` | `write` |
| `auth0.update_branding_phone_provider` | `provider_id` | `write` |
| `auth0.delete_branding_phone_provider` | `provider_id` | `write` |
| `auth0.test_branding_phone_provider` | `provider_id`, `to` | `write` |
| `auth0.list_branding_phone_templates` | _none_ | `read` |
| `auth0.get_branding_phone_template` | `template_id` | `read` |
| `auth0.create_branding_phone_template` | _none_ | `write` |
| `auth0.update_branding_phone_template` | `template_id` | `write` |
| `auth0.reset_branding_phone_template` | `template_id` | `write` |
| `auth0.delete_branding_phone_template` | `template_id` | `write` |
| `auth0.test_branding_phone_template` | `template_id`, `to` | `write` |

### Flows and forms

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_flows` | _none_ | `read` |
| `auth0.get_flow` | `flow_id` | `read` |
| `auth0.create_flow` | `name` | `write` |
| `auth0.update_flow` | `flow_id` | `write` |
| `auth0.delete_flow` | `flow_id` | `write` |
| `auth0.list_flow_executions` | `flow_id` | `read` |
| `auth0.get_flow_execution` | `flow_id`, `execution_id` | `read` |
| `auth0.delete_flow_execution` | `flow_id`, `execution_id` | `write` |
| `auth0.list_flow_vault_connections` | _none_ | `read` |
| `auth0.get_flow_vault_connection` | `vault_connection_id` | `read` |
| `auth0.create_flow_vault_connection` | `name`, `app_id` | `write` |
| `auth0.update_flow_vault_connection` | `vault_connection_id` | `write` |
| `auth0.delete_flow_vault_connection` | `vault_connection_id` | `write` |
| `auth0.list_forms` | _none_ | `read` |
| `auth0.get_form` | `form_id` | `read` |
| `auth0.create_form` | `name` | `write` |
| `auth0.update_form` | `form_id` | `write` |
| `auth0.delete_form` | `form_id` | `write` |

### Client, connection, attribute and SSO profiles

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_client_profiles` | _none_ | `read` |
| `auth0.get_client_profile` | `client_profile_id` | `read` |
| `auth0.create_client_profile` | `name`, `client_configuration`, `apply_policy` | `write` |
| `auth0.update_client_profile` | `client_profile_id` | `write` |
| `auth0.delete_client_profile` | `client_profile_id` | `write` |
| `auth0.preview_cimd_client` | `external_client_id` | `read` |
| `auth0.register_cimd_client` | `external_client_id` | `write` |
| `auth0.list_connection_profiles` | _none_ | `read` |
| `auth0.get_connection_profile` | `connection_profile_id` | `read` |
| `auth0.create_connection_profile` | `name` | `write` |
| `auth0.update_connection_profile` | `connection_profile_id` | `write` |
| `auth0.delete_connection_profile` | `connection_profile_id` | `write` |
| `auth0.list_connection_profile_templates` | _none_ | `read` |
| `auth0.get_connection_profile_template` | `template_id` | `read` |
| `auth0.list_user_attribute_profiles` | _none_ | `read` |
| `auth0.get_user_attribute_profile` | `user_attribute_profile_id` | `read` |
| `auth0.create_user_attribute_profile` | `name`, `user_attributes` | `write` |
| `auth0.update_user_attribute_profile` | `user_attribute_profile_id` | `write` |
| `auth0.delete_user_attribute_profile` | `user_attribute_profile_id` | `write` |
| `auth0.list_user_attribute_profile_templates` | _none_ | `read` |
| `auth0.get_user_attribute_profile_template` | `template_id` | `read` |
| `auth0.list_token_exchange_profiles` | _none_ | `read` |
| `auth0.get_token_exchange_profile` | `token_exchange_profile_id` | `read` |
| `auth0.create_token_exchange_profile` | `name`, `subject_token_type`, `action_id` | `write` |
| `auth0.update_token_exchange_profile` | `token_exchange_profile_id` | `write` |
| `auth0.delete_token_exchange_profile` | `token_exchange_profile_id` | `write` |
| `auth0.list_self_service_profiles` | _none_ | `read` |
| `auth0.get_self_service_profile` | `profile_id` | `read` |
| `auth0.create_self_service_profile` | `name` | `write` |
| `auth0.update_self_service_profile` | `profile_id` | `write` |
| `auth0.delete_self_service_profile` | `profile_id` | `write` |
| `auth0.get_self_service_custom_text` | `profile_id`, `language`, `page` | `read` |
| `auth0.set_self_service_custom_text` | `profile_id`, `language`, `page`, `texts` | `write` |
| `auth0.revoke_sso_ticket` | `profile_id`, `ticket_id` | `write` |

### Experimentation

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_experiments` | _none_ | `read` |
| `auth0.get_experiment` | `experiment_id` | `read` |
| `auth0.create_experiment` | `name`, `feature_flag_id`, `authentication_flow`, `allocation_strategy` | `write` |
| `auth0.update_experiment` | `experiment_id` | `write` |
| `auth0.delete_experiment` | `experiment_id` | `write` |
| `auth0.advance_experiment_ramp` | `experiment_id`, `target_level` | `write` |
| `auth0.validate_experiment` | `experiment_id` | `read` |
| `auth0.list_feature_flags` | _none_ | `read` |
| `auth0.get_feature_flag` | `feature_flag_id` | `read` |
| `auth0.create_feature_flag` | `name`, `parameters` | `write` |
| `auth0.update_feature_flag` | `feature_flag_id` | `write` |
| `auth0.delete_feature_flag` | `feature_flag_id` | `write` |
| `auth0.list_feature_flag_variations` | `feature_flag_id` | `read` |
| `auth0.get_feature_flag_variation` | `feature_flag_id`, `variation_id` | `read` |
| `auth0.create_feature_flag_variation` | `feature_flag_id`, `name`, `overrides` | `write` |
| `auth0.update_feature_flag_variation` | `feature_flag_id`, `variation_id` | `write` |
| `auth0.delete_feature_flag_variation` | `feature_flag_id`, `variation_id` | `write` |
| `auth0.list_experiment_segments` | _none_ | `read` |
| `auth0.get_experiment_segment` | `segment_id` | `read` |
| `auth0.create_experiment_segment` | `name`, `rules` | `write` |
| `auth0.update_experiment_segment` | `segment_id` | `write` |
| `auth0.delete_experiment_segment` | `segment_id` | `write` |

### Agents, portals, rate limits and credentials

| Capability | Required params | Scope |
|---|---|---|
| `auth0.list_agents` | _none_ | `read` |
| `auth0.get_agent` | `agent_id` | `read` |
| `auth0.create_agent` | `name` | `write` |
| `auth0.update_agent` | `agent_id` | `write` |
| `auth0.delete_agent` | `agent_id` | `write` |
| `auth0.list_portals` | _none_ | `read` |
| `auth0.get_portal` | `portal_id` | `read` |
| `auth0.create_portal` | `name`, `slug`, `client` | `write` |
| `auth0.update_portal` | `portal_id` | `write` |
| `auth0.delete_portal` | `portal_id` | `write` |
| `auth0.list_rate_limit_policies` | _none_ | `read` |
| `auth0.get_rate_limit_policy` | `rate_limit_policy_id` | `read` |
| `auth0.create_rate_limit_policy` | `resource`, `consumer`, `consumer_selector`, `configuration` | `write` |
| `auth0.update_rate_limit_policy` | `rate_limit_policy_id`, `configuration` | `write` |
| `auth0.delete_rate_limit_policy` | `rate_limit_policy_id` | `write` |
| `auth0.get_supplemental_signals` | _none_ | `read` |
| `auth0.update_supplemental_signals` | `akamai_enabled` | `write` |
| `auth0.list_vc_templates` | _none_ | `read` |
| `auth0.get_vc_template` | `template_id` | `read` |
| `auth0.create_vc_template` | `name`, `type`, `dialect`, `presentation`, `well_known_trusted_issuers` | `write` |
| `auth0.update_vc_template` | `template_id` | `write` |
| `auth0.delete_vc_template` | `template_id` | `write` |

## Validation checklist

- [ ] `tenant_domain` lives in credentials, never in `parameter_schema`.
- [ ] Role IDs carry `pattern: ^rol_[A-Za-z0-9]+$`.
- [ ] `per_page` and `take` clamped to 100.
- [ ] Free-text `q` documented as runtime-opaque read surface.
- [ ] `user_metadata` / `app_metadata` documented as runtime-opaque.
- [ ] Every capability in `_WRITE_CAPABILITY_IDS` requires the `write` scope and is flagged `destructive`.
- [ ] `python -m py_compile connector-auth0/*.py` clean.

## Known follow-ups

1. **Connections get/create/update** (`GET/POST/PATCH /connections`),
   client connections (`GET /clients/{id}/connections`) and identity
   link/unlink. Connection `options` and linked identities carry upstream
   IdP secrets; these wait for the allowlist scrubbers in PR #24.
2. **SCIM token creation** (`POST /connections/{id}/scim-configuration/tokens`)
   is not exposed: the token is only returned once and would be scrubbed.
3. **Self-service SSO ticket creation**
   (`POST /self-service-profiles/{id}/sso-ticket`) is not exposed: the
   ticket URL lets its holder configure an enterprise connection, and
   scrubbing it makes the call useless. `revoke_sso_ticket` is available.
4. **User tickets** (`POST /tickets/password-change`,
   `POST /tickets/email-verification`) are not exposed: the ticket URL lets
   its holder set the user's password or verify the email as the user, and
   scrubbing it makes the call useless. `send_verification_email` covers
   email verification.
5. **MFA recovery code regeneration**
   (`POST /users/{id}/recovery-code-regeneration`) is not exposed: the
   response is the user's new recovery code, a credential; scrubbing it would
   only lock the user out of their old code.
6. **Device credential creation** (`POST /device-credentials`) needs
   `create:current_user_device_credentials`, a user access token permission
   that a machine-to-machine client cannot hold.
7. **Event subscription** (`GET /events`) is Server-Sent Events only and
   does not fit the request/response contract.
8. **Jobs API** (`POST /jobs/users-imports` etc.) — async; needs polling
   pattern outside the current scope.
9. **Per-tenant rate-limit observability** — Management API is 50 req/sec
   free tier; emit metering events so operators can budget.
