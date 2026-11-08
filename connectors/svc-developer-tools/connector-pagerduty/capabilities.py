"""PagerDuty capability declarations for the REST API v2 and Events API v2."""

CAPABILITIES = [
    # --- Identity / Verify ---
    {
        "capability_id": "pagerduty.get_current_user",
        "provider": "pagerduty",
        "description": "Get the authenticated user; used to verify credentials and as the From header on writes",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    # --- Incidents ---
    {
        "capability_id": "pagerduty.incidents.list",
        "provider": "pagerduty",
        "description": "List incidents with optional filtering by status, service, urgency, and date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "statuses": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["triggered", "acknowledged", "resolved"],
                    },
                    "description": "Filter by incident statuses",
                },
                "service_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by service IDs",
                },
                "urgencies": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["high", "low"]},
                    "description": "Filter by urgency levels",
                },
                "since": {
                    "type": "string",
                    "description": "Start of date range (ISO 8601)",
                },
                "until": {
                    "type": "string",
                    "description": "End of date range (ISO 8601)",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "incident_number:asc",
                        "incident_number:desc",
                        "created_at:asc",
                        "created_at:desc",
                    ],
                },
            },
        },
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Read all PagerDuty account data, including users and audit logs",
                "capabilities": [
                    "pagerduty.incidents.list",
                    "pagerduty.incidents.get",
                    "pagerduty.services.list",
                    "pagerduty.services.get",
                    "pagerduty.escalation_policies.list",
                    "pagerduty.escalation_policies.get",
                    "pagerduty.schedules.list",
                    "pagerduty.schedules.get_on_call",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "pagerduty.incidents.get",
        "provider": "pagerduty",
        "description": "Get details of a specific incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "Incident ID"},
            },
            "required": ["incident_id"],
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.incidents.create",
        "provider": "pagerduty",
        "destructive": True,
        "description": "Create a new incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Incident title"},
                "service_id": {
                    "type": "string",
                    "description": "ID of the service to create the incident on",
                },
                "urgency": {
                    "type": "string",
                    "enum": ["high", "low"],
                    "description": "Incident urgency",
                },
                "body": {
                    "type": "string",
                    "description": "Detailed incident description",
                },
                "escalation_policy_id": {
                    "type": "string",
                    "description": "Escalation policy ID to use",
                },
                "priority_id": {
                    "type": "string",
                    "description": "Priority ID for the incident",
                },
            },
            "required": ["title", "service_id"],
        },
        "required_scopes": ["write"],
        "scope_options": [
            {
                "scope": "write",
                "label": "Create, change, and delete any PagerDuty account resource",
                "capabilities": [
                    "pagerduty.incidents.create",
                    "pagerduty.incidents.update",
                    "pagerduty.incidents.add_note",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "pagerduty.incidents.update",
        "provider": "pagerduty",
        "destructive": True,
        "description": "Update an incident (acknowledge, resolve, reassign, change urgency)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "Incident ID"},
                "status": {
                    "type": "string",
                    "enum": ["acknowledged", "resolved"],
                    "description": "New incident status",
                },
                "urgency": {
                    "type": "string",
                    "enum": ["high", "low"],
                    "description": "New urgency level",
                },
                "title": {"type": "string", "description": "Updated incident title"},
                "escalation_policy_id": {
                    "type": "string",
                    "description": "New escalation policy ID",
                },
                "assignee_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "User IDs to reassign the incident to",
                },
            },
            "required": ["incident_id"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "pagerduty.incidents.add_note",
        "provider": "pagerduty",
        "destructive": True,
        "description": "Add a note to an incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string", "description": "Incident ID"},
                "content": {"type": "string", "description": "Note content"},
            },
            "required": ["incident_id", "content"],
        },
        "required_scopes": ["write"],
    },
    # --- Services ---
    {
        "capability_id": "pagerduty.services.list",
        "provider": "pagerduty",
        "description": "List services with optional search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query to filter services by name",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.services.get",
        "provider": "pagerduty",
        "description": "Get details of a specific service",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "service_id": {"type": "string", "description": "Service ID"},
            },
            "required": ["service_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Escalation Policies ---
    {
        "capability_id": "pagerduty.escalation_policies.list",
        "provider": "pagerduty",
        "description": "List escalation policies with optional search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query to filter policies by name",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.escalation_policies.get",
        "provider": "pagerduty",
        "description": "Get details of a specific escalation policy including rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": {"type": "string", "description": "Escalation policy ID"},
            },
            "required": ["policy_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Schedules / On-Call ---
    {
        "capability_id": "pagerduty.schedules.list",
        "provider": "pagerduty",
        "description": "List on-call schedules with optional search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query to filter schedules by name",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.schedules.get_on_call",
        "provider": "pagerduty",
        "description": "Get current on-call users, optionally filtered by schedule or escalation policy",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by schedule IDs",
                },
                "escalation_policy_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by escalation policy IDs",
                },
                "since": {
                    "type": "string",
                    "description": "Start of on-call window (ISO 8601)",
                },
                "until": {
                    "type": "string",
                    "description": "End of on-call window (ISO 8601)",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["read"],
    },
    # --- Change Events ---
    {
        "capability_id": "pagerduty.change_events.create",
        "provider": "pagerduty",
        "destructive": True,
        "description": "Submit a change event (deployment, config change) via the Events API v2",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "Summary of the change"},
                "routing_key": {
                    "type": "string",
                    "description": "Integration routing key for the service",
                },
                "timestamp": {
                    "type": "string",
                    "description": "ISO 8601 timestamp of the change",
                },
                "source": {
                    "type": "string",
                    "description": "Source of the change (e.g. deployment tool name)",
                },
                "custom_details": {
                    "type": "object",
                    "description": "Additional structured details about the change",
                },
            },
            "required": ["summary", "routing_key"],
        },
        # change_events.create is an Events API v2 endpoint authenticated by a
        # per-integration routing_key passed at runtime — it doesn't consume
        # the user's OAuth token, so no scope is required.
        "required_scopes": [],
    },
    # --- Users ---
    {
        "capability_id": "pagerduty.users.list",
        "provider": "pagerduty",
        "description": "List users in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "team_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.teams.list",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.users.get",
        "provider": "pagerduty",
        "description": "Get a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "x-enum-from": "pagerduty.users.list",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Teams ---
    {
        "capability_id": "pagerduty.teams.list",
        "provider": "pagerduty",
        "description": "List teams",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.teams.get",
        "provider": "pagerduty",
        "description": "Get a team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": {
                    "type": "string",
                    "x-enum-from": "pagerduty.teams.list",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": ["read"],
    },
    # --- On-Call ---
    {
        "capability_id": "pagerduty.oncalls.list",
        "provider": "pagerduty",
        "description": "List who's on-call across schedules/policies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.schedules.list",
                },
                "escalation_policy_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.escalation_policies.list",
                },
                "user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.users.list",
                },
                "since": {"type": "string"},
                "until": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
                "earliest": {"type": "boolean"},
            },
        },
        "required_scopes": ["read"],
    },
    # --- Log Entries ---
    {
        "capability_id": "pagerduty.log_entries.list",
        "provider": "pagerduty",
        "description": "List incident lifecycle log entries (audit-trail surface)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "since": {"type": "string"},
                "until": {"type": "string"},
                "is_overview": {"type": "boolean"},
                "team_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.teams.list",
                },
                "time_zone": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.log_entries.get",
        "provider": "pagerduty",
        "description": "Get a log entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "log_entry_id": {
                    "type": "string",
                    "x-enum-from": "pagerduty.log_entries.list",
                },
            },
            "required": ["log_entry_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Notifications ---
    {
        "capability_id": "pagerduty.notifications.list",
        "provider": "pagerduty",
        "description": "List notification deliveries (who got paged when)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "since": {"type": "string"},
                "until": {"type": "string"},
                "filter": {"type": "string"},
                "time_zone": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
            "required": ["since", "until"],
        },
        "required_scopes": ["read"],
    },
    # --- Priorities ---
    {
        "capability_id": "pagerduty.priorities.list",
        "provider": "pagerduty",
        "description": "List incident priorities (P1/P2/...) usable in incidents.create",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
    },
    # --- Incidents (extras) ---
    {
        "capability_id": "pagerduty.incidents.snooze",
        "provider": "pagerduty",
        "description": "Snooze an incident for a duration (seconds). Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "x-enum-from": "pagerduty.incidents.list",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Snooze duration in seconds",
                },
            },
            "required": ["incident_id", "duration"],
        },
        "required_scopes": ["write"],
    },
    {
        "capability_id": "pagerduty.incidents.list_alerts",
        "provider": "pagerduty",
        "description": "List alerts attached to an incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "x-enum-from": "pagerduty.incidents.list",
                },
                "statuses": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["triggered", "resolved"]},
                },
                "alert_key": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
            "required": ["incident_id"],
        },
        "required_scopes": ["read"],
    },
    # --- Maintenance Windows ---
    {
        "capability_id": "pagerduty.maintenance_windows.list",
        "provider": "pagerduty",
        "description": "List maintenance windows",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": ["past", "future", "ongoing", "open", "all"],
                },
                "service_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.services.list",
                },
                "team_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.teams.list",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                "offset": {"type": "integer", "minimum": 0},
            },
        },
        "required_scopes": ["read"],
    },
    {
        "capability_id": "pagerduty.maintenance_windows.create",
        "provider": "pagerduty",
        "description": "Open a maintenance window on services. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {"type": "string"},
                "end_time": {"type": "string"},
                "services": {
                    "type": "array",
                    "items": {"type": "string"},
                    "x-enum-from": "pagerduty.services.list",
                },
                "description": {"type": "string"},
            },
            "required": ["start_time", "end_time", "services"],
        },
        "required_scopes": ["write"],
    },
]


def _cap(capability_id, description, properties=None, required=(), *, write=False):
    cap = {
        "capability_id": capability_id,
        "provider": "pagerduty",
        "description": description,
        "parameter_schema": {"type": "object", "properties": properties or {}},
        "required_scopes": ["write" if write else "read"],
    }
    if required:
        cap["parameter_schema"]["required"] = list(required)
    if write:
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


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _bool(description):
    return {"type": "boolean", "description": description}


def _list(description, source=None, enum=None):
    items = {"type": "string"}
    if enum:
        items["enum"] = list(enum)
    prop = {"type": "array", "items": items, "description": description}
    if source:
        prop["x-enum-from"] = source
    return prop


def _obj(description):
    return {"type": "object", "description": description}


def _objs(description, properties=None, required=()):
    items = {"type": "object"}
    if properties:
        items["properties"] = properties
    if required:
        items["required"] = list(required)
    return {"type": "array", "items": items, "description": description}


_PAGE = {
    "limit": _int("Max results per page, 1 to 100", minimum=1, maximum=100),
    "offset": _int(
        "Results to skip; use offset plus limit from the last page", minimum=0
    ),
    "total": _bool("Set true to include the total result count"),
}
_OFFSET_PAGE = {k: _PAGE[k] for k in ("limit", "offset")}
_CURSOR = {
    "limit": _int("Max results per page", minimum=1, maximum=100),
    "cursor": _s("Cursor from next_cursor in the previous response"),
}
_SINCE = _s("Start of the time range, ISO 8601")
_UNTIL = _s("End of the time range, ISO 8601")
_TIME_ZONE = _s("IANA time zone for rendered times, such as America/New_York")
_AUDIT = {"since": _SINCE, "until": _UNTIL, **_CURSOR}

_INCIDENT = _from("Incident ID from incidents.list", "pagerduty.incidents.list")
_SERVICE = _from("Service ID from services.list", "pagerduty.services.list")
_POLICY = _from(
    "Escalation policy ID from escalation_policies.list",
    "pagerduty.escalation_policies.list",
)
_SCHEDULE = _from("Schedule ID from schedules.list", "pagerduty.schedules.list")
_USER = _from("User ID from users.list", "pagerduty.users.list")
_TEAM = _from("Team ID from teams.list", "pagerduty.teams.list")
_TEAMS = _list("Team IDs from teams.list", "pagerduty.teams.list")
_SERVICES = _list("Service IDs from services.list", "pagerduty.services.list")
_BUSINESS_SERVICE = _from(
    "Business service ID from business_services.list",
    "pagerduty.business_services.list",
)
_INCIDENT_TYPE = _from(
    "Incident type ID or name from incident_types.list",
    "pagerduty.incident_types.list",
)
_FIELD = _from(
    "Custom field ID from incident_types.list_custom_fields",
    "pagerduty.incident_types.list_custom_fields",
)
_FIELD_OPTION = _from(
    "Field option ID from incident_types.list_field_options",
    "pagerduty.incident_types.list_field_options",
)
_CONTACT_METHOD_REF = {
    "type": "object",
    "description": "Contact method reference: id from users.list_contact_methods and its type",
    "properties": {
        "id": _s("Contact method ID from users.list_contact_methods"),
        "type": _s(
            "Reference type for the contact method",
            enum=[
                "email_contact_method_reference",
                "phone_contact_method_reference",
                "push_notification_contact_method_reference",
                "sms_contact_method_reference",
            ],
        ),
    },
    "required": ["id", "type"],
}
_SUBSCRIBERS = _objs(
    "Users or teams to subscribe, each with subscriber_id and subscriber_type",
    {
        "subscriber_id": _s("User ID or team ID"),
        "subscriber_type": _s("Kind of subscriber", enum=["user", "team"]),
    },
    ("subscriber_id", "subscriber_type"),
)
_SUBSCRIBABLES = _objs(
    "Incidents or business services, each with subscribable_id and subscribable_type",
    {
        "subscribable_id": _s("Incident ID or business service ID"),
        "subscribable_type": _s(
            "Kind of entity", enum=["incident", "business_service"]
        ),
    },
    ("subscribable_id", "subscribable_type"),
)
_CUSTOM_FIELD_VALUES = _objs(
    "Field values to set, each with the field name or id and a value",
    {
        "id": _s("Custom field ID"),
        "name": _s("Custom field name"),
        "value": {"description": "New value; type must match the field data_type"},
    },
    ("value",),
)
_INCIDENT_INCLUDE = _list(
    "Related objects to embed in each result",
    enum=["incidents", "services", "channels", "teams"],
)
_ADDITIONAL_FIELDS = _list(
    "Extra fields to compute for each business service",
    enum=["services.highest_impacting_priority", "total_impacted_count"],
)

_INCIDENT_CAPS = [
    _cap(
        "pagerduty.incidents.bulk_update",
        "Acknowledge, resolve, or reprioritize several incidents in one call",
        {
            "incident_ids": _list(
                "Incident IDs from incidents.list", "pagerduty.incidents.list"
            ),
            "status": _s("New status", enum=["acknowledged", "resolved"]),
            "urgency": _s("New urgency", enum=["high", "low"]),
            "resolution": _s("Resolution note added when resolving"),
            "escalation_level": _int(
                "Escalation level to move the incidents to", minimum=1
            ),
        },
        ("incident_ids",),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.merge",
        "Merge source incidents into a target incident",
        {
            "incident_id": _from(
                "Target incident ID from incidents.list", "pagerduty.incidents.list"
            ),
            "source_incident_ids": _list(
                "Incident IDs to merge in, from incidents.list",
                "pagerduty.incidents.list",
            ),
        },
        ("incident_id", "source_incident_ids"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.get_alert",
        "Get one alert on an incident",
        {
            "incident_id": _INCIDENT,
            "alert_id": _from(
                "Alert ID from incidents.list_alerts", "pagerduty.incidents.list_alerts"
            ),
        },
        ("incident_id", "alert_id"),
    ),
    _cap(
        "pagerduty.incidents.update_alert",
        "Resolve an alert or move it to another incident",
        {
            "incident_id": _INCIDENT,
            "alert_id": _from(
                "Alert ID from incidents.list_alerts", "pagerduty.incidents.list_alerts"
            ),
            "status": _s("New alert status", enum=["resolved", "triggered"]),
            "target_incident_id": _from(
                "Incident ID to move the alert to, from incidents.list",
                "pagerduty.incidents.list",
            ),
        },
        ("incident_id", "alert_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.bulk_update_alerts",
        "Resolve or retrigger several alerts on an incident",
        {
            "incident_id": _INCIDENT,
            "alert_ids": _list(
                "Alert IDs from incidents.list_alerts",
                "pagerduty.incidents.list_alerts",
            ),
            "status": _s("New alert status", enum=["resolved", "triggered"]),
        },
        ("incident_id", "alert_ids", "status"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.list_business_service_impacts",
        "List business services impacted by an incident",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.set_business_service_impact",
        "Mark whether an incident impacts a business service",
        {
            "incident_id": _INCIDENT,
            "business_service_id": _BUSINESS_SERVICE,
            "relation": _s("Impact relation", enum=["impacted", "not_impacted"]),
        },
        ("incident_id", "business_service_id", "relation"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.get_custom_field_values",
        "Get custom field values on an incident",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.set_custom_field_values",
        "Set custom field values on an incident",
        {"incident_id": _INCIDENT, "custom_fields": _CUSTOM_FIELD_VALUES},
        ("incident_id", "custom_fields"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.list_log_entries",
        "List the log entries (timeline) of one incident",
        {
            "incident_id": _INCIDENT,
            "since": _SINCE,
            "until": _UNTIL,
            "time_zone": _TIME_ZONE,
            "is_overview": _bool("Set true to return only the most important changes"),
            "include": _INCIDENT_INCLUDE,
            **_PAGE,
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.list_notes",
        "List notes on an incident",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.update_note",
        "Edit a note on an incident",
        {
            "incident_id": _INCIDENT,
            "note_id": _from(
                "Note ID from incidents.list_notes", "pagerduty.incidents.list_notes"
            ),
            "content": _s("New note text"),
        },
        ("incident_id", "note_id", "content"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.delete_note",
        "Delete a note from an incident",
        {
            "incident_id": _INCIDENT,
            "note_id": _from(
                "Note ID from incidents.list_notes", "pagerduty.incidents.list_notes"
            ),
        },
        ("incident_id", "note_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.get_outlier",
        "Check whether an incident is an outlier for its service",
        {
            "incident_id": _INCIDENT,
            "since": _SINCE,
            "additional_details": _list("Extra details to embed", enum=["incident"]),
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.list_past",
        "List past incidents similar to this one",
        {
            "incident_id": _INCIDENT,
            "limit": _int("Max results, 1 to 999", minimum=1, maximum=999),
            "total": _bool("Set true to include the total result count"),
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.list_related",
        "List incidents related to this one",
        {
            "incident_id": _INCIDENT,
            "additional_details": _list("Extra details to embed", enum=["incident"]),
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.list_related_change_events",
        "Find recent deploys and other change events that may have caused an incident",
        {
            "incident_id": _INCIDENT,
            "limit": _int("Max results", minimum=1, maximum=100),
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.get_scribe_transcripts",
        "Get PagerDuty Scribe call transcripts for an incident",
        {
            "incident_id": _INCIDENT,
            "format": _s("Transcript format", enum=["enhanced", "raw"]),
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.create_status_update",
        "Post a status update to an incident's stakeholders",
        {
            "incident_id": _INCIDENT,
            "message": _s("Status update text"),
            "subject": _s("Email subject for the update"),
            "html_message": _s("HTML email body for the update"),
        },
        ("incident_id", "message"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.list_status_update_subscribers",
        "List users and teams subscribed to an incident's status updates",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incidents.add_status_update_subscribers",
        "Subscribe users or teams to an incident's status updates",
        {"incident_id": _INCIDENT, "subscribers": _SUBSCRIBERS},
        ("incident_id", "subscribers"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.remove_status_update_subscribers",
        "Unsubscribe users or teams from an incident's status updates",
        {"incident_id": _INCIDENT, "subscribers": _SUBSCRIBERS},
        ("incident_id", "subscribers"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.create_responder_request",
        "Ask more users or escalation policies to respond to an incident",
        {
            "incident_id": _INCIDENT,
            "requester_id": _from(
                "User ID of the requester, from users.list", "pagerduty.users.list"
            ),
            "message": _s("Message sent to the requested responders"),
            "user_ids": _list(
                "User IDs to request, from users.list", "pagerduty.users.list"
            ),
            "escalation_policy_ids": _list(
                "Escalation policy IDs to request, from escalation_policies.list",
                "pagerduty.escalation_policies.list",
            ),
        },
        ("incident_id", "requester_id", "message"),
        write=True,
    ),
    _cap(
        "pagerduty.incidents.cancel_responder_requests",
        "Cancel pending responder requests on an incident",
        {
            "incident_id": _INCIDENT,
            "requester_id": _from(
                "User ID of the requester, from users.list", "pagerduty.users.list"
            ),
            "user_ids": _list(
                "User IDs whose requests to cancel", "pagerduty.users.list"
            ),
            "escalation_policy_ids": _list(
                "Escalation policy IDs whose requests to cancel",
                "pagerduty.escalation_policies.list",
            ),
        },
        ("incident_id", "requester_id"),
        write=True,
    ),
]

_REVIEW_STATUSES = ["started", "in_review", "completed"]
_INCIDENT_REVIEW_CAPS = [
    _cap(
        "pagerduty.incident_reviews.list",
        "List incident reviews (postmortems) across the account",
        {
            "status": _list("Only reviews in these statuses", enum=_REVIEW_STATUSES),
            "status_not": _list(
                "Exclude reviews in these statuses", enum=_REVIEW_STATUSES
            ),
            "created_since": _s("Only reviews created after this ISO 8601 time"),
            "created_until": _s("Only reviews created before this ISO 8601 time"),
            "has_open_action_items": _bool("Only reviews with open action items"),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.incident_reviews.list_all_action_items",
        "List action items across all incident reviews",
        {
            "assignee": _list(
                "Only items assigned to these user IDs", "pagerduty.users.list"
            ),
            "status": _list("Only items in these statuses"),
            "created_since": _s("Only items created after this ISO 8601 time"),
            "created_until": _s("Only items created before this ISO 8601 time"),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.incident_reviews.get",
        "Get an incident's post-incident review: title, owner, and status",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incident_reviews.create",
        "Start a review for an incident",
        {
            "incident_id": _INCIDENT,
            "title": _s("Review title"),
            "owner_user_id": _from(
                "Review owner's user ID, from users.list", "pagerduty.users.list"
            ),
        },
        ("incident_id", "title"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_reviews.update",
        "Rename an incident review or change its status",
        {
            "incident_id": _INCIDENT,
            "title": _s("New review title"),
            "status": _s("New review status", enum=_REVIEW_STATUSES),
        },
        ("incident_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_reviews.list_action_items",
        "List action items on an incident's review",
        {"incident_id": _INCIDENT, **_CURSOR},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.incident_reviews.add_marker",
        "Add a marker to an incident review timeline",
        {
            "incident_id": _INCIDENT,
            "title": _s("Marker title"),
            "type": _s("Marker type label"),
            "notes": _list("Notes attached to the marker"),
        },
        ("incident_id", "title", "notes"),
        write=True,
    ),
]

_FIELD_TYPES = [
    "single_value",
    "single_value_fixed",
    "multi_value",
    "multi_value_fixed",
]
_FIELD_OPTION_DATA = {
    "type": "object",
    "description": "Option value with its data_type, such as string",
    "properties": {
        "data_type": _s("Data type of the option value, such as string"),
        "value": _s("Option value"),
    },
    "required": ["data_type", "value"],
}
_INCIDENT_TYPE_CAPS = [
    _cap(
        "pagerduty.incident_types.list",
        "List incident types and their parents, filtered by enabled state",
        {"filter": _s("Which types to return", enum=["enabled", "disabled", "all"])},
    ),
    _cap(
        "pagerduty.incident_types.get",
        "Get an incident type's display name, parent, and enabled state",
        {"type_id_or_name": _INCIDENT_TYPE},
        ("type_id_or_name",),
    ),
    _cap(
        "pagerduty.incident_types.create",
        "Add an incident type under a parent type, such as security_incident",
        {
            "name": _s("Unique machine name for the type"),
            "display_name": _s("Name shown in the PagerDuty UI"),
            "parent_type": _s(
                "Parent incident type ID or name from incident_types.list"
            ),
            "enabled": _bool("Whether the type can be used"),
            "description": _s("Type description"),
        },
        ("name", "display_name", "parent_type"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.update",
        "Rename, describe, enable, or disable an incident type",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "display_name": _s("Name shown in the PagerDuty UI"),
            "enabled": _bool("Whether the type can be used"),
            "description": _s("Type description"),
        },
        ("type_id_or_name",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.list_custom_fields",
        "List custom fields on an incident type",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "include": _list("Related objects to embed", enum=["field_options"]),
        },
        ("type_id_or_name",),
    ),
    _cap(
        "pagerduty.incident_types.get_custom_field",
        "Get a custom field on an incident type",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "include": _list("Related objects to embed", enum=["field_options"]),
        },
        ("type_id_or_name", "field_id"),
    ),
    _cap(
        "pagerduty.incident_types.create_custom_field",
        "Add a custom field to an incident type",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "name": _s("Unique machine name for the field"),
            "display_name": _s("Name shown in the PagerDuty UI"),
            "data_type": _s(
                "Value type",
                enum=["boolean", "integer", "float", "string", "datetime", "url"],
            ),
            "field_type": _s("Single or multi value, fixed or free", enum=_FIELD_TYPES),
            "description": _s("Field description"),
            "enabled": _bool("Whether the field is shown"),
            "default_value": _s("Default value for new incidents"),
            "field_options": _objs("Options for fixed fields, each with a data object"),
        },
        ("type_id_or_name", "name", "display_name", "data_type", "field_type"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.update_custom_field",
        "Update a custom field on an incident type",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "display_name": _s("Name shown in the PagerDuty UI"),
            "description": _s("Field description"),
            "enabled": _bool("Whether the field is shown"),
            "default_value": _s("Default value for new incidents"),
        },
        ("type_id_or_name", "field_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.delete_custom_field",
        "Delete a custom field from an incident type",
        {"type_id_or_name": _INCIDENT_TYPE, "field_id": _FIELD},
        ("type_id_or_name", "field_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.list_field_options",
        "List options of a fixed custom field",
        {"type_id_or_name": _INCIDENT_TYPE, "field_id": _FIELD},
        ("type_id_or_name", "field_id"),
    ),
    _cap(
        "pagerduty.incident_types.get_field_option",
        "Get one option of a fixed custom field",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "field_option_id": _FIELD_OPTION,
        },
        ("type_id_or_name", "field_id", "field_option_id"),
    ),
    _cap(
        "pagerduty.incident_types.create_field_option",
        "Add an option to a fixed custom field",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "data": _FIELD_OPTION_DATA,
        },
        ("type_id_or_name", "field_id", "data"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.update_field_option",
        "Change an option of a fixed custom field",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "field_option_id": _FIELD_OPTION,
            "data": _FIELD_OPTION_DATA,
        },
        ("type_id_or_name", "field_id", "field_option_id", "data"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_types.delete_field_option",
        "Remove an option from a fixed custom field",
        {
            "type_id_or_name": _INCIDENT_TYPE,
            "field_id": _FIELD,
            "field_option_id": _FIELD_OPTION,
        },
        ("type_id_or_name", "field_id", "field_option_id"),
        write=True,
    ),
]

_INTEGRATION_TYPES = [
    "aws_cloudwatch_inbound_integration",
    "cloudkick_inbound_integration",
    "event_transformer_api_inbound_integration",
    "generic_email_inbound_integration",
    "generic_events_api_inbound_integration",
    "keynote_inbound_integration",
    "nagios_inbound_integration",
    "pingdom_inbound_integration",
    "sql_monitor_inbound_integration",
    "events_api_v2_inbound_integration",
]
_INTEGRATION_FIELDS = {
    "integration_type": _s("Integration kind", enum=_INTEGRATION_TYPES),
    "name": _s("Integration name"),
    "vendor_id": _from("Vendor ID from vendors.list", "pagerduty.vendors.list"),
    "integration_email": _s("Inbound email address, for email integrations"),
    "email_incident_creation": _s(
        "When inbound email opens an incident",
        enum=[
            "on_new_email",
            "on_new_email_subject",
            "only_if_no_open_incidents",
            "use_rules",
        ],
    ),
    "email_filter_mode": _s(
        "How email filters combine",
        enum=["all-email", "or-rules-email", "and-rules-email"],
    ),
    "email_parsing_fallback": _s(
        "What to do with email that no rule matches",
        enum=["open_new_incident", "discard"],
    ),
}
_SERVICE_FIELDS = {
    "name": _s("Service name"),
    "description": _s("Service description"),
    "escalation_policy_id": _POLICY,
    "team_ids": _TEAMS,
    "auto_resolve_timeout": _int(
        "Seconds before open incidents auto resolve; null disables"
    ),
    "acknowledgement_timeout": _int("Seconds before acknowledged incidents retrigger"),
    "status": _s(
        "Service status",
        enum=["active", "warning", "critical", "maintenance", "disabled"],
    ),
    "incident_urgency_rule": _obj("Urgency rule object, constant or use_support_hours"),
    "support_hours": _obj("Support hours object: type, time_zone, days_of_week, times"),
    "scheduled_actions": _objs("Actions to run when support hours start"),
    "alert_creation": _s(
        "Whether events create alerts or incidents",
        enum=["create_incidents", "create_alerts_and_incidents"],
    ),
    "alert_grouping_parameters": _obj("Alert grouping config object: type and config"),
    "auto_pause_notifications_parameters": _obj(
        "Auto pause config object: enabled and timeout in seconds"
    ),
}
_SERVICE_CAPS = [
    _cap(
        "pagerduty.services.create",
        "Create a technical service",
        _SERVICE_FIELDS,
        ("name", "escalation_policy_id"),
        write=True,
    ),
    _cap(
        "pagerduty.services.update",
        "Update a technical service",
        {"service_id": _SERVICE, **_SERVICE_FIELDS},
        ("service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.services.delete",
        "Delete a technical service",
        {"service_id": _SERVICE},
        ("service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.services.list_audit_records",
        "List audit records (config changes) for a service",
        {"service_id": _SERVICE, **_AUDIT},
        ("service_id",),
    ),
    _cap(
        "pagerduty.services.list_change_events",
        "List change events sent to a service",
        {
            "service_id": _SERVICE,
            "since": _SINCE,
            "until": _UNTIL,
            "team_ids": _TEAMS,
            "integration_ids": _list("Integration IDs on the service"),
            **_PAGE,
        },
        ("service_id",),
    ),
    _cap(
        "pagerduty.services.get_custom_field_values",
        "Get custom field values on a service",
        {"service_id": _SERVICE},
        ("service_id",),
    ),
    _cap(
        "pagerduty.services.set_custom_field_values",
        "Set custom field values on a service",
        {"service_id": _SERVICE, "custom_fields": _CUSTOM_FIELD_VALUES},
        ("service_id", "custom_fields"),
        write=True,
    ),
    _cap(
        "pagerduty.services.list_enablements",
        "List feature enablements, such as AIOps, on a service",
        {"service_id": _SERVICE},
        ("service_id",),
    ),
    _cap(
        "pagerduty.services.update_enablement",
        "Turn a feature, such as AIOps, on or off for a service",
        {
            "service_id": _SERVICE,
            "feature_name": _s("Feature to change", enum=["aiops"]),
            "enabled": _bool("Whether the feature is on"),
        },
        ("service_id", "feature_name", "enabled"),
        write=True,
    ),
    _cap(
        "pagerduty.services.create_integration",
        "Add an inbound integration to a service; the integration key is masked",
        {"service_id": _SERVICE, **_INTEGRATION_FIELDS},
        ("service_id", "integration_type"),
        write=True,
    ),
    _cap(
        "pagerduty.services.get_integration",
        "Get an integration on a service; the integration key is masked",
        {
            "service_id": _SERVICE,
            "integration_id": _s(
                "Integration ID from services.get with include integrations"
            ),
            "include": _list("Related objects to embed", enum=["services", "vendors"]),
        },
        ("service_id", "integration_id"),
    ),
    _cap(
        "pagerduty.services.update_integration",
        "Update an integration on a service",
        {
            "service_id": _SERVICE,
            "integration_id": _s(
                "Integration ID from services.get with include integrations"
            ),
            **_INTEGRATION_FIELDS,
        },
        ("service_id", "integration_id", "integration_type"),
        write=True,
    ),
]

_ESCALATION_RULES = _objs(
    "Rules in order, each with escalation_delay_in_minutes and targets of id and type",
    {
        "escalation_delay_in_minutes": _int(
            "Minutes before escalating to the next rule"
        ),
        "targets": _objs(
            "Users or schedules to notify, each with id and type",
            {
                "id": _s("User ID or schedule ID"),
                "type": _s(
                    "Target type",
                    enum=["user_reference", "schedule_reference"],
                ),
            },
            ("id", "type"),
        ),
    },
    ("escalation_delay_in_minutes", "targets"),
)
_POLICY_FIELDS = {
    "name": _s("Policy name"),
    "description": _s("Policy description"),
    "num_loops": _int(
        "Times to repeat the rules if nobody acknowledges", minimum=0, maximum=9
    ),
    "on_call_handoff_notifications": _s(
        "When to send handoff notifications", enum=["if_has_services", "always"]
    ),
    "escalation_rules": _ESCALATION_RULES,
    "team_ids": _TEAMS,
}
_ESCALATION_POLICY_CAPS = [
    _cap(
        "pagerduty.escalation_policies.create",
        "Create an escalation policy",
        _POLICY_FIELDS,
        ("name", "escalation_rules"),
        write=True,
    ),
    _cap(
        "pagerduty.escalation_policies.update",
        "Update an escalation policy",
        {"policy_id": _POLICY, **_POLICY_FIELDS},
        ("policy_id",),
        write=True,
    ),
    _cap(
        "pagerduty.escalation_policies.delete",
        "Delete an escalation policy",
        {"policy_id": _POLICY},
        ("policy_id",),
        write=True,
    ),
    _cap(
        "pagerduty.escalation_policies.list_audit_records",
        "List audit records (config changes) for an escalation policy",
        {"policy_id": _POLICY, **_AUDIT},
        ("policy_id",),
    ),
]

_SCHEDULE_LAYERS = _objs(
    "Rotation layers, each with start, rotation_virtual_start, "
    "rotation_turn_length_seconds, users",
    {
        "name": _s("Layer name"),
        "start": _s("When the layer starts, ISO 8601"),
        "end": _s("When the layer ends, ISO 8601; omit for no end"),
        "rotation_virtual_start": _s("Effective start of the rotation, ISO 8601"),
        "rotation_turn_length_seconds": _int("Length of each on-call turn in seconds"),
        "users": _objs(
            "Users in rotation order, each {user: {id, type: user_reference}}"
        ),
        "restrictions": _objs("Time windows when the layer is active"),
    },
    ("start", "rotation_virtual_start", "rotation_turn_length_seconds", "users"),
)
_SCHEDULE_FIELDS = {
    "name": _s("Schedule name"),
    "description": _s("Schedule description"),
    "time_zone": _s("IANA time zone for the schedule, such as Europe/London"),
    "schedule_layers": _SCHEDULE_LAYERS,
    "team_ids": _TEAMS,
    "overflow": _bool("Set true to return entries that run past the time range"),
}
_SCHEDULE_CAPS = [
    _cap(
        "pagerduty.schedules.get",
        "Get a schedule with rendered on-call entries",
        {
            "schedule_id": _SCHEDULE,
            "since": _SINCE,
            "until": _UNTIL,
            "time_zone": _TIME_ZONE,
            "overflow": _bool(
                "Set true to return entries that run past the time range"
            ),
            "include_next_oncall_for_user": _from(
                "User ID to show the next on-call shift for", "pagerduty.users.list"
            ),
        },
        ("schedule_id",),
    ),
    _cap(
        "pagerduty.schedules.create",
        "Create an on-call schedule",
        _SCHEDULE_FIELDS,
        ("time_zone", "schedule_layers"),
        write=True,
    ),
    _cap(
        "pagerduty.schedules.update",
        "Replace a schedule's layers and settings",
        {"schedule_id": _SCHEDULE, **_SCHEDULE_FIELDS},
        ("schedule_id", "time_zone", "schedule_layers"),
        write=True,
    ),
    _cap(
        "pagerduty.schedules.delete",
        "Remove an on-call schedule and all of its layers",
        {"schedule_id": _SCHEDULE},
        ("schedule_id",),
        write=True,
    ),
    _cap(
        "pagerduty.schedules.preview",
        "Preview a schedule without saving it",
        {
            "since": _SINCE,
            "until": _UNTIL,
            "name": _s("Schedule name"),
            "description": _s("Schedule description"),
            "time_zone": _s("IANA time zone for the schedule, such as Europe/London"),
            "schedule_layers": _SCHEDULE_LAYERS,
            "overflow": _bool(
                "Set true to return entries that run past the time range"
            ),
        },
        ("time_zone", "schedule_layers"),
    ),
    _cap(
        "pagerduty.schedules.list_audit_records",
        "List audit records (config changes) for a schedule",
        {"schedule_id": _SCHEDULE, **_AUDIT},
        ("schedule_id",),
    ),
    _cap(
        "pagerduty.schedules.list_overrides",
        "List overrides on a schedule in a time range",
        {
            "schedule_id": _SCHEDULE,
            "since": _SINCE,
            "until": _UNTIL,
            "editable": _bool("Set true to return only overrides that can be edited"),
            "overflow": _bool("Set true to return overrides that run past the range"),
        },
        ("schedule_id", "since", "until"),
    ),
    _cap(
        "pagerduty.schedules.create_overrides",
        "Put users on call in place of the schedule for set times",
        {
            "schedule_id": _SCHEDULE,
            "overrides": _objs(
                "Overrides, each with start, end, and user {id, type: user_reference}",
                {
                    "start": _s("Override start, ISO 8601"),
                    "end": _s("Override end, ISO 8601"),
                    "user": _obj(
                        "User reference: id from users.list, type user_reference"
                    ),
                    "time_zone": _s("IANA time zone for start and end"),
                },
                ("start", "end", "user"),
            ),
        },
        ("schedule_id", "overrides"),
        write=True,
    ),
    _cap(
        "pagerduty.schedules.delete_override",
        "Remove an override from a schedule",
        {
            "schedule_id": _SCHEDULE,
            "override_id": _from(
                "Override ID from schedules.list_overrides",
                "pagerduty.schedules.list_overrides",
            ),
        },
        ("schedule_id", "override_id"),
        write=True,
    ),
    _cap(
        "pagerduty.schedules.list_users",
        "List users on call for a schedule in a time range",
        {"schedule_id": _SCHEDULE, "since": _SINCE, "until": _UNTIL},
        ("schedule_id",),
    ),
]

_USER_FIELDS = {
    "name": _s("Full name"),
    "email": _s("Login email address"),
    "time_zone": _s("IANA time zone, such as America/Chicago"),
    "color": _s("Schedule color name, such as purple"),
    "role": _s(
        "Account role",
        enum=[
            "admin",
            "limited_user",
            "observer",
            "owner",
            "read_only_user",
            "restricted_access",
            "read_only_limited_user",
            "user",
        ],
    ),
    "description": _s("Bio shown on the profile"),
    "job_title": _s("Job title"),
    "license_id": _from("License ID from licenses.list", "pagerduty.licenses.list"),
}
_CONTACT_FIELDS = {
    "contact_type": _s(
        "Kind of contact method; WhatsApp depends on account and region",
        enum=[
            "email_contact_method",
            "phone_contact_method",
            "push_notification_contact_method",
            "sms_contact_method",
            "whatsapp_contact_method",
        ],
    ),
    "label": _s("Label, such as Work or Mobile"),
    "address": _s("Email address or phone number without country code"),
    "country_code": _int("Phone country code, such as 1"),
    "send_short_email": _bool("Send abbreviated emails, for email methods"),
}
_CONTACT_METHOD = _from(
    "Contact method ID from users.list_contact_methods",
    "pagerduty.users.list_contact_methods",
)
_NOTIFICATION_RULE = _from(
    "Notification rule ID from users.list_notification_rules",
    "pagerduty.users.list_notification_rules",
)
_HANDOFF_RULE = _from(
    "Handoff rule ID from users.list_handoff_notification_rules",
    "pagerduty.users.list_handoff_notification_rules",
)
_STATUS_RULE = _from(
    "Rule ID from users.list_status_update_notification_rules",
    "pagerduty.users.list_status_update_notification_rules",
)
_NOTIFICATION_RULE_FIELDS = {
    "start_delay_in_minutes": _int(
        "Minutes after assignment before notifying", minimum=0
    ),
    "urgency": _s("Incident urgency the rule applies to", enum=["high", "low"]),
    "contact_method": _CONTACT_METHOD_REF,
}
_HANDOFF_FIELDS = {
    "handoff_type": _s(
        "Notify when going on call, off call, or both",
        enum=["both", "oncall", "offcall"],
    ),
    "notify_advance_in_minutes": _int(
        "Minutes before the handoff to notify", minimum=0
    ),
    "contact_method": _CONTACT_METHOD_REF,
}
_USER_CAPS = [
    _cap(
        "pagerduty.users.create",
        "Invite a new user",
        _USER_FIELDS,
        ("name", "email"),
        write=True,
    ),
    _cap(
        "pagerduty.users.update",
        "Update a user's profile, role, or license",
        {"user_id": _USER, **_USER_FIELDS},
        ("user_id",),
        write=True,
    ),
    _cap(
        "pagerduty.users.delete",
        "Remove a user",
        {"user_id": _USER},
        ("user_id",),
        write=True,
    ),
    _cap(
        "pagerduty.users.regenerate_private_url_key",
        "Rotate a user's calendar feed key; old feed URLs stop working at once",
        {"user_id": _USER},
        ("user_id",),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_audit_records",
        "List audit records (config changes) for a user",
        {"user_id": _USER, **_AUDIT},
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_license",
        "Get the license allocated to a user",
        {"user_id": _USER},
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.list_contact_methods",
        "List a user's contact methods",
        {"user_id": _USER},
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_contact_method",
        "Get one of a user's contact methods",
        {"user_id": _USER, "contact_method_id": _CONTACT_METHOD},
        ("user_id", "contact_method_id"),
    ),
    _cap(
        "pagerduty.users.create_contact_method",
        "Add an email, phone, SMS, or push contact method to a user",
        {"user_id": _USER, **_CONTACT_FIELDS},
        ("user_id", "contact_type", "label", "address"),
        write=True,
    ),
    _cap(
        "pagerduty.users.update_contact_method",
        "Update one of a user's contact methods",
        {"user_id": _USER, "contact_method_id": _CONTACT_METHOD, **_CONTACT_FIELDS},
        ("user_id", "contact_method_id", "contact_type"),
        write=True,
    ),
    _cap(
        "pagerduty.users.delete_contact_method",
        "Delete one of a user's contact methods",
        {"user_id": _USER, "contact_method_id": _CONTACT_METHOD},
        ("user_id", "contact_method_id"),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_notification_rules",
        "List a user's incident notification rules",
        {
            "user_id": _USER,
            "urgency": _s("Only rules for this urgency", enum=["high", "low", "all"]),
            "include": _list("Related objects to embed", enum=["contact_methods"]),
        },
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_notification_rule",
        "Get one of a user's notification rules",
        {
            "user_id": _USER,
            "notification_rule_id": _NOTIFICATION_RULE,
            "include": _list("Related objects to embed", enum=["contact_methods"]),
        },
        ("user_id", "notification_rule_id"),
    ),
    _cap(
        "pagerduty.users.create_notification_rule",
        "Add a notification rule to a user",
        {"user_id": _USER, **_NOTIFICATION_RULE_FIELDS},
        ("user_id", "start_delay_in_minutes", "urgency", "contact_method"),
        write=True,
    ),
    _cap(
        "pagerduty.users.update_notification_rule",
        "Change one of a user's notification rules",
        {
            "user_id": _USER,
            "notification_rule_id": _NOTIFICATION_RULE,
            **_NOTIFICATION_RULE_FIELDS,
        },
        (
            "user_id",
            "notification_rule_id",
            "start_delay_in_minutes",
            "urgency",
            "contact_method",
        ),
        write=True,
    ),
    _cap(
        "pagerduty.users.delete_notification_rule",
        "Delete one of a user's notification rules",
        {"user_id": _USER, "notification_rule_id": _NOTIFICATION_RULE},
        ("user_id", "notification_rule_id"),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_handoff_notification_rules",
        "List a user's on-call handoff notification rules",
        {"user_id": _USER},
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_handoff_notification_rule",
        "Get one of a user's handoff notification rules",
        {"user_id": _USER, "rule_id": _HANDOFF_RULE},
        ("user_id", "rule_id"),
    ),
    _cap(
        "pagerduty.users.create_handoff_notification_rule",
        "Add an on-call handoff notification rule to a user",
        {"user_id": _USER, **_HANDOFF_FIELDS},
        ("user_id", "handoff_type", "contact_method"),
        write=True,
    ),
    _cap(
        "pagerduty.users.update_handoff_notification_rule",
        "Change one of a user's handoff notification rules",
        {"user_id": _USER, "rule_id": _HANDOFF_RULE, **_HANDOFF_FIELDS},
        ("user_id", "rule_id", "handoff_type", "contact_method"),
        write=True,
    ),
    _cap(
        "pagerduty.users.delete_handoff_notification_rule",
        "Delete one of a user's handoff notification rules",
        {"user_id": _USER, "rule_id": _HANDOFF_RULE},
        ("user_id", "rule_id"),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_status_update_notification_rules",
        "List a user's status update notification rules",
        {
            "user_id": _USER,
            "include": _list("Related objects to embed", enum=["contact_methods"]),
        },
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_status_update_notification_rule",
        "Get one of a user's status update notification rules",
        {
            "user_id": _USER,
            "rule_id": _STATUS_RULE,
            "include": _list("Related objects to embed", enum=["contact_methods"]),
        },
        ("user_id", "rule_id"),
    ),
    _cap(
        "pagerduty.users.create_status_update_notification_rule",
        "Add a status update notification rule to a user",
        {"user_id": _USER, "contact_method": _CONTACT_METHOD_REF},
        ("user_id", "contact_method"),
        write=True,
    ),
    _cap(
        "pagerduty.users.update_status_update_notification_rule",
        "Change one of a user's status update notification rules",
        {
            "user_id": _USER,
            "rule_id": _STATUS_RULE,
            "contact_method": _CONTACT_METHOD_REF,
        },
        ("user_id", "rule_id", "contact_method"),
        write=True,
    ),
    _cap(
        "pagerduty.users.delete_status_update_notification_rule",
        "Delete one of a user's status update notification rules",
        {"user_id": _USER, "rule_id": _STATUS_RULE},
        ("user_id", "rule_id"),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_notification_subscriptions",
        "List incidents and business services a user follows",
        {"user_id": _USER},
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.subscribe",
        "Subscribe a user to incident or business service status updates",
        {"user_id": _USER, "subscribables": _SUBSCRIBABLES},
        ("user_id", "subscribables"),
        write=True,
    ),
    _cap(
        "pagerduty.users.unsubscribe",
        "Unsubscribe a user from incident or business service status updates",
        {"user_id": _USER, "subscribables": _SUBSCRIBABLES},
        ("user_id", "subscribables"),
        write=True,
    ),
    _cap(
        "pagerduty.users.list_oauth_delegations",
        "List OAuth grants a user has made to apps",
        {
            "user_id": _USER,
            "delegation_type": _s(
                "Kind of grant", enum=["mobile", "web", "integration"]
            ),
            "status": _s("Grant status", enum=["issued", "revoked"]),
            **_CURSOR,
        },
        ("user_id",),
    ),
    _cap(
        "pagerduty.users.get_oauth_delegation",
        "Get one OAuth grant a user has made",
        {
            "user_id": _USER,
            "delegation_id": _from(
                "Delegation ID from users.list_oauth_delegations",
                "pagerduty.users.list_oauth_delegations",
            ),
        },
        ("user_id", "delegation_id"),
    ),
    _cap(
        "pagerduty.oauth_delegations.delete_all",
        "Revoke all of a user's mobile or web OAuth sessions",
        {
            "user_id": _USER,
            "delegation_type": _s("Kind of grant to revoke", enum=["mobile", "web"]),
        },
        ("user_id", "delegation_type"),
        write=True,
    ),
]

_TEAM_FIELDS = {
    "name": _s("Team name"),
    "description": _s("Team description"),
    "default_role": _s("Default role for new members", enum=["manager", "none"]),
    "parent_team_id": _from("Parent team ID from teams.list", "pagerduty.teams.list"),
}
_TEAM_CAPS = [
    _cap(
        "pagerduty.teams.create",
        "Add a team with a description, parent team, and default member role",
        _TEAM_FIELDS,
        ("name",),
        write=True,
    ),
    _cap(
        "pagerduty.teams.update",
        "Rename a team or change its description, parent, or default role",
        {"team_id": _TEAM, **_TEAM_FIELDS},
        ("team_id",),
        write=True,
    ),
    _cap(
        "pagerduty.teams.delete",
        "Delete a team, optionally moving its incidents to another team",
        {
            "team_id": _TEAM,
            "reassignment_team_id": _from(
                "Team ID from teams.list to take over open incidents",
                "pagerduty.teams.list",
            ),
        },
        ("team_id",),
        write=True,
    ),
    _cap(
        "pagerduty.teams.list_audit_records",
        "List audit records (config changes) for a team",
        {"team_id": _TEAM, **_AUDIT},
        ("team_id",),
    ),
    _cap(
        "pagerduty.teams.list_members",
        "List members of a team with their roles",
        {
            "team_id": _TEAM,
            "include": _list("Related objects to embed", enum=["users"]),
            **_PAGE,
        },
        ("team_id",),
    ),
    _cap(
        "pagerduty.teams.add_user",
        "Add a user to a team or change their team role",
        {
            "team_id": _TEAM,
            "user_id": _USER,
            "role": _s("Team role", enum=["observer", "responder", "manager"]),
        },
        ("team_id", "user_id"),
        write=True,
    ),
    _cap(
        "pagerduty.teams.remove_user",
        "Remove a user from a team",
        {"team_id": _TEAM, "user_id": _USER},
        ("team_id", "user_id"),
        write=True,
    ),
    _cap(
        "pagerduty.teams.add_escalation_policy",
        "Make a team the owner of an escalation policy",
        {"team_id": _TEAM, "policy_id": _POLICY},
        ("team_id", "policy_id"),
        write=True,
    ),
    _cap(
        "pagerduty.teams.remove_escalation_policy",
        "Remove an escalation policy from a team",
        {"team_id": _TEAM, "policy_id": _POLICY},
        ("team_id", "policy_id"),
        write=True,
    ),
    _cap(
        "pagerduty.teams.list_notification_subscriptions",
        "List incidents and business services a team follows",
        {"team_id": _TEAM, **_PAGE},
        ("team_id",),
    ),
    _cap(
        "pagerduty.teams.subscribe",
        "Subscribe a team to incident or business service status updates",
        {"team_id": _TEAM, "subscribables": _SUBSCRIBABLES},
        ("team_id", "subscribables"),
        write=True,
    ),
    _cap(
        "pagerduty.teams.unsubscribe",
        "Unsubscribe a team from incident or business service status updates",
        {"team_id": _TEAM, "subscribables": _SUBSCRIBABLES},
        ("team_id", "subscribables"),
        write=True,
    ),
]

_MAINTENANCE_WINDOW = _from(
    "Maintenance window ID from maintenance_windows.list",
    "pagerduty.maintenance_windows.list",
)
_CHANGE_EVENT = _from(
    "Change event ID from change_events.list", "pagerduty.change_events.list"
)
_OPERATIONS_CAPS = [
    _cap(
        "pagerduty.log_entries.update_channel",
        "Update the channel details shown on a log entry",
        {
            "log_entry_id": _from(
                "Log entry ID from log_entries.list", "pagerduty.log_entries.list"
            ),
            "channel_type": _s("Channel type", enum=["web_trigger", "mobile"]),
            "details": _s("New channel details text"),
        },
        ("log_entry_id", "channel_type", "details"),
        write=True,
    ),
    _cap(
        "pagerduty.maintenance_windows.get",
        "Get a maintenance window's time range and the services it silences",
        {
            "maintenance_window_id": _MAINTENANCE_WINDOW,
            "include": _list(
                "Related objects to embed", enum=["teams", "services", "users"]
            ),
        },
        ("maintenance_window_id",),
    ),
    _cap(
        "pagerduty.maintenance_windows.update",
        "Change the time, description, or services of a maintenance window",
        {
            "maintenance_window_id": _MAINTENANCE_WINDOW,
            "start_time": _s("New start time, ISO 8601"),
            "end_time": _s("New end time, ISO 8601"),
            "description": _s("New description"),
            "services": _SERVICES,
        },
        ("maintenance_window_id",),
        write=True,
    ),
    _cap(
        "pagerduty.maintenance_windows.delete",
        "Delete a future maintenance window or end an ongoing one",
        {"maintenance_window_id": _MAINTENANCE_WINDOW},
        ("maintenance_window_id",),
        write=True,
    ),
    _cap(
        "pagerduty.change_events.list",
        "List change events across the account",
        {
            "since": _SINCE,
            "until": _UNTIL,
            "team_ids": _TEAMS,
            "integration_ids": _list("Integration IDs that sent the events"),
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.change_events.get",
        "Get one change event's summary, source, links, and custom details",
        {"change_event_id": _CHANGE_EVENT},
        ("change_event_id",),
    ),
    _cap(
        "pagerduty.change_events.update",
        "Replace the custom details of a change event",
        {
            "change_event_id": _CHANGE_EVENT,
            "custom_details": _obj("New custom details object"),
        },
        ("change_event_id", "custom_details"),
        write=True,
    ),
]

_BUSINESS_SERVICE_FIELDS = {
    "name": _s("Business service name"),
    "description": _s("Business service description"),
    "point_of_contact": _s("Who to contact about this service"),
    "team_id": _from("Owning team ID from teams.list", "pagerduty.teams.list"),
}
_BUSINESS_SERVICE_IDS = _list(
    "Business service IDs from business_services.list",
    "pagerduty.business_services.list",
)
_RELATIONSHIPS = _objs(
    "Dependencies, each with supporting and dependent service IDs and types",
    {
        "supporting_service_id": _s("ID of the service that is depended on"),
        "supporting_service_type": _s(
            "Supporting service kind", enum=["service", "business_service"]
        ),
        "dependent_service_id": _s("ID of the service that depends on it"),
        "dependent_service_type": _s(
            "Dependent service kind", enum=["service", "business_service"]
        ),
    },
    ("supporting_service_id", "dependent_service_id"),
)
_BUSINESS_SERVICE_CAPS = [
    _cap(
        "pagerduty.business_services.list",
        "List business services with owners and points of contact, paged",
        dict(_PAGE),
    ),
    _cap(
        "pagerduty.business_services.get",
        "Get a business service's owning team and point of contact",
        {"business_service_id": _BUSINESS_SERVICE},
        ("business_service_id",),
    ),
    _cap(
        "pagerduty.business_services.create",
        "Add a business service with an owning team and point of contact",
        _BUSINESS_SERVICE_FIELDS,
        ("name",),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.update",
        "Rename a business service or change its team or point of contact",
        {"business_service_id": _BUSINESS_SERVICE, **_BUSINESS_SERVICE_FIELDS},
        ("business_service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.delete",
        "Remove a business service and its dependency links",
        {"business_service_id": _BUSINESS_SERVICE},
        ("business_service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.subscribe_account",
        "Subscribe the account to a business service's status updates",
        {"business_service_id": _BUSINESS_SERVICE},
        ("business_service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.unsubscribe_account",
        "Unsubscribe the account from a business service's status updates",
        {"business_service_id": _BUSINESS_SERVICE},
        ("business_service_id",),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.list_subscribers",
        "List users and teams subscribed to a business service",
        {"business_service_id": _BUSINESS_SERVICE, **_PAGE},
        ("business_service_id",),
    ),
    _cap(
        "pagerduty.business_services.add_subscribers",
        "Subscribe users or teams to a business service",
        {"business_service_id": _BUSINESS_SERVICE, "subscribers": _SUBSCRIBERS},
        ("business_service_id", "subscribers"),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.remove_subscribers",
        "Unsubscribe users or teams from a business service",
        {"business_service_id": _BUSINESS_SERVICE, "subscribers": _SUBSCRIBERS},
        ("business_service_id", "subscribers"),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.list_supporting_impacts",
        "List supporting business services of one service, most impacted first",
        {
            "business_service_id": _BUSINESS_SERVICE,
            "additional_fields": _ADDITIONAL_FIELDS,
            "ids": _BUSINESS_SERVICE_IDS,
        },
        ("business_service_id",),
    ),
    _cap(
        "pagerduty.business_services.list_impactors",
        "List incidents currently impacting business services",
        {"ids": _BUSINESS_SERVICE_IDS},
    ),
    _cap(
        "pagerduty.business_services.list_impacts",
        "List business services sorted by impact",
        {"additional_fields": _ADDITIONAL_FIELDS, "ids": _BUSINESS_SERVICE_IDS},
    ),
    _cap(
        "pagerduty.business_services.get_priority_threshold",
        "Get the priority at which incidents count as impacting business services",
    ),
    _cap(
        "pagerduty.business_services.set_priority_threshold",
        "Set the priority at which incidents count as impacting business services",
        {
            "priority_id": _from(
                "Priority ID from priorities.list", "pagerduty.priorities.list"
            ),
            "priority_order": _int("The priority's order value from priorities.list"),
        },
        ("priority_id", "priority_order"),
        write=True,
    ),
    _cap(
        "pagerduty.business_services.delete_priority_threshold",
        "Clear the business service impact priority threshold",
        write=True,
    ),
    _cap(
        "pagerduty.service_dependencies.get_for_business_service",
        "List dependencies of a business service",
        {"business_service_id": _BUSINESS_SERVICE},
        ("business_service_id",),
    ),
    _cap(
        "pagerduty.service_dependencies.get_for_technical_service",
        "List dependencies of a technical service",
        {"service_id": _SERVICE},
        ("service_id",),
    ),
    _cap(
        "pagerduty.service_dependencies.associate",
        "Create dependencies between services",
        {"relationships": _RELATIONSHIPS},
        ("relationships",),
        write=True,
    ),
    _cap(
        "pagerduty.service_dependencies.disassociate",
        "Remove dependencies between services",
        {"relationships": _RELATIONSHIPS},
        ("relationships",),
        write=True,
    ),
]

_TAG = _from("Tag ID from tags.list", "pagerduty.tags.list")
_ENTITY_TYPE = _s("Kind of entity", enum=["users", "teams", "escalation_policies"])
_TAG_CAPS = [
    _cap(
        "pagerduty.tags.list",
        "Search account tags by label text, paged",
        {"query": _s("Only tags whose label contains this text"), **_PAGE},
    ),
    _cap(
        "pagerduty.tags.get", "Get a tag's label by ID", {"tag_id": _TAG}, ("tag_id",)
    ),
    _cap(
        "pagerduty.tags.create",
        "Add an account tag with a label, for use on users, teams, and policies",
        {"label": _s("Tag label")},
        ("label",),
        write=True,
    ),
    _cap(
        "pagerduty.tags.delete",
        "Remove a tag from the account and from every entity that has it",
        {"tag_id": _TAG},
        ("tag_id",),
        write=True,
    ),
    _cap(
        "pagerduty.tags.list_entities",
        "List users, teams, or escalation policies that carry a tag",
        {"tag_id": _TAG, "entity_type": _ENTITY_TYPE, **_PAGE},
        ("tag_id", "entity_type"),
    ),
    _cap(
        "pagerduty.tags.list_for_entity",
        "List tags on a user, team, or escalation policy",
        {
            "entity_type": _ENTITY_TYPE,
            "entity_id": _s("ID of the user, team, or escalation policy"),
            **_PAGE,
        },
        ("entity_type", "entity_id"),
    ),
    _cap(
        "pagerduty.tags.change_entity_tags",
        "Add or remove tags on a user, team, or escalation policy",
        {
            "entity_type": _ENTITY_TYPE,
            "entity_id": _s("ID of the user, team, or escalation policy"),
            "add_labels": _list("New tag labels to create and add"),
            "add_tag_ids": _list(
                "Existing tag IDs to add, from tags.list", "pagerduty.tags.list"
            ),
            "remove_tag_ids": _list(
                "Tag IDs to remove, from tags.list", "pagerduty.tags.list"
            ),
        },
        ("entity_type", "entity_id"),
        write=True,
    ),
]

_ACCOUNT_CAPS = [
    _cap("pagerduty.abilities.list", "List features the account has access to"),
    _cap(
        "pagerduty.abilities.test",
        "Check whether the account has one feature; success means it does",
        {"ability": _s("Ability name from abilities.list, such as teams")},
        ("ability",),
    ),
    _cap("pagerduty.vendors.list", "List integration vendors", dict(_PAGE)),
    _cap(
        "pagerduty.vendors.get",
        "Get an integration vendor",
        {"vendor_id": _from("Vendor ID from vendors.list", "pagerduty.vendors.list")},
        ("vendor_id",),
    ),
    _cap("pagerduty.licenses.list", "List licenses on the account"),
    _cap(
        "pagerduty.licenses.list_allocations",
        "List which users hold which licenses",
        dict(_OFFSET_PAGE),
    ),
    _cap(
        "pagerduty.audit_records.list",
        "List account audit records; needs an admin or account owner",
        {
            "since": _SINCE,
            "until": _UNTIL,
            "root_resource_types": _list(
                "Only records for these resource kinds",
                enum=[
                    "users",
                    "teams",
                    "schedules",
                    "escalation_policies",
                    "services",
                    "ip_allow_lists",
                ],
            ),
            "actor_type": _s(
                "Only changes by this actor kind",
                enum=["user_reference", "api_key_reference", "app_reference"],
            ),
            "actor_id": _s("Only changes by this actor ID"),
            "method_type": _s(
                "Only changes made this way",
                enum=["browser", "oauth", "api_token", "identity_provider", "other"],
            ),
            "actions": _list("Only these actions", enum=["create", "update", "delete"]),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.paused_incident_reports.get_alerts",
        "Get the most recent alerts paused by auto pause or event rules",
        {
            "since": _SINCE,
            "until": _UNTIL,
            "service_id": _SERVICE,
            "suspended_by": _s("What paused the alerts", enum=["auto_pause", "rules"]),
        },
    ),
    _cap(
        "pagerduty.paused_incident_reports.get_counts",
        "Count alerts paused by auto pause or event rules",
        {
            "since": _SINCE,
            "until": _UNTIL,
            "service_id": _SERVICE,
            "suspended_by": _s("What paused the alerts", enum=["auto_pause", "rules"]),
        },
    ),
]

_EXTENSION = _from("Extension ID from extensions.list", "pagerduty.extensions.list")
_EXTENSION_FIELDS = {
    "name": _s("Extension name"),
    "extension_schema_id": _from(
        "Extension schema ID from extension_schemas.list",
        "pagerduty.extension_schemas.list",
    ),
    "service_ids": _SERVICES,
    "endpoint_url": _s("URL the extension sends data to"),
    "config": _obj("Schema specific config object"),
}
_ADDON = _from("Add-on ID from addons.list", "pagerduty.addons.list")
_ADDON_FIELDS = {
    "addon_type": _s(
        "Where the add-on shows", enum=["full_page_addon", "incident_show_addon"]
    ),
    "name": _s("Add-on name"),
    "src": _s("HTTPS URL of the page to embed"),
}
_EXTENSION_CAPS = [
    _cap(
        "pagerduty.extension_schemas.list",
        "List extension schemas (vendors)",
        dict(_PAGE),
    ),
    _cap(
        "pagerduty.extension_schemas.get",
        "Get the config fields and URL rules an extension vendor requires",
        {
            "extension_schema_id": _from(
                "Extension schema ID from extension_schemas.list",
                "pagerduty.extension_schemas.list",
            )
        },
        ("extension_schema_id",),
    ),
    _cap(
        "pagerduty.extensions.list",
        "List extensions on services",
        {
            "query": _s("Only extensions whose name contains this text"),
            "extension_object_id": _s("Only extensions on this service ID"),
            "extension_schema_id": _s("Only extensions of this schema ID"),
            "include": _list(
                "Related objects to embed",
                enum=["extension_objects", "extension_schemas"],
            ),
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.extensions.get",
        "Get an extension's endpoint, config, and the services it is on",
        {
            "extension_id": _EXTENSION,
            "include": _list(
                "Related objects to embed",
                enum=["extension_schemas", "extension_objects", "temporarily_disabled"],
            ),
        },
        ("extension_id",),
    ),
    _cap(
        "pagerduty.extensions.create",
        "Add an extension, such as a generic webhook, to services",
        _EXTENSION_FIELDS,
        ("name", "extension_schema_id", "service_ids"),
        write=True,
    ),
    _cap(
        "pagerduty.extensions.update",
        "Change an extension's name, endpoint URL, config, or services",
        {"extension_id": _EXTENSION, **_EXTENSION_FIELDS},
        ("extension_id", "name", "extension_schema_id", "service_ids"),
        write=True,
    ),
    _cap(
        "pagerduty.extensions.delete",
        "Remove an extension so its services stop sending to it",
        {"extension_id": _EXTENSION},
        ("extension_id",),
        write=True,
    ),
    _cap(
        "pagerduty.extensions.enable",
        "Re-enable an extension that PagerDuty disabled",
        {"extension_id": _EXTENSION},
        ("extension_id",),
        write=True,
    ),
    _cap(
        "pagerduty.addons.list",
        "List installed add-ons",
        {
            "service_ids": _SERVICES,
            "filter": _s(
                "Only this add-on kind", enum=["full_page_addon", "incident_show_addon"]
            ),
            "include": _list("Related objects to embed", enum=["services"]),
            **_PAGE,
        },
    ),
    _cap("pagerduty.addons.get", "Get an add-on", {"addon_id": _ADDON}, ("addon_id",)),
    _cap(
        "pagerduty.addons.create",
        "Install an add-on that embeds a page in PagerDuty",
        _ADDON_FIELDS,
        ("addon_type", "name", "src"),
        write=True,
    ),
    _cap(
        "pagerduty.addons.update",
        "Update an add-on",
        {"addon_id": _ADDON, **_ADDON_FIELDS},
        ("addon_id", "addon_type", "name", "src"),
        write=True,
    ),
    _cap(
        "pagerduty.addons.delete",
        "Remove an add-on",
        {"addon_id": _ADDON},
        ("addon_id",),
        write=True,
    ),
]

_SUBSCRIPTION = _from(
    "Webhook subscription ID from webhook_subscriptions.list",
    "pagerduty.webhook_subscriptions.list",
)
_OAUTH_CLIENT = _from(
    "OAuth client ID from webhook_subscriptions.list_oauth_clients",
    "pagerduty.webhook_subscriptions.list_oauth_clients",
)
_WEBHOOK_EVENTS = _list("Event types to send, such as incident.triggered")
_OAUTH_CLIENT_FIELDS = {
    "name": _s("Display name for the OAuth client"),
    "client_id": _s("Client ID issued by your authorization server"),
    "client_secret": _s("Client secret issued by your authorization server"),
    "scope": _s("Scopes to request, space separated"),
    "token_url": _s("Token endpoint URL of your authorization server"),
}
_WEBHOOK_CAPS = [
    _cap(
        "pagerduty.webhook_subscriptions.list",
        "List v3 webhook subscriptions; signing secrets are masked",
        {
            "filter_type": _s(
                "Only subscriptions on this scope", enum=["account", "service", "team"]
            ),
            "filter_id": _s("Service or team ID when filter_type is service or team"),
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.webhook_subscriptions.get",
        "Get a webhook subscription; the signing secret is masked",
        {"subscription_id": _SUBSCRIPTION},
        ("subscription_id",),
    ),
    _cap(
        "pagerduty.webhook_subscriptions.create",
        "Create a v3 webhook subscription; the signing secret is masked",
        {
            "url": _s("HTTPS URL that receives the webhooks"),
            "events": _WEBHOOK_EVENTS,
            "filter_type": _s(
                "Scope of events to send",
                enum=["account_reference", "service_reference", "team_reference"],
            ),
            "filter_id": _s("Service or team ID, from services.list or teams.list"),
            "description": _s("Subscription description"),
            "active": _bool("Whether deliveries are on"),
            "custom_headers": _objs(
                "Extra HTTP headers, each with name and value",
                {"name": _s("Header name"), "value": _s("Header value")},
                ("name", "value"),
            ),
            "oauth_client_id": _s(
                "OAuth client ID from webhook_subscriptions.list_oauth_clients"
            ),
        },
        ("url", "events", "filter_type"),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.update",
        "Update a webhook subscription's events, description, or state",
        {
            "subscription_id": _SUBSCRIPTION,
            "description": _s("Subscription description"),
            "events": _WEBHOOK_EVENTS,
            "active": _bool("Whether deliveries are on"),
            "oauth_client_id": _s(
                "OAuth client ID from webhook_subscriptions.list_oauth_clients"
            ),
        },
        ("subscription_id",),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.delete",
        "Remove a webhook subscription so it stops sending events",
        {"subscription_id": _SUBSCRIPTION},
        ("subscription_id",),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.enable",
        "Re-enable a webhook subscription that PagerDuty disabled",
        {"subscription_id": _SUBSCRIPTION},
        ("subscription_id",),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.ping",
        "Send a test ping to a webhook subscription",
        {"subscription_id": _SUBSCRIPTION},
        ("subscription_id",),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.list_oauth_clients",
        "List OAuth clients used for webhook delivery; secrets are masked",
    ),
    _cap(
        "pagerduty.webhook_subscriptions.get_oauth_client",
        "Get a webhook OAuth client; the secret is masked",
        {"oauth_client_id": _OAUTH_CLIENT},
        ("oauth_client_id",),
    ),
    _cap(
        "pagerduty.webhook_subscriptions.create_oauth_client",
        "Register an OAuth client PagerDuty uses to authenticate webhooks",
        _OAUTH_CLIENT_FIELDS,
        ("name", "client_id", "client_secret", "token_url"),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.update_oauth_client",
        "Change the name, credentials, scope, or token URL of a webhook OAuth client",
        {"oauth_client_id": _OAUTH_CLIENT, **_OAUTH_CLIENT_FIELDS},
        ("oauth_client_id",),
        write=True,
    ),
    _cap(
        "pagerduty.webhook_subscriptions.delete_oauth_client",
        "Remove an OAuth client that webhooks use to authenticate",
        {"oauth_client_id": _OAUTH_CLIENT},
        ("oauth_client_id",),
        write=True,
    ),
]

_GROUPING_SETTING = _from(
    "Alert grouping setting ID from alert_grouping_settings.list",
    "pagerduty.alert_grouping_settings.list",
)
_GROUPING_FIELDS = {
    "name": _s("Setting name"),
    "description": _s("Setting description"),
    "grouping_type": _s(
        "Grouping strategy",
        enum=["content_based", "content_based_intelligent", "intelligent", "time"],
    ),
    "config": _obj("Strategy config object, such as time_window and fields"),
    "service_ids": _SERVICES,
}
_WORKFLOW = _from(
    "Incident workflow ID from incident_workflows.list",
    "pagerduty.incident_workflows.list",
)
_TRIGGER = _from(
    "Workflow trigger ID from incident_workflows.list_triggers",
    "pagerduty.incident_workflows.list_triggers",
)
_TRIGGER_FIELDS = {
    "condition": _s("PCL condition for conditional triggers"),
    "incident_types": _list("Incident type IDs for incident_type triggers"),
    "is_subscribed_to_all_services": _bool(
        "Whether the trigger applies to every service"
    ),
    "permissions": _obj("Who can run the trigger: restricted and team_id"),
    "is_disabled": _bool("Whether the trigger is off"),
    "service_ids": _SERVICES,
}
_AUTOMATION_CAPS = [
    _cap(
        "pagerduty.alert_grouping_settings.list",
        "List how alerts are grouped into incidents, filtered by service",
        {
            "service_ids": _SERVICES,
            "after": _s("Cursor from the previous page's after value"),
            "before": _s("Cursor from the previous page's before value"),
            "limit": _int("Max results per page", minimum=1, maximum=100),
            "total": _bool("Set true to include the total result count"),
        },
    ),
    _cap(
        "pagerduty.alert_grouping_settings.get",
        "Get an alert grouping setting's type, config, and services",
        {"setting_id": _GROUPING_SETTING},
        ("setting_id",),
    ),
    _cap(
        "pagerduty.alert_grouping_settings.create",
        "Create an alert grouping setting for services",
        _GROUPING_FIELDS,
        ("grouping_type", "config", "service_ids"),
        write=True,
    ),
    _cap(
        "pagerduty.alert_grouping_settings.update",
        "Change how alerts group for a set of services: type, config, services",
        {"setting_id": _GROUPING_SETTING, **_GROUPING_FIELDS},
        ("setting_id", "grouping_type", "config", "service_ids"),
        write=True,
    ),
    _cap(
        "pagerduty.alert_grouping_settings.delete",
        "Remove an alert grouping setting so its services stop grouping that way",
        {"setting_id": _GROUPING_SETTING},
        ("setting_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.list",
        "Search incident workflows by name, with optional step details, paged",
        {
            "query": _s("Only workflows whose name contains this text"),
            "include": _list("Related objects to embed", enum=["steps", "team"]),
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.incident_workflows.get",
        "Get an incident workflow with its steps",
        {"workflow_id": _WORKFLOW},
        ("workflow_id",),
    ),
    _cap(
        "pagerduty.incident_workflows.create",
        "Add an incident workflow with its steps, team, and enabled state",
        {
            "name": _s("Workflow name"),
            "description": _s("Workflow description"),
            "is_enabled": _bool("Whether the workflow can run"),
            "team_id": _from("Owning team ID from teams.list", "pagerduty.teams.list"),
            "steps": _objs(
                "Steps in order, each with name and action_configuration",
                {
                    "name": _s("Step name"),
                    "action_configuration": _obj(
                        "Action config: action_id from list_actions and inputs"
                    ),
                },
                ("name", "action_configuration"),
            ),
        },
        ("name", "steps"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.update",
        "Replace an incident workflow's name, steps, team, or enabled state",
        {
            "workflow_id": _WORKFLOW,
            "name": _s("Workflow name"),
            "description": _s("Workflow description"),
            "is_enabled": _bool("Whether the workflow can run"),
            "team_id": _from("Owning team ID from teams.list", "pagerduty.teams.list"),
            "steps": _objs("Steps in order, each with name and action_configuration"),
        },
        ("workflow_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.delete",
        "Remove an incident workflow and its triggers",
        {"workflow_id": _WORKFLOW},
        ("workflow_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.start",
        "Run an incident workflow on an incident",
        {"workflow_id": _WORKFLOW, "incident_id": _INCIDENT},
        ("workflow_id", "incident_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.list_actions",
        "List actions available to incident workflow steps",
        {"keyword": _s("Only actions matching this keyword"), **_CURSOR},
    ),
    _cap(
        "pagerduty.incident_workflows.get_action",
        "Get an incident workflow action and its inputs",
        {
            "action_id": _from(
                "Action ID from incident_workflows.list_actions",
                "pagerduty.incident_workflows.list_actions",
            )
        },
        ("action_id",),
    ),
    _cap(
        "pagerduty.incident_workflows.list_triggers",
        "List what starts workflows, filtered by workflow, service, or type",
        {
            "workflow_id": _WORKFLOW,
            "incident_id": _s("Only triggers usable on this incident ID"),
            "service_id": _SERVICE,
            "trigger_type": _s(
                "Only this trigger kind",
                enum=["manual", "conditional", "incident_type"],
            ),
            "workflow_name_contains": _s(
                "Only triggers whose workflow name contains this text"
            ),
            "is_disabled": _bool("Only disabled or only enabled triggers"),
            "sort_by": _s("Sort order, such as workflow_name asc"),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.incident_workflows.get_trigger",
        "Get a workflow trigger's condition, type, and services",
        {"trigger_id": _TRIGGER},
        ("trigger_id",),
    ),
    _cap(
        "pagerduty.incident_workflows.create_trigger",
        "Create a trigger that starts an incident workflow",
        {
            "workflow_id": _WORKFLOW,
            "trigger_type": _s(
                "Trigger kind", enum=["manual", "conditional", "incident_type"]
            ),
            **_TRIGGER_FIELDS,
        },
        ("workflow_id", "trigger_type"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.update_trigger",
        "Change a workflow trigger's condition, services, or permissions",
        {"trigger_id": _TRIGGER, **_TRIGGER_FIELDS},
        ("trigger_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.delete_trigger",
        "Remove a trigger so its workflow no longer starts that way",
        {"trigger_id": _TRIGGER},
        ("trigger_id",),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.add_trigger_service",
        "Attach a service to an incident workflow trigger",
        {"trigger_id": _TRIGGER, "service_id": _SERVICE},
        ("trigger_id", "service_id"),
        write=True,
    ),
    _cap(
        "pagerduty.incident_workflows.remove_trigger_service",
        "Detach a service from an incident workflow trigger",
        {"trigger_id": _TRIGGER, "service_id": _SERVICE},
        ("trigger_id", "service_id"),
        write=True,
    ),
]

_DASHBOARD = _from(
    "Status dashboard ID from status_dashboards.list",
    "pagerduty.status_dashboards.list",
)
_URL_SLUG = _s("Dashboard url_slug from status_dashboards.list")
_TEMPLATE = _from("Template ID from templates.list", "pagerduty.templates.list")
_TEMPLATED_FIELDS = {
    "type": "object",
    "description": "Template text: email_subject, email_body, and message",
    "properties": {
        "email_subject": _s("Email subject template"),
        "email_body": _s("Email HTML body template"),
        "message": _s("Short message template for SMS, push, and Slack"),
    },
}
_STANDARD_REFS = _objs(
    "Services, each with id and type technical_service_reference",
    {
        "id": _s("Service ID from services.list"),
        "type": _s("Reference type", enum=["technical_service_reference"]),
    },
    ("id", "type"),
)
_REPORTING_CAPS = [
    _cap(
        "pagerduty.status_dashboards.list",
        "List status dashboards that show business service health",
    ),
    _cap(
        "pagerduty.status_dashboards.get",
        "Get a status dashboard's name and URL slug by ID",
        {"dashboard_id": _DASHBOARD},
        ("dashboard_id",),
    ),
    _cap(
        "pagerduty.status_dashboards.get_by_slug",
        "Get a status dashboard by its URL slug",
        {"url_slug": _URL_SLUG},
        ("url_slug",),
    ),
    _cap(
        "pagerduty.status_dashboards.list_service_impacts",
        "List impacted business services on a status dashboard",
        {"dashboard_id": _DASHBOARD, "additional_fields": _ADDITIONAL_FIELDS},
        ("dashboard_id",),
    ),
    _cap(
        "pagerduty.status_dashboards.list_service_impacts_by_slug",
        "List impacted business services on a status dashboard by URL slug",
        {"url_slug": _URL_SLUG, "additional_fields": _ADDITIONAL_FIELDS},
        ("url_slug",),
    ),
    _cap(
        "pagerduty.templates.list",
        "List status update templates",
        {
            "query": _s("Only templates whose name contains this text"),
            "template_type": _s("Only this template kind, such as status_update"),
            "sort_by": _s(
                "Sort order",
                enum=[
                    "name",
                    "name:asc",
                    "name:desc",
                    "created_at",
                    "created_at:asc",
                    "created_at:desc",
                ],
            ),
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.templates.get",
        "Get a status update template's subject and message bodies",
        {"template_id": _TEMPLATE},
        ("template_id",),
    ),
    _cap(
        "pagerduty.templates.create",
        "Create a status update template",
        {
            "name": _s("Template name"),
            "description": _s("Template description"),
            "template_type": _s("Template kind", enum=["status_update"]),
            "templated_fields": _TEMPLATED_FIELDS,
        },
        ("name", "templated_fields"),
        write=True,
    ),
    _cap(
        "pagerduty.templates.update",
        "Update a status update template",
        {
            "template_id": _TEMPLATE,
            "name": _s("Template name"),
            "description": _s("Template description"),
            "template_type": _s("Template kind", enum=["status_update"]),
            "templated_fields": _TEMPLATED_FIELDS,
        },
        ("template_id",),
        write=True,
    ),
    _cap(
        "pagerduty.templates.delete",
        "Remove a status update template",
        {"template_id": _TEMPLATE},
        ("template_id",),
        write=True,
    ),
    _cap(
        "pagerduty.templates.render",
        "Render a template against an incident without sending it",
        {
            "template_id": _TEMPLATE,
            "incident_id": _INCIDENT,
            "status_update_message": _s(
                "Message passed to the template as the status update"
            ),
            "external": _obj("Extra data the template can reference"),
        },
        ("template_id", "incident_id"),
    ),
    _cap("pagerduty.templates.list_fields", "List variables available in templates"),
    _cap(
        "pagerduty.standards.list",
        "List service standards",
        {
            "active": _bool("Only active or only inactive standards"),
            "resource_type": _s("Resource kind", enum=["technical_service"]),
        },
    ),
    _cap(
        "pagerduty.standards.update",
        "Turn a standard on or off and set which services it covers",
        {
            "standard_id": _from(
                "Standard ID from standards.list", "pagerduty.standards.list"
            ),
            "active": _bool("Whether the standard is on"),
            "description": _s("Standard description"),
            "values": _obj("Standard values, such as regex"),
            "inclusions": _STANDARD_REFS,
            "exclusions": _STANDARD_REFS,
        },
        ("standard_id",),
        write=True,
    ),
    _cap(
        "pagerduty.standards.list_scores",
        "List standards scores for up to 100 services",
        {
            "resource_type": _s("Resource kind", enum=["technical_services"]),
            "ids": _SERVICES,
        },
        ("resource_type", "ids"),
    ),
    _cap(
        "pagerduty.standards.get_scores",
        "Get standards scores for one service",
        {
            "resource_type": _s("Resource kind", enum=["technical_services"]),
            "resource_id": _SERVICE,
        },
        ("resource_type", "resource_id"),
    ),
]

_WORKFLOW_INTEGRATION = _from(
    "Workflow integration ID from workflow_integrations.list",
    "pagerduty.workflow_integrations.list",
)
_CONNECTION = _from(
    "Connection ID from workflow_integrations.list_connections",
    "pagerduty.workflow_integrations.list_connections",
)
_CONNECTION_FIELDS = {
    "name": _s("Connection name"),
    "service_url": _s("Base URL of the connected service"),
    "external_id": _s("Account ID in the connected service"),
    "external_id_label": _s("Label for the external ID"),
    "scopes": _list("Scopes granted to the connection"),
    "is_default": _bool("Whether this is the default connection"),
    "configuration": _obj("Integration specific settings"),
    "secrets": _obj("Credentials for the connected service; never returned"),
    "teams": _objs(
        "Teams allowed to use it, each with team_id and type team_reference"
    ),
}
_WORKFLOW_INTEGRATION_CAPS = [
    _cap(
        "pagerduty.workflow_integrations.list",
        "List workflow integrations available to incident workflows",
        {
            "include_deprecated": _bool("Set true to include deprecated integrations"),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.workflow_integrations.get",
        "Get a workflow integration's config and secrets schemas",
        {"integration_id": _WORKFLOW_INTEGRATION},
        ("integration_id",),
    ),
    _cap(
        "pagerduty.workflow_integrations.list_all_connections",
        "List workflow integration connections across integrations",
        {"name": _s("Only connections whose name contains this text"), **_CURSOR},
    ),
    _cap(
        "pagerduty.workflow_integrations.list_connections",
        "List connections for one workflow integration",
        {
            "integration_id": _WORKFLOW_INTEGRATION,
            "name": _s("Only connections whose name contains this text"),
            **_CURSOR,
        },
        ("integration_id",),
    ),
    _cap(
        "pagerduty.workflow_integrations.get_connection",
        "Get a workflow integration connection; secrets are masked",
        {"integration_id": _WORKFLOW_INTEGRATION, "connection_id": _CONNECTION},
        ("integration_id", "connection_id"),
    ),
    _cap(
        "pagerduty.workflow_integrations.create_connection",
        "Connect a workflow integration to an external account",
        {"integration_id": _WORKFLOW_INTEGRATION, **_CONNECTION_FIELDS},
        ("integration_id", "name", "secrets"),
        write=True,
    ),
    _cap(
        "pagerduty.workflow_integrations.update_connection",
        "Change a connection's name, URL, config, secrets, scopes, or teams",
        {
            "integration_id": _WORKFLOW_INTEGRATION,
            "connection_id": _CONNECTION,
            **_CONNECTION_FIELDS,
        },
        ("integration_id", "connection_id"),
        write=True,
    ),
    _cap(
        "pagerduty.workflow_integrations.delete_connection",
        "Remove a connection so workflows can no longer use it",
        {"integration_id": _WORKFLOW_INTEGRATION, "connection_id": _CONNECTION},
        ("integration_id", "connection_id"),
        write=True,
    ),
]

_INCIDENT_METRIC_FILTERS = {
    "type": "object",
    "description": "Filters such as created_at_start, created_at_end, team_ids, service_ids, urgency",
    "properties": {
        "created_at_start": _s("Only incidents created at or after this ISO 8601 time"),
        "created_at_end": _s("Only incidents created before this ISO 8601 time"),
        "urgency": _s("Only this urgency", enum=["high", "low"]),
        "major": _bool("Only major incidents"),
        "team_ids": _list("Team IDs from teams.list"),
        "service_ids": _list("Service IDs from services.list"),
        "escalation_policy_ids": _list(
            "Escalation policy IDs from escalation_policies.list"
        ),
        "priority_ids": _list("Priority IDs from priorities.list"),
        "priority_names": _list("Priority names, such as P1"),
    },
}
_RESPONDER_METRIC_FILTERS = {
    "type": "object",
    "description": "Filters such as date_range_start, date_range_end, team_ids, responder_ids",
    "properties": {
        "date_range_start": _s("Start of the range, ISO 8601"),
        "date_range_end": _s("End of the range, ISO 8601"),
        "urgency": _s("Only this urgency", enum=["high", "low"]),
        "team_ids": _list("Team IDs from teams.list"),
        "responder_ids": _list("User IDs from users.list"),
        "priority_ids": _list("Priority IDs from priorities.list"),
        "priority_names": _list("Priority names, such as P1"),
    },
}
_USER_METRIC_FILTERS = {
    "type": "object",
    "description": "Filters such as created_at_start, created_at_end, team_ids, user_ids",
    "properties": {
        "created_at_start": _s("Start of the range, ISO 8601"),
        "created_at_end": _s("End of the range, ISO 8601"),
        "team_ids": _list("Team IDs from teams.list"),
        "user_ids": _list("User IDs from users.list"),
        "role_ids": _list("Role IDs"),
    },
}
_ANALYTICS_COMMON = {
    "time_zone": _TIME_ZONE,
    "order": _s("Sort direction", enum=["asc", "desc"]),
    "order_by": _s("Metric column to sort by, such as mean_seconds_to_resolve"),
}
_AGGREGATE_UNIT = _s(
    "Bucket results by this unit; omit for one total", enum=["day", "week", "month"]
)
_RAW_PAGING = {
    "limit": _int("Max results per page", minimum=1, maximum=1000),
    "starting_after": _s("Cursor from the last value of the previous page"),
    "ending_before": _s("Cursor from the first value of the next page"),
}


def _metric_cap(
    capability_id, description, filters=_INCIDENT_METRIC_FILTERS, extra=None
):
    props = {"filters": filters, **_ANALYTICS_COMMON}
    props.update(extra if extra is not None else {"aggregate_unit": _AGGREGATE_UNIT})
    return _cap(capability_id, description, props)


_ANALYTICS_CAPS = [
    _metric_cap(
        "pagerduty.analytics.get_incident_metrics", "Get aggregated incident metrics"
    ),
    _metric_cap(
        "pagerduty.analytics.get_escalation_policy_metrics",
        "Get incident metrics grouped by escalation policy",
    ),
    _metric_cap(
        "pagerduty.analytics.get_all_escalation_policy_metrics",
        "Get incident metrics summed across all escalation policies",
    ),
    _metric_cap(
        "pagerduty.analytics.get_service_metrics",
        "Get incident metrics grouped by service",
    ),
    _metric_cap(
        "pagerduty.analytics.get_all_service_metrics",
        "Get incident metrics summed across all services",
    ),
    _metric_cap(
        "pagerduty.analytics.get_team_metrics", "Get incident metrics grouped by team"
    ),
    _metric_cap(
        "pagerduty.analytics.get_all_team_metrics",
        "Get incident metrics summed across all teams",
    ),
    _cap(
        "pagerduty.analytics.get_pd_advance_usage",
        "Get PagerDuty Advance (AI) feature usage metrics",
        {"filters": _INCIDENT_METRIC_FILTERS, "time_zone": _TIME_ZONE},
    ),
    _metric_cap(
        "pagerduty.analytics.get_responder_metrics",
        "Get metrics for each responder",
        _RESPONDER_METRIC_FILTERS,
        {},
    ),
    _metric_cap(
        "pagerduty.analytics.get_responder_team_metrics",
        "Get responder metrics grouped by team",
        _RESPONDER_METRIC_FILTERS,
        {},
    ),
    _metric_cap(
        "pagerduty.analytics.get_user_metrics",
        "Get aggregated metrics for users",
        _USER_METRIC_FILTERS,
        {"aggregate_unit": _AGGREGATE_UNIT, **_RAW_PAGING},
    ),
    _cap(
        "pagerduty.analytics.list_raw_incidents",
        "List per-incident analytics rows",
        {"filters": _INCIDENT_METRIC_FILTERS, **_ANALYTICS_COMMON, **_RAW_PAGING},
    ),
    _cap(
        "pagerduty.analytics.get_raw_incident",
        "Get analytics for one incident",
        {"incident_id": _INCIDENT},
        ("incident_id",),
    ),
    _cap(
        "pagerduty.analytics.list_raw_incident_responses",
        "List responder requests and responses for one incident",
        {
            "incident_id": _INCIDENT,
            "limit": _int("Max results to return", minimum=1, maximum=1000),
            "order": _s("Sort direction by requested_at", enum=["asc", "desc"]),
            "order_by": _s("Column to sort by", enum=["requested_at"]),
            "time_zone": _TIME_ZONE,
        },
        ("incident_id",),
    ),
    _cap(
        "pagerduty.analytics.list_raw_responder_incidents",
        "List per-incident analytics rows for one responder",
        {
            "responder_id": _from(
                "Responder user ID from users.list", "pagerduty.users.list"
            ),
            "filters": _INCIDENT_METRIC_FILTERS,
            **_ANALYTICS_COMMON,
            **_RAW_PAGING,
        },
        ("responder_id",),
    ),
    _cap(
        "pagerduty.analytics.list_raw_users",
        "List per-user analytics rows",
        {
            "filters": _USER_METRIC_FILTERS,
            **_ANALYTICS_COMMON,
            "aggregate_unit": _AGGREGATE_UNIT,
            **_RAW_PAGING,
        },
    ),
]

_SERVICE_FIELD = _from(
    "Service custom field ID from service_custom_fields.list",
    "pagerduty.service_custom_fields.list",
)
_SERVICE_FIELD_OPTION = _from(
    "Field option ID from service_custom_fields.list_field_options",
    "pagerduty.service_custom_fields.list_field_options",
)
_SERVICE_FIELD_CAPS = [
    _cap(
        "pagerduty.service_custom_fields.list",
        "List custom fields defined for services",
        {"include": _list("Related objects to embed", enum=["field_options"])},
    ),
    _cap(
        "pagerduty.service_custom_fields.get",
        "Get a service custom field's type, options, and enabled state",
        {
            "field_id": _SERVICE_FIELD,
            "include": _list("Related objects to embed", enum=["field_options"]),
        },
        ("field_id",),
    ),
    _cap(
        "pagerduty.service_custom_fields.create",
        "Define a custom field for services",
        {
            "name": _s("Unique machine name for the field"),
            "display_name": _s("Name shown in the PagerDuty UI"),
            "data_type": _s(
                "Value type",
                enum=["boolean", "integer", "float", "string", "datetime", "url"],
            ),
            "field_type": _s("Single or multi value, fixed or free", enum=_FIELD_TYPES),
            "description": _s("Field description"),
            "enabled": _bool("Whether the field is shown"),
            "field_options": _objs("Options for fixed fields, each with a data object"),
        },
        ("name", "display_name", "data_type", "field_type"),
        write=True,
    ),
    _cap(
        "pagerduty.service_custom_fields.update",
        "Rename, describe, enable, or change options on a service custom field",
        {
            "field_id": _SERVICE_FIELD,
            "display_name": _s("Name shown in the PagerDuty UI"),
            "description": _s("Field description"),
            "enabled": _bool("Whether the field is shown"),
            "field_options": _objs("Options for fixed fields, each with a data object"),
        },
        ("field_id",),
        write=True,
    ),
    _cap(
        "pagerduty.service_custom_fields.delete",
        "Remove a service custom field and its values on all services",
        {"field_id": _SERVICE_FIELD},
        ("field_id",),
        write=True,
    ),
    _cap(
        "pagerduty.service_custom_fields.list_field_options",
        "List options of a fixed service custom field",
        {"field_id": _SERVICE_FIELD},
        ("field_id",),
    ),
    _cap(
        "pagerduty.service_custom_fields.get_field_option",
        "Get one option of a fixed service custom field",
        {"field_id": _SERVICE_FIELD, "field_option_id": _SERVICE_FIELD_OPTION},
        ("field_id", "field_option_id"),
    ),
    _cap(
        "pagerduty.service_custom_fields.create_field_option",
        "Add an option to a fixed service custom field",
        {"field_id": _SERVICE_FIELD, "data": _FIELD_OPTION_DATA},
        ("field_id", "data"),
        write=True,
    ),
    _cap(
        "pagerduty.service_custom_fields.update_field_option",
        "Change an option of a fixed service custom field",
        {
            "field_id": _SERVICE_FIELD,
            "field_option_id": _SERVICE_FIELD_OPTION,
            "data": _FIELD_OPTION_DATA,
        },
        ("field_id", "field_option_id", "data"),
        write=True,
    ),
    _cap(
        "pagerduty.service_custom_fields.delete_field_option",
        "Remove an option from a fixed service custom field",
        {"field_id": _SERVICE_FIELD, "field_option_id": _SERVICE_FIELD_OPTION},
        ("field_id", "field_option_id"),
        write=True,
    ),
]

_IP_ALLOW_LIST = _from(
    "IP allow list ID from ip_allow_lists.list", "pagerduty.ip_allow_lists.list"
)
_CIDR_ENTRIES = _objs(
    "Allowed ranges, each with cidr and an optional description",
    {
        "cidr": _s("IP range in CIDR form, such as 203.0.113.0/24"),
        "description": _s("Note"),
    },
    ("cidr",),
)
_SESSION_TYPE = _s("Session kind", enum=["mobile", "web"])
_RECOMMENDATION_SERVICE = _from(
    "Service ID from recommendations.list_rules", "pagerduty.services.list"
)
_SECURITY_CAPS = [
    _cap("pagerduty.ip_allow_lists.list", "List IP allow lists on the account"),
    _cap(
        "pagerduty.ip_allow_lists.get",
        "Get the CIDR ranges allowed by an IP allow list",
        {"ip_allow_list_id": _IP_ALLOW_LIST},
        ("ip_allow_list_id",),
    ),
    _cap(
        "pagerduty.ip_allow_lists.create",
        "Create an IP allow list; enabling it can lock out other IPs",
        {
            "state": _s("Whether the list is enforced", enum=["enabled", "disabled"]),
            "cidr_entries": _CIDR_ENTRIES,
        },
        ("state", "cidr_entries"),
        write=True,
    ),
    _cap(
        "pagerduty.ip_allow_lists.update",
        "Replace an IP allow list's state and ranges",
        {
            "ip_allow_list_id": _IP_ALLOW_LIST,
            "state": _s("Whether the list is enforced", enum=["enabled", "disabled"]),
            "cidr_entries": _CIDR_ENTRIES,
        },
        ("ip_allow_list_id", "state", "cidr_entries"),
        write=True,
    ),
    _cap(
        "pagerduty.ip_allow_lists.delete",
        "Remove an IP allow list so its ranges no longer restrict access",
        {"ip_allow_list_id": _IP_ALLOW_LIST},
        ("ip_allow_list_id",),
        write=True,
    ),
    _cap(
        "pagerduty.ip_allow_lists.list_audit_records",
        "List audit records (config changes) for an IP allow list",
        {"ip_allow_list_id": _IP_ALLOW_LIST, **_AUDIT},
        ("ip_allow_list_id",),
    ),
    _cap(
        "pagerduty.session_configurations.get",
        "Get the account's session timeout settings",
        {"session_type": _SESSION_TYPE},
    ),
    _cap(
        "pagerduty.session_configurations.update",
        "Set session timeouts for mobile or web sign-ins",
        {
            "session_type": _SESSION_TYPE,
            "absolute_session_ttl": _int("Max session length in seconds"),
            "idle_session_ttl": _int("Idle time in seconds before sign-out"),
        },
        ("session_type", "absolute_session_ttl", "idle_session_ttl"),
        write=True,
    ),
    _cap(
        "pagerduty.session_configurations.delete",
        "Reset session timeouts for mobile or web sign-ins to defaults",
        {"session_type": _SESSION_TYPE},
        ("session_type",),
        write=True,
    ),
    _cap(
        "pagerduty.recommendations.list_rules",
        "List recommended event orchestration rules",
        {
            "service_ids": _SERVICES,
            "team_ids": _TEAMS,
            "actions": _list(
                "Only rules with these actions",
                enum=["suppress", "severity", "priority"],
            ),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.recommendations.accept_rule",
        "Accept a recommended rule into a service orchestration",
        {
            "service_id": _RECOMMENDATION_SERVICE,
            "recommendation_id": _from(
                "Recommendation ID from recommendations.list_rules",
                "pagerduty.recommendations.list_rules",
            ),
        },
        ("service_id", "recommendation_id"),
        write=True,
    ),
    _cap(
        "pagerduty.recommendations.dismiss_rule",
        "Dismiss a recommended rule with feedback",
        {
            "service_id": _RECOMMENDATION_SERVICE,
            "recommendation_id": _from(
                "Recommendation ID from recommendations.list_rules",
                "pagerduty.recommendations.list_rules",
            ),
            "feedback": _s(
                "Whether the recommendation was useful", enum=["positive", "negative"]
            ),
        },
        ("service_id", "recommendation_id", "feedback"),
        write=True,
    ),
    _cap(
        "pagerduty.recommendations.delete_accepted_rule",
        "Remove a previously accepted recommended rule",
        {
            "service_id": _RECOMMENDATION_SERVICE,
            "rule_id": _s("Accepted rule ID from the service orchestration"),
        },
        ("service_id", "rule_id"),
        write=True,
    ),
    _cap(
        "pagerduty.sre_agent.list_memories",
        "List SRE Agent memories (runbooks, service profiles, playbooks)",
        {
            "service_id": _SERVICE,
            "incident_id": _INCIDENT,
            "memory_type": _s(
                "Only this memory kind",
                enum=["runbook", "service_profile", "incident_playbook"],
            ),
        },
    ),
    _cap(
        "pagerduty.sre_agent.update_memory",
        "Replace the content of an SRE Agent memory",
        {
            "memory_id": _from(
                "Memory ID from sre_agent.list_memories",
                "pagerduty.sre_agent.list_memories",
            ),
            "content": _s("New memory content"),
        },
        ("memory_id", "content"),
        write=True,
    ),
    _cap(
        "pagerduty.sre_agent.delete_memory",
        "Remove a stored fact so the SRE Agent stops using it",
        {
            "memory_id": _from(
                "Memory ID from sre_agent.list_memories",
                "pagerduty.sre_agent.list_memories",
            )
        },
        ("memory_id",),
        write=True,
    ),
]

_ORCHESTRATION = _from(
    "Event orchestration ID from event_orchestrations.list",
    "pagerduty.event_orchestrations.list",
)
_ORCH_INTEGRATION = _from(
    "Integration ID from event_orchestrations.list_integrations",
    "pagerduty.event_orchestrations.list_integrations",
)
_ORCH_CACHE_VARIABLE = _from(
    "Cache variable ID from event_orchestrations.list_cache_variables",
    "pagerduty.event_orchestrations.list_cache_variables",
)
_SERVICE_CACHE_VARIABLE = _from(
    "Cache variable ID from event_orchestrations.list_service_cache_variables",
    "pagerduty.event_orchestrations.list_service_cache_variables",
)
_ORCHESTRATION_PATH = _obj(
    "Rule tree with sets and catch_all, as returned by the matching get call"
)
_CACHE_VARIABLE_FIELDS = {
    "name": _s("Cache variable name, used in rule conditions"),
    "disabled": _bool("Set true to stop evaluating this cache variable"),
    "conditions": _objs(
        "Conditions that gate updates, each with a PCL expression",
        {"expression": _s("PCL condition, such as event.summary matches 'error'")},
    ),
    "configuration": _obj(
        "Config with type recent_value, trigger_event_count, or external_data"
    ),
}
_CACHE_VARIABLE_VALUE = {
    "description": "New value; must match the cache variable data_type",
}


def _cache_variable_caps(scope, owner_key, owner, var):
    label = "a service orchestration" if scope else "a global orchestration"
    base = {owner_key: owner}
    target = {**base, "cache_variable_id": var}
    req = (owner_key,)
    req_var = (owner_key, "cache_variable_id")
    eo = "pagerduty.event_orchestrations."
    return [
        _cap(
            f"{eo}list_{scope}cache_variables",
            f"List cache variables on {label}",
            base,
            req,
        ),
        _cap(
            f"{eo}create_{scope}cache_variable",
            f"Create a cache variable on {label}",
            {**base, **_CACHE_VARIABLE_FIELDS},
            req + ("name", "configuration"),
            write=True,
        ),
        _cap(
            f"{eo}get_{scope}cache_variable",
            f"Get a cache variable on {label}",
            target,
            req_var,
        ),
        _cap(
            f"{eo}update_{scope}cache_variable",
            f"Replace a cache variable on {label}",
            {**target, **_CACHE_VARIABLE_FIELDS},
            req_var + ("name", "configuration"),
            write=True,
        ),
        _cap(
            f"{eo}delete_{scope}cache_variable",
            f"Delete a cache variable on {label}",
            target,
            req_var,
            write=True,
        ),
        _cap(
            f"{eo}get_{scope}cache_variable_data",
            f"Get the stored value of an external_data cache variable on {label}",
            target,
            req_var,
        ),
        _cap(
            f"{eo}set_{scope}cache_variable_data",
            f"Set the value of an external_data cache variable on {label}",
            {**target, "value": _CACHE_VARIABLE_VALUE},
            req_var + ("value",),
            write=True,
        ),
        _cap(
            f"{eo}delete_{scope}cache_variable_data",
            f"Clear the value of an external_data cache variable on {label}",
            target,
            req_var,
            write=True,
        ),
    ]


def _orch_path_caps(name, label):
    eo = "pagerduty.event_orchestrations."
    return [
        _cap(
            f"{eo}get_{name}",
            f"Get {label} in an event orchestration",
            {"orchestration_id": _ORCHESTRATION},
            ("orchestration_id",),
        ),
        _cap(
            f"{eo}update_{name}",
            f"Replace {label} in an event orchestration",
            {
                "orchestration_id": _ORCHESTRATION,
                "orchestration_path": _ORCHESTRATION_PATH,
            },
            ("orchestration_id", "orchestration_path"),
            write=True,
        ),
    ]


_ORCHESTRATION_FIELDS = {
    "name": _s("Orchestration name"),
    "description": _s("What the orchestration routes"),
    "team_id": _TEAM,
}
_EVENT_ORCHESTRATION_CAPS = [
    _cap(
        "pagerduty.event_orchestrations.list",
        "List global event orchestrations",
        {
            "sort_by": _s(
                "Sort order",
                enum=[
                    "name:asc",
                    "name:desc",
                    "routes:asc",
                    "routes:desc",
                    "created_at:asc",
                    "created_at:desc",
                ],
            ),
            **_OFFSET_PAGE,
        },
    ),
    _cap(
        "pagerduty.event_orchestrations.get",
        "Get a global event orchestration",
        {"orchestration_id": _ORCHESTRATION},
        ("orchestration_id",),
    ),
    _cap(
        "pagerduty.event_orchestrations.create",
        "Create a global event orchestration",
        _ORCHESTRATION_FIELDS,
        ("name",),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.update",
        "Update a global event orchestration's name, description, or team",
        {"orchestration_id": _ORCHESTRATION, **_ORCHESTRATION_FIELDS},
        ("orchestration_id",),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.delete",
        "Delete a global event orchestration",
        {"orchestration_id": _ORCHESTRATION},
        ("orchestration_id",),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.list_integrations",
        "List ingestion integrations (routing keys masked) on an event orchestration",
        {"orchestration_id": _ORCHESTRATION},
        ("orchestration_id",),
    ),
    _cap(
        "pagerduty.event_orchestrations.create_integration",
        "Create an ingestion integration on an event orchestration",
        {"orchestration_id": _ORCHESTRATION, "label": _s("Integration name")},
        ("orchestration_id", "label"),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.get_integration",
        "Get an ingestion integration on an event orchestration",
        {"orchestration_id": _ORCHESTRATION, "integration_id": _ORCH_INTEGRATION},
        ("orchestration_id", "integration_id"),
    ),
    _cap(
        "pagerduty.event_orchestrations.update_integration",
        "Rename an ingestion integration on an event orchestration",
        {
            "orchestration_id": _ORCHESTRATION,
            "integration_id": _ORCH_INTEGRATION,
            "label": _s("New integration name"),
        },
        ("orchestration_id", "integration_id", "label"),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.delete_integration",
        "Delete an ingestion integration from an event orchestration",
        {"orchestration_id": _ORCHESTRATION, "integration_id": _ORCH_INTEGRATION},
        ("orchestration_id", "integration_id"),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.migrate_integration",
        "Move an integration from another event orchestration into this one",
        {
            "orchestration_id": _ORCHESTRATION,
            "source_id": _from(
                "Orchestration ID that currently owns the integration",
                "pagerduty.event_orchestrations.list",
            ),
            "source_type": _s("Kind of source", enum=["orchestration"]),
            "integration_id": _s(
                "Integration ID from event_orchestrations.list_integrations on the source"
            ),
        },
        ("orchestration_id", "source_id", "source_type", "integration_id"),
        write=True,
    ),
    *_orch_path_caps(
        "global_rules", "the rules that run on every event before routing"
    ),
    *_orch_path_caps("router", "the rules that route events to services"),
    *_orch_path_caps("unrouted_rules", "the rules for events that no route matches"),
    _cap(
        "pagerduty.event_orchestrations.get_service_rules",
        "Get the event rules that run for one service",
        {
            "service_id": _SERVICE,
            "include": _list("Extra data to include", enum=["migrated_metadata"]),
        },
        ("service_id",),
    ),
    _cap(
        "pagerduty.event_orchestrations.update_service_rules",
        "Replace the service orchestration rules for a service",
        {"service_id": _SERVICE, "orchestration_path": _ORCHESTRATION_PATH},
        ("service_id", "orchestration_path"),
        write=True,
    ),
    _cap(
        "pagerduty.event_orchestrations.get_service_active",
        "Check whether a service evaluates events with its service orchestration",
        {"service_id": _SERVICE},
        ("service_id",),
    ),
    _cap(
        "pagerduty.event_orchestrations.set_service_active",
        "Turn a service's orchestration on or off instead of its legacy event rules",
        {
            "service_id": _SERVICE,
            "active": _bool(
                "Set true to evaluate events with the service orchestration"
            ),
        },
        ("service_id", "active"),
        write=True,
    ),
    *_cache_variable_caps("", "orchestration_id", _ORCHESTRATION, _ORCH_CACHE_VARIABLE),
    *_cache_variable_caps("service_", "service_id", _SERVICE, _SERVICE_CACHE_VARIABLE),
    _cap(
        "pagerduty.event_orchestrations.list_enablements",
        "List feature enablements, such as AIOps, on an event orchestration",
        {"orchestration_id": _ORCHESTRATION},
        ("orchestration_id",),
    ),
    _cap(
        "pagerduty.event_orchestrations.update_enablement",
        "Turn a feature, such as AIOps, on or off for an event orchestration",
        {
            "orchestration_id": _ORCHESTRATION,
            "feature_name": _s("Feature to change", enum=["aiops"]),
            "enabled": _bool("Set true to enable the feature"),
        },
        ("orchestration_id", "feature_name", "enabled"),
        write=True,
    ),
]

_STATUS_PAGE = _from(
    "Status page ID from status_pages.list", "pagerduty.status_pages.list"
)
_STATUS_PAGE_POST = _from(
    "Post ID from status_pages.list_posts", "pagerduty.status_pages.list_posts"
)
_STATUS_PAGE_POST_UPDATE = _from(
    "Post update ID from status_pages.list_post_updates",
    "pagerduty.status_pages.list_post_updates",
)
_STATUS_PAGE_SUBSCRIPTION = _from(
    "Subscription ID from status_pages.list_subscriptions",
    "pagerduty.status_pages.list_subscriptions",
)
_POST_TYPE_FILTER = _s("Only this kind of post", enum=["incident", "maintenance"])
_REVIEWED_STATUS = _s(
    "Only items with this review state", enum=["approved", "not_reviewed"]
)
_POST_FIELD_PROPS = {
    "title": _s("Post title shown on the status page"),
    "post_type": _s("Kind of post", enum=["incident", "maintenance"]),
    "starts_at": _s("When the incident or maintenance starts, ISO 8601"),
    "ends_at": _s("When the incident or maintenance ends, ISO 8601"),
}
_IMPACTED_SERVICES = _objs(
    "Affected services, each with a service and impact reference",
    {
        "service": _obj("Service reference: id from status_pages.list_services"),
        "impact": _obj("Impact reference: id from status_pages.list_impacts"),
    },
)
_POST_UPDATE_PROPS = {
    "message": _s("Update text; HTML is allowed"),
    "status_id": _from(
        "Status ID from status_pages.list_statuses",
        "pagerduty.status_pages.list_statuses",
    ),
    "severity_id": _from(
        "Severity ID from status_pages.list_severities",
        "pagerduty.status_pages.list_severities",
    ),
    "impacted_services": _IMPACTED_SERVICES,
    "update_frequency_ms": _int(
        "Promised ms until the next update; omit to promise no next update"
    ),
    "notify_subscribers": _bool("Set true to email and notify page subscribers"),
    "reported_at": _s("When the update was reported, ISO 8601"),
}
_POST_UPDATE_REQUIRED = (
    "status_page_id",
    "post_id",
    "message",
    "status_id",
    "severity_id",
    "impacted_services",
    "notify_subscribers",
)


def _status_page_lookup_caps(name, plural, label, post_type=False):
    props = {"status_page_id": _STATUS_PAGE}
    if post_type:
        props["post_type"] = _POST_TYPE_FILTER
    source = f"pagerduty.status_pages.list_{plural}"
    return [
        _cap(
            source,
            f"List the {label} defined on a status page",
            {**props, **_PAGE},
            ("status_page_id",),
        ),
        _cap(
            f"pagerduty.status_pages.get_{name}",
            f"Get one of a status page's {label}",
            {
                "status_page_id": _STATUS_PAGE,
                f"{name}_id": _from(
                    f"{name.capitalize()} ID from status_pages.list_{plural}", source
                ),
            },
            ("status_page_id", f"{name}_id"),
        ),
    ]


_STATUS_PAGE_CAPS = [
    _cap(
        "pagerduty.status_pages.list",
        "List public and private status pages, filtered by type, paged",
        {
            "status_page_type": _s(
                "Only pages of this kind",
                enum=["public", "private", "audience_specific"],
            ),
            **_PAGE,
        },
    ),
    *_status_page_lookup_caps("impact", "impacts", "impact levels", post_type=True),
    *_status_page_lookup_caps("service", "services", "services"),
    *_status_page_lookup_caps("severity", "severities", "severities", post_type=True),
    *_status_page_lookup_caps("status", "statuses", "post statuses", post_type=True),
    _cap(
        "pagerduty.status_pages.list_posts",
        "List incident and maintenance posts on a status page",
        {
            "status_page_id": _STATUS_PAGE,
            "post_type": _POST_TYPE_FILTER,
            "reviewed_status": _REVIEWED_STATUS,
            "statuses": _list(
                "Only posts with these status IDs from status_pages.list_statuses",
                "pagerduty.status_pages.list_statuses",
            ),
            **_PAGE,
        },
        ("status_page_id",),
    ),
    _cap(
        "pagerduty.status_pages.create_post",
        "Publish an incident or maintenance post on a status page",
        {
            "status_page_id": _STATUS_PAGE,
            **_POST_FIELD_PROPS,
            "updates": _objs(
                "Initial updates, each with message, status, severity, impacted_services"
            ),
        },
        ("status_page_id", "title", "post_type", "starts_at", "ends_at", "updates"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.get_post",
        "Get a status page incident or maintenance post with its times",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "include": _list(
                "Related objects to embed", enum=["status_page_post_update"]
            ),
        },
        ("status_page_id", "post_id"),
    ),
    _cap(
        "pagerduty.status_pages.update_post",
        "Change a status page post's title, type, or time window",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            **_POST_FIELD_PROPS,
        },
        ("status_page_id", "post_id", "title", "post_type", "starts_at", "ends_at"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.delete_post",
        "Remove a post and its updates from a status page",
        {"status_page_id": _STATUS_PAGE, "post_id": _STATUS_PAGE_POST},
        ("status_page_id", "post_id"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.list_post_updates",
        "List the updates on a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "reviewed_status": _REVIEWED_STATUS,
            **_PAGE,
        },
        ("status_page_id", "post_id"),
    ),
    _cap(
        "pagerduty.status_pages.create_post_update",
        "Add an update to a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            **_POST_UPDATE_PROPS,
        },
        _POST_UPDATE_REQUIRED,
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.get_post_update",
        "Get one update on a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "post_update_id": _STATUS_PAGE_POST_UPDATE,
        },
        ("status_page_id", "post_id", "post_update_id"),
    ),
    _cap(
        "pagerduty.status_pages.update_post_update",
        "Replace an update on a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "post_update_id": _STATUS_PAGE_POST_UPDATE,
            **_POST_UPDATE_PROPS,
        },
        _POST_UPDATE_REQUIRED + ("post_update_id",),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.delete_post_update",
        "Delete an update from a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "post_update_id": _STATUS_PAGE_POST_UPDATE,
        },
        ("status_page_id", "post_id", "post_update_id"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.get_postmortem",
        "Get the postmortem on a status page post",
        {"status_page_id": _STATUS_PAGE, "post_id": _STATUS_PAGE_POST},
        ("status_page_id", "post_id"),
    ),
    _cap(
        "pagerduty.status_pages.set_postmortem",
        "Create or replace the postmortem on a status page post",
        {
            "status_page_id": _STATUS_PAGE,
            "post_id": _STATUS_PAGE_POST,
            "message": _s("Postmortem text; HTML is allowed"),
            "notify_subscribers": _bool("Set true to notify page subscribers"),
        },
        ("status_page_id", "post_id", "message", "notify_subscribers"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.delete_postmortem",
        "Delete the postmortem from a status page post",
        {"status_page_id": _STATUS_PAGE, "post_id": _STATUS_PAGE_POST},
        ("status_page_id", "post_id"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.list_subscriptions",
        "List subscribers of a status page",
        {
            "status_page_id": _STATUS_PAGE,
            "status": _s(
                "Only subscriptions in this state",
                enum=["active", "pending", "suspended"],
            ),
            "channel": _s(
                "Only subscriptions on this channel", enum=["webhook", "email", "slack"]
            ),
            **_PAGE,
        },
        ("status_page_id",),
    ),
    _cap(
        "pagerduty.status_pages.create_subscription",
        "Subscribe an email address or webhook to a status page",
        {
            "status_page_id": _STATUS_PAGE,
            "channel": _s("Delivery channel", enum=["webhook", "email"]),
            "contact": _s("Email address or webhook URL to notify"),
            "subscribable_object": {
                "type": "object",
                "description": "What to follow: the page, one of its services, or a post",
                "properties": {
                    "id": _s("ID of the page, service, or post"),
                    "type": _s(
                        "Kind of object",
                        enum=["status_page", "status_page_service", "status_page_post"],
                    ),
                },
                "required": ["id", "type"],
            },
        },
        ("status_page_id", "channel", "contact", "subscribable_object"),
        write=True,
    ),
    _cap(
        "pagerduty.status_pages.get_subscription",
        "Get a status page subscriber's channel, contact, and status",
        {
            "status_page_id": _STATUS_PAGE,
            "subscription_id": _STATUS_PAGE_SUBSCRIPTION,
        },
        ("status_page_id", "subscription_id"),
    ),
    _cap(
        "pagerduty.status_pages.delete_subscription",
        "Remove a subscriber from a status page",
        {
            "status_page_id": _STATUS_PAGE,
            "subscription_id": _STATUS_PAGE_SUBSCRIPTION,
        },
        ("status_page_id", "subscription_id"),
        write=True,
    ),
]

_AUTOMATION_ACTION = _from(
    "Automation action ID from automation_actions.list",
    "pagerduty.automation_actions.list",
)
_AUTOMATION_RUNNER = _from(
    "Runner ID from automation_actions.list_runners",
    "pagerduty.automation_actions.list_runners",
)
_ACTION_CLASSIFICATION = _s(
    "Whether the action gathers data or fixes things",
    enum=["diagnostic", "remediation"],
)
_ACTION_TYPE = _s(
    "Script run on a runner, or a Process Automation job",
    enum=["script", "process_automation"],
)
_INVOCATION_STATES = [
    "prepared",
    "created",
    "sent",
    "queued",
    "running",
    "aborted",
    "completed",
    "error",
    "unknown",
]
_ACTION_PROPS = {
    "name": _s("Action name"),
    "description": _s("What the action does"),
    "action_classification": _ACTION_CLASSIFICATION,
    "runner_id": _AUTOMATION_RUNNER,
    "only_invocable_on_unresolved_incidents": _bool(
        "Set true to allow runs only on open incidents"
    ),
    "allow_invocation_manually": _bool("Set true to let responders run it by hand"),
    "allow_invocation_from_event_orchestration": _bool(
        "Set true to let event orchestration rules run it"
    ),
    "map_to_all_services": _bool("Set true to make it available on every service"),
    "action_data_reference": _obj(
        "Script and invocation_command, or process_automation_job_id and its options"
    ),
}


def _association_caps(owner, owner_key, owner_prop, kind, prop, label):
    aa = "pagerduty.automation_actions."
    plural = f"{kind}s"
    base = {owner_key: owner_prop}
    item = {**base, f"{kind}_id": prop}
    return [
        _cap(
            f"{aa}list_{owner}{plural}",
            f"List the {plural} an automation {label} is linked to",
            base,
            (owner_key,),
        ),
        _cap(
            f"{aa}associate_{owner}{kind}",
            f"Link an automation {label} to a {kind}",
            item,
            (owner_key, f"{kind}_id"),
            write=True,
        ),
        _cap(
            f"{aa}get_{owner}{kind}_association",
            f"Get the link between an automation {label} and a {kind}",
            item,
            (owner_key, f"{kind}_id"),
        ),
        _cap(
            f"{aa}disassociate_{owner}{kind}",
            f"Unlink an automation {label} from a {kind}",
            item,
            (owner_key, f"{kind}_id"),
            write=True,
        ),
    ]


_RUNNER_PROPS = {
    "name": _s("Runner name"),
    "description": _s("What the runner is for"),
    "runbook_base_uri": _s(
        "Runbook Automation host, such as acme.runbook.pagerduty.cloud"
    ),
    "runbook_api_key": _s("Runbook Automation API token; required for runbook runners"),
}
_AUTOMATION_ACTION_CAPS = [
    _cap(
        "pagerduty.automation_actions.list",
        "Search automation actions by name, runner, team, service, or type",
        {
            "name": _s("Only actions whose name contains this text"),
            "runner_id": _AUTOMATION_RUNNER,
            "classification": _ACTION_CLASSIFICATION,
            "team_id": _TEAM,
            "service_id": _SERVICE,
            "action_type": _ACTION_TYPE,
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.automation_actions.get",
        "Get an automation action's type, runner, and invocation rules",
        {"action_id": _AUTOMATION_ACTION},
        ("action_id",),
    ),
    _cap(
        "pagerduty.automation_actions.create",
        "Create an automation action that runs a script or Process Automation job",
        {
            "action_type": _ACTION_TYPE,
            **_ACTION_PROPS,
            "service_ids": _SERVICES,
            "team_ids": _TEAMS,
        },
        ("name", "description", "action_type", "action_data_reference"),
        write=True,
    ),
    _cap(
        "pagerduty.automation_actions.update",
        "Change an automation action's runner, rules, or script reference",
        {"action_id": _AUTOMATION_ACTION, **_ACTION_PROPS},
        ("action_id",),
        write=True,
    ),
    _cap(
        "pagerduty.automation_actions.delete",
        "Remove an automation action so it can no longer be run",
        {"action_id": _AUTOMATION_ACTION},
        ("action_id",),
        write=True,
    ),
    _cap(
        "pagerduty.automation_actions.invoke",
        "Run an automation action in the context of an incident",
        {
            "action_id": _AUTOMATION_ACTION,
            "incident_id": _INCIDENT,
            "alert_id": _from(
                "Alert ID from incidents.list_alerts", "pagerduty.incidents.list_alerts"
            ),
        },
        ("action_id", "incident_id"),
        write=True,
    ),
    *_association_caps(
        "", "action_id", _AUTOMATION_ACTION, "service", _SERVICE, "action"
    ),
    *_association_caps("", "action_id", _AUTOMATION_ACTION, "team", _TEAM, "action"),
    _cap(
        "pagerduty.automation_actions.list_invocations",
        "List automation action runs",
        {
            "invocation_state": _s("Only runs in this state", enum=_INVOCATION_STATES),
            "not_invocation_state": _s(
                "Leave out runs in this state", enum=_INVOCATION_STATES
            ),
            "incident_id": _INCIDENT,
            "action_id": _AUTOMATION_ACTION,
        },
    ),
    _cap(
        "pagerduty.automation_actions.get_invocation",
        "Get an automation action run and its state",
        {
            "invocation_id": _from(
                "Invocation ID from automation_actions.list_invocations",
                "pagerduty.automation_actions.list_invocations",
            )
        },
        ("invocation_id",),
    ),
    _cap(
        "pagerduty.automation_actions.list_runners",
        "Search the runners that execute automation actions, by name",
        {
            "name": _s("Only runners whose name contains this text"),
            "include": _list("Extra data to include", enum=["associated_actions"]),
            **_CURSOR,
        },
    ),
    _cap(
        "pagerduty.automation_actions.get_runner",
        "Get a runner's type, status, and runbook base URL",
        {"runner_id": _AUTOMATION_RUNNER},
        ("runner_id",),
    ),
    _cap(
        "pagerduty.automation_actions.create_runner",
        "Register a sidecar or Runbook Automation runner",
        {
            "runner_type": _s("Kind of runner", enum=["sidecar", "runbook"]),
            **_RUNNER_PROPS,
            "team_ids": _TEAMS,
        },
        ("runner_type", "name", "description"),
        write=True,
    ),
    _cap(
        "pagerduty.automation_actions.update_runner",
        "Rename a runner or change its runbook URL or API key",
        {"runner_id": _AUTOMATION_RUNNER, **_RUNNER_PROPS},
        ("runner_id",),
        write=True,
    ),
    _cap(
        "pagerduty.automation_actions.delete_runner",
        "Remove a runner; actions that use it can no longer run",
        {"runner_id": _AUTOMATION_RUNNER},
        ("runner_id",),
        write=True,
    ),
    *_association_caps(
        "runner_", "runner_id", _AUTOMATION_RUNNER, "team", _TEAM, "runner"
    ),
]

_SHIFT_SCHEDULE = _from(
    "Shift-based schedule ID from shift_schedules.list",
    "pagerduty.shift_schedules.list",
)
_ROTATION = _from(
    "Rotation ID from shift_schedules.list_rotations",
    "pagerduty.shift_schedules.list_rotations",
)
_ROTATION_EVENT = _from(
    "Event ID from shift_schedules.list_rotation_events",
    "pagerduty.shift_schedules.list_rotation_events",
)
_CUSTOM_SHIFT = _from(
    "Custom shift ID from shift_schedules.list_custom_shifts",
    "pagerduty.shift_schedules.list_custom_shifts",
)
_SHIFT_OVERRIDE = _from(
    "Override ID from shift_schedules.list_overrides",
    "pagerduty.shift_schedules.list_overrides",
)
_SHIFT_RANGE_PROPS = {
    "since": _SINCE,
    "until": _UNTIL,
    "time_zone": _TIME_ZONE,
    "overflow": _bool("Set true to keep shifts that run past the range uncut"),
}
_SHIFT_SCHEDULE_PROPS = {
    "name": _s("Schedule name"),
    "time_zone": _s("IANA time zone for the schedule, such as America/New_York"),
    "description": _s("What the schedule covers"),
    "team_ids": _TEAMS,
}
_MEMBER = {
    "type": "object",
    "description": "Member: type user_member with user_id from users.list, or empty_member",
    "properties": {
        "type": _s("Kind of member", enum=["user_member", "empty_member"]),
        "user_id": _s("User ID from users.list, for user_member"),
    },
    "required": ["type"],
}
_SHIFT_ASSIGNMENTS = _objs(
    "Assignments, each with type shift_assignment and a member object"
)
_ZONED_TIME = {
    "type": "object",
    "description": "Wall clock time with date_time (ISO 8601) and IANA time_zone",
    "properties": {
        "date_time": _s("Local date and time, ISO 8601"),
        "time_zone": _s("IANA time zone, such as UTC"),
    },
    "required": ["date_time", "time_zone"],
}
_ROTATION_EVENT_PROPS = {
    "name": _s("Event name"),
    "start_time": _ZONED_TIME,
    "end_time": _ZONED_TIME,
    "effective_since": _s("When the event starts applying, ISO 8601"),
    "effective_until": _s("When the event stops applying, ISO 8601"),
    "recurrence": _list("RFC 5545 recurrence rules, such as RRULE:FREQ=WEEKLY"),
    "assignment_strategy": _obj(
        "Strategy with type, members, and shifts_per_member for rotating ones"
    ),
}
_ROTATION_EVENT_REQUIRED = (
    "schedule_id",
    "rotation_id",
    "name",
    "start_time",
    "end_time",
    "effective_since",
    "recurrence",
    "assignment_strategy",
)
_SHIFT_SCHEDULE_CAPS = [
    _cap(
        "pagerduty.shift_schedules.list",
        "List shift-based (v3) schedules",
        {
            "query": _s("Only schedules whose name contains this text"),
            "team_ids": _TEAMS,
            "user_id": _USER,
            **_PAGE,
        },
    ),
    _cap(
        "pagerduty.shift_schedules.get",
        "Get a shift-based schedule, optionally with its final rendered shifts",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            **_SHIFT_RANGE_PROPS,
            "include": _list("Extra data to include", enum=["final_schedule", "users"]),
        },
        ("schedule_id",),
    ),
    _cap(
        "pagerduty.shift_schedules.create",
        "Create an empty shift-based schedule",
        _SHIFT_SCHEDULE_PROPS,
        ("name", "time_zone"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.update",
        "Update a shift-based schedule's name, time zone, description, or teams",
        {"schedule_id": _SHIFT_SCHEDULE, **_SHIFT_SCHEDULE_PROPS},
        ("schedule_id", "time_zone"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.delete",
        "Delete a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE},
        ("schedule_id",),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.list_audit_records",
        "List audit records (config changes) for a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, **_AUDIT},
        ("schedule_id",),
    ),
    _cap(
        "pagerduty.shift_schedules.list_custom_shifts",
        "List one-off custom shifts on a shift-based schedule in a time range",
        {"schedule_id": _SHIFT_SCHEDULE, **_SHIFT_RANGE_PROPS},
        ("schedule_id", "since", "until"),
    ),
    _cap(
        "pagerduty.shift_schedules.create_custom_shifts",
        "Add one-off custom shifts to a shift-based schedule",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "custom_shifts": _objs(
                "Shifts, each with type custom_shift, start_time, end_time, assignments"
            ),
        },
        ("schedule_id", "custom_shifts"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.get_custom_shift",
        "Get a custom shift on a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "custom_shift_id": _CUSTOM_SHIFT},
        ("schedule_id", "custom_shift_id"),
    ),
    _cap(
        "pagerduty.shift_schedules.update_custom_shift",
        "Replace the times and assignments of a custom shift",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "custom_shift_id": _CUSTOM_SHIFT,
            "start_time": _s("Shift start, ISO 8601"),
            "end_time": _s("Shift end, ISO 8601"),
            "assignments": _SHIFT_ASSIGNMENTS,
        },
        ("schedule_id", "custom_shift_id", "start_time", "end_time", "assignments"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.delete_custom_shift",
        "Delete a custom shift from a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "custom_shift_id": _CUSTOM_SHIFT},
        ("schedule_id", "custom_shift_id"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.list_overrides",
        "List overrides on a shift-based schedule in a time range",
        {"schedule_id": _SHIFT_SCHEDULE, **_SHIFT_RANGE_PROPS},
        ("schedule_id", "since", "until"),
    ),
    _cap(
        "pagerduty.shift_schedules.create_overrides",
        "Add overrides that swap who is on call on a shift-based schedule",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "overrides": _objs(
                "Overrides with start_time, end_time, overridden_member, overriding_member"
            ),
        },
        ("schedule_id", "overrides"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.get_override",
        "Get an override on a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "override_id": _SHIFT_OVERRIDE},
        ("schedule_id", "override_id"),
    ),
    _cap(
        "pagerduty.shift_schedules.update_override",
        "Change the time or members of an override on a shift-based schedule",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "override_id": _SHIFT_OVERRIDE,
            "start_time": _s("Override start, ISO 8601"),
            "end_time": _s("Override end, ISO 8601"),
            "overridden_member": _MEMBER,
            "overriding_member": _MEMBER,
        },
        ("schedule_id", "override_id", "start_time", "end_time", "overriding_member"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.delete_override",
        "Delete an override from a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "override_id": _SHIFT_OVERRIDE},
        ("schedule_id", "override_id"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.list_rotations",
        "List the rotations on a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, **_OFFSET_PAGE},
        ("schedule_id",),
    ),
    _cap(
        "pagerduty.shift_schedules.create_rotation",
        "Add an empty rotation to a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE},
        ("schedule_id",),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.get_rotation",
        "Get a rotation on a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "rotation_id": _ROTATION},
        ("schedule_id", "rotation_id"),
    ),
    _cap(
        "pagerduty.shift_schedules.delete_rotation",
        "Delete a rotation and its events from a shift-based schedule",
        {"schedule_id": _SHIFT_SCHEDULE, "rotation_id": _ROTATION},
        ("schedule_id", "rotation_id"),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.list_rotation_events",
        "List the recurring events that define a rotation",
        {"schedule_id": _SHIFT_SCHEDULE, "rotation_id": _ROTATION, **_OFFSET_PAGE},
        ("schedule_id", "rotation_id"),
    ),
    _cap(
        "pagerduty.shift_schedules.create_rotation_event",
        "Add a recurring event with members to a rotation",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "rotation_id": _ROTATION,
            **_ROTATION_EVENT_PROPS,
        },
        _ROTATION_EVENT_REQUIRED,
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.get_rotation_event",
        "Get a recurring event on a rotation",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "rotation_id": _ROTATION,
            "event_id": _ROTATION_EVENT,
        },
        ("schedule_id", "rotation_id", "event_id"),
    ),
    _cap(
        "pagerduty.shift_schedules.update_rotation_event",
        "Replace a recurring event on a rotation",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "rotation_id": _ROTATION,
            "event_id": _ROTATION_EVENT,
            **_ROTATION_EVENT_PROPS,
        },
        _ROTATION_EVENT_REQUIRED + ("event_id",),
        write=True,
    ),
    _cap(
        "pagerduty.shift_schedules.delete_rotation_event",
        "Delete a recurring event from a rotation",
        {
            "schedule_id": _SHIFT_SCHEDULE,
            "rotation_id": _ROTATION,
            "event_id": _ROTATION_EVENT,
        },
        ("schedule_id", "rotation_id", "event_id"),
        write=True,
    ),
]

_SNOW_INTEGRATION = _from(
    "ServiceNow integration ID from enrichment.list_servicenow_integrations",
    "pagerduty.enrichment.list_servicenow_integrations",
)
_SNOW_TABLE = _s("CMDB table ID from enrichment.get_servicenow_integration")
_SNOW_CREDENTIALS = _s(
    "Credentials ID from credentials.id in enrichment.get_servicenow_integration"
)
_SNOW_CREDENTIAL_FIELDS = {
    "instance_endpoint": _s(
        "ServiceNow instance URL, such as https://acme.service-now.com"
    ),
    "user": _s("ServiceNow user with read access to the synced CMDB tables"),
    "password": _s("Password for that ServiceNow user; it is never returned"),
}
_ENRICHMENT_SCHEMA = _from(
    "Enrichment schema ID from enrichment.list_schemas",
    "pagerduty.enrichment.list_schemas",
)
_EVENT_ENRICHMENT = _from(
    "Event enrichment ID from event_enrichments.list",
    "pagerduty.event_enrichments.list",
)
_FIELD_MAPPINGS = _objs(
    "Mappings from ServiceNow fields to schema fields, as the API documents them"
)
_CMDB_TABLE_PROPS = {
    "display_name": _s("Name shown in PagerDuty for this table"),
    "ci_table_name": _s("ServiceNow CI table, such as cmdb_ci_server"),
    "query_filter": _s("ServiceNow encoded query that limits synced rows"),
    "field_mappings": _FIELD_MAPPINGS,
}
_ENRICHMENT_ASSOCIATIONS = _objs(
    "Services or event orchestrations, each with id and type",
    {
        "id": _s("Service ID or event orchestration ID"),
        "type": _s(
            "Kind of entity",
            enum=["service_reference", "event_orchestration_reference"],
        ),
    },
    ("id", "type"),
)
_EVENT_ENRICHMENT_PROPS = {
    "name": _s("Event enrichment name"),
    "description": _s("What the enrichment adds to events"),
    "team_id": _TEAM,
}
_ENRICHMENT_CAPS = [
    _cap(
        "pagerduty.enrichment.list_servicenow_integrations",
        "List ServiceNow CMDB enrichment integrations",
    ),
    _cap(
        "pagerduty.enrichment.create_servicenow_integration",
        "Create a ServiceNow CMDB enrichment integration with tables to sync",
        {
            "name": _s("Integration name"),
            "description": _s("What the integration syncs"),
            "cmdb_tables": _objs(
                "Tables, each with display_name, ci_table_name, field_mappings"
            ),
        },
        ("name", "cmdb_tables"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.get_servicenow_integration",
        "Get a ServiceNow integration with its tables and sync status",
        {"integration_id": _SNOW_INTEGRATION},
        ("integration_id",),
    ),
    _cap(
        "pagerduty.enrichment.delete_servicenow_integration",
        "Delete a ServiceNow integration and stop its syncs",
        {"integration_id": _SNOW_INTEGRATION},
        ("integration_id",),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.add_servicenow_table",
        "Add a CMDB table to sync on a ServiceNow integration",
        {"integration_id": _SNOW_INTEGRATION, **_CMDB_TABLE_PROPS},
        ("integration_id", "display_name", "ci_table_name", "field_mappings"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.update_servicenow_table",
        "Replace a CMDB table's config before its first sync",
        {
            "integration_id": _SNOW_INTEGRATION,
            "table_id": _SNOW_TABLE,
            **_CMDB_TABLE_PROPS,
        },
        (
            "integration_id",
            "table_id",
            "display_name",
            "ci_table_name",
            "field_mappings",
        ),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.delete_servicenow_table",
        "Remove a CMDB table from a ServiceNow integration",
        {"integration_id": _SNOW_INTEGRATION, "table_id": _SNOW_TABLE},
        ("integration_id", "table_id"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.enable_servicenow_table",
        "Start syncing a CMDB table",
        {"integration_id": _SNOW_INTEGRATION, "table_id": _SNOW_TABLE},
        ("integration_id", "table_id"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.create_servicenow_credentials",
        "Store the ServiceNow login that CMDB enrichment syncs use",
        _SNOW_CREDENTIAL_FIELDS,
        ("instance_endpoint", "user", "password"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.get_servicenow_credentials",
        "Get the stored ServiceNow instance URL and user, without the password",
        {"credentials_id": _SNOW_CREDENTIALS},
        ("credentials_id",),
    ),
    _cap(
        "pagerduty.enrichment.update_servicenow_credentials",
        "Change the stored ServiceNow instance URL, user, or password",
        {"credentials_id": _SNOW_CREDENTIALS, **_SNOW_CREDENTIAL_FIELDS},
        ("credentials_id",),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.delete_servicenow_credentials",
        "Remove the stored ServiceNow login that CMDB syncs use",
        {"credentials_id": _SNOW_CREDENTIALS},
        ("credentials_id",),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.test_servicenow_table",
        "Fetch sample rows from a CMDB table to check its config",
        {"integration_id": _SNOW_INTEGRATION, "table_id": _SNOW_TABLE},
        ("integration_id", "table_id"),
    ),
    _cap(
        "pagerduty.enrichment.query",
        "Look up enrichment records by query field values",
        {
            "schema_id": _ENRICHMENT_SCHEMA,
            "query": _objs(
                "Field matches, each with a query field name and value",
                {"field": _s("Query field name"), "value": _s("Value to match")},
                ("field", "value"),
            ),
        },
        ("schema_id", "query"),
    ),
    _cap(
        "pagerduty.enrichment.list_schemas",
        "List the record schemas that event enrichment looks values up in",
    ),
    _cap(
        "pagerduty.enrichment.get_schema",
        "Get an enrichment schema's fields and source integration",
        {"schema_id": _ENRICHMENT_SCHEMA},
        ("schema_id",),
    ),
    _cap(
        "pagerduty.enrichment.create_schema",
        "Create a CSV enrichment schema with query and enriched fields",
        {
            "integration_type": _s("Source of the records", enum=["CSV"]),
            "name": _s("Schema name"),
            "description": _s("What the records describe"),
            "fields": _objs(
                "Fields, each with name and type query or enriched",
                {
                    "name": _s("Field name; matches the CSV column header"),
                    "type": _s("Role of the field", enum=["query", "enriched"]),
                },
                ("name", "type"),
            ),
        },
        ("name", "fields"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.update_schema",
        "Rename or redescribe an enrichment schema",
        {
            "schema_id": _ENRICHMENT_SCHEMA,
            "name": _s("New schema name"),
            "description": _s("New description"),
        },
        ("schema_id",),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.delete_schema",
        "Delete an enrichment schema and its records",
        {"schema_id": _ENRICHMENT_SCHEMA},
        ("schema_id",),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.list_records",
        "List the records in an enrichment schema",
        {"schema_id": _ENRICHMENT_SCHEMA, **_CURSOR},
        ("schema_id",),
    ),
    _cap(
        "pagerduty.enrichment.upload_records_csv",
        "Upsert enrichment records from CSV text, up to 1 MB",
        {
            "schema_id": _ENRICHMENT_SCHEMA,
            "csv": _s("CSV text with a header row matching the schema field names"),
            "filename": _s("File name to record for the upload, such as hosts.csv"),
        },
        ("schema_id", "csv"),
        write=True,
    ),
    _cap(
        "pagerduty.enrichment.delete_record",
        "Delete one enrichment record",
        {
            "schema_id": _ENRICHMENT_SCHEMA,
            "record_id": _from(
                "Record ID from enrichment.list_records",
                "pagerduty.enrichment.list_records",
            ),
        },
        ("schema_id", "record_id"),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.list",
        "List enrichments that add lookup data to events, paged",
        {
            "include": _list("Extra data to include", enum=["privileges"]),
            **_OFFSET_PAGE,
        },
    ),
    _cap(
        "pagerduty.event_enrichments.get",
        "Get an event enrichment's name, team, and description",
        {
            "event_enrichment_id": _EVENT_ENRICHMENT,
            "include": _list("Extra data to include", enum=["privileges"]),
        },
        ("event_enrichment_id",),
    ),
    _cap(
        "pagerduty.event_enrichments.create",
        "Add an event enrichment owned by a team; set its rules after",
        _EVENT_ENRICHMENT_PROPS,
        ("name",),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.update",
        "Update an event enrichment's name, description, or team",
        {"event_enrichment_id": _EVENT_ENRICHMENT, **_EVENT_ENRICHMENT_PROPS},
        ("event_enrichment_id",),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.delete",
        "Remove an event enrichment and its rules",
        {"event_enrichment_id": _EVENT_ENRICHMENT},
        ("event_enrichment_id",),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.get_default",
        "Get the account default event enrichment",
    ),
    _cap(
        "pagerduty.event_enrichments.set_default",
        "Make an event enrichment the account default",
        {"event_enrichment_id": _EVENT_ENRICHMENT},
        ("event_enrichment_id",),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.list_associations",
        "List services and orchestrations an event enrichment applies to",
        {
            "event_enrichment_id": _EVENT_ENRICHMENT,
            "association_type": _s(
                "Only this kind of entity", enum=["service", "event_orchestration"]
            ),
            **_OFFSET_PAGE,
        },
        ("event_enrichment_id",),
    ),
    _cap(
        "pagerduty.event_enrichments.add_associations",
        "Apply an event enrichment to services or orchestrations",
        {
            "event_enrichment_id": _EVENT_ENRICHMENT,
            "associations": _ENRICHMENT_ASSOCIATIONS,
        },
        ("event_enrichment_id", "associations"),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.remove_associations",
        "Stop applying an event enrichment to services or orchestrations",
        {
            "event_enrichment_id": _EVENT_ENRICHMENT,
            "associations": _ENRICHMENT_ASSOCIATIONS,
        },
        ("event_enrichment_id", "associations"),
        write=True,
    ),
    _cap(
        "pagerduty.event_enrichments.get_rules",
        "Get the rules an event enrichment runs",
        {"event_enrichment_id": _EVENT_ENRICHMENT},
        ("event_enrichment_id",),
    ),
    _cap(
        "pagerduty.event_enrichments.update_rules",
        "Replace the rules an event enrichment runs",
        {
            "event_enrichment_id": _EVENT_ENRICHMENT,
            "orchestration_path": _obj(
                "Rule tree with sets, as returned by event_enrichments.get_rules"
            ),
        },
        ("event_enrichment_id", "orchestration_path"),
        write=True,
    ),
]

CAPABILITIES.extend(
    _INCIDENT_CAPS
    + _INCIDENT_REVIEW_CAPS
    + _INCIDENT_TYPE_CAPS
    + _SERVICE_CAPS
    + _ESCALATION_POLICY_CAPS
    + _SCHEDULE_CAPS
    + _USER_CAPS
    + _TEAM_CAPS
    + _OPERATIONS_CAPS
    + _BUSINESS_SERVICE_CAPS
    + _TAG_CAPS
    + _ACCOUNT_CAPS
    + _EXTENSION_CAPS
    + _WEBHOOK_CAPS
    + _AUTOMATION_CAPS
    + _REPORTING_CAPS
    + _WORKFLOW_INTEGRATION_CAPS
    + _ANALYTICS_CAPS
    + _SERVICE_FIELD_CAPS
    + _SECURITY_CAPS
    + _EVENT_ORCHESTRATION_CAPS
    + _STATUS_PAGE_CAPS
    + _AUTOMATION_ACTION_CAPS
    + _SHIFT_SCHEDULE_CAPS
    + _ENRICHMENT_CAPS
)

for _cap_decl in CAPABILITIES:
    for _option in _cap_decl.get("scope_options", []):
        _option["capabilities"] = [
            c["capability_id"]
            for c in CAPABILITIES
            if _option["scope"] in c.get("required_scopes", [])
        ]
