"""Square capability declarations.

Square's OAuth scopes are uppercase resource-permission strings (e.g.
PAYMENTS_READ). A token may span multiple locations, so downstream policy
should bind to ``location_id`` rather than the token alone.
"""

SCOPE_MERCHANT_PROFILE_READ = "MERCHANT_PROFILE_READ"
SCOPE_MERCHANT_PROFILE_WRITE = "MERCHANT_PROFILE_WRITE"
SCOPE_PAYMENTS_READ = "PAYMENTS_READ"
SCOPE_PAYMENTS_WRITE = "PAYMENTS_WRITE"
SCOPE_ORDERS_READ = "ORDERS_READ"
SCOPE_ORDERS_WRITE = "ORDERS_WRITE"
SCOPE_CUSTOMERS_READ = "CUSTOMERS_READ"
SCOPE_CUSTOMERS_WRITE = "CUSTOMERS_WRITE"
SCOPE_ITEMS_READ = "ITEMS_READ"
SCOPE_ITEMS_WRITE = "ITEMS_WRITE"
SCOPE_INVENTORY_READ = "INVENTORY_READ"
SCOPE_INVENTORY_WRITE = "INVENTORY_WRITE"
SCOPE_INVOICES_READ = "INVOICES_READ"
SCOPE_INVOICES_WRITE = "INVOICES_WRITE"
SCOPE_SUBSCRIPTIONS_READ = "SUBSCRIPTIONS_READ"
SCOPE_SUBSCRIPTIONS_WRITE = "SUBSCRIPTIONS_WRITE"
SCOPE_PAYOUTS_READ = "PAYOUTS_READ"
SCOPE_BANK_ACCOUNTS_READ = "BANK_ACCOUNTS_READ"
SCOPE_DISPUTES_READ = "DISPUTES_READ"
SCOPE_DISPUTES_WRITE = "DISPUTES_WRITE"
SCOPE_CASH_DRAWER_READ = "CASH_DRAWER_READ"
SCOPE_DEVICES_READ = "DEVICES_READ"
SCOPE_DEVICE_CREDENTIAL_MANAGEMENT = "DEVICE_CREDENTIAL_MANAGEMENT"
SCOPE_GIFTCARDS_READ = "GIFTCARDS_READ"
SCOPE_GIFTCARDS_WRITE = "GIFTCARDS_WRITE"
SCOPE_LOYALTY_READ = "LOYALTY_READ"
SCOPE_LOYALTY_WRITE = "LOYALTY_WRITE"
SCOPE_EMPLOYEES_READ = "EMPLOYEES_READ"
SCOPE_EMPLOYEES_WRITE = "EMPLOYEES_WRITE"
SCOPE_TIMECARDS_READ = "TIMECARDS_READ"
SCOPE_TIMECARDS_WRITE = "TIMECARDS_WRITE"
SCOPE_TIMECARDS_SETTINGS_READ = "TIMECARDS_SETTINGS_READ"
SCOPE_TIMECARDS_SETTINGS_WRITE = "TIMECARDS_SETTINGS_WRITE"
SCOPE_APPOINTMENTS_READ = "APPOINTMENTS_READ"
SCOPE_APPOINTMENTS_ALL_READ = "APPOINTMENTS_ALL_READ"
SCOPE_APPOINTMENTS_WRITE = "APPOINTMENTS_WRITE"
SCOPE_APPOINTMENTS_ALL_WRITE = "APPOINTMENTS_ALL_WRITE"
SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ = "APPOINTMENTS_BUSINESS_SETTINGS_READ"
SCOPE_VENDOR_READ = "VENDOR_READ"
SCOPE_VENDOR_WRITE = "VENDOR_WRITE"
SCOPE_ONLINE_STORE_SITE_READ = "ONLINE_STORE_SITE_READ"
SCOPE_ONLINE_STORE_SNIPPETS_READ = "ONLINE_STORE_SNIPPETS_READ"
SCOPE_ONLINE_STORE_SNIPPETS_WRITE = "ONLINE_STORE_SNIPPETS_WRITE"
SCOPE_CHANNELS_READ = "CHANNELS_READ"
SCOPE_BANK_ACCOUNTS_WRITE = "BANK_ACCOUNTS_WRITE"
SCOPE_PAYMENT_METHODS_READ = "PAYMENT_METHODS_READ"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_MERCHANT_PROFILE_READ,
        "label": "Read your Square merchant profile and locations",
        "capabilities": [
            "square.list_locations",
            "square.get_token_status",
            "square.search_events",
            "square.list_event_types",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PAYMENTS_READ,
        "label": "Read Square payments, refunds and cards on file",
        "capabilities": ["square.list_payments", "square.get_payment"],
        "default": True,
    },
    {
        "scope": SCOPE_ORDERS_READ,
        "label": "Read Square orders and payment links",
        "capabilities": [
            "square.list_orders",
            "square.get_order",
            "square.calculate_order",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CUSTOMERS_READ,
        "label": "Read Square customers, groups and segments",
        "capabilities": ["square.list_customers"],
        "default": True,
    },
    {
        "scope": SCOPE_ITEMS_READ,
        "label": "Read Square catalog items",
        "capabilities": ["square.search_catalog_items"],
        "default": True,
    },
    {
        "scope": SCOPE_INVOICES_READ,
        "label": "Read Square invoices",
        "capabilities": ["square.list_invoices"],
        "default": True,
    },
    {
        "scope": SCOPE_CUSTOMERS_WRITE,
        "label": "Create, edit and delete Square customers and groups",
        "capabilities": ["square.create_customer"],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENTS_WRITE,
        "label": "Take, change and refund Square payments and save cards",
        "capabilities": [
            "square.refund_payment",
            "square.dismiss_terminal_checkout",
            "square.dismiss_terminal_refund",
            "square.dismiss_terminal_action",
            "square.register_apple_pay_domain",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_PAYOUTS_READ,
        "label": "Read Square payouts to your bank account",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_BANK_ACCOUNTS_READ,
        "label": "Read linked Square bank accounts",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_DISPUTES_READ,
        "label": "Read Square disputes (chargebacks)",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_CASH_DRAWER_READ,
        "label": "Read Square cash drawer shifts",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_DISPUTES_WRITE,
        "label": "Accept disputes and submit dispute evidence",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_ORDERS_WRITE,
        "label": "Create, update and pay Square orders and payment links",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_SUBSCRIPTIONS_READ,
        "label": "Read Square subscriptions",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_INVOICES_WRITE,
        "label": "Create, publish and cancel Square invoices",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_SUBSCRIPTIONS_WRITE,
        "label": "Create, change and cancel Square subscriptions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_INVENTORY_READ,
        "label": "Read Square inventory counts and changes",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ITEMS_WRITE,
        "label": "Create, edit and delete Square catalog objects",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_INVENTORY_WRITE,
        "label": "Adjust Square inventory counts",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_MERCHANT_PROFILE_WRITE,
        "label": "Create and edit Square locations and checkout settings",
        "capabilities": ["square.enable_events", "square.disable_events"],
        "default": False,
    },
    {
        "scope": SCOPE_DEVICES_READ,
        "label": "Read Square devices and their status",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_DEVICE_CREDENTIAL_MANAGEMENT,
        "label": "Create and read Square Terminal pairing codes",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_GIFTCARDS_READ,
        "label": "Read Square gift cards and their activity",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_GIFTCARDS_WRITE,
        "label": "Create, load and link Square gift cards",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_LOYALTY_READ,
        "label": "Read Square loyalty accounts, programs and rewards",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_LOYALTY_WRITE,
        "label": "Change Square loyalty points, promotions and rewards",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_EMPLOYEES_READ,
        "label": "Read Square team members, jobs and wages",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_EMPLOYEES_WRITE,
        "label": "Add and edit Square team members, jobs and wages",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_TIMECARDS_READ,
        "label": "Read Square timecards and scheduled shifts",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_TIMECARDS_WRITE,
        "label": "Create, edit and publish Square timecards and shifts",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_TIMECARDS_SETTINGS_READ,
        "label": "Read Square break types and workweek settings",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_TIMECARDS_SETTINGS_WRITE,
        "label": "Change Square break types and workweek settings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_APPOINTMENTS_READ,
        "label": "Read Square bookings and availability",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_APPOINTMENTS_ALL_READ,
        "label": "Read all of the seller's Square bookings, not just your own",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_APPOINTMENTS_WRITE,
        "label": "Create, change and cancel Square bookings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_APPOINTMENTS_ALL_WRITE,
        "label": "Change any of the seller's Square bookings",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        "label": "Read Square booking profiles and booking settings",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_VENDOR_READ,
        "label": "Read Square vendors (suppliers)",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_VENDOR_WRITE,
        "label": "Create and edit Square vendors (suppliers)",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_ONLINE_STORE_SITE_READ,
        "label": "Read Square Online sites",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ONLINE_STORE_SNIPPETS_READ,
        "label": "Read code snippets on Square Online sites",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ONLINE_STORE_SNIPPETS_WRITE,
        "label": "Add and remove code snippets on Square Online sites",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_CHANNELS_READ,
        "label": "Read Square sales channels",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_BANK_ACCOUNTS_WRITE,
        "label": "Save and disable buyer bank accounts for ACH payments",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENT_METHODS_READ,
        "label": "Read the payment methods enabled for Square Online Checkout",
        "capabilities": [],
        "default": True,
    },
]

_ENVIRONMENT = {
    "type": "string",
    "enum": ["production", "sandbox"],
    "description": "Square environment to call. Defaults to production.",
}
_API_VERSION = {
    "type": "string",
    "description": "Square-Version header override, for example 2025-10-16.",
}
_CURSOR = {
    "type": "string",
    "description": "Pagination cursor returned by the previous call.",
}
_IDEMPOTENCY_KEY = {
    "type": "string",
    "description": "Dedup token; UUID4 auto-generated when omitted. Max 45 chars.",
    "maxLength": 45,
}
_LOCATION_ID = {
    "type": "string",
    "description": "Location id from square.list_locations.",
    "x-enum-from": "square.list_locations",
}

_DISPUTE_STATES = [
    "INQUIRY_EVIDENCE_REQUIRED",
    "INQUIRY_PROCESSING",
    "INQUIRY_CLOSED",
    "EVIDENCE_REQUIRED",
    "PROCESSING",
    "WON",
    "LOST",
    "ACCEPTED",
]
_DISPUTE_EVIDENCE_TYPES = [
    "GENERIC_EVIDENCE",
    "ONLINE_OR_APP_ACCESS_LOG",
    "AUTHORIZATION_DOCUMENTATION",
    "CANCELLATION_OR_REFUND_DOCUMENTATION",
    "CARDHOLDER_COMMUNICATION",
    "CARDHOLDER_INFORMATION",
    "PURCHASE_ACKNOWLEDGEMENT",
    "DUPLICATE_CHARGE_DOCUMENTATION",
    "PRODUCT_OR_SERVICE_DESCRIPTION",
    "RECEIPT",
    "SERVICE_RECEIVED_DOCUMENTATION",
    "PROOF_OF_DELIVERY_DOCUMENTATION",
    "RELATED_TRANSACTION_DOCUMENTATION",
    "REBUTTAL_EXPLANATION",
    "TRACKING_NUMBER",
]
_CATALOG_OBJECT_TYPES = [
    "ITEM",
    "IMAGE",
    "CATEGORY",
    "ITEM_VARIATION",
    "TAX",
    "DISCOUNT",
    "MODIFIER_LIST",
    "MODIFIER",
    "PRICING_RULE",
    "PRODUCT_SET",
    "TIME_PERIOD",
    "MEASUREMENT_UNIT",
    "SUBSCRIPTION_PLAN_VARIATION",
    "ITEM_OPTION",
    "ITEM_OPTION_VAL",
    "CUSTOM_ATTRIBUTE_DEFINITION",
    "QUICK_AMOUNTS_SETTINGS",
    "SUBSCRIPTION_PLAN",
    "AVAILABILITY_PERIOD",
]
_CATALOG_PRODUCT_TYPES = [
    "REGULAR",
    "GIFT_CARD",
    "APPOINTMENTS_SERVICE",
    "FOOD_AND_BEV",
    "EVENT",
    "DIGITAL",
    "DONATION",
    "LEGACY_SQUARE_ONLINE_SERVICE",
    "LEGACY_SQUARE_ONLINE_MEMBERSHIP",
]
_INVENTORY_STATE_VALUES = [
    "CUSTOM",
    "IN_STOCK",
    "SOLD",
    "RETURNED_BY_CUSTOMER",
    "RESERVED_FOR_SALE",
    "SOLD_ONLINE",
    "ORDERED_FROM_VENDOR",
    "RECEIVED_FROM_VENDOR",
    "IN_TRANSIT_TO",
    "NONE",
    "WASTE",
    "UNLINKED_RETURN",
    "COMPOSED",
    "DECOMPOSED",
    "SUPPORTED_BY_NEWER_VERSION",
    "IN_TRANSIT",
    "UNTRACKED",
]
_CHANNEL_REFERENCE_TYPES = [
    "UNKNOWN_TYPE",
    "LOCATION",
    "FIRST_PARTY_INTEGRATION",
    "OAUTH_APPLICATION",
    "ONLINE_SITE",
    "ONLINE_CHECKOUT",
    "INVOICE",
    "GIFT_CARD",
    "GIFT_CARD_MARKETPLACE",
    "RECURRING_SUBSCRIPTION",
    "ONLINE_BOOKING_FLOW",
    "SQUARE_ASSISTANT",
    "CASH_LOCAL",
    "POINT_OF_SALE",
    "KIOSK",
]
_ADJUSTMENT_REASON_TYPES = [
    "RECEIVED",
    "DAMAGED",
    "THEFT",
    "LOST",
    "RETURNED",
    "SPOILAGE_WASTE",
    "SAMPLES_PROMOTIONAL",
    "INTERNAL_USE",
    "VENDOR_RETURN",
    "PRODUCTION_WASTE",
    "SALE",
    "RECOUNT",
    "TRANSFER",
    "IN_TRANSIT",
    "CANCELED_SALE",
    "CUSTOM",
]
_INCLUDE_OPTIONS = {
    "type": "object",
    "description": "Modifier lists to return in included_resources; needs api_version such as 2026-09-16.",
    "properties": {
        "include": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["INCLUDE_NESTED_MODIFIERS", "INCLUDE_ANCESTOR_MODIFIERS"],
            },
            "description": "Nested or ancestor modifier lists to return.",
        },
    },
}


def _props(**properties: dict) -> dict:
    return {**properties, "environment": _ENVIRONMENT, "api_version": _API_VERSION}


def _limit(maximum: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "description": f"Page size, 1 to {maximum}.",
    }


def _money(what: str) -> dict:
    return {
        "type": "object",
        "description": f"{what} as amount in the smallest unit plus ISO 4217 currency.",
        "properties": {
            "amount": {
                "type": "integer",
                "description": "Smallest currency unit, for example cents.",
            },
            "currency": {
                "type": "string",
                "description": "ISO 4217 currency code, for example USD.",
            },
        },
        "required": ["amount", "currency"],
    }


CAPABILITIES = [
    {
        "capability_id": "square.list_locations",
        "provider": "square",
        "description": "List all Square locations the access token can see",
        "parameter_schema": {
            "type": "object",
            "properties": _props(),
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.list_payments",
        "provider": "square",
        "description": "List payments, optionally filtered by location and time window",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin_time": {
                    "type": "string",
                    "description": "RFC 3339 start of the creation time window, inclusive.",
                },
                "end_time": {
                    "type": "string",
                    "description": "RFC 3339 end of the creation time window, exclusive.",
                },
                "location_id": _LOCATION_ID,
                "sort_order": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Oldest (ASC) or newest (DESC) first.",
                },
                "sort_field": {
                    "type": "string",
                    "enum": ["CREATED_AT", "OFFLINE_CREATED_AT", "UPDATED_AT"],
                    "description": "Timestamp to sort by (api_version 2024-12-18 or later).",
                },
                "total": {
                    "type": "integer",
                    "description": "Only payments with this exact total, in the smallest currency unit.",
                },
                "last_4": {
                    "type": "string",
                    "description": "Only card payments whose card number ends in these four digits.",
                },
                "card_brand": {
                    "type": "string",
                    "description": "Only card payments of this brand, such as VISA.",
                },
                "is_offline_payment": {
                    "type": "boolean",
                    "description": "Only payments taken in offline mode.",
                },
                "offline_begin_time": {
                    "type": "string",
                    "description": "RFC 3339 start of the offline capture window.",
                },
                "offline_end_time": {
                    "type": "string",
                    "description": "RFC 3339 end of the offline capture window.",
                },
                "updated_at_begin_time": {
                    "type": "string",
                    "description": "RFC 3339; only payments updated at or after this time (api_version 2024-12-18 or later).",
                },
                "updated_at_end_time": {
                    "type": "string",
                    "description": "RFC 3339; only payments updated before this time (api_version 2024-12-18 or later).",
                },
                "cursor": _CURSOR,
                "limit": _limit(100),
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_payment",
        "provider": "square",
        "description": "Fetch a single payment by id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_id": {
                    "type": "string",
                    "description": "Payment id from square.list_payments.",
                    "x-enum-from": "square.list_payments",
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
            "required": ["payment_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.refund_payment",
        "provider": "square",
        "description": "Issue a refund against a Square payment (money mover; deny by default in low-trust grants)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payment_id": {
                    "type": "string",
                    "description": "Payment id from square.list_payments.",
                    "x-enum-from": "square.list_payments",
                },
                "amount_money": {
                    "type": "object",
                    "description": "Amount to refund, at most the unrefunded payment total.",
                    "properties": {
                        "amount": {
                            "type": "integer",
                            "description": "Smallest currency unit (e.g. cents); positive int",
                        },
                        "currency": {
                            "type": "string",
                            "description": "ISO 4217 (3 letters)",
                        },
                    },
                    "required": ["amount", "currency"],
                },
                "reason": {
                    "type": "string",
                    "description": "Why the refund is issued, shown to the seller.",
                },
                "app_fee_money": {
                    "type": "object",
                    "description": "Part of the application fee to give back to the seller.",
                },
                "team_member_id": {
                    "type": "string",
                    "description": "Team member who issued the refund.",
                },
                "payment_version_token": {
                    "type": "string",
                    "description": "Version token from square.get_payment; fails if the payment changed.",
                },
                "location_id": _LOCATION_ID,
                "customer_id": {
                    "type": "string",
                    "description": "Customer id from square.list_customers to link the refund to.",
                    "x-enum-from": "square.list_customers",
                },
                "cash_details": {
                    "type": "object",
                    "description": "Required when refunding a CASH payment: seller_supplied_money.",
                },
                "external_details": {
                    "type": "object",
                    "description": "Required when refunding an EXTERNAL payment: type and source.",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional; UUID4 auto-generated when omitted. Max 45 chars.",
                    "maxLength": 45,
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
            "required": ["payment_id", "amount_money"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.list_orders",
        "provider": "square",
        "description": "Search orders across one or more locations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Location ids from square.list_locations to search.",
                },
                "location_id": {
                    "type": "string",
                    "description": "Convenience: single-location shortcut",
                },
                "query": {
                    "type": "object",
                    "description": "SearchOrdersQuery with filter (state, dates, customer) and sort.",
                },
                "cursor": _CURSOR,
                "limit": _limit(500),
                "return_entries": {
                    "type": "boolean",
                    "description": "Return lightweight order entries instead of full orders.",
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_order",
        "provider": "square",
        "description": "Fetch a single order by id",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Order id from square.list_orders.",
                    "x-enum-from": "square.list_orders",
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.list_customers",
        "provider": "square",
        "description": "List customers with cursor pagination",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": _CURSOR,
                "limit": _limit(100),
                "sort_field": {
                    "type": "string",
                    "description": "DEFAULT (by name) or CREATED_AT.",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Ascending (ASC) or descending (DESC).",
                },
                "count": {
                    "type": "boolean",
                    "description": "Also return the total number of customers.",
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.create_customer",
        "provider": "square",
        "description": "Create a customer profile",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "given_name": {"type": "string", "description": "First name."},
                "family_name": {"type": "string", "description": "Last name."},
                "company_name": {"type": "string", "description": "Business name."},
                "nickname": {"type": "string", "description": "Nickname."},
                "email_address": {"type": "string", "description": "Email address."},
                "address": {"type": "object", "description": "Postal address."},
                "phone_number": {
                    "type": "string",
                    "description": "Phone number, ideally in E.164 format.",
                },
                "reference_id": {
                    "type": "string",
                    "description": "Your own reference for this customer.",
                },
                "note": {"type": "string", "description": "Note about the customer."},
                "birthday": {
                    "type": "string",
                    "description": "Birthday as YYYY-MM-DD or MM-DD.",
                },
                "tax_ids": {
                    "type": "object",
                    "description": "Tax ids such as eu_vat, for EU and UK sellers.",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional; UUID4 auto-generated when omitted. Max 45 chars.",
                    "maxLength": 45,
                },
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.search_catalog_items",
        "provider": "square",
        "description": "Search the Square catalog for items",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text_filter": {
                    "type": "string",
                    "description": "Words to match in item names, descriptions and SKUs.",
                },
                "category_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Category ids from square.list_catalog.",
                },
                "stock_levels": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["OUT", "LOW"]},
                    "description": "Stock levels to match: OUT or LOW.",
                },
                "enabled_location_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only items enabled at these location ids.",
                },
                "cursor": _CURSOR,
                "limit": _limit(100),
                "product_types": {
                    "type": "array",
                    "items": {"type": "string", "enum": _CATALOG_PRODUCT_TYPES},
                    "description": "Product types such as REGULAR or APPOINTMENTS_SERVICE.",
                },
                "custom_attribute_filters": {
                    "type": "array",
                    "description": "Filters on catalog custom attribute values.",
                },
                "archived_state": {
                    "type": "string",
                    "enum": [
                        "ARCHIVED_STATE_NOT_ARCHIVED",
                        "ARCHIVED_STATE_ARCHIVED",
                        "ARCHIVED_STATE_ALL",
                    ],
                    "description": "Not archived, archived, or both (ARCHIVED_STATE_ALL).",
                },
                "sort_order": {
                    "type": "string",
                    "enum": ["ASC", "DESC"],
                    "description": "Sort by name, ascending (ASC) or descending (DESC).",
                },
                "include_options": _INCLUDE_OPTIONS,
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.list_invoices",
        "provider": "square",
        "description": "List invoices for a location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_id": _LOCATION_ID,
                "cursor": _CURSOR,
                "limit": _limit(200),
                "environment": _ENVIRONMENT,
                "api_version": _API_VERSION,
            },
            "required": ["location_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

CAPABILITIES += [
    # -- Locations / merchants / OAuth ----------------------------------------
    {
        "capability_id": "square.get_location",
        "provider": "square",
        "description": "Fetch one Square location by id",
        "parameter_schema": {
            "type": "object",
            "properties": _props(location_id=_LOCATION_ID),
            "required": ["location_id"],
        },
        "required_scopes": [SCOPE_MERCHANT_PROFILE_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.create_location",
        "provider": "square",
        "description": "Create a new Square location for the merchant",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                location={
                    "type": "object",
                    "description": "Location fields such as name, address, timezone and phone_number.",
                },
            ),
            "required": ["location"],
        },
        "required_scopes": [SCOPE_MERCHANT_PROFILE_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.update_location",
        "provider": "square",
        "description": "Update fields on an existing Square location",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                location_id=_LOCATION_ID,
                location={
                    "type": "object",
                    "description": "Location fields to change; omitted fields stay as they are.",
                },
            ),
            "required": ["location_id", "location"],
        },
        "required_scopes": [SCOPE_MERCHANT_PROFILE_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.list_merchants",
        "provider": "square",
        "description": "List merchants the access token can see (normally one)",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                cursor={
                    "type": "integer",
                    "description": "Pagination cursor returned by the previous call.",
                },
            ),
        },
        "required_scopes": [SCOPE_MERCHANT_PROFILE_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_merchant",
        "provider": "square",
        "description": "Fetch a merchant profile by id, or use me for the token's merchant",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                merchant_id={
                    "type": "string",
                    "description": "Merchant id from square.list_merchants, or me.",
                    "x-enum-from": "square.list_merchants",
                },
            ),
            "required": ["merchant_id"],
        },
        "required_scopes": [SCOPE_MERCHANT_PROFILE_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_token_status",
        "provider": "square",
        "description": "Show the scopes, expiry and merchant of the connected access token",
        "parameter_schema": {"type": "object", "properties": _props()},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

_PAYMENT_ID = {
    "type": "string",
    "description": "Payment id from square.list_payments.",
    "x-enum-from": "square.list_payments",
}
_CARD_ID = {
    "type": "string",
    "description": "Card on file id from square.list_cards.",
    "x-enum-from": "square.list_cards",
}
_CUSTOMER_ID = {
    "type": "string",
    "description": "Customer id from square.list_customers.",
    "x-enum-from": "square.list_customers",
}
_SORT_ORDER = {
    "type": "string",
    "enum": ["ASC", "DESC"],
    "description": "Sort by creation time, oldest (ASC) or newest (DESC) first.",
}
_BEGIN_TIME = {
    "type": "string",
    "description": "RFC 3339 start of the time window, inclusive.",
}
_END_TIME = {
    "type": "string",
    "description": "RFC 3339 end of the time window, exclusive.",
}

CAPABILITIES += [
    # -- Payments -------------------------------------------------------------
    {
        "capability_id": "square.create_payment",
        "provider": "square",
        "description": "Charge a card, card on file, wallet or record a cash or external payment (money mover)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                source_id={
                    "type": "string",
                    "description": "Payment token, card on file id, CASH or EXTERNAL.",
                },
                amount_money=_money("Amount to charge"),
                tip_money=_money("Tip added to the amount"),
                app_fee_money=_money("Application fee taken from the payment"),
                autocomplete={
                    "type": "boolean",
                    "description": "Capture now (true, default) or only authorize (false).",
                },
                delay_duration={
                    "type": "string",
                    "description": "ISO 8601 duration before an uncompleted payment auto-resolves.",
                },
                delay_action={
                    "type": "string",
                    "enum": ["CANCEL", "COMPLETE"],
                    "description": "What happens when delay_duration elapses.",
                },
                order_id={
                    "type": "string",
                    "description": "Order id from square.list_orders to attach this payment to.",
                    "x-enum-from": "square.list_orders",
                },
                customer_id=_CUSTOMER_ID,
                location_id=_LOCATION_ID,
                team_member_id={
                    "type": "string",
                    "description": "Team member who took the payment.",
                },
                reference_id={
                    "type": "string",
                    "description": "Your own reference for this payment.",
                },
                verification_token={
                    "type": "string",
                    "description": "Buyer verification token from the Web Payments SDK.",
                },
                accept_partial_authorization={
                    "type": "boolean",
                    "description": "Allow a partial charge on gift cards with low balance.",
                },
                buyer_email_address={
                    "type": "string",
                    "description": "Buyer email for the receipt.",
                },
                buyer_phone_number={
                    "type": "string",
                    "description": "Buyer phone number in E.164 format.",
                },
                billing_address={
                    "type": "object",
                    "description": "Buyer billing address.",
                },
                shipping_address={
                    "type": "object",
                    "description": "Buyer shipping address.",
                },
                note={"type": "string", "description": "Note shown on the payment."},
                statement_description_identifier={
                    "type": "string",
                    "description": "Suffix shown on the buyer's card statement.",
                },
                cash_details={
                    "type": "object",
                    "description": "Required when source_id is CASH: buyer_supplied_money.",
                },
                external_details={
                    "type": "object",
                    "description": "Required when source_id is EXTERNAL: type and source.",
                },
                customer_details={
                    "type": "object",
                    "description": "Customer interaction details such as seller_keyed_in.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            "required": ["source_id", "amount_money", "location_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.update_payment",
        "provider": "square",
        "description": "Change the amount or tip of an approved payment before it completes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                payment_id=_PAYMENT_ID,
                payment={
                    "type": "object",
                    "description": "Fields to change: amount_money, tip_money, version_token.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            "required": ["payment_id", "payment"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.cancel_payment",
        "provider": "square",
        "description": "Void an approved payment that has not completed yet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(payment_id=_PAYMENT_ID),
            "required": ["payment_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.complete_payment",
        "provider": "square",
        "description": "Capture an approved payment created with autocomplete false",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                payment_id=_PAYMENT_ID,
                version_token={
                    "type": "string",
                    "description": "Payment version_token from square.get_payment for optimistic locking.",
                },
            ),
            "required": ["payment_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.cancel_payment_by_idempotency_key",
        "provider": "square",
        "description": "Cancel a payment whose create call timed out, using its idempotency key",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                idempotency_key={
                    "type": "string",
                    "description": "Idempotency key sent with the original square.create_payment call.",
                    "maxLength": 45,
                },
            ),
            "required": ["idempotency_key"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Refunds --------------------------------------------------------------
    {
        "capability_id": "square.list_refunds",
        "provider": "square",
        "description": "List payment refunds, optionally filtered by location, status and time window",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                begin_time=_BEGIN_TIME,
                end_time=_END_TIME,
                sort_order=_SORT_ORDER,
                cursor=_CURSOR,
                location_id=_LOCATION_ID,
                status={
                    "type": "string",
                    "enum": ["PENDING", "COMPLETED", "REJECTED", "FAILED"],
                    "description": "Only return refunds in this status.",
                },
                source_type={
                    "type": "string",
                    "description": "Only refunds of payments with this source, such as CARD or CASH.",
                },
                sort_field={
                    "type": "string",
                    "enum": ["CREATED_AT", "UPDATED_AT"],
                    "description": "Timestamp to sort by (api_version 2025-02-20 or later).",
                },
                updated_at_begin_time={
                    "type": "string",
                    "description": "RFC 3339; only refunds updated at or after this time (api_version 2025-02-20 or later).",
                },
                updated_at_end_time={
                    "type": "string",
                    "description": "RFC 3339; only refunds updated before this time (api_version 2025-02-20 or later).",
                },
                limit=_limit(100),
            ),
        },
        "required_scopes": [SCOPE_PAYMENTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_refund",
        "provider": "square",
        "description": "Fetch a single payment refund by id",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                refund_id={
                    "type": "string",
                    "description": "Refund id from square.list_refunds.",
                    "x-enum-from": "square.list_refunds",
                },
            ),
            "required": ["refund_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Cards on file --------------------------------------------------------
    {
        "capability_id": "square.list_cards",
        "provider": "square",
        "description": "List cards on file, optionally for one customer",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                cursor=_CURSOR,
                customer_id=_CUSTOMER_ID,
                include_disabled={
                    "type": "boolean",
                    "description": "Also return disabled cards.",
                },
                reference_id={
                    "type": "string",
                    "description": "Only cards with this reference_id.",
                },
                sort_order=_SORT_ORDER,
            ),
        },
        "required_scopes": [SCOPE_PAYMENTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.get_card",
        "provider": "square",
        "description": "Fetch one card on file by id",
        "parameter_schema": {
            "type": "object",
            "properties": _props(card_id=_CARD_ID),
            "required": ["card_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.create_card",
        "provider": "square",
        "description": "Save a card on file for a customer from a payment token or payment id",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                source_id={
                    "type": "string",
                    "description": "Card payment token from the Web Payments SDK, or a payment id.",
                },
                card={
                    "type": "object",
                    "description": "Card fields; customer_id is required, plus optional billing_address.",
                },
                verification_token={
                    "type": "string",
                    "description": "Buyer verification token from the Web Payments SDK.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            "required": ["source_id", "card"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.disable_card",
        "provider": "square",
        "description": "Disable a card on file so it can no longer be charged",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(card_id=_CARD_ID),
            "required": ["card_id"],
        },
        "required_scopes": [SCOPE_PAYMENTS_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
]

_PAYOUT_ID = {
    "type": "string",
    "description": "Payout id from square.list_payouts.",
    "x-enum-from": "square.list_payouts",
}
_DISPUTE_ID = {
    "type": "string",
    "description": "Dispute id from square.list_disputes.",
    "x-enum-from": "square.list_disputes",
}
_EVIDENCE_ID = {
    "type": "string",
    "description": "Evidence id from square.list_dispute_evidence.",
}
_SHIFT_ID = {
    "type": "string",
    "description": "Cash drawer shift id from square.list_cash_drawer_shifts.",
}


def _read(
    capability_id: str, description: str, scope: str | list[str], **schema
) -> dict:
    return {
        "capability_id": capability_id,
        "provider": "square",
        "description": description,
        "parameter_schema": {"type": "object", **schema},
        "required_scopes": [scope] if isinstance(scope, str) else scope,
        "scope_options": _SCOPE_OPTIONS,
    }


CAPABILITIES += [
    # -- Payouts / bank accounts ----------------------------------------------
    _read(
        "square.list_payouts",
        "List payouts sent to the seller's bank account",
        SCOPE_PAYOUTS_READ,
        properties=_props(
            location_id=_LOCATION_ID,
            status={
                "type": "string",
                "enum": ["SENT", "FAILED", "PAID"],
                "description": "Only payouts in this status.",
            },
            begin_time=_BEGIN_TIME,
            end_time=_END_TIME,
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.get_payout",
        "Fetch one payout by id",
        SCOPE_PAYOUTS_READ,
        properties=_props(payout_id=_PAYOUT_ID),
        required=["payout_id"],
    ),
    _read(
        "square.list_payout_entries",
        "List the payments, refunds and fees that make up a payout",
        SCOPE_PAYOUTS_READ,
        properties=_props(
            payout_id=_PAYOUT_ID,
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
            limit=_limit(100),
        ),
        required=["payout_id"],
    ),
    _read(
        "square.list_bank_accounts",
        "List bank accounts linked to the Square account",
        SCOPE_BANK_ACCOUNTS_READ,
        properties=_props(
            location_id=_LOCATION_ID,
            customer_id={
                **_CUSTOMER_ID,
                "description": "Only bank accounts on file for this customer from square.list_customers.",
            },
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
    ),
    _read(
        "square.get_bank_account",
        "Fetch one linked bank account by id",
        SCOPE_BANK_ACCOUNTS_READ,
        properties=_props(
            bank_account_id={
                "type": "string",
                "description": "Bank account id from square.list_bank_accounts.",
                "x-enum-from": "square.list_bank_accounts",
            },
        ),
        required=["bank_account_id"],
    ),
    _read(
        "square.get_bank_account_by_v1_id",
        "Fetch a linked bank account by its legacy Connect v1 id",
        SCOPE_BANK_ACCOUNTS_READ,
        properties=_props(
            v1_bank_account_id={
                "type": "string",
                "description": "Legacy v1 bank account id, for example from an old payout record.",
            },
        ),
        required=["v1_bank_account_id"],
    ),
    # -- Disputes -------------------------------------------------------------
    _read(
        "square.list_disputes",
        "List disputes (chargebacks), optionally by state and location",
        SCOPE_DISPUTES_READ,
        properties=_props(
            cursor=_CURSOR,
            states={
                "type": "array",
                "items": {"type": "string", "enum": _DISPUTE_STATES},
                "description": "Dispute states to include, such as EVIDENCE_REQUIRED or WON.",
            },
            location_id=_LOCATION_ID,
        ),
    ),
    _read(
        "square.get_dispute",
        "Fetch one dispute by id",
        SCOPE_DISPUTES_READ,
        properties=_props(dispute_id=_DISPUTE_ID),
        required=["dispute_id"],
    ),
    _read(
        "square.list_dispute_evidence",
        "List evidence attached to a dispute",
        SCOPE_DISPUTES_READ,
        properties=_props(dispute_id=_DISPUTE_ID, cursor=_CURSOR),
        required=["dispute_id"],
    ),
    _read(
        "square.get_dispute_evidence",
        "Fetch one piece of dispute evidence",
        SCOPE_DISPUTES_READ,
        properties=_props(dispute_id=_DISPUTE_ID, evidence_id=_EVIDENCE_ID),
        required=["dispute_id", "evidence_id"],
    ),
    {
        "capability_id": "square.accept_dispute",
        "provider": "square",
        "description": "Accept a dispute and give up the disputed amount to the cardholder (money mover)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(dispute_id=_DISPUTE_ID),
            "required": ["dispute_id"],
        },
        "required_scopes": [SCOPE_DISPUTES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.create_dispute_evidence_text",
        "provider": "square",
        "description": "Attach text evidence to a dispute",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                dispute_id=_DISPUTE_ID,
                evidence_text={
                    "type": "string",
                    "description": "Evidence text, up to 500 characters.",
                    "maxLength": 500,
                },
                evidence_type={
                    "type": "string",
                    "enum": _DISPUTE_EVIDENCE_TYPES,
                    "description": "Evidence category, such as TRACKING_NUMBER or REBUTTAL_EXPLANATION.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            "required": ["dispute_id", "evidence_text"],
        },
        "required_scopes": [SCOPE_DISPUTES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.delete_dispute_evidence",
        "provider": "square",
        "description": "Remove evidence from a dispute before it is submitted",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(dispute_id=_DISPUTE_ID, evidence_id=_EVIDENCE_ID),
            "required": ["dispute_id", "evidence_id"],
        },
        "required_scopes": [SCOPE_DISPUTES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "square.submit_dispute_evidence",
        "provider": "square",
        "description": "Submit all attached evidence to the card issuer; cannot be undone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _props(dispute_id=_DISPUTE_ID),
            "required": ["dispute_id"],
        },
        "required_scopes": [SCOPE_DISPUTES_WRITE],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Cash drawers ---------------------------------------------------------
    _read(
        "square.list_cash_drawer_shifts",
        "List cash drawer shifts for a location",
        SCOPE_CASH_DRAWER_READ,
        properties=_props(
            location_id=_LOCATION_ID,
            sort_order=_SORT_ORDER,
            begin_time=_BEGIN_TIME,
            end_time=_END_TIME,
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
        required=["location_id"],
    ),
    _read(
        "square.get_cash_drawer_shift",
        "Fetch one cash drawer shift with its totals",
        SCOPE_CASH_DRAWER_READ,
        properties=_props(location_id=_LOCATION_ID, shift_id=_SHIFT_ID),
        required=["location_id", "shift_id"],
    ),
    _read(
        "square.list_cash_drawer_shift_events",
        "List cash events (paid in, paid out, sales) in a cash drawer shift",
        SCOPE_CASH_DRAWER_READ,
        properties=_props(
            location_id=_LOCATION_ID,
            shift_id=_SHIFT_ID,
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
        required=["location_id", "shift_id"],
    ),
]

_ORDER_ID = {
    "type": "string",
    "description": "Order id from square.list_orders.",
    "x-enum-from": "square.list_orders",
}
_ORDER = {
    "type": "object",
    "description": "Square Order object with location_id, line_items, taxes and discounts.",
}
_PAYMENT_LINK_ID = {
    "type": "string",
    "description": "Payment link id from square.list_payment_links.",
    "x-enum-from": "square.list_payment_links",
}


def _write(
    capability_id: str,
    description: str,
    scopes: list[str],
    destructive: bool = False,
    **schema,
) -> dict:
    cap = {
        "capability_id": capability_id,
        "provider": "square",
        "description": description,
        "parameter_schema": {"type": "object", **schema},
        "required_scopes": scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES += [
    # -- Orders ---------------------------------------------------------------
    _write(
        "square.create_order",
        "Create an open order at a location",
        [SCOPE_ORDERS_WRITE],
        properties=_props(order=_ORDER, idempotency_key=_IDEMPOTENCY_KEY),
        required=["order"],
    ),
    _read(
        "square.batch_get_orders",
        "Fetch up to 100 orders by id in one call",
        SCOPE_ORDERS_READ,
        properties=_props(
            order_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_orders"},
                "maxItems": 100,
                "description": "Order ids from square.list_orders.",
            },
            location_id=_LOCATION_ID,
        ),
        required=["order_ids"],
    ),
    {
        "capability_id": "square.calculate_order",
        "provider": "square",
        "description": "Preview order totals, taxes and discounts without saving the order",
        "parameter_schema": {
            "type": "object",
            "properties": _props(
                order=_ORDER,
                proposed_rewards={
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Loyalty rewards to preview: id and reward_tier_id.",
                },
            ),
            "required": ["order"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    _write(
        "square.clone_order",
        "Create a new draft order copied from an existing order",
        [SCOPE_ORDERS_WRITE],
        properties=_props(
            order_id=_ORDER_ID,
            version={
                "type": "integer",
                "description": "Order version to clone; latest when omitted.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["order_id"],
    ),
    _write(
        "square.update_order",
        "Update an open order; send the current version for optimistic locking",
        [SCOPE_ORDERS_WRITE],
        properties=_props(
            order_id=_ORDER_ID,
            order={
                "type": "object",
                "description": "Sparse Order with version and the fields to change.",
            },
            fields_to_clear={
                "type": "array",
                "items": {"type": "string"},
                "description": "Dot paths of fields to remove, for example line_items[uid].note.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["order_id", "order"],
    ),
    _write(
        "square.pay_order",
        "Pay an order with approved payments, or close a zero-total order (money mover)",
        [SCOPE_ORDERS_WRITE, SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(
            order_id=_ORDER_ID,
            order_version={
                "type": "integer",
                "description": "Order version from square.get_order.",
            },
            payment_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_payments"},
                "description": "Approved payment ids from square.list_payments.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["order_id"],
    ),
    # -- Checkout -------------------------------------------------------------
    _read(
        "square.list_payment_links",
        "List Square Online Checkout payment links",
        SCOPE_ORDERS_READ,
        properties=_props(cursor=_CURSOR, limit=_limit(1000)),
    ),
    _read(
        "square.get_payment_link",
        "Fetch one payment link by id",
        SCOPE_ORDERS_READ,
        properties=_props(payment_link_id=_PAYMENT_LINK_ID),
        required=["payment_link_id"],
    ),
    _write(
        "square.create_payment_link",
        "Create a hosted checkout link for an order or a quick-pay amount",
        [SCOPE_ORDERS_WRITE, SCOPE_ORDERS_READ, SCOPE_PAYMENTS_WRITE],
        properties=_props(
            quick_pay={
                "type": "object",
                "description": "Ad hoc item: name, price_money and location_id. Use this or order.",
            },
            order=_ORDER,
            description={
                "type": "string",
                "description": "Private description for your records.",
            },
            checkout_options={
                "type": "object",
                "description": "Checkout settings such as redirect_url and ask_for_shipping_address.",
            },
            pre_populated_data={
                "type": "object",
                "description": "Buyer details to prefill, such as buyer_email.",
            },
            payment_note={
                "type": "string",
                "description": "Note added to the resulting payment.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
    ),
    _write(
        "square.update_payment_link",
        "Update a payment link's description, checkout options or prefilled data",
        [SCOPE_ORDERS_WRITE, SCOPE_ORDERS_READ, SCOPE_PAYMENTS_WRITE],
        properties=_props(
            payment_link_id=_PAYMENT_LINK_ID,
            payment_link={
                "type": "object",
                "description": "Fields to change plus the current version from square.get_payment_link.",
            },
        ),
        required=["payment_link_id", "payment_link"],
    ),
    _write(
        "square.delete_payment_link",
        "Delete a payment link and cancel its unpaid order",
        [SCOPE_ORDERS_WRITE, SCOPE_ORDERS_READ],
        destructive=True,
        properties=_props(payment_link_id=_PAYMENT_LINK_ID),
        required=["payment_link_id"],
    ),
    _read(
        "square.get_location_checkout_settings",
        "Fetch Online Checkout settings for a location",
        SCOPE_MERCHANT_PROFILE_READ,
        properties=_props(location_id=_LOCATION_ID),
        required=["location_id"],
    ),
    _write(
        "square.update_location_checkout_settings",
        "Update Online Checkout settings for a location",
        [SCOPE_MERCHANT_PROFILE_WRITE, SCOPE_MERCHANT_PROFILE_READ],
        properties=_props(
            location_id=_LOCATION_ID,
            location_settings={
                "type": "object",
                "description": "Settings to change, such as customer_notes_enabled or tipping.",
            },
        ),
        required=["location_id", "location_settings"],
    ),
    _read(
        "square.get_merchant_checkout_settings",
        "Fetch merchant-wide Online Checkout settings such as accepted payment methods",
        [SCOPE_MERCHANT_PROFILE_READ, SCOPE_PAYMENT_METHODS_READ],
        properties=_props(),
    ),
    _write(
        "square.update_merchant_checkout_settings",
        "Update merchant-wide Online Checkout settings",
        [
            SCOPE_MERCHANT_PROFILE_WRITE,
            SCOPE_MERCHANT_PROFILE_READ,
            SCOPE_PAYMENT_METHODS_READ,
        ],
        properties=_props(
            merchant_settings={
                "type": "object",
                "description": "Settings to change, such as payment_methods.",
            },
        ),
        required=["merchant_settings"],
    ),
]

_INVOICE_ID = {
    "type": "string",
    "description": "Invoice id from square.list_invoices.",
}
_INVOICE_VERSION = {
    "type": "integer",
    "description": "Current invoice version from square.get_invoice.",
}
_SUBSCRIPTION_ID = {
    "type": "string",
    "description": "Subscription id from square.list_subscriptions.",
    "x-enum-from": "square.list_subscriptions",
}
_DATE = "YYYY-MM-DD date"
_SUBSCRIPTION_BILLING_SCOPES = [
    SCOPE_SUBSCRIPTIONS_WRITE,
    SCOPE_CUSTOMERS_READ,
    SCOPE_PAYMENTS_WRITE,
    SCOPE_ITEMS_READ,
    SCOPE_ORDERS_WRITE,
    SCOPE_INVOICES_WRITE,
]
_SUBSCRIPTION_PLAN_SCOPES = [
    SCOPE_SUBSCRIPTIONS_WRITE,
    SCOPE_SUBSCRIPTIONS_READ,
    SCOPE_ITEMS_READ,
]

CAPABILITIES += [
    # -- Invoices -------------------------------------------------------------
    _read(
        "square.get_invoice",
        "Fetch one invoice by id",
        SCOPE_INVOICES_READ,
        properties=_props(invoice_id=_INVOICE_ID),
        required=["invoice_id"],
    ),
    _read(
        "square.search_invoices",
        "Search invoices by location and optionally customer",
        SCOPE_INVOICES_READ,
        properties=_props(
            location_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_locations"},
                "maxItems": 1,
                "description": "Exactly one location id from square.list_locations.",
            },
            customer_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_customers"},
                "maxItems": 1,
                "description": "Optional single customer id from square.list_customers.",
            },
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
            limit=_limit(200),
        ),
        required=["location_ids"],
    ),
    _write(
        "square.create_invoice",
        "Create a draft invoice for an existing order",
        [SCOPE_INVOICES_WRITE, SCOPE_ORDERS_WRITE],
        properties=_props(
            invoice={
                "type": "object",
                "description": "Invoice with location_id, order_id, primary_recipient and payment_requests.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["invoice"],
    ),
    _write(
        "square.update_invoice",
        "Update a draft or published invoice",
        [SCOPE_INVOICES_WRITE, SCOPE_ORDERS_WRITE],
        properties=_props(
            invoice_id=_INVOICE_ID,
            invoice={
                "type": "object",
                "description": "Sparse invoice with the current version and the fields to change.",
            },
            fields_to_clear={
                "type": "array",
                "items": {"type": "string"},
                "description": "Field names to remove, for example payment_requests[uid].due_date.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["invoice_id", "invoice"],
    ),
    _write(
        "square.delete_invoice",
        "Delete a draft invoice and close its order",
        [SCOPE_INVOICES_WRITE, SCOPE_ORDERS_WRITE],
        destructive=True,
        properties=_props(invoice_id=_INVOICE_ID, version=_INVOICE_VERSION),
        required=["invoice_id"],
    ),
    _write(
        "square.cancel_invoice",
        "Cancel a published invoice so it can no longer be paid",
        [SCOPE_INVOICES_WRITE, SCOPE_ORDERS_WRITE],
        destructive=True,
        properties=_props(invoice_id=_INVOICE_ID, version=_INVOICE_VERSION),
        required=["invoice_id", "version"],
    ),
    _write(
        "square.publish_invoice",
        "Publish a draft invoice; emails the customer or charges a card on file",
        [SCOPE_INVOICES_WRITE, SCOPE_ORDERS_WRITE],
        destructive=True,
        properties=_props(
            invoice_id=_INVOICE_ID,
            version=_INVOICE_VERSION,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["invoice_id", "version"],
    ),
    _write(
        "square.delete_invoice_attachment",
        "Remove a file attachment from an invoice",
        [SCOPE_INVOICES_WRITE],
        destructive=True,
        properties=_props(
            invoice_id=_INVOICE_ID,
            attachment_id={
                "type": "string",
                "description": "Attachment id from the invoice's attachments list.",
            },
        ),
        required=["invoice_id", "attachment_id"],
    ),
    # -- Subscriptions --------------------------------------------------------
    _read(
        "square.list_subscriptions",
        "Search subscriptions by customer, location or source",
        SCOPE_SUBSCRIPTIONS_READ,
        properties=_props(
            customer_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_customers"},
                "description": "Customer ids from square.list_customers.",
            },
            location_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_locations"},
                "description": "Location ids from square.list_locations.",
            },
            source_names={
                "type": "array",
                "items": {"type": "string"},
                "description": "Names of the apps that created the subscriptions.",
            },
            query={
                "type": "object",
                "description": "Full SearchSubscriptionsQuery; overrides the filter fields above.",
            },
            include={
                "type": "array",
                "items": {"type": "string", "enum": ["actions"]},
                "description": "Related data to include; actions adds scheduled actions.",
            },
            cursor=_CURSOR,
            limit=_limit(200),
        ),
    ),
    _read(
        "square.get_subscription",
        "Fetch one subscription by id",
        SCOPE_SUBSCRIPTIONS_READ,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            include={
                "type": "string",
                "enum": ["actions"],
                "description": "Set to actions to include scheduled actions.",
            },
        ),
        required=["subscription_id"],
    ),
    _read(
        "square.list_subscription_events",
        "List the change history of a subscription",
        SCOPE_SUBSCRIPTIONS_READ,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID, cursor=_CURSOR, limit=_limit(200)
        ),
        required=["subscription_id"],
    ),
    _write(
        "square.create_subscription",
        "Enroll a customer in a subscription plan (recurring money mover)",
        _SUBSCRIPTION_BILLING_SCOPES,
        destructive=True,
        properties=_props(
            location_id=_LOCATION_ID,
            customer_id=_CUSTOMER_ID,
            plan_variation_id={
                "type": "string",
                "description": "Subscription plan variation id from square.search_catalog_objects.",
            },
            start_date={"type": "string", "description": f"{_DATE} to start billing."},
            canceled_date={
                "type": "string",
                "description": f"{_DATE} to end the subscription.",
            },
            tax_percentage={
                "type": "string",
                "description": "Tax rate as a decimal string, for example 8.5.",
            },
            price_override_money=_money("Price that replaces the plan price"),
            card_id={
                "type": "string",
                "description": "Card on file id from square.list_cards; invoices are emailed if omitted.",
                "x-enum-from": "square.list_cards",
            },
            timezone={
                "type": "string",
                "description": "IANA timezone for billing dates, for example America/New_York.",
            },
            source={
                "type": "object",
                "description": "Source app info, for example name.",
            },
            monthly_billing_anchor_date={
                "type": "integer",
                "minimum": 1,
                "maximum": 31,
                "description": "Day of the month to bill on.",
            },
            phases={
                "type": "array",
                "items": {"type": "object"},
                "description": "Phase overrides with ordinal and order_template_id.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["location_id", "customer_id"],
    ),
    _write(
        "square.update_subscription",
        "Update subscription fields such as card_id or price override",
        _SUBSCRIPTION_BILLING_SCOPES,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            subscription={
                "type": "object",
                "description": "Sparse subscription with version and the fields to change.",
            },
        ),
        required=["subscription_id", "subscription"],
    ),
    _write(
        "square.cancel_subscription",
        "Schedule a subscription to cancel at the end of the current billing period",
        [SCOPE_SUBSCRIPTIONS_WRITE],
        destructive=True,
        properties=_props(subscription_id=_SUBSCRIPTION_ID),
        required=["subscription_id"],
    ),
    _write(
        "square.pause_subscription",
        "Schedule a pause for a subscription",
        _SUBSCRIPTION_BILLING_SCOPES,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            pause_effective_date={
                "type": "string",
                "description": f"{_DATE} the pause starts; next billing date if omitted.",
            },
            pause_cycle_duration={
                "type": "integer",
                "description": "Number of billing cycles to pause for.",
            },
            resume_effective_date={
                "type": "string",
                "description": f"{_DATE} to resume; use instead of pause_cycle_duration.",
            },
            resume_change_timing={
                "type": "string",
                "enum": ["IMMEDIATE", "END_OF_BILLING_CYCLE"],
                "description": "When the resume takes effect.",
            },
            pause_reason={
                "type": "string",
                "description": "Reason shown to the seller.",
            },
        ),
        required=["subscription_id"],
    ),
    _write(
        "square.resume_subscription",
        "Resume a paused or deactivated subscription",
        _SUBSCRIPTION_BILLING_SCOPES,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            resume_effective_date={
                "type": "string",
                "description": f"{_DATE} to resume billing.",
            },
            resume_change_timing={
                "type": "string",
                "enum": ["IMMEDIATE", "END_OF_BILLING_CYCLE"],
                "description": "When the resume takes effect.",
            },
        ),
        required=["subscription_id"],
    ),
    _write(
        "square.swap_subscription_plan",
        "Move a subscription to a different plan variation",
        _SUBSCRIPTION_BILLING_SCOPES,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            new_plan_variation_id={
                "type": "string",
                "description": "Target plan variation id from square.search_catalog_objects.",
            },
            phases={
                "type": "array",
                "items": {"type": "object"},
                "description": "Phase overrides with ordinal and order_template_id.",
            },
        ),
        required=["subscription_id", "new_plan_variation_id"],
    ),
    _write(
        "square.change_subscription_billing_anchor",
        "Change the day of the month a subscription bills on",
        _SUBSCRIPTION_PLAN_SCOPES,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            monthly_billing_anchor_date={
                "type": "integer",
                "minimum": 1,
                "maximum": 31,
                "description": "New day of the month to bill on.",
            },
            effective_date={
                "type": "string",
                "description": f"{_DATE} the change takes effect.",
            },
        ),
        required=["subscription_id", "monthly_billing_anchor_date"],
    ),
    _write(
        "square.delete_subscription_action",
        "Delete a scheduled action such as a pending pause or cancel",
        [SCOPE_SUBSCRIPTIONS_WRITE],
        destructive=True,
        properties=_props(
            subscription_id=_SUBSCRIPTION_ID,
            action_id={
                "type": "string",
                "description": "Action id from square.get_subscription with include actions.",
            },
        ),
        required=["subscription_id", "action_id"],
    ),
    _write(
        "square.bulk_swap_subscription_plan",
        "Move every subscription at a location from one plan variation to another",
        _SUBSCRIPTION_PLAN_SCOPES,
        properties=_props(
            location_id=_LOCATION_ID,
            old_plan_variation_id={
                "type": "string",
                "description": "Current plan variation id from square.search_catalog_objects.",
            },
            new_plan_variation_id={
                "type": "string",
                "description": "Target plan variation id from square.search_catalog_objects.",
            },
        ),
        required=["location_id", "old_plan_variation_id", "new_plan_variation_id"],
    ),
]

_GROUP_ID = {
    "type": "string",
    "description": "Customer group id from square.list_customer_groups.",
    "x-enum-from": "square.list_customer_groups",
}
_CUSTOMER_IDS = {
    "type": "array",
    "items": {"type": "string", "x-enum-from": "square.list_customers"},
    "minItems": 1,
    "maxItems": 100,
    "description": "Up to 100 customer ids from square.list_customers.",
}
_CUSTOMER_PROFILE = {
    "given_name": {"type": "string", "description": "First name."},
    "family_name": {"type": "string", "description": "Last name."},
    "company_name": {"type": "string", "description": "Business name."},
    "nickname": {"type": "string", "description": "Nickname."},
    "email_address": {"type": "string", "description": "Email address."},
    "address": {"type": "object", "description": "Square Address object."},
    "phone_number": {"type": "string", "description": "Phone number."},
    "reference_id": {"type": "string", "description": "Your own id for this customer."},
    "note": {"type": "string", "description": "Private note about the customer."},
    "birthday": {"type": "string", "description": "Birthday as YYYY-MM-DD or MM-DD."},
    "tax_ids": {"type": "object", "description": "Tax ids, for example eu_vat."},
}

CAPABILITIES += [
    # -- Customers ------------------------------------------------------------
    _read(
        "square.get_customer",
        "Fetch one customer profile by id",
        SCOPE_CUSTOMERS_READ,
        properties=_props(customer_id=_CUSTOMER_ID),
        required=["customer_id"],
    ),
    _read(
        "square.search_customers",
        "Search customers by email, phone, creation date, group or segment",
        SCOPE_CUSTOMERS_READ,
        properties=_props(
            query={
                "type": "object",
                "description": "CustomerQuery with filter and sort, for example filter.email_address.",
            },
            cursor=_CURSOR,
            limit=_limit(100),
            count={
                "type": "boolean",
                "description": "Also return the total number of matching customers.",
            },
        ),
    ),
    _write(
        "square.update_customer",
        "Update fields on a customer profile",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(
            customer_id=_CUSTOMER_ID,
            version={
                "type": "integer",
                "description": "Current customer version from square.get_customer.",
            },
            **_CUSTOMER_PROFILE,
        ),
        required=["customer_id"],
    ),
    _write(
        "square.delete_customer",
        "Delete a customer profile",
        [SCOPE_CUSTOMERS_WRITE],
        destructive=True,
        properties=_props(
            customer_id=_CUSTOMER_ID,
            version={
                "type": "integer",
                "description": "Current customer version from square.get_customer.",
            },
        ),
        required=["customer_id"],
    ),
    _write(
        "square.bulk_create_customers",
        "Create up to 100 customer profiles in one call",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(
            customers={
                "type": "object",
                "description": "Map of idempotency key to customer profile fields.",
                "additionalProperties": {"type": "object"},
            },
        ),
        required=["customers"],
    ),
    _write(
        "square.bulk_update_customers",
        "Update up to 100 customer profiles in one call",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(
            customers={
                "type": "object",
                "description": "Map of customer id to the profile fields to change.",
                "additionalProperties": {"type": "object"},
            },
        ),
        required=["customers"],
    ),
    _write(
        "square.bulk_delete_customers",
        "Delete up to 100 customer profiles in one call",
        [SCOPE_CUSTOMERS_WRITE],
        destructive=True,
        properties=_props(customer_ids=_CUSTOMER_IDS),
        required=["customer_ids"],
    ),
    _read(
        "square.bulk_get_customers",
        "Fetch up to 100 customer profiles by id in one call",
        SCOPE_CUSTOMERS_READ,
        properties=_props(customer_ids=_CUSTOMER_IDS),
        required=["customer_ids"],
    ),
    # -- Customer groups / segments -------------------------------------------
    _read(
        "square.list_customer_groups",
        "List customer groups",
        SCOPE_CUSTOMERS_READ,
        properties=_props(cursor=_CURSOR, limit=_limit(50)),
    ),
    _read(
        "square.get_customer_group",
        "Fetch one customer group by id",
        SCOPE_CUSTOMERS_READ,
        properties=_props(group_id=_GROUP_ID),
        required=["group_id"],
    ),
    _write(
        "square.create_customer_group",
        "Create a customer group",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(
            name={"type": "string", "description": "Name of the new group."},
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["name"],
    ),
    _write(
        "square.update_customer_group",
        "Rename a customer group",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(
            group_id=_GROUP_ID,
            name={"type": "string", "description": "New name for the group."},
        ),
        required=["group_id", "name"],
    ),
    _write(
        "square.delete_customer_group",
        "Delete a customer group; customers in it are kept",
        [SCOPE_CUSTOMERS_WRITE],
        destructive=True,
        properties=_props(group_id=_GROUP_ID),
        required=["group_id"],
    ),
    _write(
        "square.add_customer_to_group",
        "Add a customer to a customer group",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(customer_id=_CUSTOMER_ID, group_id=_GROUP_ID),
        required=["customer_id", "group_id"],
    ),
    _write(
        "square.remove_customer_from_group",
        "Remove a customer from a customer group",
        [SCOPE_CUSTOMERS_WRITE],
        properties=_props(customer_id=_CUSTOMER_ID, group_id=_GROUP_ID),
        required=["customer_id", "group_id"],
    ),
    _read(
        "square.list_customer_segments",
        "List Square-managed customer segments",
        SCOPE_CUSTOMERS_READ,
        properties=_props(cursor=_CURSOR, limit=_limit(50)),
    ),
    _read(
        "square.get_customer_segment",
        "Fetch one customer segment by id",
        SCOPE_CUSTOMERS_READ,
        properties=_props(
            segment_id={
                "type": "string",
                "description": "Segment id from square.list_customer_segments.",
                "x-enum-from": "square.list_customer_segments",
            },
        ),
        required=["segment_id"],
    ),
]

_CATALOG_OBJECT_ID = {
    "type": "string",
    "description": "Catalog object id from square.list_catalog.",
    "x-enum-from": "square.list_catalog",
}
_CATALOG_OBJECT_IDS = {
    "type": "array",
    "items": {"type": "string", "x-enum-from": "square.list_catalog"},
    "minItems": 1,
    "description": "Catalog object ids from square.list_catalog.",
}
_CATALOG_VERSION = {
    "type": "integer",
    "description": "Catalog version to read at; latest when omitted.",
}
_INCLUDE_RELATED = {
    "type": "boolean",
    "description": "Also return related objects such as categories, taxes and images.",
}
_INCLUDE_CATEGORY_PATH = {
    "type": "boolean",
    "description": "Include the path from each category up to its root category.",
}
_LOCATION_IDS = {
    "type": "array",
    "items": {"type": "string", "x-enum-from": "square.list_locations"},
    "description": "Location ids from square.list_locations.",
}
_INVENTORY_STATES = {
    "type": "array",
    "items": {"type": "string", "enum": _INVENTORY_STATE_VALUES},
    "description": "Inventory states to include, such as IN_STOCK or SOLD.",
}

CAPABILITIES += [
    # -- Catalog --------------------------------------------------------------
    _read(
        "square.list_catalog",
        "List catalog objects, optionally filtered by type",
        SCOPE_ITEMS_READ,
        properties=_props(
            cursor=_CURSOR,
            types={
                "type": "array",
                "items": {"type": "string"},
                "description": "Object types to return, such as ITEM, CATEGORY or TAX.",
            },
            catalog_version=_CATALOG_VERSION,
        ),
    ),
    _read(
        "square.get_catalog_object",
        "Fetch one catalog object, optionally with related objects",
        SCOPE_ITEMS_READ,
        properties=_props(
            object_id=_CATALOG_OBJECT_ID,
            include_related_objects=_INCLUDE_RELATED,
            catalog_version=_CATALOG_VERSION,
            include_category_path_to_root=_INCLUDE_CATEGORY_PATH,
        ),
        required=["object_id"],
    ),
    _read(
        "square.batch_get_catalog_objects",
        "Fetch several catalog objects by id in one call",
        SCOPE_ITEMS_READ,
        properties=_props(
            object_ids=_CATALOG_OBJECT_IDS,
            include_related_objects=_INCLUDE_RELATED,
            catalog_version=_CATALOG_VERSION,
            include_deleted_objects={
                "type": "boolean",
                "description": "Also return deleted objects.",
            },
            include_category_path_to_root=_INCLUDE_CATEGORY_PATH,
            include_options=_INCLUDE_OPTIONS,
        ),
        required=["object_ids"],
    ),
    _read(
        "square.search_catalog_objects",
        "Search catalog objects of any type with a CatalogQuery",
        SCOPE_ITEMS_READ,
        properties=_props(
            object_types={
                "type": "array",
                "items": {"type": "string", "enum": _CATALOG_OBJECT_TYPES},
                "description": "Object types to search, such as ITEM or SUBSCRIPTION_PLAN.",
            },
            query={
                "type": "object",
                "description": "CatalogQuery, for example text_query or exact_query.",
            },
            include_deleted_objects={
                "type": "boolean",
                "description": "Also return deleted objects.",
            },
            include_related_objects=_INCLUDE_RELATED,
            begin_time={
                "type": "string",
                "description": "RFC 3339; only objects changed after this time.",
            },
            include_category_path_to_root=_INCLUDE_CATEGORY_PATH,
            include_options=_INCLUDE_OPTIONS,
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
    ),
    _read(
        "square.get_catalog_info",
        "Fetch catalog API limits such as maximum batch sizes",
        SCOPE_ITEMS_READ,
        properties=_props(),
    ),
    _write(
        "square.upsert_catalog_object",
        "Create or update one catalog object such as an item or variation",
        [SCOPE_ITEMS_WRITE],
        properties=_props(
            object={
                "type": "object",
                "description": "CatalogObject; use an id starting with # to create a new one.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["object"],
    ),
    _write(
        "square.batch_upsert_catalog_objects",
        "Create or update many catalog objects in one call",
        [SCOPE_ITEMS_WRITE],
        properties=_props(
            batches={
                "type": "array",
                "items": {"type": "object"},
                "minItems": 1,
                "description": "Batches, each with an objects array of CatalogObjects.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["batches"],
    ),
    _write(
        "square.delete_catalog_object",
        "Delete a catalog object and its children, such as an item's variations",
        [SCOPE_ITEMS_WRITE],
        destructive=True,
        properties=_props(object_id=_CATALOG_OBJECT_ID),
        required=["object_id"],
    ),
    _write(
        "square.batch_delete_catalog_objects",
        "Delete several catalog objects and their children in one call",
        [SCOPE_ITEMS_WRITE],
        destructive=True,
        properties=_props(object_ids=_CATALOG_OBJECT_IDS),
        required=["object_ids"],
    ),
    _write(
        "square.update_item_taxes",
        "Enable or disable taxes on catalog items",
        [SCOPE_ITEMS_WRITE],
        properties=_props(
            item_ids=_CATALOG_OBJECT_IDS,
            taxes_to_enable={
                "type": "array",
                "items": {"type": "string"},
                "description": "Tax ids from square.list_catalog to turn on.",
            },
            taxes_to_disable={
                "type": "array",
                "items": {"type": "string"},
                "description": "Tax ids from square.list_catalog to turn off.",
            },
        ),
        required=["item_ids"],
    ),
    _write(
        "square.update_item_modifier_lists",
        "Enable or disable modifier lists on catalog items",
        [SCOPE_ITEMS_WRITE],
        properties=_props(
            item_ids=_CATALOG_OBJECT_IDS,
            modifier_lists_to_enable={
                "type": "array",
                "items": {"type": "string"},
                "description": "Modifier list ids from square.list_catalog to turn on.",
            },
            modifier_lists_to_disable={
                "type": "array",
                "items": {"type": "string"},
                "description": "Modifier list ids from square.list_catalog to turn off.",
            },
        ),
        required=["item_ids"],
    ),
    # -- Inventory ------------------------------------------------------------
    _read(
        "square.batch_retrieve_inventory_counts",
        "Fetch current inventory counts for items across locations",
        SCOPE_INVENTORY_READ,
        properties=_props(
            catalog_object_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_catalog"},
                "description": "Item variation ids from square.list_catalog.",
            },
            location_ids=_LOCATION_IDS,
            updated_after={
                "type": "string",
                "description": "RFC 3339; only counts changed after this time.",
            },
            states=_INVENTORY_STATES,
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
    ),
    _read(
        "square.get_inventory_count",
        "Fetch inventory counts for one item variation",
        SCOPE_INVENTORY_READ,
        properties=_props(
            catalog_object_id={
                "type": "string",
                "description": "Item variation id from square.list_catalog.",
                "x-enum-from": "square.list_catalog",
            },
            location_ids=_LOCATION_IDS,
            cursor=_CURSOR,
        ),
        required=["catalog_object_id"],
    ),
    _read(
        "square.batch_retrieve_inventory_changes",
        "List inventory adjustments and physical counts",
        SCOPE_INVENTORY_READ,
        properties=_props(
            catalog_object_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_catalog"},
                "description": "Item variation ids from square.list_catalog.",
            },
            location_ids=_LOCATION_IDS,
            types={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": ["PHYSICAL_COUNT", "ADJUSTMENT"],
                },
                "description": "Change types to include.",
            },
            states=_INVENTORY_STATES,
            updated_after={
                "type": "string",
                "description": "RFC 3339; only changes after this time.",
            },
            updated_before={
                "type": "string",
                "description": "RFC 3339; only changes before this time.",
            },
            reason_ids={
                "type": "array",
                "items": {"type": "object"},
                "description": "Adjustment reason ids, as {type, custom_reason_id}, to filter by.",
            },
            cursor=_CURSOR,
            limit=_limit(1000),
        ),
    ),
    _write(
        "square.batch_change_inventory",
        "Apply inventory adjustments or physical counts",
        [SCOPE_INVENTORY_WRITE],
        properties=_props(
            changes={
                "type": "array",
                "items": {"type": "object"},
                "minItems": 1,
                "maxItems": 100,
                "description": "InventoryChange objects with type plus adjustment or physical_count.",
            },
            ignore_unchanged_counts={
                "type": "boolean",
                "description": "Skip physical counts that match the current count.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["changes"],
    ),
    _read(
        "square.get_inventory_adjustment",
        "Fetch one inventory adjustment by id",
        SCOPE_INVENTORY_READ,
        properties=_props(
            adjustment_id={
                "type": "string",
                "description": "Adjustment id from square.batch_retrieve_inventory_changes.",
            },
        ),
        required=["adjustment_id"],
    ),
    _read(
        "square.get_inventory_physical_count",
        "Fetch one inventory physical count by id",
        SCOPE_INVENTORY_READ,
        properties=_props(
            physical_count_id={
                "type": "string",
                "description": "Physical count id from square.batch_retrieve_inventory_changes.",
            },
        ),
        required=["physical_count_id"],
    ),
]

_TERMINAL_DEVICE_ID = {
    "type": "string",
    "description": "Paired Terminal device_id from square.list_device_codes.",
}
_TERMINAL_STATUS = {
    "type": "string",
    "enum": ["PENDING", "IN_PROGRESS", "CANCEL_REQUESTED", "CANCELED", "COMPLETED"],
    "description": "Only requests in this status.",
}
_TERMINAL_QUERY = {
    "type": "object",
    "description": "Full query with filter and sort; overrides the filter fields above.",
}
_TERMINAL_CHECKOUT_ID = {
    "type": "string",
    "description": "Terminal checkout id from square.search_terminal_checkouts.",
    "x-enum-from": "square.search_terminal_checkouts",
}
_TERMINAL_REFUND_ID = {
    "type": "string",
    "description": "Terminal refund id from square.search_terminal_refunds.",
    "x-enum-from": "square.search_terminal_refunds",
}
_TERMINAL_ACTION_ID = {
    "type": "string",
    "description": "Terminal action id from square.search_terminal_actions.",
    "x-enum-from": "square.search_terminal_actions",
}


def _terminal_search_props(**extra: dict) -> dict:
    return _props(
        device_id=_TERMINAL_DEVICE_ID,
        status=_TERMINAL_STATUS,
        **extra,
        begin_time=_BEGIN_TIME,
        end_time=_END_TIME,
        sort_order=_SORT_ORDER,
        query=_TERMINAL_QUERY,
        cursor=_CURSOR,
        limit=_limit(100),
    )


CAPABILITIES += [
    # -- Terminal -------------------------------------------------------------
    _write(
        "square.create_terminal_checkout",
        "Send a checkout to a paired Square Terminal to collect payment (money mover)",
        [SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(
            checkout={
                "type": "object",
                "description": "TerminalCheckout with amount_money and device_options.device_id.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["checkout"],
    ),
    _read(
        "square.search_terminal_checkouts",
        "Search Terminal checkout requests by device, status or time",
        SCOPE_PAYMENTS_READ,
        properties=_terminal_search_props(),
    ),
    _read(
        "square.get_terminal_checkout",
        "Fetch one Terminal checkout request by id",
        SCOPE_PAYMENTS_READ,
        properties=_props(checkout_id=_TERMINAL_CHECKOUT_ID),
        required=["checkout_id"],
    ),
    _write(
        "square.cancel_terminal_checkout",
        "Cancel a Terminal checkout request that has not completed",
        [SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(checkout_id=_TERMINAL_CHECKOUT_ID),
        required=["checkout_id"],
    ),
    _write(
        "square.dismiss_terminal_checkout",
        "Dismiss a Terminal checkout request from the device screen",
        [],
        properties=_props(checkout_id=_TERMINAL_CHECKOUT_ID),
        required=["checkout_id"],
    ),
    _write(
        "square.create_terminal_refund",
        "Send an Interac refund to a paired Square Terminal (money mover)",
        [SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(
            refund={
                "type": "object",
                "description": "TerminalRefund with payment_id, amount_money, reason and device_id.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["refund"],
    ),
    _read(
        "square.search_terminal_refunds",
        "Search Terminal refund requests by device, status or time",
        SCOPE_PAYMENTS_READ,
        properties=_terminal_search_props(),
    ),
    _read(
        "square.get_terminal_refund",
        "Fetch one Terminal refund request by id",
        SCOPE_PAYMENTS_READ,
        properties=_props(terminal_refund_id=_TERMINAL_REFUND_ID),
        required=["terminal_refund_id"],
    ),
    _write(
        "square.cancel_terminal_refund",
        "Cancel a Terminal refund request that has not completed",
        [SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(terminal_refund_id=_TERMINAL_REFUND_ID),
        required=["terminal_refund_id"],
    ),
    _write(
        "square.dismiss_terminal_refund",
        "Dismiss a Terminal refund request from the device screen",
        [],
        properties=_props(terminal_refund_id=_TERMINAL_REFUND_ID),
        required=["terminal_refund_id"],
    ),
    _write(
        "square.create_terminal_action",
        "Show a prompt, signature, receipt or card-save flow on a Terminal",
        [SCOPE_PAYMENTS_WRITE],
        properties=_props(
            action={
                "type": "object",
                "description": "TerminalAction with device_id, type and the options for that type.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["action"],
    ),
    _read(
        "square.search_terminal_actions",
        "Search Terminal actions by device, status, type or time",
        SCOPE_PAYMENTS_READ,
        properties=_terminal_search_props(
            type={
                "type": "string",
                "description": "Only actions of this type, such as SIGNATURE or RECEIPT.",
            },
        ),
    ),
    _read(
        "square.get_terminal_action",
        "Fetch one Terminal action by id",
        SCOPE_PAYMENTS_READ,
        properties=_props(action_id=_TERMINAL_ACTION_ID),
        required=["action_id"],
    ),
    _write(
        "square.cancel_terminal_action",
        "Cancel a Terminal action that has not completed",
        [SCOPE_PAYMENTS_WRITE],
        destructive=True,
        properties=_props(action_id=_TERMINAL_ACTION_ID),
        required=["action_id"],
    ),
    _write(
        "square.dismiss_terminal_action",
        "Dismiss a Terminal action from the device screen",
        [],
        properties=_props(action_id=_TERMINAL_ACTION_ID),
        required=["action_id"],
    ),
    # -- Devices --------------------------------------------------------------
    _read(
        "square.list_devices",
        "List Square devices such as Terminals and registers",
        SCOPE_DEVICES_READ,
        properties=_props(
            location_id=_LOCATION_ID,
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.get_device",
        "Fetch one Square device with its components and status",
        SCOPE_DEVICES_READ,
        properties=_props(
            device_id={
                "type": "string",
                "description": "Device id from square.list_devices.",
                "x-enum-from": "square.list_devices",
            },
        ),
        required=["device_id"],
    ),
    _read(
        "square.list_device_codes",
        "List Terminal pairing codes and the devices they paired",
        SCOPE_DEVICE_CREDENTIAL_MANAGEMENT,
        properties=_props(
            location_id=_LOCATION_ID,
            product_type={
                "type": "string",
                "enum": ["TERMINAL_API"],
                "description": "Only codes for this product type.",
            },
            status={
                "type": "string",
                "enum": ["UNKNOWN", "UNPAIRED", "PAIRED", "EXPIRED"],
                "description": "Only codes in this status.",
            },
            cursor=_CURSOR,
        ),
    ),
    _read(
        "square.get_device_code",
        "Fetch one Terminal pairing code and its pairing status",
        SCOPE_DEVICE_CREDENTIAL_MANAGEMENT,
        properties=_props(
            device_code_id={
                "type": "string",
                "description": "Device code id from square.list_device_codes.",
                "x-enum-from": "square.list_device_codes",
            },
        ),
        required=["device_code_id"],
    ),
    _write(
        "square.create_device_code",
        "Create a pairing code that signs a Square Terminal into this account",
        [SCOPE_DEVICE_CREDENTIAL_MANAGEMENT],
        properties=_props(
            location_id=_LOCATION_ID,
            name={
                "type": "string",
                "description": "Label for the code, shown in the Square Dashboard.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
    ),
]

_GIFT_CARD_ID = {
    "type": "string",
    "description": "Gift card id from square.list_gift_cards.",
    "x-enum-from": "square.list_gift_cards",
}

CAPABILITIES += [
    # -- Gift cards -----------------------------------------------------------
    _read(
        "square.list_gift_cards",
        "List gift cards, optionally filtered by type, state or customer",
        SCOPE_GIFTCARDS_READ,
        properties=_props(
            type={
                "type": "string",
                "enum": ["PHYSICAL", "DIGITAL"],
                "description": "Only gift cards of this type.",
            },
            state={
                "type": "string",
                "enum": ["PENDING", "ACTIVE", "DEACTIVATED", "BLOCKED"],
                "description": "Only gift cards in this state.",
            },
            customer_id=_CUSTOMER_ID,
            cursor=_CURSOR,
            limit=_limit(200),
        ),
    ),
    _read(
        "square.get_gift_card",
        "Fetch one gift card with its balance",
        SCOPE_GIFTCARDS_READ,
        properties=_props(gift_card_id=_GIFT_CARD_ID),
        required=["gift_card_id"],
    ),
    _read(
        "square.get_gift_card_from_gan",
        "Look up a gift card by the account number printed on it",
        SCOPE_GIFTCARDS_READ,
        properties=_props(
            gan={
                "type": "string",
                "description": "Gift card account number (GAN) from the card itself.",
            },
        ),
        required=["gan"],
    ),
    _read(
        "square.get_gift_card_from_nonce",
        "Look up a gift card from a Web Payments SDK payment token",
        SCOPE_GIFTCARDS_READ,
        properties=_props(
            nonce={
                "type": "string",
                "description": "Payment token for the gift card from the Web Payments SDK.",
            },
        ),
        required=["nonce"],
    ),
    _write(
        "square.create_gift_card",
        "Create a digital or physical gift card (activate it separately)",
        [SCOPE_GIFTCARDS_WRITE],
        properties=_props(
            location_id=_LOCATION_ID,
            gift_card={
                "type": "object",
                "description": "GiftCard with type, plus gan_source and gan for custom numbers.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["location_id", "gift_card"],
    ),
    _write(
        "square.link_customer_to_gift_card",
        "Link a customer profile to a gift card",
        [SCOPE_GIFTCARDS_WRITE],
        properties=_props(gift_card_id=_GIFT_CARD_ID, customer_id=_CUSTOMER_ID),
        required=["gift_card_id", "customer_id"],
    ),
    _write(
        "square.unlink_customer_from_gift_card",
        "Unlink a customer profile from a gift card",
        [SCOPE_GIFTCARDS_WRITE],
        properties=_props(gift_card_id=_GIFT_CARD_ID, customer_id=_CUSTOMER_ID),
        required=["gift_card_id", "customer_id"],
    ),
    _read(
        "square.list_gift_card_activities",
        "List gift card activity such as loads, redemptions and adjustments",
        SCOPE_GIFTCARDS_READ,
        properties=_props(
            gift_card_id=_GIFT_CARD_ID,
            type={
                "type": "string",
                "description": "Only activities of this type, such as LOAD or REDEEM.",
            },
            location_id=_LOCATION_ID,
            begin_time=_BEGIN_TIME,
            end_time=_END_TIME,
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _write(
        "square.create_gift_card_activity",
        "Activate, load, redeem, adjust or block a gift card (money mover)",
        [SCOPE_GIFTCARDS_WRITE],
        destructive=True,
        properties=_props(
            gift_card_activity={
                "type": "object",
                "description": "GiftCardActivity with type, location_id, gift_card_id and details.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["gift_card_activity"],
    ),
]

_LOYALTY_ACCOUNT_ID = {
    "type": "string",
    "description": "Loyalty account id from square.search_loyalty_accounts.",
    "x-enum-from": "square.search_loyalty_accounts",
}
_LOYALTY_PROGRAM_ID = {
    "type": "string",
    "description": "Loyalty program id, or main for the seller's program.",
}
_LOYALTY_PROMOTION_ID = {
    "type": "string",
    "description": "Promotion id from square.list_loyalty_promotions.",
    "x-enum-from": "square.list_loyalty_promotions",
    "x-enum-from-args": {"program_id": "$param:program_id"},
    "x-enum-depends-on": ["program_id"],
    "x-enum-value-path": "$.loyalty_promotions[*].id",
    "x-enum-label-path": "$.loyalty_promotions[*].name",
}
_LOYALTY_REWARD_ID = {
    "type": "string",
    "description": "Reward id from square.search_loyalty_rewards.",
    "x-enum-from": "square.search_loyalty_rewards",
}
_LOYALTY_QUERY = {
    "type": "object",
    "description": "Full search query; overrides the filter fields above.",
}

CAPABILITIES += [
    # -- Loyalty --------------------------------------------------------------
    _write(
        "square.create_loyalty_account",
        "Enroll a buyer in the loyalty program by phone number",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            loyalty_account={
                "type": "object",
                "description": "LoyaltyAccount with program_id and a phone mapping.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["loyalty_account"],
    ),
    _read(
        "square.search_loyalty_accounts",
        "Search loyalty accounts by customer or phone mapping",
        SCOPE_LOYALTY_READ,
        properties=_props(
            customer_ids=_CUSTOMER_IDS,
            query={
                "type": "object",
                "description": "Full query with mappings or customer_ids; overrides customer_ids.",
            },
            cursor=_CURSOR,
            limit=_limit(200),
        ),
    ),
    _read(
        "square.get_loyalty_account",
        "Fetch one loyalty account with its point balance",
        SCOPE_LOYALTY_READ,
        properties=_props(account_id=_LOYALTY_ACCOUNT_ID),
        required=["account_id"],
    ),
    _write(
        "square.accumulate_loyalty_points",
        "Add points to a loyalty account for a purchase",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            account_id=_LOYALTY_ACCOUNT_ID,
            location_id=_LOCATION_ID,
            accumulate_points={
                "type": "object",
                "description": "Either order_id, or loyalty_program_id plus points.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["account_id", "location_id", "accumulate_points"],
    ),
    _write(
        "square.adjust_loyalty_points",
        "Manually add or remove points on a loyalty account",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            account_id=_LOYALTY_ACCOUNT_ID,
            adjust_points={
                "type": "object",
                "description": "Points to add (positive) or remove (negative), with a reason.",
            },
            allow_negative_balance={
                "type": "boolean",
                "description": "Allow the balance to go below zero.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["account_id", "adjust_points"],
    ),
    _read(
        "square.search_loyalty_events",
        "Search loyalty events such as points earned, redeemed or expired",
        SCOPE_LOYALTY_READ,
        properties=_props(
            query={
                "type": "object",
                "description": "LoyaltyEventQuery with a filter by account, type, date or location.",
            },
            cursor=_CURSOR,
            limit=_limit(30),
        ),
    ),
    _read(
        "square.get_loyalty_program",
        "Fetch the seller's loyalty program with its reward tiers",
        SCOPE_LOYALTY_READ,
        properties=_props(program_id=_LOYALTY_PROGRAM_ID),
        required=["program_id"],
    ),
    _read(
        "square.calculate_loyalty_points",
        "Calculate the points a purchase would earn",
        SCOPE_LOYALTY_READ,
        properties=_props(
            program_id=_LOYALTY_PROGRAM_ID,
            order_id=_ORDER_ID,
            transaction_amount_money=_money(
                "Purchase amount, used when there is no order"
            ),
            loyalty_account_id=_LOYALTY_ACCOUNT_ID,
        ),
        required=["program_id"],
    ),
    _read(
        "square.list_loyalty_promotions",
        "List promotions on a loyalty program",
        SCOPE_LOYALTY_READ,
        properties=_props(
            program_id=_LOYALTY_PROGRAM_ID,
            status={
                "type": "string",
                "enum": ["ACTIVE", "ENDED", "CANCELED", "SCHEDULED"],
                "description": "Only promotions in this status.",
            },
            cursor=_CURSOR,
            limit=_limit(30),
        ),
        required=["program_id"],
    ),
    _read(
        "square.get_loyalty_promotion",
        "Fetch one loyalty promotion",
        SCOPE_LOYALTY_READ,
        properties=_props(
            program_id=_LOYALTY_PROGRAM_ID, promotion_id=_LOYALTY_PROMOTION_ID
        ),
        required=["program_id", "promotion_id"],
    ),
    _write(
        "square.create_loyalty_promotion",
        "Create a promotion that awards extra points",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            program_id=_LOYALTY_PROGRAM_ID,
            loyalty_promotion={
                "type": "object",
                "description": "LoyaltyPromotion with name, incentive, available_time and trigger_limit.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["program_id", "loyalty_promotion"],
    ),
    _write(
        "square.cancel_loyalty_promotion",
        "Cancel an active or scheduled loyalty promotion",
        [SCOPE_LOYALTY_WRITE],
        destructive=True,
        properties=_props(
            program_id=_LOYALTY_PROGRAM_ID, promotion_id=_LOYALTY_PROMOTION_ID
        ),
        required=["program_id", "promotion_id"],
    ),
    _write(
        "square.create_loyalty_reward",
        "Reserve points on a loyalty account for a reward",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            reward={
                "type": "object",
                "description": "LoyaltyReward with loyalty_account_id, reward_tier_id and order_id.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["reward"],
    ),
    _read(
        "square.search_loyalty_rewards",
        "Search rewards issued to a loyalty account",
        SCOPE_LOYALTY_READ,
        properties=_props(
            loyalty_account_id=_LOYALTY_ACCOUNT_ID,
            status={
                "type": "string",
                "enum": ["ISSUED", "REDEEMED", "DELETED"],
                "description": "Only rewards in this status.",
            },
            query=_LOYALTY_QUERY,
            cursor=_CURSOR,
            limit=_limit(30),
        ),
    ),
    _read(
        "square.get_loyalty_reward",
        "Fetch one loyalty reward",
        SCOPE_LOYALTY_READ,
        properties=_props(reward_id=_LOYALTY_REWARD_ID),
        required=["reward_id"],
    ),
    _write(
        "square.delete_loyalty_reward",
        "Delete an issued reward and return its points to the account",
        [SCOPE_LOYALTY_WRITE],
        destructive=True,
        properties=_props(reward_id=_LOYALTY_REWARD_ID),
        required=["reward_id"],
    ),
    _write(
        "square.redeem_loyalty_reward",
        "Redeem an issued loyalty reward",
        [SCOPE_LOYALTY_WRITE],
        properties=_props(
            reward_id=_LOYALTY_REWARD_ID,
            location_id=_LOCATION_ID,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["reward_id", "location_id"],
    ),
]

_TEAM_MEMBER_ID = {
    "type": "string",
    "description": "Team member id from square.search_team_members.",
    "x-enum-from": "square.search_team_members",
}
_JOB_ID = {
    "type": "string",
    "description": "Job id from square.list_jobs.",
    "x-enum-from": "square.list_jobs",
}
_BREAK_TYPE_ID = {
    "type": "string",
    "description": "Break type id from square.list_break_types.",
    "x-enum-from": "square.list_break_types",
}
_TIMECARD_ID = {
    "type": "string",
    "description": "Timecard id from square.search_timecards.",
    "x-enum-from": "square.search_timecards",
}
_SCHEDULED_SHIFT_ID = {
    "type": "string",
    "description": "Scheduled shift id from square.search_scheduled_shifts.",
    "x-enum-from": "square.search_scheduled_shifts",
}
_NOTIFICATION_AUDIENCE = {
    "type": "string",
    "enum": ["ALL", "AFFECTED", "NONE"],
    "description": "Which team members Square notifies about the published schedule.",
}

CAPABILITIES += [
    # -- Team -----------------------------------------------------------------
    _read(
        "square.search_team_members",
        "Search team members by location, status or owner flag",
        SCOPE_EMPLOYEES_READ,
        properties=_props(
            location_ids=_LOCATION_IDS,
            status={
                "type": "string",
                "enum": ["ACTIVE", "INACTIVE"],
                "description": "Only team members in this status.",
            },
            is_owner={
                "type": "boolean",
                "description": "Only return the account owner.",
            },
            query={
                "type": "object",
                "description": "Full SearchTeamMembersQuery; overrides the filter fields above.",
            },
            cursor=_CURSOR,
            limit=_limit(200),
        ),
    ),
    _read(
        "square.get_team_member",
        "Fetch one team member",
        SCOPE_EMPLOYEES_READ,
        properties=_props(team_member_id=_TEAM_MEMBER_ID),
        required=["team_member_id"],
    ),
    _write(
        "square.create_team_member",
        "Add a team member to the seller account",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            team_member={
                "type": "object",
                "description": "TeamMember with given_name, family_name, email_address and assigned_locations.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["team_member"],
    ),
    _write(
        "square.update_team_member",
        "Update a team member's profile, status or locations",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            team_member_id=_TEAM_MEMBER_ID,
            team_member={
                "type": "object",
                "description": "TeamMember fields to change; omitted fields stay as they are.",
            },
        ),
        required=["team_member_id", "team_member"],
    ),
    _write(
        "square.bulk_create_team_members",
        "Add up to 25 team members in one call",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            team_members={
                "type": "object",
                "description": "Map of your idempotency key to {team_member: TeamMember}.",
            },
        ),
        required=["team_members"],
    ),
    _write(
        "square.bulk_update_team_members",
        "Update up to 25 team members in one call",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            team_members={
                "type": "object",
                "description": "Map of team member id to {team_member: TeamMember}.",
            },
        ),
        required=["team_members"],
    ),
    _read(
        "square.list_jobs",
        "List the job titles defined for the seller",
        SCOPE_EMPLOYEES_READ,
        properties=_props(cursor=_CURSOR),
    ),
    _read(
        "square.get_job",
        "Fetch one job title",
        SCOPE_EMPLOYEES_READ,
        properties=_props(job_id=_JOB_ID),
        required=["job_id"],
    ),
    _write(
        "square.create_job",
        "Create a job title that team members can be assigned to",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            job={
                "type": "object",
                "description": "Job with title, is_tip_eligible and other job fields.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["job"],
    ),
    _write(
        "square.update_job",
        "Rename a job or change whether it earns tips",
        [SCOPE_EMPLOYEES_WRITE],
        properties=_props(
            job_id=_JOB_ID,
            job={
                "type": "object",
                "description": "Job fields to change, with the current version.",
            },
        ),
        required=["job_id", "job"],
    ),
    _read(
        "square.get_wage_setting",
        "Fetch a team member's job assignments and pay rates",
        SCOPE_EMPLOYEES_READ,
        properties=_props(team_member_id=_TEAM_MEMBER_ID),
        required=["team_member_id"],
    ),
    _write(
        "square.update_wage_setting",
        "Replace a team member's job assignments and pay rates",
        [SCOPE_EMPLOYEES_WRITE],
        destructive=True,
        properties=_props(
            team_member_id=_TEAM_MEMBER_ID,
            wage_setting={
                "type": "object",
                "description": "WageSetting with job_assignments and is_overtime_exempt.",
            },
        ),
        required=["team_member_id", "wage_setting"],
    ),
    # -- Labor ----------------------------------------------------------------
    _read(
        "square.list_break_types",
        "List break types such as lunch or rest breaks",
        SCOPE_TIMECARDS_SETTINGS_READ,
        properties=_props(location_id=_LOCATION_ID, cursor=_CURSOR, limit=_limit(200)),
    ),
    _read(
        "square.get_break_type",
        "Fetch one break type",
        SCOPE_TIMECARDS_SETTINGS_READ,
        properties=_props(break_type_id=_BREAK_TYPE_ID),
        required=["break_type_id"],
    ),
    _write(
        "square.create_break_type",
        "Create a break type at a location",
        [SCOPE_TIMECARDS_SETTINGS_WRITE],
        properties=_props(
            break_type={
                "type": "object",
                "description": "BreakType with location_id, break_name, expected_duration and is_paid.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["break_type"],
    ),
    _write(
        "square.update_break_type",
        "Update a break type's name, length or paid flag",
        [SCOPE_TIMECARDS_SETTINGS_WRITE, SCOPE_TIMECARDS_SETTINGS_READ],
        properties=_props(
            break_type_id=_BREAK_TYPE_ID,
            break_type={
                "type": "object",
                "description": "Full BreakType with the current version.",
            },
        ),
        required=["break_type_id", "break_type"],
    ),
    _write(
        "square.delete_break_type",
        "Delete a break type",
        [SCOPE_TIMECARDS_SETTINGS_WRITE],
        destructive=True,
        properties=_props(break_type_id=_BREAK_TYPE_ID),
        required=["break_type_id"],
    ),
    _read(
        "square.list_team_member_wages",
        "List pay rates by team member and job",
        SCOPE_EMPLOYEES_READ,
        properties=_props(
            team_member_id=_TEAM_MEMBER_ID, cursor=_CURSOR, limit=_limit(200)
        ),
    ),
    _read(
        "square.get_team_member_wage",
        "Fetch one team member pay rate",
        SCOPE_EMPLOYEES_READ,
        properties=_props(
            wage_id={
                "type": "string",
                "description": "Wage id from square.list_team_member_wages.",
                "x-enum-from": "square.list_team_member_wages",
            },
        ),
        required=["wage_id"],
    ),
    _read(
        "square.list_workweek_configs",
        "List the workweek start settings used for overtime",
        SCOPE_TIMECARDS_SETTINGS_READ,
        properties=_props(cursor=_CURSOR, limit=_limit(200)),
    ),
    _write(
        "square.update_workweek_config",
        "Change the day and time the workweek starts",
        [SCOPE_TIMECARDS_SETTINGS_WRITE, SCOPE_TIMECARDS_SETTINGS_READ],
        properties=_props(
            workweek_config_id={
                "type": "string",
                "description": "Workweek config id from square.list_workweek_configs.",
                "x-enum-from": "square.list_workweek_configs",
            },
            workweek_config={
                "type": "object",
                "description": "WorkweekConfig with start_of_week, start_of_day_local_time and version.",
            },
        ),
        required=["workweek_config_id", "workweek_config"],
    ),
    _read(
        "square.search_timecards",
        "Search timecards by team member, location, status or work day",
        SCOPE_TIMECARDS_READ,
        properties=_props(
            query={
                "type": "object",
                "description": "TimecardQuery with filter (team_member_ids, workday, status) and sort.",
            },
            cursor=_CURSOR,
            limit=_limit(200),
        ),
    ),
    _read(
        "square.get_timecard",
        "Fetch one timecard with its breaks and wage",
        SCOPE_TIMECARDS_READ,
        properties=_props(timecard_id=_TIMECARD_ID),
        required=["timecard_id"],
    ),
    _write(
        "square.create_timecard",
        "Clock a team member in, or record a past timecard",
        [SCOPE_TIMECARDS_WRITE],
        properties=_props(
            timecard={
                "type": "object",
                "description": "Timecard with location_id, team_member_id, start_at and optional end_at.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["timecard"],
    ),
    _write(
        "square.update_timecard",
        "Edit a timecard, for example to clock out or add a break",
        [SCOPE_TIMECARDS_WRITE, SCOPE_TIMECARDS_READ],
        properties=_props(
            timecard_id=_TIMECARD_ID,
            timecard={
                "type": "object",
                "description": "Full Timecard with the current version.",
            },
        ),
        required=["timecard_id", "timecard"],
    ),
    _write(
        "square.delete_timecard",
        "Delete a timecard",
        [SCOPE_TIMECARDS_WRITE],
        destructive=True,
        properties=_props(timecard_id=_TIMECARD_ID),
        required=["timecard_id"],
    ),
    _read(
        "square.search_scheduled_shifts",
        "Search scheduled shifts by location, team member or time",
        SCOPE_TIMECARDS_READ,
        properties=_props(
            query={
                "type": "object",
                "description": "ScheduledShiftQuery with filter and sort.",
            },
            cursor=_CURSOR,
            limit=_limit(50),
        ),
    ),
    _read(
        "square.get_scheduled_shift",
        "Fetch one scheduled shift with draft and published details",
        SCOPE_TIMECARDS_READ,
        properties=_props(scheduled_shift_id=_SCHEDULED_SHIFT_ID),
        required=["scheduled_shift_id"],
    ),
    _write(
        "square.create_scheduled_shift",
        "Create a draft scheduled shift",
        [SCOPE_TIMECARDS_WRITE],
        properties=_props(
            scheduled_shift={
                "type": "object",
                "description": "ScheduledShift with draft_shift_details (location, times, team member).",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["scheduled_shift"],
    ),
    _write(
        "square.update_scheduled_shift",
        "Change the draft details of a scheduled shift",
        [SCOPE_TIMECARDS_WRITE],
        properties=_props(
            scheduled_shift_id=_SCHEDULED_SHIFT_ID,
            scheduled_shift={
                "type": "object",
                "description": "ScheduledShift with draft_shift_details and the current version.",
            },
        ),
        required=["scheduled_shift_id", "scheduled_shift"],
    ),
    _write(
        "square.publish_scheduled_shift",
        "Publish a scheduled shift so the team member can see it",
        [SCOPE_TIMECARDS_WRITE],
        properties=_props(
            scheduled_shift_id=_SCHEDULED_SHIFT_ID,
            version={
                "type": "integer",
                "description": "Current shift version from square.get_scheduled_shift.",
            },
            scheduled_shift_notification_audience=_NOTIFICATION_AUDIENCE,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["scheduled_shift_id"],
    ),
    _write(
        "square.bulk_publish_scheduled_shifts",
        "Publish up to 100 scheduled shifts in one call",
        [SCOPE_TIMECARDS_WRITE],
        properties=_props(
            scheduled_shifts={
                "type": "object",
                "description": "Map of scheduled shift id to {version} or an empty object.",
            },
            scheduled_shift_notification_audience=_NOTIFICATION_AUDIENCE,
        ),
        required=["scheduled_shifts"],
    ),
]

_BOOKINGS_READ = [SCOPE_APPOINTMENTS_READ, SCOPE_APPOINTMENTS_ALL_READ]
_BOOKINGS_WRITE = [SCOPE_APPOINTMENTS_WRITE, SCOPE_APPOINTMENTS_ALL_WRITE]
_BOOKING_ID = {
    "type": "string",
    "description": "Booking id from square.list_bookings.",
    "x-enum-from": "square.list_bookings",
}


CAPABILITIES += [
    # -- Bookings -------------------------------------------------------------
    _read(
        "square.list_bookings",
        "List bookings, optionally by customer, team member, location or time",
        _BOOKINGS_READ,
        properties=_props(
            customer_id=_CUSTOMER_ID,
            team_member_id=_TEAM_MEMBER_ID,
            location_id=_LOCATION_ID,
            start_at_min={
                "type": "string",
                "description": "RFC 3339; only bookings starting at or after this time.",
            },
            start_at_max={
                "type": "string",
                "description": "RFC 3339; only bookings starting before this time.",
            },
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.get_booking",
        "Fetch one booking",
        _BOOKINGS_READ,
        properties=_props(booking_id=_BOOKING_ID),
        required=["booking_id"],
    ),
    _read(
        "square.bulk_get_bookings",
        "Fetch several bookings by id in one call",
        _BOOKINGS_READ,
        properties=_props(
            booking_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_bookings"},
                "minItems": 1,
                "description": "Booking ids from square.list_bookings.",
            },
        ),
        required=["booking_ids"],
    ),
    _read(
        "square.search_booking_availability",
        "Find open booking slots for a service at a location",
        _BOOKINGS_READ,
        properties=_props(
            query={
                "type": "object",
                "description": "SearchAvailabilityQuery with filter.start_at_range and location_id.",
            },
        ),
        required=["query"],
    ),
    _write(
        "square.create_booking",
        "Book an appointment for a customer",
        _BOOKINGS_WRITE,
        properties=_props(
            booking={
                "type": "object",
                "description": "Booking with location_id, start_at, customer_id and appointment_segments.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["booking"],
    ),
    _write(
        "square.update_booking",
        "Reschedule or change a booking",
        _BOOKINGS_WRITE,
        properties=_props(
            booking_id=_BOOKING_ID,
            booking={
                "type": "object",
                "description": "Booking fields to change, with the current version.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["booking_id", "booking"],
    ),
    _write(
        "square.cancel_booking",
        "Cancel a booking",
        _BOOKINGS_WRITE,
        destructive=True,
        properties=_props(
            booking_id=_BOOKING_ID,
            booking_version={
                "type": "integer",
                "description": "Current booking version from square.get_booking.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["booking_id"],
    ),
    _read(
        "square.get_business_booking_profile",
        "Fetch the seller's booking settings such as cancellation policy",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(),
    ),
    _read(
        "square.list_location_booking_profiles",
        "List booking settings for each location",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(cursor=_CURSOR, limit=_limit(100)),
    ),
    _read(
        "square.get_location_booking_profile",
        "Fetch the booking settings of one location",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(location_id=_LOCATION_ID),
        required=["location_id"],
    ),
    _read(
        "square.list_team_member_booking_profiles",
        "List team members who can take bookings",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(
            bookable_only={
                "type": "boolean",
                "description": "Only team members who are bookable.",
            },
            location_id=_LOCATION_ID,
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.bulk_get_team_member_booking_profiles",
        "Fetch booking profiles for several team members",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(
            team_member_ids={
                "type": "array",
                "items": {
                    "type": "string",
                    "x-enum-from": "square.search_team_members",
                },
                "minItems": 1,
                "description": "Team member ids from square.search_team_members.",
            },
        ),
        required=["team_member_ids"],
    ),
    _read(
        "square.get_team_member_booking_profile",
        "Fetch one team member's booking profile",
        SCOPE_APPOINTMENTS_BUSINESS_SETTINGS_READ,
        properties=_props(team_member_id=_TEAM_MEMBER_ID),
        required=["team_member_id"],
    ),
]

_VENDOR_ID = {
    "type": "string",
    "description": "Vendor id from square.search_vendors.",
    "x-enum-from": "square.search_vendors",
}
_TRANSFER_ORDER_ID = {
    "type": "string",
    "description": "Transfer order id from square.search_transfer_orders.",
    "x-enum-from": "square.search_transfer_orders",
}
_TRANSFER_ORDER_VERSION = {
    "type": "integer",
    "description": "Current version from square.get_transfer_order, to guard against overwrites.",
}
_TRANSFER_SCOPES = [SCOPE_INVENTORY_WRITE, SCOPE_INVENTORY_READ]
_CUSTOM_REASON_ID = {
    "type": "string",
    "description": "Custom reason id from square.list_inventory_adjustment_reasons.",
}

CAPABILITIES += [
    # -- Vendors --------------------------------------------------------------
    _read(
        "square.search_vendors",
        "Search vendors (suppliers) by name or status",
        SCOPE_VENDOR_READ,
        properties=_props(
            name={
                "type": "array",
                "items": {"type": "string"},
                "description": "Vendor names to match.",
            },
            status={
                "type": "array",
                "items": {"type": "string", "enum": ["ACTIVE", "INACTIVE"]},
                "description": "Vendor statuses to include.",
            },
            sort_field={
                "type": "string",
                "enum": ["NAME", "CREATED_AT"],
                "description": "Field to sort by.",
            },
            sort_order=_SORT_ORDER,
            cursor=_CURSOR,
        ),
    ),
    _read(
        "square.get_vendor",
        "Fetch one vendor with its contacts",
        SCOPE_VENDOR_READ,
        properties=_props(vendor_id=_VENDOR_ID),
        required=["vendor_id"],
    ),
    _read(
        "square.bulk_get_vendors",
        "Fetch several vendors by id in one call",
        SCOPE_VENDOR_READ,
        properties=_props(
            vendor_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.search_vendors"},
                "minItems": 1,
                "description": "Vendor ids from square.search_vendors.",
            },
        ),
        required=["vendor_ids"],
    ),
    _write(
        "square.create_vendor",
        "Create a vendor (supplier)",
        [SCOPE_VENDOR_WRITE],
        properties=_props(
            vendor={
                "type": "object",
                "description": "Vendor with name, address, contacts and account_number.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["vendor"],
    ),
    _write(
        "square.update_vendor",
        "Update a vendor's details or status",
        [SCOPE_VENDOR_WRITE],
        properties=_props(
            vendor_id=_VENDOR_ID,
            vendor={
                "type": "object",
                "description": "Vendor fields to change, with the current version.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["vendor_id", "vendor"],
    ),
    _write(
        "square.bulk_create_vendors",
        "Create several vendors in one call",
        [SCOPE_VENDOR_WRITE],
        properties=_props(
            vendors={
                "type": "object",
                "description": "Map of your idempotency key to a Vendor object.",
            },
        ),
        required=["vendors"],
    ),
    _write(
        "square.bulk_update_vendors",
        "Update several vendors in one call",
        [SCOPE_VENDOR_WRITE],
        properties=_props(
            vendors={
                "type": "object",
                "description": "Map of vendor id to {vendor, idempotency_key}.",
            },
        ),
        required=["vendors"],
    ),
    # -- Transfer orders ------------------------------------------------------
    _read(
        "square.search_transfer_orders",
        "Search stock transfer orders between locations",
        SCOPE_INVENTORY_READ,
        properties=_props(
            source_location_ids=_LOCATION_IDS,
            destination_location_ids=_LOCATION_IDS,
            statuses={
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "DRAFT",
                        "STARTED",
                        "PARTIALLY_RECEIVED",
                        "COMPLETED",
                        "CANCELED",
                    ],
                },
                "description": "Transfer order statuses to include.",
            },
            query={
                "type": "object",
                "description": "Full TransferOrderQuery with filter and sort; overrides the fields above.",
            },
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.get_transfer_order",
        "Fetch one transfer order with its line items",
        SCOPE_INVENTORY_READ,
        properties=_props(transfer_order_id=_TRANSFER_ORDER_ID),
        required=["transfer_order_id"],
    ),
    _write(
        "square.create_transfer_order",
        "Create a draft transfer order to move stock between locations",
        _TRANSFER_SCOPES,
        properties=_props(
            transfer_order={
                "type": "object",
                "description": "TransferOrder with source and destination location ids and line_items.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["transfer_order"],
    ),
    _write(
        "square.update_transfer_order",
        "Change a draft or started transfer order",
        _TRANSFER_SCOPES,
        properties=_props(
            transfer_order_id=_TRANSFER_ORDER_ID,
            transfer_order={
                "type": "object",
                "description": "TransferOrder fields to change, such as line_items or notes.",
            },
            version=_TRANSFER_ORDER_VERSION,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["transfer_order_id", "transfer_order"],
    ),
    _write(
        "square.delete_transfer_order",
        "Delete a draft transfer order",
        [SCOPE_INVENTORY_WRITE],
        destructive=True,
        properties=_props(
            transfer_order_id=_TRANSFER_ORDER_ID, version=_TRANSFER_ORDER_VERSION
        ),
        required=["transfer_order_id"],
    ),
    _write(
        "square.start_transfer_order",
        "Start a transfer order and take its stock out of the source location",
        _TRANSFER_SCOPES,
        properties=_props(
            transfer_order_id=_TRANSFER_ORDER_ID,
            version=_TRANSFER_ORDER_VERSION,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["transfer_order_id"],
    ),
    _write(
        "square.receive_transfer_order",
        "Record stock received at the destination of a transfer order",
        _TRANSFER_SCOPES,
        properties=_props(
            transfer_order_id=_TRANSFER_ORDER_ID,
            receipt={
                "type": "object",
                "description": "Receipt with line_items giving received, damaged and canceled quantities.",
            },
            version=_TRANSFER_ORDER_VERSION,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["transfer_order_id", "receipt"],
    ),
    _write(
        "square.cancel_transfer_order",
        "Cancel a started transfer order and return unreceived stock",
        _TRANSFER_SCOPES,
        destructive=True,
        properties=_props(
            transfer_order_id=_TRANSFER_ORDER_ID,
            version=_TRANSFER_ORDER_VERSION,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["transfer_order_id"],
    ),
    # -- Inventory adjustment reasons ----------------------------------------
    _read(
        "square.list_inventory_adjustment_reasons",
        "List standard and custom reasons for inventory adjustments",
        SCOPE_INVENTORY_READ,
        properties=_props(
            include_deleted={
                "type": "boolean",
                "description": "Also return deleted custom reasons.",
            },
            include_system_codes={
                "type": "boolean",
                "description": "Also return reasons Square reserves for its own use.",
            },
        ),
    ),
    _read(
        "square.get_inventory_adjustment_reason",
        "Fetch one standard or custom inventory adjustment reason",
        SCOPE_INVENTORY_READ,
        properties=_props(
            custom_reason_id=_CUSTOM_REASON_ID,
            reason_type={
                "type": "string",
                "enum": _ADJUSTMENT_REASON_TYPES,
                "description": "Standard reason type such as DAMAGED, used when custom_reason_id is empty.",
            },
        ),
    ),
    _write(
        "square.create_inventory_adjustment_reason",
        "Create a custom inventory adjustment reason",
        [SCOPE_INVENTORY_WRITE],
        properties=_props(
            adjustment_reason={
                "type": "object",
                "description": "InventoryAdjustmentReason with name and direction.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["adjustment_reason"],
    ),
    _write(
        "square.update_inventory_adjustment_reason",
        "Rename a custom inventory adjustment reason",
        [SCOPE_INVENTORY_WRITE],
        properties=_props(
            custom_reason_id=_CUSTOM_REASON_ID,
            adjustment_reason={
                "type": "object",
                "description": "InventoryAdjustmentReason fields to change, such as name.",
            },
        ),
        required=["custom_reason_id", "adjustment_reason"],
    ),
    _write(
        "square.delete_inventory_adjustment_reason",
        "Soft delete a custom inventory adjustment reason",
        [SCOPE_INVENTORY_WRITE],
        destructive=True,
        properties=_props(custom_reason_id=_CUSTOM_REASON_ID),
        required=["custom_reason_id"],
    ),
    _write(
        "square.restore_inventory_adjustment_reason",
        "Restore a deleted custom inventory adjustment reason",
        [SCOPE_INVENTORY_WRITE],
        properties=_props(custom_reason_id=_CUSTOM_REASON_ID),
        required=["custom_reason_id"],
    ),
    _write(
        "square.update_inventory_adjustment",
        "Change the reason or details recorded on an inventory adjustment",
        [SCOPE_INVENTORY_WRITE],
        properties=_props(
            adjustment={
                "type": "object",
                "description": "InventoryAdjustment with id and the fields to change.",
            },
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["adjustment"],
    ),
]

_SITE_ID = {
    "type": "string",
    "description": "Square Online site id from square.list_sites.",
    "x-enum-from": "square.list_sites",
}

CAPABILITIES += [
    # -- Events ---------------------------------------------------------------
    _read(
        "square.search_events",
        "Search Square API events from the last 28 days",
        [],
        properties=_props(
            event_types={
                "type": "array",
                "items": {"type": "string"},
                "description": "Event types from square.list_event_types, such as payment.created.",
            },
            location_ids=_LOCATION_IDS,
            merchant_ids={
                "type": "array",
                "items": {"type": "string"},
                "description": "Merchant ids from square.list_merchants.",
            },
            begin_time=_BEGIN_TIME,
            end_time=_END_TIME,
            sort_order=_SORT_ORDER,
            query={
                "type": "object",
                "description": "Full SearchEventsQuery; overrides the filter fields above.",
            },
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.list_event_types",
        "List the event types Square can report",
        [],
        properties=_props(
            event_api_version={
                "type": "string",
                "description": "Square API version to list event types for, such as 2026-09-16.",
            },
        ),
    ),
    _write(
        "square.enable_events",
        "Start recording events so square.search_events can find them",
        [],
        properties=_props(),
    ),
    _write(
        "square.disable_events",
        "Stop recording events for square.search_events",
        [],
        properties=_props(),
    ),
    # -- Sites / snippets -----------------------------------------------------
    _read(
        "square.list_sites",
        "List the seller's Square Online sites",
        SCOPE_ONLINE_STORE_SITE_READ,
        properties=_props(),
    ),
    _read(
        "square.get_snippet",
        "Fetch the code snippet this app added to a Square Online site",
        SCOPE_ONLINE_STORE_SNIPPETS_READ,
        properties=_props(site_id=_SITE_ID),
        required=["site_id"],
    ),
    _write(
        "square.upsert_snippet",
        "Add or replace this app's code snippet in a Square Online site's head",
        [SCOPE_ONLINE_STORE_SNIPPETS_WRITE],
        properties=_props(
            site_id=_SITE_ID,
            content={
                "type": "string",
                "maxLength": 65535,
                "description": "HTML, script or style markup to inject into every page head.",
            },
        ),
        required=["site_id", "content"],
    ),
    _write(
        "square.delete_snippet",
        "Remove this app's code snippet from a Square Online site",
        [SCOPE_ONLINE_STORE_SNIPPETS_WRITE],
        destructive=True,
        properties=_props(site_id=_SITE_ID),
        required=["site_id"],
    ),
    # -- Channels -------------------------------------------------------------
    _read(
        "square.list_channels",
        "List sales channels such as locations, online sites and kiosks",
        SCOPE_CHANNELS_READ,
        properties=_props(
            reference_type={
                "type": "string",
                "enum": _CHANNEL_REFERENCE_TYPES,
                "description": "Only channels backed by this type, such as LOCATION or ONLINE_SITE.",
            },
            reference_id={
                "type": "string",
                "description": "Only channels backed by this location, site or app id.",
            },
            status={
                "type": "string",
                "enum": ["ACTIVE", "INACTIVE"],
                "description": "Only channels in this status.",
            },
            cursor=_CURSOR,
            limit=_limit(100),
        ),
    ),
    _read(
        "square.get_channel",
        "Fetch one sales channel",
        SCOPE_CHANNELS_READ,
        properties=_props(
            channel_id={
                "type": "string",
                "description": "Channel id from square.list_channels.",
                "x-enum-from": "square.list_channels",
            },
        ),
        required=["channel_id"],
    ),
    _read(
        "square.bulk_get_channels",
        "Fetch several sales channels by id in one call",
        SCOPE_CHANNELS_READ,
        properties=_props(
            channel_ids={
                "type": "array",
                "items": {"type": "string", "x-enum-from": "square.list_channels"},
                "minItems": 1,
                "description": "Channel ids from square.list_channels.",
            },
        ),
        required=["channel_ids"],
    ),
    # -- Bank account writes / Apple Pay ------------------------------------
    _write(
        "square.create_bank_account",
        "Save a buyer's bank account on file for ACH payments",
        [SCOPE_BANK_ACCOUNTS_WRITE],
        properties=_props(
            source_id={
                "type": "string",
                "description": "Bank account payment token from the Web Payments SDK ACH flow.",
            },
            customer_id=_CUSTOMER_ID,
            idempotency_key=_IDEMPOTENCY_KEY,
        ),
        required=["source_id"],
    ),
    _write(
        "square.disable_bank_account",
        "Disable a bank account on file so it can no longer be charged",
        [SCOPE_BANK_ACCOUNTS_WRITE],
        destructive=True,
        properties=_props(
            bank_account_id={
                "type": "string",
                "description": "Bank account id from square.list_bank_accounts.",
                "x-enum-from": "square.list_bank_accounts",
            },
        ),
        required=["bank_account_id"],
    ),
    _write(
        "square.register_apple_pay_domain",
        "Register a web domain for Apple Pay on the Web",
        [],
        properties=_props(
            domain_name={
                "type": "string",
                "description": "Domain hosting the Apple Pay verification file, like shop.example.com.",
            },
        ),
        required=["domain_name"],
    ),
]

_VISIBILITY_FILTER = {
    "type": "string",
    "enum": ["ALL", "READ", "READ_WRITE"],
    "description": "Only attributes this app can see (ALL) or read, or also write.",
}
_CUSTOM_ATTRIBUTE_KEY = {
    "type": "string",
    "description": "Definition key from the matching list_..._custom_attribute_definitions call.",
}
_CUSTOM_ATTRIBUTE_OWNERS = [
    (
        "location",
        "location",
        _LOCATION_ID,
        [SCOPE_MERCHANT_PROFILE_READ],
        [SCOPE_MERCHANT_PROFILE_WRITE],
        True,
        True,
    ),
    (
        "merchant",
        "merchant",
        {
            "type": "string",
            "description": "Merchant id from square.list_merchants.",
            "x-enum-from": "square.list_merchants",
        },
        [SCOPE_MERCHANT_PROFILE_READ],
        [SCOPE_MERCHANT_PROFILE_WRITE],
        True,
        True,
    ),
    (
        "order",
        "order",
        _ORDER_ID,
        [SCOPE_ORDERS_READ],
        [SCOPE_ORDERS_WRITE],
        True,
        True,
    ),
    (
        "customer",
        "customer profile",
        _CUSTOMER_ID,
        [SCOPE_CUSTOMERS_READ],
        [SCOPE_CUSTOMERS_WRITE],
        False,
        False,
    ),
    ("booking", "booking", _BOOKING_ID, _BOOKINGS_READ, _BOOKINGS_WRITE, True, False),
]


def _custom_attribute_capabilities(
    owner: str,
    noun: str,
    owner_id: dict,
    read: list[str],
    write: list[str],
    bulk_delete: bool,
    visibility: bool,
) -> list[dict]:
    owner_param = f"{owner}_id"
    filters = {"visibility_filter": _VISIBILITY_FILTER} if visibility else {}
    definition = {
        "type": "object",
        "description": "CustomAttributeDefinition with key, name, schema and visibility.",
    }
    values = {
        "type": "object",
        "description": f"Map of your request id to {{{owner_param}, custom_attribute}}.",
    }
    caps = [
        _read(
            f"square.list_{owner}_custom_attribute_definitions",
            f"List custom attribute definitions for {noun}s",
            read,
            properties=_props(**filters, cursor=_CURSOR, limit=_limit(100)),
        ),
        _read(
            f"square.get_{owner}_custom_attribute_definition",
            f"Fetch one {noun} custom attribute definition by key",
            read,
            properties=_props(
                key=_CUSTOM_ATTRIBUTE_KEY,
                version={
                    "type": "integer",
                    "description": "Fail unless the definition is at least this version.",
                },
            ),
            required=["key"],
        ),
        _write(
            f"square.create_{owner}_custom_attribute_definition",
            f"Define a new custom attribute for {noun}s",
            write,
            properties=_props(
                custom_attribute_definition=definition,
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            required=["custom_attribute_definition"],
        ),
        _write(
            f"square.update_{owner}_custom_attribute_definition",
            f"Change the name, schema or visibility of a {noun} custom attribute",
            write,
            properties=_props(
                key=_CUSTOM_ATTRIBUTE_KEY,
                custom_attribute_definition={
                    **definition,
                    "description": "Definition fields to change, with the current version.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            required=["key", "custom_attribute_definition"],
        ),
        _write(
            f"square.delete_{owner}_custom_attribute_definition",
            f"Delete a {noun} custom attribute definition and every value set for it",
            write,
            destructive=True,
            properties=_props(key=_CUSTOM_ATTRIBUTE_KEY),
            required=["key"],
        ),
        _read(
            f"square.list_{owner}_custom_attributes",
            f"List the custom attribute values set on one {noun}",
            read,
            properties=_props(
                **{owner_param: owner_id},
                **filters,
                with_definitions={
                    "type": "boolean",
                    "description": "Include each attribute's definition.",
                },
                cursor=_CURSOR,
                limit=_limit(100),
            ),
            required=[owner_param],
        ),
        _read(
            f"square.get_{owner}_custom_attribute",
            f"Fetch one custom attribute value set on a {noun}",
            read,
            properties=_props(
                **{owner_param: owner_id},
                key=_CUSTOM_ATTRIBUTE_KEY,
                with_definition={
                    "type": "boolean",
                    "description": "Include the attribute's definition.",
                },
                version={
                    "type": "integer",
                    "description": "Fail unless the value is at least this version.",
                },
            ),
            required=[owner_param, "key"],
        ),
        _write(
            f"square.upsert_{owner}_custom_attribute",
            f"Set a custom attribute value on a {noun}",
            write,
            properties=_props(
                **{owner_param: owner_id},
                key=_CUSTOM_ATTRIBUTE_KEY,
                custom_attribute={
                    "type": "object",
                    "description": "CustomAttribute with value, plus version to guard against overwrites.",
                },
                idempotency_key=_IDEMPOTENCY_KEY,
            ),
            required=[owner_param, "key", "custom_attribute"],
        ),
        _write(
            f"square.delete_{owner}_custom_attribute",
            f"Remove a custom attribute value from a {noun}",
            write,
            destructive=True,
            properties=_props(**{owner_param: owner_id}, key=_CUSTOM_ATTRIBUTE_KEY),
            required=[owner_param, "key"],
        ),
        _write(
            f"square.bulk_upsert_{owner}_custom_attributes",
            f"Set custom attribute values on many {noun}s in one call",
            write,
            properties=_props(values=values),
            required=["values"],
        ),
    ]
    if bulk_delete:
        caps.append(
            _write(
                f"square.bulk_delete_{owner}_custom_attributes",
                f"Remove custom attribute values from many {noun}s in one call",
                write,
                destructive=True,
                properties=_props(
                    values={
                        "type": "object",
                        "description": f"Map of your request id to {{{owner_param}, key}}.",
                    },
                ),
                required=["values"],
            )
        )
    return caps


for _owner in _CUSTOM_ATTRIBUTE_OWNERS:
    CAPABILITIES += _custom_attribute_capabilities(*_owner)


def _attach_scope_options() -> None:
    by_scope = {option["scope"]: option for option in _SCOPE_OPTIONS}
    for cap in CAPABILITIES:
        for scope in cap.get("required_scopes") or []:
            listed = by_scope[scope]["capabilities"]
            if cap["capability_id"] not in listed:
                listed.append(cap["capability_id"])


_attach_scope_options()

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
