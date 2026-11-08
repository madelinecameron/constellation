"""Gmail capability declarations."""

from clawband_connector.google import (
    SCOPE_GMAIL_READONLY,
)

# Gmail-specific scope set.
SCOPE_GMAIL_SEND = "https://www.googleapis.com/auth/gmail.send"
SCOPE_GMAIL_MODIFY = "https://www.googleapis.com/auth/gmail.modify"
SCOPE_GMAIL_LABELS = "https://www.googleapis.com/auth/gmail.labels"
SCOPE_GMAIL_COMPOSE = "https://www.googleapis.com/auth/gmail.compose"
SCOPE_GMAIL_INSERT = "https://www.googleapis.com/auth/gmail.insert"
SCOPE_GMAIL_SETTINGS_BASIC = "https://www.googleapis.com/auth/gmail.settings.basic"
SCOPE_GMAIL_FULL = "https://mail.google.com/"

_READ = [SCOPE_GMAIL_READONLY]
_SEND = [SCOPE_GMAIL_SEND]
_MODIFY = [SCOPE_GMAIL_MODIFY]
_LABELS = [SCOPE_GMAIL_LABELS]
_COMPOSE = [SCOPE_GMAIL_COMPOSE]
_INSERT = [SCOPE_GMAIL_INSERT]
_SETTINGS = [SCOPE_GMAIL_SETTINGS_BASIC]
_FULL = [SCOPE_GMAIL_FULL]


def _label_id_items() -> dict:
    return {
        "type": "string",
        "x-enum-from": "gmail.list_labels",
        "x-enum-value-path": "$.labels[*].id",
        "x-enum-label-path": "$.labels[*].name",
    }


def _label_id_prop() -> dict:
    return {**_label_id_items(), "description": "Label ID from gmail.list_labels"}


def _label_color_props() -> dict:
    return {
        "text_color": {
            "type": "string",
            "description": "Text hex color from Gmail's label palette, e.g. #000000",
        },
        "background_color": {
            "type": "string",
            "description": "Background hex color from Gmail's label palette, e.g. #16a766",
        },
    }


def _label_ids_prop(description: str) -> dict:
    return {"type": "array", "description": description, "items": _label_id_items()}


def _thread_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Thread ID from gmail.list_threads or a message's thread_id",
        "x-enum-from": "gmail.list_threads",
        "x-enum-value-path": "$.threads[*].id",
        "x-enum-label-path": "$.threads[*].snippet",
    }


def _search_props() -> dict:
    return {
        "q": {
            "type": "string",
            "description": "Gmail search query, same syntax as the Gmail search box",
        },
        "max_results": {
            "type": "integer",
            "minimum": 1,
            "maximum": 500,
            "default": 50,
            "description": "Maximum number of results per page",
        },
        "page_token": {
            "type": "string",
            "description": "next_page_token from the previous page of results",
        },
        "label_ids": _label_ids_prop("Only return results with all of these labels"),
        "include_spam_trash": {
            "type": "boolean",
            "default": False,
            "description": "Include results from Spam and Trash",
        },
    }


def _format_props() -> dict:
    return {
        "format": {
            "type": "string",
            "enum": ["minimal", "full", "metadata"],
            "default": "full",
            "description": "How much of each message to return",
        },
        "metadata_headers": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Header names to include when format is metadata",
        },
    }


def _message_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Message ID from gmail.list_messages",
        "x-enum-from": "gmail.list_messages",
        "x-enum-value-path": "$.messages[*].id",
        "x-enum-label-path": "$.messages[*].id",
    }


def _message_ids_prop() -> dict:
    return {
        "type": "array",
        "minItems": 1,
        "maxItems": 1000,
        "description": "Message IDs from gmail.list_messages, up to 1000",
        "items": {
            "type": "string",
            "x-enum-from": "gmail.list_messages",
            "x-enum-value-path": "$.messages[*].id",
            "x-enum-label-path": "$.messages[*].id",
        },
    }


def _store_props() -> dict:
    return {
        "raw_message": {
            "type": "string",
            "description": "Full RFC 2822 message text, headers and body",
        },
        "label_ids": _label_ids_prop("Label IDs to apply, from gmail.list_labels"),
        "thread_id": {
            "type": "string",
            "description": "Thread ID to add the message to, from gmail.list_threads",
        },
        "internal_date_source": {
            "type": "string",
            "enum": ["receivedTime", "dateHeader"],
            "description": "Use the Date header or the time Gmail received it as the date",
        },
        "deleted": {
            "type": "boolean",
            "default": False,
            "description": "Store as deleted, visible only to Workspace Vault",
        },
    }


def _send_as_email_prop() -> dict:
    return {
        "type": "string",
        "description": "Send-as address from gmail.list_send_as",
        "x-enum-from": "gmail.list_send_as",
        "x-enum-value-path": "$.send_as[*].send_as_email",
        "x-enum-label-path": "$.send_as[*].display_name",
    }


def _filter_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Filter ID from gmail.list_filters",
        "x-enum-from": "gmail.list_filters",
        "x-enum-value-path": "$.filters[*].id",
        "x-enum-label-path": "$.filters[*].id",
    }


def _smime_id_prop() -> dict:
    return {
        "type": "string",
        "description": "S/MIME config ID from gmail.list_smime_info",
    }


def _draft_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Draft ID from gmail.list_drafts or gmail.create_draft",
        "x-enum-from": "gmail.list_drafts",
        "x-enum-value-path": "$.drafts[*].id",
        "x-enum-label-path": "$.drafts[*].id",
    }


def _compose_props() -> dict:
    return {
        "to": {"type": "string", "description": "Recipient addresses, comma separated"},
        "subject": {"type": "string", "description": "Subject line"},
        "body": {"type": "string", "description": "Message body text or HTML"},
        "content_type": {
            "type": "string",
            "enum": ["text/plain", "text/html"],
            "default": "text/plain",
            "description": "Whether the body is plain text or HTML",
        },
        "from": {
            "type": "string",
            "description": "From address, one of the send-as addresses in gmail.list_send_as",
        },
        "cc": {"type": "string", "description": "Cc addresses, comma separated"},
        "bcc": {"type": "string", "description": "Bcc addresses, comma separated"},
        "thread_id": {
            "type": "string",
            "description": "Thread ID to place the message in, from gmail.list_threads",
        },
        "in_reply_to": {
            "type": "string",
            "description": "Message-ID header of the message being replied to",
        },
        "references": {
            "type": "string",
            "description": "References header, usually the replied message's Message-ID",
        },
    }


def _label_change_props() -> dict:
    return {
        "add_labels": _label_ids_prop("Label IDs to add, from gmail.list_labels"),
        "remove_labels": _label_ids_prop("Label IDs to remove, from gmail.list_labels"),
    }


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_GMAIL_READONLY,
        "label": "Read your Gmail messages and labels",
        "capabilities": [
            "gmail.list_messages",
            "gmail.get_message",
            "gmail.read_subjects",
            "gmail.read_body",
            "gmail.list_labels",
            "gmail.history",
            "gmail.list_threads",
            "gmail.get_thread",
            "gmail.list_drafts",
            "gmail.get_draft",
            "gmail.get_attachment",
            "gmail.get_profile",
            "gmail.watch_mailbox",
            "gmail.stop_watch",
            "gmail.get_label",
            "gmail.get_auto_forwarding",
            "gmail.get_imap",
            "gmail.get_pop",
            "gmail.get_language",
            "gmail.get_vacation",
            "gmail.list_filters",
            "gmail.get_filter",
            "gmail.list_forwarding_addresses",
            "gmail.get_forwarding_address",
            "gmail.list_send_as",
            "gmail.get_send_as",
            "gmail.list_smime_info",
            "gmail.get_smime_info",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_GMAIL_SEND,
        "label": "Send mail on your behalf",
        "capabilities": ["gmail.send"],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_COMPOSE,
        "label": "Create, edit, and send Gmail drafts",
        "capabilities": [
            "gmail.create_draft",
            "gmail.update_draft",
            "gmail.send_draft",
            "gmail.delete_draft",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_MODIFY,
        "label": "Move, label, and trash Gmail messages and threads",
        "capabilities": [
            "gmail.modify_labels",
            "gmail.trash_message",
            "gmail.untrash_message",
            "gmail.modify_thread_labels",
            "gmail.trash_thread",
            "gmail.untrash_thread",
            "gmail.batch_modify_messages",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_LABELS,
        "label": "Manage Gmail labels",
        "capabilities": [
            "gmail.create_label",
            "gmail.delete_label",
            "gmail.update_label",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_SETTINGS_BASIC,
        "label": "Manage Gmail settings, filters, signatures, and auto-replies",
        "capabilities": [
            "gmail.update_imap",
            "gmail.update_pop",
            "gmail.update_language",
            "gmail.update_vacation",
            "gmail.create_filter",
            "gmail.delete_filter",
            "gmail.update_send_as",
            "gmail.insert_smime_info",
            "gmail.delete_smime_info",
            "gmail.set_default_smime_info",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_FULL,
        "label": "Permanently delete Gmail messages and threads",
        "capabilities": [
            "gmail.delete_message",
            "gmail.delete_thread",
            "gmail.batch_delete_messages",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_GMAIL_INSERT,
        "label": "Add messages to your mailbox without sending them",
        "capabilities": ["gmail.insert_message", "gmail.import_message"],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "gmail.list_messages",
        "provider": "gmail",
        "description": "List message IDs in the mailbox (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Gmail search query (same syntax as the UI)",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "page_token": {"type": "string"},
                "label_ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "gmail.list_labels",
                        "x-enum-value-path": "$.labels[*].id",
                        "x-enum-label-path": "$.labels[*].name",
                    },
                },
                "include_spam_trash": {"type": "boolean", "default": False},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_message",
        "provider": "gmail",
        "description": "Fetch a single message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string"},
                "format": {
                    "type": "string",
                    "enum": ["minimal", "full", "raw", "metadata"],
                    "default": "full",
                },
                "metadata_headers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Headers to include when format=metadata",
                },
            },
            "required": ["message_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.read_subjects",
        "provider": "gmail",
        "description": "List messages and batch-fetch subject/from/date metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 10,
                },
                "query": {"type": "string"},
                "q": {"type": "string"},
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.read_body",
        "provider": "gmail",
        "description": "Fetch a message and decode its (text or HTML) body",
        "parameter_schema": {
            "type": "object",
            "properties": {"message_id": {"type": "string"}},
            "required": ["message_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.send",
        "provider": "gmail",
        "description": (
            "Send an email via the signed-in user. Destructive — requires "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "content_type": {
                    "type": "string",
                    "enum": ["text/plain", "text/html"],
                    "default": "text/plain",
                },
                "from": {"type": "string"},
                "cc": {"type": "string"},
                "bcc": {"type": "string"},
                "thread_id": {
                    "type": "string",
                    "description": "Reply within a thread",
                },
                "in_reply_to": _compose_props()["in_reply_to"],
                "references": _compose_props()["references"],
            },
            "required": ["to", "subject", "body"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.trash_message",
        "provider": "gmail",
        "description": "Move a message to Trash.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string"},
            },
            "required": ["message_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.untrash_message",
        "provider": "gmail",
        "description": ("Restore a message from Trash."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string"},
            },
            "required": ["message_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_message",
        "provider": "gmail",
        "description": ("Permanently delete a message (skip Trash). Destructive — "),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string"},
            },
            "required": ["message_id"],
        },
        "required_scopes": _FULL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.modify_labels",
        "provider": "gmail",
        "description": ("Add or remove labels from a message. Destructive — requires "),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string"},
                "add_labels": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "gmail.list_labels",
                        "x-enum-value-path": "$.labels[*].id",
                        "x-enum-label-path": "$.labels[*].name",
                    },
                },
                "remove_labels": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "gmail.list_labels",
                        "x-enum-value-path": "$.labels[*].id",
                        "x-enum-label-path": "$.labels[*].name",
                    },
                },
            },
            "required": ["message_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_labels",
        "provider": "gmail",
        "description": "List all labels in the mailbox",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.create_label",
        "provider": "gmail",
        "description": "Create a new label.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "message_list_visibility": {
                    "type": "string",
                    "enum": ["show", "hide"],
                },
                "label_list_visibility": {
                    "type": "string",
                    "enum": ["labelShow", "labelHide", "labelShowIfUnread"],
                },
                **_label_color_props(),
            },
            "required": ["name"],
        },
        "required_scopes": _LABELS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_label",
        "provider": "gmail",
        "description": "Delete a label.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label_id": {
                    "type": "string",
                    "x-enum-from": "gmail.list_labels",
                    "x-enum-value-path": "$.labels[*].id",
                    "x-enum-label-path": "$.labels[*].name",
                },
            },
            "required": ["label_id"],
        },
        "required_scopes": _LABELS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.history",
        "provider": "gmail",
        "description": "Incremental sync via historyId. Returns mailbox changes since startHistoryId.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_history_id": {"type": "string"},
                "page_token": {"type": "string"},
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "label_id": {
                    "type": "string",
                    "x-enum-from": "gmail.list_labels",
                    "x-enum-value-path": "$.labels[*].id",
                    "x-enum-label-path": "$.labels[*].name",
                },
                "history_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "messageAdded",
                            "messageDeleted",
                            "labelAdded",
                            "labelRemoved",
                        ],
                    },
                },
            },
            "required": ["start_history_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_threads",
        "provider": "gmail",
        "description": "List conversation threads in the mailbox (paginated)",
        "parameter_schema": {"type": "object", "properties": _search_props()},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_thread",
        "provider": "gmail",
        "description": "Fetch a thread with all of its messages",
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop(), **_format_props()},
            "required": ["thread_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.modify_thread_labels",
        "provider": "gmail",
        "description": "Add or remove labels on every message in a thread",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop(), **_label_change_props()},
            "required": ["thread_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.trash_thread",
        "provider": "gmail",
        "description": "Move a thread and all its messages to Trash",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop()},
            "required": ["thread_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.untrash_thread",
        "provider": "gmail",
        "description": "Restore a thread and its messages from Trash",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop()},
            "required": ["thread_id"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_thread",
        "provider": "gmail",
        "description": "Permanently delete a thread and its messages, skipping Trash",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"thread_id": _thread_id_prop()},
            "required": ["thread_id"],
        },
        "required_scopes": _FULL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_drafts",
        "provider": "gmail",
        "description": "List drafts in the mailbox (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                k: v for k, v in _search_props().items() if k != "label_ids"
            },
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_draft",
        "provider": "gmail",
        "description": "Fetch a draft and its message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "draft_id": _draft_id_prop(),
                "format": _format_props()["format"],
            },
            "required": ["draft_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.create_draft",
        "provider": "gmail",
        "description": "Create a draft message without sending it",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": _compose_props()},
        "required_scopes": _COMPOSE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_draft",
        "provider": "gmail",
        "description": "Replace a draft's content; fields you omit are cleared, not kept",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"draft_id": _draft_id_prop(), **_compose_props()},
            "required": ["draft_id"],
        },
        "required_scopes": _COMPOSE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.send_draft",
        "provider": "gmail",
        "description": "Send an existing draft to its recipients",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"draft_id": _draft_id_prop()},
            "required": ["draft_id"],
        },
        "required_scopes": _COMPOSE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_draft",
        "provider": "gmail",
        "description": "Permanently delete a draft",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"draft_id": _draft_id_prop()},
            "required": ["draft_id"],
        },
        "required_scopes": _COMPOSE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.batch_modify_messages",
        "provider": "gmail",
        "description": "Add or remove labels on up to 1000 messages at once",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"message_ids": _message_ids_prop(), **_label_change_props()},
            "required": ["message_ids"],
        },
        "required_scopes": _MODIFY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.batch_delete_messages",
        "provider": "gmail",
        "description": "Permanently delete up to 1000 messages, skipping Trash",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"message_ids": _message_ids_prop()},
            "required": ["message_ids"],
        },
        "required_scopes": _FULL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.insert_message",
        "provider": "gmail",
        "description": "Insert a message straight into the mailbox, without scanning or sending",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _store_props(),
            "required": ["raw_message"],
        },
        "required_scopes": _INSERT,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.import_message",
        "provider": "gmail",
        "description": "Import a message with normal delivery scanning and classification",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_store_props(),
                "never_mark_spam": {
                    "type": "boolean",
                    "default": False,
                    "description": "Never send this message to Spam",
                },
                "process_for_calendar": {
                    "type": "boolean",
                    "default": False,
                    "description": "Add calendar invites in the message to Google Calendar",
                },
            },
            "required": ["raw_message"],
        },
        "required_scopes": _INSERT,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_attachment",
        "provider": "gmail",
        "description": "Download one attachment as base64url data",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "attachment_id": {
                    "type": "string",
                    "description": "attachment_id from the attachments list in gmail.get_message",
                },
            },
            "required": ["message_id", "attachment_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_profile",
        "provider": "gmail",
        "description": "Get the mailbox address, message and thread totals, and current historyId",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.watch_mailbox",
        "provider": "gmail",
        "description": "Start push notifications of mailbox changes to a Cloud Pub/Sub topic",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_name": {
                    "type": "string",
                    "description": "Pub/Sub topic, projects/PROJECT/topics/TOPIC, Gmail can publish to",
                },
                "label_ids": _label_ids_prop("Only notify for changes to these labels"),
                "label_filter_behavior": {
                    "type": "string",
                    "enum": ["include", "exclude"],
                    "default": "include",
                    "description": "Whether label_ids are included or excluded",
                },
            },
            "required": ["topic_name"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.stop_watch",
        "provider": "gmail",
        "description": "Stop push notifications for the mailbox",
        "destructive": True,
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_label",
        "provider": "gmail",
        "description": "Get a label with its message and thread counts",
        "parameter_schema": {
            "type": "object",
            "properties": {"label_id": _label_id_prop()},
            "required": ["label_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_label",
        "provider": "gmail",
        "description": "Rename a label or change its visibility or color",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label_id": _label_id_prop(),
                "name": {"type": "string", "description": "New label name"},
                "message_list_visibility": {
                    "type": "string",
                    "enum": ["show", "hide"],
                    "description": "Show or hide the label in the message list",
                },
                "label_list_visibility": {
                    "type": "string",
                    "enum": ["labelShow", "labelHide", "labelShowIfUnread"],
                    "description": "Show or hide the label in the label list",
                },
                **_label_color_props(),
            },
            "required": ["label_id"],
        },
        "required_scopes": _LABELS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_auto_forwarding",
        "provider": "gmail",
        "description": "Get the mailbox auto-forwarding setting",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_imap",
        "provider": "gmail",
        "description": "Whether IMAP is on, expunge behavior, and folder size limit",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_imap",
        "provider": "gmail",
        "description": "Change IMAP access settings; omitted fields keep their current value",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enabled": {
                    "type": "boolean",
                    "description": "Turn IMAP access on or off",
                },
                "auto_expunge": {
                    "type": "boolean",
                    "description": "Expunge messages immediately when marked deleted in IMAP",
                },
                "expunge_behavior": {
                    "type": "string",
                    "enum": ["archive", "trash", "deleteForever"],
                    "description": "What happens to messages deleted over IMAP",
                },
                "max_folder_size": {
                    "type": "integer",
                    "enum": [0, 1000, 2000, 5000, 10000],
                    "description": "Max messages per IMAP folder, 0 for no limit",
                },
            },
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_pop",
        "provider": "gmail",
        "description": "Which mail POP clients can fetch and what Gmail does after",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_pop",
        "provider": "gmail",
        "description": "Change POP access settings; omitted fields keep their current value",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "access_window": {
                    "type": "string",
                    "enum": ["disabled", "fromNowOn", "allMail"],
                    "description": "Which messages POP clients can download",
                },
                "disposition": {
                    "type": "string",
                    "enum": ["leaveInInbox", "archive", "trash", "markRead"],
                    "description": "What Gmail does after a POP client fetches a message",
                },
            },
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_language",
        "provider": "gmail",
        "description": "Get the language code Gmail uses for its interface",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_language",
        "provider": "gmail",
        "description": "Change the Gmail display language",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_language": {
                    "type": "string",
                    "description": "RFC 3066 language tag, for example en-GB or de",
                },
            },
            "required": ["display_language"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_vacation",
        "provider": "gmail",
        "description": "Get the vacation auto-reply settings",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_vacation",
        "provider": "gmail",
        "description": "Change the vacation auto-reply; omitted fields keep their current value",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "enable_auto_reply": {
                    "type": "boolean",
                    "description": "Turn the auto-reply on or off",
                },
                "response_subject": {
                    "type": "string",
                    "description": "Subject line of the auto-reply",
                },
                "response_body_plain_text": {
                    "type": "string",
                    "description": "Plain text body of the auto-reply",
                },
                "response_body_html": {
                    "type": "string",
                    "description": "HTML body of the auto-reply, used instead of plain text if set",
                },
                "restrict_to_contacts": {
                    "type": "boolean",
                    "description": "Only reply to senders in your contacts",
                },
                "restrict_to_domain": {
                    "type": "boolean",
                    "description": "Only reply to senders in your Workspace domain",
                },
                "start_time": {
                    "type": "integer",
                    "description": "Start time in epoch milliseconds",
                },
                "end_time": {
                    "type": "integer",
                    "description": "End time in epoch milliseconds",
                },
            },
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_filters",
        "provider": "gmail",
        "description": "List the mailbox's message filters",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_filter",
        "provider": "gmail",
        "description": "Get a filter's match criteria and the actions it applies",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
            },
            "required": ["filter_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.create_filter",
        "provider": "gmail",
        "description": "Create a filter that labels, archives, or forwards matching mail",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "criteria": {
                    "type": "object",
                    "description": "Which incoming messages the filter matches",
                    "properties": {
                        "from": {
                            "type": "string",
                            "description": "Sender address or name to match",
                        },
                        "to": {
                            "type": "string",
                            "description": "Recipient address or name to match",
                        },
                        "subject": {
                            "type": "string",
                            "description": "Words to match in the subject",
                        },
                        "query": {
                            "type": "string",
                            "description": "Gmail search query the message must match",
                        },
                        "negated_query": {
                            "type": "string",
                            "description": "Gmail search query the message must not match",
                        },
                        "has_attachment": {
                            "type": "boolean",
                            "description": "Only match messages with attachments",
                        },
                        "exclude_chats": {
                            "type": "boolean",
                            "description": "Skip chat messages",
                        },
                        "size": {
                            "type": "integer",
                            "description": "Message size in bytes, used with size_comparison",
                        },
                        "size_comparison": {
                            "type": "string",
                            "enum": ["larger", "smaller"],
                            "description": "Match messages larger or smaller than size",
                        },
                    },
                },
                "action": {
                    "type": "object",
                    "description": "What the filter does to matching messages",
                    "properties": {
                        "add_label_ids": _label_ids_prop(
                            "Label IDs to apply, from gmail.list_labels"
                        ),
                        "remove_label_ids": _label_ids_prop(
                            "Label IDs to remove, e.g. INBOX to skip the inbox"
                        ),
                        "forward": {
                            "type": "string",
                            "description": "Verified forwarding address from gmail.list_forwarding_addresses",
                        },
                    },
                },
            },
            "required": ["criteria", "action"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_filter",
        "provider": "gmail",
        "description": "Delete a filter; mail it already acted on is unchanged",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
            },
            "required": ["filter_id"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_forwarding_addresses",
        "provider": "gmail",
        "description": "List forwarding addresses and their verification status",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_forwarding_address",
        "provider": "gmail",
        "description": "Get a forwarding address and its verification status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "forwarding_email": {
                    "type": "string",
                    "description": "Forwarding address from gmail.list_forwarding_addresses",
                    "x-enum-from": "gmail.list_forwarding_addresses",
                    "x-enum-value-path": "$.forwarding_addresses[*].forwarding_email",
                    "x-enum-label-path": "$.forwarding_addresses[*].forwarding_email",
                },
            },
            "required": ["forwarding_email"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_send_as",
        "provider": "gmail",
        "description": "List the addresses you can send mail from, with signatures",
        "parameter_schema": {"type": "object"},
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_send_as",
        "provider": "gmail",
        "description": "Get one send-as address and its signature",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
            },
            "required": ["send_as_email"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.update_send_as",
        "provider": "gmail",
        "description": "Change a send-as address's display name, reply-to, or signature",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
                "display_name": {
                    "type": "string",
                    "description": "Name shown in the From header",
                },
                "reply_to_address": {
                    "type": "string",
                    "description": "Reply-To address, empty to clear",
                },
                "signature": {
                    "type": "string",
                    "description": "HTML signature added to new messages",
                },
                "is_default": {
                    "type": "boolean",
                    "description": "Make this the default From address",
                },
                "treat_as_alias": {
                    "type": "boolean",
                    "description": "Treat the address as an alias of this account",
                },
            },
            "required": ["send_as_email"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.list_smime_info",
        "provider": "gmail",
        "description": "List S/MIME certificates for a send-as address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
            },
            "required": ["send_as_email"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.get_smime_info",
        "provider": "gmail",
        "description": "Get one S/MIME certificate for a send-as address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
                "smime_id": _smime_id_prop(),
            },
            "required": ["send_as_email", "smime_id"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.insert_smime_info",
        "provider": "gmail",
        "description": "Upload an S/MIME certificate and private key for a send-as address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
                "pkcs12": {
                    "type": "string",
                    "description": "PKCS#12 file with the key and certificate, base64url encoded",
                },
                "encrypted_key_password": {
                    "type": "string",
                    "description": "Password for the PKCS#12 file, if it has one",
                },
            },
            "required": ["send_as_email", "pkcs12"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.delete_smime_info",
        "provider": "gmail",
        "description": "Delete an S/MIME certificate from a send-as address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
                "smime_id": _smime_id_prop(),
            },
            "required": ["send_as_email", "smime_id"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "gmail.set_default_smime_info",
        "provider": "gmail",
        "description": "Make an S/MIME certificate the default for a send-as address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "send_as_email": _send_as_email_prop(),
                "smime_id": _smime_id_prop(),
            },
            "required": ["send_as_email", "smime_id"],
        },
        "required_scopes": _SETTINGS,
        "scope_options": _SCOPE_OPTIONS,
    },
]
