"""Monday.com connector adapter — pure business logic, no gRPC/proto."""

import json
from typing import Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    probe_verify,
)

API_URL = "https://api.monday.com/v2"
API_VERSION = "2026-10"

# Monday items don't carry a top-level priority field — priority is just one of
# many "status"-style columns whose ids and labels are defined per board. The
# default Monday template ships a column with id ``priority`` whose options are
# Critical / High / Medium / Low; the canonical label map below normalises the
# common labels we see in the wild. Anything outside this set is left alone
# and surfaces only as the raw ``column_values`` entry.
_MONDAY_PRIORITY_LABEL_MAP = {
    "critical": "urgent",
    "urgent": "urgent",
    "high": "high",
    "medium": "normal",
    "normal": "normal",
    "low": "low",
    "none": "none",
    "": "none",
}


def _label_priority(native_value) -> Optional[str]:
    """Map a Monday status-column priority label to a canonical label.

    ``native_value`` is the human-readable text from the column (e.g. "High").
    Returns ``None`` for unrecognised labels rather than guessing — Monday
    boards routinely customise these options."""
    if native_value is None:
        return None
    if not isinstance(native_value, str):
        return None
    return _MONDAY_PRIORITY_LABEL_MAP.get(native_value.strip().lower())


def _annotate_priority(item: dict) -> dict:
    """Attach `priority_label` to a Monday item when a standard priority
    column is detected.

    Monday stores per-board column data on ``column_values``. We probe for a
    column whose id matches ``priority`` (the Monday default) or whose id
    contains ``priority`` and whose type looks status-shaped (``color`` /
    ``status``). When the value text matches one of the labels in
    ``_MONDAY_PRIORITY_LABEL_MAP`` we attach the canonical equivalent."""
    if not isinstance(item, dict):
        return item
    columns = item.get("column_values")
    if not isinstance(columns, list):
        return item

    for col in columns:
        if not isinstance(col, dict):
            continue
        col_id = (col.get("id") or "").lower()
        col_type = (col.get("type") or "").lower()
        is_priority_column = col_id == "priority" or (
            "priority" in col_id and col_type in {"color", "status"}
        )
        if not is_priority_column:
            continue
        label = _label_priority(col.get("text"))
        if label:
            item["priority_label"] = label
        return item
    return item


_USER_FIELDS = "id name email url status user_config { kind }"


def _with_legacy_user_flags(user):
    """Derive the ``is_admin`` and ``enabled`` keys that API 2026-10 removed
    from ``User`` so existing callers keep the same response shape."""
    if not isinstance(user, dict):
        return user
    kind = (user.get("user_config") or {}).get("kind")
    if kind is not None:
        user["is_admin"] = kind == "admin"
    if user.get("status") is not None:
        user["enabled"] = user["status"] == "ACTIVE"
    return user


def _ids(values) -> list:
    return [str(v) for v in values]


def _int_id(value, name: str) -> int:
    try:
        return int(str(value))
    except ValueError:
        raise ExecutionError(BAD_REQUEST, f"{name} must be numeric")


def _require(params: dict, *names: str) -> None:
    missing = [n for n in names if params.get(n) in (None, "", [])]
    if not missing:
        return
    if len(names) == 1:
        raise ExecutionError(BAD_REQUEST, f"{names[0]} is required")
    if len(names) == 2:
        joined = f"{names[0]} and {names[1]}"
    else:
        joined = ", ".join(names[:-1]) + f", and {names[-1]}"
    raise ExecutionError(BAD_REQUEST, f"{joined} are required")


_FORM_QUESTION_FIELDS = "id type title description required visible options { label }"
_FORM_FIELDS = (
    "id token title description active type ownerId isAnonymous builtWithAI"
    " appearance { primaryColor showProgressBar }"
    " features { responseLimit { enabled limit } }"
    f" questions {{ {_FORM_QUESTION_FIELDS} }} tags {{ id name columnId }}"
)

_MANAGED_COLUMN_FIELDS = (
    "id title description state revision created_at created_by"
    " updated_at updated_by settings_json"
)

_OBJECT_FIELDS = (
    "id name description state privacy_kind creator folder_id workspace_id"
    " updated_at owners { id name } subscribers { id name }"
)
_OBJECT_RELATION_FIELDS = "id source_object_id target_id target_object_type kind"

_OBJECT_SCHEMA_FIELDS = (
    "id name description revision parent_id connected_boards_count"
    " created_at updated_at"
    " columns { id title type description settings"
    " policy { can_override cannot_delete read_only } }"
)

_ARTICLE_METADATA_FIELDS = "object_id name privacy_kind workspace_id folder_id state"
_ARTICLE_BLOCK_FIELDS = "id type content"

_TIMELINE_ITEM_FIELDS = (
    "id type title content created_at custom_activity_id user { id name }"
)

_WORK_SCHEDULE_FIELDS = (
    "id name is_default days { week_day is_active start_time end_time }"
)
_TIME_OFF_FIELDS = "id name is_default entries { id name start end }"
_RESULT_FIELDS = "success error { code message }"
_ASSIGNMENT_FIELDS = (
    "users { user_id success error { code message } }"
    " teams { team_id success error { code message } }"
)


def _pick(source: dict, keys) -> dict:
    return {k: source[k] for k in keys if source.get(k) is not None}


_TYPED_COLUMN_FIELDS = "id title type description width revision settings"

_DEPENDENCY_FIELDS = "item_id predecessors { source_item_id dependency_type lag }"


class MondayAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "monday.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "monday.get_me": self._get_me,
            "monday.list_users": self._list_users,
            "monday.list_teams": self._list_teams,
            "monday.list_workspaces": self._list_workspaces,
            "monday.list_boards": self._list_boards,
            "monday.get_board": self._get_board,
            "monday.create_board": self._create_board,
            "monday.archive_board": self._archive_board,
            "monday.duplicate_board": self._duplicate_board,
            "monday.list_columns": self._list_columns,
            "monday.create_column": self._create_column,
            "monday.list_groups": self._list_groups,
            "monday.create_group": self._create_group,
            "monday.delete_group": self._delete_group,
            "monday.duplicate_group": self._duplicate_group,
            "monday.list_items": self._list_items,
            "monday.list_items_by_column_values": self._list_items_by_column_values,
            "monday.get_item": self._get_item,
            "monday.create_item": self._create_item,
            "monday.update_item": self._update_item,
            "monday.delete_item": self._delete_item,
            "monday.archive_item": self._archive_item,
            "monday.move_item_to_group": self._move_item_to_group,
            "monday.move_item_to_board": self._move_item_to_board,
            "monday.list_subitems": self._list_subitems,
            "monday.create_subitem": self._create_subitem,
            "monday.list_updates": self._list_updates,
            "monday.create_update": self._create_update,
            "monday.delete_update": self._delete_update,
            "monday.like_update": self._like_update,
            "monday.create_notification": self._create_notification,
            "monday.list_tags": self._list_tags,
            "monday.list_webhooks": self._list_webhooks,
            "monday.create_webhook": self._create_webhook,
            "monday.delete_webhook": self._delete_webhook,
            "monday.get_account": self._get_account,
            "monday.invite_users": self._invite_users,
            "monday.activate_users": self._activate_users,
            "monday.deactivate_users": self._deactivate_users,
            "monday.update_users_role": self._update_users_role,
            "monday.update_users": self._update_users,
            "monday.update_users_email_domain": self._update_users_email_domain,
            "monday.clear_users_department": self._clear_users_department,
            "monday.create_team": self._create_team,
            "monday.delete_team": self._delete_team,
            "monday.add_users_to_team": self._add_users_to_team,
            "monday.remove_users_from_team": self._remove_users_from_team,
            "monday.assign_team_owners": self._assign_team_owners,
            "monday.remove_team_owners": self._remove_team_owners,
            "monday.create_workspace": self._create_workspace,
            "monday.update_workspace": self._update_workspace,
            "monday.delete_workspace": self._delete_workspace,
            "monday.add_users_to_workspace": self._add_users_to_workspace,
            "monday.delete_users_from_workspace": self._delete_users_from_workspace,
            "monday.add_teams_to_workspace": self._add_teams_to_workspace,
            "monday.delete_teams_from_workspace": self._delete_teams_from_workspace,
            "monday.list_folders": self._list_folders,
            "monday.create_folder": self._create_folder,
            "monday.update_folder": self._update_folder,
            "monday.delete_folder": self._delete_folder,
            "monday.update_board": self._update_board,
            "monday.delete_board": self._delete_board,
            "monday.change_board_kind": self._change_board_kind,
            "monday.set_board_permission": self._set_board_permission,
            "monday.update_users_board_role": self._update_users_board_role,
            "monday.update_teams_board_role": self._update_teams_board_role,
            "monday.add_users_to_board": self._add_users_to_board,
            "monday.delete_subscribers_from_board": self._delete_subscribers_from_board,
            "monday.add_teams_to_board": self._add_teams_to_board,
            "monday.delete_teams_from_board": self._delete_teams_from_board,
            "monday.list_board_activity_logs": self._list_board_activity_logs,
            "monday.list_views": self._list_views,
            "monday.create_view": self._create_view,
            "monday.update_view": self._update_view,
            "monday.delete_view": self._delete_view,
            "monday.duplicate_view": self._duplicate_view,
            "monday.restore_view": self._restore_view,
            "monday.change_column_value": self._change_column_value,
            "monday.change_simple_column_value": self._change_simple_column_value,
            "monday.change_column_title": self._change_column_title,
            "monday.change_column_metadata": self._change_column_metadata,
            "monday.update_column": self._update_column,
            "monday.delete_column": self._delete_column,
            "monday.update_group": self._update_group,
            "monday.archive_group": self._archive_group,
            "monday.list_items_by_ids": self._list_items_by_ids,
            "monday.duplicate_item": self._duplicate_item,
            "monday.change_item_position": self._change_item_position,
            "monday.clear_item_updates": self._clear_item_updates,
            "monday.set_item_description": self._set_item_description,
            "monday.list_assets": self._list_assets,
            "monday.list_board_updates": self._list_board_updates,
            "monday.list_replies": self._list_replies,
            "monday.edit_update": self._edit_update,
            "monday.unlike_update": self._unlike_update,
            "monday.pin_update": self._pin_update,
            "monday.unpin_update": self._unpin_update,
            "monday.list_notifications": self._list_notifications,
            "monday.create_or_get_tag": self._create_or_get_tag,
            "monday.list_docs": self._list_docs,
            "monday.create_doc": self._create_doc,
            "monday.delete_doc": self._delete_doc,
            "monday.duplicate_doc": self._duplicate_doc,
            "monday.update_doc_name": self._update_doc_name,
            "monday.add_doc_markdown": self._add_doc_markdown,
            "monday.import_doc_from_html": self._import_doc_from_html,
            "monday.export_doc_markdown": self._export_doc_markdown,
            "monday.get_doc_version_history": self._get_doc_version_history,
            "monday.list_doc_blocks": self._list_doc_blocks,
            "monday.create_doc_block": self._create_doc_block,
            "monday.update_doc_block": self._update_doc_block,
            "monday.delete_doc_block": self._delete_doc_block,
            "monday.update_board_hierarchy": self._update_board_hierarchy,
            "monday.create_board_export": self._create_board_export,
            "monday.get_board_export_status": self._get_board_export_status,
            "monday.create_view_table": self._create_view_table,
            "monday.update_view_table": self._update_view_table,
            "monday.get_view_schema": self._get_view_schema,
            "monday.get_column_type_schema": self._get_column_type_schema,
            "monday.create_doc_blocks": self._create_doc_blocks,
            "monday.get_doc_version_diff": self._get_doc_version_diff,
            "monday.update_item_assets": self._update_item_assets,
            "monday.create_dashboard": self._create_dashboard,
            "monday.update_dashboard": self._update_dashboard,
            "monday.update_dashboard_hierarchy": self._update_dashboard_hierarchy,
            "monday.delete_dashboard": self._delete_dashboard,
            "monday.create_widget": self._create_widget,
            "monday.delete_widget": self._delete_widget,
            "monday.get_widgets_schema": self._get_widgets_schema,
            "monday.list_departments": self._list_departments,
            "monday.create_department": self._create_department,
            "monday.update_department": self._update_department,
            "monday.delete_department": self._delete_department,
            "monday.assign_department_members": self._assign_department_members,
            "monday.assign_department_owner": self._assign_department_owner,
            "monday.unassign_department_owners": self._unassign_department_owners,
            "monday.list_favorites": self._list_favorites,
            "monday.create_favorite": self._create_favorite,
            "monday.update_favorite_position": self._update_favorite_position,
            "monday.delete_favorite": self._delete_favorite,
            "monday.search_items": self._search_items,
            "monday.search_boards": self._search_boards,
            "monday.search_docs": self._search_docs,
            "monday.search_users": self._search_users,
            "monday.search_workspaces": self._search_workspaces,
            "monday.search_updates": self._search_updates,
            "monday.search_timeline_items": self._search_timeline_items,
            "monday.aggregate_board": self._aggregate_board,
            "monday.list_account_roles": self._list_account_roles,
            "monday.list_user_configs": self._list_user_configs,
            "monday.list_user_activity_logs": self._list_user_activity_logs,
            "monday.get_api_versions": self._get_api_versions,
            "monday.get_complexity": self._get_complexity,
            "monday.list_update_viewers": self._list_update_viewers,
            "monday.get_board_mute_settings": self._get_board_mute_settings,
            "monday.update_board_mute_settings": self._update_board_mute_settings,
            "monday.get_notification_settings": self._get_notification_settings,
            "monday.use_template": self._use_template,
            "monday.get_template_installation_status": self._get_template_installation_status,
            "monday.list_audit_logs": self._list_audit_logs,
            "monday.list_audit_events": self._list_audit_events,
            "monday.get_platform_api_usage": self._get_platform_api_usage,
            "monday.list_notetaker_meetings": self._list_notetaker_meetings,
            "monday.list_enrollable_sequences": self._list_enrollable_sequences,
            "monday.enroll_items_in_sequence": self._enroll_items_in_sequence,
            "monday.run_ai_prompt": self._run_ai_prompt,
            "monday.get_board_validations": self._get_board_validations,
            "monday.add_required_column": self._add_required_column,
            "monday.remove_required_column": self._remove_required_column,
            "monday.create_validation_rule": self._create_validation_rule,
            "monday.update_validation_rule": self._update_validation_rule,
            "monday.delete_validation_rule": self._delete_validation_rule,
            "monday.get_form": self._get_form,
            "monday.create_form": self._create_form,
            "monday.update_form": self._update_form,
            "monday.update_form_settings": self._update_form_settings,
            "monday.activate_form": self._activate_form,
            "monday.deactivate_form": self._deactivate_form,
            "monday.set_form_password": self._set_form_password,
            "monday.shorten_form_url": self._shorten_form_url,
            "monday.create_form_question": self._create_form_question,
            "monday.update_form_question": self._update_form_question,
            "monday.delete_form_question": self._delete_form_question,
            "monday.create_form_tag": self._create_form_tag,
            "monday.delete_form_tag": self._delete_form_tag,
            "monday.list_managed_columns": self._list_managed_columns,
            "monday.create_status_managed_column": self._create_status_managed_column,
            "monday.create_dropdown_managed_column": self._create_dropdown_managed_column,
            "monday.update_status_managed_column": self._update_status_managed_column,
            "monday.update_dropdown_managed_column": self._update_dropdown_managed_column,
            "monday.activate_managed_column": self._activate_managed_column,
            "monday.deactivate_managed_column": self._deactivate_managed_column,
            "monday.delete_managed_column": self._delete_managed_column,
            "monday.attach_status_managed_column": self._attach_status_managed_column,
            "monday.attach_dropdown_managed_column": self._attach_dropdown_managed_column,
            "monday.list_object_types": self._list_object_types,
            "monday.list_objects": self._list_objects,
            "monday.create_object": self._create_object,
            "monday.update_object": self._update_object,
            "monday.add_subscribers_to_object": self._add_subscribers_to_object,
            "monday.archive_object": self._archive_object,
            "monday.delete_object": self._delete_object,
            "monday.list_object_relations": self._list_object_relations,
            "monday.create_object_relations": self._create_object_relations,
            "monday.delete_object_relations": self._delete_object_relations,
            "monday.list_object_schemas": self._list_object_schemas,
            "monday.create_object_schema": self._create_object_schema,
            "monday.update_object_schema": self._update_object_schema,
            "monday.delete_object_schema": self._delete_object_schema,
            "monday.create_object_schema_columns": self._create_object_schema_columns,
            "monday.update_object_schema_columns": self._update_object_schema_columns,
            "monday.delete_object_schema_columns": self._delete_object_schema_columns,
            "monday.set_object_schema_column_state": self._set_object_schema_column_state,
            "monday.bulk_object_schema_column_actions": self._bulk_object_schema_column_actions,
            "monday.connect_board_to_object_schema": self._connect_board_to_object_schema,
            "monday.detach_boards_from_object_schema": self._detach_boards_from_object_schema,
            "monday.list_articles": self._list_articles,
            "monday.list_article_blocks": self._list_article_blocks,
            "monday.search_knowledge_base": self._search_knowledge_base,
            "monday.create_article": self._create_article,
            "monday.publish_article": self._publish_article,
            "monday.delete_article": self._delete_article,
            "monday.create_portfolio": self._create_portfolio,
            "monday.create_project": self._create_project,
            "monday.convert_board_to_project": self._convert_board_to_project,
            "monday.connect_project_to_portfolio": self._connect_project_to_portfolio,
            "monday.list_directory_resources": self._list_directory_resources,
            "monday.update_directory_resource_attributes": self._update_directory_resource_attributes,
            "monday.list_custom_activities": self._list_custom_activities,
            "monday.create_custom_activity": self._create_custom_activity,
            "monday.delete_custom_activity": self._delete_custom_activity,
            "monday.get_item_timeline": self._get_item_timeline,
            "monday.get_timeline_item": self._get_timeline_item,
            "monday.create_timeline_item": self._create_timeline_item,
            "monday.delete_timeline_item": self._delete_timeline_item,
            "monday.list_work_schedules": self._list_work_schedules,
            "monday.list_time_off_schedules": self._list_time_off_schedules,
            "monday.get_resource_availability": self._get_resource_availability,
            "monday.get_availability_defaults": self._get_availability_defaults,
            "monday.list_user_pto": self._list_user_pto,
            "monday.create_work_schedules": self._create_work_schedules,
            "monday.update_work_schedule": self._update_work_schedule,
            "monday.delete_work_schedules": self._delete_work_schedules,
            "monday.assign_work_schedule": self._assign_work_schedule,
            "monday.unassign_work_schedule": self._unassign_work_schedule,
            "monday.create_time_off_schedules": self._create_time_off_schedules,
            "monday.update_time_off_schedule": self._update_time_off_schedule,
            "monday.delete_time_off_schedules": self._delete_time_off_schedules,
            "monday.assign_time_off_schedule": self._assign_time_off_schedule,
            "monday.unassign_time_off_schedule": self._unassign_time_off_schedule,
            "monday.create_time_off_entries": self._create_time_off_entries,
            "monday.update_time_off_entries": self._update_time_off_entries,
            "monday.delete_time_off_entries": self._delete_time_off_entries,
            "monday.create_pto_entries": self._create_pto_entries,
            "monday.update_pto_entries": self._update_pto_entries,
            "monday.delete_pto_entries": self._delete_pto_entries,
            "monday.bulk_archive_items": self._bulk_archive_items,
            "monday.bulk_delete_items": self._bulk_delete_items,
            "monday.get_job_status": self._get_job_status,
            "monday.get_items_history": self._get_items_history,
            "monday.create_status_column": self._create_status_column,
            "monday.update_status_column": self._update_status_column,
            "monday.create_dropdown_column": self._create_dropdown_column,
            "monday.update_dropdown_column": self._update_dropdown_column,
            "monday.update_notification_setting": self._update_notification_setting,
            "monday.delete_doc_blocks": self._delete_doc_blocks,
            "monday.update_article_block": self._update_article_block,
            "monday.publish_object": self._publish_object,
            "monday.unpublish_object": self._unpublish_object,
            "monday.list_board_automations": self._list_board_automations,
            "monday.delete_board_automation": self._delete_board_automation,
            "monday.list_board_dependencies": self._list_board_dependencies,
            "monday.get_item_dependencies": self._get_item_dependencies,
            "monday.list_sprints": self._list_sprints,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _graphql(
        self,
        query: str,
        credentials: dict,
        variables: Optional[dict] = None,
        idempotency_key: Optional[str] = None,
    ) -> dict:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "missing access_token")
        headers = {
            "Authorization": token,
            "Content-Type": "application/json",
            "API-Version": API_VERSION,
        }
        if idempotency_key:
            headers["Idempotency-Key"] = str(idempotency_key)
        body: dict = {"query": query}
        if variables:
            body["variables"] = variables

        http = self._http_factory()
        resp = http.post(API_URL, headers=headers, json=body)
        data = resp.json()

        if "errors" in data:
            err_msg = data["errors"][0].get("message", "unknown error")
            if "not found" in err_msg.lower():
                raise ExecutionError(NOT_FOUND, err_msg)
            if "authentication" in err_msg.lower() or "unauthorized" in err_msg.lower():
                raise ExecutionError(INVALID_TOKEN, err_msg)
            raise ExecutionError(UPSTREAM_ERROR, err_msg)

        return data.get("data", {})

    # ── Capabilities ──────────────────────────────────────────────

    def _list_boards(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int!, $page: Int, $ids: [ID!], $workspace_ids: [ID], $state: State, $board_kind: BoardKind, $order_by: BoardsOrderBy) {
                boards(
                    limit: $limit
                    page: $page
                    ids: $ids
                    workspace_ids: $workspace_ids
                    state: $state
                    board_kind: $board_kind
                    order_by: $order_by
                ) {
                    id name description board_kind state workspace_id
                    columns { id title type }
                    groups { id title }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        if params.get("workspace_ids"):
            variables["workspace_ids"] = _ids(params["workspace_ids"])
        for key in ("state", "board_kind", "order_by"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(query, credentials, variables=variables)
        return {"boards": data.get("boards", [])}

    def _get_board(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        query = """
            query ($ids: [ID!]!) {
                boards(ids: $ids) {
                    id name description board_kind state
                    columns { id title type settings_str }
                    groups { id title color }
                    owners { id name email }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"ids": [str(board_id)]})
        boards = data.get("boards", [])
        if not boards:
            raise ExecutionError(NOT_FOUND, f"board {board_id} not found")
        return {"board": boards[0]}

    def _list_items(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        limit = params.get("limit", 25)
        item_fields = """
            id name state group { id title }
            column_values { id text value type }
            created_at updated_at
        """
        cursor = params.get("cursor")
        if cursor:
            query = f"""
                query ($cursor: String!, $limit: Int!) {{
                    next_items_page(cursor: $cursor, limit: $limit) {{
                        cursor
                        items {{ {item_fields} }}
                    }}
                }}
            """
            data = self._graphql(
                query, credentials, variables={"cursor": cursor, "limit": limit}
            )
            page = data.get("next_items_page") or {}
        else:
            query = f"""
                query ($board_id: [ID!]!, $limit: Int!, $query_params: ItemsQuery) {{
                    boards(ids: $board_id) {{
                        items_page(limit: $limit, query_params: $query_params) {{
                            cursor
                            items {{ {item_fields} }}
                        }}
                    }}
                }}
            """
            variables: dict = {"board_id": [str(board_id)], "limit": limit}
            if params.get("query_params"):
                variables["query_params"] = params["query_params"]
            data = self._graphql(query, credentials, variables=variables)
            boards = data.get("boards", [])
            if not boards:
                raise ExecutionError(NOT_FOUND, f"board {board_id} not found")
            page = boards[0].get("items_page") or {}
        items = page.get("items", [])
        return {
            "items": [_annotate_priority(i) for i in items],
            "cursor": page.get("cursor"),
        }

    def _get_item(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        if not item_id:
            raise ExecutionError(BAD_REQUEST, "item_id is required")
        query = """
            query ($ids: [ID!]!) {
                items(ids: $ids) {
                    id name state
                    board { id name }
                    group { id title }
                    column_values { id text value type }
                    subitems { id name state }
                    updates(limit: 5) { id body created_at creator { id name } }
                    created_at updated_at
                }
            }
        """
        data = self._graphql(query, credentials, variables={"ids": [str(item_id)]})
        items = data.get("items", [])
        if not items:
            raise ExecutionError(NOT_FOUND, f"item {item_id} not found")
        return {"item": _annotate_priority(items[0])}

    def _create_item(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        item_name = params.get("item_name")
        if not board_id or not item_name:
            raise ExecutionError(BAD_REQUEST, "board_id and item_name are required")

        column_values = params.get("column_values", {})
        group_id = params.get("group_id")

        mutation = """
            mutation ($board_id: ID!, $item_name: String!, $column_values: JSON, $group_id: String, $create_labels_if_missing: Boolean, $position_relative_method: PositionRelative, $relative_to: ID) {
                create_item(
                    board_id: $board_id
                    item_name: $item_name
                    column_values: $column_values
                    group_id: $group_id
                    create_labels_if_missing: $create_labels_if_missing
                    position_relative_method: $position_relative_method
                    relative_to: $relative_to
                ) {
                    id name created_at
                    column_values { id text value type }
                }
            }
        """
        variables = {
            "board_id": str(board_id),
            "item_name": item_name,
            "column_values": json.dumps(column_values) if column_values else None,
        }
        if group_id:
            variables["group_id"] = group_id
        if params.get("create_labels_if_missing") is not None:
            variables["create_labels_if_missing"] = bool(
                params["create_labels_if_missing"]
            )
        if params.get("position_relative_method") and params.get("relative_to"):
            variables["position_relative_method"] = params["position_relative_method"]
            variables["relative_to"] = str(params["relative_to"])

        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"item": _annotate_priority(data.get("create_item", {}))}

    def _update_item(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        item_id = params.get("item_id")
        column_values = params.get("column_values", {})
        if not board_id or not item_id:
            raise ExecutionError(BAD_REQUEST, "board_id and item_id are required")

        mutation = """
            mutation ($board_id: ID!, $item_id: ID!, $column_values: JSON!) {
                change_multiple_column_values(
                    board_id: $board_id
                    item_id: $item_id
                    column_values: $column_values
                ) {
                    id name
                    column_values { id text value type }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(board_id),
                "item_id": str(item_id),
                "column_values": json.dumps(column_values),
            },
        )
        return {
            "item": _annotate_priority(data.get("change_multiple_column_values", {}))
        }

    def _delete_item(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        if not item_id:
            raise ExecutionError(BAD_REQUEST, "item_id is required")

        mutation = """
            mutation ($item_id: ID!) {
                delete_item(item_id: $item_id) {
                    id
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"item_id": str(item_id)})
        return {"deleted_item_id": data.get("delete_item", {}).get("id")}

    def _list_updates(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        if not item_id:
            raise ExecutionError(BAD_REQUEST, "item_id is required")
        limit = params.get("limit", 25)
        query = """
            query ($ids: [ID!]!, $limit: Int!, $page: Int) {
                items(ids: $ids) {
                    updates(limit: $limit, page: $page) {
                        id body text_body created_at
                        creator { id name email }
                    }
                }
            }
        """
        variables: dict = {"ids": [str(item_id)], "limit": limit}
        if params.get("page"):
            variables["page"] = int(params["page"])
        data = self._graphql(query, credentials, variables=variables)
        items = data.get("items", [])
        if not items:
            raise ExecutionError(NOT_FOUND, f"item {item_id} not found")
        return {"updates": items[0].get("updates", [])}

    def _create_update(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        body = params.get("body")
        if not item_id or not body:
            raise ExecutionError(BAD_REQUEST, "item_id and body are required")

        mutation = """
            mutation ($item_id: ID!, $body: String!, $parent_id: ID) {
                create_update(item_id: $item_id, body: $body, parent_id: $parent_id) {
                    id body created_at
                    creator { id name }
                }
            }
        """
        variables: dict = {"item_id": str(item_id), "body": body}
        if params.get("parent_id"):
            variables["parent_id"] = str(params["parent_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"update": data.get("create_update", {})}

    # ── Self / Users / Teams / Workspaces ────────────────────────

    def _get_me(self, params: dict, credentials: dict) -> dict:
        query = f"query {{ me {{ {_USER_FIELDS} }} }}"
        data = self._graphql(query, credentials)
        return {"user": _with_legacy_user_flags(data.get("me", {}))}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        limit = params.get("limit", 100)
        ids = params.get("ids")
        kind = params.get("kind")
        if ids:
            query = f"""
                query ($ids: [ID!], $limit: Int!, $kind: UserKind) {{
                    users(ids: $ids, limit: $limit, kind: $kind) {{ {_USER_FIELDS} }}
                }}
            """
            variables = {"ids": [str(i) for i in ids], "limit": limit}
            if kind:
                variables["kind"] = kind
        else:
            query = f"""
                query ($limit: Int!, $kind: UserKind) {{
                    users(limit: $limit, kind: $kind) {{ {_USER_FIELDS} }}
                }}
            """
            variables = {"limit": limit}
            if kind:
                variables["kind"] = kind
        data = self._graphql(query, credentials, variables=variables)
        return {"users": [_with_legacy_user_flags(u) for u in data.get("users", [])]}

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids")
        if ids:
            query = """
                query ($ids: [ID!]) { teams(ids: $ids) { id name picture_url } }
            """
            data = self._graphql(
                query, credentials, variables={"ids": [str(i) for i in ids]}
            )
        else:
            query = "query { teams { id name picture_url } }"
            data = self._graphql(query, credentials)
        return {"teams": data.get("teams", [])}

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        limit = params.get("limit", 25)
        ids = params.get("ids")
        kind = params.get("kind")
        query = """
            query ($limit: Int!, $ids: [ID!], $kind: WorkspaceKind) {
                workspaces(limit: $limit, ids: $ids, kind: $kind) {
                    id name kind description
                }
            }
        """
        variables: dict = {"limit": limit}
        if ids:
            variables["ids"] = [str(i) for i in ids]
        if kind:
            variables["kind"] = kind
        data = self._graphql(query, credentials, variables=variables)
        return {"workspaces": data.get("workspaces", [])}

    # ── Board mutations ──────────────────────────────────────────

    def _create_board(self, params: dict, credentials: dict) -> dict:
        board_name = params.get("board_name")
        if not board_name:
            raise ExecutionError(BAD_REQUEST, "board_name is required")
        board_kind = params.get("board_kind", "public")
        mutation = """
            mutation ($board_name: String!, $board_kind: BoardKind!, $workspace_id: ID, $template_id: ID) {
                create_board(
                    board_name: $board_name
                    board_kind: $board_kind
                    workspace_id: $workspace_id
                    template_id: $template_id
                ) { id name }
            }
        """
        variables: dict = {"board_name": board_name, "board_kind": board_kind}
        if params.get("workspace_id"):
            variables["workspace_id"] = str(params["workspace_id"])
        if params.get("template_id"):
            variables["template_id"] = str(params["template_id"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"board": data.get("create_board", {})}

    def _archive_board(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        mutation = """
            mutation ($board_id: ID!) { archive_board(board_id: $board_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"board_id": str(board_id)}
        )
        return {"archived_board_id": (data.get("archive_board") or {}).get("id")}

    def _duplicate_board(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        dup_type = params.get("duplicate_type", "duplicate_board_with_structure")
        mutation = """
            mutation ($board_id: ID!, $duplicate_type: DuplicateBoardType!, $board_name: String) {
                duplicate_board(
                    board_id: $board_id
                    duplicate_type: $duplicate_type
                    board_name: $board_name
                ) { board { id name } }
            }
        """
        variables: dict = {"board_id": str(board_id), "duplicate_type": dup_type}
        if params.get("board_name"):
            variables["board_name"] = params["board_name"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"board": (data.get("duplicate_board") or {}).get("board", {})}

    # ── Columns / Groups ─────────────────────────────────────────

    def _list_columns(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        query = """
            query ($ids: [ID!]!) {
                boards(ids: $ids) {
                    columns { id title type settings_str description revision }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"ids": [str(board_id)]})
        boards = data.get("boards", [])
        if not boards:
            raise ExecutionError(NOT_FOUND, f"board {board_id} not found")
        return {"columns": boards[0].get("columns", [])}

    def _create_column(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        title = params.get("title")
        column_type = params.get("column_type")
        if not board_id or not title or not column_type:
            raise ExecutionError(
                BAD_REQUEST, "board_id, title, and column_type are required"
            )
        mutation = """
            mutation ($board_id: ID!, $title: String!, $column_type: ColumnType!, $defaults: JSON) {
                create_column(
                    board_id: $board_id
                    title: $title
                    column_type: $column_type
                    defaults: $defaults
                ) { id title type }
            }
        """
        variables: dict = {
            "board_id": str(board_id),
            "title": title,
            "column_type": column_type,
        }
        if params.get("defaults"):
            variables["defaults"] = params["defaults"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"column": data.get("create_column", {})}

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        ids = params.get("ids")
        if ids:
            query = """
                query ($board_ids: [ID!]!, $ids: [String!]) {
                    boards(ids: $board_ids) {
                        groups(ids: $ids) { id title color archived position }
                    }
                }
            """
            data = self._graphql(
                query,
                credentials,
                variables={"board_ids": [str(board_id)], "ids": [str(i) for i in ids]},
            )
        else:
            query = """
                query ($ids: [ID!]!) {
                    boards(ids: $ids) {
                        groups { id title color archived position }
                    }
                }
            """
            data = self._graphql(query, credentials, variables={"ids": [str(board_id)]})
        boards = data.get("boards", [])
        if not boards:
            raise ExecutionError(NOT_FOUND, f"board {board_id} not found")
        return {"groups": boards[0].get("groups", [])}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        group_name = params.get("group_name")
        if not board_id or not group_name:
            raise ExecutionError(BAD_REQUEST, "board_id and group_name are required")
        mutation = """
            mutation ($board_id: ID!, $group_name: String!, $group_color: String) {
                create_group(
                    board_id: $board_id
                    group_name: $group_name
                    group_color: $group_color
                ) {
                    id title color
                }
            }
        """
        variables: dict = {"board_id": str(board_id), "group_name": group_name}
        if params.get("color"):
            variables["group_color"] = params["color"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"group": data.get("create_group", {})}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        group_id = params.get("group_id")
        if not board_id or not group_id:
            raise ExecutionError(BAD_REQUEST, "board_id and group_id are required")
        mutation = """
            mutation ($board_id: ID!, $group_id: String!) {
                delete_group(board_id: $board_id, group_id: $group_id) { id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"board_id": str(board_id), "group_id": str(group_id)},
        )
        return {"deleted_group_id": (data.get("delete_group") or {}).get("id")}

    def _duplicate_group(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        group_id = params.get("group_id")
        if not board_id or not group_id:
            raise ExecutionError(BAD_REQUEST, "board_id and group_id are required")
        mutation = """
            mutation ($board_id: ID!, $group_id: String!, $add_to_top: Boolean, $group_title: String) {
                duplicate_group(
                    board_id: $board_id
                    group_id: $group_id
                    add_to_top: $add_to_top
                    group_title: $group_title
                ) { id title }
            }
        """
        variables: dict = {"board_id": str(board_id), "group_id": str(group_id)}
        if params.get("add_to_top") is not None:
            variables["add_to_top"] = bool(params["add_to_top"])
        if params.get("group_title"):
            variables["group_title"] = params["group_title"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"group": data.get("duplicate_group", {})}

    # ── Items extra ──────────────────────────────────────────────

    def _list_items_by_column_values(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        column_id = params.get("column_id")
        column_value = params.get("column_value")
        if not board_id or not column_id or column_value is None:
            raise ExecutionError(
                BAD_REQUEST, "board_id, column_id, and column_value are required"
            )
        query = """
            query ($board_id: ID!, $columns: [ItemsPageByColumnValuesQuery!]!) {
                items_page_by_column_values(board_id: $board_id, columns: $columns) {
                    items {
                        id name state group { id title }
                        column_values { id text value type }
                    }
                }
            }
        """
        data = self._graphql(
            query,
            credentials,
            variables={
                "board_id": str(board_id),
                "columns": [
                    {"column_id": column_id, "column_values": [str(column_value)]}
                ],
            },
        )
        items = (data.get("items_page_by_column_values") or {}).get("items", [])
        return {"items": [_annotate_priority(i) for i in items]}

    def _archive_item(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        if not item_id:
            raise ExecutionError(BAD_REQUEST, "item_id is required")
        mutation = """
            mutation ($item_id: ID!) { archive_item(item_id: $item_id) { id } }
        """
        data = self._graphql(mutation, credentials, variables={"item_id": str(item_id)})
        return {"archived_item_id": (data.get("archive_item") or {}).get("id")}

    def _move_item_to_group(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        group_id = params.get("group_id")
        if not item_id or not group_id:
            raise ExecutionError(BAD_REQUEST, "item_id and group_id are required")
        mutation = """
            mutation ($item_id: ID!, $group_id: String!) {
                move_item_to_group(item_id: $item_id, group_id: $group_id) { id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"item_id": str(item_id), "group_id": str(group_id)},
        )
        return {"moved_item_id": (data.get("move_item_to_group") or {}).get("id")}

    def _move_item_to_board(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id", "board_id", "group_id")
        item_id = params["item_id"]
        board_id = params["board_id"]
        mutation = """
            mutation ($item_id: ID!, $board_id: ID!, $group_id: ID!, $columns_mapping: [ColumnMappingInput!]) {
                move_item_to_board(
                    item_id: $item_id
                    board_id: $board_id
                    group_id: $group_id
                    columns_mapping: $columns_mapping
                ) { id }
            }
        """
        variables: dict = {
            "item_id": str(item_id),
            "board_id": str(board_id),
            "group_id": str(params["group_id"]),
        }
        if params.get("columns_mapping"):
            variables["columns_mapping"] = params["columns_mapping"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"moved_item_id": (data.get("move_item_to_board") or {}).get("id")}

    def _list_subitems(self, params: dict, credentials: dict) -> dict:
        item_id = params.get("item_id")
        if not item_id:
            raise ExecutionError(BAD_REQUEST, "item_id is required")
        query = """
            query ($ids: [ID!]!) {
                items(ids: $ids) {
                    subitems {
                        id name state
                        column_values { id text value type }
                    }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"ids": [str(item_id)]})
        items = data.get("items", [])
        if not items:
            raise ExecutionError(NOT_FOUND, f"item {item_id} not found")
        return {"subitems": items[0].get("subitems", [])}

    def _create_subitem(self, params: dict, credentials: dict) -> dict:
        parent_item_id = params.get("parent_item_id")
        item_name = params.get("item_name")
        if not parent_item_id or not item_name:
            raise ExecutionError(
                BAD_REQUEST, "parent_item_id and item_name are required"
            )
        column_values = params.get("column_values") or {}
        mutation = """
            mutation ($parent_item_id: ID!, $item_name: String!, $column_values: JSON) {
                create_subitem(
                    parent_item_id: $parent_item_id
                    item_name: $item_name
                    column_values: $column_values
                ) { id name }
            }
        """
        variables: dict = {
            "parent_item_id": str(parent_item_id),
            "item_name": item_name,
        }
        if column_values:
            variables["column_values"] = json.dumps(column_values)
        data = self._graphql(mutation, credentials, variables=variables)
        return {"subitem": data.get("create_subitem", {})}

    # ── Updates ──────────────────────────────────────────────────

    def _delete_update(self, params: dict, credentials: dict) -> dict:
        update_id = params.get("update_id")
        if not update_id:
            raise ExecutionError(BAD_REQUEST, "update_id is required")
        mutation = """
            mutation ($id: ID!) { delete_update(id: $id) { id } }
        """
        data = self._graphql(mutation, credentials, variables={"id": str(update_id)})
        return {"deleted_update_id": (data.get("delete_update") or {}).get("id")}

    def _like_update(self, params: dict, credentials: dict) -> dict:
        update_id = params.get("update_id")
        if not update_id:
            raise ExecutionError(BAD_REQUEST, "update_id is required")
        mutation = """
            mutation ($update_id: ID!) { like_update(update_id: $update_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"update_id": str(update_id)}
        )
        return {"liked_update_id": (data.get("like_update") or {}).get("id")}

    # ── Notifications / Tags ─────────────────────────────────────

    def _create_notification(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        target_id = params.get("target_id")
        target_type = params.get("target_type")
        text = params.get("text")
        if not user_id or not target_id or not target_type or not text:
            raise ExecutionError(
                BAD_REQUEST,
                "user_id, target_id, target_type, and text are required",
            )
        mutation = """
            mutation ($user_id: ID!, $target_id: ID!, $target_type: NotificationTargetType!, $text: String!) {
                create_notification(
                    user_id: $user_id
                    target_id: $target_id
                    target_type: $target_type
                    text: $text
                ) { id text }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "user_id": str(user_id),
                "target_id": str(target_id),
                "target_type": target_type,
                "text": text,
            },
        )
        return {"notification": data.get("create_notification", {})}

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        ids = params.get("ids")
        if ids:
            query = """
                query ($ids: [ID!]) { tags(ids: $ids) { id name color } }
            """
            data = self._graphql(
                query, credentials, variables={"ids": [str(i) for i in ids]}
            )
        else:
            query = "query { tags { id name color } }"
            data = self._graphql(query, credentials)
        return {"tags": data.get("tags", [])}

    # ── Webhooks ─────────────────────────────────────────────────

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        if not board_id:
            raise ExecutionError(BAD_REQUEST, "board_id is required")
        query = """
            query ($board_id: ID!) {
                webhooks(board_id: $board_id) { id board_id event config }
            }
        """
        data = self._graphql(query, credentials, variables={"board_id": str(board_id)})
        return {"webhooks": data.get("webhooks", [])}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        board_id = params.get("board_id")
        url = params.get("url")
        event = params.get("event")
        if not board_id or not url or not event:
            raise ExecutionError(BAD_REQUEST, "board_id, url, and event are required")
        mutation = """
            mutation ($board_id: ID!, $url: String!, $event: WebhookEventType!, $config: JSON) {
                create_webhook(
                    board_id: $board_id
                    url: $url
                    event: $event
                    config: $config
                ) { id board_id }
            }
        """
        variables: dict = {"board_id": str(board_id), "url": url, "event": event}
        if params.get("config"):
            variables["config"] = json.dumps(params["config"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"webhook": data.get("create_webhook", {})}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        webhook_id = params.get("webhook_id")
        if not webhook_id:
            raise ExecutionError(BAD_REQUEST, "webhook_id is required")
        mutation = """
            mutation ($id: ID!) { delete_webhook(id: $id) { id } }
        """
        data = self._graphql(mutation, credentials, variables={"id": str(webhook_id)})
        return {"deleted_webhook_id": (data.get("delete_webhook") or {}).get("id")}

    # ── Account ──────────────────────────────────────────────────

    def _get_account(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                account {
                    id name slug tier country_code first_day_of_the_week
                    active_members_count is_during_trial is_trial_expired
                    show_timeline_weekends sign_up_product_kind created_at
                    plan { max_users period tier version }
                    products { id kind default_workspace_id }
                }
            }
        """
        data = self._graphql(query, credentials)
        return {"account": data.get("account") or {}}

    # ── Users admin ──────────────────────────────────────────────

    def _invite_users(self, params: dict, credentials: dict) -> dict:
        _require(params, "emails")
        mutation = """
            mutation ($emails: [String!]!, $product: Product, $user_role: UserRole) {
                invite_users(emails: $emails, product: $product, user_role: $user_role) {
                    invited_users { id name email }
                    errors { message code email }
                }
            }
        """
        variables: dict = {"emails": [str(e) for e in params["emails"]]}
        for key in ("product", "user_role"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("invite_users") or {}}

    def _activate_users(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_ids")
        mutation = """
            mutation ($user_ids: [ID!]!) {
                activate_users(user_ids: $user_ids) {
                    activated_users { id name email }
                    errors { user_id code message }
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"user_ids": _ids(params["user_ids"])}
        )
        return {"result": data.get("activate_users") or {}}

    def _deactivate_users(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_ids")
        mutation = """
            mutation ($user_ids: [ID!]!) {
                deactivate_users(user_ids: $user_ids) {
                    deactivated_users { id name }
                    errors { user_id code message }
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"user_ids": _ids(params["user_ids"])}
        )
        return {"result": data.get("deactivate_users") or {}}

    def _update_users_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_ids")
        if not params.get("new_role") and not params.get("role_id"):
            raise ExecutionError(BAD_REQUEST, "new_role or role_id is required")
        mutation = """
            mutation ($user_ids: [ID!]!, $new_role: BaseRoleName, $role_id: ID) {
                update_users_role(user_ids: $user_ids, new_role: $new_role, role_id: $role_id) {
                    updated_users { id name user_config { kind } }
                    errors { user_id code message }
                }
            }
        """
        variables: dict = {"user_ids": _ids(params["user_ids"])}
        if params.get("new_role"):
            variables["new_role"] = params["new_role"]
        if params.get("role_id"):
            variables["role_id"] = str(params["role_id"])
        data = self._graphql(mutation, credentials, variables=variables)
        result = data.get("update_users_role") or {}
        for user in result.get("updated_users") or []:
            _with_legacy_user_flags(user)
        return {"result": result}

    def _update_users(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_updates")
        updates = []
        for entry in params["user_updates"]:
            if not isinstance(entry, dict) or not entry.get("user_id"):
                raise ExecutionError(BAD_REQUEST, "each user update needs a user_id")
            attributes = entry.get("attributes") or {}
            if not isinstance(attributes, dict) or not attributes:
                raise ExecutionError(
                    BAD_REQUEST, "each user update needs non-empty attributes"
                )
            updates.append(
                {
                    "user_id": str(entry["user_id"]),
                    "user_attribute_updates": attributes,
                }
            )
        mutation = """
            mutation ($user_updates: [UserUpdateInput!]!) {
                update_multiple_users(user_updates: $user_updates) {
                    updated_users { id name email title }
                    errors { user_id code message }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables={"user_updates": updates})
        return {"result": data.get("update_multiple_users") or {}}

    def _update_users_email_domain(self, params: dict, credentials: dict) -> dict:
        _require(params, "new_domain", "user_ids")
        mutation = """
            mutation ($input: UpdateEmailDomainAttributesInput!) {
                update_email_domain(input: $input) {
                    updated_users { id name email }
                    errors { user_id code message }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "input": {
                    "new_domain": params["new_domain"],
                    "user_ids": _ids(params["user_ids"]),
                }
            },
        )
        return {"result": data.get("update_email_domain") or {}}

    def _clear_users_department(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_ids")
        mutation = """
            mutation ($user_ids: [ID!]!) {
                clear_users_department(user_ids: $user_ids) {
                    cleared_users { id name }
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"user_ids": _ids(params["user_ids"])}
        )
        return {"result": data.get("clear_users_department") or {}}

    # ── Teams ────────────────────────────────────────────────────

    def _create_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        mutation = """
            mutation ($input: CreateTeamAttributesInput!, $options: CreateTeamOptionsInput) {
                create_team(input: $input, options: $options) {
                    id name
                    users { id name }
                }
            }
        """
        team_input: dict = {"name": params["name"]}
        if params.get("is_guest_team") is not None:
            team_input["is_guest_team"] = bool(params["is_guest_team"])
        if params.get("parent_team_id"):
            team_input["parent_team_id"] = str(params["parent_team_id"])
        if params.get("subscriber_ids"):
            team_input["subscriber_ids"] = _ids(params["subscriber_ids"])
        variables: dict = {"input": team_input}
        if params.get("allow_empty_team") is not None:
            variables["options"] = {
                "allow_empty_team": bool(params["allow_empty_team"])
            }
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"team": data.get("create_team") or {}}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        _require(params, "team_id")
        mutation = """
            mutation ($team_id: ID!) { delete_team(team_id: $team_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"team_id": str(params["team_id"])}
        )
        return {"deleted_team_id": (data.get("delete_team") or {}).get("id")}

    def _team_membership(self, params, credentials, operation: str) -> dict:
        _require(params, "team_id", "user_ids")
        mutation = f"""
            mutation ($team_id: ID!, $user_ids: [ID!]!) {{
                {operation}(team_id: $team_id, user_ids: $user_ids) {{
                    successful_users {{ id name }}
                    failed_users {{ id name }}
                }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "team_id": str(params["team_id"]),
                "user_ids": _ids(params["user_ids"]),
            },
        )
        return {"result": data.get(operation) or {}}

    def _add_users_to_team(self, params: dict, credentials: dict) -> dict:
        return self._team_membership(params, credentials, "add_users_to_team")

    def _remove_users_from_team(self, params: dict, credentials: dict) -> dict:
        return self._team_membership(params, credentials, "remove_users_from_team")

    def _team_owners(self, params, credentials, operation: str) -> dict:
        _require(params, "team_id", "user_ids")
        mutation = f"""
            mutation ($team_id: ID!, $user_ids: [ID!]!) {{
                {operation}(team_id: $team_id, user_ids: $user_ids) {{
                    team {{ id owners {{ id name }} }}
                    errors {{ user_id code message }}
                }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "team_id": str(params["team_id"]),
                "user_ids": _ids(params["user_ids"]),
            },
        )
        return {"result": data.get(operation) or {}}

    def _assign_team_owners(self, params: dict, credentials: dict) -> dict:
        return self._team_owners(params, credentials, "assign_team_owners")

    def _remove_team_owners(self, params: dict, credentials: dict) -> dict:
        return self._team_owners(params, credentials, "remove_team_owners")

    # ── Workspaces ───────────────────────────────────────────────

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        mutation = """
            mutation ($name: String!, $kind: WorkspaceKind!, $description: String, $account_product_id: ID) {
                create_workspace(
                    name: $name
                    kind: $kind
                    description: $description
                    account_product_id: $account_product_id
                ) { id name kind description }
            }
        """
        variables: dict = {"name": params["name"], "kind": params.get("kind", "open")}
        if params.get("description"):
            variables["description"] = params["description"]
        if params.get("account_product_id"):
            variables["account_product_id"] = str(params["account_product_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"workspace": data.get("create_workspace") or {}}

    def _update_workspace(self, params: dict, credentials: dict) -> dict:
        _require(params, "workspace_id")
        attributes = {
            k: params[k] for k in ("name", "description", "kind") if params.get(k)
        }
        if not attributes:
            raise ExecutionError(
                BAD_REQUEST, "at least one of name, description, or kind is required"
            )
        mutation = """
            mutation ($id: ID!, $attributes: UpdateWorkspaceAttributesInput!) {
                update_workspace(id: $id, attributes: $attributes) {
                    id name kind description
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"id": str(params["workspace_id"]), "attributes": attributes},
        )
        return {"workspace": data.get("update_workspace") or {}}

    def _delete_workspace(self, params: dict, credentials: dict) -> dict:
        _require(params, "workspace_id")
        mutation = """
            mutation ($workspace_id: ID!) {
                delete_workspace(workspace_id: $workspace_id) { id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"workspace_id": str(params["workspace_id"])},
        )
        return {"deleted_workspace_id": (data.get("delete_workspace") or {}).get("id")}

    def _workspace_members(
        self, params, credentials, operation: str, id_field: str, with_kind: bool
    ) -> dict:
        _require(params, "workspace_id", id_field)
        kind_decl = ", $kind: WorkspaceSubscriberKind" if with_kind else ""
        kind_arg = " kind: $kind" if with_kind else ""
        mutation = f"""
            mutation ($workspace_id: ID!, ${id_field}: [ID!]!{kind_decl}) {{
                {operation}(workspace_id: $workspace_id, {id_field}: ${id_field}{kind_arg}) {{
                    id name
                }}
            }}
        """
        variables: dict = {
            "workspace_id": str(params["workspace_id"]),
            id_field: _ids(params[id_field]),
        }
        if with_kind and params.get("kind"):
            variables["kind"] = params["kind"]
        data = self._graphql(mutation, credentials, variables=variables)
        key = "users" if id_field == "user_ids" else "teams"
        return {key: data.get(operation) or []}

    def _add_users_to_workspace(self, params: dict, credentials: dict) -> dict:
        return self._workspace_members(
            params, credentials, "add_users_to_workspace", "user_ids", True
        )

    def _delete_users_from_workspace(self, params: dict, credentials: dict) -> dict:
        return self._workspace_members(
            params, credentials, "delete_users_from_workspace", "user_ids", False
        )

    def _add_teams_to_workspace(self, params: dict, credentials: dict) -> dict:
        return self._workspace_members(
            params, credentials, "add_teams_to_workspace", "team_ids", True
        )

    def _delete_teams_from_workspace(self, params: dict, credentials: dict) -> dict:
        return self._workspace_members(
            params, credentials, "delete_teams_from_workspace", "team_ids", False
        )

    # ── Folders ──────────────────────────────────────────────────

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int, $page: Int, $ids: [ID!], $workspace_ids: [ID]) {
                folders(limit: $limit, page: $page, ids: $ids, workspace_ids: $workspace_ids) {
                    id name color created_at owner_id
                    workspace { id name }
                    parent { id name }
                    children { id name }
                    sub_folders { id name }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        if params.get("workspace_ids"):
            variables["workspace_ids"] = _ids(params["workspace_ids"])
        data = self._graphql(query, credentials, variables=variables)
        return {"folders": data.get("folders", [])}

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        mutation = """
            mutation ($name: String!, $workspace_id: ID, $parent_folder_id: ID, $color: FolderColor) {
                create_folder(
                    name: $name
                    workspace_id: $workspace_id
                    parent_folder_id: $parent_folder_id
                    color: $color
                ) { id name color }
            }
        """
        variables: dict = {"name": params["name"]}
        for key in ("workspace_id", "parent_folder_id"):
            if params.get(key):
                variables[key] = str(params[key])
        if params.get("color"):
            variables["color"] = params["color"]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"folder": data.get("create_folder") or {}}

    def _update_folder(self, params: dict, credentials: dict) -> dict:
        _require(params, "folder_id")
        mutation = """
            mutation ($folder_id: ID!, $name: String, $color: FolderColor, $parent_folder_id: ID, $workspace_id: ID) {
                update_folder(
                    folder_id: $folder_id
                    name: $name
                    color: $color
                    parent_folder_id: $parent_folder_id
                    workspace_id: $workspace_id
                ) { id name color }
            }
        """
        variables: dict = {"folder_id": str(params["folder_id"])}
        if params.get("name"):
            variables["name"] = params["name"]
        if params.get("color"):
            variables["color"] = params["color"]
        for key in ("parent_folder_id", "workspace_id"):
            if params.get(key):
                variables[key] = str(params[key])
        if len(variables) == 1:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._graphql(mutation, credentials, variables=variables)
        return {"folder": data.get("update_folder") or {}}

    def _delete_folder(self, params: dict, credentials: dict) -> dict:
        _require(params, "folder_id")
        mutation = """
            mutation ($folder_id: ID!) { delete_folder(folder_id: $folder_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"folder_id": str(params["folder_id"])}
        )
        return {"deleted_folder_id": (data.get("delete_folder") or {}).get("id")}

    # ── Boards extra ─────────────────────────────────────────────

    def _update_board(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "board_attribute", "new_value")
        mutation = """
            mutation ($board_id: ID!, $board_attribute: BoardAttributes!, $new_value: String!) {
                update_board(
                    board_id: $board_id
                    board_attribute: $board_attribute
                    new_value: $new_value
                )
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "board_attribute": params["board_attribute"],
                "new_value": str(params["new_value"]),
            },
        )
        result = data.get("update_board")
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except ValueError:
                pass
        return {"result": result}

    def _delete_board(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        mutation = """
            mutation ($board_id: ID!) { delete_board(board_id: $board_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"board_id": str(params["board_id"])}
        )
        return {"deleted_board_id": (data.get("delete_board") or {}).get("id")}

    def _change_board_kind(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "kind")
        mutation = """
            mutation ($board_id: ID!, $kind: BoardKindInput!) {
                change_board_kind(board_id: $board_id, kind: $kind) { id board_kind }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "kind": str(params["kind"]).upper(),
            },
        )
        return {"board": data.get("change_board_kind") or {}}

    def _set_board_permission(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "basic_role_name")
        mutation = """
            mutation ($board_id: ID!, $basic_role_name: BoardBasicRoleName!) {
                set_board_permission(board_id: $board_id, basic_role_name: $basic_role_name) {
                    edit_permissions
                    failed_actions
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "basic_role_name": params["basic_role_name"],
            },
        )
        return {"result": data.get("set_board_permission") or {}}

    def _update_users_board_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "user_ids", "role_name")
        mutation = """
            mutation ($board_id: ID!, $user_ids: [ID!]!, $role_name: BoardBasicRoleName!) {
                update_users_board_role(board_id: $board_id, user_ids: $user_ids, role_name: $role_name) {
                    successful_user_ids
                    failed_users { user_id error }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "user_ids": _ids(params["user_ids"]),
                "role_name": params["role_name"],
            },
        )
        return {"result": data.get("update_users_board_role") or {}}

    def _update_teams_board_role(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "team_ids", "role_name")
        mutation = """
            mutation ($board_id: ID!, $team_ids: [ID!]!, $role_name: BoardBasicRoleName!) {
                update_teams_board_role(board_id: $board_id, team_ids: $team_ids, role_name: $role_name) {
                    successful_team_ids
                    failed_teams { team_id error }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "team_ids": _ids(params["team_ids"]),
                "role_name": params["role_name"],
            },
        )
        return {"result": data.get("update_teams_board_role") or {}}

    def _board_members(
        self, params, credentials, operation: str, id_field: str, with_kind: bool
    ) -> dict:
        _require(params, "board_id", id_field)
        kind_decl = ", $kind: BoardSubscriberKind" if with_kind else ""
        kind_arg = " kind: $kind" if with_kind else ""
        mutation = f"""
            mutation ($board_id: ID!, ${id_field}: [ID!]!{kind_decl}) {{
                {operation}(board_id: $board_id, {id_field}: ${id_field}{kind_arg}) {{
                    id name
                }}
            }}
        """
        variables: dict = {
            "board_id": str(params["board_id"]),
            id_field: _ids(params[id_field]),
        }
        if with_kind and params.get("kind"):
            variables["kind"] = params["kind"]
        data = self._graphql(mutation, credentials, variables=variables)
        key = "users" if id_field == "user_ids" else "teams"
        result = data.get(operation) or []
        if isinstance(result, dict):
            result = [result]
        return {key: result}

    def _add_users_to_board(self, params: dict, credentials: dict) -> dict:
        return self._board_members(
            params, credentials, "add_users_to_board", "user_ids", True
        )

    def _delete_subscribers_from_board(self, params: dict, credentials: dict) -> dict:
        return self._board_members(
            params, credentials, "delete_subscribers_from_board", "user_ids", False
        )

    def _add_teams_to_board(self, params: dict, credentials: dict) -> dict:
        return self._board_members(
            params, credentials, "add_teams_to_board", "team_ids", True
        )

    def _delete_teams_from_board(self, params: dict, credentials: dict) -> dict:
        return self._board_members(
            params, credentials, "delete_teams_from_board", "team_ids", False
        )

    def _list_board_activity_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        query = """
            query ($ids: [ID!]!, $limit: Int, $page: Int, $from: ISO8601DateTime, $to: ISO8601DateTime, $user_ids: [ID!], $item_ids: [ID!], $group_ids: [String], $column_ids: [String]) {
                boards(ids: $ids) {
                    activity_logs(
                        limit: $limit
                        page: $page
                        from: $from
                        to: $to
                        user_ids: $user_ids
                        item_ids: $item_ids
                        group_ids: $group_ids
                        column_ids: $column_ids
                    ) { id event entity data user_id account_id created_at }
                }
            }
        """
        variables: dict = {
            "ids": [str(params["board_id"])],
            "limit": params.get("limit", 25),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        for key in ("from", "to"):
            if params.get(key):
                variables[key] = params[key]
        for key in ("user_ids", "item_ids", "group_ids", "column_ids"):
            if params.get(key):
                variables[key] = _ids(params[key])
        data = self._graphql(query, credentials, variables=variables)
        boards = data.get("boards", [])
        if not boards:
            raise ExecutionError(NOT_FOUND, f"board {params['board_id']} not found")
        return {"activity_logs": boards[0].get("activity_logs") or []}

    # ── Board views ──────────────────────────────────────────────

    def _list_views(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        query = """
            query ($ids: [ID!]!, $type: String) {
                boards(ids: $ids) {
                    views(type: $type) {
                        id name type access_level settings_str filter sort tags
                        filter_user_id filter_team_id source_view_id
                    }
                }
            }
        """
        variables: dict = {"ids": [str(params["board_id"])]}
        if params.get("type"):
            variables["type"] = params["type"]
        data = self._graphql(query, credentials, variables=variables)
        boards = data.get("boards", [])
        if not boards:
            raise ExecutionError(NOT_FOUND, f"board {params['board_id']} not found")
        return {"views": boards[0].get("views") or []}

    def _view_variables(self, params: dict) -> dict:
        variables: dict = {}
        if params.get("name"):
            variables["name"] = params["name"]
        if params.get("filter"):
            variables["filter"] = params["filter"]
        if params.get("settings"):
            variables["settings"] = params["settings"]
        if params.get("tags"):
            variables["tags"] = [str(t) for t in params["tags"]]
        for key in ("filter_user_id", "filter_team_id"):
            if params.get(key):
                variables[key] = str(params[key])
        return variables

    def _create_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "type")
        mutation = """
            mutation ($board_id: ID!, $type: ViewKind!, $name: String, $filter: ItemsQueryGroup, $settings: JSON, $tags: [String!], $filter_user_id: ID, $filter_team_id: ID) {
                create_view(
                    board_id: $board_id
                    type: $type
                    name: $name
                    filter: $filter
                    settings: $settings
                    tags: $tags
                    filter_user_id: $filter_user_id
                    filter_team_id: $filter_team_id
                ) { id name type }
            }
        """
        variables = self._view_variables(params)
        variables.update({"board_id": str(params["board_id"]), "type": params["type"]})
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"view": data.get("create_view") or {}}

    def _update_view(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "view_id", "type")
        mutation = """
            mutation ($board_id: ID!, $view_id: ID!, $type: ViewKind!, $name: String, $filter: ItemsQueryGroup, $settings: JSON, $tags: [String!], $filter_user_id: ID, $filter_team_id: ID) {
                update_view(
                    board_id: $board_id
                    view_id: $view_id
                    type: $type
                    name: $name
                    filter: $filter
                    settings: $settings
                    tags: $tags
                    filter_user_id: $filter_user_id
                    filter_team_id: $filter_team_id
                ) { id name type }
            }
        """
        variables = self._view_variables(params)
        variables.update(
            {
                "board_id": str(params["board_id"]),
                "view_id": str(params["view_id"]),
                "type": params["type"],
            }
        )
        data = self._graphql(mutation, credentials, variables=variables)
        return {"view": data.get("update_view") or {}}

    def _view_action(self, params, credentials, operation: str) -> dict:
        _require(params, "board_id", "view_id")
        mutation = f"""
            mutation ($board_id: ID!, $view_id: ID!) {{
                {operation}(board_id: $board_id, view_id: $view_id) {{ id name type }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "view_id": str(params["view_id"]),
            },
        )
        return {"view": data.get(operation) or {}}

    def _delete_view(self, params: dict, credentials: dict) -> dict:
        return self._view_action(params, credentials, "delete_view")

    def _duplicate_view(self, params: dict, credentials: dict) -> dict:
        return self._view_action(params, credentials, "duplicate_view")

    def _restore_view(self, params: dict, credentials: dict) -> dict:
        return self._view_action(params, credentials, "restore_view")

    # ── Columns extra ────────────────────────────────────────────

    def _change_column_value(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "item_id", "column_id")
        if "value" not in params:
            raise ExecutionError(BAD_REQUEST, "value is required")
        mutation = """
            mutation ($board_id: ID!, $item_id: ID!, $column_id: String!, $value: JSON!, $create_labels_if_missing: Boolean) {
                change_column_value(
                    board_id: $board_id
                    item_id: $item_id
                    column_id: $column_id
                    value: $value
                    create_labels_if_missing: $create_labels_if_missing
                ) {
                    id name
                    column_values { id text value type }
                }
            }
        """
        variables: dict = {
            "board_id": str(params["board_id"]),
            "item_id": str(params["item_id"]),
            "column_id": str(params["column_id"]),
            "value": json.dumps(params["value"]),
        }
        if params.get("create_labels_if_missing") is not None:
            variables["create_labels_if_missing"] = bool(
                params["create_labels_if_missing"]
            )
        data = self._graphql(mutation, credentials, variables=variables)
        return {"item": _annotate_priority(data.get("change_column_value") or {})}

    def _change_simple_column_value(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "item_id", "column_id")
        mutation = """
            mutation ($board_id: ID!, $item_id: ID!, $column_id: String!, $value: String, $create_labels_if_missing: Boolean) {
                change_simple_column_value(
                    board_id: $board_id
                    item_id: $item_id
                    column_id: $column_id
                    value: $value
                    create_labels_if_missing: $create_labels_if_missing
                ) {
                    id name
                    column_values { id text value type }
                }
            }
        """
        value = params.get("value")
        variables: dict = {
            "board_id": str(params["board_id"]),
            "item_id": str(params["item_id"]),
            "column_id": str(params["column_id"]),
            "value": None if value is None else str(value),
        }
        if params.get("create_labels_if_missing") is not None:
            variables["create_labels_if_missing"] = bool(
                params["create_labels_if_missing"]
            )
        data = self._graphql(mutation, credentials, variables=variables)
        return {
            "item": _annotate_priority(data.get("change_simple_column_value") or {})
        }

    def _change_column_title(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "column_id", "title")
        mutation = """
            mutation ($board_id: ID!, $column_id: String!, $title: String!) {
                change_column_title(board_id: $board_id, column_id: $column_id, title: $title) {
                    id title
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "column_id": str(params["column_id"]),
                "title": params["title"],
            },
        )
        return {"column": data.get("change_column_title") or {}}

    def _change_column_metadata(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "column_id", "column_property")
        mutation = """
            mutation ($board_id: ID!, $column_id: String!, $column_property: ColumnProperty!, $value: String) {
                change_column_metadata(
                    board_id: $board_id
                    column_id: $column_id
                    column_property: $column_property
                    value: $value
                ) { id title description }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "column_id": str(params["column_id"]),
                "column_property": params["column_property"],
                "value": params.get("value"),
            },
        )
        return {"column": data.get("change_column_metadata") or {}}

    def _update_column(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "column_id", "column_type", "revision")
        mutation = """
            mutation ($board_id: ID!, $id: String!, $column_type: ColumnType!, $revision: String!, $title: String, $description: String, $width: Int, $settings: JSON) {
                update_column(
                    board_id: $board_id
                    id: $id
                    column_type: $column_type
                    revision: $revision
                    title: $title
                    description: $description
                    width: $width
                    settings: $settings
                ) { id title description type revision }
            }
        """
        variables: dict = {
            "board_id": str(params["board_id"]),
            "id": str(params["column_id"]),
            "column_type": params["column_type"],
            "revision": str(params["revision"]),
        }
        for key in ("title", "description"):
            if params.get(key):
                variables[key] = params[key]
        if params.get("width"):
            variables["width"] = int(params["width"])
        if params.get("settings"):
            variables["settings"] = json.dumps(params["settings"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"column": data.get("update_column") or {}}

    def _delete_column(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "column_id")
        mutation = """
            mutation ($board_id: ID!, $column_id: String!) {
                delete_column(board_id: $board_id, column_id: $column_id) { id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "column_id": str(params["column_id"]),
            },
        )
        return {"deleted_column_id": (data.get("delete_column") or {}).get("id")}

    # ── Groups extra ─────────────────────────────────────────────

    def _update_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "group_id", "group_attribute", "new_value")
        mutation = """
            mutation ($board_id: ID!, $group_id: String!, $group_attribute: GroupAttributes!, $new_value: String!) {
                update_group(
                    board_id: $board_id
                    group_id: $group_id
                    group_attribute: $group_attribute
                    new_value: $new_value
                ) { id title color position }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "group_id": str(params["group_id"]),
                "group_attribute": params["group_attribute"],
                "new_value": str(params["new_value"]),
            },
        )
        return {"group": data.get("update_group") or {}}

    def _archive_group(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "group_id")
        mutation = """
            mutation ($board_id: ID!, $group_id: String!) {
                archive_group(board_id: $board_id, group_id: $group_id) { id archived }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "group_id": str(params["group_id"]),
            },
        )
        return {"archived_group_id": (data.get("archive_group") or {}).get("id")}

    # ── Items extra (2) ──────────────────────────────────────────

    def _list_items_by_ids(self, params: dict, credentials: dict) -> dict:
        _require(params, "ids")
        query = """
            query ($ids: [ID!], $limit: Int, $exclude_nonactive: Boolean) {
                items(ids: $ids, limit: $limit, exclude_nonactive: $exclude_nonactive) {
                    id name state
                    board { id name }
                    group { id title }
                    column_values { id text value type }
                    created_at updated_at
                }
            }
        """
        ids = _ids(params["ids"])
        variables: dict = {"ids": ids, "limit": len(ids)}
        if params.get("exclude_nonactive") is not None:
            variables["exclude_nonactive"] = bool(params["exclude_nonactive"])
        data = self._graphql(query, credentials, variables=variables)
        return {"items": [_annotate_priority(i) for i in data.get("items") or []]}

    def _duplicate_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "item_id")
        mutation = """
            mutation ($board_id: ID!, $item_id: ID!, $with_updates: Boolean) {
                duplicate_item(board_id: $board_id, item_id: $item_id, with_updates: $with_updates) {
                    id name
                }
            }
        """
        variables: dict = {
            "board_id": str(params["board_id"]),
            "item_id": str(params["item_id"]),
        }
        if params.get("with_updates") is not None:
            variables["with_updates"] = bool(params["with_updates"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"item": data.get("duplicate_item") or {}}

    def _change_item_position(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id")
        relative = params.get("relative_to") and params.get("position_relative_method")
        grouped = params.get("group_id") and params.get("group_top") is not None
        if not relative and not grouped:
            raise ExecutionError(
                BAD_REQUEST,
                "relative_to with position_relative_method, or group_id with "
                "group_top, is required",
            )
        mutation = """
            mutation ($item_id: ID!, $relative_to: ID, $position_relative_method: PositionRelative, $group_id: ID, $group_top: Boolean) {
                change_item_position(
                    item_id: $item_id
                    relative_to: $relative_to
                    position_relative_method: $position_relative_method
                    group_id: $group_id
                    group_top: $group_top
                ) { id group { id title } }
            }
        """
        variables: dict = {"item_id": str(params["item_id"])}
        if relative:
            variables["relative_to"] = str(params["relative_to"])
            variables["position_relative_method"] = params["position_relative_method"]
        if grouped:
            variables["group_id"] = str(params["group_id"])
            variables["group_top"] = bool(params["group_top"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"item": data.get("change_item_position") or {}}

    def _clear_item_updates(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id")
        mutation = """
            mutation ($item_id: ID!) { clear_item_updates(item_id: $item_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"item_id": str(params["item_id"])}
        )
        return {"cleared_item_id": (data.get("clear_item_updates") or {}).get("id")}

    def _set_item_description(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id", "markdown")
        mutation = """
            mutation ($item_id: ID!, $markdown: String!) {
                set_item_description_content(item_id: $item_id, markdown: $markdown) {
                    success block_ids error
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "item_id": str(params["item_id"]),
                "markdown": params["markdown"],
            },
        )
        return {"result": data.get("set_item_description_content") or {}}

    def _list_assets(self, params: dict, credentials: dict) -> dict:
        _require(params, "ids")
        query = """
            query ($ids: [ID!]!) {
                assets(ids: $ids) {
                    id name file_extension file_size url public_url url_thumbnail
                    created_at original_geometry
                    uploaded_by { id name }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"ids": _ids(params["ids"])})
        return {"assets": data.get("assets") or []}

    # ── Updates extra (2) ────────────────────────────────────────

    def _list_board_updates(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int, $page: Int, $ids: [ID!], $from_date: String, $to_date: String) {
                updates(limit: $limit, page: $page, ids: $ids, from_date: $from_date, to_date: $to_date) {
                    id body text_body created_at updated_at item_id
                    creator { id name }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        if params.get("from_date") or params.get("to_date"):
            if not (params.get("from_date") and params.get("to_date")):
                raise ExecutionError(
                    BAD_REQUEST, "from_date and to_date must be used together"
                )
            variables["from_date"] = params["from_date"]
            variables["to_date"] = params["to_date"]
        board_id = params.get("board_id")
        if board_id:
            query = """
                query ($board_ids: [ID!]!, $limit: Int, $page: Int, $ids: [ID!], $from_date: ISO8601DateTime, $to_date: ISO8601DateTime, $board_updates_only: Boolean) {
                    boards(ids: $board_ids) {
                        updates(limit: $limit, page: $page, ids: $ids, from_date: $from_date, to_date: $to_date, board_updates_only: $board_updates_only) {
                            id body text_body created_at updated_at item_id
                            creator { id name }
                        }
                    }
                }
            """
            variables["board_ids"] = [str(board_id)]
            if params.get("board_updates_only") is not None:
                variables["board_updates_only"] = bool(params["board_updates_only"])
            data = self._graphql(query, credentials, variables=variables)
            boards = data.get("boards", [])
            if not boards:
                raise ExecutionError(NOT_FOUND, f"board {board_id} not found")
            return {"updates": boards[0].get("updates") or []}
        data = self._graphql(query, credentials, variables=variables)
        return {"updates": data.get("updates") or []}

    def _list_replies(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_ids")
        query = """
            query ($board_ids: [ID!]!, $limit: Int, $page: Int, $created_at_from: String, $created_at_to: String) {
                replies(
                    board_ids: $board_ids
                    limit: $limit
                    page: $page
                    created_at_from: $created_at_from
                    created_at_to: $created_at_to
                ) {
                    id body text_body kind created_at updated_at
                    creator { id name }
                }
            }
        """
        variables: dict = {
            "board_ids": _ids(params["board_ids"]),
            "limit": params.get("limit", 25),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        for key in ("created_at_from", "created_at_to"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(query, credentials, variables=variables)
        return {"replies": data.get("replies") or []}

    def _edit_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id", "body")
        mutation = """
            mutation ($id: ID!, $body: String!) {
                edit_update(id: $id, body: $body) { id body updated_at }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"id": str(params["update_id"]), "body": params["body"]},
        )
        return {"update": data.get("edit_update") or {}}

    def _unlike_update(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        mutation = """
            mutation ($update_id: ID!) { unlike_update(update_id: $update_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"update_id": str(params["update_id"])}
        )
        return {"unliked_update_id": (data.get("unlike_update") or {}).get("id")}

    def _pin_toggle(self, params, credentials, operation: str) -> dict:
        _require(params, "update_id")
        mutation = f"""
            mutation ($id: ID!, $item_id: ID) {{
                {operation}(id: $id, item_id: $item_id) {{
                    id pinned_to_top {{ item_id }}
                }}
            }}
        """
        variables: dict = {"id": str(params["update_id"])}
        if params.get("item_id"):
            variables["item_id"] = str(params["item_id"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"update": data.get(operation) or {}}

    def _pin_update(self, params: dict, credentials: dict) -> dict:
        return self._pin_toggle(params, credentials, "pin_to_top")

    def _unpin_update(self, params: dict, credentials: dict) -> dict:
        return self._pin_toggle(params, credentials, "unpin_from_top")

    # ── Notifications / Tags extra ───────────────────────────────

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int, $cursor: ID, $filter_read: Boolean, $since: ISO8601DateTime) {
                notifications(limit: $limit, cursor: $cursor, filter_read: $filter_read, since: $since) {
                    id title text read created_at
                    creators { id name }
                    board { id name }
                    item { id name }
                    update { id }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("cursor"):
            variables["cursor"] = str(params["cursor"])
        if params.get("unread_only") is not None:
            variables["filter_read"] = bool(params["unread_only"])
        if params.get("since"):
            variables["since"] = params["since"]
        data = self._graphql(query, credentials, variables=variables)
        return {"notifications": data.get("notifications") or []}

    def _create_or_get_tag(self, params: dict, credentials: dict) -> dict:
        _require(params, "tag_name")
        mutation = """
            mutation ($tag_name: String, $board_id: ID) {
                create_or_get_tag(tag_name: $tag_name, board_id: $board_id) { id name color }
            }
        """
        variables: dict = {"tag_name": params["tag_name"]}
        if params.get("board_id"):
            variables["board_id"] = str(params["board_id"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"tag": data.get("create_or_get_tag") or {}}

    # ── Docs ─────────────────────────────────────────────────────

    def _list_docs(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int, $page: Int, $ids: [ID!], $object_ids: [ID!], $workspace_ids: [ID], $order_by: DocsOrderBy) {
                docs(
                    limit: $limit
                    page: $page
                    ids: $ids
                    object_ids: $object_ids
                    workspace_ids: $workspace_ids
                    order_by: $order_by
                ) {
                    id object_id name doc_kind doc_folder_id workspace_id
                    url relative_url created_at updated_at
                    created_by { id name }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("page"):
            variables["page"] = int(params["page"])
        for key in ("ids", "object_ids", "workspace_ids"):
            if params.get(key):
                variables[key] = _ids(params[key])
        if params.get("order_by"):
            variables["order_by"] = params["order_by"]
        data = self._graphql(query, credentials, variables=variables)
        return {"docs": data.get("docs") or []}

    def _create_doc(self, params: dict, credentials: dict) -> dict:
        if params.get("item_id") or params.get("column_id"):
            _require(params, "item_id", "column_id")
            location = {
                "board": {
                    "item_id": str(params["item_id"]),
                    "column_id": str(params["column_id"]),
                }
            }
        else:
            _require(params, "workspace_id", "name")
            workspace: dict = {
                "workspace_id": str(params["workspace_id"]),
                "name": params["name"],
            }
            if params.get("kind"):
                workspace["kind"] = params["kind"]
            location = {"workspace": workspace}
        mutation = """
            mutation ($location: CreateDocInput!) {
                create_doc(location: $location) { id object_id name url }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"location": location},
            idempotency_key=params.get("idempotency_key"),
        )
        return {"doc": data.get("create_doc") or {}}

    def _doc_json_result(self, data: dict, operation: str):
        result = data.get(operation)
        if isinstance(result, str):
            try:
                return json.loads(result)
            except ValueError:
                return result
        return result

    def _delete_doc(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id")
        mutation = """
            mutation ($docId: ID!) { delete_doc(docId: $docId) }
        """
        data = self._graphql(
            mutation, credentials, variables={"docId": str(params["doc_id"])}
        )
        return {"result": self._doc_json_result(data, "delete_doc")}

    def _duplicate_doc(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id")
        mutation = """
            mutation ($docId: ID!, $duplicateType: DuplicateType) {
                duplicate_doc(docId: $docId, duplicateType: $duplicateType)
            }
        """
        variables: dict = {"docId": str(params["doc_id"])}
        if params.get("duplicate_type"):
            variables["duplicateType"] = params["duplicate_type"]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": self._doc_json_result(data, "duplicate_doc")}

    def _update_doc_name(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id", "name")
        mutation = """
            mutation ($docId: ID!, $name: String!) {
                update_doc_name(docId: $docId, name: $name)
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "docId": str(params["doc_id"]),
                "name": params["name"],
            },
        )
        return {"result": self._doc_json_result(data, "update_doc_name")}

    def _add_doc_markdown(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id", "markdown")
        mutation = """
            mutation ($docId: ID!, $markdown: String!, $afterBlockId: String) {
                add_content_to_doc_from_markdown(
                    docId: $docId
                    markdown: $markdown
                    afterBlockId: $afterBlockId
                ) { success block_ids error }
            }
        """
        variables: dict = {
            "docId": str(params["doc_id"]),
            "markdown": params["markdown"],
        }
        if params.get("after_block_id"):
            variables["afterBlockId"] = str(params["after_block_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("add_content_to_doc_from_markdown") or {}}

    def _import_doc_from_html(self, params: dict, credentials: dict) -> dict:
        _require(params, "workspace_id", "html")
        mutation = """
            mutation ($html: String!, $workspaceId: ID!, $title: String, $folderId: ID, $kind: DocKind) {
                import_doc_from_html(
                    html: $html
                    workspaceId: $workspaceId
                    title: $title
                    folderId: $folderId
                    kind: $kind
                ) { success doc_id error }
            }
        """
        variables: dict = {
            "html": params["html"],
            "workspaceId": str(params["workspace_id"]),
        }
        if params.get("title"):
            variables["title"] = params["title"]
        if params.get("folder_id"):
            variables["folderId"] = str(params["folder_id"])
        if params.get("kind"):
            variables["kind"] = params["kind"]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("import_doc_from_html") or {}}

    def _export_doc_markdown(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id")
        query = """
            query ($docId: ID!, $blockIds: [String!]) {
                export_markdown_from_doc(docId: $docId, blockIds: $blockIds) {
                    success markdown error
                }
            }
        """
        variables: dict = {"docId": str(params["doc_id"])}
        if params.get("block_ids"):
            variables["blockIds"] = [str(b) for b in params["block_ids"]]
        data = self._graphql(query, credentials, variables=variables)
        return {"result": data.get("export_markdown_from_doc") or {}}

    def _get_doc_version_history(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id")
        query = """
            query ($doc_id: ID!, $since: String, $until: String) {
                doc_version_history(doc_id: $doc_id, since: $since, until: $until) {
                    doc_id
                    restoring_points { date user_ids type }
                }
            }
        """
        variables: dict = {"doc_id": str(params["object_id"])}
        for key in ("since", "until"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(query, credentials, variables=variables)
        return {"history": data.get("doc_version_history") or {}}

    # ── Doc blocks ───────────────────────────────────────────────

    def _list_doc_blocks(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id")
        query = """
            query ($ids: [ID!], $limit: Int, $page: Int) {
                docs(ids: $ids) {
                    id
                    blocks(limit: $limit, page: $page) {
                        id type content position parent_block_id
                        created_at updated_at
                        created_by { id name }
                    }
                }
            }
        """
        variables: dict = {
            "ids": [str(params["doc_id"])],
            "limit": params.get("limit", 25),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        data = self._graphql(query, credentials, variables=variables)
        docs = data.get("docs") or []
        if not docs:
            raise ExecutionError(NOT_FOUND, f"doc {params['doc_id']} not found")
        return {"blocks": docs[0].get("blocks") or []}

    def _create_doc_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id", "type", "content")
        mutation = """
            mutation ($doc_id: ID!, $type: DocBlockContentType!, $content: JSON!, $after_block_id: String, $parent_block_id: String) {
                create_doc_block(
                    doc_id: $doc_id
                    type: $type
                    content: $content
                    after_block_id: $after_block_id
                    parent_block_id: $parent_block_id
                ) { id type content parent_block_id }
            }
        """
        variables: dict = {
            "doc_id": str(params["doc_id"]),
            "type": params["type"],
            "content": json.dumps(params["content"]),
        }
        for key in ("after_block_id", "parent_block_id"):
            if params.get(key):
                variables[key] = str(params[key])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"block": data.get("create_doc_block") or {}}

    def _update_doc_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "block_id", "content")
        mutation = """
            mutation ($block_id: String!, $content: JSON!) {
                update_doc_block(block_id: $block_id, content: $content) {
                    id type content
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "block_id": str(params["block_id"]),
                "content": json.dumps(params["content"]),
            },
        )
        return {"block": data.get("update_doc_block") or {}}

    def _delete_doc_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "block_id")
        mutation = """
            mutation ($block_id: String!) { delete_doc_block(block_id: $block_id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"block_id": str(params["block_id"])}
        )
        return {"deleted_block_id": (data.get("delete_doc_block") or {}).get("id")}

    # ── Board hierarchy, exports and schemas ─────────────────────

    def _hierarchy_attributes(self, params: dict) -> dict:
        attributes: dict = {}
        for key in ("workspace_id", "folder_id", "account_product_id"):
            if params.get(key):
                attributes[key] = str(params[key])
        if params.get("position_object_id") or params.get("position_object_type"):
            _require(params, "position_object_id", "position_object_type")
            position: dict = {
                "object_id": str(params["position_object_id"]),
                "object_type": params["position_object_type"],
            }
            if params.get("position_is_after") is not None:
                position["is_after"] = bool(params["position_is_after"])
            attributes["position"] = position
        if not attributes:
            raise ExecutionError(
                BAD_REQUEST, "at least one location or position field is required"
            )
        return attributes

    def _update_board_hierarchy(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        mutation = """
            mutation ($board_id: ID!, $attributes: UpdateBoardHierarchyAttributesInput!) {
                update_board_hierarchy(board_id: $board_id, attributes: $attributes) {
                    success message
                    board { id name workspace_id board_folder_id }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "attributes": self._hierarchy_attributes(params),
            },
        )
        return {"result": data.get("update_board_hierarchy") or {}}

    def _create_board_export(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        mutation = """
            mutation ($board_id: ID!, $export_options: CreateBoardExportOptionsInput, $time_zone: String) {
                create_board_export(
                    board_id: $board_id
                    export_options: $export_options
                    time_zone: $time_zone
                ) {
                    __typename
                    ... on ExportFile { download_url expires_at }
                    ... on ExportAsyncJob { job_id }
                }
            }
        """
        options: dict = {}
        for key in ("include_subitems", "include_item_identifiers"):
            if params.get(key) is not None:
                options[key] = bool(params[key])
        for key in (
            "header_row",
            "people_column_format",
            "connected_item_column_format",
        ):
            if params.get(key):
                options[key] = params[key]
        if params.get("columns_order"):
            options["columns_order"] = [str(c) for c in params["columns_order"]]
        variables: dict = {"board_id": str(params["board_id"])}
        if options:
            variables["export_options"] = options
        if params.get("time_zone"):
            variables["time_zone"] = params["time_zone"]
        data = self._graphql(mutation, credentials, variables=variables)
        return {"export": data.get("create_board_export") or {}}

    def _get_board_export_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "job_id")
        query = """
            query ($job_id: ID!) {
                export_job_status(job_id: $job_id) {
                    status download_url failure_reason failure_message
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"job_id": str(params["job_id"])}
        )
        status = data.get("export_job_status")
        if status is None:
            raise ExecutionError(NOT_FOUND, f"export job {params['job_id']} not found")
        return {"export_job": status}

    def _table_view_variables(self, params: dict) -> dict:
        variables = self._view_variables(params)
        if params.get("sort"):
            variables["sort"] = params["sort"]
        return variables

    def _create_view_table(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        mutation = """
            mutation ($board_id: ID!, $name: String, $filter: ItemsQueryGroup, $settings: TableViewSettingsInput, $sort: [ItemsQueryOrderBy!], $tags: [String!], $filter_user_id: ID, $filter_team_id: ID) {
                create_view_table(
                    board_id: $board_id
                    name: $name
                    filter: $filter
                    settings: $settings
                    sort: $sort
                    tags: $tags
                    filter_user_id: $filter_user_id
                    filter_team_id: $filter_team_id
                ) { id name type }
            }
        """
        variables = self._table_view_variables(params)
        variables["board_id"] = str(params["board_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"view": data.get("create_view_table") or {}}

    def _update_view_table(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "view_id")
        mutation = """
            mutation ($board_id: ID!, $view_id: ID!, $name: String, $filter: ItemsQueryGroup, $settings: TableViewSettingsInput, $sort: [ItemsQueryOrderBy!], $tags: [String!], $filter_user_id: ID, $filter_team_id: ID) {
                update_view_table(
                    board_id: $board_id
                    view_id: $view_id
                    name: $name
                    filter: $filter
                    settings: $settings
                    sort: $sort
                    tags: $tags
                    filter_user_id: $filter_user_id
                    filter_team_id: $filter_team_id
                ) { id name type }
            }
        """
        variables = self._table_view_variables(params)
        if not variables:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        variables.update(
            {"board_id": str(params["board_id"]), "view_id": str(params["view_id"])}
        )
        data = self._graphql(mutation, credentials, variables=variables)
        return {"view": data.get("update_view_table") or {}}

    def _get_view_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "type", "mutation_type")
        query = """
            query ($type: ViewKind!, $mutationType: ViewMutationKind!) {
                get_view_schema_by_type(type: $type, mutationType: $mutationType)
            }
        """
        data = self._graphql(
            query,
            credentials,
            variables={"type": params["type"], "mutationType": params["mutation_type"]},
        )
        return {"schema": self._doc_json_result(data, "get_view_schema_by_type")}

    def _get_column_type_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "column_type")
        query = """
            query ($type: ColumnType!) { get_column_type_schema(type: $type) }
        """
        data = self._graphql(
            query, credentials, variables={"type": params["column_type"]}
        )
        return {"schema": self._doc_json_result(data, "get_column_type_schema")}

    # ── Bulk doc blocks, doc diffs and item files ────────────────

    def _create_doc_blocks(self, params: dict, credentials: dict) -> dict:
        _require(params, "doc_id", "blocks")
        if len(params["blocks"]) > 25:
            raise ExecutionError(BAD_REQUEST, "at most 25 blocks per call")
        mutation = """
            mutation ($docId: ID!, $blocksInput: [CreateBlockInput!]!, $afterBlockId: String) {
                create_doc_blocks(
                    docId: $docId
                    blocksInput: $blocksInput
                    afterBlockId: $afterBlockId
                ) { id doc_id type position parent_block_id created_at }
            }
        """
        variables: dict = {
            "docId": str(params["doc_id"]),
            "blocksInput": params["blocks"],
        }
        if params.get("after_block_id"):
            variables["afterBlockId"] = str(params["after_block_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"blocks": data.get("create_doc_blocks") or []}

    def _get_doc_version_diff(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "date", "prev_date")
        query = """
            query ($doc_id: ID!, $date: String!, $prev_date: String!) {
                doc_version_diff(doc_id: $doc_id, date: $date, prev_date: $prev_date) {
                    doc_id date prev_date
                    blocks {
                        id type content summary parent_block_id
                        changes { added deleted changed }
                    }
                }
            }
        """
        data = self._graphql(
            query,
            credentials,
            variables={
                "doc_id": str(params["object_id"]),
                "date": params["date"],
                "prev_date": params["prev_date"],
            },
        )
        return {"diff": data.get("doc_version_diff") or {}}

    def _update_item_assets(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "item_id", "column_id", "files")
        files = []
        for f in params["files"]:
            if not isinstance(f, dict) or not f.get("file_type") or not f.get("name"):
                raise ExecutionError(BAD_REQUEST, "each file needs file_type and name")
            entry: dict = {"fileType": f["file_type"], "name": f["name"]}
            if f.get("asset_id"):
                entry["assetId"] = str(f["asset_id"])
            if f.get("link"):
                entry["linkToFile"] = f["link"]
            if f.get("object_id"):
                entry["objectId"] = str(f["object_id"])
            files.append(entry)
        mutation = """
            mutation ($board_id: ID!, $item_id: ID!, $column_id: String!, $files: [FileInput!]!) {
                update_assets_on_item(
                    board_id: $board_id
                    item_id: $item_id
                    column_id: $column_id
                    files: $files
                ) { id name assets { id name url file_extension } }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "item_id": str(params["item_id"]),
                "column_id": str(params["column_id"]),
                "files": files,
            },
        )
        return {"item": data.get("update_assets_on_item") or {}}

    # ── Dashboards and widgets ───────────────────────────────────

    def _create_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "workspace_id", "board_ids")
        mutation = """
            mutation ($name: String!, $workspace_id: ID!, $board_ids: [ID!]!, $kind: DashboardKind, $board_folder_id: ID) {
                create_dashboard(
                    name: $name
                    workspace_id: $workspace_id
                    board_ids: $board_ids
                    kind: $kind
                    board_folder_id: $board_folder_id
                ) { id name kind workspace_id board_folder_id }
            }
        """
        variables: dict = {
            "name": params["name"],
            "workspace_id": str(params["workspace_id"]),
            "board_ids": _ids(params["board_ids"]),
        }
        if params.get("kind"):
            variables["kind"] = params["kind"]
        if params.get("folder_id"):
            variables["board_folder_id"] = str(params["folder_id"])
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"dashboard": data.get("create_dashboard") or {}}

    def _update_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_id")
        mutation = """
            mutation ($id: ID!, $name: String, $kind: DashboardKind, $workspace_id: ID, $board_folder_id: ID) {
                update_dashboard(
                    id: $id
                    name: $name
                    kind: $kind
                    workspace_id: $workspace_id
                    board_folder_id: $board_folder_id
                ) { id name kind workspace_id board_folder_id }
            }
        """
        variables: dict = {}
        for key in ("name", "kind"):
            if params.get(key):
                variables[key] = params[key]
        if params.get("workspace_id"):
            variables["workspace_id"] = str(params["workspace_id"])
        if params.get("folder_id"):
            variables["board_folder_id"] = str(params["folder_id"])
        if not variables:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        variables["id"] = str(params["dashboard_id"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"dashboard": data.get("update_dashboard") or {}}

    def _update_dashboard_hierarchy(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_id")
        mutation = """
            mutation ($overview_id: ID!, $attributes: UpdateOverviewHierarchyAttributesInput!) {
                update_overview_hierarchy(overview_id: $overview_id, attributes: $attributes) {
                    success message
                    overview { id name kind state workspace_id folder_id }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "overview_id": str(params["dashboard_id"]),
                "attributes": self._hierarchy_attributes(params),
            },
        )
        return {"result": data.get("update_overview_hierarchy") or {}}

    def _delete_dashboard(self, params: dict, credentials: dict) -> dict:
        _require(params, "dashboard_id")
        mutation = "mutation ($id: ID!) { delete_dashboard(id: $id) }"
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["dashboard_id"])}
        )
        return {"deleted": bool(data.get("delete_dashboard"))}

    def _create_widget(self, params: dict, credentials: dict) -> dict:
        _require(params, "parent_kind", "parent_id", "kind", "name", "settings")
        mutation = """
            mutation ($parent: WidgetParentInput!, $kind: ExternalWidget!, $name: String!, $settings: JSON!, $filter: ItemsQueryGroup) {
                create_widget(
                    parent: $parent
                    kind: $kind
                    name: $name
                    settings: $settings
                    filter: $filter
                ) { id name kind parent { id kind } }
            }
        """
        variables: dict = {
            "parent": {
                "kind": params["parent_kind"],
                "id": str(params["parent_id"]),
            },
            "kind": params["kind"],
            "name": params["name"],
            "settings": params["settings"],
        }
        if params.get("filter"):
            variables["filter"] = params["filter"]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"widget": data.get("create_widget") or {}}

    def _delete_widget(self, params: dict, credentials: dict) -> dict:
        _require(params, "widget_id")
        mutation = "mutation ($id: ID!) { delete_widget(id: $id) }"
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["widget_id"])}
        )
        return {"deleted": bool(data.get("delete_widget"))}

    def _get_widgets_schema(self, params: dict, credentials: dict) -> dict:
        query = "query { all_widgets_schema { widget_type schema } }"
        data = self._graphql(query, credentials)
        schemas = data.get("all_widgets_schema") or []
        if params.get("widget_type"):
            schemas = [
                s for s in schemas if s.get("widget_type") == params["widget_type"]
            ]
        return {"schemas": schemas}

    # ── Departments ──────────────────────────────────────────────

    def _list_departments(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($ids: [ID!]) {
                departments(ids: $ids) {
                    id name assigned_seats reserved_seats
                    members { id name }
                    owners { id name }
                }
            }
        """
        variables: dict = {}
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        data = self._graphql(query, credentials, variables=variables)
        return {"departments": data.get("departments") or []}

    def _department_data(self, params: dict) -> dict:
        fields: dict = {}
        if params.get("name"):
            fields["name"] = params["name"]
        if params.get("reserved_seats") is not None:
            fields["reserved_seats"] = int(params["reserved_seats"])
        return fields

    def _create_department(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        mutation = """
            mutation ($data: CreateDepartmentDataInput!) {
                create_department(data: $data) { id name reserved_seats assigned_seats }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"data": self._department_data(params)},
            idempotency_key=params.get("idempotency_key"),
        )
        return {"department": data.get("create_department") or {}}

    def _update_department(self, params: dict, credentials: dict) -> dict:
        _require(params, "department_id")
        fields = self._department_data(params)
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        mutation = """
            mutation ($department_id: ID!, $data: UpdateDepartmentOptionsInput) {
                update_department(department_id: $department_id, data: $data) {
                    id name reserved_seats assigned_seats
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"department_id": str(params["department_id"]), "data": fields},
        )
        return {"department": data.get("update_department") or {}}

    def _delete_department(self, params: dict, credentials: dict) -> dict:
        _require(params, "department_id")
        mutation = """
            mutation ($department_id: ID!) {
                delete_department(department_id: $department_id) { id name }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"department_id": str(params["department_id"])},
        )
        return {"department": data.get("delete_department") or {}}

    def _assign_department_members(self, params: dict, credentials: dict) -> dict:
        _require(params, "department_id", "user_ids")
        mutation = """
            mutation ($department_id: ID!, $user_ids: [ID!]!) {
                assign_department_members(department_id: $department_id, user_ids: $user_ids) {
                    successful_users { id name }
                    failed_users { id name }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "department_id": str(params["department_id"]),
                "user_ids": _ids(params["user_ids"]),
            },
        )
        return {"result": data.get("assign_department_members") or {}}

    def _assign_department_owner(self, params: dict, credentials: dict) -> dict:
        _require(params, "department_id", "user_id")
        mutation = """
            mutation ($department_id: ID!, $user_id: ID!) {
                assign_department_owner(department_id: $department_id, user_id: $user_id) {
                    owner { id name }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "department_id": str(params["department_id"]),
                "user_id": str(params["user_id"]),
            },
        )
        return {"result": data.get("assign_department_owner") or {}}

    def _unassign_department_owners(self, params: dict, credentials: dict) -> dict:
        _require(params, "department_id", "user_ids")
        mutation = """
            mutation ($department_id: ID!, $user_ids: [ID!]!) {
                unassign_department_owners(department_id: $department_id, user_ids: $user_ids) {
                    unassigned_users { id name }
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "department_id": str(params["department_id"]),
                "user_ids": _ids(params["user_ids"]),
            },
        )
        return {"result": data.get("unassign_department_owners") or {}}

    # ── Favorites ────────────────────────────────────────────────

    _FAVORITE_FIELDS = """
        id accountId folderId position createdAt updatedAt
        object { id type }
    """

    def _favorite_object(self, params: dict) -> dict:
        return {"id": str(params["object_id"]), "type": params["object_type"]}

    def _favorite_position(self, params: dict) -> Optional[dict]:
        for side, key in (("before", "nextObject"), ("after", "prevObject")):
            if params.get(f"{side}_object_id") or params.get(f"{side}_object_type"):
                _require(params, f"{side}_object_id", f"{side}_object_type")
                return {
                    key: {
                        "id": str(params[f"{side}_object_id"]),
                        "type": params[f"{side}_object_type"],
                    }
                }
        return None

    def _list_favorites(self, params: dict, credentials: dict) -> dict:
        query = f"query {{ favorites {{ {self._FAVORITE_FIELDS} }} }}"
        data = self._graphql(query, credentials)
        return {"favorites": data.get("favorites") or []}

    def _create_favorite(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "object_type")
        favorite: dict = {"object": self._favorite_object(params)}
        if params.get("name"):
            favorite["name"] = params["name"]
        position = self._favorite_position(params)
        if position:
            favorite["newPosition"] = position
        mutation = f"""
            mutation ($input: CreateFavoriteInput!) {{
                create_favorite(input: $input) {{ favorite {{ {self._FAVORITE_FIELDS} }} }}
            }}
        """
        data = self._graphql(mutation, credentials, variables={"input": favorite})
        return {"favorite": (data.get("create_favorite") or {}).get("favorite") or {}}

    def _update_favorite_position(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "object_type")
        favorite: dict = {"object": self._favorite_object(params)}
        position = self._favorite_position(params)
        if position:
            favorite["newPosition"] = position
        if params.get("folder_id"):
            favorite["newFolder"] = str(params["folder_id"])
        if len(favorite) == 1:
            raise ExecutionError(
                BAD_REQUEST, "a before/after object or folder_id is required"
            )
        mutation = f"""
            mutation ($input: UpdateObjectHierarchyPositionInput!) {{
                update_favorite_position(input: $input) {{
                    favorite {{ {self._FAVORITE_FIELDS} }}
                }}
            }}
        """
        data = self._graphql(mutation, credentials, variables={"input": favorite})
        return {
            "favorite": (data.get("update_favorite_position") or {}).get("favorite")
            or {}
        }

    def _delete_favorite(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "object_type")
        mutation = """
            mutation ($input: DeleteFavoriteInput!) {
                delete_favorite(input: $input) { success }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"input": {"object": self._favorite_object(params)}},
        )
        return {"deleted": bool((data.get("delete_favorite") or {}).get("success"))}

    # ── Search and aggregation ───────────────────────────────────

    _SEARCH_SPECS = {
        "items": (
            "id name url board_id workspace_id",
            {"board_ids": "[ID!]", "workspace_ids": "[ID!]"},
        ),
        "boards": (
            "id name description creator_id workspace_id url",
            {"board_ids": "[ID!]", "workspace_ids": "[ID!]"},
        ),
        "docs": ("id name workspace_id", {"ids": "[ID!]", "workspace_ids": "[ID!]"}),
        "users": ("id name email", {}),
        "workspaces": ("id name kind description state", {}),
        "updates": (
            "id body creator_id item_id board_id created_at updated_at",
            {"board_ids": "[ID!]", "creator_ids": "[ID!]"},
        ),
        "timeline_items": (
            "id account_id item_id board_id type product_kind title summary"
            " content created_at updated_at",
            {
                "board_ids": "[ID!]",
                "workspace_ids": "[ID!]",
                "item_ids": "[ID!]",
                "type": "TimelineItemKind",
                "product_kind": "TimelineItemProductKind",
            },
        ),
    }

    _DATE_RANGE_KEYS = (
        "created_before",
        "created_after",
        "updated_before",
        "updated_after",
    )

    def _search(self, entity: str, params: dict, credentials: dict) -> dict:
        _require(params, "query")
        fields, filters = self._SEARCH_SPECS[entity]
        declared = {
            "query": "String!",
            "limit": "Int",
            "strategy": "SearchStrategy",
            "date_range": "CrossEntityDateRangeInput",
        }
        declared.update(filters)
        variables: dict = {"query": params["query"]}
        if params.get("limit"):
            variables["limit"] = int(params["limit"])
        if params.get("strategy"):
            variables["strategy"] = params["strategy"]
        date_range = {k: params[k] for k in self._DATE_RANGE_KEYS if params.get(k)}
        if date_range:
            variables["date_range"] = date_range
        for key, gql_type in filters.items():
            value = params.get(key)
            if not value:
                continue
            variables[key] = _ids(value) if gql_type == "[ID!]" else value
        used = {k: declared[k] for k in variables}
        signature = ", ".join(f"${k}: {t}" for k, t in used.items())
        arguments = ", ".join(f"{k}: ${k}" for k in used)
        query = f"""
            query ({signature}) {{
                search {{
                    {entity}({arguments}) {{
                        results {{ id indexed_data {{ {fields} }} }}
                    }}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        container = (data.get("search") or {}).get(entity) or {}
        return {"results": container.get("results") or []}

    def _search_items(self, params: dict, credentials: dict) -> dict:
        return self._search("items", params, credentials)

    def _search_boards(self, params: dict, credentials: dict) -> dict:
        return self._search("boards", params, credentials)

    def _search_docs(self, params: dict, credentials: dict) -> dict:
        return self._search("docs", params, credentials)

    def _search_users(self, params: dict, credentials: dict) -> dict:
        return self._search("users", params, credentials)

    def _search_workspaces(self, params: dict, credentials: dict) -> dict:
        return self._search("workspaces", params, credentials)

    def _search_updates(self, params: dict, credentials: dict) -> dict:
        return self._search("updates", params, credentials)

    def _search_timeline_items(self, params: dict, credentials: dict) -> dict:
        return self._search("timeline_items", params, credentials)

    def _aggregate_board(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "select")
        aggregate: dict = {
            "from": {"type": "TABLE", "id": str(params["board_id"])},
            "select": params["select"],
        }
        if params.get("group_by"):
            aggregate["group_by"] = params["group_by"]
        if params.get("filter"):
            aggregate["query"] = params["filter"]
        if params.get("limit"):
            aggregate["limit"] = int(params["limit"])
        query = """
            query ($query: AggregateQueryInput!) {
                aggregate(query: $query) {
                    results {
                        entries {
                            alias
                            value {
                                ... on AggregateBasicAggregationResult { result }
                                ... on AggregateGroupByResult { value }
                            }
                        }
                    }
                }
            }
        """
        data = self._graphql(query, credentials, variables={"query": aggregate})
        return {"results": (data.get("aggregate") or {}).get("results") or []}

    # ── Account metadata, activity and notification settings ─────

    def _list_account_roles(self, params: dict, credentials: dict) -> dict:
        data = self._graphql(
            "query { account_roles { id name roleType } }", credentials
        )
        return {"roles": data.get("account_roles") or []}

    def _list_user_configs(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($kinds: [String!], $visibility: String) {
                user_configs(kinds: $kinds, visibility: $visibility) {
                    kind role_id visibility
                }
            }
        """
        variables: dict = {}
        if params.get("kinds"):
            variables["kinds"] = [str(k) for k in params["kinds"]]
        if params.get("visibility"):
            variables["visibility"] = params["visibility"]
        data = self._graphql(query, credentials, variables=variables)
        return {"user_configs": data.get("user_configs") or []}

    def _list_user_activity_logs(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_id", "from_date", "to_date")
        query = """
            query ($ids: [ID!], $from: String, $to: String, $board_ids: [ID!], $event_types: [String!], $limit: Int, $cursor: String) {
                users(ids: $ids) {
                    id
                    activity_logs(
                        from: $from
                        to: $to
                        board_ids: $board_ids
                        event_types: $event_types
                        limit: $limit
                        cursor: $cursor
                    ) {
                        cursor
                        logs { id account_id user_id event entity data created_at }
                    }
                }
            }
        """
        variables: dict = {
            "ids": [str(params["user_id"])],
            "from": params["from_date"],
            "to": params["to_date"],
            "limit": params.get("limit", 50),
        }
        if params.get("board_ids"):
            variables["board_ids"] = _ids(params["board_ids"])
        if params.get("event_types"):
            variables["event_types"] = [str(e) for e in params["event_types"]]
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        data = self._graphql(query, credentials, variables=variables)
        users = data.get("users") or []
        if not users:
            raise ExecutionError(NOT_FOUND, f"user {params['user_id']} not found")
        page = users[0].get("activity_logs") or {}
        return {"logs": page.get("logs") or [], "cursor": page.get("cursor")}

    def _get_api_versions(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                version { kind value display_name }
                versions { kind value display_name }
            }
        """
        data = self._graphql(query, credentials)
        return {
            "version": data.get("version") or {},
            "versions": data.get("versions") or [],
        }

    def _get_complexity(self, params: dict, credentials: dict) -> dict:
        query = "query { complexity { before query after reset_in_x_seconds } }"
        data = self._graphql(query, credentials)
        return {"complexity": data.get("complexity") or {}}

    def _list_update_viewers(self, params: dict, credentials: dict) -> dict:
        _require(params, "update_id")
        query = """
            query ($ids: [ID!], $limit: Int, $page: Int) {
                updates(ids: $ids) {
                    id
                    viewers(limit: $limit, page: $page) {
                        user_id medium
                        user { id name }
                    }
                }
            }
        """
        variables: dict = {
            "ids": [str(params["update_id"])],
            "limit": params.get("limit", 100),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        data = self._graphql(query, credentials, variables=variables)
        updates = data.get("updates") or []
        if not updates:
            raise ExecutionError(NOT_FOUND, f"update {params['update_id']} not found")
        return {"viewers": updates[0].get("viewers") or []}

    def _get_board_mute_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_ids")
        query = """
            query ($board_ids: [ID!]!) {
                mute_board_settings(board_ids: $board_ids) { board_id mute_state enabled }
            }
        """
        data = self._graphql(
            query, credentials, variables={"board_ids": _ids(params["board_ids"])}
        )
        return {"settings": data.get("mute_board_settings") or []}

    def _update_board_mute_settings(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "mute_state")
        if params["mute_state"] == "CUSTOM_SETTINGS" and not params.get("enabled"):
            raise ExecutionError(BAD_REQUEST, "enabled is required for CUSTOM_SETTINGS")
        mutation = """
            mutation ($board_id: String!, $mute_state: BoardMuteState!, $enabled: [CustomizableBoardSettings!]) {
                update_mute_board_settings(
                    board_id: $board_id
                    mute_state: $mute_state
                    enabled: $enabled
                ) { board_id mute_state enabled }
            }
        """
        variables: dict = {
            "board_id": str(params["board_id"]),
            "mute_state": params["mute_state"],
        }
        if params.get("enabled"):
            variables["enabled"] = list(params["enabled"])
        data = self._graphql(mutation, credentials, variables=variables)
        return {"settings": data.get("update_mute_board_settings") or []}

    def _get_notification_settings(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($scope_type: ScopeType!, $scope_id: Int, $channels: [ChannelType!], $setting_kinds: [String!]) {
                notifications_settings(
                    scope_type: $scope_type
                    scope_id: $scope_id
                    channels: $channels
                    setting_kinds: $setting_kinds
                ) {
                    kind description is_for_admins_only is_for_non_guests_only
                    channels { name enabled editable_status }
                }
            }
        """
        variables: dict = {"scope_type": params.get("scope_type", "User")}
        if params.get("user_id"):
            variables["scope_id"] = _int_id(params["user_id"], "user_id")
        if params.get("channels"):
            variables["channels"] = list(params["channels"])
        if params.get("setting_kinds"):
            variables["setting_kinds"] = [str(k) for k in params["setting_kinds"]]
        data = self._graphql(query, credentials, variables=variables)
        return {"settings": data.get("notifications_settings") or []}

    # ── Templates, audit logs and API usage ──────────────────────

    def _use_template(self, params: dict, credentials: dict) -> dict:
        _require(params, "template_id")
        mutation = """
            mutation ($template_id: Int!, $destination_workspace_id: Int, $destination_folder_id: Int, $destination_folder_name: String, $destination_name: String, $board_kind: BoardKind, $board_owner_ids: [Int], $board_owner_team_ids: [Int], $board_subscriber_ids: [Int], $board_subscriber_teams_ids: [Int], $skip_target_folder_creation: Boolean, $solution_extra_options: JSON) {
                use_template(
                    template_id: $template_id
                    destination_workspace_id: $destination_workspace_id
                    destination_folder_id: $destination_folder_id
                    destination_folder_name: $destination_folder_name
                    destination_name: $destination_name
                    board_kind: $board_kind
                    board_owner_ids: $board_owner_ids
                    board_owner_team_ids: $board_owner_team_ids
                    board_subscriber_ids: $board_subscriber_ids
                    board_subscriber_teams_ids: $board_subscriber_teams_ids
                    skip_target_folder_creation: $skip_target_folder_creation
                    solution_extra_options: $solution_extra_options
                ) { process_id }
            }
        """
        variables: dict = {"template_id": _int_id(params["template_id"], "template_id")}
        for key in ("destination_workspace_id", "destination_folder_id"):
            if params.get(key):
                variables[key] = _int_id(params[key], key)
        for key in ("destination_folder_name", "destination_name", "board_kind"):
            if params.get(key):
                variables[key] = params[key]
        for key in (
            "board_owner_ids",
            "board_owner_team_ids",
            "board_subscriber_ids",
            "board_subscriber_teams_ids",
        ):
            if params.get(key):
                variables[key] = [_int_id(v, key) for v in params[key]]
        if params.get("skip_target_folder_creation") is not None:
            variables["skip_target_folder_creation"] = bool(
                params["skip_target_folder_creation"]
            )
        if params.get("solution_extra_options"):
            variables["solution_extra_options"] = params["solution_extra_options"]
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"installation": data.get("use_template") or {}}

    def _get_template_installation_status(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "process_id")
        query = """
            query ($process_id: ID!) {
                template_installation_status(process_id: $process_id) {
                    process_id status is_complete is_failed board_ids
                    board_ids_map { source_board_id created_board_id }
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"process_id": str(params["process_id"])}
        )
        status = data.get("template_installation_status")
        if status is None:
            raise ExecutionError(
                NOT_FOUND, f"installation {params['process_id']} not found or expired"
            )
        return {"installation": status}

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        query = """
            query ($limit: Int, $page: Int, $user_id: ID, $events: [String!], $ip_address: String, $start_time: ISO8601DateTime, $end_time: ISO8601DateTime) {
                audit_logs(
                    limit: $limit
                    page: $page
                    user_id: $user_id
                    events: $events
                    ip_address: $ip_address
                    start_time: $start_time
                    end_time: $end_time
                ) {
                    logs {
                        timestamp event user_agent ip_address
                        user { id name email }
                    }
                    pagination { has_more_pages next_page_number }
                }
            }
        """
        variables: dict = {"limit": params.get("limit", 25)}
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("user_id"):
            variables["user_id"] = str(params["user_id"])
        if params.get("events"):
            variables["events"] = [str(e) for e in params["events"]]
        for key in ("ip_address", "start_time", "end_time"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(query, credentials, variables=variables)
        page = data.get("audit_logs") or {}
        return {
            "logs": page.get("logs") or [],
            "pagination": page.get("pagination") or {},
        }

    def _list_audit_events(self, params: dict, credentials: dict) -> dict:
        query = "query { audit_event_catalogue { name description metadata_details } }"
        data = self._graphql(query, credentials)
        return {"events": data.get("audit_event_catalogue") or []}

    def _get_platform_api_usage(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                platform_api {
                    daily_limit { base total }
                    daily_analytics {
                        last_updated
                        by_day { day usage }
                        by_app { api_app_id usage app { id name } }
                        by_user { usage user { id name } }
                    }
                }
            }
        """
        data = self._graphql(query, credentials)
        return {"platform_api": data.get("platform_api") or {}}

    # ── Notetaker ────────────────────────────────────────────────

    def _list_notetaker_meetings(self, params: dict, credentials: dict) -> dict:
        transcript = " transcript { text start_time end_time speaker language }"
        query = f"""
            query ($limit: Int, $cursor: String, $filters: MeetingsFilterInput) {{
                notetaker {{
                    meetings(limit: $limit, cursor: $cursor, filters: $filters) {{
                        meetings {{
                            title start_time end_time recording_duration summary
                            access_type meeting_link
                            participants {{ email }}
                            topics {{ title talking_points {{ content }} }}
                            action_items {{ content is_completed owner due_date }}
                            {transcript if params.get("include_transcript") else ""}
                        }}
                        page_info {{ has_next_page cursor }}
                    }}
                }}
            }}
        """
        variables: dict = {"limit": params.get("limit", 10)}
        if params.get("cursor"):
            variables["cursor"] = params["cursor"]
        filters: dict = {}
        if params.get("ids"):
            filters["ids"] = _ids(params["ids"])
        if params.get("search"):
            filters["search"] = params["search"]
        if params.get("access"):
            filters["access"] = params["access"]
        if filters:
            variables["filters"] = filters
        data = self._graphql(query, credentials, variables=variables)
        page = ((data.get("notetaker") or {}).get("meetings")) or {}
        info = page.get("page_info") or {}
        return {
            "meetings": page.get("meetings") or [],
            "cursor": info.get("cursor") if info.get("has_next_page") else None,
        }

    # ── Email sequences ──────────────────────────────────────────

    def _list_enrollable_sequences(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        query = """
            query ($board_id: ID!) {
                allowed_sequences_to_enroll(board_id: $board_id) {
                    id title status context_type context_id user_id
                    step_count duration created_at updated_at
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"board_id": str(params["board_id"])}
        )
        return {"sequences": data.get("allowed_sequences_to_enroll") or []}

    def _enroll_items_in_sequence(self, params: dict, credentials: dict) -> dict:
        _require(params, "sequence_id", "board_id", "item_ids")
        if len(params["item_ids"]) > 50:
            raise ExecutionError(BAD_REQUEST, "at most 50 items per call")
        mutation = """
            mutation ($input: EnrollToSequenceInput!) {
                enroll_items_to_sequence(input: $input) {
                    succeeded_item_ids failed_item_ids
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "input": {
                    "sequence_id": str(params["sequence_id"]),
                    "board_id": str(params["board_id"]),
                    "item_ids": _ids(params["item_ids"]),
                }
            },
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("enroll_items_to_sequence") or {}}

    # ── AI ───────────────────────────────────────────────────────

    def _run_ai_prompt(self, params: dict, credentials: dict) -> dict:
        _require(params, "prompt")
        mutation = """
            mutation ($prompt: String!, $config: RunPromptConfigInput) {
                run_prompt(prompt: $prompt, config: $config) { content }
            }
        """
        config: dict = {}
        for key in ("model", "system_prompt"):
            if params.get(key):
                config[key] = params[key]
        if params.get("temperature") is not None:
            config["temperature"] = float(params["temperature"])
        if params.get("max_tokens"):
            config["max_tokens"] = int(params["max_tokens"])
        variables: dict = {"prompt": params["prompt"]}
        if config:
            variables["config"] = config
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"content": (data.get("run_prompt") or {}).get("content")}

    # ── Validations ──────────────────────────────────────────────

    def _get_board_validations(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        query = """
            query ($id: ID!) {
                validations(id: $id, type: board) { required_column_ids rules }
            }
        """
        data = self._graphql(
            query, credentials, variables={"id": str(params["board_id"])}
        )
        validations = data.get("validations") or {}
        if isinstance(validations.get("rules"), str):
            validations["rules"] = self._doc_json_result(validations, "rules")
        return {"validations": validations}

    def _required_column(self, params, credentials, operation: str) -> dict:
        _require(params, "board_id", "column_id")
        mutation = f"""
            mutation ($id: ID!, $column_id: String!) {{
                {operation}(id: $id, column_id: $column_id, type: board) {{
                    required_column_ids
                }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "id": str(params["board_id"]),
                "column_id": str(params["column_id"]),
            },
        )
        return {"required_columns": data.get(operation) or {}}

    def _add_required_column(self, params: dict, credentials: dict) -> dict:
        return self._required_column(params, credentials, "add_required_column")

    def _remove_required_column(self, params: dict, credentials: dict) -> dict:
        return self._required_column(params, credentials, "remove_required_column")

    def _validation_rule_input(self, params: dict) -> dict:
        rule: dict = {"then": params["then"]}
        if params.get("if"):
            rule["if"] = params["if"]
        return rule

    def _create_validation_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "then")
        mutation = """
            mutation ($id: ID!, $rule: ValidationRuleInput!) {
                create_validation_rule(id: $id, type: board, rule: $rule) { id if then }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "id": str(params["board_id"]),
                "rule": self._validation_rule_input(params),
            },
            idempotency_key=params.get("idempotency_key"),
        )
        return {"rule": data.get("create_validation_rule") or {}}

    def _update_validation_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "rule_id", "then")
        mutation = """
            mutation ($id: ID!, $rule_id: ID!, $rule: ValidationRuleInput!) {
                update_validation_rule(id: $id, type: board, rule_id: $rule_id, rule: $rule) {
                    id if then
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "id": str(params["board_id"]),
                "rule_id": str(params["rule_id"]),
                "rule": self._validation_rule_input(params),
            },
        )
        return {"rule": data.get("update_validation_rule") or {}}

    def _delete_validation_rule(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "rule_id")
        mutation = """
            mutation ($id: ID!, $rule_id: ID!) {
                delete_validation_rule(id: $id, type: board, rule_id: $rule_id) { id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "id": str(params["board_id"]),
                "rule_id": str(params["rule_id"]),
            },
        )
        return {"deleted_rule_id": (data.get("delete_validation_rule") or {}).get("id")}

    # ── Forms (WorkForms) ────────────────────────────────────────

    def _form_variables(self, params: dict, **extra) -> dict:
        _require(params, "form_token", *extra.pop("required", ()))
        return {"formToken": str(params["form_token"]), **extra}

    def _get_form(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($formToken: String!) {{
                form(formToken: $formToken) {{ {_FORM_FIELDS} }}
            }}
        """
        data = self._graphql(query, credentials, variables=self._form_variables(params))
        return {"form": data.get("form") or {}}

    def _create_form(self, params: dict, credentials: dict) -> dict:
        _require(params, "workspace_id")
        variables: dict = {"destination_workspace_id": str(params["workspace_id"])}
        if params.get("folder_id"):
            variables["destination_folder_id"] = str(params["folder_id"])
        for key, target in (
            ("folder_name", "destination_folder_name"),
            ("board_name", "destination_name"),
            ("board_kind", "board_kind"),
        ):
            if params.get(key):
                variables[target] = params[key]
        for key, target in (
            ("owner_ids", "board_owner_ids"),
            ("owner_team_ids", "board_owner_team_ids"),
            ("subscriber_ids", "board_subscriber_ids"),
            ("subscriber_team_ids", "board_subscriber_teams_ids"),
        ):
            if params.get(key):
                variables[target] = _ids(params[key])
        mutation = """
            mutation (
                $destination_workspace_id: ID!
                $destination_folder_id: ID
                $destination_folder_name: String
                $destination_name: String
                $board_kind: BoardKind
                $board_owner_ids: [ID!]
                $board_owner_team_ids: [ID!]
                $board_subscriber_ids: [ID!]
                $board_subscriber_teams_ids: [ID!]
            ) {
                create_form(
                    destination_workspace_id: $destination_workspace_id
                    destination_folder_id: $destination_folder_id
                    destination_folder_name: $destination_folder_name
                    destination_name: $destination_name
                    board_kind: $board_kind
                    board_owner_ids: $board_owner_ids
                    board_owner_team_ids: $board_owner_team_ids
                    board_subscriber_ids: $board_subscriber_ids
                    board_subscriber_teams_ids: $board_subscriber_teams_ids
                ) { boardId token }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"form": data.get("create_form") or {}}

    def _update_form(self, params: dict, credentials: dict) -> dict:
        form_input: dict = {}
        for key in ("title", "description"):
            if params.get(key) is not None:
                form_input[key] = params[key]
        if params.get("question_order"):
            form_input["questions"] = [{"id": str(q)} for q in params["question_order"]]
        if not form_input:
            raise ExecutionError(
                BAD_REQUEST, "title, description, or question_order is required"
            )
        mutation = f"""
            mutation ($formToken: String!, $input: UpdateFormInput!) {{
                update_form(formToken: $formToken, input: $input) {{ {_FORM_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=self._form_variables(params, input=form_input),
        )
        return {"form": data.get("update_form") or {}}

    def _update_form_settings(self, params: dict, credentials: dict) -> dict:
        settings = {
            key: params[key]
            for key in ("features", "appearance", "accessibility")
            if params.get(key)
        }
        if not settings:
            raise ExecutionError(
                BAD_REQUEST, "features, appearance, or accessibility is required"
            )
        mutation = f"""
            mutation ($formToken: String!, $settings: UpdateFormSettingsInput!) {{
                update_form_settings(formToken: $formToken, settings: $settings) {{
                    {_FORM_FIELDS}
                }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=self._form_variables(params, settings=settings),
        )
        return {"form": data.get("update_form_settings") or {}}

    def _form_toggle(self, params, credentials, operation: str) -> dict:
        mutation = f"""
            mutation ($formToken: String!) {{ {operation}(formToken: $formToken) }}
        """
        data = self._graphql(
            mutation, credentials, variables=self._form_variables(params)
        )
        return {"success": bool(data.get(operation))}

    def _activate_form(self, params: dict, credentials: dict) -> dict:
        return self._form_toggle(params, credentials, "activate_form")

    def _deactivate_form(self, params: dict, credentials: dict) -> dict:
        return self._form_toggle(params, credentials, "deactivate_form")

    def _set_form_password(self, params: dict, credentials: dict) -> dict:
        mutation = """
            mutation ($formToken: String!, $input: SetFormPasswordInput!) {
                set_form_password(formToken: $formToken, input: $input) { id title }
            }
        """
        variables = self._form_variables(
            params,
            required=("password",),
            input={"password": str(params.get("password") or "")},
        )
        data = self._graphql(mutation, credentials, variables=variables)
        return {"form": data.get("set_form_password") or {}}

    def _shorten_form_url(self, params: dict, credentials: dict) -> dict:
        mutation = """
            mutation ($formToken: String!) {
                shorten_form_url(formToken: $formToken) { enabled url }
            }
        """
        data = self._graphql(
            mutation, credentials, variables=self._form_variables(params)
        )
        return {"link": data.get("shorten_form_url") or {}}

    def _form_question_input(self, params: dict) -> dict:
        question: dict = {}
        for key in ("title", "type", "description", "required", "visible", "settings"):
            if params.get(key) is not None:
                question[key] = params[key]
        if params.get("options"):
            question["options"] = [{"label": str(o)} for o in params["options"]]
        return question

    def _create_form_question(self, params: dict, credentials: dict) -> dict:
        mutation = f"""
            mutation ($formToken: String!, $question: CreateQuestionInput!) {{
                create_form_question(formToken: $formToken, question: $question) {{
                    {_FORM_QUESTION_FIELDS}
                }}
            }}
        """
        variables = self._form_variables(
            params,
            required=("title", "type"),
            question=self._form_question_input(params),
        )
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"question": data.get("create_form_question") or {}}

    def _update_form_question(self, params: dict, credentials: dict) -> dict:
        variables = self._form_variables(
            params,
            required=("question_id", "type"),
            questionId=str(params.get("question_id") or ""),
            question=self._form_question_input(params),
        )
        mutation = f"""
            mutation (
                $formToken: String!
                $questionId: String!
                $question: UpdateQuestionInput!
            ) {{
                update_form_question(
                    formToken: $formToken, questionId: $questionId, question: $question
                ) {{ {_FORM_QUESTION_FIELDS} }}
            }}
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"question": data.get("update_form_question") or {}}

    def _delete_form_question(self, params: dict, credentials: dict) -> dict:
        variables = self._form_variables(
            params,
            required=("question_id",),
            questionId=str(params.get("question_id") or ""),
        )
        mutation = """
            mutation ($formToken: String!, $questionId: String!) {
                delete_question(formToken: $formToken, questionId: $questionId)
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"success": bool(data.get("delete_question"))}

    def _create_form_tag(self, params: dict, credentials: dict) -> dict:
        variables = self._form_variables(
            params, required=("name",), tag={"name": str(params.get("name") or "")}
        )
        mutation = """
            mutation ($formToken: String!, $tag: CreateFormTagInput!) {
                create_form_tag(formToken: $formToken, tag: $tag) { id name columnId }
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"tag": data.get("create_form_tag") or {}}

    def _delete_form_tag(self, params: dict, credentials: dict) -> dict:
        variables = self._form_variables(
            params,
            required=("tag_id",),
            tagId=str(params.get("tag_id") or ""),
            options={"deleteAssociatedColumn": bool(params.get("delete_column"))},
        )
        mutation = """
            mutation ($formToken: String!, $tagId: String!, $options: DeleteFormTagInput) {
                delete_form_tag(formToken: $formToken, tagId: $tagId, options: $options)
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"success": bool(data.get("delete_form_tag"))}

    # ── Managed columns ──────────────────────────────────────────

    def _list_managed_columns(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($id: [String!], $state: [ManagedColumnState!]) {{
                managed_column(id: $id, state: $state) {{ {_MANAGED_COLUMN_FIELDS} }}
            }}
        """
        variables: dict = {}
        if params.get("ids"):
            variables["id"] = _ids(params["ids"])
        if params.get("states"):
            variables["state"] = list(params["states"])
        data = self._graphql(query, credentials, variables=variables)
        return {"managed_columns": data.get("managed_column") or []}

    def _managed_column_args(self, params: dict, variables: dict) -> None:
        for key in ("title", "description"):
            if params.get(key) is not None:
                variables[key] = params[key]
        if params.get("labels"):
            variables["settings"] = {"labels": list(params["labels"])}

    def _create_managed_column(self, params, credentials, kind: str) -> dict:
        _require(params, "title", "labels")
        operation = f"create_{kind}_managed_column"
        input_type = f"Create{kind.capitalize()}ColumnSettingsInput"
        mutation = f"""
            mutation ($title: String!, $description: String, $settings: {input_type}) {{
                {operation}(title: $title, description: $description, settings: $settings) {{
                    {_MANAGED_COLUMN_FIELDS}
                }}
            }}
        """
        variables: dict = {}
        self._managed_column_args(params, variables)
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"managed_column": data.get(operation) or {}}

    def _create_status_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._create_managed_column(params, credentials, "status")

    def _create_dropdown_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._create_managed_column(params, credentials, "dropdown")

    def _update_managed_column(self, params, credentials, kind: str) -> dict:
        _require(params, "managed_column_id")
        if params.get("revision") is None:
            raise ExecutionError(BAD_REQUEST, "revision is required")
        operation = f"update_{kind}_managed_column"
        input_type = f"Update{kind.capitalize()}ColumnSettingsInput"
        mutation = f"""
            mutation (
                $id: String!
                $revision: Int!
                $title: String
                $description: String
                $settings: {input_type}
            ) {{
                {operation}(
                    id: $id
                    revision: $revision
                    title: $title
                    description: $description
                    settings: $settings
                ) {{ {_MANAGED_COLUMN_FIELDS} }}
            }}
        """
        variables: dict = {
            "id": str(params["managed_column_id"]),
            "revision": int(params["revision"]),
        }
        self._managed_column_args(params, variables)
        data = self._graphql(mutation, credentials, variables=variables)
        return {"managed_column": data.get(operation) or {}}

    def _update_status_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._update_managed_column(params, credentials, "status")

    def _update_dropdown_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._update_managed_column(params, credentials, "dropdown")

    def _managed_column_state(self, params, credentials, operation: str) -> dict:
        _require(params, "managed_column_id")
        mutation = f"""
            mutation ($id: String!) {{
                {operation}(id: $id) {{ {_MANAGED_COLUMN_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["managed_column_id"])}
        )
        return {"managed_column": data.get(operation) or {}}

    def _activate_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._managed_column_state(
            params, credentials, "activate_managed_column"
        )

    def _deactivate_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._managed_column_state(
            params, credentials, "deactivate_managed_column"
        )

    def _delete_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._managed_column_state(params, credentials, "delete_managed_column")

    def _attach_managed_column(self, params, credentials, kind: str) -> dict:
        _require(params, "board_id", "managed_column_id")
        operation = f"attach_{kind}_managed_column"
        settings_arg = settings_var = ""
        variables: dict = {
            "board_id": str(params["board_id"]),
            "managed_column_id": str(params["managed_column_id"]),
        }
        for key in ("title", "description"):
            if params.get(key) is not None:
                variables[key] = params[key]
        if kind == "dropdown":
            settings_var = ", $settings: DropdownSettingsOverridesInput"
            settings_arg = ", settings: $settings"
            overrides = {
                key: params[key]
                for key in ("label_limit_count", "limit_select")
                if params.get(key) is not None
            }
            if overrides:
                variables["settings"] = overrides
        mutation = f"""
            mutation (
                $board_id: ID!
                $managed_column_id: ID!
                $title: String
                $description: String{settings_var}
            ) {{
                {operation}(
                    board_id: $board_id
                    managed_column_id: $managed_column_id
                    title: $title
                    description: $description{settings_arg}
                ) {{ id title type }}
            }}
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"column": data.get(operation) or {}}

    def _attach_status_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._attach_managed_column(params, credentials, "status")

    def _attach_dropdown_managed_column(self, params: dict, credentials: dict) -> dict:
        return self._attach_managed_column(params, credentials, "dropdown")

    # ── Objects ──────────────────────────────────────────────────

    def _list_object_types(self, params: dict, credentials: dict) -> dict:
        query = """
            query {
                object_types_unique_keys {
                    object_type_unique_key app_name app_feature_name description
                }
            }
        """
        data = self._graphql(query, credentials)
        return {"object_types": data.get("object_types_unique_keys") or []}

    def _list_objects(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query (
                $ids: [ID!]
                $limit: Int
                $object_type_unique_keys: [String!]
                $order_by: OrderBy
                $privacy_kind: PrivacyKind
                $state: ObjectState
                $workspace_ids: [ID!]
            ) {{
                objects(
                    ids: $ids
                    limit: $limit
                    object_type_unique_keys: $object_type_unique_keys
                    order_by: $order_by
                    privacy_kind: $privacy_kind
                    state: $state
                    workspace_ids: $workspace_ids
                ) {{ {_OBJECT_FIELDS} }}
            }}
        """
        variables: dict = {"limit": int(params.get("limit", 25))}
        for key in ("ids", "workspace_ids", "object_type_unique_keys"):
            if params.get(key):
                variables[key] = _ids(params[key])
        for key in ("order_by", "privacy_kind", "state"):
            if params.get(key):
                variables[key] = params[key]
        data = self._graphql(query, credentials, variables=variables)
        return {"objects": data.get("objects") or []}

    def _create_object(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "object_type_unique_key", "privacy_kind")
        variables: dict = {
            "name": params["name"],
            "object_type_unique_key": str(params["object_type_unique_key"]),
            "privacy_kind": params["privacy_kind"],
        }
        for key in ("description", "folder_id", "workspace_id"):
            if params.get(key):
                variables[key] = str(params[key])
        for key, target in (
            ("owner_ids", "owner_ids"),
            ("owner_team_ids", "owner_team_ids"),
            ("subscriber_ids", "subscriber_ids"),
            ("subscriber_team_ids", "subscriber_teams_ids"),
        ):
            if params.get(key):
                variables[target] = _ids(params[key])
        if params.get("relations"):
            variables["relations"] = list(params["relations"])
        mutation = f"""
            mutation (
                $name: String!
                $object_type_unique_key: String!
                $privacy_kind: PrivacyKind!
                $description: String
                $folder_id: ID
                $workspace_id: ID
                $owner_ids: [ID!]
                $owner_team_ids: [ID!]
                $subscriber_ids: [ID!]
                $subscriber_teams_ids: [ID!]
                $relations: [ObjectRelationInput!]
            ) {{
                create_object(
                    name: $name
                    object_type_unique_key: $object_type_unique_key
                    privacy_kind: $privacy_kind
                    description: $description
                    folder_id: $folder_id
                    workspace_id: $workspace_id
                    owner_ids: $owner_ids
                    owner_team_ids: $owner_team_ids
                    subscriber_ids: $subscriber_ids
                    subscriber_teams_ids: $subscriber_teams_ids
                    relations: $relations
                ) {{ {_OBJECT_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"object": data.get("create_object") or {}}

    def _update_object(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id")
        update = {
            key: params[key]
            for key in ("name", "description", "privacy_kind")
            if params.get(key) is not None
        }
        if not update:
            raise ExecutionError(
                BAD_REQUEST, "name, description, or privacy_kind is required"
            )
        mutation = f"""
            mutation ($id: String!, $input: UpdateObjectInput!) {{
                update_object(id: $id, input: $input) {{ {_OBJECT_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"id": str(params["object_id"]), "input": update},
        )
        return {"object": data.get("update_object") or {}}

    def _add_subscribers_to_object(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "user_ids")
        variables: dict = {
            "id": str(params["object_id"]),
            "user_ids": _ids(params["user_ids"]),
        }
        if params.get("kind"):
            variables["kind"] = params["kind"]
        mutation = """
            mutation ($id: ID!, $user_ids: [ID!]!, $kind: SubscriberKind) {
                add_subscribers_to_object(id: $id, user_ids: $user_ids, kind: $kind) {
                    id owners { id name } subscribers { id name }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"object": data.get("add_subscribers_to_object") or {}}

    def _object_state_change(self, params, credentials, operation: str) -> dict:
        _require(params, "object_id")
        mutation = f"""
            mutation ($id: ID!) {{ {operation}(id: $id) {{ id name state }} }}
        """
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["object_id"])}
        )
        return {"object": data.get(operation) or {}}

    def _archive_object(self, params: dict, credentials: dict) -> dict:
        return self._object_state_change(params, credentials, "archive_object")

    def _delete_object(self, params: dict, credentials: dict) -> dict:
        return self._object_state_change(params, credentials, "delete_object")

    def _list_object_relations(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id")
        variables: dict = {"object_id": str(params["object_id"])}
        for key in ("kind", "direction"):
            if params.get(key):
                variables[key] = params[key]
        query = f"""
            query ($object_id: ID!, $kind: RelationKind, $direction: RelationDirection) {{
                object_relations(object_id: $object_id, kind: $kind, direction: $direction) {{
                    {_OBJECT_RELATION_FIELDS}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        return {"relations": data.get("object_relations") or []}

    def _create_object_relations(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id", "relations")
        mutation = f"""
            mutation ($source_object_id: ID!, $relations: [ObjectRelationInput!]!) {{
                create_object_relations(
                    source_object_id: $source_object_id, relations: $relations
                ) {{ {_OBJECT_RELATION_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "source_object_id": str(params["object_id"]),
                "relations": list(params["relations"]),
            },
        )
        return {"relations": data.get("create_object_relations") or []}

    def _delete_object_relations(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_id")
        variables: dict = {"source_object_id": str(params["object_id"])}
        if params.get("relation_id"):
            variables["relation_id"] = str(params["relation_id"])
        elif not params.get("delete_all"):
            raise ExecutionError(
                BAD_REQUEST, "relation_id is required unless delete_all is true"
            )
        mutation = """
            mutation ($source_object_id: ID!, $relation_id: ID) {
                delete_object_relation(
                    source_object_id: $source_object_id, relation_id: $relation_id
                )
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"deleted_count": data.get("delete_object_relation") or 0}

    # ── Object schemas ───────────────────────────────────────────

    def _schema_ref(self, params: dict) -> dict:
        if params.get("object_schema_id"):
            return {"object_schema_id": str(params["object_schema_id"])}
        if params.get("object_schema_name"):
            return {"object_schema_name": str(params["object_schema_name"])}
        raise ExecutionError(
            BAD_REQUEST, "object_schema_id or object_schema_name is required"
        )

    def _schema_mutation(
        self, operation, credentials, variables, extra_decl, extra_args, fields=None
    ) -> dict:
        mutation = f"""
            mutation ($object_schema_id: ID, $object_schema_name: String{extra_decl}) {{
                {operation}(
                    object_schema_id: $object_schema_id
                    object_schema_name: $object_schema_name{extra_args}
                ) {{ {fields or _OBJECT_SCHEMA_FIELDS} }}
            }}
        """
        return self._graphql(mutation, credentials, variables=variables)

    def _list_object_schemas(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query (
                $ids: [ID!]
                $names: [String!]
                $limit: Int
                $page: Int
                $exclude_created_by_monday: Boolean
            ) {{
                get_object_schemas(
                    ids: $ids
                    names: $names
                    limit: $limit
                    page: $page
                    exclude_created_by_monday: $exclude_created_by_monday
                ) {{ {_OBJECT_SCHEMA_FIELDS} }}
            }}
        """
        variables: dict = {"limit": int(params.get("limit", 25))}
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        if params.get("names"):
            variables["names"] = [str(n) for n in params["names"]]
        if params.get("exclude_created_by_monday") is not None:
            variables["exclude_created_by_monday"] = bool(
                params["exclude_created_by_monday"]
            )
        data = self._graphql(query, credentials, variables=variables)
        return {"object_schemas": data.get("get_object_schemas") or []}

    def _create_object_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        variables: dict = {"name": params["name"]}
        for key in ("description", "parent_id"):
            if params.get(key):
                variables[key] = str(params[key])
        mutation = f"""
            mutation ($name: String!, $description: String, $parent_id: ID) {{
                create_object_schema(
                    name: $name, description: $description, parent_id: $parent_id
                ) {{ {_OBJECT_SCHEMA_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"object_schema": data.get("create_object_schema") or {}}

    def _update_object_schema(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_schema_id")
        if params.get("revision") is None:
            raise ExecutionError(BAD_REQUEST, "revision is required")
        variables: dict = {
            "id": str(params["object_schema_id"]),
            "revision": int(params["revision"]),
        }
        for key in ("description", "parent_id"):
            if params.get(key):
                variables[key] = str(params[key])
        mutation = f"""
            mutation ($id: ID!, $revision: Int!, $description: String, $parent_id: ID) {{
                update_object_schema(
                    id: $id
                    revision: $revision
                    description: $description
                    parent_id: $parent_id
                ) {{ {_OBJECT_SCHEMA_FIELDS} }}
            }}
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"object_schema": data.get("update_object_schema") or {}}

    def _delete_object_schema(self, params: dict, credentials: dict) -> dict:
        ref = self._schema_ref(params)
        variables = {
            "id": ref.get("object_schema_id"),
            "name": ref.get("object_schema_name"),
        }
        mutation = """
            mutation ($id: ID, $name: String) {
                delete_object_schema(id: $id, name: $name) { id name }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={k: v for k, v in variables.items() if v is not None},
        )
        return {"object_schema": data.get("delete_object_schema") or {}}

    def _create_object_schema_columns(self, params: dict, credentials: dict) -> dict:
        variables = self._schema_ref(params)
        _require(params, "columns")
        variables["columns"] = list(params["columns"])
        data = self._schema_mutation(
            "create_object_schema_columns",
            credentials,
            variables,
            ", $columns: [CreateObjectSchemaColumnInput!]!",
            "\n                    columns: $columns",
        )
        return {"object_schema": data.get("create_object_schema_columns") or {}}

    def _update_object_schema_columns(self, params: dict, credentials: dict) -> dict:
        variables = self._schema_ref(params)
        _require(params, "columns")
        variables["columns"] = list(params["columns"])
        data = self._schema_mutation(
            "update_object_schema_columns",
            credentials,
            variables,
            ", $columns: [UpdateObjectSchemaColumnInput!]!",
            "\n                    columns: $columns",
        )
        return {"object_schema": data.get("update_object_schema_columns") or {}}

    def _delete_object_schema_columns(self, params: dict, credentials: dict) -> dict:
        variables = self._schema_ref(params)
        _require(params, "column_ids")
        variables["actions"] = [
            {
                "action": "DELETE_OBJECT_SCHEMA_COLUMNS",
                "delete_object_schema_columns": {
                    "column_ids": _ids(params["column_ids"])
                },
            }
        ]
        data = self._schema_mutation(
            "bulk_object_schema_column_actions",
            credentials,
            variables,
            ", $actions: [ObjectSchemaActionInput!]!",
            "\n                    actions: $actions",
            fields=f"action object_schema {{ {_OBJECT_SCHEMA_FIELDS} }}",
        )
        results = data.get("bulk_object_schema_column_actions") or []
        return {
            "object_schema": (results[-1] if results else {}).get("object_schema") or {}
        }

    def _set_object_schema_column_state(self, params: dict, credentials: dict) -> dict:
        variables = self._schema_ref(params)
        _require(params, "column_id", "action")
        variables["column_id"] = str(params["column_id"])
        variables["action"] = params["action"]
        data = self._schema_mutation(
            "set_object_schema_column_active_state",
            credentials,
            variables,
            ", $column_id: ID!, $action: ColumnActiveStateAction!",
            "\n                    column_id: $column_id\n                    action: $action",
        )
        return {
            "object_schema": data.get("set_object_schema_column_active_state") or {}
        }

    def _bulk_object_schema_column_actions(
        self, params: dict, credentials: dict
    ) -> dict:
        variables = self._schema_ref(params)
        _require(params, "actions")
        actions = []
        for step in params["actions"]:
            action = step.get("action")
            if action == "CREATE_OBJECT_SCHEMA_COLUMNS":
                body = {
                    "create_object_schema_columns": {
                        "columns": step.get("columns") or []
                    }
                }
            elif action == "UPDATE_OBJECT_SCHEMA_COLUMNS":
                body = {
                    "update_object_schema_columns": {
                        "columns": step.get("columns") or []
                    }
                }
            elif action == "DELETE_OBJECT_SCHEMA_COLUMNS":
                body = {
                    "delete_object_schema_columns": {
                        "column_ids": _ids(step.get("column_ids") or [])
                    }
                }
            else:
                raise ExecutionError(BAD_REQUEST, f"unsupported action: {action}")
            actions.append({"action": action, **body})
        variables["actions"] = actions
        data = self._schema_mutation(
            "bulk_object_schema_column_actions",
            credentials,
            variables,
            ", $actions: [ObjectSchemaActionInput!]!",
            "\n                    actions: $actions",
            fields=f"action object_schema {{ {_OBJECT_SCHEMA_FIELDS} }}",
        )
        return {"results": data.get("bulk_object_schema_column_actions") or []}

    def _connect_board_to_object_schema(self, params: dict, credentials: dict) -> dict:
        variables = self._schema_ref(params)
        _require(params, "board_id")
        variables["board_id"] = str(params["board_id"])
        data = self._schema_mutation(
            "connect_board_to_object_schema",
            credentials,
            variables,
            ", $board_id: ID!",
            "\n                    board_id: $board_id",
            fields="id object_schema_id",
        )
        return {"board": data.get("connect_board_to_object_schema") or {}}

    def _detach_boards_from_object_schema(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "board_ids")
        mutation = """
            mutation ($board_ids: [ID!]!) {
                detach_boards_from_object_schema(board_ids: $board_ids) {
                    board_id success error
                }
            }
        """
        data = self._graphql(
            mutation, credentials, variables={"board_ids": _ids(params["board_ids"])}
        )
        return {"results": data.get("detach_boards_from_object_schema") or []}

    # ── Articles (knowledge base) ────────────────────────────────

    def _list_articles(self, params: dict, credentials: dict) -> dict:
        _require(params, "object_ids")
        variables: dict = {
            "object_ids": _ids(params["object_ids"]),
            "limit": int(params.get("limit", 25)),
        }
        if params.get("workspace_ids"):
            variables["workspace_ids"] = _ids(params["workspace_ids"])
        if params.get("page"):
            variables["page"] = int(params["page"])
        query = f"""
            query ($object_ids: [ID!]!, $workspace_ids: [ID!], $limit: Int, $page: Int) {{
                articles(
                    object_ids: $object_ids
                    workspace_ids: $workspace_ids
                    limit: $limit
                    page: $page
                ) {{
                    metadata {{ {_ARTICLE_METADATA_FIELDS} }}
                    blocks {{ {_ARTICLE_BLOCK_FIELDS} }}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        return {"articles": data.get("articles") or []}

    def _list_article_blocks(self, params: dict, credentials: dict) -> dict:
        _require(params, "article_id")
        variables: dict = {
            "object_id": str(params["article_id"]),
            "limit": int(params.get("limit", 25)),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        query = f"""
            query ($object_id: ID!, $limit: Int, $page: Int) {{
                article_blocks(object_id: $object_id, limit: $limit, page: $page) {{
                    {_ARTICLE_BLOCK_FIELDS}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        return {"blocks": data.get("article_blocks") or []}

    def _search_knowledge_base(self, params: dict, credentials: dict) -> dict:
        _require(params, "query")
        variables: dict = {"query": str(params["query"])}
        if params.get("limit"):
            variables["limit"] = int(params["limit"])
        query = """
            query ($query: String!, $limit: Int) {
                knowledge_base_search(query: $query, limit: $limit) {
                    answer
                    raw_snippets { id title text parent_id distance url }
                }
            }
        """
        data = self._graphql(query, credentials, variables=variables)
        return {"result": data.get("knowledge_base_search") or {}}

    def _create_article(self, params: dict, credentials: dict) -> dict:
        _require(params, "workspace_id")
        variables: dict = {"workspace_id": str(params["workspace_id"])}
        if params.get("name"):
            variables["name"] = params["name"]
        if params.get("folder_id"):
            variables["folder_id"] = str(params["folder_id"])
        mutation = f"""
            mutation ($name: String, $workspace_id: ID!, $folder_id: ID) {{
                create_article(
                    name: $name, workspace_id: $workspace_id, folder_id: $folder_id
                ) {{ {_ARTICLE_METADATA_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"article": data.get("create_article") or {}}

    def _publish_article(self, params: dict, credentials: dict) -> dict:
        _require(params, "article_id", "privacy_kind")
        variables: dict = {
            "object_id": str(params["article_id"]),
            "privacy_kind": params["privacy_kind"],
        }
        if params.get("folder_id"):
            variables["folder_id"] = str(params["folder_id"])
        for key in (
            "add_subscriber_ids",
            "add_subscriber_team_ids",
            "remove_subscriber_ids",
            "remove_subscriber_team_ids",
        ):
            if params.get(key):
                variables[key] = _ids(params[key])
        mutation = f"""
            mutation (
                $object_id: ID!
                $privacy_kind: PrivacyKind!
                $folder_id: ID
                $add_subscriber_ids: [ID!]
                $add_subscriber_team_ids: [ID!]
                $remove_subscriber_ids: [ID!]
                $remove_subscriber_team_ids: [ID!]
            ) {{
                publish_article(
                    object_id: $object_id
                    privacy_kind: $privacy_kind
                    folder_id: $folder_id
                    add_subscriber_ids: $add_subscriber_ids
                    add_subscriber_team_ids: $add_subscriber_team_ids
                    remove_subscriber_ids: $remove_subscriber_ids
                    remove_subscriber_team_ids: $remove_subscriber_team_ids
                ) {{ {_ARTICLE_METADATA_FIELDS} }}
            }}
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"article": data.get("publish_article") or {}}

    def _delete_article(self, params: dict, credentials: dict) -> dict:
        _require(params, "article_id")
        mutation = f"""
            mutation ($object_id: ID!) {{
                delete_article(object_id: $object_id) {{ {_ARTICLE_METADATA_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation, credentials, variables={"object_id": str(params["article_id"])}
        )
        return {"article": data.get("delete_article") or {}}

    # ── Portfolio ────────────────────────────────────────────────

    def _create_portfolio(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "privacy")
        variables: dict = {
            "boardName": params["name"],
            "boardPrivacy": params["privacy"],
        }
        if params.get("workspace_id"):
            variables["destinationWorkspaceId"] = _int_id(
                params["workspace_id"], "workspace_id"
            )
        mutation = """
            mutation ($boardName: String!, $boardPrivacy: String!, $destinationWorkspaceId: Int) {
                create_portfolio(
                    boardName: $boardName
                    boardPrivacy: $boardPrivacy
                    destinationWorkspaceId: $destinationWorkspaceId
                ) { success message solution_live_version_id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("create_portfolio") or {}}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        _require(params, "name")
        project: dict = {
            "name": params["name"],
            "board_kind": params.get("board_kind") or "public",
        }
        for key in ("workspace_id", "folder_id", "template_id"):
            if params.get(key):
                project[key] = str(params[key])
        if params.get("resource_planner"):
            if project.get("template_id"):
                raise ExecutionError(
                    BAD_REQUEST, "resource_planner cannot be combined with template_id"
                )
            project["companions"] = ["resource_planner"]
        mutation = """
            mutation ($input: CreateProjectInput!) {
                create_project(input: $input) { success message error }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={"input": project},
            idempotency_key=params.get("idempotency_key"),
        )
        return {"result": data.get("create_project") or {}}

    def _convert_board_to_project(self, params: dict, credentials: dict) -> dict:
        _require(
            params,
            "board_id",
            "status_column_id",
            "owner_column_id",
            "timeline_column_id",
        )
        mutation = """
            mutation ($input: ConvertBoardToProjectInput!) {
                convert_board_to_project(input: $input) { success message projectId }
            }
        """
        variables = {
            "input": {
                "board_id": str(params["board_id"]),
                "column_mappings": {
                    "project_status": str(params["status_column_id"]),
                    "project_owner": str(params["owner_column_id"]),
                    "project_timeline": str(params["timeline_column_id"]),
                },
            }
        }
        data = self._graphql(mutation, credentials, variables=variables)
        return {"result": data.get("convert_board_to_project") or {}}

    def _connect_project_to_portfolio(self, params: dict, credentials: dict) -> dict:
        _require(params, "project_board_id", "portfolio_board_id")
        mutation = """
            mutation ($projectBoardId: ID!, $portfolioBoardId: ID!) {
                connect_project_to_portfolio(
                    projectBoardId: $projectBoardId, portfolioBoardId: $portfolioBoardId
                ) { success message portfolio_item_id }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "projectBoardId": str(params["project_board_id"]),
                "portfolioBoardId": str(params["portfolio_board_id"]),
            },
        )
        return {"result": data.get("connect_project_to_portfolio") or {}}

    # ── Resource directory ───────────────────────────────────────

    def _list_directory_resources(self, params: dict, credentials: dict) -> dict:
        variables: dict = {"limit": int(params.get("limit", 25))}
        if params.get("cursor"):
            variables["cursor"] = str(params["cursor"])
        if params.get("query_params"):
            variables["query_params"] = params["query_params"]
        query = """
            query ($limit: Int, $cursor: String, $query_params: ItemsQuery) {
                get_directory_resources(
                    limit: $limit, cursor: $cursor, query_params: $query_params
                ) {
                    id cursor
                    resources { id name email job_role location skills }
                }
            }
        """
        data = self._graphql(query, credentials, variables=variables)
        page = data.get("get_directory_resources") or {}
        if isinstance(page, list):
            page = page[0] if page else {}
        return {
            "resources": page.get("resources") or [],
            "cursor": page.get("cursor"),
        }

    def _update_directory_resource_attributes(
        self, params: dict, credentials: dict
    ) -> dict:
        _require(params, "attribute", "resource_ids", "values")
        mutation = """
            mutation (
                $attribute: DirectoryResourceAttribute!
                $resource_ids: [ID!]!
                $values: [String!]!
            ) {
                update_directory_resources_attributes(
                    attribute: $attribute, resource_ids: $resource_ids, values: $values
                ) { success }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "attribute": params["attribute"],
                "resource_ids": _ids(params["resource_ids"]),
                "values": [str(v) for v in params["values"]],
            },
        )
        result = data.get("update_directory_resources_attributes") or {}
        return {"success": bool(result.get("success"))}

    # ── Emails & Activities timeline ─────────────────────────────

    def _list_custom_activities(self, params: dict, credentials: dict) -> dict:
        query = """
            query { custom_activity { id name type color icon_id } }
        """
        data = self._graphql(query, credentials)
        return {"custom_activities": data.get("custom_activity") or []}

    def _create_custom_activity(self, params: dict, credentials: dict) -> dict:
        _require(params, "name", "color", "icon_id")
        mutation = """
            mutation (
                $name: String!
                $color: CustomActivityColor!
                $icon_id: CustomActivityIcon!
            ) {
                create_custom_activity(name: $name, color: $color, icon_id: $icon_id) {
                    id name type color icon_id
                }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "name": params["name"],
                "color": params["color"],
                "icon_id": params["icon_id"],
            },
            idempotency_key=params.get("idempotency_key"),
        )
        return {"custom_activity": data.get("create_custom_activity") or {}}

    def _delete_custom_activity(self, params: dict, credentials: dict) -> dict:
        _require(params, "custom_activity_id")
        mutation = """
            mutation ($id: String!) { delete_custom_activity(id: $id) { id name } }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["custom_activity_id"])}
        )
        return {"custom_activity": data.get("delete_custom_activity") or {}}

    def _get_item_timeline(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id")
        variables: dict = {
            "id": str(params["item_id"]),
            "limit": int(params.get("limit", 25)),
        }
        if params.get("cursor"):
            variables["cursor"] = str(params["cursor"])
        if params.get("skip_connected_items") is not None:
            variables["skipConnectedItems"] = bool(params["skip_connected_items"])
        query = f"""
            query ($id: ID!, $skipConnectedItems: Boolean, $limit: Int, $cursor: String) {{
                timeline(id: $id, skipConnectedItems: $skipConnectedItems) {{
                    timeline_items_page(limit: $limit, cursor: $cursor) {{
                        cursor
                        timeline_items {{ {_TIMELINE_ITEM_FIELDS} }}
                    }}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        page = (data.get("timeline") or {}).get("timeline_items_page") or {}
        return {
            "timeline_items": page.get("timeline_items") or [],
            "cursor": page.get("cursor"),
        }

    def _get_timeline_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "timeline_item_id")
        query = f"""
            query ($id: ID!) {{
                timeline_item(id: $id) {{
                    {_TIMELINE_ITEM_FIELDS} board {{ id name }} item {{ id name }}
                }}
            }}
        """
        data = self._graphql(
            query, credentials, variables={"id": str(params["timeline_item_id"])}
        )
        return {"timeline_item": data.get("timeline_item") or {}}

    def _create_timeline_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "item_id", "custom_activity_id", "title", "timestamp")
        variables: dict = {
            "item_id": str(params["item_id"]),
            "custom_activity_id": str(params["custom_activity_id"]),
            "title": params["title"],
            "timestamp": str(params["timestamp"]),
        }
        for key in ("summary", "content", "location", "phone", "url"):
            if params.get(key):
                variables[key] = params[key]
        if params.get("start_time") or params.get("end_time"):
            _require(params, "start_time", "end_time")
            variables["time_range"] = {
                "start_timestamp": str(params["start_time"]),
                "end_timestamp": str(params["end_time"]),
            }
        mutation = f"""
            mutation (
                $item_id: ID!
                $custom_activity_id: String!
                $title: String!
                $timestamp: ISO8601DateTime!
                $summary: String
                $content: String
                $location: String
                $phone: String
                $url: String
                $time_range: TimelineItemTimeRange
            ) {{
                create_timeline_item(
                    item_id: $item_id
                    custom_activity_id: $custom_activity_id
                    title: $title
                    timestamp: $timestamp
                    summary: $summary
                    content: $content
                    location: $location
                    phone: $phone
                    url: $url
                    time_range: $time_range
                ) {{ {_TIMELINE_ITEM_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"timeline_item": data.get("create_timeline_item") or {}}

    def _delete_timeline_item(self, params: dict, credentials: dict) -> dict:
        _require(params, "timeline_item_id")
        mutation = """
            mutation ($id: String!) { delete_timeline_item(id: $id) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["timeline_item_id"])}
        )
        return {
            "deleted_timeline_item_id": (data.get("delete_timeline_item") or {}).get(
                "id"
            )
        }

    # ── Availability (work schedules, time off, PTO) ─────────────

    def _schedule_page(self, params, credentials, operation, list_key, fields) -> dict:
        variables: dict = {}
        if params.get("ids"):
            variables["ids"] = _ids(params["ids"])
        else:
            variables["limit"] = int(params.get("limit", 25))
            if params.get("cursor"):
                variables["cursor"] = str(params["cursor"])
            elif params.get("name"):
                variables["name"] = str(params["name"])
        query = f"""
            query ($ids: [ID!], $limit: Int, $name: String, $cursor: String) {{
                {operation}(ids: $ids, limit: $limit, name: $name, cursor: $cursor) {{
                    {list_key} {{ {fields} }}
                    cursor
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        page = data.get(operation) or {}
        return {list_key: page.get(list_key) or [], "cursor": page.get("cursor")}

    def _list_work_schedules(self, params: dict, credentials: dict) -> dict:
        return self._schedule_page(
            params,
            credentials,
            "work_schedules",
            "work_schedules",
            _WORK_SCHEDULE_FIELDS,
        )

    def _list_time_off_schedules(self, params: dict, credentials: dict) -> dict:
        return self._schedule_page(
            params, credentials, "time_offs", "time_offs", _TIME_OFF_FIELDS
        )

    def _resource_targets(self, params: dict) -> dict:
        targets = {
            key: _ids(params[key])
            for key in ("user_ids", "team_ids")
            if params.get(key)
        }
        if not targets:
            raise ExecutionError(BAD_REQUEST, "user_ids or team_ids is required")
        return targets

    def _get_resource_availability(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query ($user_ids: [ID!], $team_ids: [ID!]) {{
                resources_availability(user_ids: $user_ids, team_ids: $team_ids) {{
                    users_assigned_schedules {{
                        user_id work_schedule_id company_time_off_id
                        personal_time_offs {{ id start end }}
                    }}
                    teams_assigned_schedules {{
                        team_id work_schedule_id company_time_off_id
                    }}
                    work_schedules {{ {_WORK_SCHEDULE_FIELDS} }}
                    company_time_offs {{ {_TIME_OFF_FIELDS} }}
                    default_work_schedule_id
                    default_company_time_off_id
                }}
            }}
        """
        data = self._graphql(
            query, credentials, variables=self._resource_targets(params)
        )
        return {"availability": data.get("resources_availability") or {}}

    def _get_availability_defaults(self, params: dict, credentials: dict) -> dict:
        query = f"""
            query {{
                account_availability_defaults {{
                    work_schedule {{ {_WORK_SCHEDULE_FIELDS} }}
                    time_off {{ {_TIME_OFF_FIELDS} }}
                }}
            }}
        """
        data = self._graphql(query, credentials)
        return {"defaults": data.get("account_availability_defaults") or {}}

    def _list_user_pto(self, params: dict, credentials: dict) -> dict:
        _require(params, "user_ids")
        query = """
            query ($user_ids: [ID!]!) {
                user_pto(user_ids: $user_ids) {
                    user_id time_off_id entries { id start end }
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"user_ids": _ids(params["user_ids"])}
        )
        return {"user_pto": data.get("user_pto") or []}

    def _availability_mutation(
        self,
        operation,
        credentials,
        declaration,
        arguments,
        fields,
        variables,
        key=None,
    ) -> dict:
        mutation = f"""
            mutation ({declaration}) {{
                {operation}({arguments}) {{ {fields} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=key,
        )
        result = data.get(operation)
        return result if result is not None else []

    def _create_work_schedules(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedules")
        inputs = [_pick(s, ("name", "days")) for s in params["schedules"]]
        results = self._availability_mutation(
            "create_work_schedule",
            credentials,
            "$inputs: [CreateWorkScheduleInput!]!",
            "inputs: $inputs",
            f"work_schedule {{ {_WORK_SCHEDULE_FIELDS} }} {_RESULT_FIELDS}",
            {"inputs": inputs},
            params.get("idempotency_key"),
        )
        return {"results": results}

    def _update_work_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "work_schedule_id")
        update = _pick(params, ("name", "days"))
        if not update:
            raise ExecutionError(BAD_REQUEST, "name or days is required")
        result = self._availability_mutation(
            "update_work_schedule",
            credentials,
            "$id: ID!, $input: UpdateWorkScheduleInput!",
            "id: $id, input: $input",
            f"work_schedule {{ {_WORK_SCHEDULE_FIELDS} }} {_RESULT_FIELDS}",
            {"id": str(params["work_schedule_id"]), "input": update},
        )
        return {"result": result or {}}

    def _delete_schedules(self, params, credentials, operation, param) -> dict:
        _require(params, param)
        results = self._availability_mutation(
            operation,
            credentials,
            "$ids: [ID!]!",
            "ids: $ids",
            f"id {_RESULT_FIELDS}",
            {"ids": _ids(params[param])},
        )
        return {"results": results}

    def _delete_work_schedules(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedules(
            params, credentials, "delete_work_schedule", "work_schedule_ids"
        )

    def _assign_schedule(self, params, credentials, operation, input_type, id_key):
        _require(params, id_key)
        assignment = self._resource_targets(params)
        assignment[id_key] = str(params[id_key])
        result = self._availability_mutation(
            operation,
            credentials,
            f"$input: {input_type}!",
            "input: $input",
            _ASSIGNMENT_FIELDS,
            {"input": assignment},
        )
        return {"result": result or {}}

    def _unassign_schedule(self, params, credentials, operation) -> dict:
        result = self._availability_mutation(
            operation,
            credentials,
            "$user_ids: [ID!], $team_ids: [ID!]",
            "user_ids: $user_ids, team_ids: $team_ids",
            _ASSIGNMENT_FIELDS,
            self._resource_targets(params),
        )
        return {"result": result or {}}

    def _assign_work_schedule(self, params: dict, credentials: dict) -> dict:
        return self._assign_schedule(
            params,
            credentials,
            "assign_work_schedule",
            "AssignWorkScheduleInput",
            "work_schedule_id",
        )

    def _unassign_work_schedule(self, params: dict, credentials: dict) -> dict:
        return self._unassign_schedule(params, credentials, "unassign_work_schedule")

    def _create_time_off_schedules(self, params: dict, credentials: dict) -> dict:
        _require(params, "schedules")
        inputs = [_pick(s, ("name", "entries")) for s in params["schedules"]]
        results = self._availability_mutation(
            "create_time_off",
            credentials,
            "$inputs: [CreateTimeOffInput!]!",
            "inputs: $inputs",
            f"time_off {{ {_TIME_OFF_FIELDS} }} {_RESULT_FIELDS}",
            {"inputs": inputs},
            params.get("idempotency_key"),
        )
        return {"results": results}

    def _update_time_off_schedule(self, params: dict, credentials: dict) -> dict:
        _require(params, "time_off_id", "name")
        result = self._availability_mutation(
            "update_time_off",
            credentials,
            "$id: ID!, $input: UpdateTimeOffInput!",
            "id: $id, input: $input",
            f"time_off {{ {_TIME_OFF_FIELDS} }} {_RESULT_FIELDS}",
            {"id": str(params["time_off_id"]), "input": {"name": params["name"]}},
        )
        return {"result": result or {}}

    def _delete_time_off_schedules(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedules(
            params, credentials, "delete_time_off", "time_off_ids"
        )

    def _assign_time_off_schedule(self, params: dict, credentials: dict) -> dict:
        return self._assign_schedule(
            params,
            credentials,
            "assign_time_off",
            "AssignTimeOffInput",
            "time_off_id",
        )

    def _unassign_time_off_schedule(self, params: dict, credentials: dict) -> dict:
        return self._unassign_schedule(params, credentials, "unassign_time_off")

    def _entry_mutation(
        self, params, credentials, operation, input_type, keys, id_keys
    ):
        _require(params, "entries")
        inputs = []
        for entry in params["entries"]:
            picked = _pick(entry, keys)
            for key in id_keys:
                if key in picked:
                    picked[key] = str(picked[key])
            inputs.append(picked)
        results = self._availability_mutation(
            operation,
            credentials,
            f"$inputs: [{input_type}!]!",
            "inputs: $inputs",
            f"time_off_entry {{ id name start end }} {_RESULT_FIELDS}",
            {"inputs": inputs},
            params.get("idempotency_key"),
        )
        return {"results": results}

    def _create_time_off_entries(self, params: dict, credentials: dict) -> dict:
        return self._entry_mutation(
            params,
            credentials,
            "create_time_off_entry",
            "CreateTimeOffEntryInput",
            ("time_off_id", "name", "start", "end"),
            ("time_off_id",),
        )

    def _update_time_off_entries(self, params: dict, credentials: dict) -> dict:
        return self._entry_mutation(
            params,
            credentials,
            "update_time_off_entry",
            "UpdateTimeOffEntryInput",
            ("id", "name", "start", "end"),
            ("id",),
        )

    def _delete_time_off_entries(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedules(
            params, credentials, "delete_time_off_entry", "entry_ids"
        )

    def _create_pto_entries(self, params: dict, credentials: dict) -> dict:
        return self._entry_mutation(
            params,
            credentials,
            "create_pto_entry",
            "CreatePtoEntryInput",
            ("user_id", "start", "end"),
            ("user_id",),
        )

    def _update_pto_entries(self, params: dict, credentials: dict) -> dict:
        return self._entry_mutation(
            params,
            credentials,
            "update_pto_entry",
            "UpdatePtoEntryInput",
            ("id", "start", "end"),
            ("id",),
        )

    def _delete_pto_entries(self, params: dict, credentials: dict) -> dict:
        return self._delete_schedules(
            params, credentials, "delete_pto_entry", "entry_ids"
        )

    # ── Bulk item jobs and item history ──────────────────────────

    def _bulk_item_job(self, params, credentials, operation: str) -> dict:
        _require(params, "board_id", "item_ids")
        mutation = f"""
            mutation ($board_id: ID!, $item_ids: [ID!]!) {{
                {operation}(board_id: $board_id, item_ids: $item_ids) {{ job_id }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "item_ids": _ids(params["item_ids"]),
            },
        )
        return {"job_id": (data.get(operation) or {}).get("job_id")}

    def _bulk_archive_items(self, params: dict, credentials: dict) -> dict:
        return self._bulk_item_job(params, credentials, "bulk_archive_items")

    def _bulk_delete_items(self, params: dict, credentials: dict) -> dict:
        return self._bulk_item_job(params, credentials, "bulk_delete_items")

    def _get_job_status(self, params: dict, credentials: dict) -> dict:
        _require(params, "job_id")
        query = """
            query ($job_id: ID!) {
                job_status(job_id: $job_id) {
                    id status created_at updated_at error
                    result { total succeeded failed details }
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"job_id": str(params["job_id"])}
        )
        return {"job": data.get("job_status") or {}}

    def _get_items_history(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "at_timestamps")
        history: dict = {
            "from": {"type": "TABLE", "id": str(params["board_id"])},
            "at_timestamps": [str(t) for t in params["at_timestamps"]],
            "limit": int(params.get("limit", 50)),
        }
        if params.get("column_ids"):
            history["select"] = [
                {"type": "COLUMN", "as": str(c), "column": {"column_id": str(c)}}
                for c in params["column_ids"]
            ]
        if params.get("item_ids"):
            history["query"] = {"ids": _ids(params["item_ids"])}
        if params.get("after"):
            history["after"] = str(params["after"])
        query = """
            query ($query: ItemsHistoryQueryInput!) {
                items_history(query: $query) {
                    results {
                        item_id name timestamp
                        entries {
                            alias
                            value {
                                ... on ItemsHistoryColumnResult { value }
                                ... on ItemsHistoryFunctionResult { value }
                            }
                        }
                    }
                    after earliest_available range_limit_reason
                }
            }
        """
        data = self._graphql(query, credentials, variables={"query": history})
        result = data.get("items_history") or {}
        return {
            "items": result.get("results") or [],
            "after": result.get("after"),
            "earliest_available": result.get("earliest_available"),
            "range_limit_reason": result.get("range_limit_reason"),
        }

    # ── Typed status and dropdown columns ────────────────────────

    def _typed_column_settings(self, params: dict, kind: str) -> Optional[dict]:
        settings: dict = {}
        if params.get("labels"):
            settings["labels"] = list(params["labels"])
        if kind == "dropdown":
            if params.get("limit_select") is not None:
                settings["limit_select"] = bool(params["limit_select"])
            if params.get("label_limit_count") is not None:
                settings["label_limit_count"] = int(params["label_limit_count"])
        if settings and "labels" not in settings:
            raise ExecutionError(
                BAD_REQUEST, "labels is required with limit_select or label_limit_count"
            )
        return settings or None

    def _create_typed_column(self, params, credentials, kind: str) -> dict:
        _require(params, "board_id", "title", "labels")
        operation = f"create_{kind}_column"
        variables: dict = {
            "board_id": str(params["board_id"]),
            "title": params["title"],
            "defaults": self._typed_column_settings(params, kind),
        }
        if params.get("column_id"):
            variables["id"] = str(params["column_id"])
        if params.get("description") is not None:
            variables["description"] = params["description"]
        if params.get("after_column_id"):
            variables["after_column_id"] = str(params["after_column_id"])
        settings_type = f"Create{kind.capitalize()}ColumnSettingsInput"
        mutation = f"""
            mutation (
                $board_id: ID!
                $id: String
                $title: String!
                $description: String
                $after_column_id: ID
                $defaults: {settings_type}
            ) {{
                {operation}(
                    board_id: $board_id
                    id: $id
                    title: $title
                    description: $description
                    after_column_id: $after_column_id
                    defaults: $defaults
                ) {{ {_TYPED_COLUMN_FIELDS} }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables=variables,
            idempotency_key=params.get("idempotency_key"),
        )
        return {"column": data.get(operation) or {}}

    def _update_typed_column(self, params, credentials, kind: str) -> dict:
        _require(params, "board_id", "column_id", "revision")
        operation = f"update_{kind}_column"
        variables: dict = {
            "board_id": str(params["board_id"]),
            "id": str(params["column_id"]),
            "revision": str(params["revision"]),
        }
        for key in ("title", "description"):
            if params.get(key) is not None:
                variables[key] = params[key]
        if params.get("width") is not None:
            variables["width"] = int(params["width"])
        settings = self._typed_column_settings(params, kind)
        if settings:
            variables["settings"] = settings
        if len(variables) == 3:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        settings_type = f"Update{kind.capitalize()}ColumnSettingsInput"
        mutation = f"""
            mutation (
                $board_id: ID!
                $id: String!
                $revision: String!
                $title: String
                $description: String
                $width: Int
                $settings: {settings_type}
            ) {{
                {operation}(
                    board_id: $board_id
                    id: $id
                    revision: $revision
                    title: $title
                    description: $description
                    width: $width
                    settings: $settings
                ) {{ {_TYPED_COLUMN_FIELDS} }}
            }}
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"column": data.get(operation) or {}}

    def _create_status_column(self, params: dict, credentials: dict) -> dict:
        return self._create_typed_column(params, credentials, "status")

    def _update_status_column(self, params: dict, credentials: dict) -> dict:
        return self._update_typed_column(params, credentials, "status")

    def _create_dropdown_column(self, params: dict, credentials: dict) -> dict:
        return self._create_typed_column(params, credentials, "dropdown")

    def _update_dropdown_column(self, params: dict, credentials: dict) -> dict:
        return self._update_typed_column(params, credentials, "dropdown")

    def _update_notification_setting(self, params: dict, credentials: dict) -> dict:
        _require(params, "setting_kind", "channel")
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        variables: dict = {
            "scope_type": params.get("scope_type", "User"),
            "setting_kind": str(params["setting_kind"]),
            "channel": params["channel"],
            "enabled": bool(params["enabled"]),
        }
        if params.get("user_id"):
            variables["scope_id"] = _int_id(params["user_id"], "user_id")
        mutation = """
            mutation (
                $scope_type: ScopeType!
                $scope_id: Int
                $setting_kind: String!
                $channel: ChannelType!
                $enabled: Boolean!
            ) {
                update_notification_setting(
                    scope_type: $scope_type
                    scope_id: $scope_id
                    setting_kind: $setting_kind
                    channel: $channel
                    enabled: $enabled
                ) {
                    kind description is_for_admins_only is_for_non_guests_only
                    channels { name enabled editable_status }
                }
            }
        """
        data = self._graphql(mutation, credentials, variables=variables)
        return {"settings": data.get("update_notification_setting") or []}

    # ── Bulk doc block delete, article blocks, object publishing ─

    def _delete_doc_blocks(self, params: dict, credentials: dict) -> dict:
        _require(params, "block_ids")
        mutation = """
            mutation ($block_ids: [ID!]!) { delete_doc_blocks(block_ids: $block_ids) { id } }
        """
        data = self._graphql(
            mutation, credentials, variables={"block_ids": _ids(params["block_ids"])}
        )
        return {
            "deleted_block_ids": [
                b.get("id") for b in data.get("delete_doc_blocks") or []
            ]
        }

    def _update_article_block(self, params: dict, credentials: dict) -> dict:
        _require(params, "block_id", "content")
        mutation = f"""
            mutation ($block_id: String!, $content: JSON!) {{
                update_article_block(block_id: $block_id, content: $content) {{
                    {_ARTICLE_BLOCK_FIELDS}
                }}
            }}
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "block_id": str(params["block_id"]),
                "content": json.dumps(params["content"]),
            },
        )
        return {"block": data.get("update_article_block") or {}}

    def _object_publish_change(self, params, credentials, operation: str) -> dict:
        _require(params, "object_id")
        mutation = f"mutation ($id: ID!) {{ {operation}(id: $id) {{ success }} }}"
        data = self._graphql(
            mutation, credentials, variables={"id": str(params["object_id"])}
        )
        return {"success": bool((data.get(operation) or {}).get("success"))}

    def _publish_object(self, params: dict, credentials: dict) -> dict:
        return self._object_publish_change(params, credentials, "publish_object")

    def _unpublish_object(self, params: dict, credentials: dict) -> dict:
        return self._object_publish_change(params, credentials, "unpublish_object")

    # ── Board automations ────────────────────────────────────────

    def _list_board_automations(self, params: dict, credentials: dict) -> dict:
        variables: dict = {"limit": int(params.get("limit", 25))}
        if params.get("board_id"):
            variables["board_ids"] = [str(params["board_id"])]
        if params.get("automation_ids"):
            variables["ids"] = _ids(params["automation_ids"])
        if params.get("cursor"):
            variables["cursor"] = str(params["cursor"])
        query = """
            query ($ids: [ID!], $board_ids: [ID!], $limit: Int, $cursor: String) {
                board_automations(
                    ids: $ids
                    board_ids: $board_ids
                    limit: $limit
                    cursor: $cursor
                ) {
                    cursor
                    items {
                        id user_id active title description created_at updated_at
                        importance notice_message template_reference_id
                    }
                }
            }
        """
        data = self._graphql(query, credentials, variables=variables)
        page = data.get("board_automations") or {}
        return {"automations": page.get("items") or [], "cursor": page.get("cursor")}

    def _delete_board_automation(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "automation_id")
        mutation = """
            mutation ($id: ID!, $board_id: ID!) {
                delete_board_automation(id: $id, board_id: $board_id) { is_success }
            }
        """
        data = self._graphql(
            mutation,
            credentials,
            variables={
                "id": str(params["automation_id"]),
                "board_id": str(params["board_id"]),
            },
        )
        return {
            "deleted": bool(
                (data.get("delete_board_automation") or {}).get("is_success")
            )
        }

    # ── Item dependencies and sprints ────────────────────────────

    def _list_board_dependencies(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id")
        variables: dict = {
            "board_id": str(params["board_id"]),
            "limit": int(params.get("limit", 25)),
        }
        if params.get("page"):
            variables["page"] = int(params["page"])
        if params.get("include_items_without_predecessors") is not None:
            variables["include_items_without_predecessors"] = bool(
                params["include_items_without_predecessors"]
            )
        query = f"""
            query (
                $board_id: ID!
                $limit: Int
                $page: Int
                $include_items_without_predecessors: Boolean
            ) {{
                board_dependencies(
                    board_id: $board_id
                    limit: $limit
                    page: $page
                    include_items_without_predecessors: $include_items_without_predecessors
                ) {{
                    total_count
                    items {{ {_DEPENDENCY_FIELDS} }}
                }}
            }}
        """
        data = self._graphql(query, credentials, variables=variables)
        result = data.get("board_dependencies") or {}
        return {
            "items": result.get("items") or [],
            "total_count": result.get("total_count"),
        }

    def _get_item_dependencies(self, params: dict, credentials: dict) -> dict:
        _require(params, "board_id", "item_id")
        query = f"""
            query ($board_id: ID!, $item_id: ID!) {{
                item_dependency(board_id: $board_id, item_id: $item_id) {{
                    {_DEPENDENCY_FIELDS}
                }}
            }}
        """
        data = self._graphql(
            query,
            credentials,
            variables={
                "board_id": str(params["board_id"]),
                "item_id": str(params["item_id"]),
            },
        )
        return {"dependency": data.get("item_dependency") or {}}

    def _list_sprints(self, params: dict, credentials: dict) -> dict:
        _require(params, "sprint_ids")
        query = """
            query ($ids: [ID!]!) {
                sprints(ids: $ids) {
                    id name state start_date end_date
                    timeline { from to }
                    items { id name }
                }
            }
        """
        data = self._graphql(
            query, credentials, variables={"ids": _ids(params["sprint_ids"])}
        )
        return {"sprints": data.get("sprints") or []}
