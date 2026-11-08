"""Neon capability declarations.

Neon uses an API-key auth flow with no granular OAuth scopes. Personal API
keys span every project visible to the user; org-scoped keys scope to the
owning org. Capability-level deny is the only permissioning lever, so
destructive capabilities are flagged via ``destructive: True`` to surface
in the operator UI.
"""

_PROJECT_ID = {
    "type": "string",
    "x-enum-from": "neon.list_projects",
    "x-enum-value-path": "$.projects[*].id",
    "x-enum-label-path": "$.projects[*].name",
}

_BRANCH_ID = {
    "type": "string",
    "x-enum-from": "neon.list_branches",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.branches[*].id",
    "x-enum-label-path": "$.branches[*].name",
}

_DATABASE_NAME = {
    "type": "string",
    "x-enum-from": "neon.list_databases",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.databases[*].name",
    "x-enum-label-path": "$.databases[*].name",
}

_ROLE_NAME = {
    "type": "string",
    "x-enum-from": "neon.list_roles",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.roles[*].name",
    "x-enum-label-path": "$.roles[*].name",
}

_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "neon.list_endpoints",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.endpoints[*].id",
    "x-enum-label-path": "$.endpoints[*].id",
}


_ORG_ID = {
    "type": "string",
    "x-enum-from": "neon.list_user_organizations",
    "x-enum-value-path": "$.organizations[*].id",
    "x-enum-label-path": "$.organizations[*].name",
}

_API_KEY_ID = {
    "type": "integer",
    "x-enum-from": "neon.list_api_keys",
    "x-enum-value-path": "$.api_keys[*].id",
    "x-enum-label-path": "$.api_keys[*].name",
}

_PERMISSION_ID = {
    "type": "string",
    "x-enum-from": "neon.list_project_permissions",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.project_permissions[*].id",
    "x-enum-label-path": "$.project_permissions[*].granted_to_email",
}

_PROJECT_MEMBER_ID = {
    "type": "string",
    "x-enum-from": "neon.list_project_members",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.project_members[*].member_id",
    "x-enum-label-path": "$.project_members[*].email",
}

_JWKS_ID = {
    "type": "string",
    "x-enum-from": "neon.list_jwks",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.jwks[*].id",
    "x-enum-label-path": "$.jwks[*].provider_name",
}

_PROJECT_VPC_ENDPOINT_ID = {
    "type": "string",
    "x-enum-from": "neon.list_project_vpc_endpoints",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.vpc_endpoints[*].vpc_endpoint_id",
    "x-enum-label-path": "$.vpc_endpoints[*].label",
}

_CURSOR = {
    "type": "string",
    "description": "Pagination cursor from a prior response.",
}

_MASKING_RULE = {
    "type": "object",
    "required": ["database_name", "schema_name", "table_name", "column_name"],
    "properties": {
        "database_name": {
            "type": "string",
            "description": "Database holding the table, from list_databases.",
        },
        "schema_name": {
            "type": "string",
            "description": "Schema holding the table, for example public.",
        },
        "table_name": {
            "type": "string",
            "description": "Table holding the column to mask.",
        },
        "column_name": {
            "type": "string",
            "description": "Column to mask.",
        },
        "masking_function": {
            "type": "string",
            "description": "PostgreSQL Anonymizer function, for example anon.fake_email().",
        },
        "masking_value": {
            "type": "string",
            "description": "Literal value to write instead of a masking function.",
        },
    },
}

_ENDPOINT_SETTINGS = {
    "autoscaling_limit_min_cu": {
        "type": "number",
        "description": "Minimum compute units, for example 0.25.",
    },
    "autoscaling_limit_max_cu": {
        "type": "number",
        "description": "Maximum compute units, for example 2.",
    },
    "suspend_timeout_seconds": {
        "type": "integer",
        "minimum": -1,
        "maximum": 604800,
        "description": "Idle seconds before suspend. 0 uses the default, -1 never suspends.",
    },
    "pooler_enabled": {
        "type": "boolean",
        "description": "Turn on connection pooling for the compute.",
    },
    "pooler_mode": {
        "type": "string",
        "enum": ["transaction"],
        "description": "Connection pooler mode.",
    },
    "disabled": {
        "type": "boolean",
        "description": "Set true to block connections to the compute.",
    },
    "passwordless_access": {
        "type": "boolean",
        "description": "Allow passwordless connections from the Neon console.",
    },
    "provisioner": {
        "type": "string",
        "description": "Compute provisioner, for example k8s-neonvm.",
    },
    "settings": {
        "type": "object",
        "description": "Compute settings such as pg_settings and preload_libraries.",
    },
    "name": {
        "type": "string",
        "description": "Display name for the compute.",
    },
}

_SNAPSHOT_ID = {
    "type": "string",
    "x-enum-from": "neon.list_snapshots",
    "x-enum-from-args": {"project_id": "$param:project_id"},
    "x-enum-depends-on": ["project_id"],
    "x-enum-value-path": "$.snapshots[*].id",
    "x-enum-label-path": "$.snapshots[*].name",
}

_REQUIRED_ORG_ID = {
    **_ORG_ID,
    "description": "Neon org id, from list_user_organizations.",
}

_ORG_MEMBER_ID = {
    "type": "string",
    "x-enum-from": "neon.list_org_members",
    "x-enum-from-args": {"org_id": "$param:org_id"},
    "x-enum-depends-on": ["org_id"],
    "x-enum-value-path": "$.members[*].member.id",
    "x-enum-label-path": "$.members[*].user.email",
    "description": "Org member id, from list_org_members.",
}

_ORG_ROLE = {
    "type": "string",
    "enum": ["admin", "member", "editor", "viewer", "collaborator"],
}

_REGION_ID = {
    "type": "string",
    "x-enum-from": "neon.list_regions",
    "x-enum-value-path": "$.regions[*].region_id",
    "x-enum-label-path": "$.regions[*].name",
}

_ORG_VPC_ENDPOINT_PARAMS = {
    "org_id": _REQUIRED_ORG_ID,
    "region_id": {
        **_REGION_ID,
        "description": "AWS region id the VPC endpoint lives in, from list_regions.",
    },
    "vpc_endpoint_id": {
        "type": "string",
        "description": "Cloud VPC endpoint id, from list_org_vpc_endpoints or the cloud console.",
    },
}

_CONSUMPTION_WINDOW = {
    "from": {
        "type": "string",
        "format": "date-time",
        "description": "Start of the period (RFC 3339), rounded down to the granularity.",
    },
    "to": {
        "type": "string",
        "format": "date-time",
        "description": "End of the period (RFC 3339), rounded to the granularity.",
    },
    "granularity": {
        "type": "string",
        "enum": ["hourly", "daily", "monthly"],
        "description": "Bucket size. Hourly covers 168 hours, daily 60 days, monthly one year.",
    },
    "cursor": _CURSOR,
}

_V2_PROJECT_METRICS = [
    "compute_unit_seconds",
    "root_branch_bytes_month",
    "child_branch_bytes_month",
    "instant_restore_bytes_month",
    "public_network_transfer_bytes",
    "private_network_transfer_bytes",
    "extra_branches_month",
    "snapshot_storage_bytes_month",
    "functions_active_capacity_microseconds",
    "functions_waiting_capacity_microseconds",
    "functions_invocations",
    "functions_egress_bytes",
]

_V2_BRANCH_METRICS = [
    m
    for m in _V2_PROJECT_METRICS
    if m not in ("extra_branches_month", "snapshot_storage_bytes_month")
]

_BRANCH_DB_PARAMS = {
    "project_id": _PROJECT_ID,
    "branch_id": _BRANCH_ID,
    "database_name": _DATABASE_NAME,
}

_DATA_API_SETTINGS = {
    "type": "object",
    "description": "Data API (PostgREST) settings.",
    "properties": {
        "db_schemas": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Postgres schemas exposed through the API, for example public.",
        },
        "db_anon_role": {
            "type": "string",
            "description": "Role used for requests without a JWT, from list_roles.",
        },
        "db_max_rows": {
            "type": "integer",
            "minimum": 1,
            "description": "Max rows returned per request.",
        },
        "db_extra_search_path": {
            "type": "string",
            "description": "Extra schemas added to search_path, comma separated.",
        },
        "db_aggregates_enabled": {
            "type": "boolean",
            "description": "Allow aggregate functions in queries.",
        },
        "jwt_role_claim_key": {
            "type": "string",
            "description": "JSON path of the JWT claim that names the Postgres role.",
        },
        "jwt_cache_max_lifetime": {
            "type": "integer",
            "minimum": 0,
            "description": "Seconds to cache validated JWTs.",
        },
        "openapi_mode": {
            "type": "string",
            "description": "OpenAPI output mode: ignore-privileges or disabled (default).",
        },
        "server_cors_allowed_origins": {
            "type": "string",
            "description": "Allowed CORS origins, comma separated.",
        },
        "server_timing_enabled": {
            "type": "boolean",
            "description": "Send Server-Timing response headers.",
        },
    },
}

_BRANCH_PARAMS = {
    "project_id": _PROJECT_ID,
    "branch_id": _BRANCH_ID,
}

_LOG_SOURCE = {
    "type": "string",
    "enum": ["function", "storage", "pg_endpoint"],
    "description": "Only records from this Neon service.",
}

_LOG_DURATION = {
    "type": "string",
    "pattern": "^[0-9]{1,6}(ms|s|m|h|d)$",
    "description": "Window length ending at end_time, for example 30m or 6h. Not with start_time.",
}

_CREDENTIAL_ID = {
    "type": "string",
    "x-enum-from": "neon.list_credentials",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.credentials[*].token_id",
    "x-enum-label-path": "$.credentials[*].name",
    "description": "Credential token_id, from list_credentials.",
}

_BUCKET_NAME = {
    "type": "string",
    "x-enum-from": "neon.list_buckets",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.buckets[*].name",
    "x-enum-label-path": "$.buckets[*].name",
    "description": "Bucket name, from list_buckets.",
}

_OBJECT_KEY = {
    "type": "string",
    "minLength": 1,
    "description": "Full object key, from list_bucket_objects. Slashes are allowed.",
}

_FUNCTION_SLUG = {
    "type": "string",
    "x-enum-from": "neon.list_functions",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.functions[*].slug",
    "x-enum-label-path": "$.functions[*].name",
    "description": "Function slug, from list_functions.",
}

_TRIGGER_ID = {
    "type": "string",
    "x-enum-from": "neon.list_triggers",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.triggers[*].trigger_id",
    "x-enum-label-path": "$.triggers[*].name",
    "description": "Trigger id, from list_triggers.",
}

_CUSTOM_DOMAIN = {
    "type": "string",
    "x-enum-from": "neon.list_custom_domains",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.custom_domains[*].domain",
    "x-enum-label-path": "$.custom_domains[*].domain",
    "description": "Registered domain, from list_custom_domains.",
}

_TRIGGER_FIELDS = {
    "function_slug": {
        "type": "string",
        "pattern": "^[a-z0-9]{1,20}$",
        "description": "Slug of the function to invoke, from list_functions.",
    },
    "name": {
        "type": "string",
        "minLength": 1,
        "maxLength": 256,
        "description": "Trigger name, unique on the branch.",
    },
    "function_path": {
        "type": "string",
        "minLength": 1,
        "maxLength": 2048,
        "description": "Path passed to the function. Defaults to /.",
    },
    "enabled": {
        "type": "boolean",
        "description": "Whether the trigger fires.",
    },
    "cron": {
        "type": "string",
        "minLength": 1,
        "maxLength": 1024,
        "description": "Five-field cron in UTC, for example 0 9 * * 1-5. Schedule triggers only.",
    },
    "bucket_name": {
        "type": "string",
        "minLength": 3,
        "maxLength": 63,
        "description": "Bucket whose uploads fire the trigger, from list_buckets. Storage triggers only.",
    },
    "prefix": {
        "type": "string",
        "minLength": 1,
        "maxLength": 1024,
        "description": "Only uploads whose key starts with this text. Needs bucket_name.",
    },
}

_TRIGGER_TYPE = {
    "type": "string",
    "enum": ["schedule", "storage_object_created"],
    "description": "schedule runs on a cron; storage_object_created runs after an upload.",
}

_NEON_AUTH_PROVIDER = {
    "type": "string",
    "enum": ["better_auth", "stack", "mock"],
    "description": "Auth provider of the branch integration, from get_neon_auth.",
}

_NEON_AUTH_USER_ID = {
    "type": "string",
    "description": "Neon Auth user id, from create_neon_auth_user or the neon_auth.user table.",
}

_NEON_AUTH_OAUTH_PROVIDER_ID = {
    "type": "string",
    "enum": ["google", "github", "microsoft", "vercel", "apple"],
    "description": "Sign-in provider, from list_neon_auth_oauth_providers.",
}

_NEON_AUTH_OAUTH_PROVIDER_FIELDS = {
    "client_id": {
        "type": "string",
        "description": "Client id from your app's page at the provider. Apple uses the Services ID.",
    },
    "client_secret": {
        "type": "string",
        "description": "Client secret from the provider. For Apple, the .p8 private key contents.",
    },
    "microsoft_tenant_id": {
        "type": "string",
        "description": "Microsoft Entra tenant id. Microsoft only.",
    },
    "apple_team_id": {
        "type": "string",
        "description": "Apple Developer Team ID. Apple only.",
    },
    "apple_key_id": {
        "type": "string",
        "description": "Key ID of the Sign in with Apple private key. Apple only.",
    },
}

_NEON_AUTH_EMAIL_PASSWORD_FIELDS = {
    "enabled": {
        "type": "boolean",
        "description": "Allow sign-in with email and password.",
    },
    "email_verification_method": {
        "type": "string",
        "enum": ["link", "otp"],
        "description": "Verify emails with a link or a one-time code.",
    },
    "require_email_verification": {
        "type": "boolean",
        "description": "Block sign-in until the email is verified.",
    },
    "auto_sign_in_after_verification": {
        "type": "boolean",
        "description": "Sign users in right after they verify.",
    },
    "send_verification_email_on_sign_up": {
        "type": "boolean",
        "description": "Send a verification email when a user signs up.",
    },
    "send_verification_email_on_sign_in": {
        "type": "boolean",
        "description": "Send a verification email when an unverified user signs in.",
    },
    "disable_sign_up": {
        "type": "boolean",
        "description": "Stop new users from signing up with email and password.",
    },
}

_NEON_AUTH_CLIENT_ID = {
    "type": "string",
    "x-enum-from": "neon.list_neon_auth_oauth_clients",
    "x-enum-from-args": {
        "project_id": "$param:project_id",
        "branch_id": "$param:branch_id",
    },
    "x-enum-depends-on": ["project_id", "branch_id"],
    "x-enum-value-path": "$.clients[*].client_id",
    "x-enum-label-path": "$.clients[*].name",
    "description": "OAuth client id, from list_neon_auth_oauth_clients.",
}

_NEON_AUTH_REDIRECT_URIS = {
    "type": "array",
    "maxItems": 10,
    "items": {"type": "string"},
    "description": "Allowed redirect URIs. Must be https, or http on localhost when allowed.",
}

_NEON_AUTH_RESOURCES = {
    "type": "array",
    "maxItems": 11,
    "items": {"type": "string"},
    "description": "Resource identifiers from get_neon_auth_oauth_provider_plugin.",
}

CAPABILITIES = [
    {
        "capability_id": "neon.list_projects",
        "provider": "neon",
        "description": "List Neon projects visible to the API key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from a prior response.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "default": 100,
                    "description": "Max projects per page (1 to 400).",
                },
                "search": {
                    "type": "string",
                    "description": "Substring match on project name.",
                },
                "org_id": {
                    "type": "string",
                    "description": "Filter by Neon org id (required when using an org-scoped key).",
                },
                "recoverable": {
                    "type": "boolean",
                    "description": "Set true to list only deleted projects still inside the recovery window.",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 100,
                    "maximum": 30000,
                    "description": "Return a partial list after this many milliseconds (100 to 30000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_project",
        "provider": "neon",
        "description": "Get a single Neon project by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_project",
        "provider": "neon",
        "description": "Create a Neon project (one Postgres instance with a default branch).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": {
                    "type": "object",
                    "description": "Project settings object passed through to Neon.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Display name shown in the Neon console.",
                        },
                        "region_id": {
                            "type": "string",
                            "description": "Canonical region id (e.g. aws-us-east-2, azure-eastus2, aws-eu-central-1).",
                        },
                        "pg_version": {
                            "type": "integer",
                            "enum": [14, 15, 16, 17],
                            "description": "Postgres major version. Defaults to Neon's current default if omitted.",
                        },
                        "org_id": {
                            "type": "string",
                            "description": "Owning Neon org id. Required when the API key is org-scoped.",
                        },
                        "store_passwords": {
                            "type": "boolean",
                            "default": True,
                            "description": "Persist role passwords so reveal_role_password works later.",
                        },
                        "history_retention_seconds": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 2592000,
                            "description": "Point-in-time-recovery window in seconds (0 to 2592000).",
                        },
                        "default_endpoint_settings": {
                            "type": "object",
                            "description": "Default compute endpoint settings (e.g. autoscaling limits).",
                        },
                        "branch": {
                            "type": "object",
                            "description": "Initial branch settings.",
                            "properties": {
                                "name": {
                                    "type": "string",
                                    "description": "Initial branch name (defaults to 'main').",
                                },
                                "role_name": {
                                    "type": "string",
                                    "description": "Initial Postgres role name (defaults to a generated owner role).",
                                },
                                "database_name": {
                                    "type": "string",
                                    "description": "Initial database name (defaults to 'neondb').",
                                },
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_project",
        "provider": "neon",
        "description": "Permanently delete a project and all its branches, databases, and data.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_branches",
        "provider": "neon",
        "description": "List branches in a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from a prior response.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "default": 100,
                    "description": "Max branches per page (1 to 400).",
                },
                "search": {
                    "type": "string",
                    "description": "Partial branch name or id to match.",
                },
                "sort_by": {
                    "type": "string",
                    "enum": ["name", "created_at", "updated_at"],
                    "description": "Field to sort by. Defaults to updated_at.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction.",
                },
                "include_deleted": {
                    "type": "boolean",
                    "description": "Set true to include deleted branches still inside the recovery window.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_branch",
        "provider": "neon",
        "description": "Get a single branch by id.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_branch",
        "provider": "neon",
        "description": "Create a branch from a parent at a point in time (LSN or timestamp).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch": {
                    "type": "object",
                    "description": "Branch settings object.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "New branch name.",
                        },
                        "parent_id": {
                            **_BRANCH_ID,
                            "description": "Parent branch id (defaults to project's default branch).",
                        },
                        "parent_lsn": {
                            "type": "string",
                            "description": "Parent LSN to branch from (e.g. 0/1A234B0). Mutually exclusive with parent_timestamp.",
                        },
                        "parent_timestamp": {
                            "type": "string",
                            "format": "date-time",
                            "description": "Parent timestamp to branch from (ISO 8601). Mutually exclusive with parent_lsn.",
                        },
                    },
                },
                "endpoints": {
                    "type": "array",
                    "description": "Compute endpoints to create alongside the branch.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["read_write", "read_only"],
                                "description": "Endpoint role (read_only requires a paid plan).",
                            },
                            "autoscaling_limit_min_cu": {
                                "type": "number",
                                "description": "Minimum compute units (e.g. 0.25).",
                            },
                            "autoscaling_limit_max_cu": {
                                "type": "number",
                                "description": "Maximum compute units (e.g. 2).",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_branch",
        "provider": "neon",
        "description": "Rename a branch, change its protection or set when it expires.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "branch": {
                    "type": "object",
                    "description": "Patch object with the new branch settings.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "New branch name.",
                        },
                        "protected": {
                            "type": "boolean",
                            "description": "True to protect the branch, false to unprotect it.",
                        },
                        "expires_at": {
                            "type": ["string", "null"],
                            "format": "date-time",
                            "description": "Time (RFC 3339) to delete the branch automatically. Null clears it.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_branch",
        "provider": "neon",
        "description": "Delete a branch. The default branch cannot be removed without deleting the project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_default_branch",
        "provider": "neon",
        "description": "Promote a branch to be the project's default.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_branch_protected",
        "provider": "neon",
        "description": "Toggle branch protection (paid plans only; Neon returns tier_required otherwise).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "protected"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "protected": {
                    "type": "boolean",
                    "description": "True to protect, false to unprotect.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.restore_branch",
        "provider": "neon",
        "description": "Restore a branch to a source branch's LSN or timestamp (Neon rewind).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "source_branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "source_branch_id": {
                    **_BRANCH_ID,
                    "description": "Source branch to restore from. Often the same branch (rewind in place).",
                },
                "source_lsn": {
                    "type": "string",
                    "description": "Source LSN to restore to. Mutually exclusive with source_timestamp.",
                },
                "source_timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Source timestamp (ISO 8601). Mutually exclusive with source_lsn.",
                },
                "preserve_under_name": {
                    "type": "string",
                    "description": "Snapshot current state under this branch name before restoring.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_databases",
        "provider": "neon",
        "description": "List databases on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_database",
        "provider": "neon",
        "description": "Create a Postgres database on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "database": {
                    "type": "object",
                    "required": ["name", "owner_name"],
                    "description": "Database settings.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Database name (must be unique on the branch).",
                        },
                        "owner_name": {
                            "type": "string",
                            "description": "Existing role name that will own the database.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_database",
        "provider": "neon",
        "description": "Delete a database from a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "database_name": _DATABASE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_roles",
        "provider": "neon",
        "description": "List Postgres roles on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_role",
        "provider": "neon",
        "description": "Create a Postgres role on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "role"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "role": {
                    "type": "object",
                    "required": ["name"],
                    "description": "Role settings.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "New role name.",
                        },
                        "no_login": {
                            "type": "boolean",
                            "description": "Create the role without LOGIN (group role).",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.reveal_role_password",
        "provider": "neon",
        "description": "Reveal a role's password (only works if the project was created with store_passwords=true).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "role_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "role_name": _ROLE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.reset_role_password",
        "provider": "neon",
        "description": "Rotate a role's password and return the new value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "role_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "role_name": _ROLE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_role",
        "provider": "neon",
        "description": "Delete a Postgres role from a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "role_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "role_name": _ROLE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_endpoints",
        "provider": "neon",
        "description": "List compute endpoints in a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.start_endpoint",
        "provider": "neon",
        "description": "Wake a suspended compute endpoint.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.suspend_endpoint",
        "provider": "neon",
        "description": "Suspend a running compute endpoint.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_connection_uri",
        "provider": "neon",
        "description": "Compose a Postgres connection URI for a role and database on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "database_name", "role_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Branch id (defaults to the project's default branch).",
                },
                "endpoint_id": {
                    **_ENDPOINT_ID,
                    "description": "Specific endpoint id (defaults to the branch's primary read_write endpoint).",
                },
                "database_name": _DATABASE_NAME,
                "role_name": _ROLE_NAME,
                "pooled": {
                    "type": "boolean",
                    "default": False,
                    "description": "Use the pgbouncer pooled host (recommended for serverless callers).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_operations",
        "provider": "neon",
        "description": "List async operations on a project (for polling mutation completion).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from a prior response.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 200,
                    "description": "Max operations per page (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_operation",
        "provider": "neon",
        "description": "Get a single async operation by id (poll status until finished or failed).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "operation_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "operation_id": {
                    "type": "string",
                    "description": "Operation id from a prior list_operations or mutation response.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_current_user",
        "provider": "neon",
        "description": "Return the user or org account that owns the API key.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_auth_details",
        "provider": "neon",
        "description": "Show which account and auth method the stored API key resolves to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_user_organizations",
        "provider": "neon",
        "description": "List organizations the API key's user belongs to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_regions",
        "provider": "neon",
        "description": "List regions where Neon projects can be created.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": {
                    **_ORG_ID,
                    "description": "Only show regions available to this org, from list_user_organizations.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_api_keys",
        "provider": "neon",
        "description": "List personal API keys on the account (metadata only, no secrets).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "neon.revoke_api_key",
        "provider": "neon",
        "description": "Revoke a personal API key so it can no longer call the Neon API.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["key_id"],
            "properties": {
                "key_id": {
                    **_API_KEY_ID,
                    "description": "API key id, from list_api_keys.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.count_projects",
        "provider": "neon",
        "description": "Count Neon projects visible to the API key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "org_id": {
                    **_ORG_ID,
                    "description": "Count projects in this org, from list_user_organizations.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_shared_projects",
        "provider": "neon",
        "description": "List projects other accounts have shared with this user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": _CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 400,
                    "description": "Max projects per page (1 to 400).",
                },
                "search": {
                    "type": "string",
                    "description": "Partial project name or id to match.",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 100,
                    "maximum": 30000,
                    "description": "Return a partial list after this many milliseconds (100 to 30000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_project",
        "provider": "neon",
        "description": "Update project name, retention window, default compute or security settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "project"],
            "properties": {
                "project_id": _PROJECT_ID,
                "project": {
                    "type": "object",
                    "description": "Fields to change on the project.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "New display name for the project.",
                        },
                        "history_retention_seconds": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 2592000,
                            "description": "Restore window in seconds (0 to 2592000).",
                        },
                        "default_endpoint_settings": {
                            "type": "object",
                            "description": "Defaults for new computes, such as autoscaling limits and suspend timeout.",
                        },
                        "settings": {
                            "type": "object",
                            "description": "Project settings such as allowed_ips, quota and maintenance_window.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.recover_project",
        "provider": "neon",
        "description": "Recover a deleted project that is still inside its recovery window.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Deleted project id, from list_projects with recoverable set to true.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_project_permissions",
        "provider": "neon",
        "description": "List people the project has been shared with.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.grant_project_permission",
        "provider": "neon",
        "description": "Share a project with a person by email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "email"],
            "properties": {
                "project_id": _PROJECT_ID,
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address of the person to share the project with.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.revoke_project_permission",
        "provider": "neon",
        "description": "Stop sharing a project with a person.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "permission_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "permission_id": {
                    **_PERMISSION_ID,
                    "description": "Permission id, from list_project_permissions.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_project_members",
        "provider": "neon",
        "description": "List org members and their effective role on a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "cursor": _CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Max members per page (1 to 500).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_project_member_role",
        "provider": "neon",
        "description": "Set an org member's explicit role on a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "member_id", "role"],
            "properties": {
                "project_id": _PROJECT_ID,
                "member_id": {
                    **_PROJECT_MEMBER_ID,
                    "description": "Org member id, from list_project_members.",
                },
                "role": {
                    "type": "string",
                    "enum": ["viewer", "editor", "admin"],
                    "description": "Project role to give the member.",
                },
                "confirm_self_demotion": {
                    "type": "boolean",
                    "description": "Set true to allow lowering the caller's own role.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.remove_project_member_role",
        "provider": "neon",
        "description": "Remove an org member's explicit role on a project so the org default applies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "member_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "member_id": {
                    **_PROJECT_MEMBER_ID,
                    "description": "Org member id, from list_project_members.",
                },
                "confirm_self_lockout": {
                    "type": "boolean",
                    "description": "Set true to allow removing the caller's own access.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_project_advisors",
        "provider": "neon",
        "description": "List security and performance advisor issues for a project database.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Branch to analyze, from list_branches. Defaults to the default branch.",
                },
                "database_name": {
                    "type": "string",
                    "description": "Database to analyze, from list_databases. Needed when the branch has several.",
                },
                "category": {
                    "type": "string",
                    "enum": ["SECURITY", "PERFORMANCE"],
                    "description": "Only return issues in this category.",
                },
                "min_severity": {
                    "type": "string",
                    "enum": ["INFO", "WARN", "ERROR"],
                    "description": "Lowest severity to include.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_preload_libraries",
        "provider": "neon",
        "description": "List shared preload libraries that can be enabled on the project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_jwks",
        "provider": "neon",
        "description": "List JWKS URLs configured for Neon RLS authorization on a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.add_jwks",
        "provider": "neon",
        "description": "Add a JWKS URL so Postgres can verify JWTs from an auth provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "jwks_url", "provider_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "jwks_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Public JWKS URL published by the auth provider.",
                },
                "provider_name": {
                    "type": "string",
                    "description": "Auth provider name, for example Clerk or Auth0.",
                },
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Limit the JWKS to one branch, from list_branches.",
                },
                "jwt_audience": {
                    "type": "string",
                    "description": "Expected aud claim in tokens.",
                },
                "role_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Postgres roles that accept these JWTs.",
                },
                "skip_role_creation": {
                    "type": "boolean",
                    "description": "Set true to skip creating the authenticated and anonymous roles.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_jwks",
        "provider": "neon",
        "description": "Remove a JWKS URL from a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "jwks_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "jwks_id": {
                    **_JWKS_ID,
                    "description": "JWKS id, from list_jwks.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_project_transfer_request",
        "provider": "neon",
        "description": "Create a request that lets another org take ownership of a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "ttl_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Seconds until the request expires.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.accept_project_transfer_request",
        "provider": "neon",
        "description": "Accept a project transfer request and move the project into an org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "request_id"],
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project id named in the transfer request.",
                },
                "request_id": {
                    "type": "string",
                    "description": "Transfer request id, from create_project_transfer_request.",
                },
                "org_id": {
                    **_ORG_ID,
                    "description": "Org that receives the project, from list_user_organizations.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_project_vpc_endpoints",
        "provider": "neon",
        "description": "List VPC endpoints a project is restricted to.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_project_vpc_endpoint",
        "provider": "neon",
        "description": "Restrict a project to a VPC endpoint, or update its label.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "vpc_endpoint_id", "label"],
            "properties": {
                "project_id": _PROJECT_ID,
                "vpc_endpoint_id": {
                    "type": "string",
                    "description": "Cloud VPC endpoint id, from list_org_vpc_endpoints or the cloud console.",
                },
                "label": {
                    "type": "string",
                    "description": "Display label for the VPC endpoint.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_project_vpc_endpoint",
        "provider": "neon",
        "description": "Remove a VPC endpoint restriction from a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "vpc_endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "vpc_endpoint_id": {
                    **_PROJECT_VPC_ENDPOINT_ID,
                    "description": "VPC endpoint id, from list_project_vpc_endpoints.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.count_branches",
        "provider": "neon",
        "description": "Get the number of branches in a project, optionally filtered by name search.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "search": {
                    "type": "string",
                    "description": "Only count branches whose name matches this text.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_branch_schema",
        "provider": "neon",
        "description": "Dump a database schema on a branch as SQL or JSON, optionally at a past point.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "db_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "db_name": {
                    **_DATABASE_NAME,
                    "description": "Database to dump, from list_databases.",
                },
                "lsn": {
                    "type": "string",
                    "description": "Read the schema at this LSN instead of now.",
                },
                "timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Read the schema at this time (RFC 3339) instead of now.",
                },
                "format": {
                    "type": "string",
                    "enum": ["sql", "json"],
                    "description": "Output format. Defaults to sql.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.compare_branch_schema",
        "provider": "neon",
        "description": "Diff a database schema on a branch against another branch, as a unified diff.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "db_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "db_name": {
                    **_DATABASE_NAME,
                    "description": "Database to compare, from list_databases.",
                },
                "base_branch_id": {
                    **_BRANCH_ID,
                    "description": "Branch to compare against, from list_branches. Defaults to the parent.",
                },
                "lsn": {
                    "type": "string",
                    "description": "Read the branch schema at this LSN.",
                },
                "timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Read the branch schema at this time (RFC 3339).",
                },
                "base_lsn": {
                    "type": "string",
                    "description": "Read the base branch schema at this LSN.",
                },
                "base_timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Read the base branch schema at this time (RFC 3339).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_branch_endpoints",
        "provider": "neon",
        "description": "List compute endpoints attached to one branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.finalize_branch_restore",
        "provider": "neon",
        "description": "Finish a snapshot restore by moving computes onto the restored branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Restored branch id, from restore_snapshot.",
                },
                "name": {
                    "type": "string",
                    "description": "New name for the branch being replaced.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_branch_storage",
        "provider": "neon",
        "description": "Show whether object storage is enabled on a branch and its S3 endpoint.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_database",
        "provider": "neon",
        "description": "Get one database on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "database_name": _DATABASE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_database",
        "provider": "neon",
        "description": "Rename a database or change its owner.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name", "database"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "database_name": _DATABASE_NAME,
                "database": {
                    "type": "object",
                    "description": "Fields to change on the database.",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "New database name.",
                        },
                        "owner_name": {
                            **_ROLE_NAME,
                            "description": "New owner role, from list_roles.",
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_role",
        "provider": "neon",
        "description": "Get one Postgres role on a branch (password removed).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "role_name"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "role_name": _ROLE_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_anonymized_branch",
        "provider": "neon",
        "description": "Create a branch whose sensitive columns are masked with PostgreSQL Anonymizer.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_create": {
                    "type": "object",
                    "description": "Branch settings, same shape as create_branch (branch and endpoints).",
                },
                "masking_rules": {
                    "type": "array",
                    "items": _MASKING_RULE,
                    "description": "Columns to mask on the new branch.",
                },
                "start_anonymization": {
                    "type": "boolean",
                    "description": "Set true to start masking as soon as the branch is ready.",
                },
                "annotation_value": {
                    "type": "object",
                    "description": "Key and value string labels to attach to the branch.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.start_anonymization",
        "provider": "neon",
        "description": "Run the masking rules on an anonymized branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Anonymized branch id, from list_branches.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_anonymization_status",
        "provider": "neon",
        "description": "Get masking progress for an anonymized branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": {
                    **_BRANCH_ID,
                    "description": "Anonymized branch id, from list_branches.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_masking_rules",
        "provider": "neon",
        "description": "List masking rules on an anonymized branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_masking_rules",
        "provider": "neon",
        "description": "Replace the masking rules on an anonymized branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "masking_rules"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "masking_rules": {
                    "type": "array",
                    "items": _MASKING_RULE,
                    "description": "Full list of masking rules to keep on the branch.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_endpoint",
        "provider": "neon",
        "description": "Get one compute endpoint, including its host and state.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_endpoint",
        "provider": "neon",
        "description": "Create a read-write or read-only compute endpoint on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint": {
                    "type": "object",
                    "required": ["branch_id", "type"],
                    "description": "Compute settings.",
                    "properties": {
                        "branch_id": {
                            **_BRANCH_ID,
                            "description": "Branch to attach the compute to, from list_branches.",
                        },
                        "type": {
                            "type": "string",
                            "enum": ["read_write", "read_only"],
                            "description": "A branch has at most one read_write compute.",
                        },
                        "region_id": {
                            "type": "string",
                            "description": "Region id, from list_regions. Must match the project region.",
                        },
                        **_ENDPOINT_SETTINGS,
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_endpoint",
        "provider": "neon",
        "description": "Change compute size, suspend timeout, pooling or move it to another branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id", "endpoint"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
                "endpoint": {
                    "type": "object",
                    "description": "Fields to change on the compute.",
                    "properties": {
                        "branch_id": {
                            **_BRANCH_ID,
                            "description": "Move the compute to this branch, from list_branches.",
                        },
                        **_ENDPOINT_SETTINGS,
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_endpoint",
        "provider": "neon",
        "description": "Delete a compute endpoint. Branch data is kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.restart_endpoint",
        "provider": "neon",
        "description": "Restart a compute endpoint, dropping open connections.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "endpoint_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "endpoint_id": _ENDPOINT_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_snapshots",
        "provider": "neon",
        "description": "List manual and scheduled snapshots in a project.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_snapshot",
        "provider": "neon",
        "description": "Take a snapshot of a branch now or at a past LSN or time.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "lsn": {
                    "type": "string",
                    "description": "Snapshot at this LSN inside the restore window. Not with timestamp.",
                },
                "timestamp": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Snapshot at this time (RFC 3339) inside the restore window. Not with lsn.",
                },
                "name": {
                    "type": "string",
                    "description": "Display name for the snapshot.",
                },
                "expires_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Time (RFC 3339) to delete the snapshot automatically.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_snapshot",
        "provider": "neon",
        "description": "Rename a snapshot or change when it expires.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "snapshot_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "snapshot_id": {
                    **_SNAPSHOT_ID,
                    "description": "Snapshot id, from list_snapshots.",
                },
                "name": {
                    "type": "string",
                    "description": "New display name.",
                },
                "expires_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New expiry time (RFC 3339).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_snapshot",
        "provider": "neon",
        "description": "Delete a snapshot permanently.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "snapshot_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "snapshot_id": {
                    **_SNAPSHOT_ID,
                    "description": "Snapshot id, from list_snapshots.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.restore_snapshot",
        "provider": "neon",
        "description": "Restore a snapshot into a new branch, optionally replacing a target branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "snapshot_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "snapshot_id": {
                    **_SNAPSHOT_ID,
                    "description": "Snapshot id, from list_snapshots.",
                },
                "name": {
                    "type": "string",
                    "description": "Name for the restored branch.",
                },
                "target_branch_id": {
                    **_BRANCH_ID,
                    "description": "Branch to replace when finalizing, from list_branches.",
                },
                "finalize_restore": {
                    "type": "boolean",
                    "description": "Set true to move computes to the restored branch right away.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_backup_schedule",
        "provider": "neon",
        "description": "Get the automatic snapshot schedule for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_backup_schedule",
        "provider": "neon",
        "description": "Replace the automatic snapshot schedule for a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "schedule"],
            "properties": {
                "project_id": _PROJECT_ID,
                "branch_id": _BRANCH_ID,
                "schedule": {
                    "type": "array",
                    "description": "Full schedule to keep. An empty list turns scheduled snapshots off.",
                    "items": {
                        "type": "object",
                        "required": ["frequency"],
                        "properties": {
                            "frequency": {
                                "type": "string",
                                "enum": ["daily", "weekly", "monthly"],
                                "description": "How often to take a snapshot.",
                            },
                            "hour": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 23,
                                "description": "Hour of day (UTC) to take the snapshot.",
                            },
                            "day": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 31,
                                "description": "Day of week or month to take the snapshot.",
                            },
                            "month": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 12,
                                "description": "Month of year to take the snapshot.",
                            },
                            "retention_seconds": {
                                "type": "integer",
                                "minimum": 3600,
                                "maximum": 3024000,
                                "description": "Seconds to keep each scheduled snapshot (3600 to 3024000).",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_organization",
        "provider": "neon",
        "description": "Get an organization's name, plan and security settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {"org_id": _REQUIRED_ORG_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_org_members",
        "provider": "neon",
        "description": "List members of an organization with their roles.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "cursor": _CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Max members per page (1 to 500).",
                },
                "sort_by": {
                    "type": "string",
                    "enum": ["email", "role", "joined_at"],
                    "description": "Field to sort by. Defaults to joined_at.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_org_member",
        "provider": "neon",
        "description": "Get one organization member.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "member_id"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "member_id": _ORG_MEMBER_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_org_member",
        "provider": "neon",
        "description": "Change an organization member's role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "member_id", "role"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "member_id": _ORG_MEMBER_ID,
                "role": {**_ORG_ROLE, "description": "New org role for the member."},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.remove_org_member",
        "provider": "neon",
        "description": "Remove a member from an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "member_id"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "member_id": _ORG_MEMBER_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_org_invitations",
        "provider": "neon",
        "description": "List pending invitations to an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {"org_id": _REQUIRED_ORG_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_org_invitations",
        "provider": "neon",
        "description": "Email invitations to join an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "invitations"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "invitations": {
                    "type": "array",
                    "minItems": 1,
                    "description": "People to invite and the role each one gets.",
                    "items": {
                        "type": "object",
                        "required": ["email", "role"],
                        "properties": {
                            "email": {
                                "type": "string",
                                "format": "email",
                                "description": "Email address to send the invitation to.",
                            },
                            "role": {
                                **_ORG_ROLE,
                                "description": "Org role the person gets on accepting.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_org_api_keys",
        "provider": "neon",
        "description": "List organization API keys (metadata only, no secrets).",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {"org_id": _REQUIRED_ORG_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.revoke_org_api_key",
        "provider": "neon",
        "description": "Revoke an organization API key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "key_id"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "key_id": {
                    "type": "integer",
                    "x-enum-from": "neon.list_org_api_keys",
                    "x-enum-from-args": {"org_id": "$param:org_id"},
                    "x-enum-depends-on": ["org_id"],
                    "x-enum-value-path": "$.api_keys[*].id",
                    "x-enum-label-path": "$.api_keys[*].name",
                    "description": "API key id, from list_org_api_keys.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_spending_limit",
        "provider": "neon",
        "description": "Get the monthly spending limit on an organization, in cents.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {"org_id": _REQUIRED_ORG_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_spending_limit",
        "provider": "neon",
        "description": "Set the monthly spending limit on an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "spending_limit_cents"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "spending_limit_cents": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Monthly limit in US cents, at least 1. Use delete_spending_limit to remove it.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_spending_limit",
        "provider": "neon",
        "description": "Remove the spending limit from an organization so usage is uncapped.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {"org_id": _REQUIRED_ORG_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.transfer_projects",
        "provider": "neon",
        "description": "Move projects from one organization to another.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["source_org_id", "destination_org_id", "project_ids"],
            "properties": {
                "source_org_id": {
                    **_ORG_ID,
                    "description": "Org that owns the projects now, from list_user_organizations.",
                },
                "destination_org_id": {
                    **_ORG_ID,
                    "description": "Org that receives the projects, from list_user_organizations.",
                },
                "project_ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": _PROJECT_ID,
                    "description": "Project ids to move, from list_projects.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_org_vpc_endpoints",
        "provider": "neon",
        "description": "List VPC endpoints registered to an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {
                "org_id": _REQUIRED_ORG_ID,
                "region_id": {
                    **_REGION_ID,
                    "description": "Only list endpoints in this region, from list_regions. Omit for all.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_org_vpc_endpoint",
        "provider": "neon",
        "description": "Get a VPC endpoint's state and the projects restricted to it.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "region_id", "vpc_endpoint_id"],
            "properties": _ORG_VPC_ENDPOINT_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_org_vpc_endpoint",
        "provider": "neon",
        "description": "Register a VPC endpoint with an organization, or update its label.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "region_id", "vpc_endpoint_id", "label"],
            "properties": {
                **_ORG_VPC_ENDPOINT_PARAMS,
                "label": {
                    "type": "string",
                    "description": "Display label for the VPC endpoint.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_org_vpc_endpoint",
        "provider": "neon",
        "description": "Remove a VPC endpoint from an organization.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_id", "region_id", "vpc_endpoint_id"],
            "properties": _ORG_VPC_ENDPOINT_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_project_consumption",
        "provider": "neon",
        "description": "Get per-project usage metrics for an organization over a time range.",
        "parameter_schema": {
            "type": "object",
            "required": ["from", "to", "granularity", "org_id", "metrics"],
            "properties": {
                **_CONSUMPTION_WINDOW,
                "org_id": _REQUIRED_ORG_ID,
                "metrics": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": _V2_PROJECT_METRICS},
                    "description": "Usage metrics to return.",
                },
                "project_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": _PROJECT_ID,
                    "description": "Only these projects, from list_projects. Omit for all.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max projects per page (1 to 100).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_branch_consumption",
        "provider": "neon",
        "description": "Get per-branch usage metrics for projects over a time range.",
        "parameter_schema": {
            "type": "object",
            "required": [
                "from",
                "to",
                "granularity",
                "org_id",
                "metrics",
                "project_ids",
            ],
            "properties": {
                **_CONSUMPTION_WINDOW,
                "org_id": _REQUIRED_ORG_ID,
                "metrics": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": _V2_BRANCH_METRICS},
                    "description": "Usage metrics to return.",
                },
                "project_ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": _PROJECT_ID,
                    "description": "Projects whose branches to include, from list_projects.",
                },
                "branch_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Only these branch ids, from list_branches. Omit for all.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max branches per page (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_legacy_project_consumption",
        "provider": "neon",
        "description": "Get per-project usage on legacy Scale, Business and Enterprise plans.",
        "parameter_schema": {
            "type": "object",
            "required": ["from", "to", "granularity"],
            "properties": {
                **_CONSUMPTION_WINDOW,
                "org_id": {
                    **_ORG_ID,
                    "description": "Org to report on, from list_user_organizations.",
                },
                "metrics": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "active_time_seconds",
                            "compute_time_seconds",
                            "written_data_bytes",
                            "logical_size_bytes",
                            "logical_size_bytes_hour",
                        ],
                    },
                    "description": "Usage metrics to return. Defaults to active, compute and written data.",
                },
                "project_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": _PROJECT_ID,
                    "description": "Only these projects, from list_projects. Omit for all.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max projects per page (1 to 100).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_data_api",
        "provider": "neon",
        "description": "Get the Data API URL, status and settings for a database.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name"],
            "properties": _BRANCH_DB_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_data_api",
        "provider": "neon",
        "description": "Turn on the Neon Data API (REST over PostgREST) for a database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name"],
            "properties": {
                **_BRANCH_DB_PARAMS,
                "auth_provider": {
                    "type": "string",
                    "enum": ["neon_auth", "external"],
                    "description": "Who issues JWTs for API callers.",
                },
                "jwks_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "JWKS URL of the external auth provider.",
                },
                "provider_name": {
                    "type": "string",
                    "description": "External auth provider name, for example Clerk.",
                },
                "jwt_audience": {
                    "type": "string",
                    "description": "Expected aud claim in tokens.",
                },
                "add_default_grants": {
                    "type": "boolean",
                    "description": "Grant the authenticated role access to the public schema.",
                },
                "skip_auth_schema": {
                    "type": "boolean",
                    "description": "Set true to skip creating the auth schema helpers.",
                },
                "settings": _DATA_API_SETTINGS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_data_api",
        "provider": "neon",
        "description": "Change Data API settings for a database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name", "settings"],
            "properties": {**_BRANCH_DB_PARAMS, "settings": _DATA_API_SETTINGS},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_data_api",
        "provider": "neon",
        "description": "Turn off the Data API for a database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "database_name"],
            "properties": _BRANCH_DB_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_realtime",
        "provider": "neon",
        "description": "Get Realtime state, invocation URL and allowed origins for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.enable_realtime",
        "provider": "neon",
        "description": "Turn on Realtime for a branch, or update its allowed origins.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "allowed_origins": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Browser origins allowed to connect, for example https://app.example.com.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.disable_realtime",
        "provider": "neon",
        "description": "Turn off Realtime for a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.reveal_realtime_secret",
        "provider": "neon",
        "description": "Reveal the Realtime shared secret used to sign client tokens for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.rotate_realtime_secret",
        "provider": "neon",
        "description": "Rotate the Realtime shared secret. Tokens signed with the old one stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_log_fields",
        "provider": "neon",
        "description": "List log fields that can be filtered on for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_log_field_values",
        "provider": "neon",
        "description": "List distinct values of one log field on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "field_name"],
            "properties": {
                **_BRANCH_PARAMS,
                "field_name": {
                    "type": "string",
                    "x-enum-from": "neon.list_log_fields",
                    "x-enum-from-args": {
                        "project_id": "$param:project_id",
                        "branch_id": "$param:branch_id",
                    },
                    "x-enum-depends-on": ["project_id", "branch_id"],
                    "x-enum-value-path": "$.fields[*]",
                    "x-enum-label-path": "$.fields[*]",
                    "description": "Log field name, from list_log_fields.",
                },
                "since": _LOG_DURATION,
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Window start (RFC 3339). Not with since.",
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Window end (RFC 3339). Defaults to now.",
                },
                "source": _LOG_SOURCE,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max distinct values to return (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.query_logs",
        "provider": "neon",
        "description": "Search logs from functions, storage and computes on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "since": _LOG_DURATION,
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Window start (RFC 3339). Not with since. Defaults to one hour back.",
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Window end (RFC 3339). Defaults to now.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max records per page (1 to 1000).",
                },
                "cursor": {
                    "type": "string",
                    "description": "next_cursor from a prior query_logs response.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Timestamp order. Defaults to newest first.",
                },
                "source": _LOG_SOURCE,
                "service_name": {
                    "type": "string",
                    "description": "Exact OpenTelemetry service.name to match.",
                },
                "scope_name": {
                    "type": "string",
                    "description": "Exact OpenTelemetry instrumentation scope name to match.",
                },
                "minimum_severity": {
                    "type": "string",
                    "enum": ["trace", "debug", "info", "warn", "error", "fatal"],
                    "description": "Lowest severity to include.",
                },
                "severity_text": {
                    "type": "string",
                    "description": "Exact severity text to match.",
                },
                "body_contains": {
                    "type": "string",
                    "description": "Case-sensitive text the log message must contain.",
                },
                "trace_id": {
                    "type": "string",
                    "description": "OpenTelemetry trace id (32 hex digits) to match.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_ai_gateway",
        "provider": "neon",
        "description": "Get whether the AI Gateway is enabled on a branch and its base URL.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_credentials",
        "provider": "neon",
        "description": "List scoped service credentials on a branch (metadata only, no secrets).",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_credential",
        "provider": "neon",
        "description": "Issue a scoped branch credential for storage, functions or AI Gateway. Secrets withheld.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "scopes"],
            "properties": {
                **_BRANCH_PARAMS,
                "scopes": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 16,
                    "items": {
                        "type": "string",
                        "enum": [
                            "storage:read",
                            "storage:write",
                            "ai_gateway:invoke",
                            "functions:invoke",
                        ],
                    },
                    "description": "What the credential may do.",
                },
                "name": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Label to recognize the credential later.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.revoke_credential",
        "provider": "neon",
        "description": "Revoke a branch credential. Clients using it stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "token_id"],
            "properties": {**_BRANCH_PARAMS, "token_id": _CREDENTIAL_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.reveal_credential",
        "provider": "neon",
        "description": "Reveal the API token and S3 secret access key of a branch credential.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "token_id"],
            "properties": {**_BRANCH_PARAMS, "token_id": _CREDENTIAL_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.rotate_credential",
        "provider": "neon",
        "description": "Replace a branch credential's secrets. Old secrets stop working; use reveal_credential for new ones.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "token_id"],
            "properties": {**_BRANCH_PARAMS, "token_id": _CREDENTIAL_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_buckets",
        "provider": "neon",
        "description": "List object storage buckets on a branch, including inherited ones.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_bucket",
        "provider": "neon",
        "description": "Create an object storage bucket on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "name"],
            "properties": {
                **_BRANCH_PARAMS,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Bucket name, unique on the branch.",
                },
                "access_level": {
                    "type": "string",
                    "enum": ["private", "public_read"],
                    "description": "public_read lets anyone download objects. Defaults to private.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_bucket",
        "provider": "neon",
        "description": "Delete an object storage bucket from a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "bucket_name"],
            "properties": {**_BRANCH_PARAMS, "bucket_name": _BUCKET_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_bucket_objects",
        "provider": "neon",
        "description": "List objects and folders in a bucket on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "bucket_name"],
            "properties": {
                **_BRANCH_PARAMS,
                "bucket_name": _BUCKET_NAME,
                "prefix": {
                    "type": "string",
                    "description": "Only keys starting with this text, for example images/.",
                },
                "delimiter": {
                    "type": "string",
                    "description": "Group keys into folders at this character, usually /.",
                },
                "cursor": {
                    "type": "string",
                    "description": "next_cursor from a prior list_bucket_objects response.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max objects plus folders to return (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_bucket_object",
        "provider": "neon",
        "description": "Delete one object from a bucket on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "bucket_name", "object_key"],
            "properties": {
                **_BRANCH_PARAMS,
                "bucket_name": _BUCKET_NAME,
                "object_key": _OBJECT_KEY,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_bucket_objects_by_prefix",
        "provider": "neon",
        "description": "Delete every object under a folder prefix in a bucket on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "bucket_name", "prefix"],
            "properties": {
                **_BRANCH_PARAMS,
                "bucket_name": _BUCKET_NAME,
                "prefix": {
                    "type": "string",
                    "minLength": 2,
                    "pattern": "/$",
                    "description": "Folder prefix ending in /, for example uploads/2026/.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.presign_bucket_object",
        "provider": "neon",
        "description": "Get a short-lived signed URL to upload or download one object in a bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "project_id",
                "branch_id",
                "bucket_name",
                "object_key",
                "operation",
            ],
            "properties": {
                **_BRANCH_PARAMS,
                "bucket_name": _BUCKET_NAME,
                "object_key": _OBJECT_KEY,
                "operation": {
                    "type": "string",
                    "enum": ["upload", "download"],
                    "description": "upload returns a PUT URL; download returns a GET URL.",
                },
                "content_type": {
                    "type": "string",
                    "description": "Content-Type the upload must send, for example image/png.",
                },
                "expires_in_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 604800,
                    "description": "Seconds the URL stays valid. Defaults to 900.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_functions",
        "provider": "neon",
        "description": "List Neon Functions on a branch with slug, invocation URL and deployments, paginated.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "cursor": _CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max functions per page (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_function",
        "provider": "neon",
        "description": "Get a function's invocation URL and current and active deployments.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "slug"],
            "properties": {**_BRANCH_PARAMS, "slug": _FUNCTION_SLUG},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_function",
        "provider": "neon",
        "description": "Rename a function.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "slug", "name"],
            "properties": {
                **_BRANCH_PARAMS,
                "slug": _FUNCTION_SLUG,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New display name.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_function",
        "provider": "neon",
        "description": "Delete a function and its deployments from a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "slug"],
            "properties": {**_BRANCH_PARAMS, "slug": _FUNCTION_SLUG},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.deploy_function",
        "provider": "neon",
        "description": "Redeploy a function's current code with new environment variables or runtime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "slug"],
            "properties": {
                **_BRANCH_PARAMS,
                "slug": _FUNCTION_SLUG,
                "environment": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Variables to set. An empty value removes that variable.",
                },
                "runtime": {
                    "type": "string",
                    "enum": ["nodejs24"],
                    "description": "Runtime for the new deployment.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_triggers",
        "provider": "neon",
        "description": "List schedule and storage triggers for functions on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_trigger",
        "provider": "neon",
        "description": "Get one function trigger, including its next run time.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "trigger_id"],
            "properties": {**_BRANCH_PARAMS, "trigger_id": _TRIGGER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_trigger",
        "provider": "neon",
        "description": "Run a function on a cron schedule or after uploads to a bucket.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "type", "function_slug", "name"],
            "properties": {
                **_BRANCH_PARAMS,
                "type": _TRIGGER_TYPE,
                **_TRIGGER_FIELDS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_trigger",
        "provider": "neon",
        "description": "Change, enable or disable a function trigger. Its type cannot change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "trigger_id", "type"],
            "properties": {
                **_BRANCH_PARAMS,
                "trigger_id": _TRIGGER_ID,
                "type": {
                    **_TRIGGER_TYPE,
                    "description": "The trigger's current type, from get_trigger.",
                },
                **_TRIGGER_FIELDS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_trigger",
        "provider": "neon",
        "description": "Delete a function trigger.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "trigger_id"],
            "properties": {**_BRANCH_PARAMS, "trigger_id": _TRIGGER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_custom_domains",
        "provider": "neon",
        "description": "List custom domains on a branch with their DNS and certificate status.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "cursor": _CURSOR,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Max domains per page (1 to 1000).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.register_custom_domain",
        "provider": "neon",
        "description": "Point a domain you own at a function. Returns the CNAME target to set in DNS.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "domain", "function_slug"],
            "properties": {
                **_BRANCH_PARAMS,
                "domain": {
                    "type": "string",
                    "minLength": 3,
                    "maxLength": 254,
                    "description": "Domain to serve the function on, for example app.example.com.",
                },
                "function_slug": _FUNCTION_SLUG,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_custom_domain",
        "provider": "neon",
        "description": "Remove a custom domain from a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "domain"],
            "properties": {**_BRANCH_PARAMS, "domain": _CUSTOM_DOMAIN},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth",
        "provider": "neon",
        "description": "Get Neon Auth status, provider, JWKS URL and base URL for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.enable_neon_auth",
        "provider": "neon",
        "description": "Turn on Neon Auth for a branch. Creates the neon_auth schema in the database.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "auth_provider"],
            "properties": {
                **_BRANCH_PARAMS,
                "auth_provider": {
                    "type": "string",
                    "enum": ["better_auth", "mock"],
                    "description": "better_auth for real users; mock for local testing only.",
                },
                "database_name": {
                    **_DATABASE_NAME,
                    "description": "Database to hold auth data, from list_databases. Defaults to the main one.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.disable_neon_auth",
        "provider": "neon",
        "description": "Turn off Neon Auth for a branch, optionally deleting its user data.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "delete_data": {
                    "type": "boolean",
                    "description": "Also drop the neon_auth schema and all its tables.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_neon_auth_domains",
        "provider": "neon",
        "description": "List domains trusted for Neon Auth redirect URIs on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.add_neon_auth_domain",
        "provider": "neon",
        "description": "Trust a domain for Neon Auth redirect URIs on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "domain", "auth_provider"],
            "properties": {
                **_BRANCH_PARAMS,
                "domain": {
                    "type": "string",
                    "description": "Origin to trust, for example https://app.example.com.",
                },
                "auth_provider": _NEON_AUTH_PROVIDER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_neon_auth_domains",
        "provider": "neon",
        "description": "Stop trusting domains for Neon Auth redirect URIs on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "domains", "auth_provider"],
            "properties": {
                **_BRANCH_PARAMS,
                "domains": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Domains to remove, from list_neon_auth_domains.",
                },
                "auth_provider": _NEON_AUTH_PROVIDER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_neon_auth_user",
        "provider": "neon",
        "description": "Add a user to the Neon Auth directory of a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "email"],
            "properties": {
                **_BRANCH_PARAMS,
                "email": {
                    "type": "string",
                    "format": "email",
                    "maxLength": 256,
                    "description": "Email address the user signs in with.",
                },
                "name": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Display name for the user.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_neon_auth_user",
        "provider": "neon",
        "description": "Delete a user from the Neon Auth directory of a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "auth_user_id"],
            "properties": {**_BRANCH_PARAMS, "auth_user_id": _NEON_AUTH_USER_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_neon_auth_user_roles",
        "provider": "neon",
        "description": "Replace a Neon Auth user's roles, for example admin or user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "auth_user_id", "roles"],
            "properties": {
                **_BRANCH_PARAMS,
                "auth_user_id": _NEON_AUTH_USER_ID,
                "roles": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Roles to assign. user and admin are built in.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_neon_auth_oauth_providers",
        "provider": "neon",
        "description": "List social sign-in providers set up for Neon Auth on a branch. Secrets are withheld.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.add_neon_auth_oauth_provider",
        "provider": "neon",
        "description": "Set up a social sign-in provider such as Google or GitHub for Neon Auth.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "provider_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "provider_id": {
                    **_NEON_AUTH_OAUTH_PROVIDER_ID,
                    "description": "Sign-in provider to add.",
                },
                **_NEON_AUTH_OAUTH_PROVIDER_FIELDS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_oauth_provider",
        "provider": "neon",
        "description": "Change the credentials of a Neon Auth social sign-in provider.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "provider_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "provider_id": _NEON_AUTH_OAUTH_PROVIDER_ID,
                **_NEON_AUTH_OAUTH_PROVIDER_FIELDS,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_neon_auth_oauth_provider",
        "provider": "neon",
        "description": "Remove a social sign-in provider from Neon Auth on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "provider_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "provider_id": _NEON_AUTH_OAUTH_PROVIDER_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_email_password",
        "provider": "neon",
        "description": "Get Neon Auth email and password sign-in settings for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_email_password",
        "provider": "neon",
        "description": "Change Neon Auth email and password sign-in settings for a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {**_BRANCH_PARAMS, **_NEON_AUTH_EMAIL_PASSWORD_FIELDS},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_email_provider",
        "provider": "neon",
        "description": "Get the email server Neon Auth sends mail through. The SMTP password is withheld.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_email_provider",
        "provider": "neon",
        "description": "Set the email server Neon Auth sends mail through: Neon's shared one or your SMTP.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "type"],
            "properties": {
                **_BRANCH_PARAMS,
                "type": {
                    "type": "string",
                    "enum": ["shared", "standard"],
                    "description": "shared uses Neon's mail server; standard uses your SMTP server.",
                },
                "host": {
                    "type": "string",
                    "description": "SMTP host name. Standard only.",
                },
                "port": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 65535,
                    "description": "SMTP port, usually 465 or 587. Standard only.",
                },
                "username": {
                    "type": "string",
                    "description": "SMTP user name. Standard only.",
                },
                "password": {
                    "type": "string",
                    "description": "SMTP password. Standard only.",
                },
                "sender_email": {
                    "type": "string",
                    "format": "email",
                    "description": "From address on auth emails.",
                },
                "sender_name": {
                    "type": "string",
                    "description": "Sender name shown on auth emails.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.test_neon_auth_email_provider",
        "provider": "neon",
        "description": "Send a test email through the saved Neon Auth email server.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "recipient_email"],
            "properties": {
                **_BRANCH_PARAMS,
                "recipient_email": {
                    "type": "string",
                    "format": "email",
                    "description": "Address to send the test email to.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_allow_localhost",
        "provider": "neon",
        "description": "Get whether Neon Auth accepts sign-in requests from localhost on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_neon_auth_allow_localhost",
        "provider": "neon",
        "description": "Allow or block Neon Auth sign-in requests from localhost on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "allow_localhost"],
            "properties": {
                **_BRANCH_PARAMS,
                "allow_localhost": {
                    "type": "boolean",
                    "description": "True for local development; false in production.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_plugins",
        "provider": "neon",
        "description": "Get every Neon Auth plugin and sign-in setting for a branch. Secrets are withheld.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_organization_plugin",
        "provider": "neon",
        "description": "Change the Neon Auth organization plugin, which lets app users form teams.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "enabled": {
                    "type": "boolean",
                    "description": "Turn the organization plugin on or off.",
                },
                "organization_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Max organizations one user can create or join.",
                },
                "membership_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Max members per organization.",
                },
                "creator_role": {
                    "type": "string",
                    "enum": ["owner", "admin"],
                    "description": "Role given to whoever creates an organization.",
                },
                "send_invitation_email": {
                    "type": "boolean",
                    "description": "Email invitees a link to accept.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_magic_link_plugin",
        "provider": "neon",
        "description": "Change the Neon Auth magic link (passwordless email) plugin on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "enabled": {
                    "type": "boolean",
                    "description": "Turn magic link sign-in on or off.",
                },
                "expires_in": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1440,
                    "description": "Minutes a link stays valid (5 to 1440).",
                },
                "disable_sign_up": {
                    "type": "boolean",
                    "description": "Stop new users from signing up by magic link.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_phone_number_plugin",
        "provider": "neon",
        "description": "Get the Neon Auth phone number sign-in plugin settings for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_phone_number_plugin",
        "provider": "neon",
        "description": "Change the Neon Auth phone number sign-in plugin on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "enabled": {
                    "type": "boolean",
                    "description": "Turn phone number sign-in on or off.",
                },
                "otp_expires_in": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 600,
                    "description": "Seconds a code stays valid (60 to 600).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_oauth_provider_plugin",
        "provider": "neon",
        "description": "Get the plugin that makes Neon Auth an OAuth server for your own clients.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_oauth_provider_plugin",
        "provider": "neon",
        "description": "Change the plugin that makes Neon Auth an OAuth server, including MCP settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "enabled": {
                    "type": "boolean",
                    "description": "Turn the OAuth server on or off.",
                },
                "login_page": {
                    "type": "string",
                    "format": "uri",
                    "description": "URL of your sign-in page for authorization requests.",
                },
                "consent_page": {
                    "type": "string",
                    "format": "uri",
                    "description": "URL of your consent page for authorization requests.",
                },
                "mcp": {
                    "type": "object",
                    "required": ["resource"],
                    "properties": {
                        "resource": {
                            "type": "string",
                            "format": "uri",
                            "description": "URL of the MCP server clients connect to.",
                        },
                        "dynamic_registration": {
                            "type": "boolean",
                            "description": "Let MCP clients register themselves.",
                        },
                        "client_id_metadata_documents": {
                            "type": "boolean",
                            "description": "Let MCP clients identify with a metadata document URL.",
                        },
                    },
                    "description": "MCP settings. Replaces the stored MCP settings.",
                },
                "resources": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"},
                    "description": "Protected resource URLs clients can link to. Replaces the list.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.list_neon_auth_oauth_clients",
        "provider": "neon",
        "description": "List OAuth clients registered with Neon Auth on a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.create_neon_auth_oauth_client",
        "provider": "neon",
        "description": "Register an OAuth client with Neon Auth. Get its secret with rotate_neon_auth_oauth_client_secret.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "project_id",
                "branch_id",
                "name",
                "type",
                "redirect_uris",
                "resources",
            ],
            "properties": {
                **_BRANCH_PARAMS,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Client name shown on the consent screen.",
                },
                "type": {
                    "type": "string",
                    "enum": ["confidential", "public"],
                    "description": "confidential for server apps with a secret; public for browser or mobile.",
                },
                "redirect_uris": {**_NEON_AUTH_REDIRECT_URIS, "minItems": 1},
                "resources": {**_NEON_AUTH_RESOURCES, "minItems": 1},
                "skip_consent": {
                    "type": "boolean",
                    "description": "Skip the consent prompt.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_oauth_client",
        "provider": "neon",
        "description": "Get one OAuth client registered with Neon Auth.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "client_id"],
            "properties": {**_BRANCH_PARAMS, "client_id": _NEON_AUTH_CLIENT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.update_neon_auth_oauth_client",
        "provider": "neon",
        "description": "Change, disable or re-enable an OAuth client registered with Neon Auth.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "client_id"],
            "properties": {
                **_BRANCH_PARAMS,
                "client_id": _NEON_AUTH_CLIENT_ID,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Client name shown on the consent screen.",
                },
                "redirect_uris": _NEON_AUTH_REDIRECT_URIS,
                "resources": _NEON_AUTH_RESOURCES,
                "skip_consent": {
                    "type": "boolean",
                    "description": "Skip the consent prompt.",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "True blocks the client from signing in.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.delete_neon_auth_oauth_client",
        "provider": "neon",
        "description": "Delete an OAuth client registered with Neon Auth.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "client_id"],
            "properties": {**_BRANCH_PARAMS, "client_id": _NEON_AUTH_CLIENT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.rotate_neon_auth_oauth_client_secret",
        "provider": "neon",
        "description": "Issue and return a new secret for a Neon Auth OAuth client. The old one stops working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "client_id"],
            "properties": {**_BRANCH_PARAMS, "client_id": _NEON_AUTH_CLIENT_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.get_neon_auth_webhooks",
        "provider": "neon",
        "description": "Get the Neon Auth webhook URL and events for a branch.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id"],
            "properties": _BRANCH_PARAMS,
        },
        "required_scopes": [],
    },
    {
        "capability_id": "neon.set_neon_auth_webhooks",
        "provider": "neon",
        "description": "Set the URL and events Neon Auth sends webhooks for on a branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "branch_id", "enabled"],
            "properties": {
                **_BRANCH_PARAMS,
                "enabled": {
                    "type": "boolean",
                    "description": "Turn webhooks on or off.",
                },
                "webhook_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS URL that receives event payloads.",
                },
                "enabled_events": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "user.before_create",
                            "user.created",
                            "send.otp",
                            "send.magic_link",
                            "organization.invitation.created",
                            "organization.invitation.accepted",
                            "phone_number.verified",
                        ],
                    },
                    "description": "Events to send.",
                },
                "timeout_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Seconds to wait for your endpoint (1 to 10). Defaults to 5.",
                },
            },
        },
        "required_scopes": [],
    },
]
