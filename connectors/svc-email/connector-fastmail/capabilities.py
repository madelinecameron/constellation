"""Fastmail (JMAP) capability declarations.

Fastmail uses static Bearer-token auth ("API tokens" — generated in the
Fastmail web UI under Settings -> Privacy & Security -> Connected apps & API
tokens). There is no OAuth flow; ``required_scopes`` reflects the JMAP
capability URIs the connector relies on so the operator UI can show *what*
each capability touches even though they aren't OAuth scopes.
"""

JMAP_CORE = "urn:ietf:params:jmap:core"
JMAP_MAIL = "urn:ietf:params:jmap:mail"
JMAP_SUBMISSION = "urn:ietf:params:jmap:submission"
JMAP_VACATION = "urn:ietf:params:jmap:vacationresponse"
JMAP_CONTACTS = "urn:ietf:params:jmap:contacts"
JMAP_MASKED_EMAIL = "https://www.fastmail.com/dev/maskedemail"

_MAIL = [JMAP_CORE, JMAP_MAIL]
_SEND = [JMAP_CORE, JMAP_MAIL, JMAP_SUBMISSION]
_VACATION = [JMAP_CORE, JMAP_VACATION]
_CONTACTS = [JMAP_CORE, JMAP_CONTACTS]
_MASKED = [JMAP_CORE, JMAP_MASKED_EMAIL]


_SCOPE_OPTIONS = [
    {
        "scope": "fastmail_read",
        "label": "Read your Fastmail messages, mailboxes, and identities",
        "capabilities": [
            "fastmail.list_mailboxes",
            "fastmail.list_emails",
            "fastmail.get_email",
            "fastmail.list_identities",
            "fastmail.list_changes",
            "fastmail.search",
            "fastmail.get_session",
            "fastmail.download_blob",
            "fastmail.query_mailboxes",
            "fastmail.list_mailbox_changes",
            "fastmail.get_thread",
            "fastmail.list_thread_changes",
            "fastmail.list_email_query_changes",
            "fastmail.get_search_snippets",
            "fastmail.parse_email",
            "fastmail.list_identity_changes",
            "fastmail.list_submissions",
            "fastmail.get_submission",
            "fastmail.list_submission_changes",
        ],
        "default": True,
    },
    {
        "scope": "fastmail_modify",
        "label": "Organize, draft, import, and delete Fastmail messages and mailboxes",
        "capabilities": [
            "fastmail.move_email",
            "fastmail.trash_email",
            "fastmail.flag_email",
            "fastmail.upload_blob",
            "fastmail.create_mailbox",
            "fastmail.update_mailbox",
            "fastmail.create_draft",
            "fastmail.update_keywords",
            "fastmail.update_email_mailboxes",
            "fastmail.delete_email",
            "fastmail.copy_email",
            "fastmail.import_email",
            "fastmail.copy_blob",
        ],
        "default": False,
    },
    {
        "scope": "fastmail_send",
        "label": "Send mail on your behalf and manage sending identities",
        "capabilities": [
            "fastmail.send_email",
            "fastmail.send_draft",
            "fastmail.cancel_submission",
            "fastmail.delete_submission",
            "fastmail.create_identity",
            "fastmail.update_identity",
        ],
        "default": False,
    },
    {
        "scope": "fastmail_vacation",
        "label": "Read and change your vacation auto-reply",
        "capabilities": [
            "fastmail.get_vacation_response",
            "fastmail.update_vacation_response",
        ],
        "default": False,
    },
    {
        "scope": "fastmail_masked_email",
        "label": "View and manage your Masked Email addresses",
        "capabilities": [
            "fastmail.list_masked_emails",
            "fastmail.create_masked_email",
            "fastmail.update_masked_email",
        ],
        "default": False,
    },
    {
        "scope": "fastmail_contacts_read",
        "label": "Read your Fastmail contacts and address books",
        "capabilities": [
            "fastmail.list_address_books",
            "fastmail.list_contacts",
            "fastmail.get_contact",
            "fastmail.list_contact_changes",
            "fastmail.list_address_book_changes",
        ],
        "default": False,
    },
    {
        "scope": "fastmail_contacts_write",
        "label": "Create, edit, and delete your Fastmail contacts and address books",
        "capabilities": [
            "fastmail.create_address_book",
            "fastmail.update_address_book",
            "fastmail.create_contact",
            "fastmail.update_contact",
            "fastmail.delete_contact",
            "fastmail.copy_contact",
        ],
        "default": False,
    },
]


_ACCOUNT_ID_PROP = {
    "type": "string",
    "description": "Optional Fastmail account ID. Defaults to the session's primary account.",
}

_MAILBOX_ID_PROP = {
    "type": "string",
    "description": "JMAP Mailbox ID (per-account)",
    "x-enum-from": "fastmail.list_mailboxes",
    "x-enum-value-path": "$.mailboxes[*].id",
    "x-enum-label-path": "$.mailboxes[*].name",
}

_SINCE_STATE_PROP = {
    "type": "string",
    "description": "State string from a prior list or get response for the same object type.",
}

_MAX_CHANGES_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 500,
    "description": "Optional cap on how many changed IDs to return in one call.",
}

_EMAIL_ID_PROP = {
    "type": "string",
    "description": "Email ID from a prior list_emails or search result.",
}

_IDENTITY_ID_PROP = {
    "type": "string",
    "description": "Identity ID from list_identities.",
    "x-enum-from": "fastmail.list_identities",
    "x-enum-value-path": "$.identities[*].id",
    "x-enum-label-path": "$.identities[*].email",
}

_ADDRESS_BOOK_ID_PROP = {
    "type": "string",
    "description": "Address book ID from list_address_books.",
    "x-enum-from": "fastmail.list_address_books",
    "x-enum-value-path": "$.address_books[*].id",
    "x-enum-label-path": "$.address_books[*].name",
}

_MASKED_EMAIL_ID_PROP = {
    "type": "string",
    "description": "Masked Email ID from list_masked_emails.",
    "x-enum-from": "fastmail.list_masked_emails",
    "x-enum-value-path": "$.masked_emails[*].id",
    "x-enum-label-path": "$.masked_emails[*].email",
}

_SUBMISSION_ID_PROP = {
    "type": "string",
    "description": "Submission ID from send_email, send_draft, or list_submissions.",
}

_CONTACT_ID_PROP = {
    "type": "string",
    "description": "Contact ID from a prior list_contacts result.",
}

_ATTACHMENTS_PROP = {
    "type": "array",
    "description": "Files to attach. Each needs a blob_id from upload_blob, plus optional name and type.",
    "items": {
        "type": "object",
        "properties": {
            "blob_id": {"type": "string", "description": "Blob ID from upload_blob."},
            "name": {
                "type": "string",
                "description": "File name shown to the recipient.",
            },
            "type": {
                "type": "string",
                "description": "MIME type (e.g. application/pdf).",
            },
        },
        "required": ["blob_id"],
    },
}

_EMAIL_FILTER_PROPS = {
    "mailbox_id": {
        **_MAILBOX_ID_PROP,
        "description": "Restrict to one mailbox (get IDs from list_mailboxes).",
    },
    "not_in_mailbox_id": {**_MAILBOX_ID_PROP, "description": "Exclude one mailbox."},
    "from": {"type": "string", "description": "Substring match on From address."},
    "to": {"type": "string", "description": "Substring match on To address."},
    "subject": {"type": "string", "description": "Substring match on the subject."},
    "text": {
        "type": "string",
        "description": "Full-text search across body and headers.",
    },
    "after": {
        "type": "string",
        "format": "date-time",
        "description": "Earliest received date (ISO-8601, e.g. 2026-01-01T00:00:00Z).",
    },
    "before": {
        "type": "string",
        "format": "date-time",
        "description": "Latest received date, exclusive (ISO-8601).",
    },
    "has_attachment": {
        "type": "boolean",
        "description": "Only emails with (or without) attachments.",
    },
    "has_keyword": {
        "type": "string",
        "description": "Only emails with this keyword (e.g. $flagged).",
    },
    "not_keyword": {
        "type": "string",
        "description": "Only emails without this keyword (e.g. $seen).",
    },
}

_RECIPIENT_PROP = {
    "type": "string",
    "format": "email",
    "description": "Comma-separated addresses (e.g. a@example.com, b@example.com).",
}

_SIGNATURE_PROPS = {
    "name": {"type": "string", "description": "Display name shown in the From header."},
    "reply_to": {
        **_RECIPIENT_PROP,
        "description": "Default Reply-To addresses, comma-separated.",
    },
    "bcc": {
        **_RECIPIENT_PROP,
        "description": "Addresses to Bcc on every message sent as this identity.",
    },
    "text_signature": {"type": "string", "description": "Plain-text signature."},
    "html_signature": {"type": "string", "description": "HTML signature."},
}

_CONTACT_FIELD_PROPS = {
    "full_name": {
        "type": "string",
        "description": "Full display name (e.g. Jane Doe).",
    },
    "given_name": {"type": "string", "description": "First name."},
    "surname": {"type": "string", "description": "Last name."},
    "emails": {
        "type": "array",
        "items": {"type": "string", "format": "email"},
        "description": "Email addresses. Replaces all existing addresses on update.",
    },
    "phones": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Phone numbers (e.g. +1 555 0100). Replaces all existing numbers on update.",
    },
    "organization": {"type": "string", "description": "Company or organization name."},
    "title": {"type": "string", "description": "Job title."},
    "notes": {"type": "string", "description": "Free-form notes about the contact."},
    "kind": {
        "type": "string",
        "enum": ["individual", "group", "org", "location", "device", "application"],
        "description": "What the card describes. Defaults to individual.",
    },
}


CAPABILITIES = [
    {
        "capability_id": "fastmail.list_mailboxes",
        "provider": "fastmail",
        "description": "List mailboxes (Mailbox/get)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional. Restrict to specific mailbox IDs from list_mailboxes.",
                },
            },
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.list_emails",
        "provider": "fastmail",
        "description": (
            "List emails via Email/query + Email/get (multiplexed with a "
            "back-reference). Filters AND together; pass `filter` for an "
            "explicit JMAP FilterCondition/Operator tree."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Restrict the search to a single mailbox (get IDs from list_mailboxes).",
                },
                "not_in_mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Exclude one mailbox.",
                },
                "from": {
                    "type": "string",
                    "description": "Substring match on From address.",
                },
                "to": {
                    "type": "string",
                    "description": "Substring match on To address.",
                },
                "subject": {"type": "string"},
                "text": {
                    "type": "string",
                    "description": "Full-text search across body and headers.",
                },
                "after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Earliest received date (ISO-8601, e.g. 2026-01-01T00:00:00Z).",
                },
                "before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Latest received date, exclusive (ISO-8601, e.g. 2027-01-01T00:00:00Z).",
                },
                "has_attachment": {"type": "boolean"},
                "has_keyword": {"type": "string"},
                "not_keyword": {"type": "string"},
                "filter": {
                    "type": "object",
                    "description": (
                        "Advanced: a custom JMAP filter tree. "
                        "Overrides the simple filters above. See Fastmail's JMAP docs."
                    ),
                },
                "sort": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Sort order. Defaults to newest first by received date.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "position": {"type": "integer", "minimum": 0, "default": 0},
                "calculate_total": {"type": "boolean", "default": False},
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional. Specific JMAP Email properties to return (defaults to a useful set).",
                },
            },
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.get_email",
        "provider": "fastmail",
        "description": "Fetch a single email with headers, bodies, and attachments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "email_id": {
                    "type": "string",
                    "description": "Email ID from a prior list_emails or search result.",
                },
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional. Specific JMAP Email properties to return (defaults to a useful set).",
                },
                "fetch_text_bodies": {"type": "boolean", "default": True},
                "fetch_html_bodies": {"type": "boolean", "default": True},
                "max_body_value_bytes": {"type": "integer", "minimum": 0},
            },
            "required": ["email_id"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.send_email",
        "provider": "fastmail",
        "description": (
            "Send an email. Composite call: creates the draft via Email/set "
            "then submits via EmailSubmission/set with onSuccessUpdateEmail "
            "moving it from drafts to sent."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "identity_id": {
                    "type": "string",
                    "description": "Identity to send as (from list_identities).",
                    "x-enum-from": "fastmail.list_identities",
                    "x-enum-value-path": "$.identities[*].id",
                    "x-enum-label-path": "$.identities[*].email",
                },
                "to": {
                    "type": "string",
                    "format": "email",
                    "description": "Recipient(s). Comma-delimited string or an array of {name, email} objects.",
                },
                "cc": {"type": "string", "format": "email"},
                "bcc": {
                    "type": "string",
                    "format": "email",
                    "description": "Blind-copied recipients. Same format as the `to` field.",
                },
                "reply_to": {"type": "string", "format": "email"},
                "from": {
                    "type": "string",
                    "format": "email",
                    "description": "Optional From override; usually let identity_id determine this.",
                },
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "content_type": {
                    "type": "string",
                    "enum": ["text/plain", "text/html"],
                    "default": "text/plain",
                },
                "in_reply_to": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Message-IDs being replied to.",
                },
                "references": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "sent_mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Override; default resolves the role=sent mailbox.",
                },
                "drafts_mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Override; default resolves the role=drafts mailbox.",
                },
                "envelope_from": {"type": "string", "format": "email"},
                "envelope_rcpt_to": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                },
                "send_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Optional. Schedule the send for this time (ISO-8601 with timezone).",
                },
                "attachments": _ATTACHMENTS_PROP,
            },
            "required": ["to", "subject", "body", "identity_id"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.move_email",
        "provider": "fastmail",
        "description": ("Replace an email's mailboxIds (Email/set update)."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "email_id": {
                    "type": "string",
                    "description": "Email ID from a prior list_emails or search result.",
                },
                "mailbox_ids": {
                    "type": "array",
                    "items": _MAILBOX_ID_PROP,
                    "description": "Target mailbox IDs. Setting this REPLACES the email's current mailbox membership.",
                },
            },
            "required": ["email_id", "mailbox_ids"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.trash_email",
        "provider": "fastmail",
        "description": ("Move an email to the Trash role mailbox."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "email_id": {
                    "type": "string",
                    "description": "Email ID from a prior list_emails or search result.",
                },
                "trash_mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Override; default resolves the role=trash mailbox.",
                },
            },
            "required": ["email_id"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.list_identities",
        "provider": "fastmail",
        "description": "List sender identities (Identity/get). Source for send_email.identity_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _ACCOUNT_ID_PROP},
        },
        "required_scopes": [JMAP_CORE, JMAP_SUBMISSION],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.list_changes",
        "provider": "fastmail",
        "description": "Incremental delta via Email/changes with sinceState.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "since_state": {
                    "type": "string",
                    "description": "State cursor from a prior list_emails or get_email response.",
                },
                "max_changes": {"type": "integer", "minimum": 1, "maximum": 500},
            },
            "required": ["since_state"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.search",
        "provider": "fastmail",
        "description": "Convenience over list_emails: Email/query with a text filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "text": {"type": "string", "description": "Full-text query."},
                "mailbox_id": {
                    **_MAILBOX_ID_PROP,
                    "description": "Restrict to one mailbox.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 50,
                },
                "position": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["text"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "fastmail.flag_email",
        "provider": "fastmail",
        "description": (
            "Set/clear JMAP keywords on an email ($flagged, $seen, $answered)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ACCOUNT_ID_PROP,
                "email_id": {
                    "type": "string",
                    "description": "Email ID from a prior list_emails or search result.",
                },
                "flagged": {"type": "boolean"},
                "seen": {"type": "boolean"},
                "answered": {"type": "boolean"},
            },
            "required": ["email_id"],
        },
        "required_scopes": _MAIL,
        "scope_options": _SCOPE_OPTIONS,
    },
]


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    scopes: list[str],
    required: list[str] | None = None,
    destructive: bool = False,
    account_scoped: bool = True,
) -> dict:
    if account_scoped:
        properties = {"account_id": _ACCOUNT_ID_PROP, **properties}
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "fastmail",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES += [
    _cap(
        "fastmail.get_session",
        "Show the JMAP session: accounts, enabled capabilities, and server limits.",
        {},
        [JMAP_CORE],
        account_scoped=False,
    ),
    _cap(
        "fastmail.upload_blob",
        "Upload a file (base64, up to 10 MB) and get a blob ID for attachments or import.",
        {
            "content_base64": {
                "type": "string",
                "description": "File content, base64 encoded.",
            },
            "content_type": {
                "type": "string",
                "description": "MIME type (e.g. application/pdf). Defaults to application/octet-stream.",
            },
        },
        [JMAP_CORE],
        required=["content_base64"],
        destructive=True,
    ),
    _cap(
        "fastmail.download_blob",
        "Download a blob (attachment, raw message) as base64.",
        {
            "blob_id": {
                "type": "string",
                "description": "Blob ID from an email's attachments, blob_id field, or upload_blob.",
            },
            "name": {
                "type": "string",
                "description": "File name to request. Defaults to blob.",
            },
            "content_type": {
                "type": "string",
                "description": "MIME type to serve the file as.",
            },
            "max_bytes": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10485760,
                "default": 5242880,
                "description": "Fail instead of returning a file larger than this many bytes.",
            },
        },
        [JMAP_CORE],
        required=["blob_id"],
    ),
    _cap(
        "fastmail.query_mailboxes",
        "Find mailboxes by name, role, parent, or subscription (Mailbox/query).",
        {
            "parent_id": {
                **_MAILBOX_ID_PROP,
                "description": "Only children of this mailbox.",
            },
            "top_level_only": {
                "type": "boolean",
                "description": "Only mailboxes with no parent.",
            },
            "name": {
                "type": "string",
                "description": "Substring match on mailbox name.",
            },
            "role": {
                "type": "string",
                "description": "Mailbox role (e.g. inbox, sent, archive).",
            },
            "has_any_role": {
                "type": "boolean",
                "description": "Only mailboxes with (or without) a role.",
            },
            "is_subscribed": {
                "type": "boolean",
                "description": "Only subscribed (or unsubscribed) mailboxes.",
            },
            "sort_as_tree": {
                "type": "boolean",
                "description": "Order parents before their children.",
            },
            "filter_as_tree": {
                "type": "boolean",
                "description": "Drop children whose parent does not match.",
            },
        },
        _MAIL,
    ),
    _cap(
        "fastmail.list_mailbox_changes",
        "List mailboxes created, updated, or deleted since a state (Mailbox/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior list_mailboxes response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        _MAIL,
        required=["since_state"],
    ),
    _cap(
        "fastmail.create_mailbox",
        "Create a mailbox (folder), at the top level or under a parent mailbox.",
        {
            "name": {"type": "string", "description": "Mailbox name (e.g. Receipts)."},
            "parent_id": {
                **_MAILBOX_ID_PROP,
                "description": "Parent mailbox. Omit for a top-level mailbox.",
            },
            "sort_order": {
                "type": "integer",
                "minimum": 0,
                "description": "Position among siblings (lower first).",
            },
            "is_subscribed": {
                "type": "boolean",
                "description": "Show the mailbox in mail clients.",
            },
        },
        _MAIL,
        required=["name"],
        destructive=True,
    ),
    _cap(
        "fastmail.update_mailbox",
        "Rename, move, reorder, or (un)subscribe a mailbox.",
        {
            "mailbox_id": {
                **_MAILBOX_ID_PROP,
                "description": "Mailbox to change (from list_mailboxes).",
            },
            "name": {"type": "string", "description": "New mailbox name."},
            "parent_id": {**_MAILBOX_ID_PROP, "description": "New parent mailbox."},
            "move_to_top_level": {
                "type": "boolean",
                "description": "Move the mailbox to the top level.",
            },
            "sort_order": {
                "type": "integer",
                "minimum": 0,
                "description": "Position among siblings (lower first).",
            },
            "is_subscribed": {
                "type": "boolean",
                "description": "Show the mailbox in mail clients.",
            },
        },
        _MAIL,
        required=["mailbox_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.get_thread",
        "Get a conversation thread and, by default, its emails.",
        {
            "thread_id": {
                "type": "string",
                "description": "Thread ID from an email's thread_id field.",
            },
            "include_emails": {
                "type": "boolean",
                "default": True,
                "description": "Also return summary data for each email in the thread.",
            },
        },
        _MAIL,
        required=["thread_id"],
    ),
    _cap(
        "fastmail.list_thread_changes",
        "List threads changed since a state (Thread/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior get_thread response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        _MAIL,
        required=["since_state"],
    ),
    _cap(
        "fastmail.list_email_query_changes",
        "Diff a saved email search since its query state (Email/queryChanges).",
        {
            "since_query_state": {
                "type": "string",
                "description": "query_state from a prior list_emails call with the same filters.",
            },
            **_EMAIL_FILTER_PROPS,
            "filter": {
                "type": "object",
                "description": "Advanced: a custom JMAP filter tree. Must match the original query.",
            },
            "sort": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Sort used in the original query. Defaults to newest first.",
            },
            "max_changes": _MAX_CHANGES_PROP,
            "up_to_id": {
                "type": "string",
                "description": "Stop once this email ID is reached in the results.",
            },
            "calculate_total": {
                "type": "boolean",
                "default": False,
                "description": "Also return the new total.",
            },
        },
        _MAIL,
        required=["since_query_state"],
    ),
    _cap(
        "fastmail.get_search_snippets",
        "Get highlighted subject and preview snippets for emails matching a search.",
        {
            "email_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Email IDs from a prior list_emails or search result.",
            },
            **_EMAIL_FILTER_PROPS,
            "filter": {
                "type": "object",
                "description": "Advanced: a custom JMAP filter tree.",
            },
        },
        _MAIL,
        required=["email_ids"],
    ),
    _cap(
        "fastmail.create_draft",
        "Save a draft email in the Drafts mailbox without sending it.",
        {
            "to": {**_RECIPIENT_PROP, "description": "Recipients, comma-separated."},
            "cc": {**_RECIPIENT_PROP, "description": "Cc recipients, comma-separated."},
            "bcc": {
                **_RECIPIENT_PROP,
                "description": "Bcc recipients, comma-separated.",
            },
            "reply_to": {
                **_RECIPIENT_PROP,
                "description": "Reply-To addresses, comma-separated.",
            },
            "from": {
                "type": "string",
                "format": "email",
                "description": "From address (one of your identities).",
            },
            "subject": {"type": "string", "description": "Subject line."},
            "body": {
                "type": "string",
                "description": "Message body, plain text or HTML per content_type.",
            },
            "content_type": {
                "type": "string",
                "enum": ["text/plain", "text/html"],
                "default": "text/plain",
                "description": "Format of body.",
            },
            "in_reply_to": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Message-IDs being replied to (from get_email message_id).",
            },
            "references": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Message-IDs of the thread (from get_email references).",
            },
            "attachments": _ATTACHMENTS_PROP,
            "drafts_mailbox_id": {
                **_MAILBOX_ID_PROP,
                "description": "Override; default resolves the role=drafts mailbox.",
            },
        },
        _MAIL,
        destructive=True,
    ),
    _cap(
        "fastmail.update_keywords",
        "Add or remove any keywords (tags such as $flagged or custom labels) on an email.",
        {
            "email_id": _EMAIL_ID_PROP,
            "add_keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords to set (e.g. $flagged, $seen, project-x).",
            },
            "remove_keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords to clear.",
            },
        },
        _MAIL,
        required=["email_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.update_email_mailboxes",
        "Add an email to, or remove it from, mailboxes without replacing the others.",
        {
            "email_id": _EMAIL_ID_PROP,
            "add_mailbox_ids": {
                "type": "array",
                "items": _MAILBOX_ID_PROP,
                "description": "Mailboxes to add the email to (from list_mailboxes).",
            },
            "remove_mailbox_ids": {
                "type": "array",
                "items": _MAILBOX_ID_PROP,
                "description": "Mailboxes to remove the email from (from list_mailboxes).",
            },
        },
        _MAIL,
        required=["email_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.delete_email",
        "Permanently delete an email. This cannot be undone.",
        {"email_id": _EMAIL_ID_PROP},
        _MAIL,
        required=["email_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.copy_email",
        "Copy an email from another account (e.g. a shared account) into this one.",
        {
            "from_account_id": {
                "type": "string",
                "description": "Source account ID (from get_session accounts).",
            },
            "email_id": {
                "type": "string",
                "description": "Email ID in the source account.",
            },
            "mailbox_ids": {
                "type": "array",
                "items": _MAILBOX_ID_PROP,
                "description": "Mailboxes in the target account to put the copy in.",
            },
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords to set on the copy (e.g. $seen).",
            },
            "destroy_original": {
                "type": "boolean",
                "default": False,
                "description": "Delete the source email after a successful copy (a move).",
            },
        },
        _MAIL,
        required=["from_account_id", "email_id", "mailbox_ids"],
        destructive=True,
    ),
    _cap(
        "fastmail.import_email",
        "Import a raw RFC 5322 message (uploaded with upload_blob) into mailboxes.",
        {
            "blob_id": {
                "type": "string",
                "description": "Blob ID of the .eml content from upload_blob.",
            },
            "mailbox_ids": {
                "type": "array",
                "items": _MAILBOX_ID_PROP,
                "description": "Mailboxes to file the imported email in.",
            },
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords to set (e.g. $seen).",
            },
            "received_at": {
                "type": "string",
                "format": "date-time",
                "description": "Received date to record (ISO-8601). Defaults to now.",
            },
        },
        _MAIL,
        required=["blob_id", "mailbox_ids"],
        destructive=True,
    ),
    _cap(
        "fastmail.parse_email",
        "Parse a message blob (e.g. an attached .eml) into email fields without importing it.",
        {
            "blob_id": {
                "type": "string",
                "description": "Blob ID from an attachment of type message/rfc822, or upload_blob.",
            },
            "properties": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional. Specific JMAP Email properties to return.",
            },
            "fetch_text_bodies": {
                "type": "boolean",
                "default": True,
                "description": "Include text body values.",
            },
            "fetch_html_bodies": {
                "type": "boolean",
                "default": True,
                "description": "Include HTML body values.",
            },
            "max_body_value_bytes": {
                "type": "integer",
                "minimum": 0,
                "description": "Truncate each body value to this many bytes.",
            },
        },
        _MAIL,
        required=["blob_id"],
    ),
    _cap(
        "fastmail.list_identity_changes",
        "List identities changed since a state (Identity/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior list_identities response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        [JMAP_CORE, JMAP_SUBMISSION],
        required=["since_state"],
    ),
    _cap(
        "fastmail.create_identity",
        "Create a sending identity for an address or alias you own.",
        {
            "email": {
                "type": "string",
                "format": "email",
                "description": "Address to send from. Must be an address or alias on your account.",
            },
            **_SIGNATURE_PROPS,
        },
        [JMAP_CORE, JMAP_SUBMISSION],
        required=["email"],
        destructive=True,
    ),
    _cap(
        "fastmail.update_identity",
        "Change an identity's name, Reply-To, Bcc, or signatures.",
        {"identity_id": _IDENTITY_ID_PROP, **_SIGNATURE_PROPS},
        [JMAP_CORE, JMAP_SUBMISSION],
        required=["identity_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.send_draft",
        "Send an existing draft and move it from Drafts to Sent.",
        {
            "email_id": {
                "type": "string",
                "description": "Draft email ID from create_draft or list_emails.",
            },
            "identity_id": {
                **_IDENTITY_ID_PROP,
                "description": "Identity to send as (from list_identities).",
            },
            "sent_mailbox_id": {
                **_MAILBOX_ID_PROP,
                "description": "Override; default resolves the role=sent mailbox.",
            },
            "drafts_mailbox_id": {
                **_MAILBOX_ID_PROP,
                "description": "Override; default resolves the role=drafts mailbox.",
            },
            "envelope_from": {
                "type": "string",
                "format": "email",
                "description": "SMTP MAIL FROM override.",
            },
            "envelope_rcpt_to": {
                "type": "array",
                "items": {"type": "string", "format": "email"},
                "description": "SMTP RCPT TO override. Defaults to the draft's To, Cc, and Bcc.",
            },
            "send_at": {
                "type": "string",
                "format": "date-time",
                "description": "Optional. Schedule the send for this time (ISO-8601 with timezone).",
            },
        },
        _SEND,
        required=["email_id", "identity_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.list_submissions",
        "List sent or scheduled submissions with delivery status (EmailSubmission/query).",
        {
            "identity_ids": {
                "type": "array",
                "items": _IDENTITY_ID_PROP,
                "description": "Only submissions sent as these identities.",
            },
            "email_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only submissions of these email IDs.",
            },
            "thread_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only submissions in these thread IDs.",
            },
            "undo_status": {
                "type": "string",
                "enum": ["pending", "final", "canceled"],
                "description": "Only submissions in this state (pending can still be canceled).",
            },
            "after": {
                "type": "string",
                "format": "date-time",
                "description": "Sent at or after (ISO-8601).",
            },
            "before": {
                "type": "string",
                "format": "date-time",
                "description": "Sent before (ISO-8601).",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "default": 50,
                "description": "Max results.",
            },
            "position": {
                "type": "integer",
                "minimum": 0,
                "default": 0,
                "description": "Offset for paging.",
            },
            "calculate_total": {
                "type": "boolean",
                "default": False,
                "description": "Also return the total count.",
            },
        },
        _SEND,
    ),
    _cap(
        "fastmail.get_submission",
        "Get one submission's envelope, send time, undo status, and delivery status.",
        {"submission_id": _SUBMISSION_ID_PROP},
        _SEND,
        required=["submission_id"],
    ),
    _cap(
        "fastmail.list_submission_changes",
        "List submissions changed since a state (EmailSubmission/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior list_submissions response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        _SEND,
        required=["since_state"],
    ),
    _cap(
        "fastmail.cancel_submission",
        "Cancel a pending (scheduled or undo-window) send.",
        {"submission_id": _SUBMISSION_ID_PROP},
        _SEND,
        required=["submission_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.delete_submission",
        "Delete a submission record. The sent email itself is kept.",
        {"submission_id": _SUBMISSION_ID_PROP},
        _SEND,
        required=["submission_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.get_vacation_response",
        "Get the vacation auto-reply settings.",
        {},
        _VACATION,
    ),
    _cap(
        "fastmail.update_vacation_response",
        "Turn the vacation auto-reply on or off and set its dates and message.",
        {
            "is_enabled": {
                "type": "boolean",
                "description": "Whether the auto-reply is on.",
            },
            "from_date": {
                "type": ["string", "null"],
                "format": "date-time",
                "description": "Start replying at this time (ISO-8601). Null replies immediately.",
            },
            "to_date": {
                "type": ["string", "null"],
                "format": "date-time",
                "description": "Stop replying at this time (ISO-8601). Null means no end.",
            },
            "subject": {
                "type": ["string", "null"],
                "description": "Subject of the auto-reply.",
            },
            "text_body": {
                "type": ["string", "null"],
                "description": "Plain-text auto-reply message.",
            },
            "html_body": {
                "type": ["string", "null"],
                "description": "HTML auto-reply message.",
            },
        },
        _VACATION,
        destructive=True,
    ),
    _cap(
        "fastmail.list_masked_emails",
        "List Masked Email addresses with their state, domain, and last message time.",
        {
            "ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional. Restrict to these Masked Email IDs.",
            },
            "state": {
                "type": "string",
                "enum": ["pending", "enabled", "disabled", "deleted"],
                "description": "Only addresses in this state.",
            },
        },
        _MASKED,
    ),
    _cap(
        "fastmail.create_masked_email",
        "Generate a new Masked Email address that forwards to this account.",
        {
            "for_domain": {
                "type": "string",
                "description": "Site the address is for, as an origin (e.g. https://example.com).",
            },
            "description": {
                "type": "string",
                "description": "Short note shown next to the address.",
            },
            "url": {
                "type": "string",
                "description": "Optional link back to where the address is used.",
            },
            "email_prefix": {
                "type": "string",
                "pattern": "^[a-z0-9_]{1,64}$",
                "description": "Start of the address (lowercase letters, digits, underscores).",
            },
            "state": {
                "type": "string",
                "enum": ["pending", "enabled", "disabled"],
                "default": "enabled",
                "description": "Initial state. Pending addresses are removed after 24h without mail.",
            },
        },
        _MASKED,
        destructive=True,
    ),
    _cap(
        "fastmail.update_masked_email",
        "Enable, disable, delete, or relabel a Masked Email address.",
        {
            "masked_email_id": _MASKED_EMAIL_ID_PROP,
            "state": {
                "type": "string",
                "enum": ["enabled", "disabled", "deleted"],
                "description": "Disabled sends incoming mail to Trash. Deleted bounces it.",
            },
            "for_domain": {
                "type": "string",
                "description": "Site origin (e.g. https://example.com).",
            },
            "description": {
                "type": "string",
                "description": "Short note shown next to the address.",
            },
            "url": {
                "type": "string",
                "description": "Link back to where the address is used.",
            },
        },
        _MASKED,
        required=["masked_email_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.list_address_books",
        "List contact address books (AddressBook/get).",
        {},
        _CONTACTS,
    ),
    _cap(
        "fastmail.create_address_book",
        "Create an empty address book to hold contact cards.",
        {
            "name": {"type": "string", "description": "Address book name (e.g. Work)."},
            "description": {"type": "string", "description": "Optional description."},
            "sort_order": {
                "type": "integer",
                "minimum": 0,
                "description": "Display position (lower first).",
            },
            "is_subscribed": {
                "type": "boolean",
                "description": "Show the address book in clients.",
            },
        },
        _CONTACTS,
        required=["name"],
        destructive=True,
    ),
    _cap(
        "fastmail.update_address_book",
        "Rename, describe, reorder, or make an address book the default.",
        {
            "address_book_id": _ADDRESS_BOOK_ID_PROP,
            "name": {"type": "string", "description": "New name."},
            "description": {"type": "string", "description": "New description."},
            "sort_order": {
                "type": "integer",
                "minimum": 0,
                "description": "Display position (lower first).",
            },
            "is_subscribed": {
                "type": "boolean",
                "description": "Show the address book in clients.",
            },
            "make_default": {
                "type": "boolean",
                "description": "Make this the default address book.",
            },
        },
        _CONTACTS,
        required=["address_book_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.list_contacts",
        "Search contacts (ContactCard/query + get). Filters AND together.",
        {
            "address_book_id": {
                **_ADDRESS_BOOK_ID_PROP,
                "description": "Only contacts in this address book.",
            },
            "text": {"type": "string", "description": "Match anywhere in the contact."},
            "name": {"type": "string", "description": "Match on name."},
            "email": {"type": "string", "description": "Match on email address."},
            "phone": {"type": "string", "description": "Match on phone number."},
            "organization": {
                "type": "string",
                "description": "Match on organization name.",
            },
            "uid": {"type": "string", "description": "Exact contact UID."},
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "default": 50,
                "description": "Max results.",
            },
            "position": {
                "type": "integer",
                "minimum": 0,
                "default": 0,
                "description": "Offset for paging.",
            },
            "calculate_total": {
                "type": "boolean",
                "default": False,
                "description": "Also return the total count.",
            },
        },
        _CONTACTS,
    ),
    _cap(
        "fastmail.get_contact",
        "Get a contact card's names, emails, phones, organization, and notes.",
        {"contact_id": _CONTACT_ID_PROP},
        _CONTACTS,
        required=["contact_id"],
    ),
    _cap(
        "fastmail.list_contact_changes",
        "List contacts changed since a state (ContactCard/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior list_contacts or get_contact response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        _CONTACTS,
        required=["since_state"],
    ),
    _cap(
        "fastmail.create_contact",
        "Create a contact in one or more address books.",
        {
            "address_book_ids": {
                "type": "array",
                "items": _ADDRESS_BOOK_ID_PROP,
                "description": "Address books to add the contact to (from list_address_books).",
            },
            **_CONTACT_FIELD_PROPS,
        },
        _CONTACTS,
        required=["address_book_ids"],
        destructive=True,
    ),
    _cap(
        "fastmail.update_contact",
        "Update a contact. Each field given replaces that part of the card.",
        {
            "contact_id": _CONTACT_ID_PROP,
            "address_book_ids": {
                "type": "array",
                "items": _ADDRESS_BOOK_ID_PROP,
                "description": "Replace the address books the contact belongs to.",
            },
            **_CONTACT_FIELD_PROPS,
        },
        _CONTACTS,
        required=["contact_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.delete_contact",
        "Permanently remove a contact card from all address books.",
        {"contact_id": _CONTACT_ID_PROP},
        _CONTACTS,
        required=["contact_id"],
        destructive=True,
    ),
    _cap(
        "fastmail.copy_blob",
        "Copy blobs from another account (e.g. a shared account) into this one (Blob/copy).",
        {
            "from_account_id": {
                "type": "string",
                "description": "Source account ID (from get_session accounts).",
            },
            "blob_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "Blob IDs in the source account, from an email or upload_blob.",
            },
        },
        [JMAP_CORE],
        required=["from_account_id", "blob_ids"],
        destructive=True,
    ),
    _cap(
        "fastmail.list_address_book_changes",
        "List address books changed since a state (AddressBook/changes).",
        {
            "since_state": {
                **_SINCE_STATE_PROP,
                "description": "State from a prior list_address_books response.",
            },
            "max_changes": _MAX_CHANGES_PROP,
        },
        _CONTACTS,
        required=["since_state"],
    ),
    _cap(
        "fastmail.copy_contact",
        "Copy a contact from another account (e.g. a shared account) into this one.",
        {
            "from_account_id": {
                "type": "string",
                "description": "Source account ID (from get_session accounts).",
            },
            "contact_id": {
                "type": "string",
                "description": "Contact ID in the source account, from list_contacts.",
            },
            "address_book_ids": {
                "type": "array",
                "items": _ADDRESS_BOOK_ID_PROP,
                "description": "Address books in this account to put the copy in (from list_address_books).",
            },
            "destroy_original": {
                "type": "boolean",
                "default": False,
                "description": "Delete the source contact after a successful copy (a move).",
            },
        },
        _CONTACTS,
        required=["from_account_id", "contact_id", "address_book_ids"],
        destructive=True,
    ),
]
