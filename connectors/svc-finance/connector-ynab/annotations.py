"""Effect and scope annotations for the YNAB capabilities."""

SCOPE_ROLES = [
    {
        "name": "budget",
        "label": "YNAB budget",
        "description": "Budget ID the call acts on, or last-used",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "ynab.create_account": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.create_category": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.create_category_group": {
        "effect": "write",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.create_payee": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.create_scheduled_transaction": {
        "effect": "write",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.create_transaction": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.create_transactions": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.delete_scheduled_transaction": {
        "effect": "destructive",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.delete_transaction": {
        "effect": "destructive",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.get_account": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_budget": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_budget_settings": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_category": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_month": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_month_category": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_payee": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_payee_location": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_scheduled_transaction": {
        "effect": "read",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.get_transaction": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.get_user": {"effect": "read", "unscoped": True},
    "ynab.import_transactions": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.list_accounts": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_budgets": {"effect": "read"},
    "ynab.list_categories": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_money_movement_groups": {
        "effect": "read",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.list_money_movements": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_months": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_payee_locations": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_payees": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.list_scheduled_transactions": {
        "effect": "read",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.list_transactions": {"effect": "read", "scopes": {"budget_id": "budget"}},
    "ynab.update_category": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.update_category_group": {
        "effect": "write",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.update_month_category": {
        "effect": "write",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.update_payee": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.update_scheduled_transaction": {
        "effect": "write",
        "scopes": {"budget_id": "budget"},
    },
    "ynab.update_transaction": {"effect": "write", "scopes": {"budget_id": "budget"}},
    "ynab.update_transactions": {"effect": "write", "scopes": {"budget_id": "budget"}},
}
