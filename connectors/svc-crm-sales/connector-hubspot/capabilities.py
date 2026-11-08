"""HubSpot connector capability declarations."""


def _pipeline_object_type_prop():
    return {
        "type": "string",
        "enum": ["deals", "tickets"],
        "description": "Object type whose pipelines to list",
    }


def _pipeline_id_prop():
    return {
        "type": "string",
        "description": "HubSpot pipeline ID (per-portal, varies by objectType)",
        "x-enum-from": "hubspot.list_pipelines",
        "x-enum-from-args": {"objectType": "$param:objectType"},
        "x-enum-value-path": "$.pipelines[*].id",
        "x-enum-label-path": "$.pipelines[*].label",
        "x-enum-depends-on": ["objectType"],
    }


def _contact_id_prop():
    return {
        "type": "string",
        "description": "HubSpot contact ID from a prior list_contacts or search_contacts result.",
        "x-enum-from": "hubspot.list_contacts",
        "x-enum-value-path": "$.contacts[*].id",
        "x-enum-label-path": "$.contacts[*].id",
    }


def _company_id_prop():
    return {
        "type": "string",
        "description": "HubSpot company ID from a prior list_companies or search_companies result.",
        "x-enum-from": "hubspot.list_companies",
        "x-enum-value-path": "$.companies[*].id",
        "x-enum-label-path": "$.companies[*].id",
    }


def _deal_id_prop():
    return {
        "type": "string",
        "description": "HubSpot deal ID from a prior list_deals or search_deals result.",
        "x-enum-from": "hubspot.list_deals",
        "x-enum-value-path": "$.deals[*].id",
        "x-enum-label-path": "$.deals[*].id",
    }


def _ticket_id_prop():
    return {
        "type": "string",
        "description": "HubSpot ticket ID from a prior list_tickets or search_tickets result.",
        "x-enum-from": "hubspot.list_tickets",
        "x-enum-value-path": "$.tickets[*].id",
        "x-enum-label-path": "$.tickets[*].id",
    }


def _thread_id_prop():
    return {
        "type": "string",
        "description": "Conversations Inbox thread ID from a prior list_conversations result.",
        "x-enum-from": "hubspot.list_conversations",
        "x-enum-value-path": "$.threads[*].id",
        "x-enum-label-path": "$.threads[*].id",
    }


_ENGAGEMENT_TYPES = [
    "calls",
    "emails",
    "notes",
    "meetings",
    "tasks",
    "communications",
    "postal_mail",
]

_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
    "description": "Maximum number of items per page (HubSpot caps at 100)",
}

_AFTER_PROP = {
    "type": "string",
    "description": "Pagination cursor from a prior response's next_after (paging.next.after)",
}

_PROPERTIES_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Property names to include on returned objects (portal-defined).",
}

_ASSOCIATIONS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Object types whose associations to include (e.g. companies, deals, tickets)",
}

_ARCHIVED_PROP = {
    "type": "boolean",
    "description": "If true, return only archived records",
}

_PROPERTIES_OBJECT_PROP = {
    "type": "object",
    "description": (
        "Map of {property_name: value}. Standard and portal-defined custom "
        "properties are accepted."
    ),
}

_ASSOCIATIONS_ARRAY_PROP = {
    "type": "array",
    "description": "Optional associations to attach on creation (HubSpot association shape)",
    "items": {"type": "object"},
}

_FILTER_GROUPS_PROP = {
    "type": "array",
    "description": (
        "Filter groups of {filters: [{propertyName, operator, value}]}; groups OR, "
        "filters AND."
    ),
    "items": {"type": "object"},
}

_SORTS_PROP = {
    "type": "array",
    "description": "List of sort directives ({propertyName, direction})",
    "items": {"type": "object"},
}


_ALL_CAP_IDS = [
    "hubspot.list_contacts",
    "hubspot.get_contact",
    "hubspot.create_contact",
    "hubspot.update_contact",
    "hubspot.delete_contact",
    "hubspot.search_contacts",
    "hubspot.list_companies",
    "hubspot.get_company",
    "hubspot.create_company",
    "hubspot.update_company",
    "hubspot.delete_company",
    "hubspot.search_companies",
    "hubspot.list_deals",
    "hubspot.get_deal",
    "hubspot.create_deal",
    "hubspot.update_deal",
    "hubspot.delete_deal",
    "hubspot.search_deals",
    "hubspot.list_pipelines",
    "hubspot.list_tickets",
    "hubspot.get_ticket",
    "hubspot.create_ticket",
    "hubspot.update_ticket",
    "hubspot.delete_ticket",
    "hubspot.search_tickets",
    "hubspot.list_owners",
    "hubspot.list_object_properties",
    "hubspot.list_engagements",
    "hubspot.create_engagement",
    "hubspot.list_conversations",
    "hubspot.get_conversation",
    "hubspot.list_conversation_messages",
]


_SCOPE_OPTIONS = [
    {
        "scope": "crm.objects.contacts.read",
        "label": "Read contacts, engagements, associations, and CRM limits",
        "capabilities": [
            "hubspot.list_contacts",
            "hubspot.get_contact",
            "hubspot.search_contacts",
            "hubspot.list_engagements",
        ],
        "default": True,
    },
    {
        "scope": "crm.objects.contacts.write",
        "label": "Create and modify contacts, engagements, and associations",
        "capabilities": [
            "hubspot.create_contact",
            "hubspot.update_contact",
            "hubspot.delete_contact",
            "hubspot.create_engagement",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.companies.read",
        "label": "Read companies",
        "capabilities": [
            "hubspot.list_companies",
            "hubspot.get_company",
            "hubspot.search_companies",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.companies.write",
        "label": "Create and modify companies",
        "capabilities": [
            "hubspot.create_company",
            "hubspot.update_company",
            "hubspot.delete_company",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.deals.read",
        "label": "Read deals and deal and ticket pipelines",
        "capabilities": [
            "hubspot.list_deals",
            "hubspot.get_deal",
            "hubspot.search_deals",
            "hubspot.list_pipelines",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.deals.write",
        "label": "Create and modify deals",
        "capabilities": [
            "hubspot.create_deal",
            "hubspot.update_deal",
            "hubspot.delete_deal",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.tickets.read",
        "label": "Read tickets",
        "capabilities": [
            "hubspot.list_tickets",
            "hubspot.get_ticket",
            "hubspot.search_tickets",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.tickets.write",
        "label": "Create, update, and archive tickets",
        "capabilities": [
            "hubspot.create_ticket",
            "hubspot.update_ticket",
            "hubspot.delete_ticket",
        ],
        "default": False,
    },
    {
        "scope": "crm.objects.owners.read",
        "label": "Read owners",
        "capabilities": ["hubspot.list_owners"],
        "default": False,
    },
    {
        "scope": "crm.schemas.contacts.read",
        "label": "Read CRM property definitions for any object type",
        "capabilities": ["hubspot.list_object_properties"],
        "default": False,
    },
    {
        "scope": "conversations.read",
        "label": "Read Conversations Inbox",
        "capabilities": [
            "hubspot.list_conversations",
            "hubspot.get_conversation",
            "hubspot.list_conversation_messages",
        ],
        "default": False,
    },
]


def _list_schema():
    return {
        "type": "object",
        "properties": {
            "limit": _LIMIT_PROP,
            "after": _AFTER_PROP,
            "properties": _PROPERTIES_PROP,
            "associations": _ASSOCIATIONS_PROP,
            "archived": _ARCHIVED_PROP,
        },
    }


def _search_schema():
    return {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Free-text search across default searchable properties",
            },
            "filterGroups": _FILTER_GROUPS_PROP,
            "sorts": _SORTS_PROP,
            "properties": _PROPERTIES_PROP,
            "limit": _LIMIT_PROP,
            "after": _AFTER_PROP,
        },
    }


CAPABILITIES = [
    # ---- Contacts ---------------------------------------------------------
    {
        "capability_id": "hubspot.list_contacts",
        "provider": "hubspot",
        "description": "List contacts in the HubSpot CRM",
        "parameter_schema": _list_schema(),
        "required_scopes": ["crm.objects.contacts.read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "hubspot.get_contact",
        "provider": "hubspot",
        "description": "Get a contact by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_id_prop(),
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            "required": ["contact_id"],
        },
        "required_scopes": ["crm.objects.contacts.read"],
    },
    {
        "capability_id": "hubspot.create_contact",
        "provider": "hubspot",
        "description": "Create a new contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "properties": _PROPERTIES_OBJECT_PROP,
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            "required": ["properties"],
        },
        "required_scopes": ["crm.objects.contacts.write"],
    },
    {
        "capability_id": "hubspot.update_contact",
        "provider": "hubspot",
        "description": "Update properties on an existing contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_id_prop(),
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            "required": ["contact_id", "properties"],
        },
        "required_scopes": ["crm.objects.contacts.write"],
    },
    {
        "capability_id": "hubspot.delete_contact",
        "provider": "hubspot",
        "description": "Archive (soft-delete) a contact; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _contact_id_prop(),
            },
            "required": ["contact_id"],
        },
        "required_scopes": ["crm.objects.contacts.write"],
        "destructive": True,
    },
    {
        "capability_id": "hubspot.search_contacts",
        "provider": "hubspot",
        "description": "Search contacts using filter groups, sorts, and text query",
        "parameter_schema": _search_schema(),
        "required_scopes": ["crm.objects.contacts.read"],
    },
    # ---- Companies --------------------------------------------------------
    {
        "capability_id": "hubspot.list_companies",
        "provider": "hubspot",
        "description": "List companies in the HubSpot CRM",
        "parameter_schema": _list_schema(),
        "required_scopes": ["crm.objects.companies.read"],
    },
    {
        "capability_id": "hubspot.get_company",
        "provider": "hubspot",
        "description": "Get a company by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_id": _company_id_prop(),
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            "required": ["company_id"],
        },
        "required_scopes": ["crm.objects.companies.read"],
    },
    {
        "capability_id": "hubspot.create_company",
        "provider": "hubspot",
        "description": "Create a new company",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "properties": _PROPERTIES_OBJECT_PROP,
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            "required": ["properties"],
        },
        "required_scopes": ["crm.objects.companies.write"],
    },
    {
        "capability_id": "hubspot.update_company",
        "provider": "hubspot",
        "description": "Update properties on an existing company",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_id": _company_id_prop(),
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            "required": ["company_id", "properties"],
        },
        "required_scopes": ["crm.objects.companies.write"],
    },
    {
        "capability_id": "hubspot.delete_company",
        "provider": "hubspot",
        "description": "Archive (soft-delete) a company; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "company_id": _company_id_prop(),
            },
            "required": ["company_id"],
        },
        "required_scopes": ["crm.objects.companies.write"],
        "destructive": True,
    },
    {
        "capability_id": "hubspot.search_companies",
        "provider": "hubspot",
        "description": "Search companies using filter groups, sorts, and text query",
        "parameter_schema": _search_schema(),
        "required_scopes": ["crm.objects.companies.read"],
    },
    # ---- Deals ------------------------------------------------------------
    {
        "capability_id": "hubspot.list_deals",
        "provider": "hubspot",
        "description": "List deals in the HubSpot CRM",
        "parameter_schema": _list_schema(),
        "required_scopes": ["crm.objects.deals.read"],
    },
    {
        "capability_id": "hubspot.get_deal",
        "provider": "hubspot",
        "description": "Get a deal by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deal_id": _deal_id_prop(),
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            "required": ["deal_id"],
        },
        "required_scopes": ["crm.objects.deals.read"],
    },
    {
        "capability_id": "hubspot.create_deal",
        "provider": "hubspot",
        "description": "Create a new deal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "properties": {
                    "type": "object",
                    "description": (
                        "Map of {property_name: value}, e.g. dealname, pipeline, "
                        "dealstage, amount, closedate."
                    ),
                },
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            "required": ["properties"],
        },
        "required_scopes": ["crm.objects.deals.write"],
    },
    {
        "capability_id": "hubspot.update_deal",
        "provider": "hubspot",
        "description": "Update properties on an existing deal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deal_id": _deal_id_prop(),
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            "required": ["deal_id", "properties"],
        },
        "required_scopes": ["crm.objects.deals.write"],
    },
    {
        "capability_id": "hubspot.delete_deal",
        "provider": "hubspot",
        "description": "Archive (soft-delete) a deal; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "deal_id": _deal_id_prop(),
            },
            "required": ["deal_id"],
        },
        "required_scopes": ["crm.objects.deals.write"],
        "destructive": True,
    },
    {
        "capability_id": "hubspot.search_deals",
        "provider": "hubspot",
        "description": "Search deals using filter groups, sorts, and text query",
        "parameter_schema": _search_schema(),
        "required_scopes": ["crm.objects.deals.read"],
    },
    {
        "capability_id": "hubspot.list_pipelines",
        "provider": "hubspot",
        "description": "List pipelines for an object type (deals or tickets)",
        "parameter_schema": {
            "type": "object",
            "properties": {"objectType": _pipeline_object_type_prop()},
            "required": ["objectType"],
        },
        "required_scopes": ["crm.objects.deals.read"],
    },
    # ---- Tickets ----------------------------------------------------------
    {
        "capability_id": "hubspot.list_tickets",
        "provider": "hubspot",
        "description": "List tickets in the HubSpot CRM",
        "parameter_schema": _list_schema(),
        "required_scopes": ["crm.objects.tickets.read"],
    },
    {
        "capability_id": "hubspot.get_ticket",
        "provider": "hubspot",
        "description": "Get a ticket by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id_prop(),
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            "required": ["ticket_id"],
        },
        "required_scopes": ["crm.objects.tickets.read"],
    },
    {
        "capability_id": "hubspot.create_ticket",
        "provider": "hubspot",
        "description": "Create a new ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "properties": {
                    "type": "object",
                    "description": (
                        "Map of {property_name: value}, e.g. subject, content, "
                        "hs_pipeline, hs_pipeline_stage."
                    ),
                },
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            "required": ["properties"],
        },
        "required_scopes": ["crm.objects.tickets.write"],
    },
    {
        "capability_id": "hubspot.update_ticket",
        "provider": "hubspot",
        "description": "Update properties on an existing ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id_prop(),
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            "required": ["ticket_id", "properties"],
        },
        "required_scopes": ["crm.objects.tickets.write"],
    },
    {
        "capability_id": "hubspot.delete_ticket",
        "provider": "hubspot",
        "description": "Archive (soft-delete) a ticket; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id_prop(),
            },
            "required": ["ticket_id"],
        },
        "required_scopes": ["crm.objects.tickets.write"],
        "destructive": True,
    },
    {
        "capability_id": "hubspot.search_tickets",
        "provider": "hubspot",
        "description": "Search tickets using filter groups, sorts, and text query",
        "parameter_schema": _search_schema(),
        "required_scopes": ["crm.objects.tickets.read"],
    },
    # ---- Owners ----------------------------------------------------------
    {
        "capability_id": "hubspot.list_owners",
        "provider": "hubspot",
        "description": "List owners (resolver source for hubspot_owner_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "Filter owners by email",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
                "archived": _ARCHIVED_PROP,
            },
        },
        "required_scopes": ["crm.objects.owners.read"],
    },
    # ---- Property metadata -----------------------------------------------
    {
        "capability_id": "hubspot.list_object_properties",
        "provider": "hubspot",
        "description": "List property definitions for an object type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "object_type": {
                    "type": "string",
                    "description": (
                        "Object type to inspect (contacts, companies, deals, "
                        "tickets, or any portal-defined custom object)."
                    ),
                },
                "archived": _ARCHIVED_PROP,
            },
            "required": ["object_type"],
        },
        "required_scopes": ["crm.schemas.contacts.read"],
    },
    # ---- Engagements -----------------------------------------------------
    {
        "capability_id": "hubspot.list_engagements",
        "provider": "hubspot",
        "description": "List engagements of a given type (calls, emails, notes, meetings, tasks)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "engagement_type": {
                    "type": "string",
                    "enum": _ENGAGEMENT_TYPES,
                    "description": "Engagement object type to list",
                },
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            "required": ["engagement_type"],
        },
        "required_scopes": ["crm.objects.contacts.read"],
    },
    {
        "capability_id": "hubspot.create_engagement",
        "provider": "hubspot",
        "description": "Create an engagement (note, call, task, meeting, or email)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "engagement_type": {
                    "type": "string",
                    "enum": _ENGAGEMENT_TYPES,
                    "description": "Engagement object type to create",
                },
                "properties": _PROPERTIES_OBJECT_PROP,
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            "required": ["engagement_type", "properties"],
        },
        "required_scopes": ["crm.objects.contacts.write"],
    },
    # ---- Conversations Inbox ---------------------------------------------
    {
        "capability_id": "hubspot.list_conversations",
        "provider": "hubspot",
        "description": "List Conversations Inbox threads",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
                "sort": {
                    "type": "string",
                    "description": "Sort field (e.g. latestMessageTimestamp)",
                },
                "inbox_id": {
                    "type": "string",
                    "description": "Inbox ID from a prior list_inboxes result.",
                    "x-enum-from": "hubspot.list_inboxes",
                    "x-enum-value-path": "$.inboxes[*].id",
                    "x-enum-label-path": "$.inboxes[*].name",
                },
                "status": {
                    "type": "string",
                    "enum": ["OPEN", "CLOSED"],
                    "description": "Only return threads with this status.",
                },
                "assigned_to": {
                    "type": "string",
                    "description": "Actor ID of the assignee, from get_actor or a thread.",
                },
                "associated_contact_id": {
                    **_contact_id_prop(),
                    "description": "Only threads linked to this contact, from list_contacts.",
                },
                "associated_ticket_id": {
                    **_ticket_id_prop(),
                    "description": "Only threads linked to this ticket, from list_tickets.",
                },
                "latest_message_after": {
                    "type": "string",
                    "description": "ISO 8601 time; only threads with a newer latest message.",
                },
            },
        },
        "required_scopes": ["conversations.read"],
    },
    {
        "capability_id": "hubspot.get_conversation",
        "provider": "hubspot",
        "description": "Get a Conversations Inbox thread by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop()},
            "required": ["thread_id"],
        },
        "required_scopes": ["conversations.read"],
    },
    {
        "capability_id": "hubspot.list_conversation_messages",
        "provider": "hubspot",
        "description": "List messages on a Conversations Inbox thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _thread_id_prop(),
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
                "sort": {
                    "type": "string",
                    "description": "Sort field, e.g. createdAt or -createdAt for newest first.",
                },
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["conversations.read"],
    },
]


# ---- Shared builders for extended capabilities ------------------------------

_BUILTIN_COUNT = len(CAPABILITIES)


def _cap(cap_id, description, properties, required, scope, destructive=False):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": cap_id,
        "provider": "hubspot",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _record_id_prop(list_cap, result_key, label):
    return {
        "type": "string",
        "description": f"HubSpot {label} ID from a prior {list_cap[8:]} or search result.",
        "x-enum-from": list_cap,
        "x-enum-value-path": f"$.{result_key}[*].id",
        "x-enum-label-path": f"$.{result_key}[*].id",
    }


def _ids_prop(label):
    return {
        "type": "array",
        "items": {"type": "string"},
        "maxItems": 100,
        "description": f"Up to 100 {label} IDs from prior list or search results.",
    }


def _plural(label):
    if label.endswith("y"):
        return label[:-1] + "ies"
    return label + ("es" if label.endswith("x") else "s")


def _a(label):
    return ("an " if label[0] in "aeiou" else "a ") + label


def _object_family(noun, singular, label, read_scope, write_scope=None):
    list_cap = f"hubspot.list_{noun}"
    id_field = f"{singular}_id"
    id_prop = _record_id_prop(list_cap, noun, label)
    caps = [
        _cap(
            list_cap,
            f"List {_plural(label)} in the HubSpot CRM",
            {
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            None,
            read_scope,
        ),
        _cap(
            f"hubspot.get_{singular}",
            f"Get {_a(label)} by ID",
            {
                id_field: id_prop,
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            [id_field],
            read_scope,
        ),
        _cap(
            f"hubspot.search_{noun}",
            f"Search {_plural(label)} using filter groups, sorts, and text query",
            _search_schema()["properties"],
            None,
            read_scope,
        ),
    ]
    if write_scope:
        caps += [
            _cap(
                f"hubspot.create_{singular}",
                f"Create a new {label}",
                {
                    "properties": _PROPERTIES_OBJECT_PROP,
                    "associations": _ASSOCIATIONS_ARRAY_PROP,
                },
                ["properties"],
                write_scope,
                destructive=True,
            ),
            _cap(
                f"hubspot.update_{singular}",
                f"Update properties on an existing {label}",
                {id_field: id_prop, "properties": _PROPERTIES_OBJECT_PROP},
                [id_field, "properties"],
                write_scope,
                destructive=True,
            ),
            _cap(
                f"hubspot.delete_{singular}",
                f"Archive (soft-delete) {_a(label)}",
                {id_field: id_prop},
                [id_field],
                write_scope,
                destructive=True,
            ),
        ]
    return caps


def _batch_family(noun, label, read_scope, write_scope):
    inputs_desc = {
        "create": "Up to 100 objects of {properties, associations} to create.",
        "update": "Up to 100 objects of {id, properties}; id comes from list or search.",
        "upsert": "Up to 100 objects of {id, properties}; id is the id_property value.",
    }

    def _inputs_prop(kind):
        return {
            "type": "array",
            "items": {"type": "object"},
            "maxItems": 100,
            "description": inputs_desc[kind],
        }

    id_property = {
        "type": "string",
        "description": "Unique property used as the record ID, e.g. email for contacts.",
    }
    return [
        _cap(
            f"hubspot.batch_read_{noun}",
            f"Read up to 100 {_plural(label)} by ID in one call",
            {
                "ids": _ids_prop(label),
                "properties": _PROPERTIES_PROP,
                "properties_with_history": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Property names to return with their value history.",
                },
                "id_property": id_property,
            },
            ["ids"],
            read_scope,
        ),
        _cap(
            f"hubspot.batch_create_{noun}",
            f"Create up to 100 {_plural(label)} in one call",
            {"inputs": _inputs_prop("create")},
            ["inputs"],
            write_scope,
            destructive=True,
        ),
        _cap(
            f"hubspot.batch_update_{noun}",
            f"Update up to 100 {_plural(label)} in one call",
            {"inputs": _inputs_prop("update"), "id_property": id_property},
            ["inputs"],
            write_scope,
            destructive=True,
        ),
        _cap(
            f"hubspot.batch_upsert_{noun}",
            f"Create or update up to 100 {_plural(label)} keyed by a unique property",
            {"inputs": _inputs_prop("upsert"), "id_property": id_property},
            ["inputs", "id_property"],
            write_scope,
            destructive=True,
        ),
        _cap(
            f"hubspot.batch_archive_{noun}",
            f"Archive up to 100 {_plural(label)} in one call",
            {"ids": _ids_prop(label)},
            ["ids"],
            write_scope,
            destructive=True,
        ),
    ]


def _merge_cap(noun, singular, label, write_scope):
    id_prop = _record_id_prop(f"hubspot.list_{noun}", noun, label)
    return _cap(
        f"hubspot.merge_{noun}",
        f"Merge two {_plural(label)} into one; the merged record is archived",
        {
            "primary_id": {
                **id_prop,
                "description": f"ID of the {label} to keep, from list or search.",
            },
            "merge_id": {
                **id_prop,
                "description": f"ID of the {label} merged into the primary one.",
            },
        },
        ["primary_id", "merge_id"],
        write_scope,
        destructive=True,
    )


_ENGAGEMENT_TYPE_PROP = {
    "type": "string",
    "enum": _ENGAGEMENT_TYPES,
    "description": "Engagement object type, e.g. notes or calls.",
}

_ENGAGEMENT_ID_PROP = {
    "type": "string",
    "description": "Engagement ID from a prior list_engagements or search_engagements result.",
    "x-enum-from": "hubspot.list_engagements",
    "x-enum-from-args": {"engagement_type": "$param:engagement_type"},
    "x-enum-value-path": "$.engagements[*].id",
    "x-enum-label-path": "$.engagements[*].id",
    "x-enum-depends-on": ["engagement_type"],
}

_CUSTOM_OBJECT_TYPE_PROP = {
    "type": "string",
    "description": "Custom object type ID (e.g. 2-123456) from list_schemas.",
    "x-enum-from": "hubspot.list_schemas",
    "x-enum-value-path": "$.schemas[*].objectTypeId",
    "x-enum-label-path": "$.schemas[*].name",
}

_CUSTOM_RECORD_ID_PROP = {
    "type": "string",
    "description": "Custom object record ID from a prior list_custom_records result.",
    "x-enum-from": "hubspot.list_custom_records",
    "x-enum-from-args": {"object_type": "$param:object_type"},
    "x-enum-value-path": "$.records[*].id",
    "x-enum-label-path": "$.records[*].id",
    "x-enum-depends-on": ["object_type"],
}

_OBJECT_TYPE_PROP = {
    "type": "string",
    "description": "CRM object type: contacts, companies, deals, tickets, or a custom type ID.",
}


# ---- Account and token -------------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_account_details",
            "Get the connected HubSpot account's portal ID, time zone, and currency",
            {},
            None,
            "oauth",
        ),
        _cap(
            "hubspot.get_token_info",
            "Show the hub, user, and scopes behind the connected OAuth token",
            {},
            None,
            "oauth",
        ),
        _cap(
            "hubspot.get_private_app_api_usage",
            "Get today's API call usage for private apps in the account",
            {},
            None,
            "oauth",
        ),
        _cap(
            "hubspot.get_owner",
            "Get an owner by ID",
            {
                "owner_id": {
                    "type": "string",
                    "description": "Owner ID from a prior list_owners result.",
                    "x-enum-from": "hubspot.list_owners",
                    "x-enum-value-path": "$.owners[*].id",
                    "x-enum-label-path": "$.owners[*].email",
                },
                "id_property": {
                    "type": "string",
                    "enum": ["id", "userId"],
                    "description": "Whether owner_id is an owner ID (default) or a user ID.",
                },
                "archived": _ARCHIVED_PROP,
            },
            ["owner_id"],
            "crm.objects.owners.read",
        ),
    ]
)


# ---- Engagements -------------------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_engagement",
            "Get an engagement (call, email, note, meeting, task) by ID",
            {
                "engagement_type": _ENGAGEMENT_TYPE_PROP,
                "engagement_id": _ENGAGEMENT_ID_PROP,
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            ["engagement_type", "engagement_id"],
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.update_engagement",
            "Update properties on an existing engagement",
            {
                "engagement_type": _ENGAGEMENT_TYPE_PROP,
                "engagement_id": _ENGAGEMENT_ID_PROP,
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            ["engagement_type", "engagement_id", "properties"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_engagement",
            "Archive (soft-delete) an engagement",
            {
                "engagement_type": _ENGAGEMENT_TYPE_PROP,
                "engagement_id": _ENGAGEMENT_ID_PROP,
            },
            ["engagement_type", "engagement_id"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.search_engagements",
            "Search engagements of one type using filter groups, sorts, and text",
            {
                "engagement_type": _ENGAGEMENT_TYPE_PROP,
                **_search_schema()["properties"],
            },
            ["engagement_type"],
            "crm.objects.contacts.read",
        ),
    ]
)


# ---- Batch, merge, and GDPR for core objects --------------------------------

CAPABILITIES.extend(
    [
        *_batch_family(
            "contacts",
            "contact",
            "crm.objects.contacts.read",
            "crm.objects.contacts.write",
        ),
        *_batch_family(
            "companies",
            "company",
            "crm.objects.companies.read",
            "crm.objects.companies.write",
        ),
        *_batch_family(
            "deals", "deal", "crm.objects.deals.read", "crm.objects.deals.write"
        ),
        *_batch_family(
            "tickets",
            "ticket",
            "crm.objects.tickets.read",
            "crm.objects.tickets.write",
        ),
        _merge_cap("contacts", "contact", "contact", "crm.objects.contacts.write"),
        _merge_cap("companies", "company", "company", "crm.objects.companies.write"),
        _merge_cap("deals", "deal", "deal", "crm.objects.deals.write"),
        _merge_cap("tickets", "ticket", "ticket", "crm.objects.tickets.write"),
        _cap(
            "hubspot.gdpr_delete_contact",
            "Permanently delete a contact and its data under GDPR; cannot be undone",
            {
                "contact_id": _contact_id_prop(),
                "id_property": {
                    "type": "string",
                    "enum": ["email"],
                    "description": "Set to email when contact_id holds an email address.",
                },
            },
            ["contact_id"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
    ]
)


# ---- Commerce, sales, and service objects -----------------------------------

CAPABILITIES.extend(
    [
        *_object_family("products", "product", "product", "e-commerce", "e-commerce"),
        *_object_family(
            "line_items", "line_item", "line item", "e-commerce", "e-commerce"
        ),
        *_object_family(
            "quotes",
            "quote",
            "quote",
            "crm.objects.quotes.read",
            "crm.objects.quotes.write",
        ),
        *_object_family(
            "leads", "lead", "lead", "crm.objects.leads.read", "crm.objects.leads.write"
        ),
        *_object_family(
            "invoices",
            "invoice",
            "invoice",
            "crm.objects.invoices.read",
            "crm.objects.invoices.write",
        ),
        *_object_family(
            "orders",
            "order",
            "order",
            "crm.objects.orders.read",
            "crm.objects.orders.write",
        ),
        *_object_family(
            "carts", "cart", "cart", "crm.objects.carts.read", "crm.objects.carts.write"
        ),
        *_object_family("goals", "goal", "goal", "crm.objects.goals.read"),
        *_object_family(
            "feedback_submissions",
            "feedback_submission",
            "feedback submission",
            "crm.objects.feedback_submissions.read",
        ),
    ]
)


# ---- Custom object records ---------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_custom_records",
            "List records of a custom object type",
            {"object_type": _CUSTOM_OBJECT_TYPE_PROP, **_list_schema()["properties"]},
            ["object_type"],
            "crm.objects.custom.read",
        ),
        _cap(
            "hubspot.get_custom_record",
            "Get a custom object record by ID",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "record_id": _CUSTOM_RECORD_ID_PROP,
                "properties": _PROPERTIES_PROP,
                "associations": _ASSOCIATIONS_PROP,
                "archived": _ARCHIVED_PROP,
            },
            ["object_type", "record_id"],
            "crm.objects.custom.read",
        ),
        _cap(
            "hubspot.search_custom_records",
            "Search records of a custom object type",
            {"object_type": _CUSTOM_OBJECT_TYPE_PROP, **_search_schema()["properties"]},
            ["object_type"],
            "crm.objects.custom.read",
        ),
        _cap(
            "hubspot.create_custom_record",
            "Create a custom object record",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "properties": _PROPERTIES_OBJECT_PROP,
                "associations": _ASSOCIATIONS_ARRAY_PROP,
            },
            ["object_type", "properties"],
            "crm.objects.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_custom_record",
            "Update properties on a custom object record",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "record_id": _CUSTOM_RECORD_ID_PROP,
                "properties": _PROPERTIES_OBJECT_PROP,
            },
            ["object_type", "record_id", "properties"],
            "crm.objects.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_custom_record",
            "Archive (soft-delete) a custom object record",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "record_id": _CUSTOM_RECORD_ID_PROP,
            },
            ["object_type", "record_id"],
            "crm.objects.custom.write",
            destructive=True,
        ),
    ]
)


# ---- Associations v4 ---------------------------------------------------------

_FROM_TYPE_PROP = {
    **_OBJECT_TYPE_PROP,
    "description": "Source object type: contacts, companies, deals, tickets, or a custom type ID.",
}
_TO_TYPE_PROP = {
    **_OBJECT_TYPE_PROP,
    "description": "Target object type: contacts, companies, deals, tickets, or a custom type ID.",
}
_FROM_ID_PROP = {
    "type": "string",
    "description": "Source record ID from a prior list, get, or search result.",
}
_TO_ID_PROP = {
    "type": "string",
    "description": "Target record ID from a prior list, get, or search result.",
}
_ASSOC_TYPES_PROP = {
    "type": "array",
    "description": "Association types as {associationCategory, associationTypeId} from labels.",
    "items": {
        "type": "object",
        "properties": {
            "associationCategory": {
                "type": "string",
                "enum": ["HUBSPOT_DEFINED", "USER_DEFINED", "INTEGRATOR_DEFINED"],
                "description": "Label category from list_association_labels.",
            },
            "associationTypeId": {
                "type": "integer",
                "description": "Label typeId from list_association_labels.",
            },
        },
        "required": ["associationCategory", "associationTypeId"],
    },
}
_ASSOC_TYPE_ID_PROP = {
    "type": "integer",
    "description": "Association label typeId from list_association_labels.",
    "x-enum-from": "hubspot.list_association_labels",
    "x-enum-from-args": {
        "from_object_type": "$param:from_object_type",
        "to_object_type": "$param:to_object_type",
    },
    "x-enum-value-path": "$.labels[*].typeId",
    "x-enum-label-path": "$.labels[*].label",
    "x-enum-depends-on": ["from_object_type", "to_object_type"],
}


def _pairs_prop(with_types):
    item_props = {"from_id": _FROM_ID_PROP, "to_id": _TO_ID_PROP}
    required = ["from_id", "to_id"]
    if with_types:
        item_props["types"] = _ASSOC_TYPES_PROP
        required.append("types")
    return {
        "type": "array",
        "description": "Record pairs as {from_id, to_id} from prior list or search results.",
        "items": {"type": "object", "properties": item_props, "required": required},
    }


_PAIR = {"from_object_type": _FROM_TYPE_PROP, "to_object_type": _TO_TYPE_PROP}
_RECORD_PAIR = {
    "from_object_type": _FROM_TYPE_PROP,
    "from_object_id": _FROM_ID_PROP,
    "to_object_type": _TO_TYPE_PROP,
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_associations",
            "List a record's associations to another object type, with labels",
            {
                **_RECORD_PAIR,
                "limit": {
                    **_LIMIT_PROP,
                    "maximum": 500,
                    "default": 100,
                    "description": "Maximum associations per page (HubSpot caps at 500).",
                },
                "after": _AFTER_PROP,
            },
            ["from_object_type", "from_object_id", "to_object_type"],
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.create_association",
            "Associate two records with one or more labels",
            {**_RECORD_PAIR, "to_object_id": _TO_ID_PROP, "types": _ASSOC_TYPES_PROP},
            [
                "from_object_type",
                "from_object_id",
                "to_object_type",
                "to_object_id",
                "types",
            ],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.create_default_association",
            "Associate two records with HubSpot's default unlabeled association",
            {**_RECORD_PAIR, "to_object_id": _TO_ID_PROP},
            ["from_object_type", "from_object_id", "to_object_type", "to_object_id"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_association",
            "Remove every association between two records",
            {**_RECORD_PAIR, "to_object_id": _TO_ID_PROP},
            ["from_object_type", "from_object_id", "to_object_type", "to_object_id"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_read_associations",
            "Read associations for many source records at once",
            {
                **_PAIR,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 1000,
                    "description": "Up to 1000 source record IDs from list or search results.",
                },
            },
            ["from_object_type", "to_object_type", "ids"],
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.batch_create_associations",
            "Create or relabel associations for many record pairs",
            {**_PAIR, "pairs": _pairs_prop(with_types=True)},
            ["from_object_type", "to_object_type", "pairs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_create_default_associations",
            "Create default unlabeled associations for many record pairs",
            {**_PAIR, "pairs": _pairs_prop(with_types=False)},
            ["from_object_type", "to_object_type", "pairs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_archive_associations",
            "Remove all associations for many record pairs",
            {**_PAIR, "pairs": _pairs_prop(with_types=False)},
            ["from_object_type", "to_object_type", "pairs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_archive_association_labels",
            "Remove specific labels from associations, keeping the link",
            {**_PAIR, "pairs": _pairs_prop(with_types=True)},
            ["from_object_type", "to_object_type", "pairs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_association_labels",
            "List association labels defined between two object types",
            dict(_PAIR),
            ["from_object_type", "to_object_type"],
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.create_association_label",
            "Define a new association label between two object types",
            {
                **_PAIR,
                "label": {
                    "type": "string",
                    "description": "Display label, e.g. Manager.",
                },
                "name": {
                    "type": "string",
                    "description": "Internal name, lowercase with underscores.",
                },
                "inverse_label": {
                    "type": "string",
                    "description": "Label shown from the other side for paired labels.",
                },
            },
            ["from_object_type", "to_object_type", "label", "name"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_association_label",
            "Rename an association label",
            {
                **_PAIR,
                "association_type_id": _ASSOC_TYPE_ID_PROP,
                "label": {"type": "string", "description": "New display label."},
                "inverse_label": {
                    "type": "string",
                    "description": "New inverse label for paired labels.",
                },
            },
            ["from_object_type", "to_object_type", "association_type_id", "label"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_association_label",
            "Delete an association label definition",
            {**_PAIR, "association_type_id": _ASSOC_TYPE_ID_PROP},
            ["from_object_type", "to_object_type", "association_type_id"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
    ]
)


# ---- Properties and property groups ------------------------------------------

_PROP_OBJECT_TYPE = {
    "type": "string",
    "description": "Object type that owns the property, e.g. contacts, deals, or a custom type ID.",
}
_PROPERTY_NAME_PROP = {
    "type": "string",
    "description": "Internal property name from list_object_properties.",
    "x-enum-from": "hubspot.list_object_properties",
    "x-enum-from-args": {"object_type": "$param:object_type"},
    "x-enum-value-path": "$.properties[*].name",
    "x-enum-label-path": "$.properties[*].label",
    "x-enum-depends-on": ["object_type"],
}
_GROUP_NAME_PROP = {
    "type": "string",
    "description": "Property group name from list_property_groups.",
    "x-enum-from": "hubspot.list_property_groups",
    "x-enum-from-args": {"object_type": "$param:object_type"},
    "x-enum-value-path": "$.groups[*].name",
    "x-enum-label-path": "$.groups[*].label",
    "x-enum-depends-on": ["object_type"],
}
_PROPERTY_FIELDS = {
    "label": {"type": "string", "description": "Display label shown in HubSpot."},
    "type": {
        "type": "string",
        "enum": ["string", "number", "date", "datetime", "enumeration", "bool"],
        "description": "Stored data type of the property.",
    },
    "field_type": {
        "type": "string",
        "enum": [
            "text",
            "textarea",
            "number",
            "date",
            "select",
            "radio",
            "checkbox",
            "booleancheckbox",
            "phonenumber",
            "html",
            "file",
            "calculation_equation",
        ],
        "description": "How the property is edited in forms and the UI.",
    },
    "group_name": {
        **_GROUP_NAME_PROP,
        "description": "Group to place the property in.",
    },
    "description": {
        "type": "string",
        "description": "Help text shown with the property.",
    },
    "options": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Options for enumeration types as {label, value, displayOrder}.",
    },
    "display_order": {
        "type": "integer",
        "description": "Position within its group; lower shows first.",
    },
    "hidden": {
        "type": "boolean",
        "description": "Hide the property in the HubSpot UI.",
    },
    "form_field": {"type": "boolean", "description": "Allow the property on forms."},
    "calculation_formula": {
        "type": "string",
        "description": "Formula for calculation_equation properties.",
    },
    "external_options": {
        "type": "boolean",
        "description": "Load options from owners or other records when true.",
    },
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_property",
            "Get one property definition for an object type",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "property_name": _PROPERTY_NAME_PROP,
                "archived": _ARCHIVED_PROP,
            },
            ["object_type", "property_name"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.create_property",
            "Create a custom property on an object type",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "name": {
                    "type": "string",
                    "description": "Internal name, lowercase with underscores.",
                },
                **_PROPERTY_FIELDS,
                "has_unique_value": {
                    "type": "boolean",
                    "description": "Require every record to have a distinct value.",
                },
            },
            ["object_type", "name", "label", "type", "field_type", "group_name"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_property",
            "Update a property definition",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "property_name": _PROPERTY_NAME_PROP,
                **_PROPERTY_FIELDS,
            },
            ["object_type", "property_name"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_property",
            "Archive a custom property definition",
            {"object_type": _PROP_OBJECT_TYPE, "property_name": _PROPERTY_NAME_PROP},
            ["object_type", "property_name"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_property_groups",
            "List property groups for an object type",
            {"object_type": _PROP_OBJECT_TYPE},
            ["object_type"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.get_property_group",
            "Get a property group by name",
            {"object_type": _PROP_OBJECT_TYPE, "group_name": _GROUP_NAME_PROP},
            ["object_type", "group_name"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.create_property_group",
            "Create a property group on an object type",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "name": {
                    "type": "string",
                    "description": "Internal group name, lowercase with underscores.",
                },
                "label": {
                    "type": "string",
                    "description": "Display label for the group.",
                },
                "display_order": {
                    "type": "integer",
                    "description": "Position among groups; lower shows first.",
                },
            },
            ["object_type", "name", "label"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_property_group",
            "Rename or reorder a property group",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "group_name": _GROUP_NAME_PROP,
                "label": {"type": "string", "description": "New display label."},
                "display_order": {
                    "type": "integer",
                    "description": "New position among groups.",
                },
            },
            ["object_type", "group_name"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_property_group",
            "Archive a property group",
            {"object_type": _PROP_OBJECT_TYPE, "group_name": _GROUP_NAME_PROP},
            ["object_type", "group_name"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
    ]
)


# ---- Pipelines and stages ----------------------------------------------------

_PIPELINE_OWNER_PROP = {
    "type": "string",
    "enum": ["deals", "tickets"],
    "description": "Object type that owns the pipeline: deals or tickets.",
}
_STAGE_ID_PROP = {
    "type": "string",
    "description": "Pipeline stage ID from list_pipeline_stages.",
    "x-enum-from": "hubspot.list_pipeline_stages",
    "x-enum-from-args": {
        "objectType": "$param:objectType",
        "pipeline_id": "$param:pipeline_id",
    },
    "x-enum-value-path": "$.stages[*].id",
    "x-enum-label-path": "$.stages[*].label",
    "x-enum-depends-on": ["objectType", "pipeline_id"],
}
_STAGE_METADATA_PROP = {
    "type": "object",
    "description": "Stage metadata: probability (0.0 to 1.0) for deals, ticketState for tickets.",
}
_PIPELINE_REF = {"objectType": _PIPELINE_OWNER_PROP, "pipeline_id": _pipeline_id_prop()}
_DEAL_PIPELINE_PROP = {
    "type": "string",
    "enum": ["deals"],
    "description": "Object type that owns the pipeline; only deal pipelines can be changed.",
}
_DEAL_PIPELINE_REF = {
    "objectType": _DEAL_PIPELINE_PROP,
    "pipeline_id": _pipeline_id_prop(),
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_pipeline",
            "Get a pipeline with its stages",
            dict(_PIPELINE_REF),
            ["objectType", "pipeline_id"],
            "crm.objects.deals.read",
        ),
        _cap(
            "hubspot.create_pipeline",
            "Create a pipeline with its stages",
            {
                "objectType": _DEAL_PIPELINE_PROP,
                "label": {
                    "type": "string",
                    "description": "Display name of the pipeline.",
                },
                "display_order": {
                    "type": "integer",
                    "description": "Position among pipelines; lower shows first.",
                },
                "stages": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Stages as {label, display_order, metadata} in board order.",
                },
            },
            ["objectType", "label", "stages"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_pipeline",
            "Rename, reorder, or archive a pipeline",
            {
                **_DEAL_PIPELINE_REF,
                "label": {"type": "string", "description": "New display name."},
                "display_order": {"type": "integer", "description": "New position."},
                "archived": {
                    "type": "boolean",
                    "description": "Set false to restore an archived pipeline.",
                },
            },
            ["objectType", "pipeline_id"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_pipeline",
            "Delete a deal pipeline; refused by default while records use it",
            {
                **_DEAL_PIPELINE_REF,
                "validate_references": {
                    "type": "boolean",
                    "default": True,
                    "description": "Refuse to delete when records still use the pipeline.",
                },
            },
            ["objectType", "pipeline_id"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_pipeline_audit",
            "List the change history of a pipeline",
            dict(_PIPELINE_REF),
            ["objectType", "pipeline_id"],
            "crm.objects.deals.read",
        ),
        _cap(
            "hubspot.list_pipeline_stages",
            "List the stages of a deal or ticket pipeline",
            dict(_PIPELINE_REF),
            ["objectType", "pipeline_id"],
            "crm.objects.deals.read",
        ),
        _cap(
            "hubspot.get_pipeline_stage",
            "Get one pipeline stage with its label, display order, and metadata",
            {**_PIPELINE_REF, "stage_id": _STAGE_ID_PROP},
            ["objectType", "pipeline_id", "stage_id"],
            "crm.objects.deals.read",
        ),
        _cap(
            "hubspot.create_pipeline_stage",
            "Add a stage to a pipeline",
            {
                **_DEAL_PIPELINE_REF,
                "label": {
                    "type": "string",
                    "description": "Display name of the stage.",
                },
                "display_order": {
                    "type": "integer",
                    "description": "Position in the pipeline; lower shows first.",
                },
                "metadata": _STAGE_METADATA_PROP,
            },
            ["objectType", "pipeline_id", "label"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_pipeline_stage",
            "Rename, reorder, or archive a pipeline stage",
            {
                **_DEAL_PIPELINE_REF,
                "stage_id": _STAGE_ID_PROP,
                "label": {"type": "string", "description": "New display name."},
                "display_order": {"type": "integer", "description": "New position."},
                "metadata": _STAGE_METADATA_PROP,
                "archived": {
                    "type": "boolean",
                    "description": "Set false to restore an archived stage.",
                },
            },
            ["objectType", "pipeline_id", "stage_id"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_pipeline_stage",
            "Delete a stage from a deal pipeline",
            {**_DEAL_PIPELINE_REF, "stage_id": _STAGE_ID_PROP},
            ["objectType", "pipeline_id", "stage_id"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
    ]
)


# ---- Custom object schemas ---------------------------------------------------

_SCHEMA_FIELDS = {
    "labels": {
        "type": "object",
        "description": "Display labels as {singular, plural}.",
    },
    "description": {"type": "string", "description": "Description of the object."},
    "primary_display_property": {
        "type": "string",
        "description": "Property shown as the record name.",
    },
    "secondary_display_properties": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Properties shown under the record name.",
    },
    "searchable_properties": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Properties indexed for search.",
    },
    "required_properties": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Properties every new record must set.",
    },
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_schemas",
            "List custom object schemas defined in the account",
            {"archived": _ARCHIVED_PROP},
            None,
            "crm.schemas.custom.read",
        ),
        _cap(
            "hubspot.get_schema",
            "Get a custom object schema",
            {"object_type": _CUSTOM_OBJECT_TYPE_PROP},
            ["object_type"],
            "crm.schemas.custom.read",
        ),
        _cap(
            "hubspot.create_schema",
            "Define a new custom object type",
            {
                "name": {
                    "type": "string",
                    "description": "Internal object name, letters, digits, and underscores.",
                },
                **_SCHEMA_FIELDS,
                "properties": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Property definitions as {name, label, type, fieldType}.",
                },
                "associated_objects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Object types to allow associations with, e.g. CONTACT.",
                },
            },
            ["name", "labels", "properties", "required_properties"],
            "crm.schemas.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_schema",
            "Update a custom object schema's labels and display settings",
            {"object_type": _CUSTOM_OBJECT_TYPE_PROP, **_SCHEMA_FIELDS},
            ["object_type"],
            "crm.schemas.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_schema",
            "Delete a custom object schema that has no records",
            {"object_type": _CUSTOM_OBJECT_TYPE_PROP},
            ["object_type"],
            "crm.schemas.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.create_schema_association",
            "Allow a custom object to associate with another object type",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "from_object_type_id": {
                    "type": "string",
                    "description": "Source object type ID, usually the custom object's ID.",
                },
                "to_object_type_id": {
                    "type": "string",
                    "description": "Target object type ID, e.g. 0-1 for contacts.",
                },
                "name": {
                    "type": "string",
                    "description": "Optional internal name for the association.",
                },
            },
            ["object_type", "from_object_type_id", "to_object_type_id"],
            "crm.schemas.custom.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_schema_association",
            "Remove an association definition from a custom object schema",
            {
                "object_type": _CUSTOM_OBJECT_TYPE_PROP,
                "association_id": {
                    "type": "string",
                    "description": "Association ID from the schema's associations list.",
                },
            },
            ["object_type", "association_id"],
            "crm.schemas.custom.write",
            destructive=True,
        ),
    ]
)


# ---- Lists (segments) --------------------------------------------------------

_LIST_ID_PROP = {
    "type": "string",
    "description": "List ID from a prior search_lists result.",
    "x-enum-from": "hubspot.search_lists",
    "x-enum-value-path": "$.lists[*].listId",
    "x-enum-label-path": "$.lists[*].name",
}
_OBJECT_TYPE_ID_PROP = {
    "type": "string",
    "description": "Object type ID: 0-1 contacts, 0-2 companies, 0-3 deals, 0-5 tickets.",
}
_FOLDER_ID_PROP = {
    "type": "string",
    "pattern": "^[0-9]+$",
    "description": "List folder ID from list_list_folders; 0 is the root folder.",
}
_INCLUDE_FILTERS_PROP = {
    "type": "boolean",
    "description": "Include the list's filter definition in the response.",
}
_RECORD_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Record IDs to add or remove, from prior list or search results.",
}
_FILTER_BRANCH_PROP = {
    "type": "object",
    "description": "HubSpot list filterBranch tree that defines a DYNAMIC list.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.search_lists",
            "Search lists (segments) by name, ID, or processing type",
            {
                "query": {
                    "type": "string",
                    "description": "Text to match in list names.",
                },
                "list_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these list IDs.",
                },
                "processing_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["MANUAL", "DYNAMIC", "SNAPSHOT"],
                    },
                    "description": "Only return lists with these processing types.",
                },
                "additional_properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra list properties to return, e.g. hs_list_size.",
                },
                "limit": {
                    **_LIMIT_PROP,
                    "maximum": 500,
                    "description": "Maximum lists per page (HubSpot caps at 500).",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset from a prior response's next_offset.",
                },
            },
            None,
            "crm.lists.read",
        ),
        _cap(
            "hubspot.get_list",
            "Get a list by ID",
            {"list_id": _LIST_ID_PROP, "include_filters": _INCLUDE_FILTERS_PROP},
            ["list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.get_list_by_name",
            "Get a list by its exact name",
            {
                "object_type_id": _OBJECT_TYPE_ID_PROP,
                "list_name": {"type": "string", "description": "Exact list name."},
                "include_filters": _INCLUDE_FILTERS_PROP,
            },
            ["object_type_id", "list_name"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.create_list",
            "Create a manual, dynamic, or snapshot list",
            {
                "name": {"type": "string", "description": "Unique list name."},
                "object_type_id": _OBJECT_TYPE_ID_PROP,
                "processing_type": {
                    "type": "string",
                    "enum": ["MANUAL", "DYNAMIC", "SNAPSHOT"],
                    "description": "MANUAL for hand-picked, DYNAMIC for filter-driven lists.",
                },
                "filter_branch": _FILTER_BRANCH_PROP,
                "folder_id": _FOLDER_ID_PROP,
            },
            ["name", "object_type_id", "processing_type"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_list_name",
            "Rename a list",
            {
                "list_id": _LIST_ID_PROP,
                "name": {"type": "string", "description": "New name."},
            },
            ["list_id", "name"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_list_filters",
            "Replace the filters of a dynamic list",
            {"list_id": _LIST_ID_PROP, "filter_branch": _FILTER_BRANCH_PROP},
            ["list_id", "filter_branch"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_list",
            "Delete a list; it can be restored for 90 days",
            {"list_id": _LIST_ID_PROP},
            ["list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.restore_list",
            "Restore a deleted list",
            {
                "list_id": {
                    "type": "string",
                    "description": "ID of a list deleted in the last 90 days.",
                }
            },
            ["list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_list_memberships",
            "List the record IDs in a list",
            {
                "list_id": _LIST_ID_PROP,
                "limit": {
                    **_LIMIT_PROP,
                    "maximum": 250,
                    "default": 100,
                    "description": "Maximum records per page (HubSpot caps at 250).",
                },
                "after": _AFTER_PROP,
            },
            ["list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.add_list_members",
            "Add records to a manual or snapshot list",
            {"list_id": _LIST_ID_PROP, "record_ids": _RECORD_IDS_PROP},
            ["list_id", "record_ids"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.remove_list_members",
            "Remove records from a manual or snapshot list",
            {"list_id": _LIST_ID_PROP, "record_ids": _RECORD_IDS_PROP},
            ["list_id", "record_ids"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.remove_all_list_members",
            "Remove every record from a manual or snapshot list",
            {"list_id": _LIST_ID_PROP},
            ["list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.add_list_members_from_list",
            "Copy all records from one list into another",
            {
                "list_id": _LIST_ID_PROP,
                "source_list_id": {
                    **_LIST_ID_PROP,
                    "description": "List to copy records from, from search_lists.",
                },
            },
            ["list_id", "source_list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_record_list_memberships",
            "List the lists a record belongs to",
            {
                "object_type_id": _OBJECT_TYPE_ID_PROP,
                "record_id": {
                    "type": "string",
                    "description": "Record ID from a prior list or search result.",
                },
            },
            ["object_type_id", "record_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.list_list_folders",
            "Get a list folder with its child folders and lists",
            {"folder_id": _FOLDER_ID_PROP},
            None,
            "crm.lists.read",
        ),
        _cap(
            "hubspot.create_list_folder",
            "Create a folder for organizing lists",
            {
                "name": {"type": "string", "description": "Folder name."},
                "parent_folder_id": {
                    **_FOLDER_ID_PROP,
                    "description": "Parent folder ID from list_list_folders; omit for root.",
                },
            },
            ["name"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.rename_list_folder",
            "Change the display name of a list folder",
            {
                "folder_id": _FOLDER_ID_PROP,
                "name": {"type": "string", "description": "New name."},
            },
            ["folder_id", "name"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.move_list_folder",
            "Move a list folder under another folder",
            {
                "folder_id": _FOLDER_ID_PROP,
                "new_parent_folder_id": {
                    **_FOLDER_ID_PROP,
                    "description": "Destination folder ID from list_list_folders.",
                },
            },
            ["folder_id", "new_parent_folder_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.move_list",
            "Move a list into a folder",
            {
                "list_id": _LIST_ID_PROP,
                "new_folder_id": {
                    **_FOLDER_ID_PROP,
                    "description": "Destination folder ID from list_list_folders.",
                },
            },
            ["list_id", "new_folder_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_list_folder",
            "Delete an empty list folder",
            {"folder_id": _FOLDER_ID_PROP},
            ["folder_id"],
            "crm.lists.write",
            destructive=True,
        ),
    ]
)


# ---- Imports and exports -----------------------------------------------------

_IMPORT_ID_PROP = {
    "type": "string",
    "description": "Import ID from a prior list_imports result.",
    "x-enum-from": "hubspot.list_imports",
    "x-enum-value-path": "$.imports[*].id",
    "x-enum-label-path": "$.imports[*].importName",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_imports",
            "List recent CRM imports and their state",
            {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
            None,
            "crm.import",
        ),
        _cap(
            "hubspot.get_import",
            "Get the state and counts of a CRM import",
            {"import_id": _IMPORT_ID_PROP},
            ["import_id"],
            "crm.import",
        ),
        _cap(
            "hubspot.cancel_import",
            "Cancel a running CRM import",
            {"import_id": _IMPORT_ID_PROP},
            ["import_id"],
            "crm.import",
            destructive=True,
        ),
        _cap(
            "hubspot.list_import_errors",
            "List row errors from a CRM import",
            {"import_id": _IMPORT_ID_PROP, "limit": _LIMIT_PROP, "after": _AFTER_PROP},
            ["import_id"],
            "crm.import",
        ),
        _cap(
            "hubspot.start_export",
            "Start an async export of CRM records to a downloadable file",
            {
                "export_type": {
                    "type": "string",
                    "enum": ["VIEW", "LIST"],
                    "description": "VIEW exports filtered records; LIST exports a list's members.",
                },
                "export_name": {
                    "type": "string",
                    "description": "Name of the export file.",
                },
                "format": {
                    "type": "string",
                    "enum": ["CSV", "XLSX", "XLS"],
                    "default": "CSV",
                    "description": "File format of the export.",
                },
                "language": {
                    "type": "string",
                    "default": "EN",
                    "description": "Language code for headers, e.g. EN or DE.",
                },
                "object_type": {
                    "type": "string",
                    "description": "Object type ID to export, e.g. 0-1 for contacts.",
                },
                "object_properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Property names to include as columns.",
                },
                "list_id": {
                    **_LIST_ID_PROP,
                    "description": "List to export when export_type is LIST.",
                },
                "associated_object_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Associated object types whose IDs to include.",
                },
                "filter_groups": {
                    **_FILTER_GROUPS_PROP,
                    "description": "Search filter groups that limit a VIEW export.",
                },
            },
            ["export_type", "export_name", "object_type", "object_properties"],
            "crm.export",
            destructive=True,
        ),
        _cap(
            "hubspot.get_export_status",
            "Check an export task and get its download link when done",
            {
                "task_id": {
                    "type": "string",
                    "description": "Export task ID from the start_export result.",
                }
            },
            ["task_id"],
            "crm.export",
        ),
    ]
)


# ---- Conversations Inbox (extended) ------------------------------------------

_MESSAGE_ID_PROP = {
    "type": "string",
    "description": "Message ID from a prior list_conversation_messages result.",
    "x-enum-from": "hubspot.list_conversation_messages",
    "x-enum-from-args": {"thread_id": "$param:thread_id"},
    "x-enum-value-path": "$.messages[*].id",
    "x-enum-label-path": "$.messages[*].id",
    "x-enum-depends-on": ["thread_id"],
}
_INBOX_ID_PROP = {
    "type": "string",
    "description": "Inbox ID from a prior list_inboxes result.",
    "x-enum-from": "hubspot.list_inboxes",
    "x-enum-value-path": "$.inboxes[*].id",
    "x-enum-label-path": "$.inboxes[*].name",
}
_CHANNEL_ID_PROP = {
    "type": "string",
    "description": "Channel ID from a prior list_channels result.",
    "x-enum-from": "hubspot.list_channels",
    "x-enum-value-path": "$.channels[*].id",
    "x-enum-label-path": "$.channels[*].name",
}
_CHANNEL_ACCOUNT_ID_PROP = {
    "type": "string",
    "description": "Channel account ID from a prior list_channel_accounts result.",
    "x-enum-from": "hubspot.list_channel_accounts",
    "x-enum-value-path": "$.channel_accounts[*].id",
    "x-enum-label-path": "$.channel_accounts[*].name",
}
_ACTOR_ID_PROP = {
    "type": "string",
    "description": "Actor ID such as A-123 or V-456 from a message's senders or recipients.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.update_conversation",
            "Open, close, or restore a Conversations Inbox thread",
            {
                "thread_id": _thread_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["OPEN", "CLOSED"],
                    "description": "New thread status.",
                },
                "restore": {
                    "type": "boolean",
                    "description": "Set true to restore an archived thread.",
                },
            },
            ["thread_id"],
            "conversations.write",
            destructive=True,
        ),
        _cap(
            "hubspot.archive_conversation",
            "Archive a Conversations Inbox thread",
            {"thread_id": _thread_id_prop()},
            ["thread_id"],
            "conversations.write",
            destructive=True,
        ),
        _cap(
            "hubspot.send_conversation_message",
            "Send a reply or add an internal comment on a Conversations thread",
            {
                "thread_id": _thread_id_prop(),
                "type": {
                    "type": "string",
                    "enum": ["MESSAGE", "COMMENT"],
                    "default": "MESSAGE",
                    "description": "MESSAGE replies to the visitor; COMMENT is internal only.",
                },
                "text": {"type": "string", "description": "Plain-text message body."},
                "rich_text": {
                    "type": "string",
                    "description": "Optional HTML message body.",
                },
                "subject": {
                    "type": "string",
                    "description": "Subject line for email channels.",
                },
                "sender_actor_id": {
                    **_ACTOR_ID_PROP,
                    "description": "Sending agent actor ID (A-<userId>); required for MESSAGE.",
                },
                "channel_id": {
                    **_CHANNEL_ID_PROP,
                    "description": "Channel to reply on, from the thread's originalChannelId.",
                },
                "channel_account_id": {
                    **_CHANNEL_ACCOUNT_ID_PROP,
                    "description": "Channel account from the thread's originalChannelAccountId.",
                },
                "recipients": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Recipients as {actorId, deliveryIdentifiers} from prior messages.",
                },
            },
            ["thread_id", "text"],
            "conversations.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_conversation_message",
            "Get one message from a Conversations thread",
            {"thread_id": _thread_id_prop(), "message_id": _MESSAGE_ID_PROP},
            ["thread_id", "message_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.get_message_original_content",
            "Get the full original content of a long or truncated message",
            {"thread_id": _thread_id_prop(), "message_id": _MESSAGE_ID_PROP},
            ["thread_id", "message_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.list_inboxes",
            "List Conversations inboxes",
            {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
            None,
            "conversations.read",
        ),
        _cap(
            "hubspot.get_inbox",
            "Get a Conversations inbox",
            {"inbox_id": _INBOX_ID_PROP},
            ["inbox_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.list_channels",
            "List Conversations channel types such as email, chat, and forms",
            {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
            None,
            "conversations.read",
        ),
        _cap(
            "hubspot.get_channel",
            "Get a Conversations channel",
            {"channel_id": _CHANNEL_ID_PROP},
            ["channel_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.list_channel_accounts",
            "List connected channel accounts such as a shared inbox address",
            {
                "channel_id": _CHANNEL_ID_PROP,
                "inbox_id": _INBOX_ID_PROP,
                "limit": _LIMIT_PROP,
                "after": _AFTER_PROP,
            },
            None,
            "conversations.read",
        ),
        _cap(
            "hubspot.get_channel_account",
            "Get a connected channel account",
            {"channel_account_id": _CHANNEL_ACCOUNT_ID_PROP},
            ["channel_account_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.get_actor",
            "Get the person or bot behind a Conversations actor ID",
            {"actor_id": _ACTOR_ID_PROP},
            ["actor_id"],
            "conversations.read",
        ),
        _cap(
            "hubspot.batch_get_actors",
            "Get up to 100 Conversations actors at once",
            {
                "actor_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Actor IDs from messages' senders or recipients.",
                }
            },
            ["actor_ids"],
            "conversations.read",
        ),
    ]
)


# ---- Users, roles, teams, business units ------------------------------------

_USER_ID_PROP = {
    "type": "string",
    "description": "User ID from a prior list_users result, or an email with id_property.",
    "x-enum-from": "hubspot.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}
_USER_ID_PROPERTY_PROP = {
    "type": "string",
    "enum": ["USER_ID", "EMAIL"],
    "description": "Whether user_id holds a user ID (default) or an email address.",
}
_USER_FIELDS = {
    "first_name": {"type": "string", "description": "User's first name."},
    "last_name": {"type": "string", "description": "User's last name."},
    "role_id": {
        "type": "string",
        "description": "Permission role ID from list_roles.",
        "x-enum-from": "hubspot.list_roles",
        "x-enum-value-path": "$.roles[*].id",
        "x-enum-label-path": "$.roles[*].name",
    },
    "primary_team_id": {
        "type": "string",
        "description": "Main team ID from list_teams.",
        "x-enum-from": "hubspot.list_teams",
        "x-enum-value-path": "$.teams[*].id",
        "x-enum-label-path": "$.teams[*].name",
    },
    "secondary_team_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Additional team IDs from list_teams.",
    },
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_users",
            "List users in the HubSpot account",
            {"limit": _LIMIT_PROP, "after": _AFTER_PROP},
            None,
            "settings.users.read",
        ),
        _cap(
            "hubspot.get_user",
            "Get a user by ID or email",
            {"user_id": _USER_ID_PROP, "id_property": _USER_ID_PROPERTY_PROP},
            ["user_id"],
            "settings.users.read",
        ),
        _cap(
            "hubspot.create_user",
            "Add a user to the HubSpot account",
            {
                "email": {
                    "type": "string",
                    "description": "Email address of the new user.",
                },
                **_USER_FIELDS,
                "send_welcome_email": {
                    "type": "boolean",
                    "description": "Email the user an invitation to log in.",
                },
            },
            ["email"],
            "settings.users.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_user",
            "Change a user's name, role, or teams",
            {
                "user_id": _USER_ID_PROP,
                "id_property": _USER_ID_PROPERTY_PROP,
                **_USER_FIELDS,
            },
            ["user_id"],
            "settings.users.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_user",
            "Remove a user from the HubSpot account",
            {"user_id": _USER_ID_PROP, "id_property": _USER_ID_PROPERTY_PROP},
            ["user_id"],
            "settings.users.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_roles",
            "List permission roles available in the account",
            {},
            None,
            "settings.users.read",
        ),
        _cap(
            "hubspot.list_teams",
            "List teams in the account",
            {},
            None,
            "settings.users.teams.read",
        ),
        _cap(
            "hubspot.list_business_units",
            "List the business units (brands) a user can access",
            {
                "user_id": {
                    **_USER_ID_PROP,
                    "description": "User ID from a prior list_users result.",
                },
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Business unit properties to return, e.g. logoMetadata.",
                },
            },
            ["user_id"],
            "business_units_view.read",
        ),
    ]
)


# ---- Marketing: forms, emails, campaigns, subscriptions ----------------------

_FORM_ID_PROP = {
    "type": "string",
    "description": "Form ID from a prior list_forms result.",
    "x-enum-from": "hubspot.list_forms",
    "x-enum-value-path": "$.forms[*].id",
    "x-enum-label-path": "$.forms[*].name",
}
_MARKETING_EMAIL_ID_PROP = {
    "type": "string",
    "description": "Marketing email ID from a prior list_marketing_emails result.",
    "x-enum-from": "hubspot.list_marketing_emails",
    "x-enum-value-path": "$.emails[*].id",
    "x-enum-label-path": "$.emails[*].name",
}
_CAMPAIGN_ID_PROP = {
    "type": "string",
    "description": "Campaign ID from a prior list_campaigns result.",
    "x-enum-from": "hubspot.list_campaigns",
    "x-enum-value-path": "$.campaigns[*].id",
    "x-enum-label-path": "$.campaigns[*].id",
}
_SUBSCRIPTION_ID_PROP = {
    "type": "string",
    "description": "Subscription type ID from list_subscription_types.",
    "x-enum-from": "hubspot.list_subscription_types",
    "x-enum-value-path": "$.subscription_types[*].id",
    "x-enum-label-path": "$.subscription_types[*].name",
}
_EMAIL_ADDRESS_PROP = {
    "type": "string",
    "description": "Contact email address, e.g. from a contact's email property.",
}
_LEGAL_BASIS_PROPS = {
    "legal_basis": {
        "type": "string",
        "enum": [
            "LEGITIMATE_INTEREST_PQL",
            "LEGITIMATE_INTEREST_CLIENT",
            "PERFORMANCE_OF_CONTRACT",
            "CONSENT_WITH_NOTICE",
            "NON_GDPR",
            "PROCESS_AND_STORE",
            "LEGITIMATE_INTEREST_OTHER",
        ],
        "description": "GDPR legal basis for the change; needed when GDPR is on.",
    },
    "legal_basis_explanation": {
        "type": "string",
        "description": "Short note explaining the legal basis.",
    },
}
_PAGE_PROPS = {"limit": _LIMIT_PROP, "after": _AFTER_PROP}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_forms",
            "List marketing forms",
            {
                **_PAGE_PROPS,
                "archived": _ARCHIVED_PROP,
                "form_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Form types to include, e.g. hubspot or captured.",
                },
            },
            None,
            "forms",
        ),
        _cap(
            "hubspot.get_form",
            "Get a marketing form definition by ID",
            {"form_id": _FORM_ID_PROP},
            ["form_id"],
            "forms",
        ),
        _cap(
            "hubspot.create_form",
            "Create a marketing form",
            {
                "form": {
                    "type": "object",
                    "description": "Form definition with name, formType, fieldGroups, and configuration.",
                }
            },
            ["form"],
            "forms",
            destructive=True,
        ),
        _cap(
            "hubspot.update_form",
            "Change fields on a marketing form",
            {
                "form_id": _FORM_ID_PROP,
                "changes": {
                    "type": "object",
                    "description": "Form fields to change, e.g. name or fieldGroups.",
                },
            },
            ["form_id", "changes"],
            "forms",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_form",
            "Archive a marketing form",
            {"form_id": _FORM_ID_PROP},
            ["form_id"],
            "forms",
            destructive=True,
        ),
        _cap(
            "hubspot.list_form_submissions",
            "List submissions received by a form",
            {
                "form_id": _FORM_ID_PROP,
                "limit": {
                    **_LIMIT_PROP,
                    "maximum": 50,
                    "description": "Maximum submissions per page (HubSpot caps at 50).",
                },
                "after": _AFTER_PROP,
            },
            ["form_id"],
            "forms",
        ),
        _cap(
            "hubspot.list_marketing_emails",
            "List marketing emails, filtered by type or published state",
            {
                **_PAGE_PROPS,
                "archived": _ARCHIVED_PROP,
                "include_stats": {
                    "type": "boolean",
                    "description": "Include send and engagement statistics.",
                },
                "type": {
                    "type": "string",
                    "description": "Only emails of this type, e.g. BATCH_EMAIL.",
                },
                "is_published": {
                    "type": "boolean",
                    "description": "Only published (true) or draft (false) emails.",
                },
            },
            None,
            "content",
        ),
        _cap(
            "hubspot.get_marketing_email",
            "Get a marketing email by ID",
            {
                "email_id": _MARKETING_EMAIL_ID_PROP,
                "include_stats": {
                    "type": "boolean",
                    "description": "Include send and engagement statistics.",
                },
            },
            ["email_id"],
            "content",
        ),
        _cap(
            "hubspot.create_marketing_email",
            "Create a draft marketing email",
            {
                "email": {
                    "type": "object",
                    "description": "Email definition with name, subject, content, and from.",
                }
            },
            ["email"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.update_marketing_email",
            "Change fields on a draft marketing email",
            {
                "email_id": _MARKETING_EMAIL_ID_PROP,
                "changes": {
                    "type": "object",
                    "description": "Email fields to change, e.g. subject or content.",
                },
            },
            ["email_id", "changes"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.clone_marketing_email",
            "Copy a marketing email into a new draft",
            {
                "email_id": _MARKETING_EMAIL_ID_PROP,
                "clone_name": {
                    "type": "string",
                    "description": "Name for the new copy.",
                },
            },
            ["email_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_marketing_email",
            "Delete a marketing email; it moves to archived emails",
            {"email_id": _MARKETING_EMAIL_ID_PROP},
            ["email_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.send_transactional_email",
            "Send a single transactional email to one recipient; cannot be recalled",
            {
                "email_id": {
                    "type": "integer",
                    "description": "Transactional email ID from list_marketing_emails.",
                },
                "to": _EMAIL_ADDRESS_PROP,
                "send_id": {
                    "type": "string",
                    "description": "Unique key for this send; HubSpot sends once per key.",
                },
                "from": {
                    "type": "string",
                    "description": "Sender address; defaults to the email's configured sender.",
                },
                "reply_to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Reply-to addresses.",
                },
                "cc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "CC addresses.",
                },
                "bcc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "BCC addresses.",
                },
                "contact_properties": {
                    "type": "object",
                    "description": "Contact property values to set on the recipient.",
                },
                "custom_properties": {
                    "type": "object",
                    "description": "Values for custom tokens used in the email template.",
                },
            },
            ["email_id", "to", "send_id"],
            "transactional-email",
            destructive=True,
        ),
        _cap(
            "hubspot.list_campaigns",
            "List marketing campaigns",
            {
                **_PAGE_PROPS,
                "name": {
                    "type": "string",
                    "description": "Only campaigns whose name contains this text.",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort field, e.g. hs_name or -createdAt.",
                },
                "properties": _PROPERTIES_PROP,
            },
            None,
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.get_campaign",
            "Get a marketing campaign by ID",
            {"campaign_id": _CAMPAIGN_ID_PROP, "properties": _PROPERTIES_PROP},
            ["campaign_id"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.create_campaign",
            "Create a marketing campaign",
            {
                "properties": {
                    "type": "object",
                    "description": "Campaign properties; hs_name is required.",
                }
            },
            ["properties"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_campaign",
            "Update properties on a marketing campaign",
            {"campaign_id": _CAMPAIGN_ID_PROP, "properties": _PROPERTIES_OBJECT_PROP},
            ["campaign_id", "properties"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_campaign",
            "Delete a marketing campaign",
            {"campaign_id": _CAMPAIGN_ID_PROP},
            ["campaign_id"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_subscription_types",
            "List email subscription types defined in the account",
            {},
            None,
            "communication_preferences.read",
        ),
        _cap(
            "hubspot.get_subscription_status",
            "Get every subscription status for an email address",
            {"email": _EMAIL_ADDRESS_PROP},
            ["email"],
            "communication_preferences.read",
        ),
        _cap(
            "hubspot.subscribe_contact",
            "Subscribe an email address to a subscription type",
            {
                "email": _EMAIL_ADDRESS_PROP,
                "subscription_id": _SUBSCRIPTION_ID_PROP,
                **_LEGAL_BASIS_PROPS,
            },
            ["email", "subscription_id"],
            "communication_preferences.write",
            destructive=True,
        ),
        _cap(
            "hubspot.unsubscribe_contact",
            "Unsubscribe an email address from a subscription type",
            {
                "email": _EMAIL_ADDRESS_PROP,
                "subscription_id": _SUBSCRIPTION_ID_PROP,
                **_LEGAL_BASIS_PROPS,
            },
            ["email", "subscription_id"],
            "communication_preferences.write",
            destructive=True,
        ),
    ]
)


# ---- Automation: workflows and sequences -------------------------------------

_WORKFLOW_ID_PROP = {
    "type": "string",
    "description": "Workflow ID from a prior list_workflows result.",
    "x-enum-from": "hubspot.list_workflows",
    "x-enum-value-path": "$.workflows[*].id",
    "x-enum-label-path": "$.workflows[*].name",
}
_SEQ_USER_ID_PROP = {
    "type": "string",
    "description": "HubSpot user ID acting on the sequence, from list_users.",
    "x-enum-from": "hubspot.list_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}
_SEQUENCE_ID_PROP = {
    "type": "string",
    "description": "Sequence ID from a prior list_sequences result.",
    "x-enum-from": "hubspot.list_sequences",
    "x-enum-from-args": {"user_id": "$param:user_id"},
    "x-enum-value-path": "$.sequences[*].id",
    "x-enum-label-path": "$.sequences[*].name",
    "x-enum-depends-on": ["user_id"],
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_workflows",
            "List automation workflows",
            dict(_PAGE_PROPS),
            None,
            "automation",
        ),
        _cap(
            "hubspot.get_workflow",
            "Get an automation workflow with its actions and enrollment rules",
            {"workflow_id": _WORKFLOW_ID_PROP},
            ["workflow_id"],
            "automation",
        ),
        _cap(
            "hubspot.delete_workflow",
            "Delete an automation workflow; cannot be restored through the API",
            {"workflow_id": _WORKFLOW_ID_PROP},
            ["workflow_id"],
            "automation",
            destructive=True,
        ),
        _cap(
            "hubspot.list_sequences",
            "List sales sequences available to a user",
            {
                "user_id": _SEQ_USER_ID_PROP,
                **_PAGE_PROPS,
                "name": {
                    "type": "string",
                    "description": "Only sequences whose name contains this text.",
                },
            },
            ["user_id"],
            "automation.sequences.read",
        ),
        _cap(
            "hubspot.get_sequence",
            "Get a sales sequence with its steps",
            {"user_id": _SEQ_USER_ID_PROP, "sequence_id": _SEQUENCE_ID_PROP},
            ["user_id", "sequence_id"],
            "automation.sequences.read",
        ),
        _cap(
            "hubspot.enroll_in_sequence",
            "Enroll a contact in a sales sequence; starts sending its emails",
            {
                "user_id": _SEQ_USER_ID_PROP,
                "sequence_id": _SEQUENCE_ID_PROP,
                "contact_id": _contact_id_prop(),
                "sender_email": {
                    "type": "string",
                    "description": "Inbox connected to the user that sends the emails.",
                },
                "sender_alias_address": {
                    "type": "string",
                    "description": "Alias of the sender inbox to send from.",
                },
            },
            ["user_id", "sequence_id", "contact_id", "sender_email"],
            "automation.sequences.enrollments.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_sequence_enrollment",
            "Get a contact's current sequence enrollment",
            {"contact_id": _contact_id_prop()},
            ["contact_id"],
            "automation.sequences.read",
        ),
    ]
)


# ---- Files -------------------------------------------------------------------

_FILE_ID_PROP = {
    "type": "string",
    "description": "File ID from a prior search_files result.",
    "x-enum-from": "hubspot.search_files",
    "x-enum-value-path": "$.files[*].id",
    "x-enum-label-path": "$.files[*].name",
}
_FILE_FOLDER_ID_PROP = {
    "type": "string",
    "pattern": "^[0-9]+$",
    "description": "Folder ID from a prior search_file_folders result.",
    "x-enum-from": "hubspot.search_file_folders",
    "x-enum-value-path": "$.folders[*].id",
    "x-enum-label-path": "$.folders[*].name",
}
_PARENT_FOLDERS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Only items inside these folder IDs, from search_file_folders.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.search_files",
            "Search files in the file manager",
            {
                **_PAGE_PROPS,
                "name": {"type": "string", "description": "File name to match."},
                "path": {"type": "string", "description": "Folder path to match."},
                "extension": {
                    "type": "string",
                    "description": "File extension, e.g. pdf.",
                },
                "type": {
                    "type": "string",
                    "description": "File type, e.g. IMG, DOCUMENT, or MOVIE.",
                },
                "parent_folder_ids": _PARENT_FOLDERS_PROP,
                "sort": {
                    "type": "string",
                    "description": "Sort field, e.g. name or -createdAt.",
                },
            },
            None,
            "files.read",
        ),
        _cap(
            "hubspot.get_file",
            "Get file metadata by ID",
            {"file_id": _FILE_ID_PROP},
            ["file_id"],
            "files.read",
        ),
        _cap(
            "hubspot.get_file_signed_url",
            "Get a temporary download URL for a private file",
            {
                "file_id": _FILE_ID_PROP,
                "expiration_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 86400,
                    "description": "Seconds until the URL expires, up to one day.",
                },
                "size": {
                    "type": "string",
                    "enum": ["thumb", "icon", "medium", "preview"],
                    "description": "Thumbnail size for images.",
                },
            },
            ["file_id"],
            "files.read",
        ),
        _cap(
            "hubspot.import_file_from_url",
            "Start importing a file into the file manager from a public URL",
            {
                "url": {
                    "type": "string",
                    "description": "Public https URL HubSpot downloads the file from.",
                },
                "access": {
                    "type": "string",
                    "enum": [
                        "PUBLIC_INDEXABLE",
                        "PUBLIC_NOT_INDEXABLE",
                        "HIDDEN_INDEXABLE",
                        "HIDDEN_NOT_INDEXABLE",
                        "HIDDEN_PRIVATE",
                        "PRIVATE",
                        "HIDDEN_SENSITIVE",
                        "SENSITIVE",
                    ],
                    "default": "PRIVATE",
                    "description": "Who can see the file; defaults to PRIVATE.",
                },
                "name": {"type": "string", "description": "Name to store the file as."},
                "folder_id": _FILE_FOLDER_ID_PROP,
                "folder_path": {
                    "type": "string",
                    "description": "Folder path to store the file in, e.g. /docs.",
                },
                "overwrite": {
                    "type": "boolean",
                    "description": "Replace a file with the same name and folder.",
                },
            },
            ["url"],
            "files.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_file_import_status",
            "Check the status of a URL file import",
            {
                "task_id": {
                    "type": "string",
                    "description": "Task ID returned by import_file_from_url.",
                }
            },
            ["task_id"],
            "files.read",
        ),
        _cap(
            "hubspot.delete_file",
            "Delete a file from the file manager",
            {"file_id": _FILE_ID_PROP},
            ["file_id"],
            "files.delete",
            destructive=True,
        ),
        _cap(
            "hubspot.search_file_folders",
            "Search folders in the file manager",
            {
                **_PAGE_PROPS,
                "name": {"type": "string", "description": "Folder name to match."},
                "path": {"type": "string", "description": "Folder path to match."},
                "parent_folder_ids": _PARENT_FOLDERS_PROP,
            },
            None,
            "files.read",
        ),
        _cap(
            "hubspot.create_file_folder",
            "Create a folder in the file manager",
            {
                "name": {"type": "string", "description": "Folder name."},
                "parent_folder_id": {
                    **_FILE_FOLDER_ID_PROP,
                    "description": "Parent folder ID from search_file_folders.",
                },
            },
            ["name"],
            "files.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_file_folder",
            "Delete a file manager folder and everything in it",
            {"folder_id": _FILE_FOLDER_ID_PROP},
            ["folder_id"],
            "files.delete",
            destructive=True,
        ),
    ]
)


# ---- Meetings scheduler ------------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_meeting_links",
            "List meeting scheduler links",
            {
                **_PAGE_PROPS,
                "name": {
                    "type": "string",
                    "description": "Only links whose name contains this text.",
                },
                "organizer_user_id": {
                    **_SEQ_USER_ID_PROP,
                    "description": "Only links organized by this user, from list_users.",
                },
                "type": {
                    "type": "string",
                    "enum": ["PERSONAL_LINK", "ROUND_ROBIN_CALENDAR", "GROUP_CALENDAR"],
                    "description": "Only links of this kind.",
                },
            },
            None,
            "scheduler.meetings.meeting-link.read",
        ),
    ]
)


# ---- More CRM objects and batch calls for every object family ---------------

_MORE_FAMILIES = [
    ("appointments", "appointment", "appointment", "crm.objects.appointments"),
    ("courses", "course", "course", "crm.objects.courses"),
    ("listings", "listing", "listing", "crm.objects.listings"),
    ("services", "service", "service", "crm.objects.services"),
    ("projects", "project", "project", "crm.objects.projects"),
    ("discounts", "discount", "discount", "crm.objects.line_items"),
    ("fees", "fee", "fee", "crm.objects.line_items"),
    ("taxes", "tax", "tax", "crm.objects.line_items"),
    (
        "commerce_payments",
        "commerce_payment",
        "commerce payment",
        "crm.objects.commercepayments",
    ),
    (
        "commerce_subscriptions",
        "commerce_subscription",
        "commerce subscription",
        "crm.objects.subscriptions",
    ),
    ("crm_users", "crm_user", "CRM user record", "crm.objects.users"),
]

_BATCH_FAMILIES = [
    ("products", "product", "e-commerce", "e-commerce"),
    ("line_items", "line item", "e-commerce", "e-commerce"),
    ("quotes", "quote", "crm.objects.quotes.read", "crm.objects.quotes.write"),
    ("leads", "lead", "crm.objects.leads.read", "crm.objects.leads.write"),
    ("invoices", "invoice", "crm.objects.invoices.read", "crm.objects.invoices.write"),
    ("orders", "order", "crm.objects.orders.read", "crm.objects.orders.write"),
    ("carts", "cart", "crm.objects.carts.read", "crm.objects.carts.write"),
] + [(noun, label, f"{s}.read", f"{s}.write") for noun, _, label, s in _MORE_FAMILIES]

_PARTNER_FAMILIES = [
    (
        "partner_clients",
        "partner_client",
        "partner client",
        "crm.objects.partner-clients",
    ),
    (
        "partner_services",
        "partner_service",
        "partner service",
        "crm.objects.partner-services",
    ),
]


def _partner_family(noun, singular, label, scope):
    read_caps = _object_family(noun, singular, label, f"{scope}.read")
    batch = _batch_family(noun, label, f"{scope}.read", f"{scope}.write")
    id_field = f"{singular}_id"
    update = _cap(
        f"hubspot.update_{singular}",
        f"Update properties on an existing {label}",
        {
            id_field: _record_id_prop(f"hubspot.list_{noun}", noun, label),
            "properties": _PROPERTIES_OBJECT_PROP,
        },
        [id_field, "properties"],
        f"{scope}.write",
        destructive=True,
    )
    return [*read_caps, update, batch[0], batch[2]]


def _with_param(caps, name, prop):
    out = []
    for cap in caps:
        schema = cap["parameter_schema"]
        schema["properties"] = {name: prop, **schema["properties"]}
        schema["required"] = [name, *schema.get("required", [])]
        out.append(cap)
    return out


def _capability_props(cap_id):
    cap = next(c for c in CAPABILITIES if c["capability_id"] == cap_id)
    return dict(cap["parameter_schema"]["properties"])


_ENGAGEMENT_BATCH = _with_param(
    _batch_family(
        "engagements",
        "engagement",
        "crm.objects.contacts.read",
        "crm.objects.contacts.write",
    ),
    "engagement_type",
    _ENGAGEMENT_TYPE_PROP,
)
_CUSTOM_BATCH = _with_param(
    _batch_family(
        "custom_records",
        "custom object record",
        "crm.objects.custom.read",
        "crm.objects.custom.write",
    ),
    "object_type",
    _CUSTOM_OBJECT_TYPE_PROP,
)

CAPABILITIES.extend(
    [
        *[
            cap
            for noun, singular, label, scope in _MORE_FAMILIES
            for cap in _object_family(
                noun, singular, label, f"{scope}.read", f"{scope}.write"
            )
        ],
        *_object_family(
            "payments", "payment", "payment", "crm.objects.commercepayments.read"
        ),
        *[cap for fam in _PARTNER_FAMILIES for cap in _partner_family(*fam)],
        *[
            cap
            for noun, label, read_scope, write_scope in _BATCH_FAMILIES
            for cap in _batch_family(noun, label, read_scope, write_scope)
        ],
        _batch_family(
            "goals", "goal", "crm.objects.goals.read", "crm.objects.goals.write"
        )[0],
        _batch_family(
            "feedback_submissions",
            "feedback submission",
            "crm.objects.feedback_submissions.read",
            "crm.objects.feedback_submissions.read",
        )[0],
        _batch_family(
            "payments",
            "payment",
            "crm.objects.commercepayments.read",
            "crm.objects.commercepayments.read",
        )[0],
        *_ENGAGEMENT_BATCH,
        *_CUSTOM_BATCH,
    ]
)


# ---- Property batches and validation rules -----------------------------------

_PROPERTY_NAMES_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 100,
    "description": "Up to 100 internal property names from list_object_properties.",
}
_OBJECT_TYPE_ID_ANY_PROP = {
    "type": "string",
    "description": "Object type ID, e.g. 0-1 contacts, 0-2 companies, or 2-123 custom.",
}
_RULE_TYPE_PROP = {
    "type": "string",
    "enum": [
        "AFTER_DATETIME_DURATION",
        "AFTER_DURATION",
        "ALPHANUMERIC",
        "BEFORE_DATETIME_DURATION",
        "BEFORE_DURATION",
        "DAYS_OF_WEEK",
        "DECIMAL",
        "DOMAIN",
        "EMAIL",
        "EMAIL_ALLOWED_DOMAINS",
        "EMAIL_BLOCKED_DOMAINS",
        "END_DATE",
        "END_DATETIME",
        "FORMAT",
        "MAX_LENGTH",
        "MAX_NUMBER",
        "MIN_LENGTH",
        "MIN_NUMBER",
        "PHONE_NUMBER_WITH_EXPLICIT_COUNTRY_CODE",
        "REGEX",
        "SPECIAL_CHARACTERS",
        "START_DATE",
        "START_DATETIME",
        "URL",
        "URL_ALLOWED_DOMAINS",
        "URL_BLOCKED_DOMAINS",
        "WHITESPACE",
    ],
    "description": "Validation rule type, e.g. MAX_LENGTH or REGEX.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.batch_read_properties",
            "Read up to 100 property definitions by name in one call",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "names": _PROPERTY_NAMES_PROP,
                "archived": {
                    "type": "boolean",
                    "description": "Read archived properties instead of active ones.",
                },
                "data_sensitivity": {
                    "type": "string",
                    "enum": ["non_sensitive", "sensitive", "highly_sensitive"],
                    "description": "Only properties with this sensitivity level.",
                },
            },
            ["object_type", "names"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.batch_create_properties",
            "Create up to 100 custom properties on an object type in one call",
            {
                "object_type": _PROP_OBJECT_TYPE,
                "inputs": {
                    "type": "array",
                    "items": {"type": "object"},
                    "maxItems": 100,
                    "description": "Objects of {name, label, type, fieldType, groupName} to create.",
                },
            },
            ["object_type", "inputs"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_archive_properties",
            "Archive up to 100 custom properties in one call",
            {"object_type": _PROP_OBJECT_TYPE, "names": _PROPERTY_NAMES_PROP},
            ["object_type", "names"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_property_validations",
            "List validation rules for every property on an object type",
            {"object_type_id": _OBJECT_TYPE_ID_ANY_PROP},
            ["object_type_id"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.get_property_validation",
            "Get the validation rules set on one property",
            {
                "object_type_id": _OBJECT_TYPE_ID_ANY_PROP,
                "property_name": {
                    "type": "string",
                    "description": "Internal property name from list_object_properties.",
                },
                "rule_type": {
                    **_RULE_TYPE_PROP,
                    "description": "Only this rule type; omit for every rule on the property.",
                },
            },
            ["object_type_id", "property_name"],
            "crm.schemas.contacts.read",
        ),
        _cap(
            "hubspot.update_property_validation",
            "Set a validation rule on a property, e.g. a max length or regex",
            {
                "object_type_id": _OBJECT_TYPE_ID_ANY_PROP,
                "property_name": {
                    "type": "string",
                    "description": "Internal property name from list_object_properties.",
                },
                "rule_type": _RULE_TYPE_PROP,
                "rule_arguments": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": 'Rule arguments as strings, e.g. ["50"] for MAX_LENGTH.',
                },
                "should_apply_normalization": {
                    "type": "boolean",
                    "description": "Normalize values (e.g. trim) before validating.",
                },
            },
            ["object_type_id", "property_name", "rule_type", "rule_arguments"],
            "crm.schemas.contacts.write",
            destructive=True,
        ),
    ]
)


# ---- Association limits and CRM limits ---------------------------------------

_ASSOC_LIMIT_INPUTS = {
    "type": "array",
    "maxItems": 100,
    "description": "Limits as {category, type_id, max_to_object_ids} from list_association_labels.",
    "items": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "enum": ["HUBSPOT_DEFINED", "USER_DEFINED", "INTEGRATOR_DEFINED"],
                "description": "Label category from list_association_labels.",
            },
            "type_id": {
                "type": "integer",
                "description": "Label typeId from list_association_labels.",
            },
            "max_to_object_ids": {
                "type": "integer",
                "description": "Most target records one source record may link to.",
            },
        },
        "required": ["category", "type_id", "max_to_object_ids"],
    },
}
_ASSOC_LIMIT_KEYS = {
    **_ASSOC_LIMIT_INPUTS,
    "description": "Limits to remove as {category, type_id} from list_association_limits.",
    "items": {
        "type": "object",
        "properties": {
            k: v
            for k, v in _ASSOC_LIMIT_INPUTS["items"]["properties"].items()
            if k != "max_to_object_ids"
        },
        "required": ["category", "type_id"],
    },
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_association_limits",
            "List association limits for one object pair, or for every pair",
            {
                "from_object_type": {
                    **_FROM_TYPE_PROP,
                    "description": "Source object type; omit with to_object_type for all pairs.",
                },
                "to_object_type": {
                    **_TO_TYPE_PROP,
                    "description": "Target object type; omit with from_object_type for all pairs.",
                },
            },
            None,
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.set_association_limits",
            "Add limits on how many records can be linked per association label",
            {**_PAIR, "inputs": _ASSOC_LIMIT_INPUTS},
            ["from_object_type", "to_object_type", "inputs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_association_limits",
            "Change existing association limits for an object pair",
            {**_PAIR, "inputs": _ASSOC_LIMIT_INPUTS},
            ["from_object_type", "to_object_type", "inputs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_association_limits",
            "Remove association limits for an object pair",
            {**_PAIR, "inputs": _ASSOC_LIMIT_KEYS},
            ["from_object_type", "to_object_type", "inputs"],
            "crm.objects.contacts.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_crm_limits",
            "Get account usage against CRM limits such as records or custom properties",
            {
                "limit_type": {
                    "type": "string",
                    "enum": [
                        "records",
                        "custom_properties",
                        "calculated_properties",
                        "custom_object_types",
                        "pipelines",
                        "association_labels",
                        "association_records",
                    ],
                    "description": "Which limit to read.",
                },
                "from_object_type_id": {
                    "type": "string",
                    "description": "Source object type ID, e.g. 0-1, for association limits.",
                },
                "to_object_type_id": {
                    "type": "string",
                    "description": "Target object type ID, e.g. 0-2, for association limits.",
                },
            },
            ["limit_type"],
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.get_object_library_enablement",
            "Show which standard CRM objects are turned on in the account",
            {
                "object_type_id": {
                    "type": "string",
                    "description": "Object type ID, e.g. 0-421; omit for every object.",
                }
            },
            None,
            "crm.objects.contacts.read",
        ),
    ]
)


# ---- Deal splits, tax rates, and commerce subscription lifecycle -------------

_COMMERCE_SUBSCRIPTION_ID_PROP = _record_id_prop(
    "hubspot.list_commerce_subscriptions",
    "commerce_subscriptions",
    "commerce subscription",
)

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.batch_read_deal_splits",
            "Read the owner revenue splits for up to 100 deals",
            {"deal_ids": _ids_prop("deal")},
            ["deal_ids"],
            "crm.dealsplits.read_write",
        ),
        _cap(
            "hubspot.batch_upsert_deal_splits",
            "Replace the owner revenue splits on up to 100 deals",
            {
                "inputs": {
                    "type": "array",
                    "maxItems": 100,
                    "description": "Objects of {deal_id, splits}; each deal's percentages sum to 1.0.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "deal_id": {
                                "type": "string",
                                "description": "Deal ID from list_deals or search_deals.",
                            },
                            "splits": {
                                "type": "array",
                                "description": "Splits as {owner_id, percentage}; owner_id from list_owners.",
                                "items": {"type": "object"},
                            },
                        },
                        "required": ["deal_id", "splits"],
                    },
                }
            },
            ["inputs"],
            "crm.dealsplits.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_tax_rates",
            "List tax rates configured for quotes",
            {
                **_PAGE_PROPS,
                "active": {
                    "type": "boolean",
                    "description": "Only active (true) or inactive (false) tax rates.",
                },
            },
            None,
            "tax_rates.read",
        ),
        _cap(
            "hubspot.get_tax_rate",
            "Get a tax rate by ID",
            {
                "tax_rate_id": {
                    "type": "string",
                    "description": "Tax rate group ID from a prior list_tax_rates result.",
                    "x-enum-from": "hubspot.list_tax_rates",
                    "x-enum-value-path": "$.tax_rates[*].id",
                    "x-enum-label-path": "$.tax_rates[*].label",
                }
            },
            ["tax_rate_id"],
            "tax_rates.read",
        ),
        _cap(
            "hubspot.cancel_commerce_subscription",
            "Cancel a payments subscription so it stops billing; cannot be undone",
            {"commerce_subscription_id": _COMMERCE_SUBSCRIPTION_ID_PROP},
            ["commerce_subscription_id"],
            "crm.objects.subscriptions.write",
            destructive=True,
        ),
        _cap(
            "hubspot.pause_commerce_subscription",
            "Pause billing on a payments subscription",
            {
                "commerce_subscription_id": _COMMERCE_SUBSCRIPTION_ID_PROP,
                "pause_reason": {
                    "type": "string",
                    "description": "Why billing is paused, shown in HubSpot.",
                },
            },
            ["commerce_subscription_id"],
            "crm.objects.subscriptions.write",
            destructive=True,
        ),
        _cap(
            "hubspot.unpause_commerce_subscription",
            "Resume billing on a paused payments subscription",
            {
                "commerce_subscription_id": _COMMERCE_SUBSCRIPTION_ID_PROP,
                "proposed_next_billing_date": {
                    "type": "integer",
                    "description": "Next billing date as Unix time in milliseconds.",
                },
            },
            ["commerce_subscription_id", "proposed_next_billing_date"],
            "crm.objects.subscriptions.write",
            destructive=True,
        ),
    ]
)


# ---- Workflows (extended) ----------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.create_workflow",
            "Create a workflow from a v4 flow definition",
            {
                "workflow": {
                    "type": "object",
                    "description": "Flow definition with type, objectTypeId, actions, and enrollment.",
                }
            },
            ["workflow"],
            "automation",
            destructive=True,
        ),
        _cap(
            "hubspot.update_workflow",
            "Replace a workflow's definition",
            {
                "workflow_id": _WORKFLOW_ID_PROP,
                "workflow": {
                    "type": "object",
                    "description": "Full flow definition including revisionId from get_workflow.",
                },
            },
            ["workflow_id", "workflow"],
            "automation",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_read_workflows",
            "Read up to 100 workflows by ID in one call",
            {"workflow_ids": _ids_prop("workflow")},
            ["workflow_ids"],
            "automation",
        ),
        _cap(
            "hubspot.batch_read_workflow_id_mappings",
            "Map legacy v3 workflow IDs to v4 flow IDs, or the reverse",
            {
                "legacy_workflow_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Legacy v3 workflow IDs to map to flow IDs.",
                },
                "workflow_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Flow IDs from list_workflows to map to legacy IDs.",
                },
            },
            None,
            "automation",
        ),
        _cap(
            "hubspot.list_workflow_email_campaigns",
            "List the email campaigns that workflows send",
            {
                **_PAGE_PROPS,
                "workflow_id": {
                    **_WORKFLOW_ID_PROP,
                    "description": "Only emails sent by this workflow, from list_workflows.",
                },
                "before": {
                    "type": "string",
                    "description": "Cursor for the previous page.",
                },
            },
            None,
            "automation",
        ),
        _cap(
            "hubspot.get_workflow_performance",
            "Get enrollment and completion counts over time for a workflow",
            {
                "workflow_id": _WORKFLOW_ID_PROP,
                "bucket_type": {
                    "type": "string",
                    "enum": ["DAY", "WEEK", "MONTH"],
                    "description": "Time bucket size for the histogram.",
                },
                "start": {
                    "type": "integer",
                    "description": "Range start as Unix time in milliseconds.",
                },
                "end": {
                    "type": "integer",
                    "description": "Range end as Unix time in milliseconds.",
                },
                "first_day": {
                    "type": "string",
                    "enum": [
                        "MONDAY",
                        "TUESDAY",
                        "WEDNESDAY",
                        "THURSDAY",
                        "FRIDAY",
                        "SATURDAY",
                        "SUNDAY",
                    ],
                    "description": "First day of the week for WEEK buckets.",
                },
            },
            ["workflow_id", "bucket_type", "start", "end"],
            "automation",
        ),
    ]
)


# ---- Marketing email lifecycle and statistics --------------------------------

_REVISION_ID_PROP = {
    "type": "string",
    "description": "Revision ID from a prior list_marketing_email_revisions result.",
    "x-enum-from": "hubspot.list_marketing_email_revisions",
    "x-enum-from-args": {"email_id": "$param:email_id"},
    "x-enum-value-path": "$.revisions[*].id",
    "x-enum-label-path": "$.revisions[*].updatedAt",
    "x-enum-depends-on": ["email_id"],
}
_STATS_RANGE = {
    "start_timestamp": {
        "type": "string",
        "description": "Range start as an ISO 8601 timestamp.",
    },
    "end_timestamp": {
        "type": "string",
        "description": "Range end as an ISO 8601 timestamp.",
    },
    "email_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only these marketing email IDs, from list_marketing_emails.",
    },
}
_EMAIL_ONLY = {"email_id": _MARKETING_EMAIL_ID_PROP}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.publish_marketing_email",
            "Publish or send a marketing email; sends to recipients now or on schedule",
            dict(_EMAIL_ONLY),
            ["email_id"],
            "marketing-email",
            destructive=True,
        ),
        _cap(
            "hubspot.unpublish_marketing_email",
            "Unpublish a marketing email or cancel its scheduled send",
            dict(_EMAIL_ONLY),
            ["email_id"],
            "marketing-email",
            destructive=True,
        ),
        _cap(
            "hubspot.get_marketing_email_draft",
            "Get the unpublished draft of a marketing email",
            dict(_EMAIL_ONLY),
            ["email_id"],
            "content",
        ),
        _cap(
            "hubspot.update_marketing_email_draft",
            "Change the draft of a marketing email without publishing",
            {
                **_EMAIL_ONLY,
                "changes": {
                    "type": "object",
                    "description": "Email fields to change, e.g. subject or content.",
                },
            },
            ["email_id", "changes"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.reset_marketing_email_draft",
            "Discard draft changes and reset to the published version",
            dict(_EMAIL_ONLY),
            ["email_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.list_marketing_email_revisions",
            "List saved revisions of a marketing email",
            {
                **_EMAIL_ONLY,
                **_PAGE_PROPS,
                "before": {
                    "type": "string",
                    "description": "Cursor for the previous page.",
                },
            },
            ["email_id"],
            "content",
        ),
        _cap(
            "hubspot.get_marketing_email_revision",
            "Get one saved revision of a marketing email",
            {**_EMAIL_ONLY, "revision_id": _REVISION_ID_PROP},
            ["email_id", "revision_id"],
            "content",
        ),
        _cap(
            "hubspot.restore_marketing_email_revision",
            "Restore a marketing email to a saved revision",
            {**_EMAIL_ONLY, "revision_id": _REVISION_ID_PROP},
            ["email_id", "revision_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.restore_marketing_email_revision_to_draft",
            "Copy a saved revision into the marketing email's draft",
            {**_EMAIL_ONLY, "revision_id": _REVISION_ID_PROP},
            ["email_id", "revision_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.create_marketing_email_ab_variation",
            "Create an A/B test variation of a marketing email",
            {
                **_EMAIL_ONLY,
                "variation_name": {
                    "type": "string",
                    "description": "Name for the new variation.",
                },
            },
            ["email_id", "variation_name"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.get_marketing_email_ab_variation",
            "Get the other variation of an A/B test marketing email",
            dict(_EMAIL_ONLY),
            ["email_id"],
            "content",
        ),
        _cap(
            "hubspot.get_marketing_email_statistics",
            "Get aggregated send, open, and click stats for marketing emails",
            {
                **_STATS_RANGE,
                "property": {
                    "type": "string",
                    "description": "Only this statistic, e.g. counters.open.",
                },
            },
            ["start_timestamp", "end_timestamp"],
            "content",
        ),
        _cap(
            "hubspot.get_marketing_email_histogram",
            "Get marketing email stats broken into time intervals",
            {
                **_STATS_RANGE,
                "interval": {
                    "type": "string",
                    "enum": [
                        "YEAR",
                        "QUARTER",
                        "MONTH",
                        "WEEK",
                        "DAY",
                        "HOUR",
                        "QUARTER_HOUR",
                        "MINUTE",
                        "SECOND",
                    ],
                    "description": "Length of each interval.",
                },
            },
            ["start_timestamp", "end_timestamp", "interval"],
            "content",
        ),
        _cap(
            "hubspot.send_marketing_email",
            "Send a published marketing email to one contact; cannot be recalled",
            {
                **_capability_props("hubspot.send_transactional_email"),
                "email_id": {
                    "type": "integer",
                    "description": "Marketing email ID from list_marketing_emails.",
                },
            },
            ["email_id", "to", "send_id"],
            "marketing-email",
            destructive=True,
        ),
    ]
)


# ---- Campaigns (extended) ----------------------------------------------------

_CAMPAIGN_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 50,
    "description": "Up to 50 campaign IDs from list_campaigns.",
}
_DATE_RANGE = {
    "start_date": {"type": "string", "description": "Range start as YYYY-MM-DD."},
    "end_date": {"type": "string", "description": "Range end as YYYY-MM-DD."},
}
_ASSET_TYPE_PROP = {
    "type": "string",
    "description": "Asset type in capitals, e.g. BLOG_POST, FORM, LANDING_PAGE, MARKETING_EMAIL.",
}
_MONEY_ITEM_FIELDS = {
    "name": {"type": "string", "description": "Line item name."},
    "amount": {
        "type": "number",
        "description": "Amount in the account's company currency.",
    },
    "order": {
        "type": "integer",
        "description": "Position in the list; lower shows first.",
    },
    "description": {"type": "string", "description": "Optional note for the item."},
}
_BUDGET_ITEM_ID_PROP = {
    "type": "string",
    "description": "Budget item ID from a prior get_campaign_budget result.",
}
_SPEND_ITEM_ID_PROP = {
    "type": "string",
    "description": "Spend item ID from a prior get_campaign_budget result.",
}
_CAMPAIGN_ONLY = {"campaign_id": _CAMPAIGN_ID_PROP}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.batch_read_campaigns",
            "Read up to 50 campaigns by ID in one call",
            {
                "campaign_ids": _CAMPAIGN_IDS_PROP,
                "properties": _PROPERTIES_PROP,
                **_DATE_RANGE,
            },
            ["campaign_ids"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.batch_create_campaigns",
            "Create up to 100 campaigns in one call",
            {
                "inputs": {
                    "type": "array",
                    "items": {"type": "object"},
                    "maxItems": 100,
                    "description": "Objects of {properties}; properties must include hs_name.",
                }
            },
            ["inputs"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_update_campaigns",
            "Update up to 100 campaigns in one call",
            {
                "inputs": {
                    "type": "array",
                    "items": {"type": "object"},
                    "maxItems": 100,
                    "description": "Objects of {id, properties}; id comes from list_campaigns.",
                }
            },
            ["inputs"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_archive_campaigns",
            "Delete up to 50 campaigns in one call",
            {"campaign_ids": _CAMPAIGN_IDS_PROP},
            ["campaign_ids"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_campaign_assets",
            "List assets of one type attached to a campaign, with their metrics",
            {
                **_CAMPAIGN_ONLY,
                "asset_type": _ASSET_TYPE_PROP,
                **_PAGE_PROPS,
                **_DATE_RANGE,
            },
            ["campaign_id", "asset_type"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.add_campaign_asset",
            "Attach an asset such as a form or email to a campaign",
            {
                **_CAMPAIGN_ONLY,
                "asset_type": _ASSET_TYPE_PROP,
                "asset_id": {
                    "type": "string",
                    "description": "ID of the asset, from its own list capability.",
                },
            },
            ["campaign_id", "asset_type", "asset_id"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.remove_campaign_asset",
            "Detach an asset from a campaign",
            {
                **_CAMPAIGN_ONLY,
                "asset_type": _ASSET_TYPE_PROP,
                "asset_id": {
                    "type": "string",
                    "description": "Asset ID from list_campaign_assets.",
                },
            },
            ["campaign_id", "asset_type", "asset_id"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_campaign_budget",
            "Get a campaign's budget and spend items with totals",
            dict(_CAMPAIGN_ONLY),
            ["campaign_id"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.create_campaign_budget_item",
            "Add a budget line item to a campaign",
            {**_CAMPAIGN_ONLY, **_MONEY_ITEM_FIELDS},
            ["campaign_id", "name", "amount"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_campaign_budget_item",
            "Get one budget line item of a campaign",
            {**_CAMPAIGN_ONLY, "budget_item_id": _BUDGET_ITEM_ID_PROP},
            ["campaign_id", "budget_item_id"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.update_campaign_budget_item",
            "Replace a campaign budget line item",
            {
                **_CAMPAIGN_ONLY,
                "budget_item_id": _BUDGET_ITEM_ID_PROP,
                **_MONEY_ITEM_FIELDS,
            },
            ["campaign_id", "budget_item_id", "name", "amount"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_campaign_budget_item",
            "Delete a campaign budget line item",
            {**_CAMPAIGN_ONLY, "budget_item_id": _BUDGET_ITEM_ID_PROP},
            ["campaign_id", "budget_item_id"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.create_campaign_spend_item",
            "Record a spend line item on a campaign",
            {**_CAMPAIGN_ONLY, **_MONEY_ITEM_FIELDS},
            ["campaign_id", "name", "amount"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_campaign_spend_item",
            "Get one spend line item of a campaign",
            {**_CAMPAIGN_ONLY, "spend_item_id": _SPEND_ITEM_ID_PROP},
            ["campaign_id", "spend_item_id"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.update_campaign_spend_item",
            "Replace a campaign spend line item",
            {
                **_CAMPAIGN_ONLY,
                "spend_item_id": _SPEND_ITEM_ID_PROP,
                **_MONEY_ITEM_FIELDS,
            },
            ["campaign_id", "spend_item_id", "name", "amount"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_campaign_spend_item",
            "Delete a campaign spend line item",
            {**_CAMPAIGN_ONLY, "spend_item_id": _SPEND_ITEM_ID_PROP},
            ["campaign_id", "spend_item_id"],
            "marketing.campaigns.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_campaign_metrics",
            "Get a campaign's sessions, new contacts, and influenced contacts",
            {**_CAMPAIGN_ONLY, **_DATE_RANGE},
            ["campaign_id"],
            "marketing.campaigns.read",
        ),
        _cap(
            "hubspot.get_campaign_revenue",
            "Get deal revenue attributed to a campaign",
            {
                **_CAMPAIGN_ONLY,
                **_DATE_RANGE,
                "attribution_model": {
                    "type": "string",
                    "enum": [
                        "LINEAR",
                        "FIRST_INTERACTION",
                        "LAST_INTERACTION",
                        "FULL_PATH",
                        "U_SHAPED",
                        "W_SHAPED",
                        "TIME_DECAY",
                        "J_SHAPED",
                        "INVERSE_J_SHAPED",
                    ],
                    "description": "Attribution model; HubSpot defaults to LINEAR.",
                },
            },
            ["campaign_id"],
            "marketing.campaigns.revenue.read",
        ),
        _cap(
            "hubspot.list_campaign_contacts",
            "List contact IDs attributed to a campaign by touch type",
            {
                **_CAMPAIGN_ONLY,
                "contact_type": {
                    "type": "string",
                    "enum": [
                        "contactFirstTouch",
                        "contactLastTouch",
                        "influencedContacts",
                    ],
                    "description": "Which attribution to list contacts by.",
                },
                **_PAGE_PROPS,
                **_DATE_RANGE,
            },
            ["campaign_id", "contact_type"],
            "marketing.campaigns.read",
        ),
    ]
)


# ---- Marketing events --------------------------------------------------------

_MARKETING_EVENT_ID_PROP = {
    "type": "string",
    "description": "Marketing event object ID from a prior list_marketing_events result.",
    "x-enum-from": "hubspot.list_marketing_events",
    "x-enum-value-path": "$.marketing_events[*].objectId",
    "x-enum-label-path": "$.marketing_events[*].eventName",
}
_EXTERNAL_EVENT_PROPS = {
    "external_event_id": {
        "type": "string",
        "description": "Event ID in the external event app that created the event.",
    },
    "external_account_id": {
        "type": "string",
        "description": "Account ID in the external event app that owns the event.",
    },
}
_EVENT_FIELDS = {
    "event_name": {"type": "string", "description": "Event title."},
    "event_organizer": {"type": "string", "description": "Name of the organizer."},
    "event_type": {"type": "string", "description": "Kind of event, e.g. Webinar."},
    "event_url": {"type": "string", "description": "Link to the event page."},
    "event_description": {"type": "string", "description": "Event description."},
    "start_date_time": {
        "type": "string",
        "description": "Start as an ISO 8601 date-time.",
    },
    "end_date_time": {"type": "string", "description": "End as an ISO 8601 date-time."},
    "event_cancelled": {"type": "boolean", "description": "Mark the event cancelled."},
    "custom_properties": {
        "type": "object",
        "description": "Extra event property values keyed by property name.",
    },
}
_ATTENDANCE_STATE_PROP = {
    "type": "string",
    "enum": ["register", "attend", "cancel"],
    "description": "Participation to record: registered, attended, or cancelled.",
}
_PARTICIPATION_STATE_PROP = {
    "type": "string",
    "enum": ["REGISTERED", "CANCELLED", "ATTENDED", "NO_SHOW"],
    "description": "Only participations in this state.",
}
_EVENT_ONLY = {"marketing_event_id": _MARKETING_EVENT_ID_PROP}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_marketing_events",
            "List marketing events such as webinars and conferences",
            dict(_PAGE_PROPS),
            None,
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.get_marketing_event",
            "Get a marketing event by ID",
            dict(_EVENT_ONLY),
            ["marketing_event_id"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.create_marketing_event",
            "Create a marketing event linked to an external event app",
            {
                **_EXTERNAL_EVENT_PROPS,
                **_EVENT_FIELDS,
                "event_completed": {
                    "type": "boolean",
                    "description": "Mark the event as already finished.",
                },
            },
            [
                "event_name",
                "event_organizer",
                "external_account_id",
                "external_event_id",
            ],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_marketing_event",
            "Change details of a marketing event",
            {**_EVENT_ONLY, **_EVENT_FIELDS},
            ["marketing_event_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_marketing_event",
            "Delete a marketing event by its HubSpot object ID",
            dict(_EVENT_ONLY),
            ["marketing_event_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.search_marketing_events",
            "Find this app's marketing events by external event ID text",
            {
                "query": {
                    "type": "string",
                    "description": "Text to match against external event IDs.",
                }
            },
            ["query"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.get_marketing_events_by_external_id",
            "Find marketing events from any app by external event ID",
            {"external_event_id": _EXTERNAL_EVENT_PROPS["external_event_id"]},
            ["external_event_id"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.cancel_marketing_event",
            "Mark a marketing event as cancelled",
            dict(_EXTERNAL_EVENT_PROPS),
            ["external_event_id", "external_account_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.complete_marketing_event",
            "Mark a marketing event as completed with its final times",
            {
                **_EXTERNAL_EVENT_PROPS,
                "start_date_time": _EVENT_FIELDS["start_date_time"],
                "end_date_time": _EVENT_FIELDS["end_date_time"],
            },
            [
                "external_event_id",
                "external_account_id",
                "start_date_time",
                "end_date_time",
            ],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.record_marketing_event_attendance",
            "Record contacts as registered, attended, or cancelled for an event",
            {
                **_EVENT_ONLY,
                "state": _ATTENDANCE_STATE_PROP,
                "contact_ids": _ids_prop("contact"),
                "interaction_date_time": {
                    "type": "integer",
                    "description": "When it happened as Unix time in milliseconds.",
                },
            },
            ["marketing_event_id", "state", "contact_ids"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.record_marketing_event_attendance_by_email",
            "Record attendance by email; creates contacts that do not exist",
            {
                **_EVENT_ONLY,
                "state": _ATTENDANCE_STATE_PROP,
                "emails": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Up to 100 attendee email addresses.",
                },
                "interaction_date_time": {
                    "type": "integer",
                    "description": "When it happened as Unix time in milliseconds.",
                },
            },
            ["marketing_event_id", "state", "emails"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_marketing_event_participation",
            "Get registered, attended, and cancelled counts for an event",
            dict(_EVENT_ONLY),
            ["marketing_event_id"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.list_marketing_event_participations",
            "List each contact's participation in a marketing event",
            {
                **_EVENT_ONLY,
                **_PAGE_PROPS,
                "state": _PARTICIPATION_STATE_PROP,
                "contact_identifier": {
                    "type": "string",
                    "description": "Only this contact, by email or contact ID.",
                },
            },
            ["marketing_event_id"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.list_contact_event_participations",
            "List every marketing event one contact took part in",
            {
                "contact_identifier": {
                    "type": "string",
                    "description": "Contact email or contact ID from list_contacts.",
                },
                **_PAGE_PROPS,
                "state": _PARTICIPATION_STATE_PROP,
            },
            ["contact_identifier"],
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.list_marketing_event_lists",
            "List the contact lists linked to a marketing event",
            dict(_EVENT_ONLY),
            ["marketing_event_id"],
            "crm.objects.marketing_events.write",
        ),
        _cap(
            "hubspot.add_marketing_event_list",
            "Link a contact list to a marketing event",
            {**_EVENT_ONLY, "list_id": _LIST_ID_PROP},
            ["marketing_event_id", "list_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.remove_marketing_event_list",
            "Unlink a contact list from a marketing event",
            {**_EVENT_ONLY, "list_id": _LIST_ID_PROP},
            ["marketing_event_id", "list_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
    ]
)


# ---- Transactional SMTP tokens -----------------------------------------------

_SMTP_TOKEN_ID_PROP = {
    "type": "string",
    "description": "SMTP token ID from a prior list_smtp_tokens result.",
    "x-enum-from": "hubspot.list_smtp_tokens",
    "x-enum-value-path": "$.tokens[*].id",
    "x-enum-label-path": "$.tokens[*].campaignName",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_smtp_tokens",
            "List transactional SMTP API tokens; passwords are not returned",
            {
                **_PAGE_PROPS,
                "campaign_name": {
                    "type": "string",
                    "description": "Only tokens for this campaign name.",
                },
                "email_campaign_id": {
                    "type": "string",
                    "description": "Only tokens for this email campaign ID.",
                },
            },
            None,
            "transactional-email",
        ),
        _cap(
            "hubspot.get_smtp_token",
            "Get an SMTP API token's details; the password is not returned",
            {"token_id": _SMTP_TOKEN_ID_PROP},
            ["token_id"],
            "transactional-email",
        ),
        _cap(
            "hubspot.create_smtp_token",
            "Create an SMTP API token; the password is not returned",
            {
                "campaign_name": {
                    "type": "string",
                    "description": "Campaign name that groups emails sent with this token.",
                },
                "create_contact": {
                    "type": "boolean",
                    "description": "Create contacts for recipients who are not in the CRM.",
                },
            },
            ["campaign_name"],
            "transactional-email",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_smtp_token",
            "Delete an SMTP API token; apps using it stop sending",
            {"token_id": _SMTP_TOKEN_ID_PROP},
            ["token_id"],
            "transactional-email",
            destructive=True,
        ),
        _cap(
            "hubspot.reset_smtp_token_password",
            "Rotate an SMTP token's password so the old one stops working",
            {"token_id": _SMTP_TOKEN_ID_PROP},
            ["token_id"],
            "transactional-email",
            destructive=True,
        ),
    ]
)


# ---- Communication preferences v4 --------------------------------------------

_SUBSCRIBER_PROP = {
    "type": "string",
    "description": "Subscriber email address, e.g. from a contact's email property.",
}
_SUBSCRIBERS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 100,
    "description": "Up to 100 subscriber email addresses.",
}
_CHANNEL_PROPS = {
    "channel": {
        "type": "string",
        "enum": ["EMAIL"],
        "default": "EMAIL",
        "description": "Communication channel; only EMAIL is supported.",
    },
    "business_unit_id": {
        "type": "integer",
        "description": "Business unit ID from list_business_units; omit for the default.",
    },
}
_STATUS_STATE_PROP = {
    "type": "string",
    "enum": ["SUBSCRIBED", "UNSUBSCRIBED", "NOT_SPECIFIED"],
    "description": "New status for the subscription.",
}
_V4_SUBSCRIPTION_ID_PROP = {
    "type": "integer",
    "description": "Subscription ID from list_subscription_definitions.",
    "x-enum-from": "hubspot.list_subscription_definitions",
    "x-enum-value-path": "$.definitions[*].id",
    "x-enum-label-path": "$.definitions[*].name",
}
_VERBOSE_PROP = {
    "type": "boolean",
    "description": "Also return every subscription status, not just the summary.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_subscription_definitions",
            "List subscription types with business unit and translation details",
            {
                "business_unit_id": _CHANNEL_PROPS["business_unit_id"],
                "include_translations": {
                    "type": "boolean",
                    "description": "Include translated names and descriptions.",
                },
            },
            None,
            "communication_preferences.read_write",
        ),
        _cap(
            "hubspot.get_subscription_statuses",
            "Get every subscription status for one subscriber",
            {"subscriber": _SUBSCRIBER_PROP, **_CHANNEL_PROPS},
            ["subscriber"],
            "communication_preferences.read_write",
        ),
        _cap(
            "hubspot.set_subscription_status",
            "Subscribe or unsubscribe one subscriber from a subscription type",
            {
                "subscriber": _SUBSCRIBER_PROP,
                "subscription_id": _V4_SUBSCRIPTION_ID_PROP,
                "status_state": _STATUS_STATE_PROP,
                "channel": _CHANNEL_PROPS["channel"],
                **_LEGAL_BASIS_PROPS,
            },
            ["subscriber", "subscription_id", "status_state"],
            "communication_preferences.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_get_subscription_statuses",
            "Get subscription statuses for up to 100 subscribers",
            {"subscribers": _SUBSCRIBERS_PROP, **_CHANNEL_PROPS},
            ["subscribers"],
            "communication_preferences.statuses.batch.read",
        ),
        _cap(
            "hubspot.batch_set_subscription_statuses",
            "Change subscription statuses for up to 100 subscribers",
            {
                "inputs": {
                    "type": "array",
                    "maxItems": 100,
                    "description": "Objects of {subscriber, subscription_id, status_state, legal_basis}.",
                    "items": {"type": "object"},
                }
            },
            ["inputs"],
            "communication_preferences.statuses.batch.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_unsubscribe_all_status",
            "Check whether a subscriber has unsubscribed from all email",
            {
                "subscriber": _SUBSCRIBER_PROP,
                **_CHANNEL_PROPS,
                "verbose": _VERBOSE_PROP,
            },
            ["subscriber"],
            "communication_preferences.read_write",
        ),
        _cap(
            "hubspot.unsubscribe_from_all",
            "Unsubscribe a subscriber from all email subscriptions",
            {
                "subscriber": _SUBSCRIBER_PROP,
                **_CHANNEL_PROPS,
                "verbose": _VERBOSE_PROP,
            },
            ["subscriber"],
            "communication_preferences.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_get_unsubscribe_all_statuses",
            "Check unsubscribe-from-all status for up to 100 subscribers",
            {"subscribers": _SUBSCRIBERS_PROP, **_CHANNEL_PROPS},
            ["subscribers"],
            "communication_preferences.statuses.batch.read",
        ),
        _cap(
            "hubspot.batch_unsubscribe_from_all",
            "Unsubscribe up to 100 subscribers from all email subscriptions",
            {
                "subscribers": _SUBSCRIBERS_PROP,
                **_CHANNEL_PROPS,
                "verbose": _VERBOSE_PROP,
            },
            ["subscribers"],
            "communication_preferences.statuses.batch.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_subscription_links",
            "Generate preference center and unsubscribe links for a subscriber",
            {
                "subscriber": _SUBSCRIBER_PROP,
                "subscription_id": {
                    **_V4_SUBSCRIPTION_ID_PROP,
                    "description": "Subscription to build an unsubscribe link for.",
                },
                "language": {
                    "type": "string",
                    "description": "Language code for the pages, e.g. en or de.",
                },
                **_CHANNEL_PROPS,
            },
            ["subscriber"],
            "communication_preferences.read_write",
        ),
    ]
)


# ---- Files (extended) --------------------------------------------------------

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.update_file",
            "Rename, move, or change access on a file",
            {
                "file_id": _FILE_ID_PROP,
                "name": {"type": "string", "description": "New file name."},
                "access": {
                    **_capability_props("hubspot.import_file_from_url")["access"],
                    "description": "Who can see the file.",
                },
                "parent_folder_id": {
                    **_FILE_FOLDER_ID_PROP,
                    "description": "Folder to move the file into, from search_file_folders.",
                },
                "parent_folder_path": {
                    "type": "string",
                    "description": "Folder path to move the file into, e.g. /docs.",
                },
                "is_usable_in_content": {
                    "type": "boolean",
                    "description": "Allow the file in website and email content.",
                },
                "expires_at": {
                    "type": "string",
                    "description": "When the file expires, as an ISO 8601 timestamp.",
                },
                "clear_expires": {
                    "type": "boolean",
                    "description": "Remove the file's expiry date.",
                },
            },
            ["file_id"],
            "files.write",
            destructive=True,
        ),
        _cap(
            "hubspot.gdpr_delete_file",
            "Permanently delete a file and its cached copies under GDPR",
            {"file_id": _FILE_ID_PROP},
            ["file_id"],
            "files.delete",
            destructive=True,
        ),
        _cap(
            "hubspot.get_file_folder",
            "Get a file manager folder by ID",
            {"folder_id": _FILE_FOLDER_ID_PROP},
            ["folder_id"],
            "files.read",
        ),
        _cap(
            "hubspot.update_file_folder",
            "Rename or move a file manager folder",
            {
                "folder_id": _FILE_FOLDER_ID_PROP,
                "name": {"type": "string", "description": "New folder name."},
                "parent_folder_id": {
                    "type": "integer",
                    "description": "Folder to move into, from search_file_folders.",
                },
            },
            ["folder_id"],
            "files.write",
            destructive=True,
        ),
    ]
)


# ---- Custom behavioral events ------------------------------------------------

_EVENT_NAME_PROP = {
    "type": "string",
    "description": "Event definition internal name from list_event_definitions.",
    "x-enum-from": "hubspot.list_event_definitions",
    "x-enum-value-path": "$.event_definitions[*].name",
    "x-enum-label-path": "$.event_definitions[*].label",
}
_EVENT_OCCURRENCE_FIELDS = {
    "event_name": {
        **_EVENT_NAME_PROP,
        "description": "Event fully qualified name (pe<portal>_name) from list_event_definitions.",
        "x-enum-value-path": "$.event_definitions[*].fullyQualifiedName",
    },
    "properties": {
        "type": "object",
        "description": "Event property values keyed by property name.",
    },
    "email": {"type": "string", "description": "Email of the contact who did it."},
    "object_id": {
        "type": "string",
        "description": "CRM record ID of who did it, from list or search.",
    },
    "utk": {
        "type": "string",
        "description": "HubSpot tracking cookie value (hubspotutk).",
    },
    "occurred_at": {
        "type": "string",
        "description": "When it happened as an ISO 8601 timestamp; defaults to now.",
    },
    "uuid": {
        "type": "string",
        "description": "Unique ID for this occurrence so retries are not counted twice.",
    },
}
_EVENT_PROPERTY_NAME_PROP = {
    "type": "string",
    "description": "Event property name from get_event_definition.",
}
_EVENT_OPTIONS_PROP = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Options for enumeration properties as {label, value}.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.send_behavioral_event",
            "Record one occurrence of a custom behavioral event",
            dict(_EVENT_OCCURRENCE_FIELDS),
            ["event_name"],
            "analytics.behavioral_events.send",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_send_behavioral_events",
            "Record up to 100 custom behavioral event occurrences in one call",
            {
                "inputs": {
                    "type": "array",
                    "maxItems": 100,
                    "description": "Objects of {event_name, properties, email or object_id, uuid}.",
                    "items": {"type": "object"},
                }
            },
            ["inputs"],
            "analytics.behavioral_events.send",
            destructive=True,
        ),
        _cap(
            "hubspot.list_event_occurrences",
            "List event occurrences such as page views or custom events on records",
            {
                **_PAGE_PROPS,
                "object_type": {
                    "type": "string",
                    "description": "CRM object type, e.g. contact; needed with object_id.",
                },
                "object_id": {
                    "type": "string",
                    "description": "Only events for this record ID, from list or search.",
                },
                "event_type": {
                    "type": "string",
                    "description": "Event type name from list_event_types.",
                    "x-enum-from": "hubspot.list_event_types",
                    "x-enum-value-path": "$.event_types[*]",
                    "x-enum-label-path": "$.event_types[*]",
                },
                "occurred_after": {
                    "type": "string",
                    "description": "Only events after this ISO 8601 timestamp.",
                },
                "occurred_before": {
                    "type": "string",
                    "description": "Only events before this ISO 8601 timestamp.",
                },
                "before": {
                    "type": "string",
                    "description": "Cursor for the previous page.",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort order, e.g. occurredAt or -occurredAt.",
                },
            },
            None,
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.list_event_types",
            "List event type names that can be queried for occurrences",
            {},
            None,
            "crm.objects.contacts.read",
        ),
        _cap(
            "hubspot.list_event_definitions",
            "List custom behavioral event definitions",
            {
                **_PAGE_PROPS,
                "search": {
                    "type": "string",
                    "description": "Only definitions whose name contains this text.",
                },
                "include_properties": {
                    "type": "boolean",
                    "description": "Include each definition's properties.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Sort direction by name.",
                },
            },
            None,
            "behavioral_events.event_definitions.read_write",
        ),
        _cap(
            "hubspot.get_event_definition",
            "Get a custom behavioral event definition",
            {"event_name": _EVENT_NAME_PROP},
            ["event_name"],
            "behavioral_events.event_definitions.read_write",
        ),
        _cap(
            "hubspot.create_event_definition",
            "Define a new custom behavioral event",
            {
                "label": {
                    "type": "string",
                    "description": "Display name of the event.",
                },
                "name": {
                    "type": "string",
                    "description": "Internal name, lowercase with underscores.",
                },
                "description": {
                    "type": "string",
                    "description": "What the event tracks.",
                },
                "primary_object": {
                    "type": "string",
                    "description": "Object the event attaches to, e.g. CONTACT or COMPANY.",
                },
                "include_default_properties": {
                    "type": "boolean",
                    "description": "Add HubSpot's default event properties; defaults to true.",
                },
                "property_definitions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Custom properties as {name, label, type, options}.",
                },
            },
            ["label"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_event_definition",
            "Change a custom behavioral event definition",
            {
                "event_name": _EVENT_NAME_PROP,
                "changes": {
                    "type": "object",
                    "description": "Fields to change, e.g. label, description, or propertyOrder.",
                },
            },
            ["event_name", "changes"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_event_definition",
            "Delete a custom behavioral event definition",
            {"event_name": _EVENT_NAME_PROP},
            ["event_name"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.create_event_definition_property",
            "Add a property to a custom behavioral event definition",
            {
                "event_name": _EVENT_NAME_PROP,
                "label": {
                    "type": "string",
                    "description": "Display name of the property.",
                },
                "name": {
                    "type": "string",
                    "description": "Internal name, lowercase with underscores.",
                },
                "type": {
                    "type": "string",
                    "enum": ["string", "number", "enumeration", "datetime"],
                    "description": "Data type of the property.",
                },
                "description": {"type": "string", "description": "Help text."},
                "options": _EVENT_OPTIONS_PROP,
            },
            ["event_name", "label", "type"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_event_definition_property",
            "Change a property on a custom behavioral event definition",
            {
                "event_name": _EVENT_NAME_PROP,
                "property_name": _EVENT_PROPERTY_NAME_PROP,
                "label": {"type": "string", "description": "New display name."},
                "description": {"type": "string", "description": "New help text."},
                "options": _EVENT_OPTIONS_PROP,
            },
            ["event_name", "property_name"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_event_definition_property",
            "Delete a property from a custom behavioral event definition",
            {
                "event_name": _EVENT_NAME_PROP,
                "property_name": _EVENT_PROPERTY_NAME_PROP,
            },
            ["event_name", "property_name"],
            "behavioral_events.event_definitions.read_write",
            destructive=True,
        ),
    ]
)


# ---- Currencies --------------------------------------------------------------

_CURRENCY_CODE_PROP = {
    "type": "string",
    "description": "Three-letter ISO currency code, e.g. EUR, from list_currency_codes.",
}
_EXCHANGE_RATE_ID_PROP = {
    "type": "string",
    "description": "Exchange rate ID from a prior list_exchange_rates result.",
    "x-enum-from": "hubspot.list_exchange_rates",
    "x-enum-value-path": "$.exchange_rates[*].id",
    "x-enum-label-path": "$.exchange_rates[*].fromCurrencyCode",
}
_RATE_FIELDS = {
    "conversion_rate": {
        "type": "number",
        "description": "Units of company currency per one unit of the other currency.",
    },
    "effective_at": {
        "type": "string",
        "description": "When the rate takes effect, as an ISO 8601 timestamp.",
    },
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_company_currency",
            "Get the account's company (home) currency",
            {},
            None,
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.set_company_currency",
            "Change the account's company currency used for reporting",
            {"currency_code": _CURRENCY_CODE_PROP},
            ["currency_code"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_currency_codes",
            "List currency codes HubSpot supports",
            {},
            None,
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.list_exchange_rates",
            "List exchange rate history between currencies",
            {
                **_PAGE_PROPS,
                "from_currency_code": {
                    **_CURRENCY_CODE_PROP,
                    "description": "Only rates from this currency code, e.g. EUR.",
                },
                "to_currency_code": {
                    **_CURRENCY_CODE_PROP,
                    "description": "Only rates to this currency code, e.g. USD.",
                },
            },
            None,
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.list_current_exchange_rates",
            "List the exchange rates in effect now",
            {},
            None,
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.get_exchange_rate",
            "Get an exchange rate by ID",
            {"exchange_rate_id": _EXCHANGE_RATE_ID_PROP},
            ["exchange_rate_id"],
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.create_exchange_rate",
            "Add an exchange rate from a currency to the company currency",
            {"from_currency_code": _CURRENCY_CODE_PROP, **_RATE_FIELDS},
            ["from_currency_code", "conversion_rate"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_exchange_rate",
            "Change an exchange rate's conversion rate",
            {"exchange_rate_id": _EXCHANGE_RATE_ID_PROP, **_RATE_FIELDS},
            ["exchange_rate_id", "conversion_rate"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_read_exchange_rates",
            "Read up to 100 exchange rates by ID in one call",
            {"exchange_rate_ids": _ids_prop("exchange rate")},
            ["exchange_rate_ids"],
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.batch_create_exchange_rates",
            "Add up to 100 exchange rates in one call",
            {
                "inputs": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "object"},
                    "description": "Objects of {from_currency_code, conversion_rate, effective_at}.",
                }
            },
            ["inputs"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_update_exchange_rates",
            "Change up to 100 exchange rates in one call",
            {
                "inputs": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "object"},
                    "description": "Objects of {exchange_rate_id, conversion_rate, effective_at}.",
                }
            },
            ["inputs"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.set_currency_pair_visibility",
            "Show or hide a currency pair in the HubSpot UI",
            {
                "from_currency_code": _CURRENCY_CODE_PROP,
                "to_currency_code": _CURRENCY_CODE_PROP,
                "visible": {
                    "type": "boolean",
                    "description": "Show the pair (true) or hide it (false).",
                },
            },
            ["from_currency_code", "to_currency_code", "visible"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.add_central_fx_currency",
            "Add a currency that uses HubSpot's central exchange rates",
            {"currency_code": _CURRENCY_CODE_PROP},
            ["currency_code"],
            "settings.currencies.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_central_fx_info",
            "Get whether central exchange rates are on and when they last updated",
            {},
            None,
            "settings.currencies.read",
        ),
        _cap(
            "hubspot.list_central_fx_unsupported_currencies",
            "List currencies that central exchange rates do not cover",
            {},
            None,
            "settings.currencies.read",
        ),
    ]
)


# ---- Account activity --------------------------------------------------------

_ACTIVITY_USER_PROP = {
    **_USER_ID_PROP,
    "description": "Only activity by this user, from list_users.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_audit_logs",
            "List account audit log entries of user actions (Enterprise)",
            {
                **_PAGE_PROPS,
                "acting_user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only actions by these user IDs, from list_users.",
                },
                "occurred_after": {
                    "type": "string",
                    "description": "Only entries after this ISO 8601 timestamp.",
                },
                "occurred_before": {
                    "type": "string",
                    "description": "Only entries before this ISO 8601 timestamp.",
                },
                "sort": {
                    "type": "string",
                    "description": "Sort order, e.g. occurredAt or -occurredAt.",
                },
            },
            None,
            "account-info.security.read",
        ),
        _cap(
            "hubspot.list_login_activity",
            "List user login history for the account (Enterprise)",
            {**_PAGE_PROPS, "user_id": _ACTIVITY_USER_PROP},
            None,
            "account-info.security.read",
        ),
        _cap(
            "hubspot.list_security_activity",
            "List security events such as 2FA changes and exports (Enterprise)",
            {
                **_PAGE_PROPS,
                "user_id": _ACTIVITY_USER_PROP,
                "from_timestamp": {
                    "type": "integer",
                    "description": "Range start as Unix time in milliseconds.",
                },
                "to_timestamp": {
                    "type": "integer",
                    "description": "Range end as Unix time in milliseconds.",
                },
            },
            None,
            "account-info.security.read",
        ),
    ]
)


# ---- CMS content: blogs, posts, authors, tags, pages, folders ---------------

_CMS_LIST_FILTERS = {
    "sort": {
        "type": "string",
        "description": "Field to sort by, e.g. -updatedAt for newest first.",
    },
    "created_after": {
        "type": "string",
        "description": "Only items created after this ISO 8601 timestamp.",
    },
    "created_before": {
        "type": "string",
        "description": "Only items created before this ISO 8601 timestamp.",
    },
    "updated_after": {
        "type": "string",
        "description": "Only items updated after this ISO 8601 timestamp.",
    },
    "updated_before": {
        "type": "string",
        "description": "Only items updated before this ISO 8601 timestamp.",
    },
    "archived": _ARCHIVED_PROP,
}
_CMS_FIELDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Only return these fields, e.g. name or slug.",
}
_CMS_LANGUAGE_PROP = {
    "type": "string",
    "description": "Language code, e.g. en or fr-ca.",
}
_CMS_VARIATION_PROPS = {
    "language": {**_CMS_LANGUAGE_PROP, "description": "Language of the new variation."},
    "primary_language": {
        **_CMS_LANGUAGE_PROP,
        "description": "Language of the primary item, if it has none yet.",
    },
    "use_published": {
        "type": "boolean",
        "description": "Copy the published version instead of the draft.",
    },
}
_CMS_REVISION_PAGE = {
    **_PAGE_PROPS,
    "before": {"type": "string", "description": "Cursor for the previous page."},
}

# (noun, singular, label, create body field, body description, label path field,
#  features, extra variation props, required variation fields)
_CMS_FAMILIES = [
    (
        "blog_posts",
        "blog_post",
        "blog post",
        "post",
        "Post fields such as name, contentGroupId (blog ID), slug, and postBody.",
        "name",
        {
            "write",
            "language",
            "draft",
            "revisions",
            "restore",
            "restore_to_draft",
            "clone",
            "schedule",
        },
        {},
        [],
    ),
    (
        "blog_authors",
        "blog_author",
        "blog author",
        "author",
        "Author fields such as fullName, email, and bio.",
        "fullName",
        {"write", "language"},
        {
            "author": {
                "type": "object",
                "description": "Author fields for the new variation, e.g. fullName.",
            }
        },
        ["author"],
    ),
    (
        "blog_tags",
        "blog_tag",
        "blog tag",
        "tag",
        "Tag fields such as name and language.",
        "name",
        {"write", "language"},
        {"name": {"type": "string", "description": "Name of the new tag variation."}},
        ["name"],
    ),
    (
        "site_pages",
        "site_page",
        "website page",
        "page",
        "Page fields such as name, slug, templatePath, and htmlTitle.",
        "name",
        {
            "write",
            "language",
            "draft",
            "revisions",
            "restore",
            "restore_to_draft",
            "clone",
            "schedule",
            "ab_test",
        },
        {},
        [],
    ),
    (
        "landing_pages",
        "landing_page",
        "landing page",
        "page",
        "Page fields such as name, slug, templatePath, and htmlTitle.",
        "name",
        {
            "write",
            "language",
            "draft",
            "revisions",
            "restore",
            "restore_to_draft",
            "clone",
            "schedule",
            "ab_test",
        },
        {},
        [],
    ),
    (
        "landing_page_folders",
        "landing_page_folder",
        "landing page folder",
        "folder",
        "Folder fields such as name and parentFolderId.",
        "name",
        {"write", "revisions", "restore"},
        {},
        [],
    ),
    (
        "blogs",
        "blog",
        "blog",
        "",
        "",
        "name",
        {"language", "revisions"},
        {
            "slug": {
                "type": "string",
                "description": "URL slug for the new blog variation.",
            }
        },
        [],
    ),
]


def _cms_id_prop(noun, label, label_field):
    return {
        "type": "string",
        "description": f"{label.capitalize()} ID from a prior list_{noun} result.",
        "x-enum-from": f"hubspot.list_{noun}",
        "x-enum-value-path": f"$.{noun}[*].id",
        "x-enum-label-path": f"$.{noun}[*].{label_field}",
    }


def _cms_family(
    noun,
    singular,
    label,
    body_field,
    body_desc,
    label_field,
    features,
    variation_props,
    variation_required,
):
    id_field = f"{singular}_id"
    id_prop = _cms_id_prop(noun, label, label_field)
    only = {id_field: id_prop}
    plural = _plural(label)
    caps = [
        _cap(
            f"hubspot.list_{noun}",
            f"List {plural} in HubSpot CMS, with sort and date filters",
            {**_PAGE_PROPS, **_CMS_LIST_FILTERS, "properties": _CMS_FIELDS_PROP},
            None,
            "content",
        ),
        _cap(
            f"hubspot.get_{singular}",
            f"Get {_a(label)} by ID",
            {**only, "archived": _ARCHIVED_PROP, "properties": _CMS_FIELDS_PROP},
            [id_field],
            "content",
        ),
    ]
    changes = {
        "type": "object",
        "description": f"{label.capitalize()} fields to change, e.g. name.",
    }
    if "write" in features:
        caps += [
            _cap(
                f"hubspot.create_{singular}",
                f"Create {_a(label)} in HubSpot CMS",
                {body_field: {"type": "object", "description": body_desc}},
                [body_field],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.update_{singular}",
                f"Change fields on {_a(label)}",
                {**only, "changes": changes},
                [id_field, "changes"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.delete_{singular}",
                f"Delete {_a(label)} from HubSpot CMS; it moves to archived items",
                dict(only),
                [id_field],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.batch_read_{noun}",
                f"Read up to 100 {plural} by ID in one call",
                {"ids": _ids_prop(label), "archived": _ARCHIVED_PROP},
                ["ids"],
                "content",
            ),
            _cap(
                f"hubspot.batch_create_{noun}",
                f"Create up to 100 {plural} in one call",
                {
                    "inputs": {
                        "type": "array",
                        "items": {"type": "object"},
                        "maxItems": 100,
                        "description": f"Up to 100 {label} objects to create.",
                    }
                },
                ["inputs"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.batch_update_{noun}",
                f"Change up to 100 {plural} in one call",
                {
                    "inputs": {
                        "type": "array",
                        "items": {"type": "object"},
                        "maxItems": 100,
                        "description": "Up to 100 objects with id plus the fields to change.",
                    }
                },
                ["inputs"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.batch_archive_{noun}",
                f"Delete up to 100 {plural} in one call",
                {"ids": _ids_prop(label)},
                ["ids"],
                "content",
                destructive=True,
            ),
        ]
    if "language" in features:
        caps += [
            _cap(
                f"hubspot.attach_{singular}_to_language_group",
                f"Add {_a(label)} to another {label}'s language group",
                {
                    **only,
                    "primary_id": {
                        **id_prop,
                        "description": f"ID of the primary {label} of the group.",
                    },
                    "language": {
                        **_CMS_LANGUAGE_PROP,
                        "description": f"Language of the {label} being added.",
                    },
                    "primary_language": _CMS_VARIATION_PROPS["primary_language"],
                },
                [id_field, "primary_id", "language"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.detach_{singular}_from_language_group",
                f"Remove {_a(label)} from its language group",
                dict(only),
                [id_field],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.create_{singular}_language_variation",
                f"Copy {_a(label)} into a new language variation",
                {**only, **variation_props, **_CMS_VARIATION_PROPS},
                [id_field, *variation_required],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.set_{singular}_primary_language",
                f"Make {_a(label)} the primary item of its language group",
                dict(only),
                [id_field],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.update_{singular}_languages",
                f"Change the languages of every {label} in a language group",
                {
                    "primary_id": {
                        **id_prop,
                        "description": f"ID of the primary {label} of the group.",
                    },
                    "languages": {
                        "type": "object",
                        "description": f"Map of {label} ID to its new language code.",
                    },
                },
                ["primary_id", "languages"],
                "content",
                destructive=True,
            ),
        ]
    if "draft" in features:
        caps += [
            _cap(
                f"hubspot.get_{singular}_draft",
                f"Get the unpublished draft of {_a(label)}",
                dict(only),
                [id_field],
                "content",
            ),
            _cap(
                f"hubspot.update_{singular}_draft",
                f"Change the draft of {_a(label)} without publishing",
                {**only, "changes": changes},
                [id_field, "changes"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.publish_{singular}_draft",
                f"Publish the draft of {_a(label)} so it goes live now",
                dict(only),
                [id_field],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.reset_{singular}_draft",
                f"Discard draft changes and reset to the live {label}",
                dict(only),
                [id_field],
                "content",
                destructive=True,
            ),
        ]
    revision_prop = {
        "type": "string",
        "description": f"Revision ID from list_{singular}_revisions.",
        "x-enum-from": f"hubspot.list_{singular}_revisions",
        "x-enum-from-args": {id_field: f"$param:{id_field}"},
        "x-enum-value-path": "$.revisions[*].id",
        "x-enum-label-path": "$.revisions[*].updatedAt",
        "x-enum-depends-on": [id_field],
    }
    if "revisions" in features:
        caps += [
            _cap(
                f"hubspot.list_{singular}_revisions",
                f"List saved revisions of {_a(label)}",
                {**only, **_CMS_REVISION_PAGE},
                [id_field],
                "content",
            ),
            _cap(
                f"hubspot.get_{singular}_revision",
                f"Get one saved revision of {_a(label)}",
                {**only, "revision_id": revision_prop},
                [id_field, "revision_id"],
                "content",
            ),
        ]
    if "restore" in features:
        caps.append(
            _cap(
                f"hubspot.restore_{singular}_revision",
                f"Restore {_a(label)} to a saved revision",
                {**only, "revision_id": revision_prop},
                [id_field, "revision_id"],
                "content",
                destructive=True,
            )
        )
    if "restore_to_draft" in features:
        caps.append(
            _cap(
                f"hubspot.restore_{singular}_revision_to_draft",
                f"Copy a saved revision of {_a(label)} into its draft",
                {**only, "revision_id": revision_prop},
                [id_field, "revision_id"],
                "content",
                destructive=True,
            )
        )
    if "clone" in features:
        caps.append(
            _cap(
                f"hubspot.clone_{singular}",
                f"Copy {_a(label)} into a new draft",
                {
                    **only,
                    "clone_name": {
                        "type": "string",
                        "description": "Name for the new copy.",
                    },
                },
                [id_field],
                "content",
                destructive=True,
            )
        )
    if "schedule" in features:
        caps.append(
            _cap(
                f"hubspot.schedule_{singular}",
                f"Schedule {_a(label)} to publish at a set time",
                {
                    **only,
                    "publish_date": {
                        "type": "string",
                        "description": "When to publish, as an ISO 8601 timestamp.",
                    },
                },
                [id_field, "publish_date"],
                "content",
                destructive=True,
            )
        )
    if "ab_test" in features:
        caps += [
            _cap(
                f"hubspot.create_{singular}_ab_variation",
                f"Start an A/B test by creating a variation of {_a(label)}",
                {
                    **only,
                    "variation_name": {
                        "type": "string",
                        "description": "Name of the new variation.",
                    },
                },
                [id_field, "variation_name"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.end_{singular}_ab_test",
                f"End an A/B test on {_a(label)} and keep the winner",
                {
                    "ab_test_id": {
                        "type": "string",
                        "description": f"A/B test ID from the {label}'s abTestId field.",
                    },
                    "winner_id": {
                        **id_prop,
                        "description": f"ID of the winning {label} variation.",
                    },
                },
                ["ab_test_id", "winner_id"],
                "content",
                destructive=True,
            ),
            _cap(
                f"hubspot.rerun_{singular}_ab_test",
                f"Run a finished A/B test on {_a(label)} again",
                {
                    "ab_test_id": {
                        "type": "string",
                        "description": f"A/B test ID from the {label}'s abTestId field.",
                    },
                    "variation_id": {
                        **id_prop,
                        "description": f"ID of the {label} variation to test again.",
                    },
                },
                ["ab_test_id", "variation_id"],
                "content",
                destructive=True,
            ),
        ]
    return caps


CAPABILITIES.extend([cap for fam in _CMS_FAMILIES for cap in _cms_family(*fam)])
# ---- HubDB tables and rows ---------------------------------------------------

_HUBDB_TABLE_PROP = {
    "type": "string",
    "description": "HubDB table ID or name from list_hubdb_tables.",
    "x-enum-from": "hubspot.list_hubdb_tables",
    "x-enum-value-path": "$.tables[*].id",
    "x-enum-label-path": "$.tables[*].label",
}
_HUBDB_ROW_PROP = {
    "type": "string",
    "description": "Row ID from list_hubdb_rows.",
    "x-enum-from": "hubspot.list_hubdb_rows",
    "x-enum-from-args": {"table": "$param:table"},
    "x-enum-value-path": "$.rows[*].id",
    "x-enum-label-path": "$.rows[*].name",
    "x-enum-depends-on": ["table"],
}
_HUBDB_DRAFT_PROP = {
    "type": "boolean",
    "description": "Read the unpublished draft version instead of the live one.",
}
_HUBDB_FOREIGN_IDS_PROP = {
    "type": "boolean",
    "description": "Return foreign row IDs in foreign-key columns.",
}
_HUBDB_TABLE_ONLY = {"table": _HUBDB_TABLE_PROP}
_HUBDB_ROW_FIELDS = {
    "values": {
        "type": "object",
        "description": "Cell values keyed by column name.",
    },
    "name": {"type": "string", "description": "Row name, used for dynamic pages."},
    "path": {"type": "string", "description": "Row URL path, used for dynamic pages."},
    "child_table_id": {
        "type": "integer",
        "description": "Child table ID from list_hubdb_tables, for nested pages.",
    },
    "display_index": {
        "type": "integer",
        "description": "Row position when the table is ordered manually.",
    },
}
_HUBDB_ROW_INPUTS = {
    "type": "array",
    "items": {"type": "object"},
    "maxItems": 100,
    "description": "Up to 100 rows of {id, values, name, path}; id comes from list_hubdb_rows.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_hubdb_tables",
            "List published or draft HubDB tables, with sort and date filters",
            {
                **_PAGE_PROPS,
                **_CMS_LIST_FILTERS,
                "draft": {
                    "type": "boolean",
                    "description": "List draft tables instead of published ones.",
                },
                "content_type": {
                    "type": "string",
                    "description": "Only tables used for this content type, e.g. SITE_PAGE.",
                },
            },
            None,
            "hubdb.tables.read",
        ),
        _cap(
            "hubspot.get_hubdb_table",
            "Get a HubDB table and its columns",
            {
                **_HUBDB_TABLE_ONLY,
                "draft": _HUBDB_DRAFT_PROP,
                "archived": _ARCHIVED_PROP,
                "include_foreign_ids": _HUBDB_FOREIGN_IDS_PROP,
            },
            ["table"],
            "hubdb.tables.read",
        ),
        _cap(
            "hubspot.create_hubdb_table",
            "Create a draft HubDB table",
            {
                "definition": {
                    "type": "object",
                    "description": "Table definition with name, label, and columns.",
                }
            },
            ["definition"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_hubdb_table",
            "Change the draft of a HubDB table, e.g. its label or columns",
            {
                **_HUBDB_TABLE_ONLY,
                "changes": {
                    "type": "object",
                    "description": "Table fields to change, e.g. label or columns.",
                },
                "include_foreign_ids": _HUBDB_FOREIGN_IDS_PROP,
            },
            ["table", "changes"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_hubdb_table",
            "Archive a HubDB table",
            dict(_HUBDB_TABLE_ONLY),
            ["table"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.clone_hubdb_table",
            "Copy a HubDB table into a new draft table",
            {
                **_HUBDB_TABLE_ONLY,
                "new_name": {"type": "string", "description": "Name for the copy."},
                "new_label": {"type": "string", "description": "Label for the copy."},
                "copy_rows": {
                    "type": "boolean",
                    "description": "Copy the table's rows as well.",
                },
            },
            ["table"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.publish_hubdb_table",
            "Publish a HubDB table draft so it goes live",
            {**_HUBDB_TABLE_ONLY, "include_foreign_ids": _HUBDB_FOREIGN_IDS_PROP},
            ["table"],
            "hubdb.tables.publish",
            destructive=True,
        ),
        _cap(
            "hubspot.reset_hubdb_table_draft",
            "Discard draft changes and reset a HubDB table to the live version",
            {**_HUBDB_TABLE_ONLY, "include_foreign_ids": _HUBDB_FOREIGN_IDS_PROP},
            ["table"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.unpublish_hubdb_table",
            "Take a published HubDB table offline",
            {**_HUBDB_TABLE_ONLY, "include_foreign_ids": _HUBDB_FOREIGN_IDS_PROP},
            ["table"],
            "hubdb.tables.publish",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_hubdb_table_version",
            "Delete one saved version of a HubDB table",
            {
                **_HUBDB_TABLE_ONLY,
                "version_id": {
                    "type": "string",
                    "description": "Version number from the table's publishedVersion field.",
                },
            },
            ["table", "version_id"],
            "hubdb.tables.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_hubdb_rows",
            "List rows of a HubDB table, optionally filtered by column",
            {
                **_HUBDB_TABLE_ONLY,
                **_PAGE_PROPS,
                "draft": _HUBDB_DRAFT_PROP,
                "sort": {
                    "type": "string",
                    "description": "Column to sort by, e.g. -price for descending.",
                },
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these column names.",
                },
                "archived": _ARCHIVED_PROP,
                "filters": {
                    "type": "object",
                    "description": 'Column filters such as {"price__gt": "10"}.',
                },
            },
            ["table"],
            "hubdb.rows.read",
        ),
        _cap(
            "hubspot.get_hubdb_row",
            "Get one row of a HubDB table",
            {
                **_HUBDB_TABLE_ONLY,
                "row_id": _HUBDB_ROW_PROP,
                "draft": _HUBDB_DRAFT_PROP,
                "archived": _ARCHIVED_PROP,
            },
            ["table", "row_id"],
            "hubdb.rows.read",
        ),
        _cap(
            "hubspot.create_hubdb_row",
            "Add a row to the draft of a HubDB table",
            {**_HUBDB_TABLE_ONLY, **_HUBDB_ROW_FIELDS},
            ["table", "values"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_hubdb_row",
            "Change cells of a row in a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "row_id": _HUBDB_ROW_PROP, **_HUBDB_ROW_FIELDS},
            ["table", "row_id"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.replace_hubdb_row",
            "Replace every cell of a row in a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "row_id": _HUBDB_ROW_PROP, **_HUBDB_ROW_FIELDS},
            ["table", "row_id", "values"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_hubdb_row",
            "Permanently delete a row from a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "row_id": _HUBDB_ROW_PROP},
            ["table", "row_id"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.clone_hubdb_row",
            "Copy a row within a HubDB table draft",
            {
                **_HUBDB_TABLE_ONLY,
                "row_id": _HUBDB_ROW_PROP,
                "name": {"type": "string", "description": "Name for the copied row."},
            },
            ["table", "row_id"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_read_hubdb_rows",
            "Read up to 100 HubDB rows by ID in one call",
            {
                **_HUBDB_TABLE_ONLY,
                "ids": _ids_prop("row"),
                "draft": _HUBDB_DRAFT_PROP,
            },
            ["table", "ids"],
            "hubdb.rows.read",
        ),
        _cap(
            "hubspot.batch_create_hubdb_rows",
            "Add up to 100 rows to a HubDB table draft",
            {
                **_HUBDB_TABLE_ONLY,
                "inputs": {
                    **_HUBDB_ROW_INPUTS,
                    "description": "Up to 100 rows of {values, name, path} to add.",
                },
            },
            ["table", "inputs"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_update_hubdb_rows",
            "Change cells of up to 100 rows in a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "inputs": _HUBDB_ROW_INPUTS},
            ["table", "inputs"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_replace_hubdb_rows",
            "Replace up to 100 rows in a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "inputs": _HUBDB_ROW_INPUTS},
            ["table", "inputs"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_clone_hubdb_rows",
            "Copy up to 100 rows within a HubDB table draft",
            {
                **_HUBDB_TABLE_ONLY,
                "inputs": {
                    **_HUBDB_ROW_INPUTS,
                    "description": "Up to 100 objects of {id, name}; id comes from list_hubdb_rows.",
                },
            },
            ["table", "inputs"],
            "hubdb.rows.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_purge_hubdb_rows",
            "Permanently delete up to 100 rows from a HubDB table draft",
            {**_HUBDB_TABLE_ONLY, "ids": _ids_prop("row")},
            ["table", "ids"],
            "hubdb.rows.write",
            destructive=True,
        ),
    ]
)
# ---- Website: URL redirects, domains, content audit, site search ------------

_URL_REDIRECT_ID_PROP = {
    "type": "string",
    "description": "URL redirect ID from a prior list_url_redirects result.",
    "x-enum-from": "hubspot.list_url_redirects",
    "x-enum-value-path": "$.url_redirects[*].id",
    "x-enum-label-path": "$.url_redirects[*].routePrefix",
}
_URL_REDIRECT_FIELDS = {
    "route_prefix": {
        "type": "string",
        "description": "Path or URL to redirect from, e.g. /old-page.",
    },
    "destination": {
        "type": "string",
        "description": "Path or URL to send visitors to, e.g. /new-page.",
    },
    "redirect_style": {
        "type": "integer",
        "enum": [301, 302],
        "description": "301 for a permanent redirect, 302 for a temporary one.",
    },
    "precedence": {
        "type": "integer",
        "description": "Order among matching redirects; lower runs first.",
    },
    "is_only_after_not_found": {
        "type": "boolean",
        "description": "Redirect only when the original page returns 404.",
    },
    "is_match_full_url": {
        "type": "boolean",
        "description": "Match the full URL including the domain.",
    },
    "is_match_query_string": {
        "type": "boolean",
        "description": "Require the query string to match as well.",
    },
    "is_pattern": {
        "type": "boolean",
        "description": "Treat route_prefix as a flexible pattern with wildcards.",
    },
    "is_protocol_agnostic": {
        "type": "boolean",
        "description": "Match both http and https.",
    },
    "is_trailing_slash_optional": {
        "type": "boolean",
        "description": "Match with or without a trailing slash.",
    },
}
_DOMAIN_ID_PROP = {
    "type": "string",
    "description": "Domain ID from a prior list_domains result.",
    "x-enum-from": "hubspot.list_domains",
    "x-enum-value-path": "$.domains[*].id",
    "x-enum-label-path": "$.domains[*].domain",
}
_STR_ARRAY = {"type": "array", "items": {"type": "string"}}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.list_url_redirects",
            "List website URL redirects",
            {
                **_PAGE_PROPS,
                **_CMS_LIST_FILTERS,
            },
            None,
            "content",
        ),
        _cap(
            "hubspot.get_url_redirect",
            "Get a website URL redirect by ID",
            {"url_redirect_id": _URL_REDIRECT_ID_PROP},
            ["url_redirect_id"],
            "content",
        ),
        _cap(
            "hubspot.create_url_redirect",
            "Create a website URL redirect; it takes effect at once",
            dict(_URL_REDIRECT_FIELDS),
            ["route_prefix", "destination", "redirect_style"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.update_url_redirect",
            "Change a website URL redirect",
            {"url_redirect_id": _URL_REDIRECT_ID_PROP, **_URL_REDIRECT_FIELDS},
            ["url_redirect_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_url_redirect",
            "Delete a website URL redirect",
            {"url_redirect_id": _URL_REDIRECT_ID_PROP},
            ["url_redirect_id"],
            "content",
            destructive=True,
        ),
        _cap(
            "hubspot.list_domains",
            "List domains connected to the HubSpot account",
            {**_PAGE_PROPS, **_CMS_LIST_FILTERS},
            None,
            "cms.domains.read",
        ),
        _cap(
            "hubspot.get_domain",
            "Get a connected domain and its usage and SSL settings",
            {"domain_id": _DOMAIN_ID_PROP},
            ["domain_id"],
            "cms.domains.read",
        ),
        _cap(
            "hubspot.list_content_audit_logs",
            "List changes made to CMS content, such as page publishes and edits",
            {
                **_PAGE_PROPS,
                "before": {
                    "type": "string",
                    "description": "Cursor for the previous page.",
                },
                "event_types": {
                    **_STR_ARRAY,
                    "description": "Only these event types, e.g. CREATED or PUBLISHED.",
                },
                "object_types": {
                    **_STR_ARRAY,
                    "description": "Only these content types, e.g. BLOG_POST or LANDING_PAGE.",
                },
                "object_ids": {
                    **_STR_ARRAY,
                    "description": "Only these content IDs, from list_site_pages or similar.",
                },
                "user_ids": {
                    **_STR_ARRAY,
                    "description": "Only changes by these user IDs, from list_users.",
                },
                "sort": {
                    **_STR_ARRAY,
                    "description": "Sort fields, e.g. -timestamp for newest first.",
                },
            },
            None,
            "content",
        ),
        _cap(
            "hubspot.search_site_content",
            "Search published website pages, blog posts, and knowledge articles",
            {
                "query": {"type": "string", "description": "Text to search for."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Results per page, 1 to 100.",
                },
                "offset": {
                    "type": "integer",
                    "description": "Results to skip, for paging.",
                },
                "content_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "LANDING_PAGE",
                            "BLOG_POST",
                            "SITE_PAGE",
                            "KNOWLEDGE_ARTICLE",
                            "LISTING_PAGE",
                            "STRUCTURED_CONTENT",
                        ],
                    },
                    "description": "Only these content types.",
                },
                "language": {
                    **_CMS_LANGUAGE_PROP,
                    "description": "Only content in this language, e.g. en.",
                },
                "domains": {
                    **_STR_ARRAY,
                    "description": "Only content on these domains.",
                },
                "path_prefixes": {
                    **_STR_ARRAY,
                    "description": "Only URLs starting with these paths, e.g. /blog.",
                },
                "properties": {
                    **_STR_ARRAY,
                    "description": "Only match in these fields, e.g. title or html.",
                },
                "blog_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Only posts in these blogs, from list_blogs.",
                },
                "table_id": {
                    "type": "integer",
                    "description": "Only dynamic pages from this HubDB table.",
                },
                "hubdb_query": {
                    "type": "string",
                    "description": "HubDB filter for dynamic page rows, e.g. city=Oslo.",
                },
                "match_prefix": {
                    "type": "boolean",
                    "description": "Match words that start with the query text.",
                },
                "autocomplete": {
                    "type": "boolean",
                    "description": "Return autocomplete-style results.",
                },
                "length": {
                    "type": "string",
                    "enum": ["SHORT", "LONG"],
                    "description": "Length of the result snippet.",
                },
                "popularity_boost": {
                    "type": "number",
                    "description": "Weight given to page popularity in ranking.",
                },
                "boost_limit": {
                    "type": "number",
                    "description": "Cap on the combined ranking boost.",
                },
                "boost_recent": {
                    "type": "string",
                    "description": "Favor recent content in this window, e.g. 10d.",
                },
                "analytics": {
                    "type": "boolean",
                    "description": "Count this search in site search analytics.",
                },
            },
            ["query"],
            "content",
        ),
        _cap(
            "hubspot.get_indexed_content",
            "Get the search index fields stored for one page or post",
            {
                "content_id": {
                    "type": "string",
                    "description": "Page, post, or article ID from search_site_content.",
                },
                "content_type": {
                    "type": "string",
                    "enum": [
                        "LANDING_PAGE",
                        "BLOG_POST",
                        "SITE_PAGE",
                        "KNOWLEDGE_ARTICLE",
                        "LISTING_PAGE",
                    ],
                    "description": "Type of the content.",
                },
            },
            ["content_id"],
            "content",
        ),
    ]
)


# ---- Marketing events by external ID and in batches -------------------------

_EXT_EVENT_REQ = ["external_event_id", "external_account_id"]


def _mev_inputs(desc):
    return {
        "type": "array",
        "items": {"type": "object"},
        "maxItems": 100,
        "description": desc,
    }


CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_external_marketing_event",
            "Get a marketing event by its external app account and event IDs",
            dict(_EXTERNAL_EVENT_PROPS),
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.upsert_external_marketing_event",
            "Create or replace a marketing event keyed by its external event ID",
            {
                **_EXTERNAL_EVENT_PROPS,
                **_EVENT_FIELDS,
                "event_completed": {
                    "type": "boolean",
                    "description": "Mark the event as already finished.",
                },
            },
            [*_EXT_EVENT_REQ, "event_name", "event_organizer"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.update_external_marketing_event",
            "Change details of a marketing event found by external IDs",
            {**_EXTERNAL_EVENT_PROPS, **_EVENT_FIELDS},
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.delete_external_marketing_event",
            "Delete a marketing event found by external IDs",
            dict(_EXTERNAL_EVENT_PROPS),
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_upsert_marketing_events",
            "Create or update up to 100 marketing events keyed by external IDs",
            {
                "inputs": _mev_inputs(
                    "Up to 100 events with externalAccountId, externalEventId, eventName."
                )
            },
            ["inputs"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_update_marketing_events",
            "Change up to 100 marketing events by object ID in one call",
            {
                "inputs": _mev_inputs(
                    "Up to 100 objects with objectId plus fields to change, e.g. eventName."
                )
            },
            ["inputs"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_archive_marketing_events",
            "Delete up to 100 marketing events by object ID in one call",
            {"ids": _ids_prop("marketing event")},
            ["ids"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.batch_delete_external_marketing_events",
            "Delete up to 100 marketing events by external IDs in one call",
            {
                "inputs": _mev_inputs(
                    "Up to 100 objects of {appId, externalAccountId, externalEventId}."
                )
            },
            ["inputs"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.record_external_marketing_event_attendance",
            "Record contacts as registered, attended, or cancelled by external IDs",
            {
                **_EXTERNAL_EVENT_PROPS,
                "state": _ATTENDANCE_STATE_PROP,
                "contact_ids": _ids_prop("contact"),
                "interaction_date_time": {
                    "type": "integer",
                    "description": "When it happened as Unix time in milliseconds.",
                },
            },
            [*_EXT_EVENT_REQ, "state", "contact_ids"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.record_external_marketing_event_attendance_by_email",
            "Record attendance by email and external IDs; creates missing contacts",
            {
                **_EXTERNAL_EVENT_PROPS,
                "state": _ATTENDANCE_STATE_PROP,
                "emails": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Up to 100 attendee email addresses.",
                },
                "interaction_date_time": {
                    "type": "integer",
                    "description": "When it happened as Unix time in milliseconds.",
                },
            },
            [*_EXT_EVENT_REQ, "state", "emails"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_external_marketing_event_lists",
            "List the contact lists linked to a marketing event by external IDs",
            dict(_EXTERNAL_EVENT_PROPS),
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.write",
        ),
        _cap(
            "hubspot.add_external_marketing_event_list",
            "Link a contact list to a marketing event found by external IDs",
            {**_EXTERNAL_EVENT_PROPS, "list_id": _LIST_ID_PROP},
            [*_EXT_EVENT_REQ, "list_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.remove_external_marketing_event_list",
            "Unlink a contact list from a marketing event found by external IDs",
            {**_EXTERNAL_EVENT_PROPS, "list_id": _LIST_ID_PROP},
            [*_EXT_EVENT_REQ, "list_id"],
            "crm.objects.marketing_events.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_external_marketing_event_participation",
            "Get participation counts for a marketing event by external IDs",
            dict(_EXTERNAL_EVENT_PROPS),
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.read",
        ),
        _cap(
            "hubspot.list_external_marketing_event_participations",
            "List each contact's participation in an event by external IDs",
            {
                **_EXTERNAL_EVENT_PROPS,
                **_PAGE_PROPS,
                "state": _PARTICIPATION_STATE_PROP,
                "contact_identifier": {
                    "type": "string",
                    "description": "Only this contact, by email or contact ID.",
                },
            },
            _EXT_EVENT_REQ,
            "crm.objects.marketing_events.read",
        ),
    ]
)


# ---- Files by path and async folder updates ----------------------------------

_FILE_PATH_PROP = {
    "type": "string",
    "description": "File manager path, e.g. /docs/price-list.pdf.",
}
_FOLDER_PATH_PROP = {
    "type": "string",
    "description": "File manager folder path, e.g. /docs/2026.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_file_by_path",
            "Get a file or folder from the file manager by its path",
            {
                "path": _FILE_PATH_PROP,
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these fields, e.g. url or size.",
                },
            },
            ["path"],
            "files.read",
        ),
        _cap(
            "hubspot.get_file_folder_by_path",
            "Get a file manager folder by its path",
            {"folder_path": _FOLDER_PATH_PROP},
            ["folder_path"],
            "files.read",
        ),
        _cap(
            "hubspot.delete_file_folder_by_path",
            "Delete a file manager folder by its path",
            {"folder_path": _FOLDER_PATH_PROP},
            ["folder_path"],
            "files.delete",
            destructive=True,
        ),
        _cap(
            "hubspot.update_file_folder_async",
            "Rename or move a large folder in the background; returns a task ID",
            {
                "folder_id": _FILE_FOLDER_ID_PROP,
                "name": {"type": "string", "description": "New folder name."},
                "parent_folder_id": {
                    "type": "integer",
                    "description": "Folder to move into, from search_file_folders.",
                },
            },
            ["folder_id"],
            "files.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_file_folder_update_status",
            "Check progress of a background folder update",
            {
                "task_id": {
                    "type": "string",
                    "description": "Task ID returned by update_file_folder_async.",
                }
            },
            ["task_id"],
            "files.read",
        ),
    ]
)


# ---- Lists, conversations, pipelines, and schemas (extended) ----------------

_LIST_RECORD_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 100000,
    "description": "Record IDs from a prior list or search result.",
}

CAPABILITIES.extend(
    [
        _cap(
            "hubspot.get_lists_by_ids",
            "Get several lists at once by list ID",
            {
                "list_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Up to 100 list IDs from search_lists.",
                },
                "include_filters": _INCLUDE_FILTERS_PROP,
            },
            ["list_ids"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.get_list_id_for_legacy_id",
            "Translate a legacy contact list ID into its current list ID",
            {
                "legacy_list_id": {
                    "type": "string",
                    "description": "List ID from the legacy v1 lists API or an old URL.",
                }
            },
            ["legacy_list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.batch_get_list_ids_for_legacy_ids",
            "Translate up to 10,000 legacy contact list IDs into current list IDs",
            {
                "legacy_list_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 10000,
                    "description": "List IDs from the legacy v1 lists API.",
                }
            },
            ["legacy_list_ids"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.batch_read_record_list_memberships",
            "List the lists each of up to 100 records belongs to",
            {
                "records": {
                    "type": "array",
                    "items": {"type": "object"},
                    "maxItems": 100,
                    "description": "Up to 100 objects of {objectTypeId, recordId}, e.g. 0-1 and 101.",
                }
            },
            ["records"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.update_list_members",
            "Add and remove records in a manual or snapshot list in one call",
            {
                "list_id": _LIST_ID_PROP,
                "add_record_ids": {
                    **_LIST_RECORD_IDS,
                    "description": "Record IDs to add, from a prior list or search result.",
                },
                "remove_record_ids": {
                    **_LIST_RECORD_IDS,
                    "description": "Record IDs to remove, from list_list_memberships.",
                },
            },
            ["list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.list_list_memberships_by_join_order",
            "List the record IDs in a list in the order they joined",
            {
                "list_id": _LIST_ID_PROP,
                "limit": {
                    **_LIMIT_PROP,
                    "maximum": 250,
                    "description": "Maximum records per page (HubSpot caps at 250).",
                },
                "after": _AFTER_PROP,
                "before": {
                    "type": "string",
                    "description": "Cursor for the previous page.",
                },
            },
            ["list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.get_list_conversion",
            "Get when an active list is scheduled to become a static list",
            {"list_id": _LIST_ID_PROP},
            ["list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.schedule_list_conversion",
            "Schedule an active list to freeze into a static list",
            {
                "list_id": _LIST_ID_PROP,
                "conversion_type": {
                    "type": "string",
                    "enum": ["CONVERSION_DATE", "INACTIVITY"],
                    "description": "Convert on a set date or after a period of inactivity.",
                },
                "date": {
                    "type": "string",
                    "description": "Conversion date as YYYY-MM-DD, for CONVERSION_DATE.",
                },
                "offset": {
                    "type": "integer",
                    "description": "Inactive time units before converting, for INACTIVITY.",
                },
                "time_unit": {
                    "type": "string",
                    "enum": ["DAY", "WEEK", "MONTH"],
                    "description": "Unit for offset, for INACTIVITY.",
                },
            },
            ["list_id", "conversion_type"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.cancel_list_conversion",
            "Cancel a scheduled active-to-static list conversion",
            {"list_id": _LIST_ID_PROP},
            ["list_id"],
            "crm.lists.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_list_size_history",
            "Get daily size and edit history of a list between two dates",
            {
                "list_id": _LIST_ID_PROP,
                "start_date": {
                    "type": "string",
                    "description": "Range start as YYYY-MM-DD.",
                },
                "end_date": {
                    "type": "string",
                    "description": "Range end as YYYY-MM-DD.",
                },
            },
            ["list_id"],
            "crm.lists.read",
        ),
        _cap(
            "hubspot.assign_conversation",
            "Assign a Conversations Inbox thread to a user",
            {
                "thread_id": _thread_id_prop(),
                "actor_id": {
                    **_ACTOR_ID_PROP,
                    "description": "Agent actor ID such as A-123, from batch_get_actors.",
                },
            },
            ["thread_id", "actor_id"],
            "conversations.write",
            destructive=True,
        ),
        _cap(
            "hubspot.unassign_conversation",
            "Remove the assignee from a Conversations Inbox thread",
            {"thread_id": _thread_id_prop()},
            ["thread_id"],
            "conversations.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_export",
            "Get details of an export such as its name, state, and record count",
            {
                "export_id": {
                    "type": "string",
                    "description": "Export ID from the start_export result.",
                }
            },
            ["export_id"],
            "crm.export",
        ),
        _cap(
            "hubspot.replace_form",
            "Replace a form's whole definition; fields left out are removed",
            {
                "form_id": _FORM_ID_PROP,
                "form": {
                    "type": "object",
                    "description": "Full form definition from get_form, with your changes.",
                },
            },
            ["form_id", "form"],
            "forms",
            destructive=True,
        ),
        _cap(
            "hubspot.replace_pipeline",
            "Replace a pipeline and all its stages; stages left out are deleted",
            {
                **_DEAL_PIPELINE_REF,
                "label": {
                    "type": "string",
                    "description": "Display name of the pipeline.",
                },
                "display_order": {
                    "type": "integer",
                    "description": "Position among pipelines; lower shows first.",
                },
                "stages": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Every stage as {label, display_order, metadata} in board order.",
                },
                "validate_references": {
                    "type": "boolean",
                    "description": "Fail if a removed stage is used by workflows or other references.",
                },
                "validate_stage_usage": {
                    "type": "boolean",
                    "description": "Fail if a removed stage still has records in it.",
                },
            },
            ["objectType", "pipeline_id", "label", "stages"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.replace_pipeline_stage",
            "Replace every field of a pipeline stage",
            {
                **_DEAL_PIPELINE_REF,
                "stage_id": _STAGE_ID_PROP,
                "label": {
                    "type": "string",
                    "description": "Display name of the stage.",
                },
                "display_order": {
                    "type": "integer",
                    "description": "Position in the pipeline.",
                },
                "metadata": _STAGE_METADATA_PROP,
            },
            ["objectType", "pipeline_id", "stage_id", "label"],
            "crm.schemas.deals.write",
            destructive=True,
        ),
        _cap(
            "hubspot.get_pipeline_stage_audit",
            "List the change history of one pipeline stage",
            {**_PIPELINE_REF, "stage_id": _STAGE_ID_PROP},
            ["objectType", "pipeline_id", "stage_id"],
            "crm.objects.deals.read",
        ),
        _cap(
            "hubspot.batch_read_schemas",
            "Get up to 100 custom object schemas in one call",
            {
                "object_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Custom object type IDs such as 2-123456, from list_schemas.",
                },
                "include_properties": {
                    "type": "boolean",
                    "description": "Include property definitions.",
                },
                "include_associations": {
                    "type": "boolean",
                    "description": "Include association definitions.",
                },
                "include_audit_metadata": {
                    "type": "boolean",
                    "description": "Include who created and changed each schema.",
                },
            },
            ["object_types"],
            "crm.schemas.custom.read",
        ),
    ]
)


# ---- Scope options for extended capabilities --------------------------------

_EXTENDED_SCOPE_LABELS = {
    "oauth": "Read account and token details",
    "e-commerce": "Read and write products and line items",
    "crm.objects.quotes.read": "Read quotes",
    "crm.objects.quotes.write": "Create and modify quotes",
    "crm.objects.leads.read": "Read leads",
    "crm.objects.leads.write": "Create and modify leads",
    "crm.objects.invoices.read": "Read invoices",
    "crm.objects.invoices.write": "Create and modify invoices",
    "crm.objects.orders.read": "Read orders",
    "crm.objects.orders.write": "Create and modify orders",
    "crm.objects.carts.read": "Read carts",
    "crm.objects.carts.write": "Create and modify carts",
    "crm.objects.goals.read": "Read goals",
    "crm.objects.feedback_submissions.read": "Read feedback submissions",
    "crm.objects.custom.read": "Read custom object records",
    "crm.objects.custom.write": "Create and modify custom object records",
    "crm.schemas.contacts.write": "Create and modify CRM properties for any object type",
    "crm.schemas.deals.write": "Create and modify deal pipelines and stages",
    "crm.schemas.custom.read": "Read custom object schemas",
    "crm.schemas.custom.write": "Create and modify custom object schemas",
    "crm.lists.read": "Read lists",
    "crm.lists.write": "Create and modify lists",
    "crm.import": "Manage CRM imports",
    "crm.export": "Export CRM records",
    "conversations.write": "Reply to and manage Conversations Inbox threads",
    "settings.users.read": "Read users and roles",
    "settings.users.write": "Add, change, and remove users",
    "settings.users.teams.read": "Read teams",
    "business_units_view.read": "Read business units",
    "forms": "Read and manage forms and submissions",
    "content": "Read and manage marketing emails, blogs, and website pages",
    "transactional-email": "Send transactional emails",
    "marketing.campaigns.read": "Read marketing campaigns",
    "marketing.campaigns.write": "Create and modify marketing campaigns",
    "communication_preferences.read": "Read email subscription preferences",
    "communication_preferences.write": "Change email subscription preferences",
    "automation": "Read and manage workflows",
    "automation.sequences.read": "Read sequences and enrollments",
    "automation.sequences.enrollments.write": "Enroll contacts in sequences",
    "files.read": "Read file manager files",
    "files.write": "Upload and manage file manager files",
    "files.delete": "Delete file manager files",
    "scheduler.meetings.meeting-link.read": "Read meeting scheduler links",
    "crm.objects.appointments.read": "Read appointments",
    "crm.objects.appointments.write": "Create and modify appointments",
    "crm.objects.courses.read": "Read courses",
    "crm.objects.courses.write": "Create and modify courses",
    "crm.objects.listings.read": "Read listings",
    "crm.objects.listings.write": "Create and modify listings",
    "crm.objects.services.read": "Read services",
    "crm.objects.services.write": "Create and modify services",
    "crm.objects.projects.read": "Read projects",
    "crm.objects.projects.write": "Create and modify projects",
    "crm.objects.line_items.read": "Read quote discounts, fees, and taxes",
    "crm.objects.line_items.write": "Create and modify quote discounts, fees, and taxes",
    "crm.objects.commercepayments.read": "Read payments",
    "crm.objects.commercepayments.write": "Create and modify commerce payments",
    "crm.objects.subscriptions.read": "Read commerce subscriptions",
    "crm.objects.subscriptions.write": "Change, pause, and cancel commerce subscriptions",
    "crm.objects.users.read": "Read CRM user records",
    "crm.objects.users.write": "Modify CRM user records",
    "crm.objects.partner-clients.read": "Read partner clients",
    "crm.objects.partner-clients.write": "Modify partner clients",
    "crm.objects.partner-services.read": "Read partner services",
    "crm.objects.partner-services.write": "Modify partner services",
    "crm.dealsplits.read_write": "Read and change deal splits",
    "tax_rates.read": "Read tax rates",
    "marketing-email": "Publish and send marketing emails",
    "marketing.campaigns.revenue.read": "Read campaign revenue attribution",
    "crm.objects.marketing_events.read": "Read marketing events",
    "crm.objects.marketing_events.write": "Create and manage marketing events",
    "communication_preferences.read_write": "Read and change subscription preferences",
    "communication_preferences.statuses.batch.read": "Read subscription statuses in bulk",
    "communication_preferences.statuses.batch.write": "Change subscription statuses in bulk",
    "analytics.behavioral_events.send": "Send custom behavioral events",
    "behavioral_events.event_definitions.read_write": "Manage custom event definitions",
    "settings.currencies.read": "Read currencies and exchange rates",
    "settings.currencies.write": "Change currencies and exchange rates",
    "account-info.security.read": "Read audit logs and security activity",
    "hubdb.tables.read": "Read HubDB tables",
    "hubdb.tables.write": "Create and manage HubDB tables",
    "hubdb.tables.publish": "Publish and unpublish HubDB tables",
    "hubdb.rows.read": "Read HubDB rows",
    "hubdb.rows.write": "Create and manage HubDB rows",
    "cms.domains.read": "Read connected website domains",
}


def _register_extended_scope_options():
    by_scope = {opt["scope"]: opt for opt in _SCOPE_OPTIONS}
    for cap in CAPABILITIES[_BUILTIN_COUNT:]:
        for scope in cap["required_scopes"]:
            opt = by_scope.get(scope)
            if opt is None:
                opt = {
                    "scope": scope,
                    "label": _EXTENDED_SCOPE_LABELS[scope],
                    "capabilities": [],
                    "default": False,
                }
                _SCOPE_OPTIONS.append(opt)
                by_scope[scope] = opt
            if cap["capability_id"] not in opt["capabilities"]:
                opt["capabilities"].append(cap["capability_id"])


_register_extended_scope_options()
