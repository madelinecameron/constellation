"""Todoist connector adapter — pure business logic, no gRPC/proto."""

import base64
import binascii
import json
from typing import Optional
from urllib.parse import quote
from uuid import uuid4

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_URL = "https://api.todoist.com/api/v1"

_MAX_PAGE_SIZE = 200
_MAX_PAGES = 50

# Base64 output must stay under the 4 MB default gRPC message size.
_MAX_DOWNLOAD_BYTES = 2 * 1024 * 1024

# Todoist uses an **inverse** priority scale: 1 is the lowest, 4 is the most
# urgent. Also note that Todoist exposes only four levels, not five — there's
# no equivalent of `high` between `normal` and `urgent`. We collapse the four
# levels into the canonical labels:
#   1 (p4 in the Todoist UI) → none
#   2 (p3)                   → low
#   3 (p2)                   → normal
#   4 (p1)                   → urgent
_TODOIST_PRIORITY_LABELS = {1: "none", 2: "low", 3: "normal", 4: "urgent"}

_ID_MAPPING_TYPES = (
    "sections",
    "tasks",
    "comments",
    "reminders",
    "location_reminders",
    "projects",
)


def _label_priority(native_value) -> Optional[str]:
    """Map Todoist's inverse 1-4 priority to a canonical label."""
    try:
        return _TODOIST_PRIORITY_LABELS.get(int(native_value))
    except (TypeError, ValueError):
        return None


def _annotate_priority(task: dict) -> dict:
    """Attach `priority_label` to a Todoist task when `priority` is present."""
    if not isinstance(task, dict):
        return task
    if "priority" in task:
        label = _label_priority(task["priority"])
        if label:
            task["priority_label"] = label
    return task


def _scrub_workspace(workspace):
    # invite_code: workspace join secret, lets anyone holding it become a member
    return scrub.drop(workspace, ["invite_code"])


class TodoistAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_URL, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "todoist.get_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "todoist.list_projects": self._list_projects,
            "todoist.get_project": self._get_project,
            "todoist.create_project": self._create_project,
            "todoist.update_project": self._update_project,
            "todoist.archive_project": self._archive_project,
            "todoist.unarchive_project": self._unarchive_project,
            "todoist.delete_project": self._delete_project,
            "todoist.list_archived_projects": self._list_archived_projects,
            "todoist.search_projects": self._search_projects,
            "todoist.get_project_permissions": self._get_project_permissions,
            "todoist.join_project": self._join_project,
            "todoist.list_sections": self._list_sections,
            "todoist.get_section": self._get_section,
            "todoist.create_section": self._create_section,
            "todoist.update_section": self._update_section,
            "todoist.delete_section": self._delete_section,
            "todoist.archive_section": self._archive_section,
            "todoist.unarchive_section": self._unarchive_section,
            "todoist.search_sections": self._search_sections,
            "todoist.list_collaborators": self._list_collaborators,
            "todoist.list_tasks": self._list_tasks,
            "todoist.get_task": self._get_task,
            "todoist.create_task": self._create_task,
            "todoist.quick_add_task": self._quick_add_task,
            "todoist.update_task": self._update_task,
            "todoist.move_task": self._move_task,
            "todoist.complete_task": self._complete_task,
            "todoist.reopen_task": self._reopen_task,
            "todoist.delete_task": self._delete_task,
            "todoist.list_completed_tasks": self._list_completed_tasks,
            "todoist.get_productivity_stats": self._get_productivity_stats,
            "todoist.list_labels": self._list_labels,
            "todoist.get_label": self._get_label,
            "todoist.create_label": self._create_label,
            "todoist.update_label": self._update_label,
            "todoist.delete_label": self._delete_label,
            "todoist.search_labels": self._search_labels,
            "todoist.list_shared_labels": self._list_shared_labels,
            "todoist.rename_shared_label": self._rename_shared_label,
            "todoist.remove_shared_label": self._remove_shared_label,
            "todoist.list_comments": self._list_comments,
            "todoist.get_comment": self._get_comment,
            "todoist.create_comment": self._create_comment,
            "todoist.update_comment": self._update_comment,
            "todoist.delete_comment": self._delete_comment,
            "todoist.add_comment_reaction": self._add_comment_reaction,
            "todoist.remove_comment_reaction": self._remove_comment_reaction,
            "todoist.list_reminders": self._list_reminders,
            "todoist.get_reminder": self._get_reminder,
            "todoist.create_reminder": self._create_reminder,
            "todoist.update_reminder": self._update_reminder,
            "todoist.delete_reminder": self._delete_reminder,
            "todoist.list_location_reminders": self._list_location_reminders,
            "todoist.get_location_reminder": self._get_location_reminder,
            "todoist.create_location_reminder": self._create_location_reminder,
            "todoist.update_location_reminder": self._update_location_reminder,
            "todoist.delete_location_reminder": self._delete_location_reminder,
            "todoist.get_user": self._get_user,
            "todoist.update_notification_setting": self._update_notification_setting,
            "todoist.list_activities": self._list_activities,
            "todoist.list_backups": self._list_backups,
            "todoist.delete_filter": self._delete_filter,
            "todoist.translate_ids": self._translate_ids,
            "todoist.get_object_email": self._get_object_email,
            "todoist.disable_object_email": self._disable_object_email,
            "todoist.upload_file": self._upload_file,
            "todoist.delete_upload": self._delete_upload,
            "todoist.export_project_template_url": self._export_project_template_url,
            "todoist.import_template_into_project": self._import_template_into_project,
            "todoist.export_project_template_file": self._export_project_template_file,
            "todoist.import_template_file_into_project": (
                self._import_template_file_into_project
            ),
            "todoist.create_project_from_template_file": (
                self._create_project_from_template_file
            ),
            "todoist.list_folders": self._list_folders,
            "todoist.get_folder": self._get_folder,
            "todoist.create_folder": self._create_folder,
            "todoist.update_folder": self._update_folder,
            "todoist.delete_folder": self._delete_folder,
            "todoist.list_workspaces": self._list_workspaces,
            "todoist.get_workspace": self._get_workspace,
            "todoist.create_workspace": self._create_workspace,
            "todoist.update_workspace": self._update_workspace,
            "todoist.update_workspace_logo": self._update_workspace_logo,
            "todoist.delete_workspace": self._delete_workspace,
            "todoist.get_workspace_plan_details": self._get_workspace_plan_details,
            "todoist.list_workspace_users": self._list_workspace_users,
            "todoist.update_workspace_user_role": self._update_workspace_user_role,
            "todoist.remove_workspace_user": self._remove_workspace_user,
            "todoist.list_workspace_projects": self._list_workspace_projects,
            "todoist.list_workspace_invitations": self._list_workspace_invitations,
            "todoist.invite_workspace_users": self._invite_workspace_users,
            "todoist.delete_workspace_invitation": self._delete_workspace_invitation,
            "todoist.accept_workspace_invitation": self._accept_workspace_invitation,
            "todoist.reject_workspace_invitation": self._reject_workspace_invitation,
            "todoist.join_workspace": self._join_workspace,
            "todoist.list_filters": self._list_filters,
            "todoist.create_filter": self._create_filter,
            "todoist.update_filter": self._update_filter,
            "todoist.list_workspace_filters": self._list_workspace_filters,
            "todoist.create_workspace_filter": self._create_workspace_filter,
            "todoist.update_workspace_filter": self._update_workspace_filter,
            "todoist.delete_workspace_filter": self._delete_workspace_filter,
            "todoist.list_view_options": self._list_view_options,
            "todoist.set_view_option": self._set_view_option,
            "todoist.delete_view_option": self._delete_view_option,
            "todoist.list_project_view_defaults": self._list_project_view_defaults,
            "todoist.set_project_view_defaults": self._set_project_view_defaults,
            "todoist.get_user_settings": self._get_user_settings,
            "todoist.update_user_settings": self._update_user_settings,
            "todoist.update_user": self._update_user,
            "todoist.update_karma_goals": self._update_karma_goals,
            "todoist.get_user_plan_limits": self._get_user_plan_limits,
            "todoist.list_completed_info": self._list_completed_info,
            "todoist.list_live_notifications": self._list_live_notifications,
            "todoist.mark_notifications_read": self._mark_notifications_read,
            "todoist.mark_all_notifications_read": self._mark_all_notifications_read,
            "todoist.mark_notifications_unread": self._mark_notifications_unread,
            "todoist.list_collaborator_states": self._list_collaborator_states,
            "todoist.share_project": self._share_project,
            "todoist.remove_project_collaborator": self._remove_project_collaborator,
            "todoist.accept_project_invitation": self._accept_project_invitation,
            "todoist.reject_project_invitation": self._reject_project_invitation,
            "todoist.delete_project_invitation": self._delete_project_invitation,
            "todoist.change_project_role": self._change_project_role,
            "todoist.move_project": self._move_project,
            "todoist.move_project_to_workspace": self._move_project_to_workspace,
            "todoist.move_project_to_personal": self._move_project_to_personal,
            "todoist.leave_project": self._leave_project,
            "todoist.move_section": self._move_section,
            "todoist.complete_recurring_task": self._complete_recurring_task,
            "todoist.list_user_item_orders": self._list_user_item_orders,
            "todoist.update_user_item_order": self._update_user_item_order,
            "todoist.leave_workspace": self._leave_workspace,
            "todoist.resend_workspace_invitation": self._resend_workspace_invitation,
            "todoist.update_workspace_sidebar_preference": (
                self._update_workspace_sidebar_preference
            ),
            "todoist.set_workspace_default_order": self._set_workspace_default_order,
            "todoist.list_locations": self._list_locations,
            "todoist.clear_locations": self._clear_locations,
            "todoist.list_templates": self._list_templates,
            "todoist.get_template": self._get_template,
            "todoist.preview_template": self._preview_template,
            "todoist.use_template": self._use_template,
            "todoist.list_template_categories": self._list_template_categories,
            "todoist.preview_project_as_template": self._preview_project_as_template,
            "todoist.generate_template_description": (
                self._generate_template_description
            ),
            "todoist.create_user_template": self._create_user_template,
            "todoist.update_user_template": self._update_user_template,
            "todoist.preview_template_csv": self._preview_template_csv,
            "todoist.import_user_template": self._import_user_template,
            "todoist.create_project_from_template": self._create_project_from_template,
            "todoist.create_project_from_csv": self._create_project_from_csv,
            "todoist.apply_template_to_project": self._apply_template_to_project,
            "todoist.import_csv_into_project": self._import_csv_into_project,
            "todoist.download_backup": self._download_backup,
            "todoist.list_workspace_invited_emails": (
                self._list_workspace_invited_emails
            ),
            "todoist.get_usage_billing_state": self._get_usage_billing_state,
            "todoist.get_usage_billing_summary": self._get_usage_billing_summary,
            "todoist.list_usage_billing_history": self._list_usage_billing_history,
            "todoist.get_subscription_info": self._get_subscription_info,
            "todoist.set_notifications_last_read": self._set_notifications_last_read,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _headers(self, credentials: dict) -> dict:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
    ):
        http = self._http_factory()
        resp = http.request(
            method,
            path,
            headers=self._headers(credentials),
            params=params,
            json=json_body,
        )
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def _multipart(self, path: str, credentials: dict, fields: dict, file=None):
        # (None, value) parts are plain form fields; Todoist only takes multipart here
        parts: dict = {k: (None, _form_value(v)) for k, v in fields.items()}
        if file is not None:
            parts["file"] = file
        http = self._http_factory()
        resp = http.request(
            "POST",
            path,
            headers={"Authorization": self._headers(credentials)["Authorization"]},
            files=parts,
        )
        if not resp.content:
            return None
        return resp.json()

    def _paged(
        self,
        path: str,
        credentials: dict,
        params: dict,
        key: str,
        query: Optional[dict] = None,
        results_key: str = "results",
        all_pages: bool = False,
    ) -> dict:
        query = dict(query or {})
        _add_page_params(params, query)
        if all_pages and "cursor" not in query and "limit" not in query:
            return self._all_pages(path, credentials, key, query, results_key)
        data = self._request("GET", path, credentials, params=query or None)
        if isinstance(data, dict):
            return {
                key: data.get(results_key) or [],
                "next_cursor": data.get("next_cursor"),
            }
        return {key: data or []}

    def _all_pages(
        self, path: str, credentials: dict, key: str, query: dict, results_key: str
    ) -> dict:
        items: list = []
        cursor = None
        for _ in range(_MAX_PAGES):
            page_query = {**query, "limit": _MAX_PAGE_SIZE}
            if cursor:
                page_query["cursor"] = cursor
            data = self._request("GET", path, credentials, params=page_query)
            if not isinstance(data, dict):
                return {key: items + (data or []), "next_cursor": None}
            items.extend(data.get(results_key) or [])
            cursor = data.get("next_cursor")
            if not cursor:
                break
        return {key: items, "next_cursor": cursor}

    def _sync(self, credentials: dict, form: dict) -> dict:
        http = self._http_factory()
        resp = http.request(
            "POST",
            "/sync",
            headers={"Authorization": self._headers(credentials)["Authorization"]},
            data=form,
        )
        if not resp.content:
            return {}
        return resp.json() or {}

    def _sync_read(self, credentials: dict, *resource_types: str) -> dict:
        return self._sync(
            credentials,
            {"sync_token": "*", "resource_types": json.dumps(list(resource_types))},
        )

    def _sync_command(
        self, credentials: dict, command_type: str, args: dict, creates: bool = False
    ) -> Optional[str]:
        command: dict = {"type": command_type, "uuid": str(uuid4()), "args": args}
        if creates:
            command["temp_id"] = str(uuid4())
        data = self._sync(credentials, {"commands": json.dumps([command])})
        _check_sync_status(data, command["uuid"])
        if creates:
            new_id = (data.get("temp_id_mapping") or {}).get(command["temp_id"])
            return str(new_id) if new_id is not None else None
        return None

    # ── Projects ──────────────────────────────────────────────────

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("folder_id", "workspace_id"))
        return self._paged(
            "/projects", credentials, params, "projects", query, all_pages=True
        )

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._request("GET", f"/projects/{project_id}", credentials)
        return {"project": data}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict = {"name": name}
        for f in (
            "parent_id",
            "color",
            "is_favorite",
            "view_style",
            "description",
            "icon",
            "workspace_id",
        ):
            if params.get(f) is not None:
                body[f] = params[f]
        data = self._request("POST", "/projects", credentials, json_body=body)
        return {"project": data}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        body: dict = {}
        for f in (
            "name",
            "color",
            "is_favorite",
            "view_style",
            "description",
            "icon",
            "child_order",
            "is_collapsed",
            "folder_id",
        ):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_project requires at least one field"
            )
        data = self._request(
            "POST", f"/projects/{project_id}", credentials, json_body=body
        )
        return {"project": data}

    def _archive_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._request("POST", f"/projects/{project_id}/archive", credentials)
        return {"archived_project_id": str(params["project_id"]), "project": data}

    def _unarchive_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._request("POST", f"/projects/{project_id}/unarchive", credentials)
        return {"unarchived_project_id": str(params["project_id"]), "project": data}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        self._request("DELETE", f"/projects/{project_id}", credentials)
        return {"deleted_project_id": str(params["project_id"])}

    def _list_archived_projects(self, params: dict, credentials: dict) -> dict:
        return self._paged("/projects/archived", credentials, params, "projects")

    def _search_projects(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        return self._paged("/projects/search", credentials, params, "projects", query)

    def _get_project_permissions(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/projects/permissions", credentials)
        return {"permissions": data}

    def _join_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._request("POST", f"/projects/{project_id}/join", credentials)
        if isinstance(data, dict) and isinstance(data.get("tasks"), list):
            data["tasks"] = [_annotate_priority(t) for t in data["tasks"]]
        return {"joined": data}

    # ── Sections ──────────────────────────────────────────────────

    def _list_sections(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("project_id"):
            query["project_id"] = str(params["project_id"])
        if params.get("workspace_id") is not None:
            query["workspace_id"] = params["workspace_id"]
        return self._paged(
            "/sections", credentials, params, "sections", query, all_pages=True
        )

    def _get_section(self, params: dict, credentials: dict) -> dict:
        section_id = _seg(params, "section_id")
        data = self._request("GET", f"/sections/{section_id}", credentials)
        return {"section": data}

    def _create_section(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        project_id = _required(params, "project_id")
        body: dict = {"name": name, "project_id": str(project_id)}
        for f in ("order", "description"):
            if params.get(f) is not None:
                body[f] = params[f]
        data = self._request("POST", "/sections", credentials, json_body=body)
        return {"section": data}

    def _update_section(self, params: dict, credentials: dict) -> dict:
        section_id = _seg(params, "section_id")
        body = _pick(params, ("name", "section_order", "is_collapsed", "description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_section requires at least one field"
            )
        data = self._request(
            "POST", f"/sections/{section_id}", credentials, json_body=body
        )
        return {"section": data}

    def _delete_section(self, params: dict, credentials: dict) -> dict:
        section_id = _seg(params, "section_id")
        self._request("DELETE", f"/sections/{section_id}", credentials)
        return {"deleted_section_id": str(params["section_id"])}

    def _archive_section(self, params: dict, credentials: dict) -> dict:
        section_id = _seg(params, "section_id")
        data = self._request("POST", f"/sections/{section_id}/archive", credentials)
        return {"section": data}

    def _unarchive_section(self, params: dict, credentials: dict) -> dict:
        section_id = _seg(params, "section_id")
        data = self._request("POST", f"/sections/{section_id}/unarchive", credentials)
        return {"section": data}

    def _search_sections(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        query.update(_pick(params, ("project_id", "workspace_id")))
        return self._paged("/sections/search", credentials, params, "sections", query)

    # ── Collaborators ────────────────────────────────────────────

    def _list_collaborators(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        return self._paged(
            f"/projects/{project_id}/collaborators",
            credentials,
            params,
            "collaborators",
            all_pages=True,
        )

    # ── Tasks ────────────────────────────────────────────────────

    def _list_tasks(self, params: dict, credentials: dict) -> dict:
        if params.get("filter"):
            query: dict[str, str] = {"query": params["filter"]}
            if params.get("lang"):
                query["lang"] = params["lang"]
            path = "/tasks/filter"
        else:
            query = {}
            if params.get("project_id"):
                query["project_id"] = str(params["project_id"])
            if params.get("section_id"):
                query["section_id"] = str(params["section_id"])
            if params.get("parent_id"):
                query["parent_id"] = str(params["parent_id"])
            if params.get("label"):
                query["label"] = params["label"]
            if params.get("ids"):
                query["ids"] = ",".join(str(i) for i in params["ids"])
            path = "/tasks"

        result = self._paged(path, credentials, params, "tasks", query, all_pages=True)
        result["tasks"] = [_annotate_priority(t) for t in result["tasks"]]
        return result

    def _get_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        data = self._request("GET", f"/tasks/{task_id}", credentials)
        return {"task": _annotate_priority(data) if data else data}

    def _create_task(self, params: dict, credentials: dict) -> dict:
        content = _required(params, "content")
        body: dict = {"content": content}
        for field in (
            "description",
            "project_id",
            "section_id",
            "parent_id",
            "order",
            "labels",
            "priority",
            "due_string",
            "due_date",
            "due_datetime",
            "due_lang",
            "assignee_id",
            "duration",
            "duration_unit",
            "deadline_date",
        ):
            if field in params and params[field] is not None:
                body[field] = params[field]

        data = self._request("POST", "/tasks", credentials, json_body=body)
        return {"task": _annotate_priority(data) if data else data}

    def _quick_add_task(self, params: dict, credentials: dict) -> dict:
        body: dict = {"text": _required(params, "text")}
        body.update(_pick(params, ("note", "reminder", "auto_reminder", "meta")))
        data = self._request("POST", "/tasks/quick", credentials, json_body=body)
        return {"task": _annotate_priority(data) if data else data}

    def _update_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        body: dict = {}
        for field in (
            "content",
            "description",
            "labels",
            "priority",
            "due_string",
            "due_date",
            "due_datetime",
            "due_lang",
            "assignee_id",
            "duration",
            "duration_unit",
            "deadline_date",
            "child_order",
            "is_collapsed",
            "day_order",
        ):
            if field in params and params[field] is not None:
                body[field] = params[field]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one updatable field must be provided"
            )
        data = self._request("POST", f"/tasks/{task_id}", credentials, json_body=body)
        return {"task": _annotate_priority(data) if data else data}

    def _move_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        body = _pick(params, ("project_id", "section_id", "parent_id"))
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "move_task requires exactly one of project_id, section_id, parent_id",
            )
        data = self._request(
            "POST", f"/tasks/{task_id}/move", credentials, json_body=body
        )
        return {"task": _annotate_priority(data) if data else data}

    def _complete_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        if params.get("date_completed"):
            task = self._request("GET", f"/tasks/{task_id}", credentials) or {}
            if (task.get("due") or {}).get("is_recurring"):
                raise ExecutionError(
                    BAD_REQUEST,
                    "date_completed would end a recurring task for good; "
                    "use complete_recurring_task",
                )
            args = {
                "id": str(params["task_id"]),
                "date_completed": params["date_completed"],
            }
            self._sync_command(credentials, "item_complete", args)
        else:
            self._request("POST", f"/tasks/{task_id}/close", credentials)
        return {"completed_task_id": str(params["task_id"])}

    def _reopen_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        self._request("POST", f"/tasks/{task_id}/reopen", credentials)
        return {"reopened_task_id": str(params["task_id"])}

    def _delete_task(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(params, "task_id")
        self._request("DELETE", f"/tasks/{task_id}", credentials)
        return {"deleted_task_id": str(params["task_id"])}

    def _list_completed_tasks(self, params: dict, credentials: dict) -> dict:
        by = params.get("by") or "completion_date"
        if by not in ("completion_date", "due_date"):
            raise ExecutionError(BAD_REQUEST, "by must be completion_date or due_date")
        query = {
            "since": _required(params, "since"),
            "until": _required(params, "until"),
        }
        query.update(
            _pick(
                params,
                (
                    "workspace_id",
                    "project_id",
                    "section_id",
                    "parent_id",
                    "filter_query",
                    "filter_lang",
                ),
            )
        )
        result = self._paged(
            f"/tasks/completed/by_{by}",
            credentials,
            params,
            "tasks",
            query,
            results_key="items",
        )
        result["tasks"] = [_annotate_priority(t) for t in result["tasks"]]
        return result

    def _get_productivity_stats(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/tasks/completed/stats", credentials)
        return {"stats": data}

    # ── Labels ───────────────────────────────────────────────────

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        return self._paged("/labels", credentials, params, "labels", all_pages=True)

    def _get_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        data = self._request("GET", f"/labels/{label_id}", credentials)
        return {"label": data}

    def _create_label(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        body: dict = {"name": name}
        for f in ("order", "color", "is_favorite"):
            if params.get(f) is not None:
                body[f] = params[f]
        data = self._request("POST", "/labels", credentials, json_body=body)
        return {"label": data}

    def _update_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        body: dict = {}
        for f in ("name", "order", "color", "is_favorite"):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_label requires at least one field"
            )
        data = self._request("POST", f"/labels/{label_id}", credentials, json_body=body)
        return {"label": data}

    def _delete_label(self, params: dict, credentials: dict) -> dict:
        label_id = _seg(params, "label_id")
        self._request("DELETE", f"/labels/{label_id}", credentials)
        return {"deleted_label_id": str(params["label_id"])}

    def _search_labels(self, params: dict, credentials: dict) -> dict:
        query = {"query": _required(params, "query")}
        return self._paged("/labels/search", credentials, params, "labels", query)

    def _list_shared_labels(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("omit_personal",))
        return self._paged(
            "/labels/shared", credentials, params, "labels", query, all_pages=True
        )

    def _rename_shared_label(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "new_name": _required(params, "new_name"),
        }
        self._request("POST", "/labels/shared/rename", credentials, json_body=body)
        return {"renamed": body["name"], "new_name": body["new_name"]}

    def _remove_shared_label(self, params: dict, credentials: dict) -> dict:
        body = {"name": _required(params, "name")}
        self._request("POST", "/labels/shared/remove", credentials, json_body=body)
        return {"removed": body["name"]}

    # ── Comments ─────────────────────────────────────────────────

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if params.get("task_id"):
            query["task_id"] = str(params["task_id"])
        elif params.get("project_id"):
            query["project_id"] = str(params["project_id"])
        else:
            raise ExecutionError(BAD_REQUEST, "task_id or project_id is required")
        return self._paged(
            "/comments", credentials, params, "comments", query, all_pages=True
        )

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(params, "comment_id")
        data = self._request("GET", f"/comments/{comment_id}", credentials)
        return {"comment": data}

    def _create_comment(self, params: dict, credentials: dict) -> dict:
        content = _required(params, "content")
        body: dict = {"content": content}
        if params.get("task_id"):
            body["task_id"] = str(params["task_id"])
        elif params.get("project_id"):
            body["project_id"] = str(params["project_id"])
        else:
            raise ExecutionError(
                BAD_REQUEST, "create_comment requires task_id or project_id"
            )
        if params.get("attachment"):
            body["attachment"] = params["attachment"]
        if params.get("uids_to_notify"):
            body["uids_to_notify"] = params["uids_to_notify"]
        data = self._request("POST", "/comments", credentials, json_body=body)
        return {"comment": data}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(params, "comment_id")
        content = _required(params, "content")
        data = self._request(
            "POST",
            f"/comments/{comment_id}",
            credentials,
            json_body={"content": content},
        )
        return {"comment": data}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(params, "comment_id")
        self._request("DELETE", f"/comments/{comment_id}", credentials)
        return {"deleted_comment_id": str(params["comment_id"])}

    def _add_comment_reaction(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(params, "comment_id")
        body = {"reaction": _required(params, "reaction")}
        data = self._request(
            "POST", f"/comments/{comment_id}/reactions", credentials, json_body=body
        )
        return {"comment": data}

    def _remove_comment_reaction(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(params, "comment_id")
        body = {"reaction": _required(params, "reaction")}
        self._request(
            "POST",
            f"/comments/{comment_id}/reactions/remove",
            credentials,
            json_body=body,
        )
        return {
            "comment_id": str(params["comment_id"]),
            "removed_reaction": body["reaction"],
        }

    # ── Reminders ────────────────────────────────────────────────

    def _list_reminders(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("task_id",))
        return self._paged(
            "/reminders", credentials, params, "reminders", query, all_pages=True
        )

    def _get_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        data = self._request("GET", f"/reminders/{reminder_id}", credentials)
        return {"reminder": data}

    def _create_reminder(self, params: dict, credentials: dict) -> dict:
        body: dict = {"task_id": str(_required(params, "task_id"))}
        body.update(
            _pick(
                params,
                (
                    "reminder_type",
                    "minute_offset",
                    "due",
                    "service",
                    "is_urgent",
                    "notify_uid",
                ),
            )
        )
        if "minute_offset" not in body and "due" not in body:
            raise ExecutionError(
                BAD_REQUEST, "create_reminder requires minute_offset or due"
            )
        data = self._request("POST", "/reminders", credentials, json_body=body)
        return {"reminder": data}

    def _update_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        body = _pick(
            params, ("minute_offset", "due", "service", "is_urgent", "notify_uid")
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_reminder requires at least one field"
            )
        data = self._request(
            "POST", f"/reminders/{reminder_id}", credentials, json_body=body
        )
        return {"reminder": data}

    def _delete_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        self._request("DELETE", f"/reminders/{reminder_id}", credentials)
        return {"deleted_reminder_id": str(params["reminder_id"])}

    def _list_location_reminders(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("task_id",))
        return self._paged(
            "/location_reminders",
            credentials,
            params,
            "location_reminders",
            query,
            all_pages=True,
        )

    def _get_location_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        data = self._request("GET", f"/location_reminders/{reminder_id}", credentials)
        return {"location_reminder": data}

    def _create_location_reminder(self, params: dict, credentials: dict) -> dict:
        body: dict = {"task_id": str(_required(params, "task_id"))}
        for f in ("name", "loc_lat", "loc_long", "loc_trigger"):
            body[f] = _required(params, f)
        body.update(_pick(params, ("radius", "notify_uid")))
        data = self._request("POST", "/location_reminders", credentials, json_body=body)
        return {"location_reminder": data}

    def _update_location_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        body = _pick(
            params,
            ("name", "loc_lat", "loc_long", "loc_trigger", "radius", "notify_uid"),
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_location_reminder requires at least one field"
            )
        data = self._request(
            "POST", f"/location_reminders/{reminder_id}", credentials, json_body=body
        )
        return {"location_reminder": data}

    def _delete_location_reminder(self, params: dict, credentials: dict) -> dict:
        reminder_id = _seg(params, "reminder_id")
        self._request("DELETE", f"/location_reminders/{reminder_id}", credentials)
        return {"deleted_location_reminder_id": str(params["reminder_id"])}

    # ── User and account ─────────────────────────────────────────

    def _get_user(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/user", credentials)
        # token: the user's own Todoist API token
        user = scrub.drop(data, ["token"])
        if isinstance(user, dict) and isinstance(
            user.get("urgent_reminder_device"), dict
        ):
            # device_token: push token for the user's registered phone
            user["urgent_reminder_device"] = scrub.drop(
                user["urgent_reminder_device"], ["device_token"]
            )
        return {"user": user}

    def _update_notification_setting(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "notification_type": _required(params, "notification_type"),
            "service": _required(params, "service"),
        }
        body.update(_pick(params, ("dont_notify",)))
        data = self._request(
            "PUT", "/notification_setting", credentials, json_body=body
        )
        return {"notification_settings": data}

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            (
                "object_type",
                "object_id",
                "parent_project_id",
                "parent_item_id",
                "include_parent_object",
                "include_child_objects",
                "initiator_id",
                "event_type",
                "object_event_types",
                "workspace_id",
                "annotate_notes",
                "annotate_parents",
                "date_from",
                "date_to",
            ),
        )
        return self._paged("/activities", credentials, params, "events", query)

    def _list_backups(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/backups", credentials)
        return {"backups": data or []}

    def _download_backup(self, params: dict, credentials: dict) -> dict:
        file_name = _required(params, "file")
        http = self._http_factory()
        # Todoist redirects to a signed CloudFront URL; requests drops the
        # Authorization header when following it to another host.
        resp = http.request(
            "GET",
            "/backups/download",
            headers={"Authorization": self._headers(credentials)["Authorization"]},
            params={"file": file_name},
            stream=True,
        )
        declared = resp.headers.get("Content-Length")
        if declared and declared.isdigit() and int(declared) > _MAX_DOWNLOAD_BYTES:
            raise ExecutionError(
                BAD_REQUEST,
                f"backup is {declared} bytes; the limit is {_MAX_DOWNLOAD_BYTES}",
            )
        content = resp.content
        if len(content) > _MAX_DOWNLOAD_BYTES:
            raise ExecutionError(
                BAD_REQUEST, f"backup exceeds {_MAX_DOWNLOAD_BYTES} bytes"
            )
        return {
            "file": file_name,
            "content_type": resp.headers.get("Content-Type"),
            "size": len(content),
            "content_base64": base64.b64encode(content).decode("ascii"),
        }

    def _delete_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = _seg(params, "filter_id")
        self._request("DELETE", f"/filters/{filter_id}", credentials)
        return {"deleted_filter_id": str(params["filter_id"])}

    def _translate_ids(self, params: dict, credentials: dict) -> dict:
        obj_name = _required(params, "object_type")
        if obj_name not in _ID_MAPPING_TYPES:
            raise ExecutionError(BAD_REQUEST, f"unsupported object_type: {obj_name}")
        ids = _required(params, "ids")
        if not isinstance(ids, list):
            raise ExecutionError(BAD_REQUEST, "ids must be a list")
        joined = quote(",".join(str(i) for i in ids), safe=",")
        if joined in ("", ".", ".."):
            raise ExecutionError(BAD_REQUEST, f"invalid ids: {ids!r}")
        data = self._request("GET", f"/id_mappings/{obj_name}/{joined}", credentials)
        return {"mappings": data or []}

    def _get_object_email(self, params: dict, credentials: dict) -> dict:
        body = {
            "obj_type": _required(params, "obj_type"),
            "obj_id": str(_required(params, "obj_id")),
        }
        data = self._request("PUT", "/emails", credentials, json_body=body)
        return {"email": (data or {}).get("email")}

    def _disable_object_email(self, params: dict, credentials: dict) -> dict:
        query = {
            "obj_type": _required(params, "obj_type"),
            "obj_id": str(_required(params, "obj_id")),
        }
        data = self._request("DELETE", "/emails", credentials, params=query)
        return {"status": (data or {}).get("status")}

    def _upload_file(self, params: dict, credentials: dict) -> dict:
        file_name = _required(params, "file_name")
        content = _decode_file(params, "file")
        fields = _pick(params, ("project_id",))
        file = (
            file_name,
            content,
            params.get("content_type") or "application/octet-stream",
        )
        data = self._multipart("/uploads", credentials, fields, file)
        return {"upload": data}

    def _delete_upload(self, params: dict, credentials: dict) -> dict:
        file_url = _required(params, "file_url")
        self._request("DELETE", "/uploads", credentials, params={"file_url": file_url})
        return {"deleted_file_url": file_url}

    # ── Templates ────────────────────────────────────────────────

    def _export_project_template_url(self, params: dict, credentials: dict) -> dict:
        query: dict = {"project_id": str(_required(params, "project_id"))}
        query.update(_pick(params, ("use_relative_dates",)))
        data = self._request("GET", "/templates/url", credentials, params=query)
        return {"template": data}

    def _import_template_into_project(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "project_id": str(_required(params, "project_id")),
            "template_id": str(_required(params, "template_id")),
        }
        body.update(_pick(params, ("locale",)))
        data = self._request(
            "POST",
            "/templates/import_into_project_from_template_id",
            credentials,
            json_body=body,
        )
        return {"import": data}

    def _export_project_template_file(self, params: dict, credentials: dict) -> dict:
        query: dict = {"project_id": str(_required(params, "project_id"))}
        query.update(_pick(params, ("use_relative_dates",)))
        http = self._http_factory()
        resp = http.request(
            "GET",
            "/templates/file",
            headers=self._headers(credentials),
            params=query,
        )
        return {"template_csv": resp.text}

    def _import_template_file_into_project(
        self, params: dict, credentials: dict
    ) -> dict:
        fields = {"project_id": str(_required(params, "project_id"))}
        data = self._multipart(
            "/templates/import_into_project_from_file",
            credentials,
            fields,
            _template_file(params),
        )
        return {"import": data}

    def _create_project_from_template_file(
        self, params: dict, credentials: dict
    ) -> dict:
        fields: dict = {"name": _required(params, "name")}
        fields.update(_pick(params, ("workspace_id",)))
        data = self._multipart(
            "/templates/create_project_from_file",
            credentials,
            fields,
            _template_file(params),
        )
        return {"import": data}

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            ("template_type", "template_source", "locale", "query", "category_id"),
        )
        if params.get("ids"):
            ids = params["ids"]
            if not isinstance(ids, list):
                raise ExecutionError(BAD_REQUEST, "ids must be a list")
            query["ids"] = ",".join(str(i) for i in ids)
        return self._paged("/templates", credentials, params, "templates", query)

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        query = _pick(params, ("locale",))
        data = self._request(
            "GET", f"/templates/{template_id}", credentials, params=query or None
        )
        return {"template": data}

    def _preview_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        query = _pick(params, ("locale", "for_workspace", "resolve_dates"))
        data = self._request(
            "GET",
            f"/templates/{template_id}/preview",
            credentials,
            params=query or None,
        )
        return {"preview": data}

    def _use_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body = _template_destination(params)
        data = self._request(
            "POST", f"/templates/{template_id}/use", credentials, json_body=body
        )
        return {"import": data}

    def _list_template_categories(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("template_type", "locale"))
        data = self._request(
            "GET", "/templates/categories", credentials, params=query or None
        )
        return {"categories": (data or {}).get("categories") or []}

    def _preview_project_as_template(self, params: dict, credentials: dict) -> dict:
        query: dict = {"project_id": str(_required(params, "project_id"))}
        query.update(_pick(params, ("resolve_dates",)))
        data = self._request("GET", "/templates/preview", credentials, params=query)
        return {"preview": data}

    def _generate_template_description(self, params: dict, credentials: dict) -> dict:
        body = {
            k: str(v) for k, v in _pick(params, ("project_id", "template_id")).items()
        }
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "generate_template_description needs exactly one of "
                "project_id, template_id",
            )
        body.update(_pick(params, ("locale",)))
        data = self._request(
            "POST", "/templates/generate_description", credentials, json_body=body
        )
        return {"description": (data or {}).get("description")}

    def _create_user_template(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "template_type": "project",
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "project_id": str(_required(params, "project_id")),
            "color": _required(params, "color"),
        }
        body.update(_pick(params, ("for_workspace", "content")))
        data = self._request("POST", "/templates/user", credentials, json_body=body)
        return {"template": data}

    def _update_user_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(params, "template_id")
        body = _pick(
            params,
            (
                "name",
                "description",
                "color",
                "shared_with_workspace_members",
                "content",
            ),
        )
        for f in ("project_id", "workspace_id"):
            if params.get(f) is not None:
                body[f] = str(params[f])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_user_template requires at least one field"
            )
        if "project_id" in body and "content" in body:
            raise ExecutionError(BAD_REQUEST, "set project_id or content, not both")
        data = self._request(
            "PUT", f"/templates/user/{template_id}", credentials, json_body=body
        )
        return {"template": data}

    def _preview_template_csv(self, params: dict, credentials: dict) -> dict:
        fields = _pick(params, ("resolve_dates",))
        file_name = params.get("file_name") or "template.csv"
        data = self._multipart(
            "/templates/user/preview",
            credentials,
            fields,
            _template_file(params, file_name),
        )
        return {"preview": data}

    def _import_user_template(self, params: dict, credentials: dict) -> dict:
        fields: dict = {
            "template_type": "project",
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "color": _required(params, "color"),
        }
        staged = params.get("uploaded_file_name")
        if bool(staged) == bool(params.get("template_csv")):
            raise ExecutionError(
                BAD_REQUEST,
                "import_user_template needs exactly one of "
                "template_csv, uploaded_file_name",
            )
        file = None
        if staged:
            fields["uploaded_file_name"] = staged
        else:
            file = _template_file(params)
        data = self._multipart("/templates/user/import", credentials, fields, file)
        return {"template": data}

    def _create_project_from_template(self, params: dict, credentials: dict) -> dict:
        body: dict = {"template_id": str(_required(params, "template_id"))}
        body.update(_pick(params, ("name",)))
        body.update(_template_destination(params))
        data = self._request(
            "POST", "/projects/from_template", credentials, json_body=body
        )
        return {"import": data}

    def _create_project_from_csv(self, params: dict, credentials: dict) -> dict:
        fields: dict = {"name": _required(params, "name")}
        fields.update(_pick(params, ("workspace_id",)))
        data = self._multipart(
            "/projects/import", credentials, fields, _template_file(params)
        )
        return {"import": data}

    def _apply_template_to_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        body: dict = {"template_id": str(_required(params, "template_id"))}
        body.update(_pick(params, ("locale",)))
        data = self._request(
            "POST",
            f"/projects/{project_id}/import_template",
            credentials,
            json_body=body,
        )
        return {"import": data}

    def _import_csv_into_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._multipart(
            f"/projects/{project_id}/import", credentials, {}, _template_file(params)
        )
        return {"import": data}

    # ── Folders ──────────────────────────────────────────────────

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        query = {"workspace_id": _required(params, "workspace_id")}
        return self._paged(
            "/folders", credentials, params, "folders", query, all_pages=True
        )

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _seg(params, "folder_id")
        data = self._request("GET", f"/folders/{folder_id}", credentials)
        return {"folder": data}

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "name": _required(params, "name"),
            "workspace_id": _required(params, "workspace_id"),
        }
        body.update(_pick(params, ("default_order", "child_order")))
        data = self._request("POST", "/folders", credentials, json_body=body)
        return {"folder": data}

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _seg(params, "folder_id")
        body = _pick(params, ("name", "default_order"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_folder requires at least one field"
            )
        data = self._request(
            "POST", f"/folders/{folder_id}", credentials, json_body=body
        )
        return {"folder": data}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _seg(params, "folder_id")
        self._request("DELETE", f"/folders/{folder_id}", credentials)
        return {"deleted_folder_id": str(params["folder_id"])}

    # ── Workspaces ───────────────────────────────────────────────

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/workspaces", credentials)
        return {"workspaces": [_scrub_workspace(w) for w in (data or [])]}

    def _get_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        data = self._request("GET", f"/workspaces/{workspace_id}", credentials)
        return {"workspace": _scrub_workspace(data)}

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        body: dict = {"name": _required(params, "name")}
        body.update(_pick(params, _WORKSPACE_FIELDS))
        data = self._request("POST", "/workspaces", credentials, json_body=body)
        return {"workspace": _scrub_workspace(data)}

    def _update_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        body = _pick(params, ("name",) + _WORKSPACE_FIELDS + ("is_collapsed",))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_workspace requires at least one field"
            )
        data = self._request(
            "POST", f"/workspaces/{workspace_id}", credentials, json_body=body
        )
        return {"workspace": _scrub_workspace(data)}

    def _update_workspace_logo(self, params: dict, credentials: dict) -> dict:
        fields: dict = {"workspace_id": _required(params, "workspace_id")}
        remove = bool(params.get("delete"))
        if remove == bool(params.get("file")):
            raise ExecutionError(
                BAD_REQUEST, "update_workspace_logo needs exactly one of file, delete"
            )
        file = None
        if remove:
            fields["delete"] = True
        else:
            file = (
                _required(params, "file_name"),
                _decode_file(params, "file"),
                params.get("content_type") or "application/octet-stream",
            )
        data = self._multipart("/workspaces/logo", credentials, fields, file)
        return {"workspace": _scrub_workspace(data)}

    def _delete_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        self._request("DELETE", f"/workspaces/{workspace_id}", credentials)
        return {"deleted_workspace_id": str(params["workspace_id"])}

    def _get_workspace_plan_details(self, params: dict, credentials: dict) -> dict:
        query = {"workspace_id": _required(params, "workspace_id")}
        data = self._request(
            "GET", "/workspaces/plan_details", credentials, params=query
        )
        return {"plan_details": data}

    def _list_workspace_users(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("workspace_id", "sort"))
        return self._paged(
            "/workspaces/users",
            credentials,
            params,
            "workspace_users",
            query,
            results_key="workspace_users",
        )

    def _update_workspace_user_role(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        user_id = _seg(params, "user_id")
        body = {"role": _required(params, "role")}
        data = self._request(
            "POST",
            f"/workspaces/{workspace_id}/users/{user_id}",
            credentials,
            json_body=body,
        )
        return {"workspace_user": data}

    def _remove_workspace_user(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        user_id = _seg(params, "user_id")
        self._request(
            "DELETE", f"/workspaces/{workspace_id}/users/{user_id}", credentials
        )
        return {
            "workspace_id": str(params["workspace_id"]),
            "removed_user_id": str(params["user_id"]),
        }

    def _list_workspace_projects(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        state = params.get("state") or "active"
        if state not in ("active", "archived"):
            raise ExecutionError(BAD_REQUEST, "state must be active or archived")
        return self._paged(
            f"/workspaces/{workspace_id}/projects/{state}",
            credentials,
            params,
            "projects",
            results_key="workspace_projects",
        )

    def _list_workspace_invitations(self, params: dict, credentials: dict) -> dict:
        query = {"workspace_id": _required(params, "workspace_id")}
        data = self._request(
            "GET", "/workspaces/invitations/all", credentials, params=query
        )
        return {"invitations": data or []}

    def _list_workspace_invited_emails(self, params: dict, credentials: dict) -> dict:
        query = {"workspace_id": _required(params, "workspace_id")}
        data = self._request(
            "GET", "/workspaces/invitations", credentials, params=query
        )
        return {"emails": data or []}

    def _invite_workspace_users(self, params: dict, credentials: dict) -> dict:
        workspace_id = _seg(params, "workspace_id")
        emails = _required(params, "email_list")
        if not isinstance(emails, list):
            raise ExecutionError(BAD_REQUEST, "email_list must be a list")
        body: dict = {"email_list": emails}
        body.update(_pick(params, ("role",)))
        data = self._request(
            "POST",
            f"/workspaces/{workspace_id}/users/invite",
            credentials,
            json_body=body,
        )
        return {"invited_emails": (data or {}).get("invited_emails", [])}

    def _delete_workspace_invitation(self, params: dict, credentials: dict) -> dict:
        body = {
            "workspace_id": _required(params, "workspace_id"),
            "user_email": _required(params, "user_email"),
        }
        data = self._request(
            "POST", "/workspaces/invitations/delete", credentials, json_body=body
        )
        return {"invitation": data}

    def _accept_workspace_invitation(self, params: dict, credentials: dict) -> dict:
        invite_code = _seg(params, "invite_code")
        data = self._request(
            "PUT", f"/workspaces/invitations/{invite_code}/accept", credentials
        )
        return {"invitation": data}

    def _reject_workspace_invitation(self, params: dict, credentials: dict) -> dict:
        invite_code = _seg(params, "invite_code")
        data = self._request(
            "PUT", f"/workspaces/invitations/{invite_code}/reject", credentials
        )
        return {"invitation": data}

    def _join_workspace(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("invite_code", "workspace_id"))
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "join_workspace requires exactly one of invite_code, workspace_id",
            )
        data = self._request("POST", "/workspaces/join", credentials, json_body=body)
        return {"workspace_user": data}

    # ── Saved filters (Sync) ─────────────────────────────────────

    def _list_filters(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "filters")
        return {"filters": _live(data.get("filters"))}

    def _create_filter(self, params: dict, credentials: dict) -> dict:
        args: dict = {
            "name": _required(params, "name"),
            "query": _required(params, "query"),
        }
        args.update(_pick(params, _FILTER_FIELDS))
        new_id = self._sync_command(credentials, "filter_add", args, creates=True)
        return {"filter_id": new_id}

    def _update_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = str(_required(params, "filter_id"))
        args = _pick(params, ("name", "query") + _FILTER_FIELDS)
        if not args:
            raise ExecutionError(
                BAD_REQUEST, "update_filter requires at least one field"
            )
        self._sync_command(credentials, "filter_update", {"id": filter_id, **args})
        return {"updated_filter_id": filter_id}

    def _list_workspace_filters(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "workspace_filters")
        filters = _live(data.get("workspace_filters"))
        if params.get("workspace_id") is not None:
            wanted = str(params["workspace_id"])
            filters = [f for f in filters if str(f.get("workspace_id")) == wanted]
        return {"workspace_filters": filters}

    def _create_workspace_filter(self, params: dict, credentials: dict) -> dict:
        args: dict = {
            "workspace_id": str(_required(params, "workspace_id")),
            "name": _required(params, "name"),
            "query": _required(params, "query"),
        }
        args.update(_pick(params, ("description", "color", "item_order", "order_key")))
        new_id = self._sync_command(
            credentials, "workspace_filter_add", args, creates=True
        )
        return {"workspace_filter_id": new_id}

    def _update_workspace_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = str(_required(params, "workspace_filter_id"))
        args = _pick(params, ("name", "query") + _FILTER_FIELDS)
        if not args:
            raise ExecutionError(
                BAD_REQUEST, "update_workspace_filter requires at least one field"
            )
        self._sync_command(
            credentials, "workspace_filter_update", {"id": filter_id, **args}
        )
        return {"updated_workspace_filter_id": filter_id}

    def _delete_workspace_filter(self, params: dict, credentials: dict) -> dict:
        filter_id = str(_required(params, "workspace_filter_id"))
        self._sync_command(credentials, "workspace_filter_delete", {"id": filter_id})
        return {"deleted_workspace_filter_id": filter_id}

    # ── View options (Sync) ──────────────────────────────────────

    def _list_view_options(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "view_options")
        return {"view_options": _live(data.get("view_options"))}

    def _set_view_option(self, params: dict, credentials: dict) -> dict:
        args = _view_target(params)
        args.update(_pick(params, _VIEW_OPTION_FIELDS + ("deadline",)))
        self._sync_command(credentials, "view_options_set", args)
        return {"view_option": args}

    def _delete_view_option(self, params: dict, credentials: dict) -> dict:
        args = _view_target(params)
        self._sync_command(credentials, "view_options_delete", args)
        return {"deleted_view_option": args}

    def _list_project_view_defaults(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "project_view_options_defaults")
        defaults = _live(data.get("project_view_options_defaults"))
        if params.get("project_id"):
            wanted = str(params["project_id"])
            defaults = [d for d in defaults if str(d.get("project_id")) == wanted]
        return {"project_view_defaults": defaults}

    def _set_project_view_defaults(self, params: dict, credentials: dict) -> dict:
        args: dict = {"project_id": str(_required(params, "project_id"))}
        fields = _pick(params, _VIEW_OPTION_FIELDS)
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "set_project_view_defaults requires at least one field"
            )
        args.update(fields)
        self._sync_command(credentials, "project_view_options_defaults_set", args)
        return {"project_view_defaults": args}

    # ── User settings (Sync) ─────────────────────────────────────

    def _get_user_settings(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "user_settings")
        return {"settings": data.get("user_settings")}

    def _update_user_settings(self, params: dict, credentials: dict) -> dict:
        args = _pick(params, _USER_SETTINGS_FIELDS)
        if not args:
            raise ExecutionError(
                BAD_REQUEST, "update_user_settings requires at least one field"
            )
        self._sync_command(credentials, "user_settings_update", args)
        return {"updated_settings": args}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        args = _pick(params, _USER_FIELDS)
        if not args:
            raise ExecutionError(BAD_REQUEST, "update_user requires at least one field")
        self._sync_command(credentials, "user_update", args)
        return {"updated_user": args}

    def _update_karma_goals(self, params: dict, credentials: dict) -> dict:
        args = _pick(params, ("daily_goal", "weekly_goal", "ignore_days"))
        for flag in ("vacation_mode", "karma_disabled"):
            if params.get(flag) is not None:
                args[flag] = 1 if params[flag] else 0
        if not args:
            raise ExecutionError(
                BAD_REQUEST, "update_karma_goals requires at least one field"
            )
        self._sync_command(credentials, "update_goals", args)
        return {"updated_goals": args}

    def _get_user_plan_limits(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "user_plan_limits")
        return {"plan_limits": data.get("user_plan_limits")}

    def _list_completed_info(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "completed_info")
        return {"completed_info": data.get("completed_info") or []}

    # ── Live notifications (Sync) ────────────────────────────────

    def _list_live_notifications(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "live_notifications")
        notifications = _live(data.get("live_notifications"))
        if params.get("unread_only"):
            notifications = [n for n in notifications if n.get("is_unread")]
        return {
            # invitation_secret: lets the holder accept or reject a project invite
            "notifications": [
                scrub.drop(n, ["invitation_secret"]) for n in notifications
            ],
            "last_read_id": data.get("live_notifications_last_read_id"),
        }

    def _mark_notifications_read(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "notification_ids")
        self._sync_command(credentials, "live_notifications_mark_read", {"ids": ids})
        return {"read_notification_ids": ids}

    def _mark_all_notifications_read(self, params: dict, credentials: dict) -> dict:
        self._sync_command(credentials, "live_notifications_mark_read_all", {})
        return {"all_notifications_read": True}

    def _mark_notifications_unread(self, params: dict, credentials: dict) -> dict:
        ids = _id_list(params, "notification_ids")
        self._sync_command(credentials, "live_notifications_mark_unread", {"ids": ids})
        return {"unread_notification_ids": ids}

    def _set_notifications_last_read(self, params: dict, credentials: dict) -> dict:
        notification_id = str(_required(params, "notification_id"))
        self._sync_command(
            credentials, "live_notifications_set_last_read", {"id": notification_id}
        )
        return {"last_read_id": notification_id}

    # ── Sharing (Sync) ───────────────────────────────────────────

    def _list_collaborator_states(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "collaborators")
        states = data.get("collaborator_states") or []
        if params.get("project_id"):
            wanted = str(params["project_id"])
            states = [s for s in states if str(s.get("project_id")) == wanted]
        return {
            "collaborators": data.get("collaborators") or [],
            "collaborator_states": states,
        }

    def _share_project(self, params: dict, credentials: dict) -> dict:
        args: dict = {
            "project_id": str(_required(params, "project_id")),
            "email": _required(params, "email"),
        }
        args.update(_pick(params, ("role",)))
        self._sync_command(credentials, "share_project", args)
        return {"shared_project_id": args["project_id"], "email": args["email"]}

    def _remove_project_collaborator(self, params: dict, credentials: dict) -> dict:
        args = {
            "project_id": str(_required(params, "project_id")),
            "email": _required(params, "email"),
        }
        self._sync_command(credentials, "delete_collaborator", args)
        return {"project_id": args["project_id"], "removed_email": args["email"]}

    def _invitation_from_notification(self, params: dict, credentials: dict) -> dict:
        notification_id = str(_required(params, "notification_id"))
        data = self._sync_read(credentials, "live_notifications")
        for n in data.get("live_notifications") or []:
            if str(n.get("id")) == notification_id:
                if not n.get("invitation_id") or not n.get("invitation_secret"):
                    raise ExecutionError(
                        BAD_REQUEST,
                        f"notification {notification_id} is not a pending invitation",
                    )
                return {
                    "invitation_id": str(n["invitation_id"]),
                    "invitation_secret": n["invitation_secret"],
                }
        raise ExecutionError(NOT_FOUND, f"notification {notification_id} not found")

    def _accept_project_invitation(self, params: dict, credentials: dict) -> dict:
        args = self._invitation_from_notification(params, credentials)
        self._sync_command(credentials, "accept_invitation", args)
        return {"accepted_invitation_id": args["invitation_id"]}

    def _reject_project_invitation(self, params: dict, credentials: dict) -> dict:
        args = self._invitation_from_notification(params, credentials)
        self._sync_command(credentials, "reject_invitation", args)
        return {"rejected_invitation_id": args["invitation_id"]}

    def _delete_project_invitation(self, params: dict, credentials: dict) -> dict:
        invitation_id = str(_required(params, "invitation_id"))
        self._sync_command(
            credentials, "delete_invitation", {"invitation_id": invitation_id}
        )
        return {"deleted_invitation_id": invitation_id}

    def _change_project_role(self, params: dict, credentials: dict) -> dict:
        args = {
            "id": str(_required(params, "project_id")),
            "user_id": _int(params, "user_id"),
            "role": _required(params, "role"),
        }
        self._sync_command(credentials, "project_change_role", args)
        return {
            "project_id": args["id"],
            "user_id": args["user_id"],
            "role": args["role"],
        }

    # ── Project, section, label, and task ordering (Sync) ────────

    def _move_project(self, params: dict, credentials: dict) -> dict:
        project_id = str(_required(params, "project_id"))
        parent_id = params.get("parent_id") or None
        args = {"id": project_id, "parent_id": str(parent_id) if parent_id else None}
        self._sync_command(credentials, "project_move", args)
        return {"moved_project_id": project_id, "parent_id": args["parent_id"]}

    def _move_project_to_workspace(self, params: dict, credentials: dict) -> dict:
        args: dict = {
            "project_id": str(_required(params, "project_id")),
            "workspace_id": str(_required(params, "workspace_id")),
        }
        args.update(_pick(params, ("is_invite_only",)))
        if params.get("folder_id") is not None:
            args["folder_id"] = str(params["folder_id"])
        self._sync_command(credentials, "project_move_to_workspace", args)
        return {
            "moved_project_id": args["project_id"],
            "workspace_id": args["workspace_id"],
        }

    def _move_project_to_personal(self, params: dict, credentials: dict) -> dict:
        project_id = str(_required(params, "project_id"))
        self._sync_command(
            credentials, "project_move_to_personal", {"project_id": project_id}
        )
        return {"moved_project_id": project_id}

    def _leave_project(self, params: dict, credentials: dict) -> dict:
        project_id = str(_required(params, "project_id"))
        self._sync_command(credentials, "project_leave", {"project_id": project_id})
        return {"left_project_id": project_id}

    def _move_section(self, params: dict, credentials: dict) -> dict:
        args = {
            "id": str(_required(params, "section_id")),
            "project_id": str(_required(params, "project_id")),
        }
        self._sync_command(credentials, "section_move", args)
        return {"moved_section_id": args["id"], "project_id": args["project_id"]}

    def _complete_recurring_task(self, params: dict, credentials: dict) -> dict:
        task_id = str(_required(params, "task_id"))
        args: dict = {"id": task_id, "is_forward": 1}
        due = _pick(params, ("due_string", "due_date", "due_lang"))
        if "due_string" in due and "due_date" in due:
            raise ExecutionError(BAD_REQUEST, "set due_string or due_date, not both")
        if due:
            args["due"] = {
                {"due_string": "string", "due_date": "date", "due_lang": "lang"}[k]: v
                for k, v in due.items()
            }
        if params.get("reset_subtasks"):
            args["reset_subtasks"] = 1
        self._sync_command(credentials, "item_update_date_complete", args)
        return {"completed_task_id": task_id}

    def _list_user_item_orders(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "user_item_orders")
        return {"user_item_orders": data.get("user_item_orders") or []}

    def _update_user_item_order(self, params: dict, credentials: dict) -> dict:
        task_id = str(_required(params, "task_id"))
        clear = bool(params.get("clear"))
        if clear == bool(params.get("order_key")):
            raise ExecutionError(
                BAD_REQUEST,
                "update_user_item_order needs exactly one of order_key, clear",
            )
        args = {
            "item_id": task_id,
            "scope": "day",
            "order_key": None if clear else params["order_key"],
        }
        self._sync_command(credentials, "user_item_order_update", args)
        return {"task_id": args["item_id"], "order_key": args["order_key"]}

    # ── Workspace extras (Sync) ──────────────────────────────────

    def _leave_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_id = str(_required(params, "workspace_id"))
        self._sync_command(credentials, "workspace_leave", {"id": workspace_id})
        return {"left_workspace_id": workspace_id}

    def _resend_workspace_invitation(self, params: dict, credentials: dict) -> dict:
        args = {
            "id": str(_required(params, "workspace_id")),
            "email": _required(params, "email"),
        }
        self._sync_command(credentials, "workspace_resend_invite", args)
        return {"workspace_id": args["id"], "resent_email": args["email"]}

    def _update_workspace_sidebar_preference(
        self, params: dict, credentials: dict
    ) -> dict:
        args = {
            "workspace_id": str(_required(params, "workspace_id")),
            "sidebar_preference": _required(params, "sidebar_preference"),
        }
        self._sync_command(
            credentials, "workspace_update_user_sidebar_preference", args
        )
        return args

    def _set_workspace_default_order(self, params: dict, credentials: dict) -> dict:
        workspace_id = str(_required(params, "workspace_id"))
        if not params.get("projects") and not params.get("folders"):
            raise ExecutionError(
                BAD_REQUEST, "set_workspace_default_order requires projects or folders"
            )
        args = {
            "workspace_id": workspace_id,
            "projects": _order_list(params, "projects", "default_order", True),
            "folders": _order_list(params, "folders", "default_order", True),
        }
        self._sync_command(credentials, "workspace_set_default_project_ordering", args)
        return {
            "workspace_id": workspace_id,
            "reordered_project_ids": [p["id"] for p in args["projects"]],
            "reordered_folder_ids": [f["id"] for f in args["folders"]],
        }

    # ── Locations (Sync) ─────────────────────────────────────────

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        data = self._sync_read(credentials, "locations")
        return {"locations": data.get("locations") or []}

    def _clear_locations(self, params: dict, credentials: dict) -> dict:
        self._sync_command(credentials, "clear_locations", {})
        return {"cleared_locations": True}

    # ── Billing (read-only) ──────────────────────────────────────

    def _get_usage_billing_state(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("product",))
        data = self._request(
            "GET", "/usage_billing/state", credentials, params=query or None
        )
        return {"state": data}

    def _get_usage_billing_summary(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("product", "category", "since", "until", "group_by"))
        data = self._request(
            "GET", "/usage_billing/usage_summary", credentials, params=query or None
        )
        return {"summary": data}

    def _list_usage_billing_history(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("product",))
        if params.get("types"):
            types = params["types"]
            if not isinstance(types, list):
                raise ExecutionError(BAD_REQUEST, "types must be a list")
            query["types"] = ",".join(types)
        return self._paged(
            "/usage_billing/history",
            credentials,
            params,
            "entries",
            query,
            results_key="entries",
        )

    def _get_subscription_info(self, params: dict, credentials: dict) -> dict:
        data = self._request("POST", "/payments/get_subscription_info", credentials)
        # Portal URLs are one-time Stripe sessions that can change the plan
        # and payment method.
        return {
            "subscription": scrub.drop(
                data, ["billing_portal_url", "billing_portal_switch_to_annual_url"]
            )
        }


_WORKSPACE_FIELDS = (
    "description",
    "is_link_sharing_enabled",
    "is_guest_allowed",
    "domain_name",
    "domain_discovery",
    "restrict_email_domains",
)


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str):
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(params: dict, name: str) -> str:
    text = str(_required(params, name))
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment for {name}: {text!r}")
    return quote(text, safe="")


def _pick(params: dict, fields) -> dict:
    return {f: params[f] for f in fields if params.get(f) is not None}


def _decode_file(params: dict, name: str) -> bytes:
    try:
        return base64.b64decode(_required(params, name), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ExecutionError(BAD_REQUEST, f"{name} must be base64-encoded") from exc


def _template_file(params: dict, file_name: str = "template.csv") -> tuple:
    csv_text = _required(params, "template_csv")
    return (file_name, csv_text.encode("utf-8"), "text/csv")


def _template_destination(params: dict) -> dict:
    body = _pick(params, ("locale",))
    for f in ("workspace_id", "folder_id"):
        if params.get(f) is not None:
            body[f] = str(params[f])
    if "folder_id" in body and "workspace_id" not in body:
        raise ExecutionError(BAD_REQUEST, "folder_id requires workspace_id")
    return body


def _form_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _add_page_params(params: dict, query: dict) -> None:
    if params.get("cursor"):
        query["cursor"] = params["cursor"]
    if params.get("limit") is not None:
        query["limit"] = params["limit"]


_FILTER_FIELDS = ("description", "color", "item_order", "order_key", "is_favorite")

_VIEW_OPTION_FIELDS = (
    "view_mode",
    "grouped_by",
    "sorted_by",
    "sort_order",
    "show_completed_tasks",
    "filtered_by",
    "calendar_settings",
)

_VIEW_TYPES_WITH_OBJECT = ("project", "label", "filter", "workspace_filter")

_USER_SETTINGS_FIELDS = (
    "reminder_push",
    "reminder_desktop",
    "reminder_email",
    "completed_sound_desktop",
    "completed_sound_mobile",
)

_USER_FIELDS = (
    "full_name",
    "timezone",
    "start_page",
    "start_day",
    "next_week",
    "time_format",
    "date_format",
    "sort_order",
    "auto_reminder",
    "theme",
    "weekend_start_day",
)

_SYNC_ERROR_CODES = {
    401: INVALID_TOKEN,
    403: INVALID_TOKEN,
    404: NOT_FOUND,
    429: RATE_LIMITED,
}


def _check_sync_status(data: dict, command_uuid: str) -> None:
    status = (data.get("sync_status") or {}).get(command_uuid)
    if status == "ok":
        return
    if not isinstance(status, dict):
        raise ExecutionError(UPSTREAM_ERROR, "sync command returned no status")
    http_code = status.get("http_code") or 400
    code = _SYNC_ERROR_CODES.get(
        http_code, UPSTREAM_ERROR if http_code >= 500 else BAD_REQUEST
    )
    message = status.get("error") or "sync command failed"
    if status.get("error_tag"):
        message = f"{status['error_tag']}: {message}"
    explanation = (status.get("error_extra") or {}).get("explanation")
    if explanation:
        message = f"{message} ({explanation})"
    raise ExecutionError(
        code, message, retryable=code in (RATE_LIMITED, UPSTREAM_ERROR)
    )


def _live(objects) -> list:
    return [o for o in (objects or []) if not o.get("is_deleted")]


def _int(params: dict, name: str) -> int:
    value = _required(params, name)
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")


def _id_list(params: dict, name: str) -> list:
    ids = _required(params, name)
    if not isinstance(ids, list) or not ids:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
    return [str(i) for i in ids]


def _order_list(
    params: dict, name: str, order_field: str, optional: bool = False
) -> list:
    entries = params.get(name) if optional else _required(params, name)
    if optional and not entries:
        return []
    if not isinstance(entries, list) or not entries:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
    out = []
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or entry.get("id") in (None, "")
            or entry.get(order_field) is None
        ):
            raise ExecutionError(
                BAD_REQUEST, f"each {name} entry needs id and {order_field}"
            )
        out.append({"id": str(entry["id"]), order_field: entry[order_field]})
    return out


def _view_target(params: dict) -> dict:
    view_type = _required(params, "view_type")
    args: dict = {"view_type": view_type}
    if view_type in _VIEW_TYPES_WITH_OBJECT:
        args["object_id"] = str(_required(params, "object_id"))
    return args
