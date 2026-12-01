"""RescueTime connector capability declarations.

RescueTime uses a user-generated API key (FlowAPIKey). The user picks a key
type at creation time — "Data Access Only" (read) or "Full Access" (read +
FocusTime + highlight writes). The connector cannot detect the key type from
the key itself; writes return a 403/401 at runtime when called with a
Data Access key. ``required_scopes`` is left empty everywhere; capability-
level deny is the permissioning lever.

The spec describes virtual scopes ``rescuetime:data`` / ``rescuetime:full``
as documentation for the key-type the user picked. Until the platform
surfaces those as selectable scope_options on API-key flows, we leave
``scope_options`` empty to match the convention used by other FlowAPIKey
connectors (toggl, airtable).
"""

_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "ISO 8601 date (YYYY-MM-DD). Server interprets in the user's RescueTime account timezone.",
}


_DATETIME_PROP = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 date-time (server timezone)",
}


_OFFLINE_TIME_PROP = {
    "type": "string",
    "pattern": "^\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}",
    "description": "Local time in your RescueTime timezone as YYYY-MM-DD HH:MM:SS. Offsets are ignored.",
}


_PERSPECTIVE_RANK_INTERVAL = {
    "type": "string",
    "enum": ["rank", "interval"],
    "default": "rank",
    "description": "rank = aggregated totals; interval = time series",
}


_RESOLUTION_PROP = {
    "type": "string",
    "enum": ["month", "week", "day", "hour", "minute"],
    "description": "Bucket size for perspective=interval. 'minute' returns 5-minute buckets.",
}


CAPABILITIES = [
    {
        "capability_id": "rescuetime.get_summary",
        "provider": "rescuetime",
        "description": "Last 14 days of daily productivity summary (productivity pulse + time buckets per day)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "rescuetime.list_activities",
        "provider": "rescuetime",
        "description": "Raw /data query. Aggregates time spent grouped by your chosen dimension (app, category, productivity bucket, or document) over a time window.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "perspective": {
                    "type": "string",
                    "enum": ["rank", "interval", "member"],
                    "default": "rank",
                    "description": "rank = grouped totals; interval = time series; member = per team member",
                },
                "resolution_time": _RESOLUTION_PROP,
                "restrict_kind": {
                    "type": "string",
                    "enum": [
                        "category",
                        "activity",
                        "productivity",
                        "document",
                        "overview",
                        "efficiency",
                    ],
                    "description": "Group results by app (activity), category, productivity bucket, document, top-level overview, or efficiency.",
                },
                "restrict_begin": _DATE_PROP,
                "restrict_end": _DATE_PROP,
                "restrict_thing": {
                    "type": "string",
                    "description": "Filter to one activity, category, or document",
                },
                "restrict_thingy": {
                    "type": "string",
                    "description": "Sub-filter (e.g. document title within an activity)",
                },
                "restrict_source_type": {
                    "type": "string",
                    "enum": ["computers", "mobile", "offline"],
                },
                "restrict_schedule_id": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_productivity_breakdown",
        "provider": "rescuetime",
        "description": "Time spent per productivity bucket (very distracting → very productive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "perspective": _PERSPECTIVE_RANK_INTERVAL,
                "resolution_time": _RESOLUTION_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_categories_breakdown",
        "provider": "rescuetime",
        "description": "Time spent per category (Software Development, Communication, Entertainment, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "perspective": _PERSPECTIVE_RANK_INTERVAL,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_activities_breakdown",
        "provider": "rescuetime",
        "description": "Time spent per individual app or website",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "perspective": _PERSPECTIVE_RANK_INTERVAL,
                "restrict_thing": {
                    "type": "string",
                    "description": "Filter to one app or domain (e.g. 'github.com')",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_overview_breakdown",
        "provider": "rescuetime",
        "description": "Time spent per top-level category group (e.g. Communication & Scheduling)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "perspective": _PERSPECTIVE_RANK_INTERVAL,
                "resolution_time": _RESOLUTION_PROP,
                "restrict_thing": {
                    "type": "string",
                    "description": "Filter to one top-level group by its name as shown in RescueTime.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_document_breakdown",
        "provider": "rescuetime",
        "description": "Time spent per window title / document / URL within an activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "restrict_thing": {
                    "type": "string",
                    "description": "Activity to drill into (e.g. 'github.com')",
                },
                "restrict_thingy": {
                    "type": "string",
                    "description": "Optional sub-filter (e.g. specific document title)",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.get_efficiency",
        "provider": "rescuetime",
        "description": "Hourly or daily efficiency score over a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": _DATE_PROP,
                "end": _DATE_PROP,
                "resolution_time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month"],
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_alerts",
        "provider": "rescuetime",
        "description": "User-configured alerts (e.g. 'spent 2h on social media today')",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "integer",
                    "description": "Only show triggers of this alert. Get IDs from list_alert_definitions.",
                    "x-enum-from": "rescuetime.list_alert_definitions",
                    "x-enum-value-path": "$.alerts[*].id",
                    "x-enum-label-path": "$.alerts[*].description",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_alert_definitions",
        "provider": "rescuetime",
        "description": "Alerts the user has defined in RescueTime, with their IDs and rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "alert_id": {
                    "type": "integer",
                    "description": "Only return this alert. Leave empty to list all defined alerts.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_highlights",
        "provider": "rescuetime",
        "description": "User-added daily highlights (manual log entries)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.create_highlight",
        "provider": "rescuetime",
        "description": "Post a daily highlight (text log entry). Requires a Full Access key. Destructive: adds an entry that cannot be removed via the API.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Highlight text (up to 255 characters)",
                },
                "date": {
                    "type": "string",
                    "format": "date",
                    "description": "Day to file it under, YYYY-MM-DD. Defaults to today in UTC, so pass the user's local date.",
                },
                "source": {
                    "type": "string",
                    "description": "Source label shown in the RescueTime UI",
                },
            },
            "required": ["description"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_offline_time",
        "provider": "rescuetime",
        "description": "Deprecated. Calls GET /offline_time_feed, which is not in the RescueTime API reference and may fail with NOT_FOUND. For offline time totals use rescuetime.list_activities with restrict_source_type=offline.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    **_DATETIME_PROP,
                    "description": "Passed through as start_time. Upstream does not document this filter.",
                },
                "end_time": {
                    **_DATETIME_PROP,
                    "description": "Passed through as end_time. Upstream does not document this filter.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.log_offline_time",
        "provider": "rescuetime",
        "description": "Log a block of offline activity (meeting, paper notes, etc.). Requires a Full Access key. Destructive: adds an entry that cannot be removed via the API.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": _OFFLINE_TIME_PROP,
                "end_time": _OFFLINE_TIME_PROP,
                "activity_name": {
                    "type": "string",
                    "description": "Short label for the offline activity",
                },
                "activity_details": {
                    "type": "string",
                    "description": "Optional longer notes",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 240,
                    "description": "Length in minutes, used instead of end_time. Max 240.",
                },
            },
            "required": ["start_time", "activity_name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.start_focustime",
        "provider": "rescuetime",
        "description": "Begin a FocusTime session blocking distracting sites for the given duration in minutes. Requires Premium + a Full Access key. Destructive: locks the user out of distracting sites until the session ends.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "duration": {
                    "type": "integer",
                    "enum": [
                        -1,
                        15,
                        30,
                        45,
                        60,
                        75,
                        90,
                        105,
                        120,
                        150,
                        180,
                        240,
                        300,
                        360,
                        420,
                        480,
                    ],
                    "description": "Minutes. -1 = until end of day.",
                },
            },
            "required": ["duration"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.end_focustime",
        "provider": "rescuetime",
        "description": "End the currently running FocusTime session. Requires Premium + a Full Access key. Destructive: cancels the in-progress focus block.",
        "parameter_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_focustime_sessions",
        "provider": "rescuetime",
        "description": "History of FocusTime sessions (paired from the started + ended feeds)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_focustime_started",
        "provider": "rescuetime",
        "description": "Raw feed of FocusTime session start events",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "rescuetime.list_focustime_ended",
        "provider": "rescuetime",
        "description": "Raw feed of FocusTime session end events",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
