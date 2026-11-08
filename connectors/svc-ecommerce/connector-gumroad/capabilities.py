"""Gumroad connector capability declarations.

Gumroad's REST API surface is the indie-creator "sell digital goods" lane:
products, variants, offer codes, custom fields, sales, subscribers, license
keys, webhooks, payouts, tax data, audience emails, and the storefront
profile. OAuth scopes are space-delimited; each scope option below lists the
capabilities it unlocks.

Conventions applied:

- Anything that creates, changes, deletes, sends, or moves money is
  ``destructive``.
- Money fields are integer minor units of the relevant currency.
- ``product_id`` resolver-binds to ``gumroad.list_products``; child IDs
  (offer codes, variant categories, variants, custom fields) bind to their
  list capability and depend on ``product_id``.
"""

# --- Scope constants ---------------------------------------------------------

SCOPE_VIEW_PROFILE = "view_profile"
SCOPE_EDIT_PROFILE = "edit_profile"
SCOPE_EDIT_PRODUCTS = "edit_products"
SCOPE_VIEW_SALES = "view_sales"
SCOPE_MARK_SHIPPED = "mark_sales_as_shipped"
SCOPE_EDIT_SALES = "edit_sales"
SCOPE_VIEW_PAYOUTS = "view_payouts"
SCOPE_VIEW_TAX_DATA = "view_tax_data"
SCOPE_EDIT_EMAILS = "edit_emails"


# --- Shared property builders -----------------------------------------------


def _product_id_prop():
    return {
        "type": "string",
        "description": "Gumroad product ID",
        "x-enum-from": "gumroad.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].name",
    }


def _sale_id_prop():
    return {
        "type": "string",
        "description": "Sale ID from list_sales.",
    }


def _offer_code_id_prop():
    return {
        "type": "string",
        "description": "Gumroad offer code ID (scoped to a product)",
        "x-enum-from": "gumroad.list_offer_codes",
        "x-enum-from-args": {"product_id": "$param:product_id"},
        "x-enum-value-path": "$.offer_codes[*].id",
        "x-enum-label-path": "$.offer_codes[*].name",
        "x-enum-depends-on": ["product_id"],
    }


def _page_key_prop():
    return {
        "type": "string",
        "description": "Cursor from next_page_key in the previous response.",
    }


_REFUND_PERIODS = ["none", "7", "14", "30", "183"]


def _product_fields(editing: bool) -> dict:
    return {
        "name": {"type": "string", "description": "Product name shown to buyers."},
        "description": {
            "type": "string",
            "description": "Product description as HTML.",
        },
        "custom_permalink": {
            "type": "string",
            "description": "Custom URL slug (e.g. my-ebook for gumroad.com/l/my-ebook).",
        },
        "price": {
            "type": "integer",
            "minimum": 0,
            "format": "minor-units",
            "description": "Price in the smallest currency unit (e.g. 999 for 9.99).",
        },
        "price_currency_type": {
            "type": "string",
            "description": "ISO currency code such as usd or eur. Defaults to the account currency.",
        },
        "customizable_price": {
            "type": "boolean",
            "description": "Let buyers pay what they want (price becomes the minimum).",
        },
        "suggested_price_cents": {
            "type": "integer",
            "minimum": 0,
            "format": "minor-units",
            "description": "Suggested pay-what-you-want price in minor units.",
        },
        "max_purchase_count": {
            "type": "integer",
            "minimum": 0,
            "description": "Maximum number of copies that can be sold.",
        },
        "category": {
            "type": "string",
            "description": "Category path from list_categories (e.g. design/ui-and-web/figma).",
        },
        "tags": {
            "type": "array",
            "items": {"type": "string"},
            "description": (
                "Tags for the product. Replaces existing tags."
                if editing
                else "Tags for the product."
            ),
        },
        "custom_summary": {
            "type": "string",
            "description": "Short summary shown next to the buy button.",
        },
        "refund_period": {
            "type": "string",
            "enum": ["inherit", *_REFUND_PERIODS],
            "description": "Product refund window in days, none, or inherit for the account default.",
        },
        "refund_fine_print": {
            "type": "string",
            "description": "Fine print for the product refund policy. Empty clears it.",
        },
    }


def _rich_content_prop(description: str) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Existing page ID from get_product to keep or edit it.",
                },
                "title": {"type": "string", "description": "Page title."},
                "description": {
                    "type": "object",
                    "description": "Page body as a ProseMirror doc ({type: doc, content: [...]}).",
                },
            },
        },
    }


def _product_files_prop(editing: bool) -> dict:
    item = {
        "id": {
            "type": "string",
            "description": "Existing file ID from get_product. Resend it to keep that file.",
        },
        "url": {
            "type": "string",
            "format": "uri",
            "description": "file_url from complete_file_upload, or the file's current URL.",
        },
        "display_name": {
            "type": "string",
            "description": "File name shown to buyers.",
        },
        "description": {
            "type": "string",
            "description": "Short note shown under the file.",
        },
        "position": {
            "type": "integer",
            "minimum": 0,
            "description": "Display order, starting at 0.",
        },
        "stream_only": {
            "type": "boolean",
            "description": "Videos only: stream without allowing download.",
        },
    }
    if editing:
        item["external_id"] = {
            "type": "string",
            "description": "Your own ID for a new file. Echoed back in file_id_mappings.",
        }
    return {
        "type": "array",
        "description": (
            "Files on the product. Replaces the list: files left out are deleted."
            if editing
            else "Files to attach, each with a url from complete_file_upload."
        ),
        "items": {
            "type": "object",
            "properties": item,
            "required": [] if editing else ["url"],
        },
    }


def _upload_session_props() -> dict:
    return {
        "upload_id": {
            "type": "string",
            "description": "upload_id returned by presign_file_upload.",
        },
        "key": {
            "type": "string",
            "description": "key returned by presign_file_upload.",
        },
    }


def _variant_category_id_prop():
    return {
        "type": "string",
        "description": "Variant category ID from list_variants.",
        "x-enum-from": "gumroad.list_variants",
        "x-enum-from-args": {"product_id": "$param:product_id"},
        "x-enum-value-path": "$.variant_categories[*].id",
        "x-enum-label-path": "$.variant_categories[*].title",
        "x-enum-depends-on": ["product_id"],
    }


def _variant_id_prop():
    return {
        "type": "string",
        "description": "Variant ID from list_category_variants.",
        "x-enum-from": "gumroad.list_category_variants",
        "x-enum-from-args": {
            "product_id": "$param:product_id",
            "variant_category_id": "$param:variant_category_id",
        },
        "x-enum-value-path": "$.variants[*].id",
        "x-enum-label-path": "$.variants[*].name",
        "x-enum-depends-on": ["product_id", "variant_category_id"],
    }


def _variant_fields() -> dict:
    return {
        "name": {
            "type": "string",
            "description": "Option name shown to buyers (e.g. Large or Pro tier).",
        },
        "description": {
            "type": "string",
            "description": "Option description shown on the product page.",
        },
        "price_difference_cents": {
            "type": "integer",
            "format": "minor-units",
            "description": "Amount added to the base price in minor units (e.g. 250 for 2.50).",
        },
        "max_purchase_count": {
            "type": "integer",
            "minimum": 0,
            "description": "Maximum number of sales for this option.",
        },
    }


def _variant_category_title_prop():
    return {
        "type": "string",
        "description": "Category title shown to buyers (e.g. Size or Tier).",
    }


def _store_offer_code_id_prop():
    return {
        "type": "string",
        "description": "Offer code ID from list_store_offer_codes or list_offer_codes.",
        "x-enum-from": "gumroad.list_store_offer_codes",
        "x-enum-value-path": "$.offer_codes[*].id",
        "x-enum-label-path": "$.offer_codes[*].name",
    }


def _offer_code_sale_fields() -> dict:
    return {
        "minimum_amount_cents": {
            "type": "integer",
            "minimum": 0,
            "format": "minor-units",
            "description": "Minimum order total in cents for the code to apply.",
        },
        "auto_apply": {
            "type": "boolean",
            "description": "Apply automatically on product pages. Requires a universal code.",
        },
        "sale_label": {
            "type": "string",
            "maxLength": 32,
            "description": "Label shown on automatic sales (max 32 chars, e.g. Black Friday).",
        },
        "valid_at": {
            "type": ["string", "null"],
            "format": "date-time",
            "description": "Start time in RFC 3339 with a zone (e.g. 2026-11-27T00:00:00-05:00). Null clears it.",
        },
        "expires_at": {
            "type": ["string", "null"],
            "format": "date-time",
            "description": "End time in RFC 3339 with a zone. Requires valid_at. Null clears it.",
        },
    }


def _custom_field_name_prop():
    return {
        "type": "string",
        "description": "Custom field name from list_custom_fields.",
        "x-enum-from": "gumroad.list_custom_fields",
        "x-enum-from-args": {"product_id": "$param:product_id"},
        "x-enum-value-path": "$.custom_fields[*].name",
        "x-enum-label-path": "$.custom_fields[*].name",
        "x-enum-depends-on": ["product_id"],
    }


_RESOURCE_NAMES = [
    "sale",
    "refund",
    "dispute",
    "dispute_won",
    "cancellation",
    "subscription_updated",
    "subscription_ended",
    "subscription_restarted",
]


def _resource_name_prop():
    return {
        "type": "string",
        "enum": _RESOURCE_NAMES,
        "description": "Event type the webhook fires on.",
    }


def _resource_subscription_id_prop():
    return {
        "type": "string",
        "description": "Subscription ID from list_resource_subscriptions.",
    }


def _payout_detail_props() -> dict:
    return {
        "include_sales": {
            "type": "boolean",
            "default": True,
            "description": "Include the sale, refund, and dispute IDs in the payout.",
        },
        "include_transactions": {
            "type": "boolean",
            "default": False,
            "description": "Include every balance transaction, as in the payout CSV export.",
        },
    }


def _email_id_prop():
    return {
        "type": "string",
        "description": "Email ID from list_emails.",
        "x-enum-from": "gumroad.list_emails",
        "x-enum-value-path": "$.emails[*].id",
        "x-enum-label-path": "$.emails[*].subject",
    }


def _workflow_id_prop():
    return {
        "type": "string",
        "description": "Workflow ID from list_workflows.",
        "x-enum-from": "gumroad.list_workflows",
        "x-enum-value-path": "$.workflows[*].id",
        "x-enum-label-path": "$.workflows[*].name",
    }


def _email_id_only_schema():
    return {
        "type": "object",
        "properties": {"email_id": _email_id_prop()},
        "required": ["email_id"],
    }


def _workflow_email_props() -> dict:
    return {
        "subject": {
            "type": "string",
            "description": "Subject line of this step's email.",
        },
        "body": {"type": "string", "description": "Email body as HTML."},
        "delay_amount": {
            "type": "integer",
            "minimum": 0,
            "description": "How long after the trigger to send, in delay_unit units.",
        },
        "delay_unit": {
            "type": "string",
            "enum": ["hour", "day", "week", "month"],
            "description": "Unit for delay_amount.",
        },
    }


# --- Scope options ----------------------------------------------------------

SCOPE_OPTIONS = [
    {
        "scope": SCOPE_VIEW_PROFILE,
        "label": "Read your profile, product reviews, variants, custom fields, and refund policy",
        "capabilities": [
            "gumroad.get_me",
            "gumroad.list_categories",
            "gumroad.get_profile_custom_html",
            "gumroad.list_media",
            "gumroad.list_product_reviews",
            "gumroad.get_refund_policy",
            "gumroad.get_variant_category",
            "gumroad.list_category_variants",
            "gumroad.get_variant",
            "gumroad.get_offer_code",
            "gumroad.list_custom_fields",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_EDIT_PROFILE,
        "label": "Edit your storefront landing page and media library",
        "capabilities": [
            "gumroad.update_profile_custom_html",
            "gumroad.preview_profile_custom_html",
            "gumroad.upload_media",
            "gumroad.delete_media",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_EDIT_PRODUCTS,
        "label": "Manage products, variants, offer codes, and licenses",
        "capabilities": [
            "gumroad.list_products",
            "gumroad.get_product",
            "gumroad.update_product",
            "gumroad.delete_product",
            "gumroad.create_product",
            "gumroad.edit_product",
            "gumroad.presign_file_upload",
            "gumroad.complete_file_upload",
            "gumroad.abort_file_upload",
            "gumroad.set_product_thumbnail",
            "gumroad.delete_product_thumbnail",
            "gumroad.add_product_cover",
            "gumroad.delete_product_cover",
            "gumroad.update_refund_policy",
            "gumroad.list_variants",
            "gumroad.create_variant_category",
            "gumroad.update_variant_category",
            "gumroad.delete_variant_category",
            "gumroad.create_variant",
            "gumroad.update_variant",
            "gumroad.delete_variant",
            "gumroad.create_offer_code",
            "gumroad.list_offer_codes",
            "gumroad.delete_offer_code",
            "gumroad.update_offer_code",
            "gumroad.list_store_offer_codes",
            "gumroad.get_store_offer_code",
            "gumroad.create_custom_field",
            "gumroad.update_custom_field",
            "gumroad.delete_custom_field",
            "gumroad.enable_license",
            "gumroad.disable_license",
            "gumroad.decrement_uses_count",
            "gumroad.rotate_license",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_VIEW_SALES,
        "label": "Read sales, subscribers, and license verifications; manage sale webhooks",
        "capabilities": [
            "gumroad.list_sales",
            "gumroad.get_sale",
            "gumroad.list_subscribers",
            "gumroad.get_subscriber",
            "gumroad.verify_license",
            "gumroad.list_resource_subscriptions",
            "gumroad.create_resource_subscription",
            "gumroad.delete_resource_subscription",
            "gumroad.test_resource_subscription",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_MARK_SHIPPED,
        "label": "Mark physical-good sales as shipped",
        "capabilities": ["gumroad.mark_sale_as_shipped"],
        "default": False,
    },
    {
        "scope": SCOPE_EDIT_SALES,
        "label": "Refund sales, revoke or restore buyer access, and resend receipts",
        "capabilities": [
            "gumroad.refund_sale",
            "gumroad.revoke_sale_access",
            "gumroad.restore_sale_access",
            "gumroad.resend_sale_receipt",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_VIEW_PAYOUTS,
        "label": "Read payouts and upcoming payouts",
        "capabilities": [
            "gumroad.list_payouts",
            "gumroad.get_payout",
            "gumroad.list_upcoming_payouts",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_VIEW_TAX_DATA,
        "label": "Read tax forms and annual earnings (US sellers)",
        "capabilities": ["gumroad.list_tax_forms", "gumroad.get_earnings"],
        "default": False,
    },
    {
        "scope": SCOPE_EDIT_EMAILS,
        "label": "Write and send audience emails; read and edit workflow emails",
        "capabilities": [
            "gumroad.list_emails",
            "gumroad.get_email",
            "gumroad.create_email",
            "gumroad.preview_email",
            "gumroad.send_email",
            "gumroad.schedule_email",
            "gumroad.unschedule_email",
            "gumroad.delete_email",
            "gumroad.list_workflows",
            "gumroad.get_workflow",
            "gumroad.create_workflow_email",
            "gumroad.update_workflow_email",
        ],
        "default": False,
    },
]


# --- Capabilities -----------------------------------------------------------

CAPABILITIES = [
    {
        "capability_id": "gumroad.get_me",
        "provider": "gumroad",
        "description": "Identity of the connected Gumroad creator.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_VIEW_PROFILE],
        "scope_options": SCOPE_OPTIONS,
    },
    {
        "capability_id": "gumroad.get_profile_custom_html",
        "provider": "gumroad",
        "description": "Read the storefront's custom HTML landing page, if one is set.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.update_profile_custom_html",
        "provider": "gumroad",
        "description": "Publish or clear the storefront's custom HTML landing page. Returns the previous HTML.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_html": {
                    "type": ["string", "null"],
                    "description": "Landing page HTML (max 500 KB). Empty or null clears it.",
                }
            },
            "required": ["custom_html"],
        },
        "required_scopes": [SCOPE_EDIT_PROFILE],
    },
    {
        "capability_id": "gumroad.preview_profile_custom_html",
        "provider": "gumroad",
        "description": (
            "Sanitize storefront HTML and report what would be stripped, "
            "without saving."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_html": {
                    "type": "string",
                    "description": "Landing page HTML to check (max 500 KB).",
                }
            },
            "required": ["custom_html"],
        },
        "required_scopes": [SCOPE_EDIT_PROFILE],
    },
    {
        "capability_id": "gumroad.list_media",
        "provider": "gumroad",
        "description": "List images in the seller's public media library.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.upload_media",
        "provider": "gumroad",
        "description": (
            "Add an image to the public media library from a URL. Gumroad "
            "downloads it server-side."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Public image URL to import.",
                },
                "name": {
                    "type": "string",
                    "description": "Display name. Defaults to the file name without extension.",
                },
            },
            "required": ["url"],
        },
        "required_scopes": [SCOPE_EDIT_PROFILE],
    },
    {
        "capability_id": "gumroad.delete_media",
        "provider": "gumroad",
        "description": "Delete an image from the public media library.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "media_id": {
                    "type": "string",
                    "description": "Media ID from list_media.",
                    "x-enum-from": "gumroad.list_media",
                    "x-enum-value-path": "$.media[*].id",
                    "x-enum-label-path": "$.media[*].name",
                }
            },
            "required": ["media_id"],
        },
        "required_scopes": [SCOPE_EDIT_PROFILE],
    },
    {
        "capability_id": "gumroad.list_products",
        "provider": "gumroad",
        "description": "List the creator's products. Source of product_id for product-scoped capabilities.",
        "parameter_schema": {
            "type": "object",
            "properties": {"page_key": _page_key_prop()},
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.get_product",
        "provider": "gumroad",
        "description": "Read one product by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.update_product",
        "provider": "gumroad",
        "description": "Publish or unpublish a product. Use edit_product to change its fields.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "action": {
                    "type": "string",
                    "enum": ["enable", "disable"],
                    "default": "enable",
                },
            },
            "required": ["product_id", "action"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_product",
        "provider": "gumroad",
        "description": "Permanently delete a product. It cannot be restored.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
            },
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_categories",
        "provider": "gumroad",
        "description": (
            "List Gumroad's product categories. Use a category path when "
            "creating or editing products."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.create_product",
        "provider": "gumroad",
        "description": "Create a product, published unless draft is true. Attach files from complete_file_upload.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_product_fields(editing=False),
                "native_type": {
                    "type": "string",
                    "enum": [
                        "digital",
                        "course",
                        "ebook",
                        "membership",
                        "bundle",
                        "coffee",
                        "call",
                        "commission",
                    ],
                    "default": "digital",
                    "description": "Kind of product. Cannot be changed later.",
                },
                "subscription_duration": {
                    "type": "string",
                    "enum": [
                        "monthly",
                        "quarterly",
                        "biannually",
                        "yearly",
                        "every_two_years",
                    ],
                    "description": "Billing interval for membership products.",
                },
                "draft": {
                    "type": "boolean",
                    "default": False,
                    "description": "Save as an unpublished draft instead of publishing.",
                },
                "rich_content": _rich_content_prop(
                    "Content pages buyers see after purchase."
                ),
                "files": _product_files_prop(editing=False),
            },
            "required": ["name", "price"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.edit_product",
        "provider": "gumroad",
        "description": "Change a product's fields. Fields you leave out stay unchanged. Use update_product to publish.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                **_product_fields(editing=True),
                "quantity_enabled": {
                    "type": "boolean",
                    "description": "Let buyers choose a quantity at checkout.",
                },
                "is_adult": {
                    "type": "boolean",
                    "description": "Mark the product as adult content.",
                },
                "display_product_reviews": {
                    "type": "boolean",
                    "description": "Show reviews on the product page.",
                },
                "should_show_sales_count": {
                    "type": "boolean",
                    "description": "Show the number of sales on the product page.",
                },
                "custom_receipt": {
                    "type": "string",
                    "description": "Extra text included in the purchase receipt email.",
                },
                "cover_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cover IDs from add_product_cover, in display order.",
                },
                "custom_html": {
                    "type": "string",
                    "description": "Custom landing page HTML for the product. Empty string clears it.",
                },
                "rich_content": _rich_content_prop(
                    "Content pages buyers see after purchase. Replaces all existing pages."
                ),
                "has_same_rich_content_for_all_variants": {
                    "type": "boolean",
                    "description": "True shares one set of content pages; false gives each variant its own.",
                },
                "files": _product_files_prop(editing=True),
            },
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.presign_file_upload",
        "provider": "gumroad",
        "description": "Start a file upload. Returns a presigned URL per 100 MB part to PUT the bytes to.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Name of the file being uploaded (e.g. course.pdf).",
                },
                "file_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 21474836480,
                    "description": "File size in bytes, up to 20 GB.",
                },
            },
            "required": ["filename", "file_size"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.complete_file_upload",
        "provider": "gumroad",
        "description": "Finish a file upload and get its file_url. Works once per upload_id.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_upload_session_props(),
                "parts": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Each uploaded part with the ETag header S3 returned for it.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "part_number": {
                                "type": "integer",
                                "minimum": 1,
                                "description": "part_number from presign_file_upload.",
                            },
                            "etag": {
                                "type": "string",
                                "description": "ETag response header from the part upload.",
                            },
                        },
                        "required": ["part_number", "etag"],
                    },
                },
            },
            "required": ["upload_id", "key", "parts"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.abort_file_upload",
        "provider": "gumroad",
        "description": (
            "Cancel an unfinished file upload. Repeat while status is accepted; "
            "stop at already_gone."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _upload_session_props(),
            "required": ["upload_id", "key"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.set_product_thumbnail",
        "provider": "gumroad",
        "description": "Set a product's thumbnail from a public image URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Public URL of a square image. Gumroad downloads it.",
                },
            },
            "required": ["product_id", "url"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_product_thumbnail",
        "provider": "gumroad",
        "description": "Remove a product's thumbnail.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.add_product_cover",
        "provider": "gumroad",
        "description": "Add a cover image or video to a product from a public URL.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Public image or video URL, or a YouTube or Vimeo link.",
                },
            },
            "required": ["product_id", "url"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_product_cover",
        "provider": "gumroad",
        "description": "Remove one cover from a product.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "cover_id": {
                    "type": "string",
                    "description": "Cover ID from get_product or add_product_cover.",
                },
            },
            "required": ["product_id", "cover_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_product_reviews",
        "provider": "gumroad",
        "description": "List buyer reviews on a product, up to 100 per page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "page_key": _page_key_prop(),
            },
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.get_refund_policy",
        "provider": "gumroad",
        "description": "Read the account-level refund policy.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.update_refund_policy",
        "provider": "gumroad",
        "description": "Change the account refund policy. Fails if the seller uses product-level policies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "refund_period": {
                    "type": "string",
                    "enum": _REFUND_PERIODS,
                    "description": "Refund window in days, or none for no refunds.",
                },
                "fine_print": {
                    "type": "string",
                    "maxLength": 3000,
                    "description": "Plain-text fine print (max 3000 chars). Empty clears it.",
                },
            },
            "required": ["refund_period"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_sales",
        "provider": "gumroad",
        "description": "List sales. Pass next_page_key as page_key to fetch the next page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "after": {
                    "type": "string",
                    "format": "date",
                    "description": "Only sales after this date (YYYY-MM-DD)",
                },
                "before": {
                    "type": "string",
                    "format": "date",
                    "description": "Only sales before this date (YYYY-MM-DD)",
                },
                "product_id": _product_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Filter to one buyer",
                },
                "order_id": {"type": "string"},
                "name": {
                    "type": "string",
                    "description": "Only sales whose customer name matches this text.",
                },
                "license_key": {
                    "type": "string",
                    "description": "Only the sale that issued this license key.",
                },
                "page_key": {
                    "type": "string",
                    "description": "Pagination cursor from a previous response",
                },
            },
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.get_sale",
        "provider": "gumroad",
        "description": (
            "Read one sale by ID. Returns full detail including refund "
            "status, variants, and custom_fields."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sale_id": {
                    "type": "string",
                    "description": "Sale ID from ``list_sales``",
                }
            },
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.mark_sale_as_shipped",
        "provider": "gumroad",
        "description": (
            "Mark a physical-good sale shipped and optionally attach a tracking URL."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sale_id": {"type": "string"},
                "tracking_url": {"type": "string", "format": "uri"},
            },
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_MARK_SHIPPED],
    },
    {
        "capability_id": "gumroad.refund_sale",
        "provider": "gumroad",
        "description": "Refund a sale in full, or in part by passing amount_cents in the sale currency.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sale_id": {"type": "string"},
                "amount_cents": {
                    "type": "integer",
                    "minimum": 1,
                    "format": "minor-units",
                    "description": (
                        "Partial refund in minor units of the sale currency "
                        "(e.g. 250 for 2.50). Omit for a full refund."
                    ),
                },
            },
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_EDIT_SALES],
    },
    {
        "capability_id": "gumroad.revoke_sale_access",
        "provider": "gumroad",
        "description": "Remove the buyer's access to a sale without a refund. Not for subscriptions or physical goods.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"sale_id": _sale_id_prop()},
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_EDIT_SALES],
    },
    {
        "capability_id": "gumroad.restore_sale_access",
        "provider": "gumroad",
        "description": "Restore the buyer's access to a sale whose access was revoked.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"sale_id": _sale_id_prop()},
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_EDIT_SALES],
    },
    {
        "capability_id": "gumroad.resend_sale_receipt",
        "provider": "gumroad",
        "description": "Email the purchase receipt for a sale to the buyer again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"sale_id": _sale_id_prop()},
            "required": ["sale_id"],
        },
        "required_scopes": [SCOPE_EDIT_SALES],
    },
    {
        "capability_id": "gumroad.list_variants",
        "provider": "gumroad",
        "description": (
            "List variant categories (Tier, Size, ...) and their options on a product."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.create_variant_category",
        "provider": "gumroad",
        "description": "Add a variant category (e.g. Size) to a product.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "title": _variant_category_title_prop(),
            },
            "required": ["product_id", "title"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.get_variant_category",
        "provider": "gumroad",
        "description": "Read one variant category of a product.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
            },
            "required": ["product_id", "variant_category_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.update_variant_category",
        "provider": "gumroad",
        "description": "Rename a variant category.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
                "title": _variant_category_title_prop(),
            },
            "required": ["product_id", "variant_category_id", "title"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_variant_category",
        "provider": "gumroad",
        "description": "Permanently delete a variant category and its options.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
            },
            "required": ["product_id", "variant_category_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_category_variants",
        "provider": "gumroad",
        "description": "List the options (variants) inside one variant category.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
            },
            "required": ["product_id", "variant_category_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.create_variant",
        "provider": "gumroad",
        "description": "Add an option (e.g. Large) to a variant category.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
                **_variant_fields(),
            },
            "required": ["product_id", "variant_category_id", "name"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.get_variant",
        "provider": "gumroad",
        "description": "Read a variant option's name, price difference, and purchase limit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
                "variant_id": _variant_id_prop(),
            },
            "required": ["product_id", "variant_category_id", "variant_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.update_variant",
        "provider": "gumroad",
        "description": "Change a variant option's name, description, price, limit, or content pages.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
                "variant_id": _variant_id_prop(),
                **_variant_fields(),
                "rich_content": _rich_content_prop(
                    "Replaces this option's pages. Needs has_same_rich_content_for_all_variants=false."
                ),
            },
            "required": ["product_id", "variant_category_id", "variant_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_variant",
        "provider": "gumroad",
        "description": "Permanently delete a variant option.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "variant_category_id": _variant_category_id_prop(),
                "variant_id": _variant_id_prop(),
            },
            "required": ["product_id", "variant_category_id", "variant_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.create_offer_code",
        "provider": "gumroad",
        "description": "Create a discount code for a product, or for all products with universal=true.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Display name and the discount code itself",
                },
                "amount_off": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Percent off (1-100), or minor units of the product's "
                        "currency when offer_type is cents."
                    ),
                },
                "offer_type": {
                    "type": "string",
                    "enum": ["cents", "percent"],
                    "default": "percent",
                    "description": "How amount_off is read. This connector defaults to percent.",
                },
                "max_purchase_count": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Total uses across all buyers.",
                },
                "universal": {
                    "type": "boolean",
                    "default": False,
                    "description": ("If true, the code applies to all products."),
                },
                **_offer_code_sale_fields(),
            },
            "required": ["product_id", "name", "amount_off"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_offer_codes",
        "provider": "gumroad",
        "description": "List offer codes attached to a product.",
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_offer_code",
        "provider": "gumroad",
        "description": "Delete an offer code. Buyers can no longer apply it at checkout.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "offer_code_id": _offer_code_id_prop(),
            },
            "required": ["product_id", "offer_code_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.get_offer_code",
        "provider": "gumroad",
        "description": "Read one offer code attached to a product.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "offer_code_id": _offer_code_id_prop(),
            },
            "required": ["product_id", "offer_code_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.update_offer_code",
        "provider": "gumroad",
        "description": "Change an offer code's limits, sale label, or validity window. The discount is fixed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offer_code_id": _store_offer_code_id_prop(),
                "product_id": {
                    **_product_id_prop(),
                    "description": "Product the code belongs to. Omit for store-wide codes.",
                },
                "max_purchase_count": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Total uses allowed across all buyers.",
                },
                **_offer_code_sale_fields(),
            },
            "required": ["offer_code_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_store_offer_codes",
        "provider": "gumroad",
        "description": (
            "List every non-deleted offer code in the store, including "
            "scheduled and expired ones."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "auto_apply": {
                    "type": "boolean",
                    "description": "Only automatic (true) or only manual (false) codes. Omit for all.",
                },
                "page_key": _page_key_prop(),
            },
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.get_store_offer_code",
        "provider": "gumroad",
        "description": "Read an offer code's discount, limits, and validity window from the store-wide list.",
        "parameter_schema": {
            "type": "object",
            "properties": {"offer_code_id": _store_offer_code_id_prop()},
            "required": ["offer_code_id"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_custom_fields",
        "provider": "gumroad",
        "description": "List the checkout questions (custom fields) on a product.",
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_VIEW_PROFILE],
    },
    {
        "capability_id": "gumroad.create_custom_field",
        "provider": "gumroad",
        "description": "Add a checkout question (custom field) to a product.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Question shown at checkout. For terms, the terms page URL.",
                },
                "required": {
                    "type": "boolean",
                    "default": False,
                    "description": "Buyers must answer before paying.",
                },
                "type": {
                    "type": "string",
                    "enum": ["text", "long_text", "checkbox", "terms"],
                    "default": "text",
                    "description": "Answer format. Defaults to a short text box.",
                },
            },
            "required": ["product_id", "name"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.update_custom_field",
        "provider": "gumroad",
        "description": "Make a product's custom field required or optional.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "name": _custom_field_name_prop(),
                "required": {
                    "type": "boolean",
                    "description": "Buyers must answer before paying.",
                },
            },
            "required": ["product_id", "name", "required"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.delete_custom_field",
        "provider": "gumroad",
        "description": "Remove a checkout question so new buyers no longer see it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "name": _custom_field_name_prop(),
            },
            "required": ["product_id", "name"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_subscribers",
        "provider": "gumroad",
        "description": (
            "List subscribers (active recurring buyers) for a subscription product."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Filter to one subscriber",
                },
                "paginated": {
                    "type": "boolean",
                    "description": "Return 100 subscribers per page with a next_page_key.",
                },
                "page_key": _page_key_prop(),
            },
            "required": ["product_id"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.get_subscriber",
        "provider": "gumroad",
        "description": "Read one subscriber by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subscriber_id": {"type": "string"}},
            "required": ["subscriber_id"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.verify_license",
        "provider": "gumroad",
        "description": "Check a license key for a product. Adds one use unless increment_uses_count is false.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "license_key": {"type": "string"},
                "increment_uses_count": {
                    "type": "boolean",
                    "default": True,
                    "description": "Add one to the key's use count. Set false to check without using it.",
                },
            },
            "required": ["product_id", "license_key"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.enable_license",
        "provider": "gumroad",
        "description": "Re-enable a previously disabled license.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "license_key": {"type": "string"},
            },
            "required": ["product_id", "license_key"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.disable_license",
        "provider": "gumroad",
        "description": "Disable a license key, for example after a refund or a leaked key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "license_key": {"type": "string"},
            },
            "required": ["product_id", "license_key"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.decrement_uses_count",
        "provider": "gumroad",
        "description": "Subtract one from a license's use count, for example after a double count.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "license_key": {"type": "string"},
            },
            "required": ["product_id", "license_key"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.rotate_license",
        "provider": "gumroad",
        "description": "Replace a license key. The old key stops working and the response has the new key.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "license_key": {
                    "type": "string",
                    "description": "Current license key from the sale or the buyer.",
                },
            },
            "required": ["product_id", "license_key"],
        },
        "required_scopes": [SCOPE_EDIT_PRODUCTS],
    },
    {
        "capability_id": "gumroad.list_payouts",
        "provider": "gumroad",
        "description": "List past payouts, newest first. Page one includes the upcoming payout by default.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "after": {
                    "type": "string",
                    "format": "date",
                    "description": "Only payouts after this date (YYYY-MM-DD).",
                },
                "before": {
                    "type": "string",
                    "format": "date",
                    "description": "Only payouts before this date (YYYY-MM-DD).",
                },
                "include_upcoming": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include the upcoming payout on the first page.",
                },
                "page_key": _page_key_prop(),
            },
        },
        "required_scopes": [SCOPE_VIEW_PAYOUTS],
    },
    {
        "capability_id": "gumroad.get_payout",
        "provider": "gumroad",
        "description": "Read one payout, optionally with its sales and transactions.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payout_id": {
                    "type": "string",
                    "description": "Payout ID from list_payouts.",
                    "x-enum-from": "gumroad.list_payouts",
                    "x-enum-value-path": "$.payouts[*].id",
                    "x-enum-label-path": "$.payouts[*].created_at",
                },
                **_payout_detail_props(),
            },
            "required": ["payout_id"],
        },
        "required_scopes": [SCOPE_VIEW_PAYOUTS],
    },
    {
        "capability_id": "gumroad.list_upcoming_payouts",
        "provider": "gumroad",
        "description": "Read the upcoming payouts (at most two) and what they include.",
        "parameter_schema": {
            "type": "object",
            "properties": _payout_detail_props(),
        },
        "required_scopes": [SCOPE_VIEW_PAYOUTS],
    },
    {
        "capability_id": "gumroad.list_emails",
        "provider": "gumroad",
        "description": "List the seller's audience emails (posts), newest first.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["published", "scheduled", "draft"],
                    "description": "Only emails in this state. Omit for all.",
                },
                "page_key": _page_key_prop(),
            },
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.get_email",
        "provider": "gumroad",
        "description": "Read an audience email's subject, body, audience, and send status.",
        "parameter_schema": _email_id_only_schema(),
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.create_email",
        "provider": "gumroad",
        "description": (
            "Create a draft audience email, or send it right away with publish=true."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subject": {"type": "string", "description": "Email subject line."},
                "body": {"type": "string", "description": "Email body as HTML."},
                "audience": {
                    "type": "string",
                    "enum": ["audience", "customers", "followers", "product"],
                    "default": "audience",
                    "description": "Who receives it. Product sends to buyers of product_id.",
                },
                "product_id": {
                    **_product_id_prop(),
                    "description": "Product whose buyers receive it. Required when audience is product.",
                },
                "publish": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send immediately instead of saving a draft.",
                },
            },
            "required": ["subject", "body"],
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.preview_email",
        "provider": "gumroad",
        "description": "Send a preview of an audience email to the seller and return its preview link.",
        "destructive": True,
        "parameter_schema": _email_id_only_schema(),
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.send_email",
        "provider": "gumroad",
        "description": "Publish a draft audience email and send it to its audience now.",
        "destructive": True,
        "parameter_schema": _email_id_only_schema(),
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.schedule_email",
        "provider": "gumroad",
        "description": (
            "Schedule a draft audience email. Rescheduling replaces the "
            "previous publish time."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_id": _email_id_prop(),
                "to_be_published_at": {
                    "type": "string",
                    "description": "Send time in the seller's timezone (e.g. 2026-07-01 14:00).",
                },
            },
            "required": ["email_id", "to_be_published_at"],
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.unschedule_email",
        "provider": "gumroad",
        "description": "Cancel a scheduled audience email and turn it back into a draft.",
        "destructive": True,
        "parameter_schema": _email_id_only_schema(),
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.delete_email",
        "provider": "gumroad",
        "description": "Delete an audience email by ID from list_emails. It cannot be restored.",
        "destructive": True,
        "parameter_schema": _email_id_only_schema(),
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.list_workflows",
        "provider": "gumroad",
        "description": "List the seller's active email workflows, newest first.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.get_workflow",
        "provider": "gumroad",
        "description": "Read one workflow with its email steps and delivery stats.",
        "parameter_schema": {
            "type": "object",
            "properties": {"workflow_id": _workflow_id_prop()},
            "required": ["workflow_id"],
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.create_workflow_email",
        "provider": "gumroad",
        "description": (
            "Add an email step to a workflow. A published workflow starts "
            "scheduling it for recipients."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                **_workflow_email_props(),
            },
            "required": [
                "workflow_id",
                "subject",
                "body",
                "delay_amount",
                "delay_unit",
            ],
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.update_workflow_email",
        "provider": "gumroad",
        "description": "Change one workflow email step. Pass delay_amount and delay_unit together.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "email_id": {
                    "type": "string",
                    "description": "Email step ID from get_workflow.",
                },
                **_workflow_email_props(),
            },
            "required": ["workflow_id", "email_id"],
        },
        "required_scopes": [SCOPE_EDIT_EMAILS],
    },
    {
        "capability_id": "gumroad.list_tax_forms",
        "provider": "gumroad",
        "description": "List the 1099-K and 1099-MISC forms Gumroad generated. US sellers only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "minimum": 2011,
                    "description": "Four-digit tax year (e.g. 2025). Omit for every available year.",
                }
            },
        },
        "required_scopes": [SCOPE_VIEW_TAX_DATA],
    },
    {
        "capability_id": "gumroad.get_earnings",
        "provider": "gumroad",
        "description": (
            "Annual gross, fees, taxes, affiliate credit, and net earnings in "
            "USD cents, matching the tax center."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "minimum": 2011,
                    "description": "Four-digit tax year, up to last calendar year (e.g. 2025).",
                }
            },
            "required": ["year"],
        },
        "required_scopes": [SCOPE_VIEW_TAX_DATA],
    },
    {
        "capability_id": "gumroad.list_resource_subscriptions",
        "provider": "gumroad",
        "description": "List webhook subscriptions on the account for one event type.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": {**_resource_name_prop(), "default": "sale"},
                "current_oauth_application_only": {
                    "type": "boolean",
                    "description": "Only subscriptions created by this ClawBand connection.",
                },
            },
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.create_resource_subscription",
        "provider": "gumroad",
        "description": (
            "Subscribe a URL to an event type. Gumroad POSTs each event to it "
            "as form data."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_name": _resource_name_prop(),
                "post_url": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS endpoint that receives the events.",
                },
            },
            "required": ["resource_name", "post_url"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.delete_resource_subscription",
        "provider": "gumroad",
        "description": "Remove a webhook subscription.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_subscription_id": _resource_subscription_id_prop()
            },
            "required": ["resource_subscription_id"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
    {
        "capability_id": "gumroad.test_resource_subscription",
        "provider": "gumroad",
        "description": "Send a sample event to a webhook URL. Works only on webhooks this connection created.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_subscription_id": _resource_subscription_id_prop()
            },
            "required": ["resource_subscription_id"],
        },
        "required_scopes": [SCOPE_VIEW_SALES],
    },
]
