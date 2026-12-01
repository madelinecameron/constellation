"""Effect annotations for the LastPass capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "lastpass.add_user": {"effect": "write"},
    "lastpass.add_user_to_group": {"effect": "write"},
    "lastpass.delete_user": {"effect": "destructive"},
    "lastpass.destroy_user_sessions": {"effect": "destructive"},
    "lastpass.disable_mfa": {"effect": "destructive"},
    "lastpass.disable_user": {"effect": "write"},
    "lastpass.enable_user": {"effect": "write"},
    "lastpass.get_activity": {"effect": "read"},
    "lastpass.get_detailed_shared_folders": {"effect": "read"},
    "lastpass.get_groups": {"effect": "read"},
    "lastpass.get_shared_folders": {"effect": "read"},
    "lastpass.get_users": {"effect": "read"},
    "lastpass.reinvite_user": {"effect": "write"},
    "lastpass.remove_user_from_group": {"effect": "destructive"},
    "lastpass.require_password_change": {"effect": "destructive"},
    "lastpass.reset_password": {"effect": "write"},
    "lastpass.update_user": {"effect": "write"},
    "lastpass.update_user_email": {"effect": "write"},
}
