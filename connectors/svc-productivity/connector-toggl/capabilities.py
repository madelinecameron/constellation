"""Toggl Track connector capability declarations.

Toggl Track uses an API token (FlowAPIKey) — no OAuth scopes. ``required_scopes``
and ``scope_options`` are left empty everywhere; capability-level deny is the
permissioning lever.
"""


def _workspace_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track workspace ID",
        "x-enum-from": "toggl.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _project_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track project ID (per-workspace)",
        "x-enum-from": "toggl.list_projects",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
        "x-enum-depends-on": ["workspace_id"],
    }


def _client_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track client ID (per-workspace)",
        "x-enum-from": "toggl.list_clients",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.clients[*].id",
        "x-enum-label-path": "$.clients[*].name",
        "x-enum-depends-on": ["workspace_id"],
    }


def _organization_id_prop():
    return {
        "type": "integer",
        "description": "Toggl Track organization ID, from list_organizations.",
        "x-enum-from": "toggl.list_organizations",
        "x-enum-value-path": "$.organizations[*].id",
        "x-enum-label-path": "$.organizations[*].name",
    }


def _tag_id_prop():
    return {
        "type": "integer",
        "description": "Tag ID in the workspace, from list_tags.",
        "x-enum-from": "toggl.list_tags",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.tags[*].id",
        "x-enum-label-path": "$.tags[*].name",
        "x-enum-depends-on": ["workspace_id"],
    }


def _task_id_prop():
    return {
        "type": "integer",
        "description": "Task ID in the project, from list_project_tasks.",
        "x-enum-from": "toggl.list_project_tasks",
        "x-enum-from-args": {
            "workspace_id": "$param:workspace_id",
            "project_id": "$param:project_id",
        },
        "x-enum-value-path": "$.tasks[*].id",
        "x-enum-label-path": "$.tasks[*].name",
        "x-enum-depends-on": ["workspace_id", "project_id"],
    }


def _user_id_prop(description="Workspace member user ID, from list_workspace_users."):
    return {
        "type": "integer",
        "description": description,
        "x-enum-from": "toggl.list_workspace_users",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].fullname",
        "x-enum-depends-on": ["workspace_id"],
    }


def _project_user_id_prop():
    return {
        "type": "integer",
        "description": "Project membership ID, from list_project_users.",
        "x-enum-from": "toggl.list_project_users",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.project_users[*].id",
        "x-enum-label-path": "$.project_users[*].id",
        "x-enum-depends-on": ["workspace_id"],
    }


def _subscription_id_prop():
    return {
        "type": "integer",
        "description": "Webhook subscription ID, from list_webhook_subscriptions.",
        "x-enum-from": "toggl.list_webhook_subscriptions",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.subscriptions[*].subscription_id",
        "x-enum-label-path": "$.subscriptions[*].description",
        "x-enum-depends-on": ["workspace_id"],
    }


def _time_entry_id_prop():
    return {
        "type": "integer",
        "description": "Time entry ID, from list_time_entries or get_current_time_entry.",
    }


def _id_array(description):
    return {"type": "array", "items": {"type": "integer"}, "description": description}


_SINCE_PROP = {
    "type": "integer",
    "description": "Unix timestamp. Only return records changed since this time.",
}

_REPORT_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "Calendar date in YYYY-MM-DD form.",
}


def _report_filter_props():
    return {
        "workspace_id": _workspace_id_prop(),
        "start_date": {
            **_REPORT_DATE_PROP,
            "description": "First day of the report in YYYY-MM-DD form.",
        },
        "end_date": {
            **_REPORT_DATE_PROP,
            "description": "Last day of the report in YYYY-MM-DD form, inclusive.",
        },
        "user_ids": _id_array(
            "Only include these user IDs, from list_workspace_users."
        ),
        "project_ids": _id_array("Only include these project IDs, from list_projects."),
        "client_ids": _id_array("Only include these client IDs, from list_clients."),
        "tag_ids": _id_array(
            "Only include entries with these tag IDs, from list_tags."
        ),
        "task_ids": _id_array("Only include these task IDs, from list_tasks."),
        "group_ids": _id_array("Only include members of these user group IDs."),
        "time_entry_ids": _id_array("Only include these time entry IDs."),
        "description": {
            "type": "string",
            "description": "Only include entries whose description matches this text.",
        },
        "billable": {
            "type": "boolean",
            "description": "Only billable (true) or non-billable (false) entries. Paid plans.",
        },
        "rounding": {
            "type": "integer",
            "description": "Rounding mode for durations. Defaults to the user preference. Paid plans.",
        },
        "rounding_minutes": {
            "type": "integer",
            "enum": [0, 1, 5, 6, 10, 12, 15, 30, 60, 240],
            "description": "Round each entry to this many minutes. Defaults to user setting.",
        },
        "min_duration_seconds": {
            "type": "integer",
            "minimum": 0,
            "description": "Only entries at least this long in seconds. Time audit only.",
        },
        "max_duration_seconds": {
            "type": "integer",
            "minimum": 0,
            "description": "Only entries at most this long in seconds. Time audit only.",
        },
    }


_PROJECT_BODY_PROPS = {
    "name": {"type": "string", "description": "Project name."},
    "client_id": None,
    "active": {
        "type": "boolean",
        "description": "Whether the project is active. Use false to archive it.",
    },
    "is_private": {
        "type": "boolean",
        "description": "Whether only project members can see the project.",
    },
    "billable": {
        "type": "boolean",
        "description": "Whether time on the project is billable by default. Paid plans.",
    },
    "color": {
        "type": "string",
        "description": "Project color as a hex code such as #06aaf5.",
    },
    "estimated_hours": {
        "type": "integer",
        "minimum": 0,
        "description": "Estimated hours for the project. Paid plans.",
    },
    "auto_estimates": {
        "type": "boolean",
        "description": "Base the estimate on task hours. Paid plans.",
    },
    "rate": {
        "type": "number",
        "minimum": 0,
        "description": "Hourly rate for the project. Paid plans.",
    },
    "currency": {
        "type": "string",
        "description": "Three letter currency code for the rate, such as USD. Paid plans.",
    },
    "fixed_fee": {
        "type": "number",
        "minimum": 0,
        "description": "Fixed fee for the project. Paid plans.",
    },
    "start_date": {
        "type": "string",
        "format": "date",
        "description": "Project timeframe start date in YYYY-MM-DD form.",
    },
    "end_date": {
        "type": "string",
        "format": "date",
        "description": "Project timeframe end date in YYYY-MM-DD form.",
    },
    "template": {
        "type": "boolean",
        "description": "Whether the project is a template. Paid plans.",
    },
    "template_id": {
        "type": "integer",
        "description": "ID of a template project to copy settings from.",
    },
    "external_reference": {
        "type": "string",
        "description": "Your own reference string for the project, such as an ID in another tool.",
    },
}


def _project_body_props():
    props = dict(_PROJECT_BODY_PROPS)
    props["client_id"] = {
        **_client_id_prop(),
        "description": "Client to attach the project to, from list_clients.",
    }
    return props


_TASK_BODY_PROPS = {
    "name": {"type": "string", "description": "Task name."},
    "active": {
        "type": "boolean",
        "description": "Whether the task is open. Use false to mark it done.",
    },
    "estimated_seconds": {
        "type": "integer",
        "minimum": 0,
        "description": "Estimated effort for the task in seconds.",
    },
    "external_reference": {
        "type": "string",
        "description": "Your own reference string for the task, such as an ID in another tool.",
    },
}

_CLIENT_BODY_PROPS = {
    "name": {"type": "string", "description": "Client name."},
    "notes": {"type": "string", "description": "Free-text notes about the client."},
    "external_reference": {
        "type": "string",
        "description": "Your own reference string for the client, such as an ID in another tool.",
    },
}

_RATE_CHANGE_MODE = {
    "type": "string",
    "enum": ["start-today", "override-current", "override-all"],
    "description": "Which existing time the new rate applies to. Defaults to start-today.",
}

_PROJECT_USER_BODY_PROPS = {
    "manager": {
        "type": "boolean",
        "description": "Whether the user manages the project.",
    },
    "rate": {
        "type": "number",
        "minimum": 0,
        "description": "Hourly rate for this user on the project. Paid plans.",
    },
    "rate_change_mode": _RATE_CHANGE_MODE,
    "labor_cost": {
        "type": "number",
        "minimum": 0,
        "description": "Hourly labor cost for this user on the project. Paid plans.",
    },
    "labor_cost_change_mode": {
        **_RATE_CHANGE_MODE,
        "description": "Which existing time the new labor cost applies to.",
    },
}

_EVENT_FILTERS_PROP = {
    "type": "array",
    "minItems": 1,
    "description": "Events to deliver. Values come from list_webhook_event_filters.",
    "items": {
        "type": "object",
        "properties": {
            "entity": {
                "type": "string",
                "description": "Entity name such as time_entry, project or client, or * for all.",
            },
            "action": {
                "type": "string",
                "description": "Action such as created, updated or deleted, or * for all.",
            },
        },
        "required": ["entity", "action"],
    },
}


def _webhook_body_props():
    return {
        "workspace_id": _workspace_id_prop(),
        "url_callback": {
            "type": "string",
            "format": "uri",
            "description": "HTTPS URL that Toggl sends events to.",
        },
        "description": {
            "type": "string",
            "description": "Label for the subscription. Must be unique in the workspace.",
        },
        "event_filters": _EVENT_FILTERS_PROP,
        "enabled": {
            "type": "boolean",
            "description": "Whether events are delivered. Defaults to true.",
        },
        "secret": {
            "type": "string",
            "description": "Signing secret for event signatures. Toggl generates one if omitted.",
        },
    }


_DATE_PROP = {
    "type": "string",
    "description": "ISO 8601 date or date-time (e.g. 2026-05-01 or 2026-05-01T00:00:00Z)",
}


TIME_ENTRY_PATCH_PATHS = (
    "/billable",
    "/description",
    "/duration",
    "/project_id",
    "/shared_with_user_ids",
    "/start",
    "/start_date",
    "/stop",
    "/tag_action",
    "/tag_ids",
    "/tags",
    "/task_id",
    "/user_id",
)


CAPABILITIES = [
    {
        "capability_id": "toggl.get_me",
        "provider": "toggl",
        "description": "Get the authenticated user and their default workspace",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "toggl.list_workspaces",
        "provider": "toggl",
        "description": "List workspaces the authenticated user belongs to",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_projects",
        "provider": "toggl",
        "description": "List projects in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "active": {
                    "type": "boolean",
                    "description": "Filter by active status (true) or archived (false)",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "1-indexed page number for pagination",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Page size (1-200; default server-side)",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_clients",
        "provider": "toggl",
        "description": "List clients in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["active", "archived", "both"],
                    "description": "Which clients to return by archive state. Defaults to active.",
                },
                "name": {
                    "type": "string",
                    "description": "Case-insensitive client name filter.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_tags",
        "provider": "toggl",
        "description": "List tags in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_time_entries",
        "provider": "toggl",
        "description": "List time entries for the authenticated user, optionally filtered by date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": _DATE_PROP,
                "end_date": _DATE_PROP,
                "since": {
                    "type": "integer",
                    "description": "Unix timestamp; return entries modified since this time (cursor-style)",
                },
                "before": {
                    "type": "string",
                    "description": "ISO date; return entries with start before this date (cursor-style)",
                },
                "meta": {
                    "type": "boolean",
                    "description": "Include metadata fields in each entry",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_current_time_entry",
        "provider": "toggl",
        "description": "Get the currently running time entry (or null if no timer is running)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.start_time_entry",
        "provider": "toggl",
        "destructive": True,
        "description": "Start a new running timer in a workspace. Destructive: mutates the user's tracked-time ledger.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "description": {
                    "type": "string",
                    "description": "Free-text description of the activity",
                },
                "start": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Optional start timestamp (ISO 8601). Defaults to now (UTC).",
                },
                "task_id": {
                    "type": "integer",
                    "description": "Optional Toggl task ID (paid plans)",
                },
                "billable": {"type": "boolean"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names to attach to this entry",
                },
                "tag_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Tag IDs to attach to this entry",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.stop_time_entry",
        "provider": "toggl",
        "destructive": True,
        "description": "Stop a running time entry. Destructive: closes the currently-running ledger entry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "time_entry_id": {
                    "type": "integer",
                    "description": "Time entry ID from start_time_entry or get_current_time_entry.",
                },
            },
            "required": ["workspace_id", "time_entry_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.create_time_entry",
        "provider": "toggl",
        "destructive": True,
        "description": "Log a finished time entry with a stop time or duration. Destructive: writes tracked time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "description": {
                    "type": "string",
                    "description": "Free-text description of the activity",
                },
                "start": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start timestamp (ISO 8601)",
                },
                "stop": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Stop timestamp (ISO 8601). Provide this OR duration.",
                },
                "duration": {
                    "type": "integer",
                    "description": "Duration in seconds. Provide this OR stop.",
                },
                "task_id": {
                    "type": "integer",
                    "description": "Optional Toggl task ID (paid plans)",
                },
                "billable": {"type": "boolean"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "tag_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                },
            },
            "required": ["workspace_id", "start"],
        },
        "required_scopes": [],
    },
    # -- Me -------------------------------------------------------------------
    {
        "capability_id": "toggl.update_me",
        "provider": "toggl",
        "destructive": True,
        "description": "Update the authenticated user's profile. Destructive: changes account settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fullname": {"type": "string", "description": "New full name."},
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New login email address.",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone name such as Europe/Copenhagen.",
                },
                "beginning_of_week": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 6,
                    "description": "First day of the week: 0 is Sunday, 1 is Monday.",
                },
                "default_workspace_id": {
                    **_workspace_id_prop(),
                    "description": "Workspace to use by default, from list_workspaces.",
                },
                "country_id": {
                    "type": "integer",
                    "description": "Toggl country ID for the user.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_organizations",
        "provider": "toggl",
        "description": "List organizations the authenticated user belongs to",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_quota",
        "provider": "toggl",
        "description": "Get the remaining hourly API quota for each of the user's organizations",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_preferences",
        "provider": "toggl",
        "description": "Get the authenticated user's display and tracking preferences",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_my_projects",
        "provider": "toggl",
        "description": "List projects across all workspaces that the authenticated user can track to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_archived": {
                    "type": "boolean",
                    "description": "Also return archived projects.",
                },
                "since": _SINCE_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_my_tasks",
        "provider": "toggl",
        "description": "List tasks from projects the authenticated user takes part in",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_not_active": {
                    "type": "boolean",
                    "description": "Also return tasks marked as done.",
                },
                "since": _SINCE_PROP,
                "meta": {
                    "type": "boolean",
                    "description": "Include project and client names in each task.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset to resume from, taken from the previous page.",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Page size. Returns all tasks when omitted.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_my_tags",
        "provider": "toggl",
        "description": "List tags across all of the authenticated user's workspaces",
        "parameter_schema": {
            "type": "object",
            "properties": {"since": _SINCE_PROP},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_my_clients",
        "provider": "toggl",
        "description": "List clients across all of the authenticated user's workspaces",
        "parameter_schema": {
            "type": "object",
            "properties": {"since": _SINCE_PROP},
        },
        "required_scopes": [],
    },
    # -- Workspaces -------------------------------------------------------------
    {
        "capability_id": "toggl.get_workspace",
        "provider": "toggl",
        "description": "Get settings and plan details for one workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"workspace_id": _workspace_id_prop()},
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_workspace_users",
        "provider": "toggl",
        "description": "List users who belong to a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "exclude_deleted": {
                    "type": "boolean",
                    "description": "Leave out users who were removed from the workspace.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    # -- Projects ---------------------------------------------------------------
    {
        "capability_id": "toggl.get_project",
        "provider": "toggl",
        "description": "Get one project in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
            },
            "required": ["workspace_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.create_project",
        "provider": "toggl",
        "destructive": True,
        "description": "Create a project in a workspace. Destructive: adds a project visible to the workspace.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                **_project_body_props(),
            },
            "required": ["workspace_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_project",
        "provider": "toggl",
        "destructive": True,
        "description": "Update a project's name, client, rates or status. Destructive: changes a shared project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                **_project_body_props(),
            },
            "required": ["workspace_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_project",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a project. Destructive: permanent, and can delete its time entries too.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "time_entry_deletion_mode": {
                    "type": "string",
                    "enum": ["delete", "unassign"],
                    "description": "Delete the project's time entries or keep them without a project.",
                },
            },
            "required": ["workspace_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.pin_project",
        "provider": "toggl",
        "destructive": True,
        "description": "Pin or unpin a project at the top of the user's project list. Destructive: changes list order.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "pin": {
                    "type": "boolean",
                    "description": "True to pin the project, false to unpin it.",
                },
            },
            "required": ["workspace_id", "project_id", "pin"],
        },
        "required_scopes": [],
    },
    # -- Project users ----------------------------------------------------------
    {
        "capability_id": "toggl.list_project_users",
        "provider": "toggl",
        "description": "List project memberships in a workspace, with manager flags and rates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_ids": _id_array(
                    "Only memberships of these project IDs, from list_projects."
                ),
                "user_id": _user_id_prop(
                    "Only memberships of this user, from list_workspace_users."
                ),
                "with_group_members": {
                    "type": "boolean",
                    "description": "Also include users who are members through a group.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.add_project_user",
        "provider": "toggl",
        "destructive": True,
        "description": "Add a workspace user to a project. Destructive: grants project access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "user_id": _user_id_prop("User to add, from list_workspace_users."),
                **_PROJECT_USER_BODY_PROPS,
            },
            "required": ["workspace_id", "project_id", "user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_project_user",
        "provider": "toggl",
        "destructive": True,
        "description": "Change a project member's manager flag, rate or labor cost. Destructive: affects billing.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_user_id": _project_user_id_prop(),
                **_PROJECT_USER_BODY_PROPS,
            },
            "required": ["workspace_id", "project_user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.remove_project_user",
        "provider": "toggl",
        "destructive": True,
        "description": "Remove a user from a project. Destructive: revokes project access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_user_id": _project_user_id_prop(),
            },
            "required": ["workspace_id", "project_user_id"],
        },
        "required_scopes": [],
    },
    # -- Tasks ------------------------------------------------------------------
    {
        "capability_id": "toggl.list_tasks",
        "provider": "toggl",
        "description": "List tasks across all projects in a workspace, with paging and search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": {
                    **_project_id_prop(),
                    "description": "Only tasks in this project, from list_projects.",
                },
                "active": {
                    "type": "boolean",
                    "description": "Only open tasks (true) or only done tasks (false).",
                },
                "since": _SINCE_PROP,
                "search": {
                    "type": "string",
                    "description": "Only tasks whose name contains this text.",
                },
                "sort_field": {
                    "type": "string",
                    "enum": ["name", "created_at"],
                    "description": "Field to sort by. Defaults to name.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Sort direction. Defaults to ASC.",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "1-indexed page number for pagination.",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Page size. Defaults to 50.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_project_tasks",
        "provider": "toggl",
        "description": "List tasks in one project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "active": {
                    "type": "boolean",
                    "description": "True returns only open tasks. Omit to return all tasks.",
                },
            },
            "required": ["workspace_id", "project_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_task",
        "provider": "toggl",
        "description": "Get one task in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "task_id": _task_id_prop(),
            },
            "required": ["workspace_id", "project_id", "task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.create_task",
        "provider": "toggl",
        "destructive": True,
        "description": "Create a task in a project (paid plans). Destructive: adds a task to a shared project.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                **_TASK_BODY_PROPS,
                "user_id": _user_id_prop(
                    "User to assign the task to, from list_workspace_users."
                ),
            },
            "required": ["workspace_id", "project_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_task",
        "provider": "toggl",
        "destructive": True,
        "description": "Rename, reassign, re-estimate or close a task. Destructive: changes a shared task.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "task_id": _task_id_prop(),
                **_TASK_BODY_PROPS,
                "user_id": _user_id_prop(
                    "User to assign the task to, from list_workspace_users."
                ),
            },
            "required": ["workspace_id", "project_id", "task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_task",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a task from a project. Destructive: permanent.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "task_id": _task_id_prop(),
            },
            "required": ["workspace_id", "project_id", "task_id"],
        },
        "required_scopes": [],
    },
    # -- Clients ----------------------------------------------------------------
    {
        "capability_id": "toggl.get_client",
        "provider": "toggl",
        "description": "Get one client in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "client_id": _client_id_prop(),
            },
            "required": ["workspace_id", "client_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.create_client",
        "provider": "toggl",
        "destructive": True,
        "description": "Create a client in a workspace. Destructive: adds a client visible to the workspace.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                **_CLIENT_BODY_PROPS,
            },
            "required": ["workspace_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_client",
        "provider": "toggl",
        "destructive": True,
        "description": "Rename a client or change its notes. Destructive: changes a shared client.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "client_id": _client_id_prop(),
                **_CLIENT_BODY_PROPS,
            },
            "required": ["workspace_id", "client_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_client",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a client. Destructive: permanent, and its projects lose the client.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "client_id": _client_id_prop(),
            },
            "required": ["workspace_id", "client_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.archive_client",
        "provider": "toggl",
        "destructive": True,
        "description": "Archive a client and its projects (paid plans). Destructive: hides them from tracking.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "client_id": _client_id_prop(),
            },
            "required": ["workspace_id", "client_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.restore_client",
        "provider": "toggl",
        "destructive": True,
        "description": "Restore an archived client and some or all of its projects. Destructive: reactivates them.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "client_id": _client_id_prop(),
                "restore_all_projects": {
                    "type": "boolean",
                    "description": "Restore every archived project of the client.",
                },
                "project_ids": _id_array(
                    "Archived project IDs to restore, from list_projects."
                ),
            },
            "required": ["workspace_id", "client_id"],
        },
        "required_scopes": [],
    },
    # -- Tags -------------------------------------------------------------------
    {
        "capability_id": "toggl.create_tag",
        "provider": "toggl",
        "destructive": True,
        "description": "Create a tag in a workspace. Destructive: adds a tag visible to the workspace.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "name": {"type": "string", "description": "Tag name."},
            },
            "required": ["workspace_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_tag",
        "provider": "toggl",
        "destructive": True,
        "description": "Rename a tag. Destructive: renames it on every tagged time entry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "tag_id": _tag_id_prop(),
                "name": {"type": "string", "description": "New tag name."},
            },
            "required": ["workspace_id", "tag_id", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_tag",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a tag. Destructive: permanent, and removes it from every time entry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "tag_id": _tag_id_prop(),
            },
            "required": ["workspace_id", "tag_id"],
        },
        "required_scopes": [],
    },
    # -- Time entries -----------------------------------------------------------
    {
        "capability_id": "toggl.get_time_entry",
        "provider": "toggl",
        "description": "Get one time entry the authenticated user can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "time_entry_id": _time_entry_id_prop(),
                "meta": {
                    "type": "boolean",
                    "description": "Include project, client and tag names in the entry.",
                },
                "include_sharing": {
                    "type": "boolean",
                    "description": "Include who the entry is shared with.",
                },
            },
            "required": ["time_entry_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_time_entry",
        "provider": "toggl",
        "destructive": True,
        "description": "Edit a time entry's times, description, project or tags. Destructive: rewrites tracked time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "time_entry_id": _time_entry_id_prop(),
                "description": {
                    "type": "string",
                    "description": "New free-text description of the activity.",
                },
                "project_id": _project_id_prop(),
                "task_id": {
                    "type": "integer",
                    "description": "Task ID in the entry's project, from list_project_tasks.",
                },
                "billable": {
                    "type": "boolean",
                    "description": "Whether the entry is billable. Paid plans.",
                },
                "start": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New start timestamp in ISO 8601 UTC.",
                },
                "stop": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New stop timestamp in ISO 8601 UTC.",
                },
                "duration": {
                    "type": "integer",
                    "description": "New duration in seconds. Use -1 to make the entry a running timer.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names. Unknown names create new tags.",
                },
                "tag_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Tag IDs, from list_tags.",
                },
                "tag_action": {
                    "type": "string",
                    "enum": ["add", "delete"],
                    "description": "Add or remove the given tags instead of replacing all tags.",
                },
                "user_id": _user_id_prop(
                    "Move the entry to this user, from list_workspace_users. Admins only."
                ),
                "meta": {
                    "type": "boolean",
                    "description": "Include project, client and tag names in the response.",
                },
            },
            "required": ["workspace_id", "time_entry_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.bulk_update_time_entries",
        "provider": "toggl",
        "destructive": True,
        "description": "Apply the same field changes to up to 100 time entries. Destructive: rewrites tracked time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "time_entry_ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {"type": "integer"},
                    "description": "Time entry IDs to change, from list_time_entries.",
                },
                "operations": {
                    "type": "array",
                    "minItems": 1,
                    "description": "JSON Patch operations applied to every listed entry.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "op": {
                                "type": "string",
                                "enum": ["add", "remove", "replace"],
                                "description": "Patch operation. Use add or remove for tags.",
                            },
                            "path": {
                                "type": "string",
                                "enum": list(TIME_ENTRY_PATCH_PATHS),
                                "description": "Time entry field to change.",
                            },
                            "value": {
                                "description": "New value for the field, typed like the field itself.",
                            },
                        },
                        "required": ["op", "path"],
                    },
                },
            },
            "required": ["workspace_id", "time_entry_ids", "operations"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_time_entry",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a time entry. Destructive: permanently removes tracked time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "time_entry_id": _time_entry_id_prop(),
            },
            "required": ["workspace_id", "time_entry_id"],
        },
        "required_scopes": [],
    },
    # -- Organizations ----------------------------------------------------------
    {
        "capability_id": "toggl.get_organization",
        "provider": "toggl",
        "description": "Get one organization's details and plan",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_id": _organization_id_prop()},
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_organization_users",
        "provider": "toggl",
        "description": "List users in an organization, with their roles and workspaces",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _organization_id_prop(),
                "filter": {
                    "type": "string",
                    "description": "Only users whose name or email contains this text.",
                },
                "active_status": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["active", "inactive", "invited"],
                    },
                    "description": "Only users with these statuses. Defaults to all.",
                },
                "only_admins": {
                    "type": "boolean",
                    "description": "Only return organization admins.",
                },
                "workspace_ids": _id_array(
                    "Only users in these workspace IDs, from list_workspaces."
                ),
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "1-indexed page number for pagination.",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "description": "Page size. Defaults to 50.",
                },
            },
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    # -- Reports ----------------------------------------------------------------
    {
        "capability_id": "toggl.get_detailed_report",
        "provider": "toggl",
        "description": "Run a detailed report: every matching time entry in a workspace, paged",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_report_filter_props(),
                "order_by": {
                    "type": "string",
                    "enum": ["date", "user", "duration", "description", "last_update"],
                    "description": "Field to sort rows by. Defaults to date.",
                },
                "order_dir": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Sort rows ascending (ASC) or descending (DESC).",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Rows per page. Defaults to 50.",
                },
                "first_id": {
                    "type": "integer",
                    "description": "Cursor for the next page, from next_id of the previous call.",
                },
                "first_row_number": {
                    "type": "integer",
                    "description": "Cursor for the next page, from next_row_number of the previous call.",
                },
                "first_timestamp": {
                    "type": "integer",
                    "description": "Cursor for the next page, from next_timestamp of the previous call.",
                },
                "grouped": {
                    "type": "boolean",
                    "description": "Group similar time entries into one row.",
                },
                "hide_amounts": {
                    "type": "boolean",
                    "description": "Leave billable amounts out of the rows.",
                },
                "enrich_response": {
                    "type": "boolean",
                    "description": "Include project, client and user names in each row.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_detailed_report_totals",
        "provider": "toggl",
        "description": "Get total tracked and billable time for a detailed report's filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_report_filter_props(),
                "granularity": {
                    "type": "string",
                    "enum": ["day", "week", "month"],
                    "description": "Bucket size for the graph totals.",
                },
                "resolution": {
                    "type": "string",
                    "enum": ["day", "week", "month"],
                    "description": "Graph resolution. Ignored when granularity is set.",
                },
                "with_graph": {
                    "type": "boolean",
                    "description": "Include per-bucket graph data.",
                },
                "grouped": {
                    "type": "boolean",
                    "description": "Count grouped time entries as one row.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_summary_report",
        "provider": "toggl",
        "description": "Run a summary report: tracked time grouped by project, client or user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_report_filter_props(),
                "grouping": {
                    "type": "string",
                    "enum": ["projects", "clients", "users"],
                    "description": "Top-level grouping. Defaults to projects.",
                },
                "sub_grouping": {
                    "type": "string",
                    "enum": ["time_entries", "tasks", "projects", "clients", "users"],
                    "description": "Second-level grouping inside each group.",
                },
                "include_time_entry_ids": {
                    "type": "boolean",
                    "description": "Include the IDs of the time entries in each group.",
                },
                "distinguish_rates": {
                    "type": "boolean",
                    "description": "Split groups by hourly rate.",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_weekly_report",
        "provider": "toggl",
        "description": "Run a weekly report: tracked time per day for each user and project",
        "parameter_schema": {
            "type": "object",
            "properties": _report_filter_props(),
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_project_summary_report",
        "provider": "toggl",
        "description": "Get tracked time and billable amounts for one project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "start_date": {
                    **_REPORT_DATE_PROP,
                    "description": "First day to include in YYYY-MM-DD form.",
                },
                "end_date": {
                    **_REPORT_DATE_PROP,
                    "description": "Last day to include in YYYY-MM-DD form, inclusive.",
                },
            },
            "required": ["workspace_id", "project_id"],
        },
        "required_scopes": [],
    },
    # -- Webhooks ---------------------------------------------------------------
    {
        "capability_id": "toggl.list_webhook_event_filters",
        "provider": "toggl",
        "description": "List the entity and action pairs webhooks can subscribe to",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.get_webhook_limits",
        "provider": "toggl",
        "description": "Get the webhook subscription limits for a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"workspace_id": _workspace_id_prop()},
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.list_webhook_subscriptions",
        "provider": "toggl",
        "description": "List webhook subscriptions in a workspace (signing secrets are removed)",
        "parameter_schema": {
            "type": "object",
            "properties": {"workspace_id": _workspace_id_prop()},
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.create_webhook_subscription",
        "provider": "toggl",
        "destructive": True,
        "description": "Create a webhook that sends workspace events to a URL. Destructive: sends data off-platform.",
        "parameter_schema": {
            "type": "object",
            "properties": _webhook_body_props(),
            "required": [
                "workspace_id",
                "url_callback",
                "description",
                "event_filters",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.update_webhook_subscription",
        "provider": "toggl",
        "destructive": True,
        "description": "Replace a webhook's URL, label and event filters. Destructive: redirects event data.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_webhook_body_props(),
                "subscription_id": _subscription_id_prop(),
                "enabled": {
                    "type": "boolean",
                    "description": "Whether events are delivered. Keeps the current setting if omitted.",
                },
            },
            "required": [
                "workspace_id",
                "subscription_id",
                "url_callback",
                "description",
                "event_filters",
            ],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.set_webhook_subscription_enabled",
        "provider": "toggl",
        "destructive": True,
        "description": "Enable or disable a webhook subscription. Destructive: starts or stops event delivery.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "subscription_id": _subscription_id_prop(),
                "enabled": {
                    "type": "boolean",
                    "description": "True to deliver events, false to pause delivery.",
                },
            },
            "required": ["workspace_id", "subscription_id", "enabled"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.delete_webhook_subscription",
        "provider": "toggl",
        "destructive": True,
        "description": "Delete a webhook subscription. Destructive: permanent.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "subscription_id": _subscription_id_prop(),
            },
            "required": ["workspace_id", "subscription_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "toggl.ping_webhook_subscription",
        "provider": "toggl",
        "destructive": True,
        "description": "Send a test event to a webhook's URL. Destructive: makes an outbound request.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "subscription_id": _subscription_id_prop(),
            },
            "required": ["workspace_id", "subscription_id"],
        },
        "required_scopes": [],
    },
]


def _cap(capability_id, description, properties=None, required=(), destructive=False):
    cap = {
        "capability_id": f"toggl.{capability_id}",
        "provider": "toggl",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties or {}},
        "required_scopes": [],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


def _bound_id(description, source, value_path, label_path, depends_on=()):
    prop = {
        "type": "integer",
        "description": description,
        "x-enum-from": f"toggl.{source}",
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }
    if depends_on:
        prop["x-enum-from-args"] = {k: f"$param:{k}" for k in depends_on}
        prop["x-enum-depends-on"] = list(depends_on)
    return prop


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _num(description, **extra):
    return {"type": "number", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _date(description):
    return {"type": "string", "format": "date", "description": description}


_WS = ("workspace_id",)
_ORG = ("organization_id",)

_PAGE_PROP = _int("1-indexed page number.", minimum=1)
_PER_PAGE_PROP = _int("Items per page.", minimum=1, maximum=200)


def _patch_operations_prop(description, paths, ops=("add", "remove", "replace")):
    return {
        "type": "array",
        "minItems": 1,
        "description": description,
        "items": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "enum": list(ops),
                    "description": "Patch operation.",
                },
                "path": {
                    "type": "string",
                    "enum": list(paths),
                    "description": "Field to change.",
                },
                "value": {"description": "New value for add or replace."},
            },
            "required": ["op", "path"],
        },
    }


PROJECT_PATCH_PATHS = (
    "/active",
    "/auto_estimates",
    "/billable",
    "/client_id",
    "/color",
    "/currency",
    "/end_date",
    "/estimated_hours",
    "/external_reference",
    "/fixed_fee",
    "/is_private",
    "/name",
    "/rate",
    "/start_date",
    "/template",
)

TASK_PATCH_PATHS = (
    "/active",
    "/estimated_seconds",
    "/external_reference",
    "/name",
    "/user_id",
)

GROUP_PATCH_PATHS = ("/users", "/workspaces")


def _group_patch_operations_prop():
    prop = _patch_operations_prop(
        "Up to 100 add or remove operations on /users or /workspaces.",
        GROUP_PATCH_PATHS,
        ops=("add", "remove"),
    )
    prop["maxItems"] = 100
    prop["items"]["properties"]["value"] = {
        **_id_array("User or workspace IDs to add or remove, up to 100."),
        "maxItems": 100,
    }
    return prop


def _country_id_prop():
    return _bound_id(
        "Toggl country ID, from list_countries.",
        "list_countries",
        "$.countries[*].id",
        "$.countries[*].name",
    )


def _favorite_id_prop():
    return _bound_id(
        "Favorite ID, from list_favorites.",
        "list_favorites",
        "$.favorites[*].favorite_id",
        "$.favorites[*].description",
        _WS,
    )


def _org_group_id_prop():
    return _bound_id(
        "Group ID in the organization, from list_organization_groups.",
        "list_organization_groups",
        "$.groups[*].group_id",
        "$.groups[*].name",
        _ORG,
    )


def _org_user_id_prop():
    return _bound_id(
        "Organization user ID, from list_organization_users.",
        "list_organization_users",
        "$.users[*].id",
        "$.users[*].name",
        _ORG,
    )


def _role_id_prop():
    return _bound_id(
        "Role ID, from list_organization_roles.",
        "list_organization_roles",
        "$.roles[*].role_id",
        "$.roles[*].name",
        _ORG,
    )


def _alert_id_prop():
    return _bound_id(
        "Project alert ID, from list_alerts.",
        "list_alerts",
        "$.alerts[*].id",
        "$.alerts[*].project_name",
        _WS,
    )


def _goal_id_prop():
    return _bound_id(
        "Goal ID, from list_goals.",
        "list_goals",
        "$.goals[*].goal_id",
        "$.goals[*].name",
        _WS,
    )


def _reminder_id_prop():
    return _bound_id(
        "Tracking reminder ID, from list_track_reminders.",
        "list_track_reminders",
        "$.reminders[*].reminder_id",
        "$.reminders[*].reminder_id",
        _WS,
    )


def _setup_id_prop():
    return _bound_id(
        "Timesheet setup ID, from list_timesheet_setups.",
        "list_timesheet_setups",
        "$.setups[*].id",
        "$.setups[*].member_name",
        _WS,
    )


def _saved_report_id_prop():
    return _bound_id(
        "Saved report ID, from list_saved_reports.",
        "list_saved_reports",
        "$.reports[*].id",
        "$.reports[*].name",
        _WS,
    )


def _scheduled_report_id_prop():
    return _bound_id(
        "Scheduled report ID, from list_scheduled_reports.",
        "list_scheduled_reports",
        "$.scheduled_reports[*].report_id",
        "$.scheduled_reports[*].report_id",
        _WS,
    )


def _te_invitation_id_prop():
    return _bound_id(
        "Time entry invitation ID, from list_time_entry_invitations.",
        "list_time_entry_invitations",
        "$.invitations[*].time_entry_invitation_id",
        "$.invitations[*].shared_by_user_name",
        _WS,
    )


def _workspace_user_id_prop():
    return _bound_id(
        "Workspace membership ID, from list_workspace_memberships.",
        "list_workspace_memberships",
        "$.workspace_users[*].id",
        "$.workspace_users[*].name",
        _WS,
    )


def _ws_props(**props):
    return {"workspace_id": _workspace_id_prop(), **props}


def _org_props(**props):
    return {"organization_id": _organization_id_prop(), **props}


_INVITATION_CODE_PROP = _str("Invitation code from the invitation email link.")

_FAVORITE_BODY_PROPS = {
    "description": _str("Time entry description the favorite fills in."),
    "project_id": None,
    "task_id": _int("Task ID the favorite fills in, from list_tasks."),
    "billable": _bool("Whether entries started from the favorite are billable."),
    "tag_ids": _id_array("Tag IDs the favorite fills in, from list_tags."),
    "public": _bool("Whether other workspace members can see the favorite."),
    "rank": _int("Sort position of the favorite in the list."),
    "meta": _bool("Include project, client and task names in the response."),
}


def _favorite_body_props():
    props = dict(_FAVORITE_BODY_PROPS)
    props["project_id"] = {
        **_project_id_prop(),
        "description": "Project the favorite fills in, from list_projects.",
    }
    return props


_PREFERENCE_PROPS = {
    "date_format": _str("Date display format such as MM/DD/YYYY or YYYY-MM-DD."),
    "timeofday_format": _str("Time display format such as H:mm or h:mm A."),
    "duration_format": _str("Duration format: improved, classic or decimal."),
    "default_project_id": _int(
        "Project new entries use by default, from list_my_projects."
    ),
    "default_task_id": _int("Task new entries use by default, from list_my_tasks."),
    "remember_last_project": _bool("Reuse the last project on new time entries."),
    "send_weekly_report": _bool("Email a weekly summary report."),
    "send_product_emails": _bool("Receive product news emails."),
    "send_timer_notifications": _bool("Receive running timer notifications."),
    "send_added_to_project_notification": _bool("Email when added to a project."),
    "send_daily_project_invites": _bool("Email a daily digest of project invites."),
    "time_entry_invitations_notification_enabled": _bool(
        "Notify when someone shares a time entry with you."
    ),
}


def _workspace_settings_props():
    return {
        "name": _str("Workspace name."),
        "admin_user_ids": _id_array("User IDs to make workspace admins."),
        "default_currency": _str("Default three letter currency code. Paid plans."),
        "default_hourly_rate": _num("Default hourly rate. Paid plans.", minimum=0),
        "rate_change_mode": _RATE_CHANGE_MODE,
        "limit_public_project_data": _bool(
            "Limit public project data in reports to admins."
        ),
        "only_admins_may_create_projects": _bool("Only admins can create projects."),
        "only_admins_may_create_tags": _bool("Only admins can create tags."),
        "only_admins_see_team_dashboard": _bool(
            "Only admins can see the team dashboard."
        ),
        "projects_billable_by_default": _bool("New projects are billable. Paid plans."),
        "projects_enforce_billable": _bool(
            "Entries must follow the project billable flag."
        ),
        "projects_private_by_default": _bool("New projects are private."),
        "reports_collapse": _bool("Collapse report rows by default."),
        "rounding": _int("Default rounding: 1 up, -1 down, 0 none. Paid plans."),
        "rounding_minutes": _int("Default rounding step in minutes. Paid plans."),
    }


_CONSTRAINT_PROPS = {
    "time_entry_constraints_enabled": _bool("Turn required fields on or off."),
    "description_present": _bool("Require a description on every entry."),
    "project_present": _bool("Require a project on every entry."),
    "task_present": _bool("Require a task on every entry."),
    "tag_present": _bool("Require at least one tag on every entry."),
    "max_tags": _int("Maximum number of tags per entry.", minimum=0),
}

_WORKSPACE_USER_PROPS = {
    "inactive": _bool("Deactivate (true) or reactivate (false) the member."),
    "role": {
        "type": "string",
        "enum": ["admin", "user", "projectlead", "teamlead"],
        "description": "Workspace role for the member.",
    },
    "role_id": _int("Role ID, from list_organization_roles."),
    "rate": _num("Hourly rate for the member. Paid plans.", minimum=0),
    "rate_change_mode": _RATE_CHANGE_MODE,
    "labor_cost": _num("Hourly labor cost for the member. Paid plans.", minimum=0),
    "labor_cost_change_mode": {
        **_RATE_CHANGE_MODE,
        "description": "Which existing time the new labor cost applies to.",
    },
    "view_edit_billable_rates": _bool(
        "Whether the member can see and edit billable rates."
    ),
    "view_edit_labor_costs": _bool("Whether the member can see and edit labor costs."),
    "working_hours_in_minutes": _int(
        "Expected daily working time in minutes. Paid plans."
    ),
}

_ALERT_BODY_PROPS = {
    "project_id": None,
    "source_kind": _str("What the alert measures, as returned by list_alerts."),
    "threshold_type": _str("How thresholds are read, as returned by list_alerts."),
    "thresholds": _id_array(
        "Threshold values that trigger the alert, such as 80 and 100."
    ),
    "receiver_roles": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Roles that receive the alert, as returned by list_alerts.",
    },
    "receiver_user_ids": _id_array(
        "User IDs that receive the alert, from list_workspace_users."
    ),
}


def _alert_props():
    props = _ws_props(**_ALERT_BODY_PROPS)
    props["project_id"] = {
        **_project_id_prop(),
        "description": "Project the alert watches, from list_projects.",
    }
    return props


_GOAL_UPDATE_PROPS = {
    "name": _str("Goal name."),
    "target_seconds": _int("Target tracked time in seconds.", minimum=1),
    "comparison": _str("Comparison against the target, as returned by list_goals."),
    "end_date": _date("Last day of the goal in YYYY-MM-DD form."),
    "icon": _str("Icon name for the goal, as returned by list_goals."),
}

_REMINDER_PROPS = {
    "frequency": {
        "type": "integer",
        "enum": [1, 7],
        "description": "Check every day (1) or every week (7).",
    },
    "threshold": _num("Send the reminder below this many tracked hours.", minimum=0),
    "user_ids": _id_array("User IDs to remind, from list_workspace_users."),
    "group_ids": _id_array(
        "Group IDs to remind, from list_organization_workspace_groups."
    ),
    "email_reminder_enabled": _bool("Send the reminder by email."),
    "slack_reminder_enabled": _bool("Send the reminder in Slack."),
}

_TIMESHEET_SETUP_COMMON_PROPS = {
    "approver_id": _int("User ID of the approver, from list_workspace_users."),
    "approver_ids": _id_array("User IDs of approvers, from list_workspace_users."),
    "reminder_day": _int(
        "Weekday for the reminder: 0 is Sunday, 6 is Saturday.", minimum=0, maximum=6
    ),
    "reminder_time": _str("Reminder time of day in HH:MM form."),
    "email_reminder_enabled": _bool("Send submission reminders by email."),
    "slack_reminder_enabled": _bool("Send submission reminders in Slack."),
}

_TIMESHEET_REF_ITEM = {
    "timesheet_setup_id": _int("Timesheet setup ID, from list_timesheet_setups."),
    "start_date": _date(
        "Timesheet start date in YYYY-MM-DD form, from list_timesheets."
    ),
}

_TIMESHEET_STATUS_PROPS = {
    "status": _str("New status such as approved or rejected."),
    "rejection_comment": _str("Reason shown to the member when rejecting."),
    "force_approved": _bool("Approve even if approval layers are incomplete."),
}

_SAVED_REPORT_PROPS = {
    "name": _str("Saved report name."),
    "params": {
        "type": "object",
        "description": "Report filters to save, in the same shape as the report request body.",
    },
    "public": _bool("Whether anyone with the report link can view it."),
    "fixed_daterange": _bool("Keep the saved dates instead of a rolling range."),
}

_RESOLUTION_PROP = {
    "type": "string",
    "enum": ["day", "week", "month"],
    "description": "Bucket size for the graph.",
}

_CURRENCY_PROP = _str("Three letter currency code for amounts, such as USD.")


def _rounding_props():
    base = _report_filter_props()
    return {k: base[k] for k in ("billable", "rounding", "rounding_minutes")}


def _date_range_props():
    base = _report_filter_props()
    return {k: base[k] for k in ("start_date", "end_date")}


def _trends_props(ids_key, ids_desc):
    return _ws_props(
        **_date_range_props(),
        resolution=_RESOLUTION_PROP,
        currency=_CURRENCY_PROP,
        **{ids_key: _id_array(ids_desc)},
        **_rounding_props(),
    )


_START_CURSOR_PROP = _int("Cursor from the last ID of the previous page.", minimum=0)


def _client_filter_props():
    return _ws_props(
        ids=_id_array("Only these client IDs, from list_clients."),
        name=_str("Only clients whose name matches this text."),
        start=_START_CURSOR_PROP,
    )


def _project_filter_props():
    return _ws_props(
        ids=_id_array("Only these project IDs, from list_projects."),
        name=_str("Only projects whose name matches this text."),
        client_ids=_id_array("Only projects of these client IDs, from list_clients."),
        currency=_str("Only projects in this currency, such as EUR."),
        is_active=_bool("Only active (true) or archived (false) projects."),
        is_billable=_bool("Only billable (true) or non-billable (false) projects."),
        is_private=_bool("Only private (true) or public (false) projects."),
        page_size=_int("Projects per page.", minimum=1),
        start=_START_CURSOR_PROP,
    )


def _user_filter_props():
    return _ws_props(
        ids=_id_array("Only these user IDs, from list_workspace_users."),
        active=_bool("Only active (true) or inactive (false) users. Defaults to true."),
        start=_START_CURSOR_PROP,
    )


def _task_filter_props():
    return _ws_props(
        ids=_id_array("Only these task IDs, from list_tasks."),
        name=_str("Only tasks whose name matches this text."),
        active=_bool("Only open (true) or done (false) tasks."),
        project_ids=_id_array("Only tasks in these project IDs, from list_projects."),
        project_active=_bool(
            "Only tasks in active (true) or archived (false) projects."
        ),
        user_ids=_id_array("Only tasks assigned to these user IDs."),
        page_size=_int("Tasks per page.", minimum=1),
        start=_START_CURSOR_PROP,
    )


def _org_user_workspaces_prop():
    return {
        "type": "array",
        "description": "Workspace memberships to set for the user.",
        "items": {
            "type": "object",
            "properties": {
                "workspace_id": _int("Workspace ID, from list_workspaces."),
                "role_id": _int(
                    "Role ID in the workspace, from list_organization_roles."
                ),
                "inactive": _bool("Deactivate the user in this workspace."),
                "rate": _num("Hourly rate in this workspace.", minimum=0),
                "cost": _num("Hourly labor cost in this workspace.", minimum=0),
                "working_hours": _num(
                    "Expected daily working hours in this workspace.", minimum=0
                ),
                "view_edit_billable_rates": _bool("Can see and edit billable rates."),
                "view_edit_labor_costs": _bool("Can see and edit labor costs."),
            },
            "required": ["workspace_id"],
        },
    }


EXTENDED_CAPABILITIES = [
    # -- Reference data -------------------------------------------------------
    _cap(
        "list_countries",
        "List countries Toggl knows, with IDs for profile and billing fields",
    ),
    _cap(
        "list_country_subdivisions",
        "List states or regions of a country",
        {"country_id": _country_id_prop()},
        ("country_id",),
    ),
    _cap("list_currencies", "List currencies Toggl supports"),
    _cap("list_timezones", "List timezone names Toggl accepts"),
    _cap("list_timezone_offsets", "List timezones with their UTC offsets"),
    # -- Me (extended) --------------------------------------------------------
    _cap(
        "list_my_workspaces",
        "List the user's workspaces with roles and settings (tokens scrubbed)",
        {"since": _SINCE_PROP},
    ),
    _cap(
        "list_my_projects_paginated",
        "List the user's projects across workspaces with cursor paging",
        {
            "start_project_id": _int(
                "Resume after this project ID, from next_start_project_id.", minimum=1
            ),
            "since": _SINCE_PROP,
            "per_page": _int("Projects per page. Defaults to 201.", minimum=1),
        },
    ),
    _cap("list_my_timesheets", "List the user's own approval timesheets"),
    _cap(
        "list_my_track_reminders",
        "List tracking reminders that apply to the user across workspaces",
    ),
    _cap(
        "update_preferences",
        "Update the user's display and notification preferences. Destructive: changes account settings.",
        dict(_PREFERENCE_PROPS),
        destructive=True,
    ),
    _cap(
        "list_time_entry_sharing",
        "Show who each of the given time entries is shared with",
        {
            "time_entries": {
                "type": "array",
                "minItems": 1,
                "description": "Time entries to check, from list_time_entries.",
                "items": {
                    "type": "object",
                    "properties": {
                        "workspace_id": _int(
                            "Workspace ID of the entry, from list_workspaces."
                        ),
                        "time_entry_id": _int("Time entry ID, from list_time_entries."),
                    },
                    "required": ["workspace_id", "time_entry_id"],
                },
            }
        },
        ("time_entries",),
    ),
    _cap(
        "get_invitation",
        "Look up an organization invitation by its code (signup token scrubbed)",
        {"invitation_code": _INVITATION_CODE_PROP},
        ("invitation_code",),
    ),
    # -- Favorites ------------------------------------------------------------
    _cap(
        "list_favorites",
        "List saved time entry favorites, for one workspace or all",
        {
            "workspace_id": {
                **_workspace_id_prop(),
                "description": "Only favorites in this workspace, from list_workspaces.",
            },
            "since": _SINCE_PROP,
        },
    ),
    _cap(
        "create_favorite",
        "Save a time entry favorite. Destructive: adds a record.",
        _ws_props(**_favorite_body_props()),
        _WS,
        destructive=True,
    ),
    _cap(
        "update_favorite",
        "Edit a time entry favorite. Destructive: overwrites fields.",
        _ws_props(favorite_id=_favorite_id_prop(), **_favorite_body_props()),
        ("workspace_id", "favorite_id"),
        destructive=True,
    ),
    _cap(
        "delete_favorite",
        "Delete a time entry favorite. Destructive: permanent.",
        _ws_props(favorite_id=_favorite_id_prop()),
        ("workspace_id", "favorite_id"),
        destructive=True,
    ),
    _cap(
        "create_suggested_favorites",
        "Create three favorites from the user's recent entries. Destructive: adds records.",
        _ws_props(),
        _WS,
        destructive=True,
    ),
    # -- Organizations (extended) ---------------------------------------------
    _cap(
        "create_organization",
        "Create an organization with one workspace, owned by the user. Destructive: adds an organization.",
        {
            "name": _str("Organization name."),
            "workspace_name": _str("Name of the first workspace in the organization."),
        },
        ("name", "workspace_name"),
        destructive=True,
    ),
    _cap(
        "update_organization",
        "Rename an organization. Destructive: changes organization settings.",
        _org_props(name=_str("New organization name.")),
        ("organization_id", "name"),
        destructive=True,
    ),
    _cap(
        "accept_organization_invitation",
        "Accept an invitation to join an organization. Destructive: joins the organization.",
        {"invitation_code": _INVITATION_CODE_PROP},
        ("invitation_code",),
        destructive=True,
    ),
    _cap(
        "reject_organization_invitation",
        "Decline an invitation to join an organization. Destructive: discards the invitation.",
        {"invitation_code": _INVITATION_CODE_PROP},
        ("invitation_code",),
        destructive=True,
    ),
    _cap(
        "get_organization_owner",
        "Get the owner of an organization",
        _org_props(),
        _ORG,
    ),
    _cap(
        "list_organization_roles",
        "List roles available in an organization",
        _org_props(include_permissions=_bool("Include each role's permission list.")),
        _ORG,
    ),
    _cap(
        "list_audit_logs",
        "List audit log events for an organization in a time range. Enterprise plans.",
        _org_props(
            **{
                "from": _str(
                    "Start of the range as an RFC 3339 date-time, such as 2026-05-01T00:00:00Z.",
                    format="date-time",
                ),
                "to": _str(
                    "End of the range as an RFC 3339 date-time, such as 2026-05-31T23:59:59Z.",
                    format="date-time",
                ),
            },
            workspace_id={
                **_workspace_id_prop(),
                "description": "Only events in this workspace, from list_workspaces.",
            },
            entity_type=_str("Only events on this entity type, such as project."),
            entity_id=_int("Only events on this entity ID.", minimum=1),
            action=_str("Only events with this action, such as created or deleted."),
            user_id=_int(
                "Only events by this user ID, from list_organization_users.", minimum=1
            ),
            page_size=_int("Events per page.", minimum=1),
            page_number=_int("1-indexed page number.", minimum=1),
        ),
        ("organization_id", "from", "to"),
    ),
    _cap(
        "list_organization_groups",
        "List user groups in an organization with their members and workspaces",
        _org_props(
            name=_str("Only groups whose name contains this text."),
            workspace_id={
                **_workspace_id_prop(),
                "description": "Only groups assigned to this workspace, from list_workspaces.",
            },
        ),
        _ORG,
    ),
    _cap(
        "create_organization_group",
        "Create a user group in an organization. Destructive: adds a group.",
        _org_props(
            name=_str("Group name."),
            user_ids=_id_array("User IDs to add, from list_organization_users."),
            workspace_ids=_id_array("Workspace IDs to assign, from list_workspaces."),
        ),
        ("organization_id", "name"),
        destructive=True,
    ),
    _cap(
        "update_organization_group",
        "Replace a group's name, members and workspaces. Destructive: overwrites membership.",
        _org_props(
            group_id=_org_group_id_prop(),
            name=_str("Group name."),
            user_ids=_id_array(
                "Full list of member user IDs, from list_organization_users."
            ),
            workspace_ids=_id_array(
                "Full list of workspace IDs, from list_workspaces."
            ),
        ),
        ("organization_id", "group_id", "name"),
        destructive=True,
    ),
    _cap(
        "bulk_update_organization_group",
        "Add or remove group members or workspaces with JSON Patch. Destructive: changes membership.",
        _org_props(
            group_id=_org_group_id_prop(),
            operations=_group_patch_operations_prop(),
        ),
        ("organization_id", "group_id", "operations"),
        destructive=True,
    ),
    _cap(
        "delete_organization_group",
        "Delete a user group. Destructive: permanent.",
        _org_props(group_id=_org_group_id_prop()),
        ("organization_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "create_organization_invitation",
        "Invite people to an organization by email. Destructive: sends invitation emails.",
        _org_props(
            emails={
                "type": "array",
                "minItems": 1,
                "items": {"type": "string", "format": "email"},
                "description": "Email addresses to invite.",
            },
            workspaces={
                "type": "array",
                "description": "Workspaces to add the invitees to.",
                "items": {
                    "type": "object",
                    "properties": {
                        "workspace_id": _int("Workspace ID, from list_workspaces."),
                        "admin": _bool("Make the invitees workspace admins."),
                        "role_id": _int(
                            "Role ID in the workspace, from list_organization_roles."
                        ),
                    },
                    "required": ["workspace_id"],
                },
            },
            group_ids=_id_array(
                "Group IDs to add the invitees to, from list_organization_groups."
            ),
            skip_email=_bool("Create the invitation without sending an email."),
        ),
        ("organization_id", "emails"),
        destructive=True,
    ),
    _cap(
        "resend_organization_invitation",
        "Resend an organization invitation email. Destructive: sends an email.",
        _org_props(
            invitation_id=_int("Invitation ID, from list_organization_users_detailed.")
        ),
        ("organization_id", "invitation_id"),
        destructive=True,
    ),
    _cap(
        "list_organization_users_detailed",
        "List organization users with groups, workspaces and invite state",
        _org_props(
            filter=_str("Only users whose name or email contains this text."),
            active_status={
                "type": "array",
                "items": {"type": "string", "enum": ["active", "inactive", "invited"]},
                "description": "Only users in these states. Defaults to all.",
            },
            only_admins=_bool("Only organization admins."),
            group_ids=_id_array(
                "Only members of these group IDs, from list_organization_groups."
            ),
            workspace_ids=_id_array(
                "Only members of these workspace IDs, from list_workspaces."
            ),
            page=_PAGE_PROP,
            per_page=_PER_PAGE_PROP,
            sort_dir={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort by name ascending or descending.",
            },
        ),
        _ORG,
    ),
    _cap(
        "update_organization_user",
        "Change a user's details, role, groups or workspaces in an organization. Destructive: changes access.",
        _org_props(
            organization_user_id=_org_user_id_prop(),
            email=_str("New email address.", format="email"),
            name=_str("New display name."),
            inactive=_bool("Deactivate (true) or reactivate (false) the user."),
            organization_admin=_bool("Make the user an organization admin."),
            role_id=_role_id_prop(),
            group_ids=_id_array(
                "Full list of group IDs, from list_organization_groups."
            ),
            workspaces=_org_user_workspaces_prop(),
        ),
        ("organization_id", "organization_user_id"),
        destructive=True,
    ),
    _cap(
        "remove_organization_users",
        "Remove users from an organization. Destructive: revokes their access.",
        _org_props(
            organization_user_ids={
                **_id_array(
                    "Organization user IDs to remove, from list_organization_users."
                ),
                "minItems": 1,
            }
        ),
        ("organization_id", "organization_user_ids"),
        destructive=True,
    ),
    _cap(
        "create_workspace",
        "Create a workspace in an organization (tokens scrubbed). Destructive: adds a workspace.",
        _org_props(**_workspace_settings_props()),
        ("organization_id", "name"),
        destructive=True,
    ),
    _cap(
        "get_organization_workspace_statistics",
        "Get admins, member counts and group counts for every workspace in an organization",
        _org_props(),
        _ORG,
    ),
    _cap(
        "list_organization_workspace_groups",
        "List user groups assigned to a workspace",
        _org_props(workspace_id=_workspace_id_prop()),
        ("organization_id", "workspace_id"),
    ),
    _cap(
        "list_organization_workspace_users",
        "List users in a workspace directly or through groups",
        _org_props(
            workspace_id=_workspace_id_prop(),
            name=_str("Only users whose name matches this text."),
            search=_str("Only users whose name or email matches this text."),
            custom_rates=_bool(
                "Only users with (true) or without (false) a custom rate."
            ),
            active=_bool("Only active users."),
            page=_PAGE_PROP,
            per_page=_PER_PAGE_PROP,
        ),
        ("organization_id", "workspace_id"),
    ),
    _cap(
        "remove_organization_workspace_users",
        "Remove users from a workspace. Destructive: revokes their access.",
        _org_props(
            workspace_id=_workspace_id_prop(),
            workspace_user_ids={
                **_id_array(
                    "Workspace membership IDs to remove, from list_workspace_memberships."
                ),
                "minItems": 1,
            },
        ),
        ("organization_id", "workspace_id", "workspace_user_ids"),
        destructive=True,
    ),
    # -- Workspace settings ---------------------------------------------------
    _cap(
        "update_workspace",
        "Update workspace name, defaults and admin rules (tokens scrubbed). Destructive: changes settings.",
        _ws_props(**_workspace_settings_props()),
        _WS,
        destructive=True,
    ),
    _cap(
        "get_workspace_preferences",
        "Get feature switches for a workspace",
        _ws_props(),
        _WS,
    ),
    _cap(
        "update_workspace_preferences",
        "Turn workspace features such as approvals and expenses on or off. Destructive: changes settings.",
        _ws_props(
            disable_approvals=_bool("Hide the approvals feature."),
            disable_expenses=_bool("Hide the expenses feature."),
            disable_timesheet_view=_bool("Hide the timesheet view."),
            hide_start_end_times=_bool(
                "Track durations only, without start and end times."
            ),
            calendar_suggestion_start_date=_date(
                "Earliest date used for calendar suggestions in YYYY-MM-DD form."
            ),
        ),
        _WS,
        destructive=True,
    ),
    _cap(
        "get_workspace_statistics",
        "Get a workspace's admins, member count and group count",
        _ws_props(),
        _WS,
    ),
    _cap(
        "list_workspace_currencies",
        "List currencies used in a workspace",
        _ws_props(),
        _WS,
    ),
    _cap(
        "get_time_entry_constraints",
        "Get the fields a workspace requires on every time entry",
        _ws_props(),
        _WS,
    ),
    _cap(
        "update_time_entry_constraints",
        "Set the fields a workspace requires on every time entry. Destructive: changes settings.",
        _ws_props(**_CONSTRAINT_PROPS),
        _WS,
        destructive=True,
    ),
    _cap("list_expenses", "List work expenses in a workspace", _ws_props(), _WS),
    _cap(
        "get_dashboard_all_activity",
        "Get the latest activity of every workspace member",
        _ws_props(since=_SINCE_PROP),
        _WS,
    ),
    _cap(
        "get_dashboard_most_active",
        "Get the workspace members who tracked the most time",
        _ws_props(since=_SINCE_PROP),
        _WS,
    ),
    _cap(
        "get_dashboard_top_activity",
        "Get the longest recent activities in a workspace",
        _ws_props(since=_SINCE_PROP),
        _WS,
    ),
    # -- Workspace users and groups -------------------------------------------
    _cap(
        "list_workspace_users_by_ids",
        "Get basic details for specific workspace users",
        _ws_props(
            user_ids={
                **_id_array("User IDs to look up, from list_workspace_users."),
                "minItems": 1,
            }
        ),
        ("workspace_id", "user_ids"),
    ),
    _cap(
        "list_workspace_memberships",
        "List workspace memberships with roles, rates and working hours",
        _ws_props(include_indirect=_bool("Include users who belong through a group.")),
        _WS,
    ),
    _cap(
        "update_workspace_membership",
        "Change a member's role, rates or status in a workspace. Destructive: changes access and rates.",
        _ws_props(workspace_user_id=_workspace_user_id_prop(), **_WORKSPACE_USER_PROPS),
        ("workspace_id", "workspace_user_id"),
        destructive=True,
    ),
    _cap(
        "remove_workspace_membership",
        "Remove a member from a workspace. Destructive: revokes their access.",
        _ws_props(workspace_user_id=_workspace_user_id_prop()),
        ("workspace_id", "workspace_user_id"),
        destructive=True,
    ),
    _cap(
        "create_group",
        "Create a user group in a workspace. Destructive: adds a group.",
        _ws_props(name=_str("Group name.")),
        ("workspace_id", "name"),
        destructive=True,
    ),
    _cap(
        "update_group",
        "Rename a workspace user group. Destructive: overwrites the name.",
        _ws_props(
            group_id=_int("Group ID, from list_organization_workspace_groups."),
            name=_str("New group name."),
        ),
        ("workspace_id", "group_id", "name"),
        destructive=True,
    ),
    _cap(
        "delete_group",
        "Delete a workspace user group. Destructive: permanent.",
        _ws_props(group_id=_int("Group ID, from list_organization_workspace_groups.")),
        ("workspace_id", "group_id"),
        destructive=True,
    ),
    # -- Projects (extended) --------------------------------------------------
    _cap(
        "get_projects_billable_amounts",
        "Get billable amounts for specific projects",
        _ws_props(
            project_ids={**_id_array("Project IDs, from list_projects."), "minItems": 1}
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "get_projects_task_count",
        "Count tasks in specific projects",
        _ws_props(
            project_ids={**_id_array("Project IDs, from list_projects."), "minItems": 1}
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "get_projects_user_count",
        "Count members of specific projects",
        _ws_props(
            project_ids={**_id_array("Project IDs, from list_projects."), "minItems": 1}
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "list_project_templates",
        "List project templates in a workspace",
        _ws_props(),
        _WS,
    ),
    _cap(
        "bulk_update_projects",
        "Edit up to 100 projects at once with JSON Patch. Destructive: changes many records.",
        _ws_props(
            project_ids={
                **_id_array("Project IDs to edit, from list_projects."),
                "minItems": 1,
                "maxItems": 100,
            },
            operations=_patch_operations_prop(
                "Patch operations on project fields such as /active, /color or /client_id.",
                PROJECT_PATCH_PATHS,
            ),
        ),
        ("workspace_id", "project_ids", "operations"),
        destructive=True,
    ),
    _cap(
        "list_project_periods",
        "List recurring periods of a recurring project",
        _ws_props(
            project_id=_project_id_prop(),
            start_date=_date("Earliest period date in YYYY-MM-DD form."),
            end_date=_date("Latest period date in YYYY-MM-DD form."),
        ),
        ("workspace_id", "project_id"),
    ),
    _cap(
        "get_project_statistics",
        "Get the first and last time entry dates of a project",
        _ws_props(project_id=_project_id_prop()),
        ("workspace_id", "project_id"),
    ),
    _cap(
        "bulk_update_tasks",
        "Edit up to 100 tasks of a project with JSON Patch. Destructive: changes many records.",
        _ws_props(
            project_id=_project_id_prop(),
            task_ids={
                **_id_array("Task IDs to edit, from list_project_tasks."),
                "minItems": 1,
                "maxItems": 100,
            },
            operations=_patch_operations_prop(
                "Patch operations on /active, /name, /estimated_seconds, /user_id.",
                TASK_PATCH_PATHS,
            ),
        ),
        ("workspace_id", "project_id", "task_ids", "operations"),
        destructive=True,
    ),
    _cap(
        "list_project_users_paginated",
        "List members of specific projects, page by page",
        _ws_props(
            project_ids={
                **_id_array("Project IDs, from list_projects."),
                "minItems": 1,
            },
            show_inactive=_bool("Include inactive members."),
            users_per_project=_int("Maximum members returned per project.", minimum=1),
            page=_PAGE_PROP,
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "list_project_groups",
        "List user groups attached to specific projects",
        _ws_props(
            project_ids={**_id_array("Project IDs, from list_projects."), "minItems": 1}
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "add_project_group",
        "Give a user group access to a project. Destructive: grants access.",
        _ws_props(
            project_id=_project_id_prop(),
            group_id=_int("Group ID, from list_organization_workspace_groups."),
        ),
        ("workspace_id", "project_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "remove_project_group",
        "Remove a user group from a project. Destructive: revokes access.",
        _ws_props(
            project_group_id=_int("Project group link ID, from list_project_groups.")
        ),
        ("workspace_id", "project_group_id"),
        destructive=True,
    ),
    # -- Clients and tasks (bulk) ---------------------------------------------
    _cap(
        "list_clients_by_ids",
        "Get specific clients by ID",
        _ws_props(
            client_ids={**_id_array("Client IDs, from list_clients."), "minItems": 1}
        ),
        ("workspace_id", "client_ids"),
    ),
    _cap(
        "bulk_archive_clients",
        "Archive several clients and their projects. Paid plans. Destructive: archives records.",
        _ws_props(
            client_ids={
                **_id_array("Client IDs to archive, from list_clients."),
                "minItems": 1,
            }
        ),
        ("workspace_id", "client_ids"),
        destructive=True,
    ),
    _cap(
        "bulk_delete_clients",
        "Delete several clients. Destructive: permanent.",
        _ws_props(
            client_ids={
                **_id_array("Client IDs to delete, from list_clients."),
                "minItems": 1,
            }
        ),
        ("workspace_id", "client_ids"),
        destructive=True,
    ),
    _cap(
        "list_basic_tasks",
        "Search tasks across a workspace with project and client filters",
        _ws_props(
            search=_str("Only tasks whose name matches this text."),
            active={
                "type": "string",
                "enum": ["true", "false", "both"],
                "description": "Open tasks, done tasks or both. Defaults to open.",
            },
            project_id=_project_id_prop(),
            project_ids=_id_array(
                "Only tasks in these project IDs, from list_projects."
            ),
            task_ids=_id_array("Only these task IDs, from list_tasks."),
            client_ids=_id_array("Only tasks of these client IDs, from list_clients."),
            only_me=_bool(
                "Only tasks in projects assigned to the user. Defaults to true."
            ),
            project_status={
                "type": "string",
                "enum": ["active", "archived", "both"],
                "description": "Status of the parent project. Defaults to active.",
            },
            sort_field={
                "type": "string",
                "enum": ["name", "created_at"],
                "description": "Field to sort by. Defaults to name.",
            },
            sort_order={
                "type": "string",
                "enum": ["ASC", "DESC"],
                "description": "Sort direction. Defaults to ASC.",
            },
            page=_PAGE_PROP,
            per_page=_PER_PAGE_PROP,
        ),
        _WS,
    ),
    _cap(
        "list_tasks_by_ids",
        "Get tasks for specific projects or task IDs",
        _ws_props(
            project_ids=_id_array("Project IDs, from list_projects."),
            task_ids=_id_array("Task IDs, from list_tasks."),
            search=_str("Only tasks whose name matches this text."),
            page=_PAGE_PROP,
            per_page=_PER_PAGE_PROP,
        ),
        _WS,
    ),
    # -- Rates ----------------------------------------------------------------
    _cap(
        "create_rate",
        "Set a billable rate or labor cost on a workspace, member, project or task. Destructive: sets rates.",
        _ws_props(
            level={
                "type": "string",
                "enum": [
                    "workspace",
                    "workspace_user",
                    "project",
                    "project_user",
                    "task",
                ],
                "description": "What the rate applies to.",
            },
            level_id=_int(
                "ID of the workspace, membership, project, project member or task."
            ),
            amount=_num("Hourly amount. Must be greater than 0.", exclusiveMinimum=0),
            type={
                "type": "string",
                "enum": ["billable_rates", "labor_rates"],
                "description": "Billable rate or labor cost.",
            },
            mode={
                **_RATE_CHANGE_MODE,
                "description": "Which existing time the rate applies to. Needed if start is unset.",
            },
            start=_str(
                "When the rate starts as an ISO 8601 date-time. Needed if mode is unset.",
                format="date-time",
            ),
        ),
        ("workspace_id", "level", "level_id", "amount", "type"),
        destructive=True,
    ),
    _cap(
        "list_rates",
        "List rate history for a workspace, project, task or user",
        _ws_props(
            level={
                "type": "string",
                "enum": ["workspace", "project", "task", "user"],
                "description": "What the rates apply to.",
            },
            level_id=_int("ID of the workspace, project, task or user."),
            type={
                "type": "string",
                "enum": ["billable_rates", "labor_costs"],
                "description": "Billable rates or labor costs. Defaults to billable_rates.",
            },
        ),
        ("workspace_id", "level", "level_id"),
    ),
    # -- Alerts ---------------------------------------------------------------
    _cap("list_alerts", "List project budget alerts in a workspace", _ws_props(), _WS),
    _cap(
        "create_alert",
        "Create a project budget alert. Destructive: adds an alert that emails people.",
        _alert_props(),
        ("workspace_id", "project_id", "source_kind", "threshold_type", "thresholds"),
        destructive=True,
    ),
    _cap(
        "update_alert",
        "Replace a project budget alert. Destructive: overwrites the alert.",
        {**_alert_props(), "alert_id": _alert_id_prop()},
        (
            "workspace_id",
            "alert_id",
            "project_id",
            "source_kind",
            "threshold_type",
            "thresholds",
        ),
        destructive=True,
    ),
    _cap(
        "delete_alert",
        "Delete a project budget alert. Destructive: permanent.",
        _ws_props(alert_id=_alert_id_prop()),
        ("workspace_id", "alert_id"),
        destructive=True,
    ),
    _cap(
        "list_alert_deliveries",
        "List when a project alert fired, oldest first, up to 151 per page",
        _ws_props(
            alert_id=_alert_id_prop(),
            after_id=_int(
                "Only deliveries after this ID, from next_after_id.", minimum=0
            ),
        ),
        ("workspace_id", "alert_id"),
    ),
    # -- Goals ----------------------------------------------------------------
    _cap(
        "list_goals",
        "List time tracking goals in a workspace",
        _ws_props(
            team_goals=_bool("List team goals instead of the user's own."),
            active=_bool("Only active (true) or archived (false) goals."),
            page=_PAGE_PROP,
            per_page=_int(
                "Goals per page. Defaults to 20, at most 100.", minimum=1, maximum=100
            ),
        ),
        _WS,
    ),
    _cap(
        "get_goal",
        "Get one goal",
        _ws_props(goal_id=_goal_id_prop()),
        ("workspace_id", "goal_id"),
    ),
    _cap(
        "create_goal",
        "Create a time tracking goal. Destructive: adds a goal.",
        _ws_props(
            **_GOAL_UPDATE_PROPS,
            recurrence=_str("How often the goal repeats, as returned by list_goals."),
            start_date=_date("First day of the goal in YYYY-MM-DD form."),
            billable=_bool("Only count billable time."),
            project_ids=_id_array(
                "Only count time on these project IDs, from list_projects."
            ),
            task_ids=_id_array("Only count time on these task IDs, from list_tasks."),
            tag_ids=_id_array("Only count time with these tag IDs, from list_tags."),
            user_id=_user_id_prop("User the goal is for, from list_workspace_users."),
        ),
        ("workspace_id", "name", "target_seconds"),
        destructive=True,
    ),
    _cap(
        "update_goal",
        "Edit a goal's name, target, end date or active flag. Destructive: overwrites fields.",
        _ws_props(
            goal_id=_goal_id_prop(),
            **_GOAL_UPDATE_PROPS,
            active=_bool("Use false to archive the goal."),
        ),
        ("workspace_id", "goal_id"),
        destructive=True,
    ),
    _cap(
        "delete_goal",
        "Delete a goal the user created. Destructive: permanent.",
        _ws_props(goal_id=_goal_id_prop()),
        ("workspace_id", "goal_id"),
        destructive=True,
    ),
    # -- Track reminders ------------------------------------------------------
    _cap(
        "list_track_reminders",
        "List tracking reminders in a workspace",
        _ws_props(),
        _WS,
    ),
    _cap(
        "create_track_reminder",
        "Remind people who track too little time. Destructive: adds a reminder that sends messages.",
        _ws_props(**_REMINDER_PROPS),
        ("workspace_id", "frequency", "threshold"),
        destructive=True,
    ),
    _cap(
        "update_track_reminder",
        "Replace a tracking reminder. Destructive: overwrites the reminder.",
        _ws_props(reminder_id=_reminder_id_prop(), **_REMINDER_PROPS),
        ("workspace_id", "reminder_id", "frequency", "threshold"),
        destructive=True,
    ),
    _cap(
        "delete_track_reminder",
        "Delete a tracking reminder. Destructive: permanent.",
        _ws_props(reminder_id=_reminder_id_prop()),
        ("workspace_id", "reminder_id"),
        destructive=True,
    ),
    # -- Time entry invitations -----------------------------------------------
    _cap(
        "list_time_entry_invitations",
        "List time entries other members shared with the user",
        _ws_props(),
        _WS,
    ),
    _cap(
        "respond_time_entry_invitation",
        "Accept or reject a shared time entry. Destructive: accepting copies it to your timeline.",
        _ws_props(
            time_entry_invitation_id=_te_invitation_id_prop(),
            action={
                "type": "string",
                "enum": ["accept", "reject"],
                "description": "Accept or reject the shared entry.",
            },
        ),
        ("workspace_id", "time_entry_invitation_id", "action"),
        destructive=True,
    ),
    # -- Timesheets -----------------------------------------------------------
    _cap(
        "list_timesheet_setups",
        "List approval timesheet setups in a workspace",
        _ws_props(
            member_ids=_id_array("Only setups for these member user IDs."),
            approver_ids=_id_array("Only setups with these approver user IDs."),
            sort_field=_str("Field to sort by. Defaults to start_date."),
            sort_order={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort ascending (asc) or descending (desc).",
            },
        ),
        _WS,
    ),
    _cap(
        "create_timesheet_setup",
        "Set up approval timesheets for members. Destructive: adds setups that send reminders.",
        _ws_props(
            member_ids={
                **_id_array("Member user IDs, from list_workspace_users."),
                "minItems": 1,
            },
            periodicity=_str("Timesheet period such as weekly or monthly."),
            start_date=_date("First timesheet start date in YYYY-MM-DD form."),
            **_TIMESHEET_SETUP_COMMON_PROPS,
        ),
        ("workspace_id", "member_ids", "periodicity", "start_date"),
        destructive=True,
    ),
    _cap(
        "update_timesheet_setup",
        "Change approvers, reminders or end date of a timesheet setup. Destructive: overwrites fields.",
        _ws_props(
            setup_id=_setup_id_prop(),
            end_date=_date("Last timesheet date in YYYY-MM-DD form."),
            **_TIMESHEET_SETUP_COMMON_PROPS,
        ),
        ("workspace_id", "setup_id"),
        destructive=True,
    ),
    _cap(
        "delete_timesheet_setup",
        "Delete a timesheet setup. Destructive: permanent.",
        _ws_props(setup_id=_setup_id_prop()),
        ("workspace_id", "setup_id"),
        destructive=True,
    ),
    _cap(
        "list_timesheets",
        "List approval timesheets in a workspace",
        _ws_props(
            member_ids=_id_array("Only timesheets of these member user IDs."),
            approver_ids=_id_array("Only timesheets with these approver user IDs."),
            timesheet_setup_ids=_id_array(
                "Only these setup IDs, from list_timesheet_setups."
            ),
            statuses={
                "type": "array",
                "items": {"type": "string"},
                "description": "Only timesheets in these statuses, such as submitted.",
            },
            before=_date("Only timesheets starting before this YYYY-MM-DD date."),
            after=_date("Only timesheets starting after this YYYY-MM-DD date."),
            page=_PAGE_PROP,
            per_page=_int(
                "Timesheets per page. Defaults to 20.", minimum=1, maximum=1000
            ),
            sort_field=_str("Field to sort by. Defaults to start_date."),
            sort_order={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort ascending (asc) or descending (desc).",
            },
        ),
        _WS,
    ),
    _cap(
        "update_timesheet",
        "Approve, reject or reopen one timesheet. Destructive: changes approval state.",
        _ws_props(
            setup_id=_setup_id_prop(),
            start_date=_date(
                "Timesheet start date in YYYY-MM-DD form, from list_timesheets."
            ),
            **_TIMESHEET_STATUS_PROPS,
        ),
        ("workspace_id", "setup_id", "start_date"),
        destructive=True,
    ),
    _cap(
        "bulk_update_timesheets",
        "Approve, reject or reopen several timesheets. Destructive: changes approval state.",
        _ws_props(
            timesheets={
                "type": "array",
                "minItems": 1,
                "description": "Timesheets to change, from list_timesheets.",
                "items": {
                    "type": "object",
                    "properties": {**_TIMESHEET_REF_ITEM, **_TIMESHEET_STATUS_PROPS},
                    "required": ["timesheet_setup_id", "start_date"],
                },
            }
        ),
        ("workspace_id", "timesheets"),
        destructive=True,
    ),
    _cap(
        "get_timesheet_hours",
        "Get expected and tracked hours for several timesheets",
        _ws_props(
            timesheets={
                "type": "array",
                "minItems": 1,
                "description": "Timesheets to measure, from list_timesheets.",
                "items": {
                    "type": "object",
                    "properties": dict(_TIMESHEET_REF_ITEM),
                    "required": ["timesheet_setup_id", "start_date"],
                },
            }
        ),
        ("workspace_id", "timesheets"),
    ),
    _cap(
        "get_timesheet_history",
        "Get the change history of a timesheet",
        _ws_props(
            setup_id=_setup_id_prop(),
            start_date=_date(
                "Timesheet start date in YYYY-MM-DD form, from list_timesheets."
            ),
        ),
        ("workspace_id", "setup_id", "start_date"),
    ),
    _cap(
        "list_timesheet_time_entries",
        "List the time entries inside a timesheet period",
        _ws_props(
            setup_id=_setup_id_prop(),
            start_date=_date(
                "Timesheet start date in YYYY-MM-DD form, from list_timesheets."
            ),
        ),
        ("workspace_id", "setup_id", "start_date"),
    ),
    # -- Saved and scheduled reports ------------------------------------------
    _cap(
        "list_saved_reports",
        "List saved reports in a workspace",
        _ws_props(
            name=_str("Only reports whose name matches this text."),
            public=_bool("Only public (true) or private (false) reports."),
            fixed_dates=_bool(
                "Only reports with fixed (true) or rolling (false) dates."
            ),
            scheduled=_bool("Only reports that are (true) or are not (false) emailed."),
            page=_PAGE_PROP,
            per_page=_PER_PAGE_PROP,
            sort_field=_str("Field to sort by, such as name."),
            sort_direction={
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "Sort ascending (asc) or descending (desc).",
            },
        ),
        _WS,
    ),
    _cap(
        "get_saved_report",
        "Get one saved report",
        _ws_props(report_id=_saved_report_id_prop()),
        ("workspace_id", "report_id"),
    ),
    _cap(
        "create_saved_report",
        "Save report filters under a name. Destructive: adds a report, public ones get a share link.",
        _ws_props(**_SAVED_REPORT_PROPS),
        ("workspace_id", "name", "params"),
        destructive=True,
    ),
    _cap(
        "update_saved_report",
        "Edit a saved report. Destructive: overwrites fields and can change its share link.",
        _ws_props(
            report_id=_saved_report_id_prop(),
            **_SAVED_REPORT_PROPS,
            regenerate_token=_bool("Issue a new share link and disable the old one."),
        ),
        ("workspace_id", "report_id"),
        destructive=True,
    ),
    _cap(
        "bulk_update_saved_reports",
        "Edit several saved reports. Destructive: overwrites fields.",
        _ws_props(
            reports={
                "type": "array",
                "minItems": 1,
                "description": "Reports to edit, from list_saved_reports.",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": _int("Saved report ID, from list_saved_reports."),
                        **_SAVED_REPORT_PROPS,
                        "regenerate_token": _bool("Issue a new share link."),
                    },
                    "required": ["id"],
                },
            }
        ),
        ("workspace_id", "reports"),
        destructive=True,
    ),
    _cap(
        "delete_saved_report",
        "Delete a saved report. Destructive: permanent and breaks its share link.",
        _ws_props(report_id=_saved_report_id_prop()),
        ("workspace_id", "report_id"),
        destructive=True,
    ),
    _cap(
        "bulk_delete_saved_reports",
        "Delete several saved reports. Destructive: permanent.",
        _ws_props(
            report_ids={
                **_id_array("Saved report IDs, from list_saved_reports."),
                "minItems": 1,
            }
        ),
        ("workspace_id", "report_ids"),
        destructive=True,
    ),
    _cap(
        "list_scheduled_reports",
        "List saved reports that are emailed on a schedule",
        _ws_props(),
        _WS,
    ),
    _cap(
        "create_scheduled_report",
        "Email a saved report on a schedule. Destructive: sends recurring emails.",
        _ws_props(
            report_id=_saved_report_id_prop(),
            frequency=_int(
                "Delivery frequency code, as returned by list_scheduled_reports."
            ),
            user_ids=_id_array("User IDs to email, from list_workspace_users."),
            group_ids=_id_array(
                "Group IDs to email, from list_organization_workspace_groups."
            ),
        ),
        ("workspace_id", "report_id", "frequency"),
        destructive=True,
    ),
    _cap(
        "delete_scheduled_report",
        "Stop emailing a scheduled report. Destructive: permanent.",
        _ws_props(scheduled_report_id=_scheduled_report_id_prop()),
        ("workspace_id", "scheduled_report_id"),
        destructive=True,
    ),
    # -- Reports (v3, extended) -----------------------------------------------
    _cap(
        "get_comparative_report",
        "Compare tracked time across periods as a graph",
        {
            **{
                k: v
                for k, v in _report_filter_props().items()
                if k
                in (
                    "workspace_id",
                    "start_date",
                    "end_date",
                    "user_ids",
                    "project_ids",
                    "client_ids",
                    "tag_ids",
                    "task_ids",
                    "group_ids",
                    "billable",
                    "rounding",
                    "rounding_minutes",
                )
            },
            "resolution": _RESOLUTION_PROP,
        },
        _WS,
    ),
    _cap(
        "get_client_trends",
        "Get tracked time trends per client",
        _trends_props("client_ids", "Only these client IDs, from list_clients."),
        _WS,
    ),
    _cap(
        "get_project_trends",
        "Get tracked time trends per project",
        _trends_props("project_ids", "Only these project IDs, from list_projects."),
        _WS,
    ),
    _cap(
        "get_user_trends",
        "Get tracked time trends per user",
        _trends_props("user_ids", "Only these user IDs, from list_workspace_users."),
        _WS,
    ),
    _cap(
        "get_project_trends_insights",
        "Compare project time with a previous period (Insights API)",
        _ws_props(
            **_date_range_props(),
            previous_period_start=_date(
                "Start of the comparison period in YYYY-MM-DD form."
            ),
            project_ids=_id_array("Only these project IDs, from list_projects."),
            **_rounding_props(),
        ),
        _WS,
    ),
    _cap(
        "get_profitability_report",
        "Get revenue, labor cost and profit per project",
        _ws_props(
            currency=_CURRENCY_PROP,
            **_date_range_props(),
            resolution=_RESOLUTION_PROP,
            client_ids=_id_array(
                "Only projects of these client IDs, from list_clients."
            ),
            project_ids=_id_array("Only these project IDs, from list_projects."),
            **_rounding_props(),
        ),
        ("workspace_id", "currency"),
    ),
    _cap(
        "get_projects_summary_report",
        "Get tracked and billable seconds per project and user",
        _ws_props(**_date_range_props()),
        _WS,
    ),
    _cap(
        "get_shared_report",
        "Load a saved report by its share token",
        {
            "report_token": _str(
                "Share token of the saved report, from list_saved_reports."
            ),
            **{
                k: v
                for k, v in _report_filter_props().items()
                if k != "workspace_id"
                and k
                not in (
                    "time_entry_ids",
                    "min_duration_seconds",
                    "max_duration_seconds",
                )
            },
            "first_timestamp": _int("Paging cursor for detailed and summary reports."),
            "grouped": _bool("Group similar entries. Detailed reports only."),
            "grouping": _str(
                "Group by projects, clients or users. Summary reports only."
            ),
            "sub_grouping": _str("Second-level grouping. Summary reports only."),
        },
        ("report_token",),
    ),
    _cap(
        "list_report_clients",
        "List client IDs and names for report filters",
        _client_filter_props(),
        _WS,
    ),
    _cap(
        "search_report_clients",
        "Search clients with full details for reports",
        _client_filter_props(),
        _WS,
    ),
    _cap(
        "list_report_projects",
        "List projects for report filters",
        _project_filter_props(),
        _WS,
    ),
    _cap(
        "search_report_projects",
        "Search projects with full details for reports",
        _project_filter_props(),
        _WS,
    ),
    _cap(
        "list_report_users",
        "List user IDs and names for report filters",
        _user_filter_props(),
        _WS,
    ),
    _cap(
        "search_report_users",
        "Search users with email and status for reports",
        _user_filter_props(),
        _WS,
    ),
    _cap(
        "list_report_tasks",
        "List tasks for report filters",
        _task_filter_props(),
        _WS,
    ),
    _cap(
        "search_report_tasks",
        "Search tasks with full details for reports",
        _task_filter_props(),
        _WS,
    ),
    _cap(
        "list_report_project_groups",
        "List user groups linked to projects for report filters",
        _ws_props(
            project_ids=_id_array(
                "Projects to check, from list_projects. Needed if no group_ids."
            ),
            group_ids=_id_array("Groups to check. Needed if no project_ids."),
            start_id=_START_CURSOR_PROP,
        ),
        _WS,
    ),
    _cap(
        "list_report_project_users",
        "List project members with rates for report filters",
        _ws_props(
            project_ids=_id_array("Only these project IDs, from list_projects."),
            client_ids=_id_array(
                "Only projects of these client IDs, from list_clients."
            ),
            start_id=_START_CURSOR_PROP,
        ),
        _WS,
    ),
    _cap(
        "get_report_project_statuses",
        "Get tracked, billable and estimated time for specific projects",
        _ws_props(
            project_ids={
                **_id_array("Project IDs, from list_projects."),
                "minItems": 1,
            },
            active=_bool("Only active (true) or archived (false) projects."),
        ),
        ("workspace_id", "project_ids"),
    ),
    _cap(
        "get_report_task_statuses",
        "Get tracked, billable and estimated time for specific tasks",
        _ws_props(task_ids={**_id_array("Task IDs, from list_tasks."), "minItems": 1}),
        ("workspace_id", "task_ids"),
    ),
    # -- Webhooks (extended) --------------------------------------------------
    _cap(
        "validate_webhook_subscription",
        "Confirm a webhook with the code Toggl sent to its URL. Destructive: starts event delivery.",
        _ws_props(
            subscription_id=_subscription_id_prop(),
            validation_code=_str(
                "Validation code from the event Toggl posted to the callback URL."
            ),
        ),
        ("workspace_id", "subscription_id", "validation_code"),
        destructive=True,
    ),
]

CAPABILITIES.extend(EXTENDED_CAPABILITIES)
