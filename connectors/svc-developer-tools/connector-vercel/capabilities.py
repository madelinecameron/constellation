"""Vercel capability declarations covering deployments, projects, domains, DNS,
certs, environment variables, teams, webhooks, drains, events, edge cache,
access groups, AI Gateway, Remote Cache, auth tokens, billing, redirects,
routes, checks, Connect, daemons, registrar, feature flags, Edge Config,
integrations, KMS, microfrontends, networking, observability, organizations,
rolling releases, firewall, Web Analytics, storage, Vercel CI, sandboxes and
container registry."""

WEBHOOK_EVENTS = [
    "budget.reached",
    "domain.created",
    "domain.dns.records.changed",
    "domain.transfer-in.started",
    "domain.transfer-in.completed",
    "domain.transfer-in.failed",
    "domain.certificate.add",
    "domain.certificate.add.failed",
    "domain.certificate.renew",
    "domain.certificate.renew.failed",
    "domain.certificate.deleted",
    "domain.renewal",
    "domain.renewal.failed",
    "domain.auto-renew.changed",
    "deployment.created",
    "deployment.build-requested",
    "deployment.cleanup",
    "deployment.error",
    "deployment.blocked",
    "deployment.canceled",
    "deployment.succeeded",
    "deployment.ready",
    "deployment.check-rerequested",
    "deployment.promoted",
    "deployment.rollback",
    "deployment.integration.action.start",
    "deployment.integration.action.cancel",
    "deployment.integration.action.cleanup",
    "deployment.checkrun.start",
    "deployment.checkrun.cancel",
    "edge-config.created",
    "edge-config.deleted",
    "edge-config.items.updated",
    "firewall.attack",
    "firewall.system-rule-anomaly",
    "firewall.custom-rule-anomaly",
    "function.archival-required",
    "function.removal-required",
    "alerts.triggered",
    "integration-configuration.permission-upgraded",
    "integration-configuration.removed",
    "integration-configuration.scope-change-confirmed",
    "integration-configuration.transferred",
    "integration-resource.project-connected",
    "integration-resource.project-disconnected",
    "project.created",
    "project.removed",
    "project.renamed",
    "project.env-variable.created",
    "project.env-variable.updated",
    "project.env-variable.deleted",
    "project.domain.created",
    "project.domain.updated",
    "project.domain.deleted",
    "project.domain.verified",
    "project.domain.unverified",
    "project.domain.moved",
    "project.rolling-release.started",
    "project.rolling-release.aborted",
    "project.rolling-release.completed",
    "project.rolling-release.approved",
    "deployment.checks.failed",
    "deployment.checks.succeeded",
    "deployment-checks-completed",
    "deployment-ready",
    "deployment-prepared",
    "deployment-error",
    "deployment-check-rerequested",
    "deployment-canceled",
    "project-created",
    "project-removed",
    "domain-created",
    "deployment",
    "integration-configuration-permission-updated",
    "integration-configuration-removed",
    "integration-configuration-scope-change-confirmed",
    "marketplace.member.changed",
    "marketplace.invoice.created",
    "marketplace.invoice.paid",
    "marketplace.invoice.notpaid",
    "marketplace.invoice.overdue",
    "marketplace.invoice.refunded",
    "ai-gateway.balance-depleted",
    "ai-gateway.auto-reload.limit-reached",
    "observability.anomaly",
    "observability.anomaly-error",
    "observability.usage-anomaly",
    "observability.error-anomaly",
    "botid.anomaly",
    "flag.created",
    "flag.updated",
    "flag.deleted",
    "flag.segment.created",
    "flag.segment.updated",
    "flag.segment.deleted",
    "test-webhook",
    "message.created",
    "message.updated",
    "message.deleted",
    "thread.resolved",
    "thread.unresolved",
    "message.reaction-added",
    "message.reaction-removed",
    "message.mentioned",
    "comment.created",
    "comment.updated",
    "comment.deleted",
    "comment.resolved",
    "comment.unresolved",
    "comment.reaction-added",
    "comment.reaction-removed",
    "comment.mentioned",
]

DNS_RECORD_TYPES = [
    "A",
    "AAAA",
    "ALIAS",
    "CAA",
    "CNAME",
    "HTTPS",
    "MX",
    "NS",
    "SRV",
    "TXT",
]

TEAM_ROLES = [
    "OWNER",
    "MEMBER",
    "DEVELOPER",
    "SECURITY",
    "BILLING",
    "VIEWER",
    "VIEWER_FOR_PLUS",
    "CONTRIBUTOR",
]

PROJECT_ROLE_ITEM = {
    "type": "object",
    "properties": {
        "project_id": {
            "type": "string",
            "description": "Project ID from vercel.projects.list",
        },
        "role": {
            "type": "string",
            "description": "Project role to grant",
            "enum": ["ADMIN", "PROJECT_DEVELOPER", "PROJECT_VIEWER"],
        },
    },
    "required": ["project_id", "role"],
}

CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "vercel.get_user",
        "provider": "vercel",
        "description": "Get the authenticated Vercel user (GET /v2/user)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    # --- Deployments ---
    {
        "capability_id": "vercel.deployments.list",
        "provider": "vercel",
        "description": "List deployments with optional filtering by project, target, or state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Filter by project ID"},
                "limit": {
                    "type": "integer",
                    "description": "Max number of deployments to return",
                },
                "target": {
                    "type": "string",
                    "description": "Filter by deployment target",
                    "enum": ["production", "preview"],
                },
                "state": {
                    "type": "string",
                    "description": "Filter by deployment state",
                    "enum": [
                        "BUILDING",
                        "ERROR",
                        "INITIALIZING",
                        "QUEUED",
                        "READY",
                        "CANCELED",
                    ],
                },
            },
            "required": [],
        },
        "required_scopes": ["deployments:read"],
        "scope_options": [
            {
                "scope": "deployments:read",
                "label": "Read deployments",
                "capabilities": [
                    "vercel.deployments.list",
                    "vercel.deployments.get",
                    "vercel.deployments.get_events",
                    "vercel.deployments.list_files",
                    "vercel.deployments.get_file",
                    "vercel.deployments.list_aliases",
                    "vercel.aliases.list",
                    "vercel.aliases.get",
                    "vercel.projects.list_promote_aliases",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.deployments.get",
        "provider": "vercel",
        "description": "Get detailed information about a specific deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID or URL",
                },
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.deployments.cancel",
        "provider": "vercel",
        "destructive": True,
        "description": "Cancel a deployment that is currently building",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID to cancel",
                },
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:write"],
        "scope_options": [
            {
                "scope": "deployments:write",
                "label": "Create and cancel deployments",
                "capabilities": [
                    "vercel.deployments.cancel",
                    "vercel.deployments.delete",
                    "vercel.deployments.create",
                    "vercel.aliases.assign",
                    "vercel.aliases.delete",
                    "vercel.projects.promote",
                    "vercel.projects.rollback",
                    "vercel.projects.update_rollback_description",
                ],
                "default": False,
            },
        ],
    },
    # --- Projects ---
    {
        "capability_id": "vercel.projects.list",
        "provider": "vercel",
        "description": "List projects with optional search filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Max number of projects to return",
                },
                "search": {"type": "string", "description": "Search projects by name"},
            },
            "required": [],
        },
        "required_scopes": ["projects:read"],
        "scope_options": [
            {
                "scope": "projects:read",
                "label": "Read projects",
                "capabilities": [
                    "vercel.projects.list",
                    "vercel.projects.get",
                    "vercel.project_members.list",
                    "vercel.custom_environments.list",
                    "vercel.custom_environments.get",
                    "vercel.projects.get_trace",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.projects.get",
        "provider": "vercel",
        "description": "Get detailed information about a specific project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:read"],
    },
    {
        "capability_id": "vercel.projects.create",
        "provider": "vercel",
        "destructive": True,
        "description": "Create a new project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Project name"},
                "framework": {
                    "type": "string",
                    "description": "Framework preset (e.g. nextjs, gatsby, nuxtjs, svelte)",
                },
                "build_command": {
                    "type": "string",
                    "description": "Custom build command",
                },
                "output_directory": {
                    "type": "string",
                    "description": "Custom output directory",
                },
                "root_directory": {
                    "type": "string",
                    "description": "Root directory for the project",
                },
                "git_repository": {
                    "type": "object",
                    "description": "Git repository to connect (type and repo fields)",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "Git provider (github, gitlab, bitbucket)",
                        },
                        "repo": {
                            "type": "string",
                            "description": "Repository slug (owner/repo)",
                        },
                    },
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["projects:write"],
        "scope_options": [
            {
                "scope": "projects:write",
                "label": "Create and delete projects",
                "capabilities": [
                    "vercel.projects.create",
                    "vercel.projects.delete",
                    "vercel.projects.update",
                    "vercel.projects.pause",
                    "vercel.projects.unpause",
                    "vercel.projects.create_transfer_request",
                    "vercel.projects.accept_transfer_request",
                    "vercel.project_members.add",
                    "vercel.project_members.remove",
                    "vercel.custom_environments.create",
                    "vercel.custom_environments.update",
                    "vercel.custom_environments.delete",
                    "vercel.projects.delete_avatar",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.projects.delete",
        "provider": "vercel",
        "destructive": True,
        "description": "Delete a project by ID or name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name to delete",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:write"],
    },
    # --- Domains ---
    {
        "capability_id": "vercel.domains.list",
        "provider": "vercel",
        "description": "List domains for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of domains to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only domains created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only domains created before this Unix ms timestamp; use pagination.next",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["domains:read"],
        "scope_options": [
            {
                "scope": "domains:read",
                "label": "Read domains",
                "capabilities": [
                    "vercel.domains.list",
                    "vercel.domains.get",
                    "vercel.apex_domains.list",
                    "vercel.apex_domains.get",
                    "vercel.apex_domains.get_config",
                    "vercel.apex_domains.get_verification",
                    "vercel.apex_domains.list_project_domains",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.domains.add",
        "provider": "vercel",
        "destructive": True,
        "description": "Add a domain to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
                "domain": {"type": "string", "description": "Domain name to add"},
                "git_branch": {
                    "type": "string",
                    "description": "Git branch to link the domain to",
                },
                "redirect": {"type": "string", "description": "Domain to redirect to"},
                "redirect_status_code": {
                    "type": "integer",
                    "description": "HTTP status code for redirect (301, 302, 307, 308)",
                    "enum": [301, 302, 307, 308],
                },
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["domains:write"],
        "scope_options": [
            {
                "scope": "domains:write",
                "label": "Add and remove domains",
                "capabilities": [
                    "vercel.domains.add",
                    "vercel.domains.remove",
                    "vercel.domains.verify",
                    "vercel.domains.update",
                    "vercel.domains.move",
                    "vercel.apex_domains.add",
                    "vercel.apex_domains.update",
                    "vercel.apex_domains.move_out",
                    "vercel.apex_domains.delete",
                    "vercel.apex_domains.claim",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.domains.remove",
        "provider": "vercel",
        "destructive": True,
        "description": "Remove a domain from a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
                "domain": {"type": "string", "description": "Domain name to remove"},
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["domains:write"],
    },
    # --- Environment Variables ---
    {
        "capability_id": "vercel.envvars.list",
        "provider": "vercel",
        "description": "List environment variables for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["envvars:read"],
        "scope_options": [
            {
                "scope": "envvars:read",
                "label": "Read environment variables",
                "capabilities": [
                    "vercel.envvars.list",
                    "vercel.envvars.get",
                    "vercel.shared_envvars.list",
                    "vercel.shared_envvars.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.envvars.create",
        "provider": "vercel",
        "destructive": True,
        "description": "Create an environment variable for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "description": "Project ID or name"},
                "key": {"type": "string", "description": "Environment variable key"},
                "value": {
                    "type": "string",
                    "description": "Environment variable value",
                },
                "target": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["production", "preview", "development"],
                    },
                    "description": "Target environments (defaults to all)",
                },
                "type": {
                    "type": "string",
                    "description": "Variable type",
                    "enum": ["plain", "encrypted", "secret", "sensitive"],
                },
                "git_branch": {
                    "type": "string",
                    "description": "Git branch to scope the variable to; needs target preview",
                },
                "comment": {
                    "type": "string",
                    "description": "Note describing what the variable is for",
                },
                "custom_environment_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Custom environment IDs from vercel.custom_environments.list",
                },
                "upsert": {
                    "type": "boolean",
                    "description": "Overwrite the variable if the key already exists",
                },
            },
            "required": ["project_id", "key", "value"],
        },
        "required_scopes": ["envvars:write"],
        "scope_options": [
            {
                "scope": "envvars:write",
                "label": "Create and delete environment variables",
                "capabilities": [
                    "vercel.envvars.create",
                    "vercel.envvars.delete",
                    "vercel.envvars.update",
                    "vercel.envvars.delete_batch",
                    "vercel.shared_envvars.create",
                    "vercel.shared_envvars.update",
                    "vercel.shared_envvars.delete",
                    "vercel.shared_envvars.unlink",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.envvars.delete",
        "provider": "vercel",
        "description": "Delete an environment variable from a project. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name",
                    "x-enum-from": "vercel.projects.list",
                },
                "envvar_id": {
                    "type": "string",
                    "description": "Environment variable ID",
                },
            },
            "required": ["project_id", "envvar_id"],
        },
        "required_scopes": ["envvars:write"],
    },
    # --- Teams ---
    {
        "capability_id": "vercel.teams.list",
        "provider": "vercel",
        "description": "List teams accessible to the token (resolver)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of teams to return",
                },
                "since": {
                    "type": "string",
                    "description": "Only teams created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only teams created before this Unix ms timestamp; use pagination.next",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "vercel.teams.get",
        "provider": "vercel",
        "description": "Get a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string", "x-enum-from": "vercel.teams.list"},
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # --- Deployments (extra) ---
    {
        "capability_id": "vercel.deployments.delete",
        "provider": "vercel",
        "description": "Delete a deployment. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {"type": "string"},
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.deployments.get_events",
        "provider": "vercel",
        "description": "Stream build/runtime events (logs) for a deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {"type": "string"},
                "follow": {"type": "boolean"},
                "since": {"type": "integer", "description": "Unix ms"},
                "until": {"type": "integer", "description": "Unix ms"},
                "types": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    # --- Projects (extra) ---
    {
        "capability_id": "vercel.projects.update",
        "provider": "vercel",
        "description": "Update project settings (name, framework, build_command, env vars, ...). Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
                "patch": {
                    "type": "object",
                    "description": "Partial project body — passed through verbatim to Vercel",
                },
            },
            "required": ["project_id", "patch"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.projects.pause",
        "provider": "vercel",
        "description": "Pause a project (block new deployments). Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.projects.unpause",
        "provider": "vercel",
        "description": "Unpause a project. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:write"],
    },
    # --- Domains (extra) ---
    {
        "capability_id": "vercel.domains.verify",
        "provider": "vercel",
        "description": "Trigger verification for a project domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {"type": "string"},
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["domains:write"],
    },
    # --- EnvVars (extra) ---
    {
        "capability_id": "vercel.envvars.update",
        "provider": "vercel",
        "description": "Update an environment variable. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
                "envvar_id": {"type": "string"},
                "value": {"type": "string"},
                "target": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["production", "preview", "development"],
                    },
                },
                "type": {
                    "type": "string",
                    "enum": ["plain", "encrypted", "secret", "sensitive"],
                },
            },
            "required": ["project_id", "envvar_id"],
        },
        "required_scopes": ["envvars:write"],
    },
    # --- Aliases ---
    {
        "capability_id": "vercel.aliases.list",
        "provider": "vercel",
        "description": "List aliases (deployment → URL mappings)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "since": {
                    "type": "integer",
                    "description": "Only aliases created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only aliases created before this Unix ms timestamp; use pagination.next",
                },
            },
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.aliases.assign",
        "provider": "vercel",
        "description": "Point an alias to a deployment. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias": {"type": "string"},
                "deployment_id": {"type": "string"},
            },
            "required": ["alias", "deployment_id"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.aliases.delete",
        "provider": "vercel",
        "description": "Remove an alias. Destructive — requires confirm=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias_id": {"type": "string"},
            },
            "required": ["alias_id"],
        },
        "required_scopes": ["deployments:write"],
    },
    # --- Log drains ---
    {
        "capability_id": "vercel.log_drains.list",
        "provider": "vercel",
        "description": "List log drains",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "x-enum-from": "vercel.projects.list",
                },
            },
        },
        "required_scopes": ["log_drains:read"],
        "scope_options": [
            {
                "scope": "log_drains:read",
                "label": "Read log drains and drains",
                "capabilities": [
                    "vercel.log_drains.list",
                    "vercel.drains.list",
                    "vercel.drains.get",
                ],
                "default": True,
            },
        ],
    },
    # --- Deployments: create, files, aliases ---
    {
        "capability_id": "vercel.deployments.create",
        "provider": "vercel",
        "description": "Create a deployment from a Git source, inline files, or by redeploying an existing one",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Project name used when project is not given",
                },
                "project": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "target": {
                    "type": "string",
                    "description": "production, staging, or a custom environment; omit for preview",
                },
                "git_source": {
                    "type": "object",
                    "description": "Git source to build, such as type github with org, repo and ref",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "Git provider",
                            "enum": [
                                "github",
                                "github-limited",
                                "gitlab",
                                "bitbucket",
                                "vercel",
                            ],
                        },
                        "ref": {"type": "string", "description": "Branch or tag name"},
                        "sha": {"type": "string", "description": "Commit SHA"},
                        "repoId": {
                            "type": "string",
                            "description": "Repository ID from the Git provider",
                        },
                        "org": {"type": "string", "description": "GitHub organization"},
                        "repo": {"type": "string", "description": "Repository name"},
                        "projectId": {
                            "type": "string",
                            "description": "GitLab project ID",
                        },
                        "workspaceUuid": {
                            "type": "string",
                            "description": "Bitbucket workspace UUID",
                        },
                        "repoUuid": {
                            "type": "string",
                            "description": "Bitbucket repository UUID",
                        },
                        "owner": {
                            "type": "string",
                            "description": "Bitbucket repository owner",
                        },
                        "slug": {
                            "type": "string",
                            "description": "Bitbucket repo slug",
                        },
                    },
                    "required": ["type"],
                },
                "files": {
                    "type": "array",
                    "description": "Small inline files to deploy; cannot be combined with git_source",
                    "items": {
                        "type": "object",
                        "properties": {
                            "file": {
                                "type": "string",
                                "description": "File path relative to the project root",
                            },
                            "data": {
                                "type": "string",
                                "description": "File content as plain text or base64",
                            },
                            "encoding": {
                                "type": "string",
                                "description": "Encoding of data",
                                "enum": ["utf-8", "base64"],
                            },
                        },
                        "required": ["file", "data"],
                    },
                },
                "deployment_id": {
                    "type": "string",
                    "description": "Existing deployment ID to redeploy, from vercel.deployments.list",
                },
                "with_latest_commit": {
                    "type": "boolean",
                    "description": "When redeploying, build the latest commit instead of the original",
                },
                "meta": {
                    "type": "object",
                    "description": "String key value metadata to attach to the deployment",
                    "additionalProperties": {"type": "string"},
                },
                "project_settings": {
                    "type": "object",
                    "description": "Build settings override such as framework or buildCommand",
                },
                "custom_environment": {
                    "type": "string",
                    "description": "Custom environment slug or ID from vercel.custom_environments.list",
                },
                "force_new": {
                    "type": "boolean",
                    "description": "Force a new build even if an identical deployment exists",
                },
                "skip_auto_detection_confirmation": {
                    "type": "boolean",
                    "description": "Skip framework auto detection confirmation",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.deployments.list_files",
        "provider": "vercel",
        "description": "List the file tree of a deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                },
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.deployments.get_file",
        "provider": "vercel",
        "description": "Get the base64 contents of one file in a deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                },
                "file_id": {
                    "type": "string",
                    "description": "File uid from vercel.deployments.list_files",
                },
                "path": {
                    "type": "string",
                    "description": "File path, only needed for Git deployments",
                },
            },
            "required": ["deployment_id", "file_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.deployments.list_aliases",
        "provider": "vercel",
        "description": "List aliases assigned to a deployment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                },
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.aliases.get",
        "provider": "vercel",
        "description": "Get an alias by hostname or ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alias": {
                    "type": "string",
                    "description": "Alias hostname or uid from vercel.aliases.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Only return the alias if it belongs to this project",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["alias"],
        },
        "required_scopes": ["deployments:read"],
    },
    # --- Projects: promote, rollback, transfer ---
    {
        "capability_id": "vercel.projects.promote",
        "provider": "vercel",
        "description": "Point production traffic to a given deployment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID to promote, from vercel.deployments.list",
                },
            },
            "required": ["project_id", "deployment_id"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.projects.list_promote_aliases",
        "provider": "vercel",
        "description": "List aliases and their status for the current promotion of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of aliases to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only aliases created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only aliases created before this Unix ms timestamp",
                },
                "failed_only": {
                    "type": "boolean",
                    "description": "Only return aliases that failed to map",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["deployments:read"],
    },
    {
        "capability_id": "vercel.projects.rollback",
        "provider": "vercel",
        "description": "Point production traffic back to a previous production deployment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "deployment_id": {
                    "type": "string",
                    "description": "Previous production deployment ID from vercel.deployments.list",
                },
                "description": {
                    "type": "string",
                    "description": "Reason for the rollback",
                },
            },
            "required": ["project_id", "deployment_id"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.projects.update_rollback_description",
        "provider": "vercel",
        "description": "Update the reason recorded for a rollback",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID that was rolled back to",
                },
                "description": {
                    "type": "string",
                    "description": "New reason for the rollback",
                },
            },
            "required": ["project_id", "deployment_id", "description"],
        },
        "required_scopes": ["deployments:write"],
    },
    {
        "capability_id": "vercel.projects.create_transfer_request",
        "provider": "vercel",
        "description": "Create a code that lets another team accept a transfer of this project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "callback_url": {
                    "type": "string",
                    "description": "URL Vercel calls when the transfer completes",
                },
                "callback_secret": {
                    "type": "string",
                    "description": "Secret used to sign the callback request",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.projects.accept_transfer_request",
        "provider": "vercel",
        "description": "Accept a project transfer into the current team using its transfer code",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Transfer code from vercel.projects.create_transfer_request",
                },
                "new_project_name": {
                    "type": "string",
                    "description": "Name to give the project in the receiving team",
                },
                "paid_features": {
                    "type": "object",
                    "description": "Paid features to keep, as returned by Vercel",
                },
                "accepted_policies": {
                    "type": "object",
                    "description": "Policies the receiving team accepts, as returned by Vercel",
                },
            },
            "required": ["code"],
        },
        "required_scopes": ["projects:write"],
    },
    # --- Project domains (extra) ---
    {
        "capability_id": "vercel.domains.get",
        "provider": "vercel",
        "description": "Get one domain attached to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.domains.list",
                },
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["domains:read"],
    },
    {
        "capability_id": "vercel.domains.update",
        "provider": "vercel",
        "description": "Update the branch or redirect settings of a project domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.domains.list",
                },
                "git_branch": {
                    "type": "string",
                    "description": "Git branch to link the domain to",
                },
                "redirect": {
                    "type": "string",
                    "description": "Domain to redirect to",
                },
                "redirect_status_code": {
                    "type": "integer",
                    "description": "HTTP status code for the redirect",
                    "enum": [301, 302, 307, 308],
                },
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["domains:write"],
    },
    {
        "capability_id": "vercel.domains.move",
        "provider": "vercel",
        "description": "Move a domain from one project to another",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID that currently holds the domain",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.domains.list",
                },
                "target_project_id": {
                    "type": "string",
                    "description": "Project ID to move the domain to, from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "git_branch": {
                    "type": "string",
                    "description": "Git branch to link the domain to in the target project",
                },
                "redirect": {
                    "type": "string",
                    "description": "Domain to redirect to",
                },
                "redirect_status_code": {
                    "type": "integer",
                    "description": "HTTP status code for the redirect",
                    "enum": [301, 302, 307, 308],
                },
            },
            "required": ["project_id", "domain", "target_project_id"],
        },
        "required_scopes": ["domains:write"],
    },
    # --- EnvVars (extra) ---
    {
        "capability_id": "vercel.envvars.get",
        "provider": "vercel",
        "description": "Get one project environment variable; values are only returned for plain variables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "envvar_id": {
                    "type": "string",
                    "description": "Variable ID from vercel.envvars.list",
                },
            },
            "required": ["project_id", "envvar_id"],
        },
        "required_scopes": ["envvars:read"],
    },
    {
        "capability_id": "vercel.envvars.delete_batch",
        "provider": "vercel",
        "description": "Delete several project environment variables at once",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "envvar_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Variable IDs from vercel.envvars.list",
                },
            },
            "required": ["project_id", "envvar_ids"],
        },
        "required_scopes": ["envvars:write"],
    },
    # --- Project members ---
    {
        "capability_id": "vercel.project_members.list",
        "provider": "vercel",
        "description": "List a project's members with their project role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of members to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only members added after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only members added before this Unix ms timestamp",
                },
                "search": {
                    "type": "string",
                    "description": "Search by name, username, or email",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:read"],
    },
    {
        "capability_id": "vercel.project_members.add",
        "provider": "vercel",
        "description": "Add a team member to a project with a project role",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "uid": {
                    "type": "string",
                    "description": "User ID from vercel.team_members.list",
                },
                "username": {
                    "type": "string",
                    "description": "Username of the team member, instead of uid",
                },
                "email": {
                    "type": "string",
                    "description": "Email of the team member, instead of uid",
                },
                "role": {
                    "type": "string",
                    "description": "Project role to grant",
                    "enum": ["ADMIN", "PROJECT_DEVELOPER", "PROJECT_VIEWER"],
                },
            },
            "required": ["project_id", "role"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.project_members.remove",
        "provider": "vercel",
        "description": "Remove a member from a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "uid": {
                    "type": "string",
                    "description": "User ID from vercel.project_members.list",
                },
            },
            "required": ["project_id", "uid"],
        },
        "required_scopes": ["projects:write"],
    },
    # --- Custom environments ---
    {
        "capability_id": "vercel.custom_environments.list",
        "provider": "vercel",
        "description": "List a project's custom environments beyond Production and Preview",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "git_branch": {
                    "type": "string",
                    "description": "Only environments that match this Git branch",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:read"],
    },
    {
        "capability_id": "vercel.custom_environments.get",
        "provider": "vercel",
        "description": "Get one custom environment of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environment": {
                    "type": "string",
                    "description": "Environment slug or ID from vercel.custom_environments.list",
                },
            },
            "required": ["project_id", "environment"],
        },
        "required_scopes": ["projects:read"],
    },
    {
        "capability_id": "vercel.custom_environments.create",
        "provider": "vercel",
        "description": "Add a custom environment, with optional branch matching, to a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "slug": {
                    "type": "string",
                    "description": "Name of the environment, such as staging",
                },
                "description": {
                    "type": "string",
                    "description": "Short description of the environment",
                },
                "branch_matcher": {
                    "type": "object",
                    "description": "Rule that maps Git branches to this environment",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "How the pattern is matched",
                            "enum": ["equals", "startsWith", "endsWith"],
                        },
                        "pattern": {
                            "type": "string",
                            "description": "Branch name or part of it",
                        },
                    },
                    "required": ["type", "pattern"],
                },
                "copy_env_vars_from": {
                    "type": "string",
                    "description": "Environment slug to copy variables from",
                },
            },
            "required": ["project_id", "slug"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.custom_environments.update",
        "provider": "vercel",
        "description": "Change a custom environment's slug, description or branch matcher",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environment": {
                    "type": "string",
                    "description": "Environment slug or ID from vercel.custom_environments.list",
                },
                "slug": {"type": "string", "description": "New environment name"},
                "description": {
                    "type": "string",
                    "description": "New description of the environment",
                },
                "branch_matcher": {
                    "type": "object",
                    "description": "Rule that maps Git branches to this environment",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "How the pattern is matched",
                            "enum": ["equals", "startsWith", "endsWith"],
                        },
                        "pattern": {
                            "type": "string",
                            "description": "Branch name or part of it",
                        },
                    },
                    "required": ["type", "pattern"],
                },
            },
            "required": ["project_id", "environment"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.custom_environments.delete",
        "provider": "vercel",
        "description": "Delete a custom environment from a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environment": {
                    "type": "string",
                    "description": "Environment slug or ID from vercel.custom_environments.list",
                },
                "delete_unassigned_env_vars": {
                    "type": "boolean",
                    "description": "Also delete variables only assigned to this environment",
                },
            },
            "required": ["project_id", "environment"],
        },
        "required_scopes": ["projects:write"],
    },
    # --- Shared environment variables ---
    {
        "capability_id": "vercel.shared_envvars.list",
        "provider": "vercel",
        "description": "List team level shared environment variables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": {"type": "string", "description": "Search by variable key"},
                "project_id": {
                    "type": "string",
                    "description": "Only variables linked to this project",
                    "x-enum-from": "vercel.projects.list",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these shared variable IDs",
                },
            },
        },
        "required_scopes": ["envvars:read"],
    },
    {
        "capability_id": "vercel.shared_envvars.get",
        "provider": "vercel",
        "description": "Get one shared environment variable; values are only returned for plain variables",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "envvar_id": {
                    "type": "string",
                    "description": "Shared variable ID from vercel.shared_envvars.list",
                },
            },
            "required": ["envvar_id"],
        },
        "required_scopes": ["envvars:read"],
    },
    {
        "capability_id": "vercel.shared_envvars.create",
        "provider": "vercel",
        "description": "Create a team level shared environment variable",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Variable name"},
                "value": {"type": "string", "description": "Variable value"},
                "comment": {
                    "type": "string",
                    "description": "Note describing what the variable is for",
                },
                "type": {
                    "type": "string",
                    "description": "Storage type of the variable",
                    "enum": ["encrypted", "sensitive"],
                },
                "target": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["production", "preview", "development"],
                    },
                    "minItems": 1,
                    "description": "Environments the variable applies to",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs to link, from vercel.projects.list",
                },
            },
            "required": ["key", "value", "target"],
        },
        "required_scopes": ["envvars:write"],
    },
    {
        "capability_id": "vercel.shared_envvars.update",
        "provider": "vercel",
        "description": "Update a shared environment variable",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "envvar_id": {
                    "type": "string",
                    "description": "Shared variable ID from vercel.shared_envvars.list",
                },
                "key": {"type": "string", "description": "New variable name"},
                "value": {"type": "string", "description": "New variable value"},
                "type": {
                    "type": "string",
                    "description": "Storage type of the variable",
                    "enum": ["encrypted", "sensitive"],
                },
                "target": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["production", "preview", "development"],
                    },
                    "description": "Environments the variable applies to",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Full list of linked project IDs, from vercel.projects.list",
                },
                "comment": {
                    "type": "string",
                    "description": "Note describing what the variable is for",
                },
            },
            "required": ["envvar_id"],
        },
        "required_scopes": ["envvars:write"],
    },
    {
        "capability_id": "vercel.shared_envvars.delete",
        "provider": "vercel",
        "description": "Delete one or more shared environment variables",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "envvar_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Shared variable IDs from vercel.shared_envvars.list",
                },
            },
            "required": ["envvar_ids"],
        },
        "required_scopes": ["envvars:write"],
    },
    {
        "capability_id": "vercel.shared_envvars.unlink",
        "provider": "vercel",
        "description": "Disconnect a shared environment variable from a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "envvar_id": {
                    "type": "string",
                    "description": "Shared variable ID from vercel.shared_envvars.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID to disconnect, from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["envvar_id", "project_id"],
        },
        "required_scopes": ["envvars:write"],
    },
    # --- Apex domains (account level) ---
    {
        "capability_id": "vercel.apex_domains.list",
        "provider": "vercel",
        "description": "List domains registered to or added to the account or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of domains to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only domains created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only domains created before this Unix ms timestamp",
                },
            },
        },
        "required_scopes": ["domains:read"],
    },
    {
        "capability_id": "vercel.apex_domains.get",
        "provider": "vercel",
        "description": "Get details of an account level domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:read"],
    },
    {
        "capability_id": "vercel.apex_domains.get_config",
        "provider": "vercel",
        "description": "Check whether a domain is configured correctly and get recommended DNS values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain or subdomain name to check",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project the domain will be attached to, from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "strict": {
                    "type": "boolean",
                    "description": "Only include nameservers assigned directly to this domain",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:read"],
    },
    {
        "capability_id": "vercel.apex_domains.add",
        "provider": "vercel",
        "description": "Add an existing domain you own to the account or team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Apex domain name, such as example.com",
                },
                "cdn_enabled": {
                    "type": "boolean",
                    "description": "Whether the Vercel CDN is enabled for the domain",
                },
                "zone": {
                    "type": "boolean",
                    "description": "Whether Vercel manages the DNS zone",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:write"],
    },
    {
        "capability_id": "vercel.apex_domains.update",
        "provider": "vercel",
        "description": "Set DNS zone management or Encrypted Client Hello mode of a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "ech_mode": {
                    "type": "string",
                    "enum": ["auto", "disabled"],
                    "description": "Encrypted Client Hello: auto lets Vercel decide, disabled opts out",
                },
                "zone": {
                    "type": "boolean",
                    "description": "Whether Vercel manages the DNS zone",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:write"],
    },
    {
        "capability_id": "vercel.apex_domains.move_out",
        "provider": "vercel",
        "description": "Move a domain to another Vercel account or team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "destination": {
                    "type": "string",
                    "description": "Destination team ID, team slug, or user ID",
                },
            },
            "required": ["domain", "destination"],
        },
        "required_scopes": ["domains:write"],
    },
    {
        "capability_id": "vercel.apex_domains.delete",
        "provider": "vercel",
        "description": "Remove a domain from the account or team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:write"],
    },
    {
        "capability_id": "vercel.apex_domains.get_verification",
        "provider": "vercel",
        "description": "Get the TXT record needed to verify ownership of a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name to verify",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:read"],
    },
    {
        "capability_id": "vercel.apex_domains.list_project_domains",
        "provider": "vercel",
        "description": "List project domains that use a given apex domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Apex domain name from vercel.apex_domains.list",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of project domains to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only entries created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only entries created before this Unix ms timestamp",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:read"],
    },
    # --- DNS records ---
    {
        "capability_id": "vercel.dns_records.list",
        "provider": "vercel",
        "description": "List DNS records of a domain managed by Vercel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Max number of records to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only records created after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only records created before this Unix ms timestamp",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["dns:read"],
        "scope_options": [
            {
                "scope": "dns:read",
                "label": "Read DNS records",
                "capabilities": [
                    "vercel.dns_records.list",
                    "vercel.dns_records.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.dns_records.create",
        "provider": "vercel",
        "description": "Create a DNS record on a domain managed by Vercel",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "name": {
                    "type": "string",
                    "description": "Subdomain label; use an empty string for the apex",
                },
                "type": {
                    "type": "string",
                    "description": "Record type",
                    "enum": DNS_RECORD_TYPES,
                },
                "value": {
                    "type": "string",
                    "description": "Record value; not used for SRV or HTTPS records",
                },
                "ttl": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 2147483647,
                    "description": "Time to live in seconds",
                },
                "mx_priority": {
                    "type": "integer",
                    "description": "Priority for MX records",
                },
                "srv": {
                    "type": "object",
                    "description": "SRV record fields: priority, weight, port, target",
                    "properties": {
                        "priority": {"type": "integer", "description": "Priority"},
                        "weight": {"type": "integer", "description": "Weight"},
                        "port": {"type": "integer", "description": "Port"},
                        "target": {"type": "string", "description": "Target host"},
                    },
                },
                "https": {
                    "type": "object",
                    "description": "HTTPS record fields: priority, target, params",
                    "properties": {
                        "priority": {"type": "integer", "description": "Priority"},
                        "target": {"type": "string", "description": "Target host"},
                        "params": {"type": "string", "description": "SvcParams"},
                    },
                },
                "comment": {
                    "type": "string",
                    "description": "Note describing the record",
                },
            },
            "required": ["domain", "name", "type"],
        },
        "required_scopes": ["dns:write"],
        "scope_options": [
            {
                "scope": "dns:write",
                "label": "Create, update and delete DNS records",
                "capabilities": [
                    "vercel.dns_records.create",
                    "vercel.dns_records.update",
                    "vercel.dns_records.delete",
                    "vercel.dns_records.replace",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.dns_records.update",
        "provider": "vercel",
        "description": "Change the name, value, TTL or type of an existing DNS record",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_id": {
                    "type": "string",
                    "description": "Record ID from vercel.dns_records.list",
                },
                "name": {"type": "string", "description": "New subdomain label"},
                "type": {
                    "type": "string",
                    "description": "New record type",
                    "enum": DNS_RECORD_TYPES,
                },
                "value": {"type": "string", "description": "New record value"},
                "ttl": {
                    "type": "integer",
                    "minimum": 60,
                    "maximum": 2147483647,
                    "description": "Time to live in seconds",
                },
                "mx_priority": {
                    "type": "integer",
                    "description": "Priority for MX records",
                },
                "srv": {
                    "type": "object",
                    "description": "SRV record fields: priority, weight, port, target",
                },
                "https": {
                    "type": "object",
                    "description": "HTTPS record fields: priority, target, params",
                },
                "comment": {
                    "type": "string",
                    "description": "Note describing the record",
                },
            },
            "required": ["record_id"],
        },
        "required_scopes": ["dns:write"],
    },
    {
        "capability_id": "vercel.dns_records.delete",
        "provider": "vercel",
        "description": "Remove a DNS record from a domain; the record stops resolving",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "record_id": {
                    "type": "string",
                    "description": "Record ID from vercel.dns_records.list",
                },
            },
            "required": ["domain", "record_id"],
        },
        "required_scopes": ["dns:write"],
    },
    # --- Certificates ---
    {
        "capability_id": "vercel.certs.list",
        "provider": "vercel",
        "description": "List SSL certificates of the account or team",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["certs:read"],
        "scope_options": [
            {
                "scope": "certs:read",
                "label": "Read SSL certificates",
                "capabilities": [
                    "vercel.certs.list",
                    "vercel.certs.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.certs.get",
        "provider": "vercel",
        "description": "Get an SSL certificate by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cert_id": {
                    "type": "string",
                    "description": "Certificate ID from vercel.certs.list",
                },
            },
            "required": ["cert_id"],
        },
        "required_scopes": ["certs:read"],
    },
    {
        "capability_id": "vercel.certs.issue",
        "provider": "vercel",
        "description": "Issue a new SSL certificate for one or more domains",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Domain names the certificate covers",
                },
            },
            "required": ["cns"],
        },
        "required_scopes": ["certs:write"],
        "scope_options": [
            {
                "scope": "certs:write",
                "label": "Issue, upload and delete SSL certificates",
                "capabilities": [
                    "vercel.certs.issue",
                    "vercel.certs.upload",
                    "vercel.certs.delete",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.certs.upload",
        "provider": "vercel",
        "description": "Upload your own SSL certificate in PEM format",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cert": {
                    "type": "string",
                    "description": "Certificate in PEM format",
                },
                "key": {
                    "type": "string",
                    "description": "Private key in PEM format",
                },
                "ca": {
                    "type": "string",
                    "description": "Certificate authority chain in PEM format",
                },
                "skip_validation": {
                    "type": "boolean",
                    "description": "Skip validation of the certificate",
                },
            },
            "required": ["cert", "key", "ca"],
        },
        "required_scopes": ["certs:write"],
    },
    {
        "capability_id": "vercel.certs.delete",
        "provider": "vercel",
        "description": "Delete an SSL certificate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cert_id": {
                    "type": "string",
                    "description": "Certificate ID from vercel.certs.list",
                },
            },
            "required": ["cert_id"],
        },
        "required_scopes": ["certs:write"],
    },
    # --- Teams (extra) ---
    {
        "capability_id": "vercel.teams.create",
        "provider": "vercel",
        "description": "Create a new team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "URL slug for the team",
                },
                "name": {"type": "string", "description": "Display name of the team"},
            },
            "required": ["slug"],
        },
        "required_scopes": ["teams:write"],
        "scope_options": [
            {
                "scope": "teams:write",
                "label": "Manage teams and team members",
                "capabilities": [
                    "vercel.teams.create",
                    "vercel.teams.update",
                    "vercel.teams.delete",
                    "vercel.teams.request_access",
                    "vercel.teams.join",
                    "vercel.teams.delete_invite_code",
                    "vercel.team_members.invite",
                    "vercel.team_members.update",
                    "vercel.team_members.remove",
                    "vercel.teams.update_dsync_roles",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.teams.update",
        "provider": "vercel",
        "description": "Update team settings such as name, slug, or description",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "name": {"type": "string", "description": "New display name"},
                "slug": {"type": "string", "description": "New URL slug"},
                "description": {"type": "string", "description": "Team description"},
                "email_domain": {
                    "type": "string",
                    "description": "Email domain that can join the team automatically",
                },
                "preview_deployment_suffix": {
                    "type": "string",
                    "description": "Custom domain suffix for preview deployment URLs",
                },
                "hide_ip_addresses": {
                    "type": "boolean",
                    "description": "Hide visitor IP addresses in monitoring",
                },
                "hide_ip_addresses_in_log_drains": {
                    "type": "boolean",
                    "description": "Hide visitor IP addresses in log drains",
                },
                "sensitive_env_var_policy": {
                    "type": "string",
                    "description": "Whether new environment variables default to sensitive",
                    "enum": ["on", "off", "default"],
                },
                "enable_preview_feedback": {
                    "type": "string",
                    "description": "Toolbar feedback on preview deployments",
                    "enum": ["on", "off", "default"],
                },
                "enable_production_feedback": {
                    "type": "string",
                    "description": "Toolbar feedback on production deployments",
                    "enum": ["on", "off", "default"],
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.teams.delete",
        "provider": "vercel",
        "description": "Delete a team and everything it owns",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "new_default_team_id": {
                    "type": "string",
                    "description": "Team ID to make the new default team, from vercel.teams.list",
                },
                "reason": {
                    "type": "string",
                    "description": "Why the team is being deleted",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.teams.request_access",
        "provider": "vercel",
        "description": "Request to join a team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID or slug to request access to",
                },
                "origin": {
                    "type": "string",
                    "description": "Where the request comes from",
                    "enum": [
                        "import",
                        "teams",
                        "github",
                        "gitlab",
                        "bitbucket",
                        "feedback",
                        "organization-teams",
                    ],
                },
                "commit_id": {
                    "type": "string",
                    "description": "Commit SHA that triggered the request, for Git origins",
                },
                "repo_id": {
                    "type": "string",
                    "description": "Repository ID, for Git origins",
                },
                "repo_path": {
                    "type": "string",
                    "description": "Repository path, for Git origins",
                },
            },
            "required": ["team_id", "origin"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.teams.get_access_request",
        "provider": "vercel",
        "description": "Get the status of a user's request to join a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "user_id": {
                    "type": "string",
                    "description": "User ID that requested access",
                },
            },
            "required": ["team_id", "user_id"],
        },
        "required_scopes": ["teams:read"],
    },
    {
        "capability_id": "vercel.teams.join",
        "provider": "vercel",
        "description": "Join a team with an invite code",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID to join",
                },
                "invite_code": {
                    "type": "string",
                    "description": "Invite code shared by the team",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.teams.delete_invite_code",
        "provider": "vercel",
        "description": "Revoke a team invite code so it can no longer be used to join",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "invite_id": {
                    "type": "string",
                    "description": "Invite code ID to delete",
                },
            },
            "required": ["team_id", "invite_id"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.team_members.list",
        "provider": "vercel",
        "description": "List a team's members with role, join date and confirmation state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of members to return",
                },
                "since": {
                    "type": "integer",
                    "description": "Only members added after this Unix ms timestamp",
                },
                "until": {
                    "type": "integer",
                    "description": "Only members added before this Unix ms timestamp",
                },
                "search": {
                    "type": "string",
                    "description": "Search by name, username, or email",
                },
                "role": {
                    "type": "string",
                    "description": "Only members with this team role",
                    "enum": TEAM_ROLES,
                },
                "exclude_project_id": {
                    "type": "string",
                    "description": "Leave out members of this project",
                },
                "eligible_for_project_id": {
                    "type": "string",
                    "description": "Only members who can be added to this project",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["teams:read"],
        "scope_options": [
            {
                "scope": "teams:read",
                "label": "Read team members and access requests",
                "capabilities": [
                    "vercel.team_members.list",
                    "vercel.teams.get_access_request",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.team_members.invite",
        "provider": "vercel",
        "description": "Invite a user to a team by email",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "email": {
                    "type": "string",
                    "description": "Email address of the person to invite",
                },
                "role": {
                    "type": "string",
                    "description": "Team role to grant",
                    "enum": TEAM_ROLES,
                },
                "projects": {
                    "type": "array",
                    "description": "Projects to give the invitee access to",
                    "items": PROJECT_ROLE_ITEM,
                },
            },
            "required": ["team_id", "email"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.team_members.update",
        "provider": "vercel",
        "description": "Change a team member's role, confirm a join request, or set project access",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "uid": {
                    "type": "string",
                    "description": "User ID from vercel.team_members.list",
                },
                "role": {
                    "type": "string",
                    "description": "New team role",
                    "enum": TEAM_ROLES,
                },
                "confirmed": {
                    "type": "boolean",
                    "description": "Set true to accept a pending access request",
                },
                "projects": {
                    "type": "array",
                    "description": "Project roles to set for the member",
                    "items": PROJECT_ROLE_ITEM,
                },
            },
            "required": ["team_id", "uid"],
        },
        "required_scopes": ["teams:write"],
    },
    {
        "capability_id": "vercel.team_members.remove",
        "provider": "vercel",
        "description": "Remove a member from a team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "uid": {
                    "type": "string",
                    "description": "User ID from vercel.team_members.list",
                },
                "new_default_team_id": {
                    "type": "string",
                    "description": "Team ID to set as the removed user's new default team",
                },
            },
            "required": ["team_id", "uid"],
        },
        "required_scopes": ["teams:write"],
    },
    # --- Webhooks ---
    {
        "capability_id": "vercel.webhooks.list",
        "provider": "vercel",
        "description": "List account or team webhooks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Only webhooks for this project",
                    "x-enum-from": "vercel.projects.list",
                },
            },
        },
        "required_scopes": ["webhooks:read"],
        "scope_options": [
            {
                "scope": "webhooks:read",
                "label": "Read webhooks",
                "capabilities": [
                    "vercel.webhooks.list",
                    "vercel.webhooks.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.webhooks.get",
        "provider": "vercel",
        "description": "Get a webhook by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": {
                    "type": "string",
                    "description": "Webhook ID from vercel.webhooks.list",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": ["webhooks:read"],
    },
    {
        "capability_id": "vercel.webhooks.create",
        "provider": "vercel",
        "description": "Create a webhook that posts selected events to a URL",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "HTTPS endpoint that receives the events",
                },
                "events": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": WEBHOOK_EVENTS},
                    "description": "Event types to send, such as deployment.created",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Limit to these project IDs, from vercel.projects.list",
                },
            },
            "required": ["url", "events"],
        },
        "required_scopes": ["webhooks:write"],
        "scope_options": [
            {
                "scope": "webhooks:write",
                "label": "Create and delete webhooks",
                "capabilities": [
                    "vercel.webhooks.create",
                    "vercel.webhooks.delete",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.webhooks.delete",
        "provider": "vercel",
        "description": "Remove a webhook so Vercel stops sending events to its URL",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": {
                    "type": "string",
                    "description": "Webhook ID from vercel.webhooks.list",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": ["webhooks:write"],
    },
    # --- Drains ---
    {
        "capability_id": "vercel.drains.list",
        "provider": "vercel",
        "description": "List drains that forward logs, traces, or analytics to external endpoints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Only drains for this project",
                    "x-enum-from": "vercel.projects.list",
                },
                "include_delivery_stats": {
                    "type": "boolean",
                    "description": "Include delivery health for the last 24 hours",
                },
            },
        },
        "required_scopes": ["log_drains:read"],
    },
    {
        "capability_id": "vercel.drains.get",
        "provider": "vercel",
        "description": "Get a drain by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drain_id": {
                    "type": "string",
                    "description": "Drain ID from vercel.drains.list",
                },
                "include_delivery_stats": {
                    "type": "boolean",
                    "description": "Include delivery health for the last 24 hours",
                },
            },
            "required": ["drain_id"],
        },
        "required_scopes": ["log_drains:read"],
    },
    {
        "capability_id": "vercel.drains.create",
        "provider": "vercel",
        "description": "Create a drain that forwards telemetry to an HTTP, OTLP, or S3 endpoint",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the drain"},
                "projects": {
                    "type": "string",
                    "description": "Apply to all projects or only project_ids",
                    "enum": ["all", "some"],
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs when projects is some, from vercel.projects.list",
                },
                "schemas": {
                    "type": "object",
                    "description": 'Data schemas to send, such as {"log": {"version": "v1"}}',
                },
                "delivery": {
                    "type": "object",
                    "description": "Delivery target with type, endpoint, encoding, and headers",
                },
                "sampling": {
                    "type": "array",
                    "description": "Sampling rules with type and rate between 0 and 1",
                    "items": {"type": "object"},
                },
                "filter": {
                    "type": "object",
                    "description": "Filter that limits which records are sent",
                },
                "source": {
                    "type": "object",
                    "description": 'Source of the drain, such as {"kind": "self-served"}',
                },
            },
            "required": ["name", "projects", "schemas", "delivery"],
        },
        "required_scopes": ["log_drains:write"],
        "scope_options": [
            {
                "scope": "log_drains:write",
                "label": "Create, update, test and delete drains",
                "capabilities": [
                    "vercel.drains.create",
                    "vercel.drains.update",
                    "vercel.drains.delete",
                    "vercel.drains.test",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.drains.update",
        "provider": "vercel",
        "description": "Update a drain or enable and disable it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drain_id": {
                    "type": "string",
                    "description": "Drain ID from vercel.drains.list",
                },
                "name": {"type": "string", "description": "New drain name"},
                "projects": {
                    "type": "string",
                    "description": "Apply to all projects or only project_ids",
                    "enum": ["all", "some"],
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs when projects is some, from vercel.projects.list",
                },
                "schemas": {
                    "type": "object",
                    "description": "Data schemas to send",
                },
                "delivery": {
                    "type": "object",
                    "description": "Delivery target with type, endpoint, encoding, and headers",
                },
                "sampling": {
                    "type": "array",
                    "description": "Sampling rules with type and rate between 0 and 1",
                    "items": {"type": "object"},
                },
                "filter": {
                    "type": "object",
                    "description": "Filter that limits which records are sent",
                },
                "status": {
                    "type": "string",
                    "description": "Enable or disable the drain",
                    "enum": ["enabled", "disabled"],
                },
            },
            "required": ["drain_id"],
        },
        "required_scopes": ["log_drains:write"],
    },
    {
        "capability_id": "vercel.drains.delete",
        "provider": "vercel",
        "description": "Remove a drain so Vercel stops forwarding its logs, traces or metrics",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drain_id": {
                    "type": "string",
                    "description": "Drain ID from vercel.drains.list",
                },
            },
            "required": ["drain_id"],
        },
        "required_scopes": ["log_drains:write"],
    },
    {
        "capability_id": "vercel.drains.test",
        "provider": "vercel",
        "description": "Send a test payload to validate a drain delivery configuration",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schemas": {
                    "type": "object",
                    "description": 'Data schemas to test, such as {"log": {"version": "v1"}}',
                },
                "delivery": {
                    "type": "object",
                    "description": "Delivery target with type, endpoint, encoding, and headers",
                },
            },
            "required": ["schemas", "delivery"],
        },
        "required_scopes": ["log_drains:write"],
    },
    # --- Events ---
    {
        "capability_id": "vercel.events.list",
        "provider": "vercel",
        "description": "List audit events for the user or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max number of events to return",
                },
                "since": {
                    "type": "string",
                    "description": "Only events after this ISO date or Unix ms timestamp",
                },
                "until": {
                    "type": "string",
                    "description": "Only events before this ISO date or Unix ms timestamp",
                },
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event types from vercel.events.list_types",
                },
                "principal_id": {
                    "type": "string",
                    "description": "Only events by this user, from vercel.team_members.list",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only events for these project IDs",
                },
                "entity_id": {
                    "type": "string",
                    "description": "Only events about this entity ID",
                },
                "with_payload": {
                    "type": "boolean",
                    "description": "Include the full event payload",
                },
            },
        },
        "required_scopes": ["events:read"],
        "scope_options": [
            {
                "scope": "events:read",
                "label": "Read audit events",
                "capabilities": [
                    "vercel.events.list",
                    "vercel.events.list_types",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "vercel.events.list_types",
        "provider": "vercel",
        "description": "List the audit event types that can be used as filters",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["events:read"],
    },
    # --- Edge cache ---
    {
        "capability_id": "vercel.edge_cache.invalidate_by_tags",
        "provider": "vercel",
        "description": "Mark cached responses with the given tags as stale so they revalidate",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 16,
                    "description": "Cache tags to invalidate",
                },
                "target": {
                    "type": "string",
                    "description": "Environment to invalidate",
                    "enum": ["production", "preview"],
                },
            },
            "required": ["project_id", "tags"],
        },
        "required_scopes": ["edge_cache:write"],
        "scope_options": [
            {
                "scope": "edge_cache:write",
                "label": "Invalidate and purge the edge cache",
                "capabilities": [
                    "vercel.edge_cache.invalidate_by_tags",
                    "vercel.edge_cache.delete_by_tags",
                    "vercel.edge_cache.invalidate_by_src_images",
                    "vercel.edge_cache.delete_by_src_images",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "vercel.edge_cache.delete_by_tags",
        "provider": "vercel",
        "description": "Purge cached responses with the given tags so the next request is a cache miss",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 16,
                    "description": "Cache tags to purge",
                },
                "target": {
                    "type": "string",
                    "description": "Environment to purge",
                    "enum": ["production", "preview"],
                },
                "revalidation_deadline_seconds": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds to keep serving stale content while revalidating",
                },
            },
            "required": ["project_id", "tags"],
        },
        "required_scopes": ["edge_cache:write"],
    },
    {
        "capability_id": "vercel.edge_cache.invalidate_by_src_images",
        "provider": "vercel",
        "description": "Mark optimized images built from the given source images as stale",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "src_images": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Source image paths or URLs",
                },
            },
            "required": ["project_id", "src_images"],
        },
        "required_scopes": ["edge_cache:write"],
    },
    {
        "capability_id": "vercel.edge_cache.delete_by_src_images",
        "provider": "vercel",
        "description": "Purge optimized images built from the given source images",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "src_images": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Source image paths or URLs",
                },
                "revalidation_deadline_seconds": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds to keep serving stale content while revalidating",
                },
            },
            "required": ["project_id", "src_images"],
        },
        "required_scopes": ["edge_cache:write"],
    },
    # --- Access groups ---
    {
        "capability_id": "vercel.access_groups.list",
        "provider": "vercel",
        "description": "List the team's access groups, optionally for one project or member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by access group name",
                },
                "members_limit": {
                    "type": "integer",
                    "description": "Number of members to include per group",
                    "minimum": 1,
                },
                "projects_limit": {
                    "type": "integer",
                    "description": "Number of projects to include per group",
                    "minimum": 1,
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "next": {
                    "type": "string",
                    "description": "Continuation cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["access_groups:read"],
        "scope_options": [
            {
                "scope": "access_groups:read",
                "label": "Read access groups",
                "capabilities": [
                    "vercel.access_groups.list",
                    "vercel.access_groups.get",
                    "vercel.access_groups.list_members",
                    "vercel.access_groups.list_projects",
                    "vercel.access_groups.get_project",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.access_groups.get",
        "provider": "vercel",
        "description": "Get an access group's name, roles, member count and project count",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                }
            },
            "required": ["access_group_id"],
        },
        "required_scopes": ["access_groups:read"],
    },
    {
        "capability_id": "vercel.access_groups.create",
        "provider": "vercel",
        "description": "Create an access group that grants members roles on chosen projects",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the access group"},
                "projects": {
                    "type": "array",
                    "description": "Projects to grant, each with projectId and role",
                    "items": {
                        "type": "object",
                        "properties": {
                            "projectId": {"type": "string"},
                            "role": {
                                "type": "string",
                                "enum": [
                                    "ADMIN",
                                    "PROJECT_VIEWER",
                                    "PROJECT_DEVELOPER",
                                ],
                            },
                        },
                    },
                },
                "members_to_add": {
                    "type": "array",
                    "description": "User IDs from vercel.team_members.list to add",
                    "items": {"type": "string"},
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["access_groups:write"],
        "scope_options": [
            {
                "scope": "access_groups:write",
                "label": "Manage access groups",
                "capabilities": [
                    "vercel.access_groups.create",
                    "vercel.access_groups.update",
                    "vercel.access_groups.delete",
                    "vercel.access_groups.add_project",
                    "vercel.access_groups.update_project",
                    "vercel.access_groups.remove_project",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.access_groups.update",
        "provider": "vercel",
        "description": "Update an access group's name, projects or members",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "name": {
                    "type": "string",
                    "description": "New name for the access group",
                },
                "projects": {
                    "type": "array",
                    "description": "Projects to set, each with projectId and role",
                    "items": {
                        "type": "object",
                        "properties": {
                            "projectId": {"type": "string"},
                            "role": {
                                "type": "string",
                                "enum": [
                                    "ADMIN",
                                    "PROJECT_VIEWER",
                                    "PROJECT_DEVELOPER",
                                ],
                            },
                        },
                    },
                },
                "members_to_add": {
                    "type": "array",
                    "description": "User IDs from vercel.team_members.list to add",
                    "items": {"type": "string"},
                },
                "members_to_remove": {
                    "type": "array",
                    "description": "User IDs from vercel.access_groups.list_members to remove",
                    "items": {"type": "string"},
                },
            },
            "required": ["access_group_id"],
        },
        "required_scopes": ["access_groups:write"],
    },
    {
        "capability_id": "vercel.access_groups.delete",
        "provider": "vercel",
        "description": "Delete an access group; its members lose the project roles it granted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                }
            },
            "required": ["access_group_id"],
        },
        "required_scopes": ["access_groups:write"],
    },
    {
        "capability_id": "vercel.access_groups.list_members",
        "provider": "vercel",
        "description": "List the team members who belong to an access group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "next": {
                    "type": "string",
                    "description": "Continuation cursor from pagination.next of the previous response",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by member name, username or email",
                },
            },
            "required": ["access_group_id"],
        },
        "required_scopes": ["access_groups:read"],
    },
    {
        "capability_id": "vercel.access_groups.list_projects",
        "provider": "vercel",
        "description": "List the projects an access group grants access to, with roles",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "next": {
                    "type": "string",
                    "description": "Continuation cursor from pagination.next of the previous response",
                },
            },
            "required": ["access_group_id"],
        },
        "required_scopes": ["access_groups:read"],
    },
    {
        "capability_id": "vercel.access_groups.add_project",
        "provider": "vercel",
        "description": "Grant an access group a role on a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "role": {
                    "type": "string",
                    "description": "Project role to grant",
                    "enum": ["ADMIN", "PROJECT_VIEWER", "PROJECT_DEVELOPER"],
                },
            },
            "required": ["access_group_id", "project_id", "role"],
        },
        "required_scopes": ["access_groups:write"],
    },
    {
        "capability_id": "vercel.access_groups.get_project",
        "provider": "vercel",
        "description": "Get an access group's role on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["access_group_id", "project_id"],
        },
        "required_scopes": ["access_groups:read"],
    },
    {
        "capability_id": "vercel.access_groups.update_project",
        "provider": "vercel",
        "description": "Change an access group's role on a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "role": {
                    "type": "string",
                    "description": "New project role",
                    "enum": ["ADMIN", "PROJECT_VIEWER", "PROJECT_DEVELOPER"],
                },
            },
            "required": ["access_group_id", "project_id", "role"],
        },
        "required_scopes": ["access_groups:write"],
    },
    {
        "capability_id": "vercel.access_groups.remove_project",
        "provider": "vercel",
        "description": "Remove a project from an access group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_group_id": {
                    "type": "string",
                    "description": "Access group ID or name from vercel.access_groups.list",
                    "x-enum-from": "vercel.access_groups.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["access_group_id", "project_id"],
        },
        "required_scopes": ["access_groups:write"],
    },
    # --- AI Gateway ---
    {
        "capability_id": "vercel.ai_gateway.list_budgets",
        "provider": "vercel",
        "description": "List AI Gateway spend budgets by team, project, user or API key scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope_type": {
                    "type": "string",
                    "description": "Only budgets of this scope",
                    "enum": ["team", "project", "user", "api-key"],
                },
                "include_default_covered": {
                    "type": "boolean",
                    "description": "Include rows inherited from a budget default",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
        },
        "required_scopes": ["ai_gateway:read"],
        "scope_options": [
            {
                "scope": "ai_gateway:read",
                "label": "Read AI Gateway settings",
                "capabilities": [
                    "vercel.ai_gateway.list_budgets",
                    "vercel.ai_gateway.list_budget_defaults",
                    "vercel.ai_gateway.list_byok_credentials",
                    "vercel.ai_gateway.get_byok_credential",
                    "vercel.ai_gateway.list_virtual_model_configs",
                    "vercel.ai_gateway.get_virtual_model_config",
                    "vercel.ai_gateway.list_routers",
                    "vercel.ai_gateway.list_rules",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.ai_gateway.upsert_budget",
        "provider": "vercel",
        "description": "Create or update an AI Gateway spend budget",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope_type": {
                    "type": "string",
                    "description": "What the budget applies to",
                    "enum": ["team", "project", "user"],
                },
                "limit_amount": {
                    "type": "number",
                    "description": "Budget limit in US dollars",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list when scope_type is project",
                    "x-enum-from": "vercel.projects.list",
                },
                "user_id": {
                    "type": "string",
                    "description": "User ID from vercel.team_members.list when scope_type is user",
                },
                "refresh_period": {
                    "type": "string",
                    "description": "How often the budget resets",
                    "enum": ["daily", "weekly", "monthly", "none"],
                },
                "include_byok_in_quota": {
                    "type": "boolean",
                    "description": "Count BYOK usage toward the budget",
                },
                "alert_thresholds": {
                    "type": "array",
                    "description": "Spend percentages that trigger alerts",
                    "items": {"type": "integer", "enum": [50, 75, 100]},
                },
            },
            "required": ["scope_type", "limit_amount"],
        },
        "required_scopes": ["ai_gateway:write"],
        "scope_options": [
            {
                "scope": "ai_gateway:write",
                "label": "Manage AI Gateway budgets, credentials and rules",
                "capabilities": [
                    "vercel.ai_gateway.upsert_budget",
                    "vercel.ai_gateway.archive_budget",
                    "vercel.ai_gateway.upsert_budget_default",
                    "vercel.ai_gateway.archive_budget_default",
                    "vercel.ai_gateway.create_byok_credential",
                    "vercel.ai_gateway.update_byok_credential",
                    "vercel.ai_gateway.delete_byok_credential",
                    "vercel.ai_gateway.create_virtual_model_config",
                    "vercel.ai_gateway.update_virtual_model_config",
                    "vercel.ai_gateway.delete_virtual_model_config",
                    "vercel.ai_gateway.create_rule",
                    "vercel.ai_gateway.update_rule",
                    "vercel.ai_gateway.delete_rule",
                    "vercel.ai_gateway.update_api_key_quota",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.ai_gateway.archive_budget",
        "provider": "vercel",
        "description": "Archive a team, project or user AI Gateway budget so it stops applying",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope_type": {
                    "type": "string",
                    "description": "Scope of the budget to archive",
                    "enum": ["team", "project", "user"],
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list when scope_type is project",
                    "x-enum-from": "vercel.projects.list",
                },
                "user_id": {
                    "type": "string",
                    "description": "User ID when scope_type is user",
                },
            },
            "required": ["scope_type"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.list_budget_defaults",
        "provider": "vercel",
        "description": "List default AI Gateway budgets set per team, project, key or user scope",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.upsert_budget_default",
        "provider": "vercel",
        "description": "Create or update a default budget for a scope",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope_type": {
                    "type": "string",
                    "description": "Scope the default applies to",
                    "enum": ["team", "project", "api-key", "user"],
                },
                "limit_amount": {
                    "type": "number",
                    "description": "Default budget limit in US dollars",
                },
                "refresh_period": {
                    "type": "string",
                    "description": "How often the budget resets",
                    "enum": ["daily", "weekly", "monthly", "none"],
                },
                "alert_thresholds": {
                    "type": "array",
                    "description": "Spend percentages that trigger alerts",
                    "items": {"type": "integer", "enum": [50, 75, 100]},
                },
            },
            "required": ["scope_type", "limit_amount"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.archive_budget_default",
        "provider": "vercel",
        "description": "Remove the default budget for a scope",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope_type": {
                    "type": "string",
                    "description": "Scope of the default to remove",
                    "enum": ["team", "project", "api-key", "user"],
                }
            },
            "required": ["scope_type"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.list_byok_credentials",
        "provider": "vercel",
        "description": "List bring-your-own-key provider credentials (values never returned)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
                "provider_slug": {
                    "type": "string",
                    "description": "Only credentials for this provider, such as openai",
                },
                "include_deleted": {
                    "type": "boolean",
                    "description": "Include soft-deleted credentials",
                },
                "include_model_mappings": {
                    "type": "boolean",
                    "description": "Include model mappings per credential",
                },
            },
        },
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.get_byok_credential",
        "provider": "vercel",
        "description": "Get a BYOK credential's metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": {
                    "type": "string",
                    "description": "BYOK credential ID from vercel.ai_gateway.list_byok_credentials",
                },
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
            },
            "required": ["credential_id"],
        },
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.create_byok_credential",
        "provider": "vercel",
        "description": "Store a provider API credential for AI Gateway to use",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider_slug": {
                    "type": "string",
                    "description": "Provider slug, such as openai or anthropic",
                },
                "name": {
                    "type": "string",
                    "description": "Display name for the credential",
                },
                "credential": {
                    "type": "object",
                    "description": "Provider credential fields, such as apiKey",
                },
                "active": {
                    "type": "boolean",
                    "description": "Whether the credential can be used",
                },
                "zero_data_retention": {
                    "type": "boolean",
                    "description": "Attest the provider account has zero data retention",
                },
                "mappings": {
                    "type": "array",
                    "description": "Model mappings with gatewayModelSlug and customModelId",
                    "items": {
                        "type": "object",
                        "properties": {
                            "gatewayModelSlug": {"type": "string"},
                            "customModelId": {"type": "string"},
                        },
                    },
                },
            },
            "required": ["provider_slug", "name", "credential"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.update_byok_credential",
        "provider": "vercel",
        "description": "Rename, enable or disable a BYOK credential",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": {
                    "type": "string",
                    "description": "BYOK credential ID from vercel.ai_gateway.list_byok_credentials",
                },
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
                "name": {"type": "string", "description": "New display name"},
                "active": {
                    "type": "boolean",
                    "description": "Whether the credential can be used",
                },
                "zero_data_retention": {
                    "type": "boolean",
                    "description": "Attest the provider account has zero data retention",
                },
            },
            "required": ["credential_id"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.delete_byok_credential",
        "provider": "vercel",
        "description": "Delete a bring-your-own-key provider credential and its model mappings",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": {
                    "type": "string",
                    "description": "BYOK credential ID from vercel.ai_gateway.list_byok_credentials",
                },
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
            },
            "required": ["credential_id"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.list_virtual_model_configs",
        "provider": "vercel",
        "description": "List virtual model configs that map a model slug to provider routing",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from cursor of the previous response",
                },
                "include_archived": {
                    "type": "boolean",
                    "description": "Include archived configs",
                },
            },
        },
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.get_virtual_model_config",
        "provider": "vercel",
        "description": "Get a virtual model config's routing and fallback settings by slug",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Virtual model slug from vercel.ai_gateway.list_virtual_model_configs",
                },
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
            },
            "required": ["slug"],
        },
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.create_virtual_model_config",
        "provider": "vercel",
        "description": "Define a virtual model slug that routes requests to chosen providers",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "config": {
                    "type": "object",
                    "description": "Virtual model config fields such as virtualModelSlug, models and description",
                }
            },
            "required": ["config"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.update_virtual_model_config",
        "provider": "vercel",
        "description": "Change the routing or fallbacks of a virtual model config by slug",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Virtual model slug from vercel.ai_gateway.list_virtual_model_configs",
                },
                "config": {
                    "type": "object",
                    "description": "Virtual model config fields to change",
                },
            },
            "required": ["slug", "config"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.delete_virtual_model_config",
        "provider": "vercel",
        "description": "Archive a virtual model config so its slug stops routing requests",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Virtual model slug from vercel.ai_gateway.list_virtual_model_configs",
                },
                "owner_id": {
                    "type": "string",
                    "description": "Owner team ID; defaults to the token's team",
                },
            },
            "required": ["slug"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.list_routers",
        "provider": "vercel",
        "description": "List the team's active and archived custom AI Gateway routers",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.list_rules",
        "provider": "vercel",
        "description": "List the team's AI Gateway routing rules, oldest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_disabled": {
                    "type": "boolean",
                    "description": "Include disabled rules",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
        },
        "required_scopes": ["ai_gateway:read"],
    },
    {
        "capability_id": "vercel.ai_gateway.create_rule",
        "provider": "vercel",
        "description": "Add an AI Gateway routing rule that matches requests and applies an action",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule": {
                    "type": "object",
                    "description": "Rule fields: type, match, action, description and enabled",
                }
            },
            "required": ["rule"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.update_rule",
        "provider": "vercel",
        "description": "Enable, disable or change the action or description of a routing rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule": {
                    "type": "object",
                    "description": "Rule fields to change, including ruleId from vercel.ai_gateway.list_rules",
                }
            },
            "required": ["rule"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.delete_rule",
        "provider": "vercel",
        "description": "Remove an AI Gateway routing rule so it stops matching requests",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Rule ID from vercel.ai_gateway.list_rules",
                }
            },
            "required": ["rule_id"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    {
        "capability_id": "vercel.ai_gateway.update_api_key_quota",
        "provider": "vercel",
        "description": "Set the spend quota on an AI Gateway API key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_key_id": {
                    "type": "string",
                    "description": "AI Gateway API key ID from the Vercel dashboard",
                },
                "limit_amount": {
                    "type": "number",
                    "description": "Quota limit in US dollars",
                },
                "include_byok_in_quota": {
                    "type": "boolean",
                    "description": "Count BYOK usage toward the quota",
                },
                "refresh_period": {
                    "type": "string",
                    "description": "How often the quota resets",
                    "enum": ["daily", "weekly", "monthly", "none"],
                },
                "active": {
                    "type": "boolean",
                    "description": "Whether the quota is enforced",
                },
                "archived": {
                    "type": "boolean",
                    "description": "Archive the quota without touching the key",
                },
                "alert_thresholds": {
                    "type": "array",
                    "description": "Spend percentages that trigger alerts",
                    "items": {"type": "integer", "enum": [50, 75, 100]},
                },
            },
            "required": ["api_key_id"],
        },
        "required_scopes": ["ai_gateway:write"],
    },
    # --- Remote Cache ---
    {
        "capability_id": "vercel.remote_cache.get_status",
        "provider": "vercel",
        "description": "Get whether Remote Caching is enabled for this account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["remote_cache:read"],
        "scope_options": [
            {
                "scope": "remote_cache:read",
                "label": "Read Remote Cache status and artifacts",
                "capabilities": [
                    "vercel.remote_cache.get_status",
                    "vercel.remote_cache.query_artifacts",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.remote_cache.query_artifacts",
        "provider": "vercel",
        "description": "Look up size and duration info for cached artifacts by hash",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hashes": {
                    "type": "array",
                    "description": "Artifact hashes from Turborepo or Nx output",
                    "items": {"type": "string"},
                }
            },
            "required": ["hashes"],
        },
        "required_scopes": ["remote_cache:read"],
    },
    {
        "capability_id": "vercel.remote_cache.record_events",
        "provider": "vercel",
        "description": "Record Remote Cache hit and miss events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "events": {
                    "type": "array",
                    "description": "Events with sessionId, source, event and hash",
                    "items": {
                        "type": "object",
                        "properties": {
                            "sessionId": {"type": "string"},
                            "source": {"type": "string", "enum": ["LOCAL", "REMOTE"]},
                            "event": {"type": "string", "enum": ["HIT", "MISS"]},
                            "hash": {"type": "string"},
                            "duration": {"type": "number"},
                        },
                        "required": ["sessionId", "source", "event", "hash"],
                    },
                },
                "ci": {
                    "type": "string",
                    "description": "CI environment name, such as github-actions",
                },
                "interactive": {
                    "type": "integer",
                    "description": "1 if run from an interactive shell, else 0",
                    "enum": [0, 1],
                },
            },
            "required": ["events"],
        },
        "required_scopes": ["remote_cache:write"],
        "scope_options": [
            {
                "scope": "remote_cache:write",
                "label": "Manage Remote Cache artifacts and events",
                "capabilities": [
                    "vercel.remote_cache.record_events",
                    "vercel.remote_cache.delete_all",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.remote_cache.delete_all",
        "provider": "vercel",
        "description": "Delete every artifact in the Remote Cache",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["remote_cache:write"],
    },
    # --- Auth tokens ---
    {
        "capability_id": "vercel.auth_tokens.list",
        "provider": "vercel",
        "description": "List the user's auth tokens (metadata only)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["auth_tokens:read"],
        "scope_options": [
            {
                "scope": "auth_tokens:read",
                "label": "Read auth token metadata",
                "capabilities": ["vercel.auth_tokens.list", "vercel.auth_tokens.get"],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.auth_tokens.get",
        "provider": "vercel",
        "description": "Get metadata for an auth token",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token_id": {
                    "type": "string",
                    "description": "Token ID from vercel.auth_tokens.list, or current",
                }
            },
            "required": ["token_id"],
        },
        "required_scopes": ["auth_tokens:read"],
    },
    {
        "capability_id": "vercel.auth_tokens.delete",
        "provider": "vercel",
        "description": "Revoke an auth token",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token_id": {
                    "type": "string",
                    "description": "Token ID from vercel.auth_tokens.list, or current",
                }
            },
            "required": ["token_id"],
        },
        "required_scopes": ["auth_tokens:write"],
        "scope_options": [
            {
                "scope": "auth_tokens:write",
                "label": "Revoke auth tokens",
                "capabilities": ["vercel.auth_tokens.delete"],
                "default": False,
            }
        ],
    },
    # --- Billing ---
    {
        "capability_id": "vercel.billing.list_charges",
        "provider": "vercel",
        "description": "List FOCUS billing charges for a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": {
                    "type": "string",
                    "description": "Inclusive start as an ISO 8601 UTC date-time",
                },
                "to": {
                    "type": "string",
                    "description": "Exclusive end as an ISO 8601 UTC date-time",
                },
            },
            "required": ["from", "to"],
        },
        "required_scopes": ["billing:read"],
        "scope_options": [
            {
                "scope": "billing:read",
                "label": "Read billing charges and commitments",
                "capabilities": [
                    "vercel.billing.list_charges",
                    "vercel.billing.list_contract_commitments",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.billing.list_contract_commitments",
        "provider": "vercel",
        "description": "List FOCUS contract commitments",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["billing:read"],
    },
    {
        "capability_id": "vercel.billing.buy_credits",
        "provider": "vercel",
        "description": "Buy v0, AI Gateway or agent credits; charges the team's card now and is not idempotent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credit_type": {
                    "type": "string",
                    "enum": ["v0", "gateway", "agent"],
                    "description": "Which credits to buy: v0, AI Gateway or agent",
                },
                "amount": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of credits to buy",
                },
            },
            "required": ["credit_type", "amount"],
        },
        "required_scopes": ["billing:write"],
        "scope_options": [
            {
                "scope": "billing:write",
                "label": "Purchase credits",
                "capabilities": ["vercel.billing.buy_credits"],
                "default": False,
            }
        ],
    },
    # --- Bulk redirects ---
    {
        "capability_id": "vercel.bulk_redirects.list",
        "provider": "vercel",
        "description": "List a project's bulk redirects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "version_id": {
                    "type": "string",
                    "description": "Version ID from vercel.bulk_redirects.list_versions",
                },
                "q": {"type": "string", "description": "Search source and destination"},
                "page": {
                    "type": "integer",
                    "description": "Page number starting at 1",
                    "minimum": 1,
                },
                "per_page": {
                    "type": "integer",
                    "description": "Results per page",
                    "minimum": 1,
                },
                "sort_by": {
                    "type": "string",
                    "description": "Field to sort by",
                    "enum": ["source", "destination", "statusCode"],
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction",
                    "enum": ["asc", "desc"],
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["redirects:read"],
        "scope_options": [
            {
                "scope": "redirects:read",
                "label": "Read bulk redirects",
                "capabilities": [
                    "vercel.bulk_redirects.list",
                    "vercel.bulk_redirects.list_versions",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.bulk_redirects.stage",
        "provider": "vercel",
        "description": "Stage a new set of redirects for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list that owns the project",
                    "x-enum-from": "vercel.teams.list",
                },
                "redirects": {
                    "type": "array",
                    "description": "Redirects with source, destination and statusCode",
                    "items": {"type": "object"},
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Replace all staged redirects instead of merging",
                },
                "name": {
                    "type": "string",
                    "description": "Name for the staged version",
                },
            },
            "required": ["project_id", "team_id"],
        },
        "required_scopes": ["redirects:write"],
        "scope_options": [
            {
                "scope": "redirects:write",
                "label": "Manage bulk redirects",
                "capabilities": [
                    "vercel.bulk_redirects.stage",
                    "vercel.bulk_redirects.edit",
                    "vercel.bulk_redirects.delete",
                    "vercel.bulk_redirects.restore",
                    "vercel.bulk_redirects.update_version",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.bulk_redirects.edit",
        "provider": "vercel",
        "description": "Edit one staged redirect, matched by source",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "redirect": {
                    "type": "object",
                    "description": "Redirect with the source to match and new fields",
                },
                "restore": {
                    "type": "boolean",
                    "description": "Restore this redirect from production instead",
                },
                "name": {
                    "type": "string",
                    "description": "Name for the staged version",
                },
            },
            "required": ["project_id", "redirect"],
        },
        "required_scopes": ["redirects:write"],
    },
    {
        "capability_id": "vercel.bulk_redirects.delete",
        "provider": "vercel",
        "description": "Delete staged redirects, matched by source",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "redirects": {
                    "type": "array",
                    "description": "Sources of the redirects to delete",
                    "items": {"type": "string"},
                },
                "name": {
                    "type": "string",
                    "description": "Name for the staged version",
                },
            },
            "required": ["project_id", "redirects"],
        },
        "required_scopes": ["redirects:write"],
    },
    {
        "capability_id": "vercel.bulk_redirects.restore",
        "provider": "vercel",
        "description": "Restore staged redirects to their production values",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "redirects": {
                    "type": "array",
                    "description": "Sources of the redirects to restore",
                    "items": {"type": "string"},
                },
                "name": {
                    "type": "string",
                    "description": "Name for the staged version",
                },
            },
            "required": ["project_id", "redirects"],
        },
        "required_scopes": ["redirects:write"],
    },
    {
        "capability_id": "vercel.bulk_redirects.list_versions",
        "provider": "vercel",
        "description": "List the version history of a project's redirects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["redirects:read"],
    },
    {
        "capability_id": "vercel.bulk_redirects.update_version",
        "provider": "vercel",
        "description": "Promote, restore or discard a redirects version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "version_id": {
                    "type": "string",
                    "description": "Version ID from vercel.bulk_redirects.list_versions",
                },
                "action": {
                    "type": "string",
                    "description": "What to do with the version",
                    "enum": ["promote", "restore", "discard"],
                },
                "name": {"type": "string", "description": "Name for the version"},
            },
            "required": ["project_id", "version_id", "action"],
        },
        "required_scopes": ["redirects:write"],
    },
    # --- Checks ---
    {
        "capability_id": "vercel.checks.list",
        "provider": "vercel",
        "description": "List the checks configured on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "blocks": {
                    "type": "string",
                    "description": "Only checks that block this stage",
                    "enum": [
                        "build-start",
                        "deployment-start",
                        "deployment-alias",
                        "deployment-promotion",
                        "none",
                    ],
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["checks:read"],
        "scope_options": [
            {
                "scope": "checks:read",
                "label": "Read deployment checks and check runs",
                "capabilities": [
                    "vercel.checks.list",
                    "vercel.checks.get",
                    "vercel.checks.list_runs",
                    "vercel.checks.list_deployment_runs",
                    "vercel.checks.get_deployment_run",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.checks.get",
        "provider": "vercel",
        "description": "Get a project check's targets, requirements, blocking stage and timeout",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "check_id": {
                    "type": "string",
                    "description": "Check ID from vercel.checks.list",
                },
            },
            "required": ["project_id", "check_id"],
        },
        "required_scopes": ["checks:read"],
    },
    {
        "capability_id": "vercel.checks.create",
        "provider": "vercel",
        "description": "Define a check that runs on a project's deployments and can block them",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {"type": "string", "description": "Check name"},
                "requires": {
                    "type": "string",
                    "description": "What the check needs before it runs",
                    "enum": ["build-ready", "deployment-url", "none"],
                },
                "blocks": {
                    "type": "string",
                    "description": "Stage the check blocks until it passes",
                    "enum": [
                        "build-start",
                        "deployment-start",
                        "deployment-alias",
                        "deployment-promotion",
                        "none",
                    ],
                },
                "targets": {
                    "type": "array",
                    "description": "Environments the check runs on, such as production",
                    "items": {"type": "string"},
                },
                "is_rerequestable": {
                    "type": "boolean",
                    "description": "Whether users can rerun the check",
                },
                "timeout": {"type": "number", "description": "Timeout in seconds"},
                "source": {
                    "type": "object",
                    "description": "Check source config, such as a GitHub check name",
                },
            },
            "required": ["project_id", "name", "requires"],
        },
        "required_scopes": ["checks:write"],
        "scope_options": [
            {
                "scope": "checks:write",
                "label": "Manage deployment checks and check runs",
                "capabilities": [
                    "vercel.checks.create",
                    "vercel.checks.update",
                    "vercel.checks.delete",
                    "vercel.checks.create_deployment_run",
                    "vercel.checks.update_deployment_run",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.checks.update",
        "provider": "vercel",
        "description": "Change a project check's name, targets, blocking stage or timeout",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "check_id": {
                    "type": "string",
                    "description": "Check ID from vercel.checks.list",
                },
                "name": {"type": "string", "description": "New check name"},
                "requires": {
                    "type": "string",
                    "description": "What the check needs before it runs",
                    "enum": ["build-ready", "deployment-url", "none"],
                },
                "blocks": {
                    "type": "string",
                    "description": "Stage the check blocks until it passes",
                    "enum": [
                        "build-start",
                        "deployment-start",
                        "deployment-alias",
                        "deployment-promotion",
                        "none",
                    ],
                },
                "targets": {
                    "type": "array",
                    "description": "Environments the check runs on",
                    "items": {"type": "string"},
                },
                "is_rerequestable": {
                    "type": "boolean",
                    "description": "Whether users can rerun the check",
                },
                "timeout": {"type": "number", "description": "Timeout in seconds"},
            },
            "required": ["project_id", "check_id"],
        },
        "required_scopes": ["checks:write"],
    },
    {
        "capability_id": "vercel.checks.delete",
        "provider": "vercel",
        "description": "Delete a project check together with all of its runs",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "check_id": {
                    "type": "string",
                    "description": "Check ID from vercel.checks.list",
                },
            },
            "required": ["project_id", "check_id"],
        },
        "required_scopes": ["checks:write"],
    },
    {
        "capability_id": "vercel.checks.list_runs",
        "provider": "vercel",
        "description": "List the runs of one project check across deployments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "check_id": {
                    "type": "string",
                    "description": "Check ID from vercel.checks.list",
                },
            },
            "required": ["project_id", "check_id"],
        },
        "required_scopes": ["checks:read"],
    },
    {
        "capability_id": "vercel.checks.list_deployment_runs",
        "provider": "vercel",
        "description": "List every check run on a deployment with its status and conclusion",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                }
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["checks:read"],
    },
    {
        "capability_id": "vercel.checks.get_deployment_run",
        "provider": "vercel",
        "description": "Get one check run on a deployment, with status, conclusion and output",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                },
                "check_run_id": {
                    "type": "string",
                    "description": "Check run ID from vercel.checks.list_deployment_runs",
                },
            },
            "required": ["deployment_id", "check_run_id"],
        },
        "required_scopes": ["checks:read"],
    },
    {
        "capability_id": "vercel.checks.create_deployment_run",
        "provider": "vercel",
        "description": "Start a check run on a deployment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                },
                "check_id": {
                    "type": "string",
                    "description": "Check ID from vercel.checks.list",
                },
            },
            "required": ["deployment_id", "check_id"],
        },
        "required_scopes": ["checks:write"],
    },
    {
        "capability_id": "vercel.checks.update_deployment_run",
        "provider": "vercel",
        "description": "Report status or result for a deployment check run",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                },
                "check_run_id": {
                    "type": "string",
                    "description": "Check run ID from vercel.checks.list_deployment_runs",
                },
                "status": {
                    "type": "string",
                    "description": "Run status",
                    "enum": ["queued", "running", "completed"],
                },
                "conclusion": {
                    "type": "string",
                    "description": "Result when completed",
                    "enum": [
                        "canceled",
                        "skipped",
                        "timeout",
                        "failed",
                        "neutral",
                        "succeeded",
                    ],
                },
                "conclusion_text": {
                    "type": "string",
                    "description": "Short summary of the result",
                },
                "external_id": {
                    "type": "string",
                    "description": "Your system's ID for this run",
                },
                "external_url": {
                    "type": "string",
                    "description": "Link to details in your system",
                },
                "output": {
                    "type": "object",
                    "description": "Structured output, such as metrics",
                },
                "completed_at": {
                    "type": "number",
                    "description": "Completion time as a Unix ms timestamp",
                },
            },
            "required": ["deployment_id", "check_run_id"],
        },
        "required_scopes": ["checks:write"],
    },
    # --- Connect connectors ---
    {
        "capability_id": "vercel.connectors.list",
        "provider": "vercel",
        "description": "List the team's Connect connectors to third-party services",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by connector name, UID or service",
                },
                "type": {
                    "type": "string",
                    "description": "Comma-separated connector types, such as slack,github",
                },
                "service": {
                    "type": "string",
                    "description": "Comma-separated service identifiers",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort order",
                    "enum": ["name", "createdAt", "updatedAt"],
                },
            },
        },
        "required_scopes": ["connect:read"],
        "scope_options": [
            {
                "scope": "connect:read",
                "label": "Read Connect connectors",
                "capabilities": [
                    "vercel.connectors.list",
                    "vercel.connectors.get",
                    "vercel.connectors.list_projects",
                    "vercel.connectors.get_project",
                    "vercel.connectors.list_for_project",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.connectors.get",
        "provider": "vercel",
        "description": "Get a Connect connector's service, triggers and app token settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                }
            },
            "required": ["connector"],
        },
        "required_scopes": ["connect:read"],
    },
    {
        "capability_id": "vercel.connectors.create",
        "provider": "vercel",
        "description": "Create a Connect connector to a service, optionally linked to a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "data": {
                    "type": "object",
                    "description": "Provider configuration for the connector type",
                },
                "type": {
                    "type": "string",
                    "description": "Connector type, such as slack, github or api-key",
                },
                "service": {
                    "type": "string",
                    "description": "Service slug or URL the connector is for",
                },
                "connection_method": {
                    "type": "string",
                    "description": "Connection method slug of the service",
                },
                "params": {
                    "type": "object",
                    "description": "Values for the connection method's template fields",
                },
                "uid": {
                    "type": "string",
                    "description": "Team-scoped unique ID; generated when omitted",
                },
                "name": {"type": "string", "description": "Connector name"},
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environments": {
                    "type": "array",
                    "description": "Environments for the project connection",
                    "items": {"type": "string"},
                },
                "triggers": {
                    "type": "boolean",
                    "description": "Enable triggers for this connector",
                },
                "events": {
                    "type": "array",
                    "description": "Default trigger events",
                    "items": {"type": "string"},
                },
            },
            "required": ["data"],
        },
        "required_scopes": ["connect:write"],
        "scope_options": [
            {
                "scope": "connect:write",
                "label": "Manage Connect connectors",
                "capabilities": [
                    "vercel.connectors.create",
                    "vercel.connectors.update",
                    "vercel.connectors.delete",
                    "vercel.connectors.set_trigger_destinations",
                    "vercel.connectors.eject",
                    "vercel.connectors.connect_project",
                    "vercel.connectors.disconnect_project",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.connectors.update",
        "provider": "vercel",
        "description": "Rename a Connect connector or change its triggers and events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "data": {
                    "type": "object",
                    "description": "Provider configuration fields to change",
                },
                "name": {"type": "string", "description": "New display name"},
                "uid": {"type": "string", "description": "New team-scoped UID"},
                "triggers": {
                    "type": "boolean",
                    "description": "Enable or disable triggers",
                },
                "events": {
                    "type": "array",
                    "description": "Default trigger events",
                    "items": {"type": "string"},
                },
                "mcp_events_ui_visibility": {
                    "type": "string",
                    "description": "MCP Events dashboard visibility",
                    "enum": ["auto", "show", "hide"],
                },
            },
            "required": ["connector"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.delete",
        "provider": "vercel",
        "description": "Delete a Connect connector with its project links and installations",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                }
            },
            "required": ["connector"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.set_trigger_destinations",
        "provider": "vercel",
        "description": "Replace a connector's trigger destinations",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "destinations": {
                    "type": "array",
                    "description": "Complete set of destinations; empty removes all",
                    "items": {"type": "object"},
                },
            },
            "required": ["connector", "destinations"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.eject",
        "provider": "vercel",
        "description": "Eject a managed connector so the team owns its config",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                }
            },
            "required": ["connector"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.list_projects",
        "provider": "vercel",
        "description": "List projects a connector is connected to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
            "required": ["connector"],
        },
        "required_scopes": ["connect:read"],
    },
    {
        "capability_id": "vercel.connectors.get_project",
        "provider": "vercel",
        "description": "Get a connector's connection to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["connector", "project_id"],
        },
        "required_scopes": ["connect:read"],
    },
    {
        "capability_id": "vercel.connectors.connect_project",
        "provider": "vercel",
        "description": "Connect a connector to a project or change its environments",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environments": {
                    "type": "array",
                    "description": "Environment names or custom environment IDs",
                    "items": {"type": "string"},
                },
            },
            "required": ["connector", "project_id", "environments"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.disconnect_project",
        "provider": "vercel",
        "description": "Disconnect a connector from a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "connector": {
                    "type": "string",
                    "description": "Connector ID or UID, such as slack/my-bot, from vercel.connectors.list",
                    "x-enum-from": "vercel.connectors.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["connector", "project_id"],
        },
        "required_scopes": ["connect:write"],
    },
    {
        "capability_id": "vercel.connectors.list_for_project",
        "provider": "vercel",
        "description": "List connectors connected to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["connect:read"],
    },
    # --- Daemons ---
    {
        "capability_id": "vercel.daemons.list",
        "provider": "vercel",
        "description": "List a project's daemons",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "string",
                    "description": "Maximum daemons to return, up to 100",
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "scope_type": {
                    "type": "string",
                    "description": "Filter by scope type",
                    "enum": ["target", "branch", "customEnvironment"],
                },
                "scope_value": {
                    "type": "string",
                    "description": "Scope value to match; needs scope_type",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["daemons:read"],
        "scope_options": [
            {
                "scope": "daemons:read",
                "label": "Read project daemons",
                "capabilities": ["vercel.daemons.list"],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.daemons.set_instances",
        "provider": "vercel",
        "description": "Override a daemon's instance count per region",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "daemon_name": {
                    "type": "string",
                    "description": "Daemon name from vercel.daemons.list",
                },
                "target": {
                    "type": "string",
                    "description": "Deployment target",
                    "enum": ["production", "preview"],
                },
                "instances": {
                    "type": "object",
                    "description": 'Region to instance count map, such as {"iad1": 2}; null clears a region',
                },
            },
            "required": ["project_id", "daemon_name", "instances"],
        },
        "required_scopes": ["daemons:write"],
        "scope_options": [
            {
                "scope": "daemons:write",
                "label": "Scale and restart project daemons",
                "capabilities": [
                    "vercel.daemons.set_instances",
                    "vercel.daemons.restart_instance",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.daemons.restart_instance",
        "provider": "vercel",
        "description": "Force restart a daemon instance",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "daemon_name": {
                    "type": "string",
                    "description": "Daemon name from vercel.daemons.list",
                },
                "instance_id": {
                    "type": "string",
                    "description": "Instance ID from vercel.daemons.list",
                },
            },
            "required": ["project_id", "daemon_name", "instance_id"],
        },
        "required_scopes": ["daemons:write"],
    },
    # --- DNS records extras ---
    {
        "capability_id": "vercel.dns_records.get",
        "provider": "vercel",
        "description": "Get a DNS record by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_id": {
                    "type": "string",
                    "description": "Record ID from vercel.dns_records.list",
                }
            },
            "required": ["record_id"],
        },
        "required_scopes": ["dns:read"],
    },
    {
        "capability_id": "vercel.dns_records.replace",
        "provider": "vercel",
        "description": "Replace all DNS records on a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name from vercel.apex_domains.list",
                },
                "records": {
                    "type": "array",
                    "description": "Full record set, each with name, type, value and optional ttl",
                    "items": {"type": "object"},
                },
            },
            "required": ["domain", "records"],
        },
        "required_scopes": ["dns:write"],
    },
    # --- Apex domains extras ---
    {
        "capability_id": "vercel.apex_domains.claim",
        "provider": "vercel",
        "description": "Claim ownership of a domain already verified by DNS",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name to claim, verified with a TXT record",
                }
            },
            "required": ["domain"],
        },
        "required_scopes": ["domains:write"],
    },
    # --- Domain registrar ---
    {
        "capability_id": "vercel.registrar.search",
        "provider": "vercel",
        "description": "Check availability and price for up to 200 domains",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domains": {
                    "type": "array",
                    "description": "Domain names to look up",
                    "items": {"type": "string"},
                }
            },
            "required": ["domains"],
        },
        "required_scopes": ["registrar:read"],
        "scope_options": [
            {
                "scope": "registrar:read",
                "label": "Read domain registrar prices, availability and orders",
                "capabilities": [
                    "vercel.registrar.search",
                    "vercel.registrar.list_supported_tlds",
                    "vercel.registrar.get_tld",
                    "vercel.registrar.get_tld_price",
                    "vercel.registrar.get_availability",
                    "vercel.registrar.get_price",
                    "vercel.registrar.get_bulk_price",
                    "vercel.registrar.get_bulk_availability",
                    "vercel.registrar.get_contact_info_schema",
                    "vercel.registrar.get_transfer",
                    "vercel.registrar.get_contact_verification",
                    "vercel.registrar.get_order",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.registrar.list_supported_tlds",
        "provider": "vercel",
        "description": "List TLDs Vercel can register",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_tld",
        "provider": "vercel",
        "description": "Get details for a TLD",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tld": {
                    "type": "string",
                    "description": "TLD without the dot, such as com",
                }
            },
            "required": ["tld"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_tld_price",
        "provider": "vercel",
        "description": "Get purchase, renewal and transfer prices for a TLD",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tld": {
                    "type": "string",
                    "description": "TLD without the dot, such as com",
                },
                "years": {"type": "string", "description": "Number of years to price"},
            },
            "required": ["tld"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_availability",
        "provider": "vercel",
        "description": "Check whether a domain can be registered",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                }
            },
            "required": ["domain"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_price",
        "provider": "vercel",
        "description": "Get prices for a domain",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "years": {"type": "string", "description": "Number of years to price"},
            },
            "required": ["domain"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_bulk_price",
        "provider": "vercel",
        "description": "Get prices for up to 50 domains",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domains": {
                    "type": "array",
                    "description": "Domain names to price",
                    "items": {"type": "string"},
                },
                "years": {"type": "number", "description": "Number of years to price"},
            },
            "required": ["domains"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_bulk_availability",
        "provider": "vercel",
        "description": "Check availability for up to 50 domains",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domains": {
                    "type": "array",
                    "description": "Domain names to check",
                    "items": {"type": "string"},
                }
            },
            "required": ["domains"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_contact_info_schema",
        "provider": "vercel",
        "description": "Get the contact fields a domain's TLD requires",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                }
            },
            "required": ["domain"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.buy",
        "provider": "vercel",
        "description": "Buy a domain; charges the team at expected_price",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "years": {
                    "type": "number",
                    "description": "Registration length in years",
                },
                "expected_price": {
                    "type": "number",
                    "description": "Price from vercel.registrar.get_price; the order fails if it differs",
                },
                "auto_renew": {
                    "type": "boolean",
                    "description": "Renew automatically before expiry",
                },
                "contact_information": {
                    "type": "object",
                    "description": "Registrant contact; see vercel.registrar.get_contact_info_schema",
                },
                "language_code": {
                    "type": "string",
                    "description": "Language code, required for punycode domains",
                },
            },
            "required": [
                "domain",
                "years",
                "expected_price",
                "auto_renew",
                "contact_information",
            ],
        },
        "required_scopes": ["registrar:write"],
        "scope_options": [
            {
                "scope": "registrar:write",
                "label": "Buy, renew and transfer domains",
                "capabilities": [
                    "vercel.registrar.buy",
                    "vercel.registrar.buy_many",
                    "vercel.registrar.transfer_in",
                    "vercel.registrar.renew",
                    "vercel.registrar.update_auto_renew",
                    "vercel.registrar.update_nameservers",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.registrar.buy_many",
        "provider": "vercel",
        "description": "Buy several domains in one order; charges the team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domains": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Domains to buy, each priced with vercel.registrar.get_price",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "domain_name": {
                                "type": "string",
                                "description": "Domain name, such as example.com",
                            },
                            "years": {
                                "type": "number",
                                "description": "Registration length in years",
                            },
                            "expected_price": {
                                "type": "number",
                                "minimum": 0.01,
                                "description": "Price from vercel.registrar.get_price; the order fails if it differs",
                            },
                            "auto_renew": {
                                "type": "boolean",
                                "description": "Renew automatically before expiry",
                            },
                            "language_code": {
                                "type": "string",
                                "description": "Language code, required for punycode domains",
                            },
                        },
                        "required": [
                            "domain_name",
                            "years",
                            "expected_price",
                            "auto_renew",
                        ],
                    },
                },
                "contact_information": {
                    "type": "object",
                    "description": "Registrant contact; see vercel.registrar.get_contact_info_schema",
                },
            },
            "required": ["domains", "contact_information"],
        },
        "required_scopes": ["registrar:write"],
    },
    {
        "capability_id": "vercel.registrar.transfer_in",
        "provider": "vercel",
        "description": "Transfer a domain in from another registrar; charges the team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "auth_code": {
                    "type": "string",
                    "description": "Transfer auth code from the current registrar",
                },
                "years": {
                    "type": "number",
                    "description": "Years to renew once transferred",
                },
                "expected_price": {
                    "type": "number",
                    "description": "Transfer price from vercel.registrar.get_price",
                },
                "auto_renew": {
                    "type": "boolean",
                    "description": "Renew automatically before expiry",
                },
                "contact_information": {
                    "type": "object",
                    "description": "Registrant contact; see vercel.registrar.get_contact_info_schema",
                },
            },
            "required": [
                "domain",
                "auth_code",
                "years",
                "expected_price",
                "auto_renew",
                "contact_information",
            ],
        },
        "required_scopes": ["registrar:write"],
    },
    {
        "capability_id": "vercel.registrar.get_transfer",
        "provider": "vercel",
        "description": "Get a domain's transfer-in status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                }
            },
            "required": ["domain"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.renew",
        "provider": "vercel",
        "description": "Renew a domain; charges the team at expected_price",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "years": {"type": "number", "description": "Years to renew for"},
                "expected_price": {
                    "type": "number",
                    "description": "Renewal price from vercel.registrar.get_price",
                },
                "contact_information": {
                    "type": "object",
                    "description": "Registrant contact; see vercel.registrar.get_contact_info_schema",
                },
            },
            "required": ["domain", "years", "expected_price"],
        },
        "required_scopes": ["registrar:write"],
    },
    {
        "capability_id": "vercel.registrar.update_auto_renew",
        "provider": "vercel",
        "description": "Turn auto-renew on or off for a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "auto_renew": {
                    "type": "boolean",
                    "description": "Whether to renew automatically",
                },
            },
            "required": ["domain", "auto_renew"],
        },
        "required_scopes": ["registrar:write"],
    },
    {
        "capability_id": "vercel.registrar.update_nameservers",
        "provider": "vercel",
        "description": "Set the nameservers of a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                },
                "nameservers": {
                    "type": "array",
                    "description": "Nameserver hostnames; empty resets to Vercel's",
                    "items": {"type": "string"},
                },
            },
            "required": ["domain", "nameservers"],
        },
        "required_scopes": ["registrar:write"],
    },
    {
        "capability_id": "vercel.registrar.get_contact_verification",
        "provider": "vercel",
        "description": "Get registrant email verification status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain name, such as example.com",
                }
            },
            "required": ["domain"],
        },
        "required_scopes": ["registrar:read"],
    },
    {
        "capability_id": "vercel.registrar.get_order",
        "provider": "vercel",
        "description": "Get a domain order",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Order ID returned by vercel.registrar.buy, renew or transfer_in",
                }
            },
            "required": ["order_id"],
        },
        "required_scopes": ["registrar:read"],
    },
    # --- Feature flags ---
    {
        "capability_id": "vercel.feature_flags.list",
        "provider": "vercel",
        "description": "List a project's feature flags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "state": {
                    "type": "string",
                    "description": "Flag state to list; defaults to active",
                    "enum": ["active", "archived"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by slug or description",
                },
                "tags": {
                    "type": "array",
                    "description": "Only flags with all of these tags",
                    "items": {"type": "string"},
                },
                "created_by": {
                    "type": "string",
                    "description": "Only flags created by this user or team ID",
                },
                "maintainer_ids": {
                    "type": "array",
                    "description": "Only flags maintained by any of these user IDs",
                    "items": {"type": "string"},
                },
                "include_marketplace_flags": {
                    "type": "boolean",
                    "description": "Include Marketplace experimentation items",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:read"],
        "scope_options": [
            {
                "scope": "feature_flags:read",
                "label": "Read feature flags, segments and settings",
                "capabilities": [
                    "vercel.feature_flags.list",
                    "vercel.feature_flags.list_team",
                    "vercel.feature_flags.get",
                    "vercel.feature_flags.list_versions",
                    "vercel.feature_flags.get_settings",
                    "vercel.feature_flags.list_team_settings",
                    "vercel.feature_flags.list_labels",
                    "vercel.feature_flags.list_label_counts",
                    "vercel.feature_flags.lookup_labels",
                    "vercel.feature_flags.list_segments",
                    "vercel.feature_flags.get_segment",
                    "vercel.feature_flags.get_deployment_flags",
                    "vercel.feature_flags.list_sdk_keys",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.feature_flags.list_team",
        "provider": "vercel",
        "description": "List feature flags across a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "state": {
                    "type": "string",
                    "description": "Flag state to list; defaults to active",
                    "enum": ["active", "archived"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by slug or description",
                },
                "kind": {
                    "type": "string",
                    "description": "Only flags of this kind",
                    "enum": ["boolean", "string", "number", "json"],
                },
                "tags": {
                    "type": "array",
                    "description": "Only flags with all of these tags",
                    "items": {"type": "string"},
                },
                "created_by": {
                    "type": "string",
                    "description": "Only flags created by this user or team ID",
                },
                "maintainer_ids": {
                    "type": "array",
                    "description": "Only flags maintained by any of these user IDs",
                    "items": {"type": "string"},
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.get",
        "provider": "vercel",
        "description": "Get a flag's kind, variants, rules and per-environment state by ID or slug",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "flag": {
                    "type": "string",
                    "description": "Flag ID or slug from vercel.feature_flags.list",
                },
                "with_metadata": {
                    "type": "boolean",
                    "description": "Include creator metadata",
                },
            },
            "required": ["project_id", "flag"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.create",
        "provider": "vercel",
        "description": "Add a boolean, string, number or JSON flag with a unique slug to a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "slug": {
                    "type": "string",
                    "description": "Unique key of letters, numbers, dashes and underscores",
                },
                "kind": {
                    "type": "string",
                    "description": "Value type of the flag",
                    "enum": ["boolean", "string", "number", "json"],
                },
                "environments": {
                    "type": "object",
                    "description": "Per-environment config keyed by environment name",
                },
                "variants": {
                    "type": "array",
                    "description": "Variants with id and value",
                    "items": {"type": "object"},
                },
                "description": {
                    "type": "string",
                    "description": "What the flag controls",
                },
                "seed": {
                    "type": "number",
                    "description": "Random seed for split assignment",
                },
                "maintainer_ids": {
                    "type": "array",
                    "description": "User IDs of the flag maintainers",
                    "items": {"type": "string"},
                },
                "permanent": {
                    "type": "boolean",
                    "description": "Mark the flag as permanent",
                },
                "tags": {
                    "type": "array",
                    "description": "Tags for grouping flags",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id", "slug", "kind", "environments"],
        },
        "required_scopes": ["feature_flags:write"],
        "scope_options": [
            {
                "scope": "feature_flags:write",
                "label": "Manage feature flags, segments and SDK keys",
                "capabilities": [
                    "vercel.feature_flags.create",
                    "vercel.feature_flags.update",
                    "vercel.feature_flags.delete",
                    "vercel.feature_flags.update_settings",
                    "vercel.feature_flags.create_segment",
                    "vercel.feature_flags.update_segment",
                    "vercel.feature_flags.delete_segment",
                    "vercel.feature_flags.delete_sdk_key",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.feature_flags.update",
        "provider": "vercel",
        "description": "Change a flag's variants, environments or state without resending all of it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "flag": {
                    "type": "string",
                    "description": "Flag ID or slug from vercel.feature_flags.list",
                },
                "if_match": {
                    "type": "string",
                    "description": "Revision etag from vercel.feature_flags.get to guard against races",
                },
                "environments": {
                    "type": "object",
                    "description": "Per-environment config keyed by environment name",
                },
                "variants": {
                    "type": "array",
                    "description": "Variants with id and value",
                    "items": {"type": "object"},
                },
                "description": {
                    "type": "string",
                    "description": "What the flag controls",
                },
                "state": {
                    "type": "string",
                    "description": "Archive or reactivate the flag",
                    "enum": ["active", "archived"],
                },
                "message": {
                    "type": "string",
                    "description": "Note stored with this version",
                },
                "seed": {
                    "type": "number",
                    "description": "Random seed for split assignment",
                },
                "maintainer_ids": {
                    "type": "array",
                    "description": "User IDs of the flag maintainers",
                    "items": {"type": "string"},
                },
                "permanent": {
                    "type": "boolean",
                    "description": "Mark the flag as permanent",
                },
                "tags": {
                    "type": "array",
                    "description": "Tags for grouping flags",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id", "flag"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.delete",
        "provider": "vercel",
        "description": "Permanently delete a flag from a project; consider archiving instead",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "flag": {
                    "type": "string",
                    "description": "Flag ID or slug from vercel.feature_flags.list",
                },
            },
            "required": ["project_id", "flag"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.list_versions",
        "provider": "vercel",
        "description": "List a flag's version history",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "flag": {
                    "type": "string",
                    "description": "Flag ID or slug from vercel.feature_flags.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "environment": {
                    "type": "string",
                    "description": "Only versions touching this environment",
                },
                "with_metadata": {
                    "type": "boolean",
                    "description": "Include creator metadata",
                },
            },
            "required": ["project_id", "flag"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.get_settings",
        "provider": "vercel",
        "description": "Get a project's feature flag settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.update_settings",
        "provider": "vercel",
        "description": "Update a project's feature flag settings",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Enable Vercel Flags for the project",
                },
                "entities": {
                    "type": "array",
                    "description": "Entity definitions used for targeting",
                    "items": {"type": "object"},
                },
                "environments": {
                    "type": "array",
                    "description": "Environments to sync",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.list_team_settings",
        "provider": "vercel",
        "description": "List feature flag settings for every project in a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.list_labels",
        "provider": "vercel",
        "description": "List labels recorded for an entity attribute",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "entity_kind": {
                    "type": "string",
                    "description": "Entity kind from vercel.feature_flags.get_settings",
                },
                "attribute_key": {
                    "type": "string",
                    "description": "Attribute key of the entity",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by value or label",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
            },
            "required": ["project_id", "entity_kind", "attribute_key"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.list_label_counts",
        "provider": "vercel",
        "description": "Count labels per entity attribute",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "entity_kind": {
                    "type": "string",
                    "description": "Entity kind from vercel.feature_flags.get_settings",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.lookup_labels",
        "provider": "vercel",
        "description": "Look up labels for specific attribute values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "items": {
                    "type": "array",
                    "description": "Items with entityKind, attributeKey and value",
                    "items": {"type": "object"},
                },
            },
            "required": ["project_id", "items"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.list_segments",
        "provider": "vercel",
        "description": "List a project's flag segments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "with_metadata": {
                    "type": "boolean",
                    "description": "Include creator metadata",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.get_segment",
        "provider": "vercel",
        "description": "Get a flag segment's label and targeting data by ID or slug",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "segment": {
                    "type": "string",
                    "description": "Segment ID or slug from vercel.feature_flags.list_segments",
                },
                "with_metadata": {
                    "type": "boolean",
                    "description": "Include creator metadata",
                },
            },
            "required": ["project_id", "segment"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.create_segment",
        "provider": "vercel",
        "description": "Define a reusable audience segment for flag targeting rules",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "slug": {"type": "string", "description": "Unique segment key"},
                "label": {"type": "string", "description": "Display name"},
                "data": {
                    "type": "object",
                    "description": "Segment rules, include and exclude lists",
                },
                "hint": {
                    "type": "string",
                    "description": "Short hint shown in the dashboard",
                },
                "description": {
                    "type": "string",
                    "description": "What the segment represents",
                },
            },
            "required": ["project_id", "slug", "label", "data", "hint"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.update_segment",
        "provider": "vercel",
        "description": "Change a flag segment's label, description or targeting data",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "segment": {
                    "type": "string",
                    "description": "Segment ID or slug from vercel.feature_flags.list_segments",
                },
                "label": {"type": "string", "description": "Display name"},
                "data": {
                    "type": "object",
                    "description": "Segment rules, include and exclude lists",
                },
                "operations": {
                    "type": "array",
                    "description": "Incremental include or exclude operations",
                    "items": {"type": "object"},
                },
                "hint": {
                    "type": "string",
                    "description": "Short hint shown in the dashboard",
                },
                "description": {
                    "type": "string",
                    "description": "What the segment represents",
                },
            },
            "required": ["project_id", "segment"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.delete_segment",
        "provider": "vercel",
        "description": "Delete a flag segment; flags that target it stop matching it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "segment": {
                    "type": "string",
                    "description": "Segment ID or slug from vercel.feature_flags.list_segments",
                },
            },
            "required": ["project_id", "segment"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    {
        "capability_id": "vercel.feature_flags.get_deployment_flags",
        "provider": "vercel",
        "description": "Get the feature flags a deployment exposes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                }
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.list_sdk_keys",
        "provider": "vercel",
        "description": "List a project's flag SDK keys (key values hidden)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["feature_flags:read"],
    },
    {
        "capability_id": "vercel.feature_flags.delete_sdk_key",
        "provider": "vercel",
        "description": "Revoke a flag SDK key; clients using it can no longer read flags",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "hash_key": {
                    "type": "string",
                    "description": "SDK key hashKey from vercel.feature_flags.list_sdk_keys",
                },
            },
            "required": ["project_id", "hash_key"],
        },
        "required_scopes": ["feature_flags:write"],
    },
    # --- Edge Config ---
    {
        "capability_id": "vercel.edge_configs.list",
        "provider": "vercel",
        "description": "List Edge Configs (Global Configs)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["edge_config:read"],
        "scope_options": [
            {
                "scope": "edge_config:read",
                "label": "Read Edge Configs, items and backups",
                "capabilities": [
                    "vercel.edge_configs.list",
                    "vercel.edge_configs.get",
                    "vercel.edge_configs.list_items",
                    "vercel.edge_configs.get_item",
                    "vercel.edge_configs.get_schema",
                    "vercel.edge_configs.list_tokens",
                    "vercel.edge_configs.get_token",
                    "vercel.edge_configs.list_backups",
                    "vercel.edge_configs.get_backup",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.edge_configs.get",
        "provider": "vercel",
        "description": "Get an Edge Config's slug, size, item count and digest",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.create",
        "provider": "vercel",
        "description": "Create an Edge Config store, optionally seeded with items",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "Edge Config name of letters, numbers, dashes and underscores",
                },
                "items": {"type": "object", "description": "Initial key to value map"},
            },
            "required": ["slug"],
        },
        "required_scopes": ["edge_config:write"],
        "scope_options": [
            {
                "scope": "edge_config:write",
                "label": "Manage Edge Configs, items and tokens",
                "capabilities": [
                    "vercel.edge_configs.create",
                    "vercel.edge_configs.update",
                    "vercel.edge_configs.delete",
                    "vercel.edge_configs.update_items",
                    "vercel.edge_configs.update_schema",
                    "vercel.edge_configs.delete_schema",
                    "vercel.edge_configs.delete_tokens",
                    "vercel.edge_configs.restore_backup",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.edge_configs.update",
        "provider": "vercel",
        "description": "Rename an Edge Config",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "slug": {"type": "string", "description": "New Edge Config name"},
            },
            "required": ["edge_config_id", "slug"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.delete",
        "provider": "vercel",
        "description": "Delete an Edge Config and all of its items",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.list_items",
        "provider": "vercel",
        "description": "List all items in an Edge Config",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.get_item",
        "provider": "vercel",
        "description": "Get one Edge Config item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "key": {
                    "type": "string",
                    "description": "Item key from vercel.edge_configs.list_items",
                },
            },
            "required": ["edge_config_id", "key"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.update_items",
        "provider": "vercel",
        "description": "Create, update, upsert or delete Edge Config items in batch",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "items": {
                    "type": "array",
                    "description": "Operations with operation (create, update, upsert, delete), key and value",
                    "items": {
                        "type": "object",
                        "properties": {
                            "operation": {
                                "type": "string",
                                "enum": ["create", "update", "upsert", "delete"],
                            },
                            "key": {"type": "string"},
                            "value": {},
                            "description": {"type": "string"},
                        },
                        "required": ["operation", "key"],
                    },
                },
            },
            "required": ["edge_config_id", "items"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.get_schema",
        "provider": "vercel",
        "description": "Get an Edge Config's JSON schema",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.update_schema",
        "provider": "vercel",
        "description": "Set an Edge Config's JSON schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "definition": {
                    "type": "object",
                    "description": "JSON Schema the items must match",
                },
                "dry_run": {
                    "type": "string",
                    "description": "Set to 1 to validate without saving",
                },
            },
            "required": ["edge_config_id", "definition"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.delete_schema",
        "provider": "vercel",
        "description": "Remove an Edge Config's JSON schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.list_tokens",
        "provider": "vercel",
        "description": "List an Edge Config's read tokens (values hidden)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                }
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.get_token",
        "provider": "vercel",
        "description": "Get metadata for an Edge Config read token",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "token": {
                    "type": "string",
                    "description": "Token value whose metadata to read",
                },
            },
            "required": ["edge_config_id", "token"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.delete_tokens",
        "provider": "vercel",
        "description": "Revoke Edge Config read tokens",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "ids": {
                    "type": "array",
                    "description": "Token IDs from vercel.edge_configs.list_tokens",
                    "items": {"type": "string"},
                },
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:write"],
    },
    {
        "capability_id": "vercel.edge_configs.list_backups",
        "provider": "vercel",
        "description": "List an Edge Config's backups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "next": {
                    "type": "string",
                    "description": "Continuation cursor from pagination.next of the previous response",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "metadata": {
                    "type": "string",
                    "description": "Set to 1 to include backup metadata",
                },
            },
            "required": ["edge_config_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.get_backup",
        "provider": "vercel",
        "description": "Get one backup version of an Edge Config with its items and metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "backup_id": {
                    "type": "string",
                    "description": "Backup version ID from vercel.edge_configs.list_backups",
                },
            },
            "required": ["edge_config_id", "backup_id"],
        },
        "required_scopes": ["edge_config:read"],
    },
    {
        "capability_id": "vercel.edge_configs.restore_backup",
        "provider": "vercel",
        "description": "Restore an Edge Config from a backup",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "edge_config_id": {
                    "type": "string",
                    "description": "Edge Config ID from vercel.edge_configs.list",
                    "x-enum-from": "vercel.edge_configs.list",
                },
                "backup_id": {
                    "type": "string",
                    "description": "Backup version ID from vercel.edge_configs.list_backups",
                },
            },
            "required": ["edge_config_id", "backup_id"],
        },
        "required_scopes": ["edge_config:write"],
    },
    # --- Integrations ---
    {
        "capability_id": "vercel.integrations.list_configurations",
        "provider": "vercel",
        "description": "List installed integration configurations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view": {
                    "type": "string",
                    "description": "account lists all installs; project lists project-level ones",
                    "enum": ["account", "project"],
                },
                "installation_type": {
                    "type": "string",
                    "description": "Only this installation type",
                    "enum": ["marketplace", "external", "provisioning"],
                },
                "integration": {
                    "type": "string",
                    "description": "Only configurations of this integration ID or slug",
                },
            },
            "required": ["view"],
        },
        "required_scopes": ["integrations:read"],
        "scope_options": [
            {
                "scope": "integrations:read",
                "label": "Read integration configurations and git namespaces",
                "capabilities": [
                    "vercel.integrations.list_configurations",
                    "vercel.integrations.get_configuration",
                    "vercel.integrations.list_configuration_products",
                    "vercel.integrations.list_billing_plans",
                    "vercel.integrations.list_git_namespaces",
                    "vercel.integrations.search_repos",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.integrations.get_configuration",
        "provider": "vercel",
        "description": "Get an installed integration's scopes, projects and status by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "configuration_id": {
                    "type": "string",
                    "description": "Integration configuration ID from vercel.integrations.list_configurations",
                    "x-enum-from": "vercel.integrations.list_configurations",
                }
            },
            "required": ["configuration_id"],
        },
        "required_scopes": ["integrations:read"],
    },
    {
        "capability_id": "vercel.integrations.delete_configuration",
        "provider": "vercel",
        "description": "Uninstall an integration configuration",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "configuration_id": {
                    "type": "string",
                    "description": "Integration configuration ID from vercel.integrations.list_configurations",
                    "x-enum-from": "vercel.integrations.list_configurations",
                }
            },
            "required": ["configuration_id"],
        },
        "required_scopes": ["integrations:write"],
        "scope_options": [
            {
                "scope": "integrations:write",
                "label": "Manage integration configurations and stores",
                "capabilities": [
                    "vercel.integrations.delete_configuration",
                    "vercel.integrations.connect_resource",
                    "vercel.integrations.create_store",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.integrations.list_configuration_products",
        "provider": "vercel",
        "description": "List products available to an integration configuration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "configuration_id": {
                    "type": "string",
                    "description": "Integration configuration ID from vercel.integrations.list_configurations",
                    "x-enum-from": "vercel.integrations.list_configurations",
                }
            },
            "required": ["configuration_id"],
        },
        "required_scopes": ["integrations:read"],
    },
    {
        "capability_id": "vercel.integrations.list_billing_plans",
        "provider": "vercel",
        "description": "List billing plans for an integration product",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "integration": {
                    "type": "string",
                    "description": "Integration ID or slug from vercel.integrations.get_configuration",
                },
                "product": {
                    "type": "string",
                    "description": "Product ID or slug from vercel.integrations.list_configuration_products",
                },
                "configuration_id": {
                    "type": "string",
                    "description": "Configuration ID from vercel.integrations.list_configurations",
                },
                "metadata": {
                    "type": "string",
                    "description": "JSON-encoded product metadata to price against",
                },
            },
            "required": ["integration", "product"],
        },
        "required_scopes": ["integrations:read"],
    },
    {
        "capability_id": "vercel.integrations.list_git_namespaces",
        "provider": "vercel",
        "description": "List git namespaces the account can import from",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Git provider",
                    "enum": [
                        "github",
                        "github-limited",
                        "github-custom-host",
                        "gitlab",
                        "bitbucket",
                    ],
                },
                "host": {
                    "type": "string",
                    "description": "Custom git host, such as a GitHub Enterprise Server domain",
                },
                "viewer_metadata": {
                    "type": "boolean",
                    "description": "Include the viewer object per namespace",
                },
            },
        },
        "required_scopes": ["integrations:read"],
    },
    {
        "capability_id": "vercel.integrations.search_repos",
        "provider": "vercel",
        "description": "Search git repositories in a namespace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Repository name search text",
                },
                "namespace_id": {
                    "type": "string",
                    "description": "Namespace ID from vercel.integrations.list_git_namespaces",
                },
                "provider": {
                    "type": "string",
                    "description": "Git provider",
                    "enum": [
                        "github",
                        "github-limited",
                        "github-custom-host",
                        "gitlab",
                        "bitbucket",
                    ],
                },
                "installation_id": {
                    "type": "string",
                    "description": "Git app installation ID",
                },
                "host": {
                    "type": "string",
                    "description": "Custom git host, such as a GitHub Enterprise Server domain",
                },
            },
        },
        "required_scopes": ["integrations:read"],
    },
    {
        "capability_id": "vercel.integrations.connect_resource",
        "provider": "vercel",
        "description": "Link a provisioned integration resource, such as a database, to a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "configuration_id": {
                    "type": "string",
                    "description": "Integration configuration ID from vercel.integrations.list_configurations",
                    "x-enum-from": "vercel.integrations.list_configurations",
                },
                "resource_id": {
                    "type": "string",
                    "description": "Resource ID from the integration's storage store",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "env_var_environments": {
                    "type": "array",
                    "description": "Environments that receive the resource env vars",
                    "items": {"type": "string"},
                },
                "make_env_vars_sensitive": {
                    "type": "boolean",
                    "description": "Store the env vars as sensitive",
                },
            },
            "required": ["configuration_id", "resource_id", "project_id"],
        },
        "required_scopes": ["integrations:write"],
    },
    {
        "capability_id": "vercel.integrations.create_store",
        "provider": "vercel",
        "description": "Provision an integration storage store; paid plans charge the team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name for the store"},
                "configuration_id": {
                    "type": "string",
                    "description": "Configuration ID from vercel.integrations.list_configurations",
                },
                "product": {
                    "type": "string",
                    "description": "Product ID or slug from vercel.integrations.list_configuration_products",
                },
                "billing_plan_id": {
                    "type": "string",
                    "description": "Plan ID from vercel.integrations.list_billing_plans for paid stores",
                },
                "payment_method_id": {
                    "type": "string",
                    "description": "Payment method ID; defaults to the team's",
                },
                "prepayment_amount_cents": {
                    "type": "number",
                    "description": "Prepayment in cents for variable prepaid plans",
                },
                "metadata": {
                    "type": "object",
                    "description": "Product metadata key to value map",
                },
                "external_id": {
                    "type": "string",
                    "description": "Your own tracking ID",
                },
                "protocol_settings": {
                    "type": "object",
                    "description": "Protocol-specific settings",
                },
            },
            "required": ["name", "configuration_id", "product"],
        },
        "required_scopes": ["integrations:write"],
    },
    # --- KMS ---
    {
        "capability_id": "vercel.kms.list_issuers",
        "provider": "vercel",
        "description": "List KMS token issuers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "next": {
                    "type": "string",
                    "description": "Continuation cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["kms:read"],
        "scope_options": [
            {
                "scope": "kms:read",
                "label": "Read KMS issuers",
                "capabilities": ["vercel.kms.list_issuers", "vercel.kms.get_issuer"],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.kms.get_issuer",
        "provider": "vercel",
        "description": "Get a KMS issuer with its signing keys and policies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                }
            },
            "required": ["issuer_id"],
        },
        "required_scopes": ["kms:read"],
    },
    {
        "capability_id": "vercel.kms.create_issuer",
        "provider": "vercel",
        "description": "Create a KMS token issuer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Issuer name"},
                "algorithm": {
                    "type": "string",
                    "description": "Signing algorithm",
                    "enum": [
                        "RS256",
                        "RS384",
                        "RS512",
                        "PS256",
                        "PS384",
                        "PS512",
                        "ES256",
                        "ES384",
                        "ES512",
                    ],
                },
                "claims_schema": {
                    "type": "object",
                    "description": "JSON Schema the token claims must match",
                },
                "policy": {"type": "object", "description": "Initial access policy"},
                "import_key": {
                    "type": "string",
                    "description": "PEM private key to import instead of generating one",
                },
                "import_key_id": {
                    "type": "string",
                    "description": "kid to use for the imported key",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["kms:write"],
        "scope_options": [
            {
                "scope": "kms:write",
                "label": "Manage KMS issuers, keys and policies, and sign messages",
                "capabilities": [
                    "vercel.kms.create_issuer",
                    "vercel.kms.update_issuer",
                    "vercel.kms.delete_issuer",
                    "vercel.kms.create_signing_key",
                    "vercel.kms.activate_signing_key",
                    "vercel.kms.revoke_signing_key",
                    "vercel.kms.create_policy",
                    "vercel.kms.update_policy",
                    "vercel.kms.delete_policy",
                    "vercel.kms.sign_message",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.kms.update_issuer",
        "provider": "vercel",
        "description": "Rename an issuer or change its claims schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "name": {"type": "string", "description": "New issuer name"},
                "claims_schema": {
                    "type": "object",
                    "description": "JSON Schema the token claims must match",
                },
            },
            "required": ["issuer_id"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.delete_issuer",
        "provider": "vercel",
        "description": "Delete a KMS token issuer together with its signing keys",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                }
            },
            "required": ["issuer_id"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.create_signing_key",
        "provider": "vercel",
        "description": "Rotate in a new signing key for an issuer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "activation": {
                    "type": "string",
                    "description": "Activate after propagation or wait for a manual call",
                    "enum": ["automatic", "manual"],
                },
                "revoke_previous_after_hours": {
                    "type": "number",
                    "description": "Hours after activation to revoke the old key",
                },
                "import_key": {
                    "type": "string",
                    "description": "PEM private key to import instead of generating one",
                },
                "import_key_id": {
                    "type": "string",
                    "description": "kid to use for the imported key",
                },
            },
            "required": ["issuer_id"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.activate_signing_key",
        "provider": "vercel",
        "description": "Activate a pending signing key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "key_id": {
                    "type": "string",
                    "description": "Signing key ID from vercel.kms.get_issuer",
                },
                "revoke_previous_after_hours": {
                    "type": "number",
                    "description": "Hours after activation to revoke the old key",
                },
            },
            "required": ["issuer_id", "key_id"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.revoke_signing_key",
        "provider": "vercel",
        "description": "Revoke a signing key immediately",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "key_id": {
                    "type": "string",
                    "description": "Signing key ID from vercel.kms.get_issuer",
                },
            },
            "required": ["issuer_id", "key_id"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.create_policy",
        "provider": "vercel",
        "description": "Grant a project permission to sign with an issuer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "kind": {
                    "type": "string",
                    "description": "Policy kind",
                    "enum": ["project-grant"],
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "environments": {
                    "type": "array",
                    "description": "Environments allowed to sign, such as production",
                    "items": {"type": "string"},
                },
                "token_claims": {
                    "type": "object",
                    "description": "Claims added to tokens signed under this policy",
                },
            },
            "required": ["issuer_id", "kind", "project_id", "environments"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.update_policy",
        "provider": "vercel",
        "description": "Update an issuer policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "kind": {
                    "type": "string",
                    "description": "Policy kind",
                    "enum": ["project-grant"],
                },
                "policy_key": {
                    "type": "string",
                    "description": "Policy key from the issuer's policies in vercel.kms.get_issuer",
                },
                "environments": {
                    "type": "array",
                    "description": "Environments allowed to sign",
                    "items": {"type": "string"},
                },
                "token_claims": {
                    "type": "object",
                    "description": "Claims added to tokens signed under this policy",
                },
            },
            "required": ["issuer_id", "kind", "policy_key"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.delete_policy",
        "provider": "vercel",
        "description": "Delete an issuer policy",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "kind": {
                    "type": "string",
                    "description": "Policy kind",
                    "enum": ["project-grant", "connex-grant"],
                },
                "policy_key": {
                    "type": "string",
                    "description": "Policy key from the issuer's policies in vercel.kms.get_issuer",
                },
            },
            "required": ["issuer_id", "kind", "policy_key"],
        },
        "required_scopes": ["kms:write"],
    },
    {
        "capability_id": "vercel.kms.sign_message",
        "provider": "vercel",
        "description": "Sign a base64 message with an issuer's active key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issuer_id": {
                    "type": "string",
                    "description": "Issuer ID from vercel.kms.list_issuers",
                    "x-enum-from": "vercel.kms.list_issuers",
                },
                "message": {
                    "type": "string",
                    "description": "Base64-encoded message to sign",
                },
            },
            "required": ["issuer_id", "message"],
        },
        "required_scopes": ["kms:write"],
    },
    # --- Microfrontends ---
    {
        "capability_id": "vercel.microfrontends.list_groups",
        "provider": "vercel",
        "description": "List the team's microfrontends groups and their IDs",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["microfrontends:read"],
        "scope_options": [
            {
                "scope": "microfrontends:read",
                "label": "Read microfrontends groups and config",
                "capabilities": [
                    "vercel.microfrontends.list_groups",
                    "vercel.microfrontends.list_group_projects",
                    "vercel.microfrontends.get_deployment_config",
                    "vercel.microfrontends.get_project_config",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.microfrontends.list_group_projects",
        "provider": "vercel",
        "description": "List the projects in a microfrontends group with their routing settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "string",
                    "description": "Microfrontends group ID from vercel.microfrontends.list_groups",
                    "x-enum-from": "vercel.microfrontends.list_groups",
                }
            },
            "required": ["group_id"],
        },
        "required_scopes": ["microfrontends:read"],
    },
    {
        "capability_id": "vercel.microfrontends.get_deployment_config",
        "provider": "vercel",
        "description": "Get the microfrontends routing config a deployment was built with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                }
            },
            "required": ["deployment_id"],
        },
        "required_scopes": ["microfrontends:read"],
    },
    {
        "capability_id": "vercel.microfrontends.get_project_config",
        "provider": "vercel",
        "description": "Get a project's production microfrontends config",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["microfrontends:read"],
    },
    {
        "capability_id": "vercel.microfrontends.create_group",
        "provider": "vercel",
        "description": "Create a microfrontends group from projects",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_name": {
                    "type": "string",
                    "description": "Name of the new group",
                },
                "default_app": {
                    "type": "object",
                    "description": "Default app with projectId and optional defaultRoute",
                },
                "other_applications": {
                    "type": "array",
                    "description": "Other apps, each with projectId",
                    "items": {"type": "object"},
                },
            },
            "required": ["group_name", "default_app", "other_applications"],
        },
        "required_scopes": ["microfrontends:write"],
        "scope_options": [
            {
                "scope": "microfrontends:write",
                "label": "Manage microfrontends groups and settings",
                "capabilities": [
                    "vercel.microfrontends.create_group",
                    "vercel.microfrontends.update_group",
                    "vercel.microfrontends.delete_group",
                    "vercel.microfrontends.update_project",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.microfrontends.update_group",
        "provider": "vercel",
        "description": "Rename a microfrontends group or set its fallback environment and branch routing",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "group_id": {
                    "type": "string",
                    "description": "Microfrontends group ID from vercel.microfrontends.list_groups",
                    "x-enum-from": "vercel.microfrontends.list_groups",
                },
                "name": {"type": "string", "description": "New group name"},
                "fallback_environment": {
                    "type": "string",
                    "description": "SAME_ENV, PRODUCTION or a custom environment ID",
                },
                "enable_polyrepo_branch_routing": {
                    "type": "boolean",
                    "description": "Link previews to same-named branches in other repos",
                },
            },
            "required": ["team_id", "group_id"],
        },
        "required_scopes": ["microfrontends:write"],
    },
    {
        "capability_id": "vercel.microfrontends.delete_group",
        "provider": "vercel",
        "description": "Delete a microfrontends group from the team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "group_id": {
                    "type": "string",
                    "description": "Microfrontends group ID from vercel.microfrontends.list_groups",
                    "x-enum-from": "vercel.microfrontends.list_groups",
                },
            },
            "required": ["team_id", "group_id"],
        },
        "required_scopes": ["microfrontends:write"],
    },
    {
        "capability_id": "vercel.microfrontends.update_project",
        "provider": "vercel",
        "description": "Change a project's microfrontends settings",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "group_id": {
                    "type": "string",
                    "description": "Group ID from vercel.microfrontends.list_groups to join",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "Enable or disable microfrontends",
                },
                "is_default_app": {
                    "type": "boolean",
                    "description": "Make this the group's default app",
                },
                "default_route": {
                    "type": "string",
                    "description": "Route used for screenshots and preview links",
                },
                "route_observability_to_this_project": {
                    "type": "boolean",
                    "description": "Keep observability data in this project",
                },
                "do_not_route_with_microfrontends_routing": {
                    "type": "boolean",
                    "description": "Skip microfrontends routing for this child",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["microfrontends:write"],
    },
    # --- Networking ---
    {
        "capability_id": "vercel.networking.list_networks",
        "provider": "vercel",
        "description": "List Secure Compute networks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_hosted_zones": {
                    "type": "boolean",
                    "description": "Include hosted zones",
                },
                "include_peering_connections": {
                    "type": "boolean",
                    "description": "Include VPC peering connections",
                },
                "include_projects": {
                    "type": "boolean",
                    "description": "Include connected projects",
                },
                "search": {
                    "type": "string",
                    "description": "Filter results by network name",
                },
            },
        },
        "required_scopes": ["networking:read"],
        "scope_options": [
            {
                "scope": "networking:read",
                "label": "Read Secure Compute networks and PrivateLink endpoints",
                "capabilities": [
                    "vercel.networking.list_networks",
                    "vercel.networking.get_network",
                    "vercel.networking.list_privatelink_endpoints",
                    "vercel.networking.get_privatelink_endpoint",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.networking.get_network",
        "provider": "vercel",
        "description": "Get a Secure Compute network",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_id": {
                    "type": "string",
                    "description": "Secure Compute network ID from vercel.networking.list_networks",
                    "x-enum-from": "vercel.networking.list_networks",
                }
            },
            "required": ["network_id"],
        },
        "required_scopes": ["networking:read"],
    },
    {
        "capability_id": "vercel.networking.create_network",
        "provider": "vercel",
        "description": "Create a Secure Compute network",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Network name"},
                "cidr": {
                    "type": "string",
                    "description": "CIDR block, such as 10.0.0.0/16",
                },
                "region": {
                    "type": "string",
                    "description": "Vercel region, such as iad1",
                },
                "aws_availability_zone_ids": {
                    "type": "array",
                    "description": "AWS availability zone IDs to use",
                    "items": {"type": "string"},
                },
            },
            "required": ["name", "cidr", "region"],
        },
        "required_scopes": ["networking:write"],
        "scope_options": [
            {
                "scope": "networking:write",
                "label": "Manage Secure Compute networks, PrivateLink and static IPs",
                "capabilities": [
                    "vercel.networking.create_network",
                    "vercel.networking.update_network",
                    "vercel.networking.delete_network",
                    "vercel.networking.create_privatelink_endpoint",
                    "vercel.networking.update_privatelink_endpoint",
                    "vercel.networking.delete_privatelink_endpoint",
                    "vercel.networking.update_static_ips",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.networking.update_network",
        "provider": "vercel",
        "description": "Rename a Secure Compute network",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_id": {
                    "type": "string",
                    "description": "Secure Compute network ID from vercel.networking.list_networks",
                    "x-enum-from": "vercel.networking.list_networks",
                },
                "name": {"type": "string", "description": "New network name"},
            },
            "required": ["network_id", "name"],
        },
        "required_scopes": ["networking:write"],
    },
    {
        "capability_id": "vercel.networking.delete_network",
        "provider": "vercel",
        "description": "Delete a Secure Compute network",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "network_id": {
                    "type": "string",
                    "description": "Secure Compute network ID from vercel.networking.list_networks",
                    "x-enum-from": "vercel.networking.list_networks",
                }
            },
            "required": ["network_id"],
        },
        "required_scopes": ["networking:write"],
    },
    {
        "capability_id": "vercel.networking.list_privatelink_endpoints",
        "provider": "vercel",
        "description": "List a project's PrivateLink endpoints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["networking:read"],
    },
    {
        "capability_id": "vercel.networking.get_privatelink_endpoint",
        "provider": "vercel",
        "description": "Get a PrivateLink endpoint's status, service name and private DNS setting",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpoint_id": {
                    "type": "string",
                    "description": "PrivateLink endpoint ID from vercel.networking.list_privatelink_endpoints",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["endpoint_id", "project_id"],
        },
        "required_scopes": ["networking:read"],
    },
    {
        "capability_id": "vercel.networking.create_privatelink_endpoint",
        "provider": "vercel",
        "description": "Create a PrivateLink endpoint to an AWS service",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {"type": "string", "description": "Endpoint label"},
                "vercel_region": {
                    "type": "string",
                    "description": "Vercel region to provision in, such as iad1",
                },
                "aws_service_name": {
                    "type": "string",
                    "description": "AWS VPC endpoint service name",
                },
                "enable_private_dns": {
                    "type": "boolean",
                    "description": "Resolve the service through its private DNS names",
                },
            },
            "required": ["project_id", "name", "vercel_region", "aws_service_name"],
        },
        "required_scopes": ["networking:write"],
    },
    {
        "capability_id": "vercel.networking.update_privatelink_endpoint",
        "provider": "vercel",
        "description": "Rename a PrivateLink endpoint or turn its private DNS on or off",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpoint_id": {
                    "type": "string",
                    "description": "PrivateLink endpoint ID from vercel.networking.list_privatelink_endpoints",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {"type": "string", "description": "New endpoint label"},
                "enable_private_dns": {
                    "type": "boolean",
                    "description": "Resolve the service through its private DNS names",
                },
            },
            "required": ["endpoint_id", "project_id"],
        },
        "required_scopes": ["networking:write"],
    },
    {
        "capability_id": "vercel.networking.delete_privatelink_endpoint",
        "provider": "vercel",
        "description": "Delete a PrivateLink endpoint; removal finishes asynchronously",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpoint_id": {
                    "type": "string",
                    "description": "PrivateLink endpoint ID from vercel.networking.list_privatelink_endpoints",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["endpoint_id", "project_id"],
        },
        "required_scopes": ["networking:write"],
    },
    {
        "capability_id": "vercel.networking.update_static_ips",
        "provider": "vercel",
        "description": "Configure static egress IPs for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "builds": {
                    "type": "boolean",
                    "description": "Use static IPs for builds too",
                },
                "regions": {
                    "type": "array",
                    "description": "Regions to enable static IPs in, such as iad1",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["networking:write"],
    },
    # --- Observability ---
    {
        "capability_id": "vercel.observability.get_schema",
        "provider": "vercel",
        "description": "List the metrics available to query",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["observability:read"],
        "scope_options": [
            {
                "scope": "observability:read",
                "label": "Query observability metrics",
                "capabilities": [
                    "vercel.observability.get_schema",
                    "vercel.observability.get_metric_schema",
                    "vercel.observability.query",
                    "vercel.observability.list_disabled_projects",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.observability.get_metric_schema",
        "provider": "vercel",
        "description": "Get dimensions and aggregations for a metric",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "metric_id": {
                    "type": "string",
                    "description": "Metric ID from vercel.observability.get_schema",
                }
            },
            "required": ["metric_id"],
        },
        "required_scopes": ["observability:read"],
    },
    {
        "capability_id": "vercel.observability.query",
        "provider": "vercel",
        "description": "Query an observability metric over time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "metric": {
                    "type": "string",
                    "description": "Metric ID from vercel.observability.get_schema",
                },
                "scope": {
                    "type": "object",
                    "description": 'Owner or project scope, such as {"projectIds": ["prj_1"]}',
                },
                "aggregation": {
                    "type": "string",
                    "description": "Aggregation such as sum, avg or p95/duration",
                },
                "group_by": {
                    "type": "array",
                    "description": "Dimensions to group by",
                    "items": {"type": "string"},
                },
                "filter": {
                    "type": "string",
                    "description": "Filter expression on dimensions",
                },
                "limit": {"type": "number", "description": "Maximum number of groups"},
                "order_by": {
                    "type": "string",
                    "description": "Rollup key to order groups by",
                },
                "order_direction": {
                    "type": "string",
                    "description": "Order direction",
                    "enum": ["asc", "desc"],
                },
                "granularity": {
                    "type": "object",
                    "description": 'Time bucket size, such as {"minutes": 5}',
                },
                "start_time": {
                    "type": "string",
                    "description": "Start as an ISO 8601 timestamp",
                },
                "end_time": {
                    "type": "string",
                    "description": "End as an ISO 8601 timestamp",
                },
                "bucket_timezone": {
                    "type": "string",
                    "description": "IANA timezone for daily and monthly buckets",
                },
            },
            "required": ["metric", "scope"],
        },
        "required_scopes": ["observability:read"],
    },
    {
        "capability_id": "vercel.observability.list_disabled_projects",
        "provider": "vercel",
        "description": "List projects with Observability Plus disabled",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["observability:read"],
    },
    {
        "capability_id": "vercel.observability.set_project_disabled",
        "provider": "vercel",
        "description": "Enable or disable Observability Plus for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "True to disable Observability Plus",
                },
            },
            "required": ["project_id", "disabled"],
        },
        "required_scopes": ["observability:write"],
        "scope_options": [
            {
                "scope": "observability:write",
                "label": "Manage Observability Plus project settings",
                "capabilities": ["vercel.observability.set_project_disabled"],
                "default": False,
            }
        ],
    },
    # --- Organizations ---
    {
        "capability_id": "vercel.organizations.list",
        "provider": "vercel",
        "description": "List organizations the user belongs to",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["organizations:read"],
        "scope_options": [
            {
                "scope": "organizations:read",
                "label": "Read organizations and their teams",
                "capabilities": [
                    "vercel.organizations.list",
                    "vercel.organizations.get",
                    "vercel.organizations.list_teams",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.organizations.get",
        "provider": "vercel",
        "description": "Get an organization's name, slug and avatar by ID or slug (private beta)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID or slug from vercel.organizations.list",
                    "x-enum-from": "vercel.organizations.list",
                }
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["organizations:read"],
    },
    {
        "capability_id": "vercel.organizations.create",
        "provider": "vercel",
        "description": "Create an organization that groups several teams (private beta)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "slug": {
                    "type": "string",
                    "description": "URL slug for the organization",
                },
                "name": {"type": "string", "description": "Display name"},
            },
            "required": ["slug"],
        },
        "required_scopes": ["organizations:write"],
        "scope_options": [
            {
                "scope": "organizations:write",
                "label": "Manage organizations and their teams",
                "capabilities": [
                    "vercel.organizations.create",
                    "vercel.organizations.update",
                    "vercel.organizations.add_team",
                    "vercel.organizations.remove_team",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.organizations.update",
        "provider": "vercel",
        "description": "Change an organization's slug, name or avatar (private beta)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID or slug from vercel.organizations.list",
                    "x-enum-from": "vercel.organizations.list",
                },
                "name": {"type": "string", "description": "New display name"},
                "slug": {"type": "string", "description": "New slug"},
                "avatar": {
                    "type": "string",
                    "description": "Hash of an uploaded avatar image",
                },
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["organizations:write"],
    },
    {
        "capability_id": "vercel.organizations.list_teams",
        "provider": "vercel",
        "description": "List up to 100 teams in an organization with slug, name and avatar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID or slug from vercel.organizations.list",
                    "x-enum-from": "vercel.organizations.list",
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from cursor of the previous response",
                },
                "include_member_count": {
                    "type": "boolean",
                    "description": "Include each team's member count",
                },
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["organizations:read"],
    },
    {
        "capability_id": "vercel.organizations.add_team",
        "provider": "vercel",
        "description": "Create a team in an organization or link an existing one",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID or slug from vercel.organizations.list",
                    "x-enum-from": "vercel.organizations.list",
                },
                "mode": {
                    "type": "string",
                    "description": "create makes a new team; link adds an existing one",
                    "enum": ["create", "link"],
                },
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list to link",
                    "x-enum-from": "vercel.teams.list",
                },
                "slug": {
                    "type": "string",
                    "description": "Slug of the team to link or create",
                },
                "name": {
                    "type": "string",
                    "description": "Name for a new team; create mode only",
                },
                "billing_plan": {
                    "type": "string",
                    "description": "Billing plan for the team",
                    "enum": ["enterprise", "platform"],
                },
            },
            "required": ["organization_id", "mode"],
        },
        "required_scopes": ["organizations:write"],
    },
    {
        "capability_id": "vercel.organizations.remove_team",
        "provider": "vercel",
        "description": "Remove a team from an organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Organization ID or slug from vercel.organizations.list",
                    "x-enum-from": "vercel.organizations.list",
                },
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.organizations.list_teams",
                },
            },
            "required": ["organization_id", "team_id"],
        },
        "required_scopes": ["organizations:write"],
    },
    # --- Project routes ---
    {
        "capability_id": "vercel.routes.list",
        "provider": "vercel",
        "description": "List a project's routing rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "version_id": {
                    "type": "string",
                    "description": "Version ID from vercel.routes.list_versions",
                },
                "q": {"type": "string", "description": "Search text"},
                "filter": {
                    "type": "string",
                    "description": "Only rules of this kind",
                    "enum": ["rewrite", "redirect", "set_status", "transform"],
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["routes:read"],
        "scope_options": [
            {
                "scope": "routes:read",
                "label": "Read project routing rules",
                "capabilities": [
                    "vercel.routes.list",
                    "vercel.routes.generate",
                    "vercel.routes.list_versions",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.routes.stage",
        "provider": "vercel",
        "description": "Stage a full set of routing rules",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "routes": {
                    "type": "array",
                    "description": "Route objects with src, dest and other fields",
                    "items": {"type": "object"},
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Replace staged rules instead of merging",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["routes:write"],
        "scope_options": [
            {
                "scope": "routes:write",
                "label": "Manage project routing rules",
                "capabilities": [
                    "vercel.routes.stage",
                    "vercel.routes.add",
                    "vercel.routes.edit",
                    "vercel.routes.delete",
                    "vercel.routes.update_version",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.routes.add",
        "provider": "vercel",
        "description": "Add one routing rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "route": {
                    "type": "object",
                    "description": "Route object with src, dest and other fields",
                },
                "position": {
                    "type": "object",
                    "description": 'Where to insert, such as {"placement": "start"}; defaults to end',
                },
            },
            "required": ["project_id", "route"],
        },
        "required_scopes": ["routes:write"],
    },
    {
        "capability_id": "vercel.routes.edit",
        "provider": "vercel",
        "description": "Replace or restore one routing rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "route_id": {
                    "type": "string",
                    "description": "Route ID from vercel.routes.list",
                },
                "route": {
                    "type": "object",
                    "description": "Full replacement route object",
                },
                "restore": {
                    "type": "boolean",
                    "description": "Restore the route from production",
                },
            },
            "required": ["project_id", "route_id"],
        },
        "required_scopes": ["routes:write"],
    },
    {
        "capability_id": "vercel.routes.delete",
        "provider": "vercel",
        "description": "Delete routing rules",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "route_ids": {
                    "type": "array",
                    "description": "Route IDs from vercel.routes.list",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id", "route_ids"],
        },
        "required_scopes": ["routes:write"],
    },
    {
        "capability_id": "vercel.routes.generate",
        "provider": "vercel",
        "description": "Draft a routing rule from a plain language prompt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "prompt": {"type": "string", "description": "What the rule should do"},
                "current_route": {
                    "type": "object",
                    "description": "Existing route to refine",
                },
            },
            "required": ["project_id", "prompt"],
        },
        "required_scopes": ["routes:read"],
    },
    {
        "capability_id": "vercel.routes.list_versions",
        "provider": "vercel",
        "description": "List routing rule versions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["routes:read"],
    },
    {
        "capability_id": "vercel.routes.update_version",
        "provider": "vercel",
        "description": "Promote, restore or discard a routing rules version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "version_id": {
                    "type": "string",
                    "description": "Version ID from vercel.routes.list_versions",
                },
                "action": {
                    "type": "string",
                    "description": "What to do with the version",
                    "enum": ["promote", "restore", "discard"],
                },
            },
            "required": ["project_id", "version_id", "action"],
        },
        "required_scopes": ["routes:write"],
    },
    # --- Projects extras ---
    {
        "capability_id": "vercel.projects.delete_avatar",
        "provider": "vercel",
        "description": "Remove a project's avatar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["projects:write"],
    },
    {
        "capability_id": "vercel.projects.get_trace",
        "provider": "vercel",
        "description": "Get a request trace by its CLI request ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "request_id": {
                    "type": "string",
                    "description": "Request ID printed by the Vercel CLI",
                },
            },
            "required": ["project_id", "request_id"],
        },
        "required_scopes": ["projects:read"],
    },
    # --- Teams extras ---
    {
        "capability_id": "vercel.teams.update_dsync_roles",
        "provider": "vercel",
        "description": "Map directory sync groups to team roles or access groups",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "description": "Team ID from vercel.teams.list",
                    "x-enum-from": "vercel.teams.list",
                },
                "roles": {
                    "type": "object",
                    "description": "Directory group ID to role or access group ID map",
                },
            },
            "required": ["team_id", "roles"],
        },
        "required_scopes": ["teams:write"],
    },
    # --- Rolling releases ---
    {
        "capability_id": "vercel.rolling_release.get",
        "provider": "vercel",
        "description": "Get a project's current rolling release",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "state": {
                    "type": "string",
                    "description": "Only a release in this state",
                    "enum": ["ACTIVE", "COMPLETE", "ABORTED"],
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["rolling_release:read"],
        "scope_options": [
            {
                "scope": "rolling_release:read",
                "label": "Read rolling releases",
                "capabilities": [
                    "vercel.rolling_release.get",
                    "vercel.rolling_release.get_billing_status",
                    "vercel.rolling_release.get_config",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.rolling_release.get_billing_status",
        "provider": "vercel",
        "description": "Check whether rolling releases are available to the project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["rolling_release:read"],
    },
    {
        "capability_id": "vercel.rolling_release.get_config",
        "provider": "vercel",
        "description": "Get a project's rolling release config",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["rolling_release:read"],
    },
    {
        "capability_id": "vercel.rolling_release.update_config",
        "provider": "vercel",
        "description": "Set a project's rolling release stages",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "config": {
                    "type": "object",
                    "description": 'Config such as {"target": "production", "stages": [...]}',
                },
            },
            "required": ["project_id", "config"],
        },
        "required_scopes": ["rolling_release:write"],
        "scope_options": [
            {
                "scope": "rolling_release:write",
                "label": "Manage rolling releases",
                "capabilities": [
                    "vercel.rolling_release.update_config",
                    "vercel.rolling_release.delete_config",
                    "vercel.rolling_release.start",
                    "vercel.rolling_release.approve_stage",
                    "vercel.rolling_release.complete",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.rolling_release.delete_config",
        "provider": "vercel",
        "description": "Turn off rolling releases for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["rolling_release:write"],
    },
    {
        "capability_id": "vercel.rolling_release.start",
        "provider": "vercel",
        "description": "Start a rolling release with a canary deployment",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "canary_deployment_id": {
                    "type": "string",
                    "description": "Deployment ID from vercel.deployments.list",
                    "x-enum-from": "vercel.deployments.list",
                },
            },
            "required": ["project_id", "canary_deployment_id"],
        },
        "required_scopes": ["rolling_release:write"],
    },
    {
        "capability_id": "vercel.rolling_release.approve_stage",
        "provider": "vercel",
        "description": "Advance the active rolling release to a stage",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "next_stage_index": {
                    "type": "number",
                    "description": "Index of the stage to move to",
                },
                "canary_deployment_id": {
                    "type": "string",
                    "description": "Canary deployment ID from vercel.rolling_release.get",
                },
            },
            "required": ["project_id", "next_stage_index", "canary_deployment_id"],
        },
        "required_scopes": ["rolling_release:write"],
    },
    {
        "capability_id": "vercel.rolling_release.complete",
        "provider": "vercel",
        "description": "Send all traffic to the canary and finish the release",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "canary_deployment_id": {
                    "type": "string",
                    "description": "Canary deployment ID from vercel.rolling_release.get",
                },
            },
            "required": ["project_id", "canary_deployment_id"],
        },
        "required_scopes": ["rolling_release:write"],
    },
    # --- Firewall ---
    {
        "capability_id": "vercel.firewall.get_active_config",
        "provider": "vercel",
        "description": "Get the active, draft and recent firewall configs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
        "scope_options": [
            {
                "scope": "firewall:read",
                "label": "Read firewall config, events and bypasses",
                "capabilities": [
                    "vercel.firewall.get_active_config",
                    "vercel.firewall.get_config",
                    "vercel.firewall.generate_rule",
                    "vercel.firewall.get_attack_status",
                    "vercel.firewall.list_bypasses",
                    "vercel.firewall.get_conditional_bypass",
                    "vercel.firewall.list_events",
                    "vercel.firewall.get_events_summary",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.firewall.get_config",
        "provider": "vercel",
        "description": "Get a firewall config version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "config_version": {
                    "type": "string",
                    "description": "Config version number from vercel.firewall.get_active_config",
                },
            },
            "required": ["project_id", "config_version"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.put_config",
        "provider": "vercel",
        "description": "Replace a project's firewall config",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "firewall_enabled": {
                    "type": "boolean",
                    "description": "Turn the firewall on or off",
                },
                "rules": {
                    "type": "array",
                    "description": "Custom rules",
                    "items": {"type": "object"},
                },
                "ips": {
                    "type": "array",
                    "description": "IP blocking rules",
                    "items": {"type": "object"},
                },
                "managed_rules": {
                    "type": "object",
                    "description": "Managed ruleset settings",
                },
                "crs": {"type": "object", "description": "Core ruleset settings"},
                "bot_id_enabled": {"type": "boolean", "description": "Enable BotID"},
            },
            "required": ["project_id", "firewall_enabled"],
        },
        "required_scopes": ["firewall:write"],
        "scope_options": [
            {
                "scope": "firewall:write",
                "label": "Manage firewall config, attack mode and bypasses",
                "capabilities": [
                    "vercel.firewall.put_config",
                    "vercel.firewall.update_config",
                    "vercel.firewall.delete_config",
                    "vercel.firewall.activate_config",
                    "vercel.firewall.update_attack_mode",
                    "vercel.firewall.add_bypass",
                    "vercel.firewall.remove_bypass",
                    "vercel.firewall.create_conditional_bypass",
                    "vercel.firewall.delete_conditional_bypass",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.firewall.update_config",
        "provider": "vercel",
        "description": "Apply one change to a project's firewall config",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "action": {
                    "type": "string",
                    "description": "Change action, such as rules.insert or ip.remove",
                },
                "id": {
                    "type": "string",
                    "description": "ID of the rule or entry to change",
                },
                "value": {"type": "object", "description": "New value for the change"},
            },
            "required": ["project_id", "action"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.delete_config",
        "provider": "vercel",
        "description": "Delete a draft firewall config version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "config_version": {
                    "type": "string",
                    "description": "Config version number from vercel.firewall.get_active_config",
                },
            },
            "required": ["project_id", "config_version"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.activate_config",
        "provider": "vercel",
        "description": "Activate a firewall config version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "config_version": {
                    "type": "string",
                    "description": "Config version number from vercel.firewall.get_active_config",
                },
            },
            "required": ["project_id", "config_version"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.generate_rule",
        "provider": "vercel",
        "description": "Draft a firewall rule from a plain language prompt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "prompt": {"type": "string", "description": "What the rule should do"},
            },
            "required": ["project_id", "prompt"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.update_attack_mode",
        "provider": "vercel",
        "description": "Turn Attack Challenge Mode on or off",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "attack_mode_enabled": {
                    "type": "boolean",
                    "description": "Whether to challenge all visitors",
                },
                "attack_mode_active_until": {
                    "type": "number",
                    "description": "Unix ms timestamp to turn it off automatically",
                },
            },
            "required": ["project_id", "attack_mode_enabled"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.get_attack_status",
        "provider": "vercel",
        "description": "Get active attack anomalies for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "since": {
                    "type": "number",
                    "description": "Unix ms timestamp to look back to",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.list_bypasses",
        "provider": "vercel",
        "description": "List system bypass rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "source_ip": {
                    "type": "string",
                    "description": "Only bypasses for this source IP",
                },
                "domain": {
                    "type": "string",
                    "description": "Only bypasses for this domain",
                },
                "project_scope": {
                    "type": "boolean",
                    "description": "Only project-wide bypasses",
                },
                "offset": {
                    "type": "string",
                    "description": "Return results after this bypass ID",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.add_bypass",
        "provider": "vercel",
        "description": "Let an IP bypass system firewall rules",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "source_ip": {
                    "type": "string",
                    "description": "Source IP or CIDR to allow",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain the bypass applies to",
                },
                "project_scope": {
                    "type": "boolean",
                    "description": "Apply to every domain in the project",
                },
                "all_sources": {
                    "type": "boolean",
                    "description": "Allow every source IP",
                },
                "ttl": {"type": "number", "description": "Lifetime in milliseconds"},
                "note": {"type": "string", "description": "Why the bypass exists"},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.remove_bypass",
        "provider": "vercel",
        "description": "Remove a system bypass rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "source_ip": {
                    "type": "string",
                    "description": "Source IP of the bypass",
                },
                "domain": {"type": "string", "description": "Domain of the bypass"},
                "project_scope": {
                    "type": "boolean",
                    "description": "Whether the bypass is project-wide",
                },
                "all_sources": {
                    "type": "boolean",
                    "description": "Whether the bypass covers every source IP",
                },
                "note": {"type": "string", "description": "Note of the bypass"},
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.get_conditional_bypass",
        "provider": "vercel",
        "description": "List a project's rules that let matching traffic skip the firewall",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Only rules for this domain",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.create_conditional_bypass",
        "provider": "vercel",
        "description": "Add a rule that lets requests matching conditions skip the firewall on a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain the bypass applies to",
                },
                "condition_group": {
                    "type": "array",
                    "description": "Condition groups that must match",
                    "items": {"type": "object"},
                },
                "note": {"type": "string", "description": "Why the bypass exists"},
            },
            "required": ["project_id", "domain", "condition_group"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.delete_conditional_bypass",
        "provider": "vercel",
        "description": "Delete the conditional bypass for a domain",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "domain": {
                    "type": "string",
                    "description": "Domain whose bypass to delete",
                },
            },
            "required": ["project_id", "domain"],
        },
        "required_scopes": ["firewall:write"],
    },
    {
        "capability_id": "vercel.firewall.list_events",
        "provider": "vercel",
        "description": "List firewall actions taken on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort order",
                    "enum": ["startTime:desc", "startTime:asc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "start_timestamp": {
                    "type": "number",
                    "description": "Start as a Unix ms timestamp",
                },
                "end_timestamp": {
                    "type": "number",
                    "description": "End as a Unix ms timestamp",
                },
                "hosts": {"type": "string", "description": "Comma-separated hostnames"},
                "ip": {
                    "type": "array",
                    "description": "Client IPs",
                    "items": {"type": "string"},
                },
                "is_active": {
                    "type": "boolean",
                    "description": "Only currently active actions",
                },
                "action": {
                    "type": "array",
                    "description": "Actions such as deny or challenge",
                    "items": {"type": "string"},
                },
                "action_type": {
                    "type": "array",
                    "description": "Action types",
                    "items": {"type": "string"},
                },
                "rule_kind": {
                    "type": "string",
                    "description": "System or custom rules",
                    "enum": ["system", "custom"],
                },
                "rule_id": {
                    "type": "array",
                    "description": "Rule IDs from vercel.firewall.get_config",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
    },
    {
        "capability_id": "vercel.firewall.get_events_summary",
        "provider": "vercel",
        "description": "Summarize firewall actions by type and IP",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "start_timestamp": {
                    "type": "number",
                    "description": "Start as a Unix ms timestamp",
                },
                "end_timestamp": {
                    "type": "number",
                    "description": "End as a Unix ms timestamp",
                },
                "hosts": {"type": "string", "description": "Comma-separated hostnames"},
                "ip": {
                    "type": "array",
                    "description": "Client IPs",
                    "items": {"type": "string"},
                },
                "is_active": {
                    "type": "boolean",
                    "description": "Only currently active actions",
                },
                "action": {
                    "type": "array",
                    "description": "Actions such as deny or challenge",
                    "items": {"type": "string"},
                },
                "action_type": {
                    "type": "array",
                    "description": "Action types",
                    "items": {"type": "string"},
                },
                "rule_kind": {
                    "type": "string",
                    "description": "System or custom rules",
                    "enum": ["system", "custom"],
                },
                "rule_id": {
                    "type": "array",
                    "description": "Rule IDs from vercel.firewall.get_config",
                    "items": {"type": "string"},
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["firewall:read"],
    },
    # --- Web Analytics and Speed Insights ---
    {
        "capability_id": "vercel.analytics.aggregate_pageviews",
        "provider": "vercel",
        "description": "Break down page views by up to two dimensions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "by": {
                    "type": "array",
                    "description": "Up to two dimensions, such as path or day",
                    "items": {"type": "string"},
                },
                "since": {
                    "type": "string",
                    "description": "Start as a Unix ms timestamp or date string",
                },
                "until": {
                    "type": "string",
                    "description": "End as a Unix ms timestamp or date string",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter, such as path eq '/blog'",
                },
            },
            "required": ["project_id", "by", "since", "until"],
        },
        "required_scopes": ["analytics:read"],
        "scope_options": [
            {
                "scope": "analytics:read",
                "label": "Read Web Analytics",
                "capabilities": [
                    "vercel.analytics.aggregate_pageviews",
                    "vercel.analytics.aggregate_events",
                    "vercel.analytics.count_pageviews",
                    "vercel.analytics.count_events",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.analytics.aggregate_events",
        "provider": "vercel",
        "description": "Break down custom events by up to two dimensions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "by": {
                    "type": "array",
                    "description": "Up to two dimensions, such as path or day",
                    "items": {"type": "string"},
                },
                "since": {
                    "type": "string",
                    "description": "Start as a Unix ms timestamp or date string",
                },
                "until": {
                    "type": "string",
                    "description": "End as a Unix ms timestamp or date string",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter, such as path eq '/blog'",
                },
            },
            "required": ["project_id", "by", "since", "until"],
        },
        "required_scopes": ["analytics:read"],
    },
    {
        "capability_id": "vercel.analytics.count_pageviews",
        "provider": "vercel",
        "description": "Count page views and visitors",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "since": {
                    "type": "string",
                    "description": "Start as a Unix ms timestamp or date string",
                },
                "until": {
                    "type": "string",
                    "description": "End as a Unix ms timestamp or date string",
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter, such as path eq '/blog'",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["analytics:read"],
    },
    {
        "capability_id": "vercel.analytics.count_events",
        "provider": "vercel",
        "description": "Count custom events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "since": {
                    "type": "string",
                    "description": "Start as a Unix ms timestamp or date string",
                },
                "until": {
                    "type": "string",
                    "description": "End as a Unix ms timestamp or date string",
                },
                "filter": {
                    "type": "string",
                    "description": "OData filter, such as path eq '/blog'",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["analytics:read"],
    },
    {
        "capability_id": "vercel.analytics.toggle_web_analytics",
        "provider": "vercel",
        "description": "Turn Web Analytics on or off for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "value": {"type": "boolean", "description": "True to enable"},
            },
            "required": ["project_id", "value"],
        },
        "required_scopes": ["analytics:write"],
        "scope_options": [
            {
                "scope": "analytics:write",
                "label": "Toggle Web Analytics and Speed Insights",
                "capabilities": [
                    "vercel.analytics.toggle_web_analytics",
                    "vercel.analytics.toggle_speed_insights",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.analytics.toggle_speed_insights",
        "provider": "vercel",
        "description": "Turn Speed Insights on or off for a project",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "value": {"type": "boolean", "description": "True to enable"},
            },
            "required": ["project_id", "value"],
        },
        "required_scopes": ["analytics:write"],
    },
    # --- Storage ---
    {
        "capability_id": "vercel.storage.get_store",
        "provider": "vercel",
        "description": "Get a storage store's status, quota state and connected projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "store_id": {
                    "type": "string",
                    "description": "Store ID from the Vercel Storage dashboard or vercel.storage.create_blob_store",
                },
                "skip_metadata": {
                    "type": "boolean",
                    "description": "Leave out store metadata",
                },
                "include_guides": {
                    "type": "boolean",
                    "description": "Include setup guides",
                },
            },
            "required": ["store_id"],
        },
        "required_scopes": ["storage:read"],
        "scope_options": [
            {
                "scope": "storage:read",
                "label": "Read storage stores",
                "capabilities": ["vercel.storage.get_store"],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.storage.create_blob_store",
        "provider": "vercel",
        "description": "Create a Vercel Blob object store for files and media",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Store name"},
                "region": {
                    "type": "string",
                    "description": "Region to store data in",
                    "enum": [
                        "arn1",
                        "bom1",
                        "cdg1",
                        "cle1",
                        "cpt1",
                        "dub1",
                        "dxb1",
                        "fra1",
                        "gru1",
                        "hkg1",
                        "hnd1",
                        "iad1",
                        "icn1",
                        "kix1",
                        "lhr1",
                        "pdx1",
                        "sfo1",
                        "sin1",
                        "syd1",
                    ],
                },
                "access": {
                    "type": "string",
                    "description": "Whether blobs are publicly readable",
                    "enum": ["public", "private"],
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["storage:write"],
        "scope_options": [
            {
                "scope": "storage:write",
                "label": "Create and delete storage stores",
                "capabilities": [
                    "vercel.storage.create_blob_store",
                    "vercel.storage.delete_blob_store",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.storage.delete_blob_store",
        "provider": "vercel",
        "description": "Delete a Vercel Blob store and its files",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "store_id": {
                    "type": "string",
                    "description": "Blob store ID from vercel.storage.get_store",
                }
            },
            "required": ["store_id"],
        },
        "required_scopes": ["storage:write"],
    },
    # --- Vercel CI ---
    {
        "capability_id": "vercel.ci.list_invocations",
        "provider": "vercel",
        "description": "List Vercel CI invocations, filterable by repository, branch and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Repository provider",
                    "enum": ["github", "gitlab", "bitbucket", "vercel"],
                },
                "repository": {
                    "type": "string",
                    "description": "Repository slug, such as vercel/next.js",
                },
                "branch_name": {"type": "string", "description": "Branch name"},
                "snapshot": {"type": "string", "description": "Commit hash"},
                "status": {
                    "type": "array",
                    "description": "Only these statuses",
                    "items": {"type": "string"},
                },
                "conclusion": {
                    "type": "array",
                    "description": "Only these conclusions",
                    "items": {"type": "string"},
                },
                "source": {
                    "type": "array",
                    "description": "Only these trigger sources",
                    "items": {"type": "string"},
                },
                "author": {"type": "string", "description": "GitHub author login"},
                "created_after": {
                    "type": "number",
                    "description": "Only invocations after this Unix ms timestamp",
                },
                "created_before": {
                    "type": "number",
                    "description": "Only invocations before this Unix ms timestamp",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
            },
        },
        "required_scopes": ["ci:read"],
        "scope_options": [
            {
                "scope": "ci:read",
                "label": "Read Vercel CI invocations, runs and logs",
                "capabilities": [
                    "vercel.ci.list_invocations",
                    "vercel.ci.list_branches",
                    "vercel.ci.list_attempts",
                    "vercel.ci.get_tree",
                    "vercel.ci.get_attempt",
                    "vercel.ci.get_attempt_logs",
                    "vercel.ci.get_task_logs",
                    "vercel.ci.search_logs",
                    "vercel.ci.list_job_definitions",
                    "vercel.ci.get_job_definition",
                    "vercel.ci.list_job_runs",
                    "vercel.ci.get_job_run",
                    "vercel.ci.get_job_run_logs",
                    "vercel.ci.list_task_definitions",
                    "vercel.ci.list_task_runs",
                    "vercel.ci.get_task_run_logs",
                    "vercel.ci.get_repository_settings",
                    "vercel.ci.get_task_analysis",
                    "vercel.ci.list_task_analysis_tasks",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.ci.list_branches",
        "provider": "vercel",
        "description": "Suggest branch names that have CI runs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Branch name prefix"},
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
            },
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_attempts",
        "provider": "vercel",
        "description": "List attempts of a CI invocation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                }
            },
            "required": ["invocation_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_tree",
        "provider": "vercel",
        "description": "Get a CI invocation with its jobs and tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt to return; defaults to the latest",
                },
            },
            "required": ["invocation_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_attempt",
        "provider": "vercel",
        "description": "Get a CI invocation attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
            },
            "required": ["invocation_id", "attempt"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.retry_attempt",
        "provider": "vercel",
        "description": "Retry a finished CI invocation attempt",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
            },
            "required": ["invocation_id", "attempt"],
        },
        "required_scopes": ["ci:write"],
        "scope_options": [
            {
                "scope": "ci:write",
                "label": "Manage Vercel CI settings, retries and task analyses",
                "capabilities": [
                    "vercel.ci.retry_attempt",
                    "vercel.ci.update_repository_settings",
                    "vercel.ci.create_task_analysis",
                    "vercel.ci.create_task_pull_request",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.ci.get_attempt_logs",
        "provider": "vercel",
        "description": "Get log lines of a CI invocation attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "level": {
                    "type": "array",
                    "description": "Only lines with these levels, such as error",
                    "items": {"type": "string"},
                },
            },
            "required": ["invocation_id", "attempt"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_task_logs",
        "provider": "vercel",
        "description": "Get log lines for tasks of a CI attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "task": {
                    "type": "array",
                    "description": "Task names, such as web#test",
                    "items": {"type": "string"},
                },
                "conclusion": {
                    "type": "array",
                    "description": "Only tasks with these conclusions",
                    "items": {"type": "string"},
                },
                "level": {
                    "type": "array",
                    "description": "Only lines with these levels, such as error",
                    "items": {"type": "string"},
                },
                "search": {
                    "type": "string",
                    "description": "Only lines containing this text",
                },
                "limit": {
                    "type": "number",
                    "description": "Maximum tasks to return, up to 25",
                },
            },
            "required": ["invocation_id", "attempt"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.search_logs",
        "provider": "vercel",
        "description": "Search task logs across CI attempts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocations": {
                    "type": "array",
                    "description": "Attempts as invocationId:attempt, up to 50",
                    "items": {"type": "string"},
                },
                "search": {
                    "type": "string",
                    "description": "Text to find, ignoring case",
                },
                "level": {
                    "type": "array",
                    "description": "Only lines with these levels, such as error",
                    "items": {"type": "string"},
                },
            },
            "required": ["invocations", "search"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_job_definitions",
        "provider": "vercel",
        "description": "List job definitions of a CI attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
            },
            "required": ["invocation_id", "attempt"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_job_definition",
        "provider": "vercel",
        "description": "Get a CI job definition's name, kind and command in an invocation attempt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
            },
            "required": ["invocation_id", "attempt", "job_definition_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_job_runs",
        "provider": "vercel",
        "description": "List runs of a CI job definition",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
            },
            "required": ["invocation_id", "attempt", "job_definition_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_job_run",
        "provider": "vercel",
        "description": "Get one run attempt of a CI job with its start and completion times",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
                "run_attempt": {
                    "type": "string",
                    "description": "Job run attempt number from vercel.ci.list_job_runs",
                },
            },
            "required": [
                "invocation_id",
                "attempt",
                "job_definition_id",
                "run_attempt",
            ],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_job_run_logs",
        "provider": "vercel",
        "description": "Get log lines of a CI job run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
                "run_attempt": {
                    "type": "string",
                    "description": "Job run attempt number from vercel.ci.list_job_runs",
                },
                "since": {
                    "type": "number",
                    "description": "Only lines after this Unix ms timestamp",
                },
                "level": {
                    "type": "array",
                    "description": "Only lines with these levels, such as error",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "invocation_id",
                "attempt",
                "job_definition_id",
                "run_attempt",
            ],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_task_definitions",
        "provider": "vercel",
        "description": "List task definitions of a CI job run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
                "run_attempt": {
                    "type": "string",
                    "description": "Job run attempt number from vercel.ci.list_job_runs",
                },
            },
            "required": [
                "invocation_id",
                "attempt",
                "job_definition_id",
                "run_attempt",
            ],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_task_runs",
        "provider": "vercel",
        "description": "List task runs of a CI job run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
                "run_attempt": {
                    "type": "string",
                    "description": "Job run attempt number from vercel.ci.list_job_runs",
                },
                "task_run_attempt": {
                    "type": "string",
                    "description": "Only this task run attempt",
                },
            },
            "required": [
                "invocation_id",
                "attempt",
                "job_definition_id",
                "run_attempt",
            ],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_task_run_logs",
        "provider": "vercel",
        "description": "Get log lines of a CI task run",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invocation_id": {
                    "type": "string",
                    "description": "Invocation ID from vercel.ci.list_invocations",
                },
                "attempt": {
                    "type": "string",
                    "description": "Attempt number from vercel.ci.list_attempts",
                },
                "job_definition_id": {
                    "type": "string",
                    "description": "Job definition ID from vercel.ci.list_job_definitions",
                },
                "run_attempt": {
                    "type": "string",
                    "description": "Job run attempt number from vercel.ci.list_job_runs",
                },
                "task_definition_id": {
                    "type": "string",
                    "description": "Task definition ID from vercel.ci.list_task_definitions",
                },
                "task_run_attempt": {
                    "type": "string",
                    "description": "Task run attempt number from vercel.ci.list_task_runs",
                },
                "since": {
                    "type": "number",
                    "description": "Only lines after this Unix ms timestamp",
                },
                "level": {
                    "type": "array",
                    "description": "Only lines with these levels, such as error",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "invocation_id",
                "attempt",
                "job_definition_id",
                "run_attempt",
                "task_definition_id",
                "task_run_attempt",
            ],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.get_repository_settings",
        "provider": "vercel",
        "description": "Get the Vercel CI settings of a connected Git repository",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Git provider of the repository",
                    "enum": [
                        "bitbucket",
                        "cursor-origin",
                        "github",
                        "gitlab",
                        "vercel",
                    ],
                },
                "organization_id": {
                    "type": "string",
                    "description": "Git organization or owner ID",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository name or ID",
                },
            },
            "required": ["provider", "organization_id", "repository"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.update_repository_settings",
        "provider": "vercel",
        "description": "Enable or disable Vercel CI for a repository",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Git provider of the repository",
                    "enum": [
                        "bitbucket",
                        "cursor-origin",
                        "github",
                        "gitlab",
                        "vercel",
                    ],
                },
                "organization_id": {
                    "type": "string",
                    "description": "Git organization or owner ID",
                },
                "repository": {
                    "type": "string",
                    "description": "Repository name or ID",
                },
                "ci_enabled": {
                    "type": "boolean",
                    "description": "Whether Vercel CI runs for the repository",
                },
            },
            "required": ["provider", "organization_id", "repository", "ci_enabled"],
        },
        "required_scopes": ["ci:write"],
    },
    {
        "capability_id": "vercel.ci.create_task_analysis",
        "provider": "vercel",
        "description": "Start analysing a repository's CI tasks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner": {"type": "string", "description": "Repository owner"},
                "repo": {"type": "string", "description": "Repository name"},
            },
            "required": ["owner", "repo"],
        },
        "required_scopes": ["ci:write"],
    },
    {
        "capability_id": "vercel.ci.get_task_analysis",
        "provider": "vercel",
        "description": "Get the status of a CI task analysis",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "analysis_id": {
                    "type": "string",
                    "description": "Analysis ID from vercel.ci.create_task_analysis",
                }
            },
            "required": ["analysis_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.list_task_analysis_tasks",
        "provider": "vercel",
        "description": "List tasks found by a CI task analysis",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "analysis_id": {
                    "type": "string",
                    "description": "Analysis ID from vercel.ci.create_task_analysis",
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination of the previous response",
                },
                "limit": {"type": "string", "description": "Maximum tasks to return"},
            },
            "required": ["analysis_id"],
        },
        "required_scopes": ["ci:read"],
    },
    {
        "capability_id": "vercel.ci.create_task_pull_request",
        "provider": "vercel",
        "description": "Open a GitHub pull request adding Vercel CI task tags",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "analysis_id": {
                    "type": "string",
                    "description": "Analysis ID from vercel.ci.create_task_analysis",
                },
                "tasks": {
                    "type": "array",
                    "description": "Tasks from vercel.ci.list_task_analysis_tasks to tag",
                    "items": {"type": "object"},
                },
            },
            "required": ["analysis_id", "tasks"],
        },
        "required_scopes": ["ci:write"],
    },
    # --- Sandboxes ---
    {
        "capability_id": "vercel.sandboxes.list",
        "provider": "vercel",
        "description": "List a project's named sandboxes with status, image, resources and usage",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "status": {
                    "type": "string",
                    "description": "Only sandboxes in this state; needs sort_by createdAt",
                    "enum": ["running", "stopping", "stopped"],
                },
                "name_prefix": {
                    "type": "string",
                    "description": "Only sandboxes whose name starts with this; needs sort_by name",
                },
                "tag": {
                    "type": "string",
                    "description": "Only sandboxes with this tag, written as key:value",
                },
                "sort_by": {
                    "type": "string",
                    "description": "Field to sort by",
                    "enum": [
                        "createdAt",
                        "name",
                        "statusUpdatedAt",
                        "currentSnapshotId",
                    ],
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction, desc by default",
                    "enum": ["asc", "desc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["sandboxes:read"],
        "scope_options": [
            {
                "scope": "sandboxes:read",
                "label": "Read sandboxes, sessions, commands, snapshots and drives",
                "capabilities": [
                    "vercel.sandboxes.list",
                    "vercel.sandboxes.get",
                    "vercel.sandboxes.list_sessions",
                    "vercel.sandboxes.get_session",
                    "vercel.sandboxes.list_commands",
                    "vercel.sandboxes.get_command",
                    "vercel.sandboxes.list_snapshots",
                    "vercel.sandboxes.get_snapshot",
                    "vercel.sandboxes.list_drives",
                    "vercel.sandboxes.get_drive",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.sandboxes.get",
        "provider": "vercel",
        "description": "Get a named sandbox's status, image, resources, routes and current session",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sandbox name from vercel.sandboxes.list",
                    "x-enum-from": "vercel.sandboxes.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.delete",
        "provider": "vercel",
        "description": "Delete a named sandbox; its running session stops and its state is lost",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sandbox name from vercel.sandboxes.list",
                    "x-enum-from": "vercel.sandboxes.list",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "delete_orphan_snapshots": {
                    "type": "boolean",
                    "description": "Also delete snapshots no other sandbox uses",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["sandboxes:write"],
        "scope_options": [
            {
                "scope": "sandboxes:write",
                "label": "Stop, extend and delete sandboxes, kill commands, delete snapshots and drives",
                "capabilities": [
                    "vercel.sandboxes.delete",
                    "vercel.sandboxes.stop_session",
                    "vercel.sandboxes.extend_session_timeout",
                    "vercel.sandboxes.kill_command",
                    "vercel.sandboxes.delete_snapshot",
                    "vercel.sandboxes.delete_drive",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.sandboxes.list_sessions",
        "provider": "vercel",
        "description": "List sandbox sessions, the running instances of sandboxes, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {
                    "type": "string",
                    "description": "Only sessions of this sandbox name from vercel.sandboxes.list",
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction, desc by default",
                    "enum": ["asc", "desc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.get_session",
        "provider": "vercel",
        "description": "Get a sandbox session's status, timeout, resources, usage and routes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                }
            },
            "required": ["session_id"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.stop_session",
        "provider": "vercel",
        "description": "Stop a running sandbox session; named sandboxes snapshot on shutdown",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                }
            },
            "required": ["session_id"],
        },
        "required_scopes": ["sandboxes:write"],
    },
    {
        "capability_id": "vercel.sandboxes.extend_session_timeout",
        "provider": "vercel",
        "description": "Add time to a running sandbox session before it stops on its own",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                },
                "duration_ms": {
                    "type": "integer",
                    "description": "Milliseconds to add to the current timeout, at least 1000",
                    "minimum": 1000,
                },
            },
            "required": ["session_id", "duration_ms"],
        },
        "required_scopes": ["sandboxes:write"],
    },
    {
        "capability_id": "vercel.sandboxes.list_commands",
        "provider": "vercel",
        "description": "List commands run in a sandbox session with exit codes and durations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                }
            },
            "required": ["session_id"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.get_command",
        "provider": "vercel",
        "description": "Get a sandbox command's arguments, working directory, exit code and duration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                },
                "command_id": {
                    "type": "string",
                    "description": "Command ID from vercel.sandboxes.list_commands",
                    "x-enum-from": "vercel.sandboxes.list_commands",
                },
            },
            "required": ["session_id", "command_id"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.kill_command",
        "provider": "vercel",
        "description": "Send a POSIX signal to a running sandbox command, such as 15 or 9",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session ID from vercel.sandboxes.list_sessions",
                    "x-enum-from": "vercel.sandboxes.list_sessions",
                },
                "command_id": {
                    "type": "string",
                    "description": "Command ID from vercel.sandboxes.list_commands",
                    "x-enum-from": "vercel.sandboxes.list_commands",
                },
                "signal": {
                    "type": "integer",
                    "description": "Signal number: 15 (SIGTERM) to stop gracefully, 9 (SIGKILL) to force",
                },
            },
            "required": ["session_id", "command_id", "signal"],
        },
        "required_scopes": ["sandboxes:write"],
    },
    {
        "capability_id": "vercel.sandboxes.list_snapshots",
        "provider": "vercel",
        "description": "List sandbox snapshots with size, status, region and expiry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {
                    "type": "string",
                    "description": "Only snapshots of this sandbox name from vercel.sandboxes.list",
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction, desc by default",
                    "enum": ["asc", "desc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.get_snapshot",
        "provider": "vercel",
        "description": "Get a sandbox snapshot's size, status, source session and expiry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID from vercel.sandboxes.list_snapshots",
                    "x-enum-from": "vercel.sandboxes.list_snapshots",
                }
            },
            "required": ["snapshot_id"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.delete_snapshot",
        "provider": "vercel",
        "description": "Delete a sandbox snapshot; sandboxes can no longer resume from it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "snapshot_id": {
                    "type": "string",
                    "description": "Snapshot ID from vercel.sandboxes.list_snapshots",
                    "x-enum-from": "vercel.sandboxes.list_snapshots",
                }
            },
            "required": ["snapshot_id"],
        },
        "required_scopes": ["sandboxes:write"],
    },
    {
        "capability_id": "vercel.sandboxes.list_drives",
        "provider": "vercel",
        "description": "List a project's sandbox drives with size limit, region and attached sandbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name_prefix": {
                    "type": "string",
                    "description": "Only drives whose name starts with this; needs sort_by name",
                },
                "sort_by": {
                    "type": "string",
                    "description": "Field to sort by",
                    "enum": ["createdAt", "updatedAt", "name"],
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction, desc by default",
                    "enum": ["asc", "desc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from pagination.next of the previous response",
                },
            },
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.get_drive",
        "provider": "vercel",
        "description": "Get a sandbox drive's size limit, region, parent drive and attached sandbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drive": {
                    "type": "string",
                    "description": "Drive name or ID from vercel.sandboxes.list_drives",
                    "x-enum-from": "vercel.sandboxes.list_drives",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["drive"],
        },
        "required_scopes": ["sandboxes:read"],
    },
    {
        "capability_id": "vercel.sandboxes.delete_drive",
        "provider": "vercel",
        "description": "Delete a sandbox drive and the files stored on it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drive": {
                    "type": "string",
                    "description": "Drive name from vercel.sandboxes.list_drives",
                    "x-enum-from": "vercel.sandboxes.list_drives",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["drive"],
        },
        "required_scopes": ["sandboxes:write"],
    },
    # --- Container registry ---
    {
        "capability_id": "vercel.container_registry.list_repositories",
        "provider": "vercel",
        "description": "List a project's Vercel Container Registry repositories",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["container_registry:read"],
        "scope_options": [
            {
                "scope": "container_registry:read",
                "label": "Read container registry repositories and images",
                "capabilities": [
                    "vercel.container_registry.list_repositories",
                    "vercel.container_registry.get_repository",
                    "vercel.container_registry.list_images",
                    "vercel.container_registry.get_image",
                    "vercel.container_registry.list_tags",
                    "vercel.container_registry.get_tag",
                    "vercel.container_registry.list_permissions",
                ],
                "default": True,
            }
        ],
    },
    {
        "capability_id": "vercel.container_registry.get_repository",
        "provider": "vercel",
        "description": "Get a container registry repository's name, visibility and timestamps",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.create_repository",
        "provider": "vercel",
        "description": "Create a container registry repository in a project to push images to",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "name": {
                    "type": "string",
                    "description": "Repository name in lowercase letters, digits and separators, like nginx",
                },
            },
            "required": ["project_id", "name"],
        },
        "required_scopes": ["container_registry:write"],
        "scope_options": [
            {
                "scope": "container_registry:write",
                "label": "Manage container registry repositories, images and sharing",
                "capabilities": [
                    "vercel.container_registry.create_repository",
                    "vercel.container_registry.delete_repository",
                    "vercel.container_registry.delete_image",
                    "vercel.container_registry.add_permission",
                    "vercel.container_registry.remove_permission",
                    "vercel.container_registry.clear_permissions",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "vercel.container_registry.delete_repository",
        "provider": "vercel",
        "description": "Delete a container registry repository and all of its images and tags",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:write"],
    },
    {
        "capability_id": "vercel.container_registry.list_images",
        "provider": "vercel",
        "description": "List images in a container registry repository with tags, size and platform",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "untagged": {
                    "type": "boolean",
                    "description": "Only images that have no tag",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.get_image",
        "provider": "vercel",
        "description": "Get a container image's tags, digest, platform, size and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "image": {
                    "type": "string",
                    "description": "Image ID (image_...) or manifest digest (sha256:...) from list_images",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "image", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.delete_image",
        "provider": "vercel",
        "description": "Delete a container image with its tags; removal finishes asynchronously",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "image": {
                    "type": "string",
                    "description": "Image ID (image_...) from vercel.container_registry.list_images",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "image", "project_id"],
        },
        "required_scopes": ["container_registry:write"],
    },
    {
        "capability_id": "vercel.container_registry.list_tags",
        "provider": "vercel",
        "description": "List a container registry repository's tags with the image each points to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "sort_by": {
                    "type": "string",
                    "description": "Field to sort unpinned tags by",
                    "enum": ["updatedAt", "tag"],
                },
                "sort_order": {
                    "type": "string",
                    "description": "Sort direction, desc by default",
                    "enum": ["asc", "desc"],
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.get_tag",
        "provider": "vercel",
        "description": "Get a container image tag with its image digest, platform, size and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "tag": {
                    "type": "string",
                    "description": "Tag name from vercel.container_registry.list_tags",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "tag", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.list_permissions",
        "provider": "vercel",
        "description": "List the other teams a container registry repository is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                },
                "cursor": {
                    "type": "string",
                    "description": "Pagination cursor from next_cursor of the previous response",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:read"],
    },
    {
        "capability_id": "vercel.container_registry.add_permission",
        "provider": "vercel",
        "description": "Share a container registry repository with another team by ID or slug",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "team_id": {
                    "type": "string",
                    "description": "ID of the team to share with, like team_abc123",
                },
                "team_slug": {
                    "type": "string",
                    "description": "Slug of the team to share with",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:write"],
    },
    {
        "capability_id": "vercel.container_registry.remove_permission",
        "provider": "vercel",
        "description": "Stop sharing a container registry repository with one team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
                "team_id": {
                    "type": "string",
                    "description": "ID of the team from list_permissions",
                },
                "team_slug": {
                    "type": "string",
                    "description": "Slug of the team from list_permissions",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:write"],
    },
    {
        "capability_id": "vercel.container_registry.clear_permissions",
        "provider": "vercel",
        "description": "Stop sharing a container registry repository with every other team",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repository": {
                    "type": "string",
                    "description": "Repository ID or name from vercel.container_registry.list_repositories",
                    "x-enum-from": "vercel.container_registry.list_repositories",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID or name from vercel.projects.list",
                    "x-enum-from": "vercel.projects.list",
                },
            },
            "required": ["repository", "project_id"],
        },
        "required_scopes": ["container_registry:write"],
    },
]
