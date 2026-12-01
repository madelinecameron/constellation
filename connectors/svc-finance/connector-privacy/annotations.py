"""Effect and scope annotations for the Privacy.com capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "privacy.create_card": {"effect": "write"},
    "privacy.get_card": {"effect": "read"},
    "privacy.get_event": {"effect": "read"},
    "privacy.get_status": {"effect": "read", "unscoped": True},
    "privacy.get_transaction": {"effect": "read"},
    "privacy.list_cards": {"effect": "read"},
    "privacy.list_events": {"effect": "read"},
    "privacy.list_funding_sources": {"effect": "read"},
    "privacy.list_transactions": {"effect": "read"},
    "privacy.share_card": {"effect": "destructive"},
    "privacy.update_card": {"effect": "destructive"},
}
