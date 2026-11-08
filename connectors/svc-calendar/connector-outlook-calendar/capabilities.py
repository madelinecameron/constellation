"""Outlook Calendar capability declarations for the ConnectorService contract."""

SCOPE_CALENDARS_READ = "https://graph.microsoft.com/Calendars.Read"
SCOPE_CALENDARS_READWRITE = "https://graph.microsoft.com/Calendars.ReadWrite"
SCOPE_MAILBOX_SETTINGS_READ = "https://graph.microsoft.com/MailboxSettings.Read"
SCOPE_MAILBOX_SETTINGS_READWRITE = (
    "https://graph.microsoft.com/MailboxSettings.ReadWrite"
)
SCOPE_USER_READ = "https://graph.microsoft.com/User.Read"
SCOPE_CALENDARS_READ_SHARED = "https://graph.microsoft.com/Calendars.Read.Shared"
SCOPE_CALENDARS_READWRITE_SHARED = (
    "https://graph.microsoft.com/Calendars.ReadWrite.Shared"
)
SCOPE_GROUP_READ = "https://graph.microsoft.com/Group.Read.All"
SCOPE_GROUP_READWRITE = "https://graph.microsoft.com/Group.ReadWrite.All"
SCOPE_PLACE_READ = "https://graph.microsoft.com/Place.Read.All"
SCOPE_OFFLINE = "offline_access"

_READ = [SCOPE_CALENDARS_READ, SCOPE_OFFLINE]
_RW = [SCOPE_CALENDARS_READWRITE, SCOPE_OFFLINE]
_SETTINGS_READ = [SCOPE_MAILBOX_SETTINGS_READ, SCOPE_OFFLINE]
_SETTINGS_RW = [SCOPE_MAILBOX_SETTINGS_READWRITE, SCOPE_OFFLINE]
_USER = [SCOPE_USER_READ, SCOPE_OFFLINE]
_SHARED_READ = [SCOPE_CALENDARS_READ_SHARED, SCOPE_OFFLINE]
_SHARED_RW = [SCOPE_CALENDARS_READWRITE_SHARED, SCOPE_OFFLINE]
_GROUP_READ = [SCOPE_GROUP_READ, SCOPE_OFFLINE]
_GROUP_RW = [SCOPE_GROUP_READWRITE, SCOPE_OFFLINE]
_PLACE_READ = [SCOPE_PLACE_READ, SCOPE_OFFLINE]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_CALENDARS_READ,
        "label": "Read your Outlook calendar",
        "capabilities": [
            "outlook_calendar.list_calendars",
            "outlook_calendar.list_events",
            "outlook_calendar.calendar_view",
            "outlook_calendar.get_event",
            "outlook_calendar.get_schedule",
            "outlook_calendar.delta_events",
            "outlook_calendar.list_instances",
            "outlook_calendar.list_reminders",
            "outlook_calendar.get_calendar",
            "outlook_calendar.delta_calendars",
            "outlook_calendar.list_calendar_groups",
            "outlook_calendar.get_calendar_group",
            "outlook_calendar.list_calendar_group_calendars",
            "outlook_calendar.list_calendar_permissions",
            "outlook_calendar.get_calendar_permission",
            "outlook_calendar.list_event_attachments",
            "outlook_calendar.get_event_attachment",
            "outlook_calendar.get_event_extension",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CALENDARS_READWRITE,
        "label": "Create, edit, and respond to calendar events",
        "capabilities": [
            "outlook_calendar.create_event",
            "outlook_calendar.update_event",
            "outlook_calendar.delete_event",
            "outlook_calendar.respond_event",
            "outlook_calendar.forward_event",
            "outlook_calendar.cancel_event",
            "outlook_calendar.permanent_delete_event",
            "outlook_calendar.dismiss_reminder",
            "outlook_calendar.snooze_reminder",
            "outlook_calendar.create_calendar",
            "outlook_calendar.update_calendar",
            "outlook_calendar.delete_calendar",
            "outlook_calendar.permanent_delete_calendar",
            "outlook_calendar.create_calendar_group",
            "outlook_calendar.update_calendar_group",
            "outlook_calendar.delete_calendar_group",
            "outlook_calendar.create_calendar_permission",
            "outlook_calendar.update_calendar_permission",
            "outlook_calendar.delete_calendar_permission",
            "outlook_calendar.add_event_attachment",
            "outlook_calendar.delete_event_attachment",
            "outlook_calendar.create_event_extension",
            "outlook_calendar.update_event_extension",
            "outlook_calendar.delete_event_extension",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READ,
        "label": "Read your categories, time zone, and working hours",
        "capabilities": [
            "outlook_calendar.list_categories",
            "outlook_calendar.get_category",
            "outlook_calendar.get_mailbox_settings",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READWRITE,
        "label": "Manage your categories, time zone, and working hours",
        "capabilities": [
            "outlook_calendar.create_category",
            "outlook_calendar.update_category",
            "outlook_calendar.delete_category",
            "outlook_calendar.update_mailbox_settings",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ,
        "label": "Read your basic profile, groups, and supported time zones",
        "capabilities": [
            "outlook_calendar.get_me",
            "outlook_calendar.list_time_zones",
            "outlook_calendar.list_supported_languages",
            "outlook_calendar.list_groups",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CALENDARS_READ_SHARED,
        "label": "Read shared calendars and suggest meeting times (work or school only)",
        "capabilities": [
            "outlook_calendar.find_meeting_times",
            "outlook_calendar.list_shared_calendars",
            "outlook_calendar.get_shared_calendar",
            "outlook_calendar.list_shared_events",
            "outlook_calendar.shared_calendar_view",
            "outlook_calendar.get_shared_event",
            "outlook_calendar.delta_shared_events",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDARS_READWRITE_SHARED,
        "label": "Edit events on calendars other people share or delegate to you",
        "capabilities": [
            "outlook_calendar.create_shared_event",
            "outlook_calendar.update_shared_event",
            "outlook_calendar.delete_shared_event",
            "outlook_calendar.respond_shared_event",
            "outlook_calendar.cancel_shared_event",
            "outlook_calendar.forward_shared_event",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GROUP_READ,
        "label": "Read Microsoft 365 group calendars (needs admin consent)",
        "capabilities": [
            "outlook_calendar.get_group_calendar",
            "outlook_calendar.list_group_events",
            "outlook_calendar.group_calendar_view",
            "outlook_calendar.get_group_event",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GROUP_READWRITE,
        "label": "Edit Microsoft 365 group calendar events (needs admin consent)",
        "capabilities": [
            "outlook_calendar.create_group_event",
            "outlook_calendar.update_group_event",
            "outlook_calendar.delete_group_event",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PLACE_READ,
        "label": "Read meeting rooms and workspaces (needs admin consent)",
        "capabilities": [
            "outlook_calendar.list_places",
            "outlook_calendar.list_room_list_places",
            "outlook_calendar.get_place",
        ],
        "default": False,
    },
]

_DATETIME_PROPERTY = {
    "type": "string",
    "description": "ISO 8601 datetime, e.g. 2026-04-23T15:00:00. Without offset, uses the timezone param or UTC.",
}

_CALENDAR_ID = {
    "type": "string",
    "x-enum-from": "outlook_calendar.list_calendars",
}

_EVENT_ID = {
    "type": "string",
    "x-enum-from": "outlook_calendar.list_events",
}

_CALENDAR_GROUP_ID = {
    "type": "string",
    "description": "Calendar group ID from list_calendar_groups.",
    "x-enum-from": "outlook_calendar.list_calendar_groups",
}

_PERMISSION_ID = {
    "type": "string",
    "description": "Sharing permission ID from list_calendar_permissions.",
    "x-enum-from": "outlook_calendar.list_calendar_permissions",
}

_ATTACHMENT_ID = {
    "type": "string",
    "description": "Attachment ID from list_event_attachments.",
    "x-enum-from": "outlook_calendar.list_event_attachments",
}

_CATEGORY_ID = {
    "type": "string",
    "description": "Category ID from list_categories.",
    "x-enum-from": "outlook_calendar.list_categories",
}

_TIMEZONE = {
    "type": "string",
    "description": "IANA or Windows time zone name for datetimes, e.g. Europe/Copenhagen.",
}

_OPTIONAL_CALENDAR_ID = {
    **_CALENDAR_ID,
    "description": "Calendar ID from list_calendars. Omit to use the default calendar.",
}

_TOP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 250,
    "default": 50,
    "description": "Maximum number of items to return.",
}

_CALENDAR_COLOR = {
    "type": "string",
    "enum": [
        "auto",
        "lightBlue",
        "lightGreen",
        "lightOrange",
        "lightGray",
        "lightYellow",
        "lightTeal",
        "lightPink",
        "lightBrown",
        "lightRed",
    ],
    "description": "Color theme shown for the calendar in Outlook.",
}

_CALENDAR_ROLE = {
    "type": "string",
    "enum": [
        "none",
        "freeBusyRead",
        "limitedRead",
        "read",
        "write",
        "delegateWithoutPrivateEventAccess",
        "delegateWithPrivateEventAccess",
    ],
    "description": "Access level to grant, from free/busy only up to full delegate.",
}

_CATEGORY_COLOR = {
    "type": "string",
    "enum": ["none"] + [f"preset{i}" for i in range(25)],
    "description": "Outlook color preset (preset0 is red, preset1 orange, and so on).",
}

_EXTENSION_NAME = {
    "type": "string",
    "description": "Unique extension name in reverse DNS form, e.g. com.example.tracking.",
}

_EVENT_EXTRA_PROPERTIES = {
    "recurrence": {
        "type": "object",
        "description": "Graph patternedRecurrence object with pattern and range.",
    },
    "importance": {
        "type": "string",
        "enum": ["low", "normal", "high"],
        "description": "Importance flag shown to attendees.",
    },
    "is_reminder_on": {
        "type": "boolean",
        "description": "Whether Outlook shows a reminder before the event.",
    },
    "reminder_minutes_before_start": {
        "type": "integer",
        "minimum": 0,
        "description": "Minutes before the start time that the reminder fires.",
    },
    "allow_new_time_proposals": {
        "type": "boolean",
        "description": "Whether invitees may propose a different time.",
    },
    "response_requested": {
        "type": "boolean",
        "description": "Whether the organizer wants invitees to send a response.",
    },
    "hide_attendees": {
        "type": "boolean",
        "description": "When true, each attendee sees only themselves on the invite.",
    },
}

_SHARED_USER_ID = {
    "type": "string",
    "description": "Email or user ID of the calendar owner, from a shared calendar's owner field.",
}

_SHARED_CALENDAR_ID = {
    "type": "string",
    "description": "Calendar ID from list_shared_calendars. Omit to use the owner's default calendar.",
    "x-enum-from": "outlook_calendar.list_shared_calendars",
}

_SHARED_EVENT_ID = {
    "type": "string",
    "description": "Event ID from list_shared_events or shared_calendar_view.",
    "x-enum-from": "outlook_calendar.list_shared_events",
}

_GROUP_ID = {
    "type": "string",
    "description": "Microsoft 365 group ID from list_groups.",
    "x-enum-from": "outlook_calendar.list_groups",
}

_GROUP_EVENT_ID = {
    "type": "string",
    "description": "Event ID from list_group_events or group_calendar_view.",
    "x-enum-from": "outlook_calendar.list_group_events",
}

_WINDOW_START = {**_DATETIME_PROPERTY, "description": "Start of the window, ISO 8601."}
_WINDOW_END = {**_DATETIME_PROPERTY, "description": "End of the window, ISO 8601."}

_EVENT_LIST_PROPERTIES = {
    "top": {
        "type": "integer",
        "minimum": 1,
        "maximum": 200,
        "default": 50,
        "description": "Maximum number of events to return.",
    },
    "skip": {
        "type": "integer",
        "minimum": 0,
        "description": "Number of events to skip, for paging.",
    },
    "filter": {
        "type": "string",
        "description": "OData $filter expression, e.g. start/dateTime ge '2026-05-01'.",
    },
    "timezone": _TIMEZONE,
}

_VIEW_TOP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 500,
    "default": 100,
    "description": "Maximum number of events to return.",
}

_EVENT_FIELDS = {
    "subject": {"type": "string", "description": "Event title."},
    "start_datetime": {**_DATETIME_PROPERTY},
    "end_datetime": {**_DATETIME_PROPERTY},
    "timezone": _TIMEZONE,
    "is_all_day": {
        "type": "boolean",
        "description": "Whether the event lasts the whole day.",
    },
    "body": {"type": "string", "description": "Event description."},
    "body_type": {
        "type": "string",
        "enum": ["Text", "HTML"],
        "description": "Format of the body. Defaults to Text.",
    },
    "location": {"type": "string", "description": "Location name shown on the event."},
    "attendees": {
        "type": "array",
        "description": "Attendee emails, or objects with email and type.",
        "items": {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "object",
                    "properties": {
                        "email": {"type": "string"},
                        "type": {
                            "type": "string",
                            "enum": ["required", "optional", "resource"],
                        },
                    },
                    "required": ["email"],
                },
            ],
        },
    },
    "categories": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Category names from list_categories.",
    },
    "show_as": {
        "type": "string",
        "enum": ["free", "tentative", "busy", "oof", "workingElsewhere", "unknown"],
        "description": "Free/busy status shown for the event.",
    },
    "sensitivity": {
        "type": "string",
        "enum": ["normal", "personal", "private", "confidential"],
        "description": "Privacy level of the event.",
    },
    "online_meeting": {
        "type": "boolean",
        "description": "When true, attaches a Teams meeting.",
    },
    **_EVENT_EXTRA_PROPERTIES,
}

_TRANSACTION_ID = {
    "type": "string",
    "description": "Client-chosen unique key so a retried create does not duplicate the event.",
}

_PLACE_LIST_PROPERTIES = {
    "top": {
        "type": "integer",
        "minimum": 1,
        "maximum": 500,
        "default": 100,
        "description": "Maximum number of places to return.",
    },
    "skip": {
        "type": "integer",
        "minimum": 0,
        "description": "Number of places to skip, for paging.",
    },
}

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}


CAPABILITIES = [
    {
        "capability_id": "outlook_calendar.list_calendars",
        "provider": "outlook_calendar",
        "description": "List the user's calendars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_events",
        "provider": "outlook_calendar",
        "description": "List events on a calendar (master series, not expanded)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID,
                "top": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
                "skip": {"type": "integer", "minimum": 0},
                "filter": {"type": "string"},
                "orderby": {"type": "string"},
                "select": {"type": "string"},
                "timezone": {"type": "string"},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.calendar_view",
        "provider": "outlook_calendar",
        "description": "List events in a window with recurrences expanded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID,
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "select": {"type": "string"},
                "timezone": {"type": "string"},
            },
            "required": ["start_datetime", "end_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_event",
        "provider": "outlook_calendar",
        "description": "Fetch a single event with full body and recurrence",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "timezone": {"type": "string"},
            },
            "required": ["event_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_event",
        "provider": "outlook_calendar",
        "description": "Create a calendar event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID,
                "subject": {"type": "string"},
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "timezone": {
                    "type": "string",
                    "description": "IANA tz (e.g. Europe/Copenhagen) or Windows tz",
                },
                "is_all_day": {"type": "boolean"},
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["Text", "HTML"],
                    "default": "Text",
                },
                "location": {"type": "string"},
                "attendees": {
                    "type": "array",
                    "items": {
                        "anyOf": [
                            {"type": "string"},
                            {
                                "type": "object",
                                "properties": {
                                    "email": {"type": "string"},
                                    "type": {
                                        "type": "string",
                                        "enum": ["required", "optional", "resource"],
                                    },
                                },
                                "required": ["email"],
                            },
                        ],
                    },
                },
                "categories": {"type": "array", "items": {"type": "string"}},
                "show_as": {
                    "type": "string",
                    "enum": [
                        "free",
                        "tentative",
                        "busy",
                        "oof",
                        "workingElsewhere",
                        "unknown",
                    ],
                },
                "sensitivity": {
                    "type": "string",
                    "enum": ["normal", "personal", "private", "confidential"],
                },
                "online_meeting": {"type": "boolean"},
                **_EVENT_EXTRA_PROPERTIES,
                "transaction_id": {
                    "type": "string",
                    "description": "Client-chosen unique key so a retried create does not duplicate the event.",
                },
            },
            "required": ["subject", "start_datetime", "end_datetime"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_event",
        "provider": "outlook_calendar",
        "description": "Patch fields on an existing event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "subject": {"type": "string"},
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "timezone": {"type": "string"},
                "is_all_day": {"type": "boolean"},
                "body": {"type": "string"},
                "body_type": {"type": "string", "enum": ["Text", "HTML"]},
                "location": {"type": "string"},
                "attendees": {"type": "array"},
                "categories": {"type": "array", "items": {"type": "string"}},
                "show_as": {"type": "string"},
                "sensitivity": {"type": "string"},
                "online_meeting": {"type": "boolean"},
                **_EVENT_EXTRA_PROPERTIES,
            },
            "required": ["event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_event",
        "provider": "outlook_calendar",
        "description": "Delete an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
            },
            "required": ["event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.respond_event",
        "provider": "outlook_calendar",
        "description": "Accept, tentatively accept, or decline an invitation",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "response": {
                    "type": "string",
                    "enum": ["accept", "tentative", "decline"],
                },
                "comment": {"type": "string"},
                "send_response": {"type": "boolean", "default": True},
                "proposed_start_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "Start of a new time to propose. Only with tentative or decline.",
                },
                "proposed_end_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "End of a new time to propose. Only with tentative or decline.",
                },
                "timezone": _TIMEZONE,
            },
            "required": ["event_id", "response"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_schedule",
        "provider": "outlook_calendar",
        "description": "Free/busy lookup across users' calendars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedules": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Email addresses to query",
                    "minItems": 1,
                },
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "timezone": {"type": "string"},
                "availability_view_interval": {
                    "type": "integer",
                    "minimum": 5,
                    "maximum": 1440,
                    "default": 30,
                    "description": "Resolution of the availabilityView string in minutes",
                },
            },
            "required": ["schedules", "start_datetime", "end_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_instances",
        "provider": "outlook_calendar",
        "description": "Expand a recurring event series into instance occurrences",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "select": {"type": "string"},
                "timezone": {"type": "string"},
            },
            "required": ["event_id", "start_datetime", "end_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.forward_event",
        "provider": "outlook_calendar",
        "description": "Forward an existing event to additional recipients",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "to_recipients": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "comment": {"type": "string"},
            },
            "required": ["event_id", "to_recipients"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.cancel_event",
        "provider": "outlook_calendar",
        "description": "Cancel a meeting and notify attendees",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID,
                "comment": {"type": "string"},
            },
            "required": ["event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.find_meeting_times",
        "provider": "outlook_calendar",
        "description": "Suggest meeting times across attendees (work or school accounts only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attendees": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "meeting_duration": {
                    "type": "string",
                    "description": "ISO 8601 duration (e.g. PT1H)",
                },
                "max_candidates": {"type": "integer", "minimum": 1, "maximum": 100},
                "minimum_attendee_percentage": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 100,
                },
                "time_constraint": {"type": "object"},
                "location_constraint": {"type": "object"},
            },
            "required": ["attendees"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delta_events",
        "provider": "outlook_calendar",
        "description": "Incremental sync of events in a window via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_datetime": _DATETIME_PROPERTY,
                "end_datetime": _DATETIME_PROPERTY,
                "delta_link": {"type": "string"},
                "timezone": {"type": "string"},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.permanent_delete_event",
        "provider": "outlook_calendar",
        "description": "Permanently delete an event so it cannot be recovered",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
            },
            "required": ["event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.dismiss_reminder",
        "provider": "outlook_calendar",
        "description": "Dismiss the reminder for an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
            },
            "required": ["event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.snooze_reminder",
        "provider": "outlook_calendar",
        "description": "Snooze an event reminder until a new time",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "new_reminder_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "When the reminder should fire again, ISO 8601.",
                },
                "timezone": _TIMEZONE,
            },
            "required": ["event_id", "new_reminder_datetime"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_reminders",
        "provider": "outlook_calendar",
        "description": "List event reminders that fire within a time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "Start of the window, ISO 8601.",
                },
                "end_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "End of the window, ISO 8601.",
                },
                "timezone": _TIMEZONE,
            },
            "required": ["start_datetime", "end_datetime"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_calendar",
        "provider": "outlook_calendar",
        "description": "Fetch one calendar's properties, or the default calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_calendar",
        "provider": "outlook_calendar",
        "description": "Create a new calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Display name for the new calendar.",
                },
                "color": _CALENDAR_COLOR,
                "calendar_group_id": {
                    **_CALENDAR_GROUP_ID,
                    "description": "Calendar group ID from list_calendar_groups. Omit for the default group.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_calendar",
        "provider": "outlook_calendar",
        "description": "Rename, recolor, or set a calendar as default",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID,
                    "description": "Calendar ID from list_calendars.",
                },
                "name": {
                    "type": "string",
                    "description": "New display name for the calendar.",
                },
                "color": _CALENDAR_COLOR,
                "is_default": {
                    "type": "boolean",
                    "description": "Set true to make this the default calendar for new events.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_calendar",
        "provider": "outlook_calendar",
        "description": "Delete a calendar and the events in it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID,
                    "description": "Calendar ID from list_calendars.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.permanent_delete_calendar",
        "provider": "outlook_calendar",
        "description": "Permanently delete a calendar so it cannot be recovered",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID,
                    "description": "Calendar ID from list_calendars.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delta_calendars",
        "provider": "outlook_calendar",
        "description": "Incremental sync of the calendar list via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delta_link": {
                    "type": "string",
                    "description": "next_delta_link from a previous delta_calendars call. Omit for a full sync.",
                },
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_calendar_groups",
        "provider": "outlook_calendar",
        "description": "List the user's calendar groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": _TOP,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_calendar_group",
        "provider": "outlook_calendar",
        "description": "Fetch one calendar group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_group_id": _CALENDAR_GROUP_ID,
            },
            "required": ["calendar_group_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_calendar_group",
        "provider": "outlook_calendar",
        "description": "Create a calendar group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Display name for the new calendar group.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_calendar_group",
        "provider": "outlook_calendar",
        "description": "Rename a calendar group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_group_id": _CALENDAR_GROUP_ID,
                "name": {
                    "type": "string",
                    "description": "New display name for the calendar group.",
                },
            },
            "required": ["calendar_group_id", "name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_calendar_group",
        "provider": "outlook_calendar",
        "description": "Delete a calendar group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_group_id": _CALENDAR_GROUP_ID,
            },
            "required": ["calendar_group_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_calendar_group_calendars",
        "provider": "outlook_calendar",
        "description": "List the calendars in a calendar group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_group_id": _CALENDAR_GROUP_ID,
                "top": _TOP,
            },
            "required": ["calendar_group_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_calendar_permissions",
        "provider": "outlook_calendar",
        "description": "List who a calendar is shared with and their access level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_calendar_permission",
        "provider": "outlook_calendar",
        "description": "Fetch one calendar sharing permission",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
                "permission_id": _PERMISSION_ID,
            },
            "required": ["permission_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_calendar_permission",
        "provider": "outlook_calendar",
        "description": "Share a calendar with a person at a chosen access level",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
                "email": {
                    "type": "string",
                    "description": "Email address of the person to share with.",
                },
                "name": {
                    "type": "string",
                    "description": "Display name of the person to share with.",
                },
                "role": _CALENDAR_ROLE,
                "is_inside_organization": {
                    "type": "boolean",
                    "description": "Whether the person is in the same organization as you.",
                },
                "is_removable": {
                    "type": "boolean",
                    "description": "Whether the share can later be removed.",
                },
            },
            "required": ["email", "role"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_calendar_permission",
        "provider": "outlook_calendar",
        "description": "Change the access level of an existing calendar share",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
                "permission_id": _PERMISSION_ID,
                "role": _CALENDAR_ROLE,
            },
            "required": ["permission_id", "role"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_calendar_permission",
        "provider": "outlook_calendar",
        "description": "Stop sharing a calendar with a person",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _OPTIONAL_CALENDAR_ID,
                "permission_id": _PERMISSION_ID,
            },
            "required": ["permission_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_event_attachments",
        "provider": "outlook_calendar",
        "description": "List attachments on an event (metadata only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
            },
            "required": ["event_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_event_attachment",
        "provider": "outlook_calendar",
        "description": "Fetch one event attachment including its base64 content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "attachment_id": _ATTACHMENT_ID,
            },
            "required": ["event_id", "attachment_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.add_event_attachment",
        "provider": "outlook_calendar",
        "description": "Attach a small file (up to 3 MB) to an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "name": {
                    "type": "string",
                    "description": "File name shown on the event.",
                },
                "content_base64": {
                    "type": "string",
                    "description": "Base64 encoded file content, up to 3 MB.",
                },
                "content_type": {
                    "type": "string",
                    "description": "MIME type of the file, e.g. application/pdf.",
                },
                "is_inline": {
                    "type": "boolean",
                    "description": "Whether the file is embedded in the event body.",
                },
            },
            "required": ["event_id", "name", "content_base64"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_event_attachment",
        "provider": "outlook_calendar",
        "description": "Remove an attachment from an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "attachment_id": _ATTACHMENT_ID,
            },
            "required": ["event_id", "attachment_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_event_extension",
        "provider": "outlook_calendar",
        "description": "Store custom key-value data on an event as an open extension",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "extension_name": _EXTENSION_NAME,
                "data": {
                    "type": "object",
                    "description": "Custom properties to store, as a flat JSON object.",
                },
            },
            "required": ["event_id", "extension_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_event_extension",
        "provider": "outlook_calendar",
        "description": "Read custom data stored on an event by extension name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "extension_name": _EXTENSION_NAME,
            },
            "required": ["event_id", "extension_name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_event_extension",
        "provider": "outlook_calendar",
        "description": "Update custom data stored on an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "extension_name": _EXTENSION_NAME,
                "data": {
                    "type": "object",
                    "description": "Properties to set on the extension, as a flat JSON object.",
                },
            },
            "required": ["event_id", "extension_name", "data"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_event_extension",
        "provider": "outlook_calendar",
        "description": "Delete custom data stored on an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    **_EVENT_ID,
                    "description": "Event ID from list_events or calendar_view.",
                },
                "extension_name": _EXTENSION_NAME,
            },
            "required": ["event_id", "extension_name"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_categories",
        "provider": "outlook_calendar",
        "description": "List the user's Outlook categories",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _SETTINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_category",
        "provider": "outlook_calendar",
        "description": "Fetch one Outlook category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID,
            },
            "required": ["category_id"],
        },
        "required_scopes": _SETTINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_category",
        "provider": "outlook_calendar",
        "description": "Create an Outlook category for tagging events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Category name. Must be unique for the user.",
                },
                "color": _CATEGORY_COLOR,
            },
            "required": ["display_name"],
        },
        "required_scopes": _SETTINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_category",
        "provider": "outlook_calendar",
        "description": "Change the color of an Outlook category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID,
                "color": _CATEGORY_COLOR,
            },
            "required": ["category_id", "color"],
        },
        "required_scopes": _SETTINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_category",
        "provider": "outlook_calendar",
        "description": "Delete an Outlook category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID,
            },
            "required": ["category_id"],
        },
        "required_scopes": _SETTINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_mailbox_settings",
        "provider": "outlook_calendar",
        "description": "Read the user's time zone, working hours, and date and time formats",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _SETTINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_mailbox_settings",
        "provider": "outlook_calendar",
        "description": "Update the user's time zone or working hours",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "time_zone": {
                    "type": "string",
                    "description": "Mailbox time zone, e.g. Romance Standard Time or Europe/Copenhagen.",
                },
                "delegate_meeting_message_delivery": {
                    "type": "string",
                    "enum": [
                        "sendToDelegateAndInformationToPrincipal",
                        "sendToDelegateAndPrincipal",
                        "sendToDelegateOnly",
                    ],
                    "description": "Who receives meeting requests when the user has a calendar delegate.",
                },
                "working_hours": {
                    "type": "object",
                    "description": "Working hours to set. Only the fields given are changed.",
                    "properties": {
                        "days_of_week": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": [
                                    "sunday",
                                    "monday",
                                    "tuesday",
                                    "wednesday",
                                    "thursday",
                                    "friday",
                                    "saturday",
                                ],
                            },
                            "description": "Days the user works.",
                        },
                        "start_time": {
                            "type": "string",
                            "description": "Start of the working day, e.g. 08:00:00.0000000.",
                        },
                        "end_time": {
                            "type": "string",
                            "description": "End of the working day, e.g. 17:00:00.0000000.",
                        },
                        "time_zone": {
                            "type": "string",
                            "description": "Time zone the working hours are in.",
                        },
                    },
                },
            },
        },
        "required_scopes": _SETTINGS_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_time_zones",
        "provider": "outlook_calendar",
        "description": "List time zones the user's mailbox supports",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "standard": {
                    "type": "string",
                    "enum": ["Windows", "Iana"],
                    "description": "Naming standard for the returned zones. Defaults to Windows.",
                },
            },
        },
        "required_scopes": _USER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_me",
        "provider": "outlook_calendar",
        "description": "Fetch the signed-in user's basic profile",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _USER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_supported_languages",
        "provider": "outlook_calendar",
        "description": "List languages the user's mailbox supports",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": _USER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_shared_calendars",
        "provider": "outlook_calendar",
        "description": "List calendars of another user who shared or delegated them to you",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "top": _TOP,
            },
            "required": ["user_id"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_shared_calendar",
        "provider": "outlook_calendar",
        "description": "Fetch a shared or delegated calendar, or the owner's default calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "calendar_id": _SHARED_CALENDAR_ID,
            },
            "required": ["user_id"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_shared_events",
        "provider": "outlook_calendar",
        "description": "List events on a shared or delegated calendar (not expanded)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "calendar_id": _SHARED_CALENDAR_ID,
                **_EVENT_LIST_PROPERTIES,
            },
            "required": ["user_id"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.shared_calendar_view",
        "provider": "outlook_calendar",
        "description": "List events in a window on a shared calendar with recurrences expanded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "calendar_id": _SHARED_CALENDAR_ID,
                "start_datetime": _WINDOW_START,
                "end_datetime": _WINDOW_END,
                "top": _VIEW_TOP,
                "timezone": _TIMEZONE,
            },
            "required": ["user_id", "start_datetime", "end_datetime"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_shared_event",
        "provider": "outlook_calendar",
        "description": "Fetch one event from a shared or delegated calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
                "timezone": _TIMEZONE,
            },
            "required": ["user_id", "event_id"],
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delta_shared_events",
        "provider": "outlook_calendar",
        "description": "Incremental sync of a shared calendar's events in a window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_SHARED_USER_ID,
                    "description": "Email or user ID of the calendar owner. Not needed with delta_link.",
                },
                "start_datetime": _WINDOW_START,
                "end_datetime": _WINDOW_END,
                "delta_link": {
                    "type": "string",
                    "description": "next_delta_link from a previous delta_shared_events call.",
                },
                "timezone": _TIMEZONE,
            },
        },
        "required_scopes": _SHARED_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_shared_event",
        "provider": "outlook_calendar",
        "description": "Create an event on a calendar another user shared or delegated to you",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "calendar_id": _SHARED_CALENDAR_ID,
                **_EVENT_FIELDS,
                "transaction_id": _TRANSACTION_ID,
            },
            "required": ["user_id", "subject", "start_datetime", "end_datetime"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_shared_event",
        "provider": "outlook_calendar",
        "description": "Patch fields on an event in a shared or delegated calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
                **_EVENT_FIELDS,
            },
            "required": ["user_id", "event_id"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_shared_event",
        "provider": "outlook_calendar",
        "description": "Delete an event from a shared or delegated calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
            },
            "required": ["user_id", "event_id"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.respond_shared_event",
        "provider": "outlook_calendar",
        "description": "Accept, tentatively accept, or decline an invite on a shared calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
                "response": {
                    "type": "string",
                    "enum": ["accept", "tentative", "decline"],
                    "description": "How to answer the invitation.",
                },
                "comment": {
                    "type": "string",
                    "description": "Optional note sent to the organizer with the response.",
                },
                "send_response": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to send the response to the organizer.",
                },
                "proposed_start_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "Start of a new time to propose. Only with tentative or decline.",
                },
                "proposed_end_datetime": {
                    **_DATETIME_PROPERTY,
                    "description": "End of a new time to propose. Only with tentative or decline.",
                },
                "timezone": _TIMEZONE,
            },
            "required": ["user_id", "event_id", "response"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.cancel_shared_event",
        "provider": "outlook_calendar",
        "description": "Cancel a meeting on a shared or delegated calendar and notify attendees",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
                "comment": {
                    "type": "string",
                    "description": "Optional message sent to attendees with the cancellation.",
                },
            },
            "required": ["user_id", "event_id"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.forward_shared_event",
        "provider": "outlook_calendar",
        "description": "Forward an event on a shared or delegated calendar to more recipients",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _SHARED_USER_ID,
                "event_id": _SHARED_EVENT_ID,
                "to_recipients": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Email addresses to forward the event to.",
                },
                "comment": {
                    "type": "string",
                    "description": "Optional message included with the forwarded event.",
                },
            },
            "required": ["user_id", "event_id", "to_recipients"],
        },
        "required_scopes": _SHARED_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_groups",
        "provider": "outlook_calendar",
        "description": "List Microsoft 365 groups the user belongs to that have a calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 999,
                    "default": 100,
                    "description": "Maximum number of memberships to scan.",
                },
            },
        },
        "required_scopes": _USER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_group_calendar",
        "provider": "outlook_calendar",
        "description": "Fetch a Microsoft 365 group's calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
            },
            "required": ["group_id"],
        },
        "required_scopes": _GROUP_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_group_events",
        "provider": "outlook_calendar",
        "description": "List events on a Microsoft 365 group calendar (not expanded)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                **_EVENT_LIST_PROPERTIES,
            },
            "required": ["group_id"],
        },
        "required_scopes": _GROUP_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.group_calendar_view",
        "provider": "outlook_calendar",
        "description": "List group calendar events in a window with recurrences expanded",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "start_datetime": _WINDOW_START,
                "end_datetime": _WINDOW_END,
                "top": _VIEW_TOP,
                "timezone": _TIMEZONE,
            },
            "required": ["group_id", "start_datetime", "end_datetime"],
        },
        "required_scopes": _GROUP_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_group_event",
        "provider": "outlook_calendar",
        "description": "Fetch one event from a Microsoft 365 group calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "event_id": _GROUP_EVENT_ID,
                "timezone": _TIMEZONE,
            },
            "required": ["group_id", "event_id"],
        },
        "required_scopes": _GROUP_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.create_group_event",
        "provider": "outlook_calendar",
        "description": "Create an event on a Microsoft 365 group calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                **_EVENT_FIELDS,
                "transaction_id": _TRANSACTION_ID,
            },
            "required": ["group_id", "subject", "start_datetime", "end_datetime"],
        },
        "required_scopes": _GROUP_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.update_group_event",
        "provider": "outlook_calendar",
        "description": "Patch fields on a Microsoft 365 group calendar event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "event_id": _GROUP_EVENT_ID,
                **_EVENT_FIELDS,
            },
            "required": ["group_id", "event_id"],
        },
        "required_scopes": _GROUP_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.delete_group_event",
        "provider": "outlook_calendar",
        "description": "Delete an event from a Microsoft 365 group calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "event_id": _GROUP_EVENT_ID,
            },
            "required": ["group_id", "event_id"],
        },
        "required_scopes": _GROUP_RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_places",
        "provider": "outlook_calendar",
        "description": "List meeting rooms, room lists, workspaces, or other places in the tenant",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "place_type": {
                    "type": "string",
                    "enum": [
                        "room",
                        "room_list",
                        "workspace",
                        "building",
                        "floor",
                        "section",
                        "desk",
                    ],
                    "default": "room",
                    "description": "Kind of place to list. Defaults to room.",
                },
                **_PLACE_LIST_PROPERTIES,
            },
        },
        "required_scopes": _PLACE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.list_room_list_places",
        "provider": "outlook_calendar",
        "description": "List the rooms or workspaces in a room list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "room_list_email": {
                    "type": "string",
                    "description": "Room list email from list_places with place_type room_list.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["rooms", "workspaces"],
                    "default": "rooms",
                    "description": "Whether to list rooms or workspaces. Defaults to rooms.",
                },
                **_PLACE_LIST_PROPERTIES,
            },
            "required": ["room_list_email"],
        },
        "required_scopes": _PLACE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook_calendar.get_place",
        "provider": "outlook_calendar",
        "description": "Fetch one room, room list, or workspace by ID or email",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "place_id": {
                    "type": "string",
                    "description": "Place ID or email from list_places.",
                    "x-enum-from": "outlook_calendar.list_places",
                },
            },
            "required": ["place_id"],
        },
        "required_scopes": _PLACE_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]
