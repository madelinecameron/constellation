"""Google Calendar capability declarations."""

from constellation_connector.google import (
    SCOPE_CALENDAR_READONLY,
)

# Google Calendar v3 scopes.
SCOPE_CALENDAR = "https://www.googleapis.com/auth/calendar"
SCOPE_CALENDAR_EVENTS = "https://www.googleapis.com/auth/calendar.events"
SCOPE_CALENDAR_FREEBUSY = "https://www.googleapis.com/auth/calendar.freebusy"
SCOPE_CALENDAR_ACLS_RO = "https://www.googleapis.com/auth/calendar.acls.readonly"
SCOPE_CALENDAR_SETTINGS_RO = (
    "https://www.googleapis.com/auth/calendar.settings.readonly"
)
SCOPE_CALENDAR_ACLS = "https://www.googleapis.com/auth/calendar.acls"
SCOPE_CALENDAR_CALENDARS = "https://www.googleapis.com/auth/calendar.calendars"
SCOPE_CALENDAR_CALENDARLIST = "https://www.googleapis.com/auth/calendar.calendarlist"

_READ = [SCOPE_CALENDAR_READONLY]
_RW = [SCOPE_CALENDAR_EVENTS]
_FREEBUSY = [SCOPE_CALENDAR_FREEBUSY]
_ACLS_RO = [SCOPE_CALENDAR_ACLS_RO]
_ACLS = [SCOPE_CALENDAR_ACLS]
_SETTINGS_RO = [SCOPE_CALENDAR_SETTINGS_RO]
_CALENDARS = [SCOPE_CALENDAR_CALENDARS]
_CALENDARLIST = [SCOPE_CALENDAR_CALENDARLIST]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_CALENDAR_READONLY,
        "label": "Read your Google calendars and events",
        "capabilities": [
            "google_calendar.list_calendars",
            "google_calendar.list_events",
            "google_calendar.get_event",
            "google_calendar.events_delta",
            "google_calendar.list_instances",
            "google_calendar.list_colors",
            "google_calendar.get_calendar",
            "google_calendar.get_calendar_list_entry",
            "google_calendar.watch_calendar_list",
            "google_calendar.watch_events",
            "google_calendar.stop_channel",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CALENDAR_FREEBUSY,
        "label": "Check free/busy times",
        "capabilities": ["google_calendar.free_busy"],
        "default": True,
    },
    {
        "scope": SCOPE_CALENDAR_EVENTS,
        "label": "Create, modify, and delete events",
        "capabilities": [
            "google_calendar.create_event",
            "google_calendar.update_event",
            "google_calendar.delete_event",
            "google_calendar.move_event",
            "google_calendar.respond_event",
            "google_calendar.quick_add_event",
            "google_calendar.import_event",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDAR_ACLS_RO,
        "label": "Read calendar sharing rules (ACLs)",
        "capabilities": [
            "google_calendar.list_acl",
            "google_calendar.get_acl_rule",
            "google_calendar.watch_acl",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDAR_ACLS,
        "label": "Share calendars and change who has access",
        "capabilities": [
            "google_calendar.create_acl_rule",
            "google_calendar.update_acl_rule",
            "google_calendar.delete_acl_rule",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDAR_SETTINGS_RO,
        "label": "Read your Google Calendar user settings",
        "capabilities": [
            "google_calendar.list_settings",
            "google_calendar.get_setting",
            "google_calendar.watch_settings",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDAR_CALENDARS,
        "label": "Create, edit, and delete secondary calendars",
        "capabilities": [
            "google_calendar.create_calendar",
            "google_calendar.update_calendar",
            "google_calendar.delete_calendar",
            "google_calendar.clear_calendar",
            "google_calendar.transfer_calendar_ownership",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CALENDAR_CALENDARLIST,
        "label": "Add, hide, and remove calendars in your calendar list",
        "capabilities": [
            "google_calendar.subscribe_calendar",
            "google_calendar.update_calendar_list_entry",
            "google_calendar.unsubscribe_calendar",
        ],
        "default": False,
    },
]


def _send_updates():
    return {
        "type": "string",
        "enum": ["all", "externalOnly", "none"],
        "description": "Notification policy when modifying events with attendees",
    }


_DT = {"type": "string", "description": "ISO 8601"}

_CONFIRM = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be true to dispatch a destructive capability.",
}

_CALENDAR_ID_RESOLVED = {
    "type": "string",
    "x-enum-from": "google_calendar.list_calendars",
}

_EVENT_ID_RESOLVED = {
    "type": "string",
    "x-enum-from": "google_calendar.list_events",
}

_RULE_ID_RESOLVED = {
    "type": "string",
    "description": "ACL rule ID from list_acl, e.g. user:alice@example.com.",
    "x-enum-from": "google_calendar.list_acl",
    "x-enum-from-args": {"calendar_id": "$param:calendar_id"},
    "x-enum-value-path": "$.rules[*].id",
    "x-enum-depends-on": ["calendar_id"],
}

_ACL_ROLE = {
    "type": "string",
    "enum": ["none", "freeBusyReader", "reader", "writer", "owner"],
    "description": "Access level to grant on the calendar.",
}

_SEND_NOTIFICATIONS = {
    "type": "boolean",
    "description": "Whether Google emails the grantee about the sharing change. Defaults to true.",
}

_SYNC_TOKEN = {
    "type": "string",
    "description": "next_sync_token from a previous call to fetch only changes.",
}

_PAGE_TOKEN = {
    "type": "string",
    "description": "next_page_token from the previous response.",
}

_MIN_ACCESS_ROLE = {
    "type": "string",
    "enum": ["freeBusyReader", "reader", "writer", "owner"],
    "description": "Only return calendars where you have at least this access role.",
}

_EVENT_FILTERS = {
    "event_types": {
        "type": "array",
        "items": {
            "type": "string",
            "enum": [
                "default",
                "birthday",
                "focusTime",
                "fromGmail",
                "outOfOffice",
                "workingLocation",
            ],
        },
        "description": "Only return events of these types. Omit to return all types.",
    },
    "ical_uid": {
        "type": "string",
        "description": "Only return events with this iCalendar UID, from an event's ical_uid.",
    },
    "private_extended_property": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Private extended property filters written as name=value.",
    },
    "shared_extended_property": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Shared extended property filters written as name=value.",
    },
    "show_hidden_invitations": {
        "type": "boolean",
        "description": "Include invitations you have hidden from the calendar UI.",
    },
}

_EVENT_EXTRAS = {
    "event_type": {
        "type": "string",
        "enum": ["default", "birthday", "focusTime", "outOfOffice", "workingLocation"],
        "description": "Special event type. Pair non-default types with their properties.",
    },
    "birthday_properties": {
        "type": "object",
        "properties": {"type": {"type": "string", "enum": ["birthday"]}},
        "description": "Set {type: birthday} with event_type birthday, an all-day date and a yearly RRULE.",
    },
    "focus_time_properties": {
        "type": "object",
        "description": "Focus time settings in Google format, e.g. autoDeclineMode and chatStatus.",
    },
    "out_of_office_properties": {
        "type": "object",
        "description": "Out of office settings in Google format, e.g. autoDeclineMode.",
    },
    "working_location_properties": {
        "type": "object",
        "description": "Working location in Google format with type and homeOffice, officeLocation or customLocation.",
    },
    "extended_properties": {
        "type": "object",
        "description": "Custom key/value data as {private: {...}, shared: {...}} string maps.",
    },
    "attachments": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "fileUrl": {"type": "string"},
                "title": {"type": "string"},
                "mimeType": {"type": "string"},
            },
            "required": ["fileUrl"],
        },
        "description": "Google Drive file links to attach, each with a fileUrl. Max 25.",
    },
    "source": {
        "type": "object",
        "properties": {"url": {"type": "string"}, "title": {"type": "string"}},
        "description": "Link back to where the event came from, with url and title.",
    },
    "event_label_id": {
        "type": "string",
        "description": "Label ID from get_calendar label_properties. Replaces color_id; empty removes it.",
    },
}


def _event_extras(*exclude: str) -> dict:
    return {k: v for k, v in _EVENT_EXTRAS.items() if k not in exclude}


_CHANNEL = {
    "channel_id": {
        "type": "string",
        "description": "Unique ID you choose for this channel, such as a UUID.",
    },
    "address": {
        "type": "string",
        "description": "HTTPS URL that will receive Google's change notifications.",
    },
    "token": {
        "type": "string",
        "description": "Optional secret Google sends back in each notification header.",
    },
    "ttl_seconds": {
        "type": "integer",
        "minimum": 1,
        "description": "Requested channel lifetime in seconds. Google may cap it.",
    },
}

_CALENDAR_FIELDS = {
    "summary": {"type": "string", "description": "Calendar title."},
    "description": {
        "type": "string",
        "description": "Longer notes shown under the calendar title.",
    },
    "location": {
        "type": "string",
        "description": "Geographic location of the calendar as free text.",
    },
    "timezone": {
        "type": "string",
        "description": "IANA time zone name, e.g. Europe/Copenhagen.",
    },
    "label_properties": {
        "type": "object",
        "properties": {
            "eventLabels": {
                "type": "array",
                "maxItems": 200,
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "name": {"type": "string", "maxLength": 50},
                        "backgroundColor": {"type": "string"},
                    },
                    "required": ["backgroundColor"],
                },
            }
        },
        "description": "Event labels as {eventLabels: [...]}. Replaces the calendar's whole label list.",
    },
}

_CALENDAR_LIST_FIELDS = {
    "summary_override": {
        "type": "string",
        "description": "Your own display name for this calendar.",
    },
    "color_id": {
        "type": "string",
        "description": "Calendar color ID from list_colors.",
    },
    "background_color": {
        "type": "string",
        "description": "Hex background color like #0088aa. Overrides color_id.",
    },
    "foreground_color": {
        "type": "string",
        "description": "Hex foreground color like #ffffff. Overrides color_id.",
    },
    "hidden": {
        "type": "boolean",
        "description": "Hide the calendar from the calendar list.",
    },
    "selected": {
        "type": "boolean",
        "description": "Show the calendar's events in the calendar UI.",
    },
    "default_reminders": {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "method": {"type": "string", "enum": ["email", "popup"]},
                "minutes": {"type": "integer", "minimum": 0},
            },
            "required": ["method", "minutes"],
        },
        "description": "Default reminders for events on this calendar.",
    },
}

_EVENT_TIMING = {
    "start_datetime": {
        "type": "string",
        "description": "Start time in ISO 8601 with offset, for timed events.",
    },
    "end_datetime": {
        "type": "string",
        "description": "End time in ISO 8601 with offset, for timed events.",
    },
    "start_date": {
        "type": "string",
        "description": "All-day event start (YYYY-MM-DD).",
    },
    "end_date": {
        "type": "string",
        "description": "All-day event end (YYYY-MM-DD), exclusive.",
    },
    "timezone": {
        "type": "string",
        "description": "IANA time zone name applied to start and end, e.g. Europe/Copenhagen.",
    },
}


CAPABILITIES = [
    {
        "capability_id": "google_calendar.list_calendars",
        "provider": "google_calendar",
        "description": "List the user's calendar list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 10,
                },
                "page_token": {"type": "string"},
                "show_hidden": {"type": "boolean"},
                "show_deleted": {"type": "boolean"},
                "min_access_role": {
                    **_MIN_ACCESS_ROLE,
                    "description": "Only calendars where you have at least this role. Not allowed with sync_token.",
                },
                "sync_token": _SYNC_TOKEN,
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.list_events",
        "provider": "google_calendar",
        "description": "List events on a calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "time_min": _DT,
                "time_max": _DT,
                "q": {"type": "string"},
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 2500,
                    "default": 10,
                },
                "page_token": {"type": "string"},
                "single_events": {"type": "boolean", "default": True},
                "order_by": {"type": "string", "enum": ["startTime", "updated"]},
                "show_deleted": {"type": "boolean"},
                "updated_min": _DT,
                "timezone": {"type": "string"},
                **_EVENT_FILTERS,
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.get_event",
        "provider": "google_calendar",
        "description": "Fetch a single event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "timezone": {
                    "type": "string",
                    "description": "IANA time zone for the returned times. Defaults to the calendar's.",
                },
            },
            "required": ["calendar_id", "event_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.create_event",
        "provider": "google_calendar",
        "description": "Create an event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "location": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["confirmed", "tentative", "cancelled"],
                },
                "start_datetime": _DT,
                "end_datetime": _DT,
                "start_date": {
                    "type": "string",
                    "description": "All-day event start (YYYY-MM-DD)",
                },
                "end_date": {
                    "type": "string",
                    "description": "All-day event end (exclusive)",
                },
                "timezone": {"type": "string"},
                "transparency": {"type": "string", "enum": ["opaque", "transparent"]},
                "visibility": {
                    "type": "string",
                    "enum": ["default", "public", "private", "confidential"],
                },
                "color_id": {"type": "string"},
                "attendees": {"type": "array"},
                "recurrence": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "RRULE strings",
                },
                "reminders": {"type": "object"},
                "create_meet": {
                    "type": "boolean",
                    "description": "If true, attaches a Google Meet conference",
                },
                "conference_data": {"type": "object"},
                "conference_request_id": {"type": "string"},
                "conference_data_version": {"type": "integer", "default": 1},
                "guests_can_invite_others": {"type": "boolean"},
                "guests_can_modify": {"type": "boolean"},
                "guests_can_see_other_guests": {"type": "boolean"},
                "send_updates": _send_updates(),
                "event_id": {
                    "type": "string",
                    "pattern": "^[a-v0-9]{5,}$",
                    "maxLength": 1024,
                    "description": "Client-chosen event ID (base32hex) so retries cannot create duplicates.",
                },
                **_EVENT_EXTRAS,
            },
            "required": ["calendar_id", "summary"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.update_event",
        "provider": "google_calendar",
        "description": "Patch fields on an event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "location": {"type": "string"},
                "status": {"type": "string"},
                "start_datetime": _DT,
                "end_datetime": _DT,
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "timezone": {"type": "string"},
                "attendees": {"type": "array"},
                "recurrence": {"type": "array", "items": {"type": "string"}},
                "reminders": {"type": "object"},
                "send_updates": _send_updates(),
                "transparency": {
                    "type": "string",
                    "enum": ["opaque", "transparent"],
                    "description": "opaque blocks time on the calendar; transparent does not.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["default", "public", "private", "confidential"],
                    "description": "Who can see the event details.",
                },
                "color_id": {
                    "type": "string",
                    "description": "Event color ID from list_colors.",
                },
                "guests_can_invite_others": {
                    "type": "boolean",
                    "description": "Whether attendees may invite other people.",
                },
                "guests_can_modify": {
                    "type": "boolean",
                    "description": "Whether attendees may edit the event.",
                },
                "guests_can_see_other_guests": {
                    "type": "boolean",
                    "description": "Whether attendees can see the guest list.",
                },
                "create_meet": {
                    "type": "boolean",
                    "description": "If true, attaches a new Google Meet conference.",
                },
                "conference_request_id": {
                    "type": "string",
                    "description": "Unique ID for the Meet create request, reused on retries.",
                },
                **_event_extras("event_type", "birthday_properties"),
            },
            "required": ["calendar_id", "event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.delete_event",
        "provider": "google_calendar",
        "description": "Delete an event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "send_updates": _send_updates(),
            },
            "required": ["calendar_id", "event_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.move_event",
        "provider": "google_calendar",
        "description": "Move an event between calendars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "destination_calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                },
                "send_updates": _send_updates(),
            },
            "required": ["calendar_id", "event_id", "destination_calendar_id"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.respond_event",
        "provider": "google_calendar",
        "description": "RSVP to an invitation by patching the attendees array",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "response": {
                    "type": "string",
                    "enum": ["accepted", "tentative", "declined", "needsAction"],
                },
                "email": {
                    "type": "string",
                    "description": "Email of the attendee row to update; defaults to the row marked 'self'",
                },
                "comment": {"type": "string"},
                "send_updates": _send_updates(),
            },
            "required": ["calendar_id", "event_id", "response"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.free_busy",
        "provider": "google_calendar",
        "description": "Free/busy lookup across one or more calendars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "time_min": _DT,
                "time_max": _DT,
                "items": {
                    "type": "array",
                    "items": {
                        "anyOf": [
                            {"type": "string"},
                            {
                                "type": "object",
                                "properties": {"id": {"type": "string"}},
                                "required": ["id"],
                            },
                        ]
                    },
                },
                "timezone": {"type": "string"},
                "calendar_expansion_max": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                },
            },
            "required": ["time_min", "time_max"],
        },
        "required_scopes": _FREEBUSY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.events_delta",
        "provider": "google_calendar",
        "description": "Incremental sync via syncToken",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "sync_token": {"type": "string"},
                "time_min": _DT,
                "time_max": _DT,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 2500,
                    "default": 10,
                },
                "page_token": {"type": "string"},
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.list_instances",
        "provider": "google_calendar",
        "description": "Expand a recurring event into its instance occurrences",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _EVENT_ID_RESOLVED,
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "time_min": _DT,
                "time_max": _DT,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 2500,
                    "default": 250,
                },
                "page_token": {"type": "string"},
                "show_deleted": {"type": "boolean"},
                "original_start": {
                    "type": "string",
                    "description": "Return only the instance whose original start matches this ISO 8601 time.",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA time zone for the returned times. Defaults to the calendar's.",
                },
            },
            "required": ["calendar_id", "event_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.quick_add_event",
        "provider": "google_calendar",
        "description": "Create an event from a free-form text description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "send_updates": _send_updates(),
            },
            "required": ["calendar_id", "text"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.list_acl",
        "provider": "google_calendar",
        "description": "List access-control rules for a calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": _CALENDAR_ID_RESOLVED,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 100,
                },
                "page_token": {"type": "string"},
                "show_deleted": {"type": "boolean"},
                "sync_token": _SYNC_TOKEN,
            },
            "required": ["calendar_id"],
        },
        "required_scopes": ["https://www.googleapis.com/auth/calendar.acls.readonly"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.list_settings",
        "provider": "google_calendar",
        "description": "Read user-level calendar settings (timezone, locale, working hours)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 100,
                },
                "page_token": {"type": "string"},
                "sync_token": _SYNC_TOKEN,
            },
        },
        "required_scopes": [
            "https://www.googleapis.com/auth/calendar.settings.readonly"
        ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.list_colors",
        "provider": "google_calendar",
        "description": "Enumerate the calendar and event color palette",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Calendars -------------------------------------------------------------
    {
        "capability_id": "google_calendar.get_calendar",
        "provider": "google_calendar",
        "description": "Fetch a calendar's metadata (title, description, time zone, owner)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.create_calendar",
        "provider": "google_calendar",
        "description": "Create a new secondary calendar owned by the user",
        "parameter_schema": {
            "type": "object",
            "properties": _CALENDAR_FIELDS,
            "required": ["summary"],
        },
        "required_scopes": _CALENDARS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.update_calendar",
        "provider": "google_calendar",
        "description": "Change a calendar's title, description, location, time zone, or event labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Calendar ID from list_calendars. Use primary for your main calendar.",
                },
                **_CALENDAR_FIELDS,
                "auto_accept_invitations": {
                    "type": "boolean",
                    "description": "Accept invitations automatically. Only works on resource calendars.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.delete_calendar",
        "provider": "google_calendar",
        "description": "Permanently delete a secondary calendar and all its events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Secondary calendar ID from list_calendars. The primary calendar is refused.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.clear_calendar",
        "provider": "google_calendar",
        "description": "Delete every event on the primary calendar",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "enum": ["primary"],
                    "default": "primary",
                    "description": "Google only supports clearing the primary calendar.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.transfer_calendar_ownership",
        "provider": "google_calendar",
        "description": "Transfer a secondary calendar to another user in the Workspace (admin only)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Secondary calendar ID from list_calendars.",
                },
                "new_data_owner": {
                    "type": "string",
                    "description": "Email of the user in the same Workspace who becomes the owner.",
                },
            },
            "required": ["calendar_id", "new_data_owner"],
        },
        "required_scopes": _CALENDARS,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Calendar list ---------------------------------------------------------
    {
        "capability_id": "google_calendar.get_calendar_list_entry",
        "provider": "google_calendar",
        "description": "Fetch one calendar from the user's calendar list with display settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Calendar ID from list_calendars.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.subscribe_calendar",
        "provider": "google_calendar",
        "description": "Add an existing calendar to the user's calendar list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "description": "ID of the calendar to add, e.g. a colleague's email or a shared calendar ID.",
                },
                **_CALENDAR_LIST_FIELDS,
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARLIST,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.update_calendar_list_entry",
        "provider": "google_calendar",
        "description": "Change how a calendar appears in the user's list (name, color, hidden, reminders)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Calendar ID from list_calendars.",
                },
                **_CALENDAR_LIST_FIELDS,
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARLIST,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.unsubscribe_calendar",
        "provider": "google_calendar",
        "description": "Remove a calendar from the user's calendar list without deleting it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_calendars",
                    "description": "Calendar ID from list_calendars.",
                },
            },
            "required": ["calendar_id"],
        },
        "required_scopes": _CALENDARLIST,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.watch_calendar_list",
        "provider": "google_calendar",
        "description": "Send push notifications to a webhook when the calendar list changes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_CHANNEL,
                "min_access_role": _MIN_ACCESS_ROLE,
                "show_hidden": {
                    "type": "boolean",
                    "description": "Also watch hidden calendars.",
                },
                "show_deleted": {
                    "type": "boolean",
                    "description": "Also report calendars removed from the list.",
                },
            },
            "required": ["channel_id", "address"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Events (import / watch) -----------------------------------------------
    {
        "capability_id": "google_calendar.import_event",
        "provider": "google_calendar",
        "description": "Import a private copy of an existing event by its iCalendar UID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                "ical_uid": {
                    "type": "string",
                    "description": "iCalendar UID from the source system. Re-importing the same UID updates it.",
                },
                "summary": {"type": "string", "description": "Event title."},
                "description": {"type": "string", "description": "Event notes."},
                "location": {
                    "type": "string",
                    "description": "Event location as free text.",
                },
                **_EVENT_TIMING,
                "organizer_email": {
                    "type": "string",
                    "description": "Email of the original organizer from the source event.",
                },
                "attendees": {
                    "type": "array",
                    "description": "Attendee emails, or objects with email, display_name, optional.",
                },
                "recurrence": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "RRULE, EXRULE, RDATE or EXDATE lines from the source event.",
                },
                "status": {
                    "type": "string",
                    "enum": ["confirmed", "tentative", "cancelled"],
                    "description": "Status as set in the source event.",
                },
                "transparency": {
                    "type": "string",
                    "enum": ["opaque", "transparent"],
                    "description": "opaque blocks time on the calendar; transparent does not.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["default", "public", "private", "confidential"],
                    "description": "Who can see the event details.",
                },
                **_event_extras(
                    "event_type",
                    "birthday_properties",
                    "focus_time_properties",
                    "out_of_office_properties",
                    "working_location_properties",
                ),
            },
            "required": ["calendar_id", "ical_uid"],
        },
        "required_scopes": _RW,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.watch_events",
        "provider": "google_calendar",
        "description": "Send push notifications to a webhook when events on a calendar change",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                **_CHANNEL,
                "single_events": {
                    "type": "boolean",
                    "description": "Watch expanded recurring instances instead of series.",
                },
                "show_deleted": {
                    "type": "boolean",
                    "description": "Also report cancelled events.",
                },
                **_EVENT_FILTERS,
            },
            "required": ["calendar_id", "channel_id", "address"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- ACL -------------------------------------------------------------------
    {
        "capability_id": "google_calendar.get_acl_rule",
        "provider": "google_calendar",
        "description": "Fetch one sharing rule on a calendar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                "rule_id": _RULE_ID_RESOLVED,
            },
            "required": ["calendar_id", "rule_id"],
        },
        "required_scopes": _ACLS_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.create_acl_rule",
        "provider": "google_calendar",
        "description": "Share a calendar with a user, group, domain, or the public",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                "role": _ACL_ROLE,
                "scope_type": {
                    "type": "string",
                    "enum": ["default", "user", "group", "domain"],
                    "description": "Who the rule applies to. default means the public.",
                },
                "scope_value": {
                    "type": "string",
                    "description": "Email for user or group, or domain name. Omit for default.",
                },
                "send_notifications": _SEND_NOTIFICATIONS,
            },
            "required": ["calendar_id", "role", "scope_type"],
        },
        "required_scopes": _ACLS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.update_acl_rule",
        "provider": "google_calendar",
        "description": "Change the access role on an existing calendar sharing rule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                "rule_id": _RULE_ID_RESOLVED,
                "role": _ACL_ROLE,
                "send_notifications": _SEND_NOTIFICATIONS,
            },
            "required": ["calendar_id", "rule_id", "role"],
        },
        "required_scopes": _ACLS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.delete_acl_rule",
        "provider": "google_calendar",
        "description": "Revoke a calendar sharing rule",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                "rule_id": _RULE_ID_RESOLVED,
            },
            "required": ["calendar_id", "rule_id"],
        },
        "required_scopes": _ACLS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.watch_acl",
        "provider": "google_calendar",
        "description": "Send push notifications to a webhook when a calendar's sharing rules change",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    **_CALENDAR_ID_RESOLVED,
                    "description": "Calendar ID from list_calendars, or primary.",
                },
                **_CHANNEL,
                "show_deleted": {
                    "type": "boolean",
                    "description": "Also report deleted rules.",
                },
            },
            "required": ["calendar_id", "channel_id", "address"],
        },
        "required_scopes": _ACLS_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Settings --------------------------------------------------------------
    {
        "capability_id": "google_calendar.get_setting",
        "provider": "google_calendar",
        "description": "Read one user setting such as timezone, locale, or weekStart",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "setting": {
                    "type": "string",
                    "x-enum-from": "google_calendar.list_settings",
                    "description": "Setting ID from list_settings, e.g. timezone or weekStart.",
                },
            },
            "required": ["setting"],
        },
        "required_scopes": _SETTINGS_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_calendar.watch_settings",
        "provider": "google_calendar",
        "description": "Send push notifications to a webhook when user settings change",
        "parameter_schema": {
            "type": "object",
            "properties": _CHANNEL,
            "required": ["channel_id", "address"],
        },
        "required_scopes": _SETTINGS_RO,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Channels --------------------------------------------------------------
    {
        "capability_id": "google_calendar.stop_channel",
        "provider": "google_calendar",
        "description": "Stop a push notification channel created by any watch capability. Needs the read-only scope.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "channel.id returned by the watch call.",
                },
                "resource_id": {
                    "type": "string",
                    "description": "channel.resource_id returned by the watch call.",
                },
            },
            "required": ["channel_id", "resource_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
