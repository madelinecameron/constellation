"""Docker Hub capability declarations.

Docker Hub PAT scopes are global action tiers (Read-only, Read & Write,
Read+Write+Delete) applied across every repo the user owns. There's no
per-repo OAuth scope, so capability-level deny is the operator's main
permissioning lever. Destructive operations are flagged via
``destructive: True``.
"""

_NAMESPACE = {
    "type": "string",
    "x-enum-from": "docker_hub.list_namespaces",
    "x-enum-value-path": "$.namespaces[*]",
    "x-enum-label-path": "$.namespaces[*]",
    "description": "User or organization slug owning the repo (e.g. 'library' or 'acme').",
}

_REPOSITORY_NAME = {
    "type": "string",
    "x-enum-from": "docker_hub.list_repositories",
    "x-enum-from-args": {"namespace": "$param:namespace"},
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "x-enum-depends-on": ["namespace"],
    "description": "Repository name within the namespace (e.g. 'nginx' for library/nginx).",
}

_ORG_NAME = {
    "type": "string",
    "x-enum-from": "docker_hub.list_orgs",
    "x-enum-value-path": "$.results[*].orgname",
    "x-enum-label-path": "$.results[*].orgname",
    "description": "Organization slug. Pick from organizations the authenticated user belongs to.",
}

_TEAM_NAME = {
    "type": "string",
    "x-enum-from": "docker_hub.list_org_teams",
    "x-enum-from-args": {"org_name": "$param:org_name"},
    "x-enum-value-path": "$.results[*].name",
    "x-enum-label-path": "$.results[*].name",
    "x-enum-depends-on": ["org_name"],
    "description": "Team name within the organization. Use list_org_teams to discover.",
}

_ORG_MEMBER_USERNAME = {
    "type": "string",
    "x-enum-from": "docker_hub.list_org_members",
    "x-enum-from-args": {"org_name": "$param:org_name"},
    "x-enum-value-path": "$.results[*].username",
    "x-enum-label-path": "$.results[*].username",
    "x-enum-depends-on": ["org_name"],
    "description": "Docker ID of an org member. Pick from list_org_members.",
}

_TEAM_MEMBER_USERNAME = {
    "type": "string",
    "x-enum-from": "docker_hub.list_team_members",
    "x-enum-from-args": {
        "org_name": "$param:org_name",
        "team_name": "$param:team_name",
    },
    "x-enum-value-path": "$.results[*].username",
    "x-enum-label-path": "$.results[*].username",
    "x-enum-depends-on": ["org_name", "team_name"],
    "description": "Docker ID of a team member. Pick from list_team_members.",
}

_INVITE_ID = {
    "type": "string",
    "x-enum-from": "docker_hub.list_org_invites",
    "x-enum-from-args": {"org_name": "$param:org_name"},
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].invitee",
    "x-enum-depends-on": ["org_name"],
    "description": "Invite UUID. Pick from list_org_invites.",
}

_ORG_ACCESS_TOKEN_ID = {
    "type": "string",
    "x-enum-from": "docker_hub.list_org_access_tokens",
    "x-enum-from-args": {"org_name": "$param:org_name"},
    "x-enum-value-path": "$.results[*].id",
    "x-enum-label-path": "$.results[*].label",
    "x-enum-depends-on": ["org_name"],
    "description": "Organization access token ID. Pick from list_org_access_tokens.",
}

_PAT_UUID = {
    "type": "string",
    "x-enum-from": "docker_hub.list_personal_access_tokens",
    "x-enum-value-path": "$.results[*].uuid",
    "x-enum-label-path": "$.results[*].token_label",
    "description": "Personal access token UUID. Pick from list_personal_access_tokens.",
}

_ROLE = {
    "type": "string",
    "description": "Role name: 'owner', 'editor', 'member', or a custom role's name identifier.",
}

_TAG = {
    "type": "string",
    "description": "Tag name (e.g. 'latest', 'v1.2.3'). Use list_tags to discover.",
}

_PAGE = {
    "type": "integer",
    "minimum": 1,
    "default": 1,
    "description": "1-indexed page number (Docker Hub uses standard DRF pagination).",
}

_PAGE_SIZE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
    "description": "Results per page (max 100).",
}


CAPABILITIES = [
    {
        "capability_id": "docker_hub.whoami",
        "provider": "docker_hub",
        "description": "Identity of the authenticated Docker Hub user.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_namespaces",
        "provider": "docker_hub",
        "description": "List namespaces the user belongs to (their own login plus any orgs).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_repositories",
        "provider": "docker_hub",
        "description": "List repositories under a namespace.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace"],
            "properties": {
                "namespace": _NAMESPACE,
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
                "name": {
                    "type": "string",
                    "description": "Partial match filter on repository name (e.g. 'api').",
                },
                "ordering": {
                    "type": "string",
                    "enum": [
                        "name",
                        "-name",
                        "last_updated",
                        "-last_updated",
                        "pull_count",
                        "-pull_count",
                    ],
                    "description": "Sort field. Prefix with '-' for descending order.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_repository",
        "provider": "docker_hub",
        "description": "Repository metadata: description, visibility, last push, pull count.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.create_repository",
        "provider": "docker_hub",
        "description": "Create a new repository under a namespace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "name"],
            "properties": {
                "namespace": _NAMESPACE,
                "name": {
                    "type": "string",
                    "pattern": "^[a-z0-9][a-z0-9_-]*$",
                    "maxLength": 255,
                    "description": "New repo slug. Lowercase, digits, hyphen, underscore (e.g. 'web-api').",
                },
                "description": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Short summary shown in repo listings (max 100 chars).",
                },
                "full_description": {
                    "type": "string",
                    "description": "Long README-style description (Markdown).",
                },
                "is_private": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to create a private repo; false for public.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_repository",
        "provider": "docker_hub",
        "description": "Edit a repository's short and full descriptions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "description": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New short summary (max 100 chars).",
                },
                "full_description": {
                    "type": "string",
                    "description": "New long Markdown description.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.set_repository_visibility",
        "provider": "docker_hub",
        "description": "Toggle a repository between public and private.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "is_private"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "is_private": {
                    "type": "boolean",
                    "description": "True to make private, false to make public.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_repository",
        "provider": "docker_hub",
        "description": "Delete a repository and free its name (irreversible).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_tags",
        "provider": "docker_hub",
        "description": "List image tags on a repository.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "name": {
                    "type": "string",
                    "description": "Substring filter on tag name (e.g. 'v1' matches 'v1.2.3').",
                },
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_tag",
        "provider": "docker_hub",
        "description": "Inspect a single tag including its multi-arch manifest list.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "tag"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "tag": {
                    "type": "string",
                    "description": "Tag name (e.g. 'latest', 'v1.2.3').",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_tag",
        "provider": "docker_hub",
        "description": "Delete a specific tag from a repository.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "tag"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "tag": {
                    "type": "string",
                    "description": "Tag name to delete (e.g. 'v1.2.3').",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.search_repositories",
        "provider": "docker_hub",
        "description": "Search Docker Hub's public repository index.",
        "parameter_schema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Free-text search term (matches name and description).",
                },
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_orgs",
        "provider": "docker_hub",
        "description": "Organizations the authenticated user belongs to.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_org_teams",
        "provider": "docker_hub",
        "description": "Teams within an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
                "username": {
                    "type": "string",
                    "description": "Only return teams this Docker ID belongs to.",
                },
                "search": {
                    "type": "string",
                    "description": "Filter teams by name (partial match).",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_team_members",
        "provider": "docker_hub",
        "description": "Members of a team within an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
                "search": {
                    "type": "string",
                    "description": "Filter members by username, full name or email.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_image_manifest",
        "provider": "docker_hub",
        "description": "Fetch the OCI image manifest for a tag (resolves digest to layer list).",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "tag"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "tag": {
                    "type": "string",
                    "description": "Tag name to resolve (e.g. 'latest').",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_repository_vulnerabilities",
        "provider": "docker_hub",
        "description": "Docker Scout vulnerability summary for a repo's latest scan.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "page": _PAGE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_repository_download_count",
        "provider": "docker_hub",
        "description": "Pull count and last-updated timestamp for a repository.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_repository_webhooks",
        "provider": "docker_hub",
        "description": "List push webhooks configured on a repository.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.create_repository_webhook",
        "provider": "docker_hub",
        "description": "Add a push webhook to a repository.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "name", "webhook_url"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "name": {
                    "type": "string",
                    "description": "Webhook label shown in the Docker Hub UI.",
                },
                "webhook_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS URL Docker Hub POSTs to on each push event.",
                },
                "expect_final_callback": {
                    "type": "boolean",
                    "description": "True to require a follow-up callback from the receiver.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_repository_webhook",
        "provider": "docker_hub",
        "description": "Remove a webhook from a repository.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "webhook_id"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "webhook_id": {
                    "type": "integer",
                    "x-enum-from": "docker_hub.list_repository_webhooks",
                    "x-enum-from-args": {
                        "namespace": "$param:namespace",
                        "repository_name": "$param:repository_name",
                    },
                    "x-enum-value-path": "$.results[*].id",
                    "x-enum-label-path": "$.results[*].name",
                    "x-enum-depends-on": ["namespace", "repository_name"],
                    "description": "Numeric webhook id from list_repository_webhooks.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_personal_access_tokens",
        "provider": "docker_hub",
        "description": "List the caller's PAT metadata (name, scopes, last-used). Token plaintext is never returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_repository_collaborators",
        "provider": "docker_hub",
        "description": "List per-repo collaborators on a user-owned repository.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_personal_access_token",
        "provider": "docker_hub",
        "description": "Get one personal access token's metadata. Token plaintext is never returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["uuid"],
            "properties": {"uuid": _PAT_UUID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_personal_access_token",
        "provider": "docker_hub",
        "description": "Rename, activate or deactivate a personal access token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["uuid"],
            "properties": {
                "uuid": _PAT_UUID,
                "token_label": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "New friendly name for the token, up to 100 characters.",
                },
                "is_active": {
                    "type": "boolean",
                    "description": "False to deactivate the token, true to reactivate it.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_personal_access_token",
        "provider": "docker_hub",
        "description": "Permanently delete a personal access token (irreversible).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["uuid"],
            "properties": {"uuid": _PAT_UUID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.check_repository",
        "provider": "docker_hub",
        "description": "Return {exists} for a repo. False if it is missing or hidden from the caller.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.check_tag",
        "provider": "docker_hub",
        "description": "Return {exists} for one tag. False if the tag is missing or hidden from the caller.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "tag"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "tag": _TAG,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.check_repository_tags",
        "provider": "docker_hub",
        "description": "Return {has_tags}: whether a repo has any pushed tags. False if hidden from the caller.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_repository_immutable_tags",
        "provider": "docker_hub",
        "description": "Turn immutable tags on or off for a repository and set the tag rules.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "immutable_tags"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "immutable_tags": {
                    "type": "boolean",
                    "description": "True to block overwriting matching tags, false to allow it.",
                },
                "immutable_tags_rules": {
                    "type": "array",
                    "items": {"type": "string", "pattern": "^[^,]*$"},
                    "description": "Go regex rules for protected tags (e.g. 'v.*'). No commas.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.verify_repository_immutable_tags",
        "provider": "docker_hub",
        "description": "Preview which existing tags an immutable-tag regex would match.",
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "regex"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "regex": {
                    "type": "string",
                    "pattern": "^[^,]*$",
                    "description": "Go regex to test against tags (e.g. '^v[0-9]+'). No commas.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.assign_repository_team",
        "provider": "docker_hub",
        "description": "Grant an organization team read, write or admin access to a repository.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["namespace", "repository_name", "group_id", "permission"],
            "properties": {
                "namespace": _NAMESPACE,
                "repository_name": _REPOSITORY_NAME,
                "group_id": {
                    "type": "integer",
                    "x-enum-from": "docker_hub.list_org_teams",
                    "x-enum-from-args": {"org_name": "$param:namespace"},
                    "x-enum-value-path": "$.results[*].id",
                    "x-enum-label-path": "$.results[*].name",
                    "x-enum-depends-on": ["namespace"],
                    "description": "Numeric team ID from list_org_teams for the repo's org.",
                },
                "permission": {
                    "type": "string",
                    "enum": ["read", "write", "admin"],
                    "description": "Access level to grant the team on this repository.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_org_team",
        "provider": "docker_hub",
        "description": "Get a team's details: description, member count and role.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {"org_name": _ORG_NAME, "team_name": _TEAM_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.create_org_team",
        "provider": "docker_hub",
        "description": "Create an empty team in an org. Add members and repo access separately.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "name"],
            "properties": {
                "org_name": _ORG_NAME,
                "name": {
                    "type": "string",
                    "description": "Name for the new team (e.g. 'backend').",
                },
                "description": {
                    "type": "string",
                    "description": "Optional short description of the team.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_org_team",
        "provider": "docker_hub",
        "description": "Rename a team or change its description or org role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "name": {"type": "string", "description": "New team name."},
                "description": {
                    "type": "string",
                    "description": "New team description.",
                },
                "role": _ROLE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_org_team",
        "provider": "docker_hub",
        "description": "Delete a team from an organization (irreversible).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name"],
            "properties": {"org_name": _ORG_NAME, "team_name": _TEAM_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.add_team_member",
        "provider": "docker_hub",
        "description": "Add an org member to a team, giving them the team's repo permissions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name", "member"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "member": {
                    **_ORG_MEMBER_USERNAME,
                    "description": "Docker ID of the org member to add. Pick from list_org_members.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.remove_team_member",
        "provider": "docker_hub",
        "description": "Remove a user from a team. They lose its repo access but stay in the org.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "team_name", "username"],
            "properties": {
                "org_name": _ORG_NAME,
                "team_name": _TEAM_NAME,
                "username": _TEAM_MEMBER_USERNAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_org_members",
        "provider": "docker_hub",
        "description": "List organization members with their roles, optionally with pending invites.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "search": {
                    "type": "string",
                    "description": "Filter by username, full name or email.",
                },
                "invites": {
                    "type": "boolean",
                    "description": "True to include pending invites in the results.",
                },
                "type": {
                    "type": "string",
                    "enum": ["all", "invitee", "member"],
                    "description": "Filter by membership type.",
                },
                "role": {
                    "type": "string",
                    "enum": ["owner", "editor", "member"],
                    "description": "Filter by organization role.",
                },
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.export_org_members",
        "provider": "docker_hub",
        "description": "Export all organization members as CSV text.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_org_member_role",
        "provider": "docker_hub",
        "description": "Change an organization member's role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "username", "role"],
            "properties": {
                "org_name": _ORG_NAME,
                "username": _ORG_MEMBER_USERNAME,
                "role": _ROLE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.remove_org_member",
        "provider": "docker_hub",
        "description": "Remove a member from an organization and all its teams.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "username"],
            "properties": {
                "org_name": _ORG_NAME,
                "username": _ORG_MEMBER_USERNAME,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_org_invites",
        "provider": "docker_hub",
        "description": "List pending invitations to an organization.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.create_org_invites",
        "provider": "docker_hub",
        "description": "Invite users to an organization by Docker ID or email. Sends invite emails.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "invitees"],
            "properties": {
                "org_name": _ORG_NAME,
                "invitees": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Docker IDs or email addresses to invite.",
                },
                "team": {
                    **_TEAM_NAME,
                    "description": "Team to add invitees to on accept. Pick from list_org_teams.",
                },
                "role": _ROLE,
                "dry_run": {
                    "type": "boolean",
                    "description": "True to validate the invites without sending them.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.resend_org_invite",
        "provider": "docker_hub",
        "description": "Resend a pending organization invite email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "invite_id"],
            "properties": {"org_name": _ORG_NAME, "invite_id": _INVITE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.cancel_org_invite",
        "provider": "docker_hub",
        "description": "Revoke a pending org invite so its email link stops working. No email is sent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "invite_id"],
            "properties": {"org_name": _ORG_NAME, "invite_id": _INVITE_ID},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_org_settings",
        "provider": "docker_hub",
        "description": "Get organization settings such as image access restrictions.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {"org_name": _ORG_NAME},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_org_settings",
        "provider": "docker_hub",
        "description": "Set which images organization members may pull (image access management).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "org_name",
                "enabled",
                "allow_official_images",
                "allow_verified_publishers",
            ],
            "properties": {
                "org_name": _ORG_NAME,
                "enabled": {
                    "type": "boolean",
                    "description": "True to restrict which images members can use.",
                },
                "allow_official_images": {
                    "type": "boolean",
                    "description": "True to allow Docker Official Images when restricted.",
                },
                "allow_verified_publishers": {
                    "type": "boolean",
                    "description": "True to allow Verified Publisher images when restricted.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_org_access_tokens",
        "provider": "docker_hub",
        "description": "List organization access tokens. Token plaintext is never returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name"],
            "properties": {
                "org_name": _ORG_NAME,
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.get_org_access_token",
        "provider": "docker_hub",
        "description": "Get an organization access token's metadata and resource scopes.",
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "access_token_id"],
            "properties": {
                "org_name": _ORG_NAME,
                "access_token_id": _ORG_ACCESS_TOKEN_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.update_org_access_token",
        "provider": "docker_hub",
        "description": "Change an organization access token's label, resources or active state.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "access_token_id"],
            "properties": {
                "org_name": _ORG_NAME,
                "access_token_id": _ORG_ACCESS_TOKEN_ID,
                "label": {"type": "string", "description": "New token label."},
                "description": {
                    "type": "string",
                    "description": "New token description.",
                },
                "is_active": {
                    "type": "boolean",
                    "description": "False to deactivate the token, true to reactivate it.",
                },
                "resources": {
                    "type": "array",
                    "description": "Full replacement list of resources the token can access.",
                    "items": {
                        "type": "object",
                        "required": ["type", "path", "scopes"],
                        "properties": {
                            "type": {
                                "type": "string",
                                "enum": ["TYPE_REPO", "TYPE_ORG"],
                                "description": "Resource kind: a repository or the organization.",
                            },
                            "path": {
                                "type": "string",
                                "description": "Repo path or glob (e.g. 'acme/web', 'acme/*').",
                            },
                            "scopes": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Scopes on this resource (e.g. 'scope-image-pull').",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.delete_org_access_token",
        "provider": "docker_hub",
        "description": "Permanently delete an organization access token (irreversible).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["org_name", "access_token_id"],
            "properties": {
                "org_name": _ORG_NAME,
                "access_token_id": _ORG_ACCESS_TOKEN_ID,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_audit_logs",
        "provider": "docker_hub",
        "description": "List audit log events for an organization or user namespace.",
        "parameter_schema": {
            "type": "object",
            "required": ["account"],
            "properties": {
                "account": {
                    **_NAMESPACE,
                    "description": "Organization or user namespace to read audit logs for.",
                },
                "action": {
                    "type": "string",
                    "description": "Only this action (e.g. 'repo.tag.push'). See list_audit_log_actions.",
                },
                "name": {
                    "type": "string",
                    "description": "Only events for this resource name (e.g. 'acme/web' for a repo).",
                },
                "actor": {
                    "type": "string",
                    "description": "Only events triggered by this Docker ID.",
                },
                "from": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start of the time window, RFC 3339 (e.g. '2025-01-01T00:00:00Z').",
                },
                "to": {
                    "type": "string",
                    "format": "date-time",
                    "description": "End of the time window, RFC 3339 (e.g. '2025-02-01T00:00:00Z').",
                },
                "page": _PAGE,
                "page_size": _PAGE_SIZE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "docker_hub.list_audit_log_actions",
        "provider": "docker_hub",
        "description": "List the audit log action names available to filter on.",
        "parameter_schema": {
            "type": "object",
            "required": ["account"],
            "properties": {
                "account": {
                    **_NAMESPACE,
                    "description": "Organization or user namespace to list audit actions for.",
                },
            },
        },
        "required_scopes": [],
    },
]
