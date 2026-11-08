# Okta Connector — Target Schema Spec

Target `parameter_schema` for every Okta capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: `capability-schema-conventions.md`
- Audit findings: [`../docs/agent-permissioning/okta.md`](../docs/agent-permissioning/okta.md)
- Provider docs: <https://developer.okta.com/docs/reference/core-okta-api/>

## Design decisions (settled)

1. **`domain` is credential-bound, never a parameter.** The Okta tenant is the
   keystone scope — pinning it via credentials prevents agents from pivoting
   across orgs. Operators rotating tenants must re-issue credentials.
2. **Dual auth modes accepted by the adapter.** Credentials carry either
   `{api_token, domain}` (SSWS admin header) or `{access_token, domain}`
   (OAuth2 bearer). SSWS tokens are admin-scoped and should be rotated by
   operators; OAuth2 mode is preferred where the provider supports it.
3. **`user_id` resolver-binds to `okta.list_users`.** Sourced from list,
   never typed by agents.
4. **`group_id` resolver-binds to `okta.list_groups`.** Sourced from list.
5. **`app_id` resolver-binds to `okta.list_applications`.** Sourced from list.
6. **`profile` (create_user) and `credentials` (create_user) are free-form
   objects.** Per-tenant profile schema extensions make these unconstrainable
   at the platform level. Granting `create_user` is equivalent to full user
   provisioning rights for any profile shape the tenant accepts.
7. **`filter`/`q`/`search` on list_users/list_groups/list_applications are
   free-form expressions.** SCIM filter syntax is too expressive to constrain
   declaratively. Document as a broad read surface.
8. **`limit` clamped 1–200** (Okta's hard ceiling; per-endpoint defaults vary,
   we pass through whatever the operator sends within the cap).
9. **Pagination uses opaque `after` cursors** extracted from the `Link:
   rel="next"` response header by the adapter, returned in `next_after`.

## Shared property builders

```python
def _user_id_prop():
    return {
        "type": "string",
        "description": "Okta user ID (opaque)",
        "x-enum-from": "okta.list_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].profile.login",
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "Okta group ID (opaque)",
        "x-enum-from": "okta.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].profile.name",
    }
```

## Per-capability target schemas

### `okta.list_users`

```python
{
    "type": "object",
    "properties": {
        "filter": {"type": "string"},
        "q": {"type": "string"},
        "search": {"type": "string"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
        "after": {"type": "string"},
    },
}
```

Source for `user_id` binding.

---

### `okta.get_user`

```python
{
    "type": "object",
    "properties": {"user_id": _user_id_prop()},
    "required": ["user_id"],
}
```

---

### `okta.create_user`

```python
{
    "type": "object",
    "properties": {
        "profile": {
            "type": "object",
            "properties": {
                "firstName": {"type": "string"},
                "lastName": {"type": "string"},
                "email": {"type": "string", "format": "email"},
                "login": {"type": "string"},
            },
            "required": ["firstName", "lastName", "email", "login"],
        },
        "credentials": {"type": "object"},
        "groupIds": {"type": "array", "items": {"type": "string"}},
        "activate": {"type": "boolean", "default": True},
    },
    "required": ["profile"],
}
```

Adapter additionally enforces the four required `profile.*` fields at runtime.
Custom profile attributes (per-tenant Universal Directory schema) pass through
unrestricted by design.

---

### `okta.deactivate_user`

```python
{
    "type": "object",
    "properties": {
        "user_id": _user_id_prop(),
        "sendEmail": {"type": "boolean", "default": False},
    },
    "required": ["user_id"],
}
```

---

### `okta.list_groups`

```python
{
    "type": "object",
    "properties": {
        "filter": {"type": "string"},
        "q": {"type": "string"},
        "search": {"type": "string"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
        "after": {"type": "string"},
    },
}
```

Source for `group_id` binding.

---

### `okta.list_group_members`

```python
{
    "type": "object",
    "properties": {
        "group_id": _group_id_prop(),
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
        "after": {"type": "string"},
    },
    "required": ["group_id"],
}
```

---

### `okta.add_user_to_group` / `okta.remove_user_from_group`

```python
{
    "type": "object",
    "properties": {
        "group_id": _group_id_prop(),
        "user_id": _user_id_prop(),
    },
    "required": ["group_id", "user_id"],
}
```

---

### `okta.list_applications`

```python
{
    "type": "object",
    "properties": {
        "filter": {"type": "string"},
        "q": {"type": "string"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
        "after": {"type": "string"},
    },
}
```

---

### `okta.list_user_applications`

```python
{
    "type": "object",
    "properties": {"user_id": _user_id_prop()},
    "required": ["user_id"],
}
```

## Validation checklist

- [ ] `domain` never appears in any `parameter_schema` (credential-only).
- [ ] No `$param:` references in `x-enum-from-args` (no cross-list dependencies
      in this batch).
- [ ] Free-form fields (`profile`, `credentials`, `filter`, `q`, `search`) are
      called out as unconstrainable in the permissioning doc.
- [ ] `pytest -x` clean.

## ID bindings added with the wider API surface

Every new ID parameter binds to the list capability that produces it:

| Param | `x-enum-from` | Value path |
|---|---|---|
| `app_id` | `okta.list_applications` | `$.applications[*].id` |
| `rule_id` | `okta.list_group_rules` | `$.rules[*].id` |
| `owner_id` (remove) | `okta.list_group_owners` | `$.owners[*].id` |
| `role_assignment_id` | `okta.list_user_roles` / `okta.list_group_roles` | `$.roles[*].id` |
| `grant_id` | `okta.list_user_grants` | `$.grants[*].id` |
| `client_id` | `okta.list_user_clients` | `$.clients[*].client_id` |
| `token_id` | `okta.list_user_client_tokens` | `$.tokens[*].id` |
| `factor_id` | `okta.list_user_factors` | `$.factors[*].id` |
| `zone_id` | `okta.list_network_zones` | `$.zones[*].id` |
| `trusted_origin_id` | `okta.list_trusted_origins` | `$.trusted_origins[*].id` |
| `event_hook_id` | `okta.list_event_hooks` | `$.event_hooks[*].id` |
| `api_token_id` | `okta.list_api_tokens` | `$.api_tokens[*].id` |
| `policy_id` | `okta.list_policies` | `$.policies[*].id` |
| `resourceId` (map_resource_to_policy) | `okta.list_policies` | `$.policies[*].id` |
| `policy_mapping_id` | `okta.list_policy_mappings` | `$.mappings[*].id` |
| `policy_rule_id` | `okta.list_policy_rules` | `$.rules[*].id` |
| `associated_server_id` | `okta.list_associated_authorization_servers` | `$.authorization_servers[*].id` |
| `claim_id` | `okta.list_authorization_server_claims` | `$.claims[*].id` |
| `auth_server_client_id` | `okta.list_authorization_server_clients` | `$.clients[*].client_id` |
| `auth_server_token_id` | `okta.list_authorization_server_client_tokens` | `$.tokens[*].id` |
| `auth_server_key_id` | `okta.list_authorization_server_keys` | `$.keys[*].kid` |
| `auth_server_policy_id` | `okta.list_authorization_server_policies` | `$.policies[*].id` |
| `auth_server_rule_id` | `okta.list_authorization_server_policy_rules` | `$.rules[*].id` |
| `scope_id` | `okta.list_authorization_server_scopes` | `$.scopes[*].id` |
| `resource_server_key_id` | `okta.list_resource_server_keys` | `$.keys[*].id` |
| `idp_id` | `okta.list_identity_providers` | `$.identity_providers[*].id` |
| `idp_key_id` | `okta.list_identity_provider_keys` | `$.keys[*].kid` |
| `idp_csr_id` | `okta.list_identity_provider_csrs` | `$.csrs[*].id` |
| `idp_signing_key_id` | `okta.list_identity_provider_signing_keys` | `$.keys[*].kid` |
| `idp_user_id` | `okta.list_identity_provider_users` | `$.users[*].id` |
| `authenticator_id` | `okta.list_authenticators` | `$.authenticators[*].id` |
| `device_id` | `okta.list_devices` | `$.devices[*].id` |
| `device_assurance_id` | `okta.list_device_assurance_policies` | `$.device_assurances[*].id` |
| `device_integration_id` | `okta.list_device_integrations` | `$.device_integrations[*].id` |
| `user_type_id` | `okta.list_user_types` | `$.user_types[*].id` |
| `ui_schema_id` | `okta.list_ui_schemas` | `$.ui_schemas[*].id` |
| `profile_mapping_id` | `okta.list_profile_mappings` | `$.mappings[*].id` |
| `linked_object_name` | `okta.list_linked_object_definitions` | `$.linked_objects[*].primary.name` |
| `inline_hook_id` | `okta.list_inline_hooks` | `$.inline_hooks[*].id` |
| `log_stream_id` | `okta.list_log_streams` | `$.log_streams[*].id` |
| `hook_key_id` | `okta.list_hook_keys` | `$.hook_keys[*].id` |
| `custom_role_id` | `okta.list_custom_roles` | `$.roles[*].id` |
| `resource_set_id` | `okta.list_resource_sets` | `$.resource_sets[*].id` |
| `resource_id` | `okta.list_resource_set_resources` | `$.resources[*].id` |
| `binding_role_id` | `okta.list_resource_set_bindings` | `$.roles[*].id` |
| `member_id` | `okta.list_resource_set_binding_members` | `$.members[*].id` |
| `feature_id` | `okta.list_features` | `$.features[*].id` |
| `behavior_id` | `okta.list_behavior_rules` | `$.behaviors[*].id` |
| `cwo_connection_id` | `okta.list_cross_app_access_connections` | `$.connections[*].id` |
| `feature_name` | `okta.list_application_features` | `$.features[*].name` |
| `app_grant_id` | `okta.list_application_grants` | `$.grants[*].id` |
| `allowed_app_id` | `okta.list_interclient_allowed_apps` | `$.apps[*].id` |
| `app_csr_id` | `okta.list_application_csrs` | `$.csrs[*].id` |
| `app_key_id` | `okta.list_application_keys` | `$.keys[*].kid` |
| `federated_claim_id` | `okta.list_federated_claims` | `$.claims[*].id` |
| `jwk_id` | `okta.list_application_jwks` | `$.keys[*].id` |
| `client_secret_id` | `okta.list_application_client_secrets` | `$.client_secrets[*].id` |
| `app_token_id` | `okta.list_application_tokens` | `$.tokens[*].id` |
| `group_push_mapping_id` | `okta.list_group_push_mappings` | `$.mappings[*].id` |
| `api_service_id` | `okta.list_api_service_integrations` | `$.api_services[*].id` |
| `api_service_secret_id` | `okta.list_api_service_integration_secrets` | `$.client_secrets[*].id` |
| `brand_id` | `okta.list_brands` | `$.brands[*].id` |
| `theme_id` | `okta.list_brand_themes` | `$.themes[*].id` |
| `template_name` | `okta.list_email_templates` | `$.templates[*].name` |
| `customization_id` | `okta.list_email_customizations` | `$.customizations[*].id` |
| `domain_id` | `okta.list_custom_domains` | `$.domains[*].id` |
| `email_domain_id` | `okta.list_email_domains` | `$.email_domains[*].id` |
| `email_server_id` | `okta.list_email_servers` | `$.email_servers[*].id` |
| `sms_template_id` | `okta.list_sms_templates` | `$.templates[*].id` |
| `captcha_id` | `okta.list_captchas` | `$.captchas[*].id` |
| `principal_rate_limit_id` | `okta.list_principal_rate_limits` | `$.rate_limits[*].id` |
| `branch_id` | `okta.list_policy_branches` | `$.branches[*].id` |
| `branch_rule_id` | `okta.list_policy_branch_rules` | `$.rules[*].id` |
| `history_branch_id` | `okta.list_policy_history` | `$.history[*].id` |
| `authenticator_group_id` | `okta.list_authenticator_groups` | `$.authenticator_groups[*].id` |
| `governance_grant_id` | `okta.get_user_role_governance` | `$.governance.grants[*].grantId` |
| `client_role_assignment_id` | `okta.list_client_roles` | `$.roles[*].id` |
| `enrollment_id` | `okta.list_user_authenticator_enrollments` | `$.enrollments[*].id` |
| `yubikey_token_id` | `okta.list_yubikey_tokens` | `$.tokens[*].id` |
| `webauthn_enrollment_id` | `okta.list_webauthn_preregistrations` | `$.enrollments[*].id` |
| `os_account_id` | `okta.list_device_os_accounts` | `$.os_accounts[*].id` |
| `posture_check_id` | `okta.list_device_posture_checks` | `$.posture_checks[*].id` |
| `push_provider_id` | `okta.list_push_providers` | `$.push_providers[*].id` |
| `telephony_provider_id` | `okta.list_telephony_providers` | `$.telephony_providers[*].id` |
| `certificate_authority_id` | `okta.list_certificate_authorities` | `$.certificate_authorities[*].authorityInstanceId` |
| `realm_id` | `okta.list_realms` | `$.realms[*].id` |
| `realm_assignment_id` | `okta.list_realm_assignments` | `$.assignments[*].id` |
| `identity_source_session_id` | `okta.list_identity_source_sessions` | `$.sessions[*].id` |
| `agent_pool_id` | `okta.list_agent_pools` | `$.agent_pools[*].id` |
| `agent_update_id` | `okta.list_agent_pool_updates` | `$.updates[*].id` |
| `security_events_provider_id` | `okta.list_security_events_providers` | `$.providers[*].id` |

`session_id` has no list source; it comes from `authenticationContext.externalSessionId`
in System Log events. Admin role `type` is an enum of Okta's standard roles plus
`CUSTOM`, which also needs `role` and `resource_set`.

The full capability list with HTTP mapping and Okta OAuth scope lives in
[`../docs/okta.md`](../docs/okta.md).
