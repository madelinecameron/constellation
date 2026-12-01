"""Effect and scope annotations for the Statuspage capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "Statuspage organization",
        "description": "Organization ID whose team members the call manages",
        "case_insensitive": False,
    },
    {
        "name": "page",
        "label": "Status page",
        "description": "Page ID (from list_pages) of the status page the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "statuspage.add_component_page_access_users": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.add_metric_data": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.add_metrics_data": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.add_page_access_group_components": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.add_page_access_user_components": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.add_page_access_user_metrics": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.count_subscribers": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.create_component": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.create_component_group": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_incident": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.create_incident_subscriber": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_incident_template": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_metrics_provider": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_page_access_group": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_page_access_user": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_postmortem": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_provider_metric": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_scheduled_maintenance": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.create_subscriber": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.create_user": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "statuspage.delete_component": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_component_group": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_incident": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_incident_subscriber": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_metric": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_metrics_provider": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_page_access_group": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_page_access_user": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_postmortem": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_subscriber": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.delete_user": {
        "effect": "destructive",
        "scopes": {"organization_id": "organization"},
    },
    "statuspage.get_component": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_component_group": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_component_group_uptime": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_component_uptime": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_incident": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_incident_subscriber": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_metric": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_metrics_provider": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_page": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_page_access_group": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_page_access_user": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_status_embed_config": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_subscriber": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.get_subscriber_histogram": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.get_user_permissions": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "statuspage.list_active_maintenances": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_component_groups": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_components": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.list_incident_subscribers": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_incident_templates": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_incidents": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.list_metrics": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.list_metrics_providers": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_page_access_group_components": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_page_access_groups": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_page_access_user_components": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_page_access_user_metrics": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_page_access_users": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_pages": {"effect": "read"},
    "statuspage.list_postmortems": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.list_provider_metrics": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_scheduled_maintenances": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_subscribers": {"effect": "read", "scopes": {"page_id": "page"}},
    "statuspage.list_unresolved_incidents": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_unsubscribed_subscribers": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_upcoming_maintenances": {
        "effect": "read",
        "scopes": {"page_id": "page"},
    },
    "statuspage.list_users": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "statuspage.publish_postmortem": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.reactivate_subscribers": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.remove_page_access_group_component": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.remove_page_access_user_component": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.remove_page_access_user_metric": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.replace_page_access_group_components": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.replace_page_access_user_components": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.replace_page_access_user_metrics": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.resend_incident_subscriber_confirmation": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.resend_subscriber_confirmation": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.resend_subscriber_confirmations": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.reset_metric_data": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.revert_postmortem": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.unsubscribe_subscribers": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_component": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.update_component_group": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_incident": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.update_incident_update": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_metric": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.update_metrics_provider": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_page": {"effect": "write", "scopes": {"page_id": "page"}},
    "statuspage.update_page_access_group": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_page_access_user": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_status_embed_config": {
        "effect": "write",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_subscriber": {
        "effect": "destructive",
        "scopes": {"page_id": "page"},
    },
    "statuspage.update_user_permissions": {
        "effect": "destructive",
        "scopes": {"organization_id": "organization"},
    },
}
