"""Dropbox provider adapter — pure business logic, no gRPC/protobuf."""

import base64
import binascii
import json
from typing import Optional

import requests
from constellation_connector import (
    BAD_REQUEST,
    HTTPClient,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    probe_verify,
)

API_BASE = "https://api.dropboxapi.com/2"
CONTENT_BASE = "https://content.dropboxapi.com/2"
NOTIFY_BASE = "https://notify.dropboxapi.com/2"
# Dropbox adds up to 90 s of jitter to the longpoll timeout.
LONGPOLL_EXTRA_WAIT_SECONDS = 100


class _DropboxHTTPClient(HTTPClient):
    """HTTPClient subclass that maps Dropbox's 409 path errors.

    Dropbox returns 409 for path-related errors (not found, conflict, etc.)
    with an ``error_summary`` field that distinguishes them.
    """

    def _classify_response(self, resp: requests.Response, extra_ok=None):
        if resp.status_code == 409:
            try:
                err = resp.json()
            except ValueError:
                err = {}
            summary = err.get("error_summary", "")
            if "not_found" in summary:
                return ExecutionError(NOT_FOUND, summary)
            return ExecutionError(UPSTREAM_ERROR, summary or "conflict")
        return super()._classify_response(resp, extra_ok)


class DropboxAdapter:
    def __init__(self):
        self._http_factory = lambda base, session=None: _DropboxHTTPClient(
            base_url=base, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "dropbox.get_current_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "dropbox.list_folder": self._list_folder,
            "dropbox.create_folder": self._create_folder,
            "dropbox.get_metadata": self._get_metadata,
            "dropbox.delete": self._delete,
            "dropbox.move": self._move,
            "dropbox.copy": self._copy,
            "dropbox.search": self._search,
            "dropbox.upload": self._upload,
            "dropbox.download": self._download,
            "dropbox.download_zip": self._download_zip,
            "dropbox.get_current_account": self._get_current_account,
            "dropbox.get_space_usage": self._get_space_usage,
            "dropbox.get_features": self._get_features,
            "dropbox.get_account": self._get_account,
            "dropbox.get_account_batch": self._get_account_batch,
            "dropbox.set_profile_photo": self._set_profile_photo,
            "dropbox.delete_profile_photo": self._delete_profile_photo,
            "dropbox.delete_manual_contacts": self._delete_manual_contacts,
            "dropbox.delete_manual_contacts_batch": self._delete_manual_contacts_batch,
            "dropbox.get_latest_cursor": self._get_latest_cursor,
            "dropbox.list_folder_longpoll": self._list_folder_longpoll,
            "dropbox.list_revisions": self._list_revisions,
            "dropbox.restore": self._restore,
            "dropbox.permanently_delete": self._permanently_delete,
            "dropbox.create_folder_batch": self._create_folder_batch,
            "dropbox.check_create_folder_batch": self._check_create_folder_batch,
            "dropbox.delete_batch": self._delete_batch,
            "dropbox.check_delete_batch": self._check_delete_batch,
            "dropbox.copy_batch": self._copy_batch,
            "dropbox.check_copy_batch": self._check_copy_batch,
            "dropbox.move_batch": self._move_batch,
            "dropbox.check_move_batch": self._check_move_batch,
            "dropbox.get_copy_reference": self._get_copy_reference,
            "dropbox.save_copy_reference": self._save_copy_reference,
            "dropbox.get_temporary_link": self._get_temporary_link,
            "dropbox.get_temporary_upload_link": self._get_temporary_upload_link,
            "dropbox.save_url": self._save_url,
            "dropbox.check_save_url_job": self._check_save_url_job,
            "dropbox.get_thumbnail": self._get_thumbnail,
            "dropbox.get_thumbnail_batch": self._get_thumbnail_batch,
            "dropbox.get_preview": self._get_preview,
            "dropbox.export": self._export,
            "dropbox.lock_files": self._lock_files,
            "dropbox.unlock_files": self._unlock_files,
            "dropbox.get_file_locks": self._get_file_locks,
            "dropbox.get_tags": self._get_tags,
            "dropbox.add_tag": self._add_tag,
            "dropbox.remove_tag": self._remove_tag,
            "dropbox.create_paper_doc": self._create_paper_doc,
            "dropbox.update_paper_doc": self._update_paper_doc,
            "dropbox.get_paper_doc_metadata": self._get_paper_doc_metadata,
            "dropbox.upload_session_start": self._upload_session_start,
            "dropbox.upload_session_append": self._upload_session_append,
            "dropbox.upload_session_append_batch": self._upload_session_append_batch,
            "dropbox.upload_session_finish": self._upload_session_finish,
            "dropbox.upload_session_start_batch": self._upload_session_start_batch,
            "dropbox.upload_session_finish_batch": self._upload_session_finish_batch,
            "dropbox.list_file_requests": self._list_file_requests,
            "dropbox.get_file_request": self._get_file_request,
            "dropbox.count_file_requests": self._count_file_requests,
            "dropbox.create_file_request": self._create_file_request,
            "dropbox.update_file_request": self._update_file_request,
            "dropbox.delete_file_requests": self._delete_file_requests,
            "dropbox.delete_all_closed_file_requests": (
                self._delete_all_closed_file_requests
            ),
            "dropbox.list_property_templates": self._list_property_templates,
            "dropbox.get_property_template": self._get_property_template,
            "dropbox.add_property_template": self._add_property_template,
            "dropbox.update_property_template": self._update_property_template,
            "dropbox.remove_property_template": self._remove_property_template,
            "dropbox.add_properties": self._add_properties,
            "dropbox.overwrite_properties": self._overwrite_properties,
            "dropbox.update_properties": self._update_properties,
            "dropbox.remove_properties": self._remove_properties,
            "dropbox.search_properties": self._search_properties,
            "dropbox.create_shared_link": self._create_shared_link,
            "dropbox.list_shared_links": self._list_shared_links,
            "dropbox.modify_shared_link": self._modify_shared_link,
            "dropbox.revoke_shared_link": self._revoke_shared_link,
            "dropbox.get_shared_link_metadata": self._get_shared_link_metadata,
            "dropbox.download_shared_link_file": self._download_shared_link_file,
            "dropbox.share_folder": self._share_folder,
            "dropbox.check_share_job": self._check_share_job,
            "dropbox.list_shared_folders": self._list_shared_folders,
            "dropbox.list_mountable_folders": self._list_mountable_folders,
            "dropbox.get_shared_folder": self._get_shared_folder,
            "dropbox.list_shared_folder_members": self._list_shared_folder_members,
            "dropbox.add_folder_member": self._add_folder_member,
            "dropbox.remove_folder_member": self._remove_folder_member,
            "dropbox.update_folder_member": self._update_folder_member,
            "dropbox.update_folder_policy": self._update_folder_policy,
            "dropbox.set_access_inheritance": self._set_access_inheritance,
            "dropbox.mount_folder": self._mount_folder,
            "dropbox.unmount_folder": self._unmount_folder,
            "dropbox.relinquish_folder_membership": (
                self._relinquish_folder_membership
            ),
            "dropbox.transfer_folder": self._transfer_folder,
            "dropbox.unshare_folder": self._unshare_folder,
            "dropbox.check_sharing_job": self._check_sharing_job,
            "dropbox.check_remove_member_job": self._check_remove_member_job,
            "dropbox.get_shared_file": self._get_shared_file,
            "dropbox.get_shared_file_batch": self._get_shared_file_batch,
            "dropbox.list_shared_file_members": self._list_shared_file_members,
            "dropbox.list_shared_file_members_batch": (
                self._list_shared_file_members_batch
            ),
            "dropbox.list_received_files": self._list_received_files,
            "dropbox.add_file_member": self._add_file_member,
            "dropbox.remove_file_member": self._remove_file_member,
            "dropbox.update_file_member": self._update_file_member,
            "dropbox.update_file_policy": self._update_file_policy,
            "dropbox.unshare_file": self._unshare_file,
            "dropbox.relinquish_file_membership": self._relinquish_file_membership,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP helpers ----------------------------------------------------------

    def _auth_header(self, credentials: dict) -> dict:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return {"Authorization": f"Bearer {token}"}

    def _rpc(
        self, endpoint: str, credentials: dict, body: Optional[dict] = None
    ) -> dict:
        """POST to api.dropboxapi.com (RPC-style endpoints)."""
        http = self._http_factory(API_BASE)
        headers = {**self._auth_header(credentials), "Content-Type": "application/json"}
        resp = http.post(f"/{endpoint}", headers=headers, json=body or {})
        if resp.status_code == 200 and resp.content:
            return resp.json()
        return {}

    def _post_rpc(self, host: str, endpoint: str, headers: dict, **body_kwargs) -> dict:
        """POST a JSON RPC call to `host` and return the decoded response."""
        http = self._http_factory(host)
        headers = {**headers, "Content-Type": "application/json"}
        resp = http.post(f"/{endpoint}", headers=headers, **body_kwargs)
        if resp.status_code == 200 and resp.content:
            return resp.json()
        return {}

    def _rpc_void(self, endpoint: str, credentials: dict) -> dict:
        """POST to an RPC endpoint whose argument type is Void.

        Dropbox rejects a JSON object for Void routes; the body must be null.
        """
        return self._post_rpc(
            API_BASE, endpoint, self._auth_header(credentials), data=b"null"
        )

    def _content_rpc(self, endpoint: str, credentials: dict, body: dict) -> dict:
        """POST JSON to an RPC-style endpoint served from content.dropboxapi.com."""
        return self._post_rpc(
            CONTENT_BASE, endpoint, self._auth_header(credentials), json=body
        )

    def _content_upload(
        self,
        endpoint: str,
        credentials: dict,
        api_arg: dict,
        data: bytes,
        host: str = CONTENT_BASE,
    ) -> dict:
        """POST an octet-stream body with the JSON arg in Dropbox-API-Arg."""
        http = self._http_factory(host)
        headers = {
            **self._auth_header(credentials),
            "Content-Type": "application/octet-stream",
            "Dropbox-API-Arg": json.dumps(api_arg),
        }
        resp = http.post(f"/{endpoint}", headers=headers, data=data)
        if resp.status_code == 200 and resp.content:
            return resp.json()
        return {}

    def _content_download(
        self, endpoint: str, credentials: dict, api_arg: dict
    ) -> dict:
        """POST to content.dropboxapi.com for file downloads."""
        http = self._http_factory(CONTENT_BASE)
        headers = {
            **self._auth_header(credentials),
            "Dropbox-API-Arg": json.dumps(api_arg),
        }
        resp = http.post(f"/{endpoint}", headers=headers)
        metadata = json.loads(resp.headers.get("Dropbox-API-Result", "{}"))
        return {
            "metadata": metadata,
            "content_base64": base64.b64encode(resp.content).decode("ascii"),
            "size_bytes": len(resp.content),
        }

    # -- Capability implementations --------------------------------------------

    def _list_folder(self, params: dict, credentials: dict) -> dict:
        cursor = params.get("cursor")
        if cursor:
            # Continue an existing listing.
            result = self._rpc(
                "files/list_folder/continue", credentials, {"cursor": cursor}
            )
        else:
            path = params.get("path", "")
            # Dropbox root is empty string, not "/"
            if path == "/":
                path = ""
            recursive = params.get("recursive", False)
            limit = params.get("limit", 100)
            body = {"path": path, "recursive": recursive, "limit": min(limit, 2000)}
            result = self._rpc("files/list_folder", credentials, body)

        entries = [self._format_entry(e) for e in result.get("entries", [])]
        return {
            "entries": entries,
            "has_more": result.get("has_more", False),
            "cursor": result.get("cursor", ""),
        }

    def _create_folder(self, params: dict, credentials: dict) -> dict:
        path = params["path"]
        autorename = params.get("autorename", False)
        result = self._rpc(
            "files/create_folder_v2",
            credentials,
            {"path": path, "autorename": autorename},
        )
        return self._format_entry(result.get("metadata", {}))

    def _get_metadata(self, params: dict, credentials: dict) -> dict:
        path = params["path"]
        result = self._rpc(
            "files/get_metadata",
            credentials,
            {"path": path, "include_media_info": True},
        )
        return self._format_entry(result)

    def _delete(self, params: dict, credentials: dict) -> dict:
        path = params["path"]
        result = self._rpc("files/delete_v2", credentials, {"path": path})
        return self._format_entry(result.get("metadata", {}))

    def _move(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/move_v2",
            credentials,
            {
                "from_path": params["from_path"],
                "to_path": params["to_path"],
                "autorename": params.get("autorename", False),
            },
        )
        return self._format_entry(result.get("metadata", {}))

    def _copy(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/copy_v2",
            credentials,
            {
                "from_path": params["from_path"],
                "to_path": params["to_path"],
                "autorename": params.get("autorename", False),
            },
        )
        return self._format_entry(result.get("metadata", {}))

    def _search(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "files/search/continue_v2", credentials, {"cursor": params["cursor"]}
            )
            return self._format_search(result)
        query = params.get("query")
        if not query:
            raise ExecutionError(BAD_REQUEST, "query or cursor is required")
        path = params.get("path", "")
        max_results = params.get("max_results", 20)

        body = {
            "query": query,
            "options": {"max_results": min(max_results, 100)},
        }
        if path:
            body["options"]["path"] = path

        result = self._rpc("files/search_v2", credentials, body)
        return self._format_search(result)

    def _format_search(self, result: dict) -> dict:
        matches = []
        for match in result.get("matches", []):
            metadata = match.get("metadata", {}).get("metadata", {})
            matches.append(self._format_entry(metadata))
        return {
            "matches": matches,
            "has_more": result.get("has_more", False),
            "cursor": result.get("cursor", ""),
        }

    def _upload(self, params: dict, credentials: dict) -> dict:
        api_arg = {
            "path": params["path"],
            "mode": params.get("mode", "add"),
            "autorename": params.get("autorename", True),
            "mute": False,
        }
        data = _decode_content(params, "content")
        result = self._content_upload("files/upload", credentials, api_arg, data)
        return self._format_entry(result)

    def _download(self, params: dict, credentials: dict) -> dict:
        return self._content_download(
            "files/download", credentials, {"path": params["path"]}
        )

    def _download_zip(self, params: dict, credentials: dict) -> dict:
        return self._content_download(
            "files/download_zip", credentials, {"path": params["path"]}
        )

    # -- Account ---------------------------------------------------------------

    def _get_current_account(self, params: dict, credentials: dict) -> dict:
        return self._rpc_void("users/get_current_account", credentials)

    def _get_space_usage(self, params: dict, credentials: dict) -> dict:
        return self._rpc_void("users/get_space_usage", credentials)

    def _get_features(self, params: dict, credentials: dict) -> dict:
        features = params.get("features") or ["paper_as_files", "file_locking"]
        result = self._rpc(
            "users/features/get_values",
            credentials,
            {"features": [_tag(f) for f in features]},
        )
        return {"values": result.get("values", [])}

    def _get_account(self, params: dict, credentials: dict) -> dict:
        return self._rpc(
            "users/get_account", credentials, {"account_id": params["account_id"]}
        )

    def _get_account_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "users/get_account_batch",
            credentials,
            {"account_ids": params["account_ids"]},
        )
        accounts = result if isinstance(result, list) else []
        return {"accounts": accounts}

    def _set_profile_photo(self, params: dict, credentials: dict) -> dict:
        photo = params["photo_base64"]
        _require_base64(photo, "photo_base64")
        return self._rpc(
            "account/set_profile_photo",
            credentials,
            {"photo": {".tag": "base64_data", "base64_data": photo}},
        )

    def _delete_profile_photo(self, params: dict, credentials: dict) -> dict:
        self._rpc("account/delete_profile_photo", credentials, {})
        return {"deleted": True}

    def _delete_manual_contacts(self, params: dict, credentials: dict) -> dict:
        self._rpc_void("contacts/delete_manual_contacts", credentials)
        return {"deleted": True}

    def _delete_manual_contacts_batch(self, params: dict, credentials: dict) -> dict:
        emails = params["email_addresses"]
        self._rpc(
            "contacts/delete_manual_contacts_batch",
            credentials,
            {"email_addresses": emails},
        )
        return {"deleted": emails}

    # -- Files: revisions, cursors, deletes -----------------------------------

    def _get_latest_cursor(self, params: dict, credentials: dict) -> dict:
        path = params.get("path", "")
        if path == "/":
            path = ""
        body = {
            "path": path,
            "recursive": params.get("recursive", False),
            "include_deleted": params.get("include_deleted", False),
        }
        result = self._rpc("files/list_folder/get_latest_cursor", credentials, body)
        return {"cursor": result.get("cursor", "")}

    def _list_folder_longpoll(self, params: dict, credentials: dict) -> dict:
        timeout = min(max(int(params.get("timeout", 30)), 30), 480)
        # The notify host is unauthenticated; the cursor identifies the account.
        result = self._post_rpc(
            NOTIFY_BASE,
            "files/list_folder/longpoll",
            {},
            json={"cursor": params["cursor"], "timeout": timeout},
            timeout=timeout + LONGPOLL_EXTRA_WAIT_SECONDS,
        )
        shaped = {"changes": result.get("changes", False)}
        if "backoff" in result:
            shaped["backoff"] = result["backoff"]
        return shaped

    def _list_revisions(self, params: dict, credentials: dict) -> dict:
        body = {
            "path": params["path"],
            "mode": _tag(params.get("mode", "path")),
            "limit": min(params.get("limit", 10), 100),
        }
        if params.get("before_rev"):
            body["before_rev"] = params["before_rev"]
        result = self._rpc("files/list_revisions", credentials, body)
        return {
            "is_deleted": result.get("is_deleted", False),
            "server_deleted": result.get("server_deleted", ""),
            "entries": [
                self._format_entry({".tag": "file", **e})
                for e in result.get("entries", [])
            ],
            "has_more": result.get("has_more", False),
        }

    def _restore(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/restore",
            credentials,
            {"path": params["path"], "rev": params["rev"]},
        )
        return self._format_entry({".tag": "file", **result})

    def _permanently_delete(self, params: dict, credentials: dict) -> dict:
        body = {"path": params["path"]}
        if params.get("parent_rev"):
            body["parent_rev"] = params["parent_rev"]
        self._rpc("files/permanently_delete", credentials, body)
        return {"deleted": True, "path": params["path"]}

    # -- Files: batch operations -----------------------------------------------

    def _create_folder_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/create_folder_batch",
            credentials,
            {
                "paths": params["paths"],
                "autorename": params.get("autorename", False),
                "force_async": params.get("force_async", False),
            },
        )
        return self._format_batch(result, "folder")

    def _check_create_folder_batch(self, params: dict, credentials: dict) -> dict:
        return self._check_batch(
            "files/create_folder_batch/check", params, credentials, "folder"
        )

    def _delete_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/delete_batch",
            credentials,
            {"entries": [{"path": p} for p in params["paths"]]},
        )
        return self._format_batch(result)

    def _check_delete_batch(self, params: dict, credentials: dict) -> dict:
        return self._check_batch("files/delete_batch/check", params, credentials)

    def _copy_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/copy_batch_v2",
            credentials,
            {
                "entries": _relocation_entries(params["entries"]),
                "autorename": params.get("autorename", False),
            },
        )
        return self._format_batch(result)

    def _check_copy_batch(self, params: dict, credentials: dict) -> dict:
        return self._check_batch("files/copy_batch/check_v2", params, credentials)

    def _move_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/move_batch_v2",
            credentials,
            {
                "entries": _relocation_entries(params["entries"]),
                "autorename": params.get("autorename", False),
                "allow_ownership_transfer": params.get(
                    "allow_ownership_transfer", False
                ),
            },
        )
        return self._format_batch(result)

    def _check_move_batch(self, params: dict, credentials: dict) -> dict:
        return self._check_batch("files/move_batch/check_v2", params, credentials)

    def _check_batch(
        self,
        endpoint: str,
        params: dict,
        credentials: dict,
        entry_type: str = "file",
    ) -> dict:
        result = self._rpc(
            endpoint, credentials, {"async_job_id": params["async_job_id"]}
        )
        return self._format_batch(result, entry_type)

    def _format_batch(self, result: dict, entry_type: str = "file") -> dict:
        """Normalize a launch/check result for Dropbox's async batch jobs."""
        status = result.get(".tag", "")
        shaped = {"status": status}
        if status == "async_job_id":
            shaped["status"] = "in_progress"
            shaped["async_job_id"] = result.get("async_job_id", "")
        if "entries" in result:
            shaped["entries"] = [
                self._format_batch_entry(e, entry_type)
                for e in result.get("entries", [])
            ]
        if status == "failed":
            shaped["error"] = result.get("failed", {})
        return shaped

    def _format_batch_entry(self, entry: dict, entry_type: str) -> dict:
        if entry.get(".tag") == "failure":
            return {"status": "failure", "error": entry.get("failure", {})}
        if "success" in entry:
            metadata = entry["success"]
        elif "metadata" in entry:
            metadata = entry["metadata"]
        else:
            metadata = {k: v for k, v in entry.items() if k != ".tag"}
        if ".tag" not in metadata:
            metadata = {".tag": entry_type, **metadata}
        return {"status": "success", "metadata": self._format_entry(metadata)}

    # -- Files: links and references -------------------------------------------

    def _get_copy_reference(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/copy_reference/get", credentials, {"path": params["path"]}
        )
        return {
            "metadata": self._format_entry(result.get("metadata", {})),
            "copy_reference": result.get("copy_reference", ""),
            "expires": result.get("expires", ""),
        }

    def _save_copy_reference(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/copy_reference/save",
            credentials,
            {"copy_reference": params["copy_reference"], "path": params["path"]},
        )
        return self._format_entry(result.get("metadata", {}))

    def _get_temporary_link(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/get_temporary_link", credentials, {"path": params["path"]}
        )
        return {
            "link": result.get("link", ""),
            "metadata": self._format_entry(
                {".tag": "file", **result.get("metadata", {})}
            ),
        }

    def _get_temporary_upload_link(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/get_temporary_upload_link",
            credentials,
            {
                "commit_info": _commit_info(params),
                "duration": params.get("duration", 14400),
            },
        )
        return {"link": result.get("link", "")}

    def _save_url(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/save_url",
            credentials,
            {"path": params["path"], "url": params["url"]},
        )
        return self._format_save_url(result)

    def _check_save_url_job(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "files/save_url/check_job_status",
            credentials,
            {"async_job_id": params["async_job_id"]},
        )
        return self._format_save_url(result)

    def _format_save_url(self, result: dict) -> dict:
        status = result.get(".tag", "")
        if status == "async_job_id":
            return {"status": "in_progress", "async_job_id": result["async_job_id"]}
        if status == "complete":
            return {
                "status": "complete",
                "metadata": self._format_entry({**result, ".tag": "file"}),
            }
        if status == "failed":
            return {"status": "failed", "error": result.get("failed", {})}
        return {"status": status}

    # -- Files: rendered content -----------------------------------------------

    def _get_thumbnail(self, params: dict, credentials: dict) -> dict:
        return self._content_download(
            "files/get_thumbnail_v2",
            credentials,
            {
                "resource": {".tag": "path", "path": params["path"]},
                "format": _tag(params.get("format", "jpeg")),
                "size": _tag(params.get("size", "w64h64")),
                "mode": _tag(params.get("mode", "strict")),
            },
        )

    def _get_thumbnail_batch(self, params: dict, credentials: dict) -> dict:
        fmt = _tag(params.get("format", "jpeg"))
        size = _tag(params.get("size", "w64h64"))
        mode = _tag(params.get("mode", "strict"))
        entries = [
            {"path": p, "format": fmt, "size": size, "mode": mode}
            for p in params["paths"]
        ]
        result = self._content_rpc(
            "files/get_thumbnail_batch", credentials, {"entries": entries}
        )
        shaped = []
        for entry in result.get("entries", []):
            if entry.get(".tag") == "success":
                shaped.append(
                    {
                        "status": "success",
                        "metadata": self._format_entry(
                            {".tag": "file", **entry.get("metadata", {})}
                        ),
                        "thumbnail_base64": entry.get("thumbnail", ""),
                    }
                )
            else:
                shaped.append(
                    {"status": "failure", "error": entry.get("failure", entry)}
                )
        return {"entries": shaped}

    def _get_preview(self, params: dict, credentials: dict) -> dict:
        api_arg = {"path": params["path"]}
        if params.get("rev"):
            api_arg["rev"] = params["rev"]
        return self._content_download("files/get_preview", credentials, api_arg)

    def _export(self, params: dict, credentials: dict) -> dict:
        api_arg = {"path": params["path"]}
        if params.get("export_format"):
            api_arg["export_format"] = params["export_format"]
        return self._content_download("files/export", credentials, api_arg)

    # -- Files: locks and tags -------------------------------------------------

    def _lock_files(self, params: dict, credentials: dict) -> dict:
        return self._lock_batch("files/lock_file_batch", params, credentials)

    def _unlock_files(self, params: dict, credentials: dict) -> dict:
        return self._lock_batch("files/unlock_file_batch", params, credentials)

    def _get_file_locks(self, params: dict, credentials: dict) -> dict:
        return self._lock_batch("files/get_file_lock_batch", params, credentials)

    def _lock_batch(self, endpoint: str, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            endpoint,
            credentials,
            {"entries": [{"path": p} for p in params["paths"]]},
        )
        shaped = []
        for entry in result.get("entries", []):
            if entry.get(".tag") == "success":
                shaped.append(
                    {
                        "status": "success",
                        "metadata": self._format_entry(entry.get("metadata", {})),
                        "lock": entry.get("lock", {}),
                    }
                )
            else:
                shaped.append(
                    {"status": "failure", "error": entry.get("failure", entry)}
                )
        return {"entries": shaped}

    def _get_tags(self, params: dict, credentials: dict) -> dict:
        result = self._rpc("files/tags/get", credentials, {"paths": params["paths"]})
        return {
            "paths": [
                {
                    "path": item.get("path", ""),
                    "tags": [t.get("tag_text", "") for t in item.get("tags", [])],
                }
                for item in result.get("paths_to_tags", [])
            ]
        }

    def _add_tag(self, params: dict, credentials: dict) -> dict:
        body = {"path": params["path"], "tag_text": params["tag_text"]}
        self._rpc("files/tags/add", credentials, body)
        return {"added": True, **body}

    def _remove_tag(self, params: dict, credentials: dict) -> dict:
        body = {"path": params["path"], "tag_text": params["tag_text"]}
        self._rpc("files/tags/remove", credentials, body)
        return {"removed": True, **body}

    # -- Files: Paper documents ------------------------------------------------

    def _create_paper_doc(self, params: dict, credentials: dict) -> dict:
        return self._content_upload(
            "files/paper/create",
            credentials,
            {"path": params["path"], "import_format": _tag(params["import_format"])},
            params["content"].encode("utf-8"),
            host=API_BASE,
        )

    def _update_paper_doc(self, params: dict, credentials: dict) -> dict:
        api_arg = {
            "path": params["path"],
            "import_format": _tag(params["import_format"]),
            "doc_update_policy": _tag(params.get("doc_update_policy", "update")),
        }
        if params.get("paper_revision") is not None:
            api_arg["paper_revision"] = params["paper_revision"]
        return self._content_upload(
            "files/paper/update",
            credentials,
            api_arg,
            params["content"].encode("utf-8"),
            host=API_BASE,
        )

    def _get_paper_doc_metadata(self, params: dict, credentials: dict) -> dict:
        body = {k: params[k] for k in ("doc_id", "file_id") if params.get(k)}
        if len(body) != 1:
            raise ExecutionError(
                BAD_REQUEST, "exactly one of doc_id or file_id is required"
            )
        return self._rpc("paper/docs/get_metadata", credentials, body)

    # -- Files: upload sessions ------------------------------------------------

    def _upload_session_start(self, params: dict, credentials: dict) -> dict:
        api_arg = {"close": params.get("close", False)}
        if params.get("session_type"):
            api_arg["session_type"] = _tag(params["session_type"])
        data = _decode_content(params, "content", default_encoding="base64")
        result = self._content_upload(
            "files/upload_session/start", credentials, api_arg, data
        )
        return {"session_id": result.get("session_id", ""), "offset": len(data)}

    def _upload_session_append(self, params: dict, credentials: dict) -> dict:
        data = _decode_content(params, "content", default_encoding="base64")
        api_arg = {
            "cursor": _session_cursor(params),
            "close": params.get("close", False),
        }
        self._content_upload(
            "files/upload_session/append_v2", credentials, api_arg, data
        )
        return {
            "session_id": params["session_id"],
            "offset": int(params["offset"]) + len(data),
        }

    def _upload_session_append_batch(self, params: dict, credentials: dict) -> dict:
        chunks = [
            _decode_content(e, "content", default_encoding="base64")
            for e in params["entries"]
        ]
        api_arg = {
            "entries": [
                {
                    "cursor": _session_cursor(e),
                    "length": len(chunk),
                    "close": e.get("close", False),
                }
                for e, chunk in zip(params["entries"], chunks)
            ]
        }
        result = self._content_upload(
            "files/upload_session/append_batch", credentials, api_arg, b"".join(chunks)
        )
        return {
            "entries": [
                _format_append_result(e, chunk, r)
                for e, chunk, r in zip(
                    params["entries"], chunks, result.get("entries", [])
                )
            ]
        }

    def _upload_session_finish(self, params: dict, credentials: dict) -> dict:
        data = _decode_content(params, "content", default_encoding="base64")
        api_arg = {"cursor": _session_cursor(params), "commit": _commit_info(params)}
        result = self._content_upload(
            "files/upload_session/finish", credentials, api_arg, data
        )
        return self._format_entry({".tag": "file", **result})

    def _upload_session_start_batch(self, params: dict, credentials: dict) -> dict:
        body = {"num_sessions": params["num_sessions"]}
        if params.get("session_type"):
            body["session_type"] = _tag(params["session_type"])
        result = self._rpc("files/upload_session/start_batch", credentials, body)
        return {"session_ids": result.get("session_ids", [])}

    def _upload_session_finish_batch(self, params: dict, credentials: dict) -> dict:
        entries = [
            {"cursor": _session_cursor(e), "commit": _commit_info(e)}
            for e in params["entries"]
        ]
        result = self._rpc(
            "files/upload_session/finish_batch_v2", credentials, {"entries": entries}
        )
        return self._format_batch({".tag": "complete", **result})

    # -- File requests ---------------------------------------------------------

    def _list_file_requests(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "file_requests/list/continue",
                credentials,
                {"cursor": params["cursor"]},
            )
        else:
            result = self._rpc(
                "file_requests/list_v2",
                credentials,
                {"limit": params.get("limit", 1000)},
            )
        return {
            "file_requests": result.get("file_requests", []),
            "has_more": result.get("has_more", False),
            "cursor": result.get("cursor", ""),
        }

    def _get_file_request(self, params: dict, credentials: dict) -> dict:
        return self._rpc("file_requests/get", credentials, {"id": params["id"]})

    def _count_file_requests(self, params: dict, credentials: dict) -> dict:
        result = self._rpc_void("file_requests/count", credentials)
        return {"file_request_count": result.get("file_request_count", 0)}

    def _create_file_request(self, params: dict, credentials: dict) -> dict:
        body = {
            "title": params["title"],
            "destination": params["destination"],
            "open": params.get("open", True),
        }
        if params.get("description"):
            body["description"] = params["description"]
        deadline = _file_request_deadline(params)
        if deadline:
            body["deadline"] = deadline
        return self._rpc("file_requests/create", credentials, body)

    def _update_file_request(self, params: dict, credentials: dict) -> dict:
        body = {"id": params["id"]}
        for key in ("title", "destination", "open", "description"):
            if key in params:
                body[key] = params[key]
        deadline = _file_request_deadline(params)
        if params.get("clear_deadline"):
            body["deadline"] = {".tag": "update"}
        elif deadline:
            body["deadline"] = {".tag": "update", **deadline}
        return self._rpc("file_requests/update", credentials, body)

    def _delete_file_requests(self, params: dict, credentials: dict) -> dict:
        result = self._rpc("file_requests/delete", credentials, {"ids": params["ids"]})
        return {"file_requests": result.get("file_requests", [])}

    def _delete_all_closed_file_requests(self, params: dict, credentials: dict) -> dict:
        result = self._rpc_void("file_requests/delete_all_closed", credentials)
        return {"file_requests": result.get("file_requests", [])}

    # -- File properties -------------------------------------------------------

    def _list_property_templates(self, params: dict, credentials: dict) -> dict:
        result = self._rpc_void("file_properties/templates/list_for_user", credentials)
        template_ids = result.get("template_ids", [])
        return {"templates": [{"template_id": t} for t in template_ids]}

    def _get_property_template(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "file_properties/templates/get_for_user",
            credentials,
            {"template_id": params["template_id"]},
        )
        return {"template_id": params["template_id"], **result}

    def _add_property_template(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "file_properties/templates/add_for_user",
            credentials,
            {
                "name": params["name"],
                "description": params["description"],
                "fields": _template_fields(params["fields"]),
            },
        )
        return {"template_id": result.get("template_id", "")}

    def _update_property_template(self, params: dict, credentials: dict) -> dict:
        body = {"template_id": params["template_id"]}
        for key in ("name", "description"):
            if key in params:
                body[key] = params[key]
        if params.get("add_fields"):
            body["add_fields"] = _template_fields(params["add_fields"])
        result = self._rpc(
            "file_properties/templates/update_for_user", credentials, body
        )
        return {"template_id": result.get("template_id", params["template_id"])}

    def _remove_property_template(self, params: dict, credentials: dict) -> dict:
        self._rpc(
            "file_properties/templates/remove_for_user",
            credentials,
            {"template_id": params["template_id"]},
        )
        return {"removed": True, "template_id": params["template_id"]}

    def _add_properties(self, params: dict, credentials: dict) -> dict:
        return self._write_properties(
            "file_properties/properties/add", params, credentials
        )

    def _overwrite_properties(self, params: dict, credentials: dict) -> dict:
        return self._write_properties(
            "file_properties/properties/overwrite", params, credentials
        )

    def _write_properties(self, endpoint: str, params: dict, credentials: dict) -> dict:
        self._rpc(
            endpoint,
            credentials,
            {
                "path": params["path"],
                "property_groups": _property_groups(params["property_groups"]),
            },
        )
        return {"updated": True, "path": params["path"]}

    def _update_properties(self, params: dict, credentials: dict) -> dict:
        updates = []
        for group in params["update_property_groups"]:
            update = {"template_id": group["template_id"]}
            if group.get("add_or_update_fields"):
                update["add_or_update_fields"] = _property_fields(
                    group["add_or_update_fields"]
                )
            if group.get("remove_fields"):
                update["remove_fields"] = group["remove_fields"]
            updates.append(update)
        self._rpc(
            "file_properties/properties/update",
            credentials,
            {"path": params["path"], "update_property_groups": updates},
        )
        return {"updated": True, "path": params["path"]}

    def _remove_properties(self, params: dict, credentials: dict) -> dict:
        self._rpc(
            "file_properties/properties/remove",
            credentials,
            {
                "path": params["path"],
                "property_template_ids": params["property_template_ids"],
            },
        )
        return {"removed": True, "path": params["path"]}

    def _search_properties(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "file_properties/properties/search/continue",
                credentials,
                {"cursor": params["cursor"]},
            )
        else:
            if not params.get("queries"):
                raise ExecutionError(BAD_REQUEST, "queries or cursor is required")
            body = {
                "queries": [
                    {
                        "query": q["query"],
                        "mode": {".tag": "field_name", "field_name": q["field_name"]},
                        "logical_operator": _tag("or_operator"),
                    }
                    for q in params["queries"]
                ]
            }
            if params.get("template_ids"):
                body["template_filter"] = {
                    ".tag": "filter_some",
                    "filter_some": params["template_ids"],
                }
            result = self._rpc("file_properties/properties/search", credentials, body)
        return {
            "matches": result.get("matches", []),
            "cursor": result.get("cursor", ""),
        }

    # -- Sharing: shared links -------------------------------------------------

    def _create_shared_link(self, params: dict, credentials: dict) -> dict:
        body = {"path": params["path"]}
        settings = _link_settings(params)
        if settings:
            body["settings"] = settings
        return _format_shared_link(
            self._rpc("sharing/create_shared_link_with_settings", credentials, body)
        )

    def _list_shared_links(self, params: dict, credentials: dict) -> dict:
        body = {}
        for key in ("path", "cursor", "direct_only"):
            if params.get(key) not in (None, ""):
                body[key] = params[key]
        result = self._rpc("sharing/list_shared_links", credentials, body)
        return {
            "links": [_format_shared_link(link) for link in result.get("links", [])],
            "has_more": result.get("has_more", False),
            "cursor": result.get("cursor", ""),
        }

    def _modify_shared_link(self, params: dict, credentials: dict) -> dict:
        body = {
            "url": params["url"],
            "settings": _link_settings(params),
            "remove_expiration": params.get("remove_expiration", False),
        }
        return _format_shared_link(
            self._rpc("sharing/modify_shared_link_settings", credentials, body)
        )

    def _revoke_shared_link(self, params: dict, credentials: dict) -> dict:
        self._rpc("sharing/revoke_shared_link", credentials, {"url": params["url"]})
        return {"revoked": True, "url": params["url"]}

    def _get_shared_link_metadata(self, params: dict, credentials: dict) -> dict:
        return _format_shared_link(
            self._rpc(
                "sharing/get_shared_link_metadata",
                credentials,
                _shared_link_arg(params),
            )
        )

    def _download_shared_link_file(self, params: dict, credentials: dict) -> dict:
        return self._content_download(
            "sharing/get_shared_link_file", credentials, _shared_link_arg(params)
        )

    # -- Sharing: shared folders -----------------------------------------------

    def _share_folder(self, params: dict, credentials: dict) -> dict:
        body = {
            "path": params["path"],
            "force_async": params.get("force_async", False),
            "access_inheritance": _tag(params.get("access_inheritance", "inherit")),
        }
        body.update(_folder_policies(params))
        return self._format_share_job(
            self._rpc("sharing/share_folder", credentials, body)
        )

    def _check_share_job(self, params: dict, credentials: dict) -> dict:
        return self._format_share_job(
            self._rpc(
                "sharing/check_share_job_status",
                credentials,
                {"async_job_id": params["async_job_id"]},
            )
        )

    @staticmethod
    def _format_share_job(result: dict) -> dict:
        status = result.get(".tag")
        if status == "async_job_id":
            return {"status": "in_progress", "async_job_id": result["async_job_id"]}
        if status == "in_progress":
            return {"status": "in_progress"}
        if status == "failed":
            return {"status": "failed", "error": result.get("failed", {})}
        folder = {k: v for k, v in result.items() if k != ".tag"}
        return {"status": "complete", "shared_folder": folder}

    def _list_shared_folders(self, params: dict, credentials: dict) -> dict:
        return self._list_folders_page("sharing/list_folders", params, credentials)

    def _list_mountable_folders(self, params: dict, credentials: dict) -> dict:
        return self._list_folders_page(
            "sharing/list_mountable_folders", params, credentials
        )

    def _list_folders_page(
        self, endpoint: str, params: dict, credentials: dict
    ) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                f"{endpoint}/continue", credentials, {"cursor": params["cursor"]}
            )
        else:
            result = self._rpc(
                endpoint, credentials, {"limit": min(params.get("limit", 100), 1000)}
            )
        return {
            "shared_folders": result.get("entries", []),
            "cursor": result.get("cursor", ""),
        }

    def _get_shared_folder(self, params: dict, credentials: dict) -> dict:
        return self._rpc(
            "sharing/get_folder_metadata",
            credentials,
            {"shared_folder_id": params["shared_folder_id"]},
        )

    def _list_shared_folder_members(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "sharing/list_folder_members/continue",
                credentials,
                {"cursor": params["cursor"]},
            )
        else:
            result = self._rpc(
                "sharing/list_folder_members",
                credentials,
                {
                    "shared_folder_id": params["shared_folder_id"],
                    "limit": min(params.get("limit", 100), 1000),
                },
            )
        return _format_members(result)

    def _add_folder_member(self, params: dict, credentials: dict) -> dict:
        access_level = _tag(params.get("access_level", "viewer"))
        body = {
            "shared_folder_id": params["shared_folder_id"],
            "members": [
                {"member": _member_selector(m), "access_level": access_level}
                for m in params["members"]
            ],
            "quiet": params.get("quiet", False),
        }
        if params.get("custom_message"):
            body["custom_message"] = params["custom_message"]
        self._rpc("sharing/add_folder_member", credentials, body)
        return {
            "added": params["members"],
            "shared_folder_id": body["shared_folder_id"],
        }

    def _remove_folder_member(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/remove_folder_member",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "member": _member_selector(params["member"]),
                "leave_a_copy": params.get("leave_a_copy", False),
            },
        )
        return _format_job_launch(result)

    def _update_folder_member(self, params: dict, credentials: dict) -> dict:
        if "@" in params["member"]:
            raise ExecutionError(
                BAD_REQUEST, "member must be a Dropbox account ID (dbid:...)"
            )
        result = self._rpc(
            "sharing/update_folder_member",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "member": _member_selector(params["member"]),
                "access_level": _tag(params["access_level"]),
            },
        )
        return {"updated": True, "access_details": result}

    def _update_folder_policy(self, params: dict, credentials: dict) -> dict:
        body = {"shared_folder_id": params["shared_folder_id"]}
        body.update(_folder_policies(params))
        return self._rpc("sharing/update_folder_policy", credentials, body)

    def _set_access_inheritance(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/set_access_inheritance",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "access_inheritance": _tag(params["access_inheritance"]),
            },
        )
        return self._format_share_job(result)

    def _mount_folder(self, params: dict, credentials: dict) -> dict:
        return self._rpc(
            "sharing/mount_folder",
            credentials,
            {"shared_folder_id": params["shared_folder_id"]},
        )

    def _unmount_folder(self, params: dict, credentials: dict) -> dict:
        self._rpc(
            "sharing/unmount_folder",
            credentials,
            {"shared_folder_id": params["shared_folder_id"]},
        )
        return {"unmounted": True, "shared_folder_id": params["shared_folder_id"]}

    def _relinquish_folder_membership(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/relinquish_folder_membership",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "leave_a_copy": params.get("leave_a_copy", False),
            },
        )
        return _format_job_launch(result)

    def _transfer_folder(self, params: dict, credentials: dict) -> dict:
        self._rpc(
            "sharing/transfer_folder",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "to_dropbox_id": params["to_dropbox_id"],
            },
        )
        return {"transferred": True, "shared_folder_id": params["shared_folder_id"]}

    def _unshare_folder(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/unshare_folder",
            credentials,
            {
                "shared_folder_id": params["shared_folder_id"],
                "leave_a_copy": params.get("leave_a_copy", False),
            },
        )
        return _format_job_launch(result)

    def _check_sharing_job(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/check_job_status",
            credentials,
            {"async_job_id": params["async_job_id"]},
        )
        return _format_job_status(result)

    def _check_remove_member_job(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/check_remove_member_job_status",
            credentials,
            {"async_job_id": params["async_job_id"]},
        )
        return _format_job_status(result)

    # -- Sharing: shared files -------------------------------------------------

    def _get_shared_file(self, params: dict, credentials: dict) -> dict:
        return self._rpc(
            "sharing/get_file_metadata", credentials, {"file": params["file"]}
        )

    def _get_shared_file_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/get_file_metadata/batch", credentials, {"files": params["files"]}
        )
        return {"files": result if isinstance(result, list) else []}

    def _list_shared_file_members(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "sharing/list_file_members/continue",
                credentials,
                {"cursor": params["cursor"]},
            )
        else:
            result = self._rpc(
                "sharing/list_file_members",
                credentials,
                {
                    "file": params["file"],
                    "include_inherited": params.get("include_inherited", True),
                    "limit": min(params.get("limit", 100), 300),
                },
            )
        return _format_members(result)

    def _list_shared_file_members_batch(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/list_file_members/batch",
            credentials,
            {"files": params["files"], "limit": min(params.get("limit", 1000), 3000)},
        )
        return {"files": result if isinstance(result, list) else []}

    def _list_received_files(self, params: dict, credentials: dict) -> dict:
        if params.get("cursor"):
            result = self._rpc(
                "sharing/list_received_files/continue",
                credentials,
                {"cursor": params["cursor"]},
            )
        else:
            result = self._rpc(
                "sharing/list_received_files",
                credentials,
                {"limit": min(params.get("limit", 100), 300)},
            )
        return {
            "files": result.get("entries", []),
            "cursor": result.get("cursor", ""),
        }

    def _add_file_member(self, params: dict, credentials: dict) -> dict:
        body = {
            "file": params["file"],
            "members": [_member_selector(m) for m in params["members"]],
            "quiet": params.get("quiet", False),
            "access_level": _tag(params.get("access_level", "viewer")),
            "add_message_as_comment": params.get("add_message_as_comment", False),
        }
        if params.get("custom_message"):
            body["custom_message"] = params["custom_message"]
        result = self._rpc("sharing/add_file_member", credentials, body)
        return {"results": result if isinstance(result, list) else []}

    def _remove_file_member(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/remove_file_member_2",
            credentials,
            {"file": params["file"], "member": _member_selector(params["member"])},
        )
        return {"removed": True, "result": result}

    def _update_file_member(self, params: dict, credentials: dict) -> dict:
        result = self._rpc(
            "sharing/update_file_member",
            credentials,
            {
                "file": params["file"],
                "member": _member_selector(params["member"]),
                "access_level": _tag(params["access_level"]),
            },
        )
        return {"updated": True, "access_details": result}

    def _update_file_policy(self, params: dict, credentials: dict) -> dict:
        body = {
            "file": params["file"],
            "viewer_info_policy": _tag(params["viewer_info_policy"]),
        }
        return self._rpc("sharing/update_file_policy", credentials, body)

    def _unshare_file(self, params: dict, credentials: dict) -> dict:
        self._rpc("sharing/unshare_file", credentials, {"file": params["file"]})
        return {"unshared": True, "file": params["file"]}

    def _relinquish_file_membership(self, params: dict, credentials: dict) -> dict:
        self._rpc(
            "sharing/relinquish_file_membership",
            credentials,
            {"file": params["file"]},
        )
        return {"relinquished": True, "file": params["file"]}

    # -- Helpers ---------------------------------------------------------------

    @staticmethod
    def _format_entry(entry: dict) -> dict:
        """Normalize a Dropbox metadata entry to a consistent shape."""
        tag = entry.get(".tag", "unknown")
        result = {
            "type": tag,
            "name": entry.get("name", ""),
            "path": entry.get("path_display", entry.get("path_lower", "")),
            "id": entry.get("id", ""),
        }
        if tag == "file":
            result.update(
                {
                    "size": entry.get("size", 0),
                    "rev": entry.get("rev", ""),
                    "content_hash": entry.get("content_hash", ""),
                    "server_modified": entry.get("server_modified", ""),
                    "client_modified": entry.get("client_modified", ""),
                }
            )
        return result


def _tag(value: str) -> dict:
    return {".tag": value}


def _require_base64(value: str, name: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"{name} is not valid base64: {e}") from e


def _decode_content(params: dict, key: str, default_encoding: str = "utf-8") -> bytes:
    content = params.get(key, "")
    if isinstance(content, bytes):
        return content
    encoding = params.get("content_encoding", default_encoding)
    if encoding == "base64":
        return _require_base64(content, key)
    if encoding != "utf-8":
        raise ExecutionError(BAD_REQUEST, f"unsupported content_encoding: {encoding}")
    return content.encode("utf-8")


def _session_cursor(params: dict) -> dict:
    return {"session_id": params["session_id"], "offset": int(params["offset"])}


def _format_append_result(entry: dict, chunk: bytes, result: dict) -> dict:
    shaped = {"session_id": entry["session_id"], "status": result.get(".tag", "")}
    if shaped["status"] == "success":
        shaped["offset"] = int(entry["offset"]) + len(chunk)
    else:
        shaped["error"] = result.get("failure", {})
    return shaped


def _commit_info(params: dict) -> dict:
    return {
        "path": params["path"],
        "mode": _tag(params.get("mode", "add")),
        "autorename": params.get("autorename", False),
        "mute": params.get("mute", False),
    }


def _relocation_entries(entries: list) -> list:
    return [{"from_path": e["from_path"], "to_path": e["to_path"]} for e in entries]


def _file_request_deadline(params: dict) -> Optional[dict]:
    if not params.get("deadline"):
        if params.get("allow_late_uploads"):
            raise ExecutionError(BAD_REQUEST, "allow_late_uploads requires deadline")
        return None
    deadline = {"deadline": params["deadline"]}
    if params.get("allow_late_uploads"):
        deadline["allow_late_uploads"] = _tag(params["allow_late_uploads"])
    return deadline


def _template_fields(fields: list) -> list:
    return [
        {
            "name": f["name"],
            "description": f.get("description", ""),
            "type": _tag("string"),
        }
        for f in fields
    ]


def _property_fields(fields: list) -> list:
    return [{"name": f["name"], "value": f["value"]} for f in fields]


def _property_groups(groups: list) -> list:
    return [
        {"template_id": g["template_id"], "fields": _property_fields(g["fields"])}
        for g in groups
    ]


def _link_settings(params: dict) -> dict:
    settings = {}
    for key in ("audience", "access"):
        if params.get(key):
            settings[key] = _tag(params[key])
    if "allow_download" in params:
        settings["allow_download"] = params["allow_download"]
    if params.get("expires"):
        settings["expires"] = params["expires"]
    if params.get("link_password"):
        settings["require_password"] = True
        settings["link_password"] = params["link_password"]
    return settings


def _shared_link_arg(params: dict) -> dict:
    arg = {"url": params["url"]}
    if params.get("path"):
        arg["path"] = params["path"]
    if params.get("link_password"):
        arg["link_password"] = params["link_password"]
    return arg


def _format_shared_link(link: dict) -> dict:
    shaped = {k: v for k, v in link.items() if k != ".tag"}
    shaped["type"] = link.get(".tag", "unknown")
    return shaped


def _folder_policies(params: dict) -> dict:
    policies = {}
    for key in (
        "member_policy",
        "acl_update_policy",
        "shared_link_policy",
        "viewer_info_policy",
    ):
        if params.get(key):
            policies[key] = _tag(params[key])
    return policies


def _member_selector(member: str) -> dict:
    """Build a MemberSelector from an email address or a Dropbox account ID."""
    if "@" in member:
        return {".tag": "email", "email": member}
    return {".tag": "dropbox_id", "dropbox_id": member}


def _format_members(result: dict) -> dict:
    return {
        "users": result.get("users", []),
        "groups": result.get("groups", []),
        "invitees": result.get("invitees", []),
        "cursor": result.get("cursor", ""),
    }


def _format_job_launch(result: dict) -> dict:
    if result.get(".tag") == "async_job_id":
        return {"status": "in_progress", "async_job_id": result["async_job_id"]}
    return {"status": "complete"}


def _format_job_status(result: dict) -> dict:
    status = result.get(".tag", "")
    shaped = {"status": status}
    if status == "failed":
        shaped["error"] = result.get("failed", {})
    elif status == "complete":
        details = {k: v for k, v in result.items() if k != ".tag"}
        if details:
            shaped["result"] = details
    return shaped
