"""Fitbit connector capability declarations.

Scope strings ARE the permissioning lever: each capability declares the
minimum Fitbit OAuth scope it requires (``activity``, ``sleep``, ``heartrate``,
``profile``, ``settings``, ``weight``, ``nutrition``). Operators grant the
narrowest scope set sufficient for the agent's job.
"""

_DATE_PROP = {
    "type": "string",
    "format": "date",
    "description": "Date in YYYY-MM-DD format (or 'today')",
}

_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 20,
    "description": "Maximum number of items to return (Fitbit caps at 100)",
}

_OFFSET_PROP = {
    "type": "integer",
    "enum": [0],
    "default": 0,
    "description": "Must be 0. To page, pass pagination.next as cursor",
}

_CURSOR_PROP = {
    "type": "string",
    "description": "pagination.next or previous URL from an earlier response",
}

_SORT_PROP = {
    "type": "string",
    "enum": ["asc", "desc"],
    "description": "Sort direction. Use 'desc' with before_date, 'asc' with after_date.",
}


CAPABILITIES = [
    {
        "capability_id": "fitbit.get_profile",
        "provider": "fitbit",
        "description": "Get the authenticated user's Fitbit profile",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["profile"],
        "scope_options": [
            {
                "scope": "profile",
                "label": "Read user profile (name, age, height, locale)",
                "capabilities": ["fitbit.get_profile"],
                "default": True,
            },
            {
                "scope": "activity",
                "label": "Read activity, steps, and exercise logs",
                "capabilities": [
                    "fitbit.get_daily_activity_summary",
                    "fitbit.list_activity_logs",
                    "fitbit.get_steps_time_series",
                    "fitbit.get_lifetime_stats",
                ],
                "default": True,
            },
            {
                "scope": "sleep",
                "label": "Read sleep logs and stages",
                "capabilities": [
                    "fitbit.get_sleep_log",
                    "fitbit.list_sleep_logs",
                ],
                "default": True,
            },
            {
                "scope": "heartrate",
                "label": "Read heart-rate data (intraday for other users needs Fitbit approval)",
                "capabilities": [
                    "fitbit.get_heart_rate_intraday",
                    "fitbit.get_heart_rate_time_series",
                ],
                "default": False,
            },
            {
                "scope": "weight",
                "label": "Read body weight, BMI, body-fat logs",
                "capabilities": ["fitbit.get_body_weight"],
                "default": False,
            },
            {
                "scope": "settings",
                "label": "Read paired devices and their settings",
                "capabilities": ["fitbit.list_devices"],
                "default": False,
            },
            {
                "scope": "nutrition",
                "label": "Write water intake to the user's food log",
                "capabilities": ["fitbit.log_water"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "fitbit.get_daily_activity_summary",
        "provider": "fitbit",
        "description": "Get the activity summary (steps, distance, calories, floors, active minutes) for a single date",
        "parameter_schema": {
            "type": "object",
            "properties": {"date": _DATE_PROP},
            "required": ["date"],
        },
        "required_scopes": ["activity"],
    },
    {
        "capability_id": "fitbit.list_activity_logs",
        "provider": "fitbit",
        "description": "List recorded exercise/activity logs in a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "before_date": {
                    **_DATE_PROP,
                    "description": "Return entries before this date (use with sort=desc)",
                },
                "after_date": {
                    **_DATE_PROP,
                    "description": "Return entries after this date (use with sort=asc)",
                },
                "sort": _SORT_PROP,
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["activity"],
    },
    {
        "capability_id": "fitbit.get_sleep_log",
        "provider": "fitbit",
        "description": "Get sleep log(s) for a single date, including stages and summary",
        "parameter_schema": {
            "type": "object",
            "properties": {"date": _DATE_PROP},
            "required": ["date"],
        },
        "required_scopes": ["sleep"],
    },
    {
        "capability_id": "fitbit.list_sleep_logs",
        "provider": "fitbit",
        "description": "List sleep logs in a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "before_date": {
                    **_DATE_PROP,
                    "description": "Return entries before this date (use with sort=desc)",
                },
                "after_date": {
                    **_DATE_PROP,
                    "description": "Return entries after this date (use with sort=asc)",
                },
                "sort": _SORT_PROP,
                "limit": _LIMIT_PROP,
                "offset": _OFFSET_PROP,
                "cursor": _CURSOR_PROP,
            },
        },
        "required_scopes": ["sleep"],
    },
    {
        "capability_id": "fitbit.get_heart_rate_intraday",
        "provider": "fitbit",
        "description": "Get intraday heart-rate time-series for a single date. Intraday for other users requires Fitbit access approval (Client/Server apps); Personal apps get own data.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "date": _DATE_PROP,
                "detail_level": {
                    "type": "string",
                    "enum": ["1sec", "1min", "5min", "15min"],
                    "default": "1min",
                    "description": "Granularity of the intraday data points",
                },
                "start_time": {
                    "type": "string",
                    "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$",
                    "description": "Window start time HH:mm; requires end_time",
                },
                "end_time": {
                    "type": "string",
                    "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$",
                    "description": "Window end time HH:mm; requires start_time",
                },
            },
            "required": ["date"],
        },
        "required_scopes": ["heartrate"],
    },
    {
        "capability_id": "fitbit.get_steps_time_series",
        "provider": "fitbit",
        "description": "Get the steps time-series between two dates (inclusive)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_date": {
                    **_DATE_PROP,
                    "description": "Range start date (YYYY-MM-DD or 'today')",
                },
                "end_date": {
                    **_DATE_PROP,
                    "description": "Range end date (YYYY-MM-DD or 'today')",
                },
            },
            "required": ["base_date", "end_date"],
        },
        "required_scopes": ["activity"],
    },
    {
        "capability_id": "fitbit.get_body_weight",
        "provider": "fitbit",
        "description": "Get body-weight log entries for a single date",
        "parameter_schema": {
            "type": "object",
            "properties": {"date": _DATE_PROP},
            "required": ["date"],
        },
        "required_scopes": ["weight"],
    },
    {
        "capability_id": "fitbit.log_water",
        "provider": "fitbit",
        "description": "Log a water-intake entry to the user's food diary. This is the only mutation in this connector.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "date": _DATE_PROP,
                "amount": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Quantity of water in the chosen unit",
                },
                "unit": {
                    "type": "string",
                    "enum": ["ml", "fl oz", "cup"],
                    "default": "ml",
                    "description": "Measurement unit",
                },
            },
            "required": ["date", "amount"],
        },
        "required_scopes": ["nutrition"],
    },
    {
        "capability_id": "fitbit.get_lifetime_stats",
        "provider": "fitbit",
        "description": (
            "Lifetime + best-day totals across activity (steps, distance, "
            "floors). Includes tracker-only counterparts."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["activity"],
    },
    {
        "capability_id": "fitbit.get_heart_rate_time_series",
        "provider": "fitbit",
        "description": (
            "Resting heart rate and zone-minute time-series across a date "
            "range (no intraday detail; sibling to get_heart_rate_intraday)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_date": {
                    **_DATE_PROP,
                    "description": "Range start date (YYYY-MM-DD or 'today')",
                },
                "end_date": {
                    **_DATE_PROP,
                    "description": "Range end date (YYYY-MM-DD or 'today')",
                },
            },
            "required": ["base_date", "end_date"],
        },
        "required_scopes": ["heartrate"],
    },
    {
        "capability_id": "fitbit.list_devices",
        "provider": "fitbit",
        "description": "List devices (trackers, scales) paired to the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["settings"],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
