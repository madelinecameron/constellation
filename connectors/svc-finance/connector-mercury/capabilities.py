"""Mercury capability declarations."""

SCOPE_MERCURY_READ = "mercury_read"
SCOPE_MERCURY_WRITE = "mercury_write"
SCOPE_MERCURY_BOOKKEEPING = "mercury_bookkeeping"
SCOPE_MERCURY_RECIPIENTS = "mercury_recipients"
SCOPE_MERCURY_CARDS = "mercury_cards"
SCOPE_MERCURY_WEBHOOKS = "mercury_webhooks"
SCOPE_MERCURY_INVOICING = "mercury_invoicing"
SCOPE_MERCURY_BUDGETS = "mercury_budgets"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_MERCURY_READ,
        "label": "Read accounts, transactions, cards, recipients, invoices, budgets, users, webhooks and org details",
        "capabilities": [
            "mercury.list_accounts",
            "mercury.get_account",
            "mercury.list_transactions",
            "mercury.get_transaction",
            "mercury.list_statements",
            "mercury.get_statement",
            "mercury.list_cards",
            "mercury.list_recipients",
            "mercury.get_recipient",
            "mercury.list_treasury_accounts",
            "mercury.list_treasury_transactions",
            "mercury.list_treasury_statements",
            "mercury.list_send_money_requests",
            "mercury.get_send_money_request",
            "mercury.list_transfer_requests",
            "mercury.get_transfer_request",
            "mercury.list_all_transactions",
            "mercury.get_transaction_by_id",
            "mercury.list_categories",
            "mercury.list_merchants",
            "mercury.list_recipient_attachments",
            "mercury.list_recipient_invites",
            "mercury.get_recipient_invite",
            "mercury.get_organization",
            "mercury.list_users",
            "mercury.get_user",
            "mercury.list_credit_accounts",
            "mercury.list_credit_statements",
            "mercury.list_safes",
            "mercury.get_safe",
            "mercury.list_events",
            "mercury.get_event",
            "mercury.list_all_cards",
            "mercury.get_card",
            "mercury.list_webhooks",
            "mercury.get_webhook",
            "mercury.list_customers",
            "mercury.get_customer",
            "mercury.list_invoices",
            "mercury.get_invoice",
            "mercury.list_invoice_attachments",
            "mercury.get_invoice_attachment",
            "mercury.list_budgets",
            "mercury.get_budget",
            "mercury.list_budget_expenditures",
            "mercury.list_budget_members",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_MERCURY_WRITE,
        "label": "Move money: payments, internal transfers and approval requests",
        "capabilities": [
            "mercury.request_send_money",
            "mercury.send_money",
            "mercury.create_internal_transfer",
            "mercury.request_transfer",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_BOOKKEEPING,
        "label": "Edit transaction notes and categories, manage custom categories",
        "capabilities": [
            "mercury.update_transaction",
            "mercury.create_category",
            "mercury.update_category",
            "mercury.delete_category",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_RECIPIENTS,
        "label": "Add, edit and delete payment recipients and recipient invites",
        "capabilities": [
            "mercury.create_recipient",
            "mercury.update_recipient",
            "mercury.delete_recipient",
            "mercury.create_recipient_invite",
            "mercury.delete_recipient_invite",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_CARDS,
        "label": "Issue virtual cards, change limits, freeze and cancel cards",
        "capabilities": [
            "mercury.create_card",
            "mercury.update_card",
            "mercury.freeze_card",
            "mercury.unfreeze_card",
            "mercury.cancel_card",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_WEBHOOKS,
        "label": "Create, change, test and delete webhook endpoints",
        "capabilities": [
            "mercury.create_webhook",
            "mercury.update_webhook",
            "mercury.verify_webhook",
            "mercury.delete_webhook",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_INVOICING,
        "label": "Manage invoicing customers, and create, edit and cancel invoices",
        "capabilities": [
            "mercury.create_customer",
            "mercury.update_customer",
            "mercury.delete_customer",
            "mercury.create_invoice",
            "mercury.update_invoice",
            "mercury.cancel_invoice",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_MERCURY_BUDGETS,
        "label": "Create, edit and archive budgets, and assign transactions to them",
        "capabilities": [
            "mercury.create_budget",
            "mercury.update_budget",
            "mercury.archive_budget",
            "mercury.assign_transaction_to_budget",
        ],
        "default": False,
    },
]


def _account_id_ref():
    return {"type": "string", "x-enum-from": "mercury.list_accounts"}


def _treasury_id_ref():
    return {"type": "string", "x-enum-from": "mercury.list_treasury_accounts"}


def _recipient_id_ref():
    return {"type": "string", "x-enum-from": "mercury.list_recipients"}


def _ref(target: str, description: str) -> dict:
    return {"type": "string", "x-enum-from": target, "description": description}


def _string(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _ignored(kind: str, effect: str) -> dict:
    return {
        "type": kind,
        "deprecated": True,
        "description": f"Ignored; Mercury dropped this filter, so {effect}.",
    }


def _page_props(
    name: str, max_limit: int = 1000, start_at: bool = False, order: bool = True
) -> dict:
    props = {
        "limit": {
            "type": "integer",
            "minimum": 1,
            "maximum": max_limit,
            "description": f"Max {name} per page, 1 to {max_limit}.",
        },
        "order": _string("Sort order by creation time.", enum=["asc", "desc"]),
        "start_after": _string(
            f"Return {name} after this ID; use page.nextPage from the last call."
        ),
        "end_before": _string(
            f"Return {name} before this ID; use page.previousPage from the last call."
        ),
    }
    if start_at:
        props["start_at"] = _string(f"Return {name} starting at this ID, inclusive.")
    if not order:
        del props["order"]
    return props


_PURPOSE_CATEGORIES = [
    "employee",
    "landlord",
    "vendor",
    "contractor",
    "subsidiary",
    "transferToMyExternalAccount",
    "familyMemberOrFriend",
    "forGoodsOrServices",
    "angelInvestment",
    "savingsOrInvestments",
    "expenses",
    "travel",
    "other",
]


def _purpose_props() -> dict:
    return {
        "purpose_category": _string(
            "Payment purpose; required for wires.", enum=_PURPOSE_CATEGORIES
        ),
        "purpose_info": _string(
            "Purpose detail, such as vendor or contractor name; needed for some categories."
        ),
    }


_APPROVAL_STATUSES = ["pendingApproval", "approved", "rejected", "cancelled"]


def _transfer_props() -> dict:
    return {
        "source_account_id": _ref(
            "mercury.list_accounts",
            "Account to move money from, from mercury.list_accounts.",
        ),
        "destination_account_id": _ref(
            "mercury.list_accounts",
            "Account to move money to, from mercury.list_accounts.",
        ),
        "amount": {
            "type": "number",
            "minimum": 0.01,
            "description": "Amount in USD to move.",
        },
        "idempotency_key": _string(
            "Unique key you choose; repeating it returns the original transfer."
        ),
        "note": _string("Internal note shown on the transfer."),
    }


_TXN_STATUSES = ["pending", "sent", "cancelled", "failed", "reversed", "blocked"]


def _category_flag_props() -> dict:
    return {
        "visible_for_card_spend": {
            "type": "boolean",
            "description": "Whether card transactions can use this category.",
        },
        "visible_for_reimbursements": {
            "type": "boolean",
            "description": "Whether reimbursements can use this category.",
        },
        "visible_for_other": {
            "type": "boolean",
            "description": "Whether all other transaction kinds can use this category.",
        },
    }


_PAYMENT_METHOD_VALUES = [
    "ach",
    "check",
    "domestic_wire",
    "international_wire",
    "real_time_payment",
]


def _address_schema(description: str) -> dict:
    return {
        "type": "object",
        "description": description,
        "properties": {
            "address1": _string("Street address."),
            "address2": _string("Apartment, suite or unit."),
            "city": _string("City."),
            "region": _string("Two-letter US state code or region name."),
            "postal_code": _string("Postal or ZIP code."),
            "country": _string("Two-letter ISO 3166 country code, such as US."),
        },
        "required": ["address1", "city", "region", "postal_code", "country"],
    }


def _bank_routing_schema(description: str, account_type: bool = False) -> dict:
    props = {
        "account_number": _string("Recipient bank account number."),
        "routing_number": _string("Recipient bank routing number."),
        "address": _address_schema("Recipient legal address."),
    }
    required = ["account_number", "routing_number", "address"]
    if account_type:
        props["electronic_account_type"] = _string(
            "Recipient bank account type.",
            enum=[
                "businessChecking",
                "businessSavings",
                "personalChecking",
                "personalSavings",
                "businessGeneralLedger",
                "personalGeneralLedger",
                "businessLoan",
                "personalLoan",
            ],
        )
        required.append("electronic_account_type")
    return {
        "type": "object",
        "description": description,
        "properties": props,
        "required": required,
    }


def _recipient_props() -> dict:
    return {
        "name": _string("Recipient legal name."),
        "nickname": _string("Short name shown in Mercury."),
        "emails": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Emails that get payment notifications.",
        },
        "contact_email": _string("Main contact email for the recipient."),
        "electronic_routing_info": _bank_routing_schema(
            "Bank details for ACH payments.", account_type=True
        ),
        "domestic_wire_routing_info": _bank_routing_schema(
            "Bank details for domestic wires."
        ),
        "real_time_payment_routing_info": _bank_routing_schema(
            "Bank details for real-time payments."
        ),
        "check_info": {
            "type": "object",
            "description": "Mailing details for paper checks.",
            "properties": {"address": _address_schema("Check mailing address.")},
            "required": ["address"],
        },
    }


def _invite_id_ref() -> dict:
    return _ref(
        "mercury.list_recipient_invites",
        "Invite ID from mercury.list_recipient_invites.",
    )


def _user_id_ref(description: str = "User ID from mercury.list_users.") -> dict:
    return _ref("mercury.list_users", description)


def _card_id_ref() -> dict:
    return _ref("mercury.list_all_cards", "Card ID from mercury.list_all_cards.")


def _spend_limit_schema(atm: bool = False) -> dict:
    props = {
        "amount_cents": {
            "type": "integer",
            "minimum": 0,
            "description": "Max total spend per interval, in cents.",
        },
        "interval": _string(
            "Rolling window the limit applies to.",
            enum=["daily", "weekly", "monthly", "yearly"],
        ),
    }
    if atm:
        props["atm_amount_cents"] = {
            "type": "integer",
            "minimum": 0,
            "description": "Max ATM withdrawal per interval, in cents; physical debit only.",
        }
    return {
        "type": "object",
        "description": "Spending limit for the card.",
        "properties": props,
        "required": ["amount_cents", "interval"],
    }


def _card_action_schema() -> dict:
    return {
        "type": "object",
        "properties": {"card_id": _card_id_ref()},
        "required": ["card_id"],
    }


_WEBHOOK_EVENT_TYPES = [
    "transaction.created",
    "transaction.updated",
    "checkingAccount.balance.updated",
    "savingsAccount.balance.updated",
    "treasuryAccount.balance.updated",
    "investmentAccount.balance.updated",
    "creditAccount.balance.updated",
]

_WEBHOOK_FILTER_PATHS = [
    "transaction.amount",
    "transaction.bankDescription",
    "transaction.categoryData",
    "transaction.customCategory",
    "transaction.customCategory.id",
    "transaction.customCategory.name",
    "transaction.mercuryCategory",
    "transaction.estimatedDeliveryDate",
    "transaction.externalMemo",
    "transaction.failedAt",
    "transaction.note",
    "transaction.postedAt",
    "transaction.reasonForFailure",
    "transaction.status",
    "checkingAccount.availableBalance",
    "checkingAccount.currentBalance",
    "checkingAccount.inFlightBalance",
    "savingsAccount.availableBalance",
    "savingsAccount.currentBalance",
    "savingsAccount.inFlightBalance",
    "treasuryAccount.availableBalance",
    "treasuryAccount.currentBalance",
    "treasuryAccount.inFlightBalance",
    "investmentAccount.availableBalance",
    "investmentAccount.currentBalance",
    "investmentAccount.inFlightBalance",
    "creditAccount.availableBalance",
    "creditAccount.currentBalance",
    "creditAccount.inFlightBalance",
]


def _webhook_id_ref() -> dict:
    return _ref("mercury.list_webhooks", "Webhook ID from mercury.list_webhooks.")


def _webhook_filter_props() -> dict:
    return {
        "event_types": {
            "type": "array",
            "items": {"type": "string", "enum": _WEBHOOK_EVENT_TYPES},
            "description": "Event types to deliver; omit to receive every type.",
        },
        "filter_paths": {
            "type": "array",
            "items": {"type": "string", "enum": _WEBHOOK_FILTER_PATHS},
            "description": "Only deliver when one of these fields changes.",
        },
    }


def _customer_id_ref() -> dict:
    return _ref("mercury.list_customers", "Customer ID from mercury.list_customers.")


def _invoice_id_ref() -> dict:
    return _ref("mercury.list_invoices", "Invoice ID from mercury.list_invoices.")


def _customer_props() -> dict:
    address = _address_schema("Customer mailing address.")
    address["properties"] = {
        "name": _string("Name on the mailing address."),
        **address["properties"],
    }
    address["required"] = ["name", *address["required"]]
    return {
        "name": _string("Customer name."),
        "email": _string("Email that receives invoices."),
        "address": address,
    }


def _invoice_props() -> dict:
    return {
        "invoice_date": _string("Invoice date, YYYY-MM-DD."),
        "due_date": _string("Date payment is due, YYYY-MM-DD."),
        "line_items": {
            "type": "array",
            "minItems": 1,
            "description": "Items billed on the invoice.",
            "items": {
                "type": "object",
                "properties": {
                    "name": _string("Line item name."),
                    "unit_price": {
                        "type": "number",
                        "description": "Price of one unit before sales tax.",
                    },
                    "quantity": {"type": "number", "description": "Number of units."},
                    "sales_tax_rate": {
                        "type": "number",
                        "description": "Sales tax rate applied to this item.",
                    },
                },
                "required": ["name", "unit_price", "quantity"],
            },
        },
        "invoice_number": _string("Invoice number shown to the payer."),
        "cc_emails": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Emails copied on invoice notices; on update, the full list to keep.",
        },
        "credit_card_enabled": {
            "type": "boolean",
            "description": "Allow card payment; needs Stripe connected in Mercury.",
        },
        "ach_debit_enabled": {
            "type": "boolean",
            "description": "Allow payment by ACH debit.",
        },
        "use_real_account_number": {
            "type": "boolean",
            "description": "Show the real account and routing number in payment instructions.",
        },
        "payer_memo": _string("Memo shown to the payer."),
        "internal_note": _string("Note visible only inside your organization."),
        "po_number": _string("Purchase order number."),
        "service_period_start_date": _string("Service period start, YYYY-MM-DD."),
        "service_period_end_date": _string("Service period end, YYYY-MM-DD."),
    }


_BUDGET_FREQUENCIES = ["oneTime", "daily", "weekly", "monthly", "yearly"]


def _budget_id_ref() -> dict:
    return _ref("mercury.list_budgets", "Budget ID from mercury.list_budgets.")


def _budget_idempotency_prop() -> dict:
    return {
        "idempotency_key": _string(
            "Unique key you choose so a retried call is applied once."
        )
    }


def _budget_props() -> dict:
    return {
        "name": _string("Budget name."),
        "description": _string("Budget description."),
        "amount_per_user_per_period": {
            "type": "number",
            "minimum": 0,
            "description": "Spend limit per member per cycle, in USD.",
        },
        "start_date": _string("First day the budget applies, YYYY-MM-DD."),
        "end_date": _string("Last day the budget applies, YYYY-MM-DD."),
        **_budget_idempotency_prop(),
    }


CAPABILITIES = [
    {
        "capability_id": "mercury.list_accounts",
        "provider": "mercury",
        "description": "List Mercury bank accounts",
        "parameter_schema": {"type": "object", "properties": _page_props("accounts")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_account",
        "provider": "mercury",
        "description": "Fetch a single account",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_ref()},
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_transactions",
        "provider": "mercury",
        "description": "List transactions for an account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_ref(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
                "start": {"type": "string"},
                "end": {"type": "string"},
                "status": {"type": "string"},
                "search": {"type": "string"},
                "order": _string("Sort order by date.", enum=["asc", "desc"]),
                "request_id": _string(
                    "Only the transaction from this send money request ID."
                ),
                "mercury_category": _string(
                    "Mercury merchant type name to filter on, as shown in the dashboard."
                ),
                "category_id": _ref(
                    "mercury.list_categories",
                    "Custom category ID from mercury.list_categories.",
                ),
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_transaction",
        "provider": "mercury",
        "description": "Fetch a single transaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_ref(),
                "transaction_id": {"type": "string"},
            },
            "required": ["account_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_statements",
        "provider": "mercury",
        "description": "List statements for an account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_ref(),
                "start": {"type": "string"},
                "end": {"type": "string"},
                **_page_props("statements"),
            },
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_statement",
        "provider": "mercury",
        "description": "Fetch a single statement (PDF metadata)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_ref(),
                "statement_id": {"type": "string"},
            },
            "required": ["account_id", "statement_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_cards",
        "provider": "mercury",
        "description": "List cards for an account",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_ref()},
            "required": ["account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_recipients",
        "provider": "mercury",
        "description": "List saved payment recipients",
        "parameter_schema": {"type": "object", "properties": _page_props("recipients")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_recipient",
        "provider": "mercury",
        "description": "Fetch a single recipient",
        "parameter_schema": {
            "type": "object",
            "properties": {"recipient_id": _recipient_id_ref()},
            "required": ["recipient_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_treasury_accounts",
        "provider": "mercury",
        "description": "List treasury (yield) accounts",
        "parameter_schema": {"type": "object", "properties": _page_props("accounts")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_treasury_transactions",
        "provider": "mercury",
        "description": "List treasury account transactions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "treasury_id": _treasury_id_ref(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "offset": _ignored("integer", "page with cursor instead"),
                "start": _ignored("string", "results are not date filtered"),
                "end": _ignored("string", "results are not date filtered"),
                "order": _string("Sort order by date.", enum=["asc", "desc"]),
                "cursor": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Cursor from the previous call's cursor field.",
                },
            },
            "required": ["treasury_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_treasury_statements",
        "provider": "mercury",
        "description": "List treasury account statements",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "treasury_id": _treasury_id_ref(),
                "start": _ignored("string", "results are not date filtered"),
                "end": _ignored("string", "results are not date filtered"),
                **_page_props("statements"),
                "document_type": _string(
                    "Only statements of this document type.",
                    enum=[
                        "MonthlyStatement",
                        "TradeConfirmation",
                        "1099",
                        "1099R",
                        "1042S",
                        "5498",
                        "5498ESA",
                        "1099Q",
                        "FMV",
                        "SDIRA",
                    ],
                ),
            },
            "required": ["treasury_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.request_send_money",
        "provider": "mercury",
        "description": "Request a payment to a saved recipient that needs approval in Mercury",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_ref(),
                "recipient_id": _recipient_id_ref(),
                "amount": {"type": "number"},
                "payment_method": {
                    "type": "string",
                    "description": "How to send the payment; Mercury requires it, and wires need a purpose.",
                    "enum": [
                        "ach",
                        "check",
                        "domestic_wire",
                        "international_wire",
                        "real_time_payment",
                    ],
                },
                **_purpose_props(),
                "charge_type": _string(
                    "Who pays intermediary fees on a USD international wire.",
                    enum=["ours", "shared"],
                ),
                "note": {"type": "string"},
                "external_memo": {"type": "string"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["account_id", "recipient_id", "amount"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.send_money",
        "provider": "mercury",
        "description": "Send money to a saved recipient now, subject to approval policies",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ref(
                    "mercury.list_accounts",
                    "Account to pay from, from mercury.list_accounts.",
                ),
                "recipient_id": _ref(
                    "mercury.list_recipients",
                    "Recipient ID from mercury.list_recipients.",
                ),
                "amount": {
                    "type": "number",
                    "minimum": 0.01,
                    "description": "Amount in USD to send.",
                },
                "payment_method": _string(
                    "How to send the payment; wires need a purpose.",
                    enum=["ach", "check", "domestic_wire", "real_time_payment"],
                ),
                "idempotency_key": _string(
                    "Unique key you choose; reusing it returns the original payment."
                ),
                "note": _string("Internal note shown in Mercury."),
                "external_memo": _string("Memo sent to the recipient."),
                **_purpose_props(),
            },
            "required": [
                "account_id",
                "recipient_id",
                "amount",
                "payment_method",
                "idempotency_key",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_internal_transfer",
        "provider": "mercury",
        "description": "Move money between two accounts in your organization",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _transfer_props(),
            "required": [
                "source_account_id",
                "destination_account_id",
                "amount",
                "idempotency_key",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.request_transfer",
        "provider": "mercury",
        "description": "Request a transfer between your accounts that needs approval",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _transfer_props(),
            "required": [
                "source_account_id",
                "destination_account_id",
                "amount",
                "idempotency_key",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_send_money_requests",
        "provider": "mercury",
        "description": "List send money approval requests with status, amount and recipient",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _ref(
                    "mercury.list_accounts", "Only requests from this account."
                ),
                "status": _string(
                    "Only requests in this status.", enum=_APPROVAL_STATUSES
                ),
                **_page_props("requests", order=False),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_send_money_request",
        "provider": "mercury",
        "description": "Fetch a send money approval request's status, amount and recipient",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_id": _ref(
                    "mercury.list_send_money_requests",
                    "Request ID from mercury.list_send_money_requests.",
                ),
            },
            "required": ["request_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_transfer_requests",
        "provider": "mercury",
        "description": "List transfer approval requests between your accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_account_id": _ref(
                    "mercury.list_accounts", "Only requests sending from this account."
                ),
                "destination_account_id": _ref(
                    "mercury.list_accounts", "Only requests sending to this account."
                ),
                "status": _string(
                    "Only requests in this status.", enum=_APPROVAL_STATUSES
                ),
                **_page_props("requests", start_at=True),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_transfer_request",
        "provider": "mercury",
        "description": "Fetch a transfer approval request's status, amount and accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_id": _ref(
                    "mercury.list_transfer_requests",
                    "Request ID from mercury.list_transfer_requests.",
                ),
            },
            "required": ["request_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_all_transactions",
        "provider": "mercury",
        "description": "List transactions across all accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start": _string("Earliest created date, YYYY-MM-DD or ISO 8601."),
                "end": _string("Latest created date, YYYY-MM-DD or ISO 8601."),
                "posted_start": _string(
                    "Earliest posted date, YYYY-MM-DD or ISO 8601."
                ),
                "posted_end": _string("Latest posted date, YYYY-MM-DD or ISO 8601."),
                "search": _string(
                    "Text to match in descriptions, notes, memos or names."
                ),
                "status": {
                    "type": "array",
                    "items": {"type": "string", "enum": _TXN_STATUSES},
                    "description": "Only transactions in these statuses.",
                },
                "account_ids": {
                    "type": "array",
                    "items": _ref("mercury.list_accounts", "Account ID."),
                    "description": "Only transactions on these accounts, from mercury.list_accounts.",
                },
                "card_ids": {
                    "type": "array",
                    "items": _ref("mercury.list_all_cards", "Card ID."),
                    "description": "Only transactions on these cards, from mercury.list_all_cards.",
                },
                "mercury_category": _string(
                    "Mercury merchant type name to filter on, as shown in the dashboard."
                ),
                "category_id": _ref(
                    "mercury.list_categories",
                    "Custom category ID from mercury.list_categories.",
                ),
                **_page_props("transactions", start_at=True),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_transaction_by_id",
        "provider": "mercury",
        "description": "Fetch a transaction by ID without knowing its account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transaction_id": _string(
                    "Transaction ID from mercury.list_all_transactions."
                ),
            },
            "required": ["transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_transaction",
        "provider": "mercury",
        "description": "Set or clear a transaction's note and custom category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transaction_id": _string(
                    "Transaction ID from mercury.list_all_transactions."
                ),
                "note": _string("New note; an empty string clears the note."),
                "category_id": _ref(
                    "mercury.list_categories",
                    "Custom category ID from mercury.list_categories.",
                ),
                "clear_category": {
                    "type": "boolean",
                    "description": "Set true to remove the custom category.",
                },
            },
            "required": ["transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_categories",
        "provider": "mercury",
        "description": "List custom expense categories",
        "parameter_schema": {"type": "object", "properties": _page_props("categories")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_category",
        "provider": "mercury",
        "description": "Create a custom expense category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": _string("Category name."),
                **_category_flag_props(),
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_category",
        "provider": "mercury",
        "description": "Rename a custom expense category or change where it applies",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _ref(
                    "mercury.list_categories",
                    "Category ID from mercury.list_categories.",
                ),
                "name": _string("New category name."),
                **_category_flag_props(),
            },
            "required": ["category_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.delete_category",
        "provider": "mercury",
        "description": "Delete a custom expense category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": _ref(
                    "mercury.list_categories",
                    "Category ID from mercury.list_categories.",
                ),
            },
            "required": ["category_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_merchants",
        "provider": "mercury",
        "description": "List merchants usable for card merchant locks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "search": _string("Case-insensitive text to match in merchant names."),
                **_page_props("merchants"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_recipient",
        "provider": "mercury",
        "description": "Add a payment recipient",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _recipient_props(),
            "required": ["name", "emails"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_recipient",
        "provider": "mercury",
        "description": "Edit a payment recipient's details",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recipient_id": _ref(
                    "mercury.list_recipients",
                    "Recipient ID from mercury.list_recipients.",
                ),
                **_recipient_props(),
            },
            "required": ["recipient_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.delete_recipient",
        "provider": "mercury",
        "description": "Delete a payment recipient",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "recipient_id": _ref(
                    "mercury.list_recipients",
                    "Recipient ID from mercury.list_recipients.",
                ),
            },
            "required": ["recipient_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_recipient_attachments",
        "provider": "mercury",
        "description": "List tax form attachments across all recipients",
        "parameter_schema": {
            "type": "object",
            "properties": _page_props("attachments"),
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_recipient_invites",
        "provider": "mercury",
        "description": "List invites asking recipients to submit payment details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": _string(
                    "Only invites in this status.",
                    enum=["created", "completed", "expired", "declined"],
                ),
                **_page_props("invites"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_recipient_invite",
        "provider": "mercury",
        "description": "Fetch a recipient invite's status, contact email and payment methods",
        "parameter_schema": {
            "type": "object",
            "properties": {"invite_id": _invite_id_ref()},
            "required": ["invite_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_recipient_invite",
        "provider": "mercury",
        "description": "Invite a new or existing recipient to submit payment details",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_email": _string("Email the invite goes to."),
                "payment_methods": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": _PAYMENT_METHOD_VALUES},
                    "description": "Payment methods the recipient may submit details for.",
                },
                "recipient_id": _ref(
                    "mercury.list_recipients",
                    "Existing recipient to invite; omit to invite someone new.",
                ),
                "name": _string(
                    "Name for a new recipient; required without recipient_id."
                ),
                "notes": _string("Notes shown to the recipient."),
                "organization_name_on_request": _string(
                    "Organization name to show on the request."
                ),
                "require_tax_document": {
                    "type": "boolean",
                    "description": "Whether the recipient must upload a tax form. Defaults to false.",
                },
                "send_email": {
                    "type": "boolean",
                    "description": "Whether Mercury emails the invite. Defaults to false.",
                },
            },
            "required": ["contact_email", "payment_methods"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.delete_recipient_invite",
        "provider": "mercury",
        "description": "Delete an active recipient invite",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"invite_id": _invite_id_ref()},
            "required": ["invite_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_organization",
        "provider": "mercury",
        "description": "Fetch your organization's legal name, EIN and DBAs",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_users",
        "provider": "mercury",
        "description": "List users in your Mercury organization",
        "parameter_schema": {"type": "object", "properties": _page_props("users")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_user",
        "provider": "mercury",
        "description": "Fetch a user in your organization",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_ref()},
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_credit_accounts",
        "provider": "mercury",
        "description": "List Mercury credit accounts and balances",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_credit_statements",
        "provider": "mercury",
        "description": "List statements for a credit account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credit_account_id": _ref(
                    "mercury.list_credit_accounts",
                    "Credit account ID from mercury.list_credit_accounts.",
                ),
                "start": _string("Earliest statement period start, YYYY-MM-DD."),
                "end": _string("Latest statement period start, YYYY-MM-DD."),
                **_page_props("statements", max_limit=100),
            },
            "required": ["credit_account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_safes",
        "provider": "mercury",
        "description": "List SAFE fundraising requests",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_safe",
        "provider": "mercury",
        "description": "Fetch a SAFE request, including its document link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "safe_id": _ref(
                    "mercury.list_safes", "SAFE ID from mercury.list_safes."
                ),
            },
            "required": ["safe_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_events",
        "provider": "mercury",
        "description": "List change events for transactions and account balances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource_type": _string(
                    "Only events for this kind of resource.",
                    enum=[
                        "transaction",
                        "checkingAccount",
                        "savingsAccount",
                        "treasuryAccount",
                        "investmentAccount",
                        "creditAccount",
                    ],
                ),
                "resource_id": _string(
                    "Only events for this transaction or account ID."
                ),
                **_page_props("events"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_event",
        "provider": "mercury",
        "description": "Fetch a change event with before and after values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_id": _ref(
                    "mercury.list_events", "Event ID from mercury.list_events."
                ),
            },
            "required": ["event_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_all_cards",
        "provider": "mercury",
        "description": "List debit and credit cards across the organization",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": _ref("mercury.list_accounts", "Account ID."),
                    "description": "Only cards on these accounts, from mercury.list_accounts.",
                },
                "status": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "active",
                            "frozen",
                            "cancelled",
                            "inactive",
                            "expired",
                            "suspended",
                        ],
                    },
                    "description": "Only cards in these statuses.",
                },
                "type": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["virtual", "physical"]},
                    "description": "Only virtual or physical cards.",
                },
                "kind": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["debit", "credit"]},
                    "description": "Only debit or credit cards.",
                },
                "user_id": _user_id_ref(
                    "Only cards held by this user, from mercury.list_users."
                ),
                "is_agent_card": {
                    "type": "boolean",
                    "description": "Only cards that are, or are not, agent cards.",
                },
                **_page_props("cards"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_card",
        "provider": "mercury",
        "description": "Fetch a card's status, limits and locks",
        "parameter_schema": _card_action_schema(),
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_card",
        "provider": "mercury",
        "description": "Issue a new virtual debit or credit card",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_ref("Cardholder user ID from mercury.list_users."),
                "kind": _string("Debit or credit card.", enum=["debit", "credit"]),
                "type": _string(
                    "Card type; only virtual cards can be issued by API.",
                    enum=["virtual"],
                ),
                "account_id": _ref(
                    "mercury.list_accounts",
                    "Checking account to draw from; required for debit cards.",
                ),
                "nickname": _string("Label for the card."),
                "spend_limit": _spend_limit_schema(),
            },
            "required": ["user_id", "kind"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_card",
        "provider": "mercury",
        "description": "Change a card's nickname or spending limit",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "card_id": _card_id_ref(),
                "nickname": _string("New nickname; an empty string clears it."),
                "spend_limit": _spend_limit_schema(atm=True),
            },
            "required": ["card_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.freeze_card",
        "provider": "mercury",
        "description": "Temporarily freeze an active card",
        "destructive": True,
        "parameter_schema": _card_action_schema(),
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.unfreeze_card",
        "provider": "mercury",
        "description": "Unfreeze a frozen card",
        "destructive": True,
        "parameter_schema": _card_action_schema(),
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.cancel_card",
        "provider": "mercury",
        "description": "Permanently cancel a card; this cannot be undone",
        "destructive": True,
        "parameter_schema": _card_action_schema(),
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_webhooks",
        "provider": "mercury",
        "description": "List webhook endpoints with their URL, status and event filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["active", "paused", "disabled", "deleted"],
                    },
                    "description": "Only webhooks in these statuses.",
                },
                **_page_props("webhooks"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_webhook",
        "provider": "mercury",
        "description": "Fetch a webhook endpoint's URL, status and event filters",
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _webhook_id_ref()},
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_webhook",
        "provider": "mercury",
        "description": "Register a webhook endpoint for Mercury events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": _string("HTTPS URL that receives event deliveries."),
                **_webhook_filter_props(),
            },
            "required": ["url"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_webhook",
        "provider": "mercury",
        "description": "Change a webhook's URL, filters or status",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_ref(),
                "url": _string("New delivery URL."),
                "status": _string(
                    "Pause or reactivate the webhook.", enum=["active", "paused"]
                ),
                **_webhook_filter_props(),
                "subscribe_all_events": {
                    "type": "boolean",
                    "description": "Set true to clear event_types and receive every type.",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.verify_webhook",
        "provider": "mercury",
        "description": "Send a test event to a webhook endpoint",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_ref(),
                "event_type": _string(
                    "Event type to test. Defaults to transaction.created.",
                    enum=_WEBHOOK_EVENT_TYPES,
                ),
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.delete_webhook",
        "provider": "mercury",
        "description": "Delete a webhook endpoint so Mercury stops sending it events",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"webhook_id": _webhook_id_ref()},
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_customers",
        "provider": "mercury",
        "description": "List invoicing customers with name, email and address",
        "parameter_schema": {"type": "object", "properties": _page_props("customers")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_customer",
        "provider": "mercury",
        "description": "Fetch an invoicing customer's name, email and address",
        "parameter_schema": {
            "type": "object",
            "properties": {"customer_id": _customer_id_ref()},
            "required": ["customer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_customer",
        "provider": "mercury",
        "description": "Add an invoicing customer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _customer_props(),
            "required": ["name", "email"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_customer",
        "provider": "mercury",
        "description": "Replace an invoicing customer's name, email and address",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": _customer_id_ref(),
                **_customer_props(),
                "resend_open_invoices": {
                    "type": "boolean",
                    "description": "Resend open invoices with the new details. Defaults to false.",
                },
            },
            "required": ["customer_id", "name", "email"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.delete_customer",
        "provider": "mercury",
        "description": "Delete an invoicing customer; this cannot be undone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"customer_id": _customer_id_ref()},
            "required": ["customer_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_invoices",
        "provider": "mercury",
        "description": "List invoices with status, amount, customer and due date",
        "parameter_schema": {"type": "object", "properties": _page_props("invoices")},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_invoice",
        "provider": "mercury",
        "description": "Fetch an invoice with its status and payment details",
        "parameter_schema": {
            "type": "object",
            "properties": {"invoice_id": _invoice_id_ref()},
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_invoice",
        "provider": "mercury",
        "description": "Create an invoice and optionally email it to the customer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": _customer_id_ref(),
                "destination_account_id": _ref(
                    "mercury.list_accounts",
                    "Checking or savings account that receives payment.",
                ),
                **_invoice_props(),
                "currency_code": _string("ISO 4217 currency code. Defaults to USD."),
                "send_email_option": _string(
                    "SendNow emails the invoice now; DontSend skips it. Defaults to SendNow.",
                    enum=["SendNow", "DontSend"],
                ),
            },
            "required": [
                "customer_id",
                "destination_account_id",
                "invoice_date",
                "due_date",
                "line_items",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_invoice",
        "provider": "mercury",
        "description": "Replace an invoice's dates, line items and payment options",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"invoice_id": _invoice_id_ref(), **_invoice_props()},
            "required": [
                "invoice_id",
                "invoice_date",
                "due_date",
                "invoice_number",
                "line_items",
                "cc_emails",
                "credit_card_enabled",
                "ach_debit_enabled",
                "use_real_account_number",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.cancel_invoice",
        "provider": "mercury",
        "description": "Cancel an invoice; this cannot be undone",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"invoice_id": _invoice_id_ref()},
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_invoice_attachments",
        "provider": "mercury",
        "description": "List files attached to an invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {"invoice_id": _invoice_id_ref()},
            "required": ["invoice_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_invoice_attachment",
        "provider": "mercury",
        "description": "Fetch an invoice attachment with a fresh download URL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": _string(
                    "Attachment ID from mercury.list_invoice_attachments."
                ),
            },
            "required": ["attachment_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_budgets",
        "provider": "mercury",
        "description": "List spend budgets with name, status and cadence",
        "parameter_schema": {
            "type": "object",
            "properties": _page_props("budgets", start_at=True),
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.get_budget",
        "provider": "mercury",
        "description": "Fetch a budget's status, limit, cadence and dates",
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_ref()},
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.create_budget",
        "provider": "mercury",
        "description": "Create a draft budget; publish it from the Mercury dashboard",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "frequency": _string(
                    "How often the budget resets.", enum=_BUDGET_FREQUENCIES
                ),
                **_budget_props(),
            },
            "required": ["frequency"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.update_budget",
        "provider": "mercury",
        "description": "Edit a budget; a published budget gets a new version",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_ref(),
                "frequency": _string(
                    "How often the budget resets; drafts only.",
                    enum=_BUDGET_FREQUENCIES,
                ),
                **_budget_props(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.archive_budget",
        "provider": "mercury",
        "description": "Archive a published budget or delete a draft",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_ref(), **_budget_idempotency_prop()},
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.assign_transaction_to_budget",
        "provider": "mercury",
        "description": "Count a transaction against a budget",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_ref(),
                "transaction_id": _string(
                    "Transaction ID from mercury.list_all_transactions."
                ),
                "allow_overspend": {
                    "type": "boolean",
                    "description": "Allow the assignment even if it overspends the budget.",
                },
                **_budget_idempotency_prop(),
            },
            "required": ["budget_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_budget_expenditures",
        "provider": "mercury",
        "description": "List transactions assigned to a budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_ref(),
                **_page_props("expenditures", start_at=True),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "mercury.list_budget_members",
        "provider": "mercury",
        "description": "List a budget's members and their cycle spend",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_ref(),
                **_page_props("members", start_at=True),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]
