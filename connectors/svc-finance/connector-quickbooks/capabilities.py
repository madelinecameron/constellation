"""QuickBooks capability declarations."""

import adapter

# QBO scopes are coarse: com.intuit.quickbooks.accounting (read+write),
# com.intuit.quickbooks.payment, openid/email/profile.
SCOPE_ACCOUNTING = "com.intuit.quickbooks.accounting"
SCOPE_OPENID = "openid"
SCOPE_EMAIL = "email"
SCOPE_PROFILE = "profile"
SCOPE_PAYMENT = "com.intuit.quickbooks.payment"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_ACCOUNTING,
        "label": "Read and write QuickBooks Online accounting data",
        "capabilities": [
            "quickbooks.list_customers",
            "quickbooks.get_customer",
            "quickbooks.create_customer",
            "quickbooks.list_invoices",
            "quickbooks.get_invoice",
            "quickbooks.create_invoice",
            "quickbooks.list_accounts",
            "quickbooks.get_company_info",
            "quickbooks.run_query",
        ],
        "default": True,
    },
]


def _env():
    return {
        "type": "string",
        "enum": ["sandbox", "production"],
        "default": "sandbox",
        "description": "QuickBooks environment to call; defaults to sandbox.",
    }


def _idempotency() -> dict:
    return {
        "type": "string",
        "description": "Dedup token of letters, digits, dot, dash or underscore. UUID4 when omitted.",
        "maxLength": 50,
        "pattern": adapter.IDEMPOTENCY_KEY_PATTERN,
    }


CAPABILITIES = [
    {
        "capability_id": "quickbooks.list_customers",
        "provider": "quickbooks",
        "description": "List customers (optionally filtered)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_id": {"type": "string"},
                "where": {"type": "string", "description": "Optional QBO WHERE clause"},
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "start_position": {"type": "integer", "minimum": 1, "default": 1},
                "environment": _env(),
            },
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.get_customer",
        "provider": "quickbooks",
        "description": "Fetch a single customer by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "x-enum-from": "quickbooks.list_customers",
                },
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["customer_id"],
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.create_customer",
        "provider": "quickbooks",
        "description": "Create a new customer",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {"type": "string"},
                "primary_email": {"type": "string"},
                "primary_phone": {"type": "string"},
                "company_name": {"type": "string"},
                "notes": {"type": "string"},
                "idempotency_key": _idempotency(),
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["display_name"],
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.list_invoices",
        "provider": "quickbooks",
        "description": "List invoices",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_id": {"type": "string"},
                "where": {"type": "string"},
                "max_results": {"type": "integer", "default": 100},
                "start_position": {"type": "integer", "default": 1},
                "environment": _env(),
            },
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.get_invoice",
        "provider": "quickbooks",
        "description": "Fetch a single invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {
                    "type": "string",
                    "x-enum-from": "quickbooks.list_invoices",
                },
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["invoice_id"],
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.create_invoice",
        "provider": "quickbooks",
        "description": "Create an invoice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "x-enum-from": "quickbooks.list_customers",
                },
                "line_items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "amount": {"type": "number"},
                            "description": {"type": "string"},
                            "item_id": {"type": "string"},
                            "qty": {"type": "number"},
                            "unit_price": {"type": "number"},
                            "detail_type": {"type": "string"},
                        },
                        "required": ["amount"],
                    },
                    "minItems": 1,
                },
                "txn_date": {"type": "string"},
                "due_date": {"type": "string"},
                "idempotency_key": _idempotency(),
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["customer_id", "line_items"],
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.list_accounts",
        "provider": "quickbooks",
        "description": "List accounts (chart of accounts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_id": {"type": "string"},
                "where": {"type": "string"},
                "environment": _env(),
            },
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.get_company_info",
        "provider": "quickbooks",
        "description": "Get company metadata",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "quickbooks.run_query",
        "provider": "quickbooks",
        "description": "Run a raw QBO SQL-like query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "realm_id": {"type": "string"},
                "environment": _env(),
            },
            "required": ["query"],
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    },
]


_ACCOUNTS = "quickbooks.list_accounts"


def _realm():
    return {
        "type": "string",
        "description": "Company realm ID; defaults to the connected company.",
    }


def _id(source: str, description: str) -> dict:
    return {"type": "string", "description": description, "x-enum-from": source}


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _num(description: str) -> dict:
    return {"type": "number", "description": description}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _date(description: str) -> dict:
    return {"type": "string", "format": "date", "description": description}


def _address(description: str) -> dict:
    return {
        "type": "object",
        "description": description,
        "properties": {
            "line1": _str("First street line."),
            "line2": _str("Second street line."),
            "city": _str("City."),
            "country_sub_division_code": _str("State or region code, such as CA."),
            "postal_code": _str("Postal or ZIP code."),
            "country": _str("Country name or code."),
        },
    }


def _lines(description: str, properties: dict, required: list) -> dict:
    return {
        "type": "array",
        "description": description,
        "minItems": 1,
        "items": {"type": "object", "properties": properties, "required": required},
    }


_LINE_AMOUNT = _num("Line amount in the transaction currency.")
_LINE_DESC = _str("Text shown on the line.")
_LINE_CLASS = _id("quickbooks.list_classes", "Class from list_classes.")
_LINE_TAX = _id("quickbooks.list_tax_codes", "Tax code from list_tax_codes.")

_SALES_LINES = _lines(
    "Products or services sold; replaces all lines on update.",
    {
        "amount": _LINE_AMOUNT,
        "description": _LINE_DESC,
        "detail_type": _str(
            "Line kind; defaults to SalesItemLineDetail.",
            enum=["SalesItemLineDetail", "DescriptionOnly"],
        ),
        "item_id": _id("quickbooks.list_items", "Product or service from list_items."),
        "qty": _num("Quantity sold."),
        "unit_price": _num("Price per unit."),
        "tax_code_id": _LINE_TAX,
        "class_id": _LINE_CLASS,
        "service_date": _date("Date the service was performed, YYYY-MM-DD."),
    },
    ["amount"],
)

_EXPENSE_LINES = _lines(
    "Expense lines; each needs account_id or item_id. Replaces all lines on update.",
    {
        "amount": _LINE_AMOUNT,
        "description": _LINE_DESC,
        "account_id": _id(_ACCOUNTS, "Expense account from list_accounts."),
        "item_id": _id("quickbooks.list_items", "Product or service from list_items."),
        "qty": _num("Quantity, for item lines."),
        "unit_price": _num("Price per unit, for item lines."),
        "customer_id": _id(
            "quickbooks.list_customers", "Customer to bill this cost to."
        ),
        "billable_status": _str(
            "Whether the cost can be billed to the customer.",
            enum=["Billable", "NotBillable", "HasBeenBilled"],
        ),
        "tax_code_id": _LINE_TAX,
        "class_id": _LINE_CLASS,
    },
    ["amount"],
)

_JOURNAL_LINES = _lines(
    "Journal lines; total debits must equal total credits.",
    {
        "amount": _LINE_AMOUNT,
        "posting_type": _str("Debit or credit side.", enum=["Debit", "Credit"]),
        "account_id": _id(_ACCOUNTS, "Account from list_accounts."),
        "description": _LINE_DESC,
        "entity_type": _str(
            "Kind of name on the line.", enum=["Customer", "Vendor", "Employee"]
        ),
        "entity_id": _str("Customer, vendor or employee ID for the line."),
        "class_id": _LINE_CLASS,
        "department_id": _id(
            "quickbooks.list_departments", "Location from list_departments."
        ),
        "tax_code_id": _LINE_TAX,
    },
    ["amount", "posting_type", "account_id"],
)

_DEPOSIT_LINES = _lines(
    "Deposit lines; each needs account_id or a linked txn_id.",
    {
        "amount": _LINE_AMOUNT,
        "description": _LINE_DESC,
        "account_id": _id(_ACCOUNTS, "Income or other account the money came from."),
        "txn_id": _str("Payment or sales receipt ID held in Undeposited Funds."),
        "txn_type": _str(
            "Type of the linked transaction; defaults to Payment.",
            enum=["Payment", "SalesReceipt", "RefundReceipt", "JournalEntry"],
        ),
        "payment_method_id": _id(
            "quickbooks.list_payment_methods",
            "Payment method from list_payment_methods.",
        ),
        "check_num": _str("Check number, if paid by check."),
        "class_id": _LINE_CLASS,
    },
    ["amount"],
)


def _linked_lines(types: list) -> dict:
    return _lines(
        "Transactions this payment is applied to.",
        {
            "amount": _num("Amount applied to the linked transaction."),
            "txn_id": _str("ID of the invoice, bill or other transaction to apply to."),
            "txn_type": _str("Type of the linked transaction.", enum=types),
        },
        ["amount", "txn_id", "txn_type"],
    )


_PROPS: dict = {
    "display_name": _str("Name shown in QuickBooks; must be unique across names."),
    "company_name": _str("Business name."),
    "given_name": _str("First name."),
    "family_name": _str("Last name."),
    "primary_email": _str("Main email address."),
    "primary_phone": _str("Main phone number."),
    "mobile_phone": _str("Mobile phone number."),
    "web_addr": _str("Website URL."),
    "active": _bool("Set false to make the record inactive."),
    "notes": _str("Free-form notes about the customer."),
    "bill_address": _address("Billing address."),
    "ship_address": _address("Shipping address."),
    "primary_address": _address("Home address."),
    "term_id": _id("quickbooks.list_terms", "Payment terms from list_terms."),
    "payment_method_id": _id(
        "quickbooks.list_payment_methods", "Payment method from list_payment_methods."
    ),
    "taxable": _bool("Whether sales tax applies."),
    "acct_num": _str("Account number for this record."),
    "vendor_1099": _bool("Track payments to this vendor for 1099 reporting."),
    "currency": _str("ISO 4217 currency code, for multicurrency companies."),
    "exchange_rate": _num(
        "Home-currency units per one unit of the transaction currency."
    ),
    "employee_number": _str("Employee number assigned by the company."),
    "hired_date": _date("Hire date, YYYY-MM-DD."),
    "released_date": _date("Release date, YYYY-MM-DD."),
    "billable_time": _bool("Whether this employee's time is billable by default."),
    "bill_rate": _num("Default hourly bill rate."),
    "name": _str("Name of the record."),
    "description": _str("Description text."),
    "account_type": _str("QuickBooks account type, such as Bank or Expense."),
    "account_sub_type": _str("QuickBooks account sub-type, such as Checking."),
    "tax_code_id": _id(
        "quickbooks.list_tax_codes", "Default tax code from list_tax_codes."
    ),
    "purchase_description": _str("Description shown on purchase forms."),
    "unit_price": _num("Sales price per unit."),
    "purchase_cost": _num("Purchase cost per unit."),
    "sku": _str("Stock keeping unit."),
    "income_account_id": _id(_ACCOUNTS, "Income account from list_accounts."),
    "expense_account_id": _id(_ACCOUNTS, "Expense or COGS account from list_accounts."),
    "asset_account_id": _id(_ACCOUNTS, "Inventory asset account from list_accounts."),
    "track_qty_on_hand": _bool(
        "Track inventory quantity; required for Inventory items."
    ),
    "qty_on_hand": _num("Starting quantity on hand, for inventory items."),
    "inv_start_date": _date("Date the quantity on hand applies from, YYYY-MM-DD."),
    "due_days": _int("Days after the transaction date that payment is due."),
    "discount_percent": _num("Early payment discount percentage."),
    "discount_days": _int("Days within which the early payment discount applies."),
    "tax_tracked_on_sales": _bool("Whether this agency's tax is tracked on sales."),
    "tax_tracked_on_purchases": _bool(
        "Whether this agency's tax is tracked on purchases."
    ),
    "code": _str("ISO 4217 currency code to add, such as EUR."),
    "note": _str("Note text for the attachment."),
    "file_name": _str("File name to record on the attachment."),
    "category": _str("Attachment category, such as Document or Receipt."),
    "entity_type": _str("Type of record to attach to, such as Invoice or Bill."),
    "entity_id": _str("ID of the record to attach to."),
    "include_on_send": _bool("Include the attachment when the form is emailed."),
    "txn_date": _date("Transaction date, YYYY-MM-DD; defaults to today."),
    "due_date": _date("Due date, YYYY-MM-DD; defaults from the payment terms."),
    "doc_number": _str(
        "Reference number on the form; QuickBooks assigns one when omitted."
    ),
    "private_note": _str("Internal memo not shown to the customer or vendor."),
    "customer_memo": _str("Message shown to the customer on the form."),
    "bill_email": _str("Email address the form is sent to."),
    "customer_id": _id("quickbooks.list_customers", "Customer from list_customers."),
    "vendor_id": _id("quickbooks.list_vendors", "Vendor from list_vendors."),
    "employee_id": _id("quickbooks.list_employees", "Employee from list_employees."),
    "item_id": _id("quickbooks.list_items", "Product or service from list_items."),
    "class_id": _id("quickbooks.list_classes", "Class from list_classes."),
    "department_id": _id(
        "quickbooks.list_departments", "Location from list_departments."
    ),
    "ap_account_id": _id(_ACCOUNTS, "Accounts payable account from list_accounts."),
    "deposit_to_account_id": _id(_ACCOUNTS, "Bank or Undeposited Funds account."),
    "payment_ref_num": _str(
        "Reference number for the payment, such as a check number."
    ),
    "expiration_date": _date("Date the estimate expires, YYYY-MM-DD."),
    "txn_status": _str(
        "Estimate status.", enum=["Pending", "Accepted", "Closed", "Rejected"]
    ),
    "total_amount": _num("Total amount of the payment."),
    "pay_type": _str("How the bill is paid.", enum=["Check", "CreditCard"]),
    "bank_account_id": _id(_ACCOUNTS, "Bank account the money comes from."),
    "credit_card_account_id": _id(_ACCOUNTS, "Credit card account from list_accounts."),
    "from_account_id": _id(_ACCOUNTS, "Account the money leaves."),
    "to_account_id": _id(_ACCOUNTS, "Account the money arrives in."),
    "amount": _num("Amount moved."),
    "account_id": _id(
        _ACCOUNTS, "Bank or credit card account the expense was paid from."
    ),
    "payment_type": _str(
        "How the expense was paid.", enum=["Cash", "Check", "CreditCard"]
    ),
    "credit": _bool("For credit card expenses, true records a refund instead."),
    "payee_id": _str("Vendor, customer or employee ID that was paid."),
    "payee_type": _str(
        "Kind of payee; defaults to Vendor.", enum=["Vendor", "Customer", "Employee"]
    ),
    "po_email": _str("Email address the purchase order is sent to."),
    "po_status": _str("Purchase order status.", enum=["Open", "Closed"]),
    "memo": _str("Memo printed on the form."),
    "adjustment": _bool("Mark the journal entry as an adjusting entry."),
    "hours": _int("Hours worked.", minimum=0),
    "minutes": _int("Minutes worked in addition to hours.", minimum=0, maximum=59),
    "start_time": _str("Start time as an ISO 8601 timestamp."),
    "end_time": _str("End time as an ISO 8601 timestamp."),
    "billable_status": _str(
        "Whether the time can be billed.",
        enum=["Billable", "NotBillable", "HasBeenBilled"],
    ),
    "hourly_rate": _num("Hourly rate for billable time."),
    "adjust_account_id": _id(
        _ACCOUNTS, "Account the adjustment posts to, such as Inventory Shrinkage."
    ),
}

_OVERRIDES: dict = {
    ("account", "parent_id"): _id(
        _ACCOUNTS, "Parent account, to create a sub-account."
    ),
    ("item", "parent_id"): _id("quickbooks.list_items", "Parent category or item."),
    ("item", "type"): _str(
        "Item type.", enum=["Service", "NonInventory", "Inventory", "Category"]
    ),
    ("item", "description"): _str("Description shown on sales forms."),
    ("class", "parent_id"): _id("quickbooks.list_classes", "Parent class."),
    ("department", "parent_id"): _id("quickbooks.list_departments", "Parent location."),
    ("payment_method", "type"): _str(
        "Payment method kind.", enum=["CREDIT_CARD", "NON_CREDIT_CARD"]
    ),
    ("journal_code", "type"): _str(
        "Journal code type.",
        enum=["Expenses", "Sales", "Bank", "Nouveaux", "Wages", "Cash", "Others"],
    ),
    ("tax_agency", "display_name"): _str("Name of the tax agency."),
    ("time_activity", "description"): _str("Notes about the work done."),
    ("time_activity", "customer_id"): _id(
        "quickbooks.list_customers", "Customer the time was spent for."
    ),
    ("time_activity", "vendor_id"): _id(
        "quickbooks.list_vendors", "Vendor who did the work, if not an employee."
    ),
    ("time_activity", "employee_id"): _id(
        "quickbooks.list_employees", "Employee who did the work."
    ),
    ("time_activity", "item_id"): _id(
        "quickbooks.list_items", "Service item the time is billed as."
    ),
    ("credit_card_payment", "amount"): _num("Amount paid toward the card balance."),
    ("credit_card_payment", "vendor_id"): _id(
        "quickbooks.list_vendors", "Card issuer as a vendor, if tracked."
    ),
    ("bill_payment", "total_amount"): _num("Total amount paid to the vendor."),
    ("sales_receipt", "deposit_to_account_id"): _id(
        _ACCOUNTS, "Account the sale is deposited to."
    ),
    ("refund_receipt", "deposit_to_account_id"): _id(
        _ACCOUNTS, "Account the refund is paid from."
    ),
    ("payment", "deposit_to_account_id"): _id(
        _ACCOUNTS, "Account the payment is deposited to."
    ),
    ("deposit", "deposit_to_account_id"): _id(
        _ACCOUNTS, "Bank account receiving the deposit."
    ),
    ("customer", "display_name"): _str("Name shown in QuickBooks; must be unique."),
}

_ADJUSTMENT_LINES = _lines(
    "Items to adjust; replaces all lines on update.",
    {
        "item_id": _id("quickbooks.list_items", "Inventory item from list_items."),
        "qty_diff": _num("Change in quantity on hand; negative to reduce stock."),
    },
    ["item_id", "qty_diff"],
)

_LINE_PROPS = {
    "sales_lines": _SALES_LINES,
    "expense_lines": _EXPENSE_LINES,
    "journal_lines": _JOURNAL_LINES,
    "deposit_lines": _DEPOSIT_LINES,
    "adjustment_lines": _ADJUSTMENT_LINES,
}

_LINKED_TYPES = {
    "payment": ["Invoice", "CreditMemo", "JournalEntry"],
    "bill_payment": ["Bill", "VendorCredit", "JournalEntry"],
}

_EXTRA_FIELDS = {
    "bill_payment": ("bank_account_id", "credit_card_account_id"),
    "expense": ("payee_id", "payee_type"),
    "attachable": ("entity_type", "entity_id", "include_on_send"),
}

_LABELS = {
    "customer": "customer",
    "invoice": "invoice",
    "account": "chart-of-accounts entry",
    "vendor": "vendor",
    "employee": "employee",
    "item": "product or service",
    "class": "class",
    "department": "location (department)",
    "term": "payment term",
    "payment_method": "payment method",
    "tax_agency": "tax agency",
    "tax_code": "tax code",
    "tax_rate": "tax rate",
    "tax_classification": "tax classification",
    "tax_payment": "sales tax payment",
    "company_currency": "company currency",
    "customer_type": "customer type",
    "budget": "budget",
    "reimburse_charge": "reimbursable charge",
    "journal_code": "journal code (France)",
    "recurring_transaction": "recurring transaction template",
    "exchange_rate": "exchange rate",
    "attachable": "attachment note",
    "estimate": "estimate",
    "sales_receipt": "sales receipt",
    "credit_memo": "credit memo",
    "refund_receipt": "refund receipt",
    "payment": "customer payment",
    "deposit": "bank deposit",
    "transfer": "transfer between accounts",
    "bill": "bill",
    "bill_payment": "bill payment",
    "vendor_credit": "vendor credit",
    "expense": "expense (purchase)",
    "purchase_order": "purchase order",
    "journal_entry": "journal entry",
    "time_activity": "time activity",
    "credit_card_payment": "credit card payment",
    "inventory_adjustment": "inventory quantity adjustment",
}

_PLURAL_LABELS = {
    "class": "classes",
    "department": "locations (departments)",
    "tax_agency": "tax agencies",
    "company_currency": "company currencies",
    "journal_code": "journal codes (France)",
    "attachable": "attachments",
    "expense": "expenses (purchases)",
    "journal_entry": "journal entries",
    "time_activity": "time activities",
    "transfer": "transfers between accounts",
    "reimburse_charge": "reimbursable charges",
    "recurring_transaction": "recurring transaction templates",
    "item": "products and services",
    "account": "chart-of-accounts entries",
}

MONEY_MOVERS = frozenset(
    {
        "quickbooks.create_payment",
        "quickbooks.create_sales_receipt",
        "quickbooks.create_refund_receipt",
        "quickbooks.create_deposit",
        "quickbooks.create_transfer",
        "quickbooks.create_bill_payment",
        "quickbooks.create_expense",
        "quickbooks.create_credit_card_payment",
        "quickbooks.create_charge",
        "quickbooks.capture_charge",
        "quickbooks.refund_charge",
        "quickbooks.void_charge",
        "quickbooks.create_echeck",
        "quickbooks.refund_echeck",
    }
)


def _field_prop(ent, param: str, kind: str) -> dict:
    if (ent.key, param) in _OVERRIDES:
        return _OVERRIDES[(ent.key, param)]
    if kind == "linked_lines":
        return _linked_lines(_LINKED_TYPES[ent.key])
    if kind in _LINE_PROPS:
        return _LINE_PROPS[kind]
    return _PROPS[param]


def _field_props(ent) -> dict:
    props = {param: _field_prop(ent, param, kind) for param, _, kind in ent.fields}
    for param in _EXTRA_FIELDS.get(ent.key, ()):
        props[param] = _field_prop(ent, param, "str")
    return props


def _a(label: str) -> str:
    return f"an {label}" if label[0] in "aeiou" else f"a {label}"


def _list_source(ent) -> str:
    return f"quickbooks.list_{ent.plural}"


def _entity_id_prop(ent) -> dict:
    label = _LABELS[ent.key]
    if "list" not in ent.ops:
        return _str(f"ID of the {label}, from its create response or run_query.")
    return _id(_list_source(ent), f"ID of the {label}, from list_{ent.plural}.")


def _sync_token(ent) -> dict:
    return _str(f"Current SyncToken from get_{ent.key}; stale tokens are rejected.")


def _cap(cap_id: str, description: str, props: dict, required: list, **extra):
    return {
        "capability_id": cap_id,
        "provider": "quickbooks",
        "description": description,
        **extra,
        "parameter_schema": {
            "type": "object",
            "properties": {**props, "realm_id": _realm(), "environment": _env()},
            "required": required,
        },
        "required_scopes": [SCOPE_ACCOUNTING],
        "scope_options": _SCOPE_OPTIONS,
    }


def _entity_capabilities(ent) -> list:
    label = _LABELS[ent.key]
    plural = _PLURAL_LABELS.get(ent.key, label + "s")
    id_prop = {ent.id_param: _entity_id_prop(ent)}
    write = {"destructive": True}
    caps = []
    for op in ent.ops:
        cap_id = adapter._capability_id(ent, op)
        if op == "list":
            caps.append(
                _cap(
                    cap_id,
                    f"Query {plural} with an optional WHERE and ORDERBY, "
                    "up to 1000 per page",
                    {
                        "where": _str(
                            "Optional QBO query WHERE clause, such as Active = true."
                        ),
                        "order_by": _str(
                            "Optional ORDERBY clause, such as MetaData.LastUpdatedTime DESC."
                        ),
                        "max_results": _int(
                            "Page size, 1 to 1000.",
                            minimum=1,
                            maximum=1000,
                            default=100,
                        ),
                        "start_position": _int(
                            "1-based offset of the first result.", minimum=1, default=1
                        ),
                    },
                    [],
                )
            )
        elif op == "get":
            text = (
                f"Fetch {_a(label)} by ID, including the SyncToken needed to update it"
                if "update" in ent.ops
                else f"Fetch {_a(label)} by ID with its full record"
            )
            caps.append(_cap(cap_id, text, id_prop, [ent.id_param]))
        elif op == "create":
            props = {
                **_field_props(ent),
                "idempotency_key": _idempotency(),
            }
            required = list(ent.create_required)
            if cap_id in MONEY_MOVERS:
                required.append("idempotency_key")
            text = (
                f"Create {_a(label)}; a retry with the same idempotency_key "
                "returns the original"
            )
            caps.append(_cap(cap_id, text, props, required, **write))
        elif op == "update":
            props = {
                **id_prop,
                "sync_token": _sync_token(ent),
                **_field_props(ent),
                "idempotency_key": _idempotency(),
            }
            caps.append(
                _cap(
                    cap_id,
                    f"Sparse-update {_a(label)}; only the fields you pass change",
                    props,
                    [ent.id_param, "sync_token"],
                    **write,
                )
            )
        elif op in ("delete", "void"):
            props = {
                **id_prop,
                "sync_token": _sync_token(ent),
                "idempotency_key": _idempotency(),
            }
            text = (
                f"Permanently delete {_a(label)}"
                if op == "delete"
                else f"Void {_a(label)}, zeroing its amounts but keeping the record"
            )
            caps.append(
                _cap(cap_id, text, props, [ent.id_param, "sync_token"], **write)
            )
        elif op == "send":
            props = {
                **id_prop,
                "email_to": _str("Recipient email; defaults to the email on the form."),
                "idempotency_key": _idempotency(),
            }
            caps.append(
                _cap(
                    cap_id,
                    f"Email {_a(label)} to its recipient",
                    props,
                    [ent.id_param],
                    **write,
                )
            )
    return caps


_REPORT_PROPS = {
    "start_date": _date("Report start date, YYYY-MM-DD."),
    "end_date": _date("Report end date, YYYY-MM-DD."),
    "date_macro": _str(
        "Predefined period used when no dates are given, such as This Fiscal Year."
    ),
    "accounting_method": _str("Cash or accrual basis.", enum=["Cash", "Accrual"]),
    "summarize_column_by": _str(
        "How columns are grouped.",
        enum=[
            "Total",
            "Month",
            "Week",
            "Days",
            "Quarter",
            "Year",
            "Customers",
            "Vendors",
            "Classes",
            "Departments",
            "Employees",
            "ProductsAndServices",
        ],
    ),
    "customer_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these customer IDs, from list_customers.",
    },
    "vendor_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these vendor IDs, from list_vendors.",
    },
    "item_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these item IDs, from list_items.",
    },
    "class_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these class IDs, from list_classes.",
    },
    "department_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these location IDs, from list_departments.",
    },
    "account_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these account IDs, from list_accounts.",
    },
    "aging_method": _str(
        "Date aging is measured from, for aging reports.",
        enum=["Report_Date", "Current"],
    ),
    "report_date": _date("As-of date for aging reports, YYYY-MM-DD."),
    "columns": _str("Comma-separated column names to include, for detail reports."),
    "group_by": _str("Grouping for detail reports, such as Customer or Account."),
    "sort_by": _str("Column to sort detail reports by."),
    "sort_order": _str("Sort direction.", enum=["ascend", "descend"]),
    "source_account_ids": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these source account IDs, for GeneralLedgerFR.",
    },
    "source_account_type": _str(
        "Only include this source account type, such as Bank, for GeneralLedgerFR."
    ),
    "journal_codes": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Only include these journal code names, from list_journal_codes.",
    },
    "attachment_type": _str(
        "Include attachment links in FECReport.", enum=["TEMPORARY_LINKS", "NONE"]
    ),
    "with_qbo_identifier": _bool(
        "Add transaction ID and sequence columns to FECReport."
    ),
    "add_due_date": _bool("Add the due date column to FECReport."),
}


def _report_capabilities() -> list:
    named = [
        ("quickbooks.report_profit_and_loss", "Profit and loss report"),
        ("quickbooks.report_balance_sheet", "Balance sheet report"),
        ("quickbooks.report_cash_flow", "Cash flow statement"),
    ]
    caps = [_cap(cap_id, text, dict(_REPORT_PROPS), []) for cap_id, text in named]
    caps.append(
        _cap(
            "quickbooks.run_report",
            "Run any standard QuickBooks report by name",
            {
                "report": _str("Report to run.", enum=list(adapter.REPORTS)),
                **_REPORT_PROPS,
            },
            ["report"],
        )
    )
    return caps


def _settings_capabilities() -> list:
    prefs = {
        param: {
            "type": "object",
            "description": f"Fields to change in the {key} section of get_preferences.",
        }
        for param, key in adapter.PREFERENCE_SECTIONS.items()
    }
    write = {"destructive": True}
    return [
        _cap(
            "quickbooks.update_company_info",
            "Sparse-update company name, addresses and contact details",
            {
                "sync_token": _str("Current SyncToken from get_company_info."),
                "company_name": _str("Company name shown in QuickBooks."),
                "legal_name": _str("Legal business name."),
                "company_address": _address("Company address."),
                "legal_address": _address("Legal address."),
                "customer_communication_address": _address(
                    "Address shown to customers."
                ),
                "email": _str("Company email address."),
                "customer_communication_email": _str(
                    "Email address shown to customers."
                ),
                "primary_phone": _str("Company phone number."),
                "web_addr": _str("Company website URL."),
                "idempotency_key": _idempotency(),
            },
            ["sync_token"],
            **write,
        ),
        _cap("quickbooks.get_preferences", "Get company preferences", {}, []),
        _cap(
            "quickbooks.update_preferences",
            "Sparse-update company preference sections",
            {
                "sync_token": _str("Current SyncToken from get_preferences."),
                **prefs,
                "idempotency_key": _idempotency(),
            },
            ["sync_token"],
            **write,
        ),
        _cap(
            "quickbooks.get_exchange_rate",
            "Get the exchange rate for a currency on a date",
            {
                "source_currency_code": _str("ISO 4217 code of the foreign currency."),
                "as_of_date": _date("Rate date, YYYY-MM-DD; defaults to today."),
            },
            ["source_currency_code"],
        ),
        _cap(
            "quickbooks.update_exchange_rate",
            "Set the exchange rate for a currency on a date",
            {
                "source_currency_code": _str("ISO 4217 code of the foreign currency."),
                "target_currency_code": _str(
                    "Home currency code; defaults to the company's."
                ),
                "rate": _num(
                    "Home-currency units per one unit of the source currency."
                ),
                "as_of_date": _date("Date the rate applies to, YYYY-MM-DD."),
                "sync_token": _str("Current SyncToken from get_exchange_rate."),
                "idempotency_key": _idempotency(),
            },
            ["source_currency_code", "rate", "as_of_date", "sync_token"],
            **write,
        ),
        _cap(
            "quickbooks.create_tax_code",
            "Create a sales tax code with new or existing tax rates",
            {
                "name": _str("Name of the new tax code, up to 100 chars."),
                "tax_rate_details": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Rates in the code; give tax_rate_id to reuse one.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "tax_rate_id": _id(
                                "quickbooks.list_tax_rates",
                                "Existing rate from list_tax_rates.",
                            ),
                            "tax_rate_name": _str("Name for a new tax rate."),
                            "rate_value": _num(
                                "Percentage for a new tax rate, such as 8."
                            ),
                            "tax_agency_id": _id(
                                "quickbooks.list_tax_agencies",
                                "Agency for a new rate, from list_tax_agencies.",
                            ),
                            "tax_applicable_on": _str(
                                "Whether the rate applies to sales or purchases.",
                                enum=["Sales", "Purchase"],
                            ),
                        },
                    },
                },
                "idempotency_key": _idempotency(),
            },
            ["name", "tax_rate_details"],
            **write,
        ),
        _cap(
            "quickbooks.list_changes",
            "List records changed since a time (change data capture, up to 30 days)",
            {
                "entities": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string", "enum": list(adapter.CDC_ENTITIES)},
                    "description": "Entity types to check for changes.",
                },
                "changed_since": _str(
                    "ISO 8601 timestamp within the last 30 days.", format="date-time"
                ),
            },
            ["entities", "changed_since"],
        ),
    ]


def _user_info_capability() -> dict:
    return {
        "capability_id": "quickbooks.get_user_info",
        "provider": "quickbooks",
        "description": "Get the signed-in Intuit user's ID, email and name",
        "parameter_schema": {
            "type": "object",
            "properties": {"environment": _env()},
            "required": [],
        },
        "required_scopes": [SCOPE_OPENID, SCOPE_EMAIL, SCOPE_PROFILE],
        "scope_options": _SCOPE_OPTIONS,
    }


def _entitlements_capability() -> dict:
    return _cap(
        "quickbooks.get_entitlements",
        "Get the company's plan, enabled features and usage limits",
        {},
        [],
    )


_SCHEDULE = {
    "type": "object",
    "description": "When the template runs; fields allowed depend on interval_type.",
    "properties": {
        "interval_type": _str(
            "How often it repeats.", enum=["Daily", "Weekly", "Monthly", "Yearly"]
        ),
        "num_interval": _int("Repeat every this many intervals.", minimum=1),
        "day_of_month": _int("Day of the month to run, for Monthly or Yearly."),
        "day_of_week": _str(
            "Day of the week to run, for Weekly or Monthly.",
            enum=[
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ],
        ),
        "week_of_month": _str(
            "Week of the month, used with day_of_week.",
            enum=["First", "Second", "Third", "Fourth", "Last"],
        ),
        "month_of_year": _str("Month to run, for Yearly, such as January."),
        "start_date": _date("First run date, YYYY-MM-DD."),
        "end_date": _date("Last run date, YYYY-MM-DD."),
        "max_occurrences": _int("Stop after this many runs.", minimum=1),
        "days_before": _int("Create the transaction this many days early."),
        "remind_days": _int("Remind this many days early, for Reminded templates."),
    },
}


def _recurring_capabilities() -> list:
    txn_props: dict = {}
    line_props: dict = {}
    for ent in adapter.RECURRING_ENTITIES.values():
        for param, prop in _field_props(ent).items():
            if param == "line_items":
                line_props.update(prop["items"]["properties"])
            else:
                txn_props.setdefault(param, _PROPS.get(param, prop))
    txn_props["line_items"] = _lines(
        "Lines in the shape the create capability for txn_type takes.",
        line_props,
        ["amount"],
    )
    txn_types = list(adapter.RECURRING_ENTITIES)
    write = {"destructive": True}
    return [
        _cap(
            "quickbooks.create_recurring_transaction",
            "Create a recurring template for an invoice, bill or other transaction",
            {
                "txn_type": _str("Kind of transaction to repeat.", enum=txn_types),
                "name": _str("Template name shown in QuickBooks."),
                "recur_type": _str(
                    "Run automatically, remind only, or save as an unscheduled template.",
                    enum=["Automated", "Reminded", "UnScheduled"],
                ),
                "active": _bool("Set false to save the template paused."),
                "schedule": _SCHEDULE,
                "transaction": {
                    "type": "object",
                    "description": "Fields for txn_type, as accepted by its create capability.",
                    "properties": txn_props,
                },
                "idempotency_key": _idempotency(),
            },
            ["txn_type", "name", "transaction"],
            **write,
        ),
        _cap(
            "quickbooks.delete_recurring_transaction",
            "Permanently delete a recurring transaction template",
            {
                "recurring_transaction_id": _entity_id_prop(
                    next(
                        e for e in adapter.ENTITIES if e.key == "recurring_transaction"
                    )
                ),
                "txn_type": _str(
                    "Transaction kind of the template, from get_recurring_transaction.",
                    enum=txn_types,
                ),
                "sync_token": _str("Current SyncToken from get_recurring_transaction."),
                "idempotency_key": _idempotency(),
            },
            ["recurring_transaction_id", "txn_type", "sync_token"],
            **write,
        ),
    ]


def _pay_cap(cap_id: str, description: str, props: dict, required: list, **extra):
    return {
        "capability_id": cap_id,
        "provider": "quickbooks",
        "description": description,
        **extra,
        "parameter_schema": {
            "type": "object",
            "properties": {**props, "environment": _env()},
            "required": required,
        },
        "required_scopes": [SCOPE_PAYMENT],
        "scope_options": _SCOPE_OPTIONS,
    }


def _pay_idempotency() -> dict:
    return {
        "type": "string",
        "description": "Sent as Request-Id; reuse it to retry safely. UUID4 when omitted.",
        "maxLength": 50,
        "pattern": adapter.IDEMPOTENCY_KEY_PATTERN,
    }


_PAY_CONTEXT = {
    "is_ecommerce": _bool("Mark the payment as taken online."),
    "is_mobile": _bool("Mark the payment as taken on a mobile device."),
    "recurring": _bool("Mark the payment as part of a recurring series."),
    "tax": _num("Tax amount included, for level 2 card data."),
}

_CHARGE_ID = _str("Charge ID from create_charge or get_charge.")
_ECHECK_ID = _str("eCheck ID from create_echeck or get_echeck.")
_REFUND_ID = _str("Refund ID from the refund response.")
_WALLET_CUSTOMER = _str("Wallet owner ID, usually the customer ID from list_customers.")


def _payments_capabilities() -> list:
    write = {"destructive": True}
    money = {
        "amount": _num("Amount in the currency's major unit, such as 10.55."),
        "description": _str("Description stored with the transaction."),
    }
    caps = [
        _pay_cap(
            "quickbooks.create_charge",
            "Charge a card token or saved card through QuickBooks Payments",
            {
                **money,
                "currency": _str("ISO 4217 currency code; defaults to USD."),
                "token": _str("Single-use card token from Intuit's tokens endpoint."),
                "card_id": _str("Saved card ID from list_customer_cards."),
                "capture": _bool("Set false to authorize only and capture later."),
                **_PAY_CONTEXT,
                "idempotency_key": _pay_idempotency(),
            },
            ["amount", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.get_charge",
            "Get a card charge and its status",
            {"charge_id": _CHARGE_ID},
            ["charge_id"],
        ),
        _pay_cap(
            "quickbooks.capture_charge",
            "Capture an authorized card charge",
            {
                "charge_id": _CHARGE_ID,
                **money,
                **_PAY_CONTEXT,
                "idempotency_key": _pay_idempotency(),
            },
            ["charge_id", "amount", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.refund_charge",
            "Refund all or part of a captured card charge",
            {
                "charge_id": _CHARGE_ID,
                **money,
                **_PAY_CONTEXT,
                "idempotency_key": _pay_idempotency(),
            },
            ["charge_id", "amount", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.get_charge_refund",
            "Get a refund issued against a card charge",
            {"charge_id": _CHARGE_ID, "refund_id": _REFUND_ID},
            ["charge_id", "refund_id"],
        ),
        _pay_cap(
            "quickbooks.void_charge",
            "Void a card charge before it settles, by its original Request-Id",
            {
                "charge_request_id": _str(
                    "The idempotency_key used when the charge was created."
                ),
                "idempotency_key": _pay_idempotency(),
            },
            ["charge_request_id", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.create_echeck",
            "Debit a bank account token or saved bank account by eCheck",
            {
                **money,
                "token": _str(
                    "Single-use bank account token from Intuit's tokens endpoint."
                ),
                "bank_account_id": _str(
                    "Saved bank account ID from list_customer_bank_accounts."
                ),
                "payment_mode": _str(
                    "WEB for consumer accounts, CCD for business accounts; defaults to WEB.",
                    enum=["WEB", "CCD"],
                ),
                "check_number": _str("Check number to record with the debit."),
                "idempotency_key": _pay_idempotency(),
            },
            ["amount", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.get_echeck",
            "Get an eCheck debit and its status",
            {"echeck_id": _ECHECK_ID},
            ["echeck_id"],
        ),
        _pay_cap(
            "quickbooks.refund_echeck",
            "Refund or void an eCheck debit",
            {
                "echeck_id": _ECHECK_ID,
                **money,
                "idempotency_key": _pay_idempotency(),
            },
            ["echeck_id", "amount", "idempotency_key"],
            **write,
        ),
        _pay_cap(
            "quickbooks.get_echeck_refund",
            "Get a refund issued against an eCheck debit",
            {"echeck_id": _ECHECK_ID, "refund_id": _REFUND_ID},
            ["echeck_id", "refund_id"],
        ),
    ]
    labels = {"card": "card", "bank_account": "bank account"}
    for kind, wallet in adapter.WALLETS.items():
        label = labels[kind]
        list_id = adapter._wallet_capability_id("list", kind)
        item_id = _str(f"Saved {label} ID from {list_id.split('.', 1)[1]}.")
        caps += [
            _pay_cap(
                list_id,
                f"List a customer's saved {label}s",
                {
                    "customer_id": _WALLET_CUSTOMER,
                    "count": _int(
                        "Maximum number to return, 1 to 100.", minimum=1, maximum=100
                    ),
                },
                ["customer_id"],
            ),
            _pay_cap(
                adapter._wallet_capability_id("get", kind),
                f"Get one of a customer's saved {label}s",
                {"customer_id": _WALLET_CUSTOMER, wallet.id_param: item_id},
                ["customer_id", wallet.id_param],
            ),
            _pay_cap(
                adapter._wallet_capability_id("create", kind),
                f"Save a {label} token to a customer's wallet",
                {
                    "customer_id": _WALLET_CUSTOMER,
                    "token": _str(
                        f"Single-use {label} token from Intuit's tokens endpoint."
                    ),
                    "idempotency_key": _pay_idempotency(),
                },
                ["customer_id", "token"],
                **write,
            ),
            _pay_cap(
                adapter._wallet_capability_id("delete", kind),
                f"Remove a saved {label} from a customer's wallet",
                {
                    "customer_id": _WALLET_CUSTOMER,
                    wallet.id_param: item_id,
                    "idempotency_key": _pay_idempotency(),
                },
                ["customer_id", wallet.id_param],
                **write,
            ),
        ]
    return caps


CAPABILITIES += [cap for ent in adapter.ENTITIES for cap in _entity_capabilities(ent)]
CAPABILITIES += _report_capabilities()
CAPABILITIES += _settings_capabilities()
CAPABILITIES.append(_user_info_capability())
CAPABILITIES.append(_entitlements_capability())
CAPABILITIES += _recurring_capabilities()
CAPABILITIES += _payments_capabilities()

_SCOPE_OPTIONS[0]["capabilities"] = [
    c["capability_id"] for c in CAPABILITIES if SCOPE_ACCOUNTING in c["required_scopes"]
]
_SCOPE_OPTIONS.append(
    {
        "scope": SCOPE_OPENID,
        "label": "Read the signed-in Intuit user's identity",
        "capabilities": ["quickbooks.get_user_info"],
        "default": False,
    }
)
_SCOPE_OPTIONS.append(
    {
        "scope": SCOPE_EMAIL,
        "label": "Read the signed-in Intuit user's email address",
        "capabilities": ["quickbooks.get_user_info"],
        "default": False,
    }
)
_SCOPE_OPTIONS.append(
    {
        "scope": SCOPE_PROFILE,
        "label": "Read the signed-in Intuit user's name",
        "capabilities": ["quickbooks.get_user_info"],
        "default": False,
    }
)
_SCOPE_OPTIONS.append(
    {
        "scope": SCOPE_PAYMENT,
        "label": "Take card and eCheck payments with QuickBooks Payments",
        "capabilities": [
            c["capability_id"]
            for c in CAPABILITIES
            if SCOPE_PAYMENT in c["required_scopes"]
        ],
        "default": False,
    }
)
