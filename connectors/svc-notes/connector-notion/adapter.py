"""Notion connector adapter — pure business logic, no gRPC/proto."""

import copy
from typing import Any, Optional
from urllib.parse import quote

import requests
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    probe_verify,
)

API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
LATEST_NOTION_VERSION = "2026-03-11"


class _NotionHTTPClient(HTTPClient):
    """HTTPClient that maps Notion's body-level error ``code`` on 4xx responses.

    Notion returns 400 with a JSON body like ``{"code": "object_not_found",
    "message": "..."}`` for several conditions that the default HTTPClient
    would lump into BAD_REQUEST. Promote known codes to the correct
    ExecutionError before falling back.
    """

    def _classify_response(
        self, resp: requests.Response, extra_ok: Optional[set] = None
    ):
        outcome = super()._classify_response(resp, extra_ok)
        if not isinstance(outcome, ExecutionError):
            return outcome
        if not (400 <= resp.status_code < 500) or resp.status_code in (401, 403, 404):
            return outcome
        try:
            data = resp.json()
        except ValueError:
            return outcome
        if not isinstance(data, dict):
            return outcome
        code = data.get("code")
        message = data.get("message") or outcome.message
        if code == "object_not_found":
            return ExecutionError(NOT_FOUND, message)
        if code in ("unauthorized", "restricted_resource"):
            return ExecutionError(INVALID_TOKEN, message)
        return ExecutionError(BAD_REQUEST, message)


def _segment(params: dict, name: str) -> str:
    value = params.get(name)
    if not value or not isinstance(value, str):
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    if value in (".", "..") or "/" in value or "?" in value or "#" in value:
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid Notion id")
    return quote(value, safe="")


def _pagination(params: dict) -> dict:
    return {k: params[k] for k in ("page_size", "start_cursor") if k in params}


def _pick(params: dict, keys: tuple) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _listing(data: dict, key: str, source: str = "results") -> dict:
    return {
        key: data.get(source, []),
        "next_cursor": data.get("next_cursor"),
        "has_more": data.get("has_more", False),
    }


def _page_template(params: dict) -> Optional[dict]:
    template_id = params.get("template_id")
    use_default = params.get("use_default_template")
    timezone = params.get("template_timezone")
    if template_id and use_default:
        raise ExecutionError(
            BAD_REQUEST, "template_id and use_default_template are mutually exclusive"
        )
    if template_id:
        template = {"type": "template_id", "template_id": template_id}
    elif use_default:
        template = {"type": "default"}
    elif timezone:
        raise ExecutionError(BAD_REQUEST, "template_timezone requires a template")
    else:
        return None
    if timezone:
        template["timezone"] = timezone
    return template


def _page_position(params: dict) -> Optional[dict]:
    position = params.get("position")
    after_block_id = params.get("after_block_id")
    if position and after_block_id:
        raise ExecutionError(
            BAD_REQUEST, "position and after_block_id are mutually exclusive"
        )
    if after_block_id:
        return {"type": "after_block", "after_block": {"id": after_block_id}}
    if position:
        if position not in ("page_start", "page_end"):
            raise ExecutionError(BAD_REQUEST, "position must be page_start or page_end")
        return {"type": position}
    return None


def _comment_display_name(params: dict) -> Optional[dict]:
    kind = params.get("display_name")
    custom = params.get("custom_display_name")
    if custom and kind not in (None, "custom"):
        raise ExecutionError(
            BAD_REQUEST, "custom_display_name needs display_name custom"
        )
    if custom:
        return {"type": "custom", "custom": {"name": custom}}
    if kind == "custom":
        raise ExecutionError(BAD_REQUEST, "custom_display_name is required")
    if kind in ("integration", "user"):
        return {"type": kind}
    if kind:
        raise ExecutionError(
            BAD_REQUEST, "display_name must be integration, user or custom"
        )
    return None


class NotionAdapter:
    def __init__(self, http: Optional[HTTPClient] = None):
        self.http = http or _NotionHTTPClient(base_url=API_BASE)
        # Credit-spending POSTs are not idempotent, so a 5xx or timeout after
        # Notion accepted the turn must reach the caller instead of resending.
        self.http_once = copy.copy(self.http)
        self.http_once.max_retries = 0

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "notion.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "notion.search": self._search,
            "notion.list_databases": self._list_databases,
            "notion.get_database": self._get_database,
            "notion.query_database": self._query_database,
            "notion.get_page": self._get_page,
            "notion.get_page_property": self._get_page_property,
            "notion.create_page": self._create_page,
            "notion.update_page_properties": self._update_page_properties,
            "notion.archive_page": self._archive_page,
            "notion.get_block_children": self._get_block_children,
            "notion.append_block_children": self._append_block_children,
            "notion.update_block": self._update_block,
            "notion.delete_block": self._delete_block,
            "notion.list_users": self._list_users,
            "notion.get_user": self._get_user,
            "notion.get_me": self._get_me,
            "notion.list_comments": self._list_comments,
            "notion.create_comment": self._create_comment,
            "notion.get_block": self._get_block,
            "notion.update_page": self._update_page,
            "notion.move_page": self._move_page,
            "notion.get_page_markdown": self._get_page_markdown,
            "notion.update_page_markdown": self._update_page_markdown,
            "notion.get_async_task": self._get_async_task,
            "notion.create_database": self._create_database,
            "notion.update_database": self._update_database,
            "notion.list_data_sources": self._list_data_sources,
            "notion.get_data_source": self._get_data_source,
            "notion.query_data_source": self._query_data_source,
            "notion.create_data_source": self._create_data_source,
            "notion.update_data_source": self._update_data_source,
            "notion.list_data_source_templates": self._list_data_source_templates,
            "notion.get_comment": self._get_comment,
            "notion.update_comment": self._update_comment,
            "notion.delete_comment": self._delete_comment,
            "notion.list_views": self._list_views,
            "notion.get_view": self._get_view,
            "notion.create_view": self._create_view,
            "notion.update_view": self._update_view,
            "notion.delete_view": self._delete_view,
            "notion.create_view_query": self._create_view_query,
            "notion.get_view_query_results": self._get_view_query_results,
            "notion.delete_view_query": self._delete_view_query,
            "notion.create_file_upload": self._create_file_upload,
            "notion.get_file_upload": self._get_file_upload,
            "notion.list_file_uploads": self._list_file_uploads,
            "notion.list_custom_emojis": self._list_custom_emojis,
            "notion.create_meeting_note": self._create_meeting_note,
            "notion.query_meeting_notes": self._query_meeting_notes,
            "notion.query_agents": self._query_agents,
            "notion.get_agent": self._get_agent,
            "notion.get_agent_insights": self._get_agent_insights,
            "notion.update_agent_status": self._update_agent_status,
            "notion.update_agent_credit_limit": self._update_agent_credit_limit,
            "notion.delete_agent": self._delete_agent,
            "notion.batch_manage_agents": self._batch_manage_agents,
            "notion.create_session": self._create_session,
            "notion.send_session_message": self._send_session_message,
            "notion.submit_session_actions": self._submit_session_actions,
            "notion.get_session": self._get_session,
            "notion.query_sessions": self._query_sessions,
            "notion.query_session_events": self._query_session_events,
            "notion.cancel_session": self._cancel_session,
            "notion.list_plugins": self._list_plugins,
            "notion.get_plugin": self._get_plugin,
            "notion.get_skill": self._get_skill,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _delete(
        self, path: str, credentials: dict, version: str = NOTION_VERSION
    ) -> Any:
        return self.http.delete(
            path, headers=self._headers(credentials, version)
        ).json()

    def _headers(self, credentials: dict, version: str = NOTION_VERSION) -> dict:
        return {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Notion-Version": version,
            "Content-Type": "application/json",
        }

    def _get_json(
        self,
        path: str,
        credentials: dict,
        query: Optional[dict] = None,
        version: str = NOTION_VERSION,
    ) -> Any:
        return self.http.get_json(
            path, headers=self._headers(credentials, version), params=query
        )

    def _post_json(
        self,
        path: str,
        credentials: dict,
        body: dict,
        version: str = NOTION_VERSION,
        query: Optional[dict] = None,
        retry: bool = True,
    ) -> Any:
        http = self.http if retry else self.http_once
        return http.post(
            path, headers=self._headers(credentials, version), json=body, params=query
        ).json()

    def _patch_json(
        self,
        path: str,
        credentials: dict,
        body: dict,
        version: str = NOTION_VERSION,
    ) -> Any:
        return self.http.patch(
            path, headers=self._headers(credentials, version), json=body
        ).json()

    # ── Capabilities ──────────────────────────────────────────────

    def _search(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if "query" in params:
            body["query"] = params["query"]
        filter_value = params.get("filter_value")
        if filter_value:
            body["filter"] = {"value": filter_value, "property": "object"}
        sort_direction = params.get("sort_direction")
        if sort_direction:
            body["sort"] = {
                "direction": sort_direction,
                "timestamp": "last_edited_time",
            }
        if "page_size" in params:
            body["page_size"] = params["page_size"]
        if "start_cursor" in params:
            body["start_cursor"] = params["start_cursor"]

        data = self._post_json("/search", credentials, body)
        return {
            "results": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _list_databases(self, params: dict, credentials: dict) -> dict:
        body: dict = {"filter": {"value": "database", "property": "object"}}
        if "query" in params:
            body["query"] = params["query"]
        if "page_size" in params:
            body["page_size"] = params["page_size"]
        if "start_cursor" in params:
            body["start_cursor"] = params["start_cursor"]

        data = self._post_json("/search", credentials, body)
        return {
            "databases": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _get_database(self, params: dict, credentials: dict) -> dict:
        database_id = params.get("database_id")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")
        data = self._get_json(f"/databases/{database_id}", credentials)
        return {"database": data}

    def _query_database(self, params: dict, credentials: dict) -> dict:
        database_id = params.get("database_id")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")
        body: dict = {}
        if "filter" in params:
            body["filter"] = params["filter"]
        if "sorts" in params:
            body["sorts"] = params["sorts"]
        if "page_size" in params:
            body["page_size"] = params["page_size"]
        if "start_cursor" in params:
            body["start_cursor"] = params["start_cursor"]

        data = self._post_json(f"/databases/{database_id}/query", credentials, body)
        return {
            "results": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _get_page(self, params: dict, credentials: dict) -> dict:
        page_id = _segment(params, "page_id")
        query = None
        if params.get("filter_properties"):
            query = {"filter_properties": list(params["filter_properties"])}
        data = self._get_json(f"/pages/{page_id}", credentials, query=query)
        return {"page": data}

    def _create_page(self, params: dict, credentials: dict) -> dict:
        parent = params.get("parent")
        properties = params.get("properties")
        if not parent or not isinstance(parent, dict):
            raise ExecutionError(
                BAD_REQUEST,
                "parent is required ({database_id}, {data_source_id} or {page_id})",
            )
        template = _page_template(params)
        if properties is None and params.get("markdown") is None and not template:
            raise ExecutionError(
                BAD_REQUEST, "properties is required without markdown or a template"
            )
        if properties is not None and not isinstance(properties, dict):
            raise ExecutionError(BAD_REQUEST, "properties must be an object")

        body: dict = {"parent": parent}
        if properties is not None:
            body["properties"] = properties
        if "children" in params:
            body["children"] = params["children"]
        if "icon" in params:
            body["icon"] = params["icon"]
        if "cover" in params:
            body["cover"] = params["cover"]
        if params.get("markdown") is not None:
            if "children" in params:
                raise ExecutionError(
                    BAD_REQUEST, "markdown and children are mutually exclusive"
                )
            body["markdown"] = params["markdown"]
            body.update(_pick(params, ("markdown_version", "allow_async")))
        elif params.get("allow_async"):
            raise ExecutionError(BAD_REQUEST, "allow_async requires markdown")
        if template:
            body["template"] = template
        position = _page_position(params)
        if position:
            body["position"] = position
        if params.get("silent"):
            body["notifications"] = {"mode": "silent"}

        data = self._post_json("/pages", credentials, body)
        return {"page": data}

    def _update_page_properties(self, params: dict, credentials: dict) -> dict:
        page_id = params.get("page_id")
        properties = params.get("properties")
        if not page_id:
            raise ExecutionError(BAD_REQUEST, "page_id is required")
        if not properties or not isinstance(properties, dict):
            raise ExecutionError(BAD_REQUEST, "properties is required")

        body = {"properties": properties}
        data = self._patch_json(f"/pages/{page_id}", credentials, body)
        return {"page": data}

    def _archive_page(self, params: dict, credentials: dict) -> dict:
        page_id = params.get("page_id")
        if not page_id:
            raise ExecutionError(BAD_REQUEST, "page_id is required")
        archived = params.get("archived", True)
        body = {"archived": bool(archived)}
        data = self._patch_json(f"/pages/{page_id}", credentials, body)
        return {"page": data}

    def _get_page_property(self, params: dict, credentials: dict) -> dict:
        page_id = params.get("page_id")
        property_id = params.get("property_id")
        if not page_id or not property_id:
            raise ExecutionError(BAD_REQUEST, "page_id and property_id are required")
        query: dict = {}
        if "page_size" in params:
            query["page_size"] = params["page_size"]
        if "start_cursor" in params:
            query["start_cursor"] = params["start_cursor"]
        data = self._get_json(
            f"/pages/{page_id}/properties/{property_id}",
            credentials,
            query=query or None,
        )
        return {"property_item": data}

    def _get_block_children(self, params: dict, credentials: dict) -> dict:
        block_id = params.get("block_id")
        if not block_id:
            raise ExecutionError(BAD_REQUEST, "block_id is required")
        query: dict = {}
        if "page_size" in params:
            query["page_size"] = params["page_size"]
        if "start_cursor" in params:
            query["start_cursor"] = params["start_cursor"]

        data = self._get_json(
            f"/blocks/{block_id}/children", credentials, query=query or None
        )
        return {
            "results": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _append_block_children(self, params: dict, credentials: dict) -> dict:
        block_id = params.get("block_id")
        children = params.get("children")
        if not block_id:
            raise ExecutionError(BAD_REQUEST, "block_id is required")
        if not children or not isinstance(children, list):
            raise ExecutionError(BAD_REQUEST, "children (list) is required")

        body: dict = {"children": children}
        if params.get("after") and params.get("position"):
            raise ExecutionError(
                BAD_REQUEST, "after and position are mutually exclusive"
            )
        if "after" in params:
            body["after"] = params["after"]
        if params.get("position"):
            if params["position"] not in ("start", "end"):
                raise ExecutionError(BAD_REQUEST, "position must be start or end")
            body["position"] = {"type": params["position"]}
        if params.get("silent"):
            body["notifications"] = {"mode": "silent"}

        data = self._patch_json(f"/blocks/{block_id}/children", credentials, body)
        return {
            "results": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _update_block(self, params: dict, credentials: dict) -> dict:
        block_id = params.get("block_id")
        type_fields = params.get("type_fields")
        if not block_id:
            raise ExecutionError(BAD_REQUEST, "block_id is required")
        if not type_fields or not isinstance(type_fields, dict):
            raise ExecutionError(BAD_REQUEST, "type_fields (object) is required")

        body: dict = dict(type_fields)
        if "archived" in params and params["archived"] is not None:
            body["archived"] = bool(params["archived"])
        data = self._patch_json(f"/blocks/{block_id}", credentials, body)
        return {"block": data}

    def _delete_block(self, params: dict, credentials: dict) -> dict:
        block_id = params.get("block_id")
        if not block_id:
            raise ExecutionError(BAD_REQUEST, "block_id is required")
        data = self._delete(f"/blocks/{block_id}", credentials)
        return {"block": data}

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        if "page_size" in params:
            query["page_size"] = params["page_size"]
        if "start_cursor" in params:
            query["start_cursor"] = params["start_cursor"]
        data = self._get_json("/users", credentials, query=query or None)
        return {
            "users": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = params.get("user_id")
        if not user_id:
            raise ExecutionError(BAD_REQUEST, "user_id is required")
        data = self._get_json(f"/users/{user_id}", credentials)
        return {"user": data}

    def _get_me(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/users/me", credentials)
        return {"user": data}

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        block_id = params.get("block_id")
        if not block_id:
            raise ExecutionError(BAD_REQUEST, "block_id is required")
        query: dict = {"block_id": block_id}
        if "page_size" in params:
            query["page_size"] = params["page_size"]
        if "start_cursor" in params:
            query["start_cursor"] = params["start_cursor"]
        data = self._get_json("/comments", credentials, query=query)
        return {
            "comments": data.get("results", []),
            "next_cursor": data.get("next_cursor"),
            "has_more": data.get("has_more", False),
        }

    def _create_comment(self, params: dict, credentials: dict) -> dict:
        rich_text = params.get("rich_text")
        markdown = params.get("markdown")
        if bool(rich_text) == bool(markdown):
            raise ExecutionError(
                BAD_REQUEST, "exactly one of rich_text or markdown is required"
            )
        if rich_text and not isinstance(rich_text, list):
            raise ExecutionError(BAD_REQUEST, "rich_text must be a list")
        parent = params.get("parent")
        discussion_id = params.get("discussion_id")
        if not parent and not discussion_id:
            raise ExecutionError(
                BAD_REQUEST, "either parent or discussion_id is required"
            )
        if parent and discussion_id:
            raise ExecutionError(
                BAD_REQUEST, "parent and discussion_id are mutually exclusive"
            )

        if rich_text:
            body: dict = {"rich_text": rich_text}
        else:
            body = {"markdown": markdown}
            body.update(_pick(params, ("markdown_version",)))
        if parent:
            body["parent"] = parent
        else:
            body["discussion_id"] = discussion_id
        file_ids = params.get("attachment_file_upload_ids")
        if file_ids:
            if len(file_ids) > 3:
                raise ExecutionError(BAD_REQUEST, "at most 3 attachments are allowed")
            body["attachments"] = [
                {"type": "file_upload", "file_upload_id": fid} for fid in file_ids
            ]
        display_name = _comment_display_name(params)
        if display_name:
            body["display_name"] = display_name
        data = self._post_json("/comments", credentials, body)
        return {"comment": data}

    def _get_block(self, params: dict, credentials: dict) -> dict:
        block_id = _segment(params, "block_id")
        return {"block": self._get_json(f"/blocks/{block_id}", credentials)}

    def _update_page(self, params: dict, credentials: dict) -> dict:
        page_id = _segment(params, "page_id")
        body = _pick(
            params, ("properties", "icon", "cover", "is_locked", "erase_content")
        )
        template_id = params.get("template_id")
        if template_id and params.get("use_default_template"):
            raise ExecutionError(
                BAD_REQUEST,
                "template_id and use_default_template are mutually exclusive",
            )
        if template_id:
            body["template"] = {"type": "template_id", "template_id": template_id}
        elif params.get("use_default_template"):
            body["template"] = {"type": "default"}
        if params.get("silent"):
            body["notifications"] = {"mode": "silent"}
        if not body:
            raise ExecutionError(BAD_REQUEST, "no page fields to update")
        return {"page": self._patch_json(f"/pages/{page_id}", credentials, body)}

    def _move_page(self, params: dict, credentials: dict) -> dict:
        page_id = _segment(params, "page_id")
        parent_page_id = params.get("parent_page_id")
        parent_data_source_id = params.get("parent_data_source_id")
        if bool(parent_page_id) == bool(parent_data_source_id):
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of parent_page_id or parent_data_source_id is required",
            )
        if parent_page_id:
            parent = {"type": "page_id", "page_id": parent_page_id}
        else:
            parent = {"type": "data_source_id", "data_source_id": parent_data_source_id}
        data = self._post_json(
            f"/pages/{page_id}/move", credentials, {"parent": parent}
        )
        return {"page": data}

    def _get_page_markdown(self, params: dict, credentials: dict) -> dict:
        page_id = _segment(params, "page_id")
        query = _pick(params, ("include_transcript", "markdown_version"))
        if "include_transcript" in query:
            query["include_transcript"] = (
                "true" if query["include_transcript"] else "false"
            )
        data = self._get_json(
            f"/pages/{page_id}/markdown", credentials, query=query or None
        )
        return {"page_markdown": data}

    def _update_page_markdown(self, params: dict, credentials: dict) -> dict:
        page_id = _segment(params, "page_id")
        operation = params.get("operation")
        if operation == "update_content":
            updates = params.get("content_updates")
            if not updates or not isinstance(updates, list):
                raise ExecutionError(BAD_REQUEST, "content_updates (list) is required")
            command = {"content_updates": updates}
        elif operation == "replace_content":
            if not isinstance(params.get("new_str"), str):
                raise ExecutionError(BAD_REQUEST, "new_str is required")
            command = {"new_str": params["new_str"]}
        elif operation == "insert_content":
            if not params.get("content"):
                raise ExecutionError(BAD_REQUEST, "content is required")
            if params.get("after") and params.get("position"):
                raise ExecutionError(
                    BAD_REQUEST, "after and position are mutually exclusive"
                )
            command = _pick(params, ("content", "after"))
            if params.get("position"):
                command["position"] = {"type": params["position"]}
        elif operation == "replace_content_range":
            if not params.get("content") or not params.get("content_range"):
                raise ExecutionError(
                    BAD_REQUEST, "content and content_range are required"
                )
            command = _pick(params, ("content", "content_range"))
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "operation must be update_content, replace_content, "
                "insert_content or replace_content_range",
            )
        if operation != "insert_content" and "allow_deleting_content" in params:
            command["allow_deleting_content"] = bool(params["allow_deleting_content"])
        body: dict = {"type": operation, operation: command}
        body.update(_pick(params, ("markdown_version", "allow_async")))
        data = self._patch_json(f"/pages/{page_id}/markdown", credentials, body)
        return {"result": data}

    def _get_async_task(self, params: dict, credentials: dict) -> dict:
        task_id = _segment(params, "task_id")
        return {"task": self._get_json(f"/async_tasks/{task_id}", credentials)}

    def _create_database(self, params: dict, credentials: dict) -> dict:
        parent_page_id = params.get("parent_page_id")
        properties = params.get("properties")
        if not parent_page_id:
            raise ExecutionError(BAD_REQUEST, "parent_page_id is required")
        if not properties or not isinstance(properties, dict):
            raise ExecutionError(BAD_REQUEST, "properties is required")
        body: dict = {
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "properties": properties,
        }
        body.update(
            _pick(params, ("title", "description", "is_inline", "icon", "cover"))
        )
        return {"database": self._post_json("/databases", credentials, body)}

    def _update_database(self, params: dict, credentials: dict) -> dict:
        database_id = _segment(params, "database_id")
        body = _pick(
            params,
            ("title", "description", "properties", "is_inline", "icon", "cover"),
        )
        if params.get("archived") is not None:
            body["archived"] = bool(params["archived"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no database fields to update")
        data = self._patch_json(f"/databases/{database_id}", credentials, body)
        return {"database": data}

    def _list_data_sources(self, params: dict, credentials: dict) -> dict:
        body: dict = {"filter": {"value": "data_source", "property": "object"}}
        body.update(_pick(params, ("query",)))
        body.update(_pagination(params))
        data = self._post_json(
            "/search", credentials, body, version=LATEST_NOTION_VERSION
        )
        return _listing(data, "data_sources")

    def _get_data_source(self, params: dict, credentials: dict) -> dict:
        data_source_id = _segment(params, "data_source_id")
        data = self._get_json(
            f"/data_sources/{data_source_id}",
            credentials,
            version=LATEST_NOTION_VERSION,
        )
        return {"data_source": data}

    def _query_data_source(self, params: dict, credentials: dict) -> dict:
        data_source_id = _segment(params, "data_source_id")
        body = _pick(params, ("filter", "sorts", "result_type", "is_archived"))
        body.update(_pagination(params))
        query = None
        if params.get("filter_properties"):
            query = {"filter_properties": list(params["filter_properties"])}
        data = self._post_json(
            f"/data_sources/{data_source_id}/query",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
            query=query,
        )
        return _listing(data, "results")

    def _create_data_source(self, params: dict, credentials: dict) -> dict:
        database_id = params.get("database_id")
        properties = params.get("properties")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")
        if not properties or not isinstance(properties, dict):
            raise ExecutionError(BAD_REQUEST, "properties is required")
        body: dict = {
            "parent": {"type": "database_id", "database_id": database_id},
            "properties": properties,
        }
        body.update(_pick(params, ("title", "icon")))
        data = self._post_json(
            "/data_sources", credentials, body, version=LATEST_NOTION_VERSION
        )
        return {"data_source": data}

    def _update_data_source(self, params: dict, credentials: dict) -> dict:
        data_source_id = _segment(params, "data_source_id")
        body = _pick(params, ("title", "icon", "properties"))
        if params.get("in_trash") is not None:
            body["in_trash"] = bool(params["in_trash"])
        if params.get("parent_database_id"):
            body["parent"] = {
                "type": "database_id",
                "database_id": params["parent_database_id"],
            }
        if not body:
            raise ExecutionError(BAD_REQUEST, "no data source fields to update")
        data = self._patch_json(
            f"/data_sources/{data_source_id}",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
        )
        return {"data_source": data}

    def _list_data_source_templates(self, params: dict, credentials: dict) -> dict:
        data_source_id = _segment(params, "data_source_id")
        query = _pick(params, ("name",))
        query.update(_pagination(params))
        data = self._get_json(
            f"/data_sources/{data_source_id}/templates",
            credentials,
            query=query or None,
            version=LATEST_NOTION_VERSION,
        )
        return _listing(data, "templates", source="templates")

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _segment(params, "comment_id")
        return {"comment": self._get_json(f"/comments/{comment_id}", credentials)}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _segment(params, "comment_id")
        rich_text = params.get("rich_text")
        markdown = params.get("markdown")
        if bool(rich_text) == bool(markdown):
            raise ExecutionError(
                BAD_REQUEST, "exactly one of rich_text or markdown is required"
            )
        if rich_text:
            if not isinstance(rich_text, list):
                raise ExecutionError(BAD_REQUEST, "rich_text must be a list")
            body: dict = {"rich_text": rich_text}
        else:
            body = {"markdown": markdown}
            body.update(_pick(params, ("markdown_version",)))
        data = self._patch_json(f"/comments/{comment_id}", credentials, body)
        return {"comment": data}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        comment_id = _segment(params, "comment_id")
        return {"comment": self._delete(f"/comments/{comment_id}", credentials)}

    def _list_views(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("database_id", "data_source_id"))
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "database_id or data_source_id is required"
            )
        query.update(_pagination(params))
        data = self._get_json(
            "/views", credentials, query=query, version=LATEST_NOTION_VERSION
        )
        return _listing(data, "views")

    def _get_view(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        data = self._get_json(
            f"/views/{view_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"view": data}

    def _create_view(self, params: dict, credentials: dict) -> dict:
        for key in ("data_source_id", "name", "type"):
            if not params.get(key):
                raise ExecutionError(BAD_REQUEST, f"{key} is required")
        targets = [
            k
            for k in ("database_id", "dashboard_view_id", "new_database_page_id")
            if params.get(k)
        ]
        if len(targets) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of database_id, dashboard_view_id or "
                "new_database_page_id is required",
            )
        body = _pick(
            params,
            (
                "data_source_id",
                "name",
                "type",
                "database_id",
                "filter",
                "sorts",
                "quick_filters",
                "configuration",
                "position",
                "placement",
            ),
        )
        if params.get("dashboard_view_id"):
            body["view_id"] = params["dashboard_view_id"]
        if params.get("new_database_page_id"):
            body["create_database"] = {
                "parent": {"type": "page_id", "page_id": params["new_database_page_id"]}
            }
        data = self._post_json(
            "/views", credentials, body, version=LATEST_NOTION_VERSION
        )
        return {"view": data}

    def _update_view(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        body = _pick(
            params, ("name", "filter", "sorts", "quick_filters", "configuration")
        )
        if params.get("clear_filter"):
            body["filter"] = None
        if params.get("clear_sorts"):
            body["sorts"] = None
        if params.get("clear_quick_filters"):
            body["quick_filters"] = None
        if not body:
            raise ExecutionError(BAD_REQUEST, "no view fields to update")
        data = self._patch_json(
            f"/views/{view_id}", credentials, body, version=LATEST_NOTION_VERSION
        )
        return {"view": data}

    def _delete_view(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        data = self._delete(
            f"/views/{view_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"view": data}

    def _create_view_query(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        body = _pick(params, ("page_size",))
        data = self._post_json(
            f"/views/{view_id}/queries",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
        )
        return {"view_query": data}

    def _get_view_query_results(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        query_id = _segment(params, "query_id")
        data = self._get_json(
            f"/views/{view_id}/queries/{query_id}",
            credentials,
            query=_pagination(params) or None,
            version=LATEST_NOTION_VERSION,
        )
        return _listing(data, "results")

    def _delete_view_query(self, params: dict, credentials: dict) -> dict:
        view_id = _segment(params, "view_id")
        query_id = _segment(params, "query_id")
        data = self._delete(
            f"/views/{view_id}/queries/{query_id}",
            credentials,
            version=LATEST_NOTION_VERSION,
        )
        return {"view_query": data}

    def _create_file_upload(self, params: dict, credentials: dict) -> dict:
        external_url = params.get("external_url")
        filename = params.get("filename")
        if not external_url or not filename:
            raise ExecutionError(BAD_REQUEST, "external_url and filename are required")
        if not external_url.startswith("https://"):
            raise ExecutionError(BAD_REQUEST, "external_url must be an https URL")
        body: dict = {
            "mode": "external_url",
            "external_url": external_url,
            "filename": filename,
        }
        body.update(_pick(params, ("content_type",)))
        return {"file_upload": self._post_json("/file_uploads", credentials, body)}

    def _get_file_upload(self, params: dict, credentials: dict) -> dict:
        file_upload_id = _segment(params, "file_upload_id")
        data = self._get_json(f"/file_uploads/{file_upload_id}", credentials)
        return {"file_upload": data}

    def _list_file_uploads(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("status",))
        query.update(_pagination(params))
        data = self._get_json("/file_uploads", credentials, query=query or None)
        return _listing(data, "file_uploads")

    def _list_custom_emojis(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name",))
        query.update(_pagination(params))
        data = self._get_json("/custom_emojis", credentials, query=query or None)
        return _listing(data, "custom_emojis")

    def _create_meeting_note(self, params: dict, credentials: dict) -> dict:
        source_type = params.get("source_type")
        if source_type == "file_upload":
            file_upload_id = params.get("file_upload_id")
            page_id = params.get("page_id")
            if not file_upload_id or not page_id:
                raise ExecutionError(
                    BAD_REQUEST, "file_upload_id and page_id are required"
                )
            body: dict = {
                "source": {"type": "file_upload", "file_upload_id": file_upload_id},
                "parent": {"type": "page_id", "page_id": page_id},
            }
        elif source_type == "block":
            if not params.get("block_id"):
                raise ExecutionError(BAD_REQUEST, "block_id is required")
            if params.get("page_id"):
                raise ExecutionError(
                    BAD_REQUEST, "page_id is not accepted for block sources"
                )
            body = {"source": {"type": "block", "block_id": params["block_id"]}}
        else:
            raise ExecutionError(
                BAD_REQUEST, "source_type must be file_upload or block"
            )
        body.update(_pick(params, ("title", "language")))
        if params.get("kickoff_summary") is not None:
            body["options"] = {"kickoff_summary": bool(params["kickoff_summary"])}
        data = self._post_json(
            "/blocks/meeting_notes",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
            retry=False,
        )
        return {"block": data}

    def _query_meeting_notes(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("filter", "sort", "limit"))
        data = self._post_json(
            "/blocks/meeting_notes/query",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
        )
        return _listing(data, "meeting_notes")

    def _query_agents(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("query", "filter", "sorts", "verbose", "include_deleted"))
        body.update(_pagination(params))
        data = self._post_json(
            "/agents/query", credentials, body, version=LATEST_NOTION_VERSION
        )
        return _listing(data, "agents")

    def _get_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = _segment(params, "agent_id")
        query = None
        if params.get("verbose") is not None:
            query = {"verbose": "true" if params["verbose"] else "false"}
        data = self._get_json(
            f"/agents/{agent_id}",
            credentials,
            query=query,
            version=LATEST_NOTION_VERSION,
        )
        return {"agent": data}

    def _get_agent_insights(self, params: dict, credentials: dict) -> dict:
        agent_id = _segment(params, "agent_id")
        query = _pick(params, ("start_time", "end_time"))
        if len(query) == 1:
            raise ExecutionError(
                BAD_REQUEST, "start_time and end_time must be given together"
            )
        data = self._get_json(
            f"/agents/{agent_id}/insights",
            credentials,
            query=query or None,
            version=LATEST_NOTION_VERSION,
        )
        return {"agent_insights": data}

    def _update_agent_status(self, params: dict, credentials: dict) -> dict:
        agent_id = _segment(params, "agent_id")
        status = params.get("status")
        if status not in ("active", "disabled"):
            raise ExecutionError(BAD_REQUEST, "status must be active or disabled")
        data = self._patch_json(
            f"/agents/{agent_id}/status",
            credentials,
            {"status": status},
            version=LATEST_NOTION_VERSION,
        )
        return {"agent_status": data}

    def _update_agent_credit_limit(self, params: dict, credentials: dict) -> dict:
        agent_id = _segment(params, "agent_id")
        body = {"credit_limit": _credit_limit(params)}
        data = self._patch_json(
            f"/agents/{agent_id}/credit_limit",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
        )
        return {"agent_credit_limit": data}

    def _delete_agent(self, params: dict, credentials: dict) -> dict:
        agent_id = _segment(params, "agent_id")
        data = self._delete(
            f"/agents/{agent_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"agent": data}

    def _batch_manage_agents(self, params: dict, credentials: dict) -> dict:
        operations = params.get("operations")
        if not operations or not isinstance(operations, list):
            raise ExecutionError(BAD_REQUEST, "operations (list) is required")
        if len(operations) > 100:
            raise ExecutionError(BAD_REQUEST, "at most 100 operations are allowed")
        body = {"operations": [_agent_operation(op) for op in operations]}
        data = self._post_json(
            "/agents/batch", credentials, body, version=LATEST_NOTION_VERSION
        )
        return {"task": data}

    def _create_session(self, params: dict, credentials: dict) -> dict:
        if not params.get("agent_id"):
            raise ExecutionError(BAD_REQUEST, "agent_id is required")
        body = {"agent_id": params["agent_id"]}
        body.update(_session_message(params))
        return {"session": self._post_session(body, credentials)}

    def _send_session_message(self, params: dict, credentials: dict) -> dict:
        if not params.get("session_id"):
            raise ExecutionError(BAD_REQUEST, "session_id is required")
        body = {"session_id": params["session_id"]}
        body.update(_session_message(params))
        return {"session": self._post_session(body, credentials)}

    def _submit_session_actions(self, params: dict, credentials: dict) -> dict:
        session_id = params.get("session_id")
        actions = params.get("actions")
        if not session_id:
            raise ExecutionError(BAD_REQUEST, "session_id is required")
        if not actions or not isinstance(actions, list):
            raise ExecutionError(BAD_REQUEST, "actions (list) is required")
        body: dict = {
            "session_id": session_id,
            "actions": [_session_action(a) for a in actions],
        }
        body.update(_pick(params, ("metadata",)))
        return {"session": self._post_session(body, credentials)}

    def _post_session(self, body: dict, credentials: dict) -> Any:
        return self._post_json(
            "/sessions", credentials, body, version=LATEST_NOTION_VERSION, retry=False
        )

    def _get_session(self, params: dict, credentials: dict) -> dict:
        session_id = _segment(params, "session_id")
        data = self._get_json(
            f"/sessions/{session_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"session": data}

    def _query_sessions(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("query", "filter", "sorts"))
        body.update(_pagination(params))
        data = self._post_json(
            "/sessions/query", credentials, body, version=LATEST_NOTION_VERSION
        )
        return _listing(data, "sessions")

    def _query_session_events(self, params: dict, credentials: dict) -> dict:
        session_id = _segment(params, "session_id")
        body = _pick(params, ("filter", "sorts"))
        body.update(_pagination(params))
        data = self._post_json(
            f"/sessions/{session_id}/events/query",
            credentials,
            body,
            version=LATEST_NOTION_VERSION,
        )
        return _listing(data, "events")

    def _cancel_session(self, params: dict, credentials: dict) -> dict:
        session_id = _segment(params, "session_id")
        data = self._post_json(
            f"/sessions/{session_id}/cancel",
            credentials,
            _pick(params, ("event_id",)),
            version=LATEST_NOTION_VERSION,
        )
        return {"session": data}

    def _list_plugins(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/ai/plugins",
            credentials,
            query=_pagination(params) or None,
            version=LATEST_NOTION_VERSION,
        )
        return _listing(data, "plugins")

    def _get_plugin(self, params: dict, credentials: dict) -> dict:
        plugin_id = _segment(params, "plugin_id")
        data = self._get_json(
            f"/ai/plugins/{plugin_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"plugin": data}

    def _get_skill(self, params: dict, credentials: dict) -> dict:
        skill_id = _segment(params, "skill_id")
        data = self._get_json(
            f"/ai/skills/{skill_id}", credentials, version=LATEST_NOTION_VERSION
        )
        return {"skill": data}


def _credit_limit(params: dict) -> Optional[int]:
    clear = bool(params.get("clear_credit_limit"))
    limit = params.get("credit_limit")
    if clear == (limit is not None):
        raise ExecutionError(
            BAD_REQUEST, "exactly one of credit_limit or clear_credit_limit is required"
        )
    if clear:
        return None
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ExecutionError(BAD_REQUEST, "credit_limit must be a non-negative integer")
    return limit


def _agent_operation(op: Any) -> dict:
    if not isinstance(op, dict) or not op.get("agent_id"):
        raise ExecutionError(BAD_REQUEST, "each operation needs an agent_id")
    action = op.get("action")
    out: dict = {"action": action, "agent_id": op["agent_id"]}
    if action == "update_status":
        if op.get("status") not in ("active", "disabled"):
            raise ExecutionError(
                BAD_REQUEST, "update_status operations need status active or disabled"
            )
        out["fields"] = {"status": op["status"]}
    elif action == "update_credit_limit":
        out["fields"] = {"credit_limit": _credit_limit(op)}
    elif action != "delete":
        raise ExecutionError(
            BAD_REQUEST,
            "action must be update_status, update_credit_limit or delete",
        )
    return out


def _session_message(params: dict) -> dict:
    message = params.get("message")
    if not message or not isinstance(message, str):
        raise ExecutionError(BAD_REQUEST, "message is required")
    body: dict = {"message": message}
    body.update(_pick(params, ("prompt_context", "metadata")))
    file_ids = params.get("attachment_file_upload_ids")
    if file_ids:
        body["attachments"] = [
            {"type": "file_upload", "file_upload": {"id": fid}} for fid in file_ids
        ]
    return body


def _session_action(action: Any) -> dict:
    if not isinstance(action, dict) or not action.get("action_id"):
        raise ExecutionError(BAD_REQUEST, "each action needs an action_id")
    if action.get("option_id") not in ("approve", "reject"):
        raise ExecutionError(BAD_REQUEST, "option_id must be approve or reject")
    return {"action_id": action["action_id"], "option_id": action["option_id"]}
