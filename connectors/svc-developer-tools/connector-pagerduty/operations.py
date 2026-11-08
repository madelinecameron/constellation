"""Declarative routes for PagerDuty REST capabilities that need no custom shaping.

Each ``Op`` maps a capability to one HTTP call. ``{name}`` placeholders in
``path`` are filled from params and percent-encoded. Query and body specs are
``"param"`` or ``"param:wire_name"``; a list value for a query param without an
explicit wire name is sent as ``param[]``. ``page`` adds limit/offset/total paging
and ``offset_page`` adds limit/offset only. ``defaults`` are ``(field, value)``
pairs written into the body object when the caller leaves the field out.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Op:
    method: str
    path: str
    key: str | None = None
    query: tuple = ()
    page: bool = False
    offset_page: bool = False
    required_query: tuple = ()
    body: str | None = None
    obj_type: str | None = None
    fields: tuple = ()
    refs: tuple = ()
    top: tuple = ()
    top_refs: tuple = ()
    required_body: tuple = ()
    actor: bool = False
    mask: tuple = ()
    defaults: tuple = ()


def _get(path, key=None, query=(), page=False, **kw):
    return Op("GET", path, key=key, query=query, page=page, **kw)


def _delete(path, query=(), **kw):
    return Op("DELETE", path, query=query, **kw)


_AUDIT_QUERY = ("since", "until", "cursor", "limit")
_FIELD_QUERY = ("include",)

OPS = {
    # --- Incidents ---
    "pagerduty.incidents.merge": Op(
        "PUT",
        "/incidents/{incident_id}/merge",
        key="incident",
        top_refs=(("source_incident_ids", "source_incidents", "incident_reference"),),
        required_body=("source_incident_ids",),
        actor=True,
    ),
    "pagerduty.incidents.get_alert": _get(
        "/incidents/{incident_id}/alerts/{alert_id}", key="alert"
    ),
    "pagerduty.incidents.update_alert": Op(
        "PUT",
        "/incidents/{incident_id}/alerts/{alert_id}",
        key="alert",
        body="alert",
        obj_type="alert",
        fields=("status",),
        refs=(("target_incident_id", "incident", "incident_reference"),),
        actor=True,
    ),
    "pagerduty.incidents.list_business_service_impacts": _get(
        "/incidents/{incident_id}/business_services/impacts", key="services"
    ),
    "pagerduty.incidents.set_business_service_impact": Op(
        "PUT",
        "/incidents/{incident_id}/business_services/{business_service_id}/impacts",
        top=("relation",),
        required_body=("relation",),
    ),
    "pagerduty.incidents.get_custom_field_values": _get(
        "/incidents/{incident_id}/custom_fields/values", key="custom_fields"
    ),
    "pagerduty.incidents.set_custom_field_values": Op(
        "PUT",
        "/incidents/{incident_id}/custom_fields/values",
        key="custom_fields",
        top=("custom_fields",),
        required_body=("custom_fields",),
    ),
    "pagerduty.incidents.list_log_entries": _get(
        "/incidents/{incident_id}/log_entries",
        key="log_entries",
        query=("since", "until", "time_zone", "is_overview", "include"),
        page=True,
    ),
    "pagerduty.incidents.list_notes": _get(
        "/incidents/{incident_id}/notes", key="notes"
    ),
    "pagerduty.incidents.update_note": Op(
        "PUT",
        "/incidents/{incident_id}/notes/{note_id}",
        key="note",
        body="note",
        fields=("content",),
        required_body=("content",),
        actor=True,
    ),
    "pagerduty.incidents.delete_note": _delete(
        "/incidents/{incident_id}/notes/{note_id}"
    ),
    "pagerduty.incidents.get_outlier": _get(
        "/incidents/{incident_id}/outlier_incident",
        key="outlier_incident",
        query=("since", "additional_details"),
    ),
    "pagerduty.incidents.list_past": _get(
        "/incidents/{incident_id}/past_incidents",
        key="past_incidents",
        query=("limit", "total"),
    ),
    "pagerduty.incidents.list_related": _get(
        "/incidents/{incident_id}/related_incidents",
        key="related_incidents",
        query=("additional_details",),
    ),
    "pagerduty.incidents.list_related_change_events": _get(
        "/incidents/{incident_id}/related_change_events",
        key="change_events",
        query=("limit",),
    ),
    "pagerduty.incidents.get_scribe_transcripts": _get(
        "/incidents/{incident_id}/scribe_transcripts",
        key="scribe_transcripts",
        query=("format",),
    ),
    "pagerduty.incidents.create_status_update": Op(
        "POST",
        "/incidents/{incident_id}/status_updates",
        key="status_update",
        top=("message", "subject", "html_message"),
        required_body=("message",),
        actor=True,
    ),
    "pagerduty.incidents.list_status_update_subscribers": _get(
        "/incidents/{incident_id}/status_updates/subscribers", key="subscribers"
    ),
    "pagerduty.incidents.add_status_update_subscribers": Op(
        "POST",
        "/incidents/{incident_id}/status_updates/subscribers",
        key="subscriptions",
        top=("subscribers",),
        required_body=("subscribers",),
    ),
    "pagerduty.incidents.remove_status_update_subscribers": Op(
        "POST",
        "/incidents/{incident_id}/status_updates/unsubscribe",
        top=("subscribers",),
        required_body=("subscribers",),
    ),
    # --- Incident Reviews ---
    "pagerduty.incident_reviews.list": _get(
        "/incidents/reviews",
        key="incident_reviews",
        query=(
            "status:status",
            "status_not:status_not",
            "created_since",
            "created_until",
            "has_open_action_items",
            "cursor",
            "limit",
        ),
    ),
    "pagerduty.incident_reviews.list_all_action_items": _get(
        "/incidents/reviews/action_items",
        key="action_items",
        query=(
            "assignee:assignee",
            "status:status",
            "created_since",
            "created_until",
            "cursor",
            "limit",
        ),
    ),
    "pagerduty.incident_reviews.get": _get(
        "/incidents/{incident_id}/review", key="incident_review"
    ),
    "pagerduty.incident_reviews.create": Op(
        "POST",
        "/incidents/{incident_id}/review",
        key="incident_review",
        top=("title", "owner_user_id"),
        required_body=("title",),
    ),
    "pagerduty.incident_reviews.update": Op(
        "PUT",
        "/incidents/{incident_id}/review",
        key="incident_review",
        top=("title", "status"),
    ),
    "pagerduty.incident_reviews.list_action_items": _get(
        "/incidents/{incident_id}/review/action_items",
        key="action_items",
        query=("cursor", "limit"),
    ),
    "pagerduty.incident_reviews.add_marker": Op(
        "POST",
        "/incidents/{incident_id}/review/markers",
        key="marker",
        top=("title", "type", "notes"),
        required_body=("title", "notes"),
    ),
    # --- Incident Types ---
    "pagerduty.incident_types.list": _get(
        "/incidents/types", key="incident_types", query=("filter",)
    ),
    "pagerduty.incident_types.get": _get(
        "/incidents/types/{type_id_or_name}", key="incident_type"
    ),
    "pagerduty.incident_types.create": Op(
        "POST",
        "/incidents/types",
        key="incident_type",
        body="incident_type",
        fields=("name", "display_name", "parent_type", "enabled", "description"),
        required_body=("name", "display_name", "parent_type"),
    ),
    "pagerduty.incident_types.update": Op(
        "PUT",
        "/incidents/types/{type_id_or_name}",
        key="incident_type",
        body="incident_type",
        fields=("display_name", "enabled", "description"),
    ),
    "pagerduty.incident_types.list_custom_fields": _get(
        "/incidents/types/{type_id_or_name}/custom_fields",
        key="fields",
        query=_FIELD_QUERY,
    ),
    "pagerduty.incident_types.get_custom_field": _get(
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}",
        key="field",
        query=_FIELD_QUERY,
    ),
    "pagerduty.incident_types.create_custom_field": Op(
        "POST",
        "/incidents/types/{type_id_or_name}/custom_fields",
        key="field",
        body="field",
        fields=(
            "name",
            "display_name",
            "data_type",
            "field_type",
            "description",
            "enabled",
            "default_value",
            "field_options",
        ),
        required_body=("name", "display_name", "data_type", "field_type"),
    ),
    "pagerduty.incident_types.update_custom_field": Op(
        "PUT",
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}",
        key="field",
        body="field",
        fields=("display_name", "description", "enabled", "default_value"),
    ),
    "pagerduty.incident_types.delete_custom_field": _delete(
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}"
    ),
    "pagerduty.incident_types.list_field_options": _get(
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}/field_options",
        key="field_options",
    ),
    "pagerduty.incident_types.get_field_option": _get(
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}"
        "/field_options/{field_option_id}",
        key="field_option",
    ),
    "pagerduty.incident_types.create_field_option": Op(
        "POST",
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}/field_options",
        key="field_option",
        body="field_option",
        fields=("data",),
        required_body=("data",),
    ),
    "pagerduty.incident_types.update_field_option": Op(
        "PUT",
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}"
        "/field_options/{field_option_id}",
        key="field_option",
        body="field_option",
        fields=("data",),
        required_body=("data",),
    ),
    "pagerduty.incident_types.delete_field_option": _delete(
        "/incidents/types/{type_id_or_name}/custom_fields/{field_id}"
        "/field_options/{field_option_id}"
    ),
    # --- Services ---
    "pagerduty.services.create": Op(
        "POST",
        "/services",
        key="service",
        body="service",
        obj_type="service",
        fields=(
            "name",
            "description",
            "auto_resolve_timeout",
            "acknowledgement_timeout",
            "status",
            "incident_urgency_rule",
            "support_hours",
            "scheduled_actions",
            "alert_creation",
            "alert_grouping_parameters",
            "auto_pause_notifications_parameters",
        ),
        refs=(
            (
                "escalation_policy_id",
                "escalation_policy",
                "escalation_policy_reference",
            ),
            ("team_ids", "teams", "team_reference"),
        ),
        required_body=("name", "escalation_policy_id"),
    ),
    "pagerduty.services.update": Op(
        "PUT",
        "/services/{service_id}",
        key="service",
        body="service",
        obj_type="service",
        fields=(
            "name",
            "description",
            "auto_resolve_timeout",
            "acknowledgement_timeout",
            "status",
            "incident_urgency_rule",
            "support_hours",
            "scheduled_actions",
            "alert_creation",
            "alert_grouping_parameters",
            "auto_pause_notifications_parameters",
        ),
        refs=(
            (
                "escalation_policy_id",
                "escalation_policy",
                "escalation_policy_reference",
            ),
            ("team_ids", "teams", "team_reference"),
        ),
    ),
    "pagerduty.services.delete": _delete("/services/{service_id}"),
    "pagerduty.services.list_audit_records": _get(
        "/services/{service_id}/audit/records", key="records", query=_AUDIT_QUERY
    ),
    "pagerduty.services.list_change_events": _get(
        "/services/{service_id}/change_events",
        key="change_events",
        query=("since", "until", "team_ids", "integration_ids"),
        page=True,
    ),
    "pagerduty.services.get_custom_field_values": _get(
        "/services/{service_id}/custom_fields/values", key="custom_fields"
    ),
    "pagerduty.services.set_custom_field_values": Op(
        "PUT",
        "/services/{service_id}/custom_fields/values",
        key="custom_fields",
        top=("custom_fields",),
        required_body=("custom_fields",),
    ),
    "pagerduty.services.list_enablements": _get(
        "/services/{service_id}/enablements", key="enablements"
    ),
    "pagerduty.services.update_enablement": Op(
        "PUT",
        "/services/{service_id}/enablements/{feature_name}",
        key="enablement",
        body="enablement",
        fields=("enabled",),
        required_body=("enabled",),
    ),
    # integration_key is an Events API routing credential.
    "pagerduty.services.create_integration": Op(
        "POST",
        "/services/{service_id}/integrations",
        key="integration",
        body="integration",
        fields=(
            "integration_type:type",
            "name",
            "integration_email",
            "email_incident_creation",
            "email_filter_mode",
            "email_parsing_fallback",
        ),
        refs=(("vendor_id", "vendor", "vendor_reference"),),
        required_body=("integration_type",),
        mask=("integration_key",),
    ),
    "pagerduty.services.get_integration": _get(
        "/services/{service_id}/integrations/{integration_id}",
        key="integration",
        query=("include",),
        mask=("integration_key",),
    ),
    "pagerduty.services.update_integration": Op(
        "PUT",
        "/services/{service_id}/integrations/{integration_id}",
        key="integration",
        body="integration",
        fields=(
            "integration_type:type",
            "name",
            "integration_email",
            "email_incident_creation",
            "email_filter_mode",
            "email_parsing_fallback",
        ),
        refs=(("vendor_id", "vendor", "vendor_reference"),),
        required_body=("integration_type",),
        mask=("integration_key",),
    ),
    # --- Escalation Policies ---
    "pagerduty.escalation_policies.create": Op(
        "POST",
        "/escalation_policies",
        key="escalation_policy",
        body="escalation_policy",
        obj_type="escalation_policy",
        fields=(
            "name",
            "description",
            "num_loops",
            "on_call_handoff_notifications",
            "escalation_rules",
        ),
        refs=(("team_ids", "teams", "team_reference"),),
        required_body=("name", "escalation_rules"),
        actor=True,
    ),
    "pagerduty.escalation_policies.update": Op(
        "PUT",
        "/escalation_policies/{policy_id}",
        key="escalation_policy",
        body="escalation_policy",
        obj_type="escalation_policy",
        fields=(
            "name",
            "description",
            "num_loops",
            "on_call_handoff_notifications",
            "escalation_rules",
        ),
        refs=(("team_ids", "teams", "team_reference"),),
    ),
    "pagerduty.escalation_policies.delete": _delete("/escalation_policies/{policy_id}"),
    "pagerduty.escalation_policies.list_audit_records": _get(
        "/escalation_policies/{policy_id}/audit/records",
        key="records",
        query=_AUDIT_QUERY,
    ),
    # --- Schedules ---
    "pagerduty.schedules.get": _get(
        "/schedules/{schedule_id}",
        key="schedule",
        query=(
            "since",
            "until",
            "time_zone",
            "overflow",
            "include_next_oncall_for_user",
        ),
    ),
    "pagerduty.schedules.create": Op(
        "POST",
        "/schedules",
        key="schedule",
        query=("overflow",),
        body="schedule",
        obj_type="schedule",
        fields=("name", "description", "time_zone", "schedule_layers"),
        refs=(("team_ids", "teams", "team_reference"),),
        required_body=("time_zone", "schedule_layers"),
    ),
    "pagerduty.schedules.update": Op(
        "PUT",
        "/schedules/{schedule_id}",
        key="schedule",
        query=("overflow",),
        body="schedule",
        obj_type="schedule",
        fields=("name", "description", "time_zone", "schedule_layers"),
        refs=(("team_ids", "teams", "team_reference"),),
        required_body=("time_zone", "schedule_layers"),
    ),
    "pagerduty.schedules.delete": _delete("/schedules/{schedule_id}"),
    "pagerduty.schedules.preview": Op(
        "POST",
        "/schedules/preview",
        key="schedule",
        query=("since", "until", "overflow"),
        body="schedule",
        obj_type="schedule",
        fields=("name", "description", "time_zone", "schedule_layers"),
        required_body=("time_zone", "schedule_layers"),
    ),
    "pagerduty.schedules.list_audit_records": _get(
        "/schedules/{schedule_id}/audit/records", key="records", query=_AUDIT_QUERY
    ),
    "pagerduty.schedules.list_overrides": _get(
        "/schedules/{schedule_id}/overrides",
        key="overrides",
        query=("since", "until", "editable", "overflow"),
        required_query=("since", "until"),
    ),
    "pagerduty.schedules.create_overrides": Op(
        "POST",
        "/schedules/{schedule_id}/overrides",
        key="overrides",
        top=("overrides",),
        required_body=("overrides",),
    ),
    "pagerduty.schedules.delete_override": _delete(
        "/schedules/{schedule_id}/overrides/{override_id}"
    ),
    "pagerduty.schedules.list_users": _get(
        "/schedules/{schedule_id}/users", key="users", query=("since", "until")
    ),
    # --- Users ---
    "pagerduty.users.create": Op(
        "POST",
        "/users",
        key="user",
        body="user",
        obj_type="user",
        fields=(
            "name",
            "email",
            "time_zone",
            "color",
            "role",
            "description",
            "job_title",
        ),
        refs=(("license_id", "license", "license_reference"),),
        required_body=("name", "email"),
        actor=True,
    ),
    "pagerduty.users.update": Op(
        "PUT",
        "/users/{user_id}",
        key="user",
        body="user",
        obj_type="user",
        fields=(
            "name",
            "email",
            "time_zone",
            "color",
            "role",
            "description",
            "job_title",
        ),
        refs=(("license_id", "license", "license_reference"),),
    ),
    "pagerduty.users.delete": _delete("/users/{user_id}"),
    # private_url_key works as a bearer credential for the user's calendar feeds.
    "pagerduty.users.regenerate_private_url_key": Op(
        "POST",
        "/users/{user_id}/regenerate_private_url_key",
        mask=("private_url_key",),
    ),
    "pagerduty.users.list_audit_records": _get(
        "/users/{user_id}/audit/records", key="records", query=_AUDIT_QUERY
    ),
    "pagerduty.users.get_license": _get("/users/{user_id}/license", key="license"),
    "pagerduty.users.list_contact_methods": _get(
        "/users/{user_id}/contact_methods", key="contact_methods"
    ),
    "pagerduty.users.get_contact_method": _get(
        "/users/{user_id}/contact_methods/{contact_method_id}", key="contact_method"
    ),
    "pagerduty.users.create_contact_method": Op(
        "POST",
        "/users/{user_id}/contact_methods",
        key="contact_method",
        body="contact_method",
        fields=(
            "contact_type:type",
            "label",
            "address",
            "country_code",
            "send_short_email",
        ),
        required_body=("contact_type", "label", "address"),
    ),
    "pagerduty.users.update_contact_method": Op(
        "PUT",
        "/users/{user_id}/contact_methods/{contact_method_id}",
        key="contact_method",
        body="contact_method",
        fields=(
            "contact_type:type",
            "label",
            "address",
            "country_code",
            "send_short_email",
        ),
        required_body=("contact_type",),
    ),
    "pagerduty.users.delete_contact_method": _delete(
        "/users/{user_id}/contact_methods/{contact_method_id}"
    ),
    "pagerduty.users.list_notification_rules": _get(
        "/users/{user_id}/notification_rules",
        key="notification_rules",
        query=("urgency", "include"),
    ),
    "pagerduty.users.get_notification_rule": _get(
        "/users/{user_id}/notification_rules/{notification_rule_id}",
        key="notification_rule",
        query=("include",),
    ),
    "pagerduty.users.create_notification_rule": Op(
        "POST",
        "/users/{user_id}/notification_rules",
        key="notification_rule",
        body="notification_rule",
        obj_type="assignment_notification_rule",
        fields=("start_delay_in_minutes", "urgency", "contact_method"),
        required_body=("start_delay_in_minutes", "urgency", "contact_method"),
    ),
    "pagerduty.users.update_notification_rule": Op(
        "PUT",
        "/users/{user_id}/notification_rules/{notification_rule_id}",
        key="notification_rule",
        body="notification_rule",
        obj_type="assignment_notification_rule",
        fields=("start_delay_in_minutes", "urgency", "contact_method"),
        required_body=("start_delay_in_minutes", "urgency", "contact_method"),
    ),
    "pagerduty.users.delete_notification_rule": _delete(
        "/users/{user_id}/notification_rules/{notification_rule_id}"
    ),
    "pagerduty.users.list_handoff_notification_rules": _get(
        "/users/{user_id}/oncall_handoff_notification_rules",
        key="oncall_handoff_notification_rules",
    ),
    "pagerduty.users.get_handoff_notification_rule": _get(
        "/users/{user_id}/oncall_handoff_notification_rules/{rule_id}",
        key="oncall_handoff_notification_rule",
    ),
    "pagerduty.users.create_handoff_notification_rule": Op(
        "POST",
        "/users/{user_id}/oncall_handoff_notification_rules",
        key="oncall_handoff_notification_rule",
        body="oncall_handoff_notification_rule",
        fields=("handoff_type", "notify_advance_in_minutes", "contact_method"),
        required_body=("handoff_type", "contact_method"),
    ),
    "pagerduty.users.update_handoff_notification_rule": Op(
        "PUT",
        "/users/{user_id}/oncall_handoff_notification_rules/{rule_id}",
        key="oncall_handoff_notification_rule",
        body="oncall_handoff_notification_rule",
        fields=("handoff_type", "notify_advance_in_minutes", "contact_method"),
        required_body=("handoff_type", "contact_method"),
    ),
    "pagerduty.users.delete_handoff_notification_rule": _delete(
        "/users/{user_id}/oncall_handoff_notification_rules/{rule_id}"
    ),
    "pagerduty.users.list_status_update_notification_rules": _get(
        "/users/{user_id}/status_update_notification_rules",
        key="status_update_notification_rules",
        query=("include",),
    ),
    "pagerduty.users.get_status_update_notification_rule": _get(
        "/users/{user_id}/status_update_notification_rules/{rule_id}",
        query=("include",),
    ),
    "pagerduty.users.create_status_update_notification_rule": Op(
        "POST",
        "/users/{user_id}/status_update_notification_rules",
        key="status_update_notification_rule",
        body="status_update_notification_rule",
        fields=("contact_method",),
        required_body=("contact_method",),
    ),
    "pagerduty.users.update_status_update_notification_rule": Op(
        "PUT",
        "/users/{user_id}/status_update_notification_rules/{rule_id}",
        body="status_update_notification_rule",
        fields=("contact_method",),
        required_body=("contact_method",),
    ),
    "pagerduty.users.delete_status_update_notification_rule": _delete(
        "/users/{user_id}/status_update_notification_rules/{rule_id}"
    ),
    "pagerduty.users.list_notification_subscriptions": _get(
        "/users/{user_id}/notification_subscriptions", key="subscriptions"
    ),
    "pagerduty.users.subscribe": Op(
        "POST",
        "/users/{user_id}/notification_subscriptions",
        key="subscriptions",
        top=("subscribables",),
        required_body=("subscribables",),
    ),
    "pagerduty.users.unsubscribe": Op(
        "POST",
        "/users/{user_id}/notification_subscriptions/unsubscribe",
        top=("subscribables",),
        required_body=("subscribables",),
    ),
    "pagerduty.users.list_oauth_delegations": _get(
        "/users/{user_id}/oauth_delegations",
        key="oauth_delegations",
        query=("delegation_type", "status", "cursor", "limit"),
    ),
    "pagerduty.users.get_oauth_delegation": _get(
        "/users/{user_id}/oauth_delegations/{delegation_id}"
    ),
    "pagerduty.oauth_delegations.delete_all": _delete(
        "/oauth_delegations",
        query=("user_id", "delegation_type:type"),
        required_query=("user_id", "type"),
    ),
    # --- Teams ---
    "pagerduty.teams.create": Op(
        "POST",
        "/teams",
        key="team",
        body="team",
        obj_type="team",
        fields=("name", "description", "default_role"),
        refs=(("parent_team_id", "parent", "team_reference"),),
        required_body=("name",),
    ),
    "pagerduty.teams.update": Op(
        "PUT",
        "/teams/{team_id}",
        key="team",
        body="team",
        obj_type="team",
        fields=("name", "description", "default_role"),
        refs=(("parent_team_id", "parent", "team_reference"),),
    ),
    "pagerduty.teams.delete": _delete(
        "/teams/{team_id}", query=("reassignment_team_id:reassignment_team",)
    ),
    "pagerduty.teams.list_audit_records": _get(
        "/teams/{team_id}/audit/records", key="records", query=_AUDIT_QUERY
    ),
    "pagerduty.teams.list_members": _get(
        "/teams/{team_id}/members", key="members", query=("include",), page=True
    ),
    "pagerduty.teams.add_user": Op(
        "PUT", "/teams/{team_id}/users/{user_id}", top=("role",)
    ),
    "pagerduty.teams.remove_user": _delete("/teams/{team_id}/users/{user_id}"),
    "pagerduty.teams.add_escalation_policy": Op(
        "PUT", "/teams/{team_id}/escalation_policies/{policy_id}"
    ),
    "pagerduty.teams.remove_escalation_policy": _delete(
        "/teams/{team_id}/escalation_policies/{policy_id}"
    ),
    "pagerduty.teams.list_notification_subscriptions": _get(
        "/teams/{team_id}/notification_subscriptions", key="subscriptions", page=True
    ),
    "pagerduty.teams.subscribe": Op(
        "POST",
        "/teams/{team_id}/notification_subscriptions",
        key="subscriptions",
        top=("subscribables",),
        required_body=("subscribables",),
    ),
    "pagerduty.teams.unsubscribe": Op(
        "POST",
        "/teams/{team_id}/notification_subscriptions/unsubscribe",
        top=("subscribables",),
        required_body=("subscribables",),
    ),
    # --- Log Entries ---
    "pagerduty.log_entries.update_channel": Op(
        "PUT",
        "/log_entries/{log_entry_id}/channel",
        body="channel",
        fields=("channel_type:type", "details"),
        required_body=("channel_type", "details"),
        actor=True,
    ),
    # --- Maintenance Windows ---
    "pagerduty.maintenance_windows.get": _get(
        "/maintenance_windows/{maintenance_window_id}",
        key="maintenance_window",
        query=("include",),
    ),
    "pagerduty.maintenance_windows.update": Op(
        "PUT",
        "/maintenance_windows/{maintenance_window_id}",
        key="maintenance_window",
        body="maintenance_window",
        obj_type="maintenance_window",
        fields=("start_time", "end_time", "description"),
        refs=(("services", "services", "service_reference"),),
    ),
    "pagerduty.maintenance_windows.delete": _delete(
        "/maintenance_windows/{maintenance_window_id}"
    ),
    # --- Change Events ---
    "pagerduty.change_events.list": _get(
        "/change_events",
        key="change_events",
        query=("since", "until", "team_ids", "integration_ids"),
        page=True,
    ),
    "pagerduty.change_events.get": _get(
        "/change_events/{change_event_id}", key="change_event"
    ),
    "pagerduty.change_events.update": Op(
        "PUT",
        "/change_events/{change_event_id}",
        key="change_event",
        body="change_event",
        fields=("custom_details",),
        required_body=("custom_details",),
    ),
    # --- Business Services ---
    "pagerduty.business_services.list": _get(
        "/business_services", key="business_services", page=True
    ),
    "pagerduty.business_services.get": _get(
        "/business_services/{business_service_id}", key="business_service"
    ),
    "pagerduty.business_services.create": Op(
        "POST",
        "/business_services",
        key="business_service",
        body="business_service",
        fields=("name", "description", "point_of_contact"),
        refs=(("team_id", "team", "team_reference"),),
        required_body=("name",),
    ),
    "pagerduty.business_services.update": Op(
        "PUT",
        "/business_services/{business_service_id}",
        key="business_service",
        body="business_service",
        fields=("name", "description", "point_of_contact"),
        refs=(("team_id", "team", "team_reference"),),
    ),
    "pagerduty.business_services.delete": _delete(
        "/business_services/{business_service_id}"
    ),
    "pagerduty.business_services.subscribe_account": Op(
        "POST", "/business_services/{business_service_id}/account_subscription"
    ),
    "pagerduty.business_services.unsubscribe_account": _delete(
        "/business_services/{business_service_id}/account_subscription"
    ),
    "pagerduty.business_services.list_subscribers": _get(
        "/business_services/{business_service_id}/subscribers",
        key="subscribers",
        page=True,
    ),
    "pagerduty.business_services.add_subscribers": Op(
        "POST",
        "/business_services/{business_service_id}/subscribers",
        key="subscriptions",
        top=("subscribers",),
        required_body=("subscribers",),
    ),
    "pagerduty.business_services.remove_subscribers": Op(
        "POST",
        "/business_services/{business_service_id}/unsubscribe",
        top=("subscribers",),
        required_body=("subscribers",),
    ),
    "pagerduty.business_services.list_supporting_impacts": _get(
        "/business_services/{business_service_id}/supporting_services/impacts",
        key="services",
        query=("additional_fields", "ids"),
    ),
    "pagerduty.business_services.list_impactors": _get(
        "/business_services/impactors", key="impactors", query=("ids",)
    ),
    "pagerduty.business_services.list_impacts": _get(
        "/business_services/impacts",
        key="services",
        query=("additional_fields", "ids"),
    ),
    "pagerduty.business_services.get_priority_threshold": _get(
        "/business_services/priority_thresholds", key="global_threshold"
    ),
    "pagerduty.business_services.set_priority_threshold": Op(
        "PUT",
        "/business_services/priority_thresholds",
        key="global_threshold",
        body="global_threshold",
        fields=("priority_id:id", "priority_order:order"),
        required_body=("priority_id", "priority_order"),
    ),
    "pagerduty.business_services.delete_priority_threshold": _delete(
        "/business_services/priority_thresholds"
    ),
    # --- Service Dependencies ---
    "pagerduty.service_dependencies.get_for_business_service": _get(
        "/service_dependencies/business_services/{business_service_id}",
        key="relationships",
    ),
    "pagerduty.service_dependencies.get_for_technical_service": _get(
        "/service_dependencies/technical_services/{service_id}",
        key="relationships",
    ),
    # --- Tags ---
    "pagerduty.tags.list": _get("/tags", key="tags", query=("query",), page=True),
    "pagerduty.tags.get": _get("/tags/{tag_id}", key="tag"),
    "pagerduty.tags.create": Op(
        "POST",
        "/tags",
        key="tag",
        body="tag",
        obj_type="tag",
        fields=("label",),
        required_body=("label",),
    ),
    "pagerduty.tags.delete": _delete("/tags/{tag_id}"),
    "pagerduty.tags.list_entities": _get("/tags/{tag_id}/{entity_type}", page=True),
    "pagerduty.tags.list_for_entity": _get(
        "/{entity_type}/{entity_id}/tags", key="tags", page=True
    ),
    # --- Abilities / Vendors / Licenses ---
    "pagerduty.abilities.list": _get("/abilities", key="abilities"),
    "pagerduty.abilities.test": _get("/abilities/{ability}"),
    "pagerduty.vendors.list": _get("/vendors", key="vendors", page=True),
    "pagerduty.vendors.get": _get("/vendors/{vendor_id}", key="vendor"),
    "pagerduty.licenses.list": _get("/licenses", key="licenses"),
    "pagerduty.licenses.list_allocations": _get(
        "/license_allocations", key="license_allocations", offset_page=True
    ),
    # --- Extensions ---
    "pagerduty.extension_schemas.list": _get(
        "/extension_schemas", key="extension_schemas", page=True
    ),
    "pagerduty.extension_schemas.get": _get(
        "/extension_schemas/{extension_schema_id}", key="extension_schema"
    ),
    "pagerduty.extensions.list": _get(
        "/extensions",
        key="extensions",
        query=("query", "extension_object_id", "extension_schema_id", "include"),
        page=True,
    ),
    "pagerduty.extensions.get": _get(
        "/extensions/{extension_id}", key="extension", query=("include",)
    ),
    "pagerduty.extensions.create": Op(
        "POST",
        "/extensions",
        key="extension",
        body="extension",
        obj_type="extension",
        fields=("name", "endpoint_url", "config"),
        refs=(
            ("extension_schema_id", "extension_schema", "extension_schema_reference"),
            ("service_ids", "extension_objects", "service_reference"),
        ),
        required_body=("name", "extension_schema_id", "service_ids"),
    ),
    "pagerduty.extensions.update": Op(
        "PUT",
        "/extensions/{extension_id}",
        key="extension",
        body="extension",
        obj_type="extension",
        fields=("name", "endpoint_url", "config"),
        refs=(
            ("extension_schema_id", "extension_schema", "extension_schema_reference"),
            ("service_ids", "extension_objects", "service_reference"),
        ),
        required_body=("name", "extension_schema_id", "service_ids"),
    ),
    "pagerduty.extensions.delete": _delete("/extensions/{extension_id}"),
    "pagerduty.extensions.enable": Op(
        "POST", "/extensions/{extension_id}/enable", key="extension"
    ),
    # --- Add-ons ---
    "pagerduty.addons.list": _get(
        "/addons",
        key="addons",
        query=("include", "service_ids", "filter"),
        page=True,
    ),
    "pagerduty.addons.get": _get("/addons/{addon_id}", key="addon"),
    "pagerduty.addons.create": Op(
        "POST",
        "/addons",
        key="addon",
        body="addon",
        fields=("addon_type:type", "name", "src"),
        required_body=("addon_type", "name", "src"),
    ),
    "pagerduty.addons.update": Op(
        "PUT",
        "/addons/{addon_id}",
        key="addon",
        body="addon",
        fields=("addon_type:type", "name", "src"),
        required_body=("addon_type", "name", "src"),
    ),
    "pagerduty.addons.delete": _delete("/addons/{addon_id}"),
    # --- Webhook Subscriptions ---
    # delivery_method.secret is the webhook signing secret.
    "pagerduty.webhook_subscriptions.list": _get(
        "/webhook_subscriptions",
        key="webhook_subscriptions",
        query=("filter_type", "filter_id"),
        page=True,
        mask=("delivery_method.secret",),
    ),
    "pagerduty.webhook_subscriptions.get": _get(
        "/webhook_subscriptions/{subscription_id}",
        key="webhook_subscription",
        mask=("delivery_method.secret",),
    ),
    "pagerduty.webhook_subscriptions.update": Op(
        "PUT",
        "/webhook_subscriptions/{subscription_id}",
        key="webhook_subscription",
        body="webhook_subscription",
        fields=("description", "events", "active", "oauth_client_id"),
        mask=("delivery_method.secret",),
    ),
    "pagerduty.webhook_subscriptions.delete": _delete(
        "/webhook_subscriptions/{subscription_id}"
    ),
    "pagerduty.webhook_subscriptions.enable": Op(
        "POST",
        "/webhook_subscriptions/{subscription_id}/enable",
        key="webhook_subscription",
        mask=("delivery_method.secret",),
    ),
    "pagerduty.webhook_subscriptions.ping": Op(
        "POST", "/webhook_subscriptions/{subscription_id}/ping"
    ),
    # client_secret is the OAuth client credential PagerDuty uses for delivery.
    "pagerduty.webhook_subscriptions.list_oauth_clients": _get(
        "/webhook_subscriptions/oauth_clients",
        key="oauth_clients",
        mask=("client_secret",),
    ),
    "pagerduty.webhook_subscriptions.get_oauth_client": _get(
        "/webhook_subscriptions/oauth_clients/{oauth_client_id}",
        key="oauth_client",
        mask=("client_secret",),
    ),
    "pagerduty.webhook_subscriptions.create_oauth_client": Op(
        "POST",
        "/webhook_subscriptions/oauth_clients",
        key="oauth_client",
        body="oauth_client",
        fields=("name", "client_id", "client_secret", "scope", "token_url"),
        required_body=("name", "client_id", "client_secret", "token_url"),
        defaults=(("grant_type", "client_credentials"),),
        mask=("client_secret",),
    ),
    "pagerduty.webhook_subscriptions.update_oauth_client": Op(
        "PUT",
        "/webhook_subscriptions/oauth_clients/{oauth_client_id}",
        key="oauth_client",
        body="oauth_client",
        fields=("name", "client_id", "client_secret", "scope", "token_url"),
        mask=("client_secret",),
    ),
    "pagerduty.webhook_subscriptions.delete_oauth_client": _delete(
        "/webhook_subscriptions/oauth_clients/{oauth_client_id}"
    ),
    # --- Alert Grouping Settings ---
    "pagerduty.alert_grouping_settings.list": _get(
        "/alert_grouping_settings",
        key="alert_grouping_settings",
        query=("service_ids", "after", "before", "limit", "total"),
    ),
    "pagerduty.alert_grouping_settings.get": _get(
        "/alert_grouping_settings/{setting_id}", key="alert_grouping_setting"
    ),
    "pagerduty.alert_grouping_settings.create": Op(
        "POST",
        "/alert_grouping_settings",
        key="alert_grouping_setting",
        body="alert_grouping_setting",
        fields=("name", "description", "grouping_type:type", "config"),
        refs=(("service_ids", "services", "service_reference"),),
        required_body=("grouping_type", "config", "service_ids"),
    ),
    "pagerduty.alert_grouping_settings.update": Op(
        "PUT",
        "/alert_grouping_settings/{setting_id}",
        key="alert_grouping_setting",
        body="alert_grouping_setting",
        fields=("name", "description", "grouping_type:type", "config"),
        refs=(("service_ids", "services", "service_reference"),),
        required_body=("grouping_type", "config", "service_ids"),
    ),
    "pagerduty.alert_grouping_settings.delete": _delete(
        "/alert_grouping_settings/{setting_id}"
    ),
    # --- Incident Workflows ---
    "pagerduty.incident_workflows.list": _get(
        "/incident_workflows",
        key="incident_workflows",
        query=("query", "include"),
        page=True,
    ),
    "pagerduty.incident_workflows.get": _get(
        "/incident_workflows/{workflow_id}", key="incident_workflow"
    ),
    "pagerduty.incident_workflows.create": Op(
        "POST",
        "/incident_workflows",
        key="incident_workflow",
        body="incident_workflow",
        obj_type="incident_workflow",
        fields=("name", "description", "is_enabled", "steps"),
        refs=(("team_id", "team", "team_reference"),),
        required_body=("name", "steps"),
    ),
    "pagerduty.incident_workflows.update": Op(
        "PUT",
        "/incident_workflows/{workflow_id}",
        key="incident_workflow",
        body="incident_workflow",
        obj_type="incident_workflow",
        fields=("name", "description", "is_enabled", "steps"),
        refs=(("team_id", "team", "team_reference"),),
    ),
    "pagerduty.incident_workflows.delete": _delete("/incident_workflows/{workflow_id}"),
    "pagerduty.incident_workflows.start": Op(
        "POST",
        "/incident_workflows/{workflow_id}/instances",
        key="incident_workflow_instance",
        body="incident_workflow_instance",
        refs=(("incident_id", "incident", "incident_reference"),),
        required_body=("incident_id",),
    ),
    "pagerduty.incident_workflows.list_actions": _get(
        "/incident_workflows/actions",
        key="actions",
        query=("keyword", "cursor", "limit"),
    ),
    "pagerduty.incident_workflows.get_action": _get(
        "/incident_workflows/actions/{action_id}", key="action"
    ),
    "pagerduty.incident_workflows.list_triggers": _get(
        "/incident_workflows/triggers",
        key="triggers",
        query=(
            "workflow_id",
            "incident_id",
            "service_id",
            "trigger_type",
            "workflow_name_contains",
            "is_disabled",
            "sort_by",
            "cursor",
            "limit",
        ),
    ),
    "pagerduty.incident_workflows.get_trigger": _get(
        "/incident_workflows/triggers/{trigger_id}", key="trigger"
    ),
    "pagerduty.incident_workflows.create_trigger": Op(
        "POST",
        "/incident_workflows/triggers",
        key="trigger",
        body="trigger",
        fields=(
            "trigger_type",
            "condition",
            "incident_types",
            "is_subscribed_to_all_services",
            "permissions",
            "is_disabled",
        ),
        refs=(
            ("workflow_id", "workflow", "incident_workflow_reference"),
            ("service_ids", "services", "service_reference"),
        ),
        required_body=("trigger_type", "workflow_id"),
    ),
    "pagerduty.incident_workflows.update_trigger": Op(
        "PUT",
        "/incident_workflows/triggers/{trigger_id}",
        key="trigger",
        body="trigger",
        fields=(
            "condition",
            "incident_types",
            "is_subscribed_to_all_services",
            "permissions",
            "is_disabled",
        ),
        refs=(("service_ids", "services", "service_reference"),),
    ),
    "pagerduty.incident_workflows.delete_trigger": _delete(
        "/incident_workflows/triggers/{trigger_id}"
    ),
    "pagerduty.incident_workflows.add_trigger_service": Op(
        "POST",
        "/incident_workflows/triggers/{trigger_id}/services",
        key="trigger",
        top_refs=(("service_id", "service", "service_reference"),),
        required_body=("service_id",),
    ),
    "pagerduty.incident_workflows.remove_trigger_service": _delete(
        "/incident_workflows/triggers/{trigger_id}/services/{service_id}"
    ),
    # --- Status Dashboards ---
    "pagerduty.status_dashboards.list": _get(
        "/status_dashboards", key="status_dashboards"
    ),
    "pagerduty.status_dashboards.get": _get(
        "/status_dashboards/{dashboard_id}", key="status_dashboard"
    ),
    "pagerduty.status_dashboards.get_by_slug": _get(
        "/status_dashboards/url_slugs/{url_slug}", key="status_dashboard"
    ),
    "pagerduty.status_dashboards.list_service_impacts": _get(
        "/status_dashboards/{dashboard_id}/service_impacts",
        key="services",
        query=("additional_fields",),
    ),
    "pagerduty.status_dashboards.list_service_impacts_by_slug": _get(
        "/status_dashboards/url_slugs/{url_slug}/service_impacts",
        key="services",
        query=("additional_fields",),
    ),
    # --- Templates ---
    "pagerduty.templates.list": _get(
        "/templates",
        key="templates",
        query=("query", "template_type", "sort_by"),
        page=True,
    ),
    "pagerduty.templates.get": _get("/templates/{template_id}", key="template"),
    "pagerduty.templates.create": Op(
        "POST",
        "/templates",
        key="template",
        body="template",
        fields=("template_type", "name", "description", "templated_fields"),
        required_body=("name", "templated_fields"),
    ),
    "pagerduty.templates.update": Op(
        "PUT",
        "/templates/{template_id}",
        key="template",
        body="template",
        fields=("template_type", "name", "description", "templated_fields"),
    ),
    "pagerduty.templates.delete": _delete("/templates/{template_id}"),
    "pagerduty.templates.list_fields": _get("/templates/fields", key="fields"),
    # --- Standards ---
    "pagerduty.standards.list": _get(
        "/standards", key="standards", query=("active", "resource_type")
    ),
    "pagerduty.standards.update": Op(
        "PUT",
        "/standards/{standard_id}",
        top=("active", "description", "values", "inclusions", "exclusions"),
    ),
    "pagerduty.standards.list_scores": _get(
        "/standards/scores/{resource_type}",
        key="resources",
        query=("ids:ids",),
        required_query=("ids",),
    ),
    "pagerduty.standards.get_scores": _get(
        "/standards/scores/{resource_type}/{resource_id}"
    ),
    # --- Audit / Reporting ---
    "pagerduty.audit_records.list": _get(
        "/audit/records",
        key="records",
        query=(
            "since",
            "until",
            "cursor",
            "limit",
            "root_resource_types",
            "actor_type",
            "actor_id",
            "method_type",
            "actions",
        ),
    ),
    "pagerduty.paused_incident_reports.get_alerts": _get(
        "/paused_incident_reports/alerts",
        key="paused_incident_reporting_alerts",
        query=("since", "until", "service_id", "suspended_by"),
    ),
    "pagerduty.paused_incident_reports.get_counts": _get(
        "/paused_incident_reports/counts",
        key="paused_incident_reporting_counts",
        query=("since", "until", "service_id", "suspended_by"),
    ),
    # --- Workflow Integrations ---
    # Connection objects can carry third-party credentials under "secrets".
    "pagerduty.workflow_integrations.list": _get(
        "/workflows/integrations",
        key="integrations",
        query=("include_deprecated", "cursor", "limit"),
    ),
    "pagerduty.workflow_integrations.get": _get(
        "/workflows/integrations/{integration_id}"
    ),
    "pagerduty.workflow_integrations.list_all_connections": _get(
        "/workflows/integrations/connections",
        key="connections",
        query=("name", "cursor", "limit"),
        mask=("secrets",),
    ),
    "pagerduty.workflow_integrations.list_connections": _get(
        "/workflows/integrations/{integration_id}/connections",
        key="connections",
        query=("name", "cursor", "limit"),
        mask=("secrets",),
    ),
    "pagerduty.workflow_integrations.get_connection": _get(
        "/workflows/integrations/{integration_id}/connections/{connection_id}",
        key="connection",
        mask=("secrets",),
    ),
    "pagerduty.workflow_integrations.create_connection": Op(
        "POST",
        "/workflows/integrations/{integration_id}/connections",
        key="connection",
        body="connection",
        fields=(
            "name",
            "service_url",
            "external_id",
            "external_id_label",
            "scopes",
            "is_default",
            "configuration",
            "secrets",
            "teams",
        ),
        required_body=("name", "secrets"),
        mask=("secrets",),
    ),
    "pagerduty.workflow_integrations.update_connection": Op(
        "PATCH",
        "/workflows/integrations/{integration_id}/connections/{connection_id}",
        key="connection",
        body="connection",
        fields=(
            "name",
            "service_url",
            "external_id",
            "external_id_label",
            "scopes",
            "is_default",
            "configuration",
            "secrets",
            "teams",
        ),
        mask=("secrets",),
    ),
    "pagerduty.workflow_integrations.delete_connection": _delete(
        "/workflows/integrations/{integration_id}/connections/{connection_id}"
    ),
}

_ANALYTICS_TOP = ("filters", "time_zone", "order", "order_by", "aggregate_unit")
_ANALYTICS_RAW_TOP = (
    "filters",
    "time_zone",
    "order",
    "order_by",
    "limit",
    "starting_after",
    "ending_before",
)


def _analytics(path, top=_ANALYTICS_TOP):
    return Op("POST", path, key="data", top=top)


OPS.update(
    {
        # --- Analytics ---
        "pagerduty.analytics.get_incident_metrics": _analytics(
            "/analytics/metrics/incidents/all"
        ),
        "pagerduty.analytics.get_escalation_policy_metrics": _analytics(
            "/analytics/metrics/incidents/escalation_policies"
        ),
        "pagerduty.analytics.get_all_escalation_policy_metrics": _analytics(
            "/analytics/metrics/incidents/escalation_policies/all"
        ),
        "pagerduty.analytics.get_service_metrics": _analytics(
            "/analytics/metrics/incidents/services"
        ),
        "pagerduty.analytics.get_all_service_metrics": _analytics(
            "/analytics/metrics/incidents/services/all"
        ),
        "pagerduty.analytics.get_team_metrics": _analytics(
            "/analytics/metrics/incidents/teams"
        ),
        "pagerduty.analytics.get_all_team_metrics": _analytics(
            "/analytics/metrics/incidents/teams/all"
        ),
        "pagerduty.analytics.get_pd_advance_usage": _analytics(
            "/analytics/metrics/pd_advance_usage/features", ("filters", "time_zone")
        ),
        "pagerduty.analytics.get_responder_metrics": _analytics(
            "/analytics/metrics/responders/all",
            ("filters", "time_zone", "order", "order_by"),
        ),
        "pagerduty.analytics.get_responder_team_metrics": _analytics(
            "/analytics/metrics/responders/teams",
            ("filters", "time_zone", "order", "order_by"),
        ),
        "pagerduty.analytics.get_user_metrics": _analytics(
            "/analytics/metrics/users/all", _ANALYTICS_RAW_TOP + ("aggregate_unit",)
        ),
        "pagerduty.analytics.list_raw_incidents": _analytics(
            "/analytics/raw/incidents", _ANALYTICS_RAW_TOP
        ),
        "pagerduty.analytics.get_raw_incident": _get(
            "/analytics/raw/incidents/{incident_id}"
        ),
        "pagerduty.analytics.list_raw_incident_responses": Op(
            "GET",
            "/analytics/raw/incidents/{incident_id}/responses",
            key="responses",
            top=("limit", "order", "order_by", "time_zone"),
        ),
        "pagerduty.analytics.list_raw_responder_incidents": _analytics(
            "/analytics/raw/responders/{responder_id}/incidents", _ANALYTICS_RAW_TOP
        ),
        "pagerduty.analytics.list_raw_users": _analytics(
            "/analytics/raw/users", _ANALYTICS_RAW_TOP + ("aggregate_unit",)
        ),
        # --- Service Custom Fields ---
        "pagerduty.service_custom_fields.list": _get(
            "/services/custom_fields", key="fields", query=_FIELD_QUERY
        ),
        "pagerduty.service_custom_fields.get": _get(
            "/services/custom_fields/{field_id}", key="field", query=_FIELD_QUERY
        ),
        "pagerduty.service_custom_fields.create": Op(
            "POST",
            "/services/custom_fields",
            key="field",
            body="field",
            fields=(
                "name",
                "display_name",
                "data_type",
                "field_type",
                "description",
                "enabled",
                "field_options",
            ),
            required_body=("name", "display_name", "data_type", "field_type"),
        ),
        "pagerduty.service_custom_fields.update": Op(
            "PUT",
            "/services/custom_fields/{field_id}",
            key="field",
            body="field",
            fields=("display_name", "description", "enabled", "field_options"),
        ),
        "pagerduty.service_custom_fields.delete": _delete(
            "/services/custom_fields/{field_id}"
        ),
        "pagerduty.service_custom_fields.list_field_options": _get(
            "/services/custom_fields/{field_id}/field_options", key="field_options"
        ),
        "pagerduty.service_custom_fields.get_field_option": _get(
            "/services/custom_fields/{field_id}/field_options/{field_option_id}",
            key="field_option",
        ),
        "pagerduty.service_custom_fields.create_field_option": Op(
            "POST",
            "/services/custom_fields/{field_id}/field_options",
            key="field_option",
            body="field_option",
            fields=("data",),
            required_body=("data",),
        ),
        "pagerduty.service_custom_fields.update_field_option": Op(
            "PUT",
            "/services/custom_fields/{field_id}/field_options/{field_option_id}",
            key="field_option",
            body="field_option",
            fields=("data",),
            required_body=("data",),
        ),
        "pagerduty.service_custom_fields.delete_field_option": _delete(
            "/services/custom_fields/{field_id}/field_options/{field_option_id}"
        ),
        # --- Account Security ---
        "pagerduty.ip_allow_lists.list": _get("/ip_allow_lists", key="ip_allow_lists"),
        "pagerduty.ip_allow_lists.get": _get(
            "/ip_allow_lists/{ip_allow_list_id}", key="ip_allow_list"
        ),
        "pagerduty.ip_allow_lists.create": Op(
            "POST",
            "/ip_allow_lists",
            key="ip_allow_list",
            body="ip_allow_list",
            obj_type="ip_allow_list",
            fields=("state", "cidr_entries"),
            required_body=("state", "cidr_entries"),
        ),
        "pagerduty.ip_allow_lists.update": Op(
            "PUT",
            "/ip_allow_lists/{ip_allow_list_id}",
            key="ip_allow_list",
            body="ip_allow_list",
            obj_type="ip_allow_list",
            fields=("state", "cidr_entries"),
            required_body=("state", "cidr_entries"),
        ),
        "pagerduty.ip_allow_lists.delete": _delete(
            "/ip_allow_lists/{ip_allow_list_id}"
        ),
        "pagerduty.ip_allow_lists.list_audit_records": _get(
            "/ip_allow_lists/{ip_allow_list_id}/audit/records",
            key="records",
            query=_AUDIT_QUERY,
        ),
        "pagerduty.session_configurations.get": _get(
            "/session_configurations",
            key="session_configurations",
            query=("session_type:type",),
        ),
        "pagerduty.session_configurations.update": Op(
            "PUT",
            "/session_configurations",
            key="session_configurations",
            query=("session_type:type",),
            required_query=("type",),
            body="session_configuration",
            fields=("absolute_session_ttl", "idle_session_ttl"),
            required_body=("absolute_session_ttl", "idle_session_ttl"),
        ),
        "pagerduty.session_configurations.delete": _delete(
            "/session_configurations",
            query=("session_type:type",),
            required_query=("type",),
        ),
        # --- Event Orchestration Recommendations ---
        "pagerduty.recommendations.list_rules": _get(
            "/recommendations/event_orchestrations/rules",
            key="recommended_rules",
            query=("service_ids", "team_ids", "actions", "cursor", "limit"),
        ),
        "pagerduty.recommendations.accept_rule": Op(
            "POST",
            "/recommendations/event_orchestrations/services/{service_id}"
            "/rules/{recommendation_id}/accept",
        ),
        "pagerduty.recommendations.dismiss_rule": Op(
            "POST",
            "/recommendations/event_orchestrations/services/{service_id}"
            "/rules/{recommendation_id}/dismiss",
            body="decision",
            fields=("feedback",),
            required_body=("feedback",),
        ),
        "pagerduty.recommendations.delete_accepted_rule": _delete(
            "/recommendations/event_orchestrations/services/{service_id}"
            "/accepted_rules/{rule_id}"
        ),
        # --- SRE Agent ---
        "pagerduty.sre_agent.list_memories": _get(
            "/sre_agent/memories",
            key="memories",
            query=("service_id", "incident_id", "memory_type:type"),
        ),
        "pagerduty.sre_agent.update_memory": Op(
            "PUT",
            "/sre_agent/memories/{memory_id}",
            key="memory",
            body="memory",
            fields=("content",),
            required_body=("content",),
        ),
        "pagerduty.sre_agent.delete_memory": _delete("/sre_agent/memories/{memory_id}"),
    }
)

_ROUTING_KEY = "parameters.routing_key"
_ORCH = "/event_orchestrations/{orchestration_id}"
_SERVICE_ORCH = "/event_orchestrations/services/{service_id}"
_EO = "pagerduty.event_orchestrations."


def _orch_path_ops(name, path):
    return {
        f"{_EO}get_{name}": _get(path, key="orchestration_path"),
        f"{_EO}update_{name}": Op(
            "PUT",
            path,
            key="orchestration_path",
            top=("orchestration_path",),
            required_body=("orchestration_path",),
        ),
    }


def _cache_variable_ops(scope, base):
    var = base + "/cache_variables/{cache_variable_id}"
    fields = ("name", "disabled", "conditions", "configuration")
    write = dict(
        key="cache_variable",
        body="cache_variable",
        fields=fields,
        required_body=("name", "configuration"),
    )
    return {
        f"{_EO}list_{scope}cache_variables": _get(
            base + "/cache_variables", key="cache_variables"
        ),
        f"{_EO}create_{scope}cache_variable": Op(
            "POST", base + "/cache_variables", **write
        ),
        f"{_EO}get_{scope}cache_variable": _get(var, key="cache_variable"),
        f"{_EO}update_{scope}cache_variable": Op("PUT", var, **write),
        f"{_EO}delete_{scope}cache_variable": _delete(var),
        f"{_EO}get_{scope}cache_variable_data": _get(var + "/data"),
        f"{_EO}set_{scope}cache_variable_data": Op(
            "PUT",
            var + "/data",
            top=("value:cache_variable_data",),
            required_body=("value",),
        ),
        f"{_EO}delete_{scope}cache_variable_data": _delete(var + "/data"),
    }


OPS.update(
    {
        # --- Event Orchestrations ---
        f"{_EO}list": _get(
            "/event_orchestrations",
            key="orchestrations",
            query=("sort_by",),
            offset_page=True,
            mask=("integrations." + _ROUTING_KEY,),
        ),
        f"{_EO}get": _get(
            _ORCH, key="orchestration", mask=("integrations." + _ROUTING_KEY,)
        ),
        f"{_EO}create": Op(
            "POST",
            "/event_orchestrations",
            key="orchestration",
            body="orchestration",
            fields=("name", "description"),
            refs=(("team_id", "team", "team_reference"),),
            required_body=("name",),
            mask=("integrations." + _ROUTING_KEY,),
        ),
        f"{_EO}update": Op(
            "PUT",
            _ORCH,
            key="orchestration",
            body="orchestration",
            fields=("name", "description"),
            refs=(("team_id", "team", "team_reference"),),
            mask=("integrations." + _ROUTING_KEY,),
        ),
        f"{_EO}delete": _delete(_ORCH),
        f"{_EO}list_integrations": _get(
            _ORCH + "/integrations", key="integrations", mask=(_ROUTING_KEY,)
        ),
        f"{_EO}create_integration": Op(
            "POST",
            _ORCH + "/integrations",
            key="integration",
            body="integration",
            fields=("label",),
            required_body=("label",),
            mask=(_ROUTING_KEY,),
        ),
        f"{_EO}get_integration": _get(
            _ORCH + "/integrations/{integration_id}",
            key="integration",
            mask=(_ROUTING_KEY,),
        ),
        f"{_EO}update_integration": Op(
            "PUT",
            _ORCH + "/integrations/{integration_id}",
            key="integration",
            body="integration",
            fields=("label",),
            required_body=("label",),
            mask=(_ROUTING_KEY,),
        ),
        f"{_EO}delete_integration": _delete(_ORCH + "/integrations/{integration_id}"),
        f"{_EO}migrate_integration": Op(
            "POST",
            _ORCH + "/integrations/migration",
            key="integrations",
            top=("source_id", "source_type", "integration_id"),
            required_body=("source_id", "source_type", "integration_id"),
            mask=(_ROUTING_KEY,),
        ),
        **_orch_path_ops("global_rules", _ORCH + "/global"),
        **_orch_path_ops("router", _ORCH + "/router"),
        **_orch_path_ops("unrouted_rules", _ORCH + "/unrouted"),
        f"{_EO}get_service_rules": _get(
            _SERVICE_ORCH, key="orchestration_path", query=("include",)
        ),
        f"{_EO}update_service_rules": Op(
            "PUT",
            _SERVICE_ORCH,
            key="orchestration_path",
            top=("orchestration_path",),
            required_body=("orchestration_path",),
        ),
        f"{_EO}get_service_active": _get(_SERVICE_ORCH + "/active"),
        f"{_EO}set_service_active": Op(
            "PUT",
            _SERVICE_ORCH + "/active",
            top=("active",),
            required_body=("active",),
        ),
        **_cache_variable_ops("", _ORCH),
        **_cache_variable_ops("service_", _SERVICE_ORCH),
        f"{_EO}list_enablements": _get(_ORCH + "/enablements", key="enablements"),
        f"{_EO}update_enablement": Op(
            "PUT",
            _ORCH + "/enablements/{feature_name}",
            key="enablement",
            body="enablement",
            fields=("enabled",),
            required_body=("enabled",),
        ),
    }
)

_SP = "pagerduty.status_pages."
_PAGE_PATH = "/status_pages/{status_page_id}"
_POST_PATH = _PAGE_PATH + "/posts/{post_id}"
_POST_UPDATE_PATH = _POST_PATH + "/post_updates/{post_update_id}"
_POST_TYPE = ("post_type",)
_POST_FIELDS = ("title", "post_type", "starts_at", "ends_at")
_PAGE_REF = (("status_page_id", "status_page", "status_page"),)
_POST_UPDATE_BODY = dict(
    key="post_update",
    body="post_update",
    obj_type="status_page_post_update",
    fields=(
        "message",
        "impacted_services",
        "update_frequency_ms",
        "notify_subscribers",
        "reported_at",
    ),
    refs=(
        ("post_id", "post", "status_page_post"),
        ("status_id", "status", "status_page_status"),
        ("severity_id", "severity", "status_page_severity"),
    ),
    defaults=(("update_frequency_ms", None),),
    required_body=(
        "message",
        "status_id",
        "severity_id",
        "impacted_services",
        "notify_subscribers",
    ),
)


def _status_page_lookup(name, plural, query=()):
    return {
        f"{_SP}list_{plural}": _get(
            f"{_PAGE_PATH}/{plural}", key=plural, query=query, page=True
        ),
        f"{_SP}get_{name}": _get(f"{_PAGE_PATH}/{plural}/{{{name}_id}}", key=name),
    }


OPS.update(
    {
        # --- Status Pages ---
        f"{_SP}list": _get(
            "/status_pages",
            key="status_pages",
            query=("status_page_type",),
            page=True,
        ),
        **_status_page_lookup("impact", "impacts", _POST_TYPE),
        **_status_page_lookup("service", "services"),
        **_status_page_lookup("severity", "severities", _POST_TYPE),
        **_status_page_lookup("status", "statuses", _POST_TYPE),
        f"{_SP}list_posts": _get(
            _PAGE_PATH + "/posts",
            key="posts",
            query=("post_type", "reviewed_status", "statuses:status[]"),
            page=True,
        ),
        f"{_SP}create_post": Op(
            "POST",
            _PAGE_PATH + "/posts",
            key="post",
            body="post",
            obj_type="status_page_post",
            fields=_POST_FIELDS + ("updates",),
            refs=_PAGE_REF,
            required_body=_POST_FIELDS + ("updates",),
        ),
        f"{_SP}get_post": _get(_POST_PATH, key="post", query=("include",)),
        f"{_SP}update_post": Op(
            "PUT",
            _POST_PATH,
            key="post",
            body="post",
            obj_type="status_page_post",
            fields=_POST_FIELDS,
            refs=_PAGE_REF,
            required_body=_POST_FIELDS,
        ),
        f"{_SP}delete_post": _delete(_POST_PATH),
        f"{_SP}list_post_updates": _get(
            _POST_PATH + "/post_updates",
            key="post_updates",
            query=("reviewed_status",),
            page=True,
        ),
        f"{_SP}create_post_update": Op(
            "POST", _POST_PATH + "/post_updates", **_POST_UPDATE_BODY
        ),
        f"{_SP}get_post_update": _get(_POST_UPDATE_PATH, key="post_update"),
        f"{_SP}update_post_update": Op("PUT", _POST_UPDATE_PATH, **_POST_UPDATE_BODY),
        f"{_SP}delete_post_update": _delete(_POST_UPDATE_PATH),
        f"{_SP}get_postmortem": _get(_POST_PATH + "/postmortem", key="postmortem"),
        f"{_SP}set_postmortem": Op(
            "PUT",
            _POST_PATH + "/postmortem",
            key="postmortem",
            body="postmortem",
            obj_type="status_page_post_postmortem",
            fields=("message", "notify_subscribers"),
            refs=(("post_id", "post", "status_page_post"),),
            required_body=("message", "notify_subscribers"),
        ),
        f"{_SP}delete_postmortem": _delete(_POST_PATH + "/postmortem"),
        f"{_SP}list_subscriptions": _get(
            _PAGE_PATH + "/subscriptions",
            key="subscriptions",
            query=("status", "channel"),
            page=True,
        ),
        f"{_SP}create_subscription": Op(
            "POST",
            _PAGE_PATH + "/subscriptions",
            key="subscription",
            body="subscription",
            obj_type="status_page_subscription",
            fields=("channel", "contact", "subscribable_object"),
            refs=_PAGE_REF,
            required_body=("channel", "contact", "subscribable_object"),
        ),
        f"{_SP}get_subscription": _get(
            _PAGE_PATH + "/subscriptions/{subscription_id}", key="subscription"
        ),
        f"{_SP}delete_subscription": _delete(
            _PAGE_PATH + "/subscriptions/{subscription_id}"
        ),
    }
)

_AA = "pagerduty.automation_actions."
_ACTION = "/automation_actions/actions/{action_id}"
_RUNNER = "/automation_actions/runners/{runner_id}"
_ACTION_FIELDS = (
    "name",
    "description",
    "action_classification",
    "runner_id:runner",
    "only_invocable_on_unresolved_incidents",
    "allow_invocation_manually",
    "allow_invocation_from_event_orchestration",
    "map_to_all_services",
    "action_data_reference",
)
_RUNBOOK_API_KEY = ("runbook_api_key",)


def _association_ops(name, base, kind):
    plural = f"{kind}s"
    item = f"{base}/{plural}/{{{kind}_id}}"
    return {
        f"{_AA}list_{name}{plural}": _get(f"{base}/{plural}", key=plural),
        f"{_AA}associate_{name}{kind}": Op(
            "POST",
            f"{base}/{plural}",
            key=kind,
            top_refs=((f"{kind}_id", kind, f"{kind}_reference"),),
            required_body=(f"{kind}_id",),
        ),
        f"{_AA}get_{name}{kind}_association": _get(item, key=kind),
        f"{_AA}disassociate_{name}{kind}": _delete(item),
    }


OPS.update(
    {
        # --- Automation Actions ---
        f"{_AA}list": _get(
            "/automation_actions/actions",
            key="actions",
            query=(
                "name",
                "runner_id",
                "classification",
                "team_id",
                "service_id",
                "action_type",
                "cursor",
                "limit",
            ),
        ),
        f"{_AA}get": _get(_ACTION, key="action"),
        f"{_AA}create": Op(
            "POST",
            "/automation_actions/actions",
            key="action",
            body="action",
            fields=("action_type",) + _ACTION_FIELDS,
            refs=(
                ("service_ids", "services", "service_reference"),
                ("team_ids", "teams", "team_reference"),
            ),
            required_body=(
                "name",
                "description",
                "action_type",
                "action_data_reference",
            ),
        ),
        f"{_AA}update": Op(
            "PUT", _ACTION, key="action", body="action", fields=_ACTION_FIELDS
        ),
        f"{_AA}delete": _delete(_ACTION),
        **_association_ops("", _ACTION, "service"),
        **_association_ops("", _ACTION, "team"),
        f"{_AA}list_invocations": _get(
            "/automation_actions/invocations",
            key="invocations",
            query=(
                "invocation_state",
                "not_invocation_state",
                "incident_id",
                "action_id",
            ),
        ),
        f"{_AA}get_invocation": _get(
            "/automation_actions/invocations/{invocation_id}", key="invocation"
        ),
        f"{_AA}list_runners": _get(
            "/automation_actions/runners",
            key="runners",
            query=("name", "include", "cursor", "limit"),
            mask=_RUNBOOK_API_KEY,
        ),
        f"{_AA}get_runner": _get(_RUNNER, key="runner", mask=_RUNBOOK_API_KEY),
        f"{_AA}create_runner": Op(
            "POST",
            "/automation_actions/runners",
            key="runner",
            body="runner",
            fields=(
                "runner_type",
                "name",
                "description",
                "runbook_base_uri",
                "runbook_api_key",
            ),
            refs=(("team_ids", "teams", "team_reference"),),
            required_body=("runner_type", "name", "description"),
            mask=_RUNBOOK_API_KEY,
        ),
        f"{_AA}update_runner": Op(
            "PUT",
            _RUNNER,
            key="runner",
            body="runner",
            fields=("name", "description", "runbook_base_uri", "runbook_api_key"),
            mask=_RUNBOOK_API_KEY,
        ),
        f"{_AA}delete_runner": _delete(_RUNNER),
        **_association_ops("runner_", _RUNNER, "team"),
    }
)

_SS = "pagerduty.shift_schedules."
_V3_SCHEDULE = "/v3/schedules/{schedule_id}"
_ROTATION = _V3_SCHEDULE + "/rotations/{rotation_id}"
_ROTATION_EVENT = _ROTATION + "/events/{event_id}"
_SHIFT_RANGE = ("since", "until", "time_zone", "overflow")
_V3_SCHEDULE_BODY = dict(
    key="schedule",
    body="schedule",
    fields=("name", "time_zone", "description"),
    refs=(("team_ids", "teams", "team_reference"),),
)
_ROTATION_EVENT_BODY = dict(
    key="event",
    body="event",
    fields=(
        "name",
        "start_time",
        "end_time",
        "effective_since",
        "effective_until",
        "recurrence",
        "assignment_strategy",
    ),
    required_body=(
        "name",
        "start_time",
        "end_time",
        "effective_since",
        "recurrence",
        "assignment_strategy",
    ),
)

OPS.update(
    {
        # --- Shift-based schedules (v3) ---
        f"{_SS}list": _get(
            "/v3/schedules",
            key="schedules",
            query=("query", "team_ids", "user_id"),
            page=True,
        ),
        f"{_SS}get": _get(
            _V3_SCHEDULE, key="schedule", query=_SHIFT_RANGE + ("include",)
        ),
        f"{_SS}create": Op(
            "POST",
            "/v3/schedules",
            required_body=("name", "time_zone"),
            **_V3_SCHEDULE_BODY,
        ),
        f"{_SS}update": Op(
            "PUT", _V3_SCHEDULE, required_body=("time_zone",), **_V3_SCHEDULE_BODY
        ),
        f"{_SS}delete": _delete(_V3_SCHEDULE),
        f"{_SS}list_audit_records": _get(
            _V3_SCHEDULE + "/audit/records", key="records", query=_AUDIT_QUERY
        ),
        f"{_SS}list_custom_shifts": _get(
            _V3_SCHEDULE + "/custom_shifts",
            key="custom_shifts",
            query=_SHIFT_RANGE,
            required_query=("since", "until"),
        ),
        f"{_SS}create_custom_shifts": Op(
            "POST",
            _V3_SCHEDULE + "/custom_shifts",
            key="custom_shifts",
            top=("custom_shifts",),
            required_body=("custom_shifts",),
        ),
        f"{_SS}get_custom_shift": _get(
            _V3_SCHEDULE + "/custom_shifts/{custom_shift_id}", key="custom_shift"
        ),
        f"{_SS}update_custom_shift": Op(
            "PUT",
            _V3_SCHEDULE + "/custom_shifts/{custom_shift_id}",
            key="custom_shift",
            body="custom_shift",
            obj_type="custom_shift",
            fields=("start_time", "end_time", "assignments"),
            required_body=("start_time", "end_time", "assignments"),
        ),
        f"{_SS}delete_custom_shift": _delete(
            _V3_SCHEDULE + "/custom_shifts/{custom_shift_id}"
        ),
        f"{_SS}list_overrides": _get(
            _V3_SCHEDULE + "/overrides",
            key="overrides",
            query=_SHIFT_RANGE,
            required_query=("since", "until"),
        ),
        f"{_SS}create_overrides": Op(
            "POST",
            _V3_SCHEDULE + "/overrides",
            key="overrides",
            top=("overrides",),
            required_body=("overrides",),
        ),
        f"{_SS}get_override": _get(
            _V3_SCHEDULE + "/overrides/{override_id}", key="override"
        ),
        f"{_SS}update_override": Op(
            "PUT",
            _V3_SCHEDULE + "/overrides/{override_id}",
            key="override",
            body="override",
            obj_type="override_shift",
            fields=("start_time", "end_time", "overridden_member", "overriding_member"),
            required_body=("start_time", "end_time", "overriding_member"),
        ),
        f"{_SS}delete_override": _delete(_V3_SCHEDULE + "/overrides/{override_id}"),
        f"{_SS}list_rotations": _get(
            _V3_SCHEDULE + "/rotations", key="rotations", offset_page=True
        ),
        f"{_SS}create_rotation": Op(
            "POST", _V3_SCHEDULE + "/rotations", key="rotation"
        ),
        f"{_SS}get_rotation": _get(_ROTATION, key="rotation"),
        f"{_SS}delete_rotation": _delete(_ROTATION),
        f"{_SS}list_rotation_events": _get(
            _ROTATION + "/events", key="events", offset_page=True
        ),
        f"{_SS}create_rotation_event": Op(
            "POST", _ROTATION + "/events", **_ROTATION_EVENT_BODY
        ),
        f"{_SS}get_rotation_event": _get(_ROTATION_EVENT, key="event"),
        f"{_SS}update_rotation_event": Op(
            "PUT", _ROTATION_EVENT, **_ROTATION_EVENT_BODY
        ),
        f"{_SS}delete_rotation_event": _delete(_ROTATION_EVENT),
    }
)

_EN = "pagerduty.enrichment."
_SNOW = "/enrichment/integrations/servicenow/{integration_id}"
_SNOW_TABLE = _SNOW + "/tables/{table_id}"
_SNOW_CREDENTIALS = "/enrichment/integrations/servicenow/credentials"
_SNOW_CREDENTIALS_BODY = dict(
    key="credentials",
    body="credentials",
    fields=("instance_endpoint", "user", "password"),
    mask=("password",),
)
_SCHEMA = "/enrichment/schemas/{schema_id}"
_CMDB_TABLE_BODY = dict(
    key="cmdb_table",
    body="cmdb_table",
    fields=("display_name", "ci_table_name", "query_filter", "field_mappings"),
    required_body=("display_name", "ci_table_name", "field_mappings"),
)
_EE = "pagerduty.event_enrichments."
_EVENT_ENRICHMENT = "/enrichment/event_enrichments/{event_enrichment_id}"
_EVENT_ENRICHMENT_BODY = dict(
    key="event_enrichment",
    body="event_enrichment",
    fields=("name", "description"),
    refs=(("team_id", "team", "team_reference"),),
)

OPS.update(
    {
        # --- Enrichment (ServiceNow CMDB and schemas) ---
        f"{_EN}list_servicenow_integrations": _get(
            "/enrichment/integrations/servicenow", key="integrations"
        ),
        f"{_EN}create_servicenow_integration": Op(
            "POST",
            "/enrichment/integrations/servicenow",
            key="integration",
            top=("name", "description", "cmdb_tables"),
            required_body=("name", "cmdb_tables"),
        ),
        f"{_EN}get_servicenow_integration": _get(_SNOW, key="integration"),
        f"{_EN}delete_servicenow_integration": _delete(_SNOW),
        f"{_EN}add_servicenow_table": Op("POST", _SNOW + "/tables", **_CMDB_TABLE_BODY),
        f"{_EN}update_servicenow_table": Op("PUT", _SNOW_TABLE, **_CMDB_TABLE_BODY),
        f"{_EN}delete_servicenow_table": _delete(_SNOW_TABLE),
        f"{_EN}enable_servicenow_table": Op("POST", _SNOW_TABLE + "/enable"),
        # password is the ServiceNow account password; PagerDuty should never echo it.
        f"{_EN}create_servicenow_credentials": Op(
            "POST",
            _SNOW_CREDENTIALS,
            required_body=("instance_endpoint", "user", "password"),
            **_SNOW_CREDENTIALS_BODY,
        ),
        f"{_EN}get_servicenow_credentials": _get(
            _SNOW_CREDENTIALS + "/{credentials_id}",
            key="credentials",
            mask=("password",),
        ),
        f"{_EN}update_servicenow_credentials": Op(
            "PUT", _SNOW_CREDENTIALS + "/{credentials_id}", **_SNOW_CREDENTIALS_BODY
        ),
        f"{_EN}delete_servicenow_credentials": _delete(
            _SNOW_CREDENTIALS + "/{credentials_id}"
        ),
        f"{_EN}test_servicenow_table": _get(
            _SNOW_TABLE + "/test", key="enrichment_data"
        ),
        f"{_EN}query": Op(
            "POST",
            "/enrichment/query",
            key="records",
            top=("schema_id", "query"),
            required_body=("schema_id", "query"),
        ),
        f"{_EN}list_schemas": _get("/enrichment/schemas", key="schemas"),
        f"{_EN}get_schema": _get(_SCHEMA, key="schema"),
        f"{_EN}create_schema": Op(
            "POST",
            "/enrichment/schemas",
            key="schema",
            top=("integration_type", "name", "description", "fields"),
            required_body=("name", "fields"),
        ),
        f"{_EN}update_schema": Op(
            "PUT",
            _SCHEMA,
            key="schema",
            body="schema",
            fields=("name", "description"),
        ),
        f"{_EN}delete_schema": _delete(_SCHEMA),
        f"{_EN}list_records": _get(
            _SCHEMA + "/records", key="records", query=("cursor", "limit")
        ),
        f"{_EN}delete_record": _delete(_SCHEMA + "/records/{record_id}"),
        # --- Event Enrichments ---
        f"{_EE}list": _get(
            "/enrichment/event_enrichments",
            key="event_enrichments",
            query=("include",),
            offset_page=True,
        ),
        f"{_EE}get": _get(
            _EVENT_ENRICHMENT, key="event_enrichment", query=("include",)
        ),
        f"{_EE}create": Op(
            "POST",
            "/enrichment/event_enrichments",
            required_body=("name",),
            **_EVENT_ENRICHMENT_BODY,
        ),
        f"{_EE}update": Op("PUT", _EVENT_ENRICHMENT, **_EVENT_ENRICHMENT_BODY),
        f"{_EE}delete": _delete(_EVENT_ENRICHMENT),
        f"{_EE}get_default": _get("/enrichment/event_enrichments/default"),
        f"{_EE}set_default": Op(
            "PUT",
            "/enrichment/event_enrichments/default",
            top_refs=(
                ("event_enrichment_id", "default", "event_enrichment_reference"),
            ),
            required_body=("event_enrichment_id",),
        ),
        f"{_EE}list_associations": _get(
            _EVENT_ENRICHMENT + "/associations",
            key="associations",
            query=("association_type",),
            offset_page=True,
        ),
        f"{_EE}add_associations": Op(
            "POST",
            _EVENT_ENRICHMENT + "/associations",
            top=("associations",),
            required_body=("associations",),
        ),
        f"{_EE}remove_associations": Op(
            "DELETE",
            _EVENT_ENRICHMENT + "/associations",
            top=("associations",),
            required_body=("associations",),
        ),
        f"{_EE}get_rules": _get(_EVENT_ENRICHMENT + "/rules", key="orchestration_path"),
        f"{_EE}update_rules": Op(
            "PUT",
            _EVENT_ENRICHMENT + "/rules",
            key="orchestration_path",
            top=("orchestration_path",),
            required_body=("orchestration_path",),
        ),
    }
)
