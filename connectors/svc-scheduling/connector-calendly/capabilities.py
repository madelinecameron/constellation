"""Calendly v2 connector capability declarations.

Calendly is FlowAPIKey in providers.go (Personal Access Token) — OAuth is
gated to paid Calendly tiers. ``required_scopes`` and ``scope_options`` are
left empty everywhere; capability-level deny is the permissioning lever
(notably ``cancel_event`` and ``create_single_use_scheduling_link``).
"""


def _user_uri_prop():
    return {
        "type": "string",
        "description": "Calendly user URI (e.g. https://api.calendly.com/users/AAAA...)",
        "x-enum-from": "calendly.list_organization_memberships",
        "x-enum-value-path": "$.memberships[*].user.uri",
        "x-enum-label-path": "$.memberships[*].user.name",
    }


def _organization_uri_prop():
    return {
        "type": "string",
        "description": "Calendly organization URI (e.g. https://api.calendly.com/organizations/AAAA...)",
        "x-enum-from": "calendly.get_current_user",
        "x-enum-value-path": "$.user.current_organization",
        "x-enum-label-path": "$.user.current_organization",
    }


_CONFIRM_PROP = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be explicitly set to true to perform this destructive operation.",
}


def _event_type_uri_prop():
    return {
        "type": "string",
        "description": "Calendly event type URI",
        "x-enum-from": "calendly.list_event_types",
        "x-enum-from-args": {"user": "$param:user"},
        "x-enum-value-path": "$.event_types[*].uri",
        "x-enum-label-path": "$.event_types[*].name",
        "x-enum-depends-on": ["user"],
    }


def _count_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 25,
        "description": "Maximum number of results to return (1 to 100).",
    }


def _page_token_prop():
    return {
        "type": "string",
        "description": "Pagination cursor from next_page_token in a prior response.",
    }


def _sort_prop(example):
    return {
        "type": "string",
        "description": f"Sort as field:direction (e.g. {example}).",
    }


def _membership_uri_prop():
    return {
        "type": "string",
        "description": "Organization membership URI from list_organization_memberships.",
        "x-enum-from": "calendly.list_organization_memberships",
        "x-enum-value-path": "$.memberships[*].uri",
        "x-enum-label-path": "$.memberships[*].user.name",
    }


def _invitation_uri_prop():
    return {
        "type": "string",
        "description": "Organization invitation URI from list_organization_invitations.",
        "x-enum-from": "calendly.list_organization_invitations",
        "x-enum-from-args": {"organization": "$param:organization"},
        "x-enum-value-path": "$.invitations[*].uri",
        "x-enum-label-path": "$.invitations[*].email",
        "x-enum-depends-on": ["organization"],
    }


_LOCATION_KINDS = [
    "ask_invitee",
    "custom",
    "google_conference",
    "gotomeeting_conference",
    "inbound_call",
    "microsoft_teams_conference",
    "outbound_call",
    "physical",
    "webex_conference",
    "zoom_conference",
]

_LOCALES = ["de", "en", "es", "fr", "it", "nl", "pt", "uk"]

_WEEKDAYS = [
    "sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
]


def _event_type_locations_prop():
    return {
        "type": "array",
        "description": "Meeting locations offered to invitees.",
        "items": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": _LOCATION_KINDS,
                    "description": "Location type (e.g. zoom_conference or physical).",
                },
                "location": {
                    "type": "string",
                    "description": "Address or custom text for physical, custom and ask_invitee kinds.",
                },
                "additional_info": {
                    "type": "string",
                    "description": "Extra details shown to invitees.",
                },
                "phone_number": {
                    "type": "string",
                    "description": "Host phone number for inbound_call (e.g. +15555550100).",
                },
            },
            "required": ["kind"],
        },
    }


def _availability_rule_prop(description):
    return {
        "type": "object",
        "description": description,
        "properties": {
            "timezone": {
                "type": "string",
                "description": "IANA time zone for the rules (e.g. America/New_York).",
            },
            "rules": {
                "type": "array",
                "description": "Weekly or date-specific hours.",
                "items": {
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["wday", "date"],
                            "description": "wday repeats weekly; date applies to one day.",
                        },
                        "wday": {
                            "type": "string",
                            "enum": _WEEKDAYS,
                            "description": "Weekday for wday rules.",
                        },
                        "date": {
                            "type": "string",
                            "format": "date",
                            "description": "Day for date rules (e.g. 2026-12-24).",
                        },
                        "intervals": {
                            "type": "array",
                            "description": "Open hours as from/to pairs. Empty means unavailable.",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "from": {
                                        "type": "string",
                                        "description": "Start time as HH:MM (e.g. 09:00).",
                                    },
                                    "to": {
                                        "type": "string",
                                        "description": "End time as HH:MM (e.g. 17:00).",
                                    },
                                },
                                "required": ["from", "to"],
                            },
                        },
                    },
                    "required": ["type", "intervals"],
                },
            },
        },
        "required": ["timezone"],
    }


def _event_type_availability_rule_prop():
    prop = _availability_rule_prop(
        "New hours for the event type. Rules replace all existing rules."
    )
    prop["properties"]["user"] = {
        "type": "string",
        "format": "uri",
        "description": "User whose schedule to update. Needed when an admin edits another user's hours.",
    }
    return prop


def _availability_schedule_uri_prop():
    return {
        "type": "string",
        "description": "Availability schedule URI from list_user_availability_schedules.",
        "x-enum-from": "calendly.list_user_availability_schedules",
        "x-enum-from-args": {"user": "$param:user"},
        "x-enum-value-path": "$.availability_schedules[*].uri",
        "x-enum-label-path": "$.availability_schedules[*].name",
        "x-enum-depends-on": ["user"],
    }


def _time_range_props(range_note):
    return {
        "start_time": {
            "type": "string",
            "format": "date-time",
            "description": "Range start in ISO 8601 UTC. Must not be in the past.",
        },
        "end_time": {
            "type": "string",
            "format": "date-time",
            "description": f"Range end in ISO 8601 UTC. {range_note}",
        },
    }


def _event_type_fields(require_text):
    return {
        "name": {
            "type": "string",
            "maxLength": 55,
            "description": f"Event type name shown on the booking page{require_text}.",
        },
        "description": {
            "type": "string",
            "description": "Description shown to invitees on the booking page.",
        },
        "duration": {
            "type": "integer",
            "minimum": 1,
            "maximum": 720,
            "description": "Default meeting length in minutes (e.g. 30).",
        },
        "duration_options": {
            "type": "array",
            "items": {"type": "integer", "minimum": 1, "maximum": 720},
            "description": "Lengths in minutes the invitee can pick from (e.g. [15, 30]).",
        },
        "locations": _event_type_locations_prop(),
        "color": {
            "type": "string",
            "description": "Hex color for the event type (e.g. #0066ff).",
        },
        "locale": {
            "type": "string",
            "enum": _LOCALES,
            "description": "Language of the booking page.",
        },
        "active": {
            "type": "boolean",
            "description": "Whether the event type accepts bookings.",
        },
    }


def _invitee_uri_prop():
    return {
        "type": "string",
        "description": "Invitee URI from list_event_invitees.",
        "x-enum-from": "calendly.list_event_invitees",
        "x-enum-from-args": {"scheduled_event": "$param:scheduled_event"},
        "x-enum-value-path": "$.invitees[*].uri",
        "x-enum-label-path": "$.invitees[*].email",
        "x-enum-depends-on": ["scheduled_event"],
    }


def _scheduled_event_uri_prop():
    return {
        "type": "string",
        "description": "Scheduled event URI from a prior list_scheduled_events result.",
    }


def _no_show_uri_prop():
    return {
        "type": "string",
        "description": "No-show URI from an invitee's no_show.uri or create_invitee_no_show.",
    }


def _group_uri_prop():
    return {
        "type": "string",
        "description": "Group URI from list_groups.",
        "x-enum-from": "calendly.list_groups",
        "x-enum-from-args": {"organization": "$param:organization"},
        "x-enum-value-path": "$.groups[*].uri",
        "x-enum-label-path": "$.groups[*].name",
        "x-enum-depends-on": ["organization"],
    }


def _routing_form_uri_prop():
    return {
        "type": "string",
        "description": "Routing form URI from list_routing_forms.",
        "x-enum-from": "calendly.list_routing_forms",
        "x-enum-from-args": {"organization": "$param:organization"},
        "x-enum-value-path": "$.routing_forms[*].uri",
        "x-enum-label-path": "$.routing_forms[*].name",
        "x-enum-depends-on": ["organization"],
    }


_WEBHOOK_EVENTS = [
    "invitee.created",
    "invitee.canceled",
    "invitee_no_show.created",
    "invitee_no_show.deleted",
    "event_type.created",
    "event_type.updated",
    "event_type.deleted",
    "routing_form_submission.created",
    "meeting_recap.created",
    "meeting_recap.updated",
    "meeting_recap.deleted",
    "contact.created",
    "contact.updated",
    "contact.deleted",
]


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "Webhook subscription URI (or trailing UUID) from list_webhook_subscriptions.",
        "x-enum-from": "calendly.list_webhook_subscriptions",
        "x-enum-from-args": {"organization": "$param:organization"},
        "x-enum-value-path": "$.webhook_subscriptions[*].uri",
        "x-enum-label-path": "$.webhook_subscriptions[*].callback_url",
        "x-enum-depends-on": ["organization"],
    }


def _team_uri_prop():
    return {
        "type": "string",
        "description": "Team URI from list_teams.",
        "x-enum-from": "calendly.list_teams",
        "x-enum-value-path": "$.teams[*].uri",
        "x-enum-label-path": "$.teams[*].name",
    }


def _recap_uri_prop():
    return {
        "type": "string",
        "description": "Meeting recap URI from list_meeting_recaps.",
        "x-enum-from": "calendly.list_meeting_recaps",
        "x-enum-value-path": "$.recaps[*].uri",
        "x-enum-label-path": "$.recaps[*].name",
    }


def _contact_uri_prop():
    return {
        "type": "string",
        "description": "Contact URI from list_contacts.",
        "x-enum-from": "calendly.list_contacts",
        "x-enum-value-path": "$.contacts[*].uri",
        "x-enum-label-path": "$.contacts[*].name",
    }


def _custom_field_definition_uri_prop():
    return {
        "type": "string",
        "description": "Custom field definition URI from list_contact_custom_field_definitions.",
        "x-enum-from": "calendly.list_contact_custom_field_definitions",
        "x-enum-value-path": "$.custom_field_definitions[*].uri",
        "x-enum-label-path": "$.custom_field_definitions[*].label",
    }


_CONTACT_EXCLUDE_PROP = {
    "type": "string",
    "enum": ["custom_fields"],
    "description": "Set to custom_fields to leave custom fields out of the response.",
}


def _contact_fields():
    return {
        "name": {"type": "string", "description": "Contact's full name."},
        "emails": {
            "type": "array",
            "maxItems": 10,
            "description": "Email addresses. Mark exactly one as primary.",
            "items": {
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string",
                        "format": "email",
                        "description": "Email address.",
                    },
                    "is_primary": {
                        "type": "boolean",
                        "description": "Whether this is the main address.",
                    },
                },
                "required": ["email", "is_primary"],
            },
        },
        "phone_numbers": {
            "type": "array",
            "maxItems": 10,
            "description": "Phone numbers in international format.",
            "items": {
                "type": "object",
                "properties": {
                    "phone_number": {
                        "type": "string",
                        "description": "Phone number (e.g. +15555550100).",
                    },
                },
                "required": ["phone_number"],
            },
        },
        "timezone": {
            "type": "string",
            "description": "IANA time zone (e.g. America/Denver).",
        },
        "job_title": {
            "type": "string",
            "description": "Job title (e.g. Head of Sales).",
        },
        "company": {"type": "string", "description": "Company name."},
        "country": {
            "type": "string",
            "description": "Two-letter country code (e.g. US).",
        },
        "state": {"type": "string", "description": "State, province or region."},
        "city": {"type": "string", "description": "City name."},
        "linkedin": {
            "type": "string",
            "description": "LinkedIn profile URL.",
        },
        "custom_fields": {
            "type": "array",
            "description": "Custom field values keyed by definition UUID.",
            "items": {
                "type": "object",
                "properties": {
                    "uuid": {
                        "type": "string",
                        "description": "Definition UUID from list_contact_custom_field_definitions.",
                    },
                    "value": {
                        "description": "Value matching the field type (text, number, option UUID).",
                    },
                },
                "required": ["uuid", "value"],
            },
        },
    }


def _contact_filter(description):
    return {"type": "string", "description": description}


CAPABILITIES = [
    {
        "capability_id": "calendly.get_current_user",
        "provider": "calendly",
        "description": "Get the authenticated Calendly user (includes user URI and current_organization URI)",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "calendly.list_event_types",
        "provider": "calendly",
        "description": "List event types for a user or organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "organization": _organization_uri_prop(),
                "active": {
                    "type": "boolean",
                    "description": "Filter to active event types only",
                },
                "admin_managed": {
                    "type": "boolean",
                    "description": "True for only admin managed event types, false to exclude them.",
                },
                "user_availability_schedule": {
                    "type": "string",
                    "description": "Only event types using this availability schedule URI (needs user).",
                },
                "sort": _sort_prop("name:asc"),
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of event types to return",
                },
                "page_token": {
                    "type": "string",
                    "description": "Cursor for next page (from a prior response)",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_event_type",
        "provider": "calendly",
        "description": "Get a specific event type by URI",
        "parameter_schema": {
            "type": "object",
            "properties": {"event_type": _event_type_uri_prop()},
            "required": ["event_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_scheduled_events",
        "provider": "calendly",
        "description": "List scheduled events for a user or organization, optionally filtered by time range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "organization": _organization_uri_prop(),
                "status": {
                    "type": "string",
                    "enum": ["active", "canceled"],
                    "description": "Filter by event status",
                },
                "min_start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Lower bound on event start (ISO 8601 UTC)",
                },
                "max_start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Upper bound on event start (ISO 8601 UTC)",
                },
                "invitee_email": {
                    "type": "string",
                    "format": "email",
                    "description": "Filter events to those with a specific invitee email",
                },
                "group": {
                    "type": "string",
                    "description": "Only events for this group URI (from list_groups).",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort key, e.g. 'start_time:asc' or 'start_time:desc'",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_scheduled_event",
        "provider": "calendly",
        "description": "Get a specific scheduled event by URI",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_event": {
                    "type": "string",
                    "description": "Scheduled event URI from a prior list_scheduled_events result.",
                },
            },
            "required": ["scheduled_event"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_event_invitees",
        "provider": "calendly",
        "description": "List invitees for a specific scheduled event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_event": {
                    "type": "string",
                    "description": "Scheduled event URI from a prior list_scheduled_events result.",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "canceled"],
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Filter invitees by email",
                },
                "sort": {"type": "string"},
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page_token": {"type": "string"},
            },
            "required": ["scheduled_event"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.cancel_event",
        "provider": "calendly",
        "description": "Cancel a scheduled event. Notifies invitees per Calendly defaults.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_event": {
                    "type": "string",
                    "description": "Scheduled event URI to cancel.",
                },
                "reason": {
                    "type": "string",
                    "description": "Optional cancellation reason shared with invitees",
                },
            },
            "required": ["scheduled_event"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_organization_memberships",
        "provider": "calendly",
        "description": "List organization memberships (users in an organization). Source for the user URI resolver.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "user": {
                    "type": "string",
                    "description": "Filter to a specific user URI",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Filter by member email",
                },
                "role": {
                    "type": "string",
                    "enum": ["owner", "admin", "user"],
                    "description": "Only return members with this organization role.",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page_token": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_single_use_scheduling_link",
        "provider": "calendly",
        "description": "Create a single-use scheduling link tied to an event type",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner": _event_type_uri_prop(),
                "owner_type": {
                    "type": "string",
                    "enum": ["EventType"],
                    "default": "EventType",
                    "description": "Resource type that owns the link (Calendly currently only supports EventType)",
                },
                "max_event_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1,
                    "default": 1,
                    "description": "Single-use links must be 1 per Calendly API",
                },
            },
            "required": ["owner"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_webhook_subscription",
        "provider": "calendly",
        "description": "Create a webhook subscription that delivers Calendly invitee events to a callback URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Callback URL Calendly POSTs events to.",
                },
                "events": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": _WEBHOOK_EVENTS,
                    },
                    "minItems": 1,
                    "description": "Event types to subscribe to.",
                },
                "organization": _organization_uri_prop(),
                "user": _user_uri_prop(),
                "scope": {
                    "type": "string",
                    "enum": ["organization", "user", "group"],
                    "default": "organization",
                    "description": "Subscription scope. 'user' requires the user URI too.",
                },
                "group": {
                    **_group_uri_prop(),
                    "description": "Group URI from list_groups. Required when scope is group.",
                },
                "signing_key": {
                    "type": "string",
                    "description": "Optional shared secret Calendly uses to sign callback payloads.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["url", "events", "organization", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_webhook_subscription",
        "provider": "calendly",
        "description": "Delete a webhook subscription by its URI/UUID.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "webhook_id": _webhook_id_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["webhook_id", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_webhook_subscriptions",
        "provider": "calendly",
        "description": "List webhook subscriptions for an organization (and optionally a specific user)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "user": _user_uri_prop(),
                "scope": {
                    "type": "string",
                    "enum": ["organization", "user", "group"],
                    "default": "organization",
                    "description": "Subscription scope. 'user' requires the user URI too.",
                },
                "group": {
                    **_group_uri_prop(),
                    "description": "Group URI from list_groups. Required when scope is group.",
                },
                "sort": _sort_prop("created_at:desc"),
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page_token": {"type": "string"},
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_user",
        "provider": "calendly",
        "description": "Get a Calendly user by URI (name, email, timezone, scheduling URL).",
        "parameter_schema": {
            "type": "object",
            "properties": {"user": _user_uri_prop()},
            "required": ["user"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_organization",
        "provider": "calendly",
        "description": "Get an organization's details (name, plan, stage).",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization": _organization_uri_prop()},
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_teams",
        "provider": "calendly",
        "description": "List teams in the organization, optionally only those a user belongs to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": {
                    **_user_uri_prop(),
                    "description": "Only teams this user belongs to. User URI from list_organization_memberships.",
                },
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_team",
        "provider": "calendly",
        "description": "Get one team (name, organization, team scheduling URL).",
        "parameter_schema": {
            "type": "object",
            "properties": {"team": _team_uri_prop()},
            "required": ["team"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_organization_membership",
        "provider": "calendly",
        "description": "Get one organization membership (user, role, organization).",
        "parameter_schema": {
            "type": "object",
            "properties": {"membership": _membership_uri_prop()},
            "required": ["membership"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.remove_organization_membership",
        "provider": "calendly",
        "description": "Remove a user from the organization. Requires an admin token.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "membership": _membership_uri_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["membership", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_organization_invitations",
        "provider": "calendly",
        "description": "List invitations sent to join an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "status": {
                    "type": "string",
                    "enum": ["pending", "accepted", "declined"],
                    "description": "Only return invitations in this state.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Only return the invitation sent to this email.",
                },
                "sort": _sort_prop("created_at:desc"),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_organization_invitation",
        "provider": "calendly",
        "description": "Get one organization invitation and its status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "invitation": _invitation_uri_prop(),
            },
            "required": ["invitation"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_organization_invitation",
        "provider": "calendly",
        "description": "Invite someone by email to join the organization. Sends an email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address to send the invitation to.",
                },
            },
            "required": ["organization", "email"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.revoke_organization_invitation",
        "provider": "calendly",
        "description": "Revoke a pending organization invitation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "invitation": _invitation_uri_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["invitation", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_event_type",
        "provider": "calendly",
        "description": "Create a one-on-one event type for a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "owner": {
                    **_user_uri_prop(),
                    "description": "User URI that will host the event type.",
                },
                **_event_type_fields(""),
            },
            "required": ["owner", "name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.update_event_type",
        "provider": "calendly",
        "description": "Update an event type's name, duration, locations or other settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                **_event_type_fields(""),
            },
            "required": ["event_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_event_type_available_times",
        "provider": "calendly",
        "description": "List bookable start times for an event type within a range of up to 31 days.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                **_time_range_props("At most 31 days after start_time."),
            },
            "required": ["event_type", "start_time", "end_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_event_type_hosts",
        "provider": "calendly",
        "description": "List the hosts (memberships) assigned to an event type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["event_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_one_off_event_type",
        "provider": "calendly",
        "description": "Create a one-off meeting event type with its own dates and location.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "maxLength": 55,
                    "description": "Meeting name shown on the booking page.",
                },
                "host": {
                    **_user_uri_prop(),
                    "description": "User URI that hosts the meeting.",
                },
                "co_hosts": {
                    "type": "array",
                    "maxItems": 9,
                    "items": {"type": "string"},
                    "description": "Additional host user URIs from list_organization_memberships.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 720,
                    "description": "Meeting length in minutes (e.g. 30).",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA time zone for the dates (e.g. Europe/Copenhagen).",
                },
                "date_setting": {
                    "type": "object",
                    "description": "When it can be booked. Set type and its matching fields.",
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["date_range", "days_in_future", "spots"],
                            "description": "Booking window style.",
                        },
                        "start_date": {
                            "type": "string",
                            "format": "date",
                            "description": "First bookable day for date_range (e.g. 2026-11-02).",
                        },
                        "end_date": {
                            "type": "string",
                            "format": "date",
                            "description": "Last bookable day for date_range (e.g. 2026-11-06).",
                        },
                        "days": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 365,
                            "description": "Number of days ahead for days_in_future.",
                        },
                        "only_weekdays": {
                            "type": "boolean",
                            "description": "Count only weekdays for days_in_future.",
                        },
                        "spots": {
                            "type": "array",
                            "maxItems": 100,
                            "description": "Exact slots for spots, as start_time/end_time pairs.",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "start_time": {
                                        "type": "string",
                                        "format": "date-time",
                                        "description": "Slot start in ISO 8601.",
                                    },
                                    "end_time": {
                                        "type": "string",
                                        "format": "date-time",
                                        "description": "Slot end in ISO 8601.",
                                    },
                                },
                                "required": ["start_time", "end_time"],
                            },
                        },
                    },
                    "required": ["type"],
                },
                "location": {
                    "type": "object",
                    "description": "Where the meeting happens.",
                    "properties": {
                        "kind": {
                            "type": "string",
                            "enum": _LOCATION_KINDS,
                            "description": "Location type (e.g. zoom_conference or physical).",
                        },
                        "location": {
                            "type": "string",
                            "description": "Address or text for physical, custom and ask_invitee kinds.",
                        },
                        "additional_info": {
                            "type": "string",
                            "description": "Extra details shown to invitees.",
                        },
                        "phone_number": {
                            "type": "string",
                            "description": "Phone number for inbound_call (e.g. +15555550100).",
                        },
                    },
                    "required": ["kind"],
                },
            },
            "required": ["name", "host", "duration", "date_setting"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_share",
        "provider": "calendly",
        "description": "Create a customized one-time booking link for a one-on-one event type.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                "name": {
                    "type": "string",
                    "maxLength": 55,
                    "description": "Name override shown on the booking page.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 720,
                    "description": "Meeting length override in minutes.",
                },
                "duration_options": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 1, "maximum": 720},
                    "description": "Lengths in minutes the invitee can pick from.",
                },
                "period_type": {
                    "type": "string",
                    "enum": ["available_moving", "moving", "fixed", "unlimited"],
                    "description": "How far ahead it can be booked. fixed uses start_date and end_date.",
                },
                "start_date": {
                    "type": "string",
                    "format": "date",
                    "description": "First bookable day when period_type is fixed.",
                },
                "end_date": {
                    "type": "string",
                    "format": "date",
                    "description": "Last bookable day when period_type is fixed.",
                },
                "max_booking_time": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Days ahead bookable when period_type is moving.",
                },
                "hide_location": {
                    "type": "boolean",
                    "description": "Hide the location until the meeting is booked.",
                },
                "location_configurations": {
                    "type": "array",
                    "description": "Location overrides offered to the invitee.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "kind": {
                                "type": "string",
                                "enum": _LOCATION_KINDS,
                                "description": "Location type (e.g. zoom_conference).",
                            },
                            "location": {
                                "type": "string",
                                "maxLength": 255,
                                "description": "Address or text for physical and custom kinds.",
                            },
                            "additional_info": {
                                "type": "string",
                                "maxLength": 255,
                                "description": "Extra details shown to invitees.",
                            },
                            "phone_number": {
                                "type": "string",
                                "description": "Phone number for call kinds.",
                            },
                            "position": {
                                "type": "integer",
                                "description": "Display order, starting at 0.",
                            },
                        },
                        "required": ["kind"],
                    },
                },
                "availability_rule": _availability_rule_prop(
                    "Custom hours for this link only."
                ),
            },
            "required": ["event_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_user_availability_schedules",
        "provider": "calendly",
        "description": "List a user's availability schedules (working hours and date overrides).",
        "parameter_schema": {
            "type": "object",
            "properties": {"user": _user_uri_prop()},
            "required": ["user"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_user_availability_schedule",
        "provider": "calendly",
        "description": "Get one availability schedule with its rules.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "availability_schedule": _availability_schedule_uri_prop(),
            },
            "required": ["availability_schedule"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_user_busy_times",
        "provider": "calendly",
        "description": "List a user's busy blocks (Calendly and synced calendars) within up to 7 days.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                **_time_range_props("At most 7 days after start_time."),
            },
            "required": ["user", "start_time", "end_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_event_type_availability_schedules",
        "provider": "calendly",
        "description": "List the availability schedules used by an event type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
            },
            "required": ["event_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.update_event_type_availability_schedules",
        "provider": "calendly",
        "description": (
            "Replace the bookable hours of an event type. Sending rules overwrites "
            "every existing rule, so read them first with "
            "list_event_type_availability_schedules and send the full set."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                "availability_rule": _event_type_availability_rule_prop(),
                "availability_setting": {
                    "type": "string",
                    "enum": ["host"],
                    "default": "host",
                    "description": "Whose availability the rule applies to.",
                },
            },
            "required": ["event_type", "availability_rule"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_event_invitee",
        "provider": "calendly",
        "description": "Get one invitee of a scheduled event, including form answers and tracking.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_event": _scheduled_event_uri_prop(),
                "invitee": _invitee_uri_prop(),
            },
            "required": ["invitee"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_event_invitee",
        "provider": "calendly",
        "description": "Book a meeting for an invitee on an event type. Sends invites. Paid plans only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_uri_prop(),
                "event_type": _event_type_uri_prop(),
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Slot start in ISO 8601 UTC from list_event_type_available_times.",
                },
                "invitee": {
                    "type": "object",
                    "description": "Person being booked.",
                    "properties": {
                        "name": {"type": "string", "description": "Full name."},
                        "first_name": {
                            "type": "string",
                            "description": "First name, if the event type asks for split names.",
                        },
                        "last_name": {
                            "type": "string",
                            "description": "Last name, if the event type asks for split names.",
                        },
                        "email": {
                            "type": "string",
                            "format": "email",
                            "description": "Invitee email that receives the confirmation.",
                        },
                        "timezone": {
                            "type": "string",
                            "description": "Invitee IANA time zone (e.g. America/Chicago).",
                        },
                        "text_reminder_number": {
                            "type": "string",
                            "description": "Phone number for SMS reminders (e.g. +15555550100).",
                        },
                    },
                    "required": ["email", "timezone"],
                },
                "location": {
                    "type": "object",
                    "description": "Location choice when the event type offers several.",
                    "properties": {
                        "kind": {
                            "type": "string",
                            "enum": _LOCATION_KINDS,
                            "description": "One of the event type's location kinds.",
                        },
                        "location": {
                            "type": "string",
                            "description": "Address, phone number or text the kind needs.",
                        },
                    },
                    "required": ["kind"],
                },
                "questions_and_answers": {
                    "type": "array",
                    "description": "Answers to the event type's booking questions.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "Question text exactly as on the event type.",
                            },
                            "answer": {"type": "string", "description": "Answer text."},
                            "position": {
                                "type": "integer",
                                "description": "Question position on the event type, from 0.",
                            },
                        },
                        "required": ["question", "answer", "position"],
                    },
                },
                "tracking": {
                    "type": "object",
                    "description": "UTM and Salesforce tracking values stored on the booking.",
                    "properties": {
                        k: {"type": "string", "description": f"{k} value."}
                        for k in (
                            "utm_campaign",
                            "utm_source",
                            "utm_medium",
                            "utm_content",
                            "utm_term",
                            "salesforce_uuid",
                        )
                    },
                },
                "event_guests": {
                    "type": "array",
                    "maxItems": 10,
                    "items": {"type": "string", "format": "email"},
                    "description": "Extra guest emails to add to the meeting.",
                },
            },
            "required": ["event_type", "start_time", "invitee"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_invitee_no_show",
        "provider": "calendly",
        "description": "Mark an invitee as a no-show.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_event": _scheduled_event_uri_prop(),
                "invitee": _invitee_uri_prop(),
            },
            "required": ["invitee"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_invitee_no_show",
        "provider": "calendly",
        "description": "Get an invitee no-show record.",
        "parameter_schema": {
            "type": "object",
            "properties": {"no_show": _no_show_uri_prop()},
            "required": ["no_show"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_invitee_no_show",
        "provider": "calendly",
        "description": "Undo a no-show mark on an invitee.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "no_show": _no_show_uri_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["no_show", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_groups",
        "provider": "calendly",
        "description": "List groups in an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_group",
        "provider": "calendly",
        "description": "Get a group's details and member count.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "group": _group_uri_prop(),
            },
            "required": ["group"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_group_relationships",
        "provider": "calendly",
        "description": "List group memberships and admin roles. Filter by organization, owner or group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "owner": {
                    "type": "string",
                    "description": "Organization membership or invitation URI to filter by.",
                },
                "group": _group_uri_prop(),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_group_relationship",
        "provider": "calendly",
        "description": "Get one group relationship (member or admin of a group).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_relationship": {
                    "type": "string",
                    "description": "Group relationship URI from list_group_relationships.",
                },
            },
            "required": ["group_relationship"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_routing_forms",
        "provider": "calendly",
        "description": "List routing forms in an organization.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "sort": _sort_prop("created_at:desc"),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_routing_form",
        "provider": "calendly",
        "description": "Get a routing form with its questions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "routing_form": _routing_form_uri_prop(),
            },
            "required": ["routing_form"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_routing_form_submissions",
        "provider": "calendly",
        "description": "List submissions to a routing form, with answers and routing result.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "routing_form": _routing_form_uri_prop(),
                "sort": _sort_prop("created_at:desc"),
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["routing_form"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_routing_form_submission",
        "provider": "calendly",
        "description": "Get one routing form submission.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "submission": {
                    "type": "string",
                    "description": "Submission URI from list_routing_form_submissions.",
                },
            },
            "required": ["submission"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_user_meeting_locations",
        "provider": "calendly",
        "description": "List the meeting locations (conferencing, phone, places) a user has set up.",
        "parameter_schema": {
            "type": "object",
            "properties": {"user": _user_uri_prop()},
            "required": ["user"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_webhook_subscription",
        "provider": "calendly",
        "description": "Get one webhook subscription (callback URL, events, state).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "webhook_id": _webhook_id_prop(),
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_sample_webhook_data",
        "provider": "calendly",
        "description": "Get an example webhook payload for an event, for testing a receiver.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event": {
                    "type": "string",
                    "enum": _WEBHOOK_EVENTS,
                    "description": "Webhook event to get a sample payload for.",
                },
                "organization": _organization_uri_prop(),
                "scope": {
                    "type": "string",
                    "enum": ["organization", "user", "group"],
                    "default": "organization",
                    "description": "Subscription scope the sample is shaped for.",
                },
                "user": _user_uri_prop(),
                "group": {
                    **_group_uri_prop(),
                    "description": "Group URI from list_groups. Required when scope is group.",
                },
            },
            "required": ["event", "organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_activity_log_entries",
        "provider": "calendly",
        "description": "List organization audit log entries. Enterprise plans only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "search_term": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Text to search for. Use | for OR and - to exclude (e.g. login|logout).",
                },
                "actor": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only entries by these user URIs (from list_organization_memberships).",
                },
                "namespace": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only entries in these categories (e.g. User, Organization).",
                },
                "action": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only entries with these actions (e.g. Add, Remove).",
                },
                "min_occurred_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only entries after this time (ISO 8601 UTC).",
                },
                "max_occurred_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only entries before this time (ISO 8601 UTC).",
                },
                "sort": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "action:asc",
                            "action:desc",
                            "actor.display_name:asc",
                            "actor.display_name:desc",
                            "actor.uri:asc",
                            "actor.uri:desc",
                            "namespace:asc",
                            "namespace:desc",
                            "occurred_at:asc",
                            "occurred_at:desc",
                        ],
                    },
                    "description": "Sort keys as field:direction (e.g. occurred_at:desc).",
                },
                "count": {
                    **_count_prop(),
                    "maximum": 1000,
                    "description": "Maximum number of entries to return (1 to 1000).",
                },
                "page_token": _page_token_prop(),
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_outgoing_communications",
        "provider": "calendly",
        "description": "List emails and texts Calendly sent for the organization. Enterprise plans only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization": _organization_uri_prop(),
                "min_created_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only messages sent after this time (ISO 8601 UTC).",
                },
                "max_created_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only messages sent before this time (ISO 8601 UTC).",
                },
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
            "required": ["organization"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_invitee_data",
        "provider": "calendly",
        "description": "Permanently erase all booking data for invitee emails. Enterprise plans only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emails": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "format": "email"},
                    "description": "Invitee email addresses whose data should be erased.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["emails", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_scheduled_event_data",
        "provider": "calendly",
        "description": "Permanently erase scheduled events in a past time range. Enterprise plans only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start of the range to erase (ISO 8601 UTC, in the past).",
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "End of the range to erase. At most 24 months after start_time.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["start_time", "end_time", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_meeting_recaps",
        "provider": "calendly",
        "description": "List Notetaker meeting recaps for the user. Paid plans only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event": {
                    "type": "string",
                    "description": "Only the recap for this scheduled event URI.",
                },
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only meetings ending at or after this time (ISO 8601).",
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only meetings starting at or before this time (ISO 8601).",
                },
                "status": {
                    "type": "string",
                    "enum": ["available", "processing", "unavailable"],
                    "description": "Recap state. Calendly returns only available recaps when unset.",
                },
                "attendee": {
                    "type": "string",
                    "format": "email",
                    "description": "Only recaps that include this attendee email.",
                },
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_meeting_recap",
        "provider": "calendly",
        "description": "Get a meeting recap with summary, action items and discussion notes.",
        "parameter_schema": {
            "type": "object",
            "properties": {"recap": _recap_uri_prop()},
            "required": ["recap"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_meeting_recap_transcript",
        "provider": "calendly",
        "description": "Get the full transcript text of a recorded meeting.",
        "parameter_schema": {
            "type": "object",
            "properties": {"recap": _recap_uri_prop()},
            "required": ["recap"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.update_meeting_recap",
        "provider": "calendly",
        "description": "Edit a meeting recap's summary, action items or discussion notes.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recap": _recap_uri_prop(),
                "summary_md": {
                    "type": ["string", "null"],
                    "description": "New summary in Markdown. Replaces the current text; null clears it.",
                },
                "action_items_md": {
                    "type": ["string", "null"],
                    "description": "New action items in Markdown. Replaces the current text; null clears it.",
                },
                "discussion_md": {
                    "type": ["string", "null"],
                    "description": "New discussion notes in Markdown. Replaces the current text; null clears it.",
                },
            },
            "required": ["recap"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_meeting_recap",
        "provider": "calendly",
        "description": "Permanently delete a meeting recap and its transcript.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recap": _recap_uri_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["recap", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_contacts",
        "provider": "calendly",
        "description": "List and search the user's Calendly contacts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": _contact_filter(
                    "Exact email match. Comma separate to match several."
                ),
                "phone_number": _contact_filter(
                    "Exact phone number match. Comma separate to match several."
                ),
                "name": _contact_filter(
                    "Partial name match. Comma separate to match several."
                ),
                "company": _contact_filter(
                    "Partial company match. Comma separate to match several."
                ),
                "job_title": _contact_filter(
                    "Partial job title match. Comma separate to match several."
                ),
                "timezone": _contact_filter(
                    "Exact IANA time zone (e.g. Europe/Paris)."
                ),
                "country": _contact_filter("Two-letter country code (e.g. US)."),
                "state": _contact_filter("Exact state, province or region."),
                "city": _contact_filter("Partial city match."),
                "sort": _sort_prop("updated_at:desc"),
                "exclude": _CONTACT_EXCLUDE_PROP,
                "count": _count_prop(),
                "page_token": _page_token_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_contact",
        "provider": "calendly",
        "description": "Get a contact with meeting history dates and custom fields.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact": _contact_uri_prop(),
                "exclude": _CONTACT_EXCLUDE_PROP,
            },
            "required": ["contact"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.create_contact",
        "provider": "calendly",
        "description": "Add a person to the user's Calendly contacts with name, emails and optional details.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _contact_fields(),
            "required": ["name", "emails"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.update_contact",
        "provider": "calendly",
        "description": "Update a contact. Array fields replace the stored list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"contact": _contact_uri_prop(), **_contact_fields()},
            "required": ["contact"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.delete_contact",
        "provider": "calendly",
        "description": "Permanently delete a contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact": _contact_uri_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["contact", "confirm"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.list_contact_custom_field_definitions",
        "provider": "calendly",
        "description": "List the custom fields defined for contacts.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "calendly.get_contact_custom_field_definition",
        "provider": "calendly",
        "description": "Get one contact custom field definition with its options.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_field_definition": _custom_field_definition_uri_prop(),
            },
            "required": ["custom_field_definition"],
        },
        "required_scopes": [],
    },
]
