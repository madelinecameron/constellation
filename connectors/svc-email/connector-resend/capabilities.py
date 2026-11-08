"""Resend connector capability declarations.

Resend uses a static API key (``re_…``) generated under
https://resend.com/api-keys. The key is created with either "Sending
access" (only ``emails.*`` / ``batch.*``) or "Full access" (also
``domains.*`` / ``audiences.*`` / ``contacts.*`` / ``broadcasts.*``).
Permission scoping is per-key — set at key-creation time on Resend's
side, not negotiated per call — so ``scope_options`` is the lightweight
group view the operator UI uses to summarize what each capability
touches, not OAuth scopes.
"""

_SCOPE_OPTIONS = [
    {
        "scope": "resend_send",
        "label": "Send transactional and batch emails",
        "capabilities": [
            "resend.send_email",
            "resend.send_batch",
            "resend.get_email",
            "resend.cancel_scheduled_email",
            "resend.update_email",
        ],
        "default": True,
    },
    {
        "scope": "resend_sent_read",
        "label": "Read the history of every email the account sent, with attachments",
        "capabilities": [
            "resend.list_emails",
            "resend.list_email_attachments",
            "resend.get_email_attachment",
        ],
        "default": False,
    },
    {
        "scope": "resend_email_share",
        "label": "Create public links that let anyone read a sent or received email",
        "capabilities": ["resend.share_email"],
        "default": False,
    },
    {
        "scope": "resend_receiving",
        "label": "Read inbound emails received on your domains",
        "capabilities": [
            "resend.list_received_emails",
            "resend.get_received_email",
            "resend.list_received_email_attachments",
            "resend.get_received_email_attachment",
        ],
        "default": False,
    },
    {
        "scope": "resend_domains",
        "label": "Manage sending domains and their DNS verification",
        "capabilities": [
            "resend.list_domains",
            "resend.get_domain",
            "resend.create_domain",
            "resend.verify_domain",
            "resend.update_domain",
            "resend.delete_domain",
            "resend.claim_domain",
            "resend.get_domain_claim",
            "resend.verify_domain_claim",
        ],
        "default": False,
    },
    {
        "scope": "resend_audiences",
        "label": "Manage audiences, contacts, segments, topics, and broadcasts",
        "capabilities": [
            "resend.list_audiences",
            "resend.create_audience",
            "resend.list_contacts",
            "resend.create_contact",
            "resend.update_contact",
            "resend.delete_contact",
            "resend.get_contact",
            "resend.list_contact_segments",
            "resend.add_contact_to_segment",
            "resend.remove_contact_from_segment",
            "resend.list_contact_topics",
            "resend.update_contact_topics",
            "resend.create_contact_import",
            "resend.list_contact_imports",
            "resend.get_contact_import",
            "resend.list_contact_properties",
            "resend.get_contact_property",
            "resend.create_contact_property",
            "resend.update_contact_property",
            "resend.delete_contact_property",
            "resend.list_segments",
            "resend.get_segment",
            "resend.create_segment",
            "resend.update_segment",
            "resend.delete_segment",
            "resend.list_segment_contacts",
            "resend.list_topics",
            "resend.get_topic",
            "resend.create_topic",
            "resend.update_topic",
            "resend.delete_topic",
            "resend.list_broadcasts",
            "resend.create_broadcast",
            "resend.send_broadcast",
            "resend.get_broadcast",
            "resend.update_broadcast",
            "resend.delete_broadcast",
            "resend.cancel_broadcast",
            "resend.duplicate_broadcast",
            "resend.list_broadcast_recipients",
            "resend.list_broadcast_clicked_links",
            "resend.get_segment_metrics",
        ],
        "default": False,
    },
    {
        "scope": "resend_inboxes",
        "label": "Read and organize inboxes, threads, labels, drafts, and agent settings",
        "capabilities": [
            "resend.list_inboxes",
            "resend.get_inbox",
            "resend.create_inbox",
            "resend.update_inbox",
            "resend.delete_inbox",
            "resend.get_inbox_agent",
            "resend.update_inbox_agent",
            "resend.list_inbox_labels",
            "resend.create_inbox_label",
            "resend.update_inbox_label",
            "resend.delete_inbox_label",
            "resend.list_inbox_threads",
            "resend.search_inbox_threads",
            "resend.get_inbox_thread",
            "resend.update_inbox_thread",
            "resend.delete_inbox_thread",
            "resend.add_inbox_thread_labels",
            "resend.set_inbox_thread_labels",
            "resend.remove_inbox_thread_label",
            "resend.list_inbox_thread_emails",
            "resend.get_inbox_thread_email",
            "resend.list_inbox_drafts",
            "resend.create_inbox_draft",
            "resend.get_inbox_draft",
            "resend.update_inbox_draft",
            "resend.delete_inbox_draft",
        ],
        "default": False,
    },
    {
        "scope": "resend_inbox_send",
        "label": "Reply to, forward, and send drafts from inboxes",
        "capabilities": [
            "resend.reply_inbox_thread_email",
            "resend.forward_inbox_thread_email",
            "resend.send_inbox_draft",
        ],
        "default": False,
    },
    {
        "scope": "resend_templates",
        "label": "Manage hosted email templates",
        "capabilities": [
            "resend.list_templates",
            "resend.get_template",
            "resend.create_template",
            "resend.update_template",
            "resend.delete_template",
            "resend.publish_template",
            "resend.duplicate_template",
        ],
        "default": False,
    },
    {
        "scope": "resend_webhooks",
        "label": "Manage webhook endpoints and inspect deliveries",
        "capabilities": [
            "resend.list_webhooks",
            "resend.get_webhook",
            "resend.create_webhook",
            "resend.update_webhook",
            "resend.delete_webhook",
            "resend.rotate_webhook_signing_secret",
            "resend.list_webhook_events",
            "resend.get_webhook_event",
            "resend.replay_webhook_event",
            "resend.list_webhook_event_attempts",
        ],
        "default": False,
    },
    {
        "scope": "resend_suppressions",
        "label": "Manage the suppression list of blocked recipients",
        "capabilities": [
            "resend.list_suppressions",
            "resend.get_suppression",
            "resend.add_suppression",
            "resend.remove_suppression",
            "resend.add_suppressions_batch",
            "resend.remove_suppressions_batch",
        ],
        "default": False,
    },
    {
        "scope": "resend_automations",
        "label": "Manage automations and the custom events that trigger them",
        "capabilities": [
            "resend.list_automations",
            "resend.get_automation",
            "resend.create_automation",
            "resend.update_automation",
            "resend.delete_automation",
            "resend.duplicate_automation",
            "resend.stop_automation",
            "resend.list_automation_runs",
            "resend.get_automation_run",
            "resend.list_events",
            "resend.get_event",
            "resend.create_event",
            "resend.update_event",
            "resend.delete_event",
            "resend.send_event",
        ],
        "default": False,
    },
    {
        "scope": "resend_account_read",
        "label": "Read sending metrics, API request logs, and plan usage",
        "capabilities": [
            "resend.get_email_metrics",
            "resend.list_logs",
            "resend.get_log",
            "resend.get_usage",
        ],
        "default": False,
    },
    {
        "scope": "resend_api_keys_read",
        "label": "Read API key names and IDs and the OAuth apps granted access",
        "capabilities": ["resend.list_api_keys", "resend.list_oauth_grants"],
        "default": False,
    },
    {
        "scope": "resend_api_keys_manage",
        "label": "Rename or revoke API keys and OAuth app grants",
        "capabilities": [
            "resend.update_api_key",
            "resend.delete_api_key",
            "resend.revoke_oauth_grant",
        ],
        "default": False,
    },
]


_DOMAIN_ID_PROP = {
    "type": "string",
    "description": "Resend domain ID.",
    "x-enum-from": "resend.list_domains",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_AUDIENCE_ID_PROP = {
    "type": "string",
    "description": "Resend audience ID.",
    "x-enum-from": "resend.list_audiences",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_BROADCAST_ID_PROP = {
    "type": "string",
    "description": "Resend broadcast ID.",
    "x-enum-from": "resend.list_broadcasts",
    "x-enum-value-path": "$.data[*].id",
    "x-enum-label-path": "$.data[*].name",
}

_REGION_ENUM = ["us-east-1", "eu-west-1", "sa-east-1", "ap-northeast-1"]


def _id_prop(
    description: str,
    source: str,
    label_path: str = "$.data[*].name",
    depends_on: list | None = None,
) -> dict:
    prop = {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": label_path,
    }
    if depends_on:
        prop["x-enum-from-args"] = {p: f"$param:{p}" for p in depends_on}
        prop["x-enum-depends-on"] = list(depends_on)
    return prop


_PAGE_PROPS = {
    "limit": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "description": "Maximum number of items to return, from 1 to 100.",
    },
    "after": {
        "type": "string",
        "description": "Return items after this ID, taken from the last item of the previous page.",
    },
    "before": {
        "type": "string",
        "description": "Return items before this ID, taken from the first item of the previous page.",
    },
}

_FORWARD_PAGE_PROPS = {k: _PAGE_PROPS[k] for k in ("limit", "after")}

_EMAIL_ID_PROP = _id_prop(
    "Sent email ID, from list_emails or the send_email response.",
    "resend.list_emails",
    "$.data[*].subject",
)

_RECEIVED_EMAIL_ID_PROP = _id_prop(
    "Received email ID, from list_received_emails.",
    "resend.list_received_emails",
    "$.data[*].subject",
)

_SEGMENT_ID_PROP = _id_prop("Segment ID, from list_segments.", "resend.list_segments")

_TOPIC_ID_PROP = _id_prop("Topic ID, from list_topics.", "resend.list_topics")

_TEMPLATE_ID_PROP = _id_prop(
    "Template ID or alias, from list_templates.", "resend.list_templates"
)

_WEBHOOK_ID_PROP = _id_prop(
    "Webhook ID, from list_webhooks.", "resend.list_webhooks", "$.data[*].endpoint"
)

_WEBHOOK_EVENT_ID_PROP = _id_prop(
    "Webhook event ID, from list_webhook_events for the chosen webhook.",
    "resend.list_webhook_events",
    "$.data[*].type",
    ["webhook_id"],
)

_CONTACT_REF_PROP = _id_prop(
    "Contact ID or email address, from list_contacts.",
    "resend.list_contacts",
    "$.data[*].email",
)

_CONTACT_PROPERTY_ID_PROP = _id_prop(
    "Contact property ID, from list_contact_properties.",
    "resend.list_contact_properties",
    "$.data[*].key",
)

_CONTACT_IMPORT_ID_PROP = _id_prop(
    "Contact import ID, from list_contact_imports or create_contact_import.",
    "resend.list_contact_imports",
    "$.data[*].status",
)

_SUPPRESSION_PROP = _id_prop(
    "Suppression ID or suppressed email address, from list_suppressions.",
    "resend.list_suppressions",
    "$.data[*].email",
)

_LOG_ID_PROP = _id_prop(
    "API request log ID, from list_logs.", "resend.list_logs", "$.data[*].endpoint"
)

_AUTOMATION_ID_PROP = _id_prop(
    "Automation ID, from list_automations.", "resend.list_automations"
)

_AUTOMATION_RUN_ID_PROP = _id_prop(
    "Automation run ID, from list_automation_runs for the chosen automation.",
    "resend.list_automation_runs",
    "$.data[*].status",
    ["automation_id"],
)

_EVENT_PROP = _id_prop(
    "Event ID or event name, from list_events.", "resend.list_events"
)

_API_KEY_ID_PROP = _id_prop("API key ID, from list_api_keys.", "resend.list_api_keys")

_OAUTH_GRANT_ID_PROP = _id_prop(
    "OAuth grant ID, from list_oauth_grants.",
    "resend.list_oauth_grants",
    "$.data[*].client.name",
)

_ATTACHMENT_ID_DESC = "Attachment ID, from the attachment list for the chosen email."

_EMAIL_LIST_PROP = {
    "type": "array",
    "items": {"type": "string", "format": "email"},
}

_DOMAIN_SETTINGS_PROPS = {
    "open_tracking": {
        "type": "boolean",
        "description": "Track opens of each email sent from this domain.",
    },
    "click_tracking": {
        "type": "boolean",
        "description": "Track link clicks in HTML emails sent from this domain.",
    },
    "tls": {
        "type": "string",
        "enum": ["opportunistic", "enforced"],
        "description": "Enforced refuses delivery without TLS; opportunistic falls back to plain.",
    },
    "capabilities": {
        "type": "object",
        "description": "Turn sending and receiving on or off. At least one must stay enabled.",
        "properties": {
            "sending": {
                "type": "string",
                "enum": ["enabled", "disabled"],
                "description": "Whether the domain can send email.",
            },
            "receiving": {
                "type": "string",
                "enum": ["enabled", "disabled"],
                "description": "Whether the domain can receive email.",
            },
        },
    },
    "tracking_subdomain": {
        "type": "string",
        "description": "Subdomain used for open and click tracking links, e.g. links.",
    },
}

_CUSTOM_RETURN_PATH_PROP = {
    "type": "string",
    "description": "Subdomain for the Return-Path address. Defaults to send.",
}

_TEMPLATE_PROPS = {
    "name": {"type": "string", "description": "Display name for the template."},
    "alias": {
        "type": "string",
        "description": "Stable alias you can use in place of the template ID.",
    },
    "from": {
        "type": "string",
        "description": "Default sender, e.g. 'Acme <hello@mail.acme.com>'. Domain must be verified.",
    },
    "subject": {"type": "string", "description": "Default subject line."},
    "reply_to": {
        **_EMAIL_LIST_PROP,
        "description": "Default reply-to addresses.",
    },
    "html": {
        "type": "string",
        "description": "HTML body. Reference variables as {{{NAME}}}.",
    },
    "text": {
        "type": "string",
        "description": "Plain text version for clients without HTML. Uses the same variables.",
    },
    "variables": {
        "type": "array",
        "description": "Variables the template accepts.",
        "items": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Variable name."},
                "type": {
                    "type": "string",
                    "enum": ["string", "number", "boolean", "object", "list"],
                    "description": "Variable value type.",
                },
                "fallback_value": {
                    "description": "Value used when the variable is not supplied.",
                },
            },
            "required": ["key", "type"],
        },
    },
}

_TOPIC_SUBSCRIPTIONS_PROP = {
    "type": "array",
    "description": "Topic subscriptions to set, each a topic ID from list_topics plus opt_in or opt_out.",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Topic ID, from list_topics."},
            "subscription": {
                "type": "string",
                "enum": ["opt_in", "opt_out"],
                "description": "Whether the contact receives this topic.",
            },
        },
        "required": ["id", "subscription"],
    },
}

_SEGMENT_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Segment IDs to add the contacts to, from list_segments.",
}

_AUTOMATION_STEP_TYPES = [
    "trigger",
    "send_email",
    "delay",
    "wait_for_event",
    "condition",
    "contact_update",
    "contact_delete",
    "add_to_segment",
]

_AUTOMATION_STEPS_PROP = {
    "type": "array",
    "minItems": 1,
    "maxItems": 150,
    "description": "Workflow steps. Must include one trigger step.",
    "items": {
        "type": "object",
        "properties": {
            "key": {
                "type": "string",
                "description": "Unique step key, referenced by connections.",
            },
            "type": {
                "type": "string",
                "enum": _AUTOMATION_STEP_TYPES,
                "description": "Step kind.",
            },
            "config": {
                "type": "object",
                "description": "Step settings, shaped per step type as in the Resend docs.",
            },
        },
        "required": ["key", "type", "config"],
    },
}

_AUTOMATION_CONNECTIONS_PROP = {
    "type": "array",
    "description": "Edges between steps, by step key.",
    "items": {
        "type": "object",
        "properties": {
            "from": {"type": "string", "description": "Key of the source step."},
            "to": {"type": "string", "description": "Key of the target step."},
            "type": {
                "type": "string",
                "enum": [
                    "default",
                    "condition_met",
                    "condition_not_met",
                    "timeout",
                    "event_received",
                ],
                "description": "Which outcome of the source step follows this edge.",
            },
        },
        "required": ["from", "to"],
    },
}

_EMAIL_METRICS = [
    "received",
    "delivered",
    "complained",
    "suppressed",
    "bounced",
    "bounced_transient",
    "bounced_permanent",
    "bounced_undetermined",
    "opened",
    "clicked",
    "unsubscribed",
    "delivery_delayed",
    "failed",
    "sent",
    "unique_opened",
    "unique_clicked",
    "delivery_rate",
    "open_rate",
    "click_rate",
    "bounce_rate",
    "complaint_rate",
    "unsubscribe_rate",
]


_INBOX_ID_PROP = _id_prop(
    "Inbox ID or inbox email address, from list_inboxes.",
    "resend.list_inboxes",
    "$.data[*].email_address",
)

_INBOX_LABEL_ID_PROP = _id_prop(
    "Label ID, from list_inbox_labels for the chosen inbox.",
    "resend.list_inbox_labels",
    "$.data[*].name",
    ["inbox_id"],
)

_INBOX_THREAD_ID_PROP = _id_prop(
    "Thread ID, from list_inbox_threads for the chosen inbox.",
    "resend.list_inbox_threads",
    "$.data[*].subject",
    ["inbox_id"],
)

_INBOX_EMAIL_ID_PROP = _id_prop(
    "Email ID, from list_inbox_thread_emails for the chosen thread.",
    "resend.list_inbox_thread_emails",
    "$.data[*].subject",
    ["inbox_id", "thread_id"],
)

_INBOX_DRAFT_ID_PROP = _id_prop(
    "Draft ID, from list_inbox_drafts for the chosen inbox.",
    "resend.list_inbox_drafts",
    "$.data[*].subject",
    ["inbox_id"],
)

_INBOX_FOLDERS = ["inbox", "archive", "spam", "sent", "trash"]

_INBOX_LABEL_IDS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Label IDs, from list_inbox_labels for the chosen inbox.",
}

_INBOX_THREAD_FILTER_PROPS = {
    "folders": {
        "type": "array",
        "items": {"type": "string", "enum": _INBOX_FOLDERS},
        "description": "Only threads with an email in one of these folders. Defaults to inbox.",
    },
    "labels": {
        **_INBOX_LABEL_IDS_PROP,
        "maxItems": 50,
        "description": "Only threads with any of these label IDs, from list_inbox_labels.",
    },
    "read": {
        "type": "boolean",
        "description": "True for fully read threads, false for threads with an unread email.",
    },
}


def _address_list(description: str, max_items: int = 50) -> dict:
    return {
        "type": "array",
        "items": {"type": "string"},
        "maxItems": max_items,
        "description": description,
    }


_EMAIL_HEADERS_PROP = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Custom headers. In-Reply-To, References, and Reply-To are set by Resend.",
}

_SEND_ATTACHMENTS_PROP = {
    "type": "array",
    "description": "Files to attach, each with base64 content or a public URL path. 25 MB total.",
    "items": {
        "type": "object",
        "properties": {
            "filename": {
                "type": "string",
                "description": "File name shown to the recipient.",
            },
            "content": {
                "type": "string",
                "description": "Base64-encoded file body. Alternative to path.",
            },
            "path": {
                "type": "string",
                "format": "uri",
                "description": "Public URL Resend fetches at send time. Alternative to content.",
            },
            "content_type": {
                "type": "string",
                "description": "MIME type. Derived from the filename when omitted.",
            },
            "content_id": {
                "type": "string",
                "description": "Content ID for inline images referenced as cid:ID in the HTML.",
            },
        },
    },
}

_DRAFT_ATTACHMENTS_PROP = {
    "type": "array",
    "description": "Files stored on the draft. Replaces any existing attachments. 25 MB total.",
    "items": {
        "type": "object",
        "properties": {
            "filename": {
                "type": "string",
                "description": "File name shown to the recipient.",
            },
            "content": {"type": "string", "description": "Base64-encoded file body."},
            "content_type": {
                "type": "string",
                "description": "MIME type, e.g. application/pdf.",
            },
        },
        "required": ["filename", "content", "content_type"],
    },
}

_SEND_IDEMPOTENCY_PROP = {
    "type": "string",
    "minLength": 1,
    "maxLength": 256,
    "description": "Unique key you choose. A retry with it within 24 hours does not send twice.",
}

_INBOX_SEND_SUBJECT_PROP = {
    "type": "string",
    "minLength": 1,
    "maxLength": 2000,
    "description": "Subject line. Defaults to the thread subject with a Re: or Fwd: prefix.",
}

_DRAFT_PROPS = {
    "to": _address_list("Recipients, as email or 'Name <email>'."),
    "cc": _address_list("CC recipients, as email or 'Name <email>'."),
    "bcc": _address_list("BCC recipients, as email or 'Name <email>'."),
    "subject": {
        "type": ["string", "null"],
        "maxLength": 2000,
        "description": "Subject line, without line breaks.",
    },
    "html": {
        "type": ["string", "null"],
        "description": "Message as HTML. Add text too for clients without HTML.",
    },
    "text": {
        "type": ["string", "null"],
        "description": "Message as plain text, shown by clients without HTML.",
    },
    "attachments": _DRAFT_ATTACHMENTS_PROP,
}

_EMAIL_CONTENT_RULES = [
    {
        "required": ["from", "subject"],
        "not": {"required": ["template"]},
        "anyOf": [{"required": ["html"]}, {"required": ["text"]}],
    },
    {
        "required": ["template"],
        "not": {"anyOf": [{"required": ["html"]}, {"required": ["text"]}]},
    },
]

_SEGMENT_METRICS = ["all_contacts", "subscribers", "unsubscribers"]


CAPABILITIES = [
    # -- Domains -------------------------------------------------------------
    {
        "capability_id": "resend.list_domains",
        "provider": "resend",
        "description": (
            "List sending domains and their verification status. Resolver "
            "feed for every domain_id parameter."
        ),
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_domain",
        "provider": "resend",
        "description": (
            "Fetch one domain plus its DNS record state. Use for "
            '"why won\'t my email send" triage.'
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _DOMAIN_ID_PROP},
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_domain",
        "provider": "resend",
        "description": (
            "Register a new sending domain. The operator still needs to "
            "publish the returned DNS records before sends will succeed. "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "FQDN, e.g. mail.example.com.",
                },
                "region": {
                    "type": "string",
                    "enum": _REGION_ENUM,
                    "default": "us-east-1",
                    "description": "Resend region the domain is anchored to.",
                },
                "custom_return_path": _CUSTOM_RETURN_PATH_PROP,
                **_DOMAIN_SETTINGS_PROPS,
            },
            "required": ["name"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.verify_domain",
        "provider": "resend",
        "description": (
            "Re-trigger DNS verification after the operator publishes "
            "SPF/DKIM/DMARC records."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": _DOMAIN_ID_PROP,
            },
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Emails --------------------------------------------------------------
    {
        "capability_id": "resend.send_email",
        "provider": "resend",
        "description": (
            "Send a single transactional email. The from-address's domain "
            "must be a verified sending domain (see list_domains). "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from": {
                    "type": "string",
                    "description": (
                        "RFC 5322 address. Local part is free; domain must "
                        "be verified. e.g. 'Acme <hello@mail.acme.com>'."
                    ),
                },
                "to": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                    "minItems": 1,
                    "maxItems": 50,
                },
                "cc": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                    "maxItems": 50,
                },
                "bcc": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                    "maxItems": 50,
                },
                "reply_to": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                },
                "subject": {"type": "string", "maxLength": 998},
                "html": {
                    "type": "string",
                    "description": "HTML body. Pair with text for a multipart message.",
                },
                "text": {
                    "type": "string",
                    "description": "Plain text body. Pair with html for a multipart message.",
                },
                "headers": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "tags": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "value": {"type": "string"},
                        },
                    },
                },
                "attachments": {
                    "type": "array",
                    "maxItems": 40,
                    "items": {
                        "type": "object",
                        "properties": {
                            "filename": {"type": "string"},
                            "content": {
                                "type": "string",
                                "description": "Base64-encoded body. Alternative to path.",
                            },
                            "content_type": {"type": "string"},
                            "path": {
                                "type": "string",
                                "format": "uri",
                                "description": "Public URL Resend fetches at send time. Alternative to content.",
                            },
                            "content_id": {
                                "type": "string",
                                "description": "Content ID for inline images referenced as cid:ID in the HTML.",
                            },
                        },
                    },
                },
                "scheduled_at": {
                    "type": "string",
                    "description": (
                        "ISO-8601 time or natural language like 'in 1 hour'. "
                        "Up to 30 days out."
                    ),
                },
                "template": {
                    "type": "object",
                    "description": "Published template from list_templates. Its from and subject defaults apply.",
                    "properties": {
                        "id": _TEMPLATE_ID_PROP,
                        "variables": {
                            "type": "object",
                            "description": "Values for the template variables, keyed by variable name.",
                        },
                    },
                    "required": ["id"],
                },
                "topic_id": {
                    **_TOPIC_ID_PROP,
                    "description": "Topic to scope the email to; opted-out contacts are skipped.",
                },
                "idempotency_key": {
                    "type": "string",
                    "maxLength": 256,
                    "description": (
                        "Retrying with the same key returns the original "
                        "email's ID rather than creating a duplicate."
                    ),
                },
            },
            "required": ["to"],
            "anyOf": _EMAIL_CONTENT_RULES,
        },
        "required_scopes": ["resend_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.send_batch",
        "provider": "resend",
        "description": ("Send up to 100 emails in one call (transactional fan-out). "),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emails": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "from": {"type": "string"},
                            "to": {
                                "type": "array",
                                "items": {"type": "string", "format": "email"},
                            },
                            "subject": {"type": "string"},
                            "html": {"type": "string"},
                            "text": {"type": "string"},
                            "headers": {
                                "type": "object",
                                "additionalProperties": {"type": "string"},
                            },
                            "tags": {"type": "array"},
                            "cc": _EMAIL_LIST_PROP,
                            "bcc": _EMAIL_LIST_PROP,
                            "reply_to": _EMAIL_LIST_PROP,
                            "scheduled_at": {"type": "string"},
                            "template": {"type": "object"},
                            "topic_id": {"type": "string"},
                        },
                        "required": ["to"],
                        "anyOf": _EMAIL_CONTENT_RULES,
                    },
                },
                "idempotency_key": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Retrying with the same key returns the original batch instead of resending.",
                },
            },
            "required": ["emails"],
        },
        "required_scopes": ["resend_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_email",
        "provider": "resend",
        "description": (
            "Look up a sent email by ID. Includes deliverability state "
            "(last_event captures bounce/complaint signals)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": {
                    "type": "string",
                    "description": "Email ID returned from send_email or send_batch.",
                }
            },
            "required": ["email_id"],
        },
        "required_scopes": ["resend_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.cancel_scheduled_email",
        "provider": "resend",
        "description": ("Cancel a scheduled email before it fires."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": {
                    "type": "string",
                    "description": "Email ID returned from send_email.",
                },
            },
            "required": ["email_id"],
        },
        "required_scopes": ["resend_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Audiences -----------------------------------------------------------
    {
        "capability_id": "resend.list_audiences",
        "provider": "resend",
        "description": (
            "List audiences (subscriber lists). Resolver feed for every "
            "audience_id parameter."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_audience",
        "provider": "resend",
        "description": (
            "Create a new audience (subscriber list). Resend now prefers "
            "segments; see create_segment."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
            },
            "required": ["name"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Contacts ------------------------------------------------------------
    {
        "capability_id": "resend.list_contacts",
        "provider": "resend",
        "description": (
            "List contacts, optionally limited to one legacy audience. "
            "Resolver feed for contact_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences. Omit to list all contacts.",
                },
                **_PAGE_PROPS,
            },
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_contact",
        "provider": "resend",
        "description": "Create a contact, optionally inside a legacy audience.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences. Omit for a global contact.",
                },
                "email": {"type": "string", "format": "email"},
                "first_name": {"type": "string"},
                "last_name": {"type": "string"},
                "unsubscribed": {"type": "boolean", "default": False},
                "properties": {
                    "type": "object",
                    "description": "Custom property values keyed by property key, from list_contact_properties.",
                },
                "segment_ids": _SEGMENT_IDS_PROP,
                "topics": _TOPIC_SUBSCRIPTIONS_PROP,
            },
            "required": ["email"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_contact",
        "provider": "resend",
        "description": ("Update or unsubscribe a contact."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences. Omit for a global contact.",
                },
                "contact_id": {
                    "type": "string",
                    "description": "Contact ID or the contact's email address.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New email address for the contact.",
                },
                "first_name": {"type": "string"},
                "last_name": {"type": "string"},
                "unsubscribed": {"type": "boolean"},
                "properties": {
                    "type": "object",
                    "description": "Custom property values keyed by property key, from list_contact_properties.",
                },
            },
            "required": ["contact_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_contact",
        "provider": "resend",
        "description": ("Delete a contact, globally or from one audience."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences. Omit for a global contact.",
                },
                "contact_id": {
                    "type": "string",
                    "description": "Contact ID or email address, from list_contacts.",
                },
            },
            "required": ["contact_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Broadcasts ----------------------------------------------------------
    {
        "capability_id": "resend.list_broadcasts",
        "provider": "resend",
        "description": ("List broadcasts (campaigns). Resolver feed for broadcast_id."),
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_broadcast",
        "provider": "resend",
        "description": (
            "Create a broadcast targeting a segment (or legacy audience). "
            "Set send to true to send it right away."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": {
                    **_SEGMENT_ID_PROP,
                    "description": "Segment to send to, from list_segments. Use this or audience_id.",
                },
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences. Use this or segment_id.",
                },
                "from": {
                    "type": "string",
                    "description": (
                        "RFC 5322 address. Domain must be a verified "
                        "sending domain (see list_domains)."
                    ),
                },
                "subject": {"type": "string"},
                "html": {"type": "string"},
                "text": {"type": "string"},
                "name": {
                    "type": "string",
                    "description": "Internal label for the broadcast.",
                },
                "reply_to": {
                    "type": "array",
                    "items": {"type": "string", "format": "email"},
                },
                "preview_text": {
                    "type": "string",
                    "description": "Inbox preview text shown after the subject.",
                },
                "topic_id": {
                    **_TOPIC_ID_PROP,
                    "description": "Topic to scope the broadcast to, from list_topics.",
                },
                "send": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send right away instead of saving a draft.",
                },
                "scheduled_at": {
                    "type": "string",
                    "description": "When to send if send is true. ISO-8601 or text like 'in 1 hour'.",
                },
            },
            "required": ["from", "subject"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.send_broadcast",
        "provider": "resend",
        "description": ("Send (or schedule) a draft broadcast."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "scheduled_at": {
                    "type": "string",
                    "description": (
                        "ISO-8601 timestamp or Resend natural-language "
                        "string ('in 1 hour'). Omit to send immediately."
                    ),
                },
            },
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- API keys ------------------------------------------------------------
    {
        "capability_id": "resend.list_api_keys",
        "provider": "resend",
        "description": (
            "List API keys on the account (read-only). Returns IDs and "
            "names only; secret values are scrubbed."
        ),
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_api_keys_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Domains (management) ------------------------------------------------
    {
        "capability_id": "resend.update_domain",
        "provider": "resend",
        "description": "Change tracking, TLS, or send/receive settings on a domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _DOMAIN_ID_PROP, **_DOMAIN_SETTINGS_PROPS},
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_domain",
        "provider": "resend",
        "description": "Delete a sending domain. Sends from it stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"domain_id": _DOMAIN_ID_PROP},
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.claim_domain",
        "provider": "resend",
        "description": (
            "Start claiming a domain another Resend account verified. Returns "
            "a TXT record to publish."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Domain to claim, e.g. mail.example.com.",
                },
                "region": {
                    "type": "string",
                    "enum": _REGION_ENUM,
                    "description": "Resend region the domain is anchored to.",
                },
                "custom_return_path": _CUSTOM_RETURN_PATH_PROP,
                "open_tracking": _DOMAIN_SETTINGS_PROPS["open_tracking"],
                "click_tracking": _DOMAIN_SETTINGS_PROPS["click_tracking"],
                "tracking_subdomain": _DOMAIN_SETTINGS_PROPS["tracking_subdomain"],
            },
            "required": ["name"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_domain_claim",
        "provider": "resend",
        "description": "Check the status of a domain claim and its TXT record.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": {
                    **_DOMAIN_ID_PROP,
                    "description": "Placeholder domain ID returned by claim_domain.",
                },
            },
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.verify_domain_claim",
        "provider": "resend",
        "description": "Verify the claim TXT record and move the domain to this account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain_id": {
                    **_DOMAIN_ID_PROP,
                    "description": "Placeholder domain ID returned by claim_domain.",
                },
            },
            "required": ["domain_id"],
        },
        "required_scopes": ["resend_domains"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Emails (history) ----------------------------------------------------
    {
        "capability_id": "resend.list_emails",
        "provider": "resend",
        "description": "List sent emails, newest first. Resolver feed for email_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_sent_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_email",
        "provider": "resend",
        "description": "Reschedule a scheduled email.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": _EMAIL_ID_PROP,
                "scheduled_at": {
                    "type": "string",
                    "description": "New send time. ISO-8601 or text like 'in 1 hour'.",
                },
            },
            "required": ["email_id", "scheduled_at"],
        },
        "required_scopes": ["resend_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.share_email",
        "provider": "resend",
        "description": (
            "Create a public link to view a sent or received email. Anyone "
            "with the link can read it until it expires."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": {
                    **_EMAIL_ID_PROP,
                    "description": "Sent or received email ID, from list_emails or list_received_emails.",
                },
                "expires_in": {
                    "type": "string",
                    "description": "How long the link lasts, like 10m or 1 day. Defaults to and caps at 48h.",
                },
            },
            "required": ["email_id"],
        },
        "required_scopes": ["resend_email_share"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_email_attachments",
        "provider": "resend",
        "description": "List attachments of a sent email with short-lived download URLs.",
        "parameter_schema": {
            "type": "object",
            "properties": {"email_id": _EMAIL_ID_PROP, **_PAGE_PROPS},
            "required": ["email_id"],
        },
        "required_scopes": ["resend_sent_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_email_attachment",
        "provider": "resend",
        "description": "Get one attachment of a sent email, including its download URL.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": _EMAIL_ID_PROP,
                "attachment_id": _id_prop(
                    _ATTACHMENT_ID_DESC,
                    "resend.list_email_attachments",
                    "$.data[*].filename",
                    ["email_id"],
                ),
            },
            "required": ["email_id", "attachment_id"],
        },
        "required_scopes": ["resend_sent_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_email_metrics",
        "provider": "resend",
        "description": (
            "Get delivery, open, click, and bounce metrics over a date range, "
            "optionally broken down."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": {
                    "type": "string",
                    "description": "Start of the range as an ISO 8601 date or datetime.",
                },
                "end_date": {
                    "type": "string",
                    "description": "End of the range as an ISO 8601 date or datetime.",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone for period buckets, e.g. America/New_York.",
                },
                "granularity": {
                    "type": "string",
                    "enum": ["hourly", "daily", "weekly", "monthly"],
                    "description": "Bucket size when period is a dimension.",
                },
                "metrics": {
                    "type": "array",
                    "items": {"type": "string", "enum": _EMAIL_METRICS},
                    "description": "Metrics to include. Defaults to all.",
                },
                "dimensions": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["period", "domain", "email", "broadcast"],
                    },
                    "description": "Break results down by these. email and broadcast can't be combined.",
                },
                "domain_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Limit to these domain IDs, from list_domains.",
                },
                "email_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Limit to these email IDs, from list_emails.",
                },
                "broadcast_ids": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Limit to these broadcast IDs, from list_broadcasts.",
                },
            },
        },
        "required_scopes": ["resend_account_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Receiving -----------------------------------------------------------
    {
        "capability_id": "resend.list_received_emails",
        "provider": "resend",
        "description": "List inbound emails received on your domains.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_receiving"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_received_email",
        "provider": "resend",
        "description": "Get one received email with its body, headers, and attachment list.",
        "parameter_schema": {
            "type": "object",
            "properties": {"email_id": _RECEIVED_EMAIL_ID_PROP},
            "required": ["email_id"],
        },
        "required_scopes": ["resend_receiving"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_received_email_attachments",
        "provider": "resend",
        "description": "List attachments of a received email with download URLs.",
        "parameter_schema": {
            "type": "object",
            "properties": {"email_id": _RECEIVED_EMAIL_ID_PROP, **_PAGE_PROPS},
            "required": ["email_id"],
        },
        "required_scopes": ["resend_receiving"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_received_email_attachment",
        "provider": "resend",
        "description": "Get one attachment of a received email, including its download URL.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": _RECEIVED_EMAIL_ID_PROP,
                "attachment_id": _id_prop(
                    _ATTACHMENT_ID_DESC,
                    "resend.list_received_email_attachments",
                    "$.data[*].filename",
                    ["email_id"],
                ),
            },
            "required": ["email_id", "attachment_id"],
        },
        "required_scopes": ["resend_receiving"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Contacts (global) ---------------------------------------------------
    {
        "capability_id": "resend.get_contact",
        "provider": "resend",
        "description": "Get one contact with its custom properties.",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_id": _CONTACT_REF_PROP},
            "required": ["contact_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_contact_segments",
        "provider": "resend",
        "description": "List the segments a contact belongs to.",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_id": _CONTACT_REF_PROP, **_PAGE_PROPS},
            "required": ["contact_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.add_contact_to_segment",
        "provider": "resend",
        "description": "Add a contact to a segment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _CONTACT_REF_PROP,
                "segment_id": _SEGMENT_ID_PROP,
            },
            "required": ["contact_id", "segment_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.remove_contact_from_segment",
        "provider": "resend",
        "description": "Remove a contact from a segment. The contact itself is kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _CONTACT_REF_PROP,
                "segment_id": _SEGMENT_ID_PROP,
            },
            "required": ["contact_id", "segment_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_contact_topics",
        "provider": "resend",
        "description": "List a contact's topic subscriptions (opt_in or opt_out).",
        "parameter_schema": {
            "type": "object",
            "properties": {"contact_id": _CONTACT_REF_PROP, **_PAGE_PROPS},
            "required": ["contact_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_contact_topics",
        "provider": "resend",
        "description": "Opt a contact in or out of topics.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": _CONTACT_REF_PROP,
                "topics": {**_TOPIC_SUBSCRIPTIONS_PROP, "minItems": 1},
            },
            "required": ["contact_id", "topics"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_contact_import",
        "provider": "resend",
        "description": "Bulk import contacts from CSV text. Runs async; poll get_contact_import.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "csv": {
                    "type": "string",
                    "maxLength": 5000000,
                    "description": "CSV contents with a header row, up to 5 MB.",
                },
                "column_map": {
                    "type": "object",
                    "description": "Maps email, first_name, last_name, unsubscribed, properties to CSV columns.",
                },
                "on_conflict": {
                    "type": "string",
                    "enum": ["upsert", "skip"],
                    "description": "What to do when a contact already exists.",
                },
                "segment_ids": _SEGMENT_IDS_PROP,
                "topics": _TOPIC_SUBSCRIPTIONS_PROP,
            },
            "required": ["csv"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_contact_imports",
        "provider": "resend",
        "description": "List contact import jobs and their counts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["queued", "in_progress", "completed", "failed"],
                    "description": "Only return imports in this state.",
                },
                **_PAGE_PROPS,
            },
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_contact_import",
        "provider": "resend",
        "description": "Get the status and created/updated/failed counts of an import.",
        "parameter_schema": {
            "type": "object",
            "properties": {"import_id": _CONTACT_IMPORT_ID_PROP},
            "required": ["import_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Contact properties --------------------------------------------------
    {
        "capability_id": "resend.list_contact_properties",
        "provider": "resend",
        "description": "List custom contact properties. Resolver feed for property_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_contact_property",
        "provider": "resend",
        "description": "Get one custom contact property.",
        "parameter_schema": {
            "type": "object",
            "properties": {"property_id": _CONTACT_PROPERTY_ID_PROP},
            "required": ["property_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_contact_property",
        "provider": "resend",
        "description": "Define a custom contact property usable in templates and segments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Property key, e.g. company_name.",
                },
                "type": {
                    "type": "string",
                    "enum": ["string", "number"],
                    "description": "Value type of the property.",
                },
                "fallback_value": {
                    "type": ["string", "number"],
                    "description": "Value used when a contact has none set.",
                },
            },
            "required": ["key", "type"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_contact_property",
        "provider": "resend",
        "description": "Change the fallback value of a custom contact property.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "property_id": _CONTACT_PROPERTY_ID_PROP,
                "fallback_value": {
                    "type": ["string", "number"],
                    "description": "New value used when a contact has none set.",
                },
            },
            "required": ["property_id", "fallback_value"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_contact_property",
        "provider": "resend",
        "description": "Delete a custom contact property and its values on every contact.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"property_id": _CONTACT_PROPERTY_ID_PROP},
            "required": ["property_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Segments ------------------------------------------------------------
    {
        "capability_id": "resend.list_segments",
        "provider": "resend",
        "description": "List contact segments. Resolver feed for segment_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_segment",
        "provider": "resend",
        "description": "Get one segment with its filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {"segment_id": _SEGMENT_ID_PROP},
            "required": ["segment_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_segment",
        "provider": "resend",
        "description": "Create a contact segment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Shown in the dashboard and segment pickers, e.g. Trial users.",
                },
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience the segment belongs to, from list_audiences.",
                },
                "filter": {
                    "type": "object",
                    "description": "Filter conditions, shaped as in the Resend segments docs.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_segment",
        "provider": "resend",
        "description": "Rename a segment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "segment_id": _SEGMENT_ID_PROP,
                "name": {
                    "type": "string",
                    "description": "Replaces the name shown in the dashboard, e.g. Trial users.",
                },
            },
            "required": ["segment_id", "name"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_segment",
        "provider": "resend",
        "description": "Delete a segment. Its contacts are kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"segment_id": _SEGMENT_ID_PROP},
            "required": ["segment_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_segment_contacts",
        "provider": "resend",
        "description": "List the contacts in a segment.",
        "parameter_schema": {
            "type": "object",
            "properties": {"segment_id": _SEGMENT_ID_PROP, **_PAGE_PROPS},
            "required": ["segment_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_segment_metrics",
        "provider": "resend",
        "description": (
            "Get contact, subscriber, and unsubscriber counts for the account "
            "or per segment. Private beta upstream."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "metrics": {
                    "type": "array",
                    "items": {"type": "string", "enum": _SEGMENT_METRICS},
                    "description": "Counts to include. Omit for all.",
                },
                "dimensions": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["segment"]},
                    "description": "Set to segment to get one row per segment.",
                },
                "segment_ids": {
                    **_SEGMENT_IDS_PROP,
                    "description": "Limit the counts to these segment IDs, from list_segments.",
                },
            },
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Topics --------------------------------------------------------------
    {
        "capability_id": "resend.list_topics",
        "provider": "resend",
        "description": "List subscription topics. Resolver feed for topic_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_topic",
        "provider": "resend",
        "description": "Get one subscription topic.",
        "parameter_schema": {
            "type": "object",
            "properties": {"topic_id": _TOPIC_ID_PROP},
            "required": ["topic_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_topic",
        "provider": "resend",
        "description": "Create a subscription topic contacts can opt in or out of.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Shown to contacts on the preference page, e.g. Product updates.",
                },
                "default_subscription": {
                    "type": "string",
                    "enum": ["opt_in", "opt_out"],
                    "description": "Subscription state for contacts who have not chosen.",
                },
                "description": {
                    "type": "string",
                    "description": "Description shown on the preference page.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["public", "private"],
                    "description": "Public topics appear on the unsubscribe page.",
                },
            },
            "required": ["name", "default_subscription"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_topic",
        "provider": "resend",
        "description": "Update a topic's name, description, or visibility.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "topic_id": _TOPIC_ID_PROP,
                "name": {
                    "type": "string",
                    "description": "Replaces the name contacts see on the preference page.",
                },
                "description": {
                    "type": "string",
                    "description": "Description shown on the preference page.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["public", "private"],
                    "description": "Public topics appear on the unsubscribe page.",
                },
            },
            "required": ["topic_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_topic",
        "provider": "resend",
        "description": "Delete a subscription topic.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"topic_id": _TOPIC_ID_PROP},
            "required": ["topic_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Broadcasts (management) ---------------------------------------------
    {
        "capability_id": "resend.get_broadcast",
        "provider": "resend",
        "description": "Get one broadcast with its content and send status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP},
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_broadcast",
        "provider": "resend",
        "description": "Edit a draft broadcast.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "name": {
                    "type": "string",
                    "description": "Internal label for the broadcast.",
                },
                "segment_id": {
                    **_SEGMENT_ID_PROP,
                    "description": "Segment to send to, from list_segments.",
                },
                "audience_id": {
                    **_AUDIENCE_ID_PROP,
                    "description": "Legacy audience ID, from list_audiences.",
                },
                "from": {
                    "type": "string",
                    "description": "Sender address. Domain must be verified (see list_domains).",
                },
                "subject": {
                    "type": "string",
                    "description": "Shown in the recipient's inbox, e.g. Our spring release.",
                },
                "reply_to": {
                    **_EMAIL_LIST_PROP,
                    "description": "Where recipient replies go instead of the from address.",
                },
                "preview_text": {
                    "type": "string",
                    "description": "Inbox preview text shown after the subject.",
                },
                "html": {
                    "type": "string",
                    "description": "Message as HTML. Add text too for clients without HTML.",
                },
                "text": {
                    "type": "string",
                    "description": "Message as plain text, shown by clients without HTML.",
                },
                "topic_id": {
                    **_TOPIC_ID_PROP,
                    "description": "Topic to scope the broadcast to, from list_topics.",
                },
            },
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_broadcast",
        "provider": "resend",
        "description": "Delete a draft broadcast.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP},
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.cancel_broadcast",
        "provider": "resend",
        "description": "Cancel a scheduled broadcast before it sends.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP},
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.duplicate_broadcast",
        "provider": "resend",
        "description": "Copy a broadcast into a new draft.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP},
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_broadcast_recipients",
        "provider": "resend",
        "description": "List recipients of a sent broadcast by event, e.g. who opened or bounced.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "type": {
                    "type": "string",
                    "enum": [
                        "sent",
                        "delivered",
                        "opened",
                        "clicked",
                        "bounced",
                        "complained",
                        "unsubscribed",
                        "suppressed",
                    ],
                    "description": "Recipient event to filter by.",
                },
                "email": {
                    "type": "string",
                    "description": "Only recipients whose address contains this text.",
                },
                "bounce_type": {
                    "type": "string",
                    "enum": ["permanent", "transient", "undetermined"],
                    "description": "Bounce kind. Only valid when type is bounced.",
                },
                **_PAGE_PROPS,
            },
            "required": ["broadcast_id", "type"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_broadcast_clicked_links",
        "provider": "resend",
        "description": "List links clicked in a broadcast with total and unique clicks.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP, **_PAGE_PROPS},
            "required": ["broadcast_id"],
        },
        "required_scopes": ["resend_audiences"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Templates -----------------------------------------------------------
    {
        "capability_id": "resend.list_templates",
        "provider": "resend",
        "description": "List email templates. Resolver feed for template_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_template",
        "provider": "resend",
        "description": "Get one template with its HTML and variables.",
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _TEMPLATE_ID_PROP},
            "required": ["template_id"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_template",
        "provider": "resend",
        "description": "Create a draft email template. Publish it before sending with it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {**_TEMPLATE_PROPS},
            "required": ["name", "html"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_template",
        "provider": "resend",
        "description": "Edit a template. Changes stay as a draft until published.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _TEMPLATE_ID_PROP, **_TEMPLATE_PROPS},
            "required": ["template_id"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_template",
        "provider": "resend",
        "description": "Delete a template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _TEMPLATE_ID_PROP},
            "required": ["template_id"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.publish_template",
        "provider": "resend",
        "description": "Publish the current draft of a template so sends use it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _TEMPLATE_ID_PROP},
            "required": ["template_id"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.duplicate_template",
        "provider": "resend",
        "description": "Copy a template into a new draft.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"template_id": _TEMPLATE_ID_PROP},
            "required": ["template_id"],
        },
        "required_scopes": ["resend_templates"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Webhooks ------------------------------------------------------------
    {
        "capability_id": "resend.list_webhooks",
        "provider": "resend",
        "description": "List webhook endpoints. Resolver feed for webhook_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_webhook",
        "provider": "resend",
        "description": "Get one webhook endpoint. The signing secret is scrubbed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _WEBHOOK_ID_PROP},
            "required": ["webhook_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_webhook",
        "provider": "resend",
        "description": (
            "Register a webhook endpoint for email, contact, or domain events. "
            "Read the signing secret in the dashboard."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "endpoint_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS URL that receives the events.",
                },
                "events": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Event types to subscribe to, e.g. email.delivered, email.bounced.",
                },
            },
            "required": ["endpoint_url", "events"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_webhook",
        "provider": "resend",
        "description": "Change a webhook's URL or events, or enable or disable it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_PROP,
                "endpoint_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "New HTTPS URL that receives the events.",
                },
                "events": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Full replacement list of event types, e.g. email.delivered.",
                },
                "status": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Whether Resend delivers events to this endpoint.",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_webhook",
        "provider": "resend",
        "description": "Delete a webhook endpoint. Event delivery to it stops.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _WEBHOOK_ID_PROP},
            "required": ["webhook_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.rotate_webhook_signing_secret",
        "provider": "resend",
        "description": (
            "Rotate a webhook's signing secret. The new secret is scrubbed; "
            "read it in the dashboard."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _WEBHOOK_ID_PROP},
            "required": ["webhook_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_webhook_events",
        "provider": "resend",
        "description": "List events sent to a webhook and their delivery status.",
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _WEBHOOK_ID_PROP, **_FORWARD_PAGE_PROPS},
            "required": ["webhook_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_webhook_event",
        "provider": "resend",
        "description": "Get one webhook event with its payload and next retry time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_PROP,
                "event_id": _WEBHOOK_EVENT_ID_PROP,
            },
            "required": ["webhook_id", "event_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.replay_webhook_event",
        "provider": "resend",
        "description": "Deliver a webhook event to the endpoint again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_PROP,
                "event_id": _WEBHOOK_EVENT_ID_PROP,
            },
            "required": ["webhook_id", "event_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_webhook_event_attempts",
        "provider": "resend",
        "description": "List delivery attempts for a webhook event with HTTP status codes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_PROP,
                "event_id": _WEBHOOK_EVENT_ID_PROP,
                **_FORWARD_PAGE_PROPS,
            },
            "required": ["webhook_id", "event_id"],
        },
        "required_scopes": ["resend_webhooks"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Suppressions --------------------------------------------------------
    {
        "capability_id": "resend.list_suppressions",
        "provider": "resend",
        "description": "List suppressed addresses Resend will not send to.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "enum": ["bounce", "complaint", "manual"],
                    "description": "Only return suppressions with this cause.",
                },
                **_PAGE_PROPS,
            },
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_suppression",
        "provider": "resend",
        "description": "Check whether an address is suppressed and why.",
        "parameter_schema": {
            "type": "object",
            "properties": {"suppression": _SUPPRESSION_PROP},
            "required": ["suppression"],
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.add_suppression",
        "provider": "resend",
        "description": "Suppress an address so Resend stops sending to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Address to suppress.",
                },
            },
            "required": ["email"],
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.remove_suppression",
        "provider": "resend",
        "description": "Remove an address from the suppression list so sends resume.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"suppression": _SUPPRESSION_PROP},
            "required": ["suppression"],
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.add_suppressions_batch",
        "provider": "resend",
        "description": "Suppress many addresses in one call.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emails": {
                    **_EMAIL_LIST_PROP,
                    "minItems": 1,
                    "description": "Addresses to suppress.",
                },
            },
            "required": ["emails"],
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.remove_suppressions_batch",
        "provider": "resend",
        "description": "Unsuppress many addresses or suppression IDs in one call.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emails": {
                    **_EMAIL_LIST_PROP,
                    "description": "Suppressed addresses to remove.",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Suppression IDs to remove, from list_suppressions.",
                },
            },
        },
        "required_scopes": ["resend_suppressions"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Logs and usage ------------------------------------------------------
    {
        "capability_id": "resend.list_logs",
        "provider": "resend",
        "description": "List recent API requests made with this account's keys.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_account_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_log",
        "provider": "resend",
        "description": "Get one API request log with request and response bodies (secrets scrubbed).",
        "parameter_schema": {
            "type": "object",
            "properties": {"log_id": _LOG_ID_PROP},
            "required": ["log_id"],
        },
        "required_scopes": ["resend_account_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_usage",
        "provider": "resend",
        "description": "Get plan usage and limits for emails, contacts, domains, and rate limits.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["resend_account_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Automations ---------------------------------------------------------
    {
        "capability_id": "resend.list_automations",
        "provider": "resend",
        "description": "List automations. Resolver feed for automation_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Only return automations in this state.",
                },
                **_PAGE_PROPS,
            },
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_automation",
        "provider": "resend",
        "description": "Get one automation with its steps and connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {"automation_id": _AUTOMATION_ID_PROP},
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_automation",
        "provider": "resend",
        "description": "Create an automation workflow. It starts disabled unless status is enabled.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Shown in the dashboard automation list, e.g. Welcome series.",
                },
                "status": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "default": "disabled",
                    "description": "Whether the automation runs once created.",
                },
                "steps": _AUTOMATION_STEPS_PROP,
                "connections": _AUTOMATION_CONNECTIONS_PROP,
            },
            "required": ["name", "steps"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_automation",
        "provider": "resend",
        "description": "Rename, enable, disable, or replace the steps of an automation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _AUTOMATION_ID_PROP,
                "name": {
                    "type": "string",
                    "description": "Replaces the name shown in the dashboard automation list.",
                },
                "status": {
                    "type": "string",
                    "enum": ["enabled", "disabled"],
                    "description": "Whether the automation runs.",
                },
                "steps": _AUTOMATION_STEPS_PROP,
                "connections": _AUTOMATION_CONNECTIONS_PROP,
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_automation",
        "provider": "resend",
        "description": "Delete an automation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"automation_id": _AUTOMATION_ID_PROP},
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.duplicate_automation",
        "provider": "resend",
        "description": "Copy an automation into a new disabled automation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"automation_id": _AUTOMATION_ID_PROP},
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.stop_automation",
        "provider": "resend",
        "description": "Stop an automation and its in-flight runs.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"automation_id": _AUTOMATION_ID_PROP},
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_automation_runs",
        "provider": "resend",
        "description": "List runs of an automation.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _AUTOMATION_ID_PROP,
                "status": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["running", "completed", "failed", "cancelled"],
                    },
                    "description": "Only return runs in these states.",
                },
                **_PAGE_PROPS,
            },
            "required": ["automation_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_automation_run",
        "provider": "resend",
        "description": "Get one automation run with per-step status, output, and errors.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "automation_id": _AUTOMATION_ID_PROP,
                "run_id": _AUTOMATION_RUN_ID_PROP,
            },
            "required": ["automation_id", "run_id"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Events --------------------------------------------------------------
    {
        "capability_id": "resend.list_events",
        "provider": "resend",
        "description": "List custom event definitions. Resolver feed for event.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_event",
        "provider": "resend",
        "description": "Get one custom event definition and its payload schema.",
        "parameter_schema": {
            "type": "object",
            "properties": {"event": _EVENT_PROP},
            "required": ["event"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_event",
        "provider": "resend",
        "description": "Define a custom event that can trigger automations.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Event name, e.g. user.signed_up.",
                },
                "schema": {
                    "type": ["object", "null"],
                    "description": "Payload schema mapping field names to types.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_event",
        "provider": "resend",
        "description": "Replace the payload schema of a custom event.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event": _EVENT_PROP,
                "schema": {
                    "type": ["object", "null"],
                    "description": "New payload schema, or null to clear it.",
                },
            },
            "required": ["event", "schema"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_event",
        "provider": "resend",
        "description": "Delete a custom event definition.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"event": _EVENT_PROP},
            "required": ["event"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.send_event",
        "provider": "resend",
        "description": "Record an event for a contact, which can start automations that email them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event": {
                    "type": "string",
                    "description": "Event name, from list_events.",
                },
                "contact_id": {
                    "type": "string",
                    "description": "Contact ID, from list_contacts. Use this or email.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Contact email address. Use this or contact_id.",
                },
                "payload": {
                    "type": "object",
                    "description": "Event data as key/value pairs.",
                },
            },
            "required": ["event"],
        },
        "required_scopes": ["resend_automations"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- API keys and OAuth grants -------------------------------------------
    {
        "capability_id": "resend.update_api_key",
        "provider": "resend",
        "description": "Rename an API key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "api_key_id": _API_KEY_ID_PROP,
                "name": {
                    "type": "string",
                    "description": "Label shown in the dashboard API key list, e.g. ci-deploy.",
                },
            },
            "required": ["api_key_id", "name"],
        },
        "required_scopes": ["resend_api_keys_manage"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_api_key",
        "provider": "resend",
        "description": "Revoke an API key. Anything using it stops working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"api_key_id": _API_KEY_ID_PROP},
            "required": ["api_key_id"],
        },
        "required_scopes": ["resend_api_keys_manage"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_oauth_grants",
        "provider": "resend",
        "description": "List third-party apps granted OAuth access to the account.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_api_keys_read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.revoke_oauth_grant",
        "provider": "resend",
        "description": "Revoke a third-party app's OAuth access to the account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"grant_id": _OAUTH_GRANT_ID_PROP},
            "required": ["grant_id"],
        },
        "required_scopes": ["resend_api_keys_manage"],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Inboxes ------------------------------------------------------------
    {
        "capability_id": "resend.list_inboxes",
        "provider": "resend",
        "description": "List inboxes, newest first. Resolver feed for inbox_id.",
        "parameter_schema": {"type": "object", "properties": {**_PAGE_PROPS}},
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_inbox",
        "provider": "resend",
        "description": "Get one inbox with its address, sender name, and unread count.",
        "parameter_schema": {
            "type": "object",
            "properties": {"inbox_id": _INBOX_ID_PROP},
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_inbox",
        "provider": "resend",
        "description": (
            "Create an inbox that sends and receives at an address on one of "
            "your domains."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_address": {
                    "type": "string",
                    "format": "email",
                    "description": "Inbox address on a domain from list_domains, e.g. support@acme.com.",
                },
                "name": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Internal name. Recipients do not see it. Defaults to the address.",
                },
                "from_name": {
                    "type": "string",
                    "maxLength": 78,
                    "description": "Sender name recipients see, e.g. Acme Support.",
                },
                "forwarding": {
                    "type": "boolean",
                    "description": "Get a Resend receiving address instead of adding an MX record.",
                },
            },
            "required": ["email_address"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_inbox",
        "provider": "resend",
        "description": "Change an inbox's internal name or the sender name recipients see.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 64,
                    "description": "New internal name. Recipients do not see it.",
                },
                "from_name": {
                    "type": "string",
                    "maxLength": 78,
                    "description": "Sender name recipients see. An empty string removes it.",
                },
            },
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_inbox",
        "provider": "resend",
        "description": "Delete an inbox and stop receiving mail at its address.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"inbox_id": _INBOX_ID_PROP},
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_inbox_agent",
        "provider": "resend",
        "description": "Get the AI agent settings of an inbox: instructions, tone, and actions.",
        "parameter_schema": {
            "type": "object",
            "properties": {"inbox_id": _INBOX_ID_PROP},
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_inbox_agent",
        "provider": "resend",
        "description": (
            "Change the AI agent settings of an inbox. Omitted fields keep their value."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "instructions": {
                    "type": ["string", "null"],
                    "maxLength": 4000,
                    "description": "Instructions the agent follows on this inbox, or null to clear.",
                },
                "tone": {
                    "type": ["string", "null"],
                    "enum": [
                        "concise_professional",
                        "concise_casual",
                        "expanded_professional",
                        "expanded_casual",
                        None,
                    ],
                    "description": "Writing tone for the agent, or null to clear.",
                },
                "actions": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "draft_reply",
                            "forward_thread",
                            "add_labels",
                            "assign_thread",
                            "mark_as_spam",
                            "archive",
                            "move_to_trash",
                        ],
                    },
                    "description": "Actions the agent may take. Replaces the set; empty disables all.",
                },
            },
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_inbox_labels",
        "provider": "resend",
        "description": "List the labels of an inbox. Resolver feed for label_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {"inbox_id": _INBOX_ID_PROP},
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_inbox_label",
        "provider": "resend",
        "description": "Create a colored label for tagging threads in an inbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 64,
                    "description": "Label name, unique in the inbox ignoring case.",
                },
                "color": {
                    "type": "string",
                    "pattern": "^#[0-9A-Fa-f]{6}$",
                    "description": "Hex color like #FF8800. Random when omitted.",
                },
            },
            "required": ["inbox_id", "name"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_inbox_label",
        "provider": "resend",
        "description": "Rename or recolor an inbox label.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "label_id": _INBOX_LABEL_ID_PROP,
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 64,
                    "description": "New label name, unique in the inbox ignoring case.",
                },
                "color": {
                    "type": "string",
                    "pattern": "^#[0-9A-Fa-f]{6}$",
                    "description": "New hex color like #FF8800.",
                },
            },
            "required": ["inbox_id", "label_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_inbox_label",
        "provider": "resend",
        "description": "Delete an inbox label and take it off every thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "label_id": _INBOX_LABEL_ID_PROP,
            },
            "required": ["inbox_id", "label_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_inbox_threads",
        "provider": "resend",
        "description": (
            "List conversation threads in an inbox, most recently active "
            "first. Resolver feed for thread_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                **_INBOX_THREAD_FILTER_PROPS,
                **_PAGE_PROPS,
            },
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.search_inbox_threads",
        "provider": "resend",
        "description": (
            "Search inbox threads by text, sender, recipient, attachment, or "
            "date. All filters must match."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "query": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Words to find in subject, body, or names. Quote words for a phrase.",
                },
                "from": _address_list(
                    "Match senders containing any of these values.", 20
                ),
                "to": _address_list(
                    "Match recipients containing any of these values.", 20
                ),
                "cc": _address_list(
                    "Match CC recipients containing any of these values.", 20
                ),
                "bcc": _address_list(
                    "Match BCC recipients containing any of these values.", 20
                ),
                "has_attachment": {
                    "type": "boolean",
                    "description": "True for emails with an attachment, false for emails without.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Emails sent on or after this date or ISO 8601 time, e.g. 2026-09-01.",
                },
                "end_date": {
                    "type": "string",
                    "description": "Emails sent on or before this date or ISO 8601 time.",
                },
                **_INBOX_THREAD_FILTER_PROPS,
                **_PAGE_PROPS,
            },
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_inbox_thread",
        "provider": "resend",
        "description": "Get a thread summary: subject, folder, labels, and read state.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
            },
            "required": ["inbox_id", "thread_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_inbox_thread",
        "provider": "resend",
        "description": "Mark a thread read or unread, or move it to another folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "read": {
                    "type": "boolean",
                    "description": "Mark every email in the thread read (true) or unread (false).",
                },
                "folder": {
                    "type": "string",
                    "enum": ["inbox", "archive", "spam", "trash"],
                    "description": "Folder to move the thread to. Leaving trash restores it.",
                },
            },
            "required": ["inbox_id", "thread_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_inbox_thread",
        "provider": "resend",
        "description": (
            "Move a thread to trash. It is deleted after 30 days unless moved back out."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
            },
            "required": ["inbox_id", "thread_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.add_inbox_thread_labels",
        "provider": "resend",
        "description": "Apply labels to a thread. Labels already on it stay.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "labels": {**_INBOX_LABEL_IDS_PROP, "minItems": 1, "maxItems": 10},
            },
            "required": ["inbox_id", "thread_id", "labels"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.set_inbox_thread_labels",
        "provider": "resend",
        "description": (
            "Replace all labels on a thread with the given set. An empty list "
            "clears them."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "labels": {**_INBOX_LABEL_IDS_PROP, "maxItems": 100},
            },
            "required": ["inbox_id", "thread_id", "labels"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.remove_inbox_thread_label",
        "provider": "resend",
        "description": "Take one label off a thread. The label itself is kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "label_id": _INBOX_LABEL_ID_PROP,
            },
            "required": ["inbox_id", "thread_id", "label_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_inbox_thread_emails",
        "provider": "resend",
        "description": (
            "List the emails in a thread, oldest first, with bodies. Resolver "
            "feed for email_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                **_PAGE_PROPS,
            },
            "required": ["inbox_id", "thread_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_inbox_thread_email",
        "provider": "resend",
        "description": "Get one email in a thread with its body and attachment list.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "email_id": _INBOX_EMAIL_ID_PROP,
            },
            "required": ["inbox_id", "thread_id", "email_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.reply_inbox_thread_email",
        "provider": "resend",
        "description": (
            "Send a reply to an email in a thread right away, from the inbox "
            "address. Recipients come from the original."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "email_id": {
                    **_INBOX_EMAIL_ID_PROP,
                    "description": "Email to reply to, from list_inbox_thread_emails.",
                },
                "html": {"type": "string", "description": "HTML body of the reply."},
                "text": {
                    "type": "string",
                    "description": "Plain text body of the reply.",
                },
                "reply_all": {
                    "type": "boolean",
                    "description": "Also copy the other recipients of the original email.",
                },
                "cc": _address_list(
                    "Extra CC recipients, as email or 'Name <email>'.", 49
                ),
                "bcc": _address_list("BCC recipients, as email or 'Name <email>'.", 49),
                "subject": _INBOX_SEND_SUBJECT_PROP,
                "attachments": _SEND_ATTACHMENTS_PROP,
                "headers": _EMAIL_HEADERS_PROP,
                "idempotency_key": _SEND_IDEMPOTENCY_PROP,
            },
            "required": ["inbox_id", "thread_id", "email_id", "idempotency_key"],
        },
        "required_scopes": ["resend_inbox_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.forward_inbox_thread_email",
        "provider": "resend",
        "description": (
            "Forward an email in a thread right away, from the inbox address, "
            "with its original attachments."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "thread_id": _INBOX_THREAD_ID_PROP,
                "email_id": {
                    **_INBOX_EMAIL_ID_PROP,
                    "description": "Email to forward, from list_inbox_thread_emails.",
                },
                "to": {
                    **_address_list("Recipients, as email or 'Name <email>'."),
                    "minItems": 1,
                },
                "cc": _address_list("CC recipients, as email or 'Name <email>'."),
                "bcc": _address_list("BCC recipients, as email or 'Name <email>'."),
                "html": {
                    "type": "string",
                    "description": "HTML note placed above the forwarded email.",
                },
                "text": {
                    "type": "string",
                    "description": "Plain text note placed above the forwarded email.",
                },
                "subject": _INBOX_SEND_SUBJECT_PROP,
                "attachments": _SEND_ATTACHMENTS_PROP,
                "headers": _EMAIL_HEADERS_PROP,
                "idempotency_key": _SEND_IDEMPOTENCY_PROP,
            },
            "required": ["inbox_id", "thread_id", "email_id", "to", "idempotency_key"],
        },
        "required_scopes": ["resend_inbox_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.list_inbox_drafts",
        "provider": "resend",
        "description": (
            "List unsent drafts in an inbox, most recently updated first. "
            "Resolver feed for draft_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"inbox_id": _INBOX_ID_PROP, **_PAGE_PROPS},
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.create_inbox_draft",
        "provider": "resend",
        "description": (
            "Save an unsent draft, either a new thread or a reply in an "
            "existing one. Nothing is sent."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                **_DRAFT_PROPS,
                "thread_id": {
                    **_INBOX_THREAD_ID_PROP,
                    "description": "Thread to reply in, from list_inbox_threads. Needs reply_to_email_id.",
                },
                "reply_to_email_id": {
                    **_INBOX_EMAIL_ID_PROP,
                    "description": "Email to reply to, from list_inbox_thread_emails. Needs thread_id.",
                },
                "idempotency_key": {
                    **_SEND_IDEMPOTENCY_PROP,
                    "description": "Unique key you choose. A retry with it within 24 hours makes one draft.",
                },
            },
            "required": ["inbox_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.get_inbox_draft",
        "provider": "resend",
        "description": "Get one draft with its recipients, body, and attachments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "draft_id": _INBOX_DRAFT_ID_PROP,
            },
            "required": ["inbox_id", "draft_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.update_inbox_draft",
        "provider": "resend",
        "description": (
            "Edit an unsent draft. Setting html or text replaces the whole "
            "body; null clears a field."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "draft_id": _INBOX_DRAFT_ID_PROP,
                **_DRAFT_PROPS,
            },
            "required": ["inbox_id", "draft_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.delete_inbox_draft",
        "provider": "resend",
        "description": "Discard an unsent draft.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "draft_id": _INBOX_DRAFT_ID_PROP,
            },
            "required": ["inbox_id", "draft_id"],
        },
        "required_scopes": ["resend_inboxes"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "resend.send_inbox_draft",
        "provider": "resend",
        "description": (
            "Send a draft from the inbox address. Needs a to recipient and an "
            "html or text body."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inbox_id": _INBOX_ID_PROP,
                "draft_id": _INBOX_DRAFT_ID_PROP,
                "headers": _EMAIL_HEADERS_PROP,
                "idempotency_key": _SEND_IDEMPOTENCY_PROP,
            },
            "required": ["inbox_id", "draft_id", "idempotency_key"],
        },
        "required_scopes": ["resend_inbox_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
]
