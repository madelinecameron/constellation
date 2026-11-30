"""Effect and scope annotations for the Zapier NLA capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "zapier_nla.execute_action": {"effect": "destructive"},
    "zapier_nla.get_execution_log": {"effect": "read"},
    "zapier_nla.list_actions": {"effect": "read"},
    "zapier_nla.preview_action": {"effect": "read"},
}
