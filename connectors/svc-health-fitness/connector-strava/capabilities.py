"""Strava connector capability declarations."""

from constellation_connector import annotations as _annotations

from annotations import ANNOTATIONS


def _activity_id_prop():
    return {
        "type": "string",
        "description": "Strava activity ID from a prior list_activities result.",
    }


def _segment_id_prop():
    return {
        "type": "string",
        "description": "Strava segment ID from a prior list_segments result.",
    }


def _athlete_id_prop():
    return {
        "type": "string",
        "description": (
            "Strava athlete ID. Typically resolved from the authenticated "
            "token via strava.get_athlete.id."
        ),
        "x-enum-from": "strava.get_athlete",
        "x-enum-value-path": "$.athlete.id",
        "x-enum-label-path": "$.athlete.username",
    }


def _club_id_prop():
    return {
        "type": "string",
        "description": "Strava club ID from a prior list_clubs result.",
        "x-enum-from": "strava.list_clubs",
        "x-enum-value-path": "$.clubs[*].id",
        "x-enum-label-path": "$.clubs[*].name",
    }


def _route_id_prop():
    return {
        "type": "string",
        "description": "Strava route ID (id_str) from a prior list_routes result.",
    }


def _segment_effort_id_prop():
    return {
        "type": "string",
        "description": "Segment effort ID from get_activity efforts or list_segment_efforts.",
    }


ACTIVITY_STREAM_KEYS = [
    "time",
    "distance",
    "latlng",
    "altitude",
    "velocity_smooth",
    "heartrate",
    "cadence",
    "watts",
    "temp",
    "moving",
    "grade_smooth",
]

SEGMENT_STREAM_KEYS = ["distance", "latlng", "altitude"]

ACTIVITY_TAGS = ["WithPet", "Recovery", "Competition", "ForACause", "Commute"]


def _stream_keys_prop(allowed: list[str]):
    return {
        "type": "array",
        "items": {"type": "string", "enum": allowed},
        "minItems": 1,
        "uniqueItems": True,
        "description": "Stream types to return. Defaults to every available type.",
    }


def _tags_prop(description: str):
    return {
        "type": "object",
        "properties": {
            tag: {
                "type": "boolean",
                "description": f"True adds {tag}, false removes it.",
            }
            for tag in ACTIVITY_TAGS
        },
        "additionalProperties": False,
        "description": description,
    }


_PAGE_PROP = {
    "type": "integer",
    "minimum": 1,
    "description": "Page number (1-indexed).",
}

_PER_PAGE_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 200,
    "default": 30,
    "description": "Items per page (Strava caps at 200).",
}


SCOPE_READ = "read"
SCOPE_READ_ALL = "read_all"
SCOPE_PROFILE_READ_ALL = "profile:read_all"
SCOPE_PROFILE_WRITE = "profile:write"
SCOPE_ACTIVITY_READ = "activity:read"
SCOPE_ACTIVITY_READ_ALL = "activity:read_all"
SCOPE_ACTIVITY_WRITE = "activity:write"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_READ,
        "label": "Read your public Strava profile",
        "capabilities": [
            "strava.get_athlete",
            "strava.list_segments",
            "strava.get_segment",
            "strava.list_routes",
            "strava.list_clubs",
            "strava.get_athlete_stats",
            "strava.get_club",
            "strava.get_gear",
            "strava.get_route",
            "strava.get_route_streams",
            "strava.list_segment_efforts",
            "strava.get_segment_effort",
            "strava.explore_segments",
            "strava.get_segment_streams",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_READ_ALL,
        "label": "Read your private segments, routes, and segment effort streams",
        "capabilities": [
            "strava.list_segments",
            "strava.get_segment",
            "strava.get_segment_streams",
            "strava.list_routes",
            "strava.get_route",
            "strava.get_route_streams",
            "strava.get_segment_effort_streams",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PROFILE_READ_ALL,
        "label": "Read your full Strava profile (including private fields)",
        "capabilities": ["strava.get_athlete", "strava.get_athlete_zones"],
        "default": True,
    },
    {
        "scope": SCOPE_PROFILE_WRITE,
        "label": "Update your weight and star or unstar segments",
        "capabilities": ["strava.update_athlete", "strava.star_segment"],
        "default": False,
    },
    {
        "scope": SCOPE_ACTIVITY_READ,
        "label": "Read your Strava activities",
        "capabilities": [
            "strava.list_activities",
            "strava.get_activity",
            "strava.list_activity_comments",
            "strava.list_activity_kudoers",
            "strava.list_activity_laps",
            "strava.get_activity_zones",
            "strava.get_activity_streams",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_ACTIVITY_READ_ALL,
        "label": "Read your private (Only Me) Strava activities",
        "capabilities": [
            "strava.list_activities",
            "strava.get_activity",
            "strava.list_activity_comments",
            "strava.list_activity_kudoers",
            "strava.list_activity_laps",
            "strava.get_activity_zones",
            "strava.get_activity_streams",
            "strava.update_activity",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_ACTIVITY_WRITE,
        "label": "Create activities and modify name, description, gear, sport type",
        "capabilities": [
            "strava.update_activity",
            "strava.create_activity",
            "strava.get_upload",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "strava.get_athlete",
        "provider": "strava",
        "description": "Get the authenticated athlete's profile",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [SCOPE_READ, SCOPE_PROFILE_READ_ALL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "strava.list_activities",
        "provider": "strava",
        "description": "List the authenticated athlete's activities",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "before": {
                    "type": "integer",
                    "description": (
                        "Epoch timestamp (seconds). Only return activities "
                        "started before this time."
                    ),
                },
                "after": {
                    "type": "integer",
                    "description": (
                        "Epoch timestamp (seconds). Only return activities "
                        "started after this time."
                    ),
                },
                "page": _PAGE_PROP,
                "per_page": _PER_PAGE_PROP,
            },
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.get_activity",
        "provider": "strava",
        "description": "Get detailed information about a single activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
                "include_all_efforts": {
                    "type": "boolean",
                    "description": "Include segment efforts in the response.",
                },
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.update_activity",
        "provider": "strava",
        "description": (
            "Update an activity's name, description, gear, sport type, flags, tags, "
            "or feed visibility."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
                "commute": {
                    "type": "boolean",
                    "description": "Mark activity as a commute.",
                },
                "name": {
                    "type": "string",
                    "description": "Activity name (free-text, public-visible).",
                },
                "description": {
                    "type": "string",
                    "description": (
                        "Activity description (free-text, public-visible)."
                    ),
                },
                "gear_id": {
                    "type": "string",
                    "description": "Gear ID (from your Strava gear settings).",
                },
                "sport_type": {
                    "type": "string",
                    "description": (
                        "Strava sport type (e.g. Ride, Run, Swim, VirtualRide). "
                        "See Strava docs for the full enum."
                    ),
                },
                "trainer": {
                    "type": "boolean",
                    "description": "Mark activity as done on a trainer or treadmill.",
                },
                "hide_from_home": {
                    "type": "boolean",
                    "description": "Mute the activity so it is hidden from followers' feeds.",
                },
                "tags": _tags_prop("Activity tags to set or clear."),
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_WRITE],
    },
    {
        "capability_id": "strava.list_segments",
        "provider": "strava",
        "description": "List the authenticated athlete's starred segments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE_PROP,
                "per_page": _PER_PAGE_PROP,
            },
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_segment",
        "provider": "strava",
        "description": "Get detailed information about a segment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _segment_id_prop(),
            },
            "required": ["segment_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.list_routes",
        "provider": "strava",
        "description": "List routes for an athlete",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "athlete_id": _athlete_id_prop(),
                "page": _PAGE_PROP,
                "per_page": _PER_PAGE_PROP,
            },
            "required": ["athlete_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.list_clubs",
        "provider": "strava",
        "description": "List the authenticated athlete's clubs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _PAGE_PROP,
                "per_page": _PER_PAGE_PROP,
            },
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_athlete_stats",
        "provider": "strava",
        "description": "Get recent, year-to-date, and all-time totals for the athlete",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "athlete_id": _athlete_id_prop(),
            },
            "required": ["athlete_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_athlete_zones",
        "provider": "strava",
        "description": "Get the athlete's heart rate and power zones",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [SCOPE_PROFILE_READ_ALL],
    },
    {
        "capability_id": "strava.update_athlete",
        "provider": "strava",
        "description": "Update the authenticated athlete's weight",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "weight": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "New body weight in kilograms.",
                },
            },
            "required": ["weight"],
        },
        "required_scopes": [SCOPE_PROFILE_WRITE],
    },
    {
        "capability_id": "strava.create_activity",
        "provider": "strava",
        "description": "Create a manual activity on the athlete's Strava account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Activity name (free-text, public-visible).",
                },
                "sport_type": {
                    "type": "string",
                    "description": "Strava sport type (e.g. Ride, Run, Swim, Walk).",
                },
                "start_date_local": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Local start time in ISO 8601, e.g. 2026-05-01T07:30:00Z.",
                },
                "elapsed_time": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Total activity duration in seconds.",
                },
                "description": {
                    "type": "string",
                    "description": "Activity description (free-text, public-visible).",
                },
                "distance": {
                    "type": "number",
                    "minimum": 0,
                    "description": "Distance covered in meters.",
                },
                "trainer": {
                    "type": "boolean",
                    "description": "Mark activity as done on a trainer or treadmill.",
                },
                "commute": {
                    "type": "boolean",
                    "description": "Mark activity as a commute. Cannot be combined with tags.",
                },
                "tags": _tags_prop(
                    "Activity tags to set. Cannot be combined with commute."
                ),
            },
            "required": ["name", "sport_type", "start_date_local", "elapsed_time"],
        },
        "required_scopes": [SCOPE_ACTIVITY_WRITE],
    },
    {
        "capability_id": "strava.list_activity_comments",
        "provider": "strava",
        "description": "List comments on an activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 30,
                    "description": "Comments per page (Strava caps at 200).",
                },
                "after_cursor": {
                    "type": "string",
                    "description": "Cursor from the last comment of a prior page to fetch the next page.",
                },
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.list_activity_kudoers",
        "provider": "strava",
        "description": "List athletes who gave kudos on an activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
                "page": _PAGE_PROP,
                "per_page": _PER_PAGE_PROP,
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.list_activity_laps",
        "provider": "strava",
        "description": "List the laps recorded for an activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.get_activity_zones",
        "provider": "strava",
        "description": "Get heart rate and power zone distribution for an activity (Summit)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.get_activity_streams",
        "provider": "strava",
        "description": "Get time-series streams (GPS, heart rate, power, etc.) for an activity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "activity_id": _activity_id_prop(),
                "keys": _stream_keys_prop(ACTIVITY_STREAM_KEYS),
            },
            "required": ["activity_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_READ],
    },
    {
        "capability_id": "strava.get_club",
        "provider": "strava",
        "description": "Get detailed information about a club",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "club_id": _club_id_prop(),
            },
            "required": ["club_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_gear",
        "provider": "strava",
        "description": "Get details for a bike or pair of shoes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "gear_id": {
                    "type": "string",
                    "description": "Gear ID (e.g. b123) from get_athlete bikes or shoes.",
                },
            },
            "required": ["gear_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_route",
        "provider": "strava",
        "description": "Get detailed information about a route",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "route_id": _route_id_prop(),
            },
            "required": ["route_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_route_streams",
        "provider": "strava",
        "description": "Get the distance, location, and altitude streams for a route",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "route_id": _route_id_prop(),
            },
            "required": ["route_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.list_segment_efforts",
        "provider": "strava",
        "description": "List the athlete's efforts on a segment (Summit)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _segment_id_prop(),
                "start_date_local": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only efforts after this local ISO 8601 time.",
                },
                "end_date_local": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only efforts before this local ISO 8601 time.",
                },
                "per_page": _PER_PAGE_PROP,
            },
            "required": ["segment_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_segment_effort",
        "provider": "strava",
        "description": "Get detailed information about a segment effort (Summit)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "effort_id": _segment_effort_id_prop(),
            },
            "required": ["effort_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_segment_effort_streams",
        "provider": "strava",
        "description": "Get time-series streams for a segment effort",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "effort_id": _segment_effort_id_prop(),
                "keys": _stream_keys_prop(ACTIVITY_STREAM_KEYS),
            },
            "required": ["effort_id"],
        },
        "required_scopes": [SCOPE_READ_ALL],
    },
    {
        "capability_id": "strava.explore_segments",
        "provider": "strava",
        "description": "Find the top 10 popular segments inside a map bounding box",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "bounds": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 4,
                    "maxItems": 4,
                    "description": "Box as [south_lat, west_lng, north_lat, east_lng] in degrees.",
                },
                "activity_type": {
                    "type": "string",
                    "enum": ["running", "riding"],
                    "description": "Only return running or riding segments.",
                },
                "min_cat": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 5,
                    "description": "Minimum climb category (0 to 5).",
                },
                "max_cat": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 5,
                    "description": "Maximum climb category (0 to 5).",
                },
            },
            "required": ["bounds"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.star_segment",
        "provider": "strava",
        "description": "Star or unstar a segment for the authenticated athlete",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _segment_id_prop(),
                "starred": {
                    "type": "boolean",
                    "description": "True to star the segment, false to unstar it.",
                },
            },
            "required": ["segment_id", "starred"],
        },
        "required_scopes": [SCOPE_PROFILE_WRITE],
    },
    {
        "capability_id": "strava.get_segment_streams",
        "provider": "strava",
        "description": "Get the distance, location, and altitude streams for a segment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _segment_id_prop(),
                "keys": _stream_keys_prop(SEGMENT_STREAM_KEYS),
            },
            "required": ["segment_id"],
        },
        "required_scopes": [SCOPE_READ],
    },
    {
        "capability_id": "strava.get_upload",
        "provider": "strava",
        "description": "Get the processing status of an activity upload",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "upload_id": {
                    "type": "string",
                    "description": "Upload ID returned by Strava when the file was uploaded.",
                },
            },
            "required": ["upload_id"],
        },
        "required_scopes": [SCOPE_ACTIVITY_WRITE],
    },
]

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
