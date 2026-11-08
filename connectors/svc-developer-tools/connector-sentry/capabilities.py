"""Sentry connector capability declarations.

Auth: User Auth Token (FlowAPIKey). Credentials shape:
``{"auth_token": "<token>", "organization_slug": "<slug>"}``.

Sentry's User Auth Tokens carry user-selected scopes (``org:read``,
``project:read``, ``event:read``, ``event:write``, ``project:releases``).
The platform doesn't request them at install time, so ``required_scopes``
is left empty and capability-level deny is the permissioning lever. The
capability catalog in SCHEMA.md lists the least privileged scope each
capability needs.
"""


def _project_slug_prop():
    return {
        "type": "string",
        "description": "Project slug from sentry.list_projects",
        "x-enum-from": "sentry.list_projects",
        "x-enum-value-path": "$.projects[*].slug",
        "x-enum-label-path": "$.projects[*].name",
    }


_STATS_PERIOD_ENUM = ["1h", "24h", "7d", "14d", "30d", "90d"]
_HEALTH_PERIOD_ENUM = ["1h", "1d", "24h", "2d", "48h", "7d", "14d", "30d", "90d"]
_DATASET_ENUM = [
    "errors",
    "logs",
    "profile_functions",
    "spans",
    "tracemetrics",
    "uptime_results",
]
_ORG_ROLE_ENUM = ["billing", "member", "manager", "owner", "admin"]
_EXTERNAL_PROVIDER_ENUM = [
    "github",
    "github_enterprise",
    "jira_server",
    "slack",
    "slack_staging",
    "perforce",
    "gitlab",
    "cursor_origin",
    "msteams",
    "custom_scm",
]


def _enum_ref(capability: str, value_path: str, label_path: str, description: str):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": capability,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }


def _project_scoped_ref(
    capability: str, value_path: str, label_path: str, description: str
):
    return {
        **_enum_ref(capability, value_path, label_path, description),
        "x-enum-from-args": {"project_slug": "$param:project_slug"},
        "x-enum-depends-on": ["project_slug"],
    }


def _team_slug_prop():
    return _enum_ref(
        "sentry.list_teams",
        "$.teams[*].slug",
        "$.teams[*].name",
        "Team slug from sentry.list_teams",
    )


def _member_id_prop():
    return _enum_ref(
        "sentry.list_organization_members",
        "$.members[*].id",
        "$.members[*].email",
        "Organization member ID from sentry.list_organization_members",
    )


def _version_prop():
    return _enum_ref(
        "sentry.list_releases",
        "$.releases[*].version",
        "$.releases[*].version",
        "Release version from sentry.list_releases",
    )


def _monitor_slug_prop():
    return _enum_ref(
        "sentry.list_monitors",
        "$.monitors[*].slug",
        "$.monitors[*].name",
        "Cron monitor slug from sentry.list_monitors",
    )


def _dashboard_id_prop():
    return _enum_ref(
        "sentry.list_dashboards",
        "$.dashboards[*].id",
        "$.dashboards[*].title",
        "Dashboard ID from sentry.list_dashboards",
    )


def _saved_query_id_prop():
    return _enum_ref(
        "sentry.list_saved_queries",
        "$.saved_queries[*].id",
        "$.saved_queries[*].name",
        "Saved query ID from sentry.list_saved_queries",
    )


def _integration_id_prop():
    return _enum_ref(
        "sentry.list_integrations",
        "$.integrations[*].id",
        "$.integrations[*].name",
        "Installed integration ID from sentry.list_integrations",
    )


def _repo_id_prop():
    return _enum_ref(
        "sentry.list_repositories",
        "$.repositories[*].id",
        "$.repositories[*].name",
        "Repository ID from sentry.list_repositories",
    )


def _code_mapping_id_prop():
    return _enum_ref(
        "sentry.list_code_mappings",
        "$.code_mappings[*].id",
        "$.code_mappings[*].stackRoot",
        "Code mapping ID from sentry.list_code_mappings",
    )


def _detector_id_prop():
    return _enum_ref(
        "sentry.list_detectors",
        "$.detectors[*].id",
        "$.detectors[*].name",
        "Monitor (detector) ID from sentry.list_detectors",
    )


def _workflow_id_prop():
    return _enum_ref(
        "sentry.list_workflows",
        "$.workflows[*].id",
        "$.workflows[*].name",
        "Alert (workflow) ID from sentry.list_workflows",
    )


def _notification_action_id_prop():
    return _enum_ref(
        "sentry.list_notification_actions",
        "$.actions[*].id",
        "$.actions[*].serviceType",
        "Notification action ID from sentry.list_notification_actions",
    )


def _key_id_prop():
    return _project_scoped_ref(
        "sentry.list_project_keys",
        "$.keys[*].id",
        "$.keys[*].name",
        "Client key ID from sentry.list_project_keys",
    )


def _hook_id_prop():
    return _project_scoped_ref(
        "sentry.list_service_hooks",
        "$.hooks[*].id",
        "$.hooks[*].url",
        "Service hook ID from sentry.list_service_hooks",
    )


def _environment_name_prop():
    return _project_scoped_ref(
        "sentry.list_environments",
        "$.environments[*].name",
        "$.environments[*].name",
        "Environment name from sentry.list_environments",
    )


def _issue_id_prop():
    return {
        "type": "string",
        "description": "Issue ID from sentry.list_issues or sentry.list_organization_issues",
    }


def _issue_ids_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": 100,
        "description": "Issue IDs from sentry.list_organization_issues",
    }


def _event_id_prop():
    return {
        "type": "string",
        "description": "32-character event ID from sentry.list_issue_events",
    }


def _replay_id_prop():
    return {
        "type": "string",
        "description": "Replay ID from sentry.list_replays",
    }


def _cursor_prop():
    return {
        "type": "string",
        "description": "Pagination cursor from the next_cursor of a previous call",
    }


def _per_page_prop(default: int = 25):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": default,
        "description": "Maximum number of rows to return per page",
    }


def _projects_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": "Project IDs or slugs to filter by, from sentry.list_projects",
    }


def _environments_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": "Environment names to filter by, from sentry.list_environments",
    }


def _stats_period_prop():
    return {
        "type": "string",
        "pattern": "^[0-9]+[smhdw]$",
        "description": "Relative time range such as 24h or 14d; overrides start and end",
    }


def _start_prop():
    return {
        "type": "string",
        "description": "Start of the time range in ISO 8601 format",
    }


def _end_prop():
    return {
        "type": "string",
        "description": "End of the time range in ISO 8601 format",
    }


def _str(description: str, **extra):
    return {"type": "string", "description": description, **extra}


def _bool(description: str):
    return {"type": "boolean", "description": description}


def _int(description: str, **extra):
    return {"type": "integer", "description": description, **extra}


def _str_list(description: str, **extra):
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": description,
        **extra,
    }


def _obj(description: str):
    return {"type": "object", "description": description}


def _obj_list(description: str):
    return {"type": "array", "items": {"type": "object"}, "description": description}


_VISIBILITY_PROP = {
    "type": "string",
    "enum": ["all", "hidden", "visible"],
    "description": "Environment visibility filter; Sentry defaults to visible",
}

_ISSUE_MUTATION_EXTRA_PROPS = {
    "statusDetails": _obj(
        "Resolution details such as inRelease, inNextRelease or inCommit"
    ),
    "substatus": {
        "type": "string",
        "enum": [
            "archived_until_escalating",
            "archived_until_condition_met",
            "archived_forever",
            "escalating",
            "ongoing",
            "regressed",
            "new",
        ],
        "description": "New substatus, used with status archived or unresolved",
    },
    "priority": {
        "type": "string",
        "enum": ["low", "medium", "high"],
        "description": "New issue priority",
    },
    "hasSeen": _bool("Mark the issue as seen by the token owner"),
    "inbox": _bool("Mark the issue as reviewed by the token owner"),
    "ignoreDuration": _int("Archive for this many minutes", minimum=1),
    "ignoreCount": _int("Archive until seen this many more times", minimum=1),
    "ignoreWindow": _int("Window in minutes for ignoreCount", minimum=1),
    "ignoreUserCount": _int(
        "Archive until this many more users are affected", minimum=1
    ),
    "ignoreUserWindow": _int("Window in minutes for ignoreUserCount", minimum=1),
}


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "sentry",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES = [
    # --- Projects / Teams / Org members ---
    {
        "capability_id": "sentry.list_projects",
        "provider": "sentry",
        "description": "List projects in the organization. Resolver source for project_slug.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional name/slug substring filter",
                },
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.list_teams",
        "provider": "sentry",
        "description": "List teams in the organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional team name or slug filter",
                },
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.list_organization_members",
        "provider": "sentry",
        "description": "Read users in the org. Useful for resolving assignees.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Filter by email/name",
                },
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    # --- Issues (read) ---
    {
        "capability_id": "sentry.list_issues",
        "provider": "sentry",
        "description": (
            "Query issues with Sentry's search syntax "
            "(e.g. 'is:unresolved level:error'). Resolver source for issue_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "query": {
                    "type": "string",
                    "description": "Sentry issue search query",
                    "default": "is:unresolved",
                },
                "statsPeriod": {
                    "type": "string",
                    "enum": _STATS_PERIOD_ENUM,
                    "default": "24h",
                },
                "sort": {
                    "type": "string",
                    "enum": ["date", "new", "priority", "freq", "user"],
                    "default": "date",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "cursor": {"type": "string"},
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.get_issue",
        "provider": "sentry",
        "description": "Fetch full issue detail including tags and last event summary",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {
                    "type": "string",
                    "description": "Sentry issue id (numeric or short id)",
                },
            },
            "required": ["issue_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.list_issue_events",
        "provider": "sentry",
        "description": "Paginate events (occurrences) for an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "full": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include full event payload",
                },
                "query": {
                    "type": "string",
                    "description": "Optional Sentry search query to filter events",
                },
                "environment": _environments_prop(),
                "statsPeriod": _stats_period_prop(),
                "start": _start_prop(),
                "end": _end_prop(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "cursor": {"type": "string"},
            },
            "required": ["issue_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.get_event",
        "provider": "sentry",
        "description": "Get a single event with stack trace, breadcrumbs, tags, request data",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "event_id": {
                    "type": "string",
                    "description": "32-char hex event id",
                },
            },
            "required": ["project_slug", "event_id"],
        },
        "required_scopes": [],
    },
    # --- Issues (write) ---
    {
        "capability_id": "sentry.update_issue",
        "provider": "sentry",
        "description": "Resolve, ignore, archive, reassign, bookmark, or subscribe to an issue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": [
                        "resolved",
                        "resolvedInNextRelease",
                        "unresolved",
                        "ignored",
                        "archived",
                    ],
                },
                "assignedTo": {
                    "type": "string",
                    "description": "Username, email, or 'team:<slug>'",
                },
                "isBookmarked": {"type": "boolean"},
                "isSubscribed": {"type": "boolean"},
                "isPublic": {"type": "boolean"},
                **_ISSUE_MUTATION_EXTRA_PROPS,
            },
            "required": ["issue_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.delete_issue",
        "provider": "sentry",
        "description": "Permanently delete an issue and all its events. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
            },
            "required": ["issue_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.add_issue_comment",
        "provider": "sentry",
        "description": "Post a comment / activity note on an issue",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id": {"type": "string"},
                "text": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 4000,
                },
            },
            "required": ["issue_id", "text"],
        },
        "required_scopes": [],
    },
    # --- Releases ---
    {
        "capability_id": "sentry.list_releases",
        "provider": "sentry",
        "description": "List recent releases for the org, optionally filtered to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": {
                    "type": "string",
                    "description": "Filter to a single project (slug)",
                    "x-enum-from": "sentry.list_projects",
                    "x-enum-value-path": "$.projects[*].slug",
                    "x-enum-label-path": "$.projects[*].name",
                },
                "query": {
                    "type": "string",
                    "description": "Version substring filter",
                },
                "sort": {
                    "type": "string",
                    "enum": ["date", "sessions", "users", "crash_free_users"],
                    "default": "date",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "environment": _environments_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.get_release",
        "provider": "sentry",
        "description": "Detail on a single release including deploys and commit metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version": {
                    "type": "string",
                    "description": "Release version (e.g. 'frontend@2.3.4')",
                },
                "project": {
                    **_project_slug_prop(),
                    "description": "Optional project slug to scope health data, from sentry.list_projects",
                },
                "health": {
                    "type": "boolean",
                    "description": "Include release health data",
                },
                "adoptionStages": {
                    "type": "boolean",
                    "description": "Include adoption stages per project",
                },
                "summaryStatsPeriod": {
                    "type": "string",
                    "enum": _HEALTH_PERIOD_ENUM,
                    "description": "Period for summary stats",
                },
                "healthStatsPeriod": {
                    "type": "string",
                    "enum": _HEALTH_PERIOD_ENUM,
                    "description": "Period for health stats",
                },
            },
            "required": ["version"],
        },
        "required_scopes": [],
    },
    # --- Project metadata ---
    {
        "capability_id": "sentry.list_alert_rules",
        "provider": "sentry",
        "description": "Read configured issue alert rules for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.list_environments",
        "provider": "sentry",
        "description": "List active environments for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_slug": _project_slug_prop(),
                "visibility": _VISIBILITY_PROP,
            },
            "required": ["project_slug"],
        },
        "required_scopes": [],
    },
    # --- Release deploys ---
    {
        "capability_id": "sentry.list_release_deploys",
        "provider": "sentry",
        "description": "List deploys recorded against a release",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version": {
                    "type": "string",
                    "description": "Release version (e.g. 'frontend@2.3.4')",
                },
            },
            "required": ["version"],
        },
        "required_scopes": [],
    },
    # --- Monitors / dashboards ---
    {
        "capability_id": "sentry.list_monitors",
        "provider": "sentry",
        "description": "List Sentry Cron Monitors (heartbeat / scheduled-job watchers)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project": {
                    "type": "string",
                    "description": "Filter to a project slug",
                    "x-enum-from": "sentry.list_projects",
                    "x-enum-value-path": "$.projects[*].slug",
                    "x-enum-label-path": "$.projects[*].name",
                },
                "environment": _environments_prop(),
                "owner": {
                    "type": "string",
                    "description": "Owner filter as user:<id> or team:<id>",
                },
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "sentry.list_dashboards",
        "provider": "sentry",
        "description": "List custom dashboards in the org",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional dashboard title filter",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort field such as title, dateCreated or mostPopular",
                },
                "per_page": _per_page_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    # --- Discover / search ---
    {
        "capability_id": "sentry.search_events",
        "provider": "sentry",
        "description": "Discover query — search events across projects with arbitrary fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Sentry discover query",
                },
                "field": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Fields to return (e.g. ['title','count()','user.id'])",
                },
                "project": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project slugs/ids to filter",
                },
                "statsPeriod": {
                    "type": "string",
                    "enum": _STATS_PERIOD_ENUM,
                    "default": "24h",
                },
                "sort": {"type": "string"},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "dataset": {
                    "type": "string",
                    "enum": _DATASET_ENUM,
                    "description": "Dataset to query; Sentry picks its default when omitted",
                },
                "environment": _environments_prop(),
                "start": _start_prop(),
                "end": _end_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
    },
]

# --- Organizations ---
CAPABILITIES += [
    _cap(
        "sentry.list_organizations",
        "List organizations the auth token can access",
        {
            "query": _str("Optional organization name or slug filter"),
            "owner": _bool("Only return organizations the token owner owns"),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_organization",
        "Get details for the connected organization",
        {
            "detailed": {
                "type": "string",
                "enum": ["0", "1"],
                "description": "Set to 0 to omit projects and teams from the response",
            },
        },
    ),
    _cap(
        "sentry.update_organization",
        "Update settings of the connected organization",
        {
            "name": _str("New organization name"),
            "slug": _str("New unique organization slug"),
            "defaultRole": {
                "type": "string",
                "enum": ["member", "admin", "manager", "owner"],
                "description": "Default role for new members",
            },
            "openMembership": _bool("Allow members to join any team freely"),
            "eventsMemberAdmin": _bool("Allow members to delete events"),
            "alertsMemberWrite": _bool("Allow members to create and edit alerts"),
            "attachmentsRole": {
                "type": "string",
                "enum": ["member", "admin", "manager", "owner"],
                "description": "Role required to download event attachments",
            },
            "debugFilesRole": {
                "type": "string",
                "enum": ["member", "admin", "manager", "owner"],
                "description": "Role required to download debug files and source maps",
            },
            "require2FA": _bool("Require two-factor authentication for all members"),
            "allowSharedIssues": _bool("Allow sharing limited issue details publicly"),
            "enhancedPrivacy": _bool("Limit personal data shown in notifications"),
            "scrapeJavaScript": _bool(
                "Let Sentry fetch missing JavaScript source context"
            ),
            "storeCrashReports": {
                "type": "integer",
                "enum": [0, 1, 5, 10, 20, 50, 100, -1],
                "description": "Native crash reports stored per issue; -1 means unlimited",
            },
            "allowJoinRequests": _bool(
                "Allow users to request to join the organization"
            ),
            "dataScrubber": _bool("Require server-side data scrubbing on all projects"),
            "dataScrubberDefaults": _bool("Apply default scrubbers on all projects"),
            "sensitiveFields": _str_list("Extra field names to scrub on all projects"),
            "safeFields": _str_list("Field names the data scrubber should ignore"),
            "scrubIPAddresses": _bool("Do not store IP addresses on new events"),
            "isEarlyAdopter": _bool("Opt in to features before general release"),
            "hideAiFeatures": _bool("Hide AI features from the organization"),
            "cancelDeletion": _bool("Restore an organization pending deletion"),
        },
        destructive=True,
    ),
    _cap(
        "sentry.resolve_short_id",
        "Resolve an issue short ID such as WEB-12 to its issue and project",
        {"short_id": _str("Issue short ID shown in Sentry, such as WEB-12")},
        required=("short_id",),
    ),
    _cap(
        "sentry.resolve_event_id",
        "Find the project and issue that an event ID belongs to",
        {"event_id": _event_id_prop()},
        required=("event_id",),
    ),
    _cap(
        "sentry.get_organization_stats",
        "Query event and attachment usage stats grouped by outcome, category or project",
        {
            "field": {
                "type": "string",
                "enum": ["sum(quantity)", "sum(times_seen)"],
                "default": "sum(quantity)",
                "description": "Aggregate to compute; quantity counts events or bytes",
            },
            "groupBy": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["outcome", "category", "reason", "project"],
                },
                "default": ["outcome"],
                "description": "Dimensions to group the series by",
            },
            "statsPeriod": _stats_period_prop(),
            "interval": _str("Series resolution such as 1h or 1d"),
            "start": _start_prop(),
            "end": _end_prop(),
            "project": _str_list("Project IDs to filter by, from sentry.list_projects"),
            "category": {
                "type": "string",
                "enum": [
                    "error",
                    "transaction",
                    "attachment",
                    "replay",
                    "profile",
                    "profile_duration",
                    "profile_duration_ui",
                    "profile_chunk",
                    "profile_chunk_ui",
                    "monitor",
                ],
                "description": "Data category to filter by",
            },
            "outcome": {
                "type": "string",
                "enum": [
                    "accepted",
                    "filtered",
                    "rate_limited",
                    "invalid",
                    "abuse",
                    "client_discard",
                    "cardinality_limited",
                ],
                "description": "Outcome to filter by",
            },
            "reason": _str("Drop or filter reason to filter by"),
        },
    ),
    _cap(
        "sentry.get_organization_stats_summary",
        "Summarize usage stats per project for the organization",
        {
            "field": {
                "type": "string",
                "enum": ["sum(quantity)", "sum(times_seen)"],
                "default": "sum(quantity)",
                "description": "Aggregate to compute; quantity counts events or bytes",
            },
            "statsPeriod": _stats_period_prop(),
            "interval": _str("Series resolution such as 1h or 1d"),
            "start": _start_prop(),
            "end": _end_prop(),
            "project": _str_list("Project IDs to filter by, from sentry.list_projects"),
            "category": {
                "type": "string",
                "enum": ["error", "transaction", "attachment", "replays", "profiles"],
                "description": "Data category to filter by",
            },
            "outcome": {
                "type": "string",
                "enum": [
                    "accepted",
                    "filtered",
                    "rate_limited",
                    "invalid",
                    "abuse",
                    "client_discard",
                    "cardinality_limited",
                ],
                "description": "Outcome to filter by",
            },
            "reason": _str("Drop or filter reason to filter by"),
        },
    ),
    _cap(
        "sentry.list_repositories",
        "List source code repositories connected to the organization",
        {
            "query": _str("Optional repository name filter"),
            "status": {
                "type": "string",
                "enum": ["active", "deleted"],
                "description": "Repository status; Sentry defaults to active",
            },
            "integration_id": _str("Only repositories from this integration ID"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.list_repository_commits",
        "List commits Sentry has recorded for a repository",
        {"repo_id": _repo_id_prop(), "cursor": _cursor_prop()},
        required=("repo_id",),
    ),
    _cap(
        "sentry.list_organization_project_keys",
        "List client keys (DSNs) across all projects; secret halves are removed",
        {
            "team": _team_slug_prop(),
            "status": {
                "type": "string",
                "enum": ["active", "inactive"],
                "description": "Only keys with this status",
            },
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.list_organization_environments",
        "List environments used across the organization",
        {"visibility": _VISIBILITY_PROP},
    ),
    _cap(
        "sentry.list_relay_usage",
        "List Relays that have connected to the organization",
        {},
    ),
]

# --- Organization members ---
CAPABILITIES += [
    _cap(
        "sentry.get_organization_member",
        "Get an organization member including roles and team memberships",
        {"member_id": _member_id_prop()},
        required=("member_id",),
    ),
    _cap(
        "sentry.add_organization_member",
        "Invite a user to the organization by email",
        {
            "email": _str("Email address to invite", format="email"),
            "orgRole": {
                "type": "string",
                "enum": _ORG_ROLE_ENUM,
                "default": "member",
                "description": "Organization role for the new member",
            },
            "teamRoles": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "teamSlug": _str("Team slug from sentry.list_teams"),
                        "role": {
                            "type": "string",
                            "enum": ["contributor", "admin"],
                            "description": "Role within the team",
                        },
                    },
                    "required": ["teamSlug"],
                },
                "description": "Teams to add the member to, with a team role each",
            },
            "sendInvite": _bool("Send the invitation email; Sentry defaults to true"),
            "reinvite": _bool("Re-send the invite if the user was already invited"),
        },
        required=("email",),
        destructive=True,
    ),
    _cap(
        "sentry.update_organization_member",
        "Change a member's organization role or team roles",
        {
            "member_id": _member_id_prop(),
            "orgRole": {
                "type": "string",
                "enum": _ORG_ROLE_ENUM,
                "description": "New organization role",
            },
            "teamRoles": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "teamSlug": _str("Team slug from sentry.list_teams"),
                        "role": {
                            "type": "string",
                            "enum": ["contributor", "admin"],
                            "description": "Role within the team",
                        },
                    },
                    "required": ["teamSlug"],
                },
                "description": "Full list of team memberships and roles to set",
            },
        },
        required=("member_id",),
        destructive=True,
    ),
    _cap(
        "sentry.delete_organization_member",
        "Remove a member from the organization",
        {"member_id": _member_id_prop()},
        required=("member_id",),
        destructive=True,
    ),
    _cap(
        "sentry.add_member_to_team",
        "Add an organization member to a team, granting access to the team's projects",
        {"member_id": _member_id_prop(), "team_slug": _team_slug_prop()},
        required=("member_id", "team_slug"),
        destructive=True,
    ),
    _cap(
        "sentry.update_member_team_role",
        "Change a member's role within a team",
        {
            "member_id": _member_id_prop(),
            "team_slug": _team_slug_prop(),
            "teamRole": {
                "type": "string",
                "enum": ["contributor", "admin"],
                "description": "New team role",
            },
        },
        required=("member_id", "team_slug", "teamRole"),
        destructive=True,
    ),
    _cap(
        "sentry.remove_member_from_team",
        "Remove a member from a team, revoking access granted through that team",
        {"member_id": _member_id_prop(), "team_slug": _team_slug_prop()},
        required=("member_id", "team_slug"),
        destructive=True,
    ),
]

# --- Teams ---
CAPABILITIES += [
    _cap(
        "sentry.get_team",
        "Get details for a team",
        {
            "team_slug": _team_slug_prop(),
            "expand": _str_list("Extra data to include: projects, externalTeams"),
            "collapse": _str_list("Data to leave out: organization"),
        },
        required=("team_slug",),
    ),
    _cap(
        "sentry.create_team",
        "Create a team that projects and members can be assigned to",
        {
            "slug": _str("Unique team slug; generated from the name when omitted"),
            "name": _str("Team display name"),
        },
        destructive=True,
    ),
    _cap(
        "sentry.update_team",
        "Rename a team or change its slug",
        {
            "team_slug": _team_slug_prop(),
            "slug": _str("New unique team slug; pass the current slug to keep it"),
            "name": _str("New team display name"),
        },
        required=("team_slug", "slug"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_team",
        "Schedule a team for deletion",
        {"team_slug": _team_slug_prop()},
        required=("team_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.list_team_members",
        "List the organization members who belong to a team",
        {"team_slug": _team_slug_prop(), "cursor": _cursor_prop()},
        required=("team_slug",),
    ),
    _cap(
        "sentry.list_team_projects",
        "List projects a team has access to",
        {"team_slug": _team_slug_prop(), "cursor": _cursor_prop()},
        required=("team_slug",),
    ),
    _cap(
        "sentry.list_user_teams",
        "List teams the token owner belongs to",
        {},
    ),
]

# --- Projects ---
_PROJECT_UPDATE_PROPS = {
    "name": _str("New project name"),
    "slug": _str("New unique project slug"),
    "platform": _str("Project platform such as javascript or python"),
    "isBookmarked": _bool("Star the project for the token owner"),
    "subjectPrefix": _str("Custom prefix for alert emails"),
    "subjectTemplate": _str("Subject template for individual alert emails"),
    "resolveAge": _int(
        "Auto-resolve issues unseen for this many hours; 0 disables", minimum=0
    ),
    "highlightTags": _str_list("Tag keys to highlight on this project's issues"),
    "highlightContext": _obj("Context types mapped to the keys to highlight"),
    "defaultEnvironment": _str("Environment selected by default in the UI"),
    "verifySSL": _bool("Verify TLS certificates on outbound webhooks"),
    "dataScrubber": _bool("Scrub known sensitive values from events"),
    "dataScrubberDefaults": _bool("Also apply Sentry's default sensitive field list"),
    "sensitiveFields": _str_list("Extra field names to scrub from events"),
    "safeFields": _str_list("Field names the data scrubber should skip"),
    "scrubIPAddresses": _bool("Do not store client IP addresses"),
    "scrapeJavaScript": _bool("Let Sentry fetch source files and source maps"),
    "allowedDomains": _str_list("Origins allowed to send events; use * for any"),
    "storeCrashReports": _int(
        "Native crash reports to keep per issue; -1 is unlimited"
    ),
    "fingerprintingRules": _str("Fingerprinting rules as a newline-delimited string"),
    "groupingEnhancements": _str(
        "Stack trace grouping rules as a newline-delimited string"
    ),
    "enableAutoReleaseCreation": _bool("Create releases automatically from events"),
    "digestsMinDelay": _int("Minimum seconds before sending an issue digest email"),
    "digestsMaxDelay": _int("Maximum seconds before sending an issue digest email"),
    "autofixAutomationTuning": {
        "type": "string",
        "enum": ["off", "super_low", "low", "medium", "high", "always"],
        "description": "How aggressively Seer runs Autofix on new issues",
    },
    "seerScannerAutomation": _bool("Let Seer scan new issues automatically"),
}

_RATE_LIMIT_PROP = {
    "type": "object",
    "properties": {
        "window": _int("Window length in seconds", minimum=1),
        "count": _int("Events accepted per window", minimum=0),
    },
    "description": "Rate limit for events accepted with this key",
}

_SERVICE_HOOK_EVENTS = {
    "type": "array",
    "items": {"type": "string", "enum": ["event.alert", "event.created"]},
    "minItems": 1,
    "description": "Events that trigger the hook",
}

CAPABILITIES += [
    _cap(
        "sentry.get_project",
        "Get project settings and metadata; the security token is removed",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.create_project",
        "Create a project, owned by a team or by the token owner when no team is given",
        {
            "team_slug": {
                **_team_slug_prop(),
                "description": "Owning team slug from sentry.list_teams; omit for no team",
            },
            "name": _str("Project name"),
            "slug": _str("Unique project slug; generated from the name when omitted"),
            "platform": _str("Project platform such as javascript or python"),
            "default_rules": _bool("Create the default alert-on-every-new-issue rule"),
        },
        required=("name",),
        destructive=True,
    ),
    _cap(
        "sentry.update_project",
        "Update project settings",
        {"project_slug": _project_slug_prop(), **_PROJECT_UPDATE_PROPS},
        required=("project_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.delete_project",
        "Schedule a project and all its data for deletion",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.list_project_keys",
        "List a project's client keys (DSNs); secret halves are removed",
        {
            "project_slug": _project_slug_prop(),
            "status": {
                "type": "string",
                "enum": ["active", "inactive"],
                "description": "Only keys with this status",
            },
            "cursor": _cursor_prop(),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_project_key",
        "Get a project client key; the secret half is removed",
        {"project_slug": _project_slug_prop(), "key_id": _key_id_prop()},
        required=("project_slug", "key_id"),
    ),
    _cap(
        "sentry.create_project_key",
        "Create a client key (DSN) for a project",
        {
            "project_slug": _project_slug_prop(),
            "name": _str("Key name; generated when omitted"),
            "rateLimit": _RATE_LIMIT_PROP,
            "useCase": {
                "type": "string",
                "enum": ["user", "profiling", "tempest", "demo"],
                "description": "What the key is used for; Sentry defaults to user",
            },
        },
        required=("project_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.update_project_key",
        "Rename, enable, disable or rate limit a client key",
        {
            "project_slug": _project_slug_prop(),
            "key_id": _key_id_prop(),
            "name": _str("New key name"),
            "isActive": _bool("Enable or disable the key"),
            "rateLimit": _RATE_LIMIT_PROP,
            "browserSdkVersion": {
                "type": "string",
                "enum": ["latest", "7.x"],
                "description": "JavaScript SDK version served by the loader script",
            },
            "dynamicSdkLoaderOptions": _obj(
                "Loader options: hasPerformance, hasReplay, hasDebug"
            ),
        },
        required=("project_slug", "key_id"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_project_key",
        "Delete a client key; SDKs using it stop sending events",
        {"project_slug": _project_slug_prop(), "key_id": _key_id_prop()},
        required=("project_slug", "key_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_project_members",
        "List organization members with access to a project",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_project_users",
        "List end users seen in a project's events",
        {
            "project_slug": _project_slug_prop(),
            "query": _str("Filter such as email:a@example.com or id:123"),
            "cursor": _cursor_prop(),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_project_teams",
        "List teams with access to a project",
        {"project_slug": _project_slug_prop(), "cursor": _cursor_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.add_project_team",
        "Give a team access to a project",
        {"project_slug": _project_slug_prop(), "team_slug": _team_slug_prop()},
        required=("project_slug", "team_slug"),
        destructive=True,
    ),
    _cap(
        "sentry.remove_project_team",
        "Revoke a team's access to a project",
        {"project_slug": _project_slug_prop(), "team_slug": _team_slug_prop()},
        required=("project_slug", "team_slug"),
        destructive=True,
    ),
    _cap(
        "sentry.list_service_hooks",
        "List a project's service hooks; signing secrets are removed",
        {"project_slug": _project_slug_prop(), "cursor": _cursor_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_service_hook",
        "Get a service hook; the signing secret is removed",
        {"project_slug": _project_slug_prop(), "hook_id": _hook_id_prop()},
        required=("project_slug", "hook_id"),
    ),
    _cap(
        "sentry.create_service_hook",
        "Register a webhook that receives project events",
        {
            "project_slug": _project_slug_prop(),
            "url": _str("HTTPS URL that receives the webhook", format="uri"),
            "events": _SERVICE_HOOK_EVENTS,
        },
        required=("project_slug", "url", "events"),
        destructive=True,
    ),
    _cap(
        "sentry.update_service_hook",
        "Change a service hook's URL or events",
        {
            "project_slug": _project_slug_prop(),
            "hook_id": _hook_id_prop(),
            "url": _str("HTTPS URL that receives the webhook", format="uri"),
            "events": _SERVICE_HOOK_EVENTS,
        },
        required=("project_slug", "hook_id", "url", "events"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_service_hook",
        "Remove a service hook",
        {"project_slug": _project_slug_prop(), "hook_id": _hook_id_prop()},
        required=("project_slug", "hook_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_project_filters",
        "List a project's inbound data filters and whether each is active",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.update_project_filter",
        "Turn an inbound data filter on or off",
        {
            "project_slug": _project_slug_prop(),
            "filter_id": {
                "type": "string",
                "enum": [
                    "browser-extensions",
                    "localhost",
                    "filtered-transaction",
                    "web-crawlers",
                    "legacy-browsers",
                ],
                "description": "Filter ID from sentry.list_project_filters",
            },
            "active": _bool("Enable or disable the filter"),
            "subfilters": _str_list(
                "Legacy browser subfilters to enable, for legacy-browsers"
            ),
        },
        required=("project_slug", "filter_id"),
        destructive=True,
    ),
    _cap(
        "sentry.get_project_ownership",
        "Get a project's issue ownership rules",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.update_project_ownership",
        "Replace a project's ownership rules or auto-assignment settings",
        {
            "project_slug": _project_slug_prop(),
            "raw": _str("Ownership rules text, one rule per line"),
            "fallthrough": _bool("Assign to all members when no rule matches"),
            "autoAssignment": {
                "type": "string",
                "enum": [
                    "Auto Assign to Issue Owner",
                    "Auto Assign to Suspect Commits",
                    "Turn off Auto-Assignment",
                ],
                "description": "Auto-assignment behavior",
            },
            "codeownersAutoSync": _bool(
                "Sync ownership from CODEOWNERS on new releases"
            ),
        },
        required=("project_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.get_project_environment",
        "Get one environment of a project",
        {"project_slug": _project_slug_prop(), "environment": _environment_name_prop()},
        required=("project_slug", "environment"),
    ),
    _cap(
        "sentry.update_project_environment",
        "Hide or show an environment in a project",
        {
            "project_slug": _project_slug_prop(),
            "environment": _environment_name_prop(),
            "isHidden": _bool("True hides the environment, false shows it"),
        },
        required=("project_slug", "environment", "isHidden"),
        destructive=True,
    ),
    _cap(
        "sentry.list_user_feedback",
        "List user feedback submitted for a project",
        {"project_slug": _project_slug_prop(), "cursor": _cursor_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_project_tag_values",
        "List values seen for a tag key in a project",
        {
            "project_slug": _project_slug_prop(),
            "key": _str("Tag key such as browser or release"),
            "cursor": _cursor_prop(),
        },
        required=("project_slug", "key"),
    ),
    _cap(
        "sentry.list_project_debug_files",
        "List debug information files uploaded to a project",
        {
            "project_slug": _project_slug_prop(),
            "query": _str("Filter by object name, debug ID, code ID or CPU"),
            "debug_id": _str("Only files with this debug ID"),
            "code_id": _str("Only files with this code ID"),
            "cursor": _cursor_prop(),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_project_repositories",
        "List repositories linked to a project",
        {
            "project_slug": _project_slug_prop(),
            "includeMappingCount": _bool(
                "Include the number of code mappings per repository"
            ),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_project_releases",
        "List releases that include a project",
        {
            "project_slug": _project_slug_prop(),
            "query": _str("Version substring filter"),
            "environment": _environments_prop(),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_project_stats",
        "Get event counts over time for a project",
        {
            "project_slug": _project_slug_prop(),
            "stat": {
                "type": "string",
                "enum": ["received", "rejected", "blacklisted", "generated"],
                "default": "received",
                "description": "Which count to return",
            },
            "since": _int("Start as a UNIX timestamp in seconds"),
            "until": _int("End as a UNIX timestamp in seconds"),
            "resolution": {
                "type": "string",
                "enum": ["10s", "1h", "1d"],
                "description": "Series resolution",
            },
        },
        required=("project_slug",),
    ),
]

# --- Issues and events ---
_ISSUE_SORT_ENUM = ["date", "freq", "inbox", "new", "recommended", "trends", "user"]

CAPABILITIES += [
    _cap(
        "sentry.list_organization_issues",
        "Search issues across all projects with Sentry's issue search syntax",
        {
            "query": _str("Sentry issue search query", default="is:unresolved"),
            "project": _projects_prop(),
            "environment": _environments_prop(),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "sort": {
                "type": "string",
                "enum": _ISSUE_SORT_ENUM,
                "default": "date",
                "description": "Sort order for the results",
            },
            "shortIdLookup": _bool("Also match issue short IDs found in the query"),
            "limit": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.bulk_update_issues",
        "Apply the same status, assignment or flag change to several issues",
        {
            "issue_ids": _issue_ids_prop(),
            "status": {
                "type": "string",
                "enum": ["resolved", "unresolved", "ignored", "resolvedInNextRelease"],
                "description": "New status for the issues",
            },
            "assignedTo": _str("Assignee as user ID, username, email or team:<id>"),
            "isBookmarked": _bool("Bookmark the issues for the token owner"),
            "isSubscribed": _bool("Subscribe the token owner to the issues"),
            "isPublic": _bool("Publish or unpublish the issues"),
            "merge": _bool("Merge the issues into one"),
            **_ISSUE_MUTATION_EXTRA_PROPS,
        },
        required=("issue_ids",),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_delete_issues",
        "Permanently delete several issues and their events",
        {"issue_ids": _issue_ids_prop()},
        required=("issue_ids",),
        destructive=True,
    ),
    _cap(
        "sentry.get_issue_event",
        "Get one event of an issue, or its latest, oldest or recommended event",
        {
            "issue_id": _issue_id_prop(),
            "event_id": _str(
                "Event ID from sentry.list_issue_events, or latest, oldest or recommended",
                default="latest",
            ),
            "environment": _environments_prop(),
        },
        required=("issue_id",),
    ),
    _cap(
        "sentry.list_issue_hashes",
        "List the grouping hashes merged into an issue",
        {
            "issue_id": _issue_id_prop(),
            "full": _bool("Include the full latest event for each hash"),
            "cursor": _cursor_prop(),
        },
        required=("issue_id",),
    ),
    _cap(
        "sentry.get_issue_tag",
        "Get the value distribution of one tag on an issue",
        {
            "issue_id": _issue_id_prop(),
            "key": _str("Tag key such as browser or release"),
            "environment": _environments_prop(),
        },
        required=("issue_id", "key"),
    ),
    _cap(
        "sentry.list_issue_tag_values",
        "List all values seen for one tag on an issue",
        {
            "issue_id": _issue_id_prop(),
            "key": _str("Tag key such as browser or release"),
            "sort": {
                "type": "string",
                "enum": ["age", "count", "date", "id"],
                "description": "Sort order; Sentry defaults to id",
            },
            "environment": _environments_prop(),
            "cursor": _cursor_prop(),
        },
        required=("issue_id", "key"),
    ),
    _cap(
        "sentry.list_issue_external_issues",
        "List external tracker issues linked to a Sentry issue",
        {"issue_id": _issue_id_prop()},
        required=("issue_id",),
    ),
    _cap(
        "sentry.get_issue_autofix",
        "Get the state of the latest Seer Autofix run for an issue",
        {"issue_id": _issue_id_prop()},
        required=("issue_id",),
    ),
    _cap(
        "sentry.start_issue_autofix",
        "Start a Seer Autofix run that analyzes an issue and can open a pull request",
        {
            "issue_id": _issue_id_prop(),
            "stopping_point": {
                "type": "string",
                "enum": ["root_cause", "solution", "code_changes", "open_pr"],
                "default": "root_cause",
                "description": "Step at which the run stops",
            },
            "user_context": _str("Extra guidance appended to the Autofix prompt"),
            "repo_name": _str("Repository for the pull request, in owner/name form"),
        },
        required=("issue_id",),
        destructive=True,
    ),
    _cap(
        "sentry.list_project_events",
        "List recent error events in a project",
        {
            "project_slug": _project_slug_prop(),
            "full": _bool("Include full event bodies with stack traces"),
            "sample": _bool("Return events in a stable pseudo-random order"),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "cursor": _cursor_prop(),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.list_event_attachments",
        "List attachment metadata for an event",
        {
            "project_slug": _project_slug_prop(),
            "event_id": _event_id_prop(),
            "query": _str("Filter by name substring or kind such as is:screenshot"),
            "cursor": _cursor_prop(),
        },
        required=("project_slug", "event_id"),
    ),
    _cap(
        "sentry.get_event_attachment",
        "Get metadata for one event attachment; file contents are not downloaded",
        {
            "project_slug": _project_slug_prop(),
            "event_id": _event_id_prop(),
            "attachment_id": _str("Attachment ID from sentry.list_event_attachments"),
        },
        required=("project_slug", "event_id", "attachment_id"),
    ),
    _cap(
        "sentry.get_event_source_map_debug",
        "Diagnose why source maps did not apply to a JavaScript event",
        {
            "project_slug": _project_slug_prop(),
            "event_id": _event_id_prop(),
        },
        required=("project_slug", "event_id"),
    ),
]

# --- Releases ---
_RELEASE_REFS_PROP = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "repository": _str("Repository name as shown in sentry.list_repositories"),
            "commit": _str("Head commit SHA for this release"),
            "previousCommit": _str("Commit SHA of the previous release, if known"),
        },
        "required": ["repository", "commit"],
    },
    "description": "Commit ranges per repository used to associate commits",
}

_RELEASE_COMMITS_PROP = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": _str("Commit SHA"),
            "repository": _str("Repository name"),
            "message": _str("Commit message"),
            "author_name": _str("Author name"),
            "author_email": _str("Author email"),
            "timestamp": _str("Commit time in ISO 8601 format"),
        },
        "required": ["id"],
    },
    "description": "Commits to associate with the release",
}

_RELEASE_STATUS_PROP = {
    "type": "string",
    "enum": ["open", "archived"],
    "description": "Release status",
}

_RELEASE_FILE_ID_PROP = _str("Release file ID from sentry.list_release_files")

CAPABILITIES += [
    _cap(
        "sentry.create_release",
        "Create a release for one or more projects, optionally with commits",
        {
            "version": _str("Version identifier such as web@2.3.4 or a commit SHA"),
            "projects": _str_list(
                "Project slugs in the release, from sentry.list_projects", minItems=1
            ),
            "ref": _str("Optional commit reference such as a tag"),
            "url": _str("Optional URL pointing to the release", format="uri"),
            "dateReleased": _str("When the release went live, in ISO 8601 format"),
            "commits": _RELEASE_COMMITS_PROP,
            "refs": _RELEASE_REFS_PROP,
            "status": _RELEASE_STATUS_PROP,
        },
        required=("version", "projects"),
        destructive=True,
    ),
    _cap(
        "sentry.update_release",
        "Update a release's metadata, commits or status",
        {
            "version": _version_prop(),
            "ref": _str("Commit reference such as a tag"),
            "url": _str("URL pointing to the release", format="uri"),
            "dateReleased": _str("When the release went live, in ISO 8601 format"),
            "commits": _RELEASE_COMMITS_PROP,
            "refs": _RELEASE_REFS_PROP,
            "status": _RELEASE_STATUS_PROP,
        },
        required=("version",),
        destructive=True,
    ),
    _cap(
        "sentry.delete_release",
        "Delete a release and its uploaded files",
        {"version": _version_prop()},
        required=("version",),
        destructive=True,
    ),
    _cap(
        "sentry.create_release_deploy",
        "Record a deploy of a release to an environment",
        {
            "version": _version_prop(),
            "environment": _str("Environment deployed to, such as production"),
            "name": _str("Optional deploy name"),
            "url": _str("Optional URL for the deploy", format="uri"),
            "dateStarted": _str("Deploy start time in ISO 8601 format"),
            "dateFinished": _str("Deploy end time in ISO 8601 format"),
            "projects": _str_list("Project slugs to record the deploy for"),
        },
        required=("version", "environment"),
        destructive=True,
    ),
    _cap(
        "sentry.list_release_commits",
        "List commits associated with a release",
        {
            "version": _version_prop(),
            "project_slug": {
                **_project_slug_prop(),
                "description": "Optional project slug to scope commits, from sentry.list_projects",
            },
            "cursor": _cursor_prop(),
        },
        required=("version",),
    ),
    _cap(
        "sentry.list_release_commit_files",
        "List files changed by the commits in a release",
        {"version": _version_prop(), "cursor": _cursor_prop()},
        required=("version",),
    ),
    _cap(
        "sentry.list_release_files",
        "List artifact files such as source maps uploaded to a release",
        {
            "version": _version_prop(),
            "project_slug": {
                **_project_slug_prop(),
                "description": "Optional project slug for project-scoped files",
            },
            "query": _str_list("Only files whose names contain these substrings"),
            "checksum": _str_list("Only files with these exact checksums"),
            "cursor": _cursor_prop(),
        },
        required=("version",),
    ),
    _cap(
        "sentry.get_release_file",
        "Get metadata for one release file; contents are not downloaded",
        {
            "version": _version_prop(),
            "file_id": _RELEASE_FILE_ID_PROP,
            "project_slug": {
                **_project_slug_prop(),
                "description": "Optional project slug for project-scoped files",
            },
        },
        required=("version", "file_id"),
    ),
    _cap(
        "sentry.update_release_file",
        "Rename a release file",
        {
            "version": _version_prop(),
            "file_id": _RELEASE_FILE_ID_PROP,
            "name": _str("New full path or URL for the file, such as ~/app.js"),
            "project_slug": {
                **_project_slug_prop(),
                "description": "Optional project slug for project-scoped files",
            },
        },
        required=("version", "file_id", "name"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_release_file",
        "Delete a file from a release",
        {
            "version": _version_prop(),
            "file_id": _RELEASE_FILE_ID_PROP,
            "project_slug": {
                **_project_slug_prop(),
                "description": "Optional project slug for project-scoped files",
            },
        },
        required=("version", "file_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_release_threshold_statuses",
        "Check whether releases passed their configured health thresholds",
        {
            "start": _str("Start of the range in ISO 8601 format"),
            "end": _str("End of the range in ISO 8601 format"),
            "environment": _environments_prop(),
            "projectSlug": _str_list(
                "Project slugs to filter by, from sentry.list_projects"
            ),
            "release": _str_list(
                "Release versions to filter by, from sentry.list_releases"
            ),
        },
        required=("start", "end"),
    ),
    _cap(
        "sentry.get_sessions",
        "Query release health session data such as crash-free rates",
        {
            "field": _str_list(
                "Fields such as sum(session), count_unique(user), crash_free_rate(session)",
                minItems=1,
            ),
            "groupBy": _str_list(
                "Group by project, release, environment or session.status"
            ),
            "statsPeriod": _stats_period_prop(),
            "interval": _str("Series resolution such as 1h or 1d"),
            "start": _start_prop(),
            "end": _end_prop(),
            "project": _str_list("Project IDs to filter by, from sentry.list_projects"),
            "environment": _environments_prop(),
            "query": _str("Filter such as release:web@2.3.4"),
            "orderBy": _str("Field to order by; prefix with - for descending"),
            "per_page": _per_page_prop(),
            "includeTotals": _bool("Include totals; Sentry defaults to true"),
            "includeSeries": _bool("Include the time series; Sentry defaults to true"),
        },
        required=("field",),
    ),
    _cap(
        "sentry.get_release_setup_completion",
        "Check which release setup steps a project has completed",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
]

# --- Cron monitors ---
_MONITOR_CONFIG_PROP = {
    "type": "object",
    "properties": {
        "schedule_type": {
            "type": "string",
            "enum": ["crontab", "interval"],
            "description": "How the schedule is expressed",
        },
        "schedule": {
            "oneOf": [
                {"type": "string"},
                {"type": "array", "items": {}, "minItems": 2, "maxItems": 2},
            ],
            "description": "Crontab string, or [count, unit] such as [1, 'day'] for intervals",
        },
        "checkin_margin": _int(
            "Minutes of grace before a check-in counts as missed", minimum=1
        ),
        "max_runtime": _int("Minutes a check-in may stay in progress", minimum=1),
        "timezone": _str("IANA timezone for crontab schedules, such as UTC"),
        "failure_issue_threshold": _int(
            "Consecutive failures before an issue opens", minimum=1
        ),
        "recovery_threshold": _int(
            "Consecutive successes before the issue resolves", minimum=1
        ),
    },
    "required": ["schedule_type", "schedule"],
    "description": "Schedule and threshold configuration for the monitor",
}

_MONITOR_WRITE_PROPS = {
    "project": {
        **_project_slug_prop(),
        "description": "Project slug the monitor belongs to, from sentry.list_projects",
    },
    "name": _str("Monitor name used in notifications"),
    "config": _MONITOR_CONFIG_PROP,
    "slug": _str("Unique monitor slug; changing it requires updating SDK code"),
    "status": {
        "type": "string",
        "enum": ["active", "disabled"],
        "description": "Disabled monitors ignore check-ins",
    },
    "owner": _str("Owner as user:<id> or team:<id>"),
    "is_muted": _bool("Stop creating incidents for this monitor"),
}

CAPABILITIES += [
    _cap(
        "sentry.get_monitor",
        "Get a cron monitor with its schedule and environments",
        {"monitor_slug": _monitor_slug_prop(), "environment": _environments_prop()},
        required=("monitor_slug",),
    ),
    _cap(
        "sentry.create_monitor",
        "Create a cron monitor",
        dict(_MONITOR_WRITE_PROPS),
        required=("project", "name", "config"),
        destructive=True,
    ),
    _cap(
        "sentry.update_monitor",
        "Update a cron monitor; Sentry needs project, name and config on every update",
        {"monitor_slug": _monitor_slug_prop(), **_MONITOR_WRITE_PROPS},
        required=("monitor_slug", "project", "name", "config"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_monitor",
        "Delete a cron monitor, or only some of its environments",
        {
            "monitor_slug": _monitor_slug_prop(),
            "environment": _str_list("Only delete these environments of the monitor"),
        },
        required=("monitor_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.list_monitor_checkins",
        "List recent check-ins for a cron monitor",
        {"monitor_slug": _monitor_slug_prop(), "cursor": _cursor_prop()},
        required=("monitor_slug",),
    ),
]

# --- Dashboards ---
_DASHBOARD_WRITE_PROPS = {
    "title": _str("Dashboard title"),
    "widgets": _obj_list("Widget definitions as returned by sentry.get_dashboard"),
    "projects": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Project IDs for the saved filter; -1 means all projects",
    },
    "environment": _str_list("Environment names for the saved filter"),
    "period": _str("Saved relative time range such as 24h"),
    "start": _start_prop(),
    "end": _end_prop(),
    "filters": _obj("Saved filters such as release lists"),
    "utc": _bool("Show the saved time range in UTC"),
}

CAPABILITIES += [
    _cap(
        "sentry.get_dashboard",
        "Get a dashboard with all of its widgets",
        {"dashboard_id": _dashboard_id_prop()},
        required=("dashboard_id",),
    ),
    _cap(
        "sentry.create_dashboard",
        "Create a custom dashboard",
        dict(_DASHBOARD_WRITE_PROPS),
        required=("title",),
        destructive=True,
    ),
    _cap(
        "sentry.update_dashboard",
        "Update a dashboard; widgets passed replace the existing set",
        {"dashboard_id": _dashboard_id_prop(), **_DASHBOARD_WRITE_PROPS},
        required=("dashboard_id",),
        destructive=True,
    ),
    _cap(
        "sentry.delete_dashboard",
        "Delete a custom dashboard",
        {"dashboard_id": _dashboard_id_prop()},
        required=("dashboard_id",),
        destructive=True,
    ),
]

# --- Discover saved queries and Explore ---
_SAVED_QUERY_WRITE_PROPS = {
    "name": _str("Saved query name"),
    "queryDataset": {
        "type": "string",
        "enum": ["error-events", "transaction-like"],
        "description": "Dataset the saved query runs against",
    },
    "fields": _str_list("Columns or functions such as title or count(); at most 20"),
    "query": _str("Sentry search query"),
    "orderby": _str("Field to sort by; prefix with - for descending"),
    "projects": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Project IDs for the saved filter",
    },
    "environment": _str_list("Environment names for the saved filter"),
    "range": _str("Saved relative time range such as 24h"),
    "start": _start_prop(),
    "end": _end_prop(),
    "yAxis": _str_list("Aggregates plotted on the chart"),
    "display": {
        "type": "string",
        "enum": ["default", "previous", "top5", "daily", "dailytop5", "bar"],
        "description": "Chart display mode",
    },
    "topEvents": _int("Number of top series to chart", minimum=1, maximum=10),
    "interval": _str("Chart resolution such as 1h"),
}

CAPABILITIES += [
    _cap(
        "sentry.list_saved_queries",
        "List saved Discover queries",
        {
            "query": _str("Filter by saved query name"),
            "sortBy": _str("Sort field such as name, dateCreated or mostPopular"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_saved_query",
        "Get one saved Discover query",
        {"query_id": _saved_query_id_prop()},
        required=("query_id",),
    ),
    _cap(
        "sentry.create_saved_query",
        "Save a Discover query",
        dict(_SAVED_QUERY_WRITE_PROPS),
        required=("name",),
        destructive=True,
    ),
    _cap(
        "sentry.update_saved_query",
        "Replace a saved Discover query; Sentry needs name on every update",
        {"query_id": _saved_query_id_prop(), **_SAVED_QUERY_WRITE_PROPS},
        required=("query_id", "name"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_saved_query",
        "Delete a saved Discover query",
        {"query_id": _saved_query_id_prop()},
        required=("query_id",),
        destructive=True,
    ),
    _cap(
        "sentry.list_organization_tags",
        "List tag keys seen across the organization",
        {
            "project": _projects_prop(),
            "environment": _environments_prop(),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "dataset": {
                "type": "string",
                "enum": ["discover", "events", "replays", "search_issues"],
                "description": "Dataset to read tags from; Sentry defaults to discover",
            },
        },
    ),
    _cap(
        "sentry.get_trace",
        "Get the spans and errors of a distributed trace",
        {
            "trace_id": _str("32-character trace ID from an event or span"),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "errorId": _str("Event ID to make sure the trace includes"),
        },
        required=("trace_id",),
    ),
    _cap(
        "sentry.get_trace_meta",
        "Get span, error and performance issue counts for a trace",
        {
            "trace_id": _str("32-character trace ID from an event or span"),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
        },
        required=("trace_id",),
    ),
    _cap(
        "sentry.get_events_timeseries",
        "Get a time series for an aggregate over errors, spans, logs or metrics",
        {
            "dataset": {
                "type": "string",
                "enum": _DATASET_ENUM,
                "description": "Dataset to query",
            },
            "yAxis": _str("Aggregate to chart; Sentry defaults to count()"),
            "query": _str("Sentry search query"),
            "project": _projects_prop(),
            "environment": _environments_prop(),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "interval": _int("Bucket size in seconds", minimum=1),
            "groupBy": _str_list(
                "Fields to group top series by; required with topEvents"
            ),
            "topEvents": _int("Number of top series to return", minimum=1, maximum=10),
            "sort": _str("Field to rank top series by"),
        },
        required=("dataset",),
    ),
    _cap(
        "sentry.list_trace_item_attributes",
        "List attribute keys available on spans, logs or trace metrics",
        {
            "dataset": {
                "type": "string",
                "enum": [
                    "logs",
                    "spans",
                    "tracemetrics",
                    "processing_errors",
                    "preprod",
                ],
                "description": "Trace item dataset",
            },
            "attributeType": _str_list(
                "Only attributes of these types, such as string or number"
            ),
            "substringMatch": _str("Only attribute names containing this text"),
            "query": _str("Sentry search query applied before listing"),
            "project": _projects_prop(),
            "environment": _environments_prop(),
            "statsPeriod": _stats_period_prop(),
            "cursor": _cursor_prop(),
        },
        required=("dataset",),
    ),
]

# --- Session replays ---
_REPLAY_FILTER_PROPS = {
    "project": _projects_prop(),
    "environment": _environments_prop(),
    "statsPeriod": _stats_period_prop(),
    "start": _start_prop(),
    "end": _end_prop(),
    "query": _str("Replay search query such as user.email:a@example.com"),
}

CAPABILITIES += [
    _cap(
        "sentry.list_replays",
        "List session replays",
        {
            **_REPLAY_FILTER_PROPS,
            "field": _str_list(
                "Fields to return, such as id, user, duration, count_errors"
            ),
            "sort": _str(
                "Sort field; prefix with - for descending, such as -started_at"
            ),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_replay",
        "Get one session replay's metadata",
        {
            "replay_id": _replay_id_prop(),
            "field": _str_list("Fields to return; all fields when omitted"),
            "project": _projects_prop(),
            "statsPeriod": _stats_period_prop(),
        },
        required=("replay_id",),
    ),
    _cap(
        "sentry.get_replay_count",
        "Count replays linked to issues, transactions or other search results",
        {
            **_REPLAY_FILTER_PROPS,
            "query": _str("Query such as issue.id:[1,2] or transaction:[/checkout]"),
            "data_source": {
                "type": "string",
                "enum": ["errors", "search_issues", "spans"],
                "default": "errors",
                "description": "Dataset the query runs against",
            },
            "returnIds": _bool("Return replay IDs instead of counts"),
        },
        required=("query",),
    ),
    _cap(
        "sentry.list_replay_selectors",
        "List DOM selectors users clicked in replays, ranked by dead or rage clicks",
        {
            **_REPLAY_FILTER_PROPS,
            "sort": _str("Sort field such as -count_dead_clicks or -count_rage_clicks"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.list_replay_clicks",
        "List clicks recorded in a replay that match a selector query",
        {
            "project_slug": _project_slug_prop(),
            "replay_id": _replay_id_prop(),
            "query": _str("Click selector query such as click.tag:button"),
            "environment": _environments_prop(),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
        required=("project_slug", "replay_id"),
    ),
    _cap(
        "sentry.list_replay_viewers",
        "List users who have viewed a replay",
        {"project_slug": _project_slug_prop(), "replay_id": _replay_id_prop()},
        required=("project_slug", "replay_id"),
    ),
    _cap(
        "sentry.delete_replay",
        "Permanently delete a session replay",
        {"project_slug": _project_slug_prop(), "replay_id": _replay_id_prop()},
        required=("project_slug", "replay_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_replay_deletion_jobs",
        "List bulk replay deletion jobs for a project",
        {"project_slug": _project_slug_prop(), "cursor": _cursor_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_replay_deletion_job",
        "Get the progress of a bulk replay deletion job",
        {
            "project_slug": _project_slug_prop(),
            "job_id": _project_scoped_ref(
                "sentry.list_replay_deletion_jobs",
                "$.jobs[*].id",
                "$.jobs[*].dateCreated",
                "Deletion job ID from sentry.list_replay_deletion_jobs",
            ),
        },
        required=("project_slug", "job_id"),
    ),
    _cap(
        "sentry.create_replay_deletion_job",
        "Start a job that deletes all replays matching a time range and query",
        {
            "project_slug": _project_slug_prop(),
            "rangeStart": _str("Start of the range to delete, in ISO 8601 format"),
            "rangeEnd": _str("End of the range to delete, in ISO 8601 format"),
            "environments": _str_list("Environments to delete from; empty means all"),
            "query": _str("Replay search query; empty deletes everything in range"),
        },
        required=("project_slug", "rangeStart", "rangeEnd"),
        destructive=True,
    ),
]

# --- Integrations ---
_EXTERNAL_PROVIDER_PROP = {
    "type": "string",
    "enum": _EXTERNAL_PROVIDER_ENUM,
    "description": "Provider of the external account",
}

_CODE_MAPPING_PROPS = {
    "project_id": _int("Numeric project ID from sentry.list_projects"),
    "repository_id": _int("Repository ID from sentry.list_repositories"),
    "stack_root": _str("Stack trace path prefix to replace, such as app/"),
    "source_root": _str("Repository path prefix to substitute, such as src/"),
    "default_branch": _str("Branch used to resolve source files, such as main"),
}

_EXTERNAL_USER_PROPS = {
    "user_id": _int("Sentry user ID from sentry.list_organization_members"),
    "external_name": _str("Name in the provider, such as @octocat"),
    "provider": _EXTERNAL_PROVIDER_PROP,
    "integration_id": _int("Integration ID from sentry.list_integrations"),
    "external_id": _str("Optional user ID in the provider"),
}

_EXTERNAL_TEAM_PROPS = {
    "team_slug": _team_slug_prop(),
    "team_id": _int("Numeric team ID from sentry.get_team"),
    "external_name": _str("Team name in the provider, such as @acme/backend"),
    "provider": _EXTERNAL_PROVIDER_PROP,
    "integration_id": _int("Integration ID from sentry.list_integrations"),
    "external_id": _str("Optional team ID in the provider"),
}

CAPABILITIES += [
    _cap(
        "sentry.list_integrations",
        "List installed integrations such as GitHub, Slack or Jira",
        {
            "providerKey": _str("Only integrations from this provider, such as slack"),
            "features": _str_list(
                "Only integrations with these features, such as alert-rule"
            ),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_integration",
        "Get one installed integration",
        {"integration_id": _integration_id_prop()},
        required=("integration_id",),
    ),
    _cap(
        "sentry.delete_integration",
        "Uninstall an integration from the organization",
        {"integration_id": _integration_id_prop()},
        required=("integration_id",),
        destructive=True,
    ),
    _cap(
        "sentry.list_integration_repositories",
        "List repositories an SCM integration can see",
        {
            "integration_id": _integration_id_prop(),
            "search": _str("Repository name to search for"),
            "installableOnly": _bool("Only repositories not yet added to Sentry"),
        },
        required=("integration_id",),
    ),
    _cap(
        "sentry.list_integration_channels",
        "List channels available through a messaging integration",
        {"integration_id": _integration_id_prop()},
        required=("integration_id",),
    ),
    _cap(
        "sentry.validate_integration_channel",
        "Check that a messaging integration can post to a channel",
        {
            "integration_id": _integration_id_prop(),
            "channel": _str("Channel name or ID, such as #alerts"),
        },
        required=("integration_id", "channel"),
    ),
    _cap(
        "sentry.list_integration_providers",
        "List integration providers available to install, such as GitHub or Slack",
        {"providerKey": _str("Only this provider, such as github")},
    ),
    _cap(
        "sentry.list_sentry_apps",
        "List custom integrations owned by the organization; client secrets are removed",
        {},
    ),
    _cap(
        "sentry.list_sentry_app_installations",
        "List integration platform apps installed in the organization",
        {"cursor": _cursor_prop()},
    ),
    _cap(
        "sentry.list_sentry_app_components",
        "List UI components such as issue-link forms provided by installed apps",
        {},
    ),
    _cap(
        "sentry.list_code_mappings",
        "List stack trace to repository path mappings",
        {
            "integrationId": _str("Only mappings for this integration ID"),
            "project": _projects_prop(),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.create_code_mapping",
        "Map a stack trace path prefix to a repository path",
        {
            **_CODE_MAPPING_PROPS,
            "integration_id": _int("Integration ID from sentry.list_integrations"),
        },
        required=(
            "project_id",
            "repository_id",
            "stack_root",
            "source_root",
            "integration_id",
        ),
        destructive=True,
    ),
    _cap(
        "sentry.update_code_mapping",
        "Replace a code mapping",
        {"config_id": _code_mapping_id_prop(), **_CODE_MAPPING_PROPS},
        required=(
            "config_id",
            "project_id",
            "repository_id",
            "stack_root",
            "source_root",
        ),
        destructive=True,
    ),
    _cap(
        "sentry.delete_code_mapping",
        "Delete a code mapping so stack frames stop linking to that repository path",
        {"config_id": _code_mapping_id_prop()},
        required=("config_id",),
        destructive=True,
    ),
    _cap(
        "sentry.list_codeowners_associations",
        "List CODEOWNERS entries and the Sentry users or teams they resolve to",
        {"provider": _str("Only associations for this provider, such as github")},
    ),
    _cap(
        "sentry.create_external_user",
        "Link a Sentry user to their account in GitHub, Slack or another provider",
        dict(_EXTERNAL_USER_PROPS),
        required=("user_id", "external_name", "provider", "integration_id"),
        destructive=True,
    ),
    _cap(
        "sentry.update_external_user",
        "Change a user's external account link",
        {
            "external_user_id": _str(
                "External user link ID from sentry.create_external_user"
            ),
            **_EXTERNAL_USER_PROPS,
        },
        required=(
            "external_user_id",
            "user_id",
            "external_name",
            "provider",
            "integration_id",
        ),
        destructive=True,
    ),
    _cap(
        "sentry.delete_external_user",
        "Remove a user's external account link",
        {
            "external_user_id": _str(
                "External user link ID from sentry.create_external_user"
            )
        },
        required=("external_user_id",),
        destructive=True,
    ),
    _cap(
        "sentry.create_external_team",
        "Link a Sentry team to a team or channel in GitHub, Slack or another provider",
        dict(_EXTERNAL_TEAM_PROPS),
        required=(
            "team_slug",
            "team_id",
            "external_name",
            "provider",
            "integration_id",
        ),
        destructive=True,
    ),
    _cap(
        "sentry.update_external_team",
        "Change a team's external link",
        {
            "external_team_id": _str(
                "External team link ID from sentry.get_team with externalTeams"
            ),
            **_EXTERNAL_TEAM_PROPS,
        },
        required=(
            "external_team_id",
            "team_slug",
            "team_id",
            "external_name",
            "provider",
            "integration_id",
        ),
        destructive=True,
    ),
    _cap(
        "sentry.delete_external_team",
        "Remove a team's external link",
        {
            "team_slug": _team_slug_prop(),
            "external_team_id": _str(
                "External team link ID from sentry.get_team with externalTeams"
            ),
        },
        required=("team_slug", "external_team_id"),
        destructive=True,
    ),
    _cap(
        "sentry.link_project_repository",
        "Link an organization repository to a project",
        {
            "project_slug": _project_slug_prop(),
            "repositoryId": _int("Repository ID from sentry.list_repositories"),
        },
        required=("project_slug", "repositoryId"),
        destructive=True,
    ),
    _cap(
        "sentry.get_stacktrace_link",
        "Resolve a stack frame to a source URL using code mappings",
        {
            "project_slug": _project_slug_prop(),
            "file": _str("File path from the stack frame"),
            "platform": _str("Platform of the frame, such as python"),
            "absPath": _str("Absolute path of the frame, if known"),
            "commitId": _str("Commit SHA the event was built from"),
            "module": _str("Module name of the frame, if known"),
            "lineNo": _str("Line number of the frame, if known"),
        },
        required=("project_slug", "file"),
    ),
    _cap(
        "sentry.list_issue_integrations",
        "List integrations that can create or link external issues for an issue",
        {"issue_id": _issue_id_prop(), "cursor": _cursor_prop()},
        required=("issue_id",),
    ),
    _cap(
        "sentry.get_issue_integration_config",
        "Get the form fields an integration needs to create or link an external issue",
        {
            "issue_id": _issue_id_prop(),
            "integration_id": _integration_id_prop(),
            "action": {
                "type": "string",
                "enum": ["create", "link"],
                "default": "create",
                "description": "Whether the form is for creating or linking",
            },
        },
        required=("issue_id", "integration_id"),
    ),
    _cap(
        "sentry.create_external_issue",
        "Create an issue in Jira, GitHub or another tracker and link it to a Sentry issue",
        {
            "issue_id": _issue_id_prop(),
            "integration_id": _integration_id_prop(),
            "title": _str("Title of the external issue"),
            "description": _str("Body of the external issue"),
            "fields": _obj("Provider fields from sentry.get_issue_integration_config"),
        },
        required=("issue_id", "integration_id", "title"),
        destructive=True,
    ),
    _cap(
        "sentry.link_external_issue",
        "Link an existing tracker issue to a Sentry issue",
        {
            "issue_id": _issue_id_prop(),
            "integration_id": _integration_id_prop(),
            "externalIssue": _str("External issue key or URL, such as PROJ-12"),
            "repo": _str("Repository in owner/name form, for GitHub and GitLab"),
            "comment": _str("Optional comment to post on the external issue"),
            "fields": _obj("Provider fields from sentry.get_issue_integration_config"),
        },
        required=("issue_id", "integration_id", "externalIssue"),
        destructive=True,
    ),
    _cap(
        "sentry.unlink_external_issue",
        "Unlink an external tracker issue from a Sentry issue",
        {
            "issue_id": _issue_id_prop(),
            "integration_id": _integration_id_prop(),
            "external_issue_id": _str("Link ID from sentry.list_issue_external_issues"),
        },
        required=("issue_id", "integration_id", "external_issue_id"),
        destructive=True,
    ),
]

# --- Alerting: monitors (detectors), alerts (workflows), notifications ---
_ID_LIST_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 100,
}

_DETECTOR_WRITE_PROPS = {
    "name": _str("Monitor name"),
    "type": _str("Monitor type, such as metric_issue"),
    "data_sources": _obj_list(
        "Query definitions the monitor evaluates, as in sentry.get_detector"
    ),
    "config": _obj("Detection settings such as detectionType"),
    "condition_group": _obj("Thresholds that open issues and set their priority"),
    "workflow_ids": _str_list("Alert IDs to connect, from sentry.list_workflows"),
    "owner": _str("Owner as user:<id> or team:<id>"),
    "description": _str("Description copied into issues the monitor creates"),
    "enabled": _bool("Whether the monitor is active"),
}

_WORKFLOW_WRITE_PROPS = {
    "name": _str("Alert name"),
    "enabled": _bool("Whether the alert is active"),
    "detector_ids": _str_list("Monitor IDs to connect, from sentry.list_detectors"),
    "config": _obj("Alert settings such as frequency in minutes"),
    "environment": _str("Environment the alert evaluates in"),
    "triggers": _obj("Trigger conditions, as returned by sentry.get_workflow"),
    "action_filters": _obj_list(
        "Filters and actions to run, as returned by sentry.get_workflow"
    ),
    "owner": _str("Owner as user:<id> or team:<id>"),
}

_NOTIFICATION_ACTION_PROPS = {
    "trigger_type": {
        "type": "string",
        "enum": ["spike-protection"],
        "default": "spike-protection",
        "description": "What triggers the notification",
    },
    "service_type": {
        "type": "string",
        "enum": ["email", "slack", "sentry_notification", "pagerduty", "opsgenie"],
        "description": "Service that delivers the notification",
    },
    "integration_id": _int(
        "Integration ID from sentry.list_integrations, for Slack and paging"
    ),
    "target_identifier": _str(
        "Target ID such as a Slack channel ID or PagerDuty service ID"
    ),
    "target_display": _str("Target display name such as a Slack channel name"),
    "projects": _str_list("Project IDs or slugs the action applies to"),
}

_FLAG_LOG_ID_PROP = _str("Flag audit log ID from sentry.list_flag_logs")

CAPABILITIES += [
    _cap(
        "sentry.list_detectors",
        "List monitors (detectors) that open issues, such as metric and uptime monitors",
        {
            "project": _projects_prop(),
            "query": _str("Search such as name:checkout or type:metric_issue"),
            "type": _str_list("Only monitors of these types"),
            "enabled": _bool("Only enabled or only disabled monitors"),
            "sortBy": _str("Sort field such as name or -connectedWorkflows"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_detector",
        "Get a monitor (detector) with its data sources and thresholds",
        {"detector_id": _detector_id_prop()},
        required=("detector_id",),
    ),
    _cap(
        "sentry.create_detector",
        "Create a monitor (detector) in a project",
        {"project_slug": _project_slug_prop(), **_DETECTOR_WRITE_PROPS},
        required=("project_slug", "name", "type"),
        destructive=True,
    ),
    _cap(
        "sentry.update_detector",
        "Update a monitor (detector); Sentry needs name and type on every update",
        {"detector_id": _detector_id_prop(), **_DETECTOR_WRITE_PROPS},
        required=("detector_id", "name", "type"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_detector",
        "Delete a monitor (detector)",
        {"detector_id": _detector_id_prop()},
        required=("detector_id",),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_update_detectors",
        "Enable or disable several monitors (detectors) at once",
        {
            "detector_ids": {
                **_ID_LIST_PROP,
                "description": "Monitor IDs from sentry.list_detectors",
            },
            "enabled": _bool("True enables the monitors, false disables them"),
        },
        required=("detector_ids", "enabled"),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_delete_detectors",
        "Delete several monitors (detectors) at once",
        {
            "detector_ids": {
                **_ID_LIST_PROP,
                "description": "Monitor IDs from sentry.list_detectors",
            }
        },
        required=("detector_ids",),
        destructive=True,
    ),
    _cap(
        "sentry.list_workflows",
        "List alerts (workflows) that act when monitors fire",
        {
            "project": _projects_prop(),
            "query": _str("Search alerts by name"),
            "detector": _str_list("Only alerts connected to these monitor IDs"),
            "sortBy": _str("Sort field such as name or -lastTriggered"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_workflow",
        "Get an alert (workflow) with its triggers, filters and actions",
        {"workflow_id": _workflow_id_prop()},
        required=("workflow_id",),
    ),
    _cap(
        "sentry.create_workflow",
        "Create an alert (workflow)",
        dict(_WORKFLOW_WRITE_PROPS),
        required=("name",),
        destructive=True,
    ),
    _cap(
        "sentry.update_workflow",
        "Update an alert (workflow); Sentry needs name on every update",
        {"workflow_id": _workflow_id_prop(), **_WORKFLOW_WRITE_PROPS},
        required=("workflow_id", "name"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_workflow",
        "Delete an alert (workflow)",
        {"workflow_id": _workflow_id_prop()},
        required=("workflow_id",),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_update_workflows",
        "Enable or disable several alerts (workflows) at once",
        {
            "workflow_ids": {
                **_ID_LIST_PROP,
                "description": "Alert IDs from sentry.list_workflows",
            },
            "enabled": _bool("True enables the alerts, false disables them"),
        },
        required=("workflow_ids", "enabled"),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_delete_workflows",
        "Delete several alerts (workflows) at once",
        {
            "workflow_ids": {
                **_ID_LIST_PROP,
                "description": "Alert IDs from sentry.list_workflows",
            }
        },
        required=("workflow_ids",),
        destructive=True,
    ),
    _cap(
        "sentry.list_notification_actions",
        "List spike protection notification actions",
        {
            "project": _projects_prop(),
            "triggerType": {
                "type": "string",
                "enum": ["spike-protection"],
                "description": "Only actions for this trigger",
            },
        },
    ),
    _cap(
        "sentry.get_notification_action",
        "Get a notification action with its trigger, target and integration",
        {"action_id": _notification_action_id_prop()},
        required=("action_id",),
    ),
    _cap(
        "sentry.create_notification_action",
        "Create a notification action, such as a Slack message on spike protection",
        dict(_NOTIFICATION_ACTION_PROPS),
        required=("service_type",),
        destructive=True,
    ),
    _cap(
        "sentry.update_notification_action",
        "Replace a notification action",
        {"action_id": _notification_action_id_prop(), **_NOTIFICATION_ACTION_PROPS},
        required=("action_id", "service_type"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_notification_action",
        "Delete a notification action so its trigger stops sending alerts",
        {"action_id": _notification_action_id_prop()},
        required=("action_id",),
        destructive=True,
    ),
    _cap(
        "sentry.enable_spike_protection",
        "Turn on spike protection for projects",
        {
            "projects": _str_list(
                "Project slugs from sentry.list_projects, or $all for every project",
                minItems=1,
            )
        },
        required=("projects",),
        destructive=True,
    ),
    _cap(
        "sentry.disable_spike_protection",
        "Turn off spike protection for projects",
        {
            "projects": _str_list(
                "Project slugs from sentry.list_projects, or $all for every project",
                minItems=1,
            )
        },
        required=("projects",),
        destructive=True,
    ),
    _cap(
        "sentry.list_flag_logs",
        "List the feature flag change audit log sent from flag providers",
        {
            "flag": _str_list("Only changes to these flag names"),
            "provider": _str_list(
                "Only changes from these providers; use unknown for none"
            ),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
            "sort": _str("Sort field such as -createdAt or flag"),
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_flag_log",
        "Get one feature flag audit log entry",
        {"flag_log_id": _FLAG_LOG_ID_PROP},
        required=("flag_log_id",),
    ),
]

# --- Project configuration: CODEOWNERS, inbound filters, symbol sources ---
_CODEOWNERS_ID_PROP = _project_scoped_ref(
    "sentry.list_project_codeowners",
    "$.codeowners[*].id",
    "$.codeowners[*].codeMappingId",
    "CODEOWNERS file ID from sentry.list_project_codeowners",
)

_INBOUND_FILTER_ID_PROP = _project_scoped_ref(
    "sentry.list_custom_inbound_filters",
    "$.filters[*].id",
    "$.filters[*].name",
    "Custom inbound filter ID from sentry.list_custom_inbound_filters",
)

_INBOUND_FILTER_PROPS = {
    "dataType": {
        "type": "string",
        "enum": ["all", "error", "log", "metric", "span"],
        "description": "Data the filter applies to",
    },
    "conditions": {
        "type": "array",
        "minItems": 1,
        "items": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "error_type",
                        "error_message",
                        "log_message",
                        "metric_name",
                        "release",
                        "ip_address",
                        "geo_country_code",
                    ],
                    "description": "Field the condition matches",
                },
                "operator": {
                    "type": "string",
                    "enum": [
                        "glob",
                        "equals",
                        "starts_with",
                        "contains",
                        "ends_with",
                        "does_not_start_with",
                        "does_not_contain",
                        "does_not_end_with",
                        "cidr",
                        "not_cidr",
                        "gt",
                        "gte",
                        "lt",
                        "lte",
                    ],
                    "description": "How the field compares to the values",
                },
                "value": _str_list("Values to compare against"),
            },
            "required": ["type", "operator", "value"],
        },
        "description": "Conditions that must all match for data to be dropped",
    },
    "name": _str("Label for the filter"),
    "active": _bool("Whether the filter drops matching data"),
}

_SYMBOL_SOURCE_PROPS = {
    "type": {
        "type": "string",
        "enum": ["http", "gcs", "s3", "azure"],
        "description": "Kind of symbol server",
    },
    "name": _str("Display name for the source"),
    "layout": _obj("Directory layout settings with type and casing"),
    "filters": _obj("Optional filetypes and path_patterns filters"),
    "url": _str("Server URL, for http sources", format="uri"),
    "username": _str("User name, for http sources"),
    "password": _str("Password, for http sources", writeOnly=True),
    "bucket": _str("Bucket name, for gcs and s3 sources"),
    "region": _str("AWS region, for s3 sources"),
    "access_key": _str("AWS access key ID, for s3 sources"),
    "secret_key": _str("AWS secret access key, for s3 sources", writeOnly=True),
    "prefix": _str("Path prefix inside the bucket or container"),
    "client_email": _str("Service account email, for gcs sources"),
    "private_key": _str("Service account private key, for gcs sources", writeOnly=True),
    "account": _str("Storage account name, for azure sources"),
    "container": _str("Blob container name, for azure sources"),
    "tenant_id": _str("Entra tenant ID, for azure sources"),
    "client_id": _str("Entra application ID, for azure sources"),
    "client_secret": _str("Entra client secret, for azure sources", writeOnly=True),
}

_SYMBOL_SOURCE_ID_PROP = _str("Symbol source ID from sentry.list_symbol_sources")

CAPABILITIES += [
    _cap(
        "sentry.list_project_codeowners",
        "List CODEOWNERS files synced to a project",
        {
            "project_slug": _project_slug_prop(),
            "expand": _str_list(
                "Extra data such as codeMapping, ownershipSyntax, errors"
            ),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_project_codeowners",
        "Get one CODEOWNERS file synced to a project",
        {"project_slug": _project_slug_prop(), "codeowners_id": _CODEOWNERS_ID_PROP},
        required=("project_slug", "codeowners_id"),
    ),
    _cap(
        "sentry.create_project_codeowners",
        "Add a CODEOWNERS file to a project through a code mapping",
        {
            "project_slug": _project_slug_prop(),
            "raw": _str("Full contents of the CODEOWNERS file"),
            "codeMappingId": _str("Code mapping ID from sentry.list_code_mappings"),
        },
        required=("project_slug", "raw", "codeMappingId"),
        destructive=True,
    ),
    _cap(
        "sentry.update_project_codeowners",
        "Replace the contents or code mapping of a project CODEOWNERS file",
        {
            "project_slug": _project_slug_prop(),
            "codeowners_id": _CODEOWNERS_ID_PROP,
            "raw": _str("Full contents of the CODEOWNERS file"),
            "codeMappingId": _str("Code mapping ID from sentry.list_code_mappings"),
        },
        required=("project_slug", "codeowners_id"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_project_codeowners",
        "Remove a CODEOWNERS file from a project",
        {"project_slug": _project_slug_prop(), "codeowners_id": _CODEOWNERS_ID_PROP},
        required=("project_slug", "codeowners_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_custom_inbound_filters",
        "List a project's custom inbound filters",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.get_custom_inbound_filter",
        "Get a custom inbound filter with its condition and active state",
        {"project_slug": _project_slug_prop(), "filter_id": _INBOUND_FILTER_ID_PROP},
        required=("project_slug", "filter_id"),
    ),
    _cap(
        "sentry.create_custom_inbound_filter",
        "Create a filter that drops matching errors, logs, metrics or spans at ingest",
        {
            "project_slug": _project_slug_prop(),
            "filter_id": _str("New filter ID; letters, digits and dashes"),
            **_INBOUND_FILTER_PROPS,
        },
        required=("project_slug", "filter_id", "dataType", "conditions"),
        destructive=True,
    ),
    _cap(
        "sentry.update_custom_inbound_filter",
        "Replace a custom inbound filter",
        {
            "project_slug": _project_slug_prop(),
            "filter_id": _INBOUND_FILTER_ID_PROP,
            **_INBOUND_FILTER_PROPS,
        },
        required=("project_slug", "filter_id", "dataType", "conditions"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_custom_inbound_filter",
        "Delete a custom inbound filter so matching data is ingested again",
        {"project_slug": _project_slug_prop(), "filter_id": _INBOUND_FILTER_ID_PROP},
        required=("project_slug", "filter_id"),
        destructive=True,
    ),
    _cap(
        "sentry.list_symbol_sources",
        "List a project's custom symbol sources; stored secrets are removed",
        {
            "project_slug": _project_slug_prop(),
            "source_id": _str("Optional source ID to return just one source"),
        },
        required=("project_slug",),
    ),
    _cap(
        "sentry.create_symbol_source",
        "Add a custom symbol source such as an S3 bucket or symbol server",
        {
            "project_slug": _project_slug_prop(),
            "source_id": _str("Optional unique source ID; generated when omitted"),
            **_SYMBOL_SOURCE_PROPS,
        },
        required=("project_slug", "type", "name"),
        destructive=True,
    ),
    _cap(
        "sentry.update_symbol_source",
        "Replace a custom symbol source",
        {
            "project_slug": _project_slug_prop(),
            "source_id": _SYMBOL_SOURCE_ID_PROP,
            **_SYMBOL_SOURCE_PROPS,
        },
        required=("project_slug", "source_id", "type", "name"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_symbol_source",
        "Delete a custom symbol source",
        {"project_slug": _project_slug_prop(), "source_id": _SYMBOL_SOURCE_ID_PROP},
        required=("project_slug", "source_id"),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_update_project_environments",
        "Hide or show several environments of a project at once",
        {
            "project_slug": _project_slug_prop(),
            "environmentNames": _str_list(
                "Environment names from sentry.list_environments", minItems=1
            ),
            "isHidden": _bool("True hides the environments, false shows them"),
        },
        required=("project_slug", "environmentNames", "isHidden"),
        destructive=True,
    ),
    _cap(
        "sentry.bulk_upsert_code_mappings",
        "Create or update several code mappings for one project and repository",
        {
            "project": {
                **_project_slug_prop(),
                "description": "Project slug to configure, from sentry.list_projects",
            },
            "repository": _str("Repository name as shown in sentry.list_repositories"),
            "mappings": {
                "type": "array",
                "minItems": 1,
                "maxItems": 300,
                "items": {
                    "type": "object",
                    "properties": {
                        "stackRoot": _str("Stack trace path prefix"),
                        "sourceRoot": _str("Repository path prefix"),
                    },
                    "required": ["stackRoot", "sourceRoot"],
                },
                "description": "Stack root and source root pairs",
            },
            "provider": _str(
                "Repository provider used to find the repository, such as github"
            ),
            "default_branch": _str(
                "Branch to use; inferred from the integration when omitted"
            ),
        },
        required=("project", "repository", "mappings"),
        destructive=True,
    ),
    _cap(
        "sentry.list_code_mapping_prefixes",
        "List stack trace path prefixes seen in a project, to help build code mappings",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
]

# --- Explore extras: issue views, starred spans, profiling, AI, Seer ---
_TIME_FILTER_PROPS = {
    "project": _projects_prop(),
    "environment": _environments_prop(),
    "statsPeriod": _stats_period_prop(),
    "start": _start_prop(),
    "end": _end_prop(),
}

CAPABILITIES += [
    _cap(
        "sentry.list_issue_views",
        "List saved issue views (issue stream tabs) in the organization",
        {
            "query": _str("Filter views by name"),
            "createdBy": {
                "type": "string",
                "enum": ["me", "others"],
                "description": "Only views created by the token owner or by others",
            },
            "sort": _str("Sort field such as popularity, -visited or name"),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.create_issue_view",
        "Save an issue view with a query, projects and time range",
        {
            "name": _str("View name"),
            "query": _str("Issue search query such as is:unresolved level:error"),
            "projects": {
                "type": "array",
                "items": {"type": "integer"},
                "description": "Project IDs in the view; -1 means all projects",
            },
            "environments": _str_list("Environment names; empty means all"),
            "timeFilters": {
                "type": "object",
                "properties": {
                    "period": _str("Relative period such as 14d"),
                    "start": _start_prop(),
                    "end": _end_prop(),
                    "utc": _bool("Interpret the range as UTC"),
                },
                "description": "Time range for the view",
            },
            "querySort": {
                "type": "string",
                "enum": [
                    "date",
                    "new",
                    "trends",
                    "freq",
                    "user",
                    "inbox",
                    "recommended",
                ],
                "description": "Sort order for issues in the view",
            },
            "starred": _bool("Star the view for the token owner"),
        },
        required=("name", "query"),
        destructive=True,
    ),
    _cap(
        "sentry.star_service_span",
        "Star a service span so it is pinned in the insights views",
        {
            "project_id": _int(
                "Numeric project ID from sentry.list_projects", minimum=1
            ),
            "service_span": _str("Service span name, usually a transaction name"),
        },
        required=("project_id", "service_span"),
        destructive=True,
    ),
    _cap(
        "sentry.unstar_service_span",
        "Remove the star from a service span",
        {
            "project_id": _int(
                "Numeric project ID from sentry.list_projects", minimum=1
            ),
            "service_span": _str("Service span name, usually a transaction name"),
        },
        required=("project_id", "service_span"),
        destructive=True,
    ),
    _cap(
        "sentry.get_dropped_events",
        "Get a time series of events dropped by filters, rate limits or quotas",
        {
            "dataset": {
                "type": "string",
                "enum": _DATASET_ENUM,
                "description": "Dataset to report drops for",
            },
            **_TIME_FILTER_PROPS,
            "interval": _int("Bucket size in seconds", minimum=1),
            "outcome": {
                "type": "string",
                "enum": [
                    "filtered",
                    "rate_limited",
                    "invalid",
                    "abuse",
                    "client_discard",
                    "cardinality_limited",
                ],
                "description": "Only drops with this outcome",
            },
            "reason": _str("Only drops with this reason"),
        },
        required=("dataset",),
    ),
    _cap(
        "sentry.list_trace_metrics",
        "List application metrics sent through tracing",
        {
            **_TIME_FILTER_PROPS,
            "query": _str("Metric search query"),
            "sort": _str("Sort field such as -count or name"),
            "contextOnly": _bool("Only metrics that have authored context"),
        },
    ),
    _cap(
        "sentry.get_trace_item_stats",
        "Compute attribute distributions over spans or occurrences",
        {
            "statsType": _str_list(
                "Statistics to compute, such as attributeDistributions", minItems=1
            ),
            "itemType": {
                "type": "string",
                "enum": ["spans", "occurrences"],
                "description": "Dataset; Sentry defaults to spans",
            },
            "query": _str("Sentry search query applied before computing"),
            "substringMatch": _str("Only attribute names containing this text"),
            "traceItemsLimit": _int("Maximum items sampled for the stats", minimum=1),
            **_TIME_FILTER_PROPS,
            "cursor": _cursor_prop(),
        },
        required=("statsType",),
    ),
    _cap(
        "sentry.list_ai_conversations",
        "List AI agent conversations captured by Sentry's AI monitoring",
        {
            **_TIME_FILTER_PROPS,
            "query": _str(
                "Span search query; matches conversations with any matching span"
            ),
            "per_page": _per_page_prop(10),
            "cursor": _cursor_prop(),
        },
    ),
    _cap(
        "sentry.get_ai_conversation",
        "Get the spans or transcript of one AI agent conversation",
        {
            "conversation_id": _str(
                "Conversation ID from sentry.list_ai_conversations"
            ),
            "view": {
                "type": "string",
                "enum": ["timeline", "transcript"],
                "default": "timeline",
                "description": "Raw spans or a normalized message transcript",
            },
            **_TIME_FILTER_PROPS,
            "per_page": _per_page_prop(),
            "cursor": _cursor_prop(),
        },
        required=("conversation_id",),
    ),
    _cap(
        "sentry.get_profiling_flamegraph",
        "Get an aggregated flamegraph from sampled profiles",
        {
            **_TIME_FILTER_PROPS,
            "query": _str("Filter such as transaction:/checkout"),
            "dataSource": {
                "type": "string",
                "enum": ["transactions", "profiles", "functions", "spans"],
                "description": "Which profiles feed the flamegraph",
            },
            "fingerprint": _int(
                "Function fingerprint from a functions query; needs dataSource=functions"
            ),
        },
    ),
    _cap(
        "sentry.get_profiling_chunks",
        "Get continuous profiling chunks for one profiler session",
        {
            "project": _str("Numeric project ID from sentry.list_projects"),
            "profiler_id": _str("Profiler ID from a span or transaction"),
            "statsPeriod": _stats_period_prop(),
            "start": _start_prop(),
            "end": _end_prop(),
        },
        required=("project", "profiler_id"),
    ),
    _cap(
        "sentry.get_profile",
        "Get one transaction profile",
        {
            "project_slug": _project_slug_prop(),
            "profile_id": _str("Profile ID from a transaction or sentry.get_trace"),
        },
        required=("project_slug", "profile_id"),
    ),
    _cap(
        "sentry.list_seer_models",
        "List the AI models Seer currently uses",
        {},
    ),
]

# --- Data forwarding, custom integrations, mobile builds ---
_FORWARDER_ID_PROP = _enum_ref(
    "sentry.list_data_forwarders",
    "$.forwarders[*].id",
    "$.forwarders[*].provider",
    "Data forwarder ID from sentry.list_data_forwarders",
)

_FORWARDER_PROPS = {
    "provider": {
        "type": "string",
        "enum": ["segment", "sqs", "splunk"],
        "description": "Destination service",
    },
    "config": {
        "type": "object",
        "properties": {
            "write_key": _str("Segment write key", writeOnly=True),
            "queue_url": _str("SQS queue URL"),
            "region": _str("AWS region of the SQS queue"),
            "access_key": _str("AWS access key ID for SQS"),
            "secret_key": _str("AWS secret access key for SQS", writeOnly=True),
            "message_group_id": _str("SQS message group ID for FIFO queues"),
            "s3_bucket": _str("Optional S3 bucket for large SQS payloads"),
            "instance_url": _str("Splunk HTTP Event Collector URL"),
            "index": _str("Splunk index"),
            "source": _str("Splunk source"),
            "token": _str("Splunk HEC token", writeOnly=True),
        },
        "description": "Provider settings; secrets are write-only and never returned",
    },
    "is_enabled": _bool("Whether events are forwarded"),
    "enroll_new_projects": _bool("Enroll new projects automatically"),
    "project_ids": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Project IDs to forward; projects left out are unenrolled",
    },
}

_SENTRY_APP_PROP = _enum_ref(
    "sentry.list_sentry_apps",
    "$.apps[*].slug",
    "$.apps[*].name",
    "Custom integration slug from sentry.list_sentry_apps",
)

_SENTRY_APP_SCOPES = [
    "project:read",
    "project:write",
    "project:admin",
    "project:releases",
    "team:read",
    "team:write",
    "team:admin",
    "event:read",
    "event:write",
    "event:admin",
    "org:read",
    "org:write",
    "org:admin",
    "member:read",
    "member:write",
    "member:admin",
    "alerts:read",
    "alerts:write",
]

_STATUS_CHECK_SKIP_PROPS = {
    "project_slug": _project_slug_prop(),
    "sha": _str("Full 40-character lowercase commit SHA", pattern="^[0-9a-f]{40}$"),
    "repository": _str("Repository in owner/name form"),
    "provider": {
        "type": "string",
        "enum": ["github", "github_enterprise"],
        "description": "Repository host",
    },
}

CAPABILITIES += [
    _cap(
        "sentry.list_data_forwarders",
        "List data forwarders that send events to Segment, SQS or Splunk",
        {},
    ),
    _cap(
        "sentry.create_data_forwarder",
        "Create a data forwarder to Segment, SQS or Splunk",
        {
            "organization_id": _int(
                "Numeric organization ID from sentry.get_organization"
            ),
            **_FORWARDER_PROPS,
        },
        required=("organization_id", "provider", "config"),
        destructive=True,
    ),
    _cap(
        "sentry.update_data_forwarder",
        "Replace a data forwarder's settings or enrolled projects",
        {
            "data_forwarder_id": _FORWARDER_ID_PROP,
            "organization_id": _int(
                "Numeric organization ID from sentry.get_organization"
            ),
            **_FORWARDER_PROPS,
        },
        required=("data_forwarder_id", "organization_id", "provider"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_data_forwarder",
        "Delete a data forwarder and stop sending events to its destination",
        {"data_forwarder_id": _FORWARDER_ID_PROP},
        required=("data_forwarder_id",),
        destructive=True,
    ),
    _cap(
        "sentry.get_sentry_app",
        "Get a custom integration owned by this organization; secrets are removed",
        {"sentry_app_slug": _SENTRY_APP_PROP},
        required=("sentry_app_slug",),
    ),
    _cap(
        "sentry.update_sentry_app",
        "Update an owned custom integration's name, scopes, webhooks or UI schema",
        {
            "sentry_app_slug": _SENTRY_APP_PROP,
            "name": _str("Integration name"),
            "scopes": {
                "type": "array",
                "items": {"type": "string", "enum": _SENTRY_APP_SCOPES},
                "description": "API scopes the integration's token gets",
            },
            "author": _str("Integration author"),
            "events": _str_list("Webhook resources such as issue, error or comment"),
            "webhookUrl": _str("Webhook destination URL", format="uri"),
            "redirectUrl": _str("Post-install redirect URL", format="uri"),
            "isAlertable": _bool("Allow the integration in alert actions"),
            "overview": _str("Integration description"),
            "verifyInstall": _bool("Require installs to be verified"),
            "allowedOrigins": _str_list("Origins allowed for CORS"),
            "schema": _obj("UI component schema"),
            "webhookHeaders": _str_list("Extra webhook headers as Header-Name: value"),
        },
        required=("sentry_app_slug", "name", "scopes"),
        destructive=True,
    ),
    _cap(
        "sentry.delete_sentry_app",
        "Delete a custom integration this organization owns and uninstall it everywhere",
        {"sentry_app_slug": _SENTRY_APP_PROP},
        required=("sentry_app_slug",),
        destructive=True,
    ),
    _cap(
        "sentry.update_repository_settings",
        "Turn Seer code review on or off for repositories",
        {
            "repositoryIds": {
                "type": "array",
                "items": {"type": "integer"},
                "minItems": 1,
                "maxItems": 1000,
                "description": "Repository IDs from sentry.list_repositories",
            },
            "enabledCodeReview": _bool("Enable automated code review"),
            "codeReviewTriggers": _str_list(
                "Events that trigger a review, such as on_ready_for_review"
            ),
        },
        required=("repositoryIds",),
        destructive=True,
    ),
    _cap(
        "sentry.delete_issue_external_issue",
        "Delete an external issue link created by a custom integration",
        {
            "issue_id": _issue_id_prop(),
            "external_issue_id": _str("Link ID from sentry.list_issue_external_issues"),
        },
        required=("issue_id", "external_issue_id"),
        destructive=True,
    ),
    _cap(
        "sentry.get_build_install_details",
        "Get install details for a mobile build",
        {
            "artifact_id": _str(
                "Mobile build artifact ID from Sentry build distribution"
            )
        },
        required=("artifact_id",),
    ),
    _cap(
        "sentry.get_build_size_analysis",
        "Get the size analysis of a mobile build, optionally against a base build",
        {
            "artifact_id": _str(
                "Mobile build artifact ID from Sentry build distribution"
            ),
            "baseArtifactId": _str(
                "Artifact ID to compare against; Sentry picks a base when omitted"
            ),
        },
        required=("artifact_id",),
    ),
    _cap(
        "sentry.get_latest_installable_build",
        "Find the newest installable mobile build for an app",
        {
            "project_slug": _project_slug_prop(),
            "appId": _str("App identifier such as com.acme.app"),
            "platform": {
                "type": "string",
                "enum": ["apple", "android"],
                "description": "App platform",
            },
            "buildVersion": _str("Current version, to check for an update"),
            "buildNumber": _str("Current build number, to check for an update"),
            "buildConfiguration": _str("Only builds with this configuration name"),
        },
        required=("project_slug", "appId", "platform"),
    ),
    _cap(
        "sentry.get_size_status_check_rules",
        "Get the rules that fail mobile build size status checks",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.skip_size_status_check",
        "Mark the mobile build size status check as skipped for a commit",
        dict(_STATUS_CHECK_SKIP_PROPS),
        required=("project_slug", "sha", "repository", "provider"),
        destructive=True,
    ),
    _cap(
        "sentry.get_snapshot",
        "Get a mobile UI snapshot set and its image metadata",
        {
            "snapshot_id": _str("Snapshot ID from Sentry snapshot testing"),
            "compact_metadata": _bool("Return trimmed image metadata"),
        },
        required=("snapshot_id",),
    ),
    _cap(
        "sentry.get_latest_base_snapshot",
        "Get the latest base snapshot for an app and branch",
        {
            "app_id": _str("App identifier such as com.acme.app"),
            "branch": _str("Git branch to match"),
            "project": _str("Project ID or slug to scope the lookup"),
            "compact_metadata": _bool("Return trimmed image metadata"),
        },
        required=("app_id",),
    ),
    _cap(
        "sentry.delete_snapshot",
        "Delete a mobile UI snapshot set",
        {"snapshot_id": _str("Snapshot ID from Sentry snapshot testing")},
        required=("snapshot_id",),
        destructive=True,
    ),
    _cap(
        "sentry.get_snapshot_status_check_rules",
        "Get the rules for mobile snapshot status checks",
        {"project_slug": _project_slug_prop()},
        required=("project_slug",),
    ),
    _cap(
        "sentry.skip_snapshot_status_check",
        "Mark the mobile snapshot status check as skipped for a commit",
        dict(_STATUS_CHECK_SKIP_PROPS),
        required=("project_slug", "sha", "repository", "provider"),
        destructive=True,
    ),
]
