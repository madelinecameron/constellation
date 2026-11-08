"""Intercom capability declarations.

Intercom OAuth does not negotiate scopes per-authorize-request — every
issued token inherits every permission configured for the app in the
Developer Hub. The ``scope_options`` list below maps each Intercom
permission label to the capabilities it enables so operators know what to
turn on in the Hub. ``required_scopes`` are advisory only; the gateway
does not gate on them at runtime.
"""

# Intercom Hub permission labels (treated as scope identifiers locally so the
# capability catalog can render a coherent picker, even though Intercom
# itself doesn't accept them in the authorize URL).
SCOPE_READ_CONVERSATIONS = "read_conversations"
SCOPE_WRITE_CONVERSATIONS = "write_conversations"
SCOPE_READ_USERS = "read_users"
SCOPE_WRITE_USERS = "write_users"
SCOPE_READ_TAGS = "read_tags"
SCOPE_WRITE_TAGS = "write_tags"
SCOPE_READ_ADMINS = "read_admins"
SCOPE_READ_TEAMS = "read_teams"
SCOPE_READ_ARTICLES = "read_articles"
SCOPE_READ_TICKETS = "read_tickets"
SCOPE_WRITE_TICKETS = "write_tickets"
SCOPE_READ_COMPANIES = "read_companies"
SCOPE_WRITE_COMPANIES = "write_companies"
SCOPE_WRITE_ADMINS = "write_admins"
SCOPE_WRITE_ARTICLES = "write_articles"
SCOPE_READ_INTERNAL_ARTICLES = "read_internal_articles"
SCOPE_WRITE_INTERNAL_ARTICLES = "write_internal_articles"
SCOPE_READ_NEWS = "read_news"
SCOPE_WRITE_NEWS = "write_news"
SCOPE_READ_DATA_ATTRIBUTES = "read_data_attributes"
SCOPE_WRITE_DATA_ATTRIBUTES = "write_data_attributes"
SCOPE_READ_EVENTS = "read_events"
SCOPE_WRITE_EVENTS = "write_events"
SCOPE_READ_CUSTOM_OBJECTS = "read_custom_objects"
SCOPE_WRITE_CUSTOM_OBJECTS = "write_custom_objects"
SCOPE_EXPORT_CONTENT = "export_content_data"
SCOPE_PHONE_REDIRECTS = "phone_call_redirects"
SCOPE_READ_AI_CONTENT = "read_ai_content"
SCOPE_WRITE_AI_CONTENT = "write_ai_content"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_READ_ADMINS,
        "label": "Read teammates (admins)",
        "capabilities": [
            "intercom.list_admins",
            "intercom.get_me",
            "intercom.get_admin",
            "intercom.list_admin_activity_logs",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_READ_TEAMS,
        "label": "Read teams",
        "capabilities": ["intercom.list_teams", "intercom.get_team"],
        "default": True,
    },
    {
        "scope": SCOPE_READ_CONVERSATIONS,
        "label": "Read conversations",
        "capabilities": [
            "intercom.list_conversations",
            "intercom.search_conversations",
            "intercom.get_conversation",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_WRITE_CONVERSATIONS,
        "label": "Reply, assign, close, and send outbound messages",
        "capabilities": [
            "intercom.reply_conversation",
            "intercom.add_note",
            "intercom.assign_conversation",
            "intercom.close_conversation",
            "intercom.tag_conversation",
            "intercom.send_outbound_message",
            "intercom.create_conversation",
            "intercom.update_conversation",
            "intercom.delete_conversation",
            "intercom.redact_conversation_part",
            "intercom.attach_conversation_contact",
            "intercom.detach_conversation_contact",
            "intercom.convert_conversation_to_ticket",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_READ_USERS,
        "label": "Read contacts (users and leads)",
        "capabilities": [
            "intercom.search_contacts",
            "intercom.get_contact",
            "intercom.list_segments",
            "intercom.get_segment",
            "intercom.list_contacts",
            "intercom.find_contact_by_external_id",
            "intercom.list_contact_companies",
            "intercom.list_contact_notes",
            "intercom.get_note",
            "intercom.list_contact_segments",
            "intercom.list_contact_tags",
            "intercom.list_subscription_types",
            "intercom.list_contact_subscriptions",
            "intercom.list_company_contacts",
            "intercom.get_visitor",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_WRITE_USERS,
        "label": "Create and edit contacts",
        "capabilities": [
            "intercom.update_contact",
            "intercom.create_contact",
            "intercom.delete_contact",
            "intercom.merge_contacts",
            "intercom.archive_contact",
            "intercom.unarchive_contact",
            "intercom.block_contact",
            "intercom.attach_contact_company",
            "intercom.detach_contact_company",
            "intercom.create_contact_note",
            "intercom.tag_contact",
            "intercom.untag_contact",
            "intercom.tag_contacts_bulk",
            "intercom.add_contact_subscription",
            "intercom.remove_contact_subscription",
            "intercom.update_visitor",
            "intercom.convert_visitor",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_READ_TAGS,
        "label": "Read workspace tags",
        "capabilities": [
            "intercom.list_tags",
            "intercom.get_tag",
            "intercom.list_contact_tags",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_WRITE_TAGS,
        "label": "Create, delete, and apply workspace tags",
        "capabilities": [
            "intercom.tag_conversation",
            "intercom.create_or_update_tag",
            "intercom.delete_tag",
            "intercom.tag_contact",
            "intercom.untag_contact",
            "intercom.tag_contacts_bulk",
            "intercom.tag_companies",
            "intercom.tag_ticket",
            "intercom.untag_ticket",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_READ_ARTICLES,
        "label": "Read Help Center articles",
        "capabilities": [
            "intercom.search_articles",
            "intercom.list_articles",
            "intercom.get_article",
            "intercom.list_help_centers",
            "intercom.get_help_center",
            "intercom.list_collections",
            "intercom.get_collection",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_TICKETS,
        "label": "Read tickets",
        "capabilities": [
            "intercom.list_tickets",
            "intercom.get_ticket",
            "intercom.list_ticket_types",
            "intercom.search_tickets",
            "intercom.list_ticket_states",
            "intercom.get_ticket_type",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_TICKETS,
        "label": "Create and update tickets",
        "capabilities": [
            "intercom.create_ticket",
            "intercom.update_ticket",
            "intercom.reply_ticket",
            "intercom.delete_ticket",
            "intercom.tag_ticket",
            "intercom.untag_ticket",
            "intercom.convert_conversation_to_ticket",
            "intercom.create_ticket_type",
            "intercom.update_ticket_type",
            "intercom.create_ticket_type_attribute",
            "intercom.update_ticket_type_attribute",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_COMPANIES,
        "label": "Read companies",
        "capabilities": [
            "intercom.list_companies",
            "intercom.get_company",
            "intercom.find_company",
            "intercom.scroll_companies",
            "intercom.list_company_contacts",
            "intercom.list_company_segments",
            "intercom.list_contact_companies",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_COMPANIES,
        "label": "Create, update, delete, and tag companies",
        "capabilities": [
            "intercom.create_or_update_company",
            "intercom.update_company",
            "intercom.delete_company",
            "intercom.tag_companies",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_ADMINS,
        "label": "Change teammate away status",
        "capabilities": ["intercom.set_admin_away"],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_ARTICLES,
        "label": "Create and edit Help Center articles and collections",
        "capabilities": [
            "intercom.create_article",
            "intercom.update_article",
            "intercom.delete_article",
            "intercom.create_collection",
            "intercom.update_collection",
            "intercom.delete_collection",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_INTERNAL_ARTICLES,
        "label": "Read internal (teammate-only) articles",
        "capabilities": [
            "intercom.list_internal_articles",
            "intercom.get_internal_article",
            "intercom.search_internal_articles",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_INTERNAL_ARTICLES,
        "label": "Create, edit, and delete internal articles",
        "capabilities": [
            "intercom.create_internal_article",
            "intercom.update_internal_article",
            "intercom.delete_internal_article",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_NEWS,
        "label": "Read News items and newsfeeds",
        "capabilities": [
            "intercom.list_news_items",
            "intercom.get_news_item",
            "intercom.list_newsfeeds",
            "intercom.get_newsfeed",
            "intercom.list_newsfeed_items",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_NEWS,
        "label": "Create, edit, and delete News items",
        "capabilities": [
            "intercom.create_news_item",
            "intercom.update_news_item",
            "intercom.delete_news_item",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_DATA_ATTRIBUTES,
        "label": "Read data attribute definitions",
        "capabilities": ["intercom.list_data_attributes"],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_DATA_ATTRIBUTES,
        "label": "Create and update data attribute definitions",
        "capabilities": [
            "intercom.create_data_attribute",
            "intercom.update_data_attribute",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_EVENTS,
        "label": "Read data events",
        "capabilities": ["intercom.list_data_events"],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_EVENTS,
        "label": "Submit data events",
        "capabilities": [
            "intercom.submit_data_event",
            "intercom.create_data_event_summaries",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_READ_CUSTOM_OBJECTS,
        "label": "Read custom object instances",
        "capabilities": [
            "intercom.find_custom_object_instance",
            "intercom.get_custom_object_instance",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_CUSTOM_OBJECTS,
        "label": "Create, update, and delete custom object instances",
        "capabilities": [
            "intercom.upsert_custom_object_instance",
            "intercom.delete_custom_object_instance",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EXPORT_CONTENT,
        "label": "Export message content data",
        "capabilities": [
            "intercom.create_data_export",
            "intercom.get_data_export",
            "intercom.cancel_data_export",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PHONE_REDIRECTS,
        "label": "Redirect phone callers to Messenger by SMS",
        "capabilities": ["intercom.create_phone_call_redirect"],
        "default": False,
    },
    {
        "scope": SCOPE_READ_AI_CONTENT,
        "label": "Read AI content sources and external pages",
        "capabilities": [
            "intercom.list_content_import_sources",
            "intercom.get_content_import_source",
            "intercom.list_external_pages",
            "intercom.get_external_page",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_WRITE_AI_CONTENT,
        "label": "Manage AI content sources and external pages",
        "capabilities": [
            "intercom.create_content_import_source",
            "intercom.update_content_import_source",
            "intercom.delete_content_import_source",
            "intercom.create_external_page",
            "intercom.update_external_page",
            "intercom.delete_external_page",
        ],
        "default": False,
    },
]


_PER_PAGE = {"type": "integer", "minimum": 1, "maximum": 150, "default": 50}


_ADMIN_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_admins",
    "x-enum-value-path": "$.admins[*].id",
    "x-enum-label-path": "$.admins[*].name",
}

_TEAM_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_teams",
    "x-enum-value-path": "$.teams[*].id",
    "x-enum-label-path": "$.teams[*].name",
}

_CONVERSATION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_conversations",
    "x-enum-value-path": "$.conversations[*].id",
    "x-enum-label-path": "$.conversations[*].id",
    "x-enum-has-more-path": "$.pages.next.starting_after",
}

_TAG_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_tags",
    "x-enum-value-path": "$.tags[*].id",
    "x-enum-label-path": "$.tags[*].name",
}

_CONTACT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.search_contacts",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].email",
}

_TICKET_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_tickets",
    "x-enum-value-path": "$.tickets[*].id",
    "x-enum-label-path": "$.tickets[*].id",
    "x-enum-has-more-path": "$.pages.next.starting_after",
}

_TICKET_TYPE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_ticket_types",
    "x-enum-value-path": "$.ticket_types[*].id",
    "x-enum-label-path": "$.ticket_types[*].name",
}

_COMPANY_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_companies",
    "x-enum-value-path": "$.companies[*].id",
    "x-enum-label-path": "$.companies[*].name",
}

_ARTICLE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_articles",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].title",
}

_SEGMENT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_segments",
    "x-enum-value-path": "$.segments[*].id",
    "x-enum-label-path": "$.segments[*].name",
}

_SUBSCRIPTION_TYPE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_subscription_types",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_HELP_CENTER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_help_centers",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].display_name",
}

_COLLECTION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_collections",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_INTERNAL_ARTICLE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_internal_articles",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].title",
}

_NEWS_ITEM_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_news_items",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].title",
}

_NEWSFEED_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_newsfeeds",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_DATA_ATTRIBUTE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_data_attributes",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_CONTENT_SOURCE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_content_import_sources",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].url",
}

_EXTERNAL_PAGE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "intercom.list_external_pages",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].title",
}


def _with(resolver: dict, description: str) -> dict:
    return {**resolver, "description": description}


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str, **extra) -> dict:
    return {"type": "boolean", "description": description, **extra}


def _obj(description: str) -> dict:
    return {"type": "object", "additionalProperties": True, "description": description}


_PAGE_SIZE = {**_PER_PAGE, "description": "Results per page, up to 150"}
_CURSOR = _str("Cursor from a previous response (pages.next.starting_after)")
_CONTACT = _with(_CONTACT_ID_RESOLVER, "Contact to act on, from search_contacts")
_ADMIN = _with(
    _ADMIN_ID_RESOLVER, "Admin the action is attributed to, from list_admins"
)
_TICKET_TYPE = _with(_TICKET_TYPE_ID_RESOLVER, "Ticket type, from list_ticket_types")
_INTERNAL_ARTICLE = _with(
    _INTERNAL_ARTICLE_ID_RESOLVER, "Internal article, from list_internal_articles"
)
_CUSTOM_OBJECT_TYPE = _str(
    "Custom object type identifier, as shown in Intercom settings (for example Order)"
)


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    scopes: list,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "intercom",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": list(scopes),
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES = [
    {
        "capability_id": "intercom.list_admins",
        "provider": "intercom",
        "description": "List teammates (admins) in the workspace",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_READ_ADMINS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.list_teams",
        "provider": "intercom",
        "description": "List teams (groups of admins) in the workspace",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_READ_TEAMS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.list_tags",
        "provider": "intercom",
        "description": "List workspace tags",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_READ_TAGS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.list_conversations",
        "provider": "intercom",
        "description": "List recent conversations, newest first, with optional state/assignee filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "string",
                    "enum": ["open", "closed", "snoozed", "all"],
                    "default": "open",
                },
                "admin_id": {
                    **_ADMIN_ID_RESOLVER,
                    "description": "Filter to conversations assigned to this admin",
                },
                "team_id": _TEAM_ID_RESOLVER,
                "per_page": _PER_PAGE,
                "starting_after": {
                    "type": "string",
                    "description": "Cursor from a previous response (pages.next.starting_after)",
                },
            },
        },
        "required_scopes": [SCOPE_READ_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.search_conversations",
        "provider": "intercom",
        "description": "Server-side search across conversations using Intercom's query DSL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "object",
                    "description": "Intercom query: {field, operator, value} or {operator: AND|OR, value: [...]}",
                },
                "per_page": _PER_PAGE,
                "starting_after": {"type": "string"},
            },
            "required": ["query"],
        },
        "required_scopes": [SCOPE_READ_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_conversation",
        "provider": "intercom",
        "description": "Fetch one conversation with its full message thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "display_as": {
                    "type": "string",
                    "enum": ["plaintext", "html"],
                    "default": "plaintext",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": [SCOPE_READ_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.reply_conversation",
        "provider": "intercom",
        "description": "Reply to a conversation as an admin (visible to the contact)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "message_type": {
                    "type": "string",
                    "enum": ["comment", "note", "quick_reply"],
                    "default": "comment",
                },
                "type": {
                    "type": "string",
                    "enum": ["admin", "user"],
                    "default": "admin",
                },
                "admin_id": {
                    **_ADMIN_ID_RESOLVER,
                    "description": "Required when type=admin",
                    "x-enum-depends-on": ["type"],
                },
                "body": {
                    "type": "string",
                    "description": "HTML or plaintext body",
                },
                "attachment_urls": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"},
                    "maxItems": 10,
                },
            },
            "required": ["conversation_id", "body"],
        },
        "required_scopes": [SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.add_note",
        "provider": "intercom",
        "description": "Add a private admin-only note to a conversation (contacts cannot see notes)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "admin_id": _ADMIN_ID_RESOLVER,
                "body": {"type": "string"},
            },
            "required": ["conversation_id", "admin_id", "body"],
        },
        "required_scopes": [SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.assign_conversation",
        "provider": "intercom",
        "description": "Reassign a conversation to an admin or team",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "type": {
                    "type": "string",
                    "enum": ["admin", "team"],
                    "default": "admin",
                },
                "admin_id": {
                    **_ADMIN_ID_RESOLVER,
                    "description": "The admin performing the assignment (required by Intercom)",
                },
                "assignee_id": {
                    "type": "string",
                    "description": "Admin or team ID to assign to; 0 = unassigned",
                },
                "body": {
                    "type": "string",
                    "description": "Optional note delivered alongside the assignment",
                },
            },
            "required": ["conversation_id", "admin_id", "assignee_id"],
        },
        "required_scopes": [SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.close_conversation",
        "provider": "intercom",
        "description": "Close, reopen, or snooze a conversation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "action": {
                    "type": "string",
                    "enum": ["close", "open", "snoozed"],
                    "default": "close",
                },
                "admin_id": _ADMIN_ID_RESOLVER,
                "snoozed_until": {
                    "type": "integer",
                    "description": "Unix-seconds wake time; required when action=snoozed",
                },
                "body": {
                    "type": "string",
                    "description": "Optional closing note",
                },
            },
            "required": ["conversation_id", "action", "admin_id"],
        },
        "required_scopes": [SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.tag_conversation",
        "provider": "intercom",
        "description": "Attach or detach a workspace tag on a conversation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_ID_RESOLVER,
                "tag_id": _TAG_ID_RESOLVER,
                "admin_id": _ADMIN_ID_RESOLVER,
                "detach": {"type": "boolean", "default": False},
            },
            "required": ["conversation_id", "tag_id", "admin_id"],
        },
        "required_scopes": [SCOPE_WRITE_TAGS, SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.search_contacts",
        "provider": "intercom",
        "description": "Search contacts (users and leads) by attribute query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "object",
                    "description": "Intercom query: {field, operator, value} or AND/OR group",
                },
                "per_page": _PER_PAGE,
                "starting_after": {"type": "string"},
            },
            "required": ["query"],
        },
        "required_scopes": [SCOPE_READ_USERS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_contact",
        "provider": "intercom",
        "description": "Fetch a contact by Intercom ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_id": _CONTACT_ID_RESOLVER},
            "required": ["contact_id"],
        },
        "required_scopes": [SCOPE_READ_USERS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.update_contact",
        "provider": "intercom",
        "description": "Update a contact's standard fields and custom attributes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _CONTACT_ID_RESOLVER,
                "email": {"type": "string", "format": "email"},
                "name": {"type": "string"},
                "phone": {"type": "string"},
                "external_id": {"type": "string"},
                "custom_attributes": {
                    "type": "object",
                    "additionalProperties": True,
                },
            },
            "required": ["contact_id"],
        },
        "required_scopes": [SCOPE_WRITE_USERS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.create_contact",
        "provider": "intercom",
        "description": "Create a new user or lead",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "enum": ["user", "lead"],
                    "default": "user",
                },
                "email": {"type": "string", "format": "email"},
                "external_id": {"type": "string"},
                "name": {"type": "string"},
                "phone": {"type": "string"},
                "custom_attributes": {
                    "type": "object",
                    "additionalProperties": True,
                },
            },
        },
        "required_scopes": [SCOPE_WRITE_USERS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.send_outbound_message",
        "provider": "intercom",
        "description": "Start an outbound conversation to a contact (email or in-app)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_type": {
                    "type": "string",
                    "enum": ["email", "inapp"],
                    "default": "email",
                },
                "subject": {
                    "type": "string",
                    "description": "Required when message_type=email",
                },
                "body": {"type": "string"},
                "template": {
                    "type": "string",
                    "enum": ["plain", "personal"],
                    "default": "plain",
                },
                "from_admin_id": _ADMIN_ID_RESOLVER,
                "to_contact_id": _CONTACT_ID_RESOLVER,
            },
            "required": ["body", "from_admin_id", "to_contact_id"],
        },
        "required_scopes": [SCOPE_WRITE_CONVERSATIONS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.search_articles",
        "provider": "intercom",
        "description": "Search Help Center articles by keyword",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "phrase": {"type": "string"},
                "state": {"type": "string", "enum": ["published", "draft"]},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 25,
                },
            },
            "required": ["phrase"],
        },
        "required_scopes": [SCOPE_READ_ARTICLES],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_me",
        "provider": "intercom",
        "description": "Identity of the OAuth'd admin plus workspace metadata (region, app id)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_READ_ADMINS],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Tickets -------------------------------------------------------------
    {
        "capability_id": "intercom.list_tickets",
        "provider": "intercom",
        "description": "List tickets in the workspace (Intercom's separate ticketing surface)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "per_page": _PER_PAGE,
                "starting_after": {
                    "type": "string",
                    "description": "Cursor from a previous response",
                },
            },
        },
        "required_scopes": [SCOPE_READ_TICKETS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_ticket",
        "provider": "intercom",
        "description": "Fetch a ticket by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _TICKET_ID_RESOLVER},
            "required": ["ticket_id"],
        },
        "required_scopes": [SCOPE_READ_TICKETS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.list_ticket_types",
        "provider": "intercom",
        "description": "List ticket types and their per-type attribute schema (resolver feed for ticket_type_id)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_READ_TICKETS],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.create_ticket",
        "provider": "intercom",
        "description": "Open a new ticket on a known contact, populated with ticket-type custom attributes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_type_id": _TICKET_TYPE_ID_RESOLVER,
                "contacts": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "email": {"type": "string", "format": "email"},
                            "external_id": {"type": "string"},
                        },
                    },
                    "minItems": 1,
                    "description": "Each entry must include one of id, email, or external_id",
                },
                "ticket_attributes": {
                    "type": "object",
                    "additionalProperties": True,
                    "description": "Per-type custom attributes; see list_ticket_types for the schema",
                },
                "company_id": _COMPANY_ID_RESOLVER,
            },
            "required": ["ticket_type_id", "contacts"],
        },
        "required_scopes": [SCOPE_WRITE_TICKETS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "intercom.update_ticket",
        "provider": "intercom",
        "description": "Update a ticket's state, assignee, or custom attributes",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "state": {
                    "type": "string",
                    "description": "Ticket state (workspace-defined; see list_ticket_types)",
                },
                "open": {"type": "boolean"},
                "ticket_attributes": {
                    "type": "object",
                    "additionalProperties": True,
                },
                "admin_assignee_id": {
                    **_ADMIN_ID_RESOLVER,
                    "description": "Admin to assign the ticket to",
                },
                "team_assignee_id": {
                    **_TEAM_ID_RESOLVER,
                    "description": "Team to assign the ticket to",
                },
                "snoozed_until": {
                    "type": "integer",
                    "description": "Unix-seconds wake time",
                },
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [SCOPE_WRITE_TICKETS],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Companies -----------------------------------------------------------
    {
        "capability_id": "intercom.list_companies",
        "provider": "intercom",
        "description": "List companies in the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": _PER_PAGE,
                "order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "desc",
                },
            },
        },
        "required_scopes": [SCOPE_READ_COMPANIES],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_company",
        "provider": "intercom",
        "description": "Fetch a company by Intercom ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"company_id": _COMPANY_ID_RESOLVER},
            "required": ["company_id"],
        },
        "required_scopes": [SCOPE_READ_COMPANIES],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Segments ------------------------------------------------------------
    {
        "capability_id": "intercom.list_segments",
        "provider": "intercom",
        "description": "List contact and company segments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_count": {"type": "boolean", "default": False},
            },
        },
        "required_scopes": [SCOPE_READ_USERS],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Articles ------------------------------------------------------------
    {
        "capability_id": "intercom.list_articles",
        "provider": "intercom",
        "description": "Enumerate Help Center articles (without keyword search)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": _PER_PAGE,
            },
        },
        "required_scopes": [SCOPE_READ_ARTICLES],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "intercom.get_article",
        "provider": "intercom",
        "description": "Fetch one Help Center article by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"article_id": _ARTICLE_ID_RESOLVER},
            "required": ["article_id"],
        },
        "required_scopes": [SCOPE_READ_ARTICLES],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Admins and teams ----------------------------------------------------
    _cap(
        "intercom.get_admin",
        "Fetch one teammate (admin) by ID",
        {"admin_id": _with(_ADMIN_ID_RESOLVER, "Admin to fetch, from list_admins")},
        [SCOPE_READ_ADMINS],
        required=("admin_id",),
    ),
    _cap(
        "intercom.set_admin_away",
        "Turn away mode on or off for a teammate",
        {
            "admin_id": _with(_ADMIN_ID_RESOLVER, "Admin to update, from list_admins"),
            "away_mode_enabled": _bool(
                "True to set the admin away, false to set active"
            ),
            "away_mode_reassign": _bool(
                "True to reassign new replies to the admin's default inbox"
            ),
        },
        [SCOPE_WRITE_ADMINS],
        required=("admin_id", "away_mode_enabled", "away_mode_reassign"),
        destructive=True,
    ),
    _cap(
        "intercom.list_admin_activity_logs",
        "List teammate activity logs (audit trail) in a time window",
        {
            "created_at_after": _int("Unix-seconds start of the window"),
            "created_at_before": _int(
                "Unix-seconds end of the window; defaults to now"
            ),
        },
        [SCOPE_READ_ADMINS],
        required=("created_at_after",),
    ),
    _cap(
        "intercom.get_team",
        "Team name, member admin IDs, and assignment priority level",
        {"team_id": _with(_TEAM_ID_RESOLVER, "Team to fetch, from list_teams")},
        [SCOPE_READ_TEAMS],
        required=("team_id",),
    ),
    # -- Contacts ------------------------------------------------------------
    _cap(
        "intercom.list_contacts",
        "List all contacts (users and leads), newest first",
        {"per_page": _PAGE_SIZE, "starting_after": _CURSOR},
        [SCOPE_READ_USERS],
    ),
    _cap(
        "intercom.find_contact_by_external_id",
        "Fetch a user contact by your own external ID",
        {"external_id": _str("External ID you assigned to the user in your system")},
        [SCOPE_READ_USERS],
        required=("external_id",),
    ),
    _cap(
        "intercom.delete_contact",
        "Permanently delete a contact",
        {"contact_id": _CONTACT},
        [SCOPE_WRITE_USERS],
        required=("contact_id",),
        destructive=True,
    ),
    _cap(
        "intercom.merge_contacts",
        "Merge a lead into a user; the lead is deleted",
        {
            "from_contact_id": _with(
                _CONTACT_ID_RESOLVER, "Lead to merge, from search_contacts"
            ),
            "into_contact_id": _with(
                _CONTACT_ID_RESOLVER,
                "User that receives the lead's data, from search_contacts",
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("from_contact_id", "into_contact_id"),
        destructive=True,
    ),
    _cap(
        "intercom.archive_contact",
        "Archive a contact to hide it from lists and searches; unarchive_contact restores it",
        {"contact_id": _CONTACT},
        [SCOPE_WRITE_USERS],
        required=("contact_id",),
        destructive=True,
    ),
    _cap(
        "intercom.unarchive_contact",
        "Restore an archived contact",
        {"contact_id": _CONTACT},
        [SCOPE_WRITE_USERS],
        required=("contact_id",),
        destructive=True,
    ),
    _cap(
        "intercom.block_contact",
        "Block a contact; their conversations are closed and they cannot message you",
        {"contact_id": _CONTACT},
        [SCOPE_WRITE_USERS],
        required=("contact_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_contact_companies",
        "List the companies a contact belongs to",
        {"contact_id": _CONTACT},
        [SCOPE_READ_USERS, SCOPE_READ_COMPANIES],
        required=("contact_id",),
    ),
    _cap(
        "intercom.attach_contact_company",
        "Add a contact to a company",
        {
            "contact_id": _CONTACT,
            "company_id": _with(
                _COMPANY_ID_RESOLVER, "Company to attach, from list_companies"
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("contact_id", "company_id"),
        destructive=True,
    ),
    _cap(
        "intercom.detach_contact_company",
        "Remove a contact from a company",
        {
            "contact_id": _CONTACT,
            "company_id": _with(
                _COMPANY_ID_RESOLVER, "Company to detach, from list_companies"
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("contact_id", "company_id"),
        destructive=True,
    ),
    _cap(
        "intercom.list_contact_notes",
        "List admin notes left on a contact",
        {"contact_id": _CONTACT},
        [SCOPE_READ_USERS],
        required=("contact_id",),
    ),
    _cap(
        "intercom.create_contact_note",
        "Leave a private admin note on a contact",
        {
            "contact_id": _CONTACT,
            "body": _str("Note text; HTML is allowed"),
            "admin_id": _with(
                _ADMIN_ID_RESOLVER, "Admin who authors the note, from list_admins"
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("contact_id", "body"),
        destructive=True,
    ),
    _cap(
        "intercom.get_note",
        "Fetch one contact note by ID",
        {"note_id": _str("Note ID, from list_contact_notes")},
        [SCOPE_READ_USERS],
        required=("note_id",),
    ),
    _cap(
        "intercom.list_contact_segments",
        "List the segments a contact belongs to",
        {"contact_id": _CONTACT},
        [SCOPE_READ_USERS],
        required=("contact_id",),
    ),
    _cap(
        "intercom.list_contact_tags",
        "List the tags on a contact",
        {"contact_id": _CONTACT},
        [SCOPE_READ_USERS, SCOPE_READ_TAGS],
        required=("contact_id",),
    ),
    _cap(
        "intercom.tag_contact",
        "Add a workspace tag to a contact",
        {
            "contact_id": _CONTACT,
            "tag_id": _with(_TAG_ID_RESOLVER, "Tag to add, from list_tags"),
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_USERS],
        required=("contact_id", "tag_id"),
        destructive=True,
    ),
    _cap(
        "intercom.untag_contact",
        "Remove a workspace tag from a contact",
        {
            "contact_id": _CONTACT,
            "tag_id": _with(_TAG_ID_RESOLVER, "Tag to remove, from list_tags"),
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_USERS],
        required=("contact_id", "tag_id"),
        destructive=True,
    ),
    _cap(
        "intercom.list_subscription_types",
        "List email and SMS subscription types contacts can opt in or out of",
        {},
        [SCOPE_READ_USERS],
    ),
    _cap(
        "intercom.list_contact_subscriptions",
        "List the subscription types a contact has opted in or out of",
        {"contact_id": _CONTACT},
        [SCOPE_READ_USERS],
        required=("contact_id",),
    ),
    _cap(
        "intercom.add_contact_subscription",
        "Opt a contact in or out of a subscription type",
        {
            "contact_id": _CONTACT,
            "subscription_type_id": _with(
                _SUBSCRIPTION_TYPE_ID_RESOLVER,
                "Subscription type, from list_subscription_types",
            ),
            "consent_type": _str(
                "opt_in or opt_out; must match the subscription type",
                enum=["opt_in", "opt_out"],
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("contact_id", "subscription_type_id", "consent_type"),
        destructive=True,
    ),
    _cap(
        "intercom.remove_contact_subscription",
        "Remove a subscription type from a contact",
        {
            "contact_id": _CONTACT,
            "subscription_type_id": _with(
                _SUBSCRIPTION_TYPE_ID_RESOLVER,
                "Subscription type, from list_subscription_types",
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("contact_id", "subscription_type_id"),
        destructive=True,
    ),
    # -- Conversations: lifecycle --------------------------------------------
    _cap(
        "intercom.create_conversation",
        "Start a conversation on behalf of a contact (contact-initiated message)",
        {
            "contact_id": _with(
                _CONTACT_ID_RESOLVER,
                "Contact who sends the message, from search_contacts",
            ),
            "contact_type": _str(
                "Kind of contact sending the message",
                enum=["user", "lead", "contact"],
                default="user",
            ),
            "body": _str("Message text from the contact"),
            "created_at": _int(
                "Unix-seconds time the message was sent; defaults to now"
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("contact_id", "body"),
        destructive=True,
    ),
    _cap(
        "intercom.update_conversation",
        "Update a conversation's title, read state, or custom attributes",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            ),
            "title": _str("New conversation title"),
            "read": _bool("Mark the conversation read or unread"),
            "custom_attributes": _obj(
                "Conversation data attributes to set, keyed by attribute name"
            ),
            "display_as": _str(
                "Format for message bodies in the response", enum=["plaintext", "html"]
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("conversation_id",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_conversation",
        "Permanently delete a conversation",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            )
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("conversation_id",),
        destructive=True,
    ),
    _cap(
        "intercom.redact_conversation_part",
        "Redact the text of one conversation part or the opening message",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            ),
            "type": _str(
                "conversation_part for a reply, source for the opening message",
                enum=["conversation_part", "source"],
            ),
            "conversation_part_id": _str(
                "Part ID from get_conversation; needed when type is conversation_part"
            ),
            "source_id": _str(
                "Source ID from get_conversation; needed when type is source"
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("conversation_id", "type"),
        destructive=True,
    ),
    _cap(
        "intercom.attach_conversation_contact",
        "Add a contact as a participant in a conversation",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            ),
            "admin_id": _ADMIN,
            "contact_id": _with(
                _CONTACT_ID_RESOLVER, "Contact to add, from search_contacts"
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("conversation_id", "admin_id", "contact_id"),
        destructive=True,
    ),
    _cap(
        "intercom.detach_conversation_contact",
        "Remove a participant contact from a conversation",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            ),
            "admin_id": _ADMIN,
            "contact_id": _with(
                _CONTACT_ID_RESOLVER, "Contact to remove, from search_contacts"
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS],
        required=("conversation_id", "admin_id", "contact_id"),
        destructive=True,
    ),
    _cap(
        "intercom.convert_conversation_to_ticket",
        "Convert a conversation into a ticket of the given type",
        {
            "conversation_id": _with(
                _CONVERSATION_ID_RESOLVER, "Conversation, from list_conversations"
            ),
            "ticket_type_id": _TICKET_TYPE,
            "attributes": _obj(
                "Ticket attributes keyed by name; see list_ticket_types"
            ),
        },
        [SCOPE_WRITE_CONVERSATIONS, SCOPE_WRITE_TICKETS],
        required=("conversation_id", "ticket_type_id"),
        destructive=True,
    ),
    # -- Tags ----------------------------------------------------------------
    _cap(
        "intercom.get_tag",
        "Fetch one workspace tag by ID",
        {"tag_id": _with(_TAG_ID_RESOLVER, "Tag to fetch, from list_tags")},
        [SCOPE_READ_TAGS],
        required=("tag_id",),
    ),
    _cap(
        "intercom.create_or_update_tag",
        "Create a workspace tag, or rename one when tag_id is given",
        {
            "name": _str("Tag name"),
            "tag_id": _with(_TAG_ID_RESOLVER, "Existing tag to rename, from list_tags"),
        },
        [SCOPE_WRITE_TAGS],
        required=("name",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_tag",
        "Delete a workspace tag everywhere it is used",
        {"tag_id": _with(_TAG_ID_RESOLVER, "Tag to delete, from list_tags")},
        [SCOPE_WRITE_TAGS],
        required=("tag_id",),
        destructive=True,
    ),
    _cap(
        "intercom.tag_companies",
        "Tag or untag a batch of companies by tag name (creates the tag if needed)",
        {
            "name": _str("Tag name to apply or remove"),
            "company_ids": {
                "type": "array",
                "items": _with(_COMPANY_ID_RESOLVER, "Company, from list_companies"),
                "minItems": 1,
                "description": "Intercom company IDs, from list_companies",
            },
            "untag": _bool("True removes the tag instead of adding it", default=False),
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_COMPANIES],
        required=("name", "company_ids"),
        destructive=True,
    ),
    _cap(
        "intercom.tag_contacts_bulk",
        "Tag a batch of contacts by tag name (creates the tag if needed)",
        {
            "name": _str("Tag name to apply"),
            "contact_ids": {
                "type": "array",
                "items": _with(_CONTACT_ID_RESOLVER, "Contact, from search_contacts"),
                "minItems": 1,
                "description": "Intercom contact IDs, from search_contacts",
            },
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_USERS],
        required=("name", "contact_ids"),
        destructive=True,
    ),
    _cap(
        "intercom.tag_ticket",
        "Add a workspace tag to a ticket",
        {
            "ticket_id": _with(_TICKET_ID_RESOLVER, "Ticket, from list_tickets"),
            "tag_id": _with(_TAG_ID_RESOLVER, "Tag to add, from list_tags"),
            "admin_id": _ADMIN,
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_TICKETS],
        required=("ticket_id", "tag_id", "admin_id"),
        destructive=True,
    ),
    _cap(
        "intercom.untag_ticket",
        "Remove a workspace tag from a ticket",
        {
            "ticket_id": _with(_TICKET_ID_RESOLVER, "Ticket, from list_tickets"),
            "tag_id": _with(_TAG_ID_RESOLVER, "Tag to remove, from list_tags"),
            "admin_id": _ADMIN,
        },
        [SCOPE_WRITE_TAGS, SCOPE_WRITE_TICKETS],
        required=("ticket_id", "tag_id", "admin_id"),
        destructive=True,
    ),
    # -- Tickets: search, reply, delete, states, types -----------------------
    _cap(
        "intercom.search_tickets",
        "Server-side search across tickets using Intercom's query DSL",
        {
            "query": {
                "type": "object",
                "description": "Intercom query: {field, operator, value} or an AND/OR group",
            },
            "per_page": _PAGE_SIZE,
            "starting_after": _CURSOR,
        },
        [SCOPE_READ_TICKETS],
        required=("query",),
    ),
    _cap(
        "intercom.reply_ticket",
        "Reply to a ticket or add an internal note as an admin",
        {
            "ticket_id": _with(_TICKET_ID_RESOLVER, "Ticket, from list_tickets"),
            "message_type": _str(
                "comment is visible to the contact; note is internal; quick_reply shows buttons",
                enum=["comment", "note", "quick_reply"],
                default="comment",
            ),
            "admin_id": _with(
                _ADMIN_ID_RESOLVER, "Admin who replies, from list_admins"
            ),
            "body": _str("Reply text; HTML is allowed. Required for comment and note"),
            "reply_options": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": _str("Button label shown to the contact"),
                        "uuid": _str("UUID you choose for this option", format="uuid"),
                    },
                    "required": ["text", "uuid"],
                },
                "description": "Quick reply buttons; required when message_type is quick_reply",
            },
            "attachment_urls": {
                "type": "array",
                "items": {"type": "string", "format": "uri"},
                "maxItems": 10,
                "description": "Public URLs of files to attach, up to 10",
            },
        },
        [SCOPE_WRITE_TICKETS],
        required=("ticket_id", "admin_id"),
        destructive=True,
    ),
    _cap(
        "intercom.delete_ticket",
        "Permanently delete a ticket",
        {"ticket_id": _with(_TICKET_ID_RESOLVER, "Ticket, from list_tickets")},
        [SCOPE_WRITE_TICKETS],
        required=("ticket_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_ticket_states",
        "List ticket states and the ticket types that use them",
        {},
        [SCOPE_READ_TICKETS],
    ),
    _cap(
        "intercom.get_ticket_type",
        "Fetch one ticket type with its attributes",
        {"ticket_type_id": _TICKET_TYPE},
        [SCOPE_READ_TICKETS],
        required=("ticket_type_id",),
    ),
    _cap(
        "intercom.create_ticket_type",
        "Add a new kind of ticket (customer, back-office, or tracker) that tickets can be filed under",
        {
            "name": _str("Ticket type name"),
            "description": _str("Short description of the ticket type"),
            "category": _str(
                "Ticket category", enum=["Customer", "Back-office", "Tracker"]
            ),
            "icon": _str(
                "Emoji shown next to the type, for example a single emoji character"
            ),
            "is_internal": _bool("True hides tickets of this type from contacts"),
        },
        [SCOPE_WRITE_TICKETS],
        required=("name",),
        destructive=True,
    ),
    _cap(
        "intercom.update_ticket_type",
        "Rename, recategorize, or archive a ticket type",
        {
            "ticket_type_id": _TICKET_TYPE,
            "name": _str("New ticket type name"),
            "description": _str("New description"),
            "category": _str(
                "Ticket category", enum=["Customer", "Back-office", "Tracker"]
            ),
            "icon": _str("Emoji shown next to the type"),
            "archived": _bool("True archives the ticket type"),
            "is_internal": _bool("True hides tickets of this type from contacts"),
        },
        [SCOPE_WRITE_TICKETS],
        required=("ticket_type_id",),
        destructive=True,
    ),
    _cap(
        "intercom.create_ticket_type_attribute",
        "Add a custom attribute to a ticket type",
        {
            "ticket_type_id": _TICKET_TYPE,
            "name": _str("Attribute name"),
            "description": _str("Attribute description shown to admins"),
            "data_type": _str(
                "Attribute data type",
                enum=[
                    "string",
                    "list",
                    "integer",
                    "decimal",
                    "boolean",
                    "datetime",
                    "files",
                ],
            ),
            "required_to_create": _bool(
                "Admins must fill it in when creating a ticket"
            ),
            "required_to_create_for_contacts": _bool(
                "Contacts must fill it in when creating a ticket"
            ),
            "visible_on_create": _bool("Show the attribute on the create form"),
            "visible_to_contacts": _bool("Show the attribute to contacts"),
            "multiline": _bool("Use a multiline text field (string type only)"),
            "list_items": _str("Comma-separated options (list type only)"),
            "allow_multiple_values": _bool("Allow several files (files type only)"),
        },
        [SCOPE_WRITE_TICKETS],
        required=("ticket_type_id", "name", "description", "data_type"),
        destructive=True,
    ),
    _cap(
        "intercom.update_ticket_type_attribute",
        "Update or archive a ticket type attribute",
        {
            "ticket_type_id": _TICKET_TYPE,
            "attribute_id": _str("Attribute ID, from get_ticket_type"),
            "name": _str("New attribute name"),
            "description": _str("New attribute description"),
            "required_to_create": _bool(
                "Admins must fill it in when creating a ticket"
            ),
            "required_to_create_for_contacts": _bool(
                "Contacts must fill it in when creating a ticket"
            ),
            "visible_on_create": _bool("Show the attribute on the create form"),
            "visible_to_contacts": _bool("Show the attribute to contacts"),
            "multiline": _bool("Use a multiline text field (string type only)"),
            "list_items": _str("Comma-separated options (list type only)"),
            "allow_multiple_values": _bool("Allow several files (files type only)"),
            "archived": _bool("True archives the attribute"),
        },
        [SCOPE_WRITE_TICKETS],
        required=("ticket_type_id", "attribute_id"),
        destructive=True,
    ),
    # -- Companies -----------------------------------------------------------
    _cap(
        "intercom.find_company",
        "Look up a company by your company_id or by exact name",
        {
            "company_id": _str("Company ID you assigned in your system"),
            "name": _str("Exact company name"),
        },
        [SCOPE_READ_COMPANIES],
    ),
    _cap(
        "intercom.create_or_update_company",
        "Create a company, or update the one matching company_id",
        {
            "company_id": _str(
                "Company ID from your system; matching companies are updated"
            ),
            "name": _str("Company name"),
            "plan": _str("Plan name the company is on"),
            "size": _int("Number of employees"),
            "website": _str("Company website URL"),
            "industry": _str("Industry the company works in"),
            "monthly_spend": _int("Revenue from this company per month"),
            "remote_created_at": _int(
                "Unix-seconds time the company was created in your system"
            ),
            "custom_attributes": _obj(
                "Company data attributes to set, keyed by attribute name"
            ),
        },
        [SCOPE_WRITE_COMPANIES],
        required=("company_id",),
        destructive=True,
    ),
    _cap(
        "intercom.update_company",
        "Change a company's name, plan, size, or attributes by its Intercom ID",
        {
            "company_id": _with(
                _COMPANY_ID_RESOLVER, "Company to update, from list_companies"
            ),
            "name": _str("Company name"),
            "plan": _str("Plan name the company is on"),
            "size": _int("Number of employees"),
            "website": _str("Company website URL"),
            "industry": _str("Industry the company works in"),
            "monthly_spend": _int("Revenue from this company per month"),
            "custom_attributes": _obj(
                "Company data attributes to set, keyed by attribute name"
            ),
        },
        [SCOPE_WRITE_COMPANIES],
        required=("company_id",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_company",
        "Permanently delete a company",
        {
            "company_id": _with(
                _COMPANY_ID_RESOLVER, "Company to delete, from list_companies"
            )
        },
        [SCOPE_WRITE_COMPANIES],
        required=("company_id",),
        destructive=True,
    ),
    _cap(
        "intercom.scroll_companies",
        "Iterate over every company with a scroll cursor (for large workspaces)",
        {
            "scroll_param": _str(
                "scroll_param from the previous response; omit to start"
            )
        },
        [SCOPE_READ_COMPANIES],
    ),
    _cap(
        "intercom.list_company_contacts",
        "List contacts that belong to a company",
        {
            "company_id": _with(_COMPANY_ID_RESOLVER, "Company, from list_companies"),
        },
        [SCOPE_READ_COMPANIES, SCOPE_READ_USERS],
        required=("company_id",),
    ),
    _cap(
        "intercom.list_company_segments",
        "List the segments a company belongs to",
        {"company_id": _with(_COMPANY_ID_RESOLVER, "Company, from list_companies")},
        [SCOPE_READ_COMPANIES],
        required=("company_id",),
    ),
    # -- Segments ------------------------------------------------------------
    _cap(
        "intercom.get_segment",
        "Fetch one segment by ID",
        {
            "segment_id": _with(_SEGMENT_ID_RESOLVER, "Segment, from list_segments"),
        },
        [SCOPE_READ_USERS],
        required=("segment_id",),
    ),
    # -- Articles and Help Center --------------------------------------------
    _cap(
        "intercom.create_article",
        "Create a Help Center article",
        {
            "title": _str("Article title"),
            "author_id": _with(
                _ADMIN_ID_RESOLVER, "Admin shown as the author, from list_admins"
            ),
            "description": _str("Short summary shown under the title"),
            "body": _str("Article body as HTML"),
            "state": _str(
                "Publish state", enum=["published", "draft"], default="draft"
            ),
            "parent_id": _with(
                _COLLECTION_ID_RESOLVER,
                "Collection to file it under, from list_collections",
            ),
            "parent_type": _str("Kind of parent", enum=["collection"]),
            "translated_content": _obj("Per-locale content keyed by locale code"),
        },
        [SCOPE_WRITE_ARTICLES],
        required=("title", "author_id"),
        destructive=True,
    ),
    _cap(
        "intercom.update_article",
        "Update a Help Center article",
        {
            "article_id": _with(_ARTICLE_ID_RESOLVER, "Article, from list_articles"),
            "title": _str("New title"),
            "author_id": _with(
                _ADMIN_ID_RESOLVER, "Admin shown as the author, from list_admins"
            ),
            "description": _str("New summary"),
            "body": _str("New body as HTML"),
            "state": _str("Publish state", enum=["published", "draft"]),
            "parent_id": _with(
                _COLLECTION_ID_RESOLVER,
                "Collection to move it to, from list_collections",
            ),
            "parent_type": _str("Kind of parent", enum=["collection"]),
            "translated_content": _obj("Per-locale content keyed by locale code"),
        },
        [SCOPE_WRITE_ARTICLES],
        required=("article_id",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_article",
        "Permanently delete a Help Center article",
        {"article_id": _with(_ARTICLE_ID_RESOLVER, "Article, from list_articles")},
        [SCOPE_WRITE_ARTICLES],
        required=("article_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_help_centers",
        "List the workspace's Help Centers",
        {},
        [SCOPE_READ_ARTICLES],
    ),
    _cap(
        "intercom.get_help_center",
        "Fetch one Help Center by ID",
        {
            "help_center_id": _with(
                _HELP_CENTER_ID_RESOLVER, "Help Center, from list_help_centers"
            )
        },
        [SCOPE_READ_ARTICLES],
        required=("help_center_id",),
    ),
    _cap(
        "intercom.list_collections",
        "List Help Center collections",
        {},
        [SCOPE_READ_ARTICLES],
    ),
    _cap(
        "intercom.get_collection",
        "Fetch one Help Center collection by ID",
        {
            "collection_id": _with(
                _COLLECTION_ID_RESOLVER, "Collection, from list_collections"
            )
        },
        [SCOPE_READ_ARTICLES],
        required=("collection_id",),
    ),
    _cap(
        "intercom.create_collection",
        "Create a Help Center collection",
        {
            "name": _str("Collection name"),
            "description": _str("Collection description"),
            "parent_id": _with(
                _COLLECTION_ID_RESOLVER, "Parent collection, from list_collections"
            ),
            "help_center_id": _with(
                _HELP_CENTER_ID_RESOLVER, "Help Center, from list_help_centers"
            ),
            "translated_content": _obj(
                "Per-locale name and description keyed by locale code"
            ),
        },
        [SCOPE_WRITE_ARTICLES],
        required=("name",),
        destructive=True,
    ),
    _cap(
        "intercom.update_collection",
        "Rename or move a Help Center collection",
        {
            "collection_id": _with(
                _COLLECTION_ID_RESOLVER, "Collection, from list_collections"
            ),
            "name": _str("New name"),
            "description": _str("New description"),
            "parent_id": _with(
                _COLLECTION_ID_RESOLVER, "New parent collection, from list_collections"
            ),
            "translated_content": _obj(
                "Per-locale name and description keyed by locale code"
            ),
        },
        [SCOPE_WRITE_ARTICLES],
        required=("collection_id",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_collection",
        "Delete a Help Center collection",
        {
            "collection_id": _with(
                _COLLECTION_ID_RESOLVER, "Collection, from list_collections"
            )
        },
        [SCOPE_WRITE_ARTICLES],
        required=("collection_id",),
        destructive=True,
    ),
    # -- Internal articles ---------------------------------------------------
    _cap(
        "intercom.list_internal_articles",
        "Teammate-only knowledge articles with title, body, owner, and author",
        {},
        [SCOPE_READ_INTERNAL_ARTICLES],
    ),
    _cap(
        "intercom.get_internal_article",
        "Full body, owner, and author of one internal (teammate-only) article",
        {"internal_article_id": _INTERNAL_ARTICLE},
        [SCOPE_READ_INTERNAL_ARTICLES],
        required=("internal_article_id",),
    ),
    _cap(
        "intercom.create_internal_article",
        "Write a teammate-only knowledge article that Copilot and admins can use",
        {
            "title": _str("Article title"),
            "body": _str("Article body as HTML"),
            "author_id": _with(
                _ADMIN_ID_RESOLVER, "Admin shown as the author, from list_admins"
            ),
            "owner_id": _with(
                _ADMIN_ID_RESOLVER, "Admin who owns the article, from list_admins"
            ),
        },
        [SCOPE_WRITE_INTERNAL_ARTICLES],
        required=("title", "author_id", "owner_id"),
        destructive=True,
    ),
    _cap(
        "intercom.update_internal_article",
        "Change the title, body, author, or owner of an internal article",
        {
            "internal_article_id": _INTERNAL_ARTICLE,
            "title": _str("New article title"),
            "body": _str("New article body as HTML"),
            "author_id": _with(
                _ADMIN_ID_RESOLVER, "Admin shown as the author, from list_admins"
            ),
            "owner_id": _with(
                _ADMIN_ID_RESOLVER, "Admin who owns the article, from list_admins"
            ),
        },
        [SCOPE_WRITE_INTERNAL_ARTICLES],
        required=("internal_article_id",),
        destructive=True,
    ),
    _cap(
        "intercom.delete_internal_article",
        "Permanently delete an internal article",
        {"internal_article_id": _INTERNAL_ARTICLE},
        [SCOPE_WRITE_INTERNAL_ARTICLES],
        required=("internal_article_id",),
        destructive=True,
    ),
    _cap(
        "intercom.search_internal_articles",
        "Find internal articles, optionally limited to one folder",
        {
            "folder_id": _str(
                "Internal article folder ID, from the Intercom knowledge hub"
            )
        },
        [SCOPE_READ_INTERNAL_ARTICLES],
    ),
    # -- News ----------------------------------------------------------------
    _cap(
        "intercom.list_news_items",
        "News items with title, body, state, sender, and the newsfeeds they appear in",
        {},
        [SCOPE_READ_NEWS],
    ),
    _cap(
        "intercom.get_news_item",
        "Fetch one News item by ID",
        {
            "news_item_id": _with(
                _NEWS_ITEM_ID_RESOLVER, "News item, from list_news_items"
            )
        },
        [SCOPE_READ_NEWS],
        required=("news_item_id",),
    ),
    _cap(
        "intercom.create_news_item",
        "Create a News item, as a draft or live",
        {
            "title": _str("News item title"),
            "sender_id": _with(
                _ADMIN_ID_RESOLVER, "Admin shown as the sender, from list_admins"
            ),
            "body": _str("News item body as HTML"),
            "state": _str(
                "draft or live; live publishes it",
                enum=["draft", "live"],
                default="draft",
            ),
            "deliver_silently": _bool("True publishes without notifying contacts"),
            "labels": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Label names to attach",
            },
            "reactions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Emoji reactions offered to readers",
            },
            "newsfeed_assignments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "newsfeed_id": _with(
                            _NEWSFEED_ID_RESOLVER, "Newsfeed, from list_newsfeeds"
                        ),
                        "published_at": _int(
                            "Unix-seconds publish time in this newsfeed"
                        ),
                    },
                },
                "description": "Newsfeeds to publish to, with optional publish times",
            },
        },
        [SCOPE_WRITE_NEWS],
        required=("title", "sender_id"),
        destructive=True,
    ),
    _cap(
        "intercom.update_news_item",
        "Change a News item's content, state (draft or live), or newsfeed placement",
        {
            "news_item_id": _with(
                _NEWS_ITEM_ID_RESOLVER, "News item, from list_news_items"
            ),
            "title": _str("News item title; Intercom requires it on update"),
            "sender_id": _with(
                _ADMIN_ID_RESOLVER, "Sender admin; Intercom requires it on update"
            ),
            "body": _str("New body as HTML"),
            "state": _str("draft or live", enum=["draft", "live"]),
            "deliver_silently": _bool("True publishes without notifying contacts"),
            "labels": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Label names to attach",
            },
            "reactions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Emoji reactions offered to readers",
            },
            "newsfeed_assignments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "newsfeed_id": _with(
                            _NEWSFEED_ID_RESOLVER, "Newsfeed, from list_newsfeeds"
                        ),
                        "published_at": _int(
                            "Unix-seconds publish time in this newsfeed"
                        ),
                    },
                },
                "description": "Newsfeeds to publish to, with optional publish times",
            },
        },
        [SCOPE_WRITE_NEWS],
        required=("news_item_id", "title", "sender_id"),
        destructive=True,
    ),
    _cap(
        "intercom.delete_news_item",
        "Permanently remove a News item from every newsfeed",
        {
            "news_item_id": _with(
                _NEWS_ITEM_ID_RESOLVER, "News item, from list_news_items"
            )
        },
        [SCOPE_WRITE_NEWS],
        required=("news_item_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_newsfeeds",
        "Newsfeeds that News items can be published to, with their IDs and names",
        {},
        [SCOPE_READ_NEWS],
    ),
    _cap(
        "intercom.get_newsfeed",
        "Fetch one newsfeed by ID",
        {"newsfeed_id": _with(_NEWSFEED_ID_RESOLVER, "Newsfeed, from list_newsfeeds")},
        [SCOPE_READ_NEWS],
        required=("newsfeed_id",),
    ),
    _cap(
        "intercom.list_newsfeed_items",
        "List the live News items in one newsfeed",
        {"newsfeed_id": _with(_NEWSFEED_ID_RESOLVER, "Newsfeed, from list_newsfeeds")},
        [SCOPE_READ_NEWS],
        required=("newsfeed_id",),
    ),
    # -- Data attributes and events ------------------------------------------
    _cap(
        "intercom.list_data_attributes",
        "List data attributes defined for contacts, companies, or conversations",
        {
            "model": _str(
                "Which model's attributes to list",
                enum=["contact", "company", "conversation"],
            ),
            "include_archived": _bool("Include archived attributes", default=False),
        },
        [SCOPE_READ_DATA_ATTRIBUTES],
    ),
    _cap(
        "intercom.create_data_attribute",
        "Define a new custom data attribute",
        {
            "name": _str("Attribute name"),
            "model": _str(
                "Model the attribute belongs to", enum=["contact", "company"]
            ),
            "data_type": _str(
                "Attribute data type; options makes a list attribute",
                enum=[
                    "string",
                    "integer",
                    "float",
                    "boolean",
                    "datetime",
                    "date",
                    "options",
                ],
            ),
            "description": _str("Attribute description shown to admins"),
            "options": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "description": "List values, at least 2; required when data_type is options",
            },
            "messenger_writable": _bool("Allow the Messenger to update this attribute"),
        },
        [SCOPE_WRITE_DATA_ATTRIBUTES],
        required=("name", "model", "data_type"),
        destructive=True,
    ),
    _cap(
        "intercom.update_data_attribute",
        "Update or archive a custom data attribute",
        {
            "data_attribute_id": _with(
                _DATA_ATTRIBUTE_ID_RESOLVER, "Attribute, from list_data_attributes"
            ),
            "description": _str("New description"),
            "archived": _bool("True archives the attribute"),
            "options": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Allowed values for a list attribute",
            },
            "messenger_writable": _bool("Allow the Messenger to update this attribute"),
        },
        [SCOPE_WRITE_DATA_ATTRIBUTES],
        required=("data_attribute_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_data_events",
        "List data events recorded for one user",
        {
            "contact_id": _with(
                _CONTACT_ID_RESOLVER, "User contact, from search_contacts"
            ),
            "external_id": _str("Your user ID for the user, instead of contact_id"),
            "email": _str("User email, instead of contact_id"),
            "summary": _bool(
                "True returns per-event-name counts instead of events", default=False
            ),
            "per_page": _PAGE_SIZE,
        },
        [SCOPE_READ_EVENTS],
    ),
    _cap(
        "intercom.submit_data_event",
        "Record a data event (something a user did) against a contact",
        {
            "event_name": _str("Event name, past tense, for example placed-order"),
            "created_at": _int("Unix-seconds time the event happened"),
            "contact_id": _with(_CONTACT_ID_RESOLVER, "Contact, from search_contacts"),
            "external_id": _str("Your user ID for the user, instead of contact_id"),
            "email": _str("User email, instead of contact_id"),
            "metadata": _obj("Up to 10 extra key-value details about the event"),
        },
        [SCOPE_WRITE_EVENTS],
        required=("event_name", "created_at"),
        destructive=True,
    ),
    _cap(
        "intercom.create_data_event_summaries",
        "Upload pre-aggregated event counts for one user",
        {
            "external_id": _str("Your user ID for the user"),
            "event_summaries": {
                "type": "object",
                "properties": {
                    "event_name": _str("Event name"),
                    "count": _int("How many times the event happened"),
                    "first": _int("Unix-seconds time of the first occurrence"),
                    "last": _int("Unix-seconds time of the last occurrence"),
                },
                "description": "Event name with count and first and last occurrence times",
            },
        },
        [SCOPE_WRITE_EVENTS],
        required=("external_id", "event_summaries"),
        destructive=True,
    ),
    # -- Custom objects ------------------------------------------------------
    _cap(
        "intercom.upsert_custom_object_instance",
        "Create or update a custom object instance by external ID",
        {
            "custom_object_type": _CUSTOM_OBJECT_TYPE,
            "external_id": _str(
                "Your ID for the instance; matching instances are updated"
            ),
            "external_created_at": _int("Unix-seconds creation time in your system"),
            "external_updated_at": _int("Unix-seconds last update time in your system"),
            "custom_attributes": _obj("Instance attributes keyed by attribute name"),
        },
        [SCOPE_WRITE_CUSTOM_OBJECTS],
        required=("custom_object_type", "external_id"),
        destructive=True,
    ),
    _cap(
        "intercom.find_custom_object_instance",
        "Fetch a custom object instance by your external ID",
        {
            "custom_object_type": _CUSTOM_OBJECT_TYPE,
            "external_id": _str("Your ID for the instance"),
        },
        [SCOPE_READ_CUSTOM_OBJECTS],
        required=("custom_object_type", "external_id"),
    ),
    _cap(
        "intercom.get_custom_object_instance",
        "Fetch a custom object instance by Intercom ID",
        {
            "custom_object_type": _CUSTOM_OBJECT_TYPE,
            "instance_id": _str(
                "Intercom ID of the instance, from upsert_custom_object_instance"
            ),
        },
        [SCOPE_READ_CUSTOM_OBJECTS],
        required=("custom_object_type", "instance_id"),
    ),
    _cap(
        "intercom.delete_custom_object_instance",
        "Delete a custom object instance by Intercom ID or external ID",
        {
            "custom_object_type": _CUSTOM_OBJECT_TYPE,
            "instance_id": _str(
                "Intercom ID of the instance; give this or external_id"
            ),
            "external_id": _str("Your ID for the instance; give this or instance_id"),
        },
        [SCOPE_WRITE_CUSTOM_OBJECTS],
        required=("custom_object_type",),
        destructive=True,
    ),
    # -- Data export ---------------------------------------------------------
    _cap(
        "intercom.create_data_export",
        "Start an export of message content data for a time window",
        {
            "created_at_after": _int("Unix-seconds start of the window"),
            "created_at_before": _int("Unix-seconds end of the window"),
        },
        [SCOPE_EXPORT_CONTENT],
        required=("created_at_after", "created_at_before"),
        destructive=True,
    ),
    _cap(
        "intercom.get_data_export",
        "Check the status of a content data export job",
        {"job_identifier": _str("Job identifier returned by create_data_export")},
        [SCOPE_EXPORT_CONTENT],
        required=("job_identifier",),
    ),
    _cap(
        "intercom.cancel_data_export",
        "Cancel a running content data export job",
        {"job_identifier": _str("Job identifier returned by create_data_export")},
        [SCOPE_EXPORT_CONTENT],
        required=("job_identifier",),
        destructive=True,
    ),
    # -- Visitors ------------------------------------------------------------
    _cap(
        "intercom.get_visitor",
        "Fetch a website visitor by user_id",
        {"user_id": _str("Visitor user_id from the Messenger or a conversation")},
        [SCOPE_READ_USERS],
        required=("user_id",),
    ),
    _cap(
        "intercom.update_visitor",
        "Update a website visitor's name or custom attributes",
        {
            "visitor_id": _str("Intercom visitor ID; give this or user_id"),
            "user_id": _str("Visitor user_id; give this or visitor_id"),
            "name": _str("Visitor name"),
            "custom_attributes": _obj(
                "Visitor data attributes keyed by attribute name"
            ),
        },
        [SCOPE_WRITE_USERS],
        destructive=True,
    ),
    _cap(
        "intercom.convert_visitor",
        "Convert a visitor into a user or lead contact",
        {
            "visitor_user_id": _str("Visitor user_id to convert"),
            "type": _str(
                "Contact role to convert into", enum=["user", "lead"], default="user"
            ),
            "contact_id": _with(
                _CONTACT_ID_RESOLVER,
                "Contact to merge into, from search_contacts; give this or external_id",
            ),
            "external_id": _str(
                "Your external ID for the contact; give this or contact_id"
            ),
            "email": _str(
                "Email to keep on the contact; needs contact_id or external_id"
            ),
        },
        [SCOPE_WRITE_USERS],
        required=("visitor_user_id",),
        destructive=True,
    ),
    # -- Switch --------------------------------------------------------------
    _cap(
        "intercom.create_phone_call_redirect",
        "Text a caller a link to continue the conversation in Messenger (sends an SMS)",
        {
            "phone": _str(
                "Caller phone number in E.164 format, for example +15551234567"
            ),
            "custom_attributes": _obj(
                "Contact attributes to store on the redirected caller"
            ),
        },
        [SCOPE_PHONE_REDIRECTS],
        required=("phone",),
        destructive=True,
    ),
    # -- AI content ----------------------------------------------------------
    _cap(
        "intercom.list_content_import_sources",
        "List AI content import sources (external sites Fin learns from)",
        {},
        [SCOPE_READ_AI_CONTENT],
    ),
    _cap(
        "intercom.get_content_import_source",
        "Fetch one AI content import source by ID",
        {
            "source_id": _with(
                _CONTENT_SOURCE_ID_RESOLVER,
                "Import source, from list_content_import_sources",
            )
        },
        [SCOPE_READ_AI_CONTENT],
        required=("source_id",),
    ),
    _cap(
        "intercom.create_content_import_source",
        "Register an AI content import source for pages you push through the API",
        {
            "url": _str("Base URL of the content source"),
            "status": _str(
                "Whether the source is active", enum=["active", "deactivated"]
            ),
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("url",),
        destructive=True,
    ),
    _cap(
        "intercom.update_content_import_source",
        "Update an AI content import source",
        {
            "source_id": _with(
                _CONTENT_SOURCE_ID_RESOLVER,
                "Import source, from list_content_import_sources",
            ),
            "url": _str("Base URL of the content source"),
            "status": _str(
                "Whether the source is active", enum=["active", "deactivated"]
            ),
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("source_id", "url"),
        destructive=True,
    ),
    _cap(
        "intercom.delete_content_import_source",
        "Delete an AI content import source and its pages",
        {
            "source_id": _with(
                _CONTENT_SOURCE_ID_RESOLVER,
                "Import source, from list_content_import_sources",
            )
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("source_id",),
        destructive=True,
    ),
    _cap(
        "intercom.list_external_pages",
        "List external pages imported for AI answers",
        {},
        [SCOPE_READ_AI_CONTENT],
    ),
    _cap(
        "intercom.get_external_page",
        "Fetch one AI external page by ID",
        {
            "page_id": _with(
                _EXTERNAL_PAGE_ID_RESOLVER, "External page, from list_external_pages"
            )
        },
        [SCOPE_READ_AI_CONTENT],
        required=("page_id",),
    ),
    _cap(
        "intercom.create_external_page",
        "Create or replace an external page that Fin and Copilot can answer from",
        {
            "source_id": _with(
                _CONTENT_SOURCE_ID_RESOLVER,
                "Import source, from list_content_import_sources",
            ),
            "external_id": _str("Your ID for the page; matching pages are replaced"),
            "title": _str("Page title"),
            "html": _str("Page content as HTML"),
            "url": _str("Public URL of the page, used for citations"),
            "ai_agent_availability": _bool("Let Fin use this page", default=True),
            "ai_copilot_availability": _bool("Let Copilot use this page", default=True),
            "locale": _str(
                "Content locale; Intercom only accepts en", enum=["en"], default="en"
            ),
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("source_id", "external_id", "title", "html"),
        destructive=True,
    ),
    _cap(
        "intercom.update_external_page",
        "Replace the content, URL, or Fin availability of a page Fin answers from",
        {
            "page_id": _with(
                _EXTERNAL_PAGE_ID_RESOLVER, "External page, from list_external_pages"
            ),
            "source_id": _with(
                _CONTENT_SOURCE_ID_RESOLVER,
                "Import source, from list_content_import_sources",
            ),
            "external_id": _str("Your ID for the page"),
            "title": _str("Page title"),
            "html": _str("Page content as HTML"),
            "url": _str("Public URL of the page, used for citations"),
            "fin_availability": _bool("Let Fin use this page"),
            "locale": _str(
                "Content locale; Intercom only accepts en", enum=["en"], default="en"
            ),
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("page_id", "source_id", "title", "html", "url"),
        destructive=True,
    ),
    _cap(
        "intercom.delete_external_page",
        "Delete an AI external page so it is no longer used for answers",
        {
            "page_id": _with(
                _EXTERNAL_PAGE_ID_RESOLVER, "External page, from list_external_pages"
            )
        },
        [SCOPE_WRITE_AI_CONTENT],
        required=("page_id",),
        destructive=True,
    ),
]
