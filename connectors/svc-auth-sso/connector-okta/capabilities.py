"""Okta connector capability declarations.

Permissioning hinges:
- ``domain`` is fixed by credentials — not exposed as a runtime parameter, so
  agents cannot pivot to a different Okta tenant.
- ``user_id``, ``group_id``, ``application_id`` are opaque runtime IDs sourced
  from list capabilities via ``x-enum-from``.
- Mutating capabilities (``create_user``, ``deactivate_user``,
  ``add_user_to_group``, ``remove_user_from_group``) are flagged
  ``default: False`` in scope options so operators must opt in.
"""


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


def _app_id_prop():
    return {
        "type": "string",
        "description": "Okta application (app) ID (opaque)",
        "x-enum-from": "okta.list_applications",
        "x-enum-value-path": "$.applications[*].id",
        "x-enum-label-path": "$.applications[*].label",
    }


def _auth_server_id_prop():
    return {
        "type": "string",
        "description": "Okta custom authorization server ID (opaque)",
        "x-enum-from": "okta.list_authorization_servers",
        "x-enum-value-path": "$.authorization_servers[*].id",
        "x-enum-label-path": "$.authorization_servers[*].name",
    }


def _rule_id_prop():
    return {
        "type": "string",
        "description": "Group rule ID, picked from the list of group rules",
        "x-enum-from": "okta.list_group_rules",
        "x-enum-value-path": "$.rules[*].id",
        "x-enum-label-path": "$.rules[*].name",
    }


def _zone_id_prop():
    return {
        "type": "string",
        "description": "Network zone ID, picked from the list of network zones",
        "x-enum-from": "okta.list_network_zones",
        "x-enum-value-path": "$.zones[*].id",
        "x-enum-label-path": "$.zones[*].name",
    }


def _trusted_origin_id_prop():
    return {
        "type": "string",
        "description": "Trusted origin ID, picked from the list of trusted origins",
        "x-enum-from": "okta.list_trusted_origins",
        "x-enum-value-path": "$.trusted_origins[*].id",
        "x-enum-label-path": "$.trusted_origins[*].name",
    }


def _event_hook_id_prop():
    return {
        "type": "string",
        "description": "Event hook ID, picked from the list of event hooks",
        "x-enum-from": "okta.list_event_hooks",
        "x-enum-value-path": "$.event_hooks[*].id",
        "x-enum-label-path": "$.event_hooks[*].name",
    }


def _api_token_id_prop():
    return {
        "type": "string",
        "description": "API token ID, picked from the list of API tokens",
        "x-enum-from": "okta.list_api_tokens",
        "x-enum-value-path": "$.api_tokens[*].id",
        "x-enum-label-path": "$.api_tokens[*].name",
    }


def _user_role_id_prop():
    return {
        "type": "string",
        "description": "Role assignment ID, picked from the user's admin roles",
        "x-enum-from": "okta.list_user_roles",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].label",
    }


def _group_role_id_prop():
    return {
        "type": "string",
        "description": "Role assignment ID, picked from the group's admin roles",
        "x-enum-from": "okta.list_group_roles",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].label",
    }


def _grant_id_prop():
    return {
        "type": "string",
        "description": "OAuth grant ID, picked from the user's grants",
        "x-enum-from": "okta.list_user_grants",
        "x-enum-value-path": "$.grants[*].id",
        "x-enum-label-path": "$.grants[*].scopeId",
    }


def _client_id_prop():
    return {
        "type": "string",
        "description": "OAuth client ID, picked from the clients the user has granted",
        "x-enum-from": "okta.list_user_clients",
        "x-enum-value-path": "$.clients[*].client_id",
        "x-enum-label-path": "$.clients[*].client_name",
    }


def _user_token_id_prop():
    return {
        "type": "string",
        "description": "Refresh token ID, picked from the user's tokens for the client",
        "x-enum-from": "okta.list_user_client_tokens",
        "x-enum-value-path": "$.tokens[*].id",
        "x-enum-label-path": "$.tokens[*].id",
    }


def _factor_id_prop():
    return {
        "type": "string",
        "description": "Factor ID, picked from the user's enrolled factors",
        "x-enum-from": "okta.list_user_factors",
        "x-enum-value-path": "$.factors[*].id",
        "x-enum-label-path": "$.factors[*].factorType",
    }


def _owner_id_prop():
    return {
        "type": "string",
        "description": "Owner ID, picked from the group's owners",
        "x-enum-from": "okta.list_group_owners",
        "x-enum-value-path": "$.owners[*].id",
        "x-enum-label-path": "$.owners[*].displayName",
    }


def _session_id_prop():
    return {
        "type": "string",
        "description": "Okta session ID, from authenticationContext.externalSessionId in System Log events",
    }


def _policy_id_prop():
    return {
        "type": "string",
        "description": "Policy ID, picked from the list of policies",
        "x-enum-from": "okta.list_policies",
        "x-enum-value-path": "$.policies[*].id",
        "x-enum-label-path": "$.policies[*].name",
    }


def _policy_mapping_id_prop():
    return {
        "type": "string",
        "description": "Policy mapping ID, picked from the policy's mappings",
        "x-enum-from": "okta.list_policy_mappings",
        "x-enum-value-path": "$.mappings[*].id",
        "x-enum-label-path": "$.mappings[*].id",
    }


def _policy_rule_id_prop():
    return {
        "type": "string",
        "description": "Policy rule ID, picked from the policy's rules",
        "x-enum-from": "okta.list_policy_rules",
        "x-enum-value-path": "$.rules[*].id",
        "x-enum-label-path": "$.rules[*].name",
    }


def _associated_server_id_prop():
    return {
        "type": "string",
        "description": "Associated authorization server ID, picked from the associated servers",
        "x-enum-from": "okta.list_associated_authorization_servers",
        "x-enum-value-path": "$.authorization_servers[*].id",
        "x-enum-label-path": "$.authorization_servers[*].name",
    }


def _claim_id_prop():
    return {
        "type": "string",
        "description": "Claim ID, picked from the authorization server's claims",
        "x-enum-from": "okta.list_authorization_server_claims",
        "x-enum-value-path": "$.claims[*].id",
        "x-enum-label-path": "$.claims[*].name",
    }


def _auth_server_client_id_prop():
    return {
        "type": "string",
        "description": "OAuth client ID, picked from the clients holding tokens on the server",
        "x-enum-from": "okta.list_authorization_server_clients",
        "x-enum-value-path": "$.clients[*].client_id",
        "x-enum-label-path": "$.clients[*].client_name",
    }


def _auth_server_token_id_prop():
    return {
        "type": "string",
        "description": "Refresh token ID, picked from the client's tokens on the server",
        "x-enum-from": "okta.list_authorization_server_client_tokens",
        "x-enum-value-path": "$.tokens[*].id",
        "x-enum-label-path": "$.tokens[*].id",
    }


def _auth_server_key_id_prop():
    return {
        "type": "string",
        "description": "Signing key ID (kid), picked from the authorization server's keys",
        "x-enum-from": "okta.list_authorization_server_keys",
        "x-enum-value-path": "$.keys[*].kid",
        "x-enum-label-path": "$.keys[*].status",
    }


def _auth_server_policy_id_prop():
    return {
        "type": "string",
        "description": "Access policy ID, picked from the authorization server's policies",
        "x-enum-from": "okta.list_authorization_server_policies",
        "x-enum-value-path": "$.policies[*].id",
        "x-enum-label-path": "$.policies[*].name",
    }


def _auth_server_rule_id_prop():
    return {
        "type": "string",
        "description": "Access policy rule ID, picked from the policy's rules",
        "x-enum-from": "okta.list_authorization_server_policy_rules",
        "x-enum-value-path": "$.rules[*].id",
        "x-enum-label-path": "$.rules[*].name",
    }


def _scope_id_prop():
    return {
        "type": "string",
        "description": "Scope ID, picked from the authorization server's scopes",
        "x-enum-from": "okta.list_authorization_server_scopes",
        "x-enum-value-path": "$.scopes[*].id",
        "x-enum-label-path": "$.scopes[*].name",
    }


def _resource_server_key_id_prop():
    return {
        "type": "string",
        "description": "Encryption key ID, picked from the resource server keys",
        "x-enum-from": "okta.list_resource_server_keys",
        "x-enum-value-path": "$.keys[*].id",
        "x-enum-label-path": "$.keys[*].kid",
    }


def _idp_id_prop():
    return {
        "type": "string",
        "description": "Identity provider ID, picked from the list of identity providers",
        "x-enum-from": "okta.list_identity_providers",
        "x-enum-value-path": "$.identity_providers[*].id",
        "x-enum-label-path": "$.identity_providers[*].name",
    }


def _idp_key_id_prop():
    return {
        "type": "string",
        "description": "IdP trust certificate key ID (kid), picked from the IdP key store",
        "x-enum-from": "okta.list_identity_provider_keys",
        "x-enum-value-path": "$.keys[*].kid",
        "x-enum-label-path": "$.keys[*].kid",
    }


def _idp_csr_id_prop():
    return {
        "type": "string",
        "description": "Certificate signing request ID, picked from the IdP's CSRs",
        "x-enum-from": "okta.list_identity_provider_csrs",
        "x-enum-value-path": "$.csrs[*].id",
        "x-enum-label-path": "$.csrs[*].id",
    }


def _idp_signing_key_id_prop():
    return {
        "type": "string",
        "description": "Signing key ID (kid), picked from the IdP's signing keys",
        "x-enum-from": "okta.list_identity_provider_signing_keys",
        "x-enum-value-path": "$.keys[*].kid",
        "x-enum-label-path": "$.keys[*].kid",
    }


def _idp_user_id_prop():
    return {
        "type": "string",
        "description": "Okta user ID, picked from the users linked to the IdP",
        "x-enum-from": "okta.list_identity_provider_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].profile.email",
    }


def _authenticator_id_prop():
    return {
        "type": "string",
        "description": "Authenticator ID, picked from the list of authenticators",
        "x-enum-from": "okta.list_authenticators",
        "x-enum-value-path": "$.authenticators[*].id",
        "x-enum-label-path": "$.authenticators[*].name",
    }


def _device_id_prop():
    return {
        "type": "string",
        "description": "Device ID, picked from the list of devices",
        "x-enum-from": "okta.list_devices",
        "x-enum-value-path": "$.devices[*].id",
        "x-enum-label-path": "$.devices[*].profile.displayName",
    }


def _device_assurance_id_prop():
    return {
        "type": "string",
        "description": "Device assurance policy ID, picked from the list of device assurances",
        "x-enum-from": "okta.list_device_assurance_policies",
        "x-enum-value-path": "$.device_assurances[*].id",
        "x-enum-label-path": "$.device_assurances[*].name",
    }


def _device_integration_id_prop():
    return {
        "type": "string",
        "description": "Device integration ID, picked from the list of device integrations",
        "x-enum-from": "okta.list_device_integrations",
        "x-enum-value-path": "$.device_integrations[*].id",
        "x-enum-label-path": "$.device_integrations[*].displayName",
    }


def _user_type_id_prop():
    return {
        "type": "string",
        "description": "User type ID, picked from the list of user types",
        "x-enum-from": "okta.list_user_types",
        "x-enum-value-path": "$.user_types[*].id",
        "x-enum-label-path": "$.user_types[*].displayName",
    }


def _ui_schema_id_prop():
    return {
        "type": "string",
        "description": "UI schema ID, picked from the list of UI schemas",
        "x-enum-from": "okta.list_ui_schemas",
        "x-enum-value-path": "$.ui_schemas[*].id",
        "x-enum-label-path": "$.ui_schemas[*].id",
    }


def _profile_mapping_id_prop():
    return {
        "type": "string",
        "description": "Profile mapping ID, picked from the list of profile mappings",
        "x-enum-from": "okta.list_profile_mappings",
        "x-enum-value-path": "$.mappings[*].id",
        "x-enum-label-path": "$.mappings[*].source.name",
    }


def _linked_object_name_prop():
    return {
        "type": "string",
        "description": "Primary relationship name, picked from the linked object definitions",
        "x-enum-from": "okta.list_linked_object_definitions",
        "x-enum-value-path": "$.linked_objects[*].primary.name",
        "x-enum-label-path": "$.linked_objects[*].primary.title",
    }


def _inline_hook_id_prop():
    return {
        "type": "string",
        "description": "Inline hook ID, picked from the list of inline hooks",
        "x-enum-from": "okta.list_inline_hooks",
        "x-enum-value-path": "$.inline_hooks[*].id",
        "x-enum-label-path": "$.inline_hooks[*].name",
    }


def _log_stream_id_prop():
    return {
        "type": "string",
        "description": "Log stream ID, picked from the list of log streams",
        "x-enum-from": "okta.list_log_streams",
        "x-enum-value-path": "$.log_streams[*].id",
        "x-enum-label-path": "$.log_streams[*].name",
    }


def _hook_key_id_prop():
    return {
        "type": "string",
        "description": "Hook key ID, picked from the list of hook keys",
        "x-enum-from": "okta.list_hook_keys",
        "x-enum-value-path": "$.hook_keys[*].id",
        "x-enum-label-path": "$.hook_keys[*].name",
    }


def _custom_role_id_prop():
    return {
        "type": "string",
        "description": "Custom role ID, picked from the list of custom roles",
        "x-enum-from": "okta.list_custom_roles",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].label",
    }


def _resource_set_id_prop():
    return {
        "type": "string",
        "description": "Resource set ID, picked from the list of resource sets",
        "x-enum-from": "okta.list_resource_sets",
        "x-enum-value-path": "$.resource_sets[*].id",
        "x-enum-label-path": "$.resource_sets[*].label",
    }


def _resource_id_prop():
    return {
        "type": "string",
        "description": "Resource ID, picked from the resource set's resources",
        "x-enum-from": "okta.list_resource_set_resources",
        "x-enum-value-path": "$.resources[*].id",
        "x-enum-label-path": "$.resources[*].orn",
    }


def _binding_role_id_prop():
    return {
        "type": "string",
        "description": "Custom role ID of the binding, picked from the resource set's bindings",
        "x-enum-from": "okta.list_resource_set_bindings",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].id",
    }


def _member_id_prop():
    return {
        "type": "string",
        "description": "Member ID, picked from the binding's members",
        "x-enum-from": "okta.list_resource_set_binding_members",
        "x-enum-value-path": "$.members[*].id",
        "x-enum-label-path": "$.members[*].id",
    }


def _feature_id_prop():
    return {
        "type": "string",
        "description": "Feature ID, picked from the list of features",
        "x-enum-from": "okta.list_features",
        "x-enum-value-path": "$.features[*].id",
        "x-enum-label-path": "$.features[*].name",
    }


def _behavior_id_prop():
    return {
        "type": "string",
        "description": "Behavior detection rule ID, picked from the list of behavior rules",
        "x-enum-from": "okta.list_behavior_rules",
        "x-enum-value-path": "$.behaviors[*].id",
        "x-enum-label-path": "$.behaviors[*].name",
    }


def _cwo_connection_id_prop():
    return {
        "type": "string",
        "description": "Cross App Access connection ID, picked from the app's connections",
        "x-enum-from": "okta.list_cross_app_access_connections",
        "x-enum-value-path": "$.connections[*].id",
        "x-enum-label-path": "$.connections[*].id",
    }


def _feature_name_prop():
    return {
        "type": "string",
        "description": "App feature name such as USER_PROVISIONING, picked from the app's features",
        "x-enum-from": "okta.list_application_features",
        "x-enum-value-path": "$.features[*].name",
        "x-enum-label-path": "$.features[*].name",
    }


def _app_grant_id_prop():
    return {
        "type": "string",
        "description": "App scope grant ID, picked from the app's grants",
        "x-enum-from": "okta.list_application_grants",
        "x-enum-value-path": "$.grants[*].id",
        "x-enum-label-path": "$.grants[*].scopeId",
    }


def _allowed_app_id_prop():
    return {
        "type": "string",
        "description": "Allowed app ID, picked from the apps allowed to call this target app",
        "x-enum-from": "okta.list_interclient_allowed_apps",
        "x-enum-value-path": "$.apps[*].id",
        "x-enum-label-path": "$.apps[*].label",
    }


def _app_csr_id_prop():
    return {
        "type": "string",
        "description": "Certificate signing request ID, picked from the app's CSRs",
        "x-enum-from": "okta.list_application_csrs",
        "x-enum-value-path": "$.csrs[*].id",
        "x-enum-label-path": "$.csrs[*].id",
    }


def _app_key_id_prop():
    return {
        "type": "string",
        "description": "Key credential ID (kid), picked from the app's key credentials",
        "x-enum-from": "okta.list_application_keys",
        "x-enum-value-path": "$.keys[*].kid",
        "x-enum-label-path": "$.keys[*].kid",
    }


def _federated_claim_id_prop():
    return {
        "type": "string",
        "description": "Federated claim ID, picked from the app's federated claims",
        "x-enum-from": "okta.list_federated_claims",
        "x-enum-value-path": "$.claims[*].id",
        "x-enum-label-path": "$.claims[*].name",
    }


def _jwk_id_prop():
    return {
        "type": "string",
        "description": "JSON Web Key ID, picked from the app's client JWKs",
        "x-enum-from": "okta.list_application_jwks",
        "x-enum-value-path": "$.keys[*].id",
        "x-enum-label-path": "$.keys[*].kid",
    }


def _client_secret_id_prop():
    return {
        "type": "string",
        "description": "Client secret ID, picked from the app's client secrets",
        "x-enum-from": "okta.list_application_client_secrets",
        "x-enum-value-path": "$.client_secrets[*].id",
        "x-enum-label-path": "$.client_secrets[*].secret_hash",
    }


def _app_token_id_prop():
    return {
        "type": "string",
        "description": "Refresh token ID, picked from the app's tokens",
        "x-enum-from": "okta.list_application_tokens",
        "x-enum-value-path": "$.tokens[*].id",
        "x-enum-label-path": "$.tokens[*].id",
    }


def _group_push_mapping_id_prop():
    return {
        "type": "string",
        "description": "Group push mapping ID, picked from the app's group push mappings",
        "x-enum-from": "okta.list_group_push_mappings",
        "x-enum-value-path": "$.mappings[*].id",
        "x-enum-label-path": "$.mappings[*].targetGroupName",
    }


def _api_service_id_prop():
    return {
        "type": "string",
        "description": "API service integration ID, picked from the API service integrations",
        "x-enum-from": "okta.list_api_service_integrations",
        "x-enum-value-path": "$.api_services[*].id",
        "x-enum-label-path": "$.api_services[*].name",
    }


def _api_service_secret_id_prop():
    return {
        "type": "string",
        "description": "Client secret ID, picked from the API service integration's secrets",
        "x-enum-from": "okta.list_api_service_integration_secrets",
        "x-enum-value-path": "$.client_secrets[*].id",
        "x-enum-label-path": "$.client_secrets[*].secret_hash",
    }


def _brand_id_prop():
    return {
        "type": "string",
        "description": "Brand ID, picked from the list of brands",
        "x-enum-from": "okta.list_brands",
        "x-enum-value-path": "$.brands[*].id",
        "x-enum-label-path": "$.brands[*].name",
    }


def _theme_id_prop():
    return {
        "type": "string",
        "description": "Theme ID, picked from the brand's themes",
        "x-enum-from": "okta.list_brand_themes",
        "x-enum-value-path": "$.themes[*].id",
        "x-enum-label-path": "$.themes[*].id",
    }


def _template_name_prop():
    return {
        "type": "string",
        "description": "Email template name such as UserActivation, picked from the brand's templates",
        "x-enum-from": "okta.list_email_templates",
        "x-enum-value-path": "$.templates[*].name",
        "x-enum-label-path": "$.templates[*].name",
    }


def _customization_id_prop():
    return {
        "type": "string",
        "description": "Email customization ID, picked from the template's customizations",
        "x-enum-from": "okta.list_email_customizations",
        "x-enum-value-path": "$.customizations[*].id",
        "x-enum-label-path": "$.customizations[*].language",
    }


def _domain_id_prop():
    return {
        "type": "string",
        "description": "Custom domain ID, picked from the list of custom domains",
        "x-enum-from": "okta.list_custom_domains",
        "x-enum-value-path": "$.domains[*].id",
        "x-enum-label-path": "$.domains[*].domain",
    }


def _email_domain_id_prop():
    return {
        "type": "string",
        "description": "Email domain ID, picked from the list of email domains",
        "x-enum-from": "okta.list_email_domains",
        "x-enum-value-path": "$.email_domains[*].id",
        "x-enum-label-path": "$.email_domains[*].domain",
    }


def _email_server_id_prop():
    return {
        "type": "string",
        "description": "SMTP server ID, picked from the list of email servers",
        "x-enum-from": "okta.list_email_servers",
        "x-enum-value-path": "$.email_servers[*].id",
        "x-enum-label-path": "$.email_servers[*].alias",
    }


def _sms_template_id_prop():
    return {
        "type": "string",
        "description": "SMS template ID, picked from the list of SMS templates",
        "x-enum-from": "okta.list_sms_templates",
        "x-enum-value-path": "$.templates[*].id",
        "x-enum-label-path": "$.templates[*].name",
    }


def _captcha_id_prop():
    return {
        "type": "string",
        "description": "CAPTCHA instance ID, picked from the list of CAPTCHA instances",
        "x-enum-from": "okta.list_captchas",
        "x-enum-value-path": "$.captchas[*].id",
        "x-enum-label-path": "$.captchas[*].name",
    }


def _principal_rate_limit_id_prop():
    return {
        "type": "string",
        "description": "Principal rate limit ID, picked from the list of principal rate limits",
        "x-enum-from": "okta.list_principal_rate_limits",
        "x-enum-value-path": "$.rate_limits[*].id",
        "x-enum-label-path": "$.rate_limits[*].principalId",
    }


def _branch_id_prop():
    return {
        "type": "string",
        "description": "Policy branch ID, picked from the policy's branches",
        "x-enum-from": "okta.list_policy_branches",
        "x-enum-value-path": "$.branches[*].id",
        "x-enum-label-path": "$.branches[*].name",
    }


def _branch_rule_id_prop():
    return {
        "type": "string",
        "description": "Branch rule ID, picked from the branch's rules",
        "x-enum-from": "okta.list_policy_branch_rules",
        "x-enum-value-path": "$.rules[*].id",
        "x-enum-label-path": "$.rules[*].name",
    }


def _history_branch_id_prop():
    return {
        "type": "string",
        "description": "History entry ID, picked from the policy's branch history",
        "x-enum-from": "okta.list_policy_history",
        "x-enum-value-path": "$.history[*].id",
        "x-enum-label-path": "$.history[*].name",
    }


def _authenticator_group_id_prop():
    return {
        "type": "string",
        "description": "Authenticator group ID, picked from the list of authenticator groups",
        "x-enum-from": "okta.list_authenticator_groups",
        "x-enum-value-path": "$.authenticator_groups[*].id",
        "x-enum-label-path": "$.authenticator_groups[*].name",
    }


def _governance_grant_id_prop():
    return {
        "type": "string",
        "description": "Governance grant ID, picked from the role assignment's governance sources",
        "x-enum-from": "okta.get_user_role_governance",
        "x-enum-value-path": "$.governance.grants[*].grantId",
        "x-enum-label-path": "$.governance.grants[*].type",
    }


def _client_role_assignment_id_prop():
    return {
        "type": "string",
        "description": "Role assignment ID, picked from the client app's roles",
        "x-enum-from": "okta.list_client_roles",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].label",
    }


def _enrollment_id_prop():
    return {
        "type": "string",
        "description": "Authenticator enrollment ID, picked from the user's enrollments",
        "x-enum-from": "okta.list_user_authenticator_enrollments",
        "x-enum-value-path": "$.enrollments[*].id",
        "x-enum-label-path": "$.enrollments[*].type",
    }


def _yubikey_token_id_prop():
    return {
        "type": "string",
        "description": "YubiKey OTP token ID, picked from the list of YubiKey tokens",
        "x-enum-from": "okta.list_yubikey_tokens",
        "x-enum-value-path": "$.tokens[*].id",
        "x-enum-label-path": "$.tokens[*].profile.serial",
    }


def _webauthn_enrollment_id_prop():
    return {
        "type": "string",
        "description": "WebAuthn preregistration enrollment ID, picked from the user's preregistrations",
        "x-enum-from": "okta.list_webauthn_preregistrations",
        "x-enum-value-path": "$.enrollments[*].id",
        "x-enum-label-path": "$.enrollments[*].id",
    }


def _os_account_id_prop():
    return {
        "type": "string",
        "description": "OS account ID, picked from the device's OS accounts",
        "x-enum-from": "okta.list_device_os_accounts",
        "x-enum-value-path": "$.os_accounts[*].id",
        "x-enum-label-path": "$.os_accounts[*].username",
    }


def _posture_check_id_prop():
    return {
        "type": "string",
        "description": "Device posture check ID, picked from the list of posture checks",
        "x-enum-from": "okta.list_device_posture_checks",
        "x-enum-value-path": "$.posture_checks[*].id",
        "x-enum-label-path": "$.posture_checks[*].name",
    }


def _push_provider_id_prop():
    return {
        "type": "string",
        "description": "Push provider ID, picked from the list of push providers",
        "x-enum-from": "okta.list_push_providers",
        "x-enum-value-path": "$.push_providers[*].id",
        "x-enum-label-path": "$.push_providers[*].name",
    }


def _telephony_provider_id_prop():
    return {
        "type": "string",
        "description": "Custom telephony provider ID, picked from the list of telephony providers",
        "x-enum-from": "okta.list_telephony_providers",
        "x-enum-value-path": "$.telephony_providers[*].id",
        "x-enum-label-path": "$.telephony_providers[*].providerName",
    }


def _certificate_authority_id_prop():
    return {
        "type": "string",
        "description": "Certificate authority ID, picked from the list of certificate authorities",
        "x-enum-from": "okta.list_certificate_authorities",
        "x-enum-value-path": "$.certificate_authorities[*].authorityInstanceId",
        "x-enum-label-path": "$.certificate_authorities[*].subjectDN",
    }


def _realm_id_prop():
    return {
        "type": "string",
        "description": "Realm ID, picked from the list of realms",
        "x-enum-from": "okta.list_realms",
        "x-enum-value-path": "$.realms[*].id",
        "x-enum-label-path": "$.realms[*].profile.name",
    }


def _realm_assignment_id_prop():
    return {
        "type": "string",
        "description": "Realm assignment ID, picked from the list of realm assignments",
        "x-enum-from": "okta.list_realm_assignments",
        "x-enum-value-path": "$.assignments[*].id",
        "x-enum-label-path": "$.assignments[*].name",
    }


def _identity_source_session_id_prop():
    return {
        "type": "string",
        "description": "Import session ID, picked from the identity source's sessions",
        "x-enum-from": "okta.list_identity_source_sessions",
        "x-enum-value-path": "$.sessions[*].id",
        "x-enum-label-path": "$.sessions[*].status",
    }


def _agent_pool_id_prop():
    return {
        "type": "string",
        "description": "Agent pool ID, picked from the list of agent pools",
        "x-enum-from": "okta.list_agent_pools",
        "x-enum-value-path": "$.agent_pools[*].id",
        "x-enum-label-path": "$.agent_pools[*].name",
    }


def _agent_update_id_prop():
    return {
        "type": "string",
        "description": "Agent pool update ID, picked from the pool's updates",
        "x-enum-from": "okta.list_agent_pool_updates",
        "x-enum-value-path": "$.updates[*].id",
        "x-enum-label-path": "$.updates[*].name",
    }


def _security_events_provider_id_prop():
    return {
        "type": "string",
        "description": "Security events provider ID, picked from the list of providers",
        "x-enum-from": "okta.list_security_events_providers",
        "x-enum-value-path": "$.providers[*].id",
        "x-enum-label-path": "$.providers[*].name",
    }


def _send_email_prop(description: str):
    return {"type": "boolean", "default": False, "description": description}


def _role_props():
    return {
        "type": {
            "type": "string",
            "enum": [
                "ACCESS_CERTIFICATIONS_ADMIN",
                "ACCESS_REQUESTS_ADMIN",
                "API_ACCESS_MANAGEMENT_ADMIN",
                "APP_ADMIN",
                "CUSTOM",
                "GROUP_MEMBERSHIP_ADMIN",
                "HELP_DESK_ADMIN",
                "ORG_ADMIN",
                "READ_ONLY_ADMIN",
                "REPORT_ADMIN",
                "SUPER_ADMIN",
                "USER_ADMIN",
                "WORKFLOWS_ADMIN",
            ],
            "description": "Standard admin role to assign, or CUSTOM to bind a custom role",
        },
        "role": {
            "type": "string",
            "description": "Custom role ID or label from Security > Administrators. Needed for CUSTOM",
        },
        "resource_set": {
            "type": "string",
            "description": "Resource set ID from Security > Administrators. Needed for CUSTOM",
        },
        "disableNotifications": {
            "type": "boolean",
            "default": False,
            "description": "Skip the admin assignment notification email",
        },
    }


_SEARCH_PROP = {
    "type": "string",
    "description": "Okta search expression, as documented for this endpoint",
}

_FILTER_PROP = {
    "type": "string",
    "description": "Okta filter expression, as documented for this endpoint",
}

_EVENT_HOOK_PROPS = {
    "name": {"type": "string", "description": "Name of the event hook"},
    "event_types": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Okta event types to send, such as user.lifecycle.create",
    },
    "uri": {
        "type": "string",
        "description": "HTTPS endpoint that receives the events",
    },
    "auth_header_key": {
        "type": "string",
        "description": "Header name Okta sends the shared secret in, such as Authorization",
    },
    "auth_header_value": {
        "type": "string",
        "description": "Shared secret for the auth header. Needed with auth_header_key",
    },
    "headers": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Extra headers to send, as objects with key and value",
    },
}


_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 200,
    "default": 50,
    "description": "Maximum number of items per page (Okta caps vary by endpoint, max 200)",
}

_AFTER_PROP = {
    "type": "string",
    "description": "Pagination cursor from a prior response's next_after (extracted from Okta's Link header)",
}

_READ_CAPS = [
    "okta.list_users",
    "okta.get_user",
    "okta.list_groups",
    "okta.list_group_members",
    "okta.list_applications",
    "okta.list_user_applications",
    "okta.get_application",
    "okta.list_application_users",
    "okta.list_application_groups",
    "okta.list_user_groups",
    "okta.get_group",
    "okta.list_user_roles",
    "okta.list_user_factors",
    "okta.list_logs",
    "okta.list_authorization_servers",
    "okta.get_me",
    "okta.list_user_blocks",
    "okta.list_user_devices",
    "okta.list_user_grants",
    "okta.get_user_grant",
    "okta.list_user_clients",
    "okta.list_user_client_grants",
    "okta.list_user_client_tokens",
    "okta.list_user_linked_objects",
    "okta.get_user_role",
    "okta.get_user_factor",
    "okta.list_supported_factors",
    "okta.list_group_applications",
    "okta.list_group_owners",
    "okta.list_group_roles",
    "okta.list_group_rules",
    "okta.get_group_rule",
    "okta.get_application_user",
    "okta.get_application_group",
    "okta.list_application_grants",
    "okta.list_application_tokens",
    "okta.get_session",
]

_WRITE_CAPS = [
    "okta.create_user",
    "okta.activate_user",
    "okta.deactivate_user",
    "okta.suspend_user",
    "okta.unsuspend_user",
    "okta.add_user_to_group",
    "okta.remove_user_from_group",
    "okta.update_user",
    "okta.reactivate_user",
    "okta.unlock_user",
    "okta.expire_user_password",
    "okta.reset_user_password",
    "okta.send_forgot_password_email",
    "okta.reset_user_factors",
    "okta.delete_user_factor",
    "okta.revoke_user_sessions",
    "okta.revoke_user_grant",
    "okta.revoke_user_grants",
    "okta.revoke_user_client_grants",
    "okta.revoke_user_client_tokens",
    "okta.revoke_user_client_token",
    "okta.set_user_linked_object",
    "okta.delete_user_linked_object",
    "okta.create_group",
    "okta.update_group",
    "okta.assign_group_owner",
    "okta.remove_group_owner",
    "okta.create_group_rule",
    "okta.update_group_rule",
    "okta.delete_group_rule",
    "okta.activate_group_rule",
    "okta.deactivate_group_rule",
    "okta.assign_user_to_application",
    "okta.update_application_user",
    "okta.unassign_user_from_application",
    "okta.assign_group_to_application",
    "okta.unassign_group_from_application",
    "okta.refresh_session",
    "okta.revoke_session",
]

_ADMIN_CAPS = [
    "okta.delete_user",
    "okta.delete_group",
    "okta.create_application",
    "okta.update_application",
    "okta.delete_application",
    "okta.activate_application",
    "okta.deactivate_application",
    "okta.revoke_application_tokens",
]

_SECURITY_READ_CAPS = [
    "okta.list_trusted_origins",
    "okta.get_trusted_origin",
    "okta.list_network_zones",
    "okta.get_network_zone",
    "okta.list_event_hooks",
    "okta.get_event_hook",
    "okta.list_api_tokens",
    "okta.get_api_token",
]

_SECURITY_WRITE_CAPS = [
    "okta.assign_user_role",
    "okta.unassign_user_role",
    "okta.assign_group_role",
    "okta.unassign_group_role",
    "okta.create_trusted_origin",
    "okta.update_trusted_origin",
    "okta.delete_trusted_origin",
    "okta.activate_trusted_origin",
    "okta.deactivate_trusted_origin",
    "okta.create_network_zone",
    "okta.update_network_zone",
    "okta.delete_network_zone",
    "okta.activate_network_zone",
    "okta.deactivate_network_zone",
    "okta.create_event_hook",
    "okta.update_event_hook",
    "okta.delete_event_hook",
    "okta.activate_event_hook",
    "okta.deactivate_event_hook",
    "okta.verify_event_hook",
    "okta.revoke_api_token",
]

_POLICY_READ_CAPS = [
    "okta.list_policies",
    "okta.get_policy",
    "okta.simulate_policy",
    "okta.list_policy_mappings",
    "okta.get_policy_mapping",
    "okta.list_policy_rules",
    "okta.get_policy_rule",
]

_POLICY_WRITE_CAPS = [
    "okta.create_policy",
    "okta.update_policy",
    "okta.delete_policy",
    "okta.activate_policy",
    "okta.deactivate_policy",
    "okta.clone_policy",
    "okta.map_resource_to_policy",
    "okta.delete_policy_mapping",
    "okta.create_policy_rule",
    "okta.update_policy_rule",
    "okta.delete_policy_rule",
    "okta.activate_policy_rule",
    "okta.deactivate_policy_rule",
]

_AUTHZ_READ_CAPS = [
    "okta.get_authorization_server",
    "okta.list_associated_authorization_servers",
    "okta.list_authorization_server_claims",
    "okta.get_authorization_server_claim",
    "okta.list_authorization_server_clients",
    "okta.list_authorization_server_client_tokens",
    "okta.get_authorization_server_client_token",
    "okta.list_authorization_server_keys",
    "okta.get_authorization_server_key",
    "okta.list_authorization_server_policies",
    "okta.get_authorization_server_policy",
    "okta.list_authorization_server_policy_rules",
    "okta.get_authorization_server_policy_rule",
    "okta.list_authorization_server_scopes",
    "okta.get_authorization_server_scope",
    "okta.list_resource_server_keys",
    "okta.get_resource_server_key",
]

_AUTHZ_WRITE_CAPS = [
    "okta.create_authorization_server",
    "okta.update_authorization_server",
    "okta.delete_authorization_server",
    "okta.activate_authorization_server",
    "okta.deactivate_authorization_server",
    "okta.associate_authorization_servers",
    "okta.delete_associated_authorization_server",
    "okta.create_authorization_server_claim",
    "okta.update_authorization_server_claim",
    "okta.delete_authorization_server_claim",
    "okta.revoke_authorization_server_client_tokens",
    "okta.revoke_authorization_server_client_token",
    "okta.rotate_authorization_server_keys",
    "okta.create_authorization_server_policy",
    "okta.update_authorization_server_policy",
    "okta.delete_authorization_server_policy",
    "okta.activate_authorization_server_policy",
    "okta.deactivate_authorization_server_policy",
    "okta.create_authorization_server_policy_rule",
    "okta.update_authorization_server_policy_rule",
    "okta.delete_authorization_server_policy_rule",
    "okta.activate_authorization_server_policy_rule",
    "okta.deactivate_authorization_server_policy_rule",
    "okta.create_authorization_server_scope",
    "okta.update_authorization_server_scope",
    "okta.delete_authorization_server_scope",
    "okta.add_resource_server_key",
    "okta.delete_resource_server_key",
    "okta.activate_resource_server_key",
    "okta.deactivate_resource_server_key",
]

_IDP_READ_CAPS = [
    "okta.list_identity_providers",
    "okta.get_identity_provider",
    "okta.list_identity_provider_keys",
    "okta.get_identity_provider_key",
    "okta.list_identity_provider_csrs",
    "okta.get_identity_provider_csr",
    "okta.list_identity_provider_signing_keys",
    "okta.list_active_identity_provider_signing_keys",
    "okta.get_identity_provider_signing_key",
    "okta.list_identity_provider_users",
    "okta.get_identity_provider_user",
    "okta.list_user_identity_providers",
]

_IDP_WRITE_CAPS = [
    "okta.create_identity_provider",
    "okta.update_identity_provider",
    "okta.delete_identity_provider",
    "okta.activate_identity_provider",
    "okta.deactivate_identity_provider",
    "okta.create_identity_provider_key",
    "okta.replace_identity_provider_key",
    "okta.delete_identity_provider_key",
    "okta.generate_identity_provider_csr",
    "okta.revoke_identity_provider_csr",
    "okta.publish_identity_provider_csr",
    "okta.generate_identity_provider_signing_key",
    "okta.clone_identity_provider_signing_key",
    "okta.link_identity_provider_user",
    "okta.unlink_identity_provider_user",
]

_AUTHENTICATOR_READ_CAPS = [
    "okta.list_authenticators",
    "okta.get_authenticator",
    "okta.list_authenticator_methods",
    "okta.get_authenticator_method",
    "okta.verify_webauthn_rp_id_domain",
    "okta.list_webauthn_aaguids",
    "okta.get_webauthn_aaguid",
]

_AUTHENTICATOR_WRITE_CAPS = [
    "okta.create_authenticator",
    "okta.update_authenticator",
    "okta.activate_authenticator",
    "okta.deactivate_authenticator",
    "okta.update_authenticator_method",
    "okta.activate_authenticator_method",
    "okta.deactivate_authenticator_method",
    "okta.create_webauthn_aaguid",
    "okta.replace_webauthn_aaguid",
    "okta.update_webauthn_aaguid",
    "okta.delete_webauthn_aaguid",
]

_DEVICE_READ_CAPS = [
    "okta.list_devices",
    "okta.get_device",
    "okta.list_device_users",
    "okta.list_device_assurance_policies",
    "okta.get_device_assurance_policy",
    "okta.list_device_integrations",
    "okta.get_device_integration",
]

_DEVICE_WRITE_CAPS = [
    "okta.delete_device",
    "okta.activate_device",
    "okta.deactivate_device",
    "okta.suspend_device",
    "okta.unsuspend_device",
    "okta.create_device_assurance_policy",
    "okta.update_device_assurance_policy",
    "okta.delete_device_assurance_policy",
    "okta.activate_device_integration",
    "okta.deactivate_device_integration",
]

_SCHEMA_READ_CAPS = [
    "okta.list_user_types",
    "okta.get_user_type",
    "okta.get_user_schema",
    "okta.get_group_schema",
    "okta.get_application_user_schema",
    "okta.list_log_stream_schemas",
    "okta.get_log_stream_schema",
    "okta.list_ui_schemas",
    "okta.get_ui_schema",
    "okta.list_profile_mappings",
    "okta.get_profile_mapping",
    "okta.list_linked_object_definitions",
    "okta.get_linked_object_definition",
]

_SCHEMA_WRITE_CAPS = [
    "okta.create_user_type",
    "okta.update_user_type",
    "okta.replace_user_type",
    "okta.delete_user_type",
    "okta.update_user_schema",
    "okta.update_group_schema",
    "okta.update_application_user_schema",
    "okta.create_ui_schema",
    "okta.replace_ui_schema",
    "okta.delete_ui_schema",
    "okta.update_profile_mapping",
    "okta.create_linked_object_definition",
    "okta.delete_linked_object_definition",
]

_HOOKS_READ_CAPS = [
    "okta.list_inline_hooks",
    "okta.get_inline_hook",
    "okta.list_log_streams",
    "okta.get_log_stream",
    "okta.list_hook_keys",
    "okta.get_hook_key",
    "okta.get_hook_public_key",
]

_HOOKS_WRITE_CAPS = [
    "okta.create_inline_hook",
    "okta.update_inline_hook",
    "okta.replace_inline_hook",
    "okta.delete_inline_hook",
    "okta.activate_inline_hook",
    "okta.deactivate_inline_hook",
    "okta.execute_inline_hook",
    "okta.create_log_stream",
    "okta.replace_log_stream",
    "okta.delete_log_stream",
    "okta.activate_log_stream",
    "okta.deactivate_log_stream",
    "okta.create_hook_key",
    "okta.replace_hook_key",
    "okta.delete_hook_key",
]

_ROLES_READ_CAPS = [
    "okta.list_custom_roles",
    "okta.get_custom_role",
    "okta.list_custom_role_permissions",
    "okta.get_custom_role_permission",
    "okta.list_resource_sets",
    "okta.get_resource_set",
    "okta.list_resource_set_resources",
    "okta.get_resource_set_resource",
    "okta.list_resource_set_bindings",
    "okta.get_resource_set_binding",
    "okta.list_resource_set_binding_members",
    "okta.get_resource_set_binding_member",
]

_ROLES_WRITE_CAPS = [
    "okta.create_custom_role",
    "okta.replace_custom_role",
    "okta.delete_custom_role",
    "okta.create_custom_role_permission",
    "okta.replace_custom_role_permission",
    "okta.delete_custom_role_permission",
    "okta.create_resource_set",
    "okta.replace_resource_set",
    "okta.delete_resource_set",
    "okta.add_resource_set_resource",
    "okta.add_resource_set_resources",
    "okta.replace_resource_set_resource",
    "okta.delete_resource_set_resource",
    "okta.create_resource_set_binding",
    "okta.delete_resource_set_binding",
    "okta.add_resource_set_binding_members",
    "okta.delete_resource_set_binding_member",
]

_ORGSEC_READ_CAPS = [
    "okta.list_features",
    "okta.get_feature",
    "okta.list_feature_dependencies",
    "okta.list_feature_dependents",
    "okta.list_behavior_rules",
    "okta.get_behavior_rule",
    "okta.get_threat_insight_configuration",
]

_ORGSEC_WRITE_CAPS = [
    "okta.update_feature_lifecycle",
    "okta.create_behavior_rule",
    "okta.update_behavior_rule",
    "okta.delete_behavior_rule",
    "okta.activate_behavior_rule",
    "okta.deactivate_behavior_rule",
    "okta.update_threat_insight_configuration",
]

_APPS2_READ_CAPS = [
    "okta.search_applications",
    "okta.list_application_types",
    "okta.get_provisioning_connection",
    "okta.get_provisioning_connection_jwks",
    "okta.list_cross_app_access_connections",
    "okta.get_cross_app_access_connection",
    "okta.list_application_features",
    "okta.get_application_feature",
    "okta.get_application_grant",
    "okta.list_interclient_allowed_apps",
    "okta.list_interclient_target_apps",
    "okta.list_application_csrs",
    "okta.get_application_csr",
    "okta.list_application_keys",
    "okta.get_application_key",
    "okta.list_federated_claims",
    "okta.get_federated_claim",
    "okta.list_application_jwks",
    "okta.get_application_jwk",
    "okta.list_application_client_secrets",
    "okta.get_application_client_secret",
    "okta.get_application_token",
    "okta.get_xaa_resource_server",
    "okta.list_group_push_mappings",
    "okta.get_group_push_mapping",
    "okta.get_first_party_app_settings",
    "okta.list_api_service_integrations",
    "okta.get_api_service_integration",
    "okta.list_api_service_integration_secrets",
]

_APPS2_WRITE_CAPS = [
    "okta.replace_api_token",
    "okta.update_provisioning_connection",
    "okta.activate_provisioning_connection",
    "okta.deactivate_provisioning_connection",
    "okta.create_cross_app_access_connection",
    "okta.update_cross_app_access_connection",
    "okta.delete_cross_app_access_connection",
    "okta.update_application_feature",
    "okta.grant_application_scope",
    "okta.revoke_application_grant",
    "okta.patch_application_group",
    "okta.allow_interclient_app",
    "okta.delete_interclient_allowed_app",
    "okta.assign_application_policy",
    "okta.generate_application_csr",
    "okta.revoke_application_csr",
    "okta.publish_application_csr",
    "okta.generate_application_key",
    "okta.clone_application_key",
    "okta.create_federated_claim",
    "okta.replace_federated_claim",
    "okta.delete_federated_claim",
    "okta.add_application_jwk",
    "okta.delete_application_jwk",
    "okta.activate_application_jwk",
    "okta.deactivate_application_jwk",
    "okta.create_application_client_secret",
    "okta.delete_application_client_secret",
    "okta.activate_application_client_secret",
    "okta.deactivate_application_client_secret",
    "okta.revoke_application_token",
    "okta.create_group_push_mapping",
    "okta.update_group_push_mapping",
    "okta.delete_group_push_mapping",
    "okta.replace_first_party_app_settings",
    "okta.create_api_service_integration",
    "okta.delete_api_service_integration",
    "okta.create_api_service_integration_secret",
    "okta.delete_api_service_integration_secret",
    "okta.activate_api_service_integration_secret",
    "okta.deactivate_api_service_integration_secret",
]

_BRANDING_READ_CAPS = [
    "okta.list_brands",
    "okta.get_brand",
    "okta.list_brand_domains",
    "okta.list_brand_themes",
    "okta.get_brand_theme",
    "okta.list_brand_well_known_uris",
    "okta.get_brand_well_known_uri",
    "okta.get_brand_well_known_uri_customized",
    "okta.get_well_known_apple_app_site_association",
    "okta.get_well_known_assetlinks",
    "okta.get_well_known_webauthn",
    "okta.get_error_page",
    "okta.get_customized_error_page",
    "okta.get_default_error_page",
    "okta.get_preview_error_page",
    "okta.get_sign_in_page",
    "okta.get_customized_sign_in_page",
    "okta.get_default_sign_in_page",
    "okta.get_preview_sign_in_page",
    "okta.list_sign_in_widget_versions",
    "okta.get_sign_out_page_settings",
    "okta.list_email_templates",
    "okta.get_email_template",
    "okta.list_email_customizations",
    "okta.get_email_customization",
    "okta.preview_email_customization",
    "okta.get_email_default_content",
    "okta.preview_email_default_content",
    "okta.get_email_template_settings",
    "okta.list_custom_domains",
    "okta.get_custom_domain",
    "okta.list_email_domains",
    "okta.get_email_domain",
    "okta.list_email_servers",
    "okta.get_email_server",
    "okta.list_sms_templates",
    "okta.get_sms_template",
]

_BRANDING_WRITE_CAPS = [
    "okta.create_brand",
    "okta.update_brand",
    "okta.delete_brand",
    "okta.update_brand_theme",
    "okta.replace_brand_well_known_uri_customized",
    "okta.replace_customized_error_page",
    "okta.delete_customized_error_page",
    "okta.replace_preview_error_page",
    "okta.delete_preview_error_page",
    "okta.replace_customized_sign_in_page",
    "okta.delete_customized_sign_in_page",
    "okta.replace_preview_sign_in_page",
    "okta.delete_preview_sign_in_page",
    "okta.replace_sign_out_page_settings",
    "okta.create_email_customization",
    "okta.delete_email_customizations",
    "okta.replace_email_customization",
    "okta.delete_email_customization",
    "okta.replace_email_template_settings",
    "okta.send_test_email",
    "okta.create_custom_domain",
    "okta.replace_custom_domain",
    "okta.delete_custom_domain",
    "okta.upsert_custom_domain_certificate",
    "okta.verify_custom_domain",
    "okta.create_email_domain",
    "okta.replace_email_domain",
    "okta.delete_email_domain",
    "okta.verify_email_domain",
    "okta.create_email_server",
    "okta.update_email_server",
    "okta.delete_email_server",
    "okta.test_email_server",
    "okta.remove_email_bounces",
    "okta.create_sms_template",
    "okta.update_sms_template",
    "okta.replace_sms_template",
    "okta.delete_sms_template",
]

_ORG_READ_CAPS = [
    "okta.get_org_settings",
    "okta.get_org_metadata",
    "okta.list_org_contact_types",
    "okta.get_org_contact",
    "okta.get_org_preferences",
    "okta.get_okta_communication_settings",
    "okta.get_okta_support_settings",
    "okta.list_okta_support_cases",
    "okta.get_aerial_consent",
    "okta.get_third_party_admin_setting",
    "okta.get_auto_assign_admin_app_setting",
    "okta.get_client_privileges_setting",
    "okta.get_authenticator_settings",
    "okta.get_user_lockout_settings",
    "okta.get_bot_protection_configuration",
    "okta.get_breached_credential_protection",
    "okta.list_captchas",
    "okta.get_captcha",
    "okta.get_org_captcha_settings",
    "okta.get_rate_limit_admin_notifications",
    "okta.get_per_client_rate_limit_settings",
    "okta.get_rate_limit_warning_threshold",
    "okta.list_principal_rate_limits",
    "okta.get_principal_rate_limit",
]

_ORG_WRITE_CAPS = [
    "okta.update_org_settings",
    "okta.replace_org_settings",
    "okta.replace_org_contact",
    "okta.hide_end_user_footer",
    "okta.show_end_user_footer",
    "okta.opt_in_okta_communication",
    "okta.opt_out_okta_communication",
    "okta.update_okta_support_case",
    "okta.grant_aerial_consent",
    "okta.revoke_aerial_consent",
    "okta.update_third_party_admin_setting",
    "okta.update_auto_assign_admin_app_setting",
    "okta.replace_client_privileges_setting",
    "okta.replace_authenticator_settings",
    "okta.replace_user_lockout_settings",
    "okta.update_bot_protection_configuration",
    "okta.replace_breached_credential_protection",
    "okta.create_captcha",
    "okta.update_captcha",
    "okta.replace_captcha",
    "okta.delete_captcha",
    "okta.replace_org_captcha_settings",
    "okta.delete_org_captcha_settings",
    "okta.replace_rate_limit_admin_notifications",
    "okta.replace_per_client_rate_limit_settings",
    "okta.replace_rate_limit_warning_threshold",
    "okta.create_principal_rate_limit",
    "okta.replace_principal_rate_limit",
]

_POLICY2_READ_CAPS = [
    "okta.list_policy_branches",
    "okta.get_policy_branch",
    "okta.preview_policy_branch_promotion",
    "okta.list_policy_branch_rules",
    "okta.get_policy_branch_rule",
    "okta.list_policy_history",
    "okta.get_policy_history_entry",
    "okta.list_policy_history_rules",
    "okta.list_authenticator_groups",
    "okta.get_authenticator_group",
]

_POLICY2_WRITE_CAPS = [
    "okta.create_policy_branch",
    "okta.replace_policy_branch",
    "okta.delete_policy_branch",
    "okta.promote_policy_branch",
    "okta.stage_policy_branch",
    "okta.create_policy_branch_rule",
    "okta.update_policy_branch_rule",
    "okta.delete_policy_branch_rule",
    "okta.activate_policy_branch_rule",
    "okta.deactivate_policy_branch_rule",
    "okta.rollback_policy",
    "okta.create_authenticator_group",
    "okta.replace_authenticator_group",
    "okta.delete_authenticator_group",
]

_ROLES2_READ_CAPS = [
    "okta.list_users_with_roles",
    "okta.get_user_role_governance",
    "okta.get_user_role_governance_grant",
    "okta.list_user_role_governance_grant_resources",
    "okta.get_group_role",
    "okta.list_client_roles",
    "okta.get_client_role",
    "okta.list_user_role_app_targets",
    "okta.list_user_role_group_targets",
    "okta.list_group_role_app_targets",
    "okta.list_group_role_group_targets",
    "okta.list_client_role_app_targets",
    "okta.list_client_role_group_targets",
    "okta.list_user_role_targets",
    "okta.list_role_subscriptions",
    "okta.get_role_subscription",
    "okta.list_user_subscriptions",
    "okta.get_user_subscription",
]

_ROLES2_WRITE_CAPS = [
    "okta.assign_client_role",
    "okta.unassign_client_role",
    "okta.assign_all_apps_to_user_role",
    "okta.assign_user_role_app_target",
    "okta.unassign_user_role_app_target",
    "okta.assign_user_role_app_instance_target",
    "okta.unassign_user_role_app_instance_target",
    "okta.assign_user_role_group_target",
    "okta.unassign_user_role_group_target",
    "okta.assign_group_role_app_target",
    "okta.unassign_group_role_app_target",
    "okta.assign_group_role_app_instance_target",
    "okta.unassign_group_role_app_instance_target",
    "okta.assign_group_role_group_target",
    "okta.unassign_group_role_group_target",
    "okta.assign_client_role_app_target",
    "okta.unassign_client_role_app_target",
    "okta.assign_client_role_app_instance_target",
    "okta.unassign_client_role_app_instance_target",
    "okta.assign_client_role_group_target",
    "okta.unassign_client_role_group_target",
    "okta.subscribe_role_notification",
    "okta.unsubscribe_role_notification",
    "okta.subscribe_user_notification",
    "okta.unsubscribe_user_notification",
]

_USERS2_READ_CAPS = [
    "okta.list_user_group_rules",
    "okta.list_user_authenticator_enrollments",
    "okta.get_user_authenticator_enrollment",
    "okta.get_user_classification",
    "okta.get_user_risk",
    "okta.get_user_client_token",
    "okta.list_user_security_questions",
    "okta.get_user_factor_transaction",
    "okta.list_yubikey_tokens",
    "okta.get_yubikey_token",
    "okta.list_webauthn_preregistrations",
]

_USERS2_WRITE_CAPS = [
    "okta.replace_user",
    "okta.clear_user_chrome_data",
    "okta.enroll_user_phone_authenticator",
    "okta.delete_user_authenticator_enrollment",
    "okta.replace_user_classification",
    "okta.upsert_user_risk",
    "okta.enroll_user_factor",
    "okta.activate_user_factor",
    "okta.resend_user_factor_enrollment",
    "okta.verify_user_factor",
    "okta.delete_webauthn_preregistration",
    "okta.mark_webauthn_preregistration_error",
    "okta.initiate_webauthn_fulfillment",
    "okta.enroll_webauthn_preregistration",
    "okta.activate_webauthn_preregistration",
    "okta.send_webauthn_preregistration_pin",
]

_DEVICES2_READ_CAPS = [
    "okta.list_device_authenticator_enrollments",
    "okta.get_device_capabilities",
    "okta.list_device_sessions",
    "okta.list_device_os_accounts",
    "okta.get_device_os_account",
    "okta.get_device_os_account_capabilities",
    "okta.list_device_posture_checks",
    "okta.list_default_device_posture_checks",
    "okta.get_device_posture_check",
    "okta.list_proximity_provider_types",
    "okta.get_proximity_provider",
    "okta.list_push_providers",
    "okta.get_push_provider",
    "okta.list_telephony_providers",
    "okta.get_telephony_provider",
    "okta.list_certificate_authorities",
    "okta.get_certificate_authority",
    "okta.list_certificate_authority_certificates",
    "okta.get_certificate_authority_certificate",
    "okta.list_registration_authorities",
    "okta.get_registration_authority",
    "okta.list_scope_certificate_authorities",
    "okta.get_app_authenticator_configuration",
]

_DEVICES2_WRITE_CAPS = [
    "okta.create_device_posture_check",
    "okta.replace_device_posture_check",
    "okta.delete_device_posture_check",
    "okta.create_push_provider",
    "okta.replace_push_provider",
    "okta.delete_push_provider",
    "okta.create_telephony_provider",
    "okta.update_telephony_provider",
    "okta.delete_telephony_provider",
    "okta.activate_telephony_provider",
    "okta.deactivate_telephony_provider",
    "okta.set_primary_telephony_provider",
    "okta.test_telephony_provider",
    "okta.renew_certificate_authority",
    "okta.replace_certificate_authority_mappings",
]

_REALMS_READ_CAPS = [
    "okta.list_realms",
    "okta.get_realm",
    "okta.list_realm_assignments",
    "okta.list_realm_assignment_operations",
    "okta.get_realm_assignment",
]

_REALMS_WRITE_CAPS = [
    "okta.create_realm",
    "okta.replace_realm",
    "okta.delete_realm",
    "okta.create_realm_assignment",
    "okta.execute_realm_assignment",
    "okta.replace_realm_assignment",
    "okta.delete_realm_assignment",
    "okta.activate_realm_assignment",
    "okta.deactivate_realm_assignment",
]

_SOURCES_READ_CAPS = [
    "okta.get_identity_source_group",
    "okta.list_identity_source_group_members",
    "okta.list_identity_source_sessions",
    "okta.get_identity_source_session",
    "okta.get_identity_source_user",
    "okta.query_directory_group",
    "okta.get_directory_group_query_result",
    "okta.list_agent_pools",
    "okta.list_agent_pool_updates",
    "okta.get_agent_pool_update_settings",
    "okta.get_agent_pool_update",
]

_SOURCES_WRITE_CAPS = [
    "okta.create_identity_source_group",
    "okta.update_identity_source_group",
    "okta.delete_identity_source_group",
    "okta.add_identity_source_group_member",
    "okta.remove_identity_source_group_member",
    "okta.create_identity_source_session",
    "okta.delete_identity_source_session",
    "okta.upload_identity_source_upsert",
    "okta.upload_identity_source_delete",
    "okta.upload_identity_source_groups_upsert",
    "okta.upload_identity_source_groups_delete",
    "okta.upload_identity_source_group_memberships_upsert",
    "okta.upload_identity_source_group_memberships_delete",
    "okta.upload_identity_source_devices_upsert",
    "okta.upload_identity_source_devices_delete",
    "okta.start_identity_source_import",
    "okta.create_identity_source_user",
    "okta.replace_identity_source_user",
    "okta.update_identity_source_user",
    "okta.delete_identity_source_user",
    "okta.update_directory_group_membership",
    "okta.invoke_directory_remote_script",
    "okta.create_agent_pool_update",
    "okta.update_agent_pool_update_settings",
    "okta.update_agent_pool_update",
    "okta.delete_agent_pool_update",
    "okta.activate_agent_pool_update",
    "okta.deactivate_agent_pool_update",
    "okta.pause_agent_pool_update",
    "okta.resume_agent_pool_update",
    "okta.retry_agent_pool_update",
    "okta.stop_agent_pool_update",
]

_SSF_READ_CAPS = [
    "okta.list_security_events_providers",
    "okta.get_security_events_provider",
    "okta.get_ssf_configuration",
    "okta.get_ssf_streams",
    "okta.get_ssf_stream_status",
]

_SSF_WRITE_CAPS = [
    "okta.create_security_events_provider",
    "okta.replace_security_events_provider",
    "okta.delete_security_events_provider",
    "okta.activate_security_events_provider",
    "okta.deactivate_security_events_provider",
    "okta.create_ssf_stream",
    "okta.replace_ssf_stream",
    "okta.update_ssf_stream",
    "okta.delete_ssf_stream",
    "okta.verify_ssf_stream",
]

_SCOPE_OPTIONS = [
    {
        "scope": "default",
        "label": "Read users, groups, group memberships, and applications",
        "capabilities": _READ_CAPS,
        "default": True,
    },
    {
        "scope": "default",
        "label": "Create users, deactivate users, and modify group memberships (high blast radius)",
        "capabilities": _WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Delete users and groups, and create, change, or delete applications (irreversible)",
        "capabilities": _ADMIN_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read network zones, trusted origins, event hooks, and API token metadata",
        "capabilities": _SECURITY_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage admin roles, network zones, trusted origins, event hooks, and API tokens (org-wide security impact)",
        "capabilities": _SECURITY_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read sign-on, password, MFA, and app access policies and their rules",
        "capabilities": _POLICY_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Create, change, and delete policies and policy rules (changes how everyone signs in)",
        "capabilities": _POLICY_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read custom authorization servers, scopes, claims, access policies, and keys",
        "capabilities": _AUTHZ_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage custom authorization servers, scopes, claims, access policies, keys, and client tokens",
        "capabilities": _AUTHZ_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read identity providers, their keys, and linked users",
        "capabilities": _IDP_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage identity providers, IdP keys and CSRs, and IdP user links (controls who can sign in)",
        "capabilities": _IDP_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read authenticators, their methods, and WebAuthn AAGUIDs",
        "capabilities": _AUTHENTICATOR_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Create, change, activate, and deactivate authenticators and their methods (changes MFA for everyone)",
        "capabilities": _AUTHENTICATOR_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read devices, device assurance policies, and device integrations",
        "capabilities": _DEVICE_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change device state, delete devices, and manage device assurance policies and integrations",
        "capabilities": _DEVICE_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read user types, profile schemas, UI schemas, profile mappings, and linked object definitions",
        "capabilities": _SCHEMA_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change user types, profile schemas, UI schemas, profile mappings, and linked object definitions",
        "capabilities": _SCHEMA_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read inline hooks, log streams, and hook keys",
        "capabilities": _HOOKS_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage inline hooks, log streams, and hook keys (sends org data to outside endpoints)",
        "capabilities": _HOOKS_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read custom admin roles, permissions, resource sets, and role bindings",
        "capabilities": _ROLES_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage custom admin roles, permissions, resource sets, and role bindings (grants admin rights)",
        "capabilities": _ROLES_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read org features, behavior detection rules, and ThreatInsight settings",
        "capabilities": _ORGSEC_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Turn org features on or off and manage behavior detection rules and ThreatInsight",
        "capabilities": _ORGSEC_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read app provisioning, features, keys, client credentials, federated claims, and group push",
        "capabilities": _APPS2_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change app provisioning, keys, client secrets, JWKs, claims, group push, and app grants",
        "capabilities": _APPS2_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read brands, themes, custom pages, email templates, domains, SMTP servers, and SMS templates",
        "capabilities": _BRANDING_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change brands, themes, sign-in and error pages, email templates, domains, and SMTP servers",
        "capabilities": _BRANDING_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read org settings, contacts, support access, CAPTCHA, bot, lockout, and rate limit settings",
        "capabilities": _ORG_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change org settings, support access, CAPTCHA, bot and breach protection, and rate limits",
        "capabilities": _ORG_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read policy branches, branch rules, policy history, and authenticator groups",
        "capabilities": _POLICY2_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Create, stage, promote, and roll back policy branches; manage authenticator groups",
        "capabilities": _POLICY2_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read admin role targets, client app roles, role governance, and admin notification subscriptions",
        "capabilities": _ROLES2_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Change what admin roles can manage, assign roles to client apps, and change notification subscriptions",
        "capabilities": _ROLES2_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read user authenticator enrollments, factor transactions, risk, classification, and YubiKey tokens",
        "capabilities": _USERS2_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Enroll, activate, and verify user factors; replace users; set user risk; manage WebAuthn preregistration",
        "capabilities": _USERS2_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read device OS accounts and sessions, posture checks, push and telephony providers, and PKI",
        "capabilities": _DEVICES2_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Manage device posture checks, push and telephony providers, CA mappings, and CA renewal",
        "capabilities": _DEVICES2_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read realms, realm assignment rules, and assignment runs",
        "capabilities": _REALMS_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Create, change, and delete realms and realm assignment rules, and run assignments",
        "capabilities": _REALMS_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read custom identity source data and sessions, AD group query results, and agent pool updates",
        "capabilities": _SOURCES_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Push data from custom identity sources, run AD group and script actions, and schedule agent updates",
        "capabilities": _SOURCES_WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Read Shared Signals transmitter metadata, streams, and security events providers",
        "capabilities": _SSF_READ_CAPS,
        "default": False,
    },
    {
        "scope": "default",
        "label": "Create, change, verify, and delete Shared Signals streams and security events providers",
        "capabilities": _SSF_WRITE_CAPS,
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "okta.list_users",
        "provider": "okta",
        "description": "List users in the Okta org. Supports SCIM-style filter/search and free-text q.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'SCIM filter expression (e.g. status eq "ACTIVE").',
                },
                "q": {
                    "type": "string",
                    "description": "Free-text search across firstName, lastName, email.",
                },
                "search": {
                    "type": "string",
                    "description": "SCIM search expression (richer than filter).",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "okta.get_user",
        "provider": "okta",
        "description": "Get a single user by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_user",
        "provider": "okta",
        "description": "Create a new user (POST /users). High blast radius (provisions a real identity in the tenant).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "object",
                    "description": "Okta profile object. Must include firstName, lastName, email, login. Custom profile attributes are accepted as-is.",
                    "properties": {
                        "firstName": {"type": "string"},
                        "lastName": {"type": "string"},
                        "email": {"type": "string", "format": "email"},
                        "login": {"type": "string"},
                    },
                    "required": ["firstName", "lastName", "email", "login"],
                },
                "credentials": {
                    "type": "object",
                    "description": "Optional credentials block (password, recovery_question, provider). Free-form per Okta API.",
                },
                "groupIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs to add the new user to at creation time",
                },
                "activate": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to activate the user immediately (?activate=true)",
                },
            },
            "required": ["profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_user",
        "provider": "okta",
        "description": "Activate a user (POST /users/{id}/lifecycle/activate). Moves a STAGED or DEPROVISIONED user to ACTIVE.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "sendEmail": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send the user the activation email containing the temp password",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_user",
        "provider": "okta",
        "description": "Deactivate a user (POST /users/{id}/lifecycle/deactivate). High blast radius. Irreversibly transitions the user to DEPROVISIONED, cutting off SSO and revoking sessions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "sendEmail": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send the user the deactivation notification email",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.suspend_user",
        "provider": "okta",
        "description": "Suspend a user (POST /users/{id}/lifecycle/suspend). Soft-disable; reversible via unsuspend_user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unsuspend_user",
        "provider": "okta",
        "description": "Unsuspend a user (POST /users/{id}/lifecycle/unsuspend). Restore a suspended user to ACTIVE.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_groups",
        "provider": "okta",
        "description": "List groups in the Okta org",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": "SCIM filter expression",
                },
                "q": {
                    "type": "string",
                    "description": "Free-text search on group name",
                },
                "search": {
                    "type": "string",
                    "description": "SCIM search expression",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_members",
        "provider": "okta",
        "description": "List the users that belong to a group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_user_to_group",
        "provider": "okta",
        "description": "Add a user to a group (PUT /groups/{groupId}/users/{userId}). High blast radius (group membership typically maps to app entitlements).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "user_id": _user_id_prop(),
            },
            "required": ["group_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.remove_user_from_group",
        "provider": "okta",
        "description": "Remove a user from a group (DELETE /groups/{groupId}/users/{userId}). High blast radius (can revoke app access).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "user_id": _user_id_prop(),
            },
            "required": ["group_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_applications",
        "provider": "okta",
        "description": "List applications registered in the Okta org",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'SCIM filter expression (e.g. status eq "ACTIVE")',
                },
                "q": {
                    "type": "string",
                    "description": "Free-text search on application label",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_applications",
        "provider": "okta",
        "description": "List the apps assigned to a user (their appLinks / chiclets)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application",
        "provider": "okta",
        "description": "Get application metadata and sign-on settings by app ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_users",
        "provider": "okta",
        "description": "List the users directly assigned to an application.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "q": {
                    "type": "string",
                    "description": "Free-text search across assigned users.",
                },
                "filter": {
                    "type": "string",
                    "description": "SCIM filter expression on assigned users.",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_groups",
        "provider": "okta",
        "description": "List the groups assigned to an application.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_groups",
        "provider": "okta",
        "description": (
            "List the groups a user is a member of. Audit-friendly view of "
            "group-driven entitlements."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_group",
        "provider": "okta",
        "description": "Get a single group's metadata by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
            },
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_roles",
        "provider": "okta",
        "description": "List the admin roles assigned to a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_factors",
        "provider": "okta",
        "description": (
            "List the MFA factors a user has enrolled. Read-only; enrollment "
            "and reset are not exposed."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_logs",
        "provider": "okta",
        "description": (
            "Read the Okta System Log (audit events). PII-heavy; supports "
            "SCIM-style filter/q and ISO-8601 since/until."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": "SCIM filter expression on system log events.",
                },
                "q": {
                    "type": "string",
                    "description": "Free-text search across log event fields.",
                },
                "since": {
                    "type": "string",
                    "description": "ISO-8601 lower bound (e.g. '2026-01-01T00:00:00Z').",
                },
                "until": {
                    "type": "string",
                    "description": "ISO-8601 upper bound.",
                },
                "sortOrder": {
                    "type": "string",
                    "enum": ["ASCENDING", "DESCENDING"],
                    "description": "Sort order for the result set.",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_servers",
        "provider": "okta",
        "description": (
            "List custom authorization servers (OAuth issuer configurations) "
            "defined in the Okta org."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Free-text search on authorization server name.",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_me",
        "provider": "okta",
        "description": "Get the Okta user that owns the connected token (GET /users/me).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_user",
        "provider": "okta",
        "description": "Partially update a user's profile (POST /users/{id}). Unlisted profile attributes are kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "profile": {
                    "type": "object",
                    "description": "Profile attributes to change, such as firstName, title, or custom attributes",
                },
                "strict": {
                    "type": "boolean",
                    "default": False,
                    "description": "Enforce password history and minimum age rules",
                },
            },
            "required": ["user_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_user",
        "provider": "okta",
        "description": "Permanently delete a DEPROVISIONED user. An active user is only deactivated by the first call.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "sendEmail": _send_email_prop("Email admins that the user was deleted"),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.reactivate_user",
        "provider": "okta",
        "description": "Reactivate a PROVISIONED user who never finished activation (POST /users/{id}/lifecycle/reactivate).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "sendEmail": _send_email_prop("Send the user a new activation email"),
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unlock_user",
        "provider": "okta",
        "description": "Clear a LOCKED_OUT status so the user can sign in again with their current password.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.reset_user_factors",
        "provider": "okta",
        "description": "Unenroll every MFA factor for a user (POST /users/{id}/lifecycle/reset_factors).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.expire_user_password",
        "provider": "okta",
        "description": "Force a user to pick a new password at next sign-in. The current one stops working then.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.reset_user_password",
        "provider": "okta",
        "description": "Start a password reset and email the user a reset link (POST /users/{id}/lifecycle/reset_password).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "revokeSessions": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also sign the user out of every active session",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.send_forgot_password_email",
        "provider": "okta",
        "description": "Email the user a forgot-password link (POST /users/{id}/credentials/forgot_password).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_blocks",
        "provider": "okta",
        "description": "List the sign-in blocks on a user, such as lockouts from unknown devices.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_sessions",
        "provider": "okta",
        "description": "Sign a user out of every Okta session (DELETE /users/{id}/sessions).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "oauthTokens": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also revoke the user's OAuth access and refresh tokens",
                },
                "forgetDevices": {
                    "type": "boolean",
                    "default": True,
                    "description": "Also forget the user's remembered devices",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_devices",
        "provider": "okta",
        "description": "List a user's enrolled devices with platform, status and enrollment date.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_grants",
        "provider": "okta",
        "description": "List the OAuth scope grants a user has given to apps.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "scope_id": {
                    "type": "string",
                    "description": "Only return grants for this scope ID, from an authorization server's scopes",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_grant",
        "provider": "okta",
        "description": "Get one OAuth scope grant a user has given.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "grant_id": _grant_id_prop(),
            },
            "required": ["user_id", "grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_grant",
        "provider": "okta",
        "description": "Revoke one OAuth scope grant a user has given (DELETE /users/{id}/grants/{grantId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "grant_id": _grant_id_prop(),
            },
            "required": ["user_id", "grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_grants",
        "provider": "okta",
        "description": "Revoke every OAuth scope grant a user has given (DELETE /users/{id}/grants).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_clients",
        "provider": "okta",
        "description": "List the OAuth client apps that hold grants or tokens for a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_client_grants",
        "provider": "okta",
        "description": "List the OAuth scope grants a user has given to one client app.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id", "client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_client_grants",
        "provider": "okta",
        "description": "Revoke every grant a user has given to one client app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
            },
            "required": ["user_id", "client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_client_tokens",
        "provider": "okta",
        "description": "List the refresh tokens a client app holds for a user (metadata only, no token values).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id", "client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_client_tokens",
        "provider": "okta",
        "description": "Revoke every refresh token a client app holds for a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
            },
            "required": ["user_id", "client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_user_client_token",
        "provider": "okta",
        "description": "Revoke one refresh token a client app holds for a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
                "token_id": _user_token_id_prop(),
            },
            "required": ["user_id", "client_id", "token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_linked_objects",
        "provider": "okta",
        "description": "List the users linked to a user through a relationship, such as manager or assistant.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "relationship_name": {
                    "type": "string",
                    "description": "Primary or associated relationship name from Directory > Profile Editor",
                },
            },
            "required": ["user_id", "relationship_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.set_user_linked_object",
        "provider": "okta",
        "description": "Link a user to a primary user, such as setting their manager (PUT /users/{id}/linkedObjects/...).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "primary_relationship_name": {
                    "type": "string",
                    "description": "Primary relationship name from Directory > Profile Editor, such as manager",
                },
                "primary_user_id": {
                    **_user_id_prop(),
                    "description": "User ID of the primary side of the link, such as the manager",
                },
            },
            "required": ["user_id", "primary_relationship_name", "primary_user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_user_linked_object",
        "provider": "okta",
        "description": "Remove a user's link for a relationship (DELETE /users/{id}/linkedObjects/{name}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "relationship_name": {
                    "type": "string",
                    "description": "Primary or associated relationship name from Directory > Profile Editor",
                },
            },
            "required": ["user_id", "relationship_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_role",
        "provider": "okta",
        "description": "Get one admin role assignment for a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_user_role",
        "provider": "okta",
        "description": "Assign an admin role to a user (POST /users/{id}/roles). High blast radius (grants admin rights).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop(), **_role_props()},
            "required": ["user_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_user_role",
        "provider": "okta",
        "description": "Remove an admin role assignment from a user (DELETE /users/{id}/roles/{roleAssignmentId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_factor",
        "provider": "okta",
        "description": "Get one enrolled MFA factor for a user. Factor secrets are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
            },
            "required": ["user_id", "factor_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_user_factor",
        "provider": "okta",
        "description": "Unenroll one MFA factor from a user (DELETE /users/{id}/factors/{factorId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
                "removeRecoveryEnrollment": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also remove the phone or email when it is used for recovery",
                },
            },
            "required": ["user_id", "factor_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_supported_factors",
        "provider": "okta",
        "description": "List the MFA factors a user is allowed to enroll.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_group",
        "provider": "okta",
        "description": "Create an Okta-mastered group with a name and description. Returns the new group ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the new group"},
                "description": {
                    "type": "string",
                    "description": "Short description shown in the Admin Console",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_group",
        "provider": "okta",
        "description": "Rename a group or change its description (PUT /groups/{id}). Other profile fields are kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "name": {"type": "string", "description": "New group name"},
                "description": {
                    "type": "string",
                    "description": "New group description",
                },
            },
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_group",
        "provider": "okta",
        "description": "Delete an Okta group (DELETE /groups/{id}). Irreversible; members lose app access granted by it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _group_id_prop()},
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_applications",
        "provider": "okta",
        "description": "List the apps that members get through this group's assignments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_owners",
        "provider": "okta",
        "description": "List the users and groups that own a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "filter": _FILTER_PROP,
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_owner",
        "provider": "okta",
        "description": "Make a user or group an owner of a group (POST /groups/{id}/owners).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "owner_id": {
                    "type": "string",
                    "description": "User ID or group ID of the new owner, from the user or group lists",
                },
                "owner_type": {
                    "type": "string",
                    "enum": ["USER", "GROUP"],
                    "default": "USER",
                    "description": "Whether owner_id is a user or a group",
                },
            },
            "required": ["group_id", "owner_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.remove_group_owner",
        "provider": "okta",
        "description": "Take owner rights away from a user or group. The group itself is unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "owner_id": _owner_id_prop(),
            },
            "required": ["group_id", "owner_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_roles",
        "provider": "okta",
        "description": "List the admin roles assigned to a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _group_id_prop()},
            "required": ["group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_role",
        "provider": "okta",
        "description": "Assign an admin role to every member of a group (POST /groups/{id}/roles). High blast radius.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _group_id_prop(), **_role_props()},
            "required": ["group_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_group_role",
        "provider": "okta",
        "description": "Remove an admin role assignment from a group (DELETE /groups/{id}/roles/{roleAssignmentId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
            },
            "required": ["group_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_rules",
        "provider": "okta",
        "description": "List group rules that assign users to groups by expression.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": {
                    "type": "string",
                    "description": "Match rules whose name contains this text",
                },
                "expand_group_names": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include a map of group IDs to group names in each rule",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_group_rule",
        "provider": "okta",
        "description": "Get a group rule's expression, target groups and ACTIVE or INACTIVE status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"rule_id": _rule_id_prop()},
            "required": ["rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_group_rule",
        "provider": "okta",
        "description": "Create an inactive group rule (POST /groups/rules). Activate it to start assigning users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the rule"},
                "expression": {
                    "type": "string",
                    "description": 'Okta Expression Language condition, such as user.department=="Sales"',
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs, from the group list, that matching users are added to",
                },
                "exclude_user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "User IDs, from the user list, that the rule never assigns",
                },
            },
            "required": ["name", "expression", "group_ids"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_group_rule",
        "provider": "okta",
        "description": "Replace an INACTIVE group rule (PUT /groups/rules/{id}). Deactivate the rule first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": _rule_id_prop(),
                "name": {"type": "string", "description": "Name of the rule"},
                "expression": {
                    "type": "string",
                    "description": 'Okta Expression Language condition, such as user.department=="Sales"',
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs, from the group list, that matching users are added to",
                },
                "exclude_user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "User IDs, from the user list, that the rule never assigns",
                },
            },
            "required": ["rule_id", "name", "expression", "group_ids"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_group_rule",
        "provider": "okta",
        "description": "Delete a group rule. Users it already added stay in their groups unless removeUsers is set.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": _rule_id_prop(),
                "removeUsers": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also remove the users this rule added to its groups",
                },
            },
            "required": ["rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_group_rule",
        "provider": "okta",
        "description": "Turn on a group rule so Okta starts adding matching users to its target groups.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"rule_id": _rule_id_prop()},
            "required": ["rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_group_rule",
        "provider": "okta",
        "description": "Deactivate a group rule (POST /groups/rules/{id}/lifecycle/deactivate). Existing memberships stay.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"rule_id": _rule_id_prop()},
            "required": ["rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_application",
        "provider": "okta",
        "description": "Create an application integration (POST /apps). Returned app credentials are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "Display name of the app"},
                "signOnMode": {
                    "type": "string",
                    "enum": [
                        "AUTO_LOGIN",
                        "BASIC_AUTH",
                        "BOOKMARK",
                        "BROWSER_PLUGIN",
                        "OPENID_CONNECT",
                        "SAML_1_1",
                        "SAML_2_0",
                        "SECURE_PASSWORD_STORE",
                        "WS_FEDERATION",
                    ],
                    "description": "How users sign in to the app",
                },
                "name": {
                    "type": "string",
                    "description": "OIN catalog app name, such as bookmark or oidc_client. Omit for custom apps",
                },
                "settings": {
                    "type": "object",
                    "description": "App settings object for the sign-on mode, as in the Okta Apps API",
                },
                "credentials": {
                    "type": "object",
                    "description": "App credentials object, such as oauthClient or signing settings",
                },
                "visibility": {
                    "type": "object",
                    "description": "Dashboard visibility settings, such as hide.web",
                },
                "accessibility": {
                    "type": "object",
                    "description": "Self-service and error page settings",
                },
                "profile": {
                    "type": "object",
                    "description": "Custom app profile attributes",
                },
                "activate": {
                    "type": "boolean",
                    "default": True,
                    "description": "Activate the app right after it is created",
                },
            },
            "required": ["label", "signOnMode"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_application",
        "provider": "okta",
        "description": "Update an app (GET then PUT /apps/{id}). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "label": {
                    "type": "string",
                    "description": "New display name of the app",
                },
                "settings": {
                    "type": "object",
                    "description": "Replacement settings object, as in the Okta Apps API",
                },
                "credentials": {
                    "type": "object",
                    "description": "Replacement credentials object",
                },
                "visibility": {
                    "type": "object",
                    "description": "Replacement dashboard visibility settings",
                },
                "accessibility": {
                    "type": "object",
                    "description": "Replacement self-service and error page settings",
                },
                "profile": {
                    "type": "object",
                    "description": "Replacement custom app profile",
                },
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_application",
        "provider": "okta",
        "description": "Delete an INACTIVE app (DELETE /apps/{id}). Irreversible; deactivate the app first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_application",
        "provider": "okta",
        "description": "Turn an app back on so assigned users can sign in to it again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_application",
        "provider": "okta",
        "description": "Deactivate an app (POST /apps/{id}/lifecycle/deactivate). Assigned users lose sign-in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_user_to_application",
        "provider": "okta",
        "description": "Assign a user to an app (POST /apps/{id}/users). Grants the user access to the app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "user_id": _user_id_prop(),
                "profile": {
                    "type": "object",
                    "description": "App-specific profile attributes for this user",
                },
                "credentials": {
                    "type": "object",
                    "description": "App sign-in credentials, such as userName and password for SWA apps",
                },
            },
            "required": ["app_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_user",
        "provider": "okta",
        "description": "Get one user's assignment to an app. App credentials are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "user_id": _user_id_prop(),
            },
            "required": ["app_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_application_user",
        "provider": "okta",
        "description": "Update a user's app profile or app credentials (POST /apps/{id}/users/{userId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "user_id": _user_id_prop(),
                "profile": {
                    "type": "object",
                    "description": "App-specific profile attributes to set",
                },
                "credentials": {
                    "type": "object",
                    "description": "App sign-in credentials, such as userName and password for SWA apps",
                },
            },
            "required": ["app_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_user_from_application",
        "provider": "okta",
        "description": "Unassign a user from an app (DELETE /apps/{id}/users/{userId}). Can deprovision the user downstream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "user_id": _user_id_prop(),
                "sendEmail": _send_email_prop(
                    "Email admins that the user was unassigned"
                ),
            },
            "required": ["app_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_to_application",
        "provider": "okta",
        "description": "Assign a group to an app (PUT /apps/{id}/groups/{groupId}). Every member gains access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_id": _group_id_prop(),
                "priority": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Priority when a user gets the app from several groups, 0 is highest",
                },
                "profile": {
                    "type": "object",
                    "description": "App profile attributes applied to members of this group",
                },
            },
            "required": ["app_id", "group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_group",
        "provider": "okta",
        "description": "Get one group's assignment to an app.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_id": _group_id_prop(),
            },
            "required": ["app_id", "group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_group_from_application",
        "provider": "okta",
        "description": "Unassign a group from an app (DELETE /apps/{id}/groups/{groupId}). Members can lose access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_id": _group_id_prop(),
            },
            "required": ["app_id", "group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_grants",
        "provider": "okta",
        "description": "List the Okta API scopes granted to an app.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_tokens",
        "provider": "okta",
        "description": "List the refresh tokens issued to an app (metadata only, no token values).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_application_tokens",
        "provider": "okta",
        "description": "Revoke every refresh token issued to an app (DELETE /apps/{id}/tokens).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_session",
        "provider": "okta",
        "description": "Get an Okta session by ID, including its status and expiry.",
        "parameter_schema": {
            "type": "object",
            "properties": {"session_id": _session_id_prop()},
            "required": ["session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.refresh_session",
        "provider": "okta",
        "description": "Extend an Okta session's lifetime (POST /sessions/{id}/lifecycle/refresh).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"session_id": _session_id_prop()},
            "required": ["session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_session",
        "provider": "okta",
        "description": "End one Okta session (DELETE /sessions/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"session_id": _session_id_prop()},
            "required": ["session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_trusted_origins",
        "provider": "okta",
        "description": "List trusted origins allowed for CORS, redirects, and iframe embedding.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Match origins whose name or URL contains this text",
                },
                "filter": _FILTER_PROP,
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_trusted_origin",
        "provider": "okta",
        "description": "Get a trusted origin's URL, scopes (CORS, REDIRECT, IFRAME_EMBED) and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"trusted_origin_id": _trusted_origin_id_prop()},
            "required": ["trusted_origin_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_trusted_origin",
        "provider": "okta",
        "description": "Trust a new origin for CORS, redirects, or iframe embedding (POST /trustedOrigins).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the trusted origin"},
                "origin": {
                    "type": "string",
                    "description": "Origin URL to trust, such as https://app.example.com",
                },
                "scopes": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["CORS", "REDIRECT", "IFRAME_EMBED"],
                    },
                    "description": "What the origin is trusted for",
                },
            },
            "required": ["name", "origin", "scopes"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_trusted_origin",
        "provider": "okta",
        "description": "Replace a trusted origin's name, URL, and scopes (PUT /trustedOrigins/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trusted_origin_id": _trusted_origin_id_prop(),
                "name": {"type": "string", "description": "Name of the trusted origin"},
                "origin": {
                    "type": "string",
                    "description": "Origin URL to trust, such as https://app.example.com",
                },
                "scopes": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["CORS", "REDIRECT", "IFRAME_EMBED"],
                    },
                    "description": "What the origin is trusted for",
                },
            },
            "required": ["trusted_origin_id", "name", "origin", "scopes"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_trusted_origin",
        "provider": "okta",
        "description": "Delete a trusted origin. Browser calls and redirects from that URL are then refused.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"trusted_origin_id": _trusted_origin_id_prop()},
            "required": ["trusted_origin_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_trusted_origin",
        "provider": "okta",
        "description": "Turn a trusted origin back on so Okta accepts CORS and redirects from it again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"trusted_origin_id": _trusted_origin_id_prop()},
            "required": ["trusted_origin_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_trusted_origin",
        "provider": "okta",
        "description": "Stop trusting an origin for CORS, redirects and embedding until it is reactivated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"trusted_origin_id": _trusted_origin_id_prop()},
            "required": ["trusted_origin_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_network_zones",
        "provider": "okta",
        "description": "List network zones (IP, dynamic, and enhanced dynamic) used by policies and blocklists.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": _FILTER_PROP,
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_network_zone",
        "provider": "okta",
        "description": "Get a network zone's type, IP ranges or locations, usage and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"zone_id": _zone_id_prop()},
            "required": ["zone_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_network_zone",
        "provider": "okta",
        "description": "Create a network zone (POST /zones). A BLOCKLIST zone blocks sign-in from its addresses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["IP", "DYNAMIC", "DYNAMIC_V2"],
                    "description": "Zone type: IP ranges, dynamic locations, or enhanced dynamic",
                },
                "name": {"type": "string", "description": "Name of the zone"},
                "usage": {
                    "type": "string",
                    "enum": ["POLICY", "BLOCKLIST"],
                    "description": "Use the zone in policies, or block all traffic from it",
                },
                "gateways": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "IP gateways as objects with type CIDR or RANGE and a value",
                },
                "proxies": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Trusted proxy IPs as objects with type CIDR or RANGE and a value",
                },
                "locations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Dynamic zone locations as objects with country and optional region",
                },
                "asns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Autonomous system numbers for a dynamic zone",
                },
                "proxyType": {
                    "type": "string",
                    "description": "Dynamic zone proxy type, such as Any, Tor, or NotTorAnonymizer",
                },
                "ipServiceCategories": {
                    "type": "object",
                    "description": "Enhanced dynamic zone IP service categories to include or exclude",
                },
            },
            "required": ["type", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_network_zone",
        "provider": "okta",
        "description": "Update a network zone (GET then PUT /zones/{id}). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "zone_id": _zone_id_prop(),
                "name": {"type": "string", "description": "New name of the zone"},
                "usage": {
                    "type": "string",
                    "enum": ["POLICY", "BLOCKLIST"],
                    "description": "Use the zone in policies, or block all traffic from it",
                },
                "gateways": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Replacement IP gateways, objects with type CIDR or RANGE and a value",
                },
                "proxies": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Replacement trusted proxy IPs, objects with type and value",
                },
                "locations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Replacement dynamic zone locations with country and optional region",
                },
                "asns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Replacement autonomous system numbers",
                },
                "proxyType": {
                    "type": "string",
                    "description": "Dynamic zone proxy type, such as Any, Tor, or NotTorAnonymizer",
                },
                "ipServiceCategories": {
                    "type": "object",
                    "description": "Enhanced dynamic zone IP service categories to include or exclude",
                },
            },
            "required": ["zone_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_network_zone",
        "provider": "okta",
        "description": "Delete a network zone. It must be INACTIVE first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"zone_id": _zone_id_prop()},
            "required": ["zone_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_network_zone",
        "provider": "okta",
        "description": "Turn on a network zone so policies and blocklists that use it take effect.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"zone_id": _zone_id_prop()},
            "required": ["zone_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_network_zone",
        "provider": "okta",
        "description": "Turn off a network zone. Policies that use it stop matching on it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"zone_id": _zone_id_prop()},
            "required": ["zone_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_event_hooks",
        "provider": "okta",
        "description": "List event hooks. Hook auth secrets and header values are removed.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_event_hook",
        "provider": "okta",
        "description": "Get one event hook. Hook auth secrets and header values are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"event_hook_id": _event_hook_id_prop()},
            "required": ["event_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_event_hook",
        "provider": "okta",
        "description": "Create an event hook that POSTs Okta events to an HTTPS endpoint (POST /eventHooks).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _EVENT_HOOK_PROPS,
            "required": ["name", "event_types", "uri"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_event_hook",
        "provider": "okta",
        "description": "Replace an event hook's name, events, and endpoint (PUT /eventHooks/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_hook_id": _event_hook_id_prop(),
                **_EVENT_HOOK_PROPS,
            },
            "required": ["event_hook_id", "name", "event_types", "uri"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_event_hook",
        "provider": "okta",
        "description": "Delete an event hook. It must be INACTIVE first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"event_hook_id": _event_hook_id_prop()},
            "required": ["event_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_event_hook",
        "provider": "okta",
        "description": "Activate an event hook so Okta starts sending events (POST /eventHooks/{id}/lifecycle/activate).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"event_hook_id": _event_hook_id_prop()},
            "required": ["event_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_event_hook",
        "provider": "okta",
        "description": "Stop Okta sending events to a hook endpoint until it is reactivated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"event_hook_id": _event_hook_id_prop()},
            "required": ["event_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_event_hook",
        "provider": "okta",
        "description": "Run Okta's one-time ownership check against the hook URL. The hook must pass before it gets events.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"event_hook_id": _event_hook_id_prop()},
            "required": ["event_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_api_tokens",
        "provider": "okta",
        "description": "List SSWS API token metadata for the org. Token values are never returned by Okta.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_api_token",
        "provider": "okta",
        "description": "Get one SSWS API token's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {"api_token_id": _api_token_id_prop()},
            "required": ["api_token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_api_token",
        "provider": "okta",
        "description": "Revoke an SSWS API token. Irreversible; every integration using it stops working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"api_token_id": _api_token_id_prop()},
            "required": ["api_token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policies",
        "provider": "okta",
        "description": "List policies of one type, such as OKTA_SIGN_ON, PASSWORD, or ACCESS_POLICY.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Policy type to list",
                    "enum": [
                        "OKTA_SIGN_ON",
                        "PASSWORD",
                        "MFA_ENROLL",
                        "IDP_DISCOVERY",
                        "ACCESS_POLICY",
                        "PROFILE_ENROLLMENT",
                        "POST_AUTH_SESSION",
                        "ENTITY_RISK",
                        "DEVICE_SIGNAL_COLLECTION",
                    ],
                },
                "status": {
                    "type": "string",
                    "description": "Only return items with this status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "q": {
                    "type": "string",
                    "description": "Match items whose name contains this text",
                },
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
                "sortBy": {
                    "type": "string",
                    "description": "Sort field, such as name or created",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy",
        "provider": "okta",
        "description": "Get a policy's type, priority, conditions and settings. Pass expand=rules to include rules.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
            },
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_policy",
        "provider": "okta",
        "description": "Create a policy (POST /policies). Starts inactive unless activate is true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activate": {
                    "type": "boolean",
                    "description": "Activate the object right after it is created",
                },
                "type": {
                    "type": "string",
                    "description": "Type of policy to create",
                    "enum": [
                        "OKTA_SIGN_ON",
                        "PASSWORD",
                        "MFA_ENROLL",
                        "IDP_DISCOVERY",
                        "ACCESS_POLICY",
                        "PROFILE_ENROLLMENT",
                        "POST_AUTH_SESSION",
                        "ENTITY_RISK",
                        "DEVICE_SIGNAL_COLLECTION",
                    ],
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
                "settings": {
                    "type": "object",
                    "description": "Okta settings object for this object type, as in the Okta API docs",
                },
            },
            "required": ["type", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_policy",
        "provider": "okta",
        "description": "Update a policy (GET then PUT /policies/{id}). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
                "settings": {
                    "type": "object",
                    "description": "Okta settings object for this object type, as in the Okta API docs",
                },
            },
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_policy",
        "provider": "okta",
        "description": "Delete a policy and its rules (DELETE /policies/{id}). Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_policy",
        "provider": "okta",
        "description": "Turn on a policy so its rules start applying to the users it targets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_policy",
        "provider": "okta",
        "description": "Turn off a policy. Its rules stop applying and lower-priority policies take over.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.clone_policy",
        "provider": "okta",
        "description": "Create an inactive copy of a policy and its rules (POST /policies/{id}/clone).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.simulate_policy",
        "provider": "okta",
        "description": "Simulate which policies and rules match a sign-in to an app. Read only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "string",
                    "description": "Pass EVALUATED or RULE to include extra detail in the result",
                },
                "appInstance": {
                    "type": "string",
                    "description": "Application ID to simulate sign-in to, from the list of applications",
                },
                "policyTypes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Policy types to evaluate, such as OKTA_SIGN_ON and ACCESS_POLICY",
                },
                "policyContext": {
                    "type": "object",
                    "description": "Sign-in context: user, groups, risk, zones, and device, as in the Okta API docs",
                },
            },
            "required": ["appInstance"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_mappings",
        "provider": "okta",
        "description": "List the apps and resources mapped to a policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy_mapping",
        "provider": "okta",
        "description": "Get the resource type and ID that a policy mapping links to the policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_mapping_id": _policy_mapping_id_prop(),
            },
            "required": ["policy_id", "policy_mapping_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.map_resource_to_policy",
        "provider": "okta",
        "description": "Map another policy to this one, such as a sign-up policy to a profile enrollment policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "resourceType": {
                    "type": "string",
                    "description": "Type of the mapped policy; PROFILE_ENROLLMENT for a sign-up policy",
                    "enum": ["ACCESS_POLICY", "PROFILE_ENROLLMENT"],
                },
                "resourceId": {
                    **_policy_id_prop(),
                    "description": "ID of the policy to map, picked from the list of policies",
                },
            },
            "required": ["policy_id", "resourceType", "resourceId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_policy_mapping",
        "provider": "okta",
        "description": "Remove a resource mapping from a policy (DELETE /policies/{id}/mappings/{mappingId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_mapping_id": _policy_mapping_id_prop(),
            },
            "required": ["policy_id", "policy_mapping_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_rules",
        "provider": "okta",
        "description": "List the rules of a policy in priority order.",
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy_rule",
        "provider": "okta",
        "description": "Get a policy rule's conditions, actions, priority and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_rule_id": _policy_rule_id_prop(),
            },
            "required": ["policy_id", "policy_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_policy_rule",
        "provider": "okta",
        "description": "Add a rule to a policy with conditions and actions. Returns the rule with its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "activate": {
                    "type": "boolean",
                    "description": "Activate the object right after it is created",
                },
                "type": {
                    "type": "string",
                    "description": "Rule type, matching the policy type, such as SIGN_ON or PASSWORD",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
                "actions": {
                    "type": "object",
                    "description": "Okta actions object applied when the rule matches, as in the Okta API docs",
                },
            },
            "required": ["policy_id", "type", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_policy_rule",
        "provider": "okta",
        "description": "Update a policy rule (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_rule_id": _policy_rule_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
                "actions": {
                    "type": "object",
                    "description": "Okta actions object applied when the rule matches, as in the Okta API docs",
                },
            },
            "required": ["policy_id", "policy_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_policy_rule",
        "provider": "okta",
        "description": "Delete a policy rule. Users it matched fall through to the next rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_rule_id": _policy_rule_id_prop(),
            },
            "required": ["policy_id", "policy_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_policy_rule",
        "provider": "okta",
        "description": "Turn on a policy rule so it starts matching users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_rule_id": _policy_rule_id_prop(),
            },
            "required": ["policy_id", "policy_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_policy_rule",
        "provider": "okta",
        "description": "Turn off a policy rule. Users it matched fall through to the next rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "policy_rule_id": _policy_rule_id_prop(),
            },
            "required": ["policy_id", "policy_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server",
        "provider": "okta",
        "description": "Get one custom authorization server. Signing credentials are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authorization_server",
        "provider": "okta",
        "description": "Create a custom authorization server with a name and audiences. Returns its ID and issuer.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "audiences": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Audience values (aud) for access tokens, such as api://default",
                },
                "issuerMode": {
                    "type": "string",
                    "description": "Issuer URL style",
                    "enum": ["ORG_URL", "CUSTOM_URL", "DYNAMIC"],
                },
            },
            "required": ["name", "audiences"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authorization_server",
        "provider": "okta",
        "description": "Update an authorization server (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "audiences": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Audience values (aud) for access tokens, such as api://default",
                },
                "issuerMode": {
                    "type": "string",
                    "description": "Issuer URL style",
                    "enum": ["ORG_URL", "CUSTOM_URL", "DYNAMIC"],
                },
            },
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authorization_server",
        "provider": "okta",
        "description": "Delete a custom authorization server. Tokens it issued stop validating.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_authorization_server",
        "provider": "okta",
        "description": "Turn a custom authorization server back on so it issues and validates tokens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_authorization_server",
        "provider": "okta",
        "description": "Deactivate an authorization server so it stops issuing tokens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_associated_authorization_servers",
        "provider": "okta",
        "description": "List the trusted or untrusted servers associated with an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "q": {
                    "type": "string",
                    "description": "Match items whose name contains this text",
                },
                "trusted": {
                    "type": "boolean",
                    "description": "True for trusted servers, false for servers that can be trusted",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.associate_authorization_servers",
        "provider": "okta",
        "description": "Trust other authorization servers from this one (POST /associatedServers).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "trusted": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Authorization server IDs to trust, from the list of authorization servers",
                },
            },
            "required": ["auth_server_id", "trusted"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_associated_authorization_server",
        "provider": "okta",
        "description": "Stop trusting an associated authorization server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "associated_server_id": _associated_server_id_prop(),
            },
            "required": ["auth_server_id", "associated_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_claims",
        "provider": "okta",
        "description": "List the custom token claims of an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_claim",
        "provider": "okta",
        "description": "Get a claim's name, value expression, token type and the scopes it is tied to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "claim_id": _claim_id_prop(),
            },
            "required": ["auth_server_id", "claim_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authorization_server_claim",
        "provider": "okta",
        "description": "Add a custom claim to tokens from an authorization server (POST /claims).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "status": {
                    "type": "string",
                    "description": "Claim status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "claimType": {
                    "type": "string",
                    "description": "Token the claim goes into",
                    "enum": ["IDENTITY", "RESOURCE"],
                },
                "valueType": {
                    "type": "string",
                    "description": "How value is read",
                    "enum": ["EXPRESSION", "GROUPS", "SYSTEM"],
                },
                "value": {
                    "type": "string",
                    "description": "Okta expression or group filter value for the claim",
                },
                "group_filter_type": {
                    "type": "string",
                    "description": "Group filter for GROUPS claims",
                    "enum": ["STARTS_WITH", "EQUALS", "CONTAINS", "REGEX"],
                },
                "alwaysIncludeInToken": {
                    "type": "boolean",
                    "description": "Include the claim in every token, not only when its scope is asked for",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
            },
            "required": ["auth_server_id", "name", "claimType", "valueType", "value"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authorization_server_claim",
        "provider": "okta",
        "description": "Update a token claim (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "claim_id": _claim_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "status": {
                    "type": "string",
                    "description": "Claim status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "claimType": {
                    "type": "string",
                    "description": "Token the claim goes into",
                    "enum": ["IDENTITY", "RESOURCE"],
                },
                "valueType": {
                    "type": "string",
                    "description": "How value is read",
                    "enum": ["EXPRESSION", "GROUPS", "SYSTEM"],
                },
                "value": {
                    "type": "string",
                    "description": "Okta expression or group filter value for the claim",
                },
                "group_filter_type": {
                    "type": "string",
                    "description": "Group filter for GROUPS claims",
                    "enum": ["STARTS_WITH", "EQUALS", "CONTAINS", "REGEX"],
                },
                "alwaysIncludeInToken": {
                    "type": "boolean",
                    "description": "Include the claim in every token, not only when its scope is asked for",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
            },
            "required": ["auth_server_id", "claim_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authorization_server_claim",
        "provider": "okta",
        "description": "Delete a claim. New tokens from the server no longer carry it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "claim_id": _claim_id_prop(),
            },
            "required": ["auth_server_id", "claim_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_clients",
        "provider": "okta",
        "description": "List the OAuth client apps that hold tokens from an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_client_tokens",
        "provider": "okta",
        "description": "List refresh token metadata a client holds from an authorization server. No token values.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_client_id": _auth_server_client_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["auth_server_id", "auth_server_client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_client_token",
        "provider": "okta",
        "description": "Get one refresh token's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_client_id": _auth_server_client_id_prop(),
                "auth_server_token_id": _auth_server_token_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
            },
            "required": [
                "auth_server_id",
                "auth_server_client_id",
                "auth_server_token_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_authorization_server_client_tokens",
        "provider": "okta",
        "description": "Revoke every refresh token a client holds from an authorization server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_client_id": _auth_server_client_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_authorization_server_client_token",
        "provider": "okta",
        "description": "Revoke one refresh token a client holds from an authorization server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_client_id": _auth_server_client_id_prop(),
                "auth_server_token_id": _auth_server_token_id_prop(),
            },
            "required": [
                "auth_server_id",
                "auth_server_client_id",
                "auth_server_token_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_keys",
        "provider": "okta",
        "description": "List the public signing keys (JWKs) of an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_key",
        "provider": "okta",
        "description": "Get one public signing key (JWK) of an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_key_id": _auth_server_key_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.rotate_authorization_server_keys",
        "provider": "okta",
        "description": "Rotate an authorization server's signing keys. Clients must refetch the JWKS to verify tokens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "use": {
                    "type": "string",
                    "description": "Key use to rotate",
                    "enum": ["sig"],
                },
            },
            "required": ["auth_server_id", "use"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_policies",
        "provider": "okta",
        "description": "List the access policies of an authorization server with priority and assigned clients.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_policy",
        "provider": "okta",
        "description": "Get an access policy's clients, priority and status on an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authorization_server_policy",
        "provider": "okta",
        "description": "Add an access policy for chosen clients to an authorization server. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Policy type",
                    "enum": ["OAUTH_AUTHORIZATION_POLICY"],
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "conditions": {
                    "type": "object",
                    "description": "Clients the policy applies to, such as {clients: {include: [ALL_CLIENTS]}}",
                },
            },
            "required": ["auth_server_id", "type", "name", "description"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authorization_server_policy",
        "provider": "okta",
        "description": "Update an access policy (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authorization_server_policy",
        "provider": "okta",
        "description": "Delete an access policy. Its clients can no longer get tokens unless another policy applies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_authorization_server_policy",
        "provider": "okta",
        "description": "Turn on an access policy so its rules decide which tokens clients can get.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_authorization_server_policy",
        "provider": "okta",
        "description": "Turn off an access policy. Its clients fall through to other policies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_policy_rules",
        "provider": "okta",
        "description": "List an access policy's rules with grant types, scopes and token lifetimes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
            },
            "required": ["auth_server_id", "auth_server_policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Get an access policy rule's grant types, scopes, people and token lifetimes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "auth_server_rule_id": _auth_server_rule_id_prop(),
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "auth_server_rule_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Add a rule to an access policy that sets grant types, scopes and token lifetimes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Rule type",
                    "enum": ["RESOURCE_ACCESS"],
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "conditions": {
                    "type": "object",
                    "description": "Grant types, people, and scopes the rule matches, as in the Okta API docs",
                },
                "actions": {
                    "type": "object",
                    "description": "Token lifetimes and inline hook to apply, as in the Okta API docs",
                },
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "type",
                "name",
                "conditions",
                "actions",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Update an access policy rule (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "auth_server_rule_id": _auth_server_rule_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when this applies, as in the Okta API docs",
                },
                "actions": {
                    "type": "object",
                    "description": "Okta actions object applied when the rule matches, as in the Okta API docs",
                },
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "auth_server_rule_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Delete an access policy rule. Requests it allowed fall through to the next rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "auth_server_rule_id": _auth_server_rule_id_prop(),
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "auth_server_rule_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Turn on an access policy rule so it starts allowing token requests.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "auth_server_rule_id": _auth_server_rule_id_prop(),
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "auth_server_rule_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_authorization_server_policy_rule",
        "provider": "okta",
        "description": "Turn off an access policy rule. Requests fall through to the next rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "auth_server_policy_id": _auth_server_policy_id_prop(),
                "auth_server_rule_id": _auth_server_rule_id_prop(),
            },
            "required": [
                "auth_server_id",
                "auth_server_policy_id",
                "auth_server_rule_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authorization_server_scopes",
        "provider": "okta",
        "description": "List an authorization server's scopes with consent and default settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "q": {
                    "type": "string",
                    "description": "Match items whose name contains this text",
                },
                "filter": {
                    "type": "string",
                    "description": "Okta filter expression, as documented for this endpoint",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authorization_server_scope",
        "provider": "okta",
        "description": "Get a scope's name, description, consent setting and whether it is a default scope.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "scope_id": _scope_id_prop(),
            },
            "required": ["auth_server_id", "scope_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authorization_server_scope",
        "provider": "okta",
        "description": "Add a scope that clients can request from an authorization server. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Scope name requested by clients, such as orders:read",
                },
                "displayName": {
                    "type": "string",
                    "description": "Name shown to users on the consent screen",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "consent": {
                    "type": "string",
                    "description": "When users must consent",
                    "enum": ["REQUIRED", "IMPLICIT", "FLEXIBLE"],
                },
                "default": {
                    "type": "boolean",
                    "description": "Grant this scope when a client asks for no scopes",
                },
                "metadataPublish": {
                    "type": "string",
                    "description": "Publish in the server metadata",
                    "enum": ["ALL_CLIENTS", "NO_CLIENTS"],
                },
                "optional": {
                    "type": "boolean",
                    "description": "Let users skip this scope on the consent screen",
                },
            },
            "required": ["auth_server_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authorization_server_scope",
        "provider": "okta",
        "description": "Update a custom scope (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "scope_id": _scope_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Scope name requested by clients, such as orders:read",
                },
                "displayName": {
                    "type": "string",
                    "description": "Name shown to users on the consent screen",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "consent": {
                    "type": "string",
                    "description": "When users must consent",
                    "enum": ["REQUIRED", "IMPLICIT", "FLEXIBLE"],
                },
                "default": {
                    "type": "boolean",
                    "description": "Grant this scope when a client asks for no scopes",
                },
                "metadataPublish": {
                    "type": "string",
                    "description": "Publish in the server metadata",
                    "enum": ["ALL_CLIENTS", "NO_CLIENTS"],
                },
                "optional": {
                    "type": "boolean",
                    "description": "Let users skip this scope on the consent screen",
                },
            },
            "required": ["auth_server_id", "scope_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authorization_server_scope",
        "provider": "okta",
        "description": "Delete a custom scope. Clients asking for it start failing.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "scope_id": _scope_id_prop(),
            },
            "required": ["auth_server_id", "scope_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_resource_server_keys",
        "provider": "okta",
        "description": "List the public encryption keys used to encrypt access tokens from an authorization server.",
        "parameter_schema": {
            "type": "object",
            "properties": {"auth_server_id": _auth_server_id_prop()},
            "required": ["auth_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_resource_server_key",
        "provider": "okta",
        "description": "Get one public encryption key for access tokens.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "resource_server_key_id": _resource_server_key_id_prop(),
            },
            "required": ["auth_server_id", "resource_server_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_resource_server_key",
        "provider": "okta",
        "description": "Add a public RSA key that Okta uses to encrypt access tokens (POST /resourceservercredentials/keys).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "kid": {
                    "type": "string",
                    "description": "Key ID to publish with the key",
                },
                "kty": {"type": "string", "description": "Key type", "enum": ["RSA"]},
                "e": {
                    "type": "string",
                    "description": "RSA public exponent, base64url encoded",
                },
                "n": {
                    "type": "string",
                    "description": "RSA modulus, base64url encoded",
                },
                "use": {"type": "string", "description": "Key use", "enum": ["enc"]},
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["auth_server_id", "kty", "e", "n"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_resource_server_key",
        "provider": "okta",
        "description": "Delete an inactive access token encryption key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "resource_server_key_id": _resource_server_key_id_prop(),
            },
            "required": ["auth_server_id", "resource_server_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_resource_server_key",
        "provider": "okta",
        "description": "Make an access token encryption key the active one.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "resource_server_key_id": _resource_server_key_id_prop(),
            },
            "required": ["auth_server_id", "resource_server_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_resource_server_key",
        "provider": "okta",
        "description": "Deactivate an access token encryption key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auth_server_id": _auth_server_id_prop(),
                "resource_server_key_id": _resource_server_key_id_prop(),
            },
            "required": ["auth_server_id", "resource_server_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_providers",
        "provider": "okta",
        "description": "List identity providers. Secrets and private keys are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Match items whose name contains this text",
                },
                "type": {
                    "type": "string",
                    "description": "Only return IdPs of this type, such as SAML2 or OIDC",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_provider",
        "provider": "okta",
        "description": "Get one identity provider. Secrets and private keys are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_identity_provider",
        "provider": "okta",
        "description": "Create an identity provider (POST /idps). Returned secrets and private keys are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "IdP type, such as SAML2, OIDC, GOOGLE, or MICROSOFT",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "protocol": {
                    "type": "object",
                    "description": "Protocol endpoints, scopes, and client credentials, as in the Okta API docs",
                },
                "policy": {
                    "type": "object",
                    "description": "Account link, provisioning, and subject match policy, as in the Okta API docs",
                },
                "issuerMode": {
                    "type": "string",
                    "description": "Issuer URL style",
                    "enum": ["ORG_URL", "CUSTOM_URL", "DYNAMIC"],
                },
                "properties": {
                    "type": "object",
                    "description": "Extra IdP properties, such as additionalAmr or IdP-specific settings",
                },
            },
            "required": ["type", "name", "protocol"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_identity_provider",
        "provider": "okta",
        "description": "Update an identity provider (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "protocol": {
                    "type": "object",
                    "description": "Protocol endpoints, scopes, and client credentials, as in the Okta API docs",
                },
                "policy": {
                    "type": "object",
                    "description": "Account link, provisioning, and subject match policy, as in the Okta API docs",
                },
                "issuerMode": {
                    "type": "string",
                    "description": "Issuer URL style",
                    "enum": ["ORG_URL", "CUSTOM_URL", "DYNAMIC"],
                },
                "properties": {
                    "type": "object",
                    "description": "Extra IdP properties, such as additionalAmr or IdP-specific settings",
                },
            },
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_identity_provider",
        "provider": "okta",
        "description": "Delete an identity provider and its user links (DELETE /idps/{id}). Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_identity_provider",
        "provider": "okta",
        "description": "Turn on an identity provider so users can sign in through it again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_identity_provider",
        "provider": "okta",
        "description": "Deactivate an identity provider so users can no longer sign in through it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_provider_keys",
        "provider": "okta",
        "description": "List the X.509 trust certificates in the org's IdP key store.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_provider_key",
        "provider": "okta",
        "description": "Get one IdP trust certificate.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_key_id": _idp_key_id_prop()},
            "required": ["idp_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_identity_provider_key",
        "provider": "okta",
        "description": "Add an X.509 certificate to the IdP key store (POST /idps/credentials/keys).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "x5c": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Base64 DER X.509 certificate chain, leaf certificate first",
                }
            },
            "required": ["x5c"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_identity_provider_key",
        "provider": "okta",
        "description": "Replace an IdP trust certificate (PUT /idps/credentials/keys/{kid}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_key_id": _idp_key_id_prop(),
                "x5c": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Base64 DER X.509 certificate chain, leaf certificate first",
                },
            },
            "required": ["idp_key_id", "x5c"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_identity_provider_key",
        "provider": "okta",
        "description": "Delete an IdP trust certificate that no IdP uses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_key_id": _idp_key_id_prop()},
            "required": ["idp_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_provider_csrs",
        "provider": "okta",
        "description": "List the certificate signing requests for an IdP's signing key.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_provider_csr",
        "provider": "okta",
        "description": "Get one certificate signing request for an IdP.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop(), "idp_csr_id": _idp_csr_id_prop()},
            "required": ["idp_id", "idp_csr_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.generate_identity_provider_csr",
        "provider": "okta",
        "description": "Create a signing key pair and return its CSR for an IdP. The private key stays in Okta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "subject": {
                    "type": "object",
                    "description": "Certificate subject, such as countryName, organizationName, and commonName",
                },
                "subjectAltNames": {
                    "type": "object",
                    "description": "Subject alternative names, such as {dnsNames: [...]}",
                },
            },
            "required": ["idp_id", "subject"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_identity_provider_csr",
        "provider": "okta",
        "description": "Revoke a pending CSR and delete its key pair.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop(), "idp_csr_id": _idp_csr_id_prop()},
            "required": ["idp_id", "idp_csr_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.publish_identity_provider_csr",
        "provider": "okta",
        "description": "Upload the CA-signed certificate for an IdP CSR. Returns the new IdP signing key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "idp_csr_id": _idp_csr_id_prop(),
                "certificate": {
                    "type": "string",
                    "description": "PEM certificate your CA signed from this CSR, starting with -----BEGIN CERTIFICATE-----",
                },
            },
            "required": ["idp_id", "idp_csr_id", "certificate"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_provider_signing_keys",
        "provider": "okta",
        "description": "List the signing key credentials of an IdP.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_active_identity_provider_signing_keys",
        "provider": "okta",
        "description": "List the active signing key credential of an IdP.",
        "parameter_schema": {
            "type": "object",
            "properties": {"idp_id": _idp_id_prop()},
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_provider_signing_key",
        "provider": "okta",
        "description": "Get one signing key credential of an IdP.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "idp_signing_key_id": _idp_signing_key_id_prop(),
            },
            "required": ["idp_id", "idp_signing_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.generate_identity_provider_signing_key",
        "provider": "okta",
        "description": "Create an X.509 signing key for an IdP and return its public JWK. The private key stays in Okta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "validityYears": {
                    "type": "integer",
                    "description": "Years the certificate is valid, 2 to 10",
                    "minimum": 2,
                    "maximum": 10,
                },
            },
            "required": ["idp_id", "validityYears"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.clone_identity_provider_signing_key",
        "provider": "okta",
        "description": "Copy an IdP signing key to another IdP (POST /credentials/keys/{kid}/clone).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "idp_signing_key_id": _idp_signing_key_id_prop(),
                "targetIdpId": {
                    "type": "string",
                    "description": "ID of the IdP to copy the key to, from the list of identity providers",
                },
            },
            "required": ["idp_id", "idp_signing_key_id", "targetIdpId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_provider_users",
        "provider": "okta",
        "description": "List the Okta users linked to an identity provider.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "q": {
                    "type": "string",
                    "description": "Match items whose name contains this text",
                },
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["idp_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_provider_user",
        "provider": "okta",
        "description": "Get one user's link to an identity provider.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "idp_user_id": _idp_user_id_prop(),
            },
            "required": ["idp_id", "idp_user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.link_identity_provider_user",
        "provider": "okta",
        "description": "Link an Okta user to their account at an identity provider (POST /idps/{id}/users/{userId}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "user_id": _user_id_prop(),
                "externalId": {
                    "type": "string",
                    "description": "The user's unique ID at the identity provider",
                },
            },
            "required": ["idp_id", "user_id", "externalId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unlink_identity_provider_user",
        "provider": "okta",
        "description": "Remove a user's link to an identity provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "idp_id": _idp_id_prop(),
                "idp_user_id": _idp_user_id_prop(),
            },
            "required": ["idp_id", "idp_user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_identity_providers",
        "provider": "okta",
        "description": "List the identity providers a user is linked to. Secrets and private keys are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authenticators",
        "provider": "okta",
        "description": "List the org's authenticators, such as Okta Verify, phone, and WebAuthn.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authenticator",
        "provider": "okta",
        "description": "Get an authenticator's key, type, status and settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_id": _authenticator_id_prop()},
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authenticator",
        "provider": "okta",
        "description": "Add an authenticator to the org (POST /authenticators).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activate": {
                    "type": "boolean",
                    "description": "Activate the object right after it is created",
                },
                "key": {
                    "type": "string",
                    "description": "Authenticator key, such as okta_verify, phone_number, webauthn, or custom_app",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "settings": {
                    "type": "object",
                    "description": "Okta settings object for this object type, as in the Okta API docs",
                },
                "provider": {
                    "type": "object",
                    "description": "Provider configuration, such as the Duo or custom OTP settings",
                },
                "agreeToTerms": {
                    "type": "boolean",
                    "description": "Accept the provider's terms. Needed for some authenticators",
                },
            },
            "required": ["key", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authenticator",
        "provider": "okta",
        "description": "Update an authenticator (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "settings": {
                    "type": "object",
                    "description": "Okta settings object for this object type, as in the Okta API docs",
                },
                "provider": {
                    "type": "object",
                    "description": "Provider configuration, such as the Duo or custom OTP settings",
                },
            },
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_authenticator",
        "provider": "okta",
        "description": "Activate an authenticator so users can enroll it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_id": _authenticator_id_prop()},
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_authenticator",
        "provider": "okta",
        "description": "Deactivate an authenticator. Fails while a policy still requires it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_id": _authenticator_id_prop()},
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authenticator_methods",
        "provider": "okta",
        "description": "List the methods of an authenticator, such as push and TOTP for Okta Verify.",
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_id": _authenticator_id_prop()},
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authenticator_method",
        "provider": "okta",
        "description": "Get one method of an authenticator, such as sms or voice for phone, with its settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "method_type": {
                    "type": "string",
                    "description": "Method type, such as push, totp, sms, voice, or webauthn",
                },
            },
            "required": ["authenticator_id", "method_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_authenticator_method",
        "provider": "okta",
        "description": "Update an authenticator method's settings (GET then PUT).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "method_type": {
                    "type": "string",
                    "description": "Method type, such as push, totp, sms, voice, or webauthn",
                },
                "settings": {
                    "type": "object",
                    "description": "Okta settings object for this object type, as in the Okta API docs",
                },
            },
            "required": ["authenticator_id", "method_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_authenticator_method",
        "provider": "okta",
        "description": "Turn on a method of an authenticator so users can enroll and verify with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "method_type": {
                    "type": "string",
                    "description": "Method type, such as push, totp, sms, voice, or webauthn",
                },
            },
            "required": ["authenticator_id", "method_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_authenticator_method",
        "provider": "okta",
        "description": "Turn off a method of an authenticator. Users can no longer verify with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "method_type": {
                    "type": "string",
                    "description": "Method type, such as push, totp, sms, voice, or webauthn",
                },
            },
            "required": ["authenticator_id", "method_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_webauthn_rp_id_domain",
        "provider": "okta",
        "description": "Check that a custom WebAuthn relying party ID domain is set up correctly.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "method_type": {
                    "type": "string",
                    "description": "WebAuthn method type",
                    "enum": ["webauthn"],
                },
            },
            "required": ["authenticator_id", "method_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_webauthn_aaguids",
        "provider": "okta",
        "description": "List the WebAuthn authenticator models (AAGUIDs) allowed by a WebAuthn authenticator.",
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_id": _authenticator_id_prop()},
            "required": ["authenticator_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_webauthn_aaguid",
        "provider": "okta",
        "description": "Get an AAGUID's name, FIPS, hardware and platform traits, and attestation settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "aaguid": {
                    "type": "string",
                    "description": "AAGUID, picked from the list of AAGUIDs",
                },
            },
            "required": ["authenticator_id", "aaguid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_webauthn_aaguid",
        "provider": "okta",
        "description": "Allow a custom WebAuthn authenticator model by AAGUID (POST /aaguids).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "aaguid": {
                    "type": "string",
                    "description": "The authenticator model's AAGUID, as published by its vendor",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "attestationRootCertificates": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Vendor root certificates, as objects with an x5c value",
                },
                "authenticatorCharacteristics": {
                    "type": "object",
                    "description": "Model traits: fipsCompliant, hardwareProtected, platformAttached",
                },
            },
            "required": ["authenticator_id", "aaguid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_webauthn_aaguid",
        "provider": "okta",
        "description": "Replace a custom AAGUID entry (PUT /aaguids/{aaguid}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "aaguid": {
                    "type": "string",
                    "description": "AAGUID, picked from the list of AAGUIDs",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "attestationRootCertificates": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Vendor root certificates, as objects with an x5c value",
                },
                "authenticatorCharacteristics": {
                    "type": "object",
                    "description": "Model traits: fipsCompliant, hardwareProtected, platformAttached",
                },
            },
            "required": ["authenticator_id", "aaguid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_webauthn_aaguid",
        "provider": "okta",
        "description": "Change fields of a custom AAGUID entry (PATCH /aaguids/{aaguid}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "aaguid": {
                    "type": "string",
                    "description": "AAGUID, picked from the list of AAGUIDs",
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "attestationRootCertificates": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Vendor root certificates, as objects with an x5c value",
                },
                "authenticatorCharacteristics": {
                    "type": "object",
                    "description": "Model traits: fipsCompliant, hardwareProtected, platformAttached",
                },
            },
            "required": ["authenticator_id", "aaguid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_webauthn_aaguid",
        "provider": "okta",
        "description": "Remove a custom AAGUID entry.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_id": _authenticator_id_prop(),
                "aaguid": {
                    "type": "string",
                    "description": "AAGUID, picked from the list of AAGUIDs",
                },
            },
            "required": ["authenticator_id", "aaguid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_devices",
        "provider": "okta",
        "description": "List registered devices. Supports an Okta search expression.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": {
                    "type": "string",
                    "description": 'Okta search expression, such as status eq "ACTIVE"',
                },
                "expand": {
                    "type": "string",
                    "description": "Pass user or userSummary to embed device users",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device",
        "provider": "okta",
        "description": "Get a device's profile, platform, status and resource links.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_device",
        "provider": "okta",
        "description": "Delete a DEACTIVATED device (DELETE /devices/{id}). Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_device",
        "provider": "okta",
        "description": "Set a device's status to ACTIVE so it can be linked to users again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_device",
        "provider": "okta",
        "description": "Deactivate a device. Its device-bound credentials stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.suspend_device",
        "provider": "okta",
        "description": "Suspend an active device so it cannot be used to sign in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unsuspend_device",
        "provider": "okta",
        "description": "Restore a suspended device to ACTIVE.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_users",
        "provider": "okta",
        "description": "List the users who use a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_assurance_policies",
        "provider": "okta",
        "description": "List device assurance rules such as minimum OS version, disk encryption and screen lock.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_assurance_policy",
        "provider": "okta",
        "description": "Get a device assurance policy's platform and required device checks.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_assurance_id": _device_assurance_id_prop()},
            "required": ["device_assurance_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_device_assurance_policy",
        "provider": "okta",
        "description": "Define the OS version, encryption and lock checks a device must pass. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Display name of the object"},
                "platform": {
                    "type": "string",
                    "description": "Device platform",
                    "enum": ["ANDROID", "CHROMEOS", "IOS", "MACOS", "WINDOWS"],
                },
                "osVersion": {
                    "type": "object",
                    "description": 'Minimum OS version, such as {minimum: "14.0"}',
                },
                "diskEncryptionType": {
                    "type": "object",
                    "description": "Required disk encryption, such as {include: [ALL_INTERNAL_VOLUMES]}",
                },
                "screenLockType": {
                    "type": "object",
                    "description": "Required screen lock, such as {include: [BIOMETRIC]}",
                },
                "jailbreak": {
                    "type": "boolean",
                    "description": "Treat jailbroken or rooted devices as not compliant",
                },
                "secureHardwarePresent": {
                    "type": "boolean",
                    "description": "Require secure hardware, such as a TPM or Secure Enclave",
                },
                "thirdPartySignalProviders": {
                    "type": "object",
                    "description": "Signals from third-party providers, such as Chrome Device Trust",
                },
                "gracePeriod": {
                    "type": "object",
                    "description": "Grace period before non-compliant devices are blocked",
                },
                "displayRemediationMode": {
                    "type": "string",
                    "description": "Show remediation steps to users",
                    "enum": ["HIDE", "SHOW"],
                },
            },
            "required": ["name", "platform"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_device_assurance_policy",
        "provider": "okta",
        "description": "Update a device assurance policy (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_assurance_id": _device_assurance_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "platform": {
                    "type": "string",
                    "description": "Device platform",
                    "enum": ["ANDROID", "CHROMEOS", "IOS", "MACOS", "WINDOWS"],
                },
                "osVersion": {
                    "type": "object",
                    "description": 'Minimum OS version, such as {minimum: "14.0"}',
                },
                "diskEncryptionType": {
                    "type": "object",
                    "description": "Required disk encryption, such as {include: [ALL_INTERNAL_VOLUMES]}",
                },
                "screenLockType": {
                    "type": "object",
                    "description": "Required screen lock, such as {include: [BIOMETRIC]}",
                },
                "jailbreak": {
                    "type": "boolean",
                    "description": "Treat jailbroken or rooted devices as not compliant",
                },
                "secureHardwarePresent": {
                    "type": "boolean",
                    "description": "Require secure hardware, such as a TPM or Secure Enclave",
                },
                "thirdPartySignalProviders": {
                    "type": "object",
                    "description": "Signals from third-party providers, such as Chrome Device Trust",
                },
                "gracePeriod": {
                    "type": "object",
                    "description": "Grace period before non-compliant devices are blocked",
                },
                "displayRemediationMode": {
                    "type": "string",
                    "description": "Show remediation steps to users",
                    "enum": ["HIDE", "SHOW"],
                },
            },
            "required": ["device_assurance_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_device_assurance_policy",
        "provider": "okta",
        "description": "Delete a device assurance policy that no policy rule uses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_assurance_id": _device_assurance_id_prop()},
            "required": ["device_assurance_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_integrations",
        "provider": "okta",
        "description": "List device integrations, such as endpoint management or Chrome Device Trust.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_integration",
        "provider": "okta",
        "description": "Get a device integration's name, platform, status and settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_integration_id": _device_integration_id_prop()},
            "required": ["device_integration_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_device_integration",
        "provider": "okta",
        "description": "Turn on a device integration so its device signals reach Okta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_integration_id": _device_integration_id_prop()},
            "required": ["device_integration_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_device_integration",
        "provider": "okta",
        "description": "Turn off a device integration. Okta stops using its device signals.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"device_integration_id": _device_integration_id_prop()},
            "required": ["device_integration_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_types",
        "provider": "okta",
        "description": "List user types with their names and the profile schema each one uses.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_type",
        "provider": "okta",
        "description": "Get a user type's name, display name and schema link.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_type_id": _user_type_id_prop()},
            "required": ["user_type_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_user_type",
        "provider": "okta",
        "description": "Create a user type with its own profile schema (POST /meta/types/user).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "API name of the user type, such as contractor",
                },
                "displayName": {
                    "type": "string",
                    "description": "Name of the user type shown in the Admin Console",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["name", "displayName"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_user_type",
        "provider": "okta",
        "description": "Change a user type's display name or description (POST /meta/types/user/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_type_id": _user_type_id_prop(),
                "displayName": {
                    "type": "string",
                    "description": "Name of the user type shown in the Admin Console",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["user_type_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_user_type",
        "provider": "okta",
        "description": "Replace a user type (PUT /meta/types/user/{id}). The name cannot change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_type_id": _user_type_id_prop(),
                "name": {
                    "type": "string",
                    "description": "API name of the user type, such as contractor",
                },
                "displayName": {
                    "type": "string",
                    "description": "Name of the user type shown in the Admin Console",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["user_type_id", "name", "displayName", "description"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_user_type",
        "provider": "okta",
        "description": "Delete a user type that no user has (DELETE /meta/types/user/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_type_id": _user_type_id_prop()},
            "required": ["user_type_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_schema",
        "provider": "okta",
        "description": "Get a user profile schema, including custom attributes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schema_id": {
                    "type": "string",
                    "description": "User schema ID, default for the default user type or from a user type's schema link",
                }
            },
            "required": ["schema_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_user_schema",
        "provider": "okta",
        "description": "Add, change or remove user profile attributes. Set an attribute to null to remove it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schema_id": {
                    "type": "string",
                    "description": "User schema ID, default for the default user type or from a user type's schema link",
                },
                "definitions": {
                    "type": "object",
                    "description": "Schema definitions to add or change, under custom or base properties",
                },
            },
            "required": ["schema_id", "definitions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_group_schema",
        "provider": "okta",
        "description": "Get the group profile schema with base and custom attributes.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_group_schema",
        "provider": "okta",
        "description": "Add, change, or remove group profile attributes (POST /meta/schemas/group/default).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "definitions": {
                    "type": "object",
                    "description": "Schema definitions to add or change, under custom or base properties",
                }
            },
            "required": ["definitions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_user_schema",
        "provider": "okta",
        "description": "Get the app user profile schema of an application.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_application_user_schema",
        "provider": "okta",
        "description": "Add, change, or remove app user profile attributes (POST /meta/schemas/apps/{id}/default).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "definitions": {
                    "type": "object",
                    "description": "Schema definitions to add or change, under custom or base properties",
                },
            },
            "required": ["app_id", "definitions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_log_stream_schemas",
        "provider": "okta",
        "description": "List the settings schemas of every log stream type.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_log_stream_schema",
        "provider": "okta",
        "description": "Get the settings schema of one log stream type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_stream_type": {
                    "type": "string",
                    "description": "Log stream type",
                    "enum": ["aws_eventbridge", "splunk_cloud_logstreaming"],
                }
            },
            "required": ["log_stream_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_ui_schemas",
        "provider": "okta",
        "description": "List the UI schemas used by profile enrollment forms.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_ui_schema",
        "provider": "okta",
        "description": "Get the layout of a sign-up or profile form, with its elements and labels.",
        "parameter_schema": {
            "type": "object",
            "properties": {"ui_schema_id": _ui_schema_id_prop()},
            "required": ["ui_schema_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_ui_schema",
        "provider": "okta",
        "description": "Create a UI schema for a profile enrollment form (POST /meta/uischemas).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uiSchema": {
                    "type": "object",
                    "description": "UI schema with buttonLabel, label, type, and elements, as in the Okta API docs",
                }
            },
            "required": ["uiSchema"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_ui_schema",
        "provider": "okta",
        "description": "Replace the full layout of a sign-up or profile form.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ui_schema_id": _ui_schema_id_prop(),
                "uiSchema": {
                    "type": "object",
                    "description": "UI schema with buttonLabel, label, type, and elements, as in the Okta API docs",
                },
            },
            "required": ["ui_schema_id", "uiSchema"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_ui_schema",
        "provider": "okta",
        "description": "Delete a sign-up or profile form layout.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"ui_schema_id": _ui_schema_id_prop()},
            "required": ["ui_schema_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_profile_mappings",
        "provider": "okta",
        "description": "List profile mappings between Okta and apps or identity providers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sourceId": {
                    "type": "string",
                    "description": "Only mappings from this app, IdP, or user type ID",
                },
                "targetId": {
                    "type": "string",
                    "description": "Only mappings to this app, IdP, or user type ID",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_profile_mapping",
        "provider": "okta",
        "description": "Get one profile mapping with its property expressions.",
        "parameter_schema": {
            "type": "object",
            "properties": {"profile_mapping_id": _profile_mapping_id_prop()},
            "required": ["profile_mapping_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_profile_mapping",
        "provider": "okta",
        "description": "Change the property expressions of a profile mapping. Set a property to null to unmap it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_mapping_id": _profile_mapping_id_prop(),
                "properties": {
                    "type": "object",
                    "description": "Target properties to map, each {expression, pushStatus}",
                },
            },
            "required": ["profile_mapping_id", "properties"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_linked_object_definitions",
        "provider": "okta",
        "description": "List the linked object relationships defined in the org, such as manager and subordinate.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_linked_object_definition",
        "provider": "okta",
        "description": "Get the primary and associated names and titles of a linked object relationship.",
        "parameter_schema": {
            "type": "object",
            "properties": {"linked_object_name": _linked_object_name_prop()},
            "required": ["linked_object_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_linked_object_definition",
        "provider": "okta",
        "description": "Define a new user relationship, such as manager and subordinate (POST /linkedObjects).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "primary": {
                    "type": "object",
                    "description": "Primary side: name, title, description, and type USER",
                },
                "associated": {
                    "type": "object",
                    "description": "Associated side: name, title, description, and type USER",
                },
            },
            "required": ["primary", "associated"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_linked_object_definition",
        "provider": "okta",
        "description": "Delete a relationship definition and every link that uses it. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"linked_object_name": _linked_object_name_prop()},
            "required": ["linked_object_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_inline_hooks",
        "provider": "okta",
        "description": "List inline hooks. Hook auth secrets, client secrets, and header values are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Only return hooks of this type, such as com.okta.import.transform",
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_inline_hook",
        "provider": "okta",
        "description": "Get one inline hook. Hook auth secrets, client secrets, and header values are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"inline_hook_id": _inline_hook_id_prop()},
            "required": ["inline_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_inline_hook",
        "provider": "okta",
        "description": "Create an inline hook that Okta calls during a flow (POST /inlineHooks).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Display name of the object"},
                "type": {
                    "type": "string",
                    "description": "Inline hook type, such as com.okta.oauth2.tokens.transform or com.okta.import.transform",
                },
                "version": {
                    "type": "string",
                    "description": "Inline hook version, 1.0.0",
                },
                "channel": {
                    "type": "object",
                    "description": "Endpoint config: type HTTP or OAUTH, version, and config with uri and auth, as in Okta docs",
                },
            },
            "required": ["name", "type", "version", "channel"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_inline_hook",
        "provider": "okta",
        "description": "Change fields of an inline hook (POST /inlineHooks/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inline_hook_id": _inline_hook_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "version": {
                    "type": "string",
                    "description": "Inline hook version, 1.0.0",
                },
                "channel": {
                    "type": "object",
                    "description": "Endpoint config: type HTTP or OAUTH, version, and config with uri and auth, as in Okta docs",
                },
            },
            "required": ["inline_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_inline_hook",
        "provider": "okta",
        "description": "Replace an inline hook's name, version and channel. Fields left out are cleared.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inline_hook_id": _inline_hook_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "type": {
                    "type": "string",
                    "description": "Inline hook type, such as com.okta.oauth2.tokens.transform or com.okta.import.transform",
                },
                "version": {
                    "type": "string",
                    "description": "Inline hook version, 1.0.0",
                },
                "channel": {
                    "type": "object",
                    "description": "Endpoint config: type HTTP or OAUTH, version, and config with uri and auth, as in Okta docs",
                },
            },
            "required": ["inline_hook_id", "name", "type", "version", "channel"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_inline_hook",
        "provider": "okta",
        "description": "Delete an inline hook. It must be INACTIVE first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"inline_hook_id": _inline_hook_id_prop()},
            "required": ["inline_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_inline_hook",
        "provider": "okta",
        "description": "Turn on an inline hook so Okta calls its endpoint during the flow it serves.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"inline_hook_id": _inline_hook_id_prop()},
            "required": ["inline_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_inline_hook",
        "provider": "okta",
        "description": "Stop Okta calling an inline hook endpoint. Flows run without it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"inline_hook_id": _inline_hook_id_prop()},
            "required": ["inline_hook_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.execute_inline_hook",
        "provider": "okta",
        "description": "Send a test payload to an inline hook endpoint and return the endpoint's reply.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inline_hook_id": _inline_hook_id_prop(),
                "payload": {
                    "type": "object",
                    "description": "Sample request body Okta would send for this hook type",
                },
            },
            "required": ["inline_hook_id", "payload"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_log_streams",
        "provider": "okta",
        "description": "List log streams. Splunk tokens are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'Okta filter expression, such as type eq "aws_eventbridge"',
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_log_stream",
        "provider": "okta",
        "description": "Get one log stream. Splunk tokens are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"log_stream_id": _log_stream_id_prop()},
            "required": ["log_stream_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_log_stream",
        "provider": "okta",
        "description": "Stream the System Log to AWS EventBridge or Splunk Cloud (POST /logStreams).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Log stream type",
                    "enum": ["aws_eventbridge", "splunk_cloud_logstreaming"],
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "settings": {
                    "type": "object",
                    "description": "Destination settings for the type, such as accountId, region, or host and token",
                },
            },
            "required": ["type", "name", "settings"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_log_stream",
        "provider": "okta",
        "description": "Replace a log stream's name and destination settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_stream_id": _log_stream_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Log stream type",
                    "enum": ["aws_eventbridge", "splunk_cloud_logstreaming"],
                },
                "name": {"type": "string", "description": "Display name of the object"},
                "settings": {
                    "type": "object",
                    "description": "Destination settings for the type, such as accountId, region, or host and token",
                },
            },
            "required": ["log_stream_id", "type", "name", "settings"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_log_stream",
        "provider": "okta",
        "description": "Delete a log stream. Okta stops sending System Log events to that destination.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"log_stream_id": _log_stream_id_prop()},
            "required": ["log_stream_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_log_stream",
        "provider": "okta",
        "description": "Turn on a log stream so System Log events start flowing to its destination.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"log_stream_id": _log_stream_id_prop()},
            "required": ["log_stream_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_log_stream",
        "provider": "okta",
        "description": "Pause a log stream. Events are not sent while it is inactive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"log_stream_id": _log_stream_id_prop()},
            "required": ["log_stream_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_hook_keys",
        "provider": "okta",
        "description": "List the key pairs used to sign inline hook OAuth calls. Private keys are never returned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_hook_key",
        "provider": "okta",
        "description": "Get one hook key's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {"hook_key_id": _hook_key_id_prop()},
            "required": ["hook_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_hook_public_key",
        "provider": "okta",
        "description": "Get the public JWK a hook endpoint uses to verify Okta's signed requests.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_id": {
                    "type": "string",
                    "description": "Public key ID (keyId) from the hook key's metadata",
                }
            },
            "required": ["key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_hook_key",
        "provider": "okta",
        "description": "Create a key pair for inline hook OAuth calls (POST /hook-keys). Okta keeps the private key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Display name of the object"}
            },
            "required": ["name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_hook_key",
        "provider": "okta",
        "description": "Change a hook key's name. The key material stays the same.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hook_key_id": _hook_key_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
            },
            "required": ["hook_key_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_hook_key",
        "provider": "okta",
        "description": "Delete a hook key that no inline hook uses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"hook_key_id": _hook_key_id_prop()},
            "required": ["hook_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_custom_roles",
        "provider": "okta",
        "description": "List custom admin roles with labels and descriptions. Built-in roles are not included.",
        "parameter_schema": {"type": "object", "properties": {"after": _AFTER_PROP}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_custom_role",
        "provider": "okta",
        "description": "Get a custom admin role's label, description and links to its permissions.",
        "parameter_schema": {
            "type": "object",
            "properties": {"custom_role_id": _custom_role_id_prop()},
            "required": ["custom_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_custom_role",
        "provider": "okta",
        "description": "Create a custom admin role from a list of permissions (POST /iam/roles).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "Unique name of the role"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Okta permissions, such as okta.users.read",
                },
            },
            "required": ["label", "description", "permissions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_custom_role",
        "provider": "okta",
        "description": "Rename a custom role or change its description (PUT /iam/roles/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_role_id": _custom_role_id_prop(),
                "label": {"type": "string", "description": "Unique name of the role"},
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["custom_role_id", "label", "description"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_custom_role",
        "provider": "okta",
        "description": "Delete a custom admin role that has no bindings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"custom_role_id": _custom_role_id_prop()},
            "required": ["custom_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_custom_role_permissions",
        "provider": "okta",
        "description": "List the permission names, such as okta.users.read, that a custom role grants.",
        "parameter_schema": {
            "type": "object",
            "properties": {"custom_role_id": _custom_role_id_prop()},
            "required": ["custom_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_custom_role_permission",
        "provider": "okta",
        "description": "Get one permission of a custom role with its attribute conditions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_role_id": _custom_role_id_prop(),
                "permission_type": {
                    "type": "string",
                    "description": "Okta permission, such as okta.users.read or okta.groups.manage",
                },
            },
            "required": ["custom_role_id", "permission_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_custom_role_permission",
        "provider": "okta",
        "description": "Grant an extra permission, such as okta.users.manage, to a custom role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_role_id": _custom_role_id_prop(),
                "permission_type": {
                    "type": "string",
                    "description": "Okta permission, such as okta.users.read or okta.groups.manage",
                },
                "conditions": {
                    "type": "object",
                    "description": "Attribute conditions that narrow the permission, as in the Okta API docs",
                },
            },
            "required": ["custom_role_id", "permission_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_custom_role_permission",
        "provider": "okta",
        "description": "Replace the attribute conditions that limit a custom role permission.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_role_id": _custom_role_id_prop(),
                "permission_type": {
                    "type": "string",
                    "description": "Okta permission, such as okta.users.read or okta.groups.manage",
                },
                "conditions": {
                    "type": "object",
                    "description": "Attribute conditions that narrow the permission, as in the Okta API docs",
                },
            },
            "required": ["custom_role_id", "permission_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_custom_role_permission",
        "provider": "okta",
        "description": "Take a permission away from a custom role. Admins with the role lose it at once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_role_id": _custom_role_id_prop(),
                "permission_type": {
                    "type": "string",
                    "description": "Okta permission, such as okta.users.read or okta.groups.manage",
                },
            },
            "required": ["custom_role_id", "permission_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_resource_sets",
        "provider": "okta",
        "description": "List resource sets used to scope custom admin roles.",
        "parameter_schema": {"type": "object", "properties": {"after": _AFTER_PROP}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_resource_set",
        "provider": "okta",
        "description": "Get a resource set's label, description and links to its resources and bindings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"resource_set_id": _resource_set_id_prop()},
            "required": ["resource_set_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_resource_set",
        "provider": "okta",
        "description": "Create a resource set from resource ORNs or URLs (POST /iam/resource-sets).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label": {
                    "type": "string",
                    "description": "Unique name of the resource set",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
                "resources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Resource ORNs or Okta API URLs, such as a group's URL",
                },
            },
            "required": ["label", "description", "resources"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_resource_set",
        "provider": "okta",
        "description": "Rename a resource set or change its description (PUT /iam/resource-sets/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "label": {
                    "type": "string",
                    "description": "Unique name of the resource set",
                },
                "description": {
                    "type": "string",
                    "description": "Free-text description",
                },
            },
            "required": ["resource_set_id", "label", "description"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_resource_set",
        "provider": "okta",
        "description": "Delete a resource set that has no bindings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"resource_set_id": _resource_set_id_prop()},
            "required": ["resource_set_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_resource_set_resources",
        "provider": "okta",
        "description": "List the ORNs or URLs of the resources a resource set covers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "after": _AFTER_PROP,
            },
            "required": ["resource_set_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_resource_set_resource",
        "provider": "okta",
        "description": "Get one resource of a resource set with its ORN and conditions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "resource_id": _resource_id_prop(),
            },
            "required": ["resource_set_id", "resource_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_resource_set_resource",
        "provider": "okta",
        "description": "Add one resource with conditions to a resource set. Use add_resource_set_resources without.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "resourceOrnOrUrl": {
                    "type": "string",
                    "description": "Resource ORN or Okta API URL to add",
                },
                "conditions": {
                    "type": "object",
                    "description": "Attribute conditions that narrow the permission, as in the Okta API docs",
                },
            },
            "required": ["resource_set_id", "resourceOrnOrUrl", "conditions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_resource_set_resources",
        "provider": "okta",
        "description": "Add several resources, by ORN or URL and without conditions, to a resource set.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "additions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Resource ORNs or Okta API URLs to add",
                },
            },
            "required": ["resource_set_id", "additions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_resource_set_resource",
        "provider": "okta",
        "description": "Replace the attribute conditions on one resource of a resource set.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "resource_id": _resource_id_prop(),
                "conditions": {
                    "type": "object",
                    "description": "Attribute conditions that narrow the permission, as in the Okta API docs",
                },
            },
            "required": ["resource_set_id", "resource_id", "conditions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_resource_set_resource",
        "provider": "okta",
        "description": "Take a resource out of a resource set. Admins bound to the set lose access to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "resource_id": _resource_id_prop(),
            },
            "required": ["resource_set_id", "resource_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_resource_set_bindings",
        "provider": "okta",
        "description": "List the custom roles bound to a resource set.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "after": _AFTER_PROP,
            },
            "required": ["resource_set_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_resource_set_binding",
        "provider": "okta",
        "description": "Get the role a resource set is bound to and links to its members.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
            },
            "required": ["resource_set_id", "binding_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_resource_set_binding",
        "provider": "okta",
        "description": "Grant a custom role over a resource set to users or groups (POST /bindings).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "role": {
                    "type": "string",
                    "description": "Custom role ID, from the list of custom roles",
                },
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Okta API URLs of the users or groups to bind",
                },
            },
            "required": ["resource_set_id", "role", "members"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_resource_set_binding",
        "provider": "okta",
        "description": "Delete a role binding. Its members lose the admin rights it gave.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
            },
            "required": ["resource_set_id", "binding_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_resource_set_binding_members",
        "provider": "okta",
        "description": "List the users and groups in a role binding.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
                "after": _AFTER_PROP,
            },
            "required": ["resource_set_id", "binding_role_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_resource_set_binding_member",
        "provider": "okta",
        "description": "Get the user or group that a role binding member points to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
                "member_id": _member_id_prop(),
            },
            "required": ["resource_set_id", "binding_role_id", "member_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_resource_set_binding_members",
        "provider": "okta",
        "description": "Add users or groups to a role binding (PATCH /members). Grants them admin rights.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
                "additions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Okta API URLs of the users or groups to add",
                },
            },
            "required": ["resource_set_id", "binding_role_id", "additions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_resource_set_binding_member",
        "provider": "okta",
        "description": "Remove a member from a role binding.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_set_id": _resource_set_id_prop(),
                "binding_role_id": _binding_role_id_prop(),
                "member_id": _member_id_prop(),
            },
            "required": ["resource_set_id", "binding_role_id", "member_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_features",
        "provider": "okta",
        "description": "List the self-service features of the org and whether each is enabled.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_feature",
        "provider": "okta",
        "description": "Get a feature's name, stage (EA or BETA), status and type.",
        "parameter_schema": {
            "type": "object",
            "properties": {"feature_id": _feature_id_prop()},
            "required": ["feature_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_feature_dependencies",
        "provider": "okta",
        "description": "List the features this feature needs.",
        "parameter_schema": {
            "type": "object",
            "properties": {"feature_id": _feature_id_prop()},
            "required": ["feature_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_feature_dependents",
        "provider": "okta",
        "description": "List the features that need this feature.",
        "parameter_schema": {
            "type": "object",
            "properties": {"feature_id": _feature_id_prop()},
            "required": ["feature_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_feature_lifecycle",
        "provider": "okta",
        "description": "Enable or disable a feature (POST /features/{id}/{lifecycle}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_id": _feature_id_prop(),
                "lifecycle": {
                    "type": "string",
                    "description": "Change to make",
                    "enum": ["ENABLE", "DISABLE"],
                },
                "mode": {
                    "type": "string",
                    "description": "Pass force to also change dependent or required features",
                    "enum": ["force"],
                },
            },
            "required": ["feature_id", "lifecycle"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_behavior_rules",
        "provider": "okta",
        "description": "List behavior detection rules, such as new device or new location.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_behavior_rule",
        "provider": "okta",
        "description": "Get a behavior detection rule's type, settings and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"behavior_id": _behavior_id_prop()},
            "required": ["behavior_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_behavior_rule",
        "provider": "okta",
        "description": "Add a behavior detection rule, such as new device or new geo-location. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Display name of the object"},
                "type": {
                    "type": "string",
                    "description": "Behavior type",
                    "enum": [
                        "ANOMALOUS_LOCATION",
                        "ANOMALOUS_DEVICE",
                        "ANOMALOUS_IP",
                        "VELOCITY",
                    ],
                },
                "settings": {
                    "type": "object",
                    "description": "Detection settings, such as maxEventsUsedForEvaluation or velocityKph",
                },
            },
            "required": ["name", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_behavior_rule",
        "provider": "okta",
        "description": "Update a behavior detection rule (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "behavior_id": _behavior_id_prop(),
                "name": {"type": "string", "description": "Display name of the object"},
                "settings": {
                    "type": "object",
                    "description": "Detection settings, such as maxEventsUsedForEvaluation or velocityKph",
                },
            },
            "required": ["behavior_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_behavior_rule",
        "provider": "okta",
        "description": "Delete a behavior detection rule. Policies that use it stop matching on it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"behavior_id": _behavior_id_prop()},
            "required": ["behavior_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_behavior_rule",
        "provider": "okta",
        "description": "Turn on a behavior detection rule so policies can match on it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"behavior_id": _behavior_id_prop()},
            "required": ["behavior_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_behavior_rule",
        "provider": "okta",
        "description": "Turn off a behavior detection rule. Policies stop matching on it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"behavior_id": _behavior_id_prop()},
            "required": ["behavior_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_threat_insight_configuration",
        "provider": "okta",
        "description": "Get the ThreatInsight setting: what Okta does with sign-ins from suspicious IPs.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_threat_insight_configuration",
        "provider": "okta",
        "description": "Change how ThreatInsight handles suspicious IPs (POST /threats/configuration).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "What to do with suspicious IPs",
                    "enum": ["none", "audit", "block"],
                },
                "excludeZones": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Network zone IDs to exempt, from the list of network zones",
                },
            },
            "required": ["action"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_api_token",
        "provider": "okta",
        "description": "Set the name and network restriction of an API token (PUT /api-tokens/{id}).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_token_id": _api_token_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Token name, as shown in the API token list",
                },
                "network": {
                    "type": "object",
                    "description": "Network condition: connection ANYWHERE or ZONE, with include/exclude zone IDs",
                },
                "userId": {
                    "type": "string",
                    "description": "ID of the user who owns the token, from the token's userId",
                },
            },
            "required": ["api_token_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.search_applications",
        "provider": "okta",
        "description": "Search apps by name, status, type, or governance label.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Match apps whose label or name starts with this text",
                },
                "status": {
                    "type": "string",
                    "description": "Only return apps with this status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "types": {
                    "type": "string",
                    "description": "Comma-separated app types to include, such as SAML_2_0 or OIDC",
                },
                "labels": {
                    "type": "string",
                    "description": "Comma-separated governance label names to filter on",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_types",
        "provider": "okta",
        "description": "List the app types in use in the org with an instance count for each.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_provisioning_connection",
        "provider": "okta",
        "description": "Get the app's default provisioning connection (auth scheme and status).",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_provisioning_connection",
        "provider": "okta",
        "description": "Set the app's provisioning connection, with a token or OAuth profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "activate": {
                    "type": "boolean",
                    "description": "Activate the connection right after it is saved",
                },
                "profile": {
                    "type": "object",
                    "description": "Connection profile: authScheme TOKEN with token, or OAUTH2 with clientId",
                },
                "baseUrl": {
                    "type": "string",
                    "description": "Base URL of the target app, used only by Zscaler 2.0",
                },
            },
            "required": ["app_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_provisioning_connection_jwks",
        "provider": "okta",
        "description": "Get the public JWKS Okta uses to sign provisioning requests to the app.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_provisioning_connection",
        "provider": "okta",
        "description": "Activate the app's default provisioning connection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_provisioning_connection",
        "provider": "okta",
        "description": "Deactivate the app's default provisioning connection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_cross_app_access_connections",
        "provider": "okta",
        "description": "List Cross App Access connections where the app requests or serves access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "status": {
                    "type": "string",
                    "description": "Only return connections with this status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "requestingAppId": {
                    "type": "string",
                    "description": "Only connections from this requesting app ID, from the app list",
                },
                "resourceAppId": {
                    "type": "string",
                    "description": "Only connections to this resource app ID, from the app list",
                },
                "activeAppsOnly": {
                    "type": "string",
                    "description": "Pass true to only include connections between active apps",
                    "enum": ["true", "false"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_cross_app_access_connection",
        "provider": "okta",
        "description": "Let one app request access tokens for another app (POST /apps/{id}/cwo/connections).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "requestingAppInstanceId": {
                    "type": "string",
                    "description": "App ID of the requesting app, from the app list",
                },
                "resourceAppInstanceId": {
                    "type": "string",
                    "description": "App ID of the resource app, from the app list",
                },
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["app_id", "requestingAppInstanceId", "resourceAppInstanceId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_cross_app_access_connection",
        "provider": "okta",
        "description": "Get a Cross App Access connection's requesting app, resource app and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "cwo_connection_id": _cwo_connection_id_prop(),
            },
            "required": ["app_id", "cwo_connection_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_cross_app_access_connection",
        "provider": "okta",
        "description": "Turn a Cross App Access connection on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "cwo_connection_id": _cwo_connection_id_prop(),
                "status": {
                    "type": "string",
                    "description": "New status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["app_id", "cwo_connection_id", "status"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_cross_app_access_connection",
        "provider": "okta",
        "description": "Delete a Cross App Access connection. The requesting app loses access to the resource app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "cwo_connection_id": _cwo_connection_id_prop(),
            },
            "required": ["app_id", "cwo_connection_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_features",
        "provider": "okta",
        "description": "List the app's provisioning features, such as USER_PROVISIONING, and their status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_feature",
        "provider": "okta",
        "description": "Get one app feature with its capabilities.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "feature_name": _feature_name_prop(),
            },
            "required": ["app_id", "feature_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_application_feature",
        "provider": "okta",
        "description": "Replace an app feature's settings, such as create, update, or deactivate users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "feature_name": _feature_name_prop(),
                "capabilities": {
                    "type": "object",
                    "description": "Feature capabilities object, such as create, update, and importRules",
                },
            },
            "required": ["app_id", "feature_name", "capabilities"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.grant_application_scope",
        "provider": "okta",
        "description": "Grant an app consent to an Okta API scope (POST /apps/{id}/grants).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "issuer": {
                    "type": "string",
                    "description": "Org authorization server issuer URL, such as https://acme.okta.com",
                },
                "scopeId": {
                    "type": "string",
                    "description": "Okta scope to grant, such as okta.users.read",
                },
            },
            "required": ["app_id", "issuer", "scopeId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_grant",
        "provider": "okta",
        "description": "Get one scope grant of an app.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_grant_id": _app_grant_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass scope to embed the scope object",
                    "enum": ["scope"],
                },
            },
            "required": ["app_id", "app_grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_application_grant",
        "provider": "okta",
        "description": "Revoke one scope grant of an app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_grant_id": _app_grant_id_prop(),
            },
            "required": ["app_id", "app_grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.patch_application_group",
        "provider": "okta",
        "description": "Change an app group assignment with JSON Patch operations, such as its priority.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_id": _group_id_prop(),
                "operations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "JSON Patch operations, each with op, path, and value, such as /priority",
                },
            },
            "required": ["app_id", "group_id", "operations"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_interclient_allowed_apps",
        "provider": "okta",
        "description": "List apps allowed to exchange tokens for this target app.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.allow_interclient_app",
        "provider": "okta",
        "description": "Allow another app to exchange tokens for this target app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "id": {
                    "type": "string",
                    "description": "App ID of the app to allow, from the app list",
                },
            },
            "required": ["app_id", "id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_interclient_allowed_app",
        "provider": "okta",
        "description": "Stop an app from exchanging tokens for this target app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "allowed_app_id": _allowed_app_id_prop(),
            },
            "required": ["app_id", "allowed_app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_interclient_target_apps",
        "provider": "okta",
        "description": "List target apps this app is allowed to exchange tokens for.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_application_policy",
        "provider": "okta",
        "description": "Assign an app sign-in (ACCESS_POLICY) policy to the app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "policy_id": _policy_id_prop()},
            "required": ["app_id", "policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_csrs",
        "provider": "okta",
        "description": "List certificate signing requests for the app's signing keys.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.generate_application_csr",
        "provider": "okta",
        "description": "Generate a key pair and a CSR for the app; Okta keeps the private key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "subject": {
                    "type": "object",
                    "description": "Subject fields, such as countryName, organizationName, and commonName",
                },
                "subjectAltNames": {
                    "type": "object",
                    "description": "Subject alternative names, such as dnsNames",
                },
            },
            "required": ["app_id", "subject"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_csr",
        "provider": "okta",
        "description": "Get one app certificate signing request.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "app_csr_id": _app_csr_id_prop()},
            "required": ["app_id", "app_csr_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_application_csr",
        "provider": "okta",
        "description": "Revoke an app certificate signing request and drop its key pair.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "app_csr_id": _app_csr_id_prop()},
            "required": ["app_id", "app_csr_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.publish_application_csr",
        "provider": "okta",
        "description": "Upload the CA-signed certificate for an app CSR. Returns the new app signing key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_csr_id": _app_csr_id_prop(),
                "certificate": {
                    "type": "string",
                    "description": "PEM certificate your CA signed from this CSR, starting with -----BEGIN CERTIFICATE-----",
                },
            },
            "required": ["app_id", "app_csr_id", "certificate"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_keys",
        "provider": "okta",
        "description": "List the app's signing key credentials (public X.509 certificates).",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.generate_application_key",
        "provider": "okta",
        "description": "Generate a new signing key credential for the app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "validityYears": {
                    "type": "integer",
                    "description": "Years the certificate is valid, 2 to 10",
                },
            },
            "required": ["app_id", "validityYears"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_key",
        "provider": "okta",
        "description": "Get one app signing key credential.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "app_key_id": _app_key_id_prop()},
            "required": ["app_id", "app_key_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.clone_application_key",
        "provider": "okta",
        "description": "Copy an app signing key credential to another app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_key_id": _app_key_id_prop(),
                "targetAid": {
                    "type": "string",
                    "description": "App ID of the app that receives the key, from the app list",
                },
            },
            "required": ["app_id", "app_key_id", "targetAid"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_federated_claims",
        "provider": "okta",
        "description": "List the federated claims the app adds to its tokens or assertions.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_federated_claim",
        "provider": "okta",
        "description": "Add a claim with an expression that the app's tokens or assertions carry. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Claim name as it appears in the token",
                },
                "expression": {
                    "type": "string",
                    "description": "Okta expression that computes the claim value, such as user.email",
                },
            },
            "required": ["app_id", "name", "expression"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_federated_claim",
        "provider": "okta",
        "description": "Get a federated claim's name and value expression.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "federated_claim_id": _federated_claim_id_prop(),
            },
            "required": ["app_id", "federated_claim_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_federated_claim",
        "provider": "okta",
        "description": "Replace a federated claim's name and expression.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "federated_claim_id": _federated_claim_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Claim name as it appears in the token",
                },
                "expression": {
                    "type": "string",
                    "description": "Okta expression that computes the claim value, such as user.email",
                },
            },
            "required": ["app_id", "federated_claim_id", "name", "expression"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_federated_claim",
        "provider": "okta",
        "description": "Delete a federated claim. New tokens from the app no longer carry it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "federated_claim_id": _federated_claim_id_prop(),
            },
            "required": ["app_id", "federated_claim_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_jwks",
        "provider": "okta",
        "description": "List the public JSON Web Keys the OAuth client uses for private_key_jwt auth.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_application_jwk",
        "provider": "okta",
        "description": "Add a public JSON Web Key to the OAuth client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "kid": {
                    "type": "string",
                    "description": "Key ID; must be unique among the client's keys",
                },
                "kty": {
                    "type": "string",
                    "description": "Key type",
                    "enum": ["RSA", "EC"],
                },
                "e": {
                    "type": "string",
                    "description": "RSA public exponent, base64url",
                },
                "n": {"type": "string", "description": "RSA modulus, base64url"},
                "x": {
                    "type": "string",
                    "description": "EC public key x coordinate, base64url",
                },
                "y": {
                    "type": "string",
                    "description": "EC public key y coordinate, base64url",
                },
                "crv": {"type": "string", "description": "EC curve, such as P-256"},
                "use": {
                    "type": "string",
                    "description": "Key use",
                    "enum": ["sig", "enc"],
                },
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["app_id", "kty"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_jwk",
        "provider": "okta",
        "description": "Get one OAuth client JSON Web Key.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "jwk_id": _jwk_id_prop()},
            "required": ["app_id", "jwk_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_application_jwk",
        "provider": "okta",
        "description": "Delete an inactive OAuth client JSON Web Key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "jwk_id": _jwk_id_prop()},
            "required": ["app_id", "jwk_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_application_jwk",
        "provider": "okta",
        "description": "Activate an OAuth client JSON Web Key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "jwk_id": _jwk_id_prop()},
            "required": ["app_id", "jwk_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_application_jwk",
        "provider": "okta",
        "description": "Deactivate an OAuth client JSON Web Key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop(), "jwk_id": _jwk_id_prop()},
            "required": ["app_id", "jwk_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_application_client_secrets",
        "provider": "okta",
        "description": "List the OAuth client's secrets (IDs, status, and hashes; never the secret value).",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_application_client_secret",
        "provider": "okta",
        "description": "Add a client secret to the OAuth client. The secret value is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_client_secret",
        "provider": "okta",
        "description": "Get one OAuth client secret's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "client_secret_id": _client_secret_id_prop(),
            },
            "required": ["app_id", "client_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_application_client_secret",
        "provider": "okta",
        "description": "Delete an inactive OAuth client secret.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "client_secret_id": _client_secret_id_prop(),
            },
            "required": ["app_id", "client_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_application_client_secret",
        "provider": "okta",
        "description": "Turn on an app's OAuth client secret so the client can authenticate with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "client_secret_id": _client_secret_id_prop(),
            },
            "required": ["app_id", "client_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_application_client_secret",
        "provider": "okta",
        "description": "Turn off an app's OAuth client secret. Clients using it fail to authenticate.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "client_secret_id": _client_secret_id_prop(),
            },
            "required": ["app_id", "client_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_application_token",
        "provider": "okta",
        "description": "Get one refresh token issued to the app (metadata only).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_token_id": _app_token_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass scope to embed the token's scope objects",
                    "enum": ["scope"],
                },
            },
            "required": ["app_id", "app_token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_application_token",
        "provider": "okta",
        "description": "Revoke one refresh token issued to the app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "app_token_id": _app_token_id_prop(),
            },
            "required": ["app_id", "app_token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_xaa_resource_server",
        "provider": "okta",
        "description": "Get the app's Cross App Access resource server metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {"app_id": _app_id_prop()},
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_push_mappings",
        "provider": "okta",
        "description": "List the app's group push mappings (Okta groups pushed to the app).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "lastUpdated": {
                    "type": "string",
                    "description": "Only mappings changed after this ISO 8601 timestamp",
                },
                "sourceGroupId": {
                    "type": "string",
                    "description": "Only mappings for this Okta group ID, from the group list",
                },
                "status": {
                    "type": "string",
                    "description": "Only mappings with this status",
                    "enum": ["ACTIVE", "INACTIVE", "ERROR"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_group_push_mapping",
        "provider": "okta",
        "description": "Push an Okta group to the app, linking or creating the target group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "sourceGroupId": {
                    "type": "string",
                    "description": "Okta group ID to push, from the group list",
                },
                "targetGroupId": {
                    "type": "string",
                    "description": "Existing group ID in the app to link to; omit to create one",
                },
                "targetGroupName": {
                    "type": "string",
                    "description": "Name of the group to create in the app",
                },
                "status": {
                    "type": "string",
                    "description": "Initial status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "appConfig": {
                    "type": "object",
                    "description": "App-specific settings, such as the Active Directory OU for the group",
                },
            },
            "required": ["app_id", "sourceGroupId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_group_push_mapping",
        "provider": "okta",
        "description": "Get the source group, target group and status of a group push mapping.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_push_mapping_id": _group_push_mapping_id_prop(),
            },
            "required": ["app_id", "group_push_mapping_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_group_push_mapping",
        "provider": "okta",
        "description": "Pause or resume a group push mapping.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_push_mapping_id": _group_push_mapping_id_prop(),
                "status": {
                    "type": "string",
                    "description": "New status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
            },
            "required": ["app_id", "group_push_mapping_id", "status"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_group_push_mapping",
        "provider": "okta",
        "description": "Delete an inactive group push mapping, optionally deleting the group in the app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_id": _app_id_prop(),
                "group_push_mapping_id": _group_push_mapping_id_prop(),
                "deleteTargetGroup": {
                    "type": "string",
                    "description": "Pass true to also delete the pushed group in the app",
                    "enum": ["true", "false"],
                },
            },
            "required": ["app_id", "group_push_mapping_id", "deleteTargetGroup"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_first_party_app_settings",
        "provider": "okta",
        "description": "Get session settings of an Okta first-party app, such as the Admin Console.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first_party_app": {
                    "type": "string",
                    "description": "Okta app name",
                    "enum": ["admin-console"],
                }
            },
            "required": ["first_party_app"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_first_party_app_settings",
        "provider": "okta",
        "description": "Set idle timeout and max session lifetime for an Okta first-party app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first_party_app": {
                    "type": "string",
                    "description": "Okta app name",
                    "enum": ["admin-console"],
                },
                "sessionIdleTimeoutMinutes": {
                    "type": "integer",
                    "description": "Minutes of inactivity before the session ends",
                },
                "sessionMaxLifetimeMinutes": {
                    "type": "integer",
                    "description": "Maximum session length in minutes",
                },
            },
            "required": [
                "first_party_app",
                "sessionIdleTimeoutMinutes",
                "sessionMaxLifetimeMinutes",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_api_service_integrations",
        "provider": "okta",
        "description": "List API service integrations (OIN service apps granted Okta API scopes).",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_api_service_integration",
        "provider": "okta",
        "description": "Install an API service integration. The generated client secret is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Integration type name from the OIN catalog, such as anzennaapiservice",
                },
                "grantedScopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Okta scopes to grant, such as okta.users.read",
                },
                "properties": {
                    "type": "object",
                    "description": "Integration-specific properties required by the integration",
                },
            },
            "required": ["type", "grantedScopes"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_api_service_integration",
        "provider": "okta",
        "description": "Get an API service integration's type, granted scopes and creation details.",
        "parameter_schema": {
            "type": "object",
            "properties": {"api_service_id": _api_service_id_prop()},
            "required": ["api_service_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_api_service_integration",
        "provider": "okta",
        "description": "Uninstall an API service integration and revoke its access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"api_service_id": _api_service_id_prop()},
            "required": ["api_service_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_api_service_integration_secrets",
        "provider": "okta",
        "description": "List an API service integration's client secrets (metadata only).",
        "parameter_schema": {
            "type": "object",
            "properties": {"api_service_id": _api_service_id_prop()},
            "required": ["api_service_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_api_service_integration_secret",
        "provider": "okta",
        "description": "Add a client secret to an API service integration. The value is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"api_service_id": _api_service_id_prop()},
            "required": ["api_service_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_api_service_integration_secret",
        "provider": "okta",
        "description": "Delete an inactive API service integration client secret.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_service_id": _api_service_id_prop(),
                "api_service_secret_id": _api_service_secret_id_prop(),
            },
            "required": ["api_service_id", "api_service_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_api_service_integration_secret",
        "provider": "okta",
        "description": "Turn on an API service integration secret so the service can authenticate with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_service_id": _api_service_id_prop(),
                "api_service_secret_id": _api_service_secret_id_prop(),
            },
            "required": ["api_service_id", "api_service_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_api_service_integration_secret",
        "provider": "okta",
        "description": "Turn off an API service integration secret. Calls using it fail.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_service_id": _api_service_id_prop(),
                "api_service_secret_id": _api_service_secret_id_prop(),
            },
            "required": ["api_service_id", "api_service_secret_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_brands",
        "provider": "okta",
        "description": "List brands with their names, locale and whether Okta branding is removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Match brands whose name contains this text",
                },
                "expand": {
                    "type": "string",
                    "description": "Pass themes or domains to embed them",
                    "enum": ["themes", "domains", "emailDomain"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_brand",
        "provider": "okta",
        "description": "Add a brand that custom domains, themes and emails can use. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Brand name"}},
            "required": ["name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_brand",
        "provider": "okta",
        "description": "Get a brand's name, locale, privacy policy URL and settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass themes or domains to embed them",
                    "enum": ["themes", "domains", "emailDomain"],
                },
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_brand",
        "provider": "okta",
        "description": "Update a brand (GET then PUT /brands/{id}). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "name": {"type": "string", "description": "Brand name"},
                "agreeToCustomPrivacyPolicy": {
                    "type": "boolean",
                    "description": "Must be true when customPrivacyPolicyUrl is set",
                },
                "customPrivacyPolicyUrl": {
                    "type": "string",
                    "description": "URL of your own privacy policy",
                },
                "defaultApp": {
                    "type": "object",
                    "description": "App users land on after sign-in: appInstanceId, appLinkName, classicApplicationUri",
                },
                "emailDomainId": {
                    "type": "string",
                    "description": "Email domain ID used for this brand's emails, from okta.list_email_domains",
                },
                "locale": {
                    "type": "string",
                    "description": "Default language as an IETF BCP 47 tag, such as en",
                },
                "removePoweredByOkta": {
                    "type": "boolean",
                    "description": "Hide the Powered by Okta footer",
                },
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_brand",
        "provider": "okta",
        "description": "Delete a brand that has no domains. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_brand_domains",
        "provider": "okta",
        "description": "List the custom domains linked to a brand.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_brand_themes",
        "provider": "okta",
        "description": "List a brand's themes (colors and logo, favicon, background image URLs).",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_brand_theme",
        "provider": "okta",
        "description": "Get a theme's colors, logo and favicon URLs, and page variants.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop(), "theme_id": _theme_id_prop()},
            "required": ["brand_id", "theme_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_brand_theme",
        "provider": "okta",
        "description": "Update a brand theme's colors and page styles. Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "theme_id": _theme_id_prop(),
                "primaryColorHex": {
                    "type": "string",
                    "description": "Primary color as a hex code, such as #1662dd",
                },
                "primaryColorContrastHex": {
                    "type": "string",
                    "description": "Text color on the primary color, as a hex code",
                },
                "secondaryColorHex": {
                    "type": "string",
                    "description": "Secondary color as a hex code",
                },
                "secondaryColorContrastHex": {
                    "type": "string",
                    "description": "Text color on the secondary color, as a hex code",
                },
                "signInPageTouchPointVariant": {
                    "type": "string",
                    "description": "Sign-in page style",
                    "enum": [
                        "OKTA_DEFAULT",
                        "BACKGROUND_SECONDARY_COLOR",
                        "BACKGROUND_IMAGE",
                    ],
                },
                "endUserDashboardTouchPointVariant": {
                    "type": "string",
                    "description": "End-user dashboard style",
                    "enum": [
                        "OKTA_DEFAULT",
                        "WHITE_LOGO_BACKGROUND",
                        "FULL_THEME",
                        "LOGO_ON_FULL_WHITE_BACKGROUND",
                    ],
                },
                "errorPageTouchPointVariant": {
                    "type": "string",
                    "description": "Error page style",
                    "enum": [
                        "OKTA_DEFAULT",
                        "BACKGROUND_SECONDARY_COLOR",
                        "BACKGROUND_IMAGE",
                    ],
                },
                "emailTemplateTouchPointVariant": {
                    "type": "string",
                    "description": "Email style",
                    "enum": ["OKTA_DEFAULT", "FULL_THEME"],
                },
                "loadingPageTouchPointVariant": {
                    "type": "string",
                    "description": "Loading page style",
                    "enum": ["OKTA_DEFAULT", "NONE"],
                },
            },
            "required": ["brand_id", "theme_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_brand_well_known_uris",
        "provider": "okta",
        "description": "List the brand's customizable well-known URIs and their content.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass all to embed the customized content",
                    "enum": ["all"],
                },
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_brand_well_known_uri",
        "provider": "okta",
        "description": "Get the JSON a brand serves at one well-known path, such as apple-app-site-association.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "well_known_path": {
                    "type": "string",
                    "description": "Well-known URI to read or change",
                    "enum": [
                        "apple-app-site-association",
                        "assetlinks.json",
                        "webauthn",
                    ],
                },
                "expand": {
                    "type": "string",
                    "description": "Pass customized to embed the customized content",
                    "enum": ["customized"],
                },
            },
            "required": ["brand_id", "well_known_path"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_brand_well_known_uri_customized",
        "provider": "okta",
        "description": "Get the customized content of a brand well-known URI.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "well_known_path": {
                    "type": "string",
                    "description": "Well-known URI to read or change",
                    "enum": [
                        "apple-app-site-association",
                        "assetlinks.json",
                        "webauthn",
                    ],
                },
            },
            "required": ["brand_id", "well_known_path"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_brand_well_known_uri_customized",
        "provider": "okta",
        "description": "Set the customized content served at a brand well-known URI.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "well_known_path": {
                    "type": "string",
                    "description": "Well-known URI to read or change",
                    "enum": [
                        "apple-app-site-association",
                        "assetlinks.json",
                        "webauthn",
                    ],
                },
                "representation": {
                    "type": "object",
                    "description": "JSON content to serve at the URI, such as an assetlinks or AASA document",
                },
            },
            "required": ["brand_id", "well_known_path", "representation"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_well_known_apple_app_site_association",
        "provider": "okta",
        "description": "Get the public /.well-known/apple-app-site-association document served for the org domain.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_well_known_assetlinks",
        "provider": "okta",
        "description": "Get the public /.well-known/assetlinks.json document served for the org domain.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_well_known_webauthn",
        "provider": "okta",
        "description": "Get the public /.well-known/webauthn document served for the org domain.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_error_page",
        "provider": "okta",
        "description": "Get the brand's error page resources (customized, default, and preview).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Sub-resources to embed, comma-separated: default, customized, preview",
                },
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_customized_error_page",
        "provider": "okta",
        "description": "Get the live custom HTML and CSP of a brand's error page.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_default_error_page",
        "provider": "okta",
        "description": "Get the HTML and CSP of the error page that Okta ships by default.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_preview_error_page",
        "provider": "okta",
        "description": "Get the HTML and CSP of a brand's error page draft, not yet live.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_customized_error_page",
        "provider": "okta",
        "description": "Replace the live error page of a brand.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "pageContent": {
                    "type": "string",
                    "description": "Full HTML of the page, including the Okta template variables",
                },
                "contentSecurityPolicySetting": {
                    "type": "object",
                    "description": "Content Security Policy settings: mode and reportUri",
                },
            },
            "required": ["brand_id", "pageContent"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_customized_error_page",
        "provider": "okta",
        "description": "Reset the live error page of a brand to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_preview_error_page",
        "provider": "okta",
        "description": "Save a draft error page for a brand. The live page is unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "pageContent": {
                    "type": "string",
                    "description": "Full HTML of the page, including the Okta template variables",
                },
                "contentSecurityPolicySetting": {
                    "type": "object",
                    "description": "Content Security Policy settings: mode and reportUri",
                },
            },
            "required": ["brand_id", "pageContent"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_preview_error_page",
        "provider": "okta",
        "description": "Reset the preview error page of a brand to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_sign_in_page",
        "provider": "okta",
        "description": "Get the brand's sign-in page resources (customized, default, and preview).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Sub-resources to embed, comma-separated: default, customized, preview",
                },
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_customized_sign_in_page",
        "provider": "okta",
        "description": "Get the customized sign-in page of a brand.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_default_sign_in_page",
        "provider": "okta",
        "description": "Get the default sign-in page of a brand.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_preview_sign_in_page",
        "provider": "okta",
        "description": "Get the preview sign-in page of a brand.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_customized_sign_in_page",
        "provider": "okta",
        "description": "Replace the live sign-in page of a brand.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "pageContent": {
                    "type": "string",
                    "description": "Full HTML of the page, including the Okta template variables",
                },
                "contentSecurityPolicySetting": {
                    "type": "object",
                    "description": "Content Security Policy settings: mode and reportUri",
                },
                "widgetVersion": {
                    "type": "string",
                    "description": "Sign-In Widget version, such as 7, from okta.list_sign_in_widget_versions",
                },
                "widgetConfiguration": {
                    "type": "object",
                    "description": "Sign-In Widget configuration, such as showPasswordVisibilityToggle",
                },
                "widgetCustomizations": {
                    "type": "object",
                    "description": "Sign-In Widget text and link customizations",
                },
            },
            "required": ["brand_id", "pageContent"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_customized_sign_in_page",
        "provider": "okta",
        "description": "Reset the live sign-in page of a brand to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_preview_sign_in_page",
        "provider": "okta",
        "description": "Replace the preview sign-in page of a brand.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "pageContent": {
                    "type": "string",
                    "description": "Full HTML of the page, including the Okta template variables",
                },
                "contentSecurityPolicySetting": {
                    "type": "object",
                    "description": "Content Security Policy settings: mode and reportUri",
                },
                "widgetVersion": {
                    "type": "string",
                    "description": "Sign-In Widget version, such as 7, from okta.list_sign_in_widget_versions",
                },
                "widgetConfiguration": {
                    "type": "object",
                    "description": "Sign-In Widget configuration, such as showPasswordVisibilityToggle",
                },
                "widgetCustomizations": {
                    "type": "object",
                    "description": "Sign-In Widget text and link customizations",
                },
            },
            "required": ["brand_id", "pageContent"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_preview_sign_in_page",
        "provider": "okta",
        "description": "Reset the preview sign-in page of a brand to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_sign_in_widget_versions",
        "provider": "okta",
        "description": "List the Sign-In Widget versions a brand's sign-in page can use.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_sign_out_page_settings",
        "provider": "okta",
        "description": "Get where users go after they sign out.",
        "parameter_schema": {
            "type": "object",
            "properties": {"brand_id": _brand_id_prop()},
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_sign_out_page_settings",
        "provider": "okta",
        "description": "Set where users go after they sign out.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Sign-out target",
                    "enum": ["OKTA_DEFAULT", "EXTERNALLY_HOSTED"],
                },
                "url": {
                    "type": "string",
                    "description": "Page to redirect to when type is EXTERNALLY_HOSTED",
                },
            },
            "required": ["brand_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_email_templates",
        "provider": "okta",
        "description": "List a brand's email templates, such as UserActivation and ForgotPassword.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Sub-resources to embed, comma-separated: settings, customizationCount",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["brand_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_template",
        "provider": "okta",
        "description": "Get one email template's name and links to its customizations.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "expand": {
                    "type": "string",
                    "description": "Sub-resources to embed, comma-separated: settings, customizationCount",
                },
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_email_customizations",
        "provider": "okta",
        "description": "List the per-language customizations of an email template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_email_customization",
        "provider": "okta",
        "description": "Add a language customization to an email template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "language": {
                    "type": "string",
                    "description": "Language as an IETF BCP 47 tag, such as en or fr-CA",
                },
                "subject": {
                    "type": "string",
                    "description": "Email subject line; may use Velocity template variables",
                },
                "body": {
                    "type": "string",
                    "description": "Email HTML body; must keep the template's required variables",
                },
                "isDefault": {
                    "type": "boolean",
                    "description": "Use this customization when no language matches",
                },
            },
            "required": ["brand_id", "template_name", "language", "subject", "body"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_email_customizations",
        "provider": "okta",
        "description": "Delete every customization of an email template, reverting it to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_customization",
        "provider": "okta",
        "description": "Get a customized email's language, subject and HTML body.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "customization_id": _customization_id_prop(),
            },
            "required": ["brand_id", "template_name", "customization_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_email_customization",
        "provider": "okta",
        "description": "Replace the subject and HTML body of a customized email in one language.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "customization_id": _customization_id_prop(),
                "language": {
                    "type": "string",
                    "description": "Language as an IETF BCP 47 tag, such as en or fr-CA",
                },
                "subject": {
                    "type": "string",
                    "description": "Email subject line; may use Velocity template variables",
                },
                "body": {
                    "type": "string",
                    "description": "Email HTML body; must keep the template's required variables",
                },
                "isDefault": {
                    "type": "boolean",
                    "description": "Use this customization when no language matches",
                },
            },
            "required": [
                "brand_id",
                "template_name",
                "customization_id",
                "language",
                "subject",
                "body",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_email_customization",
        "provider": "okta",
        "description": "Delete one language version of a customized email. Okta falls back to the default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "customization_id": _customization_id_prop(),
            },
            "required": ["brand_id", "template_name", "customization_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.preview_email_customization",
        "provider": "okta",
        "description": "Render an email customization with sample data.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "customization_id": _customization_id_prop(),
            },
            "required": ["brand_id", "template_name", "customization_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_default_content",
        "provider": "okta",
        "description": "Get the default subject and body of an email template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "language": {
                    "type": "string",
                    "description": "Language code such as en or fr; defaults to the brand's default language",
                },
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.preview_email_default_content",
        "provider": "okta",
        "description": "Render the default content of an email template with sample data.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "language": {
                    "type": "string",
                    "description": "Language code such as en or fr; defaults to the brand's default language",
                },
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_template_settings",
        "provider": "okta",
        "description": "Get who receives an email template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_email_template_settings",
        "provider": "okta",
        "description": "Set who receives an email template: all users, admins only, or nobody.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "recipients": {
                    "type": "string",
                    "description": "Who receives this email",
                    "enum": ["ALL_USERS", "ADMINS_ONLY", "NO_USERS"],
                },
            },
            "required": ["brand_id", "template_name", "recipients"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.send_test_email",
        "provider": "okta",
        "description": "Send a test of an email template to the calling admin's own address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brand_id": _brand_id_prop(),
                "template_name": _template_name_prop(),
                "language": {
                    "type": "string",
                    "description": "Language code such as en or fr; defaults to the brand's default language",
                },
            },
            "required": ["brand_id", "template_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_custom_domains",
        "provider": "okta",
        "description": "List the org's custom domains with their DNS records and status.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_custom_domain",
        "provider": "okta",
        "description": "Add a custom domain; returns the DNS records to create for verification.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Custom domain name, such as login.example.com",
                },
                "certificateSourceType": {
                    "type": "string",
                    "description": "Who manages the TLS certificate",
                    "enum": ["OKTA_MANAGED", "MANUAL"],
                },
            },
            "required": ["domain", "certificateSourceType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_custom_domain",
        "provider": "okta",
        "description": "Get a custom domain's name, verification status and DNS records to set.",
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _domain_id_prop()},
            "required": ["domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_custom_domain",
        "provider": "okta",
        "description": "Link a custom domain to a different brand.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": _domain_id_prop(),
                "brandId": {
                    "type": "string",
                    "description": "Brand ID to link, from okta.list_brands",
                },
            },
            "required": ["domain_id", "brandId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_custom_domain",
        "provider": "okta",
        "description": "Delete a custom domain. Users on it lose their sign-in URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _domain_id_prop()},
            "required": ["domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upsert_custom_domain_certificate",
        "provider": "okta",
        "description": "Upload a PEM TLS certificate, chain, and private key for a MANUAL custom domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": _domain_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Certificate format",
                    "enum": ["PEM"],
                },
                "certificate": {
                    "type": "string",
                    "description": "PEM-encoded leaf certificate",
                },
                "certificateChain": {
                    "type": "string",
                    "description": "PEM-encoded intermediate chain",
                },
                "privateKey": {
                    "type": "string",
                    "description": "PEM-encoded private key for the certificate; sent once, never returned",
                },
            },
            "required": [
                "domain_id",
                "type",
                "certificate",
                "certificateChain",
                "privateKey",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_custom_domain",
        "provider": "okta",
        "description": "Check a custom domain's DNS records and start certificate issuance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _domain_id_prop()},
            "required": ["domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_email_domains",
        "provider": "okta",
        "description": "List the domains Okta sends email from.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "string",
                    "description": "Pass brands to embed the brands using each domain",
                    "enum": ["brands"],
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_email_domain",
        "provider": "okta",
        "description": "Add a sender email domain; returns DNS records to create for verification.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "brandId": {
                    "type": "string",
                    "description": "Brand ID that sends from this domain, from okta.list_brands",
                },
                "domain": {
                    "type": "string",
                    "description": "Mail domain, such as example.com",
                },
                "displayName": {
                    "type": "string",
                    "description": "Sender display name, such as Acme IT",
                },
                "userName": {
                    "type": "string",
                    "description": "Local part of the sender address, such as noreply",
                },
                "validationSubdomain": {
                    "type": "string",
                    "description": "Subdomain used for DNS validation; defaults to mail",
                },
            },
            "required": ["brandId", "domain", "displayName", "userName"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_domain",
        "provider": "okta",
        "description": "Get an email domain's sender, validation status and DNS records to set.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_domain_id": _email_domain_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass brands to embed the brands using the domain",
                    "enum": ["brands"],
                },
            },
            "required": ["email_domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_email_domain",
        "provider": "okta",
        "description": "Change the sender display name and user name of an email domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_domain_id": _email_domain_id_prop(),
                "displayName": {
                    "type": "string",
                    "description": "Sender display name, such as Acme IT",
                },
                "userName": {
                    "type": "string",
                    "description": "Local part of the sender address, such as noreply",
                },
            },
            "required": ["email_domain_id", "displayName", "userName"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_email_domain",
        "provider": "okta",
        "description": "Delete an email domain not used by any brand.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"email_domain_id": _email_domain_id_prop()},
            "required": ["email_domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_email_domain",
        "provider": "okta",
        "description": "Check an email domain's DNS records.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"email_domain_id": _email_domain_id_prop()},
            "required": ["email_domain_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_email_servers",
        "provider": "okta",
        "description": "List custom SMTP servers. Passwords and client secrets are not returned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_email_server",
        "provider": "okta",
        "description": "Add a custom SMTP server for org email (POST /email-servers).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias": {
                    "type": "string",
                    "description": "Name shown in the Admin Console",
                },
                "host": {"type": "string", "description": "SMTP host name"},
                "port": {"type": "integer", "description": "SMTP port, such as 587"},
                "username": {"type": "string", "description": "SMTP user name"},
                "enabled": {
                    "type": "boolean",
                    "description": "Send all org email through this server",
                },
                "authType": {
                    "type": "string",
                    "description": "How Okta signs in to the server",
                    "enum": [
                        "BASIC_SMTP_AUTH",
                        "OAUTH2_CLIENT_CREDENTIALS",
                        "OAUTH2_JWT_BEARER_GRANT",
                    ],
                },
                "password": {
                    "type": "string",
                    "description": "SMTP password for BASIC_SMTP_AUTH; sent once, never returned",
                },
                "clientId": {
                    "type": "string",
                    "description": "OAuth client ID from your email provider, for OAuth auth types",
                },
                "clientSecret": {
                    "type": "string",
                    "description": "OAuth client secret for OAUTH2_CLIENT_CREDENTIALS; never returned",
                },
                "scopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "OAuth scopes that let the server send mail",
                },
                "tokenEndpoint": {
                    "type": "string",
                    "description": "Email provider's OAuth token URL",
                },
                "tokenEndpointAuthMethod": {
                    "type": "string",
                    "description": "How the client secret is sent",
                    "enum": ["CLIENT_SECRET_BASIC", "CLIENT_SECRET_POST"],
                },
            },
            "required": ["alias", "host", "port", "username", "enabled", "authType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_email_server",
        "provider": "okta",
        "description": "Get one SMTP server configuration.",
        "parameter_schema": {
            "type": "object",
            "properties": {"email_server_id": _email_server_id_prop()},
            "required": ["email_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_email_server",
        "provider": "okta",
        "description": "Change an SMTP server; pass authType plus the fields to change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_server_id": _email_server_id_prop(),
                "alias": {
                    "type": "string",
                    "description": "Name shown in the Admin Console",
                },
                "host": {"type": "string", "description": "SMTP host name"},
                "port": {"type": "integer", "description": "SMTP port, such as 587"},
                "username": {"type": "string", "description": "SMTP user name"},
                "enabled": {
                    "type": "boolean",
                    "description": "Send all org email through this server",
                },
                "authType": {
                    "type": "string",
                    "description": "How Okta signs in to the server",
                    "enum": [
                        "BASIC_SMTP_AUTH",
                        "OAUTH2_CLIENT_CREDENTIALS",
                        "OAUTH2_JWT_BEARER_GRANT",
                    ],
                },
                "password": {
                    "type": "string",
                    "description": "SMTP password for BASIC_SMTP_AUTH; sent once, never returned",
                },
                "clientId": {
                    "type": "string",
                    "description": "OAuth client ID from your email provider, for OAuth auth types",
                },
                "clientSecret": {
                    "type": "string",
                    "description": "OAuth client secret for OAUTH2_CLIENT_CREDENTIALS; never returned",
                },
                "scopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "OAuth scopes that let the server send mail",
                },
                "tokenEndpoint": {
                    "type": "string",
                    "description": "Email provider's OAuth token URL",
                },
                "tokenEndpointAuthMethod": {
                    "type": "string",
                    "description": "How the client secret is sent",
                    "enum": ["CLIENT_SECRET_BASIC", "CLIENT_SECRET_POST"],
                },
            },
            "required": ["email_server_id", "authType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_email_server",
        "provider": "okta",
        "description": "Delete an SMTP server configuration.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"email_server_id": _email_server_id_prop()},
            "required": ["email_server_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.test_email_server",
        "provider": "okta",
        "description": "Send a test email through an SMTP server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_server_id": _email_server_id_prop(),
                "fromAddress": {
                    "type": "string",
                    "description": "Sender address for the test",
                },
                "toAddress": {
                    "type": "string",
                    "description": "Recipient address for the test",
                },
            },
            "required": ["email_server_id", "fromAddress", "toAddress"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.remove_email_bounces",
        "provider": "okta",
        "description": "Clear bounced status for up to 1000 email addresses so Okta sends to them again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emailAddresses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Email addresses to remove from the bounce list",
                }
            },
            "required": ["emailAddresses"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_sms_templates",
        "provider": "okta",
        "description": "List custom SMS templates with their text and translations.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "templateType": {
                    "type": "string",
                    "description": "Only templates of this type",
                    "enum": ["SMS_VERIFY_CODE"],
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_sms_template",
        "provider": "okta",
        "description": "Add a custom SMS verification message with translations. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Template name"},
                "type": {
                    "type": "string",
                    "description": "Template type",
                    "enum": ["SMS_VERIFY_CODE"],
                },
                "template": {
                    "type": "string",
                    "description": "Message text; must contain ${code}",
                },
                "translations": {
                    "type": "object",
                    "description": "Per-language message text, keyed by language code such as fr",
                },
            },
            "required": ["name", "type", "template"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_sms_template",
        "provider": "okta",
        "description": "Get an SMS template's type, text and translations.",
        "parameter_schema": {
            "type": "object",
            "properties": {"sms_template_id": _sms_template_id_prop()},
            "required": ["sms_template_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_sms_template",
        "provider": "okta",
        "description": "Change an SMS template; only the fields you pass change (translations merge).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sms_template_id": _sms_template_id_prop(),
                "name": {"type": "string", "description": "Template name"},
                "type": {
                    "type": "string",
                    "description": "Template type",
                    "enum": ["SMS_VERIFY_CODE"],
                },
                "template": {
                    "type": "string",
                    "description": "Message text; must contain ${code}",
                },
                "translations": {
                    "type": "object",
                    "description": "Per-language message text, keyed by language code such as fr",
                },
            },
            "required": ["sms_template_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_sms_template",
        "provider": "okta",
        "description": "Replace an SMS template's name, text and all translations.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sms_template_id": _sms_template_id_prop(),
                "name": {"type": "string", "description": "Template name"},
                "type": {
                    "type": "string",
                    "description": "Template type",
                    "enum": ["SMS_VERIFY_CODE"],
                },
                "template": {
                    "type": "string",
                    "description": "Message text; must contain ${code}",
                },
                "translations": {
                    "type": "object",
                    "description": "Per-language message text, keyed by language code such as fr",
                },
            },
            "required": ["sms_template_id", "name", "type", "template"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_sms_template",
        "provider": "okta",
        "description": "Delete a custom SMS template. Okta goes back to its default message.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"sms_template_id": _sms_template_id_prop()},
            "required": ["sms_template_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_org_settings",
        "provider": "okta",
        "description": "Get the org's general settings: company name, address, subdomain, and status.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_org_settings",
        "provider": "okta",
        "description": "Change org general settings; only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "companyName": {"type": "string", "description": "Company name"},
                "website": {"type": "string", "description": "Company website URL"},
                "phoneNumber": {
                    "type": "string",
                    "description": "Company phone number",
                },
                "address1": {"type": "string", "description": "Street address"},
                "address2": {"type": "string", "description": "Second address line"},
                "city": {"type": "string", "description": "City"},
                "state": {"type": "string", "description": "State or region"},
                "postalCode": {"type": "string", "description": "Postal code"},
                "country": {"type": "string", "description": "Country"},
                "supportPhoneNumber": {
                    "type": "string",
                    "description": "Support phone number shown to end users",
                },
                "endUserSupportHelpURL": {
                    "type": "string",
                    "description": "Support URL shown to end users",
                },
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_org_settings",
        "provider": "okta",
        "description": "Replace org general settings; fields you omit are cleared.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "companyName": {"type": "string", "description": "Company name"},
                "website": {"type": "string", "description": "Company website URL"},
                "phoneNumber": {
                    "type": "string",
                    "description": "Company phone number",
                },
                "address1": {"type": "string", "description": "Street address"},
                "address2": {"type": "string", "description": "Second address line"},
                "city": {"type": "string", "description": "City"},
                "state": {"type": "string", "description": "State or region"},
                "postalCode": {"type": "string", "description": "Postal code"},
                "country": {"type": "string", "description": "Country"},
                "supportPhoneNumber": {
                    "type": "string",
                    "description": "Support phone number shown to end users",
                },
                "endUserSupportHelpURL": {
                    "type": "string",
                    "description": "Support URL shown to end users",
                },
            },
            "required": ["companyName", "website"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_org_metadata",
        "provider": "okta",
        "description": "Get the public org metadata: org ID, pipeline, and domain links.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_org_contact_types",
        "provider": "okta",
        "description": "List the org's contact types (billing and technical).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_org_contact",
        "provider": "okta",
        "description": "Get the user set as the org's billing or technical contact.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_type": {
                    "type": "string",
                    "description": "Contact role",
                    "enum": ["BILLING", "TECHNICAL"],
                }
            },
            "required": ["contact_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_org_contact",
        "provider": "okta",
        "description": "Set the user who is the org's billing or technical contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_type": {
                    "type": "string",
                    "description": "Contact role",
                    "enum": ["BILLING", "TECHNICAL"],
                },
                "userId": {
                    "type": "string",
                    "description": "Okta user ID of the contact, from okta.list_users",
                },
            },
            "required": ["contact_type", "userId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_org_preferences",
        "provider": "okta",
        "description": "Get org preferences, such as whether the end-user dashboard footer is shown.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.hide_end_user_footer",
        "provider": "okta",
        "description": "Hide the footer on the end-user dashboard.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.show_end_user_footer",
        "provider": "okta",
        "description": "Show the footer on the end-user dashboard.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_okta_communication_settings",
        "provider": "okta",
        "description": "Get whether users receive Okta communication emails.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.opt_in_okta_communication",
        "provider": "okta",
        "description": "Opt the org's users in to Okta communication emails.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.opt_out_okta_communication",
        "provider": "okta",
        "description": "Opt the org's users out of Okta communication emails.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_okta_support_settings",
        "provider": "okta",
        "description": "Get whether Okta Support can sign in to the org and until when.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_okta_support_cases",
        "provider": "okta",
        "description": "List open Okta Support cases and their impersonation access.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_okta_support_case",
        "provider": "okta",
        "description": "Grant, extend, or revoke Okta Support sign-in access for one support case.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "case_number": {
                    "type": "string",
                    "description": "Okta Support case number, from okta.list_okta_support_cases",
                },
                "impersonation": {
                    "type": "object",
                    "description": "Impersonation access: status ENABLED or DISABLED, optional expiration",
                },
                "selfAssigned": {
                    "type": "object",
                    "description": "Self-assigned case access: status ENABLED or DISABLED",
                },
            },
            "required": ["case_number"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_aerial_consent",
        "provider": "okta",
        "description": "Get whether an Okta Aerial account can manage this org.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.grant_aerial_consent",
        "provider": "okta",
        "description": "Let an Okta Aerial account manage this org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "accountId": {
                    "type": "string",
                    "description": "Okta Aerial account ID, from the Aerial console",
                }
            },
            "required": ["accountId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.revoke_aerial_consent",
        "provider": "okta",
        "description": "Stop an Okta Aerial account from managing this org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "accountId": {
                    "type": "string",
                    "description": "Okta Aerial account ID, from okta.get_aerial_consent",
                }
            },
            "required": ["accountId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_third_party_admin_setting",
        "provider": "okta",
        "description": "Get whether admins get Okta admin emails (third-party admin setting).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_third_party_admin_setting",
        "provider": "okta",
        "description": "Mark admins as third-party admins so they do not get Okta admin emails.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thirdPartyAdmin": {
                    "type": "boolean",
                    "description": "True to treat admins as third-party admins",
                }
            },
            "required": ["thirdPartyAdmin"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_auto_assign_admin_app_setting",
        "provider": "okta",
        "description": "Get whether new admins get the Admin Console app assigned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_auto_assign_admin_app_setting",
        "provider": "okta",
        "description": "Turn auto-assignment of the Admin Console app to new admins on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "autoAssignAdminAppSetting": {
                    "type": "boolean",
                    "description": "True to assign the Admin Console to new admins",
                }
            },
            "required": ["autoAssignAdminAppSetting"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_client_privileges_setting",
        "provider": "okta",
        "description": "Get whether new public client apps get the Super Admin role by default.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_client_privileges_setting",
        "provider": "okta",
        "description": "Set whether new public client apps get the Super Admin role by default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "clientPrivilegesSetting": {
                    "type": "boolean",
                    "description": "True to give new public clients the Super Admin role",
                }
            },
            "required": ["clientPrivilegesSetting"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authenticator_settings",
        "provider": "okta",
        "description": "Get attack protection authenticator settings.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_authenticator_settings",
        "provider": "okta",
        "description": "Set whether a knowledge factor is required after 2FA (attack protection).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "verifyKnowledgeSecondWhen2faRequired": {
                    "type": "boolean",
                    "description": "Require a knowledge factor second when 2FA is required",
                }
            },
            "required": ["verifyKnowledgeSecondWhen2faRequired"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_lockout_settings",
        "provider": "okta",
        "description": "Get user lockout settings for sign-ins from unknown devices.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_user_lockout_settings",
        "provider": "okta",
        "description": "Set whether failed sign-ins from unknown devices can lock out users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preventBruteForceLockoutFromUnknownDevices": {
                    "type": "boolean",
                    "description": "True to ignore unknown-device failures for lockout",
                }
            },
            "required": ["preventBruteForceLockoutFromUnknownDevices"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_bot_protection_configuration",
        "provider": "okta",
        "description": "Get the bot protection mode, level, and flows.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_bot_protection_configuration",
        "provider": "okta",
        "description": "Change bot protection mode and sensitivity.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "description": "Protection mode",
                    "enum": ["DISABLED", "LOG_ONLY", "ENFORCED"],
                },
                "level": {
                    "type": "string",
                    "description": "Detection sensitivity",
                    "enum": ["ANY", "LOW", "MEDIUM", "HIGH"],
                },
                "enforcementType": {
                    "type": "string",
                    "description": "Action on detected bots",
                    "enum": ["OKTA_CHALLENGE"],
                },
                "supportedFlows": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Flows to protect, such as SIGN_IN or REGISTRATION",
                },
            },
            "required": ["mode", "level"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_breached_credential_protection",
        "provider": "okta",
        "description": "Get how Okta checks passwords against breached credential lists.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_breached_credential_protection",
        "provider": "okta",
        "description": "Set how Okta checks passwords against breached credential lists.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "detectionMethod": {
                    "type": "string",
                    "description": "Detection method",
                    "enum": ["STANDARD", "ENHANCED"],
                }
            },
            "required": ["detectionMethod"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_captchas",
        "provider": "okta",
        "description": "List CAPTCHA instances. Secret keys are not returned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_captcha",
        "provider": "okta",
        "description": "Add an hCaptcha or reCAPTCHA v2 instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "CAPTCHA instance name"},
                "type": {
                    "type": "string",
                    "description": "CAPTCHA provider",
                    "enum": ["HCAPTCHA", "RECAPTCHA_V2"],
                },
                "siteKey": {
                    "type": "string",
                    "description": "Public site key from the CAPTCHA provider",
                },
                "secretKey": {
                    "type": "string",
                    "description": "Secret key from the CAPTCHA provider; sent once, never returned",
                },
            },
            "required": ["name", "type", "siteKey", "secretKey"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_captcha",
        "provider": "okta",
        "description": "Get a CAPTCHA instance's provider, name and site key. The secret key is removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"captcha_id": _captcha_id_prop()},
            "required": ["captcha_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_captcha",
        "provider": "okta",
        "description": "Change a CAPTCHA instance; only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "captcha_id": _captcha_id_prop(),
                "name": {"type": "string", "description": "CAPTCHA instance name"},
                "type": {
                    "type": "string",
                    "description": "CAPTCHA provider",
                    "enum": ["HCAPTCHA", "RECAPTCHA_V2"],
                },
                "siteKey": {
                    "type": "string",
                    "description": "Public site key from the CAPTCHA provider",
                },
                "secretKey": {
                    "type": "string",
                    "description": "Secret key from the CAPTCHA provider; sent once, never returned",
                },
            },
            "required": ["captcha_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_captcha",
        "provider": "okta",
        "description": "Replace a CAPTCHA instance's name, type and keys.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "captcha_id": _captcha_id_prop(),
                "name": {"type": "string", "description": "CAPTCHA instance name"},
                "type": {
                    "type": "string",
                    "description": "CAPTCHA provider",
                    "enum": ["HCAPTCHA", "RECAPTCHA_V2"],
                },
                "siteKey": {
                    "type": "string",
                    "description": "Public site key from the CAPTCHA provider",
                },
                "secretKey": {
                    "type": "string",
                    "description": "Secret key from the CAPTCHA provider; sent once, never returned",
                },
            },
            "required": ["captcha_id", "name", "type", "siteKey", "secretKey"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_captcha",
        "provider": "okta",
        "description": "Delete a CAPTCHA instance that is not in use.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"captcha_id": _captcha_id_prop()},
            "required": ["captcha_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_org_captcha_settings",
        "provider": "okta",
        "description": "Get which CAPTCHA instance protects which pages org-wide.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_org_captcha_settings",
        "provider": "okta",
        "description": "Choose the CAPTCHA instance and the pages it protects.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "captchaId": {
                    "type": "string",
                    "description": "CAPTCHA instance ID, from okta.list_captchas",
                },
                "enabledPages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Pages to protect: SIGN_IN, SSPR, SSR",
                },
            },
            "required": ["captchaId", "enabledPages"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_org_captcha_settings",
        "provider": "okta",
        "description": "Turn off org-wide CAPTCHA.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_rate_limit_admin_notifications",
        "provider": "okta",
        "description": "Get whether admins are emailed when a rate limit is hit.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_rate_limit_admin_notifications",
        "provider": "okta",
        "description": "Turn rate limit notification emails to admins on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notificationsEnabled": {
                    "type": "boolean",
                    "description": "True to email admins when a rate limit is hit",
                }
            },
            "required": ["notificationsEnabled"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_per_client_rate_limit_settings",
        "provider": "okta",
        "description": "Get the per-client rate limit mode and use-case overrides.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_per_client_rate_limit_settings",
        "provider": "okta",
        "description": "Set the per-client rate limit mode and use-case overrides.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "defaultMode": {
                    "type": "string",
                    "description": "Default mode",
                    "enum": ["ENFORCE", "PREVIEW", "DISABLE"],
                },
                "useCaseModeOverrides": {
                    "type": "object",
                    "description": "Per use case modes, such as LOGIN_PAGE: ENFORCE",
                },
            },
            "required": ["defaultMode"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_rate_limit_warning_threshold",
        "provider": "okta",
        "description": "Get the percentage of a rate limit that triggers a warning.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_rate_limit_warning_threshold",
        "provider": "okta",
        "description": "Set the percentage of a rate limit that triggers a warning.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "warningThreshold": {
                    "type": "integer",
                    "description": "Warning threshold percentage, 30 to 90",
                }
            },
            "required": ["warningThreshold"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_principal_rate_limits",
        "provider": "okta",
        "description": "List per-token or per-client rate limit shares.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'Filter expression, such as principalType eq "SSWS_TOKEN"',
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["filter"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_principal_rate_limit",
        "provider": "okta",
        "description": "Set the rate limit share of an API token or OAuth client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "principalId": {
                    "type": "string",
                    "description": "API token ID or OAuth client ID the limit applies to",
                },
                "principalType": {
                    "type": "string",
                    "description": "Kind of principal",
                    "enum": ["SSWS_TOKEN", "OAUTH_CLIENT"],
                },
                "defaultPercentage": {
                    "type": "integer",
                    "description": "Share of the org rate limit the principal may use, 0 to 100",
                },
                "defaultConcurrencyPercentage": {
                    "type": "integer",
                    "description": "Share of the org concurrency limit, 0 to 100",
                },
            },
            "required": ["principalId", "principalType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_principal_rate_limit",
        "provider": "okta",
        "description": "Get the default and concurrency rate limit percentages set for one principal.",
        "parameter_schema": {
            "type": "object",
            "properties": {"principal_rate_limit_id": _principal_rate_limit_id_prop()},
            "required": ["principal_rate_limit_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_principal_rate_limit",
        "provider": "okta",
        "description": "Replace the rate limit percentages set for one API token or client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "principal_rate_limit_id": _principal_rate_limit_id_prop(),
                "principalId": {
                    "type": "string",
                    "description": "API token ID or OAuth client ID the limit applies to",
                },
                "principalType": {
                    "type": "string",
                    "description": "Kind of principal",
                    "enum": ["SSWS_TOKEN", "OAUTH_CLIENT"],
                },
                "defaultPercentage": {
                    "type": "integer",
                    "description": "Share of the org rate limit the principal may use, 0 to 100",
                },
                "defaultConcurrencyPercentage": {
                    "type": "integer",
                    "description": "Share of the org concurrency limit, 0 to 100",
                },
            },
            "required": ["principal_rate_limit_id", "principalId", "principalType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_branches",
        "provider": "okta",
        "description": "List the LIVE, STAGED and DRAFT branches of an access policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_policy_branch",
        "provider": "okta",
        "description": "Create a draft branch of a policy to stage changes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "name": {"type": "string", "description": "Branch name"},
                "description": {
                    "type": "string",
                    "description": "What the branch changes",
                },
            },
            "required": ["policy_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy_branch",
        "provider": "okta",
        "description": "Get a policy branch with its name, status and base policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_policy_branch",
        "provider": "okta",
        "description": "Replace a policy branch's name, description, and branch settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "name": {"type": "string", "description": "Branch name"},
                "description": {
                    "type": "string",
                    "description": "What the branch changes",
                },
                "branchInformation": {
                    "type": "object",
                    "description": "Branch settings object, as returned by okta.get_policy_branch",
                },
            },
            "required": ["policy_id", "branch_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_policy_branch",
        "provider": "okta",
        "description": "Throw away a policy branch and its staged rule changes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.promote_policy_branch",
        "provider": "okta",
        "description": "Make a staged branch the live policy. Changes how users sign in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "ignoreConflict": {
                    "type": "string",
                    "description": "Pass true to promote even if the live policy changed",
                    "enum": ["true", "false"],
                },
                "comments": {
                    "type": "string",
                    "description": "Note recorded with this change in the branch history",
                },
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.preview_policy_branch_promotion",
        "provider": "okta",
        "description": "Show what would change if a branch were promoted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.stage_policy_branch",
        "provider": "okta",
        "description": "Stage a branch for testing before promotion.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "comments": {
                    "type": "string",
                    "description": "Note recorded with this change in the branch history",
                },
                "settings": {
                    "type": "object",
                    "description": "Staging settings, such as the test group to apply it to",
                },
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_branch_rules",
        "provider": "okta",
        "description": "List the staged rules in a policy branch.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
            },
            "required": ["policy_id", "branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_policy_branch_rule",
        "provider": "okta",
        "description": "Stage a new rule in a policy branch. The live policy is unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "name": {"type": "string", "description": "Rule name"},
                "type": {
                    "type": "string",
                    "description": "Rule type",
                    "enum": ["ACCESS_POLICY"],
                },
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "status": {
                    "type": "string",
                    "description": "Rule status",
                    "enum": ["ACTIVE", "INACTIVE"],
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when the rule applies",
                },
                "actions": {
                    "type": "object",
                    "description": "Okta actions object applied when the rule matches",
                },
            },
            "required": ["policy_id", "branch_id", "name", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy_branch_rule",
        "provider": "okta",
        "description": "Get a staged rule's conditions and actions in a policy branch.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "branch_rule_id": _branch_rule_id_prop(),
            },
            "required": ["policy_id", "branch_id", "branch_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_policy_branch_rule",
        "provider": "okta",
        "description": "Update a branch rule (GET then PUT). Only the fields you pass change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "branch_rule_id": _branch_rule_id_prop(),
                "name": {"type": "string", "description": "Rule name"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 1 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Okta conditions object deciding when the rule applies",
                },
                "actions": {
                    "type": "object",
                    "description": "Okta actions object applied when the rule matches",
                },
            },
            "required": ["policy_id", "branch_id", "branch_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_policy_branch_rule",
        "provider": "okta",
        "description": "Remove a staged rule from a policy branch. The live policy is unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "branch_rule_id": _branch_rule_id_prop(),
            },
            "required": ["policy_id", "branch_id", "branch_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_policy_branch_rule",
        "provider": "okta",
        "description": "Mark a staged rule in a policy branch as active.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "branch_rule_id": _branch_rule_id_prop(),
            },
            "required": ["policy_id", "branch_id", "branch_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_policy_branch_rule",
        "provider": "okta",
        "description": "Mark a staged rule in a policy branch as inactive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "branch_id": _branch_id_prop(),
                "branch_rule_id": _branch_rule_id_prop(),
            },
            "required": ["policy_id", "branch_id", "branch_rule_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_history",
        "provider": "okta",
        "description": "List the promoted branches that make up a policy's history.",
        "parameter_schema": {
            "type": "object",
            "properties": {"policy_id": _policy_id_prop()},
            "required": ["policy_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_policy_history_entry",
        "provider": "okta",
        "description": "Get the policy state saved at one point in its history.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "history_branch_id": _history_branch_id_prop(),
            },
            "required": ["policy_id", "history_branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.rollback_policy",
        "provider": "okta",
        "description": "Restore a policy to a history entry. Changes how users sign in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "history_branch_id": _history_branch_id_prop(),
                "comments": {
                    "type": "string",
                    "description": "Note recorded with this change in the branch history",
                },
            },
            "required": ["policy_id", "history_branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_policy_history_rules",
        "provider": "okta",
        "description": "List the rules recorded in a policy history entry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": _policy_id_prop(),
                "history_branch_id": _history_branch_id_prop(),
            },
            "required": ["policy_id", "history_branch_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_authenticator_groups",
        "provider": "okta",
        "description": "List authenticator groups used in policy rules.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_authenticator_group",
        "provider": "okta",
        "description": "Group authenticators that an enrollment policy can require users to enroll in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Group name"},
                "description": {
                    "type": "string",
                    "description": "What the group is for",
                },
                "authenticators": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Authenticators in the group, each as an object with key or id",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_authenticator_group",
        "provider": "okta",
        "description": "Get an authenticator group's name and member authenticators.",
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_group_id": _authenticator_group_id_prop()},
            "required": ["authenticator_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_authenticator_group",
        "provider": "okta",
        "description": "Replace an authenticator group's name and member authenticators.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "authenticator_group_id": _authenticator_group_id_prop(),
                "name": {"type": "string", "description": "Group name"},
                "description": {
                    "type": "string",
                    "description": "What the group is for",
                },
                "authenticators": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Authenticators in the group, each as an object with key or id",
                },
            },
            "required": ["authenticator_group_id", "name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_authenticator_group",
        "provider": "okta",
        "description": "Delete an authenticator group not used by a policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"authenticator_group_id": _authenticator_group_id_prop()},
            "required": ["authenticator_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_users_with_roles",
        "provider": "okta",
        "description": "List users who hold at least one admin role.",
        "parameter_schema": {"type": "object", "properties": {"after": _AFTER_PROP}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_role_governance",
        "provider": "okta",
        "description": "List how a user got an admin role: direct, group, or governance grant.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_role_governance_grant",
        "provider": "okta",
        "description": "Get one governance source of a user's admin role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "governance_grant_id": _governance_grant_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "governance_grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_role_governance_grant_resources",
        "provider": "okta",
        "description": "List the resources a governance grant gives a user's admin role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "governance_grant_id": _governance_grant_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "governance_grant_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_group_role",
        "provider": "okta",
        "description": "Get one admin role assignment of a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
            },
            "required": ["group_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_client_roles",
        "provider": "okta",
        "description": "List admin roles assigned to a service app's OAuth client.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                }
            },
            "required": ["oauth_client_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_client_role",
        "provider": "okta",
        "description": "Assign an admin role to a service app's OAuth client. High blast radius.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "type": {
                    "type": "string",
                    "description": "Standard role type such as READ_ONLY_ADMIN, or CUSTOM",
                },
                "role": {
                    "type": "string",
                    "description": "Custom role ID when type is CUSTOM, from okta.list_custom_roles",
                },
                "resource-set": {
                    "type": "string",
                    "description": "Resource set ID when type is CUSTOM, from okta.list_resource_sets",
                },
            },
            "required": ["oauth_client_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_client_role",
        "provider": "okta",
        "description": "Get one admin role assignment of an OAuth client.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
            },
            "required": ["oauth_client_id", "client_role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_client_role",
        "provider": "okta",
        "description": "Remove an admin role from an OAuth client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
            },
            "required": ["oauth_client_id", "client_role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_role_app_targets",
        "provider": "okta",
        "description": "List the apps an APP_ADMIN role of a user is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_all_apps_to_user_role",
        "provider": "okta",
        "description": "Let a user's APP_ADMIN role manage every app again (clear app targets).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_user_role_app_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a user to every instance of one catalog app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": ["user_id", "role_assignment_id", "catalog_app_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_user_role_app_target",
        "provider": "okta",
        "description": "Remove a catalog app from an APP_ADMIN role target list of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": ["user_id", "role_assignment_id", "catalog_app_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_user_role_app_instance_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a user to one app instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "catalog_app_name", "app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_user_role_app_instance_target",
        "provider": "okta",
        "description": "Remove an app instance from an APP_ADMIN role target list of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "catalog_app_name", "app_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_role_group_targets",
        "provider": "okta",
        "description": "List the groups a USER_ADMIN or HELP_DESK_ADMIN role of a user is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_user_role_group_target",
        "provider": "okta",
        "description": "Limit a group-scoped admin role of a user to a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "target_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_user_role_group_target",
        "provider": "okta",
        "description": "Remove a group from an admin role target list of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_assignment_id": _user_role_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": ["user_id", "role_assignment_id", "target_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_role_app_targets",
        "provider": "okta",
        "description": "List the apps an APP_ADMIN role of a group is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["group_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_role_app_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a group to every instance of one catalog app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": ["group_id", "role_assignment_id", "catalog_app_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_group_role_app_target",
        "provider": "okta",
        "description": "Remove a catalog app from an APP_ADMIN role target list of a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": ["group_id", "role_assignment_id", "catalog_app_name"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_role_app_instance_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a group to one app instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": [
                "group_id",
                "role_assignment_id",
                "catalog_app_name",
                "app_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_group_role_app_instance_target",
        "provider": "okta",
        "description": "Remove an app instance from an APP_ADMIN role target list of a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": [
                "group_id",
                "role_assignment_id",
                "catalog_app_name",
                "app_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_group_role_group_targets",
        "provider": "okta",
        "description": "List the groups a USER_ADMIN or HELP_DESK_ADMIN role of a group is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["group_id", "role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_group_role_group_target",
        "provider": "okta",
        "description": "Limit a group-scoped admin role of a group to a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": ["group_id", "role_assignment_id", "target_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_group_role_group_target",
        "provider": "okta",
        "description": "Remove a group from an admin role target list of a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "role_assignment_id": _group_role_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": ["group_id", "role_assignment_id", "target_group_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_client_role_app_targets",
        "provider": "okta",
        "description": "List the apps an APP_ADMIN role of a client is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["oauth_client_id", "client_role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_client_role_app_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a client to every instance of one catalog app.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "catalog_app_name",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_client_role_app_target",
        "provider": "okta",
        "description": "Remove a catalog app from an APP_ADMIN role target list of a client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "catalog_app_name",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_client_role_app_instance_target",
        "provider": "okta",
        "description": "Limit an APP_ADMIN role of a client to one app instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "catalog_app_name",
                "app_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_client_role_app_instance_target",
        "provider": "okta",
        "description": "Remove an app instance from an APP_ADMIN role target list of a client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "catalog_app_name": {
                    "type": "string",
                    "description": "App catalog name, such as salesforce or okta_org2org, from an app's name",
                },
                "app_id": _app_id_prop(),
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "catalog_app_name",
                "app_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_client_role_group_targets",
        "provider": "okta",
        "description": "List the groups a USER_ADMIN or HELP_DESK_ADMIN role of a client is limited to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["oauth_client_id", "client_role_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.assign_client_role_group_target",
        "provider": "okta",
        "description": "Limit a group-scoped admin role of a client to a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "target_group_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unassign_client_role_group_target",
        "provider": "okta",
        "description": "Remove a group from an admin role target list of a client.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauth_client_id": {
                    "type": "string",
                    "description": "OAuth client ID of a service app, from the app's credentials.oauthClient.client_id",
                },
                "client_role_assignment_id": _client_role_assignment_id_prop(),
                "target_group_id": _group_id_prop(),
            },
            "required": [
                "oauth_client_id",
                "client_role_assignment_id",
                "target_group_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_role_targets",
        "provider": "okta",
        "description": "List a user's role targets by role type or encoded custom role ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "role_ref": {
                    "type": "string",
                    "description": "Role type such as USER_ADMIN, or an encoded custom role ID",
                },
                "assignmentType": {
                    "type": "string",
                    "description": "Only targets from this kind of assignment",
                    "enum": ["USER", "GROUP"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            "required": ["user_id", "role_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_role_subscriptions",
        "provider": "okta",
        "description": "List the admin notification subscriptions of an admin role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_ref": {
                    "type": "string",
                    "description": "Standard role type such as SUPER_ADMIN, or a custom role ID from okta.list_custom_roles",
                }
            },
            "required": ["role_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_role_subscription",
        "provider": "okta",
        "description": "Get one notification subscription of an admin role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_ref": {
                    "type": "string",
                    "description": "Standard role type such as SUPER_ADMIN, or a custom role ID from okta.list_custom_roles",
                },
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["role_ref", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.subscribe_role_notification",
        "provider": "okta",
        "description": "Subscribe an admin role to a notification type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_ref": {
                    "type": "string",
                    "description": "Standard role type such as SUPER_ADMIN, or a custom role ID from okta.list_custom_roles",
                },
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["role_ref", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unsubscribe_role_notification",
        "provider": "okta",
        "description": "Unsubscribe an admin role from a notification type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_ref": {
                    "type": "string",
                    "description": "Standard role type such as SUPER_ADMIN, or a custom role ID from okta.list_custom_roles",
                },
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["role_ref", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_subscriptions",
        "provider": "okta",
        "description": "List the admin notification subscriptions of an admin user.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_subscription",
        "provider": "okta",
        "description": "Get one notification subscription of an admin user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["user_id", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.subscribe_user_notification",
        "provider": "okta",
        "description": "Subscribe an admin user to a notification type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["user_id", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.unsubscribe_user_notification",
        "provider": "okta",
        "description": "Unsubscribe an admin user from a notification type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "notification_type": {
                    "type": "string",
                    "description": "Admin notification type, such as OKTA_ANNOUNCEMENT, IWA_AGENT, or RATELIMIT_NOTIFICATION",
                },
            },
            "required": ["user_id", "notification_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_user",
        "provider": "okta",
        "description": "Replace a user's profile (PUT /users/{id}); profile fields you omit are cleared.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "strict": {
                    "type": "string",
                    "description": "Pass true to check the password against history and policy",
                    "enum": ["true", "false"],
                },
                "profile": {
                    "type": "object",
                    "description": "Full user profile; must include login, email, firstName, and lastName",
                },
                "credentials": {
                    "type": "object",
                    "description": "Credentials to set, such as password or recovery_question; never returned",
                },
                "type": {
                    "type": "object",
                    "description": "User type to switch to, as an object with id from okta.list_user_types",
                },
                "realmId": {
                    "type": "string",
                    "description": "Realm ID to move the user to, from okta.list_realms",
                },
            },
            "required": ["user_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.clear_user_chrome_data",
        "provider": "okta",
        "description": "Clear browsing data in the user's Okta-managed Chrome profiles.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_group_rules",
        "provider": "okta",
        "description": "List the group rules that put a user in a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _group_id_prop(), "user_id": _user_id_prop()},
            "required": ["group_id", "user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_authenticator_enrollments",
        "provider": "okta",
        "description": "List a user's enrolled authenticators with type, status and masked identifiers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "discloseIdentifiers": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["phone"]},
                    "description": "Pass phone to include the real phone number instead of a masked one",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.enroll_user_phone_authenticator",
        "provider": "okta",
        "description": "Enroll a phone number for a user, already activated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "authenticatorId": {
                    "type": "string",
                    "description": "ID of the phone authenticator, from okta.list_authenticators",
                },
                "profile": {
                    "type": "object",
                    "description": "Phone profile: phoneNumber in E.164 format",
                },
            },
            "required": ["user_id", "authenticatorId", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_authenticator_enrollment",
        "provider": "okta",
        "description": "Get a user's enrolled authenticator with type, status and masked identifier.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "enrollment_id": _enrollment_id_prop(),
                "discloseIdentifiers": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["phone"]},
                    "description": "Pass phone to include the real phone number instead of a masked one",
                },
            },
            "required": ["user_id", "enrollment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_user_authenticator_enrollment",
        "provider": "okta",
        "description": "Unenroll a user from an authenticator. They must enroll again to use it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "enrollment_id": _enrollment_id_prop(),
            },
            "required": ["user_id", "enrollment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_classification",
        "provider": "okta",
        "description": "Get whether a user is classified as STANDARD or LITE.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_user_classification",
        "provider": "okta",
        "description": "Classify a user as STANDARD or LITE.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "type": {
                    "type": "string",
                    "description": "Classification",
                    "enum": ["STANDARD", "LITE"],
                },
            },
            "required": ["user_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_risk",
        "provider": "okta",
        "description": "Get a user's risk level and reason.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upsert_user_risk",
        "provider": "okta",
        "description": "Set a user's risk level, which risk-based policies act on.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "riskLevel": {
                    "type": "string",
                    "description": "Risk level",
                    "enum": ["LOW", "MEDIUM", "HIGH"],
                },
                "riskReason": {
                    "type": "string",
                    "description": "Why the level was set, shown in the System Log",
                },
            },
            "required": ["user_id", "riskLevel"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_client_token",
        "provider": "okta",
        "description": "Get one refresh token a user holds for a client (metadata only).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "client_id": _client_id_prop(),
                "token_id": _user_token_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Pass scope to embed the token's scope objects",
                    "enum": ["scope"],
                },
            },
            "required": ["user_id", "client_id", "token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.enroll_user_factor",
        "provider": "okta",
        "description": "Enroll a factor for a user (POST /users/{id}/factors). TOTP seeds are not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "updatePhone": {
                    "type": "string",
                    "description": "Pass true to replace the phone of an existing sms or call factor",
                    "enum": ["true", "false"],
                },
                "templateId": {
                    "type": "string",
                    "description": "SMS template ID for the activation message, from okta.list_sms_templates",
                },
                "tokenLifetimeSeconds": {
                    "type": "integer",
                    "description": "Seconds the activation code is valid, 1 to 86400",
                },
                "activate": {
                    "type": "string",
                    "description": "Pass true to activate an sms, call, or email factor without a code",
                    "enum": ["true", "false"],
                },
                "factorType": {
                    "type": "string",
                    "description": "Factor type",
                    "enum": [
                        "sms",
                        "call",
                        "email",
                        "push",
                        "question",
                        "token",
                        "token:hardware",
                        "token:software:totp",
                        "u2f",
                        "web",
                        "webauthn",
                    ],
                },
                "provider": {
                    "type": "string",
                    "description": "Factor provider, such as OKTA, GOOGLE, RSA, SYMANTEC, or YUBICO",
                },
                "profile": {
                    "type": "object",
                    "description": "Factor profile, such as phoneNumber, email, or question and answer",
                },
            },
            "required": ["user_id", "factorType", "provider"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_user_security_questions",
        "provider": "okta",
        "description": "List the security questions a user can pick for a question factor.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_user_factor",
        "provider": "okta",
        "description": "Activate a pending factor with the code the user received.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
                "passCode": {
                    "type": "string",
                    "description": "One-time code the user received or their app shows",
                },
                "attestation": {
                    "type": "string",
                    "description": "WebAuthn attestation object, base64, from the browser",
                },
                "clientData": {
                    "type": "string",
                    "description": "WebAuthn or U2F client data, base64, from the browser",
                },
                "registrationData": {
                    "type": "string",
                    "description": "U2F registration data, base64, from the browser",
                },
            },
            "required": ["user_id", "factor_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.resend_user_factor_enrollment",
        "provider": "okta",
        "description": "Resend the activation code of a pending sms, call, or email factor.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
                "templateId": {
                    "type": "string",
                    "description": "SMS template ID for the message, from okta.list_sms_templates",
                },
                "factorType": {
                    "type": "string",
                    "description": "Factor type",
                    "enum": ["sms", "call", "email"],
                },
            },
            "required": ["user_id", "factor_id", "factorType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_user_factor_transaction",
        "provider": "okta",
        "description": "Poll a push verification: WAITING, SUCCESS, REJECTED, or TIMEOUT.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
                "transaction_id": {
                    "type": "string",
                    "description": "Push transaction ID, from the poll link returned by okta.verify_user_factor",
                },
            },
            "required": ["user_id", "factor_id", "transaction_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_user_factor",
        "provider": "okta",
        "description": "Challenge a user's factor (sends a push, SMS, or call) or check a code they give.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "factor_id": _factor_id_prop(),
                "templateId": {
                    "type": "string",
                    "description": "SMS template ID for the challenge, from okta.list_sms_templates",
                },
                "tokenLifetimeSeconds": {
                    "type": "integer",
                    "description": "Seconds the challenge code is valid, 1 to 86400",
                },
                "passCode": {
                    "type": "string",
                    "description": "Code the user gives; omit to send a new challenge",
                },
                "answer": {
                    "type": "string",
                    "description": "Answer the user gives to their security question",
                },
                "nextPassCode": {
                    "type": "string",
                    "description": "Next code of a token factor in next-code mode",
                },
            },
            "required": ["user_id", "factor_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_yubikey_tokens",
        "provider": "okta",
        "description": "List YubiKey OTP tokens uploaded to the org.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'Filter expression, such as profile.serial eq "000003632071"',
                },
                "expand": {
                    "type": "string",
                    "description": "Pass user to embed the assigned user",
                    "enum": ["user"],
                },
                "sortBy": {
                    "type": "string",
                    "description": "Sort field, such as profile.serial or created",
                },
                "sortOrder": {
                    "type": "string",
                    "description": "Sort order",
                    "enum": ["ASC", "DESC"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_yubikey_token",
        "provider": "okta",
        "description": "Get a YubiKey OTP token's serial number, status and the user it is assigned to.",
        "parameter_schema": {
            "type": "object",
            "properties": {"yubikey_token_id": _yubikey_token_id_prop()},
            "required": ["yubikey_token_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_webauthn_preregistrations",
        "provider": "okta",
        "description": "List a user's preregistered WebAuthn (YubiKey) factors.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_webauthn_preregistration",
        "provider": "okta",
        "description": "Delete a preregistered WebAuthn factor of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "webauthn_enrollment_id": _webauthn_enrollment_id_prop(),
            },
            "required": ["user_id", "webauthn_enrollment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.mark_webauthn_preregistration_error",
        "provider": "okta",
        "description": "Mark a preregistered WebAuthn factor as failed in fulfillment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "webauthn_enrollment_id": _webauthn_enrollment_id_prop(),
            },
            "required": ["user_id", "webauthn_enrollment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.initiate_webauthn_fulfillment",
        "provider": "okta",
        "description": "Ask Yubico to ship a preregistered security key to a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "Okta user ID, from okta.list_users",
                },
                "fulfillmentProvider": {
                    "type": "string",
                    "description": "Fulfillment provider",
                    "enum": ["yubico"],
                },
                "fulfillmentData": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Order details for the provider, such as productId and customizationId",
                },
            },
            "required": ["userId", "fulfillmentProvider"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.enroll_webauthn_preregistration",
        "provider": "okta",
        "description": "Start preregistering a WebAuthn security key for a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "Okta user ID, from okta.list_users",
                },
                "fulfillmentProvider": {
                    "type": "string",
                    "description": "Fulfillment provider",
                    "enum": ["yubico"],
                },
                "enrollmentRpIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Relying party IDs to register the key for",
                },
                "yubicoTransportKeyJWK": {
                    "type": "object",
                    "description": "Yubico transport public key as a JWK",
                },
            },
            "required": ["userId", "fulfillmentProvider"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_webauthn_preregistration",
        "provider": "okta",
        "description": "Finish preregistering a WebAuthn security key with Yubico's response.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "Okta user ID, from okta.list_users",
                },
                "fulfillmentProvider": {
                    "type": "string",
                    "description": "Fulfillment provider",
                    "enum": ["yubico"],
                },
                "serial": {
                    "type": "string",
                    "description": "Security key serial number",
                },
                "version": {
                    "type": "string",
                    "description": "Security key firmware version",
                },
                "credResponses": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Credential responses returned by Yubico",
                },
                "pinResponseJwe": {
                    "type": "string",
                    "description": "Encrypted PIN response from Yubico",
                },
                "yubicoSigningJwks": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Yubico signing public keys as JWKs",
                },
            },
            "required": ["userId", "fulfillmentProvider"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.send_webauthn_preregistration_pin",
        "provider": "okta",
        "description": "Email the user the PIN of their preregistered security key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "Okta user ID, from okta.list_users",
                },
                "authenticatorEnrollmentId": {
                    "type": "string",
                    "description": "Enrollment ID, from okta.list_webauthn_preregistrations",
                },
                "fulfillmentProvider": {
                    "type": "string",
                    "description": "Fulfillment provider",
                    "enum": ["yubico"],
                },
            },
            "required": ["userId", "authenticatorEnrollmentId", "fulfillmentProvider"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_authenticator_enrollments",
        "provider": "okta",
        "description": "List the authenticators, such as Okta Verify, enrolled on a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_capabilities",
        "provider": "okta",
        "description": "Get what a device supports, such as Device-Bound SSO.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_sessions",
        "provider": "okta",
        "description": "List Device-Bound SSO sessions on a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {"device_id": _device_id_prop()},
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_os_accounts",
        "provider": "okta",
        "description": "List the operating system accounts on a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "expand": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "users",
                            "account_linked_enrollments",
                            "offlineFactors",
                        ],
                    },
                    "description": "Related data to embed; offlineFactors needs account_linked_enrollments",
                },
            },
            "required": ["device_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_os_account",
        "provider": "okta",
        "description": "Get an OS account's platform, status and last-seen time on a device.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "os_account_id": _os_account_id_prop(),
                "expand": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "users",
                            "account_linked_enrollments",
                            "offlineFactors",
                        ],
                    },
                    "description": "Related data to embed; offlineFactors needs account_linked_enrollments",
                },
            },
            "required": ["device_id", "os_account_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_os_account_capabilities",
        "provider": "okta",
        "description": "Get the capability readiness of an OS account, such as Desktop Password Sync.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_id": _device_id_prop(),
                "os_account_id": _os_account_id_prop(),
            },
            "required": ["device_id", "os_account_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_device_posture_checks",
        "provider": "okta",
        "description": "List custom device posture checks with their platform and query.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_default_device_posture_checks",
        "provider": "okta",
        "description": "List the device posture checks that Okta ships, such as disk encryption.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_device_posture_check",
        "provider": "okta",
        "description": "Create a custom device posture check (osquery).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Check name"},
                "description": {
                    "type": "string",
                    "description": "What the check verifies",
                },
                "platform": {
                    "type": "string",
                    "description": "Operating system",
                    "enum": ["MACOS", "WINDOWS"],
                },
                "type": {
                    "type": "string",
                    "description": "Check type",
                    "enum": ["CUSTOM", "BUILTIN"],
                },
                "query": {
                    "type": "string",
                    "description": "osquery SQL that returns the check result",
                },
                "variableName": {
                    "type": "string",
                    "description": "Name used to reference the check in device assurance policies",
                },
                "mappingType": {
                    "type": "string",
                    "description": "How the result is evaluated",
                    "enum": ["CHECKBOX", "TEXTBOX"],
                },
                "remediationSettings": {
                    "type": "object",
                    "description": "Message and link shown to users who fail the check",
                },
            },
            "required": ["name", "platform", "query", "variableName", "mappingType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_device_posture_check",
        "provider": "okta",
        "description": "Get a device posture check's platform, query and remediation settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"posture_check_id": _posture_check_id_prop()},
            "required": ["posture_check_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_device_posture_check",
        "provider": "okta",
        "description": "Replace a custom posture check's name, query and remediation settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "posture_check_id": _posture_check_id_prop(),
                "name": {"type": "string", "description": "Check name"},
                "description": {
                    "type": "string",
                    "description": "What the check verifies",
                },
                "platform": {
                    "type": "string",
                    "description": "Operating system",
                    "enum": ["MACOS", "WINDOWS"],
                },
                "type": {
                    "type": "string",
                    "description": "Check type",
                    "enum": ["CUSTOM", "BUILTIN"],
                },
                "query": {
                    "type": "string",
                    "description": "osquery SQL that returns the check result",
                },
                "variableName": {
                    "type": "string",
                    "description": "Name used to reference the check in device assurance policies",
                },
                "mappingType": {
                    "type": "string",
                    "description": "How the result is evaluated",
                    "enum": ["CHECKBOX", "TEXTBOX"],
                },
                "remediationSettings": {
                    "type": "object",
                    "description": "Message and link shown to users who fail the check",
                },
            },
            "required": [
                "posture_check_id",
                "name",
                "platform",
                "query",
                "variableName",
                "mappingType",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_device_posture_check",
        "provider": "okta",
        "description": "Delete a custom device posture check. Assurance policies can no longer use it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"posture_check_id": _posture_check_id_prop()},
            "required": ["posture_check_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_proximity_provider_types",
        "provider": "okta",
        "description": "List proximity provider types available for passwordless sign-in.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_proximity_provider",
        "provider": "okta",
        "description": "Get the supported items of a proximity provider type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "proximity_provider_type": {
                    "type": "string",
                    "description": "Proximity provider type, from okta.list_proximity_provider_types",
                }
            },
            "required": ["proximity_provider_type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_push_providers",
        "provider": "okta",
        "description": "List APNs and FCM push providers for custom authenticator apps.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Only providers of this type",
                    "enum": ["APNS", "FCM"],
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_push_provider",
        "provider": "okta",
        "description": "Add an APNs or FCM push provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Push provider name"},
                "providerType": {
                    "type": "string",
                    "description": "Provider type",
                    "enum": ["APNS", "FCM"],
                },
                "configuration": {
                    "type": "object",
                    "description": "APNS: keyId, teamId, tokenSigningKey; FCM: serviceAccountJson. Keys are never returned",
                },
            },
            "required": ["name", "providerType", "configuration"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_push_provider",
        "provider": "okta",
        "description": "Get a push provider's name and type. APNs and FCM signing keys are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"push_provider_id": _push_provider_id_prop()},
            "required": ["push_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_push_provider",
        "provider": "okta",
        "description": "Replace a push provider's name and APNs or FCM configuration.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "push_provider_id": _push_provider_id_prop(),
                "name": {"type": "string", "description": "Push provider name"},
                "providerType": {
                    "type": "string",
                    "description": "Provider type",
                    "enum": ["APNS", "FCM"],
                },
                "configuration": {
                    "type": "object",
                    "description": "APNS: keyId, teamId, tokenSigningKey; FCM: serviceAccountJson. Keys are never returned",
                },
            },
            "required": ["push_provider_id", "name", "providerType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_push_provider",
        "provider": "okta",
        "description": "Delete a push provider not used by a custom authenticator.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"push_provider_id": _push_provider_id_prop()},
            "required": ["push_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_telephony_providers",
        "provider": "okta",
        "description": "List custom telephony providers. Auth tokens are not returned.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_telephony_provider",
        "provider": "okta",
        "description": "Add a Twilio or Telesign account for SMS and voice.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "providerName": {
                    "type": "string",
                    "description": "Telephony vendor",
                    "enum": ["TWILIO", "TELESIGN"],
                },
                "providerCapability": {
                    "type": "string",
                    "description": "What the provider sends",
                    "enum": ["ALL"],
                },
                "providerSid": {
                    "type": "string",
                    "description": "Vendor account SID or customer ID",
                },
                "providerAuthToken": {
                    "type": "string",
                    "description": "Vendor API auth token; sent once, never returned",
                },
                "providerSettings": {
                    "type": "object",
                    "description": "Vendor settings, such as messagingServiceSid or from numbers",
                },
            },
            "required": ["providerName", "providerSid", "providerAuthToken"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_telephony_provider",
        "provider": "okta",
        "description": "Get a custom telephony provider's type and settings. The auth token is removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"telephony_provider_id": _telephony_provider_id_prop()},
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_telephony_provider",
        "provider": "okta",
        "description": "Change a telephony provider's SID, token, or settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "telephony_provider_id": _telephony_provider_id_prop(),
                "providerSid": {
                    "type": "string",
                    "description": "Vendor account SID or customer ID",
                },
                "providerAuthToken": {
                    "type": "string",
                    "description": "Vendor API auth token; sent once, never returned",
                },
                "providerSettings": {
                    "type": "object",
                    "description": "Vendor settings, such as messagingServiceSid or from numbers",
                },
            },
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_telephony_provider",
        "provider": "okta",
        "description": "Delete an inactive custom telephony provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"telephony_provider_id": _telephony_provider_id_prop()},
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_telephony_provider",
        "provider": "okta",
        "description": "Send Okta's SMS and voice messages through this custom telephony provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"telephony_provider_id": _telephony_provider_id_prop()},
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_telephony_provider",
        "provider": "okta",
        "description": "Stop using this telephony provider. Okta sends messages through its default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"telephony_provider_id": _telephony_provider_id_prop()},
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.set_primary_telephony_provider",
        "provider": "okta",
        "description": "Make a telephony provider the primary one for SMS and voice.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"telephony_provider_id": _telephony_provider_id_prop()},
            "required": ["telephony_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.test_telephony_provider",
        "provider": "okta",
        "description": "Send a test SMS or call through a telephony provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "telephony_provider_id": _telephony_provider_id_prop(),
                "phoneNumber": {
                    "type": "string",
                    "description": "Phone number to send the test to, in E.164 format",
                },
                "countryCodeIso2": {
                    "type": "string",
                    "description": "Two-letter country code of the number, such as US",
                },
                "factor": {
                    "type": "string",
                    "description": "Message channel",
                    "enum": ["SMS", "CALL"],
                },
            },
            "required": ["telephony_provider_id", "phoneNumber", "factor"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_certificate_authorities",
        "provider": "okta",
        "description": "List the org's device certificate authorities.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "description": "Only authorities of this type, such as OKTA_MANAGED or BYO",
                },
                "caType": {
                    "type": "string",
                    "description": "Only root or intermediate authorities, such as ROOT",
                },
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed, as documented for this endpoint",
                },
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_certificate_authority",
        "provider": "okta",
        "description": "Get a certificate authority's name, type, status and certificate chain.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop(),
                "expand": {
                    "type": "string",
                    "description": "Related objects to embed in the response, as documented for this endpoint",
                },
            },
            "required": ["certificate_authority_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_certificate_authority_certificates",
        "provider": "okta",
        "description": "List the certificates a certificate authority holds, with serial and validity.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop()
            },
            "required": ["certificate_authority_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_certificate_authority_certificate",
        "provider": "okta",
        "description": "Get one CA certificate with its serial, subject and validity dates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop(),
                "ski": {
                    "type": "string",
                    "description": "Subject key identifier of the certificate, from okta.list_certificate_authority_certificates",
                },
            },
            "required": ["certificate_authority_id", "ski"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_registration_authorities",
        "provider": "okta",
        "description": "List the registration authorities (such as SCEP endpoints) of a certificate authority.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop()
            },
            "required": ["certificate_authority_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_registration_authority",
        "provider": "okta",
        "description": "Get a registration authority's name, CA and enrollment settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop(),
                "registration_authority_id": {
                    "type": "string",
                    "description": "Registration authority ID, from okta.list_registration_authorities",
                },
            },
            "required": ["certificate_authority_id", "registration_authority_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.renew_certificate_authority",
        "provider": "okta",
        "description": "Move SCEP configurations onto a CA's pre-generated replacement certificate.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "certificate_authority_id": _certificate_authority_id_prop(),
                "parallelConfigs": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Configs that keep the old and new CA valid in parallel",
                },
                "rolloverConfigIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Config IDs to roll over to the new CA",
                },
            },
            "required": ["certificate_authority_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_certificate_authority_mappings",
        "provider": "okta",
        "description": "Replace every certificate authority mapping for a scope.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "description": "Where the mappings apply, such as DEVICE_ASSURANCE or a device integration ID",
                },
                "mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Mappings, each with a certificateAuthorityId",
                },
            },
            "required": ["scope", "mappings"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_scope_certificate_authorities",
        "provider": "okta",
        "description": "List the CAs eligible for a scope, with the mapping on the one in use.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "description": "Where the mappings apply, such as DEVICE_ASSURANCE or a device integration ID",
                }
            },
            "required": ["scope"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_app_authenticator_configuration",
        "provider": "okta",
        "description": "Get the public custom authenticator configuration for an OAuth client.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "oauthClientId": {
                    "type": "string",
                    "description": "OAuth client ID of the custom authenticator app",
                }
            },
            "required": ["oauthClientId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_realms",
        "provider": "okta",
        "description": "List realms (separate user populations in one org).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": {
                    "type": "string",
                    "description": 'SCIM filter, such as profile.name sw "Partner"',
                },
                "sortBy": {
                    "type": "string",
                    "description": "Sort field, such as profile.name",
                },
                "sortOrder": {
                    "type": "string",
                    "description": "Sort order",
                    "enum": ["asc", "desc"],
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_realm",
        "provider": "okta",
        "description": "Add a realm that partitions users for delegated admin. Returns its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "object",
                    "description": "Realm profile: name, and realmType such as PARTNER or DEFAULT",
                }
            },
            "required": ["profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_realm",
        "provider": "okta",
        "description": "Get a realm's name, type and whether it is the default realm.",
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_id": _realm_id_prop()},
            "required": ["realm_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_realm",
        "provider": "okta",
        "description": "Replace a realm's profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_id": _realm_id_prop(),
                "profile": {
                    "type": "object",
                    "description": "Realm profile: name, and realmType such as PARTNER or DEFAULT",
                },
            },
            "required": ["realm_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_realm",
        "provider": "okta",
        "description": "Delete a realm that has no users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_id": _realm_id_prop()},
            "required": ["realm_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_realm_assignments",
        "provider": "okta",
        "description": "List rules that place users into realms.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_realm_assignment",
        "provider": "okta",
        "description": "Add a rule that places matching users into a realm. Returns the rule with its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Assignment rule name"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 0 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Which users match: profileSourceId and an expression",
                },
                "actions": {
                    "type": "object",
                    "description": "Where matching users go: assignUserToRealm with realmId",
                },
            },
            "required": ["name", "conditions", "actions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_realm_assignment_operations",
        "provider": "okta",
        "description": "List past and running realm assignment runs.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.execute_realm_assignment",
        "provider": "okta",
        "description": "Run a realm assignment rule against existing users now.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "assignmentId": {
                    "type": "string",
                    "description": "Realm assignment ID, from okta.list_realm_assignments",
                }
            },
            "required": ["assignmentId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_realm_assignment",
        "provider": "okta",
        "description": "Get a realm assignment rule's conditions, target realm, priority and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_assignment_id": _realm_assignment_id_prop()},
            "required": ["realm_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_realm_assignment",
        "provider": "okta",
        "description": "Replace a realm assignment rule's name, conditions, target realm and priority.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_assignment_id": _realm_assignment_id_prop(),
                "name": {"type": "string", "description": "Assignment rule name"},
                "priority": {
                    "type": "integer",
                    "description": "Evaluation order, where 0 is evaluated first",
                },
                "conditions": {
                    "type": "object",
                    "description": "Which users match: profileSourceId and an expression",
                },
                "actions": {
                    "type": "object",
                    "description": "Where matching users go: assignUserToRealm with realmId",
                },
            },
            "required": ["realm_assignment_id", "name", "conditions", "actions"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_realm_assignment",
        "provider": "okta",
        "description": "Delete an inactive realm assignment rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_assignment_id": _realm_assignment_id_prop()},
            "required": ["realm_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_realm_assignment",
        "provider": "okta",
        "description": "Turn on a realm assignment rule so it starts placing users into its realm.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_assignment_id": _realm_assignment_id_prop()},
            "required": ["realm_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_realm_assignment",
        "provider": "okta",
        "description": "Turn off a realm assignment rule. Users already placed stay in their realm.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"realm_assignment_id": _realm_assignment_id_prop()},
            "required": ["realm_assignment_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_identity_source_group",
        "provider": "okta",
        "description": "Add a group to a custom identity source for Okta to import.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "externalId": {
                    "type": "string",
                    "description": "Group's ID in the source system",
                },
                "profile": {
                    "type": "object",
                    "description": "Profile attributes, keyed by the identity source attribute name",
                },
            },
            "required": ["identity_source_id", "externalId", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_source_group",
        "provider": "okta",
        "description": "Get a group's external ID and profile in a custom identity source.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
            },
            "required": ["identity_source_id", "source_group_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_identity_source_group",
        "provider": "okta",
        "description": "Change a group's profile fields in a custom identity source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
                "externalId": {
                    "type": "string",
                    "description": "Group's ID in the source system",
                },
                "profile": {
                    "type": "object",
                    "description": "Profile attributes, keyed by the identity source attribute name",
                },
            },
            "required": ["identity_source_id", "source_group_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_identity_source_group",
        "provider": "okta",
        "description": "Remove a group from a custom identity source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
            },
            "required": ["identity_source_id", "source_group_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_source_group_members",
        "provider": "okta",
        "description": "List the external IDs of users in a custom identity source group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
                "after": _AFTER_PROP,
            },
            "required": ["identity_source_id", "source_group_ref"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.add_identity_source_group_member",
        "provider": "okta",
        "description": "Put identity source users into a custom identity source group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
                "memberExternalId": {
                    "type": "string",
                    "description": "External ID of the user to add",
                },
            },
            "required": ["identity_source_id", "source_group_ref", "memberExternalId"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.remove_identity_source_group_member",
        "provider": "okta",
        "description": "Take identity source users out of a custom identity source group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "source_group_ref": {
                    "type": "string",
                    "description": "Okta group ID or external ID of the identity source group",
                },
                "member_external_id": {
                    "type": "string",
                    "description": "External ID of the member to remove",
                },
            },
            "required": [
                "identity_source_id",
                "source_group_ref",
                "member_external_id",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_identity_source_sessions",
        "provider": "okta",
        "description": "List open import sessions of a custom identity source.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                }
            },
            "required": ["identity_source_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_identity_source_session",
        "provider": "okta",
        "description": "Open an import session for a custom identity source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                }
            },
            "required": ["identity_source_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_source_session",
        "provider": "okta",
        "description": "Get an identity source import session's status and import type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
            },
            "required": ["identity_source_id", "identity_source_session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_identity_source_session",
        "provider": "okta",
        "description": "Cancel and delete an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
            },
            "required": ["identity_source_id", "identity_source_session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_upsert",
        "provider": "okta",
        "description": "Upload users to create or update in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "entityType": {
                    "type": "string",
                    "description": "Entity type",
                    "enum": ["USERS"],
                },
                "profiles": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "User records, each with externalId and profile",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "profiles",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_delete",
        "provider": "okta",
        "description": "Upload users to delete in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "entityType": {
                    "type": "string",
                    "description": "Entity type",
                    "enum": ["USERS"],
                },
                "profiles": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "User records to delete, each with externalId",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "profiles",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_groups_upsert",
        "provider": "okta",
        "description": "Upload groups to create or update in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "profiles": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Group records, each with externalId and profile",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "profiles",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_groups_delete",
        "provider": "okta",
        "description": "Upload groups to delete in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "externalIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "External IDs of the groups to delete",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "externalIds",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_group_memberships_upsert",
        "provider": "okta",
        "description": "Upload group memberships to add in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "memberships": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Memberships, each with groupExternalId and memberExternalIds",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "memberships",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_group_memberships_delete",
        "provider": "okta",
        "description": "Upload group memberships to remove in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "memberships": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Memberships, each with groupExternalId and memberExternalIds",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "memberships",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_devices_upsert",
        "provider": "okta",
        "description": "Upload devices to create or update in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "profiles": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Device records, each with externalId and profile",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "profiles",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.upload_identity_source_devices_delete",
        "provider": "okta",
        "description": "Upload devices to delete in an identity source import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
                "externalIds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "External IDs of the devices to delete",
                },
            },
            "required": [
                "identity_source_id",
                "identity_source_session_id",
                "externalIds",
            ],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.start_identity_source_import",
        "provider": "okta",
        "description": "Start processing the data uploaded to an import session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "identity_source_session_id": _identity_source_session_id_prop(),
            },
            "required": ["identity_source_id", "identity_source_session_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_identity_source_user",
        "provider": "okta",
        "description": "Add a user to a custom identity source for Okta to import.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "externalId": {
                    "type": "string",
                    "description": "User's ID in the source system",
                },
                "profile": {
                    "type": "object",
                    "description": "Profile attributes, keyed by the identity source attribute name",
                },
            },
            "required": ["identity_source_id", "externalId", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_identity_source_user",
        "provider": "okta",
        "description": "Get a user's external ID and profile in a custom identity source.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "external_id": {
                    "type": "string",
                    "description": "External ID of the user in the identity source",
                },
            },
            "required": ["identity_source_id", "external_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_identity_source_user",
        "provider": "okta",
        "description": "Replace a user's profile in a custom identity source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "external_id": {
                    "type": "string",
                    "description": "External ID of the user in the identity source",
                },
                "externalId": {
                    "type": "string",
                    "description": "User's ID in the source system",
                },
                "profile": {
                    "type": "object",
                    "description": "Profile attributes, keyed by the identity source attribute name",
                },
            },
            "required": ["identity_source_id", "external_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_identity_source_user",
        "provider": "okta",
        "description": "Change some profile attributes of an identity source user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "external_id": {
                    "type": "string",
                    "description": "External ID of the user in the identity source",
                },
                "profile": {
                    "type": "object",
                    "description": "Profile attributes, keyed by the identity source attribute name",
                },
            },
            "required": ["identity_source_id", "external_id", "profile"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_identity_source_user",
        "provider": "okta",
        "description": "Remove a user from a custom identity source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identity_source_id": {
                    "type": "string",
                    "description": "Custom identity source ID, from the identity source app's settings",
                },
                "external_id": {
                    "type": "string",
                    "description": "External ID of the user in the identity source",
                },
            },
            "required": ["identity_source_id", "external_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_directory_group_membership",
        "provider": "okta",
        "description": "Add or remove members of an Active Directory group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "directory_app_id": {
                    "type": "string",
                    "description": "App ID of the Active Directory app instance, from okta.list_applications",
                },
                "id": {
                    "type": "string",
                    "description": "Okta group ID of the AD group, from okta.list_groups",
                },
                "parameters": {
                    "type": "object",
                    "description": "Change to make: action ADD or REMOVE and the member user IDs",
                },
            },
            "required": ["directory_app_id", "id", "parameters"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.query_directory_group",
        "provider": "okta",
        "description": "Start reading attributes of an Active Directory group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "directory_app_id": {
                    "type": "string",
                    "description": "App ID of the Active Directory app instance, from okta.list_applications",
                },
                "group_id": _group_id_prop(),
                "attributes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AD attributes to read, such as member or managedBy",
                },
            },
            "required": ["directory_app_id", "group_id", "attributes"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_directory_group_query_result",
        "provider": "okta",
        "description": "Get the members found by an Active Directory group query once it finishes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "directory_app_id": {
                    "type": "string",
                    "description": "App ID of the Active Directory app instance, from okta.list_applications",
                },
                "group_id": _group_id_prop(),
                "query_result_id": {
                    "type": "string",
                    "description": "Query result ID, from okta.query_directory_group",
                },
            },
            "required": ["directory_app_id", "group_id", "query_result_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.invoke_directory_remote_script",
        "provider": "okta",
        "description": "Run a PowerShell script on the AD agent. High blast radius.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "directory_app_id": {
                    "type": "string",
                    "description": "App ID of the Active Directory app instance, from okta.list_applications",
                },
                "type": {
                    "type": "string",
                    "description": "Script type",
                    "enum": ["POWERSHELL"],
                },
                "payload": {
                    "type": "object",
                    "description": "Script payload, such as scriptId and arguments configured on the agent",
                },
            },
            "required": ["directory_app_id", "type"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_agent_pools",
        "provider": "okta",
        "description": "List on-premises agent pools, such as AD, LDAP, and RADIUS agents.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "poolType": {
                    "type": "string",
                    "description": "Only pools of this agent type",
                    "enum": ["AD", "IWA", "LDAP", "MFA", "OPP", "RUM", "Radius"],
                },
                "limitPerPoolType": {
                    "type": "integer",
                    "description": "Max pools returned per agent type",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous page, from the Link header next URL",
                },
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_agent_pool_updates",
        "provider": "okta",
        "description": "List scheduled and past updates of an agent pool.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "scheduled": {
                    "type": "string",
                    "description": "Pass true for scheduled updates only",
                    "enum": ["true", "false"],
                },
            },
            "required": ["agent_pool_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_agent_pool_update",
        "provider": "okta",
        "description": "Schedule an agent version rollout for a pool. Returns the update with its ID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "name": {"type": "string", "description": "Update name"},
                "agentType": {
                    "type": "string",
                    "description": "Agent type",
                    "enum": ["AD", "IWA", "LDAP", "MFA", "OPP", "RUM", "Radius"],
                },
                "agents": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Agents to update, each with id",
                },
                "targetVersion": {
                    "type": "string",
                    "description": "Agent version to install",
                },
                "schedule": {
                    "type": "object",
                    "description": "When to run: cron, delay, duration, timezone",
                },
                "notifyAdmin": {
                    "type": "boolean",
                    "description": "Email admins about the update",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Whether the update is enabled",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the update is scheduled",
                },
                "sortOrder": {
                    "type": "integer",
                    "description": "Order of this update among the pool's updates",
                },
            },
            "required": ["agent_pool_id", "agentType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_agent_pool_update_settings",
        "provider": "okta",
        "description": "Get whether a pool's agents auto-update and when.",
        "parameter_schema": {
            "type": "object",
            "properties": {"agent_pool_id": _agent_pool_id_prop()},
            "required": ["agent_pool_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_agent_pool_update_settings",
        "provider": "okta",
        "description": "Change auto-update settings of an agent pool.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agentType": {
                    "type": "string",
                    "description": "Agent type",
                    "enum": ["AD", "IWA", "LDAP", "MFA", "OPP", "RUM", "Radius"],
                },
                "releaseChannel": {
                    "type": "string",
                    "description": "Release channel",
                    "enum": ["GA", "EA", "BETA", "TEST"],
                },
                "continueOnError": {
                    "type": "boolean",
                    "description": "Keep updating other agents if one fails",
                },
                "latestVersion": {
                    "type": "string",
                    "description": "Latest version to update to",
                },
                "minimalSupportedVersion": {
                    "type": "string",
                    "description": "Oldest version allowed to keep running",
                },
            },
            "required": ["agent_pool_id", "agentType"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_agent_pool_update",
        "provider": "okta",
        "description": "Get an agent pool update's target version, schedule, status and agents.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_agent_pool_update",
        "provider": "okta",
        "description": "Change a scheduled agent pool update.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
                "name": {"type": "string", "description": "Update name"},
                "agentType": {
                    "type": "string",
                    "description": "Agent type",
                    "enum": ["AD", "IWA", "LDAP", "MFA", "OPP", "RUM", "Radius"],
                },
                "agents": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Agents to update, each with id",
                },
                "targetVersion": {
                    "type": "string",
                    "description": "Agent version to install",
                },
                "schedule": {
                    "type": "object",
                    "description": "When to run: cron, delay, duration, timezone",
                },
                "notifyAdmin": {
                    "type": "boolean",
                    "description": "Email admins about the update",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Whether the update is enabled",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the update is scheduled",
                },
                "sortOrder": {
                    "type": "integer",
                    "description": "Order of this update among the pool's updates",
                },
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_agent_pool_update",
        "provider": "okta",
        "description": "Delete a scheduled agent pool update before it runs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_agent_pool_update",
        "provider": "okta",
        "description": "Turn on a scheduled agent pool update so it runs at its set time.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_agent_pool_update",
        "provider": "okta",
        "description": "Turn off a scheduled agent pool update so it does not run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.pause_agent_pool_update",
        "provider": "okta",
        "description": "Pause a running agent rollout. Agents already updated stay updated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.resume_agent_pool_update",
        "provider": "okta",
        "description": "Continue a paused agent rollout from where it stopped.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.retry_agent_pool_update",
        "provider": "okta",
        "description": "Run a failed agent rollout again for the agents that did not update.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.stop_agent_pool_update",
        "provider": "okta",
        "description": "Stop a running agent rollout. Agents not yet updated keep their version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_pool_id": _agent_pool_id_prop(),
                "agent_update_id": _agent_update_id_prop(),
            },
            "required": ["agent_pool_id", "agent_update_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.list_security_events_providers",
        "provider": "okta",
        "description": "List providers that send security events to Okta.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_security_events_provider",
        "provider": "okta",
        "description": "Add a provider that sends security events to Okta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Provider name"},
                "type": {
                    "type": "string",
                    "description": "Provider type, such as Custom or an integration name",
                },
                "settings": {
                    "type": "object",
                    "description": "Transmitter settings: issuer and jwks_url, or well_known_url",
                },
            },
            "required": ["name", "type", "settings"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_security_events_provider",
        "provider": "okta",
        "description": "Get a Shared Signals provider's name, issuer, JWKS URL and status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "security_events_provider_id": _security_events_provider_id_prop()
            },
            "required": ["security_events_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_security_events_provider",
        "provider": "okta",
        "description": "Replace a Shared Signals provider's name, issuer and JWKS URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "security_events_provider_id": _security_events_provider_id_prop(),
                "name": {"type": "string", "description": "Provider name"},
                "type": {
                    "type": "string",
                    "description": "Provider type, such as Custom or an integration name",
                },
                "settings": {
                    "type": "object",
                    "description": "Transmitter settings: issuer and jwks_url, or well_known_url",
                },
            },
            "required": ["security_events_provider_id", "name", "type", "settings"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_security_events_provider",
        "provider": "okta",
        "description": "Delete a Shared Signals provider. Okta stops accepting its security events.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "security_events_provider_id": _security_events_provider_id_prop()
            },
            "required": ["security_events_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.activate_security_events_provider",
        "provider": "okta",
        "description": "Turn on a Shared Signals provider so Okta accepts its security events.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "security_events_provider_id": _security_events_provider_id_prop()
            },
            "required": ["security_events_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.deactivate_security_events_provider",
        "provider": "okta",
        "description": "Turn off a Shared Signals provider. Okta ignores its security events.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "security_events_provider_id": _security_events_provider_id_prop()
            },
            "required": ["security_events_provider_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_ssf_configuration",
        "provider": "okta",
        "description": "Get the public Shared Signals transmitter metadata of the org.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_ssf_streams",
        "provider": "okta",
        "description": "Get the org's Shared Signals stream, or all streams when no ID is given.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.create_ssf_stream",
        "provider": "okta",
        "description": "Create a Shared Signals stream that pushes security events to a receiver.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delivery": {
                    "type": "object",
                    "description": "Delivery: method push, endpoint_url, and authorization_header (never returned)",
                },
                "events_requested": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event type URIs the receiver wants",
                },
                "format": {
                    "type": "string",
                    "description": "Subject format",
                    "enum": ["iss_sub"],
                },
            },
            "required": ["delivery", "events_requested"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.replace_ssf_stream",
        "provider": "okta",
        "description": "Replace a Shared Signals stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delivery": {
                    "type": "object",
                    "description": "Delivery: method push, endpoint_url, and authorization_header (never returned)",
                },
                "events_requested": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event type URIs the receiver wants",
                },
                "format": {
                    "type": "string",
                    "description": "Subject format",
                    "enum": ["iss_sub"],
                },
                "aud": {
                    "type": "string",
                    "description": "Audience of the stream, usually the receiver URL",
                },
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                },
                "min_verification_interval": {
                    "type": "integer",
                    "description": "Minimum seconds between verification requests",
                },
            },
            "required": ["stream_id", "delivery", "events_requested"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.update_ssf_stream",
        "provider": "okta",
        "description": "Change some fields of a Shared Signals stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delivery": {
                    "type": "object",
                    "description": "Delivery: method push, endpoint_url, and authorization_header (never returned)",
                },
                "events_requested": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event type URIs the receiver wants",
                },
                "format": {
                    "type": "string",
                    "description": "Subject format",
                    "enum": ["iss_sub"],
                },
                "aud": {
                    "type": "string",
                    "description": "Audience of the stream, usually the receiver URL",
                },
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                },
                "min_verification_interval": {
                    "type": "integer",
                    "description": "Minimum seconds between verification requests",
                },
            },
            "required": ["stream_id", "delivery", "events_requested"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.delete_ssf_stream",
        "provider": "okta",
        "description": "Delete a Shared Signals stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                }
            },
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.get_ssf_stream_status",
        "provider": "okta",
        "description": "Get whether a Shared Signals stream is enabled, paused, or disabled.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                }
            },
            "required": ["stream_id"],
        },
        "required_scopes": ["default"],
    },
    {
        "capability_id": "okta.verify_ssf_stream",
        "provider": "okta",
        "description": "Ask Okta to send a verification event on a Shared Signals stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_id": {
                    "type": "string",
                    "description": "Stream ID, from okta.get_ssf_streams",
                },
                "state": {
                    "type": "string",
                    "description": "Opaque value echoed back in the event",
                },
            },
            "required": ["stream_id"],
        },
        "required_scopes": ["default"],
    },
]
