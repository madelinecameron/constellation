"""Xero capability declarations."""

# Real Xero OAuth scopes. Each value here is sent verbatim to Xero's
# /identity/connect/authorize endpoint, so they must match scopes enabled
# on the app in the Xero developer portal. Using the granular set
# (accounting.invoices, accounting.banktransactions, …) rather than the
# broader accounting.transactions umbrella, which isn't enabled on this
# app key.
SCOPE_OFFLINE = "offline_access"
SCOPE_CONTACTS_READ = "accounting.contacts.read"
SCOPE_CONTACTS_WRITE = "accounting.contacts"
SCOPE_INVOICES_READ = "accounting.invoices.read"
SCOPE_INVOICES_WRITE = "accounting.invoices"
SCOPE_SETTINGS_READ = "accounting.settings.read"
SCOPE_BANK_TXN_READ = "accounting.banktransactions.read"
SCOPE_BANK_TXN_WRITE = "accounting.banktransactions"
SCOPE_SETTINGS_WRITE = "accounting.settings"
SCOPE_PAYMENTS_READ = "accounting.payments.read"
SCOPE_PAYMENTS_WRITE = "accounting.payments"
SCOPE_MANUAL_JOURNALS_READ = "accounting.manualjournals.read"
SCOPE_MANUAL_JOURNALS_WRITE = "accounting.manualjournals"
SCOPE_BUDGETS_READ = "accounting.budgets.read"
SCOPE_ATTACHMENTS_READ = "accounting.attachments.read"
SCOPE_REPORT_AGED = "accounting.reports.aged.read"
SCOPE_REPORT_BALANCE_SHEET = "accounting.reports.balancesheet.read"
SCOPE_REPORT_BANK_SUMMARY = "accounting.reports.banksummary.read"
SCOPE_REPORT_EXECUTIVE_SUMMARY = "accounting.reports.executivesummary.read"
SCOPE_REPORT_PROFIT_AND_LOSS = "accounting.reports.profitandloss.read"
SCOPE_REPORT_TRIAL_BALANCE = "accounting.reports.trialbalance.read"
SCOPE_REPORT_TAX = "accounting.reports.taxreports.read"
SCOPE_REPORT_1099 = "accounting.reports.tenninetynine.read"
SCOPE_ASSETS_READ = "assets.read"
SCOPE_ASSETS_WRITE = "assets"
SCOPE_PROJECTS_READ = "projects.read"
SCOPE_PROJECTS_WRITE = "projects"
SCOPE_FILES_READ = "files.read"
SCOPE_FILES_WRITE = "files"
SCOPE_PAYROLL_EMPLOYEES_READ = "payroll.employees.read"
SCOPE_PAYROLL_EMPLOYEES_WRITE = "payroll.employees"
SCOPE_PAYROLL_PAYRUNS_READ = "payroll.payruns.read"
SCOPE_PAYROLL_PAYRUNS_WRITE = "payroll.payruns"
SCOPE_PAYROLL_PAYSLIP_READ = "payroll.payslip.read"
SCOPE_PAYROLL_PAYSLIP_WRITE = "payroll.payslip"
SCOPE_PAYROLL_SETTINGS_READ = "payroll.settings.read"
SCOPE_PAYROLL_SETTINGS_WRITE = "payroll.settings"
SCOPE_PAYROLL_TIMESHEETS_READ = "payroll.timesheets.read"
SCOPE_PAYROLL_TIMESHEETS_WRITE = "payroll.timesheets"

# Per-capability scope sets. offline_access is always included so the
# backend can refresh access tokens.
_TENANTS = [SCOPE_OFFLINE]
_CONTACTS_READ = [SCOPE_OFFLINE, SCOPE_CONTACTS_READ]
_CONTACTS_WRITE = [SCOPE_OFFLINE, SCOPE_CONTACTS_WRITE]
_INVOICES_READ = [SCOPE_OFFLINE, SCOPE_INVOICES_READ]
_INVOICES_WRITE = [SCOPE_OFFLINE, SCOPE_INVOICES_WRITE]
_SETTINGS_READ = [SCOPE_OFFLINE, SCOPE_SETTINGS_READ]
_BANK_TXN_READ = [SCOPE_OFFLINE, SCOPE_BANK_TXN_READ]


def _search_props(search: str) -> dict:
    return {
        "page_size": {
            "type": "integer",
            "minimum": 1,
            "maximum": 1000,
            "description": "Records per page, up to 1000. Xero defaults to 100.",
        },
        "search_term": {"type": "string", "description": search},
        "summary_only": {
            "type": "boolean",
            "description": "Return lighter records without computed fields.",
        },
    }


# Each entry's "scope" is what the backend sends as the OAuth `scope=`
# query param — it must be a real Xero scope string, not a friendly label.
# The capability lists are filled from each capability's required_scopes
# at the bottom of this module. Scopes added after the first release default
# to off so existing consent screens keep asking for the same set.
_SCOPE_OPTIONS = [
    {
        "scope": scope,
        "label": label,
        "capabilities": [],
        "default": default,
    }
    for scope, label, default in (
        (SCOPE_OFFLINE, "Stay connected (refresh tokens)", True),
        (SCOPE_CONTACTS_READ, "Read your Xero contacts", True),
        (SCOPE_CONTACTS_WRITE, "Create and edit Xero contacts", False),
        (SCOPE_INVOICES_READ, "Read your Xero invoices", True),
        (SCOPE_INVOICES_WRITE, "Create and edit Xero invoices", False),
        (
            SCOPE_SETTINGS_READ,
            "Read Xero settings: accounts, organisation, users, items, tax rates, tracking",
            True,
        ),
        (SCOPE_BANK_TXN_READ, "Read Xero bank transactions", True),
        (SCOPE_BANK_TXN_WRITE, "Create Xero bank transactions and transfers", False),
        (
            SCOPE_SETTINGS_WRITE,
            "Edit Xero accounts, items, tax rates and tracking",
            False,
        ),
        (
            SCOPE_PAYMENTS_READ,
            "Read Xero payments, overpayments and prepayments",
            False,
        ),
        (SCOPE_PAYMENTS_WRITE, "Record and remove Xero payments", False),
        (SCOPE_MANUAL_JOURNALS_READ, "Read Xero manual journals", False),
        (SCOPE_MANUAL_JOURNALS_WRITE, "Create and edit Xero manual journals", False),
        (SCOPE_BUDGETS_READ, "Read Xero budgets", False),
        (SCOPE_ATTACHMENTS_READ, "Read Xero attachment details", False),
        (SCOPE_REPORT_AGED, "Read Xero aged payables and receivables", False),
        (SCOPE_REPORT_BALANCE_SHEET, "Read the Xero balance sheet", False),
        (SCOPE_REPORT_BANK_SUMMARY, "Read the Xero bank summary", False),
        (SCOPE_REPORT_EXECUTIVE_SUMMARY, "Read the Xero executive summary", False),
        (SCOPE_REPORT_PROFIT_AND_LOSS, "Read the Xero profit and loss report", False),
        (SCOPE_REPORT_TRIAL_BALANCE, "Read the Xero trial balance", False),
        (SCOPE_REPORT_TAX, "Read published Xero GST and BAS reports", False),
        (SCOPE_REPORT_1099, "Read the Xero 1099 report", False),
        (SCOPE_ASSETS_READ, "Read Xero fixed assets", False),
        (SCOPE_ASSETS_WRITE, "Create Xero fixed assets and asset types", False),
        (SCOPE_PROJECTS_READ, "Read Xero projects, tasks and time", False),
        (SCOPE_PROJECTS_WRITE, "Create and edit Xero projects, tasks and time", False),
        (SCOPE_FILES_READ, "Read Xero files, folders and file links", False),
        (SCOPE_FILES_WRITE, "Organise, link and delete Xero files", False),
        (SCOPE_PAYROLL_EMPLOYEES_READ, "Read Xero payroll employees and leave", False),
        (
            SCOPE_PAYROLL_EMPLOYEES_WRITE,
            "Add and edit Xero payroll employees and leave",
            False,
        ),
        (SCOPE_PAYROLL_PAYRUNS_READ, "Read Xero pay runs", False),
        (SCOPE_PAYROLL_PAYRUNS_WRITE, "Create and post Xero pay runs", False),
        (SCOPE_PAYROLL_PAYSLIP_READ, "Read Xero payslips", False),
        (SCOPE_PAYROLL_PAYSLIP_WRITE, "Edit Xero payslip lines", False),
        (
            SCOPE_PAYROLL_SETTINGS_READ,
            "Read Xero payroll settings and pay items",
            False,
        ),
        (
            SCOPE_PAYROLL_SETTINGS_WRITE,
            "Create Xero payroll calendars, pay items and funds",
            False,
        ),
        (SCOPE_PAYROLL_TIMESHEETS_READ, "Read Xero payroll timesheets", False),
        (
            SCOPE_PAYROLL_TIMESHEETS_WRITE,
            "Create, approve and delete Xero payroll timesheets",
            False,
        ),
    )
]


CAPABILITIES = [
    {
        "capability_id": "xero.list_tenants",
        "provider": "xero",
        "description": "List the tenants (orgs) the access token can act on",
        "parameter_schema": {"type": "object"},
        "required_scopes": _TENANTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.list_contacts",
        "provider": "xero",
        "description": "List contacts in a tenant",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "where": {"type": "string"},
                "order": {"type": "string"},
                "include_archived": {"type": "boolean"},
                "if_modified_since": {"type": "string"},
                **_search_props(
                    "Text to match in name, first or last name, number or email."
                ),
            },
        },
        "required_scopes": _CONTACTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.get_contact",
        "provider": "xero",
        "description": "Fetch a contact by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "string", "x-enum-from": "xero.list_contacts"},
                "tenant_id": {"type": "string"},
            },
            "required": ["contact_id"],
        },
        "required_scopes": _CONTACTS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.create_contact",
        "provider": "xero",
        "description": "Create a contact",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "email": {"type": "string"},
                "first_name": {"type": "string"},
                "last_name": {"type": "string"},
                "contact_status": {"type": "string", "enum": ["ACTIVE", "ARCHIVED"]},
                "tenant_id": {"type": "string"},
            },
            "required": ["name"],
        },
        "required_scopes": _CONTACTS_WRITE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.list_invoices",
        "provider": "xero",
        "description": "List invoices in a tenant",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "where": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["DRAFT", "SUBMITTED", "AUTHORISED", "PAID", "VOIDED"],
                },
                "order": {"type": "string"},
                **_search_props("Text to match in the invoice number or reference."),
            },
        },
        "required_scopes": _INVOICES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.get_invoice",
        "provider": "xero",
        "description": "Fetch an invoice by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {"type": "string", "x-enum-from": "xero.list_invoices"},
                "tenant_id": {"type": "string"},
            },
            "required": ["invoice_id"],
        },
        "required_scopes": _INVOICES_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.create_invoice",
        "provider": "xero",
        "description": "Create an invoice",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "string", "x-enum-from": "xero.list_contacts"},
                "type": {
                    "type": "string",
                    "enum": ["ACCREC", "ACCPAY"],
                    "default": "ACCREC",
                },
                "line_items": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "description": {"type": "string"},
                            "quantity": {"type": "number"},
                            "unit_amount": {"type": "number"},
                            "account_code": {"type": "string"},
                            "tax_type": {"type": "string"},
                            "item_code": {"type": "string"},
                        },
                        "required": ["unit_amount"],
                    },
                },
                "date": {"type": "string"},
                "due_date": {"type": "string"},
                "reference": {"type": "string"},
                "status": {"type": "string"},
                "tenant_id": {"type": "string"},
            },
            "required": ["contact_id", "line_items"],
        },
        "required_scopes": _INVOICES_WRITE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.list_accounts",
        "provider": "xero",
        "description": "List the chart of accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {"type": "string"},
                "where": {"type": "string"},
            },
        },
        "required_scopes": _SETTINGS_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "xero.list_bank_transactions",
        "provider": "xero",
        "description": "List bank transactions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tenant_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "where": {"type": "string"},
            },
        },
        "required_scopes": _BANK_TXN_READ,
        "scope_options": _SCOPE_OPTIONS,
    },
]


def _scopes(*scopes: str) -> list:
    return [SCOPE_OFFLINE, *scopes]


def _cap(
    capability_id: str,
    description: str,
    scopes: list,
    properties: dict | None = None,
    required: list | None = None,
    *,
    destructive: bool = False,
    tenant: bool = True,
) -> dict:
    props = dict(properties or {})
    if tenant:
        props["tenant_id"] = _TENANT_ID
    schema: dict = {"type": "object", "properties": props}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "xero",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": scopes,
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _num(description: str, **extra) -> dict:
    return {"type": "number", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _ref(description: str, source: str) -> dict:
    return _str(description, **{"x-enum-from": source})


def _date(description: str) -> dict:
    return _str(description, format="date")


_TENANT_ID = _str("Xero organisation to act on; the tenant_id from xero.list_tenants.")
_PAGE = _int("Page number, starting at 1.", minimum=1, default=1)
_PAGE_SIZE = _int(
    "Records per page, up to 1000. Xero defaults to 100.", minimum=1, maximum=1000
)
_WHERE = _str('Xero where filter, for example Status=="AUTHORISED".')
_ORDER = _str("Sort order, for example Date DESC.")
_MODIFIED_SINCE = _str("Only return records changed after this UTC timestamp.")
_IDEMPOTENCY_OPTIONAL = _str(
    "Optional dedup token you choose so a retry is not applied twice. Max 128 chars.",
    maxLength=128,
)
_IDEMPOTENCY_REQUIRED = _str(
    "Dedup token you choose so a retry is not applied twice. Max 128 chars.",
    maxLength=128,
)
_LIST_PAGED = {
    "page": _PAGE,
    "page_size": _PAGE_SIZE,
    "where": _WHERE,
    "order": _ORDER,
    "if_modified_since": _MODIFIED_SINCE,
}
_LIST_FILTERED = {
    "where": _WHERE,
    "order": _ORDER,
    "if_modified_since": _MODIFIED_SINCE,
}
_LIST_BASIC = {"where": _WHERE, "order": _ORDER}

_CONTACT_REF = _ref(
    "Contact the record is for; from xero.list_contacts.", "xero.list_contacts"
)
_INVOICE_REF = _ref(
    "Invoice to apply this to; from xero.list_invoices.", "xero.list_invoices"
)
_BANK_ACCOUNT_REF = _ref(
    "Bank account in the chart of accounts; from xero.list_accounts.",
    "xero.list_accounts",
)
_TRACKING = {
    "type": "array",
    "description": "Tracking category options to tag this line with.",
    "items": {
        "type": "object",
        "properties": {
            "name": _str("Tracking category name, from xero.list_tracking_categories."),
            "option": _str("Option name within that tracking category."),
        },
        "required": ["name", "option"],
    },
}
_LINE_ITEMS = {
    "type": "array",
    "minItems": 1,
    "description": "Lines on the document. Each needs a unit amount or a line amount.",
    "items": {
        "type": "object",
        "properties": {
            "description": _str("Text shown on the line."),
            "quantity": _num("Quantity. Xero defaults to 1."),
            "unit_amount": _num("Price per unit."),
            "line_amount": _num("Total for the line, used instead of unit amount."),
            "account_code": _str("Account code, from xero.list_accounts."),
            "item_code": _str("Item code, from xero.list_items."),
            "tax_type": _str("Tax type, from xero.list_tax_rates."),
            "discount_rate": _num("Discount percentage for the line."),
            "tracking": _TRACKING,
        },
    },
}
_LINE_AMOUNT_TYPES = _str(
    "Whether line amounts include tax.", enum=["Exclusive", "Inclusive", "NoTax"]
)
_CURRENCY_CODE = _str("ISO currency code, from xero.list_currencies.")
_BRANDING_THEME = _ref(
    "Branding theme for the PDF; from xero.list_branding_themes.",
    "xero.list_branding_themes",
)
_REFERENCE = _str("Reference text shown on the document.")
_DOC_DATE = _date("Document date, YYYY-MM-DD.")


def _doc_props(*, statuses: list, **extra) -> dict:
    return {
        "contact_id": _CONTACT_REF,
        "line_items": _LINE_ITEMS,
        "date": _DOC_DATE,
        "reference": _REFERENCE,
        "status": _str("Document status.", enum=statuses),
        "currency_code": _CURRENCY_CODE,
        "line_amount_types": _LINE_AMOUNT_TYPES,
        "branding_theme_id": _BRANDING_THEME,
        **extra,
        "idempotency_key": _IDEMPOTENCY_OPTIONAL,
    }


def _article(label: str) -> str:
    return "an" if label[0] in "aeiou" else "a"


def _crud(
    noun: str,
    label: str,
    read: list,
    write: list | None,
    *,
    list_props: dict,
    write_props: dict | None = None,
    create_required: list | None = None,
    update: bool = True,
    create: bool = True,
    money: bool = False,
    get_props: dict | None = None,
    listed: bool = True,
) -> list:
    plural = f"{noun}s"
    id_param = f"{noun}_id"
    list_cap = f"xero.list_{plural}"
    caps = []
    if listed:
        caps.append(_cap(list_cap, f"List {label}s", read, list_props))
    id_prop = _ref(f"The {label}; from {list_cap}.", list_cap)
    caps.append(
        _cap(
            f"xero.get_{noun}",
            f"Fetch {_article(label)} {label} by ID",
            read,
            {id_param: id_prop, **(get_props or {})},
            [id_param],
        )
    )
    if write is None:
        return caps
    props = dict(write_props or {})
    if create:
        create_props = dict(props)
        required = list(create_required or [])
        if money:
            create_props["idempotency_key"] = _IDEMPOTENCY_REQUIRED
            required.append("idempotency_key")
        caps.append(
            _cap(
                f"xero.create_{noun}",
                f"Create {_article(label)} {label}",
                write,
                create_props,
                required,
                destructive=True,
            )
        )
    if update:
        caps.append(
            _cap(
                f"xero.update_{noun}",
                f"Update {_article(label)} {label}",
                write,
                {id_param: id_prop, **props},
                [id_param],
                destructive=True,
            )
        )
    return caps


_SETTINGS_R = _scopes(SCOPE_SETTINGS_READ)
_SETTINGS_W = _scopes(SCOPE_SETTINGS_WRITE)
_CONTACTS_R = _scopes(SCOPE_CONTACTS_READ)
_CONTACTS_W = _scopes(SCOPE_CONTACTS_WRITE)
_INVOICES_R = _scopes(SCOPE_INVOICES_READ)
_INVOICES_W = _scopes(SCOPE_INVOICES_WRITE)
_PAYMENTS_R = _scopes(SCOPE_PAYMENTS_READ)
_PAYMENTS_W = _scopes(SCOPE_PAYMENTS_WRITE)
_BANK_R = _scopes(SCOPE_BANK_TXN_READ)
_BANK_W = _scopes(SCOPE_BANK_TXN_WRITE)
_MJ_R = _scopes(SCOPE_MANUAL_JOURNALS_READ)
_MJ_W = _scopes(SCOPE_MANUAL_JOURNALS_WRITE)

_ACCOUNT_REF = _ref("The account; from xero.list_accounts.", "xero.list_accounts")
_ACCOUNT_PROPS = {
    "code": _str("Account code, up to 10 characters. Not needed for bank accounts."),
    "name": _str("Account name, up to 150 characters."),
    "type": _str(
        "Account type, for example REVENUE, EXPENSE or BANK.",
        enum=[
            "BANK",
            "CURRENT",
            "CURRLIAB",
            "DEPRECIATN",
            "DIRECTCOSTS",
            "EQUITY",
            "EXPENSE",
            "FIXED",
            "INVENTORY",
            "LIABILITY",
            "NONCURRENT",
            "OTHERINCOME",
            "OVERHEADS",
            "PREPAYMENT",
            "REVENUE",
            "SALES",
            "TERMLIAB",
        ],
    ),
    "description": _str("Description shown in the chart of accounts."),
    "tax_type": _str("Default tax type, from xero.list_tax_rates."),
    "bank_account_number": _str("Bank account number. Required for BANK accounts."),
    "bank_account_type": _str(
        "Kind of bank account.", enum=["BANK", "CREDITCARD", "PAYPAL"]
    ),
    "currency_code": _CURRENCY_CODE,
    "enable_payments_to_account": _bool("Allow payments to be made to this account."),
    "show_in_expense_claims": _bool("Show this account in expense claims."),
    "add_to_watchlist": _bool("Add the account to the dashboard watchlist."),
    "reporting_code": _str("Reporting code, for orgs that use them."),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_ITEM_PROPS = {
    "code": _str("Item code, up to 30 characters. Xero needs it on updates too."),
    "name": _str("Item name, up to 50 characters."),
    "description": _str("Sales description."),
    "purchase_description": _str("Description used on bills and purchase orders."),
    "is_sold": _bool("Whether the item can be sold."),
    "is_purchased": _bool("Whether the item can be bought."),
    "inventory_asset_account_code": _str(
        "Inventory asset account code for tracked items."
    ),
    "sales_unit_price": _num("Default sale price."),
    "sales_account_code": _str("Default sales account code, from xero.list_accounts."),
    "sales_tax_type": _str("Default sales tax type, from xero.list_tax_rates."),
    "purchase_unit_price": _num("Default purchase price."),
    "purchase_account_code": _str("Default purchase account code."),
    "purchase_cogs_account_code": _str("Cost of goods sold account for tracked items."),
    "purchase_tax_type": _str("Default purchase tax type, from xero.list_tax_rates."),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_TAX_RATE_PROPS = {
    "name": _str("Tax rate name."),
    "report_tax_type": _str("Report tax type, needed for AU, NZ and UK orgs."),
    "status": _str("Tax rate status.", enum=["ACTIVE", "DELETED", "ARCHIVED"]),
    "tax_components": {
        "type": "array",
        "minItems": 1,
        "description": "Components that make up the rate.",
        "items": {
            "type": "object",
            "properties": {
                "name": _str("Component name."),
                "rate": _num("Rate as a percentage, for example 15."),
                "is_compound": _bool("Whether this component is compounded."),
                "is_non_recoverable": _bool("Whether the tax is non-recoverable."),
            },
            "required": ["name", "rate"],
        },
    },
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_TRACKING_CATEGORY_REF = _ref(
    "The tracking category; from xero.list_tracking_categories.",
    "xero.list_tracking_categories",
)
_NAME_STATUS = {
    "name": _str("Display name."),
    "status": _str(
        "ARCHIVED hides it from new transactions; ACTIVE restores it.",
        enum=["ACTIVE", "ARCHIVED"],
    ),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_CONTACT_GROUP_PROPS = {
    "name": _str("Display name."),
    "status": _str(
        "DELETED removes the group; only ACTIVE groups are listed.",
        enum=["ACTIVE", "DELETED"],
    ),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_CONTACT_GROUP_REF = _ref(
    "The contact group; from xero.list_contact_groups.", "xero.list_contact_groups"
)
_CREDIT_NOTE_REF = _ref(
    "The credit note; from xero.list_credit_notes.", "xero.list_credit_notes"
)
_OVERPAYMENT_REF = _ref(
    "The overpayment; from xero.list_overpayments.", "xero.list_overpayments"
)
_PREPAYMENT_REF = _ref(
    "The prepayment; from xero.list_prepayments.", "xero.list_prepayments"
)
_ALLOCATION_ID = _str("Allocation to remove; from the allocations on the record.")


def _allocation_caps(noun: str, label: str, ref: dict) -> list:
    write = _PAYMENTS_W if noun != "credit_note" else _INVOICES_W
    return [
        _cap(
            f"xero.allocate_{noun}",
            f"Allocate {label} to an outstanding invoice",
            write,
            {
                f"{noun}_id": ref,
                "invoice_id": _INVOICE_REF,
                "amount": _num("Amount to allocate.", exclusiveMinimum=0),
                "date": _date("Allocation date, YYYY-MM-DD."),
                "idempotency_key": _IDEMPOTENCY_REQUIRED,
            },
            [f"{noun}_id", "invoice_id", "amount", "date", "idempotency_key"],
            destructive=True,
        ),
        _cap(
            f"xero.delete_{noun}_allocation",
            f"Remove an allocation from {label}",
            write,
            {f"{noun}_id": ref, "allocation_id": _ALLOCATION_ID},
            [f"{noun}_id", "allocation_id"],
            destructive=True,
        ),
    ]


_AGED_PROPS = {
    "contact_id": _ref(
        "Contact to report on; from xero.list_contacts.", "xero.list_contacts"
    ),
    "date": _date("Report as at this date, YYYY-MM-DD."),
    "from_date": _date("Show invoices from this date, YYYY-MM-DD."),
    "to_date": _date("Show invoices up to this date, YYYY-MM-DD."),
}
_PERIODS = _int("Number of comparison periods, 1 to 11.", minimum=1, maximum=11)
_TIMEFRAME = _str(
    "Length of each comparison period.", enum=["MONTH", "QUARTER", "YEAR"]
)
_STANDARD_LAYOUT = _bool("Ignore custom report layouts and use the standard one.")
_PAYMENTS_ONLY = _bool("Only include cash transactions.")
_TRACKING_OPTION_ID = _str("Tracking option ID, from xero.list_tracking_categories.")

_EXTENDED = [
    _cap(
        "xero.disconnect_tenant",
        "Disconnect a Xero organisation from this app",
        _TENANTS,
        {
            "connection_id": _ref(
                "Connection to remove; the id from xero.list_tenants.",
                "xero.list_tenants",
            )
        },
        ["connection_id"],
        destructive=True,
        tenant=False,
    ),
    # -- Organisation and settings -------------------------------------------
    _cap("xero.list_organisations", "Fetch the organisation details", _SETTINGS_R),
    _cap(
        "xero.list_organisation_actions",
        "List which API actions the organisation allows",
        _SETTINGS_R,
    ),
    _cap(
        "xero.get_organisation_cis_settings",
        "Fetch UK Construction Industry Scheme settings for the organisation",
        _SETTINGS_R,
        {
            "organisation_id": _ref(
                "The organisation; from xero.list_organisations.",
                "xero.list_organisations",
            )
        },
        ["organisation_id"],
    ),
    _cap(
        "xero.get_invoice_reminder_settings",
        "Fetch whether invoice reminders are on",
        _SETTINGS_R,
    ),
    _cap(
        "xero.get_account",
        "Fetch an account by ID",
        _SETTINGS_R,
        {"account_id": _ACCOUNT_REF},
        ["account_id"],
    ),
    _cap(
        "xero.create_account",
        "Add an account to the chart of accounts",
        _SETTINGS_W,
        _ACCOUNT_PROPS,
        ["name", "type"],
        destructive=True,
    ),
    _cap(
        "xero.update_account",
        "Update or archive an account",
        _SETTINGS_W,
        {
            "account_id": _ACCOUNT_REF,
            **_ACCOUNT_PROPS,
            "status": _str("Set to ARCHIVED to archive.", enum=["ACTIVE", "ARCHIVED"]),
        },
        ["account_id"],
        destructive=True,
    ),
    _cap(
        "xero.delete_account",
        "Delete an unused account",
        _SETTINGS_W,
        {"account_id": _ACCOUNT_REF},
        ["account_id"],
        destructive=True,
    ),
    _cap("xero.list_branding_themes", "List invoice branding themes", _SETTINGS_R),
    _cap(
        "xero.get_branding_theme",
        "Fetch a branding theme by ID",
        _SETTINGS_R,
        {"branding_theme_id": _BRANDING_THEME},
        ["branding_theme_id"],
    ),
    _cap(
        "xero.list_currencies",
        "List currencies enabled for the organisation",
        _SETTINGS_R,
        _LIST_BASIC,
    ),
    _cap(
        "xero.create_currency",
        "Enable a currency for the organisation",
        _SETTINGS_W,
        {
            "code": _str("ISO 4217 currency code, for example EUR."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["code"],
        destructive=True,
    ),
    *_crud(
        "item",
        "item",
        _SETTINGS_R,
        _SETTINGS_W,
        list_props=_LIST_FILTERED,
        write_props=_ITEM_PROPS,
        create_required=["code"],
    ),
    _cap(
        "xero.delete_item",
        "Delete an item",
        _SETTINGS_W,
        {"item_id": _ref("The item; from xero.list_items.", "xero.list_items")},
        ["item_id"],
        destructive=True,
    ),
    _cap("xero.list_tax_rates", "List tax rates", _SETTINGS_R, _LIST_BASIC),
    _cap(
        "xero.get_tax_rate",
        "Fetch a tax rate by tax type",
        _SETTINGS_R,
        {
            "tax_type": _ref(
                "The tax type; from xero.list_tax_rates.", "xero.list_tax_rates"
            )
        },
        ["tax_type"],
    ),
    _cap(
        "xero.create_tax_rate",
        "Create a tax rate",
        _SETTINGS_W,
        _TAX_RATE_PROPS,
        ["name", "tax_components"],
        destructive=True,
    ),
    _cap(
        "xero.update_tax_rate",
        "Update a tax rate",
        _SETTINGS_W,
        {
            "tax_type": _ref(
                "The tax type; from xero.list_tax_rates.", "xero.list_tax_rates"
            ),
            **_TAX_RATE_PROPS,
        },
        ["tax_type"],
        destructive=True,
    ),
    _cap(
        "xero.list_tracking_categories",
        "List tracking categories and their options",
        _SETTINGS_R,
        {
            **_LIST_BASIC,
            "include_archived": _bool("Include archived categories and options."),
        },
    ),
    _cap(
        "xero.get_tracking_category",
        "Fetch a tracking category by ID",
        _SETTINGS_R,
        {"tracking_category_id": _TRACKING_CATEGORY_REF},
        ["tracking_category_id"],
    ),
    _cap(
        "xero.create_tracking_category",
        "Create a tracking category",
        _SETTINGS_W,
        _NAME_STATUS,
        ["name"],
        destructive=True,
    ),
    _cap(
        "xero.update_tracking_category",
        "Rename or archive a tracking category",
        _SETTINGS_W,
        {"tracking_category_id": _TRACKING_CATEGORY_REF, **_NAME_STATUS},
        ["tracking_category_id"],
        destructive=True,
    ),
    _cap(
        "xero.delete_tracking_category",
        "Delete a tracking category",
        _SETTINGS_W,
        {"tracking_category_id": _TRACKING_CATEGORY_REF},
        ["tracking_category_id"],
        destructive=True,
    ),
    _cap(
        "xero.create_tracking_option",
        "Add an option to a tracking category",
        _SETTINGS_W,
        {"tracking_category_id": _TRACKING_CATEGORY_REF, **_NAME_STATUS},
        ["tracking_category_id", "name"],
        destructive=True,
    ),
    _cap(
        "xero.update_tracking_option",
        "Rename or archive a tracking option",
        _SETTINGS_W,
        {
            "tracking_category_id": _TRACKING_CATEGORY_REF,
            "tracking_option_id": _TRACKING_OPTION_ID,
            **_NAME_STATUS,
        },
        ["tracking_category_id", "tracking_option_id"],
        destructive=True,
    ),
    _cap(
        "xero.delete_tracking_option",
        "Delete a tracking option",
        _SETTINGS_W,
        {
            "tracking_category_id": _TRACKING_CATEGORY_REF,
            "tracking_option_id": _TRACKING_OPTION_ID,
        },
        ["tracking_category_id", "tracking_option_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_users", "List users in the organisation", _SETTINGS_R, _LIST_FILTERED
    ),
    _cap(
        "xero.get_user",
        "Fetch a user by ID",
        _SETTINGS_R,
        {"user_id": _ref("The user; from xero.list_users.", "xero.list_users")},
        ["user_id"],
    ),
    # -- Contacts ------------------------------------------------------------
    _cap(
        "xero.update_contact",
        "Update a contact",
        _CONTACTS_W,
        {
            "contact_id": _ref(
                "The contact; from xero.list_contacts.", "xero.list_contacts"
            ),
            "name": _str("Contact or company name."),
            "email": _str("Email address."),
            "first_name": _str("First name of the primary person."),
            "last_name": _str("Last name of the primary person."),
            "contact_status": _str(
                "Set to ARCHIVED to archive.", enum=["ACTIVE", "ARCHIVED"]
            ),
            "contact_number": _str("Your own reference number for the contact."),
            "account_number": _str("Account number shown on documents."),
            "tax_number": _str("Tax number, such as ABN, GST or VAT number."),
            "default_currency": _CURRENCY_CODE,
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["contact_id"],
        destructive=True,
    ),
    _cap(
        "xero.get_contact_cis_settings",
        "Fetch UK Construction Industry Scheme settings for a contact",
        _SETTINGS_R,
        {
            "contact_id": _ref(
                "The contact; from xero.list_contacts.", "xero.list_contacts"
            )
        },
        ["contact_id"],
    ),
    _cap("xero.list_contact_groups", "List contact groups", _CONTACTS_R, _LIST_BASIC),
    _cap(
        "xero.get_contact_group",
        "Fetch a contact group and its contacts",
        _CONTACTS_R,
        {"contact_group_id": _CONTACT_GROUP_REF},
        ["contact_group_id"],
    ),
    _cap(
        "xero.create_contact_group",
        "Create a contact group",
        _CONTACTS_W,
        _CONTACT_GROUP_PROPS,
        ["name"],
        destructive=True,
    ),
    _cap(
        "xero.update_contact_group",
        "Rename or delete a contact group",
        _CONTACTS_W,
        {"contact_group_id": _CONTACT_GROUP_REF, **_CONTACT_GROUP_PROPS},
        ["contact_group_id"],
        destructive=True,
    ),
    _cap(
        "xero.add_contacts_to_group",
        "Add contacts to a contact group",
        _CONTACTS_W,
        {
            "contact_group_id": _CONTACT_GROUP_REF,
            "contact_ids": {
                "type": "array",
                "minItems": 1,
                "description": "Contacts to add; IDs from xero.list_contacts.",
                "items": {"type": "string", "x-enum-from": "xero.list_contacts"},
            },
        },
        ["contact_group_id", "contact_ids"],
        destructive=True,
    ),
    _cap(
        "xero.remove_contact_from_group",
        "Remove one contact from a contact group",
        _CONTACTS_W,
        {
            "contact_group_id": _CONTACT_GROUP_REF,
            "contact_id": _ref(
                "Contact to remove; from xero.list_contacts.", "xero.list_contacts"
            ),
        },
        ["contact_group_id", "contact_id"],
        destructive=True,
    ),
    _cap(
        "xero.remove_all_contacts_from_group",
        "Remove every contact from a contact group",
        _CONTACTS_W,
        {"contact_group_id": _CONTACT_GROUP_REF},
        ["contact_group_id"],
        destructive=True,
    ),
    # -- Invoices and sales/purchase documents -------------------------------
    _cap(
        "xero.update_invoice",
        "Update, approve or void an invoice",
        _INVOICES_W,
        {
            "invoice_id": _ref(
                "The invoice; from xero.list_invoices.", "xero.list_invoices"
            ),
            **_doc_props(
                statuses=["DRAFT", "SUBMITTED", "AUTHORISED", "DELETED", "VOIDED"],
                due_date=_date("Due date, YYYY-MM-DD."),
                invoice_number=_str("Invoice number. Xero assigns one when omitted."),
                sent_to_contact=_bool("Mark the invoice as sent."),
                expected_payment_date=_date(
                    "Expected payment date for sales invoices."
                ),
                planned_payment_date=_date("Planned payment date for bills."),
            ),
        },
        ["invoice_id"],
        destructive=True,
    ),
    _cap(
        "xero.email_invoice",
        "Email an approved sales invoice to its contact",
        _INVOICES_W,
        {
            "invoice_id": _ref(
                "The invoice; from xero.list_invoices.", "xero.list_invoices"
            )
        },
        ["invoice_id"],
        destructive=True,
    ),
    _cap(
        "xero.get_online_invoice_url",
        "Fetch the public online link for a sales invoice",
        _INVOICES_R,
        {
            "invoice_id": _ref(
                "The invoice; from xero.list_invoices.", "xero.list_invoices"
            )
        },
        ["invoice_id"],
    ),
    *_crud(
        "credit_note",
        "credit note",
        _INVOICES_R,
        _INVOICES_W,
        list_props=_LIST_PAGED,
        write_props={
            "type": _str(
                "ACCRECCREDIT for customers, ACCPAYCREDIT for suppliers.",
                enum=["ACCRECCREDIT", "ACCPAYCREDIT"],
            ),
            **_doc_props(
                statuses=["DRAFT", "SUBMITTED", "AUTHORISED", "DELETED", "VOIDED"],
                credit_note_number=_str(
                    "Credit note number. Xero assigns one when omitted."
                ),
                sent_to_contact=_bool("Mark the credit note as sent."),
            ),
        },
        create_required=["type", "contact_id", "line_items"],
    ),
    *_allocation_caps("credit_note", "a credit note", _CREDIT_NOTE_REF),
    *_crud(
        "purchase_order",
        "purchase order",
        _INVOICES_R,
        _INVOICES_W,
        list_props={
            "page": _PAGE,
            "page_size": _PAGE_SIZE,
            "status": _str(
                "Only orders with this status.",
                enum=["DRAFT", "SUBMITTED", "AUTHORISED", "BILLED", "DELETED"],
            ),
            "date_from": _date("Only orders dated on or after this day, YYYY-MM-DD."),
            "date_to": _date("Only orders dated on or before this day, YYYY-MM-DD."),
            "order": _ORDER,
            "if_modified_since": _MODIFIED_SINCE,
        },
        write_props=_doc_props(
            statuses=["DRAFT", "SUBMITTED", "AUTHORISED", "BILLED", "DELETED"],
            purchase_order_number=_str("Order number. Xero assigns one when omitted."),
            delivery_date=_date("Delivery date, YYYY-MM-DD."),
            expected_arrival_date=_date("Expected arrival date, YYYY-MM-DD."),
            delivery_address=_str("Delivery address text."),
            attention_to=_str("Person to deliver to."),
            telephone=_str("Phone number for the delivery."),
            delivery_instructions=_str("Notes for the supplier about the delivery."),
            sent_to_contact=_bool("Mark the order as sent."),
        ),
        create_required=["contact_id", "line_items"],
    ),
    *_crud(
        "quote",
        "quote",
        _INVOICES_R,
        _INVOICES_W,
        list_props={
            "page": _PAGE,
            "contact_id": _ref(
                "Only quotes for this contact; from xero.list_contacts.",
                "xero.list_contacts",
            ),
            "status": _str(
                "Only quotes with this status.",
                enum=["DRAFT", "SENT", "DECLINED", "ACCEPTED", "INVOICED", "DELETED"],
            ),
            "quote_number": _str("Only the quote with this number."),
            "date_from": _date("Only quotes dated on or after this day, YYYY-MM-DD."),
            "date_to": _date("Only quotes dated on or before this day, YYYY-MM-DD."),
            "expiry_date_from": _date("Only quotes expiring on or after this day."),
            "expiry_date_to": _date("Only quotes expiring on or before this day."),
            "order": _ORDER,
            "if_modified_since": _MODIFIED_SINCE,
        },
        write_props=_doc_props(
            statuses=["DRAFT", "SENT", "DECLINED", "ACCEPTED", "INVOICED", "DELETED"],
            expiry_date=_date("Expiry date, YYYY-MM-DD."),
            quote_number=_str("Quote number. Xero assigns one when omitted."),
            title=_str("Quote title."),
            summary=_str("Summary shown under the title."),
            terms=_str("Terms shown on the quote."),
        ),
        create_required=["contact_id", "line_items", "date"],
    ),
    *_crud(
        "repeating_invoice",
        "repeating invoice",
        _INVOICES_R,
        _INVOICES_W,
        list_props=_LIST_BASIC,
        write_props={
            "type": _str(
                "ACCREC for sales, ACCPAY for bills.", enum=["ACCREC", "ACCPAY"]
            ),
            "contact_id": _CONTACT_REF,
            "line_items": _LINE_ITEMS,
            "schedule_period": _int("Repeat every this many units.", minimum=1),
            "schedule_unit": _str(
                "Unit for the repeat period.", enum=["WEEKLY", "MONTHLY"]
            ),
            "start_date": _date("Date of the first invoice, YYYY-MM-DD."),
            "end_date": _date(
                "Date of the last invoice, YYYY-MM-DD. Omit to repeat forever."
            ),
            "due_date": _int("Day count or day of month used by due_date_type."),
            "due_date_type": _str(
                "How the due date is worked out.",
                enum=[
                    "DAYSAFTERBILLDATE",
                    "DAYSAFTERBILLMONTH",
                    "DAYSAFTERINVOICEDATE",
                    "DAYSAFTERINVOICEMONTH",
                    "OFCURRENTMONTH",
                    "OFFOLLOWINGMONTH",
                ],
            ),
            "reference": _REFERENCE,
            "status": _str("Template status.", enum=["DRAFT", "AUTHORISED", "DELETED"]),
            "currency_code": _CURRENCY_CODE,
            "line_amount_types": _LINE_AMOUNT_TYPES,
            "branding_theme_id": _BRANDING_THEME,
            "approved_for_sending": _bool(
                "Email each invoice automatically when raised."
            ),
            "send_copy": _bool("Send a copy of each email to the sender."),
            "mark_as_sent": _bool("Mark each invoice as sent when raised."),
            "include_pdf": _bool("Attach a PDF to each email."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        create_required=[
            "type",
            "contact_id",
            "line_items",
            "schedule_period",
            "schedule_unit",
            "start_date",
        ],
    ),
    *_crud(
        "linked_transaction",
        "linked transaction",
        _INVOICES_R,
        _INVOICES_W,
        list_props={
            "page": _PAGE,
            "source_transaction_id": _str("Only links from this bill or purchase."),
            "target_transaction_id": _str("Only links to this sales invoice."),
            "contact_id": _ref(
                "Only links billed to this contact; from xero.list_contacts.",
                "xero.list_contacts",
            ),
            "status": _str(
                "Only links with this status.",
                enum=["APPROVED", "DRAFT", "ONDRAFT", "BILLED", "VOIDED"],
            ),
        },
        write_props={
            "source_transaction_id": _str(
                "Bill or spend money ID the cost comes from."
            ),
            "source_line_item_id": _str("Line item ID on the source transaction."),
            "contact_id": _ref(
                "Customer to bill the cost to; from xero.list_contacts.",
                "xero.list_contacts",
            ),
            "target_transaction_id": _str("Sales invoice ID to bill the cost on."),
            "target_line_item_id": _str("Line item ID on the target invoice."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        create_required=["source_transaction_id", "source_line_item_id"],
    ),
    _cap(
        "xero.delete_linked_transaction",
        "Delete a linked transaction",
        _INVOICES_W,
        {
            "linked_transaction_id": _ref(
                "The linked transaction; from xero.list_linked_transactions.",
                "xero.list_linked_transactions",
            )
        },
        ["linked_transaction_id"],
        destructive=True,
    ),
    # -- Payments --------------------------------------------------------------
    *_crud(
        "payment",
        "payment",
        _PAYMENTS_R,
        _PAYMENTS_W,
        list_props=_LIST_PAGED,
        write_props={
            "invoice_id": _INVOICE_REF,
            "credit_note_id": _ref(
                "Credit note being refunded; from xero.list_credit_notes.",
                "xero.list_credit_notes",
            ),
            "prepayment_id": _ref(
                "Prepayment being refunded; from xero.list_prepayments.",
                "xero.list_prepayments",
            ),
            "overpayment_id": _ref(
                "Overpayment being refunded; from xero.list_overpayments.",
                "xero.list_overpayments",
            ),
            "account_id": _BANK_ACCOUNT_REF,
            "account_code": _str("Bank account code, used instead of account_id."),
            "date": _date("Payment date, YYYY-MM-DD."),
            "amount": _num("Amount paid, in the invoice currency.", exclusiveMinimum=0),
            "currency_rate": _num("Exchange rate for foreign currency payments."),
            "reference": _str("Payment reference."),
            "is_reconciled": _bool("Mark the payment as reconciled."),
        },
        create_required=["amount", "date"],
        update=False,
        money=True,
    ),
    _cap(
        "xero.delete_payment",
        "Delete a payment so the invoice is unpaid again",
        _PAYMENTS_W,
        {
            "payment_id": _ref(
                "The payment; from xero.list_payments.", "xero.list_payments"
            )
        },
        ["payment_id"],
        destructive=True,
    ),
    *_crud(
        "batch_payment",
        "batch payment",
        _PAYMENTS_R,
        _PAYMENTS_W,
        list_props=_LIST_FILTERED,
        write_props={
            "account_id": _BANK_ACCOUNT_REF,
            "date": _date("Payment date, YYYY-MM-DD."),
            "reference": _str("Batch reference."),
            "particulars": _str("NZ bank particulars."),
            "code": _str("NZ bank code."),
            "details": _str("Details sent to the bank."),
            "narrative": _str("UK bank narrative."),
            "payments": {
                "type": "array",
                "minItems": 1,
                "description": "Invoices paid in this batch.",
                "items": {
                    "type": "object",
                    "properties": {
                        "invoice_id": _INVOICE_REF,
                        "amount": _num(
                            "Amount paid on this invoice.", exclusiveMinimum=0
                        ),
                        "bank_account_number": _str("Payee bank account number."),
                        "particulars": _str("NZ bank particulars for this payment."),
                        "code": _str("NZ bank code for this payment."),
                        "reference": _str("Reference for this payment."),
                        "details": _str("Details for this payment."),
                    },
                    "required": ["invoice_id", "amount"],
                },
            },
        },
        create_required=["account_id", "date", "payments"],
        update=False,
        money=True,
    ),
    _cap(
        "xero.delete_batch_payment",
        "Delete a batch payment",
        _PAYMENTS_W,
        {
            "batch_payment_id": _ref(
                "The batch payment; from xero.list_batch_payments.",
                "xero.list_batch_payments",
            )
        },
        ["batch_payment_id"],
        destructive=True,
    ),
    *_crud("overpayment", "overpayment", _PAYMENTS_R, None, list_props=_LIST_PAGED),
    *_allocation_caps("overpayment", "an overpayment", _OVERPAYMENT_REF),
    *_crud("prepayment", "prepayment", _PAYMENTS_R, None, list_props=_LIST_PAGED),
    *_allocation_caps("prepayment", "a prepayment", _PREPAYMENT_REF),
    # -- Bank ------------------------------------------------------------------
    *_crud(
        "bank_transaction",
        "bank transaction",
        _BANK_R,
        _BANK_W,
        list_props={},
        listed=False,
        write_props={
            "type": _str(
                "Spend or receive money, or an over/prepayment variant.",
                enum=[
                    "RECEIVE",
                    "RECEIVE-OVERPAYMENT",
                    "RECEIVE-PREPAYMENT",
                    "SPEND",
                    "SPEND-OVERPAYMENT",
                    "SPEND-PREPAYMENT",
                ],
            ),
            "bank_account_id": _BANK_ACCOUNT_REF,
            **{
                key: value
                for key, value in _doc_props(statuses=["AUTHORISED", "DELETED"]).items()
                if key != "branding_theme_id"
            },
            "currency_rate": _num("Exchange rate for foreign currency transactions."),
            "is_reconciled": _bool("Mark the transaction as reconciled."),
            "url": _str("Link to the source document."),
        },
        create_required=["type", "contact_id", "bank_account_id", "line_items"],
        money=True,
    ),
    *_crud(
        "bank_transfer",
        "bank transfer",
        _BANK_R,
        _BANK_W,
        list_props={
            **_LIST_FILTERED,
            "include_deleted": _bool("Include deleted transfers."),
        },
        write_props={
            "from_bank_account_id": _ref(
                "Bank account the money leaves; from xero.list_accounts.",
                "xero.list_accounts",
            ),
            "to_bank_account_id": _ref(
                "Bank account the money goes to; from xero.list_accounts.",
                "xero.list_accounts",
            ),
            "amount": _num("Amount to transfer.", exclusiveMinimum=0),
            "date": _date("Transfer date, YYYY-MM-DD. Xero defaults to today."),
            "reference": _str("Transfer reference."),
            "currency_rate": _num("Exchange rate between the two accounts."),
        },
        create_required=["from_bank_account_id", "to_bank_account_id", "amount"],
        update=False,
        money=True,
    ),
    _cap(
        "xero.delete_bank_transfer",
        "Delete a bank transfer",
        _BANK_W,
        {
            "bank_transfer_id": _ref(
                "The bank transfer; from xero.list_bank_transfers.",
                "xero.list_bank_transfers",
            )
        },
        ["bank_transfer_id"],
        destructive=True,
    ),
    # -- Manual journals -------------------------------------------------------
    *_crud(
        "manual_journal",
        "manual journal",
        _MJ_R,
        _MJ_W,
        list_props=_LIST_PAGED,
        write_props={
            "narration": _str("Description of the journal."),
            "journal_lines": {
                "type": "array",
                "minItems": 2,
                "description": "Debit lines are positive, credit lines negative; they must balance.",
                "items": {
                    "type": "object",
                    "properties": {
                        "line_amount": _num("Positive for debit, negative for credit."),
                        "account_code": _str("Account code, from xero.list_accounts."),
                        "account_id": _str("Account ID, used instead of account_code."),
                        "description": _str("Line description."),
                        "tax_type": _str("Tax type, from xero.list_tax_rates."),
                        "tracking": _TRACKING,
                    },
                    "required": ["line_amount"],
                },
            },
            "date": _date("Journal date, YYYY-MM-DD."),
            "status": _str(
                "Journal status.", enum=["DRAFT", "POSTED", "DELETED", "VOIDED"]
            ),
            "line_amount_types": _LINE_AMOUNT_TYPES,
            "show_on_cash_basis_reports": _bool("Include on cash basis reports."),
            "url": _str("Link to the source document."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        create_required=["narration", "journal_lines"],
    ),
    # -- Budgets and attachments -------------------------------------------
    _cap(
        "xero.list_budgets",
        "List budgets",
        _scopes(SCOPE_BUDGETS_READ),
        {
            "budget_ids": {
                "type": "array",
                "description": "Only these budgets; IDs from xero.list_budgets.",
                "items": {"type": "string"},
            },
            "date_from": _date("Start of the budget period to return, YYYY-MM-DD."),
            "date_to": _date("End of the budget period to return, YYYY-MM-DD."),
        },
    ),
    _cap(
        "xero.get_budget",
        "Fetch a budget with its lines",
        _scopes(SCOPE_BUDGETS_READ),
        {
            "budget_id": _ref(
                "The budget; from xero.list_budgets.", "xero.list_budgets"
            ),
            "date_from": _date("Start of the budget period to return, YYYY-MM-DD."),
            "date_to": _date("End of the budget period to return, YYYY-MM-DD."),
        },
        ["budget_id"],
    ),
    _cap(
        "xero.list_attachments",
        "List file attachments on a record (names, sizes and types, not content)",
        _scopes(SCOPE_ATTACHMENTS_READ),
        {
            "entity": _str(
                "Kind of record the files are attached to.",
                enum=[
                    "Accounts",
                    "BankTransactions",
                    "BankTransfers",
                    "Contacts",
                    "CreditNotes",
                    "Invoices",
                    "ManualJournals",
                    "PurchaseOrders",
                    "Quotes",
                    "RepeatingInvoices",
                ],
            ),
            "record_id": _str("ID of that record, from its list capability."),
        },
        ["entity", "record_id"],
    ),
    # -- Reports ---------------------------------------------------------------
    _cap(
        "xero.report_aged_payables",
        "Aged payables for one supplier",
        _scopes(SCOPE_REPORT_AGED),
        _AGED_PROPS,
        ["contact_id"],
    ),
    _cap(
        "xero.report_aged_receivables",
        "Aged receivables for one customer",
        _scopes(SCOPE_REPORT_AGED),
        _AGED_PROPS,
        ["contact_id"],
    ),
    _cap(
        "xero.report_balance_sheet",
        "Balance sheet report",
        _scopes(SCOPE_REPORT_BALANCE_SHEET),
        {
            "date": _date("Report as at this date, YYYY-MM-DD."),
            "periods": _PERIODS,
            "timeframe": _TIMEFRAME,
            "tracking_option_id_1": _TRACKING_OPTION_ID,
            "tracking_option_id_2": _TRACKING_OPTION_ID,
            "standard_layout": _STANDARD_LAYOUT,
            "payments_only": _PAYMENTS_ONLY,
        },
    ),
    _cap(
        "xero.report_bank_summary",
        "Bank summary report: opening, cash in, cash out and closing balances",
        _scopes(SCOPE_REPORT_BANK_SUMMARY),
        {
            "from_date": _date("Start date, YYYY-MM-DD."),
            "to_date": _date("End date, YYYY-MM-DD."),
        },
    ),
    _cap(
        "xero.report_executive_summary",
        "Executive summary report for a month",
        _scopes(SCOPE_REPORT_EXECUTIVE_SUMMARY),
        {"date": _date("Any date in the month to report on, YYYY-MM-DD.")},
    ),
    _cap(
        "xero.report_profit_and_loss",
        "Profit and loss report",
        _scopes(SCOPE_REPORT_PROFIT_AND_LOSS),
        {
            "from_date": _date("Start date, YYYY-MM-DD."),
            "to_date": _date("End date, YYYY-MM-DD."),
            "periods": _PERIODS,
            "timeframe": _TIMEFRAME,
            "tracking_category_id": _str(
                "Tracking category ID to split the report by."
            ),
            "tracking_option_id": _TRACKING_OPTION_ID,
            "tracking_category_id_2": _str("Second tracking category ID to split by."),
            "tracking_option_id_2": _TRACKING_OPTION_ID,
            "standard_layout": _STANDARD_LAYOUT,
            "payments_only": _PAYMENTS_ONLY,
        },
    ),
    _cap(
        "xero.report_trial_balance",
        "Trial balance report",
        _scopes(SCOPE_REPORT_TRIAL_BALANCE),
        {
            "date": _date("Report as at this date, YYYY-MM-DD."),
            "payments_only": _PAYMENTS_ONLY,
        },
    ),
    _cap(
        "xero.report_ten_ninety_nine",
        "US 1099 report for a tax year",
        _scopes(SCOPE_REPORT_1099),
        {"report_year": _str("Tax year, for example 2025.", pattern="^[0-9]{4}$")},
    ),
    _cap(
        "xero.list_tax_reports",
        "List published GST and BAS reports (AU and NZ)",
        _scopes(SCOPE_REPORT_TAX),
    ),
    _cap(
        "xero.get_tax_report",
        "Fetch a published GST or BAS report",
        _scopes(SCOPE_REPORT_TAX),
        {
            "report_id": _ref(
                "The report; from xero.list_tax_reports.", "xero.list_tax_reports"
            )
        },
        ["report_id"],
    ),
]


def _history_caps(noun: str, label: str, read: list, write: list) -> list:
    list_cap = f"xero.list_{noun}s"
    ref = _ref(f"The {label}; from {list_cap}.", list_cap)
    id_param = f"{noun}_id"
    return [
        _cap(
            f"xero.list_{noun}_history",
            f"List the change history and notes on {_article(label)} {label}",
            read,
            {id_param: ref},
            [id_param],
        ),
        _cap(
            f"xero.add_{noun}_note",
            f"Add a note to the history of {_article(label)} {label}",
            write,
            {
                id_param: ref,
                "details": _str("Note text to add to the record's history."),
                "idempotency_key": _IDEMPOTENCY_OPTIONAL,
            },
            [id_param, "details"],
            destructive=True,
        ),
    ]


_HISTORY = [
    cap
    for noun, label, read, write in (
        ("bank_transaction", "bank transaction", _BANK_R, _BANK_W),
        ("bank_transfer", "bank transfer", _BANK_R, _BANK_W),
        ("batch_payment", "batch payment", _PAYMENTS_R, _PAYMENTS_W),
        ("contact", "contact", _CONTACTS_R, _CONTACTS_W),
        ("credit_note", "credit note", _INVOICES_R, _INVOICES_W),
        ("invoice", "invoice", _INVOICES_R, _INVOICES_W),
        ("item", "item", _SETTINGS_R, _SETTINGS_W),
        ("manual_journal", "manual journal", _MJ_R, _MJ_W),
        ("overpayment", "overpayment", _PAYMENTS_R, _PAYMENTS_W),
        ("payment", "payment", _PAYMENTS_R, _PAYMENTS_W),
        ("prepayment", "prepayment", _PAYMENTS_R, _PAYMENTS_W),
        ("purchase_order", "purchase order", _INVOICES_R, _INVOICES_W),
        ("quote", "quote", _INVOICES_R, _INVOICES_W),
        ("repeating_invoice", "repeating invoice", _INVOICES_R, _INVOICES_W),
    )
    for cap in _history_caps(noun, label, read, write)
]

_SETUP = [
    _cap(
        "xero.update_setup",
        "Set the conversion date, opening balances and starting accounts",
        _SETTINGS_W,
        {
            "conversion_month": _int(
                "Month the organisation started using Xero, 1 to 12.",
                minimum=1,
                maximum=12,
            ),
            "conversion_year": _int(
                "Year the organisation started using Xero, for example 2026.",
                minimum=2000,
            ),
            "conversion_balances": {
                "type": "array",
                "description": "Opening balance per account as at the conversion date.",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_code": _str("Account code, from xero.list_accounts."),
                        "balance": _num("Balance. Debits positive, credits negative."),
                        "balance_details": {
                            "type": "array",
                            "description": "Split of a foreign currency balance.",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "balance": _num("Balance in this currency."),
                                    "currency_code": _CURRENCY_CODE,
                                    "currency_rate": _num("Rate to the base currency."),
                                },
                            },
                        },
                    },
                    "required": ["account_code", "balance"],
                },
            },
            "accounts": {
                "type": "array",
                "description": "Accounts to add before the balances are applied.",
                "items": {
                    "type": "object",
                    "properties": {
                        "code": _str("Account code, up to 10 characters."),
                        "name": _str("Account name shown in the chart of accounts."),
                        "type": _str("Account type, for example REVENUE or BANK."),
                        "tax_type": _str("Default tax type, from xero.list_tax_rates."),
                        "description": _str("Account description."),
                        "bank_account_number": _str("Number for BANK accounts."),
                        "currency_code": _CURRENCY_CODE,
                    },
                    "required": ["name", "type"],
                },
            },
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        destructive=True,
    ),
]

# -- Assets API ---------------------------------------------------------------

_ASSETS_R = _scopes(SCOPE_ASSETS_READ)
_ASSETS_W = _scopes(SCOPE_ASSETS_WRITE)
_DEPRECIATION_METHODS = [
    "NoDepreciation",
    "StraightLine",
    "DiminishingValue100",
    "DiminishingValue150",
    "DiminishingValue200",
    "FullDepreciation",
]
_DEPRECIATION_PROPS = {
    "depreciation_method": _str(
        "How the asset loses value.", enum=_DEPRECIATION_METHODS
    ),
    "averaging_method": _str(
        "How part periods are counted.", enum=["FullMonth", "ActualDays"]
    ),
    "depreciation_rate": _num("Yearly rate as a fraction, for example 0.2."),
    "effective_life_years": _int("Effective life in years.", minimum=1),
    "depreciation_calculation_method": _str(
        "Whether depreciation uses the rate or the life.", enum=["Rate", "Life", "None"]
    ),
}
_ACCOUNT_ID = _ref("Account ID, from xero.list_accounts.", "xero.list_accounts")

_ASSETS = [
    _cap(
        "xero.list_assets",
        "List fixed assets",
        _ASSETS_R,
        {
            "status": _str(
                "Asset status to list.", enum=["DRAFT", "REGISTERED", "DISPOSED"]
            ),
            "page": _PAGE,
            "page_size": _int("Assets per page.", minimum=1),
            "order_by": _str(
                "Field to sort by.",
                enum=[
                    "AssetType",
                    "AssetName",
                    "AssetNumber",
                    "PurchaseDate",
                    "PurchasePrice",
                    "DisposalDate",
                    "DisposalPrice",
                ],
            ),
            "sort_direction": _str(
                "Order of results, ascending or descending.", enum=["asc", "desc"]
            ),
            "filter_by": _str("Text to match in the asset name, number or type."),
        },
        ["status"],
    ),
    _cap(
        "xero.get_asset",
        "Fetch a fixed asset by ID",
        _ASSETS_R,
        {"asset_id": _ref("The asset; from xero.list_assets.", "xero.list_assets")},
        ["asset_id"],
    ),
    _cap(
        "xero.create_asset",
        "Create a draft or registered fixed asset",
        _ASSETS_W,
        {
            "asset_name": _str("Name shown on the fixed asset register."),
            "asset_number": _str("Asset number. Must be unique."),
            "asset_type_id": _ref(
                "Asset type; from xero.list_asset_types.", "xero.list_asset_types"
            ),
            "asset_status": _str(
                "Draft, or Registered to start depreciating.",
                enum=["Draft", "Registered"],
            ),
            "purchase_date": _date("Purchase date, YYYY-MM-DD."),
            "purchase_price": _num("Price paid, in the organisation's base currency."),
            "serial_number": _str("Manufacturer's serial number for the asset."),
            "warranty_expiry_date": _date("Warranty expiry date, YYYY-MM-DD."),
            **_DEPRECIATION_PROPS,
            "depreciation_start_date": _date("Depreciation start date, YYYY-MM-DD."),
            "cost_limit": _num("Amount to depreciate, if less than the price."),
            "residual_value": _num("Value left once fully depreciated."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["asset_name"],
        destructive=True,
    ),
    _cap("xero.list_asset_types", "List fixed asset types", _ASSETS_R),
    _cap(
        "xero.create_asset_type",
        "Create a fixed asset type with default depreciation",
        _ASSETS_W,
        {
            "asset_type_name": _str(
                "Name for the type, for example Computer equipment."
            ),
            "fixed_asset_account_id": _ACCOUNT_ID,
            "depreciation_expense_account_id": _ACCOUNT_ID,
            "accumulated_depreciation_account_id": _ACCOUNT_ID,
            **_DEPRECIATION_PROPS,
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["asset_type_name", "depreciation_method", "averaging_method"],
        destructive=True,
    ),
    _cap(
        "xero.get_asset_settings",
        "Fetch fixed asset settings such as numbering and start date",
        _ASSETS_R,
    ),
]

# -- Projects API -------------------------------------------------------------

_PROJECTS_R = _scopes(SCOPE_PROJECTS_READ)
_PROJECTS_W = _scopes(SCOPE_PROJECTS_WRITE)
_PROJECT_REF = _ref("The project; from xero.list_projects.", "xero.list_projects")
_TASK_REF = _ref("The task; from xero.list_project_tasks.", "xero.list_project_tasks")
_TIME_ENTRY_REF = _ref(
    "The time entry; from xero.list_time_entries.", "xero.list_time_entries"
)
_PROJECT_PAGE_SIZE = _int(
    "Records per page, up to 500. Xero defaults to 50.", minimum=1, maximum=500
)
_CHARGE_TYPE = _str("How the task is billed.", enum=["TIME", "FIXED", "NON_CHARGEABLE"])
_PROJECT_PROPS = {
    "name": _str("Project name."),
    "contact_id": _CONTACT_REF,
    "estimate_amount": _num("Estimated project value."),
    "deadline_utc": _str("Deadline as an ISO 8601 UTC timestamp."),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_TASK_PROPS = {
    "name": _str("Task name, up to 100 characters.", maxLength=100),
    "rate_value": _num("Hourly or fixed rate for the task."),
    "rate_currency": _str("Rate currency; must match the project currency."),
    "charge_type": _CHARGE_TYPE,
    "estimate_minutes": _int("Estimated minutes to do the task.", minimum=0),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_TIME_PROPS = {
    "user_id": _ref(
        "Person logging the time; from xero.list_project_users.",
        "xero.list_project_users",
    ),
    "task_id": _TASK_REF,
    "date_utc": _str("When the work was done, ISO 8601 UTC timestamp."),
    "duration": _int("Minutes worked, 1 to 59940.", minimum=1, maximum=59940),
    "description": _str("What the time was spent on."),
    "idempotency_key": _IDEMPOTENCY_OPTIONAL,
}
_TIME_REQUIRED = ["user_id", "task_id", "date_utc", "duration"]
_TASK_REQUIRED = ["name", "rate_value", "rate_currency", "charge_type"]

_PROJECTS = [
    _cap(
        "xero.list_projects",
        "List projects",
        _PROJECTS_R,
        {
            "project_ids": {
                "type": "array",
                "description": "Only these projects; IDs from xero.list_projects.",
                "items": {"type": "string"},
            },
            "contact_id": _CONTACT_REF,
            "states": _str("Project state to list.", enum=["INPROGRESS", "CLOSED"]),
            "page": _PAGE,
            "page_size": _PROJECT_PAGE_SIZE,
        },
    ),
    _cap(
        "xero.get_project",
        "Fetch a project with its totals",
        _PROJECTS_R,
        {"project_id": _PROJECT_REF},
        ["project_id"],
    ),
    _cap(
        "xero.create_project",
        "Create a project",
        _PROJECTS_W,
        _PROJECT_PROPS,
        ["name"],
        destructive=True,
    ),
    _cap(
        "xero.update_project",
        "Replace a project's name, contact, estimate and deadline",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, **_PROJECT_PROPS},
        ["project_id", "name"],
        destructive=True,
    ),
    _cap(
        "xero.update_project_status",
        "Close or reopen a project",
        _PROJECTS_W,
        {
            "project_id": _PROJECT_REF,
            "status": _str("New project state.", enum=["INPROGRESS", "CLOSED"]),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["project_id", "status"],
        destructive=True,
    ),
    _cap(
        "xero.list_project_users",
        "List users who can be assigned project time",
        _PROJECTS_R,
        {"page": _PAGE, "page_size": _PROJECT_PAGE_SIZE},
    ),
    _cap(
        "xero.list_project_tasks",
        "List the tasks on a project",
        _PROJECTS_R,
        {
            "project_id": _PROJECT_REF,
            "task_ids": {
                "type": "array",
                "description": "Only these tasks; IDs from xero.list_project_tasks.",
                "items": {"type": "string"},
            },
            "charge_type": _CHARGE_TYPE,
            "page": _PAGE,
            "page_size": _PROJECT_PAGE_SIZE,
        },
        ["project_id"],
    ),
    _cap(
        "xero.get_project_task",
        "Fetch a project task by ID",
        _PROJECTS_R,
        {"project_id": _PROJECT_REF, "task_id": _TASK_REF},
        ["project_id", "task_id"],
    ),
    _cap(
        "xero.create_project_task",
        "Add a task to a project",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, **_TASK_PROPS},
        ["project_id", *_TASK_REQUIRED],
        destructive=True,
    ),
    _cap(
        "xero.update_project_task",
        "Replace a project task's name, rate and estimate",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, "task_id": _TASK_REF, **_TASK_PROPS},
        ["project_id", "task_id", *_TASK_REQUIRED],
        destructive=True,
    ),
    _cap(
        "xero.delete_project_task",
        "Delete a project task with no time logged",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, "task_id": _TASK_REF},
        ["project_id", "task_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_time_entries",
        "List time logged on a project",
        _PROJECTS_R,
        {
            "project_id": _PROJECT_REF,
            "user_id": _ref(
                "Only time by this user; from xero.list_project_users.",
                "xero.list_project_users",
            ),
            "task_id": _TASK_REF,
            "invoice_id": _ref(
                "Only time billed on this invoice; from xero.list_invoices.",
                "xero.list_invoices",
            ),
            "contact_id": _CONTACT_REF,
            "states": {
                "type": "array",
                "description": "Only time entries in these states.",
                "items": {"type": "string", "enum": ["ACTIVE", "LOCKED", "INVOICED"]},
            },
            "is_chargeable": _bool("Only time on TIME or FIXED tasks."),
            "date_after_utc": _str("Only entries on or after this ISO 8601 UTC time."),
            "date_before_utc": _str(
                "Only entries on or before this ISO 8601 UTC time."
            ),
            "page": _PAGE,
            "page_size": _PROJECT_PAGE_SIZE,
        },
        ["project_id"],
    ),
    _cap(
        "xero.get_time_entry",
        "Fetch a time entry by ID",
        _PROJECTS_R,
        {"project_id": _PROJECT_REF, "time_entry_id": _TIME_ENTRY_REF},
        ["project_id", "time_entry_id"],
    ),
    _cap(
        "xero.create_time_entry",
        "Log time against a project task",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, **_TIME_PROPS},
        ["project_id", *_TIME_REQUIRED],
        destructive=True,
    ),
    _cap(
        "xero.update_time_entry",
        "Replace a time entry that is not yet invoiced",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, "time_entry_id": _TIME_ENTRY_REF, **_TIME_PROPS},
        ["project_id", "time_entry_id", *_TIME_REQUIRED],
        destructive=True,
    ),
    _cap(
        "xero.delete_time_entry",
        "Delete a time entry that is not yet invoiced",
        _PROJECTS_W,
        {"project_id": _PROJECT_REF, "time_entry_id": _TIME_ENTRY_REF},
        ["project_id", "time_entry_id"],
        destructive=True,
    ),
]

# -- Files API ----------------------------------------------------------------

_FILES_R = _scopes(SCOPE_FILES_READ)
_FILES_W = _scopes(SCOPE_FILES_WRITE)
_FILE_REF = _ref("The file; from xero.list_files.", "xero.list_files")
_FOLDER_REF = _ref("The folder; from xero.list_folders.", "xero.list_folders")
_OBJECT_ID = _str("ID of the Xero record, such as an invoice or contact ID.")
_FILE_SORT = _str("Field to sort by.", enum=["Name", "Size", "CreatedDateUTC"])
_DIRECTION = _str("Order of results, ascending or descending.", enum=["ASC", "DESC"])

_FILES = [
    _cap(
        "xero.list_files",
        "List files in the Xero file library (details, not content)",
        _FILES_R,
        {
            "page": _PAGE,
            "page_size": _int("Files per page, up to 100.", minimum=1, maximum=100),
            "sort": _FILE_SORT,
            "direction": _DIRECTION,
        },
    ),
    _cap(
        "xero.get_file",
        "Fetch a file's details by ID",
        _FILES_R,
        {"file_id": _FILE_REF},
        ["file_id"],
    ),
    _cap(
        "xero.update_file",
        "Rename a file or move it to another folder",
        _FILES_W,
        {
            "file_id": _FILE_REF,
            "name": _str("New file name, keeping the extension."),
            "folder_id": _FOLDER_REF,
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["file_id"],
        destructive=True,
    ),
    _cap(
        "xero.delete_file",
        "Delete a file from the library",
        _FILES_W,
        {"file_id": _FILE_REF},
        ["file_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_file_associations",
        "List the records a file is linked to",
        _FILES_R,
        {"file_id": _FILE_REF},
        ["file_id"],
    ),
    _cap(
        "xero.create_file_association",
        "Link a file to a Xero record",
        _FILES_W,
        {
            "file_id": _FILE_REF,
            "object_id": _OBJECT_ID,
            "object_group": _str(
                "Kind of record being linked.",
                enum=[
                    "Account",
                    "BankTransaction",
                    "Contact",
                    "CreditNote",
                    "Invoice",
                    "Item",
                    "ManualJournal",
                    "Overpayment",
                    "Payment",
                    "Prepayment",
                    "Quote",
                    "Receipt",
                ],
            ),
            "object_type": _str("Record subtype, for example AccRec or Business."),
            "send_with_object": _bool("Attach the file when the record is emailed."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["file_id", "object_id", "object_group"],
        destructive=True,
    ),
    _cap(
        "xero.delete_file_association",
        "Unlink a file from a Xero record",
        _FILES_W,
        {"file_id": _FILE_REF, "object_id": _OBJECT_ID},
        ["file_id", "object_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_object_associations",
        "List the files linked to a Xero record",
        _FILES_R,
        {
            "object_id": _OBJECT_ID,
            "page": _PAGE,
            "page_size": _int("Files per page, up to 100.", minimum=1, maximum=100),
            "sort": _str(
                "Field to sort by.",
                enum=["Name", "Size", "CreatedDateUtc", "AssociationDateUtc"],
            ),
            "direction": _DIRECTION,
        },
        ["object_id"],
    ),
    _cap(
        "xero.count_associations",
        "Count the files linked to each of several Xero records",
        _FILES_R,
        {
            "object_ids": {
                "type": "array",
                "minItems": 1,
                "description": "IDs of the Xero records to count files for.",
                "items": {"type": "string"},
            }
        },
        ["object_ids"],
    ),
    _cap(
        "xero.list_folders",
        "List file library folders",
        _FILES_R,
        {"sort": _FILE_SORT},
    ),
    _cap(
        "xero.get_folder",
        "Fetch a folder by ID",
        _FILES_R,
        {"folder_id": _FOLDER_REF},
        ["folder_id"],
    ),
    _cap(
        "xero.create_folder",
        "Create a folder in the file library",
        _FILES_W,
        {
            "name": _str("Folder name."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "xero.update_folder",
        "Rename a folder",
        _FILES_W,
        {
            "folder_id": _FOLDER_REF,
            "name": _str("New folder name."),
            "idempotency_key": _IDEMPOTENCY_OPTIONAL,
        },
        ["folder_id", "name"],
        destructive=True,
    ),
    _cap(
        "xero.delete_folder",
        "Delete a folder. The inbox cannot be deleted",
        _FILES_W,
        {"folder_id": _FOLDER_REF},
        ["folder_id"],
        destructive=True,
    ),
    _cap(
        "xero.get_inbox",
        "Fetch the file inbox folder and its email-in address",
        _FILES_R,
    ),
]

# -- Payroll APIs --------------------------------------------------------------

_PAY_EMP_R = _scopes(SCOPE_PAYROLL_EMPLOYEES_READ)
_PAY_EMP_W = _scopes(SCOPE_PAYROLL_EMPLOYEES_WRITE)
_PAY_RUN_R = _scopes(SCOPE_PAYROLL_PAYRUNS_READ)
_PAY_RUN_W = _scopes(SCOPE_PAYROLL_PAYRUNS_WRITE)
_PAY_SLIP_R = _scopes(SCOPE_PAYROLL_PAYSLIP_READ)
_PAY_SLIP_W = _scopes(SCOPE_PAYROLL_PAYSLIP_WRITE)
_PAY_SET_R = _scopes(SCOPE_PAYROLL_SETTINGS_READ)
_PAY_SET_W = _scopes(SCOPE_PAYROLL_SETTINGS_WRITE)
_PAY_TS_R = _scopes(SCOPE_PAYROLL_TIMESHEETS_READ)
_PAY_TS_W = _scopes(SCOPE_PAYROLL_TIMESHEETS_WRITE)


def _rows_of(description: str, properties: dict, required: list | None = None) -> dict:
    item: dict = {"type": "object", "properties": properties}
    if required:
        item["required"] = required
    return {"type": "array", "description": description, "items": item}


def _object(description: str, properties: dict) -> dict:
    return {"type": "object", "description": description, "properties": properties}


def _pay_ref(region: str, noun: str, label: str) -> dict:
    source = f"xero.list_payroll_{region}_{noun}"
    return _ref(f"{label}; from {source}.", source)


_PAYROLL_PAGE = _int(
    "Page number, starting at 1. Xero returns up to 100 per page.", minimum=1
)
_PAYROLL_WRITE_KEY = {"idempotency_key": _IDEMPOTENCY_OPTIONAL}
_AU_WHERE = _str('Xero where filter, for example Status=="ACTIVE".')
_AU_LIST = {
    "page": _PAYROLL_PAGE,
    "where": _AU_WHERE,
    "order": _ORDER,
    "if_modified_since": _MODIFIED_SINCE,
}
_AU_EMPLOYEE_REF = _pay_ref("au", "employees", "The employee")
_AU_EARNINGS_RATE = _str("Earnings rate ID, from xero.list_payroll_au_pay_items.")
_AU_DEDUCTION_TYPE = _str("Deduction type ID, from xero.list_payroll_au_pay_items.")
_AU_LEAVE_TYPE = _str("Leave type ID, from xero.list_payroll_au_pay_items.")
_AU_REIMBURSEMENT_TYPE = _str(
    "Reimbursement type ID, from xero.list_payroll_au_pay_items."
)
_AU_SUPER_MEMBERSHIP = _str("Super membership ID, from xero.get_payroll_au_employee.")
_AU_ACCOUNT_CODE = _str("Account code, from xero.list_accounts.")
_AU_UNITS = _num("Number of units, such as hours.")
_AU_AMOUNT = _num("Amount in AUD.")
_AU_EARNINGS_LINES = _rows_of(
    "Earnings paid, by earnings rate.",
    {
        "earnings_rate_id": _AU_EARNINGS_RATE,
        "calculation_type": _str(
            "How the line is worked out.",
            enum=["USEEARNINGSRATE", "ENTEREARNINGSRATE", "ANNUALSALARY"],
        ),
        "annual_salary": _num("Annual salary, for ANNUALSALARY lines."),
        "number_of_units_per_week": _num("Units worked per week."),
        "rate_per_unit": _num("Pay rate per unit, for ENTEREARNINGSRATE lines."),
        "normal_number_of_units": _num("Normal units per pay period."),
        "amount": _AU_AMOUNT,
        "number_of_units": _AU_UNITS,
        "fixed_amount": _num("Fixed amount for the line."),
    },
    ["earnings_rate_id"],
)
_AU_DEDUCTION_LINES = _rows_of(
    "Deductions taken from pay, by deduction type.",
    {
        "deduction_type_id": _AU_DEDUCTION_TYPE,
        "calculation_type": _str(
            "How the deduction is worked out.",
            enum=["FIXEDAMOUNT", "PRETAX", "POSTTAX"],
        ),
        "amount": _AU_AMOUNT,
        "percentage": _num("Percentage of earnings."),
        "number_of_units": _AU_UNITS,
    },
    ["deduction_type_id"],
)
_AU_SUPER_LINE_PROPS = {
    "super_membership_id": _AU_SUPER_MEMBERSHIP,
    "contribution_type": _str(
        "Kind of contribution; SGC is the employer guarantee.",
        enum=["SGC", "SALARYSACRIFICE", "EMPLOYERADDITIONAL", "EMPLOYEE"],
    ),
    "calculation_type": _str(
        "How the contribution is worked out.",
        enum=["FIXEDAMOUNT", "PERCENTAGEOFEARNINGS", "STATUTORY"],
    ),
    "minimum_monthly_earnings": _num("Monthly earnings below which no super is paid."),
    "expense_account_code": _AU_ACCOUNT_CODE,
    "liability_account_code": _AU_ACCOUNT_CODE,
    "percentage": _num("Percentage of earnings."),
    "amount": _AU_AMOUNT,
}
_AU_SUPER_LINES = _rows_of(
    "Super contributions, by super membership.", _AU_SUPER_LINE_PROPS
)
_AU_REIMBURSEMENT_LINES = _rows_of(
    "Expenses paid back to the employee, by reimbursement type.",
    {
        "reimbursement_type_id": _AU_REIMBURSEMENT_TYPE,
        "amount": _AU_AMOUNT,
        "description": _str("Text shown on the payslip."),
        "expense_account": _AU_ACCOUNT_CODE,
    },
)
_AU_LEAVE_LINES = _rows_of(
    "Leave the employee accrues, by leave type.",
    {
        "leave_type_id": _AU_LEAVE_TYPE,
        "calculation_type": _str(
            "How leave accrues, for example FIXEDAMOUNTEACHPERIOD or NOCALCULATIONREQUIRED."
        ),
        "number_of_units": _AU_UNITS,
        "annual_number_of_units": _num("Units accrued each year."),
        "full_time_number_of_units_per_period": _num("Full time units per pay period."),
        "is_qualifying_earnings": _bool(
            "Whether the leave counts as qualifying earnings."
        ),
    },
)
_AU_TEMPLATE_PROPS = {
    "earnings_lines": _AU_EARNINGS_LINES,
    "deduction_lines": _AU_DEDUCTION_LINES,
    "super_lines": _AU_SUPER_LINES,
    "reimbursement_lines": _AU_REIMBURSEMENT_LINES,
}
_AU_EMPLOYEE_PROPS = {
    "first_name": _str("Employee's legal first name."),
    "last_name": _str("Employee's legal last name."),
    "date_of_birth": _date("Date of birth, YYYY-MM-DD."),
    "title": _str("Title, for example Mr or Ms."),
    "middle_names": _str("Employee's middle names, if any."),
    "email": _str("Email address."),
    "gender": _str(
        "Gender for ATO reporting; N means not stated.", enum=["N", "M", "F", "I"]
    ),
    "phone": _str("Employee's home or work phone number."),
    "mobile": _str("Mobile number."),
    "start_date": _date("Employment start date, YYYY-MM-DD."),
    "job_title": _str("Employee's role, for example Accountant."),
    "classification": _str("Employment classification."),
    "ordinary_earnings_rate_id": _AU_EARNINGS_RATE,
    "payroll_calendar_id": _pay_ref("au", "payroll_calendars", "Pay calendar"),
    "employee_group_name": _str("Employee group, from xero.get_payroll_au_settings."),
    "is_authorised_to_approve_leave": _bool("Whether they can approve leave."),
    "is_authorised_to_approve_timesheets": _bool(
        "Whether they can approve timesheets."
    ),
    "termination_date": _date("Termination date, YYYY-MM-DD."),
    "termination_reason": _str(
        "ATO termination reason code.", enum=["V", "I", "D", "R", "F", "C", "T"]
    ),
    "income_type": _str(
        "Income type for STP reporting.",
        enum=[
            "SALARYANDWAGES",
            "WORKINGHOLIDAYMAKER",
            "NONEMPLOYEE",
            "CLOSELYHELDPAYEES",
            "LABOURHIRE",
        ],
    ),
    "employment_type": _str(
        "Whether they are an employee or a contractor.", enum=["EMPLOYEE", "CONTRACTOR"]
    ),
    "country_of_residence": _str("Country of residence, for working holiday makers."),
    "status": _str("Employee status.", enum=["ACTIVE", "TERMINATED"]),
    "address_line1": _str("Home address first line."),
    "address_line2": _str("Home address second line."),
    "city": _str("Home address city or suburb."),
    "region": _str(
        "Home address state.",
        enum=["ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA"],
    ),
    "postal_code": _str("Home address postcode."),
    "country": _str("Home address country."),
    "tax_declaration": _object(
        "Tax file declaration details.",
        {
            "employment_basis": _str(
                "Basis the employee is paid on, from their TFN declaration.",
                enum=[
                    "FULLTIME",
                    "PARTTIME",
                    "CASUAL",
                    "LABOURHIRE",
                    "SUPERINCOMESTREAM",
                    "NONEMPLOYEE",
                ],
            ),
            "tfn_exemption_type": _str(
                "Why no TFN was given.",
                enum=["NOTQUOTED", "PENDING", "PENSIONER", "UNDER18"],
            ),
            "tax_file_number": _str("Employee's TFN, 8 or 9 digits."),
            "abn": _str("ABN, for contractors."),
            "australian_resident_for_tax_purposes": _bool(
                "Whether an Australian resident."
            ),
            "residency_status": _str(
                "Tax residency, which sets the withholding rates.",
                enum=["AUSTRALIANRESIDENT", "FOREIGNRESIDENT", "WORKINGHOLIDAYMAKER"],
            ),
            "tax_free_threshold_claimed": _bool(
                "Whether the tax free threshold is claimed."
            ),
            "tax_offset_estimated_amount": _num("Estimated yearly tax offset."),
            "has_help_debt": _bool("Whether they have a HELP debt."),
            "has_sfss_debt": _bool("Whether they have an SFSS debt."),
            "has_trade_support_loan_debt": _bool(
                "Whether they have a trade support loan."
            ),
            "has_student_startup_loan": _bool(
                "Whether they have a student start-up loan."
            ),
            "has_loan_or_student_debt": _bool(
                "Whether they have any study or training loan."
            ),
            "upward_variation_tax_withholding_amount": _num(
                "Extra tax to withhold each pay."
            ),
            "eligible_to_receive_leave_loading": _bool(
                "Whether leave loading applies."
            ),
            "approved_withholding_variation_percentage": _num(
                "ATO approved withholding rate."
            ),
        },
    ),
    "bank_accounts": _rows_of(
        "Bank accounts pay is split across.",
        {
            "statement_text": _str("Text on the bank statement."),
            "account_name": _str("Name on the bank account."),
            "bsb": _str("BSB number."),
            "account_number": _str("Bank account number."),
            "remainder": _bool("Whether this account takes the rest of the pay."),
            "amount": _num("Fixed amount paid to this account."),
        },
    ),
    "super_memberships": _rows_of(
        "Super fund memberships.",
        {
            "super_membership_id": _str("Existing membership ID, to change one."),
            "super_fund_id": _pay_ref("au", "superfunds", "Super fund"),
            "employee_number": _str("Member number at the fund."),
        },
        ["super_fund_id", "employee_number"],
    ),
    "pay_template": _object(
        "Default lines on each pay.",
        {**_AU_TEMPLATE_PROPS, "leave_lines": _AU_LEAVE_LINES},
    ),
    "opening_balances": _object(
        "Year to date amounts carried over from another payroll.",
        {
            "opening_balance_date": _date("Date the balances apply from, YYYY-MM-DD."),
            "tax": _str("Year to date tax withheld."),
            **_AU_TEMPLATE_PROPS,
            "leave_lines": _rows_of(
                "Leave balances.",
                {"leave_type_id": _AU_LEAVE_TYPE, "number_of_units": _AU_UNITS},
            ),
        },
    ),
    **_PAYROLL_WRITE_KEY,
}
_AU_LEAVE_REF = _pay_ref("au", "leave_applications", "The leave application")
_AU_LEAVE_PROPS = {
    "employee_id": _AU_EMPLOYEE_REF,
    "leave_type_id": _AU_LEAVE_TYPE,
    "title": _str("Short title for the leave."),
    "start_date": _date("First day of leave, YYYY-MM-DD."),
    "end_date": _date("Last day of leave, YYYY-MM-DD."),
    "description": _str("Notes about the leave."),
    "pay_out_type": _str(
        "Pay the leave or cash it out.", enum=["DEFAULT", "CASHED_OUT"]
    ),
    "leave_periods": _rows_of(
        "Units of leave taken in each pay period.",
        {
            "number_of_units": _AU_UNITS,
            "pay_period_start_date": _date("Pay period start, YYYY-MM-DD."),
            "pay_period_end_date": _date("Pay period end, YYYY-MM-DD."),
        },
    ),
    **_PAYROLL_WRITE_KEY,
}
_AU_LEAVE_REQUIRED = ["employee_id", "leave_type_id", "title", "start_date", "end_date"]
_CURRENT = _bool("Whether the record is active.")
_AU_PAY_ITEM_PROPS = {
    "earnings_rates": _rows_of(
        "Earnings rates to add or change. Include earnings_rate_id to change one.",
        {
            "earnings_rate_id": _str("Existing earnings rate ID, to change one."),
            "name": _str("Name shown in Xero and on payslips."),
            "account_code": _AU_ACCOUNT_CODE,
            "type_of_units": _str("Unit name, for example Hours."),
            "earnings_type": _str("Earnings type, for example ORDINARYTIMEEARNINGS."),
            "rate_type": _str(
                "Fixed amount, a multiple of ordinary pay, or a rate per unit.",
                enum=["FIXEDAMOUNT", "MULTIPLE", "RATEPERUNIT"],
            ),
            "rate_per_unit": _str("Pay rate per unit, for RATEPERUNIT rates."),
            "multiplier": _num("Multiple of the ordinary rate."),
            "amount": _AU_AMOUNT,
            "accrue_leave": _bool("Whether leave accrues on this rate."),
            "is_exempt_from_tax": _bool("Whether exempt from PAYG."),
            "is_exempt_from_super": _bool("Whether exempt from super."),
            "is_reportable_as_w1": _bool("Whether reported as W1 on the BAS."),
            "is_qualifying_earnings": _bool(
                "Whether it counts as qualifying earnings."
            ),
            "allowance_type": _str("Allowance type, for ALLOWANCE rates."),
            "current_record": _CURRENT,
        },
    ),
    "deduction_types": _rows_of(
        "Deduction types to add or change.",
        {
            "deduction_type_id": _str("Existing deduction type ID, to change one."),
            "name": _str("Name shown in Xero and on payslips."),
            "account_code": _AU_ACCOUNT_CODE,
            "reduces_tax": _bool("Whether it reduces PAYG."),
            "reduces_super": _bool("Whether it reduces super."),
            "is_exempt_from_w1": _bool("Whether exempt from W1."),
            "deduction_category": _str(
                "Category.", enum=["NONE", "UNIONFEES", "WORKPLACEGIVING"]
            ),
            "current_record": _CURRENT,
        },
    ),
    "leave_types": _rows_of(
        "Leave types to add or change.",
        {
            "leave_type_id": _str("Existing leave type ID, to change one."),
            "name": _str("Name shown in Xero and on payslips."),
            "type_of_units": _str("Unit name, for example Hours."),
            "normal_entitlement": _num("Units accrued each year."),
            "leave_loading_rate": _num("Loading paid on top of this leave, if any."),
            "is_paid_leave": _bool("Whether the leave is paid."),
            "show_on_payslip": _bool("Whether the balance shows on payslips."),
            "is_qualifying_earnings": _bool(
                "Whether it counts as qualifying earnings."
            ),
            "leave_category_code": _str("STP leave category, for example ANNUALLEAVE."),
            "current_record": _CURRENT,
        },
    ),
    "reimbursement_types": _rows_of(
        "Reimbursement types to add or change.",
        {
            "reimbursement_type_id": _str(
                "Existing reimbursement type ID, to change one."
            ),
            "name": _str("Name shown in Xero and on payslips."),
            "account_code": _AU_ACCOUNT_CODE,
            "current_record": _CURRENT,
        },
    ),
    **_PAYROLL_WRITE_KEY,
}
_AU_CALENDAR_TYPE = _str(
    "How often pay runs happen.",
    enum=[
        "WEEKLY",
        "FORTNIGHTLY",
        "FOURWEEKLY",
        "MONTHLY",
        "TWICEMONTHLY",
        "QUARTERLY",
    ],
)
_AU_PAY_RUN_REF = _pay_ref("au", "pay_runs", "The pay run")
_AU_PAYSLIP_REF = _str("The payslip ID, from xero.get_payroll_au_pay_run.")
_AU_SUPERFUND_REF = _pay_ref("au", "superfunds", "The super fund")
_AU_SUPERFUND_PROPS = {
    "type": _str("Fund type.", enum=["REGULATED", "SMSF"]),
    "name": _str("Fund name, for SMSF funds."),
    "abn": _str("Fund ABN."),
    "bsb": _str("BSB, for SMSF funds."),
    "account_number": _str("Account number, for SMSF funds."),
    "account_name": _str("Account name, for SMSF funds."),
    "electronic_service_address": _str("SMSF electronic service address."),
    "employer_number": _str("Employer number at the fund."),
    "spin": _str("Superannuation product ID, legacy funds only."),
    "usi": _str(
        "Unique superannuation identifier, from xero.list_payroll_au_superfund_products."
    ),
    **_PAYROLL_WRITE_KEY,
}
_AU_TIMESHEET_REF = _pay_ref("au", "timesheets", "The timesheet")
_AU_TIMESHEET_PROPS = {
    "employee_id": _AU_EMPLOYEE_REF,
    "start_date": _date("Period start, YYYY-MM-DD. Must match the pay calendar."),
    "end_date": _date("Period end, YYYY-MM-DD. Must match the pay calendar."),
    "status": _str("Timesheet status.", enum=["DRAFT", "APPROVED"]),
    "timesheet_lines": _rows_of(
        "One line per earnings rate, with units for each day of the period.",
        {
            "earnings_rate_id": _AU_EARNINGS_RATE,
            "tracking_item_id": _str(
                "Tracking option ID, from xero.get_payroll_au_settings."
            ),
            "number_of_units": {
                "type": "array",
                "description": "Units worked on each day of the period, in order.",
                "items": {"type": "number"},
            },
        },
        ["earnings_rate_id", "number_of_units"],
    ),
    **_PAYROLL_WRITE_KEY,
}

_PAYROLL_AU = [
    _cap(
        "xero.list_payroll_au_employees",
        "List AU payroll employees",
        _PAY_EMP_R,
        _AU_LIST,
    ),
    _cap(
        "xero.get_payroll_au_employee",
        "Fetch an AU payroll employee with tax, bank and pay template details",
        _PAY_EMP_R,
        {"employee_id": _AU_EMPLOYEE_REF},
        ["employee_id"],
    ),
    _cap(
        "xero.create_payroll_au_employee",
        "Add an employee to AU payroll",
        _PAY_EMP_W,
        _AU_EMPLOYEE_PROPS,
        ["first_name", "last_name", "date_of_birth"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_au_employee",
        "Update an AU payroll employee",
        _PAY_EMP_W,
        {"employee_id": _AU_EMPLOYEE_REF, **_AU_EMPLOYEE_PROPS},
        ["employee_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_au_leave_applications",
        "List AU leave applications",
        _PAY_EMP_R,
        _AU_LIST,
    ),
    _cap(
        "xero.list_payroll_au_leave_applications_with_periods",
        "List AU leave applications with every pay period, including processed ones",
        _PAY_EMP_R,
        _AU_LIST,
    ),
    _cap(
        "xero.get_payroll_au_leave_application",
        "Fetch an AU leave application by ID",
        _PAY_EMP_R,
        {"leave_application_id": _AU_LEAVE_REF},
        ["leave_application_id"],
    ),
    _cap(
        "xero.create_payroll_au_leave_application",
        "Create an AU leave application",
        _PAY_EMP_W,
        _AU_LEAVE_PROPS,
        _AU_LEAVE_REQUIRED,
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_au_leave_application",
        "Update an AU leave application",
        _PAY_EMP_W,
        {"leave_application_id": _AU_LEAVE_REF, **_AU_LEAVE_PROPS},
        ["leave_application_id"],
        destructive=True,
    ),
    _cap(
        "xero.approve_payroll_au_leave_application",
        "Approve a requested AU leave application",
        _PAY_EMP_W,
        {"leave_application_id": _AU_LEAVE_REF},
        ["leave_application_id"],
        destructive=True,
    ),
    _cap(
        "xero.reject_payroll_au_leave_application",
        "Reject a requested AU leave application",
        _PAY_EMP_W,
        {"leave_application_id": _AU_LEAVE_REF},
        ["leave_application_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_au_pay_items",
        "List AU earnings rates, deduction, leave and reimbursement types",
        _PAY_SET_R,
        {"where": _AU_WHERE, "order": _ORDER, "if_modified_since": _MODIFIED_SINCE},
    ),
    _cap(
        "xero.update_payroll_au_pay_items",
        "Add or change AU earnings rates, deduction, leave and reimbursement types",
        _PAY_SET_W,
        _AU_PAY_ITEM_PROPS,
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_au_payroll_calendars",
        "List AU pay calendars",
        _PAY_SET_R,
        _AU_LIST,
    ),
    _cap(
        "xero.get_payroll_au_payroll_calendar",
        "Fetch an AU pay calendar by ID",
        _PAY_SET_R,
        {
            "payroll_calendar_id": _pay_ref(
                "au", "payroll_calendars", "The pay calendar"
            )
        },
        ["payroll_calendar_id"],
    ),
    _cap(
        "xero.create_payroll_au_payroll_calendar",
        "Create an AU pay calendar",
        _PAY_SET_W,
        {
            "name": _str("Calendar name."),
            "calendar_type": _AU_CALENDAR_TYPE,
            "start_date": _date("First period start date, YYYY-MM-DD."),
            "payment_date": _date("First payment date, YYYY-MM-DD."),
            "reference_date": _date(
                "Reference date for twice monthly calendars, YYYY-MM-DD."
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["name", "calendar_type", "start_date", "payment_date"],
        destructive=True,
    ),
    _cap("xero.list_payroll_au_pay_runs", "List AU pay runs", _PAY_RUN_R, _AU_LIST),
    _cap(
        "xero.get_payroll_au_pay_run",
        "Fetch an AU pay run with its payslip summaries",
        _PAY_RUN_R,
        {"pay_run_id": _AU_PAY_RUN_REF},
        ["pay_run_id"],
    ),
    _cap(
        "xero.create_payroll_au_pay_run",
        "Start a draft AU pay run for the next period of a pay calendar",
        _PAY_RUN_W,
        {
            "payroll_calendar_id": _pay_ref("au", "payroll_calendars", "Pay calendar"),
            **_PAYROLL_WRITE_KEY,
        },
        ["payroll_calendar_id"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_au_pay_run",
        "Post an AU pay run or change its payslip message. Posting cannot be undone",
        _PAY_RUN_W,
        {
            "pay_run_id": _AU_PAY_RUN_REF,
            "pay_run_status": _str("POSTED finalises the pay run.", enum=["POSTED"]),
            "payslip_message": _str("Message printed on every payslip."),
            "idempotency_key": _IDEMPOTENCY_REQUIRED,
        },
        ["pay_run_id", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "xero.get_payroll_au_payslip",
        "Fetch an AU payslip with all its lines",
        _PAY_SLIP_R,
        {"payslip_id": _AU_PAYSLIP_REF},
        ["payslip_id"],
    ),
    _cap(
        "xero.update_payroll_au_payslip",
        "Replace lines on an AU payslip in a draft pay run",
        _PAY_SLIP_W,
        {
            "payslip_id": _AU_PAYSLIP_REF,
            "earnings_lines": _AU_EARNINGS_LINES,
            "leave_earnings_lines": _rows_of(
                "Leave taken lines.",
                {
                    "earnings_rate_id": _AU_EARNINGS_RATE,
                    "rate_per_unit": _num("Pay rate per unit of leave taken."),
                    "number_of_units": _AU_UNITS,
                    "pay_out_type": _str(
                        "Pay the leave or cash it out.", enum=["DEFAULT", "CASHED_OUT"]
                    ),
                },
            ),
            "timesheet_earnings_lines": _AU_EARNINGS_LINES,
            "deduction_lines": _AU_DEDUCTION_LINES,
            "leave_accrual_lines": _rows_of(
                "Leave accrued this period.",
                {
                    "leave_type_id": _AU_LEAVE_TYPE,
                    "number_of_units": _AU_UNITS,
                    "auto_calculate": _bool("Whether Xero works out the accrual."),
                },
            ),
            "reimbursement_lines": _AU_REIMBURSEMENT_LINES,
            "superannuation_lines": _rows_of(
                "Super contributions, by super membership.", _AU_SUPER_LINE_PROPS
            ),
            "tax_lines": _rows_of(
                "Tax withheld on this payslip, by tax line.",
                {
                    "payslip_tax_line_id": _str(
                        "Existing tax line ID, from xero.get_payroll_au_payslip."
                    ),
                    "amount": _AU_AMOUNT,
                    "tax_type_name": _str("Name of the tax, for example PAYG Tax."),
                    "description": _str("Line description."),
                    "manual_tax_type": _str("Manual tax type, for example PAYGMANUAL."),
                    "liability_account": _AU_ACCOUNT_CODE,
                },
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["payslip_id"],
        destructive=True,
    ),
    _cap(
        "xero.get_payroll_au_settings",
        "Fetch AU payroll settings: accounts, tracking and employee groups",
        _PAY_SET_R,
    ),
    _cap(
        "xero.list_payroll_au_superfunds", "List AU super funds", _PAY_SET_R, _AU_LIST
    ),
    _cap(
        "xero.get_payroll_au_superfund",
        "Fetch an AU super fund by ID",
        _PAY_SET_R,
        {"superfund_id": _AU_SUPERFUND_REF},
        ["superfund_id"],
    ),
    _cap(
        "xero.create_payroll_au_superfund",
        "Add a regulated fund or SMSF to AU payroll",
        _PAY_SET_W,
        _AU_SUPERFUND_PROPS,
        ["type"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_au_superfund",
        "Update an AU super fund",
        _PAY_SET_W,
        {"superfund_id": _AU_SUPERFUND_REF, **_AU_SUPERFUND_PROPS},
        ["superfund_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_au_superfund_products",
        "Look up regulated super fund products by ABN or USI",
        _PAY_SET_R,
        {
            "abn": _str("Fund ABN to look up."),
            "usi": _str("Unique superannuation identifier to look up."),
        },
    ),
    _cap("xero.list_payroll_au_timesheets", "List AU timesheets", _PAY_TS_R, _AU_LIST),
    _cap(
        "xero.get_payroll_au_timesheet",
        "Fetch an AU timesheet by ID",
        _PAY_TS_R,
        {"timesheet_id": _AU_TIMESHEET_REF},
        ["timesheet_id"],
    ),
    _cap(
        "xero.create_payroll_au_timesheet",
        "Create an AU timesheet for one employee and pay period",
        _PAY_TS_W,
        _AU_TIMESHEET_PROPS,
        ["employee_id", "start_date", "end_date"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_au_timesheet",
        "Update or approve an AU timesheet",
        _PAY_TS_W,
        {"timesheet_id": _AU_TIMESHEET_REF, **_AU_TIMESHEET_PROPS},
        ["timesheet_id"],
        destructive=True,
    ),
]

_V2_CALENDAR_TYPES = {
    "uk": ["Weekly", "Fortnightly", "FourWeekly", "Monthly", "Annual", "Quarterly"],
    "nz": [
        "Weekly",
        "Fortnightly",
        "FourWeekly",
        "Monthly",
        "Annual",
        "Quarterly",
        "TwiceMonthly",
    ],
}
_V2_ACCOUNT = _ref("Account ID, from xero.list_accounts.", "xero.list_accounts")
_V2_RATE_TYPE = _str(
    "How the rate is set.",
    enum=["RatePerUnit", "MultipleOfOrdinaryEarningsRate", "FixedAmount"],
)
_V2_PAYMENT_METHOD = _str(
    "How the employee is paid.", enum=["Cheque", "Electronically", "Manual"]
)
_V2_SALARY_STATUS = _str("Salary record status.", enum=["Active", "Pending", "History"])
_V2_PAYMENT_TYPE = _str("Salaried or paid by the hour.", enum=["Salary", "Hourly"])


def _payroll_v2_caps(region: str, label: str, extra: dict) -> list:
    """Capabilities shared by the UK and NZ Payroll APIs."""

    def cid(verb: str, noun: str) -> str:
        return f"xero.{verb}_payroll_{region}_{noun}"

    def ref(noun: str, what: str) -> dict:
        return _pay_ref(region, noun, what)

    employee = ref("employees", "The employee")
    calendar = ref("pay_run_calendars", "Pay calendar")
    earnings_rate = ref("earnings_rates", "Earnings rate")
    leave_type = ref("leave_types", "Leave type")
    timesheet = ref("timesheets", "The timesheet")
    line = _str(f"The timesheet line ID, from xero.get_payroll_{region}_timesheet.")
    leave = ref("employee_leave", "The leave record")
    template = _str(
        f"The earnings template ID, from xero.get_payroll_{region}_pay_template."
    )
    salary = ref("salary_and_wages", "The salary and wages record")
    pay_run = ref("pay_runs", "The pay run")
    payslip = ref("payslips", "The payslip")
    emp = {"employee_id": employee}
    employee_props = {
        "title": _str("Title, for example Mr or Ms."),
        "first_name": _str("Employee's legal first name."),
        "last_name": _str("Employee's legal last name."),
        "date_of_birth": _date("Date of birth, YYYY-MM-DD."),
        "gender": _str("Gender for tax reporting.", enum=["M", "F"]),
        "email": _str("Email address."),
        "phone_number": _str("Employee's home or work phone number."),
        "start_date": _date("Employment start date, YYYY-MM-DD."),
        "end_date": _date("Employment end date, YYYY-MM-DD."),
        "payroll_calendar_id": calendar,
        "address_line1": _str("Home address first line."),
        "address_line2": _str("Home address second line."),
        "city": _str("Home address town or city."),
        "post_code": _str("Home address postcode."),
        "country_name": _str("Home address country."),
        **extra["employee"],
        **_PAYROLL_WRITE_KEY,
    }
    leave_props = {
        "leave_type_id": leave_type,
        "description": _str("Description of the leave."),
        "start_date": _date("First day of leave, YYYY-MM-DD."),
        "end_date": _date("Last day of leave, YYYY-MM-DD."),
        "periods": _rows_of(
            "Units of leave in each pay period.",
            {
                "period_start_date": _date("Pay period start, YYYY-MM-DD."),
                "period_end_date": _date("Pay period end, YYYY-MM-DD."),
                "number_of_units": _num("Units of leave, such as hours."),
                "period_status": _str(
                    "Approved, or Completed once paid in a pay run.",
                    enum=["Approved", "Completed"],
                ),
            },
        ),
        **_PAYROLL_WRITE_KEY,
    }
    leave_required = [
        "employee_id",
        "leave_type_id",
        "description",
        "start_date",
        "end_date",
    ]
    template_props = {
        "earnings_rate_id": earnings_rate,
        "rate_per_unit": _num("Pay rate per unit for this template line."),
        "number_of_units": _num("Units per pay period."),
        "fixed_amount": _num("Fixed amount per pay period."),
        "name": _str("Name shown on the payslip."),
    }
    line_props = {
        "date": _date("Day worked, YYYY-MM-DD."),
        "earnings_rate_id": earnings_rate,
        "tracking_item_id": _str(
            f"Tracking option ID, from xero.get_payroll_{region}_tracking_categories."
        ),
        "number_of_units": _num("Units worked, such as hours."),
    }
    salary_props = {
        "earnings_rate_id": earnings_rate,
        "number_of_units_per_week": _num("Hours worked per week."),
        "rate_per_unit": _num("Hourly rate, for hourly pay."),
        "number_of_units_per_day": _num("Hours worked per day."),
        "effective_from": _date("Date the record applies from, YYYY-MM-DD."),
        "annual_salary": _num(
            "Yearly salary in the payroll currency, for salaried pay."
        ),
        "status": _V2_SALARY_STATUS,
        "payment_type": _V2_PAYMENT_TYPE,
        **extra["salary"],
        **_PAYROLL_WRITE_KEY,
    }
    salary_required = [
        "employee_id",
        "earnings_rate_id",
        "number_of_units_per_week",
        "effective_from",
        "annual_salary",
        "status",
        "payment_type",
        *extra["salary_required"],
    ]

    def settings(
        noun: str,
        what: str,
        props: dict,
        required: list,
        list_props: dict | None = None,
    ) -> list:
        one = noun[:-1]
        return [
            _cap(
                cid("list", noun),
                f"List {label} payroll {what}s",
                _PAY_SET_R,
                {"page": _PAYROLL_PAGE, **(list_props or {})},
            ),
            _cap(
                cid("get", one),
                f"Fetch a {label} payroll {what} by ID",
                _PAY_SET_R,
                {f"{one}_id": ref(noun, f"The {what}")},
                [f"{one}_id"],
            ),
            _cap(
                cid("create", one),
                f"Create a {label} payroll {what}",
                _PAY_SET_W,
                {**props, **_PAYROLL_WRITE_KEY},
                required,
                destructive=True,
            ),
        ]

    caps = [
        _cap(
            cid("list", "employees"),
            f"List {label} payroll employees",
            _PAY_EMP_R,
            {
                "page": _PAYROLL_PAGE,
                "filter": _str(
                    "Filter, for example firstName==John or lastName==Smith."
                ),
            },
        ),
        _cap(
            cid("get", "employee"),
            f"Fetch a {label} payroll employee",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("create", "employee"),
            f"Add an employee to {label} payroll",
            _PAY_EMP_W,
            employee_props,
            extra["employee_required"],
            destructive=True,
        ),
        _cap(
            cid("update", "employee"),
            f"Replace a {label} payroll employee's details. Send every required field",
            _PAY_EMP_W,
            {**emp, **employee_props},
            ["employee_id", *extra["employee_required"]],
            destructive=True,
        ),
        _cap(
            cid("create", "employment"),
            f"Start employment for a {label} payroll employee",
            _PAY_EMP_W,
            {
                **emp,
                "payroll_calendar_id": calendar,
                **extra["employment"],
                **_PAYROLL_WRITE_KEY,
            },
            ["employee_id", "payroll_calendar_id", *extra["employment_required"]],
            destructive=True,
        ),
        _cap(
            cid("get", "employee_tax"),
            f"Fetch a {label} employee's tax details",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("list", "employee_leave"),
            f"List a {label} employee's leave",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("create", "employee_leave"),
            f"Record leave for a {label} employee",
            _PAY_EMP_W,
            {**emp, **leave_props},
            leave_required,
            destructive=True,
        ),
        _cap(
            cid("update", "employee_leave"),
            f"Replace a {label} employee's leave record",
            _PAY_EMP_W,
            {**emp, "leave_id": leave, **leave_props},
            [*leave_required, "leave_id"],
            destructive=True,
        ),
        _cap(
            cid("delete", "employee_leave"),
            f"Delete a {label} employee's leave record",
            _PAY_EMP_W,
            {**emp, "leave_id": leave},
            ["employee_id", "leave_id"],
            destructive=True,
        ),
        _cap(
            cid("list", "leave_balances"),
            f"List a {label} employee's leave balances",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("list", "leave_periods"),
            f"List a {label} employee's pay periods for booking leave",
            _PAY_EMP_R,
            {
                **emp,
                "start_date": _date("Range start, YYYY-MM-DD."),
                "end_date": _date("Range end, YYYY-MM-DD."),
            },
            ["employee_id", "start_date", "end_date"],
        ),
        _cap(
            cid("list", "employee_leave_types"),
            f"List the leave types set up for a {label} employee",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("create", "employee_leave_type"),
            f"Set up a leave type for a {label} employee",
            _PAY_EMP_W,
            {
                **emp,
                "leave_type_id": leave_type,
                "schedule_of_accrual": _str(
                    "When leave accrues.", enum=extra["schedule_of_accrual"]
                ),
                "maximum_to_accrue": _num("Most leave the employee can hold."),
                "opening_balance": _num("Starting leave balance."),
                "rate_accrued_hourly": _num("Leave accrued per hour worked."),
                "schedule_of_accrual_date": _date(
                    "Accrual anniversary date, YYYY-MM-DD."
                ),
                **extra["employee_leave_type"],
                **_PAYROLL_WRITE_KEY,
            },
            ["employee_id", "leave_type_id", "schedule_of_accrual"],
            destructive=True,
        ),
        _cap(
            cid("get", "payment_method"),
            f"Fetch how a {label} employee is paid",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("create", "payment_method"),
            f"Set how a {label} employee is paid and to which bank accounts",
            _PAY_EMP_W,
            {
                **emp,
                "payment_method": _V2_PAYMENT_METHOD,
                "bank_accounts": _rows_of(
                    "Bank accounts to pay into.",
                    {
                        "account_name": _str("Name on the bank account."),
                        "account_number": _str("Bank account number."),
                        "sort_code": _str("Sort code or bank and branch number."),
                        **extra["bank_account"],
                    },
                    ["account_name", "account_number", "sort_code"],
                ),
                **_PAYROLL_WRITE_KEY,
            },
            ["employee_id", "payment_method"],
            destructive=True,
        ),
        _cap(
            cid("get", "pay_template"),
            f"Fetch a {label} employee's pay template",
            _PAY_EMP_R,
            emp,
            ["employee_id"],
        ),
        _cap(
            cid("create", "earnings_template"),
            f"Add an earnings line to a {label} employee's pay template",
            _PAY_EMP_W,
            {**emp, **template_props, **_PAYROLL_WRITE_KEY},
            ["employee_id", "earnings_rate_id"],
            destructive=True,
        ),
        _cap(
            cid("update", "earnings_template"),
            f"Change an earnings line on a {label} employee's pay template",
            _PAY_EMP_W,
            {
                **emp,
                "pay_template_earning_id": template,
                **template_props,
                **_PAYROLL_WRITE_KEY,
            },
            ["employee_id", "pay_template_earning_id", "earnings_rate_id"],
            destructive=True,
        ),
        _cap(
            cid("delete", "earnings_template"),
            f"Remove an earnings line from a {label} employee's pay template",
            _PAY_EMP_W,
            {**emp, "pay_template_earning_id": template},
            ["employee_id", "pay_template_earning_id"],
            destructive=True,
        ),
        _cap(
            cid("create", "earnings_templates"),
            f"Add several earnings lines to a {label} employee's pay template",
            _PAY_EMP_W,
            {
                **emp,
                "earnings_templates": {
                    **_rows_of(
                        "Earnings lines to add.", template_props, ["earnings_rate_id"]
                    ),
                    "minItems": 1,
                },
                **_PAYROLL_WRITE_KEY,
            },
            ["employee_id", "earnings_templates"],
            destructive=True,
        ),
        _cap(
            cid("list", "timesheets"),
            f"List {label} payroll timesheets",
            _PAY_TS_R,
            {
                "page": _PAYROLL_PAGE,
                "filter": _str(
                    "Filter, for example employeeId=={id} or payrollCalendarId=={id}."
                ),
                "status": _str(
                    "Timesheet status.", enum=["Draft", "Approved", "Completed"]
                ),
                "start_date": _date(
                    "Only timesheets starting on or after this date, YYYY-MM-DD."
                ),
                "end_date": _date(
                    "Only timesheets ending on or before this date, YYYY-MM-DD."
                ),
                "sort": _str("Sort order, for example startDate."),
            },
        ),
        _cap(
            cid("get", "timesheet"),
            f"Fetch a {label} payroll timesheet",
            _PAY_TS_R,
            {"timesheet_id": timesheet},
            ["timesheet_id"],
        ),
        _cap(
            cid("create", "timesheet"),
            f"Create a draft {label} payroll timesheet",
            _PAY_TS_W,
            {
                "payroll_calendar_id": calendar,
                "employee_id": employee,
                "start_date": _date("Period start, YYYY-MM-DD."),
                "end_date": _date("Period end, YYYY-MM-DD."),
                "timesheet_lines": _rows_of(
                    "Hours worked, one line per day and earnings rate.",
                    line_props,
                    ["date", "earnings_rate_id", "number_of_units"],
                ),
                **_PAYROLL_WRITE_KEY,
            },
            ["payroll_calendar_id", "employee_id", "start_date", "end_date"],
            destructive=True,
        ),
        _cap(
            cid("delete", "timesheet"),
            f"Delete a {label} payroll timesheet",
            _PAY_TS_W,
            {"timesheet_id": timesheet},
            ["timesheet_id"],
            destructive=True,
        ),
        _cap(
            cid("approve", "timesheet"),
            f"Approve a {label} payroll timesheet",
            _PAY_TS_W,
            {"timesheet_id": timesheet, **_PAYROLL_WRITE_KEY},
            ["timesheet_id"],
            destructive=True,
        ),
        _cap(
            cid("revert", "timesheet"),
            f"Move an approved {label} payroll timesheet back to draft",
            _PAY_TS_W,
            {"timesheet_id": timesheet, **_PAYROLL_WRITE_KEY},
            ["timesheet_id"],
            destructive=True,
        ),
        _cap(
            cid("create", "timesheet_line"),
            f"Add a line to a {label} payroll timesheet",
            _PAY_TS_W,
            {"timesheet_id": timesheet, **line_props, **_PAYROLL_WRITE_KEY},
            ["timesheet_id", "date", "earnings_rate_id", "number_of_units"],
            destructive=True,
        ),
        _cap(
            cid("update", "timesheet_line"),
            f"Change a line on a {label} payroll timesheet",
            _PAY_TS_W,
            {
                "timesheet_id": timesheet,
                "timesheet_line_id": line,
                **line_props,
                **_PAYROLL_WRITE_KEY,
            },
            [
                "timesheet_id",
                "timesheet_line_id",
                "date",
                "earnings_rate_id",
                "number_of_units",
            ],
            destructive=True,
        ),
        _cap(
            cid("delete", "timesheet_line"),
            f"Delete a line from a {label} payroll timesheet",
            _PAY_TS_W,
            {"timesheet_id": timesheet, "timesheet_line_id": line},
            ["timesheet_id", "timesheet_line_id"],
            destructive=True,
        ),
        _cap(
            cid("list", "salary_and_wages"),
            f"List a {label} employee's salary and wage records",
            _PAY_EMP_R,
            {**emp, "page": _PAYROLL_PAGE},
            ["employee_id"],
        ),
        _cap(
            cid("get", "salary_and_wage"),
            f"Fetch a {label} employee's salary and wage record",
            _PAY_EMP_R,
            {**emp, "salary_and_wages_id": salary},
            ["employee_id", "salary_and_wages_id"],
        ),
        _cap(
            cid("create", "salary_and_wage"),
            f"Add a salary or hourly wage record for a {label} employee",
            _PAY_EMP_W,
            {**emp, **salary_props},
            salary_required,
            destructive=True,
        ),
        _cap(
            cid("update", "salary_and_wage"),
            f"Replace a {label} employee's salary and wage record",
            _PAY_EMP_W,
            {**emp, "salary_and_wages_id": salary, **salary_props},
            [*salary_required, "salary_and_wages_id"],
            destructive=True,
        ),
        _cap(
            cid("delete", "salary_and_wage"),
            f"Delete a {label} employee's salary and wage record",
            _PAY_EMP_W,
            {**emp, "salary_and_wages_id": salary},
            ["employee_id", "salary_and_wages_id"],
            destructive=True,
        ),
        _cap(
            cid("list", "pay_runs"),
            f"List {label} pay runs",
            _PAY_RUN_R,
            {
                "page": _PAYROLL_PAGE,
                "status": _str("Pay run status.", enum=["Draft", "Posted"]),
            },
        ),
        _cap(
            cid("get", "pay_run"),
            f"Fetch a {label} pay run",
            _PAY_RUN_R,
            {"pay_run_id": pay_run},
            ["pay_run_id"],
        ),
        _cap(
            cid("list", "payslips"),
            f"List the payslips in a {label} pay run",
            _PAY_SLIP_R,
            {"pay_run_id": pay_run, "page": _PAYROLL_PAGE},
            ["pay_run_id"],
        ),
        _cap(
            cid("get", "payslip"),
            f"Fetch a {label} payslip with all its lines",
            _PAY_SLIP_R,
            {"payslip_id": payslip},
            ["payslip_id"],
        ),
        _cap(
            cid("get", "settings"),
            f"Fetch {label} payroll account settings",
            _PAY_SET_R,
        ),
        _cap(
            cid("get", "tracking_categories"),
            f"Fetch the tracking categories {label} payroll uses",
            _PAY_SET_R,
        ),
    ]
    caps += settings(
        "deductions",
        "deduction",
        {
            "deduction_name": _str("Name shown on payslips."),
            "deduction_category": _str(
                "How the deduction is treated for tax and reporting.",
                enum=extra["deduction_categories"],
            ),
            "liability_account_id": _V2_ACCOUNT,
            "standard_amount": _num("Default amount."),
            "current_record": _CURRENT,
            **extra["deduction"],
        },
        extra["deduction_required"],
    )
    caps += settings(
        "earnings_rates",
        "earnings rate",
        {
            "name": _str("Earnings rate name."),
            "earnings_type": _str(
                "Kind of earnings; sets how they are taxed and reported.",
                enum=extra["earnings_types"],
            ),
            "rate_type": _V2_RATE_TYPE,
            "type_of_units": _str("Unit name, for example hours."),
            "expense_account_id": _V2_ACCOUNT,
            "rate_per_unit": _num("Rate per unit, for RatePerUnit rates."),
            "multiple_of_ordinary_earnings_rate": _num(
                "Multiple of the ordinary rate."
            ),
            "fixed_amount": _num("Fixed amount, for FixedAmount rates."),
            "current_record": _CURRENT,
        },
        ["name", "earnings_type", "rate_type", "type_of_units", "expense_account_id"],
    )
    caps += settings(
        "leave_types",
        "leave type",
        {
            "name": _str("Leave type name."),
            "is_paid_leave": _bool("Whether the leave is paid."),
            "show_on_payslip": _bool("Whether the balance shows on payslips."),
            "is_active": _bool("Whether the leave type can be used."),
            **extra["leave_type"],
        },
        ["name", "is_paid_leave", "show_on_payslip"],
        {"active_only": _bool("Only return leave types that are active.")},
    )
    caps += settings(
        "reimbursements",
        "reimbursement",
        {
            "name": _str("Reimbursement name."),
            "account_id": _V2_ACCOUNT,
            "current_record": _CURRENT,
            **extra["reimbursement"],
        },
        ["name", "account_id"],
    )
    caps += settings(
        "pay_run_calendars",
        "pay calendar",
        {
            "name": _str("Calendar name."),
            "calendar_type": _str(
                "How often pay runs happen.", enum=_V2_CALENDAR_TYPES[region]
            ),
            "period_start_date": _date("First period start date, YYYY-MM-DD."),
            "payment_date": _date("First payment date, YYYY-MM-DD."),
        },
        ["name", "calendar_type", "period_start_date", "payment_date"],
    )
    return caps


_UK_NI = _str(
    "NI category letter, for example A.",
    enum=[
        "A",
        "B",
        "C",
        "F",
        "H",
        "I",
        "J",
        "L",
        "M",
        "S",
        "V",
        "X",
        "Z",
        "D",
        "E",
        "K",
        "N",
    ],
)
_UK_NI_CATEGORIES = _rows_of(
    "National Insurance categories, each with the workplace postcode.",
    {
        "ni_category": _UK_NI,
        "workplace_postcode": _str("Postcode of the workplace."),
        "start_date": _date("Date the category applies from, YYYY-MM-DD."),
        "date_first_employed_as_civilian": _date(
            "For veterans, first civilian job date."
        ),
    },
    ["ni_category", "workplace_postcode"],
)
_UK_CONTRACTS = _rows_of(
    "Employment contracts.",
    {
        "start_date": _date("Contract start date, YYYY-MM-DD."),
        "employment_status": _str(
            "Status under UK employment law.",
            enum=["Employee", "Worker", "Unspecified", "OffPayrollWorker"],
        ),
        "contract_type": _str(
            "Hours basis of the contract.",
            enum=["FullTime", "PartTime", "ZeroHour", "Unspecified"],
        ),
        "is_fixed_term": _bool("Whether the contract is fixed term."),
        "fixed_term_end_date": _date("Fixed term end date, YYYY-MM-DD."),
    },
    ["start_date", "employment_status", "contract_type"],
)
_NZ_ENGAGEMENT = _str("Engagement type, for example Permanent or FixedTerm.")
_NZ_EXTRA = {
    "employee": {
        "address_suburb": _str("Home address suburb."),
        "job_title": _str("Employee's role, for example Accountant."),
        "engagement_type": _NZ_ENGAGEMENT,
        "fixed_term_end_date": _date("Fixed term end date, YYYY-MM-DD."),
    },
    "employee_required": [
        "first_name",
        "last_name",
        "date_of_birth",
        "address_line1",
        "city",
        "post_code",
    ],
    "employment": {
        "start_date": _date("Employment start date, YYYY-MM-DD."),
        "engagement_type": _NZ_ENGAGEMENT,
        "fixed_term_end_date": _date("Fixed term end date, YYYY-MM-DD."),
    },
    "employment_required": ["start_date", "engagement_type"],
    "schedule_of_accrual": [
        "AnnuallyAfter6Months",
        "OnAnniversaryDate",
        "PercentageOfGrossEarnings",
        "NoAccruals",
    ],
    "employee_leave_type": {
        "units_accrued_annually": _num("Units accrued each year."),
        "type_of_units_to_accrue": _str("Unit leave accrues in, for example Hours."),
        "opening_balance_type_of_units": _str("Unit of the opening balance."),
        "percentage_of_gross_earnings": _num(
            "Accrual as a percentage of gross earnings."
        ),
        "include_holiday_pay_every_pay": _bool("Whether holiday pay is paid each pay."),
        "show_annual_leave_in_advance": _bool("Whether leave in advance is shown."),
        "annual_leave_total_amount_paid": _num("Leave already paid this year."),
    },
    "bank_account": {
        "particulars": _str("Particulars on the payee statement."),
        "code": _str("Code on the payee statement."),
        "reference": _str("Reference on the payee statement."),
        "dollar_amount": _num("Fixed amount paid to this account."),
        "calculation_type": _str(
            "Fixed amount, or the rest of the pay.", enum=["FixedAmount", "Balance"]
        ),
    },
    "salary": {
        "days_per_week": _num("Days worked per week."),
        "work_pattern_type": _str(
            "How hours are set.", enum=["DaysAndHours", "RegularWeek"]
        ),
    },
    "salary_required": ["number_of_units_per_day"],
    "deduction_categories": [
        "PayrollGiving",
        "KiwiSaverVoluntaryContributions",
        "Superannuation",
        "NzOther",
    ],
    "deduction": {},
    "deduction_required": [
        "deduction_name",
        "deduction_category",
        "liability_account_id",
    ],
    "earnings_types": [
        "Allowance",
        "Backpay",
        "Bonus",
        "Commission",
        "DiscretionaryPayments",
        "HolidayPay",
        "LumpSum",
        "OtherEarnings",
        "OtherGrossEarnings",
        "OvertimeEarnings",
        "RegularEarnings",
        "SalarySacrificeForKiwiSaver",
        "Tips(Direct)",
        "Tips(Non-Direct)",
        "WithholdingIncome",
    ],
    "leave_type": {
        "type_of_units": _str("Unit leave is taken in, for example Hours."),
        "type_of_units_to_accrue": _str("Unit leave accrues in."),
    },
    "reimbursement": {
        "reimbursement_category": _str(
            "GST treatment.", enum=["GST", "NoGST", "GSTInclusive"]
        ),
        "calculation_type": _str(
            "How the amount is set.", enum=["Unknown", "FixedAmount", "RatePerUnit"]
        ),
        "standard_amount": _str("Default amount."),
        "standard_type_of_units": _str(
            "Unit for rate based amounts.", enum=["Hours", "km"]
        ),
        "standard_rate_per_unit": _num("Default rate per unit."),
    },
}
_UK_EXTRA = {
    "employee": {
        "national_insurance_number": _str("NI number, for example QQ123456C."),
        "is_off_payroll_worker": _bool("Whether they are an off payroll worker."),
        "ni_categories": _UK_NI_CATEGORIES,
        "contracts": _UK_CONTRACTS,
    },
    "employee_required": [
        "title",
        "first_name",
        "last_name",
        "date_of_birth",
        "gender",
        "address_line1",
        "city",
        "post_code",
    ],
    "employment": {
        "start_date": _date("Employment start date, YYYY-MM-DD."),
        "employee_number": _str("Payroll number for the employee."),
        "ni_categories": _UK_NI_CATEGORIES,
        "contracts": _UK_CONTRACTS,
    },
    "employment_required": ["start_date", "employee_number", "ni_categories"],
    "schedule_of_accrual": [
        "BeginningOfCalendarYear",
        "OnAnniversaryDate",
        "EachPayPeriod",
        "OnHourWorked",
    ],
    "employee_leave_type": {"hours_accrued_annually": _num("Hours accrued each year.")},
    "bank_account": {},
    "salary": {},
    "salary_required": [],
    "deduction_categories": [
        "CapitalContributions",
        "ChildCareVoucher",
        "MakingGood",
        "PostgraduateLoanDeductions",
        "PrivateUsePayments",
        "SalarySacrifice",
        "StakeholderPension",
        "StakeholderPensionPostTax",
        "StudentLoanDeductions",
        "UkOther",
    ],
    "deduction": {
        "calculation_type": _str(
            "Fixed amount or percentage of gross.",
            enum=["FixedAmount", "PercentageOfGross"],
        ),
        "percentage": _num("Percentage of gross pay."),
        "reduces_super_liability": _bool("Whether it reduces the pension liability."),
        "reduces_tax_liability": _bool("Whether it reduces tax."),
        "subject_to_nic": _bool("Whether NI is charged on it."),
        "subject_to_tax": _bool("Whether it is taxed."),
        "is_reduced_by_basic_rate": _bool("Whether relief at source applies."),
        "apply_to_pension_calculations": _bool("Whether it changes pensionable pay."),
        "is_calculating_on_qualifying_earnings": _bool(
            "Whether based on qualifying earnings."
        ),
        "is_pension": _bool("Whether this deduction is a pension."),
    },
    "deduction_required": ["deduction_name", "liability_account_id"],
    "earnings_types": [
        "Allowance",
        "BackPay",
        "Bonus",
        "Commission",
        "LumpSum",
        "OtherEarnings",
        "OvertimeEarnings",
        "RegularEarnings",
        "StatutoryAdoptionPay",
        "StatutoryAdoptionPayNonPensionable",
        "StatutoryBereavementPay",
        "StatutoryMaternityPay",
        "StatutoryMaternityPayNonPensionable",
        "StatutoryPaternityPay",
        "StatutoryPaternityPayNonPensionable",
        "StatutoryParentalBereavementPayNonPensionable",
        "StatutorySharedParentalPay",
        "StatutorySharedParentalPayNonPensionable",
        "StatutorySickPay",
        "StatutorySickPayNonPensionable",
        "TipsNonDirect",
        "TipsDirect",
        "TerminationPay",
        "StatutoryNeonatalCarePay",
        "StatutoryNeonatalCarePayNonPensionable",
        "StatutoryBereavementPayNorthernIreland",
    ],
    "leave_type": {
        "is_statutory_leave": _bool("Whether this is a statutory leave type.")
    },
    "reimbursement": {},
}

_UK_EMPLOYEE = _pay_ref("uk", "employees", "The employee")
_UK_OPENING_PROPS = {
    "employee_id": _UK_EMPLOYEE,
    "statutory_adoption_pay": _num("Statutory adoption pay so far this tax year."),
    "statutory_maternity_pay": _num("Statutory maternity pay so far this tax year."),
    "statutory_paternity_pay": _num("Statutory paternity pay so far this tax year."),
    "statutory_shared_parental_pay": _num("Shared parental pay so far this tax year."),
    "statutory_sick_pay": _num("Statutory sick pay so far this tax year."),
    "prior_employee_number": _num("Payroll number in the previous payroll system."),
    **_PAYROLL_WRITE_KEY,
}
_UK_SICK_REF = _str(
    "The sick leave ID, from xero.list_payroll_uk_statutory_leaves (statutory_leave_id)."
)
_UK_BENEFIT_REF = _pay_ref("uk", "benefits", "The benefit")
_UK_EARNINGS_ORDER_REF = _pay_ref("uk", "earnings_orders", "The earnings order")

_PAYROLL_UK = _payroll_v2_caps("uk", "UK", _UK_EXTRA) + [
    _cap(
        "xero.get_payroll_uk_opening_balances",
        "Fetch a UK employee's statutory pay opening balances",
        _PAY_EMP_R,
        {"employee_id": _UK_EMPLOYEE},
        ["employee_id"],
    ),
    _cap(
        "xero.create_payroll_uk_opening_balances",
        "Set a UK employee's statutory pay opening balances",
        _PAY_EMP_W,
        _UK_OPENING_PROPS,
        ["employee_id"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_uk_opening_balances",
        "Change a UK employee's statutory pay opening balances",
        _PAY_EMP_W,
        _UK_OPENING_PROPS,
        ["employee_id"],
        destructive=True,
    ),
    _cap(
        "xero.get_payroll_uk_employee_leave",
        "Fetch one leave record for a UK employee",
        _PAY_EMP_R,
        {
            "employee_id": _UK_EMPLOYEE,
            "leave_id": _pay_ref("uk", "employee_leave", "The leave record"),
        },
        ["employee_id", "leave_id"],
    ),
    _cap(
        "xero.get_payroll_uk_statutory_leave_balance",
        "Fetch a UK employee's statutory leave balance",
        _PAY_EMP_R,
        {
            "employee_id": _UK_EMPLOYEE,
            "leave_type": _str(
                "Statutory leave type.",
                enum=["Sick", "Adoption", "Maternity", "Paternity", "Sharedparental"],
            ),
            "as_of_date": _date("Balance date, YYYY-MM-DD. Defaults to today."),
        },
        ["employee_id"],
    ),
    _cap(
        "xero.list_payroll_uk_statutory_leaves",
        "List a UK employee's statutory leave, such as sick or maternity leave",
        _PAY_SET_R,
        {
            "employee_id": _UK_EMPLOYEE,
            "active_only": _bool("Only return leave that is still in progress."),
        },
        ["employee_id"],
    ),
    _cap(
        "xero.create_payroll_uk_statutory_sick_leave",
        "Record statutory sick leave for a UK employee",
        _PAY_SET_W,
        {
            "employee_id": _UK_EMPLOYEE,
            "leave_type_id": _pay_ref("uk", "leave_types", "Sick leave type"),
            "start_date": _date("First day of sickness, YYYY-MM-DD."),
            "end_date": _date("Last day of sickness, YYYY-MM-DD."),
            "work_pattern": {
                "type": "array",
                "description": "Days the employee normally works, for example Monday.",
                "items": {
                    "type": "string",
                    "enum": [
                        "Monday",
                        "Tuesday",
                        "Wednesday",
                        "Thursday",
                        "Friday",
                        "Saturday",
                        "Sunday",
                    ],
                },
            },
            "is_pregnancy_related": _bool("Whether the sickness is pregnancy related."),
            "sufficient_notice": _bool("Whether the employee gave enough notice."),
            **_PAYROLL_WRITE_KEY,
        },
        [
            "employee_id",
            "leave_type_id",
            "start_date",
            "end_date",
            "work_pattern",
            "is_pregnancy_related",
            "sufficient_notice",
        ],
        destructive=True,
    ),
    _cap(
        "xero.get_payroll_uk_statutory_sick_leave",
        "Fetch a UK statutory sick leave record and entitlement",
        _PAY_SET_R,
        {"statutory_sick_leave_id": _UK_SICK_REF},
        ["statutory_sick_leave_id"],
    ),
    _cap(
        "xero.list_payroll_uk_benefits",
        "List UK payroll benefits such as pensions",
        _PAY_SET_R,
        {"page": _PAYROLL_PAGE},
    ),
    _cap(
        "xero.get_payroll_uk_benefit",
        "Fetch a UK payroll benefit by ID",
        _PAY_SET_R,
        {"benefit_id": _UK_BENEFIT_REF},
        ["benefit_id"],
    ),
    _cap(
        "xero.create_payroll_uk_benefit",
        "Create a UK payroll benefit such as a pension scheme",
        _PAY_SET_W,
        {
            "name": _str("Benefit name."),
            "category": _str("Benefit category.", enum=["StakeholderPension", "Other"]),
            "liability_account_id": _V2_ACCOUNT,
            "expense_account_id": _V2_ACCOUNT,
            "calculation_type": _str(
                "Fixed amount or percentage of gross.",
                enum=["FixedAmount", "PercentageOfGross"],
            ),
            "percentage": _num("Percentage of gross pay. Send 0 for fixed amounts."),
            "standard_amount": _num("Default amount."),
            "subject_to_nic": _bool("Whether NI is charged on it."),
            "subject_to_pension": _bool("Whether it counts as pensionable pay."),
            "subject_to_tax": _bool("Whether it is taxed."),
            "is_calculating_on_qualifying_earnings": _bool(
                "Whether based on qualifying earnings."
            ),
            "show_balance_to_employee": _bool("Whether payslips show the balance."),
            "current_record": _CURRENT,
            **_PAYROLL_WRITE_KEY,
        },
        [
            "name",
            "category",
            "liability_account_id",
            "expense_account_id",
            "calculation_type",
            "percentage",
        ],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_uk_earnings_orders",
        "List UK earnings orders such as attachment of earnings",
        _PAY_SET_R,
        {"page": _PAYROLL_PAGE},
    ),
    _cap(
        "xero.get_payroll_uk_earnings_order",
        "Fetch a UK earnings order by ID",
        _PAY_SET_R,
        {"earnings_order_id": _UK_EARNINGS_ORDER_REF},
        ["earnings_order_id"],
    ),
]

_NZ_EMPLOYEE = _pay_ref("nz", "employees", "The employee")
_NZ_EMP = {"employee_id": _NZ_EMPLOYEE}
_NZ_PATTERN_REF = _str(
    "The working pattern ID, from xero.list_payroll_nz_working_patterns."
)
_NZ_LINE_PROPS = {
    "earnings_line_id": _str("Existing line ID, from xero.get_payroll_nz_payslip."),
    "earnings_rate_id": _pay_ref("nz", "earnings_rates", "Earnings rate"),
    "rate_per_unit": _num("Pay rate per unit in NZD for this line."),
    "number_of_units": _num("Units, such as hours."),
    "fixed_amount": _num("Fixed amount in NZD, used instead of rate times units."),
    "amount": _num("Line amount."),
}
_NZ_PAYSLIP_LINE_ID = "Existing type ID, from xero.get_payroll_nz_payslip."

_PAYROLL_NZ = _payroll_v2_caps("nz", "NZ", _NZ_EXTRA) + [
    _cap(
        "xero.update_payroll_nz_employee_tax",
        "Update a NZ employee's tax code, KiwiSaver and student loan details",
        _PAY_EMP_W,
        {
            **_NZ_EMP,
            "ird_number": _str("Employee's IRD number, 8 or 9 digits."),
            "tax_code": _str("Tax code, for example M or ME."),
            "special_tax_rate_percentage": _num("Special tax rate, for STC codes."),
            "has_special_student_loan_rate": _bool(
                "Whether a special loan rate applies."
            ),
            "special_student_loan_rate_percentage": _num("Special student loan rate."),
            "is_eligible_for_kiwi_saver": _bool("Whether eligible for KiwiSaver."),
            "esct_rate_percentage": _num("ESCT rate."),
            "kiwi_saver_contributions": _str(
                "KiwiSaver status, for example MakeContributions or OptOut."
            ),
            "kiwi_saver_employee_contribution_rate_percentage": _num(
                "Employee KiwiSaver rate."
            ),
            "kiwi_saver_employer_contribution_rate_percentage": _num(
                "Employer KiwiSaver rate."
            ),
            "kiwi_saver_opt_out_date": _date("KiwiSaver opt out date, YYYY-MM-DD."),
            "has_student_loan_balance": _bool(
                "Whether they have a student loan balance."
            ),
            "student_loan_balance": _num("Student loan balance owed, in NZD."),
            "student_loan_as_at": _date(
                "Date of the student loan balance, YYYY-MM-DD."
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["employee_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_nz_opening_balances",
        "List a NZ employee's opening balances",
        _PAY_EMP_R,
        _NZ_EMP,
        ["employee_id"],
    ),
    _cap(
        "xero.create_payroll_nz_opening_balances",
        "Set a NZ employee's opening balances for earlier pay periods",
        _PAY_EMP_W,
        {
            **_NZ_EMP,
            "opening_balances": {
                **_rows_of(
                    "One entry per earlier period.",
                    {
                        "period_end_date": _date("Period end date, YYYY-MM-DD."),
                        "days_paid": _int("Days paid in the period.", minimum=0),
                        "unpaid_weeks": _int("Unpaid weeks in the period.", minimum=0),
                        "gross_earnings": _num("Gross earnings in the period."),
                    },
                ),
                "minItems": 1,
            },
            **_PAYROLL_WRITE_KEY,
        },
        ["employee_id", "opening_balances"],
        destructive=True,
    ),
    _cap(
        "xero.create_payroll_nz_leave_setup",
        "Set up holiday pay and sick leave balances for a new NZ employee",
        _PAY_EMP_W,
        {
            **_NZ_EMP,
            "include_holiday_pay": _bool("Whether holiday pay is paid with each pay."),
            "holiday_pay_opening_balance": _num(
                "Holiday pay owed in NZD from before Xero payroll."
            ),
            "annual_leave_opening_balance": _num(
                "Annual leave carried in from before Xero payroll."
            ),
            "negative_annual_leave_balance_paid_amount": _num(
                "Amount paid on a negative leave balance."
            ),
            "sick_leave_to_accrue_annually": _num(
                "Sick leave hours accrued each year."
            ),
            "sick_leave_maximum_to_accrue": _num(
                "Most sick leave hours that can be held."
            ),
            "sick_leave_opening_balance": _num(
                "Sick leave hours carried in from before Xero payroll."
            ),
            "sick_leave_schedule_of_accrual": _str("When sick leave accrues."),
            "sick_leave_anniversary_date": _date("Sick leave anniversary, YYYY-MM-DD."),
            "annual_leave_anniversary_date": _date(
                "Annual leave anniversary, YYYY-MM-DD."
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["employee_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_nz_statutory_deductions",
        "List NZ statutory deductions such as child support",
        _PAY_SET_R,
        {"page": _PAYROLL_PAGE},
    ),
    _cap(
        "xero.get_payroll_nz_statutory_deduction",
        "Fetch a NZ statutory deduction by ID",
        _PAY_SET_R,
        {
            "statutory_deduction_id": _pay_ref(
                "nz", "statutory_deductions", "The statutory deduction"
            )
        },
        ["statutory_deduction_id"],
    ),
    _cap(
        "xero.list_payroll_nz_superannuations",
        "List NZ superannuation schemes such as KiwiSaver",
        _PAY_SET_R,
        {"page": _PAYROLL_PAGE},
    ),
    _cap(
        "xero.get_payroll_nz_superannuation",
        "Fetch a NZ superannuation scheme by ID",
        _PAY_SET_R,
        {"superannuation_id": _pay_ref("nz", "superannuations", "The scheme")},
        ["superannuation_id"],
    ),
    _cap(
        "xero.create_payroll_nz_superannuation",
        "Create a NZ superannuation scheme",
        _PAY_SET_W,
        {
            "name": _str("Scheme name."),
            "category": _str(
                "Scheme category.", enum=["KiwiSaver", "ComplyingFund", "Other"]
            ),
            "liability_account_id": _V2_ACCOUNT,
            "expense_account_id": _V2_ACCOUNT,
            "calculation_type": _str(
                "Fixed amount or percentage of taxable earnings.",
                enum=["FixedAmount", "PercentageOfTaxableEarnings"],
            ),
            "standard_amount": _num("Default amount."),
            "percentage": _num("Percentage of taxable earnings."),
            "company_max": _num("Most the employer pays each period."),
            "current_record": _CURRENT,
            **_PAYROLL_WRITE_KEY,
        },
        ["name", "category", "liability_account_id", "expense_account_id"],
        destructive=True,
    ),
    _cap(
        "xero.create_payroll_nz_pay_run",
        "Start a draft NZ pay run for a pay calendar",
        _PAY_RUN_W,
        {
            "payroll_calendar_id": _pay_ref("nz", "pay_run_calendars", "Pay calendar"),
            "period_start_date": _date(
                "Period start, YYYY-MM-DD, for unscheduled runs."
            ),
            "period_end_date": _date("Period end, YYYY-MM-DD, for unscheduled runs."),
            "payment_date": _date("Payment date, YYYY-MM-DD, for unscheduled runs."),
            "pay_run_type": _str(
                "Scheduled for a regular run, Unscheduled for an off cycle one.",
                enum=["Scheduled", "Unscheduled", "EarlierYearUpdate"],
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["payroll_calendar_id"],
        destructive=True,
    ),
    _cap(
        "xero.update_payroll_nz_payslip",
        "Replace lines on a NZ payslip in a draft pay run",
        _PAY_SLIP_W,
        {
            "payslip_id": _pay_ref("nz", "payslips", "The payslip"),
            "earnings_lines": _rows_of(
                "Earnings paid, by earnings rate.", _NZ_LINE_PROPS
            ),
            "leave_earnings_lines": _rows_of(
                "Paid leave taken this period, by earnings rate.", _NZ_LINE_PROPS
            ),
            "timesheet_earnings_lines": _rows_of(
                "Earnings from approved timesheets, by earnings rate.", _NZ_LINE_PROPS
            ),
            "deduction_lines": _rows_of(
                "Deductions taken from pay, by deduction type.",
                {
                    "deduction_type_id": _pay_ref("nz", "deductions", "Deduction"),
                    "amount": _num("Amount in NZD."),
                    "percentage": _num("Percentage of earnings."),
                    "subject_to_tax": _bool("Whether the deduction is taxed."),
                },
            ),
            "reimbursement_lines": _rows_of(
                "Expenses paid back to the employee, by reimbursement type.",
                {
                    "reimbursement_type_id": _pay_ref(
                        "nz", "reimbursements", "Reimbursement"
                    ),
                    "description": _str("Text shown on the payslip."),
                    "amount": _num("Amount in NZD."),
                    "rate_per_unit": _num(
                        "Amount in NZD paid per unit, such as per km."
                    ),
                    "number_of_units": _num("Units, such as km."),
                },
            ),
            "superannuation_lines": _rows_of(
                "Contributions such as KiwiSaver, by superannuation scheme.",
                {
                    "superannuation_type_id": _pay_ref(
                        "nz", "superannuations", "Scheme"
                    ),
                    "amount": _num("Amount in NZD."),
                    "fixed_amount": _num(
                        "Fixed amount in NZD, used instead of rate times units."
                    ),
                    "percentage": _num("Percentage of earnings."),
                    "manual_adjustment": _bool(
                        "Whether the amount was entered by hand."
                    ),
                },
            ),
            "statutory_deduction_lines": _rows_of(
                "Statutory deductions such as child support, by type.",
                {
                    "statutory_deduction_type_id": _str(_NZ_PAYSLIP_LINE_ID),
                    "amount": _num("Amount in NZD."),
                    "fixed_amount": _num(
                        "Fixed amount in NZD, used instead of rate times units."
                    ),
                    "manual_adjustment": _bool(
                        "Whether the amount was entered by hand."
                    ),
                },
            ),
            **_PAYROLL_WRITE_KEY,
        },
        ["payslip_id"],
        destructive=True,
    ),
    _cap(
        "xero.list_payroll_nz_working_patterns",
        "List a NZ employee's working patterns",
        _PAY_EMP_R,
        _NZ_EMP,
        ["employee_id"],
    ),
    _cap(
        "xero.get_payroll_nz_working_pattern",
        "Fetch a NZ working pattern with its weekly hours",
        _PAY_EMP_R,
        {**_NZ_EMP, "working_pattern_id": _NZ_PATTERN_REF},
        ["employee_id", "working_pattern_id"],
    ),
    _cap(
        "xero.create_payroll_nz_working_pattern",
        "Add a working pattern for a NZ employee",
        _PAY_EMP_W,
        {
            **_NZ_EMP,
            "effective_from": _date("Date the pattern starts, YYYY-MM-DD."),
            "working_weeks": {
                **_rows_of(
                    "Hours worked each day, one entry per week in the cycle.",
                    {
                        day: _num(f"Hours worked on {day.capitalize()}.", minimum=0)
                        for day in (
                            "monday",
                            "tuesday",
                            "wednesday",
                            "thursday",
                            "friday",
                            "saturday",
                            "sunday",
                        )
                    },
                    [
                        "monday",
                        "tuesday",
                        "wednesday",
                        "thursday",
                        "friday",
                        "saturday",
                        "sunday",
                    ],
                ),
                "minItems": 1,
            },
            **_PAYROLL_WRITE_KEY,
        },
        ["employee_id", "effective_from", "working_weeks"],
        destructive=True,
    ),
    _cap(
        "xero.delete_payroll_nz_working_pattern",
        "Delete a NZ employee's working pattern",
        _PAY_EMP_W,
        {**_NZ_EMP, "working_pattern_id": _NZ_PATTERN_REF},
        ["employee_id", "working_pattern_id"],
        destructive=True,
    ),
]


CAPABILITIES.extend(_EXTENDED)
CAPABILITIES.extend(_HISTORY + _SETUP + _ASSETS + _PROJECTS + _FILES)
CAPABILITIES.extend(_PAYROLL_AU + _PAYROLL_UK + _PAYROLL_NZ)

_OPTIONS_BY_SCOPE = {option["scope"]: option for option in _SCOPE_OPTIONS}
for _capability in CAPABILITIES:
    for _scope in _capability["required_scopes"]:
        _OPTIONS_BY_SCOPE[_scope]["capabilities"].append(_capability["capability_id"])
