"""Effect annotations for the Patreon capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "patreon.create_live": {"effect": "write"},
    "patreon.create_webhook": {"effect": "write"},
    "patreon.delete_webhook": {"effect": "destructive"},
    "patreon.get_campaign": {"effect": "read"},
    "patreon.get_identity": {"effect": "read", "unscoped": True},
    "patreon.get_live": {"effect": "read"},
    "patreon.get_member": {"effect": "read"},
    "patreon.get_post": {"effect": "read"},
    "patreon.list_benefits": {"effect": "read"},
    "patreon.list_goals": {"effect": "read"},
    "patreon.list_live_access_rules": {"effect": "read"},
    "patreon.list_members": {"effect": "read"},
    "patreon.list_my_campaigns": {"effect": "read"},
    "patreon.list_my_pledges": {"effect": "read"},
    "patreon.list_posts": {"effect": "read"},
    "patreon.list_tiers": {"effect": "read"},
    "patreon.list_webhooks": {"effect": "read"},
    "patreon.update_live_state": {"effect": "destructive"},
    "patreon.update_webhook": {"effect": "write"},
}
