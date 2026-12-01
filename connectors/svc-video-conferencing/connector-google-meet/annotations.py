"""Effect and scope annotations for the Google Meet capabilities."""

SCOPE_ROLES = [
    {
        "name": "space",
        "label": "Meet space",
        "description": (
            "Meeting space resource name the call acts on, such as spaces/abc123"
        ),
        "case_insensitive": False,
    },
    {
        "name": "calendar",
        "label": "Google Calendar",
        "description": (
            "Calendar ID that holds the meeting event, such as primary or an email "
            "address"
        ),
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "google_meet.add_meet_to_event": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_meet.batch_update_space_members": {
        "effect": "write",
        "scopes": {"space_name": "space"},
    },
    "google_meet.create_meeting": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_meet.create_space": {"effect": "write"},
    "google_meet.create_space_member": {
        "effect": "write",
        "scopes": {"space_name": "space"},
    },
    "google_meet.delete_space_member": {"effect": "destructive"},
    "google_meet.end_active_conference": {
        "effect": "destructive",
        "scopes": {"space_name": "space"},
    },
    "google_meet.get_conference_record": {"effect": "read"},
    "google_meet.get_participant": {"effect": "read"},
    "google_meet.get_participant_session": {"effect": "read"},
    "google_meet.get_recording": {"effect": "read"},
    "google_meet.get_smart_note": {"effect": "read"},
    "google_meet.get_space": {"effect": "read", "scopes": {"space_name": "space"}},
    "google_meet.get_space_member": {"effect": "read"},
    "google_meet.get_transcript": {"effect": "read"},
    "google_meet.get_transcript_entry": {"effect": "read"},
    "google_meet.list_conference_records": {"effect": "read"},
    "google_meet.list_participant_sessions": {"effect": "read"},
    "google_meet.list_participants": {"effect": "read"},
    "google_meet.list_recordings": {"effect": "read"},
    "google_meet.list_smart_notes": {"effect": "read"},
    "google_meet.list_space_members": {
        "effect": "read",
        "scopes": {"space_name": "space"},
    },
    "google_meet.list_transcript_entries": {"effect": "read"},
    "google_meet.list_transcripts": {"effect": "read"},
    "google_meet.update_space": {"effect": "write", "scopes": {"space_name": "space"}},
    "google_meet.update_space_member": {"effect": "write"},
}
