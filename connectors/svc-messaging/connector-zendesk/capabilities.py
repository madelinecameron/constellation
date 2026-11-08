"""Zendesk Support capability declarations.

API-token auth inherits whatever role the token owner has in Zendesk —
there is no per-token scope narrowing, so ``required_scopes`` is empty on
every capability and ``scope_options`` is not used. Operators should
create the token under an agent (or admin) account whose role matches the
permission surface they want exposed.
"""

_PAGE_SIZE_100 = {
    "type": "integer",
    "description": "Results per page, up to 100.",
    "minimum": 1,
    "maximum": 100,
    "default": 100,
}

_PAGE_SIZE_50 = {
    "type": "integer",
    "description": "Results per page, up to 100.",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
}

_PER_PAGE_50 = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
}

_PER_PAGE_25 = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
}


_GROUP_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_groups",
    "x-enum-value-path": "$.groups[*].id",
    "x-enum-label-path": "$.groups[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
}

_VIEW_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_views",
    "x-enum-value-path": "$.views[*].id",
    "x-enum-label-path": "$.views[*].title",
}

_AGENT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_agents",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
}

_TICKET_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_tickets",
    "x-enum-value-path": "$.tickets[*].id",
    "x-enum-label-path": "$.tickets[*].subject",
    "x-enum-has-more-path": "$.meta.has_more",
}

_USER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.search_users",
    "x-enum-value-path": "$.users[*].id",
    "x-enum-label-path": "$.users[*].email",
}

_ORGANIZATION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_organizations",
    "x-enum-value-path": "$.organizations[*].id",
    "x-enum-label-path": "$.organizations[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
}

_MACRO_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_macros",
    "x-enum-value-path": "$.macros[*].id",
    "x-enum-label-path": "$.macros[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
}


_PAGE_AFTER = {
    "type": "string",
    "description": "Cursor from a previous response's meta.after_cursor.",
}

_CONFIRM = {
    "type": "boolean",
    "description": "Must be true to confirm this permanent change.",
}

_UPLOAD_TOKENS = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 50,
    "description": "Tokens from upload_attachment; the files are attached to this comment.",
}

_SORT_ORDER = {
    "type": "string",
    "enum": ["asc", "desc"],
    "description": "asc for oldest or A to Z first, desc for newest or Z to A first.",
}

_TICKET_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 100,
    "description": "Ticket IDs from list_tickets or search_tickets, up to 100.",
}

_DELETED_TICKET_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_deleted_tickets",
    "x-enum-value-path": "$.deleted_tickets[*].id",
    "x-enum-label-path": "$.deleted_tickets[*].subject",
    "x-enum-has-more-path": "$.meta.has_more",
}

_SUSPENDED_TICKET_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_suspended_tickets",
    "x-enum-value-path": "$.suspended_tickets[*].id",
    "x-enum-label-path": "$.suspended_tickets[*].subject",
    "x-enum-has-more-path": "$.meta.has_more",
}

_JOB_STATUS_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_job_statuses",
    "x-enum-value-path": "$.job_statuses[*].id",
    "x-enum-label-path": "$.job_statuses[*].job_type",
    "x-enum-has-more-path": "$.meta.has_more",
}


def _ticket_id(
    description: str = "Ticket ID from list_tickets or search_tickets.",
) -> dict:
    return {**_TICKET_ID_RESOLVER, "description": description}


TICKET_CAPABILITIES = [
    # -- Tickets: lifecycle --------------------------------------------------
    {
        "capability_id": "zendesk.delete_ticket",
        "provider": "zendesk",
        "description": "Delete a ticket (moves it to deleted tickets for 30 days)",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id(), "confirm": _CONFIRM},
            "required": ["ticket_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_many_tickets",
        "provider": "zendesk",
        "description": "Delete up to 100 tickets in one background job",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_ids": _TICKET_IDS, "confirm": _CONFIRM},
            "required": ["ticket_ids", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.show_many_tickets",
        "provider": "zendesk",
        "description": "Fetch up to 100 tickets by ID in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_ids": _TICKET_IDS},
            "required": ["ticket_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.count_tickets",
        "provider": "zendesk",
        "description": "Approximate count of tickets in the account",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.update_many_tickets",
        "provider": "zendesk",
        "description": "Apply the same change to up to 100 tickets in one background job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_ids": _TICKET_IDS,
                "status": {
                    "type": "string",
                    "enum": ["open", "pending", "hold", "solved", "closed"],
                    "description": "New status for every ticket.",
                },
                "priority": {
                    "type": "string",
                    "enum": ["urgent", "high", "normal", "low"],
                    "description": "New priority for every ticket.",
                },
                "type": {
                    "type": "string",
                    "enum": ["problem", "incident", "question", "task"],
                    "description": "New ticket type for every ticket.",
                },
                "assignee_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Agent ID from list_agents to assign the tickets to.",
                },
                "group_id": {
                    **_GROUP_ID_RESOLVER,
                    "description": "Group ID from list_groups to assign the tickets to.",
                },
                "additional_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tags to add to every ticket.",
                },
                "remove_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tags to remove from every ticket.",
                },
            },
            "required": ["ticket_ids"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.merge_tickets",
        "provider": "zendesk",
        "description": "Merge up to 5 source tickets into a target ticket; sources are closed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_ticket_id": _ticket_id(
                    "Ticket ID that receives the merged tickets."
                ),
                "source_ticket_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 5,
                    "description": "Ticket IDs to merge into the target, up to 5.",
                },
                "target_comment": {
                    "type": "string",
                    "description": "Comment added to the target ticket.",
                },
                "source_comment": {
                    "type": "string",
                    "description": "Comment added to each source ticket.",
                },
                "target_comment_is_public": {
                    "type": "boolean",
                    "description": "Whether the target comment is public.",
                },
                "source_comment_is_public": {
                    "type": "boolean",
                    "description": "Whether the source comments are public.",
                },
                "confirm": _CONFIRM,
            },
            "required": ["target_ticket_id", "source_ticket_ids", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.mark_ticket_spam",
        "provider": "zendesk",
        "description": "Mark a ticket as spam and suspend its requester",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Tickets: people and relationships -----------------------------------
    {
        "capability_id": "zendesk.list_ticket_collaborators",
        "provider": "zendesk",
        "description": "List the collaborators (CCs and followers) on a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_followers",
        "provider": "zendesk",
        "description": "List the agents following a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_email_ccs",
        "provider": "zendesk",
        "description": "List the users CC'd by email on a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_incidents",
        "provider": "zendesk",
        "description": "List incident tickets linked to a problem ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id("Problem ticket ID from list_problem_tickets."),
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_problem_tickets",
        "provider": "zendesk",
        "description": "List tickets of type problem",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_ticket_related",
        "provider": "zendesk",
        "description": "Counts and links related to a ticket: incidents, follow-ups, Jira issues",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_user_tickets",
        "provider": "zendesk",
        "description": "List tickets a user requested, is CC'd on, follows, or is assigned",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID_RESOLVER,
                    "description": "User ID from search_users.",
                },
                "relation": {
                    "type": "string",
                    "enum": ["requested", "ccd", "followed", "assigned"],
                    "default": "requested",
                    "description": "How the user relates to the tickets.",
                },
                "page[size]": _PAGE_SIZE_50,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    # -- Tickets: audits, metrics, comments ----------------------------------
    {
        "capability_id": "zendesk.list_ticket_audits",
        "provider": "zendesk",
        "description": "List the change history (audits and events) of a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id(),
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_ticket_audit",
        "provider": "zendesk",
        "description": "Fetch one audit of a ticket with its events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id(),
                "audit_id": {
                    "type": "string",
                    "description": "Audit ID from list_ticket_audits.",
                },
            },
            "required": ["ticket_id", "audit_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_ticket_metrics",
        "provider": "zendesk",
        "description": "Reply, resolution, and wait-time metrics for one ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_metrics",
        "provider": "zendesk",
        "description": "List reply, resolution, and wait-time metrics across tickets",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.redact_comment_string",
        "provider": "zendesk",
        "description": "Permanently replace a string in a ticket comment with redaction marks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id(),
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID from list_ticket_comments.",
                },
                "text": {
                    "type": "string",
                    "description": "Exact text in the comment to redact.",
                },
                "confirm": _CONFIRM,
            },
            "required": ["ticket_id", "comment_id", "text", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.make_comment_private",
        "provider": "zendesk",
        "description": "Turn a public ticket comment into an internal note (cannot be undone)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id(),
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID from list_ticket_comments.",
                },
            },
            "required": ["ticket_id", "comment_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Tickets: deleted and suspended --------------------------------------
    {
        "capability_id": "zendesk.list_deleted_tickets",
        "provider": "zendesk",
        "description": "List tickets deleted in the last 30 days that can still be restored",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort_by": {
                    "type": "string",
                    "enum": ["id", "subject", "deleted_at"],
                    "description": "Sort key; pick one of the listed values.",
                },
                "sort_order": _SORT_ORDER,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.restore_deleted_ticket",
        "provider": "zendesk",
        "description": "Restore a deleted ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": {
                    **_DELETED_TICKET_ID_RESOLVER,
                    "description": "Deleted ticket ID from list_deleted_tickets.",
                },
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.permanently_delete_ticket",
        "provider": "zendesk",
        "description": "Permanently erase a deleted ticket; it can no longer be restored",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": {
                    **_DELETED_TICKET_ID_RESOLVER,
                    "description": "Deleted ticket ID from list_deleted_tickets.",
                },
                "confirm": _CONFIRM,
            },
            "required": ["ticket_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_suspended_tickets",
        "provider": "zendesk",
        "description": "List suspended tickets (emails held as possible spam or by rules)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort_by": {
                    "type": "string",
                    "enum": ["author_email", "cause", "created_at", "subject"],
                    "description": "Sort key; pick one of the listed values.",
                },
                "sort_order": _SORT_ORDER,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_suspended_ticket",
        "provider": "zendesk",
        "description": "Fetch one suspended ticket and its suspension cause",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "suspended_ticket_id": {
                    **_SUSPENDED_TICKET_ID_RESOLVER,
                    "description": "Suspended ticket ID from list_suspended_tickets.",
                },
            },
            "required": ["suspended_ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.recover_suspended_ticket",
        "provider": "zendesk",
        "description": "Release a suspended ticket into the normal ticket queue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "suspended_ticket_id": {
                    **_SUSPENDED_TICKET_ID_RESOLVER,
                    "description": "Suspended ticket ID from list_suspended_tickets.",
                },
            },
            "required": ["suspended_ticket_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_suspended_ticket",
        "provider": "zendesk",
        "description": "Permanently delete a suspended ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "suspended_ticket_id": {
                    **_SUSPENDED_TICKET_ID_RESOLVER,
                    "description": "Suspended ticket ID from list_suspended_tickets.",
                },
                "confirm": _CONFIRM,
            },
            "required": ["suspended_ticket_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Job statuses --------------------------------------------------------
    {
        "capability_id": "zendesk.list_job_statuses",
        "provider": "zendesk",
        "description": "List recent background jobs started by bulk operations",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_job_status",
        "provider": "zendesk",
        "description": "Check progress and results of a bulk-operation background job",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "job_status_id": {
                    **_JOB_STATUS_ID_RESOLVER,
                    "description": "Job ID returned by a bulk call or list_job_statuses.",
                },
            },
            "required": ["job_status_id"],
        },
        "required_scopes": [],
    },
]


_TICKET_FIELD_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_ticket_fields",
    "x-enum-value-path": "$.ticket_fields[*].id",
    "x-enum-label-path": "$.ticket_fields[*].title",
    "description": "Ticket field ID from list_ticket_fields.",
}

_TICKET_FORM_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_ticket_forms",
    "x-enum-value-path": "$.ticket_forms[*].id",
    "x-enum-label-path": "$.ticket_forms[*].name",
    "description": "Ticket form ID from list_ticket_forms.",
}

_CUSTOM_STATUS_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_custom_statuses",
    "x-enum-value-path": "$.custom_statuses[*].id",
    "x-enum-label-path": "$.custom_statuses[*].agent_label",
    "description": "Custom status ID from list_custom_statuses.",
}

_TICKET_FIELD_PROPS = {
    "description": {
        "type": "string",
        "description": "Description shown to end users in the help center.",
    },
    "agent_description": {
        "type": "string",
        "description": "Description shown only to agents.",
    },
    "position": {
        "type": "integer",
        "description": "Lower numbers show first (0 is the top).",
    },
    "active": {"type": "boolean", "description": "Whether the field is in use."},
    "required": {
        "type": "boolean",
        "description": "Whether agents must fill it in to solve a ticket.",
    },
    "collapsed_for_agents": {
        "type": "boolean",
        "description": "Whether the field starts collapsed in the agent interface.",
    },
    "visible_in_portal": {
        "type": "boolean",
        "description": "Whether end users can see the field.",
    },
    "editable_in_portal": {
        "type": "boolean",
        "description": "Whether end users can edit the field.",
    },
    "required_in_portal": {
        "type": "boolean",
        "description": "Whether end users must fill in the field.",
    },
    "title_in_portal": {
        "type": "string",
        "description": "Field title shown to end users.",
    },
    "tag": {
        "type": "string",
        "description": "Tag added to tickets when a checkbox field is checked.",
    },
    "custom_field_options": {
        "type": "array",
        "description": "Options for dropdown and multiselect fields; replaces the current list.",
        "items": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Label people see in the drop-down list.",
                },
                "value": {
                    "type": "string",
                    "description": "Option value, also used as the ticket tag.",
                },
            },
            "required": ["name", "value"],
        },
    },
}

_TICKET_FORM_PROPS = {
    "display_name": {
        "type": "string",
        "description": "Form name shown to end users.",
    },
    "position": {"type": "integer", "description": "Display order of the form."},
    "active": {"type": "boolean", "description": "Whether the form is in use."},
    "default": {
        "type": "boolean",
        "description": "Whether this is the account's default form.",
    },
    "end_user_visible": {
        "type": "boolean",
        "description": "Whether end users can pick the form.",
    },
    "in_all_brands": {
        "type": "boolean",
        "description": "Whether the form is available in every brand.",
    },
    "ticket_field_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Ticket field IDs from list_ticket_fields, in display order.",
    },
    "restricted_brand_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Brand IDs the form is limited to when in_all_brands is false.",
    },
}

_CUSTOM_STATUS_PROPS = {
    "end_user_label": {
        "type": "string",
        "description": "Status label shown to end users.",
    },
    "description": {
        "type": "string",
        "description": "Status description shown to agents.",
    },
    "end_user_description": {
        "type": "string",
        "description": "Status description shown to end users.",
    },
    "active": {"type": "boolean", "description": "Whether the status is in use."},
}


TICKET_CONFIG_CAPABILITIES = [
    {
        "capability_id": "zendesk.get_ticket_field",
        "provider": "zendesk",
        "description": "Fetch one ticket field definition with its options",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_field_id": _TICKET_FIELD_ID_RESOLVER},
            "required": ["ticket_field_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_ticket_field",
        "provider": "zendesk",
        "description": "Create a custom ticket field (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "text",
                        "textarea",
                        "checkbox",
                        "date",
                        "integer",
                        "decimal",
                        "regexp",
                        "partialcreditcard",
                        "multiselect",
                        "tagger",
                        "lookup",
                    ],
                    "description": "Field type; tagger is a dropdown.",
                },
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_TICKET_FIELD_PROPS,
            },
            "required": ["type", "title"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_ticket_field",
        "provider": "zendesk",
        "description": "Update a ticket field definition (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_field_id": _TICKET_FIELD_ID_RESOLVER,
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_TICKET_FIELD_PROPS,
            },
            "required": ["ticket_field_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_ticket_field",
        "provider": "zendesk",
        "description": "Delete a custom ticket field and its values on every ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_field_id": _TICKET_FIELD_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["ticket_field_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_ticket_forms",
        "provider": "zendesk",
        "description": "List ticket forms and the fields each one shows",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {
                    "type": "boolean",
                    "description": "Only active (true) or inactive (false) forms.",
                },
                "end_user_visible": {
                    "type": "boolean",
                    "description": "Only forms end users can or cannot see.",
                },
                "fallback_to_default": {
                    "type": "boolean",
                    "description": "Return the default form when no forms match.",
                },
                "associated_to_brand": {
                    "type": "boolean",
                    "description": "Only forms tied to the current brand.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_ticket_form",
        "provider": "zendesk",
        "description": "Fetch one ticket form",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_form_id": _TICKET_FORM_ID_RESOLVER},
            "required": ["ticket_form_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_ticket_form",
        "provider": "zendesk",
        "description": "Create a ticket form (admin only, Enterprise or Professional plans)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Form name shown to agents."},
                **_TICKET_FORM_PROPS,
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_ticket_form",
        "provider": "zendesk",
        "description": "Update a ticket form (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_form_id": _TICKET_FORM_ID_RESOLVER,
                "name": {"type": "string", "description": "Form name shown to agents."},
                **_TICKET_FORM_PROPS,
            },
            "required": ["ticket_form_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_ticket_form",
        "provider": "zendesk",
        "description": "Delete a ticket form",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_form_id": _TICKET_FORM_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["ticket_form_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_custom_statuses",
        "provider": "zendesk",
        "description": "List custom ticket statuses (resolver feed for custom_status_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_categories": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["new", "open", "pending", "hold", "solved"],
                    },
                    "description": "Only statuses in these categories.",
                },
                "active": {"type": "boolean", "description": "Only active statuses."},
                "default": {"type": "boolean", "description": "Only default statuses."},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_custom_status",
        "provider": "zendesk",
        "description": "Fetch one custom ticket status",
        "parameter_schema": {
            "type": "object",
            "properties": {"custom_status_id": _CUSTOM_STATUS_ID_RESOLVER},
            "required": ["custom_status_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_custom_status",
        "provider": "zendesk",
        "description": "Create a custom ticket status within a status category (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_category": {
                    "type": "string",
                    "enum": ["new", "open", "pending", "hold", "solved"],
                    "description": "Built-in category the status belongs to.",
                },
                "agent_label": {
                    "type": "string",
                    "description": "Status label shown to agents.",
                },
                **_CUSTOM_STATUS_PROPS,
            },
            "required": ["status_category", "agent_label"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_custom_status",
        "provider": "zendesk",
        "description": "Update a custom ticket status (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_status_id": _CUSTOM_STATUS_ID_RESOLVER,
                "agent_label": {
                    "type": "string",
                    "description": "Status label shown to agents.",
                },
                **_CUSTOM_STATUS_PROPS,
            },
            "required": ["custom_status_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]


_USER_ID = {**_USER_ID_RESOLVER, "description": "User ID from search_users."}

_USER_IDS = {
    "type": "array",
    "items": {"type": "string"},
    "minItems": 1,
    "maxItems": 100,
    "description": "User IDs from search_users, up to 100.",
}

_IDENTITY_ID = {
    "type": "string",
    "description": "Identity ID from list_user_identities.",
}

_ROLES = {
    "type": "array",
    "items": {"type": "string", "enum": ["end-user", "agent", "admin"]},
    "description": "Only users with these roles.",
}

_USER_FIELD_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_user_fields",
    "x-enum-value-path": "$.user_fields[*].id",
    "x-enum-label-path": "$.user_fields[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "User field ID from list_user_fields.",
}

_DELETED_USER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_deleted_users",
    "x-enum-value-path": "$.deleted_users[*].id",
    "x-enum-label-path": "$.deleted_users[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Deleted user ID from list_deleted_users.",
}

_CUSTOM_FIELD_TYPES = [
    "text",
    "textarea",
    "checkbox",
    "date",
    "integer",
    "decimal",
    "regexp",
    "dropdown",
    "multiselect",
    "lookup",
]

_CUSTOM_FIELD_PROPS = {
    "description": {"type": "string", "description": "Help text shown with the field."},
    "position": {
        "type": "integer",
        "description": "Lower numbers show first (0 is the top).",
    },
    "active": {"type": "boolean", "description": "Whether the field is in use."},
    "regexp_for_validation": {
        "type": "string",
        "description": "Validation pattern for regexp fields.",
    },
    "tag": {
        "type": "string",
        "description": "Tag added when a checkbox field is checked.",
    },
    "custom_field_options": {
        "type": "array",
        "description": "Options for dropdown and multiselect fields; replaces the current list.",
        "items": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Label people see in the drop-down list.",
                },
                "value": {
                    "type": "string",
                    "description": "Tag stored when the option is picked, e.g. tier_gold.",
                },
            },
            "required": ["name", "value"],
        },
    },
}


USER_CAPABILITIES = [
    # -- Users: directory and lifecycle --------------------------------------
    {
        "capability_id": "zendesk.list_users",
        "provider": "zendesk",
        "description": "List users, optionally filtered by role, custom role, or external ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "roles": _ROLES,
                "permission_set": {
                    "type": "string",
                    "description": "Custom agent role ID to filter agents by.",
                },
                "external_id": {
                    "type": "string",
                    "description": "Only the user with this external ID.",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.count_users",
        "provider": "zendesk",
        "description": "Approximate count of users, optionally by role",
        "parameter_schema": {"type": "object", "properties": {"roles": _ROLES}},
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.show_many_users",
        "provider": "zendesk",
        "description": "Fetch up to 100 users by ID in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_ids": _USER_IDS},
            "required": ["user_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.autocomplete_users",
        "provider": "zendesk",
        "description": "Find users whose name starts with the given text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 2,
                    "description": "First letters of the user's name, at least 2.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_user_related",
        "provider": "zendesk",
        "description": "Counts of tickets a user requested, is assigned, or is CC'd on",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.merge_users",
        "provider": "zendesk",
        "description": "Merge an end user into another user; the source user is deleted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_user_id": {
                    **_USER_ID_RESOLVER,
                    "description": "End user ID to merge away, from search_users.",
                },
                "target_user_id": {
                    **_USER_ID_RESOLVER,
                    "description": "User ID that remains after the merge, from search_users.",
                },
                "confirm": _CONFIRM,
            },
            "required": ["source_user_id", "target_user_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_user",
        "provider": "zendesk",
        "description": "Delete a user; their tickets stay but the user can no longer sign in",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID, "confirm": _CONFIRM},
            "required": ["user_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_deleted_users",
        "provider": "zendesk",
        "description": "List soft-deleted users that have not been permanently erased",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.permanently_delete_user",
        "provider": "zendesk",
        "description": "Permanently erase a deleted user and their personal data (GDPR)",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _DELETED_USER_ID_RESOLVER, "confirm": _CONFIRM},
            "required": ["user_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Users: identities ---------------------------------------------------
    {
        "capability_id": "zendesk.list_user_identities",
        "provider": "zendesk",
        "description": "List a user's identities: emails, phone numbers, and social accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_user_identity",
        "provider": "zendesk",
        "description": "Fetch one identity of a user",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID, "identity_id": _IDENTITY_ID},
            "required": ["user_id", "identity_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_user_identity",
        "provider": "zendesk",
        "description": "Add an email, phone number, or other identity to a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "type": {
                    "type": "string",
                    "enum": [
                        "email",
                        "phone_number",
                        "twitter",
                        "facebook",
                        "google",
                        "agent_forwarding",
                    ],
                    "description": "Kind of identity to add.",
                },
                "value": {
                    "type": "string",
                    "description": "The email address, phone number, or handle.",
                },
                "verified": {
                    "type": "boolean",
                    "description": "Mark the identity verified without sending an email.",
                },
                "primary": {
                    "type": "boolean",
                    "description": "Make this the user's primary identity.",
                },
            },
            "required": ["user_id", "type", "value"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_user_identity",
        "provider": "zendesk",
        "description": "Change the value or verified state of a user identity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "identity_id": _IDENTITY_ID,
                "value": {
                    "type": "string",
                    "description": "New email address, phone number, or handle.",
                },
                "verified": {
                    "type": "boolean",
                    "description": "Whether the identity is verified.",
                },
            },
            "required": ["user_id", "identity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.make_user_identity_primary",
        "provider": "zendesk",
        "description": "Make an identity the user's primary one",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID, "identity_id": _IDENTITY_ID},
            "required": ["user_id", "identity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.verify_user_identity",
        "provider": "zendesk",
        "description": "Mark a user identity as verified",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID, "identity_id": _IDENTITY_ID},
            "required": ["user_id", "identity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.request_user_verification",
        "provider": "zendesk",
        "description": "Email the user a link to verify an identity",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID, "identity_id": _IDENTITY_ID},
            "required": ["user_id", "identity_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_user_identity",
        "provider": "zendesk",
        "description": "Remove an identity from a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "identity_id": _IDENTITY_ID,
                "confirm": _CONFIRM,
            },
            "required": ["user_id", "identity_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Users: custom user fields -------------------------------------------
    {
        "capability_id": "zendesk.list_user_fields",
        "provider": "zendesk",
        "description": "List custom user field definitions (keys for update_user user_fields)",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_user_field",
        "provider": "zendesk",
        "description": "Fetch one custom user field definition",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_field_id": _USER_FIELD_ID_RESOLVER},
            "required": ["user_field_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_user_field",
        "provider": "zendesk",
        "description": "Create a custom user field (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": _CUSTOM_FIELD_TYPES,
                    "description": "text, textarea, checkbox, date, integer, decimal, regexp, dropdown, multiselect or lookup.",
                },
                "key": {
                    "type": "string",
                    "description": "Unique key used in user_fields, e.g. plan_tier.",
                },
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_CUSTOM_FIELD_PROPS,
            },
            "required": ["type", "key", "title"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_user_field",
        "provider": "zendesk",
        "description": "Update a custom user field definition (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_field_id": _USER_FIELD_ID_RESOLVER,
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_CUSTOM_FIELD_PROPS,
            },
            "required": ["user_field_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_user_field",
        "provider": "zendesk",
        "description": "Delete a custom user field and its values on every user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_field_id": _USER_FIELD_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["user_field_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]


_ORGANIZATION_ID = {
    **_ORGANIZATION_ID_RESOLVER,
    "description": "Organization ID from list_organizations.",
}

_ORG_MEMBERSHIP_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_organization_memberships",
    "x-enum-value-path": "$.organization_memberships[*].id",
    "x-enum-label-path": "$.organization_memberships[*].organization_name",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Membership ID from list_organization_memberships.",
}

_ORG_FIELD_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_organization_fields",
    "x-enum-value-path": "$.organization_fields[*].id",
    "x-enum-label-path": "$.organization_fields[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Organization field ID from list_organization_fields.",
}

_ORGANIZATION_PROPS = {
    "details": {
        "type": "string",
        "description": "Details about the organization, such as an address.",
    },
    "notes": {"type": "string", "description": "Agent-only notes."},
    "external_id": {
        "type": "string",
        "description": "ID of the organization in your own system.",
    },
    "group_id": {
        **_GROUP_ID_RESOLVER,
        "description": "Group ID from list_groups that new tickets are routed to.",
    },
    "shared_tickets": {
        "type": "boolean",
        "description": "Whether members can see each other's tickets.",
    },
    "shared_comments": {
        "type": "boolean",
        "description": "Whether members can comment on each other's tickets.",
    },
    "domain_names": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Email domains whose users join this organization automatically.",
    },
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Tags on the organization; replaces the existing set.",
    },
    "organization_fields": {
        "type": "object",
        "additionalProperties": True,
        "description": "Custom field values keyed by keys from list_organization_fields.",
    },
}


ORGANIZATION_CAPABILITIES = [
    {
        "capability_id": "zendesk.create_organization",
        "provider": "zendesk",
        "description": "Create an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Unique organization name.",
                },
                **_ORGANIZATION_PROPS,
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_organization",
        "provider": "zendesk",
        "description": "Update an organization's name, domains, tags, notes, or custom fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _ORGANIZATION_ID,
                "name": {
                    "type": "string",
                    "description": "Must be unique in the account.",
                },
                **_ORGANIZATION_PROPS,
            },
            "required": ["organization_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_organization",
        "provider": "zendesk",
        "description": "Delete an organization; its users and tickets are kept",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_id": _ORGANIZATION_ID, "confirm": _CONFIRM},
            "required": ["organization_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.search_organizations",
        "provider": "zendesk",
        "description": "Find organizations by exact name or external ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact organization name."},
                "external_id": {
                    "type": "string",
                    "description": "Exact external ID.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.autocomplete_organizations",
        "provider": "zendesk",
        "description": "Find organizations whose name starts with the given text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 2,
                    "description": "First letters of the organization name, at least 2.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_organization_users",
        "provider": "zendesk",
        "description": "List users who belong to an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _ORGANIZATION_ID,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_organization_related",
        "provider": "zendesk",
        "description": "Ticket and user counts for an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_id": _ORGANIZATION_ID},
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_organization_memberships",
        "provider": "zendesk",
        "description": "List organization memberships, optionally for one user or organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_USER_ID_RESOLVER,
                    "description": "Only memberships of this user, from search_users.",
                },
                "organization_id": {
                    **_ORGANIZATION_ID_RESOLVER,
                    "description": "Only memberships of this organization.",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_organization_membership",
        "provider": "zendesk",
        "description": "Fetch one organization membership",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_membership_id": _ORG_MEMBERSHIP_ID_RESOLVER},
            "required": ["organization_membership_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_organization_membership",
        "provider": "zendesk",
        "description": "Add a user to an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "organization_id": _ORGANIZATION_ID,
                "default": {
                    "type": "boolean",
                    "description": "Make this the user's default organization.",
                },
            },
            "required": ["user_id", "organization_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_organization_membership",
        "provider": "zendesk",
        "description": "Remove a user from an organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_membership_id": _ORG_MEMBERSHIP_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["organization_membership_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.set_default_organization",
        "provider": "zendesk",
        "description": "Make one of a user's organization memberships their default",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID,
                "organization_membership_id": _ORG_MEMBERSHIP_ID_RESOLVER,
            },
            "required": ["user_id", "organization_membership_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_organization_fields",
        "provider": "zendesk",
        "description": "List custom organization field definitions",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_organization_field",
        "provider": "zendesk",
        "description": "Fetch one custom organization field definition",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_field_id": _ORG_FIELD_ID_RESOLVER},
            "required": ["organization_field_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_organization_field",
        "provider": "zendesk",
        "description": "Create a custom organization field (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": _CUSTOM_FIELD_TYPES,
                    "description": "text, textarea, checkbox, date, integer, decimal, regexp, dropdown, multiselect or lookup.",
                },
                "key": {
                    "type": "string",
                    "description": "Unique key used in organization_fields, e.g. tier.",
                },
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_CUSTOM_FIELD_PROPS,
            },
            "required": ["type", "key", "title"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_organization_field",
        "provider": "zendesk",
        "description": "Update a custom organization field (admin only); custom_field_options replaces every option",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_field_id": _ORG_FIELD_ID_RESOLVER,
                "title": {
                    "type": "string",
                    "description": "Field title shown to agents.",
                },
                **_CUSTOM_FIELD_PROPS,
            },
            "required": ["organization_field_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_organization_field",
        "provider": "zendesk",
        "description": "Delete a custom organization field and its values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_field_id": _ORG_FIELD_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["organization_field_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]


_GROUP_ID = {**_GROUP_ID_RESOLVER, "description": "Group ID from list_groups."}

_GROUP_MEMBERSHIP_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_group_memberships",
    "x-enum-value-path": "$.group_memberships[*].id",
    "x-enum-label-path": "$.group_memberships[*].id",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Group membership ID from list_group_memberships.",
}

_GROUP_PROPS = {
    "description": {"type": "string", "description": "What the group handles."},
    "is_public": {
        "type": "boolean",
        "description": "Whether the group is public (true) or private (false).",
    },
    "default": {
        "type": "boolean",
        "description": "Make this the account's default group.",
    },
}


GROUP_CAPABILITIES = [
    {
        "capability_id": "zendesk.get_group",
        "provider": "zendesk",
        "description": "Fetch one agent group",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _GROUP_ID},
            "required": ["group_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_assignable_groups",
        "provider": "zendesk",
        "description": "List groups that tickets can be assigned to",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_group",
        "provider": "zendesk",
        "description": "Create an agent group (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name agents see in the group picker, e.g. Billing.",
                },
                **_GROUP_PROPS,
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_group",
        "provider": "zendesk",
        "description": "Rename or update an agent group (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _GROUP_ID,
                "name": {
                    "type": "string",
                    "description": "Name agents see in the group picker.",
                },
                **_GROUP_PROPS,
            },
            "required": ["group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_group",
        "provider": "zendesk",
        "description": "Delete an agent group; its tickets become unassigned",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _GROUP_ID, "confirm": _CONFIRM},
            "required": ["group_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_group_memberships",
        "provider": "zendesk",
        "description": "List which agents belong to which groups, optionally for one agent or group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Only memberships of this agent, from list_agents.",
                },
                "group_id": {
                    **_GROUP_ID_RESOLVER,
                    "description": "Only memberships of this group, from list_groups.",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_group_membership",
        "provider": "zendesk",
        "description": "Fetch one group membership",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_membership_id": _GROUP_MEMBERSHIP_ID_RESOLVER},
            "required": ["group_membership_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_group_membership",
        "provider": "zendesk",
        "description": "Add an agent to a group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Agent ID from list_agents.",
                },
                "group_id": _GROUP_ID,
                "default": {
                    "type": "boolean",
                    "description": "Make this the agent's default group.",
                },
            },
            "required": ["user_id", "group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_group_membership",
        "provider": "zendesk",
        "description": "Remove an agent from a group",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_membership_id": _GROUP_MEMBERSHIP_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["group_membership_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.set_default_group",
        "provider": "zendesk",
        "description": "Make one of an agent's group memberships their default",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Agent ID from list_agents.",
                },
                "group_membership_id": _GROUP_MEMBERSHIP_ID_RESOLVER,
            },
            "required": ["user_id", "group_membership_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]


_CONDITION_LIST = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "field": {
                "type": "string",
                "description": "Ticket property to test, e.g. status or group_id.",
            },
            "operator": {
                "type": "string",
                "description": "Comparison, e.g. is, is_not, less_than, includes.",
            },
            "value": {"description": "Value to compare against."},
        },
        "required": ["field", "operator"],
    },
}

_CONDITIONS = {
    "type": "object",
    "description": "Conditions; every 'all' entry must match and at least one 'any' entry.",
    "properties": {
        "all": {**_CONDITION_LIST, "description": "Conditions that must all match."},
        "any": {
            **_CONDITION_LIST,
            "description": "Conditions where at least one must match.",
        },
    },
}

_ACTIONS = {
    "type": "array",
    "description": "Actions to run, e.g. field status with value solved.",
    "items": {
        "type": "object",
        "properties": {
            "field": {
                "type": "string",
                "description": "Ticket property or action name to set.",
            },
            "value": {"description": "Value to set; some actions take an array."},
        },
        "required": ["field"],
    },
}

_RESTRICTION = {
    "type": "object",
    "description": "Limit who can use it to one group or user; omit for everyone.",
    "properties": {
        "type": {
            "type": "string",
            "enum": ["Group", "User"],
            "description": "Whether the restriction is a group or a user.",
        },
        "id": {"type": "integer", "description": "User ID when type is User."},
        "ids": {
            "type": "array",
            "items": {"type": "integer"},
            "description": "Group IDs from list_groups when type is Group.",
        },
    },
    "required": ["type"],
}

_RULE_TITLE = {"type": "string", "description": "Name shown in Admin Center."}
_RULE_ACTIVE = {"type": "boolean", "description": "Whether the rule is in use."}
_RULE_POSITION = {"type": "integer", "description": "Order in which rules run."}
_RULE_DESCRIPTION = {"type": "string", "description": "What the rule is for."}
_RULE_QUERY = {"type": "string", "description": "Text to match in the title."}

_TRIGGER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_triggers",
    "x-enum-value-path": "$.triggers[*].id",
    "x-enum-label-path": "$.triggers[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Trigger ID from list_triggers.",
}

_TRIGGER_CATEGORY_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_trigger_categories",
    "x-enum-value-path": "$.trigger_categories[*].id",
    "x-enum-label-path": "$.trigger_categories[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Trigger category ID from list_trigger_categories.",
}

_AUTOMATION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_automations",
    "x-enum-value-path": "$.automations[*].id",
    "x-enum-label-path": "$.automations[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Automation ID from list_automations.",
}

_SLA_POLICY_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_sla_policies",
    "x-enum-value-path": "$.sla_policies[*].id",
    "x-enum-label-path": "$.sla_policies[*].title",
    "description": "SLA policy ID from list_sla_policies.",
}

_MACRO_ID = {**_MACRO_ID_RESOLVER, "description": "Macro ID from list_macros."}
_VIEW_ID = {**_VIEW_ID_RESOLVER, "description": "View ID from list_views."}

_TRIGGER_PROPS = {
    "description": _RULE_DESCRIPTION,
    "active": _RULE_ACTIVE,
    "position": _RULE_POSITION,
    "category_id": {
        **_TRIGGER_CATEGORY_ID_RESOLVER,
        "description": "Trigger category ID from list_trigger_categories.",
    },
    "conditions": _CONDITIONS,
    "actions": _ACTIONS,
}

_AUTOMATION_PROPS = {
    "active": _RULE_ACTIVE,
    "position": _RULE_POSITION,
    "conditions": {
        **_CONDITIONS,
        "description": "Conditions; must include a time-based condition such as hours_since_created.",
    },
    "actions": _ACTIONS,
}

_MACRO_PROPS = {
    "description": _RULE_DESCRIPTION,
    "active": _RULE_ACTIVE,
    "restriction": _RESTRICTION,
    "actions": {
        **_ACTIONS,
        "description": "Changes the macro applies, e.g. comment_value_html or status.",
    },
}

_VIEW_PROPS = {
    "description": _RULE_DESCRIPTION,
    "active": _RULE_ACTIVE,
    "position": _RULE_POSITION,
    "restriction": _RESTRICTION,
    "all": {
        **_CONDITION_LIST,
        "description": "Conditions that must all match; needs one on status or type.",
    },
    "any": {
        **_CONDITION_LIST,
        "description": "Conditions where at least one must match.",
    },
    "output": {
        "type": "object",
        "description": "Columns, grouping, and sort order of the view.",
        "properties": {
            "columns": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Columns to show, e.g. subject, requester, updated.",
            },
            "group_by": {
                "type": "string",
                "description": "Column ID from the view output, e.g. status or assignee.",
            },
            "group_order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "asc or desc order for the grouped column.",
            },
            "sort_by": {
                "type": "string",
                "description": "Column ID from the view output, e.g. created or priority.",
            },
            "sort_order": {
                "type": "string",
                "enum": ["asc", "desc"],
                "description": "asc for oldest or A to Z first, desc for newest or Z to A first.",
            },
        },
    },
}

_SLA_PROPS = {
    "description": _RULE_DESCRIPTION,
    "position": _RULE_POSITION,
    "filter": {
        **_CONDITIONS,
        "description": "Which tickets the policy applies to, as all and any conditions.",
    },
    "policy_metrics": {
        "type": "array",
        "description": "Targets per priority and metric.",
        "items": {
            "type": "object",
            "properties": {
                "priority": {
                    "type": "string",
                    "enum": ["low", "normal", "high", "urgent"],
                    "description": "Ticket priority the target applies to.",
                },
                "metric": {
                    "type": "string",
                    "enum": [
                        "first_reply_time",
                        "next_reply_time",
                        "periodic_update_time",
                        "requester_wait_time",
                        "agent_work_time",
                        "pausable_update_time",
                    ],
                    "description": "Metric the target applies to, e.g. first_reply_time.",
                },
                "target": {"type": "integer", "description": "Target in minutes."},
                "business_hours": {
                    "type": "boolean",
                    "description": "Whether the target counts business hours only.",
                },
            },
            "required": ["priority", "metric", "target", "business_hours"],
        },
    },
}


def _rule_caps(
    noun: str,
    rule_id: dict,
    id_name: str,
    props: dict,
    create_required: list[str],
    label: str,
) -> list[dict]:
    """get/create/update/delete declarations for one business-rule resource."""
    article = "an" if label[0] in "aeiouS" else "a"
    return [
        {
            "capability_id": f"zendesk.get_{noun}",
            "provider": "zendesk",
            "description": f"Fetch one {label}",
            "parameter_schema": {
                "type": "object",
                "properties": {id_name: rule_id},
                "required": [id_name],
            },
            "required_scopes": [],
        },
        {
            "capability_id": f"zendesk.create_{noun}",
            "provider": "zendesk",
            "description": f"Create {article} {label}",
            "parameter_schema": {
                "type": "object",
                "properties": {"title": _RULE_TITLE, **props},
                "required": create_required,
            },
            "required_scopes": [],
            "destructive": True,
        },
        {
            "capability_id": f"zendesk.update_{noun}",
            "provider": "zendesk",
            "description": f"Update {article} {label}; arrays you send replace the existing ones",
            "parameter_schema": {
                "type": "object",
                "properties": {id_name: rule_id, "title": _RULE_TITLE, **props},
                "required": [id_name],
            },
            "required_scopes": [],
            "destructive": True,
        },
        {
            "capability_id": f"zendesk.delete_{noun}",
            "provider": "zendesk",
            "description": f"Delete {article} {label}",
            "parameter_schema": {
                "type": "object",
                "properties": {id_name: rule_id, "confirm": _CONFIRM},
                "required": [id_name, "confirm"],
            },
            "required_scopes": [],
            "destructive": True,
        },
    ]


def _rule_search_cap(noun: str, label: str) -> dict:
    return {
        "capability_id": f"zendesk.search_{noun}",
        "provider": "zendesk",
        "description": f"Search {label} by title",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _RULE_QUERY,
                "active": {
                    "type": "boolean",
                    "description": "Only active (true) or inactive (false) results.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": [],
    }


BUSINESS_RULE_CAPABILITIES = [
    {
        "capability_id": "zendesk.list_triggers",
        "provider": "zendesk",
        "description": "List ticket triggers (rules that run when tickets are created or updated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {"type": "boolean", "description": "Only active triggers."},
                "category_id": {
                    **_TRIGGER_CATEGORY_ID_RESOLVER,
                    "description": "Only triggers in this category.",
                },
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "alphabetical",
                        "created_at",
                        "updated_at",
                        "usage_1h",
                        "usage_24h",
                        "usage_7d",
                        "usage_30d",
                    ],
                    "description": "Sort key; pick one of the listed values.",
                },
                "sort_order": _SORT_ORDER,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    _rule_search_cap("triggers", "ticket triggers"),
    *_rule_caps(
        "trigger",
        _TRIGGER_ID_RESOLVER,
        "trigger_id",
        _TRIGGER_PROPS,
        ["title", "conditions", "actions"],
        "ticket trigger",
    ),
    {
        "capability_id": "zendesk.list_trigger_categories",
        "provider": "zendesk",
        "description": "List ticket trigger categories",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort": {
                    "type": "string",
                    "enum": [
                        "position",
                        "-position",
                        "name",
                        "-name",
                        "created_at",
                        "-created_at",
                        "updated_at",
                        "-updated_at",
                    ],
                    "description": "Sort field; prefix with - for descending.",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_trigger_category",
        "provider": "zendesk",
        "description": "Fetch one trigger category",
        "parameter_schema": {
            "type": "object",
            "properties": {"trigger_category_id": _TRIGGER_CATEGORY_ID_RESOLVER},
            "required": ["trigger_category_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_trigger_category",
        "provider": "zendesk",
        "description": "Create a trigger category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name shown in Admin Center, e.g. Notifications.",
                },
                "position": {
                    "type": "integer",
                    "description": "Lower numbers show first (0 is the top).",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_trigger_category",
        "provider": "zendesk",
        "description": "Rename or reorder a trigger category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_category_id": _TRIGGER_CATEGORY_ID_RESOLVER,
                "name": {
                    "type": "string",
                    "description": "Name shown in Admin Center.",
                },
                "position": {
                    "type": "integer",
                    "description": "Lower numbers show first (0 is the top).",
                },
            },
            "required": ["trigger_category_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_trigger_category",
        "provider": "zendesk",
        "description": "Delete an empty trigger category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "trigger_category_id": _TRIGGER_CATEGORY_ID_RESOLVER,
                "confirm": _CONFIRM,
            },
            "required": ["trigger_category_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_automations",
        "provider": "zendesk",
        "description": "List automations (time-based rules that run hourly)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {
                    "type": "boolean",
                    "description": "Only active automations.",
                },
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "alphabetical",
                        "created_at",
                        "updated_at",
                        "usage_1h",
                        "usage_24h",
                        "usage_7d",
                        "position",
                    ],
                    "description": "Sort key; pick one of the listed values.",
                },
                "sort_order": _SORT_ORDER,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    _rule_search_cap("automations", "automations"),
    *_rule_caps(
        "automation",
        _AUTOMATION_ID_RESOLVER,
        "automation_id",
        _AUTOMATION_PROPS,
        ["title", "conditions", "actions"],
        "automation",
    ),
    _rule_search_cap("macros", "macros"),
    *_rule_caps(
        "macro", _MACRO_ID, "macro_id", _MACRO_PROPS, ["title", "actions"], "macro"
    ),
    _rule_search_cap("views", "views"),
    *_rule_caps("view", _VIEW_ID, "view_id", _VIEW_PROPS, ["title", "all"], "view"),
    {
        "capability_id": "zendesk.count_view_tickets",
        "provider": "zendesk",
        "description": "Count the tickets currently in a view",
        "parameter_schema": {
            "type": "object",
            "properties": {"view_id": _VIEW_ID},
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_sla_policies",
        "provider": "zendesk",
        "description": "List SLA policies (Professional plan and above)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    *_rule_caps(
        "sla_policy",
        _SLA_POLICY_ID_RESOLVER,
        "sla_policy_id",
        _SLA_PROPS,
        ["title", "filter", "policy_metrics"],
        "SLA policy",
    ),
]


_START_TIME = {
    "type": "integer",
    "description": "Unix time in seconds to start from; must be over a minute in the past.",
}

_EXPORT_PER_PAGE = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
    "description": "Records per page, up to 1000.",
}

_CURSOR_EXPORT_PROPS = {
    "start_time": {
        **_START_TIME,
        "description": "Unix time in seconds to start from; used on the first call.",
    },
    "cursor": {
        "type": "string",
        "description": "after_cursor from the previous response; replaces start_time.",
    },
    "per_page": _EXPORT_PER_PAGE,
}

_SEARCH_QUERY = {
    "type": "string",
    "description": "Zendesk search syntax, e.g. 'type:user email:a@b.com' or 'acme'.",
}


TICKET_MANAGEMENT_CAPABILITIES = [
    # -- Tags ----------------------------------------------------------------
    {
        "capability_id": "zendesk.list_tags",
        "provider": "zendesk",
        "description": "List the most used tags in the account with usage counts",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.autocomplete_tags",
        "provider": "zendesk",
        "description": "Find existing tags that start with the given text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 2,
                    "description": "First letters of the tag, at least 2.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_tags",
        "provider": "zendesk",
        "description": "List the tags on a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _ticket_id()},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.set_ticket_tags",
        "provider": "zendesk",
        "description": "Replace all tags on a ticket with the given list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _ticket_id(),
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Complete new tag list; an empty list removes all tags.",
                },
            },
            "required": ["ticket_id", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Search --------------------------------------------------------------
    {
        "capability_id": "zendesk.search_all",
        "provider": "zendesk",
        "description": "Search tickets, users, organizations, and groups together",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _SEARCH_QUERY,
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "updated_at",
                        "created_at",
                        "priority",
                        "status",
                        "ticket_type",
                    ],
                    "description": "Field to sort by; relevance when omitted.",
                },
                "sort_order": _SORT_ORDER,
                "per_page": {
                    **_PER_PAGE_50,
                    "description": "Results per page, up to 100.",
                },
                "page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Page number; search returns at most 1000 results.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.count_search_results",
        "provider": "zendesk",
        "description": "Count how many records match a search query",
        "parameter_schema": {
            "type": "object",
            "properties": {"query": _SEARCH_QUERY},
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.export_search_results",
        "provider": "zendesk",
        "description": "Page through every match of a search beyond the 1000-result limit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _SEARCH_QUERY,
                "type": {
                    "type": "string",
                    "enum": ["ticket", "user", "organization", "group"],
                    "description": "Record type to export.",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": _PAGE_AFTER,
            },
            "required": ["query", "type"],
        },
        "required_scopes": [],
    },
    # -- Satisfaction --------------------------------------------------------
    {
        "capability_id": "zendesk.get_satisfaction_rating",
        "provider": "zendesk",
        "description": "Fetch one CSAT satisfaction rating",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "satisfaction_rating_id": {
                    "type": "string",
                    "x-enum-from": "zendesk.list_satisfaction_ratings",
                    "x-enum-value-path": "$.satisfaction_ratings[*].id",
                    "x-enum-label-path": "$.satisfaction_ratings[*].score",
                    "x-enum-has-more-path": "$.meta.has_more",
                    "description": "Rating ID from list_satisfaction_ratings.",
                },
            },
            "required": ["satisfaction_rating_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_satisfaction_reasons",
        "provider": "zendesk",
        "description": "List the reasons customers can pick when giving a bad rating",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    # -- Incremental exports -------------------------------------------------
    {
        "capability_id": "zendesk.incremental_tickets",
        "provider": "zendesk",
        "description": "Export tickets changed since a time, for sync jobs (admin only)",
        "parameter_schema": {"type": "object", "properties": _CURSOR_EXPORT_PROPS},
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.incremental_users",
        "provider": "zendesk",
        "description": "Export users changed since a time, for sync jobs (admin only)",
        "parameter_schema": {"type": "object", "properties": _CURSOR_EXPORT_PROPS},
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.incremental_organizations",
        "provider": "zendesk",
        "description": "Export organizations changed since a time (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    **_START_TIME,
                    "description": "Unix seconds; use end_time from the previous page to continue.",
                },
                "per_page": _EXPORT_PER_PAGE,
            },
            "required": ["start_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.incremental_ticket_events",
        "provider": "zendesk",
        "description": "Export ticket change events since a time (admin only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    **_START_TIME,
                    "description": "Unix seconds; use end_time from the previous page to continue.",
                },
                "per_page": _EXPORT_PER_PAGE,
            },
            "required": ["start_time"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.incremental_ticket_metric_events",
        "provider": "zendesk",
        "description": "Export SLA and reply-time metric events since a time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    **_START_TIME,
                    "description": "Unix seconds; use end_time from the previous page to continue.",
                },
                "per_page": _EXPORT_PER_PAGE,
            },
            "required": ["start_time"],
        },
        "required_scopes": [],
    },
]


_HC_LOCALE = {
    "type": "string",
    "description": "Help Center locale such as en-us; defaults to the account default.",
}

_ARTICLE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_articles",
    "x-enum-value-path": "$.articles[*].id",
    "x-enum-label-path": "$.articles[*].title",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Article ID from list_articles or search_help_center.",
}

_SECTION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_sections",
    "x-enum-value-path": "$.sections[*].id",
    "x-enum-label-path": "$.sections[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Section ID from list_sections.",
}

_CATEGORY_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_categories",
    "x-enum-value-path": "$.categories[*].id",
    "x-enum-label-path": "$.categories[*].name",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Category ID from list_categories.",
}

_PERMISSION_GROUP_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_permission_groups",
    "x-enum-value-path": "$.permission_groups[*].id",
    "x-enum-label-path": "$.permission_groups[*].name",
    "description": "Permission group ID from list_permission_groups; controls who can edit.",
}

_USER_SEGMENT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_user_segments",
    "x-enum-value-path": "$.user_segments[*].id",
    "x-enum-label-path": "$.user_segments[*].name",
    "description": "User segment ID from list_user_segments; omit to make it visible to everyone.",
}

_HC_SORT = {
    "type": "string",
    "enum": ["position", "title", "created_at", "updated_at"],
    "description": "Sort key; pick one of the listed values.",
}

_HC_PAGE_SIZE = {**_PAGE_SIZE_100, "default": 30}

_ARTICLE_META_PROPS = {
    "draft": {"type": "boolean", "description": "Keep the article unpublished."},
    "promoted": {
        "type": "boolean",
        "description": "Pin the article to the top of its section.",
    },
    "position": {"type": "integer", "description": "Order within the section."},
    "label_names": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Labels used by search and the Answer Bot; replaces the set.",
    },
    "author_id": {
        **_AGENT_ID_RESOLVER,
        "description": "Agent ID from list_agents to credit as author.",
    },
}


HELP_CENTER_CAPABILITIES = [
    {
        "capability_id": "zendesk.list_articles",
        "provider": "zendesk",
        "description": "List Help Center articles, optionally by section, category, or author",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "locale": _HC_LOCALE,
                "section_id": {
                    **_SECTION_ID_RESOLVER,
                    "description": "Only articles in this section.",
                },
                "category_id": {
                    **_CATEGORY_ID_RESOLVER,
                    "description": "Only articles in this category.",
                },
                "author_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Only articles by this agent, from list_agents.",
                },
                "label_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only articles with all of these labels.",
                },
                "sort_by": _HC_SORT,
                "sort_order": _SORT_ORDER,
                "page[size]": _HC_PAGE_SIZE,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_article",
        "provider": "zendesk",
        "description": "Fetch one Help Center article with its HTML body",
        "parameter_schema": {
            "type": "object",
            "properties": {"article_id": _ARTICLE_ID_RESOLVER, "locale": _HC_LOCALE},
            "required": ["article_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_article",
        "provider": "zendesk",
        "description": "Create a Help Center article in a section",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "section_id": _SECTION_ID_RESOLVER,
                "title": {
                    "type": "string",
                    "description": "Headline shown in the Help Center.",
                },
                "body": {"type": "string", "description": "Article body as HTML."},
                "locale": _HC_LOCALE,
                "permission_group_id": _PERMISSION_GROUP_ID_RESOLVER,
                "user_segment_id": _USER_SEGMENT_ID_RESOLVER,
                "notify_subscribers": {
                    "type": "boolean",
                    "description": "Email section subscribers about the new article.",
                },
                **_ARTICLE_META_PROPS,
            },
            "required": ["section_id", "title", "permission_group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_article",
        "provider": "zendesk",
        "description": "Change article settings such as section, visibility, or labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "article_id": _ARTICLE_ID_RESOLVER,
                "section_id": {
                    **_SECTION_ID_RESOLVER,
                    "description": "Section ID from list_sections to move the article to.",
                },
                "permission_group_id": _PERMISSION_GROUP_ID_RESOLVER,
                "user_segment_id": _USER_SEGMENT_ID_RESOLVER,
                "comments_disabled": {
                    "type": "boolean",
                    "description": "Turn comments off for the article.",
                },
                **_ARTICLE_META_PROPS,
            },
            "required": ["article_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_article_translation",
        "provider": "zendesk",
        "description": "Change an article's title or body in one locale",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "article_id": _ARTICLE_ID_RESOLVER,
                "locale": {
                    **_HC_LOCALE,
                    "description": "Locale of the translation to edit, e.g. en-us.",
                },
                "title": {
                    "type": "string",
                    "description": "Headline shown in the Help Center for this locale.",
                },
                "body": {"type": "string", "description": "New body as HTML."},
                "draft": {
                    "type": "boolean",
                    "description": "Keep this translation unpublished.",
                },
                "outdated": {
                    "type": "boolean",
                    "description": "Flag the translation as out of date.",
                },
            },
            "required": ["article_id", "locale"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_article_translations",
        "provider": "zendesk",
        "description": "List all locale versions of an article",
        "parameter_schema": {
            "type": "object",
            "properties": {"article_id": _ARTICLE_ID_RESOLVER},
            "required": ["article_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.archive_article",
        "provider": "zendesk",
        "description": "Archive an article; it is unpublished but can be restored in Guide",
        "parameter_schema": {
            "type": "object",
            "properties": {"article_id": _ARTICLE_ID_RESOLVER},
            "required": ["article_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_sections",
        "provider": "zendesk",
        "description": "List Help Center sections, optionally within one category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "locale": _HC_LOCALE,
                "category_id": {
                    **_CATEGORY_ID_RESOLVER,
                    "description": "Only sections in this category.",
                },
                "sort_by": _HC_SORT,
                "sort_order": _SORT_ORDER,
                "page[size]": _HC_PAGE_SIZE,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_section",
        "provider": "zendesk",
        "description": "Fetch one Help Center section",
        "parameter_schema": {
            "type": "object",
            "properties": {"section_id": _SECTION_ID_RESOLVER, "locale": _HC_LOCALE},
            "required": ["section_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_section",
        "provider": "zendesk",
        "description": "Create a Help Center section in a category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID_RESOLVER,
                "name": {
                    "type": "string",
                    "description": "Title shown in the Help Center, e.g. Getting started.",
                },
                "description": {
                    "type": "string",
                    "description": "Short text shown under the section title.",
                },
                "locale": _HC_LOCALE,
                "position": {
                    "type": "integer",
                    "description": "Order within the category.",
                },
                "parent_section_id": {
                    **_SECTION_ID_RESOLVER,
                    "description": "Section ID from list_sections to nest this section under.",
                },
            },
            "required": ["category_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_section",
        "provider": "zendesk",
        "description": "Rename, move, or reorder a Help Center section",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "section_id": _SECTION_ID_RESOLVER,
                "locale": _HC_LOCALE,
                "name": {
                    "type": "string",
                    "description": "Title shown in the Help Center.",
                },
                "description": {
                    "type": "string",
                    "description": "Short text shown under the section title.",
                },
                "position": {
                    "type": "integer",
                    "description": "Order within the category.",
                },
                "category_id": {
                    **_CATEGORY_ID_RESOLVER,
                    "description": "Category ID from list_categories to move the section to.",
                },
                "parent_section_id": {
                    **_SECTION_ID_RESOLVER,
                    "description": "Section ID from list_sections to nest this section under.",
                },
            },
            "required": ["section_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_section",
        "provider": "zendesk",
        "description": "Delete a Help Center section and every article in it",
        "parameter_schema": {
            "type": "object",
            "properties": {"section_id": _SECTION_ID_RESOLVER, "confirm": _CONFIRM},
            "required": ["section_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_categories",
        "provider": "zendesk",
        "description": "List Help Center categories",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "locale": _HC_LOCALE,
                "sort_by": _HC_SORT,
                "sort_order": _SORT_ORDER,
                "page[size]": _HC_PAGE_SIZE,
                "page[after]": _PAGE_AFTER,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_category",
        "provider": "zendesk",
        "description": "Fetch one Help Center category",
        "parameter_schema": {
            "type": "object",
            "properties": {"category_id": _CATEGORY_ID_RESOLVER, "locale": _HC_LOCALE},
            "required": ["category_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_category",
        "provider": "zendesk",
        "description": "Create a Help Center category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name shown in Admin Center, e.g. Notifications.",
                },
                "description": {
                    "type": "string",
                    "description": "Short text shown under the category title.",
                },
                "locale": _HC_LOCALE,
                "position": {
                    "type": "integer",
                    "description": "Lower numbers show first (0 is the top).",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.update_category",
        "provider": "zendesk",
        "description": "Rename or reorder a Help Center category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _CATEGORY_ID_RESOLVER,
                "locale": _HC_LOCALE,
                "name": {
                    "type": "string",
                    "description": "Name shown in Admin Center.",
                },
                "description": {
                    "type": "string",
                    "description": "Short text shown under the category title.",
                },
                "position": {
                    "type": "integer",
                    "description": "Lower numbers show first (0 is the top).",
                },
            },
            "required": ["category_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.delete_category",
        "provider": "zendesk",
        "description": "Delete a Help Center category with all its sections and articles",
        "parameter_schema": {
            "type": "object",
            "properties": {"category_id": _CATEGORY_ID_RESOLVER, "confirm": _CONFIRM},
            "required": ["category_id", "confirm"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.list_permission_groups",
        "provider": "zendesk",
        "description": "List Guide permission groups (who can edit and publish articles)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_user_segments",
        "provider": "zendesk",
        "description": "List Help Center user segments (who can view content)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "built_in": {
                    "type": "boolean",
                    "description": "Only built-in (true) or custom (false) segments.",
                },
            },
        },
        "required_scopes": [],
    },
]


def _resolver(
    cap: str, list_key: str, label: str, description: str, paged=True
) -> dict:
    out = {
        "type": "string",
        "x-enum-from": f"zendesk.{cap}",
        "x-enum-value-path": f"$.{list_key}[*].id",
        "x-enum-label-path": f"$.{list_key}[*].{label}",
        "description": description,
    }
    if paged:
        out["x-enum-has-more-path"] = "$.meta.has_more"
    return out


def _cap(
    cid: str,
    description: str,
    properties: dict,
    required: tuple[str, ...] = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"zendesk.{cid}",
        "provider": "zendesk",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _crud_caps(
    noun: str,
    label: str,
    id_name: str,
    id_schema: dict,
    props: dict,
    create_required: tuple[str, ...],
    ops: tuple[str, ...] = ("get", "create", "update", "delete"),
) -> list[dict]:
    """get/create/update/delete declarations for one simple resource."""
    article = "an" if label[0] in "aeiou" else "a"
    caps = []
    if "get" in ops:
        caps.append(
            _cap(f"get_{noun}", f"Fetch one {label}", {id_name: id_schema}, (id_name,))
        )
    if "create" in ops:
        caps.append(
            _cap(
                f"create_{noun}",
                f"Create {article} {label}",
                dict(props),
                create_required,
                destructive=True,
            )
        )
    if "update" in ops:
        caps.append(
            _cap(
                f"update_{noun}",
                f"Update {article} {label}; only the fields you send change",
                {id_name: id_schema, **props},
                (id_name,),
                destructive=True,
            )
        )
    if "delete" in ops:
        caps.append(
            _cap(
                f"delete_{noun}",
                f"Delete {article} {label}",
                {id_name: id_schema, "confirm": _CONFIRM},
                (id_name, "confirm"),
                destructive=True,
            )
        )
    return caps


_PAGING = {"page[size]": _PAGE_SIZE_100, "page[after]": _PAGE_AFTER}


def _ids_param(source: str, max_items: int = 100) -> dict:
    return {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": max_items,
        "description": f"IDs from {source}, up to {max_items}.",
    }


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _obj(description: str) -> dict:
    return {"type": "object", "description": description}


_BULK_TICKET_ITEM = {
    "type": "object",
    "properties": {
        "subject": _str("Ticket subject line."),
        "comment_body": _str("First comment on the ticket."),
        "public": _bool("Whether the first comment is public; defaults to true."),
        "requester_id": {**_USER_ID, "description": "Requester ID from search_users."},
        "assignee_id": {
            **_AGENT_ID_RESOLVER,
            "description": "Agent ID from list_agents.",
        },
        "group_id": _GROUP_ID,
        "organization_id": _ORGANIZATION_ID,
        "status": _str("Ticket status, e.g. new, open or pending."),
        "priority": _str("urgent, high, normal or low."),
        "type": _str("problem, incident, question or task."),
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Lowercase tags without spaces, e.g. vip or billing.",
        },
        "external_id": _str("Your own ID for the ticket."),
    },
    "required": ["subject", "comment_body"],
}

_IMPORT_COMMENT = {
    "type": "object",
    "properties": {
        "body": _str("Plain text of the comment as readers see it."),
        "html_body": _str("Comment as HTML; overrides body when set."),
        "public": _bool("Whether the comment is public."),
        "author_id": {**_USER_ID, "description": "Author ID from search_users."},
        "created_at": _str("Original time of the comment, ISO 8601."),
    },
    "required": ["body"],
}

_IMPORT_TICKET_PROPS = {
    "subject": _str("Ticket subject line."),
    "requester_id": {**_USER_ID, "description": "Requester ID from search_users."},
    "description": _str("First comment text when comments is not given."),
    "assignee_id": {**_AGENT_ID_RESOLVER, "description": "Agent ID from list_agents."},
    "group_id": _GROUP_ID,
    "organization_id": _ORGANIZATION_ID,
    "status": _str("Ticket status; closed tickets stay closed."),
    "priority": _str("urgent, high, normal or low."),
    "type": _str("problem, incident, question or task."),
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Lowercase tags without spaces, e.g. vip or billing.",
    },
    "external_id": _str("ID of the ticket in the system you import from."),
    "created_at": _str("Original creation time, ISO 8601."),
    "updated_at": _str("Original last update time, ISO 8601."),
    "solved_at": _str("Original solve time, ISO 8601."),
    "comments": {
        "type": "array",
        "items": _IMPORT_COMMENT,
        "description": "Historical comments in order, oldest first.",
    },
}

_ARCHIVE_IMMEDIATELY = _bool(
    "Archive closed tickets right away; use for imports over 750k."
)

_SUSPENDED_TICKET_IDS = _ids_param("list_suspended_tickets")

_ACTIVITY_ID_RESOLVER = _resolver(
    "list_ticket_activities",
    "activities",
    "title",
    "Activity ID from list_ticket_activities.",
)

_EMAIL_NOTIFICATION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "zendesk.list_email_notifications",
    "x-enum-value-path": "$.email_notifications[*].notification_id",
    "x-enum-label-path": "$.email_notifications[*].notification_id",
    "x-enum-has-more-path": "$.meta.has_more",
    "description": "Notification ID from list_email_notifications.",
}

_SHARING_AGREEMENT_ID = _resolver(
    "list_sharing_agreements",
    "sharing_agreements",
    "name",
    "Sharing agreement ID from list_sharing_agreements.",
    paged=False,
)

_ATTACHMENT_ID = _str("Attachment ID from a ticket comment's attachments list.")
_COMMENT_ID = _str("Comment ID from list_ticket_comments.")


def _field_option_caps(
    noun: str, label: str, id_name: str, field_id: dict
) -> list[dict]:
    article = "an" if label[0] in "aeiou" else "a"
    option_id = {
        "type": "string",
        "x-enum-from": f"zendesk.list_{noun}_field_options",
        "x-enum-value-path": "$.custom_field_options[*].id",
        "x-enum-label-path": "$.custom_field_options[*].name",
        "x-enum-has-more-path": "$.meta.has_more",
        "description": f"Option ID from list_{noun}_field_options.",
    }
    return [
        _cap(
            f"list_{noun}_field_options",
            f"List the options of a drop-down or multi-select {label} field",
            {id_name: field_id, **_PAGING},
            (id_name,),
        ),
        _cap(
            f"get_{noun}_field_option",
            f"Fetch one option of {article} {label} field",
            {id_name: field_id, "option_id": option_id},
            (id_name, "option_id"),
        ),
        _cap(
            f"upsert_{noun}_field_option",
            f"Add an option to {article} {label} field, or rename one when option_id is set",
            {
                id_name: field_id,
                "name": _str("Option label shown to users."),
                "value": _str("Tag value stored when the option is picked."),
                "position": _int("Order of the option in the list."),
                "option_id": {**option_id, "description": "Existing option to update."},
            },
            (id_name, "name", "value"),
            destructive=True,
        ),
        _cap(
            f"delete_{noun}_field_option",
            f"Delete an option from {article} {label} field",
            {id_name: field_id, "option_id": option_id, "confirm": _CONFIRM},
            (id_name, "option_id", "confirm"),
            destructive=True,
        ),
    ]


TICKET_EXTRA_CAPABILITIES = [
    _cap(
        "create_many_tickets",
        "Create up to 100 tickets in one background job",
        {
            "tickets": {
                "type": "array",
                "items": _BULK_TICKET_ITEM,
                "minItems": 1,
                "maxItems": 100,
                "description": "Tickets to create, up to 100.",
            }
        },
        ("tickets",),
        destructive=True,
    ),
    _cap(
        "mark_many_tickets_spam",
        "Mark up to 100 tickets as spam and suspend their requesters",
        {"ticket_ids": _TICKET_IDS},
        ("ticket_ids",),
        destructive=True,
    ),
    _cap(
        "autocomplete_problems",
        "Find problem tickets whose subject matches text, to link incidents to",
        {
            "text": _str(
                "At least two characters of the problem ticket subject.", minLength=2
            )
        },
        ("text",),
    ),
    _cap(
        "import_ticket",
        "Import a historical ticket with its original timestamps and comments (admin)",
        {**_IMPORT_TICKET_PROPS, "archive_immediately": _ARCHIVE_IMMEDIATELY},
        ("subject", "requester_id"),
        destructive=True,
    ),
    _cap(
        "import_many_tickets",
        "Import up to 100 historical tickets in one background job (admin)",
        {
            "tickets": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": _IMPORT_TICKET_PROPS,
                    "required": ["subject", "requester_id"],
                },
                "minItems": 1,
                "maxItems": 100,
                "description": "Tickets to import, up to 100.",
            },
            "archive_immediately": _ARCHIVE_IMMEDIATELY,
        },
        ("tickets",),
        destructive=True,
    ),
    _cap(
        "restore_many_deleted_tickets",
        "Restore up to 100 soft-deleted tickets",
        {"ticket_ids": _ids_param("list_deleted_tickets")},
        ("ticket_ids",),
        destructive=True,
    ),
    _cap(
        "permanently_delete_many_tickets",
        "Permanently erase up to 100 soft-deleted tickets; this cannot be undone",
        {"ticket_ids": _ids_param("list_deleted_tickets"), "confirm": _CONFIRM},
        ("ticket_ids", "confirm"),
        destructive=True,
    ),
    _cap(
        "count_ticket_comments",
        "Count the comments on a ticket",
        {"ticket_id": _ticket_id()},
        ("ticket_id",),
    ),
    _cap(
        "redact_comment_content",
        "Redact text or attachments in a comment using agent workspace redaction",
        {
            "comment_id": _COMMENT_ID,
            "ticket_id": _ticket_id(),
            "html_body": _str(
                "Comment HTML with the parts to remove wrapped in <redact> tags."
            ),
            "external_attachment_urls": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Attachment URLs from the comment to redact.",
            },
            "confirm": _CONFIRM,
        },
        ("comment_id", "ticket_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_all_ticket_audits",
        "List ticket audits across the whole account, newest first (admin)",
        dict(_PAGING),
    ),
    _cap(
        "make_ticket_audit_private",
        "Make every comment in a ticket audit private",
        {
            "ticket_id": _ticket_id(),
            "audit_id": _str("Audit ID from list_ticket_audits."),
        },
        ("ticket_id", "audit_id"),
        destructive=True,
    ),
    _cap(
        "list_ticket_activities",
        "List recent ticket activity on tickets assigned to or followed by the token owner",
        {
            "since": _str("Only activity after this time, ISO 8601 UTC."),
            **_PAGING,
        },
    ),
    _cap(
        "get_ticket_activity",
        "Fetch one ticket activity",
        {"activity_id": _ACTIVITY_ID_RESOLVER},
        ("activity_id",),
    ),
    _cap(
        "list_ticket_skips",
        "List tickets skipped in play mode, optionally for one ticket or one agent",
        {
            "ticket_id": _ticket_id("Only skips of this ticket, from list_tickets."),
            "user_id": {
                **_AGENT_ID_RESOLVER,
                "description": "Only skips by this agent.",
            },
            "sort_order": _SORT_ORDER,
            **_PAGING,
        },
    ),
    _cap(
        "create_ticket_skip",
        "Record that the token owner skipped a ticket, with a reason",
        {
            "ticket_id": _ticket_id(),
            "reason": _str("Why the ticket was skipped."),
        },
        ("ticket_id", "reason"),
        destructive=True,
    ),
    _cap(
        "recover_many_suspended_tickets",
        "Recover up to 100 suspended tickets into normal tickets",
        {"suspended_ticket_ids": _SUSPENDED_TICKET_IDS},
        ("suspended_ticket_ids",),
        destructive=True,
    ),
    _cap(
        "delete_many_suspended_tickets",
        "Delete up to 100 suspended tickets",
        {"suspended_ticket_ids": _SUSPENDED_TICKET_IDS, "confirm": _CONFIRM},
        ("suspended_ticket_ids", "confirm"),
        destructive=True,
    ),
    _cap(
        "export_suspended_tickets",
        "Start a CSV export of suspended tickets, emailed to the token owner",
        {},
    ),
    _cap(
        "upload_attachment",
        "Upload a file up to 2 MB and get a token to attach it to a ticket comment",
        {
            "filename": _str("Name shown on the attachment, e.g. invoice.pdf."),
            "content_base64": _str("File content encoded as base64."),
            "content_type": _str(
                "MIME type of the file, e.g. application/pdf. Defaults to application/binary."
            ),
            "token": _str(
                "Token from an earlier upload_attachment, to add this file to the same upload."
            ),
        },
        ("filename", "content_base64"),
        destructive=True,
    ),
    _cap(
        "delete_upload",
        "Delete an upload that has not been attached to a comment yet",
        {
            "token": _str("Token returned by upload_attachment."),
            "confirm": _CONFIRM,
        },
        ("token", "confirm"),
        destructive=True,
    ),
    _cap(
        "get_attachment",
        "Fetch one attachment's metadata, download URL and malware scan result",
        {"attachment_id": _ATTACHMENT_ID},
        ("attachment_id",),
    ),
    _cap(
        "update_attachment_malware_override",
        "Allow or block downloads of an attachment flagged as malware (admin)",
        {
            "attachment_id": _ATTACHMENT_ID,
            "malware_access_override": _bool(
                "True lets agents download a flagged file."
            ),
        },
        ("attachment_id", "malware_access_override"),
        destructive=True,
    ),
    _cap(
        "redact_attachment",
        "Permanently replace an attachment on a comment with an empty redacted file",
        {
            "ticket_id": _ticket_id(),
            "comment_id": _COMMENT_ID,
            "attachment_id": _ATTACHMENT_ID,
            "confirm": _CONFIRM,
        },
        ("ticket_id", "comment_id", "attachment_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_email_notifications",
        "List email notifications sent for tickets, optionally for one ticket or comment",
        {
            "ticket_id": _ticket_id(
                "Only notifications for this ticket, from list_tickets."
            ),
            "comment_id": _str(
                "Only notifications for this comment, from list_ticket_comments."
            ),
            "notification_id": _str("Only this notification, from a previous listing."),
            **_PAGING,
        },
    ),
    _cap(
        "get_email_notification",
        "Fetch one email notification with its recipients and delivery status",
        {"notification_id": _EMAIL_NOTIFICATION_ID_RESOLVER},
        ("notification_id",),
    ),
    _cap(
        "get_ticket_conversation_log",
        "List the messaging conversation events on a ticket",
        {"ticket_id": _ticket_id(), **_PAGING},
        ("ticket_id",),
    ),
    *_field_option_caps(
        "ticket", "ticket", "ticket_field_id", _TICKET_FIELD_ID_RESOLVER
    ),
    *_field_option_caps("user", "user", "user_field_id", _USER_FIELD_ID_RESOLVER),
    _cap(
        "clone_ticket_form",
        "Copy a ticket form with its fields and conditions",
        {
            "ticket_form_id": _TICKET_FORM_ID_RESOLVER,
            "prepend_clone_title": _bool("Prefix the copy's name with 'Clone of'."),
        },
        ("ticket_form_id",),
        destructive=True,
    ),
    _cap(
        "reorder_ticket_forms",
        "Set the order of ticket forms shown to agents and end users",
        {
            "ticket_form_ids": {
                **_ids_param("list_ticket_forms", 500),
                "description": "Every ticket form ID from list_ticket_forms, in the new order.",
            }
        },
        ("ticket_form_ids",),
        destructive=True,
    ),
    _cap(
        "show_many_ticket_forms",
        "Fetch several ticket forms by ID",
        {"ticket_form_ids": _ids_param("list_ticket_forms")},
        ("ticket_form_ids",),
    ),
    _cap(
        "list_sharing_agreements",
        "List ticket sharing agreements with other Zendesk accounts",
        {},
    ),
    *_crud_caps(
        "sharing_agreement",
        "ticket sharing agreement",
        "sharing_agreement_id",
        _SHARING_AGREEMENT_ID,
        {"remote_subdomain": _str("Subdomain of the Zendesk account to share with.")},
        ("remote_subdomain",),
        ops=("get", "create", "delete"),
    ),
    _cap(
        "update_sharing_agreement",
        "Accept or decline a ticket sharing agreement; only the status can change",
        {
            "sharing_agreement_id": _SHARING_AGREEMENT_ID,
            "status": _str(
                "accepted or declined, to answer an agreement sent to you.",
                enum=["accepted", "declined"],
            ),
        },
        ("sharing_agreement_id", "status"),
        destructive=True,
    ),
]
_BRAND_ID = _resolver("list_brands", "brands", "name", "Brand ID from list_brands.")

_BRAND_AGENT_ID = _resolver(
    "list_brand_agents",
    "brand_agents",
    "user_id",
    "Brand agent membership ID from list_brand_agents.",
)

_SUPPORT_ADDRESS_ID = _resolver(
    "list_support_addresses",
    "recipient_addresses",
    "email",
    "Support address ID from list_support_addresses.",
)

_CUSTOM_ROLE_ID = _resolver(
    "list_custom_roles",
    "custom_roles",
    "name",
    "Custom role ID from list_custom_roles.",
    paged=False,
)

_SCHEDULE_ID = _resolver(
    "list_schedules",
    "schedules",
    "name",
    "Schedule ID from list_schedules.",
    paged=False,
)

_HOLIDAY_ID = _resolver(
    "list_schedule_holidays",
    "holidays",
    "name",
    "Holiday ID from list_schedule_holidays.",
    paged=False,
)

_AUDIT_LOG_ID = _resolver(
    "list_audit_logs",
    "audit_logs",
    "action_label",
    "Audit log ID from list_audit_logs.",
)

_BRAND_PROPS = {
    "name": _str("Brand name shown to customers."),
    "subdomain": _str("Zendesk subdomain for the brand, e.g. acme-help."),
    "host_mapping": _str(
        "Custom host name for the brand's help center, e.g. help.acme.com."
    ),
    "active": _bool("Whether the brand is in use."),
    "default": _bool("Make this the account's default brand."),
    "signature_template": _str("Agent signature template used for this brand."),
}

_SUPPORT_ADDRESS_PROPS = {
    "email": _str("Email address that receives support requests."),
    "name": _str("Sender name shown on emails from this address."),
    "default": _bool("Make this the default support address."),
    "brand_id": _BRAND_ID,
}

_CUSTOM_ROLE_PROPS = {
    "name": _str("Role name shown in Admin Center."),
    "description": _str("What agents with this role can do."),
    "configuration": _obj('Permission settings, e.g. {"ticket_editing": true}.'),
}

_SCHEDULE_PROPS = {
    "name": _str("Schedule name, e.g. EMEA hours."),
    "time_zone": _str("Time zone name, e.g. Pacific Time (US & Canada)."),
}

_HOLIDAY_PROPS = {
    "name": _str("Name shown on the schedule, e.g. New Year's Day."),
    "start_date": _str("First day off, YYYY-MM-DD."),
    "end_date": _str("Last day off, YYYY-MM-DD."),
}

_AUDIT_LOG_FILTERS = {
    "source_type": _str("Only changes to this kind of object, e.g. rule or user."),
    "source_id": _str("Only changes to the object with this ID."),
    "actor_id": {
        **_AGENT_ID_RESOLVER,
        "description": "Only changes made by this agent.",
    },
    "ip_address": _str("Only changes made from this IP address."),
    "action": _str("Only this action: create, update, destroy, login or exported."),
    "created_after": _str("Start of the time range, ISO 8601; needs created_before."),
    "created_before": _str("End of the time range, ISO 8601; needs created_after."),
}


ACCOUNT_CONFIG_CAPABILITIES = [
    _cap("list_brands", "List the account's brands", dict(_PAGING)),
    *_crud_caps(
        "brand", "brand", "brand_id", _BRAND_ID, _BRAND_PROPS, ("name", "subdomain")
    ),
    _cap(
        "check_brand_host_mapping",
        "Check that a custom host name points at a brand's subdomain",
        {
            "host_mapping": _str("Custom host name to check, e.g. help.acme.com."),
            "subdomain": _str("Brand subdomain the host should point at."),
        },
        ("host_mapping", "subdomain"),
    ),
    _cap(
        "list_brand_agents",
        "List which agents belong to which brands, optionally for one brand or agent",
        {
            "brand_id": {**_BRAND_ID, "description": "Only agents of this brand."},
            "user_id": {
                **_AGENT_ID_RESOLVER,
                "description": "Only brands of this agent.",
            },
            **_PAGING,
        },
    ),
    _cap(
        "get_brand_agent",
        "Fetch one brand agent membership",
        {"brand_agent_id": _BRAND_AGENT_ID},
        ("brand_agent_id",),
    ),
    _cap(
        "create_brand_agent",
        "Add an agent to a brand",
        {
            "user_id": {
                **_AGENT_ID_RESOLVER,
                "description": "Agent ID from list_agents.",
            },
            "brand_id": _BRAND_ID,
        },
        ("user_id", "brand_id"),
        destructive=True,
    ),
    _cap(
        "delete_brand_agent",
        "Remove an agent from a brand",
        {"brand_agent_id": _BRAND_AGENT_ID, "confirm": _CONFIRM},
        ("brand_agent_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_locales",
        "List the languages enabled for the account, its help center or agents",
        {
            "kind": _str(
                "all for account locales, public for end users, agent for agents.",
                enum=["all", "public", "agent"],
                default="all",
            )
        },
    ),
    _cap(
        "get_locale",
        "Fetch one locale by numeric ID or code",
        {"locale": _str("Locale ID or code from list_locales, e.g. en-us or 1.")},
        ("locale",),
    ),
    _cap("get_current_locale", "Fetch the token owner's current locale", {}),
    _cap("get_account_settings", "Read the account's settings (admin)", {}),
    _cap(
        "update_account_settings",
        "Change account settings; send only the groups and keys to change (admin)",
        {
            "settings": _obj(
                'Settings to change, e.g. {"tickets": {"comments_public_by_default": false}}.'
            )
        },
        ("settings",),
        destructive=True,
    ),
    _cap(
        "list_support_addresses",
        "List the email addresses that receive support requests",
        dict(_PAGING),
    ),
    *_crud_caps(
        "support_address",
        "support address",
        "support_address_id",
        _SUPPORT_ADDRESS_ID,
        _SUPPORT_ADDRESS_PROPS,
        ("email",),
    ),
    _cap(
        "verify_support_address_forwarding",
        "Ask Zendesk to recheck email forwarding for a support address",
        {"support_address_id": _SUPPORT_ADDRESS_ID},
        ("support_address_id",),
        destructive=True,
    ),
    _cap("list_custom_roles", "List custom agent roles", {}),
    *_crud_caps(
        "custom_role",
        "custom agent role",
        "custom_role_id",
        _CUSTOM_ROLE_ID,
        _CUSTOM_ROLE_PROPS,
        ("name",),
    ),
    _cap("list_schedules", "List business hours schedules", {}),
    *_crud_caps(
        "schedule",
        "business hours schedule",
        "schedule_id",
        _SCHEDULE_ID,
        _SCHEDULE_PROPS,
        ("name", "time_zone"),
    ),
    _cap(
        "update_schedule_intervals",
        "Replace a schedule's weekly open hours",
        {
            "schedule_id": _SCHEDULE_ID,
            "intervals": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "start_time": _int(
                            "Minutes from Sunday 00:00 when the interval opens."
                        ),
                        "end_time": _int(
                            "Minutes from Sunday 00:00 when the interval closes."
                        ),
                    },
                    "required": ["start_time", "end_time"],
                },
                "minItems": 1,
                "description": "Open intervals for the whole week.",
            },
        },
        ("schedule_id", "intervals"),
        destructive=True,
    ),
    _cap(
        "list_schedule_holidays",
        "List the holidays on a business hours schedule",
        {"schedule_id": _SCHEDULE_ID},
        ("schedule_id",),
    ),
    _cap(
        "get_schedule_holiday",
        "Fetch one holiday on a schedule",
        {"schedule_id": _SCHEDULE_ID, "holiday_id": _HOLIDAY_ID},
        ("schedule_id", "holiday_id"),
    ),
    _cap(
        "create_schedule_holiday",
        "Add a holiday to a business hours schedule",
        {"schedule_id": _SCHEDULE_ID, **_HOLIDAY_PROPS},
        ("schedule_id", "name", "start_date", "end_date"),
        destructive=True,
    ),
    _cap(
        "update_schedule_holiday",
        "Change a holiday's name or dates",
        {"schedule_id": _SCHEDULE_ID, "holiday_id": _HOLIDAY_ID, **_HOLIDAY_PROPS},
        ("schedule_id", "holiday_id"),
        destructive=True,
    ),
    _cap(
        "delete_schedule_holiday",
        "Remove a holiday from a schedule",
        {"schedule_id": _SCHEDULE_ID, "holiday_id": _HOLIDAY_ID, "confirm": _CONFIRM},
        ("schedule_id", "holiday_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_audit_logs",
        "List admin changes recorded in the account audit log (Enterprise)",
        {
            **_AUDIT_LOG_FILTERS,
            "sort": _str(
                "created_at or -created_at for newest first.",
                enum=["created_at", "-created_at"],
            ),
            **_PAGING,
        },
    ),
    _cap(
        "get_audit_log",
        "Fetch one audit log entry",
        {"audit_log_id": _AUDIT_LOG_ID},
        ("audit_log_id",),
    ),
    _cap(
        "export_audit_logs",
        "Start a CSV export of the audit log, emailed to the token owner",
        dict(_AUDIT_LOG_FILTERS),
    ),
    _cap(
        "list_access_logs",
        "List API and agent interface requests recorded in the access log (admin)",
        {
            "start": _str("Only requests after this time, yyyy-mm-ddThh:mm:ssZ."),
            "end": _str("Only requests before this time, yyyy-mm-ddThh:mm:ssZ."),
            "user_id": _USER_ID,
            "path": _str("Only requests to this URL path, without the query string."),
            "browser_url": _str("Only requests sent from this page URL."),
            "exclude_graphql": _bool("Leave out GraphQL requests."),
            "after": _str("Cursor from the previous response's meta.after_cursor."),
            "sort": _str(
                "created_at or -created_at for newest first.",
                enum=["created_at", "-created_at"],
            ),
            "page[size]": _int(
                "Results per page, up to 2500.", minimum=1, maximum=2500, default=100
            ),
        },
    ),
]
_WEBHOOK_ID = _resolver(
    "list_webhooks", "webhooks", "name", "Webhook ID from list_webhooks."
)

_WEBHOOK_INVOCATION_ID = _resolver(
    "list_webhook_invocations",
    "invocations",
    "status",
    "Invocation ID from list_webhook_invocations.",
)

_HTTP_METHOD = _str(
    "HTTP method Zendesk uses to call the endpoint.",
    enum=["GET", "POST", "PUT", "PATCH", "DELETE"],
)

_REQUEST_FORMAT = _str(
    "Body format of the request.", enum=["json", "xml", "form_encoded"]
)

_WEBHOOK_PROPS = {
    "name": _str("Webhook name shown in Admin Center."),
    "description": _str("What the webhook is for."),
    "endpoint": _str("HTTPS URL Zendesk sends requests to."),
    "http_method": _HTTP_METHOD,
    "request_format": _REQUEST_FORMAT,
    "status": _str("active or inactive.", enum=["active", "inactive"]),
    "subscriptions": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Event types to send, e.g. conditional_ticket_events or zen:event-type:user.created.",
    },
    "authentication": {
        "type": "object",
        "properties": {
            "type": _str(
                "basic_auth, bearer_token or api_key.",
                enum=["basic_auth", "bearer_token", "api_key"],
            ),
            "add_position": _str(
                "Where the credential goes; header is the only option.", enum=["header"]
            ),
            "data": _obj(
                'Credential, e.g. {"username": .., "password": ..} or {"token": ..}.'
            ),
        },
        "required": ["type"],
        "description": "Credentials Zendesk sends to the endpoint; never returned by reads.",
    },
    "custom_headers": _obj(
        "Extra headers to send, as name to value; values are never returned."
    ),
}

_SIDE_CONVERSATION_ID = _str("Side conversation ID from list_side_conversations.")

_PARTICIPANTS = {
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "email": _str("Recipient email address."),
            "name": _str("Recipient display name."),
            "user_id": _str("Zendesk user ID from search_users."),
            "support_group_id": _str(
                "Group ID from list_groups, for a child ticket to a group."
            ),
            "support_agent_id": _str(
                "Agent ID from list_agents, for a child ticket to an agent."
            ),
        },
    },
    "description": "Recipients; do not mix email, Slack, Teams and child ticket recipients.",
}

_DC_ITEM_ID = _resolver(
    "list_dynamic_content_items",
    "items",
    "name",
    "Dynamic content item ID from list_dynamic_content_items.",
)

_DC_VARIANT_ID = _resolver(
    "list_dynamic_content_variants",
    "variants",
    "locale_id",
    "Variant ID from list_dynamic_content_variants.",
    paged=False,
)

_LOCALE_ID = _int("Numeric locale ID from list_locales.")

_VARIANT_PROPS = {
    "locale_id": _LOCALE_ID,
    "content": _str("Text for this language; may contain placeholders."),
    "active": _bool("Whether this variant is used."),
    "default": _bool("Use this variant when no language matches."),
}


INTEGRATION_CAPABILITIES = [
    _cap(
        "list_webhooks",
        "List webhooks; credentials and header values are left out",
        {
            "name_contains": _str("Only webhooks whose name contains this text."),
            "status": _str(
                "Only active or inactive webhooks.", enum=["active", "inactive"]
            ),
            "sort": _str(
                "name, status, -name or -status.",
                enum=["name", "status", "-name", "-status"],
            ),
            **_PAGING,
        },
    ),
    _cap(
        "get_webhook",
        "Fetch one webhook; credentials and header values are left out",
        {"webhook_id": _WEBHOOK_ID},
        ("webhook_id",),
    ),
    _cap(
        "create_webhook",
        "Create a webhook that Zendesk calls on events or from triggers",
        {
            **_WEBHOOK_PROPS,
            "clone_webhook_id": {
                **_WEBHOOK_ID,
                "description": "Copy settings from this webhook.",
            },
        },
        ("name", "endpoint", "http_method", "request_format"),
        destructive=True,
    ),
    _cap(
        "update_webhook",
        "Change a webhook; only the fields you send change",
        {"webhook_id": _WEBHOOK_ID, **_WEBHOOK_PROPS},
        ("webhook_id",),
        destructive=True,
    ),
    _cap(
        "delete_webhook",
        "Delete a webhook",
        {"webhook_id": _WEBHOOK_ID, "confirm": _CONFIRM},
        ("webhook_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "test_webhook",
        "Send a test request to a webhook, or to an endpoint given with its method and format",
        {
            "webhook_id": {
                **_WEBHOOK_ID,
                "description": "Webhook to test. Leave empty to test endpoint instead.",
            },
            "endpoint": _str(
                "URL to test. Required, with method and format, without webhook_id."
            ),
            "http_method": {
                **_HTTP_METHOD,
                "description": "HTTP method for the test. Required when endpoint is set.",
            },
            "request_format": {
                **_REQUEST_FORMAT,
                "description": "Body format for the test. Required when endpoint is set.",
            },
            "payload": _str("Request body to send, as text."),
        },
        destructive=True,
    ),
    _cap(
        "list_webhook_invocations",
        "List recent calls Zendesk made to a webhook and whether they worked",
        {
            "webhook_id": _WEBHOOK_ID,
            "from_ts": _str("Only invocations after this time, ISO 8601."),
            "to_ts": _str("Only invocations before this time, ISO 8601."),
            "status": _str(
                "Only this outcome.", enum=["success", "failed", "circuit_broken"]
            ),
            "sort": _str(
                "latest_completed_at, or -latest_completed_at for newest first."
            ),
            **_PAGING,
        },
        ("webhook_id",),
    ),
    _cap(
        "list_webhook_invocation_attempts",
        "List the delivery attempts of one webhook invocation",
        {"webhook_id": _WEBHOOK_ID, "invocation_id": _WEBHOOK_INVOCATION_ID},
        ("webhook_id", "invocation_id"),
    ),
    _cap(
        "list_side_conversations",
        "List the side conversations on a ticket",
        {"ticket_id": _ticket_id()},
        ("ticket_id",),
    ),
    _cap(
        "get_side_conversation",
        "Fetch one side conversation",
        {"ticket_id": _ticket_id(), "side_conversation_id": _SIDE_CONVERSATION_ID},
        ("ticket_id", "side_conversation_id"),
    ),
    _cap(
        "create_side_conversation",
        "Start a side conversation on a ticket by email, child ticket or chat channel",
        {
            "ticket_id": _ticket_id(),
            "subject": _str("Subject of the side conversation."),
            "body": _str("First message as plain text."),
            "html_body": _str("First message as HTML; overrides body when set."),
            "to": _PARTICIPANTS,
        },
        ("ticket_id", "subject", "body", "to"),
        destructive=True,
    ),
    _cap(
        "update_side_conversation",
        "Close, reopen or rename a side conversation",
        {
            "ticket_id": _ticket_id(),
            "side_conversation_id": _SIDE_CONVERSATION_ID,
            "state": _str("open or closed.", enum=["open", "closed"]),
            "subject": _str("Subject line shown on the side conversation."),
        },
        ("ticket_id", "side_conversation_id"),
        destructive=True,
    ),
    _cap(
        "reply_side_conversation",
        "Send a reply in a side conversation",
        {
            "ticket_id": _ticket_id(),
            "side_conversation_id": _SIDE_CONVERSATION_ID,
            "body": _str("Reply as plain text."),
            "html_body": _str("Reply as HTML; overrides body when set."),
            "to": {
                **_PARTICIPANTS,
                "description": "Recipients; leave out to reply to everyone.",
            },
        },
        ("ticket_id", "side_conversation_id", "body"),
        destructive=True,
    ),
    _cap(
        "list_side_conversation_events",
        "List the messages and changes in a side conversation",
        {"ticket_id": _ticket_id(), "side_conversation_id": _SIDE_CONVERSATION_ID},
        ("ticket_id", "side_conversation_id"),
    ),
    _cap(
        "list_dynamic_content_items",
        "List dynamic content items (translated text snippets)",
        dict(_PAGING),
    ),
    *_crud_caps(
        "dynamic_content_item",
        "dynamic content item",
        "item_id",
        _DC_ITEM_ID,
        {
            "name": _str("Item name; its placeholder is built from it."),
            "default_locale_id": {
                **_LOCALE_ID,
                "description": "Locale ID of the default variant, from list_locales.",
            },
            "variants": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": _VARIANT_PROPS,
                    "required": ["locale_id", "content"],
                },
                "description": "Language versions; needed on create, ignored on update.",
            },
        },
        ("name", "default_locale_id", "variants"),
    ),
    _cap(
        "list_dynamic_content_variants",
        "List the language versions of a dynamic content item",
        {"item_id": _DC_ITEM_ID},
        ("item_id",),
    ),
    _cap(
        "get_dynamic_content_variant",
        "Fetch one language version of a dynamic content item",
        {"item_id": _DC_ITEM_ID, "variant_id": _DC_VARIANT_ID},
        ("item_id", "variant_id"),
    ),
    _cap(
        "create_dynamic_content_variant",
        "Add a language version to a dynamic content item",
        {"item_id": _DC_ITEM_ID, **_VARIANT_PROPS},
        ("item_id", "locale_id", "content"),
        destructive=True,
    ),
    _cap(
        "update_dynamic_content_variant",
        "Change a language version of a dynamic content item",
        {"item_id": _DC_ITEM_ID, "variant_id": _DC_VARIANT_ID, **_VARIANT_PROPS},
        ("item_id", "variant_id"),
        destructive=True,
    ),
    _cap(
        "delete_dynamic_content_variant",
        "Delete a language version of a dynamic content item",
        {"item_id": _DC_ITEM_ID, "variant_id": _DC_VARIANT_ID, "confirm": _CONFIRM},
        ("item_id", "variant_id", "confirm"),
        destructive=True,
    ),
]
_BULK_USER_PROPS = {
    "name": _str("Name shown on tickets, e.g. Ada Lovelace."),
    "email": _str("Primary email; used to match existing users on create_or_update."),
    "role": _str("end-user, agent or admin.", enum=["end-user", "agent", "admin"]),
    "phone": _str("Phone number with country code, e.g. +4712345678."),
    "external_id": _str(
        "Your own ID for the user; also used to match on create_or_update."
    ),
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Lowercase tags without spaces, e.g. vip or billing.",
    },
    "verified": _bool("Skip the verification email for the primary identity."),
    "user_fields": _obj("Custom user field values keyed by field key."),
    "details": _str("Free-text details about the user."),
    "notes": _str("Notes visible to agents."),
    "organization_id": _ORGANIZATION_ID,
    "custom_role_id": _CUSTOM_ROLE_ID,
    "default_group_id": _GROUP_ID,
}

_BULK_USERS = {
    "type": "array",
    "items": {"type": "object", "properties": _BULK_USER_PROPS, "required": ["name"]},
    "minItems": 1,
    "maxItems": 100,
    "description": "Users to write, up to 100.",
}

_USER_CHANGE_PROPS = {
    k: _BULK_USER_PROPS[k]
    for k in (
        "role",
        "tags",
        "user_fields",
        "details",
        "notes",
        "organization_id",
        "custom_role_id",
        "default_group_id",
    )
}

_BULK_ORG_PROPS = {
    "name": _str("Must be unique in the account, e.g. Acme Inc."),
    "external_id": _str("Your own ID for the organization."),
    "details": _str("Extra details agents see, such as an address."),
    "notes": _str("Notes visible to agents."),
    "domain_names": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Email domains whose users join this organization.",
    },
    "tags": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Lowercase tags without spaces, e.g. vip or billing.",
    },
    "group_id": _GROUP_ID,
    "shared_tickets": _bool("Members can see each other's tickets."),
    "shared_comments": _bool("Members can comment on each other's tickets."),
    "organization_fields": _obj("Custom organization field values keyed by field key."),
}

_ORG_CHANGE_PROPS = {k: v for k, v in _BULK_ORG_PROPS.items() if k != "name"}

_ORG_SUBSCRIPTION_ID = _resolver(
    "list_organization_subscriptions",
    "organization_subscriptions",
    "organization_id",
    "Subscription ID from list_organization_subscriptions.",
)


PEOPLE_EXTRA_CAPABILITIES = [
    _cap(
        "create_many_users",
        "Create up to 100 users in one background job",
        {"users": _BULK_USERS},
        ("users",),
        destructive=True,
    ),
    _cap(
        "create_or_update_user",
        "Create a user, or update the one with the same email or external_id",
        dict(_BULK_USER_PROPS),
        ("name",),
        destructive=True,
    ),
    _cap(
        "create_or_update_many_users",
        "Create or update up to 100 users by email or external_id in one job",
        {"users": _BULK_USERS},
        ("users",),
        destructive=True,
    ),
    _cap(
        "update_many_users",
        "Apply the same change to up to 100 users in one background job",
        {"user_ids": _USER_IDS, **_USER_CHANGE_PROPS},
        ("user_ids",),
        destructive=True,
    ),
    _cap(
        "delete_many_users",
        "Soft-delete up to 100 users in one background job",
        {"user_ids": _USER_IDS, "confirm": _CONFIRM},
        ("user_ids", "confirm"),
        destructive=True,
    ),
    _cap(
        "show_many_organizations",
        "Fetch several organizations by ID",
        {"organization_ids": _ids_param("list_organizations")},
        ("organization_ids",),
    ),
    _cap("count_organizations", "Count organizations in the account", {}),
    _cap(
        "create_many_organizations",
        "Create up to 100 organizations in one background job",
        {
            "organizations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": _BULK_ORG_PROPS,
                    "required": ["name"],
                },
                "minItems": 1,
                "maxItems": 100,
                "description": "Organizations to create, up to 100.",
            }
        },
        ("organizations",),
        destructive=True,
    ),
    _cap(
        "create_or_update_organization",
        "Create an organization, or update the one with the same ID or external_id",
        {
            "organization_id": {
                **_ORGANIZATION_ID,
                "description": "Existing organization to update.",
            },
            **_BULK_ORG_PROPS,
        },
        destructive=True,
    ),
    _cap(
        "update_many_organizations",
        "Apply the same change to up to 100 organizations in one background job",
        {"organization_ids": _ids_param("list_organizations"), **_ORG_CHANGE_PROPS},
        ("organization_ids",),
        destructive=True,
    ),
    _cap(
        "delete_many_organizations",
        "Delete up to 100 organizations in one background job",
        {"organization_ids": _ids_param("list_organizations"), "confirm": _CONFIRM},
        ("organization_ids", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_organization_subscriptions",
        "List who follows which organizations' tickets, optionally for one org or user",
        {
            "organization_id": {
                **_ORGANIZATION_ID,
                "description": "Only subscriptions to this organization.",
            },
            "user_id": {**_USER_ID, "description": "Only subscriptions of this user."},
            **_PAGING,
        },
    ),
    *_crud_caps(
        "organization_subscription",
        "organization subscription",
        "organization_subscription_id",
        _ORG_SUBSCRIPTION_ID,
        {"user_id": _USER_ID, "organization_id": _ORGANIZATION_ID},
        ("user_id", "organization_id"),
        ops=("get", "create", "delete"),
    ),
    _cap("count_groups", "Count agent groups in the account", {}),
    _cap(
        "list_assignable_group_memberships",
        "List group memberships that tickets can be assigned through",
        dict(_PAGING),
    ),
    _cap(
        "merge_organization",
        "Move all users, tickets and domains of one organization into another and delete it",
        {
            "organization_id": {
                **_ORGANIZATION_ID,
                "description": "Organization to merge away, from list_organizations.",
            },
            "winner_id": {
                **_ORGANIZATION_ID,
                "description": "Organization that remains after the merge, from list_organizations.",
            },
            "confirm": _CONFIRM,
        },
        ("organization_id", "winner_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_organization_merges",
        "List merge jobs for an organization and their status (admin)",
        {"organization_id": _ORGANIZATION_ID, **_PAGING},
        ("organization_id",),
    ),
    _cap(
        "get_organization_merge",
        "Fetch the status of one organization merge job (admin)",
        {
            "organization_merge_id": _str(
                "Merge ID from merge_organization or list_organization_merges."
            )
        },
        ("organization_merge_id",),
    ),
    _cap(
        "reorder_ticket_fields",
        "Set the order of ticket fields; fields left out follow the listed ones",
        {
            "ticket_field_ids": {
                **_ids_param("list_ticket_fields", 500),
                "description": "Ticket field IDs from list_ticket_fields in the new order.",
            }
        },
        ("ticket_field_ids",),
        destructive=True,
    ),
    _cap(
        "reorder_user_fields",
        "Set the order of custom user fields; fields left out follow the listed ones",
        {
            "user_field_ids": {
                **_ids_param("list_user_fields", 500),
                "description": "User field IDs from list_user_fields in the new order.",
            }
        },
        ("user_field_ids",),
        destructive=True,
    ),
    _cap(
        "reorder_organization_fields",
        "Set the order of custom organization fields; fields left out follow the listed ones",
        {
            "organization_field_ids": {
                **_ids_param("list_organization_fields", 500),
                "description": "Organization field IDs from list_organization_fields in the new order.",
            }
        },
        ("organization_field_ids",),
        destructive=True,
    ),
]
_GROUP_SLA_POLICY_ID = _resolver(
    "list_group_sla_policies",
    "group_sla_policies",
    "title",
    "Group SLA policy ID from list_group_sla_policies.",
    paged=False,
)

_DELETION_SCHEDULE_ID = _resolver(
    "list_deletion_schedules",
    "deletion_schedules",
    "title",
    "Deletion schedule ID from list_deletion_schedules.",
    paged=False,
)

_ROUTING_ATTRIBUTE_ID = _resolver(
    "list_routing_attributes",
    "attributes",
    "name",
    "Skill type ID from list_routing_attributes.",
    paged=False,
)

_ROUTING_VALUE_ID = _resolver(
    "list_routing_attribute_values",
    "attribute_values",
    "name",
    "Skill ID from list_routing_attribute_values.",
    paged=False,
)

_WORKSPACE_ID = _resolver(
    "list_workspaces",
    "workspaces",
    "title",
    "Workspace ID from list_workspaces.",
    paged=False,
)

_BOOKMARK_ID = _resolver(
    "list_bookmarks", "bookmarks", "id", "Bookmark ID from list_bookmarks."
)

_VIEW_COLUMNS = {
    "all": {**_CONDITION_LIST, "description": "Conditions that must all match."},
    "any": {
        **_CONDITION_LIST,
        "description": "Conditions where at least one must match.",
    },
    "output": _obj(
        'Columns and sort, e.g. {"columns": ["subject"], "sort_by": "created"}.'
    ),
}

_GROUP_SLA_PROPS = {
    "title": _RULE_TITLE,
    "description": _RULE_DESCRIPTION,
    "position": _RULE_POSITION,
    "filter": _obj("Which tickets the policy applies to, as {all: [...], any: [...]}."),
    "policy_metrics": {
        "type": "array",
        "items": {"type": "object"},
        "description": "Group ownership targets, e.g. {priority, metric, target, business_hours}.",
    },
}

_DELETION_SCHEDULE_PROPS = {
    "title": _RULE_TITLE,
    "description": _RULE_DESCRIPTION,
    "active": _RULE_ACTIVE,
    "object": _str(
        "What gets deleted: zen:ticket, zen:user, zen:attachment and so on; set on create only."
    ),
    "conditions": _obj(
        "Which records to delete, as {all: [...], any: [...]}; replaces all."
    ),
}

_WORKSPACE_PROPS = {
    "title": _str("Name agents see when the workspace applies."),
    "description": _str("What the workspace is for."),
    "activated": _bool("Whether the workspace is in use."),
    "position": _int("Order relative to other workspaces."),
    "ticket_form_id": _TICKET_FORM_ID_RESOLVER,
    "macros": {
        "type": "array",
        "items": {"type": "integer"},
        "description": "Macro IDs from list_macros to show in the workspace.",
    },
    "conditions": _obj("When the workspace applies, as {all: [...], any: [...]}."),
    "prefer_workspace_app_order": _bool("Keep the workspace's own app order."),
}


BUSINESS_RULE_EXTRA_CAPABILITIES = [
    _cap(
        "execute_view",
        "Run a view and return its rows with the columns it is set up to show",
        {
            "view_id": _VIEW_ID,
            "sort_by": _str("Column to sort by, e.g. created or priority."),
            "sort_order": _SORT_ORDER,
            "group_by": _str("Column to group rows by."),
            "group_order": _SORT_ORDER,
            **_PAGING,
        },
        ("view_id",),
    ),
    _cap(
        "preview_view",
        "Run unsaved view conditions and return the matching rows",
        dict(_VIEW_COLUMNS),
    ),
    _cap(
        "show_many_views",
        "Fetch several views by ID",
        {
            "view_ids": _ids_param("list_views"),
            "active": _bool("Only active (true) or inactive (false) views."),
        },
        ("view_ids",),
    ),
    _cap(
        "count_many_views",
        "Count tickets in up to 20 views at once",
        {"view_ids": _ids_param("list_views", 20)},
        ("view_ids",),
    ),
    _cap("list_macro_categories", "List the categories used to group macros", {}),
    _cap("list_macro_actions", "List the actions macros can perform", {}),
    _cap(
        "list_macro_definitions", "List the fields and values macro actions can set", {}
    ),
    _cap(
        "preview_macro",
        "Show the ticket changes and comment a macro would make, without a ticket",
        {"macro_id": _MACRO_ID},
        ("macro_id",),
    ),
    _cap(
        "list_trigger_definitions",
        "List the conditions and actions triggers can use",
        {},
    ),
    _cap(
        "reorder_triggers",
        "Set the order in which triggers run",
        {
            "trigger_ids": {
                **_ids_param("list_triggers", 1000),
                "description": "Trigger IDs from list_triggers in the new order.",
            }
        },
        ("trigger_ids",),
        destructive=True,
    ),
    _cap("list_group_sla_policies", "List group SLA policies", {}),
    *_crud_caps(
        "group_sla_policy",
        "group SLA policy",
        "group_sla_policy_id",
        _GROUP_SLA_POLICY_ID,
        _GROUP_SLA_PROPS,
        ("title", "policy_metrics"),
    ),
    _cap("list_deletion_schedules", "List data deletion schedules (admin)", {}),
    *_crud_caps(
        "deletion_schedule",
        "data deletion schedule",
        "deletion_schedule_id",
        _DELETION_SCHEDULE_ID,
        _DELETION_SCHEDULE_PROPS,
        ("title", "object", "conditions"),
    ),
    _cap(
        "list_routing_attributes", "List skill types used in skills-based routing", {}
    ),
    *_crud_caps(
        "routing_attribute",
        "skill type",
        "attribute_id",
        _ROUTING_ATTRIBUTE_ID,
        {"name": _str("Skill type name, e.g. Language.")},
        ("name",),
    ),
    _cap(
        "list_routing_attribute_definitions",
        "List the conditions that can be used to assign skills automatically",
        {},
    ),
    _cap(
        "list_routing_attribute_values",
        "List the skills under a skill type",
        {"attribute_id": _ROUTING_ATTRIBUTE_ID},
        ("attribute_id",),
    ),
    _cap(
        "get_routing_attribute_value",
        "Fetch one skill",
        {
            "attribute_id": _ROUTING_ATTRIBUTE_ID,
            "attribute_value_id": _ROUTING_VALUE_ID,
        },
        ("attribute_id", "attribute_value_id"),
    ),
    _cap(
        "create_routing_attribute_value",
        "Add a skill under a skill type",
        {
            "attribute_id": _ROUTING_ATTRIBUTE_ID,
            "name": _str("Skill name, e.g. German."),
        },
        ("attribute_id", "name"),
        destructive=True,
    ),
    _cap(
        "update_routing_attribute_value",
        "Rename a skill",
        {
            "attribute_id": _ROUTING_ATTRIBUTE_ID,
            "attribute_value_id": _ROUTING_VALUE_ID,
            "name": _str("Skill label agents see, e.g. German."),
        },
        ("attribute_id", "attribute_value_id", "name"),
        destructive=True,
    ),
    _cap(
        "delete_routing_attribute_value",
        "Delete a skill",
        {
            "attribute_id": _ROUTING_ATTRIBUTE_ID,
            "attribute_value_id": _ROUTING_VALUE_ID,
            "confirm": _CONFIRM,
        },
        ("attribute_id", "attribute_value_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "list_routing_instance_values",
        "List the skills of one agent or the skills one ticket needs",
        {
            "user_id": {
                **_AGENT_ID_RESOLVER,
                "description": "Agent ID from list_agents.",
            },
            "ticket_id": _ticket_id("Ticket ID from list_tickets; or give user_id."),
        },
    ),
    _cap(
        "set_routing_instance_values",
        "Replace the skills of one agent or the skills one ticket needs",
        {
            "user_id": {
                **_AGENT_ID_RESOLVER,
                "description": "Agent ID from list_agents.",
            },
            "ticket_id": _ticket_id("Ticket ID from list_tickets; or give user_id."),
            "attribute_value_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Skill IDs from list_routing_attribute_values; empty clears them.",
            },
        },
        ("attribute_value_ids",),
        destructive=True,
    ),
    _cap("list_workspaces", "List contextual workspaces", {}),
    *_crud_caps(
        "workspace",
        "contextual workspace",
        "workspace_id",
        _WORKSPACE_ID,
        _WORKSPACE_PROPS,
        ("title", "conditions"),
    ),
    _cap(
        "delete_many_workspaces",
        "Delete up to 100 contextual workspaces",
        {"workspace_ids": _ids_param("list_workspaces"), "confirm": _CONFIRM},
        ("workspace_ids", "confirm"),
        destructive=True,
    ),
    _cap(
        "reorder_workspaces",
        "Set the order in which contextual workspaces are checked",
        {
            "workspace_ids": {
                **_ids_param("list_workspaces", 500),
                "description": "Workspace IDs from list_workspaces in the new order.",
            }
        },
        ("workspace_ids",),
        destructive=True,
    ),
    _cap("list_bookmarks", "List the token owner's bookmarked tickets", dict(_PAGING)),
    _cap(
        "create_bookmark",
        "Bookmark a ticket for the token owner",
        {"ticket_id": _ticket_id()},
        ("ticket_id",),
        destructive=True,
    ),
    _cap(
        "delete_bookmark",
        "Remove one of the token owner's ticket bookmarks",
        {"bookmark_id": _BOOKMARK_ID, "confirm": _CONFIRM},
        ("bookmark_id", "confirm"),
        destructive=True,
    ),
]


CAPABILITIES = [
    # -- Resolver feeds ------------------------------------------------------
    {
        "capability_id": "zendesk.list_groups",
        "provider": "zendesk",
        "description": "List agent groups (resolver feed for assignee/group pickers)",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_views",
        "provider": "zendesk",
        "description": "List saved ticket views/queues (resolver feed)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {"type": "boolean", "default": True},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_agents",
        "provider": "zendesk",
        "description": "List agents and admins (resolver feed for assignee/author pickers)",
        "parameter_schema": {
            "type": "object",
            "properties": {"page[size]": _PAGE_SIZE_100},
        },
        "required_scopes": [],
    },
    # -- Tickets: read -------------------------------------------------------
    {
        "capability_id": "zendesk.list_tickets",
        "provider": "zendesk",
        "description": "List tickets, newest-first, optionally scoped to a saved view",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": {
                    **_VIEW_ID_RESOLVER,
                    "description": "Restrict to a saved view's tickets",
                },
                "sort_by": {
                    "type": "string",
                    "enum": ["created_at", "updated_at", "priority", "status"],
                    "default": "updated_at",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "desc",
                },
                "page[size]": _PAGE_SIZE_50,
                "page[after]": {
                    "type": "string",
                    "description": "Cursor from a previous response (meta.after_cursor)",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.search_tickets",
        "provider": "zendesk",
        "description": "Server-side ticket search using Zendesk Search syntax (e.g. 'status<solved tags:urgent'); 'type:ticket' is auto-appended when missing",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Zendesk search syntax. 'type:ticket' is auto-appended if missing.",
                },
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "created_at",
                        "updated_at",
                        "priority",
                        "status",
                        "ticket_type",
                        "relevance",
                    ],
                    "default": "relevance",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "desc",
                },
                "per_page": _PER_PAGE_50,
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_ticket",
        "provider": "zendesk",
        "description": "Fetch one ticket with sideloaded users and groups",
        "parameter_schema": {
            "type": "object",
            "properties": {"ticket_id": _TICKET_ID_RESOLVER},
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_ticket_comments",
        "provider": "zendesk",
        "description": "Read the comment thread of a ticket (public replies and internal notes)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "include_inline_images": {"type": "boolean", "default": False},
                "sort_order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "default": "asc",
                },
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    # -- Tickets: writes -----------------------------------------------------
    {
        "capability_id": "zendesk.reply_ticket",
        "provider": "zendesk",
        "description": "Add a public reply or internal note to a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "body": {
                    "type": "string",
                    "description": "Plaintext body. Use html_body for HTML.",
                },
                "html_body": {"type": "string"},
                "public": {
                    "type": "boolean",
                    "default": True,
                    "description": "false = internal note visible only to agents",
                },
                "author_id": {
                    **_AGENT_ID_RESOLVER,
                    "description": "Agent ID to attribute the comment to (defaults to token owner)",
                },
                "uploads": _UPLOAD_TOKENS,
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.update_ticket",
        "provider": "zendesk",
        "description": "Change ticket fields: status, priority, type, tags, assignee, group, custom fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "status": {
                    "type": "string",
                    "enum": ["new", "open", "pending", "hold", "solved", "closed"],
                    "description": "'closed' is terminal in Zendesk and cannot be undone — create a follow-up instead of reopening.",
                },
                "priority": {
                    "type": "string",
                    "enum": ["urgent", "high", "normal", "low"],
                },
                "type": {
                    "type": "string",
                    "enum": ["problem", "incident", "question", "task"],
                },
                "subject": {"type": "string"},
                "assignee_id": _AGENT_ID_RESOLVER,
                "group_id": _GROUP_ID_RESOLVER,
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "REPLACES the existing tag set. Use additional_tags/remove_tags for delta updates.",
                },
                "additional_tags": {"type": "array", "items": {"type": "string"}},
                "remove_tags": {"type": "array", "items": {"type": "string"}},
                "custom_fields": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "value": {},
                        },
                        "required": ["id"],
                    },
                    "description": "Workspace-specific custom field IDs; look them up in Admin Center → Objects and rules → Tickets → Fields.",
                },
            },
            "required": ["ticket_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_ticket",
        "provider": "zendesk",
        "description": "Open a new ticket on behalf of a requester",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "comment": {
                    "type": "object",
                    "properties": {
                        "body": {"type": "string"},
                        "html_body": {"type": "string"},
                        "public": {"type": "boolean", "default": True},
                        "uploads": _UPLOAD_TOKENS,
                    },
                    "required": ["body"],
                },
                "requester_id": {
                    **_USER_ID_RESOLVER,
                    "description": "Existing user ID to set as requester",
                },
                "requester": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string", "format": "email"},
                    },
                    "required": ["name", "email"],
                    "description": "Alternative to requester_id when the contact doesn't exist yet — Zendesk will auto-create the user",
                },
                "assignee_id": _AGENT_ID_RESOLVER,
                "group_id": _GROUP_ID_RESOLVER,
                "priority": {
                    "type": "string",
                    "enum": ["urgent", "high", "normal", "low"],
                    "default": "normal",
                },
                "type": {
                    "type": "string",
                    "enum": ["problem", "incident", "question", "task"],
                },
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["subject", "comment"],
        },
        "required_scopes": [],
    },
    # -- Users ---------------------------------------------------------------
    {
        "capability_id": "zendesk.search_users",
        "provider": "zendesk",
        "description": "Search users by email, name, external ID, or attribute",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Zendesk user search syntax, e.g. 'email:foo@bar.com' or just a name",
                },
                "external_id": {
                    "type": "string",
                    "description": "Alternative: exact external_id lookup",
                },
                "per_page": _PER_PAGE_50,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_user",
        "provider": "zendesk",
        "description": "Fetch one user by Zendesk user ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _USER_ID_RESOLVER},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.update_user",
        "provider": "zendesk",
        "description": "Update a user's name, email, role, organization, tags, or custom user fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _USER_ID_RESOLVER,
                "name": {"type": "string"},
                "email": {"type": "string", "format": "email"},
                "phone": {"type": "string"},
                "external_id": {"type": "string"},
                "organization_id": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "user_fields": {"type": "object", "additionalProperties": True},
                "details": {
                    "type": "string",
                    "description": "Details about the user, such as an address.",
                },
                "notes": {
                    "type": "string",
                    "description": "Agent-only notes about the user.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.create_user",
        "provider": "zendesk",
        "description": "Create a new end user (requester) or agent/admin",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "email": {"type": "string", "format": "email"},
                "phone": {"type": "string"},
                "external_id": {"type": "string"},
                "role": {
                    "type": "string",
                    "enum": ["end-user", "agent", "admin"],
                    "default": "end-user",
                },
                "tags": {"type": "array", "items": {"type": "string"}},
                "verified": {"type": "boolean", "default": False},
            },
            "required": ["name", "email"],
        },
        "required_scopes": [],
    },
    # -- Help Center & views -------------------------------------------------
    {
        "capability_id": "zendesk.search_help_center",
        "provider": "zendesk",
        "description": "Search Help Center articles by keyword (returns 404 if the workspace has no published KB)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "locale": {
                    "type": "string",
                    "description": "e.g. en-us; defaults to KB default",
                },
                "per_page": _PER_PAGE_25,
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_view_tickets",
        "provider": "zendesk",
        "description": "Execute a saved view and read its current ticket list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _VIEW_ID_RESOLVER,
                "page[size]": _PAGE_SIZE_50,
                "page[after]": {"type": "string"},
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    # -- Ticket fields -------------------------------------------------------
    {
        "capability_id": "zendesk.list_ticket_fields",
        "provider": "zendesk",
        "description": "List custom ticket-field definitions (resolver feed for custom_fields by name -> id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "locale": {
                    "type": "string",
                    "description": "Locale code (e.g. en-us) for field titles",
                },
            },
        },
        "required_scopes": [],
    },
    # -- Organizations -------------------------------------------------------
    {
        "capability_id": "zendesk.list_organizations",
        "provider": "zendesk",
        "description": "List organizations (Zendesk's company-equivalent grouping of end users)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page[size]": _PAGE_SIZE_100,
                "page[after]": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.get_organization",
        "provider": "zendesk",
        "description": "Fetch one organization by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"organization_id": _ORGANIZATION_ID_RESOLVER},
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.list_organization_tickets",
        "provider": "zendesk",
        "description": "List tickets requested by users in a given organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _ORGANIZATION_ID_RESOLVER,
                "page[size]": _PAGE_SIZE_50,
                "page[after]": {"type": "string"},
            },
            "required": ["organization_id"],
        },
        "required_scopes": [],
    },
    # -- Tag delta -----------------------------------------------------------
    {
        "capability_id": "zendesk.add_ticket_tags",
        "provider": "zendesk",
        "description": "Append tags to a ticket without replacing the existing set",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
            },
            "required": ["ticket_id", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "zendesk.remove_ticket_tags",
        "provider": "zendesk",
        "description": "Remove specific tags from a ticket",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
            },
            "required": ["ticket_id", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Macros --------------------------------------------------------------
    {
        "capability_id": "zendesk.list_macros",
        "provider": "zendesk",
        "description": "List saved canned-response macros available to the connected agent",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access": {
                    "type": "string",
                    "enum": ["personal", "shared"],
                },
                "active": {"type": "boolean"},
                "category": {"type": "string"},
                "group_id": _GROUP_ID_RESOLVER,
                "page[size]": _PAGE_SIZE_100,
                "page[after]": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "zendesk.apply_macro",
        "provider": "zendesk",
        "description": "Apply a macro to a ticket and return Zendesk's preview of the resulting ticket; pair with update_ticket to persist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ticket_id": _TICKET_ID_RESOLVER,
                "macro_id": _MACRO_ID_RESOLVER,
            },
            "required": ["ticket_id", "macro_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # -- Satisfaction --------------------------------------------------------
    {
        "capability_id": "zendesk.list_satisfaction_ratings",
        "provider": "zendesk",
        "description": "List CSAT satisfaction ratings filtered by score and time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "score": {
                    "type": "string",
                    "enum": [
                        "offered",
                        "unoffered",
                        "received",
                        "received_with_comment",
                        "received_without_comment",
                        "good",
                        "good_with_comment",
                        "good_without_comment",
                        "bad",
                        "bad_with_comment",
                        "bad_without_comment",
                    ],
                },
                "start_time": {
                    "type": "integer",
                    "description": "Unix-seconds inclusive lower bound on created_at",
                },
                "end_time": {
                    "type": "integer",
                    "description": "Unix-seconds inclusive upper bound on created_at",
                },
                "page[size]": _PAGE_SIZE_100,
                "page[after]": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    # -- Identity ------------------------------------------------------------
    {
        "capability_id": "zendesk.get_me",
        "provider": "zendesk",
        "description": "Identity of the API-token owner (role determines write permissions)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    *TICKET_CAPABILITIES,
    *TICKET_CONFIG_CAPABILITIES,
    *USER_CAPABILITIES,
    *ORGANIZATION_CAPABILITIES,
    *GROUP_CAPABILITIES,
    *BUSINESS_RULE_CAPABILITIES,
    *TICKET_MANAGEMENT_CAPABILITIES,
    *HELP_CENTER_CAPABILITIES,
    *TICKET_EXTRA_CAPABILITIES,
    *ACCOUNT_CONFIG_CAPABILITIES,
    *INTEGRATION_CAPABILITIES,
    *PEOPLE_EXTRA_CAPABILITIES,
    *BUSINESS_RULE_EXTRA_CAPABILITIES,
]
