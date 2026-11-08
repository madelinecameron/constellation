"""Doppler capability declarations.

Doppler is FlowAPIKey — the credential is a workplace-scoped service-account
token (``dp.sa.*``), personal token (``dp.pt.*``) or service token
(``dp.st.*``). ``required_scopes`` / ``scope_options`` are intentionally
empty for API-key flows; capability-level deny is the permissioning lever.

Capabilities that create, change or delete anything carry
``"destructive": True``. ``update_secrets`` is a bulk upsert (``null``
deletes) and is destructive too.

The ``x-enum-*`` resolver hints chain ``project`` and ``config`` parameters
to their list-source capabilities so the frontend can populate dropdowns.
"""

_PROJECT_PROP = {
    "type": "string",
    "description": "Project slug (the name shown in the Doppler UI)",
    "x-enum-from": "doppler.list_projects",
    "x-enum-value-path": "$.projects[*].slug",
    "x-enum-label-path": "$.projects[*].name",
}

_CONFIG_PROP = {
    "type": "string",
    "description": "Config name (environment or branch config) within the project",
    "x-enum-from": "doppler.list_configs",
    "x-enum-from-args": {"project": "$param:project"},
    "x-enum-depends-on": ["project"],
    "x-enum-value-path": "$.configs[*].name",
    "x-enum-label-path": "$.configs[*].name",
}


CAPABILITIES = [
    # --- Workplace / verify ---
    {
        "capability_id": "doppler.list_workplace",
        "provider": "doppler",
        "description": "Workplace metadata (name, slug, billing email). Used for verify and to surface workplace context in responses.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    # --- Projects ---
    {
        "capability_id": "doppler.list_projects",
        "provider": "doppler",
        "description": "List projects in the workplace. Resolver source for project parameters.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only projects with every listed tag slug. Get slugs from list_tags.",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Page number",
                },
                "per_page": {
                    "type": "integer",
                    "description": "Items per page",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "doppler.get_project",
        "provider": "doppler",
        "description": "Get detail on a single project.",
        "parameter_schema": {
            "type": "object",
            "properties": {"project": _PROJECT_PROP},
            "required": ["project"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.create_project",
        "provider": "doppler",
        "destructive": True,
        "description": "Create a new project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "pattern": "^[a-z0-9-_]+$",
                    "description": "Project slug (lowercase, alphanumeric, dashes/underscores)",
                },
                "description": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Optional project description",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.delete_project",
        "provider": "doppler",
        "destructive": True,
        "description": "Permanently delete a project (and all its configs and secrets). Destructive;",
        "parameter_schema": {
            "type": "object",
            "properties": {"project": _PROJECT_PROP},
            "required": ["project"],
        },
        "required_scopes": [],
    },
    # --- Configs ---
    {
        "capability_id": "doppler.list_configs",
        "provider": "doppler",
        "description": "Configs (environments / branches) within a project. Resolver source for config parameters.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "environment": {
                    "type": "string",
                    "description": "Filter to a single environment slug",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Page number",
                },
                "per_page": {
                    "type": "integer",
                    "description": "Items per page",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
            },
            "required": ["project"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.get_config",
        "provider": "doppler",
        "description": "Get detail on a single config.",
        "parameter_schema": {
            "type": "object",
            "properties": {"project": _PROJECT_PROP, "config": _CONFIG_PROP},
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.create_config",
        "provider": "doppler",
        "destructive": True,
        "description": "Create a branch config (a child of a root environment).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "environment": {
                    "type": "string",
                    "description": "Parent environment slug (e.g. prd, stg)",
                },
                "name": {
                    "type": "string",
                    "description": "New branch config name (Doppler prefixes with environment)",
                },
            },
            "required": ["project", "environment", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.clone_config",
        "provider": "doppler",
        "destructive": True,
        "description": "Clone an existing config (copy all its secrets to a new config).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "name": {
                    "type": "string",
                    "description": "Name for the cloned config",
                },
            },
            "required": ["project", "config", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.delete_config",
        "provider": "doppler",
        "destructive": True,
        "description": "Delete a config and its secrets. Destructive;",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
            },
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
    # --- Secrets ---
    {
        "capability_id": "doppler.list_secret_names",
        "provider": "doppler",
        "description": "Names only (no values) of secrets in a config. Use this when surfacing keys to an agent that should not see values.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "include_dynamic_secrets": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also include dynamic secrets",
                },
                "include_managed_secrets": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include Doppler managed names such as DOPPLER_CONFIG",
                },
            },
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.list_secrets",
        "provider": "doppler",
        "description": "Full secrets (keys + computed values) in a config. High-sensitivity capability — returns secret material by design.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "include_dynamic_secrets": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also include dynamic secrets",
                },
                "include_managed_secrets": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include Doppler managed values such as DOPPLER_CONFIG",
                },
                "dynamic_secrets_ttl_sec": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Lease lifetime in seconds for dynamic secrets. Defaults to 1800.",
                },
                "secrets": {
                    "type": "array",
                    "description": "Only include these secret names. Get them from list_secret_names.",
                    "items": {"type": "string"},
                },
            },
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.get_secret",
        "provider": "doppler",
        "description": "Read a single secret value. High-sensitivity capability — returns secret material by design.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "name": {
                    "type": "string",
                    "description": "Secret key name",
                    "x-enum-from": "doppler.list_secret_names",
                    "x-enum-from-args": {
                        "project": "$param:project",
                        "config": "$param:config",
                    },
                    "x-enum-depends-on": ["project", "config"],
                    "x-enum-value-path": "$.names[*]",
                    "x-enum-label-path": "$.names[*]",
                },
            },
            "required": ["project", "config", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.update_secrets",
        "provider": "doppler",
        "destructive": True,
        "description": "Bulk upsert / delete secrets in a config. Missing keys are untouched; set a key to null to delete it. Destructive (writes/deletes secrets);",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "secrets": {
                    "type": "object",
                    "description": "Map of KEY → value. Use null to delete a secret.",
                    "additionalProperties": {"type": ["string", "null"]},
                },
            },
            "required": ["project", "config", "secrets"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "doppler.list_secret_logs",
        "provider": "doppler",
        "description": "Audit log of secret reads/writes for a config.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": _PROJECT_PROP,
                "config": _CONFIG_PROP,
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 1,
                    "description": "Page number",
                },
                "per_page": {
                    "type": "integer",
                    "description": "Items per page",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
            },
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
    # --- Environments ---
    {
        "capability_id": "doppler.list_environments",
        "provider": "doppler",
        "description": "Top-level environments (prd / stg / dev) for a project.",
        "parameter_schema": {
            "type": "object",
            "properties": {"project": _PROJECT_PROP},
            "required": ["project"],
        },
        "required_scopes": [],
    },
    # --- Service tokens ---
    {
        "capability_id": "doppler.list_service_tokens",
        "provider": "doppler",
        "description": "List service tokens for a config (machine credentials). Token values are not returned by Doppler and the adapter scrubs any echoed key material defensively.",
        "parameter_schema": {
            "type": "object",
            "properties": {"project": _PROJECT_PROP, "config": _CONFIG_PROP},
            "required": ["project", "config"],
        },
        "required_scopes": [],
    },
]


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: list | None = None,
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "doppler",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str, **extra) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _str_list(description: str) -> dict:
    return {"type": "array", "description": description, "items": {"type": "string"}}


_PAGE = {"type": "integer", "minimum": 1, "default": 1, "description": "Page number"}
_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Items per page",
}

_ENVIRONMENT_PROP = {
    "type": "string",
    "description": "Environment slug in the project. Pick from list_environments.",
    "x-enum-from": "doppler.list_environments",
    "x-enum-from-args": {"project": "$param:project"},
    "x-enum-depends-on": ["project"],
    "x-enum-value-path": "$.environments[*].id",
    "x-enum-label-path": "$.environments[*].name",
}

_ENVIRONMENTS_PROP = _str_list(
    "Environment slugs to grant access to. Get them from list_environments."
)

_MEMBER_TYPE_PROP = {
    "type": "string",
    "enum": ["workplace_user", "group", "invite", "service_account"],
    "description": "Kind of member being referenced",
}

_MEMBER_SLUG_PROP = _str(
    "Member slug. Get it from list_users, list_groups, list_invites or list_service_accounts."
)

_PROJECT_ROLE_PROP = {
    "type": "string",
    "description": "Project role identifier. Pick from list_project_roles.",
    "x-enum-from": "doppler.list_project_roles",
    "x-enum-value-path": "$.roles[*].identifier",
    "x-enum-label-path": "$.roles[*].name",
}

_WORKPLACE_ROLE_PROP = {
    "type": "string",
    "description": "Workplace role identifier. Pick from list_workplace_roles.",
    "x-enum-from": "doppler.list_workplace_roles",
    "x-enum-value-path": "$.roles[*].identifier",
    "x-enum-label-path": "$.roles[*].name",
}

_TAG_PROP = {
    "type": "string",
    "description": "Tag slug. Pick from list_tags.",
    "x-enum-from": "doppler.list_tags",
    "x-enum-value-path": "$.tags[*].slug",
    "x-enum-label-path": "$.tags[*].name",
}

_TAG_COLOR_PROP = {
    "type": "string",
    "enum": ["gray", "purple", "blue", "green", "yellow", "orange", "red", "pink"],
    "description": "Tag color shown in the Doppler dashboard",
}

_GROUP_PROP = {
    "type": "string",
    "description": "Group slug. Pick from list_groups.",
    "x-enum-from": "doppler.list_groups",
    "x-enum-value-path": "$.groups[*].slug",
    "x-enum-label-path": "$.groups[*].name",
}

_USER_PROP = {
    "type": "string",
    "description": "Workplace user ID. Pick from list_users.",
    "x-enum-from": "doppler.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].user.email",
}

_SERVICE_ACCOUNT_PROP = {
    "type": "string",
    "description": "Service account slug. Pick from list_service_accounts.",
    "x-enum-from": "doppler.list_service_accounts",
    "x-enum-value-path": "$.service_accounts[*].slug",
    "x-enum-label-path": "$.service_accounts[*].name",
}

_API_TOKEN_PROP = {
    "type": "string",
    "description": "API token slug. Pick from list_service_account_tokens.",
    "x-enum-from": "doppler.list_service_account_tokens",
    "x-enum-from-args": {"service_account": "$param:service_account"},
    "x-enum-depends-on": ["service_account"],
    "x-enum-value-path": "$.api_tokens[*].slug",
    "x-enum-label-path": "$.api_tokens[*].name",
}

_IDENTITY_PROP = {
    "type": "string",
    "description": "Identity slug. Pick from list_service_account_identities.",
    "x-enum-from": "doppler.list_service_account_identities",
    "x-enum-from-args": {"service_account": "$param:service_account"},
    "x-enum-depends-on": ["service_account"],
    "x-enum-value-path": "$.identities[*].slug",
    "x-enum-label-path": "$.identities[*].name",
}

_SERVICE_TOKEN_PROP = {
    "type": "string",
    "description": "Service token slug. Pick from list_service_tokens.",
    "x-enum-from": "doppler.list_service_tokens",
    "x-enum-from-args": {"project": "$param:project", "config": "$param:config"},
    "x-enum-depends-on": ["project", "config"],
    "x-enum-value-path": "$.tokens[*].slug",
    "x-enum-label-path": "$.tokens[*].name",
}

_WEBHOOK_PROP = {
    "type": "string",
    "description": "Webhook slug in the project. Pick from list_webhooks.",
    "x-enum-from": "doppler.list_webhooks",
    "x-enum-from-args": {"project": "$param:project"},
    "x-enum-depends-on": ["project"],
    "x-enum-value-path": "$.webhooks[*].slug",
    "x-enum-label-path": "$.webhooks[*].name",
}

_INTEGRATION_PROP = {
    "type": "string",
    "description": "Integration slug. Pick from list_integrations.",
    "x-enum-from": "doppler.list_integrations",
    "x-enum-value-path": "$.integrations[*].slug",
    "x-enum-label-path": "$.integrations[*].name",
}

_SECRET_NAME_PROP = {
    "type": "string",
    "description": "Secret key name. Pick from list_secret_names.",
    "x-enum-from": "doppler.list_secret_names",
    "x-enum-from-args": {"project": "$param:project", "config": "$param:config"},
    "x-enum-depends-on": ["project", "config"],
    "x-enum-value-path": "$.names[*]",
    "x-enum-label-path": "$.names[*]",
}

_CONFIG_LOG_PROP = {
    "type": "string",
    "description": "Config log ID. Pick from list_secret_logs.",
    "x-enum-from": "doppler.list_secret_logs",
    "x-enum-from-args": {"project": "$param:project", "config": "$param:config"},
    "x-enum-depends-on": ["project", "config"],
    "x-enum-value-path": "$.logs[*].id",
    "x-enum-label-path": "$.logs[*].text",
}

_ACTIVITY_LOG_PROP = {
    "type": "string",
    "description": "Activity log ID. Pick from list_activity_logs.",
    "x-enum-from": "doppler.list_activity_logs",
    "x-enum-value-path": "$.logs[*].id",
    "x-enum-label-path": "$.logs[*].text",
}

_CHANGE_REQUEST_PROP = {
    "type": "string",
    "description": "Change request ID. Pick from list_change_requests.",
    "x-enum-from": "doppler.list_change_requests",
    "x-enum-value-path": "$.change_requests[*].id",
    "x-enum-label-path": "$.change_requests[*].title",
}

_UNIT_PROP = _str(
    "Change request unit ID. Get it from the units in get_change_request."
)

_POLICY_PROP = {
    "type": "string",
    "description": "Change request policy ID. Pick from list_change_request_policies.",
    "x-enum-from": "doppler.list_change_request_policies",
    "x-enum-value-path": "$.policies[*].id",
    "x-enum-label-path": "$.policies[*].name",
}

_ASSIGNED_PROP = {
    "type": "array",
    "description": "Reviewers to assign. Slugs come from list_users or list_service_accounts.",
    "items": {
        "type": "object",
        "properties": {
            "type": {"type": "string", "enum": ["WorkplaceUser", "ServiceAccount"]},
            "slug": {"type": "string"},
        },
        "required": ["type", "slug"],
    },
}

_UPDATE_ITEM = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "Secret name"},
        "value": {"type": "string", "description": "Proposed secret value"},
        "shouldDelete": {
            "type": "boolean",
            "description": "Delete the secret from the target config when applied",
        },
        "visType": {
            "type": "integer",
            "enum": [0, 1, 2],
            "description": "Visibility: 0 masked, 1 unmasked, 2 restricted",
        },
        "valueType": {
            "type": "object",
            "description": 'Value type, for example {"type": "string"}',
        },
        "generationSettings": {
            "type": "object",
            "description": "Settings for a generated secret value",
        },
        "originalSecretUpdateName": {
            "type": "string",
            "description": "Name of the update this one replaces, when renaming",
        },
    },
    "required": ["name"],
}

_UNIT_TARGET = {
    "type": "object",
    "description": "Project and config the unit changes",
    "properties": {
        "project": {"type": "string", "description": "Project slug from list_projects"},
        "config": {"type": "string", "description": "Config name from list_configs"},
    },
    "required": ["project", "config"],
}

_UNIT_STATUS = {"type": "string", "enum": ["draft", "open"], "default": "open"}

_UNITS_PROP = {
    "type": "array",
    "description": "Units of change, each targeting one project config with secret updates.",
    "items": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["create"], "default": "create"},
            "id": {"type": "string"},
            "target": _UNIT_TARGET,
            "status": _UNIT_STATUS,
            "updates": {"type": "array", "items": _UPDATE_ITEM},
        },
        "required": ["action", "target", "updates"],
    },
}

_UNIT_EDITS_PROP = {
    "type": "array",
    "description": "Units to add or edit. Unit IDs come from get_change_request.",
    "items": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["create", "update"]},
            "id": {
                "type": "string",
                "description": "Unit ID to edit, from get_change_request",
            },
            "target": _UNIT_TARGET,
            "status": _UNIT_STATUS,
            "updates": {
                "type": "array",
                "items": {
                    **_UPDATE_ITEM,
                    "properties": {
                        "action": {"type": "string", "enum": ["upsert", "delete"]},
                        **_UPDATE_ITEM["properties"],
                    },
                },
            },
        },
        "required": ["action", "updates"],
    },
}

_PERMISSIONS_PROP = _str_list(
    "Permission identifiers. Get valid values from the matching list_*_permissions."
)

_WEBHOOK_AUTH_PROP = {
    "type": "object",
    "description": "Auth Doppler sends with each webhook call. Type is None, Bearer or Basic.",
    "properties": {
        "type": {"type": "string", "enum": ["None", "Bearer", "Basic"]},
        "token": {"type": "string"},
        "username": {"type": "string"},
        "password": {"type": "string"},
    },
}

_OIDC_PROP = {
    "type": "object",
    "description": "OIDC settings: discovery_url, claims_type (exact or wildcard) and claims (aud, sub).",
    "properties": {
        "discovery_url": {"type": "string"},
        "claims_type": {"type": "string", "enum": ["exact", "wildcard"]},
        "claims": {
            "type": "object",
            "properties": {
                "aud": {"type": "array", "items": {"type": "string"}},
                "sub": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    "required": ["discovery_url", "claims_type", "claims"],
}

_POLICY_PROPS = {
    "name": _str("Policy name"),
    "description": _str("Optional policy description"),
    "rules": {
        "type": "array",
        "description": "Rules such as RequiredReviewer (with count and subjects) or DisallowSelfReview.",
        "items": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["RequiredReviewer", "DisallowSelfReview"],
                },
                "count": {"type": "integer", "minimum": 1},
                "subjects": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["type"],
        },
    },
    "targets": {
        "type": "object",
        "description": "Where the policy applies: allProjects, or projects keyed by project slug.",
        "properties": {
            "allProjects": {"type": "boolean"},
            "projects": {"type": "object"},
        },
    },
}

_PC = {"project": _PROJECT_PROP, "config": _CONFIG_PROP}

CAPABILITIES += [
    # --- Workplace & auth ---
    _cap(
        "doppler.update_workplace",
        "Update workplace name, billing email or security email.",
        {
            "name": _str("New workplace name"),
            "billing_email": _str("Email address that receives billing notices"),
            "security_email": _str("Email address that receives security notices"),
        },
        destructive=True,
    ),
    _cap(
        "doppler.get_me",
        "Details about the token the connector is using (type, workplace, preview).",
        {},
    ),
    _cap(
        "doppler.revoke_token",
        "Revoke a Doppler auth token so it can no longer be used. Irreversible.",
        {"token": _str("Full token value to revoke, as issued by Doppler")},
        ["token"],
        destructive=True,
    ),
    _cap(
        "doppler.list_activity_logs",
        "Workplace activity log (project, environment and config changes).",
        {"page": _PAGE, "per_page": _PER_PAGE},
    ),
    _cap(
        "doppler.get_activity_log",
        "Get one workplace activity log entry.",
        {"log": _ACTIVITY_LOG_PROP},
        ["log"],
    ),
    # --- Projects ---
    _cap(
        "doppler.update_project",
        "Rename a project or change its description.",
        {
            "project": _PROJECT_PROP,
            "name": _str("New project name"),
            "description": _str("New project description"),
        },
        ["project", "name"],
        destructive=True,
    ),
    _cap(
        "doppler.list_project_members",
        "Users, groups, invites and service accounts with access to a project.",
        {"project": _PROJECT_PROP, "page": _PAGE, "per_page": _PER_PAGE},
        ["project"],
    ),
    _cap(
        "doppler.get_project_member",
        "Get one project member with its role and environment access.",
        {
            "project": _PROJECT_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
        },
        ["project", "member_type", "member_slug"],
    ),
    _cap(
        "doppler.add_project_member",
        "Grant a user, group, invite or service account access to a project.",
        {
            "project": _PROJECT_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
            "role": _PROJECT_ROLE_PROP,
            "environments": _ENVIRONMENTS_PROP,
        },
        ["project", "member_type", "member_slug"],
        destructive=True,
    ),
    _cap(
        "doppler.update_project_member",
        "Change a project member's role or environment access.",
        {
            "project": _PROJECT_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
            "role": _PROJECT_ROLE_PROP,
            "environments": _ENVIRONMENTS_PROP,
        },
        ["project", "member_type", "member_slug"],
        destructive=True,
    ),
    _cap(
        "doppler.remove_project_member",
        "Remove a member's access to a project.",
        {
            "project": _PROJECT_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
        },
        ["project", "member_type", "member_slug"],
        destructive=True,
    ),
    # --- Project roles ---
    _cap("doppler.list_project_roles", "Built-in and custom project roles.", {}),
    _cap(
        "doppler.list_project_permissions",
        "Permission identifiers that can be granted to a project role.",
        {},
    ),
    _cap(
        "doppler.get_project_role",
        "Get one project role and its permissions.",
        {"role": _PROJECT_ROLE_PROP},
        ["role"],
    ),
    _cap(
        "doppler.create_project_role",
        "Create a custom project role from a set of permissions. Returns the role identifier.",
        {"name": _str("Role name"), "permissions": _PERMISSIONS_PROP},
        ["name", "permissions"],
        destructive=True,
    ),
    _cap(
        "doppler.update_project_role",
        "Rename a custom project role or replace its permissions.",
        {
            "role": _PROJECT_ROLE_PROP,
            "name": _str("New role name"),
            "permissions": _PERMISSIONS_PROP,
        },
        ["role"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_project_role",
        "Delete a custom project role. Members using it lose the access it granted.",
        {"role": _PROJECT_ROLE_PROP},
        ["role"],
        destructive=True,
    ),
    # --- Tags ---
    _cap(
        "doppler.list_project_tags",
        "Tags assigned to a project.",
        {"project": _PROJECT_PROP},
        ["project"],
    ),
    _cap(
        "doppler.assign_project_tag",
        "Assign an existing workplace tag to a project.",
        {"project": _PROJECT_PROP, "tag": _TAG_PROP},
        ["project", "tag"],
        destructive=True,
    ),
    _cap(
        "doppler.unassign_project_tag",
        "Remove a tag from a project.",
        {"project": _PROJECT_PROP, "tag": _TAG_PROP},
        ["project", "tag"],
        destructive=True,
    ),
    _cap("doppler.list_tags", "Tags defined in the workplace.", {}),
    _cap(
        "doppler.get_tag",
        "Get a workplace tag's name and color.",
        {"tag": _TAG_PROP},
        ["tag"],
    ),
    _cap(
        "doppler.create_tag",
        "Create a workplace tag for grouping projects.",
        {
            "name": _str("Tag name, 1 to 32 characters, unique in the workplace"),
            "color": _TAG_COLOR_PROP,
            "slug": _str(
                "Optional slug: lowercase letters, numbers and underscores",
                pattern="^[a-z0-9_]{1,32}$",
            ),
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "doppler.update_tag",
        "Rename a workplace tag or change its color.",
        {"tag": _TAG_PROP, "name": _str("New tag name"), "color": _TAG_COLOR_PROP},
        ["tag"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_tag",
        "Delete a workplace tag and remove it from all projects.",
        {"tag": _TAG_PROP},
        ["tag"],
        destructive=True,
    ),
    # --- Environments ---
    _cap(
        "doppler.get_environment",
        "Get one environment in a project.",
        {"project": _PROJECT_PROP, "environment": _ENVIRONMENT_PROP},
        ["project", "environment"],
    ),
    _cap(
        "doppler.create_environment",
        "Create an environment (and its root config) in a project.",
        {
            "project": _PROJECT_PROP,
            "name": _str("Environment display name, e.g. QA"),
            "slug": _str("Environment slug, e.g. qa"),
            "personal_configs": _bool("Enable personal configs for this environment"),
        },
        ["project", "name", "slug"],
        destructive=True,
    ),
    _cap(
        "doppler.update_environment",
        "Rename an environment, change its slug, or toggle personal configs.",
        {
            "project": _PROJECT_PROP,
            "environment": _ENVIRONMENT_PROP,
            "name": _str("New display name"),
            "slug": _str("New environment slug"),
            "personal_configs": _bool("Enable personal configs for this environment"),
        },
        ["project", "environment"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_environment",
        "Delete an environment with all its configs and secrets. Irreversible.",
        {"project": _PROJECT_PROP, "environment": _ENVIRONMENT_PROP},
        ["project", "environment"],
        destructive=True,
    ),
    # --- Configs ---
    _cap(
        "doppler.update_config",
        "Rename a branch config.",
        {**_PC, "name": _str("New config name, including the environment prefix")},
        ["project", "config", "name"],
        destructive=True,
    ),
    _cap(
        "doppler.lock_config",
        "Lock a config so it cannot be renamed or deleted.",
        _PC,
        ["project", "config"],
        destructive=True,
    ),
    _cap(
        "doppler.unlock_config",
        "Unlock a config so it can be renamed or deleted.",
        _PC,
        ["project", "config"],
        destructive=True,
    ),
    _cap(
        "doppler.set_config_inheritable",
        "Allow or stop other configs inheriting secrets from this config.",
        {**_PC, "inheritable": _bool("True to make the config inheritable")},
        ["project", "config", "inheritable"],
        destructive=True,
    ),
    _cap(
        "doppler.set_config_inherits",
        "Replace the list of configs this config inherits secrets from.",
        {
            **_PC,
            "inherits": {
                "type": "array",
                "description": "Configs to inherit from as project and config pairs. Empty clears it.",
                "items": {
                    "type": "object",
                    "properties": {
                        "project": {"type": "string"},
                        "config": {"type": "string"},
                    },
                    "required": ["project", "config"],
                },
            },
        },
        ["project", "config", "inherits"],
        destructive=True,
    ),
    _cap(
        "doppler.list_trusted_ips",
        "IP addresses and CIDR ranges allowed to read a config.",
        _PC,
        ["project", "config"],
    ),
    _cap(
        "doppler.add_trusted_ip",
        "Add an IP address or CIDR range to a config's trusted list.",
        {**_PC, "ip": _str("IP address or CIDR range, e.g. 203.0.113.0/24")},
        ["project", "config", "ip"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_trusted_ip",
        "Remove an IP address or CIDR range from a config's trusted list.",
        {
            **_PC,
            "ip": _str("IP address or CIDR range. Pick from list_trusted_ips."),
        },
        ["project", "config", "ip"],
        destructive=True,
    ),
    _cap(
        "doppler.get_config_log",
        "Get one config change log entry with the names of the secrets it changed. Values are omitted.",
        {**_PC, "log": _CONFIG_LOG_PROP},
        ["project", "config", "log"],
    ),
    _cap(
        "doppler.rollback_config_log",
        "Roll a config's secrets back to the state before a logged change.",
        {**_PC, "log": _CONFIG_LOG_PROP},
        ["project", "config", "log"],
        destructive=True,
    ),
    # --- Secrets ---
    _cap(
        "doppler.delete_secret",
        "Delete one secret from a config.",
        {**_PC, "name": _SECRET_NAME_PROP},
        ["project", "config", "name"],
        destructive=True,
    ),
    _cap(
        "doppler.update_secret_note",
        "Set the note on a secret. The note applies in every environment of the project.",
        {
            "project": _PROJECT_PROP,
            "secret": _str("Secret key name. Get it from list_secret_names."),
            "note": _str("Note text. Use an empty string to clear it."),
        },
        ["project", "secret", "note"],
        destructive=True,
    ),
    _cap(
        "doppler.change_secrets",
        "Apply detailed secret changes: rename, set visibility, promote, converge or delete.",
        {
            **_PC,
            "changes": {
                "type": "array",
                "description": "One entry per secret. name is required; other fields are optional.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "originalName": {"type": ["string", "null"]},
                        "value": {"type": ["string", "null"]},
                        "originalValue": {"type": "string"},
                        "visibility": {
                            "type": "string",
                            "enum": ["masked", "unmasked", "restricted"],
                        },
                        "originalVisibility": {
                            "type": "string",
                            "enum": ["masked", "unmasked", "restricted"],
                        },
                        "valueType": {"type": "object"},
                        "originalValueType": {"type": "object"},
                        "shouldPromote": {"type": "boolean"},
                        "shouldDelete": {"type": "boolean"},
                        "shouldConverge": {"type": "boolean"},
                    },
                    "required": ["name"],
                },
            },
        },
        ["project", "config", "changes"],
        destructive=True,
    ),
    _cap(
        "doppler.download_secrets",
        "Download a config's secrets in a file format. Returns secret values by design.",
        {
            **_PC,
            "format": {
                "type": "string",
                "enum": [
                    "json",
                    "dotnet-json",
                    "env",
                    "yaml",
                    "docker",
                    "env-no-quotes",
                ],
                "default": "json",
                "description": "Output format",
            },
            "name_transformer": {
                "type": "string",
                "enum": [
                    "camel",
                    "upper-camel",
                    "lower-snake",
                    "tf-var",
                    "dotnet",
                    "dotnet-env",
                    "lower-kebab",
                ],
                "description": "Rewrite secret names into another casing",
            },
            "include_dynamic_secrets": _bool(
                "Issue leases and include dynamic secret values"
            ),
            "dynamic_secrets_ttl_sec": {
                "type": "integer",
                "minimum": 1,
                "description": "Lease lifetime in seconds for dynamic secrets. Defaults to 1800.",
            },
            "secrets": _str_list(
                "Only include these secret names. Get them from list_secret_names."
            ),
        },
        ["project", "config"],
    ),
    _cap(
        "doppler.share_secret",
        "Create a Doppler Share link for a plain text value. Returns the link and password.",
        {
            "secret": _str("Plain text value to share"),
            "expire_views": {
                "type": "integer",
                "minimum": -1,
                "maximum": 50,
                "description": "Views before the link expires, 1 to 50, or -1 for unlimited",
            },
            "expire_days": {
                "type": "integer",
                "minimum": 1,
                "maximum": 90,
                "description": "Days before the link expires, 1 to 90",
            },
        },
        ["secret"],
        destructive=True,
    ),
    _cap(
        "doppler.revoke_dynamic_secret_lease",
        "Revoke a dynamic secret lease so its issued credentials stop working.",
        {
            **_PC,
            "dynamic_secret": _str(
                "Dynamic secret name. Get it from list_secret_names."
            ),
            "lease": _str("Lease slug returned when the lease was issued"),
        },
        ["project", "config", "dynamic_secret", "lease"],
        destructive=True,
    ),
    # --- Service tokens ---
    _cap(
        "doppler.delete_service_token",
        "Revoke a config service token. Apps using it lose access.",
        {**_PC, "slug": _SERVICE_TOKEN_PROP},
        ["project", "config", "slug"],
        destructive=True,
    ),
    # --- Webhooks ---
    _cap(
        "doppler.list_webhooks",
        "Webhooks configured on a project. Signing secrets and auth credentials are removed.",
        {"project": _PROJECT_PROP},
        ["project"],
    ),
    _cap(
        "doppler.get_webhook",
        "Get one project webhook. Signing secret and auth credentials are removed.",
        {"project": _PROJECT_PROP, "webhook": _WEBHOOK_PROP},
        ["project", "webhook"],
    ),
    _cap(
        "doppler.create_webhook",
        "Add a webhook that fires when secrets in the project change.",
        {
            "project": _PROJECT_PROP,
            "url": _str("HTTPS URL Doppler will POST to", pattern="^https://"),
            "name": _str("Webhook name"),
            "secret": _str("Optional signing secret used to sign each request"),
            "authentication": _WEBHOOK_AUTH_PROP,
            "payload": _str("Optional custom JSON payload template"),
            "enable_configs": _str_list(
                "Config names to enable the webhook for. Get them from list_configs."
            ),
        },
        ["project", "url"],
        destructive=True,
    ),
    _cap(
        "doppler.update_webhook",
        "Change a webhook's URL, name, auth, payload or enabled configs.",
        {
            "project": _PROJECT_PROP,
            "webhook": _WEBHOOK_PROP,
            "url": _str("New HTTPS URL", pattern="^https://"),
            "name": _str("New webhook name"),
            "secret": _str("New signing secret"),
            "authentication": _WEBHOOK_AUTH_PROP,
            "payload": _str("New custom JSON payload template"),
            "enable_configs": _str_list(
                "Config names to enable the webhook for. Get them from list_configs."
            ),
            "disable_configs": _str_list(
                "Config names to disable the webhook for. Get them from list_configs."
            ),
        },
        ["project", "webhook"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_webhook",
        "Delete a project webhook. Doppler stops sending it change events.",
        {"project": _PROJECT_PROP, "webhook": _WEBHOOK_PROP},
        ["project", "webhook"],
        destructive=True,
    ),
    _cap(
        "doppler.enable_webhook",
        "Turn a project webhook on.",
        {"project": _PROJECT_PROP, "webhook": _WEBHOOK_PROP},
        ["project", "webhook"],
        destructive=True,
    ),
    _cap(
        "doppler.disable_webhook",
        "Turn a project webhook off without deleting it.",
        {"project": _PROJECT_PROP, "webhook": _WEBHOOK_PROP},
        ["project", "webhook"],
        destructive=True,
    ),
    # --- Integrations & syncs ---
    _cap(
        "doppler.list_integrations",
        "Third-party integrations in the workplace and their syncs. Stored credentials are removed.",
        {},
    ),
    _cap(
        "doppler.get_integration",
        "Get one integration. Stored credentials are removed.",
        {"integration": _INTEGRATION_PROP},
        ["integration"],
    ),
    _cap(
        "doppler.get_integration_options",
        "Destinations an integration can sync to, used to build create_sync data.",
        {"integration": _INTEGRATION_PROP},
        ["integration"],
    ),
    _cap(
        "doppler.create_integration",
        "Connect a third-party integration such as AWS, GCP or GitHub.",
        {
            "type": _str("Integration type, e.g. aws_secrets_manager or github"),
            "name": _str("Integration name"),
            "data": {
                "type": "object",
                "description": "Auth data for the integration, as documented for that type",
            },
        },
        ["type", "name"],
        destructive=True,
    ),
    _cap(
        "doppler.update_integration",
        "Rename an integration or replace its auth data.",
        {
            "integration": _INTEGRATION_PROP,
            "name": _str("New integration name"),
            "data": _str("New auth data for the integration, as a string"),
        },
        ["integration"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_integration",
        "Delete an integration and stop its syncs.",
        {"integration": _INTEGRATION_PROP},
        ["integration"],
        destructive=True,
    ),
    _cap(
        "doppler.list_integration_members",
        "Users, groups and service accounts that can use an integration.",
        {"integration": _INTEGRATION_PROP, "page": _PAGE, "per_page": _PER_PAGE},
        ["integration"],
    ),
    _cap(
        "doppler.get_integration_member",
        "Get one integration member and its role.",
        {
            "integration": _INTEGRATION_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
        },
        ["integration", "member_type", "member_slug"],
    ),
    _cap(
        "doppler.add_integration_member",
        "Give a user, group or service account access to an integration.",
        {
            "integration": _INTEGRATION_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
            "role": _str("Integration role identifier, e.g. viewer or admin"),
        },
        ["integration", "member_type", "member_slug", "role"],
        destructive=True,
    ),
    _cap(
        "doppler.update_integration_member",
        "Change an integration member's role.",
        {
            "integration": _INTEGRATION_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
            "role": _str("Integration role identifier, e.g. viewer or admin"),
        },
        ["integration", "member_type", "member_slug", "role"],
        destructive=True,
    ),
    _cap(
        "doppler.remove_integration_member",
        "Remove a member's access to an integration.",
        {
            "integration": _INTEGRATION_PROP,
            "member_type": _MEMBER_TYPE_PROP,
            "member_slug": _MEMBER_SLUG_PROP,
        },
        ["integration", "member_type", "member_slug"],
        destructive=True,
    ),
    _cap(
        "doppler.get_sync",
        "Get a sync's integration, destination settings and last sync status.",
        {**_PC, "sync": _str("Sync slug. Get it from the syncs in list_integrations.")},
        ["project", "config", "sync"],
    ),
    _cap(
        "doppler.create_sync",
        "Start syncing a config's secrets to an integration destination.",
        {
            **_PC,
            "integration": _INTEGRATION_PROP,
            "data": {
                "type": "object",
                "description": "Destination settings for the sync. See get_integration_options.",
            },
            "import_option": {
                "type": "string",
                "enum": ["none", "prefer_doppler", "prefer_integration"],
                "description": "Whether and how to import existing secrets from the destination",
            },
            "await_initial_sync": _bool(
                "Wait for the first sync to finish before returning"
            ),
        },
        ["project", "config", "integration", "data"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_sync",
        "Stop a secrets sync, optionally deleting synced data at the destination.",
        {
            **_PC,
            "sync": _str("Sync slug. Get it from the syncs in list_integrations."),
            "delete_from_target": _bool(
                "Also delete the synced secrets from the destination", default=False
            ),
        },
        ["project", "config", "sync"],
        destructive=True,
    ),
    # --- Users & invites ---
    _cap(
        "doppler.list_users",
        "Users in the workplace with their workplace role.",
        {
            "page": _PAGE,
            "email": _str("Only return the user with this email address"),
        },
    ),
    _cap(
        "doppler.get_user",
        "Get a workplace user's email, name and workplace role.",
        {"user": _USER_PROP},
        ["user"],
    ),
    _cap(
        "doppler.update_user",
        "Change a workplace user's workplace role.",
        {"user": _USER_PROP, "access": _WORKPLACE_ROLE_PROP},
        ["user", "access"],
        destructive=True,
    ),
    _cap(
        "doppler.list_invites",
        "Pending invites to the workplace.",
        {"page": _PAGE, "per_page": _PER_PAGE},
    ),
    # --- Groups ---
    _cap(
        "doppler.list_groups",
        "User groups in the workplace.",
        {"page": _PAGE, "per_page": _PER_PAGE},
    ),
    _cap(
        "doppler.get_group",
        "Get a group's name, default project role and membership details.",
        {"group": _GROUP_PROP},
        ["group"],
    ),
    _cap(
        "doppler.create_group",
        "Create a user group. It has no members or project access until you add them.",
        {"name": _str("Group name"), "default_project_role": _PROJECT_ROLE_PROP},
        ["name"],
        destructive=True,
    ),
    _cap(
        "doppler.update_group",
        "Rename a group or change its default project role.",
        {
            "group": _GROUP_PROP,
            "name": _str("New group name"),
            "default_project_role": _PROJECT_ROLE_PROP,
        },
        ["group"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_group",
        "Delete a group. Members lose access granted through it.",
        {"group": _GROUP_PROP},
        ["group"],
        destructive=True,
    ),
    _cap(
        "doppler.get_group_member",
        "Check whether a workplace user belongs to a group. Fails with not found if not.",
        {"group": _GROUP_PROP, "user": _USER_PROP},
        ["group", "user"],
    ),
    _cap(
        "doppler.add_group_member",
        "Add a workplace user to a group.",
        {"group": _GROUP_PROP, "user": _USER_PROP},
        ["group", "user"],
        destructive=True,
    ),
    _cap(
        "doppler.remove_group_member",
        "Remove a workplace user from a group.",
        {"group": _GROUP_PROP, "user": _USER_PROP},
        ["group", "user"],
        destructive=True,
    ),
    # --- Workplace roles ---
    _cap("doppler.list_workplace_roles", "Built-in and custom workplace roles.", {}),
    _cap(
        "doppler.list_workplace_permissions",
        "Permission identifiers that can be granted to a workplace role.",
        {},
    ),
    _cap(
        "doppler.get_workplace_role",
        "Get one workplace role and its permissions.",
        {"role": _WORKPLACE_ROLE_PROP},
        ["role"],
    ),
    _cap(
        "doppler.create_workplace_role",
        "Create a custom workplace role from a set of permissions. Returns the role identifier.",
        {"name": _str("Role name"), "permissions": _PERMISSIONS_PROP},
        ["name", "permissions"],
        destructive=True,
    ),
    _cap(
        "doppler.update_workplace_role",
        "Rename a custom workplace role or replace its permissions.",
        {
            "role": _WORKPLACE_ROLE_PROP,
            "name": _str("New role name"),
            "permissions": _PERMISSIONS_PROP,
        },
        ["role"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_workplace_role",
        "Delete a custom workplace role. Users holding it lose the access it granted.",
        {"role": _WORKPLACE_ROLE_PROP},
        ["role"],
        destructive=True,
    ),
    # --- Service accounts ---
    _cap(
        "doppler.list_service_accounts",
        "Service accounts in the workplace.",
        {"page": _PAGE, "per_page": _PER_PAGE},
    ),
    _cap(
        "doppler.get_service_account",
        "Get one service account and its workplace role.",
        {"service_account": _SERVICE_ACCOUNT_PROP},
        ["service_account"],
    ),
    _cap(
        "doppler.create_service_account",
        "Create a service account with a workplace role or inline permissions.",
        {
            "name": _str("Service account name"),
            "workplace_role": _WORKPLACE_ROLE_PROP,
            "permissions": _str_list(
                "Inline workplace permissions instead of a role. Get them from list_workplace_permissions."
            ),
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "doppler.update_service_account",
        "Rename a service account or change its workplace role or permissions.",
        {
            "service_account": _SERVICE_ACCOUNT_PROP,
            "name": _str("New service account name"),
            "workplace_role": _WORKPLACE_ROLE_PROP,
            "permissions": _str_list(
                "Inline workplace permissions instead of a role. Get them from list_workplace_permissions."
            ),
        },
        ["service_account"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_service_account",
        "Delete a service account and revoke all its tokens.",
        {"service_account": _SERVICE_ACCOUNT_PROP},
        ["service_account"],
        destructive=True,
    ),
    _cap(
        "doppler.list_service_account_tokens",
        "API tokens of a service account. Token values are never returned.",
        {
            "service_account": _SERVICE_ACCOUNT_PROP,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
        ["service_account"],
    ),
    _cap(
        "doppler.get_service_account_token",
        "Get one service account API token's metadata. The token value is never returned.",
        {"service_account": _SERVICE_ACCOUNT_PROP, "api_token": _API_TOKEN_PROP},
        ["service_account", "api_token"],
    ),
    _cap(
        "doppler.delete_service_account_token",
        "Revoke a service account API token.",
        {"service_account": _SERVICE_ACCOUNT_PROP, "api_token": _API_TOKEN_PROP},
        ["service_account", "api_token"],
        destructive=True,
    ),
    _cap(
        "doppler.list_service_account_identities",
        "OIDC identities that let workloads sign in as a service account.",
        {
            "service_account": _SERVICE_ACCOUNT_PROP,
            "page": _PAGE,
            "per_page": _PER_PAGE,
        },
        ["service_account"],
    ),
    _cap(
        "doppler.get_service_account_identity",
        "Get one OIDC identity of a service account.",
        {"service_account": _SERVICE_ACCOUNT_PROP, "identity": _IDENTITY_PROP},
        ["service_account", "identity"],
    ),
    _cap(
        "doppler.create_service_account_identity",
        "Add an OIDC identity so a workload can sign in as the service account.",
        {
            "service_account": _SERVICE_ACCOUNT_PROP,
            "name": _str("Identity name"),
            "oidc": _OIDC_PROP,
            "ttl_seconds": {
                "type": "integer",
                "minimum": 1,
                "description": "Lifetime in seconds of tokens issued to this identity",
            },
        },
        ["service_account", "name", "oidc", "ttl_seconds"],
        destructive=True,
    ),
    _cap(
        "doppler.update_service_account_identity",
        "Replace the settings of a service account OIDC identity.",
        {
            "service_account": _SERVICE_ACCOUNT_PROP,
            "identity": _IDENTITY_PROP,
            "name": _str("Identity name"),
            "oidc": _OIDC_PROP,
            "ttl_seconds": {
                "type": "integer",
                "minimum": 1,
                "description": "Lifetime in seconds of tokens issued to this identity",
            },
        },
        ["service_account", "identity", "name", "oidc", "ttl_seconds"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_service_account_identity",
        "Delete a service account OIDC identity. Workloads using it can no longer sign in.",
        {"service_account": _SERVICE_ACCOUNT_PROP, "identity": _IDENTITY_PROP},
        ["service_account", "identity"],
        destructive=True,
    ),
    # --- Change requests ---
    _cap(
        "doppler.list_change_requests",
        "Secret change requests in the workplace.",
        {
            "page": _PAGE,
            "per_page": _PER_PAGE,
            "status": {
                "type": "array",
                "description": "Only return requests in these states",
                "items": {"type": "string", "enum": ["open", "closed"]},
            },
            "title": _str("Only return requests whose title matches this text"),
        },
    ),
    _cap(
        "doppler.get_change_request",
        "Get one change request with its units. Set reveal to include secret values.",
        {
            "change_request": _CHANGE_REQUEST_PROP,
            "reveal": _bool("Include proposed secret values", default=False),
        },
        ["change_request"],
    ),
    _cap(
        "doppler.create_change_request",
        "Open a change request proposing secret updates for review.",
        {
            "title": _str("Change request title"),
            "description": _str("Optional description for reviewers"),
            "assigned": _ASSIGNED_PROP,
            "units": _UNITS_PROP,
        },
        ["title", "assigned", "units"],
        destructive=True,
    ),
    _cap(
        "doppler.update_change_request",
        "Edit a change request's title, description, reviewers or units.",
        {
            "change_request": _CHANGE_REQUEST_PROP,
            "title": _str("New title"),
            "description": _str("New description"),
            "assigned": _ASSIGNED_PROP,
            "units": _UNIT_EDITS_PROP,
        },
        ["change_request"],
        destructive=True,
    ),
    _cap(
        "doppler.close_change_request",
        "Close a change request without applying the remaining units.",
        {"change_request": _CHANGE_REQUEST_PROP},
        ["change_request"],
        destructive=True,
    ),
    _cap(
        "doppler.update_change_request_assignees",
        "Replace the reviewers assigned to a change request.",
        {"change_request": _CHANGE_REQUEST_PROP, "assigned": _ASSIGNED_PROP},
        ["change_request", "assigned"],
        destructive=True,
    ),
    _cap(
        "doppler.get_change_request_unit",
        "Get one unit of a change request. Set reveal to include secret values.",
        {
            "change_request": _CHANGE_REQUEST_PROP,
            "unit": _UNIT_PROP,
            "reveal": _bool("Include proposed secret values", default=False),
        },
        ["change_request", "unit"],
    ),
    _cap(
        "doppler.review_change_request_unit",
        "Approve one unit of a change request as the connector's identity.",
        {"change_request": _CHANGE_REQUEST_PROP, "unit": _UNIT_PROP},
        ["change_request", "unit"],
        destructive=True,
    ),
    _cap(
        "doppler.rescind_change_request_review",
        "Withdraw the connector identity's approval of a change request unit.",
        {"change_request": _CHANGE_REQUEST_PROP, "unit": _UNIT_PROP},
        ["change_request", "unit"],
        destructive=True,
    ),
    _cap(
        "doppler.update_change_request_unit_status",
        "Move a change request unit to draft, open or canceled.",
        {
            "change_request": _CHANGE_REQUEST_PROP,
            "unit": _UNIT_PROP,
            "status": {
                "type": "string",
                "enum": ["draft", "open", "canceled"],
                "description": "New status for the unit",
            },
        },
        ["change_request", "unit", "status"],
        destructive=True,
    ),
    _cap(
        "doppler.apply_change_request_unit",
        "Apply an approved change request unit, writing its secrets to the config.",
        {"change_request": _CHANGE_REQUEST_PROP, "unit": _UNIT_PROP},
        ["change_request", "unit"],
        destructive=True,
    ),
    # --- Change request policies ---
    _cap(
        "doppler.list_change_request_policies",
        "Policies that decide which configs need reviewed change requests.",
        {},
    ),
    _cap(
        "doppler.get_change_request_policy",
        "Get a change request policy's rules and the projects it targets.",
        {"policy": _POLICY_PROP},
        ["policy"],
    ),
    _cap(
        "doppler.create_change_request_policy",
        "Create a policy requiring reviews for secret changes on chosen configs.",
        _POLICY_PROPS,
        ["name", "rules", "targets"],
        destructive=True,
    ),
    _cap(
        "doppler.update_change_request_policy",
        "Replace a change request policy's name, rules and targets.",
        {"policy": _POLICY_PROP, **_POLICY_PROPS},
        ["policy", "name", "rules", "targets"],
        destructive=True,
    ),
    _cap(
        "doppler.delete_change_request_policy",
        "Delete a change request policy. Its targets no longer need review to change secrets.",
        {"policy": _POLICY_PROP},
        ["policy"],
        destructive=True,
    ),
]
