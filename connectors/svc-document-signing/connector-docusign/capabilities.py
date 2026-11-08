"""DocuSign eSignature capability declarations."""


def _account_id_prop():
    return {
        "type": "string",
        "description": (
            "DocuSign API account ID (a.k.a. api_account_id). Available from the OAuth "
            "userinfo response."
        ),
    }


def _envelope_id_prop():
    return {
        "type": "string",
        "description": (
            "DocuSign envelope ID from a prior list_envelopes or create_envelope result."
        ),
        "x-enum-from": "docusign.list_envelopes",
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": "$.envelopes[*].envelope_id",
        "x-enum-label-path": "$.envelopes[*].email_subject",
        "x-enum-depends-on": ["account_id"],
    }


def _template_id_prop():
    return {
        "type": "string",
        "description": "DocuSign template ID",
        "x-enum-from": "docusign.list_templates",
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": "$.templates[*].template_id",
        "x-enum-label-path": "$.templates[*].name",
        "x-enum-depends-on": ["account_id"],
    }


def _recipient_id_prop():
    return {
        "type": "string",
        "description": "DocuSign recipient ID (within an envelope)",
        "x-enum-from": "docusign.list_recipients",
        "x-enum-from-args": {
            "account_id": "$param:account_id",
            "envelope_id": "$param:envelope_id",
        },
        "x-enum-value-path": "$.signers[*].recipient_id",
        "x-enum-label-path": "$.signers[*].name",
        "x-enum-depends-on": ["account_id", "envelope_id"],
    }


def _folder_id_prop():
    return {
        "type": "string",
        "description": "DocuSign folder ID",
        "x-enum-from": "docusign.list_folders",
        "x-enum-from-args": {"account_id": "$param:account_id"},
        "x-enum-value-path": "$.folders[*].folder_id",
        "x-enum-label-path": "$.folders[*].name",
        "x-enum-depends-on": ["account_id"],
    }


SCOPE_SIGNATURE = "signature"
SCOPE_IMPERSONATION = "impersonation"

ENVELOPE_STATUS_VALUES = [
    "created",
    "sent",
    "delivered",
    "signed",
    "completed",
    "declined",
    "voided",
    "any",
]


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_SIGNATURE,
        "label": "Read and manage envelopes, recipients, templates, and folders",
        "capabilities": [
            "docusign.list_envelopes",
            "docusign.get_envelope",
            "docusign.create_envelope",
            "docusign.send_envelope",
            "docusign.void_envelope",
            "docusign.resend_envelope",
            "docusign.list_recipients",
            "docusign.update_recipients",
            "docusign.delete_recipient",
            "docusign.get_recipient_tabs",
            "docusign.get_signing_url",
            "docusign.list_templates",
            "docusign.get_template",
            "docusign.download_document",
            "docusign.list_documents",
            "docusign.get_envelope_status",
            "docusign.list_envelope_audit_events",
            "docusign.list_folders",
            "docusign.list_folder_envelopes",
            "docusign.search_envelopes",
        ],
        "default": True,
    },
]


CAPABILITIES = [
    {
        "capability_id": "docusign.list_envelopes",
        "provider": "docusign",
        "description": "List envelopes for an account, optionally filtered by status and date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ENVELOPE_STATUS_VALUES,
                    "description": "Filter by envelope status. Use 'any' to match all.",
                },
                "from_date": {
                    "type": "string",
                    "description": "ISO 8601 datetime. Lower bound on lastModified.",
                },
                "to_date": {
                    "type": "string",
                    "description": "ISO 8601 datetime. Upper bound on lastModified.",
                },
                "folder_ids": {
                    "type": "string",
                    "description": "Comma-separated folder IDs to filter by",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_position": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset for pagination",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "docusign.get_envelope",
        "provider": "docusign",
        "description": "Get detailed information about a specific envelope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.create_envelope",
        "provider": "docusign",
        "description": (
            "Create an envelope from a template (preferred) or from inline "
            "documents and recipients. Defaults to status='created' (draft); "
            "set status='sent' to send immediately."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "template_id": _template_id_prop(),
                "template_roles": {
                    "type": "array",
                    "description": (
                        "Role assignments when creating from a template. Each "
                        "item: {roleName, name, email, ...}. Required when "
                        "template_id is set."
                    ),
                    "items": {"type": "object"},
                },
                "documents": {
                    "type": "array",
                    "description": (
                        "Inline documents (alternative to template_id). Each "
                        "item: {documentId, name, fileExtension, documentBase64}."
                    ),
                    "items": {"type": "object"},
                },
                "recipients": {
                    "type": "object",
                    "description": (
                        "Recipient definitions when not using a template. "
                        "Shape: {signers: [...], carbonCopies: [...]}."
                    ),
                },
                "email_subject": {
                    "type": "string",
                    "description": "Email subject line sent to recipients",
                    "default": "Please sign",
                },
                "email_blurb": {
                    "type": "string",
                    "description": "Email body sent to recipients",
                },
                "status": {
                    "type": "string",
                    "enum": ["created", "sent"],
                    "default": "created",
                    "description": (
                        "'created' = draft. 'sent' = send immediately. "
                        "status='sent' triggers an outbound signing request."
                    ),
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.send_envelope",
        "provider": "docusign",
        "description": "Transition a draft envelope from 'created' to 'sent'; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.void_envelope",
        "provider": "docusign",
        "description": "Void an in-flight envelope; destructive and irreversible",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "voided_reason": {
                    "type": "string",
                    "description": "Required explanation surfaced to signers",
                },
            },
            "required": ["account_id", "envelope_id", "voided_reason"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.resend_envelope",
        "provider": "docusign",
        "description": (
            "Re-send the signing notification email to outstanding recipients; "
            "destructive (visible side effect — recipients receive a new email)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.list_recipients",
        "provider": "docusign",
        "description": "List recipients (signers, CC, certified deliveries) for an envelope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "include_tabs": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include per-recipient tab (field) definitions",
                },
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.update_recipients",
        "provider": "docusign",
        "description": "Add or correct recipients on an in-flight envelope; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "signers": {
                    "type": "array",
                    "description": "Signer entries to add or update",
                    "items": {"type": "object"},
                },
                "carbon_copies": {
                    "type": "array",
                    "description": "Carbon-copy recipient entries to add or update",
                    "items": {"type": "object"},
                },
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.delete_recipient",
        "provider": "docusign",
        "description": "Remove a recipient who hasn't yet signed; destructive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "recipient_id": _recipient_id_prop(),
            },
            "required": ["account_id", "envelope_id", "recipient_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
        "destructive": True,
    },
    {
        "capability_id": "docusign.get_recipient_tabs",
        "provider": "docusign",
        "description": "Fetch a recipient's tab (field) definitions and current values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "recipient_id": _recipient_id_prop(),
            },
            "required": ["account_id", "envelope_id", "recipient_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.get_signing_url",
        "provider": "docusign",
        "description": "Generate a one-time embedded-signing URL for a recipient",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "recipient_id": _recipient_id_prop(),
                "return_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "URL DocuSign redirects to after signing completes",
                },
                "authentication_method": {
                    "type": "string",
                    "default": "none",
                    "description": "Auth method DocuSign records on the audit trail",
                },
                "user_name": {"type": "string"},
                "email": {"type": "string"},
                "client_user_id": {
                    "type": "string",
                    "description": "Required for embedded signing; must match the recipient's clientUserId",
                },
            },
            "required": ["account_id", "envelope_id", "recipient_id", "return_url"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.list_templates",
        "provider": "docusign",
        "description": "List templates the authenticated user has access to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "search_text": {
                    "type": "string",
                    "description": "Filter templates by name substring",
                },
                "folder_ids": {
                    "type": "string",
                    "description": "Comma-separated folder IDs",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_position": {
                    "type": "integer",
                    "minimum": 0,
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.get_template",
        "provider": "docusign",
        "description": "Get detailed information about a specific template, including its documents",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "template_id": _template_id_prop(),
            },
            "required": ["account_id", "template_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.download_document",
        "provider": "docusign",
        "description": (
            "Download a signed document as a base64-encoded PDF. Use "
            "document_id='combined' (the default) for the full envelope "
            "including certificate of completion."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
                "document_id": {
                    "type": "string",
                    "default": "combined",
                    "description": (
                        "Document ID, or one of: 'combined' (all documents + "
                        "certificate), 'certificate', 'portfolio', 'archive'."
                    ),
                },
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.list_documents",
        "provider": "docusign",
        "description": "Enumerate individual document IDs inside an envelope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.get_envelope_status",
        "provider": "docusign",
        "description": "Get just the status and timestamps for an envelope (lightweight poll)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.list_envelope_audit_events",
        "provider": "docusign",
        "description": "Per-envelope event log",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "envelope_id": _envelope_id_prop(),
            },
            "required": ["account_id", "envelope_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.list_folders",
        "provider": "docusign",
        "description": "List the user's envelope folders",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_prop()},
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.list_folder_envelopes",
        "provider": "docusign",
        "description": "List envelopes inside a specific folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "folder_id": _folder_id_prop(),
            },
            "required": ["account_id", "folder_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
    {
        "capability_id": "docusign.search_envelopes",
        "provider": "docusign",
        "description": "Search envelopes by text, recipient email, and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "search_text": {"type": "string"},
                "email": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ENVELOPE_STATUS_VALUES,
                },
                "from_date": {"type": "string"},
                "to_date": {"type": "string"},
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_position": {"type": "integer", "minimum": 0},
            },
            "required": ["account_id"],
        },
        "required_scopes": [SCOPE_SIGNATURE],
    },
]


def _enum_prop(description: str, source: str, value: str, label: str, deps: list):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-from-args": {d: f"$param:{d}" for d in deps},
        "x-enum-value-path": value,
        "x-enum-label-path": label,
        "x-enum-depends-on": deps,
    }


def _document_id_prop():
    return _enum_prop(
        "Document ID from list_documents for this envelope.",
        "docusign.list_documents",
        "$.documents[*].document_id",
        "$.documents[*].name",
        ["account_id", "envelope_id"],
    )


def _template_document_id_prop():
    return _enum_prop(
        "Document ID from list_template_documents for this template.",
        "docusign.list_template_documents",
        "$.documents[*].document_id",
        "$.documents[*].name",
        ["account_id", "template_id"],
    )


def _template_recipient_id_prop():
    return _enum_prop(
        "Recipient ID from list_template_recipients for this template.",
        "docusign.list_template_recipients",
        "$.signers[*].recipient_id",
        "$.signers[*].role_name",
        ["account_id", "template_id"],
    )


def _attachment_id_prop():
    return _enum_prop(
        "Attachment ID from list_envelope_attachments.",
        "docusign.list_envelope_attachments",
        "$.attachments[*].attachment_id",
        "$.attachments[*].name",
        ["account_id", "envelope_id"],
    )


def _user_id_prop():
    return _enum_prop(
        "User ID from list_users.",
        "docusign.list_users",
        "$.users[*].user_id",
        "$.users[*].user_name",
        ["account_id"],
    )


def _group_id_prop():
    return _enum_prop(
        "Group ID from list_groups.",
        "docusign.list_groups",
        "$.groups[*].group_id",
        "$.groups[*].group_name",
        ["account_id"],
    )


def _brand_id_prop():
    return _enum_prop(
        "Brand ID from list_brands.",
        "docusign.list_brands",
        "$.brands[*].brand_id",
        "$.brands[*].brand_name",
        ["account_id"],
    )


def _custom_tab_id_prop():
    return _enum_prop(
        "Custom tab ID from list_custom_tabs.",
        "docusign.list_custom_tabs",
        "$.custom_tabs[*].custom_tab_id",
        "$.custom_tabs[*].name",
        ["account_id"],
    )


def _signing_group_id_prop():
    return _enum_prop(
        "Signing group ID from list_signing_groups.",
        "docusign.list_signing_groups",
        "$.signing_groups[*].signing_group_id",
        "$.signing_groups[*].group_name",
        ["account_id"],
    )


def _powerform_id_prop():
    return _enum_prop(
        "PowerForm ID from list_powerforms.",
        "docusign.list_powerforms",
        "$.powerforms[*].powerform_id",
        "$.powerforms[*].name",
        ["account_id"],
    )


def _bulk_send_list_id_prop():
    return _enum_prop(
        "Bulk send list ID from list_bulk_send_lists.",
        "docusign.list_bulk_send_lists",
        "$.bulk_send_lists[*].bulk_send_list_id",
        "$.bulk_send_lists[*].name",
        ["account_id"],
    )


def _bulk_send_batch_id_prop():
    return _enum_prop(
        "Bulk send batch ID from list_bulk_send_batches or send_bulk_send_list.",
        "docusign.list_bulk_send_batches",
        "$.batches[*].batch_id",
        "$.batches[*].batch_name",
        ["account_id"],
    )


def _invoice_id_prop():
    return _enum_prop(
        "Invoice ID from list_billing_invoices.",
        "docusign.list_billing_invoices",
        "$.invoices[*].invoiceId",
        "$.invoices[*].invoiceNumber",
        ["account_id"],
    )


def _payment_id_prop():
    return _enum_prop(
        "Payment ID from list_billing_payments.",
        "docusign.list_billing_payments",
        "$.payments[*].paymentId",
        "$.payments[*].paymentNumber",
        ["account_id"],
    )


def _string(description: str, **extra):
    return {"type": "string", "description": description, **extra}


def _integer(description: str, **extra):
    return {"type": "integer", "description": description, **extra}


def _boolean(description: str, **extra):
    return {"type": "boolean", "description": description, **extra}


def _objects(description: str):
    return {"type": "array", "description": description, "items": {"type": "object"}}


def _id_list(description: str, item=None):
    return {
        "type": "array",
        "description": description,
        "minItems": 1,
        "items": item or {"type": "string"},
    }


def _count_prop():
    return _integer(
        "Maximum results to return, 1 to 100.", minimum=1, maximum=100, default=25
    )


def _start_position_prop():
    return _integer("Zero-based offset for pagination.", minimum=0)


def _page_number_prop():
    return _integer("Page number from list_document_pages, starting at 1.", minimum=1)


def _return_url_prop():
    return _string(
        "URL DocuSign redirects the browser to when the view closes.", format="uri"
    )


def _tabs_prop():
    return {
        "type": "object",
        "description": 'Tabs keyed by type, such as {"textTabs": [...]}, per DocuSign docs.',
    }


def _lock_token_prop():
    return _string("Lock token returned by create_envelope_lock or get_envelope_lock.")


def _template_lock_token_prop():
    return _string("Lock token returned by create_template_lock or get_template_lock.")


def _cap(
    capability_id, description, properties, required, destructive=False, account=True
):
    if account:
        properties = {"account_id": _account_id_prop(), **properties}
        required = ["account_id", *required]
    cap = {
        "capability_id": capability_id,
        "provider": "docusign",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": list(required),
        },
        "required_scopes": [SCOPE_SIGNATURE],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _env(**props):
    return {"envelope_id": _envelope_id_prop(), **props}


def _env_recipient(**props):
    return _env(recipient_id=_recipient_id_prop(), **props)


def _env_document(**props):
    return _env(document_id=_document_id_prop(), **props)


def _tpl(**props):
    return {"template_id": _template_id_prop(), **props}


def _tpl_recipient(**props):
    return _tpl(recipient_id=_template_recipient_id_prop(), **props)


def _tpl_document(**props):
    return _tpl(document_id=_template_document_id_prop(), **props)


_BILLING_DATE_PROPS = {
    "from_date": _string("ISO 8601 date. Only entries on or after this date."),
    "to_date": _string("ISO 8601 date. Only entries on or before this date."),
}

_RECIPIENT_LIST_PROPS = {
    "signers": _objects(
        "Signer recipients, each with recipientId, name, email, routingOrder."
    ),
    "carbon_copies": _objects(
        "Carbon copy recipients who receive a copy when complete."
    ),
    "certified_deliveries": _objects(
        "Certified delivery recipients who must view the documents."
    ),
    "agents": _objects("Agent recipients who choose the next recipient."),
    "editors": _objects(
        "Editor recipients who can change the envelope before signing."
    ),
    "intermediaries": _objects(
        "Intermediary recipients who can change later recipients."
    ),
    "in_person_signers": _objects("In person signers hosted by a DocuSign user."),
    "witnesses": _objects("Witness recipients who sign on behalf of a signer."),
}

_CUSTOM_FIELD_PROPS = {
    "text_custom_fields": _objects(
        "Text custom fields, each with name, value, and optional fieldId."
    ),
    "list_custom_fields": _objects(
        "List custom fields, each with name, value, listItems, and fieldId."
    ),
}

_NOTIFICATION_PROPS = {
    "use_account_defaults": _boolean(
        "Use the account default reminder and expiration settings."
    ),
    "reminder_enabled": _boolean(
        "Send reminder emails to recipients who have not signed."
    ),
    "reminder_delay": _integer(
        "Days after sending before the first reminder.", minimum=0
    ),
    "reminder_frequency": _integer("Days between reminder emails.", minimum=0),
    "expire_enabled": _boolean("Expire the envelope after a number of days."),
    "expire_after": _integer(
        "Days after sending before the envelope expires.", minimum=1
    ),
    "expire_warn": _integer("Days before expiry to warn recipients.", minimum=0),
}

_DOCUMENT_FIELD_PROPS = {
    "document_fields": {
        "type": "array",
        "description": "Name and value pairs stored on the document.",
        "minItems": 1,
        "items": {
            "type": "object",
            "properties": {
                "name": _string("Field name."),
                "value": _string("Field value."),
            },
            "required": ["name"],
        },
    },
}

_VISIBILITY_PROPS = {
    "document_visibility": {
        "type": "array",
        "description": "Per document visibility settings for this recipient.",
        "minItems": 1,
        "items": {
            "type": "object",
            "properties": {
                "document_id": _string("Document ID from list_documents."),
                "visible": _boolean("Whether the recipient can see the document."),
                "rights": _string(
                    "Recipient rights on the document.", enum=["editable", "read_only"]
                ),
            },
            "required": ["document_id"],
        },
    },
}

_PAGE_IMAGE_PROPS = {
    "dpi": _integer(
        "Image resolution in dots per inch, 1 to 310.", minimum=1, maximum=310
    ),
    "max_height": _integer("Maximum image height in pixels.", minimum=1),
    "max_width": _integer("Maximum image width in pixels.", minimum=1),
}

_LOCK_CREATE_PROPS = {
    "lock_duration_in_seconds": _integer(
        "How long the lock lasts, in seconds. Defaults to 300.", minimum=1, maximum=1800
    ),
    "locked_by_app": _string("Friendly app name shown to users who hit the lock."),
}

_TEMPLATE_FIELD_PROPS = {
    "name": _string("Template name."),
    "description": _string("Template description."),
    "email_subject": _string("Default email subject for envelopes from this template."),
    "email_blurb": _string("Default email body for envelopes from this template."),
    "documents": _objects(
        "Documents, each with documentId, name, fileExtension, documentBase64."
    ),
    "recipients": {
        "type": "object",
        "description": 'Recipient roles keyed by type, such as {"signers": [...]}.',
    },
    "shared": _boolean("Share the template with all account users."),
    "folder_id": _string("Template folder ID to store the template in."),
}

_BULK_LIST_PROPS = {
    "name": _string("Name of the bulk send list."),
    "bulk_copies": _objects(
        "One entry per envelope copy, each with recipients and customFields."
    ),
}

SEARCH_FOLDER_IDS = [
    "drafts",
    "awaiting_my_signature",
    "completed",
    "out_for_signature",
]


def _workflow_step_id_prop(parent: str):
    return _enum_prop(
        f"Workflow step ID from get_{parent}_workflow.",
        f"docusign.get_{parent}_workflow",
        "$.workflow.workflowSteps[*].workflowStepId",
        "$.workflow.workflowSteps[*].action",
        ["account_id", f"{parent}_id"],
    )


def _workflow_rules_prop():
    return _objects("Rules, each with delay (d.hh:mm:ss) or resumeDate (ISO 8601).")


def _workflow_caps(parent: str, scoped) -> list:
    noun = parent
    a_noun = f"an {noun}" if noun == "envelope" else f"a {noun}"
    pid = f"{parent}_id"
    step = {"workflow_step_id": _workflow_step_id_prop(parent)}
    step_fields = {
        "action": _string("Step action, such as pause_before."),
        "trigger_on_item": _string("What triggers the step, such as routing_order."),
        "item_id": _string("Routing order number the step applies to."),
        "status": _string("Step status, such as pending or in_progress."),
        "delayed_routing": {
            "type": "object",
            "description": "Delayed routing rules for the step, with rules and status.",
        },
        "recipient_routing": {
            "type": "object",
            "description": "Conditional recipient routing rules for the step.",
        },
    }
    delay_fields = {
        "rules": _workflow_rules_prop(),
        "resume_date": _string("ISO 8601 date and time to route the envelope."),
        "status": _string("Delay status, such as pending or completed."),
    }
    return [
        _cap(
            f"docusign.get_{parent}_workflow",
            f"Get the {noun}'s workflow steps, schedule and status",
            scoped(),
            [pid],
        ),
        _cap(
            f"docusign.update_{parent}_workflow",
            f"Replace the {noun}'s workflow steps or scheduled sending",
            scoped(
                workflow_steps=_objects(
                    "Workflow steps, each with action, triggerOnItem, itemId."
                ),
                workflow_status=_string(
                    "Workflow status, such as in_progress or paused."
                ),
                current_workflow_step_id=_string(
                    "Workflow step ID to make current, from the workflow steps."
                ),
                scheduled_sending={
                    "type": "object",
                    "description": "Scheduled sending settings, with rules and status.",
                },
                resume_date=_string("ISO 8601 date and time to resume the workflow."),
            ),
            [pid],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{parent}_workflow",
            f"Delete the {noun}'s workflow, including schedules and pauses",
            scoped(),
            [pid],
            destructive=True,
        ),
        _cap(
            f"docusign.get_{parent}_scheduled_sending",
            f"Get when the {noun} is scheduled to be sent",
            scoped(),
            [pid],
        ),
        _cap(
            f"docusign.update_{parent}_scheduled_sending",
            f"Schedule or reschedule when the {noun} is sent",
            scoped(
                rules=_workflow_rules_prop(),
                resume_date=_string("ISO 8601 date and time to send the envelope."),
                status=_string("Schedule status, such as pending or started."),
                bulk_list_id=_bulk_send_list_id_prop()
                | {"description": "Bulk send list ID from list_bulk_send_lists."},
            ),
            [pid],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{parent}_scheduled_sending",
            f"Cancel the scheduled send for the {noun}",
            scoped(),
            [pid],
            destructive=True,
        ),
        _cap(
            f"docusign.create_{parent}_workflow_step",
            f"Add a workflow step, such as a pause, to the {noun}",
            scoped(**step_fields),
            [pid],
            destructive=True,
        ),
        _cap(
            f"docusign.get_{parent}_workflow_step",
            f"Get one workflow step on the {noun}",
            scoped(**step),
            [pid, "workflow_step_id"],
        ),
        _cap(
            f"docusign.update_{parent}_workflow_step",
            f"Change one workflow step on the {noun}",
            scoped(**step, **step_fields),
            [pid, "workflow_step_id"],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{parent}_workflow_step",
            f"Delete one workflow step from the {noun}",
            scoped(**step),
            [pid, "workflow_step_id"],
            destructive=True,
        ),
        _cap(
            f"docusign.get_{parent}_delayed_routing",
            f"Get the delayed routing rules on {a_noun} workflow step",
            scoped(**step),
            [pid, "workflow_step_id"],
        ),
        _cap(
            f"docusign.update_{parent}_delayed_routing",
            f"Set how long {a_noun} waits before routing to the next recipients",
            scoped(**step, **delay_fields),
            [pid, "workflow_step_id"],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{parent}_delayed_routing",
            f"Remove the delayed routing rules from {a_noun} workflow step",
            scoped(**step),
            [pid, "workflow_step_id"],
            destructive=True,
        ),
    ]


def _share_id_prop():
    return _enum_prop(
        "Share ID from list_envelope_shares.",
        "docusign.list_envelope_shares",
        "$.shares[*].share_id",
        "$.shares[*].agent_email",
        ["account_id", "envelope_id"],
    )


def _transfer_rule_id_prop():
    return _enum_prop(
        "Transfer rule ID from list_envelope_transfer_rules.",
        "docusign.list_envelope_transfer_rules",
        "$.envelope_transfer_rules[*].envelopeTransferRuleId",
        "$.envelope_transfer_rules[*].eventType",
        ["account_id"],
    )


_SHARE_ITEMS = {
    "type": "array",
    "description": "Users to share with, each identified by user_id or email.",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "user_id": _string("User ID from list_users."),
            "email": _string("Email address of the user to share with."),
            "name": _string("Name of the user to share with."),
            "permission": _string("Permission to grant, such as view or edit."),
            "custom_message": _string("Message included in the share notification."),
        },
    },
}

_VISIBILITY_LIST_PROPS = {
    "document_visibility": {
        "type": "array",
        "description": "Per recipient and document visibility settings.",
        "minItems": 1,
        "items": {
            "type": "object",
            "properties": {
                "recipient_id": _string("Recipient ID from the recipient list."),
                "document_id": _string("Document ID from the document list."),
                "visible": _boolean("Whether the recipient can see the document."),
                "rights": _string(
                    "Recipient rights on the document.", enum=["editable", "read_only"]
                ),
            },
            "required": ["recipient_id", "document_id"],
        },
    },
}

_TRANSFER_RULE_PROPS = {
    "event_type": _string(
        "Event that triggers the transfer, such as user_deactivated."
    ),
    "to_user_id": _user_id_prop()
    | {"description": "User ID from list_users who receives the envelopes."},
    "to_folder_id": _string("Folder ID from list_folders to move envelopes into."),
    "carbon_copy_original_owner": _boolean("Keep the original owner as a CC."),
    "enabled": _boolean("Whether the rule is active."),
}

_HTML_PREVIEW_PROPS = {
    "source": _string("Source to convert: document, or a JSON HTML definition string."),
    "display_anchors": _objects(
        "Display anchors, each with startAnchor, endAnchor and displaySettings."
    ),
    "display_anchor_prefix": _string("Prefix that marks display anchor text."),
    "display_order": _integer("Order of the document in the signing view.", minimum=1),
    "display_page_number": _integer("Page shown first in the signing view.", minimum=1),
    "header_label": _string("Header label shown above the document."),
    "max_screen_width": _integer("Widest screen, in pixels, to render for.", minimum=1),
    "remove_empty_tags": _string("Comma-separated HTML tags to drop when empty."),
    "show_mobile_optimized_toggle": _boolean(
        "Show the toggle between responsive and original view."
    ),
}

_IMAGE_UPLOAD_PROPS = {
    "image_base64": _string("Base64-encoded image bytes, under a few megabytes."),
    "content_type": _string(
        "Image media type. Defaults to image/png.",
        enum=["image/png", "image/gif", "image/jpeg", "image/bmp"],
    ),
}


def _signature_id_prop(owner: str):
    deps = ["account_id", "user_id"] if owner == "user" else ["account_id"]
    return _enum_prop(
        f"Signature ID from list_{owner}_signatures.",
        f"docusign.list_{owner}_signatures",
        "$.signatures[*].signatureId",
        "$.signatures[*].signatureName",
        deps,
    )


def _authorization_id_prop():
    return _enum_prop(
        "Authorization ID from list_user_authorizations.",
        "docusign.list_user_authorizations",
        "$.authorizations[*].authorizationId",
        "$.authorizations[*].permission",
        ["account_id", "user_id"],
    )


def _service_id_prop():
    return _enum_prop(
        "Cloud storage service ID from list_cloud_storage_providers.",
        "docusign.list_cloud_storage_providers",
        "$.storage_providers[*].serviceId",
        "$.storage_providers[*].service",
        ["account_id", "user_id"],
    )


def _image_type_prop():
    return _string(
        "Which image to use.",
        enum=["signature_image", "initials_image", "stamp_image"],
    )


def _allow_all_languages_prop():
    return _boolean("Allow any supported language in user name fields.")


def _settings_key_prop():
    return _string("Optional group key that scopes the custom settings.")


_USER_FIELD_PROPS = {
    "user_name": _string("Full name shown for the user."),
    "first_name": _string("User's first name."),
    "middle_name": _string("User's middle name."),
    "last_name": _string("User's last name."),
    "suffix_name": _string("Name suffix, such as Jr."),
    "title": _string("Salutation, such as Ms."),
    "job_title": _string("User's job title."),
    "company": _string("User's company name."),
    "email": _string("User's email address."),
    "permission_profile_id": _string(
        "Permission profile ID from list_permission_profiles."
    ),
    "user_settings": _objects("User settings to change, each with name and value."),
}

_SIGNATURE_FIELD_PROPS = {
    "signature_name": _string("Name of the signature as typed by the user."),
    "signature_initials": _string("Initials for the signature."),
    "signature_font": _string("Font name, such as 1_DocuSign or Mistral."),
    "signature_type": _string("Signature type, such as signature or stamp."),
    "stamp_format": _string("Stamp format, such as NameDateHanko."),
    "phonetic_name": _string("Phonetic spelling of the name, for Hanko stamps."),
    "close_existing_signature": _boolean(
        "Close the current signature before replacing."
    ),
}

_SIGNING_GROUP_USERS = {
    "type": "array",
    "description": "Members, each with user_name and email.",
    "minItems": 1,
    "items": {
        "type": "object",
        "properties": {
            "user_name": _string("Member's name."),
            "email": _string("Member's email address."),
        },
        "required": ["email"],
    },
}

_AUTH_LIST_PROPS = {
    "active_only": _boolean("Only authorizations that are currently active."),
    "email_substring": _string("Part of the other user's email to match."),
    "user_name_substring": _string("Part of the other user's name to match."),
    "include_closed_users": _boolean("Include users whose accounts are closed."),
    "permissions": _string(
        "Comma-separated permissions to include, such as Send,Sign."
    ),
    "count": _count_prop(),
    "start_position": _start_position_prop(),
}

_CLOUD_FOLDER_PROPS = {
    "cloud_storage_folder_path": _string(
        "Folder path to list, for providers that use paths."
    ),
    "search_text": _string("Filter items by name."),
    "order": _string("Sort direction.", enum=["asc", "desc"]),
    "order_by": _string("Field to sort by.", enum=["name", "modified"]),
    "count": _count_prop(),
    "start_position": _start_position_prop(),
}


def _user(**props):
    return {"user_id": _user_id_prop(), **props}


def _signature_caps(owner: str) -> list:
    sig = {"signature_id": _signature_id_prop(owner)}
    base = _user if owner == "user" else (lambda **p: dict(p))
    req = ["user_id"] if owner == "user" else []
    noun = "user's" if owner == "user" else "account's"
    kind = "stamps"
    list_props = (
        {"stamp_type": _string("Only this type, such as signature or stamp.")}
        if owner == "user"
        else {
            "stamp_type": _string("Only this type, such as signature or stamp."),
            "stamp_format": _string("Only this stamp format."),
            "stamp_name": _string("Only stamps with this name."),
        }
    )
    create_props = {
        "signatures": _objects(
            "Signatures, each with signatureName, signatureType and signatureFont."
        )
    }
    if owner == "account":
        create_props["decode_only"] = _boolean(
            "Only validate and decode the request, without saving."
        )
    return [
        _cap(
            f"docusign.list_{owner}_signatures",
            f"List the {noun} adopted signatures, initials and {kind}",
            base(**list_props),
            req,
        ),
        _cap(
            f"docusign.get_{owner}_signature",
            f"Get one of the {noun} signatures or {kind}",
            base(**sig),
            [*req, "signature_id"],
        ),
        _cap(
            f"docusign.create_{owner}_signatures",
            f"Add signatures or {kind} to the {noun} list",
            base(**create_props),
            [*req, "signatures"],
            destructive=True,
        ),
        _cap(
            f"docusign.update_{owner}_signatures",
            f"Change several of the {noun} signatures or {kind}",
            base(signatures=create_props["signatures"]),
            [*req, "signatures"],
            destructive=True,
        ),
        _cap(
            f"docusign.update_{owner}_signature",
            f"Change one of the {noun} signatures or {kind}",
            base(**sig, **_SIGNATURE_FIELD_PROPS),
            [*req, "signature_id"],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{owner}_signature",
            f"Delete one of the {noun} signatures or {kind}",
            base(**sig),
            [*req, "signature_id"],
            destructive=True,
        ),
        _cap(
            f"docusign.get_{owner}_signature_image",
            f"Download the image of one of the {noun} signatures as base64",
            base(
                **sig,
                image_type=_image_type_prop(),
                include_chrome=_boolean("Include the DocuSign frame around the image."),
            ),
            [*req, "signature_id", "image_type"],
        ),
        _cap(
            f"docusign.upload_{owner}_signature_image",
            f"Upload the image for one of the {noun} signatures",
            base(
                **sig,
                image_type=_image_type_prop(),
                transparent_png=_boolean("Make the white background transparent."),
                **_IMAGE_UPLOAD_PROPS,
            ),
            [*req, "signature_id", "image_type", "image_base64"],
            destructive=True,
        ),
        _cap(
            f"docusign.delete_{owner}_signature_image",
            f"Delete the image of one of the {noun} signatures",
            base(**sig, image_type=_image_type_prop()),
            [*req, "signature_id", "image_type"],
            destructive=True,
        ),
    ]


def _permission_profile_id_prop():
    return _enum_prop(
        "Permission profile ID from list_permission_profiles.",
        "docusign.list_permission_profiles",
        "$.permission_profiles[*].permission_profile_id",
        "$.permission_profiles[*].permission_profile_name",
        ["account_id"],
    )


def _bcc_archive_id_prop():
    return _enum_prop(
        "BCC archive ID from list_bcc_email_archives.",
        "docusign.list_bcc_email_archives",
        "$.bcc_email_archives[*].bccEmailArchiveId",
        "$.bcc_email_archives[*].email",
        ["account_id"],
    )


def _object_prop(description: str):
    return {"type": "object", "description": description}


def _logo_type_prop():
    return _string("Which logo slot to use.", enum=["primary", "secondary", "email"])


def _resource_type_prop():
    return _string(
        "Which brand resource file to use.",
        enum=["email", "sending", "signing", "signing_captive"],
    )


_BRAND_PROPS = {
    "brand_name": _string("Brand name shown to users."),
    "brand_company": _string("Company name shown in branded emails and pages."),
    "brand_languages": {
        "type": "array",
        "description": "Language codes the brand supports, such as en and fr.",
        "items": {"type": "string"},
    },
    "default_brand_language": _string("Default language code for the brand."),
    "colors": _objects("Theme colors, each with name and value (hex color)."),
    "links": _objects("Custom links, each with linkType, linkText and urlOrMailTo."),
    "email_content": _objects("Email text, each with emailContentType and content."),
    "landing_pages": _objects("Landing pages, each with name and value (URL)."),
    "is_sending_default": _boolean("Make this the default brand for sending."),
    "is_signing_default": _boolean("Make this the default brand for signing."),
    "is_overriding_company_name": _boolean(
        "Show brand_company instead of the account name."
    ),
}

_CUSTOM_FIELD_DEF_PROPS = {
    "name": _string("Custom field name."),
    "value": _string("Default value."),
    "list_items": {
        "type": "array",
        "description": "Allowed values. Supply to make it a list field.",
        "items": {"type": "string"},
    },
    "required": _boolean("Whether senders must fill in the field."),
    "show": _boolean("Whether senders see the field."),
    "apply_to_templates": _boolean("Also apply the change to existing templates."),
}

_POWERFORM_PROPS = {
    "name": _string("PowerForm name."),
    "email_subject": _string("Subject of the email sent to the signer."),
    "email_body": _string("Body of the email sent to the signer."),
    "signing_mode": _string("How signers start.", enum=["email", "direct"]),
    "instructions": _string("Instructions shown on the PowerForm landing page."),
    "sender_name": _string("Name shown as the sender."),
    "sender_user_id": _string("User ID from list_users shown as the sender."),
    "recipients": _objects("Roles, each with roleName, name, email and accessCode."),
    "is_active": _boolean("Whether the PowerForm accepts submissions."),
    "max_use_enabled": _boolean("Limit how many times the PowerForm can be used."),
    "uses_remaining": _integer("Uses left when max_use_enabled is on.", minimum=0),
    "limit_use_interval_enabled": _boolean("Limit uses per time interval."),
    "limit_use_interval": _integer("Uses allowed per interval.", minimum=1),
    "limit_use_interval_units": _string(
        "Interval unit.", enum=["minutes", "hours", "days", "weeks", "months"]
    ),
}

_WATERMARK_PROPS = {
    "watermark_text": _string("Watermark text."),
    "display_angle": _integer("Angle of the text in degrees.", minimum=0, maximum=360),
    "font": _string("Font name, such as Arial or Helvetica."),
    "font_color": _string("Font color, such as black or red."),
    "font_size": _integer("Font size in points.", minimum=1),
    "transparency": _integer("Transparency from 0 to 100.", minimum=0, maximum=100),
    "enabled": _boolean("Whether the watermark is on."),
}


def _connect_id_prop():
    return _enum_prop(
        "Connect configuration ID from list_connect_configurations.",
        "docusign.list_connect_configurations",
        "$.configurations[*].connectId",
        "$.configurations[*].name",
        ["account_id"],
    )


def _connect_log_id_prop():
    return _enum_prop(
        "Connect log ID from list_connect_logs.",
        "docusign.list_connect_logs",
        "$.logs[*].logId",
        "$.logs[*].subject",
        ["account_id"],
    )


_CONNECT_CONFIGURATION_PROP = {
    "type": "object",
    "description": "Connect settings, such as name, urlToPublishTo, allUsers and envelopeEvents.",
}

_CONNECT_USER_FILTERS = {
    "email_substring": _string("Part of a user email to match."),
    "user_name_substring": _string("Part of a user name to match."),
    "status": _string("Only users with this status, such as active."),
    "count": _count_prop(),
    "start_position": _start_position_prop(),
}

_CONNECT_OAUTH_PROPS = {
    "authorization_server_url": _string(
        "Token URL of the listener's OAuth server.", format="uri"
    ),
    "client_id": _string("OAuth client ID issued by the listener's OAuth server."),
    "client_secret": _string("OAuth client secret, supplied by the operator."),
    "scope": _string("OAuth scope to request, such as connect."),
    "custom_parameters": _string("Extra token request parameters, as a query string."),
}

_LOG_DATE_PROPS = {
    "from_date": _string("ISO 8601 date. Only entries on or after this date."),
    "to_date": _string("ISO 8601 date. Only entries on or before this date."),
}


def _jurisdiction_id_prop():
    return {
        "type": "string",
        "description": "Jurisdiction ID from list_notary_jurisdictions.",
        "x-enum-from": "docusign.list_notary_jurisdictions",
        "x-enum-value-path": "$.jurisdictions[*].jurisdiction.jurisdictionId",
        "x-enum-label-path": "$.jurisdictions[*].jurisdiction.name",
    }


_JURISDICTION_PROPS = {
    "commission_id": _string("Notary commission number."),
    "commission_expiration": _string("ISO 8601 date the commission expires."),
    "county": _string("County where the notary is commissioned."),
    "registered_name": _string("Name as registered with the jurisdiction."),
    "seal_type": _string("Seal type, such as system_created or uploaded."),
}


_EXTENDED_CAPABILITIES = [
    # -- Envelopes ---------------------------------------------------------
    _cap(
        "docusign.update_envelope",
        "Change the email subject or body of a draft or in-flight envelope",
        _env(
            email_subject=_string("New email subject shown to recipients."),
            email_blurb=_string("New email body shown to recipients."),
            resend_envelope=_boolean(
                "Resend notifications to recipients after the change."
            ),
        ),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.purge_envelope_documents",
        "Queue a completed or voided envelope's documents for permanent purge",
        _env(
            purge_state=_string(
                "What to purge from the envelope.",
                enum=[
                    "documents_queued",
                    "documents_and_metadata_queued",
                    "documents_and_metadata_and_redact_queued",
                ],
            )
        ),
        ["envelope_id", "purge_state"],
        destructive=True,
    ),
    _cap(
        "docusign.list_envelope_statuses",
        "Get the status of up to 100 specific envelopes in one call",
        {
            "envelope_ids": _id_list(
                "Envelope IDs from list_envelopes or search_envelopes.",
            )
            | {"maxItems": 100}
        },
        ["envelope_ids"],
    ),
    _cap(
        "docusign.get_envelope_notification",
        "Get the reminder and expiration settings for an envelope",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.update_envelope_notification",
        "Change the reminder and expiration settings for an envelope",
        _env(**_NOTIFICATION_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.add_recipients",
        "Add recipients to a draft or in-flight envelope",
        _env(
            **_RECIPIENT_LIST_PROPS,
            resend_envelope=_boolean(
                "Send notifications to new recipients right away."
            ),
        ),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_recipient_preview_view",
        "Create a URL that previews the envelope as a recipient would see it",
        _env(
            return_url=_return_url_prop(),
            recipient_id=_string("Recipient ID from list_recipients to preview as."),
        ),
        ["envelope_id", "return_url"],
    ),
    _cap(
        "docusign.create_recipient_tabs",
        "Add tabs (fields) for a recipient on an envelope",
        _env_recipient(tabs=_tabs_prop()),
        ["envelope_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.update_recipient_tabs",
        "Update a recipient's existing tabs (fields) on an envelope",
        _env_recipient(tabs=_tabs_prop()),
        ["envelope_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_recipient_tabs",
        "Delete tabs (fields) from a recipient on an envelope",
        _env_recipient(tabs=_tabs_prop()),
        ["envelope_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.get_recipient_document_visibility",
        "Get which envelope documents a recipient can see",
        _env_recipient(),
        ["envelope_id", "recipient_id"],
    ),
    _cap(
        "docusign.update_recipient_document_visibility",
        "Change which envelope documents a recipient can see",
        _env_recipient(**_VISIBILITY_PROPS),
        ["envelope_id", "recipient_id", "document_visibility"],
        destructive=True,
    ),
    _cap(
        "docusign.get_recipient_consumer_disclosure",
        "Get the electronic record and signature disclosure shown to a recipient",
        _env_recipient(
            lang_code=_string(
                "Language code such as en or fr. Defaults to the browser language."
            ),
        ),
        ["envelope_id", "recipient_id"],
    ),
    _cap(
        "docusign.get_recipient_signature",
        "Get signature details a recipient adopted on an envelope",
        _env_recipient(),
        ["envelope_id", "recipient_id"],
    ),
    _cap(
        "docusign.get_recipient_signature_image",
        "Download a recipient's adopted signature image as base64",
        _env_recipient(
            include_chrome=_boolean("Include the DocuSign frame around the image.")
        ),
        ["envelope_id", "recipient_id"],
    ),
    _cap(
        "docusign.get_recipient_initials_image",
        "Download a recipient's adopted initials image as base64",
        _env_recipient(
            include_chrome=_boolean("Include the DocuSign frame around the image.")
        ),
        ["envelope_id", "recipient_id"],
    ),
    _cap(
        "docusign.list_envelope_custom_fields",
        "List the custom metadata fields on an envelope",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.create_envelope_custom_fields",
        "Add custom metadata fields to an envelope",
        _env(**_CUSTOM_FIELD_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_custom_fields",
        "Update custom metadata fields on an envelope",
        _env(**_CUSTOM_FIELD_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_custom_fields",
        "Delete custom metadata fields from an envelope",
        _env(**_CUSTOM_FIELD_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_document_fields",
        "List the custom name and value fields stored on an envelope document",
        _env_document(),
        ["envelope_id", "document_id"],
    ),
    _cap(
        "docusign.create_document_fields",
        "Add custom name and value fields to an envelope document",
        _env_document(**_DOCUMENT_FIELD_PROPS),
        ["envelope_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.update_document_fields",
        "Update custom name and value fields on an envelope document",
        _env_document(**_DOCUMENT_FIELD_PROPS),
        ["envelope_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_document_fields",
        "Delete custom name and value fields from an envelope document",
        _env_document(**_DOCUMENT_FIELD_PROPS),
        ["envelope_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.add_envelope_documents",
        "Add or replace documents on a draft envelope",
        _env(
            documents=_objects(
                "Documents, each with documentId, name, fileExtension, documentBase64."
            )
        ),
        ["envelope_id", "documents"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_document",
        "Replace one document's file on a draft or in-process envelope, keeping its tabs",
        _env_document(
            document_base64=_string("Base64 file content for the new document."),
            file_name=_string("File name DocuSign shows for the document."),
            content_type=_string("MIME type of the file. Defaults to application/pdf."),
        ),
        ["envelope_id", "document_id", "document_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_documents",
        "Remove documents from a draft envelope",
        _env(document_ids=_id_list("Document IDs from list_documents.")),
        ["envelope_id", "document_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_document_tabs",
        "List the tabs (fields) placed on an envelope document or one of its pages",
        _env_document(
            page_number=_integer(
                "Only return tabs on this page, starting at 1.", minimum=1
            )
        ),
        ["envelope_id", "document_id"],
    ),
    _cap(
        "docusign.create_document_tabs",
        "Add tabs (fields) to an envelope document",
        _env_document(tabs=_tabs_prop()),
        ["envelope_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.update_document_tabs",
        "Update tabs (fields) on an envelope document",
        _env_document(tabs=_tabs_prop()),
        ["envelope_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_document_tabs",
        "Delete tabs (fields) from an envelope document",
        _env_document(tabs=_tabs_prop()),
        ["envelope_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.list_document_pages",
        "List page metadata for an envelope document",
        _env_document(
            count=_count_prop(),
            start_position=_start_position_prop(),
            **_PAGE_IMAGE_PROPS,
        ),
        ["envelope_id", "document_id"],
    ),
    _cap(
        "docusign.get_page_image",
        "Download one page of an envelope document as a base64 PNG",
        _env_document(page_number=_page_number_prop(), **_PAGE_IMAGE_PROPS),
        ["envelope_id", "document_id", "page_number"],
    ),
    _cap(
        "docusign.rotate_document_page",
        "Rotate one page of a draft envelope document",
        _env_document(
            page_number=_page_number_prop(),
            rotate=_string("Direction to rotate the page.", enum=["left", "right"]),
        ),
        ["envelope_id", "document_id", "page_number", "rotate"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_document_page",
        "Delete one page from a draft envelope document",
        _env_document(page_number=_page_number_prop()),
        ["envelope_id", "document_id", "page_number"],
        destructive=True,
    ),
    _cap(
        "docusign.get_envelope_html_definitions",
        "Get the responsive signing HTML definitions for an envelope or document",
        _env(
            document_id=_string(
                "Document ID from list_documents. Omit for the whole envelope."
            )
        ),
        ["envelope_id"],
    ),
    _cap(
        "docusign.get_envelope_email_settings",
        "Get the reply-to and BCC email overrides for an envelope",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.create_envelope_email_settings",
        "Set reply-to and BCC email overrides on an envelope",
        _env(
            reply_email_address_override=_string(
                "Reply-to email address for recipient replies."
            ),
            reply_email_name_override=_string(
                "Reply-to display name for recipient replies."
            ),
            bcc_email_addresses=_id_list(
                "Email addresses that get a BCC of envelope emails."
            ),
        ),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_email_settings",
        "Change reply-to and BCC email overrides on an envelope",
        _env(
            reply_email_address_override=_string(
                "Reply-to email address for recipient replies."
            ),
            reply_email_name_override=_string(
                "Reply-to display name for recipient replies."
            ),
            bcc_email_addresses=_id_list(
                "Email addresses that get a BCC of envelope emails."
            ),
        ),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_email_settings",
        "Remove reply-to and BCC email overrides from an envelope",
        _env(),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_envelope_form_data",
        "Get the values recipients entered into an envelope's fields",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.get_envelope_lock",
        "Get the edit lock on an envelope, if any",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.create_envelope_lock",
        "Lock an envelope so only this caller can edit it",
        _env(**_LOCK_CREATE_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_lock",
        "Extend or change the edit lock on an envelope",
        _env(lock_token=_lock_token_prop(), **_LOCK_CREATE_PROPS),
        ["envelope_id", "lock_token"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_lock",
        "Release the edit lock on an envelope",
        _env(lock_token=_lock_token_prop()),
        ["envelope_id", "lock_token"],
        destructive=True,
    ),
    _cap(
        "docusign.list_envelope_templates",
        "List templates applied to, or matching, an envelope or one of its documents",
        _env(
            document_id=_string(
                "Document ID from list_documents. Omit for the whole envelope."
            ),
            include=_string("Which templates to return.", enum=["applied", "matching"]),
        ),
        ["envelope_id"],
    ),
    _cap(
        "docusign.apply_envelope_templates",
        "Apply server templates to a draft envelope or one of its documents",
        _env(
            document_id=_string(
                "Document ID from list_documents. Omit for the whole envelope."
            ),
            document_templates={
                "type": "array",
                "description": "Templates to apply and the document pages they cover.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "template_id": _string("Template ID from list_templates."),
                        "document_id": _string("Document ID the template applies to."),
                        "document_start_page": _integer(
                            "First page covered.", minimum=1
                        ),
                        "document_end_page": _integer("Last page covered.", minimum=1),
                    },
                    "required": ["template_id", "document_id"],
                },
            },
            preserve_template_recipient=_boolean(
                "Keep template recipients that have no tabs."
            ),
        ),
        ["envelope_id", "document_templates"],
        destructive=True,
    ),
    _cap(
        "docusign.remove_document_template",
        "Remove an applied template from an envelope document",
        _env_document(template_id=_template_id_prop()),
        ["envelope_id", "document_id", "template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_sender_view",
        "Create a URL that opens a draft envelope in the DocuSign sending screen",
        _env(return_url=_return_url_prop()),
        ["envelope_id", "return_url"],
        destructive=True,
    ),
    _cap(
        "docusign.create_correct_view",
        "Create a URL that opens an in-flight envelope in the correction screen",
        _env(return_url=_return_url_prop()),
        ["envelope_id", "return_url"],
        destructive=True,
    ),
    _cap(
        "docusign.revoke_correct_view",
        "Revoke an open correction view URL for an envelope",
        _env(),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_edit_view",
        "Create a URL that opens a draft envelope in the DocuSign editor",
        _env(return_url=_return_url_prop()),
        ["envelope_id", "return_url"],
        destructive=True,
    ),
    _cap(
        "docusign.create_shared_view",
        "Create a URL for a shared-access user to view an envelope as a recipient",
        _env(
            return_url=_return_url_prop(),
            recipient_id=_string("Recipient ID from list_recipients."),
            user_name=_string("Name of the user viewing the envelope."),
            email=_string("Email of the user viewing the envelope."),
        ),
        ["envelope_id", "return_url", "recipient_id"],
    ),
    _cap(
        "docusign.create_console_view",
        "Create a URL that opens the DocuSign web console, optionally at an envelope",
        {
            "return_url": _return_url_prop(),
            "envelope_id": _envelope_id_prop(),
        },
        ["return_url"],
        destructive=True,
    ),
    _cap(
        "docusign.download_comments_transcript",
        "Download the envelope's comment history as a base64 PDF",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.list_envelope_attachments",
        "List the sender attachments on an envelope",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.get_envelope_attachment",
        "Download one envelope attachment as base64",
        _env(attachment_id=_attachment_id_prop()),
        ["envelope_id", "attachment_id"],
    ),
    _cap(
        "docusign.add_envelope_attachments",
        "Add or replace sender attachments on an envelope",
        _env(
            attachments=_objects(
                "Attachments, each with attachmentId, name, attachmentType, data (base64)."
            )
        ),
        ["envelope_id", "attachments"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_attachments",
        "Delete sender attachments from an envelope",
        _env(attachment_ids=_id_list("Attachment IDs from list_envelope_attachments.")),
        ["envelope_id", "attachment_ids"],
        destructive=True,
    ),
    # -- Folders -----------------------------------------------------------
    _cap(
        "docusign.move_envelopes",
        "Move envelopes to a folder. Moving drafts to recyclebin deletes them",
        {
            "to_folder_id": _enum_prop(
                "Destination folder ID from list_folders, or recyclebin.",
                "docusign.list_folders",
                "$.folders[*].folder_id",
                "$.folders[*].name",
                ["account_id"],
            ),
            "envelope_ids": _id_list("Envelope IDs from list_envelopes."),
            "from_folder_id": _string(
                "Folder ID from list_folders the envelopes are in now."
            ),
        },
        ["to_folder_id", "envelope_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_search_folder_envelopes",
        (
            "List envelopes in a built-in view such as drafts. "
            "Deprecated by DocuSign, prefer list_envelopes"
        ),
        {
            "search_folder_id": _string(
                "Built-in envelope view to list.", enum=SEARCH_FOLDER_IDS
            ),
            "from_date": _string(
                "ISO 8601 date. Only envelopes on or after this date."
            ),
            "to_date": _string("ISO 8601 date. Only envelopes on or before this date."),
            "include_recipients": _boolean("Include recipient details in each result."),
            "order": _string("Sort direction.", enum=["asc", "desc"]),
            "order_by": _string(
                "Field to sort by.",
                enum=[
                    "action_required",
                    "created",
                    "completed",
                    "sent",
                    "signer_list",
                    "status",
                    "subject",
                ],
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        ["search_folder_id"],
    ),
    # -- Templates ---------------------------------------------------------
    _cap(
        "docusign.create_template",
        "Create a reusable template from documents and recipient roles",
        dict(_TEMPLATE_FIELD_PROPS),
        ["name"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template",
        "Update a template's name, description, email, documents or roles",
        _tpl(**_TEMPLATE_FIELD_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.share_template_with_groups",
        "Share a template with account groups",
        _tpl(group_ids=_id_list("Group IDs from list_groups.", _group_id_prop())),
        ["template_id", "group_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.unshare_template_from_groups",
        "Stop sharing a template with account groups",
        _tpl(group_ids=_id_list("Group IDs from list_groups.", _group_id_prop())),
        ["template_id", "group_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.get_template_notification",
        "Get the default reminder and expiration settings for a template",
        _tpl(),
        ["template_id"],
    ),
    _cap(
        "docusign.update_template_notification",
        "Change the default reminder and expiration settings for a template",
        _tpl(**_NOTIFICATION_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_template_recipients",
        "List the recipient roles defined on a template",
        _tpl(include_tabs=_boolean("Include each role's tab (field) definitions.")),
        ["template_id"],
    ),
    _cap(
        "docusign.add_template_recipients",
        "Add recipient roles to a template",
        _tpl(**_RECIPIENT_LIST_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_recipients",
        "Update recipient roles on a template",
        _tpl(**_RECIPIENT_LIST_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_recipient",
        "Remove a recipient role from a template",
        _tpl_recipient(),
        ["template_id", "recipient_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_template_recipient_tabs",
        "Get the tabs (fields) assigned to a template recipient role",
        _tpl_recipient(),
        ["template_id", "recipient_id"],
    ),
    _cap(
        "docusign.create_template_recipient_tabs",
        "Add tabs (fields) for a template recipient role",
        _tpl_recipient(tabs=_tabs_prop()),
        ["template_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_recipient_tabs",
        "Update tabs (fields) for a template recipient role",
        _tpl_recipient(tabs=_tabs_prop()),
        ["template_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_recipient_tabs",
        "Delete tabs (fields) from a template recipient role",
        _tpl_recipient(tabs=_tabs_prop()),
        ["template_id", "recipient_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.get_template_recipient_document_visibility",
        "Get which template documents a recipient role can see",
        _tpl_recipient(),
        ["template_id", "recipient_id"],
    ),
    _cap(
        "docusign.update_template_recipient_document_visibility",
        "Change which template documents a recipient role can see",
        _tpl_recipient(**_VISIBILITY_PROPS),
        ["template_id", "recipient_id", "document_visibility"],
        destructive=True,
    ),
    _cap(
        "docusign.list_template_documents",
        "List the documents in a template",
        _tpl(),
        ["template_id"],
    ),
    _cap(
        "docusign.download_template_document",
        "Download a template document as a base64 PDF",
        _tpl(
            document_id=_string(
                "Document ID from list_template_documents, or combined for all.",
                default="combined",
            )
        ),
        ["template_id"],
    ),
    _cap(
        "docusign.add_template_documents",
        "Add or replace documents in a template",
        _tpl(
            documents=_objects(
                "Documents, each with documentId, name, fileExtension, documentBase64."
            )
        ),
        ["template_id", "documents"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_document",
        "Replace one document in a template",
        _tpl_document(
            name=_string("Document name shown in DocuSign."),
            document_base64=_string("Base64 file content for the new document."),
            file_extension=_string("File extension such as pdf or docx."),
        ),
        ["template_id", "document_id", "name", "document_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_documents",
        "Remove documents from a template",
        _tpl(document_ids=_id_list("Document IDs from list_template_documents.")),
        ["template_id", "document_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_template_document_tabs",
        "List the tabs (fields) placed on a template document or one of its pages",
        _tpl_document(
            page_number=_integer(
                "Only return tabs on this page, starting at 1.", minimum=1
            )
        ),
        ["template_id", "document_id"],
    ),
    _cap(
        "docusign.list_template_document_fields",
        "List the custom name and value fields stored on a template document",
        _tpl_document(),
        ["template_id", "document_id"],
    ),
    _cap(
        "docusign.list_template_document_pages",
        "List page metadata for a template document",
        _tpl_document(
            count=_count_prop(),
            start_position=_start_position_prop(),
            **_PAGE_IMAGE_PROPS,
        ),
        ["template_id", "document_id"],
    ),
    _cap(
        "docusign.get_template_page_image",
        "Download one page of a template document as a base64 PNG",
        _tpl_document(page_number=_page_number_prop(), **_PAGE_IMAGE_PROPS),
        ["template_id", "document_id", "page_number"],
    ),
    _cap(
        "docusign.rotate_template_page",
        "Rotate one page of a template document",
        _tpl_document(
            page_number=_page_number_prop(),
            rotate=_string("Direction to rotate the page.", enum=["left", "right"]),
        ),
        ["template_id", "document_id", "page_number", "rotate"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_page",
        "Delete one page from a template document",
        _tpl_document(page_number=_page_number_prop()),
        ["template_id", "document_id", "page_number"],
        destructive=True,
    ),
    _cap(
        "docusign.list_template_custom_fields",
        "List the custom metadata fields on a template",
        _tpl(),
        ["template_id"],
    ),
    _cap(
        "docusign.create_template_custom_fields",
        "Add custom metadata fields to a template",
        _tpl(**_CUSTOM_FIELD_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_custom_fields",
        "Update custom metadata fields on a template",
        _tpl(**_CUSTOM_FIELD_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_custom_fields",
        "Delete custom metadata fields from a template",
        _tpl(**_CUSTOM_FIELD_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_template_lock",
        "Get the edit lock on a template, if any",
        _tpl(),
        ["template_id"],
    ),
    _cap(
        "docusign.create_template_lock",
        "Lock a template so only this caller can edit it",
        _tpl(**_LOCK_CREATE_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_lock",
        "Extend or change the edit lock on a template",
        _tpl(lock_token=_template_lock_token_prop(), **_LOCK_CREATE_PROPS),
        ["template_id", "lock_token"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_lock",
        "Release the edit lock on a template",
        _tpl(lock_token=_template_lock_token_prop()),
        ["template_id", "lock_token"],
        destructive=True,
    ),
    _cap(
        "docusign.create_template_edit_view",
        "Create a URL that opens a template in the DocuSign editor",
        _tpl(return_url=_return_url_prop()),
        ["template_id", "return_url"],
        destructive=True,
    ),
    _cap(
        "docusign.create_template_recipient_preview_view",
        "Create a URL that previews a template as a recipient would see it",
        _tpl(
            return_url=_return_url_prop(),
            recipient_id=_string(
                "Recipient ID from list_template_recipients to preview as."
            ),
        ),
        ["template_id", "return_url"],
    ),
    _cap(
        "docusign.list_favorite_templates",
        "List the templates the user marked as favorites",
        {},
        [],
    ),
    _cap(
        "docusign.add_favorite_templates",
        "Mark templates as favorites for the user",
        {
            "template_ids": _id_list(
                "Template IDs from list_templates.", _template_id_prop()
            )
        },
        ["template_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.remove_favorite_templates",
        "Unmark templates as favorites for the user",
        {
            "template_ids": _id_list(
                "Template IDs from list_favorite_templates.", _template_id_prop()
            )
        },
        ["template_ids"],
        destructive=True,
    ),
    # -- Account -----------------------------------------------------------
    _cap(
        "docusign.get_account",
        "Get account details such as name, plan and billing period",
        {"include_account_settings": _boolean("Also return the account settings.")},
        [],
    ),
    _cap(
        "docusign.get_account_settings",
        "Get the account's settings as one object keyed by setting name",
        {},
        [],
    ),
    _cap(
        "docusign.get_billing_plan",
        "Get the account's billing plan and address, without card or bank details",
        {
            "include_successor_plans": _boolean(
                "Also return plans the account can move to."
            ),
            "include_downgrade_information": _boolean(
                "Also return any pending downgrade request."
            ),
            "include_metadata": _boolean(
                "Also return upgrade and renewal status and supported countries."
            ),
            "include_tax_exempt_id": _boolean("Also return the tax exempt ID."),
        },
        [],
    ),
    _cap(
        "docusign.list_billing_charges",
        "List the account's recurring and usage charges",
        {
            "include_charges": _string(
                "Comma-separated charge types to return, such as envelopes,seats."
            )
        },
        [],
    ),
    _cap(
        "docusign.list_billing_invoices",
        "List the account's invoices, by default for the last 365 days",
        _BILLING_DATE_PROPS,
        [],
    ),
    _cap(
        "docusign.list_past_due_billing_invoices",
        "List the account's past due invoices and balance",
        {},
        [],
    ),
    _cap(
        "docusign.get_billing_invoice",
        "Get one invoice with its line items",
        {"invoice_id": _invoice_id_prop()},
        ["invoice_id"],
    ),
    _cap(
        "docusign.download_billing_invoice",
        "Download one invoice as a base64 PDF when its pdfAvailable flag is true",
        {"invoice_id": _invoice_id_prop()},
        ["invoice_id"],
    ),
    _cap(
        "docusign.list_billing_payments",
        "List payments made on the account, by default for the last 365 days",
        _BILLING_DATE_PROPS,
        [],
    ),
    _cap(
        "docusign.get_billing_payment",
        "Get one payment made on the account",
        {"payment_id": _payment_id_prop()},
        ["payment_id"],
    ),
    _cap(
        "docusign.list_supported_languages",
        "List the languages supported for recipient emails",
        {},
        [],
    ),
    _cap(
        "docusign.list_unsupported_file_types",
        "List file types DocuSign will not accept as documents",
        {},
        [],
    ),
    _cap(
        "docusign.get_notification_defaults",
        "Get the account's default email notification settings",
        {},
        [],
    ),
    _cap(
        "docusign.list_account_custom_fields",
        "List the account-level envelope custom field definitions",
        {},
        [],
    ),
    _cap(
        "docusign.list_permission_profiles",
        "List the account's user permission profiles",
        {},
        [],
    ),
    _cap(
        "docusign.list_brands", "List the account's sending and signing brands", {}, []
    ),
    _cap(
        "docusign.get_brand",
        "Get one brand's colors, logos and email content",
        {"brand_id": _brand_id_prop()},
        ["brand_id"],
    ),
    _cap(
        "docusign.list_custom_tabs",
        "List the account's custom tab (field) definitions",
        {"custom_tab_only": _boolean("Only return custom tabs, not standard ones.")},
        [],
    ),
    _cap(
        "docusign.get_custom_tab",
        "Get one custom tab (field) definition",
        {"custom_tab_id": _custom_tab_id_prop()},
        ["custom_tab_id"],
    ),
    # -- Users and groups --------------------------------------------------
    _cap(
        "docusign.list_users",
        "List users in the account, optionally filtered by email, name or status",
        {
            "email": _string("Exact email address to match."),
            "email_substring": _string("Part of an email address to match."),
            "user_name_substring": _string("Part of a user name to match."),
            "status": _string(
                "Only users with this status.",
                enum=[
                    "Active",
                    "ActivationRequired",
                    "ActivationSent",
                    "Closed",
                    "Disabled",
                ],
            ),
            "group_id": _group_id_prop()
            | {"description": "Only users in this group, from list_groups."},
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    _cap(
        "docusign.get_user",
        "Get one account user's details",
        {"user_id": _user_id_prop()},
        ["user_id"],
    ),
    _cap(
        "docusign.get_user_profile",
        "Get one account user's profile",
        {"user_id": _user_id_prop()},
        ["user_id"],
    ),
    _cap(
        "docusign.get_user_settings",
        "Get one account user's settings",
        {"user_id": _user_id_prop()},
        ["user_id"],
    ),
    _cap(
        "docusign.list_groups",
        "List the account's user groups",
        {
            "search_text": _string("Filter groups by name."),
            "group_type": _string(
                "Only groups of this type.",
                enum=["AdminGroup", "CustomGroup", "EveryoneGroup"],
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    _cap(
        "docusign.list_group_users",
        "List the users in a group",
        {
            "group_id": _group_id_prop(),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        ["group_id"],
    ),
    _cap(
        "docusign.add_group_users",
        "Add account users to a group",
        {
            "group_id": _group_id_prop(),
            "user_ids": _id_list("User IDs from list_users.", _user_id_prop()),
        },
        ["group_id", "user_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.remove_group_users",
        "Remove users from a group",
        {
            "group_id": _group_id_prop(),
            "user_ids": _id_list("User IDs from list_group_users.", _user_id_prop()),
        },
        ["group_id", "user_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_signing_groups",
        "List the account's signing groups",
        {
            "group_type": _string(
                "Only groups of this type.",
                enum=[
                    "sharedSigningGroup",
                    "privateSigningGroup",
                    "systemSigningGroup",
                ],
            )
        },
        [],
    ),
    _cap(
        "docusign.get_signing_group",
        "Get one signing group and its members",
        {"signing_group_id": _signing_group_id_prop()},
        ["signing_group_id"],
    ),
    _cap(
        "docusign.list_signing_group_users",
        "List the members of a signing group",
        {"signing_group_id": _signing_group_id_prop()},
        ["signing_group_id"],
    ),
    # -- PowerForms --------------------------------------------------------
    _cap(
        "docusign.list_powerforms",
        "List the account's PowerForms (self-service signing links)",
        {
            "search_text": _string("Filter PowerForms by name or sender."),
            "from_date": _string(
                "ISO 8601 date. Only PowerForms created on or after this date."
            ),
            "to_date": _string(
                "ISO 8601 date. Only PowerForms created on or before this date."
            ),
            "order": _string("Sort direction.", enum=["asc", "desc"]),
            "order_by": _string(
                "Field to sort by.",
                enum=[
                    "sender",
                    "auth",
                    "used",
                    "remaining",
                    "lastused",
                    "status",
                    "type",
                    "templatename",
                    "created",
                ],
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    _cap(
        "docusign.get_powerform",
        "Get one PowerForm's settings and recipients",
        {"powerform_id": _powerform_id_prop()},
        ["powerform_id"],
    ),
    _cap(
        "docusign.get_powerform_form_data",
        "Get the field values submitted through a PowerForm",
        {
            "powerform_id": _powerform_id_prop(),
            "from_date": _string(
                "ISO 8601 date. Only submissions on or after this date."
            ),
            "to_date": _string(
                "ISO 8601 date. Only submissions on or before this date."
            ),
        },
        ["powerform_id"],
    ),
    # -- Bulk send ---------------------------------------------------------
    _cap(
        "docusign.list_bulk_send_lists",
        "List the account's bulk send recipient lists",
        {},
        [],
    ),
    _cap(
        "docusign.get_bulk_send_list",
        "Get one bulk send list and its copies",
        {"bulk_send_list_id": _bulk_send_list_id_prop()},
        ["bulk_send_list_id"],
    ),
    _cap(
        "docusign.create_bulk_send_list",
        "Create a bulk send list of recipients for mass sending",
        dict(_BULK_LIST_PROPS),
        ["name", "bulk_copies"],
        destructive=True,
    ),
    _cap(
        "docusign.update_bulk_send_list",
        "Replace the name and copies of a bulk send list",
        {"bulk_send_list_id": _bulk_send_list_id_prop(), **_BULK_LIST_PROPS},
        ["bulk_send_list_id", "name", "bulk_copies"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_bulk_send_list",
        "Delete a bulk send list",
        {"bulk_send_list_id": _bulk_send_list_id_prop()},
        ["bulk_send_list_id"],
        destructive=True,
    ),
    _cap(
        "docusign.send_bulk_send_list",
        "Send one envelope or template to every copy in a bulk send list",
        {
            "bulk_send_list_id": _bulk_send_list_id_prop(),
            "envelope_or_template_id": _string(
                "Draft envelope ID or template ID to send from."
            ),
            "batch_name": _string("Name for the resulting batch."),
        },
        ["bulk_send_list_id", "envelope_or_template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.test_bulk_send_list",
        "Check that a bulk send list and envelope can be sent, without sending",
        {
            "bulk_send_list_id": _bulk_send_list_id_prop(),
            "envelope_or_template_id": _string(
                "Draft envelope ID or template ID to test with."
            ),
        },
        ["bulk_send_list_id", "envelope_or_template_id"],
    ),
    _cap(
        "docusign.list_bulk_send_batches",
        "List bulk send batches and their progress",
        {
            "status": _string(
                "Only batches with this status.",
                enum=["all", "failed", "sent", "queued"],
            ),
            "search_text": _string("Filter batches by name."),
            "from_date": _string(
                "ISO 8601 date. Only batches submitted on or after this date."
            ),
            "to_date": _string(
                "ISO 8601 date. Only batches submitted on or before this date."
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    _cap(
        "docusign.get_bulk_send_batch",
        "Get one bulk send batch's status and counts",
        {"bulk_send_batch_id": _bulk_send_batch_id_prop()},
        ["bulk_send_batch_id"],
    ),
    _cap(
        "docusign.rename_bulk_send_batch",
        "Rename a bulk send batch",
        {
            "bulk_send_batch_id": _bulk_send_batch_id_prop(),
            "batch_name": _string("New batch name."),
        },
        ["bulk_send_batch_id", "batch_name"],
        destructive=True,
    ),
    _cap(
        "docusign.list_bulk_send_batch_envelopes",
        "List the envelopes created by a bulk send batch",
        {
            "bulk_send_batch_id": _bulk_send_batch_id_prop(),
            "status": _string("Comma-separated envelope statuses to include."),
            "search_text": _string("Filter envelopes by subject or recipient."),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        ["bulk_send_batch_id"],
    ),
    _cap(
        "docusign.apply_bulk_send_batch_action",
        "Resend, correct or void every envelope in a bulk send batch",
        {
            "bulk_send_batch_id": _bulk_send_batch_id_prop(),
            "action": _string(
                "Action to apply to the batch.", enum=["resend", "correct", "void"]
            ),
            "void_reason": _string(
                "Reason shown to recipients. Required when action is void."
            ),
        },
        ["bulk_send_batch_id", "action"],
        destructive=True,
    ),
    # -- Workflow ------------------------------------------------------------
    *_workflow_caps("envelope", _env),
    *_workflow_caps("template", _tpl),
    # -- Envelope sharing ----------------------------------------------------
    _cap(
        "docusign.list_envelope_shares",
        "List the users an envelope is shared with",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.get_envelope_share",
        "Get one envelope share and its permission",
        _env(share_id=_share_id_prop()),
        ["envelope_id", "share_id"],
    ),
    _cap(
        "docusign.create_envelope_shares",
        "Share an envelope with other account users",
        _env(shares=_SHARE_ITEMS),
        ["envelope_id", "shares"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_shares",
        "Change the permissions of several envelope shares",
        _env(shares=_SHARE_ITEMS),
        ["envelope_id", "shares"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_shares",
        "Stop sharing an envelope with the listed users",
        _env(shares=_SHARE_ITEMS),
        ["envelope_id", "shares"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_share",
        "Change the permission or message of one envelope share",
        _env(
            share_id=_share_id_prop(),
            permission=_string("Permission to grant, such as view or edit."),
            custom_message=_string("Message included in the share notification."),
        ),
        ["envelope_id", "share_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_share",
        "Stop one envelope share",
        _env(share_id=_share_id_prop()),
        ["envelope_id", "share_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_shared_envelopes",
        "List envelopes other users have shared with the caller",
        {
            "status": _string("Comma-separated envelope statuses to include."),
            "from_date": _string("ISO 8601 date. Only envelopes changed on or after."),
            "to_date": _string("ISO 8601 date. Only envelopes changed on or before."),
            "search_text": _string("Filter by subject, sender or recipient."),
            "order": _string("Sort direction.", enum=["asc", "desc"]),
            "order_by": _string("Field to sort by, such as sent or created."),
            "include": _string(
                "Comma-separated extras to include, such as recipients."
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    # -- Envelope transfer rules --------------------------------------------
    _cap(
        "docusign.list_envelope_transfer_rules",
        "List the rules that move envelopes between users",
        {"count": _count_prop(), "start_position": _start_position_prop()},
        [],
    ),
    _cap(
        "docusign.create_envelope_transfer_rule",
        "Create a rule that transfers envelopes from users or groups",
        {
            "from_user_ids": _id_list("User IDs from list_users.", _user_id_prop()),
            "from_group_ids": _id_list("Group IDs from list_groups.", _group_id_prop()),
            **_TRANSFER_RULE_PROPS,
        },
        ["event_type", "to_user_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_transfer_rule",
        "Change one envelope transfer rule",
        {"envelope_transfer_rule_id": _transfer_rule_id_prop(), **_TRANSFER_RULE_PROPS},
        ["envelope_transfer_rule_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_transfer_rules",
        "Replace several envelope transfer rules at once",
        {
            "envelope_transfer_rules": _objects(
                "Rules, each with envelopeTransferRuleId and the fields to change."
            )
        },
        ["envelope_transfer_rules"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_envelope_transfer_rule",
        "Delete an envelope transfer rule",
        {"envelope_transfer_rule_id": _transfer_rule_id_prop()},
        ["envelope_transfer_rule_id"],
        destructive=True,
    ),
    # -- Envelope and template authoring extras -----------------------------
    _cap(
        "docusign.delete_recipients",
        "Remove several recipients from a draft or in-flight envelope",
        _env(**_RECIPIENT_LIST_PROPS),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_recipients_document_visibility",
        "Change document visibility for several envelope recipients",
        _env(**_VISIBILITY_LIST_PROPS),
        ["envelope_id", "document_visibility"],
        destructive=True,
    ),
    _cap(
        "docusign.update_envelope_attachment",
        "Replace one sender attachment on an envelope",
        _env(
            attachment_id=_attachment_id_prop(),
            name=_string("Attachment file name."),
            data=_string("Base64-encoded attachment content."),
            attachment_type=_string("File extension of the attachment, such as pdf."),
            label=_string("Label shown for the attachment."),
            access_control=_string(
                "Who can see it, such as sender or senderAndAllRecipients."
            ),
            remote_url=_string("URL of the attachment when stored remotely."),
        ),
        ["envelope_id", "attachment_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_envelope_docgen_form_fields",
        "List the document generation form fields on a draft envelope",
        _env(),
        ["envelope_id"],
    ),
    _cap(
        "docusign.update_envelope_docgen_form_fields",
        "Fill the document generation form fields on a draft envelope",
        _env(
            docgen_form_fields=_objects(
                "Per document entries, each with documentId and docGenFormFieldList."
            ),
            update_docgen_formfields_only=_boolean(
                "Only update field values, without generating documents."
            ),
        ),
        ["envelope_id", "docgen_form_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.get_envelope_responsive_html_preview",
        "Preview how an envelope's documents render as responsive HTML",
        _env(**_HTML_PREVIEW_PROPS),
        ["envelope_id", "source"],
    ),
    _cap(
        "docusign.get_document_responsive_html_preview",
        "Preview how one envelope document renders as responsive HTML",
        _env_document(**_HTML_PREVIEW_PROPS),
        ["envelope_id", "document_id", "source"],
    ),
    _cap(
        "docusign.upload_recipient_signature_image",
        "Set the signature image for an in-person or captive recipient",
        _env_recipient(**_IMAGE_UPLOAD_PROPS),
        ["envelope_id", "recipient_id", "image_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.upload_recipient_initials_image",
        "Set the initials image for an in-person or captive recipient",
        _env_recipient(**_IMAGE_UPLOAD_PROPS),
        ["envelope_id", "recipient_id", "image_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.create_identity_manual_review_view",
        "Create a URL to manually review a recipient's ID verification",
        _env_recipient(),
        ["envelope_id", "recipient_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_template_document_tabs",
        "Add tabs (fields) to a template document",
        _tpl_document(tabs=_tabs_prop()),
        ["template_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_document_tabs",
        "Update tabs (fields) on a template document",
        _tpl_document(tabs=_tabs_prop()),
        ["template_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_document_tabs",
        "Delete tabs (fields) from a template document",
        _tpl_document(tabs=_tabs_prop()),
        ["template_id", "document_id", "tabs"],
        destructive=True,
    ),
    _cap(
        "docusign.create_template_document_fields",
        "Add custom name and value fields to a template document",
        _tpl_document(**_DOCUMENT_FIELD_PROPS),
        ["template_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_document_fields",
        "Update custom name and value fields on a template document",
        _tpl_document(**_DOCUMENT_FIELD_PROPS),
        ["template_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_document_fields",
        "Delete custom name and value fields from a template document",
        _tpl_document(**_DOCUMENT_FIELD_PROPS),
        ["template_id", "document_id", "document_fields"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_template_recipients",
        "Remove several recipient roles from a template",
        _tpl(**_RECIPIENT_LIST_PROPS),
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_template_recipients_document_visibility",
        "Change document visibility for several template recipient roles",
        _tpl(**_VISIBILITY_LIST_PROPS),
        ["template_id", "document_visibility"],
        destructive=True,
    ),
    _cap(
        "docusign.get_template_html_definitions",
        "Get the responsive signing HTML definitions for a template or document",
        _tpl(
            document_id=_string(
                "Document ID from list_template_documents. Omit for the whole template."
            )
        ),
        ["template_id"],
    ),
    _cap(
        "docusign.get_template_responsive_html_preview",
        "Preview how a template's documents render as responsive HTML",
        _tpl(**_HTML_PREVIEW_PROPS),
        ["template_id", "source"],
    ),
    _cap(
        "docusign.get_template_document_responsive_html_preview",
        "Preview how one template document renders as responsive HTML",
        _tpl_document(**_HTML_PREVIEW_PROPS),
        ["template_id", "document_id", "source"],
    ),
    _cap(
        "docusign.update_template_auto_match",
        "Turn template auto-matching on or off for uploaded documents",
        {
            "templates": {
                "type": "array",
                "description": "Templates to change, each with template_id and auto_match.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "template_id": _string("Template ID from list_templates."),
                        "auto_match": _boolean("Whether DocuSign may auto-match it."),
                    },
                    "required": ["template_id"],
                },
            }
        },
        ["templates"],
        destructive=True,
    ),
    # -- User administration -------------------------------------------------
    _cap(
        "docusign.create_users",
        "Add new users to the account",
        {
            "new_users": _objects(
                "Users, each with userName, email and optional permissionProfileId."
            )
        },
        ["new_users"],
        destructive=True,
    ),
    _cap(
        "docusign.update_users",
        "Change the details of several account users",
        {
            "users": _objects("Users, each with userId and the fields to change."),
            "allow_all_languages": _allow_all_languages_prop(),
        },
        ["users"],
        destructive=True,
    ),
    _cap(
        "docusign.update_user",
        "Change one account user's name, email or permission profile",
        _user(**_USER_FIELD_PROPS, allow_all_languages=_allow_all_languages_prop()),
        ["user_id"],
        destructive=True,
    ),
    _cap(
        "docusign.close_users",
        "Close user memberships, or remove them from groups or profiles",
        {
            "user_ids": _id_list("User IDs from list_users.", _user_id_prop()),
            "delete": _string(
                "Remove only from Groups, PermissionSet or SigningGroupsEmail."
            ),
        },
        ["user_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.update_user_settings",
        "Change one account user's settings",
        _user(
            settings={
                "type": "object",
                "description": 'Settings to change, such as {"userSettings": [...]}.',
            },
            allow_all_languages=_allow_all_languages_prop(),
        ),
        ["user_id", "settings"],
        destructive=True,
    ),
    _cap(
        "docusign.update_user_profile",
        "Change one account user's profile, such as title and address",
        _user(
            profile={
                "type": "object",
                "description": "Profile fields to change, such as title and address.",
            }
        ),
        ["user_id", "profile"],
        destructive=True,
    ),
    _cap(
        "docusign.get_user_profile_image",
        "Download a user's profile image as base64",
        _user(),
        ["user_id"],
    ),
    _cap(
        "docusign.upload_user_profile_image",
        "Set a user's profile image",
        _user(**_IMAGE_UPLOAD_PROPS),
        ["user_id", "image_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_user_profile_image",
        "Remove a user's profile image",
        _user(),
        ["user_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_user_custom_settings",
        "List the custom name and value settings stored for a user",
        _user(settings_key=_settings_key_prop()),
        ["user_id"],
    ),
    _cap(
        "docusign.update_user_custom_settings",
        "Add or change custom name and value settings for a user",
        _user(
            custom_settings={
                "type": "array",
                "description": "Settings, each with name and value.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": _string("Setting name."),
                        "value": _string("Setting value."),
                    },
                    "required": ["name"],
                },
            },
            settings_key=_settings_key_prop(),
        ),
        ["user_id", "custom_settings"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_user_custom_settings",
        "Delete custom settings stored for a user",
        _user(
            names=_id_list("Setting names from list_user_custom_settings."),
            settings_key=_settings_key_prop(),
        ),
        ["user_id", "names"],
        destructive=True,
    ),
    # -- Group administration ------------------------------------------------
    _cap(
        "docusign.create_groups",
        "Create user groups",
        {
            "groups": _objects(
                "Groups, each with groupName and optional permissionProfileId."
            )
        },
        ["groups"],
        destructive=True,
    ),
    _cap(
        "docusign.update_groups",
        "Rename groups or change their permission profile",
        {"groups": _objects("Groups, each with groupId and the fields to change.")},
        ["groups"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_groups",
        "Delete user groups",
        {"group_ids": _id_list("Group IDs from list_groups.", _group_id_prop())},
        ["group_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_group_brands",
        "List the brands available to a group",
        {"group_id": _group_id_prop()},
        ["group_id"],
    ),
    _cap(
        "docusign.add_group_brands",
        "Make brands available to a group",
        {
            "group_id": _group_id_prop(),
            "brand_ids": _id_list("Brand IDs from list_brands.", _brand_id_prop()),
        },
        ["group_id", "brand_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.remove_group_brands",
        "Remove brands from a group",
        {
            "group_id": _group_id_prop(),
            "brand_ids": _id_list(
                "Brand IDs from list_group_brands.", _brand_id_prop()
            ),
        },
        ["group_id", "brand_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.create_signing_groups",
        "Create signing groups that any member can sign for",
        {
            "signing_groups": _objects(
                "Signing groups, each with groupName, groupType and users."
            )
        },
        ["signing_groups"],
        destructive=True,
    ),
    _cap(
        "docusign.update_signing_groups",
        "Change several signing groups at once",
        {
            "signing_groups": _objects(
                "Signing groups, each with signingGroupId and the fields to change."
            )
        },
        ["signing_groups"],
        destructive=True,
    ),
    _cap(
        "docusign.update_signing_group",
        "Rename a signing group or replace its members",
        {
            "signing_group_id": _signing_group_id_prop(),
            "group_name": _string("New signing group name."),
            "group_email": _string("Email address used for the signing group."),
            "users": _objects("Members, each with userName and email."),
        },
        ["signing_group_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_signing_groups",
        "Delete several signing groups from the account by ID",
        {
            "signing_group_ids": _id_list(
                "Signing group IDs from list_signing_groups.", _signing_group_id_prop()
            )
        },
        ["signing_group_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.add_signing_group_users",
        "Add members to a signing group",
        {"signing_group_id": _signing_group_id_prop(), "users": _SIGNING_GROUP_USERS},
        ["signing_group_id", "users"],
        destructive=True,
    ),
    _cap(
        "docusign.remove_signing_group_users",
        "Remove members from a signing group",
        {"signing_group_id": _signing_group_id_prop(), "users": _SIGNING_GROUP_USERS},
        ["signing_group_id", "users"],
        destructive=True,
    ),
    # -- Contacts ------------------------------------------------------------
    _cap(
        "docusign.get_contact",
        "Get one address book contact",
        {
            "contact_id": _string("Contact ID returned by create_contacts."),
            "cloud_provider": _string("Cloud address book to read, such as rooms."),
        },
        ["contact_id"],
    ),
    _cap(
        "docusign.create_contacts",
        "Add contacts to the caller's address book",
        {"contacts": _objects("Contacts, each with name, emails and organization.")},
        ["contacts"],
        destructive=True,
    ),
    _cap(
        "docusign.update_contacts",
        "Change contacts in the caller's address book",
        {
            "contacts": _objects(
                "Contacts, each with contactId and the fields to change."
            )
        },
        ["contacts"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_contacts",
        "Delete several address book contacts",
        {"contact_ids": _id_list("Contact IDs returned by create_contacts.")},
        ["contact_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_contact",
        "Delete one address book contact",
        {"contact_id": _string("Contact ID returned by create_contacts.")},
        ["contact_id"],
        destructive=True,
    ),
    # -- Signatures and stamps ----------------------------------------------
    *_signature_caps("user"),
    *_signature_caps("account"),
    # -- Shared access authorizations ---------------------------------------
    _cap(
        "docusign.list_user_authorizations",
        "List who a user has granted shared access to as principal",
        _user(**_AUTH_LIST_PROPS),
        ["user_id"],
    ),
    _cap(
        "docusign.list_agent_user_authorizations",
        "List the shared access a user has been granted as agent",
        _user(**_AUTH_LIST_PROPS),
        ["user_id"],
    ),
    _cap(
        "docusign.get_user_authorization",
        "Get one shared access authorization",
        _user(authorization_id=_authorization_id_prop()),
        ["user_id", "authorization_id"],
    ),
    _cap(
        "docusign.create_user_authorization",
        "Let another user send, sign or manage envelopes for this user",
        _user(
            agent_user_id=_user_id_prop()
            | {"description": "User ID from list_users who receives the access."},
            permission=_string(
                "Access to grant.", enum=["Send", "Manage", "Sign", "Edit"]
            ),
            start_date=_string("ISO 8601 date the access starts. Defaults to now."),
            end_date=_string("ISO 8601 date the access ends. Omit for no end."),
        ),
        ["user_id", "agent_user_id", "permission"],
        destructive=True,
    ),
    _cap(
        "docusign.create_user_authorizations",
        "Grant several shared access authorizations for a user",
        _user(
            authorizations=_objects(
                "Authorizations, each with agentUser, permission, startDate, endDate."
            )
        ),
        ["user_id", "authorizations"],
        destructive=True,
    ),
    _cap(
        "docusign.update_user_authorization",
        "Change the start or end date of a shared access authorization",
        _user(
            authorization_id=_authorization_id_prop(),
            start_date=_string("ISO 8601 date the access starts."),
            end_date=_string("ISO 8601 date the access ends."),
        ),
        ["user_id", "authorization_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_user_authorization",
        "Revoke one shared access authorization",
        _user(authorization_id=_authorization_id_prop()),
        ["user_id", "authorization_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_user_authorizations",
        "Revoke several shared access authorizations",
        _user(
            authorization_ids=_id_list(
                "Authorization IDs from list_user_authorizations.",
                _authorization_id_prop(),
            )
        ),
        ["user_id", "authorization_ids"],
        destructive=True,
    ),
    # -- Cloud storage -------------------------------------------------------
    _cap(
        "docusign.list_cloud_storage_providers",
        "List the cloud storage services a user has connected",
        _user(redirect_url=_return_url_prop()),
        ["user_id"],
    ),
    _cap(
        "docusign.get_cloud_storage_provider",
        "Get one cloud storage connection for a user",
        _user(service_id=_service_id_prop(), redirect_url=_return_url_prop()),
        ["user_id", "service_id"],
    ),
    _cap(
        "docusign.connect_cloud_storage_providers",
        "Start connecting cloud storage services and get their sign-in URLs",
        _user(
            storage_providers=_objects(
                "Providers, each with service (such as box) and redirectUrl."
            )
        ),
        ["user_id", "storage_providers"],
        destructive=True,
    ),
    _cap(
        "docusign.disconnect_cloud_storage_providers",
        "Disconnect several cloud storage services from a user",
        _user(
            service_ids=_id_list(
                "Service IDs from list_cloud_storage_providers.", _service_id_prop()
            )
        ),
        ["user_id", "service_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.disconnect_cloud_storage_provider",
        "Disconnect one cloud storage service from a user",
        _user(service_id=_service_id_prop()),
        ["user_id", "service_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_cloud_storage_items",
        "List files and folders at the top of a connected cloud storage service",
        _user(service_id=_service_id_prop(), **_CLOUD_FOLDER_PROPS),
        ["user_id", "service_id"],
    ),
    _cap(
        "docusign.get_cloud_storage_folder",
        "List the files and folders in one cloud storage folder",
        _user(
            service_id=_service_id_prop(),
            folder_id=_string("Folder ID from list_cloud_storage_items."),
            cloud_storage_folderid_plain=_string(
                "Comma-separated plain-text folder IDs to use instead of folder_id."
            ),
            sky_drive_skip_token=_string(
                "Paging token from a previous get_cloud_storage_folder result."
            ),
            **_CLOUD_FOLDER_PROPS,
        ),
        ["user_id", "service_id", "folder_id"],
    ),
    # -- Brands --------------------------------------------------------------
    _cap(
        "docusign.create_brand",
        "Create a sending or signing brand",
        dict(_BRAND_PROPS),
        ["brand_name"],
        destructive=True,
    ),
    _cap(
        "docusign.update_brand",
        "Change a brand's name, colors, links or defaults",
        {
            "brand_id": _brand_id_prop(),
            **_BRAND_PROPS,
            "replace_brand": _boolean("Replace the whole brand instead of merging."),
        },
        ["brand_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_brand",
        "Delete one brand",
        {"brand_id": _brand_id_prop()},
        ["brand_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_brands",
        "Delete several brands",
        {"brand_ids": _id_list("Brand IDs from list_brands.", _brand_id_prop())},
        ["brand_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.download_brand_file",
        "Export a brand definition as an XML file in base64",
        {"brand_id": _brand_id_prop()},
        ["brand_id"],
    ),
    _cap(
        "docusign.get_brand_logo",
        "Download one of a brand's logos as base64",
        {"brand_id": _brand_id_prop(), "logo_type": _logo_type_prop()},
        ["brand_id", "logo_type"],
    ),
    _cap(
        "docusign.upload_brand_logo",
        "Upload one of a brand's logos",
        {
            "brand_id": _brand_id_prop(),
            "logo_type": _logo_type_prop(),
            **_IMAGE_UPLOAD_PROPS,
        },
        ["brand_id", "logo_type", "image_base64"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_brand_logo",
        "Delete one of a brand's logos",
        {"brand_id": _brand_id_prop(), "logo_type": _logo_type_prop()},
        ["brand_id", "logo_type"],
        destructive=True,
    ),
    _cap(
        "docusign.list_brand_resources",
        "List the resource files a brand customizes",
        {"brand_id": _brand_id_prop()},
        ["brand_id"],
    ),
    _cap(
        "docusign.get_brand_resource",
        "Download one brand resource file as base64 XML",
        {
            "brand_id": _brand_id_prop(),
            "resource_content_type": _resource_type_prop(),
            "langcode": _string("Language code of the resource, such as en."),
            "return_master": _boolean("Return the full master file, not just changes."),
        },
        ["brand_id", "resource_content_type"],
    ),
    _cap(
        "docusign.update_brand_resource",
        "Replace one brand resource file with new XML",
        {
            "brand_id": _brand_id_prop(),
            "resource_content_type": _resource_type_prop(),
            "file_base64": _string("Base64-encoded XML resource file."),
            "file_name": _string("File name to send. Defaults to resource.xml."),
        },
        ["brand_id", "resource_content_type", "file_base64"],
        destructive=True,
    ),
    # -- Account definitions ------------------------------------------------
    _cap(
        "docusign.create_account_custom_field",
        "Create an account-level envelope custom field",
        dict(_CUSTOM_FIELD_DEF_PROPS),
        ["name"],
        destructive=True,
    ),
    _cap(
        "docusign.update_account_custom_field",
        "Change an account-level envelope custom field",
        {
            "custom_field_id": _string("Field ID from list_account_custom_fields."),
            **_CUSTOM_FIELD_DEF_PROPS,
        },
        ["custom_field_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_account_custom_field",
        "Delete an account-level envelope custom field",
        {
            "custom_field_id": _string("Field ID from list_account_custom_fields."),
            "apply_to_templates": _boolean("Also remove it from existing templates."),
        },
        ["custom_field_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_custom_tab",
        "Create a reusable custom tab (field) definition",
        {
            "custom_tab": _object_prop(
                "Tab definition with name, type, tabLabel and styling."
            )
        },
        ["custom_tab"],
        destructive=True,
    ),
    _cap(
        "docusign.update_custom_tab",
        "Change a custom tab (field) definition",
        {
            "custom_tab_id": _custom_tab_id_prop(),
            "custom_tab": _object_prop("Tab definition fields to change."),
        },
        ["custom_tab_id", "custom_tab"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_custom_tab",
        "Delete a custom tab (field) definition",
        {"custom_tab_id": _custom_tab_id_prop()},
        ["custom_tab_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_permission_profile",
        "Get one permission profile and its settings",
        {
            "permission_profile_id": _permission_profile_id_prop(),
            "include": _string("Comma-separated extras, such as users or metadata."),
        },
        ["permission_profile_id"],
    ),
    _cap(
        "docusign.create_permission_profile",
        "Create a user permission profile",
        {
            "permission_profile_name": _string("Name of the new profile."),
            "settings": _object_prop(
                'Role settings, such as {"canSendEnvelope": "true"}.'
            ),
            "include": _string("Comma-separated extras to return, such as metadata."),
        },
        ["permission_profile_name"],
        destructive=True,
    ),
    _cap(
        "docusign.update_permission_profile",
        "Rename a permission profile or change its settings",
        {
            "permission_profile_id": _permission_profile_id_prop(),
            "permission_profile_name": _string("New profile name."),
            "settings": _object_prop("Role settings to change."),
            "include": _string("Comma-separated extras to return, such as metadata."),
        },
        ["permission_profile_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_permission_profile",
        "Delete a permission profile",
        {
            "permission_profile_id": _permission_profile_id_prop(),
            "move_users_to": _string(
                "Permission profile ID from list_permission_profiles for its users."
            ),
        },
        ["permission_profile_id"],
        destructive=True,
    ),
    _cap(
        "docusign.create_powerform",
        "Create a PowerForm self-service signing link from a template",
        {"template_id": _template_id_prop(), **_POWERFORM_PROPS},
        ["template_id", "name"],
        destructive=True,
    ),
    _cap(
        "docusign.update_powerform",
        "Change a PowerForm's settings or recipients",
        {"powerform_id": _powerform_id_prop(), **_POWERFORM_PROPS},
        ["powerform_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_powerform",
        "Delete one PowerForm",
        {"powerform_id": _powerform_id_prop()},
        ["powerform_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_powerforms",
        "Delete several PowerForms",
        {
            "powerform_ids": _id_list(
                "PowerForm IDs from list_powerforms.", _powerform_id_prop()
            )
        },
        ["powerform_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.list_powerform_senders",
        "List the users who have created PowerForms",
        {"start_position": _start_position_prop()},
        [],
    ),
    # -- Account settings ---------------------------------------------------
    _cap(
        "docusign.update_account_settings",
        "Change account settings",
        {
            "settings": _object_prop(
                'Settings to change, such as {"allowBulkSend": "true"}.'
            )
        },
        ["settings"],
        destructive=True,
    ),
    _cap(
        "docusign.update_notification_defaults",
        "Change the account's default email notification settings",
        {
            "notification_defaults": _object_prop(
                "Defaults with apiEmailNotifications and emailNotifications."
            )
        },
        ["notification_defaults"],
        destructive=True,
    ),
    _cap(
        "docusign.get_password_rules",
        "Get the account's password rules",
        {},
        [],
    ),
    _cap(
        "docusign.update_password_rules",
        "Change the account's password rules",
        {
            "password_rules": _object_prop(
                "Rules to change, such as minimumPasswordLength and expirePassword."
            )
        },
        ["password_rules"],
        destructive=True,
    ),
    _cap(
        "docusign.get_tab_settings",
        "Get which tab (field) types and features the account allows",
        {},
        [],
    ),
    _cap(
        "docusign.update_tab_settings",
        "Turn tab (field) types and features on or off for the account",
        {
            "tab_settings": _object_prop(
                'Settings to change, such as {"drawTabsEnabled": "true"}.'
            )
        },
        ["tab_settings"],
        destructive=True,
    ),
    _cap(
        "docusign.get_watermark",
        "Get the account's document watermark settings",
        {},
        [],
    ),
    _cap(
        "docusign.update_watermark",
        "Change the account's document watermark",
        dict(_WATERMARK_PROPS),
        [],
        destructive=True,
    ),
    _cap(
        "docusign.get_watermark_preview",
        "Preview a watermark as a base64 image without saving it",
        dict(_WATERMARK_PROPS),
        [],
    ),
    _cap(
        "docusign.get_consumer_disclosure",
        "Get the account's electronic record and signature disclosure",
        {"lang_code": _string("Language code such as en or fr. Omit for the default.")},
        [],
    ),
    _cap(
        "docusign.update_consumer_disclosure",
        "Change the account's electronic record and signature disclosure",
        {
            "lang_code": _string("Language code of the disclosure, such as en."),
            "disclosure": _object_prop(
                "Disclosure fields, such as esignAgreement and companyName."
            ),
            "include_metadata": _boolean("Return setting metadata in the response."),
        },
        ["lang_code", "disclosure"],
        destructive=True,
    ),
    _cap(
        "docusign.list_bcc_email_archives",
        "List the BCC addresses that archive copies of account emails",
        {"count": _count_prop(), "start_position": _start_position_prop()},
        [],
    ),
    _cap(
        "docusign.list_bcc_email_archive_history",
        "List the change history of one BCC email archive",
        {
            "bcc_email_archive_id": _bcc_archive_id_prop(),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        ["bcc_email_archive_id"],
    ),
    _cap(
        "docusign.create_bcc_email_archive",
        "Add a BCC address that receives copies of account emails",
        {"email": _string("Email address that receives the archive copies.")},
        ["email"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_bcc_email_archive",
        "Remove a BCC email archive address",
        {"bcc_email_archive_id": _bcc_archive_id_prop()},
        ["bcc_email_archive_id"],
        destructive=True,
    ),
    _cap(
        "docusign.get_enote_configuration",
        "Get the account's eOriginal eNote integration settings",
        {},
        [],
    ),
    _cap(
        "docusign.update_enote_configuration",
        "Change the account's eOriginal eNote integration settings",
        {
            "organization": _string("eOriginal organization name."),
            "user_name": _string("eOriginal user name."),
            "password": _string("eOriginal password, supplied by the operator."),
            "api_key": _string("eOriginal API key, supplied by the operator."),
            "connect_configured": _boolean("Whether Connect is set up for eNotes."),
            "enote_configured": _boolean("Whether the eNote integration is on."),
        },
        [],
        destructive=True,
    ),
    _cap(
        "docusign.delete_enote_configuration",
        "Remove the account's eOriginal eNote integration",
        {},
        [],
        destructive=True,
    ),
    _cap(
        "docusign.get_envelope_purge_configuration",
        "Get the account's automatic envelope purge settings",
        {},
        [],
    ),
    _cap(
        "docusign.update_envelope_purge_configuration",
        "Change when completed envelopes are automatically purged",
        {
            "purge_envelopes": _boolean("Whether to purge documents automatically."),
            "retention_days": _integer(
                "Days to keep documents before purging.", minimum=0
            ),
            "redact_pii": _boolean("Also redact personal data when purging."),
            "remove_tabs_and_envelope_attachments": _boolean(
                "Also remove tabs and attachments when purging."
            ),
        },
        [],
        destructive=True,
    ),
    _cap(
        "docusign.get_shared_access",
        "List which users share envelopes and templates with each other",
        {
            "item_type": _string(
                "What to report on.", enum=["envelopes", "templates", "folders"]
            ),
            "shared": _string("Comma-separated share states, such as shared_to."),
            "user_ids": _string("Comma-separated user IDs from list_users."),
            "folder_ids": _string("Comma-separated folder IDs from list_folders."),
            "search_text": _string("Filter users by name or email."),
            "envelopes_not_shared_user_status": _string(
                "User status filter for users without shares."
            ),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
    ),
    _cap(
        "docusign.update_shared_access",
        "Change which users share envelopes and templates with each other",
        {
            "shared_access": _objects(
                "Entries, each with user and envelopes or templates."
            ),
            "item_type": _string(
                "What to change.", enum=["envelopes", "templates", "folders"]
            ),
            "user_ids": _string("Comma-separated user IDs from list_users to change."),
            "preserve_existing_shared_access": _boolean(
                "Keep shares that are not listed in the request."
            ),
        },
        ["shared_access"],
        destructive=True,
    ),
    _cap(
        "docusign.list_seal_providers",
        "List the electronic seal providers available to the account",
        {},
        [],
    ),
    _cap(
        "docusign.list_signature_providers",
        "List the standards-based signature providers available to the account",
        {},
        [],
    ),
    _cap(
        "docusign.list_payment_gateway_accounts",
        "List the payment gateways connected for payment tabs",
        {},
        [],
    ),
    _cap(
        "docusign.list_identity_verifications",
        "List the identity verification workflows available to the account",
        {
            "identity_verification_workflow_status": _string(
                "Only workflows with this status, such as active."
            )
        },
        [],
    ),
    _cap(
        "docusign.delete_captive_recipients",
        "Delete stored signatures of embedded (captive) recipients",
        {
            "recipient_part": _string("Part to delete.", enum=["signature"]),
            "captive_recipients": {
                "type": "array",
                "description": "Recipients, each with email, user_name and client_user_id.",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "email": _string("Recipient email address."),
                        "user_name": _string("Recipient name."),
                        "client_user_id": _string("Client user ID set when embedding."),
                    },
                },
            },
        },
        ["recipient_part", "captive_recipients"],
        destructive=True,
    ),
    # -- Connect (webhooks) -------------------------------------------------
    _cap(
        "docusign.list_connect_configurations",
        "List the account's Connect webhook configurations",
        {},
        [],
    ),
    _cap(
        "docusign.get_connect_configuration",
        "Get one Connect webhook configuration",
        {"connect_id": _connect_id_prop()},
        ["connect_id"],
    ),
    _cap(
        "docusign.create_connect_configuration",
        "Create a Connect webhook that publishes envelope events",
        {"configuration": _CONNECT_CONFIGURATION_PROP},
        ["configuration"],
        destructive=True,
    ),
    _cap(
        "docusign.update_connect_configuration",
        "Change a Connect webhook configuration",
        {
            "connect_id": _connect_id_prop(),
            "configuration": _CONNECT_CONFIGURATION_PROP,
        },
        ["connect_id", "configuration"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_connect_configuration",
        "Delete a Connect webhook configuration",
        {"connect_id": _connect_id_prop()},
        ["connect_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_connect_users",
        "List the users whose envelopes a Connect configuration publishes",
        {
            "connect_id": _connect_id_prop(),
            "list_included_users": _boolean("Only users the configuration includes."),
            **_CONNECT_USER_FILTERS,
        },
        ["connect_id"],
    ),
    _cap(
        "docusign.list_connect_all_users",
        "List every user who could be added to a Connect configuration",
        {
            "connect_id": _connect_id_prop(),
            "domain_users_only": _boolean(
                "Only users from the account's claimed domains."
            ),
            **_CONNECT_USER_FILTERS,
        },
        ["connect_id"],
    ),
    _cap(
        "docusign.get_connect_oauth_config",
        "Get the OAuth settings Connect uses to call webhook listeners",
        {},
        [],
    ),
    _cap(
        "docusign.create_connect_oauth_config",
        "Set the OAuth settings Connect uses to call webhook listeners",
        dict(_CONNECT_OAUTH_PROPS),
        ["authorization_server_url", "client_id"],
        destructive=True,
    ),
    _cap(
        "docusign.update_connect_oauth_config",
        "Change the OAuth settings Connect uses to call webhook listeners",
        dict(_CONNECT_OAUTH_PROPS),
        [],
        destructive=True,
    ),
    _cap(
        "docusign.delete_connect_oauth_config",
        "Remove the OAuth settings Connect uses to call webhook listeners",
        {},
        [],
        destructive=True,
    ),
    _cap(
        "docusign.list_connect_secrets",
        "List the HMAC keys that sign Connect messages, without key values",
        {},
        [],
    ),
    _cap(
        "docusign.create_connect_secret",
        "Generate a new HMAC key for signing Connect messages",
        {},
        [],
        destructive=True,
    ),
    _cap(
        "docusign.delete_connect_secret",
        "Delete an HMAC key used to sign Connect messages",
        {"key_id": _string("HMAC key ID from list_connect_secrets.")},
        ["key_id"],
        destructive=True,
    ),
    _cap(
        "docusign.list_connect_logs",
        "List recent Connect delivery logs",
        dict(_LOG_DATE_PROPS),
        [],
    ),
    _cap(
        "docusign.list_connect_failures",
        "List Connect deliveries that failed",
        dict(_LOG_DATE_PROPS),
        [],
    ),
    _cap(
        "docusign.get_connect_log",
        "Get one Connect delivery log",
        {
            "log_id": _connect_log_id_prop(),
            "additional_info": _boolean("Include the delivery debug log."),
        },
        ["log_id"],
    ),
    _cap(
        "docusign.delete_connect_log",
        "Delete one Connect delivery log",
        {"log_id": _connect_log_id_prop()},
        ["log_id"],
        destructive=True,
    ),
    _cap(
        "docusign.delete_connect_logs",
        "Delete all Connect delivery logs",
        {},
        [],
        destructive=True,
    ),
    _cap(
        "docusign.delete_connect_failure",
        "Delete a Connect failure log entry",
        {"failure_id": _string("Failure ID from list_connect_failures, or all.")},
        ["failure_id"],
        destructive=True,
    ),
    _cap(
        "docusign.retry_connect_envelope",
        "Retry failed Connect deliveries for one envelope",
        _env(),
        ["envelope_id"],
        destructive=True,
    ),
    _cap(
        "docusign.retry_connect_envelopes",
        "Retry failed Connect deliveries for several envelopes",
        {
            "envelope_ids": _id_list("Envelope IDs from list_connect_failures."),
            "synchronous": _boolean("Wait for the retries to finish before returning."),
        },
        ["envelope_ids"],
        destructive=True,
    ),
    _cap(
        "docusign.republish_connect_envelopes",
        "Publish past envelopes to a Connect listener again",
        {
            "envelope_ids": _id_list("Envelope IDs from list_envelopes to republish."),
            "configuration": _CONNECT_CONFIGURATION_PROP,
        },
        ["envelope_ids", "configuration"],
        destructive=True,
    ),
    # -- Notary (current user) ----------------------------------------------
    _cap(
        "docusign.get_notary",
        "Get the caller's notary settings",
        {"include_jurisdictions": _boolean("Also return the notary's jurisdictions.")},
        [],
        account=False,
    ),
    _cap(
        "docusign.create_notary",
        "Register the caller as a DocuSign notary",
        {
            "enabled": _boolean("Whether the notary can take notarization requests."),
            "searchable": _boolean("Whether senders can find the notary."),
        },
        [],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.update_notary",
        "Change the caller's notary settings",
        {
            "enabled": _boolean("Whether the notary can take notarization requests."),
            "searchable": _boolean("Whether senders can find the notary."),
        },
        [],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.list_notary_journals",
        "List the caller's notary journal entries",
        {
            "search_text": _string("Filter journal entries by text."),
            "count": _count_prop(),
            "start_position": _start_position_prop(),
        },
        [],
        account=False,
    ),
    _cap(
        "docusign.list_notary_jurisdictions",
        "List the jurisdictions where the caller is a notary",
        {},
        [],
        account=False,
    ),
    _cap(
        "docusign.get_notary_jurisdiction",
        "Get one of the caller's notary jurisdictions",
        {"jurisdiction_id": _jurisdiction_id_prop()},
        ["jurisdiction_id"],
        account=False,
    ),
    _cap(
        "docusign.create_notary_jurisdiction",
        "Add a jurisdiction where the caller is a notary",
        {
            "jurisdiction_id": _string(
                "DocuSign jurisdiction ID, such as 5 for California."
            ),
            **_JURISDICTION_PROPS,
        },
        ["jurisdiction_id"],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.update_notary_jurisdiction",
        "Change one of the caller's notary jurisdictions",
        {"jurisdiction_id": _jurisdiction_id_prop(), **_JURISDICTION_PROPS},
        ["jurisdiction_id"],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.delete_notary_jurisdiction",
        "Remove one of the caller's notary jurisdictions",
        {"jurisdiction_id": _jurisdiction_id_prop()},
        ["jurisdiction_id"],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.get_current_user_password_rules",
        "Get the password rules that apply to the caller",
        {},
        [],
        account=False,
    ),
    # -- Diagnostics and service information --------------------------------
    _cap(
        "docusign.list_request_logs",
        "List the caller's recent API request log entries",
        {},
        [],
        account=False,
    ),
    _cap(
        "docusign.get_request_log",
        "Get one API request log as text, with auth headers and secret fields masked",
        {"request_log_id": _string("Request log ID from list_request_logs.")},
        ["request_log_id"],
        account=False,
    ),
    _cap(
        "docusign.delete_request_logs",
        "Delete all of the caller's API request logs",
        {},
        [],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.get_request_log_settings",
        "Get whether API request logging is on for the caller",
        {},
        [],
        account=False,
    ),
    _cap(
        "docusign.update_request_log_settings",
        "Turn API request logging on or off for the caller",
        {
            "api_request_logging": _boolean("Whether to record API requests."),
            "api_request_log_max_entries": _integer(
                "Most entries to keep, up to 50.", minimum=1, maximum=50
            ),
        },
        [],
        destructive=True,
        account=False,
    ),
    _cap(
        "docusign.get_service_information",
        "Get the DocuSign API versions and build served by this host",
        {},
        [],
        account=False,
    ),
    _cap(
        "docusign.list_api_resources",
        "List the top-level resources of the eSignature REST API",
        {},
        [],
        account=False,
    ),
]

CAPABILITIES.extend(_EXTENDED_CAPABILITIES)
_SCOPE_OPTIONS[0]["capabilities"] = [c["capability_id"] for c in CAPABILITIES]
