"""Google Drive provider adapter — pure business logic.

Capability map (Drive API v3):
    google_drive.list_files       -> GET files (with q filter)
    google_drive.get_file         -> GET files/{id}
    google_drive.create_folder    -> POST files
    google_drive.upload_small     -> POST upload/files (multipart)  <=5MB
    google_drive.download         -> GET files/{id}?alt=media OR export for Workspace docs
    google_drive.delete_file      -> DELETE files/{id}
    google_drive.move_file        -> PATCH files/{id} (with addParents/removeParents)
    google_drive.share            -> POST files/{id}/permissions
    google_drive.start_changes    -> GET changes/startPageToken
    google_drive.list_changes     -> GET changes (incremental sync)
    google_drive.create_file      -> POST files (metadata only)
    google_drive.create_shortcut  -> POST files (shortcut MIME)
    google_drive.copy_file        -> POST files/{id}/copy
    google_drive.update_file      -> PATCH files/{id}
    google_drive.update_file_content -> PATCH upload/files/{id} (multipart)
    google_drive.trash_file / untrash_file -> PATCH files/{id} {trashed}
    google_drive.empty_trash      -> DELETE files/trash
    google_drive.generate_ids     -> GET files/generateIds
    google_drive.list_labels      -> GET files/{id}/listLabels
    google_drive.modify_labels    -> POST files/{id}/modifyLabels
    google_drive.start_download   -> POST files/{id}/download (long-running)
    google_drive.get_operation    -> GET operations/{name}
    google_drive.list_drives / get_drive -> GET drives, drives/{id}
    google_drive.create_drive     -> POST drives?requestId=
    google_drive.update_drive     -> PATCH drives/{id}
    google_drive.delete_drive     -> DELETE drives/{id}
    google_drive.hide_drive / unhide_drive -> POST drives/{id}/hide|unhide
    google_drive.get_about        -> GET about
    google_drive.list_apps / get_app -> GET apps, apps/{id}
    google_drive.list_permissions / get_permission -> GET files/{id}/permissions[/{pid}]
    google_drive.update_permission / delete_permission -> PATCH|DELETE .../{pid}
    google_drive.*_access_proposal(s) -> files/{id}/accessproposals[/{pid}[:resolve]]
    google_drive.*_approval(s)    -> files/{id}/approvals[/{aid}[:verb]], approvals:start
    google_drive.*_comment(s)     -> files/{id}/comments[/{cid}]
    google_drive.*_reply/replies  -> files/{id}/comments/{cid}/replies[/{rid}]
    google_drive.*_revision(s)    -> files/{id}/revisions[/{rid}] (download: alt=media)
    google_drive.create_update_session -> PATCH upload/files/{id} (resumable)
    google_drive.watch_changes    -> POST changes/watch
    google_drive.watch_file       -> POST files/{id}/watch
    google_drive.stop_channel     -> POST channels/stop
"""

import base64
import json
import os
import uuid
from typing import Any, Optional
from urllib.parse import quote, unquote, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    UPSTREAM_ERROR,
    probe_verify,
    scrub,
)
from constellation_connector.google import build_oauth_client

DRIVE_BASE = "https://www.googleapis.com/drive/v3"
UPLOAD_BASE = "https://www.googleapis.com/upload/drive/v3"
SMALL_UPLOAD_LIMIT = 5 * 1024 * 1024  # 5 MiB

SHORTCUT_MIME = "application/vnd.google-apps.shortcut"

LABEL_FIELD_SETTERS = (
    ("set_text_values", "setTextValues"),
    ("set_integer_values", "setIntegerValues"),
    ("set_date_values", "setDateValues"),
    ("set_selection_values", "setSelectionValues"),
    ("set_user_values", "setUserValues"),
)

DRIVE_FIELDS = "id,name,createdTime,hidden,colorRgb,themeId,orgUnitId,restrictions"

DRIVE_RESTRICTIONS = (
    ("admin_managed_restrictions", "adminManagedRestrictions"),
    ("copy_requires_writer_permission", "copyRequiresWriterPermission"),
    ("domain_users_only", "domainUsersOnly"),
    ("drive_members_only", "driveMembersOnly"),
    (
        "sharing_folders_requires_organizer_permission",
        "sharingFoldersRequiresOrganizerPermission",
    ),
)

ABOUT_FIELDS = (
    "user(displayName,emailAddress,permissionId),storageQuota,maxUploadSize,"
    "canCreateDrives,importFormats,exportFormats,folderColorPalette,driveThemes"
)

PERMISSION_FIELDS = (
    "id,type,role,emailAddress,domain,displayName,expirationTime,"
    "allowFileDiscovery,deleted,pendingOwner,view,permissionDetails"
)

REPLY_FIELDS = (
    "id,content,htmlContent,createdTime,modifiedTime,"
    "author(displayName,emailAddress),deleted,action"
)
COMMENT_FIELDS = (
    "id,content,htmlContent,createdTime,modifiedTime,"
    "author(displayName,emailAddress),resolved,deleted,anchor,quotedFileContent,"
    f"replies({REPLY_FIELDS})"
)

REVISION_FIELDS = (
    "id,mimeType,modifiedTime,lastModifyingUser(displayName,emailAddress),"
    "originalFilename,size,md5Checksum,keepForever,published,publishAuto,"
    "publishedOutsideDomain,publishedLink,exportLinks"
)

REVISION_FLAGS = (
    ("keep_forever", "keepForever"),
    ("published", "published"),
    ("publish_auto", "publishAuto"),
    ("published_outside_domain", "publishedOutsideDomain"),
)

DEFAULT_FILE_FIELDS = (
    "id,name,mimeType,parents,size,createdTime,modifiedTime,webViewLink,"
    "webContentLink,owners(emailAddress,displayName),shared,trashed,md5Checksum,"
    "iconLink,thumbnailLink"
)

# MIME types for native Workspace files. These can't be downloaded directly;
# they must be exported via files.export with a target MIME.
WORKSPACE_MIME_PREFIX = "application/vnd.google-apps."
DEFAULT_EXPORT_MIME = {
    "application/vnd.google-apps.document": "application/pdf",
    "application/vnd.google-apps.spreadsheet": "application/pdf",
    "application/vnd.google-apps.presentation": "application/pdf",
    "application/vnd.google-apps.drawing": "image/png",
}

UPDATED_FILE_FIELDS = (
    f"{DEFAULT_FILE_FIELDS},description,starred,contentRestrictions,"
    "downloadRestrictions,inheritedPermissionsDisabled"
)

NEW_FILE_FIELDS = (
    ("reserved_id", "id"),
    ("description", "description"),
    ("folder_color_rgb", "folderColorRgb"),
    ("properties", "properties"),
    ("app_properties", "appProperties"),
)

WRITE_FLAGS = (
    ("keep_revision_forever", "keepRevisionForever"),
    ("use_content_as_indexable_text", "useContentAsIndexableText"),
    ("ignore_default_visibility", "ignoreDefaultVisibility"),
)

CHANGE_FLAGS = (
    ("include_corpus_removals", "includeCorpusRemovals"),
    ("restrict_to_my_drive", "restrictToMyDrive"),
)

DOWNLOAD_RESTRICTIONS = (
    ("download_restricted_for_readers", "restrictedForReaders"),
    ("download_restricted_for_writers", "restrictedForWriters"),
)


class GoogleDriveAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("GOOGLE_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("GOOGLE_CLIENT_SECRET")
        # Factory is overridable by tests so they can inject a fake session.
        self._http_factory = lambda session=None: HTTPClient(
            base_url=DRIVE_BASE, session=session
        )
        self._upload_http_factory = lambda session=None: HTTPClient(
            base_url=UPLOAD_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "google_drive.get_about", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "google_drive.list_files": self._list_files,
            "google_drive.get_file": self._get_file,
            "google_drive.create_folder": self._create_folder,
            "google_drive.upload_small": self._upload_small,
            "google_drive.create_upload_session": self._create_upload_session,
            "google_drive.upload_chunk": self._upload_chunk,
            "google_drive.create_update_session": self._create_update_session,
            "google_drive.download": self._download,
            "google_drive.delete_file": self._delete_file,
            "google_drive.move_file": self._move_file,
            "google_drive.share": self._share,
            "google_drive.start_changes": self._start_changes,
            "google_drive.list_changes": self._list_changes,
            "google_drive.create_file": self._create_file,
            "google_drive.create_shortcut": self._create_shortcut,
            "google_drive.copy_file": self._copy_file,
            "google_drive.update_file": self._update_file,
            "google_drive.update_file_content": self._update_file_content,
            "google_drive.trash_file": self._trash_file,
            "google_drive.untrash_file": self._untrash_file,
            "google_drive.empty_trash": self._empty_trash,
            "google_drive.generate_ids": self._generate_ids,
            "google_drive.list_labels": self._list_labels,
            "google_drive.modify_labels": self._modify_labels,
            "google_drive.start_download": self._start_download,
            "google_drive.get_operation": self._get_operation,
            "google_drive.list_drives": self._list_drives,
            "google_drive.get_drive": self._get_drive,
            "google_drive.create_drive": self._create_drive,
            "google_drive.update_drive": self._update_drive,
            "google_drive.delete_drive": self._delete_drive,
            "google_drive.hide_drive": self._hide_drive,
            "google_drive.unhide_drive": self._unhide_drive,
            "google_drive.get_about": self._get_about,
            "google_drive.list_apps": self._list_apps,
            "google_drive.get_app": self._get_app,
            "google_drive.list_permissions": self._list_permissions,
            "google_drive.get_permission": self._get_permission,
            "google_drive.update_permission": self._update_permission,
            "google_drive.delete_permission": self._delete_permission,
            "google_drive.list_access_proposals": self._list_access_proposals,
            "google_drive.get_access_proposal": self._get_access_proposal,
            "google_drive.resolve_access_proposal": self._resolve_access_proposal,
            "google_drive.list_approvals": self._list_approvals,
            "google_drive.get_approval": self._get_approval,
            "google_drive.start_approval": self._start_approval,
            "google_drive.approve_approval": self._approve_approval,
            "google_drive.decline_approval": self._decline_approval,
            "google_drive.cancel_approval": self._cancel_approval,
            "google_drive.comment_on_approval": self._comment_on_approval,
            "google_drive.reassign_approval": self._reassign_approval,
            "google_drive.list_comments": self._list_comments,
            "google_drive.get_comment": self._get_comment,
            "google_drive.create_comment": self._create_comment,
            "google_drive.update_comment": self._update_comment,
            "google_drive.delete_comment": self._delete_comment,
            "google_drive.list_replies": self._list_replies,
            "google_drive.get_reply": self._get_reply,
            "google_drive.create_reply": self._create_reply,
            "google_drive.update_reply": self._update_reply,
            "google_drive.delete_reply": self._delete_reply,
            "google_drive.list_revisions": self._list_revisions,
            "google_drive.get_revision": self._get_revision,
            "google_drive.update_revision": self._update_revision,
            "google_drive.delete_revision": self._delete_revision,
            "google_drive.download_revision": self._download_revision,
            "google_drive.watch_changes": self._watch_changes,
            "google_drive.watch_file": self._watch_file,
            "google_drive.stop_channel": self._stop_channel,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Helpers --------------------------------------------------------------

    def _http(self, credentials: dict, session=None) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        http = self._http_factory(session=session) if session else self._http_factory()
        return http, oauth.auth_header()

    def _upload_http(self, credentials: dict, session=None) -> tuple[HTTPClient, dict]:
        oauth = build_oauth_client(
            credentials, client_id=self.client_id, client_secret=self.client_secret
        )
        http = (
            self._upload_http_factory(session=session)
            if session
            else self._upload_http_factory()
        )
        return http, oauth.auth_header()

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        params: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> dict:
        """Issue one Drive API call and return its JSON body ({} when empty)."""
        http, auth = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": dict(auth)}
        if params:
            kwargs["params"] = params
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"]["Content-Type"] = "application/json"
        resp = http.request(method, path, **kwargs)
        if not resp.content:
            return {}
        return resp.json()

    # -- Listing --------------------------------------------------------------

    def _list_files(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        fields = _file_fields(params, params.get("fields"))
        query: dict[str, str] = {
            "fields": f"nextPageToken, files({fields})",
            "pageSize": str(_clamp(params.get("page_size", 50), 1, 1000)),
            **_label_query(params),
        }
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("order_by"):
            query["orderBy"] = params["order_by"]
        if params.get("spaces"):
            query["spaces"] = params["spaces"]
        query.update(_all_drives_query(params))

        resp = http.get_json("/files", params=query, headers=auth)
        return {
            "files": [_strip_file(f) for f in resp.get("files", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        http, auth = self._http(credentials)
        query = {
            "fields": _file_fields(params, params.get("fields")),
            "supportsAllDrives": "true",
            **_label_query(params),
        }
        resp = http.get_json(f"/files/{_seg(file_id)}", params=query, headers=auth)
        return {"file": _strip_file(resp)}

    # -- Mutations ------------------------------------------------------------

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        http, auth = self._http(credentials)
        body = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if params.get("parent_id"):
            body["parents"] = [params["parent_id"]]
        body.update(_new_file_fields(params))
        resp = http.post(
            "/files",
            json=body,
            params=_file_query(),
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"file": _strip_file(resp)}

    def _upload_small(self, params: dict, credentials: dict) -> dict:
        """Multipart upload up to 5 MiB."""
        name = _required(params, "name")
        data = _decode_b64(_required(params, "content_b64"))
        if len(data) > SMALL_UPLOAD_LIMIT:
            raise ExecutionError(
                BAD_REQUEST,
                f"upload_small payload {len(data)} bytes exceeds {SMALL_UPLOAD_LIMIT}; "
                f"resumable upload not yet implemented",
            )

        metadata = _upload_metadata(params, name)
        content_type = params.get("mime_type", "application/octet-stream")
        body_bytes, multipart_type = _multipart_related(metadata, content_type, data)

        http, auth = self._upload_http(credentials)
        resp = http.post(
            "/files",
            params={
                "uploadType": "multipart",
                **_file_query(),
                **_write_query(params),
            },
            data=body_bytes,
            headers={**auth, "Content-Type": multipart_type},
        )
        try:
            file = resp.json()
        except Exception as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"upload returned non-JSON: {e}"
            ) from e
        return {"file": _strip_file(file)}

    # -- Resumable upload (>5 MiB) -------------------------------------------

    def _create_upload_session(self, params: dict, credentials: dict) -> dict:
        """Open a resumable upload session.

        Returns an absolute ``upload_url`` from the response's ``Location``
        header. Subsequent upload_chunk calls PUT chunks to that URL.
        """
        name = _required(params, "name")
        total_size = int(_required(params, "total_size"))
        mime_type = params.get("mime_type", "application/octet-stream")
        metadata = _upload_metadata(params, name)
        upload_url = self._open_resumable(
            "POST",
            "/files",
            metadata,
            total_size,
            mime_type,
            credentials,
            _write_query(params),
        )
        return {
            "upload_url": upload_url,
            "total_size": total_size,
            "mime_type": mime_type,
        }

    def _create_update_session(self, params: dict, credentials: dict) -> dict:
        """Open a resumable upload that replaces an existing file's content."""
        file_id = _required(params, "file_id")
        total_size = int(_required(params, "total_size"))
        mime_type = params.get("mime_type", "application/octet-stream")
        metadata = {"mimeType": params["mime_type"]} if params.get("mime_type") else {}
        upload_url = self._open_resumable(
            "PATCH",
            f"/files/{_seg(file_id)}",
            metadata,
            total_size,
            mime_type,
            credentials,
            _write_query(params),
        )
        return {
            "upload_url": upload_url,
            "file_id": file_id,
            "total_size": total_size,
            "mime_type": mime_type,
        }

    def _open_resumable(
        self,
        method: str,
        path: str,
        metadata: dict,
        total_size: int,
        mime_type: str,
        credentials: dict,
        extra_query: Optional[dict] = None,
    ) -> str:
        http, auth = self._upload_http(credentials)
        resp = http.request(
            method,
            path,
            params={
                "uploadType": "resumable",
                "supportsAllDrives": "true",
                **(extra_query or {}),
            },
            json=metadata,
            headers={
                **auth,
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Type": mime_type,
                "X-Upload-Content-Length": str(total_size),
            },
        )
        upload_url = resp.headers.get("Location") or resp.headers.get("location")
        if not upload_url:
            raise ExecutionError(
                UPSTREAM_ERROR, "upload session response missing Location header"
            )
        return upload_url

    def _upload_chunk(self, params: dict, credentials: dict) -> dict:
        """Upload one chunk to a resumable session.

        Returns:
          - ``{"uploading": True, "bytes_received": N}`` (308 Resume Incomplete).
          - ``{"uploading": False, "file": {...}}`` (200/201 on final chunk).

        Non-final chunks must be a multiple of 256 KiB per Google's spec.
        """
        upload_url = _upload_session_url(_required(params, "upload_url"))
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
        if not is_final and (len(data) % 262144) != 0:
            raise ExecutionError(
                BAD_REQUEST,
                f"non-final chunk size {len(data)} must be a multiple of 262144 bytes (256 KiB)",
            )

        http, _ = self._upload_http(credentials)
        # The resumable upload URL is pre-authorized; bearer auth isn't required
        # (Google actually rejects duplicate Authorization headers on some paths).
        resp = http.request(
            "PUT",
            upload_url,
            data=data,
            headers={
                "Content-Length": str(len(data)),
                "Content-Range": f"bytes {start}-{end}/{total}",
            },
            extra_ok_statuses={308},
        )

        if resp.status_code == 308:
            # Range header gives the bytes the server has received, e.g. "0-524287".
            received = 0
            range_header = resp.headers.get("Range") or resp.headers.get("range")
            if range_header and range_header.startswith("bytes="):
                try:
                    received = int(range_header.split("-")[1]) + 1
                except (ValueError, IndexError):
                    pass
            return {"uploading": True, "bytes_received": received}

        if resp.status_code in (200, 201):
            try:
                file = resp.json()
            except Exception as e:
                raise ExecutionError(
                    UPSTREAM_ERROR, f"final chunk returned non-JSON: {e}"
                ) from e
            return {"uploading": False, "file": _strip_file(file)}

        raise ExecutionError(
            UPSTREAM_ERROR, f"unexpected upload_chunk status {resp.status_code}"
        )

    def _download(self, params: dict, credentials: dict) -> dict:
        """Download a file. For native Workspace files (Docs/Sheets/Slides),
        callers must supply an ``export_mime_type`` — defaults are provided."""
        file_id = _required(params, "file_id")
        http, auth = self._http(credentials)

        # First fetch metadata to know whether it's a Workspace file.
        meta = http.get_json(
            f"/files/{_seg(file_id)}",
            params={"fields": "id,name,mimeType,size", "supportsAllDrives": "true"},
            headers=auth,
        )
        source_mime = meta.get("mimeType", "")
        is_workspace = source_mime.startswith(WORKSPACE_MIME_PREFIX)

        if is_workspace:
            export_mime = (
                params.get("export_mime_type")
                or DEFAULT_EXPORT_MIME.get(source_mime)
                or "application/pdf"
            )
            resp = http.get(
                f"/files/{_seg(file_id)}/export",
                params={"mimeType": export_mime},
                headers=auth,
            )
            content_type = export_mime
        else:
            resp = http.get(
                f"/files/{_seg(file_id)}",
                params={
                    "alt": "media",
                    "supportsAllDrives": "true",
                    **_abuse_query(params),
                },
                headers=auth,
            )
            content_type = resp.headers.get("Content-Type") or source_mime

        return {
            "file_id": file_id,
            "name": meta.get("name"),
            "source_mime_type": source_mime,
            "content_type": content_type,
            "size": int(resp.headers.get("Content-Length") or len(resp.content)),
            "content_b64": base64.b64encode(resp.content).decode("ascii"),
        }

    def _delete_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        http, auth = self._http(credentials)
        http.delete(
            f"/files/{_seg(file_id)}",
            params={"supportsAllDrives": "true"},
            headers=auth,
        )
        return {"deleted": True, "file_id": file_id}

    def _move_file(self, params: dict, credentials: dict) -> dict:
        """Move and/or rename a file.

        Supply ``new_name`` to rename, ``parent_id`` (target) and optionally
        ``current_parent_id`` (source — defaults to all current parents) to move.
        """
        file_id = _required(params, "file_id")
        body: dict = {}
        if params.get("new_name"):
            body["name"] = params["new_name"]
        query: dict[str, str] = _file_query()
        if params.get("parent_id"):
            query["addParents"] = params["parent_id"]
        if params.get("current_parent_id"):
            query["removeParents"] = params["current_parent_id"]
        if not body and "addParents" not in query:
            raise ExecutionError(
                BAD_REQUEST,
                "move_file requires at least new_name or parent_id",
            )

        http, auth = self._http(credentials)
        resp = http.patch(
            f"/files/{_seg(file_id)}",
            json=body if body else {},
            params=query,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {"file": _strip_file(resp)}

    def _share(self, params: dict, credentials: dict) -> dict:
        """Add a permission to a file (sharing).

        type: 'user' | 'group' | 'domain' | 'anyone'
        role: 'reader' | 'commenter' | 'writer' | 'fileOrganizer' | 'organizer' | 'owner'
        """
        file_id = _required(params, "file_id")
        type_ = _required(params, "type")
        role = _required(params, "role")
        body: dict = {"type": type_, "role": role}
        if type_ in ("user", "group"):
            body["emailAddress"] = _required(params, "email_address")
        if type_ == "domain":
            body["domain"] = _required(params, "domain")
        if params.get("allow_file_discovery") is not None:
            body["allowFileDiscovery"] = bool(params["allow_file_discovery"])
        if params.get("expiration_time"):
            body["expirationTime"] = params["expiration_time"]

        http, auth = self._http(credentials)
        query = {
            "fields": "id,type,role,emailAddress,domain,displayName,expirationTime",
            "supportsAllDrives": "true",
            **_admin_query(params),
        }
        transfer = bool(params.get("transfer_ownership")) and role == "owner"
        # Drive refuses ownership transfers that turn the notification off.
        notify = transfer or bool(params.get("send_notification_email"))
        if params.get("email_message") and not notify:
            raise ExecutionError(
                BAD_REQUEST, "email_message requires send_notification_email"
            )
        # Drive only accepts sendNotificationEmail for user and group grants;
        # default to quiet sharing for those.
        if type_ in ("user", "group"):
            query["sendNotificationEmail"] = "true" if notify else "false"
        if params.get("email_message"):
            query["emailMessage"] = params["email_message"]
        if transfer:
            query["transferOwnership"] = "true"
            if params.get("move_to_new_owners_root"):
                query["moveToNewOwnersRoot"] = "true"
        resp = http.post(
            f"/files/{_seg(file_id)}/permissions",
            json=body,
            params=query,
            headers={**auth, "Content-Type": "application/json"},
        ).json()
        return {
            "permission_id": resp.get("id"),
            "type": resp.get("type"),
            "role": resp.get("role"),
            "email_address": resp.get("emailAddress"),
            "domain": resp.get("domain"),
            "display_name": resp.get("displayName"),
            "expiration_time": resp.get("expirationTime"),
        }

    # -- Change tracking ------------------------------------------------------

    def _start_changes(self, params: dict, credentials: dict) -> dict:
        """Get a startPageToken for a future changes.list call."""
        http, auth = self._http(credentials)
        query = {}
        if params.get("drive_id"):
            query = {"driveId": params["drive_id"], "supportsAllDrives": "true"}
        resp = http.get_json("/changes/startPageToken", params=query, headers=auth)
        return {"start_page_token": resp.get("startPageToken")}

    def _list_changes(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        query = {
            "fields": "newStartPageToken,nextPageToken,changes(fileId,removed,changeType,time,file("
            + _file_fields(params)
            + "))",
            "pageSize": str(_clamp(params.get("page_size", 100), 1, 1000)),
            "includeRemoved": "true",
            **_changes_query(params),
        }
        resp = http.get_json("/changes", params=query, headers=auth)
        return {
            "changes": [
                {
                    "file_id": c.get("fileId"),
                    "change_type": c.get("changeType"),
                    "time": c.get("time"),
                    "removed": c.get("removed", False),
                    "file": _strip_file(c["file"]) if c.get("file") else None,
                }
                for c in resp.get("changes", [])
            ],
            "next_page_token": resp.get("nextPageToken"),
            "new_start_page_token": resp.get("newStartPageToken"),
        }

    # -- Files ----------------------------------------------------------------

    def _create_file(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {"name": _required(params, "name")}
        if params.get("mime_type"):
            body["mimeType"] = params["mime_type"]
        if params.get("parent_id"):
            body["parents"] = [params["parent_id"]]
        body.update(_new_file_fields(params))
        query = {**_file_query(), **_write_query(params)}
        resp = self._send("POST", "/files", credentials, params=query, body=body)
        return {"file": _strip_file(resp)}

    def _create_shortcut(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "name": _required(params, "name"),
            "mimeType": SHORTCUT_MIME,
            "shortcutDetails": {"targetId": _required(params, "target_id")},
        }
        if params.get("parent_id"):
            body["parents"] = [params["parent_id"]]
        body.update(_new_file_fields(params))
        resp = self._send(
            "POST", "/files", credentials, params=_file_query(), body=body
        )
        return {"file": _strip_file(resp)}

    def _copy_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        body: dict[str, Any] = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("parent_id"):
            body["parents"] = [params["parent_id"]]
        if params.get("convert_to_mime_type"):
            body["mimeType"] = params["convert_to_mime_type"]
        body.update(_new_file_fields(params))
        query = {**_file_query(), **_write_query(params)}
        if params.get("copy_comments"):
            query["copyComments"] = "true"
        resp = self._send(
            "POST",
            f"/files/{_seg(file_id)}/copy",
            credentials,
            params=query,
            body=body,
        )
        return {"file": _strip_file(resp)}

    def _update_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        body: dict[str, Any] = {}
        for param, field in (
            ("name", "name"),
            ("description", "description"),
            ("folder_color_rgb", "folderColorRgb"),
            ("properties", "properties"),
            ("app_properties", "appProperties"),
        ):
            if params.get(param) not in (None, ""):
                body[field] = params[param]
        for param, field in (
            ("starred", "starred"),
            ("writers_can_share", "writersCanShare"),
            ("copy_requires_writer_permission", "copyRequiresWriterPermission"),
            ("inherited_permissions_disabled", "inheritedPermissionsDisabled"),
        ):
            if params.get(param) is not None:
                body[field] = bool(params[param])
        read_only = params.get("content_read_only")
        if read_only is not None:
            restriction: dict[str, Any] = {"readOnly": bool(read_only)}
            if read_only and params.get("content_restriction_reason"):
                restriction["reason"] = params["content_restriction_reason"]
            body["contentRestrictions"] = [restriction]
        elif params.get("content_restriction_reason"):
            raise ExecutionError(
                BAD_REQUEST, "content_restriction_reason requires content_read_only"
            )
        download = _download_restriction(params)
        if download:
            body["downloadRestrictions"] = {"itemDownloadRestriction": download}
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_file requires at least one field to change"
            )
        resp = self._send(
            "PATCH",
            f"/files/{_seg(file_id)}",
            credentials,
            params={**_file_query(), "fields": UPDATED_FILE_FIELDS},
            body=body,
        )
        return {"file": _strip_file(resp)}

    def _update_file_content(self, params: dict, credentials: dict) -> dict:
        """Replace a file's bytes with a multipart upload of up to 5 MiB."""
        file_id = _required(params, "file_id")
        data = _decode_b64(_required(params, "content_b64"))
        if len(data) > SMALL_UPLOAD_LIMIT:
            raise ExecutionError(
                BAD_REQUEST,
                f"update_file_content payload {len(data)} bytes exceeds "
                f"{SMALL_UPLOAD_LIMIT}",
            )
        metadata: dict[str, Any] = {}
        if params.get("mime_type"):
            metadata["mimeType"] = params["mime_type"]
        content_type = params.get("mime_type") or "application/octet-stream"
        body_bytes, multipart_type = _multipart_related(metadata, content_type, data)
        query = {**_file_query(), "uploadType": "multipart", **_write_query(params)}

        http, auth = self._upload_http(credentials)
        resp = http.patch(
            f"/files/{_seg(file_id)}",
            params=query,
            data=body_bytes,
            headers={**auth, "Content-Type": multipart_type},
        )
        try:
            file = resp.json()
        except Exception as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"update_file_content returned non-JSON: {e}"
            ) from e
        return {"file": _strip_file(file)}

    def _trash_file(self, params: dict, credentials: dict) -> dict:
        return self._set_trashed(params, credentials, True)

    def _untrash_file(self, params: dict, credentials: dict) -> dict:
        return self._set_trashed(params, credentials, False)

    def _set_trashed(self, params: dict, credentials: dict, trashed: bool) -> dict:
        file_id = _required(params, "file_id")
        resp = self._send(
            "PATCH",
            f"/files/{_seg(file_id)}",
            credentials,
            params=_file_query(),
            body={"trashed": trashed},
        )
        return {"file": _strip_file(resp)}

    def _empty_trash(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("drive_id"):
            query["driveId"] = params["drive_id"]
        self._send("DELETE", "/files/trash", credentials, params=query)
        return {"emptied": True, "drive_id": params.get("drive_id")}

    def _generate_ids(self, params: dict, credentials: dict) -> dict:
        query = {"count": str(_clamp(params.get("count", 10), 1, 1000))}
        if params.get("space"):
            query["space"] = params["space"]
        if params.get("type"):
            query["type"] = params["type"]
        resp = self._send("GET", "/files/generateIds", credentials, params=query)
        return {"ids": list(resp.get("ids") or []), "space": resp.get("space")}

    def _list_labels(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {"maxResults": str(_clamp(params.get("page_size", 100), 1, 100))}
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/listLabels", credentials, params=query
        )
        return {
            "labels": [_strip_label(lbl) for lbl in resp.get("labels", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _modify_labels(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        modifications = _required(params, "label_modifications")
        if not isinstance(modifications, list):
            raise ExecutionError(BAD_REQUEST, "label_modifications must be a list")
        body = {"labelModifications": [_label_modification(m) for m in modifications]}
        resp = self._send(
            "POST", f"/files/{_seg(file_id)}/modifyLabels", credentials, body=body
        )
        return {
            "modified_labels": [
                _strip_label(lbl) for lbl in resp.get("modifiedLabels", [])
            ]
        }

    def _start_download(self, params: dict, credentials: dict) -> dict:
        """Start a files.download long-running operation; poll get_operation."""
        file_id = _required(params, "file_id")
        query = {}
        if params.get("mime_type"):
            query["mimeType"] = params["mime_type"]
        if params.get("revision_id"):
            query["revisionId"] = params["revision_id"]
        resp = self._send(
            "POST", f"/files/{_seg(file_id)}/download", credentials, params=query
        )
        return {"operation": _strip_operation(resp)}

    def _get_operation(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        resp = self._send("GET", f"/operations/{_seg(name)}", credentials)
        return {"operation": _strip_operation(resp)}

    # -- Shared drives --------------------------------------------------------

    def _list_drives(self, params: dict, credentials: dict) -> dict:
        query = {
            "fields": f"nextPageToken,drives({DRIVE_FIELDS})",
            "pageSize": str(_clamp(params.get("page_size", 50), 1, 100)),
        }
        if params.get("q"):
            query["q"] = params["q"]
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        query.update(_admin_query(params))
        resp = self._send("GET", "/drives", credentials, params=query)
        return {
            "drives": [_strip_drive(d) for d in resp.get("drives", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_drive(self, params: dict, credentials: dict) -> dict:
        drive_id = _required(params, "drive_id")
        query = {"fields": DRIVE_FIELDS, **_admin_query(params)}
        resp = self._send("GET", f"/drives/{_seg(drive_id)}", credentials, params=query)
        return {"drive": _strip_drive(resp)}

    def _create_drive(self, params: dict, credentials: dict) -> dict:
        """Create a shared drive. request_id makes retries return the same drive."""
        body = {"name": _required(params, "name")}
        if params.get("theme_id"):
            body["themeId"] = params["theme_id"]
        query = {"requestId": _required(params, "request_id"), "fields": DRIVE_FIELDS}
        resp = self._send("POST", "/drives", credentials, params=query, body=body)
        return {"drive": _strip_drive(resp)}

    def _update_drive(self, params: dict, credentials: dict) -> dict:
        drive_id = _required(params, "drive_id")
        if params.get("color_rgb") and params.get("theme_id"):
            raise ExecutionError(BAD_REQUEST, "set color_rgb or theme_id, not both")
        body = _drive_body(params)
        if params.get("name"):
            body["name"] = params["name"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_drive requires at least one field to change"
            )
        query = {"fields": DRIVE_FIELDS, **_admin_query(params)}
        resp = self._send(
            "PATCH", f"/drives/{_seg(drive_id)}", credentials, params=query, body=body
        )
        return {"drive": _strip_drive(resp)}

    def _delete_drive(self, params: dict, credentials: dict) -> dict:
        drive_id = _required(params, "drive_id")
        query = _admin_query(params)
        if params.get("allow_item_deletion"):
            if not query:
                raise ExecutionError(
                    BAD_REQUEST, "allow_item_deletion requires use_domain_admin_access"
                )
            query["allowItemDeletion"] = "true"
        self._send("DELETE", f"/drives/{_seg(drive_id)}", credentials, params=query)
        return {"deleted": True, "drive_id": drive_id}

    def _hide_drive(self, params: dict, credentials: dict) -> dict:
        drive_id = _required(params, "drive_id")
        resp = self._send("POST", f"/drives/{_seg(drive_id)}/hide", credentials)
        return {"drive": _strip_drive(resp)}

    def _unhide_drive(self, params: dict, credentials: dict) -> dict:
        drive_id = _required(params, "drive_id")
        resp = self._send("POST", f"/drives/{_seg(drive_id)}/unhide", credentials)
        return {"drive": _strip_drive(resp)}

    # -- Account and apps -----------------------------------------------------

    def _get_about(self, params: dict, credentials: dict) -> dict:
        resp = self._send("GET", "/about", credentials, params={"fields": ABOUT_FIELDS})
        user = resp.get("user") or {}
        quota = resp.get("storageQuota") or {}
        return {
            "user": {
                **_strip_user(user),
                "permission_id": user.get("permissionId"),
            },
            "storage_quota": {
                "limit": _int_or_none(quota.get("limit")),
                "usage": _int_or_none(quota.get("usage")),
                "usage_in_drive": _int_or_none(quota.get("usageInDrive")),
                "usage_in_drive_trash": _int_or_none(quota.get("usageInDriveTrash")),
            },
            "max_upload_size": _int_or_none(resp.get("maxUploadSize")),
            "can_create_drives": resp.get("canCreateDrives"),
            "import_formats": resp.get("importFormats") or {},
            "export_formats": resp.get("exportFormats") or {},
            "folder_color_palette": list(resp.get("folderColorPalette") or []),
            "drive_themes": [
                {"id": t.get("id"), "color_rgb": t.get("colorRgb")}
                for t in resp.get("driveThemes") or []
            ],
        }

    def _list_apps(self, params: dict, credentials: dict) -> dict:
        query = {}
        for param, key in (
            ("file_extensions", "appFilterExtensions"),
            ("mime_types", "appFilterMimeTypes"),
            ("language_code", "languageCode"),
        ):
            if params.get(param):
                query[key] = params[param]
        resp = self._send("GET", "/apps", credentials, params=query)
        return {"apps": [_strip_app(a) for a in resp.get("items", [])]}

    def _get_app(self, params: dict, credentials: dict) -> dict:
        app_id = _required(params, "app_id")
        resp = self._send("GET", f"/apps/{_seg(app_id)}", credentials)
        return {"app": _strip_app(resp)}

    # -- Permissions ----------------------------------------------------------

    def _list_permissions(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {
            "fields": f"nextPageToken,permissions({PERMISSION_FIELDS})",
            "pageSize": str(_clamp(params.get("page_size", 100), 1, 100)),
            "supportsAllDrives": "true",
            **_admin_query(params),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("include_published_view"):
            query["includePermissionsForView"] = "published"
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/permissions", credentials, params=query
        )
        return {
            "permissions": [_strip_permission(p) for p in resp.get("permissions", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_permission(self, params: dict, credentials: dict) -> dict:
        path = _permission_path(params)
        query = {
            "fields": PERMISSION_FIELDS,
            "supportsAllDrives": "true",
            **_admin_query(params),
        }
        resp = self._send("GET", path, credentials, params=query)
        return {"permission": _strip_permission(resp)}

    def _update_permission(self, params: dict, credentials: dict) -> dict:
        path = _permission_path(params)
        body: dict[str, Any] = {}
        if params.get("role"):
            body["role"] = params["role"]
        if params.get("expiration_time"):
            body["expirationTime"] = params["expiration_time"]
        query = {
            "fields": PERMISSION_FIELDS,
            "supportsAllDrives": "true",
            **_admin_query(params),
        }
        if params.get("remove_expiration"):
            query["removeExpiration"] = "true"
        if not body and "removeExpiration" not in query:
            raise ExecutionError(
                BAD_REQUEST,
                "update_permission requires role, expiration_time or remove_expiration",
            )
        if params.get("transfer_ownership") and body.get("role") == "owner":
            query["transferOwnership"] = "true"
        resp = self._send("PATCH", path, credentials, params=query, body=body)
        return {"permission": _strip_permission(resp)}

    def _delete_permission(self, params: dict, credentials: dict) -> dict:
        path = _permission_path(params)
        query = {"supportsAllDrives": "true", **_admin_query(params)}
        self._send("DELETE", path, credentials, params=query)
        return {
            "deleted": True,
            "file_id": params["file_id"],
            "permission_id": params["permission_id"],
        }

    # -- Access proposals -----------------------------------------------------

    def _list_access_proposals(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {"pageSize": str(_clamp(params.get("page_size", 50), 1, 100))}
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/accessproposals", credentials, params=query
        )
        return {
            "access_proposals": [
                _strip_access_proposal(p) for p in resp.get("accessProposals", [])
            ],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_access_proposal(self, params: dict, credentials: dict) -> dict:
        resp = self._send("GET", _proposal_path(params), credentials)
        return {"access_proposal": _strip_access_proposal(resp)}

    def _resolve_access_proposal(self, params: dict, credentials: dict) -> dict:
        path = _proposal_path(params)
        action = _required(params, "action")
        body: dict[str, Any] = {"action": action}
        roles = params.get("roles") or []
        if not isinstance(roles, list):
            raise ExecutionError(BAD_REQUEST, "roles must be a list")
        if action == "ACCEPT":
            if not roles:
                raise ExecutionError(BAD_REQUEST, "ACCEPT requires at least one role")
            body["role"] = list(roles)
        if params.get("view"):
            body["view"] = params["view"]
        body["sendNotification"] = bool(params.get("send_notification"))
        self._send("POST", f"{path}:resolve", credentials, body=body)
        return {
            "resolved": True,
            "proposal_id": params["proposal_id"],
            "action": action,
        }

    # -- Approvals ------------------------------------------------------------

    def _list_approvals(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {
            "fields": "nextPageToken,items",
            "pageSize": str(_clamp(params.get("page_size", 100), 1, 100)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/approvals", credentials, params=query
        )
        return {
            "approvals": [_strip_approval(a) for a in resp.get("items", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_approval(self, params: dict, credentials: dict) -> dict:
        resp = self._send("GET", _approval_path(params), credentials)
        return {"approval": _strip_approval(resp)}

    def _start_approval(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        reviewers = _required(params, "reviewer_emails")
        if not isinstance(reviewers, list):
            raise ExecutionError(BAD_REQUEST, "reviewer_emails must be a list")
        body: dict[str, Any] = {"reviewerEmails": reviewers}
        if params.get("due_time"):
            body["dueTime"] = params["due_time"]
        if params.get("lock_file") is not None:
            body["lockFile"] = bool(params["lock_file"])
        if params.get("message"):
            body["message"] = params["message"]
        if params.get("file_content_change_behavior"):
            body["fileContentChangeBehavior"] = params["file_content_change_behavior"]
        resp = self._send(
            "POST", f"/files/{_seg(file_id)}/approvals:start", credentials, body=body
        )
        return {"approval": _strip_approval(resp)}

    def _approve_approval(self, params: dict, credentials: dict) -> dict:
        return self._approval_action(params, credentials, "approve")

    def _decline_approval(self, params: dict, credentials: dict) -> dict:
        return self._approval_action(params, credentials, "decline")

    def _cancel_approval(self, params: dict, credentials: dict) -> dict:
        return self._approval_action(params, credentials, "cancel")

    def _comment_on_approval(self, params: dict, credentials: dict) -> dict:
        _required(params, "message")
        return self._approval_action(params, credentials, "comment")

    def _approval_action(self, params: dict, credentials: dict, action: str) -> dict:
        path = _approval_path(params)
        body = {"message": params["message"]} if params.get("message") else {}
        resp = self._send("POST", f"{path}:{action}", credentials, body=body)
        return {"approval": _strip_approval(resp)}

    def _reassign_approval(self, params: dict, credentials: dict) -> dict:
        path = _approval_path(params)
        body: dict[str, Any] = {}
        for name in ("add_reviewer_emails", "replace_reviewers"):
            if params.get(name) and not isinstance(params[name], list):
                raise ExecutionError(BAD_REQUEST, f"{name} must be a list")
        if params.get("add_reviewer_emails"):
            body["addReviewers"] = [
                {"addedReviewerEmail": e} for e in params["add_reviewer_emails"]
            ]
        if params.get("replace_reviewers"):
            body["replaceReviewers"] = [
                {
                    "addedReviewerEmail": _required(r, "added_reviewer_email"),
                    "removedReviewerEmail": _required(r, "removed_reviewer_email"),
                }
                for r in params["replace_reviewers"]
            ]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "reassign_approval requires add_reviewer_emails or replace_reviewers",
            )
        if params.get("message"):
            body["message"] = params["message"]
        resp = self._send("POST", f"{path}:reassign", credentials, body=body)
        return {"approval": _strip_approval(resp)}

    # -- Comments and replies -------------------------------------------------

    def _list_comments(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {
            "fields": f"nextPageToken,comments({COMMENT_FIELDS})",
            "pageSize": str(_clamp(params.get("page_size", 20), 1, 100)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("include_deleted"):
            query["includeDeleted"] = "true"
        if params.get("start_modified_time"):
            query["startModifiedTime"] = params["start_modified_time"]
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/comments", credentials, params=query
        )
        return {
            "comments": [_strip_comment(c) for c in resp.get("comments", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_comment(self, params: dict, credentials: dict) -> dict:
        query = {"fields": COMMENT_FIELDS}
        if params.get("include_deleted"):
            query["includeDeleted"] = "true"
        resp = self._send("GET", _comment_path(params), credentials, params=query)
        return {"comment": _strip_comment(resp)}

    def _create_comment(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        body: dict[str, Any] = {"content": _required(params, "content")}
        if params.get("anchor"):
            body["anchor"] = params["anchor"]
        if params.get("quoted_text"):
            body["quotedFileContent"] = {
                "mimeType": "text/plain",
                "value": params["quoted_text"],
            }
        resp = self._send(
            "POST",
            f"/files/{_seg(file_id)}/comments",
            credentials,
            params={"fields": COMMENT_FIELDS},
            body=body,
        )
        return {"comment": _strip_comment(resp)}

    def _update_comment(self, params: dict, credentials: dict) -> dict:
        path = _comment_path(params)
        body = {"content": _required(params, "content")}
        resp = self._send(
            "PATCH", path, credentials, params={"fields": COMMENT_FIELDS}, body=body
        )
        return {"comment": _strip_comment(resp)}

    def _delete_comment(self, params: dict, credentials: dict) -> dict:
        self._send("DELETE", _comment_path(params), credentials)
        return {"deleted": True, "comment_id": params["comment_id"]}

    def _list_replies(self, params: dict, credentials: dict) -> dict:
        query = {
            "fields": f"nextPageToken,replies({REPLY_FIELDS})",
            "pageSize": str(_clamp(params.get("page_size", 20), 1, 100)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        if params.get("include_deleted"):
            query["includeDeleted"] = "true"
        resp = self._send(
            "GET", f"{_comment_path(params)}/replies", credentials, params=query
        )
        return {
            "replies": [_strip_reply(r) for r in resp.get("replies", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_reply(self, params: dict, credentials: dict) -> dict:
        query = {"fields": REPLY_FIELDS}
        if params.get("include_deleted"):
            query["includeDeleted"] = "true"
        resp = self._send("GET", _reply_path(params), credentials, params=query)
        return {"reply": _strip_reply(resp)}

    def _create_reply(self, params: dict, credentials: dict) -> dict:
        """Reply to a comment; action resolve/reopen changes the thread state."""
        path = f"{_comment_path(params)}/replies"
        body: dict[str, Any] = {}
        if params.get("content"):
            body["content"] = params["content"]
        if params.get("action"):
            body["action"] = params["action"]
        if not body:
            raise ExecutionError(BAD_REQUEST, "create_reply requires content or action")
        resp = self._send(
            "POST", path, credentials, params={"fields": REPLY_FIELDS}, body=body
        )
        return {"reply": _strip_reply(resp)}

    def _update_reply(self, params: dict, credentials: dict) -> dict:
        body = {"content": _required(params, "content")}
        resp = self._send(
            "PATCH",
            _reply_path(params),
            credentials,
            params={"fields": REPLY_FIELDS},
            body=body,
        )
        return {"reply": _strip_reply(resp)}

    def _delete_reply(self, params: dict, credentials: dict) -> dict:
        self._send("DELETE", _reply_path(params), credentials)
        return {"deleted": True, "reply_id": params["reply_id"]}

    # -- Revisions ------------------------------------------------------------

    def _list_revisions(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        query = {
            "fields": f"nextPageToken,revisions({REVISION_FIELDS})",
            "pageSize": str(_clamp(params.get("page_size", 200), 1, 1000)),
        }
        if params.get("page_token"):
            query["pageToken"] = params["page_token"]
        resp = self._send(
            "GET", f"/files/{_seg(file_id)}/revisions", credentials, params=query
        )
        return {
            "revisions": [_strip_revision(r) for r in resp.get("revisions", [])],
            "next_page_token": resp.get("nextPageToken"),
        }

    def _get_revision(self, params: dict, credentials: dict) -> dict:
        resp = self._send(
            "GET",
            _revision_path(params),
            credentials,
            params={"fields": REVISION_FIELDS},
        )
        return {"revision": _strip_revision(resp)}

    def _update_revision(self, params: dict, credentials: dict) -> dict:
        body = {
            key: bool(params[param])
            for param, key in REVISION_FLAGS
            if params.get(param) is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_revision requires at least one field to change"
            )
        resp = self._send(
            "PATCH",
            _revision_path(params),
            credentials,
            params={"fields": REVISION_FIELDS},
            body=body,
        )
        return {"revision": _strip_revision(resp)}

    def _delete_revision(self, params: dict, credentials: dict) -> dict:
        self._send("DELETE", _revision_path(params), credentials)
        return {"deleted": True, "revision_id": params["revision_id"]}

    def _download_revision(self, params: dict, credentials: dict) -> dict:
        """Download the bytes of one revision of a binary (non-Workspace) file."""
        http, auth = self._http(credentials)
        query = {"alt": "media", **_abuse_query(params)}
        resp = http.get(_revision_path(params), params=query, headers=auth)
        return {
            "file_id": params["file_id"],
            "revision_id": params["revision_id"],
            "content_type": resp.headers.get("Content-Type"),
            "size": int(resp.headers.get("Content-Length") or len(resp.content)),
            "content_b64": base64.b64encode(resp.content).decode("ascii"),
        }

    # -- Push notification channels -------------------------------------------

    def _watch_changes(self, params: dict, credentials: dict) -> dict:
        resp = self._send(
            "POST",
            "/changes/watch",
            credentials,
            params=_changes_query(params),
            body=_channel_body(params),
        )
        return {"channel": _strip_channel(resp)}

    def _watch_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        resp = self._send(
            "POST",
            f"/files/{_seg(file_id)}/watch",
            credentials,
            params={"supportsAllDrives": "true"},
            body=_channel_body(params),
        )
        return {"channel": _strip_channel(resp)}

    def _stop_channel(self, params: dict, credentials: dict) -> dict:
        body = {
            "id": _required(params, "channel_id"),
            "resourceId": _required(params, "resource_id"),
        }
        self._send("POST", "/channels/stop", credentials, body=body)
        return {"stopped": True, "channel_id": body["id"]}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _all_drives_query(params: dict) -> dict:
    """Query params that widen a files.list to shared drives when asked."""
    query: dict[str, str] = {}
    if params.get("drive_id"):
        query["driveId"] = params["drive_id"]
        query["corpora"] = params.get("corpora") or "drive"
    elif params.get("corpora"):
        query["corpora"] = params["corpora"]
    if (
        params.get("include_items_from_all_drives")
        or params.get("drive_id")
        or query.get("corpora") in ("drive", "allDrives")
    ):
        query["includeItemsFromAllDrives"] = "true"
        query["supportsAllDrives"] = "true"
    return query


def _file_query() -> dict:
    return {"fields": DEFAULT_FILE_FIELDS, "supportsAllDrives": "true"}


def _file_fields(params: dict, base: Optional[str] = None) -> str:
    fields = base or DEFAULT_FILE_FIELDS
    if params.get("include_labels"):
        fields += ",labelInfo"
    return fields


def _label_query(params: dict) -> dict:
    if params.get("include_labels"):
        return {"includeLabels": params["include_labels"]}
    return {}


def _abuse_query(params: dict) -> dict:
    if params.get("acknowledge_abuse"):
        return {"acknowledgeAbuse": "true"}
    return {}


def _write_query(params: dict) -> dict:
    """Optional query flags shared by files.create, files.copy and files.update."""
    query = {key: "true" for param, key in WRITE_FLAGS if params.get(param)}
    if params.get("ocr_language"):
        query["ocrLanguage"] = params["ocr_language"]
    return query


def _new_file_fields(params: dict) -> dict:
    body: dict[str, Any] = {
        field: params[param]
        for param, field in NEW_FILE_FIELDS
        if params.get(param) not in (None, "")
    }
    if params.get("starred") is not None:
        body["starred"] = bool(params["starred"])
    return body


def _upload_metadata(params: dict, name: str) -> dict:
    metadata: dict[str, Any] = {"name": name}
    if params.get("parent_id"):
        metadata["parents"] = [params["parent_id"]]
    target_mime = params.get("convert_to_mime_type") or params.get("mime_type")
    if target_mime:
        metadata["mimeType"] = target_mime
    metadata.update(_new_file_fields(params))
    return metadata


def _changes_query(params: dict) -> dict:
    """Query params shared by changes.list and changes.watch."""
    query = {"pageToken": _required(params, "page_token")}
    if params.get("spaces"):
        query["spaces"] = params["spaces"]
    if params.get("drive_id"):
        query["driveId"] = params["drive_id"]
    if params.get("include_items_from_all_drives") or params.get("drive_id"):
        query["includeItemsFromAllDrives"] = "true"
        query["supportsAllDrives"] = "true"
    for param, key in CHANGE_FLAGS:
        if params.get(param):
            query[key] = "true"
    if params.get("include_removed") is False:
        query["includeRemoved"] = "false"
    query.update(_label_query(params))
    return query


def _download_restriction(params: dict) -> dict:
    return {
        key: bool(params[param])
        for param, key in DOWNLOAD_RESTRICTIONS
        if params.get(param) is not None
    }


def _decode_b64(content_b64: str) -> bytes:
    try:
        return base64.b64decode(content_b64, validate=True)
    except Exception as e:
        raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e


def _multipart_related(
    metadata: dict, content_type: str, data: bytes
) -> tuple[bytes, str]:
    """Build an RFC 2387 multipart/related body: JSON metadata, then media."""
    boundary = "----constellationboundary"
    body = (
        f"--{boundary}\r\n".encode()
        + b"Content-Type: application/json; charset=UTF-8\r\n\r\n"
        + json.dumps(metadata).encode()
        + b"\r\n"
        + f"--{boundary}\r\n".encode()
        + f"Content-Type: {content_type}\r\n\r\n".encode()
        + data
        + f"\r\n--{boundary}--".encode()
    )
    return body, f"multipart/related; boundary={boundary}"


def _label_modification(mod: dict) -> dict:
    if not isinstance(mod, dict) or not mod.get("label_id"):
        raise ExecutionError(BAD_REQUEST, "each label modification needs a label_id")
    out: dict[str, Any] = {"labelId": mod["label_id"]}
    if mod.get("remove_label"):
        out["removeLabel"] = True
    fields = []
    for fm in mod.get("field_modifications") or []:
        if not isinstance(fm, dict) or not fm.get("field_id"):
            raise ExecutionError(
                BAD_REQUEST, "each field modification needs a field_id"
            )
        field: dict[str, Any] = {"fieldId": fm["field_id"]}
        for param, key in LABEL_FIELD_SETTERS:
            if fm.get(param) is not None:
                values = fm[param]
                if param == "set_integer_values":
                    values = [str(v) for v in values]
                field[key] = values
        if fm.get("unset_values"):
            field["unsetValues"] = True
        fields.append(field)
    if fields:
        out["fieldModifications"] = fields
    return out


def _strip_label(label: dict) -> dict:
    return {
        "id": label.get("id"),
        "revision_id": label.get("revisionId"),
        "fields": label.get("fields") or {},
    }


def _strip_operation(op: dict) -> dict:
    response = op.get("response") or {}
    return {
        "name": op.get("name"),
        "done": bool(op.get("done")),
        "download_uri": response.get("downloadUri"),
        "partial_download_allowed": response.get("partialDownloadAllowed"),
        "error": op.get("error"),
    }


def _admin_query(params: dict) -> dict:
    if params.get("use_domain_admin_access"):
        return {"useDomainAdminAccess": "true"}
    return {}


def _drive_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("color_rgb"):
        body["colorRgb"] = params["color_rgb"]
    if params.get("theme_id"):
        body["themeId"] = params["theme_id"]
    restrictions = {
        key: bool(params[param])
        for param, key in DRIVE_RESTRICTIONS
        if params.get(param) is not None
    }
    download = _download_restriction(params)
    if download:
        restrictions["downloadRestriction"] = download
    if restrictions:
        body["restrictions"] = restrictions
    return body


def _int_or_none(value: Any) -> Optional[int]:
    return int(value) if value not in (None, "") else None


def _strip_user(u: Optional[dict]) -> dict:
    u = u or {}
    return {"email": u.get("emailAddress"), "name": u.get("displayName")}


def _strip_drive(d: dict) -> dict:
    restrictions = d.get("restrictions") or {}
    return {
        "id": d.get("id"),
        "name": d.get("name"),
        "created_at": d.get("createdTime"),
        "hidden": d.get("hidden"),
        "color_rgb": d.get("colorRgb"),
        "theme_id": d.get("themeId"),
        "org_unit_id": d.get("orgUnitId"),
        "restrictions": {
            **{param: restrictions.get(key) for param, key in DRIVE_RESTRICTIONS},
            **_strip_download_restriction(restrictions.get("downloadRestriction")),
        },
    }


def _strip_download_restriction(restriction: Optional[dict]) -> dict:
    restriction = restriction or {}
    return {param: restriction.get(key) for param, key in DOWNLOAD_RESTRICTIONS}


def _strip_app(a: dict) -> dict:
    return {
        "id": a.get("id"),
        "name": a.get("name"),
        "object_type": a.get("objectType"),
        "short_description": a.get("shortDescription"),
        "product_url": a.get("productUrl"),
        "installed": a.get("installed"),
        "authorized": a.get("authorized"),
        "use_by_default": a.get("useByDefault"),
        "supports_create": a.get("supportsCreate"),
        "supports_import": a.get("supportsImport"),
        "has_drive_wide_scope": a.get("hasDriveWideScope"),
        "primary_mime_types": list(a.get("primaryMimeTypes") or []),
        "secondary_mime_types": list(a.get("secondaryMimeTypes") or []),
        "primary_file_extensions": list(a.get("primaryFileExtensions") or []),
        "secondary_file_extensions": list(a.get("secondaryFileExtensions") or []),
        "open_url_template": a.get("openUrlTemplate"),
        "create_url": a.get("createUrl"),
    }


def _permission_path(params: dict) -> str:
    file_id = _required(params, "file_id")
    permission_id = _required(params, "permission_id")
    return f"/files/{_seg(file_id)}/permissions/{_seg(permission_id)}"


def _proposal_path(params: dict) -> str:
    file_id = _required(params, "file_id")
    proposal_id = _required(params, "proposal_id")
    return f"/files/{_seg(file_id)}/accessproposals/{_seg(proposal_id)}"


def _approval_path(params: dict) -> str:
    file_id = _required(params, "file_id")
    approval_id = _required(params, "approval_id")
    return f"/files/{_seg(file_id)}/approvals/{_seg(approval_id)}"


def _strip_permission(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "type": p.get("type"),
        "role": p.get("role"),
        "email_address": p.get("emailAddress"),
        "domain": p.get("domain"),
        "display_name": p.get("displayName"),
        "expiration_time": p.get("expirationTime"),
        "allow_file_discovery": p.get("allowFileDiscovery"),
        "deleted": p.get("deleted"),
        "pending_owner": p.get("pendingOwner"),
        "view": p.get("view"),
        "details": [
            {
                "permission_type": d.get("permissionType"),
                "role": d.get("role"),
                "inherited": d.get("inherited"),
                "inherited_from": d.get("inheritedFrom"),
            }
            for d in p.get("permissionDetails") or []
        ],
    }


def _strip_access_proposal(p: dict) -> dict:
    return {
        "proposal_id": p.get("proposalId"),
        "file_id": p.get("fileId"),
        "requester_email": p.get("requesterEmailAddress"),
        "recipient_email": p.get("recipientEmailAddress"),
        "roles_and_views": [
            {"role": rv.get("role"), "view": rv.get("view")}
            for rv in p.get("rolesAndViews") or []
        ],
        "request_message": p.get("requestMessage"),
        "created_at": p.get("createTime"),
    }


def _strip_approval(a: dict) -> dict:
    return {
        "approval_id": a.get("approvalId"),
        "target_file_id": a.get("targetFileId"),
        "status": a.get("status"),
        "initiator": _strip_user(a.get("initiator")),
        "reviewer_responses": [
            {"reviewer": _strip_user(r.get("reviewer")), "response": r.get("response")}
            for r in a.get("reviewerResponses") or []
        ],
        "file_content_change_behavior": a.get("fileContentChangeBehavior"),
        "created_at": a.get("createTime"),
        "modified_at": a.get("modifyTime"),
        "completed_at": a.get("completeTime"),
        "due_at": a.get("dueTime"),
    }


def _comment_path(params: dict) -> str:
    file_id = _required(params, "file_id")
    comment_id = _required(params, "comment_id")
    return f"/files/{_seg(file_id)}/comments/{_seg(comment_id)}"


def _reply_path(params: dict) -> str:
    reply_id = _required(params, "reply_id")
    return f"{_comment_path(params)}/replies/{_seg(reply_id)}"


def _strip_reply(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "content": r.get("content"),
        "html_content": r.get("htmlContent"),
        "author": _strip_user(r.get("author")),
        "action": r.get("action"),
        "deleted": r.get("deleted"),
        "created_at": r.get("createdTime"),
        "modified_at": r.get("modifiedTime"),
    }


def _strip_comment(c: dict) -> dict:
    quoted = c.get("quotedFileContent") or {}
    return {
        "id": c.get("id"),
        "content": c.get("content"),
        "html_content": c.get("htmlContent"),
        "author": _strip_user(c.get("author")),
        "resolved": c.get("resolved"),
        "deleted": c.get("deleted"),
        "anchor": c.get("anchor"),
        "quoted_text": quoted.get("value"),
        "created_at": c.get("createdTime"),
        "modified_at": c.get("modifiedTime"),
        "replies": [_strip_reply(r) for r in c.get("replies") or []],
    }


def _revision_path(params: dict) -> str:
    file_id = _required(params, "file_id")
    revision_id = _required(params, "revision_id")
    return f"/files/{_seg(file_id)}/revisions/{_seg(revision_id)}"


def _strip_revision(r: dict) -> dict:
    return {
        "id": r.get("id"),
        "mime_type": r.get("mimeType"),
        "modified_at": r.get("modifiedTime"),
        "last_modifying_user": _strip_user(r.get("lastModifyingUser")),
        "original_filename": r.get("originalFilename"),
        "size": _int_or_none(r.get("size")),
        "md5_checksum": r.get("md5Checksum"),
        "keep_forever": r.get("keepForever"),
        "published": r.get("published"),
        "publish_auto": r.get("publishAuto"),
        "published_outside_domain": r.get("publishedOutsideDomain"),
        "published_link": r.get("publishedLink"),
        "export_links": r.get("exportLinks") or {},
    }


def _channel_body(params: dict) -> dict:
    address = _required(params, "address")
    if not isinstance(address, str) or urlsplit(address.strip()).scheme != "https":
        raise ExecutionError(BAD_REQUEST, "address must be an https URL")
    body: dict[str, Any] = {
        "id": params.get("channel_id") or str(uuid.uuid4()),
        "type": "web_hook",
        "address": address.strip(),
    }
    if params.get("token"):
        body["token"] = params["token"]
    if params.get("expiration_ms"):
        body["expiration"] = str(int(params["expiration_ms"]))
    return body


def _strip_channel(c: dict) -> dict:
    # "token" is the caller's notification verification secret.
    c = scrub.drop(c, ["token"])
    return {
        "id": c.get("id"),
        "resource_id": c.get("resourceId"),
        "resource_uri": c.get("resourceUri"),
        "expiration_ms": _int_or_none(c.get("expiration")),
    }


def _upload_session_url(value: Any) -> str:
    """Accept only a Drive resumable session URL, so a chunk can't go elsewhere."""
    url = str(value)
    parts = urlsplit(url)
    segments = parts.path.split("/")
    if (
        parts.scheme != "https"
        or parts.netloc != "www.googleapis.com"
        or not (parts.path + "/").startswith("/upload/drive/v3/files/")
        or any(unquote(s) in (".", "..") for s in segments)
        or parts.fragment
    ):
        raise ExecutionError(
            BAD_REQUEST, "upload_url must be an upload_url from create_upload_session"
        )
    return url


def _seg(value: Any) -> str:
    """Percent-encode one URL path segment so an ID can't add path parts."""
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_file(f: dict) -> dict:
    out = _strip_file_core(f)
    for key, field in (
        ("description", "description"),
        ("starred", "starred"),
        ("inherited_permissions_disabled", "inheritedPermissionsDisabled"),
    ):
        if field in f:
            out[key] = f[field]
    if "contentRestrictions" in f:
        out["content_restrictions"] = [
            {
                "read_only": r.get("readOnly"),
                "reason": r.get("reason"),
                "type": r.get("type"),
                "restricting_user": _strip_user(r.get("restrictingUser")),
                "restricted_at": r.get("restrictionTime"),
            }
            for r in f["contentRestrictions"] or []
        ]
    if "downloadRestrictions" in f:
        restrictions = f["downloadRestrictions"] or {}
        out["download_restrictions"] = {
            "item": _strip_download_restriction(
                restrictions.get("itemDownloadRestriction")
            ),
            "effective": _strip_download_restriction(
                restrictions.get("effectiveDownloadRestrictionWithContext")
            ),
        }
    if "labelInfo" in f:
        labels = (f["labelInfo"] or {}).get("labels") or []
        out["labels"] = [_strip_label(lbl) for lbl in labels]
    return out


def _strip_file_core(f: dict) -> dict:
    owners = f.get("owners") or []
    return {
        "id": f.get("id"),
        "name": f.get("name"),
        "mime_type": f.get("mimeType"),
        "parents": list(f.get("parents") or []),
        "size": int(f["size"]) if f.get("size") else None,
        "created_at": f.get("createdTime"),
        "modified_at": f.get("modifiedTime"),
        "view_url": f.get("webViewLink"),
        "download_url": f.get("webContentLink"),
        "owners": [
            {"email": o.get("emailAddress"), "name": o.get("displayName")}
            for o in owners
        ],
        "shared": f.get("shared"),
        "trashed": f.get("trashed"),
        "md5_checksum": f.get("md5Checksum"),
        "icon_url": f.get("iconLink"),
        "thumbnail_url": f.get("thumbnailLink"),
        "is_folder": f.get("mimeType") == "application/vnd.google-apps.folder",
    }
