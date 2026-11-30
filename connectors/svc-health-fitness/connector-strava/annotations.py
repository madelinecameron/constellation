"""Effect annotations for the Strava capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "strava.create_activity": {"effect": "write"},
    "strava.explore_segments": {"effect": "read"},
    "strava.get_activity": {"effect": "read"},
    "strava.get_activity_streams": {"effect": "read"},
    "strava.get_activity_zones": {"effect": "read"},
    "strava.get_athlete": {"effect": "read", "unscoped": True},
    "strava.get_athlete_stats": {"effect": "read"},
    "strava.get_athlete_zones": {"effect": "read"},
    "strava.get_club": {"effect": "read"},
    "strava.get_gear": {"effect": "read"},
    "strava.get_route": {"effect": "read"},
    "strava.get_route_streams": {"effect": "read"},
    "strava.get_segment": {"effect": "read"},
    "strava.get_segment_effort": {"effect": "read"},
    "strava.get_segment_effort_streams": {"effect": "read"},
    "strava.get_segment_streams": {"effect": "read"},
    "strava.get_upload": {"effect": "read"},
    "strava.list_activities": {"effect": "read"},
    "strava.list_activity_comments": {"effect": "read"},
    "strava.list_activity_kudoers": {"effect": "read"},
    "strava.list_activity_laps": {"effect": "read"},
    "strava.list_clubs": {"effect": "read"},
    "strava.list_routes": {"effect": "read"},
    "strava.list_segment_efforts": {"effect": "read"},
    "strava.list_segments": {"effect": "read"},
    "strava.star_segment": {"effect": "write"},
    "strava.update_activity": {"effect": "write"},
    "strava.update_athlete": {"effect": "write"},
}
