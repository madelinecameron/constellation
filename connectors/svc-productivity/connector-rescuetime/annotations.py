"""Effect annotations for the RescueTime capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "rescuetime.create_highlight": {"effect": "write"},
    "rescuetime.end_focustime": {"effect": "write"},
    "rescuetime.get_activities_breakdown": {"effect": "read"},
    "rescuetime.get_categories_breakdown": {"effect": "read"},
    "rescuetime.get_document_breakdown": {"effect": "read"},
    "rescuetime.get_efficiency": {"effect": "read"},
    "rescuetime.get_overview_breakdown": {"effect": "read"},
    "rescuetime.get_productivity_breakdown": {"effect": "read"},
    "rescuetime.get_summary": {"effect": "read"},
    "rescuetime.list_activities": {"effect": "read"},
    "rescuetime.list_alert_definitions": {"effect": "read"},
    "rescuetime.list_alerts": {"effect": "read"},
    "rescuetime.list_focustime_ended": {"effect": "read"},
    "rescuetime.list_focustime_sessions": {"effect": "read"},
    "rescuetime.list_focustime_started": {"effect": "read"},
    "rescuetime.list_highlights": {"effect": "read"},
    "rescuetime.list_offline_time": {"effect": "read"},
    "rescuetime.log_offline_time": {"effect": "write"},
    "rescuetime.start_focustime": {"effect": "write"},
}
