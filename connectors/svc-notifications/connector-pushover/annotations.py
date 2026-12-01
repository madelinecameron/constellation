"""Effect annotations for the Pushover capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "pushover.add_group_user": {"effect": "write"},
    "pushover.assign_license": {"effect": "destructive"},
    "pushover.cancel_emergency": {"effect": "destructive"},
    "pushover.cancel_emergency_by_tag": {"effect": "destructive"},
    "pushover.create_group": {"effect": "write"},
    "pushover.disable_group_user": {"effect": "write"},
    "pushover.enable_group_user": {"effect": "write"},
    "pushover.get_app_limits": {"effect": "read", "unscoped": True},
    "pushover.get_group": {"effect": "read"},
    "pushover.get_license_credits": {"effect": "read", "unscoped": True},
    "pushover.get_receipt": {"effect": "read"},
    "pushover.list_groups": {"effect": "read"},
    "pushover.list_sounds": {"effect": "read", "unscoped": True},
    "pushover.migrate_subscription": {"effect": "destructive"},
    "pushover.remove_group_user": {"effect": "destructive"},
    "pushover.rename_group": {"effect": "write"},
    "pushover.send_glance": {"effect": "write"},
    "pushover.send_message": {"effect": "write"},
    "pushover.validate_user": {"effect": "read"},
}
