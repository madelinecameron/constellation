"""Effect and scope annotations for the Fitbit capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "fitbit.get_body_weight": {"effect": "read"},
    "fitbit.get_daily_activity_summary": {"effect": "read"},
    "fitbit.get_heart_rate_intraday": {"effect": "read"},
    "fitbit.get_heart_rate_time_series": {"effect": "read"},
    "fitbit.get_lifetime_stats": {"effect": "read"},
    "fitbit.get_profile": {"effect": "read", "unscoped": True},
    "fitbit.get_sleep_log": {"effect": "read"},
    "fitbit.get_steps_time_series": {"effect": "read"},
    "fitbit.list_activity_logs": {"effect": "read"},
    "fitbit.list_devices": {"effect": "read"},
    "fitbit.list_sleep_logs": {"effect": "read"},
    "fitbit.log_water": {"effect": "write"},
}
