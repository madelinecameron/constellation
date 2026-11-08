"""eBay Sell/Buy/Commerce connector capability declarations.

Surface scope: the eBay REST APIs a seller's user token can reach. Sell
(Inventory, Fulfillment, Account, Finances, Marketing, Analytics,
Metadata, Negotiation, Recommendation, Feed, Stores), Buy (Browse),
Commerce (Identity, Taxonomy, Catalog, Charity, Translation, Media,
Message, Feedback, Notification). Restricted Buy APIs, application-token
APIs, the legacy XML Trading API, and binary file transfers are out of
scope; see docs/ebay.md for the full exclusion list.

Scopes follow eBay's per-API-area model — long URI strings like
``https://api.ebay.com/oauth/api_scope/sell.inventory``. ``scope_options``
group them so operators can grant by surface area at connect time.

Currency enums are collapsed to USD-only per
the convention; the spec's multi-currency enums are dropped (operators can
still ship in other marketplaces — the *currency of the price string* is
USD-only here).
"""

# --- Constants ---------------------------------------------------------------

SCOPE_PUBLIC = "https://api.ebay.com/oauth/api_scope"
SCOPE_IDENTITY = "https://api.ebay.com/oauth/api_scope/commerce.identity.readonly"
SCOPE_INVENTORY_READ = "https://api.ebay.com/oauth/api_scope/sell.inventory.readonly"
SCOPE_INVENTORY_WRITE = "https://api.ebay.com/oauth/api_scope/sell.inventory"
SCOPE_FULFILLMENT_READ = (
    "https://api.ebay.com/oauth/api_scope/sell.fulfillment.readonly"
)
SCOPE_FULFILLMENT_WRITE = "https://api.ebay.com/oauth/api_scope/sell.fulfillment"
SCOPE_ACCOUNT_READ = "https://api.ebay.com/oauth/api_scope/sell.account.readonly"
SCOPE_ACCOUNT_WRITE = "https://api.ebay.com/oauth/api_scope/sell.account"
SCOPE_PAYMENT_DISPUTE = "https://api.ebay.com/oauth/api_scope/sell.payment.dispute"
SCOPE_FINANCES = "https://api.ebay.com/oauth/api_scope/sell.finances"
SCOPE_FINANCES_EARNINGS = (
    "https://api.ebay.com/oauth/api_scope/sell.finances.earnings.read"
)
SCOPE_MARKETING_READ = "https://api.ebay.com/oauth/api_scope/sell.marketing.readonly"
SCOPE_MARKETING_WRITE = "https://api.ebay.com/oauth/api_scope/sell.marketing"
SCOPE_ANALYTICS_READ = "https://api.ebay.com/oauth/api_scope/sell.analytics.readonly"
SCOPE_MESSAGE = "https://api.ebay.com/oauth/api_scope/commerce.message"
SCOPE_FEEDBACK_READ = "https://api.ebay.com/oauth/api_scope/commerce.feedback.readonly"
SCOPE_FEEDBACK = "https://api.ebay.com/oauth/api_scope/commerce.feedback"
SCOPE_NOTIFICATION_READ = (
    "https://api.ebay.com/oauth/api_scope/commerce.notification.subscription.readonly"
)
SCOPE_NOTIFICATION = (
    "https://api.ebay.com/oauth/api_scope/commerce.notification.subscription"
)
SCOPE_STORES = "https://api.ebay.com/oauth/api_scope/sell.stores"

MARKETPLACE_ENUM = [
    "EBAY_US",
    "EBAY_GB",
    "EBAY_DE",
    "EBAY_FR",
    "EBAY_IT",
    "EBAY_ES",
    "EBAY_AU",
    "EBAY_CA",
]


def _sku_prop():
    return {
        "type": "string",
        "description": "Seller SKU",
        "x-enum-from": "ebay.list_inventory_items",
        "x-enum-value-path": "$.inventoryItems[*].sku",
        "x-enum-label-path": "$.inventoryItems[*].product.title",
    }


def _order_id_prop():
    return {
        "type": "string",
        "description": "eBay order ID",
        "x-enum-from": "ebay.list_orders",
        "x-enum-value-path": "$.orders[*].orderId",
        "x-enum-label-path": "$.orders[*].orderId",
    }


def _marketplace_prop(required: bool = False) -> dict:
    return {
        "type": "string",
        "enum": MARKETPLACE_ENUM,
        "default": "EBAY_US",
        "description": (
            "eBay marketplace ID. Sent as ``X-EBAY-C-MARKETPLACE-ID``; "
            "defaults to ``EBAY_US``."
        ),
    }


def _cap(
    capability_id: str,
    description: str,
    scope: str,
    properties: dict | None = None,
    required: tuple = (),
    destructive: bool = False,
) -> dict:
    props = dict(properties or {})
    if "marketplaceId" not in props:
        props.setdefault("marketplace_id", _marketplace_prop())
    schema: dict = {"type": "object", "properties": props}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "ebay",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _obj(description: str) -> dict:
    return {"type": "object", "description": description}


def _arr(description: str, items: dict | None = None) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": items or {"type": "string"},
    }


def _enum(description: str, values: list, **extra) -> dict:
    return {"type": "string", "enum": values, "description": description, **extra}


def _limit(maximum: int, default: int | None = None) -> dict:
    prop = _int("Maximum number of results to return.", minimum=1, maximum=maximum)
    if default is not None:
        prop["default"] = default
    return prop


def _offset() -> dict:
    return _int("Number of results to skip, for paging.", minimum=0, default=0)


def _requests(description: str) -> dict:
    return _arr(description, {"type": "object"})


def _sku_path_prop() -> dict:
    return {**_sku_prop(), "description": "Seller SKU, from ebay.list_inventory_items."}


def _location_key_prop() -> dict:
    return {
        "type": "string",
        "description": "Inventory location key, from ebay.get_locations.",
        "x-enum-from": "ebay.get_locations",
        "x-enum-value-path": "$.locations[*].merchantLocationKey",
        "x-enum-label-path": "$.locations[*].name",
    }


def _offer_id_prop() -> dict:
    return _str("Offer ID, from ebay.list_offers or ebay.create_offer.")


def _group_key_prop() -> dict:
    return _str("Inventory item group key chosen by the seller.")


def _listing_id_prop() -> dict:
    return _str("eBay listing ID (item ID), from a published offer.")


# --- Scope options (shared) --------------------------------------------------

SCOPE_OPTIONS = [
    {
        "scope": SCOPE_IDENTITY,
        "label": "Read seller account identity",
        "capabilities": ["ebay.get_me"],
        "default": True,
    },
    {
        "scope": SCOPE_INVENTORY_READ,
        "label": "Read inventory, offers, and locations",
        "capabilities": [
            "ebay.list_inventory_items",
            "ebay.get_inventory_item",
            "ebay.list_offers",
            "ebay.get_locations",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_INVENTORY_WRITE,
        "label": "Create, update, and remove listings",
        "capabilities": [
            "ebay.create_or_update_inventory_item",
            "ebay.delete_inventory_item",
            "ebay.create_offer",
            "ebay.publish_offer",
            "ebay.withdraw_offer",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_FULFILLMENT_READ,
        "label": "Read orders",
        "capabilities": ["ebay.list_orders", "ebay.get_order"],
        "default": True,
    },
    {
        "scope": SCOPE_FULFILLMENT_WRITE,
        "label": "Ship orders and handle cancellations, returns, and cases",
        "capabilities": ["ebay.ship_order"],
        "default": False,
    },
    {
        "scope": SCOPE_ACCOUNT_READ,
        "label": "Read seller account policies",
        "capabilities": [
            "ebay.get_fulfillment_policies",
            "ebay.get_payment_policies",
            "ebay.get_return_policies",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PUBLIC,
        "label": "Read public eBay catalog",
        "capabilities": [
            "ebay.browse_search",
            "ebay.browse_get_item",
            "ebay.get_taxonomy_category_suggestions",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_ACCOUNT_WRITE,
        "label": "Create and update seller account policies and settings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENT_DISPUTE,
        "label": "Read and respond to payment disputes",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_FINANCES,
        "label": "Read finances and issue refunds",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_FINANCES_EARNINGS,
        "label": "Read order-level earnings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_MARKETING_READ,
        "label": "Read Promoted Listings campaigns and promotions",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_MARKETING_WRITE,
        "label": "Manage campaigns, promotions, and email marketing",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_ANALYTICS_READ,
        "label": "Read seller performance and traffic analytics",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_MESSAGE,
        "label": "Read and send buyer messages",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_FEEDBACK_READ,
        "label": "Read feedback",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_FEEDBACK,
        "label": "Leave and respond to feedback",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_NOTIFICATION_READ,
        "label": "Read notification subscriptions",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_NOTIFICATION,
        "label": "Manage notification subscriptions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_STORES,
        "label": "Read and manage the eBay Store and its categories",
        "capabilities": [],
        "default": False,
    },
]


# --- Capabilities ------------------------------------------------------------

CAPABILITIES = [
    {
        "capability_id": "ebay.get_me",
        "provider": "ebay",
        "description": "Identity of the OAuth'd seller account.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_IDENTITY],
        "scope_options": SCOPE_OPTIONS,
    },
    {
        "capability_id": "ebay.list_inventory_items",
        "provider": "ebay",
        "description": "List the seller's SKUs (inventory items). Source for sku resolvers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "marketplace_id": _marketplace_prop(),
            },
        },
        "required_scopes": [SCOPE_INVENTORY_READ],
    },
    {
        "capability_id": "ebay.get_inventory_item",
        "provider": "ebay",
        "description": "Product details, condition, and stock of one SKU; from ebay.list_inventory_items.",
        "parameter_schema": {
            "type": "object",
            "properties": {"inventory_item_sku": _sku_prop()},
            "required": ["inventory_item_sku"],
        },
        "required_scopes": [SCOPE_INVENTORY_READ],
    },
    {
        "capability_id": "ebay.create_or_update_inventory_item",
        "provider": "ebay",
        "destructive": True,
        "description": (
            "Create or fully replace an inventory item by SKU. Omitted fields are "
            "cleared."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sku": {
                    "type": "string",
                    "description": "Seller's stable SKU (≤50 chars)",
                },
                "marketplace_id": _marketplace_prop(),
                "product": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "maxLength": 80},
                        "description": {"type": "string"},
                        "aspects": {
                            "type": "object",
                            "additionalProperties": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "description": (
                                "Item specifics, e.g. "
                                "{Brand: ['Apple'], Color: ['Black']}"
                            ),
                        },
                        "brand": {"type": "string"},
                        "mpn": {"type": "string"},
                        "imageUrls": {
                            "type": "array",
                            "items": {"type": "string", "format": "uri"},
                        },
                    },
                    "required": ["title", "imageUrls"],
                },
                "condition": {
                    "type": "string",
                    "enum": [
                        "NEW",
                        "NEW_OTHER",
                        "USED_EXCELLENT",
                        "USED_VERY_GOOD",
                        "USED_GOOD",
                        "USED_ACCEPTABLE",
                        "FOR_PARTS_OR_NOT_WORKING",
                    ],
                },
                "availability": {
                    "type": "object",
                    "properties": {
                        "shipToLocationAvailability": {
                            "type": "object",
                            "properties": {
                                "quantity": {"type": "integer", "minimum": 0}
                            },
                        }
                    },
                },
                "packageWeightAndSize": {
                    "type": "object",
                    "properties": {
                        "weight": {
                            "type": "object",
                            "properties": {
                                "value": {"type": "number"},
                                "unit": {
                                    "type": "string",
                                    "enum": [
                                        "POUND",
                                        "KILOGRAM",
                                        "OUNCE",
                                        "GRAM",
                                    ],
                                },
                            },
                        },
                        "dimensions": {
                            "type": "object",
                            "properties": {
                                "length": {"type": "number"},
                                "width": {"type": "number"},
                                "height": {"type": "number"},
                                "unit": {
                                    "type": "string",
                                    "enum": [
                                        "INCH",
                                        "CENTIMETER",
                                        "FEET",
                                        "METER",
                                    ],
                                },
                            },
                        },
                    },
                },
            },
            "required": ["sku", "product", "condition"],
        },
        "required_scopes": [SCOPE_INVENTORY_WRITE],
    },
    {
        "capability_id": "ebay.delete_inventory_item",
        "provider": "ebay",
        "description": (
            "Delete a SKU, its unpublished offers, and its single-variation listings."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inventory_item_sku": _sku_prop(),
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["inventory_item_sku"],
        },
        "required_scopes": [SCOPE_INVENTORY_WRITE],
    },
    {
        "capability_id": "ebay.list_offers",
        "provider": "ebay",
        "description": "List offers (live or draft listings) for a SKU.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inventory_item_sku": {
                    **_sku_prop(),
                    "x-enum-depends-on": [],
                },
                "marketplace_id": _marketplace_prop(),
                "format": _enum(
                    "Only offers of this format.", ["FIXED_PRICE", "AUCTION"]
                ),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["inventory_item_sku"],
        },
        "required_scopes": [SCOPE_INVENTORY_READ],
    },
    {
        "capability_id": "ebay.create_offer",
        "provider": "ebay",
        "destructive": True,
        "description": (
            "Create a draft offer for an inventory item. ebay.publish_offer makes "
            "it live."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sku": _sku_prop(),
                "marketplaceId": _marketplace_prop(),
                "format": {
                    "type": "string",
                    "enum": ["FIXED_PRICE", "AUCTION"],
                    "default": "FIXED_PRICE",
                },
                "availableQuantity": {"type": "integer", "minimum": 1},
                "categoryId": {
                    "type": "string",
                    "description": (
                        "eBay leaf category ID. Resolve via "
                        "``ebay.get_taxonomy_category_suggestions``."
                    ),
                },
                "listingDescription": {"type": "string"},
                "listingPolicies": {
                    "type": "object",
                    "properties": {
                        "fulfillmentPolicyId": {"type": "string"},
                        "paymentPolicyId": {"type": "string"},
                        "returnPolicyId": {"type": "string"},
                    },
                    "required": [
                        "fulfillmentPolicyId",
                        "paymentPolicyId",
                        "returnPolicyId",
                    ],
                },
                "pricingSummary": {
                    "type": "object",
                    "properties": {
                        "price": {
                            "type": "object",
                            "properties": {
                                "value": {
                                    "type": "string",
                                    "description": ("Decimal as string, e.g. '24.99'"),
                                },
                                "currency": {
                                    "type": "string",
                                    "enum": ["USD"],
                                    "default": "USD",
                                    "description": "USD only (platform convention).",
                                },
                            },
                            "required": ["value", "currency"],
                        }
                    },
                },
                "merchantLocationKey": {
                    "type": "string",
                    "description": "Seller location key (see ``ebay.get_locations``).",
                },
            },
            "required": [
                "sku",
                "marketplaceId",
                "format",
                "availableQuantity",
                "categoryId",
                "listingPolicies",
                "pricingSummary",
                "merchantLocationKey",
            ],
        },
        "required_scopes": [SCOPE_INVENTORY_WRITE],
    },
    {
        "capability_id": "ebay.publish_offer",
        "provider": "ebay",
        "destructive": True,
        "description": "Publish a draft offer as a live eBay listing. Returns the listing ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offer_id": {"type": "string"},
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["offer_id"],
        },
        "required_scopes": [SCOPE_INVENTORY_WRITE],
    },
    {
        "capability_id": "ebay.withdraw_offer",
        "provider": "ebay",
        "description": "End the live listing of a published offer. The offer is kept as unpublished.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offer_id": {"type": "string"},
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["offer_id"],
        },
        "required_scopes": [SCOPE_INVENTORY_WRITE],
    },
    {
        "capability_id": "ebay.list_orders",
        "provider": "ebay",
        "description": (
            "List the seller's orders with optional status / creation-date filters."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_status": _enum(
                    "UNFULFILLED: not shipped or partly shipped. FULFILLED: shipped or partly.",
                    ["UNFULFILLED", "FULFILLED"],
                ),
                "creation_date_from": _str(
                    "Orders created on or after this UTC time. Overrides modified dates.",
                    format="date-time",
                ),
                "creation_date_to": _str(
                    "Orders created on or before this UTC time. Needs creation_date_from.",
                    format="date-time",
                ),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "last_modified_date_from": _str(
                    "Orders modified on or after this UTC time.", format="date-time"
                ),
                "last_modified_date_to": _str(
                    "Orders modified on or before this UTC time. Needs last_modified_date_from.",
                    format="date-time",
                ),
                "order_ids": _arr(
                    "Up to 50 order IDs to fetch. Other filters are ignored when set."
                ),
                "field_groups": _enum("Extra detail to include.", ["TAX_BREAKDOWN"]),
                "marketplace_id": _marketplace_prop(),
            },
        },
        "required_scopes": [SCOPE_FULFILLMENT_READ],
    },
    {
        "capability_id": "ebay.get_order",
        "provider": "ebay",
        "description": "Read full detail for one order.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "field_groups": _enum("Extra detail to include.", ["TAX_BREAKDOWN"]),
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["order_id"],
        },
        "required_scopes": [SCOPE_FULFILLMENT_READ],
    },
    {
        "capability_id": "ebay.ship_order",
        "provider": "ebay",
        "destructive": True,
        "description": (
            "Mark order line items shipped with carrier and tracking number."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "marketplace_id": _marketplace_prop(),
                "lineItems": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "lineItemId": {"type": "string"},
                            "quantity": {"type": "integer"},
                        },
                    },
                },
                "shippedDate": {"type": "string", "format": "date-time"},
                "shippingCarrierCode": {
                    "type": "string",
                    "description": "Carrier code (USPS, UPS, FEDEX, DHL, etc.).",
                },
                "trackingNumber": {"type": "string"},
            },
            "required": [
                "order_id",
                "lineItems",
                "shippingCarrierCode",
                "trackingNumber",
            ],
        },
        "required_scopes": [SCOPE_FULFILLMENT_WRITE],
    },
    {
        "capability_id": "ebay.issue_refund",
        "provider": "ebay",
        "description": "Refund a buyer in full or in part. Moves money and cannot be undone.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "marketplace_id": _marketplace_prop(),
                "reasonForRefund": {
                    "type": "string",
                    "enum": [
                        "BUYER_RETURN",
                        "ITEM_NOT_AS_DESCRIBED",
                        "ITEM_NOT_RECEIVED",
                        "SHIPPING_DAMAGE",
                        "OTHER",
                    ],
                },
                "comment": {"type": "string"},
                "refundItems": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "lineItemId": {"type": "string"},
                            "refundAmount": {
                                "type": "object",
                                "properties": {
                                    "value": {"type": "string"},
                                    "currency": {
                                        "type": "string",
                                        "enum": ["USD"],
                                        "default": "USD",
                                    },
                                },
                            },
                        },
                    },
                },
                "totalAmount": {
                    "type": "object",
                    "properties": {
                        "value": {
                            "type": "string",
                            "description": "Decimal as string",
                        },
                        "currency": {
                            "type": "string",
                            "enum": ["USD"],
                            "default": "USD",
                        },
                    },
                },
                "orderLevelRefundAmount": {
                    "type": "object",
                    "description": "Full-order refund amount, e.g. {value: '5.00', currency: 'USD'}.",
                    "properties": {
                        "value": {"type": "string", "description": "Decimal as string"},
                        "currency": {
                            "type": "string",
                            "enum": ["USD"],
                            "default": "USD",
                        },
                    },
                },
            },
            "required": ["order_id", "reasonForRefund"],
        },
        "required_scopes": [SCOPE_FINANCES],
    },
    {
        "capability_id": "ebay.browse_search",
        "provider": "ebay",
        "description": (
            "Search the public eBay catalog. Useful for competitive pricing "
            "or sourcing research."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Free-text query"},
                "category_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "filter": {
                    "type": "string",
                    "description": (
                        "Field filter expression, e.g. "
                        "'price:[10..100],conditions:{NEW}'"
                    ),
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "price",
                        "-price",
                        "newlyListed",
                        "endingSoonest",
                        "distance",
                    ],
                    "default": "newlyListed",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "aspect_filter": _str(
                    "Aspect filter, e.g. categoryId:15724,Color:{Red}. Needs one category ID."
                ),
                "auto_correct": _enum("Auto-correct the keywords.", ["KEYWORD"]),
                "charity_ids": _arr(
                    "Only items benefiting these charity IDs (US and UK)."
                ),
                "compatibility_filter": _str(
                    "Vehicle filter for parts, e.g. Year:2018;Make:Honda;Model:Civic."
                ),
                "epid": _str("Only items for this eBay product ID (ePID)."),
                "fieldgroups": _arr(
                    "Response detail, e.g. MATCHING_ITEMS, ASPECT_REFINEMENTS, EXTENDED."
                ),
                "gtin": _str("Only items with this UPC, EAN, or ISBN."),
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["q"],
        },
        "required_scopes": [SCOPE_PUBLIC],
    },
    {
        "capability_id": "ebay.browse_get_item",
        "provider": "ebay",
        "description": "Read full detail of a public listing.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {
                    "type": "string",
                    "description": "Globally-unique item ID (starts with v1|).",
                },
                "fieldgroups": {
                    "type": "string",
                    "enum": [
                        "PRODUCT",
                        "ADDITIONAL_SELLER_DETAILS",
                        "COMPACT",
                    ],
                    "description": "Add detail set.",
                },
                "quantity_for_shipping_estimate": _int(
                    "Quantity used to estimate shipping cost.", minimum=1
                ),
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["item_id"],
        },
        "required_scopes": [SCOPE_PUBLIC],
    },
    {
        "capability_id": "ebay.get_fulfillment_policies",
        "provider": "ebay",
        "description": (
            "List the seller's shipping policies. ebay.create_offer needs one."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"marketplace_id": _marketplace_prop()},
        },
        "required_scopes": [SCOPE_ACCOUNT_READ],
    },
    {
        "capability_id": "ebay.get_payment_policies",
        "provider": "ebay",
        "description": (
            "List the seller's payment policies. ebay.create_offer needs one."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"marketplace_id": _marketplace_prop()},
        },
        "required_scopes": [SCOPE_ACCOUNT_READ],
    },
    {
        "capability_id": "ebay.get_return_policies",
        "provider": "ebay",
        "description": "List the seller's return policies.",
        "parameter_schema": {
            "type": "object",
            "properties": {"marketplace_id": _marketplace_prop()},
        },
        "required_scopes": [SCOPE_ACCOUNT_READ],
    },
    {
        "capability_id": "ebay.get_locations",
        "provider": "ebay",
        "description": (
            "List the seller's inventory locations. ebay.create_offer needs a "
            "merchantLocationKey."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "marketplace_id": _marketplace_prop(),
            },
        },
        "required_scopes": [SCOPE_INVENTORY_READ],
    },
    {
        "capability_id": "ebay.get_taxonomy_category_suggestions",
        "provider": "ebay",
        "description": (
            "Suggest a leaf category ID for a given product title via the "
            "eBay Taxonomy API."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_tree_id": {
                    "type": "string",
                    "enum": ["0", "3", "77", "100", "186", "203", "205", "210"],
                    "default": "0",
                    "description": (
                        "0=US, 3=UK, 77=DE, 100=eBay Motors US, 186=IT, "
                        "203=AU, 205=ES, 210=CA"
                    ),
                },
                "q": {
                    "type": "string",
                    "description": "Product title or description",
                },
                "marketplace_id": _marketplace_prop(),
            },
            "required": ["q"],
        },
        "required_scopes": [SCOPE_PUBLIC],
    },
]


# --- Inventory ---------------------------------------------------------------

_OFFER_PROPS = {
    "availableQuantity": _int("Quantity available to buyers.", minimum=0),
    "categoryId": _str(
        "Leaf category ID, from ebay.get_taxonomy_category_suggestions."
    ),
    "charity": _obj("Charity donation settings: charityId and donationPercentage."),
    "extendedProducerResponsibility": _obj(
        "Extended producer responsibility (eco fee) details for EU listings."
    ),
    "hideBuyerDetails": _bool(
        "Hide buyer identities on the listing (private listing)."
    ),
    "includeCatalogProductDetails": _bool(
        "Use eBay catalog product details when the item has an ePID."
    ),
    "listingDescription": _str(
        "Listing description HTML. Overrides the item description."
    ),
    "listingDuration": _enum(
        "How long the listing runs.",
        ["DAYS_1", "DAYS_3", "DAYS_5", "DAYS_7", "DAYS_10", "DAYS_30", "GTC"],
    ),
    "listingPolicies": _obj(
        "Policy IDs: fulfillmentPolicyId, paymentPolicyId, returnPolicyId, and more."
    ),
    "listingStartDate": _str(
        "Scheduled start time in UTC ISO 8601.", format="date-time"
    ),
    "lotSize": _int("Number of items in a lot listing.", minimum=1),
    "merchantLocationKey": _str("Inventory location key, from ebay.get_locations."),
    "pricingSummary": _obj(
        "Price object, e.g. {price: {value: '9.99', currency: 'USD'}}."
    ),
    "quantityLimitPerBuyer": _int(
        "Maximum quantity one buyer may purchase.", minimum=1
    ),
    "regulatory": _obj(
        "Regulatory info such as hazmat, documents, and product safety."
    ),
    "secondaryCategoryId": _str("Optional second leaf category ID."),
    "storeCategoryNames": _arr("eBay Store category paths, e.g. '/Fashion/Men'."),
    "tax": _obj("Tax settings: applyTax, thirdPartyTaxCategory, vatPercentage."),
}

_LOCATION_PROPS = {
    "location": _obj(
        "Address object with addressLine1, city, postalCode, country, etc."
    ),
    "locationAdditionalInformation": _str("Free-text notes about the location."),
    "locationInstructions": _str("Pickup instructions for In-Store Pickup buyers."),
    "locationTypes": _arr(
        "Location types, e.g. WAREHOUSE, STORE, FULFILLMENT_CENTER.",
        {"type": "string", "enum": ["WAREHOUSE", "STORE", "FULFILLMENT_CENTER"]},
    ),
    "locationWebUrl": _str("Web page for the store location.", format="uri"),
    "name": _str("Display name of the location."),
    "operatingHours": _arr("Regular weekly opening hours.", {"type": "object"}),
    "phone": _str("Location phone number."),
    "specialHours": _arr(
        "Special opening hours for specific dates.", {"type": "object"}
    ),
    "timeZoneId": _str("IANA time zone ID, e.g. America/Los_Angeles."),
    "fulfillmentCenterSpecifications": _obj(
        "Fulfillment center cut-off times, for FULFILLMENT_CENTER locations."
    ),
}

CAPABILITIES += [
    _cap(
        "ebay.bulk_create_or_replace_inventory_items",
        "Create or replace up to 25 inventory items in one call.",
        SCOPE_INVENTORY_WRITE,
        {
            "requests": _requests(
                "Inventory items, each with sku, locale, product, condition, availability."
            )
        },
        ("requests",),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_get_inventory_items",
        "Read up to 25 inventory items by SKU in one call.",
        SCOPE_INVENTORY_READ,
        {
            "requests": _requests(
                "Objects of the form {sku}, from ebay.list_inventory_items."
            )
        },
        ("requests",),
    ),
    _cap(
        "ebay.bulk_update_price_quantity",
        "Update price and quantity for up to 25 SKUs and their offers.",
        SCOPE_INVENTORY_WRITE,
        {
            "requests": _requests(
                "Entries with sku, shipToLocationAvailability, and offers price/quantity."
            )
        },
        ("requests",),
        destructive=True,
    ),
    _cap(
        "ebay.get_product_compatibility",
        "Read the parts compatibility list for an inventory item.",
        SCOPE_INVENTORY_READ,
        {"inventory_item_sku": _sku_path_prop()},
        ("inventory_item_sku",),
    ),
    _cap(
        "ebay.create_or_replace_product_compatibility",
        "Create or replace the parts compatibility list for an inventory item.",
        SCOPE_INVENTORY_WRITE,
        {
            "inventory_item_sku": _sku_path_prop(),
            "compatibleProducts": _arr(
                "Compatible products, each with compatibilityProperties or productFamilyProperties.",
                {"type": "object"},
            ),
        },
        ("inventory_item_sku", "compatibleProducts"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_product_compatibility",
        "Delete the parts compatibility list for an inventory item.",
        SCOPE_INVENTORY_WRITE,
        {"inventory_item_sku": _sku_path_prop()},
        ("inventory_item_sku",),
        destructive=True,
    ),
    _cap(
        "ebay.get_inventory_item_group",
        "Read a multi-variation inventory item group.",
        SCOPE_INVENTORY_READ,
        {"inventory_item_group_key": _group_key_prop()},
        ("inventory_item_group_key",),
    ),
    _cap(
        "ebay.create_or_replace_inventory_item_group",
        "Create or replace a multi-variation inventory item group (full replace).",
        SCOPE_INVENTORY_WRITE,
        {
            "inventory_item_group_key": _group_key_prop(),
            "title": _str("Listing title for the group.", maxLength=80),
            "description": _str("Listing description for the group."),
            "subtitle": _str("Optional listing subtitle."),
            "aspects": _obj("Shared item specifics, e.g. {Brand: ['Acme']}."),
            "imageUrls": _arr("Image URLs shared by all variations."),
            "variantSKUs": _arr(
                "SKUs of the member items, from ebay.list_inventory_items."
            ),
            "variesBy": _obj("Variation aspects and which one drives pictures."),
            "videoIds": _arr("Video IDs, from ebay.create_video."),
        },
        ("inventory_item_group_key", "title", "variantSKUs"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_inventory_item_group",
        "Delete an inventory item group. Member items are kept.",
        SCOPE_INVENTORY_WRITE,
        {"inventory_item_group_key": _group_key_prop()},
        ("inventory_item_group_key",),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_migrate_listings",
        "Convert up to 5 legacy listings into inventory items and offers.",
        SCOPE_INVENTORY_WRITE,
        {
            "requests": _requests(
                "Objects of the form {listingId} for listings to migrate."
            )
        },
        ("requests",),
        destructive=True,
    ),
    _cap(
        "ebay.get_sku_location_mapping",
        "Read the fulfillment locations mapped to a listing SKU.",
        SCOPE_INVENTORY_READ,
        {"listing_id": _listing_id_prop(), "inventory_item_sku": _sku_path_prop()},
        ("listing_id", "inventory_item_sku"),
    ),
    _cap(
        "ebay.create_or_replace_sku_location_mapping",
        "Map fulfillment locations to a listing SKU (full replace).",
        SCOPE_INVENTORY_WRITE,
        {
            "listing_id": _listing_id_prop(),
            "inventory_item_sku": _sku_path_prop(),
            "locations": _arr(
                "Objects of the form {merchantLocationKey}, from ebay.get_locations.",
                {"type": "object"},
            ),
        },
        ("listing_id", "inventory_item_sku", "locations"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_sku_location_mapping",
        "Remove all fulfillment location mappings from a listing SKU.",
        SCOPE_INVENTORY_WRITE,
        {"listing_id": _listing_id_prop(), "inventory_item_sku": _sku_path_prop()},
        ("listing_id", "inventory_item_sku"),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_create_offers",
        "Create up to 25 draft offers in one call.",
        SCOPE_INVENTORY_WRITE,
        {
            "requests": _requests(
                "Offer objects with the same fields as ebay.create_offer."
            )
        },
        ("requests",),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_publish_offers",
        "Publish up to 25 draft offers as live listings.",
        SCOPE_INVENTORY_WRITE,
        {
            "requests": _requests(
                "Objects of the form {offerId}, from ebay.list_offers."
            )
        },
        ("requests",),
        destructive=True,
    ),
    _cap(
        "ebay.get_offer",
        "Price, quantity, policies, and listing status of one offer.",
        SCOPE_INVENTORY_READ,
        {"offer_id": _offer_id_prop()},
        ("offer_id",),
    ),
    _cap(
        "ebay.update_offer",
        "Replace an offer. Fields left out are cleared, so send the full offer.",
        SCOPE_INVENTORY_WRITE,
        {"offer_id": _offer_id_prop(), **_OFFER_PROPS},
        ("offer_id", "availableQuantity", "pricingSummary"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_offer",
        "Delete an offer. A published offer also ends its listing.",
        SCOPE_INVENTORY_WRITE,
        {"offer_id": _offer_id_prop()},
        ("offer_id",),
        destructive=True,
    ),
    _cap(
        "ebay.get_listing_fees",
        "Estimate listing fees for up to 250 unpublished offers.",
        SCOPE_INVENTORY_READ,
        {"offers": _requests("Objects of the form {offerId}, from ebay.list_offers.")},
        ("offers",),
    ),
    _cap(
        "ebay.publish_offer_by_inventory_item_group",
        "Publish all offers of an inventory item group as one variation listing.",
        SCOPE_INVENTORY_WRITE,
        {
            "inventoryItemGroupKey": _group_key_prop(),
            "marketplaceId": _marketplace_prop(),
        },
        ("inventoryItemGroupKey",),
        destructive=True,
    ),
    _cap(
        "ebay.withdraw_offer_by_inventory_item_group",
        "End the variation listing of an inventory item group.",
        SCOPE_INVENTORY_WRITE,
        {
            "inventoryItemGroupKey": _group_key_prop(),
            "marketplaceId": _marketplace_prop(),
        },
        ("inventoryItemGroupKey",),
        destructive=True,
    ),
    _cap(
        "ebay.get_location",
        "Address, hours, and status of one inventory location.",
        SCOPE_INVENTORY_READ,
        {"merchant_location_key": _location_key_prop()},
        ("merchant_location_key",),
    ),
    _cap(
        "ebay.create_location",
        "Create an inventory location (warehouse, store, or fulfillment center).",
        SCOPE_INVENTORY_WRITE,
        {
            "merchant_location_key": _str(
                "New unique key for the location, max 36 chars."
            ),
            **_LOCATION_PROPS,
            "merchantLocationStatus": _enum(
                "Initial status of the location.", ["ENABLED", "DISABLED"]
            ),
        },
        ("merchant_location_key", "location"),
        destructive=True,
    ),
    _cap(
        "ebay.update_location",
        "Update the details of an inventory location.",
        SCOPE_INVENTORY_WRITE,
        {"merchant_location_key": _location_key_prop(), **_LOCATION_PROPS},
        ("merchant_location_key",),
        destructive=True,
    ),
    _cap(
        "ebay.delete_location",
        "Delete an inventory location. Live listings stay but their offers can no longer be edited.",
        SCOPE_INVENTORY_WRITE,
        {"merchant_location_key": _location_key_prop()},
        ("merchant_location_key",),
        destructive=True,
    ),
    _cap(
        "ebay.disable_location",
        "Disable an inventory location so it no longer fulfills orders.",
        SCOPE_INVENTORY_WRITE,
        {"merchant_location_key": _location_key_prop()},
        ("merchant_location_key",),
        destructive=True,
    ),
    _cap(
        "ebay.enable_location",
        "Re-enable a disabled inventory location.",
        SCOPE_INVENTORY_WRITE,
        {"merchant_location_key": _location_key_prop()},
        ("merchant_location_key",),
        destructive=True,
    ),
]


# --- Account -----------------------------------------------------------------


def _policy_id_prop(kind: str, source: str, key: str) -> dict:
    return {
        "type": "string",
        "description": f"{kind.capitalize()} policy ID, from {source}.",
        "x-enum-from": source,
        "x-enum-value-path": f"$.{key}[*].{kind}PolicyId",
        "x-enum-label-path": f"$.{key}[*].name",
    }


def _custom_policy_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Custom policy ID, from ebay.list_custom_policies.",
        "x-enum-from": "ebay.list_custom_policies",
        "x-enum-value-path": "$.customPolicies[*].customPolicyId",
        "x-enum-label-path": "$.customPolicies[*].name",
    }


_POLICY_COMMON_PROPS = {
    "name": _str("Seller-defined policy name, unique per marketplace.", maxLength=64),
    "description": _str("Seller-only description of the policy.", maxLength=250),
    "marketplaceId": _marketplace_prop(),
    "categoryTypes": _arr(
        "Category types, e.g. [{name: 'ALL_EXCLUDING_MOTORS_VEHICLES'}].",
        {"type": "object"},
    ),
}

_FULFILLMENT_POLICY_PROPS = {
    **_POLICY_COMMON_PROPS,
    "freightShipping": _bool("Offer freight shipping for large items."),
    "globalShipping": _bool("Use the eBay Global Shipping Program for international."),
    "handlingTime": _obj("Handling time, e.g. {value: 1, unit: 'DAY'}."),
    "localPickup": _bool("Offer local pickup."),
    "pickupDropOff": _bool("Offer Click and Collect pickup."),
    "shippingOptions": _arr(
        "Domestic and international shipping options with their services.",
        {"type": "object"},
    ),
    "shipToLocations": _obj("Regions included in and excluded from shipping."),
}

_PAYMENT_POLICY_PROPS = {
    **_POLICY_COMMON_PROPS,
    "deposit": _obj("Deposit settings for motor vehicle listings."),
    "fullPaymentDueIn": _obj("Time to pay the balance for motor vehicles."),
    "immediatePay": _bool("Require immediate payment at checkout."),
    "paymentInstructions": _str("Payment instructions for motor vehicle buyers."),
    "paymentMethods": _arr(
        "Offline payment methods, for listings that allow them.", {"type": "object"}
    ),
}

_RETURN_POLICY_PROPS = {
    **_POLICY_COMMON_PROPS,
    "returnsAccepted": _bool("Whether the seller accepts returns."),
    "returnPeriod": _obj("Return window, e.g. {value: 30, unit: 'DAY'}."),
    "returnShippingCostPayer": _enum("Who pays return shipping.", ["BUYER", "SELLER"]),
    "refundMethod": _enum(
        "How refunds are given.", ["MONEY_BACK", "MERCHANDISE_CREDIT"]
    ),
    "returnMethod": _enum("Replacement option.", ["REPLACEMENT", "EXCHANGE"]),
    "returnInstructions": _str("Return instructions for buyers, where supported."),
    "restockingFeePercentage": _str("Restocking fee percentage, where supported."),
    "extendedHolidayReturnsOffered": _bool("Offer extended holiday returns."),
    "internationalOverride": _obj("Separate return terms for international buyers."),
}


def _policy_caps(kind: str, list_cap: str, list_key: str, props: dict) -> list:
    id_param = f"{kind}_policy_id"
    id_prop = {id_param: _policy_id_prop(kind, list_cap, list_key)}
    return [
        _cap(
            f"ebay.create_{kind}_policy",
            f"Create a {kind} business policy to reference from offers.",
            SCOPE_ACCOUNT_WRITE,
            props,
            ("name",),
            destructive=True,
        ),
        _cap(
            f"ebay.get_{kind}_policy",
            f"Read one {kind} business policy by ID.",
            SCOPE_ACCOUNT_READ,
            id_prop,
            (id_param,),
        ),
        _cap(
            f"ebay.get_{kind}_policy_by_name",
            f"Read one {kind} business policy by its name.",
            SCOPE_ACCOUNT_READ,
            {"name": _str("Exact policy name, from the policy list.")},
            ("name",),
        ),
        _cap(
            f"ebay.update_{kind}_policy",
            f"Replace a {kind} business policy. Send the full policy.",
            SCOPE_ACCOUNT_WRITE,
            {**id_prop, **props},
            (id_param, "name"),
            destructive=True,
        ),
        _cap(
            f"ebay.delete_{kind}_policy",
            f"Delete a {kind} business policy not used by any listing.",
            SCOPE_ACCOUNT_WRITE,
            id_prop,
            (id_param,),
            destructive=True,
        ),
    ]


_CUSTOM_POLICY_PROPS = {
    "name": _str("Seller-only name for the custom policy.", maxLength=65),
    "label": _str("Buyer-facing label shown on listings.", maxLength=65),
    "description": _str("Policy terms shown to buyers.", maxLength=15000),
}

_COUNTRY_PROP = _str("Two-letter ISO 3166 country code, e.g. US or CA.")
_JURISDICTION_PROP = _str(
    "Tax jurisdiction ID such as a state code, from ebay.get_sales_tax_jurisdictions."
)

CAPABILITIES += [
    *_policy_caps(
        "fulfillment",
        "ebay.get_fulfillment_policies",
        "fulfillmentPolicies",
        _FULFILLMENT_POLICY_PROPS,
    ),
    *_policy_caps(
        "payment", "ebay.get_payment_policies", "paymentPolicies", _PAYMENT_POLICY_PROPS
    ),
    *_policy_caps(
        "return", "ebay.get_return_policies", "returnPolicies", _RETURN_POLICY_PROPS
    ),
    _cap(
        "ebay.list_custom_policies",
        "List the seller's custom policies (product compliance and takeback).",
        SCOPE_ACCOUNT_READ,
        {
            "policy_types": _arr(
                "Policy types to return. Omit for all.",
                {"type": "string", "enum": ["PRODUCT_COMPLIANCE", "TAKE_BACK"]},
            )
        },
    ),
    _cap(
        "ebay.get_custom_policy",
        "Read the name, label, and description of one custom policy.",
        SCOPE_ACCOUNT_READ,
        {"custom_policy_id": _custom_policy_id_prop()},
        ("custom_policy_id",),
    ),
    _cap(
        "ebay.create_custom_policy",
        "Create a custom policy (product compliance or takeback).",
        SCOPE_ACCOUNT_WRITE,
        {
            **_CUSTOM_POLICY_PROPS,
            "policyType": _enum(
                "Custom policy type.", ["PRODUCT_COMPLIANCE", "TAKE_BACK"]
            ),
        },
        ("name", "label", "description", "policyType"),
        destructive=True,
    ),
    _cap(
        "ebay.update_custom_policy",
        "Replace the name, label, and terms of a custom policy.",
        SCOPE_ACCOUNT_WRITE,
        {"custom_policy_id": _custom_policy_id_prop(), **_CUSTOM_POLICY_PROPS},
        ("custom_policy_id", "name", "label", "description"),
        destructive=True,
    ),
    _cap(
        "ebay.get_payments_program",
        "Read whether the seller is opted in to eBay managed payments.",
        SCOPE_ACCOUNT_READ,
        {
            "payments_program_type": _enum(
                "Payments program.", ["EBAY_PAYMENTS"], default="EBAY_PAYMENTS"
            )
        },
    ),
    _cap(
        "ebay.get_payments_program_onboarding",
        "Read the seller's onboarding status for eBay managed payments.",
        SCOPE_ACCOUNT_READ,
        {
            "payments_program_type": _enum(
                "Payments program.", ["EBAY_PAYMENTS"], default="EBAY_PAYMENTS"
            )
        },
    ),
    _cap(
        "ebay.get_privileges",
        "Read the seller's selling limits and registration status.",
        SCOPE_ACCOUNT_READ,
    ),
    _cap(
        "ebay.get_opted_in_programs",
        "List the seller programs the account is opted in to.",
        SCOPE_ACCOUNT_READ,
    ),
    _cap(
        "ebay.opt_in_to_program",
        "Opt the seller in to a seller program.",
        SCOPE_ACCOUNT_WRITE,
        {
            "programType": _str(
                "Program, e.g. SELLING_POLICY_MANAGEMENT or OUT_OF_STOCK_CONTROL."
            )
        },
        ("programType",),
        destructive=True,
    ),
    _cap(
        "ebay.opt_out_of_program",
        "Opt the seller out of a seller program.",
        SCOPE_ACCOUNT_WRITE,
        {"programType": _str("Program, from ebay.get_opted_in_programs.")},
        ("programType",),
        destructive=True,
    ),
    _cap(
        "ebay.get_rate_tables",
        "List the seller's shipping rate tables.",
        SCOPE_ACCOUNT_READ,
        {"country_code": _str("Two-letter country code to filter by. Omit for all.")},
    ),
    _cap(
        "ebay.list_sales_taxes",
        "List the seller's sales tax table for a country.",
        SCOPE_ACCOUNT_READ,
        {"country_code": _COUNTRY_PROP},
        ("country_code",),
    ),
    _cap(
        "ebay.get_sales_tax",
        "Read the sales tax rate for one tax jurisdiction.",
        SCOPE_ACCOUNT_READ,
        {"country_code": _COUNTRY_PROP, "jurisdiction_id": _JURISDICTION_PROP},
        ("country_code", "jurisdiction_id"),
    ),
    _cap(
        "ebay.create_or_replace_sales_tax",
        "Set the sales tax rate for one tax jurisdiction.",
        SCOPE_ACCOUNT_WRITE,
        {
            "country_code": _COUNTRY_PROP,
            "jurisdiction_id": _JURISDICTION_PROP,
            "salesTaxPercentage": _str("Tax rate as a decimal string, e.g. '7.75'."),
            "shippingAndHandlingTaxed": _bool(
                "Apply the tax to shipping and handling."
            ),
        },
        ("country_code", "jurisdiction_id", "salesTaxPercentage"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_sales_tax",
        "Remove the sales tax rate for one tax jurisdiction.",
        SCOPE_ACCOUNT_WRITE,
        {"country_code": _COUNTRY_PROP, "jurisdiction_id": _JURISDICTION_PROP},
        ("country_code", "jurisdiction_id"),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_create_or_replace_sales_tax",
        "Set sales tax rates for many jurisdictions in one call.",
        SCOPE_ACCOUNT_WRITE,
        {
            "salesTaxInputList": _requests(
                "Entries with countryCode, taxJurisdictionId, salesTaxPercentage."
            )
        },
        ("salesTaxInputList",),
        destructive=True,
    ),
    _cap(
        "ebay.get_selling_subscriptions",
        "List the seller's eBay Store and other selling subscriptions.",
        SCOPE_ACCOUNT_READ,
        {
            "limit": _limit(100),
            "continuation_token": _str(
                "Page token, from the previous response's next."
            ),
        },
    ),
    _cap(
        "ebay.get_kyc",
        "List Know Your Customer checks the seller must complete.",
        SCOPE_ACCOUNT_READ,
    ),
    _cap(
        "ebay.get_advertising_eligibility",
        "Check the seller's eligibility for eBay advertising programs.",
        SCOPE_ACCOUNT_READ,
        {
            "program_types": _arr(
                "Programs to check, e.g. PROMOTED_LISTINGS_STANDARD. Omit for all."
            )
        },
    ),
]


# --- Fulfillment, payment disputes, finances ---------------------------------


def _dispute_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Payment dispute ID, from ebay.list_payment_disputes.",
        "x-enum-from": "ebay.list_payment_disputes",
        "x-enum-value-path": "$.paymentDisputeSummaries[*].paymentDisputeId",
        "x-enum-label-path": "$.paymentDisputeSummaries[*].orderId",
    }


def _payout_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Payout ID, from ebay.list_payouts.",
        "x-enum-from": "ebay.list_payouts",
        "x-enum-value-path": "$.payouts[*].payoutId",
        "x-enum-label-path": "$.payouts[*].payoutDate",
    }


_REVISION_PROP = _int(
    "Dispute revision number, from ebay.get_payment_dispute.", minimum=0
)
_RETURN_ADDRESS_PROP = _obj("Address the buyer should return the item to.")
_EVIDENCE_PROPS = {
    "evidenceType": _enum(
        "Kind of evidence being provided.",
        [
            "PROOF_OF_DELIVERY",
            "PROOF_OF_AUTHENTICITY",
            "PROOF_OF_ITEM_AS_DESCRIBED",
            "PROOF_OF_PICKUP",
            "TRACKING_INFORMATION",
        ],
    ),
    "files": _arr(
        "Objects of the form {fileId}, from an evidence file uploaded in Seller Hub.",
        {"type": "object"},
    ),
    "lineItems": _arr(
        "Order line items the evidence covers: {itemId, lineItemId}.",
        {"type": "object"},
    ),
}


def _fin_filter(example: str) -> dict:
    return _str(f"eBay filter expression, e.g. {example}")


_FIN_SORT_PROP = _str("Sort field, e.g. transactionDate or -transactionDate.")

CAPABILITIES += [
    _cap(
        "ebay.list_shipping_fulfillments",
        "List the shipping fulfillments (packages and tracking) of an order.",
        SCOPE_FULFILLMENT_READ,
        {"order_id": _order_id_prop()},
        ("order_id",),
    ),
    _cap(
        "ebay.get_shipping_fulfillment",
        "Read one shipping fulfillment of an order.",
        SCOPE_FULFILLMENT_READ,
        {
            "order_id": _order_id_prop(),
            "fulfillment_id": _str(
                "Fulfillment ID, from ebay.list_shipping_fulfillments."
            ),
        },
        ("order_id", "fulfillment_id"),
    ),
    _cap(
        "ebay.list_payment_disputes",
        "List payment disputes filed against the seller.",
        SCOPE_PAYMENT_DISPUTE,
        {
            "order_id": _str("Only disputes for this order ID, from ebay.list_orders."),
            "buyer_username": _str("Only disputes opened by this buyer username."),
            "open_date_from": _str(
                "Disputes opened on or after this UTC time.", format="date-time"
            ),
            "open_date_to": _str(
                "Disputes opened on or before this UTC time.", format="date-time"
            ),
            "payment_dispute_status": _arr(
                "Statuses to include, e.g. OPEN, ACTION_NEEDED, CLOSED."
            ),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_payment_dispute",
        "Read full detail of one payment dispute.",
        SCOPE_PAYMENT_DISPUTE,
        {"payment_dispute_id": _dispute_id_prop()},
        ("payment_dispute_id",),
    ),
    _cap(
        "ebay.get_payment_dispute_activities",
        "List the activity history of a payment dispute.",
        SCOPE_PAYMENT_DISPUTE,
        {"payment_dispute_id": _dispute_id_prop()},
        ("payment_dispute_id",),
    ),
    _cap(
        "ebay.accept_payment_dispute",
        "Accept a payment dispute. The buyer keeps the refund; this is final.",
        SCOPE_PAYMENT_DISPUTE,
        {
            "payment_dispute_id": _dispute_id_prop(),
            "revision": _REVISION_PROP,
            "returnAddress": _RETURN_ADDRESS_PROP,
        },
        ("payment_dispute_id", "revision"),
        destructive=True,
    ),
    _cap(
        "ebay.contest_payment_dispute",
        "Contest a payment dispute after adding evidence.",
        SCOPE_PAYMENT_DISPUTE,
        {
            "payment_dispute_id": _dispute_id_prop(),
            "revision": _REVISION_PROP,
            "note": _str(
                "Note for eBay about why the dispute is contested.", maxLength=1000
            ),
            "returnAddress": _RETURN_ADDRESS_PROP,
        },
        ("payment_dispute_id", "revision"),
        destructive=True,
    ),
    _cap(
        "ebay.add_payment_dispute_evidence",
        "Attach an evidence set to a payment dispute.",
        SCOPE_PAYMENT_DISPUTE,
        {"payment_dispute_id": _dispute_id_prop(), **_EVIDENCE_PROPS},
        ("payment_dispute_id", "evidenceType", "files", "lineItems"),
        destructive=True,
    ),
    _cap(
        "ebay.update_payment_dispute_evidence",
        "Add files to an existing evidence set of a payment dispute.",
        SCOPE_PAYMENT_DISPUTE,
        {
            "payment_dispute_id": _dispute_id_prop(),
            "evidenceId": _str("Evidence set ID, from ebay.get_payment_dispute."),
            **_EVIDENCE_PROPS,
        },
        ("payment_dispute_id", "evidenceId", "evidenceType", "files", "lineItems"),
        destructive=True,
    ),
    _cap(
        "ebay.list_transactions",
        "List monetary transactions: sales, refunds, credits, fees, and more.",
        SCOPE_FINANCES,
        {
            "filter": _fin_filter("transactionType:{SALE},transactionStatus:{PAYOUT}"),
            "sort": _FIN_SORT_PROP,
            "limit": _limit(1000),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_transaction_summary",
        "Summarize transaction totals by type for a filter.",
        SCOPE_FINANCES,
        {"filter": _fin_filter("transactionStatus:{PAYOUT}")},
    ),
    _cap(
        "ebay.list_payouts",
        "List payouts sent to the seller's bank account.",
        SCOPE_FINANCES,
        {
            "filter": _fin_filter("payoutStatus:{SUCCEEDED}"),
            "sort": _str("Sort field, e.g. payoutDate or -payoutDate."),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_payout",
        "Amount, status, bank account, and date of one payout.",
        SCOPE_FINANCES,
        {"payout_id": _payout_id_prop()},
        ("payout_id",),
    ),
    _cap(
        "ebay.get_payout_summary",
        "Summarize payout count and total amount for a filter.",
        SCOPE_FINANCES,
        {"filter": _fin_filter("payoutDate:[2024-01-01T00:00:00.000Z..]")},
    ),
    _cap(
        "ebay.get_seller_funds_summary",
        "Read the seller's available, processing, and on-hold funds.",
        SCOPE_FINANCES,
    ),
    _cap(
        "ebay.get_transfer",
        "Read one transfer (a reimbursement charge to the seller).",
        SCOPE_FINANCES,
        {
            "transfer_id": _str(
                "Transfer ID, from a TRANSFER entry in ebay.list_transactions."
            )
        },
        ("transfer_id",),
    ),
    _cap(
        "ebay.list_billing_activities",
        "List billing activities such as fees and charges.",
        SCOPE_FINANCES,
        {
            "filter": _fin_filter("transactionDate:[2024-01-01T00:00:00.000Z..]"),
            "sort": _FIN_SORT_PROP,
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.list_order_earnings",
        "List order-level earnings: gross, expenses, refunds, and net.",
        SCOPE_FINANCES_EARNINGS,
        {
            "filter": _fin_filter("orderCreationDate:[2024-01-01T00:00:00.000Z..]"),
            "sort": _str("Sort field, e.g. orderCreationDate or -orderCreationDate."),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_order_earnings",
        "Read the earnings breakdown of one order.",
        SCOPE_FINANCES_EARNINGS,
        {"order_id": _order_id_prop()},
        ("order_id",),
    ),
    _cap(
        "ebay.get_order_earnings_summary",
        "Summarize order earnings totals for a filter.",
        SCOPE_FINANCES_EARNINGS,
        {"filter": _fin_filter("orderCreationDate:[2024-01-01T00:00:00.000Z..]")},
    ),
]


# --- Marketing ---------------------------------------------------------------


def _campaign_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Promoted Listings campaign ID, from ebay.list_campaigns.",
        "x-enum-from": "ebay.list_campaigns",
        "x-enum-value-path": "$.campaigns[*].campaignId",
        "x-enum-label-path": "$.campaigns[*].campaignName",
    }


def _promotion_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Promotion ID, from ebay.list_promotions.",
        "x-enum-from": "ebay.list_promotions",
        "x-enum-value-path": "$.promotions[*].promotionId",
        "x-enum-label-path": "$.promotions[*].name",
    }


def _email_campaign_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Email campaign ID, from ebay.list_email_campaigns.",
        "x-enum-from": "ebay.list_email_campaigns",
        "x-enum-value-path": "$.campaigns[*].emailCampaignId",
        "x-enum-label-path": "$.campaigns[*].subject",
    }


def _report_task_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Ad report task ID, from ebay.list_ad_report_tasks.",
        "x-enum-from": "ebay.list_ad_report_tasks",
        "x-enum-value-path": "$.reportTasks[*].reportTaskId",
        "x-enum-label-path": "$.reportTasks[*].reportName",
    }


_AD_GROUP_ID = _str("Ad group ID, from ebay.list_ad_groups.")
_AD_ID = _str("Ad ID, from ebay.list_ads.")
_KEYWORD_ID = _str("Keyword ID, from ebay.list_keywords.")
_NEG_KEYWORD_ID = _str("Negative keyword ID, from ebay.list_negative_keywords.")
_BID_PCT = _str("Ad rate as a percent string, e.g. '5.0'.")
_INV_REF_ID = _str("SKU or inventory item group key of the ad target.")
_INV_REF_TYPE = _enum(
    "Kind of inventory reference.", ["INVENTORY_ITEM", "INVENTORY_ITEM_GROUP"]
)
_DATE_RANGE = "Date range as start..end in UTC ISO 8601, either side optional."
_PROMO_STATUS = _enum(
    "Promotion status.", ["DRAFT", "SCHEDULED", "RUNNING", "PAUSED", "ENDED"]
)
_PROMO_TYPE = _enum(
    "Promotion type.",
    ["CODED_COUPON", "MARKDOWN_SALE", "ORDER_DISCOUNT", "VOLUME_DISCOUNT"],
)
_CHANNELS = _arr(
    "Ad channels, e.g. ON_SITE or OFF_SITE.",
    {"type": "string", "enum": ["ON_SITE", "OFF_SITE"]},
)

_CAMPAIGN_DATES = {
    "startDate": _str("Campaign start time in UTC ISO 8601.", format="date-time"),
    "endDate": _str("Campaign end time in UTC ISO 8601. Omit to run until ended."),
}

_ITEM_PROMOTION_PROPS = {
    "name": _str("Seller-only promotion name.", maxLength=90),
    "description": _str("Buyer-facing promotion text, e.g. 'Buy 1 get 1 20% off'."),
    "marketplaceId": _marketplace_prop(),
    "promotionType": _PROMO_TYPE,
    "promotionStatus": _enum("Create as draft or scheduled.", ["DRAFT", "SCHEDULED"]),
    "startDate": _str("Promotion start time in UTC ISO 8601.", format="date-time"),
    "endDate": _str("Promotion end time in UTC ISO 8601.", format="date-time"),
    "priority": _str("Order in which overlapping promotions apply, e.g. PRIORITY_1."),
    "promotionImageUrl": _str("Image URL shown with the promotion.", format="uri"),
    "discountRules": _arr(
        "Discount specification and benefit rules.", {"type": "object"}
    ),
    "inventoryCriterion": _obj("Which listings the promotion applies to."),
    "couponConfiguration": _obj("Coupon code settings, for CODED_COUPON promotions."),
    "budget": _obj(
        "Maximum total discount amount, e.g. {value: '500', currency: 'USD'}."
    ),
    "applyDiscountToSingleItemOnly": _bool(
        "Apply the discount to one item per order only."
    ),
}

_MARKDOWN_PROPS = {
    "name": _str("Seller-only promotion name.", maxLength=90),
    "description": _str("Buyer-facing promotion text."),
    "marketplaceId": _marketplace_prop(),
    "promotionStatus": _enum("Create as draft or scheduled.", ["DRAFT", "SCHEDULED"]),
    "startDate": _str("Sale start time in UTC ISO 8601.", format="date-time"),
    "endDate": _str("Sale end time in UTC ISO 8601.", format="date-time"),
    "priority": _str("Order in which overlapping promotions apply, e.g. PRIORITY_1."),
    "promotionImageUrl": _str("Image URL shown with the sale.", format="uri"),
    "selectedInventoryDiscounts": _arr(
        "Discount and inventory criterion pairs.", {"type": "object"}
    ),
    "applyFreeShipping": _bool("Upgrade the cheapest domestic shipping to free."),
    "autoSelectFutureInventory": _bool("Add new matching listings automatically."),
    "blockPriceIncreaseInItemRevision": _bool("Block price increases during the sale."),
}

_EMAIL_CAMPAIGN_PROPS = {
    "audienceCodes": _arr("Audience codes, from ebay.get_email_campaign_audiences."),
    "subject": _str("Email subject line."),
    "personalizedMessage": _str("Seller message in the email body."),
    "scheduleDate": _str("Send time in UTC ISO 8601. Omit to send now."),
    "itemSelectMode": _enum("How items are picked.", ["AUTO", "MANUAL"]),
    "itemIds": _arr("Listing IDs to feature, when itemSelectMode is MANUAL."),
    "categoryId": _str("Store or eBay category ID to pick items from."),
    "categoryType": _enum("Kind of category ID.", ["EBAY", "STORE"]),
    "priceRange": _obj("Price range of items to pick: {min, max}."),
    "sort": _str("Item sort order, e.g. NEWLY_LISTED or ENDING_SOONEST."),
    "promotionId": _str("Promotion to feature, from ebay.list_promotions."),
    "promotionSelectModeEnum": _enum(
        "How the promotion is picked.", ["AUTO", "MANUAL"]
    ),
}

_REPORT_TASK_PROPS = {
    "reportType": _str("Report type, e.g. CAMPAIGN_PERFORMANCE_REPORT."),
    "dateFrom": _str("Report start time in UTC ISO 8601.", format="date-time"),
    "dateTo": _str("Report end time in UTC ISO 8601.", format="date-time"),
    "metricKeys": _arr("Metrics, from ebay.get_ad_report_metadata_for_type."),
    "dimensions": _arr("Dimensions with optional annotation keys.", {"type": "object"}),
    "reportFormat": _enum("Report file format.", ["TSV_GZIP"], default="TSV_GZIP"),
    "marketplaceId": _marketplace_prop(),
    "campaignIds": _arr("Campaign IDs to include, from ebay.list_campaigns."),
    "channels": _CHANNELS,
    "fundingModels": _arr("Funding models, e.g. COST_PER_SALE or COST_PER_CLICK."),
    "listingIds": _arr("Listing IDs to include."),
    "inventoryReferences": _arr("SKU references to include.", {"type": "object"}),
    "additionalRecords": _arr("Extra record types, e.g. ITEM_ID."),
}


def _mkt_read(cid, desc, props=None, required=()):
    return _cap(cid, desc, SCOPE_MARKETING_READ, props, required)


def _mkt_write(cid, desc, props=None, required=(), destructive=True):
    return _cap(cid, desc, SCOPE_MARKETING_WRITE, props, required, destructive)


def _bulk_cap(cid, desc, item_desc):
    return _mkt_write(
        cid,
        desc,
        {"campaign_id": _campaign_id_prop(), "requests": _requests(item_desc)},
        ("campaign_id", "requests"),
    )


_CAMPAIGN_ONLY = {"campaign_id": _campaign_id_prop()}

CAPABILITIES += [
    _mkt_read(
        "ebay.list_campaigns",
        "List Promoted Listings campaigns.",
        {
            "campaign_name": _str("Only campaigns with this exact name."),
            "campaign_status": _arr(
                "Statuses, e.g. RUNNING, PAUSED, ENDED, SCHEDULED."
            ),
            "campaign_targeting_types": _arr("Targeting types, e.g. MANUAL or SMART."),
            "channels": _CHANNELS,
            "funding_strategy": _str("Funding model, e.g. COST_PER_SALE."),
            "start_date_range": _str(_DATE_RANGE),
            "end_date_range": _str(_DATE_RANGE),
            "limit": _limit(500),
            "offset": _offset(),
        },
    ),
    _mkt_read(
        "ebay.get_campaign",
        "Campaign status, budget, funding model, and criteria.",
        _CAMPAIGN_ONLY,
        ("campaign_id",),
    ),
    _mkt_read(
        "ebay.get_campaign_by_name",
        "Read one campaign by its name.",
        {"campaign_name": _str("Exact campaign name, from ebay.list_campaigns.")},
        ("campaign_name",),
    ),
    _mkt_read(
        "ebay.find_campaign_by_ad_reference",
        "Find the campaigns that promote a listing or SKU.",
        {
            "listing_id": _str("Listing ID to look up."),
            "inventory_reference_id": _INV_REF_ID,
            "inventory_reference_type": _INV_REF_TYPE,
        },
    ),
    _mkt_write(
        "ebay.create_campaign",
        "Create a Promoted Listings campaign. Ads cost money once it runs.",
        {
            "campaignName": _str("Seller-defined campaign name, unique per seller."),
            "fundingStrategy": _obj(
                "Funding model and default bid, e.g. {fundingModel: 'COST_PER_SALE'}."
            ),
            **_CAMPAIGN_DATES,
            "marketplaceId": _marketplace_prop(),
            "budget": _obj("Daily budget, for COST_PER_CLICK campaigns."),
            "campaignCriterion": _obj("Rules that select listings automatically."),
            "campaignTargetingType": _enum("Targeting type.", ["MANUAL", "SMART"]),
            "channels": _CHANNELS,
        },
        ("campaignName", "fundingStrategy", "startDate"),
    ),
    _mkt_write(
        "ebay.clone_campaign",
        "Copy an ended campaign into a new campaign.",
        {
            **_CAMPAIGN_ONLY,
            "campaignName": _str("Name for the new campaign."),
            **_CAMPAIGN_DATES,
            "fundingStrategy": _obj("Funding model and bid for the new campaign."),
        },
        ("campaign_id", "campaignName", "startDate"),
    ),
    _mkt_write(
        "ebay.delete_campaign",
        "Delete an ended campaign.",
        _CAMPAIGN_ONLY,
        ("campaign_id",),
    ),
    _mkt_write(
        "ebay.end_campaign",
        "End a running or paused campaign. It cannot be restarted.",
        _CAMPAIGN_ONLY,
        ("campaign_id",),
    ),
    _mkt_write(
        "ebay.pause_campaign",
        "Pause a running campaign.",
        _CAMPAIGN_ONLY,
        ("campaign_id",),
    ),
    _mkt_write(
        "ebay.resume_campaign",
        "Resume a paused campaign.",
        _CAMPAIGN_ONLY,
        ("campaign_id",),
    ),
    _mkt_write(
        "ebay.update_campaign_identification",
        "Rename a campaign or change its start and end dates.",
        {
            **_CAMPAIGN_ONLY,
            "campaignName": _str("New campaign name."),
            **_CAMPAIGN_DATES,
        },
        ("campaign_id",),
    ),
    _mkt_write(
        "ebay.update_campaign_budget",
        "Change the daily budget of a cost-per-click campaign.",
        {
            **_CAMPAIGN_ONLY,
            "daily": _obj(
                "Daily budget, e.g. {amount: {value: '20', currency: 'USD'}}."
            ),
        },
        ("campaign_id", "daily"),
    ),
    _mkt_write(
        "ebay.update_ad_rate_strategy",
        "Change the ad rate strategy of a cost-per-sale campaign.",
        {
            **_CAMPAIGN_ONLY,
            "adRateStrategy": _enum("Ad rate strategy.", ["FIXED", "DYNAMIC"]),
            "bidPercentage": _BID_PCT,
            "dynamicAdRatePreferences": _arr(
                "Dynamic ad rate adjustments and caps.", {"type": "object"}
            ),
        },
        ("campaign_id", "adRateStrategy"),
    ),
    _mkt_write(
        "ebay.update_bidding_strategy",
        "Change the bidding strategy of a cost-per-click campaign.",
        {
            **_CAMPAIGN_ONLY,
            "biddingStrategy": _enum("Bidding strategy.", ["FIXED", "DYNAMIC"]),
            "bidPreferences": _arr("Bid caps and adjustments.", {"type": "object"}),
        },
        ("campaign_id", "biddingStrategy"),
    ),
    _mkt_write(
        "ebay.suggest_budget",
        "Get eBay's suggested daily budget for a new cost-per-click campaign.",
        destructive=False,
    ),
    _mkt_write(
        "ebay.suggest_items",
        "Get listings eBay suggests adding to a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "category_ids": _arr("Leaf category IDs to limit suggestions to."),
            "limit": _limit(1000),
            "offset": _offset(),
        },
        ("campaign_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.suggest_max_cpc",
        "Get suggested maximum cost-per-click bids for listings.",
        {
            "listingIds": _arr("Listing IDs to price."),
            "marketplaceId": _marketplace_prop(),
        },
        ("listingIds",),
        destructive=False,
    ),
    _mkt_read(
        "ebay.list_ads",
        "List the ads in a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_ids": _arr("Only ads in these ad groups."),
            "ad_status": _str("Only ads with this status, e.g. ACTIVE or PAUSED."),
            "listing_ids": _arr("Only ads for these listing IDs."),
            "limit": _limit(500),
            "offset": _offset(),
        },
        ("campaign_id",),
    ),
    _mkt_read(
        "ebay.get_ad",
        "Read one ad in a campaign.",
        {**_CAMPAIGN_ONLY, "ad_id": _AD_ID},
        ("campaign_id", "ad_id"),
    ),
    _mkt_write(
        "ebay.create_ad",
        "Promote a listing in a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "listingId": _str("Listing ID to promote."),
            "bidPercentage": _BID_PCT,
            "adGroupId": _AD_GROUP_ID,
        },
        ("campaign_id", "listingId"),
    ),
    _mkt_write(
        "ebay.create_ads_by_inventory_reference",
        "Promote a SKU or item group in a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "inventoryReferenceId": _INV_REF_ID,
            "inventoryReferenceType": _INV_REF_TYPE,
            "bidPercentage": _BID_PCT,
            "adGroupId": _AD_GROUP_ID,
        },
        ("campaign_id", "inventoryReferenceId", "inventoryReferenceType"),
    ),
    _mkt_write(
        "ebay.delete_ad",
        "Remove an ad from a campaign.",
        {**_CAMPAIGN_ONLY, "ad_id": _AD_ID},
        ("campaign_id", "ad_id"),
    ),
    _mkt_write(
        "ebay.delete_ads_by_inventory_reference",
        "Remove the ads for a SKU or item group from a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "inventoryReferenceId": _INV_REF_ID,
            "inventoryReferenceType": _INV_REF_TYPE,
        },
        ("campaign_id", "inventoryReferenceId", "inventoryReferenceType"),
    ),
    _mkt_read(
        "ebay.get_ads_by_inventory_reference",
        "Read the ads for a SKU or item group in a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "inventory_reference_id": _INV_REF_ID,
            "inventory_reference_type": _INV_REF_TYPE,
        },
        ("campaign_id", "inventory_reference_id", "inventory_reference_type"),
    ),
    _mkt_write(
        "ebay.update_ad_bid",
        "Change the ad rate of one ad.",
        {**_CAMPAIGN_ONLY, "ad_id": _AD_ID, "bidPercentage": _BID_PCT},
        ("campaign_id", "ad_id", "bidPercentage"),
    ),
    _bulk_cap(
        "ebay.bulk_create_ads_by_inventory_reference",
        "Promote up to 500 SKUs or item groups in a campaign.",
        "Entries with inventoryReferenceId, inventoryReferenceType, bidPercentage.",
    ),
    _bulk_cap(
        "ebay.bulk_create_ads_by_listing_id",
        "Promote up to 500 listings in a campaign.",
        "Entries with listingId and bidPercentage.",
    ),
    _bulk_cap(
        "ebay.bulk_delete_ads_by_inventory_reference",
        "Remove up to 500 SKU or item group ads from a campaign.",
        "Entries with inventoryReferenceId and inventoryReferenceType.",
    ),
    _bulk_cap(
        "ebay.bulk_delete_ads_by_listing_id",
        "Remove up to 500 listing ads from a campaign.",
        "Entries of the form {listingId}.",
    ),
    _bulk_cap(
        "ebay.bulk_update_ads_bid_by_inventory_reference",
        "Change the ad rate of up to 500 SKU or item group ads.",
        "Entries with inventoryReferenceId, inventoryReferenceType, bidPercentage.",
    ),
    _bulk_cap(
        "ebay.bulk_update_ads_bid_by_listing_id",
        "Change the ad rate of up to 500 listing ads.",
        "Entries with listingId and bidPercentage.",
    ),
    _bulk_cap(
        "ebay.bulk_update_ads_status",
        "Change the status of up to 500 ads by ad ID.",
        "Entries with adId and adStatus (ACTIVE, PAUSED, ARCHIVED).",
    ),
    _bulk_cap(
        "ebay.bulk_update_ads_status_by_listing_id",
        "Change the status of up to 500 ads by listing ID.",
        "Entries with listingId, adGroupId, and adStatus.",
    ),
    _mkt_read(
        "ebay.list_ad_groups",
        "List the ad groups in a cost-per-click campaign.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_status": _arr("Statuses, e.g. ACTIVE, PAUSED, ARCHIVED."),
            "limit": _limit(500),
            "offset": _offset(),
        },
        ("campaign_id",),
    ),
    _mkt_read(
        "ebay.get_ad_group",
        "Name, status, and default bid of one ad group in a campaign.",
        {**_CAMPAIGN_ONLY, "ad_group_id": _AD_GROUP_ID},
        ("campaign_id", "ad_group_id"),
    ),
    _mkt_write(
        "ebay.create_ad_group",
        "Create an ad group in a cost-per-click campaign.",
        {
            **_CAMPAIGN_ONLY,
            "name": _str("Ad group name."),
            "defaultBid": _obj(
                "Default keyword bid, e.g. {value: '0.50', currency: 'USD'}."
            ),
        },
        ("campaign_id", "name"),
    ),
    _mkt_write(
        "ebay.update_ad_group",
        "Rename an ad group or change its status or default bid.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_id": _AD_GROUP_ID,
            "name": _str("New ad group name."),
            "adGroupStatus": _enum("New status.", ["ACTIVE", "PAUSED", "ARCHIVED"]),
            "defaultBid": _obj(
                "Default keyword bid, e.g. {value: '0.50', currency: 'USD'}."
            ),
        },
        ("campaign_id", "ad_group_id"),
    ),
    _mkt_write(
        "ebay.suggest_bids",
        "Get suggested bids for keywords in an ad group.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_id": _AD_GROUP_ID,
            "keywords": _arr(
                "Keywords as {keywordText, matchType}.", {"type": "object"}
            ),
        },
        ("campaign_id", "ad_group_id", "keywords"),
        destructive=False,
    ),
    _mkt_write(
        "ebay.suggest_keywords",
        "Get keyword suggestions for an ad group.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_id": _AD_GROUP_ID,
            "listingIds": _arr("Listing IDs to base suggestions on."),
            "additionalInfo": _arr("Extra data to return, e.g. BID."),
            "exclusions": _arr("Keywords to leave out of the suggestions."),
            "matchType": _enum("Keyword match type.", ["BROAD", "EXACT", "PHRASE"]),
        },
        ("campaign_id", "ad_group_id"),
        destructive=False,
    ),
    _mkt_read(
        "ebay.list_keywords",
        "List the keywords in a campaign.",
        {
            **_CAMPAIGN_ONLY,
            "ad_group_ids": _arr("Only keywords in these ad groups."),
            "keyword_status": _arr("Statuses, e.g. ACTIVE, PAUSED, ARCHIVED."),
            "limit": _limit(500),
            "offset": _offset(),
        },
        ("campaign_id",),
    ),
    _mkt_read(
        "ebay.get_keyword",
        "Read one keyword in a campaign.",
        {**_CAMPAIGN_ONLY, "keyword_id": _KEYWORD_ID},
        ("campaign_id", "keyword_id"),
    ),
    _mkt_write(
        "ebay.create_keyword",
        "Add a keyword to an ad group.",
        {
            **_CAMPAIGN_ONLY,
            "adGroupId": _AD_GROUP_ID,
            "keywordText": _str("Keyword text."),
            "matchType": _enum("Keyword match type.", ["BROAD", "EXACT", "PHRASE"]),
            "bid": _obj("Keyword bid, e.g. {value: '0.50', currency: 'USD'}."),
        },
        ("campaign_id", "adGroupId", "keywordText", "matchType"),
    ),
    _mkt_write(
        "ebay.update_keyword",
        "Change the bid or status of a keyword.",
        {
            **_CAMPAIGN_ONLY,
            "keyword_id": _KEYWORD_ID,
            "bid": _obj("New keyword bid, e.g. {value: '0.50', currency: 'USD'}."),
            "keywordStatus": _enum("New status.", ["ACTIVE", "PAUSED", "ARCHIVED"]),
        },
        ("campaign_id", "keyword_id"),
    ),
    _bulk_cap(
        "ebay.bulk_create_keywords",
        "Add up to 500 keywords to a campaign.",
        "Entries with adGroupId, keywordText, matchType, and bid.",
    ),
    _bulk_cap(
        "ebay.bulk_update_keywords",
        "Change the bid or status of up to 500 keywords.",
        "Entries with keywordId plus bid or keywordStatus.",
    ),
    _mkt_read(
        "ebay.list_negative_keywords",
        "List keywords that block ads from showing in priority strategy campaigns.",
        {
            "campaign_ids": _arr("Only negative keywords in these campaigns."),
            "ad_group_ids": _arr("Only negative keywords in these ad groups."),
            "negative_keyword_status": _arr("Statuses, e.g. ACTIVE or ARCHIVED."),
            "limit": _limit(500),
            "offset": _offset(),
        },
    ),
    _mkt_read(
        "ebay.get_negative_keyword",
        "Text, match type, and status of one negative keyword.",
        {"negative_keyword_id": _NEG_KEYWORD_ID},
        ("negative_keyword_id",),
    ),
    _mkt_write(
        "ebay.create_negative_keyword",
        "Add a negative keyword to a campaign or ad group.",
        {
            "campaignId": _str("Campaign ID, from ebay.list_campaigns."),
            "adGroupId": _AD_GROUP_ID,
            "negativeKeywordText": _str("Keyword text to exclude."),
            "negativeKeywordMatchType": _enum("Match type.", ["EXACT", "PHRASE"]),
        },
        ("campaignId", "negativeKeywordText", "negativeKeywordMatchType"),
    ),
    _mkt_write(
        "ebay.update_negative_keyword",
        "Change the status of a negative keyword.",
        {
            "negative_keyword_id": _NEG_KEYWORD_ID,
            "negativeKeywordStatus": _enum("New status.", ["ACTIVE", "ARCHIVED"]),
        },
        ("negative_keyword_id", "negativeKeywordStatus"),
    ),
    _mkt_write(
        "ebay.bulk_create_negative_keywords",
        "Add up to 500 negative keywords.",
        {
            "requests": _requests(
                "Entries with campaignId, negativeKeywordText, negativeKeywordMatchType."
            )
        },
        ("requests",),
    ),
    _mkt_write(
        "ebay.bulk_update_negative_keywords",
        "Change the status of up to 500 negative keywords.",
        {
            "requests": _requests(
                "Entries with negativeKeywordId and negativeKeywordStatus."
            )
        },
        ("requests",),
    ),
    _cap(
        "ebay.get_ad_report_metadata",
        "List the ad report types with their dimensions and metrics.",
        SCOPE_PUBLIC,
        {
            "funding_model": _str(
                "Funding model, e.g. COST_PER_SALE or COST_PER_CLICK."
            ),
            "channel": _str("Channel, e.g. ON_SITE or OFF_SITE."),
        },
    ),
    _cap(
        "ebay.get_ad_report_metadata_for_type",
        "Read the dimensions and metrics of one ad report type.",
        SCOPE_PUBLIC,
        {
            "report_type": _str("Report type, from ebay.get_ad_report_metadata."),
            "funding_model": _str(
                "Funding model, e.g. COST_PER_SALE or COST_PER_CLICK."
            ),
            "channel": _str("Channel, e.g. ON_SITE or OFF_SITE."),
        },
        ("report_type",),
    ),
    _mkt_write(
        "ebay.list_ad_report_tasks",
        "List ad report tasks and their status.",
        {
            "report_task_statuses": _arr("Statuses, e.g. PENDING, SUCCESS, FAILED."),
            "limit": _limit(500),
            "offset": _offset(),
        },
        destructive=False,
    ),
    _mkt_write(
        "ebay.create_ad_report_task",
        "Request an ad performance report. The task ID is returned as resourceId.",
        _REPORT_TASK_PROPS,
        ("reportType", "dateFrom", "dateTo", "metricKeys"),
    ),
    _mkt_write(
        "ebay.get_ad_report_task",
        "Read one ad report task, including its report download link.",
        {"report_task_id": _report_task_id_prop()},
        ("report_task_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.delete_ad_report_task",
        "Delete an ad report task and the report it produced.",
        {"report_task_id": _report_task_id_prop()},
        ("report_task_id",),
    ),
    _mkt_read(
        "ebay.list_promotions",
        "List the seller's discount promotions.",
        {
            "promotion_status": _PROMO_STATUS,
            "promotion_type": _PROMO_TYPE,
            "q": _str("Text to match in promotion names."),
            "sort": _str("Sort field, e.g. START_DATE or -END_DATE."),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _mkt_write(
        "ebay.get_promotion_listing_set",
        "List the listings included in a promotion.",
        {
            "promotion_id": _promotion_id_prop(),
            "q": _str("Text to match in listing titles."),
            "sort": _str("Sort field, e.g. PRICE or -TITLE."),
            "status": _str("Listing status, e.g. ACTIVE or ENDED."),
            "limit": _limit(200),
            "offset": _offset(),
        },
        ("promotion_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.pause_promotion",
        "Pause a running promotion.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.resume_promotion",
        "Resume a paused promotion.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
    ),
    _mkt_read(
        "ebay.list_promotion_reports",
        "List per-promotion performance reports.",
        {
            "promotion_status": _PROMO_STATUS,
            "promotion_type": _PROMO_TYPE,
            "q": _str("Text to match in promotion names."),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _mkt_read(
        "ebay.get_promotion_summary_report",
        "Read the summary performance report for all promotions.",
    ),
    _mkt_write(
        "ebay.create_item_promotion",
        "Create a threshold, volume, or coded coupon promotion.",
        _ITEM_PROMOTION_PROPS,
        ("name", "promotionType", "startDate", "endDate"),
    ),
    _mkt_read(
        "ebay.get_item_promotion",
        "Read one threshold, volume, or coded coupon promotion.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.update_item_promotion",
        "Replace a threshold, volume, or coded coupon promotion.",
        {"promotion_id": _promotion_id_prop(), **_ITEM_PROMOTION_PROPS},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.delete_item_promotion",
        "Delete a threshold, volume, or coded coupon promotion.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.create_item_price_markdown_promotion",
        "Create a markdown sale that lowers listing prices.",
        _MARKDOWN_PROPS,
        ("name", "startDate", "endDate", "selectedInventoryDiscounts"),
    ),
    _mkt_write(
        "ebay.get_item_price_markdown_promotion",
        "Discount, dates, and selected listings of one markdown sale.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.update_item_price_markdown_promotion",
        "Replace a markdown sale.",
        {"promotion_id": _promotion_id_prop(), **_MARKDOWN_PROPS},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.delete_item_price_markdown_promotion",
        "Delete a markdown sale. Running sales must be ended first.",
        {"promotion_id": _promotion_id_prop()},
        ("promotion_id",),
    ),
    _mkt_write(
        "ebay.list_email_campaigns",
        "List the seller's eBay Store email campaigns.",
        {
            "q": _str("Filter, e.g. emailCampaignStatus:SENT."),
            "sort": _str("Sort field, e.g. -creationDate."),
            "limit": _limit(200),
            "offset": _offset(),
        },
        destructive=False,
    ),
    _mkt_write(
        "ebay.get_email_campaign",
        "Subject, audience, status, and schedule of one email campaign.",
        {"email_campaign_id": _email_campaign_id_prop()},
        ("email_campaign_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.create_email_campaign",
        "Create an email campaign to the seller's Store subscribers.",
        {
            "emailCampaignType": _enum(
                "Campaign type.",
                [
                    "WELCOME",
                    "ITEM_SHOWCASE",
                    "COUPON",
                    "SALE_EVENT",
                    "ORDER_DISCOUNT",
                    "CODELESS_COUPON",
                ],
            ),
            **_EMAIL_CAMPAIGN_PROPS,
        },
        ("emailCampaignType", "audienceCodes", "subject"),
    ),
    _mkt_write(
        "ebay.update_email_campaign",
        "Update an email campaign that has not been sent.",
        {"email_campaign_id": _email_campaign_id_prop(), **_EMAIL_CAMPAIGN_PROPS},
        ("email_campaign_id",),
    ),
    _mkt_write(
        "ebay.delete_email_campaign",
        "Delete an email campaign; ID from ebay.list_email_campaigns.",
        {"email_campaign_id": _email_campaign_id_prop()},
        ("email_campaign_id",),
    ),
    _mkt_write(
        "ebay.get_email_campaign_audiences",
        "List the subscriber audiences available for an email campaign type.",
        {
            "emailCampaignType": _str("Campaign type, e.g. ITEM_SHOWCASE or COUPON."),
            "limit": _limit(200),
            "offset": _offset(),
        },
        ("emailCampaignType",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.get_email_preview",
        "Render the HTML preview of an email campaign.",
        {"email_campaign_id": _email_campaign_id_prop()},
        ("email_campaign_id",),
        destructive=False,
    ),
    _mkt_write(
        "ebay.get_email_report",
        "Read email campaign performance for a date range.",
        {
            "startDate": _str("Report start time in UTC ISO 8601.", format="date-time"),
            "endDate": _str("Report end time in UTC ISO 8601.", format="date-time"),
        },
        ("startDate", "endDate"),
        destructive=False,
    ),
]


# --- Analytics, recommendations, negotiation ---------------------------------

CAPABILITIES += [
    _cap(
        "ebay.get_customer_service_metric",
        "Read the seller's customer service metric rating against peers.",
        SCOPE_ANALYTICS_READ,
        {
            "customer_service_metric_type": _enum(
                "Metric to read.", ["ITEM_NOT_AS_DESCRIBED", "ITEM_NOT_RECEIVED"]
            ),
            "evaluation_type": _enum("Evaluation window.", ["CURRENT", "PROJECTED"]),
            "evaluation_marketplace_id": {
                **_marketplace_prop(),
                "description": "Marketplace the metric is evaluated on.",
            },
        },
        ("customer_service_metric_type", "evaluation_type"),
    ),
    _cap(
        "ebay.list_seller_standards_profiles",
        "List the seller's standards profiles (Top Rated, Above Standard, etc.).",
        SCOPE_ANALYTICS_READ,
    ),
    _cap(
        "ebay.get_seller_standards_profile",
        "Read one seller standards profile for a program and cycle.",
        SCOPE_ANALYTICS_READ,
        {
            "program": _enum(
                "Standards program.",
                ["PROGRAM_DE", "PROGRAM_GLOBAL", "PROGRAM_UK", "PROGRAM_US"],
            ),
            "cycle": _enum("Evaluation cycle.", ["CURRENT", "PROJECTED"]),
        },
        ("program", "cycle"),
    ),
    _cap(
        "ebay.get_traffic_report",
        "Read listing traffic: impressions, page views, and conversion.",
        SCOPE_ANALYTICS_READ,
        {
            "dimension": _enum(
                "Group results by day or by listing.", ["DAY", "LISTING"]
            ),
            "filter": _str(
                "Filter, e.g. marketplace_ids:{EBAY_US},date_range:[20260101..20260131]."
            ),
            "metric": _arr(
                "Metrics, e.g. LISTING_IMPRESSION_TOTAL, CLICK_THROUGH_RATE."
            ),
            "sort": _str("Metric to sort by; prefix with - for descending."),
        },
        ("dimension", "filter", "metric"),
    ),
    _cap(
        "ebay.find_listing_recommendations",
        "Get eBay's ad rate recommendations for the seller's listings.",
        SCOPE_INVENTORY_WRITE,
        {
            "listingIds": _arr("Listing IDs to check. Omit for all active listings."),
            "filter": _str("Filter, e.g. recommendationTypes:{AD}."),
            "limit": _limit(500),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.find_eligible_items",
        "List listings with interested buyers who can receive a seller offer.",
        SCOPE_INVENTORY_READ,
        {"limit": _limit(200), "offset": _offset()},
    ),
    _cap(
        "ebay.send_offer_to_interested_buyers",
        "Send a discount offer to buyers watching a listing.",
        SCOPE_INVENTORY_WRITE,
        {
            "offeredItems": _arr(
                "One entry with listingId and discountPercentage or price.",
                {"type": "object"},
            ),
            "message": _str("Message to the buyers.", maxLength=2000),
            "allowCounterOffer": _bool("Let buyers counter the offer."),
            "offerDuration": _obj(
                "How long the offer lasts, e.g. {value: 2, unit: 'DAY'}."
            ),
        },
        ("offeredItems",),
        destructive=True,
    ),
]


# --- Listing metadata, taxonomy, catalog, charity, translation --------------


def _category_tree_prop() -> dict:
    return _str(
        "Category tree ID, e.g. 0=US, 3=UK, 77=DE. From ebay.get_default_category_tree_id.",
        default="0",
    )


_METADATA_FILTER = _str("Optional filter, e.g. categoryIds:{100,200}. Omit for all.")
_LEAF_CATEGORY = _str("Leaf category ID, from ebay.get_taxonomy_category_suggestions.")
_METADATA_DESCRIPTIONS = {
    "automotive_parts_compatibility_policies": (
        "List how parts compatibility can be listed in each category.",
        True,
    ),
    "category_policies": ("List category-level listing rules.", True),
    "classified_ad_policies": ("List classified ad rules per category.", True),
    "currencies": ("Read the default currency of a marketplace.", False),
    "extended_producer_responsibility_policies": (
        "List extended producer responsibility rules per category.",
        True,
    ),
    "hazardous_materials_labels": (
        "List hazardous materials signal words, statements, and pictograms.",
        False,
    ),
    "item_condition_policies": ("List the item conditions allowed per category.", True),
    "listing_structure_policies": (
        "List whether categories allow multi-variation listings.",
        True,
    ),
    "listing_type_policies": ("List allowed listing formats and durations.", True),
    "motors_listing_policies": ("List eBay Motors listing rules per category.", True),
    "negotiated_price_policies": ("List Best Offer support per category.", True),
    "product_safety_labels": ("List product safety pictograms and statements.", False),
    "regulatory_policies": ("List regulatory requirements per category.", True),
    "return_policies": ("List whether categories require a return policy.", True),
    "shipping_policies": ("List shipping rules per category.", True),
    "site_visibility_policies": (
        "List international site visibility rules per category.",
        True,
    ),
}
_SHIPPING_METADATA_DESCRIPTIONS = {
    "exclude_shipping_locations": "List regions a seller can exclude from shipping.",
    "handling_times": "List the handling times a marketplace supports.",
    "shipping_carriers": "List the shipping carriers a marketplace supports.",
    "shipping_locations": "List the shipping regions and countries a marketplace supports.",
    "shipping_services": "List the shipping services a marketplace supports.",
}
_PAGINATION_INPUT = _obj("Paging: {limit, offset}.")
_SORT_ORDERS = _arr("Sort rules: {propertyName, order}.", {"type": "object"})
_PROPERTY_FILTERS = _arr(
    "Property name and value pairs to narrow results.", {"type": "object"}
)
_LEGACY_ITEM_FIELDGROUPS = _enum(
    "Detail set to return.", ["PRODUCT", "ADDITIONAL_SELLER_DETAILS", "CHARITY_DETAILS"]
)
_ITEM_GROUP_FIELDGROUPS = _enum(
    "Detail set to return.", ["ADDITIONAL_SELLER_DETAILS", "CHARITY_DETAILS"]
)
_SHIP_QTY = _int("Quantity used to estimate shipping cost.", minimum=1)

CAPABILITIES += [
    *[
        _cap(
            f"ebay.get_marketplace_{name}",
            desc,
            SCOPE_PUBLIC,
            {"filter": _METADATA_FILTER} if filterable else None,
        )
        for name, (desc, filterable) in _METADATA_DESCRIPTIONS.items()
    ],
    *[
        _cap(f"ebay.get_{name}", desc, SCOPE_PUBLIC)
        for name, desc in _SHIPPING_METADATA_DESCRIPTIONS.items()
    ],
    _cap(
        "ebay.get_sales_tax_jurisdictions",
        "List the sales tax jurisdictions (states, provinces) of a country.",
        SCOPE_PUBLIC,
        {"country_code": _str("Two-letter country code, e.g. US or CA.")},
        ("country_code",),
    ),
    _cap(
        "ebay.get_compatibilities_by_specification",
        "Find vehicles or devices compatible with a part's specifications.",
        SCOPE_PUBLIC,
        {
            "categoryId": _LEAF_CATEGORY,
            "specifications": _PROPERTY_FILTERS,
            "compatibilityPropertyFilters": _PROPERTY_FILTERS,
            "dataset": _str("Dataset, e.g. Searchable or DisplayableProductDetails."),
            "datasetPropertyName": _arr("Property names to return."),
            "exactMatch": _bool("Require exact specification matches."),
            "paginationInput": _PAGINATION_INPUT,
            "sortOrders": _SORT_ORDERS,
        },
        ("categoryId", "specifications"),
    ),
    _cap(
        "ebay.get_compatibility_property_names",
        "List compatibility property names (Make, Model, Year) for a category.",
        SCOPE_PUBLIC,
        {
            "categoryId": _LEAF_CATEGORY,
            "dataset": _arr("Datasets, e.g. Searchable or DisplayableProductDetails."),
        },
        ("categoryId",),
    ),
    _cap(
        "ebay.get_compatibility_property_values",
        "List the values of one compatibility property for a category.",
        SCOPE_PUBLIC,
        {
            "categoryId": _LEAF_CATEGORY,
            "propertyName": _str(
                "Property name, from ebay.get_compatibility_property_names."
            ),
            "propertyFilters": _PROPERTY_FILTERS,
            "sortOrder": _enum("Sort order.", ["Ascending", "Descending"]),
        },
        ("categoryId", "propertyName"),
    ),
    _cap(
        "ebay.get_multi_compatibility_property_values",
        "List the values of several compatibility properties for a category.",
        SCOPE_PUBLIC,
        {
            "categoryId": _LEAF_CATEGORY,
            "propertyNames": _arr(
                "Property names, from ebay.get_compatibility_property_names."
            ),
            "propertyFilters": _PROPERTY_FILTERS,
        },
        ("categoryId", "propertyNames"),
    ),
    _cap(
        "ebay.get_product_compatibilities",
        "List the vehicles or devices compatible with a catalog product.",
        SCOPE_PUBLIC,
        {
            "productIdentifier": _obj(
                "Product to look up: {epid}, {upc}, {ean}, or {isbn}."
            ),
            "applicationPropertyFilters": _PROPERTY_FILTERS,
            "dataset": _arr("Datasets, e.g. Searchable or DisplayableProductDetails."),
            "datasetPropertyName": _arr("Property names to return."),
            "disabledProductFilter": _obj("Whether to exclude disabled products."),
            "paginationInput": _PAGINATION_INPUT,
            "sortOrders": _SORT_ORDERS,
        },
        ("productIdentifier",),
    ),
    _cap(
        "ebay.get_default_category_tree_id",
        "Read the default category tree ID of a marketplace.",
        SCOPE_PUBLIC,
    ),
    _cap(
        "ebay.get_taxonomy_category_subtree",
        "Read the category subtree under one category.",
        SCOPE_PUBLIC,
        {
            "category_tree_id": _category_tree_prop(),
            "category_id": _str("Category ID at the root of the subtree."),
        },
        ("category_id",),
    ),
    _cap(
        "ebay.get_taxonomy_item_aspects",
        "List the item aspects (specifics) a leaf category supports or requires.",
        SCOPE_PUBLIC,
        {"category_tree_id": _category_tree_prop(), "category_id": _LEAF_CATEGORY},
        ("category_id",),
    ),
    _cap(
        "ebay.get_taxonomy_compatibility_properties",
        "List the compatibility properties of a parts category.",
        SCOPE_PUBLIC,
        {"category_tree_id": _category_tree_prop(), "category_id": _LEAF_CATEGORY},
        ("category_id",),
    ),
    _cap(
        "ebay.get_taxonomy_compatibility_property_values",
        "List values of one compatibility property in a parts category.",
        SCOPE_PUBLIC,
        {
            "category_tree_id": _category_tree_prop(),
            "category_id": _LEAF_CATEGORY,
            "compatibility_property": _str(
                "Property name, from ebay.get_taxonomy_compatibility_properties."
            ),
            "filter": _str("Narrow by other properties, e.g. Year:2018,Make:Honda."),
        },
        ("category_id", "compatibility_property"),
    ),
    _cap(
        "ebay.get_taxonomy_expired_categories",
        "List categories that expired and the categories that replaced them.",
        SCOPE_PUBLIC,
        {"category_tree_id": _category_tree_prop()},
    ),
    _cap(
        "ebay.list_charity_orgs",
        "Search the charities sellers can donate listing proceeds to.",
        SCOPE_PUBLIC,
        {
            "q": _str("Text to match in charity names or missions."),
            "registration_ids": _arr("Charity registration IDs, e.g. EIN numbers."),
            "limit": _limit(100),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_charity_org",
        "Name, mission, logo, and registration of one charity on eBay for Charity.",
        SCOPE_PUBLIC,
        {
            "charity_org_id": {
                "type": "string",
                "description": "Charity org ID, from ebay.list_charity_orgs.",
                "x-enum-from": "ebay.list_charity_orgs",
                "x-enum-value-path": "$.charityOrgs[*].charityOrgId",
                "x-enum-label-path": "$.charityOrgs[*].name",
            }
        },
        ("charity_org_id",),
    ),
    _cap(
        "ebay.translate",
        "Machine-translate listing titles or descriptions between languages.",
        SCOPE_PUBLIC,
        {
            "from": _str("Source language code, e.g. en."),
            "to": _str("Target language code, e.g. de."),
            "text": _arr("Text strings to translate."),
            "translationContext": _enum(
                "Kind of text being translated.",
                ["ITEM_TITLE", "ITEM_DESCRIPTION"],
            ),
        },
        ("from", "to", "text", "translationContext"),
    ),
    _cap(
        "ebay.search_catalog_products",
        "Search the eBay product catalog by keywords, GTIN, or MPN.",
        SCOPE_INVENTORY_WRITE,
        {
            "q": _str("Keywords to match."),
            "gtin": _str("UPC, EAN, or ISBN."),
            "mpn": _str("Manufacturer part number."),
            "category_ids": _arr("One category ID to limit results to."),
            "aspect_filter": _str("Aspect filter, e.g. categoryId:9355,Brand:{Apple}."),
            "fieldgroups": _arr(
                "Response detail, e.g. MATCHING_PRODUCTS, ASPECT_REFINEMENTS."
            ),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_catalog_product",
        "Read one eBay catalog product by ePID.",
        SCOPE_INVENTORY_WRITE,
        {"epid": _str("eBay product ID, from ebay.search_catalog_products.")},
        ("epid",),
    ),
    _cap(
        "ebay.browse_get_item_by_legacy_id",
        "Read a public listing by its legacy item ID.",
        SCOPE_PUBLIC,
        {
            "legacy_item_id": _str("Legacy (numeric) eBay item ID."),
            "legacy_variation_id": _str("Variation ID, for multi-variation listings."),
            "legacy_variation_sku": _str("Seller SKU of the variation."),
            "fieldgroups": _LEGACY_ITEM_FIELDGROUPS,
            "quantity_for_shipping_estimate": _SHIP_QTY,
        },
        ("legacy_item_id",),
    ),
    _cap(
        "ebay.browse_get_items_by_item_group",
        "Read all variations of a public multi-variation listing.",
        SCOPE_PUBLIC,
        {
            "item_group_id": _str(
                "Item group ID, from a browse result's itemGroupHref."
            ),
            "fieldgroups": _ITEM_GROUP_FIELDGROUPS,
            "quantity_for_shipping_estimate": _SHIP_QTY,
        },
        ("item_group_id",),
    ),
    _cap(
        "ebay.browse_check_compatibility",
        "Check whether a public parts listing fits a vehicle.",
        SCOPE_PUBLIC,
        {
            "item_id": _str("Item ID (starts with v1|), from ebay.browse_search."),
            "compatibilityProperties": _arr(
                "Vehicle attributes as {name, value}, e.g. Make, Model, Year.",
                {"type": "object"},
            ),
        },
        ("item_id", "compatibilityProperties"),
    ),
]


# --- Messages, feedback, notifications ---------------------------------------


def _conversation_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Conversation ID, from ebay.list_conversations.",
        "x-enum-from": "ebay.list_conversations",
        "x-enum-value-path": "$.conversations[*].conversationId",
        "x-enum-label-path": "$.conversations[*].conversationTitle",
    }


def _subscription_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Subscription ID, from ebay.list_notification_subscriptions.",
        "x-enum-from": "ebay.list_notification_subscriptions",
        "x-enum-value-path": "$.subscriptions[*].subscriptionId",
        "x-enum-label-path": "$.subscriptions[*].topicId",
    }


_CONVERSATION_TYPE = _enum(
    "FROM_MEMBERS for buyer messages, FROM_EBAY for eBay notices.",
    ["FROM_EBAY", "FROM_MEMBERS"],
)
_SUB_PAYLOAD = _obj(
    "Payload format: {format: 'JSON', schemaVersion: '1.0', deliveryProtocol: 'HTTPS'}."
)
_DESTINATION_ID = _str("Notification destination ID set up for the eBay app.")

CAPABILITIES += [
    _cap(
        "ebay.list_conversations",
        "List the seller's eBay message conversations.",
        SCOPE_MESSAGE,
        {
            "conversation_type": _CONVERSATION_TYPE,
            "conversation_status": _enum(
                "Only conversations in this status.",
                ["ACTIVE", "ARCHIVE", "DELETE", "READ", "UNREAD"],
            ),
            "other_party_username": _str("Only conversations with this eBay user."),
            "reference_id": _str("Only conversations about this listing ID."),
            "reference_type": _enum("Kind of reference.", ["LISTING"]),
            "start_time": _str(
                "Messages sent after this UTC time.", format="date-time"
            ),
            "end_time": _str("Messages sent before this UTC time.", format="date-time"),
            "limit": _limit(50),
            "offset": _offset(),
        },
        ("conversation_type",),
    ),
    _cap(
        "ebay.get_conversation",
        "Read the messages in one conversation.",
        SCOPE_MESSAGE,
        {
            "conversation_id": _conversation_id_prop(),
            "conversation_type": _CONVERSATION_TYPE,
            "limit": _limit(50),
            "offset": _offset(),
        },
        ("conversation_id", "conversation_type"),
    ),
    _cap(
        "ebay.send_message",
        "Send a message to a buyer or another eBay member.",
        SCOPE_MESSAGE,
        {
            "messageText": _str("Message text.", maxLength=2000),
            "conversationId": _str(
                "Existing conversation ID, from ebay.list_conversations."
            ),
            "otherPartyUsername": _str(
                "Recipient username, to start a new conversation."
            ),
            "reference": _obj(
                "Listing the message is about: {referenceId, referenceType}."
            ),
            "messageMedia": _arr(
                "Up to 5 attachments: {mediaName, mediaType, mediaUrl}.",
                {"type": "object"},
            ),
            "emailCopyToSender": _bool("Email a copy to the seller."),
        },
        ("messageText",),
        destructive=True,
    ),
    _cap(
        "ebay.update_conversation",
        "Mark a conversation read or unread, or archive or delete it.",
        SCOPE_MESSAGE,
        {
            "conversationId": _str("Conversation ID, from ebay.list_conversations."),
            "conversationType": _CONVERSATION_TYPE,
            "conversationStatus": _enum(
                "New status.", ["ACTIVE", "ARCHIVE", "DELETE", "READ", "UNREAD"]
            ),
            "read": _bool("Mark as read (true) or unread (false)."),
        },
        ("conversationId", "conversationType"),
        destructive=True,
    ),
    _cap(
        "ebay.bulk_update_conversations",
        "Change the status of up to 10 conversations.",
        SCOPE_MESSAGE,
        {
            "conversations": _requests(
                "Entries with conversationId, conversationType, conversationStatus."
            )
        },
        ("conversations",),
        destructive=True,
    ),
    _cap(
        "ebay.get_items_awaiting_feedback",
        "List order line items the seller has not left feedback for yet.",
        SCOPE_FEEDBACK,
        {
            "filter": _str("Filter, e.g. role:SELLER."),
            "sort": _str("Sort order, e.g. RELEVANCE or -TRANSACTION_DATE."),
            "limit": _limit(200),
            "offset": _offset(),
        },
    ),
    _cap(
        "ebay.get_feedback",
        "List feedback received or sent by an eBay user.",
        SCOPE_FEEDBACK_READ,
        {
            "user_id": _str("eBay username whose feedback to read, from ebay.get_me."),
            "feedback_type": _enum(
                "Received or sent feedback.", ["FEEDBACK_RECEIVED", "FEEDBACK_SENT"]
            ),
            "feedback_id": _str("Return only this feedback entry."),
            "listing_id": _str("Only feedback for this listing ID."),
            "order_line_item_id": _str("Only feedback for this order line item."),
            "transaction_id": _str("Only feedback for this transaction ID."),
            "filter": _str("Filter, e.g. commentType:{NEGATIVE},period:{12}."),
            "sort": _str("Sort order, e.g. -TIME."),
            "limit": _limit(200),
            "offset": _offset(),
        },
        ("user_id", "feedback_type"),
    ),
    _cap(
        "ebay.get_feedback_rating_summary",
        "Read a user's feedback score and detailed seller ratings.",
        SCOPE_FEEDBACK_READ,
        {
            "user_id": _str("eBay username, from ebay.get_me."),
            "filter": _str("Rating filter, e.g. ratingType:{OVERALL_EXPERIENCE}."),
        },
        ("user_id", "filter"),
    ),
    _cap(
        "ebay.leave_feedback",
        "Leave feedback for a buyer on an order line item.",
        SCOPE_FEEDBACK,
        {
            "listingId": _str("Listing ID of the transaction."),
            "orderLineItemId": _str(
                "Order line item ID, from ebay.get_items_awaiting_feedback."
            ),
            "transactionId": _str(
                "Transaction ID, from ebay.get_items_awaiting_feedback."
            ),
            "commentType": _enum(
                "Overall rating.", ["POSITIVE", "NEUTRAL", "NEGATIVE"]
            ),
            "commentText": _str("Feedback comment.", maxLength=500),
            "images": _arr("Up to 5 images: {url}.", {"type": "object"}),
            "sellerRatings": _arr(
                "Detailed ratings, for buyer-to-seller feedback.", {"type": "object"}
            ),
        },
        ("listingId", "commentType"),
        destructive=True,
    ),
    _cap(
        "ebay.respond_to_feedback",
        "Reply to feedback the seller received.",
        SCOPE_FEEDBACK,
        {
            "feedbackId": _str("Feedback ID, from ebay.get_feedback."),
            "recipientUserId": _str("Username of the user who left the feedback."),
            "responseText": _str("Reply text.", maxLength=500),
            "responseType": _enum("Kind of reply.", ["REPLY", "FOLLOW_UP"]),
        },
        ("feedbackId", "recipientUserId", "responseText", "responseType"),
        destructive=True,
    ),
    _cap(
        "ebay.list_notification_subscriptions",
        "List the user's eBay notification subscriptions.",
        SCOPE_NOTIFICATION_READ,
        {
            "limit": _limit(100),
            "continuation_token": _str(
                "Page token, from the previous response's next."
            ),
        },
    ),
    _cap(
        "ebay.get_notification_subscription",
        "Topic, destination, status, and filter of one notification subscription.",
        SCOPE_NOTIFICATION_READ,
        {"subscription_id": _subscription_id_prop()},
        ("subscription_id",),
    ),
    _cap(
        "ebay.create_notification_subscription",
        "Subscribe a destination to a notification topic.",
        SCOPE_NOTIFICATION,
        {
            "topicId": _str(
                "Topic ID, e.g. MARKETPLACE_ACCOUNT_DELETION or ITEM_SOLD."
            ),
            "destinationId": _DESTINATION_ID,
            "payload": _SUB_PAYLOAD,
            "status": _enum("Initial status.", ["ENABLED", "DISABLED"]),
        },
        ("topicId", "destinationId", "payload"),
        destructive=True,
    ),
    _cap(
        "ebay.update_notification_subscription",
        "Change the destination, payload, or status of a subscription.",
        SCOPE_NOTIFICATION,
        {
            "subscription_id": _subscription_id_prop(),
            "destinationId": _DESTINATION_ID,
            "payload": _SUB_PAYLOAD,
            "status": _enum("New status.", ["ENABLED", "DISABLED"]),
        },
        ("subscription_id", "destinationId", "payload", "status"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_notification_subscription",
        "Delete a notification subscription. eBay stops sending its events.",
        SCOPE_NOTIFICATION,
        {"subscription_id": _subscription_id_prop()},
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "ebay.enable_notification_subscription",
        "Resume event delivery for a subscription paused by ebay.disable_notification_subscription.",
        SCOPE_NOTIFICATION,
        {"subscription_id": _subscription_id_prop()},
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "ebay.disable_notification_subscription",
        "Pause event delivery for a subscription without deleting it.",
        SCOPE_NOTIFICATION,
        {"subscription_id": _subscription_id_prop()},
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "ebay.test_notification_subscription",
        "Send a test notification to a subscription's destination.",
        SCOPE_NOTIFICATION,
        {"subscription_id": _subscription_id_prop()},
        ("subscription_id",),
        destructive=True,
    ),
    _cap(
        "ebay.create_notification_subscription_filter",
        "Attach a JSON Schema filter to a subscription.",
        SCOPE_NOTIFICATION,
        {
            "subscription_id": _subscription_id_prop(),
            "filterSchema": _obj("JSON Schema that notification payloads must match."),
        },
        ("subscription_id", "filterSchema"),
        destructive=True,
    ),
    _cap(
        "ebay.get_notification_subscription_filter",
        "Read the filter attached to a subscription.",
        SCOPE_NOTIFICATION_READ,
        {
            "subscription_id": _subscription_id_prop(),
            "filter_id": _str("Filter ID, from ebay.get_notification_subscription."),
        },
        ("subscription_id", "filter_id"),
    ),
    _cap(
        "ebay.delete_notification_subscription_filter",
        "Remove the filter from a subscription.",
        SCOPE_NOTIFICATION,
        {
            "subscription_id": _subscription_id_prop(),
            "filter_id": _str("Filter ID, from ebay.get_notification_subscription."),
        },
        ("subscription_id", "filter_id"),
        destructive=True,
    ),
]


# --- Stores, media, feed tasks -----------------------------------------------

_STORE_CATEGORY_ID = _str("Store category ID, from ebay.get_store_categories.")
_LISTING_DESTINATION = _str(
    "Store category ID that receives listings from removed categories."
)
_TASK_LIST_PROPS = {
    "date_range": _str(
        "Task creation range, e.g. 2026-01-01T00:00:00Z..2026-01-31T00:00:00Z."
    ),
    "look_back_days": _int(
        "Days back to search for tasks, 1 to 90.", minimum=1, maximum=90
    ),
    "limit": _limit(500),
    "offset": _offset(),
}


def _feed_task_id(source: str) -> dict:
    return _str(f"Task ID, from {source} or the create call's resourceId.")


CAPABILITIES += [
    _cap("ebay.get_store", "Read the seller's eBay Store details.", SCOPE_STORES),
    _cap(
        "ebay.get_store_categories",
        "Read the eBay Store category tree.",
        SCOPE_STORES,
    ),
    _cap(
        "ebay.add_store_category",
        "Add an eBay Store category. Runs as a store task.",
        SCOPE_STORES,
        {
            "categoryName": _str("New category name.", maxLength=35),
            "destinationParentCategoryId": _str(
                "Parent category ID, from ebay.get_store_categories. Omit for top level."
            ),
            "listingDestinationCategoryId": _LISTING_DESTINATION,
        },
        ("categoryName",),
        destructive=True,
    ),
    _cap(
        "ebay.rename_store_category",
        "Change the display name of a store category; ID from ebay.get_store_categories.",
        SCOPE_STORES,
        {
            "category_id": _STORE_CATEGORY_ID,
            "categoryName": _str("New category name.", maxLength=35),
        },
        ("category_id", "categoryName"),
        destructive=True,
    ),
    _cap(
        "ebay.delete_store_category",
        "Delete an eBay Store category and move its listings.",
        SCOPE_STORES,
        {
            "category_id": _STORE_CATEGORY_ID,
            "listingDestinationCategoryId": _LISTING_DESTINATION,
        },
        ("category_id",),
        destructive=True,
    ),
    _cap(
        "ebay.move_store_category",
        "Move an eBay Store category under a new parent.",
        SCOPE_STORES,
        {
            "categoryId": _STORE_CATEGORY_ID,
            "destinationParentCategoryId": _str(
                "New parent category ID, from ebay.get_store_categories."
            ),
            "listingDestinationCategoryId": _LISTING_DESTINATION,
        },
        ("categoryId",),
        destructive=True,
    ),
    _cap(
        "ebay.list_store_tasks",
        "List recent eBay Store category tasks and their status.",
        SCOPE_STORES,
    ),
    _cap(
        "ebay.get_store_task",
        "Read one eBay Store category task.",
        SCOPE_STORES,
        {"task_id": _feed_task_id("ebay.list_store_tasks")},
        ("task_id",),
    ),
    _cap(
        "ebay.create_image_from_url",
        "Upload a self-hosted image to eBay Picture Services from its URL.",
        SCOPE_INVENTORY_WRITE,
        {"imageUrl": _str("HTTPS URL of the image to copy.", format="uri")},
        ("imageUrl",),
        destructive=True,
    ),
    _cap(
        "ebay.get_image",
        "Read the eBay-hosted URL and expiry of an uploaded image.",
        SCOPE_INVENTORY_WRITE,
        {"image_id": _str("Image ID, from ebay.create_image_from_url resourceId.")},
        ("image_id",),
    ),
    _cap(
        "ebay.get_video",
        "Read the status and playback details of an uploaded video.",
        SCOPE_INVENTORY_WRITE,
        {"video_id": _str("Video ID of a video uploaded to the seller account.")},
        ("video_id",),
    ),
    _cap(
        "ebay.create_document_from_url",
        "Upload a regulatory document (manual, safety sheet) from its URL.",
        SCOPE_INVENTORY_WRITE,
        {
            "documentType": _str(
                "Document type, e.g. USER_GUIDE_OR_MANUAL or SAFETY_DATA_SHEET."
            ),
            "documentUrl": _str(
                "HTTPS URL of a PDF, PNG, or JPG document.", format="uri"
            ),
            "languages": _arr("Document languages, e.g. ENGLISH or GERMAN."),
        },
        ("documentType", "documentUrl", "languages"),
        destructive=True,
    ),
    _cap(
        "ebay.get_document",
        "Read the status of an uploaded regulatory document.",
        SCOPE_INVENTORY_WRITE,
        {"document_id": _str("Document ID, from ebay.create_document_from_url.")},
        ("document_id",),
    ),
    _cap(
        "ebay.list_order_tasks",
        "List order report tasks (LMS_ORDER_REPORT).",
        SCOPE_FULFILLMENT_WRITE,
        {
            "feed_type": _enum("Feed type.", ["LMS_ORDER_REPORT"]),
            "schedule_id": _str("Only tasks created by this feed schedule."),
            **_TASK_LIST_PROPS,
        },
    ),
    _cap(
        "ebay.create_order_task",
        "Request an order report file. The task ID is returned as resourceId.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "feedType": _enum(
                "Feed type.", ["LMS_ORDER_REPORT"], default="LMS_ORDER_REPORT"
            ),
            "schemaVersion": _str("Report schema version.", default="1.0"),
            "filterCriteria": _obj(
                "Filter: {creationDateRange: {from, to}, orderStatus}. Max 10 days."
            ),
        },
        ("filterCriteria",),
        destructive=True,
    ),
    _cap(
        "ebay.get_order_task",
        "Read the status of an order report task.",
        SCOPE_FULFILLMENT_WRITE,
        {"task_id": _feed_task_id("ebay.list_order_tasks")},
        ("task_id",),
    ),
    _cap(
        "ebay.list_inventory_tasks",
        "List active inventory report tasks.",
        SCOPE_INVENTORY_WRITE,
        {
            "feed_type": _enum("Feed type.", ["LMS_ACTIVE_INVENTORY_REPORT"]),
            "schedule_id": _str("Only tasks created by this feed schedule."),
            **_TASK_LIST_PROPS,
        },
    ),
    _cap(
        "ebay.create_inventory_task",
        "Request an active inventory report file. Returns the task as resourceId.",
        SCOPE_INVENTORY_WRITE,
        {
            "feedType": _enum(
                "Feed type.",
                ["LMS_ACTIVE_INVENTORY_REPORT"],
                default="LMS_ACTIVE_INVENTORY_REPORT",
            ),
            "schemaVersion": _str("Report schema version.", default="1.0"),
            "filterCriteria": _obj(
                "Filter: {listingFormat: 'FIXED_PRICE' or 'AUCTION'}."
            ),
        },
        destructive=True,
    ),
    _cap(
        "ebay.get_inventory_task",
        "Read the status of an inventory report task.",
        SCOPE_INVENTORY_WRITE,
        {"task_id": _feed_task_id("ebay.list_inventory_tasks")},
        ("task_id",),
    ),
    _cap(
        "ebay.list_customer_service_metric_tasks",
        "List customer service metric report tasks.",
        SCOPE_ANALYTICS_READ,
        {
            "feed_type": _enum("Feed type.", ["CUSTOMER_SERVICE_METRICS_REPORT"]),
            **_TASK_LIST_PROPS,
        },
    ),
    _cap(
        "ebay.create_customer_service_metric_task",
        "Request a customer service metric report. Returns the task as resourceId.",
        SCOPE_ANALYTICS_READ,
        {
            "feedType": _enum(
                "Feed type.",
                ["CUSTOMER_SERVICE_METRICS_REPORT"],
                default="CUSTOMER_SERVICE_METRICS_REPORT",
            ),
            "schemaVersion": _str("Report schema version.", default="1.0"),
            "filterCriteria": _obj(
                "Filter: {customerServiceMetricType, evaluationMarketplaceId, ...}."
            ),
        },
        ("filterCriteria",),
        destructive=True,
    ),
    _cap(
        "ebay.get_customer_service_metric_task",
        "Read the status of a customer service metric report task.",
        SCOPE_ANALYTICS_READ,
        {"task_id": _feed_task_id("ebay.list_customer_service_metric_tasks")},
        ("task_id",),
    ),
]


# --- Account v2 --------------------------------------------------------------


def _rate_table_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Rate table ID, from ebay.get_rate_tables.",
        "x-enum-from": "ebay.get_rate_tables",
        "x-enum-value-path": "$.rateTables[*].rateTableId",
        "x-enum-label-path": "$.rateTables[*].name",
    }


_COMBINED_DURATION = _str(
    "Window to combine unpaid orders, a CombinedPaymentPeriodEnum value like DAYS_7."
)
_CALC_RULE_PROPS = {
    "calculatedHandlingRule": _obj(
        "Handling fee rule: {combinedShippingRuleType, orderHandlingAmount, ...}."
    ),
    "calculatedShippingRule": _obj(
        "Calculated shipping rule: {combinedShippingRuleType, combinedShippingRules}."
    ),
    "combinedDuration": _COMBINED_DURATION,
}
_FLAT_RULE_PROPS = {
    "flatShippingRule": _obj(
        "Flat rule: {combinedShippingRuleType, combinedShippingRules: [...]}."
    ),
    "combinedDuration": _COMBINED_DURATION,
}
_PROMO_RULE_PROPS = {
    "promotionalShippingRule": _obj(
        "Promo rule: {combinedShippingRuleType, itemCount or orderAmount, shippingCost}."
    ),
    "combinedDuration": _COMBINED_DURATION,
}
_USER_PREFERENCE_PROPS = {
    "combinedPaymentPreferences": _obj(
        "Combined payment settings, as in get_user_preferences."
    ),
    "dispatchCutoffTimePreference": _obj(
        "Same-day shipping cutoff, e.g. {cutoffTime: '14:00'}."
    ),
    "emailShipmentTrackingNumberPreference": _bool("Email buyers the tracking number."),
    "endOfAuctionEmailPreferences": _obj("Custom email sent to auction winners."),
    "globalShippingProgramListingPreference": _bool(
        "New listings use the Global Shipping Program."
    ),
    "itemsAwaitingPaymentPreferences": _obj("Automatic handling of unpaid items."),
    "offerGlobalShippingProgramPreference": _bool(
        "Opt in to the Global Shipping Program."
    ),
    "outOfStockControlPreference": _bool("Keep sold-out fixed price listings alive."),
    "overrideGspServiceWithIntlServicePreference": _bool(
        "Use the listing's international service over the Global Shipping Program."
    ),
    "pickupDropoffSellerPreference": _bool("Opt in to Click and Collect."),
    "purchaseReminderEmailPreferences": _bool(
        "Send purchase reminder emails for unpaid items."
    ),
    "requiredShipPhoneNumberPreference": _bool(
        "Require a buyer phone number at checkout."
    ),
    "sellerProfilePreferences": _obj(
        "Business policies opt-in, e.g. {sellerProfileOptedIn: true}."
    ),
    "shippingCarrierRatePreferences": _obj("Carrier rate types offered to the seller."),
}

CAPABILITIES += [
    _cap(
        "ebay.get_rate_table",
        "Read one shipping rate table with its rates.",
        SCOPE_ACCOUNT_READ,
        {"rate_table_id": _rate_table_id_prop()},
        ("rate_table_id",),
    ),
    _cap(
        "ebay.update_rate_table_shipping_cost",
        "Change shipping and additional costs of rates in a rate table.",
        SCOPE_ACCOUNT_WRITE,
        {
            "rate_table_id": _rate_table_id_prop(),
            "rates": _requests(
                "Rates to change: {rateId, shippingCost, additionalCost}, from get_rate_table."
            ),
        },
        ("rate_table_id", "rates"),
        destructive=True,
    ),
    _cap(
        "ebay.get_payout_settings",
        "Read the split-payout instruments and percentages (mainland China sellers).",
        SCOPE_FINANCES,
    ),
    _cap(
        "ebay.update_payout_percentage",
        "Change how payouts split between instruments (mainland China sellers).",
        SCOPE_FINANCES,
        {
            "payoutInstruments": _requests(
                "Splits: {instrumentId, payoutPercentage}, from ebay.get_payout_settings."
            )
        },
        ("payoutInstruments",),
        destructive=True,
    ),
    _cap(
        "ebay.get_combined_shipping_rules",
        "List the seller's combined shipping rules (calculated, flat, promotional).",
        SCOPE_ACCOUNT_READ,
    ),
    _cap(
        "ebay.create_calculated_shipping_rules",
        "Create combined shipping rules for calculated shipping listings.",
        SCOPE_ACCOUNT_WRITE,
        _CALC_RULE_PROPS,
        destructive=True,
    ),
    _cap(
        "ebay.update_calculated_shipping_rules",
        "Update combined shipping rules for calculated shipping listings.",
        SCOPE_ACCOUNT_WRITE,
        _CALC_RULE_PROPS,
        destructive=True,
    ),
    _cap(
        "ebay.create_flat_shipping_rules",
        "Create flat-rate combined shipping rules.",
        SCOPE_ACCOUNT_WRITE,
        _FLAT_RULE_PROPS,
        ("flatShippingRule",),
        destructive=True,
    ),
    _cap(
        "ebay.update_flat_shipping_rules",
        "Update flat-rate combined shipping rules.",
        SCOPE_ACCOUNT_WRITE,
        _FLAT_RULE_PROPS,
        ("flatShippingRule",),
        destructive=True,
    ),
    _cap(
        "ebay.create_promotional_shipping_rule",
        "Create a promotional shipping discount rule for combined orders.",
        SCOPE_ACCOUNT_WRITE,
        _PROMO_RULE_PROPS,
        ("promotionalShippingRule",),
        destructive=True,
    ),
    _cap(
        "ebay.update_promotional_shipping_rule",
        "Update the promotional shipping discount rule for combined orders.",
        SCOPE_ACCOUNT_WRITE,
        _PROMO_RULE_PROPS,
        ("promotionalShippingRule",),
        destructive=True,
    ),
    _cap(
        "ebay.update_combined_payments",
        "Set how long unpaid orders can be combined into one payment.",
        SCOPE_ACCOUNT_WRITE,
        {"combinedDuration": _COMBINED_DURATION},
        ("combinedDuration",),
        destructive=True,
    ),
    _cap(
        "ebay.get_user_preferences",
        "Read the seller's selling preferences for a marketplace.",
        SCOPE_ACCOUNT_READ,
        {
            "fieldgroups": _str(
                "Comma-separated groups, e.g. COMBINED_PAYMENT,SELLER_PROFILE. Omit for all."
            )
        },
    ),
    _cap(
        "ebay.set_user_preferences",
        "Change one or more of the seller's selling preferences.",
        SCOPE_ACCOUNT_WRITE,
        _USER_PREFERENCE_PROPS,
        destructive=True,
    ),
]


# --- Feed tasks and schedules ------------------------------------------------


def _schedule_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Feed schedule ID, from ebay.list_feed_schedules.",
        "x-enum-from": "ebay.list_feed_schedules",
        "x-enum-value-path": "$.schedules[*].scheduleId",
        "x-enum-label-path": "$.schedules[*].scheduleName",
    }


def _schedule_template_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Schedule template ID, from ebay.list_feed_schedule_templates.",
        "x-enum-from": "ebay.list_feed_schedule_templates",
        "x-enum-value-path": "$.scheduleTemplates[*].scheduleTemplateId",
        "x-enum-label-path": "$.scheduleTemplates[*].name",
    }


_SCHEDULE_FEED_TYPE = _enum(
    "Feed type. eBay offers schedules for order reports only.",
    ["LMS_ORDER_REPORT"],
    default="LMS_ORDER_REPORT",
)
_SCHEDULE_PROPS = {
    "scheduleName": _str("Name for the schedule."),
    "scheduleStartDate": _str("UTC start, e.g. 2026-01-01T00Z. Omit to start now."),
    "scheduleEndDate": _str("UTC end, e.g. 2026-12-31T00Z. Omit to run until stopped."),
    "preferredTriggerHour": _str(
        "Two-digit UTC hour to run, e.g. 08Z, if the template allows."
    ),
    "preferredTriggerDayOfWeek": _str(
        "Weekday to run, e.g. MONDAY, for weekly templates."
    ),
    "preferredTriggerDayOfMonth": _int(
        "Day of month to run, 1 to 31, for monthly templates."
    ),
    "schemaVersion": _str("Report schema version.", default="1.0"),
}

CAPABILITIES += [
    _cap(
        "ebay.list_feed_tasks",
        "List feed tasks of any type, including those created by schedules.",
        SCOPE_INVENTORY_WRITE,
        {
            "feed_type": _str(
                "Feed type, e.g. LMS_ADD_FIXED_PRICE_ITEM. Not with schedule_id."
            ),
            "schedule_id": _schedule_id_prop(),
            **_TASK_LIST_PROPS,
        },
    ),
    _cap(
        "ebay.get_feed_task",
        "Read the status and summary of a feed task.",
        SCOPE_INVENTORY_WRITE,
        {"task_id": _feed_task_id("ebay.list_feed_tasks")},
        ("task_id",),
    ),
    _cap(
        "ebay.list_feed_schedule_templates",
        "List the templates available for scheduled order reports.",
        SCOPE_FULFILLMENT_WRITE,
        {"feed_type": _SCHEDULE_FEED_TYPE, "limit": _limit(500), "offset": _offset()},
    ),
    _cap(
        "ebay.get_feed_schedule_template",
        "Read a schedule template's frequency and supported settings.",
        SCOPE_FULFILLMENT_WRITE,
        {"schedule_template_id": _schedule_template_id_prop()},
        ("schedule_template_id",),
    ),
    _cap(
        "ebay.list_feed_schedules",
        "List the seller's scheduled report feeds.",
        SCOPE_FULFILLMENT_WRITE,
        {"feed_type": _SCHEDULE_FEED_TYPE, "limit": _limit(500), "offset": _offset()},
    ),
    _cap(
        "ebay.get_feed_schedule",
        "Read one scheduled report feed.",
        SCOPE_FULFILLMENT_WRITE,
        {"schedule_id": _schedule_id_prop()},
        ("schedule_id",),
    ),
    _cap(
        "ebay.create_feed_schedule",
        "Schedule a recurring order report. The schedule ID is returned as resourceId.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "feedType": _SCHEDULE_FEED_TYPE,
            "scheduleTemplateId": _schedule_template_id_prop(),
            **_SCHEDULE_PROPS,
        },
        ("scheduleTemplateId",),
        destructive=True,
    ),
    _cap(
        "ebay.update_feed_schedule",
        "Change the name, timing, or end date of a report schedule.",
        SCOPE_FULFILLMENT_WRITE,
        {"schedule_id": _schedule_id_prop(), **_SCHEDULE_PROPS},
        ("schedule_id",),
        destructive=True,
    ),
    _cap(
        "ebay.delete_feed_schedule",
        "Delete a report schedule so eBay stops creating its reports.",
        SCOPE_FULFILLMENT_WRITE,
        {"schedule_id": _schedule_id_prop()},
        ("schedule_id",),
        destructive=True,
    ),
]


# --- Post-Order: cancellations, returns, inquiries, cases --------------------


def _cancel_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Cancellation ID, from ebay.search_cancellations.",
        "x-enum-from": "ebay.search_cancellations",
        "x-enum-value-path": "$.cancellations[*].cancelId",
        "x-enum-label-path": "$.cancellations[*].legacyOrderId",
    }


def _return_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Return ID, from ebay.search_returns.",
        "x-enum-from": "ebay.search_returns",
        "x-enum-value-path": "$.members[*].returnId",
        "x-enum-label-path": "$.members[*].orderId",
    }


def _inquiry_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Inquiry ID, from ebay.search_inquiries.",
        "x-enum-from": "ebay.search_inquiries",
        "x-enum-value-path": "$.members[*].inquiryId",
        "x-enum-label-path": "$.members[*].itemId",
    }


def _case_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Case ID, from ebay.search_cases.",
        "x-enum-from": "ebay.search_cases",
        "x-enum-value-path": "$.members[*].caseId",
        "x-enum-label-path": "$.members[*].itemId",
    }


_PO_TEXT = _obj("Note for the other party: {content: 'text'}.")
_PO_LINE_ITEM_PROPS = {
    "item_id": _str("Listing ID. Use with transaction_id to pick one line item."),
    "transaction_id": _str("Line item transaction ID. Needs item_id."),
    "offset": _offset(),
}
_PO_RANGE = _str("ISO 8601 timestamp, e.g. 2026-01-01T00:00:00.000Z.")
_PO_SORT_DIRECTION = _enum("Sort order by creation date.", ["Ascending", "Descending"])
_PO_CARRIER = _str("Shipping carrier name, e.g. USPS or UPS.")
_PO_FIELDGROUPS = _str("Detail level of the response, e.g. FULL or SUMMARY.")

CAPABILITIES += [
    _cap(
        "ebay.check_cancellation_eligibility",
        "Check whether an order can still be cancelled.",
        SCOPE_FULFILLMENT_WRITE,
        {"legacyOrderId": _str("Order ID, from ebay.list_orders legacyOrderId.")},
        ("legacyOrderId",),
    ),
    _cap(
        "ebay.create_cancellation",
        "Cancel an order, or request cancellation. EU/UK sellers need digital signatures.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "legacyOrderId": _str("Order ID, from ebay.list_orders legacyOrderId."),
            "cancelReason": _str(
                "Reason, e.g. OUT_OF_STOCK_OR_CANNOT_FULFILL or BUYER_ASKED_CANCEL."
            ),
            "buyerPaid": _bool("True when the buyer already paid for the order."),
            "buyerPaidDate": _obj("Payment time: {value: '2026-01-01T00:00:00.000Z'}."),
        },
        ("legacyOrderId",),
        destructive=True,
    ),
    _cap(
        "ebay.search_cancellations",
        "Search order cancellation requests.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "cancel_id": _str(
                "One cancellation ID. Other filters are ignored when set."
            ),
            "legacy_order_id": _str("Only cancellations for this order ID."),
            "creation_date_range_from": _PO_RANGE,
            "creation_date_range_to": _PO_RANGE,
            "role": _enum("Who opened the request.", ["BUYER", "SELLER"]),
            "sort": _str("CANCEL_ID or CANCEL_REQUEST_DATE, prefix - for descending."),
            "limit": _limit(500),
            **_PO_LINE_ITEM_PROPS,
        },
    ),
    _cap(
        "ebay.get_cancellation",
        "Status, reason, and refund detail of one order cancellation request.",
        SCOPE_FULFILLMENT_WRITE,
        {"cancel_id": _cancel_id_prop(), "fieldgroups": _PO_FIELDGROUPS},
        ("cancel_id",),
    ),
    _cap(
        "ebay.approve_cancellation",
        "Approve a buyer's cancellation request. EU/UK sellers need digital signatures.",
        SCOPE_FULFILLMENT_WRITE,
        {"cancel_id": _cancel_id_prop()},
        ("cancel_id",),
        destructive=True,
    ),
    _cap(
        "ebay.reject_cancellation",
        "Reject a buyer's cancellation request because the order shipped.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "cancel_id": _cancel_id_prop(),
            "shipmentDate": _obj("Ship time: {value: '2026-01-01T00:00:00.000Z'}."),
            "trackingNumber": _str("Tracking number of the shipped package."),
        },
        ("cancel_id",),
        destructive=True,
    ),
    _cap(
        "ebay.search_cases",
        "Search eBay Money Back Guarantee cases.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "order_id": _str("Only cases for this order ID."),
            "return_id": _str("Only cases escalated from this return ID."),
            "case_status_filter": _str(
                "Case state, a CaseStatusFilter value like OPEN or CLOSED."
            ),
            "case_creation_date_range_from": _PO_RANGE,
            "case_creation_date_range_to": _PO_RANGE,
            "sort": _PO_SORT_DIRECTION,
            "limit": _limit(200),
            **_PO_LINE_ITEM_PROPS,
        },
    ),
    _cap(
        "ebay.get_case",
        "Read one case with its history.",
        SCOPE_FULFILLMENT_WRITE,
        {"case_id": _case_id_prop()},
        ("case_id",),
    ),
    _cap(
        "ebay.appeal_case",
        "Appeal eBay's decision on a closed case.",
        SCOPE_FULFILLMENT_WRITE,
        {"case_id": _case_id_prop(), "comments": _PO_TEXT},
        ("case_id",),
        destructive=True,
    ),
    _cap(
        "ebay.search_inquiries",
        "Search item not received inquiries.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "order_id": _str("Only inquiries for this order ID."),
            "inquiry_status": _str(
                "Inquiry state, an InquiryStatusFilter value like OPEN."
            ),
            "inquiry_creation_date_range_from": _PO_RANGE,
            "inquiry_creation_date_range_to": _PO_RANGE,
            "sort": _PO_SORT_DIRECTION,
            "limit": _limit(200),
            **_PO_LINE_ITEM_PROPS,
        },
    ),
    _cap(
        "ebay.get_inquiry",
        "Read one item not received inquiry with its history.",
        SCOPE_FULFILLMENT_WRITE,
        {"inquiry_id": _inquiry_id_prop()},
        ("inquiry_id",),
    ),
    _cap(
        "ebay.escalate_inquiry",
        "Escalate an item not received inquiry into a case.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "inquiry_id": _inquiry_id_prop(),
            "comments": _PO_TEXT,
            "escalateInquiryReason": _str(
                "Reason, e.g. TROUBLE_COMMUNICATION_WITH_BUYER."
            ),
        },
        ("inquiry_id", "comments", "escalateInquiryReason"),
        destructive=True,
    ),
    _cap(
        "ebay.issue_inquiry_refund",
        "Refund the buyer in full for an inquiry. EU/UK sellers need digital signatures.",
        SCOPE_FULFILLMENT_WRITE,
        {"inquiry_id": _inquiry_id_prop(), "comments": _PO_TEXT},
        ("inquiry_id",),
        destructive=True,
    ),
    _cap(
        "ebay.provide_inquiry_shipment_info",
        "Answer an inquiry with shipment and tracking details.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "inquiry_id": _inquiry_id_prop(),
            "proofOfShipmentUploaded": _bool(
                "True when tracking is already on the order."
            ),
            "sellerComments": _PO_TEXT,
            "shippedWithTracking": _bool("True when the carrier provides tracking."),
            "shippingCarrierName": _PO_CARRIER,
            "shippingDate": _obj("Ship time: {value: '2026-01-01T00:00:00.000Z'}."),
            "trackingNumber": _str("Carrier tracking number."),
        },
        ("inquiry_id",),
        destructive=True,
    ),
    _cap(
        "ebay.send_inquiry_message",
        "Send a message to the buyer on an inquiry.",
        SCOPE_FULFILLMENT_WRITE,
        {"inquiry_id": _inquiry_id_prop(), "message": _PO_TEXT},
        ("inquiry_id", "message"),
        destructive=True,
    ),
    _cap(
        "ebay.create_return",
        "Open a return request as the buyer of an order line item.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "returnRequest": _obj(
                "Return: {itemId, transactionId, reason, returnQuantity, comments}."
            ),
            "draftId": _str("Return draft ID to submit, if converting a draft."),
            "fieldgroups": _PO_FIELDGROUPS,
        },
        ("returnRequest",),
        destructive=True,
    ),
    _cap(
        "ebay.search_returns",
        "Search return requests.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _str("One return ID. Other filters are ignored when set."),
            "order_id": _str("Only returns for this order ID."),
            "return_state": _str(
                "State group, e.g. RETURN_STARTED or SELLER_RESPONSE_DUE."
            ),
            "states": _str("Return state, a ReturnStateEnum value like ITEM_SHIPPED."),
            "role": _enum("Whose returns to list.", ["BUYER", "SELLER"]),
            "creation_date_range_from": _PO_RANGE,
            "creation_date_range_to": _PO_RANGE,
            "sort": _str("Sort field, e.g. FILING_DATE, prefix + or - for direction."),
            "limit": _limit(200),
            **_PO_LINE_ITEM_PROPS,
        },
    ),
    _cap(
        "ebay.get_return",
        "Read one return request with its history.",
        SCOPE_FULFILLMENT_WRITE,
        {"return_id": _return_id_prop(), "fieldgroups": _PO_FIELDGROUPS},
        ("return_id",),
    ),
    _cap(
        "ebay.get_return_preferences",
        "Read whether the seller requires an RMA number for returns.",
        SCOPE_FULFILLMENT_WRITE,
    ),
    _cap(
        "ebay.set_return_preferences",
        "Set whether buyers must get an RMA number before returning.",
        SCOPE_FULFILLMENT_WRITE,
        {"rmaRequired": _bool("True to require an RMA number on returns.")},
        ("rmaRequired",),
        destructive=True,
    ),
    _cap(
        "ebay.decide_return",
        "Approve, decline, or offer a partial refund on a return. EU/UK need signatures.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "decision": _str(
                "Action, e.g. APPROVE, DECLINE, OFFER_PARTIAL_REFUND, PROVIDE_RMA."
            ),
            "comments": _PO_TEXT,
            "keepOriginalItem": _bool("True to let the buyer keep the item."),
            "partialRefundAmount": _obj("Partial refund offer: {value, currency}."),
            "RMANumber": _str("RMA number, when decision is PROVIDE_RMA."),
            "rMAProvided": _bool("True when an RMA number is provided."),
        },
        ("return_id", "decision"),
        destructive=True,
    ),
    _cap(
        "ebay.issue_return_refund",
        "Refund the buyer for a return. EU/UK sellers need digital signatures.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "refundDetail": _obj(
                "Refund: {itemizedRefundDetail: [{refundAmount, refundFeeType}], totalAmount}."
            ),
            "comments": _PO_TEXT,
            "relistItem": _bool("True to relist the item after the refund."),
        },
        ("return_id", "refundDetail"),
        destructive=True,
    ),
    _cap(
        "ebay.mark_return_received",
        "Mark the returned item as received.",
        SCOPE_FULFILLMENT_WRITE,
        {"return_id": _return_id_prop(), "comments": _PO_TEXT},
        ("return_id",),
        destructive=True,
    ),
    _cap(
        "ebay.escalate_return",
        "Escalate a return request into a case.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "reason": _str("Reason, e.g. BUYER_STILL_WANTS_TO_RETURN or OTHERS."),
            "comments": _PO_TEXT,
        },
        ("return_id",),
        destructive=True,
    ),
    _cap(
        "ebay.send_return_message",
        "Send a message to the buyer on a return.",
        SCOPE_FULFILLMENT_WRITE,
        {"return_id": _return_id_prop(), "message": _PO_TEXT},
        ("return_id", "message"),
        destructive=True,
    ),
    _cap(
        "ebay.add_return_shipping_label",
        "Give the buyer a return label, tracking, or state that no label is provided.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "labelAction": _str(
                "Action, e.g. UPLOAD, NO_LABEL, or PROVIDE_TRACKING_INFO."
            ),
            "carrierEnum": _str("Carrier, a ShippingCarrierEnum value like USPS."),
            "carrierName": _PO_CARRIER,
            "trackingNumber": _str("Tracking number on the label."),
            "fileId": _str("Uploaded label file ID, from ebay.upload_return_file."),
            "noLabelReason": _str(
                "Why no label is given, when labelAction is NO_LABEL."
            ),
            "forwardShippingLabelProvided": _bool(
                "True when a label was already given."
            ),
            "labelSentDate": _obj("Send time: {value: '2026-01-01T00:00:00.000Z'}."),
            "returnLabelCost": _obj("Label cost: {value, currency}."),
            "comments": _PO_TEXT,
        },
        ("return_id", "labelAction"),
        destructive=True,
    ),
    _cap(
        "ebay.get_return_tracking",
        "Read carrier tracking events for a return shipment.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "carrier_used": _str("Carrier, from the return's shipment details."),
            "tracking_number": _str(
                "Tracking number, from the return's shipment details."
            ),
        },
        ("return_id", "carrier_used", "tracking_number"),
    ),
    _cap(
        "ebay.get_return_files",
        "List files attached to a return, with their base64 content.",
        SCOPE_FULFILLMENT_WRITE,
        {"return_id": _return_id_prop()},
        ("return_id",),
    ),
    _cap(
        "ebay.upload_return_file",
        "Attach a small image or label file to a return as base64.",
        SCOPE_FULFILLMENT_WRITE,
        {
            "return_id": _return_id_prop(),
            "data": _str("Base64-encoded file content (JPEG, PNG, GIF, BMP, or PDF)."),
            "fileName": _str("File name shown to the buyer and seller."),
            "filePurpose": _enum(
                "What the file is for.", ["ITEM_RELATED", "LABEL_RELATED"]
            ),
        },
        ("return_id", "data", "fileName", "filePurpose"),
        destructive=True,
    ),
]


# --- Scope option wiring -----------------------------------------------------


def _attach_scope_options() -> None:
    by_scope = {option["scope"]: option for option in SCOPE_OPTIONS}
    for cap in CAPABILITIES:
        option = by_scope[cap["required_scopes"][0]]
        if cap["capability_id"] not in option["capabilities"]:
            option["capabilities"].append(cap["capability_id"])


_attach_scope_options()
