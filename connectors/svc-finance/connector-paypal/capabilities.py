"""PayPal capability declarations.

PayPal's authorize endpoint uses Log in with PayPal — ``openid`` is required
on every authorize call; service-specific permissions are granted via
``https://uri.paypal.com/services/...`` URIs.
"""

SCOPE_OPENID = "openid"
SCOPE_REALTIME_PAYMENT = "https://uri.paypal.com/services/payments/realtimepayment"
SCOPE_REPORTING_READ = "https://uri.paypal.com/services/reporting/search/read"
SCOPE_PAYOUTS = "https://uri.paypal.com/payments/payouts"
SCOPE_PAYMENT = "https://uri.paypal.com/services/payments/payment"
SCOPE_AUTHCAPTURE = "https://uri.paypal.com/services/payments/payment/authcapture"
SCOPE_REFUND = "https://uri.paypal.com/services/payments/refund"
SCOPE_BALANCES_READ = "https://uri.paypal.com/services/reporting/balances/read"
SCOPE_NET_SUMMARY_READ = (
    "https://uri.paypal.com/services/reporting/dataapiserv/balance-net-activity/read"
)
SCOPE_DAILY_SUMMARY_READ = (
    "https://uri.paypal.com/services/reporting/dataapiserv/daily/read"
)
SCOPE_INVOICES_READ = "https://uri.paypal.com/services/invoicing/invoices/read"
SCOPE_INVOICES_WRITE = "https://uri.paypal.com/services/invoicing/invoices/readwrite"
SCOPE_SUBSCRIPTIONS = "https://uri.paypal.com/services/subscriptions"
SCOPE_DISPUTES_READ = "https://uri.paypal.com/services/disputes/read-seller"
SCOPE_DISPUTES_SELLER = "https://uri.paypal.com/services/disputes/update-seller"
SCOPE_DISPUTES_BUYER = "https://uri.paypal.com/services/disputes/update-buyer"
SCOPE_WEBHOOKS = "https://uri.paypal.com/services/applications/webhooks"
SCOPE_VAULT_READ = "https://uri.paypal.com/services/vault/payment-tokens/read"
SCOPE_VAULT_WRITE = "https://uri.paypal.com/services/vault/payment-tokens/readwrite"
SCOPE_TRACKERS_READ = "https://uri.paypal.com/services/shipping/trackers/read"
SCOPE_TRACKERS_WRITE = "https://uri.paypal.com/services/shipping/trackers/readwrite"
SCOPE_PAYMENT_LINKS_READ = (
    "https://uri.paypal.com/services/checkout/payment-resources/read"
)
SCOPE_PAYMENT_LINKS_WRITE = (
    "https://uri.paypal.com/services/checkout/payment-resources/readwrite"
)

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_OPENID,
        "label": "Identify your PayPal account (required)",
        "capabilities": [
            "paypal.create_order",
            "paypal.get_order",
            "paypal.capture_order",
            "paypal.list_transactions",
            "paypal.create_payout",
            "paypal.get_payout",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_REALTIME_PAYMENT,
        "label": "Create and capture PayPal orders",
        "capabilities": [
            "paypal.create_order",
            "paypal.get_order",
            "paypal.capture_order",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_REPORTING_READ,
        "label": "Read PayPal transactions",
        "capabilities": ["paypal.list_transactions"],
        "default": True,
    },
    {
        "scope": SCOPE_PAYOUTS,
        "label": "Send PayPal payouts (mass payments)",
        "capabilities": ["paypal.create_payout", "paypal.get_payout"],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENT,
        "label": "Update, authorize and track PayPal orders",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_AUTHCAPTURE,
        "label": "Capture, reauthorize and void authorized payments",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_REFUND,
        "label": "Refund captured PayPal payments",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_BALANCES_READ,
        "label": "Read PayPal account balances",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_NET_SUMMARY_READ,
        "label": "Read PayPal balance and net activity summaries",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_DAILY_SUMMARY_READ,
        "label": "Read PayPal daily activity summaries",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_INVOICES_READ,
        "label": "Read PayPal invoices and templates",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_INVOICES_WRITE,
        "label": "Create, send and manage PayPal invoices",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_SUBSCRIPTIONS,
        "label": "Manage PayPal catalog products, plans and subscriptions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_DISPUTES_READ,
        "label": "Read PayPal disputes (seller)",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_DISPUTES_SELLER,
        "label": "Respond to PayPal disputes as the seller",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_DISPUTES_BUYER,
        "label": "Respond to PayPal disputes as the buyer",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_WEBHOOKS,
        "label": "Manage PayPal webhooks and webhook events",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_VAULT_READ,
        "label": "Start saving payment methods (setup tokens)",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_VAULT_WRITE,
        "label": "Read, save and delete saved payment methods",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_TRACKERS_READ,
        "label": "Read shipment tracking on PayPal transactions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_TRACKERS_WRITE,
        "label": "Add and update shipment tracking on PayPal transactions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENT_LINKS_READ,
        "label": "Read PayPal payment links",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_PAYMENT_LINKS_WRITE,
        "label": "Create, edit and delete PayPal payment links",
        "capabilities": [],
        "default": False,
    },
]


def _env():
    return {"type": "string", "enum": ["sandbox", "live"], "default": "sandbox"}


def _p(type_, description, **extra):
    return {"type": type_, "description": description, **extra}


def _request_id():
    return _p(
        "string",
        "PayPal-Request-Id dedup token; UUID4 auto-generated when omitted.",
        maxLength=108,
    )


def _patch_operations(target):
    return {
        "type": "array",
        "minItems": 1,
        "description": f"JSON Patch operations to apply to the {target}.",
        "items": {
            "type": "object",
            "properties": {
                "op": _p(
                    "string",
                    "Patch operation.",
                    enum=["add", "replace", "remove", "move", "copy", "test"],
                ),
                "path": _p("string", "JSON pointer to the field, such as /name."),
                "value": {"description": "New value for add, replace or test."},
                "from": _p("string", "Source JSON pointer for move or copy."),
            },
            "required": ["op", "path"],
        },
    }


def _cap(capability_id, description, properties, required=(), scope=None, **extra):
    return {
        "capability_id": capability_id,
        "provider": "paypal",
        "description": description,
        **extra,
        "parameter_schema": {
            "type": "object",
            "properties": {**properties, "environment": _env()},
            "required": list(required),
        },
        "required_scopes": [scope] if scope else [],
        "scope_options": _SCOPE_OPTIONS,
    }


_ORDER_ID = _p("string", "Order ID returned by create_order.")
_AUTHORIZATION_ID = _p(
    "string", "Authorization ID from the order's purchase_units payments."
)
_CAPTURE_ID = _p("string", "Capture ID from the order's purchase_units payments.")
_AMOUNT = _p(["number", "string"], "Amount as a decimal, such as 10.00.")
_CURRENCY = _p("string", "Three-letter ISO 4217 currency code.", default="USD")
_PAGE = _p("integer", "Page number to return, starting at 1.", minimum=1)
_TOTAL_REQUIRED = _p("boolean", "Include total_items and total_pages in the response.")
_INVOICE_ID = _p(
    "string",
    "Invoice ID from list_invoices.",
    **{"x-enum-from": "paypal.list_invoices"},
)
_TEMPLATE_ID = _p(
    "string",
    "Template ID from list_invoice_templates.",
    **{"x-enum-from": "paypal.list_invoice_templates"},
)
_INVOICE_BODY = {
    "invoicer": _p(
        "object", "Invoicer business info; defaults to your PayPal profile."
    ),
    "primary_recipients": _p("array", "Billing and shipping info for each recipient."),
    "additional_recipients": _p("array", "Extra emails to copy, as {email_address}."),
    "items": _p("array", "Line items with name, quantity and unit_amount."),
    "configuration": _p("object", "Partial payment, tip and tax settings."),
    "amount": _p("object", "Invoice-level discounts and shipping breakdown."),
}
_NOTIFY = {
    "subject": _p("string", "Email subject for the recipient."),
    "note": _p("string", "Short note included in the email."),
    "send_to_invoicer": _p("boolean", "Send a copy of the email to you."),
    "send_to_recipient": _p("boolean", "Email the recipient; defaults to true."),
    "additional_recipients": _p("array", "Extra email addresses to notify."),
}
_DATE_RANGE = {
    "type": "object",
    "description": "Date range as {start, end} in YYYY-MM-DD.",
    "properties": {"start": {"type": "string"}, "end": {"type": "string"}},
}
_TEMPLATE_BODY = {
    "name": _p("string", "Template name, unique within your account."),
    "default_template": _p("boolean", "Make this the default template."),
    "template_info": _p("object", "Invoice defaults: detail, invoicer, items, amount."),
    "settings": _p("object", "Which template fields and item columns to show."),
    "unit_of_measure": _p(
        "string", "Unit for line items.", enum=["QUANTITY", "HOURS", "AMOUNT"]
    ),
}
_PRODUCT_ID = _p(
    "string",
    "Product ID from list_products.",
    **{"x-enum-from": "paypal.list_products"},
)
_PLAN_ID = _p(
    "string", "Plan ID from list_plans.", **{"x-enum-from": "paypal.list_plans"}
)
_SUBSCRIPTION_ID = _p(
    "string",
    "Subscription ID from list_subscriptions.",
    **{"x-enum-from": "paypal.list_subscriptions"},
)
_OPTIONAL_REQUEST_ID = _p(
    "string", "Optional PayPal-Request-Id dedup token.", maxLength=108
)
_DISPUTE_ID = _p(
    "string",
    "Dispute ID from list_disputes.",
    **{"x-enum-from": "paypal.list_disputes"},
)
_EVIDENCES = {
    "type": "array",
    "minItems": 1,
    "description": "Evidence entries; file attachments are not supported.",
    "items": {
        "type": "object",
        "properties": {
            "evidence_type": _p(
                "string", "Evidence type, such as PROOF_OF_FULFILLMENT or OTHER."
            ),
            "evidence_info": _p(
                "object", "Proof details as {tracking_info: [...], refund_ids: [...]}."
            ),
            "notes": _p("string", "Notes that explain the evidence."),
        },
        "required": ["evidence_type"],
    },
}
_RETURN_ADDRESS = _p("object", "Address where the buyer should return the item.")
_WEBHOOK_ID = _p(
    "string",
    "Webhook ID from list_webhooks.",
    **{"x-enum-from": "paypal.list_webhooks"},
)
_EVENT_ID = _p(
    "string",
    "Webhook event ID from list_webhook_events.",
    **{"x-enum-from": "paypal.list_webhook_events"},
)
_LOOKUP_ID = _p(
    "string",
    "Webhook lookup ID from list_webhook_lookups.",
    **{"x-enum-from": "paypal.list_webhook_lookups"},
)
_PAYMENT_TOKEN_ID = _p("string", "Payment token ID from list_payment_tokens.")
_SETUP_TOKEN_ID = _p("string", "Setup token ID returned by create_setup_token.")
_VAULT_CUSTOMER = _p(
    "object", "Customer as {id, merchant_customer_id}; omit to create one."
)
_TRACKER_STATUS = _p(
    "string",
    "Shipment status.",
    enum=["SHIPPED", "ON_HOLD", "DELIVERED", "CANCELLED", "LOCAL_PICKUP"],
)
_TRACKER_BODY = {
    "transaction_id": _p("string", "PayPal transaction ID, from list_transactions."),
    "tracking_number": _p("string", "Carrier tracking number."),
    "status": _TRACKER_STATUS,
    "carrier": _p("string", "Carrier code, such as FEDEX or USPS, or OTHER."),
    "carrier_name_other": _p("string", "Carrier name when carrier is OTHER."),
    "tracking_number_type": _p(
        "string",
        "Tracking number kind.",
        enum=["CARRIER_PROVIDED", "E2E_PARTNER_PROVIDED"],
    ),
    "tracking_url": _p("string", "Carrier tracking page URL."),
    "shipment_date": _p("string", "Ship date in YYYY-MM-DD."),
    "notify_buyer": _p("boolean", "Email the buyer about the shipment."),
}
_INVOICE_METHOD = _p(
    "string",
    "How the money moved outside PayPal.",
    enum=[
        "BANK_TRANSFER",
        "CASH",
        "CHECK",
        "CREDIT_CARD",
        "DEBIT_CARD",
        "PAYPAL",
        "WIRE_TRANSFER",
        "OTHER",
    ],
)


CAPABILITIES = [
    {
        "capability_id": "paypal.create_order",
        "provider": "paypal",
        "description": "Create an Orders v2 order",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": ["CAPTURE", "AUTHORIZE"],
                    "default": "CAPTURE",
                },
                "amount": {
                    "type": ["number", "string"],
                    "description": "Convenience: single purchase unit",
                },
                "currency_code": {"type": "string", "default": "USD"},
                "purchase_units": {"type": "array"},
                "application_context": {"type": "object"},
                "payment_source": {"type": "object"},
                "request_id": {"type": "string"},
                "environment": _env(),
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "paypal.get_order",
        "provider": "paypal",
        "description": "Fetch an order",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "paypal.capture_order",
        "provider": "paypal",
        "description": "Capture an APPROVED order (intent=CAPTURE)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "request_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["order_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "paypal.list_transactions",
        "provider": "paypal",
        "description": "List transactions in a date range",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "ISO 8601"},
                "end_date": {"type": "string", "description": "ISO 8601"},
                "transaction_id": {"type": "string"},
                "transaction_type": {"type": "string"},
                "fields": {"type": "string", "default": "all"},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "page": _p(
                    "integer",
                    "Page to return, starting at 1; see total_pages.",
                    minimum=1,
                ),
                "transaction_status": _p(
                    "string",
                    "Status code: D denied, P pending, S success, V reversed.",
                    enum=["D", "P", "S", "V"],
                ),
                "transaction_amount": _p(
                    "string",
                    "Gross amount range in minor units, such as [500 TO 1005] for 5.00 to 10.05.",
                ),
                "transaction_currency": _p(
                    "string", "Three-letter ISO 4217 currency code to filter by."
                ),
                "payment_instrument_type": _p(
                    "string",
                    "Card type to filter by.",
                    enum=["CREDITCARD", "DEBITCARD"],
                ),
                "store_id": _p("string", "Store ID set on the transactions."),
                "terminal_id": _p("string", "Terminal ID set on the transactions."),
                "balance_affecting_records_only": _p(
                    "string",
                    "Y returns only balance-affecting rows (default); N returns all.",
                    enum=["Y", "N"],
                ),
                "environment": _env(),
            },
            "required": ["start_date", "end_date"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "paypal.create_payout",
        "provider": "paypal",
        "description": "Send a batch of payouts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sender_batch_id": {"type": "string"},
                "email_subject": {"type": "string"},
                "email_message": {"type": "string"},
                "items": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "recipient_type": {
                                "type": "string",
                                "enum": ["EMAIL", "PHONE", "PAYPAL_ID"],
                            },
                            "amount": {"type": ["number", "string"]},
                            "currency": {"type": "string", "default": "USD"},
                            "receiver": {"type": "string"},
                            "note": {"type": "string"},
                            "sender_item_id": {"type": "string"},
                        },
                        "required": ["amount", "receiver"],
                    },
                },
                "environment": _env(),
            },
            "required": ["items"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "paypal.get_payout",
        "provider": "paypal",
        "description": "Fetch a payout batch by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "batch_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["batch_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]


CAPABILITIES += [
    _cap(
        "paypal.update_order",
        "Update an order that is not yet captured or authorized",
        {
            "order_id": _ORDER_ID,
            "operations": _patch_operations("order"),
        },
        required=["order_id", "operations"],
        scope=SCOPE_PAYMENT,
        destructive=True,
    ),
    _cap(
        "paypal.confirm_order_payment_source",
        "Attach and confirm a payment source on an order",
        {
            "order_id": _ORDER_ID,
            "payment_source": _p(
                "object", "Payment source object as defined by Orders v2."
            ),
            "processing_instruction": _p(
                "string", "Optional processing instruction, such as ORDER_COMPLETE."
            ),
            "application_context": _p(
                "object", "Optional checkout experience settings for the payer."
            ),
        },
        required=["order_id", "payment_source"],
        scope=SCOPE_PAYMENT,
        destructive=True,
    ),
    _cap(
        "paypal.authorize_order",
        "Authorize payment for an APPROVED order (intent=AUTHORIZE)",
        {
            "order_id": _ORDER_ID,
            "payment_source": _p(
                "object", "Optional payment source when the payer did not approve one."
            ),
            "request_id": _request_id(),
        },
        required=["order_id", "request_id"],
        scope=SCOPE_PAYMENT,
        destructive=True,
    ),
    _cap(
        "paypal.add_order_tracking",
        "Add shipment tracking to a captured order",
        {
            "order_id": _ORDER_ID,
            "capture_id": _CAPTURE_ID,
            "tracking_number": _p("string", "Carrier tracking number."),
            "carrier": _p("string", "Carrier code, such as FEDEX or USPS, or OTHER."),
            "carrier_name_other": _p("string", "Carrier name when carrier is OTHER."),
            "notify_payer": _p("boolean", "Email the payer about the shipment."),
            "items": _p("array", "Optional line items included in the shipment."),
        },
        required=["order_id", "capture_id", "tracking_number", "carrier"],
        scope=SCOPE_PAYMENT,
        destructive=True,
    ),
    _cap(
        "paypal.update_order_tracker",
        "Update or cancel a tracker on an order",
        {
            "order_id": _ORDER_ID,
            "tracker_id": _p("string", "Tracker ID returned by add_order_tracking."),
            "operations": _patch_operations("tracker"),
        },
        required=["order_id", "tracker_id", "operations"],
        scope=SCOPE_PAYMENT,
        destructive=True,
    ),
    _cap(
        "paypal.get_authorization",
        "Fetch an authorized payment",
        {"authorization_id": _AUTHORIZATION_ID},
        required=["authorization_id"],
        scope=SCOPE_AUTHCAPTURE,
    ),
    _cap(
        "paypal.capture_authorization",
        "Capture an authorized payment",
        {
            "authorization_id": _AUTHORIZATION_ID,
            "amount": _p(
                ["number", "string"], "Amount to capture; omit to capture in full."
            ),
            "currency_code": _CURRENCY,
            "final_capture": _p(
                "boolean", "Set false to keep the authorization open for more captures."
            ),
            "invoice_id": _p("string", "Your invoice number for this capture."),
            "note_to_payer": _p("string", "Note shown to the payer."),
            "soft_descriptor": _p("string", "Text on the payer's card statement."),
            "request_id": _request_id(),
        },
        required=["authorization_id", "request_id"],
        scope=SCOPE_AUTHCAPTURE,
        destructive=True,
    ),
    _cap(
        "paypal.reauthorize_authorization",
        "Reauthorize an authorized payment after the honor period",
        {
            "authorization_id": _AUTHORIZATION_ID,
            "amount": _p(
                ["number", "string"], "Amount to reauthorize; omit for the original."
            ),
            "currency_code": _CURRENCY,
            "request_id": _request_id(),
        },
        required=["authorization_id", "request_id"],
        scope=SCOPE_AUTHCAPTURE,
        destructive=True,
    ),
    _cap(
        "paypal.void_authorization",
        "Void an authorized payment so it can no longer be captured",
        {
            "authorization_id": _AUTHORIZATION_ID,
            "request_id": _request_id(),
        },
        required=["authorization_id", "request_id"],
        scope=SCOPE_AUTHCAPTURE,
        destructive=True,
    ),
    _cap(
        "paypal.get_capture",
        "Fetch a captured payment",
        {"capture_id": _CAPTURE_ID},
        required=["capture_id"],
        scope=SCOPE_AUTHCAPTURE,
    ),
    _cap(
        "paypal.refund_capture",
        "Refund a captured payment in full or in part",
        {
            "capture_id": _CAPTURE_ID,
            "amount": _p(
                ["number", "string"], "Amount to refund; omit to refund in full."
            ),
            "currency_code": _CURRENCY,
            "invoice_id": _p("string", "Your invoice number for this refund."),
            "custom_id": _p("string", "Your reference ID for this refund."),
            "note_to_payer": _p("string", "Reason for the refund shown to the payer."),
            "request_id": _request_id(),
        },
        required=["capture_id", "request_id"],
        scope=SCOPE_REFUND,
        destructive=True,
    ),
    _cap(
        "paypal.get_refund",
        "Fetch a refund",
        {"refund_id": _p("string", "Refund ID returned by refund_capture.")},
        required=["refund_id"],
        scope=SCOPE_REFUND,
    ),
    _cap(
        "paypal.get_payout_item",
        "Fetch a single payout item",
        {
            "payout_item_id": _p(
                "string", "Payout item ID from the items of get_payout."
            )
        },
        required=["payout_item_id"],
        scope=SCOPE_PAYOUTS,
    ),
    _cap(
        "paypal.cancel_payout_item",
        "Cancel an unclaimed payout item and return the funds",
        {
            "payout_item_id": _p(
                "string", "Payout item ID from the items of get_payout."
            )
        },
        required=["payout_item_id"],
        scope=SCOPE_PAYOUTS,
        destructive=True,
    ),
    _cap(
        "paypal.get_balances",
        "List account balances by currency",
        {
            "as_of_time": _p("string", "ISO 8601 time to report balances at."),
            "currency_code": _p("string", "Three-letter currency code to filter by."),
        },
        scope=SCOPE_BALANCES_READ,
    ),
    _cap(
        "paypal.get_balance_net_summary",
        "Summarize opening and closing balances and net activity for a date range",
        {
            "from_date": _p("string", "Start date in YYYY-MM-DD."),
            "to_date": _p("string", "End date in YYYY-MM-DD."),
            "locale": _p(
                "string", "Locale for labels, such as en_US.", default="en_US"
            ),
        },
        required=["from_date", "to_date"],
        scope=SCOPE_NET_SUMMARY_READ,
    ),
    _cap(
        "paypal.get_daily_summary",
        "Summarize activity per day and currency for a date range",
        {
            "from_date": _p("string", "Start date in YYYY-MM-DD."),
            "to_date": _p("string", "End date in YYYY-MM-DD."),
            "locale": _p(
                "string", "Locale for labels, such as en_US.", default="en_US"
            ),
        },
        required=["from_date", "to_date"],
        scope=SCOPE_DAILY_SUMMARY_READ,
    ),
    _cap(
        "paypal.get_userinfo",
        "Fetch the connected PayPal account's profile",
        {},
        scope=SCOPE_OPENID,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.list_invoices",
        "List invoices page by page, with optional totals",
        {
            "page": _PAGE,
            "page_size": _p("integer", "Invoices per page.", minimum=1, maximum=100),
            "total_required": _TOTAL_REQUIRED,
            "fields": _p("string", "Comma-separated fields to return, such as amount."),
        },
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.search_invoices",
        "Search invoices by recipient, status, amount or dates",
        {
            "recipient_email": _p("string", "Recipient email address."),
            "recipient_first_name": _p("string", "Recipient first name."),
            "recipient_last_name": _p("string", "Recipient last name."),
            "recipient_business_name": _p("string", "Recipient business name."),
            "invoice_number": _p("string", "Invoice number you assigned."),
            "status": {
                "type": "array",
                "description": "Invoice statuses to match, such as SENT or PAID.",
                "items": {"type": "string"},
            },
            "reference": _p("string", "Reference text on the invoice."),
            "currency_code": _p("string", "Three-letter currency code."),
            "memo": _p("string", "Memo text on the invoice."),
            "archived": _p("boolean", "Match archived or unarchived invoices."),
            "fields": {
                "type": "array",
                "description": "Fields to include in each result.",
                "items": {"type": "string"},
            },
            "total_amount_range": {
                "type": "object",
                "description": "Range as {lower_amount, upper_amount} money objects.",
            },
            "invoice_date_range": _DATE_RANGE,
            "due_date_range": _DATE_RANGE,
            "payment_date_range": _DATE_RANGE,
            "creation_date_range": _DATE_RANGE,
            "page": _PAGE,
            "page_size": _p("integer", "Invoices per page.", minimum=1, maximum=100),
            "total_required": _TOTAL_REQUIRED,
        },
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.get_invoice",
        "Fetch an invoice",
        {"invoice_id": _INVOICE_ID},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.create_invoice",
        "Create a draft invoice",
        {
            "detail": _p(
                "object", "Invoice detail: currency_code, invoice_number, note."
            ),
            **_INVOICE_BODY,
        },
        required=["detail"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.update_invoice",
        "Replace an invoice with a full new version",
        {
            "invoice_id": _INVOICE_ID,
            "detail": _p("object", "Full invoice detail; replaces the current one."),
            **_INVOICE_BODY,
            "send_to_recipient": _p("boolean", "Email the recipient about the update."),
            "send_to_invoicer": _p("boolean", "Email you a copy of the update."),
        },
        required=["invoice_id", "detail"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_invoice",
        "Delete a draft or scheduled invoice",
        {"invoice_id": _INVOICE_ID},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.send_invoice",
        "Send a draft invoice to its recipients",
        {"invoice_id": _INVOICE_ID, **_NOTIFY},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.remind_invoice",
        "Send a payment reminder for an invoice",
        {"invoice_id": _INVOICE_ID, **_NOTIFY},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.cancel_invoice",
        "Cancel a sent invoice",
        {"invoice_id": _INVOICE_ID, **_NOTIFY},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.record_invoice_payment",
        "Record a payment received outside PayPal on an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "method": _INVOICE_METHOD,
            "payment_date": _p("string", "Payment date in YYYY-MM-DD."),
            "amount": _p(["number", "string"], "Amount paid; omit for the full due."),
            "currency_code": _CURRENCY,
            "note": _p("string", "Note about the payment."),
            "payment_id": _p("string", "Your reference for the payment."),
        },
        required=["invoice_id", "method"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_invoice_payment",
        "Delete an external payment recorded on an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "transaction_id": _p(
                "string", "Payment transaction ID from the invoice's payments."
            ),
        },
        required=["invoice_id", "transaction_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.record_invoice_refund",
        "Record a refund made outside PayPal on an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "method": _INVOICE_METHOD,
            "refund_date": _p("string", "Refund date in YYYY-MM-DD."),
            "amount": _p(["number", "string"], "Amount refunded."),
            "currency_code": _CURRENCY,
        },
        required=["invoice_id", "method"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_invoice_refund",
        "Delete an external refund recorded on an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "transaction_id": _p(
                "string", "Refund transaction ID from the invoice's refunds."
            ),
        },
        required=["invoice_id", "transaction_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.generate_invoice_qr_code",
        "Generate a QR code PNG (base64) for paying an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "width": _p("integer", "Width in pixels.", minimum=150, maximum=500),
            "height": _p("integer", "Height in pixels.", minimum=150, maximum=500),
            "action": _p("string", "QR target.", enum=["pay", "details"]),
        },
        required=["invoice_id"],
        scope=SCOPE_INVOICES_WRITE,
    ),
    _cap(
        "paypal.generate_invoice_number",
        "Reserve the next invoice number in sequence",
        {},
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.list_invoice_conditional_rules",
        "List conditional rules, such as early payment discounts, on an invoice",
        {"invoice_id": _INVOICE_ID},
        required=["invoice_id"],
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.get_invoice_conditional_rule",
        "Fetch one conditional rule on an invoice",
        {
            "invoice_id": _INVOICE_ID,
            "conditional_rule_id": _p(
                "string", "Rule ID from list_invoice_conditional_rules."
            ),
        },
        required=["invoice_id", "conditional_rule_id"],
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.list_invoice_templates",
        "List saved invoice templates, including the default one",
        {
            "page": _PAGE,
            "page_size": _p("integer", "Templates per page.", minimum=1, maximum=100),
            "fields": _p("string", "Set to none to return only template names."),
        },
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.get_invoice_template",
        "Fetch an invoice template",
        {"template_id": _TEMPLATE_ID},
        required=["template_id"],
        scope=SCOPE_INVOICES_READ,
    ),
    _cap(
        "paypal.create_invoice_template",
        "Save reusable invoice defaults as a new template",
        _TEMPLATE_BODY,
        required=["name"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.update_invoice_template",
        "Replace an invoice template",
        {"template_id": _TEMPLATE_ID, **_TEMPLATE_BODY},
        required=["template_id", "name"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_invoice_template",
        "Delete an invoice template so it is no longer offered for new invoices",
        {"template_id": _TEMPLATE_ID},
        required=["template_id"],
        scope=SCOPE_INVOICES_WRITE,
        destructive=True,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.list_products",
        "List catalog products",
        {
            "page": _PAGE,
            "page_size": _p("integer", "Products per page.", minimum=1, maximum=20),
            "total_required": _TOTAL_REQUIRED,
        },
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.get_product",
        "Fetch a catalog product",
        {"product_id": _PRODUCT_ID},
        required=["product_id"],
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.create_product",
        "Create a catalog product for billing plans",
        {
            "name": _p("string", "Product name."),
            "type": _p(
                "string", "Product type.", enum=["PHYSICAL", "DIGITAL", "SERVICE"]
            ),
            "id": _p("string", "Optional product ID you choose; PayPal generates one."),
            "description": _p("string", "Product description."),
            "category": _p("string", "PayPal product category, such as SOFTWARE."),
            "image_url": _p("string", "Product image URL."),
            "home_url": _p("string", "Product home page URL."),
            "request_id": _OPTIONAL_REQUEST_ID,
        },
        required=["name", "type"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.update_product",
        "Update a catalog product",
        {"product_id": _PRODUCT_ID, "operations": _patch_operations("product")},
        required=["product_id", "operations"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.list_plans",
        "List billing plans",
        {
            "product_id": _p(
                "string",
                "Only plans for this product, from list_products.",
                **{"x-enum-from": "paypal.list_products"},
            ),
            "page": _PAGE,
            "page_size": _p("integer", "Plans per page.", minimum=1, maximum=20),
            "total_required": _TOTAL_REQUIRED,
        },
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.get_plan",
        "Fetch a billing plan",
        {"plan_id": _PLAN_ID},
        required=["plan_id"],
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.create_plan",
        "Create a billing plan for a catalog product",
        {
            "product_id": _PRODUCT_ID,
            "name": _p("string", "Plan name."),
            "billing_cycles": _p(
                "array",
                "Billing cycles with frequency, tenure_type and pricing_scheme.",
            ),
            "payment_preferences": _p(
                "object", "Setup fee, auto bill and failure threshold settings."
            ),
            "status": _p(
                "string", "Initial status.", enum=["CREATED", "INACTIVE", "ACTIVE"]
            ),
            "description": _p("string", "Plan description."),
            "taxes": _p("object", "Tax as {percentage, inclusive}."),
            "quantity_supported": _p("boolean", "Allow buying more than one unit."),
            "request_id": _OPTIONAL_REQUEST_ID,
        },
        required=["product_id", "name", "billing_cycles", "payment_preferences"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.update_plan",
        "Update a billing plan",
        {"plan_id": _PLAN_ID, "operations": _patch_operations("plan")},
        required=["plan_id", "operations"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.activate_plan",
        "Activate a billing plan",
        {"plan_id": _PLAN_ID},
        required=["plan_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.deactivate_plan",
        "Deactivate a billing plan",
        {"plan_id": _PLAN_ID},
        required=["plan_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.update_plan_pricing",
        "Change pricing for a billing plan's cycles",
        {
            "plan_id": _PLAN_ID,
            "pricing_schemes": _p(
                "array", "List of {billing_cycle_sequence, pricing_scheme} updates."
            ),
        },
        required=["plan_id", "pricing_schemes"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.list_subscriptions",
        "List subscriptions, filtered by plan, status or dates",
        {
            "plan_ids": {
                "type": "array",
                "description": "Plan IDs to filter by, from list_plans.",
                "items": {"type": "string"},
            },
            "statuses": {
                "type": "array",
                "description": "Statuses to filter by, such as ACTIVE or SUSPENDED.",
                "items": {"type": "string"},
            },
            "created_after": _p("string", "ISO 8601 creation time lower bound."),
            "created_before": _p("string", "ISO 8601 creation time upper bound."),
            "status_updated_after": _p("string", "ISO 8601 status change lower bound."),
            "status_updated_before": _p(
                "string", "ISO 8601 status change upper bound."
            ),
            "page": _PAGE,
            "page_size": _p(
                "integer", "Subscriptions per page.", minimum=1, maximum=20
            ),
        },
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.get_subscription",
        "Fetch a subscription",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "fields": _p(
                "string", "Set to last_failed_payment or plan for extra detail."
            ),
        },
        required=["subscription_id"],
        scope=SCOPE_SUBSCRIPTIONS,
    ),
    _cap(
        "paypal.create_subscription",
        "Create a subscription that the subscriber must approve",
        {
            "plan_id": _PLAN_ID,
            "start_time": _p("string", "ISO 8601 start time; defaults to now."),
            "quantity": _p("string", "Quantity of the product subscribed to."),
            "shipping_amount": _p(
                "object", "Shipping charge as {currency_code, value}."
            ),
            "subscriber": _p("object", "Subscriber name, email and shipping address."),
            "auto_renewal": _p("boolean", "Renew when the billing cycles complete."),
            "application_context": _p(
                "object", "Brand name, return_url and cancel_url for approval."
            ),
            "custom_id": _p("string", "Your reference ID for the subscription."),
            "plan": _p("object", "Per-subscription overrides of the plan's settings."),
            "request_id": _OPTIONAL_REQUEST_ID,
        },
        required=["plan_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.update_subscription",
        "Patch subscription fields, such as custom_id, shipping or auto-renewal",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "operations": _patch_operations("subscription"),
        },
        required=["subscription_id", "operations"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.revise_subscription",
        "Change a subscription's plan or quantity",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "plan_id": _p(
                "string",
                "New plan ID from list_plans.",
                **{"x-enum-from": "paypal.list_plans"},
            ),
            "quantity": _p("string", "New quantity."),
            "shipping_amount": _p("object", "New shipping charge."),
            "shipping_address": _p("object", "New shipping address."),
            "application_context": _p("object", "Approval page settings."),
            "plan": _p("object", "Per-subscription plan overrides."),
        },
        required=["subscription_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.suspend_subscription",
        "Pause billing on an active subscription until it is reactivated",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "reason": _p("string", "Reason for suspending."),
        },
        required=["subscription_id", "reason"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.cancel_subscription",
        "Cancel a subscription permanently; billing stops and it cannot be reactivated",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "reason": _p("string", "Reason for cancelling."),
        },
        required=["subscription_id", "reason"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.activate_subscription",
        "Reactivate a suspended subscription",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "reason": _p("string", "Reason for reactivating."),
        },
        required=["subscription_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.capture_subscription",
        "Charge a subscription's outstanding balance",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "note": _p("string", "Reason for the charge."),
            "amount": _p(["number", "string"], "Amount to charge, up to the balance."),
            "currency_code": _CURRENCY,
            "request_id": _request_id(),
        },
        required=["subscription_id", "note", "amount", "request_id"],
        scope=SCOPE_SUBSCRIPTIONS,
        destructive=True,
    ),
    _cap(
        "paypal.list_subscription_transactions",
        "List payments made on a subscription",
        {
            "subscription_id": _SUBSCRIPTION_ID,
            "start_time": _p("string", "ISO 8601 start of the period."),
            "end_time": _p("string", "ISO 8601 end of the period."),
        },
        required=["subscription_id", "start_time", "end_time"],
        scope=SCOPE_SUBSCRIPTIONS,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.list_disputes",
        "List disputes, filtered by transaction, state or dates",
        {
            "disputed_transaction_id": _p(
                "string", "Only disputes for this transaction ID."
            ),
            "dispute_state": {
                "type": "array",
                "description": "States to match, such as REQUIRED_ACTION or RESOLVED.",
                "items": {
                    "type": "string",
                    "enum": [
                        "REQUIRED_ACTION",
                        "REQUIRED_OTHER_PARTY_ACTION",
                        "UNDER_PAYPAL_REVIEW",
                        "RESOLVED",
                        "OPEN_INQUIRIES",
                        "APPEALABLE",
                    ],
                },
            },
            "start_time": _p("string", "ISO 8601 time; disputes created after it."),
            "create_time_after": _p("string", "ISO 8601 creation time lower bound."),
            "create_time_before": _p("string", "ISO 8601 creation time upper bound."),
            "update_time_after": _p("string", "ISO 8601 update time lower bound."),
            "update_time_before": _p("string", "ISO 8601 update time upper bound."),
            "page_size": _p("integer", "Disputes per page.", minimum=1, maximum=50),
            "next_page_token": _p(
                "string", "next_page_token from the previous list_disputes result."
            ),
        },
        scope=SCOPE_DISPUTES_READ,
    ),
    _cap(
        "paypal.get_dispute",
        "Fetch a dispute with its messages, offers and allowed responses",
        {"dispute_id": _DISPUTE_ID},
        required=["dispute_id"],
        scope=SCOPE_DISPUTES_READ,
    ),
    _cap(
        "paypal.update_dispute",
        "Update a dispute, such as adding a note",
        {"dispute_id": _DISPUTE_ID, "operations": _patch_operations("dispute")},
        required=["dispute_id", "operations"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.provide_dispute_evidence",
        "Submit evidence such as tracking or refund IDs on a dispute",
        {
            "dispute_id": _DISPUTE_ID,
            "evidences": _EVIDENCES,
            "return_shipping_address": _RETURN_ADDRESS,
        },
        required=["dispute_id", "evidences"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.appeal_dispute",
        "Appeal a resolved dispute with new evidence",
        {"dispute_id": _DISPUTE_ID, "evidences": _EVIDENCES},
        required=["dispute_id", "evidences"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.accept_dispute_claim",
        "Accept liability for a claim; PayPal refunds the buyer from your balance",
        {
            "dispute_id": _DISPUTE_ID,
            "note": _p("string", "Note to the buyer and PayPal."),
            "accept_claim_type": _p(
                "string",
                "How to settle; allowed values are in get_dispute.",
                enum=[
                    "REFUND",
                    "REFUND_WITH_RETURN",
                    "PARTIAL_REFUND",
                    "REFUND_WITH_RETURN_SHIPMENT_LABEL",
                ],
            ),
            "accept_claim_reason": _p(
                "string", "Reason code, such as DID_NOT_SHIP_ITEM."
            ),
            "refund_amount": _p(
                ["number", "string"], "Refund amount for PARTIAL_REFUND."
            ),
            "currency_code": _CURRENCY,
            "invoice_id": _p("string", "Your invoice number for the refund."),
            "return_shipping_address": _RETURN_ADDRESS,
        },
        required=["dispute_id", "note"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.make_dispute_offer",
        "Offer the buyer a refund or replacement to resolve a dispute",
        {
            "dispute_id": _DISPUTE_ID,
            "note": _p("string", "Note explaining the offer."),
            "offer_type": _p(
                "string",
                "Kind of offer.",
                enum=[
                    "REFUND",
                    "REFUND_WITH_RETURN",
                    "REFUND_WITH_REPLACEMENT",
                    "REPLACEMENT_WITHOUT_REFUND",
                ],
            ),
            "offer_amount": _p(["number", "string"], "Refund amount offered."),
            "currency_code": _CURRENCY,
            "invoice_id": _p("string", "Your invoice number for the offer."),
            "return_shipping_address": _RETURN_ADDRESS,
        },
        required=["dispute_id", "note", "offer_type"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.send_dispute_message",
        "Send a message to the other party while a dispute is an inquiry",
        {
            "dispute_id": _DISPUTE_ID,
            "message": _p(
                "string", "Message text, up to 2000 characters.", maxLength=2000
            ),
        },
        required=["dispute_id", "message"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.acknowledge_dispute_return",
        "Acknowledge that the buyer returned the item",
        {
            "dispute_id": _DISPUTE_ID,
            "note": _p("string", "Note about the returned item."),
            "acknowledgement_type": _p(
                "string",
                "Condition of the return.",
                enum=[
                    "ITEM_RECEIVED",
                    "ITEM_NOT_RECEIVED",
                    "DAMAGED",
                    "EMPTY_PACKAGE_OR_DIFFERENT",
                    "MISSING_ITEMS",
                ],
            ),
        },
        required=["dispute_id"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.provide_dispute_supporting_info",
        "Send supporting notes to PayPal for a dispute under review",
        {
            "dispute_id": _DISPUTE_ID,
            "notes": _p("string", "Supporting information for PayPal."),
        },
        required=["dispute_id", "notes"],
        scope=SCOPE_DISPUTES_SELLER,
        destructive=True,
    ),
    _cap(
        "paypal.escalate_dispute",
        "Escalate an inquiry to a PayPal claim (buyer)",
        {
            "dispute_id": _DISPUTE_ID,
            "note": _p("string", "Why the dispute is being escalated."),
            "buyer_escalation_reason": _p("string", "Escalation reason code."),
        },
        required=["dispute_id", "note"],
        scope=SCOPE_DISPUTES_BUYER,
        destructive=True,
    ),
    _cap(
        "paypal.accept_dispute_offer",
        "Accept the merchant's offer to resolve a dispute (buyer)",
        {"dispute_id": _DISPUTE_ID, "note": _p("string", "Optional note.")},
        required=["dispute_id"],
        scope=SCOPE_DISPUTES_BUYER,
        destructive=True,
    ),
    _cap(
        "paypal.deny_dispute_offer",
        "Deny the merchant's offer to resolve a dispute (buyer)",
        {"dispute_id": _DISPUTE_ID, "note": _p("string", "Why the offer is denied.")},
        required=["dispute_id", "note"],
        scope=SCOPE_DISPUTES_BUYER,
        destructive=True,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.list_webhooks",
        "List webhooks registered for your app or account",
        {
            "anchor_type": _p(
                "string", "Which webhooks to list.", enum=["APPLICATION", "ACCOUNT"]
            )
        },
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.get_webhook",
        "Fetch a webhook",
        {"webhook_id": _WEBHOOK_ID},
        required=["webhook_id"],
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.create_webhook",
        "Register a webhook URL for event types",
        {
            "url": _p("string", "HTTPS URL that receives the events."),
            "event_types": {
                "type": "array",
                "minItems": 1,
                "description": "Event names from list_webhook_event_types, or * for all.",
                "items": {"type": "string"},
            },
        },
        required=["url", "event_types"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.update_webhook",
        "Change a webhook's URL or event types",
        {"webhook_id": _WEBHOOK_ID, "operations": _patch_operations("webhook")},
        required=["webhook_id", "operations"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.delete_webhook",
        "Delete a webhook so PayPal stops sending events to its URL",
        {"webhook_id": _WEBHOOK_ID},
        required=["webhook_id"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.list_webhook_subscriptions",
        "List the event types a webhook is subscribed to",
        {"webhook_id": _WEBHOOK_ID},
        required=["webhook_id"],
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.list_webhook_event_types",
        "List every webhook event type PayPal supports",
        {},
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.list_webhook_events",
        "List webhook event notifications",
        {
            "page_size": _p("integer", "Events per page.", minimum=1, maximum=300),
            "start_time": _p("string", "ISO 8601 time; events created after it."),
            "end_time": _p("string", "ISO 8601 time; events created before it."),
            "transaction_id": _p("string", "Only events for this transaction ID."),
            "event_type": _p(
                "string", "Only this event type, such as PAYMENT.CAPTURE.COMPLETED."
            ),
        },
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.get_webhook_event",
        "Fetch a webhook event notification",
        {"event_id": _EVENT_ID},
        required=["event_id"],
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.resend_webhook_event",
        "Resend a webhook event notification",
        {
            "event_id": _EVENT_ID,
            "webhook_ids": {
                "type": "array",
                "description": "Webhook IDs from list_webhooks; omit to resend to all.",
                "items": {"type": "string"},
            },
        },
        required=["event_id"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.verify_webhook_signature",
        "Verify a received webhook's signature with PayPal",
        {
            "auth_algo": _p(
                "string", "PAYPAL-AUTH-ALGO header of the webhook request."
            ),
            "cert_url": _p("string", "PAYPAL-CERT-URL header of the webhook request."),
            "transmission_id": _p(
                "string", "PAYPAL-TRANSMISSION-ID header of the webhook request."
            ),
            "transmission_sig": _p(
                "string", "PAYPAL-TRANSMISSION-SIG header of the webhook request."
            ),
            "transmission_time": _p(
                "string", "PAYPAL-TRANSMISSION-TIME header of the webhook request."
            ),
            "webhook_id": _p(
                "string", "ID of the webhook that received it, from list_webhooks."
            ),
            "webhook_event": _p("object", "Webhook request body, parsed as JSON."),
        },
        required=[
            "auth_algo",
            "cert_url",
            "transmission_id",
            "transmission_sig",
            "transmission_time",
            "webhook_id",
            "webhook_event",
        ],
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.simulate_webhook_event",
        "Send a sample webhook event to a webhook or URL",
        {
            "event_type": _p("string", "Event name from list_webhook_event_types."),
            "webhook_id": _p(
                "string", "Webhook ID from list_webhooks; or set url instead."
            ),
            "url": _p("string", "URL to send the sample to when no webhook_id."),
            "resource_version": _p("string", "Event resource version, such as 2.0."),
        },
        required=["event_type"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.list_webhook_lookups",
        "List webhook lookups that tie your app to an account",
        {},
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.get_webhook_lookup",
        "Fetch a webhook lookup",
        {"lookup_id": _LOOKUP_ID},
        required=["lookup_id"],
        scope=SCOPE_WEBHOOKS,
    ),
    _cap(
        "paypal.create_webhook_lookup",
        "Tie your app to the account so its non-app events reach your webhooks",
        {},
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
    _cap(
        "paypal.delete_webhook_lookup",
        "Delete a webhook lookup, unlinking a merchant account from the app's webhooks",
        {"lookup_id": _LOOKUP_ID},
        required=["lookup_id"],
        scope=SCOPE_WEBHOOKS,
        destructive=True,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.list_payment_tokens",
        "List a customer's saved payment methods",
        {
            "customer_id": _p(
                "string", "PayPal customer ID from a payment token's customer."
            ),
            "page": _PAGE,
            "page_size": _p("integer", "Tokens per page.", minimum=1, maximum=5),
            "total_required": _TOTAL_REQUIRED,
        },
        required=["customer_id"],
        scope=SCOPE_VAULT_WRITE,
    ),
    _cap(
        "paypal.get_payment_token",
        "Fetch a saved payment method",
        {"payment_token_id": _PAYMENT_TOKEN_ID},
        required=["payment_token_id"],
        scope=SCOPE_VAULT_WRITE,
    ),
    _cap(
        "paypal.create_payment_token",
        "Save a payment method from an approved setup token",
        {
            "payment_source": _p(
                "object", "Source as {token: {id, type: SETUP_TOKEN}} or a card."
            ),
            "customer": _VAULT_CUSTOMER,
            "request_id": _OPTIONAL_REQUEST_ID,
        },
        required=["payment_source"],
        scope=SCOPE_VAULT_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_payment_token",
        "Delete a saved payment method",
        {"payment_token_id": _PAYMENT_TOKEN_ID},
        required=["payment_token_id"],
        scope=SCOPE_VAULT_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.create_setup_token",
        "Start saving a payment method; returns an approval link for PayPal",
        {
            "payment_source": _p(
                "object", "Source to save, such as {paypal: {...}} or {card: {...}}."
            ),
            "customer": _VAULT_CUSTOMER,
            "request_id": _OPTIONAL_REQUEST_ID,
        },
        required=["payment_source"],
        scope=SCOPE_VAULT_READ,
        destructive=True,
    ),
    _cap(
        "paypal.get_setup_token",
        "Fetch a setup token's status",
        {"setup_token_id": _SETUP_TOKEN_ID},
        required=["setup_token_id"],
        scope=SCOPE_VAULT_READ,
    ),
]


CAPABILITIES += [
    _cap(
        "paypal.add_shipping_trackers",
        "Add shipment tracking to one or more PayPal transactions",
        {
            "trackers": {
                "type": "array",
                "minItems": 1,
                "description": "Trackers, each with transaction_id, status and tracking info.",
                "items": {
                    "type": "object",
                    "properties": _TRACKER_BODY,
                    "required": ["transaction_id", "status"],
                },
            }
        },
        required=["trackers"],
        scope=SCOPE_TRACKERS_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.list_shipping_trackers",
        "List shipment trackers for a PayPal transaction",
        {
            "transaction_id": _p(
                "string", "PayPal transaction ID, from list_transactions."
            ),
            "tracking_number": _p("string", "Only the tracker with this number."),
        },
        required=["transaction_id"],
        scope=SCOPE_TRACKERS_READ,
    ),
    _cap(
        "paypal.get_shipping_tracker",
        "Fetch a shipment tracker",
        {
            "tracker_id": _p(
                "string",
                "Tracker ID, transaction_id-tracking_number from the trackers.",
            )
        },
        required=["tracker_id"],
        scope=SCOPE_TRACKERS_READ,
    ),
    _cap(
        "paypal.update_shipping_tracker",
        "Replace a shipment tracker, such as to mark it delivered",
        {
            "tracker_id": _p(
                "string",
                "Tracker ID, transaction_id-tracking_number from the trackers.",
            ),
            **_TRACKER_BODY,
        },
        required=["tracker_id", "transaction_id", "status"],
        scope=SCOPE_TRACKERS_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.add_shipping_tracker",
        "Add shipment tracking to a single PayPal transaction",
        dict(_TRACKER_BODY),
        required=["transaction_id", "status"],
        scope=SCOPE_TRACKERS_WRITE,
        destructive=True,
    ),
]


_PAYMENT_LINK_ID = _p(
    "string",
    "Payment link ID, such as PLB-XXXX, from list_payment_links.",
    **{"x-enum-from": "paypal.list_payment_links"},
)
_PAYMENT_LINK_BODY = {
    "line_items": {
        "type": "array",
        "minItems": 1,
        "maxItems": 20,
        "description": "Items to sell, each with name and unit_amount {currency_code, value}.",
        "items": {
            "type": "object",
            "properties": {
                "name": _p("string", "Item name shown to the buyer."),
                "description": _p("string", "Item description."),
                "unit_amount": _p("object", "Price as {currency_code, value}."),
                "product_id": _p("string", "Your own product or SKU reference."),
                "taxes": _p("array", "Taxes as {name, type, percentage}."),
                "shipping": _p("array", "Shipping options as {type, amount}."),
                "collect_shipping_address": _p(
                    "boolean", "Ask the buyer for a shipping address."
                ),
                "customer_notes": _p("array", "Notes the buyer can fill in."),
                "variants": _p("object", "Variant dimensions, such as size or color."),
                "adjustable_quantity": _p(
                    "object", "Quantity limits as {maximum_quantity}."
                ),
            },
            "required": ["name"],
        },
    },
    "return_url": _p("string", "URL the buyer goes to after paying."),
    "integration_mode": _p(
        "string", "How the link is delivered.", enum=["LINK"], default="LINK"
    ),
    "type": _p("string", "Payment link type.", enum=["BUY_NOW"], default="BUY_NOW"),
    "reusable": _p(
        "string", "Whether the link can be paid more than once.", enum=["MULTIPLE"]
    ),
}

CAPABILITIES += [
    _cap(
        "paypal.list_payment_links",
        "List payment links on the account, page by page via next_page_token",
        {
            "page_size": _p("integer", "Links per page.", minimum=1, maximum=100),
            "page_token": _p(
                "string", "next_page_token from the previous list_payment_links result."
            ),
            "total_required": _TOTAL_REQUIRED,
        },
        scope=SCOPE_PAYMENT_LINKS_READ,
    ),
    _cap(
        "paypal.get_payment_link",
        "Fetch a PayPal payment link and its URL",
        {"payment_link_id": _PAYMENT_LINK_ID},
        required=["payment_link_id"],
        scope=SCOPE_PAYMENT_LINKS_READ,
    ),
    _cap(
        "paypal.create_payment_link",
        "Create a shareable PayPal payment link for a purchase",
        {**_PAYMENT_LINK_BODY, "request_id": _request_id()},
        required=["line_items"],
        scope=SCOPE_PAYMENT_LINKS_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.update_payment_link",
        "Replace a PayPal payment link's items and settings",
        {"payment_link_id": _PAYMENT_LINK_ID, **_PAYMENT_LINK_BODY},
        required=["payment_link_id", "line_items"],
        scope=SCOPE_PAYMENT_LINKS_WRITE,
        destructive=True,
    ),
    _cap(
        "paypal.delete_payment_link",
        "Delete a PayPal payment link so it can no longer be paid",
        {"payment_link_id": _PAYMENT_LINK_ID},
        required=["payment_link_id"],
        scope=SCOPE_PAYMENT_LINKS_WRITE,
        destructive=True,
    ),
]


def _attach_scope_options():
    by_scope = {option["scope"]: option for option in _SCOPE_OPTIONS}
    by_scope[SCOPE_OPENID]["capabilities"] = [c["capability_id"] for c in CAPABILITIES]
    for cap in CAPABILITIES:
        for scope in cap["required_scopes"]:
            listed = by_scope[scope]["capabilities"]
            if cap["capability_id"] not in listed:
                listed.append(cap["capability_id"])


_attach_scope_options()
