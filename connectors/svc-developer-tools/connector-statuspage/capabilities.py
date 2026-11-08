"""Statuspage connector capability declarations.

Auth: API key (FlowAPIKey). Credentials shape: ``{"api_key": "<key>"}``.
The key is sent as ``Authorization: OAuth <api_key>`` (Statuspage's literal
scheme — not Bearer, not Basic).

`page_id` is an account-scoped identifier required on most endpoints. It is
resolver-bound to ``statuspage.list_pages``. Resource ids (component_id,
incident_id) are runtime — they come from per-page list endpoints and carry
``x-enum-depends-on: ["page_id"]``.
"""


def _page_id_prop():
    return {
        "type": "string",
        "description": "Statuspage page id",
        "x-enum-from": "statuspage.list_pages",
        "x-enum-value-path": "$.pages[*].id",
        "x-enum-label-path": "$.pages[*].name",
    }


def _component_id_prop():
    return {
        "type": "string",
        "description": "Component id",
        "x-enum-from": "statuspage.list_components",
        "x-enum-from-args": {"page_id": "$param:page_id"},
        "x-enum-depends-on": ["page_id"],
        "x-enum-value-path": "$.components[*].id",
        "x-enum-label-path": "$.components[*].name",
    }


def _incident_id_prop():
    return {
        "type": "string",
        "description": "Incident id",
        "x-enum-from": "statuspage.list_incidents",
        "x-enum-from-args": {"page_id": "$param:page_id"},
        "x-enum-depends-on": ["page_id"],
        "x-enum-value-path": "$.incidents[*].id",
        "x-enum-label-path": "$.incidents[*].name",
    }


def _page_scoped_enum(
    source, list_key, label, description, extra_args=None, fixed_args=None
):
    args = {"page_id": "$param:page_id"}
    args.update(extra_args or {})
    depends_on = list(args)
    args.update(fixed_args or {})
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-from-args": args,
        "x-enum-depends-on": depends_on,
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
    }


def _subscriber_id_prop(state=None):
    return _page_scoped_enum(
        "statuspage.list_subscribers",
        "subscribers",
        "email",
        "Subscriber id from list_subscribers",
        fixed_args={"state": state} if state else None,
    )


def _incident_subscriber_id_prop():
    return _page_scoped_enum(
        "statuspage.list_incident_subscribers",
        "subscribers",
        "email",
        "Incident subscriber id from list_incident_subscribers",
        {"incident_id": "$param:incident_id"},
    )


def _component_group_id_prop():
    return _page_scoped_enum(
        "statuspage.list_component_groups",
        "component_groups",
        "name",
        "Component group id from list_component_groups",
    )


def _metric_id_prop():
    return _page_scoped_enum(
        "statuspage.list_metrics",
        "metrics",
        "name",
        "Metric id from list_metrics",
    )


def _metrics_provider_id_prop():
    return _page_scoped_enum(
        "statuspage.list_metrics_providers",
        "metrics_providers",
        "type",
        "Metric provider id from list_metrics_providers",
    )


def _page_access_user_id_prop():
    return _page_scoped_enum(
        "statuspage.list_page_access_users",
        "page_access_users",
        "email",
        "Page access user id from list_page_access_users",
    )


def _page_access_group_id_prop():
    return _page_scoped_enum(
        "statuspage.list_page_access_groups",
        "page_access_groups",
        "name",
        "Page access group id from list_page_access_groups",
    )


def _incident_update_id_prop():
    return {
        "type": "string",
        "description": "Incident update id from the incident_updates list of get_incident",
        "x-enum-from": "statuspage.get_incident",
        "x-enum-from-args": {
            "page_id": "$param:page_id",
            "incident_id": "$param:incident_id",
        },
        "x-enum-depends-on": ["page_id", "incident_id"],
        "x-enum-value-path": "$.incident.incident_updates[*].id",
        "x-enum-label-path": "$.incident.incident_updates[*].status",
    }


def _organization_id_prop():
    return {
        "type": "string",
        "description": "Statuspage organization id, shown in the API page of the Statuspage manage UI",
    }


def _user_id_prop():
    return {
        "type": "string",
        "description": "Organization user id from list_users",
        "x-enum-from": "statuspage.list_users",
        "x-enum-from-args": {"organization_id": "$param:organization_id"},
        "x-enum-depends-on": ["organization_id"],
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].email",
    }


def _page_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "description": "Result page to fetch, starting at 1",
    }


def _per_page_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": "Results per page, up to 100",
    }


def _id_list_prop(item, description):
    return {"type": "array", "minItems": 1, "items": item, "description": description}


def _uptime_props():
    return {
        "start": {
            "type": "string",
            "description": "Start date (YYYY-MM-DD); defaults to the start date or 90 days ago",
        },
        "end": {
            "type": "string",
            "description": "End date (YYYY-MM-DD); defaults to today in the page time zone",
        },
        "skip_related_events": {
            "type": "boolean",
            "description": "Leave out the related incident and maintenance events",
        },
    }


def _cap(capability_id, description, properties, required, destructive=False):
    cap = {
        "capability_id": capability_id,
        "provider": "statuspage",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_COMPONENT_STATUS_ENUM = [
    "operational",
    "under_maintenance",
    "degraded_performance",
    "partial_outage",
    "major_outage",
]

_INCIDENT_STATUS_ENUM = [
    "investigating",
    "identified",
    "monitoring",
    "resolved",
]

_MAINTENANCE_STATUS_ENUM = ["scheduled", "in_progress", "verifying", "completed"]

_INCIDENT_UPDATE_STATUS_ENUM = (
    _INCIDENT_STATUS_ENUM + _MAINTENANCE_STATUS_ENUM + ["postmortem"]
)

_IMPACT_ENUM = ["none", "maintenance", "minor", "major", "critical"]


_SUBSCRIBER_TYPE_ENUM = [
    "email",
    "sms",
    "webhook",
    "slack",
    "teams",
    "integration_partner",
]

_SUBSCRIBER_STATE_ENUM = ["active", "unconfirmed", "quarantined", "all"]

_TEMPLATE_STATUS_ENUM = _INCIDENT_STATUS_ENUM + _MAINTENANCE_STATUS_ENUM


def _bulk_subscribers_prop(description, state=None, max_items=None):
    ids = {"type": "array", "minItems": 1, "items": _subscriber_id_prop(state)}
    if max_items:
        ids["maxItems"] = max_items
    return {
        "description": description,
        "oneOf": [ids, {"type": "string", "enum": ["all"]}],
    }


_PAGE_ACCESS_GROUP_FIELDS = {
    "name": {
        "type": "string",
        "minLength": 1,
        "description": "Name shown to page admins when granting access",
    },
    "external_identifier": {
        "type": "string",
        "description": "Matching group name or id in your identity provider",
    },
    "component_ids": {
        "type": "array",
        "items": _component_id_prop(),
        "description": "Components members can see, from list_components",
    },
    "metric_ids": {
        "type": "array",
        "items": _metric_id_prop(),
        "description": "Metrics members can see, from list_metrics",
    },
    "page_access_user_ids": {
        "type": "array",
        "items": _page_access_user_id_prop(),
        "description": "Members, from list_page_access_users",
    },
}


CAPABILITIES = [
    # --- Pages ---
    {
        "capability_id": "statuspage.list_pages",
        "provider": "statuspage",
        "description": "List Statuspages the API key owns. Resolver source for page_id.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.get_page",
        "provider": "statuspage",
        "description": "Read page settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"page_id": _page_id_prop()},
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Components ---
    {
        "capability_id": "statuspage.list_components",
        "provider": "statuspage",
        "description": "List components / component groups for a page. Resolver source for component_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.get_component",
        "provider": "statuspage",
        "description": "Detail on one component.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "component_id": _component_id_prop(),
            },
            "required": ["page_id", "component_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.update_component",
        "provider": "statuspage",
        "description": (
            "Change a component's status (operational, degraded, partial outage, "
            "major outage) or other attrs. Core capability during an incident."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "component_id": _component_id_prop(),
                "status": {"type": "string", "enum": _COMPONENT_STATUS_ENUM},
                "name": {"type": "string", "maxLength": 255},
                "description": {"type": "string"},
                "only_show_if_degraded": {"type": "boolean"},
                "showcase": {"type": "boolean"},
                "group_id": {
                    **_component_group_id_prop(),
                    "description": "Group to move the component into, from list_component_groups",
                },
                "start_date": {
                    "type": "string",
                    "description": "Date the component went live (YYYY-MM-DD)",
                },
            },
            "required": ["page_id", "component_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # --- Incidents ---
    {
        "capability_id": "statuspage.list_incidents",
        "provider": "statuspage",
        "description": "List incidents (active + scheduled + resolved). Resolver source for incident_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "q": {
                    "type": "string",
                    "description": "Free-text search across incident bodies",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.list_unresolved_incidents",
        "provider": "statuspage",
        "description": "Just the active / unresolved incidents — common quick-check.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "page": _page_prop(),
                "per_page": _per_page_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.get_incident",
        "provider": "statuspage",
        "description": "Detail on a single incident including all updates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "incident_id": _incident_id_prop(),
            },
            "required": ["page_id", "incident_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.create_incident",
        "provider": "statuspage",
        "description": "Open a new incident. Optionally affects components.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Headline shown on status page",
                },
                "status": {"type": "string", "enum": _INCIDENT_STATUS_ENUM},
                "impact_override": {"type": "string", "enum": _IMPACT_ENUM},
                "body": {
                    "type": "string",
                    "description": "First incident update body (markdown)",
                },
                "component_ids": {
                    "type": "array",
                    "items": _component_id_prop(),
                },
                "components": {
                    "type": "object",
                    "description": "Map of component_id → new status",
                    "additionalProperties": {
                        "type": "string",
                        "enum": _COMPONENT_STATUS_ENUM,
                    },
                },
                "deliver_notifications": {
                    "type": "boolean",
                    "default": True,
                    "description": "Email/SMS subscribers",
                },
                "metadata": {
                    "type": "object",
                    "description": "JSON object to attach; every top-level value must be an object",
                },
                "reminder_intervals": {
                    "type": "string",
                    "description": "Reminder hours for open incidents, for example [3, 6, 12, 24]",
                },
            },
            "required": ["page_id", "name", "status"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "statuspage.update_incident",
        "provider": "statuspage",
        "description": "Post an update to an existing incident or change its status / impact.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "incident_id": _incident_id_prop(),
                "status": {
                    "type": "string",
                    "enum": _INCIDENT_UPDATE_STATUS_ENUM,
                    "description": "investigating to resolved for incidents; scheduled to completed for maintenance",
                },
                "body": {
                    "type": "string",
                    "description": "Update body (markdown). Required to post a new update.",
                },
                "impact_override": {"type": "string", "enum": _IMPACT_ENUM},
                "components": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "string",
                        "enum": _COMPONENT_STATUS_ENUM,
                    },
                },
                "deliver_notifications": {"type": "boolean", "default": True},
                "name": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "New headline shown on the status page",
                },
                "component_ids": {
                    "type": "array",
                    "items": _component_id_prop(),
                    "description": "Affected component ids, from list_components",
                },
                "scheduled_for": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New maintenance start time (RFC 3339)",
                },
                "scheduled_until": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New maintenance end time (RFC 3339)",
                },
                "metadata": {
                    "type": "object",
                    "description": "JSON object to attach; every top-level value must be an object",
                },
                "reminder_intervals": {
                    "type": "string",
                    "description": "Reminder hours for open incidents, for example [3, 6, 12, 24]",
                },
            },
            "required": ["page_id", "incident_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "statuspage.delete_incident",
        "provider": "statuspage",
        "description": "Delete an incident (hard delete; rarely used outside test data). Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "incident_id": {"type": "string"},
            },
            "required": ["page_id", "incident_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # --- Scheduled maintenances ---
    {
        "capability_id": "statuspage.list_scheduled_maintenances",
        "provider": "statuspage",
        "description": "List scheduled maintenances (active + upcoming + completed).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "page": _page_prop(),
                "per_page": _per_page_prop(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Results per page, up to 100; per_page wins if both are set",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.create_scheduled_maintenance",
        "provider": "statuspage",
        "description": (
            "Schedule a maintenance window. Shares the create-incident endpoint; "
            "scheduled_for + scheduled_until make it a maintenance."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "name": {"type": "string", "minLength": 1, "maxLength": 255},
                "body": {"type": "string"},
                "scheduled_for": {"type": "string", "format": "date-time"},
                "scheduled_until": {"type": "string", "format": "date-time"},
                "scheduled_auto_in_progress": {
                    "type": "boolean",
                    "default": False,
                },
                "scheduled_auto_completed": {
                    "type": "boolean",
                    "default": False,
                },
                "scheduled_remind_prior": {
                    "type": "boolean",
                    "default": False,
                },
                "component_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "deliver_notifications": {"type": "boolean", "default": True},
                "auto_transition_to_maintenance_state": {
                    "type": "boolean",
                    "description": "Set components to under maintenance when the window starts",
                },
                "auto_transition_to_operational_state": {
                    "type": "boolean",
                    "description": "Set components to operational when the window ends",
                },
                "auto_transition_deliver_notifications_at_start": {
                    "type": "boolean",
                    "description": "Notify subscribers when the window starts automatically",
                },
                "auto_transition_deliver_notifications_at_end": {
                    "type": "boolean",
                    "description": "Notify subscribers when the window ends automatically",
                },
                "metadata": {
                    "type": "object",
                    "description": "JSON object to attach; every top-level value must be an object",
                },
            },
            "required": [
                "page_id",
                "name",
                "scheduled_for",
                "scheduled_until",
            ],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # --- Subscribers (read-only) ---
    {
        "capability_id": "statuspage.list_subscribers",
        "provider": "statuspage",
        "description": "List subscribers (email/SMS/webhook).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "type": {
                    "type": "string",
                    "enum": _SUBSCRIBER_TYPE_ENUM,
                },
                "state": {
                    "type": "string",
                    "enum": _SUBSCRIBER_STATE_ENUM,
                    "default": "active",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "q": {
                    "type": "string",
                    "description": "Search email, endpoint or phone number",
                },
                "page": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Result page to fetch, starting at 0",
                },
                "sort_field": {
                    "type": "string",
                    "enum": ["primary", "created_at", "quarantined_at", "relevance"],
                    "description": "primary sorts by email, phone or endpoint; relevance needs q",
                },
                "sort_direction": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "asc for A to Z or oldest first, desc for the reverse",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Component groups ---
    {
        "capability_id": "statuspage.list_component_groups",
        "provider": "statuspage",
        "description": "Read component groupings (used for status-page layout).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "page": _page_prop(),
                "per_page": _per_page_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Metrics ---
    {
        "capability_id": "statuspage.list_metrics",
        "provider": "statuspage",
        "description": "List system metrics configured on a page",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "page": _page_prop(),
                "per_page": _per_page_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.list_metrics_providers",
        "provider": "statuspage",
        "description": "List third-party metric providers wired to the page",
        "parameter_schema": {
            "type": "object",
            "properties": {"page_id": _page_id_prop()},
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Templates ---
    {
        "capability_id": "statuspage.list_incident_templates",
        "provider": "statuspage",
        "description": "List incident templates (pre-written incident messaging)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "page": _page_prop(),
                "per_page": _per_page_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Users / audience ---
    {
        "capability_id": "statuspage.list_users",
        "provider": "statuspage",
        "description": "List org-level Statuspage users (admins / page editors)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": {
                    "type": "string",
                    "description": "Statuspage organization ID",
                },
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "page": _page_prop(),
            },
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "statuspage.list_page_access_users",
        "provider": "statuspage",
        "description": (
            "List subscribers gated by audience-specific page access "
            "(private/audience-specific status pages)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "email": {"type": "string", "description": "Filter by email"},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "page": _page_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    # --- Postmortems ---
    {
        "capability_id": "statuspage.list_postmortems",
        "provider": "statuspage",
        "description": "List postmortems attached to an incident",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_prop(),
                "incident_id": _incident_id_prop(),
            },
            "required": ["page_id", "incident_id"],
        },
        "required_scopes": [],
    },
    # --- Pages (writes) / status embed ---
    _cap(
        "statuspage.update_page",
        "Update page settings: name, domain, branding colors, subscriber options, time zone.",
        {
            "page_id": _page_id_prop(),
            "name": {"type": "string", "description": "Page name shown to visitors"},
            "domain": {"type": "string", "description": "CNAME alias for the page"},
            "subdomain": {
                "type": "string",
                "description": "Subdomain on statuspage.io",
            },
            "url": {
                "type": "string",
                "description": "Company website the page logo links to",
            },
            "branding": {
                "type": "string",
                "enum": ["basic", "premium"],
                "description": "Page template",
            },
            **{
                f"css_{c}": {
                    "type": "string",
                    "description": "CSS color, for example #FFFFFF",
                }
                for c in (
                    "body_background_color",
                    "font_color",
                    "light_font_color",
                    "greens",
                    "yellows",
                    "oranges",
                    "reds",
                    "blues",
                    "border_color",
                    "graph_color",
                    "link_color",
                    "no_data",
                )
            },
            "hidden_from_search": {
                "type": "boolean",
                "description": "Hide the page from search engines",
            },
            "viewers_must_be_team_members": {
                "type": "boolean",
                "description": "Only team members can view the page",
            },
            "allow_page_subscribers": {
                "type": "boolean",
                "description": "Visitors can subscribe to all page notifications",
            },
            "allow_incident_subscribers": {
                "type": "boolean",
                "description": "Visitors can subscribe to a single incident",
            },
            "allow_email_subscribers": {
                "type": "boolean",
                "description": "Allow email subscriptions",
            },
            "allow_sms_subscribers": {
                "type": "boolean",
                "description": "Allow SMS subscriptions",
            },
            "allow_rss_atom_feeds": {
                "type": "boolean",
                "description": "Publish RSS and Atom feeds",
            },
            "allow_webhook_subscribers": {
                "type": "boolean",
                "description": "Allow webhook subscriptions",
            },
            "notifications_from_email": {
                "type": "string",
                "description": "Sender address for notification emails",
            },
            "time_zone": {
                "type": "string",
                "description": "Page time zone, for example UTC",
            },
            "notifications_email_footer": {
                "type": "string",
                "description": "Markdown footer added to notification emails",
            },
        },
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.get_status_embed_config",
        "Read the status embed widget settings for a page.",
        {"page_id": _page_id_prop()},
        ["page_id"],
    ),
    _cap(
        "statuspage.update_status_embed_config",
        "Change the status embed widget position and colors.",
        {
            "page_id": _page_id_prop(),
            "position": {
                "type": "string",
                "description": "Corner for the widget, for example bottom-left",
            },
            "incident_background_color": {
                "type": "string",
                "description": "Widget background color during incidents",
            },
            "incident_text_color": {
                "type": "string",
                "description": "Widget text color during incidents",
            },
            "maintenance_background_color": {
                "type": "string",
                "description": "Widget background color during maintenance",
            },
            "maintenance_text_color": {
                "type": "string",
                "description": "Widget text color during maintenance",
            },
        },
        ["page_id"],
        destructive=True,
    ),
    # --- Components (writes / uptime) ---
    _cap(
        "statuspage.create_component",
        "Add a component to a page.",
        {
            "page_id": _page_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Component name shown on the page",
            },
            "description": {
                "type": "string",
                "description": "Longer description of the component",
            },
            "status": {
                "type": "string",
                "enum": _COMPONENT_STATUS_ENUM,
                "description": "Initial status",
            },
            "group_id": {
                **_component_group_id_prop(),
                "description": "Group to place the component in, from list_component_groups",
            },
            "showcase": {
                "type": "boolean",
                "description": "Show uptime history for this component",
            },
            "only_show_if_degraded": {
                "type": "boolean",
                "description": "Hide the component while it is operational",
            },
            "start_date": {
                "type": "string",
                "description": "Date the component went live (YYYY-MM-DD)",
            },
        },
        ["page_id", "name"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_component",
        "Delete a component from a page.",
        {"page_id": _page_id_prop(), "component_id": _component_id_prop()},
        ["page_id", "component_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.get_component_uptime",
        "Read uptime percentage and outage totals for a component over a date range.",
        {
            "page_id": _page_id_prop(),
            "component_id": _component_id_prop(),
            **_uptime_props(),
        },
        ["page_id", "component_id"],
    ),
    _cap(
        "statuspage.add_component_page_access_users",
        "Let several page access users see one component.",
        {
            "page_id": _page_id_prop(),
            "component_id": _component_id_prop(),
            "page_access_user_ids": _id_list_prop(
                _page_access_user_id_prop(),
                "Page access user ids to add, from list_page_access_users",
            ),
        },
        ["page_id", "component_id", "page_access_user_ids"],
        destructive=True,
    ),
    # --- Component groups (CRUD / uptime) ---
    _cap(
        "statuspage.get_component_group",
        "Read one component group.",
        {"page_id": _page_id_prop(), "component_group_id": _component_group_id_prop()},
        ["page_id", "component_group_id"],
    ),
    _cap(
        "statuspage.create_component_group",
        "Create a component group from existing components.",
        {
            "page_id": _page_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Group name shown on the page",
            },
            "components": _id_list_prop(
                _component_id_prop(),
                "Component ids to put in the group, from list_components",
            ),
            "description": {
                "type": "string",
                "description": "Text shown under the group name on the page",
            },
        },
        ["page_id", "name", "components"],
        destructive=True,
    ),
    _cap(
        "statuspage.update_component_group",
        "Rename a component group or change its members. Send the full member list.",
        {
            "page_id": _page_id_prop(),
            "component_group_id": _component_group_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Group name shown on the page",
            },
            "components": _id_list_prop(
                _component_id_prop(),
                "Full list of member component ids, from list_components",
            ),
            "description": {
                "type": "string",
                "description": "Text shown under the group name on the page",
            },
        },
        ["page_id", "component_group_id", "name", "components"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_component_group",
        "Delete a component group. Its components move out of the group.",
        {"page_id": _page_id_prop(), "component_group_id": _component_group_id_prop()},
        ["page_id", "component_group_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.get_component_group_uptime",
        "Read uptime data for a component group over a date range.",
        {
            "page_id": _page_id_prop(),
            "component_group_id": _component_group_id_prop(),
            **_uptime_props(),
        },
        ["page_id", "component_group_id"],
    ),
    # --- Incidents (extras) ---
    _cap(
        "statuspage.list_upcoming_maintenances",
        "List scheduled maintenances that have not started yet.",
        {
            "page_id": _page_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id"],
    ),
    _cap(
        "statuspage.list_active_maintenances",
        "List scheduled maintenances that are in progress now.",
        {
            "page_id": _page_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id"],
    ),
    _cap(
        "statuspage.update_incident_update",
        "Edit the text or display time of an update already posted on an incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "incident_update_id": _incident_update_id_prop(),
            "body": {"type": "string", "description": "New update text (markdown)"},
            "display_at": {
                "type": "string",
                "format": "date-time",
                "description": "Time shown for the update (RFC 3339)",
            },
            "deliver_notifications": {
                "type": "boolean",
                "description": "Notify subscribers about the edit",
            },
            "wants_twitter_update": {
                "type": "boolean",
                "description": "Post the edit to the linked Twitter account",
            },
        },
        ["page_id", "incident_id", "incident_update_id"],
        destructive=True,
    ),
    # --- Incident subscribers ---
    _cap(
        "statuspage.list_incident_subscribers",
        "List subscribers following a single incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id", "incident_id"],
    ),
    _cap(
        "statuspage.get_incident_subscriber",
        "Read one subscriber of a single incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "subscriber_id": _incident_subscriber_id_prop(),
        },
        ["page_id", "incident_id", "subscriber_id"],
    ),
    _cap(
        "statuspage.create_incident_subscriber",
        "Subscribe an email address or phone number to one incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "email": {"type": "string", "description": "Email address to notify"},
            "phone_number": {
                "type": "string",
                "description": "Phone number for SMS, as dialed from phone_country",
            },
            "phone_country": {
                "type": "string",
                "description": "Two-letter country code for phone_number, for example US",
            },
            "skip_confirmation_notification": {
                "type": "boolean",
                "description": "Do not send the subscription confirmation message",
            },
        },
        ["page_id", "incident_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_incident_subscriber",
        "Unsubscribe someone from a single incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "subscriber_id": _incident_subscriber_id_prop(),
        },
        ["page_id", "incident_id", "subscriber_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.resend_incident_subscriber_confirmation",
        "Resend the confirmation message to an incident subscriber.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "subscriber_id": _incident_subscriber_id_prop(),
        },
        ["page_id", "incident_id", "subscriber_id"],
        destructive=True,
    ),
    # --- Postmortems (writes) ---
    _cap(
        "statuspage.create_postmortem",
        "Create or replace the draft postmortem on an incident. Not visible until published.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "body_draft": {
                "type": "string",
                "minLength": 1,
                "description": "Draft postmortem text (markdown)",
            },
        },
        ["page_id", "incident_id", "body_draft"],
        destructive=True,
    ),
    _cap(
        "statuspage.publish_postmortem",
        "Publish the draft postmortem on an incident.",
        {
            "page_id": _page_id_prop(),
            "incident_id": _incident_id_prop(),
            "notify_subscribers": {
                "type": "boolean",
                "description": "Email page subscribers about the postmortem",
            },
            "notify_twitter": {
                "type": "boolean",
                "description": "Post the postmortem to the linked Twitter account",
            },
            "custom_tweet": {
                "type": "string",
                "description": "Tweet text to use when notify_twitter is true",
            },
        },
        ["page_id", "incident_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.revert_postmortem",
        "Unpublish a postmortem and return it to draft.",
        {"page_id": _page_id_prop(), "incident_id": _incident_id_prop()},
        ["page_id", "incident_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_postmortem",
        "Delete the postmortem on an incident.",
        {"page_id": _page_id_prop(), "incident_id": _incident_id_prop()},
        ["page_id", "incident_id"],
        destructive=True,
    ),
    # --- Subscribers (extras) ---
    _cap(
        "statuspage.get_subscriber",
        "Read one page subscriber.",
        {"page_id": _page_id_prop(), "subscriber_id": _subscriber_id_prop()},
        ["page_id", "subscriber_id"],
    ),
    _cap(
        "statuspage.create_subscriber",
        "Subscribe an email, phone number or webhook to page notifications.",
        {
            "page_id": _page_id_prop(),
            "email": {
                "type": "string",
                "description": "Email to notify; for webhooks, the contact for failures",
            },
            "endpoint": {
                "type": "string",
                "description": "Webhook URL to receive notifications",
            },
            "phone_number": {
                "type": "string",
                "description": "Phone number for SMS, as dialed from phone_country",
            },
            "phone_country": {
                "type": "string",
                "description": "Two-letter country code for phone_number, for example US",
            },
            "skip_confirmation_notification": {
                "type": "boolean",
                "description": "Do not send the subscription confirmation message",
            },
            "page_access_user": {
                **_page_access_user_id_prop(),
                "description": "Page access user the subscriber belongs to, from list_page_access_users",
            },
            "component_ids": {
                "type": "array",
                "items": _component_id_prop(),
                "description": "Only notify for these components, from list_components",
            },
        },
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.update_subscriber",
        "Set which components a subscriber gets notified about.",
        {
            "page_id": _page_id_prop(),
            "subscriber_id": _subscriber_id_prop(),
            "component_ids": {
                "type": "array",
                "items": _component_id_prop(),
                "description": "Full list of component ids to notify for, from list_components",
            },
        },
        ["page_id", "subscriber_id", "component_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_subscriber",
        "Unsubscribe a page subscriber.",
        {
            "page_id": _page_id_prop(),
            "subscriber_id": _subscriber_id_prop(),
            "skip_unsubscription_notification": {
                "type": "boolean",
                "description": "Do not tell the subscriber they were unsubscribed",
            },
        },
        ["page_id", "subscriber_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.resend_subscriber_confirmation",
        "Resend the confirmation message to one page subscriber.",
        {"page_id": _page_id_prop(), "subscriber_id": _subscriber_id_prop()},
        ["page_id", "subscriber_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.list_unsubscribed_subscribers",
        "List subscribers who have unsubscribed from the page.",
        {
            "page_id": _page_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id"],
    ),
    _cap(
        "statuspage.count_subscribers",
        "Count page subscribers by type, optionally filtered by type and state.",
        {
            "page_id": _page_id_prop(),
            "type": {
                "type": "string",
                "enum": _SUBSCRIBER_TYPE_ENUM,
                "description": "Only count this subscriber type",
            },
            "state": {
                "type": "string",
                "enum": _SUBSCRIBER_STATE_ENUM,
                "description": "Only count subscribers in this state",
            },
        },
        ["page_id"],
    ),
    _cap(
        "statuspage.get_subscriber_histogram",
        "Count page subscribers by type and state.",
        {"page_id": _page_id_prop()},
        ["page_id"],
    ),
    _cap(
        "statuspage.reactivate_subscribers",
        "Reactivate quarantined subscribers.",
        {
            "page_id": _page_id_prop(),
            "subscribers": _bulk_subscribers_prop(
                'Quarantined subscriber ids from list_subscribers, or "all"',
                state="quarantined",
            ),
            "type": {
                "type": "string",
                "enum": ["email", "sms", "slack", "webhook", "integration_partner"],
                "description": "Only reactivate this subscriber type",
            },
        },
        ["page_id", "subscribers"],
        destructive=True,
    ),
    _cap(
        "statuspage.unsubscribe_subscribers",
        "Unsubscribe up to 100 subscribers, or all of them, in one call.",
        {
            "page_id": _page_id_prop(),
            "subscribers": _bulk_subscribers_prop(
                'Up to 100 subscriber ids from list_subscribers, or "all"',
                max_items=100,
            ),
            "type": {
                "type": "string",
                "enum": _SUBSCRIBER_TYPE_ENUM,
                "description": "Only unsubscribe this subscriber type",
            },
            "state": {
                "type": "string",
                "enum": _SUBSCRIBER_STATE_ENUM,
                "description": "Only unsubscribe subscribers in this state",
            },
            "skip_unsubscription_notification": {
                "type": "boolean",
                "description": "Do not tell subscribers they were unsubscribed",
            },
        },
        ["page_id", "subscribers"],
        destructive=True,
    ),
    _cap(
        "statuspage.resend_subscriber_confirmations",
        "Resend confirmation messages to several unconfirmed subscribers.",
        {
            "page_id": _page_id_prop(),
            "subscribers": _bulk_subscribers_prop(
                'Unconfirmed subscriber ids from list_subscribers, or "all"',
                state="unconfirmed",
            ),
        },
        ["page_id", "subscribers"],
        destructive=True,
    ),
    # --- Templates (writes) ---
    _cap(
        "statuspage.create_incident_template",
        "Create an incident or maintenance template.",
        {
            "page_id": _page_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Template name shown in the templates list",
            },
            "title": {
                "type": "string",
                "minLength": 1,
                "description": "Incident title the template fills in",
            },
            "body": {
                "type": "string",
                "minLength": 1,
                "description": "First update text the template fills in",
            },
            "group_id": {
                "type": "string",
                "description": "Template group id from the Statuspage UI",
            },
            "update_status": {
                "type": "string",
                "enum": _TEMPLATE_STATUS_ENUM,
                "description": "Status the incident moves to when the template is used",
            },
            "should_tweet": {
                "type": "boolean",
                "description": "Preselect the tweet update option",
            },
            "should_send_notifications": {
                "type": "boolean",
                "description": "Preselect the deliver notifications option",
            },
            "component_ids": {
                "type": "array",
                "items": _component_id_prop(),
                "description": "Components the template marks as affected, from list_components",
            },
        },
        ["page_id", "name", "title", "body"],
        destructive=True,
    ),
    # --- Metrics (extras) ---
    _cap(
        "statuspage.get_metric",
        "Read one system metric.",
        {"page_id": _page_id_prop(), "metric_id": _metric_id_prop()},
        ["page_id", "metric_id"],
    ),
    _cap(
        "statuspage.update_metric",
        "Rename a metric or change its provider lookup identifier.",
        {
            "page_id": _page_id_prop(),
            "metric_id": _metric_id_prop(),
            "name": {"type": "string", "description": "Metric name shown on the page"},
            "metric_identifier": {
                "type": "string",
                "description": "Identifier used to look up the metric at the provider",
            },
        },
        ["page_id", "metric_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_metric",
        "Delete a system metric and its data.",
        {"page_id": _page_id_prop(), "metric_id": _metric_id_prop()},
        ["page_id", "metric_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.add_metric_data",
        "Submit one data point to a self-reported metric.",
        {
            "page_id": _page_id_prop(),
            "metric_id": _metric_id_prop(),
            "timestamp": {
                "type": "integer",
                "description": "Unix time in seconds for the data point",
            },
            "value": {"type": "number", "description": "Value of the data point"},
        },
        ["page_id", "metric_id", "timestamp", "value"],
        destructive=True,
    ),
    _cap(
        "statuspage.add_metrics_data",
        "Submit data points to several self-reported metrics in one call.",
        {
            "page_id": _page_id_prop(),
            "data": {
                "type": "object",
                "minProperties": 1,
                "description": "Map of metric id from list_metrics to a list of timestamp and value points",
                "additionalProperties": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "timestamp": {
                                "type": "integer",
                                "description": "Unix time in seconds",
                            },
                            "value": {
                                "type": "number",
                                "description": "Data point value",
                            },
                        },
                        "required": ["timestamp", "value"],
                    },
                },
            },
        },
        ["page_id", "data"],
        destructive=True,
    ),
    _cap(
        "statuspage.reset_metric_data",
        "Delete all data points stored for a metric.",
        {"page_id": _page_id_prop(), "metric_id": _metric_id_prop()},
        ["page_id", "metric_id"],
        destructive=True,
    ),
    # --- Metric providers (extras) ---
    _cap(
        "statuspage.get_metrics_provider",
        "Read one metric provider.",
        {
            "page_id": _page_id_prop(),
            "metrics_provider_id": _metrics_provider_id_prop(),
        },
        ["page_id", "metrics_provider_id"],
    ),
    _cap(
        "statuspage.create_metrics_provider",
        "Connect a metric provider (Pingdom, NewRelic, Librato, Datadog or Self) to a page.",
        {
            "page_id": _page_id_prop(),
            "type": {
                "type": "string",
                "enum": ["Pingdom", "NewRelic", "Librato", "Datadog", "Self"],
                "description": "Where metric data comes from; Self for data you push with add_metric_data",
            },
            "email": {
                "type": "string",
                "description": "Account email, required for Librato",
            },
            "password": {
                "type": "string",
                "description": "Account password for the provider",
            },
            "api_key": {
                "type": "string",
                "description": "Provider API key, required for Datadog and NewRelic",
            },
            "api_token": {
                "type": "string",
                "description": "Provider API token, required for Librato, Datadog and Pingdom",
            },
            "application_key": {
                "type": "string",
                "description": "Provider application key, required for Pingdom",
            },
            "metric_base_uri": {
                "type": "string",
                "description": "Provider API base URL, required for Datadog and NewRelic",
            },
        },
        ["page_id", "type"],
        destructive=True,
    ),
    _cap(
        "statuspage.update_metrics_provider",
        "Change a metric provider type or base URL.",
        {
            "page_id": _page_id_prop(),
            "metrics_provider_id": _metrics_provider_id_prop(),
            "type": {
                "type": "string",
                "enum": ["Pingdom", "NewRelic", "Librato", "Datadog", "Self"],
                "description": "Where metric data comes from; Self for data you push with add_metric_data",
            },
            "metric_base_uri": {
                "type": "string",
                "description": "Provider API base URL, used by Datadog and NewRelic",
            },
        },
        ["page_id", "metrics_provider_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_metrics_provider",
        "Disconnect a metric provider from a page.",
        {
            "page_id": _page_id_prop(),
            "metrics_provider_id": _metrics_provider_id_prop(),
        },
        ["page_id", "metrics_provider_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.list_provider_metrics",
        "List the metrics pulled from one metric provider.",
        {
            "page_id": _page_id_prop(),
            "metrics_provider_id": _metrics_provider_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id", "metrics_provider_id"],
    ),
    _cap(
        "statuspage.create_provider_metric",
        "Add a metric that pulls its data from a metric provider.",
        {
            "page_id": _page_id_prop(),
            "metrics_provider_id": _metrics_provider_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "description": "Metric name shown on the page",
            },
            "metric_identifier": {
                "type": "string",
                "description": "Identifier used to look up the metric at the provider",
            },
            "transform": {
                "type": "string",
                "enum": ["average", "count", "max", "min", "sum"],
                "description": "How provider values are combined",
            },
            "application_id": {
                "type": "string",
                "description": "NewRelic application id, required for NewRelic",
            },
            "suffix": {
                "type": "string",
                "description": "Unit label shown on the graph",
            },
            "y_axis_min": {
                "type": "integer",
                "description": "Lower bound of the y axis",
            },
            "y_axis_max": {
                "type": "integer",
                "description": "Upper bound of the y axis",
            },
            "y_axis_hidden": {"type": "boolean", "description": "Hide y axis values"},
            "display": {
                "type": "boolean",
                "description": "Show the metric on the page",
            },
            "decimal_places": {
                "type": "integer",
                "minimum": 0,
                "description": "Decimal places shown on the graph",
            },
            "tooltip_description": {
                "type": "string",
                "description": "Tooltip text shown on the graph",
            },
        },
        ["page_id", "metrics_provider_id", "name"],
        destructive=True,
    ),
    # --- Page access users ---
    _cap(
        "statuspage.get_page_access_user",
        "Read one page access user on an audience-specific page.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
        },
        ["page_id", "page_access_user_id"],
    ),
    _cap(
        "statuspage.create_page_access_user",
        "Give someone access to an audience-specific page.",
        {
            "page_id": _page_id_prop(),
            "email": {
                "type": "string",
                "minLength": 1,
                "description": "Email of the user to add",
            },
            "external_login": {
                "type": "string",
                "description": "User id from your identity provider, usually the uid",
            },
            "page_access_group_ids": {
                "type": "array",
                "items": _page_access_group_id_prop(),
                "description": "Groups to add the user to, from list_page_access_groups",
            },
            "subscribe_to_components": {
                "type": "boolean",
                "description": "Subscribe the user to the components they can see",
            },
        },
        ["page_id", "email"],
        destructive=True,
    ),
    _cap(
        "statuspage.update_page_access_user",
        "Change a page access user's email, login or groups.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "email": {"type": "string", "description": "New email for the user"},
            "external_login": {
                "type": "string",
                "description": "User id from your identity provider, usually the uid",
            },
            "page_access_group_ids": {
                "type": "array",
                "items": _page_access_group_id_prop(),
                "description": "Full list of group ids, from list_page_access_groups",
            },
        },
        ["page_id", "page_access_user_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_page_access_user",
        "Remove a user's access to an audience-specific page.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
        },
        ["page_id", "page_access_user_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.list_page_access_user_components",
        "List the components a page access user can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id", "page_access_user_id"],
    ),
    _cap(
        "statuspage.add_page_access_user_components",
        "Let a page access user see more components.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "component_ids": _id_list_prop(
                _component_id_prop(), "Component ids to add, from list_components"
            ),
        },
        ["page_id", "page_access_user_id", "component_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.replace_page_access_user_components",
        "Replace the full set of components a page access user can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "component_ids": _id_list_prop(
                _component_id_prop(), "Full list of component ids, from list_components"
            ),
        },
        ["page_id", "page_access_user_id", "component_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.remove_page_access_user_component",
        "Stop a page access user from seeing one component.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "component_id": _component_id_prop(),
        },
        ["page_id", "page_access_user_id", "component_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.list_page_access_user_metrics",
        "List the metrics a page access user can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id", "page_access_user_id"],
    ),
    _cap(
        "statuspage.add_page_access_user_metrics",
        "Let a page access user see more metrics.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "metric_ids": _id_list_prop(
                _metric_id_prop(), "Metric ids to add, from list_metrics"
            ),
        },
        ["page_id", "page_access_user_id", "metric_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.replace_page_access_user_metrics",
        "Replace the full set of metrics a page access user can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "metric_ids": _id_list_prop(
                _metric_id_prop(), "Full list of metric ids, from list_metrics"
            ),
        },
        ["page_id", "page_access_user_id", "metric_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.remove_page_access_user_metric",
        "Stop a page access user from seeing one metric.",
        {
            "page_id": _page_id_prop(),
            "page_access_user_id": _page_access_user_id_prop(),
            "metric_id": _metric_id_prop(),
        },
        ["page_id", "page_access_user_id", "metric_id"],
        destructive=True,
    ),
    # --- Page access groups ---
    _cap(
        "statuspage.list_page_access_groups",
        "List page access groups on an audience-specific page. Resolver source for page_access_group_id.",
        {
            "page_id": _page_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id"],
    ),
    _cap(
        "statuspage.get_page_access_group",
        "Read one page access group.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
        },
        ["page_id", "page_access_group_id"],
    ),
    _cap(
        "statuspage.create_page_access_group",
        "Create a page access group that controls which components and metrics members see.",
        {"page_id": _page_id_prop(), **_PAGE_ACCESS_GROUP_FIELDS},
        ["page_id", "name"],
        destructive=True,
    ),
    _cap(
        "statuspage.update_page_access_group",
        "Change a page access group's name, members, components or metrics.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
            **_PAGE_ACCESS_GROUP_FIELDS,
        },
        ["page_id", "page_access_group_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_page_access_group",
        "Delete a page access group.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
        },
        ["page_id", "page_access_group_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.list_page_access_group_components",
        "List the components a page access group can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
            "page": _page_prop(),
            "per_page": _per_page_prop(),
        },
        ["page_id", "page_access_group_id"],
    ),
    _cap(
        "statuspage.add_page_access_group_components",
        "Let a page access group see more components.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
            "component_ids": _id_list_prop(
                _component_id_prop(), "Component ids to add, from list_components"
            ),
        },
        ["page_id", "page_access_group_id", "component_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.replace_page_access_group_components",
        "Replace the full set of components a page access group can see.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
            "component_ids": _id_list_prop(
                _component_id_prop(), "Full list of component ids, from list_components"
            ),
        },
        ["page_id", "page_access_group_id", "component_ids"],
        destructive=True,
    ),
    _cap(
        "statuspage.remove_page_access_group_component",
        "Stop a page access group from seeing one component.",
        {
            "page_id": _page_id_prop(),
            "page_access_group_id": _page_access_group_id_prop(),
            "component_id": _component_id_prop(),
        },
        ["page_id", "page_access_group_id", "component_id"],
        destructive=True,
    ),
    # --- Organization users / permissions ---
    _cap(
        "statuspage.create_user",
        "Invite a team member to the Statuspage organization.",
        {
            "organization_id": _organization_id_prop(),
            "email": {
                "type": "string",
                "minLength": 1,
                "description": "Email address the invite is sent to",
            },
            "password": {
                "type": "string",
                "description": "Initial password; omit to let the member set one",
            },
            "first_name": {"type": "string", "description": "Team member first name"},
            "last_name": {"type": "string", "description": "Team member last name"},
        },
        ["organization_id", "email"],
        destructive=True,
    ),
    _cap(
        "statuspage.delete_user",
        "Remove a team member from the Statuspage organization.",
        {"organization_id": _organization_id_prop(), "user_id": _user_id_prop()},
        ["organization_id", "user_id"],
        destructive=True,
    ),
    _cap(
        "statuspage.get_user_permissions",
        "Read which pages and roles a team member has.",
        {"organization_id": _organization_id_prop(), "user_id": _user_id_prop()},
        ["organization_id", "user_id"],
    ),
    _cap(
        "statuspage.update_user_permissions",
        "Set a team member's page roles. Pages left out lose access.",
        {
            "organization_id": _organization_id_prop(),
            "user_id": _user_id_prop(),
            "pages": {
                "type": "object",
                "minProperties": 1,
                "description": "Map of page id from list_pages to the roles to grant on that page",
                "additionalProperties": {
                    "type": "object",
                    "properties": {
                        "page_configuration": {
                            "type": "boolean",
                            "description": "Can change page settings",
                        },
                        "incident_manager": {
                            "type": "boolean",
                            "description": "Can manage incidents",
                        },
                        "maintenance_manager": {
                            "type": "boolean",
                            "description": "Can manage scheduled maintenances",
                        },
                    },
                },
            },
        },
        ["organization_id", "user_id", "pages"],
        destructive=True,
    ),
]
