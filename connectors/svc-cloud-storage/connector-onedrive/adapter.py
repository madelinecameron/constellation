"""OneDrive (Microsoft Graph) provider adapter — pure business logic.

Capability map:
    onedrive.list_children      -> GET /me/drive/items/{id}/children (or root)
    onedrive.get_item           -> GET /me/drive/items/{id} (path or id)
    onedrive.create_folder      -> POST /me/drive/items/{parent}/children
    onedrive.upload_small       -> PUT /me/drive/items/{parent}:/{name}:/content (<=4MB)
    onedrive.download           -> GET /me/drive/items/{id}/content
    onedrive.delete_item        -> DELETE /me/drive/items/{id}
    onedrive.move_item          -> PATCH /me/drive/items/{id}
    onedrive.create_share_link  -> POST /me/drive/items/{id}/createLink
    onedrive.search             -> GET /me/drive/root/search(q='...')
    onedrive.search_all         -> POST /search/query (driveItem, all drives)
    onedrive.delta              -> GET /me/drive/root/delta (incremental sync)
    onedrive.get_drive          -> GET /me/drive or /drives/{id}
    onedrive.list_drives        -> GET /me/drives
    onedrive.get_special_folder -> GET /me/drive/special/{name}
    onedrive.list_followed      -> GET /me/drive/following
    onedrive.list_activities    -> GET /me/drive/activities (or an item's)
    onedrive.copy_item          -> POST /me/drive/items/{id}/copy (async)
    onedrive.get_copy_status    -> GET {monitor_url} (pre-authorized)
    onedrive.upload_from_url    -> POST /me/drive/items/{parent}/children (sourceUrl)
    onedrive.update_item        -> PATCH /me/drive/items/{id}
    onedrive.update_content     -> PUT /me/drive/items/{id}/content (<=4MB)
    onedrive.restore_item       -> POST /me/drive/items/{id}/restore
    onedrive.preview_item       -> POST /me/drive/items/{id}/preview
    onedrive.list_thumbnails    -> GET /me/drive/items/{id}/thumbnails
    onedrive.follow_item        -> POST /me/drive/items/{id}/follow
    onedrive.unfollow_item      -> POST /me/drive/items/{id}/unfollow
    onedrive.checkout_item      -> POST /me/drive/items/{id}/checkout
    onedrive.checkin_item       -> POST /me/drive/items/{id}/checkin
    onedrive.discard_checkout   -> POST /me/drive/items/{id}/discardCheckout
    onedrive.get_item_analytics -> GET /me/drive/items/{id}/analytics/{period}
    onedrive.get_activities_by_interval -> GET .../getActivitiesByInterval(...)
    onedrive.list_versions      -> GET /me/drive/items/{id}/versions
    onedrive.get_version        -> GET .../versions/{version_id}
    onedrive.download_version   -> GET .../versions/{version_id}/content
    onedrive.restore_version    -> POST .../versions/{version_id}/restoreVersion
    onedrive.list_permissions   -> GET /me/drive/items/{id}/permissions
    onedrive.get_permission     -> GET .../permissions/{permission_id}
    onedrive.update_permission  -> PATCH .../permissions/{permission_id}
    onedrive.delete_permission  -> DELETE .../permissions/{permission_id}
    onedrive.revoke_grants      -> POST .../permissions/{permission_id}/revokeGrants
    onedrive.invite             -> POST /me/drive/items/{id}/invite
    onedrive.get_shared_item    -> GET /shares/{share}/driveItem
    onedrive.grant_share_access -> POST /shares/{share}/permission/grant
    onedrive.list_bundles       -> GET /me/drive/bundles
    onedrive.get_bundle         -> GET /me/drive/bundles/{bundle_id}
    onedrive.create_bundle      -> POST /me/drive/bundles
    onedrive.add_to_bundle      -> POST /me/drive/bundles/{bundle_id}/children
    onedrive.remove_from_bundle -> DELETE .../bundles/{bundle_id}/children/{item_id}
    onedrive.update_bundle      -> PATCH /me/drive/items/{bundle_id}
    onedrive.delete_bundle      -> DELETE /me/drive/items/{bundle_id}
    onedrive.create_subscription -> POST /subscriptions (drive change webhooks)
    onedrive.list_subscriptions -> GET /subscriptions (drive resources only)
    onedrive.get_subscription   -> GET /subscriptions/{id}
    onedrive.renew_subscription -> PATCH /subscriptions/{id}
    onedrive.delete_subscription -> DELETE /subscriptions/{id}

Notes:
    - Items are addressed by either ID (``item_id``) or path (``path`` like
      "/Documents/notes.md"). One must be supplied per item-scoped call.
    - Small uploads (<=4MB) use the simple PUT endpoint. Resumable uploads for
      larger files require an upload session — punted for v0.1; emit
      BAD_REQUEST when ``content_b64`` payload exceeds 4MB so callers know.
    - Download returns the file bytes base64-encoded so they survive JSON
      transport. Adapters may stream in a future revision.
"""

import base64
import os
import re
from typing import Any, Optional
from urllib.parse import quote, unquote, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    UPSTREAM_ERROR,
    probe_verify,
)
from constellation_connector.microsoft_graph import (
    TENANT_COMMON,
    graph_client_from_credentials,
)

# 4 MB — Microsoft Graph's PUT-content cap before requiring an upload session.
SMALL_UPLOAD_LIMIT = 4 * 1024 * 1024

DRIVE_ITEM_SELECT = (
    "id,name,size,folder,file,parentReference,webUrl,createdDateTime,"
    "lastModifiedDateTime,createdBy,lastModifiedBy,eTag,@microsoft.graph.downloadUrl"
)

# next_link and delta_link come back from callers, and GraphClient.get attaches
# the bearer token to whatever URL it is given, so they must stay on Graph.
GRAPH_HOST = "graph.microsoft.com"
_LINK_UNSAFE = re.compile(r"%2e|%2f|%5c|\\")

# Hosts Graph issues copy monitor URLs on. get_copy_status sends a GET there
# with no bearer attached, so this list is what bounds the destination.
MONITOR_HOST_SUFFIXES = (
    "graph.microsoft.com",
    "api.onedrive.com",
    "sharepoint.com",
    "microsoftpersonalcontent.com",
)

# Hosts createUploadSession returns uploadUrl on: *.up.1drv.com and
# api.onedrive.com for personal drives, {tenant}[-my].sharepoint.com for
# business. upload_chunk and cancel_upload_session send to it without a
# bearer, so this list is what bounds the destination.
UPLOAD_HOST_SUFFIXES = (
    "graph.microsoft.com",
    "api.onedrive.com",
    "up.1drv.com",
    "sharepoint.com",
)

DOWNLOAD_FORMATS = ("pdf", "html", "jpg", "glb")
ANALYTICS_PERIODS = {"all_time": "allTime", "last_seven_days": "lastSevenDays"}
ACTIVITY_INTERVALS = ("day", "week", "month")
ACTIVITY_FACETS = (
    "access",
    "comment",
    "create",
    "delete",
    "edit",
    "mention",
    "move",
    "rename",
    "restore",
    "share",
    "version",
)

SPECIAL_FOLDERS = (
    "documents",
    "photos",
    "cameraroll",
    "approot",
    "music",
    "recordings",
)


class OneDriveAdapter:
    """Adapter for Microsoft OneDrive via the Graph API."""

    def __init__(
        self,
        tenant: str = TENANT_COMMON,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.tenant = tenant or os.environ.get("MS_TENANT", TENANT_COMMON)
        self.client_id = client_id or os.environ.get("MS_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("MS_CLIENT_SECRET")
        self._graph_client_factory = graph_client_from_credentials

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "onedrive.get_drive", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "onedrive.list_children": self._list_children,
            "onedrive.get_item": self._get_item,
            "onedrive.create_folder": self._create_folder,
            "onedrive.upload_small": self._upload_small,
            "onedrive.create_upload_session": self._create_upload_session,
            "onedrive.upload_chunk": self._upload_chunk,
            "onedrive.cancel_upload_session": self._cancel_upload_session,
            "onedrive.download": self._download,
            "onedrive.delete_item": self._delete_item,
            "onedrive.move_item": self._move_item,
            "onedrive.create_share_link": self._create_share_link,
            "onedrive.search": self._search,
            "onedrive.search_all": self._search_all,
            "onedrive.delta": self._delta,
            "onedrive.get_drive": self._get_drive,
            "onedrive.list_drives": self._list_drives,
            "onedrive.get_special_folder": self._get_special_folder,
            "onedrive.list_followed": self._list_followed,
            "onedrive.list_activities": self._list_activities,
            "onedrive.copy_item": self._copy_item,
            "onedrive.get_copy_status": self._get_copy_status,
            "onedrive.upload_from_url": self._upload_from_url,
            "onedrive.update_item": self._update_item,
            "onedrive.update_content": self._update_content,
            "onedrive.restore_item": self._restore_item,
            "onedrive.preview_item": self._preview_item,
            "onedrive.list_thumbnails": self._list_thumbnails,
            "onedrive.follow_item": self._follow_item,
            "onedrive.unfollow_item": self._unfollow_item,
            "onedrive.checkout_item": self._checkout_item,
            "onedrive.checkin_item": self._checkin_item,
            "onedrive.discard_checkout": self._discard_checkout,
            "onedrive.get_item_analytics": self._get_item_analytics,
            "onedrive.get_activities_by_interval": self._get_activities_by_interval,
            "onedrive.list_versions": self._list_versions,
            "onedrive.get_version": self._get_version,
            "onedrive.download_version": self._download_version,
            "onedrive.restore_version": self._restore_version,
            "onedrive.list_permissions": self._list_permissions,
            "onedrive.get_permission": self._get_permission,
            "onedrive.update_permission": self._update_permission,
            "onedrive.delete_permission": self._delete_permission,
            "onedrive.revoke_grants": self._revoke_grants,
            "onedrive.invite": self._invite,
            "onedrive.get_shared_item": self._get_shared_item,
            "onedrive.grant_share_access": self._grant_share_access,
            "onedrive.list_bundles": self._list_bundles,
            "onedrive.get_bundle": self._get_bundle,
            "onedrive.create_bundle": self._create_bundle,
            "onedrive.add_to_bundle": self._add_to_bundle,
            "onedrive.remove_from_bundle": self._remove_from_bundle,
            "onedrive.update_bundle": self._update_bundle,
            "onedrive.delete_bundle": self._delete_bundle,
            "onedrive.create_subscription": self._create_subscription,
            "onedrive.list_subscriptions": self._list_subscriptions,
            "onedrive.get_subscription": self._get_subscription,
            "onedrive.renew_subscription": self._renew_subscription,
            "onedrive.delete_subscription": self._delete_subscription,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _graph(self, credentials: dict):
        return self._graph_client_factory(
            credentials=credentials,
            tenant=self.tenant,
            client_id=self.client_id,
            client_secret=self.client_secret,
        )

    # -- Listing / retrieval --------------------------------------------------

    def _list_children(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        next_link = params.get("next_link")
        if next_link:
            page = graph.get(_drive_link(graph, next_link, "next_link", params))
        else:
            path = self._item_path(params, default="root", suffix="/children")
            query = {
                "$select": params.get("select", DRIVE_ITEM_SELECT),
                "$top": str(_clamp(params.get("top", 50), 1, 200)),
            }
            if params.get("orderby"):
                query["$orderby"] = params["orderby"]
            page = graph.get(path, params=query)
        return {
            "items": [_strip_item(i) for i in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="")
        item = graph.get(path)
        return {"item": _strip_item(item)}

    def _search(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        next_link = params.get("next_link")
        if next_link:
            page = graph.get(_drive_link(graph, next_link, "next_link", params))
        else:
            query = _required(params, "query")
            path = self._item_path(
                params,
                default="root",
                suffix=f"/search(q='{_search_literal(query)}')",
            )
            page = graph.get(
                path, params={"$top": str(_clamp(params.get("top", 50), 1, 200))}
            )
        return {
            "items": [_strip_item(i) for i in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _search_all(self, params: dict, credentials: dict) -> dict:
        offset = max(int(params.get("offset") or 0), 0)
        request = {
            "entityTypes": ["driveItem"],
            "query": {"queryString": _required(params, "query")},
            "from": offset,
            "size": _clamp(params.get("top", 25), 1, 200),
        }
        result = self._graph(credentials).post(
            "/search/query", json={"requests": [request]}
        )
        hits: list[dict] = []
        total = 0
        more = False
        for response in result.get("value", []):
            for container in response.get("hitsContainers", []):
                total = container.get("total", total)
                more = more or bool(container.get("moreResultsAvailable"))
                for hit in container.get("hits", []):
                    hits.append(
                        {
                            "rank": hit.get("rank"),
                            "summary": hit.get("summary"),
                            "item": _strip_item(hit.get("resource") or {}),
                        }
                    )
        return {
            "hits": hits,
            "total": total,
            "next_offset": offset + len(hits) if more and hits else None,
        }

    # -- Mutation -------------------------------------------------------------

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        graph = self._graph(credentials)
        parent_path = self._item_path(
            params,
            default="root",
            id_key="parent_id",
            path_key="parent_path",
            suffix="/children",
        )
        body = {
            "name": name,
            "folder": {},
            "@microsoft.graph.conflictBehavior": params.get(
                "conflict_behavior", "fail"
            ),
        }
        created = graph.post(parent_path, json=body)
        return {"item": _strip_item(created)}

    def _upload_small(self, params: dict, credentials: dict) -> dict:
        """Upload up to 4 MiB. content_b64 is base64-encoded bytes."""
        name = _required(params, "name")
        content_b64 = _required(params, "content_b64")
        try:
            data = base64.b64decode(content_b64, validate=True)
        except Exception as e:
            raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e
        if len(data) > SMALL_UPLOAD_LIMIT:
            raise ExecutionError(
                BAD_REQUEST,
                f"upload_small payload {len(data)} bytes exceeds {SMALL_UPLOAD_LIMIT}; "
                f"use a resumable upload session (not yet implemented in this connector)",
            )

        upload_path = _child_path(params, name, "/content")
        query = None
        if params.get("conflict_behavior"):
            query = {"@microsoft.graph.conflictBehavior": params["conflict_behavior"]}

        # Use raw HTTPClient through GraphClient.http for the binary PUT.
        graph = self._graph(credentials)
        headers = graph._headers({"Content-Type": "application/octet-stream"})
        resp = graph.http.put(upload_path, data=data, headers=headers, params=query)
        try:
            item = resp.json()
        except Exception as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"upload returned non-JSON: {e}"
            ) from e
        return {"item": _strip_item(item)}

    # -- Resumable upload (>4 MiB) -------------------------------------------

    def _create_upload_session(self, params: dict, credentials: dict) -> dict:
        """Open an upload session.

        Graph returns an absolute ``uploadUrl`` that subsequent upload_chunk
        calls PUT chunks to. The URL is a short-lived pre-authorized URL —
        callers don't need to send bearer auth on chunk uploads.
        """
        name = _required(params, "name")
        path = _child_path(params, name, "/createUploadSession")

        body: dict = {}
        item_props: dict = {
            "@microsoft.graph.conflictBehavior": params.get("conflict_behavior", "fail")
        }
        if params.get("description"):
            item_props["description"] = params["description"]
        if params.get("file_system_info"):
            item_props["fileSystemInfo"] = params["file_system_info"]
        body["item"] = item_props
        if params.get("defer_commit"):
            body["deferCommit"] = True

        graph = self._graph(credentials)
        resp = graph.post(path, json=body)
        return {
            "upload_url": resp.get("uploadUrl"),
            "expires_at": resp.get("expirationDateTime"),
            "next_expected_ranges": resp.get("nextExpectedRanges", []),
        }

    def _upload_chunk(self, params: dict, credentials: dict) -> dict:
        """Upload one chunk. Chunks (except the last) must be multiples of 320 KiB.

        Returns either:
          - ``{"uploading": True, "next_expected_ranges": [...]}`` (202 Accepted) — send more chunks.
          - ``{"uploading": False, "item": {...}}`` (200/201 on final chunk) — upload complete.
        """
        upload_url = _validated_upload_url(_required(params, "upload_url"))
        content_b64 = _required(params, "content_b64")
        start = int(_required(params, "start_offset"))
        total = int(_required(params, "total_size"))

        try:
            data = base64.b64decode(content_b64, validate=True)
        except Exception as e:
            raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e
        if not data:
            raise ExecutionError(BAD_REQUEST, "chunk is empty")

        end = start + len(data) - 1
        if end >= total:
            end = total - 1
        is_final = (end + 1) == total
        # Graph requires non-final chunks to be a multiple of 320 KiB.
        if not is_final and (len(data) % 327680) != 0:
            raise ExecutionError(
                BAD_REQUEST,
                f"non-final chunk size {len(data)} must be a multiple of 327680 bytes (320 KiB)",
            )

        # Use the raw HTTPClient on the absolute uploadUrl; no bearer needed.
        graph = self._graph(credentials)
        http = graph.http
        resp = http.put(
            upload_url,
            data=data,
            headers={
                "Content-Length": str(len(data)),
                "Content-Range": f"bytes {start}-{end}/{total}",
                "Content-Type": "application/octet-stream",
            },
        )
        if resp.status_code == 202:
            try:
                body = resp.json()
            except Exception:
                body = {}
            return {
                "uploading": True,
                "next_expected_ranges": body.get("nextExpectedRanges", []),
                "expires_at": body.get("expirationDateTime"),
            }
        if resp.status_code in (200, 201):
            try:
                item = resp.json()
            except Exception as e:
                raise ExecutionError(
                    UPSTREAM_ERROR, f"final chunk returned non-JSON: {e}"
                ) from e
            return {"uploading": False, "item": _strip_item(item)}
        # HTTPClient's default classifier already raises for 4xx/5xx. If we land
        # here, the response was a success status we didn't expect.
        raise ExecutionError(
            UPSTREAM_ERROR, f"unexpected upload_chunk status {resp.status_code}"
        )

    def _cancel_upload_session(self, params: dict, credentials: dict) -> dict:
        """Abort a pending upload session. The pre-authorized URL is a simple
        DELETE target that doesn't need bearer auth.
        """
        upload_url = _validated_upload_url(_required(params, "upload_url"))
        graph = self._graph(credentials)
        graph.http.delete(upload_url)
        return {"cancelled": True}

    def _download(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="/content")
        # Graph 302-redirects to a CDN URL with the file content; requests
        # follows redirects automatically. Use the raw HTTPClient so we get the
        # bytes (not auto-decoded JSON) but keep retry + error mapping.
        headers = graph._headers()
        fmt = params.get("format")
        if fmt and fmt not in DOWNLOAD_FORMATS:
            raise ExecutionError(
                BAD_REQUEST, f"format must be one of {', '.join(DOWNLOAD_FORMATS)}"
            )
        query = {"format": fmt} if fmt else None
        resp = graph.http.get(path, params=query, headers=headers)
        return {
            "filename": params.get("name"),
            "size": int(resp.headers.get("Content-Length") or len(resp.content)),
            "content_type": resp.headers.get("Content-Type"),
            "content_b64": base64.b64encode(resp.content).decode("ascii"),
        }

    def _delete_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="")
        if params.get("permanent"):
            graph.post(f"{path}/permanentDelete")
        else:
            graph.delete(path)
        return {"deleted": True}

    def _move_item(self, params: dict, credentials: dict) -> dict:
        """Move and/or rename an item.

        Pass ``parent_id`` (or ``parent_path``) to move; pass ``new_name`` to rename.
        """
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="")
        body: dict = {}
        if params.get("new_name"):
            body["name"] = params["new_name"]
        if params.get("parent_id"):
            body["parentReference"] = {"id": params["parent_id"]}
        elif params.get("parent_path"):
            pp = params["parent_path"].lstrip("/")
            body["parentReference"] = {"path": f"/drive/root:/{pp}"}
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "move_item requires at least new_name, parent_id, or parent_path",
            )
        moved = graph.patch(path, json=body)
        return {"item": _strip_item(moved)}

    def _create_share_link(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="/createLink")
        body = {
            "type": params.get("type", "view"),  # view | edit | embed
            "scope": params.get("scope", "anonymous"),  # anonymous | organization
        }
        if params.get("password"):
            body["password"] = params["password"]
        if params.get("expiration_datetime"):
            body["expirationDateTime"] = params["expiration_datetime"]
        if params.get("recipients"):
            body["recipients"] = _recipients(params["recipients"])
        if params.get("retain_inherited_permissions") is not None:
            body["retainInheritedPermissions"] = bool(
                params["retain_inherited_permissions"]
            )
        result = graph.post(path, json=body)
        link = result.get("link") or {}
        return {
            "share_id": result.get("id"),
            "url": link.get("webUrl"),
            "type": link.get("type"),
            "scope": link.get("scope"),
            "expiration_datetime": result.get("expirationDateTime"),
        }

    # -- Delta ----------------------------------------------------------------

    def _delta(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        delta_link = params.get("delta_link")
        if delta_link:
            path = _drive_link(graph, delta_link, "delta_link", params)
        else:
            # The first delta call on a folder returns every item beneath it.
            path = self._item_path(params, default="root", suffix="/delta")
            if params.get("token"):
                path = f"{path}?token={quote(str(params['token']), safe='')}"
        items, next_delta = graph.delta(path)
        return {
            "items": [_strip_item(i) for i in items],
            "next_delta_link": next_delta,
        }

    # -- Drives ---------------------------------------------------------------

    def _get_drive(self, params: dict, credentials: dict) -> dict:
        drive = self._graph(credentials).get(_drive_base(params))
        return {"drive": _strip_drive(drive)}

    def _list_drives(self, params: dict, credentials: dict) -> dict:
        page = self._page(
            params, credentials, lambda: ("/me/drives", None), "/me/drives"
        )
        return {
            "drives": [_strip_drive(d) for d in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_special_folder(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        if name not in SPECIAL_FOLDERS:
            raise ExecutionError(
                BAD_REQUEST, f"name must be one of {', '.join(SPECIAL_FOLDERS)}"
            )
        item = self._graph(credentials).get(f"{_drive_base(params)}/special/{name}")
        return {"item": _strip_item(item)}

    def _list_followed(self, params: dict, credentials: dict) -> dict:
        page = self._page(
            params,
            credentials,
            lambda: (
                f"{_drive_base(params)}/following",
                {"$top": str(_clamp(params.get("top", 50), 1, 200))},
            ),
        )
        return {
            "items": [_strip_item(i) for i in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        def build() -> tuple[str, None]:
            if params.get("item_id") or params.get("path"):
                return self._item_path(params, suffix="/activities"), None
            return f"{_drive_base(params)}/activities", None

        page = self._page(params, credentials, build)
        return {
            "activities": [_strip_activity(a) for a in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    # -- Item operations ------------------------------------------------------

    def _copy_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="/copy")
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        parent: dict = {}
        if params.get("parent_id"):
            parent["id"] = params["parent_id"]
        drive_id = params.get("parent_drive_id") or (
            params.get("drive_id") if parent else None
        )
        if drive_id:
            parent["driveId"] = drive_id
        if parent:
            body["parentReference"] = parent
        if params.get("children_only"):
            body["childrenOnly"] = True
        if params.get("include_all_version_history"):
            body["includeAllVersionHistory"] = True
        query = None
        if params.get("conflict_behavior"):
            query = {"@microsoft.graph.conflictBehavior": params["conflict_behavior"]}
        resp = graph.http.post(path, json=body, params=query, headers=graph._headers())
        return {"accepted": True, "monitor_url": resp.headers.get("Location")}

    def _upload_from_url(self, params: dict, credentials: dict) -> dict:
        """Have OneDrive fetch a file from a URL. Microsoft fetches it, not us."""
        source_url = str(_required(params, "source_url")).strip()
        parts = urlsplit(source_url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ExecutionError(BAD_REQUEST, "source_url must be an http or https URL")
        body = {
            "@microsoft.graph.sourceUrl": source_url,
            "name": _required(params, "name"),
            "file": {},
        }
        graph = self._graph(credentials)
        path = self._item_path(
            params,
            default="root",
            id_key="parent_id",
            path_key="parent_path",
            suffix="/children",
        )
        resp = graph.http.post(
            path, json=body, headers=graph._headers({"Prefer": "respond-async"})
        )
        return {"accepted": True, "monitor_url": resp.headers.get("Location")}

    def _get_copy_status(self, params: dict, credentials: dict) -> dict:
        """Poll a copy monitor URL. It is pre-authorized, so no bearer is sent."""
        url = _validated_monitor_url(_required(params, "monitor_url"))
        graph = self._graph(credentials)
        resp = graph.http.get(url, allow_redirects=False, extra_ok_statuses={303})
        if resp.status_code == 303:
            return {
                "status": "completed",
                "percent_complete": 100,
                "resource_id": None,
                "resource_location": resp.headers.get("Location"),
                "error": None,
            }
        body = _json_body(resp, "copy monitor")
        return {
            "status": body.get("status"),
            "percent_complete": body.get("percentageComplete"),
            "resource_id": body.get("resourceId"),
            "resource_location": body.get("resourceLocation"),
            "error": body.get("error"),
        }

    def _update_item(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("name"):
            body["name"] = params["name"]
        if "description" in params and params["description"] is not None:
            body["description"] = params["description"]
        fs_info = {}
        if params.get("created_at"):
            fs_info["createdDateTime"] = params["created_at"]
        if params.get("modified_at"):
            fs_info["lastModifiedDateTime"] = params["modified_at"]
        if fs_info:
            body["fileSystemInfo"] = fs_info
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_item requires name, description, created_at, or modified_at",
            )
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="")
        headers = {"If-Match": params["if_match"]} if params.get("if_match") else None
        updated = graph.patch(path, json=body, headers=headers)
        return {"item": _strip_item(updated)}

    def _update_content(self, params: dict, credentials: dict) -> dict:
        data = _decode_b64(_required(params, "content_b64"))
        if len(data) > SMALL_UPLOAD_LIMIT:
            raise ExecutionError(
                BAD_REQUEST,
                f"update_content payload {len(data)} bytes exceeds {SMALL_UPLOAD_LIMIT}; "
                "use create_upload_session with conflict_behavior=replace",
            )
        graph = self._graph(credentials)
        path = self._item_path(params, suffix="/content")
        extra = {"Content-Type": "application/octet-stream"}
        if params.get("if_match"):
            extra["If-Match"] = params["if_match"]
        resp = graph.http.put(path, data=data, headers=graph._headers(extra))
        return {"item": _strip_item(_json_body(resp, "update_content"))}

    def _restore_item(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("parent_id"):
            body["parentReference"] = {"id": params["parent_id"]}
        if params.get("name"):
            body["name"] = params["name"]
        graph = self._graph(credentials)
        restored = graph.post(self._item_path(params, suffix="/restore"), json=body)
        return {"item": _strip_item(restored)}

    def _preview_item(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("page") is not None:
            body["page"] = str(params["page"])
        if params.get("zoom") is not None:
            body["zoom"] = params["zoom"]
        graph = self._graph(credentials)
        result = graph.post(self._item_path(params, suffix="/preview"), json=body)
        return {
            "get_url": result.get("getUrl"),
            "post_url": result.get("postUrl"),
            "post_parameters": result.get("postParameters"),
        }

    def _list_thumbnails(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        page = graph.get(self._item_path(params, suffix="/thumbnails"))
        return {"thumbnails": [_strip_thumbnail_set(t) for t in page.get("value", [])]}

    def _follow_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        item = graph.post(self._item_path(params, suffix="/follow"))
        return {"item": _strip_item(item)}

    def _unfollow_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        graph.post(self._item_path(params, suffix="/unfollow"))
        return {"unfollowed": True}

    def _checkout_item(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        graph.post(self._item_path(params, suffix="/checkout"))
        return {"checked_out": True}

    def _checkin_item(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("comment"):
            body["comment"] = params["comment"]
        if params.get("check_in_as"):
            body["checkInAs"] = params["check_in_as"]
        graph = self._graph(credentials)
        graph.post(self._item_path(params, suffix="/checkin"), json=body)
        return {"checked_in": True}

    def _discard_checkout(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        graph.post(self._item_path(params, suffix="/discardCheckout"))
        return {"discarded": True}

    def _get_item_analytics(self, params: dict, credentials: dict) -> dict:
        period = params.get("period", "all_time")
        if period not in ANALYTICS_PERIODS:
            raise ExecutionError(
                BAD_REQUEST, f"period must be one of {', '.join(ANALYTICS_PERIODS)}"
            )
        graph = self._graph(credentials)
        path = self._item_path(params, suffix=f"/analytics/{ANALYTICS_PERIODS[period]}")
        return {"stats": _strip_activity_stat(graph.get(path))}

    def _get_activities_by_interval(self, params: dict, credentials: dict) -> dict:
        start = _odata_datetime(_required(params, "start"), "start")
        end = _odata_datetime(_required(params, "end"), "end")
        interval = params.get("interval", "day")
        if interval not in ACTIVITY_INTERVALS:
            raise ExecutionError(
                BAD_REQUEST, f"interval must be one of {', '.join(ACTIVITY_INTERVALS)}"
            )
        function = (
            f"/getActivitiesByInterval(startDateTime='{start}',"
            f"endDateTime='{end}',interval='{interval}')"
        )

        def build() -> tuple[str, None]:
            return self._item_path(params, suffix=function), None

        page = self._page(params, credentials, build)
        return {
            "stats": [_strip_activity_stat(s) for s in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    # -- Versions -------------------------------------------------------------

    def _version_path(self, params: dict, suffix: str = "") -> str:
        version_id = _segment(_required(params, "version_id"), "version_id")
        return self._item_path(params, suffix=f"/versions/{version_id}{suffix}")

    def _list_versions(self, params: dict, credentials: dict) -> dict:
        page = self._page(
            params,
            credentials,
            lambda: (self._item_path(params, suffix="/versions"), None),
        )
        return {
            "versions": [_strip_version(v) for v in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_version(self, params: dict, credentials: dict) -> dict:
        version = self._graph(credentials).get(self._version_path(params))
        return {"version": _strip_version(version)}

    def _download_version(self, params: dict, credentials: dict) -> dict:
        graph = self._graph(credentials)
        resp = graph.http.get(
            self._version_path(params, "/content"), headers=graph._headers()
        )
        return {
            "version_id": params["version_id"],
            "size": int(resp.headers.get("Content-Length") or len(resp.content)),
            "content_type": resp.headers.get("Content-Type"),
            "content_b64": base64.b64encode(resp.content).decode("ascii"),
        }

    def _restore_version(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).post(self._version_path(params, "/restoreVersion"))
        return {"restored": True}

    # -- Permissions and sharing ----------------------------------------------

    def _permission_path(self, params: dict, suffix: str = "") -> str:
        pid = _segment(_required(params, "permission_id"), "permission_id")
        return self._item_path(params, suffix=f"/permissions/{pid}{suffix}")

    def _list_permissions(self, params: dict, credentials: dict) -> dict:
        page = self._page(
            params,
            credentials,
            lambda: (self._item_path(params, suffix="/permissions"), None),
        )
        return {
            "permissions": [_strip_permission(p) for p in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_permission(self, params: dict, credentials: dict) -> dict:
        perm = self._graph(credentials).get(self._permission_path(params))
        return {"permission": _strip_permission(perm)}

    def _update_permission(self, params: dict, credentials: dict) -> dict:
        body = {"roles": list(_required(params, "roles"))}
        perm = self._graph(credentials).patch(self._permission_path(params), json=body)
        return {"permission": _strip_permission(perm)}

    def _delete_permission(self, params: dict, credentials: dict) -> dict:
        self._graph(credentials).delete(self._permission_path(params))
        return {"deleted": True}

    def _revoke_grants(self, params: dict, credentials: dict) -> dict:
        body = {"grantees": _recipients(_required(params, "emails"))}
        perm = self._graph(credentials).post(
            self._permission_path(params, "/revokeGrants"), json=body
        )
        return {"permission": _strip_permission(perm)}

    def _invite(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "recipients": _recipients(_required(params, "emails")),
            "roles": list(params.get("roles") or ["read"]),
            "requireSignIn": bool(params.get("require_sign_in", True)),
            "sendInvitation": bool(params.get("send_invitation", True)),
        }
        if params.get("message"):
            body["message"] = params["message"]
        if params.get("expiration_datetime"):
            body["expirationDateTime"] = params["expiration_datetime"]
        if params.get("password"):
            body["password"] = params["password"]
        if params.get("retain_inherited_permissions") is not None:
            body["retainInheritedPermissions"] = bool(
                params["retain_inherited_permissions"]
            )
        result = self._graph(credentials).post(
            self._item_path(params, suffix="/invite"), json=body
        )
        return {"permissions": [_strip_permission(p) for p in result.get("value", [])]}

    def _get_shared_item(self, params: dict, credentials: dict) -> dict:
        headers = None
        if params.get("redeem"):
            headers = {"Prefer": "redeemSharingLinkIfNecessary"}
        item = self._graph(credentials).get(
            f"/shares/{_share_token(params)}/driveItem", headers=headers
        )
        return {"item": _strip_item(item)}

    def _grant_share_access(self, params: dict, credentials: dict) -> dict:
        body = {
            "recipients": _recipients(_required(params, "emails")),
            "roles": list(params.get("roles") or ["read"]),
        }
        result = self._graph(credentials).post(
            f"/shares/{_share_token(params)}/permission/grant", json=body
        )
        return {"permissions": [_strip_permission(p) for p in result.get("value", [])]}

    # -- Bundles (personal OneDrive) ------------------------------------------

    def _list_bundles(self, params: dict, credentials: dict) -> dict:
        def build() -> tuple[str, dict]:
            query = {"$top": str(_clamp(params.get("top", 50), 1, 200))}
            if params.get("albums_only"):
                query["$filter"] = "bundle/album ne null"
            return f"{_drive_base(params)}/bundles", query

        page = self._page(params, credentials, build)
        return {
            "bundles": [_strip_bundle(b) for b in page.get("value", [])],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_id = _segment(_required(params, "bundle_id"), "bundle_id")
        query = {"$expand": "children"} if params.get("include_children") else None
        bundle = self._graph(credentials).get(
            f"{_drive_base(params)}/bundles/{bundle_id}", params=query
        )
        return {"bundle": _strip_bundle(bundle)}

    def _create_bundle(self, params: dict, credentials: dict) -> dict:
        item_ids = _required(params, "item_ids")
        if not isinstance(item_ids, list) or not all(
            isinstance(i, str) and i for i in item_ids
        ):
            raise ExecutionError(BAD_REQUEST, "item_ids must be a list of item IDs")
        body = {
            "name": _required(params, "name"),
            "@microsoft.graph.conflictBehavior": params.get(
                "conflict_behavior", "fail"
            ),
            "bundle": {"album": {}} if params.get("album") else {},
            "children": [{"id": i} for i in item_ids],
        }
        created = self._graph(credentials).post(
            f"{_drive_base(params)}/bundles", json=body
        )
        return {"bundle": _strip_bundle(created)}

    def _add_to_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_id = _segment(_required(params, "bundle_id"), "bundle_id")
        item_id = _required(params, "item_id")
        added = self._graph(credentials).post(
            f"{_drive_base(params)}/bundles/{bundle_id}/children", json={"id": item_id}
        )
        return {"item": _strip_item(added)}

    def _remove_from_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_id = _segment(_required(params, "bundle_id"), "bundle_id")
        item_id = _segment(_required(params, "item_id"), "item_id")
        self._graph(credentials).delete(
            f"{_drive_base(params)}/bundles/{bundle_id}/children/{item_id}"
        )
        return {"removed": True}

    def _update_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_id = _segment(_required(params, "bundle_id"), "bundle_id")
        updated = self._graph(credentials).patch(
            f"{_drive_base(params)}/items/{bundle_id}",
            json={"name": _required(params, "name")},
        )
        return {"bundle": _strip_bundle(updated)}

    def _delete_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_id = _segment(_required(params, "bundle_id"), "bundle_id")
        self._graph(credentials).delete(f"{_drive_base(params)}/items/{bundle_id}")
        return {"deleted": True}

    # -- Change notification subscriptions ------------------------------------

    def _create_subscription(self, params: dict, credentials: dict) -> dict:
        notification_url = _required(params, "notification_url")
        parts = urlsplit(str(notification_url))
        if parts.scheme != "https" or not parts.hostname:
            raise ExecutionError(BAD_REQUEST, "notification_url must be an https URL")
        if params.get("item_id"):
            resource = self._item_path(params).lstrip("/")
        else:
            resource = f"{_drive_base(params).lstrip('/')}/root"
        body = {
            "changeType": "updated",
            "notificationUrl": notification_url,
            "resource": resource,
            "expirationDateTime": _required(params, "expiration_datetime"),
        }
        if params.get("client_state"):
            body["clientState"] = params["client_state"]
        headers = None
        if params.get("include_security_webhooks"):
            headers = {"Prefer": "includesecuritywebhooks"}
        created = self._graph(credentials).post(
            "/subscriptions", json=body, headers=headers
        )
        return {"subscription": _strip_subscription(created)}

    def _list_subscriptions(self, params: dict, credentials: dict) -> dict:
        page = self._page(
            params, credentials, lambda: ("/subscriptions", None), "/subscriptions"
        )
        return {
            "subscriptions": [
                _strip_subscription(sub)
                for sub in page.get("value", [])
                if "drive" in (sub.get("resource") or "").lower()
            ],
            "next_link": page.get("@odata.nextLink"),
        }

    def _get_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _segment(_required(params, "subscription_id"), "subscription_id")
        sub = self._graph(credentials).get(f"/subscriptions/{sub_id}")
        return {"subscription": _strip_subscription(sub)}

    def _renew_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _segment(_required(params, "subscription_id"), "subscription_id")
        sub = self._graph(credentials).patch(
            f"/subscriptions/{sub_id}",
            json={"expirationDateTime": _required(params, "expiration_datetime")},
        )
        return {"subscription": _strip_subscription(sub)}

    def _delete_subscription(self, params: dict, credentials: dict) -> dict:
        sub_id = _segment(_required(params, "subscription_id"), "subscription_id")
        self._graph(credentials).delete(f"/subscriptions/{sub_id}")
        return {"deleted": True}

    # -- Helpers --------------------------------------------------------------

    def _page(
        self, params: dict, credentials: dict, build, root: Optional[str] = None
    ) -> dict:
        """Fetch one collection page: next_link when given, else build()."""
        graph = self._graph(credentials)
        next_link = params.get("next_link")
        if next_link:
            if root:
                return graph.get(_graph_link(next_link, "next_link", root))
            return graph.get(_drive_link(graph, next_link, "next_link", params))
        path, query = build()
        return graph.get(path, params=query)

    @staticmethod
    def _item_path(
        params: dict,
        *,
        default: Optional[str] = None,
        id_key: str = "item_id",
        path_key: str = "path",
        suffix: str = "",
    ) -> str:
        """Build a Graph drive item path from either an ID or a path.

        Examples:
            id_key=item_id, suffix="/content"  ->  /me/drive/items/{id}/content
            path_key=path,  suffix="/content"  ->  /me/drive/root:/{path}:/content
            default="root", suffix="/children" ->  /me/drive/root/children
        """
        item_id = params.get(id_key)
        path_value = params.get(path_key)
        base = _drive_base(params)
        if item_id:
            return f"{base}/items/{_segment(item_id, id_key)}{suffix}"
        if path_value:
            p = _drive_path(path_value, path_key)
            if not p:
                return f"{base}/root{suffix}"
            if suffix:
                # Path-addressed items use ":/path:" syntax around the suffix.
                return f"{base}/root:/{p}:{suffix}"
            return f"{base}/root:/{p}"
        if default == "root":
            return f"{base}/root{suffix}"
        raise ExecutionError(BAD_REQUEST, f"one of {id_key} or {path_key} is required")


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _clamp(value: int | None, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _escape_oquoted(value: str) -> str:
    """Escape a single-quoted OData string literal (escape ' as '')."""
    return value.replace("'", "''")


def _search_literal(query: Any) -> str:
    """OData-quote and percent-encode a search term for the URL path."""
    return quote(_escape_oquoted(str(query)), safe="'")


def _strip_item(item: dict) -> dict:
    parent = item.get("parentReference") or {}
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "size": item.get("size"),
        "is_folder": "folder" in item,
        "is_file": "file" in item,
        "mime_type": (item.get("file") or {}).get("mimeType"),
        "etag": item.get("eTag"),
        "web_url": item.get("webUrl"),
        "download_url": item.get("@microsoft.graph.downloadUrl"),
        "parent_id": parent.get("id"),
        "parent_path": parent.get("path"),
        "drive_id": parent.get("driveId"),
        "created_at": item.get("createdDateTime"),
        "modified_at": item.get("lastModifiedDateTime"),
        "created_by": _user(item.get("createdBy")),
        "modified_by": _user(item.get("lastModifiedBy")),
    }


def _user(actor: Optional[dict]) -> Optional[dict]:
    if not actor:
        return None
    user = actor.get("user") or {}
    return {
        "id": user.get("id"),
        "display_name": user.get("displayName"),
        "email": user.get("email"),
    }


def _strip_drive(drive: dict) -> dict:
    quota = drive.get("quota") or {}
    return {
        "id": drive.get("id"),
        "name": drive.get("name"),
        "description": drive.get("description"),
        "drive_type": drive.get("driveType"),
        "web_url": drive.get("webUrl"),
        "owner": _user(drive.get("owner")),
        "quota": {
            "total": quota.get("total"),
            "used": quota.get("used"),
            "remaining": quota.get("remaining"),
            "deleted": quota.get("deleted"),
            "state": quota.get("state"),
        }
        if quota
        else None,
        "created_at": drive.get("createdDateTime"),
        "modified_at": drive.get("lastModifiedDateTime"),
    }


def _strip_activity(activity: dict) -> dict:
    times = activity.get("times") or {}
    item = activity.get("driveItem") or {}
    actions = {k for k in ACTIVITY_FACETS if k in activity}
    actions.update((activity.get("action") or {}).keys())
    return {
        "id": activity.get("id"),
        "actions": sorted(actions),
        "actor": _user(activity.get("actor")),
        "recorded_at": activity.get("activityDateTime")
        or times.get("recordedDateTime")
        or times.get("recordedTime"),
        "item_id": item.get("id"),
        "item_name": item.get("name"),
    }


def _strip_permission(perm: dict) -> dict:
    link = perm.get("link") or {}
    identities = perm.get("grantedToIdentitiesV2") or perm.get("grantedToIdentities")
    return {
        "id": perm.get("id"),
        "roles": perm.get("roles") or [],
        "share_id": perm.get("shareId"),
        "expiration_datetime": perm.get("expirationDateTime"),
        "has_password": perm.get("hasPassword"),
        "link": {
            "type": link.get("type"),
            "scope": link.get("scope"),
            "web_url": link.get("webUrl"),
            "prevents_download": link.get("preventsDownload"),
        }
        if link
        else None,
        "granted_to": _user(perm.get("grantedToV2") or perm.get("grantedTo")),
        "granted_to_identities": [_user(i) for i in identities or []],
        "invitation_email": (perm.get("invitation") or {}).get("email"),
        "inherited_from_id": (perm.get("inheritedFrom") or {}).get("id"),
    }


def _recipients(emails: Any) -> list[dict]:
    if isinstance(emails, str):
        emails = [emails]
    if not isinstance(emails, list) or not emails:
        raise ExecutionError(BAD_REQUEST, "emails must be a non-empty list")
    out = []
    for email in emails:
        if not isinstance(email, str) or "@" not in email:
            raise ExecutionError(BAD_REQUEST, f"invalid email address: {email!r}")
        out.append({"email": email.strip()})
    return out


def _share_token(params: dict) -> str:
    """Turn share_url or share_id into the /shares/{token} path segment."""
    share_url = params.get("share_url")
    if share_url:
        if not isinstance(share_url, str) or urlsplit(share_url).scheme not in (
            "http",
            "https",
        ):
            raise ExecutionError(BAD_REQUEST, "share_url must be an http(s) URL")
        encoded = base64.urlsafe_b64encode(share_url.encode("utf-8")).decode("ascii")
        return "u!" + encoded.rstrip("=")
    share_id = params.get("share_id")
    if share_id:
        return _segment(share_id, "share_id")
    raise ExecutionError(BAD_REQUEST, "one of share_url or share_id is required")


def _strip_subscription(sub: dict) -> dict:
    # clientState is the shared secret notifications are verified with; never echo it.
    return {
        "id": sub.get("id"),
        "resource": sub.get("resource"),
        "change_type": sub.get("changeType"),
        "notification_url": sub.get("notificationUrl"),
        "expiration_datetime": sub.get("expirationDateTime"),
        "application_id": sub.get("applicationId"),
        "creator_id": sub.get("creatorId"),
        "has_client_state": bool(sub.get("clientState")),
    }


def _strip_bundle(bundle: dict) -> dict:
    facet = bundle.get("bundle") or {}
    out = {
        **_strip_item(bundle),
        "child_count": facet.get("childCount"),
        "is_album": "album" in facet,
    }
    if "children" in bundle:
        out["children"] = [_strip_item(c) for c in bundle.get("children") or []]
    return out


def _strip_version(version: dict) -> dict:
    publication = version.get("publication") or {}
    return {
        "id": version.get("id"),
        "size": version.get("size"),
        "modified_at": version.get("lastModifiedDateTime"),
        "modified_by": _user(version.get("lastModifiedBy")),
        "publication_level": publication.get("level"),
    }


def _strip_thumbnail_set(thumbs: dict) -> dict:
    out: dict = {"id": thumbs.get("id")}
    for size in ("small", "medium", "large", "source"):
        t = thumbs.get(size)
        if t:
            out[size] = {
                "url": t.get("url"),
                "width": t.get("width"),
                "height": t.get("height"),
            }
    return out


def _strip_activity_stat(stat: dict) -> dict:
    out: dict = {
        "start": stat.get("startDateTime"),
        "end": stat.get("endDateTime"),
        "incomplete_data": stat.get("incompleteData"),
    }
    for action in ("access", "create", "delete", "edit", "move"):
        counts = stat.get(action) or {}
        out[action] = {
            "action_count": counts.get("actionCount"),
            "actor_count": counts.get("actorCount"),
        }
    return out


def _decode_b64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except Exception as e:
        raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e


def _json_body(resp, label: str) -> dict:
    if not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError as e:
        raise ExecutionError(UPSTREAM_ERROR, f"{label} returned non-JSON: {e}") from e


def _odata_datetime(value: Any, name: str) -> str:
    """Allow only date/time characters inside a quoted OData function arg."""
    text = str(value).strip()
    if not text or any(c not in "0123456789-:.TZ+" for c in text):
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be an ISO 8601 date like 2026-01-31"
        )
    return text


def _validated_monitor_url(url: Any) -> str:
    """Constrain a caller-supplied copy monitor URL to Graph's monitor hosts."""
    text = url.strip() if isinstance(url, str) else ""
    parts = urlsplit(text)
    host = (parts.hostname or "").rstrip(".").lower()
    try:
        port = parts.port
    except ValueError:
        port = -1
    if parts.scheme != "https" or port not in (None, 443):
        raise ExecutionError(
            BAD_REQUEST, "monitor_url must be an https URL on port 443"
        )
    if not any(
        host == suffix or host.endswith(f".{suffix}")
        for suffix in MONITOR_HOST_SUFFIXES
    ):
        raise ExecutionError(
            BAD_REQUEST, f"monitor_url host {host or '(none)'} is not a OneDrive host"
        )
    return text


def _validated_upload_url(url: Any) -> str:
    """Constrain a caller-supplied upload session URL to OneDrive upload hosts."""
    text = url.strip() if isinstance(url, str) else ""
    parts = urlsplit(text)
    host = (parts.hostname or "").lower()
    try:
        port = parts.port
    except ValueError:
        port = -1
    if (
        parts.scheme != "https"
        or port not in (None, 443)
        or "@" in parts.netloc
        or not any(
            host == suffix or host.endswith(f".{suffix}")
            for suffix in UPLOAD_HOST_SUFFIXES
        )
    ):
        raise ExecutionError(
            BAD_REQUEST, "upload_url must be an upload_url from create_upload_session"
        )
    return text


def _drive_base(params: dict) -> str:
    drive_id = params.get("drive_id")
    if drive_id:
        return f"/drives/{_segment(drive_id, 'drive_id')}"
    return "/me/drive"


def _child_path(params: dict, name: Any, suffix: str) -> str:
    """Address a new child by name under parent_id, parent_path, or the root."""
    leaf = _segment(name, "name")
    base = _drive_base(params)
    if params.get("parent_id"):
        parent_id = _segment(params["parent_id"], "parent_id")
        return f"{base}/items/{parent_id}:/{leaf}:{suffix}"
    parent = _drive_path(params.get("parent_path") or "", "parent_path")
    return f"{base}/root:/{parent + '/' if parent else ''}{leaf}:{suffix}"


def _segment(value: Any, name: str) -> str:
    """Percent-encode one URL path segment taken from params."""
    text = str(value).strip()
    if not text or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {value!r}")
    return quote(text, safe="!")


def _drive_path(value: Any, name: str) -> str:
    """Encode a drive path like /Documents/notes.md segment by segment."""
    segments = [s for s in str(value).split("/") if s]
    if any(s in (".", "..") for s in segments):
        raise ExecutionError(BAD_REQUEST, f"{name} must not contain . or .. segments")
    return "/".join(quote(s, safe="") for s in segments)


def _drive_link(graph, url: Any, name: str, params: dict) -> str:
    """Accept a paging link for the drive params address.

    Graph may answer a /me/drive request with links under /drives/{id}, so
    those are accepted when {id} is the signed-in user's own drive.
    """
    root = _drive_base(params)
    path = urlsplit(url.strip() if isinstance(url, str) else "").path.lower()
    if root == "/me/drive" and path.startswith("/v1.0/drives/"):
        drive = graph.get("/me/drive", params={"$select": "id"})
        root = f"/drives/{_segment(drive.get('id') or '', 'drive_id')}"
    return _graph_link(url, name, root)


def _graph_link(url: Any, name: str, root: str) -> str:
    """Accept only an https Graph URL under ``root``, as returned in a prior response."""
    text = url.strip() if isinstance(url, str) else ""
    parts = urlsplit(text)
    try:
        port = parts.port
    except ValueError:
        port = -1
    path = parts.path.lower()
    decoded = unquote(path)
    prefix = unquote(f"/v1.0{root}").lower()
    if (
        parts.scheme != "https"
        or (parts.hostname or "").lower() != GRAPH_HOST
        or port not in (None, 443)
        or _LINK_UNSAFE.search(path)
        or any(seg in (".", "..") for seg in path.split("/"))
        or not (decoded == prefix or decoded.startswith(prefix + "/"))
    ):
        raise ExecutionError(
            BAD_REQUEST,
            f"{name} must be an https://{GRAPH_HOST}/v1.0{root} URL "
            "from a prior response",
        )
    return text
