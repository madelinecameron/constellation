"""Asana connector adapter — pure business logic, no gRPC/proto.

Asana REST API v1.0. Auth: OAuth2 bearer or Personal Access Token (also bearer).
Pagination: ``offset`` token returned in ``next_page.offset``; ``limit`` up to 100.

Docs: https://developers.asana.com/reference/rest-api-reference
"""

import base64
import binascii
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

API_BASE = "https://app.asana.com/api/1.0"

# Canonical priority labels used across every task connector. The native scale
# differs per provider; we surface this label alongside the raw value so agents
# don't have to know the provider's quirky integer convention.
_PRIORITY_LABELS = {1: "urgent", 2: "high", 3: "normal", 4: "low"}


def _label_priority(native_value) -> Optional[str]:
    """Map Asana's 1=urgent → 4=low priority scale to a canonical label.

    Asana exposes priority through a numeric custom field; the integers 1-4
    line up with `urgent`, `high`, `normal`, `low`. Anything outside that range
    (or a missing value) returns ``None`` so the caller can decide whether to
    omit the field.
    """
    try:
        return _PRIORITY_LABELS.get(int(native_value))
    except (TypeError, ValueError):
        return None


def _annotate_priority(task: dict) -> dict:
    """Attach ``priority_label`` to a task dict when a priority custom field is
    present. Asana stores priority on a custom_field whose ``name`` is
    ``Priority`` (the standard Asana template); the value lives on
    ``number_value`` or ``enum_value.name``. We probe both shapes."""
    if not isinstance(task, dict):
        return task
    for field in task.get("custom_fields") or []:
        if not isinstance(field, dict):
            continue
        if (field.get("name") or "").strip().lower() != "priority":
            continue
        # Numeric custom field (1-4).
        label = _label_priority(field.get("number_value"))
        if label:
            task["priority_label"] = label
            return task
        # Enum custom field — match the canonical label directly.
        enum_value = field.get("enum_value") or {}
        enum_name = (enum_value.get("name") or "").strip().lower()
        if enum_name in {"urgent", "high", "normal", "low", "none"}:
            task["priority_label"] = enum_name
            return task
    return task


class AsanaAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "asana.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "asana.get_me": self._get_me,
            "asana.list_workspaces": self._list_workspaces,
            "asana.list_users": self._list_users,
            "asana.list_teams": self._list_teams,
            "asana.list_projects": self._list_projects,
            "asana.get_project": self._get_project,
            "asana.create_project": self._create_project,
            "asana.update_project": self._update_project,
            "asana.delete_project": self._delete_project,
            "asana.duplicate_project": self._duplicate_project,
            "asana.list_sections": self._list_sections,
            "asana.create_section": self._create_section,
            "asana.update_section": self._update_section,
            "asana.delete_section": self._delete_section,
            "asana.move_task_to_section": self._move_task_to_section,
            "asana.list_tasks": self._list_tasks,
            "asana.search_tasks": self._search_tasks,
            "asana.get_task": self._get_task,
            "asana.list_subtasks": self._list_subtasks,
            "asana.create_task": self._create_task,
            "asana.update_task": self._update_task,
            "asana.delete_task": self._delete_task,
            "asana.complete_task": self._complete_task,
            "asana.add_followers": self._add_followers,
            "asana.remove_followers": self._remove_followers,
            "asana.add_dependencies": self._add_dependencies,
            "asana.set_parent": self._set_parent,
            "asana.add_project": self._add_project,
            "asana.remove_project": self._remove_project,
            "asana.add_tag_to_task": self._add_tag_to_task,
            "asana.remove_tag_from_task": self._remove_tag_from_task,
            "asana.list_stories": self._list_stories,
            "asana.add_comment": self._add_comment,
            "asana.delete_story": self._delete_story,
            "asana.list_tags": self._list_tags,
            "asana.create_tag": self._create_tag,
            "asana.list_custom_fields": self._list_custom_fields,
            "asana.list_attachments": self._list_attachments,
            "asana.create_attachment": self._create_attachment,
            "asana.delete_attachment": self._delete_attachment,
            "asana.list_webhooks": self._list_webhooks,
            "asana.create_webhook": self._create_webhook,
            "asana.delete_webhook": self._delete_webhook,
            "asana.list_dependencies": self._list_dependencies,
            "asana.list_dependents": self._list_dependents,
            "asana.remove_dependencies": self._remove_dependencies,
            "asana.add_dependents": self._add_dependents,
            "asana.remove_dependents": self._remove_dependents,
            "asana.duplicate_task": self._duplicate_task,
            "asana.create_subtask": self._create_subtask,
            "asana.get_task_by_custom_id": self._get_task_by_custom_id,
            "asana.list_task_projects": self._list_task_projects,
            "asana.list_task_tags": self._list_task_tags,
            "asana.get_user_task_list": self._get_user_task_list,
            "asana.get_story": self._get_story,
            "asana.update_story": self._update_story,
            "asana.get_tag": self._get_tag,
            "asana.update_tag": self._update_tag,
            "asana.delete_tag": self._delete_tag,
            "asana.get_attachment": self._get_attachment,
            "asana.get_section": self._get_section,
            "asana.insert_section": self._insert_section,
            "asana.get_job": self._get_job,
            "asana.get_webhook": self._get_webhook,
            "asana.update_webhook": self._update_webhook,
            "asana.get_events": self._get_events,
            "asana.get_workspace_events": self._get_workspace_events,
            "asana.get_project_task_counts": self._get_project_task_counts,
            "asana.add_project_members": self._add_project_members,
            "asana.remove_project_members": self._remove_project_members,
            "asana.add_project_followers": self._add_project_followers,
            "asana.remove_project_followers": self._remove_project_followers,
            "asana.add_custom_field_to_project": self._add_custom_field_to_project,
            "asana.remove_custom_field_from_project": self._remove_custom_field_from_project,
            "asana.list_project_memberships": self._list_project_memberships,
            "asana.get_project_membership": self._get_project_membership,
            "asana.save_project_as_template": self._save_project_as_template,
            "asana.list_project_templates": self._list_project_templates,
            "asana.get_project_template": self._get_project_template,
            "asana.delete_project_template": self._delete_project_template,
            "asana.instantiate_project_template": self._instantiate_project_template,
            "asana.get_project_brief": self._get_project_brief,
            "asana.create_project_brief": self._create_project_brief,
            "asana.update_project_brief": self._update_project_brief,
            "asana.delete_project_brief": self._delete_project_brief,
            "asana.list_status_updates": self._list_status_updates,
            "asana.get_status_update": self._get_status_update,
            "asana.create_status_update": self._create_status_update,
            "asana.delete_status_update": self._delete_status_update,
            "asana.list_task_templates": self._list_task_templates,
            "asana.get_task_template": self._get_task_template,
            "asana.delete_task_template": self._delete_task_template,
            "asana.instantiate_task_template": self._instantiate_task_template,
            "asana.get_user": self._get_user,
            "asana.update_user": self._update_user,
            "asana.list_user_favorites": self._list_user_favorites,
            "asana.get_workspace": self._get_workspace,
            "asana.update_workspace": self._update_workspace,
            "asana.add_user_to_workspace": self._add_user_to_workspace,
            "asana.remove_user_from_workspace": self._remove_user_from_workspace,
            "asana.typeahead": self._typeahead,
            "asana.get_team": self._get_team,
            "asana.list_user_teams": self._list_user_teams,
            "asana.create_team": self._create_team,
            "asana.update_team": self._update_team,
            "asana.add_user_to_team": self._add_user_to_team,
            "asana.remove_user_from_team": self._remove_user_from_team,
            "asana.list_team_memberships": self._list_team_memberships,
            "asana.get_team_membership": self._get_team_membership,
            "asana.list_workspace_memberships": self._list_workspace_memberships,
            "asana.get_workspace_membership": self._get_workspace_membership,
            "asana.get_custom_field": self._get_custom_field,
            "asana.create_custom_field": self._create_custom_field,
            "asana.update_custom_field": self._update_custom_field,
            "asana.delete_custom_field": self._delete_custom_field,
            "asana.create_enum_option": self._create_enum_option,
            "asana.insert_enum_option": self._insert_enum_option,
            "asana.update_enum_option": self._update_enum_option,
            "asana.list_team_custom_field_settings": self._list_team_custom_field_settings,
            "asana.list_project_custom_field_settings": (
                self._list_project_custom_field_settings
            ),
            "asana.list_portfolios": self._list_portfolios,
            "asana.get_portfolio": self._get_portfolio,
            "asana.create_portfolio": self._create_portfolio,
            "asana.update_portfolio": self._update_portfolio,
            "asana.delete_portfolio": self._delete_portfolio,
            "asana.duplicate_portfolio": self._duplicate_portfolio,
            "asana.list_portfolio_items": self._list_portfolio_items,
            "asana.add_portfolio_item": self._add_portfolio_item,
            "asana.remove_portfolio_item": self._remove_portfolio_item,
            "asana.add_portfolio_members": self._add_portfolio_members,
            "asana.remove_portfolio_members": self._remove_portfolio_members,
            "asana.add_custom_field_to_portfolio": self._add_custom_field_to_portfolio,
            "asana.remove_custom_field_from_portfolio": self._remove_custom_field_from_portfolio,
            "asana.list_portfolio_memberships": self._list_portfolio_memberships,
            "asana.get_portfolio_membership": self._get_portfolio_membership,
            "asana.list_goals": self._list_goals,
            "asana.get_goal": self._get_goal,
            "asana.create_goal": self._create_goal,
            "asana.update_goal": self._update_goal,
            "asana.delete_goal": self._delete_goal,
            "asana.list_parent_goals": self._list_parent_goals,
            "asana.set_goal_metric": self._set_goal_metric,
            "asana.update_goal_metric_value": self._update_goal_metric_value,
            "asana.add_goal_followers": self._add_goal_followers,
            "asana.remove_goal_followers": self._remove_goal_followers,
            "asana.add_custom_field_to_goal": self._add_custom_field_to_goal,
            "asana.remove_custom_field_from_goal": self._remove_custom_field_from_goal,
            "asana.list_goal_custom_field_settings": self._list_goal_custom_field_settings,
            "asana.list_goal_relationships": self._list_goal_relationships,
            "asana.get_goal_relationship": self._get_goal_relationship,
            "asana.update_goal_relationship": self._update_goal_relationship,
            "asana.add_goal_supporting_relationship": self._add_goal_supporting_relationship,
            "asana.remove_goal_supporting_relationship": self._remove_goal_supporting_relationship,
            "asana.list_goal_stories": self._list_goal_stories,
            "asana.add_goal_comment": self._add_goal_comment,
            "asana.list_time_periods": self._list_time_periods,
            "asana.get_time_period": self._get_time_period,
            "asana.list_portfolio_custom_field_settings": self._list_portfolio_custom_field_settings,
            "asana.list_time_tracking_entries": self._list_time_tracking_entries,
            "asana.get_time_tracking_entry": self._get_time_tracking_entry,
            "asana.create_time_tracking_entry": self._create_time_tracking_entry,
            "asana.update_time_tracking_entry": self._update_time_tracking_entry,
            "asana.delete_time_tracking_entry": self._delete_time_tracking_entry,
            "asana.list_time_tracking_categories": self._list_time_tracking_categories,
            "asana.get_time_tracking_category": self._get_time_tracking_category,
            "asana.create_time_tracking_category": self._create_time_tracking_category,
            "asana.update_time_tracking_category": self._update_time_tracking_category,
            "asana.delete_time_tracking_category": self._delete_time_tracking_category,
            "asana.list_time_tracking_category_entries": self._list_time_tracking_category_entries,
            "asana.list_timesheet_approval_statuses": self._list_timesheet_approval_statuses,
            "asana.get_timesheet_approval_status": self._get_timesheet_approval_status,
            "asana.create_timesheet_approval_status": self._create_timesheet_approval_status,
            "asana.update_timesheet_approval_status": self._update_timesheet_approval_status,
            "asana.list_memberships": self._list_memberships,
            "asana.get_membership": self._get_membership,
            "asana.create_membership": self._create_membership,
            "asana.update_membership": self._update_membership,
            "asana.delete_membership": self._delete_membership,
            "asana.list_access_requests": self._list_access_requests,
            "asana.create_access_request": self._create_access_request,
            "asana.approve_access_request": self._approve_access_request,
            "asana.reject_access_request": self._reject_access_request,
            "asana.list_reactions": self._list_reactions,
            "asana.list_notifications": self._list_notifications,
            "asana.mark_notifications_read": self._mark_notifications_read,
            "asana.mark_notifications_unread": self._mark_notifications_unread,
            "asana.list_ooo_entries": self._list_ooo_entries,
            "asana.get_ooo_entry": self._get_ooo_entry,
            "asana.create_ooo_entry": self._create_ooo_entry,
            "asana.update_ooo_entry": self._update_ooo_entry,
            "asana.delete_ooo_entry": self._delete_ooo_entry,
            "asana.list_custom_types": self._list_custom_types,
            "asana.get_custom_type": self._get_custom_type,
            "asana.list_agents": self._list_agents,
            "asana.get_agent": self._get_agent,
            "asana.list_project_portfolio_settings": self._list_project_portfolio_settings,
            "asana.get_project_portfolio_setting": self._get_project_portfolio_setting,
            "asana.update_project_portfolio_setting": self._update_project_portfolio_setting,
            "asana.rollup_task_dates": self._rollup_task_dates,
            "asana.rollup_project_dates": self._rollup_project_dates,
            "asana.trigger_rule": self._trigger_rule,
            "asana.create_graph_export": self._create_graph_export,
            "asana.create_resource_export": self._create_resource_export,
            "asana.search_projects": self._search_projects,
            "asana.list_tables": self._list_tables,
            "asana.get_table": self._get_table,
            "asana.create_table": self._create_table,
            "asana.update_table": self._update_table,
            "asana.delete_table": self._delete_table,
            "asana.add_custom_field_to_table": self._add_custom_field_to_table,
            "asana.remove_custom_field_from_table": self._remove_custom_field_from_table,
            "asana.list_table_custom_field_settings": self._list_table_custom_field_settings,
            "asana.list_records": self._list_records,
            "asana.search_records": self._search_records,
            "asana.get_record": self._get_record,
            "asana.create_record": self._create_record,
            "asana.update_record": self._update_record,
            "asana.delete_record": self._delete_record,
            "asana.list_record_stories": self._list_record_stories,
            "asana.add_record_comment": self._add_record_comment,
            "asana.list_roles": self._list_roles,
            "asana.get_role": self._get_role,
            "asana.create_role": self._create_role,
            "asana.update_role": self._update_role,
            "asana.delete_role": self._delete_role,
            "asana.list_allocations": self._list_allocations,
            "asana.get_allocation": self._get_allocation,
            "asana.create_allocation": self._create_allocation,
            "asana.update_allocation": self._update_allocation,
            "asana.delete_allocation": self._delete_allocation,
            "asana.list_budgets": self._list_budgets,
            "asana.get_budget": self._get_budget,
            "asana.create_budget": self._create_budget,
            "asana.update_budget": self._update_budget,
            "asana.delete_budget": self._delete_budget,
            "asana.list_rates": self._list_rates,
            "asana.get_rate": self._get_rate,
            "asana.create_rate": self._create_rate,
            "asana.update_rate": self._update_rate,
            "asana.delete_rate": self._delete_rate,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return self._http_factory(), {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    def _paged_query(self, params: dict, default_limit: int = 50) -> dict:
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", default_limit), 1, 100)),
        }
        offset = params.get("offset")
        if offset:
            query["offset"] = str(offset)
        opt_fields = params.get("opt_fields")
        if opt_fields:
            query["opt_fields"] = (
                ",".join(opt_fields)
                if isinstance(opt_fields, list)
                else str(opt_fields)
            )
        return query

    @staticmethod
    def _next_offset(payload: dict) -> Optional[str]:
        np = payload.get("next_page")
        if isinstance(np, dict):
            return np.get("offset")
        return None

    def _get_data(self, credentials: dict, path: str, query: dict) -> Any:
        http, headers = self._http(credentials)
        payload = http.get_json(path, params=query or None, headers=headers)
        return (payload or {}).get("data", {})

    def _get_page(
        self, credentials: dict, path: str, params: dict, extra: Optional[dict] = None
    ) -> tuple[list, Optional[str]]:
        http, headers = self._http(credentials)
        query = self._paged_query(params)
        query.update(extra or {})
        payload = http.get_json(path, params=query, headers=headers) or {}
        return payload.get("data", []), self._next_offset(payload)

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        data: Optional[dict] = None,
        query: Optional[dict] = None,
    ) -> Any:
        http, headers = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": headers}
        if data is not None:
            kwargs["json"] = {"data": data}
        if query:
            kwargs["params"] = query
        resp = http.request(method, path, **kwargs)
        body = resp.json() if resp.content else {}
        return body.get("data", {}) if isinstance(body, dict) else {}

    # -- Workspaces -----------------------------------------------------------

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query = self._paged_query(params)
        payload = http.get_json("/workspaces", params=query, headers=headers)
        return {
            "workspaces": payload.get("data", []),
            "next_offset": self._next_offset(payload),
        }

    # -- Projects -------------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        workspace_gid = _required(params, "workspace_gid")
        http, headers = self._http(credentials)
        query = self._paged_query(params)
        query["workspace"] = str(workspace_gid)
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        if params.get("team_gid"):
            query["team"] = str(params["team_gid"])
        payload = http.get_json("/projects", params=query, headers=headers)
        return {
            "projects": payload.get("data", []),
            "next_offset": self._next_offset(payload),
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_gid = _gid(params, "project_gid")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("opt_fields"):
            query["opt_fields"] = _csv(params["opt_fields"])
        payload = http.get_json(
            f"/projects/{project_gid}", params=query or None, headers=headers
        )
        return {"project": payload.get("data", {})}

    # -- Tasks ----------------------------------------------------------------

    def _list_tasks(self, params: dict, credentials: dict) -> dict:
        extra = _query(params, "completed_since")
        if params.get("section_gid"):
            path = f"/sections/{_gid(params, 'section_gid')}/tasks"
        elif params.get("tag_gid"):
            path = f"/tags/{_gid(params, 'tag_gid')}/tasks"
            extra = {}
        elif params.get("user_task_list_gid"):
            path = f"/user_task_lists/{_gid(params, 'user_task_list_gid')}/tasks"
        elif params.get("project_gid"):
            path = f"/projects/{_gid(params, 'project_gid')}/tasks"
        elif params.get("assignee_gid") and params.get("workspace_gid"):
            path = "/tasks"
            extra.update(
                _query(
                    params,
                    ("assignee_gid", "assignee"),
                    ("workspace_gid", "workspace"),
                    "modified_since",
                    "custom_type",
                )
            )
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "missing required parameter: project_gid (or section_gid, tag_gid, "
                "user_task_list_gid, or assignee_gid with workspace_gid)",
            )
        tasks, next_offset = self._get_page(credentials, path, params, extra)
        return {
            "tasks": [_annotate_priority(t) for t in tasks],
            "next_offset": next_offset,
        }

    def _get_task(self, params: dict, credentials: dict) -> dict:
        task_gid = _gid(params, "task_gid")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("opt_fields"):
            query["opt_fields"] = _csv(params["opt_fields"])
        payload = http.get_json(
            f"/tasks/{task_gid}", params=query or None, headers=headers
        )
        return {"task": _annotate_priority(payload.get("data", {}))}

    def _create_task(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, headers = self._http(credentials)

        data: dict[str, Any] = {"name": name}

        projects: list[str] = []
        if params.get("project_gid"):
            projects.append(str(params["project_gid"]))
        if params.get("project_gids"):
            projects.extend(str(p) for p in params["project_gids"])
        if projects:
            data["projects"] = projects
        elif params.get("workspace_gid"):
            data["workspace"] = str(params["workspace_gid"])
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "create_task requires either project_gid(s) or workspace_gid",
            )

        for src, dst in (
            ("notes", "notes"),
            ("html_notes", "html_notes"),
            ("due_on", "due_on"),
            ("due_at", "due_at"),
            ("start_on", "start_on"),
            ("start_at", "start_at"),
            ("assignee_gid", "assignee"),
            ("parent_gid", "parent"),
            ("resource_subtype", "resource_subtype"),
            ("approval_status", "approval_status"),
            ("assignee_section_gid", "assignee_section"),
        ):
            if params.get(src) is not None:
                data[dst] = params[src]

        if params.get("followers"):
            data["followers"] = [str(f) for f in params["followers"]]
        if params.get("tags"):
            data["tags"] = [str(t) for t in params["tags"]]
        if params.get("custom_fields"):
            data["custom_fields"] = params["custom_fields"]

        payload = http.post_json("/tasks", json={"data": data}, headers=headers)
        return {"task": _annotate_priority(payload.get("data", {}) if payload else {})}

    def _update_task(self, params: dict, credentials: dict) -> dict:
        task_gid = _gid(params, "task_gid")
        http, headers = self._http(credentials)

        data: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("notes", "notes"),
            ("html_notes", "html_notes"),
            ("due_on", "due_on"),
            ("due_at", "due_at"),
            ("start_on", "start_on"),
            ("start_at", "start_at"),
            ("assignee_gid", "assignee"),
            ("completed", "completed"),
            ("resource_subtype", "resource_subtype"),
            ("approval_status", "approval_status"),
            ("assignee_section_gid", "assignee_section"),
        ):
            if params.get(src) is not None:
                data[dst] = params[src]
        if params.get("custom_fields"):
            data["custom_fields"] = params["custom_fields"]

        if not data:
            raise ExecutionError(BAD_REQUEST, "update_task requires at least one field")

        resp = http.request(
            "PUT", f"/tasks/{task_gid}", json={"data": data}, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"task": _annotate_priority(payload.get("data", {}))}

    def _complete_task(self, params: dict, credentials: dict) -> dict:
        task_gid = _gid(params, "task_gid")
        completed = params.get("completed", True)
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/tasks/{task_gid}",
            json={"data": {"completed": bool(completed)}},
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"task": _annotate_priority(payload.get("data", {}))}

    # -- Sections -------------------------------------------------------------

    def _list_sections(self, params: dict, credentials: dict) -> dict:
        project_gid = _gid(params, "project_gid")
        http, headers = self._http(credentials)
        query = self._paged_query(params)
        payload = http.get_json(
            f"/projects/{project_gid}/sections", params=query, headers=headers
        )
        return {
            "sections": payload.get("data", []),
            "next_offset": self._next_offset(payload),
        }

    # -- Stories (comments) ---------------------------------------------------

    def _add_comment(self, params: dict, credentials: dict) -> dict:
        task_gid = _gid(params, "task_gid")
        text = params.get("text")
        html_text = params.get("html_text")
        if not text and not html_text:
            raise ExecutionError(BAD_REQUEST, "add_comment requires text or html_text")
        http, headers = self._http(credentials)
        data: dict[str, Any] = {}
        if html_text:
            data["html_text"] = html_text
        else:
            data["text"] = text
        payload = http.post_json(
            f"/tasks/{task_gid}/stories",
            json={"data": data},
            headers=headers,
        )
        return {"story": payload.get("data", {}) if payload else {}}


_PROJECT_EXTRA_FIELDS = (
    ("html_notes", "html_notes"),
    ("owner_gid", "owner"),
    ("start_on", "start_on"),
    ("due_on", "due_on"),
    ("privacy_setting", "privacy_setting"),
    ("default_view", "default_view"),
    ("icon", "icon"),
    ("custom_fields", "custom_fields"),
)


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _csv(value) -> str:
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)


def _opt_query(params: dict) -> dict:
    query: dict = {}
    if params.get("opt_fields"):
        query["opt_fields"] = _csv(params["opt_fields"])
    return query


def _gid(params: dict, name: str) -> str:
    """Required path segment, percent-encoded so it can't escape its slot."""
    value = str(_required(params, name)).strip()
    if value in (".", "..") or not value:
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return quote(value, safe="")


def _pick(params: dict, *fields) -> dict:
    """Copy present params into a request body. A field is ``name`` or a
    ``(param_name, api_name)`` pair."""
    data: dict = {}
    for field in fields:
        src, dst = field if isinstance(field, tuple) else (field, field)
        if params.get(src) is not None:
            data[dst] = params[src]
    return data


def _qbool(value) -> str:
    return "true" if value else "false"


def _query(params: dict, *fields) -> dict:
    """Like ``_pick`` but stringifies values for the query string."""
    query: dict = {}
    for src, dst in (f if isinstance(f, tuple) else (f, f) for f in fields):
        value = params.get(src)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            query[dst] = _qbool(value)
        elif isinstance(value, list):
            query[dst] = _csv(value)
        else:
            query[dst] = str(value)
    return query


def _require_any(data: dict, capability: str) -> dict:
    if not data:
        raise ExecutionError(BAD_REQUEST, f"{capability} requires at least one field")
    return data


# ---- Extra handlers wired into AsanaAdapter via monkeypatch at class definition


def _get_me(self, params: dict, credentials: dict) -> dict:
    http, headers = self._http(credentials)
    payload = http.get_json("/users/me", headers=headers)
    return {"user": payload.get("data", {})}


def _list_users(self, params: dict, credentials: dict) -> dict:
    http, headers = self._http(credentials)
    query: dict = _opt_query(params)
    if params.get("team_gid"):
        path = f"/teams/{_gid(params, 'team_gid')}/users"
    elif params.get("workspace_gid"):
        path = f"/workspaces/{_gid(params, 'workspace_gid')}/users"
    else:
        path = "/users"
    payload = http.get_json(path, params=query or None, headers=headers)
    return {"users": payload.get("data", [])}


def _list_teams(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    http, headers = self._http(credentials)
    query = _opt_query(params)
    payload = http.get_json(
        f"/workspaces/{workspace_gid}/teams",
        params=query or None,
        headers=headers,
    )
    return {"teams": payload.get("data", [])}


def _create_project(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _required(params, "workspace_gid")
    name = _required(params, "name")
    http, headers = self._http(credentials)
    data: dict = {"workspace": str(workspace_gid), "name": name}
    if params.get("team_gid"):
        data["team"] = str(params["team_gid"])
    for f in ("notes", "color", "public"):
        if params.get(f) is not None:
            data[f] = params[f]
    data.update(_pick(params, *_PROJECT_EXTRA_FIELDS))
    payload = http.post_json("/projects", json={"data": data}, headers=headers)
    return {"project": payload.get("data", {})}


def _update_project(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    http, headers = self._http(credentials)
    data: dict = {}
    for src, dst in (
        ("name", "name"),
        ("notes", "notes"),
        ("archived", "archived"),
        ("color", "color"),
        ("due_date", "due_date"),
        *_PROJECT_EXTRA_FIELDS,
    ):
        if params.get(src) is not None:
            data[dst] = params[src]
    if not data:
        raise ExecutionError(BAD_REQUEST, "update_project requires at least one field")
    resp = http.request(
        "PUT", f"/projects/{project_gid}", json={"data": data}, headers=headers
    )
    body = resp.json() if resp.content else {}
    return {"project": body.get("data", {})}


def _delete_project(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/projects/{project_gid}", headers=headers)
    return {"deleted_project_gid": str(project_gid)}


def _duplicate_project(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    name = _required(params, "name")
    http, headers = self._http(credentials)
    data: dict = {"name": name}
    if params.get("include"):
        data["include"] = _csv(params["include"])
    if params.get("team_gid"):
        data["team"] = str(params["team_gid"])
    if params.get("schedule_dates"):
        data["schedule_dates"] = params["schedule_dates"]
    payload = http.post_json(
        f"/projects/{project_gid}/duplicate",
        json={"data": data},
        headers=headers,
    )
    return {"job": payload.get("data", {})}


def _create_section(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    name = _required(params, "name")
    http, headers = self._http(credentials)
    data: dict = {"name": name}
    for f in ("insert_before", "insert_after"):
        if params.get(f):
            data[f] = params[f]
    payload = http.post_json(
        f"/projects/{project_gid}/sections",
        json={"data": data},
        headers=headers,
    )
    return {"section": payload.get("data", {})}


def _update_section(self, params: dict, credentials: dict) -> dict:
    section_gid = _gid(params, "section_gid")
    http, headers = self._http(credentials)
    data: dict = {}
    if params.get("name"):
        data["name"] = params["name"]
    if not data:
        raise ExecutionError(BAD_REQUEST, "update_section requires at least one field")
    resp = http.request(
        "PUT", f"/sections/{section_gid}", json={"data": data}, headers=headers
    )
    body = resp.json() if resp.content else {}
    return {"section": body.get("data", {})}


def _delete_section(self, params: dict, credentials: dict) -> dict:
    section_gid = _gid(params, "section_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/sections/{section_gid}", headers=headers)
    return {"deleted_section_gid": str(section_gid)}


def _move_task_to_section(self, params: dict, credentials: dict) -> dict:
    section_gid = _gid(params, "section_gid")
    task_gid = _required(params, "task_gid")
    http, headers = self._http(credentials)
    data: dict = {"task": str(task_gid)}
    for f in ("insert_before", "insert_after"):
        if params.get(f):
            data[f] = params[f]
    http.post_json(
        f"/sections/{section_gid}/addTask",
        json={"data": data},
        headers=headers,
    )
    return {"moved_task_gid": str(task_gid), "section_gid": str(section_gid)}


def _search_tasks(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    http, headers = self._http(credentials)
    query: dict = {}
    for key in (
        "text",
        "assignee.any",
        "projects.any",
        "tags.any",
        "completed",
        "due_on",
        "modified_on",
    ):
        if params.get(key) is not None:
            query[key] = (
                "true"
                if isinstance(params[key], bool) and params[key]
                else ("false" if isinstance(params[key], bool) else str(params[key]))
            )
    if params.get("opt_fields"):
        query["opt_fields"] = _csv(params["opt_fields"])
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 100))
    payload = http.get_json(
        f"/workspaces/{workspace_gid}/tasks/search",
        params=query or None,
        headers=headers,
    )
    return {"tasks": [_annotate_priority(t) for t in payload.get("data", [])]}


def _list_subtasks(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    http, headers = self._http(credentials)
    query = self._paged_query(params)
    payload = http.get_json(
        f"/tasks/{task_gid}/subtasks", params=query, headers=headers
    )
    return {
        "subtasks": [_annotate_priority(t) for t in payload.get("data", [])],
        "next_offset": self._next_offset(payload),
    }


def _delete_task(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/tasks/{task_gid}", headers=headers)
    return {"deleted_task_gid": str(task_gid)}


def _add_followers(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    followers = _required(params, "followers")
    http, headers = self._http(credentials)
    payload = http.post_json(
        f"/tasks/{task_gid}/addFollowers",
        json={"data": {"followers": [str(f) for f in followers]}},
        headers=headers,
    )
    return {"task": payload.get("data", {})}


def _remove_followers(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    followers = _required(params, "followers")
    http, headers = self._http(credentials)
    payload = http.post_json(
        f"/tasks/{task_gid}/removeFollowers",
        json={"data": {"followers": [str(f) for f in followers]}},
        headers=headers,
    )
    return {"task": payload.get("data", {})}


def _add_dependencies(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    dependencies = _required(params, "dependencies")
    http, headers = self._http(credentials)
    http.post_json(
        f"/tasks/{task_gid}/addDependencies",
        json={"data": {"dependencies": [str(d) for d in dependencies]}},
        headers=headers,
    )
    return {"task_gid": str(task_gid), "dependencies": [str(d) for d in dependencies]}


def _set_parent(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    parent_gid = params.get("parent_gid")
    http, headers = self._http(credentials)
    payload = http.post_json(
        f"/tasks/{task_gid}/setParent",
        json={"data": {"parent": str(parent_gid) if parent_gid else None}},
        headers=headers,
    )
    return {"task": payload.get("data", {})}


def _add_project(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    project_gid = _required(params, "project_gid")
    http, headers = self._http(credentials)
    data: dict = {"project": str(project_gid)}
    for f in ("section_gid", "insert_before", "insert_after"):
        if params.get(f):
            key = "section" if f == "section_gid" else f
            data[key] = params[f]
    http.post_json(
        f"/tasks/{task_gid}/addProject",
        json={"data": data},
        headers=headers,
    )
    return {"task_gid": str(task_gid), "project_gid": str(project_gid)}


def _remove_project(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    project_gid = _required(params, "project_gid")
    http, headers = self._http(credentials)
    http.post_json(
        f"/tasks/{task_gid}/removeProject",
        json={"data": {"project": str(project_gid)}},
        headers=headers,
    )
    return {"task_gid": str(task_gid), "project_gid": str(project_gid)}


def _add_tag_to_task(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    tag_gid = _required(params, "tag_gid")
    http, headers = self._http(credentials)
    http.post_json(
        f"/tasks/{task_gid}/addTag",
        json={"data": {"tag": str(tag_gid)}},
        headers=headers,
    )
    return {"task_gid": str(task_gid), "tag_gid": str(tag_gid)}


def _remove_tag_from_task(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    tag_gid = _required(params, "tag_gid")
    http, headers = self._http(credentials)
    http.post_json(
        f"/tasks/{task_gid}/removeTag",
        json={"data": {"tag": str(tag_gid)}},
        headers=headers,
    )
    return {"task_gid": str(task_gid), "tag_gid": str(tag_gid)}


def _list_stories(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    http, headers = self._http(credentials)
    query = _opt_query(params)
    payload = http.get_json(
        f"/tasks/{task_gid}/stories", params=query or None, headers=headers
    )
    return {"stories": payload.get("data", [])}


def _delete_story(self, params: dict, credentials: dict) -> dict:
    story_gid = _gid(params, "story_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/stories/{story_gid}", headers=headers)
    return {"deleted_story_gid": str(story_gid)}


def _list_tags(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    http, headers = self._http(credentials)
    query = self._paged_query(params)
    payload = http.get_json(
        f"/workspaces/{workspace_gid}/tags", params=query, headers=headers
    )
    return {
        "tags": payload.get("data", []),
        "next_offset": self._next_offset(payload),
    }


def _create_tag(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _required(params, "workspace_gid")
    name = _required(params, "name")
    http, headers = self._http(credentials)
    data: dict = {"workspace": str(workspace_gid), "name": name}
    if params.get("color"):
        data["color"] = params["color"]
    payload = http.post_json("/tags", json={"data": data}, headers=headers)
    return {"tag": payload.get("data", {})}


def _list_custom_fields(self, params: dict, credentials: dict) -> dict:
    http, headers = self._http(credentials)
    if params.get("project_gid"):
        path = f"/projects/{_gid(params, 'project_gid')}/custom_field_settings"
    elif params.get("workspace_gid"):
        path = f"/workspaces/{_gid(params, 'workspace_gid')}/custom_fields"
    else:
        raise ExecutionError(
            BAD_REQUEST, "list_custom_fields requires workspace_gid or project_gid"
        )
    payload = http.get_json(path, headers=headers)
    return {"custom_fields": payload.get("data", [])}


def _list_project_custom_field_settings(self, params: dict, credentials: dict) -> dict:
    path = f"/projects/{_gid(params, 'project_gid')}/custom_field_settings"
    settings, next_offset = self._get_page(credentials, path, params)
    return {"custom_field_settings": settings, "next_offset": next_offset}


def _list_attachments(self, params: dict, credentials: dict) -> dict:
    parent = params.get("parent_gid") or _required(params, "task_gid")
    attachments, next_offset = self._get_page(
        credentials, "/attachments", params, {"parent": str(parent)}
    )
    return {"attachments": attachments, "next_offset": next_offset}


def _create_attachment(self, params: dict, credentials: dict) -> dict:
    task_gid = _required(params, "task_gid")
    http, headers = self._http(credentials)
    data: dict = {"parent": str(task_gid)}
    for f in ("name", "resource_subtype", "url"):
        if params.get(f):
            data[f] = params[f]
    if params.get("file") and params.get("url"):
        raise ExecutionError(
            BAD_REQUEST, "create_attachment takes file or url, not both"
        )
    if not params.get("file") and not params.get("url"):
        raise ExecutionError(BAD_REQUEST, "create_attachment requires file or url")
    # Asana only accepts multipart/form-data here; (None, value) parts are
    # plain form fields.
    parts: dict = {key: (None, str(value)) for key, value in data.items()}
    if params.get("file"):
        try:
            content = base64.b64decode(params["file"], validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ExecutionError(BAD_REQUEST, "file must be base64-encoded") from exc
        parts["file"] = (
            params.get("name") or "attachment",
            content,
            params.get("content_type") or "application/octet-stream",
        )
    payload = http.post_json("/attachments", files=parts, headers=headers)
    return {"attachment": (payload or {}).get("data", {})}


def _delete_attachment(self, params: dict, credentials: dict) -> dict:
    attachment_gid = _gid(params, "attachment_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/attachments/{attachment_gid}", headers=headers)
    return {"deleted_attachment_gid": str(attachment_gid)}


def _list_webhooks(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _required(params, "workspace_gid")
    http, headers = self._http(credentials)
    query = self._paged_query(params)
    query["workspace"] = str(workspace_gid)
    payload = http.get_json("/webhooks", params=query, headers=headers)
    return {
        "webhooks": payload.get("data", []),
        "next_offset": self._next_offset(payload),
    }


def _create_webhook(self, params: dict, credentials: dict) -> dict:
    resource = _required(params, "resource")
    target = _required(params, "target")
    http, headers = self._http(credentials)
    data: dict = {"resource": str(resource), "target": str(target)}
    if params.get("filters"):
        data["filters"] = params["filters"]
    payload = http.post_json("/webhooks", json={"data": data}, headers=headers)
    return {"webhook": payload.get("data", {})}


def _delete_webhook(self, params: dict, credentials: dict) -> dict:
    webhook_gid = _gid(params, "webhook_gid")
    http, headers = self._http(credentials)
    http.request("DELETE", f"/webhooks/{webhook_gid}", headers=headers)
    return {"deleted_webhook_gid": str(webhook_gid)}


# ---- Tasks: relations, duplication, lookups ---------------------------------


def _list_dependencies(self, params: dict, credentials: dict) -> dict:
    path = f"/tasks/{_gid(params, 'task_gid')}/dependencies"
    tasks, next_offset = self._get_page(credentials, path, params)
    return {"dependencies": tasks, "next_offset": next_offset}


def _list_dependents(self, params: dict, credentials: dict) -> dict:
    path = f"/tasks/{_gid(params, 'task_gid')}/dependents"
    tasks, next_offset = self._get_page(credentials, path, params)
    return {"dependents": tasks, "next_offset": next_offset}


def _remove_dependencies(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    dependencies = [str(d) for d in _required(params, "dependencies")]
    self._send(
        credentials,
        "POST",
        f"/tasks/{task_gid}/removeDependencies",
        {"dependencies": dependencies},
    )
    return {"task_gid": params["task_gid"], "removed_dependencies": dependencies}


def _add_dependents(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    dependents = [str(d) for d in _required(params, "dependents")]
    self._send(
        credentials,
        "POST",
        f"/tasks/{task_gid}/addDependents",
        {"dependents": dependents},
    )
    return {"task_gid": params["task_gid"], "dependents": dependents}


def _remove_dependents(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    dependents = [str(d) for d in _required(params, "dependents")]
    self._send(
        credentials,
        "POST",
        f"/tasks/{task_gid}/removeDependents",
        {"dependents": dependents},
    )
    return {"task_gid": params["task_gid"], "removed_dependents": dependents}


def _duplicate_task(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    data = {"name": _required(params, "name")}
    if params.get("include"):
        data["include"] = _csv(params["include"])
    job = self._send(credentials, "POST", f"/tasks/{task_gid}/duplicate", data)
    return {"job": job}


def _create_subtask(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    data = {"name": _required(params, "name")}
    data.update(
        _pick(
            params,
            "notes",
            "html_notes",
            "due_on",
            "due_at",
            "start_on",
            ("assignee_gid", "assignee"),
            "resource_subtype",
        )
    )
    if params.get("followers"):
        data["followers"] = [str(f) for f in params["followers"]]
    task = self._send(credentials, "POST", f"/tasks/{task_gid}/subtasks", data)
    return {"task": _annotate_priority(task)}


def _get_task_by_custom_id(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    custom_id = _gid(params, "custom_id")
    task = self._get_data(
        credentials,
        f"/workspaces/{workspace_gid}/tasks/custom_id/{custom_id}",
        _opt_query(params),
    )
    return {"task": _annotate_priority(task)}


def _list_task_projects(self, params: dict, credentials: dict) -> dict:
    path = f"/tasks/{_gid(params, 'task_gid')}/projects"
    extra = _query(params, "include_inherited_projects")
    projects, next_offset = self._get_page(credentials, path, params, extra)
    return {"projects": projects, "next_offset": next_offset}


def _list_task_tags(self, params: dict, credentials: dict) -> dict:
    path = f"/tasks/{_gid(params, 'task_gid')}/tags"
    tags, next_offset = self._get_page(credentials, path, params)
    return {"tags": tags, "next_offset": next_offset}


def _get_user_task_list(self, params: dict, credentials: dict) -> dict:
    if params.get("user_task_list_gid"):
        path = f"/user_task_lists/{_gid(params, 'user_task_list_gid')}"
        query = _opt_query(params)
    else:
        user_gid = _gid(params, "user_gid")
        path = f"/users/{user_gid}/user_task_list"
        query = _opt_query(params)
        query["workspace"] = str(_required(params, "workspace_gid"))
    return {"user_task_list": self._get_data(credentials, path, query)}


# ---- Stories, tags, attachments, sections ----------------------------------


def _get_story(self, params: dict, credentials: dict) -> dict:
    path = f"/stories/{_gid(params, 'story_gid')}"
    return {"story": self._get_data(credentials, path, _opt_query(params))}


def _update_story(self, params: dict, credentials: dict) -> dict:
    story_gid = _gid(params, "story_gid")
    data = _require_any(
        _pick(params, "text", "html_text", "is_pinned", "sticker_name"),
        "update_story",
    )
    story = self._send(credentials, "PUT", f"/stories/{story_gid}", data)
    return {"story": story}


def _get_tag(self, params: dict, credentials: dict) -> dict:
    path = f"/tags/{_gid(params, 'tag_gid')}"
    return {"tag": self._get_data(credentials, path, _opt_query(params))}


def _update_tag(self, params: dict, credentials: dict) -> dict:
    tag_gid = _gid(params, "tag_gid")
    data = _require_any(_pick(params, "name", "color", "notes"), "update_tag")
    return {"tag": self._send(credentials, "PUT", f"/tags/{tag_gid}", data)}


def _delete_tag(self, params: dict, credentials: dict) -> dict:
    tag_gid = _gid(params, "tag_gid")
    self._send(credentials, "DELETE", f"/tags/{tag_gid}")
    return {"deleted_tag_gid": str(params["tag_gid"])}


def _get_attachment(self, params: dict, credentials: dict) -> dict:
    path = f"/attachments/{_gid(params, 'attachment_gid')}"
    return {"attachment": self._get_data(credentials, path, _opt_query(params))}


def _get_section(self, params: dict, credentials: dict) -> dict:
    path = f"/sections/{_gid(params, 'section_gid')}"
    return {"section": self._get_data(credentials, path, _opt_query(params))}


def _insert_section(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    data = {"section": str(_required(params, "section_gid"))}
    data.update(
        _pick(
            params,
            ("before_section_gid", "before_section"),
            ("after_section_gid", "after_section"),
        )
    )
    if len(data) != 2:
        raise ExecutionError(
            BAD_REQUEST,
            "insert_section requires exactly one of before_section_gid or "
            "after_section_gid",
        )
    self._send(credentials, "POST", f"/projects/{project_gid}/sections/insert", data)
    return {"section_gid": data["section"], "project_gid": str(params["project_gid"])}


# ---- Jobs, webhooks, events ------------------------------------------------


def _get_job(self, params: dict, credentials: dict) -> dict:
    path = f"/jobs/{_gid(params, 'job_gid')}"
    return {"job": self._get_data(credentials, path, _opt_query(params))}


def _get_webhook(self, params: dict, credentials: dict) -> dict:
    path = f"/webhooks/{_gid(params, 'webhook_gid')}"
    return {"webhook": self._get_data(credentials, path, _opt_query(params))}


def _update_webhook(self, params: dict, credentials: dict) -> dict:
    webhook_gid = _gid(params, "webhook_gid")
    filters = _required(params, "filters")
    webhook = self._send(
        credentials, "PUT", f"/webhooks/{webhook_gid}", {"filters": filters}
    )
    return {"webhook": webhook}


def _get_events(self, params: dict, credentials: dict) -> dict:
    query = {"resource": str(_required(params, "resource_gid"))}
    query.update(_query(params, "sync"))
    query.update(_opt_query(params))
    return _poll_events(self, credentials, "/events", query)


def _get_workspace_events(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/events"
    return _poll_events(self, credentials, path, _query(params, "sync"))


def _poll_events(self, credentials: dict, path: str, query: dict) -> dict:
    http, headers = self._http(credentials)
    # Asana answers 412 with a fresh sync token on the first call and when the
    # previous token has expired; that is a normal outcome, not an error.
    resp = http.request(
        "GET", path, params=query or None, headers=headers, extra_ok_statuses=[412]
    )
    body = resp.json() if resp.content else {}
    expired = resp.status_code == 412
    return {
        "events": [] if expired else body.get("data", []),
        "sync": body.get("sync"),
        "has_more": bool(body.get("has_more")),
        "sync_reset": expired,
    }


# ---- Projects: membership, custom fields, templates, briefs, status ---------


def _get_project_task_counts(self, params: dict, credentials: dict) -> dict:
    path = f"/projects/{_gid(params, 'project_gid')}/task_counts"
    query = _opt_query(params) or {
        "opt_fields": "num_tasks,num_completed_tasks,num_incomplete_tasks,"
        "num_milestones,num_completed_milestones,num_incomplete_milestones"
    }
    return {"task_counts": self._get_data(credentials, path, query)}


def _project_user_action(
    self, params: dict, credentials: dict, action: str, field: str
):
    project_gid = _gid(params, "project_gid")
    users = _csv(_required(params, field))
    project = self._send(
        credentials, "POST", f"/projects/{project_gid}/{action}", {field: users}
    )
    return {"project": project}


def _add_project_members(self, params: dict, credentials: dict) -> dict:
    return _project_user_action(self, params, credentials, "addMembers", "members")


def _remove_project_members(self, params: dict, credentials: dict) -> dict:
    return _project_user_action(self, params, credentials, "removeMembers", "members")


def _add_project_followers(self, params: dict, credentials: dict) -> dict:
    return _project_user_action(self, params, credentials, "addFollowers", "followers")


def _remove_project_followers(self, params: dict, credentials: dict) -> dict:
    return _project_user_action(
        self, params, credentials, "removeFollowers", "followers"
    )


def _add_custom_field_to_project(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    data = {"custom_field": str(_required(params, "custom_field_gid"))}
    data.update(_pick(params, "is_important", "insert_before", "insert_after"))
    setting = self._send(
        credentials, "POST", f"/projects/{project_gid}/addCustomFieldSetting", data
    )
    return {"custom_field_setting": setting}


def _remove_custom_field_from_project(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    custom_field_gid = str(_required(params, "custom_field_gid"))
    self._send(
        credentials,
        "POST",
        f"/projects/{project_gid}/removeCustomFieldSetting",
        {"custom_field": custom_field_gid},
    )
    return {
        "project_gid": str(params["project_gid"]),
        "removed_custom_field_gid": custom_field_gid,
    }


def _list_project_memberships(self, params: dict, credentials: dict) -> dict:
    path = f"/projects/{_gid(params, 'project_gid')}/project_memberships"
    extra = _query(params, ("user_gid", "user"))
    memberships, next_offset = self._get_page(credentials, path, params, extra)
    return {"project_memberships": memberships, "next_offset": next_offset}


def _get_project_membership(self, params: dict, credentials: dict) -> dict:
    path = f"/project_memberships/{_gid(params, 'project_membership_gid')}"
    return {"project_membership": self._get_data(credentials, path, _opt_query(params))}


def _save_project_as_template(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    data = {"name": _required(params, "name"), "public": bool(params.get("public"))}
    data.update(_pick(params, ("team_gid", "team"), ("workspace_gid", "workspace")))
    if "team" not in data and "workspace" not in data:
        raise ExecutionError(
            BAD_REQUEST, "save_project_as_template requires team_gid or workspace_gid"
        )
    job = self._send(
        credentials, "POST", f"/projects/{project_gid}/saveAsTemplate", data
    )
    return {"job": job}


def _list_project_templates(self, params: dict, credentials: dict) -> dict:
    if params.get("team_gid"):
        path = f"/teams/{_gid(params, 'team_gid')}/project_templates"
        extra: dict = {}
    else:
        path = "/project_templates"
        extra = {"workspace": str(_required(params, "workspace_gid"))}
    templates, next_offset = self._get_page(credentials, path, params, extra)
    return {"project_templates": templates, "next_offset": next_offset}


def _get_project_template(self, params: dict, credentials: dict) -> dict:
    path = f"/project_templates/{_gid(params, 'project_template_gid')}"
    return {"project_template": self._get_data(credentials, path, _opt_query(params))}


def _delete_project_template(self, params: dict, credentials: dict) -> dict:
    template_gid = _gid(params, "project_template_gid")
    self._send(credentials, "DELETE", f"/project_templates/{template_gid}")
    return {"deleted_project_template_gid": str(params["project_template_gid"])}


def _instantiate_project_template(self, params: dict, credentials: dict) -> dict:
    template_gid = _gid(params, "project_template_gid")
    data = {"name": _required(params, "name")}
    data.update(
        _pick(
            params,
            ("team_gid", "team"),
            "privacy_setting",
            "is_strict",
            "requested_dates",
            "requested_roles",
        )
    )
    job = self._send(
        credentials,
        "POST",
        f"/project_templates/{template_gid}/instantiateProject",
        data,
    )
    return {"job": job}


def _get_project_brief(self, params: dict, credentials: dict) -> dict:
    path = f"/project_briefs/{_gid(params, 'project_brief_gid')}"
    return {"project_brief": self._get_data(credentials, path, _opt_query(params))}


def _create_project_brief(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    data = _require_any(
        _pick(params, "title", "text", "html_text"), "create_project_brief"
    )
    brief = self._send(
        credentials, "POST", f"/projects/{project_gid}/project_briefs", data
    )
    return {"project_brief": brief}


def _update_project_brief(self, params: dict, credentials: dict) -> dict:
    brief_gid = _gid(params, "project_brief_gid")
    data = _require_any(
        _pick(params, "title", "text", "html_text"), "update_project_brief"
    )
    brief = self._send(credentials, "PUT", f"/project_briefs/{brief_gid}", data)
    return {"project_brief": brief}


def _delete_project_brief(self, params: dict, credentials: dict) -> dict:
    brief_gid = _gid(params, "project_brief_gid")
    self._send(credentials, "DELETE", f"/project_briefs/{brief_gid}")
    return {"deleted_project_brief_gid": str(params["project_brief_gid"])}


def _list_status_updates(self, params: dict, credentials: dict) -> dict:
    extra = _query(params, ("parent_gid", "parent"), "created_since")
    if "parent" not in extra:
        raise ExecutionError(BAD_REQUEST, "missing required parameter: parent_gid")
    updates, next_offset = self._get_page(credentials, "/status_updates", params, extra)
    return {"status_updates": updates, "next_offset": next_offset}


def _get_status_update(self, params: dict, credentials: dict) -> dict:
    path = f"/status_updates/{_gid(params, 'status_update_gid')}"
    return {"status_update": self._get_data(credentials, path, _opt_query(params))}


def _create_status_update(self, params: dict, credentials: dict) -> dict:
    data = {
        "parent": str(_required(params, "parent_gid")),
        "status_type": _required(params, "status_type"),
        "text": _required(params, "text"),
    }
    data.update(_pick(params, "title", "html_text"))
    update = self._send(credentials, "POST", "/status_updates", data)
    return {"status_update": update}


def _delete_status_update(self, params: dict, credentials: dict) -> dict:
    update_gid = _gid(params, "status_update_gid")
    self._send(credentials, "DELETE", f"/status_updates/{update_gid}")
    return {"deleted_status_update_gid": str(params["status_update_gid"])}


def _list_task_templates(self, params: dict, credentials: dict) -> dict:
    extra = {"project": str(_required(params, "project_gid"))}
    templates, next_offset = self._get_page(
        credentials, "/task_templates", params, extra
    )
    return {"task_templates": templates, "next_offset": next_offset}


def _get_task_template(self, params: dict, credentials: dict) -> dict:
    path = f"/task_templates/{_gid(params, 'task_template_gid')}"
    return {"task_template": self._get_data(credentials, path, _opt_query(params))}


def _delete_task_template(self, params: dict, credentials: dict) -> dict:
    template_gid = _gid(params, "task_template_gid")
    self._send(credentials, "DELETE", f"/task_templates/{template_gid}")
    return {"deleted_task_template_gid": str(params["task_template_gid"])}


def _instantiate_task_template(self, params: dict, credentials: dict) -> dict:
    template_gid = _gid(params, "task_template_gid")
    data = _pick(params, "name")
    job = self._send(
        credentials,
        "POST",
        f"/task_templates/{template_gid}/instantiateTask",
        data,
    )
    return {"job": job}


# ---- Users, workspaces, teams, memberships ---------------------------------

_TEAM_FIELDS = (
    "name",
    "description",
    "html_description",
    "visibility",
    "edit_team_name_or_description_access_level",
    "edit_team_visibility_or_trash_team_access_level",
    "member_invite_management_access_level",
    "guest_invite_management_access_level",
    "join_request_management_access_level",
    "team_member_removal_access_level",
    "team_content_management_access_level",
    "endorsed",
)


def _get_user(self, params: dict, credentials: dict) -> dict:
    path = f"/users/{_gid(params, 'user_gid')}"
    query = _opt_query(params)
    query.update(_query(params, ("workspace_gid", "workspace")))
    return {"user": self._get_data(credentials, path, query)}


def _update_user(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    user_gid = _gid(params, "user_gid")
    data = _require_any(_pick(params, "name", "custom_fields"), "update_user")
    user = self._send(
        credentials, "PUT", f"/workspaces/{workspace_gid}/users/{user_gid}", data
    )
    return {"user": user}


def _list_user_favorites(self, params: dict, credentials: dict) -> dict:
    path = f"/users/{_gid(params, 'user_gid')}/favorites"
    extra = {
        "resource_type": str(_required(params, "resource_type")),
        "workspace": str(_required(params, "workspace_gid")),
    }
    favorites, next_offset = self._get_page(credentials, path, params, extra)
    return {"favorites": favorites, "next_offset": next_offset}


def _get_workspace(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}"
    return {"workspace": self._get_data(credentials, path, _opt_query(params))}


def _update_workspace(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    data = {"name": _required(params, "name")}
    workspace = self._send(credentials, "PUT", f"/workspaces/{workspace_gid}", data)
    return {"workspace": workspace}


def _add_user_to_workspace(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    data = {"user": str(_required(params, "user"))}
    user = self._send(credentials, "POST", f"/workspaces/{workspace_gid}/addUser", data)
    return {"user": user}


def _remove_user_from_workspace(self, params: dict, credentials: dict) -> dict:
    workspace_gid = _gid(params, "workspace_gid")
    user = str(_required(params, "user"))
    self._send(
        credentials, "POST", f"/workspaces/{workspace_gid}/removeUser", {"user": user}
    )
    return {"workspace_gid": str(params["workspace_gid"]), "removed_user": user}


def _typeahead(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/typeahead"
    query = {"resource_type": str(_required(params, "resource_type"))}
    query.update(_query(params, "query"))
    if params.get("count") is not None:
        query["count"] = str(_clamp(params["count"], 1, 100))
    query.update(_opt_query(params))
    http, headers = self._http(credentials)
    payload = http.get_json(path, params=query, headers=headers) or {}
    return {"results": payload.get("data", [])}


def _get_team(self, params: dict, credentials: dict) -> dict:
    path = f"/teams/{_gid(params, 'team_gid')}"
    return {"team": self._get_data(credentials, path, _opt_query(params))}


def _list_user_teams(self, params: dict, credentials: dict) -> dict:
    path = f"/users/{_gid(params, 'user_gid')}/teams"
    extra = {"organization": str(_required(params, "workspace_gid"))}
    teams, next_offset = self._get_page(credentials, path, params, extra)
    return {"teams": teams, "next_offset": next_offset}


def _create_team(self, params: dict, credentials: dict) -> dict:
    data = {
        "organization": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
    }
    data.update(_pick(params, *_TEAM_FIELDS))
    return {"team": self._send(credentials, "POST", "/teams", data)}


def _update_team(self, params: dict, credentials: dict) -> dict:
    team_gid = _gid(params, "team_gid")
    data = _require_any(_pick(params, *_TEAM_FIELDS), "update_team")
    return {"team": self._send(credentials, "PUT", f"/teams/{team_gid}", data)}


def _add_user_to_team(self, params: dict, credentials: dict) -> dict:
    team_gid = _gid(params, "team_gid")
    data = {"user": str(_required(params, "user"))}
    membership = self._send(credentials, "POST", f"/teams/{team_gid}/addUser", data)
    return {"team_membership": membership}


def _remove_user_from_team(self, params: dict, credentials: dict) -> dict:
    team_gid = _gid(params, "team_gid")
    user = str(_required(params, "user"))
    self._send(credentials, "POST", f"/teams/{team_gid}/removeUser", {"user": user})
    return {"team_gid": str(params["team_gid"]), "removed_user": user}


def _list_team_memberships(self, params: dict, credentials: dict) -> dict:
    if params.get("team_gid"):
        path = f"/teams/{_gid(params, 'team_gid')}/team_memberships"
        extra: dict = {}
    elif params.get("user_gid"):
        path = f"/users/{_gid(params, 'user_gid')}/team_memberships"
        extra = {"workspace": str(_required(params, "workspace_gid"))}
    else:
        raise ExecutionError(
            BAD_REQUEST, "list_team_memberships requires team_gid or user_gid"
        )
    memberships, next_offset = self._get_page(credentials, path, params, extra)
    return {"team_memberships": memberships, "next_offset": next_offset}


def _get_team_membership(self, params: dict, credentials: dict) -> dict:
    path = f"/team_memberships/{_gid(params, 'team_membership_gid')}"
    return {"team_membership": self._get_data(credentials, path, _opt_query(params))}


def _list_workspace_memberships(self, params: dict, credentials: dict) -> dict:
    if params.get("workspace_gid"):
        path = f"/workspaces/{_gid(params, 'workspace_gid')}/workspace_memberships"
        extra = _query(params, ("user_gid", "user"))
    elif params.get("user_gid"):
        path = f"/users/{_gid(params, 'user_gid')}/workspace_memberships"
        extra = {}
    else:
        raise ExecutionError(
            BAD_REQUEST, "list_workspace_memberships requires workspace_gid or user_gid"
        )
    memberships, next_offset = self._get_page(credentials, path, params, extra)
    return {"workspace_memberships": memberships, "next_offset": next_offset}


def _get_workspace_membership(self, params: dict, credentials: dict) -> dict:
    path = f"/workspace_memberships/{_gid(params, 'workspace_membership_gid')}"
    membership = self._get_data(credentials, path, _opt_query(params))
    return {"workspace_membership": membership}


# ---- Custom fields ---------------------------------------------------------

_CUSTOM_FIELD_FIELDS = (
    "name",
    "description",
    "enum_options",
    "precision",
    "format",
    "currency_code",
    "custom_label",
    "custom_label_position",
    "has_notifications_enabled",
    "input_restrictions",
    "id_prefix",
)


def _get_custom_field(self, params: dict, credentials: dict) -> dict:
    path = f"/custom_fields/{_gid(params, 'custom_field_gid')}"
    return {"custom_field": self._get_data(credentials, path, _opt_query(params))}


def _create_custom_field(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
        "resource_subtype": _required(params, "resource_subtype"),
    }
    data.update(_pick(params, *_CUSTOM_FIELD_FIELDS))
    field = self._send(credentials, "POST", "/custom_fields", data)
    return {"custom_field": field}


def _update_custom_field(self, params: dict, credentials: dict) -> dict:
    custom_field_gid = _gid(params, "custom_field_gid")
    fields = tuple(f for f in _CUSTOM_FIELD_FIELDS if f != "enum_options")
    data = _pick(params, *fields)
    if "custom_label_position" in params:
        data["custom_label_position"] = params["custom_label_position"]
    _require_any(data, "update_custom_field")
    field = self._send(credentials, "PUT", f"/custom_fields/{custom_field_gid}", data)
    return {"custom_field": field}


def _delete_custom_field(self, params: dict, credentials: dict) -> dict:
    custom_field_gid = _gid(params, "custom_field_gid")
    self._send(credentials, "DELETE", f"/custom_fields/{custom_field_gid}")
    return {"deleted_custom_field_gid": str(params["custom_field_gid"])}


def _create_enum_option(self, params: dict, credentials: dict) -> dict:
    custom_field_gid = _gid(params, "custom_field_gid")
    data = {"name": _required(params, "name")}
    data.update(_pick(params, "color", "enabled", "insert_before", "insert_after"))
    option = self._send(
        credentials, "POST", f"/custom_fields/{custom_field_gid}/enum_options", data
    )
    return {"enum_option": option}


def _insert_enum_option(self, params: dict, credentials: dict) -> dict:
    custom_field_gid = _gid(params, "custom_field_gid")
    data = {"enum_option": str(_required(params, "enum_option_gid"))}
    data.update(
        _pick(
            params,
            ("before_enum_option_gid", "before_enum_option"),
            ("after_enum_option_gid", "after_enum_option"),
        )
    )
    if len(data) != 2:
        raise ExecutionError(
            BAD_REQUEST,
            "insert_enum_option requires exactly one of before_enum_option_gid or "
            "after_enum_option_gid",
        )
    self._send(
        credentials,
        "POST",
        f"/custom_fields/{custom_field_gid}/enum_options/insert",
        data,
    )
    return {
        "custom_field_gid": str(params["custom_field_gid"]),
        "enum_option_gid": data["enum_option"],
    }


def _update_enum_option(self, params: dict, credentials: dict) -> dict:
    enum_option_gid = _gid(params, "enum_option_gid")
    data = _require_any(_pick(params, "name", "color", "enabled"), "update_enum_option")
    option = self._send(credentials, "PUT", f"/enum_options/{enum_option_gid}", data)
    return {"enum_option": option}


def _list_team_custom_field_settings(self, params: dict, credentials: dict) -> dict:
    path = f"/teams/{_gid(params, 'team_gid')}/custom_field_settings"
    settings = self._get_data(credentials, path, _opt_query(params))
    return {"custom_field_settings": settings}


# ---- Portfolios ------------------------------------------------------------

_PORTFOLIO_FIELDS = (
    "name",
    "color",
    "public",
    "archived",
    "start_on",
    "due_on",
    "default_access_level",
)


def _add_cf_setting(adapter, credentials: dict, base: str, params: dict) -> dict:
    data = {"custom_field": str(_required(params, "custom_field_gid"))}
    data.update(_pick(params, "is_important", "insert_before", "insert_after"))
    setting = adapter._send(credentials, "POST", f"{base}/addCustomFieldSetting", data)
    return {"custom_field_setting": setting}


def _remove_cf_setting(adapter, credentials: dict, base: str, params: dict) -> str:
    custom_field_gid = str(_required(params, "custom_field_gid"))
    adapter._send(
        credentials,
        "POST",
        f"{base}/removeCustomFieldSetting",
        {"custom_field": custom_field_gid},
    )
    return custom_field_gid


def _list_portfolios(self, params: dict, credentials: dict) -> dict:
    extra = {
        "workspace": str(_required(params, "workspace_gid")),
        "owner": str(params.get("owner_gid") or "me"),
    }
    portfolios, next_offset = self._get_page(credentials, "/portfolios", params, extra)
    return {"portfolios": portfolios, "next_offset": next_offset}


def _get_portfolio(self, params: dict, credentials: dict) -> dict:
    path = f"/portfolios/{_gid(params, 'portfolio_gid')}"
    return {"portfolio": self._get_data(credentials, path, _opt_query(params))}


def _create_portfolio(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
    }
    data.update(_pick(params, *_PORTFOLIO_FIELDS))
    return {"portfolio": self._send(credentials, "POST", "/portfolios", data)}


def _update_portfolio(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    data = _require_any(
        _pick(params, *_PORTFOLIO_FIELDS, "custom_fields"), "update_portfolio"
    )
    portfolio = self._send(credentials, "PUT", f"/portfolios/{portfolio_gid}", data)
    return {"portfolio": portfolio}


def _delete_portfolio(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    self._send(credentials, "DELETE", f"/portfolios/{portfolio_gid}")
    return {"deleted_portfolio_gid": str(params["portfolio_gid"])}


def _duplicate_portfolio(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    data = {"name": _required(params, "name")}
    if params.get("include"):
        data["include"] = _csv(params["include"])
    job = self._send(
        credentials, "POST", f"/portfolios/{portfolio_gid}/duplicate", data
    )
    return {"job": job}


def _list_portfolio_items(self, params: dict, credentials: dict) -> dict:
    path = f"/portfolios/{_gid(params, 'portfolio_gid')}/items"
    items, next_offset = self._get_page(credentials, path, params)
    return {"items": items, "next_offset": next_offset}


def _add_portfolio_item(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    data = {"item": str(_required(params, "item_gid"))}
    data.update(_pick(params, "insert_before", "insert_after"))
    self._send(credentials, "POST", f"/portfolios/{portfolio_gid}/addItem", data)
    return {"portfolio_gid": str(params["portfolio_gid"]), "item_gid": data["item"]}


def _remove_portfolio_item(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    item = str(_required(params, "item_gid"))
    self._send(
        credentials, "POST", f"/portfolios/{portfolio_gid}/removeItem", {"item": item}
    )
    return {"portfolio_gid": str(params["portfolio_gid"]), "removed_item_gid": item}


def _add_portfolio_members(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    members = _csv(_required(params, "members"))
    portfolio = self._send(
        credentials,
        "POST",
        f"/portfolios/{portfolio_gid}/addMembers",
        {"members": members},
    )
    return {"portfolio": portfolio}


def _remove_portfolio_members(self, params: dict, credentials: dict) -> dict:
    portfolio_gid = _gid(params, "portfolio_gid")
    members = _csv(_required(params, "members"))
    portfolio = self._send(
        credentials,
        "POST",
        f"/portfolios/{portfolio_gid}/removeMembers",
        {"members": members},
    )
    return {"portfolio": portfolio}


def _add_custom_field_to_portfolio(self, params: dict, credentials: dict) -> dict:
    base = f"/portfolios/{_gid(params, 'portfolio_gid')}"
    return _add_cf_setting(self, credentials, base, params)


def _remove_custom_field_from_portfolio(self, params: dict, credentials: dict) -> dict:
    base = f"/portfolios/{_gid(params, 'portfolio_gid')}"
    removed = _remove_cf_setting(self, credentials, base, params)
    return {
        "portfolio_gid": str(params["portfolio_gid"]),
        "removed_custom_field_gid": removed,
    }


def _list_portfolio_custom_field_settings(
    self, params: dict, credentials: dict
) -> dict:
    path = f"/portfolios/{_gid(params, 'portfolio_gid')}/custom_field_settings"
    settings, next_offset = self._get_page(credentials, path, params)
    return {"custom_field_settings": settings, "next_offset": next_offset}


def _list_portfolio_memberships(self, params: dict, credentials: dict) -> dict:
    if params.get("portfolio_gid"):
        path = f"/portfolios/{_gid(params, 'portfolio_gid')}/portfolio_memberships"
        extra = _query(params, ("user_gid", "user"))
    else:
        path = "/portfolio_memberships"
        extra = _query(params, ("workspace_gid", "workspace"), ("user_gid", "user"))
        if "workspace" not in extra or "user" not in extra:
            raise ExecutionError(
                BAD_REQUEST,
                "list_portfolio_memberships requires portfolio_gid, or "
                "workspace_gid with user_gid",
            )
    memberships, next_offset = self._get_page(credentials, path, params, extra)
    return {"portfolio_memberships": memberships, "next_offset": next_offset}


def _get_portfolio_membership(self, params: dict, credentials: dict) -> dict:
    path = f"/portfolio_memberships/{_gid(params, 'portfolio_membership_gid')}"
    membership = self._get_data(credentials, path, _opt_query(params))
    return {"portfolio_membership": membership}


# ---- Goals -----------------------------------------------------------------

_GOAL_FIELDS = (
    "name",
    "notes",
    "html_notes",
    "due_on",
    "start_on",
    "is_workspace_level",
    ("team_gid", "team"),
    ("time_period_gid", "time_period"),
    ("owner_gid", "owner"),
)


def _list_goals(self, params: dict, credentials: dict) -> dict:
    extra = _query(
        params,
        ("workspace_gid", "workspace"),
        ("team_gid", "team"),
        ("portfolio_gid", "portfolio"),
        ("project_gid", "project"),
        ("task_gid", "task"),
        "is_workspace_level",
        ("time_period_gids", "time_periods"),
    )
    if not {"workspace", "team", "portfolio", "project", "task"} & extra.keys():
        raise ExecutionError(
            BAD_REQUEST,
            "list_goals requires workspace_gid, team_gid, portfolio_gid, "
            "project_gid, or task_gid",
        )
    goals, next_offset = self._get_page(credentials, "/goals", params, extra)
    return {"goals": goals, "next_offset": next_offset}


def _get_goal(self, params: dict, credentials: dict) -> dict:
    path = f"/goals/{_gid(params, 'goal_gid')}"
    return {"goal": self._get_data(credentials, path, _opt_query(params))}


def _create_goal(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
    }
    data.update(_pick(params, *_GOAL_FIELDS))
    if params.get("followers"):
        data["followers"] = [str(f) for f in params["followers"]]
    return {"goal": self._send(credentials, "POST", "/goals", data)}


def _update_goal(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    data = _require_any(
        _pick(params, *_GOAL_FIELDS, "status", "custom_fields"), "update_goal"
    )
    return {"goal": self._send(credentials, "PUT", f"/goals/{goal_gid}", data)}


def _delete_goal(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    self._send(credentials, "DELETE", f"/goals/{goal_gid}")
    return {"deleted_goal_gid": str(params["goal_gid"])}


def _list_parent_goals(self, params: dict, credentials: dict) -> dict:
    path = f"/goals/{_gid(params, 'goal_gid')}/parentGoals"
    return {"goals": self._get_data(credentials, path, _opt_query(params))}


def _set_goal_metric(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    data = _pick(
        params,
        "unit",
        "precision",
        "currency_code",
        "initial_number_value",
        "target_number_value",
        "current_number_value",
        "progress_source",
        "is_custom_weight",
    )
    if "target_number_value" not in data and "progress_source" not in data:
        raise ExecutionError(
            BAD_REQUEST,
            "set_goal_metric requires target_number_value or progress_source",
        )
    goal = self._send(credentials, "POST", f"/goals/{goal_gid}/setMetric", data)
    return {"goal": goal}


def _update_goal_metric_value(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    value = _required(params, "current_number_value")
    goal = self._send(
        credentials,
        "POST",
        f"/goals/{goal_gid}/setMetricCurrentValue",
        {"current_number_value": value},
    )
    return {"goal": goal}


def _add_goal_followers(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    followers = [str(f) for f in _required(params, "followers")]
    goal = self._send(
        credentials, "POST", f"/goals/{goal_gid}/addFollowers", {"followers": followers}
    )
    return {"goal": goal}


def _remove_goal_followers(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    followers = [str(f) for f in _required(params, "followers")]
    goal = self._send(
        credentials,
        "POST",
        f"/goals/{goal_gid}/removeFollowers",
        {"followers": followers},
    )
    return {"goal": goal}


def _add_custom_field_to_goal(self, params: dict, credentials: dict) -> dict:
    base = f"/goals/{_gid(params, 'goal_gid')}"
    return _add_cf_setting(self, credentials, base, params)


def _remove_custom_field_from_goal(self, params: dict, credentials: dict) -> dict:
    base = f"/goals/{_gid(params, 'goal_gid')}"
    removed = _remove_cf_setting(self, credentials, base, params)
    return {"goal_gid": str(params["goal_gid"]), "removed_custom_field_gid": removed}


def _list_goal_custom_field_settings(self, params: dict, credentials: dict) -> dict:
    path = f"/goals/{_gid(params, 'goal_gid')}/custom_field_settings"
    settings, next_offset = self._get_page(credentials, path, params)
    return {"custom_field_settings": settings, "next_offset": next_offset}


def _list_goal_relationships(self, params: dict, credentials: dict) -> dict:
    extra = {"supported_goal": str(_required(params, "goal_gid"))}
    extra.update(_query(params, "resource_subtype"))
    relationships, next_offset = self._get_page(
        credentials, "/goal_relationships", params, extra
    )
    return {"goal_relationships": relationships, "next_offset": next_offset}


def _get_goal_relationship(self, params: dict, credentials: dict) -> dict:
    path = f"/goal_relationships/{_gid(params, 'goal_relationship_gid')}"
    relationship = self._get_data(credentials, path, _opt_query(params))
    return {"goal_relationship": relationship}


def _update_goal_relationship(self, params: dict, credentials: dict) -> dict:
    relationship_gid = _gid(params, "goal_relationship_gid")
    data = {"contribution_weight": _required(params, "contribution_weight")}
    relationship = self._send(
        credentials, "PUT", f"/goal_relationships/{relationship_gid}", data
    )
    return {"goal_relationship": relationship}


def _add_goal_supporting_relationship(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    data = {"supporting_resource": str(_required(params, "supporting_resource_gid"))}
    data.update(_pick(params, "contribution_weight", "insert_before", "insert_after"))
    relationship = self._send(
        credentials, "POST", f"/goals/{goal_gid}/addSupportingRelationship", data
    )
    return {"goal_relationship": relationship}


def _remove_goal_supporting_relationship(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    resource = str(_required(params, "supporting_resource_gid"))
    self._send(
        credentials,
        "POST",
        f"/goals/{goal_gid}/removeSupportingRelationship",
        {"supporting_resource": resource},
    )
    return {
        "goal_gid": str(params["goal_gid"]),
        "removed_supporting_resource": resource,
    }


def _list_goal_stories(self, params: dict, credentials: dict) -> dict:
    path = f"/goals/{_gid(params, 'goal_gid')}/stories"
    stories, next_offset = self._get_page(credentials, path, params)
    return {"stories": stories, "next_offset": next_offset}


def _add_goal_comment(self, params: dict, credentials: dict) -> dict:
    goal_gid = _gid(params, "goal_gid")
    data = _pick(params, "html_text") or _pick(params, "text")
    if not data:
        raise ExecutionError(BAD_REQUEST, "add_goal_comment requires text or html_text")
    data.update(_pick(params, "is_pinned"))
    story = self._send(credentials, "POST", f"/goals/{goal_gid}/stories", data)
    return {"story": story}


def _list_time_periods(self, params: dict, credentials: dict) -> dict:
    extra = {"workspace": str(_required(params, "workspace_gid"))}
    extra.update(_query(params, "start_on", "end_on"))
    periods, next_offset = self._get_page(credentials, "/time_periods", params, extra)
    return {"time_periods": periods, "next_offset": next_offset}


def _get_time_period(self, params: dict, credentials: dict) -> dict:
    path = f"/time_periods/{_gid(params, 'time_period_gid')}"
    return {"time_period": self._get_data(credentials, path, _opt_query(params))}


# ---- Time tracking ---------------------------------------------------------

_TIME_ENTRY_FIELDS = (
    "duration_minutes",
    "entered_on",
    ("attributable_to_gid", "attributable_to"),
    ("assignee_gid", "assignee"),
    "billable_status",
    "description",
    ("category_gids", "categories"),
)


def _list_time_tracking_entries(self, params: dict, credentials: dict) -> dict:
    extra = _query(
        params,
        ("task_gid", "task"),
        ("attributable_to_gid", "attributable_to"),
        ("portfolio_gid", "portfolio"),
        ("user_gid", "user"),
        ("assignee_gid", "assignee"),
        ("workspace_gid", "workspace"),
        "entered_on_start_date",
        "entered_on_end_date",
        ("timesheet_approval_status_gid", "timesheet_approval_status"),
    )
    entries, next_offset = self._get_page(
        credentials, "/time_tracking_entries", params, extra
    )
    return {"time_tracking_entries": entries, "next_offset": next_offset}


def _get_time_tracking_entry(self, params: dict, credentials: dict) -> dict:
    path = f"/time_tracking_entries/{_gid(params, 'time_tracking_entry_gid')}"
    entry = self._get_data(credentials, path, _opt_query(params))
    return {"time_tracking_entry": entry}


def _create_time_tracking_entry(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    data = {"duration_minutes": _required(params, "duration_minutes")}
    data.update(_pick(params, *_TIME_ENTRY_FIELDS))
    entry = self._send(
        credentials, "POST", f"/tasks/{task_gid}/time_tracking_entries", data
    )
    return {"time_tracking_entry": entry}


def _update_time_tracking_entry(self, params: dict, credentials: dict) -> dict:
    entry_gid = _gid(params, "time_tracking_entry_gid")
    data = _require_any(
        _pick(params, *_TIME_ENTRY_FIELDS), "update_time_tracking_entry"
    )
    entry = self._send(credentials, "PUT", f"/time_tracking_entries/{entry_gid}", data)
    return {"time_tracking_entry": entry}


def _delete_time_tracking_entry(self, params: dict, credentials: dict) -> dict:
    entry_gid = _gid(params, "time_tracking_entry_gid")
    self._send(credentials, "DELETE", f"/time_tracking_entries/{entry_gid}")
    return {"deleted_time_tracking_entry_gid": str(params["time_tracking_entry_gid"])}


def _list_time_tracking_categories(self, params: dict, credentials: dict) -> dict:
    extra = {"workspace": str(_required(params, "workspace_gid"))}
    extra.update(_query(params, "is_archived"))
    categories, next_offset = self._get_page(
        credentials, "/time_tracking_categories", params, extra
    )
    return {"time_tracking_categories": categories, "next_offset": next_offset}


def _get_time_tracking_category(self, params: dict, credentials: dict) -> dict:
    path = f"/time_tracking_categories/{_gid(params, 'time_tracking_category_gid')}"
    category = self._get_data(credentials, path, _opt_query(params))
    return {"time_tracking_category": category}


def _create_time_tracking_category(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
    }
    data.update(_pick(params, "color"))
    category = self._send(credentials, "POST", "/time_tracking_categories", data)
    return {"time_tracking_category": category}


def _update_time_tracking_category(self, params: dict, credentials: dict) -> dict:
    category_gid = _gid(params, "time_tracking_category_gid")
    data = _require_any(
        _pick(params, "name", "color", "is_archived"), "update_time_tracking_category"
    )
    category = self._send(
        credentials, "PUT", f"/time_tracking_categories/{category_gid}", data
    )
    return {"time_tracking_category": category}


def _delete_time_tracking_category(self, params: dict, credentials: dict) -> dict:
    category_gid = _gid(params, "time_tracking_category_gid")
    self._send(credentials, "DELETE", f"/time_tracking_categories/{category_gid}")
    return {
        "deleted_time_tracking_category_gid": str(params["time_tracking_category_gid"])
    }


def _list_time_tracking_category_entries(self, params: dict, credentials: dict) -> dict:
    category_gid = _gid(params, "time_tracking_category_gid")
    path = f"/time_tracking_categories/{category_gid}/time_tracking_entries"
    extra = _query(params, "start_date", "end_date")
    entries, next_offset = self._get_page(credentials, path, params, extra)
    return {"time_tracking_entries": entries, "next_offset": next_offset}


def _list_timesheet_approval_statuses(self, params: dict, credentials: dict) -> dict:
    extra = {"workspace": str(_required(params, "workspace_gid"))}
    extra.update(
        _query(
            params, ("user_gid", "user"), "from_date", "to_date", "approval_statuses"
        )
    )
    statuses, next_offset = self._get_page(
        credentials, "/timesheet_approval_statuses", params, extra
    )
    return {"timesheet_approval_statuses": statuses, "next_offset": next_offset}


def _get_timesheet_approval_status(self, params: dict, credentials: dict) -> dict:
    status_gid = _gid(params, "timesheet_approval_status_gid")
    status = self._get_data(
        credentials, f"/timesheet_approval_statuses/{status_gid}", _opt_query(params)
    )
    return {"timesheet_approval_status": status}


def _create_timesheet_approval_status(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "user": str(_required(params, "user_gid")),
        "start_date": _required(params, "start_date"),
        "end_date": _required(params, "end_date"),
    }
    status = self._send(credentials, "POST", "/timesheet_approval_statuses", data)
    return {"timesheet_approval_status": status}


def _update_timesheet_approval_status(self, params: dict, credentials: dict) -> dict:
    status_gid = _gid(params, "timesheet_approval_status_gid")
    data = {"approval_status": _required(params, "approval_status")}
    data.update(_pick(params, "message"))
    status = self._send(
        credentials, "PUT", f"/timesheet_approval_statuses/{status_gid}", data
    )
    return {"timesheet_approval_status": status}


# ---- Memberships, access requests, reactions, notifications ----------------


def _list_memberships(self, params: dict, credentials: dict) -> dict:
    extra = _query(
        params,
        ("parent_gid", "parent"),
        ("member_gid", "member"),
        "resource_subtype",
    )
    if "parent" not in extra and not {"member", "resource_subtype"} <= extra.keys():
        raise ExecutionError(
            BAD_REQUEST,
            "list_memberships requires parent_gid, or member_gid with resource_subtype",
        )
    memberships, next_offset = self._get_page(
        credentials, "/memberships", params, extra
    )
    return {"memberships": memberships, "next_offset": next_offset}


def _get_membership(self, params: dict, credentials: dict) -> dict:
    path = f"/memberships/{_gid(params, 'membership_gid')}"
    return {"membership": self._get_data(credentials, path, _opt_query(params))}


def _create_membership(self, params: dict, credentials: dict) -> dict:
    data = {
        "parent": str(_required(params, "parent_gid")),
        "member": str(_required(params, "member_gid")),
    }
    data.update(_pick(params, "access_level"))
    return {"membership": self._send(credentials, "POST", "/memberships", data)}


def _update_membership(self, params: dict, credentials: dict) -> dict:
    membership_gid = _gid(params, "membership_gid")
    data = {"access_level": _required(params, "access_level")}
    membership = self._send(credentials, "PUT", f"/memberships/{membership_gid}", data)
    return {"membership": membership}


def _delete_membership(self, params: dict, credentials: dict) -> dict:
    membership_gid = _gid(params, "membership_gid")
    self._send(credentials, "DELETE", f"/memberships/{membership_gid}")
    return {"deleted_membership_gid": str(params["membership_gid"])}


def _list_access_requests(self, params: dict, credentials: dict) -> dict:
    query = {"target": str(_required(params, "target_gid"))}
    query.update(_query(params, ("user_gid", "user")))
    query.update(_opt_query(params))
    return {"access_requests": self._get_data(credentials, "/access_requests", query)}


def _create_access_request(self, params: dict, credentials: dict) -> dict:
    data = {"target": str(_required(params, "target_gid"))}
    data.update(_pick(params, "message"))
    request = self._send(credentials, "POST", "/access_requests", data)
    return {"access_request": request}


def _approve_access_request(self, params: dict, credentials: dict) -> dict:
    request_gid = _gid(params, "access_request_gid")
    self._send(credentials, "POST", f"/access_requests/{request_gid}/approve")
    return {"approved_access_request_gid": str(params["access_request_gid"])}


def _reject_access_request(self, params: dict, credentials: dict) -> dict:
    request_gid = _gid(params, "access_request_gid")
    self._send(credentials, "POST", f"/access_requests/{request_gid}/reject")
    return {"rejected_access_request_gid": str(params["access_request_gid"])}


def _list_reactions(self, params: dict, credentials: dict) -> dict:
    extra = {
        "target": str(_required(params, "target_gid")),
        "emoji_base": str(_required(params, "emoji_base")),
    }
    reactions, next_offset = self._get_page(
        credentials, "/reactions", {**params, "opt_fields": None}, extra
    )
    return {"reactions": reactions, "next_offset": next_offset}


def _list_notifications(self, params: dict, credentials: dict) -> dict:
    user_gid = _gid({"user_gid": params.get("user_gid") or "me"}, "user_gid")
    extra = {"workspace": str(_required(params, "workspace_gid"))}
    notifications, next_offset = self._get_page(
        credentials, f"/users/{user_gid}/notifications", params, extra
    )
    return {"notifications": notifications, "next_offset": next_offset}


def _mark_notifications(self, params: dict, credentials: dict, action: str) -> dict:
    user_gid = _gid({"user_gid": params.get("user_gid") or "me"}, "user_gid")
    gids = [str(g) for g in _required(params, "notification_gids")]
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "notification_gids": gids,
    }
    self._send(credentials, "POST", f"/users/{user_gid}/notifications/{action}", data)
    return {"notification_gids": gids}


def _mark_notifications_read(self, params: dict, credentials: dict) -> dict:
    return _mark_notifications(self, params, credentials, "markRead")


def _mark_notifications_unread(self, params: dict, credentials: dict) -> dict:
    return _mark_notifications(self, params, credentials, "markUnread")


# ---- Out of office ---------------------------------------------------------


def _list_ooo_entries(self, params: dict, credentials: dict) -> dict:
    extra = {
        "user": str(_required(params, "user_gid")),
        "workspace": str(_required(params, "workspace_gid")),
    }
    extra.update(_query(params, "start_date", "end_date"))
    entries, next_offset = self._get_page(credentials, "/ooo_entries", params, extra)
    return {"ooo_entries": entries, "next_offset": next_offset}


def _get_ooo_entry(self, params: dict, credentials: dict) -> dict:
    path = f"/ooo_entries/{_gid(params, 'ooo_entry_gid')}"
    return {"ooo_entry": self._get_data(credentials, path, _opt_query(params))}


def _create_ooo_entry(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "user": str(_required(params, "user_gid")),
        "start_date": _required(params, "start_date"),
        "end_date": _required(params, "end_date"),
    }
    return {"ooo_entry": self._send(credentials, "POST", "/ooo_entries", data)}


def _update_ooo_entry(self, params: dict, credentials: dict) -> dict:
    entry_gid = _gid(params, "ooo_entry_gid")
    data = _require_any(_pick(params, "start_date", "end_date"), "update_ooo_entry")
    return {
        "ooo_entry": self._send(credentials, "PUT", f"/ooo_entries/{entry_gid}", data)
    }


def _delete_ooo_entry(self, params: dict, credentials: dict) -> dict:
    entry_gid = _gid(params, "ooo_entry_gid")
    self._send(credentials, "DELETE", f"/ooo_entries/{entry_gid}")
    return {"deleted_ooo_entry_gid": str(params["ooo_entry_gid"])}


# ---- Custom types, agents, portfolio settings, rollups, rules, exports -----


def _list_custom_types(self, params: dict, credentials: dict) -> dict:
    if params.get("project_gid"):
        extra = {"project": str(params["project_gid"])}
    else:
        extra = {"workspace": str(_required(params, "workspace_gid"))}
    types, next_offset = self._get_page(credentials, "/custom_types", params, extra)
    return {"custom_types": types, "next_offset": next_offset}


def _get_custom_type(self, params: dict, credentials: dict) -> dict:
    path = f"/custom_types/{_gid(params, 'custom_type_gid')}"
    return {"custom_type": self._get_data(credentials, path, _opt_query(params))}


def _list_agents(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/agents"
    agents, next_offset = self._get_page(credentials, path, params)
    return {"agents": agents, "next_offset": next_offset}


def _get_agent(self, params: dict, credentials: dict) -> dict:
    path = f"/agents/{_gid(params, 'agent_gid')}"
    return {"agent": self._get_data(credentials, path, _opt_query(params))}


def _list_project_portfolio_settings(self, params: dict, credentials: dict) -> dict:
    if params.get("project_gid"):
        path = f"/projects/{_gid(params, 'project_gid')}/project_portfolio_settings"
    elif params.get("portfolio_gid"):
        path = f"/portfolios/{_gid(params, 'portfolio_gid')}/project_portfolio_settings"
    else:
        raise ExecutionError(
            BAD_REQUEST,
            "list_project_portfolio_settings requires project_gid or portfolio_gid",
        )
    settings, next_offset = self._get_page(credentials, path, params)
    return {"project_portfolio_settings": settings, "next_offset": next_offset}


def _get_project_portfolio_setting(self, params: dict, credentials: dict) -> dict:
    setting_gid = _gid(params, "project_portfolio_setting_gid")
    setting = self._get_data(
        credentials, f"/project_portfolio_settings/{setting_gid}", _opt_query(params)
    )
    return {"project_portfolio_setting": setting}


def _update_project_portfolio_setting(self, params: dict, credentials: dict) -> dict:
    setting_gid = _gid(params, "project_portfolio_setting_gid")
    data = {
        "is_access_control_inherited": bool(
            _required(params, "is_access_control_inherited")
        )
    }
    setting = self._send(
        credentials, "PUT", f"/project_portfolio_settings/{setting_gid}", data
    )
    return {"project_portfolio_setting": setting}


def _rollup_task_dates(self, params: dict, credentials: dict) -> dict:
    task_gid = _gid(params, "task_gid")
    return {"job": self._send(credentials, "POST", f"/tasks/{task_gid}/rollup")}


def _rollup_project_dates(self, params: dict, credentials: dict) -> dict:
    project_gid = _gid(params, "project_gid")
    return {"job": self._send(credentials, "POST", f"/projects/{project_gid}/rollup")}


def _trigger_rule(self, params: dict, credentials: dict) -> dict:
    trigger_gid = _gid(params, "rule_trigger_gid")
    data = {
        "resource": str(_required(params, "task_gid")),
        "action_data": params.get("action_data") or {},
    }
    http, headers = self._http(credentials)
    resp = http.request(
        "POST",
        f"/rule_triggers/{trigger_gid}/run",
        json={"data": data},
        headers=headers,
    )
    body = resp.json() if resp.content else {}
    return {"result": body.get("data", body) if isinstance(body, dict) else {}}


def _create_graph_export(self, params: dict, credentials: dict) -> dict:
    data = {"parent": str(_required(params, "parent_gid"))}
    return {"export": self._send(credentials, "POST", "/exports/graph", data)}


def _create_resource_export(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "export_request_parameters": _required(params, "export_request_parameters"),
    }
    return {"export": self._send(credentials, "POST", "/exports/resource", data)}


# ---- Project search --------------------------------------------------------

_PROJECT_SEARCH_FILTERS = (
    "text",
    "sort_by",
    "sort_ascending",
    "completed",
    "teams.any",
    "owner.any",
    "members.any",
    "members.not",
    "portfolios.any",
    "completed_on.before",
    "completed_on.after",
    "created_on.before",
    "created_on.after",
    "due_on",
    "due_on.before",
    "due_on.after",
    "start_on.before",
    "start_on.after",
)


def _search_projects(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/projects/search"
    query = _query(params, *_PROJECT_SEARCH_FILTERS)
    query.update(_opt_query(params))
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 100))
    projects = self._get_data(credentials, path, query)
    return {"projects": projects if isinstance(projects, list) else []}


# ---- Tables and records ----------------------------------------------------


def _list_tables(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/tables"
    tables, next_offset = self._get_page(credentials, path, params)
    return {"tables": tables, "next_offset": next_offset}


def _get_table(self, params: dict, credentials: dict) -> dict:
    path = f"/tables/{_gid(params, 'table_gid')}"
    return {"table": self._get_data(credentials, path, _opt_query(params))}


def _create_table(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
    }
    return {"table": self._send(credentials, "POST", "/tables", data)}


def _update_table(self, params: dict, credentials: dict) -> dict:
    table_gid = _gid(params, "table_gid")
    data = {"name": _required(params, "name")}
    return {"table": self._send(credentials, "PUT", f"/tables/{table_gid}", data)}


def _delete_table(self, params: dict, credentials: dict) -> dict:
    table_gid = _gid(params, "table_gid")
    self._send(credentials, "DELETE", f"/tables/{table_gid}")
    return {"deleted_table_gid": str(params["table_gid"])}


def _add_custom_field_to_table(self, params: dict, credentials: dict) -> dict:
    base = f"/tables/{_gid(params, 'table_gid')}"
    return _add_cf_setting(self, credentials, base, params)


def _remove_custom_field_from_table(self, params: dict, credentials: dict) -> dict:
    base = f"/tables/{_gid(params, 'table_gid')}"
    removed = _remove_cf_setting(self, credentials, base, params)
    return {"table_gid": str(params["table_gid"]), "removed_custom_field_gid": removed}


def _list_table_custom_field_settings(self, params: dict, credentials: dict) -> dict:
    path = f"/tables/{_gid(params, 'table_gid')}/custom_field_settings"
    settings, next_offset = self._get_page(credentials, path, params)
    return {"custom_field_settings": settings, "next_offset": next_offset}


def _list_records(self, params: dict, credentials: dict) -> dict:
    path = f"/tables/{_gid(params, 'table_gid')}/records"
    extra = _query(params, "modified_since", "sort_by")
    records, next_offset = self._get_page(credentials, path, params, extra)
    return {"records": records, "next_offset": next_offset}


def _search_records(self, params: dict, credentials: dict) -> dict:
    path = f"/workspaces/{_gid(params, 'workspace_gid')}/records/search"
    query = _query(
        params,
        "text",
        ("table_gids", "tables.any"),
        ("team_gids", "teams.any"),
        ("follower_gids", "followers.any"),
        "created_on.before",
        "created_on.after",
        "sort_by",
        "sort_ascending",
    )
    query.update(_opt_query(params))
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 100))
    records = self._get_data(credentials, path, query)
    return {"records": records if isinstance(records, list) else []}


def _get_record(self, params: dict, credentials: dict) -> dict:
    path = f"/records/{_gid(params, 'record_gid')}"
    return {"record": self._get_data(credentials, path, _opt_query(params))}


def _create_record(self, params: dict, credentials: dict) -> dict:
    data = {
        "table": str(_required(params, "table_gid")),
        "name": _required(params, "name"),
    }
    data.update(_pick(params, "custom_fields", "unique_fingerprint"))
    return {"record": self._send(credentials, "POST", "/records", data)}


def _update_record(self, params: dict, credentials: dict) -> dict:
    record_gid = _gid(params, "record_gid")
    data = _require_any(_pick(params, "name", "custom_fields"), "update_record")
    return {"record": self._send(credentials, "PUT", f"/records/{record_gid}", data)}


def _delete_record(self, params: dict, credentials: dict) -> dict:
    record_gid = _gid(params, "record_gid")
    self._send(credentials, "DELETE", f"/records/{record_gid}")
    return {"deleted_record_gid": str(params["record_gid"])}


def _list_record_stories(self, params: dict, credentials: dict) -> dict:
    path = f"/records/{_gid(params, 'record_gid')}/stories"
    extra = _query(params, "created_after", "resource_subtype", "sort_ascending")
    stories, next_offset = self._get_page(credentials, path, params, extra)
    return {"stories": stories, "next_offset": next_offset}


def _add_record_comment(self, params: dict, credentials: dict) -> dict:
    record_gid = _gid(params, "record_gid")
    data = _pick(params, "html_text") or _pick(params, "text")
    if not data:
        raise ExecutionError(
            BAD_REQUEST, "add_record_comment requires text or html_text"
        )
    data.update(_pick(params, "is_pinned"))
    story = self._send(credentials, "POST", f"/records/{record_gid}/stories", data)
    return {"story": story}


# ---- Roles -----------------------------------------------------------------


def _list_roles(self, params: dict, credentials: dict) -> dict:
    extra = {"workspace": str(_required(params, "workspace_gid"))}
    extra.update(_query(params, "archived"))
    roles, next_offset = self._get_page(credentials, "/roles", params, extra)
    return {"roles": roles, "next_offset": next_offset}


def _get_role(self, params: dict, credentials: dict) -> dict:
    path = f"/roles/{_gid(params, 'role_gid')}"
    return {"role": self._get_data(credentials, path, _opt_query(params))}


def _create_role(self, params: dict, credentials: dict) -> dict:
    data = {
        "workspace": str(_required(params, "workspace_gid")),
        "name": _required(params, "name"),
        "description": _required(params, "description"),
        "base_role_type": _required(params, "base_role_type"),
    }
    data.update(_pick(params, "permissions"))
    return {"role": self._send(credentials, "POST", "/roles", data)}


def _update_role(self, params: dict, credentials: dict) -> dict:
    role_gid = _gid(params, "role_gid")
    data = _require_any(
        _pick(params, "name", "description", "permissions"), "update_role"
    )
    return {"role": self._send(credentials, "PUT", f"/roles/{role_gid}", data)}


def _delete_role(self, params: dict, credentials: dict) -> dict:
    role_gid = _gid(params, "role_gid")
    self._send(credentials, "DELETE", f"/roles/{role_gid}")
    return {"deleted_role_gid": str(params["role_gid"])}


# ---- Resource management: allocations, budgets, rates ----------------------


def _list_allocations(self, params: dict, credentials: dict) -> dict:
    extra = _query(
        params,
        ("project_gid", "parent"),
        ("assignee_gid", "assignee"),
        ("workspace_gid", "workspace"),
    )
    if not {"parent", "assignee"} & extra.keys():
        raise ExecutionError(
            BAD_REQUEST, "list_allocations requires project_gid or assignee_gid"
        )
    allocations, next_offset = self._get_page(
        credentials, "/allocations", params, extra
    )
    return {"allocations": allocations, "next_offset": next_offset}


def _get_allocation(self, params: dict, credentials: dict) -> dict:
    path = f"/allocations/{_gid(params, 'allocation_gid')}"
    return {"allocation": self._get_data(credentials, path, _opt_query(params))}


def _create_allocation(self, params: dict, credentials: dict) -> dict:
    data = {
        "parent": str(_required(params, "project_gid")),
        "assignee": str(_required(params, "assignee_gid")),
        "start_date": _required(params, "start_date"),
        "end_date": _required(params, "end_date"),
    }
    data.update(_pick(params, "effort"))
    return {"allocation": self._send(credentials, "POST", "/allocations", data)}


def _update_allocation(self, params: dict, credentials: dict) -> dict:
    allocation_gid = _gid(params, "allocation_gid")
    data = _require_any(
        _pick(params, "start_date", "end_date", "effort", ("assignee_gid", "assignee")),
        "update_allocation",
    )
    allocation = self._send(credentials, "PUT", f"/allocations/{allocation_gid}", data)
    return {"allocation": allocation}


def _delete_allocation(self, params: dict, credentials: dict) -> dict:
    allocation_gid = _gid(params, "allocation_gid")
    self._send(credentials, "DELETE", f"/allocations/{allocation_gid}")
    return {"deleted_allocation_gid": str(params["allocation_gid"])}


def _list_budgets(self, params: dict, credentials: dict) -> dict:
    query = {"parent": str(_required(params, "project_gid"))}
    return {"budgets": self._get_data(credentials, "/budgets", query)}


def _get_budget(self, params: dict, credentials: dict) -> dict:
    path = f"/budgets/{_gid(params, 'budget_gid')}"
    return {"budget": self._get_data(credentials, path, _opt_query(params))}


def _create_budget(self, params: dict, credentials: dict) -> dict:
    data = {
        "parent": str(_required(params, "project_gid")),
        "budget_type": _required(params, "budget_type"),
    }
    data.update(_pick(params, "estimate", "actual", "total"))
    return {"budget": self._send(credentials, "POST", "/budgets", data)}


def _update_budget(self, params: dict, credentials: dict) -> dict:
    budget_gid = _gid(params, "budget_gid")
    data = _require_any(
        _pick(params, "budget_type", "estimate", "actual", "total"), "update_budget"
    )
    return {"budget": self._send(credentials, "PUT", f"/budgets/{budget_gid}", data)}


def _delete_budget(self, params: dict, credentials: dict) -> dict:
    budget_gid = _gid(params, "budget_gid")
    self._send(credentials, "DELETE", f"/budgets/{budget_gid}")
    return {"deleted_budget_gid": str(params["budget_gid"])}


def _list_rates(self, params: dict, credentials: dict) -> dict:
    extra = _query(params, ("project_gid", "parent"), ("resource_gid", "resource"))
    rates, next_offset = self._get_page(credentials, "/rates", params, extra)
    return {"rates": rates, "next_offset": next_offset}


def _get_rate(self, params: dict, credentials: dict) -> dict:
    path = f"/rates/{_gid(params, 'rate_gid')}"
    return {"rate": self._get_data(credentials, path, _opt_query(params))}


def _create_rate(self, params: dict, credentials: dict) -> dict:
    data = {
        "parent": str(_required(params, "project_gid")),
        "resource": str(_required(params, "resource_gid")),
        "rate": _required(params, "rate"),
    }
    return {"rate": self._send(credentials, "POST", "/rates", data)}


def _update_rate(self, params: dict, credentials: dict) -> dict:
    rate_gid = _gid(params, "rate_gid")
    data = {"rate": _required(params, "rate")}
    return {"rate": self._send(credentials, "PUT", f"/rates/{rate_gid}", data)}


def _delete_rate(self, params: dict, credentials: dict) -> dict:
    rate_gid = _gid(params, "rate_gid")
    self._send(credentials, "DELETE", f"/rates/{rate_gid}")
    return {"deleted_rate_gid": str(params["rate_gid"])}


# Attach the new handlers to AsanaAdapter so dispatch can call them as methods.
for _name, _fn in (
    ("_get_me", _get_me),
    ("_list_users", _list_users),
    ("_list_teams", _list_teams),
    ("_create_project", _create_project),
    ("_update_project", _update_project),
    ("_delete_project", _delete_project),
    ("_duplicate_project", _duplicate_project),
    ("_create_section", _create_section),
    ("_update_section", _update_section),
    ("_delete_section", _delete_section),
    ("_move_task_to_section", _move_task_to_section),
    ("_search_tasks", _search_tasks),
    ("_list_subtasks", _list_subtasks),
    ("_delete_task", _delete_task),
    ("_add_followers", _add_followers),
    ("_remove_followers", _remove_followers),
    ("_add_dependencies", _add_dependencies),
    ("_set_parent", _set_parent),
    ("_add_project", _add_project),
    ("_remove_project", _remove_project),
    ("_add_tag_to_task", _add_tag_to_task),
    ("_remove_tag_from_task", _remove_tag_from_task),
    ("_list_stories", _list_stories),
    ("_delete_story", _delete_story),
    ("_list_tags", _list_tags),
    ("_create_tag", _create_tag),
    ("_list_custom_fields", _list_custom_fields),
    ("_list_attachments", _list_attachments),
    ("_create_attachment", _create_attachment),
    ("_delete_attachment", _delete_attachment),
    ("_list_webhooks", _list_webhooks),
    ("_create_webhook", _create_webhook),
    ("_delete_webhook", _delete_webhook),
    ("_list_dependencies", _list_dependencies),
    ("_list_dependents", _list_dependents),
    ("_remove_dependencies", _remove_dependencies),
    ("_add_dependents", _add_dependents),
    ("_remove_dependents", _remove_dependents),
    ("_duplicate_task", _duplicate_task),
    ("_create_subtask", _create_subtask),
    ("_get_task_by_custom_id", _get_task_by_custom_id),
    ("_list_task_projects", _list_task_projects),
    ("_list_task_tags", _list_task_tags),
    ("_get_user_task_list", _get_user_task_list),
    ("_get_story", _get_story),
    ("_update_story", _update_story),
    ("_get_tag", _get_tag),
    ("_update_tag", _update_tag),
    ("_delete_tag", _delete_tag),
    ("_get_attachment", _get_attachment),
    ("_get_section", _get_section),
    ("_insert_section", _insert_section),
    ("_get_job", _get_job),
    ("_get_webhook", _get_webhook),
    ("_update_webhook", _update_webhook),
    ("_get_events", _get_events),
    ("_get_workspace_events", _get_workspace_events),
    ("_get_project_task_counts", _get_project_task_counts),
    ("_add_project_members", _add_project_members),
    ("_remove_project_members", _remove_project_members),
    ("_add_project_followers", _add_project_followers),
    ("_remove_project_followers", _remove_project_followers),
    ("_add_custom_field_to_project", _add_custom_field_to_project),
    ("_remove_custom_field_from_project", _remove_custom_field_from_project),
    ("_list_project_memberships", _list_project_memberships),
    ("_get_project_membership", _get_project_membership),
    ("_save_project_as_template", _save_project_as_template),
    ("_list_project_templates", _list_project_templates),
    ("_get_project_template", _get_project_template),
    ("_delete_project_template", _delete_project_template),
    ("_instantiate_project_template", _instantiate_project_template),
    ("_get_project_brief", _get_project_brief),
    ("_create_project_brief", _create_project_brief),
    ("_update_project_brief", _update_project_brief),
    ("_delete_project_brief", _delete_project_brief),
    ("_list_status_updates", _list_status_updates),
    ("_get_status_update", _get_status_update),
    ("_create_status_update", _create_status_update),
    ("_delete_status_update", _delete_status_update),
    ("_list_task_templates", _list_task_templates),
    ("_get_task_template", _get_task_template),
    ("_delete_task_template", _delete_task_template),
    ("_instantiate_task_template", _instantiate_task_template),
    ("_get_user", _get_user),
    ("_update_user", _update_user),
    ("_list_user_favorites", _list_user_favorites),
    ("_get_workspace", _get_workspace),
    ("_update_workspace", _update_workspace),
    ("_add_user_to_workspace", _add_user_to_workspace),
    ("_remove_user_from_workspace", _remove_user_from_workspace),
    ("_typeahead", _typeahead),
    ("_get_team", _get_team),
    ("_list_user_teams", _list_user_teams),
    ("_create_team", _create_team),
    ("_update_team", _update_team),
    ("_add_user_to_team", _add_user_to_team),
    ("_remove_user_from_team", _remove_user_from_team),
    ("_list_team_memberships", _list_team_memberships),
    ("_get_team_membership", _get_team_membership),
    ("_list_workspace_memberships", _list_workspace_memberships),
    ("_get_workspace_membership", _get_workspace_membership),
    ("_get_custom_field", _get_custom_field),
    ("_create_custom_field", _create_custom_field),
    ("_update_custom_field", _update_custom_field),
    ("_delete_custom_field", _delete_custom_field),
    ("_create_enum_option", _create_enum_option),
    ("_insert_enum_option", _insert_enum_option),
    ("_update_enum_option", _update_enum_option),
    ("_list_team_custom_field_settings", _list_team_custom_field_settings),
    ("_list_project_custom_field_settings", _list_project_custom_field_settings),
    ("_list_portfolios", _list_portfolios),
    ("_get_portfolio", _get_portfolio),
    ("_create_portfolio", _create_portfolio),
    ("_update_portfolio", _update_portfolio),
    ("_delete_portfolio", _delete_portfolio),
    ("_duplicate_portfolio", _duplicate_portfolio),
    ("_list_portfolio_items", _list_portfolio_items),
    ("_add_portfolio_item", _add_portfolio_item),
    ("_remove_portfolio_item", _remove_portfolio_item),
    ("_add_portfolio_members", _add_portfolio_members),
    ("_remove_portfolio_members", _remove_portfolio_members),
    ("_add_custom_field_to_portfolio", _add_custom_field_to_portfolio),
    ("_remove_custom_field_from_portfolio", _remove_custom_field_from_portfolio),
    ("_list_portfolio_memberships", _list_portfolio_memberships),
    ("_get_portfolio_membership", _get_portfolio_membership),
    ("_list_goals", _list_goals),
    ("_get_goal", _get_goal),
    ("_create_goal", _create_goal),
    ("_update_goal", _update_goal),
    ("_delete_goal", _delete_goal),
    ("_list_parent_goals", _list_parent_goals),
    ("_set_goal_metric", _set_goal_metric),
    ("_update_goal_metric_value", _update_goal_metric_value),
    ("_add_goal_followers", _add_goal_followers),
    ("_remove_goal_followers", _remove_goal_followers),
    ("_add_custom_field_to_goal", _add_custom_field_to_goal),
    ("_remove_custom_field_from_goal", _remove_custom_field_from_goal),
    ("_list_goal_custom_field_settings", _list_goal_custom_field_settings),
    ("_list_goal_relationships", _list_goal_relationships),
    ("_get_goal_relationship", _get_goal_relationship),
    ("_update_goal_relationship", _update_goal_relationship),
    ("_add_goal_supporting_relationship", _add_goal_supporting_relationship),
    ("_remove_goal_supporting_relationship", _remove_goal_supporting_relationship),
    ("_list_goal_stories", _list_goal_stories),
    ("_add_goal_comment", _add_goal_comment),
    ("_list_time_periods", _list_time_periods),
    ("_get_time_period", _get_time_period),
    ("_list_portfolio_custom_field_settings", _list_portfolio_custom_field_settings),
    ("_list_time_tracking_entries", _list_time_tracking_entries),
    ("_get_time_tracking_entry", _get_time_tracking_entry),
    ("_create_time_tracking_entry", _create_time_tracking_entry),
    ("_update_time_tracking_entry", _update_time_tracking_entry),
    ("_delete_time_tracking_entry", _delete_time_tracking_entry),
    ("_list_time_tracking_categories", _list_time_tracking_categories),
    ("_get_time_tracking_category", _get_time_tracking_category),
    ("_create_time_tracking_category", _create_time_tracking_category),
    ("_update_time_tracking_category", _update_time_tracking_category),
    ("_delete_time_tracking_category", _delete_time_tracking_category),
    ("_list_time_tracking_category_entries", _list_time_tracking_category_entries),
    ("_list_timesheet_approval_statuses", _list_timesheet_approval_statuses),
    ("_get_timesheet_approval_status", _get_timesheet_approval_status),
    ("_create_timesheet_approval_status", _create_timesheet_approval_status),
    ("_update_timesheet_approval_status", _update_timesheet_approval_status),
    ("_list_memberships", _list_memberships),
    ("_get_membership", _get_membership),
    ("_create_membership", _create_membership),
    ("_update_membership", _update_membership),
    ("_delete_membership", _delete_membership),
    ("_list_access_requests", _list_access_requests),
    ("_create_access_request", _create_access_request),
    ("_approve_access_request", _approve_access_request),
    ("_reject_access_request", _reject_access_request),
    ("_list_reactions", _list_reactions),
    ("_list_notifications", _list_notifications),
    ("_mark_notifications_read", _mark_notifications_read),
    ("_mark_notifications_unread", _mark_notifications_unread),
    ("_list_ooo_entries", _list_ooo_entries),
    ("_get_ooo_entry", _get_ooo_entry),
    ("_create_ooo_entry", _create_ooo_entry),
    ("_update_ooo_entry", _update_ooo_entry),
    ("_delete_ooo_entry", _delete_ooo_entry),
    ("_list_custom_types", _list_custom_types),
    ("_get_custom_type", _get_custom_type),
    ("_list_agents", _list_agents),
    ("_get_agent", _get_agent),
    ("_list_project_portfolio_settings", _list_project_portfolio_settings),
    ("_get_project_portfolio_setting", _get_project_portfolio_setting),
    ("_update_project_portfolio_setting", _update_project_portfolio_setting),
    ("_rollup_task_dates", _rollup_task_dates),
    ("_rollup_project_dates", _rollup_project_dates),
    ("_trigger_rule", _trigger_rule),
    ("_create_graph_export", _create_graph_export),
    ("_create_resource_export", _create_resource_export),
    ("_search_projects", _search_projects),
    ("_list_tables", _list_tables),
    ("_get_table", _get_table),
    ("_create_table", _create_table),
    ("_update_table", _update_table),
    ("_delete_table", _delete_table),
    ("_add_custom_field_to_table", _add_custom_field_to_table),
    ("_remove_custom_field_from_table", _remove_custom_field_from_table),
    ("_list_table_custom_field_settings", _list_table_custom_field_settings),
    ("_list_records", _list_records),
    ("_search_records", _search_records),
    ("_get_record", _get_record),
    ("_create_record", _create_record),
    ("_update_record", _update_record),
    ("_delete_record", _delete_record),
    ("_list_record_stories", _list_record_stories),
    ("_add_record_comment", _add_record_comment),
    ("_list_roles", _list_roles),
    ("_get_role", _get_role),
    ("_create_role", _create_role),
    ("_update_role", _update_role),
    ("_delete_role", _delete_role),
    ("_list_allocations", _list_allocations),
    ("_get_allocation", _get_allocation),
    ("_create_allocation", _create_allocation),
    ("_update_allocation", _update_allocation),
    ("_delete_allocation", _delete_allocation),
    ("_list_budgets", _list_budgets),
    ("_get_budget", _get_budget),
    ("_create_budget", _create_budget),
    ("_update_budget", _update_budget),
    ("_delete_budget", _delete_budget),
    ("_list_rates", _list_rates),
    ("_get_rate", _get_rate),
    ("_create_rate", _create_rate),
    ("_update_rate", _update_rate),
    ("_delete_rate", _delete_rate),
):
    setattr(AsanaAdapter, _name, _fn)
