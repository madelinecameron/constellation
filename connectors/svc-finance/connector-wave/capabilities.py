"""Wave capability declarations."""

# Wave OAuth scopes are resource:operation pairs; write does not imply read.
SCOPE_USER_READ = "user:read"
SCOPE_BUSINESS_READ = "business:read"
SCOPE_CUSTOMER_READ = "customer:read"
SCOPE_CUSTOMER_WRITE = "customer:write"
SCOPE_INVOICE_READ = "invoice:read"
SCOPE_INVOICE_WRITE = "invoice:write"
SCOPE_INVOICE_SEND = "invoice:send"
SCOPE_ACCOUNT_READ = "account:read"
SCOPE_ACCOUNT_WRITE = "account:write"
SCOPE_PRODUCT_READ = "product:read"
SCOPE_PRODUCT_WRITE = "product:write"
SCOPE_SALES_TAX_READ = "sales_tax:read"
SCOPE_SALES_TAX_WRITE = "sales_tax:write"
SCOPE_VENDOR_READ = "vendor:read"
SCOPE_TRANSACTION_WRITE = "transaction:write"
SCOPE_ESTIMATE_READ = "estimate:read"
SCOPE_ESTIMATE_WRITE = "estimate:write"
SCOPE_ESTIMATE_SEND = "estimate:send"

_READ = [SCOPE_BUSINESS_READ, SCOPE_CUSTOMER_READ, SCOPE_INVOICE_READ]

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_BUSINESS_READ,
        "label": "Read your Wave businesses",
        "capabilities": [
            "wave.list_businesses",
            "wave.get_business",
            "wave.run_query",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_CUSTOMER_READ,
        "label": "Read Wave customers",
        "capabilities": ["wave.list_customers", "wave.run_query"],
        "default": True,
    },
    {
        "scope": SCOPE_INVOICE_READ,
        "label": "Read Wave invoices",
        "capabilities": ["wave.list_invoices", "wave.run_query"],
        "default": True,
    },
    {
        "scope": SCOPE_CUSTOMER_WRITE,
        "label": "Create, edit and delete Wave customers",
        "capabilities": ["wave.create_customer"],
        "default": False,
    },
    {
        "scope": SCOPE_INVOICE_WRITE,
        "label": "Create, edit and delete Wave invoices and payments",
        "capabilities": ["wave.create_invoice"],
        "default": False,
    },
    {
        "scope": SCOPE_USER_READ,
        "label": "Identify your Wave user",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ACCOUNT_READ,
        "label": "Read your Wave chart of accounts",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_PRODUCT_READ,
        "label": "Read Wave products and services",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_SALES_TAX_READ,
        "label": "Read Wave sales taxes",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_VENDOR_READ,
        "label": "Read Wave vendors",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ESTIMATE_READ,
        "label": "Read Wave estimates",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_ACCOUNT_WRITE,
        "label": "Create, edit and archive Wave accounts",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_PRODUCT_WRITE,
        "label": "Create, edit and archive Wave products",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_SALES_TAX_WRITE,
        "label": "Create, edit and archive Wave sales taxes",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_TRANSACTION_WRITE,
        "label": "Record Wave money transactions",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_ESTIMATE_WRITE,
        "label": "Create, edit, delete and convert Wave estimates and deposits",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_INVOICE_SEND,
        "label": "Email Wave invoices and payment receipts to customers",
        "capabilities": [],
        "default": False,
    },
    {
        "scope": SCOPE_ESTIMATE_SEND,
        "label": "Email Wave estimates and deposit receipts to customers",
        "capabilities": [],
        "default": False,
    },
]


# ---- Schema building blocks -------------------------------------------------


def _s(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _b(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _ref(target: str, description: str) -> dict:
    return {"type": "string", "description": description, "x-enum-from": target}


def _decimal(description: str) -> dict:
    return {"type": ["number", "string"], "description": description}


def _business_id() -> dict:
    return _ref("wave.list_businesses", "Business ID from wave.list_businesses")


def _page_props() -> dict:
    return {
        "page": {
            "type": "integer",
            "minimum": 1,
            "default": 1,
            "description": "Page number, starting at 1",
        },
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 50,
            "default": 20,
            "description": "Results per page, up to 50",
        },
    }


def _modified_props() -> dict:
    return {
        "modified_at_after": _s("Only items modified after this ISO 8601 timestamp"),
        "modified_at_before": _s("Only items modified before this ISO 8601 timestamp"),
    }


def _sort(values: list, description: str) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {"type": "string", "enum": values},
    }


_SORT_BASE = [
    "CREATED_AT_ASC",
    "CREATED_AT_DESC",
    "MODIFIED_AT_ASC",
    "MODIFIED_AT_DESC",
    "NAME_ASC",
    "NAME_DESC",
]
_DOC_SORT = [
    "AMOUNT_DUE_ASC",
    "AMOUNT_DUE_DESC",
    "AMOUNT_PAID_ASC",
    "AMOUNT_PAID_DESC",
    "CREATED_AT_ASC",
    "CREATED_AT_DESC",
    "CUSTOMER_NAME_ASC",
    "CUSTOMER_NAME_DESC",
    "DUE_AT_ASC",
    "DUE_AT_DESC",
    "MODIFIED_AT_ASC",
    "MODIFIED_AT_DESC",
    "STATUS_ASC",
    "STATUS_DESC",
    "TOTAL_ASC",
    "TOTAL_DESC",
]
_INVOICE_SORT = sorted(
    _DOC_SORT
    + [
        "INVOICE_DATE_ASC",
        "INVOICE_DATE_DESC",
        "INVOICE_NUMBER_ASC",
        "INVOICE_NUMBER_DESC",
    ]
)
_ESTIMATE_SORT = sorted(
    _DOC_SORT
    + [
        "ESTIMATE_DATE_ASC",
        "ESTIMATE_DATE_DESC",
        "ESTIMATE_NUMBER_ASC",
        "ESTIMATE_NUMBER_DESC",
    ]
)
_INVOICE_STATUSES = [
    "DRAFT",
    "SAVED",
    "SENT",
    "VIEWED",
    "PARTIAL",
    "PAID",
    "OVERDUE",
    "UNPAID",
    "OVERPAID",
]
_SEND_METHODS = [
    "EXPORT_PDF",
    "GMAIL",
    "MARKED_SENT",
    "NOT_SENT",
    "OUTLOOK",
    "SHARED_LINK",
    "SKIPPED",
    "WAVE",
    "YAHOO",
]
_ACCOUNT_TYPES = ["ASSET", "EQUITY", "EXPENSE", "INCOME", "LIABILITY"]
_ACCOUNT_CREATE_SUBTYPES = [
    "CASH_AND_BANK",
    "COST_OF_GOODS_SOLD",
    "CREDIT_CARD",
    "CUSTOMER_PREPAYMENTS_AND_CREDITS",
    "DEPRECIATION_AND_AMORTIZATION",
    "DISCOUNTS",
    "DUE_FOR_PAYROLL",
    "DUE_TO_YOU_AND_OTHER_OWNERS",
    "EXPENSE",
    "INCOME",
    "INVENTORY",
    "LOANS",
    "MONEY_IN_TRANSIT",
    "NON_RETAINED_EARNINGS",
    "OTHER_CURRENT_ASSETS",
    "OTHER_CURRENT_LIABILITY",
    "OTHER_INCOME",
    "OTHER_LONG_TERM_ASSETS",
    "OTHER_LONG_TERM_LIABILITY",
    "PAYABLE",
    "PAYMENT_PROCESSING_FEES",
    "PAYROLL_EXPENSES",
    "PROPERTY_PLANT_EQUIPMENT",
    "RECEIVABLE",
    "RETAINED_EARNINGS",
    "VENDOR_PREPAYMENTS_AND_CREDITS",
]
_ACCOUNT_SUBTYPES = sorted(
    _ACCOUNT_CREATE_SUBTYPES
    + [
        "GAIN_ON_FOREIGN_EXCHANGE",
        "LOSS_ON_FOREIGN_EXCHANGE",
        "PAYABLE_BILLS",
        "PAYABLE_OTHER",
        "RECEIVABLE_INVOICES",
        "RECEIVABLE_OTHER",
        "SALES_TAX",
        "SYSTEM_CUSTOMER_CREDITS",
        "TRANSFERS",
        "UNCATEGORIZED_EXPENSE",
        "UNCATEGORIZED_INCOME",
        "UNKNOWN_ACCOUNT",
    ]
)
_PAYMENT_METHODS = [
    "BANK_TRANSFER",
    "CASH",
    "CHEQUE",
    "CREDIT_CARD",
    "OTHER",
    "PAYPAL",
]


def _address(description: str) -> dict:
    return {
        "type": "object",
        "description": description,
        "properties": {
            "address_line1": _s("Street address, PO box or company name"),
            "address_line2": _s("Apartment, suite, unit or building"),
            "city": _s("City or town"),
            "province_code": _s("ISO 3166-2 region code from wave.get_country"),
            "country_code": _s("ISO country code from wave.list_countries"),
            "postal_code": _s("Zip or postal code"),
        },
    }


def _contact_props() -> dict:
    return {
        "first_name": _s("First name of the principal contact"),
        "last_name": _s("Last name of the principal contact"),
        "display_id": _s("Your own reference ID for the customer"),
        "email": _s("Email of the principal contact"),
        "mobile": _s("Mobile phone number"),
        "phone": _s("Phone number"),
        "fax": _s("Fax number"),
        "toll_free": _s("Toll free phone number"),
        "website": _s("Website address"),
        "internal_notes": _s("Private notes, not shown to the customer"),
        "currency": _s("Default currency code from wave.list_currencies"),
        "address": _address("Billing address"),
        "shipping_details": {
            "type": "object",
            "description": "Where and how to ship to the customer",
            "properties": {
                "name": _s("Name to ship to"),
                "phone": _s("Phone number for delivery"),
                "instructions": _s("Delivery instructions"),
                "address": _address("Shipping address"),
            },
        },
    }


def _line_items(
    required: list,
    taxes_description: str = "Sales taxes; omit for product defaults, empty list for none",
    with_name: bool = False,
) -> dict:
    name = {"name": _s("Overrides the product name")} if with_name else {}
    return {
        "type": "array",
        "minItems": 1,
        "description": "Line items; each needs a product from wave.list_products",
        "items": {
            "type": "object",
            "properties": {
                "product_id": _ref(
                    "wave.list_products", "Product from wave.list_products"
                ),
                **name,
                "description": _s("Overrides the product description"),
                "quantity": {"type": "number", "description": "Number of units"},
                "unit_price": _decimal("Overrides the product price per unit"),
                "taxes": {
                    "type": "array",
                    "description": taxes_description,
                    "items": {
                        "type": "object",
                        "properties": {
                            "sales_tax_id": _ref(
                                "wave.list_sales_taxes",
                                "Sales tax from wave.list_sales_taxes",
                            )
                        },
                        "required": ["sales_tax_id"],
                    },
                },
            },
            "required": required,
        },
    }


def _discounts() -> dict:
    return {
        "type": "array",
        "maxItems": 1,
        "description": "One discount, either FIXED amount or PERCENTAGE",
        "items": {
            "type": "object",
            "properties": {
                "discount_type": {
                    "type": "string",
                    "enum": ["FIXED", "PERCENTAGE"],
                    "description": "How the discount is calculated",
                },
                "name": _s("Label shown on the document"),
                "amount": _decimal("Discount amount for FIXED discounts"),
                "percentage": _decimal("Discount percentage for PERCENTAGE discounts"),
            },
            "required": ["discount_type"],
        },
    }


def _document_props(kind: str) -> dict:
    return {
        "title": _s(f"Title at the top of the {kind}"),
        "subhead": _s(f"Subheading under the {kind} title"),
        "po_number": _s("Purchase or sales order number"),
        "currency": _s("Currency code from wave.list_currencies"),
        "exchange_rate": _decimal(
            "Rate to the business currency when currencies differ"
        ),
        "memo": _s(f"Notes shown on the {kind}"),
        "footer": _s(f"Footer text on the {kind}"),
        "discounts": _discounts(),
        "disable_amex_payments": _b("Block American Express card payments"),
        "disable_credit_card_payments": _b("Block card payments"),
        "disable_bank_payments": _b("Block bank payments"),
        "item_title": _s("Label for the Item column"),
        "unit_title": _s("Label for the Unit column"),
        "price_title": _s("Label for the Price column"),
        "amount_title": _s("Label for the Amount column"),
        "hide_name": _b("Hide product names in line items"),
        "hide_description": _b("Hide descriptions in line items"),
        "hide_unit": _b("Hide the unit column"),
        "hide_price": _b("Hide the price column"),
        "hide_amount": _b("Hide the amount column"),
        "require_terms_of_service_agreement": _b(
            "Require the customer to accept terms of service"
        ),
    }


def _estimate_extra_props() -> dict:
    return {
        "estimate_number": _s("Unique estimate number; generated when omitted"),
        "attachment_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Attachment IDs already uploaded to Wave",
        },
        "deposit_status": {
            "type": "string",
            "enum": ["DISABLED", "ENABLED_MANDATORY", "ENABLED_OPTIONAL"],
            "description": "Whether the estimate accepts a deposit",
        },
        "deposit_value": _decimal("Deposit amount or percentage, per deposit_unit"),
        "deposit_unit": {
            "type": "string",
            "enum": ["AMOUNT", "PERCENTAGE"],
            "description": "Unit of deposit_value",
        },
        "dont_carry_over_notes_to_invoice": _b(
            "Keep the memo off the invoice when converting"
        ),
    }


def _send_props(kind: str) -> dict:
    return {
        "to": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string"},
            "description": "Recipient email addresses",
        },
        "subject": _s("Email subject line"),
        "message": _s("Email body text"),
        "from_address": _s("Sender email address"),
        "cc_myself": _b("Send a copy to yourself"),
        "attach_pdf": _b(f"Attach a PDF of the {kind}"),
    }


def _money_transaction_props() -> dict:
    return {
        "external_id": _s(
            "Dedup ID from your system; UUID4 auto-generated when omitted",
            maxLength=255,
        ),
        "date": _s("Transaction date, YYYY-MM-DD"),
        "description": _s("Description of the transaction"),
        "notes": _s("Extra notes about the transaction"),
        "anchor": {
            "type": "object",
            "description": "The bank or card side of the transaction",
            "properties": {
                "account_id": _ref(
                    "wave.list_accounts",
                    "Cash, bank or card account from wave.list_accounts",
                ),
                "amount": _decimal("Unsigned amount of the transaction"),
                "direction": {
                    "type": "string",
                    "enum": ["DEPOSIT", "WITHDRAWAL"],
                    "description": "Whether money came in or went out",
                },
            },
            "required": ["account_id", "amount", "direction"],
        },
        "line_items": {
            "type": "array",
            "minItems": 1,
            "description": "Categorisation lines that balance the anchor",
            "items": {
                "type": "object",
                "properties": {
                    "account_id": _ref(
                        "wave.list_accounts", "Category account from wave.list_accounts"
                    ),
                    "amount": _decimal("Unsigned amount of the line"),
                    "balance": {
                        "type": "string",
                        "enum": ["CREDIT", "DEBIT", "DECREASE", "INCREASE"],
                        "description": "How the account balance changes",
                    },
                    "customer_id": _ref(
                        "wave.list_customers", "Customer from wave.list_customers"
                    ),
                    "description": _s("Description of the line"),
                    "taxes": {
                        "type": "array",
                        "description": "Sales taxes on the line",
                        "items": {
                            "type": "object",
                            "properties": {
                                "sales_tax_id": _ref(
                                    "wave.list_sales_taxes",
                                    "Sales tax from wave.list_sales_taxes",
                                ),
                                "amount": _decimal("Unsigned tax amount"),
                            },
                            "required": ["sales_tax_id", "amount"],
                        },
                    },
                },
                "required": ["account_id", "amount", "balance"],
            },
        },
    }


def _cap(
    capability_id: str,
    description: str,
    properties: dict,
    required: list,
    scopes: list,
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "wave",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _biz_get(cap_id, desc, id_name, id_ref, scopes):
    """``id_ref`` is a (list capability, description) pair or a description."""
    id_schema = _ref(*id_ref) if isinstance(id_ref, tuple) else _s(id_ref)
    return _cap(
        cap_id,
        desc,
        {"business_id": _business_id(), id_name: id_schema},
        ["business_id", id_name],
        scopes,
    )


_CUSTOMER_ID = ("wave.list_customers", "Customer from wave.list_customers")
_INVOICE_ID = ("wave.list_invoices", "Invoice from wave.list_invoices")
_ESTIMATE_ID = ("wave.list_estimates", "Estimate from wave.list_estimates")
_ACCOUNT_ID = ("wave.list_accounts", "Account from wave.list_accounts")
_PRODUCT_ID = ("wave.list_products", "Product from wave.list_products")
_SALES_TAX_ID = ("wave.list_sales_taxes", "Sales tax from wave.list_sales_taxes")
_PAYMENT_ACCOUNT = _ref(
    "wave.list_accounts", "Cash or bank account from wave.list_accounts"
)

_R_CUSTOMER = [SCOPE_BUSINESS_READ, SCOPE_CUSTOMER_READ]
_W_CUSTOMER = [SCOPE_CUSTOMER_READ, SCOPE_CUSTOMER_WRITE]
_R_ACCOUNT = [SCOPE_BUSINESS_READ, SCOPE_ACCOUNT_READ]
_W_ACCOUNT = [SCOPE_ACCOUNT_READ, SCOPE_ACCOUNT_WRITE]
_R_PRODUCT = [SCOPE_BUSINESS_READ, SCOPE_PRODUCT_READ]
_W_PRODUCT = [SCOPE_PRODUCT_READ, SCOPE_PRODUCT_WRITE]
_R_SALES_TAX = [SCOPE_BUSINESS_READ, SCOPE_SALES_TAX_READ]
_W_SALES_TAX = [SCOPE_SALES_TAX_READ, SCOPE_SALES_TAX_WRITE]
_R_VENDOR = [SCOPE_BUSINESS_READ, SCOPE_VENDOR_READ]
_R_INVOICE = [SCOPE_BUSINESS_READ, SCOPE_INVOICE_READ]
_W_INVOICE = [SCOPE_INVOICE_READ, SCOPE_INVOICE_WRITE]
_R_ESTIMATE = [SCOPE_BUSINESS_READ, SCOPE_ESTIMATE_READ]
_W_ESTIMATE = [SCOPE_ESTIMATE_READ, SCOPE_ESTIMATE_WRITE]
_S_INVOICE = [SCOPE_INVOICE_READ, SCOPE_INVOICE_SEND]
_S_ESTIMATE = [SCOPE_ESTIMATE_READ, SCOPE_ESTIMATE_SEND]


CAPABILITIES = [
    {
        "capability_id": "wave.list_businesses",
        "provider": "wave",
        "description": "List the user's businesses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                **_page_props(),
                "is_archived": _b("Filter by archived state; omit for all"),
            },
        },
        "required_scopes": [SCOPE_BUSINESS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.get_business",
        "provider": "wave",
        "description": "Fetch a business by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"business_id": _business_id()},
            "required": ["business_id"],
        },
        "required_scopes": [SCOPE_BUSINESS_READ],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.list_customers",
        "provider": "wave",
        "description": "List customers in a business",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_id": _business_id(),
                **_page_props(),
                "email": _s("Only customers with this exact email"),
                **_modified_props(),
                "sort": _sort(_SORT_BASE, "Sort order, newest first by default"),
            },
            "required": ["business_id"],
        },
        "required_scopes": _R_CUSTOMER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.create_customer",
        "provider": "wave",
        "description": "Create a customer and return its contact details",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_id": _business_id(),
                "name": _s("Customer or company name"),
                **_contact_props(),
            },
            "required": ["business_id", "name"],
        },
        "required_scopes": _W_CUSTOMER,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.list_invoices",
        "provider": "wave",
        "description": "List invoices for a business",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_id": _business_id(),
                **_page_props(),
                "status": {
                    "type": "string",
                    "enum": _INVOICE_STATUSES,
                    "description": "Only invoices in this status",
                },
                "customer_id": _ref(*_CUSTOMER_ID),
                "currency": _s("Only invoices in this currency code"),
                "invoice_number": _s("Only the invoice with this number"),
                "invoice_date_start": _s("Earliest invoice date, YYYY-MM-DD"),
                "invoice_date_end": _s("Latest invoice date, YYYY-MM-DD"),
                "source_id": _s("Only invoices created from this source ID"),
                "amount_due": _decimal("Only invoices with exactly this amount due"),
                **_modified_props(),
                "sort": _sort(_INVOICE_SORT, "Sort order, newest first by default"),
            },
            "required": ["business_id"],
        },
        "required_scopes": _R_INVOICE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.create_invoice",
        "provider": "wave",
        "description": "Create a DRAFT or SAVED invoice and return its number and totals",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_id": _business_id(),
                "customer_id": _ref(*_CUSTOMER_ID),
                "items": _line_items(
                    ["product_id"], "Sales taxes on the line; no tax when omitted"
                ),
                "status": {
                    "type": "string",
                    "enum": ["DRAFT", "SAVED"],
                    "description": "Start as DRAFT or SAVED; DRAFT by default",
                },
                "invoice_date": _s("Issue date, YYYY-MM-DD; today when omitted"),
                "due_date": _s("Due date, YYYY-MM-DD; business terms when omitted"),
                "invoice_number": _s("Unique invoice number; next number when omitted"),
                **_document_props("invoice"),
            },
            "required": ["business_id", "customer_id", "items"],
        },
        "required_scopes": _W_INVOICE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "wave.run_query",
        "provider": "wave",
        "description": "Run a raw GraphQL query or mutation; can change any data the token reaches",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": _s("GraphQL document to run"),
                "variables": {
                    "type": "object",
                    "description": "Variables referenced by the query",
                },
            },
            "required": ["query"],
        },
        "required_scopes": _READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Identity and reference data ----------------------------------------
    _cap("wave.get_me", "Get the signed-in Wave user", {}, [], [SCOPE_USER_READ]),
    _cap(
        "wave.list_currencies",
        "List currencies Wave supports",
        {},
        [],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.get_currency",
        "Get one currency",
        {"code": _s("Currency code such as USD, from wave.list_currencies")},
        ["code"],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.list_countries",
        "List countries Wave supports",
        {},
        [],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.get_country",
        "Get a country with its provinces",
        {"code": _s("Country code such as US, from wave.list_countries")},
        ["code"],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.get_province",
        "Get a province or state",
        {"code": _s("ISO 3166-2 code such as US-CA, from wave.get_country")},
        ["code"],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.list_account_types",
        "List chart of accounts types",
        {},
        [],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.list_account_subtypes",
        "List chart of accounts subtypes",
        {},
        [],
        [SCOPE_BUSINESS_READ],
    ),
    _cap(
        "wave.get_invoice_estimate_settings",
        "Get a business's invoice and estimate branding settings",
        {"business_id": _business_id()},
        ["business_id"],
        [SCOPE_BUSINESS_READ],
    ),
    # -- Customers ----------------------------------------------------------
    _biz_get(
        "wave.get_customer",
        "Get a customer with balances",
        "customer_id",
        _CUSTOMER_ID,
        _R_CUSTOMER,
    ),
    _cap(
        "wave.update_customer",
        "Change a customer's details; only the fields given are changed",
        {
            "customer_id": _ref(*_CUSTOMER_ID),
            "name": _s("Customer or company name"),
            **_contact_props(),
        },
        ["customer_id"],
        _W_CUSTOMER,
        destructive=True,
    ),
    _cap(
        "wave.delete_customer",
        "Delete a customer; the API has no way to restore it",
        {"customer_id": _ref(*_CUSTOMER_ID)},
        ["customer_id"],
        _W_CUSTOMER,
        destructive=True,
    ),
    # -- Accounts -----------------------------------------------------------
    _cap(
        "wave.list_accounts",
        "List the chart of accounts",
        {
            "business_id": _business_id(),
            **_page_props(),
            "types": {
                "type": "array",
                "items": {"type": "string", "enum": _ACCOUNT_TYPES},
                "description": "Only accounts of these types",
            },
            "subtypes": {
                "type": "array",
                "items": {"type": "string", "enum": _ACCOUNT_SUBTYPES},
                "description": "Only accounts of these subtypes",
            },
            "excluded_subtypes": {
                "type": "array",
                "items": {"type": "string", "enum": _ACCOUNT_SUBTYPES},
                "description": "Leave out accounts of these subtypes",
            },
            "is_archived": _b("List archived accounts instead of active ones"),
        },
        ["business_id"],
        _R_ACCOUNT,
    ),
    _biz_get(
        "wave.get_account",
        "Get an account with its balance",
        "account_id",
        _ACCOUNT_ID,
        _R_ACCOUNT,
    ),
    _cap(
        "wave.create_account",
        "Create an account in the chart of accounts",
        {
            "business_id": _business_id(),
            "name": _s("Account name"),
            "subtype": {
                "type": "string",
                "enum": _ACCOUNT_CREATE_SUBTYPES,
                "description": "Account subtype from wave.list_account_subtypes",
            },
            "currency": _s("Currency code; the business currency when omitted"),
            "description": _s("Account description"),
            "display_id": _s("Your own account number"),
        },
        ["business_id", "name", "subtype"],
        _W_ACCOUNT,
        destructive=True,
    ),
    _cap(
        "wave.update_account",
        "Rename or relabel an account",
        {
            "account_id": _ref(*_ACCOUNT_ID),
            "sequence": {
                "type": "integer",
                "description": "Current sequence value from wave.get_account",
            },
            "name": _s("New account name"),
            "description": _s("New account description"),
            "display_id": _s("New account number"),
        },
        ["account_id", "sequence"],
        _W_ACCOUNT,
        destructive=True,
    ),
    _cap(
        "wave.archive_account",
        "Archive an account; it then appears only when listing archived accounts",
        {"account_id": _ref(*_ACCOUNT_ID)},
        ["account_id"],
        _W_ACCOUNT,
        destructive=True,
    ),
    # -- Products -----------------------------------------------------------
    _cap(
        "wave.list_products",
        "List products and services",
        {
            "business_id": _business_id(),
            **_page_props(),
            "is_sold": _b("Only products you sell"),
            "is_bought": _b("Only products you buy"),
            "is_archived": _b("List archived products instead of active ones"),
            **_modified_props(),
            "sort": _sort(_SORT_BASE, "Sort order, newest first by default"),
        },
        ["business_id"],
        _R_PRODUCT,
    ),
    _biz_get(
        "wave.get_product",
        "Get a product or service",
        "product_id",
        _PRODUCT_ID,
        _R_PRODUCT,
    ),
    _cap(
        "wave.create_product",
        "Create a product or service",
        {
            "business_id": _business_id(),
            "name": _s("Product name"),
            "unit_price": _decimal("Price per unit in the business currency"),
            "description": _s("Product description"),
            "default_sales_tax_ids": {
                "type": "array",
                "items": _ref(*_SALES_TAX_ID),
                "description": "Sales taxes applied by default",
            },
            "income_account_id": _ref(
                "wave.list_accounts", "Income account from wave.list_accounts"
            ),
            "expense_account_id": _ref(
                "wave.list_accounts", "Expense account from wave.list_accounts"
            ),
        },
        ["business_id", "name", "unit_price"],
        _W_PRODUCT,
        destructive=True,
    ),
    _cap(
        "wave.update_product",
        "Update a product or service",
        {
            "product_id": _ref(*_PRODUCT_ID),
            "name": _s("Product name"),
            "unit_price": _decimal("Price per unit in the business currency"),
            "description": _s("Product description"),
            "default_sales_tax_ids": {
                "type": "array",
                "items": _ref(*_SALES_TAX_ID),
                "description": "Sales taxes applied by default",
            },
            "income_account_id": _ref(
                "wave.list_accounts", "Income account from wave.list_accounts"
            ),
            "expense_account_id": _ref(
                "wave.list_accounts", "Expense account from wave.list_accounts"
            ),
        },
        ["product_id"],
        _W_PRODUCT,
        destructive=True,
    ),
    _cap(
        "wave.archive_product",
        "Archive a product; it then appears only when listing archived products",
        {"product_id": _ref(*_PRODUCT_ID)},
        ["product_id"],
        _W_PRODUCT,
        destructive=True,
    ),
    # -- Sales taxes --------------------------------------------------------
    _cap(
        "wave.list_sales_taxes",
        "List sales taxes with their current rate",
        {
            "business_id": _business_id(),
            **_page_props(),
            "is_archived": _b("List archived taxes instead of active ones"),
            **_modified_props(),
        },
        ["business_id"],
        _R_SALES_TAX,
    ),
    _biz_get(
        "wave.get_sales_tax",
        "Get a sales tax with its rate history",
        "sales_tax_id",
        _SALES_TAX_ID,
        _R_SALES_TAX,
    ),
    _cap(
        "wave.create_sales_tax",
        "Create a sales tax that products and line items can apply",
        {
            "business_id": _business_id(),
            "name": _s("Tax name"),
            "abbreviation": _s("Short unique code, up to 10 characters", maxLength=10),
            "rate": _decimal("Rate as a decimal, 0.15 means 15%"),
            "description": _s("Tax description"),
            "tax_number": _s("Registration number from the tax authority"),
            "show_tax_number_on_invoices": _b("Print the tax number on invoices"),
            "is_compound": _b("Calculate on top of other taxes"),
            "is_recoverable": _b("Tax you pay can be deducted from tax collected"),
        },
        ["business_id", "name", "abbreviation", "rate"],
        _W_SALES_TAX,
        destructive=True,
    ),
    _cap(
        "wave.update_sales_tax",
        "Update a sales tax or add rate changes",
        {
            "sales_tax_id": _ref(*_SALES_TAX_ID),
            "name": _s("Tax name"),
            "abbreviation": _s("Short unique code, up to 10 characters", maxLength=10),
            "description": _s("Tax description"),
            "tax_number": _s("Registration number from the tax authority"),
            "show_tax_number_on_invoices": _b("Print the tax number on invoices"),
            "rates": {
                "type": "array",
                "description": "Full rate history with effective dates",
                "items": {
                    "type": "object",
                    "properties": {
                        "effective": _s("Date the rate starts, YYYY-MM-DD"),
                        "rate": _decimal("Rate as a decimal, 0.15 means 15%"),
                    },
                    "required": ["effective", "rate"],
                },
            },
        },
        ["sales_tax_id"],
        _W_SALES_TAX,
        destructive=True,
    ),
    _cap(
        "wave.archive_sales_tax",
        "Archive a sales tax; it then appears only when listing archived taxes",
        {"sales_tax_id": _ref(*_SALES_TAX_ID)},
        ["sales_tax_id"],
        _W_SALES_TAX,
        destructive=True,
    ),
    # -- Vendors ------------------------------------------------------------
    _cap(
        "wave.list_vendors",
        "List vendors with contact details and address",
        {
            "business_id": _business_id(),
            **_page_props(),
            "email": _s("Only vendors with this exact email"),
            **_modified_props(),
        },
        ["business_id"],
        _R_VENDOR,
    ),
    _biz_get(
        "wave.get_vendor",
        "Get a vendor with contact details and address",
        "vendor_id",
        ("wave.list_vendors", "Vendor from wave.list_vendors"),
        _R_VENDOR,
    ),
    # -- Invoices -----------------------------------------------------------
    _biz_get(
        "wave.get_invoice",
        "Get an invoice with line items and payments",
        "invoice_id",
        _INVOICE_ID,
        _R_INVOICE,
    ),
    _cap(
        "wave.update_invoice",
        "Change an invoice; only the fields given are changed, items are replaced",
        {
            "invoice_id": _ref(*_INVOICE_ID),
            "customer_id": _ref(*_CUSTOMER_ID),
            "items": {
                **_line_items(["product_id"]),
                "description": "Replaces all line items when given",
            },
            "status": {
                "type": "string",
                "enum": ["DRAFT", "SAVED"],
                "description": "Move between DRAFT and SAVED",
            },
            "invoice_date": _s("Issue date, YYYY-MM-DD"),
            "due_date": _s("Due date, YYYY-MM-DD"),
            "invoice_number": _s("Unique invoice number"),
            **_document_props("invoice"),
        },
        ["invoice_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.clone_invoice",
        "Copy an invoice into a new draft",
        {"invoice_id": _ref(*_INVOICE_ID)},
        ["invoice_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.delete_invoice",
        "Delete an invoice; the API has no way to restore it",
        {"invoice_id": _ref(*_INVOICE_ID)},
        ["invoice_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.approve_invoice",
        "Approve a draft invoice",
        {"invoice_id": _ref(*_INVOICE_ID)},
        ["invoice_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.send_invoice",
        "Email an invoice; the business must have email sending enabled",
        {"invoice_id": _ref(*_INVOICE_ID), **_send_props("invoice")},
        ["invoice_id", "to"],
        _S_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.mark_invoice_sent",
        "Mark an invoice as sent outside Wave",
        {
            "invoice_id": _ref(*_INVOICE_ID),
            "send_method": {
                "type": "string",
                "enum": _SEND_METHODS,
                "description": "How the invoice reached the customer",
            },
            "sent_at": _s("When it was sent, ISO 8601; now when omitted"),
        },
        ["invoice_id", "send_method"],
        _W_INVOICE,
        destructive=True,
    ),
    # -- Invoice payments ---------------------------------------------------
    _biz_get(
        "wave.get_invoice_payment",
        "Get one invoice payment with its account and invoice",
        "invoice_payment_id",
        "Payment ID from the payments list of wave.get_invoice",
        _R_INVOICE,
    ),
    _cap(
        "wave.record_invoice_payment",
        "Record a payment received outside Wave against an invoice",
        {
            "invoice_id": _ref(*_INVOICE_ID),
            "payment_account_id": _PAYMENT_ACCOUNT,
            "amount": _decimal("Amount received"),
            "payment_date": _s("Date received, YYYY-MM-DD"),
            "payment_method": {
                "type": "string",
                "enum": _PAYMENT_METHODS + ["UNSPECIFIED"],
                "description": "How the customer paid",
            },
            "exchange_rate": _decimal(
                "Invoice to payment account currency rate; 1 when they match"
            ),
            "memo": _s("Payment notes"),
        },
        [
            "invoice_id",
            "payment_account_id",
            "amount",
            "payment_date",
            "payment_method",
            "exchange_rate",
        ],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.update_invoice_payment",
        "Update a recorded invoice payment",
        {
            "invoice_payment_id": _s(
                "Payment ID from the payments list of wave.get_invoice"
            ),
            "payment_account_id": _PAYMENT_ACCOUNT,
            "amount": _decimal("Amount received"),
            "payment_date": _s("Date received, YYYY-MM-DD"),
            "payment_method": {
                "type": "string",
                "enum": _PAYMENT_METHODS + ["UNSPECIFIED"],
                "description": "How the customer paid",
            },
            "exchange_rate": _decimal("Rate to the account currency"),
            "memo": _s("Payment notes"),
        },
        ["invoice_payment_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.delete_invoice_payment",
        "Delete a recorded invoice payment",
        {
            "invoice_payment_id": _s(
                "Payment ID from the payments list of wave.get_invoice"
            )
        },
        ["invoice_payment_id"],
        _W_INVOICE,
        destructive=True,
    ),
    _cap(
        "wave.send_invoice_payment_receipt",
        "Email a payment receipt to the customer",
        {
            "invoice_id": _ref(*_INVOICE_ID),
            "invoice_payment_id": _s(
                "Payment ID from the payments list of wave.get_invoice"
            ),
            **_send_props("invoice"),
        },
        ["invoice_id", "invoice_payment_id", "to"],
        _S_INVOICE,
        destructive=True,
    ),
    # -- Money transactions -------------------------------------------------
    _cap(
        "wave.create_money_transaction",
        "Record a bank or card transaction in the books",
        {"business_id": _business_id(), **_money_transaction_props()},
        [
            "business_id",
            "external_id",
            "date",
            "description",
            "anchor",
            "line_items",
        ],
        [SCOPE_TRANSACTION_WRITE],
        destructive=True,
    ),
    _cap(
        "wave.create_money_transactions",
        "Record several bank or card transactions in one call",
        {
            "business_id": _business_id(),
            "transactions": {
                "type": "array",
                "minItems": 1,
                "description": "Transactions to record, each with its own external_id",
                "items": {
                    "type": "object",
                    "properties": _money_transaction_props(),
                    "required": [
                        "external_id",
                        "date",
                        "description",
                        "anchor",
                        "line_items",
                    ],
                },
            },
        },
        ["business_id", "transactions"],
        [SCOPE_TRANSACTION_WRITE],
        destructive=True,
    ),
    # -- Estimates ----------------------------------------------------------
    _cap(
        "wave.list_estimates",
        "List estimates with status, totals and amount due",
        {
            "business_id": _business_id(),
            **_page_props(),
            "status": {
                "type": "string",
                "enum": [
                    "ACCEPTED",
                    "ACTIVE",
                    "APPROVED",
                    "CONVERTED",
                    "DRAFT",
                    "EXPIRED",
                    "PAID",
                    "PARTIAL",
                    "REJECTED",
                    "SENT",
                    "UNPAID",
                    "VIEWED",
                ],
                "description": "Only estimates in this status",
            },
            "customer_id": _ref(*_CUSTOMER_ID),
            "currency": _s("Only estimates in this currency code"),
            "estimate_number": _s("Only the estimate with this number"),
            "estimate_date_start": _s("Earliest estimate date, YYYY-MM-DD"),
            "estimate_date_end": _s("Latest estimate date, YYYY-MM-DD"),
            "amount_due": _decimal("Only estimates with exactly this amount due"),
            **_modified_props(),
            "sort": {
                "type": "string",
                "enum": _ESTIMATE_SORT,
                "description": "Sort order, newest first by default",
            },
        },
        ["business_id"],
        _R_ESTIMATE,
    ),
    _biz_get(
        "wave.get_estimate",
        "Get an estimate with line items and deposits",
        "estimate_id",
        _ESTIMATE_ID,
        _R_ESTIMATE,
    ),
    _biz_get(
        "wave.get_estimate_payment",
        "Get an estimate deposit payment",
        "estimate_payment_id",
        "Payment ID from the payments list of wave.get_estimate",
        _R_ESTIMATE,
    ),
    _cap(
        "wave.create_estimate",
        "Create a draft estimate",
        {
            "business_id": _business_id(),
            "customer_id": _ref(*_CUSTOMER_ID),
            "items": _line_items(["product_id", "unit_price"], with_name=True),
            "estimate_date": _s("Issue date, YYYY-MM-DD; today when omitted"),
            "due_date": _s("Expiry date, YYYY-MM-DD; business terms when omitted"),
            **_document_props("estimate"),
            **_estimate_extra_props(),
        },
        ["business_id", "customer_id", "items"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.update_estimate",
        "Update an estimate; Wave needs the core fields on every update",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            "customer_id": _ref(*_CUSTOMER_ID),
            "status": {
                "type": "string",
                "enum": [
                    "ACCEPTED",
                    "APPROVED",
                    "CONVERTED",
                    "DRAFT",
                    "EXPIRED",
                    "REJECTED",
                    "SENT",
                    "VIEWED",
                ],
                "description": "Estimate status, current value from wave.get_estimate",
            },
            "estimate_date": _s("Issue date, YYYY-MM-DD"),
            "due_date": _s("Expiry date, YYYY-MM-DD"),
            "items": {
                **_line_items(["product_id", "unit_price"], with_name=True),
                "description": "Replaces all line items when given",
            },
            **_document_props("estimate"),
            **_estimate_extra_props(),
        },
        [
            "estimate_id",
            "customer_id",
            "status",
            "title",
            "estimate_date",
            "due_date",
            "currency",
            "exchange_rate",
        ],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.delete_estimate",
        "Delete an estimate; the API has no way to restore it",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.clone_estimate",
        "Copy an estimate into a new draft",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.approve_estimate",
        "Approve a draft estimate",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.convert_estimate_to_invoice",
        "Turn an estimate into an invoice",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        [SCOPE_ESTIMATE_READ, SCOPE_INVOICE_WRITE, SCOPE_ESTIMATE_WRITE],
        destructive=True,
    ),
    _cap(
        "wave.mark_estimate_sent",
        "Mark an estimate as sent outside Wave",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            "send_method": {
                "type": "string",
                "enum": _SEND_METHODS,
                "description": "How the estimate reached the customer",
            },
            "sent_at": _s("When it was sent, ISO 8601; now when omitted"),
        },
        ["estimate_id", "send_method"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.mark_estimate_accepted",
        "Mark an estimate as accepted by the customer",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.reset_estimate_acceptance",
        "Clear the customer's acceptance of an estimate",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.send_estimate",
        "Email an estimate to the customer",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            **_send_props("estimate"),
            "hide_grand_total": _b("Hide the grand total in the email"),
            "include_attachments": _b("Include the estimate's attachments"),
        },
        ["estimate_id", "to"],
        _S_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.generate_estimate_pdf",
        "Generate a PDF of an estimate and return its URL",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.send_estimate_acceptance_email",
        "Email the customer that their estimate acceptance was recorded",
        {"estimate_id": _ref(*_ESTIMATE_ID)},
        ["estimate_id"],
        _S_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.record_estimate_deposit_payment",
        "Record a deposit received outside Wave against an estimate",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            "amount": _decimal("Deposit amount received"),
            "payment_date": _s("Date received, YYYY-MM-DD"),
            "payment_method": {
                "type": "string",
                "enum": _PAYMENT_METHODS,
                "description": "How the customer paid",
            },
            "payment_account_id": _PAYMENT_ACCOUNT,
            "memo": _s("Payment notes"),
        },
        ["estimate_id", "amount", "payment_date", "payment_method"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.update_estimate_deposit_payment",
        "Update a recorded estimate deposit",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            "estimate_payment_id": _s(
                "Payment ID from the payments list of wave.get_estimate"
            ),
            "amount": _decimal("Deposit amount received"),
            "payment_date": _s("Date received, YYYY-MM-DD"),
            "payment_method": {
                "type": "string",
                "enum": _PAYMENT_METHODS,
                "description": "How the customer paid",
            },
            "payment_account_id": _PAYMENT_ACCOUNT,
            "memo": _s("Payment notes"),
        },
        ["estimate_id", "estimate_payment_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.delete_estimate_payment",
        "Delete a recorded estimate deposit",
        {
            "estimate_payment_id": _s(
                "Payment ID from the payments list of wave.get_estimate"
            )
        },
        ["estimate_payment_id"],
        _W_ESTIMATE,
        destructive=True,
    ),
    _cap(
        "wave.send_estimate_deposit_receipt",
        "Email a deposit receipt to the customer",
        {
            "estimate_id": _ref(*_ESTIMATE_ID),
            "estimate_payment_id": _s(
                "Payment ID from the payments list of wave.get_estimate"
            ),
            **_send_props("estimate"),
        },
        ["estimate_id", "estimate_payment_id", "to"],
        _S_ESTIMATE,
        destructive=True,
    ),
]


def _register_scope_options() -> None:
    by_scope = {opt["scope"]: opt for opt in _SCOPE_OPTIONS}
    for cap in CAPABILITIES:
        listed = any(
            cap["capability_id"] in opt["capabilities"] for opt in _SCOPE_OPTIONS
        )
        if not listed:
            by_scope[cap["required_scopes"][-1]]["capabilities"].append(
                cap["capability_id"]
            )


_register_scope_options()
