"""Effect annotations for the Splitwise capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "splitwise.add_user_to_group": {"effect": "write"},
    "splitwise.create_comment": {"effect": "write"},
    "splitwise.create_expense": {"effect": "write"},
    "splitwise.create_friend": {"effect": "write"},
    "splitwise.create_friends": {"effect": "write"},
    "splitwise.create_group": {"effect": "write"},
    "splitwise.delete_comment": {"effect": "destructive"},
    "splitwise.delete_expense": {"effect": "destructive"},
    "splitwise.delete_friend": {"effect": "destructive"},
    "splitwise.delete_group": {"effect": "destructive"},
    "splitwise.get_current_user": {"effect": "read", "unscoped": True},
    "splitwise.get_expense": {"effect": "read"},
    "splitwise.get_friend": {"effect": "read"},
    "splitwise.get_group": {"effect": "read"},
    "splitwise.get_notifications": {"effect": "read"},
    "splitwise.get_user": {"effect": "read"},
    "splitwise.list_categories": {"effect": "read", "unscoped": True},
    "splitwise.list_comments": {"effect": "read"},
    "splitwise.list_currencies": {"effect": "read", "unscoped": True},
    "splitwise.list_expenses": {"effect": "read"},
    "splitwise.list_friends": {"effect": "read"},
    "splitwise.list_groups": {"effect": "read"},
    "splitwise.record_payment": {"effect": "write"},
    "splitwise.remove_user_from_group": {"effect": "destructive"},
    "splitwise.undelete_expense": {"effect": "write"},
    "splitwise.undelete_group": {"effect": "write"},
    "splitwise.update_expense": {"effect": "write"},
    "splitwise.update_user": {"effect": "write"},
}
