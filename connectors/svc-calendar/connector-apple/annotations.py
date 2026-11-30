"""Effect and scope annotations for the Apple Calendar capabilities."""

SCOPE_ROLES = [
    {
        "name": "calendar",
        "label": "iCloud calendar",
        "description": "CalDAV URL of the calendar the call reads or changes, as list_calendars returns it",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "apple_calendar.create_calendar": {"effect": "write"},
    "apple_calendar.create_event": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.create_todo": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.delete_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.delete_event": {"effect": "destructive"},
    "apple_calendar.delete_inbox_item": {"effect": "destructive"},
    "apple_calendar.delete_notification": {"effect": "destructive"},
    "apple_calendar.delete_todo": {"effect": "destructive"},
    "apple_calendar.freebusy_query": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.get_calendar": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.get_event": {"effect": "read"},
    "apple_calendar.get_principal": {"effect": "read", "unscoped": True},
    "apple_calendar.import_event_ics": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.list_calendar_shares": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.list_calendars": {"effect": "read"},
    "apple_calendar.list_events": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.list_inbox": {"effect": "read"},
    "apple_calendar.list_notifications": {"effect": "read"},
    "apple_calendar.list_todos": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.move_event": {
        "effect": "write",
        "scopes": {"destination_calendar_url": "calendar"},
    },
    "apple_calendar.multiget_events": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.publish_calendar": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.query_attendee_freebusy": {"effect": "read"},
    "apple_calendar.reply_share_invite": {"effect": "destructive"},
    "apple_calendar.respond_to_invitation": {"effect": "write"},
    "apple_calendar.search_events": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.share_calendar": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.sync_events": {
        "effect": "read",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.unpublish_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.unshare_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.update_calendar": {
        "effect": "write",
        "scopes": {"calendar_url": "calendar"},
    },
    "apple_calendar.update_event": {"effect": "write"},
    "apple_calendar.update_todo": {"effect": "write"},
}
