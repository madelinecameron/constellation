"""Effect and scope annotations for the Google Calendar capabilities."""

SCOPE_ROLES = [
    {
        "name": "calendar",
        "label": "Google calendar",
        "description": "Calendar ID the call reads or changes, such as primary or an address ending in group.calendar.google.com",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "google_calendar.clear_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.create_acl_rule": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.create_calendar": {"effect": "write"},
    "google_calendar.create_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.delete_acl_rule": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.delete_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.delete_event": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.events_delta": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.free_busy": {"effect": "read"},
    "google_calendar.get_acl_rule": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.get_calendar": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.get_calendar_list_entry": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.get_event": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.get_setting": {"effect": "read", "unscoped": True},
    "google_calendar.import_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.list_acl": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.list_calendars": {"effect": "read"},
    "google_calendar.list_colors": {"effect": "read", "unscoped": True},
    "google_calendar.list_events": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.list_instances": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.list_settings": {"effect": "read", "unscoped": True},
    "google_calendar.move_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar", "destination_calendar_id": "calendar"},
    },
    "google_calendar.quick_add_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.respond_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.stop_channel": {"effect": "destructive"},
    "google_calendar.subscribe_calendar": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.transfer_calendar_ownership": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.unsubscribe_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.update_acl_rule": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.update_calendar": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.update_calendar_list_entry": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.update_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.watch_acl": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.watch_calendar_list": {"effect": "write"},
    "google_calendar.watch_events": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "google_calendar.watch_settings": {"effect": "write"},
}
