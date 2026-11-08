"""Asana connector capability declarations."""


def _workspace_gid_prop():
    return {
        "type": "string",
        "description": "Asana workspace GID",
        "x-enum-from": "asana.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].gid",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _project_gid_prop():
    return {
        "type": "string",
        "description": "Asana project GID (per-workspace)",
        "x-enum-from": "asana.list_projects",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.projects[*].gid",
        "x-enum-label-path": "$.projects[*].name",
        "x-enum-depends-on": ["workspace_gid"],
    }


def _section_gid_prop():
    return {
        "type": "string",
        "description": "Asana section GID (per-project)",
        "x-enum-from": "asana.list_sections",
        "x-enum-from-args": {"project_gid": "$param:project_gid"},
        "x-enum-value-path": "$.sections[*].gid",
        "x-enum-label-path": "$.sections[*].name",
        "x-enum-depends-on": ["project_gid"],
    }


def _team_gid_prop():
    return {
        "type": "string",
        "description": "Asana team GID (per-workspace)",
        "x-enum-from": "asana.list_teams",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.teams[*].gid",
        "x-enum-label-path": "$.teams[*].name",
        "x-enum-depends-on": ["workspace_gid"],
    }


def _assignee_gid_prop():
    return {
        "type": "string",
        "description": "Asana user GID",
        "x-enum-from": "asana.list_users",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.users[*].gid",
        "x-enum-label-path": "$.users[*].name",
        "x-enum-depends-on": ["workspace_gid"],
    }


def _tag_gid_prop():
    return {
        "type": "string",
        "description": "Asana tag GID",
        "x-enum-from": "asana.list_tags",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.tags[*].gid",
        "x-enum-label-path": "$.tags[*].name",
        "x-enum-depends-on": ["workspace_gid"],
    }


def _user_gid_prop(
    description="User GID from list_users, or me for the authenticated user.",
):
    prop = _assignee_gid_prop()
    prop["description"] = description
    return prop


def _task_gid_prop(
    description="Task GID from a prior list_tasks, search_tasks, or get_task call.",
):
    return {"type": "string", "description": description}


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str, **extra) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _num(description: str) -> dict:
    return {"type": "number", "description": description}


def _obj(description: str) -> dict:
    return {"type": "object", "description": description}


def _gid_list(description: str, item: dict | None = None) -> dict:
    return {
        "type": "array",
        "items": item or {"type": "string"},
        "description": description,
    }


def _date(description: str) -> dict:
    return {"type": "string", "format": "date", "description": description}


def _datetime(description: str) -> dict:
    return {"type": "string", "format": "date-time", "description": description}


_OPT_FIELDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Extra fields to return (e.g. notes, due_on). Asana returns gid and name by default.",
}

_COLOR_PROP = {
    "type": "string",
    "description": "Asana color name (e.g. dark-green, light-blue, none).",
}

_WEBHOOK_FILTERS_PROP = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "resource_type": _str("Resource type to match (e.g. task, story)."),
            "resource_subtype": _str("Resource subtype to match (e.g. milestone)."),
            "action": _str("Event action to match (e.g. changed, added, removed)."),
            "fields": _gid_list("Only fire when these fields change (e.g. due_on)."),
        },
    },
    "description": "Event filters. Asana only delivers events that match one of these.",
}

_TEAM_ACCESS_LEVEL = {
    "type": "string",
    "enum": ["all_team_members", "only_team_admins"],
}

_TEAM_PROPS = {
    "name": _str("Team name."),
    "description": _str("Plain-text team description."),
    "html_description": _str(
        "Rich-text description in Asana HTML. Overrides description."
    ),
    "visibility": {
        "type": "string",
        "enum": ["secret", "request_to_join", "public"],
        "description": "Who can find and join the team.",
    },
    "edit_team_name_or_description_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can edit the team name and description.",
    },
    "edit_team_visibility_or_trash_team_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can change visibility or delete the team.",
    },
    "member_invite_management_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can invite members.",
    },
    "guest_invite_management_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can invite guests.",
    },
    "join_request_management_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can approve join requests.",
    },
    "team_member_removal_access_level": {
        **_TEAM_ACCESS_LEVEL,
        "description": "Who can remove members.",
    },
    "team_content_management_access_level": {
        "type": "string",
        "enum": ["no_restriction", "only_team_admins"],
        "description": "Who can create and manage team content.",
    },
    "endorsed": _bool("Mark the team as endorsed by admins."),
}

_CUSTOM_FIELD_PROPS = {
    "name": _str("Field name shown in Asana."),
    "description": _str("Help text shown with the field."),
    "precision": _int(
        "Decimal places for number fields (0 to 6).", minimum=0, maximum=6
    ),
    "format": {
        "type": "string",
        "enum": ["currency", "identifier", "percentage", "custom", "duration", "none"],
        "description": "Display format for number fields.",
    },
    "currency_code": _str("ISO 4217 currency code for currency fields (e.g. USD)."),
    "custom_label": _str("Unit label for custom-format number fields (e.g. pts)."),
    "custom_label_position": {
        "type": ["string", "null"],
        "enum": ["prefix", "suffix", None],
        "description": "Where the custom label appears. Null clears it.",
    },
    "has_notifications_enabled": _bool("Notify followers when the value changes."),
    "input_restrictions": _gid_list(
        "Allowed object types for reference fields (e.g. task, project)."
    ),
    "id_prefix": _str("Prefix for auto-numbered ID fields (e.g. ENG)."),
}

_MEMBERSHIP_ACCESS_PROP = {
    "type": "string",
    "enum": ["admin", "editor", "commenter", "viewer", "user"],
    "description": "Access level. Valid values depend on the parent type.",
}

_PROJECT_DUPLICATE_INCLUDE = [
    "allocations",
    "forms",
    "members",
    "notes",
    "permissions",
    "task_assignee",
    "task_attachments",
    "task_dates",
    "task_dependencies",
    "task_followers",
    "task_notes",
    "task_projects",
    "task_subtasks",
    "task_tags",
    "task_templates",
    "task_type_default",
]

_TASK_SUBTYPE_PROP = {
    "type": "string",
    "enum": ["default_task", "milestone", "approval", "custom"],
    "description": "Task kind. Use milestone or approval for special tasks.",
}

_APPROVAL_STATUS_PROP = {
    "type": "string",
    "enum": ["pending", "approved", "rejected", "changes_requested"],
    "description": "Approval state. Only valid on approval tasks.",
}


def _webhook_gid_prop():
    return {
        "type": "string",
        "description": "Webhook GID from list_webhooks.",
        "x-enum-from": "asana.list_webhooks",
        "x-enum-from-args": {"workspace_gid": "$param:workspace_gid"},
        "x-enum-value-path": "$.webhooks[*].gid",
        "x-enum-label-path": "$.webhooks[*].target",
        "x-enum-depends-on": ["workspace_gid"],
    }


def _enum_prop(description, source, list_key, depends_on, label="name"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-from-args": {depends_on: f"$param:{depends_on}"},
        "x-enum-value-path": f"$.{list_key}[*].gid",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
        "x-enum-depends-on": [depends_on],
    }


def _custom_field_gid_prop():
    return _enum_prop(
        "Custom field GID from list_custom_fields.",
        "asana.list_custom_fields",
        "custom_fields",
        "workspace_gid",
    )


def _project_template_gid_prop():
    return _enum_prop(
        "Project template GID from list_project_templates.",
        "asana.list_project_templates",
        "project_templates",
        "workspace_gid",
    )


def _task_template_gid_prop():
    return _enum_prop(
        "Task template GID from list_task_templates.",
        "asana.list_task_templates",
        "task_templates",
        "project_gid",
    )


def _portfolio_gid_prop():
    return _enum_prop(
        "Portfolio GID from list_portfolios.",
        "asana.list_portfolios",
        "portfolios",
        "workspace_gid",
    )


def _goal_gid_prop():
    return _enum_prop(
        "Goal GID from list_goals.", "asana.list_goals", "goals", "workspace_gid"
    )


def _time_period_gid_prop():
    return _enum_prop(
        "Time period GID from list_time_periods.",
        "asana.list_time_periods",
        "time_periods",
        "workspace_gid",
        label="display_name",
    )


_PORTFOLIO_PROPS = {
    "name": _str("Portfolio name."),
    "color": _COLOR_PROP,
    "public": _bool("Visible to everyone in the workspace."),
    "start_on": _date("Portfolio start date (e.g. 2026-01-01). Requires due_on."),
    "due_on": _date("Portfolio due date (e.g. 2026-12-31)."),
    "default_access_level": {
        "type": "string",
        "enum": ["admin", "editor", "viewer"],
        "description": "Access level new members get by default.",
    },
}

_GOAL_PROPS = {
    "name": _str("Goal name."),
    "notes": _str("Plain-text goal description."),
    "html_notes": _str("Rich-text description in Asana HTML. Overrides notes."),
    "due_on": _date("Goal due date (e.g. 2026-12-31)."),
    "start_on": _date("Goal start date (e.g. 2026-01-01). Requires due_on."),
    "is_workspace_level": _bool("Company-wide goal instead of a team goal."),
    "team_gid": _team_gid_prop(),
    "time_period_gid": _time_period_gid_prop(),
    "owner_gid": _user_gid_prop("Goal owner user GID from list_users."),
}


def _time_tracking_category_gid_prop():
    return _enum_prop(
        "Time tracking category GID from list_time_tracking_categories.",
        "asana.list_time_tracking_categories",
        "time_tracking_categories",
        "workspace_gid",
    )


_TIME_ENTRY_PROPS = {
    "duration_minutes": _int("Minutes of time to log (e.g. 90).", minimum=1),
    "entered_on": _date("Day the work happened (e.g. 2026-06-01). Defaults to today."),
    "attributable_to_gid": _project_gid_prop(),
    "assignee_gid": _user_gid_prop("User the time belongs to. Defaults to you."),
    "billable_status": {
        "type": "string",
        "enum": ["billable", "nonBillable", "notApplicable"],
        "description": "Whether the time is billable.",
    },
    "description": _str("Note about the work done."),
    "category_gids": _gid_list(
        "Time tracking category GIDs to tag the entry with.",
        _time_tracking_category_gid_prop(),
    ),
}


def _table_gid_prop():
    return _enum_prop(
        "Table GID from list_tables.", "asana.list_tables", "tables", "workspace_gid"
    )


def _role_gid_prop():
    return _enum_prop(
        "Role GID from list_roles.", "asana.list_roles", "roles", "workspace_gid"
    )


_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
    "description": "Maximum number of items per page (Asana caps at 100)",
}

_OFFSET_PROP = {
    "type": "string",
    "description": "Pagination offset token from a prior response's next_offset",
}


SCOPE_WORKSPACES_READ = "workspaces:read"
SCOPE_PROJECTS_READ = "projects:read"
SCOPE_PROJECTS_WRITE = "projects:write"
SCOPE_TASKS_READ = "tasks:read"
SCOPE_TASKS_WRITE = "tasks:write"
SCOPE_TASKS_DELETE = "tasks:delete"
SCOPE_PROJECTS_DELETE = "projects:delete"
SCOPE_USERS_READ = "users:read"
SCOPE_TEAMS_READ = "teams:read"
SCOPE_TEAM_MEMBERSHIPS_READ = "team_memberships:read"
SCOPE_TYPEAHEAD_READ = "workspaces.typeahead:read"
SCOPE_STORIES_READ = "stories:read"
SCOPE_STORIES_WRITE = "stories:write"
SCOPE_STORIES_DELETE = "stories:delete"
SCOPE_TAGS_READ = "tags:read"
SCOPE_TAGS_WRITE = "tags:write"
SCOPE_ATTACHMENTS_READ = "attachments:read"
SCOPE_ATTACHMENTS_WRITE = "attachments:write"
SCOPE_ATTACHMENTS_DELETE = "attachments:delete"
SCOPE_CUSTOM_FIELDS_READ = "custom_fields:read"
SCOPE_CUSTOM_FIELDS_WRITE = "custom_fields:write"
SCOPE_PROJECT_TEMPLATES_READ = "project_templates:read"
SCOPE_TASK_TEMPLATES_READ = "task_templates:read"
SCOPE_JOBS_READ = "jobs:read"
SCOPE_WEBHOOKS_READ = "webhooks:read"
SCOPE_WEBHOOKS_WRITE = "webhooks:write"
SCOPE_WEBHOOKS_DELETE = "webhooks:delete"
SCOPE_PORTFOLIOS_READ = "portfolios:read"
SCOPE_PORTFOLIOS_WRITE = "portfolios:write"
SCOPE_GOALS_READ = "goals:read"
SCOPE_GOALS_WRITE = "goals:write"
SCOPE_TIME_TRACKING_ENTRIES_READ = "time_tracking_entries:read"
SCOPE_TIME_TRACKING_CATEGORIES_READ = "time_tracking_categories:read"
SCOPE_TIME_TRACKING_CATEGORIES_WRITE = "time_tracking_categories:write"
SCOPE_TIME_TRACKING_CATEGORIES_DELETE = "time_tracking_categories:delete"
SCOPE_TIMESHEET_APPROVAL_STATUSES_READ = "timesheet_approval_statuses:read"
SCOPE_TIMESHEET_APPROVAL_STATUSES_WRITE = "timesheet_approval_statuses:write"
SCOPE_NOTIFICATIONS_READ = "notifications:read"
SCOPE_NOTIFICATIONS_WRITE = "notifications:write"
SCOPE_OOO_ENTRIES_READ = "ooo_entries:read"
SCOPE_OOO_ENTRIES_WRITE = "ooo_entries:write"
SCOPE_OOO_ENTRIES_DELETE = "ooo_entries:delete"
SCOPE_CUSTOM_TYPES_READ = "custom_types:read"
SCOPE_PROJECT_PORTFOLIO_SETTINGS_READ = "project_portfolio_settings:read"
SCOPE_PROJECT_PORTFOLIO_SETTINGS_WRITE = "project_portfolio_settings:write"
SCOPE_TABLES_READ = "tables:read"
SCOPE_TABLES_WRITE = "tables:write"
SCOPE_TABLES_DELETE = "tables:delete"
SCOPE_RECORDS_READ = "records:read"
SCOPE_RECORDS_WRITE = "records:write"
SCOPE_RECORDS_DELETE = "records:delete"
SCOPE_ROLES_READ = "roles:read"
SCOPE_ROLES_WRITE = "roles:write"
SCOPE_ROLES_DELETE = "roles:delete"
SCOPE_DEFAULT = "default"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_WORKSPACES_READ,
        "label": "Read your Asana workspaces",
        "default": True,
    },
    {
        "scope": SCOPE_PROJECTS_READ,
        "label": "Read Asana projects",
        "default": True,
    },
    {
        "scope": SCOPE_PROJECTS_WRITE,
        "label": "Create and modify Asana projects",
        "default": False,
    },
    {
        "scope": SCOPE_TASKS_READ,
        "label": "Read Asana tasks and subtasks",
        "default": True,
    },
    {
        "scope": SCOPE_TASKS_WRITE,
        "label": "Create and modify Asana tasks",
        "default": False,
    },
    {
        "scope": SCOPE_TASKS_DELETE,
        "label": "Delete Asana tasks",
        "default": False,
    },
    {
        "scope": SCOPE_PROJECTS_DELETE,
        "label": "Delete Asana projects",
        "default": False,
    },
    {
        "scope": SCOPE_USERS_READ,
        "label": "Read Asana user profiles and favorites",
        "default": True,
    },
    {
        "scope": SCOPE_TEAMS_READ,
        "label": "Read Asana teams",
        "default": True,
    },
    {
        "scope": SCOPE_TEAM_MEMBERSHIPS_READ,
        "label": "Read Asana team memberships",
        "default": True,
    },
    {
        "scope": SCOPE_TYPEAHEAD_READ,
        "label": "Search Asana objects by name (typeahead)",
        "default": True,
    },
    {
        "scope": SCOPE_STORIES_READ,
        "label": "Read Asana comments and activity stories",
        "default": True,
    },
    {
        "scope": SCOPE_STORIES_WRITE,
        "label": "Post and edit Asana comments",
        "default": False,
    },
    {
        "scope": SCOPE_STORIES_DELETE,
        "label": "Delete Asana comments",
        "default": False,
    },
    {
        "scope": SCOPE_TAGS_READ,
        "label": "Read Asana tags",
        "default": True,
    },
    {
        "scope": SCOPE_TAGS_WRITE,
        "label": "Create and modify Asana tags",
        "default": False,
    },
    {
        "scope": SCOPE_ATTACHMENTS_READ,
        "label": "Read Asana attachments",
        "default": True,
    },
    {
        "scope": SCOPE_ATTACHMENTS_WRITE,
        "label": "Upload Asana attachments",
        "default": False,
    },
    {
        "scope": SCOPE_ATTACHMENTS_DELETE,
        "label": "Delete Asana attachments",
        "default": False,
    },
    {
        "scope": SCOPE_CUSTOM_FIELDS_READ,
        "label": "Read Asana custom field definitions",
        "default": True,
    },
    {
        "scope": SCOPE_CUSTOM_FIELDS_WRITE,
        "label": "Create and modify Asana custom fields",
        "default": False,
    },
    {
        "scope": SCOPE_PROJECT_TEMPLATES_READ,
        "label": "Read Asana project templates",
        "default": True,
    },
    {
        "scope": SCOPE_TASK_TEMPLATES_READ,
        "label": "Read Asana task templates",
        "default": True,
    },
    {
        "scope": SCOPE_JOBS_READ,
        "label": "Check progress of Asana background jobs",
        "default": True,
    },
    {
        "scope": SCOPE_WEBHOOKS_READ,
        "label": "Read Asana webhook subscriptions",
        "default": True,
    },
    {
        "scope": SCOPE_WEBHOOKS_WRITE,
        "label": "Create and modify Asana webhook subscriptions",
        "default": False,
    },
    {
        "scope": SCOPE_WEBHOOKS_DELETE,
        "label": "Delete Asana webhook subscriptions",
        "default": False,
    },
    {
        "scope": SCOPE_PORTFOLIOS_READ,
        "label": "Read Asana portfolios",
        "default": True,
    },
    {
        "scope": SCOPE_PORTFOLIOS_WRITE,
        "label": "Create and modify Asana portfolios",
        "default": False,
    },
    {
        "scope": SCOPE_GOALS_READ,
        "label": "Read Asana goals",
        "default": True,
    },
    {
        "scope": SCOPE_GOALS_WRITE,
        "label": "Manage custom fields on Asana goals",
        "default": False,
    },
    {
        "scope": SCOPE_TIME_TRACKING_ENTRIES_READ,
        "label": "Read Asana time tracking entries",
        "default": True,
    },
    {
        "scope": SCOPE_TIME_TRACKING_CATEGORIES_READ,
        "label": "Read Asana time tracking categories",
        "default": True,
    },
    {
        "scope": SCOPE_TIME_TRACKING_CATEGORIES_WRITE,
        "label": "Create and modify Asana time tracking categories",
        "default": False,
    },
    {
        "scope": SCOPE_TIME_TRACKING_CATEGORIES_DELETE,
        "label": "Delete Asana time tracking categories",
        "default": False,
    },
    {
        "scope": SCOPE_TIMESHEET_APPROVAL_STATUSES_READ,
        "label": "Read Asana timesheet approval statuses",
        "default": True,
    },
    {
        "scope": SCOPE_TIMESHEET_APPROVAL_STATUSES_WRITE,
        "label": "Submit and approve Asana timesheets",
        "default": False,
    },
    {
        "scope": SCOPE_NOTIFICATIONS_READ,
        "label": "Read your Asana inbox notifications",
        "default": True,
    },
    {
        "scope": SCOPE_NOTIFICATIONS_WRITE,
        "label": "Mark Asana inbox notifications read or unread",
        "default": False,
    },
    {
        "scope": SCOPE_OOO_ENTRIES_READ,
        "label": "Read Asana out-of-office periods",
        "default": True,
    },
    {
        "scope": SCOPE_OOO_ENTRIES_WRITE,
        "label": "Create and modify Asana out-of-office periods",
        "default": False,
    },
    {
        "scope": SCOPE_OOO_ENTRIES_DELETE,
        "label": "Delete Asana out-of-office periods",
        "default": False,
    },
    {
        "scope": SCOPE_CUSTOM_TYPES_READ,
        "label": "Read Asana custom task types",
        "default": True,
    },
    {
        "scope": SCOPE_PROJECT_PORTFOLIO_SETTINGS_READ,
        "label": "Read how Asana projects inherit portfolio access",
        "default": True,
    },
    {
        "scope": SCOPE_PROJECT_PORTFOLIO_SETTINGS_WRITE,
        "label": "Change how Asana projects inherit portfolio access",
        "default": False,
    },
    {
        "scope": SCOPE_TABLES_READ,
        "label": "Read Asana tables",
        "default": True,
    },
    {
        "scope": SCOPE_TABLES_WRITE,
        "label": "Create and modify Asana tables",
        "default": False,
    },
    {
        "scope": SCOPE_TABLES_DELETE,
        "label": "Delete Asana tables",
        "default": False,
    },
    {
        "scope": SCOPE_RECORDS_READ,
        "label": "Read Asana table records",
        "default": True,
    },
    {
        "scope": SCOPE_RECORDS_WRITE,
        "label": "Create and modify Asana table records",
        "default": False,
    },
    {
        "scope": SCOPE_RECORDS_DELETE,
        "label": "Delete Asana table records",
        "default": False,
    },
    {
        "scope": SCOPE_ROLES_READ,
        "label": "Read Asana custom permission roles",
        "default": True,
    },
    {
        "scope": SCOPE_ROLES_WRITE,
        "label": "Create and modify Asana custom permission roles",
        "default": False,
    },
    {
        "scope": SCOPE_ROLES_DELETE,
        "label": "Delete Asana custom permission roles",
        "default": False,
    },
    {
        "scope": SCOPE_DEFAULT,
        "label": "Full Asana access (needed for endpoints without a granular scope)",
        "default": False,
    },
]


CAPABILITIES = [
    # ---- Self / Workspaces / Users / Teams ----------------------------------
    {
        "capability_id": "asana.get_me",
        "provider": "asana",
        "description": "Get the authenticated user",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_USERS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "asana.list_workspaces",
        "provider": "asana",
        "description": "List workspaces the authenticated user belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
        },
        "required_scopes": [SCOPE_WORKSPACES_READ],
    },
    {
        "capability_id": "asana.list_users",
        "provider": "asana",
        "description": "List users in a workspace or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
        },
        "required_scopes": [SCOPE_USERS_READ],
    },
    {
        "capability_id": "asana.list_teams",
        "provider": "asana",
        "description": "List teams in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TEAMS_READ],
    },
    {
        "capability_id": "asana.get_user",
        "provider": "asana",
        "description": "Get a user's profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop("User GID or email from list_users, or me."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["user_gid"],
        },
        "required_scopes": [SCOPE_USERS_READ],
    },
    {
        "capability_id": "asana.update_user",
        "provider": "asana",
        "description": "Update a user's name or workspace-level custom field values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop("User GID or email from list_users, or me."),
                "name": _str("New display name."),
                "custom_fields": _obj(
                    "Custom field values keyed by custom field GID (from list_custom_fields)."
                ),
            },
            "required": ["workspace_gid", "user_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_user_favorites",
        "provider": "asana",
        "description": "List a user's favorited projects, tags, portfolios, or other items",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(),
                "resource_type": {
                    "type": "string",
                    "enum": [
                        "portfolio",
                        "project",
                        "tag",
                        "task",
                        "user",
                        "project_template",
                    ],
                    "description": "Kind of favorite to list.",
                },
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid", "user_gid", "resource_type"],
        },
        "required_scopes": [SCOPE_USERS_READ],
    },
    {
        "capability_id": "asana.get_workspace",
        "provider": "asana",
        "description": "Get a workspace or organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_WORKSPACES_READ],
    },
    {
        "capability_id": "asana.update_workspace",
        "provider": "asana",
        "description": "Rename a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "name": _str("New workspace name."),
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_user_to_workspace",
        "provider": "asana",
        "description": "Invite or add a user to a workspace or organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user": _str("Email address or user GID to add."),
            },
            "required": ["workspace_gid", "user"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_user_from_workspace",
        "provider": "asana",
        "description": "Remove a user from a workspace or organization (admins only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user": _str("Email address or user GID to remove, from list_users."),
            },
            "required": ["workspace_gid", "user"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.typeahead",
        "provider": "asana",
        "description": "Quick name search for tasks, projects, users, tags, and more",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "resource_type": {
                    "type": "string",
                    "enum": [
                        "actor",
                        "agent",
                        "custom_field",
                        "goal",
                        "portfolio",
                        "project",
                        "project_template",
                        "tag",
                        "task",
                        "team",
                        "user",
                    ],
                    "description": "Kind of object to search for.",
                },
                "query": _str("Text to match. Empty returns recent or relevant items."),
                "count": _int(
                    "Maximum results to return (1 to 100).",
                    minimum=1,
                    maximum=100,
                    default=20,
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid", "resource_type"],
        },
        "required_scopes": [SCOPE_TYPEAHEAD_READ],
    },
    {
        "capability_id": "asana.get_team",
        "provider": "asana",
        "description": "Team details: name, description, organization, visibility, and edit settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["team_gid"],
        },
        "required_scopes": [SCOPE_TEAMS_READ],
    },
    {
        "capability_id": "asana.list_user_teams",
        "provider": "asana",
        "description": "List the teams a user belongs to in an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid", "user_gid"],
        },
        "required_scopes": [SCOPE_TEAMS_READ],
    },
    {
        "capability_id": "asana.create_team",
        "provider": "asana",
        "description": "Create a team in an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                **_TEAM_PROPS,
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_team",
        "provider": "asana",
        "description": "Update a team's name, description, visibility, or permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                **_TEAM_PROPS,
            },
            "required": ["team_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_user_to_team",
        "provider": "asana",
        "description": "Make a user a team member; returns the new team membership",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "user": _str("Email address or user GID to add, from list_users."),
            },
            "required": ["team_gid", "user"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_user_from_team",
        "provider": "asana",
        "description": "Take a user out of a team so they lose team project access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "user": _str("Email address or user GID to remove, from list_users."),
            },
            "required": ["team_gid", "user"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_team_memberships",
        "provider": "asana",
        "description": "List memberships of a team, or a user's team memberships",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "user_gid": _user_gid_prop(
                    "User GID from list_users. Used when team_gid is not set."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_TEAM_MEMBERSHIPS_READ],
    },
    {
        "capability_id": "asana.get_team_membership",
        "provider": "asana",
        "description": "Team membership details: user, team, and whether they are guest or admin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_membership_gid": _str(
                    "Team membership GID from list_team_memberships."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["team_membership_gid"],
        },
        "required_scopes": [SCOPE_TEAM_MEMBERSHIPS_READ],
    },
    {
        "capability_id": "asana.list_workspace_memberships",
        "provider": "asana",
        "description": "List memberships of a workspace, or a user's workspace memberships",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_workspace_membership",
        "provider": "asana",
        "description": "Workspace membership details: user, role flags, and active status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_membership_gid": _str(
                    "Workspace membership GID from list_workspace_memberships."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_membership_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    # ---- Projects ----------------------------------------------------------
    {
        "capability_id": "asana.list_projects",
        "provider": "asana",
        "description": "List projects in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "archived": {"type": "boolean"},
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.get_project",
        "provider": "asana",
        "description": "Get detailed information about a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.create_project",
        "provider": "asana",
        "description": "Create a project in a workspace or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "name": {"type": "string"},
                "notes": {"type": "string"},
                "color": {"type": "string"},
                "public": {"type": "boolean"},
                "html_notes": _str(
                    "Rich-text description in Asana HTML. Overrides notes."
                ),
                "owner_gid": _user_gid_prop("Project owner user GID from list_users."),
                "start_on": _date(
                    "Project start date (e.g. 2026-06-01). Requires due_on."
                ),
                "due_on": _date("Project due date (e.g. 2026-09-30)."),
                "privacy_setting": {
                    "type": "string",
                    "enum": ["public_to_workspace", "private_to_team", "private"],
                    "description": "Who can see the project.",
                },
                "default_view": {
                    "type": "string",
                    "enum": ["list", "board", "calendar", "timeline"],
                    "description": "View shown when the project opens.",
                },
                "icon": _str("Project icon name (e.g. board, rocket, bug)."),
                "custom_fields": _obj(
                    "Custom field values keyed by custom field GID (from list_custom_fields)."
                ),
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_project",
        "provider": "asana",
        "description": "Update project fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "name": {"type": "string"},
                "notes": {"type": "string"},
                "archived": {"type": "boolean"},
                "color": {"type": "string"},
                "due_date": {"type": "string"},
                "html_notes": _str(
                    "Rich-text description in Asana HTML. Overrides notes."
                ),
                "owner_gid": _user_gid_prop("Project owner user GID from list_users."),
                "start_on": _date(
                    "Project start date (e.g. 2026-06-01). Requires due_on."
                ),
                "due_on": _date("Project due date (e.g. 2026-09-30)."),
                "privacy_setting": {
                    "type": "string",
                    "enum": ["public_to_workspace", "private_to_team", "private"],
                    "description": "Who can see the project.",
                },
                "default_view": {
                    "type": "string",
                    "enum": ["list", "board", "calendar", "timeline"],
                    "description": "View shown when the project opens.",
                },
                "icon": _str("Project icon name (e.g. board, rocket, bug)."),
                "custom_fields": _obj(
                    "Custom field values keyed by custom field GID (from list_custom_fields)."
                ),
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_project",
        "provider": "asana",
        "description": "Remove a project from the workspace for every member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.duplicate_project",
        "provider": "asana",
        "description": "Asynchronously duplicate a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "name": {"type": "string"},
                "include": {
                    "type": "array",
                    "items": {"type": "string", "enum": _PROJECT_DUPLICATE_INCLUDE},
                    "description": "Optional parts to copy. Tasks, views, and rules always copy.",
                },
                "team_gid": _team_gid_prop(),
                "schedule_dates": {
                    "type": "object",
                    "description": "Shift task dates. Needs task_dates in include.",
                    "properties": {
                        "should_skip_weekends": _bool("Skip weekends when shifting."),
                        "start_on": _date("New first start date. Use this or due_on."),
                        "due_on": _date("New last due date. Use this or start_on."),
                    },
                    "required": ["should_skip_weekends"],
                },
            },
            "required": ["project_gid", "name"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_project_task_counts",
        "provider": "asana",
        "description": "Get task and milestone counts for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.add_project_members",
        "provider": "asana",
        "description": "Add users as members of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "members": _gid_list(
                    "User GIDs or emails to add, from list_users.", _assignee_gid_prop()
                ),
            },
            "required": ["project_gid", "members"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_project_members",
        "provider": "asana",
        "description": "Revoke project access for users; their tasks stay in the project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "members": _gid_list(
                    "User GIDs or emails to remove, from list_users.",
                    _assignee_gid_prop(),
                ),
            },
            "required": ["project_gid", "members"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_project_followers",
        "provider": "asana",
        "description": "Add followers to a project (they become members and get updates)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "followers": _gid_list(
                    "User GIDs or emails to add, from list_users.", _assignee_gid_prop()
                ),
            },
            "required": ["project_gid", "followers"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_project_followers",
        "provider": "asana",
        "description": "Stop users getting notifications for project updates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "followers": _gid_list(
                    "User GIDs or emails to remove, from list_users.",
                    _assignee_gid_prop(),
                ),
            },
            "required": ["project_gid", "followers"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_custom_field_to_project",
        "provider": "asana",
        "description": "Attach a workspace custom field to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "is_important": _bool("Show the field in the project's list view."),
                "insert_before": _str("Custom field GID to place this field before."),
                "insert_after": _str("Custom field GID to place this field after."),
            },
            "required": ["project_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_custom_field_from_project",
        "provider": "asana",
        "description": "Detach a custom field from a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
            },
            "required": ["project_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_project_memberships",
        "provider": "asana",
        "description": "List who has access to a project and at what level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "user_gid": _user_gid_prop("Only return this user's membership."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_project_membership",
        "provider": "asana",
        "description": "Get a single project membership",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_membership_gid": _str(
                    "Project membership GID from list_project_memberships."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_membership_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.save_project_as_template",
        "provider": "asana",
        "description": "Asynchronously save a project as a project template",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "name": _str("Template name."),
                "team_gid": _team_gid_prop(),
                "public": _bool(
                    "Make the template visible to the whole team.", default=False
                ),
            },
            "required": ["project_gid", "name"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Project templates -------------------------------------------------
    {
        "capability_id": "asana.list_project_templates",
        "provider": "asana",
        "description": "List project templates in a workspace or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_PROJECT_TEMPLATES_READ],
    },
    {
        "capability_id": "asana.get_project_template",
        "provider": "asana",
        "description": "Get a project template, including its date and role placeholders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_template_gid": _project_template_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_template_gid"],
        },
        "required_scopes": [SCOPE_PROJECT_TEMPLATES_READ],
    },
    {
        "capability_id": "asana.delete_project_template",
        "provider": "asana",
        "description": "Permanently delete a project template; existing projects stay",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_template_gid": _project_template_gid_prop(),
            },
            "required": ["project_template_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.instantiate_project_template",
        "provider": "asana",
        "description": "Asynchronously create a project from a template; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_template_gid": _project_template_gid_prop(),
                "name": _str("Name for the new project."),
                "team_gid": _team_gid_prop(),
                "privacy_setting": {
                    "type": "string",
                    "enum": ["public_to_workspace", "private_to_team", "private"],
                    "description": "Who can see the new project.",
                },
                "is_strict": _bool(
                    "Fail if any template date or role placeholder is unfilled."
                ),
                "requested_dates": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "gid": _str("Date variable GID from get_project_template."),
                            "value": _date("Date to use (e.g. 2026-06-01)."),
                        },
                    },
                    "description": "Values for the template's date placeholders.",
                },
                "requested_roles": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "gid": _str(
                                "Role placeholder GID from get_project_template."
                            ),
                            "value": _str(
                                "User GID to fill the role, from list_users."
                            ),
                        },
                    },
                    "description": "Users for the template's role placeholders.",
                },
            },
            "required": ["project_template_gid", "name"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    # ---- Project briefs ----------------------------------------------------
    {
        "capability_id": "asana.get_project_brief",
        "provider": "asana",
        "description": "Get a project brief (overview document)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_brief_gid": _str(
                    "Project brief GID from get_project with opt_fields project_brief."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_brief_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_project_brief",
        "provider": "asana",
        "description": "Create the brief (overview document) for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "title": _str("Brief title."),
                "text": _str("Plain-text brief body."),
                "html_text": _str(
                    "Rich-text brief body in Asana HTML. Overrides text."
                ),
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_project_brief",
        "provider": "asana",
        "description": "Change the title or rich-text body of a project's overview brief",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_brief_gid": _str(
                    "Project brief GID from get_project with opt_fields project_brief."
                ),
                "title": _str("New brief title."),
                "text": _str("New plain-text brief body."),
                "html_text": _str("New rich-text body in Asana HTML. Overrides text."),
            },
            "required": ["project_brief_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_project_brief",
        "provider": "asana",
        "description": "Remove the overview brief from a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_brief_gid": _str(
                    "Project brief GID from get_project with opt_fields project_brief."
                ),
            },
            "required": ["project_brief_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Status updates ----------------------------------------------------
    {
        "capability_id": "asana.list_status_updates",
        "provider": "asana",
        "description": "List status updates posted on a project, portfolio, or goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_gid": _str("Project, portfolio, or goal GID."),
                "created_since": _datetime("Only updates created after this time."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["parent_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_status_update",
        "provider": "asana",
        "description": "Status update details: title, body, status type, author, and parent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_update_gid": _str(
                    "Status update GID from list_status_updates."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["status_update_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_status_update",
        "provider": "asana",
        "description": "Post a status update on a project, portfolio, or goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_gid": _str("Project, portfolio, or goal GID to post on."),
                "status_type": {
                    "type": "string",
                    "enum": [
                        "on_track",
                        "at_risk",
                        "off_track",
                        "on_hold",
                        "complete",
                        "achieved",
                        "partial",
                        "missed",
                        "dropped",
                    ],
                    "description": "Overall status. Goals use achieved, partial, missed, dropped.",
                },
                "title": _str("Headline for the update."),
                "text": _str("Plain-text update body."),
                "html_text": _str(
                    "Rich-text body in Asana HTML, shown instead of text."
                ),
            },
            "required": ["parent_gid", "status_type", "text"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_status_update",
        "provider": "asana",
        "description": "Permanently remove a posted status update",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_update_gid": _str(
                    "Status update GID from list_status_updates."
                ),
            },
            "required": ["status_update_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Task templates ----------------------------------------------------
    {
        "capability_id": "asana.list_task_templates",
        "provider": "asana",
        "description": "List task templates in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_TASK_TEMPLATES_READ],
    },
    {
        "capability_id": "asana.get_task_template",
        "provider": "asana",
        "description": "Task template details: name, project, and the task it creates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "task_template_gid": _task_template_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["task_template_gid"],
        },
        "required_scopes": [SCOPE_TASK_TEMPLATES_READ],
    },
    {
        "capability_id": "asana.delete_task_template",
        "provider": "asana",
        "description": "Permanently delete a task template; tasks made from it stay",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "task_template_gid": _task_template_gid_prop(),
            },
            "required": ["task_template_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.instantiate_task_template",
        "provider": "asana",
        "description": "Asynchronously create a task from a template; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "task_template_gid": _task_template_gid_prop(),
                "name": _str("Name for the new task. Defaults to the template's name."),
            },
            "required": ["task_template_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Sections ----------------------------------------------------------
    {
        "capability_id": "asana.list_sections",
        "provider": "asana",
        "description": "List sections in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_section",
        "provider": "asana",
        "description": "Create a section in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "name": {"type": "string"},
                "insert_before": {"type": "string"},
                "insert_after": {"type": "string"},
            },
            "required": ["project_gid", "name"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_section",
        "provider": "asana",
        "description": "Rename or reorder a section",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "name": {"type": "string"},
            },
            "required": ["section_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_section",
        "provider": "asana",
        "description": "Remove an empty section; Asana refuses if it still holds tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
            },
            "required": ["section_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_section",
        "provider": "asana",
        "description": "Section details: name, project, and creation time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["section_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.insert_section",
        "provider": "asana",
        "description": "Reorder a section before or after another section in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "before_section_gid": _str(
                    "Section GID to move in front of, from list_sections."
                ),
                "after_section_gid": _str(
                    "Section GID to move after, from list_sections."
                ),
            },
            "required": ["project_gid", "section_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.move_task_to_section",
        "provider": "asana",
        "description": "Move a task into a section",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "task_gid": {"type": "string"},
                "insert_before": {"type": "string"},
                "insert_after": {"type": "string"},
            },
            "required": ["section_gid", "task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    # ---- Tasks -------------------------------------------------------------
    {
        "capability_id": "asana.list_tasks",
        "provider": "asana",
        "description": "List tasks in a project or section, with completed_since filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "assignee_gid": _assignee_gid_prop(),
                "tag_gid": _tag_gid_prop(),
                "user_task_list_gid": _str(
                    "My Tasks list GID from get_user_task_list. Lists that user's tasks."
                ),
                "modified_since": _datetime(
                    "Only tasks changed after this time. Applies to assignee listings."
                ),
                "completed_since": {
                    "type": "string",
                    "description": "Only tasks incomplete or completed after this time, or now. Not for tags.",
                },
                "custom_type": _str(
                    "Custom type GID from list_custom_types. Applies to assignee listings."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.search_tasks",
        "provider": "asana",
        "description": "Workspace task search with rich filter parameters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "text": {"type": "string"},
                "assignee.any": {"type": "string"},
                "projects.any": {"type": "string"},
                "tags.any": {"type": "string"},
                "completed": {"type": "boolean"},
                "due_on": {"type": "string"},
                "modified_on": {"type": "string"},
                "opt_fields": {"type": "array", "items": {"type": "string"}},
                "limit": _LIMIT_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.get_task",
        "provider": "asana",
        "description": "Detailed task with opt_fields expansion",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.list_subtasks",
        "provider": "asana",
        "description": "List subtasks of a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "opt_fields": {"type": "array", "items": {"type": "string"}},
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.create_task",
        "provider": "asana",
        "description": "Create task; attach to project(s) or workspace; supports subtasks, followers, tags, custom_fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "project_gids": {"type": "array", "items": {"type": "string"}},
                "name": {"type": "string"},
                "notes": {"type": "string"},
                "html_notes": {"type": "string"},
                "due_on": {"type": "string"},
                "due_at": {"type": "string"},
                "start_on": {"type": "string"},
                "start_at": _datetime(
                    "Start date and time. Requires due_at to be set too."
                ),
                "resource_subtype": _TASK_SUBTYPE_PROP,
                "approval_status": _APPROVAL_STATUS_PROP,
                "assignee_section_gid": _str(
                    "Section GID in the assignee's My Tasks list to place the task in."
                ),
                "assignee_gid": _assignee_gid_prop(),
                "parent_gid": {"type": "string"},
                "followers": {"type": "array", "items": _assignee_gid_prop()},
                "tags": {"type": "array", "items": _tag_gid_prop()},
                "custom_fields": {"type": "object"},
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_task",
        "provider": "asana",
        "description": "Update name, notes, dates, assignee, completion, custom_fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": {"type": "string"},
                "name": {"type": "string"},
                "notes": {"type": "string"},
                "html_notes": {"type": "string"},
                "due_on": {"type": "string"},
                "due_at": {"type": "string"},
                "start_on": {"type": "string"},
                "start_at": _datetime(
                    "Start date and time. Requires due_at to be set too."
                ),
                "resource_subtype": _TASK_SUBTYPE_PROP,
                "approval_status": _APPROVAL_STATUS_PROP,
                "assignee_section_gid": _str(
                    "Section GID in the assignee's My Tasks list to place the task in."
                ),
                "assignee_gid": _assignee_gid_prop(),
                "completed": {"type": "boolean"},
                "custom_fields": {"type": "object"},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_task",
        "provider": "asana",
        "description": "Delete a task and its subtasks; recoverable in Asana for 30 days",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.complete_task",
        "provider": "asana",
        "description": "Mark task complete or incomplete",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "completed": {"type": "boolean", "default": True},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_followers",
        "provider": "asana",
        "description": "Add followers (watchers) to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "followers": {"type": "array", "items": _assignee_gid_prop()},
            },
            "required": ["task_gid", "followers"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_followers",
        "provider": "asana",
        "description": "Remove followers from a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "followers": {"type": "array", "items": _assignee_gid_prop()},
            },
            "required": ["task_gid", "followers"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_dependencies",
        "provider": "asana",
        "description": "Mark tasks as dependencies of a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "dependencies": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["task_gid", "dependencies"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.set_parent",
        "provider": "asana",
        "description": "Set parent task (turn into subtask)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "parent_gid": {"type": "string"},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_project",
        "provider": "asana",
        "description": "Add task to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": {"type": "string"},
                "project_gid": _project_gid_prop(),
                "section_gid": _section_gid_prop(),
                "insert_before": {"type": "string"},
                "insert_after": {"type": "string"},
            },
            "required": ["task_gid", "project_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_project",
        "provider": "asana",
        "description": "Remove task from a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": {"type": "string"},
                "project_gid": _project_gid_prop(),
            },
            "required": ["task_gid", "project_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_tag_to_task",
        "provider": "asana",
        "description": "Attach an existing tag to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": {"type": "string"},
                "tag_gid": _tag_gid_prop(),
            },
            "required": ["task_gid", "tag_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_tag_from_task",
        "provider": "asana",
        "description": "Untag a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": {"type": "string"},
                "tag_gid": _tag_gid_prop(),
            },
            "required": ["task_gid", "tag_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_dependencies",
        "provider": "asana",
        "description": "List tasks that a task depends on (blocked by)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.list_dependents",
        "provider": "asana",
        "description": "List tasks that depend on (are blocked by) a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.remove_dependencies",
        "provider": "asana",
        "description": "Unlink tasks that a task depends on",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "dependencies": _gid_list(
                    "Task GIDs to unlink, from list_dependencies."
                ),
            },
            "required": ["task_gid", "dependencies"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_dependents",
        "provider": "asana",
        "description": "Mark tasks as blocked by a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "dependents": _gid_list(
                    "Task GIDs that should wait on this task, from list_tasks."
                ),
            },
            "required": ["task_gid", "dependents"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_dependents",
        "provider": "asana",
        "description": "Unlink tasks that are blocked by a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "dependents": _gid_list("Task GIDs to unlink, from list_dependents."),
            },
            "required": ["task_gid", "dependents"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.duplicate_task",
        "provider": "asana",
        "description": "Asynchronously duplicate a task; returns a job to poll with get_job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "name": _str("Name for the new task."),
                "include": _gid_list(
                    "What to copy (e.g. notes, assignee, subtasks, attachments, tags).",
                    {
                        "type": "string",
                        "enum": [
                            "assignee",
                            "attachments",
                            "dates",
                            "dependencies",
                            "followers",
                            "notes",
                            "parent",
                            "projects",
                            "subtasks",
                            "tags",
                        ],
                    },
                ),
            },
            "required": ["task_gid", "name"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.create_subtask",
        "provider": "asana",
        "description": "Create a subtask under an existing task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": _task_gid_prop(
                    "Parent task GID from list_tasks or get_task."
                ),
                "name": _str("Subtask name."),
                "notes": _str("Plain-text description."),
                "html_notes": _str(
                    "Rich-text description in Asana HTML. Overrides notes."
                ),
                "due_on": _date("Due date (e.g. 2026-06-01)."),
                "due_at": _datetime(
                    "Due date and time in UTC (e.g. 2026-06-01T17:00:00Z)."
                ),
                "start_on": _date("Start date (e.g. 2026-05-25)."),
                "assignee_gid": _user_gid_prop("Assignee user GID from list_users."),
                "followers": _gid_list(
                    "User GIDs to follow the subtask, from list_users.",
                    _assignee_gid_prop(),
                ),
                "resource_subtype": _TASK_SUBTYPE_PROP,
            },
            "required": ["task_gid", "name"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_task_by_custom_id",
        "provider": "asana",
        "description": "Look up a task by its custom ID (e.g. ENG-123)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_id": _str("Custom task ID shown in Asana (e.g. ENG-123)."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid", "custom_id"],
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    {
        "capability_id": "asana.list_task_projects",
        "provider": "asana",
        "description": "List the projects a task belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "include_inherited_projects": _bool(
                    "Also return projects inherited through the parent task."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.list_task_tags",
        "provider": "asana",
        "description": "Tags attached to a task, with names and colors",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TAGS_READ],
    },
    {
        "capability_id": "asana.get_user_task_list",
        "provider": "asana",
        "description": "Get a user's My Tasks list (by list GID, or by user and workspace)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(),
                "user_task_list_gid": _str(
                    "My Tasks list GID, if known. Otherwise pass user_gid and workspace_gid."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_TASKS_READ],
    },
    # ---- Stories (comments) ------------------------------------------------
    {
        "capability_id": "asana.list_stories",
        "provider": "asana",
        "description": "List comments and audit stories on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "opt_fields": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_STORIES_READ],
    },
    {
        "capability_id": "asana.add_comment",
        "provider": "asana",
        "description": "Add a story (text or html_text) to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": {"type": "string"},
                "text": {"type": "string"},
                "html_text": {"type": "string"},
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_STORIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_story",
        "provider": "asana",
        "description": "Delete a comment story",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "story_gid": {"type": "string"},
            },
            "required": ["story_gid"],
        },
        "required_scopes": [SCOPE_STORIES_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_story",
        "provider": "asana",
        "description": "Get a single comment or activity story",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "story_gid": _str("Story GID from list_stories."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["story_gid"],
        },
        "required_scopes": [SCOPE_STORIES_READ],
    },
    {
        "capability_id": "asana.update_story",
        "provider": "asana",
        "description": "Edit, pin, or sticker a comment you wrote",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "story_gid": _str("Comment story GID from list_stories."),
                "text": _str("New plain-text comment body."),
                "html_text": _str("New rich-text body in Asana HTML. Overrides text."),
                "is_pinned": _bool("Pin the comment to the top of the task."),
                "sticker_name": _str(
                    "Sticker to show on the comment (e.g. heart, trophy)."
                ),
            },
            "required": ["story_gid"],
        },
        "required_scopes": [SCOPE_STORIES_WRITE],
        "destructive": True,
    },
    # ---- Tags --------------------------------------------------------------
    {
        "capability_id": "asana.list_tags",
        "provider": "asana",
        "description": "List tags in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TAGS_READ],
    },
    {
        "capability_id": "asana.create_tag",
        "provider": "asana",
        "description": "Make a new workspace tag with an optional color",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "name": {"type": "string"},
                "color": {"type": "string"},
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_TAGS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_tag",
        "provider": "asana",
        "description": "Tag details: name, color, notes, followers, and workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "tag_gid": _tag_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["tag_gid"],
        },
        "required_scopes": [SCOPE_TAGS_READ],
    },
    {
        "capability_id": "asana.update_tag",
        "provider": "asana",
        "description": "Rename, recolor, or describe a tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "tag_gid": _tag_gid_prop(),
                "name": _str("New tag name."),
                "color": _COLOR_PROP,
                "notes": _str("Tag description."),
            },
            "required": ["tag_gid"],
        },
        "required_scopes": [SCOPE_TAGS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_tag",
        "provider": "asana",
        "description": "Delete a tag (removes it from every task)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "tag_gid": _tag_gid_prop(),
            },
            "required": ["tag_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Custom fields -----------------------------------------------------
    {
        "capability_id": "asana.list_custom_fields",
        "provider": "asana",
        "description": "List custom field definitions in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
            },
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_READ],
    },
    {
        "capability_id": "asana.list_project_custom_field_settings",
        "provider": "asana",
        "description": "List the custom fields on a project, with their settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.get_custom_field",
        "provider": "asana",
        "description": "Get a custom field definition, including its enum options",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["custom_field_gid"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_READ],
    },
    {
        "capability_id": "asana.create_custom_field",
        "provider": "asana",
        "description": "Create a custom field in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "resource_subtype": {
                    "type": "string",
                    "enum": [
                        "text",
                        "enum",
                        "multi_enum",
                        "number",
                        "date",
                        "people",
                        "reference",
                    ],
                    "description": "Field type.",
                },
                **_CUSTOM_FIELD_PROPS,
                "enum_options": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": _str("Option label."),
                            "color": _COLOR_PROP,
                            "enabled": _bool("Whether the option can be selected."),
                        },
                    },
                    "description": "Options for enum and multi_enum fields.",
                },
            },
            "required": ["workspace_gid", "name", "resource_subtype"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_custom_field",
        "provider": "asana",
        "description": "Update a custom field definition (type cannot change)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                **_CUSTOM_FIELD_PROPS,
            },
            "required": ["custom_field_gid"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_custom_field",
        "provider": "asana",
        "description": "Delete a custom field and its values everywhere it is used",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
            },
            "required": ["custom_field_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.create_enum_option",
        "provider": "asana",
        "description": "Add an option to an enum or multi_enum custom field",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "name": _str("Option label."),
                "color": _COLOR_PROP,
                "enabled": _bool("Whether the option can be selected.", default=True),
                "insert_before": _str("Enum option GID to place this option before."),
                "insert_after": _str("Enum option GID to place this option after."),
            },
            "required": ["custom_field_gid", "name"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.insert_enum_option",
        "provider": "asana",
        "description": "Reorder an enum option within its custom field",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "enum_option_gid": _str(
                    "Enum option GID to move, from get_custom_field."
                ),
                "before_enum_option_gid": _str("Enum option GID to move in front of."),
                "after_enum_option_gid": _str("Enum option GID to move after."),
            },
            "required": ["custom_field_gid", "enum_option_gid"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_enum_option",
        "provider": "asana",
        "description": "Rename, recolor, enable, or disable an enum option",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enum_option_gid": _str("Enum option GID from get_custom_field."),
                "name": _str("New option label."),
                "color": _COLOR_PROP,
                "enabled": _bool("Set false to retire the option without deleting it."),
            },
            "required": ["enum_option_gid"],
        },
        "required_scopes": [SCOPE_CUSTOM_FIELDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_team_custom_field_settings",
        "provider": "asana",
        "description": "List custom fields attached to a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["team_gid"],
        },
        "required_scopes": [SCOPE_TEAMS_READ],
    },
    # ---- Portfolios --------------------------------------------------------
    {
        "capability_id": "asana.list_portfolios",
        "provider": "asana",
        "description": "List portfolios you own in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "owner_gid": _user_gid_prop(
                    "Portfolio owner. Asana only allows me unless using a service account."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_READ],
    },
    {
        "capability_id": "asana.get_portfolio",
        "provider": "asana",
        "description": "Portfolio details: owner, members, color, dates, and custom fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["portfolio_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_READ],
    },
    {
        "capability_id": "asana.create_portfolio",
        "provider": "asana",
        "description": "Start a new portfolio in a workspace to group projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                **_PORTFOLIO_PROPS,
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_portfolio",
        "provider": "asana",
        "description": "Update a portfolio's name, color, dates, sharing, or field values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                **_PORTFOLIO_PROPS,
                "archived": _bool("Archive or unarchive the portfolio."),
                "custom_fields": _obj(
                    "Custom field values keyed by custom field GID (from list_custom_fields)."
                ),
            },
            "required": ["portfolio_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_portfolio",
        "provider": "asana",
        "description": "Delete a portfolio (its projects are kept)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
            },
            "required": ["portfolio_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.duplicate_portfolio",
        "provider": "asana",
        "description": "Asynchronously duplicate a portfolio; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "name": _str("Name for the new portfolio."),
                "include": _gid_list(
                    "What to copy (e.g. description, members, permissions, templates)."
                ),
            },
            "required": ["portfolio_gid", "name"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_portfolio_items",
        "provider": "asana",
        "description": "List the projects and portfolios inside a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["portfolio_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_READ],
    },
    {
        "capability_id": "asana.add_portfolio_item",
        "provider": "asana",
        "description": "Add a project or portfolio to a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "item_gid": _str(
                    "Project or portfolio GID to add, from list_projects."
                ),
                "insert_before": _str("Item GID to place the new item before."),
                "insert_after": _str("Item GID to place the new item after."),
            },
            "required": ["portfolio_gid", "item_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_portfolio_item",
        "provider": "asana",
        "description": "Remove a project or portfolio from a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "item_gid": _str("Item GID to remove, from list_portfolio_items."),
            },
            "required": ["portfolio_gid", "item_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_portfolio_members",
        "provider": "asana",
        "description": "Share a portfolio with users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "members": _gid_list(
                    "User GIDs or emails to add, from list_users.", _assignee_gid_prop()
                ),
            },
            "required": ["portfolio_gid", "members"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_portfolio_members",
        "provider": "asana",
        "description": "Remove users from a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "members": _gid_list(
                    "User GIDs or emails to remove, from list_users.",
                    _assignee_gid_prop(),
                ),
            },
            "required": ["portfolio_gid", "members"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_custom_field_to_portfolio",
        "provider": "asana",
        "description": "Attach a custom field to a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "is_important": _bool("Show the field in the portfolio's list view."),
                "insert_before": _str("Custom field GID to place this field before."),
                "insert_after": _str("Custom field GID to place this field after."),
            },
            "required": ["portfolio_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_custom_field_from_portfolio",
        "provider": "asana",
        "description": "Detach a custom field from a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
            },
            "required": ["portfolio_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_portfolio_custom_field_settings",
        "provider": "asana",
        "description": "List custom fields attached to a portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["portfolio_gid"],
        },
        "required_scopes": [SCOPE_PORTFOLIOS_READ],
    },
    {
        "capability_id": "asana.list_portfolio_memberships",
        "provider": "asana",
        "description": "List who can access a portfolio, or a user's portfolio memberships",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "user_gid": _user_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_portfolio_membership",
        "provider": "asana",
        "description": "Portfolio membership details: user, portfolio, and access level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "portfolio_membership_gid": _str(
                    "Portfolio membership GID from list_portfolio_memberships."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["portfolio_membership_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    # ---- Goals -------------------------------------------------------------
    {
        "capability_id": "asana.list_goals",
        "provider": "asana",
        "description": "List goals in a workspace, team, portfolio, project, or task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "team_gid": _team_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "project_gid": _project_gid_prop(),
                "task_gid": _task_gid_prop("Only goals supported by this task."),
                "is_workspace_level": _bool("Only company-wide goals."),
                "time_period_gids": _gid_list(
                    "Only goals in these time periods.", _time_period_gid_prop()
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_GOALS_READ],
    },
    {
        "capability_id": "asana.get_goal",
        "provider": "asana",
        "description": "Goal details: owner, metric, status, time period, and followers",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_GOALS_READ],
    },
    {
        "capability_id": "asana.create_goal",
        "provider": "asana",
        "description": "Set a new goal with owner, time period, and team or workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                **_GOAL_PROPS,
                "followers": _gid_list(
                    "User GIDs to follow the goal, from list_users.",
                    _assignee_gid_prop(),
                ),
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_goal",
        "provider": "asana",
        "description": "Update a goal's details, status, or custom field values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                **_GOAL_PROPS,
                "status": {
                    "type": "string",
                    "enum": [
                        "green",
                        "yellow",
                        "red",
                        "missed",
                        "achieved",
                        "partial",
                        "dropped",
                    ],
                    "description": "Goal status. green is on track, yellow at risk, red off track.",
                },
                "custom_fields": _obj(
                    "Custom field values keyed by custom field GID (from list_custom_fields)."
                ),
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_goal",
        "provider": "asana",
        "description": "Remove a goal from the workspace for every member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_parent_goals",
        "provider": "asana",
        "description": "List the goals that a goal supports",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_GOALS_READ],
    },
    {
        "capability_id": "asana.set_goal_metric",
        "provider": "asana",
        "description": "Define how a goal's progress is measured",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "unit": {
                    "type": "string",
                    "enum": ["none", "currency", "percentage"],
                    "description": "Unit of the metric.",
                },
                "precision": _int(
                    "Decimal places shown (0 to 6).", minimum=0, maximum=6
                ),
                "currency_code": _str(
                    "ISO 4217 code when unit is currency (e.g. USD)."
                ),
                "initial_number_value": _num("Starting value."),
                "target_number_value": _num("Value that means the goal is achieved."),
                "current_number_value": _num("Current value."),
                "progress_source": {
                    "type": "string",
                    "enum": [
                        "manual",
                        "subgoal_progress",
                        "project_task_completion",
                        "project_milestone_completion",
                        "task_completion",
                        "external",
                    ],
                    "description": "Where progress comes from. Use manual to set it yourself.",
                },
                "is_custom_weight": _bool("Use custom weights for supporting work."),
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_goal_metric_value",
        "provider": "asana",
        "description": "Record a new current value on a goal's metric",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "current_number_value": _num("New current value of the metric."),
            },
            "required": ["goal_gid", "current_number_value"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_goal_followers",
        "provider": "asana",
        "description": "Subscribe users to notifications about a goal's progress",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "followers": _gid_list(
                    "User GIDs or emails to add, from list_users.", _assignee_gid_prop()
                ),
            },
            "required": ["goal_gid", "followers"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_goal_followers",
        "provider": "asana",
        "description": "Stop users getting notifications about a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "followers": _gid_list(
                    "User GIDs or emails to remove, from list_users.",
                    _assignee_gid_prop(),
                ),
            },
            "required": ["goal_gid", "followers"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_custom_field_to_goal",
        "provider": "asana",
        "description": "Attach a custom field to a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "is_important": _bool("Show the field prominently on the goal."),
                "insert_before": _str("Custom field GID to place this field before."),
                "insert_after": _str("Custom field GID to place this field after."),
            },
            "required": ["goal_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_GOALS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_custom_field_from_goal",
        "provider": "asana",
        "description": "Detach a custom field from a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
            },
            "required": ["goal_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_GOALS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_goal_custom_field_settings",
        "provider": "asana",
        "description": "List custom fields attached to a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_GOALS_READ],
    },
    {
        "capability_id": "asana.list_goal_relationships",
        "provider": "asana",
        "description": "List the subgoals, projects, and portfolios supporting a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "resource_subtype": {
                    "type": "string",
                    "enum": ["subgoal", "supporting_work"],
                    "description": "Only subgoals, or only supporting projects and portfolios.",
                },
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_goal_relationship",
        "provider": "asana",
        "description": "How a project, portfolio, or subgoal supports a goal, with its weight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "goal_relationship_gid": _str(
                    "Goal relationship GID from list_goal_relationships."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_relationship_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.update_goal_relationship",
        "provider": "asana",
        "description": "Change how much a supporting item contributes to a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "goal_relationship_gid": _str(
                    "Goal relationship GID from list_goal_relationships."
                ),
                "contribution_weight": _num(
                    "Weight from 0 to 1 used in progress rollup."
                ),
            },
            "required": ["goal_relationship_gid", "contribution_weight"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_goal_supporting_relationship",
        "provider": "asana",
        "description": "Link a subgoal, project, task, or portfolio as supporting a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "supporting_resource_gid": _str(
                    "Goal, project, task, or portfolio GID that supports the goal."
                ),
                "contribution_weight": _num(
                    "Weight from 0 to 1 used in progress rollup."
                ),
                "insert_before": _str("Subgoal GID to place this subgoal before."),
                "insert_after": _str("Subgoal GID to place this subgoal after."),
            },
            "required": ["goal_gid", "supporting_resource_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_goal_supporting_relationship",
        "provider": "asana",
        "description": "Unlink a supporting item from a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "supporting_resource_gid": _str(
                    "Supporting item GID, from list_goal_relationships."
                ),
            },
            "required": ["goal_gid", "supporting_resource_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_goal_stories",
        "provider": "asana",
        "description": "List comments and activity on a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_STORIES_READ],
    },
    {
        "capability_id": "asana.add_goal_comment",
        "provider": "asana",
        "description": "Post a comment in a goal's activity feed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "goal_gid": _goal_gid_prop(),
                "text": _str("Plain-text comment."),
                "html_text": _str("Rich-text comment in Asana HTML. Overrides text."),
                "is_pinned": _bool("Pin the comment to the top of the goal."),
            },
            "required": ["goal_gid"],
        },
        "required_scopes": [SCOPE_STORIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_time_periods",
        "provider": "asana",
        "description": "List goal time periods (quarters, halves, years) in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "start_on": _date("Only periods starting on or after this date."),
                "end_on": _date("Only periods ending on or before this date."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_time_period",
        "provider": "asana",
        "description": "Get a goal time period",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_period_gid": _time_period_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["time_period_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    # ---- Time tracking -----------------------------------------------------
    {
        "capability_id": "asana.list_time_tracking_entries",
        "provider": "asana",
        "description": "List logged time entries, filtered by task, project, user, or dates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": _task_gid_prop("Only entries logged on this task."),
                "attributable_to_gid": _project_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "user_gid": _user_gid_prop("Only entries created by this user."),
                "assignee_gid": _user_gid_prop(
                    "Only entries whose time belongs to this user."
                ),
                "entered_on_start_date": _date("Only entries on or after this date."),
                "entered_on_end_date": _date("Only entries on or before this date."),
                "timesheet_approval_status_gid": _str(
                    "Only entries in this timesheet, a GID from list_timesheet_approval_statuses."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_TIME_TRACKING_ENTRIES_READ],
    },
    {
        "capability_id": "asana.get_time_tracking_entry",
        "provider": "asana",
        "description": "Logged time details: minutes, date, task, category, and who logged it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "time_tracking_entry_gid": _str(
                    "Time entry GID from list_time_tracking_entries."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["time_tracking_entry_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_ENTRIES_READ],
    },
    {
        "capability_id": "asana.create_time_tracking_entry",
        "provider": "asana",
        "description": "Log time on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "task_gid": _task_gid_prop("Task GID to log time on, from list_tasks."),
                **_TIME_ENTRY_PROPS,
            },
            "required": ["task_gid", "duration_minutes"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_time_tracking_entry",
        "provider": "asana",
        "description": "Edit a time tracking entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_tracking_entry_gid": _str(
                    "Time entry GID from list_time_tracking_entries."
                ),
                **_TIME_ENTRY_PROPS,
            },
            "required": ["time_tracking_entry_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_time_tracking_entry",
        "provider": "asana",
        "description": "Remove logged time from a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "time_tracking_entry_gid": _str(
                    "Time entry GID from list_time_tracking_entries."
                ),
            },
            "required": ["time_tracking_entry_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_time_tracking_categories",
        "provider": "asana",
        "description": "List time tracking categories in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "is_archived": _bool(
                    "true for archived categories only, false for active."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_READ],
    },
    {
        "capability_id": "asana.get_time_tracking_category",
        "provider": "asana",
        "description": "Time category details such as name and color",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_tracking_category_gid": _time_tracking_category_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["time_tracking_category_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_READ],
    },
    {
        "capability_id": "asana.create_time_tracking_category",
        "provider": "asana",
        "description": "Add a category people can tag logged time with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "name": _str("Category name (e.g. Design, Meetings)."),
                "color": _str("Category color (e.g. red, blue, none)."),
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_time_tracking_category",
        "provider": "asana",
        "description": "Rename, recolor, or archive a time tracking category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_tracking_category_gid": _time_tracking_category_gid_prop(),
                "name": _str("New category name."),
                "color": _str("New category color (e.g. red, blue, none)."),
                "is_archived": _bool("Archive or restore the category."),
            },
            "required": ["time_tracking_category_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_time_tracking_category",
        "provider": "asana",
        "description": "Remove a time category from a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_tracking_category_gid": _time_tracking_category_gid_prop(),
            },
            "required": ["time_tracking_category_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_time_tracking_category_entries",
        "provider": "asana",
        "description": "List time entries tagged with a time tracking category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "time_tracking_category_gid": _time_tracking_category_gid_prop(),
                "start_date": _date("Only entries on or after this date."),
                "end_date": _date("Only entries on or before this date."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["time_tracking_category_gid"],
        },
        "required_scopes": [SCOPE_TIME_TRACKING_CATEGORIES_READ],
    },
    {
        "capability_id": "asana.list_timesheet_approval_statuses",
        "provider": "asana",
        "description": "List timesheet approval statuses in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop("Only this user's timesheets."),
                "from_date": _date("Only timesheets on or after this date."),
                "to_date": _date("Only timesheets on or before this date."),
                "approval_statuses": _gid_list(
                    "Only these statuses (draft, submitted, approved, rejected)."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TIMESHEET_APPROVAL_STATUSES_READ],
    },
    {
        "capability_id": "asana.get_timesheet_approval_status",
        "provider": "asana",
        "description": "One user's timesheet: approval state, start and end dates, and user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "timesheet_approval_status_gid": _str(
                    "Timesheet status GID from list_timesheet_approval_statuses."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["timesheet_approval_status_gid"],
        },
        "required_scopes": [SCOPE_TIMESHEET_APPROVAL_STATUSES_READ],
    },
    {
        "capability_id": "asana.create_timesheet_approval_status",
        "provider": "asana",
        "description": "Start a timesheet for a user and week",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(
                    "User whose timesheet this is, from list_users."
                ),
                "start_date": _date(
                    "First day of the timesheet period (e.g. 2026-06-01)."
                ),
                "end_date": _date(
                    "Last day of the timesheet period (e.g. 2026-06-07)."
                ),
            },
            "required": ["workspace_gid", "user_gid", "start_date", "end_date"],
        },
        "required_scopes": [SCOPE_TIMESHEET_APPROVAL_STATUSES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_timesheet_approval_status",
        "provider": "asana",
        "description": "Submit, approve, reject, or reopen a timesheet",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "timesheet_approval_status_gid": _str(
                    "Timesheet status GID from list_timesheet_approval_statuses."
                ),
                "approval_status": {
                    "type": "string",
                    "enum": ["draft", "submitted", "approved", "rejected"],
                    "description": "New timesheet status.",
                },
                "message": _str("Note to the submitter, e.g. a reason for rejection."),
            },
            "required": ["timesheet_approval_status_gid", "approval_status"],
        },
        "required_scopes": [SCOPE_TIMESHEET_APPROVAL_STATUSES_WRITE],
        "destructive": True,
    },
    # ---- Memberships and access requests ----------------------------------
    {
        "capability_id": "asana.list_memberships",
        "provider": "asana",
        "description": "List members of a goal, project, portfolio, field, table, or record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_gid": _str(
                    "Goal, project, portfolio, custom type, custom field, table, or record GID."
                ),
                "member_gid": _str("User or team GID to filter to."),
                "resource_subtype": _str(
                    "Membership kind (e.g. project_membership). Needed when parent_gid is empty."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_membership",
        "provider": "asana",
        "description": "Membership details: member, parent object, and access level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "membership_gid": _str("Membership GID from list_memberships."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["membership_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_membership",
        "provider": "asana",
        "description": "Share a goal, project, portfolio, field, table, or record with someone",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_gid": _str(
                    "Goal, project, portfolio, custom type, custom field, table, or record GID."
                ),
                "member_gid": _str(
                    "User or team GID to add, from list_users or list_teams."
                ),
                "access_level": _MEMBERSHIP_ACCESS_PROP,
            },
            "required": ["parent_gid", "member_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_membership",
        "provider": "asana",
        "description": "Change a member's access level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "membership_gid": _str("Membership GID from list_memberships."),
                "access_level": _MEMBERSHIP_ACCESS_PROP,
            },
            "required": ["membership_gid", "access_level"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_membership",
        "provider": "asana",
        "description": "Remove a member's access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "membership_gid": _str("Membership GID from list_memberships."),
            },
            "required": ["membership_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_access_requests",
        "provider": "asana",
        "description": "List pending requests for access to a project or portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_gid": _str("Project or portfolio GID people asked to join."),
                "user_gid": _str("Only requests from this user GID."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["target_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_access_request",
        "provider": "asana",
        "description": "Ask for access to a project or portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_gid": _str("Project or portfolio GID to request access to."),
                "message": _str("Note to the owners explaining the request."),
            },
            "required": ["target_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.approve_access_request",
        "provider": "asana",
        "description": "Approve a pending access request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_request_gid": _str(
                    "Access request GID from list_access_requests."
                ),
            },
            "required": ["access_request_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.reject_access_request",
        "provider": "asana",
        "description": "Reject a pending access request",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_request_gid": _str(
                    "Access request GID from list_access_requests."
                ),
            },
            "required": ["access_request_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Reactions and notifications --------------------------------------
    {
        "capability_id": "asana.list_reactions",
        "provider": "asana",
        "description": "List who reacted with an emoji on a comment or status update",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_gid": _str("Story or status update GID."),
                "emoji_base": _str("Emoji character to look up (e.g. 👍)."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
            },
            "required": ["target_gid", "emoji_base"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.list_notifications",
        "provider": "asana",
        "description": "List your unarchived inbox notifications, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _str("Must be you. Defaults to me.", default="me"),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_NOTIFICATIONS_READ],
    },
    {
        "capability_id": "asana.mark_notifications_read",
        "provider": "asana",
        "description": "Mark inbox notifications as read",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _str("Must be you. Defaults to me.", default="me"),
                "notification_gids": _gid_list(
                    "Notification GIDs from list_notifications."
                ),
            },
            "required": ["workspace_gid", "notification_gids"],
        },
        "required_scopes": [SCOPE_NOTIFICATIONS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.mark_notifications_unread",
        "provider": "asana",
        "description": "Mark inbox notifications as unread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _str("Must be you. Defaults to me.", default="me"),
                "notification_gids": _gid_list(
                    "Notification GIDs from list_notifications."
                ),
            },
            "required": ["workspace_gid", "notification_gids"],
        },
        "required_scopes": [SCOPE_NOTIFICATIONS_WRITE],
        "destructive": True,
    },
    # ---- Out of office ----------------------------------------------------
    {
        "capability_id": "asana.list_ooo_entries",
        "provider": "asana",
        "description": "List a user's out-of-office periods",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop(),
                "start_date": _date("Only periods ending on or after this date."),
                "end_date": _date("Only periods starting on or before this date."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid", "user_gid"],
        },
        "required_scopes": [SCOPE_OOO_ENTRIES_READ],
    },
    {
        "capability_id": "asana.get_ooo_entry",
        "provider": "asana",
        "description": "Get an out-of-office period",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ooo_entry_gid": _str("Out-of-office entry GID from list_ooo_entries."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["ooo_entry_gid"],
        },
        "required_scopes": [SCOPE_OOO_ENTRIES_READ],
    },
    {
        "capability_id": "asana.create_ooo_entry",
        "provider": "asana",
        "description": "Record an out-of-office period",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "user_gid": _user_gid_prop("User who is away, or me for yourself."),
                "start_date": _date("First day away (e.g. 2026-07-01)."),
                "end_date": _date("Last day away (e.g. 2026-07-14)."),
            },
            "required": ["workspace_gid", "user_gid", "start_date", "end_date"],
        },
        "required_scopes": [SCOPE_OOO_ENTRIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_ooo_entry",
        "provider": "asana",
        "description": "Change the dates of an out-of-office period",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ooo_entry_gid": _str("Out-of-office entry GID from list_ooo_entries."),
                "start_date": _date("New first day away."),
                "end_date": _date("New last day away."),
            },
            "required": ["ooo_entry_gid"],
        },
        "required_scopes": [SCOPE_OOO_ENTRIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_ooo_entry",
        "provider": "asana",
        "description": "Delete an out-of-office period",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ooo_entry_gid": _str("Out-of-office entry GID from list_ooo_entries."),
            },
            "required": ["ooo_entry_gid"],
        },
        "required_scopes": [SCOPE_OOO_ENTRIES_DELETE],
        "destructive": True,
    },
    # ---- Custom types and agents ------------------------------------------
    {
        "capability_id": "asana.list_custom_types",
        "provider": "asana",
        "description": "List custom task types in a workspace or project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_CUSTOM_TYPES_READ],
    },
    {
        "capability_id": "asana.get_custom_type",
        "provider": "asana",
        "description": "Get a custom type and its status options",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_type_gid": _str("Custom type GID from list_custom_types."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["custom_type_gid"],
        },
        "required_scopes": [SCOPE_CUSTOM_TYPES_READ],
    },
    {
        "capability_id": "asana.list_agents",
        "provider": "asana",
        "description": "List AI teammates configured in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_agent",
        "provider": "asana",
        "description": "Get an AI teammate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_gid": _str("Agent GID from list_agents."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["agent_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    # ---- Project portfolio settings ---------------------------------------
    {
        "capability_id": "asana.list_project_portfolio_settings",
        "provider": "asana",
        "description": "List how a project sits in portfolios, or a portfolio's projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "portfolio_gid": _portfolio_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_PROJECT_PORTFOLIO_SETTINGS_READ],
    },
    {
        "capability_id": "asana.get_project_portfolio_setting",
        "provider": "asana",
        "description": "How a project appears in a portfolio, including portfolio-level fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_portfolio_setting_gid": _str(
                    "Setting GID from list_project_portfolio_settings."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["project_portfolio_setting_gid"],
        },
        "required_scopes": [SCOPE_PROJECT_PORTFOLIO_SETTINGS_READ],
    },
    {
        "capability_id": "asana.update_project_portfolio_setting",
        "provider": "asana",
        "description": "Choose whether a project inherits access from its portfolio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_portfolio_setting_gid": _str(
                    "Setting GID from list_project_portfolio_settings."
                ),
                "is_access_control_inherited": _bool(
                    "true to let portfolio members access the project."
                ),
            },
            "required": [
                "project_portfolio_setting_gid",
                "is_access_control_inherited",
            ],
        },
        "required_scopes": [SCOPE_PROJECT_PORTFOLIO_SETTINGS_WRITE],
        "destructive": True,
    },
    # ---- Rollups, rules, exports ------------------------------------------
    {
        "capability_id": "asana.rollup_task_dates",
        "provider": "asana",
        "description": "Widen a task's dates to cover its subtasks; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop(
                    "Parent task GID whose subtask tree to roll up."
                ),
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_TASKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.rollup_project_dates",
        "provider": "asana",
        "description": "Widen parent task dates across a project to cover subtasks; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.trigger_rule",
        "provider": "asana",
        "description": "Run a rule that uses an incoming web request trigger",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_trigger_gid": _str(
                    "Trigger ID shown in the rule's incoming web request URL."
                ),
                "task_gid": _task_gid_prop(
                    "Task in the rule's project to run the rule on."
                ),
                "action_data": _obj("Key-value data the rule's actions can use."),
            },
            "required": ["rule_trigger_gid", "task_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.create_graph_export",
        "provider": "asana",
        "description": "Export a goal, team, portfolio, or project with its tasks; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_gid": _str("Goal, team, portfolio, or project GID to export."),
            },
            "required": ["parent_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.create_resource_export",
        "provider": "asana",
        "description": "Bulk export tasks, teams, or messages in a workspace; returns a job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "export_request_parameters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "resource_type": {
                                "type": "string",
                                "enum": ["task", "team", "message"],
                                "description": "Kind of object to export.",
                            },
                            "filters": _obj(
                                "Filters for this resource type (see Asana docs)."
                            ),
                            "fields": _gid_list(
                                "Fields to include (e.g. name, notes)."
                            ),
                        },
                    },
                    "description": "What to export. One entry per resource type.",
                },
            },
            "required": ["workspace_gid", "export_request_parameters"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.search_projects",
        "provider": "asana",
        "description": "Search projects in a workspace with rich filters (paid plans only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "text": _str("Text to match in project names and descriptions."),
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "due_date",
                        "created_at",
                        "completed_at",
                        "modified_at",
                        "relevance",
                    ],
                    "description": "Sort field.",
                },
                "sort_ascending": _bool("Sort oldest first."),
                "completed": _bool(
                    "Only completed (true) or incomplete (false) projects."
                ),
                "teams.any": _str("Comma-separated team GIDs."),
                "owner.any": _str("Comma-separated owner user GIDs, or me."),
                "members.any": _str("Comma-separated member user GIDs."),
                "members.not": _str(
                    "Exclude projects with these member user GIDs (comma-separated)."
                ),
                "portfolios.any": _str("Comma-separated portfolio GIDs."),
                "completed_on.before": _date("Completed before this date."),
                "completed_on.after": _date("Completed after this date."),
                "created_on.before": _date("Created before this date."),
                "created_on.after": _date("Created after this date."),
                "due_on": _date("Due on this date."),
                "due_on.before": _date("Due before this date."),
                "due_on.after": _date("Due after this date."),
                "start_on.before": _date("Starting before this date."),
                "start_on.after": _date("Starting after this date."),
                "limit": _LIMIT_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_PROJECTS_READ],
    },
    {
        "capability_id": "asana.list_tables",
        "provider": "asana",
        "description": "List tables in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_TABLES_READ],
    },
    {
        "capability_id": "asana.get_table",
        "provider": "asana",
        "description": "Table details such as name and workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["table_gid"],
        },
        "required_scopes": [SCOPE_TABLES_READ],
    },
    {
        "capability_id": "asana.create_table",
        "provider": "asana",
        "description": "Make a new table in a workspace to hold structured records",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "name": _str("Table name."),
            },
            "required": ["workspace_gid", "name"],
        },
        "required_scopes": [SCOPE_TABLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_table",
        "provider": "asana",
        "description": "Rename a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "name": _str("New table name."),
            },
            "required": ["table_gid", "name"],
        },
        "required_scopes": [SCOPE_TABLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_table",
        "provider": "asana",
        "description": "Delete a table and its records",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
            },
            "required": ["table_gid"],
        },
        "required_scopes": [SCOPE_TABLES_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.add_custom_field_to_table",
        "provider": "asana",
        "description": "Attach a custom field (column) to a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
                "is_important": _bool("Show the field prominently."),
                "insert_before": _str("Custom field GID to place this field before."),
                "insert_after": _str("Custom field GID to place this field after."),
            },
            "required": ["table_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_TABLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.remove_custom_field_from_table",
        "provider": "asana",
        "description": "Detach a custom field from a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "custom_field_gid": _custom_field_gid_prop(),
            },
            "required": ["table_gid", "custom_field_gid"],
        },
        "required_scopes": [SCOPE_TABLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_table_custom_field_settings",
        "provider": "asana",
        "description": "List the custom fields (columns) on a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["table_gid"],
        },
        "required_scopes": [SCOPE_TABLES_READ],
    },
    {
        "capability_id": "asana.list_records",
        "provider": "asana",
        "description": "List records in a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "modified_since": _datetime("Only records changed after this time."),
                "sort_by": _str("Sort order for the records (e.g. created_at)."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["table_gid"],
        },
        "required_scopes": [SCOPE_RECORDS_READ],
    },
    {
        "capability_id": "asana.search_records",
        "provider": "asana",
        "description": "Search records across tables in a workspace (paid plans only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "text": _str("Text to match in record names."),
                "table_gids": _gid_list(
                    "Only records in these table GIDs.", _table_gid_prop()
                ),
                "team_gids": _gid_list(
                    "Only records in these team GIDs.", _team_gid_prop()
                ),
                "follower_gids": _gid_list(
                    "Only records followed by these user GIDs.", _assignee_gid_prop()
                ),
                "created_on.before": _date("Created before this date."),
                "created_on.after": _date("Created after this date."),
                "sort_by": _str("Sort field (e.g. created_at, modified_at)."),
                "sort_ascending": _bool("Sort oldest first."),
                "limit": _LIMIT_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_RECORDS_READ],
    },
    {
        "capability_id": "asana.get_record",
        "provider": "asana",
        "description": "Record details such as name, parent table, and custom field values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_gid": _str("Record GID from list_records or search_records."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["record_gid"],
        },
        "required_scopes": [SCOPE_RECORDS_READ],
    },
    {
        "capability_id": "asana.create_record",
        "provider": "asana",
        "description": "Create a record in a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "table_gid": _table_gid_prop(),
                "name": _str("Record name."),
                "custom_fields": _obj(
                    "Field values keyed by custom field GID (from list_table_custom_field_settings)."
                ),
                "unique_fingerprint": _str(
                    "Your own unique key. Asana rejects a second record with the same key."
                ),
            },
            "required": ["table_gid", "name"],
        },
        "required_scopes": [SCOPE_RECORDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_record",
        "provider": "asana",
        "description": "Update a record's name or field values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_gid": _str("Record GID from list_records or search_records."),
                "name": _str("New record name."),
                "custom_fields": _obj(
                    "Field values keyed by custom field GID (from list_table_custom_field_settings)."
                ),
            },
            "required": ["record_gid"],
        },
        "required_scopes": [SCOPE_RECORDS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_record",
        "provider": "asana",
        "description": "Permanently remove a row from a table",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_gid": _str("Record GID from list_records or search_records."),
            },
            "required": ["record_gid"],
        },
        "required_scopes": [SCOPE_RECORDS_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_record_stories",
        "provider": "asana",
        "description": "List comments and activity on a record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_gid": _str("Record GID from list_records or search_records."),
                "created_after": _datetime("Only stories created after this time."),
                "resource_subtype": _str("Only this story kind (e.g. comment_added)."),
                "sort_ascending": _bool("Oldest first."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["record_gid"],
        },
        "required_scopes": [SCOPE_STORIES_READ],
    },
    {
        "capability_id": "asana.add_record_comment",
        "provider": "asana",
        "description": "Post a comment in a table record's activity feed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_gid": _str("Record GID from list_records or search_records."),
                "text": _str("Plain-text comment."),
                "html_text": _str("Rich-text comment in Asana HTML. Overrides text."),
                "is_pinned": _bool("Pin the comment to the top of the record."),
            },
            "required": ["record_gid"],
        },
        "required_scopes": [SCOPE_STORIES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_roles",
        "provider": "asana",
        "description": "List custom permission roles in a workspace (Enterprise)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "archived": _bool("Only archived (true) or active (false) roles."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_ROLES_READ],
    },
    {
        "capability_id": "asana.get_role",
        "provider": "asana",
        "description": "Get a custom permission role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "role_gid": _role_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["role_gid"],
        },
        "required_scopes": [SCOPE_ROLES_READ],
    },
    {
        "capability_id": "asana.create_role",
        "provider": "asana",
        "description": "Create a custom permission role (Enterprise admins)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "name": _str("Role name."),
                "description": _str("What the role is for."),
                "base_role_type": {
                    "type": "string",
                    "enum": ["guest", "member", "admin", "super_admin"],
                    "description": "Built-in role this one starts from.",
                },
                "permissions": _obj(
                    "Permission flags to grant or deny (see Asana roles docs)."
                ),
            },
            "required": ["workspace_gid", "name", "description", "base_role_type"],
        },
        "required_scopes": [SCOPE_ROLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_role",
        "provider": "asana",
        "description": "Update a custom permission role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "role_gid": _role_gid_prop(),
                "name": _str("New role name."),
                "description": _str("New description."),
                "permissions": _obj(
                    "Permission flags to grant or deny (see Asana roles docs)."
                ),
            },
            "required": ["role_gid"],
        },
        "required_scopes": [SCOPE_ROLES_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_role",
        "provider": "asana",
        "description": "Delete a custom permission role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "role_gid": _role_gid_prop(),
            },
            "required": ["role_gid"],
        },
        "required_scopes": [SCOPE_ROLES_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_allocations",
        "provider": "asana",
        "description": "List resource allocations for a project or person",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "assignee_gid": _user_gid_prop(
                    "User or placeholder GID the allocations belong to."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_allocation",
        "provider": "asana",
        "description": "Get a resource allocation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allocation_gid": _str("Allocation GID from list_allocations."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["allocation_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_allocation",
        "provider": "asana",
        "description": "Allocate a person's time to a project for a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "assignee_gid": _user_gid_prop("User or placeholder GID to allocate."),
                "start_date": _date("First day of the allocation (e.g. 2026-06-01)."),
                "end_date": _date("Last day of the allocation (e.g. 2026-06-30)."),
                "effort": _obj(
                    'Effort as {"type": "hours" or "percent", "value": number}.'
                ),
            },
            "required": ["project_gid", "assignee_gid", "start_date", "end_date"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_allocation",
        "provider": "asana",
        "description": "Change an allocation's dates, effort, or assignee",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "allocation_gid": _str("Allocation GID from list_allocations."),
                "assignee_gid": _user_gid_prop("New user or placeholder GID."),
                "start_date": _date("New first day."),
                "end_date": _date("New last day."),
                "effort": _obj(
                    'Effort as {"type": "hours" or "percent", "value": number}.'
                ),
            },
            "required": ["allocation_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_allocation",
        "provider": "asana",
        "description": "Delete a resource allocation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allocation_gid": _str("Allocation GID from list_allocations."),
            },
            "required": ["allocation_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_budgets",
        "provider": "asana",
        "description": "Get the budget configured on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
            },
            "required": ["project_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_budget",
        "provider": "asana",
        "description": "Get a project budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_gid": _str("Budget GID from list_budgets."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["budget_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_budget",
        "provider": "asana",
        "description": "Create a time or cost budget on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "budget_type": {
                    "type": "string",
                    "enum": ["cost", "time"],
                    "description": "Budget in money or in time (minutes).",
                },
                "estimate": _obj(
                    "Estimate settings: enabled, source (tasks, capacity_plans, none), filter."
                ),
                "actual": _obj(
                    "Actual settings: billable_status_filter (billable, non_billable, any)."
                ),
                "total": _obj(
                    "Target settings: enabled and value (minutes or currency amount)."
                ),
            },
            "required": ["project_gid", "budget_type"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_budget",
        "provider": "asana",
        "description": "Update a project budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_gid": _str("Budget GID from list_budgets."),
                "budget_type": {
                    "type": "string",
                    "enum": ["cost", "time"],
                    "description": "Budget in money or in time (minutes).",
                },
                "estimate": _obj(
                    "Estimate settings: enabled, source (tasks, capacity_plans, none), filter."
                ),
                "actual": _obj(
                    "Actual settings: billable_status_filter (billable, non_billable, any)."
                ),
                "total": _obj(
                    "Target settings: enabled and value (minutes or currency amount)."
                ),
            },
            "required": ["budget_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_budget",
        "provider": "asana",
        "description": "Delete a project budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_gid": _str("Budget GID from list_budgets."),
            },
            "required": ["budget_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.list_rates",
        "provider": "asana",
        "description": "List billing rates on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "resource_gid": _str("Only the rate for this user or placeholder GID."),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_rate",
        "provider": "asana",
        "description": "Get a billing rate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_gid": _str("Rate GID from list_rates."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["rate_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.create_rate",
        "provider": "asana",
        "description": "Set a person's hourly billing rate on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "project_gid": _project_gid_prop(),
                "resource_gid": _str("User or placeholder GID the rate applies to."),
                "rate": _num("Hourly rate in the workspace currency (e.g. 150)."),
            },
            "required": ["project_gid", "resource_gid", "rate"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.update_rate",
        "provider": "asana",
        "description": "Change a billing rate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_gid": _str("Rate GID from list_rates."),
                "rate": _num("New hourly rate in the workspace currency."),
            },
            "required": ["rate_gid", "rate"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_rate",
        "provider": "asana",
        "description": "Delete a billing rate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rate_gid": _str("Rate GID from list_rates."),
            },
            "required": ["rate_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
        "destructive": True,
    },
    # ---- Attachments -------------------------------------------------------
    {
        "capability_id": "asana.list_attachments",
        "provider": "asana",
        "description": "List attachments on a task, project, or project brief",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop("Task whose attachments to list."),
                "parent_gid": _str(
                    "Project or project brief GID. Use instead of task_gid for those."
                ),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "opt_fields": _OPT_FIELDS_PROP,
            },
        },
        "required_scopes": [SCOPE_ATTACHMENTS_READ],
    },
    {
        "capability_id": "asana.create_attachment",
        "provider": "asana",
        "description": "Upload an attachment to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_gid": _task_gid_prop("Task GID to attach to, from list_tasks."),
                "file": _str(
                    "Base64-encoded file contents (100 MB max). Use file or url."
                ),
                "name": _str("File name shown in Asana (e.g. spec.pdf)."),
                "content_type": _str("MIME type of the file (e.g. application/pdf)."),
                "resource_subtype": _str(
                    "external for a url link. Leave empty for uploads."
                ),
                "url": _str(
                    "Link to attach instead of uploading (e.g. a Google Doc URL)."
                ),
            },
            "required": ["task_gid"],
        },
        "required_scopes": [SCOPE_ATTACHMENTS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_attachment",
        "provider": "asana",
        "description": "Permanently remove a file or link attached to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_gid": {"type": "string"},
            },
            "required": ["attachment_gid"],
        },
        "required_scopes": [SCOPE_ATTACHMENTS_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_attachment",
        "provider": "asana",
        "description": "Get an attachment, including its temporary download URL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_gid": _str("Attachment GID from list_attachments."),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["attachment_gid"],
        },
        "required_scopes": [SCOPE_ATTACHMENTS_READ],
    },
    # ---- Webhooks ----------------------------------------------------------
    {
        "capability_id": "asana.list_webhooks",
        "provider": "asana",
        "description": "List webhook subscriptions in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_WEBHOOKS_READ],
    },
    {
        "capability_id": "asana.create_webhook",
        "provider": "asana",
        "description": "Subscribe a webhook to a resource",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource": {"type": "string"},
                "target": {"type": "string"},
                "filters": _WEBHOOK_FILTERS_PROP,
            },
            "required": ["resource", "target"],
        },
        "required_scopes": [SCOPE_WEBHOOKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.delete_webhook",
        "provider": "asana",
        "description": "Unsubscribe a webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_gid": {"type": "string"},
            },
            "required": ["webhook_gid"],
        },
        "required_scopes": [SCOPE_WEBHOOKS_DELETE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_webhook",
        "provider": "asana",
        "description": "Get a webhook subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "webhook_gid": _webhook_gid_prop(),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["webhook_gid"],
        },
        "required_scopes": [SCOPE_WEBHOOKS_READ],
    },
    {
        "capability_id": "asana.update_webhook",
        "provider": "asana",
        "description": "Replace the event filters on a webhook subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "webhook_gid": _webhook_gid_prop(),
                "filters": _WEBHOOK_FILTERS_PROP,
            },
            "required": ["webhook_gid", "filters"],
        },
        "required_scopes": [SCOPE_WEBHOOKS_WRITE],
        "destructive": True,
    },
    {
        "capability_id": "asana.get_events",
        "provider": "asana",
        "description": "Poll change events on a task, project, or goal using a sync token",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_gid": _str("Task, project, or goal GID to watch."),
                "sync": _str(
                    "Sync token from the previous get_events call. Omit on the first call."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["resource_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_workspace_events",
        "provider": "asana",
        "description": "Poll change events across a whole workspace using a sync token",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_gid": _workspace_gid_prop(),
                "sync": _str(
                    "Sync token from the previous get_workspace_events call. Omit at first."
                ),
            },
            "required": ["workspace_gid"],
        },
        "required_scopes": [SCOPE_DEFAULT],
    },
    {
        "capability_id": "asana.get_job",
        "provider": "asana",
        "description": "Check the status of an async job (duplicate, instantiate, export)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_gid": _str(
                    "Job GID returned by duplicate_* or instantiate_* calls."
                ),
                "opt_fields": _OPT_FIELDS_PROP,
            },
            "required": ["job_gid"],
        },
        "required_scopes": [SCOPE_JOBS_READ],
    },
]


for _option in _SCOPE_OPTIONS:
    _option["capabilities"] = [
        c["capability_id"]
        for c in CAPABILITIES
        if _option["scope"] in c.get("required_scopes", [])
    ]
