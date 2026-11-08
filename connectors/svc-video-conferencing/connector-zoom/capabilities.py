"""Zoom capability declarations — plain dicts, no proto imports."""

SCOPE_LIST_MEETINGS = "meeting:read:list_meetings:admin"
SCOPE_READ_MEETING = "meeting:read:meeting:admin"
SCOPE_WRITE_MEETING = "meeting:write:meeting:admin"
SCOPE_UPDATE_MEETING = "meeting:update:meeting:admin"
SCOPE_DELETE_MEETING = "meeting:delete:meeting:admin"
SCOPE_LIST_RECORDINGS = "cloud_recording:read:list_user_recordings:admin"
SCOPE_LIST_USERS = "user:read:list_users:admin"
SCOPE_READ_USER = "user:read:user:admin"
SCOPE_LIST_WEBINARS = "webinar:read:list_webinars:admin"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_LIST_MEETINGS,
        "label": "List Zoom meetings",
        "capabilities": ["zoom.list_meetings"],
        "default": True,
    },
    {
        "scope": SCOPE_READ_MEETING,
        "label": "Read meeting details",
        "capabilities": ["zoom.get_meeting"],
        "default": True,
    },
    {
        "scope": SCOPE_WRITE_MEETING,
        "label": "Create Zoom meetings",
        "capabilities": ["zoom.create_meeting"],
        "default": True,
    },
    {
        "scope": SCOPE_UPDATE_MEETING,
        "label": "Update Zoom meetings",
        "capabilities": ["zoom.update_meeting"],
        "default": True,
    },
    {
        "scope": SCOPE_DELETE_MEETING,
        "label": "Delete Zoom meetings",
        "capabilities": ["zoom.delete_meeting"],
        "default": True,
    },
    {
        "scope": SCOPE_LIST_RECORDINGS,
        "label": "Read cloud recordings",
        "capabilities": ["zoom.list_recordings"],
        "default": True,
    },
    {
        "scope": SCOPE_LIST_USERS,
        "label": "List Zoom users",
        "capabilities": ["zoom.list_users"],
        "default": True,
    },
    {
        "scope": SCOPE_READ_USER,
        "label": "Read Zoom user details",
        "capabilities": ["zoom.get_user"],
        "default": True,
    },
    {
        "scope": SCOPE_LIST_WEBINARS,
        "label": "List Zoom webinars (paid Webinar add-on required)",
        "capabilities": ["zoom.list_webinars"],
        "default": False,
    },
]

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_MEETING_ID = {
    "type": "string",
    "description": "Zoom numeric meeting ID (or UUID for recurring instances)",
    "x-enum-from": "zoom.list_meetings",
}

_OCCURRENCE_ID = {
    "type": "string",
    "description": "Occurrence ID of a recurring meeting, from the occurrences list in get_meeting.",
}

_USER_ID = {
    "type": "string",
    "description": "User ID, email, or 'me' (authenticated user)",
    "default": "me",
    "x-enum-from": "zoom.list_users",
}


CAPABILITIES = [
    {
        "capability_id": "zoom.list_meetings",
        "provider": "zoom",
        "description": "List scheduled, live, or upcoming meetings for a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "type": {
                    "type": "string",
                    "enum": [
                        "scheduled",
                        "live",
                        "upcoming",
                        "upcoming_meetings",
                        "previous_meetings",
                    ],
                    "default": "scheduled",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 30,
                },
                "next_page_token": {"type": "string"},
                "from_date": {
                    "type": "string",
                    "description": "Earliest start date (YYYY-MM-DD) for previous_meetings listings.",
                },
                "to_date": {
                    "type": "string",
                    "description": "Latest start date (YYYY-MM-DD) for previous_meetings listings.",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone used to interpret from_date and to_date.",
                },
            },
        },
        "required_scopes": [SCOPE_LIST_MEETINGS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.get_meeting",
        "provider": "zoom",
        "description": "Get details of a specific meeting by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "occurrence_id": _OCCURRENCE_ID,
                "show_previous_occurrences": {
                    "type": "boolean",
                    "description": "Include past occurrences of a recurring meeting.",
                },
            },
            "required": ["meeting_id"],
        },
        "required_scopes": [SCOPE_READ_MEETING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.create_meeting",
        "provider": "zoom",
        "description": "Create or schedule a new Zoom meeting",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "topic": {"type": "string", "description": "Meeting topic/title"},
                "type": {
                    "type": "integer",
                    "enum": [1, 2, 3, 8],
                    "description": "1=instant, 2=scheduled, 3=recurring (no fixed time), 8=recurring (fixed time)",
                    "default": 2,
                },
                "start_time": {
                    "type": "string",
                    "description": "Meeting start time in ISO 8601 format (required for scheduled meetings)",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Meeting duration in minutes",
                    "default": 60,
                },
                "timezone": {"type": "string"},
                "agenda": {"type": "string"},
                "password": {
                    "type": "string",
                    "description": "Meeting passcode (max 10 characters)",
                },
                "waiting_room": {"type": "boolean"},
                "auto_recording": {
                    "type": "string",
                    "enum": ["local", "cloud", "none"],
                },
                "join_before_host": {"type": "boolean"},
            },
        },
        "required_scopes": [SCOPE_WRITE_MEETING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.update_meeting",
        "provider": "zoom",
        "description": "Patch fields on an existing Zoom meeting (mutates state)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "topic": {"type": "string"},
                "type": {"type": "integer", "enum": [1, 2, 3, 8]},
                "start_time": {"type": "string"},
                "duration": {"type": "integer", "minimum": 1},
                "timezone": {"type": "string"},
                "agenda": {"type": "string"},
                "password": {"type": "string"},
                "waiting_room": {"type": "boolean"},
                "auto_recording": {
                    "type": "string",
                    "enum": ["local", "cloud", "none"],
                },
                "join_before_host": {"type": "boolean"},
                "occurrence_id": {
                    "type": "string",
                    "description": "Specific occurrence (for recurring meetings)",
                },
                "settings": {"type": "object"},
            },
            "required": ["meeting_id"],
        },
        "required_scopes": [SCOPE_UPDATE_MEETING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.delete_meeting",
        "provider": "zoom",
        "description": "Delete a scheduled meeting by ID",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "meeting_id": _MEETING_ID,
                "occurrence_id": _OCCURRENCE_ID,
                "schedule_for_reminder": {
                    "type": "boolean",
                    "description": "Email the host and alternative hosts about the cancellation.",
                },
                "cancel_meeting_reminder": {
                    "type": "boolean",
                    "description": "Email registrants about the cancellation.",
                },
            },
            "required": ["meeting_id"],
        },
        "required_scopes": [SCOPE_DELETE_MEETING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.list_users",
        "provider": "zoom",
        "description": "List Zoom users on the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["active", "inactive", "pending"],
                    "default": "active",
                },
                "role_id": {"type": "string"},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 30,
                },
                "next_page_token": {"type": "string"},
                "include_fields": {
                    "type": "string",
                    "enum": ["custom_attributes", "host_key"],
                },
            },
        },
        "required_scopes": [SCOPE_LIST_USERS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.get_user",
        "provider": "zoom",
        "description": "Get details of a Zoom user (default 'me')",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "login_type": {"type": "string"},
                "encrypted_email": {"type": "boolean"},
            },
        },
        "required_scopes": [SCOPE_READ_USER],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.list_webinars",
        "provider": "zoom",
        "description": "List Zoom webinars for a user (paid Webinar add-on required)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "type": {
                    "type": "string",
                    "enum": ["scheduled", "upcoming"],
                    "default": "scheduled",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 30,
                },
                "next_page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_LIST_WEBINARS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "zoom.list_recordings",
        "provider": "zoom",
        "description": "List cloud recordings for a user within a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "from_date": {
                    "type": "string",
                    "description": "Start date (YYYY-MM-DD). Defaults to current date minus 1 month.",
                },
                "to_date": {
                    "type": "string",
                    "description": "End date (YYYY-MM-DD). Defaults to current date.",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 300,
                    "default": 30,
                },
                "next_page_token": {"type": "string"},
            },
        },
        "required_scopes": [SCOPE_LIST_RECORDINGS],
        "scope_options": _SCOPE_OPTIONS,
    },
]


_PAGE_SIZE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 300,
    "default": 30,
    "description": "Number of records per page (1 to 300).",
}

_NEXT_PAGE_TOKEN = {
    "type": "string",
    "description": "Token from the previous response's next_page_token to fetch the next page.",
}

_FROM_DATE = {
    "type": "string",
    "description": "Start of the date range (YYYY-MM-DD).",
}

_TO_DATE = {
    "type": "string",
    "description": "End of the date range (YYYY-MM-DD).",
}

_WEBINAR_ID = {
    "type": "string",
    "description": "Webinar ID from list_webinars, or a webinar instance UUID",
    "x-enum-from": "zoom.list_webinars",
}

_PAST_MEETING_ID = {
    "type": "string",
    "description": "Meeting ID from list_meetings, or an instance UUID from list_past_meeting_instances.",
    "x-enum-from": "zoom.list_meetings",
}

_PAST_WEBINAR_ID = {
    "type": "string",
    "description": "Webinar ID from list_webinars, or an instance UUID from list_past_webinar_instances.",
    "x-enum-from": "zoom.list_webinars",
}

_REQUIRED_USER_ID = {
    "type": "string",
    "description": "User ID or email from list_users.",
    "x-enum-from": "zoom.list_users",
}


def _id(description: str, enum_from: str) -> dict:
    return {"type": "string", "description": description, "x-enum-from": enum_from}


def _schema(properties: dict, required: tuple = ()) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    return schema


def _cap(
    capability_id: str,
    description: str,
    scope: str,
    properties: dict,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "zoom",
        "description": description,
        "parameter_schema": _schema(properties, required),
        "required_scopes": [scope],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _registrant_properties(
    id_key: str, id_schema: dict, webinar: bool = False, occurrences: bool = True
) -> dict:
    props = {
        id_key: id_schema,
        "email": {"type": "string", "description": "Registrant's email address."},
        "first_name": {"type": "string", "description": "Registrant's first name."},
        "last_name": {"type": "string", "description": "Registrant's last name."},
        "address": {"type": "string", "description": "Registrant's street address."},
        "city": {"type": "string", "description": "Registrant's city."},
        "state": {"type": "string", "description": "Registrant's state or province."},
        "zip": {"type": "string", "description": "Registrant's ZIP or postal code."},
        "country": {
            "type": "string",
            "description": "Registrant's two letter country code.",
        },
        "phone": {"type": "string", "description": "Registrant's phone number."},
        "industry": {"type": "string", "description": "Registrant's industry."},
        "org": {"type": "string", "description": "Registrant's organization."},
        "job_title": {"type": "string", "description": "Registrant's job title."},
        "comments": {
            "type": "string",
            "description": "Questions or comments from the registrant.",
        },
        "custom_questions": {
            "type": "array",
            "description": "Answers to custom registration questions as title and value pairs.",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "value": {"type": "string"},
                },
            },
        },
    }
    if webinar:
        props["language"] = {
            "type": "string",
            "description": "Registrant's language code, for example en-US.",
        }
    if occurrences:
        props["occurrence_ids"] = {
            "type": "string",
            "description": "Comma separated occurrence IDs to register for, from get_meeting.",
        }
    return props


_REGISTRANT_STATUS = {
    "type": "string",
    "enum": ["pending", "approved", "denied"],
    "default": "approved",
    "description": "Only return registrants with this approval status.",
}

_REGISTRANT_REFS = {
    "type": "array",
    "description": "Registrants to update, each with an id or email from the registrants list.",
    "items": {
        "type": "object",
        "properties": {"id": {"type": "string"}, "email": {"type": "string"}},
    },
}

_BATCH_REGISTRANTS = {
    "type": "array",
    "description": "Registrants to add, each with email, first_name and optional last_name.",
    "items": {
        "type": "object",
        "properties": {
            "email": {"type": "string"},
            "first_name": {"type": "string"},
            "last_name": {"type": "string"},
        },
        "required": ["email", "first_name"],
    },
}

_REGISTRATION_QUESTIONS = {
    "questions": {
        "type": "array",
        "description": "Standard registration fields to show, each with field_name and required.",
        "items": {"type": "object"},
    },
    "custom_questions": {
        "type": "array",
        "description": "Custom questions, each with title, type, required and answers.",
        "items": {"type": "object"},
    },
}

_POLL_PROPERTIES = {
    "title": {"type": "string", "description": "Poll title shown to participants."},
    "poll_type": {
        "type": "integer",
        "enum": [1, 2, 3],
        "description": "1 for a poll, 2 for an advanced poll, 3 for a quiz.",
    },
    "anonymous": {
        "type": "boolean",
        "description": "Hide participant identities in poll results.",
    },
    "questions": {
        "type": "array",
        "description": "Poll questions, each with name, type and answers.",
        "items": {"type": "object"},
    },
}

_SURVEY_PROPERTIES = {
    "custom_survey": {
        "type": "object",
        "description": "Zoom survey definition with title, anonymous, numbered_questions and questions.",
    },
    "show_in_the_browser": {
        "type": "boolean",
        "description": "Open the survey in the browser after the session ends.",
    },
    "third_party_survey": {
        "type": "string",
        "description": "URL of a third party survey to use instead of a Zoom survey.",
    },
}

_LIVESTREAM_PROPERTIES = {
    "stream_url": {
        "type": "string",
        "description": "RTMP ingest URL of the streaming service.",
    },
    "stream_key": {
        "type": "string",
        "description": "Stream key issued by the streaming service.",
    },
    "page_url": {
        "type": "string",
        "description": "Public page where viewers watch the stream.",
    },
    "resolution": {
        "type": "string",
        "enum": ["720p", "1080p"],
        "description": "Stream resolution.",
    },
}

_INVITE_ATTENDEES = {
    "type": "array",
    "description": "Attendees to create personal join links for, each with a display name.",
    "items": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "disable_audio": {"type": "boolean"},
            "disable_video": {"type": "boolean"},
        },
        "required": ["name"],
    },
}

_INVITE_TTL = {
    "type": "integer",
    "minimum": 0,
    "maximum": 7776000,
    "default": 7200,
    "description": "Seconds until the invite links expire.",
}

_MEETING_ID_RECORDING = {
    "type": "string",
    "description": "Meeting ID or UUID from list_recordings.",
    "x-enum-from": "zoom.list_recordings",
}

_RECORDING_DELETE_ACTION = {
    "type": "string",
    "enum": ["trash", "delete"],
    "default": "trash",
    "description": "trash moves to the recycle bin; delete removes permanently.",
}

_WEBINAR_PROPERTIES = {
    "topic": {"type": "string", "description": "Webinar topic shown to attendees."},
    "type": {
        "type": "integer",
        "enum": [5, 6, 9],
        "description": "5 for a webinar, 6 for recurring with no fixed time, 9 for recurring.",
    },
    "start_time": {
        "type": "string",
        "description": "Start time in ISO 8601 format, for example 2026-05-01T10:00:00Z.",
    },
    "duration": {
        "type": "integer",
        "minimum": 1,
        "description": "Duration in minutes.",
    },
    "timezone": {
        "type": "string",
        "description": "IANA timezone, for example America/New_York.",
    },
    "agenda": {"type": "string", "description": "Webinar description."},
    "password": {
        "type": "string",
        "description": "Webinar passcode (max 10 characters).",
    },
    "recurrence": {
        "type": "object",
        "description": "Recurrence rule with type, repeat_interval and end settings.",
    },
    "settings": {
        "type": "object",
        "description": "Webinar settings object, for example approval_type or auto_recording.",
    },
    "schedule_for": {
        "type": "string",
        "description": "Email or user ID of the user to schedule for, from list_users.",
    },
    "tracking_fields": {
        "type": "array",
        "description": "Tracking field values, each with field and value.",
        "items": {"type": "object"},
    },
}

_PRESENCE_STATUSES = [
    "Away",
    "Available",
    "In_Calendar_Event",
    "Presenting",
    "In_A_Zoom_Meeting",
    "On_A_Call",
    "Out_of_Office",
    "Busy",
    "Do_No_Disturb",
]

_SETTINGS_OPTION = {
    "type": "string",
    "enum": ["meeting_authentication", "recording_authentication", "meeting_security"],
    "description": "Settings group to target instead of the general settings.",
}

_SUMMARY_TIME_FIELD = {
    "type": "string",
    "enum": ["summary_start_time", "summary_created_time"],
    "description": "Which timestamp the date range filters on.",
}
_M = ("meeting_id",)
_W = ("webinar_id",)
_POLL_ID_M = _id("Poll ID from list_meeting_polls.", "zoom.list_meeting_polls")
_POLL_ID_W = _id("Poll ID from list_webinar_polls.", "zoom.list_webinar_polls")
_REG_ID_M = _id(
    "Registrant ID from list_meeting_registrants.", "zoom.list_meeting_registrants"
)
_REG_ID_W = _id(
    "Registrant ID from list_webinar_registrants.", "zoom.list_webinar_registrants"
)
_RECORDING_FILE_ID = _id(
    "Recording file ID from get_meeting_recordings.", "zoom.get_meeting_recordings"
)

MEETING_CAPABILITIES = [
    _cap(
        "zoom.list_upcoming_meetings",
        "List a user's meetings starting in the next 24 hours, including invitations",
        "meeting:read:list_upcoming_meetings:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.update_meeting_status",
        "End a live meeting or recover a deleted meeting",
        "meeting:update:status:admin",
        {
            "meeting_id": _MEETING_ID,
            "action": {
                "type": "string",
                "enum": ["end", "recover"],
                "description": "end stops a live meeting; recover restores a deleted one.",
            },
        },
        ("meeting_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_invitation",
        "Get the plain text invitation for a meeting",
        "meeting:read:invitation:admin",
        {"meeting_id": _MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.create_meeting_invite_links",
        "Create personal join links for named attendees of a meeting",
        "meeting:write:invite_links:admin",
        {"meeting_id": _MEETING_ID, "attendees": _INVITE_ATTENDEES, "ttl": _INVITE_TTL},
        ("meeting_id", "attendees"),
        destructive=True,
    ),
    _cap(
        "zoom.get_past_meeting",
        "Get details of a meeting that has ended",
        "meeting:read:past_meeting:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.list_past_meeting_instances",
        "List ended instances (UUIDs) of a meeting",
        "meeting:read:list_past_instances:admin",
        {"meeting_id": _MEETING_ID, "from_date": _FROM_DATE, "to_date": _TO_DATE},
        _M,
    ),
    _cap(
        "zoom.list_past_meeting_participants",
        "List participants of a meeting that has ended",
        "meeting:read:list_past_participants:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _M,
    ),
    _cap(
        "zoom.get_past_meeting_qa",
        "Get the Q&A questions and answers from a meeting that has ended",
        "meeting:read:past_qa:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.get_past_meeting_poll_results",
        "Get poll results from a meeting that has ended",
        "meeting:read:list_poll_results:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.list_meeting_templates",
        "List a user's meeting templates",
        "meeting:read:list_templates:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.create_meeting_template",
        "Save an existing meeting as a reusable meeting template",
        "meeting:write:template:admin",
        {
            "user_id": _USER_ID,
            "meeting_id": _MEETING_ID,
            "name": {"type": "string", "description": "Template name."},
            "save_recurrence": {
                "type": "boolean",
                "description": "Keep the meeting's recurrence rule in the template.",
            },
            "overwrite": {
                "type": "boolean",
                "description": "Replace an existing template with the same name.",
            },
        },
        ("meeting_id", "name"),
        destructive=True,
    ),
    _cap(
        "zoom.list_meeting_registrants",
        "List registrants of a meeting that requires registration",
        "meeting:read:list_registrants:admin",
        {
            "meeting_id": _MEETING_ID,
            "occurrence_id": _OCCURRENCE_ID,
            "status": _REGISTRANT_STATUS,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _M,
    ),
    _cap(
        "zoom.add_meeting_registrant",
        "Register a participant for a meeting",
        "meeting:write:registrant:admin",
        _registrant_properties("meeting_id", _MEETING_ID),
        ("meeting_id", "email", "first_name"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_registrant",
        "Get a meeting registrant's contact details, answers, status and join URL",
        "meeting:read:registrant:admin",
        {"meeting_id": _MEETING_ID, "registrant_id": _REG_ID_M},
        ("meeting_id", "registrant_id"),
    ),
    _cap(
        "zoom.delete_meeting_registrant",
        "Remove a registrant from a meeting",
        "meeting:delete:registrant:admin",
        {
            "meeting_id": _MEETING_ID,
            "registrant_id": _REG_ID_M,
            "occurrence_id": _OCCURRENCE_ID,
        },
        ("meeting_id", "registrant_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_meeting_registrant_status",
        "Approve, deny, or cancel meeting registrants",
        "meeting:update:registrant_status:admin",
        {
            "meeting_id": _MEETING_ID,
            "action": {
                "type": "string",
                "enum": ["approve", "cancel", "deny"],
                "description": "Status change to apply to the listed registrants.",
            },
            "registrants": _REGISTRANT_REFS,
            "occurrence_id": _OCCURRENCE_ID,
        },
        ("meeting_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.batch_add_meeting_registrants",
        "Register up to 30 participants for a meeting in one call",
        "meeting:write:batch_registrants:admin",
        {
            "meeting_id": _MEETING_ID,
            "registrants": _BATCH_REGISTRANTS,
            "auto_approve": {
                "type": "boolean",
                "description": "Approve the registrants immediately.",
            },
            "registrants_confirmation_email": {
                "type": "boolean",
                "description": "Send each registrant a confirmation email.",
            },
        },
        ("meeting_id", "registrants"),
        destructive=True,
    ),
    _cap(
        "zoom.list_meeting_registration_questions",
        "List the registration questions configured for a meeting",
        "meeting:read:list_registration_questions:admin",
        {"meeting_id": _MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.update_meeting_registration_questions",
        "Replace the registration questions for a meeting",
        "meeting:update:registration_question:admin",
        {"meeting_id": _MEETING_ID, **_REGISTRATION_QUESTIONS},
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.list_meeting_polls",
        "List a meeting's polls with their questions, answer choices and status",
        "meeting:read:list_polls:admin",
        {
            "meeting_id": _MEETING_ID,
            "anonymous": {
                "type": "boolean",
                "description": "Only return anonymous polls.",
            },
        },
        _M,
    ),
    _cap(
        "zoom.create_meeting_poll",
        "Add a poll with questions and answer choices to a scheduled meeting",
        "meeting:write:poll:admin",
        {"meeting_id": _MEETING_ID, **_POLL_PROPERTIES},
        ("meeting_id", "questions"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_poll",
        "Get a meeting poll's questions, answer choices, type and status",
        "meeting:read:poll:admin",
        {"meeting_id": _MEETING_ID, "poll_id": _POLL_ID_M},
        ("meeting_id", "poll_id"),
    ),
    _cap(
        "zoom.update_meeting_poll",
        "Replace a meeting poll's title, type, or questions",
        "meeting:update:poll:admin",
        {"meeting_id": _MEETING_ID, "poll_id": _POLL_ID_M, **_POLL_PROPERTIES},
        ("meeting_id", "poll_id"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_meeting_poll",
        "Remove a poll from a meeting so hosts can no longer launch it",
        "meeting:delete:poll:admin",
        {"meeting_id": _MEETING_ID, "poll_id": _POLL_ID_M},
        ("meeting_id", "poll_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_survey",
        "Get the post-meeting survey of a meeting",
        "meeting:read:survey:admin",
        {"meeting_id": _MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.update_meeting_survey",
        "Set or change the post-meeting survey of a meeting",
        "meeting:update:survey:admin",
        {"meeting_id": _MEETING_ID, **_SURVEY_PROPERTIES},
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.delete_meeting_survey",
        "Delete the post-meeting survey of a meeting",
        "meeting:delete:survey:admin",
        {"meeting_id": _MEETING_ID},
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_livestream",
        "Get a meeting's custom live stream settings (stream key omitted)",
        "meeting:read:livestream:admin",
        {"meeting_id": _MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.update_meeting_livestream",
        "Configure a meeting's custom live stream target",
        "meeting:update:livestream:admin",
        {"meeting_id": _MEETING_ID, **_LIVESTREAM_PROPERTIES},
        ("meeting_id", "stream_url", "stream_key", "page_url"),
        destructive=True,
    ),
    _cap(
        "zoom.update_meeting_livestream_status",
        "Start or stop a meeting's live stream",
        "meeting:update:livestream_status:admin",
        {
            "meeting_id": _MEETING_ID,
            "action": {
                "type": "string",
                "enum": ["start", "stop", "mode"],
                "description": "start or stop the stream, or mode to change layout settings.",
            },
            "settings": {
                "type": "object",
                "description": "Stream display settings, for example active_speaker_name.",
            },
        },
        ("meeting_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.list_meeting_summaries",
        "List a user's AI Companion meeting summaries",
        "meeting:read:list_summaries:admin",
        {
            "user_id": _USER_ID,
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "time_filter_field": _SUMMARY_TIME_FIELD,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.list_account_meeting_summaries",
        "List AI Companion meeting summaries across the account",
        "meeting:read:list_summaries:admin",
        {
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "time_filter_field": _SUMMARY_TIME_FIELD,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.get_meeting_summary",
        "Get the AI Companion summary of a meeting",
        "meeting:read:summary:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.delete_meeting_summary",
        "Delete the AI Companion summary of a meeting",
        "meeting:delete:summary:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_transcript",
        "Get transcript metadata and download link for a meeting",
        "cloud_recording:read:meeting_transcript:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
    ),
    _cap(
        "zoom.delete_meeting_transcript",
        "Permanently remove a meeting's AI Companion transcript",
        "cloud_recording:delete:meeting_transcript:admin",
        {"meeting_id": _PAST_MEETING_ID},
        _M,
        destructive=True,
    ),
]

RECORDING_CAPABILITIES = [
    _cap(
        "zoom.get_meeting_recordings",
        "Get the cloud recording files of one meeting",
        "cloud_recording:read:list_recording_files:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "ttl": {
                "type": "integer",
                "minimum": 1,
                "maximum": 604800,
                "description": "Seconds the returned download links stay valid.",
            },
        },
        _M,
    ),
    _cap(
        "zoom.delete_meeting_recordings",
        "Delete all cloud recording files of a meeting",
        "cloud_recording:delete:meeting_recording:admin",
        {"meeting_id": _MEETING_ID_RECORDING, "action": _RECORDING_DELETE_ACTION},
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.delete_recording_file",
        "Delete one cloud recording file of a meeting",
        "cloud_recording:delete:recording_file:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "recording_id": _RECORDING_FILE_ID,
            "action": _RECORDING_DELETE_ACTION,
        },
        ("meeting_id", "recording_id"),
        destructive=True,
    ),
    _cap(
        "zoom.recover_meeting_recordings",
        "Restore all of a meeting's cloud recordings from the recycle bin",
        "cloud_recording:update:recover_meeting_recordings:admin",
        {
            "meeting_id": {
                "type": "string",
                "description": "Meeting UUID from list_recordings.",
            }
        },
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.recover_recording_file",
        "Restore one cloud recording file from the recycle bin",
        "cloud_recording:update:recover_single_recording:admin",
        {"meeting_id": _MEETING_ID_RECORDING, "recording_id": _RECORDING_FILE_ID},
        ("meeting_id", "recording_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_recording_settings",
        "Get sharing and access settings of a meeting's cloud recording",
        "cloud_recording:read:recording_settings:admin",
        {"meeting_id": _MEETING_ID_RECORDING},
        _M,
    ),
    _cap(
        "zoom.update_recording_settings",
        "Change sharing and access settings of a meeting's cloud recording",
        "cloud_recording:update:recording_settings:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "share_recording": {
                "type": "string",
                "enum": ["publicly", "internally", "none"],
                "description": "Who the recording is shared with.",
            },
            "recording_authentication": {
                "type": "boolean",
                "description": "Require viewers to sign in.",
            },
            "authentication_option": {
                "type": "string",
                "description": "Authentication option ID from the account's sign in options.",
            },
            "authentication_domains": {
                "type": "string",
                "description": "Comma separated email domains allowed to view.",
            },
            "viewer_download": {
                "type": "boolean",
                "description": "Allow viewers to download the recording.",
            },
            "password": {
                "type": "string",
                "description": "Passcode viewers must enter to watch.",
            },
            "on_demand": {
                "type": "boolean",
                "description": "Require registration before viewing.",
            },
            "approval_type": {
                "type": "integer",
                "enum": [0, 1, 2],
                "description": "0 automatic, 1 manual, 2 no registration required.",
            },
            "send_email_to_host": {
                "type": "boolean",
                "description": "Email the host when someone registers.",
            },
            "show_social_share_buttons": {
                "type": "boolean",
                "description": "Show social share buttons on the registration page.",
            },
            "topic": {"type": "string", "description": "Recording display name."},
            "auto_delete": {
                "type": "boolean",
                "description": "Delete the recording automatically after the retention period.",
            },
        },
        _M,
        destructive=True,
    ),
    _cap(
        "zoom.get_recording_analytics_summary",
        "Get daily view and download counts for a meeting's cloud recording",
        "cloud_recording:read:recording_analytics_summary:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
        },
        _M,
    ),
    _cap(
        "zoom.get_recording_analytics_details",
        "List who viewed or downloaded a meeting's cloud recording",
        "cloud_recording:read:recording_analytics_details:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "type": {
                "type": "string",
                "enum": ["by_view", "by_download"],
                "description": "Return view events or download events.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _M,
    ),
    _cap(
        "zoom.list_recording_registrants",
        "List people registered to view an on-demand cloud recording",
        "cloud_recording:read:list_recording_registrants:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "status": _REGISTRANT_STATUS,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _M,
    ),
    _cap(
        "zoom.add_recording_registrant",
        "Register a viewer for an on-demand cloud recording",
        "cloud_recording:write:recording_registrant:admin",
        _registrant_properties("meeting_id", _MEETING_ID_RECORDING, occurrences=False),
        ("meeting_id", "email", "first_name"),
        destructive=True,
    ),
    _cap(
        "zoom.update_recording_registrant_status",
        "Approve or deny viewers registered for a cloud recording",
        "cloud_recording:update:registrant_status:admin",
        {
            "meeting_id": _MEETING_ID_RECORDING,
            "action": {
                "type": "string",
                "enum": ["approve", "deny"],
                "description": "Status change to apply to the listed registrants.",
            },
            "registrants": _REGISTRANT_REFS,
        },
        ("meeting_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.get_recording_registration_questions",
        "Get the registration questions for viewing a cloud recording",
        "cloud_recording:read:registration_questions:admin",
        {"meeting_id": _MEETING_ID_RECORDING},
        _M,
    ),
    _cap(
        "zoom.update_recording_registration_questions",
        "Replace the registration questions for viewing a cloud recording",
        "cloud_recording:update:registration_questions:admin",
        {"meeting_id": _MEETING_ID_RECORDING, **_REGISTRATION_QUESTIONS},
        _M,
        destructive=True,
    ),
]

WEBINAR_CAPABILITIES = [
    _cap(
        "zoom.create_webinar",
        "Schedule a new webinar (paid Webinar add-on required)",
        "webinar:write:webinar:admin",
        {
            "user_id": _USER_ID,
            **_WEBINAR_PROPERTIES,
            "template_id": {
                "type": "string",
                "description": "Webinar template ID from list_webinar_templates.",
                "x-enum-from": "zoom.list_webinar_templates",
            },
        },
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar",
        "Get details of a webinar",
        "webinar:read:webinar:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "occurrence_id": _OCCURRENCE_ID,
            "show_previous_occurrences": {
                "type": "boolean",
                "description": "Include past occurrences of a recurring webinar.",
            },
        },
        _W,
    ),
    _cap(
        "zoom.update_webinar",
        "Change fields on an existing webinar",
        "webinar:update:webinar:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "occurrence_id": _OCCURRENCE_ID,
            **_WEBINAR_PROPERTIES,
        },
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar",
        "Delete a webinar or one occurrence of it",
        "webinar:delete:webinar:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "occurrence_id": _OCCURRENCE_ID,
            "cancel_webinar_reminder": {
                "type": "boolean",
                "description": "Email panelists and registrants about the cancellation.",
            },
        },
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.end_webinar",
        "End a webinar that is in progress",
        "webinar:update:status:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.list_webinar_registrants",
        "List a webinar's registrants filtered by approval status",
        "webinar:read:list_registrants:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "occurrence_id": _OCCURRENCE_ID,
            "status": _REGISTRANT_STATUS,
            "tracking_source_id": _id(
                "Tracking source ID from list_webinar_tracking_sources.",
                "zoom.list_webinar_tracking_sources",
            ),
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _W,
    ),
    _cap(
        "zoom.add_webinar_registrant",
        "Register an attendee for a webinar",
        "webinar:write:registrant:admin",
        _registrant_properties("webinar_id", _WEBINAR_ID, webinar=True),
        ("webinar_id", "email", "first_name"),
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar_registrant",
        "Get a webinar registrant's contact details, answers, status and join URL",
        "webinar:read:registrant:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "registrant_id": _REG_ID_W,
            "occurrence_id": _OCCURRENCE_ID,
        },
        ("webinar_id", "registrant_id"),
    ),
    _cap(
        "zoom.delete_webinar_registrant",
        "Remove a registrant from a webinar",
        "webinar:delete:registrant:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "registrant_id": _REG_ID_W,
            "occurrence_id": _OCCURRENCE_ID,
        },
        ("webinar_id", "registrant_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_webinar_registrant_status",
        "Approve, deny, or cancel webinar registrants",
        "webinar:update:registrant_status:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "action": {
                "type": "string",
                "enum": ["approve", "deny", "cancel"],
                "description": "Status change to apply to the listed registrants.",
            },
            "registrants": _REGISTRANT_REFS,
            "occurrence_id": _OCCURRENCE_ID,
        },
        ("webinar_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.batch_add_webinar_registrants",
        "Register up to 30 attendees for a webinar in one call",
        "webinar:write:batch_registrants:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "registrants": _BATCH_REGISTRANTS,
            "auto_approve": {
                "type": "boolean",
                "description": "Approve the registrants immediately.",
            },
        },
        ("webinar_id", "registrants"),
        destructive=True,
    ),
    _cap(
        "zoom.list_webinar_registration_questions",
        "List the registration questions configured for a webinar",
        "webinar:read:list_registration_questions:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.update_webinar_registration_questions",
        "Replace the registration questions for a webinar",
        "webinar:update:registration_question:admin",
        {"webinar_id": _WEBINAR_ID, **_REGISTRATION_QUESTIONS},
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.list_webinar_panelists",
        "List a webinar's panelists with their names, emails and join URLs",
        "webinar:read:list_panelists:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.add_webinar_panelists",
        "Invite people as webinar panelists; Zoom emails each one a join link",
        "webinar:write:panelist:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "panelists": {
                "type": "array",
                "description": "Panelists to add, each with name and email.",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                    },
                    "required": ["name", "email"],
                },
            },
        },
        ("webinar_id", "panelists"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_webinar_panelist",
        "Take a panelist off a webinar and revoke their panelist join link",
        "webinar:delete:panelist:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "panelist_id": _id(
                "Panelist ID from list_webinar_panelists.",
                "zoom.list_webinar_panelists",
            ),
        },
        ("webinar_id", "panelist_id"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_all_webinar_panelists",
        "Remove every panelist from a webinar",
        "webinar:delete:panelist:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.list_webinar_polls",
        "List a webinar's polls with their questions, answer choices and status",
        "webinar:read:list_polls:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "anonymous": {
                "type": "boolean",
                "description": "Only return anonymous polls.",
            },
        },
        _W,
    ),
    _cap(
        "zoom.create_webinar_poll",
        "Add a poll with questions and answer choices to a webinar",
        "webinar:write:poll:admin",
        {"webinar_id": _WEBINAR_ID, **_POLL_PROPERTIES},
        ("webinar_id", "questions"),
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar_poll",
        "Get a webinar poll's questions, answer choices, type and status",
        "webinar:read:poll:admin",
        {"webinar_id": _WEBINAR_ID, "poll_id": _POLL_ID_W},
        ("webinar_id", "poll_id"),
    ),
    _cap(
        "zoom.update_webinar_poll",
        "Replace a webinar poll's title, type, or questions",
        "webinar:update:poll:admin",
        {"webinar_id": _WEBINAR_ID, "poll_id": _POLL_ID_W, **_POLL_PROPERTIES},
        ("webinar_id", "poll_id"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar_poll",
        "Remove a poll from a webinar so hosts can no longer launch it",
        "webinar:delete:poll:admin",
        {"webinar_id": _WEBINAR_ID, "poll_id": _POLL_ID_W},
        ("webinar_id", "poll_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar_survey",
        "Get the post-webinar survey of a webinar",
        "webinar:read:survey:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.update_webinar_survey",
        "Set or change the post-webinar survey of a webinar",
        "webinar:update:survey:admin",
        {
            "webinar_id": _WEBINAR_ID,
            **_SURVEY_PROPERTIES,
            "show_in_the_follow_up_email": {
                "type": "boolean",
                "description": "Include the survey link in the follow up email.",
            },
        },
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar_survey",
        "Delete the post-webinar survey of a webinar",
        "webinar:delete:survey:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar_livestream",
        "Get a webinar's custom live stream settings (stream key omitted)",
        "webinar:read:livestream:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.update_webinar_livestream",
        "Configure a webinar's custom live stream target",
        "webinar:update:livestream:admin",
        {"webinar_id": _WEBINAR_ID, **_LIVESTREAM_PROPERTIES},
        ("webinar_id", "stream_url", "stream_key", "page_url"),
        destructive=True,
    ),
    _cap(
        "zoom.update_webinar_livestream_status",
        "Start or stop a webinar's live stream",
        "webinar:update:livestream_status:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "action": {
                "type": "string",
                "enum": ["start", "stop"],
                "description": "Start or stop the stream.",
            },
            "settings": {
                "type": "object",
                "description": "Stream display settings, for example active_speaker_name.",
            },
        },
        ("webinar_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.create_webinar_invite_links",
        "Create personal join links for named attendees of a webinar",
        "webinar:write:invite_links:admin",
        {"webinar_id": _WEBINAR_ID, "attendees": _INVITE_ATTENDEES, "ttl": _INVITE_TTL},
        ("webinar_id", "attendees"),
        destructive=True,
    ),
    _cap(
        "zoom.list_webinar_tracking_sources",
        "List registration tracking sources of a webinar",
        "webinar:read:list_tracking_sources:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.list_webinar_templates",
        "List a user's webinar templates",
        "webinar:read:list_templates:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.create_webinar_template",
        "Save an existing webinar as a reusable webinar template",
        "webinar:write:template:admin",
        {
            "user_id": _USER_ID,
            "webinar_id": _WEBINAR_ID,
            "name": {"type": "string", "description": "Template name."},
            "save_recurrence": {
                "type": "boolean",
                "description": "Keep the webinar's recurrence rule in the template.",
            },
            "overwrite": {
                "type": "boolean",
                "description": "Replace an existing template with the same name.",
            },
        },
        ("webinar_id", "name"),
        destructive=True,
    ),
    _cap(
        "zoom.list_past_webinar_instances",
        "List ended instances (UUIDs) of a webinar",
        "webinar:read:list_past_instances:admin",
        {"webinar_id": _WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.list_past_webinar_participants",
        "List attendees of a webinar that has ended",
        "webinar:read:list_past_participants:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _W,
    ),
    _cap(
        "zoom.list_webinar_absentees",
        "List registrants who did not attend a webinar",
        "webinar:read:list_absentees:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "occurrence_id": _OCCURRENCE_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        _W,
    ),
    _cap(
        "zoom.get_past_webinar_poll_results",
        "Get poll results from a webinar that has ended",
        "webinar:read:list_past_polls:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        _W,
    ),
    _cap(
        "zoom.get_past_webinar_qa",
        "Get the Q&A from a webinar that has ended",
        "webinar:read:past_qa:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        _W,
    ),
]

_TRANSFER_FLAGS = {
    "transfer_email": {
        "type": "string",
        "description": "Email of the user who receives the deleted user's data.",
    },
    "transfer_meeting": {
        "type": "boolean",
        "description": "Transfer upcoming meetings to transfer_email.",
    },
    "transfer_webinar": {
        "type": "boolean",
        "description": "Transfer upcoming webinars to transfer_email.",
    },
    "transfer_recording": {
        "type": "boolean",
        "description": "Transfer cloud recordings to transfer_email.",
    },
    "transfer_whiteboard": {
        "type": "boolean",
        "description": "Transfer whiteboards to transfer_email.",
    },
}

USER_CAPABILITIES = [
    _cap(
        "zoom.create_user",
        "Add a user to the Zoom account",
        "user:write:user:admin",
        {
            "action": {
                "type": "string",
                "enum": ["create", "custCreate", "ssoCreate"],
                "default": "create",
                "description": "create sends an activation email; custCreate and ssoCreate skip it.",
            },
            "email": {
                "type": "string",
                "description": "Email address of the new user.",
            },
            "type": {
                "type": "integer",
                "enum": [1, 2, 4, 99],
                "default": 1,
                "description": "1 basic, 2 licensed, 4 unassigned, 99 none.",
            },
            "first_name": {"type": "string", "description": "User's first name."},
            "last_name": {"type": "string", "description": "User's last name."},
            "display_name": {"type": "string", "description": "User's display name."},
        },
        ("email",),
        destructive=True,
    ),
    _cap(
        "zoom.update_user",
        "Change profile fields of a Zoom user",
        "user:update:user:admin",
        {
            "user_id": _REQUIRED_USER_ID,
            "login_type": {
                "type": "integer",
                "description": "Login method of the user, needed when one email has several logins.",
            },
            "first_name": {"type": "string", "description": "User's first name."},
            "last_name": {"type": "string", "description": "User's last name."},
            "display_name": {"type": "string", "description": "User's display name."},
            "type": {
                "type": "integer",
                "enum": [1, 2, 4, 99],
                "description": "1 basic, 2 licensed, 4 unassigned, 99 none.",
            },
            "dept": {"type": "string", "description": "Department."},
            "job_title": {"type": "string", "description": "Job title."},
            "company": {"type": "string", "description": "Company name."},
            "location": {"type": "string", "description": "Office location."},
            "language": {
                "type": "string",
                "description": "Language code, for example en-US.",
            },
            "timezone": {"type": "string", "description": "IANA timezone."},
            "pmi": {
                "type": "integer",
                "description": "Personal meeting ID (10 digits).",
            },
            "use_pmi": {
                "type": "boolean",
                "description": "Use the personal meeting ID for instant meetings.",
            },
            "vanity_name": {
                "type": "string",
                "description": "Personal meeting room name.",
            },
            "manager": {"type": "string", "description": "Manager's email address."},
            "cost_center": {"type": "string", "description": "Cost center."},
            "group_id": {
                "type": "string",
                "description": "Group ID to assign the user to.",
            },
            "about_me": {"type": "string", "description": "Profile description."},
            "linkedin_url": {"type": "string", "description": "LinkedIn profile URL."},
        },
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_user",
        "Remove a user from the account or delete the user permanently",
        "user:delete:user:admin",
        {
            "user_id": _REQUIRED_USER_ID,
            "action": {
                "type": "string",
                "enum": ["disassociate", "delete"],
                "default": "disassociate",
                "description": "disassociate keeps the user as a free account; delete removes it.",
            },
            **_TRANSFER_FLAGS,
        },
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_user_status",
        "Activate or deactivate a Zoom user",
        "user:update:status:admin",
        {
            "user_id": _REQUIRED_USER_ID,
            "action": {
                "type": "string",
                "enum": ["activate", "deactivate", "clock_in", "clock_out"],
                "description": "Status change to apply to the user.",
            },
            "transfer_email": {
                "type": "string",
                "description": "Email of the user who receives data when deactivating.",
            },
        },
        ("user_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.update_user_email",
        "Change a user's email address",
        "user:update:email:admin",
        {
            "user_id": _REQUIRED_USER_ID,
            "email": {"type": "string", "description": "New email address."},
        },
        ("user_id", "email"),
        destructive=True,
    ),
    _cap(
        "zoom.check_user_email",
        "Check whether an email address already has a Zoom account",
        "user:read:email:admin",
        {"email": {"type": "string", "description": "Email address to check."}},
        ("email",),
    ),
    _cap(
        "zoom.check_vanity_name",
        "Check whether a personal meeting room name is taken",
        "user:read:pm_room:admin",
        {"vanity_name": {"type": "string", "description": "Room name to check."}},
        ("vanity_name",),
    ),
    _cap(
        "zoom.get_user_summary",
        "Get counts of users on the account by license type",
        "user:read:summary:admin",
        {},
    ),
    _cap(
        "zoom.get_user_settings",
        "Get a user's meeting, recording, and feature settings",
        "user:read:settings:admin",
        {
            "user_id": _USER_ID,
            "option": _SETTINGS_OPTION,
            "login_type": {
                "type": "integer",
                "description": "Login method of the user, needed when one email has several logins.",
            },
            "custom_query_fields": {
                "type": "string",
                "description": "Comma separated setting names to return, for example host_video.",
            },
        },
    ),
    _cap(
        "zoom.update_user_settings",
        "Change a user's meeting, recording, or feature settings",
        "user:update:settings:admin",
        {
            "user_id": _USER_ID,
            "option": _SETTINGS_OPTION,
            "settings": {
                "type": "object",
                "description": "Partial settings object in the shape returned by get_user_settings.",
            },
        },
        ("settings",),
        destructive=True,
    ),
    _cap(
        "zoom.get_user_permissions",
        "List the role permissions a user has",
        "user:read:list_permissions:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.get_meeting_summary_templates",
        "List the AI Companion summary templates available to a user",
        "user:read:settings:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.list_user_assistants",
        "List users allowed to schedule meetings on a user's behalf",
        "user:read:list_assistants:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.add_user_assistants",
        "Let other users schedule meetings on a user's behalf",
        "user:write:assistant:admin",
        {
            "user_id": _USER_ID,
            "assistants": {
                "type": "array",
                "description": "Assistants to add, each with an id or email from list_users.",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "email": {"type": "string"},
                    },
                },
            },
        },
        ("assistants",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_user_assistant",
        "Remove one scheduling assistant from a user",
        "user:delete:assistant:admin",
        {
            "user_id": _USER_ID,
            "assistant_id": _id(
                "Assistant ID from list_user_assistants.", "zoom.list_user_assistants"
            ),
        },
        ("assistant_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_all_user_assistants",
        "Remove every scheduling assistant from a user",
        "user:delete:assistant:admin",
        {"user_id": _USER_ID},
        destructive=True,
    ),
    _cap(
        "zoom.list_user_schedulers",
        "List users this user can schedule meetings for",
        "user:read:list_schedulers:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.delete_user_scheduler",
        "Revoke this user's permission to schedule for one other user",
        "user:delete:scheduler:admin",
        {
            "user_id": _USER_ID,
            "scheduler_id": _id(
                "Scheduler ID from list_user_schedulers.", "zoom.list_user_schedulers"
            ),
        },
        ("scheduler_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_all_user_schedulers",
        "Revoke this user's permission to schedule for anyone else",
        "user:delete:scheduler:admin",
        {"user_id": _USER_ID},
        destructive=True,
    ),
    _cap(
        "zoom.get_user_presence_status",
        "Get whether a user shows as available, away, do not disturb or in a meeting",
        "user:read:presence_status:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.update_user_presence_status",
        "Set a user's chat presence status",
        "user:update:presence_status:admin",
        {
            "user_id": _USER_ID,
            "status": {
                "type": "string",
                "enum": _PRESENCE_STATUSES,
                "description": "New presence status. Do_No_Disturb is Zoom's spelling.",
            },
            "duration": {
                "type": "integer",
                "minimum": 1,
                "maximum": 1440,
                "description": "Minutes to stay in Do_No_Disturb.",
            },
        },
        ("status",),
        destructive=True,
    ),
    _cap(
        "zoom.list_collaboration_devices",
        "List a user's Zoom Rooms collaboration devices",
        "user:read:list_collaboration_devices:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.get_collaboration_device",
        "Get one of a user's collaboration devices",
        "user:read:collaboration_device:admin",
        {
            "user_id": _USER_ID,
            "collaboration_device_id": _id(
                "Device ID from list_collaboration_devices.",
                "zoom.list_collaboration_devices",
            ),
        },
        ("collaboration_device_id",),
    ),
]

_GROUP_ID = {
    "type": "string",
    "description": "Group ID from list_groups.",
    "x-enum-from": "zoom.list_groups",
}
_GROUP_FILTER = {
    "type": "string",
    "description": "Only include users in this group, from list_groups.",
    "x-enum-from": "zoom.list_groups",
}
_DIVISION_ID = {
    "type": "string",
    "description": "Division ID from list_divisions.",
    "x-enum-from": "zoom.list_divisions",
}
_CONTACT_GROUP_ID = {
    "type": "string",
    "description": "Contact group ID from list_contact_groups.",
    "x-enum-from": "zoom.list_contact_groups",
}
_MEMBER_REFS = {
    "type": "array",
    "description": "Users to add, each with an id or email from list_users.",
    "items": {
        "type": "object",
        "properties": {"id": {"type": "string"}, "email": {"type": "string"}},
    },
}
_SETTINGS_BODY = {
    "type": "object",
    "description": "Partial settings object in the shape returned by the matching get call.",
}
_VB_FILE_IDS = {
    "type": "string",
    "description": "Comma separated virtual background file IDs to delete; omit to delete all.",
}

GROUP_CAPABILITIES = [
    _cap(
        "zoom.list_groups",
        "List the account's user groups",
        "group:read:list_groups:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_group",
        "Create a user group",
        "group:write:group:admin",
        {"name": {"type": "string", "description": "Name of the new group."}},
        ("name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_group",
        "Get a user group",
        "group:read:group:admin",
        {"group_id": _GROUP_ID},
        ("group_id",),
    ),
    _cap(
        "zoom.update_group",
        "Rename a user group",
        "group:update:group:admin",
        {
            "group_id": _GROUP_ID,
            "name": {"type": "string", "description": "New name for the group."},
        },
        ("group_id", "name"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_group",
        "Delete a user group",
        "group:delete:group:admin",
        {"group_id": _GROUP_ID},
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_group_admins",
        "List a group's administrators",
        "group:read:administrator:admin",
        {
            "group_id": _GROUP_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("group_id",),
    ),
    _cap(
        "zoom.add_group_admins",
        "Make users administrators of a group",
        "group:write:administrator:admin",
        {"group_id": _GROUP_ID, "admins": _MEMBER_REFS},
        ("group_id", "admins"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_group_admin",
        "Remove an administrator from a group",
        "group:delete:administrator:admin",
        {
            "group_id": _GROUP_ID,
            "admin_id": {
                "type": "string",
                "description": "Admin user ID from list_group_admins.",
                "x-enum-from": "zoom.list_group_admins",
            },
        },
        ("group_id", "admin_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_group_channels",
        "List the Team Chat channels a group belongs to",
        "group:read:list_channels:admin",
        {"group_id": _GROUP_ID},
        ("group_id",),
    ),
    _cap(
        "zoom.get_group_lock_settings",
        "Get the settings locked for a group",
        "group:read:lock_settings:admin",
        {
            "group_id": _GROUP_ID,
            "option": {
                "type": "string",
                "description": "Set to meeting_security to read the meeting security locks.",
            },
        },
        ("group_id",),
    ),
    _cap(
        "zoom.update_group_lock_settings",
        "Lock or unlock settings for a group",
        "group:update:lock_settings:admin",
        {
            "group_id": _GROUP_ID,
            "option": {
                "type": "string",
                "description": "Set to meeting_security to change the meeting security locks.",
            },
            "settings": _SETTINGS_BODY,
        },
        ("group_id", "settings"),
        destructive=True,
    ),
    _cap(
        "zoom.list_group_members",
        "List the users in a group with their names, emails and user types",
        "group:read:list_members:admin",
        {
            "group_id": _GROUP_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("group_id",),
    ),
    _cap(
        "zoom.add_group_members",
        "Add users to a group",
        "group:write:member:admin",
        {"group_id": _GROUP_ID, "members": _MEMBER_REFS},
        ("group_id", "members"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_group_member",
        "Remove a user from a group",
        "group:delete:member:admin",
        {
            "group_id": _GROUP_ID,
            "member_id": {
                "type": "string",
                "description": "Member user ID from list_group_members.",
                "x-enum-from": "zoom.list_group_members",
            },
        },
        ("group_id", "member_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_group_member",
        "Move a member to another group or make this their primary group",
        "group:update:member:admin",
        {
            "group_id": _GROUP_ID,
            "member_id": {
                "type": "string",
                "description": "Member user ID from list_group_members.",
                "x-enum-from": "zoom.list_group_members",
            },
            "action": {
                "type": "string",
                "enum": ["move", "set_primary"],
                "description": "move to change groups, set_primary to make this the primary group.",
            },
            "target_group_id": {
                "type": "string",
                "description": "Destination group ID from list_groups, needed for move.",
                "x-enum-from": "zoom.list_groups",
            },
        },
        ("group_id", "member_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.get_group_settings",
        "Get a group's meeting, recording, and feature settings",
        "group:read:settings:admin",
        {
            "group_id": _GROUP_ID,
            "option": {
                "type": "string",
                "enum": [
                    "meeting_authentication",
                    "recording_authentication",
                    "meeting_security",
                ],
                "description": "Settings group to read instead of the general settings.",
            },
            "custom_query_fields": {
                "type": "string",
                "description": "Comma separated setting names to return, for example host_video.",
            },
        },
        ("group_id",),
    ),
    _cap(
        "zoom.update_group_settings",
        "Change a group's meeting, recording, or feature settings",
        "group:update:settings:admin",
        {
            "group_id": _GROUP_ID,
            "option": {
                "type": "string",
                "enum": [
                    "meeting_authentication",
                    "recording_authentication",
                    "meeting_security",
                ],
                "description": "Settings group to change instead of the general settings.",
            },
            "settings": _SETTINGS_BODY,
        },
        ("group_id", "settings"),
        destructive=True,
    ),
    _cap(
        "zoom.get_group_registration_settings",
        "Get a group's webinar registration settings",
        "group:read:registration_settings:admin",
        {
            "group_id": _GROUP_ID,
            "type": {
                "type": "string",
                "enum": ["webinar"],
                "description": "Registration type; only webinar is supported.",
            },
        },
        ("group_id",),
    ),
    _cap(
        "zoom.update_group_registration_settings",
        "Change a group's webinar registration settings",
        "group:update:registration_settings:admin",
        {
            "group_id": _GROUP_ID,
            "type": {
                "type": "string",
                "enum": ["webinar"],
                "description": "Registration type; only webinar is supported.",
            },
            "approve_type": {
                "type": "integer",
                "enum": [0, 1],
                "description": "0 to approve registrants automatically, 1 to approve manually.",
            },
            "questions": {
                "type": "array",
                "description": "Standard registration fields, each with field_name and required.",
                "items": {"type": "object"},
            },
            "custom_questions": {
                "type": "array",
                "description": "Custom questions, each with title, type, required and answers.",
                "items": {"type": "object"},
            },
            "options": {
                "type": "object",
                "description": "Registration email and display options in the get call's shape.",
            },
        },
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_group_virtual_backgrounds",
        "Delete a group's virtual background files",
        "group:delete:virtual_background_files:admin",
        {"group_id": _GROUP_ID, "file_ids": _VB_FILE_IDS},
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_divisions",
        "List the account's divisions",
        "division:read:list_divisions:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_division",
        "Add a division to organize users and groups under the account",
        "division:write:division:admin",
        {
            "division_name": {
                "type": "string",
                "description": "Name of the new division.",
            },
            "division_description": {
                "type": "string",
                "description": "Short description of the division.",
            },
        },
        ("division_name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_division",
        "Get a division's name, description and member count",
        "division:read:division:admin",
        {"division_id": _DIVISION_ID},
        ("division_id",),
    ),
    _cap(
        "zoom.update_division",
        "Rename or describe a division",
        "division:update:division:admin",
        {
            "division_id": _DIVISION_ID,
            "division_name": {
                "type": "string",
                "description": "New name for the division.",
            },
            "division_description": {
                "type": "string",
                "description": "New description for the division.",
            },
        },
        ("division_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_division",
        "Remove a division from the account; its members stay on the account",
        "division:delete:division:admin",
        {"division_id": _DIVISION_ID},
        ("division_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_division_members",
        "List the users in a division",
        "division:read:member:admin",
        {
            "division_id": _DIVISION_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("division_id",),
    ),
    _cap(
        "zoom.assign_division_members",
        "Move users into a division",
        "division:write:member:admin",
        {"division_id": _DIVISION_ID, "users": _MEMBER_REFS},
        ("division_id", "users"),
        destructive=True,
    ),
    _cap(
        "zoom.list_contact_groups",
        "List the account's contact groups",
        "contact_group:read:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_contact_group",
        "Add a contact group and optionally its first members",
        "contact_group:write:admin",
        {
            "group_name": {
                "type": "string",
                "description": "Name of the new contact group.",
            },
            "description": {
                "type": "string",
                "description": "Short description of the contact group.",
            },
            "group_privacy": {
                "type": "integer",
                "enum": [1, 2, 3],
                "description": "1 visible to everyone, 2 visible to members only, 3 visible to admins only.",
            },
            "group_members": {
                "type": "array",
                "description": "Members, each with id (user or group ID) and type (1 user, 2 group).",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "type": {"type": "integer"},
                    },
                },
            },
        },
        ("group_name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_contact_group",
        "Get a contact group's name, privacy setting and member count",
        "contact_group:write:admin",
        {"contact_group_id": _CONTACT_GROUP_ID},
        ("contact_group_id",),
    ),
    _cap(
        "zoom.update_contact_group",
        "Rename or change the privacy of a contact group",
        "contact_group:write:admin",
        {
            "contact_group_id": _CONTACT_GROUP_ID,
            "name": {
                "type": "string",
                "description": "New name for the contact group.",
            },
            "description": {
                "type": "string",
                "description": "New description for the contact group.",
            },
            "privacy": {
                "type": "integer",
                "enum": [1, 2, 3],
                "description": "1 visible to everyone, 2 visible to members only, 3 visible to admins only.",
            },
        },
        ("contact_group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_contact_group",
        "Remove a contact group; its members stay on the account",
        "contact_group:write:admin",
        {"contact_group_id": _CONTACT_GROUP_ID},
        ("contact_group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_contact_group_members",
        "List the users and groups that belong to a contact group",
        "contact_group:read:admin",
        {
            "contact_group_id": _CONTACT_GROUP_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("contact_group_id",),
    ),
    _cap(
        "zoom.add_contact_group_members",
        "Put users or groups into a contact group",
        "contact_group:write:admin",
        {
            "contact_group_id": _CONTACT_GROUP_ID,
            "group_members": {
                "type": "array",
                "description": "Members, each with id (user or group ID) and type (1 user, 2 group).",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "type": {"type": "integer"},
                    },
                },
            },
        },
        ("contact_group_id", "group_members"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_contact_group_members",
        "Take users or groups out of a contact group",
        "contact_group:write:admin",
        {
            "contact_group_id": _CONTACT_GROUP_ID,
            "member_ids": {
                "type": "string",
                "description": "Comma separated member IDs from list_contact_group_members.",
            },
        },
        ("contact_group_id", "member_ids"),
        destructive=True,
    ),
]

_REQUIRED_FROM_DATE = {
    "type": "string",
    "description": "Start of the date range (YYYY-MM-DD).",
}
_REQUIRED_TO_DATE = {
    "type": "string",
    "description": "End of the date range (YYYY-MM-DD).",
}

REPORT_CAPABILITIES = [
    _cap(
        "zoom.get_daily_usage_report",
        "Get daily new users, meetings, participants and minutes",
        "report:read:admin",
        {
            "year": {
                "type": "integer",
                "description": "Report year, for example 2026.",
            },
            "month": {
                "type": "integer",
                "description": "Report month, 1 to 12.",
                "minimum": 1,
                "maximum": 12,
            },
            "group_id": _GROUP_FILTER,
        },
    ),
    _cap(
        "zoom.get_active_hosts_report",
        "Report active or inactive hosts in a date range",
        "report:read:list_users:admin",
        {
            "type": {
                "type": "string",
                "enum": ["active", "inactive"],
                "description": "active for hosts who held meetings, inactive for those who did not.",
            },
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "group_id": _GROUP_FILTER,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.list_user_meeting_reports",
        "Report the meetings a user hosted or joined",
        "report:read:user:admin",
        {
            "user_id": _USER_ID,
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "type": {
                "type": "string",
                "enum": ["past", "pastOne", "pastJoined"],
                "description": "past for hosted, pastOne for single occurrences, pastJoined for joined.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_meeting_report",
        "Get the usage report for an ended meeting",
        "report:read:meeting:admin",
        {"meeting_id": _PAST_MEETING_ID},
        ("meeting_id",),
    ),
    _cap(
        "zoom.list_meeting_report_participants",
        "List participants and join times from an ended meeting report",
        "report:read:list_meeting_participants:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_fields": {
                "type": "string",
                "enum": ["registrant_id"],
                "description": "Set to registrant_id to add each participant's registrant ID.",
            },
        },
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_meeting_poll_report",
        "Get the poll answers report for an ended meeting",
        "report:read:list_meeting_polls:admin",
        {"meeting_id": _PAST_MEETING_ID},
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_meeting_qa_report",
        "Get the Q&A report for an ended meeting",
        "report:read:meeting_qna:admin",
        {"meeting_id": _PAST_MEETING_ID},
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_meeting_survey_report",
        "Get the survey answers report for an ended meeting",
        "report:read:meeting_survey:admin",
        {"meeting_id": _PAST_MEETING_ID},
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_webinar_report",
        "Get the usage report for an ended webinar",
        "report:read:webinar:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        ("webinar_id",),
    ),
    _cap(
        "zoom.list_webinar_report_participants",
        "List participants and join times from an ended webinar report",
        "report:read:list_webinar_participants:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_fields": {
                "type": "string",
                "enum": ["registrant_id"],
                "description": "Set to registrant_id to add each participant's registrant ID.",
            },
        },
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_webinar_poll_report",
        "Get the poll answers report for an ended webinar",
        "report:read:list_webinar_polls:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_webinar_qa_report",
        "Get the Q&A report for an ended webinar",
        "report:read:webinar_qna:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_webinar_survey_report",
        "Get the survey answers report for an ended webinar",
        "report:read:webinar_survey:admin",
        {"webinar_id": _PAST_WEBINAR_ID},
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_telephone_report",
        "Report toll, toll free and call out audio usage",
        "report:read:telephone:admin",
        {
            "type": {
                "type": "string",
                "enum": ["1", "2", "3"],
                "description": "1 for toll free and call out, 2 for toll, 3 for SIP connected audio.",
            },
            "query_date_type": {
                "type": "string",
                "enum": [
                    "start_time",
                    "end_time",
                    "meeting_start_time",
                    "meeting_end_time",
                ],
                "description": "Which timestamp the date range filters on.",
            },
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_cloud_recording_report",
        "Report daily cloud recording storage usage",
        "report:read:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "group_id": _GROUP_FILTER,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_operation_logs_report",
        "Report admin operations performed in the account",
        "report:read:operation_logs:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "category_type": {
                "type": "string",
                "enum": [
                    "all",
                    "user",
                    "user_settings",
                    "account",
                    "billing",
                    "im",
                    "recording",
                    "phone_contacts",
                    "webinar",
                    "sub_account",
                    "role",
                    "zoom_rooms",
                ],
                "description": "Only include operations in this category.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_sign_in_activity_report",
        "Report user sign in and sign out activity",
        "report:read:user_activities:admin",
        {
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.get_billing_report",
        "Get the account's billing reports",
        "report:read:billing:admin",
        {},
    ),
    _cap(
        "zoom.get_billing_invoices_report",
        "Get the invoices for one billing period",
        "report:read:billing_invoice:admin",
        {
            "billing_id": {
                "type": "string",
                "description": "Billing report ID from get_billing_report.",
            }
        },
        ("billing_id",),
    ),
    _cap(
        "zoom.get_upcoming_events_report",
        "Report meetings and webinars scheduled in a date range",
        "report:read:upcoming_meetings_webinars:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "type": {
                "type": "string",
                "enum": ["meeting", "webinar", "all"],
                "description": "Which events to include.",
            },
            "group_id": _GROUP_FILTER,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_history_meetings_report",
        "Report past meetings and webinars with feature usage",
        "report:read:list_history_meetings:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "date_type": {
                "type": "string",
                "enum": ["start_time", "end_time"],
                "description": "Which timestamp the date range filters on.",
            },
            "meeting_type": {
                "type": "string",
                "enum": ["meeting", "webinar", "all"],
                "description": "Which sessions to include.",
            },
            "report_type": {
                "type": "string",
                "enum": ["all", "poll", "survey", "qa", "resource", "reaction"],
                "description": "Only include sessions with this kind of report.",
            },
            "search_key": {
                "type": "string",
                "description": "Topic or meeting ID to search for.",
            },
            "group_id": _GROUP_FILTER,
            "meeting_feature": {
                "type": "string",
                "description": "Only include sessions that used this feature, for example poll.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_meeting_activities_report",
        "Report meeting activity such as joins and chats",
        "report:read:meeting_activity_log:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "activity_type": {
                "type": "string",
                "enum": [
                    "All Activities",
                    "Meeting Created",
                    "Meeting Started",
                    "User Join",
                    "User Left",
                    "Remote Control",
                    "In-Meeting Chat",
                    "Meeting Ended",
                ],
                "description": "Kind of activity to include.",
            },
            "meeting_number": {
                "type": "string",
                "description": "Only include this meeting ID, from list_meetings.",
            },
            "search_key": {
                "type": "string",
                "description": "User name or email to search for.",
            },
        },
        ("from_date", "to_date", "activity_type"),
    ),
    _cap(
        "zoom.get_disclaimer_report",
        "Report users who accepted or declined disclaimers",
        "report:read:disclaimer:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "search_value": {
                "type": "string",
                "description": "User name or email to search for.",
            },
            "disclaimer_type": {
                "type": "string",
                "description": "Disclaimer kind such as login, recording or all.",
            },
            "group_id": _GROUP_FILTER,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_remote_support_report",
        "Report remote support sessions",
        "report:read:remote_support:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("from_date", "to_date"),
    ),
]

_DASHBOARD_TYPE = {
    "type": "string",
    "enum": ["past", "pastOne", "live"],
    "description": "past for ended meetings, pastOne for single ones, live for in progress.",
}
_DASHBOARD_QOS_TYPE = {
    "type": "string",
    "enum": ["past", "live"],
    "description": "past for ended sessions or live for sessions in progress.",
}
_QOS_PAGE_SIZE = {
    "type": "integer",
    "description": "Number of participants per page (1 to 10).",
    "minimum": 1,
    "maximum": 10,
    "default": 1,
}
_DEPT = {"type": "string", "description": "Only include users in this department name."}
_RANGE_TYPE = {
    "type": "string",
    "enum": ["daily", "weekly", "monthly"],
    "description": "Granularity of the KPI comparison window.",
}

DASHBOARD_CAPABILITIES = [
    _cap(
        "zoom.list_dashboard_meetings",
        "List live or past meetings with quality metrics",
        "dashboard:read:list_meetings:admin",
        {
            "type": _DASHBOARD_TYPE,
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "group_id": _GROUP_FILTER,
            "group_include_participant": {
                "type": "boolean",
                "description": "Include participants from the group even when the host is not in it.",
            },
            "include_fields": {
                "type": "string",
                "enum": ["tracking_fields"],
                "description": "Set to tracking_fields to add tracking fields.",
            },
            "query_date_type": {
                "type": "string",
                "enum": ["start_time", "end_time"],
                "description": "Which timestamp the date range filters on.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.list_dashboard_webinars",
        "List live or past webinars with quality metrics",
        "dashboard:read:list_webinars:admin",
        {
            "type": _DASHBOARD_QOS_TYPE,
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "group_id": _GROUP_FILTER,
            "group_include_participant": {
                "type": "boolean",
                "description": "Include participants from the group even when the host is not in it.",
            },
            "query_date_type": {
                "type": "string",
                "enum": ["start_time", "end_time"],
                "description": "Which timestamp the date range filters on.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_dashboard_meeting",
        "Get dashboard metrics for one meeting",
        "dashboard:read:meeting:admin",
        {"meeting_id": _PAST_MEETING_ID, "type": _DASHBOARD_TYPE},
        ("meeting_id",),
    ),
    _cap(
        "zoom.list_dashboard_meeting_participants",
        "List a meeting's participants with device and network details",
        "dashboard:read:list_meeting_participants:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "type": _DASHBOARD_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_fields": {
                "type": "string",
                "enum": ["registrant_id"],
                "description": "Set to registrant_id to add each participant's registrant ID.",
            },
        },
        ("meeting_id",),
    ),
    _cap(
        "zoom.list_dashboard_meeting_participants_qos",
        "List quality of service data for a meeting's participants",
        "dashboard:read:list_meeting_participants_qos:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "type": _DASHBOARD_QOS_TYPE,
            "page_size": _QOS_PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_dashboard_meeting_participant_qos",
        "Get quality of service data for one meeting participant",
        "dashboard:read:meeting_participant_qos:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "participant_id": {
                "type": "string",
                "description": "Participant ID from list_dashboard_meeting_participants.",
                "x-enum-from": "zoom.list_dashboard_meeting_participants",
            },
            "type": _DASHBOARD_QOS_TYPE,
        },
        ("meeting_id", "participant_id"),
    ),
    _cap(
        "zoom.get_dashboard_meeting_feedback",
        "Get participants' post meeting thumbs up or down feedback",
        "dashboard:read:post_meeting_feedback:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "type": _DASHBOARD_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_dashboard_meeting_sharing",
        "Get screen sharing and recording details for a meeting's participants",
        "dashboard:read:meeting_sharing:admin",
        {
            "meeting_id": _PAST_MEETING_ID,
            "type": _DASHBOARD_QOS_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("meeting_id",),
    ),
    _cap(
        "zoom.get_dashboard_webinar",
        "Get dashboard metrics for one webinar",
        "dashboard:read:webinar:admin",
        {"webinar_id": _PAST_WEBINAR_ID, "type": _DASHBOARD_QOS_TYPE},
        ("webinar_id",),
    ),
    _cap(
        "zoom.list_dashboard_webinar_participants",
        "List a webinar's participants with device and network details",
        "dashboard:read:list_webinar_participants:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "type": _DASHBOARD_QOS_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_fields": {
                "type": "string",
                "enum": ["registrant_id"],
                "description": "Set to registrant_id to add each participant's registrant ID.",
            },
        },
        ("webinar_id",),
    ),
    _cap(
        "zoom.list_dashboard_webinar_participants_qos",
        "List quality of service data for a webinar's participants",
        "dashboard:read:list_webinar_participants_qos:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "type": _DASHBOARD_QOS_TYPE,
            "page_size": _QOS_PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_dashboard_webinar_participant_qos",
        "Get quality of service data for one webinar participant",
        "dashboard:read:webinar_participant_qos:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "participant_id": {
                "type": "string",
                "description": "Participant ID from list_dashboard_webinar_participants.",
                "x-enum-from": "zoom.list_dashboard_webinar_participants",
            },
            "type": _DASHBOARD_QOS_TYPE,
        },
        ("webinar_id", "participant_id"),
    ),
    _cap(
        "zoom.get_dashboard_webinar_feedback",
        "Get participants' post webinar thumbs up or down feedback",
        "dashboard:read:post_webinar_feedback:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "type": _DASHBOARD_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("webinar_id",),
    ),
    _cap(
        "zoom.get_dashboard_webinar_sharing",
        "Get screen sharing and recording details for a webinar's participants",
        "dashboard:read:webinar_sharing:admin",
        {
            "webinar_id": _PAST_WEBINAR_ID,
            "type": _DASHBOARD_QOS_TYPE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("webinar_id",),
    ),
    _cap(
        "zoom.list_dashboard_zoom_rooms",
        "List Zoom Rooms with their status and health",
        "dashboard:read:list_zoomrooms:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.get_dashboard_zoom_room",
        "Get a Zoom Room's details and meetings in a date range",
        "dashboard:read:zoomroom:admin",
        {
            "zoom_room_id": {
                "type": "string",
                "description": "Zoom Room ID from list_dashboard_zoom_rooms.",
                "x-enum-from": "zoom.list_dashboard_zoom_rooms",
            },
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("zoom_room_id", "from_date", "to_date"),
    ),
    _cap(
        "zoom.get_top_zoom_room_issues",
        "Get the top 25 issues across Zoom Rooms",
        "dashboard:read:issues_zoomroom:admin",
        {"from_date": _REQUIRED_FROM_DATE, "to_date": _REQUIRED_TO_DATE},
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.list_top_zoom_rooms_with_issues",
        "Get the 25 Zoom Rooms with the most issues",
        "dashboard:read:list_zoomrooms:admin",
        {"from_date": _REQUIRED_FROM_DATE, "to_date": _REQUIRED_TO_DATE},
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_zoom_room_issues",
        "List the issues one Zoom Room had in a date range",
        "dashboard:read:issues_zoomroom:admin",
        {
            "zoom_room_id": {
                "type": "string",
                "description": "Zoom Room ID from list_dashboard_zoom_rooms.",
                "x-enum-from": "zoom.list_dashboard_zoom_rooms",
            },
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("zoom_room_id", "from_date", "to_date"),
    ),
    _cap(
        "zoom.get_crc_port_usage",
        "Get hourly Cloud Room Connector port usage",
        "dashboard:read:crc_port_usage:admin",
        {"from_date": _REQUIRED_FROM_DATE, "to_date": _REQUIRED_TO_DATE},
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_chat_metrics",
        "Get Team Chat usage metrics per user",
        "dashboard:read:chat:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.list_client_feedback",
        "List the feedback reasons participants gave after meetings",
        "dashboard:read:list_meetings_feedback:admin",
        {"from_date": _REQUIRED_FROM_DATE, "to_date": _REQUIRED_TO_DATE},
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_client_feedback_details",
        "List the participants who gave one feedback reason",
        "dashboard:read:meeting_feedback:admin",
        {
            "feedback_id": {
                "type": "string",
                "description": "Feedback ID from list_client_feedback.",
                "x-enum-from": "zoom.list_client_feedback",
            },
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("feedback_id",),
    ),
    _cap(
        "zoom.list_client_satisfaction",
        "List daily meeting satisfaction survey results",
        "dashboard:read:meeting_survey:admin",
        {"from_date": _FROM_DATE, "to_date": _TO_DATE},
    ),
    _cap(
        "zoom.list_client_versions",
        "List the Zoom client versions in use in the account",
        "dashboard:read:client_versions:admin",
        {},
    ),
    _cap(
        "zoom.get_meeting_quality_scores",
        "Get meeting or participant quality score distribution",
        "dashboard:read:meeting_quality_score:admin",
        {
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "type": {
                "type": "string",
                "enum": ["meeting", "participants"],
                "description": "Score meetings or individual participants.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_ai_adoption",
        "Get AI Companion adoption summaries",
        "dashboard:read:ai_adoption:admin",
        {},
    ),
    _cap(
        "zoom.get_ai_kpis",
        "Get AI Companion usage KPIs",
        "dashboard:read:ai_kpi:admin",
        {"group_id": _GROUP_FILTER, "dept": _DEPT, "range_type": _RANGE_TYPE},
    ),
    _cap(
        "zoom.get_ai_usage_details",
        "List AI Companion usage per user",
        "dashboard:read:ai_usage_details:admin",
        {
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "group_id": _GROUP_FILTER,
            "dept": _DEPT,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "order_by": {
                "type": "string",
                "description": "Metric to sort by, for example ai_in_meetings.",
            },
        },
    ),
    _cap(
        "zoom.get_ai_usage_trend",
        "Get the AI Companion usage trend over time",
        "dashboard:read:ai_usage_trend:admin",
        {
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "group_id": _GROUP_FILTER,
            "dept": _DEPT,
            "feature": {
                "type": "string",
                "description": "Only include this AI Companion feature.",
            },
        },
    ),
    _cap(
        "zoom.get_ai_companion_roi_kpis",
        "Get estimated time saved by AI Companion",
        "dashboard:read:aic_roi_kpi:admin",
        {
            "group_id": _GROUP_FILTER,
            "dept": _DEPT,
            "range_type": _RANGE_TYPE,
            "host_saving_factor": {
                "type": "number",
                "description": "Minutes a host saves per summary, used in the estimate.",
            },
            "participant_saving_factor": {
                "type": "number",
                "description": "Minutes a participant saves per summary viewed.",
            },
            "benefiting_meetings_percent": {
                "type": "number",
                "description": "Percent of meetings assumed to benefit from summaries.",
            },
        },
    ),
    _cap(
        "zoom.get_ai_companion_summary_usage",
        "List meeting summary usage behind the ROI estimate",
        "dashboard:read:aic_roi_meeting_summary_usage:admin",
        {
            "group_id": _GROUP_FILTER,
            "dept": _DEPT,
            "host_saving_factor": {
                "type": "number",
                "description": "Minutes a host saves per summary, used in the estimate.",
            },
            "participant_saving_factor": {
                "type": "number",
                "description": "Minutes a participant saves per summary viewed.",
            },
            "benefiting_meetings_percent": {
                "type": "number",
                "description": "Percent of meetings assumed to benefit from summaries.",
            },
            "from_date": _REQUIRED_FROM_DATE,
            "to_date": _REQUIRED_TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("from_date", "to_date"),
    ),
]

_ROLE_ID = {
    "type": "string",
    "description": "Role ID from list_roles.",
    "x-enum-from": "zoom.list_roles",
}
_SSO_CONFIG_ID = {
    "type": "string",
    "description": "SSO configuration ID from list_sso_configurations.",
    "x-enum-from": "zoom.list_sso_configurations",
}
_IB_POLICY_ID = {
    "type": "string",
    "description": "Policy ID from list_information_barrier_policies.",
    "x-enum-from": "zoom.list_information_barrier_policies",
}
_SURVEY_ID = {
    "type": "string",
    "description": "Survey ID from list_managed_surveys.",
    "x-enum-from": "zoom.list_managed_surveys",
}

ACCOUNT_CAPABILITIES = [
    _cap(
        "zoom.get_account_settings",
        "Get the account's meeting, recording, and feature settings",
        "account:read:settings:admin",
        {
            "option": {
                "type": "string",
                "enum": [
                    "meeting_authentication",
                    "recording_authentication",
                    "security",
                    "meeting_security",
                ],
                "description": "Settings group to target instead of the general settings.",
            },
            "custom_query_fields": {
                "type": "string",
                "description": "Comma separated setting names to return, for example host_video.",
            },
        },
    ),
    _cap(
        "zoom.update_account_settings",
        "Change the account's meeting, recording, or feature settings",
        "account:update:settings:admin",
        {
            "option": {
                "type": "string",
                "enum": [
                    "meeting_authentication",
                    "recording_authentication",
                    "security",
                    "meeting_security",
                ],
                "description": "Settings group to target instead of the general settings.",
            },
            "settings": _SETTINGS_BODY,
        },
        ("settings",),
        destructive=True,
    ),
    _cap(
        "zoom.update_account_lock_settings",
        "Lock or unlock settings for every user in the account",
        "account:update:lock_settings:admin",
        {
            "settings": {
                "type": "object",
                "description": "Lock flags grouped like get_account_settings, for example recording.",
            }
        },
        ("settings",),
        destructive=True,
    ),
    _cap(
        "zoom.update_account_owner",
        "Transfer account ownership to another user",
        "account:update:owner:admin",
        {
            "email": {
                "type": "string",
                "description": "Email of the new owner, an existing user from list_users.",
            }
        },
        ("email",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_account_virtual_backgrounds",
        "Delete account level virtual background files",
        "account:delete:virtual_background_files:admin",
        {"file_ids": _VB_FILE_IDS},
        destructive=True,
    ),
    _cap(
        "zoom.list_roles",
        "List the account's admin roles",
        "role:read:list_roles:admin",
        {
            "type": {
                "type": "string",
                "enum": ["common", "iq"],
                "description": "common for standard roles, iq for Revenue Accelerator roles.",
            }
        },
    ),
    _cap(
        "zoom.create_role",
        "Create an admin role",
        "role:write:role:admin",
        {
            "name": {"type": "string", "description": "Name of the new role."},
            "description": {
                "type": "string",
                "description": "Short description of the role.",
            },
            "privileges": {
                "type": "array",
                "description": "Privilege names such as User:Read, from get_role on an existing role.",
                "items": {"type": "string"},
            },
            "type": {"type": "string", "description": "Role type, common by default."},
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_role",
        "Get a role and its privileges",
        "role:read:role:admin",
        {"role_id": _ROLE_ID},
        ("role_id",),
    ),
    _cap(
        "zoom.update_role",
        "Change a role's name, description, or privileges",
        "role:update:role:admin",
        {
            "role_id": _ROLE_ID,
            "name": {"type": "string", "description": "New name for the role."},
            "description": {"type": "string", "description": "New description."},
            "privileges": {
                "type": "array",
                "description": "Privilege names such as User:Read, from get_role on an existing role.",
                "items": {"type": "string"},
            },
            "sub_account_privileges": {
                "type": "object",
                "description": "Sub account privilege settings in get_role's shape.",
            },
        },
        ("role_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_role",
        "Delete an admin role",
        "role:delete:role:admin",
        {"role_id": _ROLE_ID},
        ("role_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_role_members",
        "List the users assigned to a role",
        "role:read:list_members:admin",
        {
            "role_id": _ROLE_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("role_id",),
    ),
    _cap(
        "zoom.assign_role_members",
        "Assign a role to users",
        "role:write:member:admin",
        {"role_id": _ROLE_ID, "members": _MEMBER_REFS},
        ("role_id", "members"),
        destructive=True,
    ),
    _cap(
        "zoom.unassign_role_member",
        "Remove a role from a user",
        "role:delete:member:admin",
        {
            "role_id": _ROLE_ID,
            "member_id": {
                "type": "string",
                "description": "Member user ID from list_role_members.",
                "x-enum-from": "zoom.list_role_members",
            },
        },
        ("role_id", "member_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_sso_capabilities",
        "Get which SSO features the account supports",
        "sso:read:capabilities:admin",
        {},
    ),
    _cap(
        "zoom.list_sso_configurations",
        "List the account's SSO configurations",
        "sso:read:config:admin",
        {
            "config_type": {
                "type": "string",
                "description": "Only include this configuration type, for example saml.",
            },
            "status": {
                "type": "string",
                "enum": ["enabled", "disabled"],
                "description": "Only include configurations with this status.",
            },
        },
    ),
    _cap(
        "zoom.create_sso_configuration",
        "Create a SAML SSO configuration",
        "sso:write:config:admin",
        {
            "config_type": {
                "type": "string",
                "enum": ["saml"],
                "description": "Configuration protocol; only saml is supported.",
            },
            "saml": {
                "type": "object",
                "description": "SAML settings: IdP entity ID, sign in URL, certificates and bindings.",
            },
            "title": {
                "type": "string",
                "description": "Display title of the configuration.",
            },
            "description": {
                "type": "string",
                "description": "Short description of the configuration.",
            },
            "save_response_log_enabled": {
                "type": "boolean",
                "description": "Keep SAML response logs for troubleshooting.",
            },
            "security": {
                "type": "object",
                "description": "Signature and encryption options in get_sso_configuration's shape.",
            },
            "visibility": {
                "type": "object",
                "description": "Which sign in pages show this configuration.",
            },
        },
        ("config_type", "saml"),
        destructive=True,
    ),
    _cap(
        "zoom.get_sso_configuration",
        "Get an SSO identity provider's sign in URL, issuer and settings",
        "sso:read:config:admin",
        {"config_id": _SSO_CONFIG_ID},
        ("config_id",),
    ),
    _cap(
        "zoom.update_sso_configuration",
        "Change an SSO configuration",
        "sso:update:config:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "config_type": {
                "type": "string",
                "enum": ["saml"],
                "description": "Configuration protocol; only saml is supported.",
            },
            "saml": {
                "type": "object",
                "description": "SAML settings: IdP entity ID, sign in URL, certificates and bindings.",
            },
            "title": {
                "type": "string",
                "description": "Display title of the configuration.",
            },
            "description": {
                "type": "string",
                "description": "Short description of the configuration.",
            },
            "save_response_log_enabled": {
                "type": "boolean",
                "description": "Keep SAML response logs for troubleshooting.",
            },
            "security": {
                "type": "object",
                "description": "Signature and encryption options in get_sso_configuration's shape.",
            },
            "visibility": {
                "type": "object",
                "description": "Which sign in pages show this configuration.",
            },
        },
        ("config_id", "saml"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_sso_configuration",
        "Remove an SSO identity provider; its users can no longer sign in with it",
        "sso:delete:config:admin",
        {"config_id": _SSO_CONFIG_ID},
        ("config_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_sso_configuration_status",
        "Enable or disable an SSO configuration",
        "sso:update:config_status:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "status": {
                "type": "string",
                "enum": ["enabled", "disabled"],
                "description": "New status for the configuration.",
            },
        },
        ("config_id", "status"),
        destructive=True,
    ),
    _cap(
        "zoom.list_sso_certificates",
        "List the service provider certificates of an SSO configuration",
        "sso:read:certificate:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "type": {
                "type": "string",
                "enum": ["ca_signed", "self_signed"],
                "description": "Only include this certificate type.",
            },
        },
        ("config_id",),
    ),
    _cap(
        "zoom.create_sso_certificate",
        "Create a self signed service provider certificate",
        "sso:write:certificate:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "name": {"type": "string", "description": "Name of the certificate."},
            "key_size": {
                "type": "integer",
                "enum": [2048, 3072, 4096],
                "description": "RSA key size in bits.",
            },
            "valid_years": {
                "type": "integer",
                "description": "Years the certificate stays valid.",
                "minimum": 1,
            },
        },
        ("config_id", "name"),
        destructive=True,
    ),
    _cap(
        "zoom.update_sso_certificate",
        "Rename a service provider certificate",
        "sso:update:certificate:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "certificate_id": {
                "type": "string",
                "description": "Certificate ID from list_sso_certificates.",
                "x-enum-from": "zoom.list_sso_certificates",
            },
            "name": {"type": "string", "description": "New name for the certificate."},
        },
        ("config_id", "certificate_id", "name"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_sso_certificate",
        "Delete a service provider certificate",
        "sso:delete:certificate:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "certificate_id": {
                "type": "string",
                "description": "Certificate ID from list_sso_certificates.",
                "x-enum-from": "zoom.list_sso_certificates",
            },
        },
        ("config_id", "certificate_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_sso_mapping",
        "Get how SAML attributes map to Zoom user fields",
        "sso:read:mapping:admin",
        {"config_id": _SSO_CONFIG_ID},
        ("config_id",),
    ),
    _cap(
        "zoom.update_sso_mapping",
        "Change how SAML attributes map to Zoom user fields",
        "sso:update:mapping:admin",
        {
            "config_id": _SSO_CONFIG_ID,
            "basic": {
                "type": "object",
                "description": "Basic attribute mappings in get_sso_mapping's shape.",
            },
            "default_license": {
                "type": "object",
                "description": "Default license settings in get_sso_mapping's shape.",
            },
        },
        ("config_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_sso_login_logs",
        "List SSO sign in attempts",
        "sso:read:list_login_logs:admin",
        {
            "query_start_time": {
                "type": "string",
                "description": "Start of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "query_end_time": {
                "type": "string",
                "description": "End of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "login_status": {
                "type": "string",
                "enum": ["all", "success", "failure"],
                "description": "Only include attempts with this outcome.",
            },
            "error_code": {
                "type": "integer",
                "description": "Only include attempts that failed with this error code.",
            },
            "config_id": _SSO_CONFIG_ID,
            "email": {
                "type": "string",
                "description": "Only include attempts by this email.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.get_sso_login_log",
        "Get the details of one SSO sign in attempt",
        "sso:read:login_log:admin",
        {
            "tracking_id": {
                "type": "string",
                "description": "Tracking ID from list_sso_login_logs.",
                "x-enum-from": "zoom.list_sso_login_logs",
            }
        },
        ("tracking_id",),
    ),
    _cap(
        "zoom.get_sso_settings",
        "Get when SSO users are provisioned",
        "sso:read:settings:admin",
        {},
    ),
    _cap(
        "zoom.update_sso_settings",
        "Change when SSO users are provisioned",
        "sso:update:settings:admin",
        {
            "user_provisioning": {
                "type": "string",
                "enum": ["at_sign_in", "prior_to_sign_in"],
                "description": "Create users at first sign in or before they sign in.",
            }
        },
        ("user_provisioning",),
        destructive=True,
    ),
    _cap(
        "zoom.get_sso_status",
        "Check whether SSO is enabled for the account",
        "sso:read:status:admin",
        {},
    ),
    _cap(
        "zoom.update_sso_status",
        "Enable or disable SSO for the account",
        "sso:update:status:admin",
        {
            "sso_enabled": {
                "type": "boolean",
                "description": "True to enable SSO, false to disable it.",
            }
        },
        ("sso_enabled",),
        destructive=True,
    ),
    _cap(
        "zoom.list_information_barrier_policies",
        "List the account's information barrier policies",
        "information_barrier:read:list_policies:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_information_barrier_policy",
        "Create an information barrier between two groups",
        "information_barrier:write:policy:admin",
        {
            "policy_id": {
                "type": "string",
                "description": "Unique ID to give the new policy.",
            },
            "policy_name": {"type": "string", "description": "Name of the policy."},
            "assigned_group_id": {
                "type": "string",
                "description": "Group the policy applies to, from list_groups.",
                "x-enum-from": "zoom.list_groups",
            },
            "to_group_id": {
                "type": "string",
                "description": "Group the assigned group is restricted from, from list_groups.",
                "x-enum-from": "zoom.list_groups",
            },
            "type": {
                "type": "integer",
                "enum": [0, 1, 2, 3],
                "description": "0 blocks both ways, 1 one way, 2 and 3 are partial restrictions.",
            },
            "status": {
                "type": "integer",
                "enum": [0, 1],
                "description": "1 to activate the policy, 0 to keep it inactive.",
            },
            "settings": {
                "type": "object",
                "description": "Restricted features such as chat, meeting and phone, as true or false flags.",
            },
        },
        (
            "policy_id",
            "policy_name",
            "assigned_group_id",
            "to_group_id",
            "type",
            "status",
            "settings",
        ),
        destructive=True,
    ),
    _cap(
        "zoom.get_information_barrier_policy",
        "Get which users or groups an information barrier keeps apart and how",
        "information_barrier:read:policy:admin",
        {"policy_id": _IB_POLICY_ID},
        ("policy_id",),
    ),
    _cap(
        "zoom.update_information_barrier_policy",
        "Replace an information barrier policy",
        "information_barrier:update:policy:admin",
        {
            "policy_id": _IB_POLICY_ID,
            "policy_name": {"type": "string", "description": "Name of the policy."},
            "assigned_group_id": {
                "type": "string",
                "description": "Group the policy applies to, from list_groups.",
                "x-enum-from": "zoom.list_groups",
            },
            "to_group_id": {
                "type": "string",
                "description": "Group the assigned group is restricted from, from list_groups.",
                "x-enum-from": "zoom.list_groups",
            },
            "type": {
                "type": "integer",
                "enum": [0, 1, 2, 3],
                "description": "0 blocks both ways, 1 one way, 2 and 3 are partial restrictions.",
            },
            "status": {
                "type": "integer",
                "enum": [0, 1],
                "description": "1 to activate the policy, 0 to keep it inactive.",
            },
            "settings": {
                "type": "object",
                "description": "Restricted features such as chat, meeting and phone, as true or false flags.",
            },
        },
        (
            "policy_id",
            "policy_name",
            "assigned_group_id",
            "to_group_id",
            "type",
            "status",
            "settings",
        ),
        destructive=True,
    ),
    _cap(
        "zoom.delete_information_barrier_policy",
        "Remove an information barrier so the groups it split can talk again",
        "information_barrier:delete:policy:admin",
        {"policy_id": _IB_POLICY_ID},
        ("policy_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_data_requests",
        "List past data export requests",
        "data_request:read:history:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_data_request",
        "Request an export of users' data for a date range",
        "data_request:write:request:admin",
        {
            "emails": {
                "type": "array",
                "description": "Emails of the users whose data to export, from list_users.",
                "items": {"type": "string"},
            },
            "start_date": {
                "type": "string",
                "description": "Start of the data range (YYYY-MM-DD).",
            },
            "end_date": {
                "type": "string",
                "description": "End of the data range (YYYY-MM-DD).",
            },
        },
        ("emails", "start_date", "end_date"),
        destructive=True,
    ),
    _cap(
        "zoom.list_data_request_files",
        "List the downloadable files of a data export request",
        "data_request:read:download:admin",
        {
            "request_id": {
                "type": "string",
                "description": "Data request ID from list_data_requests.",
                "x-enum-from": "zoom.list_data_requests",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("request_id",),
    ),
    _cap(
        "zoom.get_data_request_file_url",
        "Get a download link for one data export file",
        "data_request:read:download:admin",
        {
            "file_id": {
                "type": "string",
                "description": "File ID from list_data_request_files.",
                "x-enum-from": "zoom.list_data_request_files",
            }
        },
        ("file_id",),
    ),
    _cap(
        "zoom.cancel_data_request",
        "Cancel a pending data request",
        "data_request:delete:request:admin",
        {
            "request_id": {
                "type": "string",
                "description": "Data request ID from list_data_requests.",
                "x-enum-from": "zoom.list_data_requests",
            }
        },
        ("request_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_managed_surveys",
        "List the account's managed surveys",
        "survey_management:read:list_surveys:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.get_managed_survey",
        "Get a managed survey and its questions",
        "survey_management:read:survey:admin",
        {"survey_id": _SURVEY_ID},
        ("survey_id",),
    ),
    _cap(
        "zoom.list_managed_survey_instances",
        "List the places a managed survey was sent",
        "survey_management:read:list_survey_instances:admin",
        {
            "survey_id": _SURVEY_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "instance_id": {
                "type": "string",
                "description": "Only include this survey instance ID.",
            },
        },
        ("survey_id",),
    ),
    _cap(
        "zoom.list_managed_survey_answers",
        "List the answers submitted to a managed survey",
        "survey_management:read:list_survey_answers:admin",
        {
            "survey_id": _SURVEY_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "instance_id": {
                "type": "string",
                "description": "Only include answers to this instance, from list_managed_survey_instances.",
            },
            "submit_time_start": {
                "type": "string",
                "description": "Earliest submit time, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "submit_time_end": {
                "type": "string",
                "description": "Latest submit time, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
        },
        ("survey_id",),
    ),
    _cap(
        "zoom.list_channel_survey_instances",
        "List the surveys sent to a Team Chat channel",
        "survey_management:read:list_survey_instances:admin",
        {
            "channel_id": {
                "type": "string",
                "description": "Team Chat channel ID from the Zoom chat client or chat API.",
            },
            "from_date": _FROM_DATE,
            "to_date": _TO_DATE,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "survey_id": _SURVEY_ID,
        },
        ("channel_id",),
    ),
]

_TRACKING_FIELD_ID = {
    "type": "string",
    "description": "Tracking field ID from list_tracking_fields.",
    "x-enum-from": "zoom.list_tracking_fields",
}
_LIVE_MESSAGE_ID = {
    "type": "string",
    "description": "Chat message ID from the chat_message_sent webhook event.",
}

MEETING_ADMIN_CAPABILITIES = [
    _cap(
        "zoom.list_archived_files",
        "List archived meeting and webinar files",
        "archiving:read:list_archived_files:admin",
        {
            "from_date": {
                "type": "string",
                "description": "Start of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "to_date": {
                "type": "string",
                "description": "End of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "query_date_type": {
                "type": "string",
                "enum": ["meeting_start_time", "archive_complete_time"],
                "description": "Which timestamp the time range filters on.",
            },
            "group_id": _GROUP_FILTER,
            "group_ids": {
                "type": "string",
                "description": "Comma separated group IDs from list_groups to filter on.",
            },
            "file_type": {
                "type": "string",
                "enum": [
                    "MP4",
                    "M4A",
                    "CHAT",
                    "CC",
                    "CHAT_MESSAGE",
                    "TRANSCRIPT",
                    "SUB_GROUP_MEMBER_LOG",
                    "AIC_COVERSATION",
                    "POLL",
                    "QA",
                ],
                "description": "Only include archives of this file type.",
            },
        },
    ),
    _cap(
        "zoom.list_archive_download_audit",
        "List who downloaded archived files and when",
        "recording:read:admin",
        {
            "from_date": {
                "type": "string",
                "description": "Start of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "to_date": {
                "type": "string",
                "description": "End of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.get_archived_file_statistics",
        "Count archived files by type and status",
        "archiving:read:archived_file_statistics:admin",
        {
            "from_date": {
                "type": "string",
                "description": "Start of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
            "to_date": {
                "type": "string",
                "description": "End of the time range, in yyyy-MM-ddTHH:mm:ssZ format.",
            },
        },
    ),
    _cap(
        "zoom.update_archived_file_auto_delete",
        "Turn auto delete on or off for an archived file",
        "archiving:update:archived_file_auto_delete_status:admin",
        {
            "archive_file_id": {
                "type": "string",
                "description": "Archive file ID from list_archived_files or get_meeting_archived_files.",
            },
            "auto_delete": {
                "type": "boolean",
                "description": "True to let Zoom delete the file when retention ends.",
            },
        },
        ("archive_file_id", "auto_delete"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_archived_files",
        "Get the archived files of one meeting instance",
        "archiving:read:archived_files:admin",
        {
            "meeting_uuid": {
                "type": "string",
                "description": "Meeting instance UUID from list_archived_files or list_past_meeting_instances.",
            }
        },
        ("meeting_uuid",),
    ),
    _cap(
        "zoom.delete_meeting_archived_files",
        "Delete the archived files of one meeting instance",
        "archiving:delete:archived_files:admin",
        {
            "meeting_uuid": {
                "type": "string",
                "description": "Meeting instance UUID from list_archived_files or list_past_meeting_instances.",
            }
        },
        ("meeting_uuid",),
        destructive=True,
    ),
    _cap(
        "zoom.add_meeting_app",
        "Open the meeting's Zoom App for participants when it starts",
        "meeting:write:open_app:admin",
        {
            "meeting_id": _MEETING_ID,
            "target": {
                "type": "string",
                "enum": ["participants"],
                "description": "Who gets the app; only participants is supported.",
            },
            "user_ids": {
                "type": "array",
                "description": "User IDs from list_users who get the app; omit for everyone.",
                "items": {"type": "string"},
            },
            "share_with": {
                "type": "object",
                "description": "Sharing options such as share_with_all or share_with_user_ids.",
            },
        },
        ("meeting_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_meeting_app",
        "Remove the Zoom App set to open in a meeting",
        "meeting:delete:open_app:admin",
        {"meeting_id": _MEETING_ID},
        ("meeting_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_live_meeting_message",
        "Delete a chat message in a meeting in progress",
        "meeting:delete:live_meeting_chat_message:admin",
        {
            "meeting_id": _MEETING_ID,
            "message_id": _LIVE_MESSAGE_ID,
            "file_ids": {
                "type": "string",
                "description": "Comma separated file IDs to delete with the message.",
            },
        },
        ("meeting_id", "message_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_live_meeting_message",
        "Edit a chat message in a meeting in progress",
        "meeting:update:live_meeting_chat_message:admin",
        {
            "meeting_id": _MEETING_ID,
            "message_id": _LIVE_MESSAGE_ID,
            "message_content": {
                "type": "string",
                "description": "New text of the message.",
            },
        },
        ("meeting_id", "message_id", "message_content"),
        destructive=True,
    ),
    _cap(
        "zoom.control_live_meeting",
        "Start recording, invite, or remove people in a meeting in progress",
        "meeting:update:in_meeting_controls:admin",
        {
            "meeting_id": _MEETING_ID,
            "method": {
                "type": "string",
                "enum": [
                    "recording.start",
                    "recording.stop",
                    "recording.pause",
                    "recording.resume",
                    "participant.invite",
                    "participant.invite.callout",
                    "participant.invite.room_system_callout",
                    "waiting_room.update",
                    "ai_companion.start",
                    "ai_companion.stop",
                    "ai_companion.disable",
                    "participant.remove",
                ],
                "description": "Control to run in the meeting.",
            },
            "params": {
                "type": "object",
                "description": "Arguments for the control, for example contacts to invite.",
            },
        },
        ("meeting_id", "method"),
        destructive=True,
    ),
    _cap(
        "zoom.update_live_meeting_rtms_app_status",
        "Start, stop, pause, or resume a participant's media streams app",
        "meeting:update:participant_rtms_app_status:admin",
        {
            "meeting_id": _MEETING_ID,
            "action": {
                "type": "string",
                "enum": ["start", "stop", "pause", "resume"],
                "description": "Change to make to the media streams app.",
            },
            "settings": {
                "type": "object",
                "description": "Target participant_user_id and client_id of the media streams app.",
            },
        },
        ("meeting_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_live_webinar_message",
        "Delete a chat message in a webinar in progress",
        "webinar:delete:live_webinar_chat_message:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "message_id": _LIVE_MESSAGE_ID,
            "file_ids": {
                "type": "string",
                "description": "Comma separated file IDs to delete with the message.",
            },
        },
        ("webinar_id", "message_id"),
        destructive=True,
    ),
    _cap(
        "zoom.batch_create_meeting_polls",
        "Create several polls for a meeting at once",
        "meeting:write:batch_polls:admin",
        {
            "meeting_id": _MEETING_ID,
            "polls": {
                "type": "array",
                "description": "Polls in create_meeting_poll's shape: title, poll_type and questions.",
                "items": {"type": "object"},
            },
        },
        ("meeting_id", "polls"),
        destructive=True,
    ),
    _cap(
        "zoom.get_webinar_branding",
        "Get a webinar's name tags, wallpaper and virtual backgrounds",
        "webinar:read:branding:admin",
        {"webinar_id": _WEBINAR_ID},
        ("webinar_id",),
    ),
    _cap(
        "zoom.create_webinar_name_tag",
        "Add a name tag to a webinar's branding for panelists to wear",
        "webinar:write:branding_name_tag:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "name": {
                "type": "string",
                "description": "Name shown on the tag, up to 50 characters.",
                "maxLength": 50,
            },
            "text_color": {
                "type": "string",
                "description": "Text color as a hex code, for example 0e72ed.",
            },
            "accent_color": {
                "type": "string",
                "description": "Accent color as a hex code.",
            },
            "background_color": {
                "type": "string",
                "description": "Background color as a hex code.",
            },
            "is_default": {
                "type": "boolean",
                "description": "Make this the default name tag.",
            },
            "set_default_for_all_panelists": {
                "type": "boolean",
                "description": "Apply this name tag to every panelist.",
            },
        },
        ("webinar_id", "name", "text_color", "accent_color", "background_color"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar_name_tags",
        "Delete name tags from a webinar's branding",
        "webinar:delete:branding_name_tag:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "name_tag_ids": {
                "type": "string",
                "description": "Comma separated name tag IDs from get_webinar_branding.",
            },
        },
        ("webinar_id", "name_tag_ids"),
        destructive=True,
    ),
    _cap(
        "zoom.update_webinar_name_tag",
        "Change a webinar branding name tag",
        "webinar:update:branding_name_tag:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "name_tag_id": {
                "type": "string",
                "description": "Name tag ID from get_webinar_branding.",
            },
            "name": {"type": "string", "description": "Name shown on the tag."},
            "text_color": {
                "type": "string",
                "description": "Text color as a hex code, for example 0e72ed.",
            },
            "accent_color": {
                "type": "string",
                "description": "Accent color as a hex code.",
            },
            "background_color": {
                "type": "string",
                "description": "Background color as a hex code.",
            },
            "is_default": {
                "type": "boolean",
                "description": "Make this the default name tag.",
            },
            "set_default_for_all_panelists": {
                "type": "boolean",
                "description": "Apply this name tag to every panelist.",
            },
        },
        ("webinar_id", "name_tag_id"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar_virtual_backgrounds",
        "Delete virtual backgrounds from a webinar's branding",
        "webinar:delete:branding_virtual_background:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "virtual_background_ids": {
                "type": "string",
                "description": "Comma separated background IDs from get_webinar_branding.",
            },
        },
        ("webinar_id", "virtual_background_ids"),
        destructive=True,
    ),
    _cap(
        "zoom.set_webinar_default_virtual_background",
        "Set the default virtual background for a webinar's panelists",
        "webinar:update:branding_virtual_background:admin",
        {
            "webinar_id": _WEBINAR_ID,
            "virtual_background_id": {
                "type": "string",
                "description": "Background ID from get_webinar_branding.",
            },
            "set_default_for_all_panelists": {
                "type": "boolean",
                "description": "Apply this background to every panelist.",
            },
        },
        ("webinar_id", "virtual_background_id"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_webinar_wallpaper",
        "Delete a webinar's branding wallpaper",
        "webinar:delete:branding_wallpaper:admin",
        {"webinar_id": _WEBINAR_ID},
        ("webinar_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_tracking_fields",
        "List the account's meeting tracking fields",
        "tracking_field:read:list_tracking_fields:admin",
        {},
    ),
    _cap(
        "zoom.create_tracking_field",
        "Create a meeting tracking field",
        "tracking_field:write:tracking_field:admin",
        {
            "field": {"type": "string", "description": "Label of the tracking field."},
            "required": {
                "type": "boolean",
                "description": "Hosts must fill in the field when scheduling.",
            },
            "visible": {
                "type": "boolean",
                "description": "Show the field to hosts when scheduling.",
            },
            "recommended_values": {
                "type": "array",
                "description": "Values hosts can pick from.",
                "items": {"type": "string"},
            },
        },
        ("field",),
        destructive=True,
    ),
    _cap(
        "zoom.get_tracking_field",
        "Get a meeting tracking field",
        "tracking_field:read:tracking_field:admin",
        {"field_id": _TRACKING_FIELD_ID},
        ("field_id",),
    ),
    _cap(
        "zoom.update_tracking_field",
        "Change a meeting tracking field",
        "tracking_field:update:tracking_field:admin",
        {
            "field_id": _TRACKING_FIELD_ID,
            "field": {"type": "string", "description": "Label of the tracking field."},
            "required": {
                "type": "boolean",
                "description": "Hosts must fill in the field when scheduling.",
            },
            "visible": {
                "type": "boolean",
                "description": "Show the field to hosts when scheduling.",
            },
            "recommended_values": {
                "type": "array",
                "description": "Values hosts can pick from.",
                "items": {"type": "string"},
            },
        },
        ("field_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_tracking_field",
        "Delete a meeting tracking field",
        "tracking_field:delete:tracking_field:admin",
        {"field_id": _TRACKING_FIELD_ID},
        ("field_id",),
        destructive=True,
    ),
]

_TSP_ID = {
    "type": "string",
    "enum": ["1", "2"],
    "description": "TSP account slot, 1 or 2.",
}

USER_ADMIN_CAPABILITIES = [
    _cap(
        "zoom.bulk_update_user_features",
        "Turn a license feature on or off for many users",
        "user:write:feature:admin",
        {
            "feature_type": {
                "type": "string",
                "enum": [
                    "user_type",
                    "concurrent_meeting",
                    "large_meeting",
                    "webinar",
                    "zoom_events",
                    "zoom_whiteboard",
                    "plan_united_type",
                    "zoom_one_type",
                    "zoom_iq_for_sales",
                    "zoom_revenue_accelerator",
                    "zoom_clips_plus",
                ],
                "description": "Feature to change.",
            },
            "feature_value": {
                "type": "string",
                "description": "New value, for example true, false, or a plan or capacity code.",
            },
            "users": {
                "type": "array",
                "description": "Users to change, each with an id or email from list_users.",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "email": {"type": "string"},
                    },
                },
            },
            "subscription_id": {
                "type": "string",
                "description": "Subscription to take licenses from when the account has several.",
            },
            "license_info_list": {
                "type": "array",
                "description": "License details for features that need them.",
                "items": {"type": "object"},
            },
        },
        ("feature_type", "feature_value", "users"),
        destructive=True,
    ),
    _cap(
        "zoom.get_meeting_template",
        "Get a meeting template's settings",
        "user:read:admin",
        {
            "user_id": _USER_ID,
            "template_id": {
                "type": "string",
                "description": "Template ID from list_meeting_templates.",
                "x-enum-from": "zoom.list_meeting_templates",
            },
        },
        ("template_id",),
    ),
    _cap(
        "zoom.delete_user_picture",
        "Delete a user's profile picture",
        "user:write:admin",
        {"user_id": _USER_ID},
        destructive=True,
    ),
    _cap(
        "zoom.get_user_sensitive_label_settings",
        "Get the settings a sensitivity label applies to a user",
        "user:read:settings:admin",
        {
            "user_id": _USER_ID,
            "label_id": {
                "type": "string",
                "description": "Sensitivity label ID configured in the account's admin portal.",
            },
        },
        ("label_id",),
    ),
    _cap(
        "zoom.delete_user_virtual_backgrounds",
        "Delete a user's virtual background files",
        "user:delete:virtual_background_files:admin",
        {"user_id": _USER_ID, "file_ids": _VB_FILE_IDS},
        destructive=True,
    ),
    _cap(
        "zoom.revoke_user_sso_token",
        "Sign a user out of SSO by revoking their SSO token",
        "user:delete:token:admin",
        {"user_id": _REQUIRED_USER_ID},
        ("user_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_user_pac_accounts",
        "List a user's personal audio conference accounts",
        "pac:read:list_pac_accounts:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.get_account_tsp",
        "Get the account's telephony service provider settings",
        "tsp:read:tsp:admin",
        {},
    ),
    _cap(
        "zoom.update_account_tsp",
        "Change the account's telephony service provider settings",
        "tsp:update:tsp:admin",
        {
            "tsp_provider": {
                "type": "string",
                "description": "Name of the telephony service provider.",
            },
            "enable": {
                "type": "boolean",
                "description": "Turn the TSP integration on for the account.",
            },
            "tsp_enabled": {
                "type": "boolean",
                "description": "Let users use TSP audio in meetings.",
            },
            "tsp_bridge": {
                "type": "string",
                "enum": ["US_TSP_TB", "EU_TSP_TB"],
                "description": "Telephony bridge region.",
            },
            "dial_in_number_unrestricted": {
                "type": "boolean",
                "description": "Allow dial in numbers outside the account's list.",
            },
            "master_account_setting_extended": {
                "type": "boolean",
                "description": "Apply the master account's TSP settings to sub accounts.",
            },
            "modify_credential_forbidden": {
                "type": "boolean",
                "description": "Stop users from changing their TSP credentials.",
            },
        },
        destructive=True,
    ),
    _cap(
        "zoom.list_user_tsp_accounts",
        "List a user's telephony service provider accounts",
        "tsp:read:list_tsp_accounts:admin",
        {"user_id": _USER_ID},
    ),
    _cap(
        "zoom.add_user_tsp_account",
        "Add a telephony service provider account to a user",
        "tsp:write:tsp_account:admin",
        {
            "user_id": _USER_ID,
            "conference_code": {
                "type": "string",
                "description": "Conference code from the user's TSP provider.",
            },
            "leader_pin": {
                "type": "string",
                "description": "Leader PIN from the user's TSP provider.",
            },
            "tsp_bridge": {
                "type": "string",
                "enum": ["US_TSP_TB", "EU_TSP_TB"],
                "description": "Telephony bridge region.",
            },
            "dial_in_numbers": {
                "type": "array",
                "description": "Dial in numbers, each with code, number, type and country_label.",
                "items": {"type": "object"},
            },
        },
        ("conference_code", "leader_pin"),
        destructive=True,
    ),
    _cap(
        "zoom.get_user_tsp_account",
        "Get one of a user's telephony service provider accounts",
        "tsp:read:tsp_account:admin",
        {"user_id": _USER_ID, "tsp_id": _TSP_ID},
        ("tsp_id",),
    ),
    _cap(
        "zoom.update_user_tsp_account",
        "Change one of a user's telephony service provider accounts",
        "tsp:update:tsp_account:admin",
        {
            "user_id": _USER_ID,
            "tsp_id": _TSP_ID,
            "conference_code": {
                "type": "string",
                "description": "Conference code from the user's TSP provider.",
            },
            "leader_pin": {
                "type": "string",
                "description": "Leader PIN from the user's TSP provider.",
            },
            "tsp_bridge": {
                "type": "string",
                "enum": ["US_TSP_TB", "EU_TSP_TB"],
                "description": "Telephony bridge region.",
            },
            "dial_in_numbers": {
                "type": "array",
                "description": "Dial in numbers, each with code, number, type and country_label.",
                "items": {"type": "object"},
            },
        },
        ("tsp_id", "conference_code", "leader_pin"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_user_tsp_account",
        "Delete one of a user's telephony service provider accounts",
        "tsp:delete:tsp_account:admin",
        {"user_id": _USER_ID, "tsp_id": _TSP_ID},
        ("tsp_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_user_tsp_settings",
        "Set the global dial in URL for a TSP user",
        "tsp:update:tsp_settings:admin",
        {
            "user_id": _USER_ID,
            "audio_url": {
                "type": "string",
                "description": "Global dial in page URL of the user's TSP provider.",
            },
        },
        ("audio_url",),
        destructive=True,
    ),
]

_DEVICE_ID = {
    "type": "string",
    "description": "Device ID from list_devices.",
    "x-enum-from": "zoom.list_devices",
}
_ZDM_GROUP_ID = {
    "type": "string",
    "description": "Device management group ID from list_device_groups.",
    "x-enum-from": "zoom.list_device_groups",
}
_H323_DEVICE_ID = {
    "type": "string",
    "description": "H.323 or SIP device ID from list_h323_devices.",
    "x-enum-from": "zoom.list_h323_devices",
}
_SIP_PHONE_ID = {
    "type": "string",
    "description": "SIP phone ID from list_sip_phones.",
    "x-enum-from": "zoom.list_sip_phones",
}

DEVICE_CAPABILITIES = [
    _cap(
        "zoom.list_devices",
        "List Zoom Rooms, phones and other managed devices",
        "device:read:admin",
        {
            "search_text": {
                "type": "string",
                "description": "Device name or serial number to search for.",
            },
            "platform_os": {
                "type": "string",
                "enum": ["win", "mac", "ipad", "iphone", "android", "linux"],
                "description": "Only include devices on this operating system.",
            },
            "is_enrolled_in_zdm": {
                "type": "boolean",
                "description": "Only include devices enrolled in Zoom Device Management.",
            },
            "device_type": {
                "type": "integer",
                "enum": [-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                "description": "-1 all, 0 Rooms computer, 1 Rooms controller, 5 phone, and so on.",
            },
            "device_vendor": {
                "type": "string",
                "description": "Only include devices from this vendor.",
            },
            "device_model": {
                "type": "string",
                "description": "Only include devices of this model.",
            },
            "device_status": {
                "type": "integer",
                "enum": [-1, 0, 1],
                "description": "-1 all, 0 offline, 1 online.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.add_device",
        "Register a new device for Zoom Device Management",
        "device:write:admin",
        {
            "device_name": {
                "type": "string",
                "description": "Display name of the device.",
            },
            "device_type": {
                "type": "integer",
                "enum": [0, 1, 5],
                "description": "0 Rooms computer, 1 Rooms controller, 5 Zoom Phone appliance.",
            },
            "mac_address": {"type": "string", "description": "Device MAC address."},
            "serial_number": {"type": "string", "description": "Device serial number."},
            "vendor": {"type": "string", "description": "Device manufacturer."},
            "model": {"type": "string", "description": "Device model."},
            "room_id": {
                "type": "string",
                "description": "Zoom Room ID to attach the device to.",
            },
            "user_email": {
                "type": "string",
                "description": "Email of the user to assign the device to, from list_users.",
            },
            "extension_number": {
                "type": "string",
                "description": "Phone extension to assign, for phone appliances.",
            },
            "tag": {"type": "string", "description": "Free text tag for the device."},
            "zdm_group_id": _ZDM_GROUP_ID,
        },
        (
            "device_name",
            "device_type",
            "mac_address",
            "serial_number",
            "vendor",
            "model",
        ),
        destructive=True,
    ),
    _cap(
        "zoom.get_device",
        "Get a managed device's details",
        "device:read:admin",
        {"device_id": _DEVICE_ID},
        ("device_id",),
    ),
    _cap(
        "zoom.update_device",
        "Rename or retag a managed device",
        "device:write:admin",
        {
            "device_id": _DEVICE_ID,
            "device_name": {
                "type": "string",
                "description": "New display name of the device.",
            },
            "device_type": {
                "type": "integer",
                "enum": [0, 1, 3],
                "description": "0 Rooms computer, 1 Rooms controller, 3 Rooms scheduling display.",
            },
            "room_id": {
                "type": "string",
                "description": "Zoom Room ID to attach the device to.",
            },
            "tag": {"type": "string", "description": "Free text tag."},
        },
        ("device_id", "device_name"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_device",
        "Remove a device from Zoom Device Management",
        "device:write:admin",
        {"device_id": _DEVICE_ID},
        ("device_id",),
        destructive=True,
    ),
    _cap(
        "zoom.assign_device_to_group",
        "Move a device into a device management group",
        "device:write:group:admin",
        {"device_id": _DEVICE_ID, "zdm_group_id": _ZDM_GROUP_ID},
        ("device_id", "zdm_group_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_device_assignment",
        "Attach a device to a Zoom Room",
        "device:update:zdm_device_assignment:admin",
        {
            "device_id": _DEVICE_ID,
            "app_type": {
                "type": "string",
                "enum": ["ZR", "ZRC", "ZRP", "ZRW"],
                "description": "Zoom Rooms app the device runs.",
            },
            "room_id": {
                "type": "string",
                "description": "Zoom Room ID to attach the device to.",
            },
        },
        ("device_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_device_groups",
        "List Zoom Device Management groups",
        "device:read:list_groups:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.assign_phone_appliance",
        "Assign a Zoom Phone appliance to a user or common area",
        "device:write:zpa_device:admin",
        {
            "mac_address": {
                "type": "string",
                "description": "MAC address of the phone appliance.",
            },
            "vendor": {
                "type": "string",
                "description": "Manufacturer of the phone appliance.",
            },
            "extension_number": {
                "type": "string",
                "description": "Extension of the user or common area to assign it to.",
            },
        },
        ("mac_address", "vendor"),
        destructive=True,
    ),
    _cap(
        "zoom.get_phone_appliance_settings",
        "Get a user's Zoom Phone appliance settings",
        "device:read:user_setting:admin",
        {
            "user_id": {
                "type": "string",
                "description": "User ID from list_users whose appliances to read.",
                "x-enum-from": "zoom.list_users",
            }
        },
    ),
    _cap(
        "zoom.upgrade_phone_appliances",
        "Upgrade firmware or app on a group's phone appliances",
        "device:write:zpa_os_app:admin",
        {
            "zdm_group_id": _ZDM_GROUP_ID,
            "data": {
                "type": "object",
                "description": "Upgrade type and target version from list_phone_appliance_versions.",
            },
        },
        ("zdm_group_id", "data"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_phone_appliance",
        "Remove a Zoom Phone appliance by vendor and MAC address",
        "device:delete:zpa_device:admin",
        {
            "vendor": {
                "type": "string",
                "description": "Manufacturer of the phone appliance.",
            },
            "mac_address": {
                "type": "string",
                "description": "MAC address of the phone appliance.",
            },
        },
        ("vendor", "mac_address"),
        destructive=True,
    ),
    _cap(
        "zoom.list_phone_appliance_versions",
        "List firmware and app versions for a device group",
        "device:read:list_zpa_versions:admin",
        {"zdm_group_id": _ZDM_GROUP_ID},
        ("zdm_group_id",),
    ),
    _cap(
        "zoom.list_h323_devices",
        "List the account's H.323 and SIP room devices",
        "h323_device:read:list_devices:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_h323_device",
        "Add an H.323 or SIP room device",
        "h323_device:write:device:admin",
        {
            "name": {"type": "string", "description": "Display name of the device."},
            "protocol": {
                "type": "string",
                "enum": ["H.323", "SIP"],
                "description": "Signaling protocol.",
            },
            "ip": {
                "type": "string",
                "description": "IP address or hostname of the device.",
            },
            "encryption": {
                "type": "string",
                "enum": ["auto", "yes", "no"],
                "description": "Media encryption mode.",
            },
        },
        ("name", "protocol", "ip", "encryption"),
        destructive=True,
    ),
    _cap(
        "zoom.update_h323_device",
        "Change an H.323 or SIP room device",
        "h323_device:update:device:admin",
        {
            "h323_device_id": _H323_DEVICE_ID,
            "name": {"type": "string", "description": "Display name of the device."},
            "protocol": {
                "type": "string",
                "enum": ["H.323", "SIP"],
                "description": "Signaling protocol.",
            },
            "ip": {
                "type": "string",
                "description": "IP address or hostname of the device.",
            },
            "encryption": {
                "type": "string",
                "enum": ["auto", "yes", "no"],
                "description": "Media encryption mode.",
            },
        },
        ("h323_device_id", "name", "protocol", "ip", "encryption"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_h323_device",
        "Delete an H.323 or SIP room device",
        "h323_device:delete:device:admin",
        {"h323_device_id": _H323_DEVICE_ID},
        ("h323_device_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_sip_phones",
        "List users with SIP phone integration",
        "sip_phone:read:list_sip_phones:admin",
        {
            "search_key": {
                "type": "string",
                "description": "User name or email to search for.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.create_sip_phone",
        "Enable SIP phone integration for a user",
        "sip_phone:write:sip_phone:admin",
        {
            "user_email": {
                "type": "string",
                "description": "Email of the user from list_users.",
            },
            "user_name": {"type": "string", "description": "SIP user name."},
            "authorization_name": {
                "type": "string",
                "description": "SIP authorization name.",
            },
            "domain": {"type": "string", "description": "SIP domain."},
            "password": {
                "type": "string",
                "description": "SIP registration password from the SIP provider.",
            },
            "server": {
                "type": "object",
                "description": "SIP proxy server with proxy_server, register_server, transport_protocol.",
            },
            "server_2": {
                "type": "object",
                "description": "Backup SIP server in the same shape as server.",
            },
            "server_3": {
                "type": "object",
                "description": "Second backup SIP server in the same shape as server.",
            },
            "display_number": {
                "type": "string",
                "description": "Phone number shown for the user.",
            },
            "registration_expire_time": {
                "type": "integer",
                "description": "Minutes before the SIP registration expires.",
                "minimum": 1,
            },
            "voice_mail": {
                "type": "string",
                "description": "Number to dial for voicemail.",
            },
        },
        (
            "user_email",
            "user_name",
            "authorization_name",
            "domain",
            "password",
            "server",
        ),
        destructive=True,
    ),
    _cap(
        "zoom.update_sip_phone",
        "Change a user's SIP phone integration",
        "sip_phone:update:sip_phone:admin",
        {
            "phone_id": _SIP_PHONE_ID,
            "user_name": {"type": "string", "description": "SIP user name."},
            "authorization_name": {
                "type": "string",
                "description": "SIP authorization name.",
            },
            "domain": {"type": "string", "description": "SIP domain."},
            "password": {
                "type": "string",
                "description": "SIP registration password from the SIP provider.",
            },
            "server": {
                "type": "object",
                "description": "SIP proxy server with proxy_server, register_server, transport_protocol.",
            },
            "server_2": {
                "type": "object",
                "description": "Backup SIP server in the same shape as server.",
            },
            "server_3": {
                "type": "object",
                "description": "Second backup SIP server in the same shape as server.",
            },
            "display_number": {
                "type": "string",
                "description": "Phone number shown for the user.",
            },
            "registration_expire_time": {
                "type": "integer",
                "description": "Minutes before the SIP registration expires.",
                "minimum": 1,
            },
            "voice_mail": {
                "type": "string",
                "description": "Number to dial for voicemail.",
            },
        },
        ("phone_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_sip_phone",
        "Disable SIP phone integration for a user",
        "sip_phone:delete:sip_phone:admin",
        {"phone_id": _SIP_PHONE_ID},
        ("phone_id",),
        destructive=True,
    ),
]

_CHANNEL_ID = {
    "description": "Chat channel ID from list_user_chat_channels.",
    "type": "string",
    "x-enum-from": "zoom.list_user_chat_channels",
}
_MENTION_GROUP_ID = {
    "description": "Mention group ID from list_channel_mention_groups.",
    "type": "string",
    "x-enum-from": "zoom.list_channel_mention_groups",
}
_MEMBER = {
    "description": "Member ID, user ID or email of the channel member.",
    "type": "string",
    "x-enum-from": "zoom.list_chat_channel_members",
}
_CHAT_SESSION_ID = {
    "description": "Channel ID or contact ID of the chat, from list_chat_sessions.",
    "type": "string",
    "x-enum-from": "zoom.list_chat_sessions",
}
_EXTERNAL_ACCOUNT_REF = {
    "description": "External account reference from list_external_chat_accounts.",
    "type": "string",
    "x-enum-from": "zoom.list_external_chat_accounts",
}
_MEMBER_ID = {
    "description": "External user member ID from list_external_chat_users.",
    "type": "string",
    "x-enum-from": "zoom.list_external_chat_users",
}
_CHAT_USER_ID = {
    "description": "Internal user ID from list_internal_chat_users_with_external.",
    "type": "string",
    "x-enum-from": "zoom.list_internal_chat_users_with_external",
}
_MESSAGE_ID = {
    "description": "Chat message ID from list_chat_messages.",
    "type": "string",
    "x-enum-from": "zoom.list_chat_messages",
}
_CHAT_GROUP_ID = {
    "description": "IM directory group ID from list_im_groups.",
    "type": "string",
    "x-enum-from": "zoom.list_im_groups",
}
_MATTER_ID = {
    "description": "Legal hold matter ID from list_legal_hold_matters.",
    "type": "string",
    "x-enum-from": "zoom.list_legal_hold_matters",
}
_SPACE_ID = {
    "description": "Shared space ID from list_shared_spaces.",
    "type": "string",
    "x-enum-from": "zoom.list_shared_spaces",
}

TEAM_CHAT_CAPABILITIES = [
    _cap(
        "zoom.list_channel_mention_groups",
        "List the @mention groups defined in a chat channel",
        "team_chat:read:mention_group:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
    ),
    _cap(
        "zoom.create_channel_mention_group",
        "Add an @mention group of channel members that can be tagged at once",
        "team_chat:write:mention_group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "identifiers": {
                "type": "array",
                "description": "The user ID or member ID of the member you want to add to the mention group.",
                "items": {"type": "string"},
            },
            "mention_group_name": {
                "type": "string",
                "description": "The mention group's name.",
            },
            "mention_group_description": {
                "type": "string",
                "description": "The mention group's description.",
            },
        },
        ("channel_id", "identifiers", "mention_group_name"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_channel_mention_group",
        "Remove an @mention group from a chat channel",
        "team_chat:delete:mention_group:admin",
        {"channel_id": _CHANNEL_ID, "mention_group_id": _MENTION_GROUP_ID},
        ("channel_id", "mention_group_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_channel_mention_group",
        "Rename or describe a chat channel mention group",
        "team_chat:update:mention_group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "mention_group_id": _MENTION_GROUP_ID,
            "mention_group_description": {
                "type": "string",
                "description": "The mention group's description.",
            },
            "mention_group_name": {
                "type": "string",
                "description": "The mention group's name.",
            },
        },
        ("channel_id", "mention_group_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_mention_group_members",
        "List the members of a channel mention group",
        "team_chat:read:mention_group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "mention_group_id": _MENTION_GROUP_ID,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "page_size": _PAGE_SIZE,
        },
        ("channel_id", "mention_group_id"),
    ),
    _cap(
        "zoom.add_mention_group_members",
        "Add channel members to a mention group",
        "team_chat:update:mention_group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "mention_group_id": _MENTION_GROUP_ID,
            "identifiers": {
                "type": "array",
                "description": "The user ID or member ID of the member you want to add to the mention group.",
                "items": {"type": "string"},
            },
        },
        ("channel_id", "mention_group_id", "identifiers"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_mention_group_members",
        "Remove members from a channel mention group",
        "team_chat:update:mention_group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "mention_group_id": _MENTION_GROUP_ID,
            "identifiers": {
                "type": "string",
                "description": "The user ID or member ID of the member you want to remove from the mention group.",
            },
        },
        ("channel_id", "mention_group_id", "identifiers"),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_channel_activity_logs",
        "List membership activity logs across the account's chat channels",
        "team_chat:read:list_channel_activity_logs:admin",
        {
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "activity_type": {
                "type": "string",
                "description": "The activity log type.",
                "enum": ["membership"],
            },
            "start_date": {
                "type": "string",
                "description": "The activity log start date.",
            },
            "end_date": {"type": "string", "description": "The activity log end date."},
            "channel_id": {
                "type": "string",
                "description": "The channel's unique identifier.",
            },
        },
        ("start_date", "end_date"),
    ),
    _cap(
        "zoom.archive_chat_channels",
        "Archive or unarchive chat channels",
        "team_chat:update:archive_channels:admin",
        {
            "channel_ids": {
                "type": "array",
                "description": "The IDs of channels to be archived or unarchived.",
                "items": {"type": "string"},
            },
            "method": {
                "type": "string",
                "description": "archive or unarchive the listed channels.",
                "enum": ["archive", "unarchive"],
            },
        },
        ("channel_ids", "method"),
        destructive=True,
    ),
    _cap(
        "zoom.get_chat_channel",
        "Get a chat channel the authenticated user belongs to",
        "team_chat:read:channel:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
    ),
    _cap(
        "zoom.delete_chat_channel",
        "Delete a chat channel the authenticated user owns",
        "team_chat:delete:channel:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_chat_channel",
        "Rename or change settings of a chat channel",
        "team_chat:update:channel:admin",
        {
            "channel_id": _CHANNEL_ID,
            "channel_settings": {
                "type": "object",
                "description": "The settings of the chat channel.",
            },
            "name": {"type": "string", "description": "A new name for the channel."},
            "type": {
                "type": "integer",
                "description": "The type of change channel.",
                "enum": [1, 2, 3, 5],
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_channel_members",
        "List a chat channel's members with their emails and roles",
        "team_chat:read:list_members:admin",
        {
            "channel_id": _CHANNEL_ID,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "page_size": _PAGE_SIZE,
        },
        ("channel_id",),
    ),
    _cap(
        "zoom.invite_chat_channel_members",
        "Invite users to a chat channel",
        "team_chat:write:members:admin",
        {
            "channel_id": _CHANNEL_ID,
            "members": {
                "type": "array",
                "description": "The channel members.",
                "items": {"type": "object"},
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_chat_channel_members",
        "Remove several members from a chat channel",
        "team_chat:delete:batch_members:admin",
        {
            "channel_id": _CHANNEL_ID,
            "member_ids": {
                "type": "string",
                "description": "Comma separated member IDs to remove; give this or user_ids.",
            },
            "user_ids": {
                "type": "string",
                "description": "Comma separated user IDs to remove; give this or member_ids.",
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_channel_member_groups",
        "List user groups that are members of a chat channel",
        "team_chat:read:list_groups:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
    ),
    _cap(
        "zoom.invite_chat_channel_member_groups",
        "Invite user groups to a chat channel",
        "team_chat:write:groups:admin",
        {
            "channel_id": _CHANNEL_ID,
            "groups": {
                "type": "array",
                "description": "The channel member groups.",
                "items": {"type": "object"},
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_chat_channel_member_group",
        "Remove a user group from a chat channel",
        "team_chat:delete:group:admin",
        {
            "channel_id": _CHANNEL_ID,
            "group_id": {
                "type": "string",
                "description": "User group ID from list_chat_channel_member_groups.",
                "x-enum-from": "zoom.list_chat_channel_member_groups",
            },
        },
        ("channel_id", "group_id"),
        destructive=True,
    ),
    _cap(
        "zoom.join_chat_channel",
        "Join a public chat channel as the authenticated user",
        "team_chat:write:member",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.leave_chat_channel",
        "Leave a chat channel as the authenticated user",
        "team_chat:delete:member:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_chat_channel_member",
        "Take a member out of a chat channel as an account admin",
        "team_chat:delete:member:admin",
        {"channel_id": _CHANNEL_ID, "member": _MEMBER},
        ("channel_id", "member"),
        destructive=True,
    ),
    _cap(
        "zoom.list_user_chat_channels",
        "List the chat channels a user belongs to",
        "team_chat:read:list_user_channels:admin",
        {
            "user_id": _USER_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.create_chat_channel",
        "Create a chat channel for a user",
        "team_chat:write:user_channel:admin",
        {
            "user_id": _USER_ID,
            "channel_settings": {
                "type": "object",
                "description": "The settings of the chat channel.",
            },
            "members": {
                "type": "array",
                "description": "The member(s) to include in the channel.",
                "items": {"type": "object"},
            },
            "name": {"type": "string", "description": "The name of the channel."},
            "shared_space": {
                "type": "object",
                "description": "The shared space infomation, if the channel is created in a shared space.",
            },
            "type": {
                "type": "integer",
                "description": "The type of the channel.",
                "enum": [1, 2, 3, 4],
            },
        },
        destructive=True,
    ),
    _cap(
        "zoom.delete_user_chat_channels",
        "Delete several of a user's chat channels",
        "team_chat:delete:channels:admin",
        {
            "user_id": _USER_ID,
            "channel_ids": {
                "type": "string",
                "description": "The channels' unique identifier.",
            },
        },
        ("channel_ids",),
        destructive=True,
    ),
    _cap(
        "zoom.add_chat_session_tab",
        "Add a content tab to a chat channel or conversation",
        "zoom_chat:write:chat_tab",
        {
            "chat_session_id": _CHAT_SESSION_ID,
            "tab_url": {
                "type": "string",
                "description": "The valid destination URL opened from the content tab.",
            },
            "icon": {
                "type": "string",
                "description": "The optional icon value shown with the content tab.",
            },
            "open_in_external_browser": {
                "type": "boolean",
                "description": "Set to true to open the tab in an external browser instead of in Zoom.",
            },
            "position": {
                "type": "integer",
                "description": "The content tab's display order in the chat's top tab bar.",
            },
            "tab_name": {
                "type": "string",
                "description": "The optional label shown for the content tab in the chat's top tab bar.",
            },
            "tab_type": {
                "type": "string",
                "description": "Kind of content the tab opens; defaults to website.",
                "enum": [
                    "website",
                    "whiteboard",
                    "doc",
                    "workflow",
                    "doc_shared_folder",
                    "paper",
                    "sheet",
                    "slide",
                    "hub",
                ],
            },
        },
        ("chat_session_id", "tab_url"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_chat_session_tab",
        "Remove a content tab from a chat channel or conversation",
        "zoom_chat:delete:chat_tab",
        {
            "chat_session_id": _CHAT_SESSION_ID,
            "tab_id": {
                "type": "string",
                "description": "Tab ID returned by add_chat_session_tab.",
            },
        },
        ("chat_session_id", "tab_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_chat_session_tab",
        "Update a content tab in a chat channel or conversation",
        "zoom_chat:update:chat_tab",
        {
            "chat_session_id": _CHAT_SESSION_ID,
            "tab_id": {
                "type": "string",
                "description": "Tab ID returned by add_chat_session_tab.",
            },
            "icon": {
                "type": "string",
                "description": "The new icon value shown with the content tab.",
            },
            "open_in_external_browser": {
                "type": "boolean",
                "description": "Set to true to open the tab in an external browser instead of in Zoom.",
            },
            "position": {
                "type": "integer",
                "description": "The content tab's new display order in the chat's top tab bar.",
            },
            "tab_name": {
                "type": "string",
                "description": "The new label shown for the content tab in the chat's top tab bar.",
            },
            "tab_type": {
                "type": "string",
                "description": "The new kind of content opened by the tab.",
                "enum": [
                    "website",
                    "whiteboard",
                    "doc",
                    "workflow",
                    "doc_shared_folder",
                    "paper",
                    "sheet",
                    "slide",
                    "hub",
                ],
            },
            "tab_url": {
                "type": "string",
                "description": "The new valid destination URL opened from the content tab.",
            },
        },
        ("chat_session_id", "tab_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_account_chat_channels",
        "List the account's public chat channels",
        "team_chat:read:list_channels:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.search_chat_channels",
        "Search the user's or account's chat channels by name",
        "team_chat:write:search_channels:admin",
        {
            "haystack": {
                "type": "string",
                "description": "Search the user's channels or all of the account's channels.",
                "enum": ["user_joined", "public", "all"],
            },
            "needle": {
                "type": "object",
                "description": "Search target, such as search_type by_channel_name with a keywords list.",
                "properties": {
                    "search_type": {
                        "type": "string",
                        "description": "How to match channels, for example by_channel_name.",
                    },
                    "keywords": {
                        "type": "array",
                        "description": "Words to look for in channel names.",
                        "items": {"type": "string"},
                    },
                },
            },
            "include_archived": {
                "type": "boolean",
                "description": "Whether to return the archived channels.",
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "page_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of records per page.",
            },
            "user_id": {
                "type": "string",
                "description": "The user's unique identifier.",
            },
        },
        ("haystack", "needle"),
    ),
    _cap(
        "zoom.list_chat_channel_activities",
        "List membership activity logs for one chat channel",
        "team_chat:read:list_channel_activity_logs:admin",
        {
            "channel_id": _CHANNEL_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "activity_type": {
                "type": "string",
                "description": "The activity log type.",
                "enum": ["membership"],
            },
            "start_date": {
                "type": "string",
                "description": "The activity log start date.",
            },
            "end_date": {"type": "string", "description": "The activity log end date."},
        },
        ("channel_id", "start_date", "end_date"),
    ),
    _cap(
        "zoom.assign_chat_channel_owner",
        "Make a channel member the new owner of a chat channel",
        "team_chat:update:channel_owner:admin",
        {
            "channel_id": _CHANNEL_ID,
            "new_owner": {
                "type": "string",
                "description": "User ID or member ID of the channel member who becomes owner.",
                "x-enum-from": "zoom.list_chat_channel_members",
            },
        },
        ("channel_id", "new_owner"),
        destructive=True,
    ),
    _cap(
        "zoom.get_chat_channel_retention",
        "Get a chat channel's message retention policy",
        "team_chat:read:retention:admin",
        {"channel_id": _CHANNEL_ID},
        ("channel_id",),
    ),
    _cap(
        "zoom.update_chat_channel_retention",
        "Change a chat channel's message retention policy",
        "team_chat:update:retention:admin",
        {
            "channel_id": _CHANNEL_ID,
            "cloud_retention": {
                "type": "object",
                "description": "The cloud retention policy of the channel.",
            },
        },
        ("channel_id", "cloud_retention"),
        destructive=True,
    ),
    _cap(
        "zoom.get_user_chat_channel",
        "Get a channel the user belongs to, with its type, settings and URL",
        "team_chat:read:user_channel:admin",
        {"user_id": _USER_ID, "channel_id": _CHANNEL_ID},
        ("channel_id",),
    ),
    _cap(
        "zoom.delete_user_chat_channel",
        "Permanently remove a channel the user owns, with its message history",
        "team_chat:delete:user_channel:admin",
        {"user_id": _USER_ID, "channel_id": _CHANNEL_ID},
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_user_chat_channel",
        "Rename or change settings of one of a user's chat channels",
        "team_chat:update:user_channel:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "channel_settings": {
                "type": "object",
                "description": "The settings of the chat channel.",
            },
            "name": {"type": "string", "description": "A new name for the channel."},
            "type": {
                "type": "integer",
                "description": "This field changes the channel type.",
                "enum": [1, 2, 3, 5],
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_channel_admins",
        "List the administrators of a user's chat channel",
        "team_chat:read:list_administrators:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("channel_id",),
    ),
    _cap(
        "zoom.promote_chat_channel_admins",
        "Promote chat channel members to administrators",
        "team_chat:write:administrator:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "admins": {
                "type": "array",
                "description": "The channel administrators.",
                "items": {"type": "object"},
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.demote_chat_channel_admins",
        "Demote chat channel administrators to members",
        "team_chat:delete:batch_administrators:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "admin_ids": {
                "type": "string",
                "description": "Comma separated member IDs of admins to demote; give this or user_ids.",
            },
            "user_ids": {
                "type": "string",
                "description": "Comma separated user IDs of admins to demote; give this or admin_ids.",
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_user_chat_channel_members",
        "List members of a channel the user belongs to, with their roles",
        "team_chat:read:list_members:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("channel_id",),
    ),
    _cap(
        "zoom.invite_user_chat_channel_members",
        "Add people as members of a channel the user belongs to",
        "team_chat:write:members:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "members": {
                "type": "array",
                "description": "The members of a chat channel.",
                "items": {"type": "object"},
            },
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_user_chat_channel_members",
        "Remove several members from one of a user's chat channels",
        "team_chat:delete:member:admin",
        {
            "user_id": _USER_ID,
            "channel_id": _CHANNEL_ID,
            "identifiers": {
                "type": "string",
                "description": "The user ID or member ID of the member you want to remove from the channel.",
            },
        },
        ("channel_id", "identifiers"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_user_chat_channel_member",
        "Take a member out of a channel the user belongs to",
        "team_chat:delete:member:admin",
        {"user_id": _USER_ID, "channel_id": _CHANNEL_ID, "member": _MEMBER},
        ("channel_id", "member"),
        destructive=True,
    ),
    _cap(
        "zoom.list_custom_emojis",
        "List the account's custom chat emojis",
        "team_chat:read:list_custom_emojis:admin",
        {
            "page_size": _PAGE_SIZE,
            "search_key": {
                "type": "string",
                "description": "The query string for emoji name.",
            },
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.delete_custom_emoji",
        "Remove a custom emoji from the account so nobody can post it",
        "team_chat:delete:custom_emoji:admin",
        {
            "file_id": {
                "type": "string",
                "description": "Custom emoji file ID from list_custom_emojis.",
                "x-enum-from": "zoom.list_custom_emojis",
            }
        },
        ("file_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_external_chat_accounts",
        "List external accounts connected to the account through Team Chat",
        "zoom_chat:read:list_external_connections:admin",
        {
            "keyword": {
                "type": "string",
                "description": "Optional keyword used to narrow the results.",
            },
            "sort_by": {
                "type": "string",
                "description": "The field used to sort results.",
                "enum": [
                    "initial_connection_date",
                    "external_account_name",
                    "channels_with_users_from_this_account_count",
                    "direct_messages_with_unique_users_in_your_account_count",
                    "internal_users_in_chats_owned_by_this_account_count",
                    "external_users_in_chats_owned_by_your_account_count",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "The sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "The maximum number of items to return on this page.",
            },
        },
    ),
    _cap(
        "zoom.list_external_account_channels",
        "List chat channels shared with one external account",
        "zoom_chat:read:list_external_connections:admin",
        {
            "external_account_ref": _EXTERNAL_ACCOUNT_REF,
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": [
                    "joined_date",
                    "channel_name",
                    "account_name",
                    "users_from_your_account_count",
                    "external_users_from_this_account_count",
                    "external_users_from_other_accounts_count",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
        ("external_account_ref",),
    ),
    _cap(
        "zoom.list_external_account_direct_chats",
        "List direct chats with users of one external account",
        "zoom_chat:read:list_external_connections:admin",
        {
            "external_account_ref": _EXTERNAL_ACCOUNT_REF,
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": [
                    "joined_date",
                    "external_user_name",
                    "chats_owned_by_your_account_count",
                    "direct_messages_with_unique_users_in_your_account_count",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
        ("external_account_ref",),
    ),
    _cap(
        "zoom.list_external_chat_users",
        "List external users who chat with the account's users",
        "zoom_chat:read:list_external_connections:admin",
        {
            "keyword": {
                "type": "string",
                "description": "Optional keyword used to narrow the results.",
            },
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": [
                    "initial_connection_date",
                    "external_user_name",
                    "external_account_name",
                    "chats_owned_by_your_account_count",
                    "direct_messages_with_unique_users_in_your_account_count",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
    ),
    _cap(
        "zoom.list_external_user_channels",
        "List chat channels shared with one external user",
        "zoom_chat:read:list_external_connections:admin",
        {
            "member_id": _MEMBER_ID,
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": ["joined_date", "channel_name", "invited_by_user_name"],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
        ("member_id",),
    ),
    _cap(
        "zoom.list_external_user_direct_chats",
        "List the account users an external contact has direct chats with",
        "zoom_chat:read:list_external_connections:admin",
        {
            "member_id": _MEMBER_ID,
            "sort_by": {
                "type": "string",
                "description": "The field used to sort results.",
                "enum": ["joined_date", "internal_user_name"],
            },
            "sort_order": {
                "type": "string",
                "description": "The sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "The maximum number of items to return on this page.",
            },
        },
        ("member_id",),
    ),
    _cap(
        "zoom.list_internal_chat_users_with_external",
        "List internal users who chat with external users",
        "zoom_chat:read:list_external_connections:admin",
        {
            "keyword": {
                "type": "string",
                "description": "Optional keyword used to narrow the results.",
            },
            "sort_by": {
                "type": "string",
                "description": "The field used to sort results.",
                "enum": [
                    "initial_connection_date",
                    "internal_user_name",
                    "chats_owned_by_external_accounts_count",
                    "direct_messages_with_unique_external_users_count",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "The sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "The maximum number of items to return on this page.",
            },
        },
    ),
    _cap(
        "zoom.list_internal_user_external_channels",
        "List external chat channels one internal user belongs to",
        "zoom_chat:read:list_external_connections:admin",
        {
            "user_id": _CHAT_USER_ID,
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": [
                    "joined_date",
                    "channel_name",
                    "account_name",
                    "invited_by_user_name",
                ],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
    ),
    _cap(
        "zoom.list_internal_user_external_direct_chats",
        "List the external contacts an account user has direct chats with",
        "zoom_chat:read:list_external_connections:admin",
        {
            "user_id": _CHAT_USER_ID,
            "sort_by": {
                "type": "string",
                "description": "Field used to sort results.",
                "enum": ["joined_date", "external_user_name", "external_account_name"],
            },
            "sort_order": {
                "type": "string",
                "description": "Sort direction.",
                "enum": ["asc", "desc"],
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of items to return on this page.",
            },
        },
    ),
    _cap(
        "zoom.get_chat_file",
        "Get metadata for a chat file",
        "team_chat:read:file:admin",
        {
            "file_id": {
                "type": "string",
                "description": "Chat file ID from the files in a chat message.",
            }
        },
        ("file_id",),
    ),
    _cap(
        "zoom.delete_chat_file",
        "Permanently remove a file shared in Team Chat",
        "team_chat:delete:file:admin",
        {
            "file_id": {
                "type": "string",
                "description": "Chat file ID from the files in a chat message.",
            }
        },
        ("file_id",),
        destructive=True,
    ),
    _cap(
        "zoom.pin_chat_channel_message",
        "Pin or unpin a message in a chat channel",
        "team_chat:update:pin_message",
        {
            "channel_id": {
                "type": "string",
                "description": "The channel's unique identifier.",
            },
            "message_id": {
                "type": "string",
                "description": "The unique identifier of the message.",
            },
            "method": {
                "type": "string",
                "description": "pin or unpin the message.",
                "enum": ["pin", "unpin"],
            },
        },
        ("channel_id", "message_id", "method"),
        destructive=True,
    ),
    _cap(
        "zoom.list_pinned_chat_messages",
        "List the pinned message history of a chat channel",
        "team_chat:read:list_pinned_messages",
        {
            "channel_id": _CHANNEL_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_history": {
                "type": "boolean",
                "description": "If the value is true, the query result includes pinned history messages.",
            },
        },
        ("channel_id",),
    ),
    _cap(
        "zoom.get_forwarded_chat_message",
        "Get the original message behind a forwarded Team Chat message",
        "team_chat:read:user_message:admin",
        {
            "forward_id": {
                "type": "string",
                "description": "Forward ID from a forwarded message in list_chat_messages.",
            }
        },
        ("forward_id",),
    ),
    _cap(
        "zoom.list_chat_bookmarks",
        "List the authenticated user's bookmarked chat messages",
        "team_chat:read:list_bookmarks",
        {
            "to_contact": {
                "type": "string",
                "description": "Only include bookmarks in the chat with this contact's email, user ID or member ID.",
            },
            "to_channel": {
                "type": "string",
                "description": "Only include bookmarks in this channel, from list_user_chat_channels.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.update_chat_bookmark",
        "Bookmark or unbookmark a chat message",
        "team_chat:update:bookmark",
        {
            "message_id": {
                "type": "string",
                "description": "The unique identifier of the message.",
            },
            "action": {
                "type": "string",
                "description": "add_bookmark to bookmark the message, remove_bookmark to remove it.",
                "enum": ["add_bookmark", "remove_bookmark"],
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
        },
        ("message_id", "action"),
        destructive=True,
    ),
    _cap(
        "zoom.list_scheduled_chat_messages",
        "List the authenticated user's scheduled chat messages",
        "team_chat:read:list_scheduled_messages",
        {
            "to_contact": {
                "type": "string",
                "description": "The email address, user ID, or member ID of the person to whom the draft message will be sent.",
            },
            "to_channel": {
                "type": "string",
                "description": "The channel ID to whom the draft message will be sent.",
            },
            "next_page_token": _NEXT_PAGE_TOKEN,
            "page_size": _PAGE_SIZE,
        },
    ),
    _cap(
        "zoom.delete_scheduled_chat_message",
        "Cancel a Team Chat message that is scheduled but not yet sent",
        "team_chat:delete:scheduled_message",
        {
            "draft_id": {
                "type": "string",
                "description": "Scheduled message draft ID from list_scheduled_chat_messages.",
                "x-enum-from": "zoom.list_scheduled_chat_messages",
            },
            "to_contact": {
                "type": "string",
                "description": "The email address, user ID, or member ID of the person to whom the draft message will be sent.",
            },
            "to_channel": {
                "type": "string",
                "description": "The channel ID where the draft message will be sent.",
            },
        },
        ("draft_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_messages",
        "List a user's chat messages with a contact or in a channel",
        "team_chat:read:list_user_messages:admin",
        {
            "user_id": _USER_ID,
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact to list messages with.",
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID to list messages from, from list_user_chat_channels.",
            },
            "date": {
                "type": "string",
                "description": "The query date from which to retrieve the chat messages.",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_deleted_and_edited_message": {
                "type": "boolean",
                "description": "Set to true to include deleted and edited messages.",
            },
            "search_type": {
                "type": "string",
                "description": "Search messages or files when search_key is set.",
                "enum": ["message", "file"],
            },
            "search_key": {
                "type": "string",
                "description": "The query string for messages or files, up to 256 characters.",
            },
            "exclude_child_message": {
                "type": "boolean",
                "description": "This parameter excludes returning all child messages in a chat.",
            },
            "download_file_formats": {
                "type": "string",
                "description": "This field returns the download URL in the specified format for different types of files.",
                "enum": ["audio/mp4"],
            },
        },
    ),
    _cap(
        "zoom.send_chat_message",
        "Send a chat message to a contact or channel",
        "team_chat:write:user_message:admin",
        {
            "user_id": _USER_ID,
            "message": {"type": "string", "description": "The message to be sent."},
            "at_items": {
                "type": "array",
                "description": "The chat mentions object.",
                "items": {"type": "object"},
            },
            "file_ids": {
                "type": "array",
                "description": "A list of the file IDs to send.",
                "items": {"type": "string"},
            },
            "interactive_cards": {
                "type": "array",
                "description": "A list of the interactive card to send.",
                "items": {"type": "object"},
            },
            "reply_main_message_id": {
                "type": "string",
                "description": "Message ID of the thread's first message, to send as a reply.",
            },
            "rich_text": {
                "type": "array",
                "description": "The rich text formatting object.",
                "items": {"type": "object"},
            },
            "scheduled_time": {
                "type": "string",
                "description": "Send later at this time (yyyy-MM-ddTHH:mm:ssZ).",
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID to send to, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact to send to.",
            },
        },
        ("message",),
        destructive=True,
    ),
    _cap(
        "zoom.get_chat_message",
        "Get a Team Chat message's text, sender, timestamps, files and reactions",
        "team_chat:read:user_message:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "download_file_formats": {
                "type": "string",
                "description": "For different types of files, this field returns the download URL in the specified format.",
                "enum": ["audio/mp4"],
            },
        },
        ("message_id",),
    ),
    _cap(
        "zoom.update_chat_message",
        "Edit a chat message",
        "team_chat:update:user_message:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "file_ids": {
                "type": "array",
                "description": "A list of the file IDs to update.",
                "items": {"type": "string"},
            },
            "interactive_cards": {
                "type": "array",
                "description": "A list of the interactive cards to update.",
                "items": {"type": "object"},
            },
            "message": {"type": "string", "description": "The edited message."},
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_chat_message",
        "Permanently remove a Team Chat message for every participant",
        "team_chat:delete:user_message:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.react_to_chat_message",
        "Add or remove an emoji reaction on a chat message",
        "team_chat:update:message_emoji:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "action": {
                "type": "string",
                "description": "add to add the emoji reaction, remove to take it off.",
                "enum": ["add", "remove"],
            },
            "custom_emoji": {
                "type": "boolean",
                "description": "If set to true, you will need to provide the custom_emoji_id field.",
            },
            "custom_emoji_id": {
                "type": "string",
                "description": "The custom emoji file's ID where you react the message.",
            },
            "emoji": {
                "type": "string",
                "description": "The emoji's unicode value, in UTF-32 format.",
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.mark_chat_message",
        "Mark a chat message as read or unread",
        "team_chat:update:message_status:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "action": {
                "type": "string",
                "description": "read or unread.",
                "enum": ["read", "unread"],
            },
            "timestamp": {
                "type": "integer",
                "description": "The marking message's timestamp.",
            },
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_chat_message_thread",
        "Get the replies in a chat message thread",
        "team_chat:read:thread_message:admin",
        {
            "user_id": _USER_ID,
            "message_id": _MESSAGE_ID,
            "to_channel": {
                "type": "string",
                "description": "Channel ID the message was sent in, from list_user_chat_channels.",
            },
            "to_contact": {
                "type": "string",
                "description": "Email, user ID or member ID of the contact the message was sent to.",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "limit": {
                "type": "integer",
                "description": "This field limits the number of replies returned.",
            },
            "sort": {
                "type": "string",
                "description": "This field can be designated as desc or asc, and is sorted by the reply time.",
                "enum": ["desc", "asc"],
            },
            "need_main_message": {
                "type": "boolean",
                "description": "Whether the main message is needed.",
            },
            "need_emoji": {
                "type": "boolean",
                "description": "Whether the emoji is needed.",
            },
            "need_attachment": {
                "type": "boolean",
                "description": "Whether the attachments are needed.",
            },
            "need_rich_text": {
                "type": "boolean",
                "description": "Whether rich text is needed.",
            },
            "need_at_items": {
                "type": "boolean",
                "description": "Whether the @(at) items are needed.",
            },
        },
        ("message_id", "from_date"),
    ),
    _cap(
        "zoom.migrate_chat_channel_members",
        "Add migrated members to a migrated chat channel",
        "team_chat:write:migrate_channel_members:admin",
        {
            "channel_id": _CHANNEL_ID,
            "members": {
                "type": "array",
                "description": "The members to be added to the migrated channel.",
                "items": {"type": "object"},
            },
        },
        ("channel_id", "members"),
        destructive=True,
    ),
    _cap(
        "zoom.migrate_chat_channel_tab",
        "Add a migrated tab to a chat channel",
        "team_chat:write:migrate_channel_tab:admin",
        {
            "channel_id": _CHANNEL_ID,
            "name": {
                "type": "string",
                "description": "The display name of the migrated channel tab.",
            },
            "web_link": {
                "type": "string",
                "description": "The HTTPS URL opened by the migrated channel tab.",
            },
        },
        ("channel_id", "name", "web_link"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_migrated_chat_channel_tab",
        "Remove a tab that a migration added to a chat channel",
        "team_chat:delete:channel_tab:admin",
        {
            "channel_id": _CHANNEL_ID,
            "tab_id": {
                "type": "string",
                "description": "Tab ID returned by migrate_chat_channel_tab.",
            },
        },
        ("channel_id", "tab_id"),
        destructive=True,
    ),
    _cap(
        "zoom.migrate_chat_reactions",
        "Import emoji reactions for migrated chat messages",
        "team_chat:write:migrate_chat_message_reactions:admin",
        {
            "reactions": {
                "type": "array",
                "description": "Reactions to import, up to five users' emojis per call.",
                "items": {"type": "object"},
            }
        },
        ("reactions",),
        destructive=True,
    ),
    _cap(
        "zoom.get_migrated_chat_channel_ids",
        "Map source platform channel IDs to migrated Zoom channel IDs",
        "team_chat:read:migrated_channels:admin",
        {
            "origin_platform": {
                "type": "string",
                "description": "The chat platform that was migrated to Zoom.",
                "enum": ["slack"],
            },
            "origin_team_id": {
                "type": "string",
                "description": "The migrated team ID.",
            },
            "origin_channel_ids": {
                "type": "string",
                "description": "The list of channel IDs migrated from the original platform.",
            },
        },
        ("origin_platform", "origin_team_id", "origin_channel_ids"),
    ),
    _cap(
        "zoom.get_migrated_chat_user_ids",
        "Map source platform user IDs to Zoom user IDs",
        "team_chat:read:migrated_users:admin",
        {
            "origin_platform": {
                "type": "string",
                "description": "The chat platform that was migrated to Zoom.",
                "enum": ["slack"],
            },
            "origin_team_id": {
                "type": "string",
                "description": "The migrated team ID.",
            },
            "origin_user_ids": {
                "type": "string",
                "description": "The list of user IDs migrated from the original platform.",
            },
        },
        ("origin_platform", "origin_user_ids"),
    ),
    _cap(
        "zoom.migrate_chat_messages",
        "Import chat messages from another platform",
        "team_chat:write:migrate_chat_messages:admin",
        {
            "messages": {
                "type": "array",
                "description": "The messages to be migrated.",
                "items": {"type": "object"},
            }
        },
        ("messages",),
        destructive=True,
    ),
    _cap(
        "zoom.migrate_shared_space",
        "Import a shared space from another platform",
        "team_chat:write:migrate_shared_spaces:admin",
        {
            "created_time": {
                "type": "string",
                "description": "The creation date and time of the migrated shared space.",
            },
            "owner": {
                "type": "string",
                "description": "The user ID or member ID of the shared space owner being migrated.",
            },
            "space_name": {
                "type": "string",
                "description": "The name of the shared space being migrated.",
            },
            "description": {
                "type": "string",
                "description": "The description of the shared space being migrated.",
            },
            "members": {
                "type": "array",
                "description": "The list of members of the shared space being migrated.",
                "items": {"type": "object"},
            },
            "metadata": {
                "type": "object",
                "description": "Additional metadata for the migrated shared space.",
            },
            "space_options": {
                "type": "object",
                "description": "The settings of the shared space being migrated.",
            },
        },
        ("created_time", "owner", "space_name"),
        destructive=True,
    ),
    _cap(
        "zoom.migrate_chat_channel",
        "Import a chat channel from another platform",
        "team_chat:write:migrate_a_chat_channel:admin",
        {
            "owner": {
                "type": "string",
                "description": "User ID or member ID of the migrated channel's owner.",
            },
            "created_time": {
                "type": "string",
                "description": "The creation date and time of the migrated channel.",
            },
            "members": {
                "type": "array",
                "description": "The list of members of the channel being migrated.",
                "items": {"type": "object"},
            },
            "name": {
                "type": "string",
                "description": "The name of the channel being migrated.",
            },
            "type": {
                "type": "integer",
                "description": "The type of the channel being migrated.",
                "enum": [2, 3, 4],
            },
            "shared_space": {
                "type": "object",
                "description": "The migrated shared space to add this migrated channel to.",
            },
        },
        ("owner", "created_time", "members", "name", "type"),
        destructive=True,
    ),
    _cap(
        "zoom.create_chat_reminder",
        "Set a reminder on a chat message",
        "team_chat:write:reminder",
        {
            "message_id": _MESSAGE_ID,
            "delay_seconds": {
                "type": "integer",
                "description": "This field enables you to delay a notification reminder by seconds.",
            },
            "remind_time": {
                "type": "string",
                "description": "The message reminder time in yyyy-MM-dd'T'HH:mm:ss'Z' format to remind the user.",
            },
            "reminder_note": {
                "type": "string",
                "description": "The note of the reminder.",
            },
            "to_channel": {
                "type": "string",
                "description": "The ID of the Zoom channel where you set the reminder.",
            },
            "to_contact": {
                "type": "string",
                "description": "The email address of the Zoom contact to whom you set the reminder.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_chat_reminder",
        "Delete the reminder on a chat message",
        "team_chat:delete:reminder",
        {
            "message_id": _MESSAGE_ID,
            "to_contact": {
                "type": "string",
                "description": "The email address of the Zoom contact to whom you want to delete reminder.",
            },
            "to_channel": {
                "type": "string",
                "description": "The ID of the Zoom channel where you want to delete the reminder.",
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_reminders",
        "List the authenticated user's chat message reminders",
        "team_chat:read:list_reminders",
        {
            "to_contact": {
                "type": "string",
                "description": "The email address of the Zoom contact to whom you want to query reminders.",
            },
            "to_channel": {
                "type": "string",
                "description": "The ID of the Zoom channel where you want to query reminders.",
            },
            "next_page_token": _NEXT_PAGE_TOKEN,
            "page_size": _PAGE_SIZE,
        },
    ),
    _cap(
        "zoom.star_chat_session",
        "Star or unstar a chat channel or contact",
        "team_chat:update:chat_control:admin",
        {
            "user_id": _USER_ID,
            "method": {
                "type": "string",
                "description": "star or unstar the contact or channel.",
                "enum": ["star", "unstar"],
            },
            "params": {
                "type": "object",
                "description": 'Chat to star, as {"channel_id": ...} or {"contact_id": ...}.',
            },
        },
        ("method", "params"),
        destructive=True,
    ),
    _cap(
        "zoom.list_chat_sessions",
        "List a user's chat conversations and channels",
        "team_chat:read:list_user_sessions:admin",
        {
            "user_id": _USER_ID,
            "type": {
                "type": "string",
                "description": "The session queried by the chat type.",
                "enum": ["1:1", "groupchat"],
            },
            "search_star": {
                "type": "boolean",
                "description": "This field searches for starred groupchat and 1:1 chats.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
        },
    ),
    _cap(
        "zoom.list_chat_contacts",
        "List the authenticated user's chat contacts",
        "team_chat:read:list_contacts",
        {
            "type": {"type": "string", "description": "The type of contact."},
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.get_chat_contact",
        "Get one of the authenticated user's chat contacts",
        "team_chat:read:contact",
        {
            "contact": {
                "type": "string",
                "description": "Contact user ID, email or member ID from list_chat_contacts.",
                "x-enum-from": "zoom.list_chat_contacts",
            },
            "query_presence_status": {
                "type": "boolean",
                "description": "The presence status of the contact.",
            },
        },
        ("contact",),
    ),
    _cap(
        "zoom.search_company_contacts",
        "Search the account's company contacts",
        "contact:read:list_contacts:admin",
        {
            "search_key": {
                "type": "string",
                "description": "First name, last name or email address to search for.",
            },
            "query_presence_status": {
                "type": "boolean",
                "description": "Set to true to include each contact's presence status.",
            },
            "page_size": _PAGE_SIZE,
            "contact_types": {
                "type": "integer",
                "description": "Contact type to query, such as 1 for Zoom users or 8 for Zoom Rooms.",
            },
            "user_status": {
                "type": "string",
                "description": "Only include active or inactive users.",
                "enum": ["active", "inactive"],
            },
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.create_personal_contact",
        "Create a user-managed personal contact",
        "zoom_chat:write:personal_contact:admin",
        {
            "user_id": _USER_ID,
            "display_name": {"type": "string", "description": "The display name."},
            "personal_contact": {
                "type": "object",
                "description": "Properties specific to personal contacts.",
            },
            "email": {"type": "string", "description": "The contact's email address."},
            "phone_number": {
                "type": "string",
                "description": "The contact's primary phone number.",
            },
        },
        ("display_name", "personal_contact"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_personal_contact",
        "Delete a user-managed personal contact",
        "zoom_chat:delete:personal_contact:admin",
        {
            "user_id": _USER_ID,
            "contact_id": {
                "type": "string",
                "description": "Personal contact ID returned by create_personal_contact.",
            },
        },
        ("contact_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_personal_contact",
        "Update a user-managed personal contact",
        "zoom_chat:update:personal_contact:admin",
        {
            "user_id": _USER_ID,
            "contact_id": {
                "type": "string",
                "description": "Personal contact ID returned by create_personal_contact.",
            },
            "display_name": {"type": "string", "description": "The display name."},
            "email": {"type": "string", "description": "The contact's email address."},
            "personal_contact": {
                "type": "object",
                "description": "Properties specific to personal contacts.",
            },
            "phone_number": {
                "type": "string",
                "description": "The contact's primary phone number.",
            },
        },
        ("contact_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_im_groups",
        "List the account's IM directory groups",
        "contact_group:read:list_groups:admin",
        {},
    ),
    _cap(
        "zoom.create_im_group",
        "Create an IM directory group",
        "contact_group:write:group:admin",
        {
            "name": {
                "type": "string",
                "description": "Group name: must be unique to one account.",
            },
            "search_by_account": {
                "type": "boolean",
                "description": "Members can search for others under same account.",
            },
            "search_by_domain": {
                "type": "boolean",
                "description": "Members can search for others in the same email domain.",
            },
            "search_by_ma_account": {
                "type": "boolean",
                "description": "Members can search for others under same master account, including all sub accounts.",
            },
            "type": {
                "type": "string",
                "description": "normal, shared or restricted visibility of members within the group.",
                "enum": ["normal", "shared", "restricted"],
            },
        },
        destructive=True,
    ),
    _cap(
        "zoom.get_im_group",
        "Get an IM directory group",
        "contact_group:read:group:admin",
        {"group_id": _CHAT_GROUP_ID},
        ("group_id",),
    ),
    _cap(
        "zoom.delete_im_group",
        "Delete an IM directory group",
        "contact_group:delete:group:admin",
        {"group_id": _CHAT_GROUP_ID},
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_im_group",
        "Update an IM directory group",
        "contact_group:update:group:admin",
        {
            "group_id": _CHAT_GROUP_ID,
            "name": {"type": "string", "description": "The group name."},
            "search_by_account": {
                "type": "boolean",
                "description": "Members can search for others under same account.",
            },
            "search_by_domain": {
                "type": "boolean",
                "description": "Members can search for others in the same email domain.",
            },
            "search_by_ma_account": {
                "type": "boolean",
                "description": "Members can search for others under same master account, including all sub accounts.",
            },
            "type": {
                "type": "string",
                "description": "normal, shared or restricted visibility of members within the group.",
                "enum": ["normal", "shared", "restricted"],
            },
        },
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_im_group_members",
        "List the members of an IM directory group",
        "contact_group:read:list_members:admin",
        {
            "group_id": _CHAT_GROUP_ID,
            "page_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of records per page.",
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
        },
        ("group_id",),
    ),
    _cap(
        "zoom.add_im_group_members",
        "Add members to an IM directory group",
        "contact_group:write:member:admin",
        {
            "group_id": _CHAT_GROUP_ID,
            "members": {
                "type": "array",
                "description": "List of IM group members.",
                "items": {"type": "object"},
            },
        },
        ("group_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_im_group_member",
        "Remove a member from an IM directory group",
        "contact_group:delete:member:admin",
        {
            "group_id": _CHAT_GROUP_ID,
            "member_id": {
                "type": "string",
                "description": "Member ID from list_im_group_members.",
                "x-enum-from": "zoom.list_im_group_members",
            },
        },
        ("group_id", "member_id"),
        destructive=True,
    ),
    _cap(
        "zoom.send_chat_contact_invitation",
        "Invite people to become a user's chat contacts",
        "team_chat:write:contact_information:admin",
        {
            "user_id": _USER_ID,
            "email": {"type": "string", "description": "The invitee's email."},
            "message": {"type": "string", "description": "The message body."},
        },
        ("email",),
        destructive=True,
    ),
    _cap(
        "zoom.list_legal_hold_matters",
        "List the account's chat legal hold matters",
        "team_chat:read:list_legal_hold_matters:admin",
        {"page_size": _PAGE_SIZE, "next_page_token": _NEXT_PAGE_TOKEN},
    ),
    _cap(
        "zoom.create_legal_hold_matter",
        "Start preserving chosen users' Team Chat messages, optionally for a date range",
        "team_chat:write:legal_hold_matter:admin",
        {
            "identifiers": {
                "type": "array",
                "description": "A list of user's id or user's email for legal hold.",
                "items": {"type": "string"},
            },
            "matter_name": {
                "type": "string",
                "description": "The legal hold matter's name.",
            },
            "end_date": {
                "type": "string",
                "description": "The legal hold matter's end date.",
            },
            "start_date": {
                "type": "string",
                "description": "The legal hold matter's start date.",
            },
        },
        ("identifiers", "matter_name"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_legal_hold_matter",
        "Stop and remove a legal hold so its users' chats are no longer preserved",
        "team_chat:delete:legal_hold_matter:admin",
        {"matter_id": _MATTER_ID},
        ("matter_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_legal_hold_matter",
        "Rename a legal hold matter",
        "team_chat:update:legal_hold_matter:admin",
        {
            "matter_id": _MATTER_ID,
            "matter_name": {
                "type": "string",
                "description": "The new matter name for legal hold.",
            },
        },
        ("matter_id", "matter_name"),
        destructive=True,
    ),
    _cap(
        "zoom.list_legal_hold_files",
        "List the files held by a chat legal hold matter",
        "team_chat:read:list_legal_hold_matter_files:admin",
        {
            "matter_id": _MATTER_ID,
            "identifier": {
                "type": "string",
                "description": "The user's id or user's email to be legal check.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("matter_id", "identifier"),
    ),
    _cap(
        "zoom.get_chat_sessions_report",
        "Report chat sessions active in a date range",
        "report:read:list_chat_sessions:admin",
        {
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "include_reacted_sessions": {
                "type": "boolean",
                "description": "Set to true to include sessions whose messages got recent emoji reactions.",
            },
        },
        ("from_date", "to_date"),
    ),
    _cap(
        "zoom.get_chat_messages_report",
        "Report the messages in one chat session over a date range",
        "report:read:chat_session:admin",
        {
            "session_id": {
                "type": "string",
                "description": "Chat session ID from get_chat_sessions_report.",
                "x-enum-from": "zoom.get_chat_sessions_report",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "next_page_token": {
                "type": "string",
                "description": "Token from the previous response's next_page_token to fetch the next page.",
            },
            "page_size": {
                "type": "integer",
                "minimum": 1,
                "description": "Number of records per page.",
            },
            "include_fields": {
                "type": "string",
                "description": "Also return edited messages, deleted messages, or both.",
                "enum": [
                    "edited_messages",
                    "deleted_messages",
                    "edited_messages,deleted_messages",
                ],
            },
            "include_bot_message": {
                "type": "boolean",
                "description": "Whether to return the bot message.",
            },
            "include_reactions": {
                "type": "boolean",
                "description": "Whether to return the message reactions.",
            },
            "query_all_modifications": {
                "type": "boolean",
                "description": "Set to true to filter edited or deleted messages by modification time.",
            },
            "include_custom_emoji_reactions": {
                "type": "boolean",
                "description": "Whether to return the message custom emoji reactions.",
            },
            "include_reaction_recent_changed": {
                "type": "boolean",
                "description": "This field specifies whether to include messages with updated (custom) emoji reactions.",
            },
        },
        ("session_id", "from_date", "to_date"),
    ),
    _cap(
        "zoom.list_shared_spaces",
        "List the authenticated user's shared spaces",
        "team_chat:read:list_shared_spaces:admin",
        {
            "next_page_token": _NEXT_PAGE_TOKEN,
            "page_size": _PAGE_SIZE,
            "user_id": {
                "type": "string",
                "description": "The user ID or email address of the user.",
            },
        },
    ),
    _cap(
        "zoom.create_shared_space",
        "Add a shared space that groups chat channels and members together",
        "team_chat:write:shared_space:admin",
        {
            "space_name": {"type": "string", "description": "The shared space's name."},
            "space_desc": {
                "type": "string",
                "description": "The description of the shared space.",
            },
            "space_members": {
                "type": "array",
                "description": "The members of the shared space.",
                "items": {"type": "object"},
            },
            "space_settings": {
                "type": "object",
                "description": "The settings of the shared space.",
            },
        },
        ("space_name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_shared_space",
        "Get a shared space's name, description, owner and settings",
        "team_chat:read:shared_space:admin",
        {"space_id": _SPACE_ID},
        ("space_id",),
    ),
    _cap(
        "zoom.delete_shared_space",
        "Remove a shared space for all of its members",
        "team_chat:delete:shared_space:admin",
        {"space_id": _SPACE_ID},
        ("space_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_shared_space",
        "Update a shared space's name or settings",
        "team_chat:update:shared_space:admin",
        {
            "space_id": _SPACE_ID,
            "space_desc": {
                "type": "string",
                "description": "The description of the shared space.",
            },
            "space_name": {
                "type": "string",
                "description": "The name of the shared space.",
            },
            "space_settings": {
                "type": "object",
                "description": "The settings of the shared space.",
            },
        },
        ("space_id",),
        destructive=True,
    ),
    _cap(
        "zoom.promote_shared_space_admins",
        "Promote shared space members to administrators",
        "team_chat:write:shared_space_administrators:admin",
        {
            "space_id": _SPACE_ID,
            "members": {
                "type": "array",
                "description": "The list of shared space members to be promoted to administrators.",
                "items": {"type": "object"},
            },
        },
        ("space_id", "members"),
        destructive=True,
    ),
    _cap(
        "zoom.demote_shared_space_admins",
        "Demote shared space administrators to members",
        "team_chat:delete:shared_space_administrators:admin",
        {
            "space_id": _SPACE_ID,
            "identifiers": {
                "type": "string",
                "description": "Comma separated user IDs or member IDs of the administrators to demote.",
            },
        },
        ("space_id", "identifiers"),
        destructive=True,
    ),
    _cap(
        "zoom.list_shared_space_channels",
        "List the chat channels grouped under a shared space",
        "team_chat:read:list_shared_space_channels:admin",
        {
            "space_id": _SPACE_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("space_id",),
    ),
    _cap(
        "zoom.move_shared_space_channels",
        "Move chat channels into or out of a shared space",
        "team_chat:update:shared_space_channels",
        {
            "space_id": _SPACE_ID,
            "channel_ids": {
                "type": "array",
                "description": "The IDs of channels requested to be moved in or out of the shared space.",
                "items": {"type": "string"},
            },
            "move_direction": {
                "type": "string",
                "description": "This field indicates whether to move in or out of the shared space.",
                "enum": ["move_into", "move_out"],
            },
        },
        ("space_id", "channel_ids", "move_direction"),
        destructive=True,
    ),
    _cap(
        "zoom.list_shared_space_members",
        "List a shared space's members with their roles",
        "team_chat:read:list_shared_space_members:admin",
        {
            "space_id": _SPACE_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "role": {
                "type": "string",
                "description": "The user's role.",
                "enum": ["all", "member", "owner", "admin"],
            },
            "status": {
                "type": "string",
                "description": "Whether to query active users or not.",
                "enum": ["all", "active", "inactive"],
            },
        },
        ("space_id",),
    ),
    _cap(
        "zoom.add_shared_space_members",
        "Put users into a shared space so they can see its channels",
        "team_chat:write:shared_space_members:admin",
        {
            "space_id": _SPACE_ID,
            "members": {
                "type": "array",
                "description": "The list of users to be added to the shared space.",
                "items": {"type": "object"},
            },
        },
        ("space_id", "members"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_shared_space_members",
        "Take users out of a shared space",
        "team_chat:delete:shared_space_members:admin",
        {
            "space_id": _SPACE_ID,
            "identifiers": {
                "type": "string",
                "description": "Comma separated user IDs or member IDs of the members to remove.",
            },
        },
        ("space_id", "identifiers"),
        destructive=True,
    ),
    _cap(
        "zoom.transfer_shared_space_owner",
        "Transfer ownership of a shared space",
        "team_chat:update:shared_space_owner:admin",
        {
            "space_id": _SPACE_ID,
            "identifier": {
                "type": "string",
                "description": "The user ID or member ID of the new shared space owner.",
            },
        },
        ("space_id", "identifier"),
        destructive=True,
    ),
]

_MAILBOX = {
    "default": "me",
    "description": "Mailbox email address, or me for the authenticated user's mailbox.",
    "type": "string",
}
_DRAFT_ID = {
    "description": "Draft ID from list_mail_drafts.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_drafts",
}
_LABEL_ID = {
    "description": "Label ID from list_mail_labels.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_labels",
}
_MAIL_MESSAGE_ID = {
    "description": "Email message ID from list_mail_messages.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_messages",
}
_DELEGATE_EMAIL = {
    "description": "Delegate email address from list_mail_delegates.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_delegates",
}
_FILTER_ID = {
    "description": "Filter ID from list_mail_filters.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_filters",
}
_THREAD_ID = {
    "description": "Thread ID from list_mail_threads.",
    "type": "string",
    "x-enum-from": "zoom.list_mail_threads",
}

MAIL_CAPABILITIES = [
    _cap(
        "zoom.list_mail_drafts",
        "List the draft emails in a Zoom Mail mailbox",
        "email:read:list_drafts:admin",
        {
            "email": _MAILBOX,
            "include_spam_trash": {
                "type": "boolean",
                "description": "Include messages from SPAM and TRASH in the results.",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of drafts to return.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "q": {
                "type": "string",
                "description": "Specify a server side elastic search query.",
            },
        },
    ),
    _cap(
        "zoom.create_mail_draft",
        "Create a draft email in a Zoom Mail mailbox",
        "email:write:draft:admin",
        {
            "email": _MAILBOX,
            "message": {
                "type": "object",
                "description": "The message content of the draft.",
            },
        },
        destructive=True,
    ),
    _cap(
        "zoom.send_mail_draft",
        "Send an existing draft email",
        "email:write:send_draft:admin",
        {
            "email": _MAILBOX,
            "id": {
                "type": "string",
                "description": "The immutable ID of the draft to identify which draft email will be used to send.",
            },
            "message": {
                "type": "object",
                "description": "The message content of the draft.",
            },
        },
        ("id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_draft",
        "Get a draft email",
        "email:read:draft:admin",
        {
            "email": _MAILBOX,
            "draft_id": _DRAFT_ID,
            "format": {
                "type": "string",
                "description": "The format to return the draft in.",
                "enum": ["full", "metadata", "raw", "minimal"],
            },
        },
        ("draft_id",),
    ),
    _cap(
        "zoom.update_mail_draft",
        "Replace the content of a draft email",
        "email:update:draft:admin",
        {
            "email": _MAILBOX,
            "draft_id": _DRAFT_ID,
            "message": {
                "type": "object",
                "description": "The full replacement draft, in the shape returned by get_mail_draft.",
            },
        },
        ("draft_id", "message"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_mail_draft",
        "Delete a draft email",
        "email:delete:draft:admin",
        {"email": _MAILBOX, "draft_id": _DRAFT_ID},
        ("draft_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_mail_history",
        "List changes to a mailbox since a history ID",
        "email:read:history:admin",
        {
            "email": _MAILBOX,
            "max_results": {
                "type": "integer",
                "description": "Maximum number of history events to return.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "start_history_id": {
                "type": "string",
                "description": "Returns history records after the specified startHistoryId.",
            },
            "history_types": {
                "type": "string",
                "description": "History types to be returned by the function.",
                "enum": [
                    "labelAdded",
                    "labelRemoved",
                    "messageAdded",
                    "messageDeleted",
                    "messageUpdated",
                    "messageImported",
                    "messageImportedNew",
                    "settingAdded",
                    "settingUpdated",
                    "settingDeleted",
                    "delegateAdded",
                    "delegateDeleted",
                    "delegateUpdated",
                    "delegatorsAdded",
                    "delegatorsDeleted",
                    "delegatorsUpdated",
                ],
            },
            "exclude_history_types": {
                "type": "string",
                "description": "History types not to be returned by the function.",
                "enum": [
                    "labelAdded",
                    "labelRemoved",
                    "messageAdded",
                    "messageDeleted",
                    "messageUpdated",
                    "messageImported",
                    "messageImportedNew",
                    "settingAdded",
                    "settingUpdated",
                    "settingDeleted",
                    "delegateAdded",
                    "delegateDeleted",
                    "delegateUpdated",
                    "delegatorsAdded",
                    "delegatorsDeleted",
                    "delegatorsUpdated",
                ],
            },
            "label_id": {
                "type": "string",
                "description": "Only return messages with a label matching the ID.",
            },
        },
        ("start_history_id",),
    ),
    _cap(
        "zoom.list_mail_labels",
        "List the labels in a mailbox",
        "email:read:list_labels:admin",
        {
            "email": _MAILBOX,
            "format": {
                "type": "string",
                "description": "Enum value to control how much label information is returned.",
                "enum": ["full", "basic", "minimal"],
            },
        },
    ),
    _cap(
        "zoom.create_mail_label",
        "Create a label in a mailbox",
        "email:write:label:admin",
        {
            "email": _MAILBOX,
            "name": {"type": "string", "description": "The display name of the label."},
            "parent_id": {"type": "string", "description": "The parent label's ID."},
            "color": {
                "type": "object",
                "description": "The color to assign to the label.",
            },
            "label_list_visibility": {
                "type": "string",
                "description": "The visibility of the label in the label list in the Zoom Mail Client.",
                "enum": ["labelShow", "labelHide", "labelShowIfUnread"],
            },
            "message_list_visibility": {
                "type": "string",
                "description": "The visibility of messages with this label in the message list in the Zoom Mail client.",
                "enum": ["show", "hide"],
            },
        },
        ("name", "parent_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_label",
        "Get a mailbox label",
        "email:read:label:admin",
        {"email": _MAILBOX, "label_id": _LABEL_ID},
        ("label_id",),
    ),
    _cap(
        "zoom.replace_mail_label",
        "Replace a mailbox label",
        "email:update:label:admin",
        {
            "email": _MAILBOX,
            "label_id": _LABEL_ID,
            "name": {"type": "string", "description": "The display name of the label."},
            "parent_id": {"type": "string", "description": "The parent label's ID."},
            "color": {
                "type": "object",
                "description": "The color to assign to the label.",
            },
            "label_list_visibility": {
                "type": "string",
                "description": "The visibility of the label in the label list in the Zoom Mail Client.",
                "enum": ["labelShow", "labelHide", "labelShowIfUnread"],
            },
            "message_list_visibility": {
                "type": "string",
                "description": "The visibility of messages with this label in the message list in the Zoom Mail Client.",
                "enum": ["show", "hide"],
            },
        },
        ("label_id", "name", "parent_id"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_mail_label",
        "Delete a mailbox label",
        "email:delete:label:admin",
        {"email": _MAILBOX, "label_id": _LABEL_ID},
        ("label_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_mail_label",
        "Change some fields of a mailbox label",
        "email:update:label:admin",
        {
            "email": _MAILBOX,
            "label_id": _LABEL_ID,
            "name": {"type": "string", "description": "The display name of the label."},
            "parent_id": {"type": "string", "description": "Parent label's ID."},
            "color": {
                "type": "object",
                "description": "The color to assign to the label.",
            },
            "label_list_visibility": {
                "type": "string",
                "description": "The visibility of the label in the label list in the Zoom Mail Client.",
                "enum": ["labelShow", "labelHide", "labelShowIfUnread"],
            },
            "message_list_visibility": {
                "type": "string",
                "description": "The visibility of messages with this label in the message list in the Zoom Mail Client.",
                "enum": ["show", "hide"],
            },
        },
        ("label_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_mailbox_profile",
        "Get a mailbox's profile and message counts",
        "email:read:profile:admin",
        {"email": _MAILBOX},
    ),
    _cap(
        "zoom.list_mail_messages",
        "List or search the emails in a mailbox",
        "email:read:list_msgs:admin",
        {
            "email": _MAILBOX,
            "max_results": {
                "type": "string",
                "description": "Maximum number of messages to return.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "label_ids": {
                "type": "string",
                "description": "Only include messages that have all of these label IDs.",
            },
            "q": {
                "type": "string",
                "description": "Only return messages matching the specified elastic search query.",
            },
            "include_spam_trash": {
                "type": "boolean",
                "description": "Whether to include messages from SPAM and TRASH in the results.",
            },
        },
    ),
    _cap(
        "zoom.create_mail_message",
        "Insert an email into a mailbox without sending it",
        "email:write:msg:admin",
        {
            "email": _MAILBOX,
            "deleted": {
                "type": "boolean",
                "description": "Mark the inserting email directly as TRASH if this query parameter is set to true.",
            },
            "raw": {
                "type": "string",
                "description": "The entire email message in an RFC 2822 formatted and base64url encoded string.",
            },
            "label_ids": {
                "type": "array",
                "description": "List of label IDs to set on the inserting message.",
                "items": {"type": "string"},
            },
        },
        ("raw",),
        destructive=True,
    ),
    _cap(
        "zoom.batch_delete_mail_messages",
        "Permanently delete several emails",
        "email:write:batch_delete_msgs:admin",
        {
            "email": _MAILBOX,
            "ids": {
                "type": "array",
                "description": "List of message IDs to delete.",
                "items": {"type": "string"},
            },
        },
        ("ids",),
        destructive=True,
    ),
    _cap(
        "zoom.batch_modify_mail_messages",
        "Add or remove labels on several emails",
        "email:write:batch_modify_msgs:admin",
        {
            "email": _MAILBOX,
            "ids": {
                "type": "array",
                "description": "List of message IDs to modify.",
                "items": {"type": "string"},
            },
            "add_label_ids": {
                "type": "array",
                "description": "List of label IDs to add on the messages.",
                "items": {"type": "string"},
            },
            "remove_label_ids": {
                "type": "array",
                "description": "List of label IDs to remove from the messages.",
                "items": {"type": "string"},
            },
        },
        ("ids",),
        destructive=True,
    ),
    _cap(
        "zoom.send_mail_message",
        "Send an email from a mailbox",
        "email:write:send_msg:admin",
        {
            "email": _MAILBOX,
            "raw": {
                "type": "string",
                "description": "The entire email message in an RFC 2822 formatted and base64url encoded string.",
            },
            "label_ids": {
                "type": "array",
                "description": "The list of label IDs to be applied on the message sent copy in the sender's mailbox.",
                "items": {"type": "string"},
            },
            "send_time": {
                "type": "string",
                "description": "Schedules the message to be sent at this specified time (epoch seconds).",
            },
        },
        ("raw",),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_message",
        "Get an email",
        "email:read:msg:admin",
        {
            "email": _MAILBOX,
            "message_id": _MAIL_MESSAGE_ID,
            "format": {
                "type": "string",
                "description": "The format to return the message with.",
                "enum": ["full", "minimal", "metadata", "raw"],
            },
            "metadata_headers": {
                "type": "string",
                "description": "When requested format is metadata, only include headers specified in this query parameter.",
            },
        },
        ("message_id",),
    ),
    _cap(
        "zoom.delete_mail_message",
        "Permanently delete an email",
        "email:delete:msg:admin",
        {"email": _MAILBOX, "message_id": _MAIL_MESSAGE_ID},
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.modify_mail_message",
        "Add or remove labels on an email",
        "email:write:modify_msg:admin",
        {
            "email": _MAILBOX,
            "message_id": _MAIL_MESSAGE_ID,
            "add_label_ids": {
                "type": "array",
                "description": "List of the label IDs to add to the message.",
                "items": {"type": "string"},
            },
            "remove_label_ids": {
                "type": "array",
                "description": "List of the label IDs to be removed from the message.",
                "items": {"type": "string"},
            },
        },
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.trash_mail_message",
        "Move an email to the trash folder",
        "email:write:trash_msg:admin",
        {"email": _MAILBOX, "message_id": _MAIL_MESSAGE_ID},
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.untrash_mail_message",
        "Move an email out of the trash folder",
        "email:write:untrash_msg:admin",
        {"email": _MAILBOX, "message_id": _MAIL_MESSAGE_ID},
        ("message_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_attachment",
        "Get an email attachment as base64url data",
        "email:read:attachment:admin",
        {
            "email": _MAILBOX,
            "message_id": _MAIL_MESSAGE_ID,
            "attachment_id": {
                "type": "string",
                "description": "Attachment ID from the message parts returned by get_mail_message.",
            },
        },
        ("message_id", "attachment_id"),
    ),
    _cap(
        "zoom.get_mail_vacation_setting",
        "Get a mailbox's vacation auto reply setting",
        "email:read:setting_vacation:admin",
        {"email": _MAILBOX},
    ),
    _cap(
        "zoom.update_mail_vacation_setting",
        "Change a mailbox's vacation auto reply setting",
        "email:update:setting_vacation:admin",
        {
            "email": _MAILBOX,
            "enable_auto_reply": {
                "type": "boolean",
                "description": "Flag that controls whether server automatically replies to messages.",
            },
            "enable_always_respond": {
                "type": "boolean",
                "description": "Flag that determines whether vacation responses are repeatedly sent to the same sender.",
            },
            "end_time": {
                "type": "string",
                "description": "An optional end time for sending auto-replies (epoch milliseconds).",
            },
            "end_time_iso": {
                "type": "string",
                "description": "An optional end time for sending auto-replies (ISO-8601 GMT timezone).",
            },
            "response_body_html": {
                "type": "string",
                "description": "Response body in HTML format.",
            },
            "response_body_plain_text": {
                "type": "string",
                "description": "Response body in plain text format.",
            },
            "response_subject": {
                "type": "string",
                "description": "Optional text to prepend to the subject line in vacation responses.",
            },
            "restrict_to_contacts": {
                "type": "boolean",
                "description": "Set to true to reply only to senders in the user's contacts.",
            },
            "restrict_to_domain": {
                "type": "boolean",
                "description": "Set to true to reply only to senders in the user's domain.",
            },
            "start_time": {
                "type": "string",
                "description": "An optional start time for sending auto-replies (epoch milliseconds).",
            },
            "start_time_iso": {
                "type": "string",
                "description": "An optional start time for sending auto-replies (ISO-8601 GMT timezone).",
            },
        },
        ("enable_auto_reply",),
        destructive=True,
    ),
    _cap(
        "zoom.list_mail_delegates",
        "List the delegates of a mailbox",
        "email:read:list_setting_delegates:admin",
        {"email": _MAILBOX},
    ),
    _cap(
        "zoom.add_mail_delegate",
        "Grant a delegate access to a mailbox",
        "email:write:setting_delegate:admin",
        {
            "email": _MAILBOX,
            "delegate_email": {
                "type": "string",
                "description": "Delegate's email address to be granted access to the mailbox.",
            },
            "delegate_access": {
                "type": "string",
                "description": "Indicates the access level for the delegate.",
                "enum": ["dlgreviewer", "dlgauthor", "dlgeditor"],
            },
        },
        ("delegate_email",),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_delegate",
        "Get a mailbox delegate",
        "email:read:setting_delegate:admin",
        {"email": _MAILBOX, "delegate_email": _DELEGATE_EMAIL},
        ("delegate_email",),
    ),
    _cap(
        "zoom.remove_mail_delegate",
        "Revoke a delegate's access to a mailbox",
        "email:delete:setting_delegate:admin",
        {"email": _MAILBOX, "delegate_email": _DELEGATE_EMAIL},
        ("delegate_email",),
        destructive=True,
    ),
    _cap(
        "zoom.list_mail_filters",
        "List a mailbox's email filters",
        "email:read:list_setting_filters:admin",
        {"email": _MAILBOX},
    ),
    _cap(
        "zoom.create_mail_filter",
        "Create an email filter in a mailbox",
        "email:write:setting_filter:admin",
        {
            "email": _MAILBOX,
            "action": {
                "type": "object",
                "description": "A set of actions to perform on a message.",
            },
            "criteria": {
                "type": "object",
                "description": "Matching criteria of the filter.",
            },
        },
        ("action", "criteria"),
        destructive=True,
    ),
    _cap(
        "zoom.get_mail_filter",
        "Get an email filter",
        "email:read:setting_filter:admin",
        {"email": _MAILBOX, "filter_id": _FILTER_ID},
        ("filter_id",),
    ),
    _cap(
        "zoom.delete_mail_filter",
        "Delete an email filter",
        "email:delete:setting_filter:admin",
        {"email": _MAILBOX, "filter_id": _FILTER_ID},
        ("filter_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_mail_threads",
        "List or search the email threads in a mailbox",
        "email:read:list_threads:admin",
        {
            "email": _MAILBOX,
            "include_spam_trash": {
                "type": "string",
                "description": "Whether or not to include threads from SPAM and TRASH folders in the results.",
                "enum": ["true", "false"],
            },
            "label_ids": {
                "type": "string",
                "description": "Only include threads whose messages have all of these label IDs.",
            },
            "max_results": {
                "type": "string",
                "description": "Maximum number of threads to return.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "q": {
                "type": "string",
                "description": "Only return threads matching the specified elastic search query.",
            },
        },
    ),
    _cap(
        "zoom.get_mail_thread",
        "Get an email thread and its messages",
        "email:read:thread:admin",
        {
            "email": _MAILBOX,
            "thread_id": _THREAD_ID,
            "format": {
                "type": "string",
                "description": "The format to return the messages in.",
                "enum": ["full", "metadata", "minimal"],
            },
            "metadata_headers": {
                "type": "string",
                "description": "When requested format is metadata, only include headers specified in this query parameter.",
            },
            "max_results": {
                "type": "string",
                "description": "Maximum number of thread messages to return.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
        },
        ("thread_id",),
    ),
    _cap(
        "zoom.delete_mail_thread",
        "Permanently delete an email thread",
        "email:delete:thread:admin",
        {"email": _MAILBOX, "thread_id": _THREAD_ID},
        ("thread_id",),
        destructive=True,
    ),
    _cap(
        "zoom.modify_mail_thread",
        "Add or remove labels on every email in a thread",
        "email:write:thread:admin",
        {
            "email": _MAILBOX,
            "thread_id": _THREAD_ID,
            "add_label_ids": {
                "type": "array",
                "description": "A list of IDs of labels to add to the thread messages.",
                "items": {"type": "string"},
            },
            "remove_label_ids": {
                "type": "array",
                "description": "A list of IDs of labels to remove from the thread messages.",
                "items": {"type": "string"},
            },
        },
        ("thread_id",),
        destructive=True,
    ),
    _cap(
        "zoom.trash_mail_thread",
        "Move an email thread to the trash folder",
        "email:write:trash_thread:admin",
        {"email": _MAILBOX, "thread_id": _THREAD_ID},
        ("thread_id",),
        destructive=True,
    ),
    _cap(
        "zoom.untrash_mail_thread",
        "Move an email thread out of the trash folder",
        "email:write:untrash_thread:admin",
        {"email": _MAILBOX, "thread_id": _THREAD_ID},
        ("thread_id",),
        destructive=True,
    ),
]

_CALENDAR_ID = {
    "description": "Calendar ID from list_calendar_list, or primary.",
    "type": "string",
    "x-enum-from": "zoom.list_calendar_list",
}
_ACL_ID = {
    "description": "Sharing rule ID from list_calendar_acl.",
    "type": "string",
    "x-enum-from": "zoom.list_calendar_acl",
}
_EVENT_ID = {
    "description": "Event ID from list_calendar_events.",
    "type": "string",
    "x-enum-from": "zoom.list_calendar_events",
}
_SETTING_ID = {
    "description": "Setting ID from list_calendar_settings.",
    "type": "string",
    "x-enum-from": "zoom.list_calendar_settings",
}

CALENDAR_CAPABILITIES = [
    _cap(
        "zoom.list_calendar_acl",
        "List the sharing rules of a Zoom Calendar",
        "calendar:read:list_acl:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "max_results": {
                "type": "integer",
                "description": "The maximum number of entries returned on one result page.",
            },
            "show_deleted": {
                "type": "boolean",
                "description": "Whether to include deleted ACLs in the result.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
        },
        ("calendar_id",),
    ),
    _cap(
        "zoom.create_calendar_acl",
        "Share a Zoom Calendar by adding a sharing rule",
        "calendar:write:acl:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "role": {
                "type": "string",
                "description": "The role assigned to the scope.",
                "enum": ["none", "freeBusyReader", "reader", "writer", "owner"],
            },
            "scope": {
                "type": "object",
                "description": "The extent to which calendar access is granted by this ACL rule.",
            },
        },
        ("calendar_id", "role", "scope"),
        destructive=True,
    ),
    _cap(
        "zoom.get_calendar_acl",
        "Get a calendar sharing rule",
        "calendar:read:acl:admin",
        {"calendar_id": _CALENDAR_ID, "acl_id": _ACL_ID},
        ("calendar_id", "acl_id"),
    ),
    _cap(
        "zoom.delete_calendar_acl",
        "Delete a calendar sharing rule",
        "calendar:delete:acl:admin",
        {"calendar_id": _CALENDAR_ID, "acl_id": _ACL_ID},
        ("calendar_id", "acl_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_calendar_acl",
        "Change a calendar sharing rule",
        "calendar:update:acl:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "acl_id": _ACL_ID,
            "role": {
                "type": "string",
                "description": "The role assigned to the scope.",
                "enum": ["none", "freeBusyReader", "reader", "writer", "owner"],
            },
            "scope": {
                "type": "object",
                "description": "The extent to which calendar access is granted by this ACL rule.",
            },
        },
        ("calendar_id", "acl_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_calendar_list",
        "List the calendars in a user's calendar list",
        "calendar:read:list_calendar_lists",
        {
            "user_id": _USER_ID,
            "max_results": {
                "type": "integer",
                "description": "The maximum number of entries returned on one result page.",
            },
            "min_access_role": {
                "type": "string",
                "description": "The minimum access role for the user in the returned entries.",
                "enum": ["freeBusyReader", "reader", "writer", "owner"],
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "show_deleted": {
                "type": "boolean",
                "description": "Whether to include deleted calendar list entries in the result.",
            },
            "show_hidden": {
                "type": "boolean",
                "description": "Whether to show hidden entries.",
            },
        },
    ),
    _cap(
        "zoom.add_calendar_list_entry",
        "Add an existing calendar to a user's calendar list",
        "calendar:write:calendar_list",
        {
            "user_id": _USER_ID,
            "color_rgb_format": {
                "type": "boolean",
                "description": "This parameter must be set to true when the user wants to change the foreground or background color.",
            },
            "id": {"type": "string", "description": "The identifier of the calendar."},
            "access_role": {
                "type": "string",
                "description": "The effective access role that the authenticated user has on the calendar.",
                "enum": ["freeBusyReader", "reader", "writer", "owner"],
            },
            "background_color": {
                "type": "string",
                "description": "The main color of the calendar in the hexadecimal format.",
            },
            "color_id": {"type": "string", "description": "The color of the calendar."},
            "default_all_day_reminders": {
                "type": "array",
                "description": "The default reminders for all day events that the authenticated user has for this calendar.",
                "items": {"type": "object"},
            },
            "default_reminders": {
                "type": "array",
                "description": "The default reminders for non-all day events that the authenticated user has for this calendar.",
                "items": {"type": "object"},
            },
            "deleted": {
                "type": "boolean",
                "description": "Whether this calendar list entry has been deleted from the calendar list.",
            },
            "description": {
                "type": "string",
                "description": "The description of the calendar.",
            },
            "foreground_color": {
                "type": "string",
                "description": "The foreground color of the calendar in the hexadecimal format.",
            },
            "hidden": {
                "type": "boolean",
                "description": "Whether the calendar has been hidden from the list.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the calendar as free-form text.",
            },
            "notification_settings": {
                "type": "object",
                "description": "The notifications that the authenticated user is receiving for this calendar.",
            },
            "primary": {
                "type": "boolean",
                "description": "Whether the calendar is the primary calendar of the authenticated user.",
            },
            "selected": {
                "type": "boolean",
                "description": "Whether the calendar content shows up in the calendar UI.",
            },
            "summary": {"type": "string", "description": "The title of the calendar."},
            "summary_override": {
                "type": "string",
                "description": "The summary that the authenticated user has set for this calendar.",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone of the calendar.",
            },
        },
        ("id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_calendar_list_entry",
        "Get a calendar from a user's calendar list",
        "calendar:read:calendar_list",
        {"user_id": _USER_ID, "calendar_id": _CALENDAR_ID},
        ("calendar_id",),
    ),
    _cap(
        "zoom.remove_calendar_list_entry",
        "Remove a calendar from a user's calendar list",
        "calendar:delete:calendar_list",
        {"user_id": _USER_ID, "calendar_id": _CALENDAR_ID},
        ("calendar_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_calendar_list_entry",
        "Change how a calendar appears in a user's calendar list",
        "calendar:update:calendar_list",
        {
            "user_id": _USER_ID,
            "calendar_id": _CALENDAR_ID,
            "color_rgb_format": {
                "type": "boolean",
                "description": "This parameter must be set to true when user wants to change the foreground or background color.",
            },
            "id": {"type": "string", "description": "The identifier of the calendar."},
            "access_role": {
                "type": "string",
                "description": "The effective access role that the authenticated user has on the calendar.",
                "enum": ["freeBusyReader", "reader", "writer", "owner"],
            },
            "background_color": {
                "type": "string",
                "description": "The main color of the calendar in the hexadecimal format.",
            },
            "color_id": {"type": "string", "description": "The color of the calendar."},
            "default_all_day_reminders": {
                "type": "array",
                "description": "The default reminders for all day events that the authenticated user has for this calendar.",
                "items": {"type": "object"},
            },
            "default_reminders": {
                "type": "array",
                "description": "The default reminders for non-all day events that the authenticated user has for this calendar.",
                "items": {"type": "object"},
            },
            "deleted": {
                "type": "boolean",
                "description": "Whether this calendar list entry has been deleted from the calendar list.",
            },
            "description": {
                "type": "string",
                "description": "The description of the calendar.",
            },
            "foreground_color": {
                "type": "string",
                "description": "The foreground color of the calendar in the hexadecimal format.",
            },
            "hidden": {
                "type": "boolean",
                "description": "Whether the calendar has been hidden from the list.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the calendar as free-form text.",
            },
            "notification_settings": {
                "type": "object",
                "description": "The notifications that the authenticated user is receiving for this calendar.",
            },
            "primary": {
                "type": "boolean",
                "description": "Whether the calendar is the primary calendar of the authenticated user.",
            },
            "selected": {
                "type": "boolean",
                "description": "Whether the calendar content shows up in the calendar UI.",
            },
            "summary": {"type": "string", "description": "The title of the calendar."},
            "summary_override": {
                "type": "string",
                "description": "The summary that the authenticated user has set for this calendar.",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone of the calendar.",
            },
        },
        ("calendar_id", "id"),
        destructive=True,
    ),
    _cap(
        "zoom.create_calendar",
        "Create a secondary Zoom Calendar",
        "calendar:write:calendar:admin",
        {"summary": {"type": "string", "description": "The title of the calendar."}},
        ("summary",),
        destructive=True,
    ),
    _cap(
        "zoom.get_calendar",
        "Get a Zoom Calendar's name, description, time zone and owner",
        "calendar:read:calendar:admin",
        {"calendar_id": _CALENDAR_ID},
        ("calendar_id",),
    ),
    _cap(
        "zoom.delete_calendar",
        "Delete a secondary Zoom Calendar",
        "calendar:delete:calendar:admin",
        {"calendar_id": _CALENDAR_ID},
        ("calendar_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_calendar",
        "Change a Zoom Calendar's name, description or time zone",
        "calendar:update:calendar:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "description": {
                "type": "string",
                "description": "The description of the calendar.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the calendar as free-form text.",
            },
            "summary": {"type": "string", "description": "The title of the calendar."},
            "time_zone": {
                "type": "string",
                "description": "The time zone of the calendar.",
            },
        },
        ("calendar_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_calendar_colors",
        "Get the color palette for calendars and events",
        "calendar:read:color:admin",
        {},
    ),
    _cap(
        "zoom.list_calendar_events",
        "List events on a Zoom Calendar in a time window, with paging",
        "calendar:read:list_events:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "max_results": {
                "type": "integer",
                "description": "The maximum number of events returned on one result page.",
            },
            "order_by": {
                "type": "string",
                "description": "The order of the events returned in the result.",
                "enum": ["startTime", "updated"],
            },
            "show_deleted": {
                "type": "boolean",
                "description": 'Whether to include deleted events (with status equals "cancelled") in the result.',
            },
            "single_events": {
                "type": "boolean",
                "description": "Set to true to expand recurring events into their individual occurrences.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "time_max": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's start time to filter by.",
            },
            "time_min": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's end time from which to filter.",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
            "sync_token": {
                "type": "string",
                "description": "The syncToken records the time of the last event list.",
            },
        },
        ("calendar_id",),
    ),
    _cap(
        "zoom.create_calendar_event",
        "Schedule an event on a Zoom Calendar with optional attendees and reminders",
        "calendar:write:event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "send_updates": {
                "type": "string",
                "description": "Whether to send notifications about the creation of the new event.",
                "enum": ["all", "externalOnly", "none"],
            },
            "end": {
                "type": "object",
                "description": "The (exclusive) end time of the event.",
            },
            "start": {
                "type": "object",
                "description": "The (inclusive) start time of the event.",
            },
            "attendees": {
                "type": "array",
                "description": "The attendees of the event.",
                "items": {"type": "object"},
            },
            "color_id": {"type": "string", "description": "The color of the event."},
            "description": {
                "type": "string",
                "description": "The description of the event.",
            },
            "guests_can_invite_others": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can invite others to the event.",
            },
            "guests_can_modify": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can modify the event.",
            },
            "guests_can_see_other_guests": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can see who the event's attendees are.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the event as free-form text.",
            },
            "recurrence": {
                "type": "array",
                "description": "The list of RRULE, EXRULE, RDATE and EXDATE lines for a recurring event.",
                "items": {"type": "string"},
            },
            "reminders": {
                "type": "object",
                "description": "The information about the event's reminders for the authenticated user.",
            },
            "status": {
                "type": "string",
                "description": "The status of the event.",
                "enum": ["confirmed", "tentative", "cancelled"],
            },
            "summary": {"type": "string", "description": "The title of the event."},
            "transparency": {
                "type": "string",
                "description": "Whether the event blocks time on the calendar.",
                "enum": ["opaque", "transparent"],
            },
            "visibility": {
                "type": "string",
                "description": "The visibility of the event.",
                "enum": ["default", "public", "private"],
            },
        },
        ("calendar_id", "end", "start"),
        destructive=True,
    ),
    _cap(
        "zoom.import_calendar_event",
        "Import a private copy of an existing event into a calendar",
        "calendar:write:import_event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "end": {
                "type": "object",
                "description": "The (exclusive) end time of the event.",
            },
            "start": {
                "type": "object",
                "description": "The (inclusive) start time of the event.",
            },
            "attendees": {
                "type": "array",
                "description": "The attendees of the event.",
                "items": {"type": "object"},
            },
            "color_id": {"type": "string", "description": "The color of the event."},
            "description": {
                "type": "string",
                "description": "Description of the event.",
            },
            "guests_can_invite_others": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can invite others to the event.",
            },
            "guests_can_modify": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can modify the event.",
            },
            "guests_can_see_other_guests": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can see who the event's attendees are.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the event as free-form text.",
            },
            "recurrence": {
                "type": "array",
                "description": "The list of RRULE, EXRULE, RDATE and EXDATE lines for a recurring event.",
                "items": {"type": "string"},
            },
            "reminders": {
                "type": "object",
                "description": "The information about the event's reminders for the authenticated user.",
            },
            "status": {
                "type": "string",
                "description": "The status of the event.",
                "enum": ["confirmed", "tentative", "cancelled"],
            },
            "summary": {"type": "string", "description": "The title of the event."},
            "transparency": {
                "type": "string",
                "description": "Whether the event blocks time on the calendar.",
                "enum": ["opaque", "transparent"],
            },
            "visibility": {
                "type": "string",
                "description": "The visibility of the event.",
                "enum": ["default", "public", "private"],
            },
        },
        ("calendar_id", "end", "start"),
        destructive=True,
    ),
    _cap(
        "zoom.quick_add_calendar_event",
        "Create a calendar event from a plain text description",
        "calendar:write:quick_add_event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "text": {
                "type": "string",
                "description": "The text that describes the event to be created.",
            },
            "send_updates": {
                "type": "string",
                "description": "The guests who should receive notifications about the creation of the new event.",
                "enum": ["all", "externalOnly", "none"],
            },
        },
        ("calendar_id", "text"),
        destructive=True,
    ),
    _cap(
        "zoom.get_calendar_event",
        "Get a Zoom Calendar event's time, attendees, location and recurrence",
        "calendar:read:event:admin",
        {"calendar_id": _CALENDAR_ID, "event_id": _EVENT_ID},
        ("calendar_id", "event_id"),
    ),
    _cap(
        "zoom.delete_calendar_event",
        "Remove an event from a Zoom Calendar, optionally emailing its attendees",
        "calendar:delete:event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "event_id": _EVENT_ID,
            "send_updates": {
                "type": "string",
                "description": "Whether to send notifications about the deletion of the event.",
                "enum": ["all", "externalOnly", "none"],
            },
        },
        ("calendar_id", "event_id"),
        destructive=True,
    ),
    _cap(
        "zoom.update_calendar_event",
        "Change some fields of a calendar event",
        "calendar:update:event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "event_id": _EVENT_ID,
            "send_updates": {
                "type": "string",
                "description": "The guests who should receive notifications about the event update.",
                "enum": ["all", "externalOnly", "none"],
            },
            "end": {
                "type": "object",
                "description": "The (exclusive) end time of the event.",
            },
            "start": {
                "type": "object",
                "description": "The (inclusive) start time of the event.",
            },
            "attendees": {
                "type": "array",
                "description": "The attendees of the event.",
                "items": {"type": "object"},
            },
            "color_id": {"type": "string", "description": "The color of the event."},
            "description": {
                "type": "string",
                "description": "The description of the event.",
            },
            "guests_can_invite_others": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can invite others to the event.",
            },
            "guests_can_modify": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can modify the event.",
            },
            "guests_can_see_other_guests": {
                "type": "boolean",
                "description": "Whether attendees other than the organizer can see who the event's attendees are.",
            },
            "location": {
                "type": "string",
                "description": "The geographic location of the event as free-form text.",
            },
            "recurrence": {
                "type": "array",
                "description": "The list of RRULE, EXRULE, RDATE and EXDATE lines for a recurring event.",
                "items": {"type": "string"},
            },
            "reminders": {
                "type": "object",
                "description": "The information about the event's reminders for the authenticated user.",
            },
            "status": {
                "type": "string",
                "description": "The status of the event.",
                "enum": ["confirmed", "tentative", "cancelled"],
            },
            "summary": {"type": "string", "description": "The title of the event."},
            "transparency": {
                "type": "string",
                "description": "Whether the event blocks time on the calendar.",
                "enum": ["opaque", "transparent"],
            },
            "visibility": {
                "type": "string",
                "description": "The visibility of the event.",
                "enum": ["default", "public", "private"],
            },
        },
        ("calendar_id", "event_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_calendar_event_instances",
        "List the occurrences of a recurring calendar event",
        "calendar:read:instance_event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "event_id": _EVENT_ID,
            "max_results": {
                "type": "integer",
                "description": "The maximum number of events returned on one result page.",
            },
            "show_deleted": {
                "type": "boolean",
                "description": 'Whether to include deleted events (with status equals "cancelled") in the result.',
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
            "time_max": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's start time to filter by.",
            },
            "time_min": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's end time to filter by.",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
        },
        ("calendar_id", "event_id"),
    ),
    _cap(
        "zoom.move_calendar_event",
        "Move a calendar event to another calendar",
        "calendar:write:move_event:admin",
        {
            "calendar_id": _CALENDAR_ID,
            "event_id": _EVENT_ID,
            "destination": {
                "type": "string",
                "description": "The calendar identifier of the target calendar where the event is to be moved.",
            },
            "send_updates": {
                "type": "string",
                "description": "Whether to send notifications about the creation of the new event.",
                "enum": ["all", "externalOnly", "none"],
            },
        },
        ("calendar_id", "event_id", "destination"),
        destructive=True,
    ),
    _cap(
        "zoom.query_calendar_free_busy",
        "Get busy time ranges for a set of calendars",
        "calendar:read:list_events:admin",
        {
            "time_max": {
                "type": "string",
                "description": "The end of the interval for the query.",
            },
            "time_min": {
                "type": "string",
                "description": "The start of the interval for the query.",
            },
            "calendar_expansion_max": {
                "type": "integer",
                "description": "The maximum number of calendars for which FreeBusy information is to be provided.",
            },
            "group_expansion_max": {
                "type": "integer",
                "description": "The maximum number of calendar identifiers to be provided for a single group.",
            },
            "items": {
                "type": "array",
                "description": "The list of calendars and/or groups to query.",
                "items": {"type": "object"},
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
        },
        ("time_max", "time_min"),
    ),
    _cap(
        "zoom.list_calendar_settings",
        "List a user's calendar settings",
        "calendar:read:list_settings",
        {
            "user_id": _USER_ID,
            "max_results": {
                "type": "integer",
                "description": "The maximum number of entries returned on one result page.",
            },
            "page_token": {
                "type": "string",
                "description": "Token from the previous response's nextPageToken to fetch the next page.",
            },
        },
    ),
    _cap(
        "zoom.get_calendar_setting",
        "Get one of a user's calendar settings",
        "calendar:read:setting",
        {"user_id": _USER_ID, "setting_id": _SETTING_ID},
        ("setting_id",),
    ),
    _cap(
        "zoom.update_calendar_setting",
        "Change one of a user's calendar settings",
        "calendar:update:setting:admin",
        {
            "user_id": _USER_ID,
            "setting_id": _SETTING_ID,
            "id": {"type": "string", "description": "The target setting ID to patch."},
            "value": {
                "type": "string",
                "description": "The target setting value to patch.",
            },
        },
        ("setting_id", "id", "value"),
        destructive=True,
    ),
]

_CLASSIFICATION_ID = {
    "description": "Classification label ID from list_whiteboard_classification_labels.",
    "type": "string",
    "x-enum-from": "zoom.list_whiteboard_classification_labels",
}
_WHITEBOARD_ID = {
    "description": "Whiteboard ID from list_whiteboards.",
    "type": "string",
    "x-enum-from": "zoom.list_whiteboards",
}
_PROJECT_ID = {
    "description": "Project ID from list_whiteboard_projects.",
    "type": "string",
    "x-enum-from": "zoom.list_whiteboard_projects",
}

WHITEBOARD_CAPABILITIES = [
    _cap(
        "zoom.list_whiteboard_sessions",
        "List whiteboard editing sessions in a date range",
        "whiteboard:read:list_sessions:admin",
        {
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
        },
    ),
    _cap(
        "zoom.list_whiteboard_session_activities",
        "List who did what and when during a whiteboard session",
        "whiteboard:read:session:admin",
        {
            "session_id": {
                "type": "string",
                "description": "Whiteboard session ID from list_whiteboard_sessions.",
                "x-enum-from": "zoom.list_whiteboard_sessions",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("session_id",),
    ),
    _cap(
        "zoom.list_whiteboard_classification_labels",
        "List the account's whiteboard classification labels",
        "whiteboard:read:list_classification_labels:admin",
        {},
    ),
    _cap(
        "zoom.create_whiteboard_classification_label",
        "Add a data classification label that whiteboards can be tagged with",
        "whiteboard:write:classification_labels:admin",
        {
            "color": {
                "type": "string",
                "description": "The hex color code for the label.",
            },
            "name": {
                "type": "string",
                "description": "The display name of the classification label.",
            },
            "sensitivity_level": {
                "type": "integer",
                "description": "The sensitivity rank of the label.",
            },
            "description": {
                "type": "string",
                "description": "A description of the classification label.",
            },
            "guideline_url": {
                "type": "string",
                "description": "URL to the classification guidelines document.",
            },
            "is_default": {
                "type": "boolean",
                "description": "Whether this is the default label for new whiteboards.",
            },
        },
        ("color", "name", "sensitivity_level"),
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard_classification_label",
        "Get a whiteboard classification label's name, color and sensitivity level",
        "whiteboard:read:classification_labels:admin",
        {"classification_id": _CLASSIFICATION_ID},
        ("classification_id",),
    ),
    _cap(
        "zoom.delete_whiteboard_classification_label",
        "Remove a classification label so whiteboards can no longer use it",
        "whiteboard:delete:classification_labels:admin",
        {"classification_id": _CLASSIFICATION_ID},
        ("classification_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_whiteboard_classification_label",
        "Change a whiteboard classification label's name, color or sensitivity level",
        "whiteboard:update:classification_labels:admin",
        {
            "classification_id": _CLASSIFICATION_ID,
            "color": {
                "type": "string",
                "description": "Hex color code for the label (e.g., #FF0000 for red).",
            },
            "description": {
                "type": "string",
                "description": "A description of what this classification label represents.",
            },
            "guideline_url": {
                "type": "string",
                "description": "HTTPS URL linking to classification guidelines or policies.",
            },
            "is_default": {
                "type": "boolean",
                "description": "Whether this label should be automatically applied to new whiteboards.",
            },
            "name": {
                "type": "string",
                "description": "The display name of the classification label.",
            },
            "sensitivity_level": {
                "type": "integer",
                "description": "The sensitivity rank of the label.",
            },
        },
        ("classification_id",),
        destructive=True,
    ),
    _cap(
        "zoom.apply_whiteboard_classification",
        "Apply a classification label to a whiteboard",
        "whiteboard:update:whiteboard_classification:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "classification_id": {
                "type": "string",
                "description": "The unique identifier of the classification label to apply.",
            },
        },
        ("whiteboard_id", "classification_id"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_whiteboard_classification",
        "Remove the classification label from a whiteboard",
        "whiteboard:delete:whiteboard_classification:admin",
        {"whiteboard_id": _WHITEBOARD_ID},
        ("whiteboard_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_whiteboard_collaborators",
        "List who has access to a whiteboard and their roles",
        "whiteboard:read:list_collaborators:admin",
        {"whiteboard_id": _WHITEBOARD_ID},
        ("whiteboard_id",),
    ),
    _cap(
        "zoom.share_whiteboard",
        "Share a whiteboard with users or chat channels",
        "whiteboard:write:collaborator:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "collaborators": {
                "type": "array",
                "description": "Array of collaborator objects to be added to the whiteboard.",
                "items": {"type": "object"},
            },
            "invite_message": {
                "type": "string",
                "description": "The custom message to include with the whiteboard invitation.",
            },
            "skip_notifications": {
                "type": "boolean",
                "description": "Set to true to skip notifying the new collaborators.",
            },
        },
        ("whiteboard_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_whiteboard_collaborators",
        "Change collaborator roles on a whiteboard",
        "whiteboard:update:collaborator:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "collaborators": {
                "type": "array",
                "description": "An array of collaborator objects.",
                "items": {"type": "object"},
            },
        },
        ("whiteboard_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_whiteboard_collaborator",
        "Revoke one person's access to a whiteboard",
        "whiteboard:delete:collaborator:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "collaborator_id": {
                "type": "string",
                "description": "Collaborator ID from list_whiteboard_collaborators.",
                "x-enum-from": "zoom.list_whiteboard_collaborators",
            },
        },
        ("whiteboard_id", "collaborator_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard_content",
        "Get the shapes, text and other objects on a whiteboard's first page",
        "whiteboard:read:content",
        {"whiteboard_id": _WHITEBOARD_ID},
        ("whiteboard_id",),
    ),
    _cap(
        "zoom.save_whiteboard_content",
        "Add content to a whiteboard",
        "whiteboard:write:content",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "content_objects": {
                "type": "array",
                "description": "List of whiteboard objects (shapes, text, images, connectors, etc.).",
                "items": {"type": "string"},
            },
        },
        ("whiteboard_id", "content_objects"),
        destructive=True,
    ),
    _cap(
        "zoom.delete_whiteboard_content",
        "Remove chosen objects from a whiteboard's first page",
        "whiteboard:delete:content",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "object_ids": {
                "type": "array",
                "description": "IDs of content objects to delete, from get_whiteboard_content.",
                "items": {"type": "string"},
            },
        },
        ("whiteboard_id", "object_ids"),
        destructive=True,
    ),
    _cap(
        "zoom.list_whiteboards",
        "List whiteboards on the account, filtered by owner, project, date or keyword",
        "whiteboard:read:list_whiteboards:admin",
        {
            "search_key": {
                "type": "string",
                "description": "The name of a whiteboard.",
            },
            "user_id": {
                "type": "string",
                "description": "The email address or user ID of the whiteboard owner.",
            },
            "date_filter_type": {
                "type": "string",
                "description": "The whiteboard date filter type.",
                "enum": ["created_date", "modified_date"],
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "project_id": {
                "type": "string",
                "description": "Project ID to search for.",
            },
        },
    ),
    _cap(
        "zoom.create_whiteboard",
        "Add a new empty whiteboard owned by the user",
        "whiteboard:write:whiteboard",
        {"name": {"type": "string", "description": "The whiteboard name."}},
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard",
        "Get a whiteboard's name, owner, project, dates and share link",
        "whiteboard:read:whiteboard:admin",
        {"whiteboard_id": _WHITEBOARD_ID},
        ("whiteboard_id",),
    ),
    _cap(
        "zoom.update_whiteboard",
        "Rename a whiteboard",
        "whiteboard:update:whiteboard:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "locked": {
                "type": "boolean",
                "description": "Indicates whether the whiteboard is locked or not.",
            },
            "name": {"type": "string", "description": "The whiteboard name."},
        },
        ("whiteboard_id",),
        destructive=True,
    ),
    _cap(
        "zoom.delete_whiteboard",
        "Remove a whiteboard so its collaborators lose access",
        "whiteboard:delete:whiteboard:admin",
        {"whiteboard_id": _WHITEBOARD_ID},
        ("whiteboard_id",),
        destructive=True,
    ),
    _cap(
        "zoom.create_whiteboard_export",
        "Start exporting a whiteboard",
        "whiteboard:write:export:admin",
        {
            "whiteboard_ids": {
                "type": "array",
                "description": "The list of whiteboard IDs.",
                "items": {"type": "string"},
            }
        },
        ("whiteboard_ids",),
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard_export_status",
        "Get the status of a whiteboard export task",
        "whiteboard:read:export:admin",
        {
            "task_id": {
                "type": "string",
                "description": "Task ID returned by create_whiteboard_export.",
            }
        },
        ("task_id",),
    ),
    _cap(
        "zoom.import_whiteboard",
        "Create a whiteboard by importing an uploaded file",
        "whiteboard:write:import:admin",
        {
            "file_id": {
                "type": "string",
                "description": "The ID of the file to convert to a whiteboard.",
            },
            "type": {"type": "number", "description": "The import file original type."},
            "collaborators": {
                "type": "array",
                "description": "Users or team chat channels to add to a whiteboard.",
                "items": {"type": "object"},
            },
            "owner_email": {"type": "string", "description": "The owner email."},
            "project_id": {
                "type": "string",
                "description": "Project ID from list_whiteboard_projects to put the new whiteboard in.",
            },
            "skip_notifications": {
                "type": "boolean",
                "description": "Default is false (notifications will be sent).",
            },
            "whiteboard_name": {
                "type": "string",
                "description": "The name of the whiteboard created by import.",
            },
        },
        ("file_id", "type"),
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard_import_status",
        "Get the status of a whiteboard import task",
        "whiteboard:read:import:admin",
        {
            "task_id": {
                "type": "string",
                "description": "Task ID returned by import_whiteboard.",
            }
        },
        ("task_id",),
    ),
    _cap(
        "zoom.list_whiteboard_projects",
        "List the whiteboard projects the user can see",
        "whiteboard:read:list_projects:admin",
        {
            "search_key": {"type": "string", "description": "The name of a project."},
            "user_id": {
                "type": "string",
                "description": "The email address or user ID of the project owner.",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.create_whiteboard_project",
        "Add a project folder for organizing whiteboards",
        "whiteboard:write:project:admin",
        {
            "project_name": {"type": "string", "description": "The project name."},
            "collaborators": {
                "type": "array",
                "description": "Array of collaborator objects to be added to the project.",
                "items": {"type": "object"},
            },
            "invite_message": {"type": "string", "description": "The invite message."},
            "owner_email": {"type": "string", "description": "The owner email."},
            "skip_notifications": {
                "type": "boolean",
                "description": "Default is false (notifications will be sent).",
            },
            "whiteboard_ids": {
                "type": "array",
                "description": "The whiteboard ID list that you want to add to the project.",
                "items": {"type": "string"},
            },
        },
        ("project_name",),
        destructive=True,
    ),
    _cap(
        "zoom.get_whiteboard_project",
        "Get a whiteboard project's name, owner and dates",
        "whiteboard:read:project:admin",
        {"project_id": _PROJECT_ID},
        ("project_id",),
    ),
    _cap(
        "zoom.delete_whiteboard_project",
        "Remove a whiteboard project folder",
        "whiteboard:delete:project:admin",
        {"project_id": _PROJECT_ID},
        ("project_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_whiteboard_project",
        "Rename or describe a whiteboard project",
        "whiteboard:update:project:admin",
        {
            "project_id": _PROJECT_ID,
            "project_name": {"type": "string", "description": "The new project name."},
        },
        ("project_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_whiteboard_project_collaborators",
        "List who has access to a whiteboard project and their roles",
        "whiteboard:read:project_collaborator:admin",
        {"project_id": _PROJECT_ID},
        ("project_id",),
    ),
    _cap(
        "zoom.share_whiteboard_project",
        "Share a whiteboard project with users",
        "whiteboard:write:project_collaborator:admin",
        {
            "project_id": _PROJECT_ID,
            "collaborators": {
                "type": "array",
                "description": "List of users to add as collaborators to the project.",
                "items": {"type": "object"},
            },
            "invite_message": {
                "type": "string",
                "description": "A custom message to include with the project invitation.",
            },
            "skip_notifications": {
                "type": "boolean",
                "description": "Default is false (notifications will be sent).",
            },
        },
        ("project_id", "collaborators"),
        destructive=True,
    ),
    _cap(
        "zoom.update_whiteboard_project_collaborators",
        "Change collaborator roles on a whiteboard project",
        "whiteboard:update:project_collaborator:admin",
        {
            "project_id": _PROJECT_ID,
            "collaborators": {
                "type": "array",
                "description": "An array of collaborator objects.",
                "items": {"type": "object"},
            },
        },
        ("project_id", "collaborators"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_whiteboard_project_collaborator",
        "Revoke one person's access to a whiteboard project",
        "whiteboard:delete:project_collaborator:admin",
        {
            "project_id": _PROJECT_ID,
            "collaborator_id": {
                "type": "string",
                "description": "Collaborator ID from list_whiteboard_project_collaborators.",
                "x-enum-from": "zoom.list_whiteboard_project_collaborators",
            },
        },
        ("project_id", "collaborator_id"),
        destructive=True,
    ),
    _cap(
        "zoom.list_whiteboard_subprojects",
        "List the subprojects of a whiteboard project",
        "whiteboard:read:subproject:admin",
        {
            "project_id": _PROJECT_ID,
            "sort_column": {
                "type": "string",
                "description": "The column to sort by.",
                "enum": ["last_update_time", "create_time", "name"],
            },
            "sort_asc": {
                "type": "boolean",
                "description": "Sort in ascending order (true) or descending order (false).",
            },
            "search_key": {
                "type": "string",
                "description": "The search keyword to filter projects by name.",
            },
        },
        ("project_id",),
    ),
    _cap(
        "zoom.create_whiteboard_subproject",
        "Create a subproject in a whiteboard project",
        "whiteboard:write:subproject:admin",
        {
            "project_id": _PROJECT_ID,
            "project_name": {
                "type": "string",
                "description": "The name of the subproject to create.",
            },
        },
        ("project_id", "project_name"),
        destructive=True,
    ),
    _cap(
        "zoom.move_whiteboards_to_project",
        "Move whiteboards into a project",
        "whiteboard:write:project_whiteboard:admin",
        {
            "project_id": _PROJECT_ID,
            "whiteboard_ids": {
                "type": "array",
                "description": "The whiteboard ID list.",
                "items": {"type": "string"},
            },
        },
        ("project_id", "whiteboard_ids"),
        destructive=True,
    ),
    _cap(
        "zoom.remove_whiteboards_from_project",
        "Take whiteboards out of a project without deleting them",
        "whiteboard:delete:project_whiteboard:admin",
        {
            "project_id": _PROJECT_ID,
            "whiteboard_ids": {
                "type": "array",
                "description": "IDs of whiteboards to take out of the project, from list_whiteboards.",
                "items": {"type": "string"},
            },
        },
        ("project_id", "whiteboard_ids"),
        destructive=True,
    ),
    _cap(
        "zoom.update_whiteboard_share_setting",
        "Change who can open a whiteboard by link",
        "whiteboard:update:share_setting:admin",
        {
            "whiteboard_id": _WHITEBOARD_ID,
            "share_link_setting": {
                "type": "object",
                "description": "The access level and access type of a current whiteboard's share link.",
            },
        },
        ("whiteboard_id",),
        destructive=True,
    ),
]

_CLIP_ID = {
    "description": "Clip ID from list_clips.",
    "type": "string",
    "x-enum-from": "zoom.list_clips",
}

CLIPS_CAPABILITIES = [
    _cap(
        "zoom.list_clips",
        "List a user's Zoom Clips",
        "clips:read:list_user_clips:admin",
        {
            "user_id": {
                "type": "string",
                "description": "The email address or user ID of the clip owner.",
            },
            "search_key": {"type": "string", "description": "The name of a clip."},
            "date_filter_type": {
                "type": "string",
                "description": "The clip date filter type.",
                "enum": ["CREATED_DATE", "MODIFIED_DATE"],
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "status": {
                "type": "string",
                "description": "The status of the clips.",
                "enum": [
                    "RECORD_START",
                    "RECORD_FAILED",
                    "RECORD_END",
                    "RECORD_SUCCESS",
                    "RECORD_DELETE",
                    "SUSPENDED",
                ],
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
    ),
    _cap(
        "zoom.star_clips",
        "Star or unstar several clips",
        "clips:write:star_clips:admin",
        {
            "clip_ids": {
                "type": "array",
                "description": "The target clip IDs.",
                "items": {"type": "string"},
            },
            "starred": {
                "type": "boolean",
                "description": "Whether to star or unstar the clips.",
            },
            "user_id": {
                "type": "string",
                "description": "The user ID of the user who will star the specified clips.",
            },
        },
        ("clip_ids", "starred"),
        destructive=True,
    ),
    _cap(
        "zoom.list_clip_collaborators",
        "List who a clip is shared with and their access levels",
        "clips:read:list_collaborator:admin",
        {
            "clip_id": _CLIP_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("clip_id",),
    ),
    _cap(
        "zoom.share_clip",
        "Share a clip with users",
        "clips:write:collaborators:admin",
        {
            "clip_id": _CLIP_ID,
            "channel_id": {"type": "string", "description": "The channel ID."},
            "email": {
                "type": "string",
                "description": "The collaborator's email address.",
            },
            "role": {
                "type": "string",
                "description": "The collaborator's role.",
                "enum": ["VIEWER"],
            },
            "user_id": {"type": "string", "description": "The collaborator's user ID."},
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.remove_clip_collaborators",
        "Revoke chosen people's access to a clip",
        "clips:delete:collaborators:admin",
        {
            "clip_id": _CLIP_ID,
            "user_key": {
                "type": "string",
                "description": "The collaborator user email or collaborator user ID.",
            },
            "channel_id": {"type": "string", "description": "The channel ID."},
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_clip_comments",
        "List viewer comments on a clip with their authors and timestamps",
        "clips:read:list_comments:admin",
        {
            "clip_id": _CLIP_ID,
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
        },
        ("clip_id",),
    ),
    _cap(
        "zoom.delete_clip_comment",
        "Remove one viewer comment from a clip",
        "clips:delete:comment:admin",
        {
            "clip_id": _CLIP_ID,
            "comment_id": {
                "type": "string",
                "description": "Comment ID from list_clip_comments.",
                "x-enum-from": "zoom.list_clip_comments",
            },
        },
        ("clip_id", "comment_id"),
        destructive=True,
    ),
    _cap(
        "zoom.get_clip",
        "Get a clip's title, owner, duration, status and share link",
        "clips:read:clip:admin",
        {"clip_id": _CLIP_ID},
        ("clip_id",),
    ),
    _cap(
        "zoom.delete_clip",
        "Move a clip to the trash",
        "clips:delete:clip:admin",
        {"clip_id": _CLIP_ID},
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_clip",
        "Change a clip's title or description",
        "clips:update:clip:admin",
        {
            "clip_id": _CLIP_ID,
            "description": {"type": "string", "description": "The clip summary."},
            "tags": {
                "type": "array",
                "description": "The clip tags.",
                "items": {"type": "string"},
            },
            "thumbnail_file_id": {
                "type": "string",
                "description": "The ID of the uploaded thumbnail file.",
            },
            "title": {"type": "string", "description": "The clip title."},
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_clip_chapters",
        "Get the chapter titles and start times that split up a clip",
        "clips:read:chapters:admin",
        {"clip_id": _CLIP_ID},
        ("clip_id",),
    ),
    _cap(
        "zoom.create_clip_chapters",
        "Set the chapters of a clip",
        "clips:write:chapters:admin",
        {
            "clip_id": _CLIP_ID,
            "chapters": {
                "type": "array",
                "description": "Complete chapter list to create or replace.",
                "items": {"type": "object"},
            },
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.duplicate_clip",
        "Make a copy of a clip, optionally under a new title",
        "clips:write:duplicate",
        {
            "clip_id": _CLIP_ID,
            "title": {
                "type": "string",
                "description": "The name of the duplicated clip.",
            },
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_clip_share_settings",
        "Change who can view a clip by link",
        "clips:update:share_setting:admin",
        {
            "clip_id": _CLIP_ID,
            "share_scope": {
                "type": "string",
                "description": "The share scope of the clip.",
                "enum": [
                    "ANYONE",
                    "SAME_ORGANIZATON",
                    "INVITED_MEMBERS_ONLY",
                    "PRIVATE",
                ],
            },
        },
        ("clip_id",),
        destructive=True,
    ),
    _cap(
        "zoom.transfer_clips",
        "Transfer clips to another owner",
        "clips:write:transfer_owner:admin",
        {
            "source_owner_user_id": {
                "type": "string",
                "description": "The source user ID who currently owns the clips.",
            },
            "target_owner_user_id": {
                "type": "string",
                "description": "The target user ID to receive ownership.",
            },
            "transfer_type": {
                "type": "string",
                "description": "The type of transfer event: PARTIAL_TRANSFER or FULL_TRANSFER.",
                "enum": ["PARTIAL_TRANSFER", "FULL_TRANSFER"],
            },
            "clip_id_list": {
                "type": "array",
                "description": "The list of specific clip IDs to transfer.",
                "items": {"type": "string"},
            },
        },
        ("source_owner_user_id", "target_owner_user_id", "transfer_type"),
        destructive=True,
    ),
    _cap(
        "zoom.get_clip_transfer_status",
        "Get the status of a clip ownership transfer",
        "clips:read:transfer_task_status:admin",
        {
            "task_id": {
                "type": "string",
                "description": "Transfer task ID returned by transfer_clips.",
            }
        },
        ("task_id",),
    ),
]

_AVAILABILITY_ID = {
    "description": "Availability rule ID from list_scheduler_availability.",
    "type": "string",
    "x-enum-from": "zoom.list_scheduler_availability",
}
_SCHEDULER_EVENT_ID = {
    "description": "Scheduled event ID from list_scheduler_events.",
    "type": "string",
    "x-enum-from": "zoom.list_scheduler_events",
}
_SCHEDULE_ID = {
    "description": "Schedule ID from list_scheduler_schedules.",
    "type": "string",
    "x-enum-from": "zoom.list_scheduler_schedules",
}

SCHEDULER_CAPABILITIES = [
    _cap(
        "zoom.get_scheduler_routing_response",
        "Get one response to a scheduler routing form",
        "scheduler:read:routing:admin",
        {
            "form_id": {
                "type": "string",
                "description": "Routing form ID from list_scheduler_routing_responses.",
                "x-enum-from": "zoom.list_scheduler_routing_responses",
            },
            "response_id": {
                "type": "string",
                "description": "Routing response ID from list_scheduler_routing_responses.",
                "x-enum-from": "zoom.list_scheduler_routing_responses",
            },
        },
        ("form_id", "response_id"),
    ),
    _cap(
        "zoom.list_scheduler_routing_responses",
        "List the account's scheduler routing form responses",
        "scheduler:read:routing:admin",
        {},
    ),
    _cap(
        "zoom.get_scheduler_analytics",
        "Report scheduler booking analytics for a date range",
        "scheduler:read:analytics:admin",
        {
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
            "user_id": {
                "type": "string",
                "description": "Only include this user's analytics.",
            },
        },
    ),
    _cap(
        "zoom.list_scheduler_availability",
        "List a user's scheduler availability rules",
        "scheduler:read:list_availability:admin",
        {
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "user_id": {
                "type": "string",
                "description": "Only include this user's availability rules.",
            },
        },
    ),
    _cap(
        "zoom.create_scheduler_availability",
        "Create a scheduler availability rule",
        "scheduler:write:availability:admin",
        {
            "name": {
                "type": "string",
                "description": "The name of this availability schedule.",
            },
            "time_zone": {
                "type": "string",
                "description": "The timezone for which this availability schedule originates.",
            },
            "availability_id": {
                "type": "string",
                "description": "The unique ID of availability.",
            },
            "default": {
                "type": "boolean",
                "description": "The default availability schedule in use.",
            },
            "owner": {"type": "string", "description": "The owner's ID."},
            "segments": {
                "type": "array",
                "description": "The date on which the rule needs to be applied outside of the availability rule.",
                "items": {"type": "object"},
            },
            "segments_recurrence": {
                "type": "object",
                "description": "The rules of this availability schedule.",
            },
        },
        ("name", "time_zone"),
        destructive=True,
    ),
    _cap(
        "zoom.get_scheduler_availability",
        "Get a scheduler availability rule",
        "scheduler:read:availability:admin",
        {"availability_id": _AVAILABILITY_ID},
        ("availability_id",),
    ),
    _cap(
        "zoom.delete_scheduler_availability",
        "Delete a scheduler availability rule",
        "scheduler:delete:availability:admin",
        {"availability_id": _AVAILABILITY_ID},
        ("availability_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_scheduler_availability",
        "Change a scheduler availability rule",
        "scheduler:update:availability:admin",
        {
            "availability_id": _AVAILABILITY_ID,
            "name": {
                "type": "string",
                "description": "The name of this availability schedule.",
            },
            "time_zone": {
                "type": "string",
                "description": "The timezone for which this availability schedule originates.",
            },
            "default": {
                "type": "boolean",
                "description": "The default availability schedule in use.",
            },
            "segments": {
                "type": "array",
                "description": "The date on which the rule needs to be applied outside of the availability rule.",
                "items": {"type": "object"},
            },
            "segments_recurrence": {
                "type": "object",
                "description": "The rules of this availability schedule.",
            },
        },
        ("availability_id",),
        destructive=True,
    ),
    _cap(
        "zoom.book_scheduler_slot",
        "Book a time slot on a schedule for an attendee",
        "scheduler:write:scheduled_event:admin",
        {
            "user": {
                "type": "string",
                "description": "The user slug identifier to filter available time slots for a specific host or team member.",
            },
            "booker": {
                "type": "object",
                "description": "The information of the person making the booking, also known as the invitee.",
            },
            "duration": {
                "type": "integer",
                "description": "The duration of the booking in minutes.",
            },
            "schedule_id": {
                "type": "string",
                "description": "The unique identifier of the schedule or scheduling page on which to create the booking.",
            },
            "start_date_time": {
                "type": "string",
                "description": "The start date and time of the booking in ISO 8601 format.",
            },
            "location_configuration": {
                "type": "object",
                "description": "The location or meeting method configuration for this specific booking.",
            },
            "time_zone": {
                "type": "string",
                "description": "IANA time zone of the booker, such as America/Los_Angeles.",
            },
            "tracking": {
                "type": "object",
                "description": "Optional tracking data such as UTM parameters.",
            },
        },
        ("booker", "duration", "schedule_id", "start_date_time"),
        destructive=True,
    ),
    _cap(
        "zoom.list_scheduler_events",
        "List events booked through Zoom Scheduler",
        "scheduler:read:list_scheduled_events:admin",
        {
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "page_size": _PAGE_SIZE,
            "order_by": {
                "type": "string",
                "description": "This field indicates the start time or the time when the event has been updated.",
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
            "next_page_token": _NEXT_PAGE_TOKEN,
            "show_deleted": {
                "type": "boolean",
                "description": "Whether to include deleted events (with status equals cancelled) in the result.",
            },
            "event_type": {
                "type": "string",
                "description": "Whether to return the pending events.",
                "enum": ["pending"],
            },
            "user_id": {
                "type": "string",
                "description": "Only include this user's events.",
            },
            "search": {
                "type": "string",
                "description": "This field returns search results from meeting ID or summary.",
            },
            "team_id": {
                "type": "string",
                "description": "The team ID of which the user belongs.",
            },
            "account_level": {
                "type": "boolean",
                "description": "Set to true to list events across the account (admins only).",
            },
            "created_from": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's create time from which to filter.",
            },
            "created_to": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's create time from which to filter.",
            },
            "updated_from": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's update time from which to filter.",
            },
            "updated_to": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's update time from which to filter.",
            },
        },
    ),
    _cap(
        "zoom.get_scheduler_event",
        "Get an event booked through Zoom Scheduler",
        "scheduler:read:scheduled_event:admin",
        {
            "event_id": _SCHEDULER_EVENT_ID,
            "user_id": {
                "type": "string",
                "description": "This field indicates whether the admin handles certain users.",
            },
            "team_id": {
                "type": "string",
                "description": "The ID of the team to which the user belongs.",
            },
        },
        ("event_id",),
    ),
    _cap(
        "zoom.delete_scheduler_event",
        "Cancel an event booked through Zoom Scheduler",
        "scheduler:delete:scheduled_event:admin",
        {
            "event_id": _SCHEDULER_EVENT_ID,
            "user_id": {
                "type": "string",
                "description": "This field indicates whether the admin handles certain users.",
            },
        },
        ("event_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_scheduler_event",
        "Change an event booked through Zoom Scheduler",
        "scheduler:update:scheduled_event:admin",
        {
            "event_id": _SCHEDULER_EVENT_ID,
            "user_id": {
                "type": "string",
                "description": "This field indicates whether the admin handles certain users.",
            },
            "attendees": {
                "type": "array",
                "description": "The event's attendees, in the shape returned by get_scheduler_event.",
                "items": {"type": "object"},
            },
            "meeting_notes": {
                "type": "string",
                "description": "The meeting notes of the event.",
            },
            "status": {
                "type": "string",
                "description": "The status of event: confirmed or cancelled.",
                "enum": ["confirmed", "cancelled"],
            },
        },
        ("event_id",),
        destructive=True,
    ),
    _cap(
        "zoom.get_scheduler_event_attendee",
        "Get an attendee of a booked scheduler event",
        "scheduler:read:scheduled_event_attendee:admin",
        {
            "event_id": _SCHEDULER_EVENT_ID,
            "attendee_id": {
                "type": "string",
                "description": "Attendee ID from the attendees in get_scheduler_event.",
            },
        },
        ("event_id", "attendee_id"),
    ),
    _cap(
        "zoom.list_scheduler_schedules",
        "List a user's booking schedules",
        "scheduler:read:list_schedule:admin",
        {
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "page_size": _PAGE_SIZE,
            "next_page_token": _NEXT_PAGE_TOKEN,
            "show_deleted": {
                "type": "boolean",
                "description": 'Whether to include the deleted schedule (with status equals "cancelled") in the result.',
            },
            "time_zone": {
                "type": "string",
                "description": "The time zone in the response.",
            },
            "user_id": {
                "type": "string",
                "description": "Only include this user's schedules.",
            },
            "team_id": {
                "type": "string",
                "description": "The team ID to which the user belongs.",
            },
            "search": {
                "type": "string",
                "description": "This field returns search results from meeting ID or summary.",
            },
            "account_level": {"type": "boolean", "description": "An optional field."},
            "created_from": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's create time from which to filter.",
            },
            "created_to": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's create time from which to filter.",
            },
            "updated_from": {
                "type": "string",
                "description": "The lower bound (exclusive) for an event's update time from which to filter.",
            },
            "updated_to": {
                "type": "string",
                "description": "The upper bound (exclusive) for an event's update time from which to filter.",
            },
        },
    ),
    _cap(
        "zoom.create_scheduler_schedule",
        "Create a booking schedule",
        "scheduler:write:insert_schedule:admin",
        {
            "user_id": {
                "type": "string",
                "description": "This field indicates that the admin handles certain users.",
            },
            "availability_override": {
                "type": "boolean",
                "description": "This field indicates the use of the availability rule.",
            },
            "availability_rules": {
                "type": "array",
                "description": "The availability of the time rule.",
                "items": {"type": "object"},
            },
            "capacity": {
                "type": "number",
                "description": "This field indicates the maximum invitees per event.",
            },
            "active": {
                "type": "boolean",
                "description": "This field indicates if the schedule is active.",
            },
            "add_on_type": {
                "type": "string",
                "description": "The method of the type of addOn, such as Zoom meeting, Zoom phone, or offline.",
                "enum": ["zoomMeeting", "zoomPhone", "offline"],
            },
            "booking_limit": {
                "type": "number",
                "description": "This field sets the maximum events allowed per day.",
            },
            "buffer": {
                "type": "object",
                "description": "This field indicates the extra time before or after the booked schedule.",
            },
            "color": {
                "type": "string",
                "description": "The hexadecimal color value of the event type's scheduling page.",
            },
            "cushion": {
                "type": "number",
                "description": "This field indicates the minimum time before a schedule starts when the attendees can book.",
            },
            "custom_fields": {
                "type": "array",
                "description": "This field contains the custom question.",
                "items": {"type": "object"},
            },
            "description": {
                "type": "string",
                "description": "The schedule's description.",
            },
            "duration": {
                "type": "number",
                "description": "This field indicates the duration of the meeting in minutes, range: [1, 1440].",
            },
            "end_date": {"type": "string", "description": "The schedule's end date."},
            "interval_type": {
                "type": "string",
                "description": "The schedule time range.",
                "enum": ["unlimited", "fixed"],
            },
            "location": {
                "type": "string",
                "description": "The information for a custom location.",
            },
            "schedule_type": {
                "type": "string",
                "description": 'This field indicates if the schedule type is "one" (belongs to an individual user) or "multiple".',
                "enum": ["one", "multiple"],
            },
            "secret": {
                "type": "boolean",
                "description": "This field indicates if the event type is hidden on the owner's main scheduling page.",
            },
            "segments": {
                "type": "array",
                "description": "The available time segments of the event.",
                "items": {"type": "object"},
            },
            "segments_recurrence": {
                "type": "object",
                "description": "The week of the available time rule.",
            },
            "slug": {
                "type": "string",
                "description": "The event portion of the event's URL that identifies a specific web page.",
            },
            "start_date": {
                "type": "string",
                "description": "The schedule's start date.",
            },
            "start_time_increment": {
                "type": "number",
                "description": "This field sets the frequency of available time slots for invitees.",
            },
            "summary": {"type": "string", "description": "The event's summary."},
            "time_zone": {
                "type": "string",
                "description": "The timezone of this availability rule.",
            },
        },
        ("availability_override", "availability_rules", "capacity"),
        destructive=True,
    ),
    _cap(
        "zoom.get_scheduler_schedule",
        "Get a booking schedule",
        "scheduler:read:get_schedule:admin",
        {
            "schedule_id": _SCHEDULE_ID,
            "user_id": {
                "type": "string",
                "description": "User ID whose schedule to read; admins only.",
            },
        },
        ("schedule_id",),
    ),
    _cap(
        "zoom.delete_scheduler_schedule",
        "Delete a booking schedule",
        "scheduler:delete:delete_schedule:admin",
        {
            "schedule_id": _SCHEDULE_ID,
            "user_id": {
                "type": "string",
                "description": "This field indicates that the admin handles certain users.",
            },
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "zoom.update_scheduler_schedule",
        "Change a booking schedule",
        "scheduler:update:patch_schedule:admin",
        {
            "schedule_id": _SCHEDULE_ID,
            "user_id": {
                "type": "string",
                "description": "This field indicates that the admin handles certain users.",
            },
            "active": {
                "type": "boolean",
                "description": "This field indicates if the schedule is active.",
            },
            "add_on_type": {
                "type": "string",
                "description": "The method of addOn, such as Zoom meeting, Zoom phone, and offline.",
                "enum": ["zoomMeeting", "zoomPhone", "offline"],
            },
            "availability_override": {
                "type": "boolean",
                "description": "This field indicates the use of the availability rule.",
            },
            "availability_rules": {
                "type": "array",
                "description": "The availability time rule.",
                "items": {"type": "object"},
            },
            "booking_limit": {
                "type": "number",
                "description": "This field sets the maximum events allowed per day.",
            },
            "buffer": {
                "type": "object",
                "description": "The extra time before or after booked schedule.",
            },
            "capacity": {
                "type": "number",
                "description": "The maximum invitees per event.",
            },
            "color": {
                "type": "string",
                "description": "The hexadecimal color value of the event type's scheduling page.",
            },
            "cushion": {
                "type": "number",
                "description": "The minimum time before a schedule starts that attendees can book.",
            },
            "custom_fields": {
                "type": "array",
                "description": "The custom question.",
                "items": {"type": "object"},
            },
            "description": {
                "type": "string",
                "description": "The schedule's description.",
            },
            "duration": {
                "type": "number",
                "description": "The duration of meeting in minutes, range: [1, 1440].",
            },
            "end_date": {"type": "string", "description": "The schedule's end date."},
            "interval_type": {
                "type": "string",
                "description": "The schedule time range.",
                "enum": ["unlimited", "fixed"],
            },
            "location": {
                "type": "string",
                "description": "The information for a custom location.",
            },
            "secret": {
                "type": "boolean",
                "description": "This field indicates if the event type is hidden on the owner's main scheduling page.",
            },
            "segments": {
                "type": "array",
                "description": "The available time segments of the event.",
                "items": {"type": "object"},
            },
            "segments_recurrence": {
                "type": "object",
                "description": "The week of the available time rule.",
            },
            "slug": {
                "type": "string",
                "description": "The event portion of the event's URL that identifies a specific web page.",
            },
            "start_date": {
                "type": "string",
                "description": "The schedule's start date.",
            },
            "start_time_increment": {
                "type": "number",
                "description": "This field sets the frequency of available time slots for invitees.",
            },
            "status": {
                "type": "string",
                "description": "The status of schedule, confirmed or cancelled.",
                "enum": ["confirmed", "cancelled"],
            },
            "summary": {"type": "string", "description": "The event's summary."},
            "time_zone": {
                "type": "string",
                "description": "The timezone of this availability rule.",
            },
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_scheduler_available_times",
        "List the open booking slots of a schedule",
        "scheduler:read:get_schedule:admin",
        {
            "schedule_id": _SCHEDULE_ID,
            "from_date": {
                "type": "string",
                "description": "Start of the date range (YYYY-MM-DD).",
            },
            "to_date": {
                "type": "string",
                "description": "End of the date range (YYYY-MM-DD).",
            },
            "user": {
                "type": "string",
                "description": "The user slug identifier to filter available time slots for a specific host or team member.",
            },
            "time_zone": {
                "type": "string",
                "description": "IANA time zone for the returned slots, such as America/Los_Angeles.",
            },
        },
        ("schedule_id", "from_date", "to_date"),
    ),
    _cap(
        "zoom.create_scheduler_single_use_link",
        "Create a single use booking link for a schedule",
        "scheduler:write:single_use_link:admin",
        {
            "team_id": {
                "type": "string",
                "description": "This field identifies the specific team.",
            },
            "schedule_id": {
                "type": "string",
                "description": "The unique identifier of a schedule.",
            },
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "zoom.create_scheduler_share",
        "Create a shareable booking link for schedules",
        "scheduler:write:share:admin",
        {
            "schedule_id": {
                "type": "string",
                "description": "The unique identifier of a schedule.",
            },
            "duration": {
                "type": "number",
                "description": "This field indicates the duration of the meeting in minutes, range: [1, 1440].",
            },
            "end_date": {"type": "string", "description": "The schedule's end date."},
            "interval_type": {
                "type": "string",
                "description": "The schedule time range.",
                "enum": ["unlimited", "fixed"],
            },
            "segments": {
                "type": "array",
                "description": "The available time segments of the event.",
                "items": {"type": "object"},
            },
            "segments_recurrence": {
                "type": "object",
                "description": "The week of the available time rule.",
            },
            "start_date": {
                "type": "string",
                "description": "The schedule's start date.",
            },
            "time_zone": {
                "type": "string",
                "description": "The timezone of this availability rule.",
            },
        },
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "zoom.list_scheduler_teams",
        "List the scheduler teams in the account",
        "scheduler:read:get_schedule:admin",
        {
            "user_id": {
                "type": "string",
                "description": "Only include teams this user belongs to.",
            }
        },
    ),
    _cap(
        "zoom.get_scheduler_user",
        "Get a user's Zoom Scheduler profile",
        "scheduler:read:user:admin",
        {"user_id": _USER_ID},
    ),
]

CAPABILITIES += (
    MEETING_CAPABILITIES
    + RECORDING_CAPABILITIES
    + WEBINAR_CAPABILITIES
    + USER_CAPABILITIES
    + GROUP_CAPABILITIES
    + REPORT_CAPABILITIES
    + DASHBOARD_CAPABILITIES
    + ACCOUNT_CAPABILITIES
    + MEETING_ADMIN_CAPABILITIES
    + USER_ADMIN_CAPABILITIES
    + DEVICE_CAPABILITIES
    + TEAM_CHAT_CAPABILITIES
    + MAIL_CAPABILITIES
    + CALENDAR_CAPABILITIES
    + WHITEBOARD_CAPABILITIES
    + CLIPS_CAPABILITIES
    + SCHEDULER_CAPABILITIES
)

_SCOPE_LABELS = {
    "meeting:read:list_upcoming_meetings:admin": "List upcoming meetings",
    "meeting:update:status:admin": "End or recover meetings",
    "meeting:read:invitation:admin": "Read meeting invitations",
    "meeting:write:invite_links:admin": "Create meeting invite links",
    "meeting:read:past_meeting:admin": "Read past meeting details",
    "meeting:read:list_past_instances:admin": "List past meeting instances",
    "meeting:read:list_past_participants:admin": "List past meeting participants",
    "meeting:read:past_qa:admin": "Read past meeting Q&A",
    "meeting:read:list_poll_results:admin": "Read past meeting poll results",
    "meeting:read:list_templates:admin": "List meeting templates",
    "meeting:write:template:admin": "Create meeting templates",
    "meeting:read:list_registrants:admin": "List meeting registrants",
    "meeting:write:registrant:admin": "Add meeting registrants",
    "meeting:read:registrant:admin": "Read meeting registrants",
    "meeting:delete:registrant:admin": "Delete meeting registrants",
    "meeting:update:registrant_status:admin": "Approve or deny meeting registrants",
    "meeting:write:batch_registrants:admin": "Batch register meeting participants",
    "meeting:read:list_registration_questions:admin": "Read meeting registration questions",
    "meeting:update:registration_question:admin": "Edit meeting registration questions",
    "meeting:read:list_polls:admin": "List meeting polls",
    "meeting:write:poll:admin": "Create meeting polls",
    "meeting:read:poll:admin": "Read meeting polls",
    "meeting:update:poll:admin": "Edit meeting polls",
    "meeting:delete:poll:admin": "Delete meeting polls",
    "meeting:read:survey:admin": "Read meeting surveys",
    "meeting:update:survey:admin": "Edit meeting surveys",
    "meeting:delete:survey:admin": "Delete meeting surveys",
    "meeting:read:livestream:admin": "Read meeting live stream settings",
    "meeting:update:livestream:admin": "Configure meeting live streams",
    "meeting:update:livestream_status:admin": "Start or stop meeting live streams",
    "meeting:read:list_summaries:admin": "List AI Companion meeting summaries",
    "meeting:read:summary:admin": "Read AI Companion meeting summaries",
    "meeting:delete:summary:admin": "Delete AI Companion meeting summaries",
    "cloud_recording:read:meeting_transcript:admin": "Read meeting transcripts",
    "cloud_recording:delete:meeting_transcript:admin": "Delete meeting transcripts",
    "cloud_recording:read:list_recording_files:admin": "Read a meeting's recording files",
    "cloud_recording:delete:meeting_recording:admin": "Delete meeting recordings",
    "cloud_recording:delete:recording_file:admin": "Delete recording files",
    "cloud_recording:update:recover_meeting_recordings:admin": "Recover meeting recordings",
    "cloud_recording:update:recover_single_recording:admin": "Recover recording files",
    "cloud_recording:read:recording_settings:admin": "Read recording sharing settings",
    "cloud_recording:update:recording_settings:admin": "Edit recording sharing settings",
    "cloud_recording:read:recording_analytics_summary:admin": "Read recording analytics",
    "cloud_recording:read:recording_analytics_details:admin": "Read recording viewer details",
    "cloud_recording:read:list_recording_registrants:admin": "List recording registrants",
    "cloud_recording:write:recording_registrant:admin": "Add recording registrants",
    "cloud_recording:update:registrant_status:admin": "Approve or deny recording registrants",
    "cloud_recording:read:registration_questions:admin": "Read recording registration questions",
    "cloud_recording:update:registration_questions:admin": "Edit recording registration questions",
    "webinar:write:webinar:admin": "Create webinars",
    "webinar:read:webinar:admin": "Read webinar details",
    "webinar:update:webinar:admin": "Edit webinars",
    "webinar:delete:webinar:admin": "Delete webinars",
    "webinar:update:status:admin": "End webinars",
    "webinar:read:list_registrants:admin": "List webinar registrants",
    "webinar:write:registrant:admin": "Add webinar registrants",
    "webinar:read:registrant:admin": "Read webinar registrants",
    "webinar:delete:registrant:admin": "Delete webinar registrants",
    "webinar:update:registrant_status:admin": "Approve or deny webinar registrants",
    "webinar:write:batch_registrants:admin": "Batch register webinar attendees",
    "webinar:read:list_registration_questions:admin": "Read webinar registration questions",
    "webinar:update:registration_question:admin": "Edit webinar registration questions",
    "webinar:read:list_panelists:admin": "List webinar panelists",
    "webinar:write:panelist:admin": "Add webinar panelists",
    "webinar:delete:panelist:admin": "Remove webinar panelists",
    "webinar:read:list_polls:admin": "List webinar polls",
    "webinar:write:poll:admin": "Create webinar polls",
    "webinar:read:poll:admin": "Read webinar polls",
    "webinar:update:poll:admin": "Edit webinar polls",
    "webinar:delete:poll:admin": "Delete webinar polls",
    "webinar:read:survey:admin": "Read webinar surveys",
    "webinar:update:survey:admin": "Edit webinar surveys",
    "webinar:delete:survey:admin": "Delete webinar surveys",
    "webinar:read:livestream:admin": "Read webinar live stream settings",
    "webinar:update:livestream:admin": "Configure webinar live streams",
    "webinar:update:livestream_status:admin": "Start or stop webinar live streams",
    "webinar:write:invite_links:admin": "Create webinar invite links",
    "webinar:read:list_tracking_sources:admin": "List webinar tracking sources",
    "webinar:read:list_templates:admin": "List webinar templates",
    "webinar:write:template:admin": "Create webinar templates",
    "webinar:read:list_past_instances:admin": "List past webinar instances",
    "webinar:read:list_past_participants:admin": "List past webinar participants",
    "webinar:read:list_absentees:admin": "List webinar absentees",
    "webinar:read:list_past_polls:admin": "Read past webinar poll results",
    "webinar:read:past_qa:admin": "Read past webinar Q&A",
    "user:write:user:admin": "Create users",
    "user:update:user:admin": "Edit user profiles",
    "user:delete:user:admin": "Delete users",
    "user:update:status:admin": "Activate or deactivate users",
    "user:update:email:admin": "Change user email addresses",
    "user:read:email:admin": "Check user email addresses",
    "user:read:pm_room:admin": "Check personal meeting room names",
    "user:read:summary:admin": "Read user license counts",
    "user:read:settings:admin": "Read user settings",
    "user:update:settings:admin": "Edit user settings",
    "user:read:list_permissions:admin": "Read user permissions",
    "user:read:list_assistants:admin": "List scheduling assistants",
    "user:write:assistant:admin": "Add scheduling assistants",
    "user:delete:assistant:admin": "Remove scheduling assistants",
    "user:read:list_schedulers:admin": "List schedulers",
    "user:delete:scheduler:admin": "Remove schedulers",
    "user:read:presence_status:admin": "Read presence status",
    "user:update:presence_status:admin": "Set presence status",
    "user:read:list_collaboration_devices:admin": "List collaboration devices",
    "user:read:collaboration_device:admin": "Read collaboration devices",
    "group:read:list_groups:admin": "List the account's user groups",
    "group:write:group:admin": "Create a user group",
    "group:read:group:admin": "Get a user group",
    "group:update:group:admin": "Rename a user group",
    "group:delete:group:admin": "Delete a user group",
    "group:read:administrator:admin": "List a group's administrators",
    "group:write:administrator:admin": "Make users administrators of a group",
    "group:delete:administrator:admin": "Remove an administrator from a group",
    "group:read:list_channels:admin": "List the Team Chat channels a group belongs to",
    "group:read:lock_settings:admin": "Get the settings locked for a group",
    "group:update:lock_settings:admin": "Lock or unlock settings for a group",
    "group:read:list_members:admin": "List the members of a group",
    "group:write:member:admin": "Add users to a group",
    "group:delete:member:admin": "Remove a user from a group",
    "group:update:member:admin": "Move a member to another group or make this their primary group",
    "group:read:settings:admin": "Get a group's meeting, recording, and feature settings",
    "group:update:settings:admin": "Change a group's meeting, recording, or feature settings",
    "group:read:registration_settings:admin": "Get a group's webinar registration settings",
    "group:update:registration_settings:admin": "Change a group's webinar registration settings",
    "group:delete:virtual_background_files:admin": "Delete a group's virtual background files",
    "division:read:list_divisions:admin": "List the account's divisions",
    "division:write:division:admin": "Create a division",
    "division:read:division:admin": "Get a division",
    "division:update:division:admin": "Rename or describe a division",
    "division:delete:division:admin": "Delete a division",
    "division:read:member:admin": "List the users in a division",
    "division:write:member:admin": "Move users into a division",
    "contact_group:read:admin": "List contact groups and their members",
    "contact_group:write:admin": "Manage contact groups",
    "report:read:admin": "Read usage and recording storage reports",
    "report:read:list_users:admin": "Report active or inactive hosts in a date range",
    "report:read:user:admin": "Report the meetings a user hosted or joined",
    "report:read:meeting:admin": "Get the usage report for an ended meeting",
    "report:read:list_meeting_participants:admin": "List participants and join times from an ended meeting report",
    "report:read:list_meeting_polls:admin": "Get the poll answers report for an ended meeting",
    "report:read:meeting_qna:admin": "Get the Q&A report for an ended meeting",
    "report:read:meeting_survey:admin": "Get the survey answers report for an ended meeting",
    "report:read:webinar:admin": "Get the usage report for an ended webinar",
    "report:read:list_webinar_participants:admin": "List participants and join times from an ended webinar report",
    "report:read:list_webinar_polls:admin": "Get the poll answers report for an ended webinar",
    "report:read:webinar_qna:admin": "Get the Q&A report for an ended webinar",
    "report:read:webinar_survey:admin": "Get the survey answers report for an ended webinar",
    "report:read:telephone:admin": "Report toll, toll free and call out audio usage",
    "report:read:operation_logs:admin": "Report admin operations performed in the account",
    "report:read:user_activities:admin": "Report user sign in and sign out activity",
    "report:read:billing:admin": "Get the account's billing reports",
    "report:read:billing_invoice:admin": "Get the invoices for one billing period",
    "report:read:upcoming_meetings_webinars:admin": "Report meetings and webinars scheduled in a date range",
    "report:read:list_history_meetings:admin": "Report past meetings and webinars with feature usage",
    "report:read:meeting_activity_log:admin": "Report meeting activity such as joins and chats",
    "report:read:disclaimer:admin": "Report users who accepted or declined disclaimers",
    "report:read:remote_support:admin": "Report remote support sessions",
    "dashboard:read:list_meetings:admin": "List live or past meetings with quality metrics",
    "dashboard:read:list_webinars:admin": "List live or past webinars with quality metrics",
    "dashboard:read:meeting:admin": "Get dashboard metrics for one meeting",
    "dashboard:read:list_meeting_participants:admin": "List a meeting's participants with device and network details",
    "dashboard:read:list_meeting_participants_qos:admin": "List quality of service data for a meeting's participants",
    "dashboard:read:meeting_participant_qos:admin": "Get quality of service data for one meeting participant",
    "dashboard:read:post_meeting_feedback:admin": "Get participants' post meeting thumbs up or down feedback",
    "dashboard:read:meeting_sharing:admin": "Get screen sharing and recording details for a meeting's participants",
    "dashboard:read:webinar:admin": "Get dashboard metrics for one webinar",
    "dashboard:read:list_webinar_participants:admin": "List a webinar's participants with device and network details",
    "dashboard:read:list_webinar_participants_qos:admin": "List quality of service data for a webinar's participants",
    "dashboard:read:webinar_participant_qos:admin": "Get quality of service data for one webinar participant",
    "dashboard:read:post_webinar_feedback:admin": "Get participants' post webinar thumbs up or down feedback",
    "dashboard:read:webinar_sharing:admin": "Get screen sharing and recording details for a webinar's participants",
    "dashboard:read:list_zoomrooms:admin": "List Zoom Rooms with their status and health",
    "dashboard:read:zoomroom:admin": "Get a Zoom Room's details and meetings in a date range",
    "dashboard:read:issues_zoomroom:admin": "Get the top 25 issues across Zoom Rooms",
    "dashboard:read:crc_port_usage:admin": "Get hourly Cloud Room Connector port usage",
    "dashboard:read:chat:admin": "Get Team Chat usage metrics per user",
    "dashboard:read:list_meetings_feedback:admin": "List the feedback reasons participants gave after meetings",
    "dashboard:read:meeting_feedback:admin": "List the participants who gave one feedback reason",
    "dashboard:read:meeting_survey:admin": "List daily meeting satisfaction survey results",
    "dashboard:read:client_versions:admin": "List the Zoom client versions in use in the account",
    "dashboard:read:meeting_quality_score:admin": "Get meeting or participant quality score distribution",
    "dashboard:read:ai_adoption:admin": "Get AI Companion adoption summaries",
    "dashboard:read:ai_kpi:admin": "Get AI Companion usage KPIs",
    "dashboard:read:ai_usage_details:admin": "List AI Companion usage per user",
    "dashboard:read:ai_usage_trend:admin": "Get the AI Companion usage trend over time",
    "dashboard:read:aic_roi_kpi:admin": "Get estimated time saved by AI Companion",
    "dashboard:read:aic_roi_meeting_summary_usage:admin": "List meeting summary usage behind the ROI estimate",
    "account:read:settings:admin": "Get the account's meeting, recording, and feature settings",
    "account:update:settings:admin": "Change the account's meeting, recording, or feature settings",
    "account:update:lock_settings:admin": "Lock or unlock settings for every user in the account",
    "account:update:owner:admin": "Transfer account ownership to another user",
    "account:delete:virtual_background_files:admin": "Delete account level virtual background files",
    "role:read:list_roles:admin": "List the account's admin roles",
    "role:write:role:admin": "Create an admin role",
    "role:read:role:admin": "Get a role and its privileges",
    "role:update:role:admin": "Change a role's name, description, or privileges",
    "role:delete:role:admin": "Delete an admin role",
    "role:read:list_members:admin": "List the users assigned to a role",
    "role:write:member:admin": "Assign a role to users",
    "role:delete:member:admin": "Remove a role from a user",
    "sso:read:capabilities:admin": "Get which SSO features the account supports",
    "sso:read:config:admin": "List the account's SSO configurations",
    "sso:write:config:admin": "Create a SAML SSO configuration",
    "sso:update:config:admin": "Change an SSO configuration",
    "sso:delete:config:admin": "Delete an SSO configuration",
    "sso:update:config_status:admin": "Enable or disable an SSO configuration",
    "sso:read:certificate:admin": "List the service provider certificates of an SSO configuration",
    "sso:write:certificate:admin": "Create a self signed service provider certificate",
    "sso:update:certificate:admin": "Rename a service provider certificate",
    "sso:delete:certificate:admin": "Delete a service provider certificate",
    "sso:read:mapping:admin": "Get how SAML attributes map to Zoom user fields",
    "sso:update:mapping:admin": "Change how SAML attributes map to Zoom user fields",
    "sso:read:list_login_logs:admin": "List SSO sign in attempts",
    "sso:read:login_log:admin": "Get the details of one SSO sign in attempt",
    "sso:read:settings:admin": "Get when SSO users are provisioned",
    "sso:update:settings:admin": "Change when SSO users are provisioned",
    "sso:read:status:admin": "Check whether SSO is enabled for the account",
    "sso:update:status:admin": "Enable or disable SSO for the account",
    "information_barrier:read:list_policies:admin": "List the account's information barrier policies",
    "information_barrier:write:policy:admin": "Create an information barrier between two groups",
    "information_barrier:read:policy:admin": "Get an information barrier policy",
    "information_barrier:update:policy:admin": "Replace an information barrier policy",
    "information_barrier:delete:policy:admin": "Delete an information barrier policy",
    "data_request:read:history:admin": "List past data export requests",
    "data_request:write:request:admin": "Request an export of users' data for a date range",
    "data_request:read:download:admin": "List the downloadable files of a data export request",
    "data_request:delete:request:admin": "Cancel a pending data request",
    "survey_management:read:list_surveys:admin": "List the account's managed surveys",
    "survey_management:read:survey:admin": "Get a managed survey and its questions",
    "survey_management:read:list_survey_instances:admin": "List the places a managed survey was sent",
    "survey_management:read:list_survey_answers:admin": "List the answers submitted to a managed survey",
    "archiving:read:list_archived_files:admin": "List archived meeting and webinar files",
    "recording:read:admin": "Read archived file download audit logs",
    "archiving:read:archived_file_statistics:admin": "Count archived files by type and status",
    "archiving:update:archived_file_auto_delete_status:admin": "Turn auto delete on or off for an archived file",
    "archiving:read:archived_files:admin": "Get the archived files of one meeting instance",
    "archiving:delete:archived_files:admin": "Delete the archived files of one meeting instance",
    "meeting:write:open_app:admin": "Open the meeting's Zoom App for participants when it starts",
    "meeting:delete:open_app:admin": "Remove the Zoom App set to open in a meeting",
    "meeting:delete:live_meeting_chat_message:admin": "Delete a chat message in a meeting in progress",
    "meeting:update:live_meeting_chat_message:admin": "Edit a chat message in a meeting in progress",
    "meeting:update:in_meeting_controls:admin": "Start recording, invite, or remove people in a meeting in progress",
    "meeting:update:participant_rtms_app_status:admin": "Start, stop, pause, or resume a participant's media streams app",
    "webinar:delete:live_webinar_chat_message:admin": "Delete a chat message in a webinar in progress",
    "meeting:write:batch_polls:admin": "Create several polls for a meeting at once",
    "webinar:read:branding:admin": "Get a webinar's name tags, wallpaper and virtual backgrounds",
    "webinar:write:branding_name_tag:admin": "Add name tags to a webinar's branding",
    "webinar:delete:branding_name_tag:admin": "Delete name tags from a webinar's branding",
    "webinar:update:branding_name_tag:admin": "Change a webinar branding name tag",
    "webinar:delete:branding_virtual_background:admin": "Delete virtual backgrounds from a webinar's branding",
    "webinar:update:branding_virtual_background:admin": "Set the default virtual background for a webinar's panelists",
    "webinar:delete:branding_wallpaper:admin": "Delete a webinar's branding wallpaper",
    "user:write:feature:admin": "Turn a license feature on or off for many users",
    "user:read:admin": "Read meeting template details",
    "user:write:admin": "Delete profile pictures",
    "user:delete:virtual_background_files:admin": "Delete a user's virtual background files",
    "user:delete:token:admin": "Sign a user out of SSO by revoking their SSO token",
    "pac:read:list_pac_accounts:admin": "List a user's personal audio conference accounts",
    "tracking_field:read:list_tracking_fields:admin": "List the account's meeting tracking fields",
    "tracking_field:write:tracking_field:admin": "Create a meeting tracking field",
    "tracking_field:read:tracking_field:admin": "Get a meeting tracking field",
    "tracking_field:update:tracking_field:admin": "Change a meeting tracking field",
    "tracking_field:delete:tracking_field:admin": "Delete a meeting tracking field",
    "tsp:read:tsp:admin": "Get the account's telephony service provider settings",
    "tsp:update:tsp:admin": "Change the account's telephony service provider settings",
    "tsp:read:list_tsp_accounts:admin": "List a user's telephony service provider accounts",
    "tsp:write:tsp_account:admin": "Add a telephony service provider account to a user",
    "tsp:read:tsp_account:admin": "Get one of a user's telephony service provider accounts",
    "tsp:update:tsp_account:admin": "Change one of a user's telephony service provider accounts",
    "tsp:delete:tsp_account:admin": "Delete one of a user's telephony service provider accounts",
    "tsp:update:tsp_settings:admin": "Set the global dial in URL for a TSP user",
    "device:read:admin": "Read managed devices",
    "device:write:admin": "Manage devices",
    "device:write:group:admin": "Move a device into a device management group",
    "device:update:zdm_device_assignment:admin": "Attach a device to a Zoom Room",
    "device:read:list_groups:admin": "List Zoom Device Management groups",
    "device:write:zpa_device:admin": "Assign a Zoom Phone appliance to a user or common area",
    "device:read:user_setting:admin": "Get a user's Zoom Phone appliance settings",
    "device:write:zpa_os_app:admin": "Upgrade firmware or app on a group's phone appliances",
    "device:delete:zpa_device:admin": "Remove a Zoom Phone appliance by vendor and MAC address",
    "device:read:list_zpa_versions:admin": "List firmware and app versions for a device group",
    "h323_device:read:list_devices:admin": "List the account's H.323 and SIP room devices",
    "h323_device:write:device:admin": "Add an H.323 or SIP room device",
    "h323_device:update:device:admin": "Change an H.323 or SIP room device",
    "h323_device:delete:device:admin": "Delete an H.323 or SIP room device",
    "sip_phone:read:list_sip_phones:admin": "List users with SIP phone integration",
    "sip_phone:write:sip_phone:admin": "Enable SIP phone integration for a user",
    "sip_phone:update:sip_phone:admin": "Change a user's SIP phone integration",
    "sip_phone:delete:sip_phone:admin": "Disable SIP phone integration for a user",
    "team_chat:read:mention_group:admin": "List a chat channel's mention groups",
    "team_chat:write:mention_group:admin": "Create a mention group in a chat channel",
    "team_chat:delete:mention_group:admin": "Delete a chat channel mention group",
    "team_chat:update:mention_group:admin": "Rename or describe a chat channel mention group",
    "team_chat:read:list_channel_activity_logs:admin": "List membership activity logs across the account's chat channels",
    "team_chat:update:archive_channels:admin": "Archive or unarchive chat channels",
    "team_chat:read:channel:admin": "Get a chat channel the authenticated user belongs to",
    "team_chat:delete:channel:admin": "Delete a chat channel the authenticated user owns",
    "team_chat:update:channel:admin": "Rename or change settings of a chat channel",
    "team_chat:read:list_members:admin": "List the members of a chat channel",
    "team_chat:write:members:admin": "Invite users to a chat channel",
    "team_chat:delete:batch_members:admin": "Remove several members from a chat channel",
    "team_chat:read:list_groups:admin": "List user groups that are members of a chat channel",
    "team_chat:write:groups:admin": "Invite user groups to a chat channel",
    "team_chat:delete:group:admin": "Remove a user group from a chat channel",
    "team_chat:write:member": "Join a public chat channel as the authenticated user",
    "team_chat:delete:member:admin": "Leave a chat channel as the authenticated user",
    "team_chat:read:list_user_channels:admin": "List the chat channels a user belongs to",
    "team_chat:write:user_channel:admin": "Create a chat channel for a user",
    "team_chat:delete:channels:admin": "Delete several of a user's chat channels",
    "zoom_chat:write:chat_tab": "Add a content tab to a chat channel or conversation",
    "zoom_chat:delete:chat_tab": "Remove a content tab from a chat channel or conversation",
    "zoom_chat:update:chat_tab": "Update a content tab in a chat channel or conversation",
    "team_chat:read:list_channels:admin": "List the account's public chat channels",
    "team_chat:write:search_channels:admin": "Search the user's or account's chat channels by name",
    "team_chat:update:channel_owner:admin": "Make a channel member the new owner of a chat channel",
    "team_chat:read:retention:admin": "Get a chat channel's message retention policy",
    "team_chat:update:retention:admin": "Change a chat channel's message retention policy",
    "team_chat:read:user_channel:admin": "Get one of a user's chat channels",
    "team_chat:delete:user_channel:admin": "Delete one of a user's chat channels",
    "team_chat:update:user_channel:admin": "Rename or change settings of one of a user's chat channels",
    "team_chat:read:list_administrators:admin": "List the administrators of a user's chat channel",
    "team_chat:write:administrator:admin": "Promote chat channel members to administrators",
    "team_chat:delete:batch_administrators:admin": "Demote chat channel administrators to members",
    "team_chat:read:list_custom_emojis:admin": "List the account's custom chat emojis",
    "team_chat:delete:custom_emoji:admin": "Delete a custom chat emoji",
    "zoom_chat:read:list_external_connections:admin": "List external accounts connected to the account through Team Chat",
    "team_chat:read:file:admin": "Get metadata for a chat file",
    "team_chat:delete:file:admin": "Delete a chat file",
    "team_chat:update:pin_message": "Pin or unpin a message in a chat channel",
    "team_chat:read:list_pinned_messages": "List the pinned message history of a chat channel",
    "team_chat:read:user_message:admin": "Get a forwarded chat message",
    "team_chat:read:list_bookmarks": "List the authenticated user's bookmarked chat messages",
    "team_chat:update:bookmark": "Bookmark or unbookmark a chat message",
    "team_chat:read:list_scheduled_messages": "List the authenticated user's scheduled chat messages",
    "team_chat:delete:scheduled_message": "Delete a scheduled chat message",
    "team_chat:read:list_user_messages:admin": "List a user's chat messages with a contact or in a channel",
    "team_chat:write:user_message:admin": "Send a chat message to a contact or channel",
    "team_chat:update:user_message:admin": "Edit a chat message",
    "team_chat:delete:user_message:admin": "Delete a chat message",
    "team_chat:update:message_emoji:admin": "Add or remove an emoji reaction on a chat message",
    "team_chat:update:message_status:admin": "Mark a chat message as read or unread",
    "team_chat:read:thread_message:admin": "Get the replies in a chat message thread",
    "team_chat:write:migrate_channel_members:admin": "Add migrated members to a migrated chat channel",
    "team_chat:write:migrate_channel_tab:admin": "Add a migrated tab to a chat channel",
    "team_chat:delete:channel_tab:admin": "Delete a migrated tab from a chat channel",
    "team_chat:write:migrate_chat_message_reactions:admin": "Import emoji reactions for migrated chat messages",
    "team_chat:read:migrated_channels:admin": "Map source platform channel IDs to migrated Zoom channel IDs",
    "team_chat:read:migrated_users:admin": "Map source platform user IDs to Zoom user IDs",
    "team_chat:write:migrate_chat_messages:admin": "Import chat messages from another platform",
    "team_chat:write:migrate_shared_spaces:admin": "Import a shared space from another platform",
    "team_chat:write:migrate_a_chat_channel:admin": "Import a chat channel from another platform",
    "team_chat:write:reminder": "Set a reminder on a chat message",
    "team_chat:delete:reminder": "Delete the reminder on a chat message",
    "team_chat:read:list_reminders": "List the authenticated user's chat message reminders",
    "team_chat:update:chat_control:admin": "Star or unstar a chat channel or contact",
    "team_chat:read:list_user_sessions:admin": "List a user's chat conversations and channels",
    "team_chat:read:list_contacts": "List the authenticated user's chat contacts",
    "team_chat:read:contact": "Get one of the authenticated user's chat contacts",
    "contact:read:list_contacts:admin": "Search the account's company contacts",
    "zoom_chat:write:personal_contact:admin": "Create a user-managed personal contact",
    "zoom_chat:delete:personal_contact:admin": "Delete a user-managed personal contact",
    "zoom_chat:update:personal_contact:admin": "Update a user-managed personal contact",
    "contact_group:read:list_groups:admin": "List the account's IM directory groups",
    "contact_group:write:group:admin": "Create an IM directory group",
    "contact_group:read:group:admin": "Get an IM directory group",
    "contact_group:delete:group:admin": "Delete an IM directory group",
    "contact_group:update:group:admin": "Update an IM directory group",
    "contact_group:read:list_members:admin": "List the members of an IM directory group",
    "contact_group:write:member:admin": "Add members to an IM directory group",
    "contact_group:delete:member:admin": "Remove a member from an IM directory group",
    "team_chat:write:contact_information:admin": "Invite people to become a user's chat contacts",
    "team_chat:read:list_legal_hold_matters:admin": "List the account's chat legal hold matters",
    "team_chat:write:legal_hold_matter:admin": "Create a chat legal hold matter",
    "team_chat:delete:legal_hold_matter:admin": "Delete a chat legal hold matter",
    "team_chat:update:legal_hold_matter:admin": "Update a chat legal hold matter",
    "team_chat:read:list_legal_hold_matter_files:admin": "List the files held by a chat legal hold matter",
    "report:read:list_chat_sessions:admin": "Report chat sessions active in a date range",
    "report:read:chat_session:admin": "Report the messages in one chat session over a date range",
    "team_chat:read:list_shared_spaces:admin": "List the authenticated user's shared spaces",
    "team_chat:write:shared_space:admin": "Create a shared space",
    "team_chat:read:shared_space:admin": "Get a shared space",
    "team_chat:delete:shared_space:admin": "Delete a shared space",
    "team_chat:update:shared_space:admin": "Update a shared space's name or settings",
    "team_chat:write:shared_space_administrators:admin": "Promote shared space members to administrators",
    "team_chat:delete:shared_space_administrators:admin": "Demote shared space administrators to members",
    "team_chat:read:list_shared_space_channels:admin": "List the chat channels in a shared space",
    "team_chat:update:shared_space_channels": "Move chat channels into or out of a shared space",
    "team_chat:read:list_shared_space_members:admin": "List the members of a shared space",
    "team_chat:write:shared_space_members:admin": "Add members to a shared space",
    "team_chat:delete:shared_space_members:admin": "Remove members from a shared space",
    "team_chat:update:shared_space_owner:admin": "Transfer ownership of a shared space",
    "email:read:list_drafts:admin": "List the draft emails in a Zoom Mail mailbox",
    "email:write:draft:admin": "Create a draft email in a Zoom Mail mailbox",
    "email:write:send_draft:admin": "Send an existing draft email",
    "email:read:draft:admin": "Get a draft email",
    "email:update:draft:admin": "Replace the content of a draft email",
    "email:delete:draft:admin": "Delete a draft email",
    "email:read:history:admin": "List changes to a mailbox since a history ID",
    "email:read:list_labels:admin": "List the labels in a mailbox",
    "email:write:label:admin": "Create a label in a mailbox",
    "email:read:label:admin": "Get a mailbox label",
    "email:update:label:admin": "Replace a mailbox label",
    "email:delete:label:admin": "Delete a mailbox label",
    "email:read:profile:admin": "Get a mailbox's profile and message counts",
    "email:read:list_msgs:admin": "List or search the emails in a mailbox",
    "email:write:msg:admin": "Insert an email into a mailbox without sending it",
    "email:write:batch_delete_msgs:admin": "Permanently delete several emails",
    "email:write:batch_modify_msgs:admin": "Add or remove labels on several emails",
    "email:write:send_msg:admin": "Send an email from a mailbox",
    "email:read:msg:admin": "Get an email",
    "email:delete:msg:admin": "Permanently delete an email",
    "email:write:modify_msg:admin": "Add or remove labels on an email",
    "email:write:trash_msg:admin": "Move an email to the trash folder",
    "email:write:untrash_msg:admin": "Move an email out of the trash folder",
    "email:read:attachment:admin": "Get an email attachment as base64url data",
    "email:read:setting_vacation:admin": "Get a mailbox's vacation auto reply setting",
    "email:update:setting_vacation:admin": "Change a mailbox's vacation auto reply setting",
    "email:read:list_setting_delegates:admin": "List the delegates of a mailbox",
    "email:write:setting_delegate:admin": "Grant a delegate access to a mailbox",
    "email:read:setting_delegate:admin": "Get a mailbox delegate",
    "email:delete:setting_delegate:admin": "Revoke a delegate's access to a mailbox",
    "email:read:list_setting_filters:admin": "List a mailbox's email filters",
    "email:write:setting_filter:admin": "Create an email filter in a mailbox",
    "email:read:setting_filter:admin": "Get an email filter",
    "email:delete:setting_filter:admin": "Delete an email filter",
    "email:read:list_threads:admin": "List or search the email threads in a mailbox",
    "email:read:thread:admin": "Get an email thread and its messages",
    "email:delete:thread:admin": "Permanently delete an email thread",
    "email:write:thread:admin": "Add or remove labels on every email in a thread",
    "email:write:trash_thread:admin": "Move an email thread to the trash folder",
    "email:write:untrash_thread:admin": "Move an email thread out of the trash folder",
    "calendar:read:list_acl:admin": "List the sharing rules of a Zoom Calendar",
    "calendar:write:acl:admin": "Share a Zoom Calendar by adding a sharing rule",
    "calendar:read:acl:admin": "Get a calendar sharing rule",
    "calendar:delete:acl:admin": "Delete a calendar sharing rule",
    "calendar:update:acl:admin": "Change a calendar sharing rule",
    "calendar:read:list_calendar_lists": "List the calendars in a user's calendar list",
    "calendar:write:calendar_list": "Add an existing calendar to a user's calendar list",
    "calendar:read:calendar_list": "Get a calendar from a user's calendar list",
    "calendar:delete:calendar_list": "Remove a calendar from a user's calendar list",
    "calendar:update:calendar_list": "Change how a calendar appears in a user's calendar list",
    "calendar:write:calendar:admin": "Create a secondary Zoom Calendar",
    "calendar:read:calendar:admin": "Get a Zoom Calendar",
    "calendar:delete:calendar:admin": "Delete a secondary Zoom Calendar",
    "calendar:update:calendar:admin": "Change a Zoom Calendar's name, description or time zone",
    "calendar:read:color:admin": "Get the color palette for calendars and events",
    "calendar:read:list_events:admin": "List the events on a Zoom Calendar",
    "calendar:write:event:admin": "Create an event on a Zoom Calendar",
    "calendar:write:import_event:admin": "Import a private copy of an existing event into a calendar",
    "calendar:write:quick_add_event:admin": "Create a calendar event from a plain text description",
    "calendar:read:event:admin": "Get a calendar event",
    "calendar:delete:event:admin": "Delete a calendar event",
    "calendar:update:event:admin": "Change some fields of a calendar event",
    "calendar:read:instance_event:admin": "List the occurrences of a recurring calendar event",
    "calendar:write:move_event:admin": "Move a calendar event to another calendar",
    "calendar:read:list_settings": "List a user's calendar settings",
    "calendar:read:setting": "Get one of a user's calendar settings",
    "calendar:update:setting:admin": "Change one of a user's calendar settings",
    "whiteboard:read:list_sessions:admin": "List whiteboard editing sessions in a date range",
    "whiteboard:read:session:admin": "List the activities in a whiteboard session",
    "whiteboard:read:list_classification_labels:admin": "List the account's whiteboard classification labels",
    "whiteboard:write:classification_labels:admin": "Create a whiteboard classification label",
    "whiteboard:read:classification_labels:admin": "Get a whiteboard classification label",
    "whiteboard:delete:classification_labels:admin": "Delete a whiteboard classification label",
    "whiteboard:update:classification_labels:admin": "Update a whiteboard classification label",
    "whiteboard:update:whiteboard_classification:admin": "Apply a classification label to a whiteboard",
    "whiteboard:delete:whiteboard_classification:admin": "Remove the classification label from a whiteboard",
    "whiteboard:read:list_collaborators:admin": "List the collaborators of a whiteboard",
    "whiteboard:write:collaborator:admin": "Share a whiteboard with users or chat channels",
    "whiteboard:update:collaborator:admin": "Change collaborator roles on a whiteboard",
    "whiteboard:delete:collaborator:admin": "Remove a collaborator from a whiteboard",
    "whiteboard:read:content": "Get the content of a whiteboard",
    "whiteboard:write:content": "Add content to a whiteboard",
    "whiteboard:delete:content": "Delete content from a whiteboard",
    "whiteboard:read:list_whiteboards:admin": "List whiteboards",
    "whiteboard:write:whiteboard": "Create a whiteboard",
    "whiteboard:read:whiteboard:admin": "Get a whiteboard",
    "whiteboard:update:whiteboard:admin": "Rename a whiteboard",
    "whiteboard:delete:whiteboard:admin": "Delete a whiteboard",
    "whiteboard:write:export:admin": "Start exporting a whiteboard",
    "whiteboard:read:export:admin": "Get the status of a whiteboard export task",
    "whiteboard:write:import:admin": "Create a whiteboard by importing an uploaded file",
    "whiteboard:read:import:admin": "Get the status of a whiteboard import task",
    "whiteboard:read:list_projects:admin": "List whiteboard projects",
    "whiteboard:write:project:admin": "Create a whiteboard project",
    "whiteboard:read:project:admin": "Get a whiteboard project",
    "whiteboard:delete:project:admin": "Delete a whiteboard project",
    "whiteboard:update:project:admin": "Rename or describe a whiteboard project",
    "whiteboard:read:project_collaborator:admin": "List the collaborators of a whiteboard project",
    "whiteboard:write:project_collaborator:admin": "Share a whiteboard project with users",
    "whiteboard:update:project_collaborator:admin": "Change collaborator roles on a whiteboard project",
    "whiteboard:delete:project_collaborator:admin": "Remove a collaborator from a whiteboard project",
    "whiteboard:read:subproject:admin": "List the subprojects of a whiteboard project",
    "whiteboard:write:subproject:admin": "Create a subproject in a whiteboard project",
    "whiteboard:write:project_whiteboard:admin": "Move whiteboards into a project",
    "whiteboard:delete:project_whiteboard:admin": "Remove whiteboards from a project",
    "whiteboard:update:share_setting:admin": "Change who can open a whiteboard by link",
    "clips:read:list_user_clips:admin": "List a user's Zoom Clips",
    "clips:write:star_clips:admin": "Star or unstar several clips",
    "clips:read:list_collaborator:admin": "List the collaborators of a clip",
    "clips:write:collaborators:admin": "Share a clip with users",
    "clips:delete:collaborators:admin": "Remove collaborators from a clip",
    "clips:read:list_comments:admin": "List the comments on a clip",
    "clips:delete:comment:admin": "Delete a comment on a clip",
    "clips:read:clip:admin": "Get a clip",
    "clips:delete:clip:admin": "Move a clip to the trash",
    "clips:update:clip:admin": "Change a clip's title or description",
    "clips:read:chapters:admin": "Get the chapters of a clip",
    "clips:write:chapters:admin": "Set the chapters of a clip",
    "clips:write:duplicate": "Duplicate a clip",
    "clips:update:share_setting:admin": "Change who can view a clip by link",
    "clips:write:transfer_owner:admin": "Transfer clips to another owner",
    "clips:read:transfer_task_status:admin": "Get the status of a clip ownership transfer",
    "scheduler:read:routing:admin": "Get one response to a scheduler routing form",
    "scheduler:read:analytics:admin": "Report scheduler booking analytics for a date range",
    "scheduler:read:list_availability:admin": "List a user's scheduler availability rules",
    "scheduler:write:availability:admin": "Create a scheduler availability rule",
    "scheduler:read:availability:admin": "Get a scheduler availability rule",
    "scheduler:delete:availability:admin": "Delete a scheduler availability rule",
    "scheduler:update:availability:admin": "Change a scheduler availability rule",
    "scheduler:write:scheduled_event:admin": "Book a time slot on a schedule for an attendee",
    "scheduler:read:list_scheduled_events:admin": "List events booked through Zoom Scheduler",
    "scheduler:read:scheduled_event:admin": "Get an event booked through Zoom Scheduler",
    "scheduler:delete:scheduled_event:admin": "Cancel an event booked through Zoom Scheduler",
    "scheduler:update:scheduled_event:admin": "Change an event booked through Zoom Scheduler",
    "scheduler:read:scheduled_event_attendee:admin": "Get an attendee of a booked scheduler event",
    "scheduler:read:list_schedule:admin": "List a user's booking schedules",
    "scheduler:write:insert_schedule:admin": "Create a booking schedule",
    "scheduler:read:get_schedule:admin": "Get a booking schedule",
    "scheduler:delete:delete_schedule:admin": "Delete a booking schedule",
    "scheduler:update:patch_schedule:admin": "Change a booking schedule",
    "scheduler:write:single_use_link:admin": "Create a single use booking link for a schedule",
    "scheduler:write:share:admin": "Create a shareable booking link for schedules",
    "scheduler:read:user:admin": "Get a user's Zoom Scheduler profile",
}

_SCOPE_OPTIONS.extend(
    {
        "scope": scope,
        "label": label,
        "capabilities": [
            c["capability_id"] for c in CAPABILITIES if scope in c["required_scopes"]
        ],
        "default": False,
    }
    for scope, label in _SCOPE_LABELS.items()
)
