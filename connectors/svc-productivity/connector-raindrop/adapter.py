"""Raindrop.io connector adapter — pure business logic, no gRPC/proto.

Raindrop.io REST API v1. Auth: OAuth 2.0 Bearer (``access_token``); the platform
supplies ``access_token`` (+ optional ``refresh_token`` / ``expires_in``) via the
credentials dict. The shared :class:`OAuth2Client` handles refresh against
``https://raindrop.io/oauth/access_token`` using ``RAINDROP_CLIENT_ID`` /
``RAINDROP_CLIENT_SECRET``.

Provider quirks worth knowing (see also SCHEMA.md / spec):
  - Every response is wrapped in ``{"result": bool, ...}``. ``result: false``
    must be surfaced as BAD_REQUEST with the ``errorMessage`` field.
  - Special collection IDs: ``0`` = all, ``-1`` = unsorted, ``-99`` = trash.
  - Rate limit: 120 req/min/token. HTTPClient honors ``Retry-After`` on 429.
  - Refresh tokens *do* rotate on each refresh; OAuth2Client persists via the
    ``on_refresh`` callback if the caller supplies one (platform handles
    persistence via shared SDK; the adapter just calls ``auth_header()``).
  - Pagination is ``page`` (0-indexed) + ``perpage`` (max 50).
  - No webhooks. Polling only.

Docs: https://developer.raindrop.io/
"""

import os
import re
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

API_BASE = "https://api.raindrop.io/rest/v1"
TOKEN_URL = "https://raindrop.io/oauth/access_token"

VIEW_ENUM = ("list", "simple", "grid", "masonry")
TYPE_ENUM = ("link", "article", "image", "video", "document", "audio")
SORT_ENUM = (
    "-created",
    "created",
    "-sort",
    "-last_update",
    "last_update",
    "domain",
    "-domain",
    "title",
    "-title",
    "score",
)
EXPORT_SORT_ENUM = (
    "-created",
    "created",
    "-sort",
    "title",
    "-title",
    "domain",
    "-domain",
)
COLLECTIONS_SORT_ENUM = ("title", "-title", "-count")
ROLE_ENUM = ("member", "viewer")
HIGHLIGHT_COLOR_ENUM = (
    "blue",
    "brown",
    "cyan",
    "gray",
    "green",
    "indigo",
    "orange",
    "pink",
    "purple",
    "red",
    "teal",
    "yellow",
)
TAGS_SORT_ENUM = ("-count", "_id")
EXPORT_FORMAT_ENUM = ("csv", "html")
BACKUP_FORMAT_ENUM = ("csv", "html")
SOCIAL_PROVIDER_ENUM = (
    "facebook",
    "google",
    "twitter",
    "vkontakte",
    "dropbox",
    "gdrive",
)
REDIRECT_STATUSES = (301, 302, 303, 307, 308)
_BACKUP_ID_RE = re.compile(r"^[A-Za-z0-9]{1,64}$")
_USER_SECRET_FIELDS = ["apiKey", "api_key", "token", "password"]


class RaindropAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("RAINDROP_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get(
            "RAINDROP_CLIENT_SECRET", ""
        )
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "raindrop.get_user": self._get_user,
            "raindrop.get_public_user": self._get_public_user,
            "raindrop.update_user": self._update_user,
            "raindrop.get_user_stats": self._get_user_stats,
            "raindrop.disconnect_social_account": self._disconnect_social_account,
            "raindrop.list_collections": self._list_collections,
            "raindrop.get_collection": self._get_collection,
            "raindrop.create_collection": self._create_collection,
            "raindrop.update_collection": self._update_collection,
            "raindrop.delete_collection": self._delete_collection,
            "raindrop.delete_collections_bulk": self._delete_collections_bulk,
            "raindrop.sort_collections": self._sort_collections,
            "raindrop.expand_collections": self._expand_collections,
            "raindrop.merge_collections": self._merge_collections,
            "raindrop.delete_empty_collections": self._delete_empty_collections,
            "raindrop.empty_trash": self._empty_trash,
            "raindrop.search_collection_covers": self._search_collection_covers,
            "raindrop.list_featured_covers": self._list_featured_covers,
            "raindrop.share_collection": self._share_collection,
            "raindrop.list_collaborators": self._list_collaborators,
            "raindrop.unshare_collection": self._unshare_collection,
            "raindrop.update_collaborator": self._update_collaborator,
            "raindrop.remove_collaborator": self._remove_collaborator,
            "raindrop.accept_collection_invite": self._accept_collection_invite,
            "raindrop.list_raindrops": self._list_raindrops,
            "raindrop.get_raindrop": self._get_raindrop,
            "raindrop.create_raindrop": self._create_raindrop,
            "raindrop.create_raindrops_bulk": self._create_raindrops_bulk,
            "raindrop.update_raindrop": self._update_raindrop,
            "raindrop.update_raindrops_bulk": self._update_raindrops_bulk,
            "raindrop.delete_raindrop": self._delete_raindrop,
            "raindrop.delete_raindrops_bulk": self._delete_raindrops_bulk,
            "raindrop.suggest_for_link": self._suggest_for_link,
            "raindrop.suggest_for_raindrop": self._suggest_for_raindrop,
            "raindrop.get_raindrop_cache": self._get_raindrop_cache,
            "raindrop.export_raindrops": self._export_raindrops,
            "raindrop.search": self._search,
            "raindrop.list_tags": self._list_tags,
            "raindrop.rename_tag": self._rename_tag,
            "raindrop.merge_tags": self._merge_tags,
            "raindrop.delete_tag": self._delete_tag,
            "raindrop.get_filters": self._get_filters,
            "raindrop.list_highlights": self._list_highlights,
            "raindrop.list_raindrop_highlights": self._list_raindrop_highlights,
            "raindrop.add_highlight": self._add_highlight,
            "raindrop.update_highlight": self._update_highlight,
            "raindrop.delete_highlight": self._delete_highlight,
            "raindrop.parse_url": self._parse_url,
            "raindrop.check_urls_exist": self._check_urls_exist,
            "raindrop.list_backups": self._list_backups,
            "raindrop.create_backup": self._create_backup,
            "raindrop.download_backup": self._download_backup,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "raindrop.get_user", credentials)

    # -- Auth / HTTP plumbing -------------------------------------------------

    def _oauth(self, credentials: dict) -> OAuth2Client:
        if not credentials.get("access_token"):
            raise ExecutionError(
                BAD_REQUEST, "missing credentials: provide access_token"
            )
        return OAuth2Client(
            from_credentials(credentials),
            token_endpoint=TOKEN_URL,
            client_id=self.client_id or None,
            client_secret=self.client_secret or None,
        )

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        oauth = self._oauth(credentials)
        headers = {
            **oauth.auth_header(),
            "Accept": "application/json",
        }
        return self._http_factory(), headers

    # -- User ----------------------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = http.get_json("/user", headers=headers)
        body = _unwrap(payload)
        user = body.get("user") or {}
        # apiKey / token / password: never echo account credential material.
        return {"user": scrub.drop(user, _USER_SECRET_FIELDS)}

    def _get_public_user(self, params: dict, credentials: dict) -> dict:
        name = _safe_segment(_required(params, "name"), "name")
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json(f"/user/{name}", headers=headers))
        return {"user": payload.get("user") or {}}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {}
        if params.get("full_name") is not None:
            body["fullName"] = params["full_name"]
        if params.get("email") is not None:
            body["email"] = params["email"]
        if params.get("config") is not None:
            if not isinstance(params["config"], dict):
                raise ExecutionError(BAD_REQUEST, "config must be an object")
            body["config"] = params["config"]
        if params.get("groups") is not None:
            if not isinstance(params["groups"], list):
                raise ExecutionError(BAD_REQUEST, "groups must be a list")
            body["groups"] = params["groups"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_user requires at least one of: full_name, email, config, groups",
            )
        http, headers = self._http(credentials)
        resp = http.request("PUT", "/user", json=body, headers=headers)
        payload = _unwrap(resp.json() if resp.content else {})
        user = payload.get("user") or {}
        # apiKey / token / password: never echo account credential material.
        return {"user": scrub.drop(user, _USER_SECRET_FIELDS)}

    def _get_user_stats(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json("/user/stats", headers=headers))
        return {"items": payload.get("items") or [], "meta": payload.get("meta") or {}}

    def _disconnect_social_account(self, params: dict, credentials: dict) -> dict:
        provider = _required(params, "provider")
        _ensure_enum("provider", provider, SOCIAL_PROVIDER_ENUM)
        http, headers = self._http(credentials)
        resp = http.request("GET", f"/user/connect/{provider}/revoke", headers=headers)
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "provider": provider}

    # -- Collections ---------------------------------------------------------

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        include_nested = params.get("include_nested", True)
        http, headers = self._http(credentials)
        root = _unwrap(http.get_json("/collections", headers=headers))
        items = list(root.get("items") or [])
        if include_nested:
            nested = _unwrap(http.get_json("/collections/childrens", headers=headers))
            items.extend(nested.get("items") or [])
        return {"items": items}

    def _get_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.get_json(f"/collection/{collection_id}", headers=headers)
        )
        return {"item": payload.get("item") or {}}

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {"title": title}
        if params.get("parent_id") is not None:
            body["parent"] = {"$id": _int(params["parent_id"], "parent_id")}
        if params.get("view"):
            _ensure_enum("view", params["view"], VIEW_ENUM)
            body["view"] = params["view"]
        if params.get("public") is not None:
            body["public"] = bool(params["public"])
        if params.get("cover") is not None:
            body["cover"] = params["cover"]
        if params.get("sort") is not None:
            body["sort"] = _int(params["sort"], "sort")
        payload = _unwrap(http.post_json("/collection", json=body, headers=headers))
        return {"item": payload.get("item") or {}}

    def _update_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        http, headers = self._http(credentials)
        body: dict[str, Any] = {}
        if params.get("title") is not None:
            body["title"] = params["title"]
        if params.get("parent_id") is not None:
            body["parent"] = {"$id": _int(params["parent_id"], "parent_id")}
        if params.get("view"):
            _ensure_enum("view", params["view"], VIEW_ENUM)
            body["view"] = params["view"]
        if params.get("public") is not None:
            body["public"] = bool(params["public"])
        if params.get("expanded") is not None:
            body["expanded"] = bool(params["expanded"])
        if params.get("sort") is not None:
            body["sort"] = _int(params["sort"], "sort")
        if params.get("cover") is not None:
            body["cover"] = list(params["cover"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_collection requires at least one of: title, parent_id, view, public, expanded, sort, cover",
            )
        resp = http.request(
            "PUT",
            f"/collection/{collection_id}",
            json=body,
            headers=headers,
        )
        payload = _unwrap(resp.json() if resp.content else {})
        return {"item": payload.get("item") or {}}

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        permanent = bool(params.get("permanent", False))
        http, headers = self._http(credentials)
        # Raindrop's DELETE /collection/{id} moves items to Trash regardless of
        # the requested permanence; callers run raindrop.empty_trash afterwards.
        resp = http.request("DELETE", f"/collection/{collection_id}", headers=headers)
        body = resp.json() if resp.content else {}
        _unwrap(body)
        return {"ok": True, "permanent_requested": permanent}

    def _delete_collections_bulk(self, params: dict, credentials: dict) -> dict:
        ids = _int_list(params, "ids")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE", "/collections", json={"ids": ids}, headers=headers
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "ids": ids}

    def _sort_collections(self, params: dict, credentials: dict) -> dict:
        sort = _required(params, "sort")
        _ensure_enum("sort", sort, COLLECTIONS_SORT_ENUM)
        http, headers = self._http(credentials)
        resp = http.request("PUT", "/collections", json={"sort": sort}, headers=headers)
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "sort": sort}

    def _expand_collections(self, params: dict, credentials: dict) -> dict:
        if params.get("expanded") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: expanded")
        expanded = bool(params["expanded"])
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT", "/collections", json={"expanded": expanded}, headers=headers
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "expanded": expanded}

    def _merge_collections(self, params: dict, credentials: dict) -> dict:
        target = _int(_required(params, "to"), "to")
        ids = _int_list(params, "ids")
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            "/collections/merge",
            json={"to": target, "ids": ids},
            headers=headers,
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "to": target, "ids": ids}

    def _delete_empty_collections(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.request("PUT", "/collections/clean", headers=headers)
        payload = _unwrap(_json_or_empty(resp))
        return {"ok": True, "count": payload.get("count")}

    def _empty_trash(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.request("DELETE", "/collection/-99", headers=headers)
        _unwrap(_json_or_empty(resp))
        return {"ok": True}

    def _search_collection_covers(self, params: dict, credentials: dict) -> dict:
        text = _safe_segment(_required(params, "text"), "text")
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json(f"/collections/covers/{text}", headers=headers))
        return {"items": payload.get("items") or []}

    def _list_featured_covers(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json("/collections/covers", headers=headers))
        return {"items": payload.get("items") or []}

    # -- Sharing -------------------------------------------------------------

    def _share_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        role = _required(params, "role")
        _ensure_enum("role", role, ROLE_ENUM)
        emails = _required(params, "emails")
        if not isinstance(emails, list) or not emails:
            raise ExecutionError(BAD_REQUEST, "emails must be a non-empty list")
        if len(emails) > 10:
            raise ExecutionError(
                BAD_REQUEST, "emails list capped at 10 per call by Raindrop"
            )
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.post_json(
                f"/collection/{collection_id}/sharing",
                json={"role": role, "emails": [str(e) for e in emails]},
                headers=headers,
            )
        )
        return {"emails": payload.get("emails") or []}

    def _list_collaborators(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.get_json(f"/collection/{collection_id}/sharing", headers=headers)
        )
        return {"items": payload.get("items") or []}

    def _unshare_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE", f"/collection/{collection_id}/sharing", headers=headers
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "collection_id": collection_id}

    def _update_collaborator(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        user_id = _int(_required(params, "user_id"), "user_id")
        role = _required(params, "role")
        _ensure_enum("role", role, ROLE_ENUM)
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/collection/{collection_id}/sharing/{user_id}",
            json={"role": role},
            headers=headers,
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "user_id": user_id, "role": role}

    def _remove_collaborator(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        user_id = _int(_required(params, "user_id"), "user_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/collection/{collection_id}/sharing/{user_id}",
            headers=headers,
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True, "user_id": user_id}

    def _accept_collection_invite(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(_required(params, "collection_id"), "collection_id")
        token = str(_required(params, "token"))
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.post_json(
                f"/collection/{collection_id}/join",
                json={"token": token},
                headers=headers,
            )
        )
        return {"ok": True, "role": payload.get("role")}

    # -- Raindrops (bookmarks) -----------------------------------------------

    def _list_raindrops(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(params.get("collection_id", 0), "collection_id")
        http, headers = self._http(credentials)
        query = self._build_listing_query(params)
        payload = _unwrap(
            http.get_json(
                f"/raindrops/{collection_id}",
                params=query or None,
                headers=headers,
            )
        )
        return {
            "items": payload.get("items") or [],
            "count": payload.get("count"),
            "collection_id": payload.get("collectionId"),
        }

    def _get_raindrop(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json(f"/raindrop/{raindrop_id}", headers=headers))
        return {"item": payload.get("item") or {}}

    def _create_raindrop(self, params: dict, credentials: dict) -> dict:
        link = _required(params, "link")
        http, headers = self._http(credentials)
        body = self._raindrop_body(params, link=link)
        payload = _unwrap(http.post_json("/raindrop", json=body, headers=headers))
        return {"item": payload.get("item") or {}}

    def _create_raindrops_bulk(self, params: dict, credentials: dict) -> dict:
        items = _required(params, "items")
        if not isinstance(items, list) or not items:
            raise ExecutionError(BAD_REQUEST, "items must be a non-empty list")
        if len(items) > 100:
            raise ExecutionError(
                BAD_REQUEST, "items list capped at 100 per call by Raindrop"
            )
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.post_json("/raindrops", json={"items": items}, headers=headers)
        )
        return {"items": payload.get("items") or []}

    def _update_raindrop(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        body = self._raindrop_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_raindrop requires at least one mutable field",
            )
        resp = http.request(
            "PUT",
            f"/raindrop/{raindrop_id}",
            json=body,
            headers=headers,
        )
        payload = _unwrap(resp.json() if resp.content else {})
        return {"item": payload.get("item") or {}}

    def _update_raindrops_bulk(self, params: dict, credentials: dict) -> dict:
        collection_id = _bulk_collection_id(params)
        http, headers = self._http(credentials)
        body: dict[str, Any] = {}
        if params.get("ids"):
            body["ids"] = [_int(i, "ids") for i in params["ids"]]
        if params.get("search"):
            body["search"] = params["search"]
        if params.get("important") is not None:
            body["important"] = bool(params["important"])
        if params.get("tags") is not None:
            body["tags"] = list(params["tags"])
        if params.get("media") is not None:
            body["media"] = params["media"]
        if params.get("cover") is not None:
            body["cover"] = params["cover"]
        if params.get("target_collection_id") is not None:
            body["collection"] = {
                "$id": _int(params["target_collection_id"], "target_collection_id")
            }
        if params.get("nested") is not None:
            body["nested"] = bool(params["nested"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_raindrops_bulk requires at least one mutation field",
            )
        resp = http.request(
            "PUT",
            f"/raindrops/{collection_id}",
            json=body,
            headers=headers,
        )
        payload = _unwrap(resp.json() if resp.content else {})
        return {"modified": payload.get("modified")}

    def _delete_raindrop(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        resp = http.request("DELETE", f"/raindrop/{raindrop_id}", headers=headers)
        body = resp.json() if resp.content else {}
        _unwrap(body)
        return {"ok": True, "raindrop_id": raindrop_id}

    def _delete_raindrops_bulk(self, params: dict, credentials: dict) -> dict:
        collection_id = _bulk_collection_id(params)
        body: dict[str, Any] = {}
        query: dict[str, str] = {}
        if params.get("ids"):
            body["ids"] = [_int(i, "ids") for i in params["ids"]]
        if params.get("search"):
            query["search"] = str(params["search"])
        if not body and not query:
            raise ExecutionError(
                BAD_REQUEST,
                "delete_raindrops_bulk requires ids or search",
            )
        if params.get("nested") is True:
            query["nested"] = "true"
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE",
            f"/raindrops/{collection_id}",
            json=body or None,
            params=query or None,
            headers=headers,
        )
        payload = _unwrap(_json_or_empty(resp))
        return {"modified": payload.get("modified")}

    def _suggest_for_link(self, params: dict, credentials: dict) -> dict:
        link = str(_required(params, "link"))
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.post_json("/raindrop/suggest", json={"link": link}, headers=headers)
        )
        return _suggestions(payload)

    def _suggest_for_raindrop(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.get_json(f"/raindrop/{raindrop_id}/suggest", headers=headers)
        )
        return _suggestions(payload)

    def _get_raindrop_cache(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "GET",
            f"/raindrop/{raindrop_id}/cache",
            headers=headers,
            allow_redirects=False,
            extra_ok_statuses=REDIRECT_STATUSES,
        )
        location = resp.headers.get("Location")
        if not location:
            raise ExecutionError(
                BAD_REQUEST, "Raindrop returned no permanent copy for this bookmark"
            )
        return {"raindrop_id": raindrop_id, "url": location}

    def _export_raindrops(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(params.get("collection_id") or 0, "collection_id")
        fmt = _required(params, "format")
        _ensure_enum("format", fmt, EXPORT_FORMAT_ENUM)
        query: dict[str, str] = {}
        if params.get("search"):
            query["search"] = str(params["search"])
        if params.get("sort"):
            _ensure_enum("sort", params["sort"], EXPORT_SORT_ENUM)
            query["sort"] = params["sort"]
        http, headers = self._http(credentials)
        resp = http.request(
            "GET",
            f"/raindrops/{collection_id}/export.{fmt}",
            params=query or None,
            headers={**headers, "Accept": "*/*"},
        )
        return {"format": fmt, "content": resp.text}

    def _search(self, params: dict, credentials: dict) -> dict:
        synthetic: dict[str, Any] = {"collection_id": 0}
        # Collapse the search-specific params back onto list_raindrops syntax.
        terms: list[str] = []
        if params.get("query"):
            terms.append(str(params["query"]))
        if params.get("tag"):
            terms.append(f"#{params['tag']}")
        if params.get("domain"):
            terms.append(f"domain:{params['domain']}")
        if params.get("type"):
            _ensure_enum("type", params["type"], TYPE_ENUM)
            terms.append(f"type:{params['type']}")
        if params.get("important") is True:
            terms.append("important:true")
        if terms:
            synthetic["search"] = " ".join(terms)
        if params.get("sort"):
            synthetic["sort"] = params["sort"]
        if params.get("page") is not None:
            synthetic["page"] = params["page"]
        if params.get("perpage") is not None:
            synthetic["perpage"] = params["perpage"]
        return self._list_raindrops(synthetic, credentials)

    # -- Tags ----------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json(_tags_path(params), headers=headers))
        return {"items": payload.get("items") or []}

    def _rename_tag(self, params: dict, credentials: dict) -> dict:
        old = _required(params, "old")
        new = _required(params, "new")
        http, headers = self._http(credentials)
        body = {"replace": new, "tags": [old]}
        resp = http.request("PUT", _tags_path(params), json=body, headers=headers)
        _unwrap(resp.json() if resp.content else {})
        return {"ok": True}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tags = _required(params, "tags")
        if not isinstance(tags, list) or not tags:
            raise ExecutionError(BAD_REQUEST, "tags must be a non-empty list")
        http, headers = self._http(credentials)
        resp = http.request(
            "DELETE", _tags_path(params), json={"tags": list(tags)}, headers=headers
        )
        _unwrap(resp.json() if resp.content else {})
        return {"ok": True}

    def _merge_tags(self, params: dict, credentials: dict) -> dict:
        tags = _required(params, "tags")
        if not isinstance(tags, list) or not tags:
            raise ExecutionError(BAD_REQUEST, "tags must be a non-empty list")
        replace = str(_required(params, "replace"))
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            _tags_path(params),
            json={"replace": replace, "tags": [str(t) for t in tags]},
            headers=headers,
        )
        _unwrap(_json_or_empty(resp))
        return {"ok": True}

    # -- Filters -------------------------------------------------------------

    def _get_filters(self, params: dict, credentials: dict) -> dict:
        collection_id = _int(params.get("collection_id") or 0, "collection_id")
        query: dict[str, str] = {}
        if params.get("tags_sort"):
            _ensure_enum("tags_sort", params["tags_sort"], TAGS_SORT_ENUM)
            query["tagsSort"] = params["tags_sort"]
        if params.get("search"):
            query["search"] = str(params["search"])
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.get_json(
                f"/filters/{collection_id}", params=query or None, headers=headers
            )
        )
        return {k: v for k, v in payload.items() if k != "result"}

    # -- Highlights (Pro tier) ------------------------------------------------

    def _list_highlights(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("page") is not None:
            query["page"] = str(_int(params["page"], "page"))
        if params.get("perpage") is not None:
            query["perpage"] = str(_clamp(params["perpage"], 1, 50))
        path = "/highlights"
        if params.get("collection_id") is not None:
            collection_id = _int(params["collection_id"], "collection_id")
            path = f"/highlights/{collection_id}"
        payload = _unwrap(http.get_json(path, params=query or None, headers=headers))
        return {"items": payload.get("items") or []}

    def _list_raindrop_highlights(self, params: dict, credentials: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json(f"/raindrop/{raindrop_id}", headers=headers))
        item = payload.get("item") or {}
        return {"raindrop_id": raindrop_id, "items": item.get("highlights") or []}

    def _add_highlight(self, params: dict, credentials: dict) -> dict:
        text = str(_required(params, "text"))
        highlight: dict[str, Any] = {"text": text}
        highlight.update(_highlight_fields(params))
        return self._put_highlight(params, credentials, highlight)

    def _update_highlight(self, params: dict, credentials: dict) -> dict:
        highlight: dict[str, Any] = {"_id": str(_required(params, "highlight_id"))}
        fields = _highlight_fields(params)
        if not fields:
            raise ExecutionError(
                BAD_REQUEST, "update_highlight requires at least one of: note, color"
            )
        highlight.update(fields)
        return self._put_highlight(params, credentials, highlight)

    def _delete_highlight(self, params: dict, credentials: dict) -> dict:
        highlight = {"_id": str(_required(params, "highlight_id")), "text": ""}
        return self._put_highlight(params, credentials, highlight)

    def _put_highlight(self, params: dict, credentials: dict, highlight: dict) -> dict:
        raindrop_id = _int(_required(params, "raindrop_id"), "raindrop_id")
        http, headers = self._http(credentials)
        resp = http.request(
            "PUT",
            f"/raindrop/{raindrop_id}",
            json={"highlights": [highlight]},
            headers=headers,
        )
        payload = _unwrap(_json_or_empty(resp))
        item = payload.get("item") or {}
        return {"raindrop_id": raindrop_id, "highlights": item.get("highlights") or []}

    # -- Import --------------------------------------------------------------

    def _parse_url(self, params: dict, credentials: dict) -> dict:
        url = str(_required(params, "url"))
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.get_json("/import/url/parse", params={"url": url}, headers=headers)
        )
        return {"item": payload.get("item") or {}}

    def _check_urls_exist(self, params: dict, credentials: dict) -> dict:
        urls = _required(params, "urls")
        if not isinstance(urls, list) or not urls:
            raise ExecutionError(BAD_REQUEST, "urls must be a non-empty list")
        http, headers = self._http(credentials)
        payload = _unwrap(
            http.post_json(
                "/import/url/exists",
                json={"urls": [str(u) for u in urls]},
                headers=headers,
            )
        )
        return {"ids": payload.get("ids") or []}

    # -- Backups -------------------------------------------------------------

    def _list_backups(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        payload = _unwrap(http.get_json("/backups", headers=headers))
        return {"items": payload.get("items") or []}

    def _create_backup(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        resp = http.request("GET", "/backup", headers={**headers, "Accept": "*/*"})
        return {"ok": True, "message": (resp.text or "").strip()}

    def _download_backup(self, params: dict, credentials: dict) -> dict:
        backup_id = str(_required(params, "backup_id"))
        if not _BACKUP_ID_RE.match(backup_id):
            raise ExecutionError(BAD_REQUEST, "backup_id must be alphanumeric")
        fmt = _required(params, "format")
        _ensure_enum("format", fmt, BACKUP_FORMAT_ENUM)
        http, headers = self._http(credentials)
        resp = http.request(
            "GET",
            f"/backup/{backup_id}.{fmt}",
            headers={**headers, "Accept": "*/*"},
        )
        return {"backup_id": backup_id, "format": fmt, "content": resp.text}

    # -- Internals -----------------------------------------------------------

    def _build_listing_query(self, params: dict) -> dict[str, str]:
        query: dict[str, str] = {}
        if params.get("search"):
            query["search"] = str(params["search"])
        if params.get("sort"):
            _ensure_enum("sort", params["sort"], SORT_ENUM)
            query["sort"] = params["sort"]
        if params.get("page") is not None:
            query["page"] = str(_int(params["page"], "page"))
        if params.get("perpage") is not None:
            query["perpage"] = str(_clamp(params["perpage"], 1, 50))
        if params.get("nested") is True:
            query["nested"] = "true"
        return query

    def _raindrop_body(
        self, params: dict, link: Optional[str] = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if link is not None:
            body["link"] = link
        elif params.get("link") is not None:
            body["link"] = params["link"]
        if params.get("title") is not None:
            body["title"] = params["title"]
        if params.get("excerpt") is not None:
            body["excerpt"] = params["excerpt"]
        if params.get("note") is not None:
            body["note"] = params["note"]
        if params.get("tags") is not None:
            body["tags"] = list(params["tags"])
        if params.get("important") is not None:
            body["important"] = bool(params["important"])
        if params.get("cover") is not None:
            body["cover"] = params["cover"]
        if params.get("type") is not None:
            _ensure_enum("type", params["type"], TYPE_ENUM)
            body["type"] = params["type"]
        parse_value = params.get("pleaseParse")
        if parse_value is None:
            parse_value = params.get("please_parse")
        if parse_value is not None:
            # Raindrop's flag is an object presence: {"pleaseParse": {}} = on.
            if bool(parse_value):
                body["pleaseParse"] = {}
        if params.get("collection_id") is not None:
            body["collection"] = {"$id": _int(params["collection_id"], "collection_id")}
        if params.get("order") is not None:
            body["order"] = _int(params["order"], "order")
        if params.get("created") is not None:
            body["created"] = str(params["created"])
        if params.get("reminder_date") is not None:
            body["reminder"] = {"date": str(params["reminder_date"])}
        return body


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _ensure_enum(name: str, value: Any, allowed: tuple) -> None:
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST,
            f"{name} must be one of: {', '.join(allowed)}",
        )


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _unwrap(payload: Any) -> dict:
    """Unwrap Raindrop's ``{result: bool, ...}`` envelope.

    On ``result: false``, raise BAD_REQUEST surfacing ``errorMessage``. A
    payload without a ``result`` key (some endpoints return raw bodies on
    success) is passed through.
    """
    if not isinstance(payload, dict):
        return {}
    if payload.get("result") is False:
        msg = (
            payload.get("errorMessage")
            or payload.get("message")
            or "provider returned result=false"
        )
        raise ExecutionError(BAD_REQUEST, str(msg))
    return payload


def _json_or_empty(resp) -> Any:
    if not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}


def _int(value: Any, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from None


def _safe_segment(value: Any, name: str) -> str:
    text = str(value)
    if not text.strip("."):
        raise ExecutionError(BAD_REQUEST, f"{name} is not a valid path segment")
    return quote(text, safe="")


def _int_list(params: dict, name: str) -> list[int]:
    values = _required(params, name)
    if not isinstance(values, list) or not values:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
    return [_int(v, name) for v in values]


def _bulk_collection_id(params: dict) -> int:
    collection_id = _int(_required(params, "collection_id"), "collection_id")
    if collection_id == 0:
        raise ExecutionError(
            BAD_REQUEST,
            "Raindrop bulk update and delete do not accept collection_id 0",
        )
    return collection_id


def _tags_path(params: dict) -> str:
    if params.get("collection_id") is not None:
        collection_id = _int(params["collection_id"], "collection_id")
        return f"/tags/{collection_id}"
    return "/tags"


def _highlight_fields(params: dict) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    if params.get("note") is not None:
        fields["note"] = str(params["note"])
    if params.get("color") is not None:
        _ensure_enum("color", params["color"], HIGHLIGHT_COLOR_ENUM)
        fields["color"] = params["color"]
    return fields


def _suggestions(payload: dict) -> dict:
    item = payload.get("item") or {}
    return {
        "collections": item.get("collections") or [],
        "tags": item.get("tags") or [],
    }
