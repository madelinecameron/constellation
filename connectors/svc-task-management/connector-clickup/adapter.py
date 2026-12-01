"""ClickUp connector adapter — pure business logic, no gRPC/proto.

ClickUp REST API v2, plus the public v3 API for Docs, Chat, ACLs, attachments,
audit logs, task moves and per-user time estimates. Auth: OAuth2 bearer
(`Authorization: Bearer <token>`) or Personal Access Token
(`Authorization: <token>` — no prefix). Both surfaces use the same endpoints;
the only difference is the header.

Hierarchy: workspace (team) > space > folder > list > task. Lists can also be
"folderless" — created directly inside a space.

Docs: https://clickup.com/api
"""

import base64
import binascii
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    scrub,
    probe_verify,
)

API_BASE = "https://api.clickup.com/api/v2"
API_V3_BASE = "https://api.clickup.com/api/v3"

_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_MAX_ESTIMATES = 10

_PRIORITY_LABELS = {1: "urgent", 2: "high", 3: "normal", 4: "low"}


def _label_priority(native_value) -> Any:
    """Map ClickUp's 1=urgent → 4=low priority to a canonical label.

    ClickUp returns `priority` as either an integer 1-4 or a nested object like
    ``{"id": "1", "priority": "urgent", "color": "#..."}``. We accept both
    shapes and fall back to ``None`` when the value is missing or out of range.
    """
    if isinstance(native_value, dict):
        native_value = native_value.get("id") or native_value.get("priority")
    try:
        return _PRIORITY_LABELS.get(int(native_value))
    except (TypeError, ValueError):
        return None


def _annotate_priority(task: dict) -> dict:
    """Attach ``priority_label`` to a ClickUp task dict when a priority is set.

    Tasks without a priority (or with an unrecognised value) are returned
    unchanged so we don't leak a misleading label."""
    if not isinstance(task, dict):
        return task
    label = _label_priority(task.get("priority"))
    if label:
        task["priority_label"] = label
    return task


class ClickUpAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "clickup.get_authorized_user", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "clickup.get_authorized_user": self._get_authorized_user,
            "clickup.list_workspaces": self._list_workspaces,
            "clickup.list_workspace_members": self._list_workspace_members,
            "clickup.list_spaces": self._list_spaces,
            "clickup.create_space": self._create_space,
            "clickup.update_space": self._update_space,
            "clickup.delete_space": self._delete_space,
            "clickup.list_folders": self._list_folders,
            "clickup.create_folder": self._create_folder,
            "clickup.update_folder": self._update_folder,
            "clickup.delete_folder": self._delete_folder,
            "clickup.list_lists": self._list_lists,
            "clickup.create_list": self._create_list,
            "clickup.create_folderless_list": self._create_folderless_list,
            "clickup.update_list": self._update_list,
            "clickup.delete_list": self._delete_list,
            "clickup.list_tasks": self._list_tasks,
            "clickup.list_filtered_team_tasks": self._list_filtered_team_tasks,
            "clickup.get_task": self._get_task,
            "clickup.create_task": self._create_task,
            "clickup.update_task": self._update_task,
            "clickup.delete_task": self._delete_task,
            "clickup.add_assignee": self._add_assignee,
            "clickup.remove_assignee": self._remove_assignee,
            "clickup.add_watcher": self._add_watcher,
            "clickup.remove_watcher": self._remove_watcher,
            "clickup.add_dependency": self._add_dependency,
            "clickup.delete_dependency": self._delete_dependency,
            "clickup.add_task_link": self._add_task_link,
            "clickup.delete_task_link": self._delete_task_link,
            "clickup.add_tag_to_task": self._add_tag_to_task,
            "clickup.remove_tag_from_task": self._remove_tag_from_task,
            "clickup.list_comments": self._list_comments,
            "clickup.add_comment": self._add_comment,
            "clickup.update_comment": self._update_comment,
            "clickup.delete_comment": self._delete_comment,
            "clickup.list_list_comments": self._list_list_comments,
            "clickup.add_list_comment": self._add_list_comment,
            "clickup.list_checklists": self._list_checklists,
            "clickup.create_checklist": self._create_checklist,
            "clickup.update_checklist": self._update_checklist,
            "clickup.delete_checklist": self._delete_checklist,
            "clickup.create_checklist_item": self._create_checklist_item,
            "clickup.update_checklist_item": self._update_checklist_item,
            "clickup.delete_checklist_item": self._delete_checklist_item,
            "clickup.list_accessible_custom_fields": self._list_accessible_custom_fields,
            "clickup.set_custom_field_value": self._set_custom_field_value,
            "clickup.remove_custom_field_value": self._remove_custom_field_value,
            "clickup.create_attachment": self._create_attachment,
            "clickup.list_space_tags": self._list_space_tags,
            "clickup.create_space_tag": self._create_space_tag,
            "clickup.edit_space_tag": self._edit_space_tag,
            "clickup.delete_space_tag": self._delete_space_tag,
            "clickup.list_time_entries": self._list_time_entries,
            "clickup.create_time_entry": self._create_time_entry,
            "clickup.list_goals": self._list_goals,
            "clickup.create_goal": self._create_goal,
            "clickup.list_views": self._list_views,
            "clickup.list_webhooks": self._list_webhooks,
            "clickup.create_webhook": self._create_webhook,
            "clickup.delete_webhook": self._delete_webhook,
            "clickup.get_space": self._get_space,
            "clickup.get_folder": self._get_folder,
            "clickup.move_folder": self._move_folder,
            "clickup.get_list": self._get_list,
            "clickup.add_task_to_list": self._add_task_to_list,
            "clickup.remove_task_from_list": self._remove_task_from_list,
            "clickup.get_shared_hierarchy": self._get_shared_hierarchy,
            "clickup.list_task_members": self._list_task_members,
            "clickup.list_list_members": self._list_list_members,
            "clickup.list_task_templates": self._list_task_templates,
            "clickup.list_list_templates": self._list_list_templates,
            "clickup.list_folder_templates": self._list_folder_templates,
            "clickup.create_task_from_template": self._create_task_from_template,
            "clickup.create_list_from_template": self._create_list_from_template,
            "clickup.create_folder_from_template": self._create_folder_from_template,
            "clickup.merge_tasks": self._merge_tasks,
            "clickup.get_task_time_in_status": self._get_task_time_in_status,
            "clickup.get_bulk_time_in_status": self._get_bulk_time_in_status,
            "clickup.list_folder_custom_fields": self._list_folder_custom_fields,
            "clickup.list_space_custom_fields": self._list_space_custom_fields,
            "clickup.list_workspace_custom_fields": self._list_workspace_custom_fields,
            "clickup.list_custom_task_types": self._list_custom_task_types,
            "clickup.list_comment_replies": self._list_comment_replies,
            "clickup.add_comment_reply": self._add_comment_reply,
            "clickup.list_view_comments": self._list_view_comments,
            "clickup.add_view_comment": self._add_view_comment,
            "clickup.create_view": self._create_view,
            "clickup.get_view": self._get_view,
            "clickup.update_view": self._update_view,
            "clickup.delete_view": self._delete_view,
            "clickup.list_view_tasks": self._list_view_tasks,
            "clickup.get_goal": self._get_goal,
            "clickup.update_goal": self._update_goal,
            "clickup.delete_goal": self._delete_goal,
            "clickup.create_key_result": self._create_key_result,
            "clickup.update_key_result": self._update_key_result,
            "clickup.delete_key_result": self._delete_key_result,
            "clickup.get_time_entry": self._get_time_entry,
            "clickup.update_time_entry": self._update_time_entry,
            "clickup.delete_time_entry": self._delete_time_entry,
            "clickup.get_time_entry_history": self._get_time_entry_history,
            "clickup.get_running_time_entry": self._get_running_time_entry,
            "clickup.start_time_entry": self._start_time_entry,
            "clickup.stop_time_entry": self._stop_time_entry,
            "clickup.list_time_entry_tags": self._list_time_entry_tags,
            "clickup.add_time_entry_tags": self._add_time_entry_tags,
            "clickup.remove_time_entry_tags": self._remove_time_entry_tags,
            "clickup.rename_time_entry_tag": self._rename_time_entry_tag,
            "clickup.get_workspace_seats": self._get_workspace_seats,
            "clickup.get_workspace_plan": self._get_workspace_plan,
            "clickup.list_custom_roles": self._list_custom_roles,
            "clickup.invite_workspace_user": self._invite_workspace_user,
            "clickup.get_workspace_user": self._get_workspace_user,
            "clickup.update_workspace_user": self._update_workspace_user,
            "clickup.remove_workspace_user": self._remove_workspace_user,
            "clickup.invite_guest": self._invite_guest,
            "clickup.get_guest": self._get_guest,
            "clickup.update_guest": self._update_guest,
            "clickup.remove_guest": self._remove_guest,
            "clickup.add_guest_to_task": self._add_guest_to_task,
            "clickup.remove_guest_from_task": self._remove_guest_from_task,
            "clickup.add_guest_to_list": self._add_guest_to_list,
            "clickup.remove_guest_from_list": self._remove_guest_from_list,
            "clickup.add_guest_to_folder": self._add_guest_to_folder,
            "clickup.remove_guest_from_folder": self._remove_guest_from_folder,
            "clickup.list_user_groups": self._list_user_groups,
            "clickup.create_user_group": self._create_user_group,
            "clickup.update_user_group": self._update_user_group,
            "clickup.delete_user_group": self._delete_user_group,
            "clickup.update_webhook": self._update_webhook,
            "clickup.move_task_home_list": self._move_task_home_list,
            "clickup.update_time_estimates_by_user": self._update_time_estimates_by_user,
            "clickup.replace_time_estimates_by_user": self._replace_time_estimates_by_user,
            "clickup.update_object_access": self._update_object_access,
            "clickup.list_attachments": self._list_attachments,
            "clickup.upload_attachment": self._upload_attachment,
            "clickup.query_audit_logs": self._query_audit_logs,
            "clickup.list_chat_channels": self._list_chat_channels,
            "clickup.create_chat_channel": self._create_chat_channel,
            "clickup.create_location_chat_channel": self._create_location_chat_channel,
            "clickup.create_direct_message": self._create_direct_message,
            "clickup.get_chat_channel": self._get_chat_channel,
            "clickup.update_chat_channel": self._update_chat_channel,
            "clickup.delete_chat_channel": self._delete_chat_channel,
            "clickup.list_chat_channel_followers": self._list_chat_channel_followers,
            "clickup.list_chat_channel_members": self._list_chat_channel_members,
            "clickup.list_chat_messages": self._list_chat_messages,
            "clickup.send_chat_message": self._send_chat_message,
            "clickup.update_chat_message": self._update_chat_message,
            "clickup.delete_chat_message": self._delete_chat_message,
            "clickup.list_chat_message_reactions": self._list_chat_message_reactions,
            "clickup.add_chat_message_reaction": self._add_chat_message_reaction,
            "clickup.delete_chat_message_reaction": self._delete_chat_message_reaction,
            "clickup.list_chat_message_replies": self._list_chat_message_replies,
            "clickup.send_chat_reply": self._send_chat_reply,
            "clickup.list_chat_message_tagged_users": self._list_chat_message_tagged_users,
            "clickup.list_post_subtypes": self._list_post_subtypes,
            "clickup.search_docs": self._search_docs,
            "clickup.create_doc": self._create_doc,
            "clickup.get_doc": self._get_doc,
            "clickup.get_doc_page_listing": self._get_doc_page_listing,
            "clickup.list_doc_pages": self._list_doc_pages,
            "clickup.create_doc_page": self._create_doc_page,
            "clickup.get_doc_page": self._get_doc_page,
            "clickup.update_doc_page": self._update_doc_page,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        # OAuth2 bearer tokens use the "Bearer" prefix; Personal Access Tokens
        # do not. ClickUp PATs are conventionally prefixed "pk_" — fall back to
        # bare token when we see that prefix, otherwise assume OAuth2.
        token_type = credentials.get("token_type", "").lower()
        if token_type == "pat" or token.startswith("pk_"):
            auth = token
        else:
            auth = f"Bearer {token}"
        return self._http_factory(), {
            "Authorization": auth,
            "Accept": "application/json",
        }

    # -- Workspaces (teams) ---------------------------------------------------

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/team", headers=headers)
        return {"workspaces": payload.get("teams", [])}

    # -- Spaces ---------------------------------------------------------------

    def _list_spaces(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        payload = http.get_json(
            f"/team/{_seg(team_id)}/space", params=query or None, headers=headers
        )
        return {"spaces": payload.get("spaces", [])}

    # -- Folders --------------------------------------------------------------

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        payload = http.get_json(
            f"/space/{_seg(space_id)}/folder", params=query or None, headers=headers
        )
        return {"folders": payload.get("folders", [])}

    # -- Lists ----------------------------------------------------------------

    def _list_lists(self, params: dict, credentials: dict) -> dict:
        folder_id = params.get("folder_id")
        space_id = params.get("space_id")
        if not folder_id and not space_id:
            raise ExecutionError(
                BAD_REQUEST, "list_lists requires either folder_id or space_id"
            )
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"

        if folder_id:
            path = f"/folder/{_seg(folder_id)}/list"
        else:
            # folderless lists live directly on the space
            path = f"/space/{_seg(space_id)}/list"
        payload = http.get_json(path, params=query or None, headers=headers)
        return {"lists": payload.get("lists", [])}

    # -- Tasks ----------------------------------------------------------------

    def _list_tasks(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "page": str(_clamp(params.get("page", 0), 0, 10_000)),
        }
        if params.get("archived") is not None:
            query["archived"] = "true" if params["archived"] else "false"
        if params.get("include_closed") is not None:
            query["include_closed"] = "true" if params["include_closed"] else "false"
        if params.get("order_by"):
            query["order_by"] = str(params["order_by"])
        if params.get("reverse") is not None:
            query["reverse"] = "true" if params["reverse"] else "false"

        # ClickUp accepts repeated query keys for array filters. requests'
        # PreparedRequest handles list values natively.
        if params.get("statuses"):
            query["statuses[]"] = [str(s) for s in params["statuses"]]
        if params.get("assignees"):
            query["assignees[]"] = [str(a) for a in params["assignees"]]
        if params.get("tags"):
            query["tags[]"] = [str(t) for t in params["tags"]]

        payload = http.get_json(
            f"/list/{_seg(list_id)}/task", params=query, headers=headers
        )
        return {
            "tasks": [_annotate_priority(t) for t in payload.get("tasks", [])],
            "last_page": payload.get("last_page"),
        }

    def _get_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("custom_task_ids") and params.get("team_id"):
            query["custom_task_ids"] = "true"
            query["team_id"] = str(params["team_id"])
        if params.get("include_subtasks") is not None:
            query["include_subtasks"] = (
                "true" if params["include_subtasks"] else "false"
            )
        payload = http.get_json(
            f"/task/{_seg(task_id)}", params=query or None, headers=headers
        )
        return {"task": _annotate_priority(payload)}

    def _create_task(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)

        body: dict[str, Any] = {"name": name}
        for src, dst in (
            ("description", "description"),
            ("markdown_description", "markdown_description"),
            ("priority", "priority"),
            ("due_date", "due_date"),
            ("due_date_time", "due_date_time"),
            ("start_date", "start_date"),
            ("start_date_time", "start_date_time"),
            ("time_estimate", "time_estimate"),
            ("notify_all", "notify_all"),
            ("parent", "parent"),
            ("status", "status"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("assignees"):
            body["assignees"] = [_to_int(a) for a in params["assignees"]]
        if params.get("tags"):
            body["tags"] = [str(t) for t in params["tags"]]
        if params.get("custom_fields"):
            body["custom_fields"] = params["custom_fields"]

        payload = http.post_json(
            f"/list/{_seg(list_id)}/task", json=body, headers=headers
        )
        return {"task": _annotate_priority(payload or {})}

    def _update_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)

        body: dict[str, Any] = {}
        for src, dst in (
            ("name", "name"),
            ("description", "description"),
            ("markdown_description", "markdown_description"),
            ("status", "status"),
            ("priority", "priority"),
            ("due_date", "due_date"),
            ("due_date_time", "due_date_time"),
            ("start_date", "start_date"),
            ("start_date_time", "start_date_time"),
            ("time_estimate", "time_estimate"),
            ("archived", "archived"),
            ("parent", "parent"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]

        # Assignees on update use add/rem arrays
        add_assignees = params.get("add_assignees")
        rem_assignees = params.get("remove_assignees")
        if add_assignees or rem_assignees:
            body["assignees"] = {}
            if add_assignees:
                body["assignees"]["add"] = [_to_int(a) for a in add_assignees]
            if rem_assignees:
                body["assignees"]["rem"] = [_to_int(a) for a in rem_assignees]

        if not body:
            raise ExecutionError(BAD_REQUEST, "update_task requires at least one field")

        query: dict[str, str] = {}
        if params.get("custom_task_ids") and params.get("team_id"):
            query["custom_task_ids"] = "true"
            query["team_id"] = str(params["team_id"])

        resp = http.request(
            "PUT",
            f"/task/{_seg(task_id)}",
            params=query or None,
            json=body,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"task": _annotate_priority(payload)}

    def _delete_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("custom_task_ids") and params.get("team_id"):
            query["custom_task_ids"] = "true"
            query["team_id"] = str(params["team_id"])
        http.request(
            "DELETE",
            f"/task/{_seg(task_id)}",
            params=query or None,
            headers=headers,
        )
        return {"deleted_task_id": str(task_id)}

    # -- Comments -------------------------------------------------------------

    def _add_comment(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        comment_text = _required(params, "comment_text")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"comment_text": comment_text}
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        if params.get("notify_all") is not None:
            body["notify_all"] = bool(params["notify_all"])

        query: dict[str, str] = {}
        if params.get("custom_task_ids") and params.get("team_id"):
            query["custom_task_ids"] = "true"
            query["team_id"] = str(params["team_id"])

        payload = http.post_json(
            f"/task/{_seg(task_id)}/comment",
            params=query or None,
            json=body,
            headers=headers,
        )
        return {"comment": payload or {}}

    # ── Authorized user ──────────────────────────────────────────

    def _get_authorized_user(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/user", headers=headers)
        return {"user": payload.get("user", payload)}

    # ── Workspace members ────────────────────────────────────────

    def _list_workspace_members(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        # The members live under /team/{id} > members.
        payload = http.get_json(f"/team/{_seg(team_id)}", headers=headers)
        team = payload.get("team", {})
        return {"members": team.get("members", [])}

    # ── Spaces ───────────────────────────────────────────────────

    def _create_space(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        if params.get("features"):
            body["features"] = params["features"]
        payload = http.post_json(
            f"/team/{_seg(team_id)}/space", json=body, headers=headers
        )
        return {"space": payload or {}}

    def _update_space(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("name", "color", "features"):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_space requires at least one field"
            )
        resp = http.request(
            "PUT", f"/space/{_seg(space_id)}", json=body, headers=headers
        )
        return {"space": resp.json() if resp.content else {}}

    def _delete_space(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/space/{_seg(space_id)}", headers=headers)
        return {"deleted_space_id": str(space_id)}

    # ── Folders ──────────────────────────────────────────────────

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/space/{_seg(space_id)}/folder", json={"name": name}, headers=headers
        )
        return {"folder": payload or {}}

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/folder/{_seg(folder_id)}", json={"name": name}, headers=headers
        )
        return {"folder": resp.json() if resp.content else {}}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/folder/{_seg(folder_id)}", headers=headers)
        return {"deleted_folder_id": str(folder_id)}

    # ── Lists ────────────────────────────────────────────────────

    def _create_list(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        for f in ("content", "due_date", "priority", "status"):
            if params.get(f) is not None:
                body[f] = params[f]
        payload = http.post_json(
            f"/folder/{_seg(folder_id)}/list", json=body, headers=headers
        )
        return {"list": payload or {}}

    def _create_folderless_list(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        for f in ("content", "due_date", "priority", "status"):
            if params.get(f) is not None:
                body[f] = params[f]
        payload = http.post_json(
            f"/space/{_seg(space_id)}/list", json=body, headers=headers
        )
        return {"list": payload or {}}

    def _update_list(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("name", "content", "due_date", "priority", "status", "unset_status"):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_list requires at least one field")
        resp = http.request("PUT", f"/list/{_seg(list_id)}", json=body, headers=headers)
        return {"list": resp.json() if resp.content else {}}

    def _delete_list(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/list/{_seg(list_id)}", headers=headers)
        return {"deleted_list_id": str(list_id)}

    # ── Tasks (extra) ────────────────────────────────────────────

    def _list_filtered_team_tasks(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {
            "page": str(_clamp(params.get("page", 0), 0, 10_000)),
        }
        for key in ("statuses", "assignees", "tags", "list_ids", "project_ids"):
            if params.get(key):
                query[f"{key}[]"] = [str(v) for v in params[key]]
        if params.get("due_date_gt") is not None:
            query["due_date_gt"] = str(params["due_date_gt"])
        if params.get("custom_fields"):
            query["custom_fields"] = str(params["custom_fields"])
        payload = http.get_json(
            f"/team/{_seg(team_id)}/task", params=query, headers=headers
        )
        return {
            "tasks": [_annotate_priority(t) for t in payload.get("tasks", [])],
            "last_page": payload.get("last_page"),
        }

    # ── Assignees / Watchers ─────────────────────────────────────

    def _add_assignee(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        assignee_id = _required(params, "assignee_id")
        http, headers = self._http(credentials)
        body = {"assignees": {"add": [_to_int(assignee_id)]}}
        resp = http.request("PUT", f"/task/{_seg(task_id)}", json=body, headers=headers)
        return {"task": resp.json() if resp.content else {}}

    def _remove_assignee(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        assignee_id = _required(params, "assignee_id")
        http, headers = self._http(credentials)
        body = {"assignees": {"rem": [_to_int(assignee_id)]}}
        resp = http.request("PUT", f"/task/{_seg(task_id)}", json=body, headers=headers)
        return {"task": resp.json() if resp.content else {}}

    def _add_watcher(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        watcher_id = _required(params, "watcher_id")
        http, headers = self._http(credentials)
        body = {"watchers": {"add": [_to_int(watcher_id)]}}
        resp = http.request("PUT", f"/task/{_seg(task_id)}", json=body, headers=headers)
        return {"task": resp.json() if resp.content else {}}

    def _remove_watcher(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        watcher_id = _required(params, "watcher_id")
        http, headers = self._http(credentials)
        body = {"watchers": {"rem": [_to_int(watcher_id)]}}
        resp = http.request("PUT", f"/task/{_seg(task_id)}", json=body, headers=headers)
        return {"task": resp.json() if resp.content else {}}

    # ── Dependencies / Links / Tags ──────────────────────────────

    def _add_dependency(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        body: dict = {}
        if params.get("depends_on"):
            body["depends_on"] = str(params["depends_on"])
        if params.get("dependency_of"):
            body["dependency_of"] = str(params["dependency_of"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "add_dependency requires depends_on or dependency_of"
            )
        http.post_json(f"/task/{_seg(task_id)}/dependency", json=body, headers=headers)
        return {"task_id": str(task_id)}

    def _delete_dependency(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("depends_on"):
            query["depends_on"] = str(params["depends_on"])
        if params.get("dependency_of"):
            query["dependency_of"] = str(params["dependency_of"])
        if not query:
            raise ExecutionError(
                BAD_REQUEST,
                "delete_dependency requires depends_on or dependency_of",
            )
        http.request(
            "DELETE",
            f"/task/{_seg(task_id)}/dependency",
            params=query,
            headers=headers,
        )
        return {"task_id": str(task_id)}

    def _add_task_link(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        links_to = _required(params, "links_to")
        http, headers = self._http(credentials)
        http.post_json(
            f"/task/{_seg(task_id)}/link/{_seg(links_to)}", json={}, headers=headers
        )
        return {"task_id": str(task_id), "links_to": str(links_to)}

    def _delete_task_link(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        links_to = _required(params, "links_to")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", f"/task/{_seg(task_id)}/link/{_seg(links_to)}", headers=headers
        )
        return {"task_id": str(task_id), "links_to": str(links_to)}

    def _add_tag_to_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        tag_name = _required(params, "tag_name")
        http, headers = self._http(credentials)
        http.post_json(
            f"/task/{_seg(task_id)}/tag/{_seg(tag_name)}", json={}, headers=headers
        )
        return {"task_id": str(task_id), "tag_name": str(tag_name)}

    def _remove_tag_from_task(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        tag_name = _required(params, "tag_name")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", f"/task/{_seg(task_id)}/tag/{_seg(tag_name)}", headers=headers
        )
        return {"task_id": str(task_id), "tag_name": str(tag_name)}

    # ── Comments ─────────────────────────────────────────────────

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("start"):
            query["start"] = str(params["start"])
        if params.get("start_id"):
            query["start_id"] = str(params["start_id"])
        payload = http.get_json(
            f"/task/{_seg(task_id)}/comment",
            params=query or None,
            headers=headers,
        )
        return {"comments": payload.get("comments", [])}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _required(params, "comment_id")
        comment_text = _required(params, "comment_text")
        http, headers = self._http(credentials)
        body: dict = {"comment_text": comment_text}
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        if params.get("resolved") is not None:
            body["resolved"] = bool(params["resolved"])
        resp = http.request(
            "PUT", f"/comment/{_seg(comment_id)}", json=body, headers=headers
        )
        return {"comment": resp.json() if resp.content else {}}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _required(params, "comment_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/comment/{_seg(comment_id)}", headers=headers)
        return {"deleted_comment_id": str(comment_id)}

    def _list_list_comments(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/list/{_seg(list_id)}/comment", headers=headers)
        return {"comments": payload.get("comments", [])}

    def _add_list_comment(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        comment_text = _required(params, "comment_text")
        http, headers = self._http(credentials)
        body: dict = {"comment_text": comment_text}
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        if params.get("notify_all") is not None:
            body["notify_all"] = bool(params["notify_all"])
        payload = http.post_json(
            f"/list/{_seg(list_id)}/comment", json=body, headers=headers
        )
        return {"comment": payload or {}}

    # ── Checklists ───────────────────────────────────────────────

    def _list_checklists(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/task/{_seg(task_id)}", headers=headers)
        return {"checklists": payload.get("checklists", [])}

    def _create_checklist(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/task/{_seg(task_id)}/checklist", json={"name": name}, headers=headers
        )
        return {"checklist": payload.get("checklist", payload)}

    def _update_checklist(self, params: dict, credentials: dict) -> dict:
        checklist_id = _required(params, "checklist_id")
        http, headers = self._http(credentials)
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("position") is not None:
            body["position"] = _to_int(params["position"], "position")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_checklist requires at least one field"
            )
        resp = http.request(
            "PUT", f"/checklist/{_seg(checklist_id)}", json=body, headers=headers
        )
        return {"checklist": resp.json() if resp.content else {}}

    def _delete_checklist(self, params: dict, credentials: dict) -> dict:
        checklist_id = _required(params, "checklist_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/checklist/{_seg(checklist_id)}", headers=headers)
        return {"deleted_checklist_id": str(checklist_id)}

    def _create_checklist_item(self, params: dict, credentials: dict) -> dict:
        checklist_id = _required(params, "checklist_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        payload = http.post_json(
            f"/checklist/{_seg(checklist_id)}/checklist_item",
            json=body,
            headers=headers,
        )
        return {"checklist_item": payload.get("checklist", payload)}

    def _update_checklist_item(self, params: dict, credentials: dict) -> dict:
        checklist_id = _required(params, "checklist_id")
        item_id = _required(params, "checklist_item_id")
        http, headers = self._http(credentials)
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("resolved") is not None:
            body["resolved"] = bool(params["resolved"])
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        resp = http.request(
            "PUT",
            f"/checklist/{_seg(checklist_id)}/checklist_item/{_seg(item_id)}",
            json=body,
            headers=headers,
        )
        return {"checklist_item": resp.json() if resp.content else {}}

    def _delete_checklist_item(self, params: dict, credentials: dict) -> dict:
        checklist_id = _required(params, "checklist_id")
        item_id = _required(params, "checklist_item_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/checklist/{_seg(checklist_id)}/checklist_item/{_seg(item_id)}",
            headers=headers,
        )
        return {"deleted_checklist_item_id": str(item_id)}

    # ── Custom fields ────────────────────────────────────────────

    def _list_accessible_custom_fields(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/list/{_seg(list_id)}/field", headers=headers)
        return {"fields": payload.get("fields", [])}

    def _set_custom_field_value(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        field_id = _required(params, "field_id")
        value = params.get("value")
        if value is None:
            raise ExecutionError(BAD_REQUEST, "value is required")
        http, headers = self._http(credentials)
        resp = http.request(
            "POST",
            f"/task/{_seg(task_id)}/field/{_seg(field_id)}",
            json={"value": value},
            headers=headers,
        )
        return {
            "task_id": str(task_id),
            "field_id": str(field_id),
            "status_code": resp.status_code,
        }

    def _remove_custom_field_value(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        field_id = _required(params, "field_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", f"/task/{_seg(task_id)}/field/{_seg(field_id)}", headers=headers
        )
        return {"task_id": str(task_id), "field_id": str(field_id)}

    # ── Attachments / Tags / Time / Goals / Views / Webhooks ────

    def _create_attachment(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        attachment = _required(params, "attachment")
        http, headers = self._http(credentials)
        upload_headers = dict(headers)
        upload_headers.pop("Content-Type", None)
        payload = http.post_json(
            f"/task/{_seg(task_id)}/attachment",
            json={"attachment": attachment, "filename": params.get("filename")},
            headers=upload_headers,
        )
        return {"attachment": payload or {}}

    def _list_space_tags(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/space/{_seg(space_id)}/tag", headers=headers)
        return {"tags": payload.get("tags", [])}

    def _create_space_tag(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        tag_name = _required(params, "tag_name")
        http, headers = self._http(credentials)
        tag_body: dict = {"name": tag_name}
        if params.get("tag_fg"):
            tag_body["tag_fg"] = params["tag_fg"]
        if params.get("tag_bg"):
            tag_body["tag_bg"] = params["tag_bg"]
        http.post_json(
            f"/space/{_seg(space_id)}/tag", json={"tag": tag_body}, headers=headers
        )
        return {"space_id": str(space_id), "tag_name": str(tag_name)}

    def _edit_space_tag(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        tag_name = _required(params, "tag_name")
        http, headers = self._http(credentials)
        tag_body: dict = {}
        if params.get("new_tag_name"):
            tag_body["name"] = params["new_tag_name"]
        if params.get("tag_fg"):
            tag_body["tag_fg"] = params["tag_fg"]
        if params.get("tag_bg"):
            tag_body["tag_bg"] = params["tag_bg"]
        if not tag_body:
            raise ExecutionError(
                BAD_REQUEST, "edit_space_tag requires at least one field"
            )
        http.request(
            "PUT",
            f"/space/{_seg(space_id)}/tag/{_seg(tag_name)}",
            json={"tag": tag_body},
            headers=headers,
        )
        return {"space_id": str(space_id), "tag_name": str(tag_name)}

    def _delete_space_tag(self, params: dict, credentials: dict) -> dict:
        space_id = _required(params, "space_id")
        tag_name = _required(params, "tag_name")
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/space/{_seg(space_id)}/tag/{_seg(tag_name)}",
            json={"tag": {"name": tag_name}},
            headers=headers,
        )
        return {"space_id": str(space_id), "tag_name": str(tag_name)}

    def _list_time_entries(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("start_date") is not None:
            query["start_date"] = str(params["start_date"])
        if params.get("end_date") is not None:
            query["end_date"] = str(params["end_date"])
        if params.get("assignee") is not None:
            query["assignee"] = str(params["assignee"])
        if params.get("include_task_tags") is not None:
            query["include_task_tags"] = (
                "true" if params["include_task_tags"] else "false"
            )
        payload = http.get_json(
            f"/team/{_seg(team_id)}/time_entries",
            params=query or None,
            headers=headers,
        )
        return {"time_entries": payload.get("data", [])}

    def _create_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        start = _required(params, "start")
        duration = _required(params, "duration")
        http, headers = self._http(credentials)
        body: dict = {
            "start": _to_int(start, "start"),
            "duration": _to_int(duration, "duration"),
        }
        for f in ("task_id", "description", "tags", "billable"):
            if params.get(f) is not None:
                body[f] = params[f]
        payload = http.post_json(
            f"/team/{_seg(team_id)}/time_entries", json=body, headers=headers
        )
        return {"time_entry": payload.get("data", payload)}

    def _list_goals(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("include_completed") is not None:
            query["include_completed"] = (
                "true" if params["include_completed"] else "false"
            )
        payload = http.get_json(
            f"/team/{_seg(team_id)}/goal", params=query or None, headers=headers
        )
        return {"goals": payload.get("goals", [])}

    def _create_goal(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        for f in ("due_date", "description", "multiple_owners", "owners", "color"):
            if params.get(f) is not None:
                body[f] = params[f]
        payload = http.post_json(
            f"/team/{_seg(team_id)}/goal", json=body, headers=headers
        )
        return {"goal": payload.get("goal", payload)}

    def _list_views(self, params: dict, credentials: dict) -> dict:
        scope = _required(params, "scope")
        parent_id = _required(params, "parent_id")
        http, headers = self._http(credentials)
        path_map = {
            "team": f"/team/{_seg(parent_id)}/view",
            "space": f"/space/{_seg(parent_id)}/view",
            "folder": f"/folder/{_seg(parent_id)}/view",
            "list": f"/list/{_seg(parent_id)}/view",
        }
        path = path_map.get(scope)
        if not path:
            raise ExecutionError(BAD_REQUEST, f"invalid scope: {scope}")
        payload = http.get_json(path, headers=headers)
        return {"views": payload.get("views", [])}

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{_seg(team_id)}/webhook", headers=headers)
        return {
            # secret: HMAC signing key for webhook deliveries
            "webhooks": [scrub.drop(w, ["secret"]) for w in payload.get("webhooks", [])]
        }

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        endpoint = _required(params, "endpoint")
        http, headers = self._http(credentials)
        body: dict = {"endpoint": endpoint}
        for f in ("events", "space_id", "folder_id", "list_id", "task_id"):
            if params.get(f) is not None:
                body[f] = params[f]
        payload = http.post_json(
            f"/team/{_seg(team_id)}/webhook", json=body, headers=headers
        )
        return {"webhook": payload.get("webhook", payload)}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _required(params, "webhook_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/webhook/{_seg(webhook_id)}", headers=headers)
        return {"deleted_webhook_id": str(webhook_id)}

    # ── Hierarchy detail / moves ────────────────────────────────

    def _get_space(self, params: dict, credentials: dict) -> dict:
        space_id = _seg(_required(params, "space_id"))
        http, headers = self._http(credentials)
        return {"space": http.get_json(f"/space/{space_id}", headers=headers)}

    def _get_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _seg(_required(params, "folder_id"))
        http, headers = self._http(credentials)
        return {"folder": http.get_json(f"/folder/{folder_id}", headers=headers)}

    def _move_folder(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        _require_any(
            params, ("parent_folder_id", "space_id", "position"), "move_folder"
        )
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("parent_folder_id", "space_id"):
            if params.get(f):
                body[f] = str(params[f])
        if params.get("position") is not None:
            body["position"] = _to_int(params["position"], "position")
        if params.get("custom_type_map"):
            body["custom_type_map"] = params["custom_type_map"]
        http.request(
            "PUT",
            f"/folder/{_seg(folder_id)}/position",
            json=body,
            headers=headers,
        )
        return {"folder_id": str(folder_id), **body}

    def _get_list(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"))
        http, headers = self._http(credentials)
        return {"list": http.get_json(f"/list/{list_id}", headers=headers)}

    def _add_task_to_list(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        http.request(
            "POST",
            f"/list/{_seg(list_id)}/task/{_seg(task_id)}",
            headers=headers,
        )
        return {"list_id": str(list_id), "task_id": str(task_id)}

    def _remove_task_from_list(self, params: dict, credentials: dict) -> dict:
        list_id = _required(params, "list_id")
        task_id = _required(params, "task_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/list/{_seg(list_id)}/task/{_seg(task_id)}",
            headers=headers,
        )
        return {"list_id": str(list_id), "task_id": str(task_id)}

    def _get_shared_hierarchy(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/shared", headers=headers)
        return {"shared": payload.get("shared", {})}

    # ── Members ──────────────────────────────────────────────────

    def _list_task_members(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(_required(params, "task_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/task/{task_id}/member", headers=headers)
        return {"members": payload.get("members", [])}

    def _list_list_members(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/list/{list_id}/member", headers=headers)
        return {"members": payload.get("members", [])}

    # ── Templates ────────────────────────────────────────────────

    def _list_task_templates(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/team/{team_id}/taskTemplate",
            params={"page": str(_clamp(params.get("page", 0), 0, 10_000))},
            headers=headers,
        )
        return {"templates": payload.get("templates", [])}

    def _list_list_templates(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/list_template", headers=headers)
        return {"templates": payload.get("templates", [])}

    def _list_folder_templates(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/folder_template", headers=headers)
        return {"templates": payload.get("templates", [])}

    def _create_task_from_template(self, params: dict, credentials: dict) -> dict:
        list_id = _seg(_required(params, "list_id"))
        template_id = _seg(_required(params, "template_id"))
        name = _required(params, "name")
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/list/{list_id}/taskTemplate/{template_id}",
            json={"name": name},
            headers=headers,
        )
        payload = payload or {}
        return {"task": _annotate_priority(payload.get("task", payload))}

    def _create_list_from_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(_required(params, "template_id"))
        name = _required(params, "name")
        _require_any(params, ("folder_id", "space_id"), "create_list_from_template")
        http, headers = self._http(credentials)
        if params.get("folder_id"):
            path = f"/folder/{_seg(params['folder_id'])}/list_template/{template_id}"
        else:
            path = f"/space/{_seg(params['space_id'])}/list_template/{template_id}"
        body: dict = {"name": name}
        if params.get("options"):
            body["options"] = params["options"]
        payload = http.post_json(path, json=body, headers=headers) or {}
        return {"id": payload.get("id"), "list": payload.get("list", payload)}

    def _create_folder_from_template(self, params: dict, credentials: dict) -> dict:
        space_id = _seg(_required(params, "space_id"))
        template_id = _seg(_required(params, "template_id"))
        name = _required(params, "name")
        http, headers = self._http(credentials)
        body: dict = {"name": name}
        if params.get("parent_folder_id"):
            body["parent_folder_id"] = str(params["parent_folder_id"])
        if params.get("options"):
            body["options"] = params["options"]
        payload = (
            http.post_json(
                f"/space/{space_id}/folder_template/{template_id}",
                json=body,
                headers=headers,
            )
            or {}
        )
        return {"id": payload.get("id"), "folder": payload.get("folder", payload)}

    # ── Task merge / time in status ─────────────────────────────

    def _merge_tasks(self, params: dict, credentials: dict) -> dict:
        task_id = _required(params, "task_id")
        sources = _required(params, "source_task_ids")
        if not isinstance(sources, list):
            raise ExecutionError(BAD_REQUEST, "source_task_ids must be a list")
        source_ids = [str(s) for s in sources]
        http, headers = self._http(credentials)
        http.request(
            "POST",
            f"/task/{_seg(task_id)}/merge",
            json={"source_task_ids": source_ids},
            headers=headers,
        )
        return {"task_id": str(task_id), "merged_task_ids": source_ids}

    def _get_task_time_in_status(self, params: dict, credentials: dict) -> dict:
        task_id = _seg(_required(params, "task_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/task/{task_id}/time_in_status",
            params=_custom_task_query(params) or None,
            headers=headers,
        )
        return {"time_in_status": payload}

    def _get_bulk_time_in_status(self, params: dict, credentials: dict) -> dict:
        task_ids = _required(params, "task_ids")
        if not isinstance(task_ids, list) or not 1 <= len(task_ids) <= 100:
            raise ExecutionError(BAD_REQUEST, "task_ids must list 1 to 100 task IDs")
        http, headers = self._http(credentials)
        query: dict[str, Any] = {"task_ids": [str(t) for t in task_ids]}
        query.update(_custom_task_query(params))
        payload = http.get_json(
            "/task/bulk_time_in_status/task_ids", params=query, headers=headers
        )
        return {"time_in_status": payload}

    # ── Custom fields (wider scopes) / task types ───────────────

    def _list_folder_custom_fields(self, params: dict, credentials: dict) -> dict:
        folder_id = _seg(_required(params, "folder_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/folder/{folder_id}/field", headers=headers)
        return {"fields": payload.get("fields", [])}

    def _list_space_custom_fields(self, params: dict, credentials: dict) -> dict:
        space_id = _seg(_required(params, "space_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/space/{space_id}/field", headers=headers)
        return {"fields": payload.get("fields", [])}

    def _list_workspace_custom_fields(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/field", headers=headers)
        return {"fields": payload.get("fields", [])}

    def _list_custom_task_types(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/custom_item", headers=headers)
        return {"custom_task_types": payload.get("custom_items", [])}

    # ── Threaded and chat view comments ─────────────────────────

    def _list_comment_replies(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/comment/{comment_id}/reply", headers=headers)
        return {"comments": payload.get("comments", [])}

    def _add_comment_reply(self, params: dict, credentials: dict) -> dict:
        comment_id = _seg(_required(params, "comment_id"))
        comment_text = _required(params, "comment_text")
        http, headers = self._http(credentials)
        body: dict = {
            "comment_text": comment_text,
            "notify_all": bool(params.get("notify_all", False)),
        }
        if params.get("assignee") is not None:
            body["assignee"] = _to_int(params["assignee"])
        if params.get("group_assignee"):
            body["group_assignee"] = str(params["group_assignee"])
        payload = http.post_json(
            f"/comment/{comment_id}/reply", json=body, headers=headers
        )
        return {"comment": payload or {}}

    def _list_view_comments(self, params: dict, credentials: dict) -> dict:
        view_id = _seg(_required(params, "view_id"))
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("start"):
            query["start"] = str(params["start"])
        if params.get("start_id"):
            query["start_id"] = str(params["start_id"])
        payload = http.get_json(
            f"/view/{view_id}/comment", params=query or None, headers=headers
        )
        return {"comments": payload.get("comments", [])}

    def _add_view_comment(self, params: dict, credentials: dict) -> dict:
        view_id = _seg(_required(params, "view_id"))
        comment_text = _required(params, "comment_text")
        http, headers = self._http(credentials)
        body = {
            "comment_text": comment_text,
            "notify_all": bool(params.get("notify_all", False)),
        }
        payload = http.post_json(f"/view/{view_id}/comment", json=body, headers=headers)
        return {"comment": payload or {}}

    # ── Views ────────────────────────────────────────────────────

    _VIEW_BODY_FIELDS = (
        "name",
        "type",
        "grouping",
        "divide",
        "sorting",
        "filters",
        "columns",
        "team_sidebar",
        "settings",
    )

    def _create_view(self, params: dict, credentials: dict) -> dict:
        scope = _required(params, "scope")
        parent_id = _seg(_required(params, "parent_id"))
        _required(params, "name")
        _required(params, "type")
        if scope not in ("team", "space", "folder", "list"):
            raise ExecutionError(BAD_REQUEST, f"invalid scope: {scope}")
        http, headers = self._http(credentials)
        body = {
            f: params[f] for f in self._VIEW_BODY_FIELDS if params.get(f) is not None
        }
        payload = http.post_json(
            f"/{scope}/{parent_id}/view", json=body, headers=headers
        )
        payload = payload or {}
        return {"view": payload.get("view", payload)}

    def _get_view(self, params: dict, credentials: dict) -> dict:
        view_id = _seg(_required(params, "view_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/view/{view_id}", headers=headers)
        return {"view": payload.get("view", payload)}

    def _update_view(self, params: dict, credentials: dict) -> dict:
        view_id = _seg(_required(params, "view_id"))
        http, headers = self._http(credentials)
        body = {
            f: params[f] for f in self._VIEW_BODY_FIELDS if params.get(f) is not None
        }
        has_parent_id = params.get("parent_id") not in (None, "")
        has_parent_type = params.get("parent_type") is not None
        if has_parent_id != has_parent_type:
            raise ExecutionError(
                BAD_REQUEST, "update_view requires parent_id and parent_type together"
            )
        if has_parent_id:
            body["parent"] = {
                "id": str(params["parent_id"]),
                "type": _to_int(params["parent_type"], "parent_type"),
            }
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_view requires at least one field")
        resp = http.request("PUT", f"/view/{view_id}", json=body, headers=headers)
        payload = resp.json() if resp.content else {}
        return {"view": payload.get("view", payload)}

    def _delete_view(self, params: dict, credentials: dict) -> dict:
        view_id = _required(params, "view_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/view/{_seg(view_id)}", headers=headers)
        return {"deleted_view_id": str(view_id)}

    def _list_view_tasks(self, params: dict, credentials: dict) -> dict:
        view_id = _seg(_required(params, "view_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/view/{view_id}/task",
            params={"page": str(_clamp(params.get("page", 0), 0, 10_000))},
            headers=headers,
        )
        return {
            "tasks": [_annotate_priority(t) for t in payload.get("tasks", [])],
            "last_page": payload.get("last_page"),
        }

    # ── Goals / key results ──────────────────────────────────────

    def _get_goal(self, params: dict, credentials: dict) -> dict:
        goal_id = _seg(_required(params, "goal_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/goal/{goal_id}", headers=headers)
        return {"goal": payload.get("goal", payload)}

    def _update_goal(self, params: dict, credentials: dict) -> dict:
        goal_id = _seg(_required(params, "goal_id"))
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("name", "due_date", "description", "color"):
            if params.get(f) is not None:
                body[f] = params[f]
        if params.get("add_owners"):
            body["add_owners"] = [_to_int(u) for u in params["add_owners"]]
        if params.get("remove_owners"):
            body["rem_owners"] = [_to_int(u) for u in params["remove_owners"]]
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_goal requires at least one field")
        resp = http.request("PUT", f"/goal/{goal_id}", json=body, headers=headers)
        payload = resp.json() if resp.content else {}
        return {"goal": payload.get("goal", payload)}

    def _delete_goal(self, params: dict, credentials: dict) -> dict:
        goal_id = _required(params, "goal_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/goal/{_seg(goal_id)}", headers=headers)
        return {"deleted_goal_id": str(goal_id)}

    def _create_key_result(self, params: dict, credentials: dict) -> dict:
        goal_id = _seg(_required(params, "goal_id"))
        name = _required(params, "name")
        kr_type = _required(params, "type")
        http, headers = self._http(credentials)
        body: dict = {
            "name": name,
            "type": kr_type,
            "owners": [_to_int(u) for u in params.get("owners") or []],
            "steps_start": params.get("steps_start", 0),
            "steps_end": params.get("steps_end", 1 if kr_type == "boolean" else 100),
            "unit": params.get("unit", ""),
            "task_ids": [str(t) for t in params.get("task_ids") or []],
            "list_ids": [str(v) for v in params.get("list_ids") or []],
        }
        payload = http.post_json(
            f"/goal/{goal_id}/key_result", json=body, headers=headers
        )
        payload = payload or {}
        return {"key_result": payload.get("key_result", payload)}

    def _update_key_result(self, params: dict, credentials: dict) -> dict:
        key_result_id = _seg(_required(params, "key_result_id"))
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("steps_current", "note", "name", "unit", "steps_start", "steps_end"):
            if params.get(f) is not None:
                body[f] = params[f]
        if params.get("owners"):
            body["owners"] = [_to_int(u) for u in params["owners"]]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_key_result requires at least one field"
            )
        resp = http.request(
            "PUT", f"/key_result/{key_result_id}", json=body, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"key_result": payload.get("key_result", payload)}

    def _delete_key_result(self, params: dict, credentials: dict) -> dict:
        key_result_id = _required(params, "key_result_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/key_result/{_seg(key_result_id)}", headers=headers)
        return {"deleted_key_result_id": str(key_result_id)}

    # ── Time tracking (entries, timers, tags) ───────────────────

    def _get_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        timer_id = _seg(_required(params, "timer_id"))
        http, headers = self._http(credentials)
        query: dict = {}
        for f in ("include_task_tags", "include_location_names"):
            if params.get(f) is not None:
                query[f] = _flag(params[f])
        payload = http.get_json(
            f"/team/{team_id}/time_entries/{timer_id}",
            params=query or None,
            headers=headers,
        )
        data = payload.get("data")
        if isinstance(data, list):
            data = data[0] if data else None
        return {"time_entry": data}

    def _update_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        timer_id = _seg(_required(params, "timer_id"))
        if (params.get("start") is None) != (params.get("end") is None):
            raise ExecutionError(BAD_REQUEST, "start and end must be sent together")
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("description", "start", "end", "duration", "billable", "tag_action"):
            if params.get(f) is not None:
                body[f] = params[f]
        if params.get("task_id"):
            body["tid"] = str(params["task_id"])
        if params.get("tags"):
            body["tags"] = params["tags"]
            body.setdefault("tag_action", "replace")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_time_entry requires at least one field"
            )
        resp = http.request(
            "PUT",
            f"/team/{team_id}/time_entries/{timer_id}",
            params=_custom_task_query(params) or None,
            json=body,
            headers=headers,
        )
        payload = resp.json() if resp.content else {}
        return {"time_entry": payload.get("data", payload)}

    def _delete_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        timer_id = _required(params, "timer_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/team/{team_id}/time_entries/{_seg(timer_id)}",
            headers=headers,
        )
        return {"deleted_timer_id": str(timer_id)}

    def _get_time_entry_history(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        timer_id = _seg(_required(params, "timer_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(
            f"/team/{team_id}/time_entries/{timer_id}/history", headers=headers
        )
        return {"history": payload.get("data", [])}

    def _get_running_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("assignee") is not None:
            query["assignee"] = str(_to_int(params["assignee"]))
        payload = http.get_json(
            f"/team/{team_id}/time_entries/current",
            params=query or None,
            headers=headers,
        )
        return {"time_entry": payload.get("data")}

    def _start_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        body: dict = {}
        for f in ("description", "billable", "tags"):
            if params.get(f) is not None:
                body[f] = params[f]
        if params.get("task_id"):
            body["tid"] = str(params["task_id"])
        payload = http.post_json(
            f"/team/{team_id}/time_entries/start",
            params=_custom_task_query(params) or None,
            json=body,
            headers=headers,
        )
        return {"time_entry": (payload or {}).get("data", payload)}

    def _stop_time_entry(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/team/{team_id}/time_entries/stop", json={}, headers=headers
        )
        return {"time_entry": (payload or {}).get("data", payload)}

    def _list_time_entry_tags(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/time_entries/tags", headers=headers)
        return {"tags": payload.get("data", [])}

    def _time_entry_tag_body(self, params: dict) -> dict:
        entry_ids = _required(params, "time_entry_ids")
        tags = _required(params, "tags")
        if not isinstance(entry_ids, list) or not isinstance(tags, list):
            raise ExecutionError(BAD_REQUEST, "time_entry_ids and tags must be lists")
        return {"time_entry_ids": [str(e) for e in entry_ids], "tags": tags}

    def _add_time_entry_tags(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body = self._time_entry_tag_body(params)
        http, headers = self._http(credentials)
        http.request(
            "POST", f"/team/{team_id}/time_entries/tags", json=body, headers=headers
        )
        return body

    def _remove_time_entry_tags(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body = self._time_entry_tag_body(params)
        http, headers = self._http(credentials)
        http.request(
            "DELETE", f"/team/{team_id}/time_entries/tags", json=body, headers=headers
        )
        return body

    def _rename_time_entry_tag(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body = {
            "name": _required(params, "name"),
            "new_name": _required(params, "new_name"),
            "tag_bg": _required(params, "tag_bg"),
            "tag_fg": _required(params, "tag_fg"),
        }
        http, headers = self._http(credentials)
        http.request(
            "PUT", f"/team/{team_id}/time_entries/tags", json=body, headers=headers
        )
        return body

    # ── Workspace plan / seats / roles ──────────────────────────

    def _get_workspace_seats(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        return {"seats": http.get_json(f"/team/{team_id}/seats", headers=headers)}

    def _get_workspace_plan(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        return {"plan": http.get_json(f"/team/{team_id}/plan", headers=headers)}

    def _list_custom_roles(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("include_members") is not None:
            query["include_members"] = _flag(params["include_members"])
        payload = http.get_json(
            f"/team/{team_id}/customroles", params=query or None, headers=headers
        )
        return {"custom_roles": payload.get("custom_roles", [])}

    # ── Workspace users ──────────────────────────────────────────

    def _invite_workspace_user(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body: dict = {
            "email": _required(params, "email"),
            "admin": bool(params.get("admin", False)),
        }
        if params.get("custom_role_id") is not None:
            body["custom_role_id"] = _to_int(params["custom_role_id"], "custom_role_id")
        http, headers = self._http(credentials)
        payload = http.post_json(f"/team/{team_id}/user", json=body, headers=headers)
        payload = payload or {}
        return {"team": payload.get("team", payload)}

    def _get_workspace_user(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        user_id = _seg(_required(params, "user_id"))
        http, headers = self._http(credentials)
        query: dict = {}
        if params.get("include_shared") is not None:
            query["include_shared"] = _flag(params["include_shared"])
        payload = http.get_json(
            f"/team/{team_id}/user/{user_id}", params=query or None, headers=headers
        )
        return {"member": payload.get("member", payload)}

    def _update_workspace_user(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        user_id = _seg(_required(params, "user_id"))
        if params.get("admin") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: admin")
        body = {
            "username": _required(params, "username"),
            "admin": bool(params["admin"]),
            "custom_role_id": _to_int(
                _required(params, "custom_role_id"), "custom_role_id"
            ),
        }
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/team/{team_id}/user/{user_id}", json=body, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"member": payload.get("member", payload)}

    def _remove_workspace_user(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        user_id = _required(params, "user_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/team/{team_id}/user/{_seg(user_id)}", headers=headers)
        return {"removed_user_id": str(user_id)}

    # ── Guests ───────────────────────────────────────────────────

    _GUEST_FLAGS = (
        "can_edit_tags",
        "can_see_time_spent",
        "can_see_time_estimated",
        "can_create_views",
        "can_see_points_estimated",
    )

    def _guest_body(self, params: dict) -> dict:
        body: dict = {}
        for f in self._GUEST_FLAGS:
            if params.get(f) is not None:
                body[f] = bool(params[f])
        if params.get("custom_role_id") is not None:
            body["custom_role_id"] = _to_int(params["custom_role_id"], "custom_role_id")
        return body

    def _invite_guest(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body = {"email": _required(params, "email"), **self._guest_body(params)}
        http, headers = self._http(credentials)
        payload = http.post_json(f"/team/{team_id}/guest", json=body, headers=headers)
        payload = payload or {}
        return {"team": payload.get("team", payload)}

    def _get_guest(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        guest_id = _seg(_required(params, "guest_id"))
        http, headers = self._http(credentials)
        payload = http.get_json(f"/team/{team_id}/guest/{guest_id}", headers=headers)
        return {"guest": payload.get("guest", payload)}

    def _update_guest(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        guest_id = _seg(_required(params, "guest_id"))
        body = self._guest_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_guest requires at least one field"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", f"/team/{team_id}/guest/{guest_id}", json=body, headers=headers
        )
        payload = resp.json() if resp.content else {}
        return {"guest": payload.get("guest", payload)}

    def _remove_guest(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        guest_id = _required(params, "guest_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", f"/team/{team_id}/guest/{_seg(guest_id)}", headers=headers
        )
        return {"removed_guest_id": str(guest_id)}

    def _share_with_guest(
        self, kind: str, id_param: str, params: dict, credentials: dict
    ) -> dict:
        item_id = _seg(_required(params, id_param))
        guest_id = _seg(_required(params, "guest_id"))
        level = _required(params, "permission_level")
        if level not in GUEST_PERMISSION_LEVELS:
            raise ExecutionError(
                BAD_REQUEST,
                f"permission_level must be one of: {', '.join(GUEST_PERMISSION_LEVELS)}",
            )
        query = _custom_task_query(params) if kind == "task" else {}
        if params.get("include_shared") is not None:
            query["include_shared"] = _flag(params["include_shared"])
        http, headers = self._http(credentials)
        payload = http.post_json(
            f"/{kind}/{item_id}/guest/{guest_id}",
            params=query or None,
            json={"permission_level": level},
            headers=headers,
        )
        payload = payload or {}
        return {"guest": payload.get("guest", payload)}

    def _unshare_with_guest(
        self, kind: str, id_param: str, params: dict, credentials: dict
    ) -> dict:
        item_id = _required(params, id_param)
        guest_id = _required(params, "guest_id")
        query = _custom_task_query(params) if kind == "task" else {}
        if params.get("include_shared") is not None:
            query["include_shared"] = _flag(params["include_shared"])
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            f"/{kind}/{_seg(item_id)}/guest/{_seg(guest_id)}",
            params=query or None,
            headers=headers,
        )
        return {id_param: str(item_id), "guest_id": str(guest_id)}

    def _add_guest_to_task(self, params: dict, credentials: dict) -> dict:
        return self._share_with_guest("task", "task_id", params, credentials)

    def _remove_guest_from_task(self, params: dict, credentials: dict) -> dict:
        return self._unshare_with_guest("task", "task_id", params, credentials)

    def _add_guest_to_list(self, params: dict, credentials: dict) -> dict:
        return self._share_with_guest("list", "list_id", params, credentials)

    def _remove_guest_from_list(self, params: dict, credentials: dict) -> dict:
        return self._unshare_with_guest("list", "list_id", params, credentials)

    def _add_guest_to_folder(self, params: dict, credentials: dict) -> dict:
        return self._share_with_guest("folder", "folder_id", params, credentials)

    def _remove_guest_from_folder(self, params: dict, credentials: dict) -> dict:
        return self._unshare_with_guest("folder", "folder_id", params, credentials)

    # ── User groups ──────────────────────────────────────────────

    def _list_user_groups(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        http, headers = self._http(credentials)
        query: dict = {"team_id": str(team_id)}
        if params.get("group_ids"):
            query["group_ids"] = [str(g) for g in params["group_ids"]]
        payload = http.get_json("/group", params=query, headers=headers)
        return {"groups": payload.get("groups", [])}

    def _create_user_group(self, params: dict, credentials: dict) -> dict:
        team_id = _seg(_required(params, "team_id"))
        body: dict = {
            "name": _required(params, "name"),
            "members": [_to_int(m) for m in params.get("members") or []],
        }
        if params.get("handle"):
            body["handle"] = params["handle"]
        http, headers = self._http(credentials)
        payload = http.post_json(f"/team/{team_id}/group", json=body, headers=headers)
        return {"group": payload or {}}

    def _update_user_group(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(_required(params, "group_id"))
        body: dict = {}
        for f in ("name", "handle"):
            if params.get(f):
                body[f] = params[f]
        members: dict = {}
        if params.get("add_members"):
            members["add"] = [_to_int(m) for m in params["add_members"]]
        if params.get("remove_members"):
            members["rem"] = [_to_int(m) for m in params["remove_members"]]
        if members:
            body["members"] = members
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_user_group requires at least one field"
            )
        http, headers = self._http(credentials)
        resp = http.request("PUT", f"/group/{group_id}", json=body, headers=headers)
        return {"group": resp.json() if resp.content else {}}

    def _delete_user_group(self, params: dict, credentials: dict) -> dict:
        group_id = _required(params, "group_id")
        http, headers = self._http(credentials)
        http.request("DELETE", f"/group/{_seg(group_id)}", headers=headers)
        return {"deleted_group_id": str(group_id)}

    # ── Webhooks (update) ────────────────────────────────────────

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = _seg(_required(params, "webhook_id"))
        body: dict = {}
        for f in ("endpoint", "events", "status"):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_webhook requires at least one field"
            )
        http, headers = self._http(credentials)
        resp = http.request("PUT", f"/webhook/{webhook_id}", json=body, headers=headers)
        payload = resp.json() if resp.content else {}
        # secret: HMAC signing key for webhook deliveries
        return {"webhook": scrub.drop(payload.get("webhook", payload), ["secret"])}

    # ── v3: Tasks ────────────────────────────────────────────────

    def _move_task_home_list(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        task_id = _required(params, "task_id")
        list_id = _required(params, "list_id")
        body: dict = {}
        if params.get("move_custom_fields") is not None:
            body["move_custom_fields"] = bool(params["move_custom_fields"])
        if params.get("custom_fields_to_move"):
            body["custom_fields_to_move"] = [
                str(f) for f in params["custom_fields_to_move"]
            ]
        if params.get("status_mappings"):
            body["status_mappings"] = _status_mappings(params["status_mappings"])
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            _v3(team_id, "tasks", task_id, "home_list", list_id),
            json=body,
            headers=headers,
        )
        payload = _json_or_empty(resp)
        return {"moved": payload.get("data", payload)}

    def _time_estimates(
        self, method: str, params: dict, credentials: dict, allow_empty: bool
    ) -> dict:
        team_id = _required(params, "team_id")
        task_id = _required(params, "task_id")
        body = _estimate_entries(_required(params, "estimates"), allow_empty)
        http, headers = self._http(credentials)
        resp = http.request(
            method,
            _v3(team_id, "tasks", task_id, "time_estimates_by_user"),
            json=body,
            headers=headers,
        )
        payload = _json_or_empty(resp)
        return {"time_estimates": payload.get("data", payload)}

    def _update_time_estimates_by_user(self, params: dict, credentials: dict) -> dict:
        return self._time_estimates("PATCH", params, credentials, allow_empty=False)

    def _replace_time_estimates_by_user(self, params: dict, credentials: dict) -> dict:
        return self._time_estimates("PUT", params, credentials, allow_empty=True)

    # ── v3: Privacy and access ───────────────────────────────────

    def _update_object_access(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        object_type = _required(params, "object_type")
        if object_type not in ACL_OBJECT_TYPES:
            raise ExecutionError(
                BAD_REQUEST,
                f"object_type must be one of: {', '.join(ACL_OBJECT_TYPES)}",
            )
        object_id = _required(params, "object_id")
        body: dict = {}
        if params.get("private") is not None:
            body["private"] = bool(params["private"])
        if params.get("entries"):
            body["entries"] = _acl_entries(params["entries"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_object_access requires private or entries"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            _v3(team_id, object_type, object_id, "acls"),
            json=body,
            headers=headers,
        )
        return {
            "object_type": object_type,
            "object_id": str(object_id),
            "result": _json_or_empty(resp),
        }

    # ── v3: Attachments ──────────────────────────────────────────

    _ATTACHMENT_ENTITIES = {"task": "attachments", "custom_field": "custom_fields"}

    def _attachment_entity(self, params: dict) -> str:
        entity_type = params.get("entity_type") or "task"
        if entity_type not in self._ATTACHMENT_ENTITIES:
            raise ExecutionError(
                BAD_REQUEST, "entity_type must be one of: task, custom_field"
            )
        return self._ATTACHMENT_ENTITIES[entity_type]

    def _list_attachments(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        entity = self._attachment_entity(params)
        entity_id = _required(params, "entity_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, entity, entity_id, "attachments"),
            params=_cursor_query(params) or None,
            headers=headers,
        )
        return _cursor_page(payload, "attachments")

    def _upload_attachment(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        entity = self._attachment_entity(params)
        entity_id = _required(params, "entity_id")
        filename = str(_required(params, "filename"))
        content = _decode_upload(_required(params, "content_base64"))
        content_type = params.get("content_type") or "application/octet-stream"
        http, headers = self._http(credentials)
        resp = http.request(
            "POST",
            _v3(team_id, entity, entity_id, "attachments"),
            files={"attachment": (filename, content, content_type)},
            data={"filename": filename},
            headers=headers,
        )
        return {"attachment": _json_or_empty(resp)}

    # ── v3: Audit logs ───────────────────────────────────────────

    def _query_audit_logs(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        body: dict = {}
        if params.get("applicability"):
            body["applicability"] = params["applicability"]
        filt: dict = {}
        for src, dst in (
            ("user_ids", "userId"),
            ("user_emails", "userEmail"),
        ):
            if params.get(src):
                filt[dst] = [str(v) for v in params[src]]
        for src, dst in (("event_type", "eventType"), ("event_status", "eventStatus")):
            if params.get(src):
                filt[dst] = params[src]
        for src, dst in (("start_time", "startTime"), ("end_time", "endTime")):
            if params.get(src) is not None:
                filt[dst] = _to_int(params[src], src)
        if filt:
            body["filter"] = filt
        page: dict = {}
        if params.get("page_rows") is not None:
            page["pageRows"] = _clamp(params["page_rows"], 1, 1000)
        if params.get("page_timestamp") is not None:
            page["pageTimestamp"] = _to_int(params["page_timestamp"], "page_timestamp")
        if params.get("page_direction"):
            page["pageDirection"] = params["page_direction"]
        if page:
            body["pagination"] = page
        http, headers = self._http(credentials)
        payload = http.post_json(_v3(team_id, "auditlogs"), json=body, headers=headers)
        return {"audit_logs": payload or {}}

    # ── v3: Chat channels ────────────────────────────────────────

    def _list_chat_channels(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        query = _cursor_query(params)
        if params.get("description_format"):
            query["description_format"] = params["description_format"]
        for f in ("is_follower", "include_closed"):
            if params.get(f) is not None:
                query[f] = _flag(params[f])
        if params.get("with_message_since") is not None:
            query["with_message_since"] = str(
                _to_int(params["with_message_since"], "with_message_since")
            )
        if params.get("channel_types"):
            query["channel_types"] = [str(t) for t in params["channel_types"]]
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "chat", "channels"), params=query or None, headers=headers
        )
        return _cursor_page(payload, "channels")

    def _channel_body(self, params: dict) -> dict:
        body: dict = {}
        for f in ("name", "description", "topic", "visibility"):
            if params.get(f):
                body[f] = params[f]
        if params.get("user_ids"):
            body["user_ids"] = [str(u) for u in params["user_ids"]]
        return body

    def _create_chat_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        _required(params, "name")
        body = self._channel_body(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "channels"), json=body, headers=headers
        )
        payload = payload or {}
        return {"channel": payload.get("data", payload)}

    def _create_location_chat_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        body = self._channel_body(params)
        body.pop("name", None)
        body["location"] = _chat_location(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "channels", "location"), json=body, headers=headers
        )
        payload = payload or {}
        return {"channel": payload.get("data", payload)}

    def _create_direct_message(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        user_ids = [str(u) for u in params.get("user_ids") or []]
        if len(user_ids) > 15:
            raise ExecutionError(BAD_REQUEST, "user_ids accepts at most 15 users")
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "channels", "direct_message"),
            json={"user_ids": user_ids},
            headers=headers,
        )
        payload = payload or {}
        return {"channel": payload.get("data", payload)}

    def _get_chat_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        query: dict = {}
        if params.get("description_format"):
            query["description_format"] = params["description_format"]
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "chat", "channels", channel_id),
            params=query or None,
            headers=headers,
        )
        return {"channel": payload.get("data", payload)}

    def _update_chat_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        body = self._channel_body(params)
        body.pop("user_ids", None)
        if params.get("location_id") or params.get("location_type"):
            body["location"] = _chat_location(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_chat_channel requires at least one field"
            )
        if params.get("content_format"):
            body["content_format"] = params["content_format"]
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            _v3(team_id, "chat", "channels", channel_id),
            json=body,
            headers=headers,
        )
        payload = _json_or_empty(resp)
        return {"channel": payload.get("data", payload)}

    def _delete_chat_channel(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", _v3(team_id, "chat", "channels", channel_id), headers=headers
        )
        return {"deleted_channel_id": str(channel_id)}

    def _list_chat_channel_followers(self, params: dict, credentials: dict) -> dict:
        return self._channel_users("followers", params, credentials)

    def _list_chat_channel_members(self, params: dict, credentials: dict) -> dict:
        return self._channel_users("members", params, credentials)

    def _channel_users(self, kind: str, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "chat", "channels", channel_id, kind),
            params=_cursor_query(params) or None,
            headers=headers,
        )
        return _cursor_page(payload, kind)

    # ── v3: Chat messages ────────────────────────────────────────

    def _message_body(self, params: dict) -> dict:
        msg_type = params.get("type") or "message"
        if msg_type not in ("message", "post"):
            raise ExecutionError(BAD_REQUEST, "type must be one of: message, post")
        body: dict = {"type": msg_type, "content": _required(params, "content")}
        if params.get("content_format"):
            body["content_format"] = params["content_format"]
        for f in ("assignee", "group_assignee"):
            if params.get(f):
                body[f] = str(params[f])
        if params.get("followers"):
            followers = [str(u) for u in params["followers"]]
            if len(followers) > 10:
                raise ExecutionError(BAD_REQUEST, "followers accepts at most 10 users")
            body["followers"] = followers
        if msg_type == "post":
            body["post_data"] = {
                "title": _required(params, "post_title"),
                "subtype": {"id": str(_required(params, "post_subtype_id"))},
            }
        return body

    def _list_chat_messages(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        query = _cursor_query(params)
        if params.get("content_format"):
            query["content_format"] = params["content_format"]
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "chat", "channels", channel_id, "messages"),
            params=query or None,
            headers=headers,
        )
        return _cursor_page(payload, "messages")

    def _send_chat_message(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        channel_id = _required(params, "channel_id")
        body = self._message_body(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "channels", channel_id, "messages"),
            json=body,
            headers=headers,
        )
        return {"message": payload or {}}

    def _update_chat_message(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        body: dict = {}
        for f in ("content", "content_format"):
            if params.get(f):
                body[f] = params[f]
        for f in ("assignee", "group_assignee"):
            if params.get(f):
                body[f] = str(params[f])
        if params.get("resolved") is not None:
            body["resolved"] = bool(params["resolved"])
        post: dict = {}
        if params.get("post_title"):
            post["title"] = params["post_title"]
        if params.get("post_subtype_id"):
            post["subtype"] = {"id": str(params["post_subtype_id"])}
        if post:
            body["post_data"] = post
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_chat_message requires at least one field"
            )
        http, headers = self._http(credentials)
        resp = http.request(
            "PATCH",
            _v3(team_id, "chat", "messages", message_id),
            json=body,
            headers=headers,
        )
        return {"message": _json_or_empty(resp)}

    def _delete_chat_message(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        http, headers = self._http(credentials)
        http.request(
            "DELETE", _v3(team_id, "chat", "messages", message_id), headers=headers
        )
        return {"deleted_message_id": str(message_id)}

    def _message_listing(
        self, kind: str, key: str, params: dict, credentials: dict
    ) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        query = _cursor_query(params)
        if kind == "replies" and params.get("content_format"):
            query["content_format"] = params["content_format"]
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "chat", "messages", message_id, kind),
            params=query or None,
            headers=headers,
        )
        return _cursor_page(payload, key)

    def _list_chat_message_reactions(self, params: dict, credentials: dict) -> dict:
        return self._message_listing("reactions", "reactions", params, credentials)

    def _list_chat_message_replies(self, params: dict, credentials: dict) -> dict:
        return self._message_listing("replies", "replies", params, credentials)

    def _list_chat_message_tagged_users(self, params: dict, credentials: dict) -> dict:
        return self._message_listing("tagged_users", "users", params, credentials)

    def _add_chat_message_reaction(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        reaction = str(_required(params, "reaction")).lower()
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "messages", message_id, "reactions"),
            json={"reaction": reaction},
            headers=headers,
        )
        return {"reaction": payload or {"reaction": reaction}}

    def _delete_chat_message_reaction(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        reaction = str(_required(params, "reaction")).lower()
        http, headers = self._http(credentials)
        http.request(
            "DELETE",
            _v3(team_id, "chat", "messages", message_id, "reactions", reaction),
            headers=headers,
        )
        return {"message_id": str(message_id), "deleted_reaction": reaction}

    def _send_chat_reply(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        message_id = _required(params, "message_id")
        body = self._message_body(params)
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "chat", "messages", message_id, "replies"),
            json=body,
            headers=headers,
        )
        return {"message": payload or {}}

    def _list_post_subtypes(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        comment_type = params.get("comment_type") or "post"
        if comment_type not in ("post", "ai", "syncup", "ai_via_brain"):
            raise ExecutionError(
                BAD_REQUEST,
                "comment_type must be one of: post, ai, syncup, ai_via_brain",
            )
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "comments", "types", comment_type, "subtypes"),
            headers=headers,
        )
        if isinstance(payload, dict):
            payload = payload.get("data", payload)
        return {"subtypes": payload}

    # ── v3: Docs ─────────────────────────────────────────────────

    def _search_docs(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        query: dict = {}
        if params.get("cursor"):
            query["cursor"] = str(params["cursor"])
        if params.get("limit") is not None:
            query["limit"] = str(_clamp(params["limit"], 10, 100))
        for f in ("id", "parent_id", "parent_type"):
            if params.get(f):
                query[f] = str(params[f])
        if params.get("creator") is not None:
            query["creator"] = str(_to_int(params["creator"]))
        for f in ("deleted", "archived"):
            if params.get(f) is not None:
                query[f] = _flag(params[f])
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "docs"), params=query or None, headers=headers
        )
        return {
            "docs": payload.get("docs", []),
            "next_cursor": payload.get("next_cursor"),
        }

    def _create_doc(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        body: dict = {"name": _required(params, "name")}
        if params.get("parent_id") or params.get("parent_type") is not None:
            body["parent"] = {
                "id": str(_required(params, "parent_id")),
                "type": _doc_parent_type(_required(params, "parent_type")),
            }
        if params.get("visibility"):
            body["visibility"] = params["visibility"]
        if params.get("create_page") is not None:
            body["create_page"] = bool(params["create_page"])
        http, headers = self._http(credentials)
        payload = http.post_json(_v3(team_id, "docs"), json=body, headers=headers)
        return {"doc": payload or {}}

    def _get_doc(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        http, headers = self._http(credentials)
        return {"doc": http.get_json(_v3(team_id, "docs", doc_id), headers=headers)}

    def _doc_depth_query(self, params: dict) -> dict:
        query: dict = {}
        if params.get("max_page_depth") is not None:
            query["max_page_depth"] = str(
                _to_int(params["max_page_depth"], "max_page_depth")
            )
        return query

    def _doc_pages_query(self, params: dict) -> dict:
        query = self._doc_depth_query(params)
        if params.get("content_format"):
            query["content_format"] = params["content_format"]
        return query

    def _get_doc_page_listing(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        query = self._doc_depth_query(params)
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "docs", doc_id, "page_listing"),
            params=query or None,
            headers=headers,
        )
        return {"pages": payload if isinstance(payload, list) else []}

    def _list_doc_pages(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "docs", doc_id, "pages"),
            params=self._doc_pages_query(params) or None,
            headers=headers,
        )
        return {"pages": payload if isinstance(payload, list) else []}

    def _create_doc_page(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        body: dict = {"name": _required(params, "name")}
        for f in ("parent_page_id", "sub_title", "content", "content_format"):
            if params.get(f):
                body[f] = params[f]
        http, headers = self._http(credentials)
        payload = http.post_json(
            _v3(team_id, "docs", doc_id, "pages"), json=body, headers=headers
        )
        return {"page": payload or {}}

    def _get_doc_page(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        page_id = _required(params, "page_id")
        query: dict = {}
        if params.get("content_format"):
            query["content_format"] = params["content_format"]
        http, headers = self._http(credentials)
        payload = http.get_json(
            _v3(team_id, "docs", doc_id, "pages", page_id),
            params=query or None,
            headers=headers,
        )
        return {"page": payload}

    def _update_doc_page(self, params: dict, credentials: dict) -> dict:
        team_id = _required(params, "team_id")
        doc_id = _required(params, "doc_id")
        page_id = _required(params, "page_id")
        body: dict = {}
        for f in ("name", "sub_title", "content"):
            if params.get(f) is not None:
                body[f] = params[f]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_doc_page requires name, sub_title or content"
            )
        for f in ("content_edit_mode", "content_format"):
            if params.get(f):
                body[f] = params[f]
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            _v3(team_id, "docs", doc_id, "pages", page_id),
            json=body,
            headers=headers,
        )
        return {
            "doc_id": str(doc_id),
            "page_id": str(page_id),
            "page": _json_or_empty(resp),
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value, low: int, high: int) -> int:
    n = _to_int(value, "limit") if value is not None else low
    return max(low, min(n, high))


def _seg(value) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {value!r}")
    return quote(text, safe="")


def _flag(value) -> str:
    return "true" if value else "false"


def _custom_task_query(params: dict) -> dict:
    if params.get("custom_task_ids") and params.get("team_id"):
        return {"custom_task_ids": "true", "team_id": str(params["team_id"])}
    return {}


def _require_any(params: dict, names: tuple, capability: str) -> None:
    if not any(params.get(n) not in (None, "") for n in names):
        raise ExecutionError(
            BAD_REQUEST, f"{capability} requires one of: {', '.join(names)}"
        )


def _to_int(value, name: str = "user id") -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ExecutionError(
            BAD_REQUEST, f"expected integer {name}, got {value!r}"
        ) from exc


ACL_OBJECT_TYPES = (
    "task",
    "list",
    "folder",
    "space",
    "view",
    "doc",
    "page",
    "dashboard",
    "goal",
    "goalFolder",
    "whiteboard",
    "customField",
    "form",
)

GUEST_PERMISSION_LEVELS = ("read", "comment", "edit", "create")

_DOC_PARENT_TYPES = {
    "space": 4,
    "folder": 5,
    "list": 6,
    "everything": 7,
    "workspace": 12,
}


def _v3(team_id, *segments) -> str:
    path = "".join(f"/{_seg(s)}" for s in segments)
    return f"{API_V3_BASE}/workspaces/{_seg(team_id)}{path}"


def _json_or_empty(resp) -> Any:
    return resp.json() if resp.content else {}


def _cursor_query(params: dict) -> dict:
    query: dict = {}
    if params.get("cursor"):
        query["cursor"] = str(params["cursor"])
    if params.get("limit") is not None:
        query["limit"] = str(_clamp(params["limit"], 1, 100))
    return query


def _cursor_page(payload: dict, key: str) -> dict:
    payload = payload or {}
    return {key: payload.get("data", []), "next_cursor": payload.get("next_cursor")}


def _status_mappings(mappings) -> list:
    if not isinstance(mappings, list):
        raise ExecutionError(BAD_REQUEST, "status_mappings must be a list")
    out = []
    for m in mappings:
        if not isinstance(m, dict):
            raise ExecutionError(BAD_REQUEST, "status_mappings entries must be objects")
        out.append(
            {
                "source_status_id": str(_required(m, "source_status_id")),
                "destination_status_id": str(_required(m, "destination_status_id")),
            }
        )
    return out


def _estimate_entries(entries, allow_empty: bool) -> list:
    if not isinstance(entries, list) or (not entries and not allow_empty):
        raise ExecutionError(BAD_REQUEST, "estimates must be a non-empty list")
    if len(entries) > _MAX_ESTIMATES:
        raise ExecutionError(
            BAD_REQUEST, f"estimates accepts at most {_MAX_ESTIMATES} entries"
        )
    out = []
    for e in entries:
        if not isinstance(e, dict):
            raise ExecutionError(BAD_REQUEST, "estimates entries must be objects")
        assignee = _required(e, "assignee")
        if assignee != "unassigned":
            assignee = _to_int(assignee)
        time = _to_int(_required(e, "time"), "time")
        if time < 0:
            raise ExecutionError(BAD_REQUEST, "time must be zero or more")
        out.append({"assignee": assignee, "time": time})
    return out


def _acl_entries(entries) -> list:
    if not isinstance(entries, list):
        raise ExecutionError(BAD_REQUEST, "entries must be a list")
    out = []
    for e in entries:
        if not isinstance(e, dict):
            raise ExecutionError(BAD_REQUEST, "entries must be objects")
        kind = _required(e, "kind")
        if kind not in ("user", "group"):
            raise ExecutionError(BAD_REQUEST, "entry kind must be user or group")
        entry: dict = {"kind": kind, "id": str(_required(e, "id"))}
        if e.get("permission_level") is not None:
            level = _to_int(e["permission_level"], "permission_level")
            if level not in (1, 3, 4, 5):
                raise ExecutionError(
                    BAD_REQUEST, "permission_level must be one of: 1, 3, 4, 5"
                )
            entry["permission_level"] = level
        out.append(entry)
    return out


def _chat_location(params: dict) -> dict:
    location_type = _required(params, "location_type")
    if location_type not in ("space", "folder", "list"):
        raise ExecutionError(
            BAD_REQUEST, "location_type must be one of: space, folder, list"
        )
    return {"id": str(_required(params, "location_id")), "type": location_type}


def _doc_parent_type(value) -> int:
    if isinstance(value, str) and value.lower() in _DOC_PARENT_TYPES:
        return _DOC_PARENT_TYPES[value.lower()]
    try:
        n = int(value)
    except (TypeError, ValueError) as exc:
        raise ExecutionError(BAD_REQUEST, f"invalid parent_type: {value!r}") from exc
    if n not in _DOC_PARENT_TYPES.values():
        raise ExecutionError(BAD_REQUEST, f"invalid parent_type: {value!r}")
    return n


def _decode_upload(value) -> bytes:
    try:
        raw = base64.b64decode(str(value), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ExecutionError(BAD_REQUEST, "content_base64 is not valid base64") from exc
    if len(raw) > _MAX_UPLOAD_BYTES:
        raise ExecutionError(BAD_REQUEST, "attachment exceeds the 10 MB upload limit")
    return raw
