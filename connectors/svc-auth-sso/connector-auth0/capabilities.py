"""Auth0 connector capability declarations."""

_AUTH0_USER_ID = {
    "type": "string",
    "minLength": 1,
    "description": (
        "Auth0 user_id with strategy prefix, e.g. 'auth0|abc123'. "
        "Get one from auth0.list_users."
    ),
    "x-enum-from": "auth0.list_users",
    "x-enum-value-path": "$.users[*].user_id",
    "x-enum-label-path": "$.users[*].email",
}

_AUTH0_CONNECTION_NAME = {
    "type": "string",
    "minLength": 1,
    "description": (
        "Auth0 connection name (database, social, or enterprise). "
        "Get one from auth0.list_connections."
    ),
    "x-enum-from": "auth0.list_connections",
    "x-enum-value-path": "$.connections[*].name",
    "x-enum-label-path": "$.connections[*].name",
}

_AUTH0_ROLE_ID = {
    "type": "string",
    "minLength": 1,
    "pattern": "^rol_[A-Za-z0-9]+$",
    "description": "Auth0 role ID (rol_*). Get one from auth0.list_roles.",
    "x-enum-from": "auth0.list_roles",
    "x-enum-value-path": "$.roles[*].id",
    "x-enum-label-path": "$.roles[*].name",
}

_PAGE = {
    "type": "integer",
    "minimum": 0,
    "description": "Zero-based page index.",
}

_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Items per page (Auth0 caps at 100).",
}

_INCLUDE_TOTALS = {
    "type": "boolean",
    "description": (
        "Wrap response in totals envelope (adds total/start/limit). "
        "Default false returns a bare array."
    ),
}

_FIELDS = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Response-shape projection. Not a security boundary.",
}

_TAKE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Page size for checkpoint pagination.",
}

_FROM = {
    "type": "string",
    "description": "Checkpoint cursor. Use the next value from the previous response.",
}

_PERMISSIONS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "resource_server_identifier": {
                "type": "string",
                "minLength": 1,
                "description": "API identifier (audience). Get one from auth0.list_resource_servers.",
            },
            "permission_name": {
                "type": "string",
                "minLength": 1,
                "description": "Permission (scope) name defined on that API, e.g. 'read:reports'.",
            },
        },
        "required": ["resource_server_identifier", "permission_name"],
    },
    "description": "Permissions to change, each an API identifier plus permission name.",
}

_BRUTE_FORCE_FLAG = {
    "type": "boolean",
    "description": "When true, only report brute force blocks if that protection is enabled.",
}

_IP = {
    "type": "string",
    "minLength": 1,
    "description": "IPv4 or IPv6 address, e.g. from the ip field of an auth0.list_logs entry.",
}


_AUTH0_ORGANIZATION_ID = {
    "type": "string",
    "minLength": 1,
    "pattern": "^org_[A-Za-z0-9]+$",
    "description": "Auth0 organization ID (org_*). Get one from auth0.list_organizations.",
    "x-enum-from": "auth0.list_organizations",
    "x-enum-value-path": "$.organizations[*].id",
    "x-enum-label-path": "$.organizations[*].display_name",
}

_AUTH0_CONNECTION_ID = {
    "type": "string",
    "minLength": 1,
    "pattern": "^con_[A-Za-z0-9]+$",
    "description": "Auth0 connection ID (con_*). Get one from auth0.list_connections.",
    "x-enum-from": "auth0.list_connections",
    "x-enum-value-path": "$.connections[*].id",
    "x-enum-label-path": "$.connections[*].name",
}

_AUTH0_CLIENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Auth0 application client_id. Get one from auth0.list_clients.",
    "x-enum-from": "auth0.list_clients",
    "x-enum-value-path": "$.clients[*].client_id",
    "x-enum-label-path": "$.clients[*].name",
}

_ROLE_ID_LIST = {
    "type": "array",
    "minItems": 1,
    "items": _AUTH0_ROLE_ID,
    "description": "Role IDs (rol_*). Get them from auth0.list_roles.",
}

_USER_ID_LIST = {
    "type": "array",
    "minItems": 1,
    "items": _AUTH0_USER_ID,
    "description": "User IDs. Get them from auth0.list_users.",
}

_ORG_BRANDING = {
    "type": "object",
    "description": "Login page branding: logo_url and colors (primary, page_background).",
}

_ORG_METADATA = {
    "type": "object",
    "description": "Up to 25 string key/value pairs stored on the organization.",
}

_INVITATION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Invitation ID (uinv_*). Get one from auth0.list_organization_invitations.",
}

_ASSIGN_MEMBERSHIP = {
    "type": "boolean",
    "description": "Add users who log in through this connection as organization members.",
}

_SIGNUP_ENABLED = {
    "type": "boolean",
    "description": "Allow sign-up through this connection (database connections only).",
}

_SHOW_AS_BUTTON = {
    "type": "boolean",
    "description": "Show this connection as a button on the organization login prompt.",
}


_AUTH0_CLIENT_GRANT_ID = {
    "type": "string",
    "minLength": 1,
    "pattern": "^cgr_[A-Za-z0-9]+$",
    "description": "Client grant ID (cgr_*). Get one from auth0.list_client_grants.",
    "x-enum-from": "auth0.list_client_grants",
    "x-enum-value-path": "$.client_grants[*].id",
    "x-enum-label-path": "$.client_grants[*].audience",
}

_AUTH0_RESOURCE_SERVER_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Resource server (API) ID or identifier. Get one from auth0.list_resource_servers.",
    "x-enum-from": "auth0.list_resource_servers",
    "x-enum-value-path": "$.resource_servers[*].id",
    "x-enum-label-path": "$.resource_servers[*].name",
}

_CLIENT_CREDENTIAL_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Client credential ID (cred_*). Get one from auth0.list_client_credentials.",
}

_URL_LIST = {
    "type": "array",
    "items": {"type": "string"},
}

_CLIENT_PROPERTIES = {
    "description": {
        "type": "string",
        "maxLength": 140,
        "description": "Free text description of the application.",
    },
    "app_type": {
        "type": "string",
        "enum": ["native", "spa", "regular_web", "non_interactive"],
        "description": "Application type. Use non_interactive for machine-to-machine apps.",
    },
    "logo_uri": {
        "type": "string",
        "format": "uri",
        "description": "URL of the logo shown on the login page (150x150 px recommended).",
    },
    "initiate_login_uri": {
        "type": "string",
        "format": "uri",
        "description": "HTTPS URL Auth0 calls to start a login for this application.",
    },
    "callbacks": {
        **_URL_LIST,
        "description": "Allowed callback URLs after login.",
    },
    "allowed_origins": {
        **_URL_LIST,
        "description": "Allowed origins for cross-origin requests.",
    },
    "web_origins": {
        **_URL_LIST,
        "description": "Allowed web origins for silent auth and the Lock widget.",
    },
    "allowed_logout_urls": {
        **_URL_LIST,
        "description": "URLs Auth0 may redirect to after logout.",
    },
    "grant_types": {
        **_URL_LIST,
        "description": "OAuth grant types, e.g. 'authorization_code', 'client_credentials'.",
    },
    "token_endpoint_auth_method": {
        "type": "string",
        "enum": ["none", "client_secret_post", "client_secret_basic"],
        "description": "How the app authenticates at /oauth/token. 'none' means a public client.",
    },
    "organization_usage": {
        "type": "string",
        "enum": ["deny", "allow", "require"],
        "description": "Whether logins to this app can or must pick an organization.",
    },
    "organization_require_behavior": {
        "type": "string",
        "enum": ["no_prompt", "pre_login_prompt", "post_login_prompt"],
        "description": "What to do when organization_usage is require and none is given.",
    },
    "is_first_party": {
        "type": "boolean",
        "description": "Whether the app is first party (skips consent).",
    },
    "oidc_conformant": {
        "type": "boolean",
        "description": "Enforce OIDC conformant behaviour for this app.",
    },
    "sso_disabled": {
        "type": "boolean",
        "description": "Disable single sign-on for this app.",
    },
    "cross_origin_authentication": {
        "type": "boolean",
        "description": "Allow cross-origin authentication from embedded login.",
    },
    "client_metadata": {
        "type": "object",
        "description": "Up to 10 string key/value pairs stored on the application.",
    },
    "jwt_configuration": {
        "type": "object",
        "description": "ID token settings: lifetime_in_seconds, alg, scopes.",
    },
    "refresh_token": {
        "type": "object",
        "description": "Refresh token settings: rotation_type, expiration_type, lifetimes.",
    },
}

_CLIENT_NAME = {
    "type": "string",
    "minLength": 1,
    "description": "Application name shown in the dashboard and consent screens.",
}

_GRANT_SCOPES = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Permissions to grant, as defined on the API in auth0.list_resource_servers.",
}

_GRANT_ORG_USAGE = {
    "type": "string",
    "enum": ["deny", "allow", "require"],
    "description": "Whether client credentials tokens for this grant can carry an organization.",
}

_ALLOW_ANY_ORG = {
    "type": "boolean",
    "description": "Allow any organization in client credentials tokens for this grant.",
}

_RESOURCE_SERVER_PROPERTIES = {
    "name": {
        "type": "string",
        "maxLength": 200,
        "description": "Friendly API name shown in the dashboard.",
    },
    "scopes": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "value": {
                    "type": "string",
                    "description": "Permission name, e.g. 'read:reports'.",
                },
                "description": {
                    "type": "string",
                    "description": "What the permission allows.",
                },
            },
            "required": ["value"],
        },
        "description": "Full list of permissions the API defines. Replaces the existing list.",
    },
    "signing_alg": {
        "type": "string",
        "enum": ["HS256", "RS256", "RS512", "PS256"],
        "description": "Algorithm used to sign access tokens for this API.",
    },
    "token_dialect": {
        "type": "string",
        "enum": [
            "access_token",
            "access_token_authz",
            "rfc9068_profile",
            "rfc9068_profile_authz",
        ],
        "description": "Access token format. The _authz variants add a permissions claim.",
    },
    "token_lifetime": {
        "type": "integer",
        "minimum": 1,
        "maximum": 2592000,
        "description": "Access token lifetime in seconds.",
    },
    "allow_offline_access": {
        "type": "boolean",
        "description": "Allow refresh tokens to be issued for this API.",
    },
    "skip_consent_for_verifiable_first_party_clients": {
        "type": "boolean",
        "description": "Skip the consent prompt for first party apps.",
    },
    "enforce_policies": {
        "type": "boolean",
        "description": "Enable RBAC so tokens only carry permissions the user holds.",
    },
}


_SESSION_ID = {
    "type": "string",
    "minLength": 1,
    "maxLength": 50,
    "description": "Session ID. Get one from auth0.list_user_sessions.",
}

_REFRESH_TOKEN_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Refresh token ID (not the token). Get one from auth0.list_refresh_tokens.",
}

_JOB_ID = {
    "type": "string",
    "minLength": 1,
    "pattern": "^job_[A-Za-z0-9]+$",
    "description": "Job ID (job_*) returned by create_users_export or send_verification_email.",
}

_STATS_DATE = {
    "type": "string",
    "pattern": "^[0-9]{8}$",
    "description": "Date in YYYYMMDD format.",
}


_ACTION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Action ID. Get one from auth0.list_actions.",
    "x-enum-from": "auth0.list_actions",
    "x-enum-value-path": "$.actions[*].id",
    "x-enum-label-path": "$.actions[*].name",
}

_ACTION_VERSION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Action version ID. Get one from auth0.list_action_versions.",
}

_TRIGGER_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Trigger ID, e.g. 'post-login'. Get one from auth0.list_action_triggers.",
    "x-enum-from": "auth0.list_action_triggers",
    "x-enum-value-path": "$.triggers[*].id",
    "x-enum-label-path": "$.triggers[*].id",
}

_ACTION_PROPERTIES = {
    "code": {
        "type": "string",
        "description": "JavaScript source of the action.",
    },
    "runtime": {
        "type": "string",
        "enum": ["node18", "node22"],
        "description": "Node.js runtime the action runs on.",
    },
    "dependencies": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "npm package name."},
                "version": {"type": "string", "description": "npm package version."},
            },
            "required": ["name"],
        },
        "description": "npm packages the action imports.",
    },
    "secrets": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Secret name, e.g. API_KEY."},
                "value": {"type": "string", "description": "Secret value. Write-only."},
            },
            "required": ["name"],
        },
        "description": "Secrets exposed to the action as event.secrets. Values are never returned.",
    },
}

_SUPPORTED_TRIGGERS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Trigger ID, e.g. 'post-login'."},
            "version": {"type": "string", "description": "Trigger version, e.g. 'v3'."},
        },
        "required": ["id"],
    },
    "description": "Triggers the action can bind to. Get IDs from auth0.list_action_triggers.",
}

_AP_ALLOWLIST = {
    "type": "array",
    "items": {"type": "string"},
    "description": "IP addresses or CIDR ranges that are never blocked.",
}

_AP_ENABLED = {
    "type": "boolean",
    "description": "Turn the protection on or off.",
}

_CHALLENGE_POLICY = {
    "type": "string",
    "enum": ["never", "when_risky", "always"],
    "description": "When to show a CAPTCHA challenge for this flow.",
}


_GROUP_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Group ID. Get one from auth0.list_groups.",
    "x-enum-from": "auth0.list_groups",
    "x-enum-value-path": "$.groups[*].id",
    "x-enum-label-path": "$.groups[*].name",
}

_GROUP_ID_LIST = {
    "type": "array",
    "minItems": 1,
    "items": _GROUP_ID,
    "description": "Group IDs. Get them from auth0.list_groups.",
}

_INCLUDE_FIELDS = {
    "type": "boolean",
    "description": "True returns only the listed fields; false returns all but them.",
}

_RESOURCE_SERVER_IDENTIFIER = {
    "type": "string",
    "minLength": 1,
    "description": "API identifier (audience). Get one from auth0.list_resource_servers.",
    "x-enum-from": "auth0.list_resource_servers",
    "x-enum-value-path": "$.resource_servers[*].identifier",
    "x-enum-label-path": "$.resource_servers[*].name",
}

_SEARCH_Q = {
    "type": "string",
    "description": 'Filter in SCIM or Lucene syntax, e.g. name eq "My App".',
}

_SEARCH_PARSER = {
    "type": "string",
    "enum": ["scim", "lucene"],
    "description": "Syntax of q. Defaults to scim.",
}

_STRING_METADATA = {
    "type": ["object", "null"],
    "additionalProperties": {"type": "string"},
    "description": "String key/value pairs. Replaces the existing metadata; null clears it.",
}

_CONSENT_KEY_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Consent signing key ID (kid). Get one from auth0.list_user_consent_signing_keys.",
}


_DISCOVERY_DOMAIN_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Discovery domain ID. Get one from auth0.list_organization_discovery_domains.",
}

_ACCESS_LEVEL = {
    "type": "string",
    "enum": ["none", "readonly", "limited", "full"],
}

_ORG_CONNECTION_CONFIG_PROPERTIES = {
    "organization_connection_name": {
        "type": "string",
        "maxLength": 50,
        "description": "Name of the connection within this organization.",
    },
    "assign_membership_on_login": _ASSIGN_MEMBERSHIP,
    "show_as_button": _SHOW_AS_BUTTON,
    "is_signup_enabled": _SIGNUP_ENABLED,
    "is_enabled": {
        "type": "boolean",
        "description": "Whether members can log in through this connection.",
    },
    "organization_access_level": {
        **_ACCESS_LEVEL,
        "description": "Access the connection's admins get to the organization.",
    },
    "organization_member_access_level": {
        **_ACCESS_LEVEL,
        "description": "Access the connection's admins get to organization members.",
    },
}

_DISCOVERY_DOMAIN_PROPERTIES = {
    "status": {
        "type": "string",
        "enum": ["pending", "verified"],
        "description": "Verification status. Set verified only after checking the TXT record.",
    },
    "use_for_organization_discovery": {
        "type": "boolean",
        "description": "Route users with this email domain to the organization at login.",
    },
}


_CONNECTION_SIGNING_ALG = {
    "type": "string",
    "enum": ["RS256", "RS384", "RS512", "PS256", "PS384", "ES256", "ES384"],
    "description": "Signing algorithm for the new key. Defaults to the connection's current one.",
}

_SCIM_MAPPING = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "auth0": {"type": "string", "description": "Auth0 user field, e.g. email."},
            "scim": {
                "type": "string",
                "description": "SCIM attribute, e.g. emails[primary eq true].value.",
            },
        },
        "required": ["auth0", "scim"],
    },
    "description": "Auth0 to SCIM attribute mapping. Start from auth0.get_scim_default_mapping.",
}

_DIRECTORY_MAPPING = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "auth0": {"type": "string", "description": "Auth0 user field, e.g. email."},
            "idp": {
                "type": "string",
                "description": "Directory attribute, e.g. primaryEmail.",
            },
        },
        "required": ["auth0", "idp"],
    },
    "description": "Auth0 to directory attribute mapping. Start from the default mapping capability.",
}

_DIRECTORY_PROVISIONING_PROPERTIES = {
    "mapping": _DIRECTORY_MAPPING,
    "synchronize_automatically": {
        "type": "boolean",
        "description": "Sync the directory on a schedule, not just on demand.",
    },
    "synchronize_groups": {
        "type": "string",
        "enum": ["all", "off", "selected"],
        "description": "Which directory groups to sync. selected uses the synchronized groups list.",
    },
}

_SYNCHRONIZED_GROUPS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "id": {
                "type": "string",
                "maxLength": 32,
                "description": "Google Workspace group ID.",
            },
            "name": {"type": "string", "maxLength": 150, "description": "Group name."},
            "email": {
                "type": "string",
                "maxLength": 254,
                "description": "Group email.",
            },
            "direct_members_count": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of direct members.",
            },
        },
        "required": ["id"],
    },
    "description": "Google Workspace groups. Get IDs from auth0.list_synchronized_groups.",
}


_SIGNING_KID = {
    "type": "string",
    "minLength": 1,
    "description": "Signing key ID (kid). Get one from auth0.list_signing_keys.",
    "x-enum-from": "auth0.list_signing_keys",
    "x-enum-value-path": "$.keys[*].kid",
    "x-enum-label-path": "$.keys[*].kid",
}

_ENCRYPTION_KID = {
    "type": "string",
    "minLength": 1,
    "description": "Encryption key ID (kid). Get one from auth0.list_encryption_keys.",
    "x-enum-from": "auth0.list_encryption_keys",
    "x-enum-value-path": "$.keys[*].kid",
    "x-enum-label-path": "$.keys[*].type",
}

_NETWORK_ACL_KEY_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Network ACL key ID. Get one from auth0.list_network_acl_keys.",
    "x-enum-from": "auth0.list_network_acl_keys",
    "x-enum-value-path": "$.keys[*].id",
    "x-enum-label-path": "$.keys[*].name",
}

_NETWORK_ACL_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Network ACL ID. Get one from auth0.list_network_acls.",
    "x-enum-from": "auth0.list_network_acls",
    "x-enum-value-path": "$.network_acls[*].id",
    "x-enum-label-path": "$.network_acls[*].description",
}

_NETWORK_ACL_PROPERTIES = {
    "description": {
        "type": "string",
        "maxLength": 255,
        "description": "What this rule is for.",
    },
    "active": {
        "type": "boolean",
        "description": "Whether the rule is enforced.",
    },
    "priority": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": "Evaluation order; lower numbers run first.",
    },
    "rule": {
        "type": "object",
        "properties": {
            "action": {
                "type": "object",
                "description": "One of block, allow, log or redirect set to true (redirect needs redirect_uri).",
            },
            "match": {
                "type": "object",
                "description": "Signals to match: ipv4_cidrs, geo_country_codes, asns, user_agents and more.",
            },
            "not_match": {
                "type": "object",
                "description": "Signals that must not match. Same fields as match.",
            },
            "match_all": {
                "type": "boolean",
                "description": "Match all traffic regardless of signals.",
            },
            "scope": {
                "type": "string",
                "enum": [
                    "management",
                    "authentication",
                    "tenant",
                    "dynamic_client_registration",
                ],
                "description": "Which requests the rule applies to.",
            },
        },
        "required": ["action", "scope"],
        "description": "What traffic the rule matches and what it does.",
    },
}


_LOG_STREAM_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Log stream ID (lst_*). Get one from auth0.list_log_streams.",
    "x-enum-from": "auth0.list_log_streams",
    "x-enum-value-path": "$.log_streams[*].id",
    "x-enum-label-path": "$.log_streams[*].name",
}

_LOG_STREAM_PROPERTIES = {
    "name": {"type": "string", "description": "Display name of the stream."},
    "isPriority": {
        "type": "boolean",
        "description": "Deliver this stream ahead of non-priority streams.",
    },
    "filters": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["category"],
                    "description": "Filter type.",
                },
                "name": {
                    "type": "string",
                    "description": "Log category, e.g. auth.login.fail or management.success.",
                },
            },
        },
        "description": "Only send these log categories. Empty sends everything.",
    },
    "pii_config": {
        "type": "object",
        "properties": {
            "log_fields": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "first_name",
                        "last_name",
                        "username",
                        "email",
                        "phone",
                        "address",
                    ],
                },
                "description": "PII fields to protect.",
            },
            "method": {
                "type": "string",
                "enum": ["mask", "hash"],
                "description": "How the fields are protected.",
            },
        },
        "description": "Mask or hash PII fields before they leave Auth0.",
    },
    "sink": {
        "type": "object",
        "description": "Destination settings for the stream type, e.g. httpEndpoint. Secrets are write-only.",
    },
}

_CUSTOM_DOMAIN_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Custom domain ID (cd_*). Get one from auth0.list_custom_domains.",
    "x-enum-from": "auth0.list_custom_domains",
    "x-enum-value-path": "$.custom_domains[*].custom_domain_id",
    "x-enum-label-path": "$.custom_domains[*].domain",
}

_CUSTOM_DOMAIN_PROPERTIES = {
    "tls_policy": {
        "type": "string",
        "enum": ["recommended"],
        "description": "TLS policy for the domain.",
    },
    "custom_client_ip_header": {
        "type": "string",
        "enum": [
            "true-client-ip",
            "cf-connecting-ip",
            "x-forwarded-for",
            "x-azure-clientip",
            "",
        ],
        "description": "Header a reverse proxy uses to pass the client IP. Empty string clears it.",
    },
    "domain_metadata": {
        "type": "object",
        "additionalProperties": {"type": "string"},
        "description": "Up to 10 string key/value pairs stored on the domain.",
    },
    "relying_party_identifier": {
        "type": "string",
        "maxLength": 255,
        "description": "Passkey relying party ID for this domain.",
    },
}


_EMAIL_PROVIDER_PROPERTIES = {
    "default_from_address": {
        "type": "string",
        "description": "From address used when a template sets none.",
    },
    "enabled": {
        "type": "boolean",
        "description": "Whether Auth0 sends mail through this provider.",
    },
    "credentials": {
        "type": "object",
        "description": "Provider credentials, e.g. api_key or smtp_host/smtp_user/smtp_pass. Write-only.",
    },
    "settings": {
        "type": "object",
        "description": "Provider-specific settings, e.g. SES message tags.",
    },
}

_EMAIL_PROVIDER_NAME = {
    "type": "string",
    "enum": [
        "mailgun",
        "mandrill",
        "sendgrid",
        "resend",
        "ses",
        "sparkpost",
        "smtp",
        "azure_cs",
        "ms365",
        "custom",
    ],
    "description": "Email service to send through. custom uses an Action.",
}

_EMAIL_TEMPLATE_NAME = {
    "type": "string",
    "enum": [
        "verify_email",
        "verify_email_by_code",
        "auth_email_by_code",
        "reset_email",
        "reset_email_by_code",
        "welcome_email",
        "blocked_account",
        "stolen_credentials",
        "enrollment_email",
        "mfa_oob_code",
        "user_invitation",
        "change_password",
        "password_reset",
        "async_approval",
    ],
    "description": "Which email template.",
}

_EMAIL_TEMPLATE_PROPERTIES = {
    "body": {
        "type": ["string", "null"],
        "description": "Liquid HTML body of the email.",
    },
    "from": {
        "type": ["string", "null"],
        "description": "Sender address, e.g. Acme <no-reply@acme.com>.",
    },
    "subject": {"type": ["string", "null"], "description": "Subject line."},
    "syntax": {
        "type": ["string", "null"],
        "description": "Template syntax. Use liquid.",
    },
    "enabled": {
        "type": ["boolean", "null"],
        "description": "Whether Auth0 sends this email.",
    },
    "resultUrl": {
        "type": ["string", "null"],
        "description": "Where to send the user after they click the link.",
    },
    "urlLifetimeInSeconds": {
        "type": "integer",
        "minimum": 0,
        "description": "How long the link in the email stays valid.",
    },
    "includeEmailInRedirect": {
        "type": "boolean",
        "description": "Append the user's email to resultUrl (reset and verify emails).",
    },
}

_TENANT_SETTINGS_PROPERTIES = {
    "friendly_name": {
        "type": "string",
        "description": "Tenant name shown on login pages.",
    },
    "picture_url": {
        "type": "string",
        "description": "Logo URL for login pages (150x150).",
    },
    "support_email": {
        "type": "string",
        "description": "Support email shown to end users.",
    },
    "support_url": {"type": "string", "description": "Support URL shown to end users."},
    "default_audience": {
        "type": "string",
        "description": "API identifier used when a request names none.",
    },
    "default_directory": {
        "type": "string",
        "description": "Connection used for password grants at /oauth/token.",
    },
    "default_redirection_uri": {
        "type": "string",
        "description": "HTTPS URL to send users to when no app is known.",
    },
    "allowed_logout_urls": {
        "type": "array",
        "items": {"type": "string"},
        "description": "URLs allowed as returnTo after tenant-level logout.",
    },
    "enabled_locales": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Login page languages, first is the default, e.g. [en, fr].",
    },
    "acr_values_supported": {
        "type": "array",
        "items": {"type": "string"},
        "description": "ACR values the tenant advertises.",
    },
    "session_lifetime": {
        "type": "integer",
        "minimum": 1,
        "description": "Hours a login session stays valid.",
    },
    "idle_session_lifetime": {
        "type": "integer",
        "minimum": 1,
        "description": "Hours of inactivity before re-login.",
    },
    "session_lifetime_in_minutes": {
        "type": "integer",
        "minimum": 1,
        "description": "Session lifetime in minutes. Excludes session_lifetime.",
    },
    "idle_session_lifetime_in_minutes": {
        "type": "integer",
        "minimum": 1,
        "description": "Idle timeout in minutes. Excludes idle_session_lifetime.",
    },
    "ephemeral_session_lifetime": {
        "type": "integer",
        "minimum": 1,
        "description": "Hours a non-persistent session stays valid.",
    },
    "idle_ephemeral_session_lifetime": {
        "type": "integer",
        "minimum": 1,
        "description": "Idle hours for a non-persistent session.",
    },
    "ephemeral_session_lifetime_in_minutes": {
        "type": "integer",
        "minimum": 1,
        "description": "Non-persistent session lifetime in minutes.",
    },
    "idle_ephemeral_session_lifetime_in_minutes": {
        "type": "integer",
        "minimum": 1,
        "description": "Non-persistent idle timeout in minutes.",
    },
    "sandbox_version": {
        "type": "string",
        "description": "Node.js version for extensibility, e.g. 22.",
    },
    "legacy_sandbox_version": {
        "type": "string",
        "description": "Node.js version for legacy extensibility.",
    },
    "resource_parameter_profile": {
        "type": "string",
        "enum": ["audience", "compatibility"],
        "description": "How the API is named in authorize requests.",
    },
    "dynamic_client_registration_security_mode": {
        "type": "string",
        "enum": ["strict", "permissive"],
        "description": "Security mode for dynamically registered clients.",
    },
    "flags": {
        "type": "object",
        "description": "Tenant feature flags, e.g. enable_client_connections.",
    },
    "sessions": {
        "type": "object",
        "description": "Session settings, e.g. oidc_logout_prompt_enabled.",
    },
    "session_cookie": {
        "type": "object",
        "description": "Session cookie mode: persistent or non-persistent.",
    },
    "oidc_logout": {
        "type": "object",
        "description": "OIDC RP-initiated logout settings.",
    },
    "error_page": {
        "type": "object",
        "description": "Custom error page: html, url, show_log_link.",
    },
    "change_password": {
        "type": "object",
        "description": "Classic change password page: enabled and html.",
    },
    "guardian_mfa_page": {
        "type": "object",
        "description": "Classic MFA page: enabled and html.",
    },
    "device_flow": {
        "type": "object",
        "description": "Device flow user code charset and mask.",
    },
    "default_token_quota": {
        "type": "object",
        "description": "Default token issuance quotas for clients and organizations.",
    },
    "access_token": {
        "type": "object",
        "description": "Access token settings, e.g. token encryption.",
    },
    "security_headers": {
        "type": "object",
        "description": "Security headers sent on tenant responses.",
    },
    "mtls": {
        "type": "object",
        "description": "Mutual TLS settings, e.g. enable_endpoint_aliases.",
    },
    "country_codes": {
        "type": "object",
        "description": "Phone country codes offered on identifier input.",
    },
    "customize_mfa_in_postlogin_action": {
        "type": "boolean",
        "description": "Allow the post-login Action to pick MFA factors.",
    },
    "allow_organization_name_in_authentication_api": {
        "type": "boolean",
        "description": "Accept organization names, not just IDs, on auth endpoints.",
    },
    "pushed_authorization_requests_supported": {
        "type": "boolean",
        "description": "Enable Pushed Authorization Requests (PAR).",
    },
    "authorization_response_iss_parameter_supported": {
        "type": "boolean",
        "description": "Add iss to authorization responses.",
    },
    "dpop_strict_refresh_token_binding": {
        "type": "boolean",
        "description": "Bind public clients' refresh tokens to their DPoP key.",
    },
    "skip_non_verifiable_callback_uri_confirmation_prompt": {
        "type": "boolean",
        "description": "Skip the prompt for callback URIs that cannot be verified.",
    },
    "client_id_metadata_document_supported": {
        "type": "boolean",
        "description": "Accept client ID metadata document URLs.",
    },
    "client_id_metadata_document_dynamic_registration_supported": {
        "type": "boolean",
        "description": "Register clients from client ID metadata documents.",
    },
    "enable_ai_guide": {
        "type": "boolean",
        "description": "Turn on the Auth0 Guide assistant.",
    },
    "phone_consolidated_experience": {
        "type": "boolean",
        "description": "Turn on the consolidated phone experience.",
    },
    "include_session_metadata_in_tenant_logs": {
        "type": "boolean",
        "description": "Include session metadata in logout logs.",
    },
}

_PROMPT_NAME = {
    "type": "string",
    "pattern": "^[a-z0-9][a-z0-9-]*$",
    "description": "Prompt name, e.g. login, signup-id, mfa-otp.",
}

_SCREEN_NAME = {
    "type": "string",
    "pattern": "^[a-z0-9][a-z0-9-]*$",
    "description": "Screen name within the prompt, e.g. login-id.",
}

_PROMPT_LANGUAGE = {
    "type": "string",
    "pattern": "^[a-z]{2,3}(-[A-Za-z0-9]{2,4})?$",
    "description": "Language code, e.g. en or pt-BR.",
}

_RENDERING_PROPERTIES = {
    "rendering_mode": {
        "type": "string",
        "enum": ["advanced", "standard"],
        "description": "advanced renders your own UI bundle (ACUL); standard uses Auth0's.",
    },
    "context_configuration": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Extra context exposed to the screen, e.g. user.app_metadata.plan.",
    },
    "head_tags": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Head tags (tag, attributes) that load your UI bundle.",
    },
    "default_head_tags_disabled": {
        "type": "boolean",
        "description": "Drop Universal Login's default head tags.",
    },
    "use_page_template": {
        "type": "boolean",
        "description": "Wrap the screen in the tenant page template.",
    },
    "filters": {
        "type": "object",
        "description": "Limit the rendering to some clients, organizations or domains.",
    },
}

_CAPTCHA_PROVIDER = {
    "type": "object",
    "description": "Provider keys: site_key plus secret (write-only).",
}


_ENROLLMENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Guardian enrollment ID. Get one from auth0.list_user_enrollments.",
}

_OTP_LENGTH = {
    "type": "integer",
    "minimum": 4,
    "maximum": 10,
    "description": "Digits in each one-time code.",
}

_OTP_EXPIRATION = {
    "type": "integer",
    "minimum": 30,
    "maximum": 3600,
    "description": "Seconds a one-time code stays valid.",
}

_TWILIO_PROPERTIES = {
    "sid": {"type": ["string", "null"], "description": "Twilio account SID."},
    "auth_token": {
        "type": ["string", "null"],
        "description": "Twilio auth token. Write-only.",
    },
    "from": {
        "type": ["string", "null"],
        "description": "Sender phone number. Use this or messaging_service_sid.",
    },
    "messaging_service_sid": {
        "type": ["string", "null"],
        "description": "Twilio Messaging Service SID.",
    },
}

_DUO_PROPERTIES = {
    "ikey": {"type": "string", "description": "Duo integration key."},
    "skey": {"type": "string", "description": "Duo secret key. Write-only."},
    "host": {
        "type": "string",
        "description": "Duo API hostname, e.g. api-xxxx.duosecurity.com.",
    },
}

_APNS_PROPERTIES = {
    "bundle_id": {"type": ["string", "null"], "description": "iOS app bundle ID."},
    "p12": {
        "type": ["string", "null"],
        "description": "Base64 APNs .p12 certificate with key. Write-only.",
    },
    "sandbox": {"type": "boolean", "description": "Use the APNs sandbox environment."},
}

_SNS_PROPERTIES = {
    "aws_access_key_id": {
        "type": ["string", "null"],
        "description": "Access key ID of the IAM user Auth0 publishes to SNS with.",
    },
    "aws_secret_access_key": {
        "type": ["string", "null"],
        "description": "AWS secret access key. Write-only.",
    },
    "aws_region": {
        "type": ["string", "null"],
        "description": "AWS region, e.g. us-east-1.",
    },
    "sns_apns_platform_application_arn": {
        "type": ["string", "null"],
        "description": "SNS platform application ARN for iOS.",
    },
    "sns_gcm_platform_application_arn": {
        "type": ["string", "null"],
        "description": "SNS platform application ARN for Android.",
    },
}


_ACTION_MODULE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Actions module ID. Get one from auth0.list_action_modules.",
    "x-enum-from": "auth0.list_action_modules",
    "x-enum-value-path": "$.modules[*].id",
    "x-enum-label-path": "$.modules[*].name",
}

_ACTION_MODULE_VERSION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Module version ID. Get one from auth0.list_action_module_versions.",
}


_EVENT_STREAM_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Event stream ID (est_*). Get one from auth0.list_event_streams.",
    "x-enum-from": "auth0.list_event_streams",
    "x-enum-value-path": "$.event_streams[*].id",
    "x-enum-label-path": "$.event_streams[*].name",
}

_EVENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Event ID. Get one from auth0.list_event_deliveries.",
}

_EVENT_TYPES = {
    "type": "array",
    "items": {"type": "string", "description": "Event type, e.g. user.created."},
    "description": "Event types, e.g. user.created or organization.member.added.",
}

_EVENT_STREAM_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 128,
        "description": "Display name of the stream.",
    },
    "subscriptions": {
        **_EVENT_TYPES,
        "description": "Event types the stream forwards, e.g. user.created.",
    },
    "destination": {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": ["webhook", "eventbridge", "action"],
                "description": "Where events are sent.",
            },
            "configuration": {
                "type": "object",
                "properties": {
                    "webhook_endpoint": {
                        "type": "string",
                        "pattern": "^https://",
                        "description": "Webhook HTTPS URL (webhook only).",
                    },
                    "webhook_authorization": {
                        "type": "object",
                        "properties": {
                            "method": {
                                "type": "string",
                                "enum": ["basic", "bearer", "custom_header"],
                                "description": "How Auth0 authenticates to the webhook.",
                            },
                            "username": {
                                "type": "string",
                                "description": "Basic auth username.",
                            },
                            "password": {
                                "type": "string",
                                "description": "Basic auth password. Write-only.",
                            },
                            "token": {
                                "type": "string",
                                "description": "Bearer token. Write-only.",
                            },
                            "header_key": {
                                "type": "string",
                                "description": "Custom header name.",
                            },
                            "header_value": {
                                "type": "string",
                                "description": "Custom header value. Write-only.",
                            },
                        },
                        "required": ["method"],
                        "description": "Webhook credentials (webhook only).",
                    },
                    "aws_account_id": {
                        "type": "string",
                        "pattern": "^[0-9]{12}$",
                        "description": "12-digit AWS account ID (eventbridge only).",
                    },
                    "aws_region": {
                        "type": "string",
                        "description": "AWS region, e.g. us-east-1 (eventbridge only).",
                    },
                    "action_id": {
                        "type": "string",
                        "description": "Action to run (action only). Get one from auth0.list_actions.",
                    },
                },
                "description": "Settings for the destination type.",
            },
        },
        "required": ["type", "configuration"],
        "description": "Where the stream delivers events.",
    },
    "status": {
        "type": "string",
        "enum": ["enabled", "disabled"],
        "description": "Whether the stream forwards events.",
    },
}

_DATE_FROM = {
    "type": "string",
    "format": "date-time",
    "description": "RFC 3339 start time, inclusive, without fractional seconds.",
}

_DATE_TO = {
    "type": "string",
    "format": "date-time",
    "description": "RFC 3339 end time, exclusive, without fractional seconds.",
}


_BRANDING_THEME_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Branding theme ID. Get it from auth0.get_default_branding_theme.",
}

_BRANDING_THEME_PROPERTIES = {
    "borders": {
        "type": "object",
        "description": "Button, input and widget borders: radius, weight, style and widget shadow.",
    },
    "colors": {
        "type": "object",
        "description": "Hex colors for text, buttons, inputs, links, widget and states.",
    },
    "fonts": {
        "type": "object",
        "description": "font_url, reference_text_size, links_style and per-element bold and size.",
    },
    "page_background": {
        "type": "object",
        "description": "background_color, background_image_url and page_layout (center, left, right).",
    },
    "widget": {
        "type": "object",
        "description": "Logo URL, height and position, header alignment and social button layout.",
    },
    "identifiers": {
        "type": "object",
        "description": "login_display, otp_autocomplete and phone_display settings.",
    },
    "displayName": {
        "type": "string",
        "maxLength": 2048,
        "description": "Name shown for the theme.",
    },
}

_PHONE_PROVIDER_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Phone provider ID. Get one from auth0.list_branding_phone_providers.",
    "x-enum-from": "auth0.list_branding_phone_providers",
    "x-enum-value-path": "$.providers[*].id",
    "x-enum-label-path": "$.providers[*].name",
}

_PHONE_PROVIDER_PROPERTIES = {
    "name": {
        "type": "string",
        "enum": ["twilio", "custom"],
        "description": "Provider type. custom sends through an Action.",
    },
    "disabled": {
        "type": "boolean",
        "description": "Turn the provider off without deleting it.",
    },
    "configuration": {
        "type": "object",
        "properties": {
            "sid": {
                "type": "string",
                "description": "Twilio account SID (twilio only).",
            },
            "default_from": {
                "type": "string",
                "description": "Sender phone number (twilio only).",
            },
            "mssid": {
                "type": "string",
                "description": "Twilio Messaging Service SID (twilio only).",
            },
            "delivery_methods": {
                "type": "array",
                "items": {"type": "string", "enum": ["text", "voice"]},
                "description": "Channels the provider sends on.",
            },
        },
        "description": "Provider settings.",
    },
    "credentials": {
        "type": "object",
        "properties": {
            "auth_token": {
                "type": "string",
                "description": "Twilio auth token. Write-only.",
            },
        },
        "description": "Provider credentials. Use an empty object for custom. Write-only.",
    },
}

_PHONE_TEMPLATE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Phone template ID. Get one from auth0.list_branding_phone_templates.",
    "x-enum-from": "auth0.list_branding_phone_templates",
    "x-enum-value-path": "$.templates[*].id",
    "x-enum-label-path": "$.templates[*].type",
}

_PHONE_TEMPLATE_CONTENT = {
    "type": "object",
    "properties": {
        "from": {
            "type": "string",
            "maxLength": 16,
            "description": "Sender phone number.",
        },
        "body": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "SMS message text."},
                "voice": {"type": "string", "description": "Voice call script."},
            },
            "description": "Message content per channel.",
        },
    },
    "description": "Sender and message content.",
}

_PHONE_TEST_PROPERTIES = {
    "to": {
        "type": "string",
        "minLength": 1,
        "maxLength": 16,
        "description": "Phone number that receives the test message.",
    },
    "delivery_method": {
        "type": "string",
        "enum": ["text", "voice"],
        "description": "Send as SMS or voice call.",
    },
}

_DISABLED_FILTER = {
    "type": "boolean",
    "description": "true lists only disabled entries, false only enabled ones.",
}


_FLOW_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Flow ID (af_*). Get one from auth0.list_flows.",
    "x-enum-from": "auth0.list_flows",
    "x-enum-value-path": "$.flows[*].id",
    "x-enum-label-path": "$.flows[*].name",
}

_FLOW_EXECUTION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Flow execution ID. Get one from auth0.list_flow_executions.",
}

_FLOW_ACTIONS = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Step ID, unique in the flow."},
            "type": {
                "type": "string",
                "description": "Integration, e.g. HTTP, AUTH0, SLACK or FLOW.",
            },
            "action": {
                "type": "string",
                "description": "Operation, e.g. SEND_REQUEST or UPDATE_USER.",
            },
            "alias": {"type": "string", "description": "Label shown in the editor."},
            "allow_failure": {
                "type": "boolean",
                "description": "Continue the flow if this step fails.",
            },
            "mask_output": {
                "type": "boolean",
                "description": "Hide this step's output in executions.",
            },
            "params": {
                "type": "object",
                "description": "Step settings for the chosen action.",
            },
        },
        "required": ["id", "type", "action"],
    },
    "description": "Ordered steps the flow runs.",
}

_FLOW_VAULT_CONNECTION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Flows Vault connection ID (ac_*). Get one from auth0.list_flow_vault_connections.",
    "x-enum-from": "auth0.list_flow_vault_connections",
    "x-enum-value-path": "$.connections[*].id",
    "x-enum-label-path": "$.connections[*].name",
}

_FLOW_VAULT_SETUP = {
    "type": "object",
    "properties": {
        "type": {
            "type": "string",
            "description": "Setup kind, e.g. API_KEY, BASIC_AUTH or OAUTH_CLIENT_CREDENTIALS.",
        },
    },
    "required": ["type"],
    "description": "Credentials for the app, e.g. an API key. Write-only.",
}

_FORM_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Form ID (ap_*). Get one from auth0.list_forms.",
    "x-enum-from": "auth0.list_forms",
    "x-enum-value-path": "$.forms[*].id",
    "x-enum-label-path": "$.forms[*].name",
}

_FORM_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 150,
        "description": "Form name.",
    },
    "nodes": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Steps, flows and routers that make up the form.",
    },
    "start": {
        "type": "object",
        "description": "Entry point: next_node, hidden_fields and coordinates.",
    },
    "ending": {
        "type": "object",
        "description": "What happens after the last node, e.g. resume_flow.",
    },
    "style": {"type": "object", "description": "Custom CSS for the form."},
    "messages": {
        "type": "object",
        "description": "Custom error and validation messages.",
    },
    "languages": {
        "type": "object",
        "description": "primary language and default language.",
    },
    "translations": {
        "type": "object",
        "description": "Text per language code, keyed by node.",
    },
}


_CLIENT_PROFILE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Client profile ID. Get one from auth0.list_client_profiles.",
    "x-enum-from": "auth0.list_client_profiles",
    "x-enum-value-path": "$.client_profiles[*].id",
    "x-enum-label-path": "$.client_profiles[*].name",
}

_CLIENT_PROFILE_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 128,
        "description": "Profile name.",
    },
    "description": {
        "type": ["string", "null"],
        "maxLength": 256,
        "description": "What the profile is for. null clears it.",
    },
    "client_configuration": {
        "type": "object",
        "description": "Defaults for matched clients: refresh_token, organization_usage and more.",
    },
    "apply_policy": {
        "type": "object",
        "properties": {
            "external_metadata_type": {
                "type": "string",
                "enum": ["cimd"],
                "description": "Metadata type of clients to match.",
            },
            "external_metadata_created_by": {
                "type": "string",
                "enum": ["client"],
                "description": "Who created the matched clients' metadata.",
            },
        },
        "required": ["external_metadata_type", "external_metadata_created_by"],
        "description": "Which clients the profile governs.",
    },
}

_CIMD_URL = {
    "type": "string",
    "minLength": 1,
    "maxLength": 120,
    "pattern": "^https://",
    "description": "HTTPS URL of the Client ID Metadata Document.",
}

_CONNECTION_PROFILE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Connection profile ID. Get one from auth0.list_connection_profiles.",
    "x-enum-from": "auth0.list_connection_profiles",
    "x-enum-value-path": "$.connection_profiles[*].id",
    "x-enum-label-path": "$.connection_profiles[*].name",
}

_CONNECTION_PROFILE_TEMPLATE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Template ID. Get one from auth0.list_connection_profile_templates.",
    "x-enum-from": "auth0.list_connection_profile_templates",
    "x-enum-value-path": "$.connection_profile_templates[*].id",
    "x-enum-label-path": "$.connection_profile_templates[*].display_name",
}

_CONNECTION_PROFILE_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 50,
        "description": "Profile name.",
    },
    "organization": {
        "type": "object",
        "properties": {
            "show_as_button": {
                "type": "string",
                "enum": ["none", "optional", "required"],
                "description": "Whether org admins can show the connection as a button.",
            },
            "assign_membership_on_login": {
                "type": "string",
                "enum": ["none", "optional", "required"],
                "description": "Whether login adds users to the organization.",
            },
        },
        "description": "Organization settings for connections made from the profile.",
    },
    "connection_name_prefix_template": {
        "type": "string",
        "maxLength": 15,
        "description": "Prefix for new connection names. May use {org_id} or {org_name}.",
    },
    "enabled_features": {
        "type": "array",
        "items": {
            "type": "string",
            "enum": ["scim", "universal_logout", "directory_sync"],
        },
        "description": "Features the connections may use.",
    },
    "connection_config": {
        "type": "object",
        "description": "Connection settings to apply.",
    },
    "strategy_overrides": {
        "type": "object",
        "description": "Per-strategy overrides keyed by strategy, e.g. okta or samlp.",
    },
    "provisioning": {
        "type": "object",
        "description": "SCIM and Google Workspace provisioning settings.",
    },
    "cross_app_access_resource_app": {
        "type": "object",
        "description": "Whether org admins may enable Cross App Access on their IdP.",
    },
}

_USER_ATTRIBUTE_PROFILE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "User attribute profile ID. Get one from auth0.list_user_attribute_profiles.",
    "x-enum-from": "auth0.list_user_attribute_profiles",
    "x-enum-value-path": "$.user_attribute_profiles[*].id",
    "x-enum-label-path": "$.user_attribute_profiles[*].name",
}

_USER_ATTRIBUTE_TEMPLATE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Template ID. Get one from auth0.list_user_attribute_profile_templates.",
    "x-enum-from": "auth0.list_user_attribute_profile_templates",
    "x-enum-value-path": "$.user_attribute_profile_templates[*].id",
    "x-enum-label-path": "$.user_attribute_profile_templates[*].display_name",
}

_USER_ATTRIBUTE_PROFILE_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 128,
        "description": "Profile name.",
    },
    "user_id": {
        "type": "object",
        "description": "How the user ID maps: oidc_mapping, saml_mapping, scim_mapping, overrides.",
    },
    "user_attributes": {
        "type": "object",
        "description": "Attribute name to mapping, e.g. email to its OIDC, SAML and SCIM fields.",
    },
}

_TOKEN_EXCHANGE_PROFILE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Token exchange profile ID. Get one from auth0.list_token_exchange_profiles.",
    "x-enum-from": "auth0.list_token_exchange_profiles",
    "x-enum-value-path": "$.token_exchange_profiles[*].id",
    "x-enum-label-path": "$.token_exchange_profiles[*].name",
}

_SUBJECT_TOKEN_TYPE = {
    "type": "string",
    "minLength": 8,
    "maxLength": 100,
    "description": "Unique URI the profile matches, e.g. urn:acme:legacy-token.",
}

_SELF_SERVICE_PROFILE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Self-service profile ID (ssp_*). Get one from auth0.list_self_service_profiles.",
    "x-enum-from": "auth0.list_self_service_profiles",
    "x-enum-value-path": "$.self_service_profiles[*].id",
    "x-enum-label-path": "$.self_service_profiles[*].name",
}

_SELF_SERVICE_PROFILE_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 100,
        "description": "Profile name.",
    },
    "description": {
        "type": ["string", "null"],
        "maxLength": 140,
        "description": "What the profile is for.",
    },
    "branding": {
        "type": ["object", "null"],
        "properties": {
            "logo_url": {
                "type": "string",
                "pattern": "^https://",
                "description": "HTTPS logo URL.",
            },
            "colors": {
                "type": "object",
                "properties": {
                    "primary": {
                        "type": "string",
                        "description": "Primary hex color, e.g. #19aecc.",
                    },
                },
                "description": "Brand colors.",
            },
        },
        "description": "Logo and colors of the setup assistant.",
    },
    "allowed_strategies": {
        "type": "array",
        "items": {
            "type": "string",
            "enum": [
                "oidc",
                "samlp",
                "waad",
                "google-apps",
                "adfs",
                "okta",
                "auth0-samlp",
                "okta-samlp",
                "keycloak-samlp",
                "pingfederate",
            ],
        },
        "description": "Identity providers the customer admin can pick.",
    },
    "user_attributes": {
        "type": ["array", "null"],
        "items": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Attribute name, e.g. email.",
                },
                "description": {
                    "type": "string",
                    "description": "What the attribute holds.",
                },
                "is_optional": {
                    "type": "boolean",
                    "description": "Whether mapping it is optional.",
                },
            },
            "required": ["name", "description", "is_optional"],
        },
        "description": "Attributes the admin maps from their IdP.",
    },
    "user_attribute_profile_id": {
        "type": ["string", "null"],
        "description": "User attribute profile to use. Get one from auth0.list_user_attribute_profiles.",
    },
}

_SELF_SERVICE_TEXT_LANGUAGE = {
    "type": "string",
    "enum": ["en"],
    "description": "Language of the text.",
}

_SELF_SERVICE_TEXT_PAGE = {
    "type": "string",
    "enum": ["get-started"],
    "description": "Page of the setup assistant.",
}


_EXPERIMENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Experiment ID. Get one from auth0.list_experiments.",
    "x-enum-from": "auth0.list_experiments",
    "x-enum-value-path": "$.experiments[*].id",
    "x-enum-label-path": "$.experiments[*].name",
}

_FEATURE_FLAG_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Feature flag ID (flg_*). Get one from auth0.list_feature_flags.",
    "x-enum-from": "auth0.list_feature_flags",
    "x-enum-value-path": "$.feature_flags[*].id",
    "x-enum-label-path": "$.feature_flags[*].name",
}

_FLAG_VARIATION_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Variation ID (var_*). Get one from auth0.list_feature_flag_variations.",
}

_SEGMENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Segment ID (seg_*). Get one from auth0.list_experiment_segments.",
    "x-enum-from": "auth0.list_experiment_segments",
    "x-enum-value-path": "$.segments[*].id",
    "x-enum-label-path": "$.segments[*].name",
}

_EXPERIMENT_TAKE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 50,
    "description": "Page size, up to 50.",
}

_EXPERIMENT_NAME = {
    "type": "string",
    "minLength": 3,
    "maxLength": 255,
    "description": "Readable name.",
}

_EXPERIMENT_DESCRIPTION = {
    "type": ["string", "null"],
    "minLength": 3,
    "maxLength": 1024,
    "description": "What it is for. null clears it on update.",
}

_AUTHENTICATION_FLOW = {
    "type": "string",
    "enum": [
        "authentication",
        "mfa_enrollment",
        "mfa_challenge",
        "password_reset",
        "passkey_enrollment",
        "all",
    ],
    "description": "Login flow the experiment runs in.",
}

_EXPERIMENT_PROPERTIES = {
    "name": _EXPERIMENT_NAME,
    "description": _EXPERIMENT_DESCRIPTION,
    "authentication_flow": _AUTHENTICATION_FLOW,
    "default_config": {
        "type": "string",
        "enum": ["tenant", "flag"],
        "description": "For Auth0 flags, resolve unset keys from tenant settings or flag defaults.",
    },
    "allocations": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "variation_id": {
                    **_FLAG_VARIATION_ID,
                    "description": "Variation to serve.",
                },
                "weight": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Traffic percentage (percentage strategy).",
                },
                "segment_id": {
                    "type": "string",
                    "description": "Segment targeted (segment strategy).",
                },
                "priority": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Evaluation order, 1 first (segment strategy).",
                },
                "is_control": {
                    "type": "boolean",
                    "description": "Whether this is the control group.",
                },
                "is_fallback": {
                    "type": "boolean",
                    "description": "Default when no segment matches.",
                },
            },
            "required": ["variation_id", "is_control"],
        },
        "description": "Traffic split across variations. Locked while the experiment is active.",
    },
    "levels": {
        "type": "array",
        "minItems": 1,
        "items": {"type": "integer", "minimum": 0, "maximum": 100},
        "description": "Ramp exposure percentages, strictly increasing.",
    },
}

_SEGMENT_RULES = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "match": {
                "type": "object",
                "description": "Conditions that must match, e.g. client_id or connection.",
            },
            "not_match": {
                "type": "object",
                "description": "Conditions that must not match.",
            },
        },
    },
    "description": "Rules; a request is in the segment if any rule matches.",
}


_AGENT_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Agent ID. Get one from auth0.list_agents.",
    "x-enum-from": "auth0.list_agents",
    "x-enum-value-path": "$.agents[*].agent_id",
    "x-enum-label-path": "$.agents[*].name",
}

_AGENT_NAME = {
    "type": "string",
    "minLength": 1,
    "maxLength": 255,
    "pattern": "^[^<>]+$",
    "description": "Agent name. Cannot contain < or >.",
}

_PORTAL_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Portal ID. Get one from auth0.list_portals.",
    "x-enum-from": "auth0.list_portals",
    "x-enum-value-path": "$.portals[*].id",
    "x-enum-label-path": "$.portals[*].name",
}

_PORTAL_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 150,
        "description": "Portal name.",
    },
    "slug": {
        "type": "string",
        "minLength": 1,
        "description": "URL path segment of the portal.",
    },
    "client": {
        "type": "object",
        "properties": {
            "token_endpoint_auth_method": {
                "type": "string",
                "enum": ["client_secret_post"],
                "description": "How the portal authenticates its application.",
            },
            "client_id": {
                "type": "string",
                "description": "Application the portal signs in with.",
            },
            "client_secret": {
                "type": "string",
                "description": "That application's secret. Write-only.",
            },
        },
        "required": ["token_endpoint_auth_method", "client_id", "client_secret"],
        "description": "Application the portal uses. Get a client_id from auth0.list_clients.",
    },
    "navigation": {
        "type": ["object", "null"],
        "description": "Sidebar navigation components.",
    },
    "pages": {
        "type": ["object", "null"],
        "description": "default page slug and the standard pages with their components.",
    },
    "custom_code": {
        "type": ["object", "null"],
        "properties": {
            "head": {
                "type": "string",
                "maxLength": 10000,
                "description": "HTML injected into <head> on custom domains.",
            },
        },
        "description": "Custom code for the portal.",
    },
}

_RATE_LIMIT_POLICY_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Rate limit policy ID. Get one from auth0.list_rate_limit_policies.",
    "x-enum-from": "auth0.list_rate_limit_policies",
    "x-enum-value-path": "$.rate_limit_policies[*].id",
    "x-enum-label-path": "$.rate_limit_policies[*].consumer_selector",
}

_RATE_LIMIT_CONFIGURATION = {
    "type": "object",
    "properties": {
        "action": {
            "type": "string",
            "enum": ["allow", "block", "log", "redirect"],
            "description": "What to do when the limit is exceeded.",
        },
        "limit": {
            "type": "integer",
            "minimum": 0,
            "maximum": 10000,
            "description": "Requests per second allowed. Needed except for allow.",
        },
        "redirect_uri": {
            "type": "string",
            "pattern": "^https://",
            "description": "HTTPS URL to send traffic to (redirect only).",
        },
    },
    "required": ["action"],
    "description": "Limit and action of the policy.",
}

_RATE_LIMIT_SELECTOR = {
    "type": "string",
    "maxLength": 255,
    "description": "Which clients it applies to: a client_id, or a category such as all.",
}

_VC_TEMPLATE_ID = {
    "type": "string",
    "minLength": 1,
    "description": "Verification template ID. Get one from auth0.list_vc_templates.",
    "x-enum-from": "auth0.list_vc_templates",
    "x-enum-value-path": "$.templates[*].id",
    "x-enum-label-path": "$.templates[*].name",
}

_VC_TEMPLATE_PROPERTIES = {
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 255,
        "description": "Template name.",
    },
    "type": {
        "type": "string",
        "minLength": 1,
        "maxLength": 255,
        "description": "Credential type, e.g. mdl.",
    },
    "dialect": {
        "type": "string",
        "enum": ["simplified/1.0"],
        "description": "Presentation request dialect.",
    },
    "presentation": {
        "type": "object",
        "description": "Fields to request, e.g. org.iso.18013.5.1.mDL with family_name: true.",
    },
    "well_known_trusted_issuers": {
        "type": "string",
        "enum": ["aamva"],
        "description": "Trusted issuer list to verify against.",
    },
}


_READ_CAPABILITY_IDS = [
    "auth0.list_users",
    "auth0.get_user",
    "auth0.list_connections",
    "auth0.list_clients",
    "auth0.list_roles",
    "auth0.list_logs",
    "auth0.get_user_logs",
    "auth0.list_user_roles",
    "auth0.list_user_permissions",
    "auth0.list_role_users",
    "auth0.list_role_permissions",
    "auth0.list_organizations",
    "auth0.list_user_organizations",
    "auth0.list_actions",
    "auth0.list_resource_servers",
    "auth0.get_users_by_email",
    "auth0.list_user_enrollments",
    "auth0.list_user_authentication_methods",
    "auth0.get_user_authentication_method",
    "auth0.list_user_sessions",
    "auth0.list_user_refresh_tokens",
    "auth0.get_user_blocks",
    "auth0.get_user_blocks_by_identifier",
    "auth0.check_ip_blocked",
    "auth0.get_role",
    "auth0.get_organization",
    "auth0.get_organization_by_name",
    "auth0.list_organization_members",
    "auth0.list_organization_member_roles",
    "auth0.list_organization_invitations",
    "auth0.get_organization_invitation",
    "auth0.list_organization_connections",
    "auth0.get_organization_connection",
    "auth0.get_client",
    "auth0.list_client_credentials",
    "auth0.get_client_credential",
    "auth0.list_client_grants",
    "auth0.get_client_grant",
    "auth0.list_client_grant_organizations",
    "auth0.get_resource_server",
    "auth0.get_log",
    "auth0.get_active_users_count",
    "auth0.get_daily_stats",
    "auth0.list_grants",
    "auth0.list_device_credentials",
    "auth0.get_session",
    "auth0.list_refresh_tokens",
    "auth0.get_refresh_token",
    "auth0.get_job",
    "auth0.list_job_errors",
    "auth0.get_action",
    "auth0.list_action_versions",
    "auth0.get_action_version",
    "auth0.get_action_execution",
    "auth0.list_action_triggers",
    "auth0.list_trigger_bindings",
    "auth0.get_attack_protection_setting",
    "auth0.list_groups",
    "auth0.get_group",
    "auth0.list_group_members",
    "auth0.list_group_roles",
    "auth0.list_role_groups",
    "auth0.list_user_groups",
    "auth0.list_user_effective_roles",
    "auth0.list_user_role_source_groups",
    "auth0.list_user_effective_permissions",
    "auth0.list_user_permission_source_roles",
    "auth0.list_user_connected_accounts",
    "auth0.list_user_consent_signing_keys",
    "auth0.get_user_consent_signing_key",
    "auth0.search_clients",
    "auth0.search_client_grants",
    "auth0.search_resource_servers",
    "auth0.search_organizations",
    "auth0.list_organization_client_grants",
    "auth0.list_organization_clients",
    "auth0.get_organization_client",
    "auth0.list_organization_connection_configs",
    "auth0.get_organization_connection_config",
    "auth0.list_organization_discovery_domains",
    "auth0.get_organization_discovery_domain",
    "auth0.get_organization_discovery_domain_by_name",
    "auth0.list_organization_member_effective_roles",
    "auth0.list_organization_member_role_source_groups",
    "auth0.list_organization_role_members",
    "auth0.list_organization_groups",
    "auth0.list_organization_group_roles",
    "auth0.list_organization_role_groups",
    "auth0.get_connection_status",
    "auth0.list_connection_clients",
    "auth0.list_connection_keys",
    "auth0.list_scim_configurations",
    "auth0.get_scim_configuration",
    "auth0.get_scim_default_mapping",
    "auth0.list_scim_tokens",
    "auth0.list_directory_provisionings",
    "auth0.get_directory_provisioning",
    "auth0.get_directory_provisioning_default_mapping",
    "auth0.list_synchronized_groups",
    "auth0.list_signing_keys",
    "auth0.get_signing_key",
    "auth0.get_custom_signing_keys",
    "auth0.list_encryption_keys",
    "auth0.get_encryption_key",
    "auth0.list_network_acl_keys",
    "auth0.get_network_acl_key",
    "auth0.list_network_acls",
    "auth0.get_network_acl",
    "auth0.list_log_streams",
    "auth0.get_log_stream",
    "auth0.list_custom_domains",
    "auth0.get_custom_domain",
    "auth0.get_default_custom_domain",
    "auth0.test_custom_domain",
    "auth0.get_email_provider",
    "auth0.get_email_template",
    "auth0.get_tenant_settings",
    "auth0.get_prompt_settings",
    "auth0.get_prompt_custom_text",
    "auth0.get_prompt_partials",
    "auth0.list_prompt_renderings",
    "auth0.get_prompt_screen_rendering",
    "auth0.get_risk_assessment_settings",
    "auth0.get_new_device_assessment",
    "auth0.get_captcha_settings",
    "auth0.get_phone_provider_protection",
    "auth0.get_guardian_enrollment",
    "auth0.list_guardian_factors",
    "auth0.get_mfa_policies",
    "auth0.get_guardian_settings",
    "auth0.get_duo_settings",
    "auth0.get_email_factor_settings",
    "auth0.get_phone_factor_settings",
    "auth0.get_phone_message_types",
    "auth0.get_phone_selected_provider",
    "auth0.get_phone_templates",
    "auth0.get_phone_twilio_provider",
    "auth0.get_push_selected_provider",
    "auth0.get_push_apns_provider",
    "auth0.get_push_sns_provider",
    "auth0.list_action_modules",
    "auth0.get_action_module",
    "auth0.list_action_module_actions",
    "auth0.list_action_module_versions",
    "auth0.get_action_module_version",
    "auth0.list_event_streams",
    "auth0.get_event_stream",
    "auth0.list_event_deliveries",
    "auth0.get_event_delivery",
    "auth0.get_branding_settings",
    "auth0.get_universal_login_template",
    "auth0.get_default_branding_theme",
    "auth0.get_branding_theme",
    "auth0.list_branding_phone_providers",
    "auth0.get_branding_phone_provider",
    "auth0.list_branding_phone_templates",
    "auth0.get_branding_phone_template",
    "auth0.list_flows",
    "auth0.get_flow",
    "auth0.list_flow_executions",
    "auth0.get_flow_execution",
    "auth0.list_flow_vault_connections",
    "auth0.get_flow_vault_connection",
    "auth0.list_forms",
    "auth0.get_form",
    "auth0.list_client_profiles",
    "auth0.get_client_profile",
    "auth0.preview_cimd_client",
    "auth0.list_connection_profiles",
    "auth0.get_connection_profile",
    "auth0.list_connection_profile_templates",
    "auth0.get_connection_profile_template",
    "auth0.list_user_attribute_profiles",
    "auth0.get_user_attribute_profile",
    "auth0.list_user_attribute_profile_templates",
    "auth0.get_user_attribute_profile_template",
    "auth0.list_token_exchange_profiles",
    "auth0.get_token_exchange_profile",
    "auth0.list_self_service_profiles",
    "auth0.get_self_service_profile",
    "auth0.get_self_service_custom_text",
    "auth0.list_experiments",
    "auth0.get_experiment",
    "auth0.validate_experiment",
    "auth0.list_feature_flags",
    "auth0.get_feature_flag",
    "auth0.list_feature_flag_variations",
    "auth0.get_feature_flag_variation",
    "auth0.list_experiment_segments",
    "auth0.get_experiment_segment",
    "auth0.list_agents",
    "auth0.get_agent",
    "auth0.list_portals",
    "auth0.get_portal",
    "auth0.list_rate_limit_policies",
    "auth0.get_rate_limit_policy",
    "auth0.get_supplemental_signals",
    "auth0.list_vc_templates",
    "auth0.get_vc_template",
]

_WRITE_CAPABILITY_IDS = [
    "auth0.create_user",
    "auth0.update_user",
    "auth0.delete_user",
    "auth0.assign_roles_to_user",
    "auth0.remove_user_roles",
    "auth0.assign_user_permissions",
    "auth0.remove_user_permissions",
    "auth0.delete_user_authentication_method",
    "auth0.delete_user_authentication_methods",
    "auth0.delete_user_authenticators",
    "auth0.delete_user_multifactor_provider",
    "auth0.invalidate_user_remember_browser",
    "auth0.delete_user_sessions",
    "auth0.delete_user_refresh_tokens",
    "auth0.revoke_user_access",
    "auth0.clear_user_risk_assessments",
    "auth0.unblock_user",
    "auth0.unblock_user_by_identifier",
    "auth0.unblock_ip",
    "auth0.create_role",
    "auth0.update_role",
    "auth0.delete_role",
    "auth0.add_role_permissions",
    "auth0.remove_role_permissions",
    "auth0.assign_role_users",
    "auth0.create_organization",
    "auth0.update_organization",
    "auth0.delete_organization",
    "auth0.add_organization_members",
    "auth0.remove_organization_members",
    "auth0.assign_organization_member_roles",
    "auth0.remove_organization_member_roles",
    "auth0.create_organization_invitation",
    "auth0.delete_organization_invitation",
    "auth0.add_organization_connection",
    "auth0.update_organization_connection",
    "auth0.remove_organization_connection",
    "auth0.create_client",
    "auth0.update_client",
    "auth0.delete_client",
    "auth0.rotate_client_secret",
    "auth0.create_client_credential",
    "auth0.update_client_credential",
    "auth0.delete_client_credential",
    "auth0.create_client_grant",
    "auth0.update_client_grant",
    "auth0.delete_client_grant",
    "auth0.create_resource_server",
    "auth0.update_resource_server",
    "auth0.delete_resource_server",
    "auth0.delete_grant",
    "auth0.delete_user_grants",
    "auth0.delete_device_credential",
    "auth0.delete_session",
    "auth0.revoke_session",
    "auth0.delete_refresh_token",
    "auth0.revoke_refresh_tokens",
    "auth0.create_users_export",
    "auth0.send_verification_email",
    "auth0.create_action",
    "auth0.update_action",
    "auth0.delete_action",
    "auth0.deploy_action",
    "auth0.test_action",
    "auth0.deploy_action_version",
    "auth0.update_trigger_bindings",
    "auth0.update_brute_force_protection",
    "auth0.update_suspicious_ip_throttling",
    "auth0.update_breached_password_detection",
    "auth0.update_bot_detection",
    "auth0.delete_group",
    "auth0.assign_group_roles",
    "auth0.remove_group_roles",
    "auth0.assign_role_groups",
    "auth0.remove_role_groups",
    "auth0.delete_user_consent_signing_key",
    "auth0.create_user_authentication_method",
    "auth0.update_user_authentication_method",
    "auth0.replace_user_authentication_methods",
    "auth0.update_session",
    "auth0.update_refresh_token",
    "auth0.add_organization_client_grant",
    "auth0.remove_organization_client_grant",
    "auth0.add_organization_clients",
    "auth0.update_organization_client",
    "auth0.remove_organization_clients",
    "auth0.add_organization_connection_config",
    "auth0.update_organization_connection_config",
    "auth0.delete_organization_connection_config",
    "auth0.create_organization_discovery_domain",
    "auth0.update_organization_discovery_domain",
    "auth0.delete_organization_discovery_domain",
    "auth0.assign_organization_group_roles",
    "auth0.remove_organization_group_roles",
    "auth0.delete_connection",
    "auth0.update_connection_clients",
    "auth0.delete_connection_user_by_email",
    "auth0.create_connection_keys",
    "auth0.rotate_connection_keys",
    "auth0.create_scim_configuration",
    "auth0.update_scim_configuration",
    "auth0.delete_scim_configuration",
    "auth0.delete_scim_token",
    "auth0.create_directory_provisioning",
    "auth0.update_directory_provisioning",
    "auth0.delete_directory_provisioning",
    "auth0.add_synchronized_groups",
    "auth0.replace_synchronized_groups",
    "auth0.remove_synchronized_groups",
    "auth0.start_directory_synchronization",
    "auth0.rotate_signing_key",
    "auth0.revoke_signing_key",
    "auth0.set_custom_signing_keys",
    "auth0.delete_custom_signing_keys",
    "auth0.create_encryption_key",
    "auth0.import_encryption_key",
    "auth0.delete_encryption_key",
    "auth0.create_encryption_wrapping_key",
    "auth0.rekey_encryption_keys",
    "auth0.create_network_acl_key",
    "auth0.delete_network_acl_key",
    "auth0.create_network_acl",
    "auth0.replace_network_acl",
    "auth0.update_network_acl",
    "auth0.delete_network_acl",
    "auth0.create_log_stream",
    "auth0.update_log_stream",
    "auth0.delete_log_stream",
    "auth0.create_custom_domain",
    "auth0.update_custom_domain",
    "auth0.set_default_custom_domain",
    "auth0.delete_custom_domain",
    "auth0.verify_custom_domain",
    "auth0.configure_email_provider",
    "auth0.update_email_provider",
    "auth0.delete_email_provider",
    "auth0.create_email_template",
    "auth0.update_email_template",
    "auth0.replace_email_template",
    "auth0.update_tenant_settings",
    "auth0.update_prompt_settings",
    "auth0.set_prompt_custom_text",
    "auth0.set_prompt_partials",
    "auth0.update_prompt_renderings",
    "auth0.update_prompt_screen_rendering",
    "auth0.update_risk_assessment_settings",
    "auth0.update_new_device_assessment",
    "auth0.update_captcha_settings",
    "auth0.update_phone_provider_protection",
    "auth0.delete_guardian_enrollment",
    "auth0.create_guardian_enrollment_ticket",
    "auth0.set_guardian_factor",
    "auth0.set_mfa_policies",
    "auth0.set_guardian_settings",
    "auth0.set_duo_settings",
    "auth0.update_duo_settings",
    "auth0.set_email_factor_settings",
    "auth0.set_phone_factor_settings",
    "auth0.set_phone_message_types",
    "auth0.set_phone_selected_provider",
    "auth0.set_phone_templates",
    "auth0.set_phone_twilio_provider",
    "auth0.set_push_selected_provider",
    "auth0.set_push_apns_provider",
    "auth0.update_push_apns_provider",
    "auth0.set_push_sns_provider",
    "auth0.update_push_sns_provider",
    "auth0.set_push_fcm_provider",
    "auth0.update_push_fcm_provider",
    "auth0.set_push_fcmv1_provider",
    "auth0.update_push_fcmv1_provider",
    "auth0.create_action_module",
    "auth0.update_action_module",
    "auth0.delete_action_module",
    "auth0.publish_action_module",
    "auth0.rollback_action_module",
    "auth0.create_event_stream",
    "auth0.update_event_stream",
    "auth0.delete_event_stream",
    "auth0.redeliver_events",
    "auth0.redeliver_event",
    "auth0.test_event_stream",
    "auth0.update_branding_settings",
    "auth0.set_universal_login_template",
    "auth0.delete_universal_login_template",
    "auth0.create_branding_theme",
    "auth0.update_branding_theme",
    "auth0.delete_branding_theme",
    "auth0.create_branding_phone_provider",
    "auth0.update_branding_phone_provider",
    "auth0.delete_branding_phone_provider",
    "auth0.test_branding_phone_provider",
    "auth0.create_branding_phone_template",
    "auth0.update_branding_phone_template",
    "auth0.reset_branding_phone_template",
    "auth0.delete_branding_phone_template",
    "auth0.test_branding_phone_template",
    "auth0.create_flow",
    "auth0.update_flow",
    "auth0.delete_flow",
    "auth0.delete_flow_execution",
    "auth0.create_flow_vault_connection",
    "auth0.update_flow_vault_connection",
    "auth0.delete_flow_vault_connection",
    "auth0.create_form",
    "auth0.update_form",
    "auth0.delete_form",
    "auth0.create_client_profile",
    "auth0.update_client_profile",
    "auth0.delete_client_profile",
    "auth0.register_cimd_client",
    "auth0.create_connection_profile",
    "auth0.update_connection_profile",
    "auth0.delete_connection_profile",
    "auth0.create_user_attribute_profile",
    "auth0.update_user_attribute_profile",
    "auth0.delete_user_attribute_profile",
    "auth0.create_token_exchange_profile",
    "auth0.update_token_exchange_profile",
    "auth0.delete_token_exchange_profile",
    "auth0.create_self_service_profile",
    "auth0.update_self_service_profile",
    "auth0.delete_self_service_profile",
    "auth0.set_self_service_custom_text",
    "auth0.revoke_sso_ticket",
    "auth0.create_experiment",
    "auth0.update_experiment",
    "auth0.delete_experiment",
    "auth0.advance_experiment_ramp",
    "auth0.create_feature_flag",
    "auth0.update_feature_flag",
    "auth0.delete_feature_flag",
    "auth0.create_feature_flag_variation",
    "auth0.update_feature_flag_variation",
    "auth0.delete_feature_flag_variation",
    "auth0.create_experiment_segment",
    "auth0.update_experiment_segment",
    "auth0.delete_experiment_segment",
    "auth0.create_agent",
    "auth0.update_agent",
    "auth0.delete_agent",
    "auth0.create_portal",
    "auth0.update_portal",
    "auth0.delete_portal",
    "auth0.create_rate_limit_policy",
    "auth0.update_rate_limit_policy",
    "auth0.delete_rate_limit_policy",
    "auth0.update_supplemental_signals",
    "auth0.create_vc_template",
    "auth0.update_vc_template",
    "auth0.delete_vc_template",
]

_ALL_CAPABILITY_IDS = _READ_CAPABILITY_IDS + _WRITE_CAPABILITY_IDS

_SCOPE_OPTIONS = [
    {
        "scope": "read",
        "label": (
            "Read-only Management API access (users, groups, MFA, sessions, "
            "connections, SCIM, clients, grants, APIs, roles, organizations, "
            "Actions, flows, forms, event streams, keys, network ACLs, rate "
            "limits, log streams, custom domains, branding, email, profiles, "
            "agents, portals, experiments, tenant, prompt and attack "
            "protection settings, audit logs). Logs may contain PII."
        ),
        "capabilities": _READ_CAPABILITY_IDS,
        "default": True,
    },
    {
        "scope": "write",
        "label": (
            "Read plus every write: user lifecycle, MFA and session resets, "
            "role, group, permission and client grants, organizations, "
            "applications, APIs, connections and provisioning, Actions, "
            "flows, forms, event streams, key rotation, network ACLs, rate "
            "limits, log streams, custom domains, branding, email, profiles, "
            "agents, portals, experiments, tenant, prompt, Guardian and "
            "attack protection settings. High blast radius."
        ),
        "capabilities": _ALL_CAPABILITY_IDS,
    },
]


CAPABILITIES = [
    {
        "capability_id": "auth0.list_users",
        "provider": "auth0",
        "description": (
            "List or search users in the Auth0 tenant. Supports Lucene-style "
            "filter via `q` (search_engine=v3). Read-only."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": ("Lucene-like query (e.g. 'email:*@acme.com')."),
                },
                "search_engine": {
                    "type": "string",
                    "enum": ["v3"],
                    "default": "v3",
                    "description": "Auth0 search engine version. v3 is the only supported value.",
                },
                "connection": {
                    "type": "string",
                    "description": "Restrict to users from a single connection.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "sort": {
                    "type": "string",
                    "description": "Sort spec (e.g. 'created_at:1' or 'created_at:-1').",
                },
                "fields": _FIELDS,
            },
        },
        "required_scopes": ["read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "auth0.get_user",
        "provider": "auth0",
        "description": "Fetch a single Auth0 user by user_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "fields": _FIELDS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_user",
        "provider": "auth0",
        "description": (
            "Create a new user in a specified connection. High blast radius "
            "(writes to the tenant's identity store)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection": _AUTH0_CONNECTION_NAME,
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address (required for most database connections).",
                },
                "phone_number": {
                    "type": "string",
                    "description": "E.164 phone number (required for SMS passwordless).",
                },
                "username": {
                    "type": "string",
                    "description": "Required if the connection has requires_username=true.",
                },
                "password": {
                    "type": "string",
                    "description": (
                        "Initial password (database connections only). "
                        "Subject to the connection's password policy."
                    ),
                },
                "user_id": {
                    "type": "string",
                    "description": (
                        "Optional caller-supplied user_id (omit the strategy prefix). "
                        "Only honored for database connections."
                    ),
                },
                "given_name": {"type": "string"},
                "family_name": {"type": "string"},
                "name": {"type": "string"},
                "nickname": {"type": "string"},
                "picture": {"type": "string", "format": "uri"},
                "email_verified": {"type": "boolean"},
                "phone_verified": {"type": "boolean"},
                "verify_email": {
                    "type": "boolean",
                    "description": "Send a verification email after creation.",
                },
                "blocked": {"type": "boolean"},
                "user_metadata": {
                    "type": "object",
                    "description": "Free-form user-editable metadata (per-tenant shape).",
                },
                "app_metadata": {
                    "type": "object",
                    "description": (
                        "App-controlled metadata (roles, permissions, plan, etc.). "
                        "Often used for authorization decisions, so writes here are high risk."
                    ),
                },
            },
            "required": ["connection"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_user",
        "provider": "auth0",
        "description": (
            "Update an Auth0 user (PATCH). Mutates identity store; "
            "app_metadata writes are authorization-relevant."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "email": {"type": "string", "format": "email"},
                "phone_number": {"type": "string"},
                "username": {"type": "string"},
                "password": {"type": "string"},
                "given_name": {"type": "string"},
                "family_name": {"type": "string"},
                "name": {"type": "string"},
                "nickname": {"type": "string"},
                "picture": {"type": "string", "format": "uri"},
                "email_verified": {"type": "boolean"},
                "phone_verified": {"type": "boolean"},
                "verify_email": {"type": "boolean"},
                "blocked": {"type": "boolean"},
                "user_metadata": {"type": "object"},
                "app_metadata": {
                    "type": "object",
                    "description": (
                        "App-controlled metadata. Often used for authorization "
                        "decisions, so writes here are high risk."
                    ),
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user",
        "provider": "auth0",
        "description": (
            "Permanently delete an Auth0 user. Irreversible and high blast radius."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_connections",
        "provider": "auth0",
        "description": (
            "List identity connections (database, social, enterprise) "
            "configured for the tenant."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "strategy": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Filter by strategy (e.g. 'auth0', 'google-oauth2', 'samlp')."
                    ),
                },
                "name": {
                    "type": "string",
                    "description": "Filter by exact connection name.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "fields": _FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_clients",
        "provider": "auth0",
        "description": "List Auth0 applications (clients) configured for the tenant.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "app_type": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "native",
                            "spa",
                            "regular_web",
                            "non_interactive",
                        ],
                    },
                    "description": "Filter by application type.",
                },
                "is_global": {"type": "boolean"},
                "is_first_party": {"type": "boolean"},
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "fields": _FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_roles",
        "provider": "auth0",
        "description": (
            "List RBAC roles defined for the tenant. Use the returned IDs with "
            "assign_roles_to_user."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name_filter": {
                    "type": "string",
                    "description": "Case-insensitive prefix filter on role name.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_roles_to_user",
        "provider": "auth0",
        "description": (
            "Assign one or more RBAC roles to a user. High blast radius "
            "(directly grants authorization)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "roles": {
                    "type": "array",
                    "minItems": 1,
                    "items": _AUTH0_ROLE_ID,
                    "description": "Role IDs to assign (rol_*).",
                },
            },
            "required": ["user_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_user_roles",
        "provider": "auth0",
        "description": (
            "Revoke one or more RBAC roles from a user. Symmetric counterpart "
            "to assign_roles_to_user."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "roles": {
                    "type": "array",
                    "minItems": 1,
                    "items": _AUTH0_ROLE_ID,
                    "description": "Role IDs to remove (rol_*).",
                },
            },
            "required": ["user_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_logs",
        "provider": "auth0",
        "description": (
            "Read tenant audit logs. Logs contain sensitive PII and security events."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": (
                        "Lucene-like log filter (e.g. 'type:s' for success-login)."
                    ),
                },
                "from": {
                    "type": "string",
                    "description": (
                        "Log ID to start from (cursor pagination). Mutually "
                        "exclusive with page-based pagination beyond page 100."
                    ),
                },
                "take": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Number of entries when using cursor pagination.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "sort": {
                    "type": "string",
                    "description": "Sort spec (e.g. 'date:-1').",
                },
                "fields": _FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_user_logs",
        "provider": "auth0",
        "description": (
            "Read audit logs scoped to a single user. Same PII sensitivity as list_logs."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "sort": {
                    "type": "string",
                    "description": "Sort spec (e.g. 'date:-1').",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_roles",
        "provider": "auth0",
        "description": (
            "List the RBAC roles assigned to a user. Audit-friendly view of "
            "a user's authorization grants."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_permissions",
        "provider": "auth0",
        "description": (
            "List direct (non-role) permissions granted to a user across "
            "resource servers."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_role_users",
        "provider": "auth0",
        "description": (
            "List users that hold a given role. Reverse lookup for "
            "authorization audits."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_role_permissions",
        "provider": "auth0",
        "description": "List the permissions baked into a role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organizations",
        "provider": "auth0",
        "description": (
            "List Auth0 Organizations defined in the tenant (multi-tenant feature)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": {
                    "type": "string",
                    "description": "Checkpoint cursor (organization id) for cursor pagination.",
                },
                "take": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Page size when using checkpoint pagination.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_organizations",
        "provider": "auth0",
        "description": "List the organizations a user is a member of.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_actions",
        "provider": "auth0",
        "description": (
            "List Auth0 Actions (tenant rules engine) configured in the tenant."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "triggerId": {
                    "type": "string",
                    "description": (
                        "Filter by trigger ID (e.g. 'post-login', 'credentials-exchange')."
                    ),
                },
                "actionName": {
                    "type": "string",
                    "description": "Filter by action name (substring).",
                },
                "deployed": {
                    "type": "boolean",
                    "description": "When true, only return deployed actions.",
                },
                "installed": {
                    "type": "boolean",
                    "description": "When true, only return installed (integration) actions.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_resource_servers",
        "provider": "auth0",
        "description": (
            "List APIs (resource servers) registered in the tenant and their scopes."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifiers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by resource server identifiers (audiences).",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_users_by_email",
        "provider": "auth0",
        "description": (
            "Look up users by exact email address (case-insensitive). Read-only."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address to look up.",
                },
                "fields": _FIELDS,
            },
            "required": ["email"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_user_permissions",
        "provider": "auth0",
        "description": (
            "Grant API permissions directly to a user. High blast radius (authorization grant)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "permissions": _PERMISSIONS,
            },
            "required": ["user_id", "permissions"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_user_permissions",
        "provider": "auth0",
        "description": "Revoke directly assigned API permissions from a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "permissions": _PERMISSIONS,
            },
            "required": ["user_id", "permissions"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_user_enrollments",
        "provider": "auth0",
        "description": "List a user's Guardian MFA enrollments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_authentication_methods",
        "provider": "auth0",
        "description": (
            "List a user's authentication methods (MFA factors, passkeys, passwords)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_user_authentication_method",
        "provider": "auth0",
        "description": "Fetch one authentication method of a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "authentication_method_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Authentication method ID. Get one from auth0.list_user_authentication_methods.",
                },
            },
            "required": ["user_id", "authentication_method_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_user_authentication_method",
        "provider": "auth0",
        "description": (
            "Delete one authentication method from a user. The user must re-enroll it."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "authentication_method_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Authentication method ID. Get one from auth0.list_user_authentication_methods.",
                },
            },
            "required": ["user_id", "authentication_method_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user_authentication_methods",
        "provider": "auth0",
        "description": (
            "Delete all authentication methods of a user. The user must re-enroll MFA."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user_authenticators",
        "provider": "auth0",
        "description": "Delete all MFA authenticators and recovery codes of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user_multifactor_provider",
        "provider": "auth0",
        "description": (
            "Remove a legacy multifactor provider (Duo or Google Authenticator) from a user."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "provider": {
                    "type": "string",
                    "enum": ["duo", "google-authenticator"],
                    "description": "Multifactor provider to remove from the user.",
                },
            },
            "required": ["user_id", "provider"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.invalidate_user_remember_browser",
        "provider": "auth0",
        "description": (
            "Force MFA on the next login by forgetting all browsers the user marked as trusted."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_user_sessions",
        "provider": "auth0",
        "description": "List a user's active login sessions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "from": _FROM,
                "take": _TAKE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_user_sessions",
        "provider": "auth0",
        "description": "Log a user out everywhere by deleting all of their sessions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_user_refresh_tokens",
        "provider": "auth0",
        "description": (
            "List metadata for a user's refresh tokens. Token values are never returned."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "from": _FROM,
                "take": _TAKE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_user_refresh_tokens",
        "provider": "auth0",
        "description": "Revoke all refresh tokens of a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.revoke_user_access",
        "provider": "auth0",
        "description": (
            "Revoke a user's sessions (one or all) and, by default, their refresh tokens."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "session_id": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Revoke only this session. Get one from auth0.list_user_sessions.",
                },
                "preserve_refresh_tokens": {
                    "type": "boolean",
                    "description": "Keep the refresh tokens tied to the revoked sessions.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.clear_user_risk_assessments",
        "provider": "auth0",
        "description": (
            "Clear risk assessment state (known devices) for a user on a connection."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "connection": _AUTH0_CONNECTION_NAME,
                "assessors": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": ["new-device"]},
                    "description": "Assessors to reset for the user.",
                },
            },
            "required": ["user_id", "connection", "assessors"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_user_blocks",
        "provider": "auth0",
        "description": (
            "List brute force blocks on a user (blocked IPs and identifiers)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "consider_brute_force_enablement": _BRUTE_FORCE_FLAG,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.unblock_user",
        "provider": "auth0",
        "description": "Remove all brute force blocks on a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_user_blocks_by_identifier",
        "provider": "auth0",
        "description": (
            "List brute force blocks for a username, email, or phone number."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Username, email, or phone number the login attempts used.",
                },
                "consider_brute_force_enablement": _BRUTE_FORCE_FLAG,
            },
            "required": ["identifier"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.unblock_user_by_identifier",
        "provider": "auth0",
        "description": (
            "Remove brute force blocks for a username, email, or phone number."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Username, email, or phone number the login attempts used.",
                },
            },
            "required": ["identifier"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.check_ip_blocked",
        "provider": "auth0",
        "description": (
            "Check whether an IP address is blocked by suspicious IP throttling."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ip": _IP,
            },
            "required": ["ip"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.unblock_ip",
        "provider": "auth0",
        "description": "Remove a suspicious IP throttling block from an IP address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ip": _IP,
            },
            "required": ["ip"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_role",
        "provider": "auth0",
        "description": "Fetch a single RBAC role by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
            },
            "required": ["role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_role",
        "provider": "auth0",
        "description": "Create an RBAC role. Attach permissions afterwards with add_role_permissions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "description": "Role name shown in the dashboard and in tokens.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "Short description of what the role grants.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_role",
        "provider": "auth0",
        "description": "Rename a role or change its description.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "description": "Role name shown in the dashboard and in tokens.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "Short description of what the role grants.",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_role",
        "provider": "auth0",
        "description": "Delete a role. Users holding it lose its permissions. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
            },
            "required": ["role_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.add_role_permissions",
        "provider": "auth0",
        "description": "Add API permissions to a role. Every holder of the role gains them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "permissions": _PERMISSIONS,
            },
            "required": ["role_id", "permissions"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_role_permissions",
        "provider": "auth0",
        "description": "Remove API permissions from a role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "permissions": _PERMISSIONS,
            },
            "required": ["role_id", "permissions"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.assign_role_users",
        "provider": "auth0",
        "description": "Assign a role to one or more users. High blast radius (authorization grant).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "users": _USER_ID_LIST,
            },
            "required": ["role_id", "users"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_organization",
        "provider": "auth0",
        "description": "Fetch a single organization by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_by_name",
        "provider": "auth0",
        "description": "Fetch a single organization by its name.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Organization name. Get one from auth0.list_organizations.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_organization",
        "provider": "auth0",
        "description": "Create an organization, optionally enabling connections for it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "pattern": "^[a-z0-9_-]+$",
                    "description": "Lowercase identifier for the organization, used in login URLs.",
                },
                "display_name": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Friendly organization name shown to users.",
                },
                "branding": _ORG_BRANDING,
                "metadata": _ORG_METADATA,
                "enabled_connections": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Connections to enable, each with connection_id and optional login flags.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_organization",
        "provider": "auth0",
        "description": "Update an organization's name, display name, branding, or metadata.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "pattern": "^[a-z0-9_-]+$",
                    "description": "Lowercase identifier for the organization, used in login URLs.",
                },
                "display_name": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Friendly organization name shown to users.",
                },
                "branding": _ORG_BRANDING,
                "metadata": _ORG_METADATA,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_organization",
        "provider": "auth0",
        "description": "Delete an organization and its memberships. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_members",
        "provider": "auth0",
        "description": "List members of an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_organization_members",
        "provider": "auth0",
        "description": "Add users to an organization as members.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "members": _USER_ID_LIST,
            },
            "required": ["organization_id", "members"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_members",
        "provider": "auth0",
        "description": "Remove users from an organization. Their organization roles go too.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "members": _USER_ID_LIST,
            },
            "required": ["organization_id", "members"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_member_roles",
        "provider": "auth0",
        "description": "List the roles a member holds inside an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["organization_id", "user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_organization_member_roles",
        "provider": "auth0",
        "description": "Assign roles to an organization member. High blast radius (authorization grant).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "user_id": _AUTH0_USER_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["organization_id", "user_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_member_roles",
        "provider": "auth0",
        "description": "Remove roles from an organization member.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "user_id": _AUTH0_USER_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["organization_id", "user_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_invitations",
        "provider": "auth0",
        "description": "List pending invitations of an organization. Invitation URLs are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "sort": {
                    "type": "string",
                    "description": "Sort spec, e.g. 'created_at:-1'.",
                },
                "fields": _FIELDS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_invitation",
        "provider": "auth0",
        "description": "Fetch one organization invitation. The invitation URL is removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "invitation_id": _INVITATION_ID,
            },
            "required": ["organization_id", "invitation_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_organization_invitation",
        "provider": "auth0",
        "description": "Invite a person to an organization by email. Auth0 sends the invite email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "inviter_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Name of the person sending the invite, shown in the email.",
                },
                "invitee_email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address of the person to invite.",
                },
                "client_id": _AUTH0_CLIENT_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
                "ttl_sec": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 2592000,
                    "description": "Seconds until the invite expires. 0 uses the 7 day default.",
                },
                "roles": _ROLE_ID_LIST,
                "send_invitation_email": {
                    "type": "boolean",
                    "default": True,
                    "description": "Send the invite email. Defaults to true.",
                },
                "app_metadata": {
                    "type": "object",
                    "description": "app_metadata copied onto the user when they accept.",
                },
                "user_metadata": {
                    "type": "object",
                    "description": "user_metadata copied onto the user when they accept.",
                },
            },
            "required": [
                "organization_id",
                "inviter_name",
                "invitee_email",
                "client_id",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_organization_invitation",
        "provider": "auth0",
        "description": "Cancel a pending organization invitation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "invitation_id": _INVITATION_ID,
            },
            "required": ["organization_id", "invitation_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_connections",
        "provider": "auth0",
        "description": "List connections enabled for an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_connection",
        "provider": "auth0",
        "description": "Fetch one enabled connection of an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_organization_connection",
        "provider": "auth0",
        "description": "Enable a connection for an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
                "assign_membership_on_login": _ASSIGN_MEMBERSHIP,
                "is_signup_enabled": _SIGNUP_ENABLED,
                "show_as_button": _SHOW_AS_BUTTON,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_organization_connection",
        "provider": "auth0",
        "description": "Change login settings of a connection enabled for an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
                "assign_membership_on_login": _ASSIGN_MEMBERSHIP,
                "is_signup_enabled": _SIGNUP_ENABLED,
                "show_as_button": _SHOW_AS_BUTTON,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_connection",
        "provider": "auth0",
        "description": "Disable a connection for an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_client",
        "provider": "auth0",
        "description": "Fetch one application. client_secret, signing keys, and addon keys are removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "fields": _FIELDS,
            },
            "required": ["client_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_client",
        "provider": "auth0",
        "description": "Create an application. The new client_secret is not returned; read it in the dashboard.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _CLIENT_NAME,
                **_CLIENT_PROPERTIES,
                "agent_id": {
                    **_AGENT_ID,
                    "description": "AI agent to link to the app. Get one from auth0.list_agents.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_client",
        "provider": "auth0",
        "description": "Update an application's settings (URLs, grant types, token settings).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "name": _CLIENT_NAME,
                **_CLIENT_PROPERTIES,
                "agent_id": {
                    **_AGENT_ID,
                    "type": ["string", "null"],
                    "description": "AI agent to link, from auth0.list_agents. null unlinks the current one.",
                },
            },
            "required": ["client_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_client",
        "provider": "auth0",
        "description": "Delete an application. Its users can no longer log in to it. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
            },
            "required": ["client_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.rotate_client_secret",
        "provider": "auth0",
        "description": "Rotate an application's client_secret. The old secret stops working; the new one is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
            },
            "required": ["client_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_client_credentials",
        "provider": "auth0",
        "description": "List the public keys and certificates an application uses for private_key_jwt or mTLS.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
            },
            "required": ["client_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_client_credential",
        "provider": "auth0",
        "description": "Fetch one public key or certificate credential of an application.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "credential_id": _CLIENT_CREDENTIAL_ID,
            },
            "required": ["client_id", "credential_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_client_credential",
        "provider": "auth0",
        "description": "Register a public key or certificate for an application (private_key_jwt or mTLS).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "credential_type": {
                    "type": "string",
                    "enum": ["public_key", "cert_subject_dn", "x509_cert"],
                    "description": "Kind of credential to register.",
                },
                "name": {
                    "type": "string",
                    "maxLength": 128,
                    "description": "Friendly name for the credential.",
                },
                "pem": {
                    "type": "string",
                    "description": "PEM encoded public key or X.509 certificate. Public material only.",
                },
                "subject_dn": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Certificate subject DN, for cert_subject_dn credentials.",
                },
                "alg": {
                    "type": "string",
                    "enum": ["RS256", "RS384", "PS256"],
                    "description": "Signing algorithm for public_key credentials.",
                },
                "kid": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Optional key ID. Auth0 derives one from the key if omitted.",
                },
                "parse_expiry_from_cert": {
                    "type": "boolean",
                    "description": "Take expires_at from the certificate.",
                },
                "expires_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 time after which the credential is rejected.",
                },
            },
            "required": ["client_id", "credential_type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_client_credential",
        "provider": "auth0",
        "description": "Change or clear the expiry of an application credential.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "credential_id": _CLIENT_CREDENTIAL_ID,
                "expires_at": {
                    "type": ["string", "null"],
                    "format": "date-time",
                    "description": "New ISO 8601 expiry. Pass null to remove the expiry.",
                },
            },
            "required": ["client_id", "credential_id", "expires_at"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_client_credential",
        "provider": "auth0",
        "description": "Delete a public key or certificate credential from an application.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "credential_id": _CLIENT_CREDENTIAL_ID,
            },
            "required": ["client_id", "credential_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_client_grants",
        "provider": "auth0",
        "description": "List client grants (which apps may call which APIs with which permissions).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
                "audience": {
                    "type": "string",
                    "description": "Only grants for this API identifier.",
                },
                "client_id": {
                    "type": "string",
                    "description": "Only grants for this application. Get one from auth0.list_clients.",
                },
                "allow_any_organization": _ALLOW_ANY_ORG,
                "subject_type": {
                    "type": "string",
                    "enum": ["client", "user"],
                    "description": "Only grants of this subject type.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_client_grant",
        "provider": "auth0",
        "description": "Fetch one client grant by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
            },
            "required": ["client_grant_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_client_grant",
        "provider": "auth0",
        "description": "Authorize an application to call an API with the given permissions. High blast radius.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": _AUTH0_CLIENT_ID,
                "audience": {
                    "type": "string",
                    "minLength": 1,
                    "description": "API identifier. Get one from auth0.list_resource_servers.",
                },
                "scope": _GRANT_SCOPES,
                "organization_usage": _GRANT_ORG_USAGE,
                "allow_any_organization": _ALLOW_ANY_ORG,
                "subject_type": {
                    "type": "string",
                    "enum": ["client", "user"],
                    "description": "Grant machine access (client) or user delegated access (user).",
                },
            },
            "required": ["client_id", "audience"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_client_grant",
        "provider": "auth0",
        "description": "Change the permissions or organization settings of a client grant.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
                "scope": _GRANT_SCOPES,
                "organization_usage": _GRANT_ORG_USAGE,
                "allow_any_organization": _ALLOW_ANY_ORG,
            },
            "required": ["client_grant_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_client_grant",
        "provider": "auth0",
        "description": "Delete a client grant. The application loses access to the API.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
            },
            "required": ["client_grant_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_client_grant_organizations",
        "provider": "auth0",
        "description": "List organizations associated with a client grant.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["client_grant_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_resource_server",
        "provider": "auth0",
        "description": "Fetch one API (resource server). signing_secret is removed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_server_id": _AUTH0_RESOURCE_SERVER_ID,
            },
            "required": ["resource_server_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_resource_server",
        "provider": "auth0",
        "description": "Register an API (resource server) and its permissions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Unique API identifier used as the token audience, usually a URL.",
                },
                **_RESOURCE_SERVER_PROPERTIES,
            },
            "required": ["identifier"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_resource_server",
        "provider": "auth0",
        "description": "Update an API's name, permissions, or token settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_server_id": _AUTH0_RESOURCE_SERVER_ID,
                **_RESOURCE_SERVER_PROPERTIES,
            },
            "required": ["resource_server_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_resource_server",
        "provider": "auth0",
        "description": "Delete an API. Tokens can no longer be issued for it. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_server_id": _AUTH0_RESOURCE_SERVER_ID,
            },
            "required": ["resource_server_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_log",
        "provider": "auth0",
        "description": "Fetch one log event by ID. Contains PII and security details.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Log event ID. Get one from the log_id field of auth0.list_logs.",
                    "x-enum-from": "auth0.list_logs",
                    "x-enum-value-path": "$.logs[*].log_id",
                    "x-enum-label-path": "$.logs[*].description",
                },
            },
            "required": ["log_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_active_users_count",
        "provider": "auth0",
        "description": "Count users who logged in during the last 30 days.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_daily_stats",
        "provider": "auth0",
        "description": "Daily login, signup, and breached password counts for a date range.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _STATS_DATE,
                "to": _STATS_DATE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_grants",
        "provider": "auth0",
        "description": "List consent grants users gave to applications.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "user_id": {
                    "type": "string",
                    "description": "Only grants of this user. Get one from auth0.list_users.",
                },
                "client_id": {
                    "type": "string",
                    "description": "Only grants to this application. Get one from auth0.list_clients.",
                },
                "audience": {
                    "type": "string",
                    "description": "Only grants for this API identifier.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_grant",
        "provider": "auth0",
        "description": "Revoke one consent grant. The user is asked for consent again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "grant_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Grant ID. Get one from auth0.list_grants.",
                    "x-enum-from": "auth0.list_grants",
                    "x-enum-value-path": "$.grants[*].id",
                    "x-enum-label-path": "$.grants[*].clientID",
                },
            },
            "required": ["grant_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user_grants",
        "provider": "auth0",
        "description": "Revoke every consent grant a user gave.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_device_credentials",
        "provider": "auth0",
        "description": "List device credentials (refresh tokens and public keys) bound to devices.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "fields": _FIELDS,
                "user_id": {
                    "type": "string",
                    "description": "Only credentials of this user. Get one from auth0.list_users.",
                },
                "client_id": {
                    "type": "string",
                    "description": "Only credentials for this application. Get one from auth0.list_clients.",
                },
                "type": {
                    "type": "string",
                    "enum": ["public_key", "refresh_token", "rotating_refresh_token"],
                    "description": "Only credentials of this type. Paging needs a type.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_device_credential",
        "provider": "auth0",
        "description": "Delete a device credential. The device must log in again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "device_credential_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Device credential ID. Get one from auth0.list_device_credentials.",
                    "x-enum-from": "auth0.list_device_credentials",
                    "x-enum-value-path": "$.device_credentials[*].id",
                    "x-enum-label-path": "$.device_credentials[*].device_name",
                },
            },
            "required": ["device_credential_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_session",
        "provider": "auth0",
        "description": "Fetch one login session (device, clients, authentication details).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_session",
        "provider": "auth0",
        "description": "Delete one login session. Refresh tokens tied to it keep working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.revoke_session",
        "provider": "auth0",
        "description": "Revoke one login session and the refresh tokens tied to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID,
            },
            "required": ["session_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_refresh_tokens",
        "provider": "auth0",
        "description": "List refresh token metadata for a user. Token values are never returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "client_id": {
                    "type": "string",
                    "description": "Only tokens issued to this application. Get one from auth0.list_clients.",
                },
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_refresh_token",
        "provider": "auth0",
        "description": "Fetch metadata for one refresh token.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "refresh_token_id": _REFRESH_TOKEN_ID,
            },
            "required": ["refresh_token_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_refresh_token",
        "provider": "auth0",
        "description": "Revoke one refresh token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "refresh_token_id": _REFRESH_TOKEN_ID,
            },
            "required": ["refresh_token_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.revoke_refresh_tokens",
        "provider": "auth0",
        "description": "Revoke refresh tokens in bulk by ID list, user, application, or API.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Refresh token IDs. Get them from auth0.list_refresh_tokens.",
                },
                "user_id": {
                    "type": "string",
                    "description": "Revoke tokens of this user. Get one from auth0.list_users.",
                },
                "client_id": {
                    "type": "string",
                    "description": "Revoke tokens issued to this application. Get one from auth0.list_clients.",
                },
                "audience": {
                    "type": "string",
                    "description": "Revoke tokens for this API identifier.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_job",
        "provider": "auth0",
        "description": "Check the status of an import, export, or verification email job.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_id": _JOB_ID,
            },
            "required": ["job_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_job_errors",
        "provider": "auth0",
        "description": "List per-record errors of a failed job.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_id": _JOB_ID,
            },
            "required": ["job_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_users_export",
        "provider": "auth0",
        "description": "Start a job that exports users to a file. Poll get_job for the download location.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "format": {
                    "type": "string",
                    "enum": ["json", "csv"],
                    "description": "Export file format.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum number of users to export.",
                },
                "fields": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "User profile field, e.g. 'email'.",
                            },
                            "export_as": {
                                "type": "string",
                                "description": "Column title in the CSV.",
                            },
                        },
                        "required": ["name"],
                    },
                    "description": "Fields to export. Defaults to a standard set.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.send_verification_email",
        "provider": "auth0",
        "description": "Send a user the email address verification email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "client_id": _AUTH0_CLIENT_ID,
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "identity": {
                    "type": "object",
                    "description": "Secondary identity to verify: user_id and provider from the user identities list.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_action",
        "provider": "auth0",
        "description": "Fetch one Action with its code. Secret values are never returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
            },
            "required": ["action_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_action",
        "provider": "auth0",
        "description": "Create an Action (draft). Set deploy to publish it right away.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Action name, unique in the tenant.",
                },
                "supported_triggers": _SUPPORTED_TRIGGERS,
                **_ACTION_PROPERTIES,
                "deploy": {
                    "type": "boolean",
                    "description": "Deploy the action right after creating it.",
                },
            },
            "required": ["name", "supported_triggers"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_action",
        "provider": "auth0",
        "description": "Update an Action draft (code, dependencies, secrets). Deploy to make it live.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "name": {"type": "string", "description": "New action name."},
                "supported_triggers": _SUPPORTED_TRIGGERS,
                **_ACTION_PROPERTIES,
            },
            "required": ["action_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_action",
        "provider": "auth0",
        "description": "Delete an Action. Use force to also remove its trigger bindings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "force": {
                    "type": "boolean",
                    "description": "Delete even if the action is bound to a trigger.",
                },
            },
            "required": ["action_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.deploy_action",
        "provider": "auth0",
        "description": "Deploy the current draft of an Action as a new live version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
            },
            "required": ["action_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.test_action",
        "provider": "auth0",
        "description": "Run an Action against a sample event. Its code runs and may call external services.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "payload": {
                    "type": "object",
                    "description": "Sample event object for the trigger, e.g. {event: {user: {...}}}.",
                },
            },
            "required": ["action_id", "payload"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_action_versions",
        "provider": "auth0",
        "description": "List the deployed versions of an Action.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
            "required": ["action_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_action_version",
        "provider": "auth0",
        "description": "Fetch one version of an Action.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "version_id": _ACTION_VERSION_ID,
            },
            "required": ["action_id", "version_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.deploy_action_version",
        "provider": "auth0",
        "description": "Roll an Action back to an earlier version by redeploying it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": _ACTION_ID,
                "version_id": _ACTION_VERSION_ID,
                "update_draft": {
                    "type": "boolean",
                    "description": "Also overwrite the current draft with this version.",
                },
            },
            "required": ["action_id", "version_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_action_execution",
        "provider": "auth0",
        "description": "Fetch the result of one Action execution (from a log entry's execution ID).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Execution ID from details.actions.executions of an auth0.list_logs entry.",
                },
            },
            "required": ["execution_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_action_triggers",
        "provider": "auth0",
        "description": "List the triggers Actions can bind to.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_trigger_bindings",
        "provider": "auth0",
        "description": "List the Actions bound to a trigger, in execution order.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": _TRIGGER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
            "required": ["trigger_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_trigger_bindings",
        "provider": "auth0",
        "description": "Replace the ordered list of Actions bound to a trigger. Empty list unbinds all.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_id": _TRIGGER_ID,
                "bindings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "ref": {
                                "type": "object",
                                "properties": {
                                    "type": {
                                        "type": "string",
                                        "enum": ["action_id", "action_name"],
                                        "description": "How value identifies the action.",
                                    },
                                    "value": {
                                        "type": "string",
                                        "description": "Action ID or name from auth0.list_actions.",
                                    },
                                },
                                "required": ["type", "value"],
                                "description": "Which action to bind.",
                            },
                            "display_name": {
                                "type": "string",
                                "description": "Label for the binding in the flow editor.",
                            },
                        },
                        "required": ["ref"],
                    },
                    "description": "Bindings in execution order. Replaces the existing list.",
                },
            },
            "required": ["trigger_id", "bindings"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_attack_protection_setting",
        "provider": "auth0",
        "description": "Read the settings of one attack protection feature.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature": {
                    "type": "string",
                    "enum": [
                        "brute-force-protection",
                        "suspicious-ip-throttling",
                        "breached-password-detection",
                        "bot-detection",
                    ],
                    "description": "Attack protection feature to read.",
                },
            },
            "required": ["feature"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_brute_force_protection",
        "provider": "auth0",
        "description": "Change brute force protection settings. Weakening it lowers account security.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enabled": _AP_ENABLED,
                "shields": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["block", "user_notification"]},
                    "description": "Responses when the threshold is hit.",
                },
                "allowlist": _AP_ALLOWLIST,
                "mode": {
                    "type": "string",
                    "enum": ["count_per_identifier_and_ip", "count_per_identifier"],
                    "description": "Count failures per identifier and IP, or per identifier only.",
                },
                "form_submission_mode": {
                    "type": "string",
                    "enum": ["auto", "manual"],
                    "description": "How the login form submits after a block.",
                },
                "max_attempts": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Failed attempts allowed before blocking.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_suspicious_ip_throttling",
        "provider": "auth0",
        "description": "Change suspicious IP throttling settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enabled": _AP_ENABLED,
                "shields": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["block", "admin_notification"],
                    },
                    "description": "Responses when an IP is throttled.",
                },
                "allowlist": _AP_ALLOWLIST,
                "stage": {
                    "type": "object",
                    "description": "Per-flow limits: pre-login, pre-user-registration with max_attempts and rate.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_breached_password_detection",
        "provider": "auth0",
        "description": "Change breached password detection settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enabled": _AP_ENABLED,
                "shields": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["block", "user_notification", "admin_notification"],
                    },
                    "description": "Responses when a breached password is used.",
                },
                "admin_notification_frequency": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["immediately", "daily", "weekly", "monthly"],
                    },
                    "description": "How often admins get breach summaries.",
                },
                "method": {
                    "type": "string",
                    "enum": ["standard", "enhanced"],
                    "description": "Detection method. enhanced needs the Credential Guard add-on.",
                },
                "stage": {
                    "type": "object",
                    "description": "Per-flow settings for pre-user-registration and pre-change-password.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_bot_detection",
        "provider": "auth0",
        "description": "Change bot detection level and CAPTCHA challenge policies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bot_detection_level": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "Sensitivity of bot detection.",
                },
                "challenge_password_policy": _CHALLENGE_POLICY,
                "challenge_passwordless_policy": _CHALLENGE_POLICY,
                "challenge_password_reset_policy": _CHALLENGE_POLICY,
                "allowlist": _AP_ALLOWLIST,
                "monitoring_mode_enabled": {
                    "type": "boolean",
                    "description": "Log bot detections without challenging users.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_groups",
        "provider": "auth0",
        "description": "List groups synced from directory connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "name": {"type": "string", "description": "Exact group name to match."},
                "external_id": {
                    "type": "string",
                    "description": "Group ID in the upstream directory.",
                },
                "search": {
                    "type": "string",
                    "description": "Match groups by name or external ID.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_group",
        "provider": "auth0",
        "description": "Fetch one group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_group",
        "provider": "auth0",
        "description": "Delete a group. Members lose the roles it granted.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_group_members",
        "provider": "auth0",
        "description": "List the users in a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_group_roles",
        "provider": "auth0",
        "description": "List the roles assigned to a group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_group_roles",
        "provider": "auth0",
        "description": "Assign roles to a group. Every member gets their permissions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["group_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_group_roles",
        "provider": "auth0",
        "description": "Remove roles from a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["group_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_role_groups",
        "provider": "auth0",
        "description": "List the groups that hold a role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_role_groups",
        "provider": "auth0",
        "description": "Grant a role to groups. Every member gets its permissions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "groups": _GROUP_ID_LIST,
            },
            "required": ["role_id", "groups"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_role_groups",
        "provider": "auth0",
        "description": "Take a role away from groups.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": _AUTH0_ROLE_ID,
                "groups": _GROUP_ID_LIST,
            },
            "required": ["role_id", "groups"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_user_groups",
        "provider": "auth0",
        "description": "List the groups a user belongs to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_effective_roles",
        "provider": "auth0",
        "description": "List a user's roles, both direct and inherited from groups.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_role_source_groups",
        "provider": "auth0",
        "description": "List the groups through which a user holds a role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "role_id": _AUTH0_ROLE_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["user_id", "role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_effective_permissions",
        "provider": "auth0",
        "description": "List a user's permissions on one API, from direct grants, roles and groups.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "resource_server_identifier": _RESOURCE_SERVER_IDENTIFIER,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["user_id", "resource_server_identifier"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_permission_source_roles",
        "provider": "auth0",
        "description": "List the roles that give a user one permission.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "resource_server_identifier": _RESOURCE_SERVER_IDENTIFIER,
                "permission_name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Permission name, e.g. read:reports. Get one from auth0.list_user_effective_permissions.",
                },
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["user_id", "resource_server_identifier", "permission_name"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_connected_accounts",
        "provider": "auth0",
        "description": "List third-party accounts a user connected for Token Vault. Tokens are not returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "from": _FROM,
                "take": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Page size for checkpoint pagination (max 20).",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_consent_signing_keys",
        "provider": "auth0",
        "description": "List the consent signing keys registered for a user's devices.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_user_consent_signing_key",
        "provider": "auth0",
        "description": "Fetch one consent signing key of a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "kid": _CONSENT_KEY_ID,
            },
            "required": ["user_id", "kid"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_user_consent_signing_key",
        "provider": "auth0",
        "description": "Delete a consent signing key so its device can no longer approve requests.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "kid": _CONSENT_KEY_ID,
            },
            "required": ["user_id", "kid"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.create_user_authentication_method",
        "provider": "auth0",
        "description": "Enroll an MFA factor for a user. A supplied totp_secret is never returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "type": {
                    "type": "string",
                    "enum": ["phone", "email", "totp", "webauthn-roaming", "passkey"],
                    "description": "Kind of authentication method to enroll.",
                },
                "name": {
                    "type": "string",
                    "description": "Label shown to the user for this method.",
                },
                "phone_number": {
                    "type": "string",
                    "maxLength": 30,
                    "description": "E.164 phone number (phone methods only).",
                },
                "email": {
                    "type": "string",
                    "description": "Email address that receives codes (email methods only).",
                },
                "preferred_authentication_method": {
                    "type": "string",
                    "enum": ["sms", "voice"],
                    "description": "How phone codes are delivered (phone methods only).",
                },
                "totp_secret": {
                    "type": "string",
                    "description": "Base32 TOTP seed (totp methods only). Write-only.",
                },
                "key_id": {
                    "type": "string",
                    "description": "WebAuthn credential ID (webauthn and passkey only).",
                },
                "public_key": {
                    "type": "string",
                    "description": "Base64 credential public key (webauthn and passkey only).",
                },
                "relying_party_identifier": {
                    "type": "string",
                    "description": "WebAuthn relying party ID, e.g. login.example.com.",
                },
                "aaguid": {
                    "type": "string",
                    "description": "Authenticator AAGUID (passkeys only).",
                },
                "credential_device_type": {
                    "type": "string",
                    "enum": ["single_device", "multi_device"],
                    "description": "Where the passkey is stored (passkeys only).",
                },
                "credential_backed_up": {
                    "type": "boolean",
                    "description": "Whether the passkey is backed up (passkeys only).",
                },
                "identity_user_id": {
                    "type": "string",
                    "description": "Linked identity user ID the passkey belongs to (passkeys only).",
                },
                "user_agent": {
                    "type": "string",
                    "description": "Browser user agent that created the passkey (passkeys only).",
                },
                "user_handle": {
                    "type": "string",
                    "description": "WebAuthn user handle (passkeys only).",
                },
                "transports": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Authenticator transports, e.g. usb, internal (passkeys only).",
                },
            },
            "required": ["user_id", "type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_user_authentication_method",
        "provider": "auth0",
        "description": "Rename an MFA factor or change how its phone codes are sent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "authentication_method_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Authentication method ID. Get one from auth0.list_user_authentication_methods.",
                },
                "name": {"type": "string", "description": "New label for the method."},
                "preferred_authentication_method": {
                    "type": "string",
                    "enum": ["sms", "voice"],
                    "description": "How phone codes are delivered (phone methods only).",
                },
            },
            "required": ["user_id", "authentication_method_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.replace_user_authentication_methods",
        "provider": "auth0",
        "description": "Replace all of a user's phone, email and TOTP factors with the given list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "authentication_methods": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["phone", "email", "totp"],
                                "description": "Kind of method.",
                            },
                            "name": {
                                "type": "string",
                                "maxLength": 20,
                                "description": "Label for the method.",
                            },
                            "phone_number": {
                                "type": "string",
                                "description": "E.164 phone number (phone only).",
                            },
                            "email": {
                                "type": "string",
                                "description": "Email address (email only).",
                            },
                            "totp_secret": {
                                "type": "string",
                                "description": "Base32 TOTP seed (totp only). Write-only.",
                            },
                            "preferred_authentication_method": {
                                "type": "string",
                                "enum": ["sms", "voice"],
                                "description": "Phone code delivery.",
                            },
                        },
                        "required": ["type"],
                    },
                    "description": "Full set of methods to keep. An empty list removes them all.",
                },
            },
            "required": ["user_id", "authentication_methods"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_session",
        "provider": "auth0",
        "description": "Set or clear the metadata stored on a login session.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _SESSION_ID,
                "session_metadata": _STRING_METADATA,
            },
            "required": ["session_id", "session_metadata"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_refresh_token",
        "provider": "auth0",
        "description": "Set or clear the metadata stored on a refresh token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "refresh_token_id": _REFRESH_TOKEN_ID,
                "refresh_token_metadata": _STRING_METADATA,
            },
            "required": ["refresh_token_id", "refresh_token_metadata"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.search_clients",
        "provider": "auth0",
        "description": "Search applications with a SCIM or Lucene filter. Secrets are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": _SEARCH_Q,
                "parser": _SEARCH_PARSER,
                "sort": {
                    "type": "string",
                    "enum": ["name", "updated_at"],
                    "description": "Field to sort by, ascending.",
                },
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.search_client_grants",
        "provider": "auth0",
        "description": "Search client grants with a SCIM or Lucene filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": _SEARCH_Q,
                "parser": _SEARCH_PARSER,
                "sort": {
                    "type": "string",
                    "enum": ["audience", "updated_at"],
                    "description": "Field to sort by, ascending.",
                },
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.search_resource_servers",
        "provider": "auth0",
        "description": "Search APIs with a SCIM or Lucene filter. Signing secrets are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": _SEARCH_Q,
                "parser": _SEARCH_PARSER,
                "sort": {
                    "type": "string",
                    "enum": ["identifier", "name", "updated_at"],
                    "description": "Field to sort by, ascending.",
                },
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.search_organizations",
        "provider": "auth0",
        "description": "Search organizations with a SCIM or Lucene filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": _SEARCH_Q,
                "parser": _SEARCH_PARSER,
                "sort": {
                    "type": "string",
                    "enum": ["name", "display_name", "created_at"],
                    "description": "Field to sort by, ascending.",
                },
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organization_client_grants",
        "provider": "auth0",
        "description": "List the client grants an organization is allowed to use.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "audience": {
                    "type": "string",
                    "description": "Only grants for this API identifier.",
                },
                "client_id": _AUTH0_CLIENT_ID,
                "grant_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these client grant IDs (cgr_*).",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_organization_client_grant",
        "provider": "auth0",
        "description": "Let an organization use a client grant for M2M tokens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
            },
            "required": ["organization_id", "client_grant_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_client_grant",
        "provider": "auth0",
        "description": "Stop an organization from using a client grant.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "client_grant_id": _AUTH0_CLIENT_GRANT_ID,
            },
            "required": ["organization_id", "client_grant_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_clients",
        "provider": "auth0",
        "description": "List the applications associated with an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_client",
        "provider": "auth0",
        "description": "Fetch one application association of an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "client_id": _AUTH0_CLIENT_ID,
            },
            "required": ["organization_id", "client_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_organization_clients",
        "provider": "auth0",
        "description": "Associate applications with an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "clients": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "client_id": {
                                "type": "string",
                                "description": "Application client_id from auth0.list_clients.",
                            },
                            "use_for_member_access": {
                                "type": "boolean",
                                "description": "Use this app for member access to the organization.",
                            },
                        },
                        "required": ["client_id"],
                    },
                    "description": "Applications to associate.",
                },
            },
            "required": ["organization_id", "clients"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_organization_client",
        "provider": "auth0",
        "description": "Change whether an associated application is used for member access.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "client_id": _AUTH0_CLIENT_ID,
                "use_for_member_access": {
                    "type": "boolean",
                    "description": "Use this app for member access to the organization.",
                },
            },
            "required": ["organization_id", "client_id", "use_for_member_access"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_clients",
        "provider": "auth0",
        "description": "Remove application associations from an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "clients": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Application client_ids to remove. Get them from auth0.list_organization_clients.",
                },
            },
            "required": ["organization_id", "clients"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_connection_configs",
        "provider": "auth0",
        "description": "List an organization's connections with per-org names and access levels.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "is_enabled": {
                    "type": "boolean",
                    "description": "Only enabled (true) or disabled (false) connections.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_connection_config",
        "provider": "auth0",
        "description": "Fetch one organization connection with its per-org settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_organization_connection_config",
        "provider": "auth0",
        "description": "Add a connection to an organization with per-org name and access levels.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
                **_ORG_CONNECTION_CONFIG_PROPERTIES,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_organization_connection_config",
        "provider": "auth0",
        "description": "Change an organization connection's per-org name, flags or access levels.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
                **_ORG_CONNECTION_CONFIG_PROPERTIES,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_organization_connection_config",
        "provider": "auth0",
        "description": "Remove a connection from an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["organization_id", "connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_discovery_domains",
        "provider": "auth0",
        "description": "List the email domains that route users to an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_discovery_domain",
        "provider": "auth0",
        "description": "Fetch one discovery domain, including its TXT verification record.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "discovery_domain_id": _DISCOVERY_DOMAIN_ID,
            },
            "required": ["organization_id", "discovery_domain_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_organization_discovery_domain_by_name",
        "provider": "auth0",
        "description": "Look up an organization discovery domain by its domain name.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "domain": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Domain name, e.g. acme.com.",
                },
            },
            "required": ["organization_id", "domain"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_organization_discovery_domain",
        "provider": "auth0",
        "description": "Add an email domain for organization discovery. Verify it with the TXT record returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "domain": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Domain name to add, e.g. acme.com.",
                },
                **_DISCOVERY_DOMAIN_PROPERTIES,
            },
            "required": ["organization_id", "domain"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_organization_discovery_domain",
        "provider": "auth0",
        "description": "Change a discovery domain's status or whether it routes logins.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "discovery_domain_id": _DISCOVERY_DOMAIN_ID,
                **_DISCOVERY_DOMAIN_PROPERTIES,
            },
            "required": ["organization_id", "discovery_domain_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_organization_discovery_domain",
        "provider": "auth0",
        "description": "Remove a discovery domain from an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "discovery_domain_id": _DISCOVERY_DOMAIN_ID,
            },
            "required": ["organization_id", "discovery_domain_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_member_effective_roles",
        "provider": "auth0",
        "description": "List a member's organization roles, both direct and from groups.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "user_id": _AUTH0_USER_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id", "user_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organization_member_role_source_groups",
        "provider": "auth0",
        "description": "List the groups through which a member holds an organization role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "user_id": _AUTH0_USER_ID,
                "role_id": _AUTH0_ROLE_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id", "user_id", "role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organization_role_members",
        "provider": "auth0",
        "description": "List the organization members that hold a role.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "role_id": _AUTH0_ROLE_ID,
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
            "required": ["organization_id", "role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organization_groups",
        "provider": "auth0",
        "description": "List the groups assigned to an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_organization_group_roles",
        "provider": "auth0",
        "description": "List the roles a group holds within an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "group_id": _GROUP_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id", "group_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.assign_organization_group_roles",
        "provider": "auth0",
        "description": "Grant roles to a group within an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "group_id": _GROUP_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["organization_id", "group_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_organization_group_roles",
        "provider": "auth0",
        "description": "Remove roles from a group within an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "group_id": _GROUP_ID,
                "roles": _ROLE_ID_LIST,
            },
            "required": ["organization_id", "group_id", "roles"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_organization_role_groups",
        "provider": "auth0",
        "description": "List the groups that hold a role within an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _AUTH0_ORGANIZATION_ID,
                "role_id": _AUTH0_ROLE_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["organization_id", "role_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_connection",
        "provider": "auth0",
        "description": "Delete a connection. Its users can no longer log in and are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_connection_status",
        "provider": "auth0",
        "description": "Check whether an AD/LDAP connector is online.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_connection_clients",
        "provider": "auth0",
        "description": "List the applications a connection is enabled for.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_connection_clients",
        "provider": "auth0",
        "description": "Enable or disable a connection for specific applications.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "clients": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "client_id": {
                                "type": "string",
                                "description": "Application client_id from auth0.list_clients.",
                            },
                            "status": {
                                "type": "boolean",
                                "description": "True enables the connection for this app; false disables it.",
                            },
                        },
                        "required": ["client_id", "status"],
                    },
                    "description": "Per-application changes. Apps not listed are left alone.",
                },
            },
            "required": ["connection_id", "clients"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_connection_user_by_email",
        "provider": "auth0",
        "description": "Delete a database connection user by email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "email": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Email of the user to delete from this database connection.",
                },
            },
            "required": ["connection_id", "email"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_connection_keys",
        "provider": "auth0",
        "description": "List a connection's signing keys and certificates (public material only).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_connection_keys",
        "provider": "auth0",
        "description": "Provision signing keys for a connection that has none.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "signing_alg": _CONNECTION_SIGNING_ALG,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.rotate_connection_keys",
        "provider": "auth0",
        "description": "Rotate a connection's signing key. Relying parties must trust the new certificate.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "signing_alg": _CONNECTION_SIGNING_ALG,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_scim_configurations",
        "provider": "auth0",
        "description": "List the SCIM configurations across all connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_scim_configuration",
        "provider": "auth0",
        "description": "Fetch a connection's SCIM configuration and attribute mapping.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_scim_configuration",
        "provider": "auth0",
        "description": "Enable inbound SCIM provisioning on a connection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "user_id_attribute": {
                    "type": "string",
                    "description": "SCIM attribute used to build user IDs, e.g. externalId.",
                },
                "mapping": _SCIM_MAPPING,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_scim_configuration",
        "provider": "auth0",
        "description": "Replace a connection's SCIM user ID attribute and mapping.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "user_id_attribute": {
                    "type": "string",
                    "minLength": 1,
                    "description": "SCIM attribute used to build user IDs, e.g. externalId.",
                },
                "mapping": _SCIM_MAPPING,
            },
            "required": ["connection_id", "user_id_attribute", "mapping"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_scim_configuration",
        "provider": "auth0",
        "description": "Turn off SCIM provisioning on a connection. Its SCIM tokens stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_scim_default_mapping",
        "provider": "auth0",
        "description": "Fetch the default SCIM attribute mapping for a connection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_scim_tokens",
        "provider": "auth0",
        "description": "List a connection's SCIM tokens (metadata only).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_scim_token",
        "provider": "auth0",
        "description": "Revoke a SCIM token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "token_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "SCIM token ID. Get one from auth0.list_scim_tokens.",
                },
            },
            "required": ["connection_id", "token_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_directory_provisionings",
        "provider": "auth0",
        "description": "List the directory provisioning configurations across all connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_directory_provisioning",
        "provider": "auth0",
        "description": "Fetch a connection's directory provisioning setup and last sync status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_directory_provisioning",
        "provider": "auth0",
        "description": "Turn on directory provisioning (user sync) for a Google Workspace connection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                **_DIRECTORY_PROVISIONING_PROPERTIES,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_directory_provisioning",
        "provider": "auth0",
        "description": "Change a connection's directory sync mapping, schedule or group scope.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                **_DIRECTORY_PROVISIONING_PROPERTIES,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_directory_provisioning",
        "provider": "auth0",
        "description": "Turn off directory provisioning for a connection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_directory_provisioning_default_mapping",
        "provider": "auth0",
        "description": "Fetch the default directory attribute mapping for a connection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_synchronized_groups",
        "provider": "auth0",
        "description": "List the directory groups selected for sync on a connection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "q": {
                    "type": "string",
                    "description": "Filter groups by name or email.",
                },
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.add_synchronized_groups",
        "provider": "auth0",
        "description": "Add directory groups to a connection's sync selection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "groups": _SYNCHRONIZED_GROUPS,
            },
            "required": ["connection_id", "groups"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.replace_synchronized_groups",
        "provider": "auth0",
        "description": "Replace a connection's whole sync group selection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "groups": _SYNCHRONIZED_GROUPS,
            },
            "required": ["connection_id", "groups"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.remove_synchronized_groups",
        "provider": "auth0",
        "description": "Remove directory groups from a connection's sync selection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
                "groups": _SYNCHRONIZED_GROUPS,
            },
            "required": ["connection_id", "groups"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.start_directory_synchronization",
        "provider": "auth0",
        "description": "Start an on-demand directory sync. Creates, updates and removes users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_id": _AUTH0_CONNECTION_ID,
            },
            "required": ["connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_signing_keys",
        "provider": "auth0",
        "description": "List the tenant's token signing keys (certificates only).",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_signing_key",
        "provider": "auth0",
        "description": "Fetch one token signing key certificate.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _SIGNING_KID,
            },
            "required": ["kid"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.rotate_signing_key",
        "provider": "auth0",
        "description": "Rotate the tenant signing key. The next key becomes current for new tokens.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.revoke_signing_key",
        "provider": "auth0",
        "description": "Revoke a previous signing key. Tokens it signed stop validating. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _SIGNING_KID,
            },
            "required": ["kid"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_custom_signing_keys",
        "provider": "auth0",
        "description": "Fetch the custom public signing keys (JWKS) of the tenant.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_custom_signing_keys",
        "provider": "auth0",
        "description": "Replace the tenant's custom public signing keys. Private JWK fields are rejected.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "keys": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "kty": {
                                "type": "string",
                                "enum": ["EC", "RSA"],
                                "description": "Key type.",
                            },
                            "kid": {"type": "string", "description": "Key ID."},
                            "alg": {
                                "type": "string",
                                "description": "Algorithm, e.g. RS256 or ES256.",
                            },
                            "use": {
                                "type": "string",
                                "enum": ["sig"],
                                "description": "Key use.",
                            },
                            "n": {
                                "type": "string",
                                "description": "RSA modulus (base64url).",
                            },
                            "e": {
                                "type": "string",
                                "description": "RSA exponent (base64url).",
                            },
                            "crv": {
                                "type": "string",
                                "enum": ["P-256", "P-384", "P-521"],
                                "description": "EC curve.",
                            },
                            "x": {
                                "type": "string",
                                "description": "EC x coordinate (base64url).",
                            },
                            "y": {
                                "type": "string",
                                "description": "EC y coordinate (base64url).",
                            },
                            "x5c": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "X.509 certificate chain (base64 DER).",
                            },
                        },
                        "required": ["kty"],
                    },
                    "description": "Public JWKs. Replaces the existing set.",
                },
            },
            "required": ["keys"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_custom_signing_keys",
        "provider": "auth0",
        "description": "Delete all custom signing keys of the tenant.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_encryption_keys",
        "provider": "auth0",
        "description": "List the tenant's encryption keys (metadata and public keys only).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_encryption_key",
        "provider": "auth0",
        "description": "Fetch one encryption key's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _ENCRYPTION_KID,
            },
            "required": ["kid"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_encryption_key",
        "provider": "auth0",
        "description": "Create an encryption key, e.g. to bring your own root key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["customer-provided-root-key", "tenant-encryption-key"],
                    "description": "Kind of key to create.",
                },
            },
            "required": ["type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.import_encryption_key",
        "provider": "auth0",
        "description": "Import wrapped key material into a customer-provided root key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _ENCRYPTION_KID,
                "wrapped_key": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Base64 key material wrapped with the key from auth0.create_encryption_wrapping_key.",
                },
            },
            "required": ["kid", "wrapped_key"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_encryption_key",
        "provider": "auth0",
        "description": "Delete an encryption key. Data it protects becomes unreadable. Irreversible.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _ENCRYPTION_KID,
            },
            "required": ["kid"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.create_encryption_wrapping_key",
        "provider": "auth0",
        "description": "Create the public wrapping key used to import a root key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "kid": _ENCRYPTION_KID,
            },
            "required": ["kid"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.rekey_encryption_keys",
        "provider": "auth0",
        "description": "Rekey the tenant's encryption key hierarchy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_network_acl_keys",
        "provider": "auth0",
        "description": "List the HMAC keys used to verify signed requests in network ACLs.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_network_acl_key",
        "provider": "auth0",
        "description": "Fetch one network ACL key's metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_key_id": _NETWORK_ACL_KEY_ID,
            },
            "required": ["network_acl_key_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_network_acl_key",
        "provider": "auth0",
        "description": "Register an HMAC key for network ACL request signatures. The value is write-only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Unique label for the key.",
                },
                "alg": {
                    "type": "string",
                    "enum": ["hmac-sha256"],
                    "default": "hmac-sha256",
                    "description": "Signature algorithm.",
                },
                "value": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 1024,
                    "description": "Base64 raw key material. Write-only.",
                },
            },
            "required": ["name", "value"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_network_acl_key",
        "provider": "auth0",
        "description": "Delete a network ACL key. Rules that use it stop matching signed requests.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_key_id": _NETWORK_ACL_KEY_ID,
            },
            "required": ["network_acl_key_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_network_acls",
        "provider": "auth0",
        "description": "List the tenant's network access control rules.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_network_acl",
        "provider": "auth0",
        "description": "Fetch one network access control rule.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_id": _NETWORK_ACL_ID,
            },
            "required": ["network_acl_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_network_acl",
        "provider": "auth0",
        "description": "Create a network access rule that can block, allow, log or redirect traffic.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_NETWORK_ACL_PROPERTIES,
            },
            "required": ["description", "active", "rule"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.replace_network_acl",
        "provider": "auth0",
        "description": "Replace a network access rule completely.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_id": _NETWORK_ACL_ID,
                **_NETWORK_ACL_PROPERTIES,
            },
            "required": ["network_acl_id", "description", "active", "rule"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_network_acl",
        "provider": "auth0",
        "description": "Change some fields of a network access rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_id": _NETWORK_ACL_ID,
                **_NETWORK_ACL_PROPERTIES,
            },
            "required": ["network_acl_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_network_acl",
        "provider": "auth0",
        "description": "Delete a network access rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_acl_id": _NETWORK_ACL_ID,
            },
            "required": ["network_acl_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_log_streams",
        "provider": "auth0",
        "description": "List log streams. Sink credentials are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_log_stream",
        "provider": "auth0",
        "description": "Fetch one log stream. Sink credentials are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_stream_id": _LOG_STREAM_ID,
            },
            "required": ["log_stream_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_log_stream",
        "provider": "auth0",
        "description": "Start streaming tenant logs (with PII) to an external sink.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "http",
                        "eventbridge",
                        "eventgrid",
                        "datadog",
                        "splunk",
                        "sumo",
                        "segment",
                        "mixpanel",
                    ],
                    "description": "Kind of sink.",
                },
                **_LOG_STREAM_PROPERTIES,
                "startFrom": {
                    "type": "string",
                    "description": "ISO 8601 time to start streaming from.",
                },
            },
            "required": ["type", "sink"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_log_stream",
        "provider": "auth0",
        "description": "Change a log stream's sink, filters or status (pause or resume).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_stream_id": _LOG_STREAM_ID,
                "status": {
                    "type": "string",
                    "enum": ["active", "paused", "suspended"],
                    "description": "Set paused to stop delivery, active to resume.",
                },
                **_LOG_STREAM_PROPERTIES,
            },
            "required": ["log_stream_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_log_stream",
        "provider": "auth0",
        "description": "Delete a log stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_stream_id": _LOG_STREAM_ID,
            },
            "required": ["log_stream_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_custom_domains",
        "provider": "auth0",
        "description": "List the tenant's custom login domains.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Lucene filter, e.g. domain:login.acme.com.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["domain:1"],
                    "description": "Sort ascending by domain.",
                },
                "from": _FROM,
                "take": _TAKE,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_custom_domain",
        "provider": "auth0",
        "description": "Fetch one custom domain with its verification records.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_domain_id": _CUSTOM_DOMAIN_ID,
            },
            "required": ["custom_domain_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_default_custom_domain",
        "provider": "auth0",
        "description": "Fetch the tenant's default custom domain.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_custom_domain",
        "provider": "auth0",
        "description": "Add a custom login domain. Verify it with the DNS records returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Domain name, e.g. login.acme.com.",
                },
                "type": {
                    "type": "string",
                    "enum": ["auth0_managed_certs", "self_managed_certs"],
                    "description": "Whether Auth0 or you manage the TLS certificate.",
                },
                "verification_method": {
                    "type": "string",
                    "enum": ["txt"],
                    "description": "Domain verification method.",
                },
                **_CUSTOM_DOMAIN_PROPERTIES,
            },
            "required": ["domain", "type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_custom_domain",
        "provider": "auth0",
        "description": "Change a custom domain's TLS policy, client IP header or metadata.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_domain_id": _CUSTOM_DOMAIN_ID,
                **_CUSTOM_DOMAIN_PROPERTIES,
            },
            "required": ["custom_domain_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.set_default_custom_domain",
        "provider": "auth0",
        "description": "Make a verified custom domain the tenant default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Verified domain from auth0.list_custom_domains, or the canonical tenant domain.",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_custom_domain",
        "provider": "auth0",
        "description": "Delete a custom domain. Logins on it stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_domain_id": _CUSTOM_DOMAIN_ID,
            },
            "required": ["custom_domain_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.test_custom_domain",
        "provider": "auth0",
        "description": "Run a reachability test against a custom domain.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_domain_id": _CUSTOM_DOMAIN_ID,
            },
            "required": ["custom_domain_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.verify_custom_domain",
        "provider": "auth0",
        "description": "Check a custom domain's DNS records and mark it verified if they match.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_domain_id": _CUSTOM_DOMAIN_ID,
            },
            "required": ["custom_domain_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_email_provider",
        "provider": "auth0",
        "description": "Fetch the tenant's email provider. Credentials are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.configure_email_provider",
        "provider": "auth0",
        "description": "Set up the email provider Auth0 sends mail through.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _EMAIL_PROVIDER_NAME,
                **_EMAIL_PROVIDER_PROPERTIES,
            },
            "required": ["name", "credentials"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_email_provider",
        "provider": "auth0",
        "description": "Change the email provider, its credentials or from address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _EMAIL_PROVIDER_NAME,
                **_EMAIL_PROVIDER_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_email_provider",
        "provider": "auth0",
        "description": "Remove the email provider. Auth0 falls back to its test provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_email_template",
        "provider": "auth0",
        "description": "Fetch one email template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_name": _EMAIL_TEMPLATE_NAME,
            },
            "required": ["template_name"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_email_template",
        "provider": "auth0",
        "description": "Create an email template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_name": _EMAIL_TEMPLATE_NAME,
                **_EMAIL_TEMPLATE_PROPERTIES,
            },
            "required": [
                "template_name",
                "body",
                "from",
                "subject",
                "syntax",
                "enabled",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_email_template",
        "provider": "auth0",
        "description": "Change some fields of an email template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_name": _EMAIL_TEMPLATE_NAME,
                **_EMAIL_TEMPLATE_PROPERTIES,
            },
            "required": ["template_name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.replace_email_template",
        "provider": "auth0",
        "description": "Replace an email template completely.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_name": _EMAIL_TEMPLATE_NAME,
                **_EMAIL_TEMPLATE_PROPERTIES,
            },
            "required": [
                "template_name",
                "body",
                "from",
                "subject",
                "syntax",
                "enabled",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_tenant_settings",
        "provider": "auth0",
        "description": "Fetch tenant settings: session lifetimes, login pages, flags and more.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_tenant_settings",
        "provider": "auth0",
        "description": "Change tenant settings. Session and flag changes affect every user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_TENANT_SETTINGS_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_prompt_settings",
        "provider": "auth0",
        "description": "Fetch Universal Login prompt settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_prompt_settings",
        "provider": "auth0",
        "description": "Change the login experience and identifier-first or passkey-first flow.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "universal_login_experience": {
                    "type": "string",
                    "enum": ["new", "classic"],
                    "description": "Which Universal Login experience to use.",
                },
                "identifier_first": {
                    "type": "boolean",
                    "description": "Ask for the identifier before the password.",
                },
                "webauthn_platform_first_factor": {
                    "type": "boolean",
                    "description": "Offer device biometrics as the first factor.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_prompt_custom_text",
        "provider": "auth0",
        "description": "Fetch the custom text of a prompt in one language.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "language": _PROMPT_LANGUAGE,
            },
            "required": ["prompt", "language"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_prompt_custom_text",
        "provider": "auth0",
        "description": "Replace the custom text of a prompt in one language.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "language": _PROMPT_LANGUAGE,
                "custom_text": {
                    "type": "object",
                    "description": "Text keyed by screen then key, e.g. {login: {title: Welcome}}.",
                },
            },
            "required": ["prompt", "language", "custom_text"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_prompt_partials",
        "provider": "auth0",
        "description": "Fetch the template partials of a prompt.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
            },
            "required": ["prompt"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_prompt_partials",
        "provider": "auth0",
        "description": "Replace the template partials (custom HTML slots) of a prompt.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "partials": {
                    "type": "object",
                    "description": "HTML keyed by screen then slot, e.g. {login: {form-content-start: ...}}.",
                },
            },
            "required": ["prompt", "partials"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_prompt_renderings",
        "provider": "auth0",
        "description": "List screen rendering settings (standard or custom UI).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "screen": _SCREEN_NAME,
                "rendering_mode": {
                    "type": "string",
                    "enum": ["advanced", "standard"],
                    "description": "Only screens in this mode.",
                },
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "fields": _FIELDS,
                "include_fields": _INCLUDE_FIELDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_prompt_renderings",
        "provider": "auth0",
        "description": "Change rendering settings of several screens at once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "configs": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "prompt": {
                                "type": "string",
                                "description": "Prompt name, e.g. login-id.",
                            },
                            "screen": {
                                "type": "string",
                                "description": "Screen name, e.g. login-id.",
                            },
                            "rendering_mode": {
                                "type": "string",
                                "enum": ["advanced", "standard"],
                                "description": "advanced renders your own UI bundle (ACUL); standard uses Auth0's.",
                            },
                            "head_tags": {
                                "type": "array",
                                "items": {"type": "object"},
                                "description": "Head tags that load the UI bundle.",
                            },
                            "context_configuration": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Extra context for the screen.",
                            },
                        },
                        "required": ["prompt", "screen"],
                    },
                    "description": "Screen configurations to apply.",
                },
            },
            "required": ["configs"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_prompt_screen_rendering",
        "provider": "auth0",
        "description": "Fetch the rendering settings of one login screen.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "screen": _SCREEN_NAME,
            },
            "required": ["prompt", "screen"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_prompt_screen_rendering",
        "provider": "auth0",
        "description": "Change how one login screen renders, e.g. switch it to a custom UI bundle.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "prompt": _PROMPT_NAME,
                "screen": _SCREEN_NAME,
                **_RENDERING_PROPERTIES,
            },
            "required": ["prompt", "screen"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_risk_assessment_settings",
        "provider": "auth0",
        "description": "Fetch whether login risk assessment is on.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_risk_assessment_settings",
        "provider": "auth0",
        "description": "Turn login risk assessment on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enabled": {
                    "type": "boolean",
                    "description": "Whether risk assessment runs on logins.",
                },
            },
            "required": ["enabled"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_new_device_assessment",
        "provider": "auth0",
        "description": "Fetch how long the new-device assessor remembers devices.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_new_device_assessment",
        "provider": "auth0",
        "description": "Set how long the new-device assessor remembers devices.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "remember_for": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 365,
                    "description": "Days to remember a device.",
                },
            },
            "required": ["remember_for"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_captcha_settings",
        "provider": "auth0",
        "description": "Fetch CAPTCHA provider settings. Provider secrets are dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_captcha_settings",
        "provider": "auth0",
        "description": "Pick the CAPTCHA provider and set its keys.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active_provider_id": {
                    "type": "string",
                    "enum": [
                        "arkose",
                        "auth_challenge",
                        "friendly_captcha",
                        "hcaptcha",
                        "recaptcha_v2",
                        "recaptcha_enterprise",
                        "simple_captcha",
                    ],
                    "description": "CAPTCHA provider to use.",
                },
                "arkose": _CAPTCHA_PROVIDER,
                "auth_challenge": {
                    "type": "object",
                    "description": "Auth Challenge settings: fail_open.",
                },
                "friendly_captcha": _CAPTCHA_PROVIDER,
                "hcaptcha": _CAPTCHA_PROVIDER,
                "recaptcha_v2": _CAPTCHA_PROVIDER,
                "recaptcha_enterprise": {
                    "type": "object",
                    "description": "reCAPTCHA Enterprise: site_key, project_id, api_key (write-only).",
                },
                "simple_captcha": {
                    "type": "object",
                    "description": "Simple CAPTCHA settings (no keys).",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_provider_protection",
        "provider": "auth0",
        "description": "Fetch the SMS and voice backoff strategy.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_phone_provider_protection",
        "provider": "auth0",
        "description": "Set the SMS and voice backoff strategy against toll fraud.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["exponential", "default"],
                    "description": "Backoff strategy for repeated phone messages.",
                },
            },
            "required": ["type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_guardian_enrollment",
        "provider": "auth0",
        "description": "Fetch one MFA enrollment.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enrollment_id": _ENROLLMENT_ID,
            },
            "required": ["enrollment_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_guardian_enrollment",
        "provider": "auth0",
        "description": "Delete an MFA enrollment. The user must enroll that factor again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enrollment_id": _ENROLLMENT_ID,
            },
            "required": ["enrollment_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.create_guardian_enrollment_ticket",
        "provider": "auth0",
        "description": "Send a user an MFA enrollment email. The ticket link is not returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _AUTH0_USER_ID,
                "send_mail": {
                    "type": "boolean",
                    "description": "Email the enrollment link. Without it the ticket cannot be used here.",
                },
                "email": {
                    "type": "string",
                    "description": "Send to this address instead of the email on the user profile.",
                },
                "email_locale": {
                    "type": "string",
                    "description": "Language of the email, e.g. en or fr.",
                },
                "factor": {
                    "type": "string",
                    "enum": [
                        "push-notification",
                        "phone",
                        "email",
                        "otp",
                        "webauthn-roaming",
                        "webauthn-platform",
                    ],
                    "description": "Factor the user must enroll.",
                },
                "allow_multiple_enrollments": {
                    "type": "boolean",
                    "description": "Let an already enrolled user add another factor.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_guardian_factors",
        "provider": "auth0",
        "description": "List MFA factors and whether each is enabled.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_guardian_factor",
        "provider": "auth0",
        "description": "Turn an MFA factor on or off for the tenant.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "factor": {
                    "type": "string",
                    "enum": [
                        "push-notification",
                        "sms",
                        "email",
                        "duo",
                        "otp",
                        "webauthn-roaming",
                        "webauthn-platform",
                        "recovery-code",
                        "passkey",
                    ],
                    "description": "Factor to change. Get names from auth0.list_guardian_factors.",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Whether users can use this factor.",
                },
            },
            "required": ["factor", "enabled"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_mfa_policies",
        "provider": "auth0",
        "description": "Fetch when MFA is required (all applications or risk-based).",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_mfa_policies",
        "provider": "auth0",
        "description": "Set when MFA is required. An empty list turns enforced MFA off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policies": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["all-applications", "confidence-score"],
                    },
                    "description": "all-applications always requires MFA; confidence-score only on risky logins.",
                },
            },
            "required": ["policies"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_guardian_settings",
        "provider": "auth0",
        "description": "Fetch MFA session and remember-me settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_guardian_settings",
        "provider": "auth0",
        "description": "Set MFA session timeouts and the remember-me checkbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_remember_me_checkbox": {
                    "type": "boolean",
                    "description": "Show Remember me on the MFA prompt.",
                },
                "remember_me_default_value": {
                    "type": "boolean",
                    "description": "Whether Remember me starts checked.",
                },
                "mfa_session_inactivity_timeout": {
                    "type": "integer",
                    "minimum": 3600,
                    "maximum": 2592000,
                    "description": "Seconds of inactivity before MFA is asked again.",
                },
                "mfa_session_overall_timeout": {
                    "type": "integer",
                    "minimum": 3600,
                    "maximum": 7776000,
                    "description": "Seconds before MFA is asked again regardless of activity.",
                },
            },
            "required": [
                "display_remember_me_checkbox",
                "remember_me_default_value",
                "mfa_session_inactivity_timeout",
                "mfa_session_overall_timeout",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_duo_settings",
        "provider": "auth0",
        "description": "Fetch the Duo factor configuration. The secret key is dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_duo_settings",
        "provider": "auth0",
        "description": "Replace the Duo factor configuration.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_DUO_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_duo_settings",
        "provider": "auth0",
        "description": "Change some Duo factor settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_DUO_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_email_factor_settings",
        "provider": "auth0",
        "description": "Fetch the email MFA code length and lifetime.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_email_factor_settings",
        "provider": "auth0",
        "description": "Set the email MFA code length and lifetime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "otp_length": _OTP_LENGTH,
                "otp_expiration_time": _OTP_EXPIRATION,
            },
            "required": ["otp_length", "otp_expiration_time"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_factor_settings",
        "provider": "auth0",
        "description": "Fetch the phone MFA code length and lifetime.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_phone_factor_settings",
        "provider": "auth0",
        "description": "Set the phone MFA code length and lifetime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "otp_length": _OTP_LENGTH,
                "otp_expiration_time": _OTP_EXPIRATION,
            },
            "required": ["otp_length", "otp_expiration_time"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_message_types",
        "provider": "auth0",
        "description": "Fetch whether phone MFA uses SMS, voice or both.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_phone_message_types",
        "provider": "auth0",
        "description": "Choose whether phone MFA uses SMS, voice or both.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_types": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": ["sms", "voice"]},
                    "description": "Delivery channels to allow.",
                },
            },
            "required": ["message_types"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_selected_provider",
        "provider": "auth0",
        "description": "Fetch which provider sends phone MFA messages.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_phone_selected_provider",
        "provider": "auth0",
        "description": "Choose which provider sends phone MFA messages.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "enum": ["auth0", "twilio", "phone-message-hook"],
                    "description": "auth0 built-in, your Twilio account, or a custom Action.",
                },
            },
            "required": ["provider"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_templates",
        "provider": "auth0",
        "description": "Fetch the phone MFA enrollment and verification message templates.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_phone_templates",
        "provider": "auth0",
        "description": "Set the phone MFA enrollment and verification message templates.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enrollment_message": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Text sent when a user enrolls. Use {{code}} for the code.",
                },
                "verification_message": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Text sent at login. Use {{code}} for the code.",
                },
            },
            "required": ["enrollment_message", "verification_message"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_phone_twilio_provider",
        "provider": "auth0",
        "description": "Fetch the Twilio settings for phone MFA. The auth token is dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_phone_twilio_provider",
        "provider": "auth0",
        "description": "Set the Twilio account phone MFA sends through.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_TWILIO_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_push_selected_provider",
        "provider": "auth0",
        "description": "Fetch which provider delivers Guardian push notifications.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_push_selected_provider",
        "provider": "auth0",
        "description": "Choose which provider delivers Guardian push notifications.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "enum": ["guardian", "sns", "direct"],
                    "description": "guardian app, AWS SNS, or direct APNs/FCM.",
                },
            },
            "required": ["provider"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_push_apns_provider",
        "provider": "auth0",
        "description": "Fetch the APNs settings for push MFA. The certificate is dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_push_apns_provider",
        "provider": "auth0",
        "description": "Replace the APNs settings for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_APNS_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_push_apns_provider",
        "provider": "auth0",
        "description": "Change some APNs settings for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_APNS_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_push_sns_provider",
        "provider": "auth0",
        "description": "Fetch the AWS SNS settings for push MFA. The secret key is dropped.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_push_sns_provider",
        "provider": "auth0",
        "description": "Replace the AWS SNS settings for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SNS_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_push_sns_provider",
        "provider": "auth0",
        "description": "Change some AWS SNS settings for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SNS_PROPERTIES,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.set_push_fcm_provider",
        "provider": "auth0",
        "description": "Set the Firebase (legacy API) key for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "server_key": {
                    "type": ["string", "null"],
                    "maxLength": 152,
                    "description": "Firebase legacy server key. Write-only; null clears it.",
                },
            },
            "required": ["server_key"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_push_fcm_provider",
        "provider": "auth0",
        "description": "Change the Firebase (legacy API) key for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "server_key": {
                    "type": ["string", "null"],
                    "maxLength": 152,
                    "description": "Firebase legacy server key. Write-only; null clears it.",
                },
            },
            "required": ["server_key"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.set_push_fcmv1_provider",
        "provider": "auth0",
        "description": "Set the Firebase HTTP v1 credentials for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "server_credentials": {
                    "type": ["string", "null"],
                    "maxLength": 10000,
                    "description": "Firebase service account JSON. Write-only; null clears it.",
                },
            },
            "required": ["server_credentials"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_push_fcmv1_provider",
        "provider": "auth0",
        "description": "Change the Firebase HTTP v1 credentials for push MFA.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "server_credentials": {
                    "type": ["string", "null"],
                    "maxLength": 10000,
                    "description": "Firebase service account JSON. Write-only; null clears it.",
                },
            },
            "required": ["server_credentials"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_action_modules",
        "provider": "auth0",
        "description": "List shared code modules that actions can import.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_action_module",
        "provider": "auth0",
        "description": "Fetch one actions module with its draft code.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
            },
            "required": ["module_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_action_module",
        "provider": "auth0",
        "description": "Create a shared code module for actions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Module name actions import it by.",
                },
                "code": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 65536,
                    "description": "JavaScript source the module exports to actions.",
                },
                "dependencies": _ACTION_PROPERTIES["dependencies"],
                "secrets": _ACTION_PROPERTIES["secrets"],
                "api_version": {
                    "type": "string",
                    "maxLength": 20,
                    "description": "Module API version, e.g. v1.",
                },
                "publish": {
                    "type": "boolean",
                    "description": "Publish the first version right away.",
                },
            },
            "required": ["name", "code"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_action_module",
        "provider": "auth0",
        "description": "Change the draft code, dependencies or secrets of a module.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
                "code": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 65536,
                    "description": "JavaScript source the module exports to actions.",
                },
                "dependencies": _ACTION_PROPERTIES["dependencies"],
                "secrets": _ACTION_PROPERTIES["secrets"],
            },
            "required": ["module_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_action_module",
        "provider": "auth0",
        "description": "Delete an actions module. Fails while actions still use it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
            },
            "required": ["module_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_action_module_actions",
        "provider": "auth0",
        "description": "List the actions that import a module.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
            "required": ["module_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_action_module_versions",
        "provider": "auth0",
        "description": "List the published versions of a module.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
            },
            "required": ["module_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_action_module_version",
        "provider": "auth0",
        "description": "Fetch one published version of a module.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
                "module_version_id": _ACTION_MODULE_VERSION_ID,
            },
            "required": ["module_id", "module_version_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.publish_action_module",
        "provider": "auth0",
        "description": "Publish the module draft as a new version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
            },
            "required": ["module_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.rollback_action_module",
        "provider": "auth0",
        "description": "Roll a module back to an earlier published version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "module_id": _ACTION_MODULE_ID,
                "module_version_id": _ACTION_MODULE_VERSION_ID,
            },
            "required": ["module_id", "module_version_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_event_streams",
        "provider": "auth0",
        "description": "List event streams that forward tenant events.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_event_stream",
        "provider": "auth0",
        "description": "Fetch one event stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
            },
            "required": ["event_stream_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_event_stream",
        "provider": "auth0",
        "description": "Create an event stream to a webhook, EventBridge or an action.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_EVENT_STREAM_PROPERTIES,
            },
            "required": ["destination"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_event_stream",
        "provider": "auth0",
        "description": "Change an event stream's name, subscriptions, destination or status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                **_EVENT_STREAM_PROPERTIES,
            },
            "required": ["event_stream_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_event_stream",
        "provider": "auth0",
        "description": "Delete an event stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
            },
            "required": ["event_stream_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_event_deliveries",
        "provider": "auth0",
        "description": "List delivery attempts of an event stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                "statuses": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Delivery statuses to include, e.g. failed.",
                },
                "event_types": _EVENT_TYPES,
                "date_from": _DATE_FROM,
                "date_to": _DATE_TO,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["event_stream_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_event_delivery",
        "provider": "auth0",
        "description": "Fetch the delivery history of one event.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                "event_id": _EVENT_ID,
            },
            "required": ["event_stream_id", "event_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.redeliver_events",
        "provider": "auth0",
        "description": "Retry failed deliveries in a time window.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                "date_from": _DATE_FROM,
                "date_to": _DATE_TO,
                "event_types": _EVENT_TYPES,
            },
            "required": ["event_stream_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.redeliver_event",
        "provider": "auth0",
        "description": "Retry delivery of one failed event.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                "event_id": _EVENT_ID,
            },
            "required": ["event_stream_id", "event_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.test_event_stream",
        "provider": "auth0",
        "description": "Send a test event to an event stream's destination.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_stream_id": _EVENT_STREAM_ID,
                "event_type": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Event type to simulate, e.g. user.created.",
                },
                "data": {
                    "type": "object",
                    "description": "Event payload to send. Omit for a sample payload.",
                },
            },
            "required": ["event_stream_id", "event_type"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_branding_settings",
        "provider": "auth0",
        "description": "Fetch the tenant's logo, favicon, colors and font.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_branding_settings",
        "provider": "auth0",
        "description": "Change the tenant's logo, favicon, colors or font.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "colors": {
                    "type": ["object", "null"],
                    "properties": {
                        "primary": {
                            "type": ["string", "null"],
                            "description": "Accent color, e.g. #0059d6.",
                        },
                        "page_background": {
                            "type": ["string", "object", "null"],
                            "description": "Background hex color or a gradient object.",
                        },
                    },
                    "description": "Brand colors.",
                },
                "logo_url": {
                    "type": ["string", "null"],
                    "pattern": "^https://",
                    "description": "Logo URL. Must use HTTPS. null clears it.",
                },
                "favicon_url": {
                    "type": ["string", "null"],
                    "pattern": "^https://",
                    "description": "Favicon URL. Must use HTTPS. null clears it.",
                },
                "font": {
                    "type": ["object", "null"],
                    "properties": {
                        "url": {
                            "type": ["string", "null"],
                            "description": "HTTPS URL of a font file, not a stylesheet.",
                        }
                    },
                    "description": "Custom font.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_universal_login_template",
        "provider": "auth0",
        "description": "Fetch the custom Universal Login page template.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_universal_login_template",
        "provider": "auth0",
        "description": "Replace the custom Universal Login page template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 102400,
                    "description": "Liquid HTML page. Must contain {%- auth0:head -%} and {%- auth0:widget -%}.",
                },
            },
            "required": ["template"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_universal_login_template",
        "provider": "auth0",
        "description": "Delete the custom Universal Login page template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_default_branding_theme",
        "provider": "auth0",
        "description": "Fetch the default Universal Login theme.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_branding_theme",
        "provider": "auth0",
        "description": "Fetch a Universal Login theme.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "theme_id": _BRANDING_THEME_ID,
            },
            "required": ["theme_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_branding_theme",
        "provider": "auth0",
        "description": "Create the Universal Login theme. A tenant has at most one.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_BRANDING_THEME_PROPERTIES,
            },
            "required": ["borders", "colors", "fonts", "page_background", "widget"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_branding_theme",
        "provider": "auth0",
        "description": "Replace the settings of a Universal Login theme.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "theme_id": _BRANDING_THEME_ID,
                **_BRANDING_THEME_PROPERTIES,
            },
            "required": [
                "theme_id",
                "borders",
                "colors",
                "fonts",
                "page_background",
                "widget",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_branding_theme",
        "provider": "auth0",
        "description": "Delete a Universal Login theme. Login falls back to defaults.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "theme_id": _BRANDING_THEME_ID,
            },
            "required": ["theme_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_branding_phone_providers",
        "provider": "auth0",
        "description": "List the SMS and voice providers for notifications.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "disabled": _DISABLED_FILTER,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_branding_phone_provider",
        "provider": "auth0",
        "description": "Fetch one phone notification provider.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_id": _PHONE_PROVIDER_ID,
            },
            "required": ["provider_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_branding_phone_provider",
        "provider": "auth0",
        "description": "Configure the phone provider for SMS and voice notifications.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_PHONE_PROVIDER_PROPERTIES,
            },
            "required": ["name", "credentials"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_branding_phone_provider",
        "provider": "auth0",
        "description": "Change a phone provider's settings or credentials.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_id": _PHONE_PROVIDER_ID,
                **_PHONE_PROVIDER_PROPERTIES,
            },
            "required": ["provider_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_branding_phone_provider",
        "provider": "auth0",
        "description": "Delete a phone notification provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_id": _PHONE_PROVIDER_ID,
            },
            "required": ["provider_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.test_branding_phone_provider",
        "provider": "auth0",
        "description": "Send a test message through a phone provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_id": _PHONE_PROVIDER_ID,
                **_PHONE_TEST_PROPERTIES,
            },
            "required": ["provider_id", "to"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_branding_phone_templates",
        "provider": "auth0",
        "description": "List phone notification templates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "disabled": _DISABLED_FILTER,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_branding_phone_template",
        "provider": "auth0",
        "description": "Fetch one phone notification template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _PHONE_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_branding_phone_template",
        "provider": "auth0",
        "description": "Create a phone notification template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "otp_verify",
                        "otp_enroll",
                        "change_password",
                        "blocked_account",
                        "password_breach",
                    ],
                    "description": "Which notification the template is for.",
                },
                "disabled": {"type": "boolean", "description": "Create it turned off."},
                "content": _PHONE_TEMPLATE_CONTENT,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_branding_phone_template",
        "provider": "auth0",
        "description": "Change a phone template's content or turn it on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _PHONE_TEMPLATE_ID,
                "content": _PHONE_TEMPLATE_CONTENT,
                "disabled": {
                    "type": "boolean",
                    "description": "Turn the template off.",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.reset_branding_phone_template",
        "provider": "auth0",
        "description": "Reset a phone template to Auth0's default content.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _PHONE_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_branding_phone_template",
        "provider": "auth0",
        "description": "Delete a phone notification template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _PHONE_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.test_branding_phone_template",
        "provider": "auth0",
        "description": "Send a test message using a phone template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _PHONE_TEMPLATE_ID,
                **_PHONE_TEST_PROPERTIES,
            },
            "required": ["template_id", "to"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_flows",
        "provider": "auth0",
        "description": "List Forms flows (automations run from forms).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "hydrate": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["form_count"]},
                    "description": "Extra data to include: form_count.",
                },
                "synchronous": {
                    "type": "boolean",
                    "description": "true lists only synchronous flows, false only async ones.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_flow",
        "provider": "auth0",
        "description": "Fetch one flow with its steps.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
                "hydrate": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["form_count", "forms"]},
                    "description": "Extra data to include: form_count, forms.",
                },
            },
            "required": ["flow_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_flow",
        "provider": "auth0",
        "description": "Create a flow.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 150,
                    "description": "Flow name.",
                },
                "actions": _FLOW_ACTIONS,
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_flow",
        "provider": "auth0",
        "description": "Rename a flow or replace its steps.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 150,
                    "description": "Flow name.",
                },
                "actions": _FLOW_ACTIONS,
            },
            "required": ["flow_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_flow",
        "provider": "auth0",
        "description": "Delete a flow. Forms that call it stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
            },
            "required": ["flow_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_flow_executions",
        "provider": "auth0",
        "description": "List runs of a flow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "from": _FROM,
                "take": _TAKE,
            },
            "required": ["flow_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_flow_execution",
        "provider": "auth0",
        "description": "Fetch one run of a flow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
                "execution_id": _FLOW_EXECUTION_ID,
                "hydrate": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["debug"]},
                    "description": "Extra data to include: debug (step inputs and outputs).",
                },
            },
            "required": ["flow_id", "execution_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.delete_flow_execution",
        "provider": "auth0",
        "description": "Delete the record of a flow run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "flow_id": _FLOW_ID,
                "execution_id": _FLOW_EXECUTION_ID,
            },
            "required": ["flow_id", "execution_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_flow_vault_connections",
        "provider": "auth0",
        "description": "List Flows Vault connections to third-party apps.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_flow_vault_connection",
        "provider": "auth0",
        "description": "Fetch one Flows Vault connection.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_connection_id": _FLOW_VAULT_CONNECTION_ID,
            },
            "required": ["vault_connection_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_flow_vault_connection",
        "provider": "auth0",
        "description": "Store credentials for a third-party app used by flows.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 150,
                    "description": "Connection name.",
                },
                "app_id": {
                    "type": "string",
                    "enum": [
                        "ACTIVECAMPAIGN",
                        "AIRTABLE",
                        "AUTH0",
                        "BIGQUERY",
                        "CLEARBIT",
                        "DOCUSIGN",
                        "GOOGLE_SHEETS",
                        "HTTP",
                        "HUBSPOT",
                        "JWT",
                        "MAILCHIMP",
                        "MAILJET",
                        "PIPEDRIVE",
                        "SALESFORCE",
                        "SENDGRID",
                        "SLACK",
                        "STRIPE",
                        "TELEGRAM",
                        "TWILIO",
                        "WHATSAPP",
                        "ZAPIER",
                    ],
                    "description": "Third-party app.",
                },
                "setup": _FLOW_VAULT_SETUP,
            },
            "required": ["name", "app_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_flow_vault_connection",
        "provider": "auth0",
        "description": "Rename a Flows Vault connection or replace its credentials.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_connection_id": _FLOW_VAULT_CONNECTION_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 150,
                    "description": "Connection name.",
                },
                "setup": _FLOW_VAULT_SETUP,
            },
            "required": ["vault_connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_flow_vault_connection",
        "provider": "auth0",
        "description": "Delete a Flows Vault connection. Flows using it fail.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_connection_id": _FLOW_VAULT_CONNECTION_ID,
            },
            "required": ["vault_connection_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_forms",
        "provider": "auth0",
        "description": "List Forms used to extend login with custom steps.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
                "hydrate": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["flow_count", "links"]},
                    "description": "Extra data to include: flow_count, links.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_form",
        "provider": "auth0",
        "description": "Fetch one form with its nodes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "form_id": _FORM_ID,
                "hydrate": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["flow_count", "links"]},
                    "description": "Extra data to include: flow_count, links.",
                },
            },
            "required": ["form_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_form",
        "provider": "auth0",
        "description": "Create a form.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_FORM_PROPERTIES,
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_form",
        "provider": "auth0",
        "description": "Change a form's nodes, text, style or settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "form_id": _FORM_ID,
                **_FORM_PROPERTIES,
            },
            "required": ["form_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_form",
        "provider": "auth0",
        "description": "Delete a form. Prompts that render it stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "form_id": _FORM_ID,
            },
            "required": ["form_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_client_profiles",
        "provider": "auth0",
        "description": "List client profiles that set defaults for CIMD clients.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_client_profile",
        "provider": "auth0",
        "description": "Fetch one client profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_profile_id": _CLIENT_PROFILE_ID,
            },
            "required": ["client_profile_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_client_profile",
        "provider": "auth0",
        "description": "Create a client profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_CLIENT_PROFILE_PROPERTIES,
            },
            "required": ["name", "client_configuration", "apply_policy"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_client_profile",
        "provider": "auth0",
        "description": "Change a client profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_profile_id": _CLIENT_PROFILE_ID,
                **_CLIENT_PROFILE_PROPERTIES,
            },
            "required": ["client_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_client_profile",
        "provider": "auth0",
        "description": "Delete a client profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_profile_id": _CLIENT_PROFILE_ID,
            },
            "required": ["client_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.preview_cimd_client",
        "provider": "auth0",
        "description": "Validate a Client ID Metadata Document without registering it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_client_id": _CIMD_URL,
            },
            "required": ["external_client_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.register_cimd_client",
        "provider": "auth0",
        "description": "Create or update an application from a Client ID Metadata Document.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_client_id": _CIMD_URL,
            },
            "required": ["external_client_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_connection_profiles",
        "provider": "auth0",
        "description": "List connection profiles used for self-service connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Page size, up to 10.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_connection_profile",
        "provider": "auth0",
        "description": "Fetch one connection profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_profile_id": _CONNECTION_PROFILE_ID,
            },
            "required": ["connection_profile_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_connection_profile",
        "provider": "auth0",
        "description": "Create a connection profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_CONNECTION_PROFILE_PROPERTIES,
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_connection_profile",
        "provider": "auth0",
        "description": "Change a connection profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_profile_id": _CONNECTION_PROFILE_ID,
                **_CONNECTION_PROFILE_PROPERTIES,
            },
            "required": ["connection_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_connection_profile",
        "provider": "auth0",
        "description": "Delete a connection profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connection_profile_id": _CONNECTION_PROFILE_ID,
            },
            "required": ["connection_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_connection_profile_templates",
        "provider": "auth0",
        "description": "List Auth0's starter templates for connection profiles.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_connection_profile_template",
        "provider": "auth0",
        "description": "Fetch one connection profile template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _CONNECTION_PROFILE_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_user_attribute_profiles",
        "provider": "auth0",
        "description": "List user attribute profiles that map IdP attributes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_user_attribute_profile",
        "provider": "auth0",
        "description": "Fetch one user attribute profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_attribute_profile_id": _USER_ATTRIBUTE_PROFILE_ID,
            },
            "required": ["user_attribute_profile_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_user_attribute_profile",
        "provider": "auth0",
        "description": "Create a user attribute profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_USER_ATTRIBUTE_PROFILE_PROPERTIES,
            },
            "required": ["name", "user_attributes"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_user_attribute_profile",
        "provider": "auth0",
        "description": "Change a user attribute profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_attribute_profile_id": _USER_ATTRIBUTE_PROFILE_ID,
                **_USER_ATTRIBUTE_PROFILE_PROPERTIES,
            },
            "required": ["user_attribute_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_user_attribute_profile",
        "provider": "auth0",
        "description": "Delete a user attribute profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_attribute_profile_id": _USER_ATTRIBUTE_PROFILE_ID,
            },
            "required": ["user_attribute_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_user_attribute_profile_templates",
        "provider": "auth0",
        "description": "List Auth0's starter templates for user attribute profiles.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_user_attribute_profile_template",
        "provider": "auth0",
        "description": "Fetch one user attribute profile template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _USER_ATTRIBUTE_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_token_exchange_profiles",
        "provider": "auth0",
        "description": "List Custom Token Exchange profiles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_token_exchange_profile",
        "provider": "auth0",
        "description": "Fetch one Custom Token Exchange profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token_exchange_profile_id": _TOKEN_EXCHANGE_PROFILE_ID,
            },
            "required": ["token_exchange_profile_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_token_exchange_profile",
        "provider": "auth0",
        "description": "Create a Custom Token Exchange profile backed by an action.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 3,
                    "maxLength": 50,
                    "description": "Profile name.",
                },
                "subject_token_type": _SUBJECT_TOKEN_TYPE,
                "action_id": {
                    **_ACTION_ID,
                    "description": "Custom Token Exchange action that validates the token. Get one from auth0.list_actions.",
                },
                "type": {
                    "type": "string",
                    "enum": ["custom_authentication"],
                    "default": "custom_authentication",
                    "description": "How the profile runs.",
                },
            },
            "required": ["name", "subject_token_type", "action_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_token_exchange_profile",
        "provider": "auth0",
        "description": "Rename a token exchange profile or change its token type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token_exchange_profile_id": _TOKEN_EXCHANGE_PROFILE_ID,
                "name": {
                    "type": "string",
                    "minLength": 3,
                    "maxLength": 50,
                    "description": "Profile name.",
                },
                "subject_token_type": _SUBJECT_TOKEN_TYPE,
            },
            "required": ["token_exchange_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_token_exchange_profile",
        "provider": "auth0",
        "description": "Delete a Custom Token Exchange profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token_exchange_profile_id": _TOKEN_EXCHANGE_PROFILE_ID,
            },
            "required": ["token_exchange_profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_self_service_profiles",
        "provider": "auth0",
        "description": "List self-service SSO profiles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "per_page": _PER_PAGE,
                "include_totals": _INCLUDE_TOTALS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_self_service_profile",
        "provider": "auth0",
        "description": "Fetch one self-service SSO profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
            },
            "required": ["profile_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_self_service_profile",
        "provider": "auth0",
        "description": "Create a self-service SSO profile for customer admins.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_SELF_SERVICE_PROFILE_PROPERTIES,
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_self_service_profile",
        "provider": "auth0",
        "description": "Change a self-service SSO profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
                **_SELF_SERVICE_PROFILE_PROPERTIES,
            },
            "required": ["profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_self_service_profile",
        "provider": "auth0",
        "description": "Delete a self-service SSO profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
            },
            "required": ["profile_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_self_service_custom_text",
        "provider": "auth0",
        "description": "Fetch the custom text of a self-service setup page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
                "language": _SELF_SERVICE_TEXT_LANGUAGE,
                "page": _SELF_SERVICE_TEXT_PAGE,
            },
            "required": ["profile_id", "language", "page"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.set_self_service_custom_text",
        "provider": "auth0",
        "description": "Replace the custom text of a self-service setup page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
                "language": _SELF_SERVICE_TEXT_LANGUAGE,
                "page": _SELF_SERVICE_TEXT_PAGE,
                "texts": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Text key to value, e.g. introduction. Basic HTML is allowed.",
                },
            },
            "required": ["profile_id", "language", "page", "texts"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.revoke_sso_ticket",
        "provider": "auth0",
        "description": "Revoke a self-service SSO access ticket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_id": _SELF_SERVICE_PROFILE_ID,
                "ticket_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Ticket ID from the ticket URL, given when the ticket was created.",
                },
            },
            "required": ["profile_id", "ticket_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_experiments",
        "provider": "auth0",
        "description": "List Experiment Center experiments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _EXPERIMENT_TAKE,
                "status": {
                    "type": "string",
                    "enum": ["draft", "active", "paused", "completed", "archived"],
                    "description": "Only experiments in this status.",
                },
                "authentication_flow": _AUTHENTICATION_FLOW,
                "feature_flag_id": _FEATURE_FLAG_ID,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_experiment",
        "provider": "auth0",
        "description": "Fetch one experiment with its allocations.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "experiment_id": _EXPERIMENT_ID,
            },
            "required": ["experiment_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_experiment",
        "provider": "auth0",
        "description": "Create a draft experiment on a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_EXPERIMENT_PROPERTIES,
                "feature_flag_id": _FEATURE_FLAG_ID,
                "allocation_strategy": {
                    "type": "string",
                    "enum": ["percentage", "segment"],
                    "description": "Split traffic by percentage or by segment.",
                },
            },
            "required": [
                "name",
                "feature_flag_id",
                "authentication_flow",
                "allocation_strategy",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_experiment",
        "provider": "auth0",
        "description": "Change an experiment or move it to active, paused, completed or archived.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "experiment_id": _EXPERIMENT_ID,
                **_EXPERIMENT_PROPERTIES,
                "status": {
                    "type": "string",
                    "enum": ["active", "paused", "completed", "archived"],
                    "description": "Lifecycle status to move to.",
                },
            },
            "required": ["experiment_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_experiment",
        "provider": "auth0",
        "description": "Delete an experiment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "experiment_id": _EXPERIMENT_ID,
            },
            "required": ["experiment_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.advance_experiment_ramp",
        "provider": "auth0",
        "description": "Raise a ramp experiment to its next exposure level.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "experiment_id": _EXPERIMENT_ID,
                "target_level": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Next percentage from the experiment levels.",
                },
            },
            "required": ["experiment_id", "target_level"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.validate_experiment",
        "provider": "auth0",
        "description": "Check whether an experiment is ready to start.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "experiment_id": _EXPERIMENT_ID,
            },
            "required": ["experiment_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.list_feature_flags",
        "provider": "auth0",
        "description": "List Experiment Center feature flags.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _EXPERIMENT_TAKE,
                "type": {
                    "type": "string",
                    "enum": ["auth0", "self"],
                    "description": "auth0 for Auth0-managed, self for your own.",
                },
                "status": {
                    "type": "string",
                    "enum": ["draft", "active", "archived"],
                    "description": "Only flags in this status.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_feature_flag",
        "provider": "auth0",
        "description": "Fetch one feature flag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
            },
            "required": ["feature_flag_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_feature_flag",
        "provider": "auth0",
        "description": "Create a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "parameters": {
                    "type": "object",
                    "description": "Parameter name to its type and default value.",
                },
            },
            "required": ["name", "parameters"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_feature_flag",
        "provider": "auth0",
        "description": "Change a feature flag or its status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "parameters": {
                    "type": "object",
                    "description": "Parameter name to its type and default value.",
                },
                "status": {
                    "type": "string",
                    "enum": ["draft", "active", "archived"],
                    "description": "Lifecycle status.",
                },
            },
            "required": ["feature_flag_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_feature_flag",
        "provider": "auth0",
        "description": "Delete a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
            },
            "required": ["feature_flag_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_feature_flag_variations",
        "provider": "auth0",
        "description": "List the variations of a feature flag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
            },
            "required": ["feature_flag_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_feature_flag_variation",
        "provider": "auth0",
        "description": "Fetch one variation of a feature flag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
                "variation_id": _FLAG_VARIATION_ID,
            },
            "required": ["feature_flag_id", "variation_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_feature_flag_variation",
        "provider": "auth0",
        "description": "Add a variation to a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "overrides": {
                    "type": "object",
                    "description": "Parameter values this variation uses.",
                },
            },
            "required": ["feature_flag_id", "name", "overrides"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_feature_flag_variation",
        "provider": "auth0",
        "description": "Change a variation of a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
                "variation_id": _FLAG_VARIATION_ID,
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "overrides": {
                    "type": ["object", "null"],
                    "description": "Keys merge into stored overrides; a null value removes that key.",
                },
            },
            "required": ["feature_flag_id", "variation_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_feature_flag_variation",
        "provider": "auth0",
        "description": "Delete a variation of a feature flag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feature_flag_id": _FEATURE_FLAG_ID,
                "variation_id": _FLAG_VARIATION_ID,
            },
            "required": ["feature_flag_id", "variation_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_experiment_segments",
        "provider": "auth0",
        "description": "List Experiment Center segments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _EXPERIMENT_TAKE,
                "type": {
                    "type": "string",
                    "enum": ["auth0", "self"],
                    "description": "auth0 for Auth0-managed, self for your own.",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "archived"],
                    "description": "Only segments in this status.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_experiment_segment",
        "provider": "auth0",
        "description": "Fetch one segment with its rules.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _SEGMENT_ID,
            },
            "required": ["segment_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_experiment_segment",
        "provider": "auth0",
        "description": "Create a segment of traffic for experiments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "rules": _SEGMENT_RULES,
            },
            "required": ["name", "rules"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_experiment_segment",
        "provider": "auth0",
        "description": "Change a segment's rules or status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _SEGMENT_ID,
                "name": _EXPERIMENT_NAME,
                "description": _EXPERIMENT_DESCRIPTION,
                "rules": _SEGMENT_RULES,
                "status": {
                    "type": "string",
                    "enum": ["active", "archived"],
                    "description": "Lifecycle status.",
                },
            },
            "required": ["segment_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_experiment_segment",
        "provider": "auth0",
        "description": "Delete a segment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _SEGMENT_ID,
            },
            "required": ["segment_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_agents",
        "provider": "auth0",
        "description": "List AI agents registered in the tenant.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_agent",
        "provider": "auth0",
        "description": "Fetch one registered AI agent.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _AGENT_ID,
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_agent",
        "provider": "auth0",
        "description": "Register an AI agent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _AGENT_NAME,
                "client_id": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Application the agent uses. Get one from auth0.list_clients.",
                },
                "external_agent_id": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "Your own unique ID for the agent. Cannot change later.",
                },
                "metadata": {
                    "type": "object",
                    "description": "Key-value metadata for the agent.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_agent",
        "provider": "auth0",
        "description": "Rename an AI agent or change its metadata.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _AGENT_ID,
                "name": _AGENT_NAME,
                "metadata": {
                    "type": ["object", "null"],
                    "description": "Key-value metadata for the agent. null clears it.",
                },
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_agent",
        "provider": "auth0",
        "description": "Delete a registered AI agent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _AGENT_ID,
            },
            "required": ["agent_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_portals",
        "provider": "auth0",
        "description": "List self-service portals.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_portal",
        "provider": "auth0",
        "description": "Fetch one self-service portal.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portal_id": _PORTAL_ID,
            },
            "required": ["portal_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_portal",
        "provider": "auth0",
        "description": "Create a self-service portal.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_PORTAL_PROPERTIES,
            },
            "required": ["name", "slug", "client"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_portal",
        "provider": "auth0",
        "description": "Change a self-service portal.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portal_id": _PORTAL_ID,
                **_PORTAL_PROPERTIES,
            },
            "required": ["portal_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_portal",
        "provider": "auth0",
        "description": "Delete a self-service portal.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portal_id": _PORTAL_ID,
            },
            "required": ["portal_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_rate_limit_policies",
        "provider": "auth0",
        "description": "List rate limit policies for the authentication API.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource": {
                    "type": "string",
                    "enum": ["oauth_authentication_api"],
                    "description": "API the policy protects.",
                },
                "consumer": {
                    "type": "string",
                    "enum": ["client"],
                    "description": "Who the limit applies to.",
                },
                "consumer_selector": _RATE_LIMIT_SELECTOR,
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_rate_limit_policy",
        "provider": "auth0",
        "description": "Fetch one rate limit policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_limit_policy_id": _RATE_LIMIT_POLICY_ID,
            },
            "required": ["rate_limit_policy_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_rate_limit_policy",
        "provider": "auth0",
        "description": "Create a rate limit policy for an application.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource": {
                    "type": "string",
                    "enum": ["oauth_authentication_api"],
                    "description": "API the policy protects.",
                },
                "consumer": {
                    "type": "string",
                    "enum": ["client"],
                    "description": "Who the limit applies to.",
                },
                "consumer_selector": _RATE_LIMIT_SELECTOR,
                "configuration": _RATE_LIMIT_CONFIGURATION,
            },
            "required": ["resource", "consumer", "consumer_selector", "configuration"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_rate_limit_policy",
        "provider": "auth0",
        "description": "Change the limit or action of a rate limit policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_limit_policy_id": _RATE_LIMIT_POLICY_ID,
                "configuration": _RATE_LIMIT_CONFIGURATION,
            },
            "required": ["rate_limit_policy_id", "configuration"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_rate_limit_policy",
        "provider": "auth0",
        "description": "Delete a rate limit policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_limit_policy_id": _RATE_LIMIT_POLICY_ID,
            },
            "required": ["rate_limit_policy_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.get_supplemental_signals",
        "provider": "auth0",
        "description": "Fetch whether Akamai bot signals feed attack protection.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.update_supplemental_signals",
        "provider": "auth0",
        "description": "Turn Akamai supplemental signals on or off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "akamai_enabled": {
                    "type": "boolean",
                    "description": "Process incoming Akamai headers.",
                },
            },
            "required": ["akamai_enabled"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.list_vc_templates",
        "provider": "auth0",
        "description": "List verifiable credential verification templates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": _FROM,
                "take": _TAKE,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.get_vc_template",
        "provider": "auth0",
        "description": "Fetch one verifiable credential verification template.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _VC_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "auth0.create_vc_template",
        "provider": "auth0",
        "description": "Create a template for verifying digital credentials like mDLs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_VC_TEMPLATE_PROPERTIES,
                "custom_certificate_authority": {
                    "type": "string",
                    "maxLength": 4096,
                    "description": "PEM certificate of an extra trusted issuer CA.",
                },
            },
            "required": [
                "name",
                "type",
                "dialect",
                "presentation",
                "well_known_trusted_issuers",
            ],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.update_vc_template",
        "provider": "auth0",
        "description": "Change a verifiable credential verification template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _VC_TEMPLATE_ID,
                **_VC_TEMPLATE_PROPERTIES,
                "version": {
                    "type": "number",
                    "description": "Version you edited, from auth0.get_vc_template, to avoid overwrites.",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "auth0.delete_vc_template",
        "provider": "auth0",
        "description": "Delete a verifiable credential verification template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": _VC_TEMPLATE_ID,
            },
            "required": ["template_id"],
        },
        "required_scopes": ["write"],
    },
]
