"""FreshBooks capability declarations."""

SCOPE_USER_PROFILE = "user:profile:read"

# Every capability shares this list; it is filled in at the bottom of the module.
_SCOPE_OPTIONS: list = []

# Scopes the connector requested by default before granular options existed.
_DEFAULT_SCOPES = {
    "user:clients:read",
    "user:clients:write",
    "user:invoices:read",
    "user:invoices:write",
    "user:expenses:read",
}


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _int(description: str, **extra) -> dict:
    return {"type": "integer", "description": description, **extra}


def _num(description: str) -> dict:
    return {"type": "number", "description": description}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _date(description: str) -> dict:
    return {"type": "string", "format": "date", "description": description}


def _ref(cap: str, description: str) -> dict:
    return {
        "type": "string",
        "x-enum-from": f"freshbooks.{cap}",
        "description": description,
    }


def _scopes(obj: str, write: bool = False) -> list:
    return [SCOPE_USER_PROFILE, f"user:{obj}:{'write' if write else 'read'}"]


_EXPENSE_FILTERS = {
    "category_id": _ref(
        "list_expense_categories", "Only this category, from list_expense_categories."
    ),
    "client_id": _ref(
        "list_clients", "Only expenses for this client, from list_clients."
    ),
    "project_id": _ref(
        "list_projects", "Only expenses for this project, from list_projects."
    ),
    "vendor": _str("Vendor name contains this text."),
    "date_min": _date("Expense date on or after, YYYY-MM-DD."),
    "date_max": _date("Expense date before, YYYY-MM-DD."),
    "updated_min": _date("Updated on or after, YYYY-MM-DD."),
    "updated_max": _date("Updated before, YYYY-MM-DD."),
}

_INVOICE_FILTERS = {
    "invoice_number": _str("Invoice number contains this text."),
    "currency_code": _str("Only invoices in this currency code, for example USD."),
    "date_min": _date("Issued on or after, YYYY-MM-DD."),
    "date_max": _date("Issued on or before, YYYY-MM-DD."),
    "updated_min": _date("Updated on or after, YYYY-MM-DD; use for incremental sync."),
    "updated_max": _date("Updated on or before, YYYY-MM-DD."),
}


CAPABILITIES = [
    {
        "capability_id": "freshbooks.get_me",
        "provider": "freshbooks",
        "description": "Identity discovery. Returns user and business memberships including account_id.",
        "parameter_schema": {"type": "object"},
        "required_scopes": [SCOPE_USER_PROFILE],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.list_clients",
        "provider": "freshbooks",
        "description": "List clients (customers)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "search": {
                    "type": "string",
                    "description": "Substring of client email",
                },
            },
        },
        "required_scopes": _scopes("clients"),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.get_client",
        "provider": "freshbooks",
        "description": "Fetch a single client",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": {
                    "type": "string",
                    "x-enum-from": "freshbooks.list_clients",
                },
                "account_id": {"type": "string"},
            },
            "required": ["client_id"],
        },
        "required_scopes": _scopes("clients"),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.create_client",
        "provider": "freshbooks",
        "description": "Create a client",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first_name": {"type": "string"},
                "last_name": {"type": "string"},
                "organization": {"type": "string"},
                "email": {"type": "string"},
                "notes": {"type": "string"},
                "currency_code": {"type": "string"},
                "account_id": {"type": "string"},
            },
            "required": [],
        },
        "required_scopes": _scopes("clients", write=True),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.list_invoices",
        "provider": "freshbooks",
        "description": "List invoices",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "status": {
                    "type": "string",
                    "enum": [
                        "created",
                        "draft",
                        "sent",
                        "viewed",
                        "failed",
                        "retry",
                        "success",
                        "autopaid",
                        "paid",
                        "partial",
                        "disputed",
                        "resolved",
                        "overdue",
                        "deposit-partial",
                        "deposit-paid",
                        "declined",
                        "pending",
                    ],
                },
                "client_id": {"type": "string"},
                **_INVOICE_FILTERS,
            },
        },
        "required_scopes": _scopes("invoices"),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.get_invoice",
        "provider": "freshbooks",
        "description": "Fetch a single invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "invoice_id": {
                    "type": "string",
                    "x-enum-from": "freshbooks.list_invoices",
                },
                "account_id": {"type": "string"},
            },
            "required": ["invoice_id"],
        },
        "required_scopes": _scopes("invoices"),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.create_invoice",
        "provider": "freshbooks",
        "description": "Create an invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_id": {
                    "type": "string",
                    "x-enum-from": "freshbooks.list_clients",
                },
                "line_items": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "description": {"type": "string"},
                            "qty": {"type": "number"},
                            "unit_cost": {"type": "number"},
                            "currency": {"type": "string"},
                            "type": {"type": "string"},
                        },
                        "required": ["unit_cost"],
                    },
                },
                "create_date": {"type": "string"},
                "due_offset_days": {"type": "integer"},
                "po_number": {"type": "string"},
                "currency_code": {"type": "string"},
                "account_id": {"type": "string"},
            },
            "required": ["client_id", "line_items"],
        },
        "required_scopes": _scopes("invoices", write=True),
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "freshbooks.list_expenses",
        "provider": "freshbooks",
        "description": "List expenses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "per_page": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                **_EXPENSE_FILTERS,
            },
        },
        "required_scopes": _scopes("expenses"),
        "scope_options": _SCOPE_OPTIONS,
    },
]


_ACCOUNT = {
    "type": "string",
    "description": "Accounting account ID, from get_me business_memberships account_id.",
}
_BUSINESS_ID = {
    "type": "string",
    "description": "Business ID, from get_me business_memberships business_id.",
}
_BUSINESS_UUID = {
    "type": "string",
    "description": "Business UUID, from get_me business_memberships business_uuid.",
}
_PAGING = {
    "page": {
        "type": "integer",
        "minimum": 1,
        "default": 1,
        "description": "Page number to fetch, starting at 1.",
    },
    "per_page": {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 50,
        "description": "Results per page, up to 100.",
    },
}
_VIS_STATE = {
    "type": "integer",
    "enum": [0, 1, 2],
    "description": "Set 0 to restore, 1 to delete or 2 to archive. Other fields are then ignored.",
}


def _cap(
    name: str,
    description: str,
    obj: str,
    properties: dict,
    required: tuple = (),
    *,
    write: bool = False,
    scope: str = "account",
) -> dict:
    location = {
        "account": {"account_id": _ACCOUNT},
        "business_id": {"business_id": _BUSINESS_ID},
        "business_uuid": {"business_uuid": _BUSINESS_UUID},
    }[scope]
    schema: dict = {"type": "object", "properties": {**properties, **location}}
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": f"freshbooks.{name}",
        "provider": "freshbooks",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": (
            [SCOPE_USER_PROFILE] if obj == "profile" else _scopes(obj, write)
        ),
        "scope_options": _SCOPE_OPTIONS,
    }
    return cap


_CURRENCY = _str("Three letter ISO currency code, for example USD.")
_CLIENT = _ref("list_clients", "Client ID, from list_clients.")
_INVOICE = _ref("list_invoices", "Invoice ID, from list_invoices.")
_PROJECT = _ref("list_projects", "Project ID, from list_projects.")
_SERVICE = _ref("list_services", "Service ID, from list_services.")
_LEDGER = _str("Ledger account UUID, from report_chart_of_accounts account_uuid.")

_LINE_ITEMS = {
    "type": "array",
    "minItems": 1,
    "description": "Line items. Replaces all existing lines on update.",
    "items": {
        "type": "object",
        "properties": {
            "name": _str("Line item name."),
            "description": _str("Line item description."),
            "qty": _num("Quantity, defaults to 1."),
            "unit_cost": _num("Price per unit."),
            "currency": _str(
                "Currency code for this line, defaults to currency_code or USD."
            ),
            "type": _str("Line type, 0 for normal and 1 for expense rebill."),
            "tax_name1": _str("First tax name, from list_taxes."),
            "tax_amount1": _num("First tax rate in percent."),
            "tax_name2": _str("Second tax name, from list_taxes."),
            "tax_amount2": _num("Second tax rate in percent."),
        },
        "required": ["unit_cost"],
    },
}

_DOCUMENT = {
    "create_date": _date("Issue date as YYYY-MM-DD."),
    "currency_code": _CURRENCY,
    "po_number": _str("Purchase order or reference number."),
    "notes": _str("Notes shown on the document."),
    "terms": _str("Terms shown on the document."),
    "language": _str("Two letter language code, for example en."),
    "discount_value": _num("Discount in percent."),
    "line_items": _LINE_ITEMS,
}


def _list_cap(name: str, label: str, obj: str, filters: dict | None = None) -> dict:
    description = f"List {label}, up to 100 per page"
    return _cap(name, description, obj, {**_PAGING, **(filters or {})})


def _get_cap(name: str, label: str, obj: str, id_param: str, ref: str) -> dict:
    return _cap(
        name,
        f"Fetch one {label} by ID with all its fields",
        obj,
        {id_param: _ref(ref, f"{label.capitalize()} ID, from {ref}.")},
        (id_param,),
    )


def _create_cap(name, label, obj, props, required=()) -> dict:
    return _cap(name, f"Create {label}", obj, props, required, write=True)


def _update_cap(name, label, obj, id_param, ref, props, vis_state=True) -> dict:
    extra = {"vis_state": _VIS_STATE} if vis_state else {}
    description = f"Change fields on {label}"
    if vis_state:
        description += ", or archive, delete or restore it"
    return _cap(
        name,
        description,
        obj,
        {id_param: _ref(ref, f"ID to update, from {ref}."), **props, **extra},
        (id_param,),
        write=True,
    )


def _delete_cap(name, label, obj, id_param, ref) -> dict:
    return _cap(
        name,
        f"Delete {label}",
        obj,
        {id_param: _ref(ref, f"ID to delete, from {ref}.")},
        (id_param,),
        write=True,
    )


def _crud_caps(singular, plural, label, obj, id_param, props, required, filters=None):
    list_cap = f"list_{plural}"
    one = f"{'an' if label[0] in 'aeiou' else 'a'} {label}"
    return [
        _list_cap(list_cap, f"{label}s", obj, filters),
        _get_cap(f"get_{singular}", label, obj, id_param, list_cap),
        _create_cap(f"create_{singular}", one, obj, props, required),
        _update_cap(f"update_{singular}", one, obj, id_param, list_cap, props),
        _delete_cap(f"delete_{singular}", one, obj, id_param, list_cap),
    ]


_CLIENT_FIELDS = {
    "first_name": _str("Client first name."),
    "last_name": _str("Client last name."),
    "organization": _str("Client company name."),
    "email": _str("Client email address."),
    "notes": _str("Internal note about the client."),
    "currency_code": _CURRENCY,
    "language": _str("Two letter language code, for example en."),
    "home_phone": _str("Home phone number."),
    "mobile_phone": _str("Mobile phone number."),
    "business_phone": _str("Business phone number."),
    "street": _str("Billing street address."),
    "street2": _str("Billing street address, second line."),
    "city": _str("Billing city."),
    "province": _str("Billing province or state."),
    "postal_code": _str("Billing postal or ZIP code."),
    "country": _str("Billing country."),
    "vat_name": _str("Tax label for the client, for example VAT."),
    "vat_number": _str("Client tax registration number."),
    "contacts": {
        "type": "array",
        "description": "Secondary contacts. Replaces all existing contacts; empty list removes them.",
        "items": {
            "type": "object",
            "properties": {
                "email": _str("Contact email address."),
                "first_name": _str("Contact first name."),
                "last_name": _str("Contact last name."),
                "phone": _str("Contact phone number."),
            },
        },
    },
}

_INVOICE_UPDATE = {
    "client_id": _CLIENT,
    "invoice_number": _str("Invoice number shown to the client."),
    "due_offset_days": _int("Days after the issue date that the invoice is due."),
    **_DOCUMENT,
}

_EXPENSE = {
    "amount": _num("Expense total in currency_code."),
    "currency_code": _CURRENCY,
    "category_id": _ref(
        "list_expense_categories", "Category ID, from list_expense_categories."
    ),
    "staff_id": _str(
        "Staff ID of who incurred the expense; the business owner is usually 1."
    ),
    "date": _date("Expense date as YYYY-MM-DD."),
    "vendor": _str("Vendor or merchant name."),
    "notes": _str("Notes about the expense."),
    "client_id": _CLIENT,
    "project_id": _PROJECT,
    "markup_percent": _num("Markup percent applied when rebilling."),
    "tax_name1": _str("First tax name, from list_taxes."),
    "tax_amount1": _num("First tax amount in currency_code."),
    "tax_name2": _str("Second tax name, from list_taxes."),
    "tax_amount2": _num("Second tax amount in currency_code."),
}

_PAYMENT = {
    "invoice_id": _INVOICE,
    "amount": _num("Payment amount in currency_code."),
    "currency_code": _CURRENCY,
    "date": _date("Payment date as YYYY-MM-DD."),
    "type": _str(
        "Payment method, for example Check, Cash, Credit Card or Bank Transfer."
    ),
    "note": _str("Note such as a cheque or reference number."),
    "send_client_notification": _bool("Email the client a payment receipt."),
}

_OTHER_INCOME = {
    "amount": _num("Income amount in currency_code."),
    "currency_code": _CURRENCY,
    "category_name": _str(
        "Income category.",
        enum=["advertising", "in_person_sales", "online_sales", "rentals", "other"],
    ),
    "date": _date("Income date as YYYY-MM-DD."),
    "payment_type": _str("Payment method, for example Cash or Check."),
    "source": _str("Where the income came from, for example Etsy."),
    "note": _str("Note about the income."),
    "taxes": {
        "type": "array",
        "description": "Taxes collected on this income.",
        "items": {
            "type": "object",
            "properties": {
                "name": _str("Tax name, from list_taxes."),
                "amount": _num("Tax amount collected."),
            },
        },
    },
}

_TAX = {
    "name": _str("Tax name, for example GST."),
    "number": _str("Tax registration number shown on invoices."),
    "amount": _num("Tax rate in percent."),
    "compound": _bool("Apply this tax on top of other taxes."),
}

_ITEM = {
    "name": _str("Item name."),
    "description": _str("Item description."),
    "qty": _num("Default quantity."),
    "unit_cost": _num("Price per unit in currency_code."),
    "currency_code": _CURRENCY,
    "inventory": _num("Units in stock."),
    "tax1": _ref("list_taxes", "Default first tax ID, from list_taxes."),
    "tax2": _ref("list_taxes", "Default second tax ID, from list_taxes."),
    "sku": _str("Stock keeping unit code."),
}

_TASK = {
    "name": _str("Task name."),
    "description": _str("Task description."),
    "rate": _num("Hourly rate in currency_code."),
    "currency_code": _CURRENCY,
    "billable": _bool("Whether time on this task is billable."),
    "tax1": _ref("list_taxes", "Default first tax ID, from list_taxes."),
    "tax2": _ref("list_taxes", "Default second tax ID, from list_taxes."),
}

_ESTIMATE = {
    "client_id": _CLIENT,
    "estimate_number": _str("Estimate number shown to the client."),
    **_DOCUMENT,
}

_CREDIT_NOTE = {
    "client_id": _CLIENT,
    "credit_number": _str("Credit note number shown to the client."),
    "credit_type": _str("Credit type, for example goodwill or prepayment."),
    **_DOCUMENT,
}

_INVOICE_PROFILE = {
    "client_id": _CLIENT,
    "frequency": _str(
        "How often to invoice, for example m for monthly or 2w for every two weeks."
    ),
    "number_recurring": _int("How many invoices to create; 0 means no end.", minimum=0),
    "send_email": _bool("Email each invoice when created instead of leaving a draft."),
    "disable": _bool("Pause creating new invoices from this profile."),
    "due_offset_days": _int("Days after the issue date that each invoice is due."),
    "include_unbilled_time": _bool("Add unbilled time to each invoice."),
    **_DOCUMENT,
}

_BILL = {
    "vendor_id": _ref("list_bill_vendors", "Vendor ID, from list_bill_vendors."),
    "issue_date": _date("Bill issue date as YYYY-MM-DD."),
    "due_offset_days": _int("Days after the issue date that the bill is due."),
    "currency_code": _CURRENCY,
    "language": _str("Two letter language code, for example en."),
    "bill_number": _str("The vendor's bill reference number."),
    "line_items": {
        "type": "array",
        "minItems": 1,
        "description": "Bill lines. Replaces all existing lines on update.",
        "items": {
            "type": "object",
            "properties": {
                "category_id": _ref(
                    "list_expense_categories",
                    "Expense category ID, from list_expense_categories.",
                ),
                "description": _str("Line description."),
                "quantity": _num("Quantity, defaults to 1."),
                "unit_cost": _num("Price per unit in currency_code."),
                "tax_name1": _str("First tax name, from list_taxes."),
                "tax_percent1": _num("First tax rate in percent."),
                "tax_name2": _str("Second tax name, from list_taxes."),
                "tax_percent2": _num("Second tax rate in percent."),
            },
            "required": ["category_id", "unit_cost"],
        },
    },
}

_BILL_VENDOR = {
    "vendor_name": _str("Vendor business name."),
    "primary_contact_first_name": _str("Primary contact first name."),
    "primary_contact_last_name": _str("Primary contact last name."),
    "primary_contact_email": _str("Primary contact email address."),
    "phone": _str("Vendor phone number."),
    "website": _str("Vendor website URL."),
    "account_number": _str("Your account number with this vendor."),
    "street": _str("Street address."),
    "street2": _str("Street address, second line."),
    "city": _str("City."),
    "province": _str("Province or state."),
    "postal_code": _str("Postal or ZIP code."),
    "country": _str("Country."),
    "currency_code": _CURRENCY,
    "language": _str("Two letter language code, for example en."),
    "note": _str("Internal note about the vendor."),
    "is_1099": _bool("Vendor receives a US 1099 form."),
}

_BILL_PAYMENT = {
    "bill_id": _ref("list_bills", "Bill ID, from list_bills."),
    "amount": _num("Amount paid in currency_code."),
    "currency_code": _CURRENCY,
    "paid_date": _date("Payment date as YYYY-MM-DD."),
    "payment_type": _str("Payment method, for example Check, Cash or Bank Transfer."),
    "note": _str("Note about the payment."),
}

_PROJECT_FIELDS = {
    "title": _str("Project title."),
    "description": _str("Project description."),
    "due_date": _date("Projected completion date as YYYY-MM-DD."),
    "client_id": _CLIENT,
    "internal": _bool("Project is internal and not billed to a client."),
    "budget": _int("Budget in hours or currency units."),
    "fixed_price": _num("Flat fee for fixed price projects."),
    "rate": _num("Hourly rate for hourly rate projects."),
    "billing_method": _str(
        "How time is billed.",
        enum=["business_rate", "project_rate", "service_rate", "team_member_rate"],
    ),
    "project_type": _str("Pricing model.", enum=["fixed_price", "hourly_rate"]),
}

_TIME_ENTRY = {
    "duration": _int("Length of the entry in seconds.", minimum=0),
    "started_at": _str("UTC start time in ISO 8601, for example 2026-01-05T14:00:00Z."),
    "is_logged": _bool("False for a running timer; defaults to true on create."),
    "client_id": _CLIENT,
    "project_id": _PROJECT,
    "service_id": _SERVICE,
    "note": _str("Short description of the work."),
    "billable": _bool("Whether the time can be added to an invoice."),
    "billed": _bool("Mark the time as already billed."),
    "internal": _bool("Time is internal and not for a client."),
    "identity_id": _str(
        "Identity ID of the teammate who did the work, from list_team_members."
    ),
}

_LEDGER_ACCOUNT = {
    "name": _str("Account name."),
    "number": _str("Account number."),
    "type": _str(
        "Account type.", enum=["asset", "liability", "equity", "income", "expense"]
    ),
    "sub_type": _str(
        "Account sub type, from report_chart_of_accounts account_sub_type."
    ),
    "parent_account_uuid": _LEDGER,
    "description": _str("Account description."),
    "state": _str("Account state.", enum=["active", "inactive"]),
}

_JOURNAL_ENTRY = {
    "date": _date("Entry date as YYYY-MM-DD."),
    "name": _str("Entry name."),
    "entry_number": _str("Journal entry reference number."),
    "description": _str("Entry description."),
    "currency_code": _CURRENCY,
    "details": {
        "type": "array",
        "minItems": 2,
        "description": "Debit and credit lines; debits must equal credits.",
        "items": {
            "type": "object",
            "properties": {
                "account_uuid": _LEDGER,
                "amount": _num("Line amount."),
                "side": _str("Debit or credit.", enum=["debit", "credit"]),
                "currency_code": _str(
                    "Currency for this line, defaults to currency_code."
                ),
            },
            "required": ["account_uuid", "amount", "side"],
        },
    },
}

_RANGE = {
    "start_date": _date("Report start date as YYYY-MM-DD."),
    "end_date": _date("Report end date as YYYY-MM-DD."),
    "currency_code": _str("Report currency code, for example USD."),
}
_CASH_BASED = _bool("Use cash basis instead of accrual.")
_CLIENT_IDS = {
    "type": "array",
    "items": {"type": "string", "x-enum-from": "freshbooks.list_clients"},
    "description": "Only these clients, from list_clients.",
}

_EVENTS = [
    f"{noun}.{verb}"
    for noun in (
        "bill",
        "bill_vendor",
        "category",
        "client",
        "credit_note",
        "estimate",
        "expense",
        "invoice",
        "item",
        "payment",
        "project",
        "recurring",
        "service",
        "tax",
        "time_entry",
    )
    for verb in ("create", "update", "delete")
] + ["estimate.sendByEmail", "invoice.sendByEmail"]


CAPABILITIES += [
    # Team
    _cap(
        "list_team_members",
        "List team members of a business",
        "teams",
        {**_PAGING, "active": _bool("Only active team members.")},
        scope="business_id",
    ),
    _cap(
        "get_team_member",
        "Fetch a single team member",
        "teams",
        {
            "team_member_id": _ref(
                "list_team_members", "Team member UUID, from list_team_members."
            )
        },
        ("team_member_id",),
        scope="business_id",
    ),
    # Clients
    _update_cap(
        "update_client",
        "a client",
        "clients",
        "client_id",
        "list_clients",
        _CLIENT_FIELDS,
    ),
    _delete_cap("delete_client", "a client", "clients", "client_id", "list_clients"),
    # Invoices
    _update_cap(
        "update_invoice",
        "an invoice",
        "invoices",
        "invoice_id",
        "list_invoices",
        _INVOICE_UPDATE,
    ),
    _delete_cap(
        "delete_invoice", "an invoice", "invoices", "invoice_id", "list_invoices"
    ),
    _cap(
        "send_invoice",
        "Email an invoice to the client",
        "invoices",
        {
            "invoice_id": _INVOICE,
            "email_recipients": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Email addresses to send to; defaults to the client's contacts.",
            },
            "email_subject": _str("Custom email subject."),
            "email_body": _str("Custom email body."),
            "email_include_pdf": _bool("Attach the invoice PDF to the email."),
        },
        ("invoice_id",),
        write=True,
    ),
    _cap(
        "mark_invoice_sent",
        "Mark an invoice as sent without emailing it",
        "invoices",
        {"invoice_id": _INVOICE},
        ("invoice_id",),
        write=True,
    ),
    *_crud_caps(
        "invoice_profile",
        "invoice_profiles",
        "recurring invoice profile",
        "invoices",
        "invoice_profile_id",
        _INVOICE_PROFILE,
        ("client_id", "frequency", "line_items"),
        {
            "client_id": _ref(
                "list_clients", "Only profiles for this client, from list_clients."
            ),
            "currency_code": _CURRENCY,
        },
    ),
    # Online payments
    _cap(
        "get_invoice_payment_options",
        "Fetch the online payment options on an invoice",
        "online_payments",
        {"invoice_id": _INVOICE},
        ("invoice_id",),
    ),
    _cap(
        "add_invoice_payment_option",
        "Enable online payment on an invoice",
        "online_payments",
        {
            "invoice_id": _INVOICE,
            "gateway_name": _str(
                "Payment gateway, from list_gateways.",
                enum=["fbpay", "stripe", "paypal"],
            ),
            "has_credit_card": _bool("Accept credit cards."),
            "has_ach_transfer": _bool("Accept ACH bank transfers."),
            "has_bacs_debit": _bool("Accept BACS direct debit."),
            "has_sepa_debit": _bool("Accept SEPA direct debit."),
            "has_paypal_smart_checkout": _bool("Accept PayPal smart checkout."),
            "allow_partial_payments": _bool("Let the client pay part of the balance."),
        },
        ("invoice_id", "gateway_name"),
        write=True,
    ),
    _cap(
        "get_default_payment_options",
        "Fetch the default online payment options for new invoices",
        "online_payments",
        {},
    ),
    _list_cap("list_gateways", "connected payment gateways", "online_payments"),
    _delete_cap(
        "delete_gateway",
        "a payment gateway connection",
        "online_payments",
        "gateway_id",
        "list_gateways",
    ),
    # Estimates and credit notes
    *_crud_caps(
        "estimate",
        "estimates",
        "estimate",
        "estimates",
        "estimate_id",
        _ESTIMATE,
        ("client_id", "line_items"),
        {
            "client_id": _ref(
                "list_clients", "Only estimates for this client, from list_clients."
            ),
            "estimate_number": _str("Estimate number contains this text."),
            "date_min": _date("Issued on or after, YYYY-MM-DD."),
            "date_max": _date("Issued before, YYYY-MM-DD."),
        },
    ),
    *_crud_caps(
        "credit_note",
        "credit_notes",
        "credit note",
        "clients",
        "credit_note_id",
        _CREDIT_NOTE,
        ("client_id", "line_items"),
    ),
    # Payments and other income
    *_crud_caps(
        "payment",
        "payments",
        "payment",
        "payments",
        "payment_id",
        _PAYMENT,
        ("invoice_id", "amount", "date", "type"),
        {
            "invoice_id": _ref(
                "list_invoices", "Only payments on this invoice, from list_invoices."
            ),
            "client_id": _ref(
                "list_clients", "Only payments from this client, from list_clients."
            ),
            "date_min": _date("Paid on or after, YYYY-MM-DD."),
            "date_max": _date("Paid before, YYYY-MM-DD."),
        },
    ),
    _list_cap(
        "list_other_income",
        "other income (sales not from invoices)",
        "other_income",
        {"category_name": _OTHER_INCOME["category_name"]},
    ),
    _get_cap(
        "get_other_income",
        "other income entry",
        "other_income",
        "income_id",
        "list_other_income",
    ),
    _create_cap(
        "create_other_income",
        "an other income entry",
        "other_income",
        _OTHER_INCOME,
        ("amount", "category_name", "date"),
    ),
    _update_cap(
        "update_other_income",
        "an other income entry",
        "other_income",
        "income_id",
        "list_other_income",
        _OTHER_INCOME,
        vis_state=False,
    ),
    _delete_cap(
        "delete_other_income",
        "an other income entry",
        "other_income",
        "income_id",
        "list_other_income",
    ),
    # Taxes
    _list_cap(
        "list_taxes",
        "tax rates",
        "taxes",
        {"name": _str("Tax name contains this text.")},
    ),
    _get_cap("get_tax", "tax", "taxes", "tax_id", "list_taxes"),
    _create_cap("create_tax", "a tax rate", "taxes", _TAX, ("name",)),
    _update_cap(
        "update_tax",
        "a tax rate",
        "taxes",
        "tax_id",
        "list_taxes",
        _TAX,
        vis_state=False,
    ),
    _delete_cap("delete_tax", "a tax rate", "taxes", "tax_id", "list_taxes"),
    # Billable items and tasks
    *_crud_caps(
        "item",
        "items",
        "item",
        "billable_items",
        "item_id",
        _ITEM,
        ("name",),
        {
            "sku": _str("Exact SKU."),
            "description": _str("Description contains this text."),
        },
    ),
    *_crud_caps(
        "task",
        "tasks",
        "task",
        "billable_items",
        "task_id",
        _TASK,
        ("name",),
        {"billable": _bool("Only billable or only non billable tasks.")},
    ),
    # Expenses
    _get_cap("get_expense", "expense", "expenses", "expense_id", "list_expenses"),
    _create_cap(
        "create_expense",
        "an expense",
        "expenses",
        _EXPENSE,
        ("amount", "category_id", "date"),
    ),
    _update_cap(
        "update_expense",
        "an expense",
        "expenses",
        "expense_id",
        "list_expenses",
        _EXPENSE,
    ),
    _delete_cap(
        "delete_expense", "an expense", "expenses", "expense_id", "list_expenses"
    ),
    _cap(
        "list_expense_categories",
        "List expense categories",
        "expenses",
        {
            **_PAGING,
            "name": _str("Category name contains this text."),
            "parent_id": _str(
                "Only children of this category ID, from list_expense_categories."
            ),
        },
    ),
    _get_cap(
        "get_expense_category",
        "expense category",
        "expenses",
        "category_id",
        "list_expense_categories",
    ),
    # Bills (accounts payable)
    *_crud_caps(
        "bill",
        "bills",
        "bill",
        "bills",
        "bill_id",
        _BILL,
        ("vendor_id", "issue_date", "line_items"),
        {
            "vendor_id": _ref(
                "list_bill_vendors",
                "Only bills from this vendor, from list_bill_vendors.",
            ),
            "currency_code": _CURRENCY,
        },
    ),
    *_crud_caps(
        "bill_vendor",
        "bill_vendors",
        "bill vendor",
        "bill_vendors",
        "vendor_id",
        _BILL_VENDOR,
        ("vendor_name",),
    ),
    *_crud_caps(
        "bill_payment",
        "bill_payments",
        "bill payment",
        "bill_payments",
        "bill_payment_id",
        _BILL_PAYMENT,
        ("bill_id", "amount", "paid_date", "payment_type"),
    ),
    # Projects
    _cap(
        "list_projects",
        "List projects",
        "projects",
        {
            **_PAGING,
            "active": _bool("Only active or only inactive projects."),
            "complete": _bool("Only complete or only incomplete projects."),
            "updated_since": _str(
                "Only projects updated at or after this UTC ISO 8601 time."
            ),
            "sort": _str(
                "Sort field; prefix with - for descending.",
                enum=[
                    "created_at",
                    "-created_at",
                    "due_date",
                    "-due_date",
                    "title",
                    "-title",
                ],
            ),
        },
        scope="business_id",
    ),
    _cap(
        "get_project",
        "Fetch a single project",
        "projects",
        {"project_id": _PROJECT},
        ("project_id",),
        scope="business_id",
    ),
    _cap(
        "create_project",
        "Create a project",
        "projects",
        _PROJECT_FIELDS,
        ("title",),
        write=True,
        scope="business_id",
    ),
    _cap(
        "update_project",
        "Update a project",
        "projects",
        {"project_id": _PROJECT, **_PROJECT_FIELDS},
        ("project_id",),
        write=True,
        scope="business_id",
    ),
    _cap(
        "delete_project",
        "Delete a project",
        "projects",
        {"project_id": _PROJECT},
        ("project_id",),
        write=True,
        scope="business_id",
    ),
    # Services
    _cap(
        "list_services",
        "List project services",
        "billable_items",
        {**_PAGING},
        scope="business_id",
    ),
    _cap(
        "get_service",
        "Fetch a single service",
        "billable_items",
        {"service_id": _SERVICE},
        ("service_id",),
        scope="business_id",
    ),
    _cap(
        "create_service",
        "Create a project service",
        "billable_items",
        {
            "name": _str("Service name."),
            "billable": _bool("Whether time on this service is billable."),
        },
        ("name",),
        write=True,
        scope="business_id",
    ),
    _cap(
        "get_service_rate",
        "Fetch the hourly rate of a service",
        "billable_items",
        {"service_id": _SERVICE},
        ("service_id",),
        scope="business_id",
    ),
    _cap(
        "create_service_rate",
        "Set the hourly rate on a service that has none",
        "billable_items",
        {"service_id": _SERVICE, "rate": _num("Hourly rate in the business currency.")},
        ("service_id", "rate"),
        write=True,
        scope="business_id",
    ),
    _cap(
        "update_service_rate",
        "Change the hourly rate of a service",
        "billable_items",
        {"service_id": _SERVICE, "rate": _num("Hourly rate in the business currency.")},
        ("service_id", "rate"),
        write=True,
        scope="business_id",
    ),
    # Time tracking
    _cap(
        "list_time_entries",
        "List time entries",
        "time_entries",
        {
            **_PAGING,
            "started_from": _str("Started at or after this UTC ISO 8601 time."),
            "started_to": _str("Started at or before this UTC ISO 8601 time."),
            "client_id": _ref(
                "list_clients", "Only time for this client, from list_clients."
            ),
            "identity_id": _str(
                "Only time by this teammate, identity_id from list_team_members."
            ),
            "billable": _bool("Only billable or only non billable time."),
            "billed": _bool("Only billed or only unbilled time."),
            "team": _bool("Include time from all team members, not just you."),
            "updated_since": _str("Updated at or after this UTC ISO 8601 time."),
            "include_unlogged": _bool("Include running timers."),
            "include_deleted": _bool("Include deleted time entries."),
        },
        scope="business_id",
    ),
    _cap(
        "get_time_entry",
        "Fetch a single time entry",
        "time_entries",
        {
            "time_entry_id": _ref(
                "list_time_entries", "Time entry ID, from list_time_entries."
            )
        },
        ("time_entry_id",),
        scope="business_id",
    ),
    _cap(
        "create_time_entry",
        "Log a time entry",
        "time_entries",
        _TIME_ENTRY,
        ("duration", "started_at"),
        write=True,
        scope="business_id",
    ),
    _cap(
        "update_time_entry",
        "Update a time entry",
        "time_entries",
        {
            "time_entry_id": _ref(
                "list_time_entries", "Time entry ID, from list_time_entries."
            ),
            **_TIME_ENTRY,
        },
        ("time_entry_id",),
        write=True,
        scope="business_id",
    ),
    _cap(
        "delete_time_entry",
        "Delete a time entry",
        "time_entries",
        {
            "time_entry_id": _ref(
                "list_time_entries", "Time entry ID, from list_time_entries."
            )
        },
        ("time_entry_id",),
        write=True,
        scope="business_id",
    ),
    # Webhooks
    _cap("list_callbacks", "List webhook callbacks", "profile", {**_PAGING}),
    _cap(
        "get_callback",
        "Fetch a single webhook callback",
        "profile",
        {"callback_id": _ref("list_callbacks", "Callback ID, from list_callbacks.")},
        ("callback_id",),
    ),
    _cap(
        "create_callback",
        "Register a webhook callback; FreshBooks then posts a verifier code to the URI",
        "profile",
        {
            "event": _str(
                "Event name, or a noun such as invoice for all its events.",
                enum=_EVENTS + sorted({e.split(".")[0] for e in _EVENTS}),
            ),
            "uri": _str("HTTPS URL that receives the webhook posts."),
        },
        ("event", "uri"),
        write=True,
    ),
    _cap(
        "verify_callback",
        "Verify a webhook callback with the code FreshBooks sent to its URI",
        "profile",
        {
            "callback_id": _ref("list_callbacks", "Callback ID, from list_callbacks."),
            "verifier": _str(
                "Verifier code from the first post FreshBooks sent to the URI."
            ),
        },
        ("callback_id", "verifier"),
        write=True,
    ),
    _cap(
        "resend_callback_verification",
        "Ask FreshBooks to resend the verifier code for a callback",
        "profile",
        {"callback_id": _ref("list_callbacks", "Callback ID, from list_callbacks.")},
        ("callback_id",),
        write=True,
    ),
    _cap(
        "delete_callback",
        "Delete a webhook callback",
        "profile",
        {"callback_id": _ref("list_callbacks", "Callback ID, from list_callbacks.")},
        ("callback_id",),
        write=True,
    ),
    # Ledger and journal entries
    _cap(
        "get_ledger_account",
        "Fetch a single chart of accounts entry",
        "journal_entries",
        {"account_uuid": _LEDGER},
        ("account_uuid",),
        scope="business_uuid",
    ),
    _cap(
        "create_ledger_account",
        "Add an account to the chart of accounts",
        "journal_entries",
        _LEDGER_ACCOUNT,
        ("name", "type"),
        write=True,
        scope="business_uuid",
    ),
    _cap(
        "list_journal_entries",
        "List manual journal entries",
        "journal_entries",
        {**_PAGING},
        scope="business_uuid",
    ),
    _cap(
        "create_journal_entry",
        "Create a manual journal entry",
        "journal_entries",
        _JOURNAL_ENTRY,
        ("date", "details"),
        write=True,
        scope="business_uuid",
    ),
    _cap(
        "update_journal_entry",
        "Update a manual journal entry",
        "journal_entries",
        {
            "journal_entry_id": _ref(
                "list_journal_entries", "Journal entry UUID, from list_journal_entries."
            ),
            **_JOURNAL_ENTRY,
        },
        ("journal_entry_id",),
        write=True,
        scope="business_uuid",
    ),
    _cap(
        "list_account_entry_details",
        "List ledger entries posted to an account",
        "journal_entries",
        {
            **_PAGING,
            **_RANGE,
            "account_uuid": _LEDGER,
            "include_children": _bool("Include entries posted to sub accounts."),
        },
        ("account_uuid",),
        scope="business_uuid",
    ),
    # Reports
    _cap(
        "report_profit_and_loss",
        "Income, expenses and net profit for a date range",
        "reports",
        {
            **_RANGE,
            "cash_based": _CASH_BASED,
            "resolution": _str(
                "Column period, for example m for monthly or y for yearly."
            ),
        },
        scope="business_uuid",
    ),
    _cap(
        "report_balance_sheet",
        "Assets, liabilities and equity as of a date",
        "reports",
        {
            "as_of_date": _date("Balance sheet date as YYYY-MM-DD."),
            "compare_date": _date(
                "Optional second date to compare against, YYYY-MM-DD."
            ),
            "currency_code": _RANGE["currency_code"],
            "cash_based": _CASH_BASED,
        },
        scope="business_uuid",
    ),
    _cap(
        "report_cash_flow",
        "Cash in and out by operating, investing and financing activity",
        "reports",
        {**_RANGE},
        scope="business_uuid",
    ),
    _cap(
        "report_general_ledger",
        "Every ledger transaction by account for a date range",
        "reports",
        {
            **_RANGE,
            "ledger_account_id": _str(
                "Only this ledger account, from report_chart_of_accounts."
            ),
        },
        scope="business_uuid",
    ),
    _cap(
        "report_trial_balance",
        "Debit and credit balance of each ledger account",
        "reports",
        {**_RANGE},
        scope="business_uuid",
    ),
    _cap(
        "report_chart_of_accounts",
        "Chart of accounts with balances",
        "reports",
        {
            **_RANGE,
            "account_type": _str(
                "Only this account type.",
                enum=["asset", "liability", "equity", "income", "expense"],
            ),
            "state": _str("Only accounts in this state.", enum=["active", "inactive"]),
            "sort": _str("Sort order, for example account_number_asc."),
        },
        scope="business_uuid",
    ),
    _cap(
        "report_expense_details",
        "Expense lines with totals, grouped by category, client, vendor or author",
        "reports",
        {
            **_RANGE,
            "group_by": _str(
                "Group rows by this field.",
                enum=["parent_category", "clients", "vendor", "author"],
            ),
            "exclude_personal": _bool("Leave out personal expenses."),
            "include_project": _bool("Include project details."),
            "client_id": _ref(
                "list_clients", "Only expenses for this client, from list_clients."
            ),
        },
        scope="business_uuid",
    ),
    _cap(
        "report_manual_journal_entries",
        "Manual journal entries with their debit and credit lines",
        "reports",
        {**_RANGE},
        scope="business_uuid",
    ),
    _cap(
        "report_invoice_details",
        "Invoice lines with amounts, paid and outstanding totals",
        "reports",
        {
            **_RANGE,
            "client_ids": _CLIENT_IDS,
            "status_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only invoices with these statuses, for example draft, sent or paid.",
            },
            "date_type": _str(
                "Filter dates by issue or paid date.", enum=["issue", "paid"]
            ),
        },
    ),
    _cap(
        "report_payments_collected",
        "Client payments received, by date and payment method",
        "reports",
        {
            **_RANGE,
            "client_ids": _CLIENT_IDS,
            "payment_methods": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only these payment methods, for example Cash or Check.",
            },
        },
    ),
    _cap(
        "report_tax_summary",
        "Tax collected and paid per tax rate for a date range",
        "reports",
        {**_RANGE, "cash_based": _CASH_BASED},
    ),
    _cap(
        "report_accounts_aging",
        "Unpaid client balances bucketed by days overdue",
        "reports",
        {**_RANGE},
    ),
]


def _scope_label(scope: str) -> str:
    if scope == SCOPE_USER_PROFILE:
        return "Identify your FreshBooks user (required)"
    _, obj, action = scope.split(":")
    verb = "Read" if action == "read" else "Create, change and delete"
    return f"{verb} FreshBooks {obj.replace('_', ' ')}"


def _scope_options() -> list:
    by_scope: dict[str, list] = {}
    for cap in CAPABILITIES:
        for scope in cap["required_scopes"]:
            by_scope.setdefault(scope, []).append(cap["capability_id"])
    profile = by_scope.pop(SCOPE_USER_PROFILE)
    return [
        {
            "scope": SCOPE_USER_PROFILE,
            "label": _scope_label(SCOPE_USER_PROFILE),
            "capabilities": profile,
            "default": True,
        }
    ] + [
        {
            "scope": scope,
            "label": _scope_label(scope),
            "capabilities": caps,
            "default": scope in _DEFAULT_SCOPES,
        }
        for scope, caps in sorted(by_scope.items())
    ]


_SCOPE_OPTIONS.extend(_scope_options())

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
