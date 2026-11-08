"""Render capability declarations.

Render authenticates with a single API key (no OAuth scopes), so the
``required_scopes`` values below are advisory read/write grouping hints, not
enforced grants. Destructive capabilities (create/update/delete/restart/
suspend/scale/rollback) are flagged with ``destructive: True``.
"""

_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Max results to return per page (default 20).",
}

_CURSOR = {
    "type": "string",
    "description": "Pagination cursor. Pass next_cursor from a prior response to fetch the next page.",
}

_SERVICE_REF = {
    "type": "string",
    "description": "Service ID (starts with srv-). Pick from list_services results.",
    "x-enum-from": "render.list_services",
    "x-enum-value-path": "$.services[*].id",
    "x-enum-label-path": "$.services[*].name",
}

_POSTGRES_REF = {
    "type": "string",
    "description": "Postgres instance ID (starts with dpg-). Pick from list_postgres results.",
    "x-enum-from": "render.list_postgres",
    "x-enum-value-path": "$.postgres[*].id",
    "x-enum-label-path": "$.postgres[*].name",
}

_KEY_VALUE_REF = {
    "type": "string",
    "description": "Key Value (Redis) instance ID. Pick from list_key_value results.",
    "x-enum-from": "render.list_key_value",
    "x-enum-value-path": "$.key_value[*].id",
    "x-enum-label-path": "$.key_value[*].name",
}

_ENV_GROUP_REF = {
    "type": "string",
    "description": "Environment group ID (starts with evg-). Pick from list_env_groups results.",
    "x-enum-from": "render.list_env_groups",
    "x-enum-value-path": "$.env_groups[*].id",
    "x-enum-label-path": "$.env_groups[*].name",
}

_DISK_REF = {
    "type": "string",
    "description": "Disk ID (starts with dsk-). Pick from list_disks results.",
    "x-enum-from": "render.list_disks",
    "x-enum-value-path": "$.disks[*].id",
    "x-enum-label-path": "$.disks[*].name",
}

_OWNER_REF = {
    "type": "string",
    "description": "Workspace ID (starts with tea- or usr-). Pick from list_owners results.",
    "x-enum-from": "render.list_owners",
    "x-enum-value-path": "$.owners[*].id",
    "x-enum-label-path": "$.owners[*].name",
}

_OWNER_IDS = {
    "type": "array",
    "description": "Limit to these workspaces. Get IDs from list_owners.",
    "items": {"type": "string"},
}

_PROJECT_REF = {
    "type": "string",
    "description": "Project ID (starts with prj-). Pick from list_projects results.",
    "x-enum-from": "render.list_projects",
    "x-enum-value-path": "$.projects[*].id",
    "x-enum-label-path": "$.projects[*].name",
}

_WEBHOOK_REF = {
    "type": "string",
    "description": "Webhook ID (starts with whk-). Pick from list_webhooks results.",
    "x-enum-from": "render.list_webhooks",
    "x-enum-value-path": "$.webhooks[*].id",
    "x-enum-label-path": "$.webhooks[*].name",
}

_REGISTRY_CREDENTIAL_REF = {
    "type": "string",
    "description": "Registry credential ID (starts with rgc-). Pick from list_registry_credentials.",
    "x-enum-from": "render.list_registry_credentials",
    "x-enum-value-path": "$.registry_credentials[*].id",
    "x-enum-label-path": "$.registry_credentials[*].name",
}

_BLUEPRINT_REF = {
    "type": "string",
    "description": "Blueprint ID (starts with exs-). Pick from list_blueprints results.",
    "x-enum-from": "render.list_blueprints",
    "x-enum-value-path": "$.blueprints[*].id",
    "x-enum-label-path": "$.blueprints[*].name",
}

_MAINTENANCE_REF = {
    "type": "string",
    "description": "Maintenance run ID (starts with mrn-). Pick from list_maintenance results.",
    "x-enum-from": "render.list_maintenance",
    "x-enum-value-path": "$.maintenance_runs[*].id",
    "x-enum-label-path": "$.maintenance_runs[*].type",
}

_BUILD_SOURCE_REF = {
    "type": "string",
    "description": "Build source ID. Pick from list_build_sources results.",
    "x-enum-from": "render.list_build_sources",
    "x-enum-value-path": "$.build_sources[*].id",
    "x-enum-label-path": "$.build_sources[*].name",
}

_WORKFLOW_REF = {
    "type": "string",
    "description": "Workflow ID. Pick from list_workflows results.",
    "x-enum-from": "render.list_workflows",
    "x-enum-value-path": "$.workflows[*].id",
    "x-enum-label-path": "$.workflows[*].name",
}

_WORKFLOW_VERSION_REF = {
    "type": "string",
    "description": "Workflow version ID. Pick from list_workflow_versions results.",
    "x-enum-from": "render.list_workflow_versions",
    "x-enum-value-path": "$.workflow_versions[*].id",
    "x-enum-label-path": "$.workflow_versions[*].name",
}

_TASK_RUN_REF = {
    "type": "string",
    "description": "Task run ID (starts with trn-). Pick from list_task_runs results.",
    "x-enum-from": "render.list_task_runs",
    "x-enum-value-path": "$.task_runs[*].id",
    "x-enum-label-path": "$.task_runs[*].id",
}

_REGION = {
    "type": "string",
    "enum": ["frankfurt", "oregon", "ohio", "singapore", "virginia"],
    "description": "Region to run in.",
}

_RUNTIME = {
    "type": "string",
    "enum": ["docker", "elixir", "go", "node", "python", "ruby", "rust"],
    "description": "Build runtime.",
}

_ENV_VAR_ITEMS = {
    "type": "object",
    "required": ["key"],
    "properties": {
        "key": {"type": "string", "description": "Env var name."},
        "value": {"type": "string", "description": "Env var value."},
        "generateValue": {
            "type": "boolean",
            "description": "Set true instead of value to have Render generate one.",
        },
    },
}

_SECRET_FILE_ITEMS = {
    "type": "object",
    "required": ["name", "content"],
    "properties": {
        "name": {"type": "string", "description": "Secret file name."},
        "content": {"type": "string", "description": "Full file contents."},
    },
}

_BUILD_FILTER = {
    "type": "object",
    "description": "Glob paths that do or do not trigger a build on push.",
    "properties": {
        "paths": {
            "type": "array",
            "description": "Only build when files matching these globs change.",
            "items": {"type": "string"},
        },
        "ignoredPaths": {
            "type": "array",
            "description": "Never build when only files matching these globs change.",
            "items": {"type": "string"},
        },
    },
}

_GIT_SOURCE_PROPS = {
    "repoUrl": {"type": "string", "description": "Git repository URL to build from."},
    "branch": {"type": "string", "description": "Branch to build."},
    "runtime": _RUNTIME,
    "region": _REGION,
    "rootDir": {"type": "string", "description": "Repo subdirectory to build in."},
    "buildCommand": {
        "type": "string",
        "description": "Command that builds the source (non-docker runtimes).",
    },
    "dockerfilePath": {
        "type": "string",
        "description": "Path to the Dockerfile (docker runtime).",
    },
    "dockerContext": {
        "type": "string",
        "description": "Docker build context directory (docker runtime).",
    },
    "registryCredentialId": {
        "type": "string",
        "description": "Registry credential for private base images. Get IDs from list_registry_credentials.",
    },
    "buildFilter": _BUILD_FILTER,
}

_ENV_VAR_KEY_PARAM = {
    "type": "string",
    "description": "Env var name. Pick from list_build_source_env_vars results.",
    "x-enum-from": "render.list_build_source_env_vars",
    "x-enum-from-args": {"build_source_id": "$param:build_source_id"},
    "x-enum-depends-on": ["build_source_id"],
    "x-enum-value-path": "$.env_vars[*].key",
    "x-enum-label-path": "$.env_vars[*].key",
}

_SECRET_FILE_NAME_PARAM = {
    "type": "string",
    "description": "Secret file name. Pick from list_build_source_secret_files results.",
    "x-enum-from": "render.list_build_source_secret_files",
    "x-enum-from-args": {"build_source_id": "$param:build_source_id"},
    "x-enum-depends-on": ["build_source_id"],
    "x-enum-value-path": "$.secret_files[*].name",
    "x-enum-label-path": "$.secret_files[*].name",
}

_WORKFLOW_IDS = {
    "type": "array",
    "description": "Limit to these workflows. Get IDs from list_workflows.",
    "items": {"type": "string"},
}

_WORKFLOW_VERSION_IDS = {
    "type": "array",
    "description": "Limit to these workflow versions. Get IDs from list_workflow_versions.",
    "items": {"type": "string"},
}

_TASK_SLUGS = {
    "type": "array",
    "description": "Limit to these task slugs (workflow-slug/task-name). Get them from list_tasks.",
    "items": {"type": "string"},
}

_AUTO_DEPLOY_TRIGGER = {
    "type": "string",
    "enum": ["commit", "off", "checksPass"],
    "description": "Deploy on every commit, only after CI checks pass, or never.",
}


_PLANS = [
    "starter",
    "starter_plus",
    "standard",
    "standard_plus",
    "pro",
    "pro_plus",
    "pro_max",
    "pro_ultra",
    "free",
    "custom",
    "starter_legacy",
    "standard_legacy",
    "standard_plus_legacy",
    "pro_legacy",
    "pro_plus_legacy",
    "0.5c-512mb",
    "1c-2g",
    "2c-4g",
    "2c-8g",
    "2c-16g",
    "4c-8g",
    "4c-16g",
    "4c-32g",
    "8c-16g",
    "8c-32g",
    "8c-64g",
    "12c-24g",
    "12c-48g",
    "12c-96g",
]


CAPABILITIES = [
    # ---- services ----------------------------------------------------------
    {
        "capability_id": "render.list_services",
        "provider": "render",
        "description": "List services in the workspaces the API key can access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {"type": "string", "description": "Filter by service name."},
                "type": {
                    "type": "string",
                    "enum": [
                        "static_site",
                        "web_service",
                        "private_service",
                        "background_worker",
                        "cron_job",
                    ],
                    "description": "Filter by service type.",
                },
                "env": {
                    "type": "string",
                    "description": "Filter by runtime (e.g. docker, node, python, image).",
                },
                "region": {
                    "type": "string",
                    "description": "Filter by region (e.g. oregon, frankfurt, singapore).",
                },
                "suspended": {
                    "type": "string",
                    "enum": ["suspended", "not_suspended"],
                    "description": "Filter by suspension state.",
                },
                "ownerId": {
                    "type": "string",
                    "description": "Limit to one workspace. Get IDs from list_owners.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_service",
        "provider": "render",
        "description": "Fetch a single service by ID.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_service",
        "provider": "render",
        "description": "Create a new service from a structured spec.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["spec"],
            "properties": {
                "spec": {
                    "type": "object",
                    "description": "Service body per Render's create-service schema (type, name, ownerId, serviceDetails, repo, etc.). See Render API docs.",
                }
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_service",
        "provider": "render",
        "description": "Update a service's settings (name, build/start commands, plan, etc.).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "updates"],
            "properties": {
                "service_id": _SERVICE_REF,
                "updates": {
                    "type": "object",
                    "description": "Fields to change per Render's update-service schema.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_service",
        "provider": "render",
        "description": "Permanently delete a service and its attached resources.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.restart_service",
        "provider": "render",
        "description": "Restart all instances of a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.suspend_service",
        "provider": "render",
        "description": "Suspend a service, stopping its instances until resumed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.resume_service",
        "provider": "render",
        "description": "Resume a previously suspended service.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.scale_service",
        "provider": "render",
        "description": "Set the number of running instances for a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "num_instances"],
            "properties": {
                "service_id": _SERVICE_REF,
                "num_instances": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Target instance count. Zero stops the service.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- deploys -----------------------------------------------------------
    {
        "capability_id": "render.list_deploys",
        "provider": "render",
        "description": "List deploys for a service, newest first.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_deploy",
        "provider": "render",
        "description": "Fetch one deploy's status and detail. Poll until status is live or failed.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "deploy_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID (starts with dep-). Pick from list_deploys results.",
                    "x-enum-from": "render.list_deploys",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.deploys[*].id",
                    "x-enum-label-path": "$.deploys[*].commit.message",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.trigger_deploy",
        "provider": "render",
        "description": "Start a new deploy for a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "clearCache": {
                    "type": "string",
                    "enum": ["clear", "do_not_clear"],
                    "description": "Whether to clear the build cache before deploying.",
                },
                "commitId": {
                    "type": "string",
                    "description": "Git commit SHA to deploy. Omit to deploy the latest commit.",
                },
                "imageUrl": {
                    "type": "string",
                    "description": "For image-backed services, the container image URL to deploy.",
                },
                "buildId": {
                    "type": "string",
                    "description": "Build to deploy, from list_builds. Not combinable with commitId or imageUrl.",
                },
                "deployMode": {
                    "type": "string",
                    "enum": ["deploy_only", "build_and_deploy"],
                    "description": "deploy_only redeploys the last build without rebuilding.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.cancel_deploy",
        "provider": "render",
        "description": "Cancel an in-progress deploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "deploy_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID to cancel. Pick from list_deploys results.",
                    "x-enum-from": "render.list_deploys",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.deploys[*].id",
                    "x-enum-label-path": "$.deploys[*].commit.message",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.rollback_deploy",
        "provider": "render",
        "description": "Roll a service back to a prior deploy. Creates a new deploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "deploy_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "deploy_id": {
                    "type": "string",
                    "description": "Deploy ID to roll back to. Pick from list_deploys results.",
                    "x-enum-from": "render.list_deploys",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.deploys[*].id",
                    "x-enum-label-path": "$.deploys[*].commit.message",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- env vars / secret files -------------------------------------------
    {
        "capability_id": "render.list_env_vars",
        "provider": "render",
        "description": "List a service's env var keys. Values are masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_env_vars",
        "provider": "render",
        "description": "Replace a service's full env var set. Omitted keys are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "env_vars"],
            "properties": {
                "service_id": _SERVICE_REF,
                "env_vars": {
                    "type": "array",
                    "description": "Full list of env vars. Each item is {key, value}.",
                    "items": {
                        "type": "object",
                        "required": ["key"],
                        "properties": {
                            "key": {"type": "string"},
                            "value": {"type": "string"},
                            "generateValue": {
                                "type": "boolean",
                                "description": "Set true instead of value to have Render generate one.",
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_secret_files",
        "provider": "render",
        "description": "List a service's secret file names. File contents are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    # ---- env groups --------------------------------------------------------
    {
        "capability_id": "render.list_env_groups",
        "provider": "render",
        "description": "List environment groups in the accessible workspaces.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": {
                    "type": "string",
                    "description": "Limit to one workspace. Get IDs from list_owners.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_env_group",
        "provider": "render",
        "description": "Fetch one env group. Var values are masked and secret file contents dropped.",
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id"],
            "properties": {"env_group_id": _ENV_GROUP_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_env_group",
        "provider": "render",
        "description": "Create an environment group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string", "description": "Name for the new group."},
                "ownerId": {
                    "type": "string",
                    "description": "Owning workspace ID. Get IDs from list_owners.",
                },
                "envVars": {
                    "type": "array",
                    "description": "Initial env vars, each {key, value}.",
                    "items": {"type": "object"},
                },
                "secretFiles": {
                    "type": "array",
                    "description": "Initial secret files, each {name, content}.",
                    "items": {"type": "object"},
                },
                "serviceIds": {
                    "type": "array",
                    "description": "Service IDs to link to this group on creation.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_env_group",
        "provider": "render",
        "description": "Update an env group's name or members.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "updates"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "updates": {
                    "type": "object",
                    "description": "Fields to change (e.g. name).",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_env_group",
        "provider": "render",
        "description": "Delete an env group. Linked services lose its vars on next deploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id"],
            "properties": {"env_group_id": _ENV_GROUP_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.link_env_group",
        "provider": "render",
        "description": "Link an env group to a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "service_id"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "service_id": _SERVICE_REF,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.unlink_env_group",
        "provider": "render",
        "description": "Unlink an env group from a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "service_id"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "service_id": _SERVICE_REF,
            },
        },
        "required_scopes": ["write"],
    },
    # ---- custom domains ----------------------------------------------------
    {
        "capability_id": "render.list_custom_domains",
        "provider": "render",
        "description": "List custom domains attached to a service.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.add_custom_domain",
        "provider": "render",
        "description": "Attach a custom domain to a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "name"],
            "properties": {
                "service_id": _SERVICE_REF,
                "name": {
                    "type": "string",
                    "description": "Domain to attach (e.g. www.example.com). Configure DNS at your registrar after.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_custom_domain",
        "provider": "render",
        "description": "Fetch one custom domain's verification status.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "domain_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "domain_id": {
                    "type": "string",
                    "description": "Custom domain ID. Pick from list_custom_domains results.",
                    "x-enum-from": "render.list_custom_domains",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.custom_domains[*].id",
                    "x-enum-label-path": "$.custom_domains[*].name",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.delete_custom_domain",
        "provider": "render",
        "description": "Detach a custom domain from a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "domain_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "domain_id": {
                    "type": "string",
                    "description": "Custom domain ID. Pick from list_custom_domains results.",
                    "x-enum-from": "render.list_custom_domains",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.custom_domains[*].id",
                    "x-enum-label-path": "$.custom_domains[*].name",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.verify_custom_domain",
        "provider": "render",
        "description": "Ask Render to re-check DNS for a custom domain.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "domain_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "domain_id": {
                    "type": "string",
                    "description": "Custom domain ID. Pick from list_custom_domains results.",
                    "x-enum-from": "render.list_custom_domains",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.custom_domains[*].id",
                    "x-enum-label-path": "$.custom_domains[*].name",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- jobs --------------------------------------------------------------
    {
        "capability_id": "render.run_job",
        "provider": "render",
        "description": "Run a one-off command in a fresh instance of a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "startCommand"],
            "properties": {
                "service_id": _SERVICE_REF,
                "startCommand": {
                    "type": "string",
                    "description": "Command to run (e.g. 'python manage.py migrate').",
                },
                "planId": {
                    "type": "string",
                    "description": "Optional instance plan ID to run the job on.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_jobs",
        "provider": "render",
        "description": "List one-off jobs for a service.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_job",
        "provider": "render",
        "description": "Fetch one job's status.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "job_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "job_id": {
                    "type": "string",
                    "description": "Job ID. Pick from list_jobs results.",
                    "x-enum-from": "render.list_jobs",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.jobs[*].id",
                    "x-enum-label-path": "$.jobs[*].startCommand",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.cancel_job",
        "provider": "render",
        "description": "Cancel a running one-off job.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "job_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "job_id": {
                    "type": "string",
                    "description": "Job ID. Pick from list_jobs results.",
                    "x-enum-from": "render.list_jobs",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.jobs[*].id",
                    "x-enum-label-path": "$.jobs[*].startCommand",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- postgres ----------------------------------------------------------
    {
        "capability_id": "render.list_postgres",
        "provider": "render",
        "description": "List managed Postgres instances.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {"type": "string", "description": "Filter by name."},
                "ownerId": {
                    "type": "string",
                    "description": "Limit to one workspace. Get IDs from list_owners.",
                },
                "suspended": {
                    "type": "string",
                    "enum": ["suspended", "not_suspended"],
                    "description": "Filter by suspension state.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_postgres",
        "provider": "render",
        "description": "Fetch one Postgres instance's metadata.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_postgres",
        "provider": "render",
        "description": "Provision a new Postgres instance from a structured spec.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["spec"],
            "properties": {
                "spec": {
                    "type": "object",
                    "description": "Postgres body per Render's create schema (name, ownerId, plan, region, version, etc.).",
                }
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_postgres",
        "provider": "render",
        "description": "Update a Postgres instance (name, plan, allowed IPs, etc.).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id", "updates"],
            "properties": {
                "postgres_id": _POSTGRES_REF,
                "updates": {
                    "type": "object",
                    "description": "Fields to change per Render's update schema.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_postgres",
        "provider": "render",
        "description": "Permanently delete a Postgres instance. All data is lost.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.restart_postgres",
        "provider": "render",
        "description": "Restart a Postgres instance. Brief downtime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.suspend_postgres",
        "provider": "render",
        "description": "Suspend a Postgres instance until resumed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.resume_postgres",
        "provider": "render",
        "description": "Resume a suspended Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_postgres_connection",
        "provider": "render",
        "description": "Fetch Postgres connection info. Connection strings and password are masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    # ---- key-value ---------------------------------------------------------
    {
        "capability_id": "render.list_key_value",
        "provider": "render",
        "description": "List Key Value (Redis) instances.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {"type": "string", "description": "Filter by name."},
                "ownerId": {
                    "type": "string",
                    "description": "Limit to one workspace. Get IDs from list_owners.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_key_value",
        "provider": "render",
        "description": "Fetch one Key Value instance's metadata.",
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id"],
            "properties": {"key_value_id": _KEY_VALUE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_key_value",
        "provider": "render",
        "description": "Provision a new Key Value instance from a structured spec.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["spec"],
            "properties": {
                "spec": {
                    "type": "object",
                    "description": "Key Value body per Render's create schema (name, ownerId, plan, region, maxmemoryPolicy, etc.).",
                }
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_key_value",
        "provider": "render",
        "description": "Update a Key Value instance (name, plan, eviction policy, etc.).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id", "updates"],
            "properties": {
                "key_value_id": _KEY_VALUE_REF,
                "updates": {
                    "type": "object",
                    "description": "Fields to change per Render's update schema.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_key_value",
        "provider": "render",
        "description": "Permanently delete a Key Value instance. All data is lost.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id"],
            "properties": {"key_value_id": _KEY_VALUE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.suspend_key_value",
        "provider": "render",
        "description": "Suspend a Key Value instance until resumed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id"],
            "properties": {"key_value_id": _KEY_VALUE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.resume_key_value",
        "provider": "render",
        "description": "Resume a suspended Key Value instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id"],
            "properties": {"key_value_id": _KEY_VALUE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_key_value_connection",
        "provider": "render",
        "description": "Fetch Key Value connection info. Connection string is masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["key_value_id"],
            "properties": {"key_value_id": _KEY_VALUE_REF},
        },
        "required_scopes": ["read"],
    },
    # ---- disks -------------------------------------------------------------
    {
        "capability_id": "render.list_disks",
        "provider": "render",
        "description": "List persistent disks.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "serviceId": {
                    "type": "string",
                    "description": "Filter to disks on one service. Get IDs from list_services.",
                },
                "ownerId": {
                    "type": "string",
                    "description": "Limit to one workspace. Get IDs from list_owners.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_disk",
        "provider": "render",
        "description": "Fetch one persistent disk's metadata.",
        "parameter_schema": {
            "type": "object",
            "required": ["disk_id"],
            "properties": {"disk_id": _DISK_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.add_disk",
        "provider": "render",
        "description": "Attach a persistent disk to a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["serviceId", "name", "mountPath"],
            "properties": {
                "serviceId": {
                    "type": "string",
                    "description": "Service to attach the disk to. Get IDs from list_services.",
                },
                "name": {"type": "string", "description": "Disk name."},
                "mountPath": {
                    "type": "string",
                    "description": "Absolute path to mount the disk at (e.g. /var/data).",
                },
                "sizeGB": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Disk size in GB (default 1).",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_disk",
        "provider": "render",
        "description": "Rename or grow a persistent disk. Disks cannot shrink.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["disk_id"],
            "properties": {
                "disk_id": _DISK_REF,
                "name": {"type": "string", "description": "New disk name."},
                "sizeGB": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "New size in GB. Must be larger than current.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_disk",
        "provider": "render",
        "description": "Delete a persistent disk. Its data is lost.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["disk_id"],
            "properties": {"disk_id": _DISK_REF},
        },
        "required_scopes": ["write"],
    },
    # ---- logs --------------------------------------------------------------
    {
        "capability_id": "render.fetch_logs",
        "provider": "render",
        "description": "Query recent logs for a workspace, filtered by resource and time.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id", "resource"],
            "properties": {
                "owner_id": {
                    "type": "string",
                    "description": "Workspace ID to read logs for. Get IDs from list_owners.",
                },
                "resource": {
                    "type": "array",
                    "description": "Resource IDs to read logs for (e.g. service IDs). Get IDs from list_services.",
                    "items": {"type": "string"},
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "text": {
                    "type": "array",
                    "description": "Substrings to match in log lines.",
                    "items": {"type": "string"},
                },
                "level": {
                    "type": "array",
                    "description": "Log levels to include (e.g. info, warning, error).",
                    "items": {"type": "string"},
                },
                "type": {
                    "type": "array",
                    "description": "Log types to include (e.g. app, request, build).",
                    "items": {"type": "string"},
                },
                "direction": {
                    "type": "string",
                    "enum": ["forward", "backward"],
                    "description": "Read order. backward returns newest first.",
                },
                "instance": {
                    "type": "array",
                    "description": "Only logs from these instances. Get IDs from list_instances.",
                    "items": {"type": "string"},
                },
                "host": {
                    "type": "array",
                    "description": "Only request logs for these hosts.",
                    "items": {"type": "string"},
                },
                "statusCode": {
                    "type": "array",
                    "description": "Only request logs with these HTTP status codes.",
                    "items": {"type": "string"},
                },
                "method": {
                    "type": "array",
                    "description": "Only request logs with these HTTP methods.",
                    "items": {"type": "string"},
                },
                "path": {
                    "type": "array",
                    "description": "Only request logs for these paths.",
                    "items": {"type": "string"},
                },
                "task": {
                    "type": "array",
                    "description": "Only logs from these workflow tasks.",
                    "items": {"type": "string"},
                },
                "taskRun": {
                    "type": "array",
                    "description": "Only logs from these workflow task runs.",
                    "items": {"type": "string"},
                },
                "sandbox": {
                    "type": "array",
                    "description": "Only logs from these sandbox IDs.",
                    "items": {"type": "string"},
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max log lines to return (default 20).",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # ---- metrics -----------------------------------------------------------
    {
        "capability_id": "render.get_metrics",
        "provider": "render",
        "description": "Fetch a time series of one metric for one or more resources.",
        "parameter_schema": {
            "type": "object",
            "required": ["metric"],
            "properties": {
                "metric": {
                    "type": "string",
                    "enum": [
                        "cpu",
                        "cpu-limit",
                        "cpu-target",
                        "memory",
                        "memory-limit",
                        "memory-target",
                        "bandwidth",
                        "http-requests",
                        "http-latency",
                        "instance-count",
                        "active-connections",
                        "disk-usage",
                        "disk-capacity",
                        "replication-lag",
                        "bandwidth-sources",
                        "task-runs-queued",
                        "task-runs-completed",
                    ],
                    "description": "Which metric to fetch.",
                },
                "resource": {
                    "type": "array",
                    "description": "Resource IDs to report on. Required unless service is set. Get IDs from list_services.",
                    "items": {"type": "string"},
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339.",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "resolutionSeconds": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Sample resolution in seconds.",
                },
                "aggregateBy": {
                    "type": "string",
                    "description": "Aggregation dimension where the metric supports it.",
                },
                "aggregationMethod": {
                    "type": "string",
                    "enum": ["AVG", "MAX", "MIN"],
                    "description": "For cpu and memory, how to combine samples.",
                },
                "service": {
                    "type": "string",
                    "description": "Service ID to report on. Get IDs from list_services.",
                },
                "instance": {
                    "type": "string",
                    "description": "Only this instance. Get IDs from list_instances.",
                },
                "host": {
                    "type": "string",
                    "description": "For HTTP metrics, only this host.",
                },
                "path": {
                    "type": "string",
                    "description": "For HTTP metrics, only this request path.",
                },
                "quantile": {
                    "type": "number",
                    "description": "For http-latency, the quantile to report (e.g. 0.95).",
                },
                "state": {
                    "type": "string",
                    "enum": ["succeeded", "failed"],
                    "description": "For task-runs-completed, only runs in this state.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # ---- owners ------------------------------------------------------------
    {
        "capability_id": "render.list_owners",
        "provider": "render",
        "description": "List workspaces (owners) the API key can access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {"type": "string", "description": "Filter by workspace name."},
                "email": {
                    "type": "string",
                    "description": "Filter by member email.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # ---- service extras ----------------------------------------------
    {
        "capability_id": "render.list_instances",
        "provider": "render",
        "description": "List the running instances of a service.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_service_events",
        "provider": "render",
        "description": "List a service's events (deploys, builds, restarts), newest first.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "type": {
                    "type": "array",
                    "description": "Event types to include (e.g. deploy_ended, server_failed).",
                    "items": {"type": "string"},
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_event",
        "provider": "render",
        "description": "Fetch one service event by ID.",
        "parameter_schema": {
            "type": "object",
            "required": ["event_id"],
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "Event ID (starts with evt-). Get IDs from list_service_events.",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_outbound_ips",
        "provider": "render",
        "description": "Fetch the outbound IP addresses a service uses.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.purge_cache",
        "provider": "render",
        "description": "Purge the edge cache of a web service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.preview_service",
        "provider": "render",
        "description": "Create a preview instance of an image-backed service from another image.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "imagePath"],
            "properties": {
                "service_id": _SERVICE_REF,
                "imagePath": {
                    "type": "string",
                    "description": "Image to run in the preview (e.g. docker.io/org/app:tag).",
                },
                "name": {
                    "type": "string",
                    "description": "Name for the preview service. Defaults to a generated name.",
                },
                "plan": {
                    "type": "string",
                    "enum": _PLANS,
                    "description": "Instance plan for the preview. Defaults to the base service's plan.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_autoscaling",
        "provider": "render",
        "description": "Set the autoscaling config of a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "enabled", "min", "max", "criteria"],
            "properties": {
                "service_id": _SERVICE_REF,
                "enabled": {
                    "type": "boolean",
                    "description": "Whether autoscaling is on.",
                },
                "min": {
                    "type": "integer",
                    "description": "Minimum instance count.",
                    "minimum": 1,
                },
                "max": {
                    "type": "integer",
                    "description": "Maximum instance count.",
                    "minimum": 1,
                },
                "criteria": {
                    "type": "object",
                    "description": "Scaling targets: {cpu: {enabled, percentage}, memory: {enabled, percentage}}.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_autoscaling",
        "provider": "render",
        "description": "Remove a service's autoscaling config.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.run_cron_job",
        "provider": "render",
        "description": "Trigger an immediate run of a cron job service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.cancel_cron_job_run",
        "provider": "render",
        "description": "Cancel the active run of a cron job service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["write"],
    },
    # ---- single env vars / secret files ------------------------------
    {
        "capability_id": "render.get_env_var",
        "provider": "render",
        "description": "Fetch one env var on a service. The value is masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "key"],
            "properties": {
                "service_id": _SERVICE_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name. Pick from list_env_vars results.",
                    "x-enum-from": "render.list_env_vars",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.env_vars[*].key",
                    "x-enum-label-path": "$.env_vars[*].key",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_env_var",
        "provider": "render",
        "description": "Add or update one env var on a service. Takes effect on next deploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "key"],
            "properties": {
                "service_id": _SERVICE_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name to add or update (e.g. DATABASE_URL).",
                },
                "value": {
                    "type": "string",
                    "description": "New value for the variable.",
                },
                "generateValue": {
                    "type": "boolean",
                    "description": "Set true to have Render generate a random value instead.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_env_var",
        "provider": "render",
        "description": "Remove one env var from a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "key"],
            "properties": {
                "service_id": _SERVICE_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name. Pick from list_env_vars results.",
                    "x-enum-from": "render.list_env_vars",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.env_vars[*].key",
                    "x-enum-label-path": "$.env_vars[*].key",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_secret_file",
        "provider": "render",
        "description": "Fetch one secret file's metadata. Contents are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "name"],
            "properties": {
                "service_id": _SERVICE_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name. Pick from list_secret_files results.",
                    "x-enum-from": "render.list_secret_files",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.secret_files[*].name",
                    "x-enum-label-path": "$.secret_files[*].name",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_secret_file",
        "provider": "render",
        "description": "Add or update one secret file on a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "name", "content"],
            "properties": {
                "service_id": _SERVICE_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name to add or update (e.g. cert.pem).",
                },
                "content": {
                    "type": "string",
                    "description": "Full file contents to store.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_secret_file",
        "provider": "render",
        "description": "Remove one secret file from a service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "name"],
            "properties": {
                "service_id": _SERVICE_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name. Pick from list_secret_files results.",
                    "x-enum-from": "render.list_secret_files",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.secret_files[*].name",
                    "x-enum-label-path": "$.secret_files[*].name",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_secret_files",
        "provider": "render",
        "description": "Replace a service's full secret file set. Omitted files are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "secret_files"],
            "properties": {
                "service_id": _SERVICE_REF,
                "secret_files": {
                    "type": "array",
                    "description": "Full list of secret files. Each item is {name, content}.",
                    "items": {
                        "type": "object",
                        "required": ["name", "content"],
                        "properties": {
                            "name": {"type": "string"},
                            "content": {"type": "string"},
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_env_group_env_var",
        "provider": "render",
        "description": "Fetch one env var in an env group. The value is masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "key"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name in the group. See get_env_group results.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_env_group_env_var",
        "provider": "render",
        "description": "Add or update one env var in an env group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "key"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name to add or update (e.g. API_URL).",
                },
                "value": {
                    "type": "string",
                    "description": "New value for the variable.",
                },
                "generateValue": {
                    "type": "boolean",
                    "description": "Set true to have Render generate a random value instead.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_env_group_env_var",
        "provider": "render",
        "description": "Remove one env var from an env group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "key"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name in the group. See get_env_group results.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_env_group_secret_file",
        "provider": "render",
        "description": "Fetch one secret file in an env group. Contents are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "name"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name in the group. See get_env_group results.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_env_group_secret_file",
        "provider": "render",
        "description": "Add or update one secret file in an env group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "name", "content"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name to add or update (e.g. cert.pem).",
                },
                "content": {
                    "type": "string",
                    "description": "Full file contents to store.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_env_group_secret_file",
        "provider": "render",
        "description": "Remove one secret file from an env group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["env_group_id", "name"],
            "properties": {
                "env_group_id": _ENV_GROUP_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name in the group. See get_env_group results.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- header and route rules --------------------------------------
    {
        "capability_id": "render.list_headers",
        "provider": "render",
        "description": "List HTTP response header rules on a static site.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "path": {
                    "type": "array",
                    "description": "Only rules for these request paths.",
                    "items": {"type": "string"},
                },
                "name": {
                    "type": "array",
                    "description": "Only rules setting these header names.",
                    "items": {"type": "string"},
                },
                "value": {
                    "type": "array",
                    "description": "Only rules with these header values.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.add_header",
        "provider": "render",
        "description": "Add an HTTP response header rule to a static site.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "path", "name", "value"],
            "properties": {
                "service_id": _SERVICE_REF,
                "path": {
                    "type": "string",
                    "description": "Request path pattern the rule applies to (e.g. /*).",
                },
                "name": {
                    "type": "string",
                    "description": "Header name to set (e.g. Cache-Control).",
                },
                "value": {"type": "string", "description": "Header value to set."},
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.replace_headers",
        "provider": "render",
        "description": "Replace all header rules on a static site. Omitted rules are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "headers"],
            "properties": {
                "service_id": _SERVICE_REF,
                "headers": {
                    "type": "array",
                    "description": "Full list of header rules. Each item is {path, name, value}.",
                    "items": {
                        "type": "object",
                        "required": ["path", "name", "value"],
                        "properties": {
                            "path": {"type": "string"},
                            "name": {"type": "string"},
                            "value": {"type": "string"},
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_header",
        "provider": "render",
        "description": "Delete one header rule from a static site.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "header_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "header_id": {
                    "type": "string",
                    "description": "Header rule ID. Pick from list_headers results.",
                    "x-enum-from": "render.list_headers",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.headers[*].id",
                    "x-enum-label-path": "$.headers[*].name",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_routes",
        "provider": "render",
        "description": "List redirect and rewrite rules on a static site.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "type": {
                    "type": "array",
                    "description": "Only rules of these types.",
                    "items": {"type": "string", "enum": ["redirect", "rewrite"]},
                },
                "source": {
                    "type": "array",
                    "description": "Only rules with these source paths.",
                    "items": {"type": "string"},
                },
                "destination": {
                    "type": "array",
                    "description": "Only rules with these destinations.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.add_route",
        "provider": "render",
        "description": "Add a redirect or rewrite rule to a static site.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "type", "source", "destination"],
            "properties": {
                "service_id": _SERVICE_REF,
                "type": {
                    "type": "string",
                    "enum": ["redirect", "rewrite"],
                    "description": "Whether the rule redirects or rewrites.",
                },
                "source": {
                    "type": "string",
                    "description": "Source path pattern (e.g. /old/*).",
                },
                "destination": {
                    "type": "string",
                    "description": "Destination path or URL (e.g. /new/:splat).",
                },
                "priority": {
                    "type": "integer",
                    "description": "Rule priority. Lower numbers match first.",
                    "minimum": 0,
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.replace_routes",
        "provider": "render",
        "description": "Replace all redirect and rewrite rules on a static site.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "routes"],
            "properties": {
                "service_id": _SERVICE_REF,
                "routes": {
                    "type": "array",
                    "description": "Full ordered list of rules. Each item is {type, source, destination}.",
                    "items": {
                        "type": "object",
                        "required": ["type", "source", "destination"],
                        "properties": {
                            "type": {"type": "string", "enum": ["redirect", "rewrite"]},
                            "source": {"type": "string"},
                            "destination": {"type": "string"},
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_route_priority",
        "provider": "render",
        "description": "Change the priority of one redirect or rewrite rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "route_id", "priority"],
            "properties": {
                "service_id": _SERVICE_REF,
                "route_id": {
                    "type": "string",
                    "description": "Route rule ID. Pick from list_routes results.",
                    "x-enum-from": "render.list_routes",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.routes[*].id",
                    "x-enum-label-path": "$.routes[*].source",
                },
                "priority": {
                    "type": "integer",
                    "description": "New priority. Lower numbers match first.",
                    "minimum": 0,
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_route",
        "provider": "render",
        "description": "Delete one redirect or rewrite rule from a static site.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id", "route_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "route_id": {
                    "type": "string",
                    "description": "Route rule ID. Pick from list_routes results.",
                    "x-enum-from": "render.list_routes",
                    "x-enum-from-args": {"service_id": "$param:service_id"},
                    "x-enum-depends-on": ["service_id"],
                    "x-enum-value-path": "$.routes[*].id",
                    "x-enum-label-path": "$.routes[*].source",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- postgres extras ---------------------------------------------
    {
        "capability_id": "render.list_postgres_users",
        "provider": "render",
        "description": "List database users on a Postgres instance. Passwords are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_postgres_user",
        "provider": "render",
        "description": "Create a database user on a Postgres instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id", "username"],
            "properties": {
                "postgres_id": _POSTGRES_REF,
                "username": {
                    "type": "string",
                    "description": "Username for the new database user.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_postgres_user",
        "provider": "render",
        "description": "Delete a database user from a Postgres instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id", "username"],
            "properties": {
                "postgres_id": _POSTGRES_REF,
                "username": {
                    "type": "string",
                    "description": "Database username. Pick from list_postgres_users results.",
                    "x-enum-from": "render.list_postgres_users",
                    "x-enum-from-args": {"postgres_id": "$param:postgres_id"},
                    "x-enum-depends-on": ["postgres_id"],
                    "x-enum-value-path": "$.users[*].username",
                    "x-enum-label-path": "$.users[*].username",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_postgres_exports",
        "provider": "render",
        "description": "List logical backups of a Postgres instance. Download URLs are masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_postgres_export",
        "provider": "render",
        "description": "Start a logical backup of a Postgres instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.failover_postgres",
        "provider": "render",
        "description": "Fail a high-availability Postgres instance over to its standby.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_postgres_recovery",
        "provider": "render",
        "description": "Fetch point-in-time recovery availability for a Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.recover_postgres",
        "provider": "render",
        "description": "Restore a Postgres instance to a point in time as a new instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id", "restoreTime"],
            "properties": {
                "postgres_id": _POSTGRES_REF,
                "restoreTime": {
                    "type": "string",
                    "description": "Point in time to restore to, RFC3339. See get_postgres_recovery for the range.",
                },
                "restoreName": {
                    "type": "string",
                    "description": "Name for the restored instance.",
                },
                "plan": {
                    "type": "string",
                    "description": "Plan for the restored instance (e.g. basic_1gb). Defaults to the source plan.",
                },
                "environmentId": {
                    "type": "string",
                    "description": "Environment to place the restored instance in. Get IDs from list_environments.",
                },
                "datadogApiKey": {
                    "type": "string",
                    "description": "Datadog API key to attach to the restored instance, if you use Datadog.",
                },
                "datadogSite": {
                    "type": "string",
                    "description": "Datadog site for the key above (e.g. US1, EU1).",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_postgres_processes",
        "provider": "render",
        "description": "List queries currently running on a Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_postgres_top_queries",
        "provider": "render",
        "description": "List the most expensive queries on a Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_postgres_sizes",
        "provider": "render",
        "description": "List database, table and index sizes on a Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_postgres_table_scans",
        "provider": "render",
        "description": "List sequential table scan counts on a Postgres instance.",
        "parameter_schema": {
            "type": "object",
            "required": ["postgres_id"],
            "properties": {"postgres_id": _POSTGRES_REF},
        },
        "required_scopes": ["read"],
    },
    # ---- disk snapshots ----------------------------------------------
    {
        "capability_id": "render.list_disk_snapshots",
        "provider": "render",
        "description": "List the snapshots available for a persistent disk.",
        "parameter_schema": {
            "type": "object",
            "required": ["disk_id"],
            "properties": {"disk_id": _DISK_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.restore_disk_snapshot",
        "provider": "render",
        "description": "Restore a persistent disk from a snapshot. Current data is replaced.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["disk_id", "snapshotKey"],
            "properties": {
                "disk_id": _DISK_REF,
                "snapshotKey": {
                    "type": "string",
                    "description": "Snapshot key. Pick from list_disk_snapshots results.",
                    "x-enum-from": "render.list_disk_snapshots",
                    "x-enum-from-args": {"disk_id": "$param:disk_id"},
                    "x-enum-depends-on": ["disk_id"],
                    "x-enum-value-path": "$.snapshots[*].snapshotKey",
                    "x-enum-label-path": "$.snapshots[*].createdAt",
                },
                "instanceId": {
                    "type": "string",
                    "description": "Instance the snapshot was taken from, if the service has several.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- projects / environments -------------------------------------
    {
        "capability_id": "render.list_projects",
        "provider": "render",
        "description": "List projects in the accessible workspaces.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {
                    "type": "array",
                    "description": "Only projects with these names.",
                    "items": {"type": "string"},
                },
                "ownerId": _OWNER_IDS,
                "createdBefore": {
                    "type": "string",
                    "description": "Only items created before this RFC3339 time.",
                },
                "createdAfter": {
                    "type": "string",
                    "description": "Only items created after this RFC3339 time.",
                },
                "updatedBefore": {
                    "type": "string",
                    "description": "Only items updated before this RFC3339 time.",
                },
                "updatedAfter": {
                    "type": "string",
                    "description": "Only items updated after this RFC3339 time.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_project",
        "provider": "render",
        "description": "Fetch one project by ID.",
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_project",
        "provider": "render",
        "description": "Create a project with one or more environments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "ownerId", "environments"],
            "properties": {
                "name": {"type": "string", "description": "Name for the new project."},
                "ownerId": _OWNER_REF,
                "environments": {
                    "type": "array",
                    "description": "Environments to create, each {name, protectedStatus, networkIsolationEnabled}.",
                    "items": {
                        "type": "object",
                        "required": ["name"],
                        "properties": {
                            "name": {"type": "string"},
                            "protectedStatus": {
                                "type": "string",
                                "enum": ["unprotected", "protected"],
                            },
                            "networkIsolationEnabled": {"type": "boolean"},
                            "ipAllowList": {
                                "type": "array",
                                "items": {"type": "object"},
                            },
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_project",
        "provider": "render",
        "description": "Rename a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id", "name"],
            "properties": {
                "project_id": _PROJECT_REF,
                "name": {"type": "string", "description": "New project name."},
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_project",
        "provider": "render",
        "description": "Delete a project. It must have no environments left.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {"project_id": _PROJECT_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_environments",
        "provider": "render",
        "description": "List environments in one or more projects.",
        "parameter_schema": {
            "type": "object",
            "required": ["projectId"],
            "properties": {
                "projectId": {
                    "type": "array",
                    "description": "Project IDs to list environments for. Get IDs from list_projects.",
                    "items": {"type": "string"},
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {
                    "type": "array",
                    "description": "Only environments with these names.",
                    "items": {"type": "string"},
                },
                "ownerId": _OWNER_IDS,
                "environmentId": {
                    "type": "array",
                    "description": "Only these environment IDs.",
                    "items": {"type": "string"},
                },
                "createdBefore": {
                    "type": "string",
                    "description": "Only items created before this RFC3339 time.",
                },
                "createdAfter": {
                    "type": "string",
                    "description": "Only items created after this RFC3339 time.",
                },
                "updatedBefore": {
                    "type": "string",
                    "description": "Only items updated before this RFC3339 time.",
                },
                "updatedAfter": {
                    "type": "string",
                    "description": "Only items updated after this RFC3339 time.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_environment",
        "provider": "render",
        "description": "Fetch one environment and the resources in it.",
        "parameter_schema": {
            "type": "object",
            "required": ["environment_id"],
            "properties": {
                "environment_id": {
                    "type": "string",
                    "description": "Environment ID (starts with evm-). Get IDs from list_environments.",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_environment",
        "provider": "render",
        "description": "Create an environment in a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "projectId"],
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for the new environment.",
                },
                "projectId": _PROJECT_REF,
                "protectedStatus": {
                    "type": "string",
                    "enum": ["unprotected", "protected"],
                    "description": "Whether only admins can change resources in the environment.",
                },
                "networkIsolationEnabled": {
                    "type": "boolean",
                    "description": "Block private network traffic from other environments.",
                },
                "ipAllowList": {
                    "type": "array",
                    "description": "IP allow list entries, each {cidrBlock, description}.",
                    "items": {"type": "object"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_environment",
        "provider": "render",
        "description": "Update an environment's name, protection or network settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["environment_id"],
            "properties": {
                "environment_id": {
                    "type": "string",
                    "description": "Environment ID (starts with evm-). Get IDs from list_environments.",
                },
                "name": {"type": "string", "description": "New environment name."},
                "protectedStatus": {
                    "type": "string",
                    "enum": ["unprotected", "protected"],
                    "description": "Whether only admins can change resources in the environment.",
                },
                "networkIsolationEnabled": {
                    "type": "boolean",
                    "description": "Block private network traffic from other environments.",
                },
                "ipAllowList": {
                    "type": "array",
                    "description": "IP allow list entries, each {cidrBlock, description}.",
                    "items": {"type": "object"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_environment",
        "provider": "render",
        "description": "Delete an environment. It must have no resources left.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["environment_id"],
            "properties": {
                "environment_id": {
                    "type": "string",
                    "description": "Environment ID (starts with evm-). Get IDs from list_environments.",
                }
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.add_environment_resources",
        "provider": "render",
        "description": "Move services, databases or env groups into an environment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["environment_id", "resourceIds"],
            "properties": {
                "environment_id": {
                    "type": "string",
                    "description": "Environment ID (starts with evm-). Get IDs from list_environments.",
                },
                "resourceIds": {
                    "type": "array",
                    "description": "Resource IDs to move in. Get IDs from list_services or list_postgres.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.remove_environment_resources",
        "provider": "render",
        "description": "Remove services, databases or env groups from an environment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["environment_id", "resourceIds"],
            "properties": {
                "environment_id": {
                    "type": "string",
                    "description": "Environment ID (starts with evm-). Get IDs from list_environments.",
                },
                "resourceIds": {
                    "type": "array",
                    "description": "Resource IDs to remove. See get_environment results.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- users / workspaces / audit logs -----------------------------
    {
        "capability_id": "render.get_user",
        "provider": "render",
        "description": "Fetch the user that owns the API key.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_owner",
        "provider": "render",
        "description": "Fetch one workspace's details.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_owner_members",
        "provider": "render",
        "description": "List the members of a workspace and their roles.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_owner_member",
        "provider": "render",
        "description": "Change a workspace member's role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id", "user_id", "role"],
            "properties": {
                "owner_id": _OWNER_REF,
                "user_id": {
                    "type": "string",
                    "description": "Member user ID. Pick from list_owner_members results.",
                    "x-enum-from": "render.list_owner_members",
                    "x-enum-from-args": {"owner_id": "$param:owner_id"},
                    "x-enum-depends-on": ["owner_id"],
                    "x-enum-value-path": "$.members[*].userId",
                    "x-enum-label-path": "$.members[*].email",
                },
                "role": {
                    "type": "string",
                    "enum": [
                        "ADMIN",
                        "DEVELOPER",
                        "WORKSPACE_CONTRIBUTOR",
                        "WORKSPACE_BILLING",
                        "WORKSPACE_VIEWER",
                    ],
                    "description": "New role for the member.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.remove_owner_member",
        "provider": "render",
        "description": "Remove a member from a workspace.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id", "user_id"],
            "properties": {
                "owner_id": _OWNER_REF,
                "user_id": {
                    "type": "string",
                    "description": "Member user ID. Pick from list_owner_members results.",
                    "x-enum-from": "render.list_owner_members",
                    "x-enum-from-args": {"owner_id": "$param:owner_id"},
                    "x-enum-depends-on": ["owner_id"],
                    "x-enum-value-path": "$.members[*].userId",
                    "x-enum-label-path": "$.members[*].email",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_owner_audit_logs",
        "provider": "render",
        "description": "List audit log entries for a workspace.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {
                "owner_id": _OWNER_REF,
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "direction": {
                    "type": "string",
                    "enum": ["forward", "backward"],
                    "description": "Read order. backward returns newest first.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_organization_audit_logs",
        "provider": "render",
        "description": "List audit log entries for an organization (Enterprise plans).",
        "parameter_schema": {
            "type": "object",
            "required": ["org_id"],
            "properties": {
                "org_id": {
                    "type": "string",
                    "description": "Organization ID (starts with org-). Find it in your organization settings.",
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "direction": {
                    "type": "string",
                    "enum": ["forward", "backward"],
                    "description": "Read order. backward returns newest first.",
                },
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    # ---- webhooks ----------------------------------------------------
    {
        "capability_id": "render.list_webhooks",
        "provider": "render",
        "description": "List webhooks. Signing secrets are masked.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "cursor": _CURSOR, "ownerId": _OWNER_IDS},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_webhook",
        "provider": "render",
        "description": "Fetch one webhook. The signing secret is masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["webhook_id"],
            "properties": {"webhook_id": _WEBHOOK_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_webhook",
        "provider": "render",
        "description": "Create a webhook that posts Render events to a URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["ownerId", "url", "name", "eventFilter"],
            "properties": {
                "ownerId": _OWNER_REF,
                "url": {
                    "type": "string",
                    "description": "HTTPS URL that receives the events.",
                },
                "name": {"type": "string", "description": "Name for the webhook."},
                "enabled": {
                    "type": "boolean",
                    "description": "Whether the webhook sends events. Defaults to true.",
                },
                "eventFilter": {
                    "type": "array",
                    "description": "Event types to subscribe to (e.g. deploy_ended, server_failed).",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_webhook",
        "provider": "render",
        "description": "Update a webhook's name, URL, events or enabled state.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["webhook_id"],
            "properties": {
                "webhook_id": _WEBHOOK_REF,
                "name": {"type": "string", "description": "New webhook name."},
                "url": {"type": "string", "description": "New receiver URL."},
                "enabled": {
                    "type": "boolean",
                    "description": "Whether the webhook sends events.",
                },
                "eventFilter": {
                    "type": "array",
                    "description": "Event types to subscribe to (e.g. deploy_ended, server_failed).",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_webhook",
        "provider": "render",
        "description": "Delete a webhook.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["webhook_id"],
            "properties": {"webhook_id": _WEBHOOK_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_webhook_events",
        "provider": "render",
        "description": "List recent deliveries for a webhook.",
        "parameter_schema": {
            "type": "object",
            "required": ["webhook_id"],
            "properties": {
                "webhook_id": _WEBHOOK_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "sentBefore": {
                    "type": "string",
                    "description": "Only events sent before this RFC3339 time.",
                },
                "sentAfter": {
                    "type": "string",
                    "description": "Only events sent after this RFC3339 time.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # ---- registry credentials ----------------------------------------
    {
        "capability_id": "render.list_registry_credentials",
        "provider": "render",
        "description": "List saved container registry credentials. Tokens are never returned.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {
                    "type": "array",
                    "description": "Only credentials with these names.",
                    "items": {"type": "string"},
                },
                "username": {
                    "type": "array",
                    "description": "Only credentials with these usernames.",
                    "items": {"type": "string"},
                },
                "type": {
                    "type": "array",
                    "description": "Only credentials for these registries.",
                    "items": {
                        "type": "string",
                        "enum": [
                            "GITHUB",
                            "GITLAB",
                            "DOCKER",
                            "GOOGLE_ARTIFACT",
                            "AWS_ECR",
                        ],
                    },
                },
                "ownerId": _OWNER_IDS,
                "createdBefore": {
                    "type": "string",
                    "description": "Only items created before this RFC3339 time.",
                },
                "createdAfter": {
                    "type": "string",
                    "description": "Only items created after this RFC3339 time.",
                },
                "updatedBefore": {
                    "type": "string",
                    "description": "Only items updated before this RFC3339 time.",
                },
                "updatedAfter": {
                    "type": "string",
                    "description": "Only items updated after this RFC3339 time.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_registry_credential",
        "provider": "render",
        "description": "Fetch one registry credential. The token is never returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["registry_credential_id"],
            "properties": {"registry_credential_id": _REGISTRY_CREDENTIAL_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_registry_credential",
        "provider": "render",
        "description": "Save a credential for pulling images from a private registry.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["registry", "name", "username", "authToken", "ownerId"],
            "properties": {
                "registry": {
                    "type": "string",
                    "enum": [
                        "GITHUB",
                        "GITLAB",
                        "DOCKER",
                        "GOOGLE_ARTIFACT",
                        "AWS_ECR",
                    ],
                    "description": "Registry the credential is for.",
                },
                "name": {"type": "string", "description": "Name for the credential."},
                "username": {"type": "string", "description": "Registry username."},
                "authToken": {
                    "type": "string",
                    "description": "Registry access token or password. It is never returned.",
                },
                "ownerId": _OWNER_REF,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_registry_credential",
        "provider": "render",
        "description": "Replace a saved registry credential's details and token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": [
                "registry_credential_id",
                "registry",
                "name",
                "username",
                "authToken",
            ],
            "properties": {
                "registry_credential_id": _REGISTRY_CREDENTIAL_REF,
                "registry": {
                    "type": "string",
                    "enum": [
                        "GITHUB",
                        "GITLAB",
                        "DOCKER",
                        "GOOGLE_ARTIFACT",
                        "AWS_ECR",
                    ],
                    "description": "Registry the credential is for.",
                },
                "name": {"type": "string", "description": "Name for the credential."},
                "username": {"type": "string", "description": "Registry username."},
                "authToken": {
                    "type": "string",
                    "description": "Registry access token or password. It is never returned.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_registry_credential",
        "provider": "render",
        "description": "Delete a saved registry credential.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["registry_credential_id"],
            "properties": {"registry_credential_id": _REGISTRY_CREDENTIAL_REF},
        },
        "required_scopes": ["write"],
    },
    # ---- notification settings ---------------------------------------
    {
        "capability_id": "render.get_notification_settings",
        "provider": "render",
        "description": "Fetch a workspace's default notification settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_notification_settings",
        "provider": "render",
        "description": "Update a workspace's default notification settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {
                "owner_id": _OWNER_REF,
                "emailEnabled": {
                    "type": "boolean",
                    "description": "Send notifications by email.",
                },
                "previewNotificationsEnabled": {
                    "type": "boolean",
                    "description": "Send notifications for preview environments.",
                },
                "notificationsToSend": {
                    "type": "string",
                    "enum": ["none", "failure", "all"],
                    "description": "Which events trigger a notification.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_notification_overrides",
        "provider": "render",
        "description": "List per-service notification overrides.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": _OWNER_IDS,
                "serviceId": {
                    "type": "array",
                    "description": "Only overrides for these service IDs. Get IDs from list_services.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_notification_override",
        "provider": "render",
        "description": "Fetch a service's notification override.",
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {"service_id": _SERVICE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_notification_override",
        "provider": "render",
        "description": "Override notification settings for one service.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["service_id"],
            "properties": {
                "service_id": _SERVICE_REF,
                "previewNotificationsEnabled": {
                    "type": "string",
                    "enum": ["default", "false", "true"],
                    "description": "Preview notifications, or default to inherit.",
                },
                "notificationsToSend": {
                    "type": "string",
                    "enum": ["default", "none", "failure", "all"],
                    "description": "Which events notify, or default to inherit.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    # ---- maintenance -------------------------------------------------
    {
        "capability_id": "render.list_maintenance",
        "provider": "render",
        "description": "List scheduled and past maintenance runs.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resourceId": {
                    "type": "array",
                    "description": "Only runs for these resource IDs.",
                    "items": {"type": "string"},
                },
                "ownerId": _OWNER_IDS,
                "state": {
                    "type": "array",
                    "description": "Only runs in these states.",
                    "items": {
                        "type": "string",
                        "enum": [
                            "scheduled",
                            "in_progress",
                            "user_fix_required",
                            "cancelled",
                            "succeeded",
                            "failed",
                        ],
                    },
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_maintenance",
        "provider": "render",
        "description": "Fetch one maintenance run.",
        "parameter_schema": {
            "type": "object",
            "required": ["maintenance_id"],
            "properties": {"maintenance_id": _MAINTENANCE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_maintenance",
        "provider": "render",
        "description": "Reschedule a maintenance run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["maintenance_id", "scheduledAt"],
            "properties": {
                "maintenance_id": _MAINTENANCE_REF,
                "scheduledAt": {
                    "type": "string",
                    "description": "New start time, RFC3339. Must be before the run's deadline.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.trigger_maintenance",
        "provider": "render",
        "description": "Start a scheduled maintenance run now. May cause brief downtime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["maintenance_id"],
            "properties": {"maintenance_id": _MAINTENANCE_REF},
        },
        "required_scopes": ["write"],
    },
    # ---- log values / log streams ------------------------------------
    {
        "capability_id": "render.list_log_values",
        "provider": "render",
        "description": "List the distinct values of one log label (e.g. hosts or status codes).",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id", "label", "resource"],
            "properties": {
                "owner_id": _OWNER_REF,
                "label": {
                    "type": "string",
                    "enum": [
                        "instance",
                        "host",
                        "statusCode",
                        "method",
                        "level",
                        "type",
                    ],
                    "description": "Label to list values for.",
                },
                "resource": {
                    "type": "array",
                    "description": "Resource IDs to read logs for (e.g. service IDs). Get IDs from list_services.",
                    "items": {"type": "string"},
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "level": {
                    "type": "array",
                    "description": "Only logs at these levels.",
                    "items": {"type": "string"},
                },
                "type": {
                    "type": "array",
                    "description": "Only these log types (e.g. app, request, build).",
                    "items": {"type": "string"},
                },
                "sandbox": {
                    "type": "array",
                    "description": "Only logs from these sandbox IDs.",
                    "items": {"type": "string"},
                },
                "limit": {
                    "type": "integer",
                    "description": "Max values to return.",
                    "minimum": 1,
                    "maximum": 100,
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_owner_log_stream",
        "provider": "render",
        "description": "Fetch a workspace's log stream (syslog sink) settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_owner_log_stream",
        "provider": "render",
        "description": "Set where a workspace streams its logs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id", "preview"],
            "properties": {
                "owner_id": _OWNER_REF,
                "endpoint": {
                    "type": "string",
                    "description": "Sink address as host:port (e.g. logs.example.com:6514).",
                },
                "token": {
                    "type": "string",
                    "description": "Token for the log sink. It is never returned.",
                },
                "preview": {
                    "type": "string",
                    "enum": ["send", "drop"],
                    "description": "Whether preview environments stream logs too.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_owner_log_stream",
        "provider": "render",
        "description": "Stop streaming a workspace's logs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_log_stream_overrides",
        "provider": "render",
        "description": "List per-resource log stream overrides.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": _OWNER_IDS,
                "logStreamId": {
                    "type": "array",
                    "description": "Only overrides of these log streams.",
                    "items": {"type": "string"},
                },
                "resourceId": {
                    "type": "array",
                    "description": "Only overrides for these resource IDs.",
                    "items": {"type": "string"},
                },
                "setting": {
                    "type": "array",
                    "description": "Only overrides with these settings.",
                    "items": {"type": "string", "enum": ["send", "drop"]},
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_log_stream_override",
        "provider": "render",
        "description": "Fetch the log stream override for one resource.",
        "parameter_schema": {
            "type": "object",
            "required": ["resource_id"],
            "properties": {
                "resource_id": {
                    "type": "string",
                    "description": "Service or database ID the override applies to. Get IDs from list_services.",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_log_stream_override",
        "provider": "render",
        "description": "Override where, or whether, one resource streams its logs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["resource_id", "setting"],
            "properties": {
                "resource_id": {
                    "type": "string",
                    "description": "Service or database ID the override applies to. Get IDs from list_services.",
                },
                "endpoint": {
                    "type": "string",
                    "description": "Sink address as host:port. Omit to use the workspace sink.",
                },
                "token": {
                    "type": "string",
                    "description": "Token for the log sink. It is never returned.",
                },
                "setting": {
                    "type": "string",
                    "enum": ["send", "drop"],
                    "description": "Whether this resource streams logs.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_log_stream_override",
        "provider": "render",
        "description": "Remove a resource's log stream override.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["resource_id"],
            "properties": {
                "resource_id": {
                    "type": "string",
                    "description": "Service or database ID the override applies to. Get IDs from list_services.",
                }
            },
        },
        "required_scopes": ["write"],
    },
    # ---- metrics filters / metrics stream ----------------------------
    {
        "capability_id": "render.list_metric_filter_values",
        "provider": "render",
        "description": "List values you can filter metrics by: instances, HTTP hosts or paths.",
        "parameter_schema": {
            "type": "object",
            "required": ["filter"],
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": ["application", "http", "path"],
                    "description": "application lists instances, http lists hosts and status codes.",
                },
                "resource": {
                    "type": "string",
                    "description": "Resource ID to report on. Get IDs from list_services.",
                },
                "service": {
                    "type": "string",
                    "description": "Service ID to report on. Get IDs from list_services.",
                },
                "startTime": {
                    "type": "string",
                    "description": "Start of the window, RFC3339 (e.g. 2026-06-17T00:00:00Z).",
                },
                "endTime": {
                    "type": "string",
                    "description": "End of the window, RFC3339.",
                },
                "resolutionSeconds": {
                    "type": "integer",
                    "description": "Sample resolution in seconds.",
                    "minimum": 1,
                },
                "host": {
                    "type": "string",
                    "description": "For http and path, only this host.",
                },
                "statusCode": {
                    "type": "string",
                    "description": "For http and path, only this status code.",
                },
                "path": {
                    "type": "string",
                    "description": "For path, only paths matching this prefix.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_metrics_stream",
        "provider": "render",
        "description": "Fetch a workspace's metrics stream settings.",
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.upsert_metrics_stream",
        "provider": "render",
        "description": "Set where a workspace streams its metrics.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {
                "owner_id": _OWNER_REF,
                "provider": {
                    "type": "string",
                    "enum": [
                        "BETTER_STACK",
                        "GRAFANA",
                        "DATADOG",
                        "NEW_RELIC",
                        "HONEYCOMB",
                        "SIGNOZ",
                        "GROUNDCOVER",
                        "LOGFIRE",
                        "CUSTOM",
                    ],
                    "description": "Metrics provider to stream to.",
                },
                "url": {"type": "string", "description": "Provider ingest URL."},
                "token": {
                    "type": "string",
                    "description": "Provider API token. It is never returned.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_metrics_stream",
        "provider": "render",
        "description": "Stop streaming a workspace's metrics.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["owner_id"],
            "properties": {"owner_id": _OWNER_REF},
        },
        "required_scopes": ["write"],
    },
    # ---- dedicated IPs -----------------------------------------------
    {
        "capability_id": "render.list_dedicated_ips",
        "provider": "render",
        "description": "List dedicated outbound IP sets in a workspace.",
        "parameter_schema": {
            "type": "object",
            "required": ["ownerId"],
            "properties": {
                "ownerId": _OWNER_REF,
                "environmentId": {
                    "type": "string",
                    "description": "Only IP sets used by this environment.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_dedicated_ip",
        "provider": "render",
        "description": "Fetch one dedicated outbound IP set.",
        "parameter_schema": {
            "type": "object",
            "required": ["dedicated_ip_id"],
            "properties": {
                "dedicated_ip_id": {
                    "type": "string",
                    "description": "Dedicated IP set ID. Get IDs from list_dedicated_ips.",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_dedicated_ip",
        "provider": "render",
        "description": "Create a dedicated outbound IP set. This is a paid add-on.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "ownerId", "region"],
            "properties": {
                "name": {"type": "string", "description": "Name for the IP set."},
                "description": {
                    "type": "string",
                    "description": "Optional description.",
                },
                "ownerId": _OWNER_REF,
                "region": {
                    "type": "string",
                    "enum": ["frankfurt", "oregon", "ohio", "singapore", "virginia"],
                    "description": "Region to allocate the IPs in.",
                },
                "environmentIds": {
                    "type": "array",
                    "description": "Environment IDs that use this IP set. Get IDs from list_environments.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_dedicated_ip",
        "provider": "render",
        "description": "Update a dedicated IP set's name, description or environments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["dedicated_ip_id"],
            "properties": {
                "dedicated_ip_id": {
                    "type": "string",
                    "description": "Dedicated IP set ID. Get IDs from list_dedicated_ips.",
                },
                "name": {"type": "string", "description": "New name."},
                "description": {"type": "string", "description": "New description."},
                "environmentIds": {
                    "type": "array",
                    "description": "Environment IDs that use this IP set. Get IDs from list_environments.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_dedicated_ip",
        "provider": "render",
        "description": "Release a dedicated outbound IP set.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["dedicated_ip_id"],
            "properties": {
                "dedicated_ip_id": {
                    "type": "string",
                    "description": "Dedicated IP set ID. Get IDs from list_dedicated_ips.",
                }
            },
        },
        "required_scopes": ["write"],
    },
    # ---- blueprints --------------------------------------------------
    {
        "capability_id": "render.list_blueprints",
        "provider": "render",
        "description": "List Blueprints (render.yaml infrastructure as code).",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _LIMIT, "cursor": _CURSOR, "ownerId": _OWNER_IDS},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_blueprint",
        "provider": "render",
        "description": "Fetch one Blueprint and the resources it manages.",
        "parameter_schema": {
            "type": "object",
            "required": ["blueprint_id"],
            "properties": {"blueprint_id": _BLUEPRINT_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_blueprint",
        "provider": "render",
        "description": "Update a Blueprint's name, branch, file path or auto-sync.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["blueprint_id"],
            "properties": {
                "blueprint_id": _BLUEPRINT_REF,
                "name": {"type": "string", "description": "New Blueprint name."},
                "autoSync": {
                    "type": "boolean",
                    "description": "Sync automatically on every push.",
                },
                "path": {
                    "type": "string",
                    "description": "Path to the Blueprint file in the repo (e.g. render.yaml).",
                },
                "branch": {
                    "type": "string",
                    "description": "Repo branch to sync from.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.disconnect_blueprint",
        "provider": "render",
        "description": "Disconnect a Blueprint. Its resources are kept but no longer synced.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["blueprint_id"],
            "properties": {"blueprint_id": _BLUEPRINT_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_blueprint_syncs",
        "provider": "render",
        "description": "List sync runs of a Blueprint.",
        "parameter_schema": {
            "type": "object",
            "required": ["blueprint_id"],
            "properties": {
                "blueprint_id": _BLUEPRINT_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.validate_blueprint",
        "provider": "render",
        "description": "Check a render.yaml Blueprint for errors and preview what it would create.",
        "parameter_schema": {
            "type": "object",
            "required": ["ownerId", "content"],
            "properties": {
                "ownerId": _OWNER_REF,
                "content": {
                    "type": "string",
                    "description": "Full text of the render.yaml file to validate.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    # ---- build sources -----------------------------------------------
    {
        "capability_id": "render.list_build_sources",
        "provider": "render",
        "description": "List build sources (shared builds that deploy to linked services).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {
                    "type": "array",
                    "description": "Only build sources with these names.",
                    "items": {"type": "string"},
                },
                "ownerId": _OWNER_IDS,
                "projectId": {
                    "type": "string",
                    "description": "Only build sources in this project. Get IDs from list_projects.",
                },
                "includePreviews": {
                    "type": "boolean",
                    "description": "Include build sources created for preview environments.",
                },
                "createdBefore": {
                    "type": "string",
                    "description": "Only items created before this RFC3339 time.",
                },
                "createdAfter": {
                    "type": "string",
                    "description": "Only items created after this RFC3339 time.",
                },
                "updatedBefore": {
                    "type": "string",
                    "description": "Only items updated before this RFC3339 time.",
                },
                "updatedAfter": {
                    "type": "string",
                    "description": "Only items updated after this RFC3339 time.",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_build_source",
        "provider": "render",
        "description": "Fetch one build source and the services linked to it.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {"build_source_id": _BUILD_SOURCE_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_build_source",
        "provider": "render",
        "description": "Create a build source from a Git repo or a prebuilt image.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["ownerId", "name"],
            "properties": {
                "ownerId": _OWNER_REF,
                "name": {"type": "string", "description": "Name for the build source."},
                "projectId": {
                    "type": "string",
                    "description": "Project to put it in. Get IDs from list_projects.",
                },
                "git": {
                    "type": "object",
                    "description": "Build from a Git repo. Set this or image.",
                    "required": ["runtime"],
                    "properties": _GIT_SOURCE_PROPS,
                },
                "image": {
                    "type": "object",
                    "description": "Use a prebuilt image. Set this or git.",
                    "required": ["ownerId", "imageUrl"],
                    "properties": {
                        "ownerId": {
                            "type": "string",
                            "description": "Workspace ID that owns the image. Get IDs from list_owners.",
                        },
                        "imageUrl": {
                            "type": "string",
                            "description": "Image URL (e.g. docker.io/org/app:tag).",
                        },
                        "registryCredentialId": {
                            "type": "string",
                            "description": "Credential for a private registry. Get IDs from list_registry_credentials.",
                        },
                    },
                },
                "serviceIds": {
                    "type": "array",
                    "description": "Services to deploy with this build. Get IDs from list_services.",
                    "items": {"type": "string"},
                },
                "envVars": {
                    "type": "array",
                    "description": "Build-time env vars (git sources only).",
                    "items": _ENV_VAR_ITEMS,
                },
                "secretFiles": {
                    "type": "array",
                    "description": "Build-time secret files (git sources only).",
                    "items": _SECRET_FILE_ITEMS,
                },
                "envGroupIds": {
                    "type": "array",
                    "description": "Env groups to link (git sources only). Get IDs from list_env_groups.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_build_source",
        "provider": "render",
        "description": "Update a build source's name, Git settings or image. Does not start a build.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "name": {"type": "string", "description": "New name."},
                "git": {
                    "type": "object",
                    "description": "Git settings to change. Omitted fields are kept.",
                    "properties": _GIT_SOURCE_PROPS,
                },
                "image": {
                    "type": "object",
                    "description": "Image settings to change. Omitted fields are kept.",
                    "properties": {
                        "imageUrl": {
                            "type": "string",
                            "description": "New image URL (e.g. docker.io/org/app:tag).",
                        },
                        "registryCredentialId": {
                            "type": "string",
                            "description": "Credential for a private registry. Get IDs from list_registry_credentials.",
                        },
                    },
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_build_source",
        "provider": "render",
        "description": "Delete a build source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {"build_source_id": _BUILD_SOURCE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_builds",
        "provider": "render",
        "description": "List builds of a build source, newest first.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_build",
        "provider": "render",
        "description": "Fetch one build of a build source, with its run status and image.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "build_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "build_id": {
                    "type": "string",
                    "description": "Build ID. Pick from list_builds results.",
                    "x-enum-from": "render.list_builds",
                    "x-enum-from-args": {"build_source_id": "$param:build_source_id"},
                    "x-enum-depends-on": ["build_source_id"],
                    "x-enum-value-path": "$.builds[*].id",
                    "x-enum-label-path": "$.builds[*].id",
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.trigger_build",
        "provider": "render",
        "description": "Start a build of a Git build source at its branch HEAD. Linked services may deploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {"build_source_id": _BUILD_SOURCE_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_build_source_env_vars",
        "provider": "render",
        "description": "List a build source's build-time env vars. Values are masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_build_source_env_vars",
        "provider": "render",
        "description": "Replace a build source's full env var set. Omitted keys are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "env_vars"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "env_vars": {
                    "type": "array",
                    "description": "Full list of env vars. Each item is {key, value}.",
                    "items": _ENV_VAR_ITEMS,
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_build_source_env_var",
        "provider": "render",
        "description": "Fetch one build-time env var. The value is masked.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "key"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "key": _ENV_VAR_KEY_PARAM,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_build_source_env_var",
        "provider": "render",
        "description": "Add or update one build-time env var. Takes effect on the next build.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "key"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "key": {
                    "type": "string",
                    "description": "Env var name to add or update (e.g. NPM_TOKEN).",
                },
                "value": {
                    "type": "string",
                    "description": "New value for the variable.",
                },
                "generateValue": {
                    "type": "boolean",
                    "description": "Set true to have Render generate a random value instead.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_build_source_env_var",
        "provider": "render",
        "description": "Remove one build-time env var from a build source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "key"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "key": _ENV_VAR_KEY_PARAM,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_build_source_secret_files",
        "provider": "render",
        "description": "List a build source's secret files. Contents are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "limit": _LIMIT,
                "cursor": _CURSOR,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.update_build_source_secret_files",
        "provider": "render",
        "description": "Replace a build source's full secret file set. Omitted files are removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "secret_files"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "secret_files": {
                    "type": "array",
                    "description": "Full list of secret files. Each item is {name, content}.",
                    "items": _SECRET_FILE_ITEMS,
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.get_build_source_secret_file",
        "provider": "render",
        "description": "Fetch one build source secret file's metadata. Contents are not returned.",
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "name"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "name": _SECRET_FILE_NAME_PARAM,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.set_build_source_secret_file",
        "provider": "render",
        "description": "Add or update one secret file on a build source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "name", "content"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "name": {
                    "type": "string",
                    "description": "Secret file name to add or update (e.g. .npmrc).",
                },
                "content": {
                    "type": "string",
                    "description": "Full file contents to store.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_build_source_secret_file",
        "provider": "render",
        "description": "Remove one secret file from a build source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "name"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "name": _SECRET_FILE_NAME_PARAM,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.link_build_source_env_group",
        "provider": "render",
        "description": "Link an env group to a Git build source so its builds use it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "env_group_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "env_group_id": _ENV_GROUP_REF,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.unlink_build_source_env_group",
        "provider": "render",
        "description": "Unlink an env group from a build source.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["build_source_id", "env_group_id"],
            "properties": {
                "build_source_id": _BUILD_SOURCE_REF,
                "env_group_id": _ENV_GROUP_REF,
            },
        },
        "required_scopes": ["write"],
    },
    # ---- workflows and tasks -----------------------------------------
    {
        "capability_id": "render.list_workflows",
        "provider": "render",
        "description": "List workflows (durable task runners).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "name": {
                    "type": "array",
                    "description": "Only workflows with these names.",
                    "items": {"type": "string"},
                },
                "ownerId": _OWNER_IDS,
                "workflowId": _WORKFLOW_IDS,
                "environmentId": {
                    "type": "array",
                    "description": "Only workflows in these environments. Get IDs from list_environments.",
                    "items": {"type": "string"},
                },
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_workflow",
        "provider": "render",
        "description": "Fetch one workflow and its build config.",
        "parameter_schema": {
            "type": "object",
            "required": ["workflow_id"],
            "properties": {"workflow_id": _WORKFLOW_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.create_workflow",
        "provider": "render",
        "description": "Create a workflow that builds from a Git repo.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["name", "ownerId", "region", "runCommand", "buildConfig"],
            "properties": {
                "name": {"type": "string", "description": "Name for the workflow."},
                "ownerId": _OWNER_REF,
                "region": _REGION,
                "runCommand": {
                    "type": "string",
                    "description": "Command that starts the workflow worker.",
                },
                "buildConfig": {
                    "type": "object",
                    "description": "How to build the workflow from its repo.",
                    "required": ["repo", "buildCommand", "runtime"],
                    "properties": {
                        "repo": {
                            "type": "string",
                            "description": "Git repository URL to build from.",
                        },
                        "branch": {"type": "string", "description": "Branch to build."},
                        "buildCommand": {
                            "type": "string",
                            "description": "Command that builds the workflow.",
                        },
                        "rootDir": {
                            "type": "string",
                            "description": "Repo subdirectory to build in.",
                        },
                        "runtime": _RUNTIME,
                    },
                },
                "autoDeployTrigger": _AUTO_DEPLOY_TRIGGER,
                "envVars": {
                    "type": "array",
                    "description": "Env vars for the workflow. Each item is {key, value}.",
                    "items": _ENV_VAR_ITEMS,
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.update_workflow",
        "provider": "render",
        "description": "Update a workflow's name, build config, run command or autodeploy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["workflow_id"],
            "properties": {
                "workflow_id": _WORKFLOW_REF,
                "name": {"type": "string", "description": "New name."},
                "buildConfig": {
                    "type": "object",
                    "description": "Build settings to change. Omitted fields are kept.",
                    "properties": {
                        "repo": {
                            "type": "string",
                            "description": "Git repository URL to build from.",
                        },
                        "branch": {"type": "string", "description": "Branch to build."},
                        "buildCommand": {
                            "type": "string",
                            "description": "Command that builds the workflow.",
                        },
                        "rootDir": {
                            "type": "string",
                            "description": "Repo subdirectory to build in.",
                        },
                        "runtime": _RUNTIME,
                    },
                },
                "runCommand": {
                    "type": "string",
                    "description": "Command that starts the workflow worker.",
                },
                "autoDeployTrigger": _AUTO_DEPLOY_TRIGGER,
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.delete_workflow",
        "provider": "render",
        "description": "Delete a workflow and its versions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["workflow_id"],
            "properties": {"workflow_id": _WORKFLOW_REF},
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_workflow_versions",
        "provider": "render",
        "description": "List deployed versions of workflows.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": _OWNER_IDS,
                "workflowId": _WORKFLOW_IDS,
                "workflowVersionId": _WORKFLOW_VERSION_IDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_workflow_version",
        "provider": "render",
        "description": "Fetch one workflow version and its status.",
        "parameter_schema": {
            "type": "object",
            "required": ["workflow_version_id"],
            "properties": {"workflow_version_id": _WORKFLOW_VERSION_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.deploy_workflow_version",
        "provider": "render",
        "description": "Build and deploy a new version of a workflow. Runs asynchronously.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["workflowId"],
            "properties": {
                "workflowId": _WORKFLOW_REF,
                "commit": {
                    "type": "string",
                    "description": "Commit SHA to deploy. Defaults to the branch HEAD.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.list_tasks",
        "provider": "render",
        "description": "List tasks defined by workflow versions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": _OWNER_IDS,
                "taskSlug": _TASK_SLUGS,
                "workflowId": _WORKFLOW_IDS,
                "workflowVersionId": _WORKFLOW_VERSION_IDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_task",
        "provider": "render",
        "description": "Fetch one workflow task.",
        "parameter_schema": {
            "type": "object",
            "required": ["task_id"],
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task ID (starts with tsk-). Pick from list_tasks results.",
                    "x-enum-from": "render.list_tasks",
                    "x-enum-value-path": "$.tasks[*].id",
                    "x-enum-label-path": "$.tasks[*].name",
                }
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.list_task_runs",
        "provider": "render",
        "description": "List workflow task runs and their status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT,
                "cursor": _CURSOR,
                "ownerId": _OWNER_IDS,
                "taskSlug": _TASK_SLUGS,
                "rootTaskRunId": {
                    "type": "array",
                    "description": "Only runs under these root task runs. Get IDs from list_task_runs.",
                    "items": {"type": "string"},
                },
                "workflowId": _WORKFLOW_IDS,
                "workflowVersionId": _WORKFLOW_VERSION_IDS,
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.get_task_run",
        "provider": "render",
        "description": "Fetch one task run with its input, results, error and attempts.",
        "parameter_schema": {
            "type": "object",
            "required": ["task_run_id"],
            "properties": {"task_run_id": _TASK_RUN_REF},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "render.run_task",
        "provider": "render",
        "description": "Start a workflow task run. Retries with the same key reuse the first run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["task", "input"],
            "properties": {
                "task": {
                    "type": "string",
                    "description": "Task slug as workflow-slug/task-name[:version]. Get slugs from list_tasks.",
                },
                "input": {
                    "type": ["array", "object"],
                    "description": "Task arguments: an array for positional or an object for named args.",
                },
                "idempotencyKey": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Unique key per intended run. One is generated if omitted.",
                },
            },
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "render.cancel_task_run",
        "provider": "render",
        "description": "Cancel a running or pending task run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "required": ["task_run_id"],
            "properties": {"task_run_id": _TASK_RUN_REF},
        },
        "required_scopes": ["write"],
    },
]
