"""WhatsApp Cloud API capability declarations."""

# WhatsApp Business uses Meta's permissions model — typically
# whatsapp_business_messaging + whatsapp_business_management.
SCOPE_MESSAGING = "whatsapp_business_messaging"
SCOPE_MANAGEMENT = "whatsapp_business_management"
SCOPE_MANAGE_EVENTS = "whatsapp_business_manage_events"
SCOPE_CATALOG = "catalog_management"

_SEND = [SCOPE_MESSAGING]
_MANAGE = [SCOPE_MESSAGING, SCOPE_MANAGEMENT]
_ADMIN = [SCOPE_MANAGEMENT]
_MARKETING = [SCOPE_MESSAGING, SCOPE_MANAGE_EVENTS]
_CATALOG = [SCOPE_MANAGEMENT, SCOPE_CATALOG]

_SCOPE_OPTIONS = [
    {
        "scope": "wa_send",
        "label": "Send WhatsApp messages and schedule template campaigns",
        "capabilities": [
            "whatsapp.send_text",
            "whatsapp.send_template",
            "whatsapp.send_image",
            "whatsapp.mark_read",
            "whatsapp.upload_media",
        ],
        "default": False,
    },
    {
        "scope": "wa_read",
        "label": "Read media, business profile, and message templates",
        "capabilities": [
            "whatsapp.get_media_url",
            "whatsapp.get_business_profile",
            "whatsapp.list_templates",
        ],
        "default": True,
    },
    {
        "scope": "wa_account_read",
        "label": "Read phone numbers, account settings, analytics, flows, QR codes, "
        "block lists, and webhook apps",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "wa_manage",
        "label": "Manage phone numbers, profile, templates, flows, QR codes, and blocks",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "wa_payments",
        "label": "Read payments and payment configurations, manage them, and issue refunds",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": "wa_groups",
        "label": "Read groups and their invite links, and create and manage groups",
        "capabilities": [],
        "default": False,
    },
]

_SCOPE_BY_NAME = {opt["scope"]: opt for opt in _SCOPE_OPTIONS}


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    *,
    scope: str,
    required_scopes: list,
    required: list | None = None,
    destructive: bool = False,
) -> dict:
    _SCOPE_BY_NAME[scope]["capabilities"].append(capability_id)
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "whatsapp",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": required_scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


# ---- Shared parameter schemas ----------------------------------------------

_API_VERSION = {
    "type": "string",
    "description": "Graph API version such as v20.0. Defaults to the credential value or v20.0.",
}
_PHONE_NUMBER_ID = {
    "type": "string",
    "description": "Business phone number ID from list_phone_numbers. Defaults to the credential.",
    "x-enum-from": "whatsapp.list_phone_numbers",
    "x-enum-value-path": "$.phone_numbers[*].id",
    "x-enum-label-path": "$.phone_numbers[*].display_phone_number",
}
_WABA_ID = {
    "type": "string",
    "description": "WhatsApp Business Account ID from WhatsApp Manager. Defaults to the credential.",
}
_TO = {
    "type": "string",
    "description": "Recipient phone number in E.164 without '+', or a group ID from list_groups.",
}
_RECIPIENT_TYPE = {
    "type": "string",
    "enum": ["individual", "group"],
    "description": "Set to group when 'to' is a group ID. Defaults to individual.",
}
_CONTEXT_MESSAGE_ID = {
    "type": "string",
    "description": "Message ID (wamid) from a webhook to reply to as a quoted message.",
}
_BIZ_OPAQUE = {
    "type": "string",
    "description": "Tracking string echoed back in status webhooks.",
}
_MEDIA_LINK = {
    "type": "string",
    "description": "Public HTTPS URL of the media file.",
}
_MEDIA_REF_ID = {
    "type": "string",
    "description": "Media ID returned by upload_media. Used when link is not given.",
}
_MEDIA_ID = {
    "type": "string",
    "description": "Media ID returned by upload_media or found in an inbound message webhook.",
}
_MESSAGE_ID = {
    "type": "string",
    "description": "Message ID (wamid) from an inbound message webhook.",
}
_TEMPLATE_ID = {
    "type": "string",
    "description": "Message template ID from list_templates.",
    "x-enum-from": "whatsapp.list_templates",
    "x-enum-value-path": "$.templates[*].id",
    "x-enum-label-path": "$.templates[*].name",
}
_FLOW_ID = {
    "type": "string",
    "description": "Flow ID from list_flows.",
    "x-enum-from": "whatsapp.list_flows",
    "x-enum-value-path": "$.flows[*].id",
    "x-enum-label-path": "$.flows[*].name",
}
_GROUP_ID = {
    "type": "string",
    "description": "Group ID from list_groups.",
    "x-enum-from": "whatsapp.list_groups",
    "x-enum-value-path": "$.groups[*].id",
    "x-enum-label-path": "$.groups[*].subject",
}
_QR_CODE = {
    "type": "string",
    "description": "QR code ID from list_qr_codes.",
    "x-enum-from": "whatsapp.list_qr_codes",
    "x-enum-value-path": "$.qr_codes[*].code",
    "x-enum-label-path": "$.qr_codes[*].prefilled_message",
}
_TEMPLATE_GROUP_ID = {
    "type": "string",
    "description": "Template group ID from list_template_groups.",
    "x-enum-from": "whatsapp.list_template_groups",
    "x-enum-value-path": "$.template_groups[*].id",
    "x-enum-label-path": "$.template_groups[*].name",
}
_FIELDS = {
    "type": "string",
    "description": "Comma-separated Graph fields to return. Leave empty for the defaults.",
}
_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
    "description": "Maximum number of results per page.",
}
_AFTER = {
    "type": "string",
    "description": "Cursor from paging.after of a previous response.",
}
_BEFORE = {
    "type": "string",
    "description": "Cursor from paging.before of a previous response.",
}
_START = {
    "type": "integer",
    "description": "Start of the time range as a UNIX timestamp in seconds.",
}
_END = {
    "type": "integer",
    "description": "End of the time range as a UNIX timestamp in seconds.",
}
_STRING_LIST = {"type": "array", "items": {"type": "string"}}
_BODY_TEXT = {"type": "string", "description": "Message body text."}
_HEADER_TEXT = {
    "type": "string",
    "description": "Optional text header shown above the body.",
}
_FOOTER_TEXT = {
    "type": "string",
    "description": "Optional footer text shown below the body.",
}
_LANGUAGE = {
    "type": "string",
    "default": "en_US",
    "description": "Template language code such as en_US, as approved in WhatsApp Manager.",
}
_COMPONENTS = {
    "type": "array",
    "items": {"type": "object"},
    "description": "Template components with parameter values for the template variables.",
}
_TEMPLATE_NAME = {
    "type": "string",
    "description": "Name of an approved template from list_templates.",
}


def _send_props(**extra) -> dict:
    return {
        "to": _TO,
        **extra,
        "recipient_type": _RECIPIENT_TYPE,
        "context_message_id": _CONTEXT_MESSAGE_ID,
        "biz_opaque_callback_data": _BIZ_OPAQUE,
        "phone_number_id": _PHONE_NUMBER_ID,
        "api_version": _API_VERSION,
    }


def _phone_props(**extra) -> dict:
    return {**extra, "phone_number_id": _PHONE_NUMBER_ID, "api_version": _API_VERSION}


def _waba_props(**extra) -> dict:
    return {"waba_id": _WABA_ID, **extra, "api_version": _API_VERSION}


def _node_props(**extra) -> dict:
    return {**extra, "api_version": _API_VERSION}


_PAGE = {"limit": _LIMIT, "after": _AFTER, "before": _BEFORE}


CAPABILITIES = [
    {
        "capability_id": "whatsapp.send_text",
        "provider": "whatsapp",
        "description": "Send a text message",
        "parameter_schema": {
            "type": "object",
            "properties": _send_props(
                text={
                    "type": "string",
                    "description": "Message text, up to 4096 characters.",
                },
                preview_url={
                    "type": "boolean",
                    "description": "Render a link preview for the first URL in the text.",
                },
            ),
            "required": ["to", "text"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "whatsapp.send_template",
        "provider": "whatsapp",
        "description": "Send a pre-approved template message (required for outside the 24h window)",
        "parameter_schema": {
            "type": "object",
            "properties": _send_props(
                template_name=_TEMPLATE_NAME,
                language=_LANGUAGE,
                components=_COMPONENTS,
            ),
            "required": ["to", "template_name"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "whatsapp.send_image",
        "provider": "whatsapp",
        "description": "Send an image (link or media id)",
        "parameter_schema": {
            "type": "object",
            "properties": _send_props(
                link=_MEDIA_LINK,
                id=_MEDIA_REF_ID,
                caption={
                    "type": "string",
                    "description": "Optional caption under the image.",
                },
            ),
            "required": ["to"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "whatsapp.mark_read",
        "provider": "whatsapp",
        "description": "Mark an inbound message as read",
        "parameter_schema": {
            "type": "object",
            "properties": _phone_props(message_id=_MESSAGE_ID),
            "required": ["message_id"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "whatsapp.upload_media",
        "provider": "whatsapp",
        "description": "Upload a media file (returns media_id)",
        "parameter_schema": {
            "type": "object",
            "properties": _phone_props(
                content_b64={
                    "type": "string",
                    "description": "File bytes, base64 encoded.",
                },
                mime_type={
                    "type": "string",
                    "description": "MIME type of the file, such as image/jpeg or application/pdf.",
                },
                filename={
                    "type": "string",
                    "description": "File name sent with the upload.",
                },
            ),
            "required": ["content_b64", "mime_type"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "whatsapp.get_media_url",
        "provider": "whatsapp",
        "description": "Resolve a media id to a downloadable CDN URL",
        "parameter_schema": {
            "type": "object",
            "properties": _node_props(media_id=_MEDIA_ID),
            "required": ["media_id"],
        },
        "required_scopes": _SEND,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "whatsapp.get_business_profile",
        "provider": "whatsapp",
        "description": "Get the WhatsApp Business profile for a phone number",
        "parameter_schema": {
            "type": "object",
            "properties": _phone_props(fields=_FIELDS),
        },
        "required_scopes": _MANAGE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "whatsapp.list_templates",
        "provider": "whatsapp",
        "description": "List message templates for the WhatsApp Business Account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "waba_id": {
                    "type": "string",
                    "description": "WhatsApp Business Account ID; falls back to credentials.waba_id",
                },
                "name": {"type": "string", "description": "Filter by template name."},
                "language": {
                    "type": "string",
                    "description": "Filter by language code.",
                },
                "status": {
                    "type": "string",
                    "enum": ["APPROVED", "PENDING", "REJECTED"],
                    "description": "Filter by review status.",
                },
                "category": {
                    "type": "string",
                    "description": "Filter by category: MARKETING, UTILITY or AUTHENTICATION.",
                },
                "fields": _FIELDS,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of results per page.",
                },
                "after": _AFTER,
                "before": _BEFORE,
                "api_version": _API_VERSION,
            },
        },
        "required_scopes": _MANAGE,
        "scope_options": _SCOPE_OPTIONS,
    },
]

# ---- Messages ---------------------------------------------------------------

CAPABILITIES += [
    _cap(
        "whatsapp.send_audio",
        "Send an audio file (link or media id)",
        _send_props(link=_MEDIA_LINK, id=_MEDIA_REF_ID),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_video",
        "Send a video (link or media id)",
        _send_props(
            link=_MEDIA_LINK,
            id=_MEDIA_REF_ID,
            caption={
                "type": "string",
                "description": "Optional caption under the video.",
            },
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_document",
        "Send a document (link or media id)",
        _send_props(
            link=_MEDIA_LINK,
            id=_MEDIA_REF_ID,
            caption={
                "type": "string",
                "description": "Optional caption under the document.",
            },
            filename={
                "type": "string",
                "description": "File name shown to the recipient.",
            },
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_sticker",
        "Send a WebP sticker (link or media id)",
        _send_props(link=_MEDIA_LINK, id=_MEDIA_REF_ID),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_location",
        "Send a location pin",
        _send_props(
            latitude={"type": "number", "description": "Latitude in decimal degrees."},
            longitude={
                "type": "number",
                "description": "Longitude in decimal degrees.",
            },
            name={"type": "string", "description": "Optional place name."},
            address={"type": "string", "description": "Optional street address."},
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "latitude", "longitude"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_contacts",
        "Send one or more contact cards",
        _send_props(
            contacts={
                "type": "array",
                "description": "Contact cards; each needs name.formatted_name, phones are optional.",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "object"},
                        "phones": {"type": "array", "items": {"type": "object"}},
                        "emails": {"type": "array", "items": {"type": "object"}},
                        "addresses": {"type": "array", "items": {"type": "object"}},
                        "org": {"type": "object"},
                        "urls": {"type": "array", "items": {"type": "object"}},
                        "birthday": {"type": "string"},
                    },
                    "required": ["name"],
                },
            }
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "contacts"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_reaction",
        "React to a message with an emoji (empty emoji removes the reaction)",
        _send_props(
            message_id={
                "type": "string",
                "description": "Message ID (wamid) to react to, from a webhook or a send response.",
            },
            emoji={
                "type": "string",
                "description": "Emoji to react with. Leave empty to remove.",
            },
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "message_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_reply_buttons",
        "Send an interactive message with up to three reply buttons",
        _send_props(
            body_text=_BODY_TEXT,
            buttons={
                "type": "array",
                "minItems": 1,
                "maxItems": 3,
                "description": "Reply buttons; id is echoed in the reply webhook, title is the label.",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "title": {"type": "string", "maxLength": 20},
                    },
                    "required": ["id", "title"],
                },
            },
            header_text=_HEADER_TEXT,
            footer_text=_FOOTER_TEXT,
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "body_text", "buttons"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_list",
        "Send an interactive list message",
        _send_props(
            body_text=_BODY_TEXT,
            button_text={
                "type": "string",
                "description": "Label of the button that opens the list.",
            },
            sections={
                "type": "array",
                "description": "Sections with a title and rows of id, title and optional description.",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "rows": {"type": "array", "items": {"type": "object"}},
                    },
                    "required": ["rows"],
                },
            },
            header_text=_HEADER_TEXT,
            footer_text=_FOOTER_TEXT,
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "body_text", "button_text", "sections"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_cta_url",
        "Send an interactive message with a call-to-action URL button",
        _send_props(
            body_text=_BODY_TEXT,
            display_text={"type": "string", "description": "Button label."},
            url={
                "type": "string",
                "description": "URL opened when the button is tapped.",
            },
            header_text=_HEADER_TEXT,
            footer_text=_FOOTER_TEXT,
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "body_text", "display_text", "url"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_location_request",
        "Ask the recipient to share their location",
        _send_props(body_text=_BODY_TEXT),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "body_text"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_flow",
        "Send an interactive message that opens a WhatsApp Flow",
        _send_props(
            body_text=_BODY_TEXT,
            flow_cta={
                "type": "string",
                "description": "Label of the button that opens the flow.",
            },
            flow_id=_FLOW_ID,
            flow_name={
                "type": "string",
                "description": "Flow name, used when flow_id is not given.",
            },
            flow_token={
                "type": "string",
                "description": "Your token echoed back in flow responses.",
            },
            flow_action={
                "type": "string",
                "enum": ["navigate", "data_exchange"],
                "description": "navigate opens a screen, data_exchange calls your flow endpoint.",
            },
            screen={
                "type": "string",
                "description": "First screen ID when flow_action is navigate.",
            },
            data={
                "type": "object",
                "description": "Initial screen data when flow_action is navigate.",
            },
            mode={
                "type": "string",
                "enum": ["draft", "published"],
                "description": "Send a draft flow for testing. Defaults to published.",
            },
            header_text=_HEADER_TEXT,
            footer_text=_FOOTER_TEXT,
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "body_text", "flow_cta"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_interactive",
        "Send a product, catalog, carousel, address or other interactive message object",
        _send_props(
            interactive={
                "type": "object",
                "description": "Interactive object as defined by the Cloud API for the chosen type.",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": [
                            "button",
                            "list",
                            "cta_url",
                            "flow",
                            "location_request_message",
                            "address_message",
                            "product",
                            "product_list",
                            "catalog_message",
                            "carousel",
                            "call_permission_request",
                            "voice_call",
                        ],
                    },
                    "header": {"type": "object"},
                    "body": {"type": "object"},
                    "footer": {"type": "object"},
                    "action": {"type": "object"},
                },
                "required": ["type"],
            }
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["to", "interactive"],
        destructive=True,
    ),
    _cap(
        "whatsapp.send_typing_indicator",
        "Mark a message as read and show a typing indicator for up to 25 seconds",
        _phone_props(message_id=_MESSAGE_ID),
        scope="wa_send",
        required_scopes=_SEND,
        required=["message_id"],
    ),
    _cap(
        "whatsapp.send_marketing_template",
        "Send a marketing template through the Marketing Messages API",
        {
            "to": {
                "type": "string",
                "description": "Recipient phone number in E.164 without '+'.",
            },
            "template_name": _TEMPLATE_NAME,
            "language": _LANGUAGE,
            "components": _COMPONENTS,
            "product_policy": {
                "type": "string",
                "enum": ["CLOUD_API_FALLBACK", "STRICT"],
                "description": "STRICT fails instead of falling back to the Cloud API.",
            },
            "message_activity_sharing": {
                "type": "boolean",
                "description": "Share message activity with Meta for ads measurement.",
            },
            "phone_number_id": _PHONE_NUMBER_ID,
            "api_version": _API_VERSION,
        },
        scope="wa_send",
        required_scopes=_MARKETING,
        required=["to", "template_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_media",
        "Delete an uploaded media file",
        _node_props(
            media_id=_MEDIA_ID,
            phone_number_id={
                "type": "string",
                "description": "Only delete if the media belongs to this phone number ID.",
            },
        ),
        scope="wa_send",
        required_scopes=_SEND,
        required=["media_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.upload_file_handle",
        "Upload a file with the Resumable Upload API and get a handle for profiles and templates",
        _node_props(
            app_id={
                "type": "string",
                "description": "Meta app ID that owns the access token, from the App Dashboard.",
            },
            content_b64={
                "type": "string",
                "description": "Base64-encoded file bytes.",
            },
            mime_type={
                "type": "string",
                "enum": [
                    "application/pdf",
                    "image/jpeg",
                    "image/jpg",
                    "image/png",
                    "video/mp4",
                ],
                "description": "MIME type of the file.",
            },
            filename={
                "type": "string",
                "description": "File name sent with the upload. Defaults to file.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["app_id", "content_b64", "mime_type"],
        destructive=True,
    ),
]

# ---- Phone numbers and profile ---------------------------------------------

CAPABILITIES += [
    _cap(
        "whatsapp.list_phone_numbers",
        "List the phone numbers on the WhatsApp Business Account",
        _waba_props(
            fields=_FIELDS,
            sort={
                "type": "string",
                "enum": [
                    "creation_time.asc",
                    "creation_time.desc",
                    "last_onboarded_time.asc",
                    "last_onboarded_time.desc",
                ],
                "description": "Sort order for the results.",
            },
            account_mode={
                "type": "string",
                "enum": ["SANDBOX", "LIVE"],
                "description": "Only return numbers in this account mode.",
            },
            **_PAGE,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.add_phone_number",
        "Add a phone number to the WhatsApp Business Account",
        _waba_props(
            cc={
                "type": "string",
                "description": "Country calling code without '+', such as 1.",
            },
            phone_number={
                "type": "string",
                "description": "Phone number without the country code.",
            },
            verified_name={
                "type": "string",
                "description": "Display name to submit for review.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["cc", "phone_number", "verified_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_phone_number",
        "Get a phone number's status, quality rating, throughput and limits",
        _phone_props(fields=_FIELDS),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.set_two_step_pin",
        "Set or change the two-step verification PIN of a phone number",
        _phone_props(pin={"type": "string", "description": "New 6-digit PIN."}),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["pin"],
        destructive=True,
    ),
    _cap(
        "whatsapp.request_display_name_change",
        "Submit a new display name for review",
        _phone_props(
            new_display_name={
                "type": "string",
                "description": "Display name to submit.",
            }
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["new_display_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.set_phone_webhook_override",
        "Set or clear the webhook callback URL override for a phone number",
        _phone_props(
            override_callback_uri={
                "type": "string",
                "description": "HTTPS callback URL. Send an empty string to clear the override.",
            },
            verify_token={
                "type": "string",
                "description": "Verify token your endpoint expects during the webhook handshake.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["override_callback_uri"],
        destructive=True,
    ),
    _cap(
        "whatsapp.request_verification_code",
        "Send a phone number verification code by SMS or voice call",
        _phone_props(
            code_method={
                "type": "string",
                "enum": ["SMS", "VOICE"],
                "description": "How the code is delivered.",
            },
            language={
                "type": "string",
                "description": "Language code for the message, such as en_US.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["code_method"],
        destructive=True,
    ),
    _cap(
        "whatsapp.verify_code",
        "Verify a phone number with the code from request_verification_code",
        _phone_props(
            code={
                "type": "string",
                "description": "Code received by SMS or voice call.",
            }
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["code"],
        destructive=True,
    ),
    _cap(
        "whatsapp.register_phone_number",
        "Register a phone number for Cloud API use",
        _phone_props(
            pin={
                "type": "string",
                "description": "6-digit two-step verification PIN to set.",
            },
            data_localization_region={
                "type": "string",
                "description": "Two-letter country code for local storage, such as IN or DE.",
            },
        ),
        scope="wa_manage",
        required_scopes=_SEND,
        required=["pin"],
        destructive=True,
    ),
    _cap(
        "whatsapp.deregister_phone_number",
        "Deregister a phone number from the Cloud API",
        _phone_props(),
        scope="wa_manage",
        required_scopes=_SEND,
        required=["phone_number_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_phone_settings",
        "Get calling, identity check, encryption and storage settings of a phone number",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.update_phone_settings",
        "Update one settings group of a phone number (calling, identity, encryption or storage)",
        _phone_props(
            calling={
                "type": "object",
                "description": "Calling settings: status, call_icon_visibility, call_hours, sip, video.",
                "properties": {
                    "status": {"type": "string", "enum": ["enabled", "disabled"]},
                    "call_icon_visibility": {"type": "string"},
                    "call_hours": {"type": "object"},
                    "callback_permission_status": {
                        "type": "string",
                        "enum": ["enabled", "disabled"],
                    },
                    "sip": {"type": "object"},
                    "video": {"type": "object"},
                    "srtp_key_exchange_protocol": {
                        "type": "string",
                        "enum": ["DTLS-SRTP", "SDES-SRTP"],
                    },
                },
            },
            user_identity_change={
                "type": "object",
                "description": "Identity check: set enable_identity_key_check to true or false.",
                "properties": {"enable_identity_key_check": {"type": "boolean"}},
            },
            payload_encryption={
                "type": "object",
                "description": "Payload encryption: status and client_encryption_key (base64 key).",
                "properties": {
                    "status": {"type": "string", "enum": ["enabled", "disabled"]},
                    "client_encryption_key": {"type": "string"},
                },
            },
            storage_configuration={
                "type": "object",
                "description": "Local storage: status and data_localization_region.",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["DEFAULT", "IN_COUNTRY_STORAGE_ENABLED"],
                    },
                    "data_localization_region": {"type": "string"},
                },
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        destructive=True,
    ),
    _cap(
        "whatsapp.get_conversational_automation",
        "Get the welcome message, ice breakers and commands of a phone number",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.update_conversational_automation",
        "Configure the welcome message, ice breakers and commands of a phone number",
        _phone_props(
            enable_welcome_message={
                "type": "boolean",
                "description": "Send a welcome webhook when a user opens a chat for the first time.",
            },
            prompts={
                **_STRING_LIST,
                "maxItems": 4,
                "description": "Ice breaker prompts shown to new users, up to 4.",
            },
            commands={
                "type": "array",
                "maxItems": 30,
                "description": "Slash commands with command_name and command_description.",
                "items": {
                    "type": "object",
                    "properties": {
                        "command_name": {"type": "string"},
                        "command_description": {"type": "string"},
                    },
                    "required": ["command_name", "command_description"],
                },
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        destructive=True,
    ),
    _cap(
        "whatsapp.update_business_profile",
        "Update the WhatsApp Business profile of a phone number",
        _phone_props(
            about={
                "type": "string",
                "description": "About text, up to 139 characters.",
            },
            address={"type": "string", "description": "Business address."},
            description={"type": "string", "description": "Business description."},
            email={"type": "string", "description": "Contact email address."},
            websites={
                **_STRING_LIST,
                "maxItems": 2,
                "description": "Up to two website URLs.",
            },
            vertical={
                "type": "string",
                "description": "Industry such as RETAIL, RESTAURANT or PROF_SERVICES.",
            },
            profile_picture_handle={
                "type": "string",
                "description": "Handle for a new profile picture from upload_file_handle.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        destructive=True,
    ),
    _cap(
        "whatsapp.get_official_business_account",
        "Get the Official Business Account (blue check) status of a phone number",
        _phone_props(fields=_FIELDS),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.request_official_business_account",
        "Apply for Official Business Account status for a phone number",
        _phone_props(
            business_website_url={
                "type": "string",
                "description": "Official business website.",
            },
            primary_country_of_operation={
                "type": "string",
                "description": "Country where the business mainly operates.",
            },
            primary_language={
                "type": "string",
                "description": "Main language of the business.",
            },
            parent_business_or_brand={
                "type": "string",
                "description": "Parent business or brand.",
            },
            supporting_links={
                **_STRING_LIST,
                "minItems": 5,
                "maxItems": 10,
                "description": "5 to 10 links such as news articles that show notability.",
            },
            additional_supporting_information={
                "type": "string",
                "description": "Extra context for the reviewers.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["business_website_url", "primary_country_of_operation"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_commerce_settings",
        "Get the cart and catalog visibility settings of a phone number",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.update_commerce_settings",
        "Turn the shopping cart or catalog storefront on or off",
        _phone_props(
            is_cart_enabled={
                "type": "boolean",
                "description": "Show the cart icon in chats.",
            },
            is_catalog_visible={
                "type": "boolean",
                "description": "Show the catalog storefront icon.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        destructive=True,
    ),
    _cap(
        "whatsapp.get_business_compliance_info",
        "Get the India business compliance details of a phone number",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.update_business_compliance_info",
        "Set the India business compliance details of a phone number",
        _phone_props(
            entity_name={
                "type": "string",
                "description": "Legal name of the business.",
            },
            entity_type={
                "type": "string",
                "description": "Entity type such as LIMITED_LIABILITY_PARTNERSHIP or OTHER.",
            },
            entity_type_custom={
                "type": "string",
                "description": "Entity type text when entity_type is OTHER.",
            },
            is_registered={
                "type": "boolean",
                "description": "Whether the entity is registered.",
            },
            grievance_officer_details={
                "type": "object",
                "description": "Grievance officer name, email, and mobile or landline number.",
                "properties": {
                    "name": {"type": "string"},
                    "email": {"type": "string"},
                    "mobile_number": {"type": "string"},
                    "landline_number": {"type": "string"},
                },
                "required": ["name", "email"],
            },
            customer_care_details={
                "type": "object",
                "description": "Customer care email, and mobile or landline number.",
                "properties": {
                    "email": {"type": "string"},
                    "mobile_number": {"type": "string"},
                    "landline_number": {"type": "string"},
                },
                "required": ["email"],
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=[
            "entity_name",
            "entity_type",
            "grievance_officer_details",
            "customer_care_details",
        ],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_business_encryption",
        "Get the business public key used for Flows payload encryption",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_SEND,
    ),
    _cap(
        "whatsapp.set_business_public_key",
        "Upload and sign the business public key used for Flows payload encryption",
        _phone_props(
            business_public_key={
                "type": "string",
                "description": "RSA public key in PEM format.",
            }
        ),
        scope="wa_manage",
        required_scopes=_SEND,
        required=["business_public_key"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_health_status",
        "Check whether a phone number, WABA, template or app can send messages",
        _phone_props(
            node_id={
                "type": "string",
                "description": "Phone number, WABA, template or app ID. Defaults to the phone number.",
            }
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.get_call_permissions",
        "Check whether the business may call a WhatsApp user",
        _phone_props(
            user_wa_id={
                "type": "string",
                "description": "WhatsApp ID of the user, from a webhook.",
            }
        ),
        scope="wa_account_read",
        required_scopes=_SEND,
        required=["user_wa_id"],
    ),
]

# ---- Block users ------------------------------------------------------------

_USERS = {
    **_STRING_LIST,
    "minItems": 1,
    "description": "Phone numbers or WhatsApp IDs of the users.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.list_blocked_users",
        "List users blocked by a phone number",
        _phone_props(**_PAGE),
        scope="wa_account_read",
        required_scopes=_SEND,
    ),
    _cap(
        "whatsapp.block_users",
        "Block users who messaged the business in the last 24 hours",
        _phone_props(users=_USERS),
        scope="wa_manage",
        required_scopes=_SEND,
        required=["users"],
        destructive=True,
    ),
    _cap(
        "whatsapp.unblock_users",
        "Remove WhatsApp users from this phone number's block list",
        _phone_props(users=_USERS),
        scope="wa_manage",
        required_scopes=_SEND,
        required=["users"],
        destructive=True,
    ),
]

# ---- QR codes ---------------------------------------------------------------

_PREFILLED = {
    "type": "string",
    "maxLength": 140,
    "description": "Message pre-filled in the chat when the code is scanned.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.list_qr_codes",
        "List QR codes and short links of a phone number",
        _phone_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.get_qr_code",
        "Get a QR code and short link",
        _phone_props(code=_QR_CODE),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["code"],
    ),
    _cap(
        "whatsapp.create_qr_code",
        "Create a QR code and short link that opens a chat with a pre-filled message",
        _phone_props(
            prefilled_message=_PREFILLED,
            generate_qr_image={
                "type": "string",
                "enum": ["PNG", "SVG"],
                "default": "PNG",
                "description": "Image format of the returned QR code URL.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["prefilled_message"],
        destructive=True,
    ),
    _cap(
        "whatsapp.update_qr_code",
        "Change the pre-filled message of a QR code",
        _phone_props(code=_QR_CODE, prefilled_message=_PREFILLED),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["code", "prefilled_message"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_qr_code",
        "Delete a QR code and short link",
        _phone_props(code=_QR_CODE),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["code"],
        destructive=True,
    ),
]

# ---- Templates --------------------------------------------------------------

_CATEGORY = {
    "type": "string",
    "enum": ["MARKETING", "UTILITY", "AUTHENTICATION"],
    "description": "Template category.",
}
_TEMPLATE_IDS = {
    **_STRING_LIST,
    "minItems": 1,
    "maxItems": 100,
    "description": "Template IDs from list_templates.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.get_template",
        "Get a message template by ID",
        _node_props(template_id=_TEMPLATE_ID, fields=_FIELDS),
        scope="wa_read",
        required_scopes=_ADMIN,
        required=["template_id"],
    ),
    _cap(
        "whatsapp.create_template",
        "Create a message template and submit it for review",
        _waba_props(
            name={
                "type": "string",
                "description": "Template name: lowercase letters, numbers and underscores.",
            },
            language={"type": "string", "description": "Language code such as en_US."},
            category=_CATEGORY,
            components={
                "type": "array",
                "items": {"type": "object"},
                "description": "HEADER, BODY, FOOTER and BUTTONS components with examples.",
            },
            parameter_format={
                "type": "string",
                "enum": ["POSITIONAL", "NAMED"],
                "description": "Use {{1}} style or {{name}} style variables.",
            },
            allow_category_change={
                "type": "boolean",
                "description": "Let Meta assign the category it finds correct.",
            },
            message_send_ttl_seconds={
                "type": "integer",
                "description": "Seconds WhatsApp keeps trying to deliver messages from this template.",
            },
            cta_url_link_tracking_opted_out={
                "type": "boolean",
                "description": "Turn off click tracking on URL buttons.",
            },
            sub_category={
                "type": "string",
                "description": "Sub-category such as ORDER_DETAILS or ORDER_STATUS.",
            },
            library_template_name={
                "type": "string",
                "description": "Template library name from list_template_library to copy.",
            },
            library_template_button_inputs={
                "type": "array",
                "items": {"type": "object"},
                "description": "Button values when copying a library template.",
            },
            library_template_body_inputs={
                "type": "object",
                "description": "Body values when copying a library template.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name", "language", "category"],
        destructive=True,
    ),
    _cap(
        "whatsapp.update_template",
        "Edit the components or category of a message template",
        _node_props(
            template_id=_TEMPLATE_ID,
            components={
                "type": "array",
                "items": {"type": "object"},
                "description": "Replacement components for the template.",
            },
            category=_CATEGORY,
            parameter_format={
                "type": "string",
                "enum": ["POSITIONAL", "NAMED"],
                "description": "Use {{1}} style or {{name}} style variables.",
            },
            message_send_ttl_seconds={
                "type": "integer",
                "description": "Seconds WhatsApp keeps trying to deliver messages from this template.",
            },
            cta_url_link_tracking_opted_out={
                "type": "boolean",
                "description": "Turn off click tracking on URL buttons.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_template",
        "Delete a template by name (all languages) or by name and template ID",
        _waba_props(
            name={
                "type": "string",
                "description": "Template name from list_templates.",
            },
            template_id={
                **_TEMPLATE_ID,
                "description": "Template ID from list_templates to delete one language only.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.compare_templates",
        "Compare send counts and block rates of two templates",
        _node_props(
            template_id=_TEMPLATE_ID,
            compare_template_id={
                **_TEMPLATE_ID,
                "description": "Second template ID from list_templates.",
            },
            start=_START,
            end=_END,
        ),
        scope="wa_read",
        required_scopes=_ADMIN,
        required=["template_id", "compare_template_id", "start", "end"],
    ),
    _cap(
        "whatsapp.list_template_library",
        "Browse pre-written utility and authentication templates in the template library",
        _node_props(
            search={
                "type": "string",
                "description": "Text to search in template content and names.",
            },
            topic={
                "type": "string",
                "description": "Topic such as ORDER_MANAGEMENT or PAYMENTS.",
            },
            usecase={
                "type": "string",
                "description": "Use case such as SHIPMENT_CONFIRMATION.",
            },
            industry={"type": "string", "description": "Industry such as E_COMMERCE."},
            language={"type": "string", "description": "Language code such as en_US."},
            name={"type": "string", "description": "Exact library template name."},
            **_PAGE,
        ),
        scope="wa_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.upsert_authentication_templates",
        "Create or update an authentication template in several languages at once",
        _waba_props(
            name={"type": "string", "description": "Template name."},
            languages={
                **_STRING_LIST,
                "description": "Language codes such as en_US and es_ES.",
            },
            components={
                "type": "array",
                "items": {"type": "object"},
                "description": "BODY, FOOTER and OTP BUTTONS components.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name", "languages", "components"],
        destructive=True,
    ),
    _cap(
        "whatsapp.migrate_templates",
        "Copy approved templates from another WhatsApp Business Account into this one",
        _waba_props(
            source_waba_id={
                "type": "string",
                "description": "WABA ID to copy templates from.",
            },
            page_number={
                "type": "integer",
                "minimum": 0,
                "description": "Zero-based batch number when migrating more than one batch.",
            },
            count={
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "description": "Batch size, up to 500.",
            },
            template_ids={
                **_STRING_LIST,
                "description": "Only migrate these source template IDs.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["source_waba_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.preview_authentication_templates",
        "Preview the localized text of authentication templates",
        _waba_props(
            button_types={
                **_STRING_LIST,
                "description": "Button types to include, such as OTP.",
            },
            languages={
                **_STRING_LIST,
                "description": "Language codes to preview. Defaults to all.",
            },
            add_security_recommendation={
                "type": "boolean",
                "description": "Include the security recommendation sentence.",
            },
            code_expiration_minutes={
                "type": "integer",
                "minimum": 1,
                "maximum": 90,
                "description": "Include the code expiry footer for this many minutes.",
            },
        ),
        scope="wa_read",
        required_scopes=_ADMIN,
        required=["button_types"],
    ),
    _cap(
        "whatsapp.unpause_template",
        "Unpause a template that was paused for low quality",
        _node_props(template_id=_TEMPLATE_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.archive_templates",
        "Archive up to 100 templates",
        _waba_props(template_ids=_TEMPLATE_IDS),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_ids"],
        destructive=True,
    ),
    _cap(
        "whatsapp.unarchive_templates",
        "Restore up to 100 archived templates",
        _waba_props(template_ids=_TEMPLATE_IDS),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_ids"],
        destructive=True,
    ),
    _cap(
        "whatsapp.create_template_group",
        "Group templates together for combined analytics",
        _waba_props(
            name={
                "type": "string",
                "maxLength": 256,
                "description": "Unique group name.",
            },
            description={
                "type": "string",
                "maxLength": 512,
                "description": "Group description.",
            },
            template_ids={
                **_STRING_LIST,
                "description": "Template IDs from list_templates.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name", "template_ids"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_template_groups",
        "List the WABA's template groups with their names and IDs",
        _waba_props(fields=_FIELDS, **_PAGE),
        scope="wa_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.get_template_group",
        "Get a template group and its templates",
        _node_props(template_group_id=_TEMPLATE_GROUP_ID),
        scope="wa_read",
        required_scopes=_ADMIN,
        required=["template_group_id"],
    ),
    _cap(
        "whatsapp.update_template_group",
        "Rename a template group or add and remove templates",
        _node_props(
            template_group_id=_TEMPLATE_GROUP_ID,
            name={"type": "string", "maxLength": 256, "description": "New group name."},
            description={
                "type": "string",
                "maxLength": 512,
                "description": "New description.",
            },
            add_templates={**_STRING_LIST, "description": "Template IDs to add."},
            remove_templates={**_STRING_LIST, "description": "Template IDs to remove."},
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_group_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_template_group",
        "Delete a template group (templates are kept)",
        _node_props(template_group_id=_TEMPLATE_GROUP_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["template_group_id"],
        destructive=True,
    ),
]

# ---- WhatsApp Business Account and analytics -------------------------------

_GRANULARITY = {
    "type": "string",
    "enum": ["HALF_HOUR", "DAILY", "MONTHLY"],
    "description": "Size of each data point.",
}
_PHONE_FILTER = {
    **_STRING_LIST,
    "description": "Only include these display phone numbers. Leave empty for all.",
}
_COUNTRY_FILTER = {
    **_STRING_LIST,
    "description": "Only include these two-letter country codes.",
}
_WABA_TZ = {
    "type": "boolean",
    "description": "Interpret dates in the WABA time zone; start and end must then be YYYY-MM-DD.",
}
_ANALYTICS_RANGE = {
    "start": {
        "type": "string",
        "description": "Start as a UNIX timestamp, or YYYY-MM-DD when use_waba_timezone is true.",
    },
    "end": {
        "type": "string",
        "description": "End as a UNIX timestamp, or YYYY-MM-DD when use_waba_timezone is true.",
    },
}

CAPABILITIES += [
    _cap(
        "whatsapp.get_business_account",
        "Get the WhatsApp Business Account name, currency, time zone and review status",
        _waba_props(fields=_FIELDS),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.update_business_account",
        "Rename the WABA, change its time zone, or turn on template insights",
        _waba_props(
            name={"type": "string", "description": "New account name."},
            timezone_id={
                "type": "string",
                "description": "Time zone ID from Meta's time zone table.",
            },
            enable_template_insights={
                "type": "boolean",
                "description": "Turn on template analytics. This cannot be turned off.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        destructive=True,
    ),
    _cap(
        "whatsapp.list_subscribed_apps",
        "List apps subscribed to the WABA's webhooks",
        _waba_props(),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.subscribe_app",
        "Subscribe your app to the WABA's webhooks, optionally with a callback override",
        {
            "waba_id": {
                "type": "string",
                "description": "WhatsApp Business Account ID from WhatsApp Manager.",
            },
            "override_callback_uri": {
                "type": "string",
                "description": "HTTPS callback URL used for this WABA instead of the app default.",
            },
            "verify_token": {
                "type": "string",
                "description": "Verify token your endpoint expects during the webhook handshake.",
            },
            "api_version": _API_VERSION,
        },
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["waba_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.unsubscribe_app",
        "Unsubscribe your app from the WABA's webhooks",
        {
            "waba_id": {
                "type": "string",
                "description": "WhatsApp Business Account ID from WhatsApp Manager.",
            },
            "api_version": _API_VERSION,
        },
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["waba_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_product_catalogs",
        "List the product catalog connected to the WABA for product and catalog messages",
        _waba_props(fields=_FIELDS, **_PAGE),
        scope="wa_account_read",
        required_scopes=_CATALOG,
    ),
    _cap(
        "whatsapp.list_activities",
        "List the WABA activity log",
        _waba_props(fields=_FIELDS, **_PAGE),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.get_messaging_analytics",
        "Get sent and delivered message counts for the WABA",
        _waba_props(
            start=_START,
            end=_END,
            granularity={
                "type": "string",
                "enum": ["HALF_HOUR", "DAY", "MONTH"],
                "description": "Size of each data point.",
            },
            phone_numbers=_PHONE_FILTER,
            product_types={
                "type": "array",
                "items": {"type": "integer", "enum": [0, 2, 100]},
                "description": "0 for template, 2 for non-template, 100 for incoming messages.",
            },
            country_codes=_COUNTRY_FILTER,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "granularity"],
    ),
    _cap(
        "whatsapp.get_pricing_analytics",
        "Get message volume and cost by pricing category for the WABA",
        _waba_props(
            start=_START,
            end=_END,
            granularity=_GRANULARITY,
            phone_numbers=_PHONE_FILTER,
            country_codes=_COUNTRY_FILTER,
            metric_types={
                "type": "array",
                "items": {"type": "string", "enum": ["COST", "VOLUME"]},
                "description": "Metrics to return. Leave empty for all.",
            },
            pricing_types={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["FREE_CUSTOMER_SERVICE", "FREE_ENTRY_POINT", "REGULAR"],
                },
                "description": "Only include these pricing types.",
            },
            pricing_categories={
                **_STRING_LIST,
                "description": "Only include categories such as MARKETING, UTILITY or SERVICE.",
            },
            dimensions={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "COUNTRY",
                        "PHONE",
                        "PRICING_CATEGORY",
                        "PRICING_TYPE",
                        "TIER",
                    ],
                },
                "description": "Breakdowns to add to each data point.",
            },
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "granularity"],
    ),
    _cap(
        "whatsapp.get_call_analytics",
        "Get call counts, cost and average duration for the WABA",
        _waba_props(
            start=_START,
            end=_END,
            granularity=_GRANULARITY,
            phone_numbers=_PHONE_FILTER,
            country_codes=_COUNTRY_FILTER,
            directions={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["USER_INITIATED", "BUSINESS_INITIATED"],
                },
                "description": "Only include these call directions.",
            },
            dimensions={
                "type": "array",
                "items": {"type": "string", "enum": ["phone", "direction", "country"]},
                "description": "Breakdowns to add to each data point.",
            },
            metric_types={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["COUNT", "COST", "AVERAGE_DURATION"],
                },
                "description": "Metrics to return. Leave empty for all.",
            },
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "granularity"],
    ),
    _cap(
        "whatsapp.get_template_analytics",
        "Get daily sent, delivered, read, click and cost metrics for up to 10 templates",
        _waba_props(
            **_ANALYTICS_RANGE,
            template_ids={
                **_STRING_LIST,
                "minItems": 1,
                "maxItems": 10,
                "description": "Up to 10 template IDs from list_templates.",
            },
            metric_types={
                **_STRING_LIST,
                "description": "Metrics such as SENT, DELIVERED, READ, CLICKED or COST.",
            },
            product_type={
                "type": "string",
                "enum": ["CLOUD_API", "MARKETING_MESSAGES_LITE_API"],
                "description": "Which sending API to report on. Defaults to CLOUD_API.",
            },
            use_waba_timezone=_WABA_TZ,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "template_ids"],
    ),
    _cap(
        "whatsapp.get_template_group_analytics",
        "Get daily metrics for up to 10 template groups",
        _waba_props(
            **_ANALYTICS_RANGE,
            template_group_ids={
                **_STRING_LIST,
                "minItems": 1,
                "maxItems": 10,
                "description": "Template group IDs from create_template_group.",
            },
            metric_types={
                **_STRING_LIST,
                "description": "Metrics such as sent, delivered, read, clicked or cost.",
            },
            use_waba_timezone=_WABA_TZ,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "template_group_ids"],
    ),
    _cap(
        "whatsapp.get_group_analytics",
        "Get daily message and membership metrics for a group",
        _waba_props(
            start=_START,
            end=_END,
            group_ids={
                **_STRING_LIST,
                "minItems": 1,
                "maxItems": 1,
                "description": "One group ID from list_groups.",
            },
            metric_types={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "SENT",
                        "DELIVERED",
                        "READ",
                        "PARTICIPANTS_JOINED",
                        "PARTICIPANTS_LEFT",
                    ],
                },
                "description": "Metrics to return.",
            },
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["start", "end", "group_ids", "metric_types"],
    ),
]

_SEQUENCE_ID = {
    "type": "string",
    "description": "Welcome message sequence ID from list_welcome_message_sequences.",
    "x-enum-from": "whatsapp.list_welcome_message_sequences",
    "x-enum-value-path": "$.sequences[*].sequence_id",
    "x-enum-label-path": "$.sequences[*].name",
}
_SEQUENCE_FIELDS = {
    "text": {
        "type": "string",
        "description": "Welcome message text sent when someone taps the ad.",
    },
    "prefilled_message": {
        "type": "string",
        "description": "Message prefilled in the user's compose box.",
    },
    "ice_breakers": {
        **_STRING_LIST,
        "maxItems": 3,
        "description": "Up to 3 quick reply titles shown under the welcome message.",
    },
}

CAPABILITIES += [
    _cap(
        "whatsapp.list_schedules",
        "List campaign schedules of the WABA",
        _waba_props(fields=_FIELDS, **_PAGE),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.create_schedule",
        "Schedule a template campaign to an audience at a set time",
        _waba_props(
            template_id=_TEMPLATE_ID,
            audience_id={
                "type": "string",
                "description": "Audience ID for the campaign, from Meta Ads Manager.",
            },
            name={"type": "string", "description": "Schedule name."},
            description={"type": "string", "description": "Schedule description."},
            delivery_time={
                "type": "integer",
                "description": "Delivery time as a UNIX timestamp in seconds.",
            },
            phone_number_id=_PHONE_NUMBER_ID,
        ),
        scope="wa_send",
        required_scopes=_MANAGE,
        required=["template_id", "audience_id", "name", "description", "delivery_time"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_welcome_message_sequences",
        "List Click-to-WhatsApp ad welcome message sequences",
        _waba_props(
            sequence_id={
                "type": "string",
                "description": "Only return this sequence ID. Leave empty for all.",
            },
            limit=_LIMIT,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.create_welcome_message_sequence",
        "Create a welcome message sequence for Click-to-WhatsApp ads",
        _waba_props(
            name={"type": "string", "description": "Sequence name."},
            **_SEQUENCE_FIELDS,
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name", "text"],
        destructive=True,
    ),
    _cap(
        "whatsapp.update_welcome_message_sequence",
        "Rename a welcome message sequence or replace its content",
        _waba_props(
            sequence_id=_SEQUENCE_ID,
            name={"type": "string", "description": "New sequence name."},
            **_SEQUENCE_FIELDS,
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["sequence_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_welcome_message_sequence",
        "Delete a welcome message sequence not linked to an active ad",
        _waba_props(sequence_id=_SEQUENCE_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["sequence_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_message_history_events",
        "List delivery status events of a message history entry",
        _node_props(
            message_history_id={
                "type": "string",
                "description": "Message history ID returned by Meta's message history APIs.",
            },
            delivery_status={
                "type": "string",
                "enum": ["ACCEPTED", "DELIVERED", "ERROR", "READ", "SENT"],
                "description": "Only return events with this delivery status.",
            },
            fields=_FIELDS,
            **_PAGE,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["message_history_id"],
    ),
    _cap(
        "whatsapp.get_bot",
        "Get a WhatsApp Business bot's prompts, commands and welcome message setting",
        _node_props(
            bot_id={
                "type": "string",
                "description": "WhatsApp Business bot ID from Business Manager.",
            },
            fields=_FIELDS,
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["bot_id"],
    ),
]

# ---- Payments (India) -------------------------------------------------------

_CONFIG_NAME = {
    "type": "string",
    "description": "Payment configuration name from list_payment_configurations.",
    "x-enum-from": "whatsapp.list_payment_configurations",
    "x-enum-value-path": "$.payment_configurations[*].configuration_name",
    "x-enum-label-path": "$.payment_configurations[*].configuration_name",
}
_REDIRECT_URL = {
    "type": "string",
    "description": "URL the merchant lands on after linking the payment gateway.",
}
_REFERENCE_ID = {
    "type": "string",
    "description": "Order reference_id sent in the order_details message.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.list_payment_configurations",
        "List payment configurations linked to the WABA",
        _waba_props(),
        scope="wa_payments",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.get_payment_configuration",
        "Get one payment configuration and its gateway status",
        _waba_props(configuration_name=_CONFIG_NAME),
        scope="wa_payments",
        required_scopes=_ADMIN,
        required=["configuration_name"],
    ),
    _cap(
        "whatsapp.create_payment_configuration",
        "Create a payment configuration; gateway types return an OAuth link to finish linking",
        _waba_props(
            configuration_name={
                "type": "string",
                "description": "Unique name later used in order_details messages.",
            },
            provider_name={
                "type": "string",
                "enum": ["upi_vpa", "razorpay", "payu", "zaakpay"],
                "description": "Payment gateway, or upi_vpa for a merchant UPI handle.",
            },
            merchant_category_code={
                "type": "string",
                "description": "Merchant category code (MCC) such as 0000.",
            },
            purpose_code={
                "type": "string",
                "description": "UPI purpose code such as 00.",
            },
            merchant_vpa={
                "type": "string",
                "description": "Merchant UPI handle. Required when provider_name is upi_vpa.",
            },
            redirect_url=_REDIRECT_URL,
        ),
        scope="wa_payments",
        required_scopes=_ADMIN,
        required=["configuration_name", "provider_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.update_payment_configuration",
        "Link or change the data endpoint used by checkout button templates",
        _waba_props(
            configuration_name=_CONFIG_NAME,
            data_endpoint_url={
                "type": "string",
                "description": "HTTPS endpoint WhatsApp calls for coupons, shipping and inventory.",
            },
        ),
        scope="wa_payments",
        required_scopes=_ADMIN,
        required=["configuration_name", "data_endpoint_url"],
        destructive=True,
    ),
    _cap(
        "whatsapp.generate_payment_oauth_link",
        "Generate a new gateway OAuth link for a payment configuration",
        _waba_props(configuration_name=_CONFIG_NAME, redirect_url=_REDIRECT_URL),
        scope="wa_payments",
        required_scopes=_ADMIN,
        required=["configuration_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_payment_configuration",
        "Remove a payment configuration",
        _waba_props(configuration_name=_CONFIG_NAME),
        scope="wa_payments",
        required_scopes=_ADMIN,
        required=["configuration_name"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_payment_status",
        "Look up the payment status, transactions and refunds of an order",
        _phone_props(configuration_name=_CONFIG_NAME, reference_id=_REFERENCE_ID),
        scope="wa_payments",
        required_scopes=_SEND,
        required=["configuration_name", "reference_id"],
    ),
    _cap(
        "whatsapp.refund_payment",
        "Refund an order paid through a payment gateway (INR); each call starts a new refund",
        _phone_props(
            configuration_name=_CONFIG_NAME,
            reference_id=_REFERENCE_ID,
            amount_value={
                "type": "integer",
                "minimum": 1,
                "description": "Refund amount in paise (INR x 100), e.g. 1234 for 12.34.",
            },
            speed={
                "type": "string",
                "enum": ["normal", "instant"],
                "description": "Requested refund speed. The gateway may process it differently.",
            },
        ),
        scope="wa_payments",
        required_scopes=_SEND,
        required=["configuration_name", "reference_id", "amount_value"],
        destructive=True,
    ),
]

# ---- Flows ------------------------------------------------------------------

_FLOW_CATEGORIES = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": [
            "SIGN_UP",
            "SIGN_IN",
            "APPOINTMENT_BOOKING",
            "LEAD_GENERATION",
            "CONTACT_US",
            "CUSTOMER_SUPPORT",
            "SURVEY",
            "OTHER",
        ],
    },
    "description": "Flow categories.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.list_flows",
        "List WhatsApp Flows on the WABA",
        _waba_props(fields=_FIELDS, **_PAGE),
        scope="wa_account_read",
        required_scopes=_ADMIN,
    ),
    _cap(
        "whatsapp.create_flow",
        "Create a WhatsApp Flow, optionally from JSON or by cloning another flow",
        _waba_props(
            name={"type": "string", "description": "Flow name."},
            categories=_FLOW_CATEGORIES,
            flow_json={
                "type": "string",
                "description": "Flow JSON document as a string.",
            },
            clone_flow_id={
                **_FLOW_ID,
                "description": "Flow ID from list_flows to copy.",
            },
            endpoint_uri={
                "type": "string",
                "description": "HTTPS endpoint for data_exchange flows.",
            },
            publish={
                "type": "boolean",
                "description": "Publish right away when flow_json is valid.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["name", "categories"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_flow",
        "Get a flow's status, validation errors, preview link and health",
        _node_props(flow_id=_FLOW_ID, fields=_FIELDS),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["flow_id"],
    ),
    _cap(
        "whatsapp.get_flow_metrics",
        "Get endpoint request, error and latency metrics for a flow",
        _node_props(
            flow_id=_FLOW_ID,
            metric_name={
                "type": "string",
                "enum": [
                    "ENDPOINT_REQUEST_COUNT",
                    "ENDPOINT_REQUEST_ERROR",
                    "ENDPOINT_REQUEST_ERROR_RATE",
                    "ENDPOINT_REQUEST_LATENCY_SECONDS_CEIL",
                    "ENDPOINT_AVAILABILITY",
                ],
                "description": "Metric to return.",
            },
            granularity={
                "type": "string",
                "enum": ["DAY", "HOUR", "LIFETIME"],
                "description": "Size of each data point.",
            },
            since={"type": "string", "description": "Start date as YYYY-MM-DD."},
            until={"type": "string", "description": "End date as YYYY-MM-DD."},
        ),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["flow_id", "metric_name", "granularity"],
    ),
    _cap(
        "whatsapp.update_flow_metadata",
        "Rename a flow or change its categories or endpoint",
        _node_props(
            flow_id=_FLOW_ID,
            name={"type": "string", "description": "New flow name."},
            categories=_FLOW_CATEGORIES,
            endpoint_uri={
                "type": "string",
                "description": "HTTPS endpoint for data_exchange flows.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["flow_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.update_flow_json",
        "Replace the Flow JSON of a draft flow",
        _node_props(
            flow_id=_FLOW_ID,
            flow_json={
                "type": "string",
                "description": "Flow JSON document as a string.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["flow_id", "flow_json"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_flow_assets",
        "List a flow's assets with download links for its Flow JSON",
        _node_props(flow_id=_FLOW_ID),
        scope="wa_account_read",
        required_scopes=_ADMIN,
        required=["flow_id"],
    ),
    _cap(
        "whatsapp.publish_flow",
        "Publish a draft flow (cannot be edited afterwards)",
        _node_props(flow_id=_FLOW_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["flow_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.deprecate_flow",
        "Deprecate a published flow so it can no longer be sent",
        _node_props(flow_id=_FLOW_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["flow_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_flow",
        "Delete a draft flow",
        _node_props(flow_id=_FLOW_ID),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["flow_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.migrate_flows",
        "Copy flows from another WhatsApp Business Account into this one",
        _waba_props(
            source_waba_id={
                "type": "string",
                "description": "WABA ID to copy flows from.",
            },
            source_flow_names={
                **_STRING_LIST,
                "description": "Only copy flows with these names. Leave empty for all.",
            },
        ),
        scope="wa_manage",
        required_scopes=_ADMIN,
        required=["source_waba_id"],
        destructive=True,
    ),
]

# ---- Groups -----------------------------------------------------------------

_JOIN_REQUEST_IDS = {
    **_STRING_LIST,
    "minItems": 1,
    "description": "Join request IDs from list_group_join_requests.",
}

CAPABILITIES += [
    _cap(
        "whatsapp.create_group",
        "Create a group; the invite link arrives by webhook or get_group_invite_link",
        _phone_props(
            subject={"type": "string", "maxLength": 128, "description": "Group name."},
            description={
                "type": "string",
                "maxLength": 2048,
                "description": "Group description.",
            },
            join_approval_mode={
                "type": "string",
                "enum": ["approval_required", "auto_approve"],
                "description": "Whether people who use the invite link need approval to join.",
            },
        ),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["subject"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_groups",
        "List active groups of a phone number",
        _phone_props(
            limit={**_LIMIT, "maximum": 1024},
            after=_AFTER,
            before=_BEFORE,
        ),
        scope="wa_groups",
        required_scopes=_SEND,
    ),
    _cap(
        "whatsapp.get_group",
        "Get a group's subject, description, settings and participants",
        _node_props(group_id=_GROUP_ID, fields=_FIELDS),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
    ),
    _cap(
        "whatsapp.update_group",
        "Change a group's subject or description",
        _node_props(
            group_id=_GROUP_ID,
            subject={
                "type": "string",
                "maxLength": 128,
                "description": "New group name.",
            },
            description={
                "type": "string",
                "maxLength": 2048,
                "description": "New description.",
            },
        ),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_group",
        "Delete a group and remove all participants",
        _node_props(group_id=_GROUP_ID),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.get_group_invite_link",
        "Get a group's invite link",
        _node_props(group_id=_GROUP_ID),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
    ),
    _cap(
        "whatsapp.reset_group_invite_link",
        "Create a new invite link for a group, invalidating the old one",
        _node_props(group_id=_GROUP_ID),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.delete_group_invite_link",
        "Delete a group's invite link so nobody new can join with it",
        _node_props(group_id=_GROUP_ID),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
        destructive=True,
    ),
    _cap(
        "whatsapp.set_group_picture",
        "Set a group's profile picture from a square JPEG (5 MB max, 192x192 min)",
        _node_props(
            group_id=_GROUP_ID,
            content_b64={
                "type": "string",
                "description": "Base64-encoded JPEG image bytes.",
            },
        ),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id", "content_b64"],
        destructive=True,
    ),
    _cap(
        "whatsapp.remove_group_participants",
        "Remove up to 8 participants from a group",
        _node_props(
            group_id=_GROUP_ID,
            participants={
                **_STRING_LIST,
                "minItems": 1,
                "maxItems": 8,
                "description": "Phone numbers or WhatsApp IDs from get_group.",
            },
        ),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id", "participants"],
        destructive=True,
    ),
    _cap(
        "whatsapp.list_group_join_requests",
        "List pending requests to join a group",
        _node_props(group_id=_GROUP_ID, **_PAGE),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id"],
    ),
    _cap(
        "whatsapp.approve_group_join_requests",
        "Approve pending requests to join a group",
        _node_props(group_id=_GROUP_ID, join_request_ids=_JOIN_REQUEST_IDS),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id", "join_request_ids"],
        destructive=True,
    ),
    _cap(
        "whatsapp.reject_group_join_requests",
        "Reject pending requests to join a group",
        _node_props(group_id=_GROUP_ID, join_request_ids=_JOIN_REQUEST_IDS),
        scope="wa_groups",
        required_scopes=_SEND,
        required=["group_id", "join_request_ids"],
        destructive=True,
    ),
]
