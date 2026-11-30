"""Effect and scope annotations for the 1Password Connect capabilities."""

SCOPE_ROLES = [
    {
        "name": "vault",
        "label": "1Password vault",
        "description": "Vault ID whose items the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "one_password.create_item": {"effect": "write", "scopes": {"vault_id": "vault"}},
    "one_password.delete_item": {
        "effect": "destructive",
        "scopes": {"vault_id": "vault"},
    },
    "one_password.get_item": {"effect": "read", "scopes": {"vault_id": "vault"}},
    "one_password.get_item_file": {"effect": "read", "scopes": {"vault_id": "vault"}},
    "one_password.get_item_file_content": {
        "effect": "read",
        "scopes": {"vault_id": "vault"},
    },
    "one_password.get_metrics": {"effect": "read", "unscoped": True},
    "one_password.get_server_health": {"effect": "read", "unscoped": True},
    "one_password.get_vault": {"effect": "read", "scopes": {"vault_id": "vault"}},
    "one_password.health": {"effect": "read", "unscoped": True},
    "one_password.list_activity": {"effect": "read"},
    "one_password.list_item_files": {"effect": "read", "scopes": {"vault_id": "vault"}},
    "one_password.list_items": {"effect": "read", "scopes": {"vault_id": "vault"}},
    "one_password.list_vaults": {"effect": "read"},
    "one_password.patch_item": {
        "effect": "destructive",
        "scopes": {"vault_id": "vault"},
    },
    "one_password.update_item": {
        "effect": "destructive",
        "scopes": {"vault_id": "vault"},
    },
}
