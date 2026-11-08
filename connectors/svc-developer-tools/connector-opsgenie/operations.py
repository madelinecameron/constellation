"""Declarative routes for OpsGenie capabilities that need no custom shaping.

Each ``Op`` maps a capability to one HTTP call. ``{name}`` placeholders in
``path`` are filled from params and percent-encoded. Query and body specs are
``"param"`` or ``"param:wireName"``; a dotted wire name nests the value
(``"team_id:team.id"``). List values in the query string are comma-joined.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Op:
    method: str
    path: str
    key: str | None = None
    version: str = "v2"
    query: tuple = ()
    body: tuple = ()
    required: tuple = ()
    scrub: tuple = ()
    text_key: str | None = None


_ACTOR = ("user", "source", "note")
_IDT = ("identifier_type:identifierType",)
_ATTACHMENT_IDT = ("identifier_type:alertIdentifierType",)
_PAGE = ("limit", "offset", "sort", "order")
_LOG_PAGE = ("limit", "offset", "direction", "order")
_TEAM_IDT = ("team_identifier_type:teamIdentifierType",)
_SCHED_IDT = ("schedule_identifier_type:scheduleIdentifierType",)
# apiKey is the integration's inbound API key.
_INTEGRATION_KEYS = ("apiKey",)


def _alert(method, suffix, key=None, query=(), body=(), required=()):
    return Op(
        method,
        "/alerts/{alert_id}" + suffix,
        key=key,
        query=_IDT + tuple(query),
        body=tuple(body),
        required=tuple(required),
    )


def _incident(method, suffix, key=None, query=(), body=(), required=()):
    return Op(
        method,
        "/incidents/{incident_id}" + suffix,
        key=key,
        version="v1",
        query=_IDT + tuple(query),
        body=tuple(body),
        required=tuple(required),
    )


_TEAM_BODY = ("name", "description", "members")
_SCHEDULE_BODY = (
    "name",
    "description",
    "timezone",
    "enabled",
    "owner_team_id:ownerTeam.id",
    "rotations",
)
_ROTATION_BODY = (
    "name",
    "start_date:startDate",
    "end_date:endDate",
    "type",
    "length",
    "participants",
    "time_restriction:timeRestriction",
)
_OVERRIDE_BODY = (
    "alias",
    "user",
    "start_date:startDate",
    "end_date:endDate",
    "rotations",
)
_ESCALATION_BODY = (
    "name",
    "description",
    "rules",
    "owner_team_id:ownerTeam.id",
    "repeat",
)
_USER_BODY = (
    "username",
    "full_name:fullName",
    "role:role.name",
    "skype_username:skypeUsername",
    "time_zone:timeZone",
    "locale",
    "tags",
    "details",
    "user_address:userAddress",
    "invitation_disabled:invitationDisabled",
)
_FORWARDING_BODY = (
    "from_user:fromUser.username",
    "to_user:toUser.username",
    "start_date:startDate",
    "end_date:endDate",
    "alias",
)
_NOTIFICATION_RULE_BODY = (
    "name",
    "action_type:actionType",
    "criteria",
    "notification_time:notificationTime",
    "time_restriction:timeRestriction",
    "schedules",
    "steps",
    "repeat",
    "order",
    "enabled",
)
_ROUTING_RULE_BODY = (
    "name",
    "order",
    "timezone",
    "criteria",
    "time_restriction:timeRestriction",
    "notify",
)
_ROLE_BODY = (
    "name",
    "extended_role:extendedRole",
    "granted_rights:grantedRights",
    "disallowed_rights:disallowedRights",
)
_POLICY_BODY = (
    "type",
    "name",
    "policy_description:policyDescription",
    "enabled",
    "filter",
    "time_restriction:timeRestriction",
    "message",
    "continue_policy:continue",
    "alias",
    "alert_description:alertDescription",
    "entity",
    "source",
    "ignore_original_actions:ignoreOriginalActions",
    "actions",
    "ignore_original_details:ignoreOriginalDetails",
    "details",
    "ignore_original_responders:ignoreOriginalResponders",
    "responders",
    "ignore_original_tags:ignoreOriginalTags",
    "tags",
    "priority",
    "auto_restart_action:autoRestartAction",
    "auto_close_action:autoCloseAction",
    "deduplication_action:deduplicationAction",
    "delay_action:delayAction",
    "suppress",
)
_MAINTENANCE_BODY = (
    "description",
    "time_type:time.type",
    "start_date:time.startDate",
    "end_date:time.endDate",
    "rules",
)
_SERVICE_BODY = ("team_id:teamId", "name", "description", "visibility", "tags")
_INCIDENT_RULE_BODY = ("condition_match_type:conditionMatchType", "conditions")
_INCIDENT_TEMPLATE_BODY = (
    "name",
    "message",
    "description",
    "tags",
    "details",
    "priority",
    "impacted_services:impactedServices",
    "stakeholder_properties:stakeholderProperties",
)
_STEP_BODY = (
    "contact_method:contact.method",
    "contact_to:contact.to",
    "send_after_minutes:sendAfter.timeAmount",
    "enabled",
)
_TIMELINE_BODY = (
    "content:description.content",
    "content_type:description.type",
    "time",
)
_DEPLOYMENT_IDT = ("identifier_type:type",)
_DEPLOYMENT_BODY = (
    "message",
    "description",
    "external_id:externalId",
    "external_link:externalLink",
    "started_at:startedAt",
)
_INTEGRATION_BODY = (
    "type",
    "name",
    "enabled",
    "owner_team_id:ownerTeam.id",
    "allow_write_access:allowWriteAccess",
    "ignore_responders_from_payload:ignoreRespondersFromPayload",
    "suppress_notifications:suppressNotifications",
    "responders",
    "properties",
)
_HEARTBEAT_BODY = (
    "description",
    "interval",
    "interval_unit:intervalUnit",
    "enabled",
    "owner_team_id:ownerTeam.id",
    "alert_message:alertMessage",
    "alert_tags:alertTags",
    "alert_priority:alertPriority",
)

OPS = {
    # --- Alerts ---
    "opsgenie.alerts.delete": _alert("DELETE", "", query=("user", "source")),
    "opsgenie.alerts.get_request_status": Op(
        "GET", "/alerts/requests/{request_id}", key="request"
    ),
    "opsgenie.alerts.unacknowledge": _alert("POST", "/unacknowledge", body=_ACTOR),
    "opsgenie.alerts.escalate": _alert(
        "POST",
        "/escalate",
        body=("escalation_id:escalation.id",) + _ACTOR,
        required=("escalation_id",),
    ),
    "opsgenie.alerts.add_team": _alert(
        "POST",
        "/teams",
        body=("team_id:team.id",) + _ACTOR,
        required=("team_id",),
    ),
    "opsgenie.alerts.add_tags": _alert(
        "POST", "/tags", body=("tags",) + _ACTOR, required=("tags",)
    ),
    "opsgenie.alerts.remove_tags": _alert(
        "DELETE", "/tags", query=("tags",) + _ACTOR, required=("tags",)
    ),
    "opsgenie.alerts.add_details": _alert(
        "POST", "/details", body=("details",) + _ACTOR, required=("details",)
    ),
    "opsgenie.alerts.remove_details": _alert(
        "DELETE", "/details", query=("keys",) + _ACTOR, required=("keys",)
    ),
    "opsgenie.alerts.update_priority": _alert(
        "PUT", "/priority", body=("priority",), required=("priority",)
    ),
    "opsgenie.alerts.update_message": _alert(
        "PUT", "/message", body=("message",), required=("message",)
    ),
    "opsgenie.alerts.update_description": _alert(
        "PUT", "/description", body=("description",), required=("description",)
    ),
    "opsgenie.alerts.execute_action": _alert("POST", "/actions/{action}", body=_ACTOR),
    "opsgenie.alerts.list_recipients": _alert("GET", "/recipients", key="recipients"),
    "opsgenie.alerts.list_attachments": Op(
        "GET",
        "/alerts/{alert_id}/attachments",
        key="attachments",
        query=_ATTACHMENT_IDT,
    ),
    "opsgenie.alerts.get_attachment": Op(
        "GET",
        "/alerts/{alert_id}/attachments/{attachment_id}",
        key="attachment",
        query=_ATTACHMENT_IDT,
    ),
    "opsgenie.alerts.delete_attachment": Op(
        "DELETE",
        "/alerts/{alert_id}/attachments/{attachment_id}",
        query=_ATTACHMENT_IDT + ("user",),
    ),
    "opsgenie.alerts.list_saved_searches": Op(
        "GET", "/alerts/saved-searches", key="saved_searches"
    ),
    "opsgenie.alerts.get_saved_search": Op(
        "GET", "/alerts/saved-searches/{search_id}", key="saved_search", query=_IDT
    ),
    "opsgenie.alerts.create_saved_search": Op(
        "POST",
        "/alerts/saved-searches",
        key="saved_search",
        body=("name", "query", "owner:owner.username", "description", "teams"),
        required=("name", "query", "owner"),
    ),
    "opsgenie.alerts.update_saved_search": Op(
        "PATCH",
        "/alerts/saved-searches/{search_id}",
        key="saved_search",
        query=_IDT,
        body=("name", "query", "owner:owner.username", "description", "teams"),
    ),
    "opsgenie.alerts.delete_saved_search": Op(
        "DELETE", "/alerts/saved-searches/{search_id}", query=_IDT
    ),
    # --- Incidents ---
    "opsgenie.incidents.delete": _incident("DELETE", ""),
    "opsgenie.incidents.get_request_status": Op(
        "GET", "/incidents/requests/{request_id}", key="request", version="v1"
    ),
    "opsgenie.incidents.list_associated_alerts": _incident(
        "GET",
        "/associated-alert-ids",
        key="alert_ids",
        query=("limit", "offset", "order"),
    ),
    "opsgenie.incidents.list_responder_alerts": _incident(
        "GET",
        "/responder-alert-ids",
        key="alert_ids",
        query=("limit", "offset", "order"),
    ),
    "opsgenie.incidents.resolve": _incident("POST", "/resolve", body=("note",)),
    "opsgenie.incidents.reopen": _incident("POST", "/reopen", body=("note",)),
    "opsgenie.incidents.add_note": _incident(
        "POST", "/notes", body=("note",), required=("note",)
    ),
    "opsgenie.incidents.list_notes": _incident(
        "GET", "/notes", key="notes", query=_LOG_PAGE
    ),
    "opsgenie.incidents.list_logs": _incident(
        "GET", "/logs", key="logs", query=_LOG_PAGE
    ),
    "opsgenie.incidents.add_responder": _incident(
        "POST",
        "/responders",
        body=("responders:responder", "note"),
        required=("responders",),
    ),
    "opsgenie.incidents.add_tags": _incident(
        "POST", "/tags", body=("tags", "note"), required=("tags",)
    ),
    "opsgenie.incidents.remove_tags": _incident(
        "DELETE", "/tags", query=("tags", "note"), required=("tags",)
    ),
    "opsgenie.incidents.add_details": _incident(
        "POST", "/details", body=("details", "note"), required=("details",)
    ),
    "opsgenie.incidents.remove_details": _incident(
        "DELETE", "/details", query=("keys", "note"), required=("keys",)
    ),
    "opsgenie.incidents.update_priority": _incident(
        "PUT", "/priority", body=("priority",), required=("priority",)
    ),
    "opsgenie.incidents.update_message": _incident(
        "POST", "/message", body=("message",), required=("message",)
    ),
    "opsgenie.incidents.update_description": _incident(
        "PUT", "/description", body=("description",), required=("description",)
    ),
    "opsgenie.incidents.list_timeline_entries": Op(
        "GET",
        "/incident-timelines/{incident_id}/entries",
        key="timeline",
        query=(
            "group",
            "discard_hidden:discardHidden",
            "offset",
            "order",
            "limit",
            "content_type:contentType",
        ),
    ),
    "opsgenie.incidents.get_timeline_entry": Op(
        "GET",
        "/incident-timelines/{incident_id}/entries/{entry_id}",
        key="entry",
        query=("content_type:contentType",),
    ),
    "opsgenie.incidents.add_timeline_entry": Op(
        "POST",
        "/incident-timelines/{incident_id}/entries",
        key="entry",
        body=_TIMELINE_BODY,
        required=("content",),
    ),
    "opsgenie.incidents.update_timeline_entry": Op(
        "PUT",
        "/incident-timelines/{incident_id}/entries/{entry_id}",
        key="entry",
        body=_TIMELINE_BODY,
    ),
    "opsgenie.incidents.delete_timeline_entry": Op(
        "DELETE", "/incident-timelines/{incident_id}/entries/{entry_id}"
    ),
    "opsgenie.incidents.hide_timeline_entry": Op(
        "PATCH", "/incident-timelines/{incident_id}/entries/{entry_id}/hide"
    ),
    "opsgenie.incidents.unhide_timeline_entry": Op(
        "PATCH", "/incident-timelines/{incident_id}/entries/{entry_id}/unhide"
    ),
    # --- Heartbeats ---
    "opsgenie.heartbeats.update": Op(
        "PATCH", "/heartbeats/{heartbeat_name}", key="heartbeat", body=_HEARTBEAT_BODY
    ),
    "opsgenie.heartbeats.delete": Op("DELETE", "/heartbeats/{heartbeat_name}"),
    "opsgenie.heartbeats.enable": Op(
        "POST", "/heartbeats/{heartbeat_name}/enable", key="heartbeat"
    ),
    "opsgenie.heartbeats.disable": Op(
        "POST", "/heartbeats/{heartbeat_name}/disable", key="heartbeat"
    ),
    # --- Teams ---
    "opsgenie.teams.create": Op(
        "POST", "/teams", key="team", body=_TEAM_BODY, required=("name",)
    ),
    "opsgenie.teams.update": Op(
        "PATCH", "/teams/{team_id}", key="team", body=_TEAM_BODY
    ),
    "opsgenie.teams.delete": Op("DELETE", "/teams/{team_id}", query=_IDT),
    "opsgenie.teams.list_logs": Op(
        "GET",
        "/teams/{team_id}/logs",
        key="logs",
        query=_IDT + ("limit", "order", "offset"),
    ),
    "opsgenie.teams.add_member": Op(
        "POST",
        "/teams/{team_id}/members",
        key="member",
        query=_TEAM_IDT,
        body=("user_id:user.id", "role"),
        required=("user_id",),
    ),
    "opsgenie.teams.remove_member": Op(
        "DELETE", "/teams/{team_id}/members/{member_id}", query=_TEAM_IDT
    ),
    "opsgenie.teams.list_roles": Op(
        "GET", "/teams/{team_id}/roles", key="roles", query=_TEAM_IDT
    ),
    "opsgenie.teams.get_role": Op(
        "GET",
        "/teams/{team_id}/roles/{role_id}",
        key="role",
        query=_TEAM_IDT + _IDT,
    ),
    "opsgenie.teams.create_role": Op(
        "POST",
        "/teams/{team_id}/roles",
        key="role",
        query=_TEAM_IDT,
        body=("name", "rights"),
        required=("name", "rights"),
    ),
    "opsgenie.teams.update_role": Op(
        "PATCH",
        "/teams/{team_id}/roles/{role_id}",
        key="role",
        query=_TEAM_IDT + _IDT,
        body=("name", "rights"),
    ),
    "opsgenie.teams.delete_role": Op(
        "DELETE", "/teams/{team_id}/roles/{role_id}", query=_TEAM_IDT + _IDT
    ),
    "opsgenie.teams.list_routing_rules": Op(
        "GET", "/teams/{team_id}/routing-rules", key="routing_rules", query=_TEAM_IDT
    ),
    "opsgenie.teams.get_routing_rule": Op(
        "GET",
        "/teams/{team_id}/routing-rules/{rule_id}",
        key="routing_rule",
        query=_TEAM_IDT,
    ),
    "opsgenie.teams.create_routing_rule": Op(
        "POST",
        "/teams/{team_id}/routing-rules",
        key="routing_rule",
        query=_TEAM_IDT,
        body=_ROUTING_RULE_BODY,
        required=("notify",),
    ),
    "opsgenie.teams.update_routing_rule": Op(
        "PATCH",
        "/teams/{team_id}/routing-rules/{rule_id}",
        key="routing_rule",
        query=_TEAM_IDT,
        body=_ROUTING_RULE_BODY,
    ),
    "opsgenie.teams.delete_routing_rule": Op(
        "DELETE", "/teams/{team_id}/routing-rules/{rule_id}", query=_TEAM_IDT
    ),
    "opsgenie.teams.change_routing_rule_order": Op(
        "POST",
        "/teams/{team_id}/routing-rules/{rule_id}/change-order",
        query=_TEAM_IDT,
        body=("order",),
        required=("order",),
    ),
    # --- Users ---
    "opsgenie.users.create": Op(
        "POST",
        "/users",
        key="user",
        body=_USER_BODY,
        required=("username", "full_name", "role"),
    ),
    "opsgenie.users.update": Op(
        "PATCH", "/users/{user_id}", key="user", body=_USER_BODY
    ),
    "opsgenie.users.delete": Op("DELETE", "/users/{user_id}"),
    "opsgenie.users.list_escalations": Op(
        "GET", "/users/{user_id}/escalations", key="escalations"
    ),
    "opsgenie.users.list_teams": Op("GET", "/users/{user_id}/teams", key="teams"),
    "opsgenie.users.list_forwarding_rules": Op(
        "GET", "/users/{user_id}/forwarding-rules", key="forwarding_rules"
    ),
    "opsgenie.users.list_schedules": Op(
        "GET", "/users/{user_id}/schedules", key="schedules"
    ),
    "opsgenie.users.list_contacts": Op(
        "GET", "/users/{user_id}/contacts", key="contacts"
    ),
    "opsgenie.users.get_contact": Op(
        "GET", "/users/{user_id}/contacts/{contact_id}", key="contact"
    ),
    "opsgenie.users.create_contact": Op(
        "POST",
        "/users/{user_id}/contacts",
        key="contact",
        body=("method", "to"),
        required=("method", "to"),
    ),
    "opsgenie.users.update_contact": Op(
        "PATCH",
        "/users/{user_id}/contacts/{contact_id}",
        key="contact",
        body=("to",),
        required=("to",),
    ),
    "opsgenie.users.delete_contact": Op(
        "DELETE", "/users/{user_id}/contacts/{contact_id}"
    ),
    "opsgenie.users.enable_contact": Op(
        "POST", "/users/{user_id}/contacts/{contact_id}/enable", key="contact"
    ),
    "opsgenie.users.disable_contact": Op(
        "POST", "/users/{user_id}/contacts/{contact_id}/disable", key="contact"
    ),
    "opsgenie.users.list_notification_rules": Op(
        "GET", "/users/{user_id}/notification-rules", key="notification_rules"
    ),
    "opsgenie.users.get_notification_rule": Op(
        "GET",
        "/users/{user_id}/notification-rules/{rule_id}",
        key="notification_rule",
    ),
    "opsgenie.users.create_notification_rule": Op(
        "POST",
        "/users/{user_id}/notification-rules",
        key="notification_rule",
        body=_NOTIFICATION_RULE_BODY,
        required=("name", "action_type", "enabled"),
    ),
    "opsgenie.users.update_notification_rule": Op(
        "PATCH",
        "/users/{user_id}/notification-rules/{rule_id}",
        key="notification_rule",
        body=_NOTIFICATION_RULE_BODY,
    ),
    "opsgenie.users.delete_notification_rule": Op(
        "DELETE", "/users/{user_id}/notification-rules/{rule_id}"
    ),
    "opsgenie.users.enable_notification_rule": Op(
        "POST",
        "/users/{user_id}/notification-rules/{rule_id}/enable",
        key="notification_rule",
    ),
    "opsgenie.users.disable_notification_rule": Op(
        "POST",
        "/users/{user_id}/notification-rules/{rule_id}/disable",
        key="notification_rule",
    ),
    "opsgenie.users.change_notification_rule_order": Op(
        "PATCH",
        "/users/{user_id}/notification-rules/{rule_id}",
        key="notification_rule",
        body=("order",),
        required=("order",),
    ),
    "opsgenie.users.copy_notification_rules": Op(
        "POST",
        "/users/{user_id}/notification-rules/copy-to",
        body=("to_users:toUsers", "rule_types:ruleTypes"),
        required=("to_users", "rule_types"),
    ),
    "opsgenie.users.list_notification_rule_steps": Op(
        "GET",
        "/users/{user_id}/notification-rules/{rule_id}/steps",
        key="steps",
    ),
    "opsgenie.users.get_notification_rule_step": Op(
        "GET",
        "/users/{user_id}/notification-rules/{rule_id}/steps/{step_id}",
        key="step",
    ),
    "opsgenie.users.create_notification_rule_step": Op(
        "POST",
        "/users/{user_id}/notification-rules/{rule_id}/steps",
        key="step",
        body=_STEP_BODY,
        required=("contact_method", "contact_to", "enabled"),
    ),
    "opsgenie.users.update_notification_rule_step": Op(
        "PATCH",
        "/users/{user_id}/notification-rules/{rule_id}/steps/{step_id}",
        key="step",
        body=_STEP_BODY,
    ),
    "opsgenie.users.delete_notification_rule_step": Op(
        "DELETE", "/users/{user_id}/notification-rules/{rule_id}/steps/{step_id}"
    ),
    "opsgenie.users.enable_notification_rule_step": Op(
        "POST",
        "/users/{user_id}/notification-rules/{rule_id}/steps/{step_id}/enable",
        key="step",
    ),
    "opsgenie.users.disable_notification_rule_step": Op(
        "POST",
        "/users/{user_id}/notification-rules/{rule_id}/steps/{step_id}/disable",
        key="step",
    ),
    "opsgenie.users.list_saved_searches": Op(
        "GET", "/users/saved-searches", key="saved_searches"
    ),
    "opsgenie.users.get_saved_search": Op(
        "GET", "/users/saved-searches/{search_id}", key="saved_search", query=_IDT
    ),
    "opsgenie.users.delete_saved_search": Op(
        "DELETE", "/users/saved-searches/{search_id}", query=_IDT
    ),
    # --- Custom user roles ---
    "opsgenie.roles.list": Op("GET", "/roles", key="roles"),
    "opsgenie.roles.get": Op("GET", "/roles/{role_id}", key="role", query=_IDT),
    "opsgenie.roles.create": Op(
        "POST", "/roles", key="role", body=_ROLE_BODY, required=("name",)
    ),
    "opsgenie.roles.update": Op(
        "PUT", "/roles/{role_id}", key="role", query=_IDT, body=_ROLE_BODY
    ),
    "opsgenie.roles.delete": Op("DELETE", "/roles/{role_id}", query=_IDT),
    # --- Schedules ---
    "opsgenie.schedules.get": Op(
        "GET", "/schedules/{schedule_id}", key="schedule", query=_IDT
    ),
    "opsgenie.schedules.create": Op(
        "POST", "/schedules", key="schedule", body=_SCHEDULE_BODY, required=("name",)
    ),
    "opsgenie.schedules.update": Op(
        "PATCH",
        "/schedules/{schedule_id}",
        key="schedule",
        query=_IDT,
        body=_SCHEDULE_BODY,
    ),
    "opsgenie.schedules.delete": Op("DELETE", "/schedules/{schedule_id}", query=_IDT),
    "opsgenie.schedules.get_timeline": Op(
        "GET",
        "/schedules/{schedule_id}/timeline",
        key="timeline",
        query=_IDT + ("expand", "interval", "interval_unit:intervalUnit", "date"),
    ),
    "opsgenie.schedules.list_on_calls": Op(
        "GET", "/schedules/on-calls", key="on_calls", query=("flat", "date")
    ),
    "opsgenie.schedules.get_next_on_calls": Op(
        "GET",
        "/schedules/{schedule_id}/next-on-calls",
        key="next_on_calls",
        query=_SCHED_IDT + ("flat", "date"),
    ),
    "opsgenie.schedules.list_rotations": Op(
        "GET", "/schedules/{schedule_id}/rotations", key="rotations", query=_SCHED_IDT
    ),
    "opsgenie.schedules.get_rotation": Op(
        "GET",
        "/schedules/{schedule_id}/rotations/{rotation_id}",
        key="rotation",
        query=_SCHED_IDT,
    ),
    "opsgenie.schedules.create_rotation": Op(
        "POST",
        "/schedules/{schedule_id}/rotations",
        key="rotation",
        query=_SCHED_IDT,
        body=_ROTATION_BODY,
        required=("start_date", "type", "participants"),
    ),
    "opsgenie.schedules.update_rotation": Op(
        "PATCH",
        "/schedules/{schedule_id}/rotations/{rotation_id}",
        key="rotation",
        query=_SCHED_IDT,
        body=_ROTATION_BODY,
    ),
    "opsgenie.schedules.delete_rotation": Op(
        "DELETE",
        "/schedules/{schedule_id}/rotations/{rotation_id}",
        query=_SCHED_IDT,
    ),
    "opsgenie.schedules.list_overrides": Op(
        "GET", "/schedules/{schedule_id}/overrides", key="overrides", query=_SCHED_IDT
    ),
    "opsgenie.schedules.get_override": Op(
        "GET",
        "/schedules/{schedule_id}/overrides/{alias}",
        key="override",
        query=_SCHED_IDT,
    ),
    "opsgenie.schedules.create_override": Op(
        "POST",
        "/schedules/{schedule_id}/overrides",
        key="override",
        query=_SCHED_IDT,
        body=_OVERRIDE_BODY,
        required=("user", "start_date", "end_date"),
    ),
    "opsgenie.schedules.update_override": Op(
        "PUT",
        "/schedules/{schedule_id}/overrides/{alias}",
        key="override",
        query=_SCHED_IDT,
        body=("user", "start_date:startDate", "end_date:endDate", "rotations"),
        required=("user", "start_date", "end_date"),
    ),
    "opsgenie.schedules.delete_override": Op(
        "DELETE",
        "/schedules/{schedule_id}/overrides/{alias}",
        query=_SCHED_IDT,
    ),
    # --- Escalations ---
    "opsgenie.escalations.create": Op(
        "POST",
        "/escalations",
        key="escalation",
        body=_ESCALATION_BODY,
        required=("name", "rules"),
    ),
    "opsgenie.escalations.update": Op(
        "PATCH",
        "/escalations/{escalation_id}",
        key="escalation",
        query=_IDT,
        body=_ESCALATION_BODY,
    ),
    "opsgenie.escalations.delete": Op(
        "DELETE", "/escalations/{escalation_id}", query=_IDT
    ),
    # --- Forwarding rules ---
    "opsgenie.forwarding_rules.list": Op(
        "GET", "/forwarding-rules", key="forwarding_rules"
    ),
    "opsgenie.forwarding_rules.get": Op(
        "GET", "/forwarding-rules/{rule_id}", key="forwarding_rule", query=_IDT
    ),
    "opsgenie.forwarding_rules.create": Op(
        "POST",
        "/forwarding-rules",
        key="forwarding_rule",
        body=_FORWARDING_BODY,
        required=("from_user", "to_user", "start_date", "end_date"),
    ),
    "opsgenie.forwarding_rules.update": Op(
        "PUT",
        "/forwarding-rules/{rule_id}",
        key="forwarding_rule",
        query=_IDT,
        body=_FORWARDING_BODY[:4],
        required=("from_user", "to_user", "start_date", "end_date"),
    ),
    "opsgenie.forwarding_rules.delete": Op(
        "DELETE", "/forwarding-rules/{rule_id}", query=_IDT
    ),
    # --- Integrations ---
    "opsgenie.integrations.list": Op(
        "GET",
        "/integrations",
        key="integrations",
        query=("type", "team_id:teamId", "team_name:teamName"),
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.get": Op(
        "GET",
        "/integrations/{integration_id}",
        key="integration",
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.create": Op(
        "POST",
        "/integrations",
        key="integration",
        body=_INTEGRATION_BODY,
        required=("type", "name"),
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.update": Op(
        "PUT",
        "/integrations/{integration_id}",
        key="integration",
        body=_INTEGRATION_BODY,
        required=("type", "name"),
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.delete": Op("DELETE", "/integrations/{integration_id}"),
    "opsgenie.integrations.enable": Op(
        "POST",
        "/integrations/{integration_id}/enable",
        key="integration",
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.disable": Op(
        "POST",
        "/integrations/{integration_id}/disable",
        key="integration",
        scrub=_INTEGRATION_KEYS,
    ),
    "opsgenie.integrations.get_actions": Op(
        "GET", "/integrations/{integration_id}/actions", key="actions"
    ),
    "opsgenie.integrations.create_action": Op(
        "POST",
        "/integrations/{integration_id}/actions",
        key="actions",
        body=(
            "type",
            "name",
            "domain",
            "order",
            "filter",
            "user",
            "note",
            "alias",
            "message",
            "description",
            "source",
            "entity",
            "tags",
            "extra_properties:extraProperties",
            "responders",
            "priority",
            "custom_priority:customPriority",
            "append_attachments:appendAttachments",
            "ignore_extra_properties_from_payload:ignoreExtraPropertiesFromPayload",
            "ignore_responders_from_payload:ignoreRespondersFromPayload",
            "ignore_tags_from_payload:ignoreTagsFromPayload",
        ),
        required=("type", "name", "alias"),
    ),
    "opsgenie.integrations.update_actions": Op(
        "PUT",
        "/integrations/{integration_id}/actions",
        key="actions",
        body=("create", "close", "acknowledge", "add_note:addNote", "ignore"),
    ),
    # --- Policies ---
    "opsgenie.policies.list_alert_policies": Op(
        "GET", "/policies/alert", key="policies", query=("team_id:teamId",)
    ),
    "opsgenie.policies.list_notification_policies": Op(
        "GET",
        "/policies/notification",
        key="policies",
        query=("team_id:teamId",),
        required=("team_id",),
    ),
    "opsgenie.policies.get": Op(
        "GET", "/policies/{policy_id}", key="policy", query=("team_id:teamId",)
    ),
    "opsgenie.policies.create": Op(
        "POST",
        "/policies",
        key="policy",
        query=("team_id:teamId",),
        body=_POLICY_BODY,
        required=("type", "name"),
    ),
    "opsgenie.policies.update": Op(
        "PUT",
        "/policies/{policy_id}",
        key="policy",
        query=("team_id:teamId",),
        body=_POLICY_BODY,
        required=("type", "name"),
    ),
    "opsgenie.policies.delete": Op(
        "DELETE", "/policies/{policy_id}", query=("team_id:teamId",)
    ),
    "opsgenie.policies.enable": Op(
        "POST", "/policies/{policy_id}/enable", query=("team_id:teamId",)
    ),
    "opsgenie.policies.disable": Op(
        "POST", "/policies/{policy_id}/disable", query=("team_id:teamId",)
    ),
    "opsgenie.policies.change_order": Op(
        "POST",
        "/policies/{policy_id}/change-order",
        query=("team_id:teamId",),
        body=("target_index:targetIndex",),
        required=("target_index",),
    ),
    # --- Maintenance ---
    "opsgenie.maintenance.list": Op(
        "GET", "/maintenance", key="maintenance", version="v1", query=("type",)
    ),
    "opsgenie.maintenance.get": Op(
        "GET", "/maintenance/{maintenance_id}", key="maintenance", version="v1"
    ),
    "opsgenie.maintenance.create": Op(
        "POST",
        "/maintenance",
        key="maintenance",
        version="v1",
        body=_MAINTENANCE_BODY,
        required=("time_type", "rules"),
    ),
    "opsgenie.maintenance.update": Op(
        "PUT",
        "/maintenance/{maintenance_id}",
        key="maintenance",
        version="v1",
        body=_MAINTENANCE_BODY,
        required=("time_type", "rules"),
    ),
    "opsgenie.maintenance.delete": Op(
        "DELETE", "/maintenance/{maintenance_id}", version="v1"
    ),
    "opsgenie.maintenance.cancel": Op(
        "POST", "/maintenance/{maintenance_id}/cancel", version="v1"
    ),
    # --- Services ---
    "opsgenie.services.list": Op(
        "GET",
        "/services",
        key="services",
        version="v1",
        query=("query",) + _PAGE,
    ),
    "opsgenie.services.get": Op(
        "GET", "/services/{service_id}", key="service", version="v1"
    ),
    "opsgenie.services.create": Op(
        "POST",
        "/services",
        key="service",
        version="v1",
        body=_SERVICE_BODY,
        required=("team_id", "name"),
    ),
    "opsgenie.services.update": Op(
        "PATCH",
        "/services/{service_id}",
        key="service",
        version="v1",
        body=_SERVICE_BODY[1:],
        required=("name",),
    ),
    "opsgenie.services.delete": Op("DELETE", "/services/{service_id}", version="v1"),
    "opsgenie.services.list_incident_rules": Op(
        "GET",
        "/services/{service_id}/incident-rules",
        key="incident_rules",
        version="v1",
    ),
    "opsgenie.services.create_incident_rule": Op(
        "POST",
        "/services/{service_id}/incident-rules",
        key="incident_rule",
        version="v1",
        body=_INCIDENT_RULE_BODY + ("incident_properties:incidentProperties",),
        required=("incident_properties",),
    ),
    "opsgenie.services.update_incident_rule": Op(
        "PUT",
        "/services/{service_id}/incident-rules/{rule_id}",
        key="incident_rule",
        version="v1",
        body=_INCIDENT_RULE_BODY + ("incident_properties:incidentProperties",),
        required=("incident_properties",),
    ),
    "opsgenie.services.delete_incident_rule": Op(
        "DELETE", "/services/{service_id}/incident-rules/{rule_id}", version="v1"
    ),
    "opsgenie.services.get_audience_template": Op(
        "GET",
        "/services/{service_id}/audience-templates",
        key="audience_template",
        version="v1",
    ),
    "opsgenie.services.update_audience_template": Op(
        "PATCH",
        "/services/{service_id}/audience-templates",
        key="audience_template",
        version="v1",
        body=("responder", "stakeholder"),
    ),
    "opsgenie.services.list_incident_templates": Op(
        "GET",
        "/services/{service_id}/incident-templates",
        key="incident_templates",
        version="v1",
    ),
    "opsgenie.services.create_incident_template": Op(
        "POST",
        "/services/{service_id}/incident-templates",
        key="incident_template",
        version="v1",
        body=(
            "name:incidentTemplate.name",
            "incident_properties:incidentTemplate.incidentProperties",
        ),
        required=("name", "incident_properties"),
    ),
    "opsgenie.services.update_incident_template": Op(
        "PUT",
        "/services/{service_id}/incident-templates/{template_id}",
        key="incident_template",
        version="v1",
        body=("name", "incident_properties:incidentProperties"),
        required=("name", "incident_properties"),
    ),
    "opsgenie.services.delete_incident_template": Op(
        "DELETE",
        "/services/{service_id}/incident-templates/{template_id}",
        version="v1",
    ),
    # --- Incident templates ---
    "opsgenie.incident_templates.list": Op(
        "GET",
        "/incident-templates",
        key="incident_templates",
        version="v1",
        query=("limit", "offset", "order"),
    ),
    "opsgenie.incident_templates.create": Op(
        "POST",
        "/incident-templates",
        key="incident_template",
        version="v1",
        body=_INCIDENT_TEMPLATE_BODY,
        required=("name", "message", "priority", "stakeholder_properties"),
    ),
    "opsgenie.incident_templates.update": Op(
        "PUT",
        "/incident-templates/{template_id}",
        key="incident_template",
        version="v1",
        body=_INCIDENT_TEMPLATE_BODY,
        required=("name", "message", "priority", "stakeholder_properties"),
    ),
    "opsgenie.incident_templates.delete": Op(
        "DELETE", "/incident-templates/{template_id}", version="v1"
    ),
    # --- Deployments ---
    "opsgenie.deployments.create": Op(
        "POST",
        "/deployments",
        body=(
            "state",
            "environment_type:environment.type",
            "environment_id:environment.id",
            "environment_name:environment.displayName",
            "releases",
            "completed_at:completedAt",
        )
        + _DEPLOYMENT_BODY,
        required=(
            "state",
            "environment_type",
            "environment_id",
            "started_at",
            "releases",
        ),
    ),
    "opsgenie.deployments.get": Op(
        "GET", "/deployments/{deployment_id}", key="deployment", query=_DEPLOYMENT_IDT
    ),
    "opsgenie.deployments.search": Op(
        "GET",
        "/deployments/search",
        key="deployments",
        query=(
            "service_ids:serviceIds",
            "environment_ids:environmentIds",
            "start_time:startTime",
            "end_time:endTime",
            "pagination_key:paginationKey",
            "limit",
        ),
        required=("service_ids",),
    ),
    "opsgenie.deployments.get_request_status": Op(
        "GET", "/deployments/requests/{request_id}", key="request"
    ),
    "opsgenie.deployments.update_state": Op(
        "PATCH",
        "/deployments/{deployment_id}/updateState",
        query=_DEPLOYMENT_IDT,
        body=("state", "completed_at:completedAt"),
        required=("state", "completed_at"),
    ),
    "opsgenie.deployments.update": Op(
        "PATCH",
        "/deployments/{deployment_id}/update",
        query=_DEPLOYMENT_IDT,
        body=_DEPLOYMENT_BODY,
    ),
    # --- Logs ---
    "opsgenie.logs.list_files": Op(
        "GET", "/logs/list", key="files", query=("marker", "limit")
    ),
    "opsgenie.logs.get_download_url": Op(
        "GET", "/logs/download/{file_name}", text_key="download_url"
    ),
}
