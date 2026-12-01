"""1Password Connect provider adapter — pure business logic.

Capability map (1Password Connect REST API):
    one_password.list_vaults       -> GET /v1/vaults
    one_password.get_vault         -> GET /v1/vaults/{id}
    one_password.list_items        -> GET /v1/vaults/{id}/items
    one_password.get_item          -> GET /v1/vaults/{id}/items/{itemId}
    one_password.create_item       -> POST /v1/vaults/{id}/items
    one_password.update_item       -> PUT /v1/vaults/{id}/items/{itemId}
    one_password.delete_item       -> DELETE /v1/vaults/{id}/items/{itemId}
    one_password.patch_item        -> PATCH /v1/vaults/{id}/items/{itemId}
    one_password.list_item_files   -> GET /v1/vaults/{id}/items/{itemId}/files
    one_password.get_item_file     -> GET /v1/vaults/{id}/items/{itemId}/files/{fileId}
    one_password.get_item_file_content
                                   -> GET /v1/vaults/{id}/items/{itemId}/files/{fileId}/content
    one_password.health            -> GET /heartbeat (Connect Server health)
    one_password.get_server_health -> GET /health
    one_password.get_metrics       -> GET /metrics (Prometheus text)
    one_password.list_activity     -> GET /v1/activity

Notes:
    - Self-hosted Connect Server proxies to 1Password. Auth is a Bearer
      "Connect Server token" (long-lived). Each token is scoped to a subset of
      vaults.
    - Item structure: { id, title, vault, category, sections, fields, tags, ... }.
      Fields have ``id``, ``label``, ``type`` (CONCEALED, STRING, EMAIL, URL,
      TOTP, ...), and ``value``.
    - The ``connect_url`` either comes from credentials (``connect_url``) or
      env var ``OP_CONNECT_HOST`` (e.g. ``http://op-connect.local:8080``).
"""

import base64
import os
from urllib.parse import quote
from typing import Any, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Token,
    probe_verify,
)


MAX_FILE_CONTENT_BYTES = 5 * 1024 * 1024


class OnePasswordAdapter:
    def __init__(self, connect_url: Optional[str] = None):
        self.connect_url_default = connect_url or os.environ.get("OP_CONNECT_HOST")
        # Factory picks the URL from credentials at request time so a single
        # adapter can serve multiple connect servers if the backend rotates them.
        self._http_factory = lambda base_url: HTTPClient(base_url=base_url)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "one_password.list_vaults": self._list_vaults,
            "one_password.get_vault": self._get_vault,
            "one_password.list_items": self._list_items,
            "one_password.get_item": self._get_item,
            "one_password.create_item": self._create_item,
            "one_password.update_item": self._update_item,
            "one_password.delete_item": self._delete_item,
            "one_password.patch_item": self._patch_item,
            "one_password.list_item_files": self._list_item_files,
            "one_password.get_item_file": self._get_item_file,
            "one_password.get_item_file_content": self._get_item_file_content,
            "one_password.health": self._health,
            "one_password.get_server_health": self._get_server_health,
            "one_password.get_metrics": self._get_metrics,
            "one_password.list_activity": self._list_activity,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "one_password.list_vaults", credentials)

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        token_value = credentials.get("access_token") or credentials.get(
            "connect_token"
        )
        if not token_value:
            raise ExecutionError(
                BAD_REQUEST, "missing Connect Server token in credentials"
            )
        connect_url = credentials.get("connect_url") or self.connect_url_default
        if not connect_url:
            raise ExecutionError(
                BAD_REQUEST,
                "Connect Server URL not configured (set credentials.connect_url or OP_CONNECT_HOST)",
            )
        connect_url = connect_url.rstrip("/")
        token = OAuth2Token(access_token=token_value)
        http = self._http_factory(connect_url)
        return http, token.auth_header()

    # -- Health ---------------------------------------------------------------

    def _health(self, params: dict, credentials: dict) -> dict:
        http, _ = self._http(credentials)
        # Connect /heartbeat is unauthenticated and answers text/plain ".".
        http.get("/heartbeat")
        return {"ok": True}

    def _get_server_health(self, params: dict, credentials: dict) -> dict:
        http, _ = self._http(credentials)
        resp = http.get_json("/health")
        return {
            "name": resp.get("name"),
            "version": resp.get("version"),
            "dependencies": [
                {
                    "service": d.get("service"),
                    "status": d.get("status"),
                    "message": d.get("message"),
                }
                for d in resp.get("dependencies") or []
            ],
        }

    def _get_metrics(self, params: dict, credentials: dict) -> dict:
        http, _ = self._http(credentials)
        return {"metrics": http.get("/metrics").text}

    # -- Activity -------------------------------------------------------------

    def _list_activity(self, params: dict, credentials: dict) -> dict:
        limit = _non_negative_int(params, "limit", 50)
        offset = _non_negative_int(params, "offset", 0)
        if limit < 1:
            raise ExecutionError(BAD_REQUEST, "limit must be at least 1")
        http, auth = self._http(credentials)
        resp = http.get(
            "/v1/activity",
            params={"limit": limit, "offset": offset},
            headers=auth,
        )
        requests = [_strip_api_request(r) for r in resp.json() or []]
        out = {
            "requests": requests,
            "offset": offset,
            "content_range": resp.headers.get("Content-Range"),
        }
        if len(requests) == limit:
            out["next_offset"] = offset + limit
        return out

    # -- Vaults ---------------------------------------------------------------

    def _list_vaults(self, params: dict, credentials: dict) -> dict:
        """List vaults the Connect token can see.

        1Password Connect's GET /v1/vaults has no native pagination; it
        returns the entire list. ``max_results`` provides a caller-side
        cap so unbounded fetches don't propagate downstream.
        """
        http, auth = self._http(credentials)
        query = {"filter": params["filter"]} if params.get("filter") else {}
        resp = http.get_json("/v1/vaults", params=query, headers=auth)
        vaults = [
            {
                "id": v.get("id"),
                "name": v.get("name"),
                "description": v.get("description"),
                "type": v.get("type"),
                "items": v.get("items"),
                "attribute_version": v.get("attributeVersion"),
                "created_at": v.get("createdAt"),
                "updated_at": v.get("updatedAt"),
            }
            for v in resp
        ]
        total_available = len(vaults)
        limit = _max_results(params)
        if limit and limit < total_available:
            return {
                "vaults": vaults[:limit],
                "total_available": total_available,
                "truncated": True,
            }
        return {"vaults": vaults, "truncated": False}

    def _get_vault(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        http, auth = self._http(credentials)
        v = http.get_json(f"/v1/vaults/{vault_id}", headers=auth)
        return {
            "vault": {
                "id": v.get("id"),
                "name": v.get("name"),
                "description": v.get("description"),
                "type": v.get("type"),
                "items": v.get("items"),
                "created_at": v.get("createdAt"),
                "updated_at": v.get("updatedAt"),
            }
        }

    # -- Items ----------------------------------------------------------------

    def _list_items(self, params: dict, credentials: dict) -> dict:
        """List items in a vault.

        1Password Connect's GET /v1/vaults/{id}/items has no native
        pagination. Use ``filter`` (SCIM-like) to narrow the upstream
        result, and ``max_results`` for a final client-side cap.
        """
        vault_id = _segment(params, "vault_id")
        http, auth = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("filter"):
            query["filter"] = params["filter"]  # SCIM-like: title eq "..."
        raw = http.get_json(f"/v1/vaults/{vault_id}/items", params=query, headers=auth)
        items = [_strip_item(i, full=False) for i in raw]
        total_available = len(items)
        limit = _max_results(params)
        if limit and limit < total_available:
            return {
                "items": items[:limit],
                "total_available": total_available,
                "truncated": True,
            }
        return {"items": items, "truncated": False}

    def _get_item(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        http, auth = self._http(credentials)
        item = http.get_json(f"/v1/vaults/{vault_id}/items/{item_id}", headers=auth)
        return {"item": _strip_item(item, full=True)}

    def _create_item(self, params: dict, credentials: dict) -> dict:
        vault_id = _required(params, "vault_id")
        title = _required(params, "title")
        category = _required(params, "category")  # LOGIN, PASSWORD, SECURE_NOTE, ...
        http, auth = self._http(credentials)

        body = {
            "title": title,
            "category": category,
            "vault": {"id": vault_id},
        }
        if params.get("tags"):
            body["tags"] = list(params["tags"])
        if params.get("urls"):
            body["urls"] = [
                {"href": u, "primary": i == 0} if isinstance(u, str) else u
                for i, u in enumerate(params["urls"])
            ]
        if params.get("fields"):
            body["fields"] = [_field_payload(f) for f in params["fields"]]

        resp = http.post(
            f"/v1/vaults/{_segment(params, 'vault_id')}/items",
            json=body,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"item": _strip_item(resp, full=True)}

    def _update_item(self, params: dict, credentials: dict) -> dict:
        """1Password Connect uses PUT for full replacement of an item."""
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        http, auth = self._http(credentials)

        # Fetch existing to merge with caller's overrides; full PUT semantics.
        existing = http.get_json(f"/v1/vaults/{vault_id}/items/{item_id}", headers=auth)
        merged = _merge_item(existing, params)

        resp = http.put(
            f"/v1/vaults/{vault_id}/items/{item_id}",
            json=merged,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"item": _strip_item(resp, full=True)}

    def _delete_item(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        http, auth = self._http(credentials)
        http.delete(f"/v1/vaults/{vault_id}/items/{item_id}", headers=auth)
        return {"deleted": True, "item_id": params["item_id"]}

    def _patch_item(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        operations = _patch_operations(params.get("operations"))
        http, auth = self._http(credentials)
        resp = http.patch(
            f"/v1/vaults/{vault_id}/items/{item_id}",
            json=operations,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"item": _strip_item(resp, full=True)}

    # -- Files ----------------------------------------------------------------

    def _list_item_files(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        http, auth = self._http(credentials)
        raw = http.get_json(
            f"/v1/vaults/{vault_id}/items/{item_id}/files",
            params=_inline_query(params),
            headers=auth,
        )
        return {"files": [_strip_file(f) for f in raw or []]}

    def _get_item_file(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        file_id = _segment(params, "file_id")
        http, auth = self._http(credentials)
        raw = http.get_json(
            f"/v1/vaults/{vault_id}/items/{item_id}/files/{file_id}",
            params=_inline_query(params),
            headers=auth,
        )
        return {"file": _strip_file(raw)}

    def _get_item_file_content(self, params: dict, credentials: dict) -> dict:
        vault_id = _segment(params, "vault_id")
        item_id = _segment(params, "item_id")
        file_id = _segment(params, "file_id")
        http, auth = self._http(credentials)
        resp = http.get(
            f"/v1/vaults/{vault_id}/items/{item_id}/files/{file_id}/content",
            headers=auth,
            stream=True,
        )
        declared = resp.headers.get("Content-Length") or ""
        if declared.isdigit() and int(declared) > MAX_FILE_CONTENT_BYTES:
            raise _file_too_large(int(declared))
        data = resp.content
        if len(data) > MAX_FILE_CONTENT_BYTES:
            raise _file_too_large(len(data))
        return {
            "file_id": params["file_id"],
            "size": len(data),
            "content_type": resp.headers.get("Content-Type"),
            "content": base64.b64encode(data).decode("ascii"),
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(params: dict, name: str) -> str:
    """A required id, percent-encoded so it stays one path segment."""
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(value, safe="")


def _patch_operations(raw: Any) -> list:
    if not isinstance(raw, list) or not raw:
        raise ExecutionError(BAD_REQUEST, "operations must be a non-empty array")
    out = []
    for op in raw:
        if not isinstance(op, dict):
            raise ExecutionError(BAD_REQUEST, "each operation must be an object")
        name = op.get("op")
        if name not in ("add", "remove", "replace"):
            raise ExecutionError(BAD_REQUEST, "op must be add, remove, or replace")
        path = op.get("path")
        if not isinstance(path, str) or not path.startswith("/"):
            raise ExecutionError(BAD_REQUEST, "path must be a JSON Pointer like /title")
        entry = {"op": name, "path": path}
        if name != "remove":
            if "value" not in op:
                raise ExecutionError(BAD_REQUEST, f"{name} operation needs a value")
            entry["value"] = op["value"]
        out.append(entry)
    return out


def _inline_query(params: dict) -> dict:
    if not params.get("inline_content"):
        return {}
    # The OpenAPI spec names this inline_files; the rendered API reference says
    # inline_content. Send both so either server build honours it.
    return {"inline_files": "true", "inline_content": "true"}


def _file_too_large(size: int) -> ExecutionError:
    return ExecutionError(
        BAD_REQUEST,
        f"file is {size} bytes; get_item_file_content returns at most "
        f"{MAX_FILE_CONTENT_BYTES} bytes",
    )


def _strip_file(f: dict) -> dict:
    out = {
        "id": f.get("id"),
        "name": f.get("name"),
        "size": f.get("size"),
        "section_id": (f.get("section") or {}).get("id"),
        "content_path": f.get("content_path"),
    }
    if "content" in f:
        out["content"] = f.get("content")
    return out


def _non_negative_int(params: dict, name: str, default: int) -> int:
    raw = params.get(name)
    if raw is None:
        return default
    try:
        n = int(raw)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None
    if n < 0:
        raise ExecutionError(BAD_REQUEST, f"{name} must not be negative")
    return n


def _strip_api_request(r: dict) -> dict:
    actor = r.get("actor") or {}
    resource = r.get("resource") or {}
    return {
        "request_id": r.get("requestId"),
        "timestamp": r.get("timestamp"),
        "action": r.get("action"),
        "result": r.get("result"),
        "actor": {
            "id": actor.get("id"),
            "account": actor.get("account"),
            "token_id": actor.get("jti"),
            "user_agent": actor.get("userAgent"),
            "request_ip": actor.get("requestIp") or actor.get("ip"),
        },
        "resource": {
            "type": resource.get("type"),
            "vault_id": (resource.get("vault") or {}).get("id"),
            "item_id": (resource.get("item") or {}).get("id"),
            "item_version": resource.get("itemVersion"),
        },
    }


def _max_results(params: dict) -> int:
    """Parse ``max_results`` as a positive int; returns 0 if not set/invalid."""
    raw = params.get("max_results")
    if raw is None:
        return 0
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return 0
    return n if n > 0 else 0


def _field_payload(f: dict) -> dict:
    if not isinstance(f, dict):
        raise ExecutionError(BAD_REQUEST, "field entries must be objects")
    out = {}
    for src, dst in (
        ("id", "id"),
        ("label", "label"),
        ("type", "type"),
        ("purpose", "purpose"),
        ("section_id", "section"),
        ("value", "value"),
        ("generate", "generate"),
    ):
        if src in f:
            if src == "section_id":
                out["section"] = {"id": f[src]}
            else:
                out[dst] = f[src]
    if "type" not in out:
        out["type"] = "STRING"
    return out


def _merge_item(existing: dict, params: dict) -> dict:
    """Merge user-supplied overrides on top of the existing item for PUT."""
    merged = dict(existing)
    if "title" in params:
        merged["title"] = params["title"]
    if "category" in params:
        merged["category"] = params["category"]
    if "tags" in params:
        merged["tags"] = list(params["tags"])
    if "urls" in params:
        merged["urls"] = [
            {"href": u, "primary": i == 0} if isinstance(u, str) else u
            for i, u in enumerate(params["urls"])
        ]
    if "fields" in params:
        # Replace the fields array entirely with the supplied one.
        merged["fields"] = [_field_payload(f) for f in params["fields"]]
    # Always include the version so 1Password can detect concurrent edits.
    if "version" in existing:
        merged["version"] = existing["version"]
    return merged


def _strip_item(item: dict, *, full: bool) -> dict:
    out = {
        "id": item.get("id"),
        "title": item.get("title"),
        "category": item.get("category"),
        "vault_id": (item.get("vault") or {}).get("id"),
        "tags": item.get("tags") or [],
        "favorite": item.get("favorite"),
        "version": item.get("version"),
        "created_at": item.get("createdAt"),
        "updated_at": item.get("updatedAt"),
        "last_edited_by": item.get("lastEditedBy"),
        "trashed": item.get("state") == "ARCHIVED",
    }
    if not full:
        return out

    out["urls"] = [
        {"href": u.get("href"), "primary": u.get("primary"), "label": u.get("label")}
        for u in item.get("urls") or []
    ]
    out["sections"] = [
        {"id": s.get("id"), "label": s.get("label")} for s in item.get("sections") or []
    ]
    out["fields"] = [
        {
            "id": f.get("id"),
            "label": f.get("label"),
            "type": f.get("type"),
            "purpose": f.get("purpose"),
            "value": f.get("value"),
            "section_id": (f.get("section") or {}).get("id"),
        }
        for f in item.get("fields") or []
    ]
    out["files"] = [
        {"id": f.get("id"), "name": f.get("name"), "size": f.get("size")}
        for f in item.get("files") or []
    ]
    return out
