"""Mailchimp Marketing API connector capability declarations."""


def _list_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp audience (list) ID",
        "x-enum-from": "mailchimp.list_audiences",
        "x-enum-value-path": "$.audiences[*].id",
        "x-enum-label-path": "$.audiences[*].name",
    }


def _campaign_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp campaign ID",
        "x-enum-from": "mailchimp.list_campaigns",
        "x-enum-value-path": "$.campaigns[*].id",
        "x-enum-label-path": "$.campaigns[*].settings.title",
    }


_MEMBER_STATUSES = ["subscribed", "unsubscribed", "cleaned", "pending", "transactional"]
_CAMPAIGN_STATUSES = ["save", "paused", "schedule", "sending", "sent"]


def _segment_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp segment ID",
        "x-enum-from": "mailchimp.list_segments",
        "x-enum-value-path": "$.segments[*].id",
        "x-enum-label-path": "$.segments[*].name",
    }


def _workflow_id_prop():
    return {
        "type": "string",
        "description": "Mailchimp automation workflow ID",
        "x-enum-from": "mailchimp.list_automations",
        "x-enum-value-path": "$.automations[*].id",
        "x-enum-label-path": "$.automations[*].settings.title",
    }


CAPABILITIES = [
    {
        "capability_id": "mailchimp.list_audiences",
        "provider": "mailchimp",
        "description": "List audiences (lists) in the Mailchimp account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                    "description": "Number of audiences to return",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Pagination offset",
                },
            },
        },
        "required_scopes": ["audiences:read"],
        "scope_options": [
            {
                "scope": "audiences:read",
                "label": "Read audiences, members, and surveys",
                "capabilities": [
                    "mailchimp.list_audiences",
                    "mailchimp.get_audience",
                    "mailchimp.list_members",
                    "mailchimp.get_member",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.get_audience",
        "provider": "mailchimp",
        "description": "Get details and stats for a specific audience",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _list_id_prop()},
            "required": ["list_id"],
        },
        "required_scopes": ["audiences:read"],
    },
    {
        "capability_id": "mailchimp.list_members",
        "provider": "mailchimp",
        "description": "List members of an audience, optionally filtered by subscription status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "status": {
                    "type": "string",
                    "enum": _MEMBER_STATUSES,
                    "description": "Filter by member subscription status",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["list_id"],
        },
        "required_scopes": ["audiences:read"],
    },
    {
        "capability_id": "mailchimp.get_member",
        "provider": "mailchimp",
        "description": "Get a single audience member by email address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Member email address (hashed as MD5 lowercase before lookup).",
                },
            },
            "required": ["list_id", "email"],
        },
        "required_scopes": ["audiences:read"],
    },
    {
        "capability_id": "mailchimp.add_or_update_member",
        "provider": "mailchimp",
        "description": (
            "Add a new member to an audience or update an existing one "
            "(PUT by MD5-hashed email). Sets both status_if_new and status."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Member email address",
                },
                "status": {
                    "type": "string",
                    "enum": _MEMBER_STATUSES,
                    "default": "subscribed",
                    "description": (
                        "Status to set; subscribed skips double opt-in, so use it only with consent"
                    ),
                },
                "merge_fields": {
                    "type": "object",
                    "description": (
                        "Merge field values as {TAG: value}, tags from list_merge_fields"
                    ),
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag names to apply to this member",
                },
            },
            "required": ["list_id", "email"],
        },
        "required_scopes": ["audiences:write"],
        "scope_options": [
            {
                "scope": "audiences:write",
                "label": "Add, update, and archive audience members, tags, events, and notes",
                "capabilities": [
                    "mailchimp.add_or_update_member",
                    "mailchimp.archive_member",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mailchimp.archive_member",
        "provider": "mailchimp",
        "description": (
            "Archive an audience member (DELETE on the member resource). "
            "This is a soft-archive; the contact remains in the audience as 'archived'. "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Member email address to archive",
                },
            },
            "required": ["list_id", "email"],
        },
        "required_scopes": ["audiences:write"],
    },
    {
        "capability_id": "mailchimp.list_campaigns",
        "provider": "mailchimp",
        "description": "List campaigns in the account, optionally filtered by status or audience",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": _CAMPAIGN_STATUSES,
                    "description": "Filter by campaign status",
                },
                "list_id": {
                    **_list_id_prop(),
                    "description": "Filter campaigns scoped to this audience",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["campaigns:read"],
        "scope_options": [
            {
                "scope": "campaigns:read",
                "label": "Read campaigns",
                "capabilities": [
                    "mailchimp.list_campaigns",
                    "mailchimp.get_campaign",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.get_campaign",
        "provider": "mailchimp",
        "description": "Get details for a specific campaign",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": ["campaigns:read"],
    },
    {
        "capability_id": "mailchimp.create_campaign",
        "provider": "mailchimp",
        "description": (
            "Create a draft campaign for an audience. Does NOT send. "
            "Use mailchimp.send_campaign once content is set in Mailchimp."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "type": {
                    "type": "string",
                    "enum": ["regular", "plaintext", "absplit", "rss", "variate"],
                    "default": "regular",
                },
                "subject_line": {
                    "type": "string",
                    "description": "Email subject line",
                },
                "preview_text": {
                    "type": "string",
                    "description": "Optional preview text shown after the subject line",
                },
                "title": {
                    "type": "string",
                    "description": "Internal campaign title (defaults to subject_line)",
                },
                "from_name": {
                    "type": "string",
                    "description": "Display name shown to recipients",
                },
                "reply_to": {
                    "type": "string",
                    "format": "email",
                    "description": "Reply-to email address",
                },
            },
            "required": ["list_id", "subject_line", "from_name", "reply_to"],
        },
        "required_scopes": ["campaigns:write"],
        "scope_options": [
            {
                "scope": "campaigns:write",
                "label": "Create, edit, schedule, and send campaigns",
                "capabilities": [
                    "mailchimp.create_campaign",
                    "mailchimp.send_campaign",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mailchimp.send_campaign",
        "provider": "mailchimp",
        "description": (
            "Send a previously created campaign immediately to its audience. "
            "Irreversible. Mails real recipients."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
            },
            "required": ["campaign_id"],
        },
        "required_scopes": ["campaigns:write"],
    },
    {
        "capability_id": "mailchimp.schedule_campaign",
        "provider": "mailchimp",
        "description": (
            "Schedule a previously created campaign for a future send time. "
            "Irreversible without unschedule_campaign."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
                "schedule_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": (
                        "Future UTC send time, ISO 8601, on a quarter hour such as 14:15"
                    ),
                },
            },
            "required": ["campaign_id", "schedule_time"],
        },
        "required_scopes": ["campaigns:write"],
    },
    {
        "capability_id": "mailchimp.unschedule_campaign",
        "provider": "mailchimp",
        "description": (
            "Unschedule a previously scheduled campaign (returns it to draft). "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
            },
            "required": ["campaign_id"],
        },
        "required_scopes": ["campaigns:write"],
    },
    {
        "capability_id": "mailchimp.delete_campaign",
        "provider": "mailchimp",
        "description": ("Permanently delete a campaign."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
            },
            "required": ["campaign_id"],
        },
        "required_scopes": ["campaigns:write"],
    },
    {
        "capability_id": "mailchimp.list_templates",
        "provider": "mailchimp",
        "description": "List email templates available in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["user", "base", "gallery"],
                    "description": "Filter by template type",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["templates:read"],
        "scope_options": [
            {
                "scope": "templates:read",
                "label": "Read email templates",
                "capabilities": [
                    "mailchimp.list_templates",
                    "mailchimp.get_template",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.get_template",
        "provider": "mailchimp",
        "description": "Get a single template's metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_id": {
                    "type": "string",
                    "description": "Mailchimp template ID",
                    "x-enum-from": "mailchimp.list_templates",
                    "x-enum-value-path": "$.templates[*].id",
                    "x-enum-label-path": "$.templates[*].name",
                },
            },
            "required": ["template_id"],
        },
        "required_scopes": ["templates:read"],
    },
    {
        "capability_id": "mailchimp.list_segments",
        "provider": "mailchimp",
        "description": "List segments defined within an audience",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "type": {
                    "type": "string",
                    "enum": ["static", "saved", "fuzzy"],
                    "description": "Filter by segment type",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["list_id"],
        },
        "required_scopes": ["segments:read"],
        "scope_options": [
            {
                "scope": "segments:read",
                "label": "Read audience segments",
                "capabilities": [
                    "mailchimp.list_segments",
                    "mailchimp.get_segment",
                    "mailchimp.list_segment_members",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.get_segment",
        "provider": "mailchimp",
        "description": "Get one segment's definition",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "segment_id": _segment_id_prop(),
            },
            "required": ["list_id", "segment_id"],
        },
        "required_scopes": ["segments:read"],
    },
    {
        "capability_id": "mailchimp.list_segment_members",
        "provider": "mailchimp",
        "description": "List members belonging to a segment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "segment_id": _segment_id_prop(),
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["list_id", "segment_id"],
        },
        "required_scopes": ["segments:read"],
    },
    {
        "capability_id": "mailchimp.list_automations",
        "provider": "mailchimp",
        "description": "List Classic Automations (workflows) in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": ["automations:read"],
        "scope_options": [
            {
                "scope": "automations:read",
                "label": "Read Classic Automations",
                "capabilities": [
                    "mailchimp.list_automations",
                    "mailchimp.get_automation",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.get_automation",
        "provider": "mailchimp",
        "description": "Get one automation workflow's details",
        "parameter_schema": {
            "type": "object",
            "properties": {"workflow_id": _workflow_id_prop()},
            "required": ["workflow_id"],
        },
        "required_scopes": ["automations:read"],
    },
    {
        "capability_id": "mailchimp.list_member_tags",
        "provider": "mailchimp",
        "description": "List tags attached to a single audience member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Member email address",
                },
            },
            "required": ["list_id", "email"],
        },
        "required_scopes": ["audiences:read"],
    },
    {
        "capability_id": "mailchimp.update_member_tags",
        "provider": "mailchimp",
        "description": (
            "Apply or remove tags on a member. Each entry is {name, status} "
            "where status is 'active' (add) or 'inactive' (remove)."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Member email address",
                },
                "tags": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "status": {
                                "type": "string",
                                "enum": ["active", "inactive"],
                            },
                        },
                        "required": ["name", "status"],
                    },
                    "description": "Tag updates to apply.",
                },
            },
            "required": ["list_id", "email", "tags"],
        },
        "required_scopes": ["audiences:write"],
    },
    {
        "capability_id": "mailchimp.get_report",
        "provider": "mailchimp",
        "description": "Get the send report (open / click / bounce metrics) for one campaign",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": ["reports:read"],
        "scope_options": [
            {
                "scope": "reports:read",
                "label": "Read campaign send reports",
                "capabilities": [
                    "mailchimp.list_reports",
                    "mailchimp.get_report",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mailchimp.list_reports",
        "provider": "mailchimp",
        "description": "List recent campaign reports",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 25,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "type": {
                    "type": "string",
                    "enum": ["regular", "plaintext", "absplit", "rss", "variate"],
                    "description": "Filter by campaign type",
                },
            },
        },
        "required_scopes": ["reports:read"],
    },
]


# ── Extended capabilities ────────────────────────────────────────────


def _ref(description, source, value_path, label_path):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": source,
        "x-enum-value-path": value_path,
        "x-enum-label-path": label_path,
    }


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _num(description):
    return {"type": "number", "description": description}


def _bool(description):
    return {"type": "boolean", "description": description}


def _obj(description):
    return {"type": "object", "description": description}


def _arr(description, items=None):
    return {
        "type": "array",
        "items": items or {"type": "string"},
        "description": description,
    }


def _email(description="Member email address, hashed before lookup"):
    return {"type": "string", "format": "email", "description": description}


def _paging():
    return {
        "count": {
            "type": "integer",
            "minimum": 1,
            "maximum": 1000,
            "default": 25,
            "description": "Number of records to return",
        },
        "offset": {
            "type": "integer",
            "minimum": 0,
            "default": 0,
            "description": "Number of records to skip for pagination",
        },
    }


def _sorting(fields):
    return {
        "sort_field": _str("Field to sort results by", enum=fields),
        "sort_dir": _str("Sort direction", enum=["ASC", "DESC"]),
    }


def _cap(
    cap_id,
    description,
    scope,
    props=None,
    required=(),
    paged=False,
    destructive=False,
):
    properties = dict(props or {})
    if paged:
        properties.update(_paging())
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"mailchimp.{cap_id}",
        "provider": "mailchimp",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _template_id_prop():
    return _ref(
        "Template ID from list_templates",
        "mailchimp.list_templates",
        "$.templates[*].id",
        "$.templates[*].name",
    )


def _interest_category_id_prop():
    return _ref(
        "Interest category ID from list_interest_categories",
        "mailchimp.list_interest_categories",
        "$.categories[*].id",
        "$.categories[*].title",
    )


def _interest_id_prop():
    return _ref(
        "Interest ID from list_interests",
        "mailchimp.list_interests",
        "$.interests[*].id",
        "$.interests[*].name",
    )


def _merge_id_prop():
    return _ref(
        "Merge field ID from list_merge_fields",
        "mailchimp.list_merge_fields",
        "$.merge_fields[*].merge_id",
        "$.merge_fields[*].name",
    )


def _audience_webhook_id_prop():
    return _ref(
        "Audience webhook ID from list_audience_webhooks",
        "mailchimp.list_audience_webhooks",
        "$.webhooks[*].id",
        "$.webhooks[*].url",
    )


def _survey_id_prop():
    return _ref(
        "Survey ID from list_audience_surveys",
        "mailchimp.list_audience_surveys",
        "$.surveys[*].id",
        "$.surveys[*].title",
    )


def _survey_report_id_prop():
    return _ref(
        "Survey ID from list_survey_reports",
        "mailchimp.list_survey_reports",
        "$.surveys[*].id",
        "$.surveys[*].title",
    )


def _note_id_prop():
    return _ref(
        "Note ID from list_member_notes",
        "mailchimp.list_member_notes",
        "$.notes[*].id",
        "$.notes[*].note",
    )


def _campaign_folder_id_prop():
    return _ref(
        "Campaign folder ID from list_campaign_folders",
        "mailchimp.list_campaign_folders",
        "$.folders[*].id",
        "$.folders[*].name",
    )


def _template_folder_id_prop():
    return _ref(
        "Template folder ID from list_template_folders",
        "mailchimp.list_template_folders",
        "$.folders[*].id",
        "$.folders[*].name",
    )


def _file_folder_id_prop():
    return _ref(
        "File Manager folder ID from list_file_folders",
        "mailchimp.list_file_folders",
        "$.folders[*].id",
        "$.folders[*].name",
    )


def _file_id_prop():
    return _ref(
        "File Manager file ID from list_files",
        "mailchimp.list_files",
        "$.files[*].id",
        "$.files[*].name",
    )


def _feedback_id_prop():
    return _ref(
        "Feedback ID from list_campaign_feedback",
        "mailchimp.list_campaign_feedback",
        "$.feedback[*].feedback_id",
        "$.feedback[*].message",
    )


def _workflow_email_id_prop():
    return _ref(
        "Automation email ID from list_automation_emails",
        "mailchimp.list_automation_emails",
        "$.emails[*].id",
        "$.emails[*].settings.subject_line",
    )


def _page_id_prop():
    return _ref(
        "Landing page ID from list_landing_pages",
        "mailchimp.list_landing_pages",
        "$.landing_pages[*].id",
        "$.landing_pages[*].name",
    )


def _store_id_prop():
    return _ref(
        "E-commerce store ID from list_stores",
        "mailchimp.list_stores",
        "$.stores[*].id",
        "$.stores[*].name",
    )


def _cart_id_prop():
    return _ref(
        "Cart ID from list_carts",
        "mailchimp.list_carts",
        "$.carts[*].id",
        "$.carts[*].id",
    )


def _customer_id_prop():
    return _ref(
        "Customer ID from list_customers",
        "mailchimp.list_customers",
        "$.customers[*].id",
        "$.customers[*].email_address",
    )


def _order_id_prop():
    return _ref(
        "Order ID from list_orders",
        "mailchimp.list_orders",
        "$.orders[*].id",
        "$.orders[*].id",
    )


def _product_id_prop():
    return _ref(
        "Product ID from list_products",
        "mailchimp.list_products",
        "$.products[*].id",
        "$.products[*].title",
    )


def _variant_id_prop():
    return _ref(
        "Product variant ID from list_product_variants",
        "mailchimp.list_product_variants",
        "$.variants[*].id",
        "$.variants[*].title",
    )


def _image_id_prop():
    return _ref(
        "Product image ID from list_product_images",
        "mailchimp.list_product_images",
        "$.images[*].id",
        "$.images[*].url",
    )


def _promo_rule_id_prop():
    return _ref(
        "Promo rule ID from list_promo_rules",
        "mailchimp.list_promo_rules",
        "$.promo_rules[*].id",
        "$.promo_rules[*].title",
    )


def _promo_code_id_prop():
    return _ref(
        "Promo code ID from list_promo_codes",
        "mailchimp.list_promo_codes",
        "$.promo_codes[*].id",
        "$.promo_codes[*].code",
    )


def _cart_line_id_prop():
    return _ref(
        "Cart line ID from list_cart_lines",
        "mailchimp.list_cart_lines",
        "$.lines[*].id",
        "$.lines[*].product_title",
    )


def _order_line_id_prop():
    return _ref(
        "Order line ID from list_order_lines",
        "mailchimp.list_order_lines",
        "$.lines[*].id",
        "$.lines[*].product_title",
    )


def _link_id_prop():
    return _ref(
        "Tracked link ID from list_report_click_details",
        "mailchimp.list_report_click_details",
        "$.urls_clicked[*].id",
        "$.urls_clicked[*].url",
    )


def _question_id_prop():
    return _ref(
        "Survey question ID from list_survey_question_reports",
        "mailchimp.list_survey_question_reports",
        "$.questions[*].id",
        "$.questions[*].query",
    )


def _response_id_prop():
    return _ref(
        "Survey response ID from list_survey_responses",
        "mailchimp.list_survey_responses",
        "$.responses[*].response_id",
        "$.responses[*].submitted_at",
    )


def _facebook_ad_id_prop():
    return _ref(
        "Facebook ad outreach ID from list_facebook_ads",
        "mailchimp.list_facebook_ads",
        "$.facebook_ads[*].id",
        "$.facebook_ads[*].name",
    )


def _batch_webhook_id_prop():
    return _ref(
        "Batch webhook ID from list_batch_webhooks",
        "mailchimp.list_batch_webhooks",
        "$.webhooks[*].id",
        "$.webhooks[*].url",
    )


def _batch_id_prop():
    return _ref(
        "Batch operation ID from list_batches",
        "mailchimp.list_batches",
        "$.batches[*].id",
        "$.batches[*].submitted_at",
    )


def _connected_site_id_prop():
    return _ref(
        "Connected site foreign ID from list_connected_sites",
        "mailchimp.list_connected_sites",
        "$.sites[*].foreign_id",
        "$.sites[*].domain",
    )


def _domain_name_prop():
    return _ref(
        "Domain name from list_verified_domains",
        "mailchimp.list_verified_domains",
        "$.domains[*].domain",
        "$.domains[*].domain",
    )


def _contact_audience_id_prop():
    return _ref(
        "Audience ID from list_contact_audiences",
        "mailchimp.list_contact_audiences",
        "$.audiences[*].id",
        "$.audiences[*].name",
    )


def _contact_id_prop():
    return _ref(
        "Contact ID from list_contacts",
        "mailchimp.list_contacts",
        "$.contacts[*].id",
        "$.contacts[*].email_channel.email",
    )


def _sms_campaign_id_prop():
    return _ref(
        "SMS campaign ID from list_sms_campaigns",
        "mailchimp.list_sms_campaigns",
        "$.sms_campaigns[*].id",
        "$.sms_campaigns[*].name",
    )


_MEMBER_WRITE_PROPS = {
    "email_type": _str("Preferred email format for this member", enum=["html", "text"]),
    "status": _str(
        "Subscription status. 'subscribed' skips double opt-in, so only use with consent",
        enum=_MEMBER_STATUSES,
    ),
    "merge_fields": _obj(
        "Merge field values as {TAG: value}, tags from list_merge_fields"
    ),
    "interests": _obj("Interest IDs from list_interests mapped to true or false"),
    "language": _str("Member language code, such as en or fr"),
    "vip": _bool("Mark the member as VIP"),
    "location": _obj("Member location as {latitude, longitude}"),
    "marketing_permissions": _arr(
        "GDPR permissions as {marketing_permission_id, enabled} objects",
        {"type": "object"},
    ),
    "ip_signup": _str("IP address the member signed up from"),
    "timestamp_signup": _str("Time the member signed up, ISO 8601", format="date-time"),
    "ip_opt": _str("IP address the member confirmed opt-in from"),
    "timestamp_opt": _str(
        "Time the member confirmed opt-in, ISO 8601", format="date-time"
    ),
}

_SKIP_MERGE = {
    "skip_merge_validation": _bool(
        "Accept the member even if required merge fields are missing"
    )
}

_AUDIENCE_PROPS = {
    "name": _str("Audience name"),
    "contact": _obj(
        "Sender contact info: company, address1, city, state, zip, country"
    ),
    "permission_reminder": _str(
        "Text that reminds members why they are on the audience"
    ),
    "use_archive_bar": _bool("Show the archive bar on campaign archive pages"),
    "campaign_defaults": _obj("Default from_name, from_email, subject, and language"),
    "notify_on_subscribe": _str("Email address to notify on new subscribes"),
    "notify_on_unsubscribe": _str("Email address to notify on unsubscribes"),
    "email_type_option": _bool("Let members pick between HTML and plain text email"),
    "double_optin": _bool("Require members to confirm their subscription by email"),
    "marketing_permissions": _bool("Enable GDPR marketing permission fields"),
}

_MERGE_FIELD_TYPES = [
    "text",
    "number",
    "address",
    "phone",
    "date",
    "url",
    "imageurl",
    "radio",
    "dropdown",
    "birthday",
    "zip",
]

_MERGE_FIELD_PROPS = {
    "name": _str("Merge field label shown to members"),
    "tag": _str("Merge tag used in content, such as FNAME"),
    "required": _bool("Require a value for this field"),
    "default_value": _str("Default value for the field"),
    "public": _bool("Show the field on signup forms"),
    "display_order": _int("Position of the field on forms"),
    "options": _obj("Type specific options, such as choices for dropdown fields"),
    "help_text": _str("Help text shown under the field on forms"),
}

_CAMPAIGN_PROPS = {
    "settings": _obj(
        "Campaign settings: subject_line, title, from_name, reply_to, and more"
    ),
    "recipients": _obj("Recipients as {list_id, segment_opts}"),
    "variate_settings": _obj("A/B test settings for variate campaigns"),
    "tracking": _obj("Tracking options: opens, html_clicks, text_clicks, and more"),
    "rss_opts": _obj("RSS feed options for RSS campaigns"),
    "social_card": _obj("Social card preview: image_url, description, title"),
}

_LANDING_PAGE_PROPS = {
    "name": _str("Internal landing page name"),
    "title": _str("Page title shown in the browser tab"),
    "description": _str("Page description for search engines"),
    "store_id": _str("Connected store ID from list_stores"),
    "list_id": _str("Audience ID from list_audiences to collect signups"),
    "tracking": _obj(
        "Tracking options as {track_with_mailchimp, enable_restricted_data_processing}"
    ),
}

_STORE_PROPS = {
    "name": _str("Store name"),
    "currency_code": _str("Three letter ISO 4217 currency code, such as USD"),
    "platform": _str("E-commerce platform name, such as Shopify"),
    "domain": _str("Store domain"),
    "is_syncing": _bool("Pause automations while historical data syncs"),
    "email_address": _str("Store contact email address"),
    "money_format": _str("Currency format, such as $"),
    "primary_locale": _str("Primary locale, such as en"),
    "timezone": _str("Store timezone, such as America/New_York"),
    "phone": _str("Store phone number"),
    "address": _obj("Store address object"),
}

_CUSTOMER_PROPS = {
    "email_address": _str("Customer email address", format="email"),
    "opt_in_status": _bool("Subscribe the customer to the store's audience"),
    "company": _str("Customer company"),
    "first_name": _str("Customer first name"),
    "last_name": _str("Customer last name"),
    "address": _obj("Customer address object"),
}

_LINE_ITEMS = _arr(
    "Line items as {id, product_id, product_variant_id, quantity, price}",
    {"type": "object"},
)

_CART_PROPS = {
    "customer": _obj("Customer as {id, email_address, opt_in_status}"),
    "currency_code": _str("Three letter ISO 4217 currency code"),
    "order_total": _num("Cart total"),
    "lines": _LINE_ITEMS,
    "campaign_id": _str("Campaign ID from list_campaigns that drove this cart"),
    "checkout_url": _str("URL to resume the cart checkout"),
    "tax_total": _num("Total tax on the cart"),
}

_LINE_PROPS = {
    "product_id": _str("Product ID from list_products"),
    "product_variant_id": _str("Variant ID from list_product_variants"),
    "quantity": _int("Quantity of the variant"),
    "price": _num("Line price"),
}

_ORDER_PROPS = {
    "customer": _obj("Customer as {id, email_address, opt_in_status}"),
    "currency_code": _str("Three letter ISO 4217 currency code"),
    "order_total": _num("Order total"),
    "lines": _LINE_ITEMS,
    "campaign_id": _str("Campaign ID from list_campaigns that drove this order"),
    "cart_id": _str("Cart ID from list_carts the order was placed from"),
    "landing_site": _str("URL the customer landed on"),
    "order_url": _str("URL of the order on your store"),
    "financial_status": _str("Payment status, such as paid, pending, or refunded"),
    "fulfillment_status": _str("Fulfillment status, such as shipped"),
    "discount_total": _num("Total discount"),
    "tax_total": _num("Total tax"),
    "shipping_total": _num("Total shipping cost"),
    "tracking_code": _str(
        "Mailchimp tracking code from the mc_tc URL parameter", enum=["prec"]
    ),
    "processed_at_foreign": _str(
        "Time the order was processed, ISO 8601", format="date-time"
    ),
    "cancelled_at_foreign": _str(
        "Time the order was cancelled, ISO 8601", format="date-time"
    ),
    "updated_at_foreign": _str(
        "Time the order was updated, ISO 8601", format="date-time"
    ),
    "shipping_address": _obj("Shipping address object"),
    "billing_address": _obj("Billing address object"),
    "promos": _arr(
        "Promo codes applied as {code, amount_discounted, type}", {"type": "object"}
    ),
    "outreach": _obj("Outreach that drove the order as {id}"),
    "tracking_number": _str("Shipment tracking number"),
    "tracking_carrier": _str("Shipment carrier name"),
    "tracking_url": _str("Shipment tracking URL"),
}

_PRODUCT_PROPS = {
    "title": _str("Product title"),
    "variants": _arr(
        "Variants as {id, title, price, sku, inventory_quantity}", {"type": "object"}
    ),
    "handle": _str("Product handle used in URLs"),
    "url": _str("Product page URL"),
    "description": _str("Product description"),
    "type": _str("Product type or category"),
    "vendor": _str("Product vendor"),
    "image_url": _str("Main product image URL"),
    "images": _arr("Images as {id, url, variant_ids}", {"type": "object"}),
    "published_at_foreign": _str(
        "Time the product was published, ISO 8601", format="date-time"
    ),
}

_VARIANT_PROPS = {
    "title": _str("Variant title"),
    "url": _str("Variant page URL"),
    "sku": _str("Stock keeping unit"),
    "price": _num("Variant price"),
    "inventory_quantity": _int("Units in stock"),
    "image_url": _str("Variant image URL"),
    "backorders": _str("Backorder policy"),
    "visibility": _str("Variant visibility"),
}

_PROMO_RULE_PROPS = {
    "description": _str("Promo rule description"),
    "amount": _num("Discount amount, a fraction such as 0.1 for percentage rules"),
    "type": _str("Discount type", enum=["fixed", "percentage"]),
    "target": _str(
        "What the discount applies to", enum=["per_item", "total", "shipping"]
    ),
    "title": _str("Promo rule title"),
    "starts_at": _str("Start time, ISO 8601", format="date-time"),
    "ends_at": _str("End time, ISO 8601", format="date-time"),
    "enabled": _bool("Whether the rule is active"),
    "created_at_foreign": _str(
        "Time the rule was created in the store, ISO 8601", format="date-time"
    ),
    "updated_at_foreign": _str(
        "Time the rule was updated in the store, ISO 8601", format="date-time"
    ),
}

_PROMO_CODE_PROPS = {
    "code": _str("Code customers enter at checkout"),
    "redemption_url": _str("URL that applies the code"),
    "usage_count": _int("Number of times the code was used"),
    "enabled": _bool("Whether the code is active"),
    "created_at_foreign": _str(
        "Time the code was created in the store, ISO 8601", format="date-time"
    ),
    "updated_at_foreign": _str(
        "Time the code was updated in the store, ISO 8601", format="date-time"
    ),
}

_SINCE = {
    "since": _str("Only return activity after this time, ISO 8601", format="date-time")
}
_ORDER_FILTERS = {
    "campaign_id": _str("Only orders from this campaign ID from list_campaigns"),
    "outreach_id": _str("Only orders from this outreach ID"),
    "customer_id": _str("Only orders from this customer ID from list_customers"),
    "has_outreach": _bool("Only orders that came from an outreach"),
}

_FILE_FILTER_PROPS = {
    "created_by": _str("Only items uploaded by this Mailchimp username"),
    "since_created_at": _str(
        "Only items created at or after this ISO 8601 time", format="date-time"
    ),
    "before_created_at": _str(
        "Only items created before this ISO 8601 time", format="date-time"
    ),
}
_SMS_PHONE = {"sms_phone_number": _str("US phone number for SMS contact")}
_SURVEY_SECTIONS = _arr(
    "Survey sections as {type, text, question}, in display order", {"type": "object"}
)
_CONTACT_PROPS = {
    "language": _str("Contact language code, such as en"),
    "email_channel": _obj("Email channel as {email, marketing_consent: {status}}"),
    "sms_channel": _obj("SMS channel as {sms_phone, marketing_consent: {status}}"),
    "merge_fields": _obj("Merge field values keyed by merge tag, such as FNAME"),
    "tags": _arr("Tag names to add; existing tags are kept"),
    "merge_field_validation_mode": _str(
        "How strictly to check required merge fields",
        enum=["strict", "ignore_required_checks"],
    ),
    "data_mode": _str(
        "Use historical to skip automations and webhooks for this change",
        enum=["live", "historical"],
    ),
}
_CA = {"audience_id": _contact_audience_id_prop()}
_CT = {"audience_id": _contact_audience_id_prop(), "contact_id": _contact_id_prop()}
_SMS = {"sms_campaign_id": _sms_campaign_id_prop()}
_SMS_CAMPAIGN_PROPS = {
    "name": _str("Campaign name"),
    "folder_id": _campaign_folder_id_prop(),
    "segments": _arr("Segment IDs from list_segments to target", {"type": "integer"}),
    "excluded_segments": _arr(
        "Segment IDs from list_segments to exclude", {"type": "integer"}
    ),
}
_L = {"list_id": _list_id_prop()}
_LM = {"list_id": _list_id_prop(), "email": _email()}
_LC = {"list_id": _list_id_prop(), "interest_category_id": _interest_category_id_prop()}
_LS = {"list_id": _list_id_prop(), "segment_id": _segment_id_prop()}
_LV = {"list_id": _list_id_prop(), "survey_id": _survey_id_prop()}
_C = {"campaign_id": _campaign_id_prop()}
_W = {"workflow_id": _workflow_id_prop()}
_WE = {
    "workflow_id": _workflow_id_prop(),
    "workflow_email_id": _workflow_email_id_prop(),
}
_S = {"store_id": _store_id_prop()}
_SV = {"survey_id": _survey_report_id_prop()}
_FB = {"outreach_id": _facebook_ad_id_prop()}
_LANDING_REPORT = {
    "outreach_id": _ref(
        "Landing page outreach ID from list_landing_page_reports",
        "mailchimp.list_landing_page_reports",
        "$.landing_pages[*].id",
        "$.landing_pages[*].name",
    )
}

_EXTENDED = [
    # Account
    _cap(
        "ping",
        "Check that the API key works and the data center is reachable",
        "account:read",
    ),
    _cap(
        "get_account",
        "Get account details such as name, plan, and contact info",
        "account:read",
    ),
    _cap(
        "list_activity_feed",
        "List recent account activity from the Chimp Chatter feed",
        "account:read",
        paged=True,
    ),
    _cap(
        "list_authorized_apps",
        "List apps authorized to access the account",
        "account:read",
        paged=True,
    ),
    _cap(
        "get_authorized_app",
        "Get one authorized app",
        "account:read",
        {
            "app_id": _ref(
                "Authorized app ID from list_authorized_apps",
                "mailchimp.list_authorized_apps",
                "$.apps[*].id",
                "$.apps[*].name",
            )
        },
        ["app_id"],
    ),
    _cap(
        "list_account_exports", "List account data exports", "account:read", paged=True
    ),
    _cap(
        "get_account_export",
        "Get the status and download link of one account export",
        "account:read",
        {
            "export_id": _ref(
                "Export ID from list_account_exports",
                "mailchimp.list_account_exports",
                "$.exports[*].export_id",
                "$.exports[*].started",
            )
        },
        ["export_id"],
    ),
    _cap(
        "create_account_export",
        "Start an export of account data as a ZIP archive",
        "account:write",
        {
            "include_stages": _arr(
                "Data to include, such as audiences, campaigns, reports",
                {
                    "type": "string",
                    "enum": [
                        "audiences",
                        "campaigns",
                        "events",
                        "gallery_files",
                        "reports",
                        "templates",
                    ],
                },
            ),
            "since_timestamp": _str(
                "Only export data created after this time, ISO 8601", format="date-time"
            ),
        },
        ["include_stages"],
        destructive=True,
    ),
    _cap(
        "list_connected_sites",
        "List websites connected for tracking and pop-up forms",
        "account:read",
        paged=True,
    ),
    _cap(
        "get_connected_site",
        "Get one connected site and its tracking script",
        "account:read",
        {"connected_site_id": _connected_site_id_prop()},
        ["connected_site_id"],
    ),
    _cap(
        "create_connected_site",
        "Connect a website for tracking and pop-up forms",
        "account:write",
        {
            "foreign_id": _str("Unique ID you choose for the site"),
            "domain": _str("Site domain, such as example.com"),
        },
        ["foreign_id", "domain"],
        destructive=True,
    ),
    _cap(
        "delete_connected_site",
        "Remove a connected site",
        "account:write",
        {"connected_site_id": _connected_site_id_prop()},
        ["connected_site_id"],
        destructive=True,
    ),
    _cap(
        "verify_connected_site",
        "Check that the tracking script is installed on a connected site",
        "account:write",
        {"connected_site_id": _connected_site_id_prop()},
        ["connected_site_id"],
        destructive=True,
    ),
    _cap(
        "enable_connected_site_pixel",
        "Turn on the Mailchimp tracking pixel for a connected site",
        "account:write",
        {"connected_site_id": _connected_site_id_prop()},
        ["connected_site_id"],
        destructive=True,
    ),
    _cap(
        "disable_connected_site_pixel",
        "Turn off the Mailchimp tracking pixel for a connected site",
        "account:write",
        {"connected_site_id": _connected_site_id_prop()},
        ["connected_site_id"],
        destructive=True,
    ),
    _cap(
        "list_verified_domains",
        "List sending domains and their verification status",
        "account:read",
    ),
    _cap(
        "get_verified_domain",
        "Get one sending domain's verification and authentication status",
        "account:read",
        {"domain_name": _domain_name_prop()},
        ["domain_name"],
    ),
    _cap(
        "create_verified_domain",
        "Add a sending domain and email a verification code to an address on it",
        "account:write",
        {
            "verification_email": _str(
                "Address on the domain that receives the code", format="email"
            )
        },
        ["verification_email"],
        destructive=True,
    ),
    _cap(
        "delete_verified_domain",
        "Remove a sending domain",
        "account:write",
        {"domain_name": _domain_name_prop()},
        ["domain_name"],
        destructive=True,
    ),
    _cap(
        "verify_domain",
        "Verify a sending domain with the emailed code",
        "account:write",
        {
            "domain_name": _domain_name_prop(),
            "code": _str(
                "Verification code from the email sent by create_verified_domain"
            ),
        },
        ["domain_name", "code"],
        destructive=True,
    ),
    _cap(
        "list_batch_webhooks",
        "List webhooks that fire when batch operations finish",
        "account:read",
        paged=True,
    ),
    _cap(
        "get_batch_webhook",
        "Get one batch webhook",
        "account:read",
        {"batch_webhook_id": _batch_webhook_id_prop()},
        ["batch_webhook_id"],
    ),
    _cap(
        "create_batch_webhook",
        "Register a URL to call when batch operations finish",
        "account:write",
        {
            "url": _str("HTTPS URL that receives batch results"),
            "enabled": _bool("Whether the webhook is active"),
        },
        ["url"],
        destructive=True,
    ),
    _cap(
        "update_batch_webhook",
        "Change a batch webhook's URL or enabled state",
        "account:write",
        {
            "batch_webhook_id": _batch_webhook_id_prop(),
            "url": _str("HTTPS URL that receives batch results"),
            "enabled": _bool("Whether the webhook is active"),
        },
        ["batch_webhook_id"],
        destructive=True,
    ),
    _cap(
        "delete_batch_webhook",
        "Delete a batch webhook",
        "account:write",
        {"batch_webhook_id": _batch_webhook_id_prop()},
        ["batch_webhook_id"],
        destructive=True,
    ),
    _cap(
        "list_batches",
        "List batch operation requests and their status",
        "account:read",
        paged=True,
    ),
    _cap(
        "get_batch",
        "Get the status and result link of one batch operation",
        "account:read",
        {"batch_id": _batch_id_prop()},
        ["batch_id"],
    ),
    _cap(
        "delete_batch",
        "Stop a batch operation and delete its results",
        "account:write",
        {"batch_id": _batch_id_prop()},
        ["batch_id"],
        destructive=True,
    ),
    _cap(
        "list_facebook_ads",
        "List Facebook ad campaigns created in Mailchimp",
        "campaigns:read",
        _sorting(["created_at", "updated_at", "end_time"]),
        paged=True,
    ),
    _cap(
        "get_facebook_ad",
        "Get one Facebook ad campaign",
        "campaigns:read",
        _FB,
        ["outreach_id"],
    ),
    # Audiences
    _cap(
        "create_audience",
        "Create a new audience",
        "audiences:admin",
        _AUDIENCE_PROPS,
        [
            "name",
            "contact",
            "permission_reminder",
            "campaign_defaults",
            "email_type_option",
        ],
        destructive=True,
    ),
    _cap(
        "update_audience",
        "Update an audience's settings",
        "audiences:admin",
        {**_L, **_AUDIENCE_PROPS},
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "delete_audience",
        "Permanently delete an audience and all its members and reports",
        "audiences:admin",
        _L,
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "batch_subscribe_members",
        "Add or update up to 500 members in one call",
        "audiences:admin",
        {
            **_L,
            "members": _arr(
                "Members as {email_address, status, merge_fields, tags}",
                {"type": "object"},
            ),
            "update_existing": _bool("Update members that already exist"),
            "sync_tags": _bool("Replace each member's tags with the given tags"),
            "skip_duplicate_check": _bool(
                "Skip the check for duplicate emails in the batch"
            ),
            **_SKIP_MERGE,
        },
        ["list_id", "members"],
        destructive=True,
    ),
    _cap(
        "list_audience_abuse_reports",
        "List spam complaints for an audience",
        "audiences:read",
        _L,
        ["list_id"],
        paged=True,
    ),
    _cap(
        "get_audience_abuse_report",
        "Get one spam complaint for an audience",
        "audiences:read",
        {
            **_L,
            "report_id": _ref(
                "Abuse report ID from list_audience_abuse_reports",
                "mailchimp.list_audience_abuse_reports",
                "$.abuse_reports[*].id",
                "$.abuse_reports[*].email_address",
            ),
        },
        ["list_id", "report_id"],
    ),
    _cap(
        "list_audience_activity",
        "List daily activity totals for an audience",
        "audiences:read",
        {**_L, **_paging()},
        ["list_id"],
    ),
    _cap(
        "list_audience_clients",
        "List the email clients members use most",
        "audiences:read",
        _L,
        ["list_id"],
    ),
    _cap(
        "list_audience_growth_history",
        "List monthly growth history for an audience",
        "audiences:read",
        {**_L, **_sorting(["month"])},
        ["list_id"],
        paged=True,
    ),
    _cap(
        "get_audience_growth_month",
        "Get growth totals for one month",
        "audiences:read",
        {
            **_L,
            "month": _ref(
                "Month as YYYY-MM from list_audience_growth_history",
                "mailchimp.list_audience_growth_history",
                "$.history[*].month",
                "$.history[*].month",
            ),
        },
        ["list_id", "month"],
    ),
    _cap(
        "list_audience_locations",
        "List the countries members are located in",
        "audiences:read",
        _L,
        ["list_id"],
    ),
    _cap(
        "search_audience_tags",
        "Search tags in an audience by name",
        "audiences:read",
        {**_L, "name": _str("Tag name text to search for")},
        ["list_id"],
    ),
    _cap(
        "list_interest_categories",
        "List interest categories (groups) in an audience",
        "audiences:read",
        {
            **_L,
            "type": _str(
                "Filter by category display type",
                enum=["checkboxes", "dropdown", "radio", "hidden"],
            ),
            **_sorting(["name", "display_order"]),
        },
        ["list_id"],
        paged=True,
    ),
    _cap(
        "get_interest_category",
        "Get one interest category",
        "audiences:read",
        _LC,
        ["list_id", "interest_category_id"],
    ),
    _cap(
        "create_interest_category",
        "Create an interest category in an audience",
        "audiences:admin",
        {
            **_L,
            "title": _str("Category title shown on forms"),
            "type": _str(
                "How interests are shown on forms",
                enum=["checkboxes", "dropdown", "radio", "hidden"],
            ),
            "display_order": _int("Position of the category on forms"),
        },
        ["list_id", "title", "type"],
        destructive=True,
    ),
    _cap(
        "update_interest_category",
        "Update an interest category",
        "audiences:admin",
        {
            **_LC,
            "title": _str("Category title shown on forms"),
            "type": _str(
                "How interests are shown on forms",
                enum=["checkboxes", "dropdown", "radio", "hidden"],
            ),
            "display_order": _int("Position of the category on forms"),
        },
        ["list_id", "interest_category_id"],
        destructive=True,
    ),
    _cap(
        "delete_interest_category",
        "Delete an interest category and its interests",
        "audiences:admin",
        _LC,
        ["list_id", "interest_category_id"],
        destructive=True,
    ),
    _cap(
        "list_interests",
        "List interests in an interest category",
        "audiences:read",
        _LC,
        ["list_id", "interest_category_id"],
        paged=True,
    ),
    _cap(
        "get_interest",
        "Get one interest",
        "audiences:read",
        {**_LC, "interest_id": _interest_id_prop()},
        ["list_id", "interest_category_id", "interest_id"],
    ),
    _cap(
        "create_interest",
        "Create an interest in an interest category",
        "audiences:admin",
        {
            **_LC,
            "name": _str("Interest name shown on forms"),
            "display_order": _int("Position of the interest in its category"),
        },
        ["list_id", "interest_category_id", "name"],
        destructive=True,
    ),
    _cap(
        "update_interest",
        "Update an interest",
        "audiences:admin",
        {
            **_LC,
            "interest_id": _interest_id_prop(),
            "name": _str("Interest name shown on forms"),
            "display_order": _int("Position of the interest in its category"),
        },
        ["list_id", "interest_category_id", "interest_id"],
        destructive=True,
    ),
    _cap(
        "delete_interest",
        "Delete an interest",
        "audiences:admin",
        {**_LC, "interest_id": _interest_id_prop()},
        ["list_id", "interest_category_id", "interest_id"],
        destructive=True,
    ),
    _cap(
        "list_merge_fields",
        "List merge fields (custom contact fields) in an audience",
        "audiences:read",
        {
            **_L,
            "type": _str("Filter by merge field type", enum=_MERGE_FIELD_TYPES),
            "required": _bool("Only return required fields"),
        },
        ["list_id"],
        paged=True,
    ),
    _cap(
        "get_merge_field",
        "Get one merge field",
        "audiences:read",
        {**_L, "merge_id": _merge_id_prop()},
        ["list_id", "merge_id"],
    ),
    _cap(
        "create_merge_field",
        "Create a merge field in an audience",
        "audiences:admin",
        {
            **_L,
            **_MERGE_FIELD_PROPS,
            "type": _str("Merge field type", enum=_MERGE_FIELD_TYPES),
        },
        ["list_id", "name", "type"],
        destructive=True,
    ),
    _cap(
        "update_merge_field",
        "Update a merge field",
        "audiences:admin",
        {**_L, "merge_id": _merge_id_prop(), **_MERGE_FIELD_PROPS},
        ["list_id", "merge_id"],
        destructive=True,
    ),
    _cap(
        "delete_merge_field",
        "Delete a merge field and its stored values",
        "audiences:admin",
        {**_L, "merge_id": _merge_id_prop()},
        ["list_id", "merge_id"],
        destructive=True,
    ),
    _cap(
        "list_audience_webhooks",
        "List webhooks registered on an audience",
        "audiences:read",
        _L,
        ["list_id"],
    ),
    _cap(
        "get_audience_webhook",
        "Get one audience webhook",
        "audiences:read",
        {**_L, "webhook_id": _audience_webhook_id_prop()},
        ["list_id", "webhook_id"],
    ),
    _cap(
        "create_audience_webhook",
        "Register a URL that Mailchimp calls on audience events",
        "audiences:admin",
        {
            **_L,
            "url": _str("URL that receives the webhook POSTs"),
            "events": _obj(
                "Events to send as {subscribe, unsubscribe, profile, cleaned, upemail, campaign}"
            ),
            "sources": _obj("Change sources to send as {user, admin, api}"),
        },
        ["list_id", "url"],
        destructive=True,
    ),
    _cap(
        "update_audience_webhook",
        "Update an audience webhook",
        "audiences:admin",
        {
            **_L,
            "webhook_id": _audience_webhook_id_prop(),
            "url": _str("URL that receives the webhook POSTs"),
            "events": _obj(
                "Events to send as {subscribe, unsubscribe, profile, cleaned, upemail, campaign}"
            ),
            "sources": _obj("Change sources to send as {user, admin, api}"),
        },
        ["list_id", "webhook_id"],
        destructive=True,
    ),
    _cap(
        "delete_audience_webhook",
        "Delete an audience webhook",
        "audiences:admin",
        {**_L, "webhook_id": _audience_webhook_id_prop()},
        ["list_id", "webhook_id"],
        destructive=True,
    ),
    _cap(
        "list_signup_forms",
        "List the hosted signup forms for an audience",
        "audiences:read",
        _L,
        ["list_id"],
    ),
    _cap(
        "update_signup_form",
        "Customize the hosted signup form for an audience",
        "audiences:admin",
        {
            **_L,
            "header": _obj("Header as {image_url, text, image_width, image_align}"),
            "contents": _arr(
                "Content sections as {section, value}", {"type": "object"}
            ),
            "styles": _arr("Style rules as {selector, options}", {"type": "object"}),
        },
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "list_audience_surveys",
        "List surveys attached to an audience",
        "audiences:read",
        _L,
        ["list_id"],
    ),
    _cap(
        "get_audience_survey",
        "Get one survey",
        "audiences:read",
        _LV,
        ["list_id", "survey_id"],
    ),
    _cap(
        "publish_survey",
        "Publish a survey so it accepts responses",
        "audiences:admin",
        _LV,
        ["list_id", "survey_id"],
        destructive=True,
    ),
    _cap(
        "unpublish_survey",
        "Unpublish a survey so it stops accepting responses",
        "audiences:admin",
        _LV,
        ["list_id", "survey_id"],
        destructive=True,
    ),
    _cap(
        "create_survey_campaign",
        "Create a draft email campaign that links to a survey",
        "campaigns:write",
        _LV,
        ["list_id", "survey_id"],
        destructive=True,
    ),
    _cap(
        "create_audience_survey",
        "Create a draft survey for an audience",
        "audiences:admin",
        {**_L, "title": _str("Survey title"), "sections": _SURVEY_SECTIONS},
        ["list_id"],
        destructive=True,
    ),
    _cap(
        "update_audience_survey",
        "Update a survey; sections replaces the full list and drops omitted ones",
        "audiences:admin",
        {
            **_LV,
            "title": _str("Survey title"),
            "is_piped_to_inbox": _bool("Send responses to Mailchimp Inbox"),
            "sections": _SURVEY_SECTIONS,
        },
        ["list_id", "survey_id"],
        destructive=True,
    ),
    _cap(
        "delete_audience_survey",
        "Delete a survey",
        "audiences:admin",
        _LV,
        ["list_id", "survey_id"],
        destructive=True,
    ),
    _cap(
        "replicate_audience_survey",
        "Copy a survey, optionally into another audience",
        "audiences:admin",
        {
            **_LV,
            "title": _str("Title for the copy"),
            "target_list_id": _ref(
                "Audience ID from list_audiences for the copy; defaults to the source",
                "mailchimp.list_audiences",
                "$.audiences[*].id",
                "$.audiences[*].name",
            ),
        },
        ["list_id", "survey_id"],
        destructive=True,
    ),
    # Contacts
    _cap(
        "list_contact_audiences",
        "List audiences in the omni-channel Audiences API (beta)",
        "contacts:read",
        paged=True,
    ),
    _cap(
        "get_contact_audience",
        "Get one omni-channel audience with its stats and channels",
        "contacts:read",
        _CA,
        ["audience_id"],
    ),
    _cap(
        "list_contacts",
        "List omni-channel contacts in an audience, paged by cursor",
        "contacts:read",
        {
            **_CA,
            "count": _int(
                "Number of contacts to return", minimum=1, maximum=1000, default=10
            ),
            "cursor": _str("next_cursor from a previous list_contacts call"),
            "created_before": _str(
                "Only contacts created at or before this ISO 8601 time",
                format="date-time",
            ),
            "created_since": _str(
                "Only contacts created after this ISO 8601 time", format="date-time"
            ),
            "updated_before": _str(
                "Only contacts updated at or before this ISO 8601 time",
                format="date-time",
            ),
            "updated_since": _str(
                "Only contacts updated after this ISO 8601 time", format="date-time"
            ),
            **_sorting(["created_at", "updated_at"]),
        },
        ["audience_id"],
    ),
    _cap(
        "get_contact",
        "Get one omni-channel contact",
        "contacts:read",
        _CT,
        ["audience_id", "contact_id"],
    ),
    _cap(
        "create_contact",
        "Add an omni-channel contact with email and SMS channels",
        "contacts:write",
        {
            **_CA,
            **_CONTACT_PROPS,
            "update_existing": _bool("Update the contact if it already exists"),
        },
        ["audience_id"],
        destructive=True,
    ),
    _cap(
        "update_contact",
        "Update an omni-channel contact",
        "contacts:write",
        {**_CT, **_CONTACT_PROPS},
        ["audience_id", "contact_id"],
        destructive=True,
    ),
    _cap(
        "archive_contact",
        "Archive an omni-channel contact",
        "contacts:write",
        _CT,
        ["audience_id", "contact_id"],
        destructive=True,
    ),
    _cap(
        "forget_contact",
        "Permanently erase a contact's personal data; cannot be undone",
        "audiences:admin",
        _CT,
        ["audience_id", "contact_id"],
        destructive=True,
    ),
    # Members
    _cap(
        "add_member",
        "Add a new member to an audience; fails if the email already exists",
        "audiences:write",
        {
            **_LM,
            "email": _email("Email address of the new member"),
            **_MEMBER_WRITE_PROPS,
            "tags": _arr("Tag names to apply"),
            **_SKIP_MERGE,
        },
        ["list_id", "email", "status"],
        destructive=True,
    ),
    _cap(
        "update_member",
        "Update fields on an existing member without creating one",
        "audiences:write",
        {
            **_LM,
            "new_email": _str(
                "New email address to change the member to", format="email"
            ),
            **_MEMBER_WRITE_PROPS,
            "status": _str(
                "Subscription status. 'subscribed' skips double opt-in, so only use with consent",
                enum=["subscribed", "unsubscribed", "cleaned", "pending"],
            ),
            **_SKIP_MERGE,
        },
        ["list_id", "email"],
        destructive=True,
    ),
    _cap(
        "delete_member_permanently",
        "Permanently delete a member and their data; cannot be re-imported",
        "audiences:admin",
        _LM,
        ["list_id", "email"],
        destructive=True,
    ),
    _cap(
        "list_member_activity",
        "List the last 50 events for a member",
        "audiences:read",
        {
            **_LM,
            "action": _str(
                "Comma-separated actions to include, such as open,click,bounce"
            ),
        },
        ["list_id", "email"],
    ),
    _cap(
        "list_member_activity_feed",
        "List a member's full activity feed",
        "audiences:read",
        {
            **_LM,
            "activity_filters": _str(
                "Comma separated activity types to include, such as open,click"
            ),
        },
        ["list_id", "email"],
        paged=True,
    ),
    _cap(
        "list_member_events",
        "List custom events recorded for a member",
        "audiences:read",
        _LM,
        ["list_id", "email"],
        paged=True,
    ),
    _cap(
        "add_member_event",
        "Record a custom event for a member, which can trigger automations",
        "audiences:write",
        {
            **_LM,
            "name": _str("Event name, letters, numbers, underscores, and dashes"),
            "properties": _obj("Event properties as string key value pairs"),
            "is_syncing": _bool("Record without triggering automations"),
            "occurred_at": _str(
                "Time the event happened, ISO 8601", format="date-time"
            ),
        },
        ["list_id", "email", "name"],
        destructive=True,
    ),
    _cap(
        "list_member_goals",
        "List the last goal events for a member",
        "audiences:read",
        _LM,
        ["list_id", "email"],
    ),
    _cap(
        "list_member_notes",
        "List notes on a member",
        "audiences:read",
        {**_LM, **_sorting(["created_at", "updated_at", "note_id"])},
        ["list_id", "email"],
        paged=True,
    ),
    _cap(
        "get_member_note",
        "Get one note on a member",
        "audiences:read",
        {**_LM, "note_id": _note_id_prop()},
        ["list_id", "email", "note_id"],
    ),
    _cap(
        "create_member_note",
        "Add a note to a member",
        "audiences:write",
        {**_LM, "note": _str("Note text, up to 1000 characters")},
        ["list_id", "email", "note"],
        destructive=True,
    ),
    _cap(
        "update_member_note",
        "Change the text of a note on a member",
        "audiences:write",
        {
            **_LM,
            "note_id": _note_id_prop(),
            "note": _str("Note text, up to 1000 characters"),
        },
        ["list_id", "email", "note_id", "note"],
        destructive=True,
    ),
    _cap(
        "delete_member_note",
        "Delete a note on a member",
        "audiences:write",
        {**_LM, "note_id": _note_id_prop()},
        ["list_id", "email", "note_id"],
        destructive=True,
    ),
    _cap(
        "search_members",
        "Search members of one audience by name or email",
        "audiences:read",
        {
            "query": _str("Name or email text to search for"),
            "list_id": {
                **_list_id_prop(),
                "description": "Audience ID from list_audiences to search in",
            },
        },
        ["query", "list_id"],
    ),
    # Segments
    _cap(
        "create_segment",
        "Create a saved or static segment in an audience",
        "segments:write",
        {
            **_L,
            "name": _str("Segment name"),
            "static_segment": _arr(
                "Emails for a static segment; omit for a saved segment"
            ),
            "options": _obj("Saved segment rules as {match, conditions}"),
        },
        ["list_id", "name"],
        destructive=True,
    ),
    _cap(
        "update_segment",
        "Update a segment's name, members, or rules",
        "segments:write",
        {
            **_LS,
            "name": _str("Segment name"),
            "static_segment": _arr("Emails that replace a static segment's members"),
            "options": _obj("Saved segment rules as {match, conditions}"),
        },
        ["list_id", "segment_id"],
        destructive=True,
    ),
    _cap(
        "delete_segment",
        "Delete a segment; members stay in the audience",
        "segments:write",
        _LS,
        ["list_id", "segment_id"],
        destructive=True,
    ),
    _cap(
        "batch_update_segment_members",
        "Add and remove up to 500 emails on a static segment",
        "segments:write",
        {
            **_LS,
            "members_to_add": _arr("Emails to add to the segment"),
            "members_to_remove": _arr("Emails to remove from the segment"),
        },
        ["list_id", "segment_id"],
        destructive=True,
    ),
    _cap(
        "add_segment_member",
        "Add one member to a static segment",
        "segments:write",
        {**_LS, "email": _email("Email address of an existing audience member")},
        ["list_id", "segment_id", "email"],
        destructive=True,
    ),
    _cap(
        "remove_segment_member",
        "Remove one member from a static segment",
        "segments:write",
        {**_LS, "email": _email()},
        ["list_id", "segment_id", "email"],
        destructive=True,
    ),
    # Campaigns
    _cap(
        "update_campaign",
        "Update a draft campaign's settings, recipients, or tracking",
        "campaigns:write",
        {**_C, **_CAMPAIGN_PROPS},
        ["campaign_id", "settings"],
        destructive=True,
    ),
    _cap(
        "cancel_campaign_send",
        "Cancel a campaign that is currently sending (Mailchimp Pro)",
        "campaigns:write",
        _C,
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "replicate_campaign",
        "Copy a campaign into a new draft",
        "campaigns:write",
        _C,
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "send_test_email",
        "Send a test of a campaign to a few addresses",
        "campaigns:write",
        {
            **_C,
            "test_emails": _arr("Email addresses that receive the test"),
            "send_type": _str("Format of the test email", enum=["html", "plaintext"]),
        },
        ["campaign_id", "test_emails", "send_type"],
        destructive=True,
    ),
    _cap(
        "pause_rss_campaign",
        "Pause an RSS campaign",
        "campaigns:write",
        _C,
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "resume_rss_campaign",
        "Resume a paused RSS campaign",
        "campaigns:write",
        _C,
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "resend_campaign",
        "Create a resend draft of a sent campaign for a subset of recipients",
        "campaigns:write",
        {
            **_C,
            "shortcut_type": _str(
                "Who receives the resend",
                enum=[
                    "to_non_openers",
                    "to_new_subscribers",
                    "to_non_clickers",
                    "to_non_purchasers",
                ],
            ),
        },
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "get_campaign_content",
        "Get a campaign's HTML and plain text content",
        "campaigns:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "set_campaign_content",
        "Set a draft campaign's content from HTML, a URL, or a template",
        "campaigns:write",
        {
            **_C,
            "html": _str("Raw HTML content"),
            "plain_text": _str("Plain text content"),
            "url": _str("URL to import content from"),
            "template": _obj("Template as {id, sections}, id from list_templates"),
            "archive": _obj("Archive as {archive_content, archive_type}"),
            "variate_contents": _arr(
                "Content per variation for A/B campaigns", {"type": "object"}
            ),
        },
        ["campaign_id"],
        destructive=True,
    ),
    _cap(
        "get_campaign_send_checklist",
        "Check whether a campaign is ready to send",
        "campaigns:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "list_campaign_feedback",
        "List feedback comments on a campaign",
        "campaigns:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "get_campaign_feedback",
        "Get one feedback comment on a campaign",
        "campaigns:read",
        {**_C, "feedback_id": _feedback_id_prop()},
        ["campaign_id", "feedback_id"],
    ),
    _cap(
        "add_campaign_feedback",
        "Add a feedback comment to a campaign",
        "campaigns:write",
        {
            **_C,
            "message": _str("Feedback text"),
            "block_id": _int("Content block ID the comment refers to"),
            "is_complete": _bool("Mark the feedback as resolved"),
        },
        ["campaign_id", "message"],
        destructive=True,
    ),
    _cap(
        "update_campaign_feedback",
        "Update a feedback comment on a campaign",
        "campaigns:write",
        {
            **_C,
            "feedback_id": _feedback_id_prop(),
            "message": _str("Feedback text"),
            "block_id": _int("Content block ID the comment refers to"),
            "is_complete": _bool("Mark the feedback as resolved"),
        },
        ["campaign_id", "feedback_id"],
        destructive=True,
    ),
    _cap(
        "delete_campaign_feedback",
        "Delete a feedback comment on a campaign",
        "campaigns:write",
        {**_C, "feedback_id": _feedback_id_prop()},
        ["campaign_id", "feedback_id"],
        destructive=True,
    ),
    _cap(
        "search_campaigns",
        "Search campaigns by subject, title, or content",
        "campaigns:read",
        {"query": _str("Text to search for")},
        ["query"],
    ),
    _cap(
        "list_campaign_folders", "List campaign folders", "campaigns:read", paged=True
    ),
    _cap(
        "get_campaign_folder",
        "Get one campaign folder",
        "campaigns:read",
        {"folder_id": _campaign_folder_id_prop()},
        ["folder_id"],
    ),
    _cap(
        "create_campaign_folder",
        "Create a campaign folder",
        "campaigns:write",
        {"name": _str("Folder name")},
        ["name"],
        destructive=True,
    ),
    _cap(
        "update_campaign_folder",
        "Rename a campaign folder",
        "campaigns:write",
        {"folder_id": _campaign_folder_id_prop(), "name": _str("New folder name")},
        ["folder_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_campaign_folder",
        "Delete a campaign folder; campaigns move to unfiled",
        "campaigns:write",
        {"folder_id": _campaign_folder_id_prop()},
        ["folder_id"],
        destructive=True,
    ),
    # SMS campaigns
    _cap(
        "list_sms_campaigns",
        "List SMS campaigns",
        "sms_campaigns:read",
        paged=True,
    ),
    _cap(
        "get_sms_campaign",
        "Get one SMS campaign",
        "sms_campaigns:read",
        _SMS,
        ["sms_campaign_id"],
    ),
    _cap(
        "create_sms_campaign",
        "Create a draft SMS campaign",
        "sms_campaigns:write",
        {
            "list_id": _int("Numeric ID of the audience to send to"),
            **_SMS_CAMPAIGN_PROPS,
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "update_sms_campaign",
        "Update an SMS campaign's name, folder, or segments",
        "sms_campaigns:write",
        {**_SMS, **_SMS_CAMPAIGN_PROPS},
        ["sms_campaign_id"],
        destructive=True,
    ),
    _cap(
        "delete_sms_campaign",
        "Delete an SMS campaign",
        "sms_campaigns:write",
        _SMS,
        ["sms_campaign_id"],
        destructive=True,
    ),
    _cap(
        "get_sms_campaign_content",
        "Get an SMS campaign's message body and media",
        "sms_campaigns:read",
        _SMS,
        ["sms_campaign_id"],
    ),
    _cap(
        "set_sms_campaign_content",
        "Set an SMS campaign's message body and media",
        "sms_campaigns:write",
        {
            **_SMS,
            "message_body": _str("SMS message text"),
            "media": _arr("Attached media as {url, mime_type}", {"type": "object"}),
        },
        ["sms_campaign_id", "message_body"],
        destructive=True,
    ),
    _cap(
        "send_sms_campaign",
        "Send an SMS campaign now; uses SMS credits",
        "sms_campaigns:write",
        _SMS,
        ["sms_campaign_id"],
        destructive=True,
    ),
    _cap(
        "schedule_sms_campaign",
        "Schedule an SMS campaign to send later; uses SMS credits",
        "sms_campaigns:write",
        {
            **_SMS,
            "schedule_time": _str("UTC send time, ISO 8601", format="date-time"),
        },
        ["sms_campaign_id", "schedule_time"],
        destructive=True,
    ),
    _cap(
        "cancel_sms_campaign",
        "Cancel a scheduled or sending SMS campaign",
        "sms_campaigns:write",
        _SMS,
        ["sms_campaign_id"],
        destructive=True,
    ),
    # Templates
    _cap(
        "create_template",
        "Create a custom template from HTML",
        "templates:write",
        {
            "name": _str("Template name"),
            "html": _str("Template HTML using Mailchimp template language"),
            "folder_id": _str("Template folder ID from list_template_folders"),
        },
        ["name", "html"],
        destructive=True,
    ),
    _cap(
        "update_template",
        "Update a custom template's name, HTML, or folder",
        "templates:write",
        {
            "template_id": _template_id_prop(),
            "name": _str("Template name"),
            "html": _str("Template HTML using Mailchimp template language"),
            "folder_id": _str("Template folder ID from list_template_folders"),
        },
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "delete_template",
        "Delete a custom template",
        "templates:write",
        {"template_id": _template_id_prop()},
        ["template_id"],
        destructive=True,
    ),
    _cap(
        "get_template_default_content",
        "Get the editable sections and default content of a template",
        "templates:read",
        {"template_id": _template_id_prop()},
        ["template_id"],
    ),
    _cap(
        "list_template_folders", "List template folders", "templates:read", paged=True
    ),
    _cap(
        "get_template_folder",
        "Get one template folder",
        "templates:read",
        {"folder_id": _template_folder_id_prop()},
        ["folder_id"],
    ),
    _cap(
        "create_template_folder",
        "Create a template folder",
        "templates:write",
        {"name": _str("Folder name")},
        ["name"],
        destructive=True,
    ),
    _cap(
        "update_template_folder",
        "Rename a template folder",
        "templates:write",
        {"folder_id": _template_folder_id_prop(), "name": _str("New folder name")},
        ["folder_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_template_folder",
        "Delete a template folder; templates move to unfiled",
        "templates:write",
        {"folder_id": _template_folder_id_prop()},
        ["folder_id"],
        destructive=True,
    ),
    # Automations
    _cap(
        "create_automation",
        "Create a Classic Automation, such as an abandoned cart flow",
        "automations:write",
        {
            "recipients": _obj(
                "Recipients as {list_id, store_id}, IDs from list_audiences and list_stores"
            ),
            "trigger_settings": _obj(
                "Trigger as {workflow_type}, such as abandonedCart"
            ),
            "settings": _obj("Settings as {from_name, reply_to}"),
        },
        ["recipients", "trigger_settings"],
        destructive=True,
    ),
    _cap(
        "pause_automation",
        "Pause all emails in a Classic Automation",
        "automations:write",
        _W,
        ["workflow_id"],
        destructive=True,
    ),
    _cap(
        "start_automation",
        "Start all emails in a Classic Automation",
        "automations:write",
        _W,
        ["workflow_id"],
        destructive=True,
    ),
    _cap(
        "archive_automation",
        "Archive a Classic Automation; this cannot be undone",
        "automations:write",
        _W,
        ["workflow_id"],
        destructive=True,
    ),
    _cap(
        "list_automation_emails",
        "List the emails in a Classic Automation",
        "automations:read",
        _W,
        ["workflow_id"],
    ),
    _cap(
        "get_automation_email",
        "Get one email in a Classic Automation",
        "automations:read",
        _WE,
        ["workflow_id", "workflow_email_id"],
    ),
    _cap(
        "update_automation_email",
        "Update an automation email's settings or delay",
        "automations:write",
        {
            **_WE,
            "settings": _obj(
                "Email settings: subject_line, preview_text, title, from_name, reply_to"
            ),
            "delay": _obj("Delay as {amount, type, direction, action}"),
        },
        ["workflow_id", "workflow_email_id"],
        destructive=True,
    ),
    _cap(
        "delete_automation_email",
        "Delete an email from a Classic Automation",
        "automations:write",
        _WE,
        ["workflow_id", "workflow_email_id"],
        destructive=True,
    ),
    _cap(
        "pause_automation_email",
        "Pause one automation email",
        "automations:write",
        _WE,
        ["workflow_id", "workflow_email_id"],
        destructive=True,
    ),
    _cap(
        "start_automation_email",
        "Start one automation email",
        "automations:write",
        _WE,
        ["workflow_id", "workflow_email_id"],
        destructive=True,
    ),
    _cap(
        "list_automation_queue",
        "List members queued to receive an automation email",
        "automations:read",
        _WE,
        ["workflow_id", "workflow_email_id"],
    ),
    _cap(
        "get_automation_queue_member",
        "Get one queued member of an automation email",
        "automations:read",
        {**_WE, "email": _email()},
        ["workflow_id", "workflow_email_id", "email"],
    ),
    _cap(
        "add_automation_queue_member",
        "Queue a member to receive an automation email, which triggers a send",
        "automations:write",
        {**_WE, "email": _email("Email address of an audience member to queue")},
        ["workflow_id", "workflow_email_id", "email"],
        destructive=True,
    ),
    _cap(
        "list_automation_removed_members",
        "List members removed from a Classic Automation",
        "automations:read",
        _W,
        ["workflow_id"],
    ),
    _cap(
        "get_automation_removed_member",
        "Get one member removed from a Classic Automation",
        "automations:read",
        {**_W, "email": _email()},
        ["workflow_id", "email"],
    ),
    _cap(
        "remove_automation_member",
        "Remove a member from a Classic Automation so they get no more emails",
        "automations:write",
        {**_W, "email": _email("Email address of the member to remove")},
        ["workflow_id", "email"],
        destructive=True,
    ),
    _cap(
        "trigger_journey_step",
        "Trigger a Customer Journey API step for a contact",
        "automations:write",
        {
            "journey_id": _int(
                "Journey ID from the journey's API trigger settings in Mailchimp"
            ),
            "step_id": _int(
                "Step ID from the journey's API trigger settings in Mailchimp"
            ),
            "email": _email("Email address of the contact to move through the step"),
        },
        ["journey_id", "step_id", "email"],
        destructive=True,
    ),
    # Reports
    _cap(
        "list_report_abuse_reports",
        "List spam complaints for a sent campaign",
        "reports:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "get_report_abuse_report",
        "Get one spam complaint for a sent campaign",
        "reports:read",
        {
            **_C,
            "report_id": _ref(
                "Abuse report ID from list_report_abuse_reports",
                "mailchimp.list_report_abuse_reports",
                "$.abuse_reports[*].id",
                "$.abuse_reports[*].email_address",
            ),
        },
        ["campaign_id", "report_id"],
    ),
    _cap(
        "list_report_advice",
        "List Mailchimp's feedback on a campaign's performance",
        "reports:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "list_report_click_details",
        "List links in a campaign and their click counts",
        "reports:read",
        {**_C, **_sorting(["total_clicks", "unique_clicks"])},
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_click_detail",
        "Get click stats for one link in a campaign",
        "reports:read",
        {**_C, "link_id": _link_id_prop()},
        ["campaign_id", "link_id"],
    ),
    _cap(
        "list_report_click_members",
        "List members who clicked a link in a campaign",
        "reports:read",
        {**_C, "link_id": _link_id_prop()},
        ["campaign_id", "link_id"],
        paged=True,
    ),
    _cap(
        "get_report_click_member",
        "Get one member's clicks on a link",
        "reports:read",
        {**_C, "link_id": _link_id_prop(), "email": _email()},
        ["campaign_id", "link_id", "email"],
    ),
    _cap(
        "get_report_domain_performance",
        "Get campaign stats grouped by recipient email domain",
        "reports:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "list_report_product_activity",
        "List e-commerce product sales driven by a campaign",
        "reports:read",
        {
            **_C,
            "sort_field": _str(
                "Field to sort results by",
                enum=["title", "total_revenue", "total_purchased"],
            ),
        },
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_eepurl",
        "Get social and referrer activity for a campaign's eepurl short link",
        "reports:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "list_report_email_activity",
        "List each recipient's opens, clicks, and bounces for a campaign",
        "reports:read",
        {**_C, **_SINCE},
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_member_email_activity",
        "Get one recipient's activity for a campaign",
        "reports:read",
        {**_C, "email": _email(), **_SINCE},
        ["campaign_id", "email"],
    ),
    _cap(
        "list_report_locations",
        "List the top open locations for a campaign",
        "reports:read",
        _C,
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "list_report_open_details",
        "List members who opened a campaign",
        "reports:read",
        {**_C, **_SINCE, **_sorting(["opens_count"])},
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_open_member",
        "Get one member's opens for a campaign",
        "reports:read",
        {**_C, "email": _email()},
        ["campaign_id", "email"],
    ),
    _cap(
        "list_report_sent_to",
        "List the recipients a campaign was sent to",
        "reports:read",
        _C,
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_sent_to_member",
        "Get send details for one recipient of a campaign",
        "reports:read",
        {**_C, "email": _email()},
        ["campaign_id", "email"],
    ),
    _cap(
        "list_report_sub_reports",
        "List child reports for A/B, RSS, and resend campaigns",
        "reports:read",
        _C,
        ["campaign_id"],
    ),
    _cap(
        "list_report_unsubscribes",
        "List members who unsubscribed from a campaign",
        "reports:read",
        _C,
        ["campaign_id"],
        paged=True,
    ),
    _cap(
        "get_report_unsubscribed_member",
        "Get one member's unsubscribe details for a campaign",
        "reports:read",
        {**_C, "email": _email()},
        ["campaign_id", "email"],
    ),
    _cap(
        "list_landing_page_reports",
        "List reports for published landing pages",
        "reports:read",
        paged=True,
    ),
    _cap(
        "get_landing_page_report",
        "Get the report for one landing page",
        "reports:read",
        _LANDING_REPORT,
        ["outreach_id"],
    ),
    _cap(
        "list_facebook_ad_reports",
        "List reports for Facebook ad campaigns",
        "reports:read",
        _sorting(["created_at", "updated_at", "end_time"]),
        paged=True,
    ),
    _cap(
        "get_facebook_ad_report",
        "Get the report for one Facebook ad campaign",
        "reports:read",
        _FB,
        ["outreach_id"],
    ),
    _cap(
        "list_facebook_ad_product_activity",
        "List product sales driven by a Facebook ad campaign",
        "reports:read",
        {
            **_FB,
            "sort_field": _str(
                "Field to sort results by",
                enum=["title", "total_revenue", "total_purchased"],
            ),
        },
        ["outreach_id"],
        paged=True,
    ),
    _cap("list_survey_reports", "List reports for surveys", "reports:read", paged=True),
    _cap(
        "get_survey_report",
        "Get the report for one survey",
        "reports:read",
        _SV,
        ["survey_id"],
    ),
    _cap(
        "list_survey_question_reports",
        "List per question results for a survey",
        "reports:read",
        _SV,
        ["survey_id"],
    ),
    _cap(
        "get_survey_question_report",
        "Get results for one survey question",
        "reports:read",
        {**_SV, "question_id": _question_id_prop()},
        ["survey_id", "question_id"],
    ),
    _cap(
        "list_survey_question_answers",
        "List answers to one survey question",
        "reports:read",
        {
            **_SV,
            "question_id": _question_id_prop(),
            "respondent_familiarity_is": _str(
                "Filter by respondent type", enum=["new", "known", "unknown"]
            ),
        },
        ["survey_id", "question_id"],
    ),
    _cap(
        "list_survey_responses",
        "List responses to a survey",
        "reports:read",
        {
            **_SV,
            "answered_question": _int("Only responses that answered this question ID"),
            "chose_answer": _str("Only responses that chose this answer ID"),
            "respondent_familiarity_is": _str(
                "Filter by respondent type", enum=["new", "known", "unknown"]
            ),
        },
        ["survey_id"],
    ),
    _cap(
        "get_survey_response",
        "Get one survey response",
        "reports:read",
        {**_SV, "response_id": _response_id_prop()},
        ["survey_id", "response_id"],
    ),
    # Landing pages
    _cap(
        "list_landing_pages",
        "List up to count landing pages; Mailchimp has no offset paging here",
        "landing_pages:read",
        {
            "count": _int(
                "Number of landing pages to return", minimum=1, maximum=1000, default=10
            ),
            **_sorting(["created_at", "updated_at"]),
        },
    ),
    _cap(
        "get_landing_page",
        "Get one landing page",
        "landing_pages:read",
        {"page_id": _page_id_prop()},
        ["page_id"],
    ),
    _cap(
        "create_landing_page",
        "Create a draft landing page",
        "landing_pages:write",
        {
            **_LANDING_PAGE_PROPS,
            "type": _str("Landing page type", enum=["signup", "product"]),
            "template_id": _int(
                "Landing page template ID from the Mailchimp landing page editor"
            ),
            "use_default_list": _bool(
                "Use the account's default audience when list_id is omitted"
            ),
        },
        destructive=True,
    ),
    _cap(
        "update_landing_page",
        "Update a landing page's settings",
        "landing_pages:write",
        {"page_id": _page_id_prop(), **_LANDING_PAGE_PROPS},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "delete_landing_page",
        "Delete a landing page",
        "landing_pages:write",
        {"page_id": _page_id_prop()},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "publish_landing_page",
        "Publish a landing page so it is live",
        "landing_pages:write",
        {"page_id": _page_id_prop()},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "unpublish_landing_page",
        "Take a published landing page offline",
        "landing_pages:write",
        {"page_id": _page_id_prop()},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "get_landing_page_content",
        "Get a landing page's HTML content",
        "landing_pages:read",
        {"page_id": _page_id_prop()},
        ["page_id"],
    ),
    # File manager
    _cap(
        "list_files",
        "List images and files in the File Manager",
        "files:read",
        {
            "type": _str("Filter by file type", enum=["image", "file"]),
            **_FILE_FILTER_PROPS,
            **_sorting(["added_date", "name", "size"]),
        },
        paged=True,
    ),
    _cap(
        "get_file",
        "Get one File Manager file and its URLs",
        "files:read",
        {"file_id": _file_id_prop()},
        ["file_id"],
    ),
    _cap(
        "upload_file",
        "Upload a small image or file to the File Manager as base64",
        "files:write",
        {
            "name": _str("File name including extension, such as logo.png"),
            "file_data": _str("Base64 encoded file contents, up to 10 MB"),
            "folder_id": _int("File Manager folder ID from list_file_folders"),
        },
        ["name", "file_data"],
        destructive=True,
    ),
    _cap(
        "update_file",
        "Rename a File Manager file or move it to another folder",
        "files:write",
        {
            "file_id": _file_id_prop(),
            "name": _str("New file name"),
            "folder_id": _int("File Manager folder ID from list_file_folders"),
        },
        ["file_id"],
        destructive=True,
    ),
    _cap(
        "delete_file",
        "Delete a File Manager file; campaigns using it lose the image",
        "files:write",
        {"file_id": _file_id_prop()},
        ["file_id"],
        destructive=True,
    ),
    _cap(
        "list_file_folders",
        "List File Manager folders",
        "files:read",
        _FILE_FILTER_PROPS,
        paged=True,
    ),
    _cap(
        "get_file_folder",
        "Get one File Manager folder",
        "files:read",
        {"folder_id": _file_folder_id_prop()},
        ["folder_id"],
    ),
    _cap(
        "create_file_folder",
        "Create a File Manager folder",
        "files:write",
        {"name": _str("Folder name")},
        ["name"],
        destructive=True,
    ),
    _cap(
        "update_file_folder",
        "Rename a File Manager folder",
        "files:write",
        {"folder_id": _file_folder_id_prop(), "name": _str("New folder name")},
        ["folder_id", "name"],
        destructive=True,
    ),
    _cap(
        "delete_file_folder",
        "Delete a File Manager folder",
        "files:write",
        {"folder_id": _file_folder_id_prop()},
        ["folder_id"],
        destructive=True,
    ),
    _cap(
        "list_folder_files",
        "List files in one File Manager folder",
        "files:read",
        {
            "folder_id": _file_folder_id_prop(),
            "type": _str("Filter by file type", enum=["image", "file"]),
            **_FILE_FILTER_PROPS,
            **_sorting(["added_date", "name", "size"]),
        },
        ["folder_id"],
        paged=True,
    ),
    # E-commerce
    _cap(
        "list_all_orders",
        "List e-commerce orders across all stores",
        "ecommerce:read",
        _ORDER_FILTERS,
        paged=True,
    ),
    _cap(
        "list_stores", "List connected e-commerce stores", "ecommerce:read", paged=True
    ),
    _cap("get_store", "Get one e-commerce store", "ecommerce:read", _S, ["store_id"]),
    _cap(
        "create_store",
        "Connect a new e-commerce store to an audience",
        "ecommerce:write",
        {
            "id": _str("Unique store ID you choose"),
            "list_id": _list_id_prop(),
            **_STORE_PROPS,
        },
        ["id", "list_id", "name", "currency_code"],
        destructive=True,
    ),
    _cap(
        "update_store",
        "Update an e-commerce store",
        "ecommerce:write",
        {**_S, **_STORE_PROPS},
        ["store_id"],
        destructive=True,
    ),
    _cap(
        "delete_store",
        "Delete a store and all its customers, orders, and products",
        "ecommerce:write",
        _S,
        ["store_id"],
        destructive=True,
    ),
    _cap(
        "list_carts",
        "List abandoned carts in a store",
        "ecommerce:read",
        _S,
        ["store_id"],
        paged=True,
    ),
    _cap(
        "get_cart",
        "Get one cart",
        "ecommerce:read",
        {**_S, "cart_id": _cart_id_prop()},
        ["store_id", "cart_id"],
    ),
    _cap(
        "create_cart",
        "Add a cart to a store, which can trigger abandoned cart emails",
        "ecommerce:write",
        {**_S, "id": _str("Unique cart ID from your store"), **_CART_PROPS},
        ["store_id", "id", "customer", "currency_code", "order_total", "lines"],
        destructive=True,
    ),
    _cap(
        "update_cart",
        "Update a cart",
        "ecommerce:write",
        {**_S, "cart_id": _cart_id_prop(), **_CART_PROPS},
        ["store_id", "cart_id"],
        destructive=True,
    ),
    _cap(
        "delete_cart",
        "Delete a cart",
        "ecommerce:write",
        {**_S, "cart_id": _cart_id_prop()},
        ["store_id", "cart_id"],
        destructive=True,
    ),
    _cap(
        "list_cart_lines",
        "List line items in a cart",
        "ecommerce:read",
        {**_S, "cart_id": _cart_id_prop()},
        ["store_id", "cart_id"],
        paged=True,
    ),
    _cap(
        "get_cart_line",
        "Get one cart line item",
        "ecommerce:read",
        {**_S, "cart_id": _cart_id_prop(), "line_id": _cart_line_id_prop()},
        ["store_id", "cart_id", "line_id"],
    ),
    _cap(
        "add_cart_line",
        "Add a line item to a cart",
        "ecommerce:write",
        {
            **_S,
            "cart_id": _cart_id_prop(),
            "id": _str("Unique line item ID"),
            **_LINE_PROPS,
        },
        [
            "store_id",
            "cart_id",
            "id",
            "product_id",
            "product_variant_id",
            "quantity",
            "price",
        ],
        destructive=True,
    ),
    _cap(
        "update_cart_line",
        "Update a cart line item",
        "ecommerce:write",
        {
            **_S,
            "cart_id": _cart_id_prop(),
            "line_id": _cart_line_id_prop(),
            **_LINE_PROPS,
        },
        ["store_id", "cart_id", "line_id"],
        destructive=True,
    ),
    _cap(
        "delete_cart_line",
        "Remove a line item from a cart",
        "ecommerce:write",
        {**_S, "cart_id": _cart_id_prop(), "line_id": _cart_line_id_prop()},
        ["store_id", "cart_id", "line_id"],
        destructive=True,
    ),
    _cap(
        "list_customers",
        "List customers in a store",
        "ecommerce:read",
        {
            **_S,
            "email_address": _str("Only the customer with this email", format="email"),
        },
        ["store_id"],
        paged=True,
    ),
    _cap(
        "get_customer",
        "Get one store customer",
        "ecommerce:read",
        {**_S, "customer_id": _customer_id_prop()},
        ["store_id", "customer_id"],
    ),
    _cap(
        "create_customer",
        "Add a customer to a store",
        "ecommerce:write",
        {
            **_S,
            "id": _str("Unique customer ID from your store"),
            **_CUSTOMER_PROPS,
            **_SMS_PHONE,
        },
        ["store_id", "id", "email_address", "opt_in_status"],
        destructive=True,
    ),
    _cap(
        "upsert_customer",
        "Add or replace a store customer by ID",
        "ecommerce:write",
        {
            **_S,
            "customer_id": _str("Customer ID from your store, also used in the path"),
            "id": _str("Customer ID, same as customer_id"),
            **_CUSTOMER_PROPS,
            **_SMS_PHONE,
        },
        ["store_id", "customer_id", "id", "email_address", "opt_in_status"],
        destructive=True,
    ),
    _cap(
        "update_customer",
        "Update a store customer",
        "ecommerce:write",
        {
            **_S,
            "customer_id": _customer_id_prop(),
            **{k: v for k, v in _CUSTOMER_PROPS.items() if k != "email_address"},
        },
        ["store_id", "customer_id"],
        destructive=True,
    ),
    _cap(
        "delete_customer",
        "Delete a store customer",
        "ecommerce:write",
        {**_S, "customer_id": _customer_id_prop()},
        ["store_id", "customer_id"],
        destructive=True,
    ),
    _cap(
        "list_orders",
        "List orders in a store",
        "ecommerce:read",
        {**_S, **_ORDER_FILTERS},
        ["store_id"],
        paged=True,
    ),
    _cap(
        "get_order",
        "Get one store order",
        "ecommerce:read",
        {**_S, "order_id": _order_id_prop()},
        ["store_id", "order_id"],
    ),
    _cap(
        "create_order",
        "Add an order to a store, which can trigger order notifications",
        "ecommerce:write",
        {**_S, "id": _str("Unique order ID from your store"), **_ORDER_PROPS},
        ["store_id", "id", "customer", "currency_code", "order_total", "lines"],
        destructive=True,
    ),
    _cap(
        "upsert_order",
        "Add or replace a store order by ID, which can trigger order notifications",
        "ecommerce:write",
        {
            **_S,
            "order_id": _str("Order ID from your store, also used in the path"),
            "id": _str("Order ID, same as order_id"),
            **_ORDER_PROPS,
        },
        ["store_id", "order_id", "id"],
        destructive=True,
    ),
    _cap(
        "update_order",
        "Update a store order, such as its status or tracking",
        "ecommerce:write",
        {**_S, "order_id": _order_id_prop(), **_ORDER_PROPS},
        ["store_id", "order_id"],
        destructive=True,
    ),
    _cap(
        "delete_order",
        "Delete a store order",
        "ecommerce:write",
        {**_S, "order_id": _order_id_prop()},
        ["store_id", "order_id"],
        destructive=True,
    ),
    _cap(
        "list_order_lines",
        "List line items in an order",
        "ecommerce:read",
        {**_S, "order_id": _order_id_prop()},
        ["store_id", "order_id"],
        paged=True,
    ),
    _cap(
        "get_order_line",
        "Get one order line item",
        "ecommerce:read",
        {**_S, "order_id": _order_id_prop(), "line_id": _order_line_id_prop()},
        ["store_id", "order_id", "line_id"],
    ),
    _cap(
        "add_order_line",
        "Add a line item to an order",
        "ecommerce:write",
        {
            **_S,
            "order_id": _order_id_prop(),
            "id": _str("Unique line item ID"),
            **_LINE_PROPS,
            "discount": _num("Discount on this line"),
            "product": _obj(
                "Product to create if product_id is new, as {id, title, variants}"
            ),
        },
        [
            "store_id",
            "order_id",
            "id",
            "product_id",
            "product_variant_id",
            "quantity",
            "price",
        ],
        destructive=True,
    ),
    _cap(
        "update_order_line",
        "Update an order line item",
        "ecommerce:write",
        {
            **_S,
            "order_id": _order_id_prop(),
            "line_id": _order_line_id_prop(),
            **_LINE_PROPS,
            "discount": _num("Discount on this line"),
        },
        ["store_id", "order_id", "line_id"],
        destructive=True,
    ),
    _cap(
        "delete_order_line",
        "Remove a line item from an order",
        "ecommerce:write",
        {**_S, "order_id": _order_id_prop(), "line_id": _order_line_id_prop()},
        ["store_id", "order_id", "line_id"],
        destructive=True,
    ),
    _cap(
        "list_products",
        "List products in a store",
        "ecommerce:read",
        _S,
        ["store_id"],
        paged=True,
    ),
    _cap(
        "get_product",
        "Get one store product",
        "ecommerce:read",
        {**_S, "product_id": _product_id_prop()},
        ["store_id", "product_id"],
    ),
    _cap(
        "create_product",
        "Add a product with at least one variant to a store",
        "ecommerce:write",
        {**_S, "id": _str("Unique product ID from your store"), **_PRODUCT_PROPS},
        ["store_id", "id", "title", "variants"],
        destructive=True,
    ),
    _cap(
        "upsert_product",
        "Add or replace a store product by ID",
        "ecommerce:write",
        {
            **_S,
            "product_id": _str("Product ID from your store, also used in the path"),
            "id": _str("Product ID, same as product_id"),
            **_PRODUCT_PROPS,
        },
        ["store_id", "product_id", "id"],
        destructive=True,
    ),
    _cap(
        "update_product",
        "Update a store product",
        "ecommerce:write",
        {**_S, "product_id": _product_id_prop(), **_PRODUCT_PROPS},
        ["store_id", "product_id"],
        destructive=True,
    ),
    _cap(
        "delete_product",
        "Delete a store product",
        "ecommerce:write",
        {**_S, "product_id": _product_id_prop()},
        ["store_id", "product_id"],
        destructive=True,
    ),
    _cap(
        "list_product_variants",
        "List variants of a product",
        "ecommerce:read",
        {**_S, "product_id": _product_id_prop()},
        ["store_id", "product_id"],
        paged=True,
    ),
    _cap(
        "get_product_variant",
        "Get one product variant",
        "ecommerce:read",
        {**_S, "product_id": _product_id_prop(), "variant_id": _variant_id_prop()},
        ["store_id", "product_id", "variant_id"],
    ),
    _cap(
        "create_product_variant",
        "Add a variant to a product",
        "ecommerce:write",
        {
            **_S,
            "product_id": _product_id_prop(),
            "id": _str("Unique variant ID from your store"),
            **_VARIANT_PROPS,
        },
        ["store_id", "product_id", "id", "title"],
        destructive=True,
    ),
    _cap(
        "upsert_product_variant",
        "Add or replace a product variant by ID",
        "ecommerce:write",
        {
            **_S,
            "product_id": _product_id_prop(),
            "variant_id": _str("Variant ID from your store, also used in the path"),
            "id": _str("Variant ID, same as variant_id"),
            **_VARIANT_PROPS,
        },
        ["store_id", "product_id", "variant_id", "id", "title"],
        destructive=True,
    ),
    _cap(
        "update_product_variant",
        "Update a product variant",
        "ecommerce:write",
        {
            **_S,
            "product_id": _product_id_prop(),
            "variant_id": _variant_id_prop(),
            **_VARIANT_PROPS,
        },
        ["store_id", "product_id", "variant_id"],
        destructive=True,
    ),
    _cap(
        "delete_product_variant",
        "Delete a product variant",
        "ecommerce:write",
        {**_S, "product_id": _product_id_prop(), "variant_id": _variant_id_prop()},
        ["store_id", "product_id", "variant_id"],
        destructive=True,
    ),
    _cap(
        "list_product_images",
        "List images of a product",
        "ecommerce:read",
        {**_S, "product_id": _product_id_prop()},
        ["store_id", "product_id"],
        paged=True,
    ),
    _cap(
        "get_product_image",
        "Get one product image",
        "ecommerce:read",
        {**_S, "product_id": _product_id_prop(), "image_id": _image_id_prop()},
        ["store_id", "product_id", "image_id"],
    ),
    _cap(
        "add_product_image",
        "Add an image URL to a product",
        "ecommerce:write",
        {
            **_S,
            "product_id": _product_id_prop(),
            "id": _str("Unique image ID you choose"),
            "url": _str("Public image URL"),
            "variant_ids": _arr(
                "Variant IDs from list_product_variants that use this image"
            ),
        },
        ["store_id", "product_id", "id", "url"],
        destructive=True,
    ),
    _cap(
        "update_product_image",
        "Update a product image",
        "ecommerce:write",
        {
            **_S,
            "product_id": _product_id_prop(),
            "image_id": _image_id_prop(),
            "url": _str("Public image URL"),
            "variant_ids": _arr(
                "Variant IDs from list_product_variants that use this image"
            ),
        },
        ["store_id", "product_id", "image_id"],
        destructive=True,
    ),
    _cap(
        "delete_product_image",
        "Delete a product image",
        "ecommerce:write",
        {**_S, "product_id": _product_id_prop(), "image_id": _image_id_prop()},
        ["store_id", "product_id", "image_id"],
        destructive=True,
    ),
    _cap(
        "list_promo_rules",
        "List promo rules in a store",
        "ecommerce:read",
        _S,
        ["store_id"],
        paged=True,
    ),
    _cap(
        "get_promo_rule",
        "Get one promo rule",
        "ecommerce:read",
        {**_S, "promo_rule_id": _promo_rule_id_prop()},
        ["store_id", "promo_rule_id"],
    ),
    _cap(
        "create_promo_rule",
        "Create a promo rule that defines a discount",
        "ecommerce:write",
        {**_S, "id": _str("Unique promo rule ID from your store"), **_PROMO_RULE_PROPS},
        ["store_id", "id", "description", "amount", "type", "target"],
        destructive=True,
    ),
    _cap(
        "update_promo_rule",
        "Update a promo rule",
        "ecommerce:write",
        {**_S, "promo_rule_id": _promo_rule_id_prop(), **_PROMO_RULE_PROPS},
        ["store_id", "promo_rule_id"],
        destructive=True,
    ),
    _cap(
        "delete_promo_rule",
        "Delete a promo rule and its codes",
        "ecommerce:write",
        {**_S, "promo_rule_id": _promo_rule_id_prop()},
        ["store_id", "promo_rule_id"],
        destructive=True,
    ),
    _cap(
        "list_promo_codes",
        "List codes under a promo rule",
        "ecommerce:read",
        {**_S, "promo_rule_id": _promo_rule_id_prop()},
        ["store_id", "promo_rule_id"],
        paged=True,
    ),
    _cap(
        "get_promo_code",
        "Get one promo code",
        "ecommerce:read",
        {
            **_S,
            "promo_rule_id": _promo_rule_id_prop(),
            "promo_code_id": _promo_code_id_prop(),
        },
        ["store_id", "promo_rule_id", "promo_code_id"],
    ),
    _cap(
        "create_promo_code",
        "Create a promo code under a promo rule",
        "ecommerce:write",
        {
            **_S,
            "promo_rule_id": _promo_rule_id_prop(),
            "id": _str("Unique promo code ID from your store"),
            **_PROMO_CODE_PROPS,
        },
        ["store_id", "promo_rule_id", "id", "code", "redemption_url"],
        destructive=True,
    ),
    _cap(
        "update_promo_code",
        "Update a promo code",
        "ecommerce:write",
        {
            **_S,
            "promo_rule_id": _promo_rule_id_prop(),
            "promo_code_id": _promo_code_id_prop(),
            **_PROMO_CODE_PROPS,
        },
        ["store_id", "promo_rule_id", "promo_code_id"],
        destructive=True,
    ),
    _cap(
        "delete_promo_code",
        "Delete a promo code",
        "ecommerce:write",
        {
            **_S,
            "promo_rule_id": _promo_rule_id_prop(),
            "promo_code_id": _promo_code_id_prop(),
        },
        ["store_id", "promo_rule_id", "promo_code_id"],
        destructive=True,
    ),
]

CAPABILITIES.extend(_EXTENDED)


def _since(noun):
    return _str(f"Only {noun} at or after this ISO 8601 time", format="date-time")


def _before(noun):
    return _str(f"Only {noun} before this ISO 8601 time", format="date-time")


_SEGMENT_INCLUDE_PROPS = {
    "include_cleaned": _bool("Count and return cleaned members too"),
    "include_transactional": _bool("Count and return transactional members too"),
    "include_unsubscribed": _bool("Count and return unsubscribed members too"),
}

_RESEND_SHORTCUT_PROPS = {
    "include_resend_shortcut_eligibility": _bool(
        "Include resend_shortcut_eligibility in the response"
    ),
    "include_resend_shortcut_usage": _bool(
        "Include resend_shortcut_usage in the response"
    ),
}

_LEGACY_FILTER_PROPS = {
    "list_audiences": {
        "before_date_created": _before("audiences created"),
        "since_date_created": _since("audiences created"),
        "before_campaign_last_sent": _before("audiences last sent a campaign"),
        "since_campaign_last_sent": _since("audiences last sent a campaign"),
        "email": _email("Only audiences this email address is subscribed to"),
        **_sorting(["date_created"]),
        "has_ecommerce_store": _bool("Only audiences connected to an e-commerce store"),
        "include_total_contacts": _bool(
            "Add a total_contacts count to each audience's stats"
        ),
    },
    "get_audience": {
        "include_total_contacts": _bool("Add a total_contacts count to the stats"),
    },
    "list_members": {
        "email_type": _str(
            "Only members with this email format", enum=["html", "text"]
        ),
        "since_timestamp_opt": _since("members who opted in"),
        "before_timestamp_opt": _before("members who opted in"),
        "since_last_changed": _since("members changed"),
        "before_last_changed": _before("members changed"),
        "unique_email_id": _str("Only the member with this unique email ID"),
        "vip_only": _bool("Only VIP members"),
        "interest_category_id": _ref(
            "Interest category ID from list_interest_categories, used with interest_ids",
            "mailchimp.list_interest_categories",
            "$.categories[*].id",
            "$.categories[*].title",
        ),
        "interest_ids": _str("Comma-separated interest IDs from list_interests"),
        "interest_match": _str(
            "How interest_ids must match each member", enum=["any", "all", "none"]
        ),
        **_sorting(["timestamp_opt", "timestamp_signup", "last_changed"]),
        "since_last_campaign": _bool(
            "Only members whose status changed since the last campaign"
        ),
        "unsubscribed_since": _since("members unsubscribed, with status unsubscribed"),
    },
    "add_or_update_member": {
        **_SKIP_MERGE,
        **{
            k: v
            for k, v in _MEMBER_WRITE_PROPS.items()
            if k not in ("status", "merge_fields")
        },
    },
    "get_campaign": dict(_RESEND_SHORTCUT_PROPS),
    "create_campaign": {
        "folder_id": _campaign_folder_id_prop(),
        "to_name": _str("Recipient name shown in the To field, such as *|FNAME|*"),
        "template_id": _int("Template ID from list_templates to build content from"),
        "segment_opts": _obj(
            "Segment to send to as {saved_segment_id} or {match, conditions}"
        ),
        "tracking": _obj("Tracking options such as {opens, html_clicks, text_clicks}"),
        "rss_opts": _obj(
            "RSS options as {feed_url, frequency}, required for rss campaigns"
        ),
        "variate_settings": _obj("A/B test settings, required for variate campaigns"),
        "social_card": _obj("Social preview as {image_url, description, title}"),
        "content_type": _str("How content is built", enum=["template", "multichannel"]),
    },
    "schedule_campaign": {
        "timewarp": _bool("Send at schedule_time in each recipient's time zone"),
        "batch_delivery": _obj("Send in batches as {batch_delay, batch_count}"),
    },
    "update_member_tags": {
        "is_syncing": _bool("Do not fire tag-based automations for this change"),
    },
    "list_campaigns": {
        "type": _str(
            "Only campaigns of this type",
            enum=["regular", "plaintext", "absplit", "rss", "variate"],
        ),
        "before_send_time": _before("campaigns sent"),
        "since_send_time": _since("campaigns sent"),
        "before_create_time": _before("campaigns created"),
        "since_create_time": _since("campaigns created"),
        "folder_id": _campaign_folder_id_prop(),
        "member_id": _str("Only campaigns sent to this member's unique email ID"),
        **_sorting(["create_time", "send_time"]),
        **_RESEND_SHORTCUT_PROPS,
    },
    "list_templates": {
        "created_by": _str("Only templates created by this Mailchimp username"),
        "since_date_created": _since("templates created"),
        "before_date_created": _before("templates created"),
        "category": _str("Only gallery templates in this category"),
        "folder_id": _template_folder_id_prop(),
        "content_type": _str(
            "Only user templates built this way",
            enum=["html", "template", "multichannel"],
        ),
        **_sorting(["date_created", "name"]),
    },
    "list_segments": {
        "since_created_at": _since("segments created"),
        "before_created_at": _before("segments created"),
        "since_updated_at": _since("segments updated"),
        "before_updated_at": _before("segments updated"),
        "exclude_type": _str(
            "Leave out segments of this type; static means tags",
            enum=["saved", "static", "fuzzy"],
        ),
        **_SEGMENT_INCLUDE_PROPS,
    },
    "get_segment": dict(_SEGMENT_INCLUDE_PROPS),
    "list_segment_members": dict(_SEGMENT_INCLUDE_PROPS),
    "list_automations": {
        "before_create_time": _before("automations created"),
        "since_create_time": _since("automations created"),
        "before_start_time": _before("automations started"),
        "since_start_time": _since("automations started"),
        "status": _str(
            "Only automations with this status", enum=["save", "paused", "sending"]
        ),
    },
    "list_member_tags": _paging(),
    "list_reports": {
        "before_send_time": _before("campaigns sent"),
        "since_send_time": _since("campaigns sent"),
    },
}


def _extend_legacy_schemas():
    by_id = {c["capability_id"]: c for c in CAPABILITIES}
    for short, props in _LEGACY_FILTER_PROPS.items():
        properties = by_id[f"mailchimp.{short}"]["parameter_schema"]["properties"]
        for name, prop in props.items():
            properties.setdefault(name, prop)


_extend_legacy_schemas()

_SCOPE_LABELS = {
    "audiences:admin": (
        "Create and delete audiences, edit fields, forms, surveys, and webhooks, "
        "and erase members",
        False,
    ),
    "contacts:read": ("Read omni-channel audiences and contacts", True),
    "contacts:write": ("Create, edit, and archive omni-channel contacts", False),
    "account:read": (
        "Read account details, sites, domains, exports, and batches",
        True,
    ),
    "account:write": (
        "Manage sites, sending domains, exports, batches, and batch webhooks",
        False,
    ),
    "segments:write": ("Create, edit, and delete segments and their members", False),
    "templates:write": (
        "Create, edit, and delete templates and template folders",
        False,
    ),
    "automations:write": (
        "Start, pause, and edit automations and trigger journeys",
        False,
    ),
    "sms_campaigns:read": ("Read SMS campaigns and their content", True),
    "sms_campaigns:write": (
        "Create, edit, send, and schedule SMS campaigns, which use SMS credits",
        False,
    ),
    "landing_pages:read": ("Read landing pages", True),
    "landing_pages:write": ("Create, publish, and delete landing pages", False),
    "files:read": ("Read File Manager files and folders", True),
    "files:write": ("Upload, edit, and delete File Manager files and folders", False),
    "ecommerce:read": ("Read e-commerce stores, customers, orders, and products", True),
    "ecommerce:write": (
        "Create, edit, and delete e-commerce stores and their data",
        False,
    ),
}


def _register_scope_options():
    by_scope = {}
    for cap in CAPABILITIES:
        for opt in cap.get("scope_options", []):
            by_scope[opt["scope"]] = opt
    for cap in CAPABILITIES:
        scope = cap["required_scopes"][0]
        opt = by_scope.get(scope)
        if opt is None:
            label, default = _SCOPE_LABELS[scope]
            opt = {
                "scope": scope,
                "label": label,
                "capabilities": [],
                "default": default,
            }
            cap.setdefault("scope_options", []).append(opt)
            by_scope[scope] = opt
        if cap["capability_id"] not in opt["capabilities"]:
            opt["capabilities"].append(cap["capability_id"])


_register_scope_options()
