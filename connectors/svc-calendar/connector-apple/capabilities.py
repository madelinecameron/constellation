"""Apple Calendar (iCloud CalDAV) capability declarations."""

# CalDAV uses HTTP Basic auth — no OAuth scope strings. The capability-level
# scope split (read vs write vs freebusy) is the meaningful boundary.
_READ_SCOPE = "calendar_read"
_WRITE_SCOPE = "calendar_write"
_FREEBUSY_SCOPE = "calendar_freebusy"
_MANAGE_SCOPE = "calendars_manage"
_TASKS_READ_SCOPE = "tasks_read"
_TASKS_WRITE_SCOPE = "tasks_write"
_SHARING_SCOPE = "calendar_sharing"

_SCOPE_OPTIONS = [
    {
        "scope": _READ_SCOPE,
        "label": "Read your iCloud calendars and events",
        "capabilities": [
            "apple_calendar.list_calendars",
            "apple_calendar.list_events",
            "apple_calendar.get_event",
            "apple_calendar.sync_events",
            "apple_calendar.multiget_events",
            "apple_calendar.get_principal",
            "apple_calendar.get_calendar",
            "apple_calendar.search_events",
            "apple_calendar.list_inbox",
            "apple_calendar.list_calendar_shares",
            "apple_calendar.list_notifications",
        ],
        "default": True,
    },
    {
        "scope": _FREEBUSY_SCOPE,
        "label": "Check free/busy times on your iCloud calendars",
        "capabilities": [
            "apple_calendar.freebusy_query",
            "apple_calendar.query_attendee_freebusy",
        ],
        "default": True,
    },
    {
        "scope": _WRITE_SCOPE,
        "label": "Create, modify, and delete iCloud calendar events",
        "capabilities": [
            "apple_calendar.create_event",
            "apple_calendar.update_event",
            "apple_calendar.delete_event",
            "apple_calendar.import_event_ics",
            "apple_calendar.move_event",
            "apple_calendar.delete_inbox_item",
            "apple_calendar.respond_to_invitation",
        ],
        "default": False,
    },
    {
        "scope": _MANAGE_SCOPE,
        "label": "Create, rename, recolor, and delete iCloud calendars",
        "capabilities": [
            "apple_calendar.create_calendar",
            "apple_calendar.update_calendar",
            "apple_calendar.delete_calendar",
        ],
        "default": False,
    },
    {
        "scope": _TASKS_READ_SCOPE,
        "label": "Read tasks stored in iCloud task calendars",
        "capabilities": ["apple_calendar.list_todos"],
        "default": True,
    },
    {
        "scope": _TASKS_WRITE_SCOPE,
        "label": "Create, complete, edit, and delete tasks in iCloud task calendars",
        "capabilities": [
            "apple_calendar.create_todo",
            "apple_calendar.update_todo",
            "apple_calendar.delete_todo",
        ],
        "default": False,
    },
    {
        "scope": _SHARING_SCOPE,
        "label": "Share or publish iCloud calendars and answer share invitations",
        "capabilities": [
            "apple_calendar.share_calendar",
            "apple_calendar.unshare_calendar",
            "apple_calendar.publish_calendar",
            "apple_calendar.unpublish_calendar",
            "apple_calendar.reply_share_invite",
            "apple_calendar.delete_notification",
        ],
        "default": False,
    },
]

_DT = {"type": "string", "description": "RFC 3339 datetime (e.g. 2026-05-19T15:00:00Z)"}
_URL = {"type": "string", "description": "Absolute CalDAV resource URL"}

_CALENDAR_URL = {
    "type": "string",
    "description": "Absolute CalDAV calendar URL",
    "x-enum-from": "apple_calendar.list_calendars",
}

_EVENT_URL = {
    "type": "string",
    "description": "Absolute CalDAV event URL",
    "x-enum-from": "apple_calendar.list_events",
}

_HOME_SET = {
    "type": "string",
    "description": "calendar_home_set from list_calendars or get_principal. Discovered when omitted.",
}

_CALENDAR_NAME = {
    "type": "string",
    "description": "Calendar name shown in Apple Calendar.",
}
_CALENDAR_DESCRIPTION = {
    "type": "string",
    "description": "Free-text calendar description.",
}
_CALENDAR_COLOR = {
    "type": "string",
    "pattern": "^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$",
    "description": "Hex color like #FF2968 or #FF2968FF.",
}
_CALENDAR_ORDER = {
    "type": "integer",
    "minimum": 0,
    "description": "Sort position in the calendar list. Lower numbers come first.",
}

_TODO_URL = {
    "type": "string",
    "description": "Task URL from list_todos.",
    "x-enum-from": "apple_calendar.list_todos",
}

_TODO_FIELDS = {
    "description": {
        "type": "string",
        "description": "Task notes. An empty string clears them.",
    },
    "due": {
        "type": "string",
        "description": "Due date YYYY-MM-DD or RFC 3339 datetime. An empty string clears it.",
    },
    "priority": {
        "type": "integer",
        "minimum": 0,
        "maximum": 9,
        "description": "1 is highest, 9 is lowest, 0 means no priority.",
    },
}

_NOTIFICATION_ITEM_URL = {
    "type": "string",
    "description": "Notification URL from list_notifications.",
    "x-enum-from": "apple_calendar.list_notifications",
}

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_ATTENDEE = {
    "anyOf": [
        {"type": "string", "description": "Email address"},
        {
            "type": "object",
            "properties": {
                "email": {"type": "string"},
                "name": {"type": "string"},
                "response_status": {
                    "type": "string",
                    "enum": ["NEEDS-ACTION", "ACCEPTED", "DECLINED", "TENTATIVE"],
                },
            },
            "required": ["email"],
        },
    ],
}


CAPABILITIES = [
    {
        "capability_id": "apple_calendar.list_calendars",
        "provider": "apple_calendar",
        "description": "Discover and list iCloud calendars for the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_home_set": {
                    "type": "string",
                    "description": "Pre-resolved calendar-home-set URL. Skips discovery when present.",
                },
            },
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.list_events",
        "provider": "apple_calendar",
        "description": "List events on a calendar (REPORT calendar-query)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "time_min": _DT,
                "time_max": _DT,
                "expand": {
                    "type": "boolean",
                    "description": "Expand recurring events into instances. Needs time_min and time_max.",
                },
            },
            "required": ["calendar_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.get_event",
        "provider": "apple_calendar",
        "description": "Fetch a single event by its CalDAV URL",
        "parameter_schema": {
            "type": "object",
            "properties": {"event_url": _URL},
            "required": ["event_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.create_event",
        "provider": "apple_calendar",
        "description": "Create a new event via PUT of an iCalendar (RFC 5545) body",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "uid": {
                    "type": "string",
                    "description": "Override UID; auto-generated if omitted",
                },
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "location": {"type": "string"},
                "dtstart": _DT,
                "dtend": _DT,
                "all_day": {
                    "type": "boolean",
                    "description": "If true, dtstart/dtend are YYYY-MM-DD",
                },
                "organizer": {"type": "string", "description": "Organizer email"},
                "attendees": {"type": "array", "items": _ATTENDEE},
            },
            "required": ["calendar_url", "summary", "dtstart", "dtend"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.update_event",
        "provider": "apple_calendar",
        "description": "Update an event by fetching, mutating, and PUT-ing back with If-Match",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_url": _EVENT_URL,
                "etag": {
                    "type": "string",
                    "description": "Optional explicit If-Match; falls back to a fresh GET",
                },
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "location": {"type": "string"},
                "dtstart": _DT,
                "dtend": _DT,
                "all_day": {"type": "boolean"},
                "organizer": {"type": "string"},
                "attendees": {"type": "array", "items": _ATTENDEE},
            },
            "required": ["event_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.delete_event",
        "provider": "apple_calendar",
        "description": "Delete an event via DELETE (optionally If-Match an etag)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_url": _EVENT_URL,
                "etag": {"type": "string"},
            },
            "required": ["event_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.sync_events",
        "provider": "apple_calendar",
        "description": "Incremental sync via REPORT sync-collection",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "sync_token": {
                    "type": "string",
                    "description": "Token from a previous sync_events call. Omit for an initial sync.",
                },
            },
            "required": ["calendar_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.multiget_events",
        "provider": "apple_calendar",
        "description": "Batch-fetch events by URL list via REPORT calendar-multiget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "event_urls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
            },
            "required": ["calendar_url", "event_urls"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.freebusy_query",
        "provider": "apple_calendar",
        "description": "Free/busy lookup via REPORT free-busy-query (returns busy ranges)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "time_min": _DT,
                "time_max": _DT,
            },
            "required": ["calendar_url", "time_min", "time_max"],
        },
        "required_scopes": [_FREEBUSY_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.get_principal",
        "provider": "apple_calendar",
        "description": "Get the signed-in user's CalDAV principal: name, addresses, home set, inbox and outbox",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.get_calendar",
        "provider": "apple_calendar",
        "description": "Get one calendar's properties, sync token, and your privileges on it",
        "parameter_schema": {
            "type": "object",
            "properties": {"calendar_url": _CALENDAR_URL},
            "required": ["calendar_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.create_calendar",
        "provider": "apple_calendar",
        "description": "Create a new iCloud calendar (MKCALENDAR)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _CALENDAR_NAME,
                "calendar_home_set": _HOME_SET,
                "calendar_id": {
                    "type": "string",
                    "pattern": "^[A-Za-z0-9._-]{1,64}$",
                    "description": "URL segment for the new calendar. A random ID is used when omitted.",
                },
                "description": _CALENDAR_DESCRIPTION,
                "color": _CALENDAR_COLOR,
                "order": _CALENDAR_ORDER,
                "components": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["VEVENT", "VTODO"]},
                    "minItems": 1,
                    "description": "What the calendar holds: VEVENT for events, VTODO for tasks. Default VEVENT.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [_MANAGE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.update_calendar",
        "provider": "apple_calendar",
        "description": "Rename, recolor, reorder, or re-describe a calendar (PROPPATCH)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "name": _CALENDAR_NAME,
                "description": _CALENDAR_DESCRIPTION,
                "color": _CALENDAR_COLOR,
                "order": _CALENDAR_ORDER,
            },
            "required": ["calendar_url"],
        },
        "required_scopes": [_MANAGE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.delete_calendar",
        "provider": "apple_calendar",
        "description": "Delete a calendar and every event in it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value. The delete fails if the calendar changed.",
                },
            },
            "required": ["calendar_url"],
        },
        "required_scopes": [_MANAGE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.search_events",
        "provider": "apple_calendar",
        "description": "Search a calendar's events by text in the title, notes, or location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "query": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Text to look for. Matching ignores letter case.",
                },
                "field": {
                    "type": "string",
                    "enum": ["SUMMARY", "DESCRIPTION", "LOCATION"],
                    "description": "Event field to search: title, notes, or location. Default SUMMARY.",
                },
                "time_min": _DT,
                "time_max": _DT,
            },
            "required": ["calendar_url", "query"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.import_event_ics",
        "provider": "apple_calendar",
        "description": "Create an event from a full iCalendar object, keeping recurrence rules and alarms",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "ics": {
                    "type": "string",
                    "maxLength": 262144,
                    "description": "iCalendar text starting with BEGIN:VCALENDAR. Its VEVENT UID names the resource.",
                },
            },
            "required": ["calendar_url", "ics"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.move_event",
        "provider": "apple_calendar",
        "description": "Move an event to another calendar (WebDAV MOVE)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_url": _EVENT_URL,
                "destination_calendar_url": {
                    "type": "string",
                    "description": "Calendar URL from list_calendars to move the event into.",
                    "x-enum-from": "apple_calendar.list_calendars",
                },
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value from list_events. The move fails if the event changed.",
                },
            },
            "required": ["event_url", "destination_calendar_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.list_todos",
        "provider": "apple_calendar",
        "description": "List tasks (VTODO) in a task calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "include_completed": {
                    "type": "boolean",
                    "description": "Also return completed tasks. Default false.",
                },
            },
            "required": ["calendar_url"],
        },
        "required_scopes": [_TASKS_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.create_todo",
        "provider": "apple_calendar",
        "description": "Add an open task with optional notes, due date and priority to a task calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "summary": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Task title.",
                },
                "uid": {
                    "type": "string",
                    "description": "Override the task UID. Generated when omitted.",
                },
                **_TODO_FIELDS,
            },
            "required": ["calendar_url", "summary"],
        },
        "required_scopes": [_TASKS_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.update_todo",
        "provider": "apple_calendar",
        "description": "Edit or complete a task, keeping every property you do not change",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "todo_url": _TODO_URL,
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value from list_todos. Falls back to a fresh GET.",
                },
                "summary": {
                    "type": "string",
                    "minLength": 1,
                    "description": "New task title.",
                },
                "completed": {
                    "type": "boolean",
                    "description": "True marks the task done, false reopens it.",
                },
                **_TODO_FIELDS,
            },
            "required": ["todo_url"],
        },
        "required_scopes": [_TASKS_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.delete_todo",
        "provider": "apple_calendar",
        "description": "Permanently remove a task; refuses URLs that are not tasks",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "todo_url": _TODO_URL,
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value from list_todos. The delete fails if the task changed.",
                },
            },
            "required": ["todo_url"],
        },
        "required_scopes": [_TASKS_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.list_inbox",
        "provider": "apple_calendar",
        "description": "List scheduling messages (invitations, replies, cancellations) in your inbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "schedule_inbox_url": {
                    "type": "string",
                    "description": "schedule_inbox_url from get_principal. Discovered when omitted.",
                },
            },
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.delete_inbox_item",
        "provider": "apple_calendar",
        "description": "Remove a processed scheduling message from your inbox",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_url": {
                    "type": "string",
                    "description": "Inbox item URL from list_inbox.",
                    "x-enum-from": "apple_calendar.list_inbox",
                },
            },
            "required": ["item_url"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.respond_to_invitation",
        "provider": "apple_calendar",
        "description": "Accept, decline, or tentatively accept an invitation; iCloud emails the organizer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_url": _EVENT_URL,
                "response": {
                    "type": "string",
                    "enum": ["ACCEPTED", "DECLINED", "TENTATIVE"],
                    "description": "Your answer to the invitation.",
                },
                "attendee_email": {
                    "type": "string",
                    "description": "One of your addresses from get_principal. All of them are tried when omitted.",
                },
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value from list_events. Falls back to a fresh GET.",
                },
            },
            "required": ["event_url", "response"],
        },
        "required_scopes": [_WRITE_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.query_attendee_freebusy",
        "provider": "apple_calendar",
        "description": "Ask the server for other people's busy times via your schedule outbox",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attendees": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "Email addresses of the people to check.",
                },
                "time_min": _DT,
                "time_max": _DT,
                "organizer": {
                    "type": "string",
                    "description": "Your email address. Taken from get_principal when omitted.",
                },
                "schedule_outbox_url": {
                    "type": "string",
                    "description": "schedule_outbox_url from get_principal. Discovered when omitted.",
                },
            },
            "required": ["attendees", "time_min", "time_max"],
        },
        "required_scopes": [_FREEBUSY_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.list_calendar_shares",
        "provider": "apple_calendar",
        "description": "List who a calendar is shared with, their access, and invite status",
        "parameter_schema": {
            "type": "object",
            "properties": {"calendar_url": _CALENDAR_URL},
            "required": ["calendar_url"],
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.share_calendar",
        "provider": "apple_calendar",
        "description": "Invite people to a calendar or change their access; iCloud emails each invitee and may refuse some",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "sharees": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "People to invite. Re-sending an address changes its access.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {
                                "type": "string",
                                "description": "Invitee email address.",
                            },
                            "access": {
                                "type": "string",
                                "enum": ["read", "read-write"],
                                "description": "View only, or view and edit. Defaults to read.",
                            },
                            "name": {
                                "type": "string",
                                "description": "Invitee display name.",
                            },
                        },
                        "required": ["email"],
                    },
                },
                "summary": {
                    "type": "string",
                    "description": "Short note shown in the invitation.",
                },
            },
            "required": ["calendar_url", "sharees"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.unshare_calendar",
        "provider": "apple_calendar",
        "description": "Revoke access for some sharees; reports any address iCloud refused",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_url": _CALENDAR_URL,
                "emails": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "Sharee email addresses from list_calendar_shares.",
                },
            },
            "required": ["calendar_url", "emails"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.publish_calendar",
        "provider": "apple_calendar",
        "description": "Make a calendar public; anyone with the returned link can subscribe",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"calendar_url": _CALENDAR_URL},
            "required": ["calendar_url"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.unpublish_calendar",
        "provider": "apple_calendar",
        "description": "Disable the public subscription link; existing subscribers stop getting updates",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"calendar_url": _CALENDAR_URL},
            "required": ["calendar_url"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.list_notifications",
        "provider": "apple_calendar",
        "description": "List calendar share invitations and replies in your notification collection",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_url": {
                    "type": "string",
                    "description": "notification_url from get_principal. Discovered when omitted.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Most notifications to fetch in full. Defaults to 25.",
                },
            },
        },
        "required_scopes": [_READ_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.reply_share_invite",
        "provider": "apple_calendar",
        "description": "Accept or decline an invitation to someone else's calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_item_url": _NOTIFICATION_ITEM_URL,
                "response": {
                    "type": "string",
                    "enum": ["accepted", "declined"],
                    "description": "Your answer to the share invitation.",
                },
                "summary": {
                    "type": "string",
                    "description": "Name for the shared calendar. Uses the invitation summary when omitted.",
                },
                "calendar_home_set": _HOME_SET,
            },
            "required": ["notification_item_url", "response"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "apple_calendar.delete_notification",
        "provider": "apple_calendar",
        "description": "Remove a share notification from your notification collection",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_item_url": _NOTIFICATION_ITEM_URL,
                "etag": {
                    "type": "string",
                    "description": "Optional If-Match value from list_notifications.",
                },
            },
            "required": ["notification_item_url"],
        },
        "required_scopes": [_SHARING_SCOPE],
        "scope_options": _SCOPE_OPTIONS,
    },
]
