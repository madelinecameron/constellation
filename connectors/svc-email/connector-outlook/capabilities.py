"""Outlook capability declarations for the ConnectorService contract."""

# Microsoft Graph scope URIs used by this connector. The frontend exchanges
# these for an access_token via the Microsoft identity platform.
SCOPE_MAIL_READ = "https://graph.microsoft.com/Mail.Read"
SCOPE_MAIL_READWRITE = "https://graph.microsoft.com/Mail.ReadWrite"
SCOPE_MAIL_SEND = "https://graph.microsoft.com/Mail.Send"
SCOPE_MAILBOX_SETTINGS_READ = "https://graph.microsoft.com/MailboxSettings.Read"
SCOPE_MAILBOX_SETTINGS_READWRITE = (
    "https://graph.microsoft.com/MailboxSettings.ReadWrite"
)
SCOPE_USER_READ = "https://graph.microsoft.com/User.Read"
SCOPE_NOTES_READ = "https://graph.microsoft.com/ShortNotes.Read"
SCOPE_NOTES_READWRITE = "https://graph.microsoft.com/ShortNotes.ReadWrite"
SCOPE_MAIL_READ_SHARED = "https://graph.microsoft.com/Mail.Read.Shared"
SCOPE_MAIL_READWRITE_SHARED = "https://graph.microsoft.com/Mail.ReadWrite.Shared"
SCOPE_MAIL_SEND_SHARED = "https://graph.microsoft.com/Mail.Send.Shared"
SCOPE_OFFLINE_ACCESS = "offline_access"

_READ_SCOPES = [SCOPE_MAIL_READ, SCOPE_OFFLINE_ACCESS]
_RW_SCOPES = [SCOPE_MAIL_READWRITE, SCOPE_OFFLINE_ACCESS]
_SEND_SCOPES = [SCOPE_MAIL_SEND, SCOPE_OFFLINE_ACCESS]
_SETTINGS_READ_SCOPES = [SCOPE_MAILBOX_SETTINGS_READ, SCOPE_OFFLINE_ACCESS]
_SETTINGS_RW_SCOPES = [SCOPE_MAILBOX_SETTINGS_READWRITE, SCOPE_OFFLINE_ACCESS]
_USER_SCOPES = [SCOPE_USER_READ, SCOPE_OFFLINE_ACCESS]
_NOTES_READ_SCOPES = [SCOPE_NOTES_READ, SCOPE_OFFLINE_ACCESS]
_NOTES_RW_SCOPES = [SCOPE_NOTES_READWRITE, SCOPE_OFFLINE_ACCESS]
_SHARED_READ_SCOPES = [SCOPE_MAIL_READ_SHARED, SCOPE_OFFLINE_ACCESS]
_SHARED_RW_SCOPES = [SCOPE_MAIL_READWRITE_SHARED, SCOPE_OFFLINE_ACCESS]
_SHARED_SEND_SCOPES = [SCOPE_MAIL_SEND_SHARED, SCOPE_OFFLINE_ACCESS]


def _message_id_prop(description: str = "Outlook message ID") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "outlook.list_messages",
        "x-enum-value-path": "$.messages[*].id",
        "x-enum-label-path": "$.messages[*].subject",
    }


def _folder_id_prop(description: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "outlook.list_folders",
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].display_name",
    }


def _attachment_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Attachment ID on the parent message",
        "x-enum-from": "outlook.list_attachments",
        "x-enum-value-path": "$.attachments[*].id",
        "x-enum-label-path": "$.attachments[*].name",
    }


def _rule_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Inbox rule ID from list_rules",
        "x-enum-from": "outlook.list_rules",
        "x-enum-value-path": "$.rules[*].id",
        "x-enum-label-path": "$.rules[*].display_name",
    }


def _category_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Category ID from list_categories",
        "x-enum-from": "outlook.list_categories",
        "x-enum-value-path": "$.categories[*].id",
        "x-enum-label-path": "$.categories[*].display_name",
    }


def _override_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Focused Inbox override ID from list_focused_overrides",
        "x-enum-from": "outlook.list_focused_overrides",
        "x-enum-value-path": "$.overrides[*].id",
        "x-enum-label-path": "$.overrides[*].sender.email",
    }


def _note_id_prop(description: str = "Note ID from list_notes") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "outlook.list_notes",
        "x-enum-value-path": "$.notes[*].id",
        "x-enum-label-path": "$.notes[*].subject",
    }


def _note_attachment_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Image attachment ID from list_note_attachments",
        "x-enum-from": "outlook.list_note_attachments",
        "x-enum-value-path": "$.attachments[*].id",
        "x-enum-label-path": "$.attachments[*].name",
    }


def _extension_name_prop() -> dict:
    return {
        "type": "string",
        "description": "Name given when the extension was created, e.g. com.contoso.referral",
    }


def _mailbox_prop() -> dict:
    return {
        "type": "string",
        "description": "Email address or user ID of a mailbox shared with or delegated to you",
    }


def _shared_message_id_prop(
    description: str = "Message ID from list_shared_messages",
) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "outlook.list_shared_messages",
        "x-enum-value-path": "$.messages[*].id",
        "x-enum-label-path": "$.messages[*].subject",
    }


def _shared_folder_id_prop(description: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "outlook.list_shared_folders",
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].display_name",
    }


def _shared_attachment_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Attachment ID from list_shared_attachments",
        "x-enum-from": "outlook.list_shared_attachments",
        "x-enum-value-path": "$.attachments[*].id",
        "x-enum-label-path": "$.attachments[*].name",
    }


def _next_link_prop() -> dict:
    return {
        "type": "string",
        "description": "next_link from a previous page of this call. Omit for the first page.",
    }


def _delta_link_prop() -> dict:
    return {
        "type": "string",
        "description": "next_delta_link from a previous call. Omit to start a fresh sync.",
    }


_EMAIL_LIST = {"type": "array", "items": {"type": "string"}}

_CATEGORY_COLORS = ["none"] + [f"preset{i}" for i in range(25)]


def _rule_predicates_schema(description: str) -> dict:
    def text_list(desc: str) -> dict:
        return {"type": "array", "items": {"type": "string"}, "description": desc}

    def flag(desc: str) -> dict:
        return {"type": "boolean", "description": desc}

    return {
        "type": "object",
        "description": description,
        "additionalProperties": False,
        "properties": {
            "body_contains": text_list(
                "Match when the body contains any of these strings"
            ),
            "body_or_subject_contains": text_list(
                "Match when the body or subject contains any of these strings"
            ),
            "categories": text_list(
                "Match messages tagged with any of these category names"
            ),
            "from_addresses": text_list("Match mail from any of these email addresses"),
            "has_attachments": flag("Match messages that have attachments"),
            "header_contains": text_list(
                "Match when a header contains any of these strings"
            ),
            "importance": {
                "type": "string",
                "enum": ["low", "normal", "high"],
                "description": "Match messages with this importance",
            },
            "is_automatic_forward": flag("Match automatically forwarded messages"),
            "is_automatic_reply": flag("Match automatic replies"),
            "is_encrypted": flag("Match encrypted messages"),
            "is_meeting_request": flag("Match meeting requests"),
            "is_meeting_response": flag("Match meeting responses"),
            "is_non_delivery_report": flag("Match non-delivery reports"),
            "is_read_receipt": flag("Match read receipts"),
            "is_signed": flag("Match signed messages"),
            "is_voicemail": flag("Match voicemail messages"),
            "message_action_flag": {
                "type": "string",
                "enum": [
                    "any",
                    "call",
                    "doNotForward",
                    "followUp",
                    "fyi",
                    "forward",
                    "noResponseNecessary",
                    "read",
                    "reply",
                    "replyToAll",
                    "review",
                ],
                "description": "Match messages flagged with this action",
            },
            "not_sent_to_me": flag("Match messages not addressed to you"),
            "recipient_contains": text_list(
                "Match when a recipient contains any of these strings"
            ),
            "sender_contains": text_list(
                "Match when the sender contains any of these strings"
            ),
            "sensitivity": {
                "type": "string",
                "enum": ["normal", "personal", "private", "confidential"],
                "description": "Match messages with this sensitivity",
            },
            "sent_cc_me": flag("Match messages where you are on the Cc line"),
            "sent_only_to_me": flag("Match messages where you are the only recipient"),
            "sent_to_addresses": text_list(
                "Match mail sent to any of these email addresses"
            ),
            "sent_to_me": flag("Match messages where you are on the To line"),
            "sent_to_or_cc_me": flag(
                "Match messages where you are on the To or Cc line"
            ),
            "subject_contains": text_list(
                "Match when the subject contains any of these strings"
            ),
            "min_size_kb": {
                "type": "integer",
                "minimum": 0,
                "description": "Match messages at least this size in KB",
            },
            "max_size_kb": {
                "type": "integer",
                "minimum": 0,
                "description": "Match messages at most this size in KB",
            },
        },
    }


_RULE_ACTIONS_SCHEMA = {
    "type": "object",
    "description": "What the rule does to matching messages",
    "additionalProperties": False,
    "properties": {
        "assign_categories": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Category names to apply, from list_categories",
        },
        "copy_to_folder_id": _folder_id_prop("Folder to copy matching messages into"),
        "delete": {
            "type": "boolean",
            "description": "Move matching messages to Deleted Items",
        },
        "forward_as_attachment_to": {
            **_EMAIL_LIST,
            "description": "Email addresses to forward matches to as an attachment",
        },
        "forward_to": {
            **_EMAIL_LIST,
            "description": "Email addresses to forward matches to",
        },
        "mark_as_read": {
            "type": "boolean",
            "description": "Mark matching messages as read",
        },
        "mark_importance": {
            "type": "string",
            "enum": ["low", "normal", "high"],
            "description": "Importance to set on matching messages",
        },
        "move_to_folder_id": _folder_id_prop("Folder to move matching messages into"),
        "permanent_delete": {
            "type": "boolean",
            "description": "Permanently delete matching messages",
        },
        "redirect_to": {
            **_EMAIL_LIST,
            "description": "Email addresses to redirect matches to",
        },
        "stop_processing_rules": {
            "type": "boolean",
            "description": "Skip later rules when this rule matches",
        },
    },
}


def _rule_properties() -> dict:
    return {
        "display_name": {
            "type": "string",
            "description": "Name shown for the rule in Outlook",
        },
        "sequence": {
            "type": "integer",
            "minimum": 1,
            "description": "Run order among rules; lower runs first",
        },
        "is_enabled": {"type": "boolean", "description": "Whether the rule is active"},
        "conditions": _rule_predicates_schema("Conditions a message must match"),
        "exceptions": _rule_predicates_schema(
            "Conditions that exempt a message from the rule"
        ),
        "actions": _RULE_ACTIONS_SCHEMA,
    }


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_MAIL_READ,
        "label": "Read your Outlook mail",
        "capabilities": [
            "outlook.list_messages",
            "outlook.get_message",
            "outlook.list_folders",
            "outlook.list_attachments",
            "outlook.get_attachment",
            "outlook.delta_messages",
            "outlook.get_message_mime",
            "outlook.get_folder",
            "outlook.list_child_folders",
            "outlook.delta_folders",
            "outlook.list_focused_overrides",
            "outlook.get_mail_tips",
            "outlook.get_message_extension",
            "outlook.get_message_extended_properties",
            "outlook.get_folder_extended_properties",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_MAIL_READWRITE,
        "label": "Modify, move, and delete Outlook messages",
        "capabilities": [
            "outlook.delete_message",
            "outlook.move_message",
            "outlook.copy_message",
            "outlook.create_draft",
            "outlook.update_message",
            "outlook.create_folder",
            "outlook.delete_folder",
            "outlook.add_attachment",
            "outlook.delete_message_permanent",
            "outlook.create_reply_draft",
            "outlook.create_forward_draft",
            "outlook.purge_message",
            "outlook.delete_attachment",
            "outlook.update_folder",
            "outlook.move_folder",
            "outlook.copy_folder",
            "outlook.create_search_folder",
            "outlook.create_focused_override",
            "outlook.update_focused_override",
            "outlook.delete_focused_override",
            "outlook.create_mime_draft",
            "outlook.add_item_attachment",
            "outlook.update_search_folder",
            "outlook.create_message_extension",
            "outlook.update_message_extension",
            "outlook.delete_message_extension",
            "outlook.set_message_extended_property",
            "outlook.purge_folder",
            "outlook.set_folder_extended_property",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAIL_SEND,
        "label": "Send mail and reply on your behalf",
        "capabilities": [
            "outlook.send_message",
            "outlook.reply_message",
            "outlook.forward_message",
            "outlook.send_draft",
            "outlook.send_mime_message",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READ,
        "label": "Read your mailbox settings, Inbox rules, and categories",
        "capabilities": [
            "outlook.get_mailbox_settings",
            "outlook.list_rules",
            "outlook.get_rule",
            "outlook.list_categories",
            "outlook.get_category",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAILBOX_SETTINGS_READWRITE,
        "label": "Change automatic replies, Inbox rules, and categories",
        "capabilities": [
            "outlook.update_mailbox_settings",
            "outlook.create_rule",
            "outlook.update_rule",
            "outlook.delete_rule",
            "outlook.create_category",
            "outlook.update_category",
            "outlook.delete_category",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ,
        "label": "Read your basic profile",
        "capabilities": [
            "outlook.get_me",
            "outlook.list_supported_languages",
            "outlook.list_supported_time_zones",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_MAIL_READ_SHARED,
        "label": "Read mail in mailboxes shared with you",
        "capabilities": [
            "outlook.list_shared_messages",
            "outlook.get_shared_message",
            "outlook.delta_shared_messages",
            "outlook.list_shared_folders",
            "outlook.list_shared_child_folders",
            "outlook.list_shared_attachments",
            "outlook.get_shared_attachment",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAIL_READWRITE_SHARED,
        "label": "Modify, move, and delete mail in mailboxes shared with you",
        "capabilities": [
            "outlook.create_shared_draft",
            "outlook.update_shared_message",
            "outlook.move_shared_message",
            "outlook.copy_shared_message",
            "outlook.delete_shared_message",
            "outlook.create_shared_folder",
            "outlook.add_shared_attachment",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MAIL_SEND_SHARED,
        "label": "Send mail as or on behalf of mailboxes shared with you",
        "capabilities": [
            "outlook.send_shared_message",
            "outlook.reply_shared_message",
            "outlook.forward_shared_message",
            "outlook.send_shared_draft",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_NOTES_READ,
        "label": "Read your Outlook notes",
        "capabilities": [
            "outlook.list_notes",
            "outlook.get_note",
            "outlook.delta_notes",
            "outlook.list_note_attachments",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_NOTES_READWRITE,
        "label": "Create, change, and delete your Outlook notes",
        "capabilities": [
            "outlook.create_note",
            "outlook.update_note",
            "outlook.delete_note",
            "outlook.add_note_attachment",
            "outlook.delete_note_attachment",
        ],
        "default": False,
    },
]


CAPABILITIES = [
    {
        "capability_id": "outlook.list_messages",
        "provider": "outlook",
        "description": "List messages in a mail folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID or well-known name (inbox, sentitems, drafts, deleteditems, junkemail). Default: inbox",
                    "default": "inbox",
                },
                "top": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
                "skip": {"type": "integer", "minimum": 0},
                "search": {
                    "type": "string",
                    "description": "Graph $search query. Mutually exclusive with filter.",
                },
                "filter": {
                    "type": "string",
                    "description": "OData $filter expression",
                },
                "orderby": {
                    "type": "string",
                    "description": "OData $orderby expression. Default: receivedDateTime DESC",
                },
                "next_link": _next_link_prop(),
                "all_folders": {
                    "type": "boolean",
                    "default": False,
                    "description": "List across every folder in the mailbox. Ignores folder_id.",
                },
            },
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.get_message",
        "provider": "outlook",
        "description": "Fetch a single message including body",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "select": {"type": "string"},
                "body_format": {
                    "type": "string",
                    "enum": ["html", "text"],
                    "default": "html",
                },
            },
            "required": ["message_id"],
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.send_message",
        "provider": "outlook",
        "description": ("Send a new email as the signed-in user."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["Text", "HTML"],
                    "default": "Text",
                },
                "cc": {"type": "array", "items": {"type": "string"}},
                "bcc": {"type": "array", "items": {"type": "string"}},
                "save_to_sent_items": {"type": "boolean", "default": True},
            },
            "required": ["to", "subject", "body"],
        },
        "required_scopes": _SEND_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.reply_message",
        "provider": "outlook",
        "description": ("Reply (or reply-all) to a message."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "comment": {"type": "string"},
                "reply_all": {"type": "boolean", "default": False},
            },
            "required": ["message_id"],
        },
        "required_scopes": _SEND_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.forward_message",
        "provider": "outlook",
        "description": "Forward a message to one or more recipients.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Forward recipient email addresses",
                },
                "comment": {
                    "type": "string",
                    "description": "Optional comment prepended to the forwarded body",
                },
            },
            "required": ["message_id", "to"],
        },
        "required_scopes": _SEND_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.create_draft",
        "provider": "outlook",
        "description": ("Create a draft message without sending it."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "array", "items": {"type": "string"}},
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["Text", "HTML"],
                    "default": "Text",
                },
                "cc": {"type": "array", "items": {"type": "string"}},
                "bcc": {"type": "array", "items": {"type": "string"}},
                "folder_id": _folder_id_prop(
                    "Folder from list_folders to create the message in. Default: Drafts"
                ),
            },
            "required": [],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.update_message",
        "provider": "outlook",
        "description": (
            "Patch mutable properties (isRead, flag, categories, body) on a message."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "is_read": {"type": "boolean"},
                "categories": {"type": "array", "items": {"type": "string"}},
                "importance": {
                    "type": "string",
                    "enum": ["low", "normal", "high"],
                },
                "flag": {
                    "type": "string",
                    "enum": ["notFlagged", "flagged", "complete"],
                    "description": "followupFlag.flagStatus value",
                },
                "body": {"type": "string"},
                "body_type": {
                    "type": "string",
                    "enum": ["Text", "HTML"],
                    "default": "Text",
                },
            },
            "required": ["message_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.send_draft",
        "provider": "outlook",
        "description": ("Send an existing draft message."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop("Draft message ID"),
            },
            "required": ["message_id"],
        },
        "required_scopes": _SEND_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.delete_message",
        "provider": "outlook",
        "description": ("Soft-delete a message by moving it to Deleted Items."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
            },
            "required": ["message_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.delete_message_permanent",
        "provider": "outlook",
        "description": "Hard-delete a message that is already in Deleted Items.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
            },
            "required": ["message_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.move_message",
        "provider": "outlook",
        "description": ("Move a message to another folder."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "destination_folder_id": _folder_id_prop(
                    "Destination folder ID or well-known name (e.g. 'archive')"
                ),
            },
            "required": ["message_id", "destination_folder_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.copy_message",
        "provider": "outlook",
        "description": "Copy a message to another folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "destination_folder_id": _folder_id_prop(
                    "Destination folder ID or well-known name"
                ),
            },
            "required": ["message_id", "destination_folder_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.list_folders",
        "provider": "outlook",
        "description": "List the mailbox's folders",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "top": {"type": "integer", "minimum": 1, "maximum": 250, "default": 50},
                "include_hidden": {"type": "boolean", "default": False},
                "next_link": _next_link_prop(),
            },
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.create_folder",
        "provider": "outlook",
        "description": (
            "Create a mail folder, optionally as a child of another folder."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {"type": "string"},
                "parent_folder_id": _folder_id_prop(
                    "Parent folder ID. Omit to create at the mailbox root."
                ),
            },
            "required": ["display_name"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.delete_folder",
        "provider": "outlook",
        "description": ("Delete a mail folder."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_id_prop("Folder ID to delete"),
            },
            "required": ["folder_id"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.list_attachments",
        "provider": "outlook",
        "description": "List attachments on a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "next_link": _next_link_prop(),
            },
            "required": ["message_id"],
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.get_attachment",
        "provider": "outlook",
        "description": "Get one attachment (file / item / reference) on a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop(),
                "attachment_id": _attachment_id_prop(),
            },
            "required": ["message_id", "attachment_id"],
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.add_attachment",
        "provider": "outlook",
        "description": ("Attach a file to a draft message."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": _message_id_prop("Draft message ID"),
                "name": {"type": "string"},
                "content_bytes": {
                    "type": "string",
                    "description": "Base64-encoded file content",
                },
                "content_type": {
                    "type": "string",
                    "description": "Optional MIME type (e.g. 'application/pdf')",
                },
            },
            "required": ["message_id", "name", "content_bytes"],
        },
        "required_scopes": _RW_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "outlook.delta_messages",
        "provider": "outlook",
        "description": "Incremental sync of messages via Graph delta query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": {"type": "string", "default": "inbox"},
                "delta_link": {
                    "type": "string",
                    "description": "delta_link returned by a previous call. Omit on first sync.",
                },
            },
        },
        "required_scopes": _READ_SCOPES,
        "scope_options": _SCOPE_OPTIONS,
    },
]


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: list,
    scopes: list,
    destructive: bool = False,
) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "outlook",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
        "required_scopes": scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


_CLASSIFY_AS = {
    "type": "string",
    "enum": ["focused", "other"],
    "description": "Send this sender's mail to Focused or Other",
}

_WEEKDAYS = [
    "sunday",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
]

_MAIL_TIP_OPTIONS = [
    "automaticReplies",
    "mailboxFullStatus",
    "customMailTip",
    "externalMemberCount",
    "totalMemberCount",
    "maxMessageSize",
    "deliveryRestriction",
    "moderationStatus",
    "recipientScope",
    "recipientSuggestions",
]

CAPABILITIES += [
    _cap(
        "outlook.get_me",
        "Get the signed-in user's profile",
        {},
        [],
        _USER_SCOPES,
    ),
    _cap(
        "outlook.get_message_mime",
        "Get the raw MIME source of a message",
        {"message_id": _message_id_prop("Message ID from list_messages")},
        ["message_id"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.create_reply_draft",
        "Create a reply or reply-all draft without sending it",
        {
            "message_id": _message_id_prop(
                "Message ID to reply to, from list_messages"
            ),
            "comment": {
                "type": "string",
                "description": "Text placed above the quoted original message",
            },
            "reply_all": {
                "type": "boolean",
                "default": False,
                "description": "Address the draft to all original recipients",
            },
        },
        ["message_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.create_forward_draft",
        "Create a forward draft without sending it",
        {
            "message_id": _message_id_prop("Message ID to forward, from list_messages"),
            "to": {
                **_EMAIL_LIST,
                "description": "Recipient email addresses for the forward",
            },
            "comment": {
                "type": "string",
                "description": "Text placed above the forwarded message",
            },
        },
        ["message_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.purge_message",
        "Permanently delete a message; users cannot recover it (kept in Recoverable Items until retention)",
        {"message_id": _message_id_prop("Message ID from list_messages")},
        ["message_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_attachment",
        "Remove an attachment from a message",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "attachment_id": _attachment_id_prop(),
        },
        ["message_id", "attachment_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.get_folder",
        "Get one mail folder with its item counts",
        {
            "folder_id": _folder_id_prop(
                "Folder ID from list_folders, or a well-known name like inbox"
            )
        },
        ["folder_id"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.list_child_folders",
        "List the subfolders of a mail folder",
        {
            "folder_id": _folder_id_prop("Parent folder ID from list_folders"),
            "top": {
                "type": "integer",
                "minimum": 1,
                "maximum": 250,
                "default": 50,
                "description": "Maximum folders per page",
            },
            "include_hidden": {
                "type": "boolean",
                "default": False,
                "description": "Include hidden folders",
            },
            "next_link": _next_link_prop(),
        },
        ["folder_id"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.update_folder",
        "Rename a mail folder",
        {
            "folder_id": _folder_id_prop("Folder ID from list_folders"),
            "display_name": {"type": "string", "description": "New folder name"},
        },
        ["folder_id", "display_name"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.move_folder",
        "Move a mail folder under another folder",
        {
            "folder_id": _folder_id_prop("Folder ID to move, from list_folders"),
            "destination_folder_id": _folder_id_prop(
                "New parent folder ID from list_folders, or a well-known name"
            ),
        },
        ["folder_id", "destination_folder_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.copy_folder",
        "Copy a mail folder and its contents under another folder",
        {
            "folder_id": _folder_id_prop("Folder ID to copy, from list_folders"),
            "destination_folder_id": _folder_id_prop(
                "Parent folder ID for the copy, from list_folders"
            ),
        },
        ["folder_id", "destination_folder_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delta_folders",
        "Incremental sync of the top-level mail folder list",
        {"delta_link": _delta_link_prop()},
        [],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.create_search_folder",
        "Create a search folder that shows messages matching a filter",
        {
            "display_name": {
                "type": "string",
                "description": "Name for the new search folder",
            },
            "filter_query": {
                "type": "string",
                "description": "OData filter messages must match, e.g. contains(subject, 'invoice')",
            },
            "source_folder_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Folder IDs to search, from list_folders",
            },
            "include_nested_folders": {
                "type": "boolean",
                "default": True,
                "description": "Also search subfolders of the source folders",
            },
            "parent_folder_id": _folder_id_prop(
                "Folder to create it under, from list_folders. Default: searchfolders"
            ),
        },
        ["display_name", "filter_query", "source_folder_ids"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.list_rules",
        "Inbox rules with their conditions, actions, and run order",
        {},
        [],
        _SETTINGS_READ_SCOPES,
    ),
    _cap(
        "outlook.get_rule",
        "Get one Inbox rule with its conditions and actions",
        {"rule_id": _rule_id_prop()},
        ["rule_id"],
        _SETTINGS_READ_SCOPES,
    ),
    _cap(
        "outlook.create_rule",
        "Create an Inbox rule that acts on incoming mail",
        _rule_properties(),
        ["display_name", "actions"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_rule",
        "Change an Inbox rule's name, order, conditions, or actions",
        {"rule_id": _rule_id_prop(), **_rule_properties()},
        ["rule_id"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_rule",
        "Permanently remove a rule so it stops acting on new mail",
        {"rule_id": _rule_id_prop()},
        ["rule_id"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.list_categories",
        "List the categories defined for the mailbox",
        {},
        [],
        _SETTINGS_READ_SCOPES,
    ),
    _cap(
        "outlook.get_category",
        "A category's name and preset color",
        {"category_id": _category_id_prop()},
        ["category_id"],
        _SETTINGS_READ_SCOPES,
    ),
    _cap(
        "outlook.create_category",
        "Add a category to the mailbox's category list",
        {
            "display_name": {
                "type": "string",
                "description": "Category name; must be unique and cannot be changed later",
            },
            "color": {
                "type": "string",
                "enum": _CATEGORY_COLORS,
                "default": "none",
                "description": "Outlook color preset, preset0 to preset24, or none",
            },
        },
        ["display_name"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_category",
        "Change a category's color",
        {
            "category_id": _category_id_prop(),
            "color": {
                "type": "string",
                "enum": _CATEGORY_COLORS,
                "description": "Outlook color preset, preset0 to preset24, or none",
            },
        },
        ["category_id", "color"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_category",
        "Delete a category from the mailbox's category list",
        {"category_id": _category_id_prop()},
        ["category_id"],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.list_focused_overrides",
        "List senders always sorted into Focused or Other",
        {},
        [],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.create_focused_override",
        "Always sort a sender's mail into Focused or Other",
        {
            "sender_email": {"type": "string", "description": "Sender's email address"},
            "sender_name": {
                "type": "string",
                "description": "Optional display name for the sender",
            },
            "classify_as": _CLASSIFY_AS,
        },
        ["sender_email", "classify_as"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_focused_override",
        "Change whether a sender goes to Focused or Other",
        {"override_id": _override_id_prop(), "classify_as": _CLASSIFY_AS},
        ["override_id", "classify_as"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_focused_override",
        "Remove a Focused Inbox sender override",
        {"override_id": _override_id_prop()},
        ["override_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.get_mailbox_settings",
        "Get automatic replies, time zone, language, and working hours",
        {},
        [],
        _SETTINGS_READ_SCOPES,
    ),
    _cap(
        "outlook.update_mailbox_settings",
        "Change automatic replies, time zone, language, formats, or working hours",
        {
            "automatic_replies_status": {
                "type": "string",
                "enum": ["disabled", "alwaysEnabled", "scheduled"],
                "description": "Turn automatic replies off, on, or on for a scheduled window",
            },
            "automatic_replies_external_audience": {
                "type": "string",
                "enum": ["none", "contactsOnly", "all"],
                "description": "Which outside senders get the external reply",
            },
            "automatic_replies_internal_message": {
                "type": "string",
                "description": "Reply sent to people in your organization",
            },
            "automatic_replies_external_message": {
                "type": "string",
                "description": "Reply sent to people outside your organization",
            },
            "automatic_replies_start": {
                "type": "string",
                "description": "Scheduled start, e.g. 2026-11-01T09:00:00",
            },
            "automatic_replies_end": {
                "type": "string",
                "description": "Scheduled end, e.g. 2026-11-08T17:00:00",
            },
            "automatic_replies_time_zone": {
                "type": "string",
                "default": "UTC",
                "description": "Time zone for the schedule, from list_supported_time_zones",
            },
            "time_zone": {
                "type": "string",
                "description": "Mailbox time zone alias from list_supported_time_zones",
            },
            "language_locale": {
                "type": "string",
                "description": "Mailbox locale from list_supported_languages, e.g. en-US",
            },
            "date_format": {
                "type": "string",
                "description": "Date format, e.g. yyyy-MM-dd",
            },
            "time_format": {"type": "string", "description": "Time format, e.g. HH:mm"},
            "delegate_meeting_message_delivery_options": {
                "type": "string",
                "enum": [
                    "sendToDelegateAndInformationToPrincipal",
                    "sendToDelegateAndPrincipal",
                    "sendToDelegateOnly",
                ],
                "description": "Who receives meeting requests when you have a delegate",
            },
            "working_days": {
                "type": "array",
                "items": {"type": "string", "enum": _WEEKDAYS},
                "description": "Days you work",
            },
            "working_hours_start": {
                "type": "string",
                "description": "Start of the work day, e.g. 08:00:00",
            },
            "working_hours_end": {
                "type": "string",
                "description": "End of the work day, e.g. 17:00:00",
            },
            "working_hours_time_zone": {
                "type": "string",
                "description": "Time zone for working hours, from list_supported_time_zones",
            },
        },
        [],
        _SETTINGS_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.list_supported_languages",
        "List the languages the mailbox supports",
        {},
        [],
        _USER_SCOPES,
    ),
    _cap(
        "outlook.list_supported_time_zones",
        "List the time zones the mailbox supports",
        {
            "time_zone_standard": {
                "type": "string",
                "enum": ["Windows", "Iana"],
                "description": "Naming standard for the time zones. Default: Windows",
            }
        },
        [],
        _USER_SCOPES,
    ),
    _cap(
        "outlook.get_mail_tips",
        "Check recipients for out of office, full mailbox, and other MailTips",
        {
            "email_addresses": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Recipient email addresses to check",
            },
            "options": {
                "type": "array",
                "items": {"type": "string", "enum": _MAIL_TIP_OPTIONS},
                "description": "MailTips to fetch. Default: automaticReplies and mailboxFullStatus",
            },
        },
        ["email_addresses"],
        _READ_SCOPES,
    ),
]


_NOTE_BODY_TYPE = {
    "type": "string",
    "enum": ["text", "html"],
    "default": "text",
    "description": "Format of the note body",
}

_EXTENSION_PRIMITIVE = {"type": ["string", "number", "boolean"]}

_EXTENSION_DATA = {
    "type": "object",
    "description": "Custom fields as name and value pairs; values are text, numbers, true/false, or lists",
    "minProperties": 1,
    "additionalProperties": {
        "anyOf": [
            _EXTENSION_PRIMITIVE,
            {"type": "array", "items": _EXTENSION_PRIMITIVE},
        ]
    },
}

_EXTENDED_PROPERTY_ID = {
    "type": "string",
    "description": "MAPI property ID, e.g. String {guid} Name MyProp",
}

CAPABILITIES += [
    _cap(
        "outlook.send_mime_message",
        "Send a message given its full MIME source, for example a signed S/MIME message",
        {
            "mime": {
                "type": "string",
                "description": "Raw RFC 822 message with headers and body. The connector encodes it.",
            },
            "mime_base64": {
                "type": "string",
                "description": "Same message already base64 encoded. Use instead of mime.",
            },
        },
        [],
        _SEND_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.create_mime_draft",
        "Create a draft from a full MIME message",
        {
            "mime": {
                "type": "string",
                "description": "Raw RFC 822 message with headers and body. The connector encodes it.",
            },
            "mime_base64": {
                "type": "string",
                "description": "Same message already base64 encoded. Use instead of mime.",
            },
        },
        [],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.add_item_attachment",
        "Attach an email, event, or contact to a draft as an embedded item",
        {
            "message_id": _message_id_prop("Draft message ID from list_messages"),
            "name": {
                "type": "string",
                "description": "Name shown for the attachment",
            },
            "item_type": {
                "type": "string",
                "enum": ["message", "event", "contact"],
                "description": "Kind of item to embed",
            },
            "subject": {
                "type": "string",
                "description": "Subject of the embedded message or event",
            },
            "body": {
                "type": "string",
                "description": "Body of the embedded message or event",
            },
            "body_type": {
                "type": "string",
                "enum": ["Text", "HTML"],
                "default": "Text",
                "description": "Format of body",
            },
            "to": {
                **_EMAIL_LIST,
                "description": "Recipients of the embedded message",
            },
            "start": {
                "type": "string",
                "description": "Event start, e.g. 2026-11-02T18:00:00. Required for events.",
            },
            "end": {
                "type": "string",
                "description": "Event end, e.g. 2026-11-02T19:00:00. Required for events.",
            },
            "time_zone": {
                "type": "string",
                "default": "UTC",
                "description": "Time zone for start and end, from list_supported_time_zones",
            },
            "given_name": {"type": "string", "description": "Contact first name"},
            "surname": {"type": "string", "description": "Contact last name"},
            "email_addresses": {
                **_EMAIL_LIST,
                "description": "Contact email addresses",
            },
        },
        ["message_id", "name", "item_type"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_search_folder",
        "Change a search folder's name, filter, or source folders",
        {
            "folder_id": _folder_id_prop("Search folder ID from list_child_folders"),
            "display_name": {"type": "string", "description": "New folder name"},
            "filter_query": {
                "type": "string",
                "description": "OData filter messages must match, e.g. contains(subject, 'invoice')",
            },
            "source_folder_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Folder IDs to search, from list_folders",
            },
            "include_nested_folders": {
                "type": "boolean",
                "description": "Also search subfolders of the source folders",
            },
        },
        ["folder_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.get_message_extension",
        "Read the custom app data stored on a message under one extension name",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "extension_name": _extension_name_prop(),
        },
        ["message_id", "extension_name"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.create_message_extension",
        "Store custom app data on a message as an open extension",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "extension_name": {
                "type": "string",
                "description": "Unique name in reverse DNS form, e.g. com.contoso.referral",
            },
            "data": _EXTENSION_DATA,
        },
        ["message_id", "extension_name", "data"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_message_extension",
        "Add or change fields in a message's open extension; fields not sent are kept",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "extension_name": _extension_name_prop(),
            "data": _EXTENSION_DATA,
        },
        ["message_id", "extension_name", "data"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_message_extension",
        "Delete an open extension from a message",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "extension_name": _extension_name_prop(),
        },
        ["message_id", "extension_name"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.get_message_extended_properties",
        "Read MAPI extended properties on a message by property ID",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "property_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "MAPI property IDs, e.g. String {guid} Name MyProp",
            },
            "multi_value": {
                "type": "boolean",
                "default": False,
                "description": "Read multi-value properties instead of single-value ones",
            },
        },
        ["message_id", "property_ids"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.set_message_extended_property",
        "Create or change a MAPI extended property on a message",
        {
            "message_id": _message_id_prop("Message ID from list_messages"),
            "property_id": _EXTENDED_PROPERTY_ID,
            "value": {
                "type": "string",
                "description": "Value for a single-value property",
            },
            "values": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Values for a multi-value property. Use instead of value.",
            },
        },
        ["message_id", "property_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.purge_folder",
        "Permanently delete a mail folder and all its messages. It cannot be recovered.",
        {"folder_id": _folder_id_prop("Folder ID from list_folders")},
        ["folder_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.get_folder_extended_properties",
        "Read MAPI extended properties on a mail folder by property ID",
        {
            "folder_id": _folder_id_prop("Folder ID from list_folders"),
            "property_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "MAPI property IDs, e.g. String {guid} Name MyProp",
            },
            "multi_value": {
                "type": "boolean",
                "default": False,
                "description": "Read multi-value properties instead of single-value ones",
            },
        },
        ["folder_id", "property_ids"],
        _READ_SCOPES,
    ),
    _cap(
        "outlook.set_folder_extended_property",
        "Create or change a MAPI extended property on a mail folder",
        {
            "folder_id": _folder_id_prop("Folder ID from list_folders"),
            "property_id": _EXTENDED_PROPERTY_ID,
            "value": {
                "type": "string",
                "description": "Value for a single-value property",
            },
            "values": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Values for a multi-value property. Use instead of value.",
            },
        },
        ["folder_id", "property_id"],
        _RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.list_notes",
        "List notes in the Notes folder",
        {
            "top": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "default": 50,
                "description": "Maximum notes per page",
            },
            "filter": {
                "type": "string",
                "description": "OData filter, e.g. startsWith(subject, 'Standup')",
            },
            "orderby": {
                "type": "string",
                "description": "Sort order. Default: lastModifiedDateTime desc",
            },
            "next_link": _next_link_prop(),
        },
        [],
        _NOTES_READ_SCOPES,
    ),
    _cap(
        "outlook.get_note",
        "Get one note with its full body",
        {"note_id": _note_id_prop()},
        ["note_id"],
        _NOTES_READ_SCOPES,
    ),
    _cap(
        "outlook.create_note",
        "Create a note in the Notes folder",
        {
            "subject": {"type": "string", "description": "Title of the note"},
            "body": {"type": "string", "description": "Content of the note"},
            "body_type": _NOTE_BODY_TYPE,
            "categories": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Category names from list_categories",
            },
        },
        ["body"],
        _NOTES_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_note",
        "Change a note's title, body, or categories",
        {
            "note_id": _note_id_prop(),
            "subject": {"type": "string", "description": "New title"},
            "body": {"type": "string", "description": "New content"},
            "body_type": _NOTE_BODY_TYPE,
            "categories": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Category names from list_categories; replaces the current list",
            },
            "change_key": {
                "type": "string",
                "description": "change_key from get_note; the update fails if the note changed since",
            },
        },
        ["note_id"],
        _NOTES_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_note",
        "Remove a note from the Notes folder",
        {"note_id": _note_id_prop()},
        ["note_id"],
        _NOTES_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delta_notes",
        "Incremental sync of notes added, changed, or deleted",
        {"delta_link": _delta_link_prop()},
        [],
        _NOTES_READ_SCOPES,
    ),
    _cap(
        "outlook.list_note_attachments",
        "List the inline images on a note",
        {"note_id": _note_id_prop()},
        ["note_id"],
        _NOTES_READ_SCOPES,
    ),
    _cap(
        "outlook.add_note_attachment",
        "Add an inline image to a note, up to 3 MB",
        {
            "note_id": _note_id_prop(),
            "name": {"type": "string", "description": "File name, e.g. screenshot.png"},
            "content_type": {
                "type": "string",
                "enum": ["image/png", "image/jpeg", "image/gif", "image/bmp"],
                "description": "Image type",
            },
            "content_bytes": {
                "type": "string",
                "description": "Base64 encoded image content",
            },
            "content_id": {
                "type": "string",
                "description": "ID to reference the image in the note body as cid:<content_id>",
            },
        },
        ["note_id", "name", "content_type", "content_bytes", "content_id"],
        _NOTES_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_note_attachment",
        "Remove an inline image from a note",
        {"note_id": _note_id_prop(), "attachment_id": _note_attachment_id_prop()},
        ["note_id", "attachment_id"],
        _NOTES_RW_SCOPES,
        destructive=True,
    ),
]

_BODY_TYPE = {
    "type": "string",
    "enum": ["Text", "HTML"],
    "default": "Text",
    "description": "Body format",
}


def _addresses(description: str, min_items: int = 0) -> dict:
    prop: dict = {
        "type": "array",
        "items": {"type": "string"},
        "description": description,
    }
    if min_items:
        prop["minItems"] = min_items
    return prop


CAPABILITIES += [
    _cap(
        "outlook.list_shared_folders",
        "List top-level mail folders in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "top": {
                "type": "integer",
                "minimum": 1,
                "maximum": 250,
                "default": 50,
                "description": "Maximum folders per page",
            },
            "include_hidden": {
                "type": "boolean",
                "default": False,
                "description": "Include hidden folders",
            },
            "next_link": _next_link_prop(),
        },
        ["mailbox"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.list_shared_child_folders",
        "List the child folders of a folder in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "folder_id": _shared_folder_id_prop(
                "Parent folder ID from list_shared_folders"
            ),
            "top": {
                "type": "integer",
                "minimum": 1,
                "maximum": 250,
                "default": 50,
                "description": "Maximum folders per page",
            },
            "include_hidden": {
                "type": "boolean",
                "default": False,
                "description": "Include hidden folders",
            },
            "next_link": _next_link_prop(),
        },
        ["mailbox", "folder_id"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.list_shared_messages",
        "List messages in a folder of a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "folder_id": {
                "type": "string",
                "default": "inbox",
                "description": "Folder ID from list_shared_folders or a name like inbox. Default: inbox",
            },
            "all_folders": {
                "type": "boolean",
                "default": False,
                "description": "List across every folder in the mailbox. Ignores folder_id.",
            },
            "top": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "default": 50,
                "description": "Maximum messages per page",
            },
            "skip": {
                "type": "integer",
                "minimum": 0,
                "description": "Number of messages to skip",
            },
            "search": {
                "type": "string",
                "description": "Search query, e.g. from:alice@example.com. Ignores filter.",
            },
            "filter": {"type": "string", "description": "OData filter expression"},
            "orderby": {
                "type": "string",
                "description": "OData sort order. Default: receivedDateTime DESC",
            },
            "next_link": _next_link_prop(),
        },
        ["mailbox"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.get_shared_message",
        "Get one message with its body from a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "select": {
                "type": "string",
                "description": "Comma separated Graph fields to return",
            },
            "body_format": {
                "type": "string",
                "enum": ["html", "text"],
                "default": "html",
                "description": "Return the body as HTML or plain text",
            },
        },
        ["mailbox", "message_id"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.delta_shared_messages",
        "Incremental sync of messages in a folder of a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "folder_id": {
                "type": "string",
                "default": "inbox",
                "description": "Folder ID from list_shared_folders or a name like inbox. Default: inbox",
            },
            "delta_link": _delta_link_prop(),
        },
        ["mailbox"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.list_shared_attachments",
        "List attachments on a message in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "next_link": _next_link_prop(),
        },
        ["mailbox", "message_id"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.get_shared_attachment",
        "Get one attachment with its content from a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "attachment_id": _shared_attachment_id_prop(),
        },
        ["mailbox", "message_id", "attachment_id"],
        _SHARED_READ_SCOPES,
    ),
    _cap(
        "outlook.create_shared_draft",
        "Create a draft in a shared mailbox without sending it",
        {
            "mailbox": _mailbox_prop(),
            "to": _addresses("Recipient email addresses"),
            "subject": {"type": "string", "description": "Subject line"},
            "body": {"type": "string", "description": "Message body"},
            "body_type": _BODY_TYPE,
            "cc": _addresses("Cc email addresses"),
            "bcc": _addresses("Bcc email addresses"),
            "folder_id": _shared_folder_id_prop(
                "Folder from list_shared_folders to create the message in. Default: Drafts"
            ),
        },
        ["mailbox"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.update_shared_message",
        "Change read state, flag, categories, importance, or body of a shared mailbox message",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "is_read": {
                "type": "boolean",
                "description": "Mark the message read or unread",
            },
            "categories": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Category names; replaces the current list",
            },
            "importance": {
                "type": "string",
                "enum": ["low", "normal", "high"],
                "description": "Message importance",
            },
            "flag": {
                "type": "string",
                "enum": ["notFlagged", "flagged", "complete"],
                "description": "Follow-up flag status",
            },
            "body": {"type": "string", "description": "New body, for drafts"},
            "body_type": _BODY_TYPE,
        },
        ["mailbox", "message_id"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.move_shared_message",
        "Move a message to another folder in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "destination_folder_id": _shared_folder_id_prop(
                "Destination folder from list_shared_folders, or a name like archive"
            ),
        },
        ["mailbox", "message_id", "destination_folder_id"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.copy_shared_message",
        "Copy a message to another folder in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(),
            "destination_folder_id": _shared_folder_id_prop(
                "Destination folder from list_shared_folders, or a name like archive"
            ),
        },
        ["mailbox", "message_id", "destination_folder_id"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.delete_shared_message",
        "Move a message in a shared mailbox to its Deleted Items",
        {"mailbox": _mailbox_prop(), "message_id": _shared_message_id_prop()},
        ["mailbox", "message_id"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.create_shared_folder",
        "Create a mail folder in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "display_name": {"type": "string", "description": "Name of the new folder"},
            "parent_folder_id": _shared_folder_id_prop(
                "Parent folder from list_shared_folders. Omit to create at the root."
            ),
        },
        ["mailbox", "display_name"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.add_shared_attachment",
        "Attach a small file to a draft in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(
                "Draft message ID from create_shared_draft"
            ),
            "name": {"type": "string", "description": "File name, e.g. report.pdf"},
            "content_bytes": {
                "type": "string",
                "description": "Base64 encoded file content",
            },
            "content_type": {
                "type": "string",
                "description": "MIME type, e.g. application/pdf",
            },
        },
        ["mailbox", "message_id", "name", "content_bytes"],
        _SHARED_RW_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.send_shared_message",
        "Send a new email from a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "to": _addresses("Recipient email addresses", min_items=1),
            "subject": {"type": "string", "description": "Subject line"},
            "body": {"type": "string", "description": "Message body"},
            "body_type": _BODY_TYPE,
            "cc": _addresses("Cc email addresses"),
            "bcc": _addresses("Bcc email addresses"),
            "save_to_sent_items": {
                "type": "boolean",
                "default": True,
                "description": "Keep a copy in the shared mailbox Sent Items",
            },
        },
        ["mailbox", "to", "subject", "body"],
        _SHARED_SEND_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.reply_shared_message",
        "Reply or reply-all to a message in a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(
                "Message ID to reply to, from list_shared_messages"
            ),
            "comment": {
                "type": "string",
                "description": "Text placed above the quoted original message",
            },
            "reply_all": {
                "type": "boolean",
                "default": False,
                "description": "Reply to all recipients instead of only the sender",
            },
        },
        ["mailbox", "message_id"],
        _SHARED_SEND_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.forward_shared_message",
        "Forward a message from a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(
                "Message ID to forward, from list_shared_messages"
            ),
            "to": _addresses("Forward recipient email addresses", min_items=1),
            "comment": {
                "type": "string",
                "description": "Text placed above the forwarded message",
            },
        },
        ["mailbox", "message_id", "to"],
        _SHARED_SEND_SCOPES,
        destructive=True,
    ),
    _cap(
        "outlook.send_shared_draft",
        "Send an existing draft from a shared mailbox",
        {
            "mailbox": _mailbox_prop(),
            "message_id": _shared_message_id_prop(
                "Draft message ID from create_shared_draft"
            ),
        },
        ["mailbox", "message_id"],
        _SHARED_SEND_SCOPES,
        destructive=True,
    ),
]
