"""Backblaze B2 connector adapter — pure business logic, no gRPC/proto.

Native B2 JSON API (v3). Auth is a two-step handshake:

1. POST to ``b2_authorize_account`` with HTTP Basic (keyID:applicationKey)
2. Use the returned ``authorizationToken`` for subsequent calls, addressed
   to the per-account ``apiUrl`` (cluster-dependent).

The adapter caches the authorization response per credentials pair and
refreshes on 401. Downloads use the separate ``downloadUrl``.

Docs: https://www.backblaze.com/apidocs/
"""

from __future__ import annotations

import base64
import hashlib
import threading
from typing import Any, Optional
from urllib.parse import quote, unquote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    path_segment,
    probe_verify,
    scrub,
)

AUTHORIZE_URL = "https://api.backblazeb2.com/b2api/v3/b2_authorize_account"

# Cap on body size for inline upload/download (B2 small-file limit is 5GB,
# but we don't want to ship multi-GB blobs through gRPC). Larger files go
# through ``start_large_file`` / ``upload_part`` / ``finish_large_file``.
MAX_INLINE_BYTES = 100 * 1024 * 1024  # 100 MiB

# Fields scrubbed from application key list responses. The applicationKey
# secret is shown once at creation and never on subsequent reads, but B2 has
# historically echoed cached secrets back from ``b2_list_keys`` in some
# corner cases — drop defensively. See specs/connector-response-scrubbing.md.
_KEY_SECRET_FIELDS = ["applicationKey"]

# Webhook targets on event notification rules carry the HMAC signing secret
# and arbitrary custom headers (often bearer tokens for the receiver).
_TARGET_SECRET_FIELDS = ["hmacSha256SigningSecret", "customHeaders"]

_PART_NUMBER_MAX = 10000


class BackblazeB2Adapter:
    def __init__(self) -> None:
        self._session_cache: dict[str, dict] = {}
        self._cache_lock = threading.Lock()
        # Test seam: lets unit tests pin a session for both the authorize
        # call and the per-cluster API/download clients.
        self._session_factory: Optional[Any] = None

    # -- Dispatch ------------------------------------------------------------

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "backblaze_b2.list_buckets": self._list_buckets,
            "backblaze_b2.create_bucket": self._create_bucket,
            "backblaze_b2.update_bucket": self._update_bucket,
            "backblaze_b2.delete_bucket": self._delete_bucket,
            "backblaze_b2.list_file_names": self._list_file_names,
            "backblaze_b2.list_file_versions": self._list_file_versions,
            "backblaze_b2.get_file_info": self._get_file_info,
            "backblaze_b2.get_file_info_by_name": self._get_file_info_by_name,
            "backblaze_b2.upload_file": self._upload_file,
            "backblaze_b2.download_file_by_name": self._download_file_by_name,
            "backblaze_b2.download_file_by_id": self._download_file_by_id,
            "backblaze_b2.delete_file_version": self._delete_file_version,
            "backblaze_b2.hide_file": self._hide_file,
            "backblaze_b2.copy_file": self._copy_file,
            "backblaze_b2.get_download_authorization": self._get_download_authorization,
            "backblaze_b2.list_application_keys": self._list_application_keys,
            "backblaze_b2.create_application_key": self._create_application_key,
            "backblaze_b2.delete_application_key": self._delete_application_key,
            "backblaze_b2.update_file_legal_hold": self._update_file_legal_hold,
            "backblaze_b2.update_file_retention": self._update_file_retention,
            "backblaze_b2.get_account_info": self._get_account_info,
            "backblaze_b2.start_large_file": self._start_large_file,
            "backblaze_b2.upload_part": self._upload_part,
            "backblaze_b2.copy_part": self._copy_part,
            "backblaze_b2.finish_large_file": self._finish_large_file,
            "backblaze_b2.cancel_large_file": self._cancel_large_file,
            "backblaze_b2.list_parts": self._list_parts,
            "backblaze_b2.list_unfinished_large_files": self._list_unfinished_large_files,
            "backblaze_b2.get_bucket_notification_rules": self._get_bucket_notification_rules,
            "backblaze_b2.set_bucket_notification_rules": self._set_bucket_notification_rules,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return self._with_session(credentials, lambda sess: handler(params, sess))

    def verify(self, credentials: dict) -> dict:
        # Drop any cached session so the probe re-runs b2_authorize_account
        # with the stored key pair.
        self._invalidate(credentials)
        return probe_verify(self, "backblaze_b2.get_account_info", credentials)

    # -- Session management --------------------------------------------------

    def _credentials_key(self, credentials: dict) -> tuple[str, str]:
        key_id = credentials.get("key_id")
        app_key = credentials.get("application_key")
        if not key_id or not app_key:
            raise ExecutionError(
                BAD_REQUEST,
                "missing key_id or application_key in credentials",
            )
        return (key_id, app_key)

    def _http_for(self, base_url: str) -> HTTPClient:
        sess = self._session_factory() if self._session_factory else None
        return HTTPClient(base_url=base_url, session=sess)

    def _authorize(self, credentials: dict) -> dict:
        key_id, app_key = self._credentials_key(credentials)
        sess = self._session_factory() if self._session_factory else None
        # Authorize against the static endpoint; subsequent calls use apiUrl.
        client = HTTPClient(base_url="", session=sess)
        resp = client.get(AUTHORIZE_URL, auth=(key_id, app_key))
        data = resp.json() if resp.content else {}
        api_info = data.get("apiInfo", {}).get("storageApi", {})
        if not api_info.get("apiUrl") or not data.get("authorizationToken"):
            raise ExecutionError(
                INVALID_TOKEN,
                "b2_authorize_account returned no apiUrl/authorizationToken",
            )
        return {
            "authorizationToken": data["authorizationToken"],
            "accountId": data.get("accountId", ""),
            "apiUrl": api_info["apiUrl"],
            "downloadUrl": api_info.get("downloadUrl", ""),
            "s3ApiUrl": api_info.get("s3ApiUrl", ""),
            "recommendedPartSize": api_info.get("recommendedPartSize", 0),
            "absoluteMinimumPartSize": api_info.get("absoluteMinimumPartSize", 0),
            "allowed": api_info.get("allowed", {}),
        }

    def _session(self, credentials: dict) -> dict:
        key = self._credentials_key(credentials)
        with self._cache_lock:
            cached = self._session_cache.get(key[0])
            if cached and cached.get("credentials_key") == key:
                return cached
        sess = self._authorize(credentials)
        sess["credentials_key"] = key
        with self._cache_lock:
            self._session_cache[key[0]] = sess
        return sess

    def _invalidate(self, credentials: dict) -> None:
        key_id = credentials.get("key_id")
        if not key_id:
            return
        with self._cache_lock:
            self._session_cache.pop(key_id, None)

    def _with_session(self, credentials: dict, fn) -> dict:
        """Call fn(session); on INVALID_TOKEN, refresh once and retry."""
        sess = self._session(credentials)
        try:
            return fn(sess)
        except ExecutionError as exc:
            if exc.code != INVALID_TOKEN:
                raise
            self._invalidate(credentials)
            sess = self._session(credentials)
            return fn(sess)

    # -- HTTP helpers --------------------------------------------------------

    def _auth_headers(self, sess: dict) -> dict:
        return {
            "Authorization": sess["authorizationToken"],
            "Accept": "application/json",
        }

    def _api_post(
        self, sess: dict, endpoint: str, body: dict, api_version: str = "v3"
    ) -> dict:
        client = self._http_for(sess["apiUrl"])
        path = f"/b2api/{api_version}/{endpoint}"
        return (
            client.post_json(
                path,
                json=body,
                headers=self._auth_headers(sess),
            )
            or {}
        )

    def _api_get(self, sess: dict, endpoint: str, query: dict) -> dict:
        client = self._http_for(sess["apiUrl"])
        resp = client.get(
            f"/b2api/v3/{endpoint}",
            params=query,
            headers=self._auth_headers(sess),
        )
        return resp.json() if resp.content else {}

    # -- Buckets -------------------------------------------------------------

    def _list_buckets(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {"accountId": sess["accountId"]}
        if params.get("bucket_id"):
            body["bucketId"] = params["bucket_id"]
        if params.get("bucket_name"):
            body["bucketName"] = params["bucket_name"]
        if params.get("bucket_types"):
            bucket_types = list(params["bucket_types"])
            if "all" in bucket_types and len(bucket_types) > 1:
                raise ExecutionError(
                    BAD_REQUEST,
                    "bucket_types 'all' cannot be combined with other types",
                )
            body["bucketTypes"] = bucket_types
        payload = self._api_post(sess, "b2_list_buckets", body)
        return {"buckets": payload.get("buckets", [])}

    def _create_bucket(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "accountId": sess["accountId"],
            "bucketName": _required(params, "bucket_name"),
            "bucketType": _required(params, "bucket_type"),
        }
        for src, dst in (
            ("bucket_info", "bucketInfo"),
            ("cors_rules", "corsRules"),
            ("lifecycle_rules", "lifecycleRules"),
            ("replication_configuration", "replicationConfiguration"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("file_lock_enabled") is not None:
            body["fileLockEnabled"] = bool(params["file_lock_enabled"])
        if params.get("default_server_side_encryption") is not None:
            body["defaultServerSideEncryption"] = params[
                "default_server_side_encryption"
            ]
        return self._api_post(sess, "b2_create_bucket", body)

    def _update_bucket(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "accountId": sess["accountId"],
            "bucketId": _required(params, "bucket_id"),
        }
        if params.get("bucket_type") is not None:
            body["bucketType"] = params["bucket_type"]
        for src, dst in (
            ("bucket_info", "bucketInfo"),
            ("cors_rules", "corsRules"),
            ("lifecycle_rules", "lifecycleRules"),
            ("default_server_side_encryption", "defaultServerSideEncryption"),
            ("replication_configuration", "replicationConfiguration"),
        ):
            if params.get(src) is not None:
                body[dst] = params[src]
        if params.get("file_lock_enabled") is not None:
            body["fileLockEnabled"] = bool(params["file_lock_enabled"])
        if params.get("default_retention") is not None:
            body["defaultRetention"] = _default_retention(params["default_retention"])
        if params.get("if_revision_is") is not None:
            body["ifRevisionIs"] = int(params["if_revision_is"])
        return self._api_post(sess, "b2_update_bucket", body)

    def _delete_bucket(self, params: dict, sess: dict) -> dict:
        body = {
            "accountId": sess["accountId"],
            "bucketId": _required(params, "bucket_id"),
        }
        return self._api_post(sess, "b2_delete_bucket", body)

    # -- File listing --------------------------------------------------------

    def _list_file_names(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "bucketId": _required(params, "bucket_id"),
            "maxFileCount": _clamp(params.get("max_file_count", 100), 1, 10000),
        }
        for src, dst in (
            ("start_file_name", "startFileName"),
            ("prefix", "prefix"),
            ("delimiter", "delimiter"),
        ):
            if params.get(src):
                body[dst] = params[src]
        payload = self._api_post(sess, "b2_list_file_names", body)
        return {
            "files": payload.get("files", []),
            "nextFileName": payload.get("nextFileName", ""),
        }

    def _list_file_versions(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "bucketId": _required(params, "bucket_id"),
            "maxFileCount": _clamp(params.get("max_file_count", 100), 1, 10000),
        }
        for src, dst in (
            ("start_file_name", "startFileName"),
            ("start_file_id", "startFileId"),
            ("prefix", "prefix"),
            ("delimiter", "delimiter"),
        ):
            if params.get(src):
                body[dst] = params[src]
        payload = self._api_post(sess, "b2_list_file_versions", body)
        return {
            "files": payload.get("files", []),
            "nextFileName": payload.get("nextFileName", ""),
            "nextFileId": payload.get("nextFileId", ""),
        }

    def _get_file_info(self, params: dict, sess: dict) -> dict:
        body = {"fileId": _required(params, "file_id")}
        return self._api_post(sess, "b2_get_file_info", body)

    # -- Upload / download ---------------------------------------------------

    def _upload_file(self, params: dict, sess: dict) -> dict:
        bucket_id = _required(params, "bucket_id")
        file_name = _required(params, "file_name")
        data = _inline_bytes(params, params.get("content_encoding", "utf8"))

        # Step 1: get a single-bucket upload URL + token.
        upload_meta = self._api_post(sess, "b2_get_upload_url", {"bucketId": bucket_id})
        upload_url = upload_meta.get("uploadUrl")
        upload_token = upload_meta.get("authorizationToken")
        if not upload_url or not upload_token:
            raise ExecutionError(
                BAD_REQUEST,
                "b2_get_upload_url returned no uploadUrl/authorizationToken",
            )

        # Step 2: POST file body to that URL.
        headers = {
            "Authorization": upload_token,
            "X-Bz-File-Name": quote(file_name, safe=""),
            "X-Bz-Content-Sha1": "do_not_verify",
            "Content-Type": params.get("content_type", "b2/x-auto"),
            "Content-Length": str(len(data)),
        }
        for k, v in (params.get("file_info") or {}).items():
            headers[f"X-Bz-Info-{k}"] = str(v)
        sse = params.get("server_side_encryption") or {}
        if sse.get("mode") == "SSE-B2":
            headers["X-Bz-Server-Side-Encryption"] = sse.get("algorithm", "AES256")
        headers.update(_sse_c_headers(sse))
        retention = _file_retention_body(params.get("file_retention"))
        if retention:
            headers["X-Bz-File-Retention-Mode"] = retention["mode"]
            headers["X-Bz-File-Retention-Retain-Until-Timestamp"] = str(
                retention["retainUntilTimestamp"]
            )
        if params.get("legal_hold"):
            headers["X-Bz-File-Legal-Hold"] = params["legal_hold"]

        client = self._http_for("")
        resp = client.post(upload_url, headers=headers, data=data)
        return resp.json() if resp.content else {}

    def _get_file_info_by_name(self, params: dict, sess: dict) -> dict:
        path = _file_path(
            _required(params, "bucket_name"), _required(params, "file_name")
        )
        headers = {"Authorization": sess["authorizationToken"]}
        headers.update(_sse_c_headers(params.get("server_side_encryption")))
        client = self._http_for(sess["downloadUrl"])
        resp = client.request("HEAD", path, headers=headers)
        return _file_info_from_headers(resp.headers)

    def _download_file_by_name(self, params: dict, sess: dict) -> dict:
        path = _file_path(
            _required(params, "bucket_name"), _required(params, "file_name")
        )
        return self._download(sess, sess["downloadUrl"], path, params)

    def _download_file_by_id(self, params: dict, sess: dict) -> dict:
        file_id = _required(params, "file_id")
        path = f"/b2api/v3/b2_download_file_by_id?fileId={quote(file_id, safe='')}"
        return self._download(sess, sess["downloadUrl"], path, params)

    def _download(self, sess: dict, base: str, path: str, params: dict) -> dict:
        headers = {"Authorization": sess["authorizationToken"]}
        if params.get("range_bytes"):
            headers["Range"] = str(params["range_bytes"])
        headers.update(_sse_c_headers(params.get("server_side_encryption")))

        client = self._http_for(base)
        resp = client.get(path, headers=headers)
        body = resp.content or b""
        if len(body) > MAX_INLINE_BYTES:
            raise ExecutionError(
                BAD_REQUEST,
                f"file exceeds inline download limit ({MAX_INLINE_BYTES} bytes); use range_bytes to chunk",
            )
        as_mode = params.get("as", "text")
        if as_mode == "base64":
            content = base64.b64encode(body).decode("ascii")
        else:
            try:
                content = body.decode("utf-8")
            except UnicodeDecodeError:
                content = base64.b64encode(body).decode("ascii")
                as_mode = "base64"
        return {
            "content": content,
            "content_encoding": as_mode,
            "content_type": resp.headers.get("Content-Type", ""),
            "size": len(body),
            "sha1": resp.headers.get("X-Bz-Content-Sha1", ""),
            "file_id": resp.headers.get("X-Bz-File-Id", ""),
            "file_name": resp.headers.get("X-Bz-File-Name", ""),
        }

    # -- File mutations ------------------------------------------------------

    def _delete_file_version(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "fileId": _required(params, "file_id"),
            "fileName": _required(params, "file_name"),
        }
        if params.get("bypass_governance"):
            body["bypassGovernance"] = True
        return self._api_post(sess, "b2_delete_file_version", body)

    def _hide_file(self, params: dict, sess: dict) -> dict:
        body = {
            "bucketId": _required(params, "bucket_id"),
            "fileName": _required(params, "file_name"),
        }
        return self._api_post(sess, "b2_hide_file", body)

    def _copy_file(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "sourceFileId": _required(params, "source_file_id"),
            "fileName": _required(params, "file_name"),
            "metadataDirective": params.get("metadata_directive", "COPY"),
        }
        if params.get("destination_bucket_id"):
            body["destinationBucketId"] = params["destination_bucket_id"]
        if params.get("range_bytes"):
            body["range"] = params["range_bytes"]
        if params.get("content_type"):
            body["contentType"] = params["content_type"]
        if params.get("file_info") is not None:
            body["fileInfo"] = params["file_info"]
        retention = _file_retention_body(params.get("file_retention"))
        if retention:
            body["fileRetention"] = retention
        if params.get("legal_hold"):
            body["legalHold"] = params["legal_hold"]
        for src, dst in (
            ("source_server_side_encryption", "sourceServerSideEncryption"),
            ("destination_server_side_encryption", "destinationServerSideEncryption"),
        ):
            sse = _sse_body(params.get(src))
            if sse:
                body[dst] = sse
        return self._api_post(sess, "b2_copy_file", body)

    def _get_download_authorization(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "bucketId": _required(params, "bucket_id"),
            "fileNamePrefix": _required(params, "file_name_prefix"),
            "validDurationInSeconds": _clamp(
                _required(params, "valid_duration_in_seconds"), 1, 604800
            ),
        }
        if params.get("b2_content_disposition"):
            body["b2ContentDisposition"] = params["b2_content_disposition"]
        if params.get("b2_content_language"):
            body["b2ContentLanguage"] = params["b2_content_language"]
        return self._api_post(sess, "b2_get_download_authorization", body)

    # -- Application keys ----------------------------------------------------

    def _list_application_keys(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "accountId": sess["accountId"],
            "maxKeyCount": _clamp(params.get("max_key_count", 100), 1, 10000),
        }
        if params.get("start_application_key_id"):
            body["startApplicationKeyId"] = params["start_application_key_id"]
        api_version = "v4" if params.get("include_multi_bucket_keys", True) else "v3"
        payload = self._api_post(sess, "b2_list_keys", body, api_version)
        # Defensive scrub: b2_list_keys is documented to omit applicationKey,
        # but echo back any secret material if B2 ever regresses. See
        # specs/connector-response-scrubbing.md.
        keys = [
            scrub.drop(k or {}, _KEY_SECRET_FIELDS) for k in payload.get("keys", [])
        ]
        return {
            "keys": keys,
            "nextApplicationKeyId": payload.get("nextApplicationKeyId", ""),
        }

    def _create_application_key(self, params: dict, sess: dict) -> dict:
        # NOTE: b2_create_key is the documented exception — it returns
        # applicationKey ONCE so the operator can capture it. We pass it
        # through unchanged. See specs/connector-response-scrubbing.md.
        body: dict[str, Any] = {
            "accountId": sess["accountId"],
            "keyName": _required(params, "key_name"),
            "capabilities": list(_required(params, "capabilities")),
        }
        if params.get("valid_duration_in_seconds") is not None:
            body["validDurationInSeconds"] = int(params["valid_duration_in_seconds"])
        if params.get("name_prefix"):
            body["namePrefix"] = params["name_prefix"]
        bucket_ids = params.get("bucket_ids")
        if bucket_ids:
            if params.get("bucket_id"):
                raise ExecutionError(
                    BAD_REQUEST, "pass either bucket_id or bucket_ids, not both"
                )
            if not isinstance(bucket_ids, list):
                raise ExecutionError(BAD_REQUEST, "bucket_ids must be a list")
            body["bucketIds"] = [str(b) for b in bucket_ids]
            return self._api_post(sess, "b2_create_key", body, "v4")
        if params.get("bucket_id"):
            body["bucketId"] = params["bucket_id"]
        return self._api_post(sess, "b2_create_key", body)

    def _delete_application_key(self, params: dict, sess: dict) -> dict:
        body = {
            "applicationKeyId": _required(params, "application_key_id"),
        }
        if params.get("multi_bucket_key"):
            payload = self._api_post(sess, "b2_delete_key", body, "v4")
        else:
            payload = self._delete_key_any_version(sess, body)
        # Defensive scrub on the deleted key descriptor.
        return scrub.drop(payload or {}, _KEY_SECRET_FIELDS)

    def _delete_key_any_version(self, sess: dict, body: dict) -> dict:
        # v3 b2_delete_key rejects Multi-Bucket Application Keys with a 400;
        # those keys can only be deleted through v4.
        try:
            return self._api_post(sess, "b2_delete_key", body)
        except ExecutionError as v3_error:
            if v3_error.code != BAD_REQUEST:
                raise
            try:
                return self._api_post(sess, "b2_delete_key", body, "v4")
            except ExecutionError:
                raise v3_error from None

    # -- File Lock -----------------------------------------------------------

    def _update_file_legal_hold(self, params: dict, sess: dict) -> dict:
        body = {
            "fileId": _required(params, "file_id"),
            "fileName": _required(params, "file_name"),
            "legalHold": _required(params, "legal_hold"),
        }
        return self._api_post(sess, "b2_update_file_legal_hold", body)

    def _update_file_retention(self, params: dict, sess: dict) -> dict:
        retention = _required(params, "file_retention")
        # Snake-case in, B2 expects camelCase.
        b2_retention = {
            "mode": retention.get("mode"),
        }
        if retention.get("retain_until_timestamp") is not None:
            b2_retention["retainUntilTimestamp"] = int(
                retention["retain_until_timestamp"]
            )
        body: dict[str, Any] = {
            "fileId": _required(params, "file_id"),
            "fileName": _required(params, "file_name"),
            "fileRetention": b2_retention,
        }
        if params.get("bypass_governance"):
            body["bypassGovernance"] = True
        return self._api_post(sess, "b2_update_file_retention", body)

    # -- Account -------------------------------------------------------------

    def _get_account_info(self, params: dict, sess: dict) -> dict:
        # authorizationToken is deliberately omitted: it is the session credential.
        return {
            "accountId": sess["accountId"],
            "allowed": sess.get("allowed", {}),
            "apiUrl": sess["apiUrl"],
            "downloadUrl": sess.get("downloadUrl", ""),
            "s3ApiUrl": sess.get("s3ApiUrl", ""),
            "recommendedPartSize": sess.get("recommendedPartSize", 0),
            "absoluteMinimumPartSize": sess.get("absoluteMinimumPartSize", 0),
        }

    # -- Large files ---------------------------------------------------------

    def _start_large_file(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "bucketId": _required(params, "bucket_id"),
            "fileName": _required(params, "file_name"),
            "contentType": params.get("content_type") or "b2/x-auto",
        }
        if params.get("file_info") is not None:
            body["fileInfo"] = params["file_info"]
        retention = _file_retention_body(params.get("file_retention"))
        if retention:
            body["fileRetention"] = retention
        if params.get("legal_hold"):
            body["legalHold"] = params["legal_hold"]
        sse = _sse_body(params.get("server_side_encryption"))
        if sse:
            body["serverSideEncryption"] = sse
        return self._api_post(sess, "b2_start_large_file", body)

    def _upload_part(self, params: dict, sess: dict) -> dict:
        file_id = _required(params, "file_id")
        part_number = _part_number(_required(params, "part_number"))
        data = _inline_bytes(params, params.get("content_encoding", "base64"))

        part_meta = self._api_post(sess, "b2_get_upload_part_url", {"fileId": file_id})
        upload_url = part_meta.get("uploadUrl")
        upload_token = part_meta.get("authorizationToken")
        if not upload_url or not upload_token:
            raise ExecutionError(
                BAD_REQUEST,
                "b2_get_upload_part_url returned no uploadUrl/authorizationToken",
            )

        headers = {
            "Authorization": upload_token,
            "X-Bz-Part-Number": str(part_number),
            "X-Bz-Content-Sha1": hashlib.sha1(data).hexdigest(),
            "Content-Length": str(len(data)),
        }
        headers.update(_sse_c_headers(params.get("server_side_encryption")))

        client = self._http_for("")
        resp = client.post(upload_url, headers=headers, data=data)
        return resp.json() if resp.content else {}

    def _copy_part(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "sourceFileId": _required(params, "source_file_id"),
            "largeFileId": _required(params, "large_file_id"),
            "partNumber": _part_number(_required(params, "part_number")),
        }
        if params.get("range_bytes"):
            body["range"] = params["range_bytes"]
        for src, dst in (
            ("source_server_side_encryption", "sourceServerSideEncryption"),
            ("destination_server_side_encryption", "destinationServerSideEncryption"),
        ):
            sse = _sse_body(params.get(src))
            if sse:
                body[dst] = sse
        return self._api_post(sess, "b2_copy_part", body)

    def _finish_large_file(self, params: dict, sess: dict) -> dict:
        sha1s = _required(params, "part_sha1_array")
        if not isinstance(sha1s, list) or not sha1s:
            raise ExecutionError(
                BAD_REQUEST, "part_sha1_array must be a non-empty list"
            )
        body = {
            "fileId": _required(params, "file_id"),
            "partSha1Array": [str(s) for s in sha1s],
        }
        return self._api_post(sess, "b2_finish_large_file", body)

    def _cancel_large_file(self, params: dict, sess: dict) -> dict:
        body = {"fileId": _required(params, "file_id")}
        return self._api_post(sess, "b2_cancel_large_file", body)

    def _list_parts(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "fileId": _required(params, "file_id"),
            "maxPartCount": _clamp(params.get("max_part_count", 100), 1, 1000),
        }
        if params.get("start_part_number") is not None:
            body["startPartNumber"] = _clamp(
                params["start_part_number"], 1, _PART_NUMBER_MAX
            )
        payload = self._api_post(sess, "b2_list_parts", body)
        return {
            "parts": payload.get("parts", []),
            "nextPartNumber": payload.get("nextPartNumber"),
        }

    def _list_unfinished_large_files(self, params: dict, sess: dict) -> dict:
        body: dict[str, Any] = {
            "bucketId": _required(params, "bucket_id"),
            "maxFileCount": _clamp(params.get("max_file_count", 100), 1, 100),
        }
        for src, dst in (
            ("name_prefix", "namePrefix"),
            ("start_file_id", "startFileId"),
        ):
            if params.get(src):
                body[dst] = params[src]
        payload = self._api_post(sess, "b2_list_unfinished_large_files", body)
        return {
            "files": payload.get("files", []),
            "nextFileId": payload.get("nextFileId") or "",
        }

    # -- Event notifications -------------------------------------------------

    def _get_bucket_notification_rules(self, params: dict, sess: dict) -> dict:
        query = {"bucketId": _required(params, "bucket_id")}
        payload = self._api_get(sess, "b2_get_bucket_notification_rules", query)
        return _scrub_notification_rules(payload)

    def _set_bucket_notification_rules(self, params: dict, sess: dict) -> dict:
        rules = params.get("event_notification_rules")
        if not isinstance(rules, list):
            raise ExecutionError(
                BAD_REQUEST,
                "missing required parameter: event_notification_rules",
            )
        bucket_id = _required(params, "bucket_id")
        b2_rules = [_notification_rule(r) for r in rules]
        unset = [
            r
            for r in rules
            if "hmac_sha256_signing_secret" not in r["target_configuration"]
            or "custom_headers" not in r["target_configuration"]
        ]
        if unset:
            current = self._api_get(
                sess, "b2_get_bucket_notification_rules", {"bucketId": bucket_id}
            )
            _carry_over_target_secrets(rules, b2_rules, current)
        body = {"bucketId": bucket_id, "eventNotificationRules": b2_rules}
        payload = self._api_post(sess, "b2_set_bucket_notification_rules", body)
        return _scrub_notification_rules(payload)


# ---- Module helpers ---------------------------------------------------------


def _inline_bytes(params: dict, encoding: str) -> bytes:
    content = params.get("content")
    if content is None:
        raise ExecutionError(BAD_REQUEST, "missing required parameter: content")
    if encoding == "base64":
        try:
            data = base64.b64decode(content, validate=True)
        except Exception as e:
            raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e
    else:
        data = content.encode("utf-8") if isinstance(content, str) else content
    if len(data) > MAX_INLINE_BYTES:
        raise ExecutionError(
            BAD_REQUEST,
            f"content exceeds inline upload limit ({MAX_INLINE_BYTES} bytes); use the large-file flow",
        )
    return data


def _scrub_notification_rules(payload: dict) -> dict:
    rules = []
    for rule in payload.get("eventNotificationRules") or []:
        target = (rule or {}).get("targetConfiguration")
        if isinstance(target, dict):
            # hmacSha256SigningSecret and customHeaders values are secrets;
            # only their presence and the header names are returned.
            scrubbed = scrub.drop(target, _TARGET_SECRET_FIELDS)
            scrubbed["hasSigningSecret"] = bool(target.get("hmacSha256SigningSecret"))
            scrubbed["customHeaderNames"] = [
                h.get("name") for h in target.get("customHeaders") or []
            ]
            rule = {**rule, "targetConfiguration": scrubbed}
        rules.append(rule)
    return {**payload, "eventNotificationRules": rules}


def _carry_over_target_secrets(
    rules: list[dict], b2_rules: list[dict], current: dict
) -> None:
    existing = {
        r.get("name"): r.get("targetConfiguration") or {}
        for r in current.get("eventNotificationRules") or []
        if isinstance(r, dict)
    }
    for rule, b2_rule in zip(rules, b2_rules):
        old_target = existing.get(rule["name"])
        if not old_target:
            continue
        target = rule["target_configuration"]
        b2_target = b2_rule["targetConfiguration"]
        for src, dst in (
            ("hmac_sha256_signing_secret", "hmacSha256SigningSecret"),
            ("custom_headers", "customHeaders"),
        ):
            if src not in target and old_target.get(dst):
                b2_target[dst] = old_target[dst]


def _notification_rule(rule: dict) -> dict:
    target = _required(rule, "target_configuration")
    url = _required(target, "url")
    if not str(url).startswith("https://"):
        raise ExecutionError(BAD_REQUEST, "webhook url must use https")
    b2_target: dict[str, Any] = {"targetType": "webhook", "url": url}
    if target.get("custom_headers"):
        b2_target["customHeaders"] = [
            {"name": _required(h, "name"), "value": _required(h, "value")}
            for h in target["custom_headers"]
        ]
    if target.get("hmac_sha256_signing_secret"):
        b2_target["hmacSha256SigningSecret"] = target["hmac_sha256_signing_secret"]
    if target.get("max_events_per_batch") is not None:
        b2_target["maxEventsPerBatch"] = _clamp(target["max_events_per_batch"], 1, 50)
    return {
        "name": _required(rule, "name"),
        "eventTypes": list(_required(rule, "event_types")),
        "objectNamePrefix": rule.get("object_name_prefix") or "",
        "isEnabled": bool(rule.get("is_enabled", True)),
        "targetConfiguration": b2_target,
    }


def _default_retention(retention: dict) -> dict:
    mode = retention.get("mode")
    if mode in (None, "none"):
        return {"mode": None}
    period = _required(retention, "period")
    return {
        "mode": mode,
        "period": {
            "duration": int(_required(period, "duration")),
            "unit": _required(period, "unit"),
        },
    }


def _file_path(bucket_name: str, file_name: str) -> str:
    name = "/".join(path_segment(part) for part in file_name.split("/"))
    return f"/file/{path_segment(bucket_name)}/{name}"


def _file_retention_body(retention: Optional[dict]) -> Optional[dict]:
    if not retention:
        return None
    return {
        "mode": _required(retention, "mode"),
        "retainUntilTimestamp": int(_required(retention, "retain_until_timestamp")),
    }


def _sse_c_headers(sse: Optional[dict]) -> dict:
    if not sse or sse.get("mode") != "SSE-C":
        return {}
    return {
        "X-Bz-Server-Side-Encryption-Customer-Algorithm": sse.get(
            "algorithm", "AES256"
        ),
        "X-Bz-Server-Side-Encryption-Customer-Key": _required(sse, "customer_key"),
        "X-Bz-Server-Side-Encryption-Customer-Key-Md5": _required(
            sse, "customer_key_md5"
        ),
    }


def _file_info_from_headers(headers) -> dict:
    lowered = {str(k).lower(): v for k, v in (headers or {}).items()}
    info_prefix = "x-bz-info-"
    file_info = {
        k[len(info_prefix) :]: unquote(v)
        for k, v in lowered.items()
        if k.startswith(info_prefix)
    }
    result: dict[str, Any] = {
        "fileId": lowered.get("x-bz-file-id", ""),
        "fileName": unquote(lowered.get("x-bz-file-name", "")),
        "contentType": lowered.get("content-type", ""),
        "contentLength": int(lowered.get("content-length") or 0),
        "contentSha1": lowered.get("x-bz-content-sha1", ""),
        "uploadTimestamp": int(lowered.get("x-bz-upload-timestamp") or 0),
        "fileInfo": file_info,
    }
    if "x-bz-file-legal-hold" in lowered:
        result["legalHold"] = lowered["x-bz-file-legal-hold"]
    if "x-bz-file-retention-mode" in lowered:
        until = lowered.get("x-bz-file-retention-retain-until-timestamp")
        result["fileRetention"] = {
            "mode": lowered["x-bz-file-retention-mode"],
            "retainUntilTimestamp": int(until) if until else None,
        }
    if "x-bz-server-side-encryption" in lowered:
        result["serverSideEncryption"] = lowered["x-bz-server-side-encryption"]
    return result


def _sse_body(sse: Optional[dict]) -> Optional[dict]:
    if not sse:
        return None
    body = {"mode": sse.get("mode"), "algorithm": sse.get("algorithm", "AES256")}
    for src, dst in (
        ("customer_key", "customerKey"),
        ("customer_key_md5", "customerKeyMd5"),
    ):
        if sse.get(src):
            body[dst] = sse[src]
    return body


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _part_number(value) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, "part_number must be an integer") from e
    if not 1 <= n <= _PART_NUMBER_MAX:
        raise ExecutionError(
            BAD_REQUEST, f"part_number must be between 1 and {_PART_NUMBER_MAX}"
        )
    return n


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


# Re-export so tests can patch.
__all__ = ["AUTHORIZE_URL", "BackblazeB2Adapter", "MAX_INLINE_BYTES"]


# Mark the imported requests module so static analyzers don't drop it; the
# tests use it through the shared HTTPClient session.
_ = requests
