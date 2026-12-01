"""Effect and scope annotations for the PrintNode capabilities."""

SCOPE_ROLES = [
    {
        "name": "account",
        "label": "PrintNode child account",
        "description": "Child account ID or email the call acts as",
        "case_insensitive": True,
    },
    {
        "name": "computer",
        "label": "PrintNode computer",
        "description": "Computer (workstation) ID whose printers and scales the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "printer",
        "label": "PrintNode printer",
        "description": "Printer ID the call prints to or reads",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "printnode.cancel_print_job": {
        "effect": "destructive",
        "scopes": {"child_account_id": "account", "child_account_email": "account"},
    },
    "printnode.cancel_printer_jobs": {
        "effect": "destructive",
        "scopes": {"printer_id": "printer"},
    },
    "printnode.create_child_account": {"effect": "write"},
    "printnode.create_print_job": {
        "effect": "write",
        "scopes": {
            "printer_id": "printer",
            "child_account_id": "account",
            "child_account_email": "account",
        },
    },
    "printnode.create_webhook": {"effect": "write"},
    "printnode.delete_account_tag": {"effect": "destructive"},
    "printnode.delete_api_key": {"effect": "destructive"},
    "printnode.delete_child_account": {"effect": "destructive"},
    "printnode.delete_computer": {
        "effect": "destructive",
        "scopes": {"computer_id": "computer"},
    },
    "printnode.delete_webhook": {"effect": "destructive"},
    "printnode.get_account": {
        "effect": "read",
        "scopes": {"child_account_id": "account", "child_account_email": "account"},
    },
    "printnode.get_account_tag": {"effect": "read"},
    "printnode.get_child_account_state": {"effect": "read"},
    "printnode.get_computer": {"effect": "read", "scopes": {"computer_id": "computer"}},
    "printnode.get_latest_client_download": {"effect": "read", "unscoped": True},
    "printnode.get_print_job": {
        "effect": "read",
        "scopes": {"child_account_id": "account", "child_account_email": "account"},
    },
    "printnode.get_printer": {
        "effect": "read",
        "scopes": {
            "printer_id": "printer",
            "child_account_id": "account",
            "child_account_email": "account",
        },
    },
    "printnode.get_scale": {"effect": "read", "scopes": {"computer_id": "computer"}},
    "printnode.list_child_accounts": {"effect": "read"},
    "printnode.list_client_downloads": {"effect": "read"},
    "printnode.list_computers": {
        "effect": "read",
        "scopes": {"child_account_id": "account", "child_account_email": "account"},
    },
    "printnode.list_controllable_accounts": {"effect": "read"},
    "printnode.list_print_job_states": {"effect": "read"},
    "printnode.list_print_jobs": {
        "effect": "read",
        "scopes": {
            "printer_id": "printer",
            "child_account_id": "account",
            "child_account_email": "account",
        },
    },
    "printnode.list_printers": {
        "effect": "read",
        "scopes": {
            "computer_id": "computer",
            "child_account_id": "account",
            "child_account_email": "account",
        },
    },
    "printnode.list_scales": {
        "effect": "read",
        "scopes": {
            "computer_id": "computer",
            "child_account_id": "account",
            "child_account_email": "account",
        },
    },
    "printnode.list_webhooks": {"effect": "read"},
    "printnode.set_account_tag": {"effect": "destructive"},
    "printnode.set_child_account_state": {"effect": "write"},
    "printnode.set_client_download_enabled": {"effect": "write"},
    "printnode.update_child_account": {"effect": "destructive"},
    "printnode.update_webhook": {"effect": "write"},
}
