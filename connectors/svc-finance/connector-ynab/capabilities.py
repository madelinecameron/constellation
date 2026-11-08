"""YNAB capability declarations."""

# YNAB tokens are personal access tokens (Bearer); no separate scopes — token
# grants full read/write to the user's budgets. Scope_options are still useful
# for surfacing the read/write split to the consent UI.
_SCOPE_OPTIONS = [
    {
        "scope": "ynab_read",
        "label": "Read your YNAB budgets and transactions",
        "capabilities": [
            "ynab.get_user",
            "ynab.list_budgets",
            "ynab.get_budget",
            "ynab.get_budget_settings",
            "ynab.list_accounts",
            "ynab.get_account",
            "ynab.list_categories",
            "ynab.get_category",
            "ynab.get_month_category",
            "ynab.list_payees",
            "ynab.get_payee",
            "ynab.list_payee_locations",
            "ynab.get_payee_location",
            "ynab.list_months",
            "ynab.get_month",
            "ynab.list_money_movements",
            "ynab.list_money_movement_groups",
            "ynab.list_scheduled_transactions",
            "ynab.get_scheduled_transaction",
            "ynab.list_transactions",
            "ynab.get_transaction",
        ],
        "default": True,
    },
    {
        "scope": "ynab_write",
        "label": "Create, edit, and delete YNAB transactions",
        "capabilities": [
            "ynab.create_transaction",
            "ynab.update_transaction",
            "ynab.delete_transaction",
            "ynab.create_transactions",
            "ynab.update_transactions",
            "ynab.import_transactions",
            "ynab.create_scheduled_transaction",
            "ynab.update_scheduled_transaction",
            "ynab.delete_scheduled_transaction",
        ],
        "default": False,
    },
    {
        "scope": "ynab_manage",
        "label": "Create and edit YNAB accounts, categories, payees, and assigned amounts",
        "capabilities": [
            "ynab.create_account",
            "ynab.create_category",
            "ynab.update_category",
            "ynab.update_month_category",
            "ynab.create_category_group",
            "ynab.update_category_group",
            "ynab.create_payee",
            "ynab.update_payee",
        ],
        "default": False,
    },
]


def _budget_id_prop():
    return {
        "type": "string",
        "description": "YNAB budget ID (use 'last-used' for the user's most-recent budget)",
    }


def _id_ref(list_capability: str, description: str) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": list_capability,
    }


def _delta_prop() -> dict:
    return {
        "type": "integer",
        "description": "server_knowledge from a previous response, to return only changes.",
    }


def _category_id_ref() -> dict:
    return _id_ref("ynab.list_categories", "Category ID from ynab.list_categories.")


def _category_group_id_ref() -> dict:
    return _id_ref(
        "ynab.list_categories", "Category group ID from ynab.list_categories."
    )


def _month_prop() -> dict:
    return {
        "type": "string",
        "description": "First day of the month, e.g. 2026-04-01, or 'current'.",
        "pattern": "^(current|\\d{4}-\\d{2}-01)$",
    }


def _category_write_props() -> dict:
    return {
        "name": {"type": "string", "description": "Category name."},
        "note": {"type": "string", "description": "Note shown on the category."},
        "goal_target": {
            "type": "integer",
            "description": "Target amount in milliunits. Creates a monthly target if none exists.",
        },
        "goal_target_date": {
            "type": "string",
            "description": "Target date as YYYY-MM-DD. Not supported for loan categories.",
        },
        "goal_needs_whole_amount": {
            "type": "boolean",
            "description": "True for 'Set aside another', false for 'Refill up to'.",
        },
        "goal_frequency": {
            "type": "string",
            "description": "Repeat a 'NEED' target at this cadence. Requires goal_target.",
            "enum": ["monthly", "weekly", "yearly"],
        },
    }


def _payee_id_ref() -> dict:
    return _id_ref("ynab.list_payees", "Payee ID from ynab.list_payees.")


def _nullable(prop: dict) -> dict:
    return {**prop, "type": ["string", "null"]}


def _payee_name_prop() -> dict:
    return _nullable(
        {
            "description": "Payee name, up to 200 characters, used when payee_id is not given.",
            "maxLength": 200,
        }
    )


def _memo_prop(description: str) -> dict:
    return _nullable({"description": description, "maxLength": 500})


def _flag_prop() -> dict:
    return {
        "type": ["string", "null"],
        "description": "Flag color. An empty string or null clears the flag.",
        "enum": _FLAG_ENUM,
    }


_CLEARED_ENUM = ["cleared", "uncleared", "reconciled"]
_FLAG_ENUM = ["red", "orange", "yellow", "green", "blue", "purple", "", None]


def _subtransactions_prop() -> dict:
    return {
        "type": "array",
        "description": "Split lines. Leave the parent category_id null; amounts must sum to amount.",
        "items": {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "integer",
                    "description": "Line amount in milliunits (outflows are negative).",
                },
                "payee_id": _nullable(_payee_id_ref()),
                "payee_name": _payee_name_prop(),
                "category_id": _nullable(_category_id_ref()),
                "memo": _memo_prop("Memo for this line, up to 500 characters."),
            },
            "required": ["amount"],
        },
    }


def _txn_item_props() -> dict:
    return {
        "account_id": _id_ref(
            "ynab.list_accounts", "Account ID from ynab.list_accounts."
        ),
        "date": {"type": "string", "description": "Transaction date as YYYY-MM-DD."},
        "amount": {
            "type": "integer",
            "description": "Amount in milliunits (outflows are negative).",
        },
        "payee_id": _nullable(_payee_id_ref()),
        "payee_name": _payee_name_prop(),
        "category_id": _nullable(_category_id_ref()),
        "memo": _memo_prop("Transaction memo, up to 500 characters."),
        "cleared": {
            "type": "string",
            "description": "Cleared status.",
            "enum": _CLEARED_ENUM,
        },
        "approved": {"type": "boolean", "description": "Whether it is approved."},
        "flag_color": _flag_prop(),
    }


def _scheduled_id_ref() -> dict:
    return _id_ref(
        "ynab.list_scheduled_transactions",
        "Scheduled transaction ID from ynab.list_scheduled_transactions.",
    )


def _scheduled_write_props() -> dict:
    props = _txn_item_props()
    for unsupported in ("cleared", "approved"):
        props.pop(unsupported)
    props["date"] = {
        "type": "string",
        "description": "Next occurrence as YYYY-MM-DD, up to 5 years ahead.",
    }
    props["frequency"] = {
        "type": "string",
        "description": "How often it repeats. Defaults to never.",
        "enum": [
            "never",
            "daily",
            "weekly",
            "everyOtherWeek",
            "twiceAMonth",
            "every4Weeks",
            "monthly",
            "everyOtherMonth",
            "every3Months",
            "every4Months",
            "twiceAYear",
            "yearly",
            "everyOtherYear",
        ],
    }
    return props


CAPABILITIES = [
    {
        "capability_id": "ynab.get_user",
        "provider": "ynab",
        "description": "Get the ID of the YNAB user who owns the access token",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_budgets",
        "provider": "ynab",
        "description": "List the user's budgets",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_accounts": {
                    "type": "boolean",
                    "description": "Set true to include each budget's accounts.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_budget",
        "provider": "ynab",
        "description": "Fetch full budget contents (with optional delta sync)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_budget_settings",
        "provider": "ynab",
        "description": "Get a budget's date and currency format settings",
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_prop()},
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_accounts",
        "provider": "ynab",
        "description": "List accounts in a budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_account",
        "provider": "ynab",
        "description": "Get a single account and its balances",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "account_id": _id_ref(
                    "ynab.list_accounts", "Account ID from ynab.list_accounts."
                ),
            },
            "required": ["budget_id", "account_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_account",
        "provider": "ynab",
        "description": "Create an unlinked account with a starting balance in milliunits",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "name": {"type": "string", "description": "Name for the new account."},
                "type": {
                    "type": "string",
                    "description": "Account type.",
                    "enum": [
                        "checking",
                        "savings",
                        "cash",
                        "creditCard",
                        "otherAsset",
                        "otherLiability",
                    ],
                },
                "balance": {
                    "type": "integer",
                    "description": "Starting balance in milliunits, e.g. 1234500 for 1234.50.",
                },
            },
            "required": ["budget_id", "name", "type", "balance"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_categories",
        "provider": "ynab",
        "description": "List category groups and categories in a budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_category",
        "provider": "ynab",
        "description": "Get a category with its amounts for the current month",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "category_id": _category_id_ref(),
            },
            "required": ["budget_id", "category_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_category",
        "provider": "ynab",
        "description": "Create a category in a category group, optionally with a target",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "category_group_id": _category_group_id_ref(),
                **_category_write_props(),
            },
            "required": ["budget_id", "name", "category_group_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_category",
        "provider": "ynab",
        "description": "Rename, move, or change the note or target of a category",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "category_id": _category_id_ref(),
                "category_group_id": _id_ref(
                    "ynab.list_categories",
                    "Category group ID from ynab.list_categories to move the category to.",
                ),
                **_category_write_props(),
                "remove_goal": {
                    "type": "boolean",
                    "description": "Set true to remove the category's target.",
                },
            },
            "required": ["budget_id", "category_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_month_category",
        "provider": "ynab",
        "description": "Get a category's assigned, activity, and available amounts for a month",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "month": _month_prop(),
                "category_id": _category_id_ref(),
            },
            "required": ["budget_id", "month", "category_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_month_category",
        "provider": "ynab",
        "description": "Set the amount assigned to a category for a month (milliunits)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "month": _month_prop(),
                "category_id": _category_id_ref(),
                "budgeted": {
                    "type": "integer",
                    "description": "Amount to assign in milliunits, e.g. 250000 for 250.00.",
                },
            },
            "required": ["budget_id", "month", "category_id", "budgeted"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_category_group",
        "provider": "ynab",
        "description": "Add a group to hold categories, up to 50 characters",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Group name, up to 50 characters.",
                    "maxLength": 50,
                },
            },
            "required": ["budget_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_category_group",
        "provider": "ynab",
        "description": "Rename a category group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "category_group_id": _category_group_id_ref(),
                "name": {
                    "type": "string",
                    "description": "New group name, up to 50 characters.",
                    "maxLength": 50,
                },
            },
            "required": ["budget_id", "category_group_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_payees",
        "provider": "ynab",
        "description": "List payees in a budget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_payee",
        "provider": "ynab",
        "description": "Get a payee's name and linked transfer account",
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_prop(), "payee_id": _payee_id_ref()},
            "required": ["budget_id", "payee_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_payee",
        "provider": "ynab",
        "description": "Add a payee by name for use on transactions",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Payee name, up to 500 characters.",
                    "maxLength": 500,
                },
            },
            "required": ["budget_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_payee",
        "provider": "ynab",
        "description": "Rename a payee",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "payee_id": _payee_id_ref(),
                "name": {
                    "type": "string",
                    "description": "New payee name, up to 500 characters.",
                    "maxLength": 500,
                },
            },
            "required": ["budget_id", "payee_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_payee_locations",
        "provider": "ynab",
        "description": "List GPS locations recorded for payees by the mobile apps",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "payee_id": _id_ref(
                    "ynab.list_payees",
                    "Payee ID from ynab.list_payees to list only that payee's locations.",
                ),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_payee_location",
        "provider": "ynab",
        "description": "Get the coordinates recorded for one payee location",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "payee_location_id": _id_ref(
                    "ynab.list_payee_locations",
                    "Payee location ID from ynab.list_payee_locations.",
                ),
            },
            "required": ["budget_id", "payee_location_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_months",
        "provider": "ynab",
        "description": "List budget months with income, assigned, activity, and Ready to Assign",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_month",
        "provider": "ynab",
        "description": "Get one budget month including every category's amounts",
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_prop(), "month": _month_prop()},
            "required": ["budget_id", "month"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_money_movements",
        "provider": "ynab",
        "description": "List money moved between categories, optionally for one month",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "month": {
                    **_month_prop(),
                    "description": "Limit to this month, e.g. 2026-04-01 or 'current'. Omit for all.",
                },
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_money_movement_groups",
        "provider": "ynab",
        "description": "List groups of money movements made together, optionally for one month",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "month": {
                    **_month_prop(),
                    "description": "Limit to this month, e.g. 2026-04-01 or 'current'. Omit for all.",
                },
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_transactions",
        "provider": "ynab",
        "description": "List transactions, optionally filtered by account/category/payee",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "account_id": {"type": "string"},
                "category_id": {"type": "string"},
                "payee_id": {"type": "string"},
                "since_date": {"type": "string", "description": "YYYY-MM-DD"},
                "until_date": {
                    "type": "string",
                    "description": "Only transactions on or before this date, as YYYY-MM-DD.",
                },
                "month": {
                    **_month_prop(),
                    "description": "Only this month, e.g. 2026-04-01. Not combinable with account, category, or payee.",
                },
                "type": {"type": "string", "enum": ["uncategorized", "unapproved"]},
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_transaction",
        "provider": "ynab",
        "description": "Fetch a single transaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "transaction_id": {"type": "string"},
            },
            "required": ["budget_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_transaction",
        "provider": "ynab",
        "description": "Create a transaction (amount in milliunits, e.g. -$12.34 = -12340)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "account_id": {
                    "type": "string",
                    "x-enum-from": "ynab.list_accounts",
                },
                "date": {"type": "string", "description": "YYYY-MM-DD"},
                "amount": {
                    "type": "integer",
                    "description": "Amount in milliunits (outflows are negative).",
                },
                "payee_id": _nullable(_payee_id_ref()),
                "payee_name": _payee_name_prop(),
                "category_id": _nullable(_category_id_ref()),
                "memo": _memo_prop("Transaction memo, up to 500 characters."),
                "cleared": {
                    "type": "string",
                    "enum": ["cleared", "uncleared", "reconciled"],
                },
                "approved": {"type": "boolean"},
                "flag_color": _flag_prop(),
                "import_id": {
                    "type": "string",
                    "description": "Idempotency key, up to 36 chars. Without it a retry may duplicate.",
                    "maxLength": 36,
                },
                "subtransactions": _subtransactions_prop(),
            },
            "required": ["budget_id", "account_id", "date", "amount"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_transactions",
        "provider": "ynab",
        "description": "Create several transactions in one call (amounts in milliunits)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "transactions": {
                    "type": "array",
                    "description": "Transactions to create.",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            **_txn_item_props(),
                            "import_id": {
                                "type": "string",
                                "description": "Idempotency key, up to 36 chars. Without it a retry may duplicate.",
                                "maxLength": 36,
                            },
                            "subtransactions": _subtransactions_prop(),
                        },
                        "required": ["account_id", "date", "amount"],
                    },
                },
            },
            "required": ["budget_id", "transactions"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_transactions",
        "provider": "ynab",
        "description": "Update several transactions in one call, matched by id or import_id",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "transactions": {
                    "type": "array",
                    "description": "Changes to apply. Each needs id or import_id, not both.",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": _id_ref(
                                "ynab.list_transactions",
                                "Transaction ID from ynab.list_transactions.",
                            ),
                            "import_id": {
                                "type": "string",
                                "description": "import_id of the transaction to update.",
                            },
                            **_txn_item_props(),
                        },
                    },
                },
            },
            "required": ["budget_id", "transactions"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.import_transactions",
        "provider": "ynab",
        "description": "Import new transactions from all bank-linked accounts in a budget",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_prop()},
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_transaction",
        "provider": "ynab",
        "description": "Update fields on a transaction",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "transaction_id": {
                    "type": "string",
                    "x-enum-from": "ynab.list_transactions",
                },
                "account_id": {
                    "type": "string",
                    "x-enum-from": "ynab.list_accounts",
                },
                "date": {"type": "string"},
                "amount": {"type": "integer"},
                "payee_id": _nullable(_payee_id_ref()),
                "payee_name": _payee_name_prop(),
                "category_id": _nullable(_category_id_ref()),
                "memo": _memo_prop("Transaction memo, up to 500 characters."),
                "cleared": {
                    "type": "string",
                    "enum": ["cleared", "uncleared", "reconciled"],
                },
                "approved": {"type": "boolean"},
                "flag_color": {
                    "type": ["string", "null"],
                    "description": "Flag color. An empty string or null clears the flag.",
                },
            },
            "required": ["budget_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.delete_transaction",
        "provider": "ynab",
        "description": "Delete a transaction",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "transaction_id": {
                    "type": "string",
                    "x-enum-from": "ynab.list_transactions",
                },
            },
            "required": ["budget_id", "transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.list_scheduled_transactions",
        "provider": "ynab",
        "description": "List scheduled (recurring or future) transactions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "last_knowledge_of_server": _delta_prop(),
            },
            "required": ["budget_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.get_scheduled_transaction",
        "provider": "ynab",
        "description": "Get the schedule, amount, and splits of one scheduled transaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "scheduled_transaction_id": _scheduled_id_ref(),
            },
            "required": ["budget_id", "scheduled_transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.create_scheduled_transaction",
        "provider": "ynab",
        "description": "Create a scheduled transaction (amount in milliunits; splits not supported)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"budget_id": _budget_id_prop(), **_scheduled_write_props()},
            "required": ["budget_id", "account_id", "date"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.update_scheduled_transaction",
        "provider": "ynab",
        "description": "Update a scheduled transaction (account_id and date are always required)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "scheduled_transaction_id": _scheduled_id_ref(),
                **_scheduled_write_props(),
            },
            "required": ["budget_id", "scheduled_transaction_id", "account_id", "date"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "ynab.delete_scheduled_transaction",
        "provider": "ynab",
        "description": "Remove a scheduled transaction so it no longer posts",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "budget_id": _budget_id_prop(),
                "scheduled_transaction_id": _scheduled_id_ref(),
            },
            "required": ["budget_id", "scheduled_transaction_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]
