"""Revolut capability declarations for the ConnectorService contract."""

CAPABILITIES = [
    {
        "capability_id": "revolut.list_accounts",
        "provider": "revolut",
        "description": "List all business accounts with balances per currency",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["accounts:read"],
        "scope_options": [
            {
                "scope": "accounts:read",
                "label": "View business accounts and balances",
                "capabilities": ["revolut.list_accounts", "revolut.get_account"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "revolut.get_account",
        "provider": "revolut",
        "description": "Get a single account by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "The account UUID",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["accounts:read"],
        "scope_options": [
            {
                "scope": "accounts:read",
                "label": "View business accounts and balances",
                "capabilities": ["revolut.list_accounts", "revolut.get_account"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "revolut.list_counterparties",
        "provider": "revolut",
        "description": "List counterparties (payment recipients)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "description": "Page size, up to 1000. Defaults to 100.",
                },
                "created_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Return counterparties created before this time; use the last created_at.",
                },
                "name": {
                    "type": "string",
                    "description": "Filter by counterparty name; partial matches are allowed.",
                },
                "account_no": {
                    "type": "string",
                    "description": "Filter by exact account number.",
                },
                "sort_code": {
                    "type": "string",
                    "description": "Filter by exact UK sort code; use together with account_no.",
                },
                "iban": {
                    "type": "string",
                    "description": "Filter by exact IBAN.",
                },
                "bic": {
                    "type": "string",
                    "description": "Filter by exact BIC; use together with iban.",
                },
            },
        },
        "required_scopes": ["counterparties:read"],
        "scope_options": [
            {
                "scope": "counterparties:read",
                "label": "View counterparties",
                "capabilities": ["revolut.list_counterparties"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "revolut.create_counterparty",
        "provider": "revolut",
        "destructive": True,
        "description": (
            "Add a payee by Revtag or bank details; "
            "get_counterparty_fields lists the fields per country"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "profile_type": {
                    "type": "string",
                    "enum": ["personal", "business"],
                    "description": "Type of counterparty profile",
                },
                "revtag": {
                    "type": "string",
                    "description": "Revtag of a Revolut user to add; use with name and profile_type.",
                },
                "name": {
                    "type": "string",
                    "description": "Name for a Revtag add; use company_name or individual_name for banks.",
                },
                "company_name": {
                    "type": "string",
                    "description": "Business name, for a business bank account added without Revtag.",
                },
                "phone": {
                    "type": "string",
                    "description": "Phone number (for Revolut-to-Revolut)",
                    "maxLength": 20,
                },
                "bank_country": {
                    "type": "string",
                    "description": "Bank country code (ISO 3166-1 alpha-2)",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency code (ISO 4217)",
                },
                "account_no": {
                    "type": "string",
                    "description": "Account number",
                },
                "sort_code": {
                    "type": "string",
                    "description": "Sort code (UK)",
                },
                "iban": {
                    "type": "string",
                    "description": "IBAN",
                },
                "bic": {
                    "type": "string",
                    "description": "BIC/SWIFT code",
                },
                "routing_number": {
                    "type": "string",
                    "description": "US routing number, for USD accounts.",
                },
                "clabe": {
                    "type": "string",
                    "description": "CLABE, for Mexican SWIFT accounts.",
                },
                "ifsc": {
                    "type": "string",
                    "description": "IFSC code, for INR accounts.",
                },
                "bsb_code": {
                    "type": "string",
                    "description": "BSB number, for AUD accounts.",
                },
                "route": {
                    "type": "string",
                    "enum": ["ach", "fedwire", "swift"],
                    "description": "US routing method when it differs from the default.",
                },
                "bank_number": {
                    "type": "string",
                    "description": "Brazilian bank code (COMPE), for BR accounts.",
                    "maxLength": 3,
                },
                "branch_code": {
                    "type": "string",
                    "description": "Brazilian branch code, for BR accounts.",
                    "maxLength": 4,
                },
                "account_type": {
                    "type": "string",
                    "enum": ["checking", "savings"],
                    "description": "Bank account type; needed for BR, CO and CL accounts.",
                },
                "tax_id": {
                    "type": "string",
                    "description": "Recipient tax ID, where get_counterparty_fields asks for it.",
                    "maxLength": 20,
                },
                "national_id": {
                    "type": "string",
                    "description": "National ID number, for personal CO accounts.",
                },
                "business_registration_id": {
                    "type": "string",
                    "description": "Company registration number, for business LK accounts.",
                    "maxLength": 64,
                },
            },
        },
        "required_scopes": ["counterparties:write"],
        "scope_options": [
            {
                "scope": "counterparties:write",
                "label": "Create and manage counterparties",
                "capabilities": ["revolut.create_counterparty"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "revolut.create_payment",
        "provider": "revolut",
        "destructive": True,
        "description": "Send a payment to a counterparty now; use create_payment_draft to schedule",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Source account UUID",
                },
                "counterparty_id": {
                    "type": "string",
                    "description": "Target counterparty UUID",
                },
                "amount": {
                    "type": "number",
                    "description": "Payment amount",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency code (ISO 4217)",
                },
                "receiver_account_id": {
                    "type": "string",
                    "description": "Counterparty bank account ID from get_counterparty, when it has several.",
                },
                "receiver_card_id": {
                    "type": "string",
                    "description": "Counterparty card ID from get_counterparty, for card transfers.",
                },
                "charge_bearer": {
                    "type": "string",
                    "enum": ["shared", "debtor", "prefer_debtor"],
                    "description": "Who pays transfer fees when the route has them.",
                },
                "transfer_reason_code": {
                    "type": "string",
                    "description": "Reason code from list_transfer_reasons, required for some countries.",
                },
                "exchange_reason_code": {
                    "type": "string",
                    "description": "Reason code from list_exchange_reasons, required for some FX payments.",
                },
                "name_validation_id": {
                    "type": "string",
                    "description": "ID returned by validate_account_name for a confirmed payee.",
                },
                "request_id": {
                    "type": "string",
                    "description": (
                        "Idempotency key; UUID4 auto-generated when omitted. "
                        "Max 40 chars."
                    ),
                    "maxLength": 40,
                },
                "reference": {
                    "type": "string",
                    "description": "Payment reference/description",
                    "maxLength": 140,
                },
                "fiscal_code": {
                    "type": "string",
                    "description": "Payer fiscal code, needed for payments to the Romanian tax authority.",
                    "maxLength": 50,
                },
            },
            "required": [
                "account_id",
                "counterparty_id",
                "amount",
                "currency",
                "request_id",
            ],
        },
        "required_scopes": ["payments:write"],
        "scope_options": [
            {
                "scope": "payments:write",
                "label": "Create payments",
                "capabilities": ["revolut.create_payment"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "revolut.create_transfer",
        "provider": "revolut",
        "destructive": True,
        "description": "Transfer funds between own accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_account_id": {
                    "type": "string",
                    "description": "Source account UUID",
                },
                "target_account_id": {
                    "type": "string",
                    "description": "Target account UUID",
                },
                "amount": {
                    "type": "number",
                    "description": "Transfer amount",
                },
                "currency": {
                    "type": "string",
                    "description": "Currency code (ISO 4217)",
                },
                "request_id": {
                    "type": "string",
                    "description": (
                        "Idempotency key; UUID4 auto-generated when omitted. "
                        "Max 40 chars."
                    ),
                    "maxLength": 40,
                },
                "reference": {
                    "type": "string",
                    "description": "Transfer reference/description",
                },
            },
            "required": [
                "source_account_id",
                "target_account_id",
                "amount",
                "currency",
                "request_id",
            ],
        },
        "required_scopes": ["transfers:write"],
        "scope_options": [
            {
                "scope": "transfers:write",
                "label": "Transfer between own accounts",
                "capabilities": ["revolut.create_transfer"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "revolut.get_exchange_rate",
        "provider": "revolut",
        "description": "Get live currency exchange rate",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_currency": {
                    "type": "string",
                    "description": "Source currency code (ISO 4217)",
                },
                "to_currency": {
                    "type": "string",
                    "description": "Target currency code (ISO 4217)",
                },
                "amount": {
                    "type": "number",
                    "description": "Optional amount to get fee estimate",
                },
            },
            "required": ["from_currency", "to_currency"],
        },
        "required_scopes": ["exchange:read"],
        "scope_options": [
            {
                "scope": "exchange:read",
                "label": "View exchange rates",
                "capabilities": ["revolut.get_exchange_rate"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "revolut.exchange_currency",
        "provider": "revolut",
        "destructive": True,
        "description": "Execute a currency exchange between accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_account_id": {
                    "type": "string",
                    "description": "Source account UUID",
                },
                "from_currency": {
                    "type": "string",
                    "description": "Source currency code (ISO 4217)",
                },
                "amount": {
                    "type": "number",
                    "description": "Amount to exchange (in source currency)",
                },
                "to_account_id": {
                    "type": "string",
                    "description": "Target account UUID",
                },
                "to_currency": {
                    "type": "string",
                    "description": "Target currency code (ISO 4217)",
                },
                "exchange_reason_code": {
                    "type": "string",
                    "description": "Reason code from list_exchange_reasons, required for some exchanges.",
                },
                "request_id": {
                    "type": "string",
                    "description": (
                        "Idempotency key; UUID4 auto-generated when omitted. "
                        "Max 40 chars."
                    ),
                    "maxLength": 40,
                },
                "reference": {
                    "type": "string",
                    "description": "Exchange reference/description",
                },
            },
            "required": [
                "from_account_id",
                "from_currency",
                "amount",
                "to_account_id",
                "to_currency",
                "request_id",
            ],
        },
        "required_scopes": ["exchange:write"],
        "scope_options": [
            {
                "scope": "exchange:write",
                "label": "Execute currency exchanges",
                "capabilities": ["revolut.exchange_currency"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "revolut.list_transactions",
        "provider": "revolut",
        "description": "List transactions with optional date and type filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Start date filter (ISO 8601)",
                },
                "to_date": {
                    "type": "string",
                    "format": "date-time",
                    "description": "End date filter (ISO 8601)",
                },
                "counterparty_id": {
                    "type": "string",
                    "description": "Counterparty ID from list_counterparties; filters the fetched page only.",
                    "x-enum-from": "revolut.list_counterparties",
                },
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Number of transactions to return",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "atm",
                        "card_payment",
                        "card_refund",
                        "card_chargeback",
                        "card_credit",
                        "exchange",
                        "transfer",
                        "loan",
                        "fee",
                        "refund",
                        "topup",
                        "topup_return",
                        "tax",
                        "tax_refund",
                        "charge",
                        "charge_refund",
                        "rev_payment",
                    ],
                    "description": "Filter by transaction type",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only transactions on this account ID from list_accounts.",
                    "x-enum-from": "revolut.list_accounts",
                },
                "request_id": {
                    "type": "string",
                    "description": "Only transactions created with this request_id.",
                },
                "state": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "created",
                            "pending",
                            "completed",
                            "declined",
                            "failed",
                            "reverted",
                        ],
                    },
                    "description": "Only transactions in these states.",
                },
            },
        },
        "required_scopes": ["transactions:read"],
        "scope_options": [
            {
                "scope": "transactions:read",
                "label": "View transaction history",
                "capabilities": [
                    "revolut.list_transactions",
                    "revolut.get_transaction",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "revolut.get_transaction",
        "provider": "revolut",
        "description": "Get a single transaction by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transaction_id": {
                    "type": "string",
                    "description": "Transaction UUID or request_id",
                },
                "id_type": {
                    "type": "string",
                    "enum": ["id", "request_id"],
                    "default": "id",
                    "description": "Type of ID being provided",
                },
            },
            "required": ["transaction_id"],
        },
        "required_scopes": ["transactions:read"],
        "scope_options": [
            {
                "scope": "transactions:read",
                "label": "View transaction history",
                "capabilities": [
                    "revolut.list_transactions",
                    "revolut.get_transaction",
                ],
                "default": True,
            },
        ],
    },
]

SCOPE_READ = "READ"
SCOPE_WRITE = "WRITE"
SCOPE_PAY = "PAY"

_SCOPE_OPTIONS = {
    SCOPE_READ: {
        "scope": SCOPE_READ,
        "label": "Read accounts, cards, team, expenses and settings",
        "capabilities": [],
        "default": True,
    },
    SCOPE_WRITE: {
        "scope": SCOPE_WRITE,
        "label": "Manage cards, counterparties, drafts, team, accounting and webhooks",
        "capabilities": [],
        "default": False,
    },
    SCOPE_PAY: {
        "scope": SCOPE_PAY,
        "label": "Quote transfers and send money with payout links",
        "capabilities": [],
        "default": False,
    },
}


def _p(type_, description, **extra):
    return {"type": type_, "description": description, **extra}


def _id(description, source):
    return _p("string", description, **{"x-enum-from": source})


def _cap(
    capability_id,
    description,
    properties=None,
    required=(),
    scopes=(SCOPE_READ,),
    destructive=False,
):
    cap = {
        "capability_id": capability_id,
        "provider": "revolut",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties or {},
            "required": list(required),
        },
        "required_scopes": list(scopes),
        "scope_options": [_SCOPE_OPTIONS[scope] for scope in scopes],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_ACCOUNT_ID = _id("Account ID from list_accounts.", "revolut.list_accounts")
_COUNTERPARTY_ID = _id(
    "Counterparty ID from list_counterparties.", "revolut.list_counterparties"
)
_CARD_ID = _id("Card ID from list_cards.", "revolut.list_cards")
_CARD_INVITATION_ID = _id(
    "Card invitation ID from list_card_invitations.", "revolut.list_card_invitations"
)
_EXPENSE_ID = _id("Expense ID from list_expenses.", "revolut.list_expenses")
_PAYMENT_DRAFT_ID = _id(
    "Payment draft ID from list_payment_drafts.", "revolut.list_payment_drafts"
)
_DRAFT_PAYMENT_ID = _p("string", "Payment ID inside the draft, from get_payment_draft.")
_PAYOUT_LINK_ID = _id(
    "Payout link ID from list_payout_links.", "revolut.list_payout_links"
)
_TEAM_MEMBER_ID = _id(
    "Team member ID from list_team_members.", "revolut.list_team_members"
)
_ROLE_ID = _id(
    "Role ID from list_roles, such as a UUID or OWNER.", "revolut.list_roles"
)
_DEPARTMENT_ID = _id("Department ID from list_departments.", "revolut.list_departments")
_ACCOUNTING_CATEGORY_ID = _id(
    "Accounting category ID from list_accounting_categories.",
    "revolut.list_accounting_categories",
)
_LABEL_GROUP_ID = _id(
    "Label group ID from list_label_groups.", "revolut.list_label_groups"
)
_LABEL_ID = _id("Label ID from list_labels.", "revolut.list_labels")
_TAX_RATE_ID = _id("Tax rate ID from list_tax_rates.", "revolut.list_tax_rates")
_WEBHOOK_ID = _id("Webhook ID from list_webhooks.", "revolut.list_webhooks")

_REQUEST_ID = _p(
    "string",
    "Idempotency key; UUID4 auto-generated when omitted. Max 40 chars.",
    maxLength=40,
)
_AMOUNT = _p("number", "Amount in major units, such as 10.50.")
_CURRENCY = _p("string", "Three-letter ISO 4217 currency code, such as GBP.")
_CREATED_BEFORE = _p(
    "string",
    "Return items created before this time; pass the last created_at to page.",
    format="date-time",
)
_PAGE_TOKEN = _p("string", "next_page_token from the previous page.")


def _limit(maximum):
    return _p(
        "integer",
        f"Page size, up to {maximum}. Defaults to 100.",
        minimum=1,
        maximum=maximum,
    )


_RECEIVER = {
    "counterparty_id": _COUNTERPARTY_ID,
    "receiver_account_id": _p(
        "string",
        "Counterparty bank account ID from get_counterparty, when it has several.",
    ),
    "receiver_card_id": _p(
        "string", "Counterparty card ID from get_counterparty, for card transfers."
    ),
}
_CHARGE_BEARER = _p(
    "string",
    "Who pays transfer fees when the route has them.",
    enum=["shared", "debtor", "prefer_debtor"],
)
_DRAFT_CHARGE_BEARER = _p(
    "string",
    "Who pays transfer fees when the route has them.",
    enum=["shared", "debtor"],
)
_TRANSFER_REASON = _p(
    "string", "Reason code from list_transfer_reasons, required for some countries."
)
_EXCHANGE_REASON = _p(
    "string", "Reason code from list_exchange_reasons, required for some FX transfers."
)
_ADDRESS = _p(
    "object",
    "Address as {street_line1, street_line2, region, city, country, postcode}.",
    properties={
        "street_line1": _p("string", "First street line.", maxLength=100),
        "street_line2": _p("string", "Second street line.", maxLength=100),
        "region": _p("string", "Region, state or province.", maxLength=50),
        "city": _p("string", "City name.", maxLength=50),
        "country": _p("string", "Two-letter ISO 3166 country code."),
        "postcode": _p("string", "Postcode.", maxLength=15),
    },
    required=["street_line1", "city", "country", "postcode"],
)
_INDIVIDUAL_NAME = _p(
    "object",
    "Person's name as {first_name, last_name}; use for personal accounts.",
    properties={
        "first_name": _p("string", "First name."),
        "last_name": _p("string", "Last name."),
    },
    required=["first_name", "last_name"],
)
_CARD_CATEGORIES = [
    "health",
    "general",
    "services",
    "airlines",
    "transport",
    "accommodation",
    "utilities",
    "shopping",
    "financial",
    "furniture",
    "hardware",
    "groceries",
    "fuel",
    "entertainment",
    "software",
    "restaurants",
    "advertising",
    "cash",
    "education",
    "government",
]
_CARD_CONTROLS = {
    "label": _p("string", "Card label shown in the Revolut app.", maxLength=30),
    "spending_limits": _p(
        "object",
        "Limits keyed single, day, week, month, quarter, year or all_time as {amount, currency}.",
    ),
    "spending_period": _p(
        "object", "Availability window as {start_date, end_date, end_date_action}."
    ),
    "categories": _p(
        "array",
        "Merchant categories the card may spend in; all when omitted.",
        items={"type": "string", "enum": _CARD_CATEGORIES},
    ),
    "merchant_controls": _p(
        "object", "Merchant rule as {control_type: allow or block, merchant_ids}."
    ),
    "mcc_controls": _p("object", "MCC rule as {control_type: allow, mccs}."),
    "countries": _p(
        "array",
        "Two-letter country codes where the card works.",
        items={"type": "string"},
    ),
    "accounts": _p(
        "array",
        "Account IDs from list_accounts to link; all accounts when omitted.",
        items={"type": "string"},
    ),
}
_CARD_REFERENCES = _p(
    "array",
    "Up to 5 {name, value} pairs recorded on card transactions.",
    maxItems=5,
    items={
        "type": "object",
        "properties": {
            "name": _p("string", "Reference name, unique per card.", maxLength=30),
            "value": _p("string", "Reference value.", maxLength=30),
        },
        "required": ["name", "value"],
    },
)
_CONTACT_IDS = _p(
    "array",
    "Up to 5 team member IDs from list_team_members to set as card contacts.",
    maxItems=5,
    items={"type": "string"},
)
_WEBHOOK_EVENTS = _p(
    "array",
    "Event types to receive; defaults to the transaction events.",
    items={
        "type": "string",
        "enum": [
            "TransactionCreated",
            "TransactionStateChanged",
            "PayoutLinkCreated",
            "PayoutLinkStateChanged",
        ],
    },
)
_DRAFT_PAYMENT = {
    "account_id": _ACCOUNT_ID,
    **_RECEIVER,
    "amount": _AMOUNT,
    "currency": _CURRENCY,
    "reference": _p(
        "string", "Payment reference shown to the recipient.", maxLength=255
    ),
    "charge_bearer": _DRAFT_CHARGE_BEARER,
    "transfer_reason_code": _TRANSFER_REASON,
}
_DRAFT_PAYMENT_REQUIRED = [
    "account_id",
    "counterparty_id",
    "amount",
    "currency",
    "reference",
]


_CREATE_COUNTERPARTY = next(
    c for c in CAPABILITIES if c["capability_id"] == "revolut.create_counterparty"
)
_CREATE_COUNTERPARTY["parameter_schema"]["properties"].update(
    individual_name={
        **_INDIVIDUAL_NAME,
        "description": "Person's name as {first_name, last_name}, for a personal bank account.",
    },
    address={
        **_ADDRESS,
        "description": "Counterparty address; needed for many non-UK routes.",
    },
)


CAPABILITIES += [
    # --- Accounts ---
    _cap(
        "revolut.get_account_bank_details",
        "Get the full bank details (IBAN, sort code, schemes) for an account",
        {"account_id": _ACCOUNT_ID},
        required=["account_id"],
    ),
    # --- Counterparties ---
    _cap(
        "revolut.get_counterparty",
        "Get a counterparty with its bank accounts and cards",
        {"counterparty_id": _COUNTERPARTY_ID},
        required=["counterparty_id"],
    ),
    _cap(
        "revolut.delete_counterparty",
        "Delete a payee so it can no longer be paid",
        {"counterparty_id": _COUNTERPARTY_ID},
        required=["counterparty_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.list_counterparty_countries",
        "List bank countries and currencies supported for new counterparties",
    ),
    _cap(
        "revolut.get_counterparty_fields",
        "List the fields required to create a counterparty for a country and currency",
        {
            "country": _p("string", "Two-letter ISO 3166 country of the bank account."),
            "currency": _CURRENCY,
            "recipient_type": _p(
                "string",
                "Whether the recipient is a person or a company.",
                enum=["personal", "business"],
            ),
            "route": _p(
                "string",
                "Routing method, such as ach or swift; default route if omitted.",
            ),
        },
        required=["country", "currency", "recipient_type"],
    ),
    _cap(
        "revolut.update_counterparty_payment_method",
        "Update the address on a counterparty's bank account",
        {
            "counterparty_id": _COUNTERPARTY_ID,
            "payment_method_id": _p(
                "string", "Bank account ID from the counterparty's accounts list."
            ),
            "address": _ADDRESS,
        },
        required=["counterparty_id", "payment_method_id", "address"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.validate_account_name",
        "Check a payee name against the bank account (Confirmation of Payee)",
        {
            "account_no": _p("string", "Account number, for UK and AU checks."),
            "sort_code": _p("string", "UK sort code, for UK checks."),
            "bsb": _p("string", "Australian BSB number, for AU checks."),
            "iban": _p("string", "IBAN, for EUR and RO checks."),
            "bic": _p("string", "BIC, when automatic detection fails."),
            "recipient_country": _p(
                "string", "Two-letter bank country, for EUR and RO checks."
            ),
            "recipient_currency": _p(
                "string", "Account currency, EUR or RON, for EUR and RO checks."
            ),
            "company_name": _p("string", "Business name; use for business accounts."),
            "individual_name": _INDIVIDUAL_NAME,
        },
        scopes=(SCOPE_WRITE,),
    ),
    # --- Transfers ---
    _cap(
        "revolut.get_transfer_quote",
        "Get an indicative fee, rate and arrival estimate for a transfer",
        {
            "account_id": _ACCOUNT_ID,
            **_RECEIVER,
            "amount": _AMOUNT,
            "currency": _CURRENCY,
            "charge_bearer": _CHARGE_BEARER,
            "transfer_reason_code": _TRANSFER_REASON,
            "exchange_reason_code": _EXCHANGE_REASON,
        },
        required=["account_id", "counterparty_id", "amount", "currency"],
        scopes=(SCOPE_READ, SCOPE_PAY),
    ),
    _cap(
        "revolut.get_transfer_fields",
        "List the fields required to pay a counterparty from an account",
        {"account_id": _ACCOUNT_ID, **_RECEIVER},
        required=["account_id", "counterparty_id"],
        scopes=(SCOPE_READ, SCOPE_PAY),
    ),
    _cap(
        "revolut.list_transfer_reasons",
        "List transfer reason codes by country and currency",
    ),
    _cap(
        "revolut.list_exchange_reasons",
        "List exchange reason codes for FX payments that need one",
    ),
    # --- Cards ---
    _cap(
        "revolut.list_cards",
        "List business cards with their state and spend controls",
        {"created_before": _CREATED_BEFORE, "limit": _limit(100)},
    ),
    _cap(
        "revolut.get_card",
        "Get a card with its limits, controls and linked accounts",
        {"card_id": _CARD_ID},
        required=["card_id"],
    ),
    _cap(
        "revolut.create_card",
        "Issue a virtual card to a team member (holder_id) or a company card (contact_ids)",
        {
            "request_id": _REQUEST_ID,
            "holder_id": _id(
                "Team member ID from list_team_members; omit for a company card.",
                "revolut.list_team_members",
            ),
            "contact_ids": {
                **_CONTACT_IDS,
                "description": "Up to 5 team member IDs from list_team_members; company cards only.",
                "minItems": 1,
            },
            "references": _CARD_REFERENCES,
            **_CARD_CONTROLS,
        },
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_card",
        "Change a card's label, spending limits or merchant controls",
        {"card_id": _CARD_ID, **_CARD_CONTROLS},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.terminate_card",
        "Permanently terminate a card",
        {"card_id": _CARD_ID},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.freeze_card",
        "Freeze a card so it cannot be used",
        {"card_id": _CARD_ID},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.unfreeze_card",
        "Unfreeze a frozen card",
        {"card_id": _CARD_ID},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.lock_card",
        "Lock a card; only the business can unlock it",
        {"card_id": _CARD_ID},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.unlock_card",
        "Unlock a locked card",
        {"card_id": _CARD_ID},
        required=["card_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_card_contacts",
        "Replace the contacts on a company card",
        {"card_id": _CARD_ID, "contact_ids": {**_CONTACT_IDS, "minItems": 1}},
        required=["card_id", "contact_ids"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_card_references",
        "Replace the tracking references on a company card",
        {"card_id": _CARD_ID, "references": _CARD_REFERENCES},
        required=["card_id", "references"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    # --- Card invitations ---
    _cap(
        "revolut.list_card_invitations",
        "List card invitations sent to team members",
        {
            "created_before": _CREATED_BEFORE,
            "limit": _limit(100),
            "state": _p(
                "array",
                "Only invitations in these states.",
                items={
                    "type": "string",
                    "enum": ["created", "expired", "failed", "redeemed"],
                },
            ),
        },
    ),
    _cap(
        "revolut.get_card_invitation",
        "Get a card invitation with its state, expiry, holder and the card ID once claimed",
        {"card_invitation_id": _CARD_INVITATION_ID},
        required=["card_invitation_id"],
    ),
    _cap(
        "revolut.create_card_invitation",
        "Invite a team member to claim a new virtual card",
        {
            "request_id": _REQUEST_ID,
            "holder_id": _id(
                "Team member ID from list_team_members who will hold the card.",
                "revolut.list_team_members",
            ),
            "expiry_period": _p(
                "string",
                "ISO 8601 duration before the invitation expires, such as P30D.",
            ),
            **_CARD_CONTROLS,
        },
        required=["holder_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_card_invitation",
        "Change the card settings on a pending card invitation",
        {"card_invitation_id": _CARD_INVITATION_ID, **_CARD_CONTROLS},
        required=["card_invitation_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.cancel_card_invitation",
        "Cancel a pending card invitation",
        {"card_invitation_id": _CARD_INVITATION_ID},
        required=["card_invitation_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    # --- Expenses ---
    _cap(
        "revolut.list_expenses",
        "List expenses with their state, splits and receipts",
        {
            "from_date": _p(
                "string",
                "Only expenses on or after this time (ISO 8601).",
                format="date-time",
            ),
            "to_date": _p(
                "string",
                "Only expenses before this time; pass the last one to page.",
                format="date-time",
            ),
            "count": _p(
                "integer",
                "Page size, up to 500. Defaults to 100.",
                minimum=1,
                maximum=500,
            ),
            "state": _p(
                "string",
                "Only expenses in this state.",
                enum=[
                    "missing_info",
                    "awaiting_review",
                    "reverted",
                    "pending_reimbursement",
                    "refund_requested",
                    "refunded",
                    "approved",
                    "rejected",
                ],
            ),
            "transaction_type": _p(
                "string",
                "Only expenses for this transaction type.",
                enum=[
                    "atm",
                    "card_payment",
                    "fee",
                    "transfer",
                    "external",
                    "mileage_reimbursement",
                    "rev_payment",
                ],
            ),
        },
    ),
    _cap(
        "revolut.get_expense",
        "Get an expense with its splits, labels, receipts, merchant and review state",
        {"expense_id": _EXPENSE_ID},
        required=["expense_id"],
    ),
    # --- Payment drafts ---
    _cap(
        "revolut.list_payment_drafts",
        "List payment drafts waiting for approval in the Revolut app",
        {
            "source": _p(
                "string",
                "Only drafts created from this source.",
                enum=["api", "integration", "email", "all"],
            )
        },
    ),
    _cap(
        "revolut.get_payment_draft",
        "Get a payment draft with its payments and their states",
        {"payment_draft_id": _PAYMENT_DRAFT_ID},
        required=["payment_draft_id"],
    ),
    _cap(
        "revolut.create_payment_draft",
        "Create a payment draft that a team member approves in the Revolut app",
        {
            "title": _p("string", "Draft title.", maxLength=255),
            "schedule_for": _p(
                "string", "Date to send the payments (YYYY-MM-DD).", format="date"
            ),
            "payments": _p(
                "array",
                "Payments to include, all from the same account.",
                minItems=1,
                items={
                    "type": "object",
                    "properties": _DRAFT_PAYMENT,
                    "required": _DRAFT_PAYMENT_REQUIRED,
                },
            ),
        },
        required=["payments"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.update_payment_draft",
        "Change a payment draft's title or scheduled date",
        {
            "payment_draft_id": _PAYMENT_DRAFT_ID,
            "title": _p("string", "New draft title.", maxLength=255),
            "schedule_for": _p(
                "string", "New date to send the payments (YYYY-MM-DD).", format="date"
            ),
        },
        required=["payment_draft_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.delete_payment_draft",
        "Delete a payment draft before it is approved",
        {"payment_draft_id": _PAYMENT_DRAFT_ID},
        required=["payment_draft_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.add_payment_draft_payment",
        "Add a payment to a payment draft",
        {"payment_draft_id": _PAYMENT_DRAFT_ID, **_DRAFT_PAYMENT},
        required=["payment_draft_id", *_DRAFT_PAYMENT_REQUIRED],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.update_payment_draft_payment",
        "Change a payment inside a payment draft",
        {
            "payment_draft_id": _PAYMENT_DRAFT_ID,
            "payment_id": _DRAFT_PAYMENT_ID,
            **{k: v for k, v in _DRAFT_PAYMENT.items() if k != "account_id"},
        },
        required=["payment_draft_id", "payment_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.delete_payment_draft_payment",
        "Remove a payment from a payment draft",
        {"payment_draft_id": _PAYMENT_DRAFT_ID, "payment_id": _DRAFT_PAYMENT_ID},
        required=["payment_draft_id", "payment_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    # --- Payout links ---
    _cap(
        "revolut.list_payout_links",
        "List payout links and their claim state",
        {
            "state": _p(
                "array",
                "Only links in these states.",
                items={
                    "type": "string",
                    "enum": [
                        "created",
                        "failed",
                        "awaiting",
                        "active",
                        "expired",
                        "cancelled",
                        "processing",
                        "processed",
                    ],
                },
            ),
            "created_before": _CREATED_BEFORE,
            "limit": _limit(1000),
        },
    ),
    _cap(
        "revolut.get_payout_link",
        "Get a payout link with its state, claim URL, amount, expiry and transaction",
        {"payout_link_id": _PAYOUT_LINK_ID},
        required=["payout_link_id"],
    ),
    _cap(
        "revolut.create_payout_link",
        "Create a payout link that sends money to whoever claims it",
        {
            "request_id": _REQUEST_ID,
            "counterparty_name": _p(
                "string", "Name of the person or business being paid."
            ),
            "account_id": _ACCOUNT_ID,
            "amount": _p(
                "number", "Amount to send, between 1 and 2500 GBP or equivalent."
            ),
            "currency": _CURRENCY,
            "reference": _p(
                "string", "Payment reference shown to the recipient.", maxLength=100
            ),
            "save_counterparty": _p(
                "boolean", "Save the recipient as a counterparty once claimed."
            ),
            "payout_methods": _p(
                "array",
                "Ways the recipient may claim the money; all when omitted.",
                items={"type": "string", "enum": ["revolut", "bank_account", "card"]},
            ),
            "expiry_period": _p(
                "string", "ISO 8601 duration from P1D to P7D before the link expires."
            ),
            "transfer_reason_code": _TRANSFER_REASON,
        },
        required=[
            "request_id",
            "counterparty_name",
            "account_id",
            "amount",
            "currency",
            "reference",
        ],
        scopes=(SCOPE_PAY, SCOPE_WRITE),
        destructive=True,
    ),
    _cap(
        "revolut.cancel_payout_link",
        "Cancel an unclaimed payout link",
        {"payout_link_id": _PAYOUT_LINK_ID},
        required=["payout_link_id"],
        scopes=(SCOPE_READ, SCOPE_WRITE),
        destructive=True,
    ),
    # --- Team ---
    _cap(
        "revolut.list_team_members",
        "List team members with their role, department and manager",
        {"created_before": _CREATED_BEFORE, "limit": _limit(1000)},
    ),
    _cap(
        "revolut.get_team_member",
        "Get a team member's name, email, state, role, department and manager",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
    ),
    _cap(
        "revolut.invite_team_member",
        "Invite a person to the business by email with a role",
        {
            "email": _p(
                "string", "Email address to send the invitation to.", format="email"
            ),
            "role_id": _ROLE_ID,
        },
        required=["email", "role_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_team_member",
        "Remove a team member from the business",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.assign_team_member_department",
        "Assign a team member to a department",
        {"team_member_id": _TEAM_MEMBER_ID, "department_id": _DEPARTMENT_ID},
        required=["team_member_id", "department_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.remove_team_member_department",
        "Remove a team member from their department",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.assign_team_member_manager",
        "Set a team member's manager",
        {
            "team_member_id": _TEAM_MEMBER_ID,
            "manager_id": _id(
                "Manager's team member ID from list_team_members.",
                "revolut.list_team_members",
            ),
        },
        required=["team_member_id", "manager_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.remove_team_member_manager",
        "Clear a team member's manager",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_team_member_role",
        "Change a team member's role",
        {"team_member_id": _TEAM_MEMBER_ID, "role_id": {**_ROLE_ID, "maxLength": 40}},
        required=["team_member_id", "role_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.suspend_team_member",
        "Suspend a team member's access",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.unsuspend_team_member",
        "Restore a suspended team member's access",
        {"team_member_id": _TEAM_MEMBER_ID},
        required=["team_member_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.list_roles",
        "List team roles with their IDs, for invite_team_member and role changes",
        {"created_before": _CREATED_BEFORE, "limit": _limit(1000)},
    ),
    _cap(
        "revolut.list_departments",
        "List departments with their IDs, for assigning team members",
        {"limit": _limit(500), "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "revolut.get_department",
        "Get a department's name and when it was created or updated",
        {"department_id": _DEPARTMENT_ID},
        required=["department_id"],
    ),
    _cap(
        "revolut.create_department",
        "Create a department to group team members; returns its ID",
        {"name": _p("string", "Department name.", maxLength=100)},
        required=["name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_department",
        "Rename a department",
        {
            "department_id": _DEPARTMENT_ID,
            "name": _p("string", "New department name.", maxLength=100),
        },
        required=["department_id", "name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_department",
        "Delete a department; its members are left without one",
        {"department_id": _DEPARTMENT_ID},
        required=["department_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    # --- Accounting ---
    _cap(
        "revolut.list_accounting_categories",
        "List accounting categories used to code expenses",
        {"limit": _limit(500), "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "revolut.get_accounting_category",
        "Get an accounting category's name, code and default tax rate",
        {"accounting_category_id": _ACCOUNTING_CATEGORY_ID},
        required=["accounting_category_id"],
    ),
    _cap(
        "revolut.create_accounting_category",
        "Create an accounting category for coding expenses; returns its ID",
        {
            "name": _p("string", "Full category name.", maxLength=60),
            "code": _p(
                "string",
                "Category code, such as a ledger account number.",
                maxLength=50,
            ),
            "default_tax_rate_id": _id(
                "Default tax rate ID from list_tax_rates.", "revolut.list_tax_rates"
            ),
        },
        required=["name", "code"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_accounting_category",
        "Change an accounting category's name, code or default tax rate",
        {
            "accounting_category_id": _ACCOUNTING_CATEGORY_ID,
            "name": _p("string", "New full category name.", maxLength=60),
            "code": _p("string", "New category code.", maxLength=50),
            "default_tax_rate_id": _id(
                "New default tax rate ID from list_tax_rates.", "revolut.list_tax_rates"
            ),
        },
        required=["accounting_category_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_accounting_category",
        "Delete an accounting category so it can no longer code expenses",
        {"accounting_category_id": _ACCOUNTING_CATEGORY_ID},
        required=["accounting_category_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.list_label_groups",
        "List expense label groups with their IDs, for list_labels",
        {"limit": _limit(500), "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "revolut.get_label_group",
        "Get a label group's name; list_labels returns its labels",
        {"group_id": _LABEL_GROUP_ID},
        required=["group_id"],
    ),
    _cap(
        "revolut.create_label_group",
        "Create a label group with its labels",
        {
            "name": _p("string", "Label group name.", maxLength=100),
            "labels": _p(
                "array",
                "Names of the labels to create in the group, 1 to 200.",
                minItems=1,
                maxItems=200,
                items={"type": "string", "maxLength": 100},
            ),
        },
        required=["name", "labels"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_label_group",
        "Rename a label group",
        {
            "group_id": _LABEL_GROUP_ID,
            "name": _p("string", "New label group name.", maxLength=100),
        },
        required=["group_id", "name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_label_group",
        "Delete a label group and its labels",
        {"group_id": _LABEL_GROUP_ID},
        required=["group_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.list_labels",
        "List the labels in a label group",
        {"group_id": _LABEL_GROUP_ID, "limit": _limit(500), "page_token": _PAGE_TOKEN},
        required=["group_id"],
    ),
    _cap(
        "revolut.create_label",
        "Add a label to a label group",
        {
            "group_id": _LABEL_GROUP_ID,
            "name": _p("string", "Label name.", maxLength=100),
        },
        required=["group_id", "name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_label",
        "Rename a label",
        {
            "group_id": _LABEL_GROUP_ID,
            "label_id": _LABEL_ID,
            "name": _p("string", "New label name.", maxLength=100),
        },
        required=["group_id", "label_id", "name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_label",
        "Delete a label from its group so it can no longer tag expenses",
        {"group_id": _LABEL_GROUP_ID, "label_id": _LABEL_ID},
        required=["group_id", "label_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.list_tax_rates",
        "List tax rates used to code expenses",
        {"limit": _limit(500), "page_token": _PAGE_TOKEN},
    ),
    _cap(
        "revolut.get_tax_rate",
        "Get a tax rate's name and percentage",
        {"tax_rate_id": _TAX_RATE_ID},
        required=["tax_rate_id"],
    ),
    _cap(
        "revolut.create_tax_rate",
        "Create a tax rate for coding expenses; returns its ID",
        {
            "name": _p("string", "Tax rate name, such as VAT 20.", maxLength=20),
            "percentage": _p(
                "number",
                "Rate as a percentage from 0 to 100, such as 20.",
                minimum=0,
                maximum=100,
            ),
        },
        required=["name", "percentage"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_tax_rate",
        "Rename a tax rate",
        {
            "tax_rate_id": _TAX_RATE_ID,
            "name": _p("string", "New tax rate name.", maxLength=20),
        },
        required=["tax_rate_id", "name"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_tax_rate",
        "Delete a tax rate so it can no longer code expenses",
        {"tax_rate_id": _TAX_RATE_ID},
        required=["tax_rate_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    # --- Webhooks ---
    _cap(
        "revolut.list_webhooks",
        "List webhook subscriptions with their URLs and event types",
    ),
    _cap(
        "revolut.get_webhook",
        "Get a webhook subscription; the signing secret is withheld",
        {"webhook_id": _WEBHOOK_ID},
        required=["webhook_id"],
    ),
    _cap(
        "revolut.create_webhook",
        "Subscribe an HTTPS URL to Revolut events; the signing secret is withheld",
        {
            "url": _p(
                "string", "HTTPS URL that receives event notifications.", format="uri"
            ),
            "events": _WEBHOOK_EVENTS,
        },
        required=["url"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.update_webhook",
        "Change a webhook's URL or event types",
        {
            "webhook_id": _WEBHOOK_ID,
            "url": _p("string", "New HTTPS URL for event notifications.", format="uri"),
            "events": _WEBHOOK_EVENTS,
        },
        required=["webhook_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.delete_webhook",
        "Delete a webhook subscription so Revolut stops sending it events",
        {"webhook_id": _WEBHOOK_ID},
        required=["webhook_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.rotate_webhook_signing_secret",
        "Rotate a webhook's signing secret; the new secret is withheld",
        {
            "webhook_id": _WEBHOOK_ID,
            "expiration_period": _p(
                "string",
                "ISO 8601 duration, up to P7D, that the old secret stays valid.",
            ),
        },
        required=["webhook_id"],
        scopes=(SCOPE_WRITE,),
        destructive=True,
    ),
    _cap(
        "revolut.list_webhook_failed_events",
        "List events that failed to reach a webhook in the last 21 days",
        {
            "webhook_id": _WEBHOOK_ID,
            "created_before": _CREATED_BEFORE,
            "limit": _limit(1000),
        },
        required=["webhook_id"],
    ),
]


def _attach_scope_options():
    for cap in CAPABILITIES:
        for option in cap["scope_options"]:
            listed = _SCOPE_OPTIONS.get(option["scope"], {}).get("capabilities")
            if listed is not None and cap["capability_id"] not in listed:
                listed.append(cap["capability_id"])


_attach_scope_options()
