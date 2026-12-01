"""OpsGenie capability declarations.

Scopes mirror OpsGenie API key access rights: read, create (create and
update), delete, and configuration.
"""

CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "opsgenie.get_account",
        "provider": "opsgenie",
        "description": "Get the authenticated OpsGenie account info (GET /v2/account)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    # --- Alerts ---
    {
        "capability_id": "opsgenie.alerts.list",
        "provider": "opsgenie",
        "description": "List alerts with optional filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "OpsGenie search query (e.g. 'status=open')",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "sort": {
                    "type": "string",
                    "enum": ["createdAt", "updatedAt", "tinyId"],
                    "default": "createdAt",
                },
                "order": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
            },
        },
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Read alerts, incidents and configuration",
                "capabilities": [
                    "opsgenie.alerts.list",
                    "opsgenie.alerts.get",
                    "opsgenie.incidents.list",
                    "opsgenie.incidents.get",
                    "opsgenie.schedules.list",
                    "opsgenie.schedules.get_on_call",
                    "opsgenie.heartbeats.list",
                    "opsgenie.heartbeats.get",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "opsgenie.alerts.get",
        "provider": "opsgenie",
        "description": "Get details of a specific alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {"type": "string", "description": "Alert ID or alias"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.alerts.create",
        "provider": "opsgenie",
        "description": "Create a new alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Alert message (max 130 chars)",
                },
                "description": {
                    "type": "string",
                    "description": "Detailed alert description (max 15000 chars)",
                },
                "priority": {
                    "type": "string",
                    "enum": ["P1", "P2", "P3", "P4", "P5"],
                    "default": "P3",
                },
                "responders": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Teams, users, escalations, or schedules to notify",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alert tags",
                },
                "alias": {
                    "type": "string",
                    "description": "Client-defined alert identifier for deduplication",
                },
                "source": {"type": "string", "description": "Source of the alert"},
                "note": {
                    "type": "string",
                    "description": "Additional note for the alert",
                },
            },
            "required": ["message"],
        },
        "required_scopes": ["create"],
        "scope_options": [
            {
                "scope": "create",
                "label": "Create and update alerts and incidents",
                "capabilities": [
                    "opsgenie.alerts.create",
                    "opsgenie.alerts.acknowledge",
                    "opsgenie.alerts.close",
                    "opsgenie.alerts.add_note",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "opsgenie.alerts.acknowledge",
        "provider": "opsgenie",
        "description": "Acknowledge an alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {"type": "string", "description": "Alert ID or alias"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "note": {
                    "type": "string",
                    "description": "Note to add when acknowledging",
                },
                "user": {
                    "type": "string",
                    "description": "Display name of the user acknowledging",
                },
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.alerts.close",
        "provider": "opsgenie",
        "description": "Close an alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {"type": "string", "description": "Alert ID or alias"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "note": {"type": "string", "description": "Note to add when closing"},
                "user": {
                    "type": "string",
                    "description": "Display name of the user closing",
                },
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.alerts.add_note",
        "provider": "opsgenie",
        "description": "Add a note to an alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {"type": "string", "description": "Alert ID or alias"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "note": {"type": "string", "description": "Note content to add"},
                "user": {
                    "type": "string",
                    "description": "Display name of the user adding the note",
                },
            },
            "required": ["alert_id", "note"],
        },
        "required_scopes": ["create"],
    },
    # --- Incidents ---
    {
        "capability_id": "opsgenie.incidents.list",
        "provider": "opsgenie",
        "description": "List incidents with optional filtering",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "OpsGenie search query"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "sort": {
                    "type": "string",
                    "enum": ["createdAt", "updatedAt", "tinyId"],
                    "default": "createdAt",
                },
                "order": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.incidents.get",
        "provider": "opsgenie",
        "description": "Get details of a specific incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "Incident ID"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "tiny"],
                    "default": "id",
                },
            },
            "required": ["incident_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.incidents.create",
        "provider": "opsgenie",
        "description": "Create a new incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "Incident message"},
                "service_id": {
                    "type": "string",
                    "description": "ID of the impacted service",
                },
                "description": {
                    "type": "string",
                    "description": "Detailed incident description",
                },
                "priority": {
                    "type": "string",
                    "enum": ["P1", "P2", "P3", "P4", "P5"],
                    "default": "P3",
                },
                "responders": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Teams or users to notify",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Incident tags",
                },
                "note": {"type": "string", "description": "Additional note"},
            },
            "required": ["message", "service_id"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.incidents.close",
        "provider": "opsgenie",
        "description": "Close an incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "Incident ID"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "tiny"],
                    "default": "id",
                },
                "note": {"type": "string", "description": "Note to add when closing"},
            },
            "required": ["incident_id"],
        },
        "required_scopes": ["create"],
    },
    # --- Schedules ---
    {
        "capability_id": "opsgenie.schedules.list",
        "provider": "opsgenie",
        "description": "List on-call schedules",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.schedules.get_on_call",
        "provider": "opsgenie",
        "description": "Get who is currently on-call for a schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_id": {"type": "string", "description": "Schedule ID or name"},
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "name"],
                    "default": "id",
                },
                "flat": {
                    "type": "boolean",
                    "description": "Return a flat list of on-call recipients",
                    "default": False,
                },
                "date": {
                    "type": "string",
                    "description": "ISO 8601 date to query on-call for (defaults to now)",
                },
            },
            "required": ["schedule_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Heartbeats ---
    {
        "capability_id": "opsgenie.heartbeats.list",
        "provider": "opsgenie",
        "description": "List heartbeat monitors",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.heartbeats.get",
        "provider": "opsgenie",
        "description": "Get details of a heartbeat monitor",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "heartbeat_name": {
                    "type": "string",
                    "description": "Name of the heartbeat",
                },
            },
            "required": ["heartbeat_name"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.heartbeats.create",
        "provider": "opsgenie",
        "description": "Create a new heartbeat monitor",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Heartbeat name"},
                "description": {
                    "type": "string",
                    "description": "Heartbeat description",
                },
                "interval": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Heartbeat interval value",
                },
                "interval_unit": {
                    "type": "string",
                    "enum": ["minutes", "hours", "days"],
                    "description": "Heartbeat interval unit",
                },
                "enabled": {"type": "boolean", "default": True},
                "owner_team": {
                    "type": "string",
                    "description": "Name of the owner team",
                },
            },
            "required": ["name", "interval", "interval_unit"],
        },
        "required_scopes": ["configuration"],
        "scope_options": [
            {
                "scope": "configuration",
                "label": "Manage configuration (teams, users, schedules, integrations)",
                "capabilities": [
                    "opsgenie.heartbeats.create",
                    "opsgenie.heartbeats.ping",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "opsgenie.heartbeats.ping",
        "provider": "opsgenie",
        "description": "Send a heartbeat ping to indicate service is alive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "heartbeat_name": {
                    "type": "string",
                    "description": "Name of the heartbeat to ping",
                },
            },
            "required": ["heartbeat_name"],
        },
        "required_scopes": ["configuration"],
    },
    # --- Teams ---
    {
        "capability_id": "opsgenie.teams.list",
        "provider": "opsgenie",
        "description": "List teams",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.teams.get",
        "provider": "opsgenie",
        "description": "Get a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.teams.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "name"],
                    "default": "id",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.teams.list_members",
        "provider": "opsgenie",
        "description": "List members of a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.teams.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "name"],
                    "default": "id",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Users ---
    {
        "capability_id": "opsgenie.users.list",
        "provider": "opsgenie",
        "description": "List users in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
                "sort": {"type": "string"},
                "order": {"type": "string", "enum": ["asc", "desc"]},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.users.get",
        "provider": "opsgenie",
        "description": "Get a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.users.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "username"],
                    "default": "id",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Escalations ---
    {
        "capability_id": "opsgenie.escalations.list",
        "provider": "opsgenie",
        "description": "List escalation policies",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.escalations.get",
        "provider": "opsgenie",
        "description": "Get an escalation policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "escalation_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.escalations.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "name"],
                    "default": "id",
                },
            },
            "required": ["escalation_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Alerts (extras) ---
    {
        "capability_id": "opsgenie.alerts.snooze",
        "provider": "opsgenie",
        "description": "Snooze an alert until a timestamp. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.alerts.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "end_time": {
                    "type": "string",
                    "description": "ISO 8601 snooze end time",
                },
                "user": {"type": "string"},
                "note": {"type": "string"},
            },
            "required": ["alert_id", "end_time"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.alerts.assign",
        "provider": "opsgenie",
        "description": "Assign an alert to a user. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.alerts.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "owner": {
                    "type": "string",
                    "description": "User id or username to assign as owner",
                },
                "user": {"type": "string"},
                "note": {"type": "string"},
            },
            "required": ["alert_id", "owner"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.alerts.add_responder",
        "provider": "opsgenie",
        "description": "Add a responder (user/team) to an alert. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.alerts.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "responder": {
                    "type": "object",
                    "description": "Responder spec {type: user|team, id|username|name}",
                },
                "user": {"type": "string"},
                "note": {"type": "string"},
            },
            "required": ["alert_id", "responder"],
        },
        "required_scopes": ["create"],
    },
    {
        "capability_id": "opsgenie.alerts.list_logs",
        "provider": "opsgenie",
        "description": "List activity logs for an alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.alerts.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "string"},
                "direction": {"type": "string", "enum": ["next", "prev"]},
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "opsgenie.alerts.list_notes",
        "provider": "opsgenie",
        "description": "List notes on an alert",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "string",
                    "x-enum-from": "opsgenie.alerts.list",
                },
                "identifier_type": {
                    "type": "string",
                    "enum": ["id", "alias", "tiny"],
                    "default": "id",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "string"},
                "direction": {"type": "string", "enum": ["next", "prev"]},
            },
            "required": ["alert_id"],
        },
        "required_scopes": ["read"],
    },
]


def _cap(
    capability_id,
    description,
    properties=None,
    required=(),
    scope="read",
    destructive=False,
):
    cap = {
        "capability_id": capability_id,
        "provider": "opsgenie",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties or {}},
        "required_scopes": [scope],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if destructive:
        cap["destructive"] = True
    return cap


def _s(description, **extra):
    return {"type": "string", "description": description, **extra}


def _from(description, source, **extra):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        **extra,
    }


def _enum(description, values, **extra):
    return {"type": "string", "enum": list(values), "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _strs(description):
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _obj(description):
    return {"type": "object", "description": description}


def _objs(description):
    return {"type": "array", "items": {"type": "object"}, "description": description}


_PRIORITY = _enum("Priority level, P1 is highest", ["P1", "P2", "P3", "P4", "P5"])
_ALERT = {
    "alert_id": _from(
        "Alert ID from alerts.list, or its alias or tiny ID", "opsgenie.alerts.list"
    ),
    "identifier_type": _enum(
        "How alert_id is read: id, alias or tiny", ["id", "alias", "tiny"]
    ),
}
_ACTOR = {
    "user": _s("Display name recorded as the actor for this change"),
    "source": _s("Source label recorded with this change"),
    "note": _s("Note added to the alert log with this change"),
}
_INCIDENT = {
    "incident_id": _from(
        "Incident ID from incidents.list, or its tiny ID", "opsgenie.incidents.list"
    ),
    "identifier_type": _enum("How incident_id is read: id or tiny", ["id", "tiny"]),
}
_INCIDENT_NOTE = {"note": _s("Note added to the incident log with this change")}
_LOG_PAGE = {
    "limit": _int("Max entries per page, 1 to 100", minimum=1, maximum=100),
    "offset": _s("Offset value from the last entry of the previous page"),
    "direction": _enum("Page direction from offset", ["next", "prev"]),
    "order": _enum("Sort order by creation time", ["asc", "desc"]),
}
_PAGE = {
    "limit": _int("Max results per page, 1 to 100", minimum=1, maximum=100),
    "offset": _int("Results to skip; use paging links from the last page", minimum=0),
    "order": _enum("Sort order", ["asc", "desc"]),
}
_BY_ID_OR_NAME = _enum("How the identifier is read: id or name", ["id", "name"])
_TEAM = {
    "team_id": _from(
        "Team ID from teams.list, or name per identifier_type", "opsgenie.teams.list"
    ),
    "identifier_type": _BY_ID_OR_NAME,
}
_TEAM_SCOPED = {
    "team_id": _from(
        "Team ID from teams.list, or name per team_identifier_type",
        "opsgenie.teams.list",
    ),
    "team_identifier_type": _enum("How team_id is read: id or name", ["id", "name"]),
}
_USER = {"user_id": _from("User ID or username from users.list", "opsgenie.users.list")}
_SCHEDULE = {
    "schedule_id": _from(
        "Schedule ID from schedules.list, or name per identifier_type",
        "opsgenie.schedules.list",
    ),
    "identifier_type": _BY_ID_OR_NAME,
}
_SCHEDULE_SCOPED = {
    "schedule_id": _from(
        "Schedule ID from schedules.list, or name per schedule_identifier_type",
        "opsgenie.schedules.list",
    ),
    "schedule_identifier_type": _enum(
        "How schedule_id is read: id or name", ["id", "name"]
    ),
}
_ESCALATION = {
    "escalation_id": _from(
        "Escalation ID from escalations.list, or name per identifier_type",
        "opsgenie.escalations.list",
    ),
    "identifier_type": _BY_ID_OR_NAME,
}
_HEARTBEAT = {
    "heartbeat_name": _from(
        "Heartbeat name from heartbeats.list", "opsgenie.heartbeats.list"
    )
}
_INTEGRATION = {
    "integration_id": _from(
        "Integration ID from integrations.list", "opsgenie.integrations.list"
    )
}
_POLICY = {
    "policy_id": _s("Policy ID from policies.list_alert_policies or notification list"),
    "team_id": _from(
        "Team ID from teams.list; required for team policies", "opsgenie.teams.list"
    ),
}
_SERVICE = {
    "service_id": _from("Service ID from services.list", "opsgenie.services.list")
}
_MAINTENANCE = {
    "maintenance_id": _from(
        "Maintenance ID from maintenance.list", "opsgenie.maintenance.list"
    )
}
_OWNER_TEAM = {
    "owner_team_id": _from("Owner team ID from teams.list", "opsgenie.teams.list")
}
_TIME_RESTRICTION = _obj(
    "Time restriction object with type and restriction or restrictions"
)
_RESPONDERS = _objs(
    "Responder objects such as {type: team, id: ...} or {type: user, username}"
)

_ALERT_CAPS = [
    {
        **_cap(
            "opsgenie.alerts.delete",
            "Delete an alert by ID, alias or tiny ID; returns a request ID to poll",
            {**_ALERT, "user": _ACTOR["user"], "source": _ACTOR["source"]},
            ("alert_id",),
            scope="delete",
            destructive=True,
        ),
        "scope_options": [
            {
                "scope": "delete",
                "label": "Delete alerts, incidents and attachments",
                "capabilities": [],
                "default": False,
            },
        ],
    },
    _cap(
        "opsgenie.alerts.count",
        "Count alerts matching a query or saved search",
        {
            "query": _s("OpsGenie search query, such as status=open"),
            "search_identifier": _from(
                "Saved search ID or name from alerts.list_saved_searches",
                "opsgenie.alerts.list_saved_searches",
            ),
            "search_identifier_type": _enum(
                "How search_identifier is read: id or name", ["id", "name"]
            ),
        },
    ),
    _cap(
        "opsgenie.alerts.get_request_status",
        "Get the processing status of an asynchronous alert request",
        {"request_id": _s("requestId returned by an alert write capability")},
        ("request_id",),
    ),
    _cap(
        "opsgenie.alerts.unacknowledge",
        "Return an acknowledged alert to open so responders are notified again",
        {**_ALERT, **_ACTOR},
        ("alert_id",),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.escalate",
        "Escalate an alert to the next level of an escalation policy",
        {
            **_ALERT,
            "escalation_id": _from(
                "Escalation ID from escalations.list", "opsgenie.escalations.list"
            ),
            **_ACTOR,
        },
        ("alert_id", "escalation_id"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.add_team",
        "Add a team to an alert",
        {
            **_ALERT,
            "team_id": _from("Team ID from teams.list", "opsgenie.teams.list"),
            **_ACTOR,
        },
        ("alert_id", "team_id"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.add_tags",
        "Add tags to an alert",
        {**_ALERT, "tags": _strs("Tags to add to the alert"), **_ACTOR},
        ("alert_id", "tags"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.remove_tags",
        "Remove tags from an alert",
        {**_ALERT, "tags": _strs("Tags to remove from the alert"), **_ACTOR},
        ("alert_id", "tags"),
        scope="create",
        destructive=True,
    ),
    _cap(
        "opsgenie.alerts.add_details",
        "Add custom properties (details) to an alert",
        {
            **_ALERT,
            "details": _obj("Key value pairs to add as alert details"),
            **_ACTOR,
        },
        ("alert_id", "details"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.remove_details",
        "Remove custom properties (details) from an alert",
        {**_ALERT, "keys": _strs("Detail keys to remove from the alert"), **_ACTOR},
        ("alert_id", "keys"),
        scope="create",
        destructive=True,
    ),
    _cap(
        "opsgenie.alerts.update_priority",
        "Change the priority of an alert",
        {**_ALERT, "priority": _PRIORITY},
        ("alert_id", "priority"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.update_message",
        "Change the message of an alert",
        {**_ALERT, "message": _s("New alert message, up to 130 characters")},
        ("alert_id", "message"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.update_description",
        "Change the description of an alert",
        {**_ALERT, "description": _s("New alert description, up to 15000 characters")},
        ("alert_id", "description"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.execute_action",
        "Run a custom action on an alert",
        {
            **_ALERT,
            "action": _s("Custom action name, from the actions field of alerts.get"),
            **_ACTOR,
        },
        ("alert_id", "action"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.list_recipients",
        "List the recipients notified for an alert",
        _ALERT,
        ("alert_id",),
    ),
    _cap(
        "opsgenie.alerts.list_attachments",
        "List file attachments on an alert",
        _ALERT,
        ("alert_id",),
    ),
    _cap(
        "opsgenie.alerts.get_attachment",
        "Get an alert attachment with its download URL",
        {**_ALERT, "attachment_id": _s("Attachment ID from alerts.list_attachments")},
        ("alert_id", "attachment_id"),
    ),
    _cap(
        "opsgenie.alerts.delete_attachment",
        "Delete a file attachment from an alert",
        {
            **_ALERT,
            "attachment_id": _s("Attachment ID from alerts.list_attachments"),
            "user": _ACTOR["user"],
        },
        ("alert_id", "attachment_id"),
        scope="delete",
        destructive=True,
    ),
    _cap(
        "opsgenie.alerts.list_saved_searches",
        "List saved alert searches with their IDs, names and owners",
    ),
    _cap(
        "opsgenie.alerts.get_saved_search",
        "Get a saved alert search",
        {
            "search_id": _from(
                "Saved search ID or name from alerts.list_saved_searches",
                "opsgenie.alerts.list_saved_searches",
            ),
            "identifier_type": _BY_ID_OR_NAME,
        },
        ("search_id",),
    ),
    _cap(
        "opsgenie.alerts.create_saved_search",
        "Create a saved alert search",
        {
            "name": _s("Saved search name"),
            "query": _s("OpsGenie search query, such as status=open"),
            "owner": _s("Username (email) of the owner, from users.list"),
            "description": _s("Saved search description"),
            "teams": _objs(
                "Teams that can use the search, such as {id: ...} or {name: ...}"
            ),
        },
        ("name", "query", "owner"),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.update_saved_search",
        "Update a saved alert search",
        {
            "search_id": _from(
                "Saved search ID or name from alerts.list_saved_searches",
                "opsgenie.alerts.list_saved_searches",
            ),
            "identifier_type": _BY_ID_OR_NAME,
            "name": _s("New saved search name"),
            "query": _s("New OpsGenie search query"),
            "owner": _s("Username (email) of the new owner, from users.list"),
            "description": _s("New saved search description"),
            "teams": _objs(
                "Teams that can use the search, such as {id: ...} or {name: ...}"
            ),
        },
        ("search_id",),
        scope="create",
    ),
    _cap(
        "opsgenie.alerts.delete_saved_search",
        "Delete a saved alert search",
        {
            "search_id": _from(
                "Saved search ID or name from alerts.list_saved_searches",
                "opsgenie.alerts.list_saved_searches",
            ),
            "identifier_type": _BY_ID_OR_NAME,
        },
        ("search_id",),
        scope="delete",
        destructive=True,
    ),
]

_INCIDENT_CAPS = [
    _cap(
        "opsgenie.incidents.delete",
        "Permanently delete an incident; returns a request ID to poll",
        _INCIDENT,
        ("incident_id",),
        scope="delete",
        destructive=True,
    ),
    _cap(
        "opsgenie.incidents.get_request_status",
        "Get the processing status of an asynchronous incident request",
        {"request_id": _s("requestId returned by an incident write capability")},
        ("request_id",),
    ),
    _cap(
        "opsgenie.incidents.list_associated_alerts",
        "List IDs of alerts associated with an incident",
        {**_INCIDENT, **_PAGE},
        ("incident_id",),
    ),
    _cap(
        "opsgenie.incidents.list_responder_alerts",
        "List IDs of responder alerts created for an incident",
        {**_INCIDENT, **_PAGE},
        ("incident_id",),
    ),
    _cap(
        "opsgenie.incidents.resolve",
        "Mark an incident resolved, with an optional note",
        {**_INCIDENT, **_INCIDENT_NOTE},
        ("incident_id",),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.reopen",
        "Reopen a resolved or closed incident",
        {**_INCIDENT, **_INCIDENT_NOTE},
        ("incident_id",),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.add_note",
        "Add a note to an incident",
        {**_INCIDENT, "note": _s("Note text to add, up to 25000 characters")},
        ("incident_id", "note"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.list_notes",
        "List notes on an incident",
        {**_INCIDENT, **_LOG_PAGE},
        ("incident_id",),
    ),
    _cap(
        "opsgenie.incidents.list_logs",
        "List activity logs for an incident",
        {**_INCIDENT, **_LOG_PAGE},
        ("incident_id",),
    ),
    _cap(
        "opsgenie.incidents.add_responder",
        "Add responders (teams or users) to an incident",
        {**_INCIDENT, "responders": _RESPONDERS, **_INCIDENT_NOTE},
        ("incident_id", "responders"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.add_tags",
        "Add tags to an incident",
        {**_INCIDENT, "tags": _strs("Tags to add to the incident"), **_INCIDENT_NOTE},
        ("incident_id", "tags"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.remove_tags",
        "Remove tags from an incident",
        {
            **_INCIDENT,
            "tags": _strs("Tags to remove from the incident"),
            **_INCIDENT_NOTE,
        },
        ("incident_id", "tags"),
        scope="create",
        destructive=True,
    ),
    _cap(
        "opsgenie.incidents.add_details",
        "Add custom properties (details) to an incident",
        {
            **_INCIDENT,
            "details": _obj("Key value pairs to add as incident details"),
            **_INCIDENT_NOTE,
        },
        ("incident_id", "details"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.remove_details",
        "Remove custom properties (details) from an incident",
        {
            **_INCIDENT,
            "keys": _strs("Detail keys to remove from the incident"),
            **_INCIDENT_NOTE,
        },
        ("incident_id", "keys"),
        scope="create",
        destructive=True,
    ),
    _cap(
        "opsgenie.incidents.update_priority",
        "Change the priority of an incident",
        {**_INCIDENT, "priority": _PRIORITY},
        ("incident_id", "priority"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.update_message",
        "Change the message of an incident",
        {**_INCIDENT, "message": _s("New incident message, up to 130 characters")},
        ("incident_id", "message"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.update_description",
        "Change the description of an incident",
        {**_INCIDENT, "description": _s("New incident description")},
        ("incident_id", "description"),
        scope="create",
    ),
]

_HEARTBEAT_PROPS = {
    "description": _s("Heartbeat description"),
    "interval": _int("Expiry interval value, in interval_unit units", minimum=1),
    "interval_unit": _enum("Unit for interval", ["minutes", "hours", "days"]),
    "enabled": _bool("Whether the heartbeat is active"),
    **_OWNER_TEAM,
    "alert_message": _s("Message of the alert created when the heartbeat expires"),
    "alert_tags": _strs("Tags of the alert created when the heartbeat expires"),
    "alert_priority": _PRIORITY,
}

_HEARTBEAT_CAPS = [
    _cap(
        "opsgenie.heartbeats.update",
        "Change a heartbeat's interval, owner team or the alert it raises when missed",
        {**_HEARTBEAT, **_HEARTBEAT_PROPS},
        ("heartbeat_name",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.heartbeats.delete",
        "Delete a heartbeat monitor by name",
        _HEARTBEAT,
        ("heartbeat_name",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.heartbeats.enable",
        "Start watching a heartbeat so a missed ping raises an alert",
        _HEARTBEAT,
        ("heartbeat_name",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.heartbeats.disable",
        "Stop watching a heartbeat; missed pings raise no alert",
        _HEARTBEAT,
        ("heartbeat_name",),
        scope="configuration",
    ),
]

_TEAM_PROPS = {
    "name": _s("Team name, up to 100 characters"),
    "description": _s("Team description"),
    "members": _objs("Members as {user: {id or username}, role: admin or user}"),
}
_TEAM_ROLE = {"role_id": _s("Team role ID or name from teams.list_roles")}
_ROUTING_RULE = {"rule_id": _s("Routing rule ID from teams.list_routing_rules")}
_ROUTING_PROPS = {
    "name": _s("Routing rule name"),
    "order": _int("Position of the rule in the team's rule list", minimum=0),
    "timezone": _s("IANA time zone for time_restriction, such as Europe/London"),
    "criteria": _obj("Criteria object with type and conditions"),
    "time_restriction": _TIME_RESTRICTION,
    "notify": _obj("Target as {type: schedule, escalation or none, id or name}"),
}

_TEAM_CAPS = [
    _cap(
        "opsgenie.teams.create",
        "Create a team with an optional description and initial members",
        _TEAM_PROPS,
        ("name",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.update",
        "Update a team's name, description or members",
        {
            "team_id": _from("Team ID from teams.list", "opsgenie.teams.list"),
            **_TEAM_PROPS,
        },
        ("team_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.teams.delete",
        "Delete a team by ID or name",
        _TEAM,
        ("team_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.teams.list_logs",
        "List activity logs for a team",
        {
            **_TEAM,
            "limit": _int("Max entries per page, 1 to 100", minimum=1, maximum=100),
            "order": _enum("Sort order by creation time", ["asc", "desc"]),
            "offset": _s("Offset value from the previous page"),
        },
        ("team_id",),
    ),
    _cap(
        "opsgenie.teams.add_member",
        "Add a user to a team",
        {
            **_TEAM_SCOPED,
            "user_id": _from("User ID from users.list", "opsgenie.users.list"),
            "role": _s("Team role name, such as admin or user"),
        },
        ("team_id", "user_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.remove_member",
        "Remove a user from a team",
        {
            **_TEAM_SCOPED,
            "member_id": _s("User ID or username from teams.list_members"),
        },
        ("team_id", "member_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.teams.list_roles",
        "List custom roles of a team",
        _TEAM_SCOPED,
        ("team_id",),
    ),
    _cap(
        "opsgenie.teams.get_role",
        "Get a team role and the rights it grants",
        {**_TEAM_SCOPED, **_TEAM_ROLE, "identifier_type": _BY_ID_OR_NAME},
        ("team_id", "role_id"),
    ),
    _cap(
        "opsgenie.teams.create_role",
        "Create a custom team role",
        {
            **_TEAM_SCOPED,
            "name": _s("Role name"),
            "rights": _objs("Rights as {right: name, granted: true or false}"),
        },
        ("team_id", "name", "rights"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.update_role",
        "Update a custom team role",
        {
            **_TEAM_SCOPED,
            **_TEAM_ROLE,
            "identifier_type": _BY_ID_OR_NAME,
            "name": _s("New role name"),
            "rights": _objs("Rights as {right: name, granted: true or false}"),
        },
        ("team_id", "role_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.delete_role",
        "Delete a custom team role",
        {**_TEAM_SCOPED, **_TEAM_ROLE, "identifier_type": _BY_ID_OR_NAME},
        ("team_id", "role_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.teams.list_routing_rules",
        "List routing rules of a team",
        _TEAM_SCOPED,
        ("team_id",),
    ),
    _cap(
        "opsgenie.teams.get_routing_rule",
        "Get a team routing rule",
        {**_TEAM_SCOPED, **_ROUTING_RULE},
        ("team_id", "rule_id"),
    ),
    _cap(
        "opsgenie.teams.create_routing_rule",
        "Create a team routing rule",
        {**_TEAM_SCOPED, **_ROUTING_PROPS},
        ("team_id", "notify"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.update_routing_rule",
        "Update a team routing rule",
        {**_TEAM_SCOPED, **_ROUTING_RULE, **_ROUTING_PROPS},
        ("team_id", "rule_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.teams.delete_routing_rule",
        "Delete a team routing rule",
        {**_TEAM_SCOPED, **_ROUTING_RULE},
        ("team_id", "rule_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.teams.change_routing_rule_order",
        "Move a team routing rule to a new position",
        {
            **_TEAM_SCOPED,
            **_ROUTING_RULE,
            "order": _int("New zero based position of the rule", minimum=0),
        },
        ("team_id", "rule_id", "order"),
        scope="configuration",
    ),
]

_USER_PROPS = {
    "username": _s("User email address, used as the login"),
    "full_name": _s("User full name"),
    "role": _s("Role name: Admin, User, Observer, Stakeholder or a custom role"),
    "skype_username": _s("Skype username"),
    "time_zone": _s("IANA time zone, such as America/New_York"),
    "locale": _s("Locale code, such as en_US"),
    "tags": _strs("Tags for the user"),
    "details": _obj("Custom properties as key to list of strings"),
    "user_address": _obj("Address with country, state, city, line and zipCode"),
    "invitation_disabled": _bool("Set true to skip the invitation email"),
}
_CONTACT = {"contact_id": _s("Contact ID from users.list_contacts")}
_NOTIFICATION_RULE = {
    "rule_id": _s("Notification rule ID from users.list_notification_rules")
}
_NOTIFICATION_PROPS = {
    "name": _s("Notification rule name"),
    "action_type": _enum(
        "Event that triggers the rule",
        [
            "create-alert",
            "acknowledged-alert",
            "closed-alert",
            "assigned-alert",
            "add-note",
            "schedule-start",
            "schedule-end",
            "incoming-call-routing",
        ],
    ),
    "criteria": _obj("Criteria object with type and conditions"),
    "notification_time": _strs(
        "Required for schedule-start and schedule-end rules, such as just-before"
    ),
    "time_restriction": _TIME_RESTRICTION,
    "schedules": _objs("Schedules for schedule rules as {type: schedule, id or name}"),
    "steps": _objs(
        "Steps as {contact: {method, to}, sendAfter: {timeAmount}, enabled}"
    ),
    "repeat": _obj("Repeat settings as {loopAfter, enabled}"),
    "order": _int("Position of the rule", minimum=0),
    "enabled": _bool("Whether the rule is active"),
}

_USER_CAPS = [
    _cap(
        "opsgenie.users.create",
        "Create (invite) a user with a username, full name and role",
        _USER_PROPS,
        ("username", "full_name", "role"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.update",
        "Update a user's profile, role or settings",
        {**_USER, **_USER_PROPS},
        ("user_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.delete",
        "Delete a user by ID or username",
        _USER,
        ("user_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.users.list_escalations",
        "List escalations that include a user",
        _USER,
        ("user_id",),
    ),
    _cap(
        "opsgenie.users.list_teams", "List teams a user belongs to", _USER, ("user_id",)
    ),
    _cap(
        "opsgenie.users.list_forwarding_rules",
        "List forwarding rules of a user",
        _USER,
        ("user_id",),
    ),
    _cap(
        "opsgenie.users.list_schedules",
        "List schedules a user participates in",
        _USER,
        ("user_id",),
    ),
    _cap(
        "opsgenie.users.list_contacts",
        "List contact methods of a user",
        _USER,
        ("user_id",),
    ),
    _cap(
        "opsgenie.users.get_contact",
        "Get a contact method of a user",
        {**_USER, **_CONTACT},
        ("user_id", "contact_id"),
    ),
    _cap(
        "opsgenie.users.create_contact",
        "Add a contact method to a user",
        {
            **_USER,
            "method": _enum("Contact method", ["email", "sms", "voice", "mobile"]),
            "to": _s("Email address or phone number such as 1-5555555555"),
        },
        ("user_id", "method", "to"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.update_contact",
        "Change the address of a user's contact method",
        {**_USER, **_CONTACT, "to": _s("New email address or phone number")},
        ("user_id", "contact_id", "to"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.delete_contact",
        "Delete a contact method of a user",
        {**_USER, **_CONTACT},
        ("user_id", "contact_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.users.enable_contact",
        "Enable a contact method of a user",
        {**_USER, **_CONTACT},
        ("user_id", "contact_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.disable_contact",
        "Disable a contact method of a user",
        {**_USER, **_CONTACT},
        ("user_id", "contact_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.list_notification_rules",
        "List notification rules of a user",
        _USER,
        ("user_id",),
    ),
    _cap(
        "opsgenie.users.get_notification_rule",
        "Get a notification rule of a user",
        {**_USER, **_NOTIFICATION_RULE},
        ("user_id", "rule_id"),
    ),
    _cap(
        "opsgenie.users.create_notification_rule",
        "Create a notification rule for a user",
        {**_USER, **_NOTIFICATION_PROPS},
        ("user_id", "name", "action_type", "enabled"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.update_notification_rule",
        "Update a notification rule of a user",
        {**_USER, **_NOTIFICATION_RULE, **_NOTIFICATION_PROPS},
        ("user_id", "rule_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.delete_notification_rule",
        "Delete a notification rule of a user",
        {**_USER, **_NOTIFICATION_RULE},
        ("user_id", "rule_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.users.enable_notification_rule",
        "Enable a notification rule of a user",
        {**_USER, **_NOTIFICATION_RULE},
        ("user_id", "rule_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.disable_notification_rule",
        "Disable a notification rule of a user",
        {**_USER, **_NOTIFICATION_RULE},
        ("user_id", "rule_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.change_notification_rule_order",
        "Move a user's notification rule to a new position",
        {
            **_USER,
            **_NOTIFICATION_RULE,
            "order": _int("New zero based position of the rule", minimum=0),
        },
        ("user_id", "rule_id", "order"),
        scope="configuration",
    ),
]

_ROLE = {
    "role_id": _from("Custom role ID or name from roles.list", "opsgenie.roles.list"),
    "identifier_type": _BY_ID_OR_NAME,
}
_ROLE_PROPS = {
    "name": _s("Custom role name"),
    "extended_role": _enum("Base role to extend", ["user", "observer", "stakeholder"]),
    "granted_rights": _strs("Rights to grant, such as alert-delete"),
    "disallowed_rights": _strs("Rights to deny, such as alert-delete"),
}

_ROLE_CAPS = [
    _cap(
        "opsgenie.roles.list",
        "List custom user roles with their granted and disallowed rights",
    ),
    _cap("opsgenie.roles.get", "Get a custom user role", _ROLE, ("role_id",)),
    _cap(
        "opsgenie.roles.create",
        "Create a custom user role",
        _ROLE_PROPS,
        ("name",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.roles.update",
        "Replace a custom user role",
        {**_ROLE, **_ROLE_PROPS},
        ("role_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.roles.delete",
        "Delete a custom user role",
        _ROLE,
        ("role_id",),
        scope="configuration",
        destructive=True,
    ),
]

_SCHEDULE_PROPS = {
    "name": _s("Schedule name, up to 100 characters"),
    "description": _s("Schedule description"),
    "timezone": _s("IANA time zone, such as Europe/London"),
    "enabled": _bool("Whether the schedule is active"),
    **_OWNER_TEAM,
    "rotations": _objs(
        "Rotation objects with type, startDate, participants and length"
    ),
}
_ROTATION = {"rotation_id": _s("Rotation ID from schedules.list_rotations")}
_ROTATION_PROPS = {
    "name": _s("Rotation name"),
    "start_date": _s("Rotation start, ISO 8601"),
    "end_date": _s("Rotation end, ISO 8601"),
    "type": _enum("Rotation type", ["daily", "weekly", "hourly"]),
    "length": _int("Rotation length in type units", minimum=1),
    "participants": _objs(
        "Participants as {type: user, username} or {type: team, name}"
    ),
    "time_restriction": _TIME_RESTRICTION,
}
_OVERRIDE = {"alias": _s("Override alias from schedules.list_overrides")}
_OVERRIDE_PROPS = {
    "user": _obj("Override responder as {type: user, username} or {type: team, name}"),
    "start_date": _s("Override start, ISO 8601"),
    "end_date": _s("Override end, ISO 8601"),
    "rotations": _objs("Rotations to override as {id} or {name}; all when omitted"),
}
_ON_CALL_QUERY = {
    "flat": _bool("Set true to return only recipient names"),
    "date": _s("ISO 8601 point in time to query; defaults to now"),
}

_SCHEDULE_CAPS = [
    _cap(
        "opsgenie.schedules.get",
        "Get a schedule with its time zone, owner team and rotations",
        _SCHEDULE,
        ("schedule_id",),
    ),
    _cap(
        "opsgenie.schedules.create",
        "Create an on-call schedule, optionally with its rotations",
        _SCHEDULE_PROPS,
        ("name",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.update",
        "Change a schedule's name, time zone, owner team, rotations or enabled state",
        {**_SCHEDULE, **_SCHEDULE_PROPS},
        ("schedule_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.delete",
        "Delete a schedule by ID or name",
        _SCHEDULE,
        ("schedule_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.schedules.get_timeline",
        "Get the rendered on-call timeline of a schedule",
        {
            **_SCHEDULE,
            "expand": _strs("Extra sections: base, forwarding, override"),
            "interval": _int("Timeline length in interval_unit units", minimum=1),
            "interval_unit": _enum("Unit for interval", ["days", "weeks", "months"]),
            "date": _s("Timeline start, ISO 8601; defaults to now"),
        },
        ("schedule_id",),
    ),
    _cap(
        "opsgenie.schedules.list_on_calls",
        "List current on-call participants for every schedule",
        _ON_CALL_QUERY,
    ),
    _cap(
        "opsgenie.schedules.get_next_on_calls",
        "Get the next on-call participants for a schedule",
        {**_SCHEDULE_SCOPED, **_ON_CALL_QUERY},
        ("schedule_id",),
    ),
    _cap(
        "opsgenie.schedules.list_rotations",
        "List rotations of a schedule",
        _SCHEDULE_SCOPED,
        ("schedule_id",),
    ),
    _cap(
        "opsgenie.schedules.get_rotation",
        "Get a rotation with its participants, length and time restriction",
        {**_SCHEDULE_SCOPED, **_ROTATION},
        ("schedule_id", "rotation_id"),
    ),
    _cap(
        "opsgenie.schedules.create_rotation",
        "Add a rotation to a schedule",
        {**_SCHEDULE_SCOPED, **_ROTATION_PROPS},
        ("schedule_id", "start_date", "type", "participants"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.update_rotation",
        "Change a rotation's dates, type, length, participants or time restriction",
        {**_SCHEDULE_SCOPED, **_ROTATION, **_ROTATION_PROPS},
        ("schedule_id", "rotation_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.delete_rotation",
        "Remove a rotation from a schedule",
        {**_SCHEDULE_SCOPED, **_ROTATION},
        ("schedule_id", "rotation_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.schedules.list_overrides",
        "List overrides on a schedule",
        _SCHEDULE_SCOPED,
        ("schedule_id",),
    ),
    _cap(
        "opsgenie.schedules.get_override",
        "Get a schedule override by alias, with its user and time window",
        {**_SCHEDULE_SCOPED, **_OVERRIDE},
        ("schedule_id", "alias"),
    ),
    _cap(
        "opsgenie.schedules.create_override",
        "Create an on-call override on a schedule",
        {
            **_SCHEDULE_SCOPED,
            "alias": _s("Optional alias to identify the override later"),
            **_OVERRIDE_PROPS,
        },
        ("schedule_id", "user", "start_date", "end_date"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.update_override",
        "Replace the user and time window of a schedule override",
        {**_SCHEDULE_SCOPED, **_OVERRIDE, **_OVERRIDE_PROPS},
        ("schedule_id", "alias", "user", "start_date", "end_date"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.schedules.delete_override",
        "Remove a schedule override by alias",
        {**_SCHEDULE_SCOPED, **_OVERRIDE},
        ("schedule_id", "alias"),
        scope="configuration",
        destructive=True,
    ),
]

_ESCALATION_PROPS = {
    "name": _s("Escalation name"),
    "description": _s("Escalation description"),
    "rules": _objs("Rules as {condition, notifyType, delay: {timeAmount}, recipient}"),
    **_OWNER_TEAM,
    "repeat": _obj("Repeat settings as {waitInterval, count, resetRecipientStates}"),
}

_ESCALATION_CAPS = [
    _cap(
        "opsgenie.escalations.create",
        "Create an escalation policy with ordered notify rules",
        _ESCALATION_PROPS,
        ("name", "rules"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.escalations.update",
        "Change an escalation's name, rules, owner team or repeat settings",
        {**_ESCALATION, **_ESCALATION_PROPS},
        ("escalation_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.escalations.delete",
        "Delete an escalation policy by ID or name",
        _ESCALATION,
        ("escalation_id",),
        scope="configuration",
        destructive=True,
    ),
]

_FORWARDING = {
    "rule_id": _from(
        "Forwarding rule ID or alias from forwarding_rules.list",
        "opsgenie.forwarding_rules.list",
    ),
    "identifier_type": _enum("How rule_id is read: id or alias", ["id", "alias"]),
}
_FORWARDING_PROPS = {
    "from_user": _s("Username whose notifications are forwarded, from users.list"),
    "to_user": _s("Username that receives the notifications, from users.list"),
    "start_date": _s("Forwarding start, ISO 8601"),
    "end_date": _s("Forwarding end, ISO 8601"),
}

_FORWARDING_CAPS = [
    _cap(
        "opsgenie.forwarding_rules.list",
        "List forwarding rules with their from user, to user and time window",
    ),
    _cap(
        "opsgenie.forwarding_rules.get",
        "Get a notification forwarding rule",
        _FORWARDING,
        ("rule_id",),
    ),
    _cap(
        "opsgenie.forwarding_rules.create",
        "Forward one user's notifications to another for a time window",
        {**_FORWARDING_PROPS, "alias": _s("Optional alias to identify the rule later")},
        ("from_user", "to_user", "start_date", "end_date"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.forwarding_rules.update",
        "Replace a notification forwarding rule",
        {**_FORWARDING, **_FORWARDING_PROPS},
        ("rule_id", "from_user", "to_user", "start_date", "end_date"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.forwarding_rules.delete",
        "Delete a notification forwarding rule",
        _FORWARDING,
        ("rule_id",),
        scope="configuration",
        destructive=True,
    ),
]

_INTEGRATION_PROPS = {
    "type": _s("Integration type, such as API, Webhook or Datadog"),
    "name": _s("Integration name"),
    "enabled": _bool("Whether the integration is active"),
    **_OWNER_TEAM,
    "allow_write_access": _bool("Allow the integration key to modify alerts"),
    "ignore_responders_from_payload": _bool("Ignore responders sent in payloads"),
    "suppress_notifications": _bool("Create alerts without notifying anyone"),
    "responders": _RESPONDERS,
    "properties": _obj("Type specific settings, such as url for a Webhook integration"),
}

_INTEGRATION_CAPS = [
    _cap(
        "opsgenie.integrations.list",
        "List integrations, filtered by type or team; API keys are removed",
        {
            "type": _s("Only integrations of this type, such as API"),
            "team_id": _from(
                "Only integrations owned by this team", "opsgenie.teams.list"
            ),
            "team_name": _s("Only integrations owned by the team with this name"),
        },
    ),
    _cap(
        "opsgenie.integrations.get",
        "Get an integration's settings and responders; its API key is removed",
        _INTEGRATION,
        ("integration_id",),
    ),
    _cap(
        "opsgenie.integrations.create",
        "Create an integration of a given type; its API key is not returned",
        _INTEGRATION_PROPS,
        ("type", "name"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.integrations.update",
        "Replace an integration's settings; fields you omit are reset",
        {**_INTEGRATION, **_INTEGRATION_PROPS},
        ("integration_id", "type", "name"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.integrations.delete",
        "Delete an integration so its API key stops accepting alerts",
        _INTEGRATION,
        ("integration_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.integrations.enable",
        "Turn an integration on so it accepts incoming alerts",
        _INTEGRATION,
        ("integration_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.integrations.disable",
        "Turn an integration off so it stops accepting incoming alerts",
        _INTEGRATION,
        ("integration_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.integrations.get_actions",
        "Get the incoming and outgoing actions of an integration",
        _INTEGRATION,
        ("integration_id",),
    ),
    _cap(
        "opsgenie.integrations.create_action",
        "Add an action to an integration",
        {
            **_INTEGRATION,
            "type": _enum(
                "Action type", ["create", "close", "acknowledge", "addNote", "ignore"]
            ),
            "name": _s("Action name"),
            "domain": _s("Action domain, such as alert"),
            "order": _int("Position of the action", minimum=0),
            "filter": _obj("Filter object with conditionMatchType and conditions"),
            "user": _s("Actor name recorded on the alert"),
            "note": _s("Note template added to the alert"),
            "alias": _s("Alias template for created alerts, such as {{alias}}"),
            "message": _s("Message template, such as {{message}}"),
            "description": _s("Description template"),
            "source": _s("Source template"),
            "entity": _s("Entity template"),
            "tags": _strs("Tags to set on created alerts"),
            "extra_properties": _obj("Extra properties to set on created alerts"),
            "responders": _RESPONDERS,
            "priority": _s("Priority template or P1 to P5"),
            "custom_priority": _s("Custom priority template"),
            "append_attachments": _bool("Append payload attachments"),
            "ignore_extra_properties_from_payload": _bool("Ignore payload properties"),
            "ignore_responders_from_payload": _bool("Ignore payload responders"),
            "ignore_tags_from_payload": _bool("Ignore payload tags"),
        },
        ("integration_id", "type", "name", "alias"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.integrations.update_actions",
        "Replace all actions of an integration",
        {
            **_INTEGRATION,
            "create": _objs("Create actions, as returned by integrations.get_actions"),
            "close": _objs("Close actions"),
            "acknowledge": _objs("Acknowledge actions"),
            "add_note": _objs("Add note actions"),
            "ignore": _objs("Ignore actions"),
        },
        ("integration_id",),
        scope="configuration",
        destructive=True,
    ),
]

_POLICY_PROPS = {
    "type": _enum("Policy type", ["alert", "notification"]),
    "name": _s("Policy name"),
    "policy_description": _s("Policy description"),
    "enabled": _bool("Whether the policy is active"),
    "filter": _obj("Filter object with type and conditions"),
    "time_restriction": _TIME_RESTRICTION,
    "message": _s("Alert policy: message template"),
    "continue_policy": _bool("Alert policy: keep evaluating later policies"),
    "alias": _s("Alert policy: alias template"),
    "alert_description": _s("Alert policy: description template"),
    "entity": _s("Alert policy: entity template"),
    "source": _s("Alert policy: source template"),
    "ignore_original_actions": _bool("Alert policy: drop original actions"),
    "actions": _strs("Alert policy: custom actions to add"),
    "ignore_original_details": _bool("Alert policy: drop original details"),
    "details": _obj("Alert policy: details to add"),
    "ignore_original_responders": _bool("Alert policy: drop original responders"),
    "responders": _RESPONDERS,
    "ignore_original_tags": _bool("Alert policy: drop original tags"),
    "tags": _strs("Alert policy: tags to add"),
    "priority": _PRIORITY,
    "auto_restart_action": _obj("Notification policy: auto restart settings"),
    "auto_close_action": _obj("Notification policy: auto close settings"),
    "deduplication_action": _obj("Notification policy: deduplication settings"),
    "delay_action": _obj("Notification policy: delay settings"),
    "suppress": _bool("Notification policy: suppress notifications"),
}
_TEAM_FILTER = {
    "team_id": _from(
        "Team ID from teams.list; omit for global policies", "opsgenie.teams.list"
    )
}

_POLICY_CAPS = [
    _cap(
        "opsgenie.policies.list_alert_policies",
        "List alert policies, global or for a team",
        _TEAM_FILTER,
    ),
    _cap(
        "opsgenie.policies.list_notification_policies",
        "List notification policies of a team",
        {"team_id": _from("Team ID from teams.list", "opsgenie.teams.list")},
        ("team_id",),
    ),
    _cap(
        "opsgenie.policies.get",
        "Get an alert or notification policy with its filter and actions",
        _POLICY,
        ("policy_id",),
    ),
    _cap(
        "opsgenie.policies.create",
        "Create an alert or notification policy",
        {**_TEAM_FILTER, **_POLICY_PROPS},
        ("type", "name"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.policies.update",
        "Replace an alert or notification policy; fields you omit are reset",
        {**_POLICY, **_POLICY_PROPS},
        ("policy_id", "type", "name"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.policies.delete",
        "Delete an alert or notification policy",
        _POLICY,
        ("policy_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.policies.enable",
        "Turn a policy on so it applies to new alerts",
        _POLICY,
        ("policy_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.policies.disable",
        "Turn a policy off so it no longer applies to new alerts",
        _POLICY,
        ("policy_id",),
        scope="configuration",
    ),
    _cap(
        "opsgenie.policies.change_order",
        "Move a policy to a new position",
        {**_POLICY, "target_index": _int("New zero based position", minimum=0)},
        ("policy_id", "target_index"),
        scope="configuration",
    ),
]

_MAINTENANCE_PROPS = {
    "description": _s("Maintenance description"),
    "time_type": _enum(
        "Duration type",
        ["for-5-minutes", "for-30-minutes", "for-1-hour", "indefinitely", "schedule"],
    ),
    "start_date": _s("Start, ISO 8601; required when time_type is schedule"),
    "end_date": _s("End, ISO 8601; required when time_type is schedule"),
    "rules": _objs("Rules as {state: enabled or disabled, entity: {id, type}}"),
}

_MAINTENANCE_CAPS = [
    _cap(
        "opsgenie.maintenance.list",
        "List maintenance windows: all, past or non-expired",
        {"type": _enum("Which windows to list", ["all", "past", "non-expired"])},
    ),
    _cap(
        "opsgenie.maintenance.get",
        "Get a maintenance window with its time range and rules",
        _MAINTENANCE,
        ("maintenance_id",),
    ),
    _cap(
        "opsgenie.maintenance.create",
        "Create a maintenance window that pauses integrations or policies",
        _MAINTENANCE_PROPS,
        ("time_type", "rules"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.maintenance.update",
        "Replace a maintenance window's time range and rules",
        {**_MAINTENANCE, **_MAINTENANCE_PROPS},
        ("maintenance_id", "time_type", "rules"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.maintenance.delete",
        "Delete a maintenance window",
        _MAINTENANCE,
        ("maintenance_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.maintenance.cancel",
        "Cancel an active or scheduled maintenance window",
        _MAINTENANCE,
        ("maintenance_id",),
        scope="configuration",
        destructive=True,
    ),
]

_SERVICE_PROPS = {
    "name": _s("Service name"),
    "description": _s("Service description"),
    "visibility": _enum("Who can see the service", ["TEAM_MEMBERS", "OPSGENIE_USERS"]),
    "tags": _strs("Service tags"),
}
_INCIDENT_RULE = {"rule_id": _s("Incident rule ID from services.list_incident_rules")}
_INCIDENT_RULE_PROPS = {
    "condition_match_type": _enum(
        "How conditions combine",
        ["match-all", "match-any-condition", "match-all-conditions"],
    ),
    "conditions": _objs("Conditions as {field, operation, expectedValue, not}"),
    "incident_properties": _obj(
        "Incident to create: message, priority, tags, stakeholderProperties"
    ),
}

_SERVICE_CAPS = [
    _cap(
        "opsgenie.services.list",
        "List services with optional query and paging, including owning team ID",
        {
            "query": _s("OpsGenie search query for services"),
            **_PAGE,
            "sort": _s("Field to sort by, such as name"),
        },
    ),
    _cap(
        "opsgenie.services.get",
        "Get a service with its owning team, description, visibility and tags",
        _SERVICE,
        ("service_id",),
    ),
    _cap(
        "opsgenie.services.create",
        "Create a service owned by a team",
        {
            "team_id": _from("Owner team ID from teams.list", "opsgenie.teams.list"),
            **_SERVICE_PROPS,
        },
        ("team_id", "name"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.services.update",
        "Update a service's name, description, visibility or tags",
        {**_SERVICE, **_SERVICE_PROPS},
        ("service_id", "name"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.services.delete",
        "Delete a service",
        _SERVICE,
        ("service_id",),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.services.list_incident_rules",
        "List incident rules of a service",
        _SERVICE,
        ("service_id",),
    ),
    _cap(
        "opsgenie.services.create_incident_rule",
        "Create an incident rule on a service",
        {**_SERVICE, **_INCIDENT_RULE_PROPS},
        ("service_id", "incident_properties"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.services.update_incident_rule",
        "Replace an incident rule on a service",
        {**_SERVICE, **_INCIDENT_RULE, **_INCIDENT_RULE_PROPS},
        ("service_id", "rule_id", "incident_properties"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.services.delete_incident_rule",
        "Delete an incident rule from a service",
        {**_SERVICE, **_INCIDENT_RULE},
        ("service_id", "rule_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.services.get_audience_template",
        "Get the responder and stakeholder audience template of a service",
        _SERVICE,
        ("service_id",),
    ),
    _cap(
        "opsgenie.services.update_audience_template",
        "Update the audience template of a service",
        {
            **_SERVICE,
            "responder": _obj("Responder audience as {teams, individuals}"),
            "stakeholder": _obj("Stakeholder audience as {individuals, condition}"),
        },
        ("service_id",),
        scope="configuration",
    ),
]

_TEMPLATE = {
    "template_id": _from(
        "Incident template ID from incident_templates.list",
        "opsgenie.incident_templates.list",
    )
}
_TEMPLATE_PROPS = {
    "name": _s("Template name"),
    "message": _s("Incident message, up to 130 characters"),
    "description": _s("Incident description"),
    "tags": _strs("Incident tags"),
    "details": _obj("Incident custom properties"),
    "priority": _PRIORITY,
    "impacted_services": _strs("Impacted service IDs from services.list"),
    "stakeholder_properties": _obj(
        "Stakeholder settings as {enable, message, description}; message is required"
    ),
}

_INCIDENT_TEMPLATE_CAPS = [
    _cap(
        "opsgenie.incident_templates.list",
        "List incident templates with paging",
        {
            "limit": _int("Max results per page, 1 to 100", minimum=1, maximum=100),
            "offset": _int("Results to skip", minimum=0),
            "order": _enum("Sort order", ["asc", "desc"]),
        },
    ),
    _cap(
        "opsgenie.incident_templates.create",
        "Create an incident template with message, priority and stakeholder text",
        _TEMPLATE_PROPS,
        ("name", "message", "priority", "stakeholder_properties"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.incident_templates.update",
        "Replace an incident template; fields you omit are reset",
        {**_TEMPLATE, **_TEMPLATE_PROPS},
        ("template_id", "name", "message", "priority", "stakeholder_properties"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.incident_templates.delete",
        "Delete an incident template",
        _TEMPLATE,
        ("template_id",),
        scope="configuration",
        destructive=True,
    ),
]

_LOG_CAPS = [
    _cap(
        "opsgenie.logs.list_files",
        "List downloadable account log files",
        {
            "marker": _s("File name to start after, from the previous page"),
            "limit": _int("Max files per page, 1 to 1000", minimum=1, maximum=1000),
        },
    ),
    _cap(
        "opsgenie.logs.get_download_url",
        "Get a temporary download URL for an account log file",
        {"file_name": _s("Log file name from logs.list_files")},
        ("file_name",),
    ),
]

_STEP = {"step_id": _s("Step ID from users.list_notification_rule_steps")}
_STEP_PROPS = {
    "contact_method": _enum(
        "Contact method to notify", ["email", "sms", "voice", "mobile"]
    ),
    "contact_to": _s("Address for the method, from users.list_contacts"),
    "send_after_minutes": _int(
        "Minutes to wait before this step; for new and assigned alert rules",
        minimum=0,
    ),
    "enabled": _bool("Set true to enable the step"),
}
_USER_SAVED_SEARCH = {
    "search_id": _from(
        "Saved user search ID or name from users.list_saved_searches",
        "opsgenie.users.list_saved_searches",
    ),
    "identifier_type": _BY_ID_OR_NAME,
}

_USER_EXTRA_CAPS = [
    _cap(
        "opsgenie.users.copy_notification_rules",
        "Copy a user's notification rules to other users",
        {
            **_USER,
            "to_users": _strs("Target usernames or IDs from users.list"),
            "rule_types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "all",
                        "new-alert",
                        "acknowledged-alert",
                        "closed-alert",
                        "assigned-alert",
                        "renotified-alert",
                        "add-note",
                        "schedule-start",
                    ],
                },
                "description": "Rule types to copy, or all",
            },
        },
        ("user_id", "to_users", "rule_types"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.users.list_notification_rule_steps",
        "List the steps of a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE},
        ("user_id", "rule_id"),
    ),
    _cap(
        "opsgenie.users.get_notification_rule_step",
        "Get a step of a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP},
        ("user_id", "rule_id", "step_id"),
    ),
    _cap(
        "opsgenie.users.create_notification_rule_step",
        "Add a step to a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP_PROPS},
        ("user_id", "rule_id", "contact_method", "contact_to", "enabled"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.update_notification_rule_step",
        "Update a step of a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP, **_STEP_PROPS},
        ("user_id", "rule_id", "step_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.delete_notification_rule_step",
        "Delete a step from a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP},
        ("user_id", "rule_id", "step_id"),
        scope="configuration",
        destructive=True,
    ),
    _cap(
        "opsgenie.users.enable_notification_rule_step",
        "Enable a step of a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP},
        ("user_id", "rule_id", "step_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.disable_notification_rule_step",
        "Disable a step of a user's notification rule",
        {**_USER, **_NOTIFICATION_RULE, **_STEP},
        ("user_id", "rule_id", "step_id"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.users.list_saved_searches",
        "List saved user searches with their IDs and names",
    ),
    _cap(
        "opsgenie.users.get_saved_search",
        "Get a saved user search",
        _USER_SAVED_SEARCH,
        ("search_id",),
    ),
    _cap(
        "opsgenie.users.delete_saved_search",
        "Delete a saved user search",
        _USER_SAVED_SEARCH,
        ("search_id",),
        scope="delete",
        destructive=True,
    ),
]

_TIMELINE_INCIDENT = {
    "incident_id": _from("Incident ID from incidents.list", "opsgenie.incidents.list")
}
_TIMELINE_ENTRY = {
    "entry_id": _s("Timeline entry ID from incidents.list_timeline_entries")
}
_CONTENT_TYPE = _enum("Format of entry content", ["plain_text"])
_TIMELINE_PROPS = {
    "content": _s("Text of the timeline entry"),
    "content_type": _CONTENT_TYPE,
    "time": _s("ISO 8601 time of the entry; defaults to now"),
}

_TIMELINE_CAPS = [
    _cap(
        "opsgenie.incidents.list_timeline_entries",
        "List timeline entries of an incident",
        {
            **_TIMELINE_INCIDENT,
            "group": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "custom",
                        "incident",
                        "responderAlert",
                        "stakeholderUpdate",
                        "statusPage",
                        "iccSessionLifecycle",
                        "iccSessionDetails",
                        "integration",
                    ],
                },
                "description": "Entry groups to include; omit for all",
            },
            "discard_hidden": _bool("Set true to leave out hidden entries"),
            "offset": _s("nextOffset value from the previous page"),
            "order": _enum("Sort order by event time", ["asc", "desc"]),
            "limit": _int("Max entries per page, 1 to 20", minimum=1, maximum=20),
            "content_type": _CONTENT_TYPE,
        },
        ("incident_id",),
    ),
    _cap(
        "opsgenie.incidents.get_timeline_entry",
        "Get a timeline entry of an incident",
        {**_TIMELINE_INCIDENT, **_TIMELINE_ENTRY, "content_type": _CONTENT_TYPE},
        ("incident_id", "entry_id"),
    ),
    _cap(
        "opsgenie.incidents.add_timeline_entry",
        "Add a custom entry to an incident timeline",
        {**_TIMELINE_INCIDENT, **_TIMELINE_PROPS},
        ("incident_id", "content"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.update_timeline_entry",
        "Update a custom entry on an incident timeline",
        {**_TIMELINE_INCIDENT, **_TIMELINE_ENTRY, **_TIMELINE_PROPS},
        ("incident_id", "entry_id"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.delete_timeline_entry",
        "Delete an entry from an incident timeline",
        {**_TIMELINE_INCIDENT, **_TIMELINE_ENTRY},
        ("incident_id", "entry_id"),
        scope="create",
        destructive=True,
    ),
    _cap(
        "opsgenie.incidents.hide_timeline_entry",
        "Hide an entry on an incident timeline",
        {**_TIMELINE_INCIDENT, **_TIMELINE_ENTRY},
        ("incident_id", "entry_id"),
        scope="create",
    ),
    _cap(
        "opsgenie.incidents.unhide_timeline_entry",
        "Show a hidden entry on an incident timeline again",
        {**_TIMELINE_INCIDENT, **_TIMELINE_ENTRY},
        ("incident_id", "entry_id"),
        scope="create",
    ),
]

_SERVICE_TEMPLATE = {
    "template_id": _s("Template ID from services.list_incident_templates")
}
_SERVICE_TEMPLATE_PROPS = {
    "name": _s("Template name"),
    "incident_properties": _obj(
        "Incident fields: message, priority, description, tags, details"
    ),
}

_SERVICE_TEMPLATE_CAPS = [
    _cap(
        "opsgenie.services.list_incident_templates",
        "List incident templates of a service",
        _SERVICE,
        ("service_id",),
    ),
    _cap(
        "opsgenie.services.create_incident_template",
        "Create an incident template on a service",
        {**_SERVICE, **_SERVICE_TEMPLATE_PROPS},
        ("service_id", "name", "incident_properties"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.services.update_incident_template",
        "Replace an incident template on a service",
        {**_SERVICE, **_SERVICE_TEMPLATE, **_SERVICE_TEMPLATE_PROPS},
        ("service_id", "template_id", "name", "incident_properties"),
        scope="configuration",
    ),
    _cap(
        "opsgenie.services.delete_incident_template",
        "Delete an incident template from a service",
        {**_SERVICE, **_SERVICE_TEMPLATE},
        ("service_id", "template_id"),
        scope="configuration",
        destructive=True,
    ),
]

_DEPLOYMENT = {
    "deployment_id": _s("Deployment ID, or external ID or pipelines UUID per type"),
    "identifier_type": _enum(
        "How deployment_id is read; omit for the deployment ID", ["api", "pipelines"]
    ),
}
_DEPLOYMENT_STATE = _enum(
    "Deployment state", ["initial", "started", "successful", "failed"]
)
_DEPLOYMENT_PROPS = {
    "message": _s("Short deployment message"),
    "description": _s("Deployment description"),
    "external_id": _s("Your own ID for the deployment, used to look it up later"),
    "external_link": _s("Link to the deployment in your CI or CD tool"),
    "started_at": _s("ISO 8601 time the deployment started"),
}

_DEPLOYMENT_CAPS = [
    _cap(
        "opsgenie.deployments.create",
        "Record a deployment of Bitbucket Cloud releases",
        {
            "state": _DEPLOYMENT_STATE,
            "environment_type": _enum(
                "Environment type", ["Test", "Staging", "Production"]
            ),
            "environment_id": _s("Your ID for the target environment"),
            "environment_name": _s("Display name of the target environment"),
            "releases": _objs(
                "Releases as {type: bbc, repository: {workspace, repoSlug}, commit}"
            ),
            "completed_at": _s("ISO 8601 time the deployment completed"),
            **_DEPLOYMENT_PROPS,
        },
        ("state", "environment_type", "environment_id", "started_at", "releases"),
        scope="create",
    ),
    _cap(
        "opsgenie.deployments.get",
        "Get a deployment with its state, environment and releases",
        _DEPLOYMENT,
        ("deployment_id",),
    ),
    _cap(
        "opsgenie.deployments.search",
        "Search deployments of services",
        {
            "service_ids": _strs("Service IDs from services.list"),
            "environment_ids": _strs("Environment IDs used when recording deployments"),
            "start_time": _s("ISO 8601 start of the time window"),
            "end_time": _s("ISO 8601 end of the time window"),
            "pagination_key": _int("Start index from the previous page", minimum=0),
            "limit": _int("Max results per page", minimum=1),
        },
        ("service_ids",),
    ),
    _cap(
        "opsgenie.deployments.get_request_status",
        "Get the processing status of an asynchronous deployment request",
        {"request_id": _s("requestId returned by a deployment write capability")},
        ("request_id",),
    ),
    _cap(
        "opsgenie.deployments.update_state",
        "Update the state of a deployment",
        {
            **_DEPLOYMENT,
            "state": _DEPLOYMENT_STATE,
            "completed_at": _s("ISO 8601 time the deployment reached this state"),
        },
        ("deployment_id", "state", "completed_at"),
        scope="create",
    ),
    _cap(
        "opsgenie.deployments.update",
        "Update details of an API created deployment",
        {**_DEPLOYMENT, **_DEPLOYMENT_PROPS},
        ("deployment_id",),
        scope="create",
    ),
]

CAPABILITIES.extend(
    _ALERT_CAPS
    + _INCIDENT_CAPS
    + _HEARTBEAT_CAPS
    + _TEAM_CAPS
    + _USER_CAPS
    + _ROLE_CAPS
    + _SCHEDULE_CAPS
    + _ESCALATION_CAPS
    + _FORWARDING_CAPS
    + _INTEGRATION_CAPS
    + _POLICY_CAPS
    + _MAINTENANCE_CAPS
    + _SERVICE_CAPS
    + _INCIDENT_TEMPLATE_CAPS
    + _LOG_CAPS
    + _USER_EXTRA_CAPS
    + _TIMELINE_CAPS
    + _SERVICE_TEMPLATE_CAPS
    + _DEPLOYMENT_CAPS
)

for _cap_decl in CAPABILITIES:
    for _option in _cap_decl.get("scope_options", []):
        _option["capabilities"] = [
            c["capability_id"]
            for c in CAPABILITIES
            if _option["scope"] in c.get("required_scopes", [])
        ]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
