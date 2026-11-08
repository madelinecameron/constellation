"""CircleCI connector capability declarations.

Auth: Personal API Token (FlowAPIKey). Credentials shape:
``{"personal_api_token": "<token>"}``. The token is sent as the
``Circle-Token`` header on every request (CircleCI's convention — not
``Authorization``).

CircleCI tokens don't expose per-token scope metadata, so
``required_scopes`` is left empty and capability-level deny is the
permissioning lever.
"""


def _project_slug_prop():
    return {
        "type": "string",
        "description": "CircleCI project slug, format <vcs>/<org>/<repo> (e.g. gh/acme/api)",
        "x-enum-from": "circleci.list_projects",
        "x-enum-value-path": "$.projects[*].slug",
        "x-enum-label-path": "$.projects[*].name",
    }


def _org_slug_prop():
    return {
        "type": "string",
        "description": "Org slug like gh/acme, or the org UUID, from list_followed_projects",
        "x-enum-from": "circleci.list_followed_projects",
        "x-enum-value-path": "$.projects[*].slug",
        "x-enum-label-path": "$.projects[*].name",
    }


def _org_id_prop():
    return {
        "type": "string",
        "format": "uuid",
        "description": "Organization UUID from list_followed_projects",
        "x-enum-from": "circleci.list_followed_projects",
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
    }


def _ref(
    capability: str,
    description: str,
    depends_on: tuple = (),
    value_path: str = "$.items[*].id",
    label_path: str = "$.items[*].name",
    fmt: str = "",
):
    prop = {
        "type": "string",
        "description": description,
        "x-enum-from": capability,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }
    if fmt:
        prop["format"] = fmt
    if depends_on:
        prop["x-enum-from-args"] = {d: f"$param:{d}" for d in depends_on}
        prop["x-enum-depends-on"] = list(depends_on)
    return prop


def _str(description: str, **extra):
    return {"type": "string", "description": description, **extra}


def _uuid(description: str):
    return {"type": "string", "format": "uuid", "description": description}


def _page_token():
    return _str("Cursor from next_page_token of the previous page")


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: tuple = (),
    destructive: bool = False,
):
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "circleci",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_WEBHOOK_EVENTS = {
    "type": "array",
    "items": {"type": "string", "enum": ["workflow-completed", "job-completed"]},
    "description": "Events that fire the webhook",
}


def _schedule_id_prop(description: str = "Schedule id from list_schedules"):
    return _ref(
        "circleci.list_schedules", description, depends_on=("project_slug",), fmt="uuid"
    )


def _schedule_project_prop():
    return {
        **_project_slug_prop(),
        "description": "Project slug like gh/acme/api; only used to list schedules to pick from",
    }


def _webhook_id_prop():
    return _ref(
        "circleci.list_webhooks",
        "Webhook id from list_webhooks",
        depends_on=("project_id",),
        fmt="uuid",
    )


def _webhook_project_prop():
    return _uuid(
        "Project UUID from get_project; only used to list webhooks to pick from"
    )


CAPABILITIES = [
    # --- Identity / discovery -------------------------------------------------
    {
        "capability_id": "circleci.get_me",
        "provider": "circleci",
        "description": "Current user profile. Used for verify.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.list_followed_projects",
        "provider": "circleci",
        "description": (
            "Organizations the calling user belongs to, with <vcs>/<org> slugs. "
            "Resolver source for org_slug and org_id."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.get_project",
        "provider": "circleci",
        "description": "Project metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_slug": _project_slug_prop()},
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    # --- Pipelines ------------------------------------------------------------
    {
        "capability_id": "circleci.list_pipelines",
        "provider": "circleci",
        "description": "List recent pipelines for a project, optionally filtered by branch.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "branch": {"type": "string", "description": "Filter to one branch"},
                "page_token": {
                    "type": "string",
                    "description": "Cursor returned as next_page_token",
                },
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.get_pipeline",
        "provider": "circleci",
        "description": (
            "Detail on one pipeline by id, or by project_slug + pipeline_number."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Pipeline UUID",
                },
                "project_slug": _project_slug_prop(),
                "pipeline_number": {
                    "type": "integer",
                    "description": "Pipeline number within a project",
                },
            },
            "oneOf": [
                {"required": ["pipeline_id"]},
                {"required": ["project_slug", "pipeline_number"]},
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.list_pipeline_workflows",
        "provider": "circleci",
        "description": "Workflows that ran inside a pipeline.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pipeline_id": {"type": "string", "format": "uuid"},
                "page_token": {"type": "string"},
            },
            "required": ["pipeline_id"],
        },
        "required_scopes": [],
    },
    # --- Workflows ------------------------------------------------------------
    {
        "capability_id": "circleci.get_workflow",
        "provider": "circleci",
        "description": "Workflow detail.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "format": "uuid"},
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.list_workflow_jobs",
        "provider": "circleci",
        "description": "Jobs in a workflow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "format": "uuid"},
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
    },
    # --- Jobs -----------------------------------------------------------------
    {
        "capability_id": "circleci.get_job",
        "provider": "circleci",
        "description": "Detail on one job including resource class and parallelism.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "job_number": {"type": "integer"},
            },
            "required": ["project_slug", "job_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.list_job_artifacts",
        "provider": "circleci",
        "description": "Artifacts produced by a job (URL + path).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "job_number": {"type": "integer"},
            },
            "required": ["project_slug", "job_number"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.get_job_tests",
        "provider": "circleci",
        "description": "Test metadata (JUnit) parsed by CircleCI.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "job_number": {"type": "integer"},
            },
            "required": ["project_slug", "job_number"],
        },
        "required_scopes": [],
    },
    # --- Triggers / writes ----------------------------------------------------
    {
        "capability_id": "circleci.trigger_pipeline",
        "provider": "circleci",
        "description": "Kick off a new pipeline on a branch or tag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "branch": {
                    "type": "string",
                    "description": "Branch to build (mutually exclusive with tag)",
                },
                "tag": {"type": "string", "description": "Git tag to build"},
                "parameters": {
                    "type": "object",
                    "description": (
                        "Pipeline parameters (map of string→string|number|boolean)"
                    ),
                    "additionalProperties": {
                        "type": ["string", "number", "boolean"],
                    },
                },
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.cancel_workflow",
        "provider": "circleci",
        "description": "Cancel a running workflow. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "format": "uuid"},
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.rerun_workflow",
        "provider": "circleci",
        "description": (
            "Rerun a workflow — all jobs, failed jobs only, or specific jobs."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "format": "uuid"},
                "from_failed": {
                    "type": "boolean",
                    "default": False,
                    "description": "Rerun from failed jobs only",
                },
                "jobs": {
                    "type": "array",
                    "items": {"type": "string", "format": "uuid"},
                    "description": "Job ids to rerun",
                },
                "sparse_tree": {"type": "boolean", "default": False},
                "enable_ssh": {"type": "boolean", "default": False},
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.approve_job",
        "provider": "circleci",
        "description": "Approve a held / manual-approval job.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {"type": "string", "format": "uuid"},
                "approval_request_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": (
                        "approval_request_id from list_workflow_jobs on the held job"
                    ),
                },
            },
            "required": ["workflow_id", "approval_request_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.cancel_job",
        "provider": "circleci",
        "description": "Cancel a single running job. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "job_number": {"type": "integer"},
            },
            "required": ["project_slug", "job_number"],
        },
        "required_scopes": [],
    },
    # --- Project env vars (masked values) -------------------------------------
    {
        "capability_id": "circleci.list_project_env_vars",
        "provider": "circleci",
        "description": (
            "List project-level env var names. Values are masked by CircleCI "
            "and further scrubbed by the adapter."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"project_slug": _project_slug_prop()},
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.set_project_env_var",
        "provider": "circleci",
        "description": (
            "Create or overwrite a project-level env var. Destructive — "
            "overwrites any prior value with the same name."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "name": {"type": "string", "description": "Env var name"},
                "value": {"type": "string", "description": "Env var value"},
            },
            "required": ["project_slug", "name", "value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.delete_project_env_var",
        "provider": "circleci",
        "description": "Delete a project-level env var. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "name": {"type": "string", "description": "Env var name to delete"},
            },
            "required": ["project_slug", "name"],
        },
        "required_scopes": [],
    },
    # --- Schedules ------------------------------------------------------------
    {
        "capability_id": "circleci.list_schedules",
        "provider": "circleci",
        "description": "List schedules for a project (cron-style pipeline triggers).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "page_token": {"type": "string"},
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.get_schedule",
        "provider": "circleci",
        "description": "Get one schedule by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_id": _schedule_id_prop("Schedule UUID from list_schedules"),
                "project_slug": _schedule_project_prop(),
            },
            "required": ["schedule_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.create_schedule",
        "provider": "circleci",
        "description": "Create a schedule on a project. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "name": {"type": "string", "description": "Schedule name"},
                "description": {"type": "string"},
                "attribution_actor": {
                    "type": "string",
                    "enum": ["current", "system"],
                    "default": "current",
                },
                "timetable": {
                    "type": "object",
                    "description": (
                        "Timetable spec (per-hour, hours-of-day, days-of-week)"
                    ),
                },
                "parameters": {
                    "type": "object",
                    "additionalProperties": {
                        "type": ["string", "number", "boolean"],
                    },
                },
            },
            "required": [
                "project_slug",
                "name",
                "attribution_actor",
                "timetable",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.delete_schedule",
        "provider": "circleci",
        "description": "Delete a schedule. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_id": _schedule_id_prop(),
                "project_slug": _schedule_project_prop(),
            },
            "required": ["schedule_id"],
        },
        "required_scopes": [],
    },
    # --- Webhooks -------------------------------------------------------------
    {
        "capability_id": "circleci.list_webhooks",
        "provider": "circleci",
        "description": "List outbound webhooks configured on a project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Project UUID (from get_project)",
                },
                "is_enabled": {
                    "type": "boolean",
                    "description": "Only enabled (true) or only disabled (false) webhooks",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.create_webhook",
        "provider": "circleci",
        "description": (
            "Subscribe a webhook to a project. Destructive — emits events to a URL."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "format": "uuid",
                    "description": "Project UUID",
                },
                "name": {"type": "string"},
                "events": _WEBHOOK_EVENTS,
                "url": {"type": "string", "format": "uri"},
                "verify_tls": {"type": "boolean", "default": True},
                "signing_secret": _str(
                    "Secret CircleCI uses to sign payloads; you choose it"
                ),
                "is_enabled": {
                    "type": "boolean",
                    "description": "Create the webhook enabled; defaults to true",
                },
            },
            "required": [
                "project_id",
                "name",
                "events",
                "url",
                "signing_secret",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "circleci.delete_webhook",
        "provider": "circleci",
        "description": "Unsubscribe a webhook. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_prop(),
                "project_id": _webhook_project_prop(),
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
    },
]

# --- Users / organizations ----------------------------------------------------
CAPABILITIES += [
    _cap(
        "circleci.get_user",
        "Public profile of a CircleCI user by id.",
        {"user_id": _uuid("User UUID, for example a pipeline trigger actor id")},
        ("user_id",),
    ),
    _cap(
        "circleci.get_organization",
        "Organization detail by slug or id.",
        {"org_slug": _org_slug_prop()},
        ("org_slug",),
    ),
    _cap(
        "circleci.create_organization",
        "Create a standalone CircleCI organization.",
        {
            "name": _str("Name for the new organization"),
            "vcs_type": _str(
                "Organization type; circleci for standalone orgs",
                enum=["circleci", "github", "bitbucket"],
            ),
        },
        ("name", "vcs_type"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_organization",
        "Delete an organization and all its projects. Irreversible.",
        {"org_slug": _org_slug_prop()},
        ("org_slug",),
        destructive=True,
    ),
    _cap(
        "circleci.list_url_orb_allow_list",
        "List URL orb allow-list entries for an organization.",
        {"org_slug": _org_slug_prop()},
        ("org_slug",),
    ),
    _cap(
        "circleci.create_url_orb_allow_list_entry",
        "Allow configs in an organization to import URL orbs from a prefix.",
        {
            "org_slug": _org_slug_prop(),
            "name": _str("Label for the allow-list entry"),
            "prefix": _str("URL prefix to allow, such as https://example.com/orbs/"),
            "auth": _str(
                "Auth CircleCI sends when fetching orbs under the prefix",
                enum=["none", "github-oauth", "bitbucket-oauth", "github-app"],
            ),
        },
        ("org_slug", "name", "prefix", "auth"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_url_orb_allow_list_entry",
        "Remove a URL orb allow-list entry.",
        {
            "org_slug": _org_slug_prop(),
            "entry_id": _ref(
                "circleci.list_url_orb_allow_list",
                "Entry id from list_url_orb_allow_list",
                depends_on=("org_slug",),
            ),
        },
        ("org_slug", "entry_id"),
        destructive=True,
    ),
]

# --- Projects -----------------------------------------------------------------
CAPABILITIES += [
    _cap(
        "circleci.create_project",
        "Create a project in an organization.",
        {
            "org_slug": _org_slug_prop(),
            "name": _str("Name for the new project"),
        },
        ("org_slug", "name"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_project",
        "Delete a project and its settings. Irreversible.",
        {"project_slug": _project_slug_prop()},
        ("project_slug",),
        destructive=True,
    ),
    _cap(
        "circleci.get_project_settings",
        "Advanced project settings such as fork builds and auto-cancel.",
        {"project_slug": _project_slug_prop()},
        ("project_slug",),
    ),
    _cap(
        "circleci.update_project_settings",
        "Change advanced project settings. Only the given fields change.",
        {
            "project_slug": _project_slug_prop(),
            "advanced": {
                "type": "object",
                "description": "Settings to change, keyed by setting name",
                "properties": {
                    "autocancel_builds": {
                        "type": "boolean",
                        "description": "Cancel redundant builds on the same branch",
                    },
                    "build_fork_prs": {
                        "type": "boolean",
                        "description": "Build pull requests from forks",
                    },
                    "build_prs_only": {
                        "type": "boolean",
                        "description": "Only build branches that have an open pull request",
                    },
                    "disable_ssh": {
                        "type": "boolean",
                        "description": "Block rerunning jobs with SSH",
                    },
                    "forks_receive_secret_env_vars": {
                        "type": "boolean",
                        "description": "Pass secrets to builds of forked pull requests",
                    },
                    "oss": {
                        "type": "boolean",
                        "description": "Mark the project as free and open source",
                    },
                    "set_github_status": {
                        "type": "boolean",
                        "description": "Report build status to GitHub",
                    },
                    "setup_workflows": {
                        "type": "boolean",
                        "description": "Enable dynamic config with setup workflows",
                    },
                    "write_settings_requires_admin": {
                        "type": "boolean",
                        "description": "Only admins may change project settings",
                    },
                    "pr_only_branch_overrides": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Branches that build even when build_prs_only is on",
                    },
                },
                "additionalProperties": False,
            },
        },
        ("project_slug", "advanced"),
        destructive=True,
    ),
    _cap(
        "circleci.get_project_env_var",
        "Check that a project env var exists. The value is never returned.",
        {
            "project_slug": _project_slug_prop(),
            "name": _ref(
                "circleci.list_project_env_vars",
                "Env var name from list_project_env_vars",
                depends_on=("project_slug",),
                value_path="$.items[*].name",
            ),
        },
        ("project_slug", "name"),
    ),
    _cap(
        "circleci.list_checkout_keys",
        "List the deploy and user keys a project uses to check out code.",
        {
            "project_slug": _project_slug_prop(),
            "digest": _str(
                "Fingerprint format to return; defaults to md5",
                enum=["md5", "sha256"],
            ),
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.get_checkout_key",
        "One checkout key by fingerprint. Only the public key is returned.",
        {
            "project_slug": _project_slug_prop(),
            "fingerprint": _ref(
                "circleci.list_checkout_keys",
                "Key fingerprint from list_checkout_keys",
                depends_on=("project_slug",),
                value_path="$.items[*].fingerprint",
                label_path="$.items[*].type",
            ),
        },
        ("project_slug", "fingerprint"),
    ),
    _cap(
        "circleci.create_checkout_key",
        "Create a checkout key and register it with the VCS provider.",
        {
            "project_slug": _project_slug_prop(),
            "type": _str(
                "deploy-key for a repo key, user-key for the caller's key",
                enum=["deploy-key", "user-key"],
            ),
        },
        ("project_slug", "type"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_checkout_key",
        "Delete a checkout key. Builds that rely on it can no longer check out.",
        {
            "project_slug": _project_slug_prop(),
            "fingerprint": _ref(
                "circleci.list_checkout_keys",
                "Key fingerprint from list_checkout_keys",
                depends_on=("project_slug",),
                value_path="$.items[*].fingerprint",
                label_path="$.items[*].type",
            ),
        },
        ("project_slug", "fingerprint"),
        destructive=True,
    ),
]

# --- Pipelines, jobs, schedules and webhooks (extended) -----------------------
_REF_SCHEMA = {
    "type": "object",
    "properties": {
        "branch": _str("Branch to use; mutually exclusive with tag"),
        "tag": _str("Git tag to use; mutually exclusive with branch"),
    },
    "additionalProperties": False,
}

_PIPELINE_PARAMS = {
    "type": "object",
    "description": "Pipeline parameters as a map of name to string, number or boolean",
    "additionalProperties": {"type": ["string", "number", "boolean"]},
}

CAPABILITIES += [
    _cap(
        "circleci.list_org_pipelines",
        "Recent pipelines across every project in an organization.",
        {
            "org_slug": _org_slug_prop(),
            "mine": {
                "type": "boolean",
                "description": "Only pipelines the calling user triggered",
            },
            "page_token": _page_token(),
        },
    ),
    _cap(
        "circleci.list_my_pipelines",
        "Pipelines in a project that the calling user triggered.",
        {"project_slug": _project_slug_prop(), "page_token": _page_token()},
        ("project_slug",),
    ),
    _cap(
        "circleci.get_pipeline_config",
        "Source and compiled config.yml a pipeline ran with.",
        {"pipeline_id": _uuid("Pipeline UUID from list_pipelines")},
        ("pipeline_id",),
    ),
    _cap(
        "circleci.get_pipeline_values",
        "Pipeline values (git revision, branch, trigger data) for a pipeline.",
        {"pipeline_id": _uuid("Pipeline UUID from list_pipelines")},
        ("pipeline_id",),
    ),
    _cap(
        "circleci.run_pipeline",
        "Run a pipeline from a pipeline definition. Works for GitHub App and GitLab projects.",
        {
            "project_slug": _project_slug_prop(),
            "definition_id": _uuid(
                "Pipeline definition UUID from list_pipeline_definitions; omit for the default"
            ),
            "config": {
                **_REF_SCHEMA,
                "description": "Branch or tag to read config.yml from",
            },
            "checkout": {
                **_REF_SCHEMA,
                "description": "Branch or tag to check out code from",
            },
            "parameters": _PIPELINE_PARAMS,
        },
        ("project_slug",),
        destructive=True,
    ),
    _cap(
        "circleci.get_job_by_id",
        "Job detail by job UUID, including its pipeline and workflow ids.",
        {"job_id": _uuid("Job UUID from list_workflow_jobs")},
        ("job_id",),
    ),
    _cap(
        "circleci.cancel_job_by_id",
        "Cancel a running job by job UUID.",
        {"job_id": _uuid("Job UUID from list_workflow_jobs")},
        ("job_id",),
        destructive=True,
    ),
    _cap(
        "circleci.update_schedule",
        "Change a schedule's name, timetable, actor or parameters.",
        {
            "schedule_id": _schedule_id_prop(),
            "project_slug": _schedule_project_prop(),
            "name": _str("New schedule name"),
            "description": _str("New schedule description"),
            "timetable": {
                "type": "object",
                "description": "Timetable with per-hour, hours-of-day, days-of-week and similar keys",
            },
            "attribution_actor": _str(
                "Who the scheduled pipelines run as", enum=["current", "system"]
            ),
            "parameters": _PIPELINE_PARAMS,
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "circleci.get_webhook",
        "One outbound webhook. The signing secret is never returned.",
        {"webhook_id": _webhook_id_prop(), "project_id": _webhook_project_prop()},
        ("webhook_id",),
    ),
    _cap(
        "circleci.update_webhook",
        "Change an outbound webhook's URL, events, secret or enabled state.",
        {
            "webhook_id": _webhook_id_prop(),
            "project_id": _webhook_project_prop(),
            "name": _str("New webhook name"),
            "events": _WEBHOOK_EVENTS,
            "url": _str("HTTPS URL that receives the events", format="uri"),
            "signing_secret": _str("New secret CircleCI uses to sign payloads"),
            "verify_tls": {
                "type": "boolean",
                "description": "Verify the receiver's TLS certificate",
            },
            "is_enabled": {
                "type": "boolean",
                "description": "Enable or disable the webhook",
            },
        },
        ("webhook_id",),
        destructive=True,
    ),
]


# --- Contexts -----------------------------------------------------------------
def _context_id_prop():
    return _uuid("Context UUID from list_contexts")


_CONTEXT_OWNER = {
    "owner_id": _org_id_prop(),
    "owner_slug": _org_slug_prop(),
    "owner_type": _str(
        "organization, or account for CircleCI server (account needs owner_id)",
        enum=["organization", "account"],
    ),
}

CAPABILITIES += [
    _cap(
        "circleci.list_contexts",
        "List contexts (shared env var bundles) owned by an organization.",
        {**_CONTEXT_OWNER, "page_token": _page_token()},
    ),
    _cap(
        "circleci.get_context",
        "Context name and creation time.",
        {"context_id": _context_id_prop()},
        ("context_id",),
    ),
    _cap(
        "circleci.create_context",
        "Create an empty context in an organization.",
        {"name": _str("Name for the new context"), **_CONTEXT_OWNER},
        ("name",),
        destructive=True,
    ),
    _cap(
        "circleci.delete_context",
        "Delete a context and every env var in it. Irreversible.",
        {"context_id": _context_id_prop()},
        ("context_id",),
        destructive=True,
    ),
    _cap(
        "circleci.list_context_env_vars",
        "Env var names in a context. CircleCI never returns the values.",
        {"context_id": _context_id_prop(), "page_token": _page_token()},
        ("context_id",),
    ),
    _cap(
        "circleci.set_context_env_var",
        "Add or overwrite an env var in a context.",
        {
            "context_id": _context_id_prop(),
            "name": _str("Env var name, such as AWS_ACCESS_KEY_ID"),
            "value": _str("Env var value; stored by CircleCI and never returned"),
        },
        ("context_id", "name", "value"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_context_env_var",
        "Remove an env var from a context.",
        {
            "context_id": _context_id_prop(),
            "name": _ref(
                "circleci.list_context_env_vars",
                "Env var name from list_context_env_vars",
                depends_on=("context_id",),
                value_path="$.items[*].variable",
                label_path="$.items[*].variable",
            ),
        },
        ("context_id", "name"),
        destructive=True,
    ),
    _cap(
        "circleci.list_context_restrictions",
        "Project, group and expression restrictions on who can use a context.",
        {"context_id": _context_id_prop(), "page_token": _page_token()},
        ("context_id",),
    ),
    _cap(
        "circleci.create_context_restriction",
        "Restrict a context to a project, a group, or an expression rule.",
        {
            "context_id": _context_id_prop(),
            "restriction_type": _str(
                "What the restriction checks", enum=["project", "group", "expression"]
            ),
            "restriction_value": _str(
                "Project UUID, group UUID, or expression rule text"
            ),
        },
        ("context_id", "restriction_type", "restriction_value"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_context_restriction",
        "Remove a restriction from a context.",
        {
            "context_id": _context_id_prop(),
            "restriction_id": _ref(
                "circleci.list_context_restrictions",
                "Restriction id from list_context_restrictions",
                depends_on=("context_id",),
                fmt="uuid",
            ),
        },
        ("context_id", "restriction_id"),
        destructive=True,
    ),
]

# --- Insights -----------------------------------------------------------------
_REPORTING_WINDOW = _str(
    "Time window for the metrics; defaults to last-90-days",
    enum=[
        "last-24-hours",
        "last-7-days",
        "last-30-days",
        "last-60-days",
        "last-90-days",
    ],
)
_INSIGHTS_BRANCH = _str("Branch to report on; defaults to the project's default branch")
_ALL_BRANCHES = {
    "type": "boolean",
    "description": "Combine every branch; do not pass branch with this",
}
_START_DATE = _str(
    "Only runs that started at or after this ISO 8601 time", format="date-time"
)
_END_DATE = _str(
    "Only runs that started before this ISO 8601 time; needs start_date",
    format="date-time",
)


def _workflow_name_prop():
    return _ref(
        "circleci.list_workflow_metrics",
        "Workflow name from list_workflow_metrics",
        depends_on=("project_slug",),
        value_path="$.items[*].name",
    )


CAPABILITIES += [
    _cap(
        "circleci.get_project_insights_summary",
        "Project-wide run, duration, credit and success metrics with trends.",
        {
            "project_slug": _project_slug_prop(),
            "reporting_window": _REPORTING_WINDOW,
            "branches": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Branches to include in branch-level metrics",
            },
            "workflow_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Workflows to include in workflow-level metrics",
            },
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.get_job_timeseries",
        "Hourly or daily job metrics for one workflow over time.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _workflow_name_prop(),
            "branch": _INSIGHTS_BRANCH,
            "granularity": _str(
                "Bucket size for each data point", enum=["daily", "hourly"]
            ),
            "start_date": _START_DATE,
            "end_date": _END_DATE,
        },
        ("project_slug", "workflow_name"),
    ),
    _cap(
        "circleci.get_org_insights_summary",
        "Organization-wide metrics with trends, plus per-project numbers.",
        {
            "org_slug": {
                **_org_slug_prop(),
                "description": "Org slug like gh/acme from list_followed_projects; UUIDs are not accepted",
            },
            "reporting_window": _REPORTING_WINDOW,
            "project_names": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Project names to include; defaults to all",
            },
        },
        ("org_slug",),
    ),
    _cap(
        "circleci.list_insights_branches",
        "Branches that have Insights data for a project.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _str("Only branches that ran this workflow"),
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.list_flaky_tests",
        "Tests that both passed and failed on the same commit, with time wasted.",
        {"project_slug": _project_slug_prop()},
        ("project_slug",),
    ),
    _cap(
        "circleci.list_workflow_metrics",
        "Success rate, duration and credit metrics for each workflow in a project.",
        {
            "project_slug": _project_slug_prop(),
            "branch": _INSIGHTS_BRANCH,
            "all_branches": _ALL_BRANCHES,
            "reporting_window": _REPORTING_WINDOW,
            "page_token": _page_token(),
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.list_workflow_runs",
        "Recent runs of one workflow with status, duration and credits.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _workflow_name_prop(),
            "branch": _INSIGHTS_BRANCH,
            "all_branches": _ALL_BRANCHES,
            "start_date": _START_DATE,
            "end_date": _END_DATE,
            "page_token": _page_token(),
        },
        ("project_slug", "workflow_name"),
    ),
    _cap(
        "circleci.list_workflow_job_metrics",
        "Per-job metrics for one workflow.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _workflow_name_prop(),
            "branch": _INSIGHTS_BRANCH,
            "all_branches": _ALL_BRANCHES,
            "reporting_window": _REPORTING_WINDOW,
            "job_name": _str("Only jobs whose name matches this"),
            "page_token": _page_token(),
        },
        ("project_slug", "workflow_name"),
    ),
    _cap(
        "circleci.get_workflow_summary",
        "Metrics and trends for one workflow.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _workflow_name_prop(),
            "branch": _INSIGHTS_BRANCH,
            "all_branches": _ALL_BRANCHES,
        },
        ("project_slug", "workflow_name"),
    ),
    _cap(
        "circleci.get_workflow_test_metrics",
        "Most failed and slowest tests for one workflow.",
        {
            "project_slug": _project_slug_prop(),
            "workflow_name": _workflow_name_prop(),
            "branch": _INSIGHTS_BRANCH,
            "all_branches": _ALL_BRANCHES,
        },
        ("project_slug", "workflow_name"),
    ),
]

# --- OIDC custom claims -------------------------------------------------------
_OIDC_PROJECT_ID = _uuid("Project UUID from get_project")
_OIDC_AUDIENCE = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Values for the aud claim of OIDC tokens issued to jobs",
}
_OIDC_TTL = _str("Token lifetime as a duration such as 1h or 30m")
_OIDC_CLAIM_NAMES = {
    "type": "array",
    "items": {"type": "string", "enum": ["audience", "ttl"]},
    "minItems": 1,
    "description": "Custom claims to remove and reset to the default",
}

CAPABILITIES += [
    _cap(
        "circleci.get_org_oidc_claims",
        "Custom audience and TTL set for OIDC tokens across an organization.",
        {"org_id": _org_id_prop()},
        ("org_id",),
    ),
    _cap(
        "circleci.update_org_oidc_claims",
        "Set the org-wide OIDC token audience or TTL.",
        {"org_id": _org_id_prop(), "audience": _OIDC_AUDIENCE, "ttl": _OIDC_TTL},
        ("org_id",),
        destructive=True,
    ),
    _cap(
        "circleci.delete_org_oidc_claims",
        "Remove org-wide OIDC custom claims so the defaults apply.",
        {"org_id": _org_id_prop(), "claims": _OIDC_CLAIM_NAMES},
        ("org_id", "claims"),
        destructive=True,
    ),
    _cap(
        "circleci.get_project_oidc_claims",
        "Custom audience and TTL set for OIDC tokens in one project.",
        {"org_id": _org_id_prop(), "project_id": _OIDC_PROJECT_ID},
        ("org_id", "project_id"),
    ),
    _cap(
        "circleci.update_project_oidc_claims",
        "Set the OIDC token audience or TTL for one project.",
        {
            "org_id": _org_id_prop(),
            "project_id": _OIDC_PROJECT_ID,
            "audience": _OIDC_AUDIENCE,
            "ttl": _OIDC_TTL,
        },
        ("org_id", "project_id"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_project_oidc_claims",
        "Remove a project's OIDC custom claims so the org values apply.",
        {
            "org_id": _org_id_prop(),
            "project_id": _OIDC_PROJECT_ID,
            "claims": _OIDC_CLAIM_NAMES,
        },
        ("org_id", "project_id", "claims"),
        destructive=True,
    ),
]

# --- Policy management (config policies) --------------------------------------
_POLICY_OWNER = {
    **_org_id_prop(),
    "description": "Organization UUID that owns the policies, from list_followed_projects",
}
_POLICY_CONTEXT = _str(
    "Policy context; config is the only one CircleCI offers",
    enum=["config"],
    default="config",
)


def _decision_id_prop():
    return _ref(
        "circleci.list_policy_decisions",
        "Decision id from list_policy_decisions",
        depends_on=("owner_id",),
        value_path="$.decisions[*].id",
        label_path="$.decisions[*].created_at",
        fmt="uuid",
    )


CAPABILITIES += [
    _cap(
        "circleci.list_policy_decisions",
        "Audit log of config policy decisions made for an organization.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "status": _str(
                "Only decisions with this status, such as PASS or HARD_FAIL"
            ),
            "after": _str(
                "Only decisions made after this ISO 8601 time", format="date-time"
            ),
            "before": _str(
                "Only decisions made before this ISO 8601 time", format="date-time"
            ),
            "branch": _str("Only decisions for this branch"),
            "project_id": _uuid("Only decisions for this project UUID"),
            "build_number": _str("Only decisions for this build number"),
            "offset": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of decisions to skip, for paging",
            },
        },
        ("owner_id",),
    ),
    _cap(
        "circleci.get_policy_decision",
        "One policy decision with its rules, failures and metadata.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "decision_id": _decision_id_prop(),
        },
        ("owner_id", "decision_id"),
    ),
    _cap(
        "circleci.get_policy_decision_bundle",
        "The policy bundle that was in force when a decision was made.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "decision_id": _decision_id_prop(),
        },
        ("owner_id", "decision_id"),
    ),
    _cap(
        "circleci.make_policy_decision",
        "Evaluate a config against the org's policies without running anything.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "input": _str("Config YAML to evaluate"),
            "metadata": {
                "type": "object",
                "description": "Extra data the policies can read, such as project_id or branch",
            },
        },
        ("owner_id", "input"),
    ),
    _cap(
        "circleci.get_policy_decision_settings",
        "Whether config policy evaluation is turned on for an organization.",
        {"owner_id": _POLICY_OWNER, "policy_context": _POLICY_CONTEXT},
        ("owner_id",),
    ),
    _cap(
        "circleci.update_policy_decision_settings",
        "Turn config policy evaluation on or off for an organization.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "enabled": {
                "type": "boolean",
                "description": "true to enforce policies on every pipeline",
            },
        },
        ("owner_id", "enabled"),
        destructive=True,
    ),
    _cap(
        "circleci.get_policy_bundle",
        "Every policy document currently in an organization's bundle.",
        {"owner_id": _POLICY_OWNER, "policy_context": _POLICY_CONTEXT},
        ("owner_id",),
    ),
    _cap(
        "circleci.create_policy_bundle",
        "Replace the org's policy bundle. Policies left out are deleted.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "policies": {
                "type": "object",
                "description": "Map of policy file name to its Rego source",
                "additionalProperties": {"type": "string"},
            },
            "dry": {
                "type": "boolean",
                "description": "Only report what would change; do not save",
            },
        },
        ("owner_id", "policies"),
        destructive=True,
    ),
    _cap(
        "circleci.get_policy_document",
        "One policy document's Rego source and author.",
        {
            "owner_id": _POLICY_OWNER,
            "policy_context": _POLICY_CONTEXT,
            "policy_name": _str("Policy name from get_policy_bundle"),
        },
        ("owner_id", "policy_name"),
    ),
]


# --- Groups, usage exports and OpenTelemetry exporters ------------------------
def _group_id_prop():
    return _ref(
        "circleci.list_groups",
        "Group id from list_groups",
        depends_on=("org_id",),
        fmt="uuid",
    )


CAPABILITIES += [
    _cap(
        "circleci.list_groups",
        "Groups in an organization, used for context restrictions and access.",
        {
            "org_id": _org_id_prop(),
            "limit": {
                "type": "integer",
                "minimum": 1,
                "description": "Groups per page",
            },
            "page_token": _page_token(),
        },
        ("org_id",),
    ),
    _cap(
        "circleci.get_group",
        "One group's name and description.",
        {"org_id": _org_id_prop(), "group_id": _group_id_prop()},
        ("org_id", "group_id"),
    ),
    _cap(
        "circleci.create_group",
        "Create a group in an organization.",
        {
            "org_id": _org_id_prop(),
            "name": _str("Name for the new group"),
            "description": _str("What the group is for"),
        },
        ("org_id", "name"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_group",
        "Delete a group. Context restrictions that use it stop matching.",
        {"org_id": _org_id_prop(), "group_id": _group_id_prop()},
        ("org_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "circleci.create_usage_export",
        "Start a CSV export of credit usage for a date range of up to 32 days.",
        {
            "org_id": _org_id_prop(),
            "start": _str("Start of the range as an ISO 8601 time", format="date-time"),
            "end": _str("End of the range as an ISO 8601 time", format="date-time"),
            "shared_org_ids": {
                "type": "array",
                "items": {"type": "string", "format": "uuid"},
                "description": "Other org UUIDs on the same plan to include",
            },
        },
        ("org_id", "start", "end"),
        destructive=True,
    ),
    _cap(
        "circleci.get_usage_export",
        "Status of a usage export and its download URLs once completed.",
        {
            "org_id": _org_id_prop(),
            "usage_export_job_id": _uuid("Export job id from create_usage_export"),
        },
        ("org_id", "usage_export_job_id"),
    ),
    _cap(
        "circleci.list_otel_exporters",
        "OpenTelemetry exporters that stream an org's job traces. Headers are dropped.",
        {"org_id": _org_id_prop()},
        ("org_id",),
    ),
    _cap(
        "circleci.create_otel_exporter",
        "Stream an org's job traces to an OTLP endpoint.",
        {
            "org_id": _org_id_prop(),
            "endpoint": _str(
                "OTLP receiver host and port, such as otel.example.com:4317"
            ),
            "protocol": _str("OTLP transport", enum=["grpc", "http"]),
            "insecure": {
                "type": "boolean",
                "description": "Send without TLS; only for trusted networks",
            },
            "headers": {
                "type": "object",
                "description": "Headers sent with each export, such as an API key header",
                "additionalProperties": {"type": "string"},
            },
        },
        ("org_id", "endpoint", "protocol"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_otel_exporter",
        "Stop streaming traces to an OpenTelemetry exporter.",
        {"otel_exporter_id": _uuid("Exporter id from list_otel_exporters")},
        ("otel_exporter_id",),
        destructive=True,
    ),
]

# --- Pipeline definitions and triggers ----------------------------------------
_DEF_PROJECT_ID = _uuid("Project UUID from get_project")


def _definition_id_prop():
    return _ref(
        "circleci.list_pipeline_definitions",
        "Pipeline definition id from list_pipeline_definitions",
        depends_on=("project_id",),
        fmt="uuid",
    )


_CONFIG_SOURCE = {
    "type": "object",
    "description": "Where config.yml lives: provider, repo.external_id and file_path",
    "properties": {
        "provider": _str(
            "Config host", enum=["github_app", "github_server", "circleci"]
        ),
        "repo": {
            "type": "object",
            "description": "Repository that holds the config",
            "properties": {"external_id": _str("Repository id at the VCS provider")},
        },
        "file_path": _str("Path to the config file, such as .circleci/config.yml"),
    },
}

_CHECKOUT_SOURCE = {
    "type": "object",
    "description": "Repository jobs check out: provider and repo.external_id",
    "properties": {
        "provider": _str("Code host", enum=["github_app", "github_server"]),
        "repo": {
            "type": "object",
            "description": "Repository to check out",
            "properties": {"external_id": _str("Repository id at the VCS provider")},
        },
    },
}

_EVENT_PRESETS = [
    "all-pushes",
    "only-tags",
    "default-branch-pushes",
    "only-build-prs",
    "only-open-prs",
    "only-labeled-prs",
    "only-merged-prs",
    "only-ready-for-review-prs",
    "only-build-pushes-to-non-draft-prs",
    "only-merged-or-closed-prs",
    "pr-comment-equals-run-ci",
    "non-draft-pr-opened",
    "pushes-to-merge-queues",
]


def _trigger_props(create: bool) -> dict:
    return {
        "event_source": {
            "type": "object",
            "description": (
                "Event source: provider plus repo, webhook or schedule settings"
                if create
                else "Webhook sender or schedule cron and actor to change"
            ),
        },
        "event_preset": _str("Which repo events start a pipeline", enum=_EVENT_PRESETS),
        "event_name": _str("Label for the trigger's events"),
        "checkout_ref": _str(
            "Branch or tag to check out; for webhook and schedule triggers"
        ),
        "config_ref": _str(
            "Branch or tag to read config from; for webhook and schedule triggers"
        ),
        "disabled": {
            "type": "boolean",
            "description": "true to stop the trigger from starting pipelines",
        },
        "parameters": _PIPELINE_PARAMS,
    }


def _trigger_id_prop():
    return _uuid("Trigger UUID from list_triggers")


CAPABILITIES += [
    _cap(
        "circleci.list_pipeline_definitions",
        "Pipeline definitions in a project: config source and checkout source.",
        {"project_id": _DEF_PROJECT_ID},
        ("project_id",),
    ),
    _cap(
        "circleci.get_pipeline_definition",
        "Name, config source and checkout source of a pipeline definition.",
        {
            "project_id": _DEF_PROJECT_ID,
            "pipeline_definition_id": _definition_id_prop(),
        },
        ("project_id", "pipeline_definition_id"),
    ),
    _cap(
        "circleci.create_pipeline_definition",
        "Create a pipeline definition that ties a config file to a repo.",
        {
            "project_id": _DEF_PROJECT_ID,
            "name": _str("Name for the pipeline definition"),
            "description": _str("What the pipeline is for"),
            "config_source": _CONFIG_SOURCE,
            "checkout_source": _CHECKOUT_SOURCE,
        },
        ("project_id", "name", "config_source", "checkout_source"),
        destructive=True,
    ),
    _cap(
        "circleci.update_pipeline_definition",
        "Rename a pipeline definition or change its config path or checkout repo.",
        {
            "project_id": _DEF_PROJECT_ID,
            "pipeline_definition_id": _definition_id_prop(),
            "name": _str("New name"),
            "description": _str("New description"),
            "config_source": {
                "type": "object",
                "description": "New config file_path",
                "properties": {"file_path": _str("Path to the config file")},
            },
            "checkout_source": _CHECKOUT_SOURCE,
        },
        ("project_id", "pipeline_definition_id"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_pipeline_definition",
        "Delete a pipeline definition and its triggers.",
        {
            "project_id": _DEF_PROJECT_ID,
            "pipeline_definition_id": _definition_id_prop(),
        },
        ("project_id", "pipeline_definition_id"),
        destructive=True,
    ),
    _cap(
        "circleci.list_triggers",
        "Triggers that start a pipeline definition. Webhook URLs are dropped.",
        {
            "project_id": _DEF_PROJECT_ID,
            "pipeline_definition_id": _definition_id_prop(),
        },
        ("project_id", "pipeline_definition_id"),
    ),
    _cap(
        "circleci.get_trigger",
        "One trigger. Webhook URLs are dropped because they carry a secret.",
        {"project_id": _DEF_PROJECT_ID, "trigger_id": _trigger_id_prop()},
        ("project_id", "trigger_id"),
    ),
    _cap(
        "circleci.create_trigger",
        "Add a repo event, webhook or schedule trigger to a pipeline definition.",
        {
            "project_id": _DEF_PROJECT_ID,
            "pipeline_definition_id": _definition_id_prop(),
            **_trigger_props(create=True),
        },
        ("project_id", "pipeline_definition_id", "event_source"),
        destructive=True,
    ),
    _cap(
        "circleci.update_trigger",
        "Change a trigger's preset, refs, schedule, parameters or disabled state.",
        {
            "project_id": _DEF_PROJECT_ID,
            "trigger_id": _trigger_id_prop(),
            **_trigger_props(create=False),
        },
        ("project_id", "trigger_id"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_trigger",
        "Delete a trigger. Its events stop starting pipelines.",
        {"project_id": _DEF_PROJECT_ID, "trigger_id": _trigger_id_prop()},
        ("project_id", "trigger_id"),
        destructive=True,
    ),
]

# --- Deploys and rollbacks ----------------------------------------------------
_DEPLOY_PAGE_SIZE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Results per page; defaults to 50",
}


def _environment_id_prop(
    description: str = "Environment UUID from list_deploy_environments",
):
    return _uuid(description)


def _component_id_prop():
    return _uuid("Component UUID from list_deploy_components")


CAPABILITIES += [
    _cap(
        "circleci.list_deploy_environments",
        "Deploy environments registered in an organization.",
        {
            "org_id": _org_id_prop(),
            "page_size": _DEPLOY_PAGE_SIZE,
            "page_token": _page_token(),
        },
        ("org_id",),
    ),
    _cap(
        "circleci.get_deploy_environment",
        "One deploy environment with its labels.",
        {"environment_id": _environment_id_prop()},
        ("environment_id",),
    ),
    _cap(
        "circleci.list_deploy_components",
        "Deployable components (services) in an organization or project.",
        {
            "org_id": _org_id_prop(),
            "project_id": _uuid(
                "Only components of this project UUID, from get_project"
            ),
            "page_size": _DEPLOY_PAGE_SIZE,
            "page_token": _page_token(),
        },
        ("org_id",),
    ),
    _cap(
        "circleci.get_deploy_component",
        "One deploy component with its release count.",
        {"component_id": _component_id_prop()},
        ("component_id",),
    ),
    _cap(
        "circleci.list_deploy_component_versions",
        "Versions of a component and where each one is live.",
        {
            "component_id": _component_id_prop(),
            "environment_id": _environment_id_prop(
                "Only versions in this environment UUID, from list_deploy_environments"
            ),
            "page_token": _page_token(),
        },
        ("component_id",),
    ),
    _cap(
        "circleci.rollback_project",
        "Roll a deployed component back to an earlier version.",
        {
            "project_id": _uuid("Project UUID from get_project"),
            "component_name": _str("Component name from list_deploy_components"),
            "environment_name": _str("Environment name from list_deploy_environments"),
            "current_version": _str(
                "Version live now, from list_deploy_component_versions"
            ),
            "target_version": _str(
                "Version to roll back to, from list_deploy_component_versions"
            ),
            "namespace": _str("Namespace the component runs in, if any"),
            "reason": _str("Why the rollback is happening, kept in the audit trail"),
            "parameters": _PIPELINE_PARAMS,
        },
        (
            "project_id",
            "component_name",
            "environment_name",
            "current_version",
            "target_version",
        ),
        destructive=True,
    ),
]

# --- API v1.1: followed projects, job history, step logs and SSH keys --------
_JOB_NUMBER = {
    "type": "integer",
    "minimum": 1,
    "description": "Job number from list_project_jobs or list_workflow_jobs",
}

_JOB_LIST_PROPS = {
    "limit": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": "Jobs to return; CircleCI defaults to 30",
    },
    "offset": {
        "type": "integer",
        "minimum": 0,
        "description": "Jobs to skip, for paging past the first page",
    },
}

_JOB_FILTER = _str(
    "Only jobs in this state",
    enum=["completed", "successful", "failed", "running"],
)

CAPABILITIES += [
    _cap(
        "circleci.list_projects",
        "Projects the caller follows, with full <vcs>/<org>/<repo> slugs and branch names.",
        {},
    ),
    _cap(
        "circleci.follow_project",
        "Follow a project so it shows in list_projects and sends notifications.",
        {"project_slug": _str("Project slug like gh/acme/api, from the VCS repo path")},
        ("project_slug",),
        destructive=True,
    ),
    _cap(
        "circleci.list_recent_jobs",
        "Most recent jobs across every project the caller follows.",
        dict(_JOB_LIST_PROPS),
    ),
    _cap(
        "circleci.list_project_jobs",
        "Recent jobs for one project, newest first, optionally on one branch.",
        {
            "project_slug": _project_slug_prop(),
            "branch": _str(
                "Only jobs on this branch, from the branches list in list_projects"
            ),
            "filter": _JOB_FILTER,
            **_JOB_LIST_PROPS,
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.get_job_steps",
        "Steps of one job with each action's status, exit code and timing.",
        {"project_slug": _project_slug_prop(), "job_number": _JOB_NUMBER},
        ("project_slug", "job_number"),
    ),
    _cap(
        "circleci.get_job_step_output",
        "Log output of one job step, keeping the end of the log when it is long.",
        {
            "project_slug": _project_slug_prop(),
            "job_number": _JOB_NUMBER,
            "step": {
                "type": "integer",
                "minimum": 0,
                "description": "Step number from get_job_steps",
            },
            "index": {
                "type": "integer",
                "minimum": 0,
                "description": "Parallel container index from get_job_steps; defaults to 0",
            },
            "max_chars": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500000,
                "description": "Most characters of log to return; defaults to 50000",
            },
        },
        ("project_slug", "job_number", "step"),
    ),
    _cap(
        "circleci.list_latest_artifacts",
        "Artifacts of the latest job run on a project, optionally on one branch.",
        {
            "project_slug": _project_slug_prop(),
            "branch": _str(
                "Branch to look on; defaults to the project's default branch"
            ),
            "filter": _JOB_FILTER,
        },
        ("project_slug",),
    ),
    _cap(
        "circleci.create_ssh_key",
        "Add an SSH private key that jobs use to reach an external host.",
        {
            "project_slug": _project_slug_prop(),
            "hostname": _str("Host the key is for, like deploy.example.com"),
            "private_key": _str(
                "PEM private key without a passphrase, supplied by the operator"
            ),
        },
        ("project_slug", "hostname", "private_key"),
        destructive=True,
    ),
    _cap(
        "circleci.delete_ssh_key",
        "Remove an additional SSH key from a project.",
        {
            "project_slug": _project_slug_prop(),
            "fingerprint": _str(
                "MD5 or SHA256 fingerprint of the key, from project settings"
            ),
            "hostname": _str(
                "Host the key was added for, as shown in project settings"
            ),
        },
        ("project_slug", "fingerprint", "hostname"),
        destructive=True,
    ),
]
