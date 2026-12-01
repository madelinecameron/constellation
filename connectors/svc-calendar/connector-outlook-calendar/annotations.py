"""Effect and scope annotations for the Outlook Calendar capabilities."""

SCOPE_ROLES = [
    {
        "name": "calendar",
        "label": "Outlook calendar",
        "description": "Calendar ID the call reads or changes",
        "case_insensitive": False,
    },
    {
        "name": "owner",
        "label": "Shared calendar owner",
        "description": "Email or user ID of the person whose shared or delegated calendar the call acts on",
        "case_insensitive": True,
    },
    {
        "name": "group",
        "label": "Microsoft 365 group",
        "description": "Group ID whose group calendar the call acts on",
        "case_insensitive": True,
    },
]

ANNOTATIONS = {
    "outlook_calendar.add_event_attachment": {"effect": "write"},
    "outlook_calendar.calendar_view": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.cancel_event": {"effect": "destructive"},
    "outlook_calendar.cancel_shared_event": {
        "effect": "destructive",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.create_calendar": {"effect": "write"},
    "outlook_calendar.create_calendar_group": {"effect": "write"},
    "outlook_calendar.create_calendar_permission": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.create_category": {"effect": "write"},
    "outlook_calendar.create_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.create_event_extension": {"effect": "write"},
    "outlook_calendar.create_group_event": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.create_shared_event": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar", "user_id": "owner"},
    },
    "outlook_calendar.delete_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.delete_calendar_group": {"effect": "destructive"},
    "outlook_calendar.delete_calendar_permission": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.delete_category": {"effect": "destructive"},
    "outlook_calendar.delete_event": {"effect": "destructive"},
    "outlook_calendar.delete_event_attachment": {"effect": "destructive"},
    "outlook_calendar.delete_event_extension": {"effect": "destructive"},
    "outlook_calendar.delete_group_event": {
        "effect": "destructive",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.delete_shared_event": {
        "effect": "destructive",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.delta_calendars": {"effect": "read"},
    "outlook_calendar.delta_events": {"effect": "read"},
    "outlook_calendar.delta_shared_events": {
        "effect": "read",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.dismiss_reminder": {"effect": "write"},
    "outlook_calendar.find_meeting_times": {"effect": "read"},
    "outlook_calendar.forward_event": {"effect": "write"},
    "outlook_calendar.forward_shared_event": {
        "effect": "write",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.get_calendar": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.get_calendar_group": {"effect": "read"},
    "outlook_calendar.get_calendar_permission": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.get_category": {"effect": "read"},
    "outlook_calendar.get_event": {"effect": "read"},
    "outlook_calendar.get_event_attachment": {"effect": "read"},
    "outlook_calendar.get_event_extension": {"effect": "read"},
    "outlook_calendar.get_group_calendar": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.get_group_event": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.get_mailbox_settings": {"effect": "read"},
    "outlook_calendar.get_me": {"effect": "read", "unscoped": True},
    "outlook_calendar.get_place": {"effect": "read"},
    "outlook_calendar.get_schedule": {"effect": "read"},
    "outlook_calendar.get_shared_calendar": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar", "user_id": "owner"},
    },
    "outlook_calendar.get_shared_event": {
        "effect": "read",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.group_calendar_view": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.list_calendar_group_calendars": {"effect": "read"},
    "outlook_calendar.list_calendar_groups": {"effect": "read"},
    "outlook_calendar.list_calendar_permissions": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.list_calendars": {"effect": "read"},
    "outlook_calendar.list_categories": {"effect": "read"},
    "outlook_calendar.list_event_attachments": {"effect": "read"},
    "outlook_calendar.list_events": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.list_group_events": {
        "effect": "read",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.list_groups": {"effect": "read"},
    "outlook_calendar.list_instances": {"effect": "read"},
    "outlook_calendar.list_places": {"effect": "read"},
    "outlook_calendar.list_reminders": {"effect": "read"},
    "outlook_calendar.list_room_list_places": {"effect": "read"},
    "outlook_calendar.list_shared_calendars": {
        "effect": "read",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.list_shared_events": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar", "user_id": "owner"},
    },
    "outlook_calendar.list_supported_languages": {"effect": "read", "unscoped": True},
    "outlook_calendar.list_time_zones": {"effect": "read", "unscoped": True},
    "outlook_calendar.permanent_delete_calendar": {
        "effect": "destructive",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.permanent_delete_event": {"effect": "destructive"},
    "outlook_calendar.respond_event": {"effect": "write"},
    "outlook_calendar.respond_shared_event": {
        "effect": "write",
        "scopes": {"user_id": "owner"},
    },
    "outlook_calendar.shared_calendar_view": {
        "effect": "read",
        "scopes": {"calendar_id": "calendar", "user_id": "owner"},
    },
    "outlook_calendar.snooze_reminder": {"effect": "write"},
    "outlook_calendar.update_calendar": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.update_calendar_group": {"effect": "write"},
    "outlook_calendar.update_calendar_permission": {
        "effect": "write",
        "scopes": {"calendar_id": "calendar"},
    },
    "outlook_calendar.update_category": {"effect": "write"},
    "outlook_calendar.update_event": {"effect": "write"},
    "outlook_calendar.update_event_extension": {"effect": "write"},
    "outlook_calendar.update_group_event": {
        "effect": "write",
        "scopes": {"group_id": "group"},
    },
    "outlook_calendar.update_mailbox_settings": {"effect": "write"},
    "outlook_calendar.update_shared_event": {
        "effect": "write",
        "scopes": {"user_id": "owner"},
    },
}
