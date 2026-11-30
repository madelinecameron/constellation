"""Effect and scope annotations for the Calendly capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "Calendly organization",
        "description": (
            "Organization URI the call acts on; see current_organization in "
            "calendly.get_current_user"
        ),
        "case_insensitive": False,
    },
    {
        "name": "user",
        "label": "Calendly user",
        "description": (
            "User URI whose event types, availability or bookings the call acts "
            "on; see calendly.get_current_user"
        ),
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "calendly.cancel_event": {"effect": "destructive"},
    "calendly.create_contact": {"effect": "write"},
    "calendly.create_event_invitee": {"effect": "write"},
    "calendly.create_event_type": {"effect": "write", "scopes": {"owner": "user"}},
    "calendly.create_invitee_no_show": {"effect": "write"},
    "calendly.create_one_off_event_type": {
        "effect": "write",
        "scopes": {"host": "user"},
    },
    "calendly.create_organization_invitation": {
        "effect": "write",
        "scopes": {"organization": "organization"},
    },
    "calendly.create_share": {"effect": "write"},
    "calendly.create_single_use_scheduling_link": {"effect": "write"},
    "calendly.create_webhook_subscription": {
        "effect": "write",
        "scopes": {"organization": "organization", "user": "user"},
    },
    "calendly.delete_contact": {"effect": "destructive"},
    "calendly.delete_invitee_data": {"effect": "destructive"},
    "calendly.delete_invitee_no_show": {"effect": "write"},
    "calendly.delete_meeting_recap": {"effect": "destructive"},
    "calendly.delete_scheduled_event_data": {"effect": "destructive"},
    "calendly.delete_webhook_subscription": {"effect": "destructive"},
    "calendly.get_contact": {"effect": "read"},
    "calendly.get_contact_custom_field_definition": {"effect": "read"},
    "calendly.get_current_user": {"effect": "read", "unscoped": True},
    "calendly.get_event_invitee": {"effect": "read"},
    "calendly.get_event_type": {"effect": "read"},
    "calendly.get_group": {"effect": "read"},
    "calendly.get_group_relationship": {"effect": "read"},
    "calendly.get_invitee_no_show": {"effect": "read"},
    "calendly.get_meeting_recap": {"effect": "read"},
    "calendly.get_meeting_recap_transcript": {"effect": "read"},
    "calendly.get_organization": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.get_organization_invitation": {"effect": "read"},
    "calendly.get_organization_membership": {"effect": "read"},
    "calendly.get_routing_form": {"effect": "read"},
    "calendly.get_routing_form_submission": {"effect": "read"},
    "calendly.get_sample_webhook_data": {
        "effect": "read",
        "scopes": {"organization": "organization", "user": "user"},
    },
    "calendly.get_scheduled_event": {"effect": "read"},
    "calendly.get_team": {"effect": "read"},
    "calendly.get_user": {"effect": "read", "scopes": {"user": "user"}},
    "calendly.get_user_availability_schedule": {"effect": "read"},
    "calendly.get_webhook_subscription": {"effect": "read"},
    "calendly.list_activity_log_entries": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_contact_custom_field_definitions": {"effect": "read"},
    "calendly.list_contacts": {"effect": "read"},
    "calendly.list_event_invitees": {"effect": "read"},
    "calendly.list_event_type_availability_schedules": {"effect": "read"},
    "calendly.list_event_type_available_times": {"effect": "read"},
    "calendly.list_event_type_hosts": {"effect": "read"},
    "calendly.list_event_types": {
        "effect": "read",
        "scopes": {"user": "user", "organization": "organization"},
    },
    "calendly.list_group_relationships": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_groups": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_meeting_recaps": {"effect": "read"},
    "calendly.list_organization_invitations": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_organization_memberships": {
        "effect": "read",
        "scopes": {"organization": "organization", "user": "user"},
    },
    "calendly.list_outgoing_communications": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_routing_form_submissions": {"effect": "read"},
    "calendly.list_routing_forms": {
        "effect": "read",
        "scopes": {"organization": "organization"},
    },
    "calendly.list_scheduled_events": {
        "effect": "read",
        "scopes": {"user": "user", "organization": "organization"},
    },
    "calendly.list_teams": {"effect": "read", "scopes": {"user": "user"}},
    "calendly.list_user_availability_schedules": {
        "effect": "read",
        "scopes": {"user": "user"},
    },
    "calendly.list_user_busy_times": {"effect": "read", "scopes": {"user": "user"}},
    "calendly.list_user_meeting_locations": {
        "effect": "read",
        "scopes": {"user": "user"},
    },
    "calendly.list_webhook_subscriptions": {
        "effect": "read",
        "scopes": {"organization": "organization", "user": "user"},
    },
    "calendly.remove_organization_membership": {"effect": "destructive"},
    "calendly.revoke_organization_invitation": {"effect": "destructive"},
    "calendly.update_contact": {"effect": "destructive"},
    "calendly.update_event_type": {"effect": "write"},
    "calendly.update_event_type_availability_schedules": {"effect": "destructive"},
    "calendly.update_meeting_recap": {"effect": "write"},
}
