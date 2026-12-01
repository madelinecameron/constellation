"""Toggl Track connector adapter — pure business logic, no gRPC/proto.

Toggl Track REST API v9, Reports API v3 and Webhooks API v1. Auth: HTTP Basic
with username=<api_token> and password=``"api_token"`` (literal string).
Email/password Basic is intentionally not supported.

Docs: https://engineering.toggl.com/docs/  (see provider reference:
https://developers.track.toggl.com/docs/)
"""

import re
from datetime import datetime, timezone
from typing import Any

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    probe_verify,
    scrub,
)

from capabilities import (
    GROUP_PATCH_PATHS,
    PROJECT_PATCH_PATHS,
    TASK_PATCH_PATHS,
    TIME_ENTRY_PATCH_PATHS,
)

API_BASE = "https://api.track.toggl.com/api/v9"
REPORTS_BASE = "https://api.track.toggl.com/reports/api/v3"
WEBHOOKS_BASE = "https://api.track.toggl.com/webhooks/api/v1"
INSIGHTS_BASE = "https://api.track.toggl.com/insights/api/v1"
CREATED_WITH = "constellation-connector"

# api_token is the owner's credential; ical_url embeds the calendar-feed token.
_WORKSPACE_SECRET_FIELDS = ["api_token", "ical_url"]

_TIME_ENTRY_FIELDS = (
    "description",
    "project_id",
    "task_id",
    "billable",
    "tags",
    "tag_ids",
)


_PROJECT_FIELDS = (
    "name",
    "client_id",
    "active",
    "is_private",
    "billable",
    "color",
    "estimated_hours",
    "auto_estimates",
    "rate",
    "currency",
    "fixed_fee",
    "start_date",
    "end_date",
    "template",
    "template_id",
    "external_reference",
)

_TASK_FIELDS = ("name", "active", "estimated_seconds", "user_id", "external_reference")

_CLIENT_FIELDS = ("name", "notes", "external_reference")

_PROJECT_USER_FIELDS = (
    "manager",
    "rate",
    "rate_change_mode",
    "labor_cost",
    "labor_cost_change_mode",
)

_REPORT_FILTER_FIELDS = (
    "start_date",
    "end_date",
    "user_ids",
    "project_ids",
    "client_ids",
    "tag_ids",
    "task_ids",
    "group_ids",
    "time_entry_ids",
    "description",
    "billable",
    "rounding",
    "rounding_minutes",
    "min_duration_seconds",
    "max_duration_seconds",
)

_DETAILED_REPORT_FIELDS = _REPORT_FILTER_FIELDS + (
    "order_by",
    "order_dir",
    "page_size",
    "first_id",
    "first_row_number",
    "first_timestamp",
    "grouped",
    "hide_amounts",
    "enrich_response",
)

_SUMMARY_REPORT_FIELDS = _REPORT_FILTER_FIELDS + (
    "grouping",
    "sub_grouping",
    "include_time_entry_ids",
    "distinguish_rates",
)

_TOTALS_REPORT_FIELDS = _REPORT_FILTER_FIELDS + (
    "granularity",
    "resolution",
    "with_graph",
    "grouped",
)

# The webhook signing secret lets the holder forge Toggl events to the callback.
_WEBHOOK_SECRET_FIELDS = ["secret"]

_PREFERENCE_FIELDS = (
    "date_format",
    "timeofday_format",
    "duration_format",
    "default_project_id",
    "default_task_id",
    "remember_last_project",
    "send_weekly_report",
    "send_product_emails",
    "send_timer_notifications",
    "send_added_to_project_notification",
    "send_daily_project_invites",
    "time_entry_invitations_notification_enabled",
)

_FAVORITE_FIELDS = (
    "description",
    "project_id",
    "task_id",
    "billable",
    "tag_ids",
    "public",
    "rank",
)

_WORKSPACE_FIELDS = (
    "name",
    "default_currency",
    "default_hourly_rate",
    "rate_change_mode",
    "limit_public_project_data",
    "only_admins_may_create_projects",
    "only_admins_may_create_tags",
    "only_admins_see_team_dashboard",
    "projects_billable_by_default",
    "projects_enforce_billable",
    "projects_private_by_default",
    "reports_collapse",
    "rounding",
    "rounding_minutes",
)

_WORKSPACE_PREFERENCE_FIELDS = (
    "disable_approvals",
    "disable_expenses",
    "disable_timesheet_view",
    "hide_start_end_times",
    "calendar_suggestion_start_date",
)

_CONSTRAINT_FIELDS = (
    "time_entry_constraints_enabled",
    "description_present",
    "project_present",
    "task_present",
    "tag_present",
    "max_tags",
)

_WORKSPACE_USER_FIELDS = (
    "inactive",
    "role",
    "role_id",
    "rate",
    "rate_change_mode",
    "labor_cost",
    "labor_cost_change_mode",
    "view_edit_billable_rates",
    "view_edit_labor_costs",
    "working_hours_in_minutes",
)

_GROUP_PATCH_MAX = 100


_RATE_CREATE_LEVELS = ("workspace", "workspace_user", "project", "project_user", "task")
_RATE_LIST_LEVELS = ("workspace", "project", "task", "user")
_RATE_MODES = ("override-all", "override-current", "start-today")

_GOAL_CREATE_FIELDS = (
    "name",
    "target_seconds",
    "comparison",
    "recurrence",
    "start_date",
    "end_date",
    "icon",
    "billable",
    "project_ids",
    "task_ids",
    "tag_ids",
    "user_id",
)

_GOAL_UPDATE_FIELDS = (
    "name",
    "target_seconds",
    "comparison",
    "end_date",
    "icon",
    "active",
)

_TIMESHEET_SETUP_CREATE_FIELDS = (
    "member_ids",
    "approver_id",
    "approver_ids",
    "periodicity",
    "start_date",
    "reminder_day",
    "reminder_time",
    "email_reminder_enabled",
    "slack_reminder_enabled",
)

_TIMESHEET_SETUP_UPDATE_FIELDS = (
    "approver_id",
    "approver_ids",
    "end_date",
    "reminder_day",
    "reminder_time",
    "email_reminder_enabled",
    "slack_reminder_enabled",
)

_SAVED_REPORT_FIELDS = ("name", "params", "public", "fixed_daterange")

_ROUNDING_FIELDS = ("billable", "rounding", "rounding_minutes")

_COMPARATIVE_FIELDS = (
    "start_date",
    "end_date",
    "resolution",
    "user_ids",
    "project_ids",
    "client_ids",
    "tag_ids",
    "task_ids",
    "group_ids",
) + _ROUNDING_FIELDS

_TRENDS_FIELDS = ("start_date", "end_date", "resolution", "currency") + _ROUNDING_FIELDS

_INSIGHTS_TRENDS_FIELDS = (
    "start_date",
    "end_date",
    "previous_period_start",
    "project_ids",
) + _ROUNDING_FIELDS

_PROFITABILITY_FIELDS = (
    "currency",
    "start_date",
    "end_date",
    "resolution",
    "client_ids",
    "project_ids",
) + _ROUNDING_FIELDS

_SHARED_REPORT_FIELDS = (
    "start_date",
    "end_date",
    "first_timestamp",
    "user_ids",
    "project_ids",
    "client_ids",
    "tag_ids",
    "task_ids",
    "group_ids",
    "description",
    "grouped",
    "grouping",
    "sub_grouping",
) + _ROUNDING_FIELDS

_CLIENT_FILTER_FIELDS = ("ids", "name", "start")

_PROJECT_FILTER_FIELDS = (
    "ids",
    "name",
    "client_ids",
    "currency",
    "is_active",
    "is_billable",
    "is_private",
    "page_size",
    "start",
)

_USER_FILTER_FIELDS = ("ids", "active", "start")

_TASK_FILTER_FIELDS = (
    "ids",
    "name",
    "active",
    "project_ids",
    "project_active",
    "user_ids",
    "page_size",
    "start",
)

_AUTH_FAILURE_RE = re.compile(
    r"incorrect username|password|api[ _]?token|authenticat|unauthori[sz]ed", re.I
)

_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)


class TogglHTTPClient(HTTPClient):
    """Toggl answers 403 both for a bad token and for a valid token lacking a role.

    Only the first means the credential is broken, so role denials surface as
    BAD_REQUEST with Toggl's message instead of INVALID_TOKEN.
    """

    def _classify_response(self, resp, extra_ok=None):  # type: ignore[override]
        if resp.status_code == 403:
            message = (resp.text or "").strip()
            if message and not _AUTH_FAILURE_RE.search(message):
                return ExecutionError(BAD_REQUEST, f"forbidden: {message[:200]}")
            return ExecutionError(INVALID_TOKEN, message[:200] or "unauthorized")
        return super()._classify_response(resp, extra_ok)


class TogglAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: TogglHTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "toggl.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "toggl.get_me": self._get_me,
            "toggl.update_me": self._update_me,
            "toggl.list_organizations": self._list_organizations,
            "toggl.get_quota": self._get_quota,
            "toggl.get_preferences": self._get_preferences,
            "toggl.list_my_projects": self._list_my_projects,
            "toggl.list_my_tasks": self._list_my_tasks,
            "toggl.list_my_tags": self._list_my_tags,
            "toggl.list_my_clients": self._list_my_clients,
            "toggl.list_workspaces": self._list_workspaces,
            "toggl.get_workspace": self._get_workspace,
            "toggl.list_workspace_users": self._list_workspace_users,
            "toggl.list_projects": self._list_projects,
            "toggl.get_project": self._get_project,
            "toggl.create_project": self._create_project,
            "toggl.update_project": self._update_project,
            "toggl.delete_project": self._delete_project,
            "toggl.pin_project": self._pin_project,
            "toggl.list_project_users": self._list_project_users,
            "toggl.add_project_user": self._add_project_user,
            "toggl.update_project_user": self._update_project_user,
            "toggl.remove_project_user": self._remove_project_user,
            "toggl.list_tasks": self._list_tasks,
            "toggl.list_project_tasks": self._list_project_tasks,
            "toggl.get_task": self._get_task,
            "toggl.create_task": self._create_task,
            "toggl.update_task": self._update_task,
            "toggl.delete_task": self._delete_task,
            "toggl.list_clients": self._list_clients,
            "toggl.get_client": self._get_client,
            "toggl.create_client": self._create_client,
            "toggl.update_client": self._update_client,
            "toggl.delete_client": self._delete_client,
            "toggl.archive_client": self._archive_client,
            "toggl.restore_client": self._restore_client,
            "toggl.list_tags": self._list_tags,
            "toggl.create_tag": self._create_tag,
            "toggl.update_tag": self._update_tag,
            "toggl.delete_tag": self._delete_tag,
            "toggl.list_time_entries": self._list_time_entries,
            "toggl.get_time_entry": self._get_time_entry,
            "toggl.get_current_time_entry": self._get_current_time_entry,
            "toggl.start_time_entry": self._start_time_entry,
            "toggl.stop_time_entry": self._stop_time_entry,
            "toggl.create_time_entry": self._create_time_entry,
            "toggl.update_time_entry": self._update_time_entry,
            "toggl.bulk_update_time_entries": self._bulk_update_time_entries,
            "toggl.delete_time_entry": self._delete_time_entry,
            "toggl.get_organization": self._get_organization,
            "toggl.list_organization_users": self._list_organization_users,
            "toggl.get_detailed_report": self._get_detailed_report,
            "toggl.get_detailed_report_totals": self._get_detailed_report_totals,
            "toggl.get_summary_report": self._get_summary_report,
            "toggl.get_weekly_report": self._get_weekly_report,
            "toggl.get_project_summary_report": self._get_project_summary_report,
            "toggl.list_webhook_event_filters": self._list_webhook_event_filters,
            "toggl.get_webhook_limits": self._get_webhook_limits,
            "toggl.list_webhook_subscriptions": self._list_webhook_subscriptions,
            "toggl.create_webhook_subscription": self._create_webhook_subscription,
            "toggl.update_webhook_subscription": self._update_webhook_subscription,
            "toggl.set_webhook_subscription_enabled": self._set_webhook_enabled,
            "toggl.delete_webhook_subscription": self._delete_webhook_subscription,
            "toggl.ping_webhook_subscription": self._ping_webhook_subscription,
            "toggl.list_countries": self._list_countries,
            "toggl.list_country_subdivisions": self._list_country_subdivisions,
            "toggl.list_currencies": self._list_currencies,
            "toggl.list_timezones": self._list_timezones,
            "toggl.list_timezone_offsets": self._list_timezone_offsets,
            "toggl.list_my_workspaces": self._list_my_workspaces,
            "toggl.list_my_projects_paginated": self._list_my_projects_paginated,
            "toggl.list_my_timesheets": self._list_my_timesheets,
            "toggl.list_my_track_reminders": self._list_my_track_reminders,
            "toggl.update_preferences": self._update_preferences,
            "toggl.list_time_entry_sharing": self._list_time_entry_sharing,
            "toggl.get_invitation": self._get_invitation,
            "toggl.list_favorites": self._list_favorites,
            "toggl.create_favorite": self._create_favorite,
            "toggl.update_favorite": self._update_favorite,
            "toggl.delete_favorite": self._delete_favorite,
            "toggl.create_suggested_favorites": self._create_suggested_favorites,
            "toggl.create_organization": self._create_organization,
            "toggl.update_organization": self._update_organization,
            "toggl.accept_organization_invitation": self._accept_organization_invitation,
            "toggl.reject_organization_invitation": self._reject_organization_invitation,
            "toggl.get_organization_owner": self._get_organization_owner,
            "toggl.list_organization_roles": self._list_organization_roles,
            "toggl.list_audit_logs": self._list_audit_logs,
            "toggl.list_organization_groups": self._list_organization_groups,
            "toggl.create_organization_group": self._create_organization_group,
            "toggl.update_organization_group": self._update_organization_group,
            "toggl.bulk_update_organization_group": self._bulk_update_organization_group,
            "toggl.delete_organization_group": self._delete_organization_group,
            "toggl.create_organization_invitation": self._create_organization_invitation,
            "toggl.resend_organization_invitation": self._resend_organization_invitation,
            "toggl.list_organization_users_detailed": self._list_organization_users_detailed,
            "toggl.update_organization_user": self._update_organization_user,
            "toggl.remove_organization_users": self._remove_organization_users,
            "toggl.create_workspace": self._create_workspace,
            "toggl.get_organization_workspace_statistics": self._get_organization_workspace_statistics,
            "toggl.list_organization_workspace_groups": self._list_organization_workspace_groups,
            "toggl.list_organization_workspace_users": self._list_organization_workspace_users,
            "toggl.remove_organization_workspace_users": self._remove_organization_workspace_users,
            "toggl.update_workspace": self._update_workspace,
            "toggl.get_workspace_preferences": self._get_workspace_preferences,
            "toggl.update_workspace_preferences": self._update_workspace_preferences,
            "toggl.get_workspace_statistics": self._get_workspace_statistics,
            "toggl.list_workspace_currencies": self._list_workspace_currencies,
            "toggl.get_time_entry_constraints": self._get_time_entry_constraints,
            "toggl.update_time_entry_constraints": self._update_time_entry_constraints,
            "toggl.list_expenses": self._list_expenses,
            "toggl.get_dashboard_all_activity": self._get_dashboard_all_activity,
            "toggl.get_dashboard_most_active": self._get_dashboard_most_active,
            "toggl.get_dashboard_top_activity": self._get_dashboard_top_activity,
            "toggl.list_workspace_users_by_ids": self._list_workspace_users_by_ids,
            "toggl.list_workspace_memberships": self._list_workspace_memberships,
            "toggl.update_workspace_membership": self._update_workspace_membership,
            "toggl.remove_workspace_membership": self._remove_workspace_membership,
            "toggl.create_group": self._create_group,
            "toggl.update_group": self._update_group,
            "toggl.delete_group": self._delete_group,
            "toggl.get_projects_billable_amounts": self._get_projects_billable_amounts,
            "toggl.get_projects_task_count": self._get_projects_task_count,
            "toggl.get_projects_user_count": self._get_projects_user_count,
            "toggl.list_project_templates": self._list_project_templates,
            "toggl.bulk_update_projects": self._bulk_update_projects,
            "toggl.list_project_periods": self._list_project_periods,
            "toggl.get_project_statistics": self._get_project_statistics,
            "toggl.bulk_update_tasks": self._bulk_update_tasks,
            "toggl.list_project_users_paginated": self._list_project_users_paginated,
            "toggl.list_project_groups": self._list_project_groups,
            "toggl.add_project_group": self._add_project_group,
            "toggl.remove_project_group": self._remove_project_group,
            "toggl.list_clients_by_ids": self._list_clients_by_ids,
            "toggl.bulk_archive_clients": self._bulk_archive_clients,
            "toggl.bulk_delete_clients": self._bulk_delete_clients,
            "toggl.list_basic_tasks": self._list_basic_tasks,
            "toggl.list_tasks_by_ids": self._list_tasks_by_ids,
            "toggl.create_rate": self._create_rate,
            "toggl.list_rates": self._list_rates,
            "toggl.list_alerts": self._list_alerts,
            "toggl.create_alert": self._create_alert,
            "toggl.update_alert": self._update_alert,
            "toggl.delete_alert": self._delete_alert,
            "toggl.list_alert_deliveries": self._list_alert_deliveries,
            "toggl.list_goals": self._list_goals,
            "toggl.get_goal": self._get_goal,
            "toggl.create_goal": self._create_goal,
            "toggl.update_goal": self._update_goal,
            "toggl.delete_goal": self._delete_goal,
            "toggl.list_track_reminders": self._list_track_reminders,
            "toggl.create_track_reminder": self._create_track_reminder,
            "toggl.update_track_reminder": self._update_track_reminder,
            "toggl.delete_track_reminder": self._delete_track_reminder,
            "toggl.list_time_entry_invitations": self._list_time_entry_invitations,
            "toggl.respond_time_entry_invitation": self._respond_time_entry_invitation,
            "toggl.list_timesheet_setups": self._list_timesheet_setups,
            "toggl.create_timesheet_setup": self._create_timesheet_setup,
            "toggl.update_timesheet_setup": self._update_timesheet_setup,
            "toggl.delete_timesheet_setup": self._delete_timesheet_setup,
            "toggl.list_timesheets": self._list_timesheets,
            "toggl.update_timesheet": self._update_timesheet,
            "toggl.bulk_update_timesheets": self._bulk_update_timesheets,
            "toggl.get_timesheet_hours": self._get_timesheet_hours,
            "toggl.get_timesheet_history": self._get_timesheet_history,
            "toggl.list_timesheet_time_entries": self._list_timesheet_time_entries,
            "toggl.list_saved_reports": self._list_saved_reports,
            "toggl.get_saved_report": self._get_saved_report,
            "toggl.create_saved_report": self._create_saved_report,
            "toggl.update_saved_report": self._update_saved_report,
            "toggl.bulk_update_saved_reports": self._bulk_update_saved_reports,
            "toggl.delete_saved_report": self._delete_saved_report,
            "toggl.bulk_delete_saved_reports": self._bulk_delete_saved_reports,
            "toggl.list_scheduled_reports": self._list_scheduled_reports,
            "toggl.create_scheduled_report": self._create_scheduled_report,
            "toggl.delete_scheduled_report": self._delete_scheduled_report,
            "toggl.get_comparative_report": self._get_comparative_report,
            "toggl.get_client_trends": self._get_client_trends,
            "toggl.get_project_trends": self._get_project_trends,
            "toggl.get_user_trends": self._get_user_trends,
            "toggl.get_project_trends_insights": self._get_project_trends_insights,
            "toggl.get_profitability_report": self._get_profitability_report,
            "toggl.get_projects_summary_report": self._get_projects_summary_report,
            "toggl.get_shared_report": self._get_shared_report,
            "toggl.list_report_clients": self._list_report_clients,
            "toggl.search_report_clients": self._search_report_clients,
            "toggl.list_report_projects": self._list_report_projects,
            "toggl.search_report_projects": self._search_report_projects,
            "toggl.list_report_users": self._list_report_users,
            "toggl.search_report_users": self._search_report_users,
            "toggl.list_report_tasks": self._list_report_tasks,
            "toggl.search_report_tasks": self._search_report_tasks,
            "toggl.list_report_project_groups": self._list_report_project_groups,
            "toggl.list_report_project_users": self._list_report_project_users,
            "toggl.get_report_project_statuses": self._get_report_project_statuses,
            "toggl.get_report_task_statuses": self._get_report_task_statuses,
            "toggl.validate_webhook_subscription": self._validate_webhook_subscription,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[TogglHTTPClient, tuple, dict]:
        token = credentials.get("api_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_token in credentials")
        auth = (token, "api_token")
        headers = {"Accept": "application/json"}
        return self._http_factory(), auth, headers

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        json: Any = None,
        params: dict | None = None,
    ):
        http, auth, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"auth": auth, "headers": headers}
        if json is not None:
            kwargs["json"] = json
        if params:
            kwargs["params"] = params
        return http.request(method, path, **kwargs)

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        json: Any = None,
        params: dict | None = None,
    ) -> Any:
        return _json_or_none(
            self._request(method, path, credentials, json=json, params=params)
        )

    # -- Me / Workspaces ------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me", credentials)
        # Toggl's /me echoes back the caller's api_token. Drop it so an agent
        # with a narrow capability can't extract the credential and bypass
        # the gateway. See specs/connector-response-scrubbing.md.
        return {"user": scrub.drop(payload or {}, ["api_token"])}

    def _update_me(self, params: dict, credentials: dict) -> dict:
        body = _pick(
            params,
            (
                "fullname",
                "email",
                "timezone",
                "beginning_of_week",
                "default_workspace_id",
                "country_id",
            ),
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_me requires at least one field")
        payload = self._send("PUT", "/me", credentials, json=body)
        # PUT /me returns the full user record including api_token.
        return {"user": scrub.drop(payload or {}, ["api_token"])}

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/organizations", credentials)
        return {"organizations": payload or []}

    def _get_quota(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/quota", credentials)
        return {"quotas": payload or []}

    def _get_preferences(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/preferences", credentials)
        return {"preferences": payload or {}}

    def _list_my_projects(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("include_archived") is not None:
            query["include_archived"] = _bool_str(params["include_archived"])
        if params.get("since") is not None:
            query["since"] = str(int(params["since"]))
        payload = self._send("GET", "/me/projects", credentials, params=query or None)
        return {"projects": payload or []}

    def _list_my_tasks(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("include_not_active") is not None:
            query["include_not_active"] = _bool_str(params["include_not_active"])
        if params.get("since") is not None:
            query["since"] = str(int(params["since"]))
        if params.get("meta"):
            query["meta"] = "true"
        if params.get("offset") is not None:
            query["offset"] = str(int(params["offset"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 200))
        payload = self._send("GET", "/me/tasks", credentials, params=query or None)
        return {"tasks": payload or []}

    def _list_my_tags(self, params: dict, credentials: dict) -> dict:
        payload = self._send(
            "GET", "/me/tags", credentials, params=_since_query(params)
        )
        return {"tags": payload or []}

    def _list_my_clients(self, params: dict, credentials: dict) -> dict:
        payload = self._send(
            "GET", "/me/clients", credentials, params=_since_query(params)
        )
        return {"clients": payload or []}

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/workspaces", credentials)
        return {
            "workspaces": [
                scrub.drop(ws, _WORKSPACE_SECRET_FIELDS) for ws in payload or []
            ]
        }

    def _get_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send("GET", f"/workspaces/{workspace_id}", credentials)
        return {"workspace": scrub.drop(payload or {}, _WORKSPACE_SECRET_FIELDS)}

    def _list_workspace_users(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query: dict[str, str] = {}
        if params.get("exclude_deleted") is not None:
            query["exclude_deleted"] = _bool_str(params["exclude_deleted"])
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/users",
            credentials,
            params=query or None,
        )
        return {"users": payload or []}

    # -- Projects -------------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query: dict[str, str] = {}
        if params.get("active") is not None:
            query["active"] = "true" if params["active"] else "false"
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 200))
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/projects",
            credentials,
            params=query or None,
        )
        return {"projects": payload or []}

    def _get_project(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/projects/{project_id}", credentials
        )
        return {"project": payload or {}}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        _required(params, "name")
        body = _pick(params, _PROJECT_FIELDS)
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/projects", credentials, json=body
        )
        return {"project": payload or {}}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        body = _pick(params, _PROJECT_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project requires at least one field"
            )
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/projects/{project_id}",
            credentials,
            json=body,
        )
        return {"project": payload or {}}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        query = None
        if params.get("time_entry_deletion_mode"):
            query = {"teDeletionMode": str(params["time_entry_deletion_mode"])}
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/projects/{project_id}",
            credentials,
            params=query,
        )
        return {"deleted": True, "project_id": project_id}

    def _pin_project(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        pin = _required(params, "pin")
        self._send(
            "POST",
            f"/workspaces/{workspace_id}/projects/{project_id}/pin",
            credentials,
            json={"pin": bool(pin)},
        )
        return {"project_id": project_id, "pinned": bool(pin)}

    # -- Project users ----------------------------------------------------------

    def _list_project_users(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query: dict[str, str] = {}
        if params.get("project_ids"):
            query["project_ids"] = ",".join(
                str(i) for i in _id_list(params, "project_ids")
            )
        if params.get("user_id") is not None:
            query["user_id"] = str(_id(params, "user_id"))
        if params.get("with_group_members") is not None:
            query["with_group_members"] = _bool_str(params["with_group_members"])
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/project_users",
            credentials,
            params=query or None,
        )
        return {"project_users": payload or []}

    def _add_project_user(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body: dict[str, Any] = {
            "project_id": _id(params, "project_id"),
            "user_id": _id(params, "user_id"),
        }
        body.update(_pick(params, _PROJECT_USER_FIELDS))
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/project_users", credentials, json=body
        )
        return {"project_user": payload or {}}

    def _update_project_user(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_user_id = _id(params, "project_user_id")
        body = _pick(params, _PROJECT_USER_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project_user requires at least one field"
            )
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/project_users/{project_user_id}",
            credentials,
            json=body,
        )
        return {"project_user": payload or {}}

    def _remove_project_user(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_user_id = _id(params, "project_user_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/project_users/{project_user_id}",
            credentials,
        )
        return {"deleted": True, "project_user_id": project_user_id}

    # -- Tasks ------------------------------------------------------------------

    def _list_tasks(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query: dict[str, str] = {}
        if params.get("project_id") is not None:
            query["pid"] = str(_id(params, "project_id"))
        if params.get("active") is not None:
            query["active"] = _bool_str(params["active"])
        if params.get("since") is not None:
            query["since"] = str(int(params["since"]))
        if params.get("search"):
            query["search"] = str(params["search"])
        if params.get("sort_field"):
            query["sort_field"] = str(params["sort_field"])
        if params.get("sort_order"):
            query["sort_order"] = str(params["sort_order"])
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 200))
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/tasks",
            credentials,
            params=query or None,
        )
        payload = payload or {}
        return {
            "tasks": payload.get("data") or [],
            "page": payload.get("page"),
            "per_page": payload.get("per_page"),
            "total_count": payload.get("total_count"),
        }

    def _list_project_tasks(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        query = None
        if params.get("active") is not None:
            query = {"active": _bool_str(params["active"])}
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/tasks",
            credentials,
            params=query,
        )
        return {"tasks": payload or []}

    def _task_path(self, params: dict) -> str:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        task_id = _id(params, "task_id")
        return f"/workspaces/{workspace_id}/projects/{project_id}/tasks/{task_id}"

    def _get_task(self, params: dict, credentials: dict) -> dict:
        path = self._task_path(params)
        return {"task": self._send("GET", path, credentials) or {}}

    def _create_task(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        _required(params, "name")
        body = _pick(params, _TASK_FIELDS)
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/projects/{project_id}/tasks",
            credentials,
            json=body,
        )
        return {"task": payload or {}}

    def _update_task(self, params: dict, credentials: dict) -> dict:
        path = self._task_path(params)
        body = _pick(params, _TASK_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_task requires at least one field")
        payload = self._send("PUT", path, credentials, json=body)
        return {"task": payload or {}}

    def _delete_task(self, params: dict, credentials: dict) -> dict:
        path = self._task_path(params)
        self._send("DELETE", path, credentials)
        return {"deleted": True, "task_id": int(params["task_id"])}

    # -- Clients ----------------------------------------------------------------

    def _list_clients(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query: dict[str, str] = {}
        if params.get("status"):
            query["status"] = str(params["status"])
        if params.get("name"):
            query["name"] = str(params["name"])
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/clients",
            credentials,
            params=query or None,
        )
        return {"clients": payload or []}

    def _client_path(self, params: dict) -> str:
        workspace_id = _id(params, "workspace_id")
        client_id = _id(params, "client_id")
        return f"/workspaces/{workspace_id}/clients/{client_id}"

    def _get_client(self, params: dict, credentials: dict) -> dict:
        path = self._client_path(params)
        return {"client": self._send("GET", path, credentials) or {}}

    def _create_client(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        _required(params, "name")
        body = _pick(params, _CLIENT_FIELDS)
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/clients", credentials, json=body
        )
        return {"client": payload or {}}

    def _update_client(self, params: dict, credentials: dict) -> dict:
        path = self._client_path(params)
        body = _pick(params, _CLIENT_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_client requires at least one field"
            )
        payload = self._send("PUT", path, credentials, json=body)
        return {"client": payload or {}}

    def _delete_client(self, params: dict, credentials: dict) -> dict:
        path = self._client_path(params)
        self._send("DELETE", path, credentials)
        return {"deleted": True, "client_id": int(params["client_id"])}

    def _archive_client(self, params: dict, credentials: dict) -> dict:
        path = self._client_path(params)
        payload = self._send("POST", f"{path}/archive", credentials)
        return {"archived_project_ids": payload or []}

    def _restore_client(self, params: dict, credentials: dict) -> dict:
        path = self._client_path(params)
        body: dict[str, Any] = {}
        if params.get("restore_all_projects") is not None:
            body["restore_all_projects"] = bool(params["restore_all_projects"])
        if params.get("project_ids"):
            body["projects"] = _id_list(params, "project_ids")
        payload = self._send("POST", f"{path}/restore", credentials, json=body)
        return {"client": payload or {}}

    # -- Tags -------------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send("GET", f"/workspaces/{workspace_id}/tags", credentials)
        return {"tags": payload or []}

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        name = _required(params, "name")
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/tags", credentials, json={"name": name}
        )
        return {"tag": payload or {}}

    def _update_tag(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        tag_id = _id(params, "tag_id")
        name = _required(params, "name")
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/tags/{tag_id}",
            credentials,
            json={"name": name},
        )
        return {"tag": payload or {}}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        tag_id = _id(params, "tag_id")
        self._send("DELETE", f"/workspaces/{workspace_id}/tags/{tag_id}", credentials)
        return {"deleted": True, "tag_id": tag_id}

    # -- Time entries --------------------------------------------------------

    def _list_time_entries(self, params: dict, credentials: dict) -> dict:
        query: dict[str, str] = {}
        if params.get("start_date"):
            query["start_date"] = str(params["start_date"])
        if params.get("end_date"):
            query["end_date"] = str(params["end_date"])
        if params.get("since") is not None:
            query["since"] = str(int(params["since"]))
        if params.get("before"):
            query["before"] = str(params["before"])
        if params.get("meta"):
            query["meta"] = "true"
        payload = self._send(
            "GET", "/me/time_entries", credentials, params=query or None
        )
        return {"time_entries": payload or []}

    def _get_time_entry(self, params: dict, credentials: dict) -> dict:
        time_entry_id = _id(params, "time_entry_id")
        query: dict[str, str] = {}
        if params.get("meta"):
            query["meta"] = "true"
        if params.get("include_sharing"):
            query["include_sharing"] = "true"
        payload = self._send(
            "GET",
            f"/me/time_entries/{time_entry_id}",
            credentials,
            params=query or None,
        )
        return {"time_entry": payload or {}}

    def _get_current_time_entry(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/time_entries/current", credentials)
        return {"time_entry": payload}

    def _start_time_entry(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body: dict[str, Any] = {
            "workspace_id": workspace_id,
            "duration": -1,
            "start": params.get("start") or _now_iso(),
            "created_with": CREATED_WITH,
        }
        body.update(_pick(params, _TIME_ENTRY_FIELDS))
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/time_entries", credentials, json=body
        )
        return {"time_entry": payload or {}}

    def _stop_time_entry(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        time_entry_id = _id(params, "time_entry_id")
        payload = self._send(
            "PATCH",
            f"/workspaces/{workspace_id}/time_entries/{time_entry_id}/stop",
            credentials,
        )
        return {"time_entry": payload or {}}

    def _create_time_entry(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        start = _required(params, "start")

        body: dict[str, Any] = {
            "workspace_id": workspace_id,
            "start": start,
            "created_with": CREATED_WITH,
        }
        if params.get("duration") is not None:
            body["duration"] = int(params["duration"])
        if params.get("stop") is not None:
            body["stop"] = params["stop"]
        if "duration" not in body and "stop" not in body:
            raise ExecutionError(
                BAD_REQUEST,
                "create_time_entry requires either duration (seconds) or stop (ISO timestamp)",
            )
        body.update(_pick(params, _TIME_ENTRY_FIELDS))

        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/time_entries", credentials, json=body
        )
        return {"time_entry": payload or {}}

    def _update_time_entry(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        time_entry_id = _id(params, "time_entry_id")
        body = _pick(
            params,
            _TIME_ENTRY_FIELDS + ("start", "stop", "duration", "tag_action", "user_id"),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_time_entry requires at least one field"
            )
        body["workspace_id"] = workspace_id
        query = {"meta": "true"} if params.get("meta") else None
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/time_entries/{time_entry_id}",
            credentials,
            json=body,
            params=query,
        )
        return {"time_entry": payload or {}}

    def _bulk_update_time_entries(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        ids = _id_list(params, "time_entry_ids")
        if not ids:
            raise ExecutionError(BAD_REQUEST, "time_entry_ids must not be empty")
        if len(ids) > 100:
            raise ExecutionError(BAD_REQUEST, "time_entry_ids accepts at most 100 IDs")
        body = _patch_operations(params, TIME_ENTRY_PATCH_PATHS)
        payload = self._send(
            "PATCH",
            f"/workspaces/{workspace_id}/time_entries/{','.join(str(i) for i in ids)}",
            credentials,
            json=body,
        )
        return _patch_result(payload)

    def _delete_time_entry(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        time_entry_id = _id(params, "time_entry_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/time_entries/{time_entry_id}",
            credentials,
        )
        return {"deleted": True, "time_entry_id": time_entry_id}

    # -- Organizations ----------------------------------------------------------

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        payload = self._send("GET", f"/organizations/{organization_id}", credentials)
        return {"organization": payload or {}}

    def _list_organization_users(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        query: dict[str, str] = {}
        if params.get("filter"):
            query["filter"] = str(params["filter"])
        if params.get("active_status"):
            query["active_status"] = ",".join(str(s) for s in params["active_status"])
        if params.get("only_admins"):
            query["only_admins"] = "true"
        if params.get("workspace_ids"):
            query["workspaces"] = ",".join(
                str(i) for i in _id_list(params, "workspace_ids")
            )
        if params.get("page") is not None:
            query["page"] = str(int(params["page"]))
        if params.get("per_page") is not None:
            query["per_page"] = str(_clamp(params["per_page"], 1, 200))
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/users",
            credentials,
            params=query or None,
        )
        return {"users": payload or []}

    # -- Reports (v3) -----------------------------------------------------------

    def _report_post(self, path: str, body: dict, credentials: dict):
        return self._request("POST", f"{REPORTS_BASE}{path}", credentials, json=body)

    def _get_detailed_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _DETAILED_REPORT_FIELDS)
        resp = self._report_post(
            f"/workspace/{workspace_id}/search/time_entries", body, credentials
        )
        return {
            "rows": _json_or_none(resp) or [],
            "next_id": _int_header(resp, "X-Next-ID"),
            "next_row_number": _int_header(resp, "X-Next-Row-Number"),
            "next_timestamp": _int_header(resp, "X-Next-Timestamp"),
        }

    def _get_detailed_report_totals(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _TOTALS_REPORT_FIELDS)
        resp = self._report_post(
            f"/workspace/{workspace_id}/search/time_entries/totals", body, credentials
        )
        return {"totals": _json_or_none(resp) or {}}

    def _get_summary_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _SUMMARY_REPORT_FIELDS)
        resp = self._report_post(
            f"/workspace/{workspace_id}/summary/time_entries", body, credentials
        )
        return {"report": _json_or_none(resp) or {}}

    def _get_weekly_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _REPORT_FILTER_FIELDS)
        resp = self._report_post(
            f"/workspace/{workspace_id}/weekly/time_entries", body, credentials
        )
        return {"rows": _json_or_none(resp) or []}

    def _get_project_summary_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        body = _pick(params, ("start_date", "end_date"))
        resp = self._report_post(
            f"/workspace/{workspace_id}/projects/{project_id}/summary",
            body,
            credentials,
        )
        return {"summary": _json_or_none(resp) or {}}

    # -- Webhooks (v1) ----------------------------------------------------------

    def _list_webhook_event_filters(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", f"{WEBHOOKS_BASE}/event_filters", credentials)
        return {"event_filters": payload or {}}

    def _get_webhook_limits(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"{WEBHOOKS_BASE}/limits/{workspace_id}", credentials
        )
        return {"limits": payload or {}}

    def _list_webhook_subscriptions(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}", credentials
        )
        return {
            "subscriptions": [
                scrub.drop(s, _WEBHOOK_SECRET_FIELDS) for s in payload or []
            ]
        }

    def _webhook_body(self, params: dict, enabled: bool) -> dict:
        body = {
            "url_callback": _required(params, "url_callback"),
            "description": _required(params, "description"),
            "event_filters": _event_filters(params),
            "enabled": enabled,
        }
        if params.get("secret"):
            body["secret"] = params["secret"]
        return body

    def _current_webhook_enabled(
        self, workspace_id: int, subscription_id: int, credentials: dict
    ) -> bool:
        subscriptions = self._send(
            "GET", f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}", credentials
        )
        for sub in subscriptions or []:
            if sub.get("subscription_id") == subscription_id:
                return bool(sub.get("enabled"))
        raise ExecutionError(
            NOT_FOUND, f"webhook subscription {subscription_id} not found"
        )

    def _create_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = self._webhook_body(params, bool(params.get("enabled", True)))
        payload = self._send(
            "POST",
            f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}",
            credentials,
            json=body,
        )
        return {"subscription": scrub.drop(payload or {}, _WEBHOOK_SECRET_FIELDS)}

    def _update_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        subscription_id = _id(params, "subscription_id")
        if params.get("enabled") is None:
            enabled = self._current_webhook_enabled(
                workspace_id, subscription_id, credentials
            )
        else:
            enabled = bool(params["enabled"])
        body = self._webhook_body(params, enabled)
        payload = self._send(
            "PUT",
            f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}/{subscription_id}",
            credentials,
            json=body,
        )
        return {"subscription": scrub.drop(payload or {}, _WEBHOOK_SECRET_FIELDS)}

    def _set_webhook_enabled(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        subscription_id = _id(params, "subscription_id")
        enabled = _required(params, "enabled")
        payload = self._send(
            "PATCH",
            f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}/{subscription_id}",
            credentials,
            json={"enabled": bool(enabled)},
        )
        return {"subscription": scrub.drop(payload or {}, _WEBHOOK_SECRET_FIELDS)}

    def _delete_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        subscription_id = _id(params, "subscription_id")
        self._send(
            "DELETE",
            f"{WEBHOOKS_BASE}/subscriptions/{workspace_id}/{subscription_id}",
            credentials,
        )
        return {"deleted": True, "subscription_id": subscription_id}

    def _ping_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        subscription_id = _id(params, "subscription_id")
        payload = self._send(
            "POST",
            f"{WEBHOOKS_BASE}/ping/{workspace_id}/{subscription_id}",
            credentials,
        )
        return {"result": payload or {}}

    # -- Reference data ---------------------------------------------------------

    def _list_countries(self, params: dict, credentials: dict) -> dict:
        return {"countries": self._send("GET", "/countries", credentials) or []}

    def _list_country_subdivisions(self, params: dict, credentials: dict) -> dict:
        country_id = _id(params, "country_id")
        payload = self._send(
            "GET", f"/countries/{country_id}/subdivisions", credentials
        )
        return {"subdivisions": payload or []}

    def _list_currencies(self, params: dict, credentials: dict) -> dict:
        return {"currencies": self._send("GET", "/currencies", credentials) or []}

    def _list_timezones(self, params: dict, credentials: dict) -> dict:
        return {"timezones": self._send("GET", "/timezones", credentials) or []}

    def _list_timezone_offsets(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/timezones/offsets", credentials)
        return {"timezones": payload or []}

    # -- Me (extended) ----------------------------------------------------------

    def _list_my_workspaces(self, params: dict, credentials: dict) -> dict:
        payload = self._send(
            "GET", "/me/workspaces", credentials, params=_since_query(params)
        )
        return {
            "workspaces": [
                scrub.drop(ws, _WORKSPACE_SECRET_FIELDS) for ws in payload or []
            ]
        }

    def _list_my_projects_paginated(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            {"start_project_id": "id", "since": "int", "per_page": "int"},
        )
        payload = self._send("GET", "/me/projects/paginated", credentials, params=query)
        projects = payload or []
        return {
            "projects": projects,
            "next_start_project_id": projects[-1].get("id") if projects else None,
        }

    def _list_my_timesheets(self, params: dict, credentials: dict) -> dict:
        return {"timesheets": self._send("GET", "/me/timesheets", credentials) or []}

    def _list_my_track_reminders(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", "/me/track_reminders", credentials)
        return {"reminders": payload or []}

    def _update_preferences(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, _PREFERENCE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_preferences requires at least one field"
            )
        if isinstance(body.get("remember_last_project"), bool):
            body["remember_last_project"] = _bool_str(body["remember_last_project"])
        self._send("POST", "/me/preferences", credentials, json=body)
        return {"updated": True, "preferences": body}

    def _list_time_entry_sharing(self, params: dict, credentials: dict) -> dict:
        entries = _required(params, "time_entries")
        if not isinstance(entries, list) or not entries:
            raise ExecutionError(BAD_REQUEST, "time_entries must be a non-empty list")
        body = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise ExecutionError(BAD_REQUEST, "each time entry must be an object")
            body.append(
                {
                    "workspace_id": _id(entry, "workspace_id"),
                    "time_entry_id": _id(entry, "time_entry_id"),
                }
            )
        payload = self._send(
            "POST", "/me/time_entries_shared_with", credentials, json=body
        )
        return {"sharing": payload or []}

    def _get_invitation(self, params: dict, credentials: dict) -> dict:
        code = _code(params, "invitation_code")
        payload = self._send("GET", f"/invitations/{code}", credentials)
        # token is the invitee's signup credential for this invitation.
        return {"invitation": scrub.drop(payload or {}, ["token"])}

    # -- Favorites --------------------------------------------------------------

    def _list_favorites(self, params: dict, credentials: dict) -> dict:
        if params.get("workspace_id") is not None:
            path = f"/workspaces/{_id(params, 'workspace_id')}/favorites"
        else:
            path = "/me/favorites"
        payload = self._send("GET", path, credentials, params=_since_query(params))
        return {"favorites": payload or []}

    def _favorite_body(self, params: dict) -> dict:
        body = _pick(params, _FAVORITE_FIELDS)
        for key in ("project_id", "task_id"):
            if key in body:
                body[key] = _id(params, key)
        if "tag_ids" in body:
            body["tag_ids"] = _id_list(params, "tag_ids")
        return body

    def _create_favorite(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/favorites",
            credentials,
            json=self._favorite_body(params),
            params=_meta_query(params),
        )
        return {"favorite": payload or {}}

    def _update_favorite(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = self._favorite_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_favorite requires at least one field"
            )
        body["favorite_id"] = _id(params, "favorite_id")
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/favorites",
            credentials,
            json=body,
            params=_meta_query(params),
        )
        return {"favorite": payload or {}}

    def _delete_favorite(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        favorite_id = _id(params, "favorite_id")
        self._send(
            "DELETE", f"/workspaces/{workspace_id}/favorites/{favorite_id}", credentials
        )
        return {"deleted": True, "favorite_id": favorite_id}

    def _create_suggested_favorites(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/favorites/suggestions", credentials
        )
        return {"favorites": payload or []}

    # -- Organizations (extended) -----------------------------------------------

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "workspace_name": _required(params, "workspace_name"),
        }
        payload = self._send("POST", "/organizations", credentials, json=body)
        return {"organization": payload or {}}

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        name = _required(params, "name")
        payload = self._send(
            "PUT", f"/organizations/{organization_id}", credentials, json={"name": name}
        )
        return {"organization": payload or {}, "organization_id": organization_id}

    def _accept_organization_invitation(self, params: dict, credentials: dict) -> dict:
        code = _code(params, "invitation_code")
        payload = self._send(
            "POST", f"/organizations/invitations/{code}/accept", credentials
        )
        return {"accepted": True, "result": payload or {}}

    def _reject_organization_invitation(self, params: dict, credentials: dict) -> dict:
        code = _code(params, "invitation_code")
        self._send("POST", f"/organizations/invitations/{code}/reject", credentials)
        return {"rejected": True}

    def _get_organization_owner(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        payload = self._send(
            "GET", f"/organizations/{organization_id}/owner", credentials
        )
        return {"owner": payload or {}}

    def _list_organization_roles(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/roles",
            credentials,
            params=_query(params, {"include_permissions": "bool"}),
        )
        return {"roles": payload or []}

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        start = _datetime(params, "from")
        end = _datetime(params, "to")
        query = _query(
            params,
            {
                "workspace_id": "id",
                "entity_type": "str",
                "entity_id": "id",
                "action": "str",
                "user_id": "id",
                "page_size": "int",
                "page_number": "int",
            },
        )
        payload = self._send(
            "GET",
            f"/audit_logs/{organization_id}/{start}/{end}",
            credentials,
            params=query,
        )
        return {"audit_logs": payload or []}

    def _list_organization_groups(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        query = _query(params, {"name": "str", "workspace_id": "id"})
        if "workspace_id" in query:
            query["workspace"] = query.pop("workspace_id")
        payload = self._send(
            "GET", f"/organizations/{organization_id}/groups", credentials, params=query
        )
        return {"groups": payload or []}

    def _organization_group_body(self, params: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        if params.get("user_ids") is not None:
            body["users"] = _id_list(params, "user_ids")
        if params.get("workspace_ids") is not None:
            body["workspaces"] = _id_list(params, "workspace_ids")
        return body

    def _create_organization_group(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        payload = self._send(
            "POST",
            f"/organizations/{organization_id}/groups",
            credentials,
            json=self._organization_group_body(params),
        )
        return {"group": payload or {}}

    def _update_organization_group(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        group_id = _id(params, "group_id")
        payload = self._send(
            "PUT",
            f"/organizations/{organization_id}/groups/{group_id}",
            credentials,
            json=self._organization_group_body(params),
        )
        return {"group": payload or {}}

    def _bulk_update_organization_group(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        group_id = _id(params, "group_id")
        body = _patch_operations(params, GROUP_PATCH_PATHS, ("add", "remove"))
        if len(body) > _GROUP_PATCH_MAX:
            raise ExecutionError(
                BAD_REQUEST, f"at most {_GROUP_PATCH_MAX} operations per request"
            )
        for op in body:
            if "value" in op:
                op["value"] = [_to_id(v, "value") for v in _as_list(op["value"])]
                if len(op["value"]) > _GROUP_PATCH_MAX:
                    raise ExecutionError(
                        BAD_REQUEST, f"at most {_GROUP_PATCH_MAX} IDs per operation"
                    )
        payload = self._send(
            "PATCH",
            f"/organizations/{organization_id}/groups/{group_id}",
            credentials,
            json=body,
        )
        return _patch_result(payload)

    def _delete_organization_group(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        group_id = _id(params, "group_id")
        self._send(
            "DELETE", f"/organizations/{organization_id}/groups/{group_id}", credentials
        )
        return {"deleted": True, "group_id": group_id}

    def _create_organization_invitation(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        emails = _required(params, "emails")
        if not isinstance(emails, list) or not all(
            isinstance(e, str) and e for e in emails
        ):
            raise ExecutionError(BAD_REQUEST, "emails must be a list of addresses")
        body: dict[str, Any] = {"emails": emails}
        workspaces = []
        for ws in params.get("workspaces") or []:
            if not isinstance(ws, dict):
                raise ExecutionError(BAD_REQUEST, "each workspace must be an object")
            entry: dict[str, Any] = {"workspace_id": _id(ws, "workspace_id")}
            if ws.get("admin") is not None:
                entry["admin"] = bool(ws["admin"])
            if ws.get("role_id") is not None:
                entry["role_id"] = _id(ws, "role_id")
            workspaces.append(entry)
        if not workspaces and not params.get("group_ids"):
            raise ExecutionError(
                BAD_REQUEST, "create_organization_invitation needs workspaces or groups"
            )
        if workspaces:
            body["workspaces"] = workspaces
        if params.get("group_ids"):
            body["groups"] = _id_list(params, "group_ids")
        if params.get("skip_email") is not None:
            body["skip_email"] = bool(params["skip_email"])
        payload = self._send(
            "POST",
            f"/organizations/{organization_id}/invitations",
            credentials,
            json=body,
        )
        return {"result": payload or {}}

    def _resend_organization_invitation(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        invitation_id = _id(params, "invitation_id")
        self._send(
            "PUT",
            f"/organizations/{organization_id}/invitations/{invitation_id}/resend",
            credentials,
        )
        return {"resent": True, "invitation_id": invitation_id}

    def _list_organization_users_detailed(
        self, params: dict, credentials: dict
    ) -> dict:
        organization_id = _id(params, "organization_id")
        query = _query(
            params,
            {
                "filter": "str",
                "only_admins": "bool",
                "group_ids": "ids",
                "workspace_ids": "ids",
                "page": "int",
                "per_page": "int",
                "sort_dir": "str",
            },
        )
        if params.get("active_status"):
            query["active_status"] = ",".join(str(s) for s in params["active_status"])
        if "group_ids" in query:
            query["groups"] = query.pop("group_ids")
        if "workspace_ids" in query:
            query["workspaces"] = query.pop("workspace_ids")
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/users/detailed",
            credentials,
            params=query,
        )
        return {"users": payload or []}

    def _update_organization_user(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        organization_user_id = _id(params, "organization_user_id")
        body = _pick(
            params, ("email", "name", "inactive", "organization_admin", "role_id")
        )
        if params.get("group_ids") is not None:
            body["groups"] = _id_list(params, "group_ids")
        if params.get("workspaces") is not None:
            body["workspaces"] = [
                _org_user_workspace(ws) for ws in _as_list(params["workspaces"])
            ]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_organization_user requires at least one field"
            )
        self._send(
            "PUT",
            f"/organizations/{organization_id}/users/{organization_user_id}",
            credentials,
            json=body,
        )
        return {"updated": True, "organization_user_id": organization_user_id}

    def _remove_organization_users(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        ids = _nonempty_ids(params, "organization_user_ids")
        self._send(
            "PATCH",
            f"/organizations/{organization_id}/users",
            credentials,
            json={"delete": ids},
        )
        return {"removed": ids}

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        organization_id = _id(params, "organization_id")
        _required(params, "name")
        body = _workspace_body(params)
        payload = self._send(
            "POST",
            f"/organizations/{organization_id}/workspaces",
            credentials,
            json=body,
        )
        return {"workspace": scrub.drop(payload or {}, _WORKSPACE_SECRET_FIELDS)}

    def _get_organization_workspace_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        organization_id = _id(params, "organization_id")
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/workspaces/statistics",
            credentials,
        )
        return {"statistics": payload or {}}

    def _list_organization_workspace_groups(
        self, params: dict, credentials: dict
    ) -> dict:
        organization_id = _id(params, "organization_id")
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/workspaces/{workspace_id}/groups",
            credentials,
        )
        return {"groups": payload or []}

    def _list_organization_workspace_users(
        self, params: dict, credentials: dict
    ) -> dict:
        organization_id = _id(params, "organization_id")
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {
                "name": "str",
                "search": "str",
                "custom_rates": "bool",
                "active": "bool",
                "page": "int",
                "per_page": "int",
            },
        )
        payload = self._send(
            "GET",
            f"/organizations/{organization_id}/workspaces/{workspace_id}/workspace_users",
            credentials,
            params=query,
        )
        return {"workspace_users": payload or []}

    def _remove_organization_workspace_users(
        self, params: dict, credentials: dict
    ) -> dict:
        organization_id = _id(params, "organization_id")
        workspace_id = _id(params, "workspace_id")
        ids = _nonempty_ids(params, "workspace_user_ids")
        self._send(
            "PATCH",
            f"/organizations/{organization_id}/workspaces/{workspace_id}/workspace_users",
            credentials,
            json={"delete": ids},
        )
        return {"removed": ids}

    # -- Workspace settings -----------------------------------------------------

    def _update_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _workspace_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workspace requires at least one field"
            )
        payload = self._send(
            "PUT", f"/workspaces/{workspace_id}", credentials, json=body
        )
        return {"workspace": scrub.drop(payload or {}, _WORKSPACE_SECRET_FIELDS)}

    def _get_workspace_preferences(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/preferences", credentials
        )
        return {"preferences": payload or {}}

    def _update_workspace_preferences(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _WORKSPACE_PREFERENCE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workspace_preferences requires at least one field"
            )
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/preferences", credentials, json=body
        )
        return {"preferences": payload or {}}

    def _get_workspace_statistics(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/statistics", credentials
        )
        return {"statistics": payload or {}}

    def _list_workspace_currencies(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/currencies", credentials
        )
        return {"currencies": payload or []}

    def _get_time_entry_constraints(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/time_entry_constraints", credentials
        )
        return {"constraints": payload or {}}

    def _update_time_entry_constraints(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _CONSTRAINT_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_time_entry_constraints requires at least one field"
            )
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/time_entry_constraints",
            credentials,
            json=body,
        )
        return {"constraints": payload or body}

    def _list_expenses(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send("GET", f"/workspaces/{workspace_id}/expenses", credentials)
        return {"expenses": payload or []}

    # -- Dashboard --------------------------------------------------------------

    def _dashboard(self, params: dict, credentials: dict, kind: str) -> list:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/dashboard/{kind}",
            credentials,
            params=_since_query(params),
        )
        return payload or []

    def _get_dashboard_all_activity(self, params: dict, credentials: dict) -> dict:
        return {"activity": self._dashboard(params, credentials, "all_activity")}

    def _get_dashboard_most_active(self, params: dict, credentials: dict) -> dict:
        return {"users": self._dashboard(params, credentials, "most_active")}

    def _get_dashboard_top_activity(self, params: dict, credentials: dict) -> dict:
        return {"activity": self._dashboard(params, credentials, "top_activity")}

    # -- Workspace users and groups ---------------------------------------------

    def _list_workspace_users_by_ids(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/users/data",
            credentials,
            json=_nonempty_ids(params, "user_ids"),
        )
        return {"users": payload or []}

    def _list_workspace_memberships(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = {"includeIndirect": _bool_str(params.get("include_indirect", False))}
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/workspace_users",
            credentials,
            params=query,
        )
        return {"workspace_users": payload or []}

    def _update_workspace_membership(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        workspace_user_id = _id(params, "workspace_user_id")
        body = _pick(params, _WORKSPACE_USER_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workspace_membership requires at least one field"
            )
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/workspace_users/{workspace_user_id}",
            credentials,
            json=body,
        )
        return {"workspace_user": payload or {}, "workspace_user_id": workspace_user_id}

    def _remove_workspace_membership(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        workspace_user_id = _id(params, "workspace_user_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/workspace_users/{workspace_user_id}",
            credentials,
        )
        return {"deleted": True, "workspace_user_id": workspace_user_id}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        name = _required(params, "name")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/groups",
            credentials,
            json={"name": name},
        )
        return {"group": payload or {}}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        group_id = _id(params, "group_id")
        name = _required(params, "name")
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/groups/{group_id}",
            credentials,
            json={"name": name},
        )
        return {"group": payload or {}}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        group_id = _id(params, "group_id")
        self._send(
            "DELETE", f"/workspaces/{workspace_id}/groups/{group_id}", credentials
        )
        return {"deleted": True, "group_id": group_id}

    # -- Projects (extended) ----------------------------------------------------

    def _project_ids_post(self, params: dict, credentials: dict, suffix: str) -> Any:
        workspace_id = _id(params, "workspace_id")
        return self._send(
            "POST",
            f"/workspaces/{workspace_id}/projects/{suffix}",
            credentials,
            json={"project_ids": _nonempty_ids(params, "project_ids")},
        )

    def _get_projects_billable_amounts(self, params: dict, credentials: dict) -> dict:
        payload = self._project_ids_post(params, credentials, "billable-amounts")
        return {"projects": payload or []}

    def _get_projects_task_count(self, params: dict, credentials: dict) -> dict:
        payload = self._project_ids_post(params, credentials, "task_count")
        return {"counts": payload or []}

    def _get_projects_user_count(self, params: dict, credentials: dict) -> dict:
        payload = self._project_ids_post(params, credentials, "user_count")
        return {"counts": payload or []}

    def _list_project_templates(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/projects/templates", credentials
        )
        return {"templates": payload or []}

    def _bulk_update_projects(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        ids = _nonempty_ids(params, "project_ids", limit=100)
        body = _patch_operations(params, PROJECT_PATCH_PATHS)
        payload = self._send(
            "PATCH",
            f"/workspaces/{workspace_id}/projects/{','.join(str(i) for i in ids)}",
            credentials,
            json=body,
        )
        return _patch_result(payload)

    def _list_project_periods(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/periods",
            credentials,
            params=_query(params, {"start_date": "str", "end_date": "str"}),
        )
        return {"periods": payload or []}

    def _get_project_statistics(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/statistics",
            credentials,
        )
        return {"statistics": payload or {}}

    def _bulk_update_tasks(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_id = _id(params, "project_id")
        ids = _nonempty_ids(params, "task_ids", limit=100)
        body = _patch_operations(params, TASK_PATCH_PATHS)
        payload = self._send(
            "PATCH",
            f"/workspaces/{workspace_id}/projects/{project_id}/tasks/"
            f"{','.join(str(i) for i in ids)}",
            credentials,
            json=body,
        )
        return _patch_result(payload)

    def _list_project_users_paginated(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params, {"show_inactive": "bool", "users_per_project": "int", "page": "int"}
        )
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/project_users/paginated",
            credentials,
            json=_nonempty_ids(params, "project_ids"),
            params=query,
        )
        return {"project_users": payload or []}

    def _list_project_groups(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        ids = _nonempty_ids(params, "project_ids")
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/project_groups",
            credentials,
            params={"project_ids": ",".join(str(i) for i in ids)},
        )
        return {"project_groups": payload or []}

    def _add_project_group(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = {
            "project_id": _id(params, "project_id"),
            "group_id": _id(params, "group_id"),
        }
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/project_groups", credentials, json=body
        )
        return {"project_group": payload or body}

    def _remove_project_group(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        project_group_id = _id(params, "project_group_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/project_groups/{project_group_id}",
            credentials,
        )
        return {"deleted": True, "project_group_id": project_group_id}

    # -- Clients and tasks (bulk) -----------------------------------------------

    def _clients_bulk(self, params: dict, credentials: dict, action: str) -> Any:
        workspace_id = _id(params, "workspace_id")
        return self._send(
            "POST",
            f"/workspaces/{workspace_id}/clients/{action}",
            credentials,
            json=_nonempty_ids(params, "client_ids"),
        )

    def _list_clients_by_ids(self, params: dict, credentials: dict) -> dict:
        return {"clients": self._clients_bulk(params, credentials, "data") or []}

    def _bulk_archive_clients(self, params: dict, credentials: dict) -> dict:
        return {"archived": self._clients_bulk(params, credentials, "archive") or []}

    def _bulk_delete_clients(self, params: dict, credentials: dict) -> dict:
        self._clients_bulk(params, credentials, "delete")
        return {"deleted": True, "client_ids": _id_list(params, "client_ids")}

    def _list_basic_tasks(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {
                "page": "int",
                "per_page": "int",
                "sort_order": "str",
                "sort_field": "str",
                "active": "str",
                "search": "str",
                "project_id": "id",
                "project_ids": "ids",
                "task_ids": "ids",
                "client_ids": "ids",
                "only_me": "bool",
                "project_status": "str",
            },
        )
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/tasks/basic", credentials, params=query
        )
        payload = payload or {}
        return {
            "tasks": payload.get("data") or [],
            "page": payload.get("page"),
            "per_page": payload.get("per_page"),
            "total_count": payload.get("total_count"),
        }

    def _list_tasks_by_ids(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body: dict[str, Any] = {}
        if params.get("project_ids"):
            body["project_ids"] = _id_list(params, "project_ids")
        if params.get("task_ids"):
            body["task_ids"] = _id_list(params, "task_ids")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "list_tasks_by_ids needs project_ids or task_ids"
            )
        query = {
            "search": str(params.get("search") or ""),
            "page": str(int(params.get("page") or 1)),
            "per_page": str(_clamp(params.get("per_page") or 50, 1, 200)),
        }
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/tasks/data",
            credentials,
            json=body,
            params=query,
        )
        return {"tasks": _data_list(payload)}

    # -- Rates ------------------------------------------------------------------

    def _create_rate(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        level = _enum(params, "level", _RATE_CREATE_LEVELS)
        body: dict[str, Any] = {
            "level": level,
            "level_id": _id(params, "level_id"),
            "amount": _required(params, "amount"),
            "type": _enum(params, "type", ("billable_rates", "labor_rates")),
        }
        if params.get("mode"):
            body["mode"] = _enum(params, "mode", _RATE_MODES)
        if params.get("start"):
            body["start"] = params["start"]
        if "mode" not in body and "start" not in body:
            raise ExecutionError(BAD_REQUEST, "create_rate requires mode or start")
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/rates", credentials, json=body
        )
        return {"rate": payload or body}

    def _list_rates(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        level = _enum(params, "level", _RATE_LIST_LEVELS)
        level_id = _id(params, "level_id")
        query = None
        if params.get("type"):
            query = {"type": _enum(params, "type", ("billable_rates", "labor_costs"))}
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/rates/{level}/{level_id}",
            credentials,
            params=query,
        )
        return {"rates": payload or []}

    # -- Alerts -----------------------------------------------------------------

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send("GET", f"/workspaces/{workspace_id}/alerts", credentials)
        return {"alerts": payload or []}

    def _alert_body(self, params: dict) -> dict:
        body: dict[str, Any] = {
            "project_id": _id(params, "project_id"),
            "source_kind": str(_required(params, "source_kind")),
            "threshold_type": str(_required(params, "threshold_type")),
            "thresholds": _nonempty_ids(params, "thresholds"),
        }
        if params.get("receiver_roles") is not None:
            body["receiver_roles"] = [str(r) for r in params["receiver_roles"]]
        if params.get("receiver_user_ids") is not None:
            body["receiver_users"] = _id_list(params, "receiver_user_ids")
        return body

    def _create_alert(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/alerts",
            credentials,
            json=self._alert_body(params),
        )
        return {"alert": payload or {}}

    def _update_alert(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        alert_id = _id(params, "alert_id")
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/alerts/{alert_id}",
            credentials,
            json=self._alert_body(params),
        )
        return {"alert": payload or {}}

    def _delete_alert(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        alert_id = _id(params, "alert_id")
        self._send(
            "DELETE", f"/workspaces/{workspace_id}/alerts/{alert_id}", credentials
        )
        return {"deleted": True, "alert_id": alert_id}

    def _list_alert_deliveries(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        alert_id = _id(params, "alert_id")
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/alerts/{alert_id}/deliveries",
            credentials,
            params=_query(params, {"after_id": "int"}),
        )
        deliveries = payload or []
        return {
            "deliveries": deliveries,
            "next_after_id": deliveries[-1].get("id") if deliveries else None,
        }

    # -- Goals ------------------------------------------------------------------

    def _list_goals(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {"team_goals": "bool", "active": "bool", "page": "int", "per_page": "int"},
        )
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/goals", credentials, params=query
        )
        return {"goals": payload or []}

    def _goal_path(self, params: dict) -> str:
        workspace_id = _id(params, "workspace_id")
        goal_id = _id(params, "goal_id")
        return f"/workspaces/{workspace_id}/goals/{goal_id}"

    def _get_goal(self, params: dict, credentials: dict) -> dict:
        return {"goal": self._send("GET", self._goal_path(params), credentials) or {}}

    def _create_goal(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        _required(params, "name")
        _required(params, "target_seconds")
        body = _pick(params, _GOAL_CREATE_FIELDS)
        for key in ("project_ids", "task_ids", "tag_ids"):
            if key in body:
                body[key] = _id_list(params, key)
        if "user_id" in body:
            body["user_id"] = _id(params, "user_id")
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/goals", credentials, json=body
        )
        return {"goal": payload or {}}

    def _update_goal(self, params: dict, credentials: dict) -> dict:
        path = self._goal_path(params)
        body = _pick(params, _GOAL_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_goal requires at least one field")
        return {"goal": self._send("PUT", path, credentials, json=body) or {}}

    def _delete_goal(self, params: dict, credentials: dict) -> dict:
        self._send("DELETE", self._goal_path(params), credentials)
        return {"deleted": True, "goal_id": int(params["goal_id"])}

    # -- Track reminders --------------------------------------------------------

    def _list_track_reminders(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/track_reminders", credentials
        )
        return {"reminders": payload or []}

    def _reminder_body(self, params: dict) -> dict:
        body: dict[str, Any] = {
            "frequency": _enum(params, "frequency", (1, 7)),
            "threshold": _required(params, "threshold"),
        }
        if params.get("user_ids"):
            body["user_ids"] = _id_list(params, "user_ids")
        if params.get("group_ids"):
            body["group_ids"] = _id_list(params, "group_ids")
        if "user_ids" not in body and "group_ids" not in body:
            raise ExecutionError(
                BAD_REQUEST, "track reminders need user_ids or group_ids"
            )
        for key in ("email_reminder_enabled", "slack_reminder_enabled"):
            if params.get(key) is not None:
                body[key] = bool(params[key])
        return body

    def _create_track_reminder(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/track_reminders",
            credentials,
            json=self._reminder_body(params),
        )
        return {"reminder": payload or {}}

    def _update_track_reminder(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        reminder_id = _id(params, "reminder_id")
        payload = self._send(
            "PUT",
            f"/workspaces/{workspace_id}/track_reminders/{reminder_id}",
            credentials,
            json=self._reminder_body(params),
        )
        return {"reminder": payload or {}}

    def _delete_track_reminder(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        reminder_id = _id(params, "reminder_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/track_reminders/{reminder_id}",
            credentials,
        )
        return {"deleted": True, "reminder_id": reminder_id}

    # -- Time entry invitations -------------------------------------------------

    def _list_time_entry_invitations(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/time_entry_invitations", credentials
        )
        return {"invitations": payload or []}

    def _respond_time_entry_invitation(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        invitation_id = _id(params, "time_entry_invitation_id")
        action = _enum(params, "action", ("accept", "reject"))
        self._send(
            "POST",
            f"/workspaces/{workspace_id}/time_entry_invitations/{invitation_id}/{action}",
            credentials,
        )
        return {"time_entry_invitation_id": invitation_id, "action": action}

    # -- Timesheets -------------------------------------------------------------

    def _list_timesheet_setups(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {
                "member_ids": "ids",
                "approver_ids": "ids",
                "sort_field": "str",
                "sort_order": "str",
            },
        )
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/timesheet_setups",
            credentials,
            params=query,
        )
        return {"setups": _data_list(payload)}

    def _timesheet_setup_body(self, params: dict, fields: tuple) -> dict:
        body = _pick(params, fields)
        for key in ("member_ids", "approver_ids"):
            if key in body:
                body[key] = _id_list(params, key)
        if "approver_id" in body:
            body["approver_id"] = _id(params, "approver_id")
        return body

    def _create_timesheet_setup(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        _nonempty_ids(params, "member_ids")
        _required(params, "periodicity")
        _required(params, "start_date")
        body = self._timesheet_setup_body(params, _TIMESHEET_SETUP_CREATE_FIELDS)
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/timesheet_setups",
            credentials,
            json=body,
        )
        return {"setups": payload or []}

    def _update_timesheet_setup(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        setup_id = _id(params, "setup_id")
        body = self._timesheet_setup_body(params, _TIMESHEET_SETUP_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_timesheet_setup requires at least one field"
            )
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/timesheet_setups/{setup_id}",
            credentials,
            json=body,
        )
        return {"setup": payload or {}}

    def _delete_timesheet_setup(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        setup_id = _id(params, "setup_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/timesheet_setups/{setup_id}",
            credentials,
        )
        return {"deleted": True, "setup_id": setup_id}

    def _list_timesheets(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {
                "member_ids": "ids",
                "approver_ids": "ids",
                "timesheet_setup_ids": "ids",
                "before": "str",
                "after": "str",
                "page": "int",
                "per_page": "int",
                "sort_field": "str",
                "sort_order": "str",
            },
        )
        if params.get("statuses"):
            query["statuses"] = ",".join(str(s) for s in params["statuses"])
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/timesheets", credentials, params=query
        )
        if isinstance(payload, dict):
            return {
                "timesheets": payload.get("data") or [],
                "page": payload.get("page"),
                "per_page": payload.get("per_page"),
                "total_count": payload.get("total_count"),
            }
        return {"timesheets": payload or []}

    def _timesheet_path(self, params: dict) -> str:
        workspace_id = _id(params, "workspace_id")
        setup_id = _id(params, "setup_id")
        start_date = _date(params, "start_date")
        return f"/workspaces/{workspace_id}/timesheets/{setup_id}/{start_date}"

    def _update_timesheet(self, params: dict, credentials: dict) -> dict:
        path = self._timesheet_path(params)
        body = _pick(params, ("status", "rejection_comment", "force_approved"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_timesheet requires at least one field"
            )
        return {"timesheet": self._send("PUT", path, credentials, json=body) or {}}

    def _bulk_update_timesheets(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = []
        for ts in _timesheet_refs(params):
            entry = {
                "timesheet_setup_id": ts["timesheet_setup_id"],
                "start_date": ts["start_date"],
            }
            entry.update(_pick(ts, ("status", "rejection_comment", "force_approved")))
            body.append(entry)
        payload = self._send(
            "PUT", f"/workspaces/{workspace_id}/timesheets", credentials, json=body
        )
        return {"timesheets": payload or []}

    def _get_timesheet_hours(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = [
            {
                "timesheet_setup_id": ts["timesheet_setup_id"],
                "start_date": ts["start_date"],
            }
            for ts in _timesheet_refs(params)
        ]
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/timesheets/hours",
            credentials,
            json=body,
        )
        return {"hours": payload or []}

    def _get_timesheet_history(self, params: dict, credentials: dict) -> dict:
        path = f"{self._timesheet_path(params)}/history"
        return {"history": self._send("GET", path, credentials) or []}

    def _list_timesheet_time_entries(self, params: dict, credentials: dict) -> dict:
        path = f"{self._timesheet_path(params)}/time_entries"
        return {"time_entries": self._send("GET", path, credentials) or []}

    # -- Saved and scheduled reports --------------------------------------------

    def _list_saved_reports(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        query = _query(
            params,
            {
                "name": "str",
                "public": "bool",
                "fixed_dates": "bool",
                "scheduled": "bool",
                "page": "int",
                "per_page": "int",
                "sort_field": "str",
                "sort_direction": "str",
            },
        )
        payload = self._send(
            "GET",
            f"/workspaces/{workspace_id}/reports/shared",
            credentials,
            params=query,
        )
        return {"reports": payload or []}

    def _saved_report_path(self, params: dict) -> str:
        workspace_id = _id(params, "workspace_id")
        report_id = _id(params, "report_id")
        return f"/workspaces/{workspace_id}/reports/shared/{report_id}"

    def _get_saved_report(self, params: dict, credentials: dict) -> dict:
        payload = self._send("GET", self._saved_report_path(params), credentials)
        return {"report": payload or {}}

    def _create_saved_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        _required(params, "name")
        _saved_report_params(params)
        body = _pick(params, _SAVED_REPORT_FIELDS)
        payload = self._send(
            "POST", f"/workspaces/{workspace_id}/reports/shared", credentials, json=body
        )
        return {"report": payload or {}}

    def _update_saved_report(self, params: dict, credentials: dict) -> dict:
        path = self._saved_report_path(params)
        if params.get("params") is not None:
            _saved_report_params(params)
        body = _pick(params, _SAVED_REPORT_FIELDS + ("regenerate_token",))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_saved_report requires at least one field"
            )
        body["id"] = int(params["report_id"])
        return {"report": self._send("PUT", path, credentials, json=body) or {}}

    def _bulk_update_saved_reports(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        reports = _required(params, "reports")
        if not isinstance(reports, list) or not reports:
            raise ExecutionError(BAD_REQUEST, "reports must be a non-empty list")
        body = []
        for report in reports:
            if not isinstance(report, dict):
                raise ExecutionError(BAD_REQUEST, "each report must be an object")
            entry = _pick(report, _SAVED_REPORT_FIELDS + ("regenerate_token",))
            entry["id"] = _id(report, "id")
            body.append(entry)
        payload = self._send(
            "PUT", f"/workspaces/{workspace_id}/reports/shared", credentials, json=body
        )
        return {"reports": payload if isinstance(payload, list) else [payload or {}]}

    def _delete_saved_report(self, params: dict, credentials: dict) -> dict:
        self._send("DELETE", self._saved_report_path(params), credentials)
        return {"deleted": True, "report_id": int(params["report_id"])}

    def _bulk_delete_saved_reports(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        ids = _nonempty_ids(params, "report_ids")
        payload = self._send(
            "PATCH",
            f"/workspaces/{workspace_id}/reports/shared/bulk_delete",
            credentials,
            json={"ids": ids},
        )
        return {"deleted": payload or [], "report_ids": ids}

    def _list_scheduled_reports(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        payload = self._send(
            "GET", f"/workspaces/{workspace_id}/scheduled_reports", credentials
        )
        return {"scheduled_reports": payload or []}

    def _create_scheduled_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body: dict[str, Any] = {
            "bookmark_id": _id(params, "report_id"),
            "frequency": int(_required(params, "frequency")),
        }
        if params.get("user_ids"):
            body["user_ids"] = _id_list(params, "user_ids")
        if params.get("group_ids"):
            body["group_ids"] = _id_list(params, "group_ids")
        payload = self._send(
            "POST",
            f"/workspaces/{workspace_id}/scheduled_reports",
            credentials,
            json=body,
        )
        return {"scheduled_report": payload or {}}

    def _delete_scheduled_report(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        report_id = _id(params, "scheduled_report_id")
        self._send(
            "DELETE",
            f"/workspaces/{workspace_id}/scheduled_reports/{report_id}",
            credentials,
        )
        return {"deleted": True, "scheduled_report_id": report_id}

    # -- Reports (v3, extended) -------------------------------------------------

    def _reports_json(self, params: dict, credentials: dict, suffix: str, fields):
        workspace_id = _id(params, "workspace_id")
        resp = self._report_post(
            f"/workspace/{workspace_id}/{suffix}", _pick(params, fields), credentials
        )
        return _json_or_none(resp)

    def _get_comparative_report(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "comparative", _COMPARATIVE_FIELDS
        )
        return {"report": payload or {}}

    def _get_client_trends(self, params: dict, credentials: dict) -> dict:
        return self._trends(params, credentials, "clients", "client_ids")

    def _get_project_trends(self, params: dict, credentials: dict) -> dict:
        return self._trends(params, credentials, "projects", "project_ids")

    def _get_user_trends(self, params: dict, credentials: dict) -> dict:
        return self._trends(params, credentials, "users", "user_ids")

    def _trends(self, params: dict, credentials: dict, kind: str, ids_key: str):
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _TRENDS_FIELDS)
        if params.get(ids_key):
            body["ids"] = _id_list(params, ids_key)
        resp = self._report_post(
            f"/workspace/{workspace_id}/data_trends/{kind}", body, credentials
        )
        return {"trends": _json_or_none(resp) or {}}

    def _get_project_trends_insights(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = _pick(params, _INSIGHTS_TRENDS_FIELDS)
        payload = self._send(
            "POST",
            f"{INSIGHTS_BASE}/workspace/{workspace_id}/data_trends/projects",
            credentials,
            json=body,
        )
        return {"trends": payload or []}

    def _get_profitability_report(self, params: dict, credentials: dict) -> dict:
        _required(params, "currency")
        payload = self._reports_json(
            params, credentials, "profitability/projects", _PROFITABILITY_FIELDS
        )
        return {"report": payload or {}}

    def _get_projects_summary_report(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "projects/summary", ("start_date", "end_date")
        )
        return {"rows": payload or []}

    def _get_shared_report(self, params: dict, credentials: dict) -> dict:
        token = _code(params, "report_token")
        payload = self._send(
            "POST",
            f"{REPORTS_BASE}/shared/{token}",
            credentials,
            json=_pick(params, _SHARED_REPORT_FIELDS),
        )
        return {"report": payload or {}}

    def _list_report_clients(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "filters/clients", _CLIENT_FILTER_FIELDS
        )
        return {"clients": payload or []}

    def _search_report_clients(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "search/clients", _CLIENT_FILTER_FIELDS
        )
        return {"clients": payload or []}

    def _list_report_projects(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "filters/projects", _PROJECT_FILTER_FIELDS
        )
        return {"projects": payload or []}

    def _search_report_projects(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "search/projects", _PROJECT_FILTER_FIELDS
        )
        return {"projects": payload or []}

    def _list_report_users(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "filters/users", _USER_FILTER_FIELDS
        )
        return {"users": payload or []}

    def _search_report_users(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "search/users", _USER_FILTER_FIELDS
        )
        return {"users": payload or []}

    def _list_report_tasks(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "filters/tasks", _TASK_FILTER_FIELDS
        )
        return {"tasks": payload or []}

    def _search_report_tasks(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params, credentials, "search/tasks", _TASK_FILTER_FIELDS
        )
        return {"tasks": payload or []}

    def _list_report_project_groups(self, params: dict, credentials: dict) -> dict:
        if not params.get("project_ids") and not params.get("group_ids"):
            raise ExecutionError(BAD_REQUEST, "project_ids or group_ids is required")
        payload = self._reports_json(
            params,
            credentials,
            "filters/project_groups",
            ("project_ids", "group_ids", "start_id"),
        )
        return {"project_groups": payload or []}

    def _list_report_project_users(self, params: dict, credentials: dict) -> dict:
        payload = self._reports_json(
            params,
            credentials,
            "filters/project_users",
            ("project_ids", "client_ids", "start_id"),
        )
        return {"project_users": payload or []}

    def _get_report_project_statuses(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body: dict[str, Any] = {"ids": _nonempty_ids(params, "project_ids")}
        if params.get("active") is not None:
            body["active"] = bool(params["active"])
        resp = self._report_post(
            f"/workspace/{workspace_id}/filters/projects/status", body, credentials
        )
        return {"statuses": _json_or_none(resp) or []}

    def _get_report_task_statuses(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        body = {"ids": _nonempty_ids(params, "task_ids")}
        resp = self._report_post(
            f"/workspace/{workspace_id}/filters/tasks/status", body, credentials
        )
        return {"statuses": _json_or_none(resp) or []}

    # -- Webhooks (extended) ----------------------------------------------------

    def _validate_webhook_subscription(self, params: dict, credentials: dict) -> dict:
        workspace_id = _id(params, "workspace_id")
        subscription_id = _id(params, "subscription_id")
        code = _code(params, "validation_code")
        payload = self._send(
            "GET",
            f"{WEBHOOKS_BASE}/validate/{workspace_id}/{subscription_id}/{code}",
            credentials,
        )
        return {"validated": True, "result": payload or {}}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _to_id(value: Any, name: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    if (
        isinstance(value, str)
        and value.isascii()
        and value.isdigit()
        and int(value) > 0
    ):
        return int(value)
    raise ExecutionError(BAD_REQUEST, f"{name} must be a positive integer")


def _id(params: dict, name: str) -> int:
    return _to_id(_required(params, name), name)


def _id_list(params: dict, name: str) -> list[int]:
    values = params.get(name) or []
    if not isinstance(values, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a list of integers")
    return [_to_id(v, name) for v in values]


def _pick(params: dict, keys) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _bool_str(value: Any) -> str:
    return "true" if value else "false"


def _since_query(params: dict):
    if params.get("since") is None:
        return None
    return {"since": str(int(params["since"]))}


def _json_or_none(resp) -> Any:
    return resp.json() if (resp.text or "").strip() else None


def _int_header(resp, name: str):
    value = (resp.headers or {}).get(name)
    try:
        return int(value) if value not in (None, "") else None
    except ValueError:
        return None


def _event_filters(params: dict) -> list[dict]:
    filters = _required(params, "event_filters")
    if not isinstance(filters, list) or not filters:
        raise ExecutionError(BAD_REQUEST, "event_filters must be a non-empty list")
    out = []
    for f in filters:
        if not isinstance(f, dict) or not f.get("entity") or not f.get("action"):
            raise ExecutionError(
                BAD_REQUEST, "each event filter needs an entity and an action"
            )
        out.append({"entity": str(f["entity"]), "action": str(f["action"])})
    return out


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _code(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not _CODE_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be letters, digits, - or _")
    return value


def _date(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not _DATE_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a YYYY-MM-DD date")
    return value


def _datetime(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not _DATETIME_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an RFC 3339 date-time")
    return value


def _enum(params: dict, name: str, allowed) -> Any:
    value = _required(params, name)
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be one of: {', '.join(str(a) for a in allowed)}"
        )
    return value


def _as_list(value: Any) -> list:
    if not isinstance(value, list):
        raise ExecutionError(BAD_REQUEST, "expected a list")
    return value


def _nonempty_ids(params: dict, name: str, limit: int | None = None) -> list[int]:
    _required(params, name)
    ids = _id_list(params, name)
    if not ids:
        raise ExecutionError(BAD_REQUEST, f"{name} must not be empty")
    if limit is not None and len(ids) > limit:
        raise ExecutionError(BAD_REQUEST, f"{name} accepts at most {limit} IDs")
    return ids


def _query(params: dict, spec: dict) -> dict:
    query: dict[str, str] = {}
    for name, kind in spec.items():
        value = params.get(name)
        if value is None or value == "" or value == []:
            continue
        if kind == "bool":
            query[name] = _bool_str(value)
        elif kind == "int":
            query[name] = str(int(value))
        elif kind == "id":
            query[name] = str(_to_id(value, name))
        elif kind == "ids":
            query[name] = ",".join(str(i) for i in _id_list(params, name))
        else:
            query[name] = str(value)
    return query


def _meta_query(params: dict):
    return {"meta": "true"} if params.get("meta") else None


def _data_list(payload: Any) -> list:
    if isinstance(payload, dict):
        return payload.get("data") or []
    return payload or []


def _patch_operations(
    params: dict, allowed_paths: set, allowed_ops=("add", "remove", "replace")
) -> list[dict]:
    operations = _required(params, "operations")
    if not isinstance(operations, list) or not operations:
        raise ExecutionError(BAD_REQUEST, "operations must be a non-empty list")
    body = []
    for op in operations:
        if not isinstance(op, dict):
            raise ExecutionError(BAD_REQUEST, "each operation must be an object")
        if op.get("op") not in allowed_ops:
            raise ExecutionError(BAD_REQUEST, f"unsupported op: {op.get('op')}")
        if op.get("path") not in allowed_paths:
            raise ExecutionError(
                BAD_REQUEST, f"unsupported patch path: {op.get('path')}"
            )
        entry = {"op": op["op"], "path": op["path"]}
        if "value" in op:
            entry["value"] = op["value"]
        body.append(entry)
    return body


def _patch_result(payload: Any) -> dict:
    payload = payload or {}
    return {
        "success": payload.get("success") or [],
        "failure": payload.get("failure") or [],
    }


def _workspace_body(params: dict) -> dict:
    body = _pick(params, _WORKSPACE_FIELDS)
    if params.get("admin_user_ids") is not None:
        body["admins"] = _id_list(params, "admin_user_ids")
    return body


def _org_user_workspace(ws: Any) -> dict:
    if not isinstance(ws, dict):
        raise ExecutionError(BAD_REQUEST, "each workspace must be an object")
    entry: dict[str, Any] = {"workspace_id": _id(ws, "workspace_id")}
    entry.update(
        _pick(
            ws,
            (
                "active",
                "inactive",
                "rate",
                "cost",
                "working_hours",
                "view_edit_billable_rates",
                "view_edit_labor_costs",
            ),
        )
    )
    if ws.get("role_id") is not None:
        entry["role_id"] = _id(ws, "role_id")
    return entry


def _timesheet_refs(params: dict) -> list[dict]:
    items = _required(params, "timesheets")
    if not isinstance(items, list) or not items:
        raise ExecutionError(BAD_REQUEST, "timesheets must be a non-empty list")
    refs = []
    for item in items:
        if not isinstance(item, dict):
            raise ExecutionError(BAD_REQUEST, "each timesheet must be an object")
        ref = dict(item)
        ref["timesheet_setup_id"] = _id(item, "timesheet_setup_id")
        ref["start_date"] = _date(item, "start_date")
        refs.append(ref)
    return refs


def _saved_report_params(params: dict) -> dict:
    value = _required(params, "params")
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, "params must be an object of report filters")
    return value
