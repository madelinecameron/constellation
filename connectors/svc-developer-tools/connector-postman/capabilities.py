"""Postman capability declarations.

Auth: API key (PMAK-...) via ``X-Api-Key``. Scopes are derived from Postman's
role model — Postman does not expose granular OAuth-style scopes, so we use
human-readable role buckets (``read``, ``write``, ``admin``) that operators can
gate against on the permissioning layer.
"""


def _workspace_ref(description="Workspace ID from list_workspaces."):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "postman.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _collection_ref(description="Collection UID from list_collections."):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "postman.list_collections",
        "x-enum-value-path": "$.collections[*].uid",
        "x-enum-label-path": "$.collections[*].name",
    }


def _environment_ref(description="Environment UID from list_environments."):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "postman.list_environments",
        "x-enum-value-path": "$.environments[*].uid",
        "x-enum-label-path": "$.environments[*].name",
    }


def _mock_ref():
    return {
        "type": "string",
        "description": "Mock server UID from list_mocks.",
        "x-enum-from": "postman.list_mocks",
        "x-enum-value-path": "$.mocks[*].uid",
        "x-enum-label-path": "$.mocks[*].name",
    }


def _monitor_ref():
    return {
        "type": "string",
        "description": "Monitor UID from list_monitors.",
        "x-enum-from": "postman.list_monitors",
        "x-enum-value-path": "$.monitors[*].uid",
        "x-enum-label-path": "$.monitors[*].name",
    }


def _string(description, **extra):
    return {"type": "string", "description": description, **extra}


def _cursor():
    return _string("Pagination cursor. Pass meta.nextCursor from a prior response.")


def _limit(maximum=None):
    prop = {"type": "integer", "minimum": 1, "description": "Maximum rows to return."}
    if maximum:
        prop["maximum"] = maximum
    return prop


def _direction():
    return _string("Sort order by creation date.", enum=["asc", "desc"])


def _tags():
    return {
        "type": "array",
        "description": "Tag slugs to set (e.g. needs-review). Replaces all existing tags.",
        "items": {"type": "string"},
    }


def _variables(description):
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "required": ["key"],
            "properties": {
                "key": {"type": "string"},
                "value": {"type": "string"},
                "type": {"type": "string", "enum": ["default", "secret"]},
                "enabled": {"type": "boolean"},
                "description": {"type": "string"},
            },
        },
    }


def _item_view_props():
    return {
        "ids": {
            "type": "boolean",
            "description": "Return only properties that hold ID values.",
        },
        "uid": {
            "type": "boolean",
            "description": "Return all IDs in UID format (owner ID prefix).",
        },
        "populate": {
            "type": "boolean",
            "description": "Return all of the item's contents.",
        },
    }


def _cap(capability_id, description, properties, required, scope, destructive=False):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "postman",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_COLLECTION_ITEM_IDS = {
    "folder": _string("Folder ID from get_collection or get_collection_folder."),
    "request": _string("Request ID from get_collection or get_collection_request."),
    "response": _string("Response ID from get_collection or get_collection_response."),
}

_COMMENT_TAGS = {
    "type": "object",
    "description": "Users tagged in the body, keyed by @username with type and id.",
}


def _comment_caps(kind, label):
    prefix = "collection" if kind == "collection" else kind
    owner = {"collection_uid": _collection_ref()}
    required = ["collection_uid"]
    if kind != "collection":
        owner[f"{kind}_id"] = _COLLECTION_ITEM_IDS[kind]
        required.append(f"{kind}_id")
    comment_id = {
        "type": "integer",
        "description": f"Comment ID from list_{prefix}_comments.",
    }
    body = _string("Comment text. Use @username to tag a user.", minLength=1)
    return [
        _cap(
            f"postman.list_{prefix}_comments",
            f"Comment threads on a {label} with author, body, and thread ID.",
            dict(owner),
            list(required),
            "read",
        ),
        _cap(
            f"postman.create_{prefix}_comment",
            f"Comment on a {label}, or reply to a thread.",
            {
                **owner,
                "body": body,
                "thread_id": {
                    "type": "integer",
                    "description": "Thread ID from a prior comment to post a reply.",
                },
                "tags": _COMMENT_TAGS,
            },
            required + ["body"],
            "write",
            destructive=True,
        ),
        _cap(
            f"postman.update_{prefix}_comment",
            f"Edit a comment on a {label}.",
            {**owner, "comment_id": comment_id, "body": body, "tags": _COMMENT_TAGS},
            required + ["comment_id", "body"],
            "write",
            destructive=True,
        ),
        _cap(
            f"postman.delete_{prefix}_comment",
            f"Delete a comment on a {label}. Deleting a thread root deletes its replies.",
            {**owner, "comment_id": comment_id},
            required + ["comment_id"],
            "admin",
            destructive=True,
        ),
    ]


def _transfer_cap(kind):
    return _cap(
        f"postman.transfer_collection_{kind}s",
        f"Copy or move collection {kind}s to another collection, folder, or request.",
        {
            "ids": {
                "type": "array",
                "description": f"UIDs of the {kind}s to transfer, from get_collection.",
                "items": {"type": "string"},
                "minItems": 1,
            },
            "mode": _string(
                "Copy keeps the originals. Move removes them.", enum=["copy", "move"]
            ),
            "target_id": _string(
                "UID of the destination collection, folder, or request."
            ),
            "target_model": _string(
                "Destination type. Use request when transferring responses.",
                enum=["collection", "folder", "request"],
            ),
            "position": _string(
                "Placement in the destination (default end).",
                enum=["start", "end", "before", "after"],
            ),
            "position_id": _string("For before or after, the UID of the sibling item."),
            "position_model": _string(
                "For before or after, the sibling item type.",
                enum=["folder", "request", "response"],
            ),
        },
        ["ids", "mode", "target_id", "target_model"],
        "write",
        destructive=True,
    )


def _picker(capability, list_key, description, label="name", value="id", **extra):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": f"postman.{capability}",
        "x-enum-value-path": f"$.{list_key}[*].{value}",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
        **extra,
    }


_API_ID = _string("API ID from list_apis.")
_API_VERSION_ID = _string("API version ID from list_api_versions.")
_API_VERSION_FILTER = _string(
    "API version ID from list_api_versions. Required for API viewers."
)
_API_SCHEMA_ID = _string("Schema ID from get_api with include schemas.")
_API_SCHEMA_FILE = _string(
    "Schema file path from list_api_schema_files, e.g. index.json."
)
_API_COLLECTION_ID = _string("Collection ID from get_api with include collections.")
_SPEC_ID = _string("Spec ID from list_specs.")
_SPEC_FILE = _string("File path from list_spec_files, e.g. index.yaml.")
_SCIM_IDS = {
    "type": "boolean",
    "description": "Use SCIM user and group IDs instead of Postman IDs.",
}
_TEAM_ID = {
    "type": "integer",
    "description": "Team ID from list_teams.",
    "x-enum-from": "postman.list_teams",
    "x-enum-value-path": "$.teams[*].id",
    "x-enum-label-path": "$.teams[*].name",
}
_TEAM_ENTITIES = {
    "type": "array",
    "description": "Entities as {entityType, entityId}. Types: user, group, team, organization.",
    "items": {
        "type": "object",
        "required": ["entityType", "entityId"],
        "properties": {
            "entityType": {
                "type": "string",
                "enum": ["user", "group", "team", "organization"],
            },
            "entityId": {"type": ["integer", "string"]},
        },
    },
    "minItems": 1,
}
_SECRET_RESOLUTIONS = ["ACTIVE", "FALSE_POSITIVE", "REVOKED", "ACCEPTED_RISK"]
_SYSTEM_ENV_ID = _picker(
    "list_system_environments",
    "system_environments",
    "System environment ID from list_system_environments.",
)
_CATALOG_SERVICE_ID = _string("Catalog service ID from list_catalog_services.")
_ENVIRONMENT_UIDS = {
    "type": "array",
    "description": "Environment UIDs (ownerId-environmentId) from list_environments.",
    "items": {"type": "string"},
    "minItems": 1,
}
_CUSTOM_FUNCTION_ID = _picker(
    "list_custom_functions",
    "custom_functions",
    "Custom function ID from list_custom_functions.",
)
_GOVERNANCE_GROUP_ID = _picker(
    "list_governance_groups",
    "governance_groups",
    "Governance group ID from list_governance_groups.",
)
_RULESET_ID = _picker("list_rulesets", "rulesets", "Ruleset ID from list_rulesets.")
_INCLUDE_CONTENT = {
    "type": "boolean",
    "description": "Include the full content in the response.",
}
_COMPONENT_TYPES = ["OAS2", "OAS3", "OAS3_1"]
_COMPONENT_ID = _picker(
    "list_components", "components", "Component ID from list_components."
)
_COMPONENT_INCLUDE = _string(
    "Comma-separated extras: hasVersions, latestVersion, latestVersion.content."
)
_PACKAGE_ID = _picker("list_packages", "packages", "Package ID from list_packages.")
_SDK_LANGUAGES = [
    "typescript",
    "python",
    "go",
    "java",
    "csharp",
    "ruby",
    "php",
    "kotlin",
    "rust",
    "cli",
]
_SDK_ID = _string("SDK ID from list_sdks or create_sdk.")
_SDK_SOURCE = {
    "source_type": _string(
        "Whether the source is a collection or a spec.", enum=["collection", "spec"]
    ),
    "source_id": _string(
        "Collection UID from list_collections or spec ID from list_specs."
    ),
}
_GIT_CONNECTION_ID = _string("Git connection ID from list_sdk_git_connections.")


def _api_comment_caps(on_collection):
    prefix = "api_collection" if on_collection else "api"
    label = "an API's collection" if on_collection else "an API"
    owner = {"api_id": _API_ID}
    if on_collection:
        owner["collection_id"] = _API_COLLECTION_ID
    required = list(owner)
    comment_id = {
        "type": "integer",
        "description": f"Comment ID from list_{prefix}_comments.",
    }
    body = _string("Comment text. Use @username to tag a user.", minLength=1)
    return [
        _cap(
            f"postman.list_{prefix}_comments",
            f"Comment threads on {label} with author, body, and thread ID.",
            dict(owner),
            list(required),
            "read",
        ),
        _cap(
            f"postman.create_{prefix}_comment",
            f"Comment on {label}, or reply to a thread.",
            {
                **owner,
                "body": body,
                "thread_id": {
                    "type": "integer",
                    "description": "Thread ID from a prior comment to post a reply.",
                },
                "tags": _COMMENT_TAGS,
            },
            required + ["body"],
            "write",
            destructive=True,
        ),
        _cap(
            f"postman.update_{prefix}_comment",
            f"Edit a comment on {label}.",
            {**owner, "comment_id": comment_id, "body": body, "tags": _COMMENT_TAGS},
            required + ["comment_id", "body"],
            "write",
            destructive=True,
        ),
        _cap(
            f"postman.delete_{prefix}_comment",
            f"Delete a comment on {label}. Deleting a thread root deletes its replies.",
            {**owner, "comment_id": comment_id},
            required + ["comment_id"],
            "admin",
            destructive=True,
        ),
    ]


def _catalog_runs_cap(kind, description, extra):
    return _cap(
        f"postman.list_catalog_service_{kind}",
        description,
        {
            "service_id": _CATALOG_SERVICE_ID,
            "system_environment_id": _SYSTEM_ENV_ID,
            "collection_id": _string("Only runs of this collection ID."),
            "environment_id": _string("Only runs with this environment ID."),
            "status": _string("Only passed or failed runs.", enum=["passed", "failed"]),
            **extra,
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        ["service_id", "system_environment_id"],
        "read",
    )


CAPABILITIES = [
    # --- /me ---
    {
        "capability_id": "postman.get_me",
        "provider": "postman",
        "description": "Current Postman user. Used for verify.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Read workspaces, collections, APIs, specs, monitors, mocks, governance, team data",
                "capabilities": [
                    "postman.get_me",
                    "postman.list_workspaces",
                    "postman.get_workspace",
                    "postman.list_collections",
                    "postman.get_collection",
                    "postman.list_environments",
                    "postman.get_environment",
                    "postman.list_apis",
                    "postman.get_api",
                    "postman.list_monitors",
                    "postman.list_mocks",
                ],
                "default": True,
            },
        ],
    },
    # --- Workspaces ---
    {
        "capability_id": "postman.list_workspaces",
        "provider": "postman",
        "description": "List workspaces visible to the API key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["personal", "team", "private", "public", "partner"],
                },
                "created_by": _string(
                    "Comma-separated user IDs from list_users. Only their workspaces."
                ),
                "include": _string(
                    "Extra data to include.", enum=["mocks:deactivated", "scim"]
                ),
                "element_type": _string(
                    "Find the workspace holding an element. Pair with element_id.",
                    enum=["collection", "specification"],
                ),
                "element_id": _string("Element UID to locate. Pair with element_type."),
                "cursor": _cursor(),
                "limit": _limit(100),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.get_workspace",
        "provider": "postman",
        "description": "Workspace detail including embedded collections, environments, APIs, monitors, and mocks.",
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_id"],
            "properties": {
                "workspace_id": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "include": {
                    "type": "string",
                    "description": "Comma-separated extras: scim, team, mocks:deactivated.",
                    "pattern": "^(scim|team|mocks:deactivated)(,(scim|team|mocks:deactivated))*$",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.create_workspace",
        "provider": "postman",
        "destructive": True,
        "description": "Create a new workspace.",
        "parameter_schema": {
            "type": "object",
            "required": ["name", "type"],
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 100},
                "type": {
                    "type": "string",
                    "enum": ["personal", "team", "private", "public", "partner"],
                },
                "description": {"type": "string"},
            },
        },
        "required_scopes": ["write"],
        "scope_options": [
            {
                "scope": "write",
                "label": "Create and modify workspaces, collections, APIs, specs, mocks, monitors, SDKs",
                "capabilities": [
                    "postman.create_workspace",
                    "postman.create_collection",
                    "postman.update_collection",
                    "postman.fork_collection",
                    "postman.update_environment",
                    "postman.run_monitor",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "postman.delete_workspace",
        "provider": "postman",
        "destructive": True,
        "description": "Delete a workspace.",
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_id"],
            "properties": {
                "workspace_id": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
            },
        },
        "required_scopes": ["admin"],
        "scope_options": [
            {
                "scope": "admin",
                "label": "Delete resources, manage teams, and change access roles",
                "capabilities": [
                    "postman.delete_workspace",
                    "postman.delete_collection",
                ],
                "default": False,
            },
        ],
    },
    # --- Collections ---
    {
        "capability_id": "postman.list_collections",
        "provider": "postman",
        "description": "List collections, optionally filtered by workspace or name substring.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Filter to a single workspace",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "Substring name filter",
                },
                "limit": _limit(),
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Zero-based offset of the first collection to return.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.get_collection",
        "provider": "postman",
        "description": "Full collection content in Postman Collection v2.1 schema.",
        "parameter_schema": {
            "type": "object",
            "required": ["collection_uid"],
            "properties": {
                "collection_uid": {
                    "type": "string",
                    "x-enum-from": "postman.list_collections",
                    "x-enum-from-args": {"workspace": "$param:workspace_id"},
                    "x-enum-depends-on": ["workspace_id"],
                    "x-enum-value-path": "$.collections[*].uid",
                    "x-enum-label-path": "$.collections[*].name",
                },
                "workspace_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Required only to scope the resolver picker",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "model": {
                    "type": "string",
                    "enum": ["minimal"],
                    "description": "Return just the structure, no request bodies",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.create_collection",
        "provider": "postman",
        "destructive": True,
        "description": "Create a new collection from a Postman Collection v2.1 document.",
        "parameter_schema": {
            "type": "object",
            "required": ["workspace_id", "collection"],
            "properties": {
                "workspace_id": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "collection": {
                    "type": "object",
                    "description": "Full Postman Collection v2.1 document",
                    "required": ["info"],
                    "properties": {
                        "info": {
                            "type": "object",
                            "required": ["name", "schema"],
                        },
                        "item": {"type": "array"},
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "postman.update_collection",
        "provider": "postman",
        "destructive": True,
        "description": "Replace a collection's content. Full-replacement PUT.",
        "parameter_schema": {
            "type": "object",
            "required": ["collection_uid", "collection"],
            "properties": {
                "collection_uid": {"type": "string"},
                "collection": {
                    "type": "object",
                    "description": "Full Collection v2.1 document",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "postman.delete_collection",
        "provider": "postman",
        "destructive": True,
        "description": "Delete a collection.",
        "parameter_schema": {
            "type": "object",
            "required": ["collection_uid"],
            "properties": {
                "collection_uid": {"type": "string"},
            },
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "postman.fork_collection",
        "provider": "postman",
        "destructive": True,
        "description": "Fork an existing collection into a workspace.",
        "parameter_schema": {
            "type": "object",
            "required": ["collection_uid", "workspace_id", "label"],
            "properties": {
                "collection_uid": {"type": "string"},
                "workspace_id": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "label": {
                    "type": "string",
                    "description": "Fork label / name",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # --- Environments ---
    {
        "capability_id": "postman.list_environments",
        "provider": "postman",
        "description": "List environments (variable sets) visible to the API key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.get_environment",
        "provider": "postman",
        "description": "Read environment variables. Secret-typed values are stripped before return.",
        "parameter_schema": {
            "type": "object",
            "required": ["environment_uid"],
            "properties": {
                "environment_uid": {
                    "type": "string",
                    "x-enum-from": "postman.list_environments",
                    "x-enum-value-path": "$.environments[*].uid",
                    "x-enum-label-path": "$.environments[*].name",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.update_environment",
        "provider": "postman",
        "destructive": True,
        "description": "Update environment variables (full replacement of values array).",
        "parameter_schema": {
            "type": "object",
            "required": ["environment_uid", "environment"],
            "properties": {
                "environment_uid": {"type": "string"},
                "environment": {
                    "type": "object",
                    "required": ["name", "values"],
                    "properties": {
                        "name": {"type": "string"},
                        "values": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["key", "value"],
                                "properties": {
                                    "key": {"type": "string"},
                                    "value": {"type": "string"},
                                    "type": {
                                        "type": "string",
                                        "enum": ["default", "secret"],
                                    },
                                    "enabled": {"type": "boolean"},
                                },
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    # --- APIs ---
    {
        "capability_id": "postman.list_apis",
        "provider": "postman",
        "description": "List APIs in a workspace (Postman's API model around OpenAPI specs).",
        "parameter_schema": {
            "type": "object",
            "required": ["workspaceId"],
            "properties": {
                "workspaceId": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "created_by": {
                    "type": "integer",
                    "description": "Only APIs created by this user ID from list_users.",
                },
                "description": _string(
                    "Only APIs whose description contains this text."
                ),
                "cursor": _cursor(),
                "limit": _limit(),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.get_api",
        "provider": "postman",
        "description": "API detail including optional versions, schemas, collections, gitInfo.",
        "parameter_schema": {
            "type": "object",
            "required": ["api_id"],
            "properties": {
                "api_id": {"type": "string", "format": "uuid"},
                "include": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["versions", "schemas", "collections", "gitInfo"],
                    },
                },
            },
        },
        "required_scopes": ["read"],
    },
    # --- Monitors ---
    {
        "capability_id": "postman.list_monitors",
        "provider": "postman",
        "description": "List monitors (scheduled collection runs).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "owner": {
                    "type": "integer",
                    "description": "Only monitors owned by this user ID from list_users.",
                },
                "active": {
                    "type": "boolean",
                    "description": "Only active monitors when true.",
                },
                "collection_uid": _collection_ref(
                    "Only monitors that run this collection UID."
                ),
                "environment_uid": _environment_ref(
                    "Only monitors that use this environment UID."
                ),
                "cursor": _cursor(),
                "limit": _limit(25),
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "postman.run_monitor",
        "provider": "postman",
        "destructive": True,
        "description": "Trigger an on-demand monitor run.",
        "parameter_schema": {
            "type": "object",
            "required": ["monitor_uid"],
            "properties": {
                "monitor_uid": {
                    "type": "string",
                    "x-enum-from": "postman.list_monitors",
                    "x-enum-value-path": "$.monitors[*].uid",
                    "x-enum-label-path": "$.monitors[*].name",
                },
                "async": {
                    "type": "boolean",
                    "description": "Return right away instead of waiting for the run to finish.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # --- Mocks ---
    {
        "capability_id": "postman.list_mocks",
        "provider": "postman",
        "description": "List mock servers in the account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace": {
                    "type": "string",
                    "format": "uuid",
                    "x-enum-from": "postman.list_workspaces",
                    "x-enum-value-path": "$.workspaces[*].id",
                    "x-enum-label-path": "$.workspaces[*].name",
                },
                "team_id": _string("Only mock servers that belong to this team ID."),
            },
        },
        "required_scopes": ["read"],
    },
    # --- Workspace extras ---
    _cap(
        "postman.update_workspace",
        "Update a workspace's name, visibility type, description, or summary.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("New workspace name.", minLength=1, maxLength=100),
            "type": _string(
                "New visibility type.", enum=["private", "personal", "team", "public"]
            ),
            "description": _string("New workspace description."),
            "about": _string("Short summary shown on the workspace overview."),
        },
        ["workspace_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_workspace_role_types",
        "List the workspace role definitions (IDs and names) available to the team.",
        {},
        [],
        "read",
    ),
    _cap(
        "postman.get_workspace_roles",
        "List users, groups, and partners assigned to each role in a workspace.",
        {
            "workspace_id": _workspace_ref(),
            "include": _string(
                "Pass scim to return SCIM user and group IDs.", enum=["scim"]
            ),
        },
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.update_workspace_roles",
        "Add or remove workspace role assignments for users, groups, or partners.",
        {
            "workspace_id": _workspace_ref(),
            "roles": {
                "type": "array",
                "description": "Role operations, e.g. op add, path /user, value [{id, role}].",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["op", "path", "value"],
                    "properties": {
                        "op": {"type": "string", "enum": ["add", "remove"]},
                        "path": {
                            "type": "string",
                            "enum": ["/user", "/usergroup", "/partner"],
                        },
                        "value": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["id", "role"],
                                "properties": {
                                    "id": {"type": "string"},
                                    "role": {"type": "string"},
                                },
                            },
                        },
                    },
                },
            },
            "use_scim_ids": {
                "type": "boolean",
                "description": "Treat the IDs in roles as SCIM user and group IDs.",
            },
        },
        ["workspace_id", "roles"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_workspace_activities",
        "Read a workspace's activity feed (who changed which element and when).",
        {
            "workspace_id": _workspace_ref(),
            "user_id": {
                "type": "integer",
                "description": "Only show activity by this user ID from list_users.",
            },
            "element_type": _string(
                "Only show activity on this element type.",
                enum=["collection", "workspace", "environment", "mock", "monitor"],
            ),
            "limit": _limit(),
            "cursor": _cursor(),
        },
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.get_workspace_global_variables",
        "Read a workspace's global variables. Secret-typed values are stripped.",
        {"workspace_id": _workspace_ref()},
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.update_workspace_global_variables",
        "Replace all of a workspace's global variables.",
        {
            "workspace_id": _workspace_ref(),
            "values": _variables(
                "Full list of global variables. Omitted variables are removed."
            ),
        },
        ["workspace_id", "values"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_workspace_updates",
        "List announcements posted to a workspace's updates feed.",
        {
            "workspace_id": _workspace_ref(),
            "cursor": _cursor(),
            "category": _string(
                "Comma-separated categories, e.g. bug_fix,new_feature.",
            ),
        },
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.get_workspace_update",
        "Get one workspace update post.",
        {
            "workspace_id": _workspace_ref(),
            "update_id": {
                "type": "integer",
                "description": "Update ID from list_workspace_updates.",
            },
        },
        ["workspace_id", "update_id"],
        "read",
    ),
    _cap(
        "postman.create_workspace_update",
        "Post an update to a workspace's updates feed.",
        {
            "workspace_id": _workspace_ref(),
            "topic": _string("Title of the update.", minLength=1),
            "description": _string(
                "Body of the update. Markdown is supported.", minLength=1
            ),
            "category": _string(
                "Update category.",
                enum=[
                    "improvement",
                    "new_feature",
                    "bug_fix",
                    "breaking_change",
                    "announcement",
                ],
            ),
            "related_resources": {
                "type": "array",
                "description": "Linked elements as {resource, resourceId}, e.g. a collection UID.",
                "items": {"type": "object", "required": ["resource", "resourceId"]},
            },
        },
        ["workspace_id", "topic", "description", "category"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_workspace_update",
        "Edit or pin a workspace update post.",
        {
            "workspace_id": _workspace_ref(),
            "update_id": {
                "type": "integer",
                "description": "Update ID from list_workspace_updates.",
            },
            "topic": _string("Title of the update.", minLength=1),
            "description": _string(
                "Body of the update. Markdown is supported.", minLength=1
            ),
            "category": _string(
                "Update category.",
                enum=[
                    "improvement",
                    "new_feature",
                    "bug_fix",
                    "breaking_change",
                    "announcement",
                ],
            ),
            "is_pinned": {
                "type": "boolean",
                "description": "Pin the update to the top of the feed.",
            },
            "related_resources": {
                "type": "array",
                "description": "Linked elements as {resource, resourceId}, e.g. a collection UID.",
                "items": {"type": "object", "required": ["resource", "resourceId"]},
            },
        },
        ["workspace_id", "update_id", "topic", "description", "category"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_workspace_update",
        "Delete a workspace update post.",
        {
            "workspace_id": _workspace_ref(),
            "update_id": {
                "type": "integer",
                "description": "Update ID from list_workspace_updates.",
            },
        },
        ["workspace_id", "update_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.transfer_workspace_element",
        "Move a collection, environment, API, mock, or monitor to another workspace.",
        {
            "workspace_id": _workspace_ref("Workspace ID that holds the element now."),
            "element_id": _string(
                "ID or UID of the element, from its list capability."
            ),
            "element_type": _string(
                "Type of element to move.",
                enum=["collection", "environment", "api", "flow", "mock", "monitor"],
            ),
            "target_workspace_id": _workspace_ref(
                "Workspace ID to move the element into."
            ),
        },
        ["workspace_id", "element_id", "element_type", "target_workspace_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.transfer_workspace_to_team",
        "Move a workspace between teams in an Enterprise organization.",
        {
            "workspace_id": _workspace_ref(),
            "source_team_id": _string("Team ID that owns the workspace now."),
            "destination_team_id": _string("Team ID to move the workspace to."),
        },
        ["workspace_id", "source_team_id", "destination_team_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_workspace_tags",
        "List the tags on a workspace.",
        {"workspace_id": _workspace_ref()},
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.update_workspace_tags",
        "Replace the tags on a workspace.",
        {"workspace_id": _workspace_ref(), "tags": _tags()},
        ["workspace_id", "tags"],
        "write",
        destructive=True,
    ),
    # --- Collection extras ---
    _cap(
        "postman.patch_collection",
        "Update part of a collection (info, variable, auth, or events).",
        {
            "collection_uid": _collection_ref(),
            "collection": {
                "type": "object",
                "description": 'Fields to change, e.g. {"info": {"name": "New name"}}.',
                "properties": {
                    "info": {"type": "object"},
                    "variable": {"type": "array"},
                    "auth": {"type": "object"},
                    "events": {"type": "array"},
                },
            },
        },
        ["collection_uid", "collection"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.duplicate_collection",
        "Duplicate a collection into a workspace. Returns an async task.",
        {
            "collection_uid": _collection_ref(),
            "workspace_id": _workspace_ref("Workspace ID to create the copy in."),
            "suffix": _string("Text appended to the copy's name (e.g. Copy)."),
        },
        ["collection_uid", "workspace_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_duplicate_task",
        "Check the status of a collection duplication task.",
        {"task_id": _string("Task ID returned by duplicate_collection.")},
        ["task_id"],
        "read",
    ),
    _cap(
        "postman.list_collection_forks",
        "Forked copies of a collection with fork label, owner, and creation time.",
        {
            "collection_uid": _collection_ref(),
            "cursor": _cursor(),
            "limit": _limit(),
            "direction": _direction(),
        },
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.list_forked_collections",
        "List collections the current user has forked.",
        {"cursor": _cursor(), "limit": _limit(), "direction": _direction()},
        [],
        "read",
    ),
    _cap(
        "postman.merge_collection_fork",
        "Merge a fork into its parent, or pull parent changes. Returns an async task.",
        {
            "source_collection_uid": _collection_ref(
                "UID of the collection to merge from."
            ),
            "destination_collection_uid": _collection_ref(
                "UID of the collection to merge into."
            ),
            "strategy": _string(
                "default keeps both. deleteSource removes the fork after merging.",
                enum=["default", "updateSourceWithDestination", "deleteSource"],
            ),
        },
        ["source_collection_uid", "destination_collection_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_merge_task",
        "Check the status of a collection merge or pull task.",
        {"task_id": _string("Task ID returned by merge_collection_fork.")},
        ["task_id"],
        "read",
    ),
    _cap(
        "postman.pull_collection_changes",
        "Pull the parent collection's changes into a fork.",
        {"collection_uid": _collection_ref("UID of the forked collection.")},
        ["collection_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_source_status",
        "Check whether a fork is behind its parent collection.",
        {"collection_uid": _collection_ref("UID of the forked collection.")},
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.get_collection_update_task",
        "Check the status of an async collection update.",
        {"task_id": _string("Task ID returned by an async collection update.")},
        ["task_id"],
        "read",
    ),
    _cap(
        "postman.get_collection_roles",
        "List the user, group, and team roles on a collection.",
        {"collection_uid": _collection_ref()},
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.update_collection_roles",
        "Change user, group, or team roles on a collection.",
        {
            "collection_uid": _collection_ref(),
            "roles": {
                "type": "array",
                "description": "Role updates, e.g. op update, path /user, value [{id, role: EDITOR}].",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["op", "path", "value"],
                    "properties": {
                        "op": {"type": "string", "enum": ["update"]},
                        "path": {
                            "type": "string",
                            "enum": ["/user", "/group", "/team"],
                        },
                        "value": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["id", "role"],
                                "properties": {
                                    "id": {"type": "number"},
                                    "role": {
                                        "type": "string",
                                        "enum": ["VIEWER", "EDITOR"],
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        ["collection_uid", "roles"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_tags",
        "List the tags on a collection.",
        {"collection_uid": _collection_ref()},
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.update_collection_tags",
        "Replace the tags on a collection.",
        {"collection_uid": _collection_ref(), "tags": _tags()},
        ["collection_uid", "tags"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_collection_pull_requests",
        "List pull requests opened from or into a collection.",
        {"collection_uid": _collection_ref()},
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.create_collection_pull_request",
        "Open a pull request from a forked collection into its parent.",
        {
            "collection_uid": _collection_ref("UID of the forked collection."),
            "destination_collection_uid": _collection_ref(
                "UID of the collection to merge into."
            ),
            "title": _string("Pull request title.", minLength=1),
            "description": _string("Pull request description."),
            "reviewers": {
                "type": "array",
                "description": "User IDs from list_users to request a review from.",
                "items": {"type": "string"},
                "minItems": 1,
            },
        },
        ["collection_uid", "destination_collection_uid", "title", "reviewers"],
        "write",
        destructive=True,
    ),
    _transfer_cap("folder"),
    _transfer_cap("request"),
    _transfer_cap("response"),
    # --- Collection items ---
    _cap(
        "postman.create_collection_folder",
        "Add a folder to a collection root or nest it under another folder.",
        {
            "collection_uid": _collection_ref(),
            "name": _string("Folder name.", minLength=1),
            "description": _string("Folder description."),
            "parent_folder_id": _string(
                "Folder ID to nest the new folder in (default is the root)."
            ),
        },
        ["collection_uid", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_folder",
        "Get one folder from a collection.",
        {
            "collection_uid": _collection_ref(),
            "folder_id": _COLLECTION_ITEM_IDS["folder"],
            **_item_view_props(),
        },
        ["collection_uid", "folder_id"],
        "read",
    ),
    _cap(
        "postman.update_collection_folder",
        "Rename a folder or change its description.",
        {
            "collection_uid": _collection_ref(),
            "folder_id": _COLLECTION_ITEM_IDS["folder"],
            "name": _string("New folder name.", minLength=1),
            "description": _string("New folder description."),
        },
        ["collection_uid", "folder_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_collection_folder",
        "Delete a folder and everything in it.",
        {
            "collection_uid": _collection_ref(),
            "folder_id": _COLLECTION_ITEM_IDS["folder"],
        },
        ["collection_uid", "folder_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.create_collection_request",
        "Add a request to a collection or folder.",
        {
            "collection_uid": _collection_ref(),
            "folder_id": _string(
                "Folder ID to add the request to (default is the root)."
            ),
            "request": {
                "type": "object",
                "description": "Request fields such as name, method, url, headerData, rawModeData.",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string"},
                    "method": {"type": "string"},
                    "url": {"type": "string"},
                    "description": {"type": "string"},
                },
            },
        },
        ["collection_uid", "request"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_request",
        "Get one request from a collection.",
        {
            "collection_uid": _collection_ref(),
            "request_id": _COLLECTION_ITEM_IDS["request"],
            **_item_view_props(),
        },
        ["collection_uid", "request_id"],
        "read",
    ),
    _cap(
        "postman.update_collection_request",
        "Update fields on a collection request.",
        {
            "collection_uid": _collection_ref(),
            "request_id": _COLLECTION_ITEM_IDS["request"],
            "request": {
                "type": "object",
                "description": "Request fields to change, such as name, method, url, rawModeData.",
            },
        },
        ["collection_uid", "request_id", "request"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_collection_request",
        "Delete a request from a collection.",
        {
            "collection_uid": _collection_ref(),
            "request_id": _COLLECTION_ITEM_IDS["request"],
        },
        ["collection_uid", "request_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.create_collection_response",
        "Add a saved example response to a collection request.",
        {
            "collection_uid": _collection_ref(),
            "request_id": _string("Parent request ID from get_collection."),
            "response": {
                "type": "object",
                "description": "Response fields such as name, responseCode, headers, text.",
                "required": ["name"],
                "properties": {"name": {"type": "string"}},
            },
        },
        ["collection_uid", "request_id", "response"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_collection_response",
        "Get one saved example response from a collection.",
        {
            "collection_uid": _collection_ref(),
            "response_id": _COLLECTION_ITEM_IDS["response"],
            **_item_view_props(),
        },
        ["collection_uid", "response_id"],
        "read",
    ),
    _cap(
        "postman.update_collection_response",
        "Update fields on a saved example response.",
        {
            "collection_uid": _collection_ref(),
            "response_id": _COLLECTION_ITEM_IDS["response"],
            "response": {
                "type": "object",
                "description": "Response fields to change, such as name, responseCode, text.",
            },
        },
        ["collection_uid", "response_id", "response"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_collection_response",
        "Delete a saved example response.",
        {
            "collection_uid": _collection_ref(),
            "response_id": _COLLECTION_ITEM_IDS["response"],
        },
        ["collection_uid", "response_id"],
        "admin",
        destructive=True,
    ),
    # --- Comments ---
    *_comment_caps("collection", "collection"),
    *_comment_caps("folder", "collection folder"),
    *_comment_caps("request", "collection request"),
    *_comment_caps("response", "saved example response"),
    _cap(
        "postman.resolve_comment_thread",
        "Mark a comment thread resolved, which hides it from the default comment view.",
        {
            "thread_id": {
                "type": "integer",
                "description": "Thread ID from a list_*_comments result.",
            }
        },
        ["thread_id"],
        "write",
        destructive=True,
    ),
    # --- Environment extras ---
    _cap(
        "postman.create_environment",
        "Create an environment in a workspace.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("Environment name.", minLength=1),
            "values": _variables("Initial variables for the environment."),
        },
        ["workspace_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.patch_environment",
        "Apply JSON Patch operations to an environment's name or variables.",
        {
            "environment_uid": _environment_ref(),
            "operations": {
                "type": "array",
                "description": "Ops like {op: replace, path: /values/0/value, value: x}.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["op", "path"],
                    "properties": {
                        "op": {"type": "string", "enum": ["add", "replace", "remove"]},
                        "path": {"type": "string"},
                        "value": {},
                    },
                },
            },
        },
        ["environment_uid", "operations"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_environment",
        "Delete an environment and its variables. Monitors and mocks lose the link.",
        {"environment_uid": _environment_ref()},
        ["environment_uid"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_environment_forks",
        "Forked copies of an environment with fork label, owner, and creation time.",
        {
            "environment_uid": _environment_ref(),
            "cursor": _cursor(),
            "limit": _limit(),
            "direction": _direction(),
            "sort": _string("Sort field.", enum=["createdAt"]),
        },
        ["environment_uid"],
        "read",
    ),
    _cap(
        "postman.fork_environment",
        "Fork an environment into a workspace.",
        {
            "environment_uid": _environment_ref(),
            "workspace_id": _workspace_ref("Workspace ID to create the fork in."),
            "fork_name": _string("Label for the fork.", minLength=1),
        },
        ["environment_uid", "workspace_id", "fork_name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.merge_environment_fork",
        "Merge a forked environment into its parent.",
        {
            "environment_uid": _environment_ref(
                "UID of the parent environment to merge into."
            ),
            "source_environment_uid": _environment_ref(
                "UID of the fork to merge from."
            ),
            "delete_source": {
                "type": "boolean",
                "description": "Delete the fork after merging.",
            },
        },
        ["environment_uid", "source_environment_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.pull_environment",
        "Pull the parent environment's changes into a fork.",
        {
            "environment_uid": _environment_ref("UID of the fork to update."),
            "source_environment_uid": _environment_ref(
                "UID of the parent to pull from."
            ),
        },
        ["environment_uid", "source_environment_uid"],
        "write",
        destructive=True,
    ),
    # --- Mock extras ---
    _cap(
        "postman.create_mock",
        "Create a mock server from a collection.",
        {
            "workspace_id": _workspace_ref(),
            "collection_uid": _collection_ref(
                "Collection UID the mock serves examples from."
            ),
            "environment_uid": _environment_ref(
                "Optional environment UID for the mock."
            ),
            "name": _string("Mock server name."),
            "private": {
                "type": "boolean",
                "description": "Require a Postman API key to call the mock (default public).",
            },
        },
        ["workspace_id", "collection_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_mock",
        "Get a mock server's details and URL.",
        {"mock_uid": _mock_ref()},
        ["mock_uid"],
        "read",
    ),
    _cap(
        "postman.update_mock",
        "Update a mock server's name, environment, privacy, or config.",
        {
            "mock_uid": _mock_ref(),
            "name": _string("New mock server name."),
            "collection_uid": _collection_ref("Collection UID to serve examples from."),
            "environment_uid": _environment_ref("Environment UID for the mock."),
            "description": _string("Mock server description."),
            "private": {
                "type": "boolean",
                "description": "Require a Postman API key to call the mock.",
            },
            "version_tag": _string("API version tag ID to serve."),
            "config": {
                "type": "object",
                "description": "Config such as serverResponseId, delay, matchBody, headers.",
            },
        },
        ["mock_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_mock",
        "Delete a mock server.",
        {"mock_uid": _mock_ref()},
        ["mock_uid"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_mock_call_logs",
        "List calls made to a mock server, newest first.",
        {
            "mock_uid": _mock_ref(),
            "limit": _limit(),
            "cursor": _cursor(),
            "since": _string(
                "Only calls at or after this ISO 8601 time.", format="date-time"
            ),
            "until": _string(
                "Only calls before this ISO 8601 time.", format="date-time"
            ),
            "response_status_code": {
                "type": "integer",
                "description": "Only calls that returned this HTTP status (e.g. 404).",
            },
            "response_type": _string(
                "Only calls with this response type (e.g. success)."
            ),
            "request_method": _string("Only calls with this HTTP method (e.g. POST)."),
            "request_path": _string("Only calls to this path (e.g. /users)."),
            "sort": _string("Sort field. Requires direction.", enum=["servedAt"]),
            "direction": _string("Sort order.", enum=["asc", "desc"]),
            "include": _string(
                "Extra data to include, e.g. request.headers,response.body.",
            ),
        },
        ["mock_uid"],
        "read",
    ),
    _cap(
        "postman.publish_mock",
        "Make a mock server public.",
        {"mock_uid": _mock_ref()},
        ["mock_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.unpublish_mock",
        "Make a mock server private.",
        {"mock_uid": _mock_ref()},
        ["mock_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_mock_server_responses",
        "List a mock server's custom 5xx server responses.",
        {"mock_uid": _mock_ref()},
        ["mock_uid"],
        "read",
    ),
    _cap(
        "postman.get_mock_server_response",
        "Get one of a mock server's custom server responses.",
        {
            "mock_uid": _mock_ref(),
            "server_response_id": {
                "type": "string",
                "description": "Server response ID from list_mock_server_responses.",
                "x-enum-from": "postman.list_mock_server_responses",
                "x-enum-from-args": {"mock_uid": "$param:mock_uid"},
                "x-enum-depends-on": ["mock_uid"],
                "x-enum-value-path": "$.server_responses[*].id",
                "x-enum-label-path": "$.server_responses[*].name",
            },
        },
        ["mock_uid", "server_response_id"],
        "read",
    ),
    _cap(
        "postman.create_mock_server_response",
        "Create a custom 5xx server response for a mock server.",
        {
            "mock_uid": _mock_ref(),
            "name": _string("Server response name.", minLength=1),
            "status_code": {
                "type": "integer",
                "minimum": 500,
                "maximum": 599,
                "description": "HTTP status to return (5xx only, e.g. 503).",
            },
            "headers": {
                "type": "array",
                "description": "Response headers as {key, value} pairs.",
                "items": {"type": "object"},
            },
            "language": _string(
                "Body language.", enum=["text", "javascript", "json", "html", "xml"]
            ),
            "body": _string("Response body text."),
        },
        ["mock_uid", "name", "status_code"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_mock_server_response",
        "Update a mock server's custom server response.",
        {
            "mock_uid": _mock_ref(),
            "server_response_id": {
                "type": "string",
                "description": "Server response ID from list_mock_server_responses.",
                "x-enum-from": "postman.list_mock_server_responses",
                "x-enum-from-args": {"mock_uid": "$param:mock_uid"},
                "x-enum-depends-on": ["mock_uid"],
                "x-enum-value-path": "$.server_responses[*].id",
                "x-enum-label-path": "$.server_responses[*].name",
            },
            "name": _string("Server response name."),
            "status_code": {
                "type": "integer",
                "minimum": 500,
                "maximum": 599,
                "description": "HTTP status to return (5xx only, e.g. 503).",
            },
            "headers": {
                "type": "array",
                "description": "Response headers as {key, value} pairs.",
                "items": {"type": "object"},
            },
            "language": _string(
                "Body language.", enum=["text", "javascript", "json", "html", "xml"]
            ),
            "body": _string("Response body text."),
        },
        ["mock_uid", "server_response_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_mock_server_response",
        "Delete a mock server's custom server response.",
        {
            "mock_uid": _mock_ref(),
            "server_response_id": {
                "type": "string",
                "description": "Server response ID from list_mock_server_responses.",
                "x-enum-from": "postman.list_mock_server_responses",
                "x-enum-from-args": {"mock_uid": "$param:mock_uid"},
                "x-enum-depends-on": ["mock_uid"],
                "x-enum-value-path": "$.server_responses[*].id",
                "x-enum-label-path": "$.server_responses[*].name",
            },
        },
        ["mock_uid", "server_response_id"],
        "admin",
        destructive=True,
    ),
    # --- Monitor extras ---
    _cap(
        "postman.create_monitor",
        "Create a monitor that runs a collection on a schedule.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("Monitor name.", minLength=1),
            "collection_uid": _collection_ref("Collection UID the monitor runs."),
            "environment_uid": _environment_ref(
                "Optional environment UID to run with."
            ),
            "schedule": {
                "type": "object",
                "description": 'Run schedule, e.g. {cron: "0 17 * * *", timezone: "UTC"}.',
                "properties": {
                    "cron": {"type": "string"},
                    "timezone": {"type": "string"},
                },
            },
            "active": {
                "type": "boolean",
                "description": "Start the monitor active (default true).",
            },
            "notification_limit": {
                "type": "integer",
                "description": "Stop emails after this many consecutive failures.",
            },
            "retry": {
                "type": "object",
                "description": "Retry settings, e.g. {attempts: 1}.",
            },
            "options": {
                "type": "object",
                "description": "Run options such as followRedirects, requestDelay, strictSSL.",
            },
            "distribution": {
                "type": "array",
                "description": "Regions to run from, e.g. [{region: us-east}].",
                "items": {"type": "object"},
            },
            "notifications": {
                "type": "object",
                "description": "Notification settings such as onError and onFailure emails.",
            },
        },
        ["workspace_id", "name", "collection_uid", "schedule"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_monitor",
        "Get a monitor's settings and last run.",
        {"monitor_uid": _monitor_ref()},
        ["monitor_uid"],
        "read",
    ),
    _cap(
        "postman.update_monitor",
        "Update a monitor's name, schedule, options, or notifications.",
        {
            "monitor_uid": _monitor_ref(),
            "name": _string("New monitor name."),
            "active": {
                "type": "boolean",
                "description": "Pause (false) or resume (true).",
            },
            "schedule": {
                "type": "object",
                "description": 'Run schedule, e.g. {cron: "0 17 * * *", timezone: "UTC"}.',
            },
            "notification_limit": {
                "type": "integer",
                "description": "Stop emails after this many consecutive failures.",
            },
            "retry": {
                "type": "object",
                "description": "Retry settings, e.g. {attempts: 1}.",
            },
            "options": {
                "type": "object",
                "description": "Run options such as followRedirects, requestDelay, strictSSL.",
            },
            "distribution": {
                "type": "array",
                "description": "Regions to run from, e.g. [{region: us-east}].",
                "items": {"type": "object"},
            },
            "notifications": {
                "type": "object",
                "description": "Notification settings such as onError and onFailure emails.",
            },
        },
        ["monitor_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_monitor",
        "Delete a monitor, stopping its scheduled runs and removing run history.",
        {"monitor_uid": _monitor_ref()},
        ["monitor_uid"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_runner_instances",
        "List the instances of a private monitor runner.",
        {
            "runner_id": _string("Runner ID from the Postman Runners page."),
            "limit": _limit(25),
            "cursor": _cursor(),
        },
        ["runner_id"],
        "read",
    ),
    _cap(
        "postman.get_runner_metrics",
        "Get queue depth and last ping for a private monitor runner.",
        {"runner_id": _string("Runner ID from the Postman Runners page.")},
        ["runner_id"],
        "read",
    ),
    # --- Users and groups ---
    _cap(
        "postman.list_users",
        "List the users on the team.",
        {
            "group_id": {
                "type": "integer",
                "description": "Only users in this group ID from list_groups.",
            }
        },
        [],
        "read",
    ),
    _cap(
        "postman.get_user",
        "Get a team user's name, email, and roles.",
        {
            "user_id": {
                "type": "integer",
                "description": "User ID from list_users.",
                "x-enum-from": "postman.list_users",
                "x-enum-value-path": "$.users[*].id",
                "x-enum-label-path": "$.users[*].name",
            }
        },
        ["user_id"],
        "read",
    ),
    _cap(
        "postman.list_groups",
        "List the user groups on the team.",
        {},
        [],
        "read",
    ),
    _cap(
        "postman.get_group",
        "Get a user group's members, managers, and roles.",
        {
            "group_id": {
                "type": "integer",
                "description": "Group ID from list_groups.",
                "x-enum-from": "postman.list_groups",
                "x-enum-value-path": "$.groups[*].id",
                "x-enum-label-path": "$.groups[*].name",
            }
        },
        ["group_id"],
        "read",
    ),
    # --- Pull requests ---
    _cap(
        "postman.get_pull_request",
        "Get a pull request's status, reviewers, and merge progress.",
        {
            "pull_request_id": _string(
                "Pull request ID from list_collection_pull_requests."
            )
        },
        ["pull_request_id"],
        "read",
    ),
    _cap(
        "postman.update_pull_request",
        "Change a pull request's title, description, or reviewers.",
        {
            "pull_request_id": _string(
                "Pull request ID from list_collection_pull_requests."
            ),
            "title": _string("Pull request title.", minLength=1),
            "description": _string("Pull request description."),
            "reviewers": {
                "type": "array",
                "description": "User IDs from list_users. Replaces all current reviewers.",
                "items": {"type": "string"},
                "minItems": 1,
            },
        },
        ["pull_request_id", "title", "reviewers"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.review_pull_request",
        "Approve, decline, unapprove, or merge a pull request.",
        {
            "pull_request_id": _string(
                "Pull request ID from list_collection_pull_requests."
            ),
            "action": _string(
                "Review action to take.",
                enum=["approve", "decline", "merge", "unapprove"],
            ),
            "comment": _string("Reason shown when declining."),
        },
        ["pull_request_id", "action"],
        "write",
        destructive=True,
    ),
    # --- Webhooks ---
    _cap(
        "postman.create_webhook",
        "Create a webhook URL that runs a collection when called.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string(
                "Webhook name. A monitor with this name is also created.", minLength=1
            ),
            "collection_uid": _collection_ref("Collection UID the webhook runs."),
            "environment_uid": _environment_ref(
                "Optional environment UID to run with."
            ),
        },
        ["workspace_id", "name", "collection_uid"],
        "write",
        destructive=True,
    ),
    # --- Collection access keys ---
    _cap(
        "postman.list_collection_access_keys",
        "List read-only collection access keys. Key tokens are masked.",
        {
            "collection_uid": _collection_ref("Only keys for this collection UID."),
            "cursor": _cursor(),
        },
        [],
        "read",
    ),
    _cap(
        "postman.delete_collection_access_key",
        "Revoke a collection access key.",
        {
            "key_id": {
                "type": "string",
                "description": "Access key ID from list_collection_access_keys.",
                "x-enum-from": "postman.list_collection_access_keys",
                "x-enum-value-path": "$.access_keys[*].id",
                "x-enum-label-path": "$.access_keys[*].collectionId",
            }
        },
        ["key_id"],
        "admin",
        destructive=True,
    ),
    # --- Tags ---
    _cap(
        "postman.list_tagged_entities",
        "List APIs, collections, and workspaces that carry a tag (Enterprise).",
        {
            "slug": _string("Tag slug, e.g. needs-review, from a get_*_tags result."),
            "entity_type": _string(
                "Only this element type.", enum=["api", "collection", "workspace"]
            ),
            "limit": _limit(),
            "direction": _direction(),
            "cursor": _cursor(),
        },
        ["slug"],
        "read",
    ),
    # --- API Builder ---
    _cap(
        "postman.create_api",
        "Create an API Builder API in a workspace.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("API name.", minLength=1),
            "summary": _string("Short summary of the API."),
            "description": _string("API description. Supports Markdown."),
        },
        ["workspace_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_api",
        "Update an API's name, summary, or description.",
        {
            "api_id": _API_ID,
            "name": _string("API name.", minLength=1),
            "summary": _string("Short summary of the API."),
            "description": _string("API description. Supports Markdown."),
        },
        ["api_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_api",
        "Delete an API Builder API.",
        {"api_id": _API_ID},
        ["api_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_api_versions",
        "List the published versions of an API.",
        {"api_id": _API_ID, "cursor": _cursor(), "limit": _limit()},
        ["api_id"],
        "read",
    ),
    _cap(
        "postman.get_api_version",
        "Get an API version's schemas, collections, and release notes.",
        {"api_id": _API_ID, "version_id": _API_VERSION_ID},
        ["api_id", "version_id"],
        "read",
    ),
    _cap(
        "postman.create_api_version",
        "Publish an API version snapshot of its schemas and collections. Runs async.",
        {
            "api_id": _API_ID,
            "name": _string("Version name, e.g. v1.", minLength=1),
            "schemas": {
                "type": "array",
                "description": "Schemas to include: {id} or, for Git-linked APIs, {filePath} or {directoryPath}.",
                "items": {"type": "object"},
                "minItems": 1,
            },
            "collections": {
                "type": "array",
                "description": "Collections to include: {id} or, for Git-linked APIs, {filePath}.",
                "items": {"type": "object"},
                "minItems": 1,
            },
            "release_notes": _string("Release notes. Supports Markdown."),
            "branch": _string("Git branch ID. Only for Git-linked APIs."),
        },
        ["api_id", "name", "schemas", "collections"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_api_version",
        "Rename an API version or change its release notes.",
        {
            "api_id": _API_ID,
            "version_id": _API_VERSION_ID,
            "name": _string("Version name.", minLength=1),
            "release_notes": _string("Release notes. Supports Markdown."),
        },
        ["api_id", "version_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_api_version",
        "Delete a published API version. The API and its working copy stay.",
        {"api_id": _API_ID, "version_id": _API_VERSION_ID},
        ["api_id", "version_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.create_api_schema",
        "Add a schema to an API.",
        {
            "api_id": _API_ID,
            "type": _string(
                "Schema format.",
                enum=[
                    "openapi:3_1",
                    "openapi:3",
                    "openapi:2",
                    "openapi:1",
                    "asyncapi:2",
                    "graphql",
                    "proto:2",
                    "proto:3",
                    "raml:1",
                    "raml:0_8",
                    "wsdl:2",
                    "wsdl:1",
                ],
            ),
            "files": {
                "type": "array",
                "description": "Schema files as {path, content, root: {enabled}}.",
                "items": {
                    "type": "object",
                    "required": ["path", "content"],
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                        "root": {
                            "type": "object",
                            "properties": {"enabled": {"type": "boolean"}},
                        },
                    },
                },
                "minItems": 1,
            },
        },
        ["api_id", "type", "files"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_api_schema",
        "Get an API schema's metadata and files, optionally bundled.",
        {
            "api_id": _API_ID,
            "schema_id": _API_SCHEMA_ID,
            "version_id": _API_VERSION_FILTER,
            "bundled": {
                "type": "boolean",
                "description": "Return the schema bundled into one document.",
            },
        },
        ["api_id", "schema_id"],
        "read",
    ),
    _cap(
        "postman.list_api_schema_files",
        "File paths and IDs that make up a multi-file API schema.",
        {
            "api_id": _API_ID,
            "schema_id": _API_SCHEMA_ID,
            "version_id": _API_VERSION_FILTER,
            "limit": _limit(),
            "cursor": _cursor(),
        },
        ["api_id", "schema_id"],
        "read",
    ),
    _cap(
        "postman.get_api_schema_file",
        "Get the contents of an API schema file.",
        {
            "api_id": _API_ID,
            "schema_id": _API_SCHEMA_ID,
            "file_path": _API_SCHEMA_FILE,
            "version_id": _API_VERSION_FILTER,
        },
        ["api_id", "schema_id", "file_path"],
        "read",
    ),
    _cap(
        "postman.put_api_schema_file",
        "Create or replace an API schema file. Slashes in the path create folders.",
        {
            "api_id": _API_ID,
            "schema_id": _API_SCHEMA_ID,
            "file_path": _API_SCHEMA_FILE,
            "content": _string("The file's contents as a string."),
            "name": _string("New file name."),
            "root": {
                "type": "boolean",
                "description": "Mark as the schema root file. Protobuf schemas only.",
            },
        },
        ["api_id", "schema_id", "file_path"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_api_schema_file",
        "Delete a file from an API schema.",
        {
            "api_id": _API_ID,
            "schema_id": _API_SCHEMA_ID,
            "file_path": _API_SCHEMA_FILE,
        },
        ["api_id", "schema_id", "file_path"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.add_api_collection",
        "Attach a collection to an API by copying, creating, or generating it from the schema.",
        {
            "api_id": _API_ID,
            "operation_type": _string(
                "How to add the collection.",
                enum=["COPY_COLLECTION", "CREATE_NEW", "GENERATE_FROM_SCHEMA"],
            ),
            "collection_uid": _collection_ref(
                "For COPY_COLLECTION, the collection UID to copy."
            ),
            "collection": {
                "type": "object",
                "description": "For CREATE_NEW, a Collection v2.1 document with info and item.",
            },
            "name": _string("For GENERATE_FROM_SCHEMA, the new collection's name."),
            "options": {
                "type": "object",
                "description": "For GENERATE_FROM_SCHEMA, openapi-to-postman converter options.",
            },
        },
        ["api_id", "operation_type"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_api_collection",
        "Get a collection attached to an API.",
        {
            "api_id": _API_ID,
            "collection_id": _API_COLLECTION_ID,
            "version_id": _API_VERSION_FILTER,
        },
        ["api_id", "collection_id"],
        "read",
    ),
    _cap(
        "postman.sync_api_collection_with_schema",
        "Sync an API collection with its OpenAPI 3 schema. Runs async; poll get_api_task.",
        {"api_id": _API_ID, "collection_id": _API_COLLECTION_ID},
        ["api_id", "collection_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_api_task",
        "Get the status of an async API task such as a version publish or sync.",
        {
            "api_id": _API_ID,
            "task_id": _string("Task ID from create_api_version or a sync call."),
        },
        ["api_id", "task_id"],
        "read",
    ),
    *_api_comment_caps(False),
    *_api_comment_caps(True),
    _cap(
        "postman.get_api_tags",
        "List the tags on an API.",
        {"api_id": _API_ID},
        ["api_id"],
        "read",
    ),
    _cap(
        "postman.update_api_tags",
        "Replace the tags on an API.",
        {"api_id": _API_ID, "tags": _tags()},
        ["api_id", "tags"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.migrate_api_to_spec_hub",
        "Migrate an API Builder API to Spec Hub, into an existing or new workspace.",
        {
            "api_id": _API_ID,
            "workspace_id": _workspace_ref("Existing workspace ID to migrate into."),
            "new_workspace_name": _string(
                "Name of a new workspace to create instead of workspace_id."
            ),
            "git_path": _string(
                "For Git-connected mono-repos, the absolute repo path of the API files."
            ),
        },
        ["api_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_api_spec_migration",
        "Get the status of an API's migration to Spec Hub.",
        {"api_id": _API_ID},
        ["api_id"],
        "read",
    ),
    # --- Spec Hub ---
    _cap(
        "postman.list_specs",
        "List the Spec Hub specifications in a workspace.",
        {"workspace_id": _workspace_ref(), "cursor": _cursor(), "limit": _limit()},
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.create_spec",
        "Create a single or multi-file Spec Hub specification.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("Specification name.", minLength=1),
            "type": _string(
                "Specification format.",
                enum=[
                    "OPENAPI:2.0",
                    "OPENAPI:3.0",
                    "OPENAPI:3.1",
                    "ASYNCAPI:2.0",
                    "ASYNCAPI:3.0",
                    "PROTOBUF:2",
                    "PROTOBUF:3",
                    "GRAPHQL",
                    "SMITHY:2.0",
                ],
            ),
            "files": {
                "type": "array",
                "description": "Files as {path, content}. For multi-file specs set type ROOT on one.",
                "items": {
                    "type": "object",
                    "required": ["path", "content"],
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                        "type": {"type": "string", "enum": ["DEFAULT", "ROOT"]},
                    },
                },
                "minItems": 1,
            },
        },
        ["workspace_id", "name", "type", "files"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_spec",
        "Get a specification's name, type, and file format.",
        {"spec_id": _SPEC_ID},
        ["spec_id"],
        "read",
    ),
    _cap(
        "postman.update_spec",
        "Rename a specification.",
        {"spec_id": _SPEC_ID, "name": _string("New specification name.", minLength=1)},
        ["spec_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_spec",
        "Delete a specification.",
        {"spec_id": _SPEC_ID},
        ["spec_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_spec_definition",
        "Get the full resolved definition of an OpenAPI or AsyncAPI specification.",
        {"spec_id": _SPEC_ID},
        ["spec_id"],
        "read",
    ),
    _cap(
        "postman.list_spec_files",
        "List the files in a specification.",
        {"spec_id": _SPEC_ID},
        ["spec_id"],
        "read",
    ),
    _cap(
        "postman.get_spec_file",
        "Get the contents of a specification file.",
        {"spec_id": _SPEC_ID, "file_path": _SPEC_FILE},
        ["spec_id", "file_path"],
        "read",
    ),
    _cap(
        "postman.create_spec_file",
        "Add a file to a specification. Slashes in the path create folders.",
        {
            "spec_id": _SPEC_ID,
            "file_path": _string("New file path, e.g. components/schemas.json."),
            "content": _string("The file's contents as a string."),
        },
        ["spec_id", "file_path", "content"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_spec_file",
        "Change one property of a spec file: its name, its root type, or its content.",
        {
            "spec_id": _SPEC_ID,
            "file_path": _SPEC_FILE,
            "name": _string("New file name."),
            "type": _string("Mark as ROOT or DEFAULT file.", enum=["DEFAULT", "ROOT"]),
            "content": _string("New file contents as a string."),
        },
        ["spec_id", "file_path"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_spec_file",
        "Delete a file from a specification.",
        {"spec_id": _SPEC_ID, "file_path": _SPEC_FILE},
        ["spec_id", "file_path"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_spec_version_tags",
        "List a specification's version tags.",
        {"spec_id": _SPEC_ID, "cursor": _cursor(), "limit": _limit()},
        ["spec_id"],
        "read",
    ),
    _cap(
        "postman.create_spec_version_tag",
        "Tag the current state of a specification as a version.",
        {"spec_id": _SPEC_ID, "name": _string("Version tag name.", minLength=1)},
        ["spec_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_spec_version_tag",
        "Get the files and folders captured by a spec version tag.",
        {
            "spec_id": _SPEC_ID,
            "tag_id": _string("Version tag ID from list_spec_version_tags."),
        },
        ["spec_id", "tag_id"],
        "read",
    ),
    _cap(
        "postman.list_spec_generated_collections",
        "List the collections generated from a specification.",
        {"spec_id": _SPEC_ID, "cursor": _cursor(), "limit": _limit()},
        ["spec_id"],
        "read",
    ),
    _cap(
        "postman.update_spec_sync_options",
        "Change how a spec's generated collection syncs examples and orphaned requests.",
        {
            "spec_id": _SPEC_ID,
            "collection_id": _string(
                "Generated collection ID from list_spec_generated_collections."
            ),
            "sync_examples": {
                "type": "boolean",
                "description": "Keep examples in sync between spec and collection.",
            },
            "delete_orphaned_requests": {
                "type": "boolean",
                "description": "Delete requests that no longer exist in the source on sync.",
            },
        },
        ["spec_id", "collection_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.sync_spec_with_collection",
        "Update a specification from changes in its generated collection. Runs async.",
        {
            "spec_id": _SPEC_ID,
            "collection_uid": _collection_ref("Generated collection UID to sync from."),
        },
        ["spec_id", "collection_uid"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.sync_collection_with_spec",
        "Update a generated collection from changes in its specification. Runs async.",
        {
            "collection_uid": _collection_ref("Generated collection UID to update."),
            "spec_id": _SPEC_ID,
        },
        ["collection_uid", "spec_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.generate_spec_from_collection",
        "Generate an OpenAPI specification from a collection. Runs async.",
        {
            "collection_uid": _collection_ref(),
            "name": _string("Name for the generated specification.", minLength=1),
            "type": _string(
                "OpenAPI version to generate.",
                enum=["OPENAPI:2.0", "OPENAPI:3.0", "OPENAPI:3.1"],
            ),
            "format": _string("Output format.", enum=["JSON", "YAML"]),
        },
        ["collection_uid", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.generate_collection_from_spec",
        "Generate a collection from an OpenAPI or Smithy specification. Runs async.",
        {
            "spec_id": _SPEC_ID,
            "name": _string("Name for the generated collection.", minLength=1),
            "options": {
                "type": "object",
                "description": "Converter options. Omit any to keep Postman's defaults.",
                "properties": {
                    "requestNameSource": _string(
                        "Name requests from the schema or the URL.",
                        enum=["Fallback", "URL"],
                    ),
                    "indentCharacter": _string(
                        "Indent character in generated bodies.", enum=["Tab", "Space"]
                    ),
                    "folderStrategy": _string(
                        "Build folders from spec paths or tags.", enum=["Paths", "Tags"]
                    ),
                    "includeAuthInfoInExample": {
                        "type": "boolean",
                        "description": "Include auth parameters in example requests.",
                    },
                    "enableOptionalParameters": {
                        "type": "boolean",
                        "description": "Enable optional parameters in requests.",
                    },
                    "keepImplicitHeaders": {
                        "type": "boolean",
                        "description": "Keep implicit headers from the spec.",
                    },
                    "includeDeprecated": {
                        "type": "boolean",
                        "description": "Include deprecated operations and parameters.",
                    },
                    "alwaysInheritAuthentication": {
                        "type": "boolean",
                        "description": "Requests always inherit auth from the collection.",
                    },
                    "nestedFolderHierarchy": {
                        "type": "boolean",
                        "description": "Nest folders by the order of each endpoint's tags.",
                    },
                },
            },
        },
        ["spec_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_collection_generated_specs",
        "List the specifications generated from a collection.",
        {"collection_uid": _collection_ref()},
        ["collection_uid"],
        "read",
    ),
    _cap(
        "postman.get_spec_task",
        "Get the status of an async spec generation or sync task.",
        {
            "element_type": _string(
                "Where the task started: collections or specs.",
                enum=["collections", "specs"],
            ),
            "element_id": _string("Collection UID or spec ID the task was started on."),
            "task_id": _string("Task ID from a generate or sync call."),
        },
        ["element_type", "element_id", "task_id"],
        "read",
    ),
    # --- Collection documentation ---
    _cap(
        "postman.publish_collection_documentation",
        "Publish a collection's documentation publicly to anyone with the link.",
        {
            "collection_uid": _collection_ref(),
            "custom_color": {
                "type": "object",
                "description": "Theme hex colors: highlight, rightSidebar, topBar.",
            },
            "customization": {
                "type": "object",
                "description": "Docs customization: metaTags and appearance settings.",
            },
            "environment_uid": _environment_ref(
                "Environment UID to publish. Its initial values become public."
            ),
            "documentation_layout": _string(
                "Layout style.", enum=["classic-single-column", "classic-double-column"]
            ),
        },
        ["collection_uid", "custom_color", "customization"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.unpublish_collection_documentation",
        "Unpublish a collection's public documentation.",
        {"collection_uid": _collection_ref()},
        ["collection_uid"],
        "write",
        destructive=True,
    ),
    # --- Teams ---
    _cap(
        "postman.list_teams",
        "List the teams in your Postman organization.",
        {
            "cursor": _cursor(),
            "limit": _limit(),
            "settings": {"type": "boolean", "description": "Include team settings."},
            "user_roles": {
                "type": "boolean",
                "description": "Include each team's user roles.",
            },
            "use_scim_ids": _SCIM_IDS,
        },
        [],
        "read",
    ),
    _cap(
        "postman.create_team",
        "Create a team in your Postman organization.",
        {
            "name": _string(
                "Team name. Letters, digits, and spaces only.", minLength=1
            ),
            "description": _string("Team description."),
            "use_scim_ids": _SCIM_IDS,
        },
        ["name"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_team",
        "Get a team's details, optionally with members or user roles.",
        {
            "team_id": _TEAM_ID,
            "include": _string("Extra data to include.", enum=["members", "userRoles"]),
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id"],
        "read",
    ),
    _cap(
        "postman.update_team",
        "Rename a team. The name must be unique in the organization.",
        {
            "team_id": _TEAM_ID,
            "name": _string(
                "New team name. Letters, digits, and spaces only.", minLength=1
            ),
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id", "name"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_team_settings",
        "Get a team's member and collaborator approval settings.",
        {"team_id": _TEAM_ID},
        ["team_id"],
        "read",
    ),
    _cap(
        "postman.update_team_settings",
        "Change whether admins must approve new members or collaborators.",
        {
            "team_id": _TEAM_ID,
            "approve_new_members": _string(
                "Require admin approval for new team members.",
                enum=["enabled", "disabled"],
            ),
            "approve_new_collaborators": _string(
                "Require approval before collaborators access team workspaces.",
                enum=["enabled", "disabled"],
            ),
        },
        ["team_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_team_access_requests",
        "List a team's pending access requests.",
        {
            "team_id": _TEAM_ID,
            "cursor": _cursor(),
            "limit": _limit(),
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id"],
        "read",
    ),
    _cap(
        "postman.create_team_access_request",
        "Request to join a team, add members, or upgrade a role.",
        {
            "team_id": _TEAM_ID,
            "entities": _TEAM_ENTITIES,
            "role": _string(
                "Team role to request.",
                enum=[
                    "TEAM_MANAGER",
                    "TEAM_DEVELOPER",
                    "TEAM_GUEST_DEVELOPER",
                    "TEAM_GUEST_VIEWER",
                    "TEAM_PARTNER_MANAGER",
                    "TEAM_PARTNER_LEAD",
                    "TEAM_GUEST",
                    "TEAM_PARTNER",
                    "TEAM_COMMUNITY_MANAGER",
                ],
            ),
            "reason": _string("Why access is needed.", minLength=1),
            "request_type": _string(
                "Kind of request.",
                enum=["REQUEST_TO_ADD_MEMBERS", "REQUEST_TO_JOIN", "UPGRADE_ROLE"],
            ),
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id", "entities", "role", "reason", "request_type"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.respond_team_access_request",
        "Approve or deny a team access request.",
        {
            "team_id": _TEAM_ID,
            "request_id": {
                "type": "integer",
                "description": "Access request ID from list_team_access_requests.",
            },
            "action": _string("Decision.", enum=["approve", "deny"]),
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id", "request_id", "action"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.update_team_member_roles",
        "Add or remove team roles for users, groups, teams, or organizations.",
        {
            "team_id": _TEAM_ID,
            "add": {
                "type": "object",
                "description": "Roles to add, as {users, groups, orgs, teams} maps keyed by ID.",
            },
            "remove": {
                "type": "object",
                "description": "Roles to remove, as {users, groups, orgs, teams} maps keyed by ID.",
            },
            "use_scim_ids": _SCIM_IDS,
        },
        ["team_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.remove_team_members",
        "Remove users, groups, teams, or organizations from a team.",
        {"team_id": _TEAM_ID, "entities": _TEAM_ENTITIES, "use_scim_ids": _SCIM_IDS},
        ["team_id", "entities"],
        "admin",
        destructive=True,
    ),
    # --- Billing ---
    _cap(
        "postman.list_billing_accounts",
        "Get the team's Postman billing account, state, and billing email.",
        {},
        [],
        "read",
    ),
    _cap(
        "postman.list_account_invoices",
        "List paid invoices for a billing account.",
        {
            "account_id": _string("Billing account ID from list_billing_accounts."),
            "status": _string("Invoice status. Only PAID is supported.", enum=["PAID"]),
        },
        ["account_id"],
        "read",
    ),
    # --- Secret scanner ---
    _cap(
        "postman.search_detected_secrets",
        "Search secrets found by the Secret Scanner. Obfuscated values are masked.",
        {
            "resolved": {
                "type": "boolean",
                "description": "Only secrets that are resolved (true) or unresolved (false).",
            },
            "secret_types": {
                "type": "array",
                "description": "Secret type IDs from list_secret_types.",
                "items": {"type": "string"},
            },
            "statuses": {
                "type": "array",
                "description": "Resolution statuses to include.",
                "items": {"type": "string", "enum": _SECRET_RESOLUTIONS},
            },
            "resources": {
                "type": "array",
                "description": "Resources as {type, ids}. Cannot be used with workspace_ids.",
                "items": {"type": "object"},
            },
            "workspace_ids": {
                "type": "array",
                "description": "Workspace IDs from list_workspaces. Cannot be used with resources.",
                "items": {"type": "string"},
            },
            "workspace_visibilities": {
                "type": "array",
                "description": "Workspace visibilities to include.",
                "items": {"type": "string", "enum": ["team", "public"]},
            },
            "since": _string("Only secrets found after this ISO 8601 time."),
            "until": _string("Only secrets found before this ISO 8601 time."),
            "include": _string(
                "Pass meta.total to include the total count.", enum=["meta.total"]
            ),
            "limit": _limit(),
            "cursor": _cursor(),
        },
        [],
        "read",
    ),
    _cap(
        "postman.list_detected_secret_locations",
        "List where a detected secret appears in a workspace.",
        {
            "secret_id": _string("Secret ID from search_detected_secrets."),
            "workspace_id": _workspace_ref(),
            "resource_type": _string(
                "Only this resource type, e.g. collection, environment, or request."
            ),
            "since": _string("Only locations found after this ISO 8601 time."),
            "until": _string("Only locations found before this ISO 8601 time."),
            "limit": _limit(),
            "cursor": _cursor(),
        },
        ["secret_id", "workspace_id"],
        "read",
    ),
    _cap(
        "postman.list_secret_types",
        "List the secret types the Secret Scanner detects.",
        {},
        [],
        "read",
    ),
    _cap(
        "postman.update_detected_secret_resolution",
        "Set a detected secret's resolution, e.g. revoked or false positive.",
        {
            "secret_id": _string("Secret ID from search_detected_secrets."),
            "workspace_id": _workspace_ref("Workspace ID that holds the secret."),
            "resolution": _string("New resolution status.", enum=_SECRET_RESOLUTIONS),
        },
        ["secret_id", "workspace_id", "resolution"],
        "write",
        destructive=True,
    ),
    # --- API Catalog ---
    _cap(
        "postman.list_catalog_services",
        "List API Catalog services in a system environment.",
        {
            "system_environment_id": _SYSTEM_ENV_ID,
            "name": _string("Only services with this name."),
            "tags": _string("Comma-separated tag names to filter by."),
            "governance_group_id": _string(
                "Only services in this governance group ID from list_governance_groups."
            ),
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        ["system_environment_id"],
        "read",
    ),
    _cap(
        "postman.get_catalog_service",
        "Get a catalog service's health, traffic, compliance, and ownership.",
        {"service_id": _CATALOG_SERVICE_ID, "system_environment_id": _SYSTEM_ENV_ID},
        ["service_id", "system_environment_id"],
        "read",
    ),
    _catalog_runs_cap(
        "ci_runs",
        "List a catalog service's CI collection runs.",
        {
            "branch": _string("Only runs on this Git branch."),
            "workflow_name": _string("Only runs from this CI workflow."),
            "actor": _string("Only runs triggered by this CI user."),
            "repo_name": _string("Only runs from this repository name."),
            "repo_owner": _string("Only runs from this repository owner."),
            "sort": _string(
                "Sort as field:direction, e.g. timestamp:desc or duration:asc."
            ),
        },
    ),
    _catalog_runs_cap(
        "monitor_runs",
        "List a catalog service's scheduled monitor runs.",
        {
            "sort": _string(
                "Sort as field:direction on timestamp, duration, or failedAssertions."
            ),
        },
    ),
    _cap(
        "postman.list_catalog_service_endpoints",
        "List a catalog service's observed endpoints with latency and error metrics.",
        {
            "service_id": _CATALOG_SERVICE_ID,
            "system_environment_id": _SYSTEM_ENV_ID,
            "http_methods": _string("Comma-separated HTTP methods to filter by."),
            "hosts": _string("Comma-separated hostnames to filter by."),
            "response_codes": _string(
                "Comma-separated HTTP status codes to filter by."
            ),
            "search": _string("Only endpoints whose path matches this text."),
            "sort": _string(
                "Sort as field:direction on count, endpoint, p95LatencyMs, or errorRate."
            ),
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        ["service_id", "system_environment_id"],
        "read",
    ),
    _cap(
        "postman.list_catalog_service_spec_lints",
        "List a catalog service's spec lint runs and issue counts.",
        {
            "service_id": _CATALOG_SERVICE_ID,
            "spec_id": _string("Only lints for this spec ID from list_specs."),
            "severity": _string(
                "Minimum issue severity.", enum=["info", "warning", "error"]
            ),
            "status": _string(
                "Only passed or failed lints.", enum=["passed", "failed"]
            ),
            "sort": _string("Sort as field:direction on timestamp or errorCount."),
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        ["service_id"],
        "read",
    ),
    _cap(
        "postman.list_discovered_services",
        "List services discovered for the API Catalog.",
        {
            "discovery_source": _string(
                "Only services from this source.",
                enum=[
                    "api_gateway_app",
                    "insights_project",
                    "infra_watcher",
                    "public_api",
                ],
            ),
            "status": _string(
                "Comma-separated statuses: discovered, integrated, archived."
            ),
            "search": _string("Only services whose name contains this text."),
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        [],
        "read",
    ),
    _cap(
        "postman.get_discovered_service",
        "Get a discovered service's endpoints and base64 OpenAPI spec.",
        {
            "service_id": {
                "type": "string",
                "description": "Discovered service ID from list_discovered_services.",
                "x-enum-from": "postman.list_discovered_services",
                "x-enum-value-path": "$.services[*].id",
                "x-enum-label-path": "$.services[*].name",
            }
        },
        ["service_id"],
        "read",
    ),
    _cap(
        "postman.add_discovered_services",
        "Add up to 20 discovered services to the API Catalog.",
        {
            "services": {
                "type": "array",
                "description": "Services as {name, version, providerServiceId, description}.",
                "items": {
                    "type": "object",
                    "required": ["name"],
                    "properties": {
                        "name": {"type": "string"},
                        "version": {"type": "string"},
                        "providerServiceId": {"type": "string"},
                        "description": {"type": "string"},
                        "sourceEnvironment": {"type": "string"},
                    },
                },
                "minItems": 1,
                "maxItems": 20,
            }
        },
        ["services"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_system_environments",
        "List the team's API Catalog system environments.",
        {
            "is_production": {
                "type": "boolean",
                "description": "Only production environments when true.",
            },
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        [],
        "read",
    ),
    _cap(
        "postman.get_system_environment",
        "Get an API Catalog system environment.",
        {"system_environment_id": _SYSTEM_ENV_ID},
        ["system_environment_id"],
        "read",
    ),
    _cap(
        "postman.create_system_environment",
        "Create an API Catalog system environment, such as staging or production.",
        {
            "name": _string("Unique environment name.", minLength=1),
            "color": _string("Six-digit hex color, e.g. #1A73E8."),
            "label": _string("Lowercase identifier. Letters, digits, - and _ only."),
            "description": _string("Environment description."),
            "is_production": {
                "type": "boolean",
                "description": "Mark as a production environment.",
            },
        },
        ["name", "color"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_system_environment",
        "Update a system environment's name, color, description, or production flag.",
        {
            "system_environment_id": _SYSTEM_ENV_ID,
            "name": _string("New unique environment name."),
            "color": _string("Six-digit hex color."),
            "description": _string(
                "New description. Pass an empty string to clear it."
            ),
            "is_production": {
                "type": "boolean",
                "description": "Mark as a production environment.",
            },
        },
        ["system_environment_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_system_environment_associations",
        "List the workspace environments linked to a system environment.",
        {
            "system_environment_id": _SYSTEM_ENV_ID,
            "workspace_id": _workspace_ref("Only associations in this workspace."),
            "limit": _limit(100),
            "cursor": _cursor(),
        },
        ["system_environment_id"],
        "read",
    ),
    _cap(
        "postman.add_system_environment_associations",
        "Link workspace environments to a system environment.",
        {
            "system_environment_id": _SYSTEM_ENV_ID,
            "environment_uids": _ENVIRONMENT_UIDS,
            "allow_partial": {
                "type": "boolean",
                "description": "Skip ineligible environments instead of failing the whole call.",
            },
        },
        ["system_environment_id", "environment_uids"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.remove_system_environment_associations",
        "Unlink workspace environments from a system environment.",
        {
            "system_environment_id": _SYSTEM_ENV_ID,
            "environment_uids": _ENVIRONMENT_UIDS,
        },
        ["system_environment_id", "environment_uids"],
        "admin",
        destructive=True,
    ),
    # --- API governance ---
    _cap(
        "postman.list_custom_functions",
        "List the team's governance custom functions, without their code.",
        {"cursor": _cursor(), "limit": _limit()},
        [],
        "read",
    ),
    _cap(
        "postman.get_custom_function",
        "Get a governance custom function, optionally with its code.",
        {
            "custom_function_id": _CUSTOM_FUNCTION_ID,
            "include_content": _INCLUDE_CONTENT,
        },
        ["custom_function_id"],
        "read",
    ),
    _cap(
        "postman.create_custom_function",
        "Create a governance custom function for Spectral rulesets.",
        {
            "path": _string("Function path as functions/<name>.js."),
            "content": _string("JavaScript source, up to 500 KB."),
            "description": _string("Function description."),
        },
        ["path", "content"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_custom_function",
        "Update a custom function's path, description, or code.",
        {
            "custom_function_id": _CUSTOM_FUNCTION_ID,
            "path": _string("New path as functions/<name>.js."),
            "description": _string("New description."),
            "content": _string("New JavaScript source. Replaces the whole file."),
        },
        ["custom_function_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_custom_function",
        "Delete a governance custom function.",
        {"custom_function_id": _CUSTOM_FUNCTION_ID},
        ["custom_function_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_governance_groups",
        "List the team's governance groups.",
        {"cursor": _cursor(), "limit": _limit()},
        [],
        "read",
    ),
    _cap(
        "postman.create_governance_group",
        "Create a governance group for applying rulesets to workspaces.",
        {
            "name": _string("Unique group name.", minLength=1),
            "description": _string("Group description."),
        },
        ["name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_governance_group",
        "Rename a governance group or change its description.",
        {
            "governance_group_id": _GOVERNANCE_GROUP_ID,
            "name": _string("New group name."),
            "description": _string("New description."),
        },
        ["governance_group_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_governance_group",
        "Delete a governance group and its workspace and ruleset assignments.",
        {"governance_group_id": _GOVERNANCE_GROUP_ID},
        ["governance_group_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_governance_group_workspaces",
        "Workspaces whose APIs are checked against a governance group's rulesets.",
        {
            "governance_group_id": _GOVERNANCE_GROUP_ID,
            "cursor": _cursor(),
            "limit": _limit(),
        },
        ["governance_group_id"],
        "read",
    ),
    _cap(
        "postman.update_governance_group_workspaces",
        "Add workspaces to or remove them from a governance group.",
        {
            "governance_group_id": _GOVERNANCE_GROUP_ID,
            "add_workspace_ids": {
                "type": "array",
                "description": "Workspace IDs from list_workspaces to add.",
                "items": {"type": "string"},
            },
            "remove_workspace_ids": {
                "type": "array",
                "description": "Workspace IDs from list_governance_group_workspaces to remove.",
                "items": {"type": "string"},
            },
        },
        ["governance_group_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_governance_group_assignments",
        "List the rulesets assigned to a governance group.",
        {"governance_group_id": _GOVERNANCE_GROUP_ID},
        ["governance_group_id"],
        "read",
    ),
    _cap(
        "postman.list_rulesets",
        "List the team's custom and system governance rulesets, without content.",
        {"cursor": _cursor(), "limit": _limit()},
        [],
        "read",
    ),
    _cap(
        "postman.get_ruleset",
        "Get a governance ruleset, optionally with its rules content.",
        {"ruleset_id": _RULESET_ID, "include_content": _INCLUDE_CONTENT},
        ["ruleset_id"],
        "read",
    ),
    _cap(
        "postman.create_ruleset",
        "Create a Spectral governance ruleset.",
        {
            "name": _string(
                "Unique name. Letters, digits, -, _, and . only.", minLength=1
            ),
            "description": _string("Ruleset description.", minLength=1),
            "format": _string(
                "What the ruleset governs: API specs or workspaces.",
                enum=["spectral", "workspace"],
            ),
            "content": _string("Ruleset YAML or JSON, up to 500 KB."),
            "engine": _string("Rules engine (default spectral).", enum=["spectral"]),
        },
        ["name", "description", "format", "content"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_ruleset",
        "Update a custom ruleset's name, description, or content.",
        {
            "ruleset_id": _RULESET_ID,
            "name": _string("New ruleset name."),
            "description": _string("New description."),
            "content": _string("New ruleset content. Replaces the whole ruleset."),
        },
        ["ruleset_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_ruleset",
        "Delete a custom governance ruleset.",
        {"ruleset_id": _RULESET_ID},
        ["ruleset_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_ruleset_assignments",
        "List the governance groups a ruleset is assigned to.",
        {"ruleset_id": _RULESET_ID},
        ["ruleset_id"],
        "read",
    ),
    _cap(
        "postman.assign_ruleset",
        "Assign a ruleset to a governance group.",
        {"ruleset_id": _RULESET_ID, "governance_group_id": _GOVERNANCE_GROUP_ID},
        ["ruleset_id", "governance_group_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.unassign_ruleset",
        "Remove a ruleset from a governance group.",
        {"ruleset_id": _RULESET_ID, "governance_group_id": _GOVERNANCE_GROUP_ID},
        ["ruleset_id", "governance_group_id"],
        "write",
        destructive=True,
    ),
    # --- Components ---
    _cap(
        "postman.list_components",
        "List the components in the team's component library.",
        {
            "type": _string("Only this component type.", enum=_COMPONENT_TYPES),
            "status": _string("Only active or archived.", enum=["active", "archive"]),
            "has_versions": {
                "type": "boolean",
                "description": "Only components with published versions.",
            },
            "include": _COMPONENT_INCLUDE,
            "expand": _string(
                "Pass latestVersion to expand it.", enum=["latestVersion"]
            ),
        },
        [],
        "read",
    ),
    _cap(
        "postman.get_component",
        "Get a component, optionally with its latest version.",
        {
            "component_id": _COMPONENT_ID,
            "include": _COMPONENT_INCLUDE,
            "expand": _string(
                "Pass latestVersion to expand it.", enum=["latestVersion"]
            ),
        },
        ["component_id"],
        "read",
    ),
    _cap(
        "postman.create_component",
        "Create a reusable OpenAPI component with an initial draft.",
        {
            "name": _string(
                "Unique name. Letters, digits, -, _, and . only.", minLength=1
            ),
            "type": _string("OpenAPI version of the content.", enum=_COMPONENT_TYPES),
            "content": _string("Component content, up to 500 KB."),
            "format": _string("Content format (default YAML).", enum=["JSON", "YAML"]),
        },
        ["name", "type", "content"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_component",
        "Rename a component, or archive or reactivate it.",
        {
            "component_id": _COMPONENT_ID,
            "name": _string("New unique component name."),
            "status": _string("Lifecycle state.", enum=["active", "archive"]),
        },
        ["component_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_component_draft",
        "Get a component's unpublished draft content.",
        {"component_id": _COMPONENT_ID},
        ["component_id"],
        "read",
    ),
    _cap(
        "postman.update_component_draft",
        "Replace a component's draft content or format.",
        {
            "component_id": _COMPONENT_ID,
            "content": _string("New draft content, up to 500 KB."),
            "format": _string("Content format.", enum=["JSON", "YAML"]),
        },
        ["component_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_component_versions",
        "List a component's published versions.",
        {"component_id": _COMPONENT_ID, "include_content": _INCLUDE_CONTENT},
        ["component_id"],
        "read",
    ),
    _cap(
        "postman.get_component_version",
        "Get a published component version.",
        {
            "component_id": _COMPONENT_ID,
            "version_id": _string("Version ID from list_component_versions."),
            "include_content": _INCLUDE_CONTENT,
        },
        ["component_id", "version_id"],
        "read",
    ),
    _cap(
        "postman.create_component_version",
        "Publish a component's current draft as a new version.",
        {
            "component_id": _COMPONENT_ID,
            "label": _string(
                "Version label, e.g. 1.2.0. Up to 60 characters.", minLength=1
            ),
        },
        ["component_id", "label"],
        "write",
        destructive=True,
    ),
    # --- Packages ---
    _cap(
        "postman.list_packages",
        "List the team's Package Library packages, without scripts.",
        {"limit": _limit(), "cursor": _cursor()},
        [],
        "read",
    ),
    _cap(
        "postman.get_package",
        "Get a package's metadata and index script.",
        {"package_id": _PACKAGE_ID},
        ["package_id"],
        "read",
    ),
    _cap(
        "postman.create_package",
        "Create a Package Library package with an index script.",
        {
            "workspace_id": _workspace_ref(),
            "name": _string("Import name. Stored in lowercase.", minLength=1),
            "description": _string("Package description. Printable ASCII only."),
            "script": _string("Initial index script source."),
        },
        ["workspace_id", "name"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_package",
        "Update a package's description or index script.",
        {
            "package_id": _PACKAGE_ID,
            "description": _string("New description. May be empty."),
            "script": _string("New index script source. May be empty."),
        },
        ["package_id"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_package",
        "Delete a package and its index script.",
        {"package_id": _PACKAGE_ID},
        ["package_id"],
        "admin",
        destructive=True,
    ),
    # --- SDKs ---
    _cap(
        "postman.list_sdks",
        "List generated SDKs in a workspace and their build status.",
        {
            "workspace_id": _workspace_ref(),
            "sdk_ids": {
                "type": "array",
                "description": "Only these SDK IDs. Other filters are ignored when set.",
                "items": {"type": "string"},
            },
            "build_status": _string(
                "Only this build status.",
                enum=["queued", "in_progress", "succeeded", "failed"],
            ),
            "language": _string("Only this language.", enum=_SDK_LANGUAGES),
            "source_id": _string("Only SDKs from this collection UID or spec ID."),
            "cursor": _cursor(),
            "limit": _limit(25),
        },
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.get_sdk",
        "Get an SDK and its build status.",
        {"sdk_id": _SDK_ID},
        ["sdk_id"],
        "read",
    ),
    _cap(
        "postman.create_sdk",
        "Start generating an SDK in one language from a collection or spec.",
        {
            **_SDK_SOURCE,
            "language": _string("Target language.", enum=_SDK_LANGUAGES),
            "sdk_version": _string(
                "SDK version override. Defaults to the next version."
            ),
            "authors": {
                "type": "array",
                "description": "Package authors as {name, email}.",
                "items": {
                    "type": "object",
                    "required": ["name"],
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                    },
                },
            },
            "retry": {
                "type": "object",
                "description": "Retry settings baked into the generated HTTP client.",
            },
            "language_options": {
                "type": "object",
                "description": "Options for the chosen language, sent as <language>Options.",
            },
        },
        ["source_type", "source_id", "language"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.delete_sdk",
        "Delete an SDK and its stored archive.",
        {"sdk_id": _SDK_ID},
        ["sdk_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.get_sdk_download_url",
        "Get a short-lived signed URL to download an SDK's zip archive.",
        {"sdk_id": _SDK_ID},
        ["sdk_id"],
        "read",
    ),
    _cap(
        "postman.list_sdk_git_connections",
        "List SDK Git repository connections in a workspace.",
        {
            "workspace_id": _workspace_ref(),
            "source_id": _string(
                "Only connections for this collection UID or spec ID."
            ),
            "language": _string("Only this language.", enum=_SDK_LANGUAGES),
            "status": _string(
                "Only this status.", enum=["active", "disconnected", "inaccessible"]
            ),
            "repository_url": _string("Only connections to this repository URL."),
            "cursor": _cursor(),
            "limit": _limit(25),
        },
        ["workspace_id"],
        "read",
    ),
    _cap(
        "postman.get_sdk_git_connection",
        "Get an SDK Git connection and its latest SDK pull request.",
        {"git_connection_id": _GIT_CONNECTION_ID},
        ["git_connection_id"],
        "read",
    ),
    _cap(
        "postman.create_sdk_git_connection",
        "Connect a collection or spec to a Git repository for one SDK language.",
        {
            **_SDK_SOURCE,
            "language": _string("Target language.", enum=_SDK_LANGUAGES),
            "repository_url": _string("Target Git repository URL."),
            "target_branch": _string("Branch to publish to (default main)."),
            "auto_update_pull_requests": {
                "type": "boolean",
                "description": "Open pull requests automatically when the source changes.",
            },
        },
        ["source_type", "source_id", "language", "repository_url"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.update_sdk_git_connection",
        "Connect or disconnect an SDK Git connection, or toggle auto pull requests.",
        {
            "git_connection_id": _GIT_CONNECTION_ID,
            "status": _string("New state.", enum=["active", "disconnected"]),
            "auto_update_pull_requests": {
                "type": "boolean",
                "description": "Open pull requests automatically when the source changes.",
            },
        },
        ["git_connection_id", "status"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.list_sdk_git_connection_pull_requests",
        "List the SDK update pull requests opened by a Git connection.",
        {
            "git_connection_id": _GIT_CONNECTION_ID,
            "status": _string("Only this status.", enum=["open", "merged", "closed"]),
            "cursor": _cursor(),
            "limit": _limit(25),
        },
        ["git_connection_id"],
        "read",
    ),
    # --- Private API Network ---
    _cap(
        "postman.list_private_network_workspaces",
        "Workspaces published to the team's Private API Network, with who added them.",
        {
            "type": _string("Only this element type.", enum=["workspace"]),
            "name": _string("Only workspaces whose name contains this text."),
            "summary": _string("Only workspaces whose summary contains this text."),
            "description": _string(
                "Only workspaces whose description contains this text."
            ),
            "since": _string("Only workspaces created after this ISO 8601 time."),
            "until": _string("Only workspaces created before this ISO 8601 time."),
            "added_by": {
                "type": "integer",
                "description": "Only workspaces published by this user ID from list_users.",
            },
            "created_by": {
                "type": "integer",
                "description": "Only workspaces created by this user ID from list_users.",
            },
            "sort": _string(
                "Sort field. Pair with direction.", enum=["createdAt", "updatedAt"]
            ),
            "direction": _string("Sort order. Pair with sort.", enum=["asc", "desc"]),
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Rows to skip.",
            },
            "limit": _limit(1000),
        },
        [],
        "read",
    ),
    _cap(
        "postman.add_private_network_workspace",
        "Publish a workspace to the team's Private API Network.",
        {"workspace_id": _workspace_ref()},
        ["workspace_id"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.list_private_network_requests",
        "List requests to add workspaces to the Private API Network.",
        {
            "type": _string("Only requests for this element type.", enum=["workspace"]),
            "status": _string("Only pending or denied.", enum=["pending", "denied"]),
            "requested_by": {
                "type": "integer",
                "description": "Only requests from this user ID from list_users.",
            },
            "name": _string("Only workspaces whose name contains this text."),
            "since": _string("Only requests after this ISO 8601 time."),
            "until": _string("Only requests before this ISO 8601 time."),
            "sort": _string(
                "Sort field. Pair with direction.", enum=["createdAt", "updatedAt"]
            ),
            "direction": _string("Sort order. Pair with sort.", enum=["asc", "desc"]),
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Rows to skip.",
            },
            "limit": _limit(1000),
        },
        [],
        "read",
    ),
    _cap(
        "postman.respond_private_network_request",
        "Approve or deny a request to add a workspace to the Private API Network.",
        {
            "request_id": {
                "type": "integer",
                "description": "Request ID from list_private_network_requests.",
            },
            "status": _string("Decision.", enum=["approved", "denied"]),
            "message": _string("Reason shown to the requester when denying."),
        },
        ["request_id", "status"],
        "admin",
        destructive=True,
    ),
    _cap(
        "postman.remove_private_network_workspace",
        "Remove a workspace from the Private API Network. The workspace is kept.",
        {"workspace_id": _workspace_ref()},
        ["workspace_id"],
        "admin",
        destructive=True,
    ),
    # --- Context Graph, audit, search, analytics ---
    _cap(
        "postman.ask_context_graph",
        "Ask a question about the team's Context Graph. Runs async; poll get_context_graph_ask.",
        {
            "query": _string("Natural-language question.", minLength=1),
            "include_answer": {
                "type": "boolean",
                "description": "Include a prose answer in the result (default true).",
            },
        },
        ["query"],
        "write",
        destructive=True,
    ),
    _cap(
        "postman.get_context_graph_ask",
        "Get a Context Graph ask's status and result.",
        {"ask_id": _string("Ask ID from ask_context_graph.")},
        ["ask_id"],
        "read",
    ),
    _cap(
        "postman.list_audit_actions",
        "List every audit log event action Postman records.",
        {},
        [],
        "read",
    ),
    _cap(
        "postman.list_audit_logs",
        "Team audit events with actor, action, IP, user agent, and timestamp.",
        {
            "user_id": {
                "type": "integer",
                "description": "Only events for this user ID from list_users.",
                "x-enum-from": "postman.list_users",
                "x-enum-value-path": "$.users[*].id",
                "x-enum-label-path": "$.users[*].name",
            },
            "action": _picker(
                "list_audit_actions",
                "actions",
                "Only this action code from list_audit_actions.",
                value="code",
            ),
            "since": _string("Only events after this date, as YYYY-MM-DD."),
            "until": _string("Only events before this date, as YYYY-MM-DD."),
            "limit": _limit(),
            "cursor": _cursor(),
            "order_by": _string(
                "Sort order by time (default desc).", enum=["asc", "desc"]
            ),
        },
        [],
        "read",
    ),
    _cap(
        "postman.search_resources",
        "Search Postman for workspaces, collections, requests, specs, and more.",
        {
            "element_type": _string(
                "Kind of resource to find.",
                enum=[
                    "requests",
                    "collections",
                    "workspaces",
                    "environments",
                    "documents",
                    "flows",
                    "specs",
                ],
            ),
            "q": _string("Search text. Not case-sensitive."),
            "ownership": _string(
                "Whose resources to search (default organization).",
                enum=["organization", "external", "all"],
            ),
            "filters": {
                "type": "array",
                "description": "Filter conditions, all must match, e.g. {visibility: {$eq: public}}.",
                "items": {"type": "object"},
            },
            "limit": _limit(),
            "cursor": _cursor(),
        },
        ["element_type"],
        "read",
    ),
    _cap(
        "postman.get_analytics",
        "Get usage analytics for a resource and metric, e.g. workspace active users.",
        {
            "resource": _string(
                "Resource to report on.",
                enum=[
                    "user",
                    "team",
                    "workspace",
                    "ai",
                    "api_development",
                    "api_testing",
                    "api_production",
                    "api_distribution",
                    "api_management",
                ],
            ),
            "metrics": _string("Metric for the resource, from get_analytics_metadata."),
            "view": _string("Detail level.", enum=["detailed", "summary", "trend"]),
            "duration": _string(
                "Time window.",
                enum=[
                    "last_7_days",
                    "last_30_days",
                    "last_month",
                    "last_6_months",
                    "last_180_days",
                    "last_1_year",
                ],
            ),
            "period": _string("Single month or day as YYYY-MM or YYYY-MM-DD."),
            "workspace_type": _string("Comma-separated: internal, public, partner."),
            "user_id": _string(
                "Comma-separated user IDs. For the user_requests metric."
            ),
            "request_id": _string(
                "Comma-separated userId-requestId values. For user_requests."
            ),
            "response_status": _string(
                "Comma-separated HTTP status codes. For user_requests."
            ),
            "attention_type": _string(
                "Comma-separated issue types. For needs_attention."
            ),
            "user_type": _string(
                "Only new or returning users.", enum=["new", "returning"]
            ),
            "entity_type": _string(
                "Only this entity type.",
                enum=[
                    "collection",
                    "specification",
                    "mock",
                    "flow",
                    "sdk-collection",
                    "sdk-specification",
                ],
            ),
            "limit": _limit(),
            "offset": {"type": "integer", "minimum": 0, "description": "Rows to skip."},
        },
        ["resource", "metrics"],
        "read",
    ),
    _cap(
        "postman.get_analytics_metadata",
        "List the analytics resources and metrics get_analytics accepts.",
        {
            "include": _string("Comma-separated extras: parameters, response."),
            "resources": _string(
                "Comma-separated resources: user, workspace, team, ai."
            ),
            "metrics": _string("Comma-separated metric names to describe."),
        },
        [],
        "read",
    ),
]


def _sync_scope_options(capabilities):
    options = {
        so["scope"]: so for cap in capabilities for so in cap.get("scope_options", [])
    }
    for cap in capabilities:
        for scope in cap.get("required_scopes", []):
            listed = options[scope]["capabilities"]
            if cap["capability_id"] not in listed:
                listed.append(cap["capability_id"])


_sync_scope_options(CAPABILITIES)
