"""Capability declarations for the Google Meet connector."""

SCOPE_SPACE_CREATED = "https://www.googleapis.com/auth/meetings.space.created"
SCOPE_SPACE_READONLY = "https://www.googleapis.com/auth/meetings.space.readonly"
SCOPE_SPACE_SETTINGS = "https://www.googleapis.com/auth/meetings.space.settings"
SCOPE_CALENDAR_EVENTS = "https://www.googleapis.com/auth/calendar.events"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_SPACE_CREATED,
        "label": "Create and manage Google Meet spaces",
        "capabilities": [
            "google_meet.create_space",
            "google_meet.get_space",
            "google_meet.end_active_conference",
            "google_meet.create_space_member",
            "google_meet.update_space_member",
            "google_meet.delete_space_member",
            "google_meet.batch_update_space_members",
            "google_meet.update_space",
            "google_meet.list_space_members",
            "google_meet.get_space_member",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CALENDAR_EVENTS,
        "label": "Create calendar events with Meet links",
        "capabilities": ["google_meet.create_meeting", "google_meet.add_meet_to_event"],
        "default": True,
    },
    {
        "scope": SCOPE_SPACE_READONLY,
        "label": "Read meeting data (records, participants, recordings, transcripts)",
        "capabilities": [
            "google_meet.get_conference_record",
            "google_meet.list_conference_records",
            "google_meet.list_participants",
            "google_meet.list_recordings",
            "google_meet.list_transcripts",
            "google_meet.list_participant_sessions",
            "google_meet.list_transcript_entries",
            "google_meet.get_participant",
            "google_meet.get_participant_session",
            "google_meet.get_recording",
            "google_meet.get_transcript",
            "google_meet.get_transcript_entry",
            "google_meet.list_smart_notes",
            "google_meet.get_smart_note",
            "google_meet.list_space_members",
            "google_meet.get_space_member",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_SPACE_SETTINGS,
        "label": "Update settings of Meet spaces this app did not create",
        "capabilities": ["google_meet.update_space"],
        "default": False,
    },
]

_SPACE_NAME = {
    "type": "string",
    "description": "Resource name of the space (e.g. spaces/abc123)",
    "x-enum-from": "google_meet.create_space",
}

_TRANSCRIPT_NAME = {
    "type": "string",
    "description": "Transcript resource name "
    "(conferenceRecords/{record}/transcripts/{transcript})",
    "x-enum-from": "google_meet.list_transcripts",
}

_MEMBER_NAME = {
    "type": "string",
    "description": "Member resource name from list space members, like spaces/abc/members/xyz",
    "x-enum-from": "google_meet.list_space_members",
}

_MEMBER_ROLE = {
    "type": "string",
    "enum": ["COHOST", "ROLE_UNSPECIFIED"],
    "description": "COHOST makes the member a co-host; ROLE_UNSPECIFIED lets Meet decide on join",
}

_PAGE_SIZE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "description": "Max results per page",
}

_PAGE_TOKEN = {
    "type": "string",
    "description": "next_page_token from the previous call of this capability",
}

_RESTRICTION = {"type": "string", "enum": ["HOSTS_ONLY", "NO_RESTRICTION"]}

_AUTO_GENERATION = {"type": "string", "enum": ["ON", "OFF"]}

_SPACE_CONFIG_PROPS = {
    "entry_point_access": {
        "type": "string",
        "enum": ["ALL", "CREATOR_APP_ONLY"],
        "description": "Which entry points may join; CREATOR_APP_ONLY limits to this app's SDKs",
    },
    "moderation": {
        "type": "string",
        "enum": ["ON", "OFF"],
        "description": "Turn host management on or off for the space",
    },
    "chat_restriction": {
        **_RESTRICTION,
        "description": "Who can send chat messages when moderation is on",
    },
    "present_restriction": {
        **_RESTRICTION,
        "description": "Who can share their screen when moderation is on",
    },
    "reaction_restriction": {
        **_RESTRICTION,
        "description": "Who can send reactions when moderation is on",
    },
    "default_join_as_viewer_type": {
        "type": "string",
        "enum": ["ON", "OFF"],
        "description": "ON makes people join as viewers by default when moderation is on",
    },
    "attendance_report_generation_type": {
        "type": "string",
        "enum": ["GENERATE_REPORT", "DO_NOT_GENERATE"],
        "description": "Whether Meet generates an attendance report for meetings in the space",
    },
    "auto_recording": {
        **_AUTO_GENERATION,
        "description": "Record automatically when someone allowed to record joins",
    },
    "auto_transcription": {
        **_AUTO_GENERATION,
        "description": "Transcribe automatically when someone allowed to transcribe joins",
    },
    "auto_smart_notes": {
        **_AUTO_GENERATION,
        "description": "Take notes with Gemini automatically for the meeting",
    },
}

_RECORD_NAME = {
    "type": "string",
    "description": "Conference record resource name (e.g. conferenceRecords/abc)",
    "x-enum-from": "google_meet.list_conference_records",
}


CAPABILITIES = [
    {
        "capability_id": "google_meet.create_space",
        "provider": "google_meet",
        "description": "Create a new Google Meet meeting space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_type": {
                    "type": "string",
                    "description": "Access type for the space (OPEN, TRUSTED, RESTRICTED)",
                    "enum": ["OPEN", "TRUSTED", "RESTRICTED"],
                },
                **_SPACE_CONFIG_PROPS,
            },
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_space",
        "provider": "google_meet",
        "description": "Get details of a Google Meet meeting space",
        "parameter_schema": {
            "type": "object",
            "properties": {"space_name": _SPACE_NAME},
            "required": ["space_name"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.create_meeting",
        "provider": "google_meet",
        "description": "Schedule a Google Meet meeting via Calendar API",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "Meeting title"},
                "start_time": {
                    "type": "string",
                    "description": "Start time in RFC3339 format",
                },
                "end_time": {
                    "type": "string",
                    "description": "End time in RFC3339 format",
                },
                "attendees": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of attendee email addresses",
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Calendar ID, or primary for your main calendar",
                },
                "request_id": {
                    "type": "string",
                    "description": "Unique request ID for conference creation",
                },
            },
            "required": ["calendar_id", "start_time", "end_time"],
        },
        "required_scopes": [SCOPE_CALENDAR_EVENTS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_conference_record",
        "provider": "google_meet",
        "description": "Get details of a specific conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {"record_name": _RECORD_NAME},
            "required": ["record_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_conference_records",
        "provider": "google_meet",
        "description": "List conference records",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Max results per page",
                },
                "page_token": {"type": "string"},
                "filter": {
                    "type": "string",
                    "description": "Filter expression (e.g. space.meeting_code=abc-defg-hij)",
                },
            },
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_participants",
        "provider": "google_meet",
        "description": "List participants of a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_name": _RECORD_NAME,
                "page_size": {"type": "integer", "minimum": 1, "maximum": 250},
                "page_token": {"type": "string"},
                "filter": {
                    "type": "string",
                    "description": "Filter on earliest_start_time or latest_end_time, "
                    "e.g. latest_end_time IS NULL",
                },
            },
            "required": ["record_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_recordings",
        "provider": "google_meet",
        "description": "List recordings of a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_name": _RECORD_NAME,
                "page_size": {"type": "integer", "minimum": 1, "maximum": 100},
                "page_token": {"type": "string"},
            },
            "required": ["record_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_transcripts",
        "provider": "google_meet",
        "description": "List transcripts of a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_name": _RECORD_NAME,
                "page_size": {"type": "integer", "minimum": 1, "maximum": 100},
                "page_token": {"type": "string"},
            },
            "required": ["record_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_participant_sessions",
        "provider": "google_meet",
        "description": "List join/leave sessions for a participant in a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_name": _RECORD_NAME,
                "participant_name": {
                    "type": "string",
                    "description": "Participant resource name "
                    "(conferenceRecords/{record}/participants/{participant})",
                    "x-enum-from": "google_meet.list_participants",
                },
                "page_size": {"type": "integer", "minimum": 1, "maximum": 250},
                "page_token": {"type": "string"},
                "filter": {"type": "string"},
            },
            "required": ["record_name", "participant_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_transcript_entries",
        "provider": "google_meet",
        "description": "List the spoken-text entries inside a transcript",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transcript_name": {
                    "type": "string",
                    "description": "Transcript resource name "
                    "(conferenceRecords/{record}/transcripts/{transcript})",
                    "x-enum-from": "google_meet.list_transcripts",
                },
                "page_size": {"type": "integer", "minimum": 1, "maximum": 100},
                "page_token": {"type": "string"},
            },
            "required": ["transcript_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.end_active_conference",
        "provider": "google_meet",
        "description": "Boot everyone from the active conference in a Meet space",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_name": _SPACE_NAME,
            },
            "required": ["space_name"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.update_space",
        "provider": "google_meet",
        "description": "Patch space-level configuration (access type, moderation, restrictions)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_name": _SPACE_NAME,
                "update_mask": {
                    "type": "string",
                    "description": "Comma-separated field paths like config.accessType; "
                    "'*' also clears unset fields",
                },
                "access_type": {
                    "type": "string",
                    "enum": ["OPEN", "TRUSTED", "RESTRICTED"],
                    "description": "Who can join without knocking",
                },
                **_SPACE_CONFIG_PROPS,
            },
            "required": ["space_name"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_participant",
        "provider": "google_meet",
        "description": "Get one participant of a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "participant_name": {
                    "type": "string",
                    "description": "Participant resource name from list participants",
                    "x-enum-from": "google_meet.list_participants",
                },
            },
            "required": ["participant_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_participant_session",
        "provider": "google_meet",
        "description": "Get one join/leave session of a conference participant",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "participant_session_name": {
                    "type": "string",
                    "description": "Session resource name from list participant sessions",
                    "x-enum-from": "google_meet.list_participant_sessions",
                },
            },
            "required": ["participant_session_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_recording",
        "provider": "google_meet",
        "description": "Get one recording of a conference record, with its Drive file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recording_name": {
                    "type": "string",
                    "description": "Recording resource name from list recordings",
                    "x-enum-from": "google_meet.list_recordings",
                },
            },
            "required": ["recording_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_transcript",
        "provider": "google_meet",
        "description": "Get one transcript of a conference record, with its Docs file",
        "parameter_schema": {
            "type": "object",
            "properties": {"transcript_name": _TRANSCRIPT_NAME},
            "required": ["transcript_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_transcript_entry",
        "provider": "google_meet",
        "description": "Get one spoken-text entry of a transcript",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "entry_name": {
                    "type": "string",
                    "description": "Entry resource name from list transcript entries",
                    "x-enum-from": "google_meet.list_transcript_entries",
                },
            },
            "required": ["entry_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_smart_notes",
        "provider": "google_meet",
        "description": "List Gemini smart notes generated for a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "record_name": _RECORD_NAME,
                "page_size": _PAGE_SIZE,
                "page_token": _PAGE_TOKEN,
            },
            "required": ["record_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_smart_note",
        "provider": "google_meet",
        "description": "Get one Gemini smart notes entry of a conference record",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "smart_note_name": {
                    "type": "string",
                    "description": "Smart note resource name from list smart notes",
                    "x-enum-from": "google_meet.list_smart_notes",
                },
            },
            "required": ["smart_note_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.list_space_members",
        "provider": "google_meet",
        "description": "List members who have a role in a Meet space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_name": _SPACE_NAME,
                "page_size": {
                    **_PAGE_SIZE,
                    "maximum": 500,
                },
                "page_token": _PAGE_TOKEN,
            },
            "required": ["space_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.get_space_member",
        "provider": "google_meet",
        "description": "Get one member of a Meet space",
        "parameter_schema": {
            "type": "object",
            "properties": {"member_name": _MEMBER_NAME},
            "required": ["member_name"],
        },
        "required_scopes": [SCOPE_SPACE_READONLY],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.create_space_member",
        "provider": "google_meet",
        "description": "Add a member to a Meet space so they can join without knocking",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_name": _SPACE_NAME,
                "email": {
                    "type": "string",
                    "description": "Email address of the person to add",
                },
                "role": _MEMBER_ROLE,
            },
            "required": ["space_name", "email"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.update_space_member",
        "provider": "google_meet",
        "description": "Change the role of a member in a Meet space",
        "parameter_schema": {
            "type": "object",
            "properties": {"member_name": _MEMBER_NAME, "role": _MEMBER_ROLE},
            "required": ["member_name", "role"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.delete_space_member",
        "provider": "google_meet",
        "description": "Remove a member and their role from a Meet space",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"member_name": _MEMBER_NAME},
            "required": ["member_name"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.batch_update_space_members",
        "provider": "google_meet",
        "description": "Change the roles of up to 500 members of one Meet space at once",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_name": _SPACE_NAME,
                "members": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 500,
                    "description": "Members to update, each with its resource name and new role",
                    "items": {
                        "type": "object",
                        "properties": {
                            "member_name": _MEMBER_NAME,
                            "role": _MEMBER_ROLE,
                        },
                        "required": ["member_name", "role"],
                    },
                },
            },
            "required": ["space_name", "members"],
        },
        "required_scopes": [SCOPE_SPACE_CREATED],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "google_meet.add_meet_to_event",
        "provider": "google_meet",
        "description": "Attach a new Google Meet link to an existing Calendar event",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "Calendar event ID from Google Calendar or create meeting",
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Calendar ID that holds the event, or primary for your main calendar",
                },
                "request_id": {
                    "type": "string",
                    "description": "Unique key so retries reuse one Meet link; generated if omitted",
                },
            },
            "required": ["calendar_id", "event_id"],
        },
        "required_scopes": [SCOPE_CALENDAR_EVENTS],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
